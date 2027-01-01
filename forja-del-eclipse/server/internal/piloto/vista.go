// Package piloto es un jugador automático para PRUEBAS: valida que combates y mecánicas se pueden superar
// usando únicamente la información que recibe un cliente real. No se usa nunca en partidas de jugadores.
package piloto

import (
	"encoding/json"
	"math"

	"forja/internal/content"
	"forja/internal/mapa"
	"forja/internal/red"
	"forja/internal/sim"
)

type V = mapa.Vec

// U es una unidad vista por el cliente.
type U struct {
	ID, Kind, Team, Lvl  int
	Def, Name            string
	P                    V
	Dir, HP, Max, R      float64
	Flags                int
	Dead, Down, Gone     bool
	St                   map[string]float64
	Seen                 float64
	Boss, Hidden, Elite  bool
	Moving               bool
	Owner                int
	QuietUntil, SpawnedT float64
}

type tel struct {
	s    content.Step
	g    sim.Pose
	hit  float64
	t0   float64
	team int
	skip bool
	uid  int
}

type zona struct {
	s      content.Step
	p      V
	team   int
	kind   int
	until  float64
	follow int
}

type proy struct {
	p, v V
	r    float64
	team int
	t0   float64
	end  float64
	home bool
	tgt  int
}

type rayo struct {
	uid            int
	ang, len, w    float64
	turn, t0, tEnd float64
	el             int
}

type mec struct {
	id    int
	k     string
	uid   int
	until float64
	t0    float64
	pts   []V
	ids   []int
	prm   []float64
	fl    map[int]float64
	muros []muro
	skip  bool
	done  bool
}

type muro struct{ a, g, t0, sp, gap, r, cx, cy float64 }

// Prop es un objeto interactivo.
type Prop struct {
	ID   int
	K    string
	P    V
	St   int
	On   bool
	Name string
	Hold float64
	Key  string
	R    float64
	N    int
}

// Vista es el estado que conoce un cliente.
type Vista struct {
	C     *content.Content
	M     *mapa.Mapa
	T     float64
	Me    int
	Us    map[int]*U
	tels  map[int]*tel
	zs    map[int]*zona
	ps    map[int]*proy
	bs    map[int]*rayo
	ms    map[int]*mec
	traps map[int]*zona
	Props map[int]*Prop
	CD    [8]float64 // instante en que está listo
	Dodg  int
	Pots  int
	Rev   int
	Ch    [6]int
	Seen  map[string]int // recuento de sucesos por tipo
	Mecs  map[string][2]int
	Reac  float64 // tiempo de reacción
	Fallo float64 // probabilidad de no ver un aviso
	Rnd   func() float64
	// Goal es un objetivo de movimiento externo (exploración).
	Goal *V
	// Estado de la partida según los avisos del servidor.
	Salas map[int]int
	Obs   map[string]string
	Dones int
	Fin   []any
	Info  []any
	Prop0 red.Propio
	Hecho map[string]int // rótulos y mensajes vistos
	Ack   uint16
}

// Nueva crea una vista vacía.
func Nueva(c *content.Content, m *mapa.Mapa, me int, rnd func() float64) *Vista {
	return &Vista{C: c, M: m, Me: me, Us: map[int]*U{}, tels: map[int]*tel{}, zs: map[int]*zona{}, ps: map[int]*proy{}, bs: map[int]*rayo{}, ms: map[int]*mec{}, traps: map[int]*zona{}, Props: map[int]*Prop{}, Seen: map[string]int{}, Salas: map[int]int{}, Obs: map[string]string{}, Hecho: map[string]int{}, Mecs: map[string][2]int{}, Rnd: rnd, Reac: 0.28, Dodg: 2, Pots: 5}
}

func f(a []any, i int) float64 {
	if i < len(a) {
		if v, ok := a[i].(float64); ok {
			return v
		}
	}
	return 0
}
func n(a []any, i int) int { return int(f(a, i)) }
func str(a []any, i int) string {
	if i < len(a) {
		s, _ := a[i].(string)
		return s
	}
	return ""
}
func lst(a []any, i int) []any {
	if i < len(a) {
		l, _ := a[i].([]any)
		return l
	}
	return nil
}
func pv(a []any, i int) V { return V{X: f(a, i), Y: f(a, i+1)} }

// EvJSON procesa un suceso codificado.
func (v *Vista) EvJSON(b []byte) error {
	var a []any
	if err := json.Unmarshal(b, &a); err != nil {
		return err
	}
	v.Ev(a)
	return nil
}

func (v *Vista) myTeam() int {
	if u := v.Us[v.Me]; u != nil {
		return u.Team
	}
	return 1
}

