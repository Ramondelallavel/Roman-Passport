// Package content carga, valida y compila los datos del juego.
package content

import (
	"embed"
	"encoding/json"
	"errors"
	"fmt"
	"sort"
	"strings"
	"sync"
)

//go:embed data/*.json
var files embed.FS

// DotDef describe el daño o la curación periódica de un estado.
type DotDef struct {
	El string  `json:"el"`
	C  float64 `json:"c"`
}

// Status es un estado alterado (ventaja o desventaja).
type Status struct {
	ID    string             `json:"id"`
	Name  string             `json:"name"`
	Desc  string             `json:"desc"`
	Bad   bool               `json:"bad"`
	Max   int                `json:"max"`
	Dur   float64            `json:"dur"`
	Color string             `json:"color"`
	RMods map[string]float64 `json:"mods"`
	RDot  *DotDef            `json:"dot"`
	Hot   *struct {
		HP float64 `json:"hp"`
	} `json:"hot"`
	Conv *struct {
		At  int     `json:"at"`
		To  string  `json:"to"`
		Dur float64 `json:"dur"`
	} `json:"conv"`
	Stun    bool `json:"stun"`
	CC      bool `json:"cc"`
	Root    bool `json:"root"`
	Silence bool `json:"silence"`
	Fear    bool `json:"fear"`
	Taunt   bool `json:"taunt"`
	Stealth bool `json:"stealth"`
	Invul   bool `json:"invul"`
	Unstop  bool `json:"unstop"`

	Idx    int     `json:"-"`
	Mods   []Mod   `json:"-"`
	DotEl  Elem    `json:"-"`
	DotC   float64 `json:"-"`
	HotHP  float64 `json:"-"`
	ConvTo *Status `json:"-"`
}

// Trigger es un efecto que se dispara con un suceso de combate.
type Trigger struct {
	Ev, EvArg string
	P, ICD, N float64
	Cond      string
	Stack     int
	Mods      []Mod
	Do        []*Step
}

type rawTrig struct {
	Ev    string             `json:"ev"`
	P     float64            `json:"p"`
	ICD   float64            `json:"icd"`
	N     float64            `json:"n"`
	Cond  string             `json:"cond"`
	Stack int                `json:"stack"`
	Mods  map[string]float64 `json:"mods"`
	Do    []rawStep          `json:"do"`
}

var evNames = map[string]bool{"golpe": true, "golpe_n": true, "golpe_multi": true, "critico": true, "critico_n": true, "muerte": true, "muerte_n": true, "habilidad": true, "habilidad_n": true,
	"definitiva": true, "basico": true, "remate": true, "esquiva": true, "tras_esquivar": true, "bloqueo": true, "herido": true, "golpe_grande": true, "vida_baja": true, "letal": true, "pasivo": true,
	"curar": true, "sigilo_fin": true, "aliado_bajo": true, "tras_mover": true, "quieto": true, "quiebre": true, "ciclo": true, "intervalo": true, "sin_dano": true, "primer_golpe": true,
	"aplica": true, "estado_max": true, "invocacion_muere": true, "muerte_propia": true}

var condNames = map[string]bool{"": true, "vida<50": true, "vida<40": true, "vida>60": true, "quieto": true, "aliado<8": true, "aliado<6": true, "recurso>70": true, "recurso>60": true, "recurso>80": true,
	"invocacion": true, "forma": true, "solo_uno": true, "cerca": true, "cerca:sangrado": true, "distancia": true, "ciclo:sol": true, "oro": true, "objetivo:congelado": true, "objetivo:control": true,
	"objetivo:maldicion": true, "objetivo:veneno": true, "objetivo:elite": true, "objetivo:jefe": true, "objetivo:vida<30": true, "objetivo:vida<40": true, "lejos>8": true}

