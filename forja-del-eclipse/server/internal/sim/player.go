package sim

import (
	"math"

	"forja/internal/content"
	"forja/internal/mapa"
)

// Ranuras de acción.
const (
	SlotBasic = 0
	SlotUlt   = 5
	SlotDodge = 6
	SlotPot   = 7
	SlotUse   = 8
	NSlots    = 9
)

// Parámetros de la voltereta (el cliente usa los mismos para predecirla).
const (
	DodgeDist = 4.4
	DodgeDur  = 0.28
	DodgeInv  = 0.36
	DodgeCDs  = 3.2
	DodgeMax  = 2
	PlayerR   = 0.42
)

// TrigDef es un disparador de equipo o talento con su magnitud.
type TrigDef struct {
	T      *content.Trigger
	P, Mag float64
}

// Sheet es la hoja de combate de un personaje, calculada por la capa de progresión.
type Sheet struct {
	UID, CID, Name string
	Class          *content.Class
	Lvl            int
	Base           content.Stats
	Spd            float64 // velocidad de la clase, en metros por segundo; Base[MS] son los porcentajes que la mejoran
	Trigs          []TrigDef
	Basic          []*content.Action
	Slots          [5]*content.Action
	Look           []byte
	Gold           int64
	Title, Guild   string
	Prest          int
	Power          int
	Mem            map[string]int64 // memoria del personaje: cofres, secretos, hogueras… (solo lectura)
	Anc            bool             // lleva un arma ancestral
}

// Input es un paquete de control del cliente (uno por cada 50 ms).
type Input struct {
	Seq    uint16
	MX, MY float64
	Slot   int
	Dir    float64
	Dist   float64
}

// Counters son las estadísticas de una partida.
type Counters struct {
	Dmg, Taken, Healed, MaxHit, Walk                                    float64
	Kills, Crits, Dodges, Blocks, Parries, Breaks, Deaths, Revives, Sec int
	St                                                                  [48]int
	By                                                                  map[string]float64 // daño por origen (habilidad, estado, invocación)
	De                                                                  map[string]float64 // daño recibido por origen; solo se anota si existe (pruebas de equilibrio)
}

func (n *Counters) suma(u *Unit, h *Hit, v float64) {
	if n.By == nil {
		n.By = map[string]float64{}
	}
	n.By[origen(u, h)] += v
}

// origen dice de dónde sale un golpe: habilidad, estado, efecto o invocación.
func origen(u *Unit, h *Hit) string {
	switch {
	case h.Tag != "":
		return h.Tag
	case u.Kind == KPet && u.Pet != nil:
		return "mascota:" + u.Pet.ID
	case h.E != nil && h.E.A != nil && h.E.Proc:
		return "efecto:" + h.E.A.ID
	case h.E != nil && h.E.A != nil:
		return h.E.A.ID
	}
	return "otros"
}

type bufAct struct {
	slot      int
	dir, dist float64
	until     float64
}

type channel struct {
	prop  *Prop
	ally  *Unit
	prog  float64
	need  float64
	start V
}

// Player es el estado de control de un héroe.
type Player struct {
	S        *Sheet
	Res      float64
	CD       [NSlots]float64
	Ch       [NSlots]int
	ChAt     [NSlots]float64
	Combo    int
	ComboAt  float64
	Last     *Exec
	Clk      float64
	LockClk  float64
	Dodges   int
	DodgeAt  float64
	dodgeEnd float64
	dodgeHit bool
	Gone     bool
	GoneAt   float64
	In       []Input
	Budget   int
	tranq    bool // lleva cinco segundos sin dar ni recibir golpes
	idle     int
	Ack      uint16
	buf      bufAct
	ch       *channel
	Potions  int
	Revives  int
	N        Counters
	cdDirty  bool
	LastPos  V
	MvX, MvY float64
	Ready    bool // cliente cargado
	Score    int
	Bonfire  V
}

// Dodging indica si está en los instantes invulnerables de la voltereta.
func (p *Player) Dodging(w *World) bool { return w.T < p.dodgeEnd }

// ResMax es el máximo de recurso.
func (p *Player) ResMax(u *Unit) float64 { return p.S.Class.Res.Max + u.Cur[content.ResMax] }

// vuelve es el reloj que gobierna una ranura: el de su espera o, si guarda varias cargas, el de la carga siguiente.
func (p *Player) vuelve(slot int) *float64 {
	if slot >= 1 && slot <= 5 {
		if a := p.S.Slots[slot-1]; a != nil && a.Charges > 1 {
			return &p.ChAt[slot]
		}
	}
	return &p.CD[slot]
}

