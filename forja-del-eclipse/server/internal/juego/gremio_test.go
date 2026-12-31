package juego

import (
	"context"
	"fmt"
	"strings"
	"sync"
	"testing"
	"time"

	"forja/internal/content"
)

func (b *banco) puntos(u string, n int64) {
	b.op(u, func(tx *Tx) error {
		_, err := tx.miGremio()
		if err != nil {
			return err
		}
		return tx.hecho(nil, Hecho{T: "world", ID: "w_behemot", N: n})
	})
}

func TestGremio(t *testing.T) {
	b := abre(t)
	ctx := context.Background()
	var us []string
	for i := 1; i <= 8; i++ {
		u, _ := b.alta(i, "caballero", 30)
		b.da(u, map[string]int64{"oro": 50_000}, nil)
		us = append(us, u)
	}
	for _, x := range []map[string]any{{"n": "A", "s": "AB"}, {"n": "Buen nombre", "s": "A"}, {"n": "Buen nombre", "s": "ABCDEF"}, {"n": "<b>x</b>", "s": "ABC"}, {"n": "Los putos", "s": "ABC"}, {"n": "Bien", "s": "ABC", "e": 999}} {
		b.falla(us[0], "gremio_funda", x)
	}
	b.llama(us[0], "gremio_funda", map[string]any{"n": "Orden del Alba", "s": "alb", "e": 2, "c": 1, "l": "Hasta el amanecer"})
	b.falla(us[0], "gremio_funda", map[string]any{"n": "Otro", "s": "OTR"})
	b.falla(us[1], "gremio_funda", map[string]any{"n": "orden del alba", "s": "XXX"})
	g := b.entra(us[0]).Gremio.ID
	// solicitud, aceptación, rechazo e invitación
	b.llama(us[1], "gremio_entra", map[string]any{"g": g})
	b.llama(us[2], "gremio_entra", map[string]any{"g": g})
	b.falla(us[1], "gremio_resuelve", map[string]any{"u": us[2], "ok": true})
	b.llama(us[0], "gremio_resuelve", map[string]any{"u": us[1], "ok": true})
	b.llama(us[0], "gremio_resuelve", map[string]any{"u": us[2], "ok": false})
	b.falla(us[0], "gremio_resuelve", map[string]any{"u": us[2], "ok": true})
	b.falla(us[1], "gremio_invita", map[string]any{"n": "Probador3"}) // un recluta no invita
	b.llama(us[0], "gremio_invita", map[string]any{"n": "probador3"})
	b.llama(us[2], "gremio_entra", map[string]any{"g": g})
	b.falla(us[0], "gremio_invita", map[string]any{"n": "probador3"})
	b.falla(us[0], "gremio_invita", map[string]any{"n": "nadie"})
	// rangos
	b.falla(us[1], "gremio_rango", map[string]any{"u": us[2], "r": 2})
	b.llama(us[0], "gremio_rango", map[string]any{"u": us[1], "r": 1})
	b.llama(us[1], "gremio_rango", map[string]any{"u": us[2], "r": 2})
	b.falla(us[1], "gremio_rango", map[string]any{"u": us[2], "r": 1})
	b.falla(us[1], "gremio_rango", map[string]any{"u": us[0], "r": 3})
	b.falla(us[1], "gremio_expulsa", map[string]any{"u": us[0]})
	b.falla(us[1], "gremio_rango", map[string]any{"u": us[0], "r": -1}) // el maestro sigue activo
	b.falla(us[0], "gremio_sale", map[string]any{})
	b.llama(us[1], "gremio_ajusta", map[string]any{"a": true, "ml": 20, "l": "Puertas abiertas"})
	b.falla(us[2], "gremio_ajusta", map[string]any{"a": false})
	for _, u := range us[3:] {
		b.llama(u, "gremio_entra", map[string]any{"g": g})
	}
	b.llama(us[0], "gremio_expulsa", map[string]any{"u": us[7]})
	if s := b.llama(us[7], "gremio", nil); js(s.Res) != "null" {
		t.Fatalf("un expulsado sigue viendo el gremio: %s", js(s.Res))
	}
	l, err := b.BuscaGremios(ctx, us[7], "alba")
	if err != nil || len(l) != 1 || l[0].N != 7 {
		t.Fatalf("búsqueda: %+v %v", l, err)
	}
	if l, _ = b.BuscaGremios(ctx, us[7], "%"); len(l) != 0 {
		t.Fatal("los comodines no deberían funcionar")
	}
	// puntos simultáneos de todos los miembros: no se pierde ninguno
	for _, u := range us[:7] { // sin encargos de por medio, que también puntúan
		b.op(u, func(tx *Tx) error {
			tx.D.Dia.L, tx.D.Sem.L = []TareaSt{{ID: "di_oro", H: 2}}, []TareaSt{{ID: "di_oro", H: 2}}
			return nil
		})
	}
	var wg sync.WaitGroup
	for _, u := range us[:7] {
		for k := 0; k < 15; k++ {
			wg.Add(1)
			go func() {
				defer wg.Done()
				if _, err := b.Op(ctx, u, "prueba", "", func(tx *Tx) error {
					if _, err := tx.miGremio(); err != nil {
						return err
					}
					return tx.hecho(nil, Hecho{T: "kill", ID: "m_lobo", N: 10, Fam: "bestia"})
				}); err != nil {
					t.Error(err)
				}
			}()
		}
	}
	wg.Wait()
	v := b.entra(us[0]).Gremio
	sum := 0.0
	for _, m := range v.Mi {
		sum += m.Pts
	}
	if want := 7 * 15 * 10 * 0.05; sum < want-4 || sum > want+4 {
		t.Fatalf("puntos del gremio: %v, esperados %v", sum, want)
	}
	t.Logf("gremio: %d miembros, nivel %d, %d de experiencia, misiones %+v, metas %v", len(v.Mi), v.Lvl, v.XP, v.Tar.L, v.Metas)
	for i := 0; i < 40; i++ {
		b.puntos(us[i%7], 10)
	}
	v = b.entra(us[0]).Gremio
	if v.Lvl < 5 {
		t.Fatalf("el gremio no sube: nivel %d con %d", v.Lvl, v.XP)
	}
	// cacería
	b.falla(us[2], "gremio_invoca", map[string]any{"b": "g_baluarte"})
	b.falla(us[0], "gremio_invoca", map[string]any{"b": "g_coloso"})
	b.falla(us[0], "gremio_invoca", map[string]any{"b": "b_morvath"})
	b.llama(us[0], "gremio_invoca", map[string]any{"b": "g_baluarte"})
	b.falla(us[0], "gremio_invoca", map[string]any{"b": "g_belzaroth"})
	sem := Semana(b.Ahora())
	asalta := func(u, run string, d float64) error {
		p := &Plan{Modo: MGremio, Ref: "g_baluarte"}
		if err := b.Prepara(ctx, u, p); err != nil {
			return err
		}
		if _, _, err := b.Incorpora(ctx, u, run, p, false); err != nil {
			return err
		}
		if _, _, err := b.Incorpora(ctx, u, run, p, true); err != nil { // volver no gasta otro asalto
			return err
		}
		if err := b.DanoJefeGremio(ctx, g, "g_baluarte", sem, d, map[string]float64{u: d}); err != nil {
			return err
		}
		return b.Olvida(ctx, u, run)
	}
	for k := 0; k < 3; k++ {
		if err = asalta(us[3], fmt.Sprint("caza", k), 0.3); err != nil {
			t.Fatal(err)
		}
	}
	if err = asalta(us[3], "caza3", 0.3); err == nil {
		t.Fatal("cuarto asalto gratis")
	}
	b.da(us[3], nil, map[string]int64{"marca_gremio": 1})
	if err = asalta(us[3], "caza4", 0.05); err != nil {
		t.Fatal(err)
	}
	if err = asalta(us[4], "caza5", 0.3); err != nil {
		t.Fatal(err)
	}
	if err = asalta(us[5], "caza6", 0.3); err == nil {
		t.Fatal("asalto a un jefe caído")
	}
	n := 0
	for _, c := range b.buzon(us[3]) {
		if strings.Contains(c.Asunto, "% de daño") {
			n++
		}
	}
	if n != 4 {
		t.Fatalf("hitos de la cacería: %d", n)
	}
	v = b.entra(us[3]).Gremio
	if len(v.Jefes) != 1 || v.Jefes[0].Vida != 0 || v.Jefes[0].Mis != 4 {
		t.Fatalf("jefe: %+v", v.Jefes)
	}
	b.falla(us[0], "gremio_invoca", map[string]any{"b": "g_baluarte"})
	b.llama(us[0], "gremio_invoca", map[string]any{"b": "g_belzaroth"})
	// relevo de un maestro ausente
	if _, err = b.DB.Exec(`UPDATE fe_account SET vista = now() - interval '30 days' WHERE uid = $1`, us[0]); err != nil {
		t.Fatal(err)
	}
	b.llama(us[1], "gremio_rango", map[string]any{"u": us[0], "r": -1})
	if v = b.entra(us[1]).Gremio; v.Rango != 0 {
		t.Fatalf("relevo: %+v", v.Mi)
	}
	b.llama(us[0], "gremio_sale", map[string]any{})
	b.llama(us[1], "gremio_sale", map[string]any{"dis": true})
	if b.entra(us[2]).Gremio != nil {
		t.Fatal("el gremio disuelto sigue ahí")
	}
	for _, u := range us {
		b.cuadra(u)
	}
}

