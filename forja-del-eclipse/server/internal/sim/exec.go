package sim

import (
	"math"
	"sort"

	"forja/internal/content"
	"forja/internal/mapa"
)

type pend struct {
	T, TT  float64
	S      *content.Step
	Rep    int
	Told   bool
	Locked bool
	G      Pose
	TID    uint32
}

// Exec es una acción en curso: una lista de pasos programados.
type Exec struct {
	U              *Unit
	A              *content.Action
	T0, Cast, Spd  float64
	Dir            float64
	Aim, Org, Land V
	HasLand        bool
	Tgt, Vic       *Unit
	VicPos         V
	Mult           float64
	Proc, Chan     bool // Proc: efecto derivado, no dispara más efectos
	Basic, Skill   bool
	Quiet          bool // sin aviso en el suelo
	Slot           int
	Q              []pend
	Spent          float64
	Release        float64 // hasta entonces un control interrumpe la acción
	Depth          int
	Once           []*Eff
	resDone        bool
	healKill       bool
	resetDone      bool
	hits           int
	El             content.Elem
	HasEl          bool
}

// leadMin es el aviso mínimo de un golpe diferido.
const leadMin = 0.55

// begin prepara la ejecución de una acción. No ocupa a la unidad (eso lo hace start).
func (w *World) begin(e *Exec) *Exec {
	e.T0 = w.T
	if e.Spd == 0 {
		e.Spd = 1
	}
	if e.Mult == 0 {
		e.Mult = 1
	}
	e.Org = e.U.Pos
	for _, x := range e.U.Effs {
		if x.HasEl {
			e.El, e.HasEl = x.El, true
		}
	}
	w.schedule(e, e.A.Steps, 0)
	w.execs = append(w.execs, e)
	return e
}

func (w *World) schedule(e *Exec, steps []*content.Step, base float64) {
	hero := e.U.Team == TeamHero || w.PvP
	for _, s := range steps {
		if !hero && (w.Diff.ID < s.Dmin || w.Diff.ID > s.Dmax) {
			continue
		}
		for r := 0; r < s.Rep; r++ {
			if r > 0 && (s.K == content.KBuff || s.K == content.KMech) {
				break
			}
			t := e.T0 + e.Cast + base + (s.At+float64(r)*s.Every)/e.Spd
			p := pend{T: t, TT: t, S: s, Rep: r}
			tele := e.A.Tele
			if s.TeleSet {
				tele = s.Tele
			}
			if s.Mark {
				tele = true
			}
			if tele && !e.Quiet {
				lead := math.Max(e.Cast, leadMin)
				if s.Mark {
					lead = 9
				}
				p.TT = math.Max(e.T0, t-lead)
				if w.Affix["ax_oscuro"] && !hero {
					p.TT += (t - p.TT) * 0.2
				}
			} else {
				p.Told = true
				if !hero {
					p.TT = e.T0 // la dirección se fija al empezar a preparar el golpe
				}
			}
			e.Q = append(e.Q, p)
		}
	}
	sort.SliceStable(e.Q, func(i, j int) bool { return e.Q[i].T < e.Q[j].T })
}

// start inicia una acción que ocupa a la unidad.
func (w *World) start(e *Exec) *Exec {
	u, a := e.U, e.A
	if e.Spd == 0 {
		e.Spd = 1
	}
	e.Chan = a.Ch > 0
	u.Dir = e.Dir
	w.begin(e)
	lock := e.Cast + a.Rec/e.Spd
	if a.Ch > 0 {
		lock = e.Cast + a.Ch + 0.08
	}
	// Las habilidades con golpes tardíos sin marca retienen hasta soltar el último golpe propio.
	for _, p := range e.Q {
		s := p.S
		if (s.K == content.KHit || s.K == content.KProj) && s.O != content.OAim && !s.Mark && s.At < 0.75 && a.Ch == 0 {
			lock = math.Max(lock, p.T-e.T0+0.08)
		}
	}
	if u.Kind != KPlayer {
		for _, p := range e.Q {
			if p.S.K == content.KDash || p.S.K == content.KLeap {
				d := p.S.Dur
				if p.S.K == content.KDash {
					d = p.S.Dist / math.Max(1, p.S.Spd)
				}
				lock = math.Max(lock, p.T-e.T0+d+0.15)
			}
		}
	}
	e.Release = w.T + lock
	u.Act = e
	u.LockUntil = w.T + lock
	u.MvMul = a.Mv
	if u.Kind == KPlayer && a.Mv == 0 && a.Ch == 0 && !a.Ult {
		u.MvMul = 0.3
	}
	tid := 0
	if e.Tgt != nil {
		tid = int(e.Tgt.ID)
	}
	w.ev("a", u.Pos, u.ID, a.ID, e.Dir, e.Aim, e.Cast, lock, e.Spd, tid, e.Slot)
	return e
}