func (c *comp) trigs(raw json.RawMessage, where string) []Trigger {
	if len(raw) == 0 || string(raw) == "null" {
		return nil
	}
	var rs []rawTrig
	if raw[0] == '{' {
		rs = make([]rawTrig, 1)
		if err := strict(raw, &rs[0]); err != nil {
			c.fail("%s: on: %v", where, err)
		}
	} else if err := strict(raw, &rs); err != nil {
		c.fail("%s: on: %v", where, err)
	}
	var out []Trigger
	for _, r := range rs {
		t := Trigger{P: r.P, ICD: r.ICD, N: r.N, Cond: r.Cond, Stack: r.Stack, Do: c.steps(r.Do, where+"/on")}
		t.Ev, t.EvArg, _ = strings.Cut(r.Ev, ":")
		if !evNames[t.Ev] {
			c.fail("%s: suceso %q", where, r.Ev)
		}
		if t.EvArg != "" && c.st[t.EvArg] == nil {
			c.fail("%s: suceso %q", where, r.Ev)
		}
		if !condNames[r.Cond] {
			c.fail("%s: condición %q", where, r.Cond)
		}
		if t.P == 0 {
			t.P = 1
		}
		var err error
		if t.Mods, err = compMods(r.Mods); err != nil {
			c.fail("%s: %v", where, err)
		}
		out = append(out, t)
	}
	return out
}

// Resource es el recurso de combate de una clase.
type Resource struct {
	ID    string  `json:"id"`
	Name  string  `json:"name"`
	Max   float64 `json:"max"`
	Start float64 `json:"start"`
	Regen float64 `json:"regen"`
	Hit   float64 `json:"hit"`
	Hurt  float64 `json:"hurt"`
	Block float64 `json:"block"`
	Kill  float64 `json:"kill"`
	Color string  `json:"color"`
}

// Augment es una mejora elegible de habilidad (rango 5).
type Augment struct {
	Name string
	Md   []Md
}

// Skill es una habilidad de clase con sus dos aumentos.
type Skill struct {
	*Action
	Class string
	Augs  []Augment
}

// Node es un talento.
type Node struct {
	Name  string
	Max   int
	Mods  []Mod
	On    []Trigger
	Sk    []string
	Md    []Md
	Tier  int
	NeedP int // puntos invertidos en la rama para desbloquearlo
}

// Branch es una rama de talentos.
type Branch struct {
	Name  string
	Nodes []*Node
}

// UnlockReq es un requisito para desbloquear una clase.
type UnlockReq struct {
	Boss     string   `json:"boss"`
	Diff     int      `json:"diff"`
	Level    int      `json:"level"`
	Secrets  int      `json:"secrets"`
	Regions  []string `json:"regions"`
	Prestige int      `json:"prestige"`
	Stat     string   `json:"stat"`
	N        int      `json:"n"`
}

// Class es una clase jugable.
type Class struct {
	ID, Name, Desc, Role, Armor, Off, Body, UnlockTxt string
	Res                                               Resource
	Base, Grow                                        []Mod
	Weapons                                           []string
	Basic                                             []*Action
	Skills                                            []*Skill
	Tree                                              []*Branch
	Unlock                                            []UnlockReq
	Idx                                               int
}

// Pet es una invocación.
type Pet struct {
	ID, Name, Model, Tint, AI string
	Scale, HP, Atk, MS, R     float64
	Taunt                     bool
	AuraHeal, AuraR           float64
	Attacks                   []*Action
}

// Mob es un enemigo.
type Mob struct {
	ID, Name, Reg, Fam, Model, AI, Lore, Tint string
	HP, Atk, MS, R, Pref, Brk, Front, Hid     float64
	XP, Scale, Revive, Life                   float64
	Big, Fly, NoLoot, Sub, Treasure           bool
	Weak                                      [NElem]bool
	Resist                                    [NElem]float64
	Pack                                      [2]int
	HatchU                                    string
	HatchN                                    int
	HatchT                                    float64
	Attacks                                   []*Action
	On                                        []Trigger
	Boss                                      *Boss
}

// Elite es un modificador de élite.
type Elite struct {
	ID, Name, Color string
	El              Elem
	Mods            []Mod
	On              []Trigger
	Scale           float64
}

