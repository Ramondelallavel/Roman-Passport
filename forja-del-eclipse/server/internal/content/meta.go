package content

import (
	"encoding/json"
	"math"
	"strings"
)

// ---- Objetos ----

type StatInfo struct {
	Name string `json:"name"`
	Fmt  string `json:"fmt"`
	Pct  bool   `json:"pct"`
}

type Rarity struct {
	ID      int     `json:"id"`
	Key     string  `json:"key"`
	Name    string  `json:"name"`
	Color   string  `json:"color"`
	Mult    float64 `json:"mult"`
	Aff     int     `json:"aff"`
	MaxPlus int     `json:"max_plus"`
	W       float64 `json:"w"`
}

type SlotDef struct {
	ID   string `json:"id"`
	Name string `json:"name"`
}

type WeaponType struct {
	Name string             `json:"name"`
	Mult float64            `json:"mult"`
	RM2  map[string]float64 `json:"m2"`
	Main map[string]float64 `json:"main"`
	M2   []Mod              `json:"-"`
}

// ItemDef es cualquier objeto equipable: base, único o pieza de conjunto.
type ItemDef struct {
	ID, Name, Slot, Type, Reg, Src, Set, Cls, Lore, Icon string
	Rar                                                  int // -1 = variable (base)
	ILvl                                                 int
	Uniq                                                 bool
	El                                                   Elem
	HasEl                                                bool
	Fix                                                  []Mod
	Pow                                                  *Power
}

// Power es el poder de un objeto único o de un conjunto.
type Power struct {
	Name, Txt string
	Mods      []Mod
	On        []Trigger
	Sk        []string
	Md        []Md
}

type rawPower struct {
	Name string             `json:"name"`
	Txt  string             `json:"txt"`
	Mods map[string]float64 `json:"mods"`
	On   json.RawMessage    `json:"on"`
	Sk   string             `json:"sk"`
	Md   []rawMd            `json:"md"`
}

func (c *comp) power(r *rawPower, where string) *Power {
	if r == nil {
		return nil
	}
	p := &Power{Name: r.Name, Txt: r.Txt, On: c.trigs(r.On, where), Sk: splitIDs(r.Sk), Md: c.mds(r.Md, where)}
	var err error
	if p.Mods, err = compMods(r.Mods); err != nil {
		c.fail("%s: %v", where, err)
	}
	return p
}

type SetDef struct {
	ID, Name, Type, Cls, Src, Lore string
	ILvl                           int
	Pieces                         []string
	B                              map[int]*Power
}

type Affix struct {
	ID    string          `json:"id"`
	Stat  string          `json:"stat"`
	Lo    float64         `json:"lo"`
	Hi    float64         `json:"hi"`
	Slots json.RawMessage `json:"slots"`
	W     float64         `json:"w"`
	Pre   string          `json:"pre"`
	Flat  bool            `json:"flat"`
	S     Stat            `json:"-"`
	In    map[string]bool `json:"-"` // nil = todas
}

type EnchantDef struct {
	ID    string    `json:"id"`
	Name  string    `json:"name"`
	Stat  string    `json:"stat"`
	V     []float64 `json:"v"`
	Slots []string  `json:"slots"`
	S     Stat      `json:"-"`
}

type GemDef struct {
	ID    string    `json:"id"`
	Name  string    `json:"name"`
	Stat  string    `json:"stat"`
	V     []float64 `json:"v"`
	Color string    `json:"color"`
	S     Stat      `json:"-"`
}

type Items struct {
	StatInfo map[string]StatInfo
	Rarities []Rarity
	Slots    []SlotDef
	Main     map[string]map[string]float64
	ArmorW   map[string]map[string]float64
	Weapons  map[string]*WeaponType
	Offs     map[string]*WeaponType
	Defs     map[string]*ItemDef
	Bases    []*ItemDef
	Uniques  []*ItemDef
	SetItems []*ItemDef
	Sets     map[string]*SetDef
	SetL     []*SetDef
	Affixes  []*Affix
	AffixBy  map[string]*Affix
	Enchants map[string]*EnchantDef
	Gems     map[string]*GemDef
	GemL     []*GemDef
	GemQ     []string
}

type rawItem struct {
	ID   string             `json:"id"`
	Name string             `json:"name"`
	Slot string             `json:"slot"`
	Type string             `json:"type"`
	Reg  string             `json:"reg"`
	Src  string             `json:"src"`
	Set  string             `json:"set"`
	Cls  *string            `json:"cls"`
	Lore string             `json:"lore"`
	Icon string             `json:"icon"`
	Rar  *int               `json:"rar"`
	ILvl int                `json:"ilvl"`
	Uniq bool               `json:"uniq"`
	El   string             `json:"el"`
	Fix  map[string]float64 `json:"fix"`
	Pow  *rawPower          `json:"pow"`
}

