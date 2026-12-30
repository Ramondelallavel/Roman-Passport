package content

import (
	"bytes"
	"encoding/json"
	"fmt"
	"math"
)

// Clases de paso. Cada habilidad o ataque es una lista de pasos.
type StepKind uint8

const (
	KHit StepKind = iota
	KProj
	KZone
	KTrap
	KBeam
	KDash
	KLeap
	KBlink
	KBuff
	KHeal
	KShield
	KSummon
	KTaunt
	KRes
	KStatus
	KStatusRand
	KCdr
	KCostHP
	KParry
	KChain
	KChainDash
	KDeathmark
	KCleanse
	KRevive
	KSteal
	KRecast
	KTri
	KHalf
	KDie
	KMech
	KSay
)

var kindNames = map[string]StepKind{
	"hit": KHit, "proj": KProj, "zone": KZone, "trap": KTrap, "beam": KBeam, "dash": KDash, "leap": KLeap, "blink": KBlink, "buff": KBuff, "heal": KHeal,
	"shield": KShield, "summon": KSummon, "taunt": KTaunt, "res": KRes, "status": KStatus, "status_rand": KStatusRand, "cdr": KCdr, "cost_hp": KCostHP,
	"parry": KParry, "chain": KChain, "chain_dash": KChainDash, "deathmark": KDeathmark, "cleanse": KCleanse, "revive": KRevive, "steal": KSteal,
	"recast": KRecast, "tri": KTri, "half": KHalf, "die": KDie, "mech": KMech, "say": KSay,
}

// Formas de área.
type Shape uint8

const (
	ShCircle Shape = iota
	ShArc
	ShLine
	ShRing
	ShCross
	ShWall
)

var shapeNames = map[string]Shape{"": ShCircle, "circle": ShCircle, "arc": ShArc, "line": ShLine, "ring": ShRing, "cross": ShCross, "wall": ShWall}

// Origen de un paso.
type Origin uint8

const (
	OSelf Origin = iota
	OAim
	OTarget
	ORandom
	OOrigin
	OVictim
	OImpact
	OPath
)

var originNames = map[string]Origin{"": OSelf, "self": OSelf, "aim": OAim, "target": OTarget, "random": ORandom, "origin": OOrigin, "victim": OVictim, "impact": OImpact, "path": OPath}

// Destinatarios de curas, escudos y mejoras.
type Target uint8

const (
	ToSelf Target = iota
	ToAllies
	ToLowest
)

var targetNames = map[string]Target{"": ToSelf, "self": ToSelf, "allies": ToAllies, "lowest": ToLowest}

// Tipos de puntería.
type Aim uint8

const (
	AimDir Aim = iota
	AimSelf
	AimTarget
	AimPoint
)

var aimNames = map[string]Aim{"dir": AimDir, "self": AimSelf, "target": AimTarget, "point": AimPoint}

// StApply aplica un estado con probabilidad P.
type StApply struct {
	St  *Status
	Dur float64
	P   float64
	N   int
}

// AuraDef es la mejora que una zona concede a los aliados.
type AuraDef struct {
	ID, Name string
	St       *Status
	Mods     []Mod
	Dur      float64
}

// Step es un paso ya compilado.
type Step struct {
	K                                                                              StepKind
	Sh                                                                             Shape
	O                                                                              Origin
	To                                                                             Target
	El                                                                             Elem
	HasEl                                                                          bool
	At, C, R, R2, Ang, Len, W, Off, Off2, Rot, Jit                                 float64
	Every, Dur, Dist, Spd, Rng, HP, V, Tick, Kb, Pull, Home, Leech                 float64
	HealHit, HealKill, Back, ExecPct, ExecMul, Ex, Scale, Echo, Turn               float64
	MvSpd, Spend, Corpse, Heal, Pw, Explode, Empower, Brk                          float64
	Rep, N, Cap, Pierce, Max, Split, Dmin, Dmax                                    int
	DirBack, Inv, Re, Unstop, Once, Free, Block, Full, Rnd, Mark, Ret              bool
	ResetKill, Hide, All, AlwaysBack, NoUlt, Behind, Other, Tele, TeleSet, FolSelf bool
	Away, Burn, Rev                                                                bool
	St                                                                             []StApply
	Mods                                                                           []Mod
	OnHit                                                                          []StApply
	BasicAdd, Do, ExSteps, OnImpact, OnPath                                        []*Step
	Burst                                                                          *Step
	Aura                                                                           *AuraDef
	BSt                                                                            *Status // estado de un paso buff/status
	Rand                                                                           []*Status
	Vs                                                                             map[string]float64
	VsEl                                                                           Elem
	HasVsEl                                                                        bool
	ID, Name, U, Form, Txt, Sty, Pat, M, Alt, ResetCd                              string
	Pr                                                                             map[string]float64
	BuffSt                                                                         *Status
}