// Dos entradas simultáneas no superan el aforo.
func TestAforoGremio(t *testing.T) {
	b := abre(t)
	u, _ := b.alta(1, "mago", 20)
	b.da(u, map[string]int64{"oro": 50_000}, nil)
	b.llama(u, "gremio_funda", map[string]any{"n": "Aforo", "s": "AFO", "a": true})
	g := b.entra(u).Gremio.ID
	max := b.C.Guild.BaseMembers
	var us []string
	for i := 2; i < max+12; i++ {
		x, _ := b.alta(i, "mago", 10)
		us = append(us, x)
	}
	var wg sync.WaitGroup
	for _, x := range us {
		wg.Add(1)
		go func() {
			defer wg.Done()
			if _, err := b.prueba(x, "gremio_entra", map[string]any{"g": g}); err != nil {
				if _, ok := EsDeJuego(err); !ok {
					t.Error(err)
				}
			}
		}()
	}
	wg.Wait()
	v := b.entra(u).Gremio
	if len(v.Mi) != max {
		t.Fatalf("%d miembros con aforo %d", len(v.Mi), max)
	}
}

func TestGuerra(t *testing.T) {
	b := abre(t)
	ctx := context.Background()
	var gs, us []string
	for i := 1; i <= 3; i++ {
		u, _ := b.alta(i, "paladin", 40)
		b.da(u, map[string]int64{"oro": 50_000}, nil)
		b.llama(u, "gremio_funda", map[string]any{"n": fmt.Sprintf("Gremio %d", i), "s": fmt.Sprintf("GR%d", i)})
		b.puntos(u, int64(10*(5-i)))
		us = append(us, u)
		gs = append(gs, b.entra(u).Gremio.ID)
	}
	if err := b.Reloj(ctx); err != nil {
		t.Fatal(err)
	}
	b.avanza(7 * 24 * time.Hour)
	for k := 0; k < 3; k++ { // repetirlo no crea guerras de más
		if err := b.Reloj(ctx); err != nil {
			t.Fatal(err)
		}
	}
	n := 0
	_ = b.DB.QueryRow(`SELECT count(*) FROM fe_guild_war`).Scan(&n)
	if n != 1 {
		t.Fatalf("guerras: %d", n)
	}
	v := b.entra(us[0]).Gremio
	if v.Gue == nil || v.Gue.Riv != "Gremio 2" {
		t.Fatalf("rival: %+v", v.Gue)
	}
	b.puntos(us[0], 2)
	b.puntos(us[1], 5)
	b.avanza(7 * 24 * time.Hour)
	for k := 0; k < 3; k++ {
		if err := b.Reloj(ctx); err != nil {
			t.Fatal(err)
		}
	}
	for i, u := range us[:2] {
		var l []*Carta
		for _, c := range b.buzon(u) {
			if c.De == "Heraldo de Guerra" {
				l = append(l, c)
			}
		}
		if len(l) != 1 || strings.Contains(l[0].Asunto, "Victoria") != (i == 1) {
			t.Fatalf("carta %d: %+v", i, l)
		}
		b.llama(u, "correo_cobra", map[string]any{"id": 0})
	}
	if v = b.entra(us[1]).Gremio; v.Vic != 1 {
		t.Fatalf("victorias: %d", v.Vic)
	}
	if !strings.Contains(string(b.entra(us[1]).Doc["st"]), `"guild_guerras":1`) {
		t.Fatal("la victoria no cuenta para los logros")
	}
	_ = gs
}

