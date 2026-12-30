package sim

import (
	"math"

	"forja/internal/content"
	"forja/internal/mapa"
)

// Mech es una mecánica de jefe activa.
type Mech struct {
	ID    uint32
	K     string
	E     *Exec
	S     *content.Step
	U     *Unit
	T0    float64
	Until float64
	Next  float64
	Ct    V
	R     float64
	Pts   []V
	Vel   []V
	Us    []*Unit
	Fl    []float64
	left  int
	need  float64
	acc   float64
	n     int
	ang   float64
	done  bool
	excl  bool
	prm   []any // parámetros anunciados (para quien se reconecta)
}

// arena devuelve el centro y el radio del espacio de combate del jefe.
func (w *World) arena(u *Unit) (V, float64) {
	if w.ArR > 0 {
		return w.ArC, w.ArR
	}
	if w.M.Radius > 0 {
		return w.M.Center, w.M.Radius
	}
	return u.Home, 14
}

func (w *World) mpts(m *Mech) []any {
	out := make([]any, 0, len(m.Pts)*2)
	for _, p := range m.Pts {
		out = append(out, p.X, p.Y)
	}
	return out
}

func (w *World) mids(m *Mech) []any {
	out := make([]any, 0, len(m.Us))
	for _, u := range m.Us {
		out = append(out, u.ID)
	}
	return out
}

func (w *World) evMech(m *Mech, prm ...any) {
	if m.S.Txt != "" {
		w.evAll("W", m.U.ID, m.S.Txt, m.Until-w.T)
	}
	m.prm = append([]any{}, prm...)
	w.evAll("M", int(m.ID), m.K, m.U.ID, m.Until-w.T, int(w.elem(m.E, m.S)), w.mpts(m), w.mids(m), m.prm, m.S.Sty)
}

func (w *World) evMU(m *Mech, a ...any) { w.evAll("Mu", append([]any{int(m.ID)}, a...)...) }

// mechOK evita lanzar mecánicas imposibles para el grupo actual.
func (w *World) mechOK(u *Unit, a *content.Action) bool {
	for _, s := range a.Steps {
		if s.K != content.KMech {
			continue
		}
		switch s.M {
		case "link":
			n := 0
			for _, x := range u.B.Twins {
				if x.Alive() && !x.B.Fallen {
					n++
				}
			}
			if n < 2 {
				return false
			}
		case "pillars":
			if u.B.Pil != nil {
				return false
			}
		case "arena":
			for _, m := range w.mechs {
				if m.U == u && m.K == "arena" {
					return false
				}
			}
		}
	}
	return true
}

func (w *World) pickPlayers(n int) []*Unit {
	ps := append([]*Unit{}, w.alivePlayers()...)
	w.Rng.Shuffle(len(ps), func(i, j int) { ps[i], ps[j] = ps[j], ps[i] })
	if len(ps) > n {
		ps = ps[:n]
	}
	return ps
}

// spots reparte puntos dentro de la arena con separación.
func (w *World) spots(c V, r float64, n int, sep, rmin float64) []V {
	var out []V
	for try := 0; len(out) < n && try < 400; try++ {
		p := c.Add(mapa.Pol(w.rnd(0, 6.283), math.Sqrt(w.rnd(rmin*rmin/(r*r), 1))*r))
		if !w.M.Libre(p, 0.8, false) {
			continue
		}
		ok := true
		for _, q := range out {
			if q.Dist(p) < sep {
				ok = false
			}
		}
		if ok {
			out = append(out, p)
		} else {
			sep *= 0.985
		}
	}
	for len(out) < n {
		out = append(out, w.M.Cercano(c, 0.8, false))
	}
	return out
}

// mhit aplica el daño de una mecánica fallida.
func (w *World) mhit(m *Mech, t *Unit, k float64) {
	if t == nil || !t.Alive() || m.S.C <= 0 {
		return
	}
	w.hurt(m.U, t, Hit{C: m.S.C * k, El: w.elem(m.E, m.S), E: m.E, From: m.U.Pos, Fix: true})
}

func (w *World) boom(m *Mech, p V, r float64) {
	w.ev("f", p, int(content.ShCircle), p, 0, r, 0, 0, 0, 0, 1, false, int(w.elem(m.E, m.S)), m.U.ID, false)
}

