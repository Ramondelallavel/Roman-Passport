package sim

import (
	"math"
	"math/rand"

	"forja/internal/content"
	"forja/internal/mapa"
)

// DT es la duración de un paso de simulación (20 Hz).
const DT = 0.05

// Cfg configura una partida.
type Cfg struct {
	C       *content.Content
	Map     *mapa.Mapa
	Diff    *content.Difficulty
	Seed    int64
	PvP     bool
	Affixes []string
	HPMul   float64 // escalado por piso de la fosa, evento…
	DmgMul  float64
	Unix    int64
}

// World es una partida en curso.
type World struct {
	C       *content.Content
	M       *mapa.Mapa
	Rng     *rand.Rand
	Diff    *content.Difficulty
	PvP     bool
	Affix   map[string]bool
	HPMul   float64
	DmgMul  float64
	T       float64
	Tick    int
	Units   []*Unit
	ByID    map[uint16]*Unit
	Players []*Unit
	Mode    Mode
	Out     []Ev
	Notes   []Note
	Props   []*Prop
	Over    bool

	nextID     uint16
	nextObj    uint32
	execs      []*Exec
	projs      []*Proj
	zones      []*Zone
	traps      []*TrapObj
	beams      []*Beam
	mechs      []*Mech
	cells      [][]*Unit
	cw, ch     int
	corpses    []corpse
	delayed    []delayed
	axTorm     float64
	trv        float64 // recorrido del proyectil que golpea
	fix        bool    // golpe de mecánica
	pathBudget int
	envU       *Unit
	ArC        V       // centro de la sala del jefe
	ArR        float64 // radio de la sala del jefe
	Respawn    bool    // los caídos vuelven a la hoguera
	NoRise     bool    // sin reanimaciones propias
	RiseCD     float64 // espera mínima antes de levantarse
	Quieto     bool    // cuenta atrás: nadie se mueve ni actúa
	End        *Fin
	Unix       int64 // hora real al crear la partida
	MapVer     int   // cambia cuando el mapa se sustituye
	obs        []obLine
	amb        map[string]float64
}

type corpse struct {
	P V
	T float64
}

type delayed struct {
	T float64
	F func()
}

// Mode es la lógica de objetivos de una partida.
type Mode interface {
	Start(w *World)
	Tick(w *World)
	Killed(w *World, u, by *Unit)
	Interact(w *World, p *Unit, prop *Prop)
	Joined(w *World, p *Unit)
	// Spawn devuelve dónde aparece (o reaparece) un jugador.
	Spawn(w *World, p *Unit) V
	Info(w *World) []any
}

// New crea un mundo vacío.
func New(cfg Cfg) *World {
	w := &World{C: cfg.C, M: cfg.Map, Rng: rand.New(rand.NewSource(cfg.Seed)), Diff: cfg.Diff, PvP: cfg.PvP, Affix: map[string]bool{}, ByID: map[uint16]*Unit{}, HPMul: cfg.HPMul, DmgMul: cfg.DmgMul, Unix: cfg.Unix}
	if w.Diff == nil {
		w.Diff = cfg.C.Diffs[0]
	}
	w.RiseCD = 1.2
	if w.HPMul == 0 {
		w.HPMul = 1
	}
	if w.DmgMul == 0 {
		w.DmgMul = 1
	}
	for _, a := range cfg.Affixes {
		w.Affix[a] = true
	}
	w.setMap(cfg.Map)
	return w
}

func (w *World) setMap(m *mapa.Mapa) {
	w.M = m
	w.cw, w.ch = m.W/4+1, m.H/4+1
	w.cells = make([][]*Unit, w.cw*w.ch)
}

// SwapMap cambia de mapa (pisos de la fosa): limpia todo salvo los jugadores.
func (w *World) SwapMap(m *mapa.Mapa) {
	w.setMap(m)
	var keep []*Unit
	for _, u := range w.Units {
		if u.Kind == KPlayer {
			keep = append(keep, u)
		} else {
			delete(w.ByID, u.ID)
		}
	}
	w.Units = keep
	w.execs, w.projs, w.zones, w.traps, w.beams, w.mechs, w.corpses, w.delayed, w.Props = nil, nil, nil, nil, nil, nil, nil, nil, nil
}

func (w *World) newID() uint16 {
	for {
		w.nextID++
		if w.nextID == 0 {
			w.nextID = 1
		}
		if w.ByID[w.nextID] == nil {
			return w.nextID
		}
	}
}

func (w *World) obj() uint32 { w.nextObj++; return w.nextObj }

