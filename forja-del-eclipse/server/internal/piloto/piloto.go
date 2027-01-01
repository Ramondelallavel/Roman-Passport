package piloto

import (
	"math"
	"sort"

	"forja/internal/content"
	"forja/internal/mapa"
	"forja/internal/sim"
)

// Piloto controla un héroe.
type Piloto struct {
	V      *Vista
	S      *sim.Sheet
	Spd    float64
	Res    float64
	Pref   float64
	LockT  float64
	seq    uint16
	next   float64
	last   sim.Input
	strafe float64
	Tgt    int
	path   []V
	pathAt float64
	Stay   bool // no busca enemigos lejanos
	NoAtk  bool
	useAt  float64
	// Filtro descarta objetivos (por ejemplo, enemigos tras una puerta cerrada).
	Filtro  func(*U) bool
	Usa     *Prop // objeto que se quiere usar
	usaID   int
	usaT    float64
	MaxRuta int
}

// NuevoPiloto crea el piloto de un héroe.
func NuevoPiloto(v *Vista, s *sim.Sheet) *Piloto {
	p := &Piloto{V: v, S: s, Spd: s.Spd * (1 + s.Base[content.MS]/100), Pref: 1.7, strafe: 1}
	if len(s.Basic) > 0 && s.Basic[0].Rng > 4 {
		p.Pref = 7
	}
	if v.Rnd() < 0.5 {
		p.strafe = -1
	}
	return p
}

type cand struct {
	dir, tau float64
	stop     bool
}

func (p *Piloto) pos(me V, c cand, t float64) V {
	if c.stop {
		return me
	}
	return me.Add(mapa.Pol(c.dir, p.Spd*math.Min(c.tau, t)))
}

func inBeam(b *rayo, o V, ang float64, q V, m float64) bool {
	d := q.Sub(o)
	x := d.Dot(mapa.Pol(ang, 1))
	if x < -0.2 || x > b.len {
		return false
	}
	return math.Abs(d.Dot(mapa.Pol(ang+math.Pi/2, 1))) < b.w/2+m
}

// peligro puntúa lo arriesgado que es seguir una trayectoria.
func (p *Piloto) peligro(me V, c cand, myTeam int) float64 {
	v := p.V
	cost := 0.0
	for _, t := range v.tels {
		if t.team == myTeam || t.skip || v.T < t.t0+v.Reac {
			continue
		}
		dt := t.hit - v.T
		if dt > 2.6 {
			continue
		}
		q := p.pos(me, c, math.Max(0, dt))
		if sim.InShape(&t.s, t.g, q, sim.PlayerR+0.22) {
			cost += 420 / (0.5 + math.Max(0, dt))
		}
	}
	for _, z := range v.zs {
		if z.team == myTeam || z.kind&2 == 0 {
			continue
		}
		zp := z.p
		if z.follow != 0 {
			if u := v.Us[z.follow]; u != nil {
				zp = u.P
			}
		}
		for _, t := range []float64{0.4, 1.2} {
			if sim.InShape(&z.s, sim.Pose{P: zp, D: z.s.Ang}, p.pos(me, c, t), sim.PlayerR+0.15) {
				cost += 45
			}
		}
	}
	for _, z := range v.traps {
		if z.team != myTeam && p.pos(me, c, 0.6).Dist(z.p) < z.s.R+0.5 {
			cost += 60
		}
	}
	for _, b := range v.bs {
		u := v.Us[b.uid]
		if u == nil || u.Team == myTeam {
			continue
		}
		for _, t := range []float64{0.1, 0.35, 0.7, 1.1} {
			a := b.ang + b.turn*math.Pi/180*(v.T-b.t0+t)
			if v.T+t < b.tEnd && inBeam(b, u.P, a, p.pos(me, c, t), sim.PlayerR+0.35) {
				cost += 150 / (0.5 + t)
			}
		}
	}
	for _, x := range v.ps {
		if x.team == myTeam || v.T < x.t0+v.Reac*0.6 {
			continue
		}
		now := x.p.Add(x.v.Mul(v.T - x.t0))
		for _, t := range []float64{0.1, 0.25, 0.45, 0.7} {
			if now.Add(x.v.Mul(t)).Dist(p.pos(me, c, t)) < x.r+sim.PlayerR+0.35 {
				cost += 90
				break
			}
		}
	}
	return cost
}

