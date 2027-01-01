package sim

import (
	"math"
	"strings"

	"forja/internal/content"
	"forja/internal/mapa"
)

// Hit describe un golpe.
type Hit struct {
	C, Flat      float64
	El           content.Elem
	S            *content.Step
	E            *Exec
	From         V
	Basic, Skill bool
	Proc, Dot    bool
	Fix          bool    // golpe de mecánica: no se evade, bloquea ni es crítico
	Trv          float64 // metros recorridos por el proyectil
	Tag          string  // origen del daño si no hay acción (estado, reflejo…)
}

// Marcas de los números de daño.
const (
	FCrit = 1 << iota
	FWeak
	FResist
	FBlock
	FAbsorb
	FMiss
	FImmune
	FDot
	FFront
	FMech
)

func rootOwner(u *Unit) *Unit {
	for u != nil && u.Owner != nil {
		u = u.Owner
	}
	return u
}

func (w *World) evDmg(u, t *Unit, dmg float64, fl int, el content.Elem) {
	o := rootOwner(u)
	id := 0
	if u != nil {
		id = int(u.ID)
	}
	e := Ev{K: "d", A: []any{t.ID, int(math.Round(dmg)), fl, int(el), id}, At: t.Pos, Near: vista}
	e.To = o
	e.To2 = rootOwner(t)
	if e.To == nil || e.To.Kind != KPlayer {
		e.To = e.To2
	}
	if e.To2 == nil || e.To2.Kind != KPlayer {
		e.To2 = e.To
	}
	if e.To == nil || e.To.Kind != KPlayer {
		return
	}
	w.Out = append(w.Out, e)
}

