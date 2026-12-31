package partida

import (
	"encoding/json"
	"fmt"
	"math"
	"strings"
	"testing"
	"time"

	"forja/internal/juego"
	"forja/internal/red"
)

// corta simula la pérdida de conexión: el servidor lo nota y no se entrega nada más.
func (j *jugador) pierde() {
	run, sala := j.run, j.sala
	j.mu.Lock()
	j.corta, j.in, j.out, j.avis = true, nil, nil, nil
	j.mu.Unlock()
	for _, r := range []string{run, sala} {
		if x := j.m.busca(r); x != nil {
			x.x.Cae(j.uid)
		}
	}
	j.run, j.sala = "", ""
}

// vuelve simula abrir de nuevo el juego: estado completo, sala y partida pendientes.
func (j *jugador) vuelve() *Entrada {
	j.m.t.Helper()
	j.mu.Lock()
	j.corta = false
	j.mu.Unlock()
	j.r = nil
	j.refresca()
	e, err := j.m.a.Vuelve(bg, j.uid)
	j.m.ok(err)
	if s := j.m.a.SalaDe(j.uid); s != nil {
		j.conecta(s.Run)
	}
	if e != nil && !j.conecta(e.Run) {
		j.m.t.Fatalf("%s no puede volver a %s", j.nick, e.Run)
	}
	return e
}

func (m *mesa) seg(s float64) { m.hasta(s, func() bool { return false }) }

func TestCortes(t *testing.T) {
	m := abre(t)
	l := m.cuatro(14)
	s := m.reune(Destino{Modo: juego.MMazmorra, Ref: "d_guarida"}, l...)
	xp0 := map[*jugador]int64{}
	for _, j := range l {
		xp0[j] = j.xpTotal()
	}
	m.arranca(s, l...)
	p := m.a.De(l[0].uid)
	m.seg(20)
	// un corte breve en mitad del combate
	l[1].pierde()
	m.seg(15)
	if u := p.hs[l[1].uid].u; !u.P.Gone || !u.Untarget {
		t.Error("el desconectado sigue siendo un blanco")
	}
	if e := l[1].vuelve(); e == nil || e.Run != p.Run {
		t.Fatalf("no recupera la partida: %+v", e)
	}
	n := l[1].r
	m.seg(8)
	if n.Ticks < 60 || n.V.Us[n.V.Me] == nil || n.V.Us[n.V.Me].HP <= 0 && !n.V.Us[n.V.Me].Down {
		t.Errorf("tras volver no recibe la partida: %d instantáneas", n.Ticks)
	}
	if n.V.Prop0.Ack == 0 {
		t.Error("el servidor no procesa sus controles tras volver")
	}
	if len(n.V.M.Salas) == 0 || len(n.V.Salas) == 0 {
		t.Error("ha perdido el avance de las salas")
	}
	// entrar otra vez sin que el servidor se haya enterado del corte (cambio de wifi a datos)
	l[2].r = nil
	if !l[2].conecta(p.Run) {
		t.Fatal("no admite la segunda conexión")
	}
	m.seg(3)
	if l[2].r.V == nil || l[2].r.V.Prop0.Ack == 0 {
		t.Error("la segunda conexión no controla al héroe")
	}
	// todos pierden la conexión a la vez: la partida espera
	tic := 0
	for _, j := range l {
		j.pierde()
	}
	tic = p.W.Tick
	m.seg(60)
	if p.W.Tick > tic+1 {
		t.Errorf("la partida ha seguido sin nadie (%d pasos)", p.W.Tick-tic)
	}
	for _, j := range l {
		if e := j.vuelve(); e == nil {
			t.Fatalf("%s no puede volver", j.nick)
		}
	}
	// uno abandona de verdad: conserva lo ganado y no puede regresar
	m.seg(5)
	m.manda(l[3], l[3].run, "salir", nil)
	m.seg(1)
	m.reposa()
	l[3].sinPartida()
	if l[3].run != "" || m.a.De(l[3].uid) != nil {
		t.Error("sigue dentro tras salir")
	}
	l[3].iguala("salida")
	m.cuadra(l[3])
	if e, err := m.a.Vuelve(bg, l[3].uid); err != nil || e != nil {
		t.Errorf("puede volver a una partida abandonada: %v %v", e, err)
	}
	if !m.acaban(900, l[:3]...) {
		t.Fatalf("la mazmorra no termina:\n%s", strings.Join(p.W.Depura(), "\n"))
	}
	m.reposa()
	for _, j := range l[:3] {
		j.iguala("final")
		m.cuadra(j)
		j.sinPartida()
		if j.xpTotal() <= xp0[j] && j.nivel() < 100 {
			t.Errorf("%s no ha ganado experiencia", j.nick)
		}
		t.Logf("%s: %s", j.nick, j.r.Fin[:min(200, len(j.r.Fin))])
	}
	// quien pierde la conexión en el último instante todavía ve el resumen al volver
	l[0].pierde()
	m.seg(10)
	if e := l[0].vuelve(); e == nil {
		t.Error("no puede volver a ver el resumen")
	} else if m.seg(1); l[0].r.Fin == nil {
		t.Error("al volver no recibe el resumen")
	}
	// el sitio de quien no vuelve se libera
	for _, j := range l {
		m.a.DejaSala(j.uid)
	}
	x := l[3].juega(Destino{Modo: juego.MRegion, Ref: "bosque"})
	l[1].juega(Destino{Modo: juego.MRegion, Ref: "bosque"})
	m.seg(5)
	l[3].pierde()
	m.seg(80)
	if m.a.De(l[3].uid) == nil {
		t.Error("ha perdido su sitio demasiado pronto")
	}
	m.seg(20)
	m.reposa()
	if m.a.De(l[3].uid) != nil {
		t.Error("el sitio no se libera")
	}
	l[3].sinPartida()
	if e := l[3].vuelve(); e != nil {
		t.Errorf("vuelve a %s después de perder el sitio", x.Run)
	}
	l[3].iguala("sitio perdido")
}

