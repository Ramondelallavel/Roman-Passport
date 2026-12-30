package sim

import (
	"math"

	"forja/internal/content"
	"forja/internal/mapa"
)

// BossState es el estado de combate de un jefe.
type BossState struct {
	B       *content.Boss
	Phase   int
	Engaged bool
	T0      float64
	Rage    float64 // instante de furia
	Raged   bool
	Esc     float64 // daño acumulado por la furia prolongada
	EscT    float64
	Mechs   int // mecánicas activas que lo ocupan
	Busy    float64
	Int     *Mech // interrupción en curso
	Link    *Mech
	Pil     *Mech // columnas que lo protegen
	Twins   []*Unit
	Fallen  bool // gemelo derrotado temporalmente
	FallAt  float64
	Copy    *Unit
	Shift   float64 // fin de la transición de fase
	MechCD  float64
	Last    *content.Action
	Np      int
	CopyAct []*content.Action
	Clones  []*Unit
	Reset   float64
}

func (w *World) initBoss(u *Unit, b *content.Boss) {
	u.B = &BossState{B: b, Rage: 1e9, Np: max(1, len(w.presentes()))}
	u.B.MechCD = w.T + 8
	if b.Copy {
		if ps := w.presentes(); len(ps) > 0 {
			p := ps[w.Rng.Intn(len(ps))]
			u.B.Copy = p
			for i, a := range p.P.S.Slots {
				if a != nil && i < 4 {
					c := a.Clone()
					c.CD, c.Tele = math.Max(5, a.CD*1.2), true
					c.Cast = math.Max(0.6, a.Cast)
					c.Aim, c.W = content.AimTarget, 8
					if c.Rng == 0 {
						c.Rng = 9
					}
					c.Ch = 0
					ok := true
					c.Each(func(s *content.Step) {
						if s.K == content.KSummon || s.K == content.KParry || s.K == content.KTaunt || s.K == content.KTrap || s.K == content.KRevive || s.K == content.KBeam || s.K == content.KDeathmark || s.K == content.KChainDash {
							ok = false
						}
						s.C *= 0.55
						if s.HP > 0 {
							s.HP *= 0.15
						}
					})
					if ok {
						u.B.CopyAct = append(u.B.CopyAct, c)
					}
				}
			}
		}
	}
}

// SpawnBoss crea un jefe (y sus gemelos) en un punto.
func (w *World) SpawnBoss(b *content.Boss, lvl int, p V, o SpawnOpt) *Unit {
	n := 1
	if len(b.TwinNames) > 1 {
		n = len(b.TwinNames)
	}
	var all []*Unit
	for i := 0; i < n; i++ {
		q, op := p, o
		if n > 1 {
			q = p.Add(mapa.Pol(float64(i)*2*math.Pi/float64(n), 3.5))
			op.Name = b.TwinNames[i]
		}
		op.Dir = math.Pi / 2
		all = append(all, w.SpawnMob(b.M, lvl, q, op))
	}
	for _, u := range all {
		if n > 1 {
			u.B.Twins = all
		}
		w.evBoss(u, 0)
	}
	return all[0]
}

func (w *World) evBoss(u *Unit, kind int) { w.evBossTo(u, kind, nil) }

func (w *World) evBossTo(u *Unit, kind int, to *Unit) {
	p := u.B.B.Phases[u.B.Phase]
	if to != nil {
		w.evTo(to, "B", u.ID, u.B.B.ID, u.B.Phase, len(u.B.B.Phases), p.Name, "", kind, u.B.Engaged)
		return
	}
	w.evAll("B", u.ID, u.B.B.ID, u.B.Phase, len(u.B.B.Phases), p.Name, p.Say, kind, u.B.Engaged)
}

// Rescale ajusta la vida del jefe al número de héroes presentes (jefes mundiales).
func (w *World) Rescale(u *Unit, np int) {
	if u.B == nil || np <= u.B.Np {
		return
	}
	k := ScaleHP(np) / ScaleHP(u.B.Np)
	kb := (1 + 0.55*float64(np-1)) / (1 + 0.55*float64(u.B.Np-1))
	u.B.Np = np
	u.Base[content.HP] *= k
	pct := u.HP / u.MaxHP
	w.recalc(u)
	u.HP = u.MaxHP * pct
	u.BrkMax *= kb
}