// hurt aplica un golpe de u sobre t. Devuelve el daño y si llegó a impactar.
func (w *World) hurt(u, t *Unit, h Hit) (float64, bool) {
	if !t.Alive() || u == nil {
		return 0, false
	}
	if t.P != nil && t.P.Dodging(w) && !h.Dot && !h.Fix {
		w.dodged(t, u, h)
		return 0, false
	}
	if t.Invul() || h.E != nil && h.E.A == trampaAct && t.P != nil && t.Cur[content.NoTrap] > 0 {
		if !h.Dot {
			w.evDmg(u, t, 0, FImmune, h.El)
		}
		return 0, false
	}
	x := &u.Cur
	var tmp content.Stats
	first := false
	if !h.Dot && len(u.Trigs) > 0 {
		for _, tr := range u.Trigs {
			if len(tr.T.Mods) == 0 {
				continue
			}
			m := 0.0
			switch tr.T.Ev {
			case "golpe":
				if tr.T.Cond == "distancia" {
					m = math.Min(1, h.Trv/10)
				} else if w.cond(u, tr.T.Cond, t) {
					m = 1
				}
			case "primer_golpe":
				if !t.firstHit[u] {
					m, first = 1, true
				}
			}
			if m > 0 {
				if x == &u.Cur {
					tmp = u.Cur
					x = &tmp
				}
				tmp.Add(tr.T.Mods, m*tr.Mag)
			}
		}
	}
	if first || t.firstHit != nil && !t.firstHit[u] {
		t.firstHit[u] = true
	}
	fl := 0
	if h.Dot {
		fl |= FDot
	}
	if h.Fix {
		fl |= FMech
	}
	// Precisión y evasión
	if !h.Dot && !h.Fix {
		miss := math.Max(0, -x[content.Hit])/100 + math.Min(45, math.Max(0, t.Cur[content.Eva]))/100
		if miss > 0 && w.Rng.Float64() < miss {
			w.evDmg(u, t, 0, FMiss, h.El)
			w.fireEv(t, "esquiva", "", u)
			return 0, false
		}
		if p := t.Has("parada"); p != nil && p.Step != nil {
			w.dropEff(t, "parada", false)
			w.apply(t, t, w.C.Statuses["invulnerable"], 0.35, 1)
			w.ev("P!", t.Pos, t.ID)
			if t.P != nil {
				t.P.N.Parries++
			}
			d := dirTo(t.Pos, u.Pos, t.Dir)
			t.Dir = d
			w.run(t, p.Step.Do, Exec{A: p.actA(), Proc: true, Dir: d, Aim: u.Pos, Tgt: u, Skill: true})
			return 0, false
		}
	}
	atk := u.AtkV * u.DmgMul
	dmg := h.Flat + atk*h.C
	if h.Flat == 0 || h.C > 0 {
		mul := 1 + (x[content.Dmg]+x[content.Stat(int(content.DFis)+int(h.El))])/100
		if t.IsBoss() {
			mul += x[content.DmgBoss] / 100
		} else if len(t.Elites) > 0 || t.Champion {
			mul += x[content.DmgElite] / 100
		}
		if u.Kind == KPet && u.Owner != nil {
			mul += u.Owner.Cur[content.Summ] / 100
		}
		if h.Dot {
			mul += x[content.Dot] / 100
		}
		dmg *= math.Max(0.1, mul)
	}
	if s := h.S; s != nil && !h.Dot {
		if s.Vs != nil && t.Mob != nil {
			if m, ok := s.Vs[t.Mob.Fam]; ok {
				dmg *= m
			}
		}
		if s.ExecPct > 0 && t.Pct()*100 <= s.ExecPct {
			dmg *= s.ExecMul
		}
		if s.Back > 0 {
			behind := s.AlwaysBack || math.Abs(angDiff(dirTo(t.Pos, u.Pos, 0), t.Dir)) > 100*rad || t.Stunned()
			if behind {
				dmg *= s.Back
			}
		}
	}
	crit := false
	if !h.Dot && !h.Fix {
		if c := x[content.Crit] / 100; c > 0 && w.Rng.Float64() < c {
			crit = true
			fl |= FCrit
			dmg *= 1.5 + x[content.CritD]/100
		}
	}
	// Debilidades y resistencias
	if t.Mob != nil {
		if t.Mob.Weak[h.El] {
			dmg *= 1.3
			fl |= FWeak
		} else if r := t.Mob.Resist[h.El]; r > 0 {
			dmg *= 1 - math.Min(60, r*0.6)/100 // se nota, pero ningún elemento queda inservible
			if r >= 30 {
				fl |= FResist
			}
		}
	}
	if t.HasWeakEl && t.WeakEl == h.El {
		dmg *= 2
		fl |= FWeak
	}
	if r := t.Cur[content.Stat(int(content.RFis)+int(h.El))] + t.Cur[content.RAll]; r != 0 {
		dmg *= 1 - math.Min(75, r)/100
	}
	if !h.Dot {
		dmg *= Mitiga(t.DefV, x[content.Pen], u.Lvl)
		dmg *= w.rnd(0.95, 1.05)
	}
	dmg *= math.Max(0.15, 1-t.Cur[content.Red]/100)
	if t.Mob != nil && t.Mob.Front > 0 && !h.Dot && !t.Stunned() && math.Abs(angDiff(dirTo(t.Pos, h.From, 0), t.Dir)) < 65*rad && h.From.Dist(t.Pos) > 0.3 {
		dmg *= 1 - t.Mob.Front/100
		fl |= FFront
	}
	if a, b := rootOwner(u), rootOwner(t); a.Kind == KPlayer && b.Kind == KPlayer {
		dmg *= w.C.Pvp.Norm.Dmg
		if k, ok := w.C.Pvp.Clase[a.P.S.Class.ID]; ok {
			dmg *= k[0]
		}
		if k, ok := w.C.Pvp.Clase[b.P.S.Class.ID]; ok {
			dmg *= k[1]
		}
	}
	if !h.Dot && !h.Fix && t.Cur[content.Blk] > 0 && w.Rng.Float64() < math.Min(60, t.Cur[content.Blk])/100 && !t.Stunned() {
		dmg *= 1 - math.Min(85, 40+t.Cur[content.BlkP])/100
		fl |= FBlock
		if t.P != nil {
			t.P.N.Blocks++
			w.gain(t, t.P.S.Class.Res.Block)
		}
		w.fireEv(t, "bloqueo", "", u)
	}
	if t.B != nil {
		dmg *= t.B.dmgIn(w, t, h)
	}
	if w.Affix["ax_cadena"] && len(t.Elites) > 0 && !h.Proc && t.Team == TeamMob {
		w.compartir(u, t, dmg*0.4, h)
		dmg *= 0.6
	}
	if dmg > t.MaxHP*0.25 && !h.Dot {
		w.fireEv(t, "golpe_grande", "", u)
		if t.half {
			dmg /= 2
			t.half = false
		}
	}
	dmg = math.Max(1, dmg)
	raw := dmg
	// Escudos
	if len(t.Shields) > 0 {
		for i := 0; i < len(t.Shields) && dmg > 0; i++ {
			s := t.Shields[i]
			a := math.Min(s.HP, dmg)
			s.HP -= a
			dmg -= a
			fl |= FAbsorb
			if s.HP <= 0.01 {
				t.Shields = append(t.Shields[:i], t.Shields[i+1:]...)
				i--
				w.shieldEnd(t, s)
			}
		}
	}
	real := math.Min(dmg, t.HP)
	was := t.Pct()
	t.HP -= dmg
	t.LastHurt = w.T
	u.LastHit = w.T
	o := rootOwner(u)
	if o.Kind == KPlayer && t.Kind != KPlayer {
		t.LastDmgBy = o
		t.Credit[o] += real
	} else {
		t.LastDmgBy = u
	}
	t.Threat[u] += raw * (1 - math.Min(90, u.Cur[content.Aggro])/100)
	w.evDmg(u, t, raw, fl, h.El)
	if o.P != nil {
		o.P.N.Dmg += real
		o.P.N.suma(u, &h, real)
		if raw > o.P.N.MaxHit {
			o.P.N.MaxHit = raw
		}
		if crit {
			o.P.N.Crits++
		}
	}
	if t.P != nil {
		t.P.N.Taken += real
		if t.P.N.De != nil {
			t.P.N.De[origen(u, &h)] += real
		}
		w.gain(t, t.P.S.Class.Res.Hurt)
		if !h.Dot && !(h.E != nil && h.E.A == trampaAct) { // el veneno y las trampas duelen, pero no cortan la tarea
			w.interrupt(t)
		}
	}
	if t.AI != nil {
		w.wake(t, u)
	}
	if c := t.Has("marca_muerte"); c != nil && !h.Dot {
		c.Acc += raw
	}
	if t.HP <= 0 {
		w.lethal(t, u)
	}
	if t.B != nil && t.Alive() {
		w.bossHurt(t, raw)
	}
	// Efectos del atacante
	if !h.Dot && u.Alive() {
		if ls := x[content.LS]; ls > 0 && raw > 0 {
			k := 1.0
			if h.E != nil && h.E.hits >= 3 {
				k = 0.25
			}
			w.leech(u, raw*math.Min(ls, 60)/100*k)
		}
		if th := t.Cur[content.Thorns]; th > 0 && u != t && !h.Proc && w.T-t.thornAt[u.ID] > 0.4 && u.Alive() {
			t.thornAt[u.ID] = w.T
			w.hurt(t, u, Hit{Flat: math.Min(raw*th/100, u.MaxHP*0.06), El: content.Fis, Proc: true, Dot: true, From: t.Pos, Tag: "espinas"})
		}
		if !h.Proc {
			if h.Basic {
				for _, f := range u.Effs {
					for i := range f.OnHit {
						w.applySt(u, t, &f.OnHit[i], h.E)
					}
				}
			}
			w.fireEv(u, "golpe", "", t)
			w.fireEv(u, "golpe_n", "", t)
			if crit {
				w.fireEv(u, "critico", "", t)
				w.fireEv(u, "critico_n", "", t)
			}
		}
	}
	if t.Alive() {
		w.fireEv(t, "herido", "", u)
		lim := 0.4
		if was > lim && t.Pct() <= lim {
			w.fireEv(t, "vida_baja", "", u)
		}
		if t.Kind == KPlayer && was > 0.3 && t.Pct() <= 0.3 {
			for _, p := range w.Players {
				if p != t && p.Team == t.Team && p.Alive() && p.Pos.Dist(t.Pos) < 16 {
					w.fireEv(p, "aliado_bajo", "", t)
				}
			}
		}
	}
	return raw, true
}