func (w *World) startMech(e *Exec, s *content.Step) {
	u := e.U
	if u.B == nil || !u.Alive() {
		return
	}
	m := &Mech{ID: w.obj(), K: s.M, E: e, S: s, U: u, T0: w.T, Next: w.T}
	m.Ct, m.R = w.arena(u)
	ps := w.alivePlayers()
	np := max(1, len(ps))
	dur := s.P("dur", s.P("t", 5))
	m.Until = w.T + dur
	n := int(s.P("n", 1))
	b := u.B
	switch s.M {
	case "adds":
		d := w.C.Mobs[s.U]
		if d == nil {
			return
		}
		n += (np - 1)
		for i, p := range w.spots(m.Ct, m.R*0.8, n, 2.5, 3) {
			x := w.SpawnMob(d, u.Lvl, p, SpawnOpt{NoLoot: true, Aggro: true, Tag: "mec", Room: u.Room, HP: 0.8})
			x.Mech = m
			if s.Alt != "" {
				x.HatchU = s.Alt
			}
			_ = i
			m.Us = append(m.Us, x)
		}
		w.evMech(m)
	case "arena":
		m.R = math.Min(s.P("r", 14), m.R*0.74)
		m.Pts = []V{m.Ct}
		m.Next = w.T + 2.5
		w.evMech(m, m.R)
	case "bomb":
		m.Us = w.pickPlayers(1 + np/3)
		w.evMech(m, s.P("r", 5))
	case "bullets":
		m.excl = true
		m.Next = w.T + 0.5
		m.ang = w.rnd(0, 6.283)
		b.Busy = m.Until + 0.4
		w.evMech(m)
	case "chase":
		m.Us = w.pickPlayers(min(n+np/3, max(1, np)))
		for i := range m.Us {
			m.Pts = append(m.Pts, u.Pos.Add(mapa.Pol(float64(i)*2.1, u.R+1)))
		}
		m.Next = w.T + 1
		w.evMech(m, s.P("r", 2.5))
	case "dark":
		m.excl = true
		m.Pts = w.spots(m.Ct, m.R*0.78, n, 6, 0)
		m.Vel = make([]V, n)
		for i := range m.Vel {
			m.Vel[i] = mapa.Pol(w.rnd(0, 6.283), 0.7)
		}
		m.Next = w.T + 3
		w.evMech(m, s.P("r", 3))
	case "drag":
		m.excl = true
		b.Busy = m.Until + 0.3
		m.Pts = []V{u.Pos}
		w.evMech(m, s.P("pull", 5)*dragK, s.P("r", 14), s.P("rf", 5))
	case "floor":
		m.excl = true
		w.floor(m, e, s)
		return
	case "focus":
		m.excl = true
		m.Us = w.pickPlayers(min(n, np))
		w.evMech(m, 3.4)
	case "gaze":
		m.excl = true
		b.Busy = m.Until + 0.3
		m.Pts = []V{u.Pos}
		w.evMech(m)
	case "grab":
		m.excl = true
		m.Us = w.pickPlayers(1)
		if len(m.Us) == 0 {
			return
		}
		v := m.Us[0]
		m.need = u.MaxHP * s.P("hp", 9) / 100
		if np == 1 {
			m.need *= 0.35
			w.setEff(u, v, w.C.Statuses["enraizado"], dur, 1)
			v.Pos = w.M.Cercano(u.Pos.Add(mapa.Pol(u.Dir, u.R+0.6)), v.R, false)
			w.ev("m", v.Pos, v.ID, "blink", v.Pos, v.Pos, 0.0)
		} else {
			m.need *= 0.7
			w.setEff(u, v, w.C.Statuses["prision"], dur, 1)
			v.Untarget = true
		}
		m.acc = 0
		w.evMech(m, m.need)
	case "hide":
		m.excl = true
		b.Busy = m.Until + 0.3
		m.Pts = nil
		for i := 0; i < n; i++ {
			a := w.rnd(-0.4, 0.4) + float64(i)*2*math.Pi/float64(n)
			d := math.Min(m.R*0.62, u.R+7.5) * w.rnd(0.9, 1.1)
			m.Pts = append(m.Pts, w.M.Cercano(u.Pos.Add(mapa.Pol(a, d)), 1.2, false))
		}
		w.evMech(m, 1.3, u.Pos.X, u.Pos.Y)
	case "interrupt":
		m.excl = true
		b.Busy = m.Until + 0.2
		b.Int = m
		m.need = u.BrkMax * 0.42 * s.P("brk", 1)
		w.evMech(m, m.need)
	case "link":
		b.Link = m
		for _, x := range b.Twins {
			x.B.Link = m
		}
		m.Us = append([]*Unit{}, b.Twins...)
		w.evMech(m, s.P("d", 9))
	case "mirror":
		m.excl = true
		pts := w.spots(m.Ct, m.R*0.7, n+1, 5, 0)
		u.Pos = w.M.Cercano(pts[0], u.R*0.8, u.Fly)
		w.ev("m", u.Pos, u.ID, "blink", u.Pos, u.Pos, 0.0)
		for i := 0; i < n; i++ {
			c := &Unit{Kind: KMob, Team: u.Team, Name: u.Name, Lvl: u.Lvl, Mob: u.Mob, Pos: w.M.Cercano(pts[i+1], u.R*0.8, u.Fly), R: u.R, Scale: u.Scale, Fly: u.Fly, BaseSpd: u.BaseSpd, Dir: u.Dir, NoLoot: true, XPMul: 0, Tag: "clon", Room: u.Room}
			c.Home = c.Pos
			c.Base[content.HP] = math.Max(40, MobHP(u.Lvl)*2)
			c.Base[content.Atk], c.Base[content.Def] = u.Base[content.Atk]*0.5, u.Base[content.Def]
			c.AI = &AI{CD: map[*content.Action]float64{}}
			c.Mech = m
			w.add(c)
			c.DmgMul = u.DmgMul
			c.HP = c.MaxHP * u.Pct()
			m.Us = append(m.Us, c)
			b.Clones = append(b.Clones, c)
			w.evSpawn(c, nil)
		}
		m.need = u.MaxHP * 0.025
		b.Busy = w.T + 0.8
		w.evMech(m, u.ID)
	case "multidash":
		m.excl = true
		m.n = n
		m.Next = w.T
		b.Busy = w.T + float64(n)*s.P("every", 0.7) + 1.0
		m.Until = b.Busy
		w.evMech(m)
	case "orbs":
		k := n + np - 1
		for i := 0; i < k; i++ {
			a := float64(i)*2*math.Pi/float64(k) + w.rnd(-0.2, 0.2)
			m.Pts = append(m.Pts, w.M.Barrido(m.Ct, a, m.R*0.92, 0.4, true))
			m.Fl = append(m.Fl, 1)
		}
		m.left = k
		m.Until = w.T + m.R/s.P("spd", 2) + 6
		w.evMech(m, s.P("spd", 2))
	case "pillars":
		d := w.C.Mobs[s.U]
		if d == nil {
			return
		}
		b.Pil = m
		for _, p := range w.spots(m.Ct, m.R*0.8, n, m.R*0.6, 4) {
			x := w.SpawnMob(d, u.Lvl, p, SpawnOpt{NoLoot: true, Tag: "mec", Room: u.Room})
			// relativa a un jefe corriente: en jefes mundiales y de gremio no se eterniza
			x.Base[content.HP] = MobHP(u.Lvl) * BossK(u.Lvl) * ScaleHP(b.Np) * w.Diff.HP * w.HPMul * s.P("hp", 10) / 100 * 0.27
			x.MaxHP = 0
			w.recalc(x)
			x.HP = x.MaxHP
			x.Mech = m
			if s.HasVsEl {
				x.WeakEl, x.HasWeakEl = s.VsEl, true
			}
			m.Us = append(m.Us, x)
			w.evSpawn(x, nil)
		}
		m.left = len(m.Us)
		m.Until = w.T + 9999
		w.evMech(m, s.P("red", 0))
	case "polarity":
		m.excl = true
		m.Pts = w.spots(m.Ct, m.R*0.72, 2, m.R*0.75, 0)
		for i, p := range w.pickPlayers(99) {
			id := "polo_sol"
			if i%2 == 1 || (np == 1 && w.chance(0.5)) {
				id = "polo_luna"
			}
			w.dropEff(p, "polo_sol", false)
			w.dropEff(p, "polo_luna", false)
			w.setEff(u, p, w.C.Statuses[id], dur+0.2, 1)
			m.Us = append(m.Us, p)
		}
		w.evMech(m, s.P("r", 3))
	case "prison":
		m.excl = true
		k := min(n, max(1, np-1))
		for _, p := range w.pickPlayers(k) {
			id := "prision"
			if np == 1 {
				id = "enraizado"
			}
			w.setEff(u, p, w.C.Statuses[id], dur, 1)
			x := &Unit{Kind: KMob, Team: u.Team, Name: "Prisión", Lvl: u.Lvl, Mob: w.C.Mobs["m_cristal"], Pos: p.Pos, R: 0.9, Scale: 1, NoLoot: true, Tag: "prision", Room: u.Room}
			x.Home = x.Pos
			hp := s.P("hp", 8) / 100 * 0.16
			if np == 1 {
				hp *= 0.55
			}
			x.Base[content.HP] = u.MaxHP * hp
			x.Base[content.Def] = u.Base[content.Def] * 0.5
			if s.HasVsEl {
				x.WeakEl, x.HasWeakEl = s.VsEl, true
			}
			x.AI = &AI{CD: map[*content.Action]float64{}, GCD: 1e9}
			x.Mech = m
			w.add(x)
			w.evSpawn(x, nil)
			m.Us = append(m.Us, x)
			m.Us = append(m.Us, p)
		}
		w.evMech(m)
	case "rotate":
		m.excl = true
		b.Busy = m.Until + 0.4
		spd := s.P("spd", 30) * math.Sqrt(w.Diff.Spd)
		if w.chance(0.5) {
			spd = -spd
		}
		st := &content.Step{K: content.KBeam, C: s.C, El: s.El, HasEl: s.HasEl, N: max(1, n), Ang: 360, Len: math.Min(s.P("len", 16), m.R+4), W: s.P("w", 1.4), Tick: 0.2, Dur: dur, Turn: spd, Sty: "giro", Rep: 1}
		n0 := len(w.beams)
		w.addBeam(e, st, Pose{u.Pos, u.Dir + 0.6})
		for _, x := range w.beams[n0:] {
			x.Next = w.T + 0.9 // margen para apartarse
		}
		m.ang = spd
		w.evMech(m)
	case "runes":
		m.excl = true
		k := min(n, np)
		if n > np {
			k = min(n, np+1)
		}
		if np == 1 { // en solitario hay que recorrerlas todas
			m.Until += dur * 0.5
		}
		m.Pts = w.spots(m.Ct, m.R*0.75, k, 6, 2)
		m.Fl = make([]float64, k)
		w.evMech(m, s.P("r", 2))
	case "safe":
		m.excl = true
		m.Pts = w.spots(m.Ct, m.R*0.8, n, 7, 0)
		w.evMech(m, s.P("r", 2.6))
	case "spread":
		m.excl = true
		m.Us = w.pickPlayers(99)
		w.evMech(m, s.P("r", 4))
	case "stack":
		m.excl = true
		m.Us = w.pickPlayers(1)
		w.evMech(m, s.P("r", 3))
	case "tether":
		m.excl = true
		q := w.pickPlayers(99)
		k := 0
		for len(q) >= 2 && k < n {
			m.Us = append(m.Us, q[0], q[1])
			q = q[2:]
			k++
		}
		if k == 0 && len(q) > 0 { // en solitario el hilo se ancla al suelo
			m.Us = append(m.Us, q[0], u)
		}
		m.Pts = nil
		if len(m.Us) == 2 && m.Us[1] == u {
			m.Pts = []V{m.Us[0].Pos}
		}
		m.Fl = make([]float64, len(m.Us)/2)
		m.left = len(m.Us) / 2
		w.evMech(m, s.P("d", 9))
	case "wall":
		m.excl = true
		m.n = n
		m.Until = w.T + float64(n)*s.P("every", 2) + 2*m.R/s.P("spd", 6) + 1
		w.evMech(m, s.P("spd", 6), s.P("gap", 4.5), m.R)
	default:
		return
	}
	if m.excl {
		b.Mechs++
	}
	w.mechs = append(w.mechs, m)
}