// TestBaseCaida: la base de datos deja de responder a mitad de partida y no se pierde ni se duplica nada.
func TestBaseCaida(t *testing.T) {
	m := abre(t)
	l := m.cuatro(8)
	s := m.reune(Destino{Modo: juego.MMazmorra, Ref: "d_tejedora"}, l...)
	a, x := foto(l...)
	m.arranca(s, l...)
	m.seg(12)
	_, err := m.raiz.Exec(`ALTER SCHEMA ` + m.esq + ` RENAME TO ` + m.esq + `_roto`)
	m.ok(err)
	m.hasta(300, func() bool { p := m.a.De(l[0].uid); return p == nil || p.termina_() })
	for i := 0; i < 40; i++ {
		m.paso()
		time.Sleep(20 * time.Millisecond)
	}
	m.seg(150) // la despedida se alarga mientras quede algo por confirmar
	for _, j := range l {
		if j.r.Fin != nil {
			t.Error("se ha dado por guardada una partida sin base de datos")
		}
		if m.a.De(j.uid) == nil {
			t.Fatal("la partida se ha cerrado sin confirmar lo ganado")
		}
	}
	if m.g.Pendientes() == 0 {
		t.Error("no hay nada pendiente con la base caída")
	}
	_, err = m.raiz.Exec(`ALTER SCHEMA ` + m.esq + `_roto RENAME TO ` + m.esq)
	m.ok(err)
	t0 := time.Now()
	for time.Since(t0) < 30*time.Second && (l[0].r.Fin == nil || l[1].r.Fin == nil || l[2].r.Fin == nil || l[3].r.Fin == nil) {
		m.paso()
		time.Sleep(20 * time.Millisecond)
	}
	for _, j := range l {
		if j.r.Fin == nil {
			m.vuelcaEstado(l...)
			t.Fatal("no se ha recuperado tras volver la base de datos")
		}
	}
	m.revisa("base caída", a, x, l...)
}