// mecanica puntúa la posición final respecto a las mecánicas activas y puede fijar mirada.
func (p *Piloto) mecanica(me V, c cand) float64 {
	v := p.V
	cost := 0.0
	q := p.pos(me, c, 0.9)
	near := func(pts []V) float64 {
		d := 1e9
		for _, x := range pts {
			d = math.Min(d, x.Dist(q))
		}
		return d
	}
	for _, m := range v.ms {
		if m.skip || v.T < m.t0+v.Reac {
			continue
		}
		left := m.until - v.T
		urg := 40 / (0.6 + math.Max(0, left-1.2))
		mine := false
		for _, i := range m.ids {
			mine = mine || i == v.Me
		}
		boss := v.Us[m.uid]
		prm := func(i int, d float64) float64 {
			if i < len(m.prm) {
				return m.prm[i]
			}
			return d
		}
		others := func(r float64) float64 {
			s := 0.0
			for _, u := range v.Us {
				if u.Kind == int(sim.KPlayer) && u.ID != v.Me && !u.Dead && !u.Down {
					if d := u.P.Dist(q); d < r+1.2 {
						s += r + 1.2 - d
					}
				}
			}
			return s
		}
		switch m.k {
		case "arena":
			if len(m.pts) > 0 {
				if d := q.Dist(m.pts[0]); d > m.prm[0]-0.8 {
					cost += 60 * (d - m.prm[0] + 1.8)
				}
			}
		case "bomb":
			r := prm(0, 5)
			if mine {
				cost += urg * others(r)
			} else {
				for _, i := range m.ids {
					if u := v.Us[i]; u != nil {
						if d := u.P.Dist(q); d < r+1.2 {
							cost += urg * (r + 1.2 - d)
						}
					}
				}
			}
		case "chase":
			for _, x := range m.pts {
				if d := x.Dist(q); d < prm(0, 2.5)+1.6 {
					cost += 120 * (prm(0, 2.5) + 1.6 - d)
				}
			}
		case "dark":
			if d := near(m.pts); d > prm(0, 3)-0.7 {
				cost += 30 * (d - prm(0, 3) + 1)
			}
		case "drag":
			if boss != nil {
				if d := boss.P.Dist(q); d < prm(2, 5)+3.5 {
					cost += 30 * (prm(2, 5) + 3.5 - d)
				}
			}
		case "focus", "stack":
			if !mine {
				for _, i := range m.ids {
					if u := v.Us[i]; u != nil {
						if d := u.P.Dist(q); d > 1.8 {
							cost += urg * (d - 1.8)
						}
					}
				}
			}
		case "gaze":
			if boss != nil && left < 0.75 {
				a := math.Atan2(boss.P.Y-q.Y, boss.P.X-q.X)
				if c.stop || math.Abs(dif(a, c.dir)) < 1.75 {
					cost += 900
				}
			}
		case "hide":
			if boss != nil {
				d := 1e9
				for _, x := range m.pts {
					s := x.Add(x.Sub(boss.P).Norm().Mul(1.7))
					d = math.Min(d, s.Dist(q))
				}
				cost += urg * math.Max(0, d-0.35)
			}
		case "orbs":
			d := 1e9
			for i, x := range m.pts {
				if m.fl[i] > 0 {
					continue
				}
				if boss != nil { // el orbe avanza hacia el jefe
					x = x.Add(boss.P.Sub(x).Norm().Mul(prm(0, 2) * (v.T - m.t0)))
				}
				d = math.Min(d, x.Dist(q))
			}
			if d < 1e8 {
				cost += 9 * d
			}
		case "polarity":
			me := v.Us[v.Me]
			if me != nil && len(m.pts) == 2 {
				i := 0
				if me.St["polo_luna"] > 0 {
					i = 1
				}
				cost += urg * math.Max(0, m.pts[i].Dist(q)-1)
			}
		case "runes":
			d := 1e9
			for i, x := range m.pts {
				if m.fl[i] >= 100 {
					continue
				}
				occ := false
				for _, u := range v.Us {
					if u.Kind == int(sim.KPlayer) && u.ID != v.Me && !u.Down && !u.Dead && u.ID < v.Me && u.P.Dist(x) < prm(0, 2)+3 {
						occ = true
					}
				}
				if !occ {
					d = math.Min(d, x.Dist(q))
				}
			}
			if d < 1e8 {
				cost += 45 * math.Max(0, d-0.8)
			}
		case "safe":
			cost += urg * math.Max(0, near(m.pts)-prm(0, 2.6)*0.55)
		case "spread":
			cost += urg * others(prm(0, 4))
		case "tether":
			d := prm(0, 9)
			for i := 0; i+1 < len(m.ids); i += 2 {
				if m.fl[i/2] > 0 || (m.ids[i] != v.Me && m.ids[i+1] != v.Me) {
					continue
				}
				o := V{}
				if len(m.pts) > 0 {
					o = m.pts[0]
				} else {
					j := m.ids[i]
					if j == v.Me {
						j = m.ids[i+1]
					}
					if u := v.Us[j]; u != nil {
						o = u.P
					}
				}
				if x := o.Dist(q); x < d+0.5 {
					cost += 60 * (d + 0.5 - x)
				}
			}
		case "wall":
			for _, w := range m.muros {
				d := q.Sub(V{X: w.cx, Y: w.cy})
				x, y := d.Dot(mapa.Pol(w.a, 1)), d.Dot(mapa.Pol(w.a+math.Pi/2, 1))
				front := -w.r + w.sp*math.Max(0, v.T-w.t0)
				if x < front-0.6 {
					continue // ya pasó
				}
				eta := (x-front)/w.sp + math.Max(0, w.t0-v.T)
				if eta < 3 {
					if e := math.Abs(y-w.g) - w.gap/2 + 0.7; e > 0 {
						cost += 200 / (0.4 + eta) * math.Min(e, 6) / 3
					}
				}
			}
		}
	}
	return cost
}