// dragK suaviza la atracción para que correr hacia fuera siempre funcione.
const dragK = 0.62

// Arrastre devuelve la velocidad externa que sufre un héroe (el cliente la replica).
func (w *World) Arrastre(u *Unit) V {
	var v V
	for _, m := range w.mechs {
		if m.K == "drag" && !m.done {
			d := m.Pts[0].Sub(u.Pos)
			if l := d.Len(); l > 0.6 && l < m.S.P("r", 14) {
				v = v.Add(d.Mul(m.S.P("pull", 5) * dragK / l))
			}
		}
	}
	return v
}

// floor programa patrones de suelo como golpes normales con aviso.
func (w *World) floor(m *Mech, e *Exec, s *content.Step) {
	n, rep, every := int(s.P("n", 6)), int(s.P("rep", 3)), s.P("every", 1.3)
	every /= math.Sqrt(w.Diff.Spd)
	r := math.Min(s.P("r", 16), m.R+1)
	var st []*content.Step
	add := func(k int, h content.Step) {
		h.K, h.C, h.El, h.HasEl, h.St = content.KHit, s.C, s.El, s.HasEl, s.St
		h.O, h.Rep, h.Dmax = content.OVictim, 1, 99
		h.At = 0.95 + float64(k)*every
		if h.N == 0 {
			h.N = 1
		}
		st = append(st, &h)
	}
	off := w.rnd(0, 360)
	par := w.Rng.Intn(2)
	for k := 0; k < rep; k++ {
		switch s.Pat {
		case "sectors":
			a := 360 / float64(n)
			for i := (k + par) % 2; i < n; i += 2 {
				add(k, content.Step{Sh: content.ShArc, R: r, Ang: a, Rot: off + float64(i)*a})
			}
		case "rings":
			x := r / float64(n)
			for i := (k + par) % 2; i < n; i += 2 {
				if i == 0 {
					add(k, content.Step{Sh: content.ShCircle, R: x})
				} else {
					add(k, content.Step{Sh: content.ShRing, R2: float64(i) * x, R: float64(i+1) * x})
				}
			}
		case "checker":
			z := 2 * r / float64(n)
			for i := 0; i < n; i++ {
				for j := 0; j < n; j++ {
					cx, cy := -r+(float64(i))*z, -r+(float64(j)+0.5)*z
					if (i+j+k+par)%2 == 0 && math.Hypot(cx+z/2, cy) < r+z*0.3 {
						add(k, content.Step{Sh: content.ShLine, Len: z, W: z, Off: cx, Off2: cy})
					}
				}
			}
		case "stripes":
			z := 2 * r / float64(n)
			for i := (k + par) % 2; i < n; i += 2 {
				h := content.Step{Sh: content.ShLine, Len: 2 * r, W: z, Off: -r, Off2: -r + (float64(i)+0.5)*z}
				if k%2 == 1 {
					h.Rot = 90
				}
				add(k, h)
			}
		case "halves":
			add(k, content.Step{Sh: content.ShArc, R: r, Ang: 180, Rot: off + float64(k%2)*180 + float64(k/2)*70})
		case "clock":
			a := 360 / float64(n)
			add(k, content.Step{Sh: content.ShArc, R: r, Ang: a * 1.6, Rot: off + float64(k)*a})
			if w.Diff.ID >= 2 {
				add(k, content.Step{Sh: content.ShArc, R: r, Ang: a * 1.2, Rot: off + 180 + float64(k)*a})
			}
		}
	}
	tot := 1 + float64(rep)*every
	if s.Txt != "" {
		w.evAll("W", m.U.ID, s.Txt, tot)
	}
	x := Exec{A: &content.Action{ID: "suelo", Tele: true}, VicPos: m.Ct, Aim: m.Ct, Dir: 0}
	a := *x.A
	a.Steps = st
	x.A = &a
	x.U = m.U
	x.Skill = true
	w.begin(&x)
	b := m.U.B
	b.Mechs++
	w.after(tot, func() { b.Mechs-- })
	m.U.AI.GCD = math.Max(m.U.AI.GCD, w.T+1.6)
}

