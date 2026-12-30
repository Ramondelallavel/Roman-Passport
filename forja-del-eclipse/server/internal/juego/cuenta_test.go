package juego

import (
	"context"
	"encoding/json"
	"fmt"
	"strings"
	"sync"
	"sync/atomic"
	"testing"

	"forja/internal/rpg"
)

func TestAltaYEstado(t *testing.T) {
	b := abre(t)
	ctx := context.Background()
	for i, c := range []string{"barbaro", "caballero", "asesino", "mago", "cazador", "paladin"} {
		u, h := b.alta(i+1, c, 1)
		e := b.entra(u)
		if e.Cur["oro"] != 250 || e.Cur["gemas"] != 50 || len(e.Ch) != 1 || e.Ch[0].ID != h || e.Ch[0].Class != c {
			t.Fatalf("estado inicial: %+v", e)
		}
		if len(e.It) < 2 {
			t.Fatalf("%s: equipo inicial de %d objetos", c, len(e.It))
		}
		if len(e.Ch[0].Mis) != 1 || e.Ch[0].Mis["p_bosque_1"] == nil {
			t.Fatalf("misión inicial: %v", e.Ch[0].Mis)
		}
		var d struct {
			N int64 `json:"n"`
			L []TareaSt
		}
		if json.Unmarshal(e.Doc["dia"], &d) != nil || len(d.L) != 5 {
			t.Fatalf("encargos: %s", e.Doc["dia"])
		}
		if e.Ch[0].Pod <= 0 || e.Ch[0].Est["_hp"] <= 0 {
			t.Fatalf("hoja: %+v", e.Ch[0])
		}
		b.cuadra(u)
	}
	// repetir el alta no cambia nada; un nombre repetido se rechaza
	if err := b.Alta(ctx, uid(1), "Otro"); err != nil {
		t.Fatal(err)
	}
	if b.entra(uid(1)).Nick != "Probador1" {
		t.Fatal("el alta repetida cambió el nombre")
	}
	if _, ok := EsDeJuego(b.Alta(ctx, uid(99), "probador1")); !ok {
		t.Fatal("nombre repetido admitido")
	}
	if _, ok := EsDeJuego(b.Renombra(ctx, uid(2), "PROBADOR1")); !ok {
		t.Fatal("nombre repetido admitido al renombrar")
	}
	if err := b.Renombra(ctx, uid(2), "Nuevo_Nombre"); err != nil {
		t.Fatal(err)
	}
	for _, n := range []string{"ab", "un nombre", "<script>", "abcdefghijklmnopq", "puta", "Adm1n", ""} {
		if _, ok := EsDeJuego(NickValido(n)); !ok {
			t.Errorf("nombre admitido: %q", n)
		}
	}
	for _, n := range []string{"Ramón", "Lyra_77", "Ñu.Azul", "X-Men", "Computadora", "Analuisa"} {
		if err := NickValido(n); err != nil {
			t.Errorf("nombre rechazado: %q: %v", n, err)
		}
	}
}

func TestHeroes(t *testing.T) {
	b := abre(t)
	u, h := b.alta(1, "mago", 1)
	for _, x := range []map[string]any{{"n": "A", "c": "mago"}, {"n": "Nombre larguísimo de verdad", "c": "mago"}, {"n": "Lyra", "c": "nigromante"}, {"n": "Lyra", "c": "nada"}, {"n": "Lyra7", "c": "mago"}, {"n": "Lyra", "c": "mago", "l": map[string]int{"s": 99}}} {
		b.falla(u, "heroe_crear", x)
	}
	for i := 0; i < 3; i++ {
		b.llama(u, "heroe_crear", map[string]any{"n": "Lyra", "c": "asesino"})
	}
	if m := b.falla(u, "heroe_crear", map[string]any{"n": "Lyra", "c": "asesino"}); !strings.Contains(m, "ranuras") {
		t.Fatal(m)
	}
	b.falla(u, "heroe_borrar", map[string]any{"h": h, "n": "otro"})
	n0 := len(b.entra(u).It)
	b.llama(u, "heroe_borrar", map[string]any{"h": h, "n": "Aldara"})
	e := b.entra(u)
	if len(e.Ch) != 3 || len(e.It) != n0 {
		t.Fatalf("tras borrar: %d héroes, %d objetos (antes %d)", len(e.Ch), len(e.It), n0)
	}
	for _, it := range e.It {
		if it.Char == h {
			t.Fatal("objeto asignado a un héroe borrado")
		}
	}
	// otra cuenta no puede tocar héroes ajenos
	v, _ := b.alta(2, "mago", 1)
	b.falla(v, "heroe_borrar", map[string]any{"h": e.Ch[0].ID, "n": "Lyra"})
	b.falla(v, "aspecto", map[string]any{"h": e.Ch[0].ID, "t": ""})
	b.falla(v, "talentos", map[string]any{"h": e.Ch[0].ID, "t": [3][]int{}})
	b.falla(v, "equipar", map[string]any{"h": e.Ch[0].ID, "it": e.It[0].ID, "eq": "arma"})
	b.falla(v, "vender", map[string]any{"its": []int64{e.It[0].ID}})
	b.falla(v, "ajustes", map[string]any{"sel": e.Ch[0].ID})
}