// Phase es una fase de jefe.
type Phase struct {
	HP        float64
	Name, Say string
	Atk       []*Action
	Enter     []*Step
}

// Boss añade fases a un enemigo.
type Boss struct {
	ID, Name, Title, Kind, Reg, Guide, Lore, Music, Mat string
	Art                                                 string // artículo de los nombres que no lo llevan escrito
	Phases                                              []*Phase
	GoldX                                               float64
	Still, Copy                                         bool
	TwinU                                               string
	TwinNames                                           []string
	TwinRevive                                          float64
	M                                                   *Mob
}

// Content reúne todos los datos del juego.
type Content struct {
	Hash     string
	Files    map[string][]byte
	Statuses map[string]*Status
	StList   []*Status
	Classes  map[string]*Class
	ClassL   []*Class
	Skills   map[string]*Skill
	Pets     map[string]*Pet
	Mobs     map[string]*Mob
	MobL     []*Mob
	Elites   map[string]*Elite
	EliteL   []*Elite
	Bosses   map[string]*Boss
	BossL    []*Boss
	Items
	World
	Quests
	Eco
	Codex
}

var (
	once    sync.Once
	loaded  *Content
	loadErr error
)

// Load devuelve el contenido incrustado (se compila una sola vez).
func Load() (*Content, error) {
	once.Do(func() { loaded, loadErr = build() })
	return loaded, loadErr
}

// MustLoad es Load para pruebas y herramientas.
func MustLoad() *Content {
	c, err := Load()
	if err != nil {
		panic(err)
	}
	return c
}

func (ct *Content) raw(name string, v any) error {
	b, err := files.ReadFile("data/" + name + ".json")
	if err != nil {
		return err
	}
	ct.Files[name] = b
	if v == nil {
		return nil
	}
	if err := strict(b, v); err != nil {
		return fmt.Errorf("%s.json: %w", name, err)
	}
	return nil
}

func build() (*Content, error) {
	ct := &Content{Files: map[string][]byte{}, Statuses: map[string]*Status{}, Classes: map[string]*Class{}, Skills: map[string]*Skill{}, Pets: map[string]*Pet{}, Mobs: map[string]*Mob{},
		Elites: map[string]*Elite{}, Bosses: map[string]*Boss{}}
	var ver struct {
		Version int      `json:"version"`
		Hash    string   `json:"hash"`
		Files   []string `json:"files"`
	}
	if err := ct.raw("version", &ver); err != nil {
		return nil, err
	}
	ct.Hash = ver.Hash
	c := &comp{st: ct.Statuses}
	if err := ct.raw("estados", &ct.StList); err != nil {
		return nil, err
	}
	for i, s := range ct.StList {
		s.Idx = i
		ct.Statuses[s.ID] = s
	}
	for _, s := range ct.StList {
		var err error
		if s.Mods, err = compMods(s.RMods); err != nil {
			c.fail("estado %s: %v", s.ID, err)
		}
		if s.RDot != nil {
			if s.DotEl, err = elemOf(s.RDot.El); err != nil {
				c.fail("estado %s: %v", s.ID, err)
			}
			s.DotC = s.RDot.C
		}
		if s.Hot != nil {
			s.HotHP = s.Hot.HP
		}
		if s.Conv != nil {
			if s.ConvTo = ct.Statuses[s.Conv.To]; s.ConvTo == nil {
				c.fail("estado %s: conversión %q", s.ID, s.Conv.To)
			}
		}
		if s.Max < 1 {
			s.Max = 1
		}
	}
	for _, f := range []func(*comp) error{ct.loadClasses, ct.loadMobs, ct.loadBosses, ct.loadItems, ct.loadWorld, ct.loadQuests, ct.loadEco, ct.loadCodex} {
		if err := f(c); err != nil {
			return nil, err
		}
	}
	ct.checkUnits(c)
	if len(c.errs) > 0 {
		return nil, errors.Join(c.errs...)
	}
	return ct, nil
}