// P devuelve un parámetro numérico de mecánica con valor por defecto.
func (s *Step) P(k string, def float64) float64 {
	if v, ok := s.Pr[k]; ok {
		return v
	}
	return def
}

type rawSt struct {
	ID  string  `json:"id"`
	Dur float64 `json:"dur"`
	P   float64 `json:"p"`
	N   int     `json:"n"`
	K   string  `json:"k"`
}

type rawAura struct {
	ID   string             `json:"id"`
	Name string             `json:"name"`
	Mods map[string]float64 `json:"mods"`
	Dur  float64            `json:"dur"`
}

type rawStep struct {
	K         string             `json:"k"`
	Sh        string             `json:"sh"`
	O         string             `json:"o"`
	To        string             `json:"to"`
	El        string             `json:"el"`
	At        float64            `json:"at"`
	C         float64            `json:"c"`
	R         float64            `json:"r"`
	R2        float64            `json:"r2"`
	Ang       float64            `json:"ang"`
	Len       float64            `json:"len"`
	W         float64            `json:"w"`
	Off       float64            `json:"off"`
	Off2      float64            `json:"off2"`
	Rot       float64            `json:"rot"`
	Jit       float64            `json:"jit"`
	Every     float64            `json:"every"`
	Dur       float64            `json:"dur"`
	Dist      float64            `json:"dist"`
	Spd       float64            `json:"spd"`
	Rng       float64            `json:"rng"`
	HP        float64            `json:"hp"`
	V         float64            `json:"v"`
	Tick      float64            `json:"tick"`
	Kb        float64            `json:"kb"`
	Pull      float64            `json:"pull"`
	Home      float64            `json:"home"`
	Leech     float64            `json:"leech"`
	HealHit   float64            `json:"healhit"`
	HealKill  float64            `json:"healkill"`
	Back      float64            `json:"back"`
	Exec      []float64          `json:"exec"`
	Ex        json.RawMessage    `json:"ex"`
	Scale     float64            `json:"scale"`
	Echo      float64            `json:"echo"`
	Turn      float64            `json:"turn"`
	MvSpd     float64            `json:"mvspd"`
	Spend     float64            `json:"spend"`
	Corpse    float64            `json:"corpse"`
	Heal      float64            `json:"heal"`
	Pw        float64            `json:"pw"`
	Brk       float64            `json:"brk"`
	Rep       int                `json:"rep"`
	N         int                `json:"n"`
	Cap       int                `json:"cap"`
	Pierce    int                `json:"pierce"`
	Max       int                `json:"max"`
	Split     int                `json:"split"`
	Dmin      int                `json:"dmin"`
	Dmax      *int               `json:"dmax"`
	Dir       string             `json:"dir"`
	Tgt       string             `json:"tgt"`
	Fol       string             `json:"fol"`
	Inv       bool               `json:"inv"`
	Re        bool               `json:"re"`
	Unstop    bool               `json:"unstop"`
	Once      bool               `json:"once"`
	Free      bool               `json:"free"`
	Block     bool               `json:"block"`
	Full      bool               `json:"full"`
	Rnd       bool               `json:"rnd"`
	Mark      bool               `json:"mark"`
	Ret       bool               `json:"ret"`
	ResetKill bool               `json:"resetkill"`
	Hide      bool               `json:"hide"`
	All       bool               `json:"all"`
	NoUlt     bool               `json:"noult"`
	Other     bool               `json:"other"`
	Tele      *bool              `json:"tele"`
	St        []rawSt            `json:"st"`
	Mods      map[string]float64 `json:"mods"`
	OnHit     []rawSt            `json:"onhit"`
	BasicAdd  []rawStep          `json:"basicadd"`
	Do        []rawStep          `json:"do"`
	Burst     *rawStep           `json:"burst"`
	Aura      *rawAura           `json:"aura"`
	ID        string             `json:"id"`
	IDs       []string           `json:"ids"`
	Vs        json.RawMessage    `json:"vs"`
	Name      string             `json:"name"`
	U         string             `json:"u"`
	Form      string             `json:"form"`
	Txt       string             `json:"txt"`
	Sty       string             `json:"sty"`
	Pat       string             `json:"pat"`
	M         string             `json:"m"`
	Alt       string             `json:"alt"`
	Buff      string             `json:"buff"`
	Pr        map[string]any     `json:"pr"`
}

