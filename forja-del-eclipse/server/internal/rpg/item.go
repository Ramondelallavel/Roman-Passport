// Package rpg contiene las reglas puras de progresión: objetos, forja, botín, talentos y hoja de combate.
// No accede a la red ni a la base de datos; todas las decisiones aleatorias reciben su generador.
package rpg

import (
	"math"
	"strings"

	"forja/internal/content"
)

// MaxILvl es el nivel de objeto más alto posible.
const MaxILvl = 110

// Roll es un afijo con su calidad (0..1000).
type Roll struct {
	I string `json:"i"`
	Q int    `json:"q"`
}

// Item es un objeto concreto en poder de un jugador.
type Item struct {
	ID     int64    `json:"id"`
	Def    string   `json:"d"`
	Rar    int      `json:"r"`
	ILvl   int      `json:"l"`
	Plus   int      `json:"p,omitempty"`
	Q      int      `json:"q"` // calidad 0..20 → 90 %..110 %
	Aff    []Roll   `json:"a,omitempty"`
	Ench   string   `json:"e,omitempty"`
	EnchT  int      `json:"et,omitempty"`
	Sock   int      `json:"s,omitempty"`
	Gems   []string `json:"g,omitempty"` // "g_rubi:2"; "" = hueco vacío
	Pity   int      `json:"y,omitempty"` // milésimas de probabilidad acumulada
	Serial int64    `json:"n,omitempty"` // número de serie (ancestrales)
	By     string   `json:"b,omitempty"` // quién la forjó
	Eq     string   `json:"eq,omitempty"`
	Lock   bool     `json:"k,omitempty"`
	New    bool     `json:"w,omitempty"`
	Stash  bool     `json:"st,omitempty"`
	Char   int64    `json:"c,omitempty"`
}

// EquipSlots son las doce ranuras de equipamiento.
var EquipSlots = []string{"arma", "secundaria", "yelmo", "hombreras", "pecho", "guantes", "pantalones", "botas", "amuleto", "anillo1", "anillo2", "reliquia"}

// Fits indica si una pieza de la ranura def encaja en la ranura eq.
func Fits(def, eq string) bool {
	if def == "anillo" {
		return eq == "anillo1" || eq == "anillo2"
	}
	return def == eq
}

func clamp(v, a, b float64) float64 { return math.Max(a, math.Min(b, v)) }

func curvAtk(l float64) float64 { return 3.4 + 1.15*l + 0.0195*l*l }
func curvHP(l float64) float64  { return 14 + 1.6*l + 0.032*l*l }
func curvDef(l float64) float64 { return 2.2 + 0.75*l }
func pctK(l float64) float64    { return 0.4 + 0.6*math.Min(1.1, l/100) }

// PlusGain es la mejora acumulada de la estadística principal por nivel de forja.
func PlusGain(ct *content.Content, plus int) float64 {
	g := 0.0
	for i := 0; i < plus && i < len(ct.Eco.Forge.Gain); i++ {
		g += ct.Eco.Forge.Gain[i]
	}
	return g
}

// AffBoost es la mejora de los afijos por alcanzar un hito de forja.
func AffBoost(plus int) float64 {
	switch {
	case plus >= 20:
		return 1.35
	case plus >= 15:
		return 1.2
	case plus >= 10:
		return 1.1
	}
	return 1
}

// DefOf devuelve la definición de un objeto.
func (it *Item) DefOf(ct *content.Content) *content.ItemDef { return ct.Items.Defs[it.Def] }

// Req es el nivel necesario para equipar el objeto.
func (it *Item) Req() int {
	r := it.ILvl - 2
	if r < 1 {
		r = 1
	}
	if r > 100 {
		r = 100
	}
	return r
}

// Line es una estadística calculada de un objeto.
type Line struct {
	S content.Stat
	V float64
	K string // p principal · i implícito · f fija · a afijo · e encantamiento · g gema
	Q int
}

func mainOf(ct *content.Content, d *content.ItemDef) (map[string]float64, float64) {
	switch d.Slot {
	case "arma":
		return ct.Items.Main["arma"], ct.Items.Weapons[d.Type].Mult
	case "secundaria":
		if o := ct.Items.Offs[d.Type]; o != nil && len(o.Main) > 0 {
			return o.Main, 1
		}
	}
	return ct.Items.Main[d.Slot], 1
}

// AffVal es el valor de un afijo a un nivel de objeto y calidad.
func AffVal(a *content.Affix, ilvl, q int) float64 {
	l := float64(ilvl)
	v := a.Lo + (a.Hi-a.Lo)*float64(q)/1000
	if a.Flat {
		k := l / 100
		switch a.S {
		case content.Atk:
			k = curvAtk(l) / curvAtk(100)
		case content.Def:
			k = curvDef(l) / curvDef(100)
		case content.HP, content.Regen:
			k = curvHP(l) / curvHP(100)
		}
		return math.Max(1, math.Round(v*k))
	}
	return math.Max(0.1, math.Round(v*pctK(l)*10)/10)
}