func dif(a, b float64) float64 {
	d := math.Mod(a-b, 2*math.Pi)
	if d > math.Pi {
		d -= 2 * math.Pi
	} else if d < -math.Pi {
		d += 2 * math.Pi
	}
	return d
}

func (p *Piloto) hostil(u *U, team int) bool {
	return u != nil && u.Team != team && !u.Dead && !u.Hidden && u.HP > 0 && u.St["invulnerable"] < p.V.T
}

// objetivo elige a quién atacar.
func (p *Piloto) objetivo(me *U) *U {
	v := p.V
	pri := map[int]float64{}
	only := 0
	for _, m := range v.ms {
		switch m.k {
		case "pillars", "adds", "prison":
			for _, i := range m.ids {
				pri[i] = 14
			}
		case "mirror":
			if len(m.prm) > 0 {
				only = int(m.prm[0])
			}
		}
	}
	var best *U
	bs := -1e9
	ids := make([]int, 0, len(v.Us))
	for i := range v.Us {
		ids = append(ids, i)
	}
	sort.Ints(ids)
	for _, i := range ids {
		u := v.Us[i]
		if !p.hostil(u, me.Team) {
			continue
		}
		if only != 0 && u.Boss && u.ID != only {
			continue
		}
		if p.Filtro != nil && !p.Filtro(u) {
			continue
		}
		d := u.P.Dist(me.P)
		if p.Stay && d > 16 {
			continue
		}
		s := -d + pri[i]
		if i == p.Tgt {
			s += 3
		}
		if u.HP < u.Max*0.35 {
			s += 1.5
		}
		if s > bs {
			best, bs = u, s
		}
	}
	return best
}

func alcance(a *content.Action) float64 {
	r := a.Rng
	x := 0.0
	for _, s := range a.Steps {
		switch s.K {
		case content.KHit:
			x = math.Max(x, math.Max(s.R, s.Len)+s.Off)
		case content.KProj:
			x = math.Max(x, s.Rng)
		case content.KDash, content.KLeap, content.KChainDash:
			x = math.Max(x, s.Dist)
		case content.KChain, content.KZone, content.KBeam:
			x = math.Max(x, math.Max(s.R, s.Len))
		}
	}
	if r > 0 {
		return r
	}
	return x
}

func ofensiva(a *content.Action) bool {
	for _, s := range a.Steps {
		switch s.K {
		case content.KHit, content.KProj, content.KBeam, content.KChain, content.KChainDash, content.KDash, content.KTrap, content.KDeathmark:
			return true
		case content.KZone:
			if s.C > 0 {
				return true
			}
		}
	}
	return false
}

func cura(a *content.Action) bool {
	for _, s := range a.Steps {
		if s.K == content.KHeal || (s.K == content.KZone && s.HP > 0) {
			return true
		}
	}
	return false
}

// frenado indica si un rival no puede perseguir bien.
func frenado(u *U) bool {
	for _, k := range []string{"aturdido", "congelado", "enraizado", "derribado", "ralentizado", "miedo", "frio"} {
		if _, ok := u.St[k]; ok {
			return true
		}
	}
	return false
}