func (c *comp) item(r *rawItem) *ItemDef {
	d := &ItemDef{ID: r.ID, Name: r.Name, Slot: r.Slot, Type: r.Type, Reg: r.Reg, Src: r.Src, Set: r.Set, Lore: r.Lore, Icon: r.Icon, Rar: -1, ILvl: r.ILvl, Uniq: r.Uniq, HasEl: r.El != "", Pow: c.power(r.Pow, r.ID)}
	if r.Cls != nil {
		d.Cls = *r.Cls
	}
	if r.Rar != nil {
		d.Rar = *r.Rar
	}
	var err error
	if d.El, err = elemOf(r.El); err != nil {
		c.fail("%s: %v", r.ID, err)
	}
	if d.Fix, err = compMods(r.Fix); err != nil {
		c.fail("%s: %v", r.ID, err)
	}
	return d
}

func (ct *Content) loadItems(c *comp) error {
	var r struct {
		Stats    map[string]StatInfo           `json:"stats"`
		Rarities []Rarity                      `json:"rarities"`
		Slots    []SlotDef                     `json:"slots"`
		Main     map[string]map[string]float64 `json:"main"`
		ArmorW   map[string]map[string]float64 `json:"armor_w"`
		Weapons  map[string]*WeaponType        `json:"weapons"`
		Offs     map[string]*WeaponType        `json:"offs"`
		Bases    []rawItem                     `json:"bases"`
		Uniques  []rawItem                     `json:"uniques"`
		Sets     []struct {
			ID     string               `json:"id"`
			Name   string               `json:"name"`
			Type   string               `json:"type"`
			Cls    *string              `json:"cls"`
			ILvl   int                  `json:"ilvl"`
			Src    string               `json:"src"`
			Pieces []string             `json:"pieces"`
			B      map[string]*rawPower `json:"b"`
			Lore   string               `json:"lore"`
		} `json:"sets"`
		SetItems []rawItem     `json:"set_items"`
		Affixes  []*Affix      `json:"affixes"`
		Enchants []*EnchantDef `json:"enchants"`
		Gems     []*GemDef     `json:"gems"`
		GemQ     []string      `json:"gem_q"`
	}
	if err := ct.raw("objetos", &r); err != nil {
		return err
	}
	ct.Items = Items{StatInfo: r.Stats, Rarities: r.Rarities, Slots: r.Slots, Main: r.Main, ArmorW: r.ArmorW, Weapons: r.Weapons, Offs: r.Offs, Defs: map[string]*ItemDef{}, Sets: map[string]*SetDef{},
		Affixes: r.Affixes, AffixBy: map[string]*Affix{}, Enchants: map[string]*EnchantDef{}, Gems: map[string]*GemDef{}, GemL: r.Gems, GemQ: r.GemQ}
	add := func(rs []rawItem, to *[]*ItemDef) {
		for i := range rs {
			d := c.item(&rs[i])
			if ct.Defs[d.ID] != nil {
				c.fail("objeto repetido %q", d.ID)
			}
			ct.Defs[d.ID] = d
			*to = append(*to, d)
		}
	}
	add(r.Bases, &ct.Bases)
	add(r.Uniques, &ct.Uniques)
	add(r.SetItems, &ct.SetItems)
	var err error
	for _, m := range []map[string]*WeaponType{r.Weapons, r.Offs} {
		for k, w := range m {
			if w.M2, err = compMods(w.RM2); err != nil {
				c.fail("%s: %v", k, err)
			}
			if w.Mult == 0 {
				w.Mult = 1
			}
		}
	}
	for _, s := range r.Sets {
		d := &SetDef{ID: s.ID, Name: s.Name, Type: s.Type, Src: s.Src, Lore: s.Lore, ILvl: s.ILvl, Pieces: s.Pieces, B: map[int]*Power{}}
		if s.Cls != nil {
			d.Cls = *s.Cls
		}
		for n, p := range s.B {
			k := int(n[0] - '0')
			d.B[k] = c.power(p, s.ID+"/"+n)
			for _, sk := range d.B[k].Sk {
				if ct.Skills[sk] == nil {
					c.fail("%s: habilidad %q", s.ID, sk)
				}
			}
		}
		ct.Sets[d.ID] = d
		ct.SetL = append(ct.SetL, d)
	}
	for _, d := range ct.SetItems {
		if ct.Sets[d.Set] == nil {
			c.fail("%s: conjunto %q", d.ID, d.Set)
		}
	}
	for _, a := range ct.Affixes {
		var ok bool
		if a.S, ok = StatByName(a.Stat); !ok {
			c.fail("afijo %s: %q", a.ID, a.Stat)
		}
		if a.Slots[0] == '[' {
			var l []string
			_ = json.Unmarshal(a.Slots, &l)
			a.In = map[string]bool{}
			for _, x := range l {
				a.In[x] = true
			}
		}
		ct.AffixBy[a.ID] = a
	}
	for _, e := range r.Enchants {
		var ok bool
		if e.S, ok = StatByName(e.Stat); !ok || len(e.V) != 5 {
			c.fail("encantamiento %s", e.ID)
		}
		ct.Enchants[e.ID] = e
	}
	for _, g := range r.Gems {
		var ok bool
		if g.S, ok = StatByName(g.Stat); !ok || len(g.V) != len(r.GemQ) {
			c.fail("gema %s", g.ID)
		}
		ct.Gems[g.ID] = g
	}
	return nil
}