// dmgIn modifica el daño que recibe el jefe según sus mecánicas.
func (b *BossState) dmgIn(w *World, t *Unit, h Hit) float64 {
	k := 1.0
	if w.T < b.Shift || b.Fallen {
		return 0
	}
	if b.Pil != nil && b.Pil.left > 0 {
		k *= 1 - math.Min(97, b.Pil.S.P("red", 0))/100
	}
	if b.Link != nil {
		d := b.Link.S.P("d", 9)
		for _, x := range b.Twins {
			if x != t && x.Alive() && !x.B.Fallen && x.Pos.Dist(t.Pos) < d {
				k *= 1 - b.Link.S.P("red", 60)/100
				break
			}
		}
	}
	if len(b.Clones) > 0 {
		k *= 0.6
	}
	return k
}

func (w *World) engage(u *Unit) {
	b := u.B
	if b.Engaged {
		return
	}
	b.Engaged = true
	b.T0 = w.T
	b.MechCD = w.T + 7
	u.AI.GCD = w.T + 1.2
	w.evBoss(u, 1)
	w.note(Note{K: "jefe_inicio", U: u})
	for _, x := range b.Twins {
		if x != u && !x.B.Engaged {
			w.engage(x)
		}
	}
	w.runEnter(u, b.B.Phases[0])
}

func (w *World) runEnter(u *Unit, p *content.Phase) {
	if len(p.Enter) == 0 {
		return
	}
	t := u.AI.Tgt
	x := Exec{Proc: false, Dir: u.Dir, Aim: u.Pos, Tgt: t}
	w.run(u, p.Enter, x)
}

func (w *World) bossHurt(u *Unit, dmg float64) {
	b := u.B
	w.engage(u)
	next := b.Phase + 1
	if next < len(b.B.Phases) && u.Pct() <= b.B.Phases[next].HP {
		w.nextPhase(u)
	}
	if b.Int != nil {
		b.Int.acc += dmg
	}
}

func (w *World) nextPhase(u *Unit) {
	b := u.B
	b.Phase++
	p := b.B.Phases[b.Phase]
	u.HP = math.Max(u.HP, u.MaxHP*(p.HP-0.01))
	w.cancelAct(u, true)
	w.dropEff(u, "quebrado", false)
	u.Brk = 0
	b.Shift = w.T + 1.6
	u.LockUntil = w.T + 1.6
	u.AI.GCD = w.T + 1.9
	b.MechCD = w.T + 3.0
	w.evBoss(u, 2)
	w.note(Note{K: "jefe_fase", U: u, N: float64(b.Phase)})
	// Onda de choque que abre espacio
	w.near(u.Pos, u.R+4, func(x *Unit) bool {
		if w.Foe(u, x) && x.Kind == KPlayer {
			w.push(x, dirTo(u.Pos, x.Pos, 0), 3, u)
		}
		return true
	})
	w.ev("f", u.Pos, int(content.ShRing), u.Pos, 0, u.R+4, u.R, 0, 0, 0, 1, false, 0, u.ID, false)
	w.after(1.2, func() {
		if u.Alive() {
			w.runEnter(u, p)
		}
	})
}

// bossLethal decide si el jefe cae de verdad.
func (w *World) bossLethal(u, by *Unit) bool {
	b := u.B
	if next := b.Phase + 1; next < len(b.B.Phases) {
		w.nextPhase(u)
		return true
	}
	if len(b.Twins) > 1 {
		left := 0
		for _, x := range b.Twins {
			if x != u && x.Alive() && !x.B.Fallen {
				left++
			}
		}
		if left > 0 {
			rev := b.B.TwinRevive
			if rev == 0 {
				rev = 12
			}
			b.Fallen = true
			b.FallAt = w.T + rev
			u.HP = 1
			u.Untarget = true
			w.cancelAct(u, true)
			w.ev("tw", u.Pos, u.ID, rev)
			w.ev("S", u.Pos, u.ID, "¡Todavía no… los míos me levantarán!")
			return true
		}
		for _, x := range b.Twins { // cae el último: mueren todos
			if x != u && !x.Dead {
				x.B.Fallen, x.Untarget = false, false
				x.B.Twins = nil
				x.NoLoot = true
				x.HP = 0
				w.kill(x, by)
			}
		}
	}
	return false
}