func strict(b []byte, v any) error {
	d := json.NewDecoder(bytes.NewReader(b))
	d.DisallowUnknownFields()
	return d.Decode(v)
}

type comp struct {
	st   map[string]*Status
	errs []error
}

func (c *comp) fail(f string, a ...any) { c.errs = append(c.errs, fmt.Errorf(f, a...)) }

func (c *comp) sts(raw []rawSt, where string) []StApply {
	var out []StApply
	for _, r := range raw {
		s := c.st[r.ID]
		if s == nil {
			c.fail("%s: estado %q", where, r.ID)
			continue
		}
		a := StApply{St: s, Dur: r.Dur, P: r.P, N: r.N}
		if a.Dur == 0 {
			a.Dur = s.Dur
		}
		if a.P == 0 {
			a.P = 1
		}
		if a.N == 0 {
			a.N = 1
		}
		out = append(out, a)
	}
	return out
}

func (c *comp) steps(raw []rawStep, where string) []*Step {
	out := make([]*Step, 0, len(raw))
	for i := range raw {
		if s := c.step(&raw[i], where); s != nil {
			out = append(out, s)
		}
	}
	// Los pasos con origen «impact» cuelgan de los proyectiles y los de «path» de las embestidas.
	var keep, imp, path []*Step
	for _, s := range out {
		switch s.O {
		case OImpact:
			imp = append(imp, s)
		case OPath:
			path = append(path, s)
		default:
			keep = append(keep, s)
		}
	}
	for _, s := range keep {
		if s.K == KProj {
			s.OnImpact = append(s.OnImpact, imp...)
		}
		if s.K == KDash || s.K == KChainDash {
			s.OnPath = append(s.OnPath, path...)
		}
	}
	return append(keep, dangling(keep, imp, path)...)
}

// dangling conserva los pasos impact/path sin portador (los recoge ApplyMods al fusionar).
func dangling(keep, imp, path []*Step) []*Step {
	hasP, hasD := false, false
	for _, s := range keep {
		hasP = hasP || s.K == KProj
		hasD = hasD || s.K == KDash || s.K == KChainDash
	}
	var out []*Step
	if !hasP {
		out = append(out, imp...)
	}
	if !hasD {
		out = append(out, path...)
	}
	return out
}