// cancelAct interrumpe la acción actual.
func (w *World) cancelAct(u *Unit, force bool) {
	e := u.Act
	if e == nil {
		return
	}
	u.Act = nil
	u.LockUntil = w.T
	if !force && w.T >= e.Release {
		return
	}
	k := e.Q[:0]
	for _, p := range e.Q {
		if p.S.Mark && w.T >= p.TT && !force { // lo ya marcado cae igualmente
			k = append(k, p)
			continue
		}
		if p.TID != 0 {
			w.ev("T", u.Pos, int(p.TID))
		}
	}
	e.Q = k
	for _, b := range w.beams {
		if b.U == u {
			b.Until = 0
		}
	}
	w.ev("c", u.Pos, u.ID)
}

func (w *World) execTick() {
	for i := 0; i < len(w.execs); i++ {
		e := w.execs[i]
		if e.U.Dead && e.U.Kind != KPlayer && !e.Quiet {
			// Un enemigo muerto no completa sus ataques.
			for _, p := range e.Q {
				if p.TID != 0 {
					w.ev("T", e.U.Pos, int(p.TID))
				}
			}
			e.Q = nil
		}
		if e.Chan && e.U.Act == e && e.U.Kind == KPlayer {
			e.Dir = e.U.Dir
		}
		for j := 0; j < len(e.Q); j++ {
			p := &e.Q[j]
			if !p.Locked && w.T >= p.TT-1e-9 {
				if !p.Told || (e.U.Team != TeamHero && !w.PvP && needsLock(p.S)) {
					p.G = w.pose(e, p.S, p.Rep)
					p.Locked = true
				}
				if !p.Told {
					p.Told = true
					p.TID = w.tele(e, p.S, p.G, p.T-w.T)
				}
			}
			if w.T >= p.T-1e-9 {
				q := *p
				e.Q = append(e.Q[:j], e.Q[j+1:]...)
				j--
				if !q.Locked {
					q.G = w.pose(e, q.S, q.Rep)
				}
				w.fire(e, q.S, q.G, q.Rep)
				if len(e.Q) == 0 {
					break
				}
			}
		}
		if len(e.Q) == 0 {
			if e.U.Act == e && w.T >= e.U.LockUntil {
				e.U.Act = nil
			}
			if e.U.Act != e {
				w.execs = append(w.execs[:i], w.execs[i+1:]...)
				i--
			}
		}
	}
}

func needsLock(s *content.Step) bool {
	switch s.K {
	case content.KHit, content.KProj, content.KZone, content.KBeam, content.KDash:
		return true
	}
	return false
}