// TestRepeticion: un mismo lote enviado dos veces (se perdió la confirmación) solo cuenta una.
func TestRepeticion(t *testing.T) {
	m := abre(t)
	j := m.nuevo(1, "mago", 10)
	p := &juego.Plan{Modo: juego.MRegion, Ref: "bosque"}
	m.ok(m.Prepara(bg, j.uid, p))
	_, _, err := m.Incorpora(bg, j.uid, "r1", p, false)
	m.ok(err)
	lote := func() *juego.Lote {
		x := &juego.Lote{XP: 500, Seg: 9}
		x.D.Gold = 777
		x.D.Mats = map[string]int64{"piedra_forja": 3}
		x.D.Items = append(x.D.Items, m.G.Item(juego.Azar(), 3, 10, "arma", m.C.Classes["mago"], "bosque"))
		return x
	}
	antes := j.E.Cur["oro"]
	x := lote()
	for n := 0; n < 5; n++ {
		_, _, err = m.Vuelca(bg, j.uid, "r1", j.h, p, 1, x)
		m.ok(err)
	}
	j.refresca()
	if g := j.E.Cur["oro"] - antes; g != 777 {
		t.Errorf("oro repetido: %d", g)
	}
	n := 0
	for _, it := range j.E.It {
		if it.Rar == 3 && it.Eq == "" {
			n++
		}
	}
	if n != 1 {
		t.Errorf("objetos repetidos: %d", n)
	}
	// un lote antiguo que llega tarde tampoco cuenta
	_, _, err = m.Vuelca(bg, j.uid, "r1", j.h, p, 3, lote())
	m.ok(err)
	_, _, err = m.Vuelca(bg, j.uid, "r1", j.h, p, 2, lote())
	m.ok(err)
	j.refresca()
	if g := j.E.Cur["oro"] - antes; g != 2*777 {
		t.Errorf("oro tras lote atrasado: %d", g)
	}
	m.cuadra(j)
}

func (j *jugador) ult(k string) map[string]any {
	for i := len(j.sal) - 1; i >= 0; i-- {
		if j.sal[i]["k"] == k {
			return j.sal[i]
		}
	}
	return nil
}

