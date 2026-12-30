// Package sim es la simulación autoritativa del combate: no depende de la red ni de la base de datos.
package sim

import (
	"math"

	"forja/internal/content"
	"forja/internal/mapa"
)

// Kind clasifica las unidades.
type Kind uint8

const (
	KPlayer Kind = iota
	KMob
	KPet
)

const (
	TeamHero = 1
	TeamMob  = 2
)

// Shield es un escudo de absorción.
type Shield struct {
	HP, Max, Until float64
	Src            *Unit
	Burst          *content.Step
	Act            *content.Action
}

// Eff es un estado o mejora activa.
type Eff struct {
	ID, Name   string
	St         *content.Status
	N, Max     int
	Dur, Until float64
	Src        *Unit
	Atk        float64 // potencia de ataque capturada para daño periódico
	Mods       []content.Mod
	Next       float64
	Unstop     bool
	Once       bool
	Free       bool
	Echo       float64
	Split      int
	Form       string
	El         content.Elem
	HasEl      bool
	Scale      float64
	BasicAdd   []*content.Step
	OnHit      []content.StApply
	Acc        float64 // daño acumulado (Marca de la Muerte)
	Step       *content.Step
	Hidden     bool
}

// Trig es un disparador activo en una unidad.
type Trig struct {
	T    *content.Trigger
	P    float64
	Mag  float64
	Last float64
	Cnt  float64
	On   bool
	NS   int
}

// Forced es un desplazamiento forzado (embestida, salto, empujón).
type Forced struct {
	Kind     string
	A, B     V
	T0, Dur  float64
	S        *content.Step
	E        *Exec
	Hit      map[*Unit]bool
	LastZone V
	Inv      bool
	Next     int
}

// Unit es cualquier ser del mundo: héroe, enemigo, jefe o invocación.
type Unit struct {
	ID       uint16
	Kind     Kind
	Team     uint8
	Name     string
	Lvl      int
	Mob      *content.Mob
	Pet      *content.Pet
	P        *Player
	AI       *AI
	B        *BossState
	Owner    *Unit
	Elites   []*content.Elite
	Champion bool
	SumBy    string // habilidad que lo invocó

	Pos, Home V
	Dir       float64
	R, Scale  float64
	Fly       bool
	Moving    bool

	HP, MaxHP       float64
	Shields         []*Shield
	Base, Cur       content.Stats
	AtkV, DefV, Spd float64
	BaseSpd         float64
	DmgMul          float64 // multiplicador externo (dificultad, PvP)
	dirty           bool
	Effs            []*Eff
	Trigs           []*Trig

	Brk, BrkMax, BrkAt float64
	BrkN               int

	Act       *Exec
	LockUntil float64
	MvMul     float64
	Forced    *Forced

	Dead, Down        bool
	DeadAt, DownUntil float64
	Hidden            bool
	Untarget          bool
	Expire            float64
	Threat            map[*Unit]float64
	LastHurt, LastHit float64
	LastDmgBy         *Unit
	LastMove          float64
	StillSince        float64
	Walked            float64
	lastSrc           *Unit
	half              bool
	halfOK            bool
	ccN               int
	ccAt              float64
	thornAt           map[uint16]float64
	firstHit          map[*Unit]bool
	Revived           bool
	Tag               string // marca de modo (sala, suceso, mecánica…)
	Room              int
	Credit            map[*Unit]float64
	NoLoot            bool
	XPMul             float64
	Born              float64
	WeakEl            content.Elem
	HasWeakEl         bool
	Mech              *Mech
	HurtAcc           float64
	HatchU            string
	lsB, lsT          float64 // reserva de robo de vida
}

func (u *Unit) Alive() bool { return !u.Dead && !u.Down }

// Pct es la fracción de vida.
func (u *Unit) Pct() float64 {
	if u.MaxHP <= 0 {
		return 0
	}
	return u.HP / u.MaxHP
}

// IsBoss indica si es un jefe.
func (u *Unit) IsBoss() bool { return u.B != nil }

// Has busca un estado o mejora por id.
func (u *Unit) Has(id string) *Eff {
	for _, e := range u.Effs {
		if e.ID == id {
			return e
		}
	}
	return nil
}

func (u *Unit) anySt(f func(*content.Status) bool) bool {
	for _, e := range u.Effs {
		if e.St != nil && f(e.St) {
			return true
		}
	}
	return false
}

func (u *Unit) Stunned() bool { return u.anySt(func(s *content.Status) bool { return s.Stun }) }
func (u *Unit) Rooted() bool {
	return u.anySt(func(s *content.Status) bool { return s.Root || s.Stun })
}
func (u *Unit) Silenced() bool { return u.anySt(func(s *content.Status) bool { return s.Silence }) }
func (u *Unit) Feared() bool   { return u.anySt(func(s *content.Status) bool { return s.Fear }) }
func (u *Unit) Stealth() bool  { return u.anySt(func(s *content.Status) bool { return s.Stealth }) }
func (u *Unit) Invul() bool {
	return u.Untarget || u.anySt(func(s *content.Status) bool { return s.Invul })
}
func (u *Unit) Unstop() bool {
	for _, e := range u.Effs {
		if e.Unstop || (e.St != nil && e.St.Unstop) {
			return true
		}
	}
	return false
}