// compartir reparte daño entre los élites próximos (afijo Vínculo Forjado).
func (w *World) compartir(u, t *Unit, dmg float64, h Hit) {
	var l []*Unit
	w.near(t.Pos, 14, func(x *Unit) bool {
		if x != t && x.Team == t.Team && len(x.Elites) > 0 && x.Alive() {
			l = append(l, x)
		}
		return true
	})
	if len(l) == 0 {
		t.HP = math.Max(1, t.HP-dmg)
		return
	}
	for _, x := range l {
		x.HP = math.Max(1, x.HP-dmg/float64(len(l)))
	}
}

func (e *Eff) actA() *content.Action {
	return &content.Action{ID: "contra"}
}

// dodged registra un ataque esquivado con la voltereta.
func (w *World) dodged(t, u *Unit, h Hit) {
	p := t.P
	if p.dodgeHit {
		return
	}
	p.dodgeHit = true
	p.N.Dodges++
	w.gain(t, 10)
	w.evTo(t, "PD")
	w.evDmg(u, t, 0, FMiss, h.El)
	w.note(Note{K: "esquiva", P: t})
	w.fireEv(t, "esquiva", "", u)
}

func (w *World) shieldEnd(t *Unit, s *Shield) {
	if s.Burst != nil && t.Alive() {
		w.run(t, []*content.Step{s.Burst}, Exec{A: s.Act, Proc: true, Dir: t.Dir, Aim: t.Pos})
	}
}

// loseHP resta vida sin poder matar.
func (w *World) loseHP(u *Unit, v float64) { u.HP = math.Max(1, u.HP-v) }

// heal cura a una unidad.
func (w *World) heal(u, t *Unit, amt float64, trig bool) {
	if !t.Alive() || amt <= 0 {
		return
	}
	src := rootOwner(u)
	amt *= 1 + (src.Cur[content.HealP])/100
	got := w.healRaw(u, t, amt)
	if got >= 1 {
		w.evHeal(u, t, got)
	}
	if src.P != nil && t != u {
		src.P.N.Healed += got
	}
	if trig && got > 0 {
		w.fireEv(src, "curar", "", t)
	}
}

func (w *World) evHeal(u, t *Unit, v float64) {
	e := Ev{K: "h", A: []any{t.ID, int(math.Round(v))}, At: t.Pos, Near: vista, To: rootOwner(u), To2: rootOwner(t)}
	if e.To == nil || e.To.Kind != KPlayer {
		e.To = e.To2
	}
	if e.To2 == nil || e.To2.Kind != KPlayer {
		e.To2 = e.To
	}
	if e.To != nil && e.To.Kind == KPlayer {
		w.Out = append(w.Out, e)
	}
}

