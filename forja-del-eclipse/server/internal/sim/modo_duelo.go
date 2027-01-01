package sim

import (
	"math"

	"forja/internal/mapa"
)

// ModoDuelo es el combate entre héroes: duelos por rondas o todos contra todos.
type ModoDuelo struct {
	base
	Asigna  map[string]int // UID → equipo
	Equipos int
	FFA     bool
	Meta    int // rondas o bajas para ganar
	Marc    []int
	Ronda   int
	Kills   map[string]int
	Muertes map[string]int
	estado  int // 0 esperando, 1 cuenta atrás, 2 combate, 3 pausa
	next    float64
	ini     float64
	limite  float64
	radio   float64
	vuelta  map[*Unit]float64
	Ranked  bool
}

const (
	duAnilloIni = 60.0
	duAnilloDur = 45.0
	duAnilloMin = 4.5
)

func (m *ModoDuelo) Start(w *World) {
	m.t0 = w.T
	m.Marc = make([]int, max(m.Equipos, 1))
	m.Kills, m.Muertes, m.vuelta = map[string]int{}, map[string]int{}, map[*Unit]float64{}
	m.radio = w.M.Radius
	w.NoRise = true
	w.Quieto = true
	m.next = w.T + 25
	w.Ob("duelo", "Esperando a los combatientes", 0, 0, m.next, "duelo")
}

func (m *ModoDuelo) equipo(u *Unit) int { return m.Asigna[u.P.S.UID] }

func (m *ModoDuelo) coloca(w *World) {
	w.projs, w.zones, w.traps, w.beams, w.execs = nil, nil, nil, nil, nil
	w.evAll("clr")
	for _, u := range append([]*Unit{}, w.Units...) {
		if u.Kind == KPet && !u.Dead {
			w.Remove(u, "fin")
		}
	}
	for _, p := range w.Players {
		if p.P.Gone {
			continue
		}
		for len(p.Effs) > 0 {
			w.dropEff(p, p.Effs[0].ID, false)
		}
		p.Shields = nil
		for i := range p.P.CD {
			p.P.reset(i, w)
		}
		p.P.Dodges = DodgeMax
		p.P.Res = p.P.S.Class.Res.Start
		p.Pos = m.Spawn(w, p)
		w.recalc(p)
		w.reviveUnit(p, nil, 1)
		w.Teleporta(p, p.Pos)
	}
}

func (m *ModoDuelo) cuenta(w *World, t float64) {
	m.estado, m.next = 1, w.T+t
	w.Quieto = true
	w.Amb("quieto", 1, 0)
	m.radio = w.M.Radius
	w.Amb("anillo", 0, 0)
	txt := "Ronda " + itoa(m.Ronda)
	if m.FFA {
		txt = "Todos contra todos"
	}
	w.Banner(txt, "", "cuenta")
	w.Ob("duelo", txt, 0, 0, m.next, "cuenta")
}

func (m *ModoDuelo) puntos(w *World) {
	for _, p := range w.Players {
		m.pt(w, p, nil)
	}
	var a []any
	for _, x := range m.Marc {
		a = append(a, x)
	}
	w.evAll("mar", a, m.Meta)
}

func (m *ModoDuelo) pt(w *World, p, to *Unit) {
	a := []any{p.ID, p.Name, m.equipo(p), m.Kills[p.P.S.UID], m.Muertes[p.P.S.UID]}
	if to != nil {
		w.evTo(to, "pt", a...)
	} else {
		w.evAll("pt", a...)
	}
}

func (m *ModoDuelo) Sincroniza(w *World, u *Unit) {
	for _, p := range w.Players {
		m.pt(w, p, u)
	}
	var a []any
	for _, x := range m.Marc {
		a = append(a, x)
	}
	w.evTo(u, "mar", a, m.Meta)
}

func (m *ModoDuelo) presentes(w *World) map[int]int {
	c := map[int]int{}
	for _, p := range w.Players {
		if !p.P.Gone {
			c[m.equipo(p)]++
		}
	}
	return c
}