// ---- Regiones ----

type Npc struct {
	ID    string `json:"id"`
	Name  string `json:"name"`
	Role  string `json:"role"`
	Model string `json:"model"`
	Hi    string `json:"hi"`
}

type Dungeon struct {
	ID    string             `json:"id"`
	Name  string             `json:"name"`
	Lvl   int                `json:"lvl"`
	Boss  string             `json:"boss"`
	Mobs  map[string]float64 `json:"mobs"`
	Theme string             `json:"theme"`
	Rooms int                `json:"rooms"`
	Desc  string             `json:"desc"`
	Gim   string             `json:"gim"`
	Mods  map[string]float64 `json:"mods"`
	Reg   string             `json:"-"`
}

type SecretRew struct {
	Boss  string `json:"boss"`
	Chest string `json:"chest"`
	Codex string `json:"codex"`
	Item  string `json:"item"`
	Title string `json:"title"`
	Buff  string `json:"buff"`
}

type Secret struct {
	ID      string         `json:"id"`
	Name    string         `json:"name"`
	Kind    string         `json:"kind"`
	N       int            `json:"n"`
	Obj     string         `json:"obj"`
	Hint    string         `json:"hint"`
	Rew     SecretRew      `json:"rew"`
	Persist bool           `json:"persist"`
	Cost    map[string]int `json:"cost"`
	Need    string         `json:"need"`
	Reg     string         `json:"-"`
}

type Region struct {
	ID       string             `json:"id"`
	Name     string             `json:"name"`
	Art      string             `json:"art"`
	Lvl      [2]int             `json:"lvl"`
	Desc     string             `json:"desc"`
	Lore     string             `json:"lore"`
	Mobs     map[string]float64 `json:"mobs"`
	Boss     string             `json:"boss"`
	World    string             `json:"world"`
	Dungeons []*Dungeon         `json:"dungeons"`
	Arena    struct {
		ID    string `json:"id"`
		Name  string `json:"name"`
		Lvl   int    `json:"lvl"`
		Theme string `json:"theme"`
	} `json:"arena"`
	Npcs    []Npc           `json:"npcs"`
	Places  []string        `json:"places"`
	Secrets []*Secret       `json:"secrets"`
	Look    json.RawMessage `json:"look"`
	Elites  []string        `json:"elites"`
	Events  []string        `json:"events"`
	Music   string          `json:"music"`
	Idx     int             `json:"-"`
}

type Difficulty struct {
	ID    int     `json:"id"`
	Name  string  `json:"name"`
	HP    float64 `json:"hp"`
	Dmg   float64 `json:"dmg"`
	Spd   float64 `json:"spd"`
	Lvl   int     `json:"lvl"`
	XP    float64 `json:"xp"`
	Loot  float64 `json:"loot"`
	MF    float64 `json:"mf"`
	Elite int     `json:"elite"`
	Extra int     `json:"extra"`
	Color string  `json:"color"`
	Desc  string  `json:"desc"`
	Req   struct {
		Clear *int `json:"clear"`
		Lvl   int  `json:"lvl"`
	} `json:"req"`
}

type EclipseAffix struct {
	ID    string `json:"id"`
	Name  string `json:"name"`
	Desc  string `json:"desc"`
	Color string `json:"color"`
}

type RegEvent struct {
	Name string  `json:"name"`
	Txt  string  `json:"txt"`
	Kind string  `json:"kind"`
	N    int     `json:"n"`
	T    float64 `json:"t"`
	U    string  `json:"u"`
}

type World struct {
	Regions   []*Region
	RegionBy  map[string]*Region
	Dungeons  map[string]*Dungeon
	DungeonL  []*Dungeon
	Secrets   map[string]*Secret
	Diffs     []*Difficulty
	EclAffix  []EclipseAffix
	RegEvents map[string]*RegEvent
}

var gimNames = map[string]bool{"huevos": true, "llaves": true, "manada": true, "explosivos": true, "valvulas": true, "trampas": true, "veneno": true, "rituales": true, "mareas": true, "hielo": true, "reanimar": true, "oscuridad": true, "duelos": true, "alineacion": true}