// leechCap es la vida máxima (fracción por segundo) que puede devolver el robo de vida.
const leechCap = 0.05

func (w *World) leech(u *Unit, amt float64) {
	if u.Kind == KPlayer {
		b := math.Min(leechCap, u.lsB+(w.T-u.lsT)*leechCap)
		u.lsT = w.T
		amt = math.Min(amt, b*u.MaxHP)
		u.lsB = b - amt/u.MaxHP
	}
	w.healRaw(u, u, amt)
}

func (w *World) healRaw(u, t *Unit, amt float64) float64 {
	if !t.Alive() {
		return 0
	}
	amt *= math.Max(0, 1+t.Cur[content.HealIn]/100)
	if w.PvP && t.Kind == KPlayer {
		amt *= w.C.Pvp.Norm.Heal
	}
	got := math.Min(amt, t.MaxHP-t.HP)
	t.HP += got
	return got
}

// shield concede un escudo.
func (w *World) shield(u, t *Unit, amt, dur float64, s *content.Step, a *content.Action) {
	if amt <= 0 || !t.Alive() {
		return
	}
	amt *= 1 + rootOwner(u).Cur[content.ShP]/100
	if w.PvP {
		amt *= w.C.Pvp.Norm.Heal
	}
	tot := t.ShieldHP()
	amt = math.Min(amt, math.Max(0, t.MaxHP*0.8-tot))
	if amt < 1 {
		return
	}
	x := &Shield{HP: amt, Max: amt, Until: w.T + dur, Src: u, Act: a}
	if s != nil {
		x.Burst = s.Burst
	}
	t.Shields = append(t.Shields, x)
	w.ev("+", t.Pos, t.ID, "escudado", 1, dur, "", u.ID)
}

// gain suma o resta recurso de combate.
func (w *World) gain(u *Unit, v float64) {
	if u.P == nil || v == 0 {
		return
	}
	if v > 0 {
		v *= 1 + u.Cur[content.Res]/100
	}
	u.P.Res = math.Max(0, math.Min(u.P.ResMax(u), u.P.Res+v))
}

// cdr reduce reutilizaciones.
func (w *World) cdr(u *Unit, s *content.Step, e *Exec) {
	if u.P == nil {
		return
	}
	for i := 1; i <= 5; i++ {
		if (s.NoUlt && i == 5) || (s.Other && e != nil && i == e.Slot) {
			continue
		}
		if t := u.P.vuelve(i); *t > w.T {
			*t = math.Max(w.T, *t-s.V)
		}
	}
	u.P.cdDirty = true
}

// cleanse retira los estados negativos.
func (w *World) cleanse(t *Unit) {
	for i := 0; i < len(t.Effs); i++ {
		e := t.Effs[i]
		if e.St != nil && e.St.Bad && !strings.HasPrefix(e.ID, "polo_") && e.ID != "prision" && e.ID != "quebrado" {
			w.dropEff(t, e.ID, false)
			i = -1
		}
	}
}

// brk suma Quiebre.
func (w *World) brk(u, t *Unit, v float64) {
	if t.BrkMax <= 0 || !t.Alive() || t.Has("quebrado") != nil || t.Invul() {
		return
	}
	v *= 1 + rootOwner(u).Cur[content.Brk]/100
	t.Brk += v
	t.BrkAt = w.T
	if t.B != nil && t.B.Int != nil {
		w.interruptBrk(t, v)
	}
	if t.Brk < t.BrkMax {
		return
	}
	w.breakGuard(u, t)
}

func (w *World) breakGuard(u, t *Unit) {
	t.Brk = 0
	t.BrkN++
	dur := 1.4
	id := "aturdido"
	if t.IsBoss() {
		dur, id = 6, "quebrado"
		t.BrkMax *= 1.18
	} else if t.Champion || len(t.Elites) > 0 {
		dur, id = 3.5, "quebrado"
	}
	w.setEff(u, t, w.C.Statuses[id], dur, 1)
	w.cancelAct(t, false)
	w.ev("Q", t.Pos, t.ID, dur)
	o := rootOwner(u)
	if o.P != nil {
		o.P.N.Breaks++
		w.note(Note{K: "quiebre", P: o, U: t})
	}
	w.fireEv(o, "quiebre", "", t)
}