func (w *World) add(u *Unit) *Unit {
	u.ID = w.newID()
	u.Born = w.T
	if u.Scale == 0 {
		u.Scale = 1
	}
	if u.DmgMul == 0 {
		u.DmgMul = 1
	}
	if u.XPMul == 0 {
		u.XPMul = 1
	}
	u.Threat = map[*Unit]float64{}
	u.thornAt = map[uint16]float64{}
	u.firstHit = map[*Unit]bool{}
	u.Credit = map[*Unit]float64{}
	u.LastHurt, u.LastHit = -99, -99
	w.recalc(u)
	u.HP = u.MaxHP
	w.Units = append(w.Units, u)
	w.ByID[u.ID] = u
	return u
}

func (w *World) after(t float64, f func()) { w.delayed = append(w.delayed, delayed{w.T + t, f}) }

func (w *World) rnd(a, b float64) float64 { return a + w.Rng.Float64()*(b-a) }

func (w *World) chance(p float64) bool { return p >= 1 || w.Rng.Float64() < p }

// ---- Consultas espaciales ----

func (w *World) rehash() {
	for i := range w.cells {
		w.cells[i] = w.cells[i][:0]
	}
	for _, u := range w.Units {
		if u.Dead {
			continue
		}
		cx, cy := int(u.Pos.X)>>2, int(u.Pos.Y)>>2
		if cx < 0 || cy < 0 || cx >= w.cw || cy >= w.ch {
			continue
		}
		i := cy*w.cw + cx
		w.cells[i] = append(w.cells[i], u)
	}
}

// near recorre las unidades vivas cuyo borde está a menos de r de p.
func (w *World) near(p V, r float64, f func(*Unit) bool) {
	const maxR = 4.0 // radio máximo de un jefe
	x0, x1 := int(p.X-r-maxR)>>2, int(p.X+r+maxR)>>2
	y0, y1 := int(p.Y-r-maxR)>>2, int(p.Y+r+maxR)>>2
	for y := max(0, y0); y <= min(w.ch-1, y1); y++ {
		for x := max(0, x0); x <= min(w.cw-1, x1); x++ {
			for _, u := range w.cells[y*w.cw+x] {
				if !u.Dead && u.Pos.Dist(p) <= r+u.R {
					if !f(u) {
						return
					}
				}
			}
		}
	}
}

// Foe indica si b es objetivo hostil y alcanzable para a.
func (w *World) Foe(a, b *Unit) bool {
	return a.Team != b.Team && b.Alive() && !b.Untarget && !b.Hidden
}

func (w *World) ally(a, b *Unit) bool { return a.Team == b.Team && !b.Dead }

// foes devuelve los enemigos de u dentro de la figura.
func (w *World) foes(u *Unit, s *content.Step, g Pose, all bool) []*Unit {
	r := s.R
	if s.Sh == content.ShLine || s.Sh == content.ShCross || s.Sh == content.ShWall {
		r = s.Len + s.W
	}
	var out []*Unit
	w.near(g.P, r, func(x *Unit) bool {
		if x == u || (!all && !w.Foe(u, x)) || !x.Alive() || x.Untarget {
			return true
		}
		if inShape(s, g, x.Pos, x.R) {
			out = append(out, x)
		}
		return true
	})
	return out
}

// nearest devuelve el enemigo más cercano a p dentro de r.
func (w *World) nearest(u *Unit, p V, r float64, skip map[*Unit]bool) *Unit {
	var best *Unit
	bd := r + 0.001
	w.near(p, r, func(x *Unit) bool {
		if w.Foe(u, x) && !skip[x] && !x.Stealth() {
			if d := x.Pos.Dist(p) - x.R; d < bd {
				best, bd = x, d
			}
		}
		return true
	})
	return best
}

// aimTarget elige objetivo: el más próximo al punto apuntado y, si no, el más cercano al héroe.
func (w *World) aimTarget(u *Unit, aim V, rng float64) *Unit {
	var best *Unit
	bs := 1e9
	w.near(u.Pos, rng, func(x *Unit) bool {
		if !w.Foe(u, x) || (x.Stealth() && x.Kind == KPlayer) {
			return true
		}
		s := x.Pos.Dist(aim) + 0.15*x.Pos.Dist(u.Pos)
		if s < bs && w.M.Ve(u.Pos, x.Pos) {
			best, bs = x, s
		}
		return true
	})
	return best
}

func (w *World) alivePlayers() []*Unit {
	var out []*Unit
	for _, p := range w.Players {
		if p.Alive() && !p.P.Gone {
			out = append(out, p)
		}
	}
	return out
}

// PlayersNear devuelve héroes presentes a menos de r de un punto.
func (w *World) PlayersNear(p V, r float64) []*Unit {
	var out []*Unit
	for _, u := range w.Players {
		if !u.Dead && !u.P.Gone && u.Pos.Dist(p) <= r {
			out = append(out, u)
		}
	}
	return out
}

