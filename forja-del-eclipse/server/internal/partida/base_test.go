package partida

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"sort"
	"sync"
	"testing"
	"time"

	_ "github.com/jackc/pgx/v5/stdlib"

	"forja/internal/content"
	"forja/internal/copia"
	"forja/internal/juego"
	"forja/internal/piloto"
	"forja/internal/prueba"
	"forja/internal/red"
	"forja/internal/rpg"
	"forja/internal/sim"
)

func dsn() string {
	if s := os.Getenv("FORJA_DB"); s != "" {
		return s
	}
	return "postgres://forja@127.0.0.1:5433/pruebas"
}

// mesa es un servidor en miniatura: aloja partidas y salas y reparte los mensajes, sin red de por medio.
type mesa struct {
	*juego.Juego
	t    testing.TB
	raiz *sql.DB
	esq  string
	g    *juego.Guardador
	a    *Anfitrion
	mu   sync.Mutex
	off  time.Duration
	al   []*alojada
	n    int
	js   map[string]*jugador
	ptos map[string]int64
	anun []string
}

type alojada struct {
	run  string
	x    Alojado
	paso int
	fin  bool
}

type msg struct {
	run string
	op  int64
	b   []byte
}

// jugador es un cliente completo: su copia de la cuenta, su piloto y sus buzones.
type jugador struct {
	copia.Copia
	m     *mesa
	uid   string
	nick  string
	h     int64
	mu    sync.Mutex
	in    []msg // servidor → cliente
	out   []msg // cliente → servidor
	r     *piloto.Remoto
	run   string // partida a la que está conectado
	sala  string // sala a la que está conectado
	avis  []aviso
	sal   []map[string]any // mensajes de la sala
	av2   []string
	corta bool // sin conexión
}

type aviso struct {
	cod int
	as  string
	v   any
}

type enchufe struct {
	m   *mesa
	run string
}

func (e *enchufe) Manda(uid string, op int64, b []byte) {
	if j := e.m.js[uid]; j != nil {
		j.mu.Lock()
		if !j.corta {
			j.in = append(j.in, msg{e.run, op, append([]byte(nil), b...)})
		}
		j.mu.Unlock()
	}
}

func (e *enchufe) Echa(uid string) {
	if j := e.m.js[uid]; j != nil {
		j.mu.Lock()
		if j.run == e.run {
			j.run = ""
		}
		if j.sala == e.run {
			j.sala = ""
		}
		j.mu.Unlock()
	}
}

func (m *mesa) Aloja(x Alojado) (string, error) {
	m.mu.Lock()
	m.n++
	run := fmt.Sprintf("partida-%d", m.n)
	m.al = append(m.al, &alojada{run: run, x: x})
	m.mu.Unlock()
	x.Abre(run, &enchufe{m, run})
	return run, nil
}

func (m *mesa) Avisa(uid string, cod int, as string, v any) {
	if j := m.js[uid]; j != nil {
		j.mu.Lock()
		if !j.corta {
			j.avis = append(j.avis, aviso{cod, as, v})
		}
		j.mu.Unlock()
	}
}

func (m *mesa) Anuncia(as string, v any) {
	m.mu.Lock()
	m.anun = append(m.anun, as)
	m.mu.Unlock()
}

func (m *mesa) SaleDeGremio(uid, g string) {}
func (m *mesa) EnLinea(uid string) bool    { return false }

func (m *mesa) Puntua(tabla, uid, nick string, p, s int64, x map[string]any) {
	m.mu.Lock()
	m.ptos[tabla+"/"+uid] = max(m.ptos[tabla+"/"+uid], p)
	m.mu.Unlock()
}

func (m *mesa) avanza(d time.Duration) {
	m.mu.Lock()
	m.off += d
	m.mu.Unlock()
}