// apply aplica un estado respetando inmunidades y resistencias.
func (w *World) apply(u, t *Unit, st *content.Status, dur float64, n int) {
	if st == nil || !t.Alive() {
		return
	}
	if dur <= 0 {
		dur = st.Dur
	}
	if n <= 0 {
		n = 1
	}
	if st.Bad {
		if t.Invul() || (t.P != nil && t.P.Dodging(w)) || (t.Mob != nil && t.Mob.Boss == nil && t.Mob.MS == 0 && st.CC) {
			return
		}
		if u != t {
			dur *= 1 + rootOwner(u).Cur[content.Dur]/100
		}
		cc := st.CC || st.Taunt
		if cc && st.ID != "prision" {
			switch {
			case t.IsBoss():
				if st.Stun || st.CC {
					w.brk(u, t, dur*9)
				}
				return
			case t.Unstop() && st.CC:
				return
			}
			if t.Champion || len(t.Elites) > 0 {
				dur *= 0.5
			}
			if t.Kind == KPlayer {
				if w.PvP {
					dur *= w.C.Pvp.Norm.CC
				}
			}
			if st.CC {
				if w.T-t.ccAt < 8 {
					t.ccN++
				} else {
					t.ccN = 0
				}
				t.ccAt = w.T
				dur *= math.Pow(0.72, float64(min(5, t.ccN)))
				if dur < 0.15 {
					return
				}
			}
		}
	}
	w.setEff(u, t, st, dur, n)
}

func (w *World) setEff(u, t *Unit, st *content.Status, dur float64, n int) {
	e := t.Has(st.ID)
	mx := max(1, st.Max)
	if e == nil {
		e = &Eff{ID: st.ID, St: st, Max: mx, Mods: st.Mods, Next: w.T + 0.5}
		t.Effs = append(t.Effs, e)
	}
	was := e.N
	e.N = min(mx, e.N+n)
	e.Dur = dur
	e.Until = math.Max(e.Until, w.T+dur)
	e.Src = u
	if u != nil {
		if a := u.AtkV * u.DmgMul; a > e.Atk || rootOwner(e.Src) == rootOwner(u) {
			e.Atk = a
		}
	}
	t.dirty = true
	if st.Stun || st.Fear {
		w.cancelAct(t, false)
		if t.Forced != nil && t.Forced.Kind == "dash" && t.Kind != KPlayer {
			t.Forced = nil
		}
		if t.P != nil {
			w.interrupt(t)
		}
	}
	sid := 0
	if u != nil {
		sid = int(u.ID)
	}
	w.ev("+", t.Pos, t.ID, st.ID, e.N, e.Until-w.T, "", sid)
	if u != nil && u != t && st.Bad {
		o := rootOwner(u)
		w.fireEv(o, "aplica", st.ID, t)
		if e.N == mx && was < mx && mx > 1 {
			w.fireEv(o, "estado_max", st.ID, t)
		}
		if o.P != nil {
			o.P.N.St[st.Idx%len(o.P.N.St)]++
		}
	}
	if st.ConvTo != nil && e.N >= st.Conv.At {
		w.dropEff(t, st.ID, false)
		w.apply(u, t, st.ConvTo, st.Conv.Dur, 1)
	}
}

// buff aplica una mejora con nombre propio o un estado.
func (w *World) buff(u, t *Unit, s *content.Step, x *Exec) {
	if !t.Alive() {
		return
	}
	if s.BSt != nil && len(s.Mods) == 0 && !s.Unstop && s.Echo == 0 {
		dur := s.Dur
		if dur < 900 && !s.BSt.Bad {
			dur *= 1 + rootOwner(u).Cur[content.Dur]/100
		}
		w.setEff(u, t, s.BSt, dur, max(1, s.N))
		return
	}
	mag := 1.0
	if x != nil && x.Proc && x.Mult > 0 {
		mag = x.Mult
	}
	id := s.ID
	if s.BSt != nil {
		id = s.BSt.ID
	}
	e := t.Has(id)
	mx := max(1, s.Max)
	dur := s.Dur
	if dur < 900 {
		dur *= 1 + rootOwner(u).Cur[content.Dur]/100
	}
	if e == nil {
		e = &Eff{ID: id, Name: s.Name, St: s.BSt, Max: mx}
		t.Effs = append(t.Effs, e)
		if s.Scale > 0 {
			t.Scale *= s.Scale
		}
	}
	e.N = min(mx, e.N+1)
	e.Dur, e.Until, e.Src, e.Step = dur, w.T+dur, u, s
	e.Unstop, e.Once, e.Free, e.Echo, e.Split, e.Form = s.Unstop, s.Once, s.Free, s.Echo, s.Split, s.Form
	e.El, e.HasEl, e.Scale, e.BasicAdd, e.OnHit = s.El, s.HasEl, s.Scale, s.BasicAdd, s.OnHit
	e.Mods = s.Mods
	if mag != 1 {
		e.Mods = make([]content.Mod, len(s.Mods))
		for i, m := range s.Mods {
			e.Mods[i] = content.Mod{S: m.S, V: m.V * mag}
		}
	}
	if s.Unstop {
		for i := 0; i < len(t.Effs); i++ {
			if y := t.Effs[i]; y.St != nil && y.St.Bad && y.St.CC && y.ID != "prision" {
				w.dropEff(t, y.ID, false)
				i = -1
			}
		}
	}
	t.dirty = true
	w.ev("+", t.Pos, t.ID, id, e.N, dur, s.Name, u.ID)
}