type rawClass struct {
	ID      string             `json:"id"`
	Name    string             `json:"name"`
	Desc    string             `json:"desc"`
	Role    string             `json:"role"`
	Armor   string             `json:"armor"`
	Off     string             `json:"off"`
	Body    string             `json:"body"`
	Res     Resource           `json:"res"`
	Base    map[string]float64 `json:"base"`
	Grow    map[string]float64 `json:"grow"`
	Weapons []string           `json:"weapons"`
	Basic   []rawAction        `json:"basic"`
	Skills  []rawAction        `json:"skills"`
	Unlock  *struct {
		Txt string      `json:"txt"`
		Req []UnlockReq `json:"req"`
	} `json:"unlock"`
	Tree []struct {
		Name  string `json:"name"`
		Nodes []struct {
			Name string             `json:"name"`
			Max  int                `json:"max"`
			Mods map[string]float64 `json:"mods"`
			On   json.RawMessage    `json:"on"`
			Txt  string             `json:"txt"`
			Sk   string             `json:"sk"`
			Md   []rawMd            `json:"md"`
		} `json:"nodes"`
	} `json:"tree"`
}

type rawPet struct {
	ID       string      `json:"id"`
	Name     string      `json:"name"`
	Model    string      `json:"model"`
	Tint     string      `json:"tint"`
	AI       string      `json:"ai"`
	Scale    float64     `json:"scale"`
	HP       float64     `json:"hp"`
	Atk      float64     `json:"atk"`
	MS       float64     `json:"ms"`
	R        float64     `json:"r"`
	Taunt    bool        `json:"taunt"`
	AuraHeal float64     `json:"aura_heal"`
	AuraR    float64     `json:"aura_r"`
	Attacks  []rawAction `json:"attacks"`
}

// NodeNeed son los puntos invertidos en la rama necesarios para cada talento (por posición).
var NodeNeed = []int{0, 0, 5, 5, 10, 10, 15, 15, 20, 20, 25}

func splitIDs(s string) []string {
	if s == "" {
		return nil
	}
	return strings.Split(s, ",")
}

func (ct *Content) loadClasses(c *comp) error {
	var r struct {
		Classes []rawClass `json:"classes"`
		Pets    []rawPet   `json:"pets"`
	}
	if err := ct.raw("clases", &r); err != nil {
		return err
	}
	for i := range r.Classes {
		x := &r.Classes[i]
		k := &Class{ID: x.ID, Name: x.Name, Desc: x.Desc, Role: x.Role, Armor: x.Armor, Off: x.Off, Body: x.Body, Res: x.Res, Weapons: x.Weapons, Idx: i}
		var err error
		if k.Base, err = compMods(x.Base); err != nil {
			c.fail("%s: %v", x.ID, err)
		}
		if k.Grow, err = compMods(x.Grow); err != nil {
			c.fail("%s: %v", x.ID, err)
		}
		if x.Unlock != nil {
			k.UnlockTxt, k.Unlock = x.Unlock.Txt, x.Unlock.Req
		}
		for j := range x.Basic {
			k.Basic = append(k.Basic, c.action(&x.Basic[j]))
		}
		for j := range x.Skills {
			s := &Skill{Action: c.action(&x.Skills[j]), Class: x.ID}
			var augs []struct {
				Name string  `json:"name"`
				Txt  string  `json:"txt"`
				Mods []rawMd `json:"mods"`
			}
			if err := strict(x.Skills[j].Aug, &augs); err != nil {
				c.fail("%s: aug: %v", s.ID, err)
			}
			for _, a := range augs {
				s.Augs = append(s.Augs, Augment{a.Name, c.mds(a.Mods, s.ID+"/"+a.Name)})
			}
			k.Skills = append(k.Skills, s)
			ct.Skills[s.ID] = s
		}
		ct.Classes[k.ID] = k
		ct.ClassL = append(ct.ClassL, k)
	}
	for i := range r.Classes {
		for _, b := range r.Classes[i].Tree {
			br := &Branch{Name: b.Name}
			for j, n := range b.Nodes {
				nd := &Node{Name: n.Name, Max: n.Max, On: c.trigs(n.On, n.Name), Sk: splitIDs(n.Sk), Md: c.mds(n.Md, n.Name), Tier: j}
				if j >= len(NodeNeed) {
					c.fail("%s: demasiados talentos en %s", r.Classes[i].ID, b.Name)
				} else {
					nd.NeedP = NodeNeed[j]
				}
				var err error
				if nd.Mods, err = compMods(n.Mods); err != nil {
					c.fail("%s: %v", n.Name, err)
				}
				for _, s := range nd.Sk {
					if ct.Skills[s] == nil {
						c.fail("%s: habilidad %q", n.Name, s)
					}
				}
				br.Nodes = append(br.Nodes, nd)
			}
			ct.ClassL[i].Tree = append(ct.ClassL[i].Tree, br)
		}
	}
	for i := range r.Pets {
		x := &r.Pets[i]
		p := &Pet{ID: x.ID, Name: x.Name, Model: x.Model, Tint: x.Tint, AI: x.AI, Scale: x.Scale, HP: x.HP, Atk: x.Atk, MS: x.MS, R: x.R, Taunt: x.Taunt, AuraHeal: x.AuraHeal, AuraR: x.AuraR}
		for j := range x.Attacks {
			p.Attacks = append(p.Attacks, c.action(&x.Attacks[j]))
		}
		ct.Pets[p.ID] = p
	}
	return nil
}