func (c *comp) step(r *rawStep, where string) *Step {
	k, ok := kindNames[r.K]
	if !ok {
		c.fail("%s: paso %q", where, r.K)
		return nil
	}
	sh, ok1 := shapeNames[r.Sh]
	o, ok2 := originNames[r.O]
	to, ok3 := targetNames[r.To]
	el, e4 := elemOf(r.El)
	if !ok1 || !ok2 || !ok3 || e4 != nil {
		c.fail("%s: forma/origen/destino/elemento no válido (%q %q %q %q)", where, r.Sh, r.O, r.To, r.El)
	}
	s := &Step{K: k, Sh: sh, O: o, To: to, El: el, HasEl: r.El != "", At: r.At, C: r.C, R: r.R, R2: r.R2, Ang: r.Ang, Len: r.Len, W: r.W, Off: r.Off, Off2: r.Off2, Rot: r.Rot, Jit: r.Jit,
		Every: r.Every, Dur: r.Dur, Dist: r.Dist, Spd: r.Spd, Rng: r.Rng, HP: r.HP, V: r.V, Tick: r.Tick, Kb: r.Kb, Pull: r.Pull, Home: r.Home, Leech: r.Leech, HealHit: r.HealHit,
		HealKill: r.HealKill, Back: r.Back, Scale: r.Scale, Echo: r.Echo, Turn: r.Turn, MvSpd: r.MvSpd, Spend: r.Spend, Corpse: r.Corpse, Heal: r.Heal, Pw: r.Pw, Brk: r.Brk,
		Rep: r.Rep, N: r.N, Cap: r.Cap, Pierce: r.Pierce, Max: r.Max, Split: r.Split, Dmin: r.Dmin, Dmax: 99, Inv: r.Inv, Re: r.Re, Unstop: r.Unstop, Once: r.Once, Free: r.Free,
		Block: r.Block, Full: r.Full, Rnd: r.Rnd, Mark: r.Mark, Ret: r.Ret, ResetKill: r.ResetKill, Hide: r.Hide, All: r.All, NoUlt: r.NoUlt, Other: r.Other, ID: r.ID, Name: r.Name,
		U: r.U, Form: r.Form, Txt: r.Txt, Sty: r.Sty, Pat: r.Pat, M: r.M, Alt: r.Alt, Empower: 1}
	if r.Dmax != nil {
		s.Dmax = *r.Dmax
	}
	if s.Rep < 1 {
		s.Rep = 1
	}
	if r.Tele != nil {
		s.Tele, s.TeleSet = *r.Tele, true
	}
	switch r.Dir {
	case "":
	case "back":
		s.DirBack = true
	default:
		c.fail("%s: dir %q", where, r.Dir)
	}
	switch r.Tgt {
	case "":
	case "behind":
		s.Behind = true
	case "away":
		s.Away = true
	default:
		c.fail("%s: tgt %q", where, r.Tgt)
	}
	switch r.Fol {
	case "":
	case "self":
		s.FolSelf = true
	default:
		c.fail("%s: fol %q", where, r.Fol)
	}
	if len(r.Exec) == 2 {
		s.ExecPct, s.ExecMul = r.Exec[0], r.Exec[1]
	} else if len(r.Exec) != 0 {
		c.fail("%s: exec", where)
	}
	if len(r.Ex) > 0 {
		if r.Ex[0] == '[' {
			var sub []rawStep
			if err := strict(r.Ex, &sub); err != nil {
				c.fail("%s: ex: %v", where, err)
			}
			s.ExSteps = c.steps(sub, where+"/ex")
		} else if err := json.Unmarshal(r.Ex, &s.Ex); err != nil {
			c.fail("%s: ex: %v", where, err)
		}
	}
	if len(r.Vs) > 0 {
		if r.Vs[0] == '{' {
			if err := json.Unmarshal(r.Vs, &s.Vs); err != nil {
				c.fail("%s: vs: %v", where, err)
			}
		} else {
			var e string
			_ = json.Unmarshal(r.Vs, &e)
			ve, err := elemOf(e)
			if err != nil {
				c.fail("%s: vs: %v", where, err)
			}
			s.VsEl, s.HasVsEl = ve, true
		}
	}
	var err error
	if s.Mods, err = compMods(r.Mods); err != nil {
		c.fail("%s: %v", where, err)
	}
	s.St = c.sts(r.St, where)
	s.OnHit = c.sts(r.OnHit, where)
	s.BasicAdd = c.steps(r.BasicAdd, where+"/basicadd")
	s.Do = c.steps(r.Do, where+"/do")
	if r.Burst != nil {
		s.Burst = c.step(r.Burst, where+"/burst")
	}
	if r.Aura != nil {
		a := &AuraDef{ID: r.Aura.ID, Name: r.Aura.Name, Dur: r.Aura.Dur, St: c.st[r.Aura.ID]}
		if a.Mods, err = compMods(r.Aura.Mods); err != nil {
			c.fail("%s: aura: %v", where, err)
		}
		if a.St == nil && len(a.Mods) == 0 {
			c.fail("%s: aura vacía %q", where, a.ID)
		}
		s.Aura = a
	}
	for _, id := range r.IDs {
		if x := c.st[id]; x != nil {
			s.Rand = append(s.Rand, x)
		} else {
			c.fail("%s: estado %q", where, id)
		}
	}
	if r.Buff != "" {
		if s.BuffSt = c.st[r.Buff]; s.BuffSt == nil {
			c.fail("%s: buff %q", where, r.Buff)
		}
	}
	if len(r.Pr) > 0 {
		s.Pr = map[string]float64{}
		for k, v := range r.Pr {
			switch x := v.(type) {
			case float64:
				s.Pr[k] = x
			case bool:
				if x {
					s.Pr[k] = 1
				}
			default:
				c.fail("%s: parámetro %s", where, k)
			}
		}
	}
	switch k {
	case KBuff:
		s.BSt = c.st[r.ID]
		if s.BSt == nil && r.ID == "" {
			c.fail("%s: buff sin id", where)
		}
		if s.BSt != nil && s.Dur == 0 {
			s.Dur = s.BSt.Dur
		}
	case KStatus:
		if s.BSt = c.st[r.ID]; s.BSt == nil {
			c.fail("%s: estado %q", where, r.ID)
		} else if s.Dur == 0 {
			s.Dur = s.BSt.Dur
		}
	case KZone:
		if s.Tick == 0 {
			s.Tick = 0.5
		}
	case KBeam:
		if s.Tick == 0 {
			s.Tick = 0.2
		}
	case KProj:
		if s.N == 0 {
			s.N = 1
		}
	case KMech:
		if !mechNames[r.M] {
			c.fail("%s: mecánica %q", where, r.M)
		}
	}
	if s.N == 0 {
		s.N = 1
	}
	return s
}