// pose resuelve desde dónde y hacia dónde actúa un paso.
func (w *World) pose(e *Exec, s *content.Step, rep int) Pose {
	u := e.U
	g := Pose{u.Pos, e.Dir}
	switch s.O {
	case content.OSelf:
		if e.HasLand && s.K != content.KDash && s.K != content.KLeap && s.K != content.KBlink {
			g.P = e.Land
		}
	case content.OAim:
		g.P = e.Aim
	case content.OOrigin:
		g.P = e.Org
	case content.OVictim, content.OImpact, content.OPath:
		g.P = e.VicPos
	case content.OTarget:
		g.P = e.Aim
		t := e.Tgt
		if rep > 0 && u.Team != TeamHero && !w.PvP { // las repeticiones se reparten entre los héroes
			if ps := w.alivePlayers(); len(ps) > 1 {
				t = ps[(rep+int(e.T0*10))%len(ps)]
			}
		}
		if t != nil && t.Alive() {
			g.P = t.Pos
		}
	case content.ORandom:
		rad := 11.0
		c := u.Pos
		if w.M.Radius > 0 && u.IsBoss() {
			rad, c = w.M.Radius*0.92, w.M.Center
		}
		if ps := w.PlayersNear(u.Pos, 26); len(ps) > 0 && w.chance(0.5) && !w.PvP {
			q := ps[w.Rng.Intn(len(ps))]
			g.P = q.Pos.Add(mapa.Pol(w.rnd(0, 6.283), w.rnd(0, 4)))
		} else {
			g.P = c.Add(mapa.Pol(w.rnd(0, 6.283), math.Sqrt(w.Rng.Float64())*rad))
		}
	}
	if s.Rnd {
		g.D = w.rnd(-math.Pi, math.Pi)
		if s.Sh == content.ShLine && s.O == content.ORandom {
			g.P = g.P.Sub(mapa.Pol(g.D, s.Len/2))
		}
	}
	g.D += s.Rot * rad
	if s.N <= 1 && s.Ang != 0 && ((s.K == content.KHit && s.Sh == content.ShLine) || s.K == content.KProj) {
		g.D += s.Ang * rad
	}
	if s.Jit > 0 && rep > 0 {
		g.P = g.P.Add(mapa.Pol(w.rnd(0, 6.283), w.rnd(0.3, 1)*s.Jit))
	}
	if s.Off != 0 {
		g.P = g.P.Add(mapa.Pol(g.D, s.Off))
	}
	if s.Off2 != 0 {
		g.P = g.P.Add(mapa.Pol(g.D+math.Pi/2, s.Off2))
	}
	return g
}

// tele anuncia una zona de peligro. Devuelve su identificador.
func (w *World) tele(e *Exec, s *content.Step, g Pose, dur float64) uint32 {
	if dur < 0.04 {
		return 0
	}
	x := *s
	el := w.elem(e, s)
	switch s.K {
	case content.KHit:
	case content.KDash:
		x.Sh, x.Len, x.W, x.N, x.Full = content.ShLine, s.Dist+e.U.R, math.Max(s.W, e.U.R*2), 1, false
	case content.KBeam:
		x.Sh, x.N, x.Full = content.ShLine, 1, false
	case content.KZone:
	case content.KProj:
		if s.N > 3 || s.Home > 0 {
			return 0
		}
		x.Sh, x.Len, x.W, x.Full = content.ShLine, s.Rng, s.W*2, false
	default:
		return 0
	}
	id := w.obj()
	w.ev("t", g.P, int(id), int(x.Sh), g.P, g.D, x.R, x.R2, x.Ang, x.Len, x.W, max(1, x.N), x.Full, dur, int(el), e.U.Team, e.U.ID)
	return id
}

func (w *World) elem(e *Exec, s *content.Step) content.Elem {
	if e.HasEl && !s.HasEl {
		return e.El
	}
	return s.El
}

// fx anuncia un golpe de área para dibujar su efecto.
func (w *World) fx(e *Exec, s *content.Step, g Pose, r float64) {
	w.ev("f", g.P, int(s.Sh), g.P, g.D, s.R*r, s.R2*r, s.Ang, s.Len, s.W, max(1, s.N), s.Full, int(w.elem(e, s)), e.U.ID, e.Basic)
}

// run ejecuta pasos sueltos (disparadores, trampas, explosiones) desde un punto.
func (w *World) run(u *Unit, steps []*content.Step, o Exec) *Exec {
	if len(steps) == 0 {
		return nil
	}
	x := o
	x.U = u
	if x.A == nil {
		x.A = &content.Action{ID: "", Steps: steps}
	} else {
		a := *x.A
		a.Steps, a.Tele = steps, false
		x.A = &a
	}
	x.Quiet, x.Q = u.Team == TeamHero, nil
	x.Cast, x.HasLand = 0, false
	if u.Team != TeamHero {
		for _, s := range steps {
			if s.At > 0.2 {
				x.A.Tele = true
			}
		}
	}
	org := x.Org
	e := w.begin(&x)
	if org != (V{}) {
		e.Org = org
	}
	return e
}