// dropEff retira un estado.
func (w *World) dropEff(t *Unit, id string, natural bool) {
	for i, e := range t.Effs {
		if e.ID != id {
			continue
		}
		t.Effs = append(t.Effs[:i], t.Effs[i+1:]...)
		t.dirty = true
		if e.Scale > 0 {
			t.Scale /= e.Scale
		}
		w.ev("-", t.Pos, t.ID, id)
		if e.St != nil && e.St.Stealth {
			w.fireEv(t, "sigilo_fin", "", nil)
		}
		if id == "marca_muerte" && natural && e.Src != nil && e.Step != nil && t.Alive() {
			d := e.Acc * e.Step.Pw / 100
			w.ev("f", t.Pos, int(content.ShCircle), t.Pos, 0, 2.6, 0, 0, 0, 0, 1, false, int(e.Step.El), e.Src.ID, false)
			if d > 1 {
				w.hurt(e.Src, t, Hit{Flat: d, El: e.Step.El, Proc: true, Dot: true, From: t.Pos})
			}
		}
		return
	}
}

// ---- Disparadores ----

func (w *World) cond(u *Unit, c string, v *Unit) bool {
	if c == "" {
		return true
	}
	if strings.HasPrefix(c, "objetivo:") {
		if v == nil {
			return false
		}
		switch c[9:] {
		case "congelado", "maldicion", "veneno":
			return v.Has(c[9:]) != nil
		case "control":
			return v.Controlled()
		case "elite":
			return v.Champion || len(v.Elites) > 0 || v.IsBoss()
		case "jefe":
			return v.IsBoss()
		case "vida<30":
			return v.Pct() < 0.3
		case "vida<40":
			return v.Pct() < 0.4
		}
		return false
	}
	res := func() float64 {
		if u.P == nil {
			return 0
		}
		return u.P.Res / math.Max(1, u.P.ResMax(u)) * 100
	}
	switch c {
	case "vida<50":
		return u.Pct() < 0.5
	case "vida<40":
		return u.Pct() < 0.4
	case "vida>60":
		return u.Pct() > 0.6
	case "quieto":
		return w.T-u.LastMove > 0.7
	case "aliado<8", "aliado<6":
		r := 8.0
		if c == "aliado<6" {
			r = 6
		}
		for _, p := range w.Players {
			if p != u && p.Team == u.Team && p.Alive() && p.Pos.Dist(u.Pos) <= r {
				return true
			}
		}
		return false
	case "recurso>60":
		return res() > 60
	case "recurso>70":
		return res() > 70
	case "recurso>80":
		return res() > 80
	case "invocacion":
		return len(w.petsOf(u)) > 0
	case "forma":
		return u.form() != ""
	case "solo_uno":
		return w.countNear(u, 8, "") == 1
	case "cerca", "cerca:sangrado", "oro":
		return true
	case "ciclo:sol":
		for _, t := range u.Trigs {
			if t.T.Ev == "ciclo" {
				return !t.On
			}
		}
		return false
	case "lejos>8":
		return v != nil && v.Pos.Dist(u.Pos) > 8
	case "distancia":
		return true
	}
	return false
}

func (w *World) countNear(u *Unit, r float64, st string) int {
	n := 0
	w.near(u.Pos, r, func(x *Unit) bool {
		if w.Foe(u, x) && (st == "" || x.Has(st) != nil) {
			n++
		}
		return true
	})
	return n
}

func (w *World) petsOf(u *Unit) []*Unit {
	var out []*Unit
	for _, x := range w.Units {
		if x.Owner == u && !x.Dead {
			out = append(out, x)
		}
	}
	return out
}

// fireEv lanza los disparadores de un suceso.
func (w *World) fireEv(u *Unit, ev, arg string, vic *Unit) {
	if u == nil || len(u.Trigs) == 0 {
		return
	}
	for _, tr := range u.Trigs {
		t := tr.T
		if t.Ev != ev || (t.EvArg != "" && t.EvArg != arg) || len(t.Do) == 0 {
			continue
		}
		if strings.HasSuffix(ev, "_n") {
			if !w.cond(u, t.Cond, vic) {
				continue
			}
			tr.Cnt++
			if tr.Cnt < t.N {
				continue
			}
			tr.Cnt = 0
			w.runTrig(u, tr, vic)
			continue
		}
		w.trig(u, tr, nil, vic)
	}
}

func (w *World) trig(u *Unit, tr *Trig, e *Exec, vic *Unit) bool {
	t := tr.T
	if (t.ICD > 0 && w.T-tr.Last < t.ICD) || !w.chance(tr.P) || !w.cond(u, t.Cond, vic) {
		return false
	}
	w.runTrig(u, tr, vic)
	return true
}

