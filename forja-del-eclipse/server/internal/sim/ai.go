package sim

import (
	"math"

	"forja/internal/content"
	"forja/internal/mapa"
)

const (
	aiIdle = iota
	aiChase
	aiReturn
	aiFlee
)

// AI es el estado de decisión de una criatura.
type AI struct {
	State   int
	Tgt     *Unit
	Next    float64 // próxima decisión
	GCD     float64 // próximo ataque permitido
	CD      map[*content.Action]float64
	Path    []V
	PathAt  float64
	PathTo  V
	Side    float64
	SideAt  float64
	Wander  V
	WanderT float64
	Hatch   float64
	RevealT float64
	Slept   bool
	Woke    bool
}

// activo es la distancia a la que se simula un enemigo.
const activo = 44.0

func (w *World) aggroR(u *Unit) float64 {
	r := 9.5
	switch u.Mob.AI {
	case "caster", "ranged", "support", "flyer":
		r = 11
	case "turret":
		r = 13
	case "flee":
		r = 9
	}
	if u.Champion || len(u.Elites) > 0 {
		r += 2
	}
	switch u.Tag {
	case "", "campo":
	case "fosa": // la fosa se limpia grupo a grupo
		r += 2
	default:
		r += 8
	}
	return r
}

// wake despierta a un enemigo atacado y a su manada.
func (w *World) wake(t, by *Unit) {
	a := t.AI
	if a == nil || by == nil || t.Kind != KMob || a.State == aiReturn {
		return
	}
	if t.Hidden {
		w.reveal(t)
	}
	if a.Tgt == nil || !a.Tgt.Alive() {
		if w.Foe(t, by) {
			a.Tgt = by
			a.State = aiChase
		}
	}
	if !a.Woke {
		a.Woke = true
		w.near(t.Pos, 9, func(x *Unit) bool {
			if x != t && x.Kind == KMob && x.Team == t.Team && x.AI != nil && x.AI.State == aiIdle && x.AI.Tgt == nil && !x.Hidden && x.Mob.AI != "inert" && x.Mob.AI != "flee" {
				x.AI.Tgt, x.AI.State, x.AI.Woke = by, aiChase, true
				x.AI.GCD = w.T + w.rnd(0.3, 1.1)
			}
			return true
		})
	}
}

func (w *World) reveal(u *Unit) {
	u.Hidden = false
	u.AI.RevealT = w.T
	w.ev("hv", u.Pos, u.ID, u.Pos)
}

func (w *World) mobTick(u *Unit) {
	if u.Forced != nil {
		w.advance(u, w.T)
		return
	}
	u.Moving = false
	if u.Kind == KPet {
		w.petTick(u)
		return
	}
	a := u.AI
	// Reposo si no hay héroes cerca
	if (w.Tick+int(u.ID))%10 == 0 {
		a.Slept = u.B == nil && len(w.PlayersNear(u.Pos, activo)) == 0
	}
	if a.Slept {
		if a.State != aiIdle {
			w.goHome(u)
		}
		return
	}
	if u.Stunned() {
		return
	}
	if u.Feared() {
		if f := w.nearest(u, u.Pos, 14, nil); f != nil {
			w.walk(u, dirTo(f.Pos, u.Pos, u.Dir), u.Spd*0.8)
		}
		return
	}
	if u.B != nil {
		w.bossTick(u)
		return
	}
	switch u.Mob.AI {
	case "inert":
		w.inert(u)
		return
	case "flee":
		w.fleeTick(u)
		return
	}
	if u.Hidden {
		if t := w.nearest(u, u.Pos, u.Mob.Hid, nil); t != nil {
			w.reveal(u)
			a.Tgt, a.State = t, aiChase
			a.GCD = w.T + 0.35
			w.wake(u, t)
		}
		return
	}
	if u.Act != nil && w.T < u.LockUntil {
		e := u.Act
		if e.Chan && u.MvMul > 0 && e.Tgt != nil && e.Tgt.Alive() && w.T > e.T0+e.Cast {
			if d := e.Tgt.Pos.Dist(u.Pos); d > u.R+e.Tgt.R {
				w.walk(u, dirTo(u.Pos, e.Tgt.Pos, u.Dir), u.Spd*u.MvMul)
			}
		}
		return
	}
	if w.T >= a.Next {
		a.Next = w.T + 0.25 + w.Rng.Float64()*0.1
		w.think(u)
	}
	switch a.State {
	case aiIdle:
		w.idle(u)
	case aiReturn:
		if u.Pos.Dist(u.Home) < 1.2 {
			a.State = aiIdle
			a.Woke = false
			u.Untarget = false
			u.HP = u.MaxHP
			return
		}
		u.HP = math.Min(u.MaxHP, u.HP+u.MaxHP*0.25*DT)
		w.moveTo(u, u.Home, u.Spd*1.6, 0.5)
	case aiChase:
		w.fight(u)
	}
}