func (p *Player) reset(slot int, w *World) {
	if slot < 1 || slot > 5 {
		return
	}
	p.CD[slot] = w.T
	if a := p.S.Slots[slot-1]; a != nil && a.Charges > 1 {
		p.Ch[slot], p.ChAt[slot] = a.Charges, 0
	}
	p.cdDirty = true
}

// interrupt corta la tarea larga que un golpe estropea (reanimar a un aliado, no).
func (w *World) interrupt(u *Unit) {
	if c := u.P.ch; c != nil && c.prop != nil && c.prop.Hold > 0.6 {
		w.sueltaCanal(u)
	}
}

// sueltaCanal corta la tarea que un héroe tenga entre manos y se lo dice a quien la veía avanzar: sin ese aviso su
// teléfono creería que sigue ocupado y no volvería a ofrecerle el botón de usar.
func (w *World) sueltaCanal(u *Unit) {
	c := u.P.ch
	if c == nil {
		return
	}
	u.P.ch = nil
	w.evTo(u, "ch", 0.0)
	if c.ally != nil {
		w.evTo(c.ally, "ch", 0.0)
	}
}

func (w *World) clk(u *Unit) float64 {
	if u.P != nil {
		return u.P.Clk
	}
	return w.T
}

func trigsOf(s *Sheet, w *World) []*Trig {
	var out []*Trig
	for _, d := range s.Trigs {
		out = append(out, &Trig{T: d.T, P: d.P, Mag: d.Mag, Last: w.T - 9999})
	}
	return out
}

// AddPlayer incorpora un héroe.
func (w *World) AddPlayer(s *Sheet) *Unit {
	u := &Unit{Kind: KPlayer, Team: TeamHero, Name: s.Name, Lvl: s.Lvl, R: PlayerR, Scale: 1, Base: s.Base, BaseSpd: s.Spd}
	u.P = &Player{S: s, Res: s.Class.Res.Start, Dodges: DodgeMax, buf: bufAct{slot: -1}, Potions: w.C.Prog.Potions, Revives: w.C.Prog.FreeRev}
	u.Trigs = trigsOf(s, w)
	w.add(u)
	u.P.Potions += int(u.Cur[content.PotAdd])
	u.P.Dodges += int(u.Cur[content.DodgeAdd])
	for i, a := range s.Slots {
		if a != nil {
			u.P.Ch[i+1] = a.Charges
		}
	}
	w.Players = append(w.Players, u)
	if w.Mode != nil {
		u.Pos = w.Mode.Spawn(w, u)
		w.Mode.Joined(w, u)
	} else {
		u.Pos = w.M.Start
	}
	u.Home = u.Pos
	u.P.Bonfire = u.Pos
	u.P.LastPos = u.Pos
	w.setEff(u, u, w.C.Statuses["invulnerable"], 2.5, 1)
	w.evSpawn(u, nil)
	return u
}

// SetSheet sustituye la hoja de combate (cambio de equipo o talentos).
func (w *World) SetSheet(u *Unit, s *Sheet) {
	u.P.S = s
	u.Lvl = s.Lvl
	u.Base = s.Base
	u.BaseSpd = s.Spd
	old := u.Trigs
	u.Trigs = trigsOf(s, w)
	for _, t := range u.Trigs { // conserva los enfriamientos internos
		for _, o := range old {
			if o.T == t.T {
				t.Last, t.Cnt = o.Last, o.Cnt
			}
		}
	}
	for i, a := range s.Slots {
		if a != nil && u.P.Ch[i+1] > a.Charges {
			u.P.Ch[i+1] = a.Charges
		}
		if a != nil && u.P.Ch[i+1] == 0 && u.P.ChAt[i+1] == 0 {
			u.P.Ch[i+1] = 1
		}
		if a != nil && a.Charges > 1 && u.P.Ch[i+1] < a.Charges && u.P.ChAt[i+1] == 0 {
			u.P.ChAt[i+1] = w.T + w.cdOf(u, a, i+1)
		}
	}
	w.recalc(u)
	u.P.cdDirty = true
	w.evAll("sh", u.ID, u.Lvl, u.MaxHP, Raw(s.Look), s.Name)
	w.evHab(u)
}