func TestAdministracion(t *testing.T) {
	b := abre(t)
	ctx := context.Background()
	u, _ := b.alta(1, "mago", 20)
	v, _ := b.alta(2, "mago", 20)
	if _, err := b.AdmDa(ctx, "prueba", "Probador1", "Compensación", "Disculpas", &Envio{R: &content.Reward{Cur: map[string]int64{"gemas": 100}, Item: &content.ItemRew{Rar: 3, Slot: "arma"}}}); err != nil {
		t.Fatal(err)
	}
	if n, err := b.AdmDa(ctx, "prueba", "*", "Regalo", "Para todos", &Envio{C: []string{"oro"}}); err != nil || n != 2 {
		t.Fatal(n, err)
	}
	if _, err := b.AdmDa(ctx, "prueba", "Probador1", "x", "x", &Envio{R: &content.Reward{Cur: map[string]int64{"euros": 1}}}); err == nil {
		t.Fatal("moneda inventada")
	}
	g := b.entra(u).Cur["gemas"]
	b.llama(u, "correo_cobra", map[string]any{"id": 0})
	if b.entra(u).Cur["gemas"] < g+100 {
		t.Fatal("no llegó el regalo")
	}
	b.llama(v, "correo_cobra", map[string]any{"id": 0})
	b.llama(u, "reportar", map[string]any{"n": "Probador2", "m": "insultos", "x": "…"})
	b.falla(u, "reportar", map[string]any{"n": "Probador1", "m": "x"})
	for _, q := range []string{"estado", "cuenta", "libro", "objetos", "partidas", "denuncias", "sospechas", "auditoria"} {
		r, err := b.AdmConsulta(ctx, q, "probador1")
		if err != nil {
			t.Errorf("%s: %v", q, err)
		}
		if len(js(r)) < 3 && q != "partidas" {
			t.Errorf("%s vacía", q)
		}
	}
	if _, err := b.AdmSuspende(ctx, "prueba", "Probador2", "trampas", time.Hour); err != nil {
		t.Fatal(err)
	}
	if m := b.falla(v, "tienda", map[string]any{"t": "general"}); !strings.Contains(m, "suspendida") {
		t.Fatal(m)
	}
	if _, err := b.AdmSuspende(ctx, "prueba", "Probador2", "", 0); err != nil {
		t.Fatal(err)
	}
	b.llama(v, "tienda", map[string]any{"t": "general"})
	if _, err := b.AdmCalla(ctx, "prueba", v, time.Hour); err != nil {
		t.Fatal(err)
	}
	if m, _ := b.Muda(ctx, v); !m {
		t.Fatal("no está silenciado")
	}
	if err := b.PonAjuste(ctx, "prueba", "mantenimiento", map[string]any{"on": true, "txt": "Volvemos pronto"}); err != nil {
		t.Fatal(err)
	}
	var a struct{ On bool }
	if ok, err := b.Ajuste(ctx, "mantenimiento", &a); !ok || err != nil || !a.On {
		t.Fatal("ajuste", ok, err)
	}
	if err := b.PremiaTabla(ctx, "nivel", "Niveles", 5, 1, []Puesto{{u, 1, 10}, {v, 2, 5}}); err != nil {
		t.Fatal(err)
	}
	if err := b.PremiaTabla(ctx, "nivel", "Niveles", 5, 1, []Puesto{{u, 1, 10}, {v, 2, 5}}); err != nil {
		t.Fatal(err)
	}
	k := 0
	for _, c := range b.buzon(u) {
		if strings.HasPrefix(c.Asunto, "Puesto") {
			k++
		}
	}
	if k != 1 {
		t.Fatalf("premios de clasificación: %d", k)
	}
	p, err := b.Perfil(ctx, "", "PROBADOR2")
	if err != nil || p.Heroe == nil || p.Heroe.Lvl != 20 || len(p.Heroe.It) == 0 {
		t.Fatalf("perfil: %+v %v", p, err)
	}
	if err := b.limpia(ctx); err != nil {
		t.Fatal(err)
	}
	b.cuadra(u)
	b.cuadra(v)
}