func dirTo(a, b V, def float64) float64 {
	if d := b.Sub(a); d.Len() > 0.05 {
		return d.Ang()
	}
	return def
}

// targets devuelve los aliados a los que va dirigida una ayuda.
func (w *World) targets(u *Unit, s *content.Step) []*Unit {
	r := s.R
	if r == 0 {
		r = 10
	}
	switch s.To {
	case content.ToSelf:
		return []*Unit{u}
	case content.ToAllies:
		var out []*Unit
		w.near(u.Pos, r, func(x *Unit) bool {
			if w.ally(u, x) && x.Alive() && (u.Kind != KMob || x.Mob == nil || !x.Mob.Sub || x == u) {
				out = append(out, x)
			}
			return true
		})
		return out
	default:
		var best *Unit
		w.near(u.Pos, r, func(x *Unit) bool {
			if w.ally(u, x) && x.Alive() && (x.Kind != KPet || u.Kind != KPlayer) && (best == nil || x.Pct() < best.Pct()) {
				best = x
			}
			return true
		})
		if best == nil {
			best = u
		}
		return []*Unit{best}
	}
}

// fire ejecuta un paso.
func (w *World) fire(e *Exec, s *content.Step, g Pose, rep int) {
	u := e.U
	switch s.K {
	case content.KHit:
		w.fireHit(e, s, g)
	case content.KProj:
		w.fireProj(e, s, g, rep)
	case content.KZone:
		w.addZone(e, s, g)
	case content.KTrap:
		w.addTrap(e, s)
	case content.KBeam:
		w.addBeam(e, s, g)
	case content.KDash:
		w.fireDash(e, s)
	case content.KLeap:
		w.fireLeap(e, s)
	case content.KBlink:
		w.fireBlink(e, s)
	case content.KChainDash:
		w.fireChainDash(e, s)
	case content.KBuff:
		for _, t := range w.targets(u, s) {
			w.buff(u, t, s, e)
		}
	case content.KStatus:
		if s.BSt.Bad {
			t := e.Vic
			if t == nil {
				t = e.Tgt
			}
			if t != nil && t.Alive() && w.Foe(u, t) {
				for i := range s.St {
					w.applySt(u, t, &s.St[i], e)
				}
				w.apply(u, t, s.BSt, s.Dur, s.N)
			}
		} else {
			for _, t := range w.targets(u, s) {
				w.apply(u, t, s.BSt, s.Dur, s.N)
			}
		}
	case content.KStatusRand:
		if e.Vic != nil && e.Vic.Alive() {
			w.apply(u, e.Vic, s.Rand[w.Rng.Intn(len(s.Rand))], s.Dur, 1)
		}
	case content.KHeal:
		for _, t := range w.targets(u, s) {
			amt := t.MaxHP * s.HP / 100
			if s.C > 0 {
				amt += u.AtkV * s.C
			}
			w.heal(u, t, amt*e.Mult, !e.Proc)
		}
	case content.KShield:
		for _, t := range w.targets(u, s) {
			w.shield(u, t, t.MaxHP*s.HP/100*e.Mult, s.Dur, s, e.A)
		}
	case content.KSummon:
		w.summon(e, s, g)
	case content.KTaunt:
		w.near(u.Pos, s.R, func(x *Unit) bool {
			if w.Foe(u, x) {
				w.apply(u, x, w.C.Statuses["provocado"], s.Dur, 1)
				x.Threat[u] += u.AtkV * 20
				for i := range s.St {
					w.applySt(u, x, &s.St[i], e)
				}
			}
			return true
		})
		w.ev("f", u.Pos, int(content.ShCircle), u.Pos, 0, s.R, 0, 0, 0, 0, 1, false, 0, u.ID, false)
	case content.KRes:
		w.gain(u, s.V*e.Mult)
	case content.KCdr:
		w.cdr(u, s, e)
	case content.KCostHP:
		w.loseHP(u, u.MaxHP*s.V/100)
	case content.KParry:
		u.Effs = append(u.Effs, &Eff{ID: "parada", Name: "Parada", N: 1, Max: 1, Dur: s.Dur, Until: w.T + s.Dur, Src: u, Step: s, Hidden: true})
		w.ev("+", u.Pos, u.ID, "parada", 1, s.Dur, "", u.ID)
	case content.KChain:
		w.fireChain(e, s)
	case content.KDeathmark:
		if t := e.Tgt; t != nil && t.Alive() {
			x := &Eff{ID: "marca_muerte", Name: "Marca de la Muerte", N: 1, Max: 1, Dur: s.Dur, Until: w.T + s.Dur, Src: u, Step: s}
			w.dropEff(t, "marca_muerte", false)
			t.Effs = append(t.Effs, x)
			w.ev("+", t.Pos, t.ID, "marca_muerte", 1, s.Dur, "Marca de la Muerte", u.ID)
			for i := range s.St {
				w.applySt(u, t, &s.St[i], e)
			}
		}
	case content.KCleanse:
		for _, t := range w.targets(u, s) {
			w.cleanse(t)
		}
	case content.KRevive:
		for _, p := range w.Players {
			if p.Down && p.Team == u.Team && p.Pos.Dist(u.Pos) <= s.R {
				w.reviveUnit(p, u, s.HP/100)
			}
		}
	case content.KSteal:
		if u.Kind == KPlayer {
			w.note(Note{K: "robo", P: u, U: e.Vic, N: s.V})
		}
	case content.KRecast:
		if u.P != nil && u.P.Last != nil && e.Depth < 2 {
			l := u.P.Last
			x := *l
			x.Q, x.Proc, x.Mult, x.Depth, x.Quiet = nil, true, s.V/100, e.Depth+1, true
			x.Aim, x.Dir, x.HasLand = l.Aim, u.Dir, false
			var st []*content.Step
			for _, q := range l.A.Steps { // no repite desplazamientos ni invocaciones
				switch q.K {
				case content.KHit, content.KProj, content.KZone, content.KChain, content.KHeal, content.KShield:
					st = append(st, q)
				}
			}
			if len(st) > 0 {
				a := *l.A
				a.Steps = st
				x.A = &a
				w.begin(&x)
			}
		}
	case content.KTri:
		if e.Vic == nil {
			return
		}
		for i, el := range [3]content.Elem{content.Fue, content.Hie, content.Ray} {
			h := *s
			h.K, h.Sh, h.El, h.HasEl, h.C = content.KHit, content.ShCircle, el, true, s.C/3
			pos := e.VicPos
			w.after(0.09*float64(i), func() { w.fireHit(e, &h, Pose{pos, 0}) })
		}
	case content.KHalf:
		u.half = true
	case content.KDie:
		if u.Kind != KPlayer {
			u.HP = 0
			w.kill(u, nil)
		}
	case content.KMech:
		w.startMech(e, s)
	case content.KSay:
		w.ev("S", u.Pos, u.ID, s.Txt)
	}
}

