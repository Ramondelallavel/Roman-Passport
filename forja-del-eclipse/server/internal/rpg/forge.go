package rpg

import (
	"errors"
	"math"
	"math/rand"
	"sort"

	"forja/internal/content"
)

// Cost es el precio de una operación.
type Cost struct {
	Cur map[string]int64 `json:"c,omitempty"`
	Mat map[string]int64 `json:"m,omitempty"`
}

func gold(n int64) Cost { return Cost{Cur: map[string]int64{"oro": n}} }

func (c Cost) with(m map[string]int64) Cost {
	c.Mat = map[string]int64{}
	for k, v := range m {
		c.Mat[k] = v
	}
	return c
}

// Errores de forja.
var (
	ErrMax      = errors.New("ya está en su nivel máximo de forja")
	ErrRanura   = errors.New("ese encantamiento no sirve para esta pieza")
	ErrHuecos   = errors.New("no admite más huecos")
	ErrHueco    = errors.New("no hay huecos libres")
	ErrFusion   = errors.New("la fusión necesita tres objetos de la misma rareza (hasta legendaria)")
	ErrRitual   = errors.New("el Ritual exige una pieza mítica con mejora +12 o superior")
	ErrAfijo    = errors.New("ese afijo no existe")
	ErrMaterial = errors.New("materiales insuficientes")
)

// UpgradeCost calcula el precio de subir un nivel de forja.
func UpgradeCost(ct *content.Content, it *Item) (Cost, error) {
	f := &ct.Eco.Forge
	if it.Plus >= ct.Items.Rarities[it.Rar].MaxPlus || it.Plus >= len(f.Chance) {
		return Cost{}, ErrMax
	}
	p := float64(it.Plus + 1)
	l := float64(it.ILvl)
	g := f.Gold * f.GoldRar[it.Rar] * math.Pow(p, 1.35) * (1 + l/9 + l*l/2025)
	return gold(int64(math.Round(g))).with(map[string]int64{f.Stone[it.Plus]: f.Stones[it.Plus]}), nil
}

// UpgradeChance es la probabilidad de éxito (0..1) contando la compasión acumulada y el carbón.
func UpgradeChance(ct *content.Content, it *Item, coal int, bonus float64) float64 {
	f := &ct.Eco.Forge
	if it.Plus >= len(f.Chance) {
		return 0
	}
	c := f.Chance[it.Plus] + float64(it.Pity)/1000 + float64(coal)*f.Coal + bonus/100
	return math.Min(1, c)
}

// Upgrade intenta la mejora. El objeto nunca se rompe ni baja de nivel.
func Upgrade(ct *content.Content, rng *rand.Rand, it *Item, coal int, bonus float64) bool {
	ch := UpgradeChance(ct, it, coal, bonus)
	if rng.Float64() < ch {
		it.Plus++
		it.Pity = 0
		return true
	}
	it.Pity += int(math.Max(5, ct.Eco.Forge.Chance[it.Plus]*ct.Eco.Forge.Pity*1000))
	return false
}

// RerollCost es el precio de volver a tirar un afijo.
func RerollCost(ct *content.Content, it *Item) Cost {
	f := &ct.Eco.Forge.Reroll
	k := float64(it.Rar) / 2
	c := gold(int64(float64(f.Gold) * (1 + float64(it.ILvl)/8) * math.Max(0.5, k))).with(f.Mat)
	return c
}

// RerollOptions ofrece dos afijos alternativos para la posición i.
func (g *Gen) RerollOptions(rng *rand.Rand, it *Item, i int) ([]Roll, error) {
	if i < 0 || i >= len(it.Aff) {
		return nil, ErrAfijo
	}
	not := map[string]bool{}
	for j, a := range it.Aff {
		if j != i {
			not[a.I] = true
		}
	}
	d := it.DefOf(g.ct)
	return g.affixes(rng, d.Slot, it.Rar, 2, not), nil
}

// SocketCost es el precio de abrir un hueco.
func SocketCost(ct *content.Content, it *Item) (Cost, error) {
	f := &ct.Eco.Forge.Socket
	if it.Sock >= f.Max[it.Rar] {
		return Cost{}, ErrHuecos
	}
	k := float64(it.Sock + 1)
	c := gold(int64(float64(f.Gold) * k * (0.4 + float64(it.ILvl)/60)))
	m := map[string]int64{}
	for id, n := range f.Mat {
		m[id] = n * int64(it.Sock+1)
	}
	return c.with(m), nil
}

// AddSocket abre un hueco.
func AddSocket(it *Item) {
	it.Sock++
	for len(it.Gems) < it.Sock {
		it.Gems = append(it.Gems, "")
	}
}

// EnchantCost devuelve el rango y precio de un encantamiento.
func EnchantCost(ct *content.Content, it *Item, id string) (int, Cost, error) {
	e := ct.Items.Enchants[id]
	d := it.DefOf(ct)
	if e == nil || d == nil {
		return 0, Cost{}, ErrRanura
	}
	ok := false
	for _, s := range e.Slots {
		ok = ok || s == d.Slot
	}
	if !ok {
		return 0, Cost{}, ErrRanura
	}
	t := 0
	for i, x := range ct.Eco.Forge.Enchant.Tiers {
		if it.ILvl >= x.ILvl && i < len(e.V) {
			t = i + 1
		}
	}
	if t == 0 {
		return 0, Cost{}, ErrRanura
	}
	x := ct.Eco.Forge.Enchant.Tiers[t-1]
	return t, gold(x.Gold).with(x.Mat), nil
}