func (w *World) runTrig(u *Unit, tr *Trig, vic *Unit) {
	tr.Last = w.T
	o := Exec{Proc: true, Mult: tr.Mag, Dir: u.Dir, Aim: u.Pos.Add(mapa.Pol(u.Dir, 4)), VicPos: u.Pos}
	if vic != nil {
		o.Vic, o.Tgt, o.VicPos, o.Aim = vic, vic, vic.Pos, vic.Pos
		o.Dir = dirTo(u.Pos, vic.Pos, u.Dir)
	} else if t := w.nearest(u, u.Pos, 12, nil); t != nil {
		o.Tgt, o.Aim, o.Dir = t, t.Pos, dirTo(u.Pos, t.Pos, u.Dir)
	}
	w.run(u, tr.T.Do, o)
}

// passives evalúa las condiciones de los disparadores permanentes.
func (w *World) passives(u *Unit) {
	combat := w.T-u.LastHit < 5 || w.T-u.LastHurt < 5
	for _, tr := range u.Trigs {
		t := tr.T
		switch t.Ev {
		case "pasivo":
			on, ns, mag := w.cond(u, t.Cond, nil), 1, -1.0
			switch t.Cond {
			case "cerca":
				ns = min(t.Stack, w.countNear(u, 6, ""))
				on = ns > 0
			case "cerca:sangrado":
				ns = min(t.Stack, w.countNear(u, 8, "sangrado"))
				on = ns > 0
			case "oro":
				mag = 0
				if u.P != nil {
					mag = math.Min(1, float64(u.P.S.Gold)/200000)
				}
			}
			if on != tr.On || ns != tr.NS || (mag >= 0 && mag != tr.Mag) {
				tr.On, tr.NS = on, ns
				if mag >= 0 {
					tr.Mag = mag
				}
				u.dirty = true
			}
		case "ciclo":
			on := int(w.T/math.Max(1, t.N))%2 == 1
			if on != tr.On {
				tr.On, tr.NS = on, 1
				u.dirty = true
				w.evTo(u, "ci", on)
			}
		case "intervalo":
			if combat && u.Alive() && w.T-tr.Last >= t.ICD {
				var v *Unit
				if u.AI != nil {
					v = u.AI.Tgt
				}
				if v == nil {
					v = w.nearest(u, u.Pos, 12, nil)
				}
				if v != nil && w.cond(u, t.Cond, v) {
					w.runTrig(u, tr, v)
				}
			}
		case "sin_dano":
			if w.T-u.LastHurt >= t.N && w.T-tr.Last >= t.N {
				w.runTrig(u, tr, nil)
			}
		case "quieto":
			if w.T-u.LastMove >= t.N && w.T-tr.Last >= math.Max(t.ICD, 1) {
				if v := w.nearest(u, u.Pos, 13, nil); v != nil && w.M.Ve(u.Pos, v.Pos) {
					w.runTrig(u, tr, v)
				}
			}
		case "tras_mover":
			if u.Walked-tr.Cnt >= t.N && len(t.Do) > 0 {
				if t.Do[0].K == content.KZone {
					tr.Cnt = u.Walked
					if combat {
						w.runTrig(u, tr, nil)
					}
				} else {
					tr.On = true
				}
			}
		}
	}
}

// charged lanza los disparadores cargados (tras moverse o esquivar) al atacar.
func (w *World) charged(u *Unit) {
	for _, tr := range u.Trigs {
		if (tr.T.Ev == "tras_mover" || tr.T.Ev == "tras_esquivar") && tr.On && len(tr.T.Do) > 0 && tr.T.Do[0].K != content.KZone {
			tr.On = false
			tr.Cnt = u.Walked
			w.runTrig(u, tr, nil)
		}
	}
}

// ---- Mantenimiento por unidad ----

// DotEnemigo rebaja el daño continuo que causan los enemigos. No lo frena la armadura, y sin esta corrección el veneno de un
// mordisco dolía más que el mordisco.
var DotEnemigo = 0.5

func (w *World) effTick(u *Unit) {
	for i := 0; i < len(u.Effs); i++ {
		e := u.Effs[i]
		if e.St != nil && (e.St.DotC > 0 || e.St.HotHP > 0) && w.T >= e.Next {
			e.Next += 0.5
			if e.St.DotC > 0 && e.Src != nil && u.Alive() {
				c := e.St.DotC * float64(e.N) * 0.5
				spd := 1.0
				if o := rootOwner(e.Src); o != nil {
					spd += o.Cur[content.DotSpd] / 100
				}
				if u.P != nil && (rootOwner(e.Src) == nil || rootOwner(e.Src).Kind != KPlayer) {
					c *= DotEnemigo
				}
				a := e.Atk / math.Max(1, e.Src.AtkV*e.Src.DmgMul) * c * spd
				w.hurt(e.Src, u, Hit{C: a, El: e.St.DotEl, Dot: true, Proc: true, From: u.Pos, Tag: e.ID})
				if u.Dead {
					return
				}
			}
			if e.St.HotHP > 0 {
				w.heal(u, u, u.MaxHP*e.St.HotHP/100*float64(e.N)*0.5, false)
			}
		}
		if i < len(u.Effs) && u.Effs[i] == e && w.T >= e.Until {
			w.dropEff(u, e.ID, true)
			i--
		} else if i >= len(u.Effs) || u.Effs[i] != e {
			i = -1 // la lista cambió: vuelve a empezar
			if len(u.Effs) == 0 {
				break
			}
		}
	}
	for i := 0; i < len(u.Shields); i++ {
		if s := u.Shields[i]; w.T >= s.Until {
			u.Shields = append(u.Shields[:i], u.Shields[i+1:]...)
			i--
			w.shieldEnd(u, s)
		}
	}
	if u.Brk > 0 && w.T-u.BrkAt > 5 {
		u.Brk = math.Max(0, u.Brk-u.BrkMax*0.10*DT)
	}
	if (w.Tick+int(u.ID))%5 == 0 && u.Alive() {
		if len(u.Trigs) > 0 {
			w.passives(u)
		}
		if g := u.Cur[content.Regen] + u.MaxHP*u.Cur[content.RegenP]/100; g > 0 && u.HP < u.MaxHP {
			w.healRaw(u, u, g*0.25)
		}
	}
	if u.Expire > 0 && w.T >= u.Expire && !u.Dead {
		if u.Kind == KPet {
			w.petGone(u)
		} else {
			w.Remove(u, "fin")
		}
		return
	}
	if u.dirty || (u.Kind == KPlayer && w.Tick%10 == 0) {
		w.recalc(u)
	}
}