func (w *World) fireHit(e *Exec, s *content.Step, g Pose) {
	u := e.U
	mult := 1.0
	if s.Corpse > 0 {
		for i, c := range w.corpses {
			if c.P.Dist(g.P) <= s.R+2 {
				mult = s.Corpse
				w.corpses = append(w.corpses[:i], w.corpses[i+1:]...)
				break
			}
		}
	}
	if s.Spend > 0 && u.P != nil {
		sp := u.P.Res
		u.P.Res = 0
		mult *= 1 + sp*s.Spend
	}
	ts := w.foes(u, s, g, s.All)
	if s.Cap > 0 && len(ts) > s.Cap {
		aim := g.P.Add(mapa.Pol(g.D, 1.2))
		if e.Tgt != nil && e.Tgt.Alive() {
			aim = e.Tgt.Pos
		}
		sort.Slice(ts, func(i, j int) bool { return ts[i].Pos.Dist(aim) < ts[j].Pos.Dist(aim) })
		ts = ts[:s.Cap]
	}
	w.fx(e, s, g, 1)
	for _, t := range ts {
		w.strike(e, s, t, g, mult)
	}
	if u.Kind == KPlayer && len(ts) >= 1 && !e.Proc {
		for _, tr := range u.Trigs {
			if tr.T.Ev == "golpe_multi" && float64(len(ts)) >= tr.T.N {
				w.trig(u, tr, e, ts[0])
			}
		}
	}
}