var mechNames = map[string]bool{"runes": true, "stack": true, "spread": true, "tether": true, "prison": true, "pillars": true, "orbs": true, "polarity": true, "safe": true, "interrupt": true,
	"chase": true, "bomb": true, "rotate": true, "wall": true, "gaze": true, "hide": true, "adds": true, "arena": true, "bullets": true, "floor": true, "drag": true, "mirror": true,
	"grab": true, "dark": true, "multidash": true, "focus": true, "link": true}

func (s *Step) clone() *Step {
	n := *s
	cl := func(v []*Step) []*Step {
		if v == nil {
			return nil
		}
		o := make([]*Step, len(v))
		for i := range v {
			o[i] = v[i].clone()
		}
		return o
	}
	n.BasicAdd, n.Do, n.ExSteps, n.OnImpact, n.OnPath = cl(s.BasicAdd), cl(s.Do), cl(s.ExSteps), cl(s.OnImpact), cl(s.OnPath)
	if s.Burst != nil {
		n.Burst = s.Burst.clone()
	}
	n.St = append([]StApply(nil), s.St...)
	n.OnHit = append([]StApply(nil), s.OnHit...)
	n.Mods = append([]Mod(nil), s.Mods...)
	if s.Aura != nil {
		a := *s.Aura
		a.Mods = append([]Mod(nil), s.Aura.Mods...)
		n.Aura = &a
	}
	return &n
}

// each recorre el paso y sus subpasos.
func (s *Step) each(f func(*Step)) {
	f(s)
	for _, l := range [][]*Step{s.BasicAdd, s.Do, s.ExSteps, s.OnImpact, s.OnPath} {
		for _, x := range l {
			x.each(f)
		}
	}
	if s.Burst != nil {
		s.Burst.each(f)
	}
}

// harms indica si el paso daña o aplica estados a enemigos.
func (s *Step) harms() bool {
	switch s.K {
	case KHit, KProj, KBeam, KChain, KChainDash, KDash:
		return s.C > 0 || len(s.St) > 0
	case KZone:
		return s.C > 0 || len(s.St) > 0
	}
	return false
}

// Md es un modificador de habilidad (aumentos, talentos y poderes).
type Md struct {
	P                                                                  string
	Mul, Add                                                           float64
	HasMul                                                             bool
	El                                                                 Elem
	HasEl                                                              bool
	St                                                                 []StApply
	Steps                                                              []*Step
	Pull, HealKill, HealHit, Leech, Explode, Empower, Every, Jit, Ang2 float64
	Max                                                                int
	Back, Ret                                                          bool
	ModBuff                                                            []Mod
	OnHit                                                              []StApply
	ResetCd                                                            string
}