func (ct *Content) loadWorld(c *comp) error {
	var r struct {
		Regions []*Region            `json:"regions"`
		Diffs   []*Difficulty        `json:"diffs"`
		Affixes []EclipseAffix       `json:"eclipse_affixes"`
		Events  map[string]*RegEvent `json:"events"`
	}
	if err := ct.raw("regiones", &r); err != nil {
		return err
	}
	ct.World = World{Regions: r.Regions, RegionBy: map[string]*Region{}, Dungeons: map[string]*Dungeon{}, Secrets: map[string]*Secret{}, Diffs: r.Diffs, EclAffix: r.Affixes, RegEvents: r.Events}
	for i, g := range r.Regions {
		g.Idx = i
		ct.RegionBy[g.ID] = g
		for id := range g.Mobs {
			if ct.Mobs[id] == nil {
				c.fail("%s: enemigo %q", g.ID, id)
			}
		}
		if ct.Bosses[g.Boss] == nil || ct.Bosses[g.World] == nil {
			c.fail("%s: jefe", g.ID)
		}
		for _, e := range g.Elites {
			if ct.Elites[e] == nil {
				c.fail("%s: élite %q", g.ID, e)
			}
		}
		for _, e := range g.Events {
			if r.Events[e] == nil {
				c.fail("%s: suceso %q", g.ID, e)
			}
		}
		for _, d := range g.Dungeons {
			d.Reg = g.ID
			ct.Dungeons[d.ID] = d
			ct.DungeonL = append(ct.DungeonL, d)
			if ct.Bosses[d.Boss] == nil || !gimNames[d.Gim] {
				c.fail("%s: jefe o mecánica", d.ID)
			}
			for id := range d.Mobs {
				if ct.Mobs[id] == nil {
					c.fail("%s: enemigo %q", d.ID, id)
				}
			}
		}
		for _, s := range g.Secrets {
			s.Reg = g.ID
			ct.Secrets[s.ID] = s
			switch s.Kind {
			case "tocar", "encender", "leer", "ofrenda", "cazar", "romper", "espejo":
			default:
				c.fail("%s: tipo %q", s.ID, s.Kind)
			}
			if s.Rew.Boss != "" && ct.Bosses[s.Rew.Boss] == nil {
				c.fail("%s: jefe %q", s.ID, s.Rew.Boss)
			}
		}
	}
	return nil
}

// ---- Misiones ----

type Objective struct {
	T    string `json:"t"`
	N    int    `json:"n"`
	ID   string `json:"id"`
	Diff int    `json:"diff"`
}

type ItemRew struct {
	Rar  int    `json:"rar"`
	Slot string `json:"slot"`
	ILvl int    `json:"ilvl"`
	Def  string `json:"def"`
}

// Reward es un paquete de recompensas.
type Reward struct {
	Cur      map[string]int64 `json:"cur,omitempty"`
	Mat      map[string]int64 `json:"mat,omitempty"`
	Item     *ItemRew         `json:"item,omitempty"`
	Chest    string           `json:"chest,omitempty"`
	Cos      string           `json:"cos,omitempty"`
	Title    string           `json:"title,omitempty"`
	Slots    int              `json:"slots,omitempty"`
	CharSlot int              `json:"charslot,omitempty"`
	Respec   int              `json:"respec,omitempty"`
	XP       int64            `json:"xp,omitempty"`
	SXP      int64            `json:"sxp,omitempty"`
}

type Quest struct {
	ID   string      `json:"id"`
	Type string      `json:"type"`
	Reg  string      `json:"reg"`
	I    int         `json:"i"`
	Lvl  int         `json:"lvl"`
	Name string      `json:"name"`
	Npc  string      `json:"npc"`
	Text string      `json:"text"`
	Done string      `json:"done"`
	Obj  []Objective `json:"obj"`
	Rew  Reward      `json:"rew"`
	Req  string      `json:"req"`
}

type Task struct {
	ID   string    `json:"id"`
	Name string    `json:"name"`
	Text string    `json:"text"`
	Obj  Objective `json:"obj"`
	Tier int       `json:"tier"`
}

type Chapter struct {
	Reg   string `json:"reg"`
	Name  string `json:"name"`
	Intro string `json:"intro"`
}

type Quests struct {
	Chapters []Chapter
	QuestL   []*Quest
	QuestBy  map[string]*Quest
	Daily    []*Task
	Weekly   []*Task
	GuildT   []*Task
	TaskBy   map[string]*Task
}

var objNames = map[string]bool{"kill": true, "collect": true, "boss": true, "dungeon": true, "arena": true, "wave": true, "visit": true, "chest": true, "event": true, "node": true, "forge": true,
	"equip": true, "plus": true, "coop": true, "world": true, "pvp": true, "stat": true, "guild": true, "abyss": true, "daily": true, "guildboss": true}

func (ct *Content) loadQuests(c *comp) error {
	var r struct {
		Chapters []Chapter `json:"chapters"`
		Quests   []*Quest  `json:"quests"`
		Daily    []*Task   `json:"daily"`
		Weekly   []*Task   `json:"weekly"`
		Guild    []*Task   `json:"guild"`
	}
	if err := ct.raw("misiones", &r); err != nil {
		return err
	}
	ct.Quests = Quests{Chapters: r.Chapters, QuestL: r.Quests, QuestBy: map[string]*Quest{}, Daily: r.Daily, Weekly: r.Weekly, GuildT: r.Guild, TaskBy: map[string]*Task{}}
	obj := func(o Objective, w string) {
		if !objNames[o.T] || o.N < 1 {
			c.fail("%s: objetivo %+v", w, o)
		}
	}
	for _, q := range r.Quests {
		if ct.QuestBy[q.ID] != nil {
			c.fail("misión repetida %s", q.ID)
		}
		ct.QuestBy[q.ID] = q
		for _, o := range q.Obj {
			obj(o, q.ID)
		}
	}
	for _, q := range r.Quests {
		if q.Req != "" && ct.QuestBy[q.Req] == nil {
			c.fail("%s: requisito %q", q.ID, q.Req)
		}
	}
	for _, l := range [][]*Task{r.Daily, r.Weekly, r.Guild} {
		for _, t := range l {
			obj(t.Obj, t.ID)
			ct.TaskBy[t.ID] = t
		}
	}
	return nil
}