// FusionInfo valida la fusión de tres objetos y devuelve su precio y probabilidad.
func FusionInfo(ct *content.Content, its []*Item, shards bool) (Cost, float64, error) {
	f := &ct.Eco.Forge.Fusion
	if len(its) != f.N {
		return Cost{}, 0, ErrFusion
	}
	r := its[0].Rar
	for _, it := range its {
		if it.Rar != r {
			return Cost{}, 0, ErrFusion
		}
	}
	if r >= len(f.Chance) || f.Chance[r] <= 0 {
		return Cost{}, 0, ErrFusion
	}
	c := gold(f.Gold[r])
	ch := f.Chance[r]
	if shards && ch < 1 {
		c = c.with(map[string]int64{"esquirla_fusion": f.Shards * int64(r-1)})
		ch = 1
	}
	return c, ch, nil
}

// Fuse ejecuta la fusión: el resultado y, si falla, las esquirlas de consuelo.
func (g *Gen) Fuse(rng *rand.Rand, its []*Item, c *content.Class, chance float64) (*Item, int64) {
	r, lvl := its[0].Rar, 0
	slot := its[0].DefOf(g.ct).Slot
	for _, it := range its {
		lvl += it.ILvl
		if it.DefOf(g.ct).Slot != slot {
			slot = ""
		}
	}
	lvl = int(math.Round(float64(lvl) / float64(len(its))))
	if rng.Float64() < chance {
		return g.Item(rng, r+1, min(MaxILvl, lvl+1), slot, c, ""), 0
	}
	return nil, int64(2 + r)
}

// Salvage devuelve los materiales de un desguace.
func (g *Gen) Salvage(rng *rand.Rand, it *Item) *Drops {
	out := &Drops{}
	t := g.ct.Eco.Forge.Salvage[it.Rar]
	ks := make([]string, 0, len(t))
	for k := range t {
		ks = append(ks, k)
	}
	sort.Strings(ks)
	for _, k := range ks {
		r := t[k]
		out.mat(k, r[0]+int64(rng.Intn(int(r[1]-r[0]+1))))
	}
	// recupera la mitad de las piedras invertidas
	for i := 0; i < it.Plus; i++ {
		out.mat(g.ct.Eco.Forge.Stone[i], g.ct.Eco.Forge.Stones[i]/2)
	}
	for _, gm := range it.Gems {
		if gm != "" {
			out.mat(gm, 1)
		}
	}
	if n := g.ct.Eco.Forge.SalvageFrag[it.Rar]; n > 0 {
		out.cur("fragmentos", n)
	}
	return out
}

// RitualCost valida el Ritual de Forja Ancestral.
func RitualCost(ct *content.Content, it *Item, lvl int) (Cost, error) {
	f := &ct.Eco.Forge.Ritual
	if it.Rar != f.MinRar || it.Plus < f.MinPlus {
		return Cost{}, ErrRitual
	}
	if lvl < f.Lvl {
		return Cost{}, errors.New("necesitas nivel 90 para el Ritual de Forja Ancestral")
	}
	c := Cost{Cur: map[string]int64{"oro": f.Gold, "fragmentos": f.Fragmentos}}
	return c.with(f.Mat), nil
}

// Ritual transforma una pieza mítica en ancestral. Las armas y joyas principales despiertan como un arma de leyenda.
func (g *Gen) Ritual(rng *rand.Rand, it *Item, c *content.Class) *Item {
	d := it.DefOf(g.ct)
	n := g.Ancestral(rng, c, max(100, it.ILvl), d.Slot)
	if d.Slot == "amuleto" || d.Slot == "reliquia" || d.Slot == "arma" {
		if n != nil && (d.Slot != "arma" || CanEquip(g.ct, c, d)) {
			n.Plus = it.Plus
			n.Ench, n.EnchT = it.Ench, it.EnchT
			n.Sock, n.Gems = it.Sock, append([]string(nil), it.Gems...)
			return n
		}
	}
	x := *it
	x.Rar = 6
	x.ILvl = max(100, it.ILvl)
	x.Aff = append([]Roll(nil), it.Aff...)
	not := map[string]bool{}
	for i := range x.Aff {
		not[x.Aff[i].I] = true
		x.Aff[i].Q = min(1000, x.Aff[i].Q+150)
	}
	x.Aff = append(x.Aff, g.affixes(rng, d.Slot, 6, 1, not)...)
	x.New, x.Pity = true, 0
	return &x
}

// GemFuse convierte tres gemas iguales en una superior.
func GemFuse(ct *content.Content, id string) (string, Cost, error) {
	g, t := ParseGem(ct, id)
	if g == nil || t+1 >= len(g.V) {
		return "", Cost{}, errors.New("esa gema no puede fusionarse más")
	}
	c := gold([]int64{500, 3000, 15000, 70000}[t]).with(map[string]int64{id: int64(ct.Eco.Forge.GemFuse)})
	return id[:len(id)-1] + string(rune('0'+t+1)), c, nil
}

// RespecCost es el precio de reiniciar los talentos.
func RespecCost(lvl int) Cost {
	l := float64(lvl)
	return gold(int64(60 * math.Pow(l, 1.55)))
}

// SkillCost es el precio de subir una habilidad de rango r a r+1.
func SkillCost(ct *content.Content, r int) (Cost, error) {
	p := &ct.Eco.Prog
	if r < 1 || r > len(p.RanksCost) {
		return Cost{}, errors.New("la habilidad ya está al máximo")
	}
	m := "tomo_habilidad"
	if r > 5 {
		m = "tomo_maestro"
	}
	return gold(p.RanksGold[r-1]).with(map[string]int64{m: p.RanksCost[r-1]}), nil
}