// evHab describe al cliente las acciones de su héroe con talentos, mejoras y equipo ya aplicados. Las usa para
// dibujar los botones y adelantar la animación; la decisión sigue siendo del servidor.
func (w *World) evHab(u *Unit) {
	ficha := func(a *content.Action, slot int) any {
		if a == nil {
			return nil
		}
		tarde := 0.0 // último golpe propio que retiene al héroe (véase start)
		for _, s := range a.Steps {
			if (s.K == content.KHit || s.K == content.KProj) && s.O != content.OAim && !s.Mark && s.At < 0.75 && a.Ch == 0 {
				tarde = math.Max(tarde, s.At+float64(s.Rep-1)*s.Every)
			}
		}
		mv := a.Mv
		if mv == 0 && a.Ch == 0 && !a.Ult {
			mv = 0.3
		}
		cd := a.CD
		if slot > 0 {
			cd = w.cdOf(u, a, slot)
		}
		var mov any // desplazamiento inmediato: el cliente lo adelanta con estas mismas medidas
		if a.Cast == 0 {
			for _, s := range a.Steps {
				if s.At > 0 {
					continue
				}
				switch {
				case s.K == content.KDash:
					mov = []any{"dash", s.Dist * (1 + u.Cur[content.DashAdd]/100), s.Spd, s.DirBack}
				case s.K == content.KLeap:
					mov = []any{"leap", s.Rng, s.Dur, false}
				case s.K == content.KBlink && !s.Behind && !s.Away:
					mov = []any{"blink", s.Rng, 0.0, false}
				}
			}
		}
		return []any{a.ID, a.Cost, cd, a.Rng, a.Charges, a.Cast, a.Rec, a.Ch, mv, tarde, mov}
	}
	sl, ba := []any{}, []any{}
	for i, a := range u.P.S.Slots {
		sl = append(sl, ficha(a, i+1))
	}
	for _, a := range u.P.S.Basic {
		ba = append(ba, ficha(a, 0))
	}
	w.evTo(u, "hab", sl, ba, []any{DodgeMax + int(u.Cur[content.DodgeAdd]), u.Cur[content.DashAdd], w.dodgeCD(u), u.Cur[content.AS]})
}

// Leave marca a un héroe como desconectado; conserva su sitio.
func (w *World) Leave(u *Unit) {
	if u.P.Gone {
		return
	}
	u.P.Gone, u.P.GoneAt = true, w.T
	u.P.In = nil
	w.sueltaCanal(u)
	u.Untarget = true
	u.Moving = false
	w.evAll("gn", u.ID, true)
}

// Rejoin devuelve el control a un héroe desconectado.
func (w *World) Rejoin(u *Unit) {
	u.P.Gone = false
	u.P.In = nil
	u.P.Ready = false
	u.Untarget = false
	if u.Alive() {
		w.setEff(u, u, w.C.Statuses["invulnerable"], 3, 1)
	}
	w.evAll("gn", u.ID, false)
}

// Drop elimina a un héroe de la partida.
func (w *World) Drop(u *Unit) {
	for i, p := range w.Players {
		if p == u {
			w.Players = append(w.Players[:i], w.Players[i+1:]...)
			break
		}
	}
	for i, p := range w.Units {
		if p == u {
			w.Units = append(w.Units[:i], w.Units[i+1:]...)
			break
		}
	}
	for _, x := range w.petsOf(u) {
		w.Remove(x, "fin")
	}
	u.Dead = true
	delete(w.ByID, u.ID)
	w.ev("x", u.Pos, u.ID, "salida")
	w.evAll("x", u.ID, "salida")
}

// Push encola un paquete de control.
func (w *World) Push(u *Unit, in Input) {
	p := u.P
	if len(p.In) > 40 {
		p.In = p.In[len(p.In)-40:]
	}
	if d := int16(in.Seq - p.Ack); d <= 0 && p.Ready {
		return // repetido o antiguo
	}
	p.In = append(p.In, in)
}

func (w *World) playerTick(u *Unit) {
	p := u.P
	if p.Gone {
		if u.Forced != nil {
			w.advance(u, p.Clk)
			p.Clk += DT
		}
		p.In = nil
		return
	}
	if u.Dead || u.Down {
		for _, in := range p.In {
			p.Ack = in.Seq
			p.Clk += DT
			if in.Slot == SlotUse && u.Down {
				w.rise(u)
			}
		}
		p.In = nil
		u.Forced = nil
		w.downTick(u)
		return
	}
	w.regen(u)
	if p.Budget < 6 {
		p.Budget++
	}
	n := 0
	for len(p.In) > 0 && p.Budget > 0 && u.Alive() {
		in := p.In[0]
		p.In = p.In[1:]
		p.Budget--
		p.Ack = in.Seq
		w.stepInput(u, &in)
		n++
	}
	if len(p.In) > 12 { // cola excesiva: se descarta lo más antiguo
		p.Ack = p.In[len(p.In)-13].Seq
		p.In = p.In[len(p.In)-12:]
	}
	if n == 0 {
		if p.idle++; p.idle > 3 {
			p.Clk += DT
			u.Moving = false
			if u.Forced != nil {
				w.advance(u, p.Clk)
			}
		}
	} else {
		p.idle = 0
	}
	if p.buf.slot >= 0 && u.Alive() {
		if w.T > p.buf.until {
			p.buf.slot = -1
		} else if w.canAct(u, p.buf.slot) {
			b := p.buf
			p.buf.slot = -1
			w.act(u, b.slot, b.dir, b.dist)
		}
	}
	if p.ch != nil {
		w.channelTick(u)
	}
	if p.cdDirty && w.Tick%2 == 0 {
		p.cdDirty = false
		w.sendCD(u)
	}
	if d := u.Pos.Dist(p.LastPos); d < 3 {
		p.N.Walk += d
	}
	p.LastPos = u.Pos
}