func (w *World) mechClear(m *Mech) {
	b := m.U.B
	if b == nil {
		return
	}
	if m.excl {
		b.Mechs--
		m.excl = false
	}
	if b.Int == m {
		b.Int = nil
	}
	if b.Pil == m {
		b.Pil = nil
	}
	if m.K == "link" {
		for _, x := range b.Twins {
			x.B.Link = nil
		}
		b.Link = nil
	}
	switch m.K {
	case "grab":
		if v := m.Us[0]; v != nil {
			v.Untarget = false
			w.dropEff(v, "prision", false)
			w.dropEff(v, "enraizado", false)
		}
	case "mirror":
		for _, c := range m.Us {
			if !c.Dead {
				w.Remove(c, "clon")
			}
		}
		b.Clones = nil
	case "prison":
		for i := 0; i+1 < len(m.Us); i += 2 {
			if !m.Us[i].Dead {
				w.Remove(m.Us[i], "fin")
			}
			w.dropEff(m.Us[i+1], "prision", false)
			w.dropEff(m.Us[i+1], "enraizado", false)
		}
	case "polarity":
		for _, p := range m.Us {
			w.dropEff(p, "polo_sol", false)
			w.dropEff(p, "polo_luna", false)
		}
	case "pillars", "adds":
		if m.U.Dead {
			for _, x := range m.Us {
				if !x.Dead {
					w.Remove(x, "fin")
				}
			}
		}
	}
}

