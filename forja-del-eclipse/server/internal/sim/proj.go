package sim

import (
	"math"

	"forja/internal/content"
	"forja/internal/mapa"
)

// Proj es un proyectil en vuelo.
type Proj struct {
	ID       uint32
	E        *Exec
	S        *content.Step
	P, From  V
	Vel      V
	Spd      float64
	Left     float64
	Trv      float64
	Pierce   int
	Hit      map[*Unit]bool
	Tgt      *Unit
	Back     bool
	Split    int
	C        float64
	Fix      bool
	R        float64
	hitLimit map[*Unit]float64
}

func (w *World) fireProj(e *Exec, s *content.Step, g Pose, rep int) {
	u := e.U
	n := max(1, s.N)
	if e.Basic {
		for _, f := range u.Effs {
			n += f.Split
		}
	}
	fan := s.Ang * rad
	if n > 1 && fan == 0 {
		fan = 0.16 * float64(n-1)
	}
	pierce := s.Pierce
	if u.Kind == KPlayer {
		pierce += int(u.Cur[content.PierceAdd])
	}
	o := g.P
	if s.O == content.OSelf {
		o = u.Pos.Add(mapa.Pol(g.D, math.Min(0.4, u.R)))
	}
	var tg *Unit
	if s.Home > 0 {
		tg = e.Tgt
		if tg == nil || !tg.Alive() {
			tg = w.nearest(u, g.P.Add(mapa.Pol(g.D, 4)), 14, nil)
		}
	}
	for i := 0; i < n; i++ {
		a := g.D
		if n > 1 {
			if s.Ang >= 360 {
				a += float64(i) * 2 * math.Pi / float64(n)
			} else {
				a += (float64(i)/float64(n-1) - 0.5) * fan
			}
		}
		w.addProj(e, s, o, a, tg, pierce, 1)
	}
}

func (w *World) addProj(e *Exec, s *content.Step, o V, a float64, tg *Unit, pierce int, c float64) *Proj {
	spd := s.Spd
	if e.U.Team == TeamMob && !w.PvP {
		spd *= math.Sqrt(w.Diff.Spd)
	}
	p := &Proj{ID: w.obj(), E: e, S: s, P: o, From: o, Vel: mapa.Pol(a, spd), Spd: spd, Left: s.Rng, Pierce: pierce, Hit: map[*Unit]bool{}, Tgt: tg, Split: s.Split, C: c, R: s.W}
	w.projs = append(w.projs, p)
	tid := 0
	if tg != nil {
		tid = int(tg.ID)
	}
	w.ev("p", o, int(p.ID), e.U.ID, e.A.ID, o, a, spd, s.Rng, s.W, int(w.elem(e, s)), tid, s.Home, s.Ret)
	return p
}

func (w *World) projTick() {
	k := w.projs[:0]
	n0 := len(w.projs)
	for i := 0; i < n0; i++ {
		p := w.projs[i]
		if w.projStep(p) {
			k = append(k, p)
		}
	}
	k = append(k, w.projs[n0:]...) // creados durante el paso
	w.projs = k
}

func (w *World) projEnd(p *Proj, hit bool) {
	r := 0.0
	if p.S.Ex > 0 {
		r = p.S.Ex
	}
	w.ev("P", p.P, int(p.ID), p.P, r, hit)
	if p.S.Ex > 0 {
		h := *p.S
		h.K, h.Sh, h.R = content.KHit, content.ShCircle, p.S.Ex
		h.C = p.S.C * p.C
		g := Pose{p.P, p.Vel.Ang()}
		for _, t := range w.foes(p.E.U, &h, g, h.All) {
			w.strikeTrv(p.E, &h, t, g, 1, p.Trv, p.Fix)
		}
	}
	if len(p.S.ExSteps) > 0 || len(p.S.OnImpact) > 0 {
		x := *p.E
		x.VicPos, x.Aim, x.Proc = p.P, p.P, true
		x.Dir = p.Vel.Ang()
		x.Mult = p.E.Mult
		st := append(append([]*content.Step{}, p.S.ExSteps...), p.S.OnImpact...)
		w.runAt(p.E.U, st, x, p.P)
	}
}