func (w *World) goHome(u *Unit) {
	a := u.AI
	a.Tgt, a.State, a.Path = nil, aiReturn, nil
	u.Threat = map[*Unit]float64{}
	u.Credit = map[*Unit]float64{}
	u.firstHit = map[*Unit]bool{}
	w.cancelAct(u, true)
	if u.Tag != "" && u.Tag != "campo" { // los enemigos de sala no huyen: solo esperan
		a.State = aiIdle
		a.Woke = false
		return
	}
	u.Untarget = true
	if a.Slept {
		u.Pos, u.HP, a.State, u.Untarget = u.Home, u.MaxHP, aiIdle, false
		a.Woke = false
	}
}

// think elige objetivo.
func (w *World) think(u *Unit) {
	a := u.AI
	if a.State == aiReturn {
		return
	}
	for _, e := range u.Effs {
		if e.St != nil && e.St.Taunt && e.Src != nil && e.Src.Alive() {
			a.Tgt, a.State = e.Src, aiChase
			return
		}
	}
	if a.Tgt != nil && (!a.Tgt.Alive() || a.Tgt.Untarget || (a.Tgt.Stealth() && w.Rng.Float64() < 0.5)) {
		delete(u.Threat, a.Tgt)
		a.Tgt = nil
	}
	if a.State == aiIdle {
		r := w.aggroR(u)
		var best *Unit
		bd := 1e9
		w.near(u.Pos, r, func(x *Unit) bool {
			if !w.Foe(u, x) || x.Stealth() {
				return true
			}
			d := x.Pos.Dist(u.Pos)
			if g := x.Cur[content.Aggro]; g > 0 { // «Nadie te recuerda»: te detectan a la mitad
				d /= 1 - math.Min(80, g)/100
			}
			if d < bd && d < r && w.M.Ve(u.Pos, x.Pos) {
				best, bd = x, d
			}
			return true
		})
		if best != nil {
			a.Tgt, a.State = best, aiChase
			a.GCD = w.T + w.rnd(0.35, 1.0)/w.Diff.Spd
			w.wake(u, best)
		}
		return
	}
	// Objetivo con más amenaza (corregida por distancia)
	var best *Unit
	bs := -1.0
	w.near(u.Pos, 26, func(x *Unit) bool {
		if !w.Foe(u, x) || (x.Stealth() && x != a.Tgt) {
			return true
		}
		if x.Kind == KPet && x.Pet.AI == "turret" && x.Pos.Dist(u.Pos) > 7 {
			return true
		}
		s := (u.Threat[x] + u.MaxHP*0.03) * (1 - math.Min(0.9, x.Cur[content.Aggro]/100)) / (4 + x.Pos.Dist(u.Pos))
		if x == a.Tgt {
			s *= 1.4
		}
		if s > bs {
			best, bs = x, s
		}
		return true
	})
	if best == nil {
		w.goHome(u)
		return
	}
	a.Tgt = best
	if (u.Tag == "" || u.Tag == "campo") && u.Pos.Dist(u.Home) > 32 {
		w.goHome(u)
	}
}