type rawMd struct {
	P        string             `json:"p"`
	Mul      *float64           `json:"mul"`
	Add      json.RawMessage    `json:"add"`
	El       string             `json:"el"`
	St       []rawSt            `json:"st"`
	Pull     float64            `json:"pull"`
	Txt      string             `json:"txt"`
	HealKill float64            `json:"healkill"`
	HealHit  float64            `json:"healhit"`
	Leech    float64            `json:"leech"`
	Explode  float64            `json:"explode"`
	Empower  float64            `json:"empower"`
	Every    float64            `json:"every"`
	Jit      float64            `json:"jit"`
	Ang      float64            `json:"ang"`
	Max      int                `json:"max"`
	Back     bool               `json:"back"`
	Ret      bool               `json:"ret"`
	ModBuff  map[string]float64 `json:"modbuff"`
	OnHit    []rawSt            `json:"onhit"`
	ResetCd  string             `json:"resetcd"`
}

var mdParams = map[string]bool{"c": true, "r": true, "brk": true, "dur": true, "hp": true, "rep": true, "n": true, "charges": true, "cost": true, "cd": true, "exec": true, "rng": true, "pw": true}

func (c *comp) mds(raw []rawMd, where string) []Md {
	var out []Md
	for _, r := range raw {
		m := Md{P: r.P, Pull: r.Pull, HealKill: r.HealKill, HealHit: r.HealHit, Leech: r.Leech, Explode: r.Explode, Empower: r.Empower, Every: r.Every, Jit: r.Jit, Ang2: r.Ang, Max: r.Max, Back: r.Back, Ret: r.Ret, ResetCd: r.ResetCd}
		if r.P != "" && !mdParams[r.P] {
			c.fail("%s: parámetro %q", where, r.P)
		}
		if r.Mul != nil {
			m.Mul, m.HasMul = *r.Mul, true
		}
		if len(r.Add) > 0 {
			if r.Add[0] == '[' {
				var st []rawStep
				if err := strict(r.Add, &st); err != nil {
					c.fail("%s: add: %v", where, err)
				}
				for i := range st {
					if s := c.step(&st[i], where+"/add"); s != nil {
						m.Steps = append(m.Steps, s)
					}
				}
			} else if err := json.Unmarshal(r.Add, &m.Add); err != nil {
				c.fail("%s: add: %v", where, err)
			}
		}
		if r.El != "" {
			e, err := elemOf(r.El)
			if err != nil {
				c.fail("%s: %v", where, err)
			}
			m.El, m.HasEl = e, true
		}
		m.St = c.sts(r.St, where)
		m.OnHit = c.sts(r.OnHit, where)
		var err error
		if m.ModBuff, err = compMods(r.ModBuff); err != nil {
			c.fail("%s: %v", where, err)
		}
		out = append(out, m)
	}
	return out
}

// Action es una habilidad de jugador o un ataque de enemigo ya compilado.
type Action struct {
	ID, Name, Desc, Anim, Fx, Use, Warn, Key string
	Aim                                      Aim
	CD, Cost, Cast, Rec, Rng, Min, Mv, Ch    float64
	Lvl, W, Charges                          int
	Ult, Tele                                bool
	Steps                                    []*Step
}

type rawAction struct {
	ID    string          `json:"id"`
	Name  string          `json:"name"`
	Desc  string          `json:"desc"`
	Anim  string          `json:"anim"`
	Fx    string          `json:"fx"`
	Aim   string          `json:"aim"`
	CD    float64         `json:"cd"`
	Cost  float64         `json:"cost"`
	Cast  float64         `json:"cast"`
	Rec   float64         `json:"rec"`
	Rng   float64         `json:"rng"`
	Min   float64         `json:"min"`
	Mv    float64         `json:"mv"`
	Ch    float64         `json:"ch"`
	Lvl   int             `json:"lvl"`
	W     int             `json:"w"`
	Ult   bool            `json:"ult"`
	Tele  bool            `json:"tele"`
	Use   string          `json:"use"`
	Warn  string          `json:"warn"`
	K     string          `json:"k"`
	Steps []rawStep       `json:"steps"`
	Aug   json.RawMessage `json:"aug"`
}