// Ev procesa un suceso ["k", …].
func (v *Vista) Ev(l []any) {
	if len(l) == 0 {
		return
	}
	k := str(l, 0)
	a := l[1:]
	v.Seen[k]++
	switch k {
	case "s":
		id := n(a, 0)
		u := &U{ID: id, Kind: n(a, 1), Def: str(a, 2), Lvl: n(a, 3), P: pv(a, 4), Dir: f(a, 6), HP: f(a, 7), Max: f(a, 8), Team: n(a, 9), Flags: n(a, 10), Name: str(a, 11), St: map[string]float64{}, R: 0.45, SpawnedT: v.T}
		u.Boss, u.Hidden, u.Down = u.Flags&2 != 0, u.Flags&4 != 0, u.Flags&8 != 0
		u.Elite = len(lst(a, 12)) > 0
		if m := v.C.Unit(u.Def); m != nil {
			u.R = m.R
			if sc := f(a, 13); sc > 0 && u.Kind == int(sim.KMob) {
				u.R = m.R * sc / math.Max(0.01, m.Scale)
			}
		}
		v.Us[id] = u
	case "x":
		if id := n(a, 0); id != v.Me {
			delete(v.Us, id)
		}
	case "k":
		if u := v.Us[n(a, 0)]; u != nil {
			u.Dead, u.HP = true, 0
			if u.ID != v.Me && u.Kind != int(sim.KPlayer) {
				delete(v.Us, u.ID)
			}
		}
	case "D":
		if u := v.Us[n(a, 0)]; u != nil {
			u.Down, u.HP = true, 0
		}
	case "R":
		if u := v.Us[n(a, 0)]; u != nil {
			u.Down, u.Dead, u.P, u.HP = false, false, pv(a, 1), f(a, 4)
		}
	case "sh":
		if u := v.Us[n(a, 0)]; u != nil {
			u.Lvl, u.Max = n(a, 1), f(a, 2)
		}
	case "gn":
		if u := v.Us[n(a, 0)]; u != nil {
			u.Gone = n(a, 1) == 1
		}
	case "t":
		t := &tel{g: sim.Pose{P: pv(a, 2), D: f(a, 4)}, t0: v.T, hit: v.T + f(a, 12), team: n(a, 14), uid: n(a, 15)}
		t.s = content.Step{K: content.KHit, Sh: content.Shape(n(a, 1)), R: f(a, 5), R2: f(a, 6), Ang: f(a, 7), Len: f(a, 8), W: f(a, 9), N: n(a, 10), Full: n(a, 11) == 1}
		t.skip = v.Rnd() < v.Fallo
		v.tels[n(a, 0)] = t
	case "T":
		delete(v.tels, n(a, 0))
	case "z":
		z := &zona{p: pv(a, 1), team: n(a, 10), kind: n(a, 14), until: v.T + f(a, 8), follow: n(a, 11)}
		z.s = content.Step{K: content.KHit, Sh: content.Shape(n(a, 4)), R: f(a, 5), Len: f(a, 6), W: f(a, 7), Ang: f(a, 3)}
		v.zs[n(a, 0)] = z
	case "Z":
		delete(v.zs, n(a, 0))
	case "tr":
		v.traps[n(a, 0)] = &zona{p: pv(a, 1), team: n(a, 5), until: v.T + f(a, 4), s: content.Step{Sh: content.ShCircle, R: f(a, 3)}, kind: 2}
	case "TR":
		delete(v.traps, n(a, 0))
	case "p":
		ang, sp, rng := f(a, 5), f(a, 6), f(a, 7)
		p := &proy{p: pv(a, 3), v: mapa.Pol(ang, sp), r: f(a, 8), t0: v.T, end: v.T + rng/math.Max(1, sp), home: f(a, 11) > 0, tgt: n(a, 10)}
		if u := v.Us[n(a, 1)]; u != nil {
			p.team = u.Team
		} else {
			p.team = 2
		}
		v.ps[n(a, 0)] = p
	case "P":
		if n(a, 4) == 0 {
			delete(v.ps, n(a, 0))
		}
	case "b":
		v.bs[n(a, 0)] = &rayo{uid: n(a, 1), ang: f(a, 2), len: f(a, 3), w: f(a, 4), tEnd: v.T + f(a, 5), el: n(a, 6), turn: f(a, 7), t0: v.T}
	case "bd":
		if b := v.bs[n(a, 0)]; b != nil {
			b.ang, b.len, b.turn, b.t0 = f(a, 1), f(a, 2), f(a, 3), v.T
		}
	case "B-":
		delete(v.bs, n(a, 0))
	case "+":
		if u := v.Us[n(a, 0)]; u != nil {
			u.St[str(a, 1)] = v.T + f(a, 3)
		}
	case "-":
		if u := v.Us[n(a, 0)]; u != nil {
			delete(u.St, str(a, 1))
		}
	case "hv":
		if u := v.Us[n(a, 0)]; u != nil {
			u.Hidden, u.P = false, pv(a, 1)
		}
	case "M":
		m := &mec{id: n(a, 0), k: str(a, 1), uid: n(a, 2), t0: v.T, until: v.T + f(a, 3), fl: map[int]float64{}}
		p := lst(a, 5)
		for i := 0; i+1 < len(p); i += 2 {
			m.pts = append(m.pts, pv(p, i))
		}
		for i := range lst(a, 6) {
			m.ids = append(m.ids, n(lst(a, 6), i))
		}
		for i := range lst(a, 7) {
			m.prm = append(m.prm, f(lst(a, 7), i))
		}
		m.skip = v.Rnd() < v.Fallo
		v.ms[m.id] = m
	case "Mu":
		m := v.ms[n(a, 0)]
		if m == nil {
			return
		}
		b := a[1:]
		switch m.k {
		case "chase", "dark":
			for i := 0; i+1 < len(b) && i/2 < len(m.pts); i += 2 {
				m.pts[i/2] = pv(b, i)
			}
		case "wall":
			if str(b, 0) == "n" {
				m.muros = append(m.muros, muro{a: f(b, 1), g: f(b, 2), t0: v.T + f(b, 3), sp: f(b, 4), gap: f(b, 5), r: f(b, 6), cx: f(b, 7), cy: f(b, 8)})
			}
		case "runes":
			m.fl[n(b, 0)] = f(b, 1)
		case "orbs", "tether":
			m.fl[n(b, 0)] = 1
		}
	case "Mx":
		if m := v.ms[n(a, 0)]; m != nil {
			c := v.Mecs[m.k]
			c[1]++
			if n(a, 1) == 1 {
				c[0]++
			}
			v.Mecs[m.k] = c
			delete(v.ms, n(a, 0))
		}
	case "o":
		p := &Prop{ID: n(a, 0), K: str(a, 1), P: pv(a, 2), St: n(a, 4), On: n(a, 5) == 1, Name: str(a, 6), Hold: f(a, 7), Key: str(a, 8), R: f(a, 9), N: n(a, 10)}
		v.Props[p.ID] = p
	case "cd":
		for i := 1; i <= 7; i++ {
			v.CD[i] = v.T + f(a, i-1)
		}
		v.Dodg, v.Pots, v.Rev = n(a, 7), n(a, 9), n(a, 10)
		for i := 1; i <= 5; i++ {
			v.Ch[i] = n(a, 10+i)
		}
	case "dr":
		if i := n(a, 0); v.M != nil && i < len(v.M.Doors) {
			v.M.PonPuerta(i, n(a, 1) == 1)
		}
	case "tp":
		if u := v.Us[n(a, 0)]; u != nil {
			u.P = pv(a, 1)
		}
	case "sala":
		v.Salas[n(a, 0)] = n(a, 1)
	case "ob":
		v.Obs[str(a, 0)] = str(a, 1)
	case "ob-":
		delete(v.Obs, str(a, 0))
	case "don":
		v.Dones = len(lst(a, 0))
	case "fin":
		v.Fin = a
	case "ban":
		v.Hecho[str(a, 0)+"/"+str(a, 1)]++
	case "msg":
		v.Hecho[str(a, 0)]++
	case "clr":
		v.limpia()
	}
}