// ---- Muerte ----

func (w *World) lethal(t, by *Unit) {
	for _, tr := range t.Trigs {
		if tr.T.Ev == "letal" && w.T-tr.Last >= tr.T.ICD {
			t.HP = 1
			w.runTrig(t, tr, by)
			w.ev("LT", t.Pos, t.ID)
			return
		}
	}
	if t.B != nil && w.bossLethal(t, by) {
		return
	}
	w.kill(t, by)
}

func (w *World) petGone(u *Unit) {
	o := u.Owner
	u.Dead, u.DeadAt = true, w.T
	w.cancelAct(u, true)
	w.ev("x", u.Pos, u.ID, "fin")
	if o != nil && o.Alive() {
		for _, tr := range o.Trigs {
			if tr.T.Ev == "invocacion_muere" {
				x := Exec{Proc: true, Mult: tr.Mag, Dir: o.Dir, Aim: u.Pos, VicPos: u.Pos}
				w.run(o, tr.T.Do, x)
			}
		}
	}
}

// kill mata a una unidad.
func (w *World) kill(t, by *Unit) {
	if t.Dead || t.Down {
		return
	}
	t.HP = 0
	if t.Kind == KPlayer {
		w.downPlayer(t, by)
		return
	}
	if t.Kind == KPet {
		w.petGone(t)
		return
	}
	o := rootOwner(by)
	if (o == nil || o.Kind != KPlayer) && t.LastDmgBy != nil {
		o = rootOwner(t.LastDmgBy)
	}
	if o == nil || o.Kind != KPlayer {
		o = nil
	}
	w.cancelAct(t, true)
	t.Dead, t.DeadAt = true, w.T
	t.Forced = nil
	id := 0
	if o != nil {
		id = int(o.ID)
	}
	w.ev("k", t.Pos, t.ID, id)
	w.corpses = append(w.corpses, corpse{t.Pos, w.T})
	for _, tr := range t.Trigs {
		if tr.T.Ev == "muerte_propia" {
			x := Exec{Proc: true, Mult: tr.Mag, Dir: t.Dir, Aim: t.Pos, VicPos: t.Pos}
			if e := w.run(t, tr.T.Do, x); e != nil {
				e.Quiet = true // sobrevive a la muerte de su dueño
			}
		}
	}
	if o != nil {
		if o.P != nil {
			o.P.N.Kills++
			w.gain(o, o.P.S.Class.Res.Kill)
		}
		w.fireEv(o, "muerte", "", t)
		w.fireEv(o, "muerte_n", "", t)
	}
	w.note(Note{K: "muerte", P: o, U: t, At: t.Pos})
	if t.Mob != nil {
		m := t.Mob
		if m.Revive > 0 && !t.Revived && w.chance(m.Revive) && !w.anyLuz(by) {
			pos, lvl, tag, room := t.Pos, t.Lvl, t.Tag, t.Room
			w.ev("rv", pos, pos, t.ID, 3.0)
			w.after(3, func() {
				if u := w.SpawnMob(m, lvl, pos, SpawnOpt{HP: 0.45, NoLoot: true, Aggro: true, Tag: tag, Room: room}); u != nil {
					u.Revived, u.XPMul = true, 0
				}
			})
		}
		if w.Affix["ax_sangre"] && !m.Sub {
			w.charco(t)
		}
		if w.Affix["ax_ecos"] && (len(t.Elites) > 0 || t.Champion) {
			w.eco(t)
		}
	}
	w.killedBoss(t, o)
	if w.Mode != nil {
		w.Mode.Killed(w, t, o)
	}
}

func (w *World) anyLuz(u *Unit) bool { return u != nil && u.P != nil && u.P.S.Class.ID == "paladin" }