// runAt ejecuta pasos con origen en un punto fijo del suelo.
func (w *World) runAt(u *Unit, steps []*content.Step, x Exec, at V) {
	st := make([]*content.Step, len(steps))
	for i, s := range steps {
		c := *s
		if c.O == content.OSelf {
			c.O = content.OImpact
		}
		st[i] = &c
	}
	x.VicPos = at
	w.run(u, st, x)
}

func (w *World) strikeTrv(e *Exec, s *content.Step, t *Unit, g Pose, mult, trv float64, fix bool) {
	w.trv, w.fix = trv, fix
	w.strike(e, s, t, g, mult)
	w.trv, w.fix = 0, false
}

func (w *World) projStep(p *Proj) bool {
	u := p.E.U
	if p.Back {
		d := u.Pos.Sub(p.P)
		if d.Len() < 0.8 || u.Dead {
			w.ev("P", p.P, int(p.ID), p.P, 0, false)
			return false
		}
		p.Vel = d.Norm().Mul(p.Spd * 1.15)
	} else if p.S.Home > 0 {
		if p.Tgt == nil || !p.Tgt.Alive() {
			p.Tgt = w.nearest(u, p.P, 7, p.Hit)
		}
		if p.Tgt != nil {
			a, b := p.Vel.Ang(), p.Tgt.Pos.Sub(p.P).Ang()
			d := angDiff(b, a)
			m := p.S.Home * DT
			p.Vel = mapa.Pol(a+math.Max(-m, math.Min(m, d)), p.Spd)
		}
	}
	step := p.Vel.Mul(DT)
	l := step.Len()
	nsub := int(math.Ceil(l / 0.45))
	sub := step.Mul(1 / float64(max(1, nsub)))
	for i := 0; i < nsub; i++ {
		q := p.P.Add(sub)
		if !p.Back && w.M.Opaca(int(q.X), int(q.Y)) {
			w.projEnd(p, false)
			return false
		}
		p.P = q
		p.Trv += l / float64(nsub)
		p.Left -= l / float64(nsub)
		done := false
		w.near(p.P, p.R, func(t *Unit) bool {
			if p.Hit[t] || !w.Foe(u, t) {
				return true
			}
			if t.P != nil && t.P.Dodging(w) {
				w.dodged(t, u, Hit{El: p.S.El})
				return true
			}
			p.Hit[t] = true
			if p.S.Ex > 0 && p.Pierce <= 0 {
				done = true
				return false
			}
			g := Pose{p.P.Sub(p.Vel.Norm().Mul(0.5)), p.Vel.Ang()}
			c := p.C
			w.strikeTrv(p.E, p.S, t, g, c, p.Trv, p.Fix)
			if p.Split > 0 {
				for j := 0; j < p.Split; j++ {
					a := g.D + (float64(j)-float64(p.Split-1)/2)*0.6
					n := w.addProj(p.E, p.S, p.P, a, nil, 0, 0.5)
					n.Split, n.Left = 0, 5
					n.Hit[t] = true
				}
				p.Split = 0
			}
			if p.Pierce <= 0 {
				done = true
				return false
			}
			p.Pierce--
			return true
		})
		if done {
			w.projEnd(p, true)
			return false
		}
		if !p.Back && p.Left <= 0 {
			if p.S.Ret {
				p.Back = true
				p.Hit = map[*Unit]bool{}
				p.Pierce = 99
				w.ev("PR", p.P, int(p.ID), p.P, u.ID)
				return true
			}
			w.projEnd(p, false)
			return false
		}
	}
	return true
}

// Zone es un área persistente.
type Zone struct {
	ID    uint32
	E     *Exec
	S     *content.Step
	P     V
	D     float64
	Vel   V
	Until float64
	Next  float64
	Fol   *Unit
	Born  float64
}

func (w *World) addZone(e *Exec, s *content.Step, g Pose) *Zone {
	z := &Zone{ID: w.obj(), E: e, S: s, P: g.P, D: g.D, Until: w.T + s.Dur, Next: w.T + math.Min(0.25, s.Tick), Born: w.T}
	if s.MvSpd > 0 {
		z.Vel = mapa.Pol(g.D, s.MvSpd)
	}
	if s.FolSelf {
		z.Fol = e.U
		z.P = e.U.Pos
	}
	if e.U.Team != TeamHero { // aviso breve antes de dañar
		z.Next = w.T + math.Max(0.45, s.Tick)
	}
	w.Out = append(w.Out, w.zoneEv(z, s.Dur))
	w.zones = append(w.zones, z)
	return z
}