type rawMob struct {
	ID       string             `json:"id"`
	Name     string             `json:"name"`
	Reg      string             `json:"reg"`
	Fam      string             `json:"fam"`
	Model    string             `json:"model"`
	AI       string             `json:"ai"`
	Lore     string             `json:"lore"`
	Tint     string             `json:"tint"`
	HP       float64            `json:"hp"`
	Atk      float64            `json:"atk"`
	MS       float64            `json:"ms"`
	R        float64            `json:"r"`
	Pref     float64            `json:"pref"`
	Brk      float64            `json:"brk"`
	Front    float64            `json:"front"`
	Hid      float64            `json:"hid"`
	XP       *float64           `json:"xp"`
	Scale    float64            `json:"scale"`
	Revive   float64            `json:"revive"`
	Life     float64            `json:"life"`
	Big      bool               `json:"big"`
	Fly      bool               `json:"fly"`
	Fem      bool               `json:"fem"` // nombre femenino: solo lo usa la aplicación
	NoLoot   bool               `json:"noloot"`
	Sub      bool               `json:"sub"`
	Treasure bool               `json:"treasure"`
	Weak     []string           `json:"weak"`
	Res      map[string]float64 `json:"res"`
	Pack     []int              `json:"pack"`
	Hatch    *struct {
		U string  `json:"u"`
		N int     `json:"n"`
		T float64 `json:"t"`
	} `json:"hatch"`
	Attacks []rawAction     `json:"attacks"`
	On      json.RawMessage `json:"on"`
}

var aiNames = map[string]bool{"melee": true, "swarm": true, "caster": true, "support": true, "ambush": true, "flyer": true, "guard": true, "ranged": true, "bomber": true, "charger": true, "turret": true, "inert": true, "flee": true, "decoy": true, "boss": true}

func (c *comp) weakRes(m *Mob, weak []string, res map[string]float64) {
	for _, w := range weak {
		e, err := elemOf(w)
		if err != nil {
			c.fail("%s: %v", m.ID, err)
		}
		m.Weak[e] = true
	}
	for k, v := range res {
		e, err := elemOf(k)
		if err != nil {
			c.fail("%s: %v", m.ID, err)
		}
		m.Resist[e] = v
	}
}