func (c *comp) action(r *rawAction) *Action {
	aim, ok := aimNames[r.Aim]
	if !ok {
		c.fail("%s: puntería %q", r.ID, r.Aim)
	}
	switch r.Use {
	case "", "ally_hurt", "self_hurt", "allies":
	default:
		c.fail("%s: use %q", r.ID, r.Use)
	}
	return &Action{ID: r.ID, Name: r.Name, Desc: r.Desc, Anim: r.Anim, Fx: r.Fx, Use: r.Use, Warn: r.Warn, Key: r.K, Aim: aim, CD: r.CD, Cost: r.Cost, Cast: r.Cast, Rec: r.Rec, Rng: r.Rng,
		Min: r.Min, Mv: r.Mv, Ch: r.Ch, Lvl: r.Lvl, W: r.W, Charges: 1, Ult: r.Ult, Tele: r.Tele, Steps: c.steps(r.Steps, r.ID)}
}

// Clone copia la acción en profundidad.
func (a *Action) Clone() *Action {
	n := *a
	n.Steps = make([]*Step, len(a.Steps))
	for i := range a.Steps {
		n.Steps[i] = a.Steps[i].clone()
	}
	return &n
}

// Each recorre todos los pasos de la acción, incluidos los anidados.
func (a *Action) Each(f func(*Step)) {
	for _, s := range a.Steps {
		s.each(f)
	}
}

// Apply aplica modificadores sobre una acción clonada.
func (a *Action) Apply(ms []Md) {
	for i := range ms {
		a.apply(&ms[i])
	}
}

