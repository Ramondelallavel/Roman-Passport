package partida

import (
	"encoding/json"
	"fmt"
	"strings"
	"testing"
	"time"

	"forja/internal/juego"
)

type total struct {
	XP  int64            `json:"xp"`
	Oro int64            `json:"oro"`
	Mat map[string]int64 `json:"mat"`
	Cur map[string]int64 `json:"cur"`
	It  []struct {
		ID  int64  `json:"id"`
		Def string `json:"d"`
		Rar int    `json:"r"`
	} `json:"it"`
	Kills int `json:"kills"`
}

func (j *jugador) tot() total {
	var x struct {
		Tot total `json:"tot"`
	}
	if err := json.Unmarshal(j.r.Fin, &x); err != nil {
		j.m.t.Fatal(err)
	}
	return x.Tot
}

// xpTotal es la experiencia acumulada desde el nivel 1.
func (j *jugador) xpTotal() int64 {
	n := int64(0)
	for _, c := range j.est.Ch {
		if c.ID == j.h {
			for l := 1; l < c.Lvl; l++ {
				n += j.m.C.Prog.XPFor(l)
			}
			n += c.XP
		}
	}
	return n
}

// juega lleva a un jugador suelto a una partida.
func (j *jugador) juega(d Destino) *Entrada {
	j.m.t.Helper()
	e, err := j.m.a.Juega(bg, j.uid, d)
	if err != nil {
		j.m.t.Fatalf("%s no puede jugar %+v: %v", j.nick, d, err)
	}
	if !j.conecta(e.Run) {
		j.m.t.Fatalf("%s no tiene sitio en %s", j.nick, e.Run)
	}
	return e
}

// sala reúne a varios jugadores en una sala y elige actividad.
func (m *mesa) reune(d Destino, l ...*jugador) *Sala {
	m.t.Helper()
	s, err := m.a.CreaSala(bg, l[0].uid, d, false)
	m.ok(err)
	if !l[0].conecta(s.Run) {
		m.t.Fatal("el líder no entra en su sala")
	}
	for _, j := range l[1:] {
		x, err := m.a.EntraSala(bg, j.uid, strings.ToLower(s.Cod)+" ")
		m.ok(err)
		if x != s || !j.conecta(s.Run) {
			m.t.Fatal("no entra en la sala")
		}
	}
	for i := 0; i < 10; i++ {
		m.paso()
	}
	return s
}

// arranca pone a todos listos y espera a que estén dentro de la partida.
func (m *mesa) arranca(s *Sala, l ...*jugador) {
	m.t.Helper()
	for _, j := range l {
		j.r, j.run = nil, ""
	}
	for _, j := range l[1:] {
		m.manda(j, s.Run, "listo", map[string]any{"a": 1})
	}
	for i := 0; i < 6; i++ {
		m.paso()
	}
	m.manda(l[0], s.Run, "empieza", nil)
	t0 := time.Now()
	for time.Since(t0) < 20*time.Second {
		m.paso()
		n := 0
		for _, j := range l {
			if j.run != "" {
				n++
			}
		}
		if n == len(l) {
			return
		}
		time.Sleep(2 * time.Millisecond)
	}
	for _, j := range l {
		m.t.Logf("%s: %v", j.nick, j.sal)
	}
	m.t.Fatal("la partida no ha empezado")
}