func (w *World) idle(u *Unit) {
	a := u.AI
	if u.Mob.MS == 0 || u.Tag != "" && u.Tag != "campo" {
		return
	}
	if w.T > a.WanderT {
		a.WanderT = w.T + w.rnd(3, 9)
		a.Wander = u.Home.Add(mapa.Pol(w.rnd(0, 6.283), w.rnd(0.5, 4)))
		a.Path = nil
	}
	if u.Pos.Dist(a.Wander) > 0.6 && a.Wander != (V{}) {
		if !w.walk(u, dirTo(u.Pos, a.Wander, u.Dir), u.Spd*0.35) {
			a.Wander = u.Pos
		}
	}
}

func (w *World) tooMany(u, t *Unit) bool {
	lim := 3 + w.Diff.ID/2
	n := 0
	w.near(t.Pos, 5, func(x *Unit) bool {
		if x != u && x.Kind == KMob && x.Act != nil && x.Act.Tgt == t && !x.IsBoss() {
			n++
		}
		return true
	})
	return n >= lim
}

// useful comprueba si un ataque puede usarse ahora.
func (w *World) usable(u, t *Unit, a *content.Action, d float64, los bool) bool {
	if u.AI.CD[a] > w.T {
		return false
	}
	switch a.Use {
	case "ally_hurt":
		hurt := false
		w.near(u.Pos, 13, func(x *Unit) bool {
			if x.Team == u.Team && x.Alive() && x.Pct() < 0.65 {
				hurt = true
			}
			return !hurt
		})
		return hurt
	case "self_hurt":
		return u.Pct() < 0.6
	case "allies":
		n := 0
		w.near(u.Pos, 12, func(x *Unit) bool {
			if x != u && x.Team == u.Team && x.Alive() {
				n++
			}
			return true
		})
		return n > 0
	}
	rng := a.Rng
	if rng == 0 {
		rng = 2
	}
	if d > rng || d < a.Min {
		return false
	}
	return los || rng < 3
}

// attack elige y lanza un ataque. Devuelve si lo hizo.
func (w *World) attack(u, t *Unit, list []*content.Action, gcd float64) bool {
	if u.Silenced() && len(list) > 1 {
		list = list[:1]
	}
	d := t.Pos.Dist(u.Pos) - t.R - u.R*0.6
	los := w.M.Ve(u.Pos, t.Pos)
	tot := 0.0
	type op struct {
		a *content.Action
		w float64
	}
	var ops [16]op
	n := 0
	for _, a := range list {
		if n < len(ops) && w.usable(u, t, a, d, los) {
			g := float64(a.W)
			if g == 0 {
				g = 10
			}
			g *= 1 + math.Min(20, a.CD)/8
			ops[n] = op{a, g}
			n++
			tot += g
		}
	}
	if n == 0 {
		return false
	}
	r := w.Rng.Float64() * tot
	a := ops[0].a
	for i := 0; i < n; i++ {
		if r -= ops[i].w; r <= 0 {
			a = ops[i].a
			break
		}
	}
	w.cast(u, t, a, gcd)
	return true
}

// cast lanza el ataque de una criatura.
func (w *World) cast(u, t *Unit, a *content.Action, gcd float64) *Exec {
	spd := math.Sqrt(w.Diff.Spd) * math.Max(0.5, 1+u.Cur[content.AS]/100)
	if u.Kind == KPet {
		spd = math.Max(0.5, 1+u.Owner.Cur[content.AS]/200)
	}
	aim := t.Pos
	dir := dirTo(u.Pos, t.Pos, u.Dir)
	if a.Aim == content.AimSelf {
		aim = u.Pos
	}
	e := &Exec{U: u, A: a, Dir: dir, Aim: aim, Tgt: t, Cast: math.Max(0.2, a.Cast/spd), Spd: spd, Skill: true}
	if a.Cast == 0 {
		e.Cast = 0.05
	}
	w.start(e)
	cd := a.CD
	if u.Kind != KPet {
		cd /= math.Sqrt(w.Diff.Spd)
	}
	u.AI.CD[a] = w.T + cd*w.rnd(0.9, 1.15)
	u.AI.GCD = u.LockUntil + gcd*w.rnd(0.7, 1.3)
	return e
}