// despega elige lo que usaría una persona con un guerrero encima: un salto para alejarse o algo que lo frene.
// Devuelve la ranura (o -1) y hacia dónde usarla.
func (p *Piloto) despega(d, hacia float64, c cand) (int, float64) {
	v := p.V
	freno, frenoDir := -1, hacia
	for i := 1; i <= 4; i++ {
		a := p.S.Slots[i-1]
		if a == nil || p.Res < a.Cost || (a.Charges > 1 && v.Ch[i] <= 0) || (a.Charges <= 1 && v.T < v.CD[i]) {
			continue
		}
		for _, s := range a.Steps {
			switch {
			case s.K == content.KBlink || (s.K == content.KDash || s.K == content.KLeap) && s.DirBack:
				dir := hacia
				if s.K == content.KBlink {
					dir = hacia + math.Pi
				}
				return i, dir
			case d < math.Max(1.2, alcance(a)*0.9):
				for _, e := range s.St {
					if e.St != nil && e.St.Bad && (e.St.CC || e.St.ID == "ralentizado" || e.St.ID == "frio") {
						freno = i
					}
				}
			}
		}
	}
	return freno, frenoDir
}

// Piensa decide el siguiente paquete de control (llamar cada 50 ms).
func (p *Piloto) Piensa() sim.Input {
	v := p.V
	p.seq++
	in := sim.Input{Seq: p.seq, Slot: -1}
	me := v.Us[v.Me]
	if me == nil || me.Dead {
		return in
	}
	if me.Down {
		if v.Rnd() < 0.05 {
			in.Slot = sim.SlotUse
		}
		return in
	}
	tg := p.objetivo(me)
	if tg != nil {
		p.Tgt = tg.ID
	}
	// reanimar a un compañero si no hay peligro inminente
	var caido *U
	for _, u := range v.Us {
		if u.Kind == int(sim.KPlayer) && u.Down && u.ID != v.Me && u.Team == me.Team && u.P.Dist(me.P) < 12 {
			caido = u
		}
	}
	// candidatos de movimiento
	var goal *V
	pref := p.Pref
	if tg != nil {
		g := tg.P
		pref = p.Pref + tg.R
		goal = &g
	}
	if caido != nil && tg == nil {
		g := caido.P
		goal, pref = &g, 1.2
	}
	if v.Goal != nil && (tg == nil || p.NoAtk) {
		goal, pref = v.Goal, 0.3
	}
	if p.Usa != nil {
		if v.T < p.usaT { // usando: quieto hasta terminar
			return in
		}
		g := p.Usa.P
		goal, pref = &g, math.Max(0.4, p.Usa.R*0.8)
		if g.Dist(me.P) < p.Usa.R+1.1 {
			p.usaID, p.usaT = p.Usa.ID, v.T+p.Usa.Hold+0.35
			in.Slot = sim.SlotUse
			return in
		}
	}
	if p.MaxRuta == 0 {
		p.MaxRuta = 9000
	}
	wp := goal
	if goal != nil && v.M != nil && !v.M.PasoLibre(me.P, *goal, 0.4, false) {
		if v.T > p.pathAt {
			p.path, p.pathAt = v.M.Ruta(me.P, *goal, 0.4, false, p.MaxRuta), v.T+0.8
		}
		for len(p.path) > 0 && p.path[0].Dist(me.P) < 0.3 {
			p.path = p.path[1:]
		}
		if len(p.path) > 0 {
			k := 0
			for k+1 < len(p.path) && k < 6 && v.M.PasoLibre(me.P, p.path[k+1], 0.42, false) {
				k++
			}
			wp = &p.path[k]
			pref = 0.1
		}
	} else {
		p.path = nil
	}
	best, bc := cand{stop: true}, 1e18
	eval := func(c cand) float64 {
		s := p.peligro(me.P, c, me.Team)
		if p.Usa != nil {
			s *= 0.06 // merece la pena arriesgar para desactivar una mecánica
		}
		s += p.mecanica(me.P, c)
		q := p.pos(me.P, c, 0.6)
		if wp != nil {
			s += 5 * math.Abs(q.Dist(*wp)-pref)
		}
		if !c.stop {
			if v.M != nil {
				if e := v.M.Barrido(me.P, c.dir, p.Spd*c.tau, 0.4, false); e.Dist(me.P) < p.Spd*c.tau*0.55 {
					s += 70
				}
			}
			if tg != nil { // gira alrededor del objetivo en vez de quedarse clavado
				a := math.Atan2(tg.P.Y-me.P.Y, tg.P.X-me.P.X)
				s += 1.2 * (1 - math.Cos(dif(c.dir, a+p.strafe*math.Pi/2)))
			}
			s += 1.5
		}
		return s
	}
	bc = eval(best)
	stay := bc
	for i := 0; i < 16; i++ {
		for _, tau := range []float64{0.2, 0.5, 1.0} {
			c := cand{dir: float64(i) * math.Pi / 8, tau: tau}
			if s := eval(c); s < bc {
				best, bc = c, s
			}
		}
	}
	if len(p.path) > 0 && wp != nil { // seguir la ruta con precisión en pasos estrechos
		k := 0
		for k+1 < len(p.path) && p.path[k].Dist(me.P) < 0.35 {
			k++
		}
		d := p.path[k].Sub(me.P)
		if x := wp.Sub(me.P); v.M.PasoLibre(me.P, *wp, 0.42, false) {
			d = x
		}
		c := cand{dir: d.Ang(), tau: math.Max(0.05, math.Min(0.3, d.Len()/p.Spd))}
		if r := p.peligro(me.P, c, me.Team) + p.mecanica(me.P, c); r < 30 && d.Len() > 0.05 {
			best, bc = c, r
		}
	}
	if v.Rnd() < 0.004 {
		p.strafe = -p.strafe
	}
	if !best.stop {
		in.MX, in.MY = math.Cos(best.dir), math.Sin(best.dir)
	}
	in.Dir = best.dir
	if tg != nil {
		in.Dir = math.Atan2(tg.P.Y-me.P.Y, tg.P.X-me.P.X)
		in.Dist = tg.P.Dist(me.P)
	}
	// voltereta: si aun moviéndose el golpe llega
	hit := 0.0
	for _, t := range v.tels {
		if t.team == me.Team || t.skip || v.T < t.t0+v.Reac {
			continue
		}
		dt := t.hit - v.T
		if dt > 0 && dt < 0.2 && sim.InShape(&t.s, t.g, p.pos(me.P, best, dt), sim.PlayerR+0.1) {
			hit = 1
		}
	}
	for _, x := range v.ps {
		if x.team != me.Team && v.T > x.t0+v.Reac {
			now := x.p.Add(x.v.Mul(v.T - x.t0))
			if now.Dist(me.P) < x.r+1.1 && x.v.Dot(me.P.Sub(now)) > 0 && v.Rnd() < 0.15 {
				hit = 1
			}
		}
	}
	if hit > 0 && v.Dodg > 0 {
		in.Slot = sim.SlotDodge
		return in
	}
	for _, m := range v.ms {
		if m.k == "gaze" && !m.skip && m.until-v.T < 0.8 {
			return in // no atacar: hay que apartar la mirada
		}
	}
	if me.HP < me.Max*0.42 && v.Pots > 0 && v.T >= v.CD[7] {
		in.Slot = sim.SlotPot
		return in
	}
	if caido != nil && caido.P.Dist(me.P) < 2.2 && stay < 60 {
		in.MX, in.MY = 0, 0
		if v.T > p.useAt {
			in.Slot = sim.SlotUse
			p.useAt = v.T + 5
		}
		return in
	}
	if tg == nil || p.NoAtk || v.T < p.next || bc > 60 || p.Usa != nil && in.Dist > 5 {
		return in
	}
	if v.M != nil && !v.M.Ve(me.P, tg.P) {
		return in
	}
	d := in.Dist - tg.R
	if tg.Kind == int(sim.KPlayer) && p.Pref > 4 && d < 4.2 && !frenado(tg) {
		if s, dir := p.despega(d, in.Dir, best); s >= 0 {
			in.Slot, in.Dir = s, dir
			p.next = v.T + 0.12
			return in
		}
		if !best.stop && (v.M == nil || v.M.Barrido(me.P, in.Dir+math.Pi, 1.4, 0.4, false).Dist(me.P) > 0.9) {
			return in // corre sin atacar hasta despegarse; si está acorralado, pelea
		}
	}
	boss := tg.Boss || tg.Elite
	for _, i := range []int{5, 1, 2, 3, 4} {
		a := p.S.Slots[i-1]
		if a == nil || p.Res < a.Cost || (a.Charges > 1 && v.Ch[i] <= 0) || (a.Charges <= 1 && v.T < v.CD[i]) {
			continue
		}
		if i == 5 && !boss && tg.HP < tg.Max*0.5 {
			continue
		}
		if cura(a) && !ofensiva(a) {
			if me.HP > me.Max*0.7 {
				continue
			}
		} else if d > math.Max(1.2, alcance(a)*0.9) && ofensiva(a) {
			continue
		} else if !ofensiva(a) && d > 9 {
			continue
		}
		in.Slot = i
		p.next = v.T + 0.12
		return in
	}
	if len(p.S.Basic) > 0 && d <= math.Max(1.3, alcance(p.S.Basic[0])*0.95) {
		in.Slot = sim.SlotBasic
	}
	return in
}