func TestSala(t *testing.T) {
	m := abre(t)
	l := append(m.cuatro(20), m.nuevo(5, "cazador", 20), m.nuevo(6, "druida", 2))
	s := m.reune(Destino{Modo: juego.MMazmorra, Ref: "d_vetas"}, l[:4]...)
	if len(s.Cod) != 5 {
		t.Errorf("código %q", s.Cod)
	}
	if _, err := m.a.EntraSala(bg, l[4].uid, s.Cod); err == nil {
		t.Error("entra un quinto jugador")
	}
	if _, err := m.a.EntraSala(bg, l[4].uid, "ZZZZZ"); err == nil {
		t.Error("código inexistente aceptado")
	}
	e := l[3].ult("sala")
	if e == nil || len(e["ms"].([]any)) != 4 || e["cod"] != s.Cod || e["jefe"] != l[0].uid {
		t.Fatalf("estado de la sala: %v", e)
	}
	mi := e["ms"].([]any)[1].(map[string]any)
	if mi["n"] != l[1].nick || mi["c"] != "asesino" || mi["l"].(float64) != 20 || mi["pw"].(float64) <= 0 || mi["look"].(map[string]any)["c"] != "asesino" {
		t.Errorf("tarjeta incompleta: %v", mi)
	}
	// chat con filtro y límite
	m.manda(l[2], s.Run, "chat", map[string]any{"t": "  hola\nmierda de sitio  "})
	m.manda(l[2], s.Run, "chat", map[string]any{"t": "otra vez"})
	m.seg(1)
	c := l[0].ult("chat")
	if c == nil || strings.Contains(fmt.Sprint(c["t"]), "mierda") || strings.Contains(fmt.Sprint(c["t"]), "\n") || !strings.HasPrefix(fmt.Sprint(c["t"]), "hola") {
		t.Errorf("chat: %v", c)
	}
	// solo el líder manda
	m.manda(l[1], s.Run, "act", map[string]any{"d": Destino{Modo: juego.MFosa}})
	m.manda(l[1], s.Run, "echa", map[string]any{"t": l[2].uid})
	m.manda(l[1], s.Run, "empieza", nil)
	m.seg(1)
	if s.act.Modo != juego.MMazmorra || s.N() != 4 || l[1].ult("error") == nil {
		t.Error("un miembro ha dado órdenes de líder")
	}
	// no se empieza sin que todos estén listos
	m.manda(l[0], s.Run, "empieza", nil)
	m.seg(1)
	if l[0].ult("error") == nil || l[0].run != "" {
		t.Error("ha empezado sin estar todos listos")
	}
	// requisitos de cada uno: la dificultad más alta no está abierta
	m.manda(l[0], s.Run, "act", map[string]any{"d": Destino{Modo: juego.MMazmorra, Ref: "d_vetas", Dif: 3}})
	m.seg(0.5)
	for _, j := range l[1:4] {
		m.manda(j, s.Run, "listo", map[string]any{"a": 1})
	}
	m.seg(0.5)
	l[0].sal = nil
	m.manda(l[0], s.Run, "empieza", nil)
	m.espera(func() bool { return l[0].ult("error") != nil })
	if x := l[0].ult("error"); x == nil || !strings.Contains(fmt.Sprint(x["t"]), "Infernal") {
		t.Errorf("requisito no explicado: %v", x)
	}
	// expulsión, traspaso de mando y salida
	m.manda(l[0], s.Run, "echa", map[string]any{"t": l[3].uid})
	m.seg(1)
	if s.N() != 3 || m.a.SalaDe(l[3].uid) != nil || l[3].sala != "" || l[3].ult("fuera") == nil {
		t.Error("la expulsión no funciona")
	}
	m.manda(l[0], s.Run, "jefe", map[string]any{"t": l[1].uid})
	m.seg(0.5)
	if s.Jefe() != l[1].uid {
		t.Error("el mando no se traspasa")
	}
	m.manda(l[1], s.Run, "salir", nil)
	m.seg(0.5)
	if s.Jefe() == l[1].uid || s.N() != 2 {
		t.Error("al salir el líder nadie hereda el mando")
	}
	// listado público y partida rápida
	if len(m.a.Salas("", "")) != 0 {
		t.Error("una sala privada aparece en el listado")
	}
	l0 := l[0]
	if s.Jefe() != l0.uid {
		l0 = l[2]
	}
	m.manda(l0, s.Run, "act", map[string]any{"d": Destino{Modo: juego.MMazmorra, Ref: "d_vetas"}})
	m.manda(l0, s.Run, "pub", map[string]any{"a": 1})
	m.seg(0.5)
	if v := m.a.Salas(juego.MMazmorra, "d_vetas"); len(v) != 1 || v[0].N != 2 || v[0].Cod != s.Cod {
		t.Errorf("listado: %+v", v)
	}
	r, err := m.a.Rapida(bg, l[4].uid, Destino{Modo: juego.MMazmorra, Ref: "d_vetas"})
	m.ok(err)
	if r != s || !l[4].conecta(r.Run) {
		t.Error("la partida rápida no une a la sala pública")
	}
	r2, err := m.a.Rapida(bg, l[3].uid, Destino{Modo: juego.MArena, Ref: "a_bosque"})
	m.ok(err)
	if r2 == s || !r2.Pub {
		t.Error("la partida rápida sin salas no abre una nueva")
	}
	l[3].conecta(r2.Run)
	// un invitado sin nivel se queda fuera con su motivo
	_, err = m.a.EntraSala(bg, l[5].uid, s.Cod)
	m.ok(err)
	l[5].conecta(s.Run)
	m.seg(0.5)
	todos := []*jugador{l[0], l[2], l[4], l[5]}
	for _, j := range todos {
		if j != l0 {
			m.manda(j, s.Run, "listo", map[string]any{"a": 1})
		}
	}
	m.seg(0.5)
	l0.sal = nil
	m.manda(l0, s.Run, "empieza", nil)
	m.espera(func() bool { return l0.ult("error") != nil })
	if x := l0.ult("error"); x == nil || !strings.HasPrefix(fmt.Sprint(x["t"]), l[5].nick+":") {
		t.Errorf("no se dice quién no puede entrar: %v", x)
	}
	for _, j := range todos {
		if j.run != "" {
			t.Error("alguien ha entrado en una partida cancelada")
		}
	}
	// desconexión: conserva el sitio un rato, el mando pasa a otro y después se libera
	l0.pierde()
	m.seg(20)
	if s.N() != 4 || s.Jefe() == l0.uid {
		t.Errorf("tras el corte del líder: %d miembros, jefe %s", s.N(), s.Jefe())
	}
	l0.vuelve()
	m.seg(1)
	if l0.sala != s.Run || s.N() != 4 {
		t.Error("no recupera su sitio en la sala")
	}
	l0.pierde()
	m.seg(80)
	if s.N() != 3 || m.a.SalaDe(l0.uid) != nil {
		t.Error("el sitio del ausente no se libera")
	}
	for _, j := range l {
		m.a.DejaSala(j.uid)
	}
	m.seg(10)
	if m.busca(s.Run) != nil || len(m.a.salas) != 0 {
		t.Errorf("quedan salas abiertas: %d", len(m.a.salas))
	}
}