func (w *World) fight(u *Unit) {
	a, t := u.AI, u.AI.Tgt
	if t == nil || !t.Alive() {
		return
	}
	m := u.Mob
	d := t.Pos.Dist(u.Pos) - t.R - u.R*0.6
	gcd := 0.8
	switch m.AI {
	case "swarm":
		gcd = 0.9
	case "caster", "ranged", "support":
		gcd = 0.7
	case "turret":
		gcd = 0.3
	case "guard":
		gcd = 1.0
	case "bomber":
		gcd = 0.2
	}
	gcd /= w.Diff.Spd
	u.Dir = turn(u.Dir, dirTo(u.Pos, t.Pos, u.Dir), 9*DT)
	if w.T >= a.GCD && len(m.Attacks) > 0 {
		melee := d < 3
		if !(melee && t.Kind == KPlayer && !u.Champion && len(u.Elites) == 0 && w.tooMany(u, t)) {
			if w.attack(u, t, m.Attacks, gcd) {
				return
			}
		}
	}
	if m.MS == 0 || u.Rooted() {
		return
	}
	near := 1.2
	if len(m.Attacks) > 0 {
		near = math.Max(0.6, m.Attacks[0].Rng*0.8)
	}
	switch m.AI {
	case "caster", "ranged", "support":
		pref := m.Pref
		if pref == 0 {
			pref = 8
		}
		w.kite(u, t, d, pref)
	case "flyer":
		pref := m.Pref
		if pref == 0 {
			pref = 4.5
		}
		w.kite(u, t, d, pref)
	case "charger":
		ready := false
		for _, x := range m.Attacks {
			if x.Min > 0 && a.CD[x] <= w.T+1 {
				ready = true
			}
		}
		if ready {
			w.kite(u, t, d, 5.5)
		} else {
			w.approach(u, t, d, near)
		}
	case "bomber":
		w.approach(u, t, d, 0.2)
	default:
		if w.T < a.GCD-0.15 && d < near+1.2 {
			w.strafe(u, t, d, near+0.9)
			return
		}
		w.approach(u, t, d, near)
	}
}

func turn(a, b, m float64) float64 {
	d := angDiff(b, a)
	return a + math.Max(-m, math.Min(m, d))
}

func (w *World) approach(u, t *Unit, d, near float64) {
	if d > near {
		w.moveTo(u, t.Pos, u.Spd, near)
	}
}

func (w *World) strafe(u, t *Unit, d, want float64) {
	a := u.AI
	if w.T > a.SideAt {
		a.SideAt = w.T + w.rnd(0.8, 2.2)
		a.Side = 1
		if w.chance(0.5) {
			a.Side = -1
		}
	}
	dir := dirTo(u.Pos, t.Pos, u.Dir)
	k := math.Max(-1, math.Min(1, d-want))
	v := mapa.Pol(dir, k).Add(mapa.Pol(dir+math.Pi/2*a.Side, 0.7))
	w.walkFacing(u, v.Ang(), u.Spd*0.45, dir)
}

func (w *World) kite(u, t *Unit, d, pref float64) {
	los := w.M.Ve(u.Pos, t.Pos)
	switch {
	case !los || d > pref+2.5:
		w.moveTo(u, t.Pos, u.Spd, pref)
	case d < pref-2.5:
		dir := dirTo(t.Pos, u.Pos, u.Dir)
		if !w.walkFacing(u, dir, u.Spd*0.75, dir+math.Pi) {
			w.strafe(u, t, d, pref)
		}
	default:
		w.strafe(u, t, d, pref)
	}
}