// Controlled indica si sufre algún control (aturdido, enraizado, ralentizado…).
func (u *Unit) Controlled() bool {
	return u.anySt(func(s *content.Status) bool {
		return s.CC || s.ID == "ralentizado" || s.ID == "frio" || s.ID == "quebrado"
	})
}

func (u *Unit) form() string {
	for _, e := range u.Effs {
		if e.Form != "" {
			return e.Form
		}
	}
	return ""
}

// ShieldHP es la suma de escudos.
func (u *Unit) ShieldHP() float64 {
	s := 0.0
	for _, x := range u.Shields {
		s += x.HP
	}
	return s
}

// recalc recalcula las estadísticas a partir de la base y las mejoras.
func (w *World) recalc(u *Unit) {
	u.dirty = false
	u.Cur = u.Base
	for _, e := range u.Effs {
		u.Cur.Add(e.Mods, float64(e.N))
	}
	for _, t := range u.Trigs {
		if t.On {
			n := 1.0
			if t.T.Stack > 0 {
				n = float64(t.NS)
			}
			u.Cur.Add(t.T.Mods, t.Mag*n)
		}
	}
	c := &u.Cur
	if k := c[content.Coop]; k > 0 && u.Kind == KPlayer && w.acompanado(u) {
		c[content.Dmg] += k
		c[content.DefP] += k
	}
	u.AtkV = math.Max(1, c[content.Atk]*(1+c[content.AtkP]/100))
	u.DefV = math.Max(0, c[content.Def]*(1+math.Max(-80, c[content.DefP])/100))
	mh := math.Max(1, c[content.HP]*(1+c[content.HPP]/100))
	if u.MaxHP > 0 && math.Abs(mh-u.MaxHP) > 0.5 {
		u.HP *= mh / u.MaxHP
	} else if u.MaxHP == 0 {
		u.HP = mh
	}
	u.MaxHP = mh
	if u.HP > mh {
		u.HP = mh
	}
	ms := c[content.MS]
	if u.Kind == KPlayer {
		ms = math.Min(ms, 45)
		if w.T-u.LastHurt > 5 && w.T-u.LastHit > 5 {
			ms += c[content.MsOoc]
		}
	}
	u.Spd = u.BaseSpd * math.Max(0.15, 1+ms/100)
}

// acompanado indica si hay otro héroe del mismo equipo en la partida.
func (w *World) acompanado(u *Unit) bool {
	for _, p := range w.Players {
		if p != u && p.Team == u.Team && !p.P.Gone {
			return true
		}
	}
	return false
}

// StatReveal es la estadística que descubre secretos en el mapa.
const StatReveal = content.Reveal

func angDiff(a, b float64) float64 {
	d := math.Mod(a-b, 2*math.Pi)
	if d > math.Pi {
		d -= 2 * math.Pi
	} else if d < -math.Pi {
		d += 2 * math.Pi
	}
	return d
}

const rad = math.Pi / 180

// Pose es la posición y orientación de una figura.
type Pose struct {
	P V
	D float64
}

// InShape indica si un círculo (centro q, radio r) toca la figura del paso.
// InShape expone la prueba de figura (la usan el piloto de pruebas y las herramientas).
func InShape(s *content.Step, g Pose, q V, r float64) bool { return inShape(s, g, q, r) }

func inShape(s *content.Step, g Pose, q V, r float64) bool {
	d := q.Sub(g.P)
	switch s.Sh {
	case content.ShCircle:
		return d.Len() <= s.R+r
	case content.ShRing:
		l := d.Len()
		return l <= s.R+r && l >= s.R2-r
	case content.ShArc:
		l := d.Len()
		if l > s.R+r {
			return false
		}
		if s.Ang >= 360 || l < r+0.35 {
			return true
		}
		extra := math.Asin(math.Min(1, r/l))
		return math.Abs(angDiff(d.Ang(), g.D)) <= s.Ang*rad/2+extra
	case content.ShLine, content.ShCross, content.ShWall:
		n, ang := max(1, s.N), s.Ang*rad
		if s.Sh == content.ShCross {
			ang = 2 * math.Pi / float64(n)
		}
		if s.Sh == content.ShWall {
			n = 1
		}
		for i := 0; i < n; i++ {
			a := g.D + (float64(i)-float64(n-1)/2)*ang
			if s.Sh == content.ShCross {
				a = g.D + float64(i)*ang
			}
			if s.Sh == content.ShWall {
				a = g.D + math.Pi/2
			}
			ux := mapa.Pol(a, 1)
			x, y := d.Dot(ux), -d.X*ux.Y+d.Y*ux.X
			lo := 0.0
			if s.Full {
				lo = -s.Len
			}
			hi := s.Len
			if s.Sh == content.ShWall {
				lo, hi = -s.Len/2, s.Len/2
			}
			if x >= lo-r && x <= hi+r && math.Abs(y) <= s.W/2+r {
				return true
			}
		}
	}
	return false
}