func (w *World) sendCD(u *Unit) {
	p := u.P
	a := make([]any, 0, 24)
	for i := 1; i <= 7; i++ {
		a = append(a, math.Max(0, *p.vuelve(i)-w.T))
	}
	a = append(a, p.Dodges, math.Max(0, p.DodgeAt-w.T), p.Potions, p.Revives)
	for i := 1; i <= 5; i++ {
		a = append(a, p.Ch[i])
	}
	w.evTo(u, "cd", a...)
}

func (w *World) regen(u *Unit) {
	p := u.P
	r := p.S.Class.Res.Regen
	combat := w.T-u.LastHit < 4.5 || w.T-u.LastHurt < 4.5
	if x := w.T-u.LastHurt > 5 && w.T-u.LastHit > 5; x != p.tranq {
		p.tranq = x
		if u.Cur[content.MsOoc] != 0 {
			u.dirty = true
		}
	}
	if r > 0 {
		p.Res = math.Min(p.ResMax(u), p.Res+r*(1+u.Cur[content.Res]/100)*DT)
	} else if r < 0 && !combat {
		p.Res = math.Max(0, p.Res+r*3*DT)
	}
	if p.Res > p.ResMax(u) {
		p.Res = p.ResMax(u)
	}
	if !w.PvP && !w.Affix["ax_vacio"] && w.T-u.LastHurt > 6 && w.T-u.LastHit > 6 && u.HP < u.MaxHP {
		w.healRaw(u, u, u.MaxHP*0.03*DT)
	}
	mx := DodgeMax + int(u.Cur[content.DodgeAdd])
	if p.Dodges < mx && w.T >= p.DodgeAt {
		p.Dodges++
		p.cdDirty = true
		if p.Dodges < mx {
			p.DodgeAt = w.T + w.dodgeCD(u)
		}
	}
	for i, a := range p.S.Slots {
		s := i + 1
		if a == nil || a.Charges <= 1 {
			continue
		}
		if p.Ch[s] < a.Charges && p.ChAt[s] > 0 && w.T >= p.ChAt[s] {
			p.Ch[s]++
			p.ChAt[s] = 0
			if p.Ch[s] < a.Charges {
				p.ChAt[s] = w.T + w.cdOf(u, a, s)
			}
			p.cdDirty = true
		}
	}
}

func (w *World) dodgeCD(u *Unit) float64 {
	return DodgeCDs * (1 - math.Min(50, u.Cur[content.DodgeCd])/100)
}

func (w *World) cdOf(u *Unit, a *content.Action, slot int) float64 {
	cd := a.CD * (1 - math.Min(45, u.Cur[content.CDR])/100)
	if slot == SlotUlt {
		cd *= 1 - math.Min(50, u.Cur[content.CdrUlt])/100
	}
	return cd
}

func (w *World) stepInput(u *Unit, in *Input) {
	p := u.P
	p.Clk += DT
	if w.Quieto {
		in.MX, in.MY, in.Slot = 0, 0, -1
	}
	mv := V{X: in.MX, Y: in.MY}
	if l := mv.Len(); l > 1 {
		mv = mv.Mul(1 / l)
	}
	p.MvX, p.MvY = mv.X, mv.Y
	u.Moving = false
	switch {
	case u.Forced != nil:
		w.advance(u, p.Clk)
	case u.Stunned():
	case u.Feared():
		if f := w.nearest(u, u.Pos, 14, nil); f != nil {
			q := w.M.Mueve(u.Pos, mapa.Pol(dirTo(f.Pos, u.Pos, u.Dir), u.Spd*0.6*DT), PlayerR, false)
			u.Walked += q.Dist(u.Pos)
			u.Pos, u.LastMove = q, w.T
		}
	default:
		k := 1.0
		if p.Clk < p.LockClk {
			k = u.MvMul
		}
		if u.Rooted() {
			k = 0
		}
		v := mv.Mul(u.Spd * k).Add(w.Arrastre(u))
		if v.X != 0 || v.Y != 0 {
			q := w.M.Mueve(u.Pos, v.Mul(DT), PlayerR, false)
			u.Walked += q.Dist(u.Pos)
			u.Pos = q
		}
		if mv.Len() > 0.1 && k > 0 {
			u.Moving = true
			u.LastMove = w.T
			if p.Clk >= p.LockClk {
				u.Dir = mv.Ang()
			}
			if p.ch != nil && u.Pos.Dist(p.ch.start) > 0.6 {
				w.sueltaCanal(u)
			}
		}
	}
	if u.Act != nil && u.Act.Chan && w.T < u.LockUntil {
		u.Dir = turn(u.Dir, in.Dir, 3.6*DT)
	}
	if in.Slot >= 0 && in.Slot < NSlots {
		w.request(u, in.Slot, in.Dir, in.Dist)
	}
}