// Lines calcula todas las estadísticas del objeto.
func (it *Item) Lines(ct *content.Content) []Line {
	d := it.DefOf(ct)
	if d == nil {
		return nil
	}
	var out []Line
	l := float64(it.ILvl)
	main, k := mainOf(ct, d)
	k *= ct.Items.Rarities[it.Rar].Mult * (0.9 + 0.01*float64(it.Q)) * (1 + PlusGain(ct, it.Plus))
	aw := ct.Items.ArmorW[d.Type]
	for _, s := range []struct {
		n string
		s content.Stat
		f func(float64) float64
	}{{"atk", content.Atk, curvAtk}, {"def", content.Def, curvDef}, {"hp", content.HP, curvHP}} {
		if f := main[s.n]; f > 0 {
			v := f * s.f(l) * k
			if w := aw[s.n]; w > 0 {
				v *= w
			}
			out = append(out, Line{s.s, math.Max(1, math.Round(v)), "p", 0})
		}
	}
	var m2 []content.Mod
	if d.Slot == "arma" {
		m2 = ct.Items.Weapons[d.Type].M2
	} else if d.Slot == "secundaria" {
		m2 = ct.Items.Offs[d.Type].M2
	}
	for _, m := range m2 {
		out = append(out, Line{m.S, math.Round(m.V*(0.5+0.5*math.Min(1.1, l/100))*10) / 10, "i", 0})
	}
	b := AffBoost(it.Plus)
	for _, m := range d.Fix {
		out = append(out, Line{m.S, math.Round(m.V*b*10) / 10, "f", 0})
	}
	for _, a := range it.Aff {
		if x := ct.Items.AffixBy[a.I]; x != nil {
			v := AffVal(x, it.ILvl, a.Q) * b
			if x.Flat {
				v = math.Round(v)
			} else {
				v = math.Round(v*10) / 10
			}
			out = append(out, Line{x.S, v, "a", a.Q})
		}
	}
	if e := ct.Items.Enchants[it.Ench]; e != nil && it.EnchT >= 1 && it.EnchT <= len(e.V) {
		out = append(out, Line{e.S, e.V[it.EnchT-1], "e", 0})
	}
	for _, g := range it.Gems {
		if gd, t := ParseGem(ct, g); gd != nil {
			out = append(out, Line{gd.S, gd.V[t], "g", 0})
		}
	}
	return out
}

// ParseGem separa "g_rubi:2" en su definición y calidad.
func ParseGem(ct *content.Content, s string) (*content.GemDef, int) {
	i := strings.IndexByte(s, ':')
	if i < 0 || i+1 >= len(s) {
		return nil, 0
	}
	g := ct.Items.Gems[s[:i]]
	if g == nil || len(s) != i+2 {
		return nil, 0
	}
	t := int(s[i+1] - '0')
	if t < 0 || t >= len(g.V) {
		return nil, 0
	}
	return g, t
}

// Power es la puntuación de poder del objeto.
func (it *Item) Power(ct *content.Content) int {
	d := it.DefOf(ct)
	if d == nil {
		return 0
	}
	w := 1.0
	switch d.Slot {
	case "arma":
		w = 2.2
	case "pecho":
		w = 1.3
	case "secundaria", "yelmo", "pantalones":
		w = 1.1
	case "anillo":
		w = 0.8
	}
	aff := 0.0
	for _, a := range it.Aff {
		aff += 0.02 + 0.03*float64(a.Q)/1000
	}
	aff += 0.045 * float64(len(d.Fix))
	if d.Pow != nil || d.Set != "" {
		aff += 0.08
	}
	if it.Ench != "" {
		aff += 0.02 * float64(it.EnchT)
	}
	for _, g := range it.Gems {
		if _, t := ParseGem(ct, g); g != "" {
			aff += 0.015 * float64(t+1)
		}
	}
	base := 5 + float64(it.ILvl)*1.6
	return int(math.Round(base * w * ct.Items.Rarities[it.Rar].Mult * (0.9 + 0.01*float64(it.Q)) * (1 + PlusGain(ct, it.Plus)) * (1 + aff)))
}

// CanEquip comprueba si una clase puede llevar el objeto.
func CanEquip(ct *content.Content, c *content.Class, d *content.ItemDef) bool {
	if d == nil || (d.Cls != "" && d.Cls != c.ID) {
		return false
	}
	switch d.Slot {
	case "arma":
		for _, w := range c.Weapons {
			if w == d.Type {
				return true
			}
		}
		return false
	case "secundaria":
		return d.Type == c.Off
	case "amuleto", "anillo", "reliquia":
		return true
	}
	return d.Type == c.Armor
}

// Name es el nombre visible del objeto (los corrientes incorporan su mejor afijo).
func (it *Item) Name(ct *content.Content) string {
	d := it.DefOf(ct)
	if d == nil {
		return "?"
	}
	return d.Name
}

// SellGold es el oro que se obtiene al venderlo.
func (it *Item) SellGold(ct *content.Content) int64 {
	k := []float64{1, 1.8, 3.5, 8, 24, 70, 260}[it.Rar]
	l := float64(it.ILvl)
	return int64(math.Round((3 + 0.9*l + 0.012*l*l) * k * (1 + 0.06*float64(it.Plus))))
}