func (w *World) killedBoss(u, by *Unit) {
	if u.B == nil {
		return
	}
	for _, m := range w.mechs {
		if m.U == u {
			m.done = true
			w.mechClear(m)
			w.evAll("Mx", int(m.ID), false)
		}
	}
	w.evBoss(u, 3)
	for _, c := range u.B.Clones {
		if !c.Dead {
			w.Remove(c, "fin")
		}
	}
	// Sus esbirros se desvanecen con él
	for _, x := range w.Units {
		if x != u && !x.Dead && x.Kind == KMob && x.Mob.Sub && x.Team == u.Team && x.Pos.Dist(u.Pos) < 40 && x.B == nil {
			w.Remove(x, "fin")
		}
	}
	if len(u.B.Twins) == 0 || !u.NoLoot {
		w.note(Note{K: "jefe", P: by, U: u, ID: u.B.B.ID, At: u.Pos, N: w.T - u.B.T0})
	}
}

// ResetBoss devuelve al jefe a su estado inicial cuando el grupo cae.
func (w *World) ResetBoss(u *Unit) {
	b := u.B
	for _, m := range w.mechs {
		if m.U == u {
			m.done = true
			w.mechClear(m)
			w.evAll("Mx", int(m.ID), false)
		}
	}
	for _, c := range b.Clones {
		if !c.Dead {
			w.Remove(c, "fin")
		}
	}
	w.cancelAct(u, true)
	for len(u.Effs) > 0 {
		w.dropEff(u, u.Effs[0].ID, false)
	}
	u.Pos, u.HP, u.Brk, u.Untarget = u.Home, u.MaxHP, 0, false
	u.Threat = map[*Unit]float64{}
	u.Credit = map[*Unit]float64{}
	u.Shields = nil
	u.AI.Tgt, u.AI.State = nil, aiIdle
	u.AI.CD = map[*content.Action]float64{}
	tw, cp, ca, np := b.Twins, b.Copy, b.CopyAct, b.Np
	if b.Esc > 0 {
		u.DmgMul /= b.Esc
	}
	*b = BossState{B: b.B, Rage: 1e9, Twins: tw, Copy: cp, CopyAct: ca, Np: np}
	w.evBoss(u, 4)
}