// ---- Economía ----

type Currency struct {
	ID   string `json:"id"`
	Name string `json:"name"`
	Desc string `json:"desc"`
	Cap  int64  `json:"cap"`
}

type Material struct {
	ID   string  `json:"id"`
	Name string  `json:"name"`
	Tier int     `json:"tier"`
	Reg  *string `json:"reg"`
	Desc string  `json:"desc"`
	Src  string  `json:"src"`
}

type Forge struct {
	Chance     []float64         `json:"chance"`
	Pity       float64           `json:"pity"`
	Gain       []float64         `json:"gain"`
	Stone      []string          `json:"stone"`
	Stones     []int64           `json:"stones"`
	Gold       float64           `json:"gold"`
	GoldRar    []float64         `json:"gold_rar"`
	Coal       float64           `json:"coal"`
	Milestones map[string]string `json:"milestones"`
	Fusion     struct {
		N      int       `json:"n"`
		Chance []float64 `json:"chance"`
		Gold   []int64   `json:"gold"`
		Shards int64     `json:"shards"`
	} `json:"fusion"`
	Salvage     []map[string][2]int64 `json:"salvage"`
	SalvageFrag []int64               `json:"salvage_frag"`
	Reroll      struct {
		Gold int64            `json:"gold"`
		Mat  map[string]int64 `json:"mat"`
	} `json:"reroll"`
	Socket struct {
		Mat  map[string]int64 `json:"mat"`
		Gold int64            `json:"gold"`
		Max  []int            `json:"max"`
	} `json:"socket"`
	GemFuse int `json:"gem_fuse"`
	Enchant struct {
		Tiers []struct {
			ILvl int              `json:"ilvl"`
			Gold int64            `json:"gold"`
			Mat  map[string]int64 `json:"mat"`
		} `json:"tiers"`
	} `json:"enchant"`
	Ritual struct {
		MinRar     int              `json:"min_rar"`
		MinPlus    int              `json:"min_plus"`
		Lvl        int              `json:"lvl"`
		Gold       int64            `json:"gold"`
		Fragmentos int64            `json:"fragmentos"`
		Mat        map[string]int64 `json:"mat"`
	} `json:"ritual"`
	Transmute struct {
		Up   int64   `json:"up"`
		Down int64   `json:"down"`
		Gold []int64 `json:"gold"`
	} `json:"transmute"`
}

type LootRule struct {
	P    float64 `json:"p"`
	MF   float64 `json:"mf"`
	Gold float64 `json:"gold"`
	Mat  float64 `json:"mat"`
	Gem  float64 `json:"gem"`
	N    int     `json:"n"`
	Uniq float64 `json:"uniq"`
}

type Loot struct {
	Rules      map[string]*LootRule
	Pity       map[string]int     `json:"pity"`
	MinLvl     []int              `json:"min_lvl"`
	AncestralP map[string]float64 `json:"ancestral_p"`
}

type Chest struct {
	Name   string    `json:"name"`
	N      [2]int    `json:"n"`
	MF     float64   `json:"mf"`
	Gold   float64   `json:"gold"`
	Mats   int       `json:"mats"`
	Gem    float64   `json:"gem"`
	Gemas  *[2]int64 `json:"gemas"`
	MinRar int       `json:"minrar"`
	Key    string    `json:"key"`
	Uniq   float64   `json:"uniq"`
}

type ShopItem struct {
	ID     string           `json:"id"`
	Name   string           `json:"name"`
	Cost   map[string]int64 `json:"cost"`
	Give   Reward           `json:"give"`
	Limit  int              `json:"limit"`
	Period string           `json:"period"`
	Req    struct {
		Lvl    int `json:"lvl"`
		Rating int `json:"rating"`
		Guild  int `json:"guild"`
	} `json:"req"`
}

type Shop struct {
	Name  string      `json:"name"`
	Cur   string      `json:"cur"`
	Rot   int         `json:"rot"`
	Items []*ShopItem `json:"items"`
}

type Cosmetic struct {
	ID    string `json:"id"`
	Name  string `json:"name"`
	Kind  string `json:"kind"`
	Color string `json:"color"`
	Desc  string `json:"desc"`
}

type SeasonDef struct {
	Weeks int              `json:"weeks"`
	Epoch string           `json:"epoch"`
	XP    int64            `json:"xp"`
	Names []string         `json:"names"`
	XPSrc map[string]int64 `json:"xpsrc"`
	Tiers []Reward         `json:"tiers"`
}

type LiveEvent struct {
	ID    string             `json:"id"`
	Name  string             `json:"name"`
	From  string             `json:"from"`
	To    string             `json:"to"`
	Dom   []int              `json:"dom"`
	Week  []int              `json:"week"`
	Boss  string             `json:"boss"`
	Reg   string             `json:"reg"`
	Color string             `json:"color"`
	RMods map[string]float64 `json:"mods"`
	Drop  float64            `json:"drop"`
	Desc  string             `json:"desc"`
	Mods  []Mod              `json:"-"`
}