func (w *World) mechEnd(m *Mech, ok bool) {
	if m.done {
		return
	}
	m.done = true
	if m.K == "pillars" && m.E != nil && m.E.A != nil && m.U.AI != nil { // el enfriamiento empieza al derribarlas
		m.U.AI.CD[m.E.A] = w.T + m.E.A.CD/w.Diff.Spd
	}
	w.mechClear(m)
	w.evAll("Mx", int(m.ID), ok)
	if ok {
		w.note(Note{K: "mecanica", U: m.U, ID: m.K})
	}
}

// reward premia una mecánica resuelta con Quiebre.
func (w *World) reward(m *Mech, k float64) {
	ps := w.alivePlayers()
	if len(ps) > 0 && m.U.Alive() {
		b := m.U.B
		in := b.Int
		b.Int = nil
		w.brk(ps[0], m.U, m.U.BrkMax*k)
		b.Int = in
	}
}

func (w *World) interruptBrk(t *Unit, v float64) {
	m := t.B.Int
	m.acc += v
	w.evMU(m, int(math.Min(100, m.acc/m.need*100)))
	if m.acc >= m.need {
		w.mechEnd(m, true)
		t.B.Busy = 0
		w.dropEff(t, "quebrado", false)
		w.breakGuard(t.LastDmgBy, t)
	}
}

func (w *World) mechTick() {
	for i := 0; i < len(w.mechs); i++ {
		m := w.mechs[i]
		if !m.done && (!m.U.Alive() || m.U.B == nil) {
			w.mechEnd(m, false)
		}
		if !m.done {
			w.mechStep(m)
		}
	}
	k := w.mechs[:0]
	for _, m := range w.mechs {
		if !m.done {
			k = append(k, m)
		}
	}
	w.mechs = k
}