func (m *ModoDuelo) Tick(w *World) {
	if m.cierra(w) {
		return
	}
	switch m.estado {
	case 0:
		if len(w.presentes()) >= len(m.Asigna) && w.listos(m.next) || w.T >= m.next {
			if len(m.presentes(w)) < 2 {
				m.termina(w, "abandono")
				return
			}
			m.Ronda = 1
			m.coloca(w)
			m.cuenta(w, 5)
			m.puntos(w)
		}
	case 1:
		if w.T >= m.next {
			m.estado, m.ini = 2, w.T
			w.Quieto = false
			w.Amb("quieto", 0, 0)
			w.Banner("¡A la lucha!", "", "lucha")
			t := 150.0
			if m.FFA {
				t = 300
			}
			m.limite = w.T + t
			w.Ob("duelo", "Derrota a tus rivales", 0, 0, m.limite, "duelo")
		}
	case 2:
		m.lucha(w)
	case 3:
		if w.T >= m.next {
			m.Ronda++
			m.coloca(w)
			m.cuenta(w, 4)
		}
	}
}

func (m *ModoDuelo) lucha(w *World) {
	quedan := map[int]bool{}
	for _, p := range w.Players {
		quedan[m.equipo(p)] = true
	}
	if len(quedan) < 2 { // el rival se ha ido para siempre
		m.termina(w, "abandono")
		return
	}
	if len(m.presentes(w)) < 2 { // el rival no está: gana quien queda
		if m.vuelta[nil] == 0 {
			m.vuelta[nil] = w.T + 20
			w.Ob("duelo", "Rival desconectado: esperando su regreso", 0, 0, w.T+20, "duelo")
		} else if w.T >= m.vuelta[nil] {
			m.termina(w, "abandono")
		}
	} else if m.vuelta[nil] != 0 {
		delete(m.vuelta, nil)
		w.Ob("duelo", "Derrota a tus rivales", 0, 0, m.limite, "duelo")
	}
	if m.FFA {
		for p, t := range m.vuelta {
			if p != nil && w.T >= t {
				delete(m.vuelta, p)
				if !p.P.Gone {
					p.Pos = m.Spawn(w, p)
					w.reviveUnit(p, nil, 1)
					w.Teleporta(p, p.Pos)
					w.evTo(p, "ob-", "vuelta")
				}
			}
		}
	} else if t := w.T - m.ini; t > duAnilloIni { // el anillo se cierra para que nadie se esconda
		if m.radio == w.M.Radius {
			m.radio = w.M.Radius - 0.001
			w.Banner("El eclipse se cierra", "Permanece dentro del anillo", "aviso")
			w.Amb("anillo", duAnilloMin, duAnilloDur)
		}
		k := math.Min(1, (t-duAnilloIni)/duAnilloDur)
		m.radio = w.M.Radius + (duAnilloMin-w.M.Radius)*k
		if w.Tick%10 == 0 {
			for _, p := range w.alivePlayers() {
				if p.Pos.Dist(w.M.Center) > m.radio {
					w.loseHP(p, 0)
					w.hurt(w.env(p.Lvl), p, Hit{Flat: p.MaxHP * 0.05, Dot: true, Proc: true, Fix: true, Tag: "anillo"})
				}
			}
		}
	}
	if w.T >= m.limite {
		if m.FFA {
			m.termina(w, "tiempo")
			return
		}
		m.gana(w, m.masVida(w))
	}
}

func (m *ModoDuelo) masVida(w *World) int {
	s := map[int]float64{}
	for _, p := range w.Players {
		if p.Alive() {
			s[m.equipo(p)] += p.Pct()
		}
	}
	b, bv := -1, -1.0
	for e := range m.Marc {
		if s[e] > bv {
			b, bv = e, s[e]
		}
	}
	return b
}