// espera avanza en tiempo real hasta que se cumple algo.
func (m *mesa) espera(f func() bool) bool {
	t0 := time.Now()
	for time.Since(t0) < 15*time.Second {
		if f() {
			return true
		}
		m.paso()
		time.Sleep(time.Millisecond)
	}
	return false
}

func TestColiseo(t *testing.T) {
	m := abre(t)
	l := m.cuatro(30)
	x := m.nuevo(5, "cazador", 9)
	if err := m.a.Busca(bg, x.uid, "duelo"); err == nil {
		t.Error("compite sin el nivel mínimo")
	}
	antes := map[*jugador]int64{}
	for _, j := range l {
		antes[j] = j.E.Cur["honor"]
	}
	// duelo puntuable
	m.ok(m.a.Busca(bg, l[0].uid, "duelo"))
	if err := m.a.Busca(bg, l[0].uid, "duelo"); err == nil {
		t.Error("está dos veces en la cola")
	}
	m.a.Late()
	m.a.DejaCola(l[0].uid)
	m.ok(m.a.Busca(bg, l[1].uid, "duelo"))
	m.a.Late()
	m.seg(1)
	if l[0].run != "" || l[1].run != "" {
		t.Fatal("empareja con quien ya no busca")
	}
	m.ok(m.a.Busca(bg, l[0].uid, "duelo"))
	m.a.Late()
	if !m.espera(func() bool { return l[0].run != "" && l[1].run != "" }) {
		t.Fatal("no se forma el duelo")
	}
	p := m.a.De(l[0].uid)
	if s0, s1 := p.hs[l[0].uid].f.S, p.hs[l[1].uid].f.S; s0.Lvl != 100 || s1.Lvl != 100 {
		t.Errorf("equipo sin igualar: %d %d", s0.Lvl, s1.Lvl)
	}
	if !m.acaban(600, l[0], l[1]) {
		t.Fatal("el duelo no termina")
	}
	m.reposa()
	g, d := l[0], l[1]
	if !g.final().Ok {
		g, d = d, g
	}
	fg, fd := g.final(), d.final()
	if !fg.Ok || fd.Ok || len(fg.Riv) != 2 {
		t.Fatalf("resultado incoherente: %+v %+v", fg, fd)
	}
	for _, r := range fg.Riv {
		if r.UID == g.uid && (r.R1 <= r.R0 || r.Puesto != 1) || r.UID == d.uid && (r.R1 >= r.R0 || r.Puesto != 2) {
			t.Errorf("valoración: %+v", r)
		}
		t.Logf("duelo · %s puesto %d %d→%d honor %d", r.Nick, r.Puesto, r.R0, r.R1, r.Honor)
	}
	for _, j := range []*jugador{g, d} {
		j.refresca()
		m.cuadra(j)
		j.sinPartida()
		if j.E.Cur["honor"] <= antes[j] {
			t.Errorf("%s no recibe honor", j.nick)
		}
		if m.ptos["jcj_duelo/"+j.uid] == 0 {
			t.Errorf("%s no aparece en la clasificación", j.nick)
		}
	}
	// parejas: dos amigos en sala contra dos sueltos
	s := m.reune(Destino{}, l[0], l[1])
	if err := m.a.Busca(bg, l[0].uid, "duelo"); err == nil {
		t.Error("un grupo busca duelo individual")
	}
	if err := m.a.Busca(bg, l[1].uid, "parejas"); err == nil {
		t.Error("quien no es líder busca rival")
	}
	for _, j := range l {
		j.run, j.r = "", nil
	}
	m.ok(m.a.Busca(bg, l[0].uid, "parejas"))
	m.ok(m.a.Busca(bg, l[2].uid, "parejas"))
	m.ok(m.a.Busca(bg, l[3].uid, "parejas"))
	m.a.Late()
	if !m.espera(func() bool { return l[0].run != "" && l[1].run != "" && l[2].run != "" && l[3].run != "" }) {
		t.Fatal("no se forma el combate por parejas")
	}
	p = m.a.De(l[0].uid)
	if p.P.Eq[l[0].uid] != p.P.Eq[l[1].uid] || p.P.Eq[l[2].uid] != p.P.Eq[l[3].uid] || p.P.Eq[l[0].uid] == p.P.Eq[l[2].uid] {
		t.Errorf("equipos: %v", p.P.Eq)
	}
	// un jugador huye: pierde valoración y el combate sigue o acaba, pero termina
	m.seg(12)
	m.manda(l[3], l[3].run, "salir", nil)
	if !m.acaban(700, l[0], l[1], l[2]) {
		t.Fatal("el combate por parejas no termina")
	}
	m.reposa()
	for _, r := range l[0].final().Riv {
		t.Logf("parejas · %s equipo %d puesto %d huye=%v %d→%d honor %d", r.Nick, r.Eq, r.Puesto, r.Huye, r.R0, r.R1, r.Honor)
		if r.UID == l[3].uid && (!r.Huye || r.Honor != 0) {
			t.Errorf("huida sin consecuencias: %+v", r)
		}
	}
	// amistoso desde la sala: no puntúa y conserva el equipo propio
	r0, _ := m.ValoracionDe(bg, l[0].uid, "duelo")
	m.manda(l[0], s.Run, "act", map[string]any{"d": Destino{Modo: juego.MJcj, Ref: "duelo"}})
	m.seg(0.5)
	m.arranca(s, l[0], l[1])
	if h := m.a.De(l[0].uid).hs[l[0].uid].f; h.S.Lvl != 30 {
		t.Errorf("el amistoso cambia el nivel: %d", h.S.Lvl)
	}
	// el rival se va del todo: gana quien queda sin esperar
	m.seg(12)
	m.manda(l[1], l[1].run, "salir", nil)
	if !m.acaban(10, l[0]) {
		t.Fatal("el amistoso no acaba al quedarse solo")
	}
	if !l[0].final().Ok {
		t.Error("no gana quien se queda")
	}
	if r1, _ := m.ValoracionDe(bg, l[0].uid, "duelo"); r1 != r0 {
		t.Errorf("un amistoso ha puntuado: %d→%d", r0, r1)
	}
}