func (w *World) bossTick(u *Unit) {
	b, a := u.B, u.AI
	if b.Fallen {
		if w.T >= b.FallAt {
			b.Fallen, u.Untarget = false, false
			u.HP = u.MaxHP * 0.35
			w.ev("tw", u.Pos, u.ID, 0.0)
		}
		return
	}
	if !b.Engaged {
		if t := w.nearest(u, u.Pos, u.R+9, nil); t != nil && w.M.Ve(u.Pos, t.Pos) {
			a.Tgt = t
			w.engage(u)
		}
		return
	}
	// Sin nadie en pie: reinicio del combate
	if len(w.PlayersNear(u.Pos, 40)) == 0 || len(w.alivePlayers()) == 0 {
		if b.Reset == 0 {
			b.Reset = w.T + 5
		} else if w.T > b.Reset {
			w.ResetBoss(u)
		}
		return
	}
	b.Reset = 0
	if !b.Raged && w.T >= b.Rage {
		b.Raged, b.Esc, b.EscT = true, 1, w.T+20
		w.setEff(u, u, w.C.Statuses["enfurecido"], 9999, 1)
		w.ev("S", u.Pos, u.ID, "¡Basta de juegos!")
	}
	if b.Raged && w.T >= b.EscT { // la furia crece: ningún combate se eterniza
		b.EscT = w.T + 12
		b.Esc *= 1.1
		u.DmgMul *= 1.1
	}
	if w.T < b.Shift || w.T < b.Busy || (u.Act != nil && w.T < u.LockUntil) {
		if u.Act != nil && u.Act.Chan && u.MvMul > 0 && a.Tgt != nil && a.Tgt.Alive() && w.T > u.Act.T0+u.Act.Cast && a.Tgt.Pos.Dist(u.Pos) > u.R+0.5 {
			w.walk(u, dirTo(u.Pos, a.Tgt.Pos, u.Dir), u.Spd*u.MvMul)
		}
		return
	}
	if w.T >= a.Next {
		a.Next = w.T + 0.5
		w.bossTarget(u)
	}
	t := a.Tgt
	if t == nil || !t.Alive() {
		w.bossTarget(u)
		return
	}
	d := t.Pos.Dist(u.Pos) - t.R - u.R*0.6
	u.Dir = turn(u.Dir, dirTo(u.Pos, t.Pos, u.Dir), 5*DT)
	if w.T >= a.GCD {
		if w.bossAttack(u, t) {
			return
		}
	}
	if u.Mob.MS <= 0 || u.Rooted() {
		return
	}
	near := u.R*0.5 + 1.4
	if d > near {
		w.moveTo(u, t.Pos, u.Spd, near)
	} else if w.T < a.GCD-0.3 {
		w.strafe(u, t, d, near)
	}
}

func (w *World) bossTarget(u *Unit) {
	a := u.AI
	for _, e := range u.Effs {
		if e.St != nil && e.St.Taunt && e.Src != nil && e.Src.Alive() {
			a.Tgt = e.Src
			return
		}
	}
	var best *Unit
	bs := -1.0
	for _, x := range w.Units {
		if !w.Foe(u, x) || x.Kind == KMob || x.Pos.Dist(u.Pos) > 45 {
			continue
		}
		s := (u.Threat[x] + u.MaxHP*0.002) * (1 - math.Min(0.9, x.Cur[content.Aggro]/100)) / (8 + x.Pos.Dist(u.Pos))
		if x.Stealth() {
			s *= 0.2
		}
		if x == a.Tgt {
			s *= 1.25
		}
		if s > bs {
			best, bs = x, s
		}
	}
	a.Tgt = best
}

func isMech(a *content.Action) bool {
	for _, s := range a.Steps {
		if s.K == content.KMech {
			return true
		}
	}
	return false
}

// bossAttack elige un ataque de la fase actual: las mecánicas se espacian y no se solapan.
func (w *World) bossAttack(u, t *Unit) bool {
	b, a := u.B, u.AI
	p := b.B.Phases[b.Phase]
	list := p.Atk
	if len(b.CopyAct) > 0 {
		list = append(append([]*content.Action{}, list...), b.CopyAct...)
	}
	d := t.Pos.Dist(u.Pos) - t.R - u.R*0.6
	los := w.M.Ve(u.Pos, t.Pos)
	type op struct {
		a *content.Action
		w float64
	}
	var ops []op
	tot := 0.0
	for _, x := range list {
		m := isMech(x)
		if m && (w.T < b.MechCD || b.Mechs > 0 || !w.mechOK(u, x)) {
			continue
		}
		if !w.usable(u, t, x, d, los || u.R > 2) {
			continue
		}
		g := float64(x.W)
		if g == 0 {
			g = 10
		}
		if x == b.Last {
			g *= 0.25
		}
		if m {
			g *= 2.6
		}
		ops = append(ops, op{x, g})
		tot += g
	}
	if len(ops) == 0 {
		return false
	}
	r := w.Rng.Float64() * tot
	x := ops[0].a
	for _, o := range ops {
		if r -= o.w; r <= 0 {
			x = o.a
			break
		}
	}
	b.Last = x
	tg := t
	if ps := w.alivePlayers(); len(ps) > 1 && w.chance(0.3) && x.Rng > 8 { // a veces elige a otro héroe
		q := ps[w.Rng.Intn(len(ps))]
		if q.Pos.Dist(u.Pos) < x.Rng {
			tg = q
		}
	}
	gcd := 1.15 / (w.Diff.Spd * w.Diff.Spd)
	if b.Phase == len(b.B.Phases)-1 {
		gcd *= 0.8
	}
	w.cast(u, tg, x, gcd)
	if isMech(x) {
		b.MechCD = w.T + 11/w.Diff.Spd
		a.GCD += 0.4
	}
	return true
}