func (m *ModoDuelo) gana(w *World, e int) {
	if m.estado != 2 {
		return
	}
	m.estado = 3
	if e >= 0 {
		m.Marc[e]++
	}
	m.puntos(w)
	if e >= 0 && m.Marc[e] >= m.Meta {
		m.termina(w, "victoria")
		return
	}
	m.next = w.T + 3.5
	w.Quieto = true
	w.Amb("quieto", 1, 0)
	w.Banner("Fin de la ronda", "", "ronda")
	w.Ob("duelo", "Siguiente ronda", 0, 0, m.next, "duelo")
}

func (m *ModoDuelo) termina(w *World, why string) {
	best, bv := -1, -1
	pres := m.presentes(w)
	for e, v := range m.Marc {
		if why == "abandono" && pres[e] == 0 {
			continue
		}
		if v > bv || (v == bv && pres[e] > pres[best]) {
			best, bv = e, v
		}
	}
	w.Quieto = true
	m.acaba(w, Fin{Ok: true, Why: why, Team: best, Score: max(0, bv)}, 2.5)
}

func (m *ModoDuelo) Killed(w *World, u, by *Unit) {
	if u.Kind != KPlayer || m.estado != 2 {
		return
	}
	m.Muertes[u.P.S.UID]++
	if by != nil && by.Kind == KPlayer && by != u {
		m.Kills[by.P.S.UID]++
		w.note(Note{K: "baja_jcj", P: by, U: u})
		if m.FFA {
			m.Marc[m.equipo(by)]++
		}
	}
	m.puntos(w)
	if m.FFA {
		m.vuelta[u] = w.T + 4
		w.evTo(u, "ob", "vuelta", "Vuelves al combate", 0.0, 0.0, 4.0, "duelo")
		if by != nil && by.P != nil && m.Marc[m.equipo(by)] >= m.Meta {
			m.termina(w, "victoria")
		}
		return
	}
	vivos := map[int]int{}
	for _, p := range w.Players {
		if p.Alive() && !p.P.Gone {
			vivos[m.equipo(p)]++
		}
	}
	if len(vivos) <= 1 {
		g := -1
		for e := range vivos {
			g = e
		}
		m.gana(w, g)
	}
}

func (m *ModoDuelo) Interact(*World, *Unit, *Prop) {}

func (m *ModoDuelo) Joined(w *World, p *Unit) {
	p.Team = uint8(10 + m.equipo(p))
	p.P.Potions, p.P.Revives = 0, 0
	m.puntos(w)
}

func (m *ModoDuelo) Spawn(w *World, p *Unit) V {
	e := m.equipo(p)
	k := 0
	for _, x := range w.Players {
		if x == p {
			break
		}
		if m.equipo(x) == e {
			k++
		}
	}
	if m.FFA {
		best, bd := w.M.Center, -1.0
		for i := 0; i < 16; i++ {
			q := w.M.Cercano(w.M.Center.Add(mapa.Pol(float64(i)*math.Pi/8, w.M.Radius*0.78)), 0.5, false)
			d := 1e9
			for _, x := range w.Players {
				if x != p && x.Alive() && !x.P.Gone {
					d = math.Min(d, x.Pos.Dist(q))
				}
			}
			if d > 1e8 {
				d = float64((i*7 + e*5) % 16)
			}
			if d > bd {
				best, bd = q, d
			}
		}
		return best
	}
	var q V
	for _, x := range w.M.POIs {
		if x.K == "inicio" && x.I == e%max(1, m.Equipos) {
			q = x.Pos()
		}
	}
	d := q.Sub(w.M.Center).Norm()
	return w.M.Cercano(q.Add(mapa.Pol(d.Ang()+math.Pi/2, (float64(k)-0.5)*2.4*b2f(m.Equipos*2 <= len(m.Asigna)))), 0.5, false)
}

func b2f(b bool) float64 {
	if b {
		return 1
	}
	return 0
}

func (m *ModoDuelo) Info(w *World) []any {
	k := "duelo"
	if m.FFA {
		k = "ffa"
	}
	return []any{"jcj", k, w.M.Theme, 100, 0, m.Meta}
}