// TestEquipoEnPartida: los cambios de los menús llegan al héroe al salir del combate; la inactividad expulsa.
func TestEquipoEnPartida(t *testing.T) {
	m := abre(t)
	j := m.nuevo(1, "barbaro", 20)
	e := j.juega(Destino{Modo: juego.MRegion, Ref: "montanas"})
	m.seg(3)
	j.r.Quiet = true // se queda quieto en el campamento
	p := m.a.De(j.uid)
	pod := p.hs[j.uid].f.S.Power
	s, err := m.Llama(bg, j.uid, "equipar", "", js(map[string]any{"h": j.h, "eq": "arma", "it": 0}))
	m.ok(err)
	j.aplica(js(s))
	if len(s.Ch) == 0 {
		t.Error("el cambio de equipo no devuelve el héroe")
	}
	m.a.Equipo(j.uid)
	m.espera(func() bool { return p.hs[j.uid].f.S.Power != pod })
	if x := p.hs[j.uid].f.S.Power; x >= pod {
		t.Errorf("la partida sigue con el equipo antiguo: %d → %d", pod, x)
	}
	// dos viajes seguidos: cambia de región sin quedarse a medias
	j.r.Quiet = false
	e2 := j.juega(Destino{Modo: juego.MRegion, Ref: "bosque"})
	if e2.Run == e.Run {
		t.Error("no ha cambiado de región")
	}
	m.seg(2)
	// abandonar una mazmorra a medias exige confirmarlo
	j.juega(Destino{Modo: juego.MMazmorra, Ref: "d_vetas"})
	m.seg(2)
	if _, err = m.a.Juega(bg, j.uid, Destino{Modo: juego.MRegion, Ref: "bosque"}); err != ErrOcupado {
		t.Errorf("sale de la mazmorra sin avisar: %v", err)
	}
	if _, err = m.a.Juega(bg, j.uid, Destino{Modo: juego.MRegion, Ref: "bosque", Fuerza: true}); err != nil {
		t.Error(err)
	}
	j.run = ""
	// no llega a conectarse: la reserva caduca
	pp := m.a.De(j.uid)
	pp.mu.Lock()
	pp.res[j.uid].at = time.Now().Add(-2 * reservaDur)
	pp.mu.Unlock()
	m.seg(1)
	m.espera(func() bool { x, _ := m.PartidaActiva(bg, j.uid); return x == nil })
	j.sinPartida()
	if m.a.De(j.uid) != nil {
		t.Error("la reserva no caduca")
	}
	// inactividad
	j.juega(Destino{Modo: juego.MMazmorra, Ref: "d_vetas"})
	j.r.Quiet = true
	m.seg(170)
	if m.a.De(j.uid) == nil {
		t.Error("expulsado demasiado pronto")
	}
	avisado := false
	m.hasta(30, func() bool {
		for _, a := range j.av2 {
			avisado = avisado || strings.Contains(a, "inactivo")
		}
		return m.a.De(j.uid) == nil
	})
	if m.a.De(j.uid) != nil || !avisado {
		t.Errorf("inactividad: dentro=%v avisado=%v", m.a.De(j.uid) != nil, avisado)
	}
	m.reposa()
	j.sinPartida()
}