// revisa comprueba que todo lo ganado en una partida está guardado y que el cliente lo sabe.
func (m *mesa) revisa(que string, antes map[*jugador]*juego.Estado, xp0 map[*jugador]int64, l ...*jugador) {
	m.t.Helper()
	m.reposa()
	for _, j := range l {
		tot := j.tot()
		if g := j.xpTotal() - xp0[j]; g != tot.XP && j.nivel() < 100 {
			m.t.Errorf("%s · %s: el resumen dice %d de experiencia y se han guardado %d", que, j.nick, tot.XP, g)
		}
		j.iguala(que)
		if g := j.est.Cur["oro"] - antes[j].Cur["oro"]; g != tot.Oro {
			m.t.Errorf("%s · %s: el resumen dice %d de oro y se han guardado %d", que, j.nick, tot.Oro, g)
		}
		for k, n := range tot.Mat {
			if g := j.est.Mat[k] - antes[j].Mat[k]; g != n {
				m.t.Errorf("%s · %s: el resumen dice %d de %s y se han guardado %d", que, j.nick, n, k, g)
			}
		}
		for k, n := range tot.Cur {
			if g := j.est.Cur[k] - antes[j].Cur[k]; g != n {
				m.t.Errorf("%s · %s: el resumen dice %d de %s y se han guardado %d", que, j.nick, n, k, g)
			}
		}
		nuevos := len(j.est.It) - len(antes[j].It)
		raros := 0
		for _, it := range tot.It {
			raros++
			_ = it
		}
		if nuevos < raros {
			m.t.Errorf("%s · %s: el resumen enseña %d objetos y solo hay %d nuevos", que, j.nick, raros, nuevos)
		}
		m.cuadra(j)
		j.sinPartida()
		f := j.final()
		m.t.Logf("%s · %s nv%d: ok=%v %s t=%.0f medalla=%d puntos=%d · xp %d oro %d mat %d obj %d bajas %d", que, j.nick, j.nivel(), f.Ok, f.Why, f.T, f.Medal, f.Score, tot.XP, tot.Oro, len(tot.Mat), nuevos, tot.Kills)
	}
}

func foto(l ...*jugador) (map[*jugador]*juego.Estado, map[*jugador]int64) {
	a, x := map[*jugador]*juego.Estado{}, map[*jugador]int64{}
	for _, j := range l {
		j.refresca()
		a[j], x[j] = j.est, j.xpTotal()
		j.refresca()
	}
	return a, x
}

var clases4 = []string{"caballero", "asesino", "mago", "paladin"}

func (m *mesa) cuatro(lvl int) []*jugador {
	var l []*jugador
	for i, c := range clases4 {
		l = append(l, m.nuevo(i+1, c, lvl))
	}
	return l
}

func TestMazmorraGrupo(t *testing.T) {
	m := abre(t)
	l := m.cuatro(8)
	s := m.reune(Destino{Modo: juego.MMazmorra, Ref: "d_tejedora"}, l...)
	for n := 0; n < 2; n++ { // dos veces seguidas con la misma sala
		a, x := foto(l...)
		m.arranca(s, l...)
		if !m.acaban(900, l...) {
			t.Fatalf("la mazmorra no termina: %v", m.a.De(l[0].uid).W.Depura())
		}
		m.revisa(fmt.Sprint("mazmorra ", n+1), a, x, l...)
		for _, j := range l {
			if j.r.Botin == 0 {
				t.Errorf("%s no ha visto caer botín", j.nick)
			}
			if j.final().Ok && m.ptos["maz_d_tejedora/"+j.uid] == 0 {
				t.Errorf("%s no aparece en la clasificación", j.nick)
			}
		}
	}
	if s.N() != 4 {
		t.Errorf("la sala ha perdido miembros: %d", s.N())
	}
}

func TestSoloArenaFosa(t *testing.T) {
	m := abre(t)
	b, c := m.nuevo(1, "barbaro", 30), m.nuevo(2, "cazador", 30)
	a, x := foto(b, c)
	b.juega(Destino{Modo: juego.MArena, Ref: "a_desierto"})
	c.juega(Destino{Modo: juego.MFosa})
	if !m.acaban(1500, b) {
		t.Fatal("la arena no termina")
	}
	m.revisa("arena", a, x, b)
	if !m.acaban(1500, c) {
		t.Fatal("la fosa no termina")
	}
	m.revisa("fosa", a, x, c)
	if m.ptos["a_desierto/"+b.uid] == 0 || m.ptos["fosa/"+c.uid] == 0 {
		t.Errorf("faltan marcas en la clasificación: %v", m.ptos)
	}
}