type Prestige struct {
	Lvl     int                `json:"lvl"`
	Max     int                `json:"max"`
	Points  int                `json:"points"`
	XP      float64            `json:"xp"`
	Resets  []string           `json:"resets"`
	Keeps   []string           `json:"keeps"`
	Rewards map[string]*Reward `json:"rewards"`
}

type Star struct {
	ID    string             `json:"id"`
	Name  string             `json:"name"`
	X     int                `json:"x"`
	Y     int                `json:"y"`
	Max   int                `json:"max"`
	RMods map[string]float64 `json:"mods"`
	Desc  string             `json:"desc"`
	Req   []string           `json:"req"`
	Cost  int                `json:"cost"`
	Mods  []Mod              `json:"-"`
}

type Title struct {
	ID    string `json:"id"`
	Name  string `json:"name"`
	Desc  string `json:"desc"`
	Color string `json:"color"`
}

type Achievement struct {
	ID     string `json:"id"`
	Cat    string `json:"cat"`
	Name   string `json:"name"`
	Desc   string `json:"desc"`
	Stat   string `json:"stat"`
	N      int64  `json:"n"`
	Rew    Reward `json:"rew"`
	Hidden bool   `json:"hidden"`
}

type GuildDef struct {
	Cost        int64   `json:"cost"`
	Lvl         int     `json:"lvl"`
	BaseMembers int     `json:"base_members"`
	PerLevel    int     `json:"per_level"`
	MaxMembers  int     `json:"max_members"`
	MaxLevel    int     `json:"max_level"`
	XP          []int64 `json:"xp"`
	Ranks       []struct {
		ID   int    `json:"id"`
		Name string `json:"name"`
	} `json:"ranks"`
	Perks []struct {
		Lvl   int                `json:"lvl"`
		RMods map[string]float64 `json:"mods"`
		Txt   string             `json:"txt"`
		Mods  []Mod              `json:"-"`
	} `json:"perks"`
	Points map[string]float64 `json:"points"`
	Bosses []struct {
		ID  string `json:"id"`
		Lvl int    `json:"lvl"`
	} `json:"bosses"`
	Tries      int `json:"tries"`
	Milestones []struct {
		P        int    `json:"p"`
		Emblemas int64  `json:"emblemas"`
		Gemas    int64  `json:"gemas"`
		Chest    string `json:"chest"`
	} `json:"milestones"`
	Crests int      `json:"crests"`
	Colors []string `json:"colors"`
}

type PvpMode struct {
	ID     string  `json:"id"`
	Name   string  `json:"name"`
	Team   int     `json:"team"`
	Teams  int     `json:"teams"`
	Rounds int     `json:"rounds"`
	Time   float64 `json:"time"`
	Kills  int     `json:"kills"`
}

type PvpDef struct {
	Modes []*PvpMode `json:"modes"`
	Start int        `json:"start"`
	K     float64    `json:"k"`
	Ranks []struct {
		R     int    `json:"r"`
		Name  string `json:"name"`
		Color string `json:"color"`
	} `json:"ranks"`
	Honor map[string]int64 `json:"honor"`
	Norm  struct {
		Lvl  int     `json:"lvl"`
		Dmg  float64 `json:"dmg"`
		Heal float64 `json:"heal"`
		CC   float64 `json:"cc"`
	} `json:"norm"`
	Clase map[string][2]float64 `json:"clase"` // daño causado y recibido entre jugadores
}

type AbyssDef struct {
	Start      int                `json:"start"`
	Per        map[string]float64 `json:"per"`
	BossEvery  int                `json:"boss_every"`
	ChestEvery int                `json:"chest_every"`
	Time       float64            `json:"time"`
	KeyFloor   int                `json:"keyfloor"`
	Lvl        int                `json:"lvl"`
	Rewards    map[string]int64   `json:"rewards"`
}

type Progress struct {
	MaxLevel   int     `json:"max_level"`
	XPA        float64 `json:"xp_a"`
	XPB        float64 `json:"xp_b"`
	XPPow      float64 `json:"xp_pow"`
	XPK        float64 `json:"xp_k"`
	XPQ        float64 `json:"xp_q"`
	KillA      float64 `json:"kill_a"`
	KillB      float64 `json:"kill_b"`
	TalentFrom int     `json:"talent_from"`
	SkillRanks int     `json:"skill_ranks"`
	SkillGain  float64 `json:"skill_gain"`
	RanksCost  []int64 `json:"ranks_cost"`
	RanksGold  []int64 `json:"ranks_gold"`
	AugRank    int     `json:"aug_rank"`
	UltSlots   int     `json:"ult_slots"`
	SkillSlots int     `json:"skill_slots"`
	Potions    int     `json:"potions"`
	PotionHeal float64 `json:"potion_heal"`
	PotionCD   float64 `json:"potion_cd"`
	ReviveTime float64 `json:"revive_time"`
	DownTime   float64 `json:"down_time"`
	FreeRev    int     `json:"free_revives"`
	CharSlots  int     `json:"char_slots"`
	Bag        int     `json:"bag"`
	Stash      int     `json:"stash"`
}