// TestGremioSimultaneo: todo un gremio guardando a la vez no se estorba (los choques entre transacciones cuestan
// un segundo cada uno) y ni los puntos ni el botín se pierden.
func TestGremioSimultaneo(t *testing.T) {
	b := abre(t)
	ctx := context.Background()
	const n, veces = 14, 12
	jefe, _ := b.alta(1, "mago", 30)
	b.da(jefe, map[string]int64{"oro": 50_000}, nil)
	b.llama(jefe, "gremio_funda", map[string]any{"n": "Todos a una", "s": "TAU", "a": true})
	gid := b.entra(jefe).Gremio.ID
	us, hs := []string{jefe}, []int64{b.entra(jefe).Ch[0].ID}
	for i := 2; i <= n; i++ {
		u, h := b.alta(i, "caballero", 30)
		b.llama(u, "gremio_entra", map[string]any{"g": gid})
		us, hs = append(us, u), append(hs, h)
	}
	p := &Plan{Modo: MRegion, Ref: "bosque"}
	for i, u := range us {
		if _, _, err := b.Incorpora(ctx, u, "r", p, false); err != nil {
			t.Fatal(i, err)
		}
	}
	antes := b.entra(jefe).Gremio
	oro := map[string]int64{}
	for _, u := range us {
		oro[u] = b.entra(u).Cur["oro"]
	}
	b.Repetidas.Store(0)
	t0 := time.Now()
	var wg sync.WaitGroup
	for i, u := range us {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for k := 1; k <= veces; k++ {
				x := &Lote{XP: 10, Seg: 8, Hs: []Hecho{
					{T: "kill", ID: "m_lobo", N: 20, Reg: "bosque"},
					{T: "boss", ID: "b_morvath", N: 1, Reg: "bosque", Kind: "region"},
					{T: "dungeon", ID: "d_tejedora", N: 1, Reg: "bosque"},
				}}
				x.D.Gold = 5
				if _, _, err := b.Vuelca(ctx, u, "r", hs[i], p, k, x); err != nil {
					t.Error(err)
				}
			}
		}()
	}
	wg.Wait()
	d := time.Since(t0)
	g := b.entra(jefe).Gremio
	t.Logf("%d guardados de %d miembros en %v · repetidos %d · nivel %d→%d", n*veces, n, d.Round(time.Millisecond), b.Repetidas.Load(), antes.Lvl, g.Lvl)
	if r := b.Repetidas.Load(); r > 2 {
		t.Errorf("%d transacciones han chocado", r)
	}
	for _, u := range us {
		if x := b.entra(u).Cur["oro"] - oro[u]; x < veces*5 {
			t.Errorf("faltan ganancias: %d", x)
		}
		b.cuadra(u)
	}
	quiere := float64(veces) * b.puntosGremio(&Hecho{T: "kill", ID: "m_lobo", N: 20, Reg: "bosque"})
	quiere += float64(veces) * b.puntosGremio(&Hecho{T: "boss", ID: "b_morvath", N: 1, Reg: "bosque", Kind: "region"})
	quiere += float64(veces) * b.puntosGremio(&Hecho{T: "dungeon", ID: "d_tejedora", N: 1, Reg: "bosque"})
	for _, m := range g.Mi {
		if m.Pts < quiere-1e-6 {
			t.Errorf("%s ha sumado %.2f puntos de %.2f", m.Nick, m.Pts, quiere)
		}
	}
	if g.Lvl == antes.Lvl && g.XP <= antes.XP {
		t.Error("el gremio no ha ganado experiencia")
	}
}