// strike golpea a un objetivo con un paso: daño, quiebre, estados, empujones y curas.
func (w *World) strike(e *Exec, s *content.Step, t *Unit, g Pose, mult float64) {
	u := e.U
	h := Hit{C: s.C * mult * e.Mult, El: w.elem(e, s), S: s, E: e, From: g.P, Basic: e.Basic, Skill: e.Skill, Proc: e.Proc, Trv: w.trv, Fix: w.fix}
	dmg, ok := w.hurt(u, t, h)
	if !ok {
		return
	}
	if s.Brk > 0 {
		w.brk(u, t, s.Brk*math.Max(0.5, e.Mult))
	}
	if t.Alive() {
		for i := range s.St {
			w.applySt(u, t, &s.St[i], e)
		}
		if s.Kb > 0 {
			d := dirTo(g.P, t.Pos, g.D)
			w.push(t, d, s.Kb, u)
		}
		if s.Pull > 0 {
			c := g.P
			if d := t.Pos.Dist(c); d > 0.6 {
				w.push(t, dirTo(t.Pos, c, 0), math.Min(s.Pull, d-0.4), u)
			}
		}
	}
	if s.HealHit > 0 {
		w.heal(u, u, u.MaxHP*s.HealHit/100, false)
	}
	if s.Leech > 0 {
		w.heal(u, u, dmg*s.Leech/100, false)
	}
	if t.Dead {
		if s.HealKill > 0 && !e.healKill {
			e.healKill = true
			w.heal(u, u, u.MaxHP*s.HealKill/100, false)
		}
		if s.ResetKill && u.P != nil && !e.resetDone {
			e.resetDone = true
			u.P.reset(e.Slot, w)
		}
	}
	if s.ResetCd != "" && u.P != nil && !e.resetDone {
		e.resetDone = true
		for i, a := range u.P.S.Slots {
			if a != nil && a.ID == s.ResetCd {
				u.P.reset(i+1, w)
			}
		}
	}
	e.hits++
	if e.Basic && !e.resDone && u.P != nil {
		e.resDone = true
		w.gain(u, u.P.S.Class.Res.Hit)
	}
}

func (w *World) applySt(u, t *Unit, a *content.StApply, e *Exec) {
	if !w.chance(a.P) {
		return
	}
	if !a.St.Bad {
		w.apply(u, u, a.St, a.Dur, a.N)
		return
	}
	w.apply(u, t, a.St, a.Dur, a.N)
}

// push desplaza a una unidad (empujón o atracción).
func (w *World) push(t *Unit, dir, dist float64, by *Unit) {
	if t.IsBoss() || t.Unstop() || (t.Mob != nil && (t.Mob.Big || t.Mob.MS == 0)) || (t.Forced != nil && t.Forced.Kind != "kb") || (t.Pet != nil && t.Pet.MS == 0) {
		return
	}
	if len(t.Elites) > 0 || t.Champion {
		dist *= 0.5
	}
	if t.Kind == KPlayer && t.P.Dodging(w) {
		return
	}
	b := w.M.Mueve(t.Pos, mapa.Pol(dir, dist), t.R*0.9, t.Fly)
	if !w.M.PasoLibre(t.Pos, b, t.R*0.82, t.Fly) { // al resbalar por una esquina, la recta la atravesaría
		b = w.M.Barrido(t.Pos, dir, dist, t.R*0.9, t.Fly)
	}
	if b.Dist(t.Pos) < 0.05 {
		return
	}
	dur := math.Max(0.12, math.Min(0.35, dist/14))
	t.Forced = &Forced{Kind: "kb", A: t.Pos, B: b, T0: w.clk(t), Dur: dur}
	w.ev("m", t.Pos, t.ID, "kb", t.Pos, b, dur)
}