func (w *World) zoneEv(z *Zone, dur float64) Ev {
	if dur <= 0 {
		return Ev{}
	}
	e, s := z.E, z.S
	fol := 0
	if z.Fol != nil {
		fol = int(z.Fol.ID)
	}
	kind := 0
	if s.Heal > 0 {
		kind |= 1
	}
	if s.C > 0 || len(s.St) > 0 {
		kind |= 2
	}
	if s.Block {
		kind |= 4
	}
	return Ev{K: "z", At: z.P, Near: vista, A: []any{int(z.ID), z.P, z.D, int(s.Sh), s.R, s.Len, s.W, dur, int(w.elem(e, s)), e.U.Team, fol, s.MvSpd, e.A.ID, kind}}
}

func (w *World) zoneTick() {
	k := w.zones[:0]
	n0 := len(w.zones)
	for i := 0; i < n0; i++ {
		z := w.zones[i]
		if w.T >= z.Until || (z.Fol != nil && z.Fol.Dead) {
			w.ev("Z", z.P, int(z.ID))
			continue
		}
		if z.Fol != nil {
			z.P = z.Fol.Pos
		} else if z.S.MvSpd > 0 {
			z.P = w.M.Mueve(z.P, z.Vel.Mul(DT), 0.3, true)
		}
		if w.T >= z.Next {
			z.Next += math.Max(0.1, z.S.Tick)
			w.zoneHit(z)
		}
		if z.S.Block { // la cúpula detiene los proyectiles enemigos
			pk := w.projs[:0]
			for _, p := range w.projs {
				if p.E.U.Team != z.E.U.Team && p.P.Dist(z.P) < z.S.R {
					w.ev("P", p.P, int(p.ID), p.P, 0, true)
					continue
				}
				pk = append(pk, p)
			}
			w.projs = pk
		}
		k = append(k, z)
	}
	k = append(k, w.zones[n0:]...)
	w.zones = k
}

func (w *World) zoneHit(z *Zone) {
	u, s := z.E.U, z.S
	g := Pose{z.P, z.D}
	if s.C > 0 || len(s.St) > 0 || s.Pull > 0 {
		for _, t := range w.foes(u, s, g, false) {
			w.strike(z.E, s, t, g, 1)
		}
	}
	if s.Heal > 0 || s.Aura != nil {
		w.near(z.P, s.R, func(t *Unit) bool {
			if !w.ally(u, t) || !t.Alive() || t.Pos.Dist(z.P) > s.R+t.R {
				return true
			}
			if s.Heal > 0 && t.HP < t.MaxHP {
				w.heal(u, t, t.MaxHP*s.Heal/100, false)
			}
			if a := s.Aura; a != nil {
				dur := a.Dur
				if dur == 0 {
					dur = s.Tick + 0.35
				}
				if a.St != nil {
					e := t.Has(a.ID)
					if e == nil {
						w.setEff(u, t, a.St, dur, 1)
					} else {
						e.Until = math.Max(e.Until, w.T+dur)
					}
				} else if e := t.Has(a.ID); e != nil {
					e.Until = w.T + dur
				} else {
					t.Effs = append(t.Effs, &Eff{ID: a.ID, Name: a.Name, N: 1, Max: 1, Dur: dur, Until: w.T + dur, Src: u, Mods: a.Mods})
					t.dirty = true
					w.ev("+", t.Pos, t.ID, a.ID, 1, s.Dur, a.Name, u.ID)
				}
			}
			return true
		})
	}
}

// TrapObj es una trampa colocada en el suelo.
type TrapObj struct {
	ID    uint32
	E     *Exec
	S     *content.Step
	P     V
	Arm   float64
	Until float64
}

func (w *World) addTrap(e *Exec, s *content.Step) {
	u := e.U
	for i := 0; i < max(1, s.N); i++ {
		p := u.Pos
		if s.O == content.OAim {
			p = w.landing(u, e.Aim, math.Max(4, e.A.Rng))
		} else if s.O == content.OVictim {
			p = e.VicPos
		}
		if s.N > 1 {
			p = w.M.Cercano(p.Add(mapa.Pol(float64(i)*2*math.Pi/float64(s.N), 1.6)), 0.3, false)
		}
		t := &TrapObj{ID: w.obj(), E: e, S: s, P: p, Arm: w.T + 0.5, Until: w.T + s.Dur}
		// Límite de trampas simultáneas por héroe
		var own []*TrapObj
		for _, o := range w.traps {
			if o.E.U == u {
				own = append(own, o)
			}
		}
		if len(own) >= 8 {
			own[0].Until = 0
		}
		w.traps = append(w.traps, t)
		w.ev("tr", p, int(t.ID), p, s.R, s.Dur, u.Team, u.ID, e.A.ID)
	}
}