func TestJefesPersistentes(t *testing.T) {
	m := abre(t)
	l := m.cuatro(16)
	s := m.reune(Destino{Modo: juego.MAltar, Ref: "b_morvath"}, l...)
	a, x := foto(l...)
	m.arranca(s, l...)
	if !m.acaban(900, l...) {
		t.Fatal("el altar no termina")
	}
	m.revisa("altar", a, x, l...)
	if !l[0].final().Ok {
		t.Fatal("el grupo no ha vencido al jefe del altar")
	}

	// jefe secreto: solo entra quien ha encontrado el camino; el botín, una vez por semana
	if _, err := m.a.Juega(bg, l[0].uid, Destino{Modo: juego.MSecreto, Ref: "x_astado"}); err == nil {
		t.Fatal("un miembro de un grupo juega por su cuenta")
	}
	m.manda(l[0], s.Run, "act", map[string]any{"d": Destino{Modo: juego.MSecreto, Ref: "x_astado"}})
	for _, j := range l[1:] {
		m.manda(j, s.Run, "listo", map[string]any{"a": 1})
	}
	for i := 0; i < 12; i++ {
		m.paso()
	}
	for _, j := range l[1:] { // el cambio de actividad ha retirado la confirmación o ha llegado antes: se repite
		m.manda(j, s.Run, "listo", map[string]any{"a": 1})
	}
	for i := 0; i < 6; i++ {
		m.paso()
	}
	m.manda(l[0], s.Run, "empieza", nil)
	t0 := time.Now()
	for time.Since(t0) < time.Second {
		m.paso()
		time.Sleep(time.Millisecond)
	}
	if e := l[1].sal[len(l[1].sal)-1]; l[0].run != "" && m.a.De(l[0].uid).P.Modo == juego.MSecreto {
		t.Fatalf("combate secreto sin acceso: %v", e)
	}
	_, err := m.Op(bg, l[0].uid, "prueba", "", func(t *juego.Tx) error {
		t.D.Mem["a:x_astado"] = t.Now.Unix() + 1800
		return nil
	})
	m.ok(err)
	for n := 0; n < 2; n++ {
		a, x = foto(l...)
		if n == 1 { // el mismo jefe ya no se abre hasta la semana que viene
			if err := m.Prepara(bg, l[0].uid, &juego.Plan{Modo: juego.MSecreto, Ref: "x_astado"}); err == nil {
				t.Error("el jefe secreto se repite en la misma semana")
			}
			break
		}
		m.arranca(s, l...)
		if !m.acaban(900, l...) {
			t.Fatal("el jefe secreto no termina")
		}
		m.revisa("secreto", a, x, l...)
		if !l[0].final().Ok {
			t.Log("aviso: el grupo ha perdido contra el jefe secreto")
			break
		}
	}

	// jefe mundial: aparece en su ranura y se juega por tramos de nivel
	mu := m.JefeMundial(m.Ahora())
	if !mu.Activo {
		m.avanza(time.Unix(mu.Ini, 0).Sub(m.Ahora()) + time.Minute)
		mu = m.JefeMundial(m.Ahora())
	}
	if !mu.Activo {
		t.Fatal("no aparece el jefe mundial")
	}
	for _, j := range l {
		m.a.DejaSala(j.uid)
	}
	m.reposa()
	a, x = foto(l...)
	run := ""
	for _, j := range l { // cada uno por su cuenta: acaban en la misma batalla
		e := j.juega(Destino{Modo: juego.MMundial, Ref: mu.Boss})
		if run == "" {
			run = e.Run
		} else if run != e.Run {
			t.Errorf("batallas mundiales separadas: %s y %s", run, e.Run)
		}
	}
	if !m.acaban(960, l...) {
		t.Fatal("el jefe mundial no termina")
	}
	m.revisa("mundial", a, x, l...)
}