func (w *World) canAct(u *Unit, slot int) bool {
	if !u.Alive() || u.Stunned() || u.Feared() {
		return false
	}
	if u.Forced != nil && u.Forced.Kind != "kb" {
		return false
	}
	if slot == SlotDodge {
		return true
	}
	if w.T < u.LockUntil-0.001 {
		return u.Act == nil && slot == SlotPot
	}
	return true
}

func (w *World) request(u *Unit, slot int, dir, dist float64) {
	p := u.P
	if w.canAct(u, slot) {
		if r := w.act(u, slot, dir, dist); r != "" && slot != SlotBasic {
			w.evTo(u, "no", slot, r)
		}
		return
	}
	if slot == SlotBasic && p.buf.slot > 0 && w.T <= p.buf.until {
		return // no pisa una habilidad ya encolada
	}
	p.buf = bufAct{slot, dir, dist, w.T + 0.32}
}

// act intenta ejecutar una acción. Devuelve el motivo si no puede.
func (w *World) act(u *Unit, slot int, dir, dist float64) string {
	p := u.P
	switch slot {
	case SlotDodge:
		return w.dodge(u, dir)
	case SlotPot:
		return w.potion(u)
	case SlotUse:
		return w.use(u)
	case SlotBasic:
		w.basic(u, dir, dist)
		return ""
	}
	a := p.S.Slots[slot-1]
	if a == nil {
		return "vacio"
	}
	if a.Charges > 1 {
		if p.Ch[slot] <= 0 {
			return "cd"
		}
	} else if w.T < p.CD[slot]-0.03 {
		return "cd"
	}
	if u.Silenced() {
		return "silencio"
	}
	free := false
	for _, f := range u.Effs {
		free = free || f.Free
	}
	if !free && p.Res < a.Cost {
		return "recurso"
	}
	rng := a.Rng
	if rng == 0 {
		rng = 12
	}
	aim := u.Pos.Add(mapa.Pol(dir, math.Min(rng, dist)))
	var t *Unit
	switch a.Aim {
	case content.AimTarget:
		if t = w.aimTarget(u, aim, rng+1.5); t == nil {
			return "objetivo"
		}
		aim, dir = t.Pos, dirTo(u.Pos, t.Pos, dir)
	case content.AimSelf:
		aim = u.Pos
		t = w.nearest(u, u.Pos, 12, nil)
	case content.AimPoint:
		if !w.M.Ve(u.Pos, aim) {
			aim = w.M.Barrido(u.Pos, dir, aim.Dist(u.Pos), 0.3, true)
		}
		t = w.aimTarget(u, aim, rng+3)
	default:
		t = w.aimTarget(u, aim, rng+2)
	}
	if !free {
		p.Res -= a.Cost
	}
	cd := w.cdOf(u, a, slot)
	if a.Charges > 1 {
		p.Ch[slot]--
		if p.ChAt[slot] == 0 {
			p.ChAt[slot] = w.T + cd
		}
	} else {
		p.CD[slot] = w.T + cd
	}
	p.cdDirty = true
	spd := 1 + math.Max(-40, u.Cur[content.AS])/200
	e := &Exec{U: u, A: a, Dir: dir, Aim: aim, Tgt: t, Cast: a.Cast / spd, Spd: spd, Slot: slot, Skill: true}
	if a.Ch > 0 {
		e.Spd = 1
	}
	w.offense(u, a, e)
	w.start(e)
	p.LockClk = p.Clk + (u.LockUntil - w.T)
	p.Last = e
	w.sueltaCanal(u)
	w.fireEv(u, "habilidad", "", t)
	w.fireEv(u, "habilidad_n", "", t)
	if slot == SlotUlt {
		w.fireEv(u, "definitiva", "", t)
	}
	w.charged(u)
	w.echo(u, e)
	w.note(Note{K: "habilidad", P: u, ID: a.ID})
	return ""
}