func TestTalentosYHabilidades(t *testing.T) {
	b := abre(t)
	for i, c := range b.C.ClassL {
		u, h := b.alta(i+1, c.ID, 60)
		k, _ := rpg.Kit(b.G, Azar(), c.ID, 60, rpg.KitOpt{Naked: true})
		b.llama(u, "talentos", map[string]any{"h": h, "t": k.Talents})
		e := b.entra(u)
		if e.Ch[0].Pts != 0 {
			t.Errorf("%s: quedan %d puntos", c.ID, e.Ch[0].Pts)
		}
		mal := k.Talents
		mal[0] = append([]int{}, k.Talents[0]...)
		mal[0][0] += 50
		b.falla(u, "talentos", map[string]any{"h": h, "t": mal})
		b.falla(u, "talentos", map[string]any{"h": h, "t": [3][]int{{1}, {}, {}}})
		// redistribuir después del nivel 20 cuesta oro
		cero := [3][]int{make([]int, len(c.Tree[0].Nodes)), make([]int, len(c.Tree[1].Nodes)), make([]int, len(c.Tree[2].Nodes))}
		b.falla(u, "talentos", map[string]any{"h": h, "t": cero})
		b.da(u, map[string]int64{"oro": 5_000_000}, map[string]int64{"tomo_habilidad": 500, "tomo_maestro": 100})
		b.llama(u, "talentos", map[string]any{"h": h, "t": cero})
		var carga [5]string
		n := 0
		for _, s := range c.Skills {
			if s.Lvl > 60 {
				b.falla(u, "habilidad", map[string]any{"h": h, "s": s.ID})
				continue
			}
			if s.Ult {
				carga[4] = s.ID
			} else if n < 4 {
				carga[n] = s.ID
				n++
			}
			b.falla(u, "habilidad", map[string]any{"h": h, "s": s.ID, "m": 1})
			for r := 1; r < b.C.Prog.SkillRanks; r++ {
				b.llama(u, "habilidad", map[string]any{"h": h, "s": s.ID})
			}
			b.falla(u, "habilidad", map[string]any{"h": h, "s": s.ID})
			for m := range s.Augs {
				b.llama(u, "habilidad", map[string]any{"h": h, "s": s.ID, "m": m + 1})
			}
			b.falla(u, "habilidad", map[string]any{"h": h, "s": s.ID, "m": 9})
		}
		b.llama(u, "carga", map[string]any{"h": h, "l": carga})
		mala := carga
		mala[0] = carga[1]
		b.falla(u, "carga", map[string]any{"h": h, "l": mala})
		mala = carga
		mala[0] = carga[4]
		b.falla(u, "carga", map[string]any{"h": h, "l": mala})
		b.cuadra(u)
	}
}

// Muchas peticiones simultáneas sobre la misma cuenta nunca gastan dos veces ni dejan saldos negativos.
func TestConcurrencia(t *testing.T) {
	b := abre(t)
	u, _ := b.alta(1, "barbaro", 30)
	b.da(u, map[string]int64{"oro": 100_000}, nil)
	oro := b.entra(u).Cur["oro"]
	s := b.C.Shops["general"]
	art := s.Items[0]
	var ok, mal, raro atomic.Int64
	var wg sync.WaitGroup
	for i := 0; i < 60; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			_, err := b.prueba(u, "comprar", map[string]any{"t": "general", "id": art.ID, "n": 1})
			if err == nil {
				ok.Add(1)
			} else if _, j := EsDeJuego(err); j {
				mal.Add(1)
			} else {
				raro.Add(1)
				t.Log(err)
			}
		}()
	}
	wg.Wait()
	e := b.entra(u)
	if raro.Load() > 0 {
		t.Fatalf("fallos internos: %d", raro.Load())
	}
	if e.Cur["oro"] != oro-ok.Load()*art.Cost["oro"] {
		t.Fatalf("oro %d, esperado %d con %d compras", e.Cur["oro"], oro-ok.Load()*art.Cost["oro"], ok.Load())
	}
	t.Logf("compras %d, rechazadas %d (%s)", ok.Load(), mal.Load(), art.ID)
	// la misma clave repetida solo cuenta una vez
	b.da(u, map[string]int64{"oro": 500_000}, map[string]int64{"piedra_forja_maestra": 200, "esencia_arcana": 300})
	antes := b.entra(u).Cur["oro"]
	var res sync.Map
	for i := 0; i < 40; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			s, err := b.Llama(context.Background(), u, "receta", "clave-1", json.RawMessage(`{"id":"rc_carbon","n":1}`))
			if err != nil {
				res.Store(err.Error(), true)
				return
			}
			res.Store(js(s.Mat), true)
		}()
	}
	wg.Wait()
	k := 0
	res.Range(func(x, _ any) bool { k++; return true })
	if k != 1 {
		t.Fatalf("la clave repetida dio %d respuestas distintas", k)
	}
	e = b.entra(u)
	if d := antes - e.Cur["oro"]; d != b.C.Recipes["rc_carbon"].Gold || e.Mat["carbon_estelar"] != 1 || e.Mat["piedra_forja_maestra"] != 198 {
		t.Fatalf("la clave repetida gastó %d y dio %d", d, e.Mat["carbon_estelar"])
	}
	b.cuadra(u)
	// vender el mismo objeto desde muchos hilos lo paga una sola vez
	b.op(u, func(t *Tx) error { return t.DaItem(b.G.Item(t.Rng, 2, 20, "pecho", nil, ""), "prueba") })
	var it *ItemVista
	for _, x := range b.entra(u).It {
		if x.Rar == 2 && x.Eq == "" {
			it = x
		}
	}
	ok.Store(0)
	for i := 0; i < 30; i++ {
		wg.Add(1)
		op := []string{"vender", "desguazar"}[i%2]
		go func() {
			defer wg.Done()
			if _, err := b.prueba(u, op, map[string]any{"its": []int64{it.ID}}); err == nil {
				ok.Add(1)
			} else if _, j := EsDeJuego(err); !j {
				t.Error(err)
			}
		}()
	}
	wg.Wait()
	if ok.Load() != 1 {
		t.Fatalf("el mismo objeto se vendió %d veces", ok.Load())
	}
	b.cuadra(u)
}