func (w *World) trapTick() {
	k := w.traps[:0]
	n0 := len(w.traps)
	for i := 0; i < n0; i++ {
		t := w.traps[i]
		if w.T >= t.Until {
			w.ev("TR", t.P, int(t.ID), false)
			continue
		}
		var v *Unit
		if w.T >= t.Arm {
			w.near(t.P, t.S.R, func(x *Unit) bool {
				if w.Foe(t.E.U, x) && !x.Fly && !(x.P != nil && (x.P.Dodging(w) || x.Cur[content.NoTrap] > 0)) {
					v = x
					return false
				}
				return true
			})
		}
		if v != nil {
			w.ev("TR", t.P, int(t.ID), true)
			x := *t.E
			x.Vic, x.Tgt, x.VicPos, x.Aim, x.Proc = v, v, t.P, t.P, true
			x.Skill = true
			w.runAt(t.E.U, t.S.Do, x, t.P)
			continue
		}
		k = append(k, t)
	}
	k = append(k, w.traps[n0:]...)
	w.traps = k
}

// Beam es un rayo continuo que gira con quien lo lanza.
type Beam struct {
	ID    uint32
	U     *Unit
	E     *Exec
	S     *content.Step
	D     float64
	Off   float64
	Until float64
	Next  float64
	Len   float64
	V     float64 // giro en este momento, en grados por segundo
	hits  map[*Unit]float64
}

// barrido es lo más deprisa (m/s) que un rayo persigue a su objetivo, a la altura de este. Un héroe corre a 4,7 o más: si el
// giro fuera fijo en grados, de lejos barrería más deprisa de lo que nadie corre y los que luchan a distancia no podrían salir.
const barrido = 3.2

// sigue dice si el rayo persigue a su objetivo en vez de girar siempre hacia el mismo lado.
func (b *Beam) sigue() bool { return b.S.Turn > 0 && b.S.Sty != "giro" }

func (w *World) addBeam(e *Exec, s *content.Step, g Pose) {
	n := max(1, s.N)
	for i := 0; i < n; i++ {
		off := 0.0
		if n > 1 {
			if s.Ang >= 360 {
				off = float64(i) * 2 * math.Pi / float64(n)
			} else {
				off = (float64(i)/float64(n-1) - 0.5) * s.Ang * rad
			}
		}
		b := &Beam{ID: w.obj(), U: e.U, E: e, S: s, D: g.D, Off: off, Until: w.T + s.Dur, Next: w.T + 0.05, Len: s.Len}
		if !b.sigue() {
			b.V = s.Turn
		}
		w.beams = append(w.beams, b)
		w.ev("b", e.U.Pos, int(b.ID), e.U.ID, g.D+off, s.Len, s.W, s.Dur, int(w.elem(e, s)), b.V)
	}
}

// alcance recorta la longitud del rayo contra los muros.
func (w *World) alcance(p V, d, l float64) float64 {
	u := mapa.Pol(d, 0.4)
	q := p
	for r := 0.0; r < l; r += 0.4 {
		q = q.Add(u)
		if w.M.Opaca(int(q.X), int(q.Y)) {
			return r + 0.4
		}
	}
	return l
}