// XPFor es la experiencia necesaria para pasar de nivel l a l+1.
// XPFor es la experiencia que hace falta para pasar del nivel l al siguiente. El primer tramo es ágil y a partir
// del nivel 20 cada nivel pide proporcionalmente más.
func (p *Progress) XPFor(l int) int64 {
	x := float64(l)
	v := p.XPA + p.XPB*math.Pow(x, p.XPPow)
	if p.XPK > 0 {
		v *= 1 + math.Pow(x/p.XPK, p.XPQ)
	}
	return int64(math.Round(v/5) * 5)
}

type Recipe struct {
	ID   string           `json:"id"`
	Name string           `json:"name"`
	Out  Reward           `json:"out"`
	Mat  map[string]int64 `json:"mat"`
	Gold int64            `json:"gold"`
	Lvl  int              `json:"lvl"`
}

type Eco struct {
	Currencies []Currency
	CurBy      map[string]*Currency
	Materials  []*Material
	MatBy      map[string]*Material
	Forge      Forge
	Loot       Loot
	Chests     map[string]*Chest
	Shops      map[string]*Shop
	Cosmetics  map[string]*Cosmetic
	Season     SeasonDef
	LiveEvents []*LiveEvent
	Prestige   Prestige
	Stars      []*Star
	StarBy     map[string]*Star
	Titles     map[string]*Title
	Achs       []*Achievement
	AchBy      map[string]*Achievement
	AchByStat  map[string][]*Achievement
	Guild      GuildDef
	Pvp        PvpDef
	Abyss      AbyssDef
	Prog       Progress
	Recipes    map[string]*Recipe
}

func (ct *Content) loadEco(c *comp) error {
	var r struct {
		Currencies []Currency                 `json:"currencies"`
		Materials  []*Material                `json:"materials"`
		Forge      Forge                      `json:"forge"`
		Loot       map[string]json.RawMessage `json:"loot"`
		Chests     map[string]*Chest          `json:"chests"`
		Shops      map[string]*Shop           `json:"shops"`
		Cosmetics  []*Cosmetic                `json:"cosmetics"`
		Season     SeasonDef                  `json:"season"`
		Events     []*LiveEvent               `json:"events"`
		Prestige   Prestige                   `json:"prestige"`
		Stars      []*Star                    `json:"constellation"`
		Titles     []*Title                   `json:"titles"`
		Achs       []*Achievement             `json:"achievements"`
		Guilds     GuildDef                   `json:"guilds"`
		Pvp        PvpDef                     `json:"pvp"`
		Abyss      AbyssDef                   `json:"abyss"`
		Progress   Progress                   `json:"progress"`
		Recipes    []*Recipe                  `json:"recipes"`
	}
	if err := ct.raw("economia", &r); err != nil {
		return err
	}
	e := Eco{Currencies: r.Currencies, CurBy: map[string]*Currency{}, Materials: r.Materials, MatBy: map[string]*Material{}, Forge: r.Forge, Loot: Loot{Rules: map[string]*LootRule{}}, Chests: r.Chests,
		Shops: r.Shops, Cosmetics: map[string]*Cosmetic{}, Season: r.Season, LiveEvents: r.Events, Prestige: r.Prestige, Stars: r.Stars, StarBy: map[string]*Star{}, Titles: map[string]*Title{}, Achs: r.Achs,
		AchBy: map[string]*Achievement{}, AchByStat: map[string][]*Achievement{}, Guild: r.Guilds, Pvp: r.Pvp, Abyss: r.Abyss, Prog: r.Progress, Recipes: map[string]*Recipe{}}
	for i := range e.Currencies {
		e.CurBy[e.Currencies[i].ID] = &e.Currencies[i]
	}
	for _, m := range e.Materials {
		e.MatBy[m.ID] = m
	}
	for k, v := range r.Loot {
		var err error
		switch k {
		case "pity":
			err = strict(v, &e.Loot.Pity)
		case "min_lvl":
			err = strict(v, &e.Loot.MinLvl)
		case "ancestral_p":
			err = strict(v, &e.Loot.AncestralP)
		default:
			x := &LootRule{}
			err = strict(v, x)
			e.Loot.Rules[k] = x
		}
		if err != nil {
			c.fail("botín %s: %v", k, err)
		}
	}
	for _, x := range r.Cosmetics {
		e.Cosmetics[x.ID] = x
	}
	for _, x := range r.Titles {
		e.Titles[x.ID] = x
	}
	for _, x := range r.Recipes {
		e.Recipes[x.ID] = x
	}
	var err error
	for _, x := range r.Events {
		if x.Mods, err = compMods(x.RMods); err != nil {
			c.fail("evento %s: %v", x.ID, err)
		}
		if x.Boss != "" && ct.Bosses[x.Boss] == nil {
			c.fail("evento %s: jefe", x.ID)
		}
	}
	for _, x := range r.Stars {
		if x.Mods, err = compMods(x.RMods); err != nil {
			c.fail("estrella %s: %v", x.ID, err)
		}
		e.StarBy[x.ID] = x
	}
	for i := range e.Guild.Perks {
		p := &e.Guild.Perks[i]
		if p.Mods, err = compMods(p.RMods); err != nil {
			c.fail("gremio %d: %v", p.Lvl, err)
		}
	}
	for _, a := range r.Achs {
		if e.AchBy[a.ID] != nil {
			c.fail("logro repetido %s", a.ID)
		}
		e.AchBy[a.ID] = a
		e.AchByStat[a.Stat] = append(e.AchByStat[a.Stat], a)
	}
	ct.Eco = e
	chk := func(r *Reward, w string) {
		for k := range r.Cur {
			if e.CurBy[k] == nil {
				c.fail("%s: moneda %q", w, k)
			}
		}
		for k := range r.Mat {
			if e.MatBy[k] == nil {
				c.fail("%s: material %q", w, k)
			}
		}
		if r.Chest != "" && e.Chests[r.Chest] == nil {
			c.fail("%s: cofre %q", w, r.Chest)
		}
		if r.Cos != "" && e.Cosmetics[r.Cos] == nil {
			c.fail("%s: cosmético %q", w, r.Cos)
		}
		if r.Title != "" && e.Titles[r.Title] == nil {
			c.fail("%s: título %q", w, r.Title)
		}
	}
	for k, s := range e.Shops {
		for _, i := range s.Items {
			chk(&i.Give, k+"/"+i.ID)
			for cu := range i.Cost {
				if e.CurBy[cu] == nil {
					c.fail("%s: moneda %q", i.ID, cu)
				}
			}
			if i.Period != "" && i.Period != "dia" && i.Period != "semana" {
				c.fail("%s: periodo %q", i.ID, i.Period)
			}
		}
	}
	for i := range e.Season.Tiers {
		chk(&e.Season.Tiers[i], "temporada")
	}
	for k, v := range e.Prestige.Rewards {
		chk(v, "prestigio "+k)
	}
	for _, a := range e.Achs {
		chk(&a.Rew, a.ID)
	}
	for _, x := range r.Recipes {
		chk(&x.Out, x.ID)
		for m := range x.Mat {
			if e.MatBy[m] == nil {
				c.fail("%s: material %q", x.ID, m)
			}
		}
	}
	for i, s := range e.Forge.Stone {
		if e.MatBy[s] == nil || len(e.Forge.Chance) != 20 || len(e.Forge.Stones) != 20 || len(e.Forge.Gain) != 20 {
			c.fail("forja: piedra %d", i)
		}
	}
	for _, b := range ct.BossL {
		if b.Mat != "" && ct.RegionBy[b.Mat] == nil {
			c.fail("%s: material %q", b.ID, b.Mat)
		}
	}
	for _, g := range ct.Regions {
		for _, s := range g.Secrets {
			for m := range s.Cost {
				if e.MatBy[m] == nil {
					c.fail("%s: material %q", s.ID, m)
				}
			}
			if s.Rew.Title != "" && e.Titles[s.Rew.Title] == nil {
				c.fail("%s: título", s.ID)
			}
			if s.Rew.Buff != "" && ct.Statuses[s.Rew.Buff] == nil {
				c.fail("%s: don", s.ID)
			}
			if s.Rew.Chest != "" && e.Chests[s.Rew.Chest] == nil {
				c.fail("%s: cofre", s.ID)
			}
		}
	}
	return nil
}