func offensive(a *content.Action) bool {
	for _, s := range a.Steps {
		switch s.K {
		case content.KHit, content.KProj, content.KBeam, content.KChain, content.KChainDash, content.KDeathmark, content.KDash:
			return true
		case content.KZone:
			if s.C > 0 {
				return true
			}
		}
	}
	return false
}

// offense rompe el sigilo y consume mejoras de un solo uso al atacar.
func (w *World) offense(u *Unit, a *content.Action, e *Exec) {
	if !offensive(a) {
		return
	}
	if u.Has("sigilo") != nil {
		w.dropEff(u, "sigilo", false)
	}
	last := e.Cast
	for _, s := range a.Steps {
		last = math.Max(last, e.Cast+(s.At+float64(s.Rep-1)*s.Every)/e.Spd)
	}
	for _, f := range u.Effs {
		if f.Once {
			f.Once = false
			f.Until = math.Min(f.Until, w.T+last+0.35)
		}
	}
	if u.dirty {
		w.recalc(u)
	}
}

func (w *World) echo(u *Unit, e *Exec) {
	for _, f := range u.Effs {
		if f.Echo <= 0 {
			continue
		}
		mul := f.Echo
		w.after(e.Cast+0.25, func() {
			if !u.Alive() {
				return
			}
			var st []*content.Step
			for _, s := range e.A.Steps {
				switch s.K {
				case content.KHit, content.KProj, content.KChain, content.KZone:
					st = append(st, s)
				}
			}
			if len(st) > 0 {
				w.run(u, st, Exec{A: e.A, Proc: true, Mult: mul, Dir: e.Dir, Aim: e.Aim, Tgt: e.Tgt, Basic: e.Basic})
			}
		})
	}
}

// ataques de la Forma de Oso (sustituyen a los básicos).
var osoActs = func() []*content.Action {
	mk := func(id string, r, ang, c, at, rec, brk float64) *content.Action {
		return &content.Action{ID: id, Name: "Zarpazo", Anim: id, Rec: rec, Charges: 1, Steps: []*content.Step{{K: content.KHit, Sh: content.ShArc, R: r, Ang: ang, C: c, At: at, Brk: brk, Rep: 1, N: 1, Dmax: 99, Empower: 1}}}
	}
	return []*content.Action{mk("oso_1", 2.8, 120, 1.15, 0.18, 0.46, 4), mk("oso_2", 2.8, 120, 1.15, 0.18, 0.46, 4), mk("oso_3", 3.4, 200, 1.9, 0.3, 0.62, 10)}
}()

func (w *World) basic(u *Unit, dir, dist float64) {
	p := u.P
	list := p.S.Basic
	if u.form() == "oso" {
		list = osoActs
	}
	if len(list) == 0 {
		return
	}
	if w.T-p.ComboAt > 0.9 || p.Combo >= len(list) {
		p.Combo = 0
	}
	a := list[p.Combo]
	last := p.Combo == len(list)-1
	p.Combo++
	spd := math.Max(0.5, 1+u.Cur[content.AS]/100)
	rng := a.Rng
	if rng == 0 {
		rng = 12
	}
	aim := u.Pos.Add(mapa.Pol(dir, math.Min(rng, math.Max(1, dist))))
	t := w.aimTarget(u, aim, rng+1)
	e := &Exec{U: u, A: a, Dir: dir, Aim: aim, Tgt: t, Cast: a.Cast / spd, Spd: spd, Slot: 0, Basic: true}
	w.offense(u, a, e)
	w.start(e)
	for _, f := range u.Effs {
		if len(f.BasicAdd) > 0 {
			w.after(0.2/spd, func() {
				if u.Alive() {
					w.run(u, f.BasicAdd, Exec{Proc: true, Dir: u.Dir, Aim: aim, Tgt: t})
				}
			})
		}
	}
	p.LockClk = p.Clk + (u.LockUntil - w.T)
	p.ComboAt = u.LockUntil
	w.sueltaCanal(u)
	w.fireEv(u, "basico", "", t)
	if last {
		w.fireEv(u, "remate", "", t)
	}
	w.charged(u)
	w.echo(u, e)
}