func TestEventoYGremio(t *testing.T) {
	m := abre(t)
	l := m.cuatro(24)
	ev, _ := m.Eventos(m.Ahora())
	boss := ""
	for _, e := range ev {
		if e.Boss != "" {
			boss = e.Boss
		}
	}
	if boss == "" {
		t.Log("hoy no hay ningún evento con jefe")
	} else {
		s := m.reune(Destino{Modo: juego.MEvento, Ref: boss}, l...)
		a, x := foto(l...)
		m.arranca(s, l...)
		if !m.acaban(900, l...) {
			t.Fatal("el evento no termina")
		}
		m.revisa("evento "+boss, a, x, l...)
	}
	// gremio
	da := func(j *jugador, k string, n int64) {
		_, err := m.Op(bg, j.uid, "prueba", "", func(t *juego.Tx) error { return t.Da(k, n) })
		m.ok(err)
	}
	da(l[0], "oro", 100000)
	_, err := m.Llama(bg, l[0].uid, "gremio_funda", "", js(map[string]any{"n": "Los Últimos Herreros", "s": "ULT", "e": 1, "c": 2, "l": "", "a": true, "m": 1}))
	m.ok(err)
	l[0].refresca()
	gid := l[0].est.Gremio.ID
	for _, j := range l[1:] {
		_, err := m.Llama(bg, j.uid, "gremio_entra", "", js(map[string]any{"g": gid}))
		m.ok(err)
	}
	_, err = m.Llama(bg, l[0].uid, "gremio_invoca", "", js(map[string]any{"b": "g_baluarte"}))
	m.ok(err)
	for _, j := range l {
		m.a.DejaSala(j.uid)
	}
	m.reposa()
	s := m.reune(Destino{Modo: juego.MGremio, Ref: "g_baluarte"}, l...)
	a, x := foto(l...)
	m.arranca(s, l...)
	if !m.acaban(500, l...) {
		m.vuelcaEstado(l...)
		t.Fatal("la cacería no termina")
	}
	m.revisa("gremio", a, x, l...)
	l[0].refresca()
	for _, b := range l[0].est.Gremio.Jefes {
		if b.Boss == "g_baluarte" {
			if b.Vida >= 1 || b.Mis != 1 {
				t.Errorf("el asalto no ha dejado huella: %+v", b)
			}
			t.Logf("vida del jefe de gremio tras un asalto: %.3f (factor %.1f)", b.Vida, b.Fac)
		}
	}
}

func TestRegionPersistente(t *testing.T) {
	m := abre(t)
	l := []*jugador{m.nuevo(1, "barbaro", 1), m.nuevo(2, "cazador", 1), m.nuevo(3, "druida", 5)}
	xp := map[*jugador]int64{}
	run := ""
	for _, j := range l { // desconocidos que coinciden en la misma región
		xp[j] = j.xpTotal()
		e := j.juega(Destino{Modo: juego.MRegion, Ref: "bosque"})
		if run == "" {
			run = e.Run
		} else if e.Run != run {
			t.Error("los exploradores no comparten región")
		}
	}
	m.hasta(600, func() bool { time.Sleep(20 * time.Microsecond); return false })
	for _, j := range l {
		if m.a.De(j.uid) == nil {
			t.Fatalf("%s ha salido de la región: %v", j.nick, j.av2)
		}
	}
	// salir entrega los últimos cambios como aviso
	for _, j := range l {
		b := m.a.De(j.uid)
		m.ok(m.a.Abandona(bg, j.uid))
		m.reposa()
		if j.run != "" {
			t.Error("sigue conectado tras abandonar")
		}
		_ = b
		j.iguala("región")
		m.cuadra(j)
		j.sinPartida()
		t.Logf("región · %s nv%d (+%d xp) oro %d objetos %d subidas vistas %d recogidas %d %.1f KB/s", j.nick, j.nivel(), j.xpTotal()-xp[j], j.est.Cur["oro"], len(j.est.It), j.r.NvUp, j.r.Botin, float64(j.r.Bytes)/600/1024)
		if j.nivel() < 3 || j.r.Botin == 0 {
			t.Errorf("%s apenas ha progresado", j.nick)
		}
		if j.r.NvUp == 0 && j.nivel() > 1 && j != l[2] {
			t.Errorf("%s no ha visto sus subidas de nivel", j.nick)
		}
	}
	m.hasta(40, func() bool { return m.busca(run) == nil })
	if m.busca(run) != nil {
		t.Error("la región vacía sigue abierta")
	}
}