// ---- Afijos del Eclipse ----

func (w *World) affixTick() {
	if len(w.Affix) == 0 {
		return
	}
	if w.Affix["ax_tormenta"] && w.T >= w.axTorm {
		w.axTorm = w.T + 12
		if ps := w.alivePlayers(); len(ps) > 0 {
			p := ps[w.Rng.Intn(len(ps))]
			if w.T-p.LastHurt < 8 || w.T-p.LastHit < 8 {
				e := w.env(p.Lvl + 5)
				st := []*content.Step{{K: content.KHit, Sh: content.ShCircle, R: 2.6, C: 2.0, El: content.Ray, HasEl: true, O: content.OTarget, At: 1.1, Rep: 1, N: 1, Dmax: 99}}
				w.run(e, st, Exec{Tgt: p, Aim: p.Pos, Dir: 0, Vic: p, VicPos: p.Pos})
			}
		}
	}
	if w.Affix["ax_escarcha"] && w.Tick%20 == 0 {
		for _, p := range w.alivePlayers() {
			if w.T-p.LastMove > 1.6 && (w.T-p.LastHit < 6 || w.T-p.LastHurt < 6) {
				w.apply(w.env(p.Lvl), p, w.C.Statuses["frio"], 4, 1)
			}
		}
	}
	if w.Affix["ax_vacio"] && w.Tick%20 == 0 {
		for _, p := range w.alivePlayers() {
			if w.T-p.LastHit > 6 && w.T-p.LastHurt > 6 && p.Pct() > 0.35 {
				w.loseHP(p, p.MaxHP*0.01)
			}
		}
	}
	if w.Affix["ax_furia"] && w.Tick%10 == 0 {
		for _, u := range w.Units {
			if u.Kind == KMob && u.Alive() && u.B == nil && !u.Mob.Sub && u.Pct() < 0.3 && u.Has("enfurecido") == nil {
				w.setEff(u, u, w.C.Statuses["enfurecido"], 9999, 1)
			}
		}
	}
}

func (w *World) charco(t *Unit) {
	e := w.env(t.Lvl)
	s := &content.Step{K: content.KZone, Sh: content.ShCircle, R: 2.6, Dur: 8, Tick: 1, Heal: 5, El: content.Som, HasEl: true, Rep: 1, N: 1}
	w.addZone(&Exec{U: e, A: &content.Action{ID: "charco"}, Mult: 1}, s, Pose{t.Pos, 0})
}

func (w *World) eco(t *Unit) {
	e := w.env(t.Lvl)
	s := []*content.Step{{K: content.KHit, Sh: content.ShCircle, R: 4.2, C: 2.4, El: content.Som, HasEl: true, O: content.OVictim, At: 1.8, Rep: 1, N: 1, Dmax: 99}}
	w.run(e, s, Exec{VicPos: t.Pos, Aim: t.Pos})
}

// env es la unidad ficticia que firma el daño del entorno.
func (w *World) env(lvl int) *Unit {
	if w.envU == nil {
		w.envU = &Unit{Kind: KMob, Team: TeamMob, Name: "Entorno", Untarget: true, Threat: map[*Unit]float64{}, thornAt: map[uint16]float64{}, firstHit: map[*Unit]bool{}, Credit: map[*Unit]float64{}, Mob: w.C.MobL[0], Scale: 1, HP: 1, MaxHP: 1}
	}
	u := w.envU
	u.Lvl = lvl
	u.AtkV = MobAtk(lvl)
	u.DmgMul = w.Diff.Dmg * w.DmgMul
	return u
}