// moveTo camina hacia un punto esquivando obstáculos.
func (w *World) moveTo(u *Unit, to V, spd, stop float64) {
	a := u.AI
	if u.Pos.Dist(to) <= stop {
		return
	}
	if u.Fly || w.M.PasoLibre(u.Pos, to, u.R*0.8, u.Fly) {
		a.Path = nil
		w.walk(u, dirTo(u.Pos, to, u.Dir), spd)
		return
	}
	if a.Path == nil || w.T > a.PathAt+0.9 && a.PathTo.Dist(to) > 1.5 || w.T > a.PathAt+3 {
		if w.pathBudget <= 0 {
			w.walk(u, dirTo(u.Pos, to, u.Dir), spd*0.6)
			return
		}
		w.pathBudget--
		a.Path = w.M.Ruta(u.Pos, to, math.Min(0.9, u.R*0.8), u.Fly, 2600)
		a.PathAt, a.PathTo = w.T, to
		if len(a.Path) == 0 {
			a.Path = []V{to}
		}
	}
	for len(a.Path) > 1 && (u.Pos.Dist(a.Path[0]) < 0.7 || w.M.PasoLibre(u.Pos, a.Path[1], u.R*0.8, u.Fly)) {
		a.Path = a.Path[1:]
	}
	if len(a.Path) == 1 && u.Pos.Dist(a.Path[0]) < 0.6 {
		a.Path = nil
		return
	}
	if !w.walk(u, dirTo(u.Pos, a.Path[0], u.Dir), spd) && w.T > a.PathAt+0.6 {
		a.Path = nil
	}
}

func (w *World) walk(u *Unit, dir, spd float64) bool {
	return w.walkFacing(u, dir, spd, dir)
}

// walkFacing avanza en una dirección con separación entre criaturas.
func (w *World) walkFacing(u *Unit, dir, spd, face float64) bool {
	if u.Rooted() || spd <= 0 {
		return false
	}
	v := mapa.Pol(dir, spd)
	if !u.IsBoss() {
		var s V
		n := 0
		w.near(u.Pos, u.R+0.3, func(x *Unit) bool {
			if x == u || x.Dead || (x.Kind == KPlayer) != (u.Kind == KPlayer) && x.Kind != KPlayer {
				return true
			}
			d := u.Pos.Sub(x.Pos)
			l := d.Len()
			min := u.R + x.R + 0.05
			if l < min {
				if l < 0.05 {
					d = mapa.Pol(float64(u.ID), 1)
					l = 1
				}
				k := (min - l) / min
				if x.IsBoss() {
					k *= 2
				}
				s = s.Add(d.Mul(k / l))
				n++
			}
			return n < 5
		})
		v = v.Add(s.Mul(4.5))
		if l := v.Len(); l > spd*1.4 {
			v = v.Mul(spd * 1.4 / l)
		}
	}
	p := w.M.Mueve(u.Pos, v.Mul(DT), u.R*0.85, u.Fly)
	if c := w.confina(u, p); c != p {
		p = w.M.Mueve(u.Pos, c.Sub(u.Pos).Lim(spd*DT), u.R*0.85, u.Fly)
	}
	moved := p.Dist(u.Pos)
	u.Pos = p
	u.Dir = turn(u.Dir, face, 10*DT)
	u.Moving = moved > spd*DT*0.2
	if u.Moving {
		u.LastMove = w.T
	}
	return u.Moving
}