func (w *World) mechStep(m *Mech) {
	s, u, b := m.S, m.U, m.U.B
	end := w.T >= m.Until
	ps := w.alivePlayers()
	np := max(1, len(ps))
	switch m.K {
	case "adds":
		left := 0
		for _, x := range m.Us {
			if !x.Dead {
				left++
			}
		}
		if left == 0 {
			w.mechEnd(m, true)
			w.reward(m, 0.3)
		} else if end {
			if s.BuffSt != nil {
				w.setEff(u, u, s.BuffSt, 16, 1)
			}
			w.mechEnd(m, false)
		}
	case "arena":
		if w.T >= m.Next {
			m.Next += 0.5
			for _, p := range ps {
				if p.Pos.Dist(m.Ct) > m.R {
					w.mhit(m, p, 0.5)
				}
			}
		}
		if end {
			w.mechEnd(m, true)
		}
	case "bomb":
		if end {
			r := s.P("r", 5)
			ok := true
			for _, v := range m.Us {
				if !v.Alive() {
					continue
				}
				w.boom(m, v.Pos, r)
				for _, p := range ps {
					if d := p.Pos.Dist(v.Pos); p == v {
						w.mhit(m, p, 0.3)
					} else if d < r {
						ok = false
						w.mhit(m, p, 1)
						if sil := s.P("sil", 0); sil > 0 {
							w.setEff(u, p, w.C.Statuses["silenciado"], sil, 1)
						}
					}
				}
			}
			w.mechEnd(m, ok)
		}
	case "bullets":
		if end {
			w.mechEnd(m, true)
			return
		}
		if w.T >= m.Next {
			m.Next += 1 / (s.P("rate", 3) * math.Sqrt(w.Diff.Spd))
			w.volley(m)
		}
	case "chase":
		r := s.P("r", 2.5)
		sp := s.P("spd", 3) * math.Sqrt(w.Diff.Spd)
		for i, v := range m.Us {
			if !v.Alive() {
				if q := w.pickPlayers(1); len(q) > 0 {
					m.Us[i] = q[0]
				}
				continue
			}
			if w.T > m.T0+0.8 {
				d := v.Pos.Sub(m.Pts[i])
				if l := d.Len(); l > 0.1 {
					m.Pts[i] = m.Pts[i].Add(d.Mul(math.Min(1, sp*DT/l)))
				}
			}
		}
		if w.Tick%4 == 0 {
			w.evMU(m, w.mpts(m)...)
		}
		if w.T >= m.Next {
			m.Next += 0.5
			for _, q := range m.Pts {
				for _, p := range ps {
					if p.Pos.Dist(q) < r {
						w.mhit(m, p, 1)
					}
				}
			}
		}
		if end {
			w.mechEnd(m, true)
		}
	case "dark":
		r := s.P("r", 3)
		for i := range m.Pts {
			q := m.Pts[i].Add(m.Vel[i].Mul(DT))
			if q.Dist(m.Ct) > m.R*0.8 {
				m.Vel[i] = m.Ct.Sub(q).Norm().Rot(w.rnd(-0.8, 0.8)).Mul(0.7)
			}
			m.Pts[i] = q
		}
		if w.Tick%5 == 0 {
			w.evMU(m, w.mpts(m)...)
		}
		if w.T >= m.Next {
			m.Next += 1
			for _, p := range ps {
				in := false
				for _, q := range m.Pts {
					in = in || p.Pos.Dist(q) < r
				}
				if !in {
					w.mhit(m, p, 0.55)
				}
			}
		}
		if end {
			w.mechEnd(m, true)
		}
	case "drag":
		m.Pts[0] = u.Pos
		if end {
			rf := s.P("rf", 5) + u.R*0.3
			w.boom(m, u.Pos, rf)
			ok := true
			for _, p := range ps {
				if p.Pos.Dist(u.Pos) < rf {
					w.mhit(m, p, 1)
					w.push(p, dirTo(u.Pos, p.Pos, 0), 5, u)
					ok = false
				}
			}
			w.mechEnd(m, ok)
			if ok {
				w.reward(m, 0.12)
			}
		}
	case "focus":
		if end {
			for _, v := range m.Us {
				if !v.Alive() {
					continue
				}
				var in []*Unit
				for _, p := range ps {
					if p.Pos.Dist(v.Pos) < 3.4 {
						in = append(in, p)
					}
				}
				k := 1 / float64(max(1, len(in)))
				if np == 1 {
					k = 0.4
				}
				w.boom(m, v.Pos, 3.4)
				for _, p := range in {
					w.mhit(m, p, k)
				}
			}
			w.mechEnd(m, true)
		}
	case "gaze":
		if end {
			ok := true
			for _, p := range ps {
				if math.Abs(angDiff(dirTo(p.Pos, u.Pos, 0), p.Dir)) < 80*rad && w.M.Ve(p.Pos, u.Pos) {
					ok = false
					w.mhit(m, p, 1)
					w.apply(u, p, w.C.Statuses["aturdido"], s.P("stun", 2), 1)
				}
			}
			w.boom(m, u.Pos, 3)
			w.mechEnd(m, ok)
			if ok {
				w.reward(m, 0.15)
			}
		}
	case "grab":
		v := m.Us[0]
		if m.acc == 0 {
			m.acc = u.HP
		}
		if np > 1 && v.Alive() {
			v.Pos = u.Pos
		}
		got := m.acc - u.HP
		if w.Tick%6 == 0 {
			w.evMU(m, int(math.Min(100, got/m.need*100)))
		}
		if got >= m.need || !v.Alive() {
			v.Pos = w.M.Cercano(u.Pos.Add(mapa.Pol(u.Dir, u.R+1)), v.R, false)
			w.mechEnd(m, true)
			w.reward(m, 0.35)
		} else if end {
			v.Pos = w.M.Cercano(u.Pos.Add(mapa.Pol(u.Dir, u.R+1)), v.R, false)
			w.mechEnd(m, false)
			w.mhit(m, v, 1)
		}
	case "hide":
		if end {
			ok := true
			for _, p := range ps {
				if !w.cubierto(m, p) {
					ok = false
					w.mhit(m, p, 1)
				}
			}
			w.boom(m, u.Pos, m.R)
			w.mechEnd(m, ok)
			if ok {
				w.reward(m, 0.15)
			}
		}
	case "interrupt":
		if end {
			w.mechEnd(m, false)
			w.boom(m, u.Pos, m.R)
			for _, p := range ps {
				w.mhit(m, p, 1)
			}
			w.heal(u, u, u.MaxHP*s.P("heal", 5)/100, false)
		}
	case "link":
		if end {
			w.mechEnd(m, true)
		}
	case "mirror":
		if b.Copy == nil && m.n == 0 {
			m.n = 1
			m.acc = u.HP
		}
		if m.acc == 0 {
			m.acc = u.HP
		}
		for i, c := range m.Us {
			if c.Dead && c.Tag == "clon" {
				c.Tag = "roto"
				w.boom(m, c.Pos, 3.4)
				for _, p := range ps {
					if p.Pos.Dist(c.Pos) < 3.4 {
						w.mhit(m, p, 0.6)
					}
				}
			}
			if !c.Dead && (w.Tick+i*7)%40 == 0 { // los reflejos amagan ataques
				if t := w.nearest(c, c.Pos, 20, nil); t != nil {
					c.Dir = dirTo(c.Pos, t.Pos, c.Dir)
				}
			}
		}
		if m.acc-u.HP >= m.need {
			w.mechEnd(m, true)
			w.reward(m, 0.4)
		} else if end {
			w.mechEnd(m, false)
			for _, p := range ps {
				w.mhit(m, p, 1)
			}
		}
	case "multidash":
		if u.Stunned() {
			w.mechEnd(m, false)
			b.Busy = 0
			return
		}
		if w.T >= m.Next && m.n > 0 {
			ev := s.P("every", 0.7)
			m.Next = w.T + ev
			m.n--
			t := w.pickPlayers(1)
			if len(t) == 0 {
				return
			}
			d := dirTo(u.Pos, t[0].Pos, u.Dir)
			st := &content.Step{K: content.KDash, Dist: s.P("len", 16), Spd: s.P("len", 16) / 0.32, C: s.C, W: s.P("w", 2), El: s.El, HasEl: s.HasEl, Rep: 1, N: 1, Dmax: 99, At: ev * 0.6, Kb: 1}
			if s.P("burn", 0) > 0 {
				st.OnPath = []*content.Step{{K: content.KZone, R: 1.7, Dur: 6, Tick: 0.5, C: s.C * 0.12, El: s.El, HasEl: s.HasEl, Rep: 1, N: 1}}
			}
			x := &Exec{U: u, A: &content.Action{ID: "embestidas", Tele: true, Steps: []*content.Step{st}}, Dir: d, Aim: t[0].Pos, Tgt: t[0], Skill: true, Quiet: false}
			u.Dir = d
			w.begin(x)
		}
		if end {
			w.mechEnd(m, true)
		}
	case "orbs":
		sp := s.P("spd", 2) * math.Sqrt(w.Diff.Spd)
		for i := range m.Pts {
			if m.Fl[i] == 0 {
				continue
			}
			d := u.Pos.Sub(m.Pts[i])
			l := d.Len()
			if l < u.R+0.5 {
				m.Fl[i] = 0
				m.left--
				w.heal(u, u, u.MaxHP*s.P("heal", 4)/100, false)
				w.evMU(m, i, 0)
				m.acc++
				continue
			}
			m.Pts[i] = m.Pts[i].Add(d.Mul(sp * DT / l))
			for _, p := range ps {
				if p.Pos.Dist(m.Pts[i]) < 1.3 {
					m.Fl[i] = 0
					m.left--
					w.evMU(m, i, 1)
					w.gain(p, 15)
					w.setEff(p, p, w.C.Statuses["frenesi"], 8, 1)
					break
				}
			}
		}
		if m.left <= 0 || end {
			w.mechEnd(m, m.acc == 0)
			if m.acc == 0 {
				w.reward(m, 0.3)
			}
		}
	case "pillars":
		left := 0
		for _, x := range m.Us {
			if !x.Dead {
				left++
			}
		}
		m.left = left
		if h := s.P("heal", 0); h > 0 && w.Tick%20 == 0 && left > 0 {
			w.heal(u, u, u.MaxHP*h/100*float64(left)/float64(len(m.Us))*0.4, false)
		}
		if left == 0 {
			w.mechEnd(m, true)
			w.reward(m, 0.45)
		}
	case "polarity":
		if end {
			ok := true
			r := s.P("r", 3)
			for i := 0; i < 2; i++ {
				w.boom(m, m.Pts[i], r)
			}
			for _, p := range m.Us {
				if !p.Alive() {
					continue
				}
				i := 0
				if p.Has("polo_luna") != nil {
					i = 1
				}
				if p.Pos.Dist(m.Pts[i]) > r+p.R {
					ok = false
					w.mhit(m, p, 1)
				}
			}
			w.mechEnd(m, ok)
			if ok {
				w.reward(m, 0.25)
			}
		}
	case "prison":
		left := 0
		for i := 0; i+1 < len(m.Us); i += 2 {
			c, p := m.Us[i], m.Us[i+1]
			if !c.Dead && !p.Alive() {
				w.Remove(c, "fin")
			}
			if c.Dead {
				w.dropEff(p, "prision", false)
				w.dropEff(p, "enraizado", false)
			} else {
				left++
			}
		}
		if left == 0 {
			w.mechEnd(m, true)
			w.reward(m, 0.2)
		} else if end {
			for i := 0; i+1 < len(m.Us); i += 2 {
				if !m.Us[i].Dead {
					w.mhit(m, m.Us[i+1], 1)
				}
			}
			w.mechEnd(m, false)
		}
	case "rotate":
		if s.P("rev", 0) > 0 && m.n == 0 && w.T > m.T0+(m.Until-m.T0)/2 {
			m.n = 1
			for _, x := range w.beams {
				if x.U == u && x.S.Sty == "giro" {
					x.S.Turn = -m.ang
					break
				}
			}
			w.ev("S", u.Pos, u.ID, "¡Y al revés!")
		}
		if end || u.Stunned() {
			for _, x := range w.beams {
				if x.U == u {
					x.Until = 0
				}
			}
			b.Busy = math.Min(b.Busy, w.T)
			w.mechEnd(m, true)
		}
	case "runes":
		r := s.P("r", 2)
		full := 0
		ch := false
		for i, q := range m.Pts {
			if m.Fl[i] >= 1 {
				full++
				continue
			}
			on := false
			for _, p := range ps {
				on = on || p.Pos.Dist(q) < r+0.2
			}
			if on {
				m.Fl[i] += DT / 1.4
				ch = true
			}
			if m.Fl[i] >= 1 {
				full++
				w.boom(m, q, r)
				w.evMU(m, i, 100)
			}
		}
		if ch && w.Tick%4 == 0 {
			for i := range m.Fl {
				w.evMU(m, i, int(math.Min(100, m.Fl[i]*100)))
			}
		}
		if full == len(m.Pts) {
			w.mechEnd(m, true)
			w.reward(m, 0.35)
		} else if end {
			w.mechEnd(m, false)
			w.boom(m, m.Ct, m.R)
			for _, p := range ps {
				w.mhit(m, p, 1)
			}
		}
	case "safe":
		if end {
			ok := true
			r := s.P("r", 2.6)
			for _, p := range ps {
				in := false
				for _, q := range m.Pts {
					in = in || p.Pos.Dist(q) < r+p.R*0.5
				}
				if !in {
					ok = false
					w.mhit(m, p, 1)
				}
			}
			w.boom(m, m.Ct, m.R)
			w.mechEnd(m, ok)
			if ok {
				w.reward(m, 0.15)
			}
		}
	case "spread":
		if end {
			ok := true
			r := s.P("r", 4)
			for _, v := range m.Us {
				if !v.Alive() {
					continue
				}
				w.boom(m, v.Pos, r)
				w.mhit(m, v, 0.22)
				for _, p := range ps {
					if p != v && p.Pos.Dist(v.Pos) < r {
						ok = false
						w.mhit(m, p, 0.8)
					}
				}
			}
			w.mechEnd(m, ok)
		}
	case "stack":
		if end {
			v := m.Us
			if len(v) > 0 && v[0].Alive() {
				r := s.P("r", 3)
				var in []*Unit
				for _, p := range ps {
					if p.Pos.Dist(v[0].Pos) < r+0.3 {
						in = append(in, p)
					}
				}
				k := 1 / float64(max(1, len(in)))
				if np == 1 {
					k = 0.33
				}
				w.boom(m, v[0].Pos, r)
				for _, p := range in {
					w.mhit(m, p, k)
				}
			}
			w.mechEnd(m, true)
		}
	case "tether":
		d := s.P("d", 9)
		for i := 0; i < len(m.Us)/2; i++ {
			if m.Fl[i] > 0 {
				continue
			}
			a, c := m.Us[i*2], m.Us[i*2+1]
			to := c.Pos
			if len(m.Pts) > 0 {
				to = m.Pts[0]
			}
			if !a.Alive() || !c.Alive() || a.Pos.Dist(to) >= d {
				m.Fl[i] = 1
				m.left--
				w.evMU(m, i, 1)
				continue
			}
			if w.T >= m.Next {
				w.mhit(m, a, 1)
				if c != u {
					w.mhit(m, c, 1)
				}
			}
		}
		if w.T >= m.Next {
			m.Next += 0.8
		}
		if m.left <= 0 {
			w.mechEnd(m, true)
			w.reward(m, 0.2)
		} else if end {
			for i := 0; i < len(m.Us)/2; i++ {
				if m.Fl[i] == 0 {
					w.mhit(m, m.Us[i*2], 3)
					if m.Us[i*2+1] != u {
						w.mhit(m, m.Us[i*2+1], 3)
					}
				}
			}
			w.mechEnd(m, false)
		}
	case "wall":
		w.wallStep(m, ps, end)
	}
}