func (v *Vista) limpia() {
	v.tels, v.zs, v.ps, v.bs, v.ms, v.traps = map[int]*tel{}, map[int]*zona{}, map[int]*proy{}, map[int]*rayo{}, map[int]*mec{}, map[int]*zona{}
}

// Mapa sustituye el mapa (entrada, reconexión o cambio de piso).
func (v *Vista) Mapa(b []byte) error {
	var o red.MsgMapa
	if err := json.Unmarshal(b, &o); err != nil {
		return err
	}
	m, err := o.Abre()
	if err != nil {
		return err
	}
	v.M, v.Me, v.Info, v.Ack = m, o.Yo, o.Info, o.Ack
	v.Us, v.Props, v.Salas = map[int]*U{}, map[int]*Prop{}, map[int]int{}
	v.limpia()
	return nil
}

// Tick procesa un mensaje OpTick completo.
func (v *Vista) Tick(b []byte) error {
	p, err := red.Lee(b)
	if err != nil {
		return err
	}
	v.Avanza(float64(p.Tick) * sim.DT)
	if len(p.Sucesos) > 0 {
		var l [][]any
		if err := json.Unmarshal(p.Sucesos, &l); err != nil {
			return err
		}
		for _, x := range l {
			v.Ev(x)
		}
	}
	for _, x := range p.Unidades {
		u := v.Us[int(x.ID)]
		if u == nil {
			continue
		}
		u.P, u.Dir, u.Moving = x.P, x.Dir, x.Mueve
		if x.HP >= 0 {
			u.HP = x.HP * u.Max
		}
	}
	p.Sucesos = nil
	v.Prop0 = *p
	if u := v.Us[v.Me]; u != nil {
		u.P, u.HP, u.Max = p.P, p.HP, p.Max
	}
	return nil
}

// Avanza actualiza el reloj y descarta lo caducado.
func (v *Vista) Avanza(t float64) {
	v.T = t
	for k, x := range v.tels {
		if x.hit < t-0.1 {
			delete(v.tels, k)
		}
	}
	for k, x := range v.zs {
		if x.until < t {
			delete(v.zs, k)
		}
	}
	for k, x := range v.traps {
		if x.until < t {
			delete(v.traps, k)
		}
	}
	for k, x := range v.ps {
		if x.end < t {
			delete(v.ps, k)
		}
	}
	for k, x := range v.bs {
		if x.tEnd < t {
			delete(v.bs, k)
		}
	}
}