func (w *World) inert(u *Unit) {
	m := u.Mob
	if m.HatchT <= 0 || m.HatchU == "" {
		return
	}
	a := u.AI
	if a.Hatch < 0 {
		if len(w.PlayersNear(u.Pos, 16)) == 0 {
			return
		}
		a.Hatch = w.T + m.HatchT
		w.ev("ht", u.Pos, u.ID, m.HatchT)
	}
	if w.T >= a.Hatch {
		d := w.C.Mobs[m.HatchU]
		if u.IsHatch() != "" {
			d = w.C.Mobs[u.IsHatch()]
		}
		for i := 0; i < m.HatchN; i++ {
			x := w.SpawnMob(d, u.Lvl, u.Pos.Add(mapa.Pol(float64(i)*2.4, 0.8)), SpawnOpt{NoLoot: true, Aggro: true, Tag: u.Tag, Room: u.Room})
			x.XPMul *= 0.25
		}
		w.Remove(u, "eclosion")
		if w.Mode != nil {
			w.Mode.Killed(w, u, nil)
		}
	}
}

// IsHatch permite que un huevo especial eclosione en otra criatura.
func (u *Unit) IsHatch() string { return u.HatchU }

func (w *World) fleeTick(u *Unit) {
	a := u.AI
	t := w.nearest(u, u.Pos, 16, nil)
	if a.State == aiIdle {
		if t == nil || t.Pos.Dist(u.Pos) > 9 && w.T-u.LastHurt > 2 {
			w.idle(u)
			return
		}
		a.State = aiFlee
		u.Expire = w.T + math.Max(12, u.Mob.Life)
		w.ev("S", u.Pos, u.ID, "¡Mío, mío, todo mío!")
	}
	if u.Act != nil && w.T < u.LockUntil {
		return
	}
	if t != nil && t.Pos.Dist(u.Pos) < 3.8 && w.T >= a.GCD && len(u.Mob.Attacks) > 0 && w.attack(u, t, u.Mob.Attacks, 3) {
		return
	}
	if a.Path == nil || w.T > a.PathAt+2.5 || len(a.Path) == 0 {
		best, bs := u.Pos, -1e9
		for i := 0; i < 8; i++ {
			q := w.M.Cercano(u.Pos.Add(mapa.Pol(w.rnd(0, 6.283), w.rnd(7, 14))), u.R, false)
			s := 0.0
			for _, p := range w.PlayersNear(u.Pos, 24) {
				s += math.Min(14, q.Dist(p.Pos))
			}
			if s > bs && q.Dist(u.Pos) > 4 {
				best, bs = q, s
			}
		}
		a.Path = w.M.Ruta(u.Pos, best, u.R, false, 1500)
		a.PathAt = w.T
		if len(a.Path) == 0 {
			a.Path = []V{best}
		}
	}
	if u.Pos.Dist(a.Path[0]) < 0.7 {
		a.Path = a.Path[1:]
		if len(a.Path) == 0 {
			return
		}
	}
	w.walk(u, dirTo(u.Pos, a.Path[0], u.Dir), u.Spd)
}