// cubierto indica si un pilar tapa la línea entre el jefe y el héroe.
func (w *World) cubierto(m *Mech, p *Unit) bool {
	o := m.U.Pos
	d := p.Pos.Sub(o)
	l := d.Len()
	if l < 0.1 {
		return false
	}
	dir := d.Mul(1 / l)
	for _, q := range m.Pts {
		v := q.Sub(o)
		k := v.Dot(dir)
		if k <= 0 || k > l+0.4 {
			continue
		}
		if math.Abs(v.X*dir.Y-v.Y*dir.X) < 1.5 {
			return true
		}
	}
	return false
}

func (w *World) volley(m *Mech) {
	s, u := m.S, m.U
	n := int(s.P("n", 4))
	st := &content.Step{K: content.KProj, C: s.C, El: s.El, HasEl: s.HasEl, Spd: s.P("spd", 6), Rng: math.Min(26, m.R*1.7), W: 0.38, N: 1, Rep: 1, Dmax: 99, St: s.St}
	if s.Alt != "" && m.n%2 == 1 {
		if e, ok := content.ElemByName(s.Alt); ok {
			st.El, st.HasEl = e, true
		}
	}
	e := &Exec{U: u, A: &content.Action{ID: "balas"}, Mult: 1, Dir: u.Dir, Skill: true}
	fire := func(a float64) { w.addProj(e, st, u.Pos.Add(mapa.Pol(a, u.R*0.7)), a, nil, 0, 1) }
	switch s.Pat {
	case "rings":
		gap := w.Rng.Intn(n)
		for i := 0; i < n; i++ {
			if n > 10 && (i == gap || i == (gap+1)%n) {
				continue
			}
			fire(m.ang + float64(i)*2*math.Pi/float64(n))
		}
		m.ang += math.Pi / float64(n)
	case "cross":
		for i := 0; i < n; i++ {
			fire(m.ang + float64(i)*2*math.Pi/float64(n))
		}
		m.ang += 0.17
	case "fan":
		d := u.Dir
		if t := w.pickPlayers(1); len(t) > 0 {
			d = dirTo(u.Pos, t[0].Pos, d)
			u.Dir = d
		}
		for i := 0; i < n; i++ {
			fire(d + (float64(i)/float64(max(1, n-1))-0.5)*1.5)
		}
	default:
		for i := 0; i < n; i++ {
			fire(m.ang + float64(i)*2*math.Pi/float64(n))
		}
		m.ang += 0.21
	}
	m.n++
}