func (w *World) fireDash(e *Exec, s *content.Step) {
	u := e.U
	if u.Rooted() && u.Kind != KPlayer {
		return
	}
	d := e.Dir
	if s.Re && e.Tgt != nil {
		if e.U.Team != TeamHero {
			if ps := w.alivePlayers(); len(ps) > 1 {
				e.Tgt = ps[w.Rng.Intn(len(ps))]
			}
		}
		d = dirTo(u.Pos, e.Tgt.Pos, d)
		e.Dir = d
	}
	if s.DirBack {
		d += math.Pi
	}
	dist := s.Dist
	if u.Kind == KPlayer {
		dist *= 1 + u.Cur[content.DashAdd]/100
	}
	b := w.M.Barrido(u.Pos, d, dist, u.R*0.9, u.Fly)
	if c := w.confina(u, b); c != b && w.M.PasoLibre(u.Pos, c, u.R*0.85, u.Fly) {
		b = c
	}
	dur := math.Max(0.05, b.Dist(u.Pos)/math.Max(1, s.Spd))
	u.Forced = &Forced{Kind: "dash", A: u.Pos, B: b, T0: w.clk(u), Dur: dur, S: s, E: e, Hit: map[*Unit]bool{}, LastZone: u.Pos, Inv: s.Inv}
	if !s.DirBack {
		u.Dir = d
	}
	w.ev("m", u.Pos, u.ID, "dash", u.Pos, b, dur)
}

func (w *World) fireLeap(e *Exec, s *content.Step) {
	u := e.U
	to := e.Aim
	if s.Re && e.Tgt != nil {
		if u.Team != TeamHero {
			if ps := w.alivePlayers(); len(ps) > 1 {
				e.Tgt = ps[w.Rng.Intn(len(ps))]
			}
		}
		to = e.Tgt.Pos
	}
	b := w.landing(u, to, s.Rng)
	e.Land, e.HasLand = b, true
	if b.Dist(u.Pos) > 0.1 {
		u.Dir = dirTo(u.Pos, b, u.Dir)
	}
	u.Forced = &Forced{Kind: "leap", A: u.Pos, B: b, T0: w.clk(u), Dur: s.Dur, S: s, E: e, Inv: s.Hide || u.Kind == KPlayer}
	w.ev("m", u.Pos, u.ID, "leap", u.Pos, b, s.Dur)
}

// landing limita un destino al alcance y a terreno válido.
func (w *World) landing(u *Unit, to V, rng float64) V {
	d := to.Sub(u.Pos)
	if l := d.Len(); l > rng && rng > 0 {
		to = u.Pos.Add(d.Mul(rng / l))
	}
	to = w.confina(u, to)
	p := w.M.Cercano(to, u.R*0.9, u.Fly)
	if !w.M.Cruza(u.Pos, p) && (u.Kind == KPlayer || !w.alcanza(u, p)) { // nadie atraviesa muros ni puertas cerradas
		p = w.M.Barrido(u.Pos, dirTo(u.Pos, to, u.Dir), to.Dist(u.Pos), u.R*0.9, u.Fly)
	}
	return p
}

// alcanza indica si la unidad podría llegar andando hasta el punto.
func (w *World) alcanza(u *Unit, p V) bool {
	return w.M.Llega(u.Pos, p, math.Min(u.R, 0.75), u.Fly, 1500)
}

// confina mantiene a los jefes (y sus reflejos) dentro de su sala.
func (w *World) confina(u *Unit, p V) V {
	if w.ArR <= 0 || u.B == nil && u.Tag != "clon" {
		return p
	}
	lim := math.Max(1, w.ArR-u.R*0.5)
	if d := p.Sub(w.ArC); d.Len() > lim {
		return w.ArC.Add(d.Norm().Mul(lim))
	}
	return p
}