// petTick mueve y hace luchar a las invocaciones.
func (w *World) petTick(u *Unit) {
	o := u.Owner
	if o == nil || o.Dead || (o.P != nil && o.P.Gone) {
		w.petGone(u)
		return
	}
	d := u.Pet
	if d.AuraHeal > 0 && (w.Tick+int(u.ID))%20 == 0 {
		w.near(u.Pos, d.AuraR, func(x *Unit) bool {
			if x.Team == u.Team && x.Alive() && x.HP < x.MaxHP {
				w.heal(u, x, x.MaxHP*d.AuraHeal/100, false)
			}
			return true
		})
	}
	if u.Stunned() || (u.Act != nil && w.T < u.LockUntil) || d.AI == "decoy" {
		return
	}
	a := u.AI
	if w.T >= a.Next {
		a.Next = w.T + 0.3
		r := 12.0
		if d.AI == "turret" {
			r = 10.5
		}
		c := o.Pos
		if d.MS == 0 {
			c = u.Pos
		}
		if a.Tgt == nil || !a.Tgt.Alive() || a.Tgt.Untarget || a.Tgt.Pos.Dist(c) > r+4 {
			a.Tgt = w.nearest(u, c, r, nil)
			if a.Tgt == nil {
				a.Tgt = w.nearest(u, u.Pos, 7, nil)
			}
		}
		if d.Taunt && a.Tgt != nil && a.Tgt.AI != nil && a.Tgt.Pos.Dist(u.Pos) < 5 {
			a.Tgt.Threat[u] += u.AtkV * 4
		}
	}
	t := a.Tgt
	if d.MS > 0 && u.Pos.Dist(o.Pos) > 18 {
		u.Pos = w.M.Cercano(o.Pos.Add(mapa.Pol(w.rnd(0, 6.28), 1.5)), u.R, false)
		w.ev("m", u.Pos, u.ID, "blink", u.Pos, u.Pos, 0.0)
		a.Tgt, a.Path = nil, nil
		return
	}
	if t == nil || (w.T-o.LastHit > 6 && w.T-o.LastHurt > 6 && t.Pos.Dist(o.Pos) > 8) {
		if d.MS > 0 && u.Pos.Dist(o.Pos) > 2.8 {
			w.moveTo(u, o.Pos, u.Spd*1.15, 2.4)
		}
		return
	}
	dist := t.Pos.Dist(u.Pos) - t.R - u.R*0.6
	u.Dir = turn(u.Dir, dirTo(u.Pos, t.Pos, u.Dir), 10*DT)
	if w.T >= a.GCD && len(d.Attacks) > 0 && w.attack(u, t, d.Attacks, 0.1) {
		return
	}
	if d.MS == 0 {
		return
	}
	near := 1.0
	if len(d.Attacks) > 0 {
		near = d.Attacks[0].Rng * 0.8
	}
	w.approach(u, t, dist, near)
}

// advance progresa un desplazamiento forzado con el reloj indicado.
func (w *World) advance(u *Unit, now float64) {
	f := u.Forced
	k := 1.0
	if f.Dur > 0 {
		k = math.Min(1, (now-f.T0)/f.Dur)
	}
	prev := u.Pos
	u.Pos = f.A.Lerp(f.B, k)
	if u.Kind == KPlayer {
		u.Walked += u.Pos.Dist(prev)
		u.LastMove = w.T
	}
	if f.Kind == "dash" && f.S != nil {
		s := f.S
		if s.C > 0 || len(s.St) > 0 || s.Kb > 0 {
			h := *s
			h.K, h.Sh, h.R = content.KHit, content.ShCircle, math.Max(s.W/2, u.R)
			steps := int(math.Ceil(u.Pos.Dist(prev) / 0.8))
			for i := 1; i <= max(1, steps); i++ {
				p := prev.Lerp(u.Pos, float64(i)/float64(max(1, steps)))
				for _, t := range w.foes(u, &h, Pose{p, f.B.Sub(f.A).Ang()}, false) {
					if !f.Hit[t] {
						f.Hit[t] = true
						w.strike(f.E, &h, t, Pose{p, f.B.Sub(f.A).Ang()}, 1)
					}
				}
			}
		}
		for _, z := range s.OnPath {
			if z.K == content.KZone && u.Pos.Dist(f.LastZone) >= math.Max(1.2, z.R*0.9) {
				f.LastZone = u.Pos
				w.addZone(f.E, z, Pose{u.Pos, u.Dir})
			}
		}
	}
	if k >= 1 {
		u.Forced = nil
		if f.Kind == "dash" && f.S != nil {
			var rest []*content.Step
			for _, z := range f.S.OnPath {
				if z.K != content.KZone {
					rest = append(rest, z)
				}
			}
			if len(rest) > 0 {
				w.runAt(u, rest, *f.E, u.Pos)
			}
		}
		if f.Kind == "leap" && f.S != nil && f.S.Hide {
			u.Untarget = false
		}
	} else if f.Kind == "leap" && f.S != nil && f.S.Hide {
		u.Untarget = true
	}
}