func TestRecuperacion(t *testing.T) {
	b := abre(t)
	ctx := context.Background()
	u, _ := b.alta(1, "mago", 1)
	c, err := b.CreaCodigo(ctx, u)
	if err != nil {
		t.Fatal(err)
	}
	if len(c) != 23 {
		t.Fatalf("código %q", c)
	}
	if _, err = b.VerificaCodigo(ctx, "Probador1", "codigo", "AAAAA-BBBBB-CCCCC-DDDDD", "1.2.3.4"); err == nil {
		t.Fatal("código falso admitido")
	}
	if _, err = b.VerificaCodigo(ctx, "Nadie", "codigo", c, "1.2.3.4"); err == nil {
		t.Fatal("cuenta falsa admitida")
	}
	got, err := b.VerificaCodigo(ctx, "probador1", "codigo", " "+strings.ToLower(c)+" ", "1.2.3.4")
	if err != nil || got != u {
		t.Fatalf("%v %v", got, err)
	}
	if _, err = b.VerificaCodigo(ctx, "Probador1", "codigo", c, "1.2.3.4"); err == nil {
		t.Fatal("un código usado sigue valiendo")
	}
	c2, _ := b.CreaCodigo(ctx, u)
	bloqueado := false
	for i := 0; i < 12; i++ {
		_, err = b.VerificaCodigo(ctx, "Probador1", "codigo", "MAL", "")
		m, _ := EsDeJuego(err)
		bloqueado = bloqueado || strings.Contains(m, "Demasiados")
	}
	if !bloqueado {
		t.Fatal("sin límite de intentos")
	}
	if _, err = b.VerificaCodigo(ctx, "Probador1", "codigo", c2, ""); err == nil {
		t.Fatal("el límite de intentos no protege")
	}
	v, _ := b.alta(2, "mago", 1)
	pin, err := b.CreaPin(ctx, v)
	if err != nil {
		t.Fatal(err)
	}
	b.avanza(21 * 60 * 1e9)
	if _, err = b.VerificaCodigo(ctx, "Probador2", "correo", pin, ""); err == nil {
		t.Fatal("un código caducado sigue valiendo")
	}
}

func TestBaja(t *testing.T) {
	b := abre(t)
	ctx := context.Background()
	u, _ := b.alta(1, "mago", 40)
	v, _ := b.alta(2, "barbaro", 40)
	b.da(u, map[string]int64{"oro": 50_000}, nil)
	b.llama(u, "gremio_funda", map[string]any{"n": "Los Primeros", "s": "PRI", "a": true})
	g := b.entra(u).Gremio.ID
	b.llama(v, "gremio_entra", map[string]any{"g": g})
	if err := b.BorraCuenta(ctx, u); err != nil {
		t.Fatal(err)
	}
	if _, err := b.Entra(ctx, u); err == nil {
		t.Fatal("la cuenta sigue existiendo")
	}
	e := b.entra(v)
	if e.Gremio == nil || e.Gremio.Rango != 0 || len(e.Gremio.Mi) != 1 {
		t.Fatalf("el gremio no pasó al siguiente miembro: %s", js(e.Gremio))
	}
	for _, x := range []string{"fe_item", "fe_char", "fe_ledger", "fe_currency", "fe_material", "fe_mail"} {
		n := 0
		if err := b.DB.QueryRow(`SELECT count(*) FROM `+x+` WHERE uid = $1`, u).Scan(&n); err != nil || n > 0 {
			t.Errorf("quedan %d filas en %s (%v)", n, x, err)
		}
	}
}