// TestMensajesHostiles: basura, inundación y órdenes imposibles no alteran la partida.
func TestMensajesHostiles(t *testing.T) {
	m := abre(t)
	j, k := m.nuevo(1, "mago", 5), m.nuevo(2, "barbaro", 5)
	e := j.juega(Destino{Modo: juego.MRegion, Ref: "bosque"})
	k.juega(Destino{Modo: juego.MRegion, Ref: "bosque"})
	m.seg(2)
	x := m.busca(e.Run).x.(*Partida)
	u := x.hs[j.uid].u
	r := juego.Azar()
	for i := 0; i < 4000; i++ {
		b := make([]byte, r.Intn(140))
		r.Read(b)
		x.Mensaje(j.uid, int64(r.Intn(14)-2), b)
		x.Mensaje("intruso", red.OpInput, b)
	}
	for _, s := range []string{`{"k":"viaja","a":99999}`, `{"k":"viaja","a":-1}`, `{"k":"don","a":-5}`, `{"k":"don","a":7}`, `{"k":"marca","x":1e308,"y":-1e308}`, `{"k":"marca","x":-3,"y":2}`, `{"k":"gesto","a":-1}`, `{"k":"gesto","a":400}`, `{"k":{}}`, `[]`, `null`, `{"k":"chat","t":"` + strings.Repeat("a", 1900) + `"}`} {
		x.Mensaje(j.uid, red.OpCmd, []byte(s))
		m.seg(0.5)
	}
	m.seg(2)
	// acelerador: treinta y seis controles por paso no hacen correr más
	top := 0.0
	for d := 0; d < 8; d++ {
		p0, t0 := u.Pos, x.W.T
		seq := u.P.Ack
		for i := 0; i < 40; i++ {
			for n := 0; n < 3; n++ {
				in := varios(seq+1, 12, 0)
				for q := range in {
					in[q].MX, in[q].MY = math.Cos(float64(d)*math.Pi/4), math.Sin(float64(d)*math.Pi/4)
				}
				seq += 12
				x.Mensaje(j.uid, red.OpInput, red.PonInputs(in))
			}
			x.Paso()
		}
		v := u.Pos.Dist(p0) / (x.W.T - t0)
		top = math.Max(top, v)
	}
	if top > u.Spd*1.18 || top < u.Spd*0.5 {
		t.Errorf("velocidad con inundación de controles: %.2f m/s (normal %.2f)", top, u.Spd)
	}
	t.Logf("velocidad con inundación de controles: %.2f de %.2f m/s", top, u.Spd)
	if b, _ := json.Marshal(x.W.Depura()); len(b) == 0 {
		t.Error("mundo roto")
	}
}

