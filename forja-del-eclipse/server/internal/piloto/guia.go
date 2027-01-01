package piloto

import (
	"math"
	"strconv"

	"forja/internal/mapa"
	"forja/internal/sim"
)

// mecanismo: objetos que hay que accionar para seguir adelante; con estos no se rinde nunca.
var mecanismo = map[string]bool{"astro": true, "valvula": true, "respiradero": true, "vela": true, "palanca": true, "brasero": true, "lampara": true, "llave": true, "muro": true, "escalera": true}

// Guia dirige al piloto fuera del combate: explora, abre, activa y elige.
type Guia struct {
	P      *Piloto
	Activa bool
	Orden  func(k string, a int)
	Nivel  int // nivel máximo de zona que explora (regiones)
	Evita  map[string]bool

	usado  map[int]int     // intentos por objeto
	hasta  map[int]float64 // no volver a intentarlo antes de…
	visto  map[int]bool    // celdas de 8 m exploradas
	malas  map[int]float64
	lejos  map[int]int // veces que no se ha podido llegar a cada objeto
	meta   V
	metaT  float64
	hayM   bool
	celda  int
	ultP   V
	ultT   float64
	Atasco int
	Usos   map[string]int
	espera float64
	donT   float64
}

// NuevaGuia crea la guía de un piloto.
func NuevaGuia(p *Piloto) *Guia {
	g := &Guia{P: p, Usos: map[string]int{}, Evita: map[string]bool{}}
	g.Reinicia()
	return g
}

// Reinicia olvida lo explorado (mapa nuevo).
func (g *Guia) Reinicia() {
	g.usado, g.hasta, g.visto, g.malas, g.lejos = map[int]int{}, map[int]float64{}, map[int]bool{}, map[int]float64{}, map[int]int{}
	g.hayM, g.metaT = false, 0
}

func (g *Guia) sala(p V) int {
	for i, s := range g.P.V.M.Salas {
		if s.Dentro(p, 0) {
			return i
		}
	}
	return -1
}

// alcanzables son las salas a las que se llega por puertas abiertas.
func (g *Guia) alcanzables(p V) map[int]bool {
	m := g.P.V.M
	if len(m.Salas) == 0 {
		return nil
	}
	i := g.sala(p)
	if i < 0 { // en un pasillo: la sala más cercana con camino
		b := 1e9
		for j, s := range m.Salas {
			if d := s.Centro().Dist(p); d < b && len(m.Ruta(p, m.Cercano(s.Centro(), 0.5, false), 0.4, false, 6000)) > 0 {
				i, b = j, d
			}
		}
	}
	out := map[int]bool{}
	if i < 0 {
		return out
	}
	q := []int{i}
	out[i] = true
	for len(q) > 0 {
		x := q[0]
		q = q[1:]
		for _, d := range m.Salas[x].Doors {
			if dr := m.Doors[d]; !dr.Closed {
				o := dr.A + dr.B - x
				if !out[o] {
					out[o] = true
					q = append(q, o)
				}
			}
		}
	}
	return out
}

func usable(p *Prop) bool {
	switch p.K {
	case "grieta", "trampa", "npc", "mazmorra", "arena", "altar", "mundial", "portal", "salida", "suceso", "hoguera":
		return false
	case "astro":
		return "meta:"+strconv.Itoa(p.St) != p.Key
	case "brasero", "lampara":
		return p.St == 0
	}
	return true
}