func (w *World) beamTick() {
	k := w.beams[:0]
	n0 := len(w.beams)
	for i := 0; i < n0; i++ {
		b := w.beams[i]
		if w.T >= b.Until || !b.U.Alive() || (b.E.Chan && b.U.Act != b.E) {
			w.ev("B-", b.U.Pos, int(b.ID))
			continue
		}
		if b.U.Kind == KPlayer {
			b.D = b.U.Dir
		} else if b.S.Turn != 0 {
			b.V = b.S.Turn
			if b.sigue() {
				b.V = 0
				if t := b.E.Tgt; t != nil && t.Alive() {
					m := math.Min(b.S.Turn, barrido*w.Diff.Spd/math.Max(1, b.U.Pos.Dist(t.Pos))/rad)
					b.V = math.Max(-m, math.Min(m, angDiff(dirTo(b.U.Pos, t.Pos, b.D), b.D)/rad/DT))
				}
			}
			b.D += b.V * rad * DT
			b.U.Dir = b.D
		}
		if w.T >= b.Next {
			b.Next += math.Max(0.1, b.S.Tick)
			d := b.D + b.Off
			h := *b.S
			h.K, h.Sh, h.N, h.Full, h.Ang = content.KHit, content.ShLine, 1, false, 0
			h.Len = w.alcance(b.U.Pos, d, b.S.Len)
			g := Pose{b.U.Pos, d}
			w.ev("bd", b.U.Pos, int(b.ID), d, h.Len, b.V)
			for _, t := range w.foes(b.U, &h, g, false) {
				w.strike(b.E, &h, t, g, 1)
			}
		}
		k = append(k, b)
	}
	k = append(k, w.beams[n0:]...)
	w.beams = k
}

// ---- Invocaciones ----

func (w *World) summon(e *Exec, s *content.Step, g Pose) {
	u := e.U
	id := s.U
	n := max(1, s.N)
	if u.Kind == KPlayer || u.Kind == KPet {
		o := rootOwner(u)
		d := w.C.Pets[id]
		if d == nil {
			return
		}
		mx := s.Max
		if mx == 0 {
			mx = n
		}
		mx += int(o.Cur[content.SummMax])
		var own []*Unit
		for _, p := range w.petsOf(o) {
			if p.Pet == d {
				own = append(own, p)
			}
		}
		for len(own)+n > mx && len(own) > 0 {
			w.Remove(own[0], "fin")
			own = own[1:]
		}
		n = min(n, mx)
		dur := s.Dur
		if dur > 0 {
			dur *= 1 + o.Cur[content.SummDur]/100
		}
		for i := 0; i < n; i++ {
			p := u.Pos.Add(mapa.Pol(u.Dir+(float64(i)-float64(n-1)/2)*0.8, 1.6))
			w.SpawnPet(o, d, p, dur, s.Empower, s)
		}
		return
	}
	// Enemigos
	var d *content.Mob
	if id == "same" {
		d = u.Mob
	} else {
		d = w.C.Mobs[id]
	}
	if d == nil {
		return
	}
	if s.Max > 0 {
		c := 0
		for _, x := range w.Units {
			if x.Owner == u && !x.Dead {
				c++
			}
		}
		n = min(n, s.Max-c)
	}
	for i := 0; i < n; i++ {
		p := g.P.Add(mapa.Pol(w.rnd(0, 6.283), w.rnd(1.5, 4)))
		o := SpawnOpt{NoLoot: true, Aggro: true, Tag: u.Tag, Room: u.Room}
		if id == "same" {
			o.HP = 0.5
		}
		x := w.SpawnMob(d, u.Lvl, p, o)
		x.Owner = nil
		x.SumBy = "inv"
		x.XPMul *= 0.25
		if s.Dur > 0 {
			x.Expire = w.T + s.Dur
		}
		x.Owner = u
	}
}

// SpawnPet crea una invocación de un héroe.
func (w *World) SpawnPet(o *Unit, d *content.Pet, p V, dur, emp float64, s *content.Step) *Unit {
	if emp == 0 {
		emp = 1
	}
	u := &Unit{Kind: KPet, Team: o.Team, Name: d.Name, Lvl: o.Lvl, Pet: d, Owner: o, Pos: w.M.Cercano(p, d.R*0.9, false), R: d.R, Scale: d.Scale, BaseSpd: d.MS, Dir: o.Dir}
	u.Home = u.Pos
	if dur > 0 {
		u.Expire = w.T + dur
	}
	b := &u.Base
	b[content.HP] = o.MaxHP * d.HP * emp
	b[content.Atk] = o.AtkV * d.Atk * emp
	b[content.Def] = o.DefV
	b[content.Crit], b[content.CritD] = o.Cur[content.Crit], o.Cur[content.CritD]*0.5
	b[content.Pen] = o.Cur[content.Pen]
	u.AI = &AI{Next: w.T + w.rnd(0, 0.3), CD: map[*content.Action]float64{}}
	w.add(u)
	if d.Taunt {
		u.Base[content.Aggro] = -250 // atrae a los enemigos
		u.dirty = true
	}
	w.evSpawn(u, nil)
	return u
}
