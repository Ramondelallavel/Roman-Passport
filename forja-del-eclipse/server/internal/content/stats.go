package content

import "fmt"

// Stat identifica una estadística numérica del juego.
type Stat uint8

const (
	Atk Stat = iota
	Def
	HP
	AtkP
	DefP
	HPP
	Crit
	CritD
	AS
	MS
	CDR
	LS
	Pen
	Dmg
	DmgBoss
	DmgElite
	DFis
	DFue
	DHie
	DRay
	DSom
	DLuz
	DNat
	RFis
	RFue
	RHie
	RRay
	RSom
	RLuz
	RNat
	RAll
	Eva
	Blk
	BlkP
	Regen
	RegenP
	Res
	Area
	HealP
	ShP
	Brk
	MF
	Gold
	XP
	Thorns
	Dur
	Dot
	Summ
	Red
	HealIn
	Hit
	// Estadísticas especiales (solo talentos, poderes y constelación).
	PierceAdd
	DashAdd
	CdrUlt
	SummDur
	SummMax
	Pot
	PotAdd
	ChestGold
	Aggro
	ForgeAdd
	NoTrap
	MsOoc
	DodgeAdd
	DodgeCd
	Reveal
	Coop
	Revive
	Honor
	ResMax
	DotSpd
	NStats
)

var statNames = map[string]Stat{
	"atk": Atk, "def": Def, "hp": HP, "atk%": AtkP, "def%": DefP, "hp%": HPP, "crit": Crit, "critd": CritD, "as": AS, "ms": MS, "cdr": CDR, "ls": LS,
	"pen": Pen, "dmg": Dmg, "dmg_boss": DmgBoss, "dmg_elite": DmgElite, "d_fis": DFis, "d_fue": DFue, "d_hie": DHie, "d_ray": DRay, "d_som": DSom,
	"d_luz": DLuz, "d_nat": DNat, "r_fis": RFis, "r_fue": RFue, "r_hie": RHie, "r_ray": RRay, "r_som": RSom, "r_luz": RLuz, "r_nat": RNat, "r_all": RAll,
	"eva": Eva, "blk": Blk, "blkp": BlkP, "regen": Regen, "regen%": RegenP, "res": Res, "area": Area, "healp": HealP, "shp": ShP, "brk": Brk, "mf": MF,
	"gold": Gold, "xp": XP, "thorns": Thorns, "dur": Dur, "dot": Dot, "summ": Summ, "red": Red, "healin": HealIn, "hit": Hit,
	"pierce+": PierceAdd, "dash+": DashAdd, "cdr_ult": CdrUlt, "summ_dur": SummDur, "summ_max": SummMax, "pot": Pot, "pot+": PotAdd, "chest_gold": ChestGold,
	"aggro-": Aggro, "forge+": ForgeAdd, "notrap": NoTrap, "ms_ooc": MsOoc, "dodge+": DodgeAdd, "dodge_cd": DodgeCd, "reveal": Reveal, "coop": Coop,
	"revive": Revive, "honor": Honor, "res_max": ResMax, "dot_spd": DotSpd,
}

// StatByName devuelve la estadística por su clave de contenido.
func StatByName(n string) (Stat, bool) { s, ok := statNames[n]; return s, ok }

var nombreStat = func() (out [NStats]string) {
	for k, v := range statNames {
		out[v] = k
	}
	return
}()

// StatName devuelve la clave de contenido de una estadística.
func StatName(s Stat) string {
	if int(s) < len(nombreStat) && nombreStat[s] != "" {
		return nombreStat[s]
	}
	return "?"
}

// Name es la clave de contenido de la estadística.
func (s Stat) Name() string { return StatName(s) }

// Stats es un vector completo de estadísticas.
type Stats [NStats]float64

// Mod es un modificador aditivo de una estadística.
type Mod struct {
	S Stat
	V float64
}

func (st *Stats) Add(ms []Mod, mult float64) {
	for _, m := range ms {
		st[m.S] += m.V * mult
	}
}

func compMods(m map[string]float64) ([]Mod, error) {
	if len(m) == 0 {
		return nil, nil
	}
	out := make([]Mod, 0, len(m))
	for i := Stat(0); i < NStats; i++ {
		n := StatName(i)
		if v, ok := m[n]; ok {
			out = append(out, Mod{i, v})
		}
	}
	if len(out) != len(m) {
		return nil, fmt.Errorf("estadística desconocida en %v", m)
	}
	return out, nil
}

// Elem es un tipo de daño.
type Elem uint8

const (
	Fis Elem = iota
	Fue
	Hie
	Ray
	Som
	Luz
	Nat
	NElem
)

var elemNames = [NElem]string{"fis", "fue", "hie", "ray", "som", "luz", "nat"}

func (e Elem) String() string { return elemNames[e] }

func elemOf(s string) (Elem, error) {
	if s == "" {
		return Fis, nil
	}
	for i, n := range elemNames {
		if n == s {
			return Elem(i), nil
		}
	}
	return Fis, fmt.Errorf("elemento desconocido %q", s)
}

// ElemByName devuelve un elemento por su id.
func ElemByName(s string) (Elem, bool) {
	e, err := elemOf(s)
	return e, err == nil
}