// Step avanza la simulación un paso fijo.
func (w *World) Step() {
	w.Tick++
	w.T = float64(w.Tick) * DT
	w.rehash()
	w.pathBudget = 5
	for i := 0; i < len(w.delayed); i++ {
		if w.delayed[i].T <= w.T {
			f := w.delayed[i].F
			w.delayed = append(w.delayed[:i], w.delayed[i+1:]...)
			i--
			f()
		}
	}
	for _, p := range w.Players {
		w.playerTick(p)
	}
	for i := 0; i < len(w.Units); i++ {
		if u := w.Units[i]; u.Kind != KPlayer && !u.Dead {
			w.mobTick(u)
		}
	}
	w.execTick()
	w.projTick()
	w.zoneTick()
	w.trapTick()
	w.beamTick()
	w.mechTick()
	for i := 0; i < len(w.Units); i++ {
		if !w.Units[i].Dead {
			w.effTick(w.Units[i])
		}
	}
	w.affixTick()
	if w.Mode != nil && !w.Over {
		w.Mode.Tick(w)
	}
	if w.Tick%20 == 0 {
		w.clean()
	}
}

// clean retira cadáveres y mantiene la lista de unidades compacta.
func (w *World) clean() {
	k := w.Units[:0]
	for _, u := range w.Units {
		if u.Dead && u.Kind != KPlayer && w.T-u.DeadAt > 2 {
			delete(w.ByID, u.ID)
			continue
		}
		k = append(k, u)
	}
	for i := len(k); i < len(w.Units); i++ {
		w.Units[i] = nil
	}
	w.Units = k
	c := w.corpses[:0]
	for _, x := range w.corpses {
		if w.T-x.T < 12 {
			c = append(c, x)
		}
	}
	w.corpses = c
}

// Remove elimina una unidad sin muerte (huida, fin de invocación…).
func (w *World) Remove(u *Unit, why string) {
	if u.Dead {
		return
	}
	u.Dead, u.DeadAt = true, w.T
	w.cancelAct(u, true)
	w.ev("x", u.Pos, u.ID, why)
}

// ---- Fórmulas de equilibrio ----

// MobHP es la vida base de un enemigo de nivel l.
func MobHP(l int) float64 {
	x := float64(l)
	return (45 + 14*x + 0.55*x*x) * (1 + 0.55*alto(l, 1.3))
}

// alto crece desde el nivel 15: compensa que el equipo y los talentos multiplican el poder del héroe.
func alto(l int, e float64) float64 { return math.Pow(math.Max(0, float64(l-15)/85), e) }

// BossK es la vida de un jefe respecto a un enemigo corriente de su nivel.
func BossK(l int) float64 { return 75 * (1 + 0.85*alto(l, 1.3)) }

// MobAtk es el ataque base de un enemigo de nivel l.
func MobAtk(l int) float64 {
	x := float64(l)
	return (13 + 2.4*x + 0.042*x*x) * (1 + 0.75*alto(l, 1.2))
}

// MobDef es la defensa base de un enemigo de nivel l.
func MobDef(l int) float64 { return 10 + 3.2*float64(l) }

// Mitiga devuelve la fracción de daño que atraviesa la defensa.
func Mitiga(def, pen float64, lvl int) float64 {
	d := def * (1 - math.Max(0, math.Min(75, pen))/100)
	return 1 - d/(d+60+9*float64(lvl))
}

// SpawnOpt ajusta la aparición de un enemigo.
type SpawnOpt struct {
	Elites   []*content.Elite
	Champion bool
	HP, Dmg  float64
	Tag      string
	Room     int
	Aggro    bool
	NoLoot   bool
	Team     uint8
	Name     string
	Dir      float64
}

// ScaleHP es el multiplicador de vida por número de héroes.
func ScaleHP(n int) float64 { return 1 + 0.75*float64(max(0, n-1)) }