// Piensa decide el control del siguiente paso.
func (g *Guia) Piensa() sim.Input {
	p, v := g.P, g.P.V
	me := v.Us[v.Me]
	if me == nil || me.Dead || me.Down {
		return p.Piensa()
	}
	if v.Dones > 0 && v.T > g.donT {
		g.donT = v.T + 2
		if g.Orden != nil {
			g.Orden("don", int(v.Rnd()*float64(v.Dones)))
		}
	}
	p.Filtro = nil
	if len(v.M.Salas) > 0 {
		if al := g.alcanzables(me.P); al != nil {
			p.Filtro = func(u *U) bool {
				s := g.sala(u.P)
				return s < 0 || al[s]
			}
		}
	}
	p.Usa, v.Goal, p.Stay = nil, nil, len(v.M.Salas) > 0 || v.M.Kind == "region" || v.M.Kind == "fosa"
	tg := p.objetivo(me)
	peligro := tg != nil && tg.P.Dist(me.P) < 13
	// objetos útiles
	var best *Prop
	bs := 1e9
	for _, x := range v.Props {
		if !x.On || !usable(x) || (g.usado[x.ID] > 6 && !mecanismo[x.K]) || v.T < g.hasta[x.ID] && !(p.usaID == x.ID && v.T < p.usaT) || g.Evita[x.K] {
			continue
		}
		if p.Filtro != nil && !p.Filtro(&U{P: x.P}) {
			continue
		}
		d := x.P.Dist(me.P)
		if d > 46 && x.K != "escalera" || peligro && !(x.Hold < 0.6 && d < 6) {
			continue
		}
		if d < bs {
			best, bs = x, d
		}
	}
	if best != nil {
		p.Usa = best
		if bs < best.R+1.1 {
			if v.T >= g.hasta[best.ID] {
				g.usado[best.ID]++
				g.Usos[best.K]++
				// cada vez que falla espera algo distinto: si no, puede coincidir siempre con el mismo chorro de vapor
				g.hasta[best.ID] = v.T + best.Hold + 1.2 + 0.9*float64(max(0, g.usado[best.ID]-4)%4)
			}
		}
	}
	if best == nil && tg == nil {
		g.explora(me)
	}
	in := p.Piensa()
	// atasco: si no avanza, cambia de meta
	if v.T-g.ultT > 3 {
		if quieto := me.P.Dist(g.ultP) < 1.2; quieto && best != nil && bs > best.R+1.3 { // todavía no hay camino hasta él
			g.Atasco++
			g.lejos[best.ID]++
			g.hasta[best.ID] = v.T + math.Min(60, 10*float64(g.lejos[best.ID]))
		} else if quieto && v.Goal != nil {
			g.Atasco++
			g.malas[g.celda] = v.T + 60
			g.hayM = false
			if best != nil {
				g.hasta[best.ID] = v.T + 10
			}
		}
		g.ultP, g.ultT = me.P, v.T
	}
	return in
}

func (g *Guia) explora(me *U) {
	p, v := g.P, g.P.V
	m := v.M
	if len(m.Salas) > 0 { // mazmorra: siguiente sala sin superar
		al := g.alcanzables(me.P)
		b, bd := -1, 1e9
		for i := range m.Salas {
			if v.Salas[i] >= 2 || !al[i] || i == 0 || m.Salas[i].Kind == "oculta" {
				continue
			}
			if d := float64(i); d < bd {
				b, bd = i, d
			}
		}
		if b >= 0 {
			q := m.Cercano(m.Salas[b].Centro(), 0.6, false)
			if v.Salas[b] == 1 && me.P.Dist(q) < 2.5 { // dentro y sin enemigos a la vista: rodea la sala
				s := m.Salas[b]
				q = m.Cercano(V{X: float64(s.X) + v.Rnd()*float64(s.W), Y: float64(s.Y) + v.Rnd()*float64(s.H)}, 0.6, false)
			}
			v.Goal = &q
			p.MaxRuta = 30000
		}
		return
	}
	if m.Kind != "region" && m.Kind != "fosa" {
		return
	}
	c := func(q V) int { return int(q.Y)/8*4096 + int(q.X)/8 }
	for dy := -1; dy <= 1; dy++ {
		for dx := -1; dx <= 1; dx++ {
			g.visto[c(me.P.Add(V{X: float64(dx) * 6, Y: float64(dy) * 6}))] = true
		}
	}
	if g.hayM && (me.P.Dist(g.meta) < 3 || v.T > g.metaT) {
		g.hayM = false
		g.visto[g.celda] = true
	}
	if !g.hayM {
		bd := 1e9
		for y := 0; y < m.H/8; y++ {
			for x := 0; x < m.W/8; x++ {
				q := V{X: float64(x)*8 + 4, Y: float64(y)*8 + 4}
				k := c(q)
				if g.visto[k] || g.malas[k] > v.T {
					continue
				}
				if g.Nivel > 0 && m.NivelEn(q) > g.Nivel {
					continue
				}
				f := m.Cercano(q, 0.6, false)
				if f.Dist(q) > 4 {
					g.visto[k] = true
					continue
				}
				d := f.Dist(me.P) + v.Rnd()*6
				if d < bd {
					bd, g.meta, g.celda = d, f, k
				}
			}
		}
		if bd > 1e8 {
			g.visto = map[int]bool{}
			return
		}
		g.hayM, g.metaT = true, v.T+math.Max(12, bd/p.Spd*3)
		if len(m.Ruta(me.P, g.meta, 0.4, false, 60000)) == 0 {
			g.malas[g.celda] = v.T + 9999
			g.hayM = false
			return
		}
	}
	p.MaxRuta = 60000
	q := g.meta
	v.Goal = &q
}

var _ = mapa.Suelo