func abre(t testing.TB) *mesa {
	t.Helper()
	ct, err := content.Load()
	if err != nil {
		t.Fatal(err)
	}
	ctx := context.Background()
	raiz, err := sql.Open("pgx", dsn())
	if err != nil {
		t.Fatal(err)
	}
	if err = raiz.PingContext(ctx); err != nil {
		if os.Getenv("FORJA_DB") == "" {
			t.Skipf("sin base de datos de pruebas (FORJA_DB): %v", err)
		}
		t.Fatal(err)
	}
	esq := fmt.Sprintf("p_%d_%d", time.Now().UnixNano(), rand.Intn(1e6))
	if _, err = raiz.Exec(`CREATE SCHEMA ` + esq); err != nil {
		t.Fatal(err)
	}
	db, err := sql.Open("pgx", dsn()+"?search_path="+esq+"%2Cpublic")
	if err != nil {
		t.Fatal(err)
	}
	db.SetMaxOpenConns(16)
	if _, err = juego.Migra(ctx, db); err != nil {
		t.Fatal(err)
	}
	m := &mesa{Juego: juego.Nuevo(ct, db), t: t, raiz: raiz, esq: esq, js: map[string]*jugador{}, ptos: map[string]int64{}}
	m.Juego.Ext = m
	m.Juego.Log = func(f string, a ...any) { t.Logf("LOG "+f, a...) }
	m.Juego.Ahora = func() time.Time {
		m.mu.Lock()
		defer m.mu.Unlock()
		return time.Now().Add(m.off)
	}
	m.g = juego.NuevoGuardador(m.Juego)
	m.a = Nuevo(m.Juego, m.g, m)
	t.Cleanup(func() {
		m.g.Termina(20 * time.Second)
		db.Close()
		_, _ = raiz.Exec(`DROP SCHEMA ` + esq + ` CASCADE`)
		raiz.Close()
	})
	return m
}

var bg = context.Background()

func (m *mesa) ok(err error) {
	m.t.Helper()
	if err != nil {
		m.t.Fatal(err)
	}
}

func js(v any) json.RawMessage {
	b, err := json.Marshal(v)
	if err != nil {
		panic(err)
	}
	return b
}

// nuevo da de alta a un jugador con un héroe del nivel indicado y equipo propio de ese nivel.
func (m *mesa) nuevo(n int, clase string, lvl int) *jugador {
	m.t.Helper()
	uid := fmt.Sprintf("00000000-0000-4000-8000-%012d", n)
	nick := fmt.Sprintf("Forjado%d", n)
	m.ok(m.Alta(bg, uid, nick))
	_, err := m.Op(bg, uid, "prueba", "", func(t *juego.Tx) error { t.D.Des = append(t.D.Des, clase); return nil })
	m.ok(err)
	s, err := m.Llama(bg, uid, "heroe_crear", "", js(map[string]any{"n": "Aldara", "c": clase, "l": rpg.Look{}}))
	m.ok(err)
	h := s.Ch[0].ID
	if lvl > 1 {
		m.sube(uid, h, clase, lvl, int64(n))
	}
	j := &jugador{m: m, uid: uid, nick: nick, h: h}
	m.js[uid] = j
	j.refresca()
	return j
}

// sube equipa a un héroe como si hubiera llegado jugando hasta ese nivel.
func (m *mesa) sube(uid string, h int64, clase string, lvl int, seed int64) {
	m.t.Helper()
	m.ok(prueba.Sube(bg, m.Juego, uid, h, clase, lvl, seed))
}

// refresca pide el estado completo de la cuenta, como al abrir el juego.
func (j *jugador) refresca() {
	j.m.t.Helper()
	e, err := j.m.Entra(bg, j.uid)
	j.m.ok(err)
	j.Pon(e)
}

// aplica incorpora un paquete de cambios a la copia local.
func (j *jugador) aplica(b []byte) {
	if err := j.Aplica(b); err != nil {
		j.m.t.Error(err)
	}
}

// iguala comprueba que la copia local coincide con lo guardado en el servidor.
func (j *jugador) iguala(que string) {
	j.m.t.Helper()
	e, err := j.m.Entra(bg, j.uid)
	j.m.ok(err)
	for _, d := range j.Diferencias(e) {
		j.m.t.Errorf("%s · %s: %s", que, j.nick, d)
	}
	j.Pon(e)
}