func (w *World) fireBlink(e *Exec, s *content.Step) {
	u := e.U
	to := u.Pos.Add(mapa.Pol(e.Dir, s.Rng))
	t := e.Tgt
	if s.Re && u.Team != TeamHero {
		if ps := w.alivePlayers(); len(ps) > 0 {
			t = ps[w.Rng.Intn(len(ps))]
			e.Tgt = t
		}
	}
	switch {
	case s.Behind && t != nil && t.Alive():
		to = t.Pos.Sub(mapa.Pol(t.Dir, t.R+u.R+0.5))
		if !w.M.Libre(to, u.R*0.9, u.Fly) || !w.M.Ve(t.Pos, to) {
			to = t.Pos.Add(mapa.Pol(dirTo(t.Pos, u.Pos, 0), t.R+u.R+0.4))
		}
	case s.Away && t != nil:
		to = u.Pos.Add(mapa.Pol(dirTo(t.Pos, u.Pos, e.Dir)+w.rnd(-0.7, 0.7), s.Rng))
	}
	b := w.landing(u, to, s.Rng+1)
	if u.Kind == KPlayer {
		b = w.landing(u, to, s.Rng+0.5)
	}
	e.Land, e.HasLand = b, true
	a := u.Pos
	u.Pos = b
	u.Forced = nil
	if t != nil && (s.Behind || s.Away) {
		u.Dir = dirTo(b, t.Pos, u.Dir)
		e.Dir = u.Dir
	}
	w.ev("m", b, u.ID, "blink", a, b, 0.0)
}

func (w *World) fireChainDash(e *Exec, s *content.Step) {
	u := e.U
	every := s.Every
	if every == 0 {
		every = 0.14
	}
	seen := map[*Unit]int{}
	total := float64(s.N) * every
	w.apply(u, u, w.C.Statuses["invulnerable"], total+0.1, 1)
	u.LockUntil = math.Max(u.LockUntil, w.T+total)
	for i := 0; i < s.N; i++ {
		w.after(float64(i)*every, func() {
			if !u.Alive() {
				return
			}
			var best *Unit
			bs := 1e9
			w.near(u.Pos, s.R, func(x *Unit) bool {
				if w.Foe(u, x) && w.M.Ve(u.Pos, x.Pos) {
					if sc := float64(seen[x])*20 + x.Pos.Dist(u.Pos); sc < bs {
						best, bs = x, sc
					}
				}
				return true
			})
			if best == nil {
				return
			}
			seen[best]++
			a := u.Pos
			b := w.M.Cercano(best.Pos.Add(mapa.Pol(w.rnd(0, 6.283), best.R+u.R+0.3)), u.R*0.9, false)
			if !w.M.Ve(a, b) {
				b = a
			}
			u.Pos, u.Dir = b, dirTo(b, best.Pos, u.Dir)
			w.ev("m", b, u.ID, "blink", a, b, 0.0)
			w.strike(e, s, best, Pose{u.Pos, u.Dir}, 1)
			w.ev("f", best.Pos, int(content.ShCircle), best.Pos, 0, 1.0, 0, 0, 0, 0, 1, false, int(w.elem(e, s)), u.ID, false)
		})
	}
}

func (w *World) fireChain(e *Exec, s *content.Step) {
	u := e.U
	t := e.Tgt
	if e.Vic != nil {
		t = e.Vic
	}
	if t == nil || !w.Foe(u, t) {
		t = w.nearest(u, u.Pos, math.Max(s.R, 9), nil)
	}
	seen := map[*Unit]bool{}
	from := u.Pos
	pts := []any{u.Pos.X, u.Pos.Y}
	for i := 0; i < s.N && t != nil; i++ {
		seen[t] = true
		pts = append(pts, t.Pos.X, t.Pos.Y)
		w.strike(e, s, t, Pose{from, dirTo(from, t.Pos, 0)}, 1)
		from = t.Pos
		t = w.nearest(u, from, s.R, seen)
	}
	if len(pts) > 2 {
		w.ev("C", u.Pos, pts, int(w.elem(e, s)))
	}
}