func (ct *Content) loadMobs(c *comp) error {
	var r struct {
		Mobs   []rawMob `json:"mobs"`
		Elites []struct {
			ID    string             `json:"id"`
			Name  string             `json:"name"`
			Color string             `json:"color"`
			El    string             `json:"el"`
			Mods  map[string]float64 `json:"mods"`
			On    json.RawMessage    `json:"on"`
			Scale float64            `json:"scale"`
		} `json:"elites"`
	}
	if err := ct.raw("enemigos", &r); err != nil {
		return err
	}
	for i := range r.Mobs {
		x := &r.Mobs[i]
		m := &Mob{ID: x.ID, Name: x.Name, Reg: x.Reg, Fam: x.Fam, Model: x.Model, AI: x.AI, Lore: x.Lore, Tint: x.Tint, HP: x.HP, Atk: x.Atk, MS: x.MS, R: x.R, Pref: x.Pref, Brk: x.Brk, Front: x.Front,
			Hid: x.Hid, XP: 1, Scale: x.Scale, Revive: x.Revive, Life: x.Life, Big: x.Big, Fly: x.Fly, NoLoot: x.NoLoot, Sub: x.Sub, Treasure: x.Treasure, On: c.trigs(x.On, x.ID)}
		if !aiNames[x.AI] {
			c.fail("%s: IA %q", x.ID, x.AI)
		}
		if x.XP != nil {
			m.XP = *x.XP
		}
		if m.Scale == 0 {
			m.Scale = 1
		}
		if m.Brk == 0 {
			m.Brk = 1
		}
		if len(x.Pack) == 2 {
			m.Pack = [2]int{x.Pack[0], x.Pack[1]}
		} else {
			m.Pack = [2]int{1, 1}
		}
		if x.Hatch != nil {
			m.HatchU, m.HatchN, m.HatchT = x.Hatch.U, x.Hatch.N, x.Hatch.T
		}
		c.weakRes(m, x.Weak, x.Res)
		for j := range x.Attacks {
			m.Attacks = append(m.Attacks, c.action(&x.Attacks[j]))
		}
		ct.Mobs[m.ID] = m
		ct.MobL = append(ct.MobL, m)
	}
	for _, x := range r.Elites {
		el, err := elemOf(x.El)
		if err != nil {
			c.fail("%s: %v", x.ID, err)
		}
		e := &Elite{ID: x.ID, Name: x.Name, Color: x.Color, El: el, On: c.trigs(x.On, x.ID), Scale: x.Scale}
		if e.Scale == 0 {
			e.Scale = 1
		}
		if e.Mods, err = compMods(x.Mods); err != nil {
			c.fail("%s: %v", x.ID, err)
		}
		ct.Elites[e.ID] = e
		ct.EliteL = append(ct.EliteL, e)
	}
	return nil
}