// cuadra comprueba el libro de movimientos.
func (m *mesa) cuadra(j *jugador) {
	m.t.Helper()
	if err := prueba.Cuadra(bg, m.DB, j.uid); err != nil {
		m.t.Errorf("%s: %v", j.nick, err)
	}
}

// hoja reconstruye la hoja de combate a partir de la copia local, como hará el cliente.
func (j *jugador) hoja() *sim.Sheet {
	var ch *juego.HeroeVista
	for _, c := range j.E.Ch {
		if c.ID == j.h {
			ch = c
		}
	}
	var its []*rpg.Item
	for _, it := range j.E.It {
		if it.Eq != "" && it.Char == j.h {
			its = append(its, it.Item)
		}
	}
	return rpg.Build(j.m.C, ch.Char, its, nil)
}

// conecta une al jugador a una partida (como join_match).
func (j *jugador) conecta(run string) bool {
	x := j.m.busca(run)
	if x == nil || !x.x.Admite(j.uid) {
		return false
	}
	_, sala := x.x.(*Sala)
	j.mu.Lock()
	if sala {
		j.sala = run
	} else {
		j.run = run
		j.r = piloto.NuevoRemoto(j.m.C, j.hoja(), int64(len(run))+j.h, func(op int64, b []byte) {
			j.mu.Lock()
			if !j.corta {
				j.out = append(j.out, msg{run, op, append([]byte(nil), b...)})
			}
			j.mu.Unlock()
		})
		j.r.Nivel = j.nivel() + 3
		j.r.Datos = j.aplica
		j.r.Aviso = func(s string) { j.av2 = append(j.av2, s) }
	}
	j.mu.Unlock()
	x.x.Entra(j.uid)
	return true
}

func (j *jugador) nivel() int {
	for _, c := range j.E.Ch {
		if c.ID == j.h {
			return c.Lvl
		}
	}
	return 0
}

func (m *mesa) busca(run string) *alojada {
	m.mu.Lock()
	defer m.mu.Unlock()
	for _, x := range m.al {
		if x.run == run && !x.fin {
			return x
		}
	}
	return nil
}

func (m *mesa) manda(j *jugador, run, k string, v map[string]any) {
	if v == nil {
		v = map[string]any{}
	}
	v["k"] = k
	j.mu.Lock()
	j.out = append(j.out, msg{run, red.OpCmd, js(v)})
	j.mu.Unlock()
}

// recibe atiende los mensajes y avisos pendientes de un jugador.
func (j *jugador) recibe() {
	j.mu.Lock()
	in, av := j.in, j.avis
	j.in, j.avis = nil, nil
	j.mu.Unlock()
	rand.Shuffle(len(av), func(a, b int) { av[a], av[b] = av[b], av[a] }) // los avisos pueden llegar en desorden
	for _, x := range in {
		if x.op == red.OpSala {
			var v map[string]any
			_ = json.Unmarshal(x.b, &v)
			j.sal = append(j.sal, v)
			continue
		}
		if j.r != nil {
			j.r.Recibe(x.op, x.b)
			if j.r.Err != nil {
				j.m.t.Fatalf("%s: mensaje ilegible: %v", j.nick, j.r.Err)
			}
		}
	}
	for _, a := range av {
		switch a.cod {
		case juego.AvDatos:
			j.aplica(js(a.v))
		case juego.AvPartida:
			if e, ok := a.v.(*Entrada); ok && !j.conecta(e.Run) {
				j.m.t.Errorf("%s no puede entrar en %s", j.nick, e.Run)
			}
		default:
			j.av2 = append(j.av2, fmt.Sprintf("%d/%s/%s", a.cod, a.as, js(a.v)))
		}
	}
}

// paso avanza 50 ms para todos.
func (m *mesa) paso() {
	for _, j := range m.orden() {
		j.recibe()
		if j.r != nil && j.run != "" && !j.corta {
			j.r.Juega()
		}
		j.mu.Lock()
		out := j.out
		j.out = nil
		j.mu.Unlock()
		for _, x := range out {
			if a := m.busca(x.run); a != nil {
				a.x.Mensaje(j.uid, x.op, x.b)
			}
		}
	}
	m.mu.Lock()
	l := append([]*alojada{}, m.al...)
	m.mu.Unlock()
	for _, a := range l {
		if a.fin {
			continue
		}
		if a.paso++; a.paso%(20/a.x.Ritmo()) != 0 {
			continue
		}
		if !a.x.Paso() {
			a.fin = true
			if p, ok := a.x.(*Partida); ok {
				m.a.Cierra(p)
			}
		}
	}
}