func (w *World) dodge(u *Unit, dir float64) string {
	p := u.P
	if p.Dodges <= 0 {
		return "esquiva"
	}
	if u.Rooted() {
		return "enraizado"
	}
	w.cancelAct(u, true)
	if p.MvX != 0 || p.MvY != 0 {
		dir = V{X: p.MvX, Y: p.MvY}.Ang()
	}
	mx := DodgeMax + int(u.Cur[content.DodgeAdd])
	if p.Dodges >= mx {
		p.DodgeAt = w.T + w.dodgeCD(u)
	}
	p.Dodges--
	p.dodgeEnd = w.T + DodgeInv
	p.dodgeHit = false
	p.Combo = 0
	p.buf.slot = -1
	p.LockClk = p.Clk
	w.sueltaCanal(u)
	p.cdDirty = true
	b := w.M.Barrido(u.Pos, dir, DodgeDist*(1+u.Cur[content.DashAdd]/100), PlayerR, false)
	u.Dir = dir
	u.Forced = &Forced{Kind: "dodge", A: u.Pos, B: b, T0: p.Clk, Dur: DodgeDur}
	w.ev("m", u.Pos, u.ID, "dodge", u.Pos, b, DodgeDur)
	for _, tr := range u.Trigs {
		if tr.T.Ev == "tras_esquivar" {
			tr.On = true
		}
	}
	return ""
}

func (w *World) potion(u *Unit) string {
	p := u.P
	switch {
	case w.PvP:
		return "prohibido"
	case p.Potions <= 0:
		return "pocion"
	case w.T < p.CD[SlotPot]:
		return "cd"
	case u.HP >= u.MaxHP*0.995:
		return "vida"
	}
	p.Potions--
	p.CD[SlotPot] = w.T + w.C.Prog.PotionCD
	p.cdDirty = true
	got := w.healRaw(u, u, u.MaxHP*w.C.Prog.PotionHeal*(1+u.Cur[content.Pot]/100))
	w.evHeal(u, u, got)
	w.ev("po", u.Pos, u.ID)
	w.note(Note{K: "pocion", P: u})
	return ""
}

// Prop es un objeto con el que se puede interactuar.
type Prop struct {
	ID    int
	K     string
	Name  string
	P     V
	R     float64
	St    int
	Hold  float64 // segundos de canalización (0 = instantáneo)
	Key   string
	N     int
	Room  int
	Until float64
	Lvl   int
	On    bool
	Data  any
	Hecho map[string]bool // jugadores que ya lo han usado (objetos personales)
}

// Usado indica si el objeto ya no está disponible para un héroe.
func (p *Prop) Usado(u *Unit) bool { return u != nil && u.P != nil && p.Hecho[u.P.S.UID] }

// Gasta marca un objeto personal como usado por un héroe.
func (w *World) Gasta(p *Prop, u *Unit) {
	if p.Hecho == nil {
		p.Hecho = map[string]bool{}
	}
	p.Hecho[u.P.S.UID] = true
	w.evProp(p, u)
}

// AddProp coloca un objeto.
func (w *World) AddProp(p *Prop) *Prop {
	p.ID = len(w.Props) + 1
	p.On = true
	w.Props = append(w.Props, p)
	w.evProp(p, nil)
	return p
}

// PropEv es el estado de un objeto tal como lo ve un héroe (nil = cualquiera).
func (w *World) PropEv(p *Prop, to *Unit) Ev {
	key := p.Key
	if p.K == "astro" { // la orientación buena se lee en el suelo, no en el objeto
		key = "meta:" + p.Key
	}
	return Ev{K: "o", A: []any{p.ID, p.K, p.P, p.St, p.On && !p.Usado(to), p.Name, p.Hold, key, p.R, p.N}, To: to}
}

// Prop busca un objeto por su número.
func (w *World) Prop(id int) *Prop {
	for _, p := range w.Props {
		if p.ID == id {
			return p
		}
	}
	return nil
}

// evProp anuncia el estado de un objeto (a uno o a todos).
func (w *World) evProp(p *Prop, to *Unit) {
	if to != nil || len(p.Hecho) == 0 {
		w.Out = append(w.Out, w.PropEv(p, to))
		return
	}
	for _, u := range w.Players {
		w.Out = append(w.Out, w.PropEv(p, u))
	}
}

// SetProp cambia el estado de un objeto y lo anuncia.
func (w *World) SetProp(p *Prop, st int, on bool) {
	p.St, p.On = st, on
	w.evProp(p, nil)
}