// wallStep mueve los muros que cruzan la arena dejando un hueco.
func (w *World) wallStep(m *Mech, ps []*Unit, end bool) {
	s := m.S
	sp := s.P("spd", 6) * math.Sqrt(w.Diff.Spd)
	gap := s.P("gap", 4.5)
	if m.n > 0 && w.T >= m.Next {
		m.Next = w.T + s.P("every", 2)
		m.n--
		a := float64(w.Rng.Intn(4)) * math.Pi / 2
		g := w.rnd(-m.R*0.6, m.R*0.6)
		m.Pts = append(m.Pts, V{X: a, Y: g})    // ángulo y centro del hueco
		m.Vel = append(m.Vel, V{X: -m.R, Y: 0}) // avance
		m.Fl = append(m.Fl, w.T+1.0)            // sale tras el aviso
		w.evMU(m, "n", a, g, 1.0, sp, gap, m.R, m.Ct.X, m.Ct.Y)
	}
	alive := m.n > 0
	for i := range m.Pts {
		if m.Fl[i] < 0 {
			continue
		}
		alive = true
		if w.T < m.Fl[i] {
			continue
		}
		p0 := m.Vel[i].X
		p1 := p0 + sp*DT
		m.Vel[i].X = p1
		dir := mapa.Pol(m.Pts[i].X, 1)
		lat := mapa.Pol(m.Pts[i].X+math.Pi/2, 1)
		for _, p := range ps {
			d := p.Pos.Sub(m.Ct)
			x, y := d.Dot(dir), d.Dot(lat)
			if x >= p0-0.35 && x < p1+0.35 && math.Abs(y-m.Pts[i].Y) > gap/2 {
				if p.P.Dodging(w) {
					w.dodged(p, m.U, Hit{El: w.elem(m.E, s)})
					continue
				}
				if p.thornAt[uint16(60000+i)] < w.T-1.5 { // un golpe por muro
					p.thornAt[uint16(60000+i)] = w.T
					w.mhit(m, p, 1)
					w.push(p, m.Pts[i].X, 1.5, m.U)
				}
			}
		}
		if p1 > m.R+1 {
			m.Fl[i] = -1
		}
	}
	if !alive || end {
		w.mechEnd(m, true)
	}
}