func (m *mesa) orden() []*jugador {
	var l []*jugador
	for _, j := range m.js {
		l = append(l, j)
	}
	sort.Slice(l, func(a, b int) bool { return l[a].uid < l[b].uid })
	return l
}

// hasta juega hasta que se cumple f o pasan max segundos de partida.
func (m *mesa) hasta(max float64, f func() bool) bool {
	for i := 0; i < int(max*20); i++ {
		if f() {
			return true
		}
		m.paso()
	}
	return f()
}

// reposa deja que terminen los guardados en curso (tiempo real) y entrega sus respuestas.
func (m *mesa) reposa() {
	for i := 0; i < 400; i++ {
		m.paso()
		if m.g.Pendientes() == 0 {
			break
		}
		time.Sleep(5 * time.Millisecond)
	}
	for i := 0; i < 6; i++ {
		m.paso()
		time.Sleep(2 * time.Millisecond)
	}
}

// acaban espera al resumen final de todos.
func (m *mesa) acaban(max float64, l ...*jugador) bool {
	return m.hasta(max, func() bool {
		for _, j := range l {
			if j.r == nil || j.r.Fin == nil {
				if j.r != nil && j.m.a.De(j.uid) != nil && j.m.a.De(j.uid).termina_() {
					time.Sleep(time.Millisecond) // solo falta el guardado
				}
				return false
			}
		}
		return true
	})
}

func (j *jugador) sinPartida() {
	j.m.t.Helper()
	x, err := j.m.PartidaActiva(bg, j.uid)
	j.m.ok(err)
	if x != nil {
		j.m.t.Errorf("%s sigue anotado en %s (%s)", j.nick, x.Partida, x.Modo)
	}
}

func (j *jugador) final() *Final {
	var f Final
	f.Tot = nil
	if err := json.Unmarshal(j.r.Fin, &f); err != nil {
		j.m.t.Fatalf("resumen ilegible: %v", err)
	}
	return &f
}

// varios crea n controles seguidos que avanzan en una dirección.
func varios(seq uint16, n int, dir float64) []sim.Input {
	var l []sim.Input
	for i := 0; i < n; i++ {
		l = append(l, sim.Input{Seq: seq + uint16(i), MX: 1, Slot: -1, Dir: dir})
	}
	return l
}

// vuelcaEstado describe dónde está cada jugador cuando algo no termina.
func (m *mesa) vuelcaEstado(l ...*jugador) {
	m.t.Helper()
	for _, j := range l {
		p := m.a.De(j.uid)
		if p == nil {
			m.t.Logf("%s sin partida (conectado a %q) avisos=%v", j.nick, j.run, j.av2)
			continue
		}
		p.mu.Lock()
		h := p.hs[j.uid]
		m.t.Logf("%s en %s conectado a %q T=%.1f reloj=%.1f cerrada=%v fin=%+v reservas=%d huecos=%d", j.nick, p.Run, j.run, p.W.T, p.reloj, p.cerrada, p.W.End, len(p.res), len(p.hs))
		if h != nil {
			m.t.Logf("   con=%v vuelo=%v vivo=%v caído=%v pos=%v vida=%.0f/%.0f resumen=%v", h.con, h.vuelo, h.u.Alive(), h.u.Down, h.u.Pos, h.u.HP, h.u.MaxHP, h.final != nil)
		}
		for _, u := range p.W.Units {
			if u.B != nil {
				m.t.Logf("   jefe %s vida %.2f muerto=%v fase=%d inv=%v", u.Name, u.Pct(), u.Dead, u.B.Phase, u.Invul())
			}
		}
		p.mu.Unlock()
	}
	m.t.Logf("guardados pendientes: %d", m.g.Pendientes())
}