func (ct *Content) loadBosses(c *comp) error {
	var r []struct {
		ID     string             `json:"id"`
		Name   string             `json:"name"`
		Title  string             `json:"title"`
		Kind   string             `json:"kind"`
		Reg    *string            `json:"reg"`
		Model  string             `json:"model"`
		Scale  float64            `json:"scale"`
		R      float64            `json:"r"`
		HP     float64            `json:"hp"`
		Atk    float64            `json:"atk"`
		MS     float64            `json:"ms"`
		Brk    float64            `json:"brk"`
		Front  float64            `json:"front"`
		GoldX  float64            `json:"goldx"`
		Art    string             `json:"art"`
		Big    bool               `json:"big"`
		Still  bool               `json:"still"`
		Copy   bool               `json:"copy"`
		Guide  string             `json:"guide"`
		Lore   string             `json:"lore"`
		Music  string             `json:"music"`
		Mat    string             `json:"mat"`
		Weak   []string           `json:"weak"`
		Res    map[string]float64 `json:"res"`
		Phases []struct {
			HP    float64   `json:"hp"`
			Name  string    `json:"name"`
			Say   string    `json:"say"`
			Atk   []string  `json:"atk"`
			Enter []rawStep `json:"enter"`
		} `json:"phases"`
		Attacks []rawAction `json:"attacks"`
		Twin    *struct {
			U      string   `json:"u"`
			Name   []string `json:"name"`
			Revive float64  `json:"revive"`
		} `json:"twin"`
	}
	if err := ct.raw("jefes", &r); err != nil {
		return err
	}
	kinds := map[string]bool{"region": true, "mazmorra": true, "mundial": true, "gremio": true, "evento": true, "secreto": true}
	for i := range r {
		x := &r[i]
		if !kinds[x.Kind] {
			c.fail("%s: tipo %q", x.ID, x.Kind)
		}
		m := &Mob{ID: x.ID, Name: x.Name, Fam: "jefe", Model: x.Model, AI: "boss", Lore: x.Lore, HP: x.HP, Atk: x.Atk, MS: x.MS, R: x.R, Brk: x.Brk, Front: x.Front, XP: 1, Scale: x.Scale, Big: true, Pack: [2]int{1, 1}}
		if m.Brk == 0 {
			m.Brk = 1
		}
		c.weakRes(m, x.Weak, x.Res)
		b := &Boss{ID: x.ID, Name: x.Name, Art: x.Art, Title: x.Title, Kind: x.Kind, Guide: x.Guide, Lore: x.Lore, Music: x.Music, Mat: x.Mat, GoldX: x.GoldX, Still: x.Still, Copy: x.Copy, M: m}
		if x.Reg != nil {
			b.Reg, m.Reg = *x.Reg, *x.Reg
		}
		if b.GoldX == 0 {
			b.GoldX = 1
		}
		if x.Twin != nil {
			b.TwinU, b.TwinNames, b.TwinRevive = x.Twin.U, x.Twin.Name, x.Twin.Revive
		}
		m.Boss = b
		by := map[string]*Action{}
		for j := range x.Attacks {
			a := c.action(&x.Attacks[j])
			m.Attacks = append(m.Attacks, a)
			by[a.Key] = a
		}
		for _, p := range x.Phases {
			ph := &Phase{HP: p.HP, Name: p.Name, Say: p.Say, Enter: c.steps(p.Enter, x.ID+"/enter")}
			for _, k := range p.Atk {
				if by[k] == nil {
					c.fail("%s: ataque %q", x.ID, k)
					continue
				}
				ph.Atk = append(ph.Atk, by[k])
			}
			b.Phases = append(b.Phases, ph)
		}
		if len(b.Phases) == 0 {
			c.fail("%s: sin fases", x.ID)
		}
		ct.Bosses[b.ID] = b
		ct.BossL = append(ct.BossL, b)
	}
	return nil
}

// Unit devuelve la definición de enemigo o jefe por id.
func (ct *Content) Unit(id string) *Mob {
	if m := ct.Mobs[id]; m != nil {
		return m
	}
	if b := ct.Bosses[id]; b != nil {
		return b.M
	}
	return nil
}

// checkUnits comprueba que toda invocación referida existe.
func (ct *Content) checkUnits(c *comp) {
	chk := func(u, where string) {
		if u == "" || u == "same" || ct.Pets[u] != nil || ct.Unit(u) != nil {
			return
		}
		c.fail("%s: unidad %q", where, u)
	}
	walk := func(ss []*Step, where string) {
		for _, s := range ss {
			s.each(func(x *Step) { chk(x.U, where) })
		}
	}
	trig := func(ts []Trigger, where string) {
		for _, t := range ts {
			walk(t.Do, where)
		}
	}
	for _, s := range ct.Skills {
		walk(s.Steps, s.ID)
	}
	for _, m := range ct.MobL {
		chk(m.HatchU, m.ID)
		trig(m.On, m.ID)
		for _, a := range m.Attacks {
			walk(a.Steps, a.ID)
		}
	}
	for _, e := range ct.EliteL {
		trig(e.On, e.ID)
	}
	for _, b := range ct.BossL {
		if b.TwinU != "" && b.TwinU != "same" {
			chk(b.TwinU, b.ID)
		}
		for _, p := range b.Phases {
			walk(p.Enter, b.ID)
		}
		for _, a := range b.M.Attacks {
			walk(a.Steps, a.ID)
		}
	}
	for _, u := range ct.Uniques {
		if u.Pow != nil {
			trig(u.Pow.On, u.ID)
		}
	}
}

func sortedKeys[V any](m map[string]V) []string {
	ks := make([]string, 0, len(m))
	for k := range m {
		ks = append(ks, k)
	}
	sort.Strings(ks)
	return ks
}