func (a *Action) apply(m *Md) {
	mul := func(v *float64) {
		if m.HasMul {
			*v *= m.Mul
		}
		*v += m.Add
	}
	switch m.P {
	case "cd":
		mul(&a.CD)
	case "cost":
		mul(&a.Cost)
	case "charges":
		a.Charges += int(m.Add)
	case "c", "r", "brk", "hp", "exec", "rng", "pw":
		a.Each(func(s *Step) {
			switch m.P {
			case "c":
				if s.C > 0 {
					mul(&s.C)
				}
			case "r":
				for _, p := range []*float64{&s.R, &s.R2, &s.Ex, &s.Len, &s.W} {
					if *p > 0 && (s.K != KDash || p != &s.Len) {
						mul(p)
					}
				}
			case "brk":
				if s.Brk > 0 {
					mul(&s.Brk)
				}
			case "hp":
				for _, p := range []*float64{&s.HP, &s.Heal} {
					if *p > 0 {
						mul(p)
					}
				}
			case "exec":
				if s.ExecPct > 0 {
					mul(&s.ExecPct)
				}
			case "rng":
				if s.Rng > 0 {
					mul(&s.Rng)
				}
				if s.K == KHit && s.Len > 0 {
					mul(&s.Len)
				}
			case "pw":
				if s.Pw > 0 {
					mul(&s.Pw)
				}
			}
		})
		if m.P == "rng" {
			mul(&a.Rng)
		}
	case "dur":
		old := a.Ch
		if a.Ch > 0 {
			mul(&a.Ch)
		}
		a.Each(func(s *Step) {
			if s.Dur > 0 {
				mul(&s.Dur)
			}
			for i := range s.St {
				mul(&s.St[i].Dur)
			}
		})
		// Un canal con golpes repetidos también gana repeticiones.
		if old > 0 && a.Ch > old {
			for _, s := range a.Steps {
				if s.K == KHit && s.Rep > 1 && s.Every > 0 {
					s.Rep += int(math.Round((a.Ch - old) / s.Every))
				}
			}
		}
	case "rep":
		ext := 0.0
		for _, s := range a.Steps {
			if s.C > 0 && (s.K == KHit || s.K == KProj || s.K == KZone) {
				if s.K == KZone && s.Rep == 1 && len(a.Steps) > 1 {
					continue
				}
				s.Rep += int(m.Add)
				if s.Every > 0 && a.Ch > 0 {
					ext = math.Max(ext, m.Add*s.Every)
				}
				if s.Every == 0 {
					s.Every = 0.5
				}
			}
		}
		if ext > 0 {
			for _, s := range a.Steps {
				if s.K == KBuff && s.Dur == a.Ch {
					s.Dur += ext
				}
			}
			a.Ch += ext
		}
	case "n":
		for _, s := range a.Steps {
			switch s.K {
			case KProj, KSummon, KChain, KChainDash:
				s.N += int(m.Add)
				if s.K == KSummon && s.Max > 0 && s.N > s.Max {
					s.Max = s.N
				}
			}
		}
	}
	if m.HasEl {
		a.Each(func(s *Step) {
			if s.harms() {
				s.El, s.HasEl = m.El, true
			}
		})
	}
	if len(m.St) > 0 {
		any := false
		a.Each(func(s *Step) {
			if s.harms() || s.K == KDeathmark {
				s.St = append(s.St, m.St...)
				any = true
			}
		})
		if !any {
			for _, s := range a.Steps {
				if s.K == KStatus || s.K == KTaunt || s.K == KZone {
					s.St = append(s.St, m.St...)
				}
			}
		}
	}
	for _, s := range a.Steps {
		if m.Pull != 0 && (s.K == KHit || s.K == KZone) {
			s.Pull = m.Pull
		}
		if m.HealKill != 0 && s.C > 0 {
			s.HealKill = m.HealKill
		}
		if m.HealHit != 0 && s.C > 0 {
			s.HealHit = m.HealHit
		}
		if m.Leech != 0 && s.C > 0 {
			s.Leech = m.Leech
		}
		if m.Explode != 0 && s.K == KDeathmark {
			s.Explode = m.Explode
		}
		if m.Empower != 0 && s.K == KSummon {
			s.Empower = m.Empower
		}
		if m.Every != 0 && (s.K == KHit || s.K == KProj) && s.Rep > 1 {
			s.Every = m.Every
		}
		if m.Jit != 0 && s.K == KHit {
			s.Jit = m.Jit
		}
		if m.Ang2 != 0 && (s.K == KProj || (s.K == KHit && s.Sh == ShArc)) {
			s.Ang = m.Ang2
		}
		if m.Max != 0 && s.K == KSummon {
			s.Max = m.Max
		}
		if m.Back && s.C > 0 {
			s.AlwaysBack = true // siempre cuenta como golpe por la espalda
		}
		if m.Ret && s.K == KProj {
			s.Ret = true
		}
		if m.ResetCd != "" && s.C > 0 {
			s.ResetCd = m.ResetCd
		}
	}
	if len(m.ModBuff) > 0 {
		for _, s := range a.Steps {
			if s.K == KBuff && len(s.Mods) > 0 {
				s.Mods = mergeMods(s.Mods, m.ModBuff)
				break
			}
			if s.K == KZone && s.Aura != nil {
				s.Aura.Mods = mergeMods(s.Aura.Mods, m.ModBuff)
				break
			}
		}
	}
	if len(m.OnHit) > 0 {
		for _, s := range a.Steps {
			if s.K == KBuff {
				s.OnHit = append(s.OnHit, m.OnHit...)
				break
			}
		}
	}
	for _, x := range m.Steps {
		x = x.clone()
		switch x.O {
		case OImpact:
			a.eachTop(KProj, func(s *Step) { s.OnImpact = append(s.OnImpact, x) })
		case OPath:
			a.eachTop(KDash, func(s *Step) { s.OnPath = append(s.OnPath, x) })
		default:
			a.Steps = append(a.Steps, x)
		}
	}
}

func (a *Action) eachTop(k StepKind, f func(*Step)) {
	for _, s := range a.Steps {
		if s.K == k {
			f(s)
		}
	}
}

func mergeMods(a, b []Mod) []Mod {
	out := append([]Mod(nil), a...)
next:
	for _, m := range b {
		for i := range out {
			if out[i].S == m.S {
				out[i].V += m.V
				continue next
			}
		}
		out = append(out, m)
	}
	return out
}