func (w *World) use(u *Unit) string {
	p := u.P
	var best *Unit
	for _, x := range w.Players {
		if x != u && x.Down && x.Team == u.Team && x.Pos.Dist(u.Pos) < 2.6 && (best == nil || x.Pos.Dist(u.Pos) < best.Pos.Dist(u.Pos)) {
			best = x
		}
	}
	if best != nil {
		if p.ch != nil && p.ch.ally == best { // repetir la pulsación no hace empezar de nuevo
			return ""
		}
		w.sueltaCanal(u)
		p.ch = &channel{ally: best, need: w.C.Prog.ReviveTime / (1 + u.Cur[content.Revive]/100), start: u.Pos}
		return ""
	}
	var pr *Prop
	for _, x := range w.Props {
		if x.On && !x.Usado(u) && x.P.Dist(u.Pos) < x.R+1.3 && (pr == nil || x.P.Dist(u.Pos) < pr.P.Dist(u.Pos)) {
			pr = x
		}
	}
	if pr == nil {
		return "nada"
	}
	if pr.Hold <= 0 {
		if w.Mode != nil {
			w.Mode.Interact(w, u, pr)
		}
		return ""
	}
	if p.ch != nil && p.ch.prop == pr {
		return ""
	}
	w.sueltaCanal(u)
	p.ch = &channel{prop: pr, need: pr.Hold, start: u.Pos}
	return ""
}

func (w *World) channelTick(u *Unit) {
	c := u.P.ch
	if w.T < u.LockUntil || u.Stunned() || !u.Alive() {
		w.sueltaCanal(u)
		return
	}
	if c.ally != nil {
		if !c.ally.Down || c.ally.Pos.Dist(u.Pos) > 3 {
			w.sueltaCanal(u)
			return
		}
	} else if !c.prop.On || c.prop.P.Dist(u.Pos) > c.prop.R+1.8 {
		w.sueltaCanal(u)
		return
	}
	c.prog += DT
	if w.Tick%4 == 0 {
		w.evTo(u, "ch", c.prog/c.need)
		if c.ally != nil {
			w.evTo(c.ally, "ch", c.prog/c.need)
		}
	}
	if c.prog >= c.need {
		w.sueltaCanal(u)
		if c.ally != nil {
			w.reviveUnit(c.ally, u, 0.45)
		} else if w.Mode != nil {
			w.Mode.Interact(w, u, c.prop)
		}
	}
}

// downPlayer derriba a un héroe.
func (w *World) downPlayer(u, by *Unit) {
	p := u.P
	u.HP = 0
	w.cancelAct(u, true)
	u.Forced = nil
	w.sueltaCanal(u)
	p.buf.slot = -1
	p.N.Deaths++
	for i := 0; i < len(u.Effs); i++ {
		id := u.Effs[i].ID
		w.dropEff(u, id, false)
		i = -1
	}
	u.Shields = nil
	id := 0
	if by != nil {
		id = int(by.ID)
	}
	w.note(Note{K: "caida", P: u, U: by, At: u.Pos})
	if w.PvP {
		u.Dead, u.DeadAt = true, w.T
		w.evAll("k", u.ID, id)
		if w.Mode != nil {
			w.Mode.Killed(w, u, rootOwner(by))
		}
		return
	}
	u.Down = true
	u.DownUntil = w.T + w.C.Prog.DownTime
	w.evAll("D", u.ID, w.C.Prog.DownTime, p.Revives, id)
	for _, x := range w.Units {
		delete(x.Threat, u)
	}
	if w.Mode != nil {
		w.Mode.Killed(w, u, by)
	}
}

func (w *World) downTick(u *Unit) {
	if u.Down && w.T >= u.DownUntil {
		if u.P.Revives > 0 && !w.NoRise {
			w.rise(u)
			return
		}
		u.Down, u.Dead, u.DeadAt = false, true, w.T
		w.evAll("k", u.ID, 0)
	}
}

// rise levanta a un héroe caído por sus propios medios (gasta una reanimación o vuelve a la hoguera).
func (w *World) rise(u *Unit) {
	if w.T < u.DownUntil-w.C.Prog.DownTime+w.RiseCD {
		return
	}
	if w.Respawn { // regiones: vuelve a la última hoguera
		u.Pos = w.Mode.Spawn(w, u)
		w.reviveUnit(u, nil, 1)
		return
	}
	if w.NoRise || u.P.Revives <= 0 {
		return
	}
	u.P.Revives--
	w.reviveUnit(u, nil, 0.6)
}

// reviveUnit devuelve la vida a un héroe caído.
func (w *World) reviveUnit(u, by *Unit, frac float64) {
	u.Down, u.Dead = false, false
	u.HP = u.MaxHP * math.Max(0.1, math.Min(1, frac))
	u.LastHurt = w.T
	u.P.cdDirty = true
	id := 0
	if by != nil {
		id = int(by.ID)
		by.P.N.Revives++
		w.note(Note{K: "reanimar", P: by, U: u})
	}
	w.evAll("R", u.ID, u.Pos, id, u.HP)
	w.setEff(u, u, w.C.Statuses["invulnerable"], 2.5, 1)
}