// SpawnMob crea un enemigo.
func (w *World) SpawnMob(d *content.Mob, lvl int, p V, o SpawnOpt) *Unit {
	lvl = max(1, lvl)
	u := &Unit{Kind: KMob, Team: TeamMob, Name: d.Name, Lvl: lvl, Mob: d, Pos: w.M.Cercano(p, d.R*0.9, d.Fly), R: d.R, Scale: d.Scale, Fly: d.Fly, BaseSpd: d.MS, Champion: o.Champion, Elites: o.Elites,
		Tag: o.Tag, Room: o.Room, NoLoot: o.NoLoot || d.NoLoot, Dir: o.Dir, XPMul: d.XP}
	if o.Team != 0 {
		u.Team = o.Team
	}
	if o.Name != "" {
		u.Name = o.Name
	}
	if o.Dir == 0 {
		u.Dir = w.rnd(-math.Pi, math.Pi)
	}
	u.Home = u.Pos
	hp, atk := MobHP(lvl)*d.HP*w.Diff.HP*w.HPMul, MobAtk(lvl)*d.Atk
	np := max(1, len(w.presentes()))
	u.DmgMul = w.Diff.Dmg * w.DmgMul
	brk := 0.0
	switch {
	case d.Boss != nil:
		hp *= BossK(lvl) * ScaleHP(np)
		brk = (90 + 1.1*float64(lvl)) * d.Brk * (1 + 0.55*float64(np-1))
	case o.Champion:
		hp *= 9 * (1 + 0.6*float64(np-1))
		atk *= 1.35
		brk = 60 * d.Brk
		u.Scale *= 1.3
		u.R *= 1.2
	case len(o.Elites) > 0:
		hp *= 5 * (1 + 0.5*float64(np-1))
		atk *= 1.2
		brk = 42 * d.Brk
		u.Scale *= 1.15
	default:
		hp *= 1 + 0.35*float64(np-1)
		if d.Big {
			brk = 34 * d.Brk
		} else {
			brk = 15 * d.Brk
		}
	}
	if o.HP > 0 {
		hp *= o.HP
	}
	if o.Dmg > 0 {
		u.DmgMul *= o.Dmg
	}
	u.BrkMax = brk
	b := &u.Base
	b[content.HP], b[content.Atk], b[content.Def] = hp, atk, MobDef(lvl)
	b[content.Crit], b[content.CritD] = 4, 0
	for _, e := range o.Elites {
		b.Add(e.Mods, 1)
		if e.Scale > 0 {
			u.Scale *= e.Scale
		}
		for i := range e.On {
			u.Trigs = append(u.Trigs, &Trig{T: &e.On[i], P: e.On[i].P, Mag: 1, Last: w.T + w.rnd(-3, 0)})
		}
	}
	for i := range d.On {
		u.Trigs = append(u.Trigs, &Trig{T: &d.On[i], P: d.On[i].P, Mag: 1, Last: -999})
	}
	u.AI = &AI{Next: w.T + w.rnd(0, 0.4), CD: map[*content.Action]float64{}}
	if d.Life > 0 {
		u.Expire = w.T + d.Life
	}
	if d.Hid > 0 && !o.Aggro { // los que llegan ya atacando no se esconden
		u.Hidden = true
	}
	w.add(u)
	u.XPMul = d.XP // puede ser cero: barriles, caravanas…
	if d.Boss != nil {
		w.initBoss(u, d.Boss)
	}
	if d.HatchT > 0 {
		u.AI.Hatch = -1
	}
	w.evSpawn(u, nil)
	if o.Aggro {
		if t := w.nearest(u, u.Pos, 60, nil); t != nil {
			u.AI.Tgt = t
			u.AI.State = aiChase
		}
	}
	return u
}

func (w *World) presentes() []*Unit {
	var out []*Unit
	for _, p := range w.Players {
		if !p.P.Gone {
			out = append(out, p)
		}
	}
	return out
}

// evSpawn anuncia una unidad. Si to es nil la ven todos los que estén cerca.
func (w *World) evSpawn(u *Unit, to *Unit) { w.Out = append(w.Out, w.SpawnEv(u, to)) }

// SpawnEv construye el suceso de aparición de una unidad.
func (w *World) SpawnEv(u, to *Unit) Ev {
	def := ""
	flags := 0
	switch {
	case u.P != nil:
		def = u.P.S.Class.ID
	case u.Mob != nil:
		def = u.Mob.ID
	case u.Pet != nil:
		def = u.Pet.ID
	}
	if u.Champion {
		flags |= 1
	}
	if u.IsBoss() {
		flags |= 2
	}
	if u.Hidden {
		flags |= 4
	}
	if u.Down {
		flags |= 8
	}
	el := []string{}
	for _, e := range u.Elites {
		el = append(el, e.ID)
	}
	var own, extra any = 0, 0
	if u.Owner != nil {
		own = u.Owner.ID
	}
	if u.P != nil {
		extra = Raw(u.P.S.Look)
	} else if u.IsBoss() && u.B.Copy != nil {
		extra = Raw(u.B.Copy.P.S.Look)
	}
	return Ev{K: "s", A: []any{u.ID, int(u.Kind), def, u.Lvl, u.Pos, u.Dir, u.HP, u.MaxHP, u.Team, flags, u.Name, el, u.Scale, own, extra, u.ShieldHP()}, At: u.Pos, Near: vista, To: to}
}