// TestDesorden: los cambios de una cuenta llegan barajados y duplicados y la copia del cliente acaba igual.
func TestDesorden(t *testing.T) {
	m := abre(t)
	j := m.nuevo(1, "mago", 12)
	p := &juego.Plan{Modo: juego.MRegion, Ref: "bosque"}
	m.ok(m.Prepara(bg, j.uid, p))
	_, _, err := m.Incorpora(bg, j.uid, "r1", p, false)
	m.ok(err)
	var l [][]byte
	ventas, cambios := 0, 0
	r := juego.Azar()
	for n := 1; n <= 40; n++ {
		x := &juego.Lote{XP: int64(r.Intn(900)), Seg: 9}
		x.D.Gold = int64(r.Intn(300))
		x.D.Mats = map[string]int64{"piedra_forja": int64(r.Intn(4)), "polvo_arcano": 1}
		x.D.Items = append(x.D.Items, m.G.Item(r, r.Intn(4), 12, "", m.C.Classes["mago"], "bosque"))
		s, _, err := m.Vuelca(bg, j.uid, "r1", j.h, p, n, x)
		m.ok(err)
		l = append(l, js(s))
		if n%3 == 0 { // operaciones de menú intercaladas
			e, err := m.Entra(bg, j.uid)
			m.ok(err)
			for _, it := range e.It {
				if it.Eq == "" && r.Intn(3) == 0 {
					if s, err := m.Llama(bg, j.uid, "vender", "", js(map[string]any{"its": []int64{it.ID}})); err == nil { // puede habérselo puesto antes
						l = append(l, js(s))
						ventas++
					}
				} else if it.Eq == "" && it.Req <= 12 && r.Intn(4) == 0 {
					if s, err := m.Llama(bg, j.uid, "mejor_equipo", "", js(map[string]any{"h": j.h})); err == nil {
						l = append(l, js(s))
						cambios++
					}
				}
			}
		}
	}
	if ventas < 5 || cambios < 3 {
		t.Errorf("prueba floja: %d ventas y %d cambios de equipo", ventas, cambios)
	}
	base := js(j.E)
	for v := 0; v < 30; v++ {
		e := &juego.Estado{}
		m.ok(json.Unmarshal(base, e))
		j.Pon(e)
		o := append(append([][]byte{}, l...), l[r.Intn(len(l))], l[r.Intn(len(l))])
		r.Shuffle(len(o), func(a, b int) { o[a], o[b] = o[b], o[a] })
		for _, b := range o {
			j.aplica(b)
		}
		j.iguala(fmt.Sprint("orden ", v))
		if t.Failed() {
			break
		}
	}
	t.Logf("%d paquetes", len(l))
}

// TestMismaRegion: viajar a la región en la que ya se está no mueve al héroe ni le quita el mando.
func TestMismaRegion(t *testing.T) {
	m := abre(t)
	j, k := m.nuevo(1, "mago", 12), m.nuevo(2, "cazador", 12)
	e := j.juega(Destino{Modo: juego.MRegion, Ref: "bosque"})
	k.juega(Destino{Modo: juego.MRegion, Ref: "bosque", Con: j.uid})
	m.seg(4)
	p := m.a.De(j.uid)
	u, pos := p.hs[j.uid].u, p.hs[j.uid].u.Pos
	for _, d := range []Destino{{Modo: juego.MRegion, Ref: "bosque"}, {Modo: juego.MRegion, Con: k.uid}} {
		x, err := m.a.Juega(bg, j.uid, d)
		if err != nil || x.Run != e.Run {
			t.Fatalf("viajar a la misma región: %+v %v", x, err)
		}
		n, ack := j.r.Ticks, u.P.Ack
		m.seg(3)
		if p.hs[j.uid].u != u || u.P.Gone || !u.P.Ready {
			t.Fatal("ha perdido el mando de su héroe")
		}
		if j.r.Ticks-n < 20 || u.P.Ack == ack {
			t.Errorf("deja de jugar: %d instantáneas, acuse %d → %d", j.r.Ticks-n, ack, u.P.Ack)
		}
	}
	if u.Pos.Dist(pos) > 60 {
		t.Error("lo ha recolocado")
	}
	if x, err := m.a.Juega(bg, j.uid, Destino{Modo: juego.MRegion, Ref: "bosque", Priv: true}); err != nil || x.Run == e.Run {
		t.Errorf("pedir una región privada debe abrir otra: %+v %v", x, err)
	}
}