// RegMats devuelve los materiales de una región ordenados por categoría (1-4).
func (ct *Content) RegMats(reg string) []*Material {
	var out []*Material
	for _, m := range ct.Materials {
		if m.Reg != nil && *m.Reg == reg {
			out = append(out, m)
		}
	}
	return out
}

// ---- Códice ----

type Codex struct {
	Books map[string]struct {
		Name  string   `json:"name"`
		Reg   string   `json:"reg"`
		Pages []string `json:"pages"`
	}
	Tips []string
}

func (ct *Content) loadCodex(c *comp) error {
	var r struct {
		Pages map[string]struct {
			Name  string   `json:"name"`
			Reg   string   `json:"reg"`
			Pages []string `json:"pages"`
		} `json:"pages"`
		Tips []string `json:"tips"`
	}
	if err := ct.raw("codice", &r); err != nil {
		return err
	}
	ct.Books, ct.Tips = r.Pages, r.Tips
	for _, s := range ct.Secrets {
		if s.Rew.Codex != "" {
			b, ok := ct.Books[s.Rew.Codex]
			if !ok || len(b.Pages) != s.N {
				c.fail("%s: códice %q", s.ID, s.Rew.Codex)
			}
		}
	}
	for _, u := range ct.Uniques {
		k, v, _ := strings.Cut(u.Src, ":")
		switch k {
		case "boss":
			if ct.Bosses[v] == nil {
				c.fail("%s: origen %q", u.ID, u.Src)
			}
		case "mundo":
			if ct.RegionBy[v] == nil {
				c.fail("%s: origen %q", u.ID, u.Src)
			}
		case "secreto", "ancestral":
		default:
			c.fail("%s: origen %q", u.ID, u.Src)
		}
	}
	return nil
}
