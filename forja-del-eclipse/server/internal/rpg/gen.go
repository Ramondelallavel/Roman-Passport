package rpg

import (
	"fmt"
	"math"
	"math/rand"
	"sort"
	"strings"

	"forja/internal/content"
)

// Pity son los contadores de mala suerte de una cuenta.
type Pity struct {
	Leg int `json:"l"`
	Mit int `json:"m"`
	Anc int `json:"a"`
}

// Src describe el origen de un botín.
type Src struct {
	Rule   string // mob, elite, champion, jefe, region, mundial, secreto, gremio, evento
	Lvl    int
	Reg    string
	Class  *content.Class
	MF     float64 // fortuna del héroe
	Gold   float64 // oro extra (%)
	Diff   int
	Boss   string
	GoldX  float64 // tesoros
	Fosa   bool
	Share  float64 // multiplicador de participación (0 = 1)
	EvDrop float64
}

// Drops es el resultado de una tirada de botín.
type Drops struct {
	Gold  int64            `json:"g,omitempty"`
	Items []*Item          `json:"i,omitempty"`
	Mats  map[string]int64 `json:"m,omitempty"` // incluye gemas "g_rubi:0"
	Cur   map[string]int64 `json:"c,omitempty"`
}

func (d *Drops) mat(id string, n int64) {
	if n <= 0 {
		return
	}
	if d.Mats == nil {
		d.Mats = map[string]int64{}
	}
	d.Mats[id] += n
}

func (d *Drops) cur(id string, n int64) {
	if n <= 0 {
		return
	}
	if d.Cur == nil {
		d.Cur = map[string]int64{}
	}
	d.Cur[id] += n
}

// Empty indica que no hay nada que repartir.
func (d *Drops) Empty() bool {
	return d.Gold == 0 && len(d.Items) == 0 && len(d.Mats) == 0 && len(d.Cur) == 0
}

// Merge suma otro botín.
func (d *Drops) Merge(o *Drops) {
	d.Gold += o.Gold
	d.Items = append(d.Items, o.Items...)
	for k, v := range o.Mats {
		d.mat(k, v)
	}
	for k, v := range o.Cur {
		d.cur(k, v)
	}
}

// index agrupa las definiciones de objetos para sortear con rapidez.
type index struct {
	bases map[string][]*content.ItemDef // ranura/tipo → por nivel
	boss  map[string][]*content.ItemDef
	mundo map[string][]*content.ItemDef
	maz   [5][]*content.ItemDef // conjuntos por dificultad mínima
	secr  []*content.ItemDef
	anc   []*content.ItemDef
}

// Gen sortea objetos y botines a partir del contenido.
type Gen struct {
	ct *content.Content
	ix index
}

// NewGen prepara un generador (es de solo lectura y puede compartirse).
func NewGen(ct *content.Content) *Gen {
	g := &Gen{ct: ct, ix: index{bases: map[string][]*content.ItemDef{}, boss: map[string][]*content.ItemDef{}, mundo: map[string][]*content.ItemDef{}}}
	for _, b := range ct.Items.Bases {
		k := b.Slot + "/" + b.Type
		g.ix.bases[k] = append(g.ix.bases[k], b)
	}
	for _, l := range g.ix.bases {
		sort.SliceStable(l, func(i, j int) bool { return l[i].ILvl < l[j].ILvl })
	}
	for _, l := range [][]*content.ItemDef{ct.Items.Uniques, ct.Items.SetItems} {
		for _, d := range l {
			k, v, _ := strings.Cut(d.Src, ":")
			switch k {
			case "boss":
				g.ix.boss[v] = append(g.ix.boss[v], d)
			case "mundo":
				g.ix.mundo[v] = append(g.ix.mundo[v], d)
			case "mazmorra":
				n := int(v[0] - '0')
				g.ix.maz[n] = append(g.ix.maz[n], d)
			case "infernal":
				g.ix.maz[3] = append(g.ix.maz[3], d)
			case "secreto":
				g.ix.secr = append(g.ix.secr, d)
			case "ancestral":
				g.ix.anc = append(g.ix.anc, d)
			default:
				panic(fmt.Sprintf("origen desconocido %q en %s", d.Src, d.ID))
			}
		}
	}
	return g
}

// mfCap: la fortuna rinde más cuanto más rara es la pieza (con rendimiento decreciente).
var mfCap = [7]float64{0, 0, 250, 400, 600, 800, 0}

// RollRarity sortea una rareza (0..5).
func (g *Gen) RollRarity(rng *rand.Rand, lvl int, mf float64, minRar int) int {
	mf = math.Max(0, mf)
	var w [7]float64
	sum := 0.0
	for r := 0; r <= 5; r++ {
		if r < minRar || (lvl < g.ct.Eco.Loot.MinLvl[r] && r > minRar) {
			continue
		}
		x := g.ct.Items.Rarities[r].W
		switch {
		case r == 0:
			x /= 1 + mf/200
		case r == 1:
			x /= 1 + mf/400
		default:
			x *= 1 + mf*mfCap[r]/(mf+mfCap[r])/100
		}
		w[r] = x
		sum += x
	}
	if sum <= 0 {
		return min(minRar, 5)
	}
	t := rng.Float64() * sum
	for r := 0; r <= 5; r++ {
		if t -= w[r]; t < 0 && w[r] > 0 {
			return r
		}
	}
	return max(0, minRar)
}

var slotW = []struct {
	s string
	w float64
}{{"arma", 15}, {"secundaria", 9}, {"yelmo", 9}, {"hombreras", 8}, {"pecho", 9}, {"guantes", 8}, {"pantalones", 9}, {"botas", 8}, {"amuleto", 7}, {"anillo", 11}, {"reliquia", 7}}

func (g *Gen) randSlot(rng *rand.Rand) string {
	t := rng.Float64() * 100
	for _, x := range slotW {
		if t -= x.w; t < 0 {
			return x.s
		}
	}
	return "anillo"
}

var armorSlots = []string{"yelmo", "hombreras", "pecho", "guantes", "pantalones", "botas"}
var armorTypes = []string{"tela", "ligera", "media", "pesada"}

// typeFor elige el tipo de objeto para una ranura; si c no es nil será utilizable por esa clase.
func (g *Gen) typeFor(rng *rand.Rand, slot string, c *content.Class) string {
	switch slot {
	case "arma":
		if c != nil {
			return c.Weapons[rng.Intn(len(c.Weapons))]
		}
		x := g.ct.ClassL[rng.Intn(len(g.ct.ClassL))]
		return x.Weapons[rng.Intn(len(x.Weapons))]
	case "secundaria":
		if c != nil {
			return c.Off
		}
		return g.ct.ClassL[rng.Intn(len(g.ct.ClassL))].Off
	case "amuleto", "anillo", "reliquia":
		return "joya"
	}
	if c != nil {
		return c.Armor
	}
	return armorTypes[rng.Intn(4)]
}

func (g *Gen) base(rng *rand.Rand, slot, typ string, ilvl int) *content.ItemDef {
	l := g.ix.bases[slot+"/"+typ]
	var ok []*content.ItemDef
	best := 0
	for _, b := range l {
		if b.ILvl <= ilvl {
			best = b.ILvl
		}
	}
	for _, b := range l {
		if b.ILvl == best || (best == 0 && b.ILvl == l[0].ILvl) {
			ok = append(ok, b)
		}
	}
	if len(ok) == 0 {
		return nil
	}
	return ok[rng.Intn(len(ok))]
}

func (g *Gen) usable(l []*content.ItemDef, c *content.Class, lvl int, slot string) []*content.ItemDef {
	var out []*content.ItemDef
	for _, d := range l {
		if (c == nil || CanEquip(g.ct, c, d)) && d.ILvl <= lvl+4 && (slot == "" || d.Slot == slot) {
			out = append(out, d)
		}
	}
	return out
}

// Make crea un objeto concreto a partir de su definición.
func (g *Gen) Make(rng *rand.Rand, d *content.ItemDef, rar, ilvl int) *Item {
	if d.Rar >= 0 {
		rar = d.Rar
	}
	if d.Rar >= 0 && ilvl < d.ILvl {
		ilvl = d.ILvl
	}
	ilvl = max(1, min(MaxILvl, ilvl))
	it := &Item{Def: d.ID, Rar: rar, ILvl: ilvl, New: true}
	it.Q = int(math.Round(20 * math.Pow(rng.Float64(), 1.15)))
	if rar >= 4 && it.Q < 4 {
		it.Q = 4
	}
	n := g.ct.Items.Rarities[rar].Aff - len(d.Fix)
	if len(d.Fix) > 0 && n < 1 {
		n = 1
	}
	it.Aff = g.affixes(rng, d.Slot, rar, n, nil)
	return it
}

func (g *Gen) quality(rng *rand.Rand, rar int) int {
	lo := rar * 70
	return lo + int(float64(1000-lo)*math.Pow(rng.Float64(), 1.25)+0.5)
}

func (g *Gen) affixes(rng *rand.Rand, slot string, rar, n int, not map[string]bool) []Roll {
	used := map[string]bool{}
	for k := range not {
		used[k] = true
	}
	var out []Roll
	elem := false
	for k := range used {
		elem = elem || isElem(k)
	}
	for len(out) < n {
		sum := 0.0
		for _, a := range g.ct.Items.Affixes {
			if used[a.ID] || (a.In != nil && !a.In[slot]) || (elem && isElem(a.ID)) {
				continue
			}
			sum += a.W
		}
		if sum <= 0 {
			break
		}
		t := rng.Float64() * sum
		for _, a := range g.ct.Items.Affixes {
			if used[a.ID] || (a.In != nil && !a.In[slot]) || (elem && isElem(a.ID)) {
				continue
			}
			if t -= a.W; t <= 0 {
				used[a.ID] = true
				elem = elem || isElem(a.ID)
				out = append(out, Roll{a.ID, g.quality(rng, rar)})
				break
			}
		}
	}
	return out
}

// isElem: un objeto lleva como mucho un afijo de daño elemental.
func isElem(id string) bool {
	switch id {
	case "dfis", "dfue", "dhie", "dray", "dsom", "dluz", "dnat":
		return true
	}
	return false
}

// Item sortea un objeto con una rareza dada. smart: utilizable por la clase.
func (g *Gen) Item(rng *rand.Rand, rar, ilvl int, slot string, c *content.Class, reg string) *Item {
	switch slot {
	case "", "cualquiera", "any":
		slot = g.randSlot(rng)
	case "armadura":
		slot = armorSlots[rng.Intn(6)]
	case "joya":
		slot = []string{"amuleto", "anillo", "reliquia"}[rng.Intn(3)]
	case "anillo1", "anillo2":
		slot = "anillo"
	}
	if rar >= 4 && rng.Float64() < 0.6 { // legendarias y míticas con nombre propio
		var pool []*content.ItemDef
		for _, r := range g.ct.World.Regions {
			if reg == "" || r.ID == reg || rng.Float64() < 0.25 {
				pool = append(pool, g.ix.mundo[r.ID]...)
			}
		}
		pool = append(pool, g.ix.secr...)
		var l []*content.ItemDef
		for _, d := range g.usable(pool, c, ilvl, slot) {
			if d.Rar == rar {
				l = append(l, d)
			}
		}
		if len(l) > 0 {
			return g.Make(rng, l[rng.Intn(len(l))], rar, ilvl)
		}
	}
	d := g.base(rng, slot, g.typeFor(rng, slot, c), ilvl)
	if d == nil {
		d = g.ct.Items.Bases[0]
	}
	return g.Make(rng, d, rar, ilvl)
}

// Unique sortea un objeto con nombre de una lista (prefiere los utilizables).
func (g *Gen) pick(rng *rand.Rand, l []*content.ItemDef, c *content.Class, lvl int) *content.ItemDef {
	a := g.usable(l, c, lvl, "")
	if len(a) == 0 || rng.Float64() < 0.15 {
		a = g.usable(l, nil, lvl, "")
	}
	if len(a) == 0 {
		return nil
	}
	return a[rng.Intn(len(a))]
}

func (g *Gen) smart(rng *rand.Rand, c *content.Class) *content.Class {
	if rng.Float64() < 0.8 {
		return c
	}
	return nil
}

func (g *Gen) regMat(reg string, tier int) string {
	for _, m := range g.ct.RegMats(reg) {
		if m.Tier == tier {
			return m.ID
		}
	}
	return "piedra_forja"
}

func stoneFor(lvl, diff int) string {
	switch {
	case lvl >= 85 && diff >= 3:
		return "piedra_forja_estelar"
	case lvl >= 55 || (lvl >= 45 && diff >= 2):
		return "piedra_forja_maestra"
	case lvl >= 24:
		return "piedra_forja_sup"
	}
	return "piedra_forja"
}

func rnd(rng *rand.Rand, v float64) int64 {
	n := math.Floor(v)
	if rng.Float64() < v-n {
		n++
	}
	return int64(n)
}

func (g *Gen) gem(rng *rand.Rand, lvl int, bonus float64) string {
	gm := g.ct.Items.GemL[rng.Intn(len(g.ct.Items.GemL))]
	q := 0
	if lvl >= 40 && rng.Float64() < 0.35+bonus {
		q = 1
	}
	if lvl >= 75 && rng.Float64() < 0.18+bonus {
		q = 2
	}
	return fmt.Sprintf("%s:%d", gm.ID, q)
}

// Kill sortea el botín personal de un héroe por derrotar a un enemigo.
func (g *Gen) Kill(rng *rand.Rand, s *Src, pt *Pity) *Drops {
	ct := g.ct
	r := ct.Eco.Loot.Rules[s.Rule]
	out := &Drops{}
	if r == nil {
		return out
	}
	share := s.Share
	if share == 0 {
		share = 1
	}
	df := ct.World.Diffs[max(0, min(len(ct.World.Diffs)-1, s.Diff))]
	lvl := s.Lvl
	gx := s.GoldX
	if gx == 0 {
		gx = 1
	}
	gold := KillGold(lvl) * r.Gold * (0.8 + 0.4*rng.Float64()) * (1 + s.Gold/100) * math.Sqrt(df.Loot) * gx * share
	if s.Rule == "mob" && gx == 1 && rng.Float64() < 0.35 {
		gold = 0
	}
	out.Gold = rnd(rng, gold)
	mf := r.MF + s.MF + df.MF
	big := s.Rule != "mob" && s.Rule != "elite" && s.Rule != "champion"
	n := 0
	if big {
		n = int(rnd(rng, float64(r.N)*(0.75+0.25*df.Loot)*share))
		if n < 1 && share > 0.2 {
			n = 1
		}
	} else if rng.Float64() < r.P*math.Sqrt(df.Loot)*share {
		n = max(1, r.N)
	}
	for i := 0; i < n; i++ {
		mr := 0
		if big && i == 0 {
			mr = 2
		}
		rar := g.RollRarity(rng, lvl, mf, mr)
		if big && pt != nil {
			pt.Leg++
			pt.Mit++
			lp, mp := ct.Eco.Loot.Pity["legendaria"], ct.Eco.Loot.Pity["mitica"]
			if rar < 5 && mp > 0 && pt.Mit >= mp && lvl >= ct.Eco.Loot.MinLvl[5] {
				rar = 5
			} else if rar < 4 && lp > 0 && pt.Leg >= lp && lvl >= ct.Eco.Loot.MinLvl[4] {
				rar = 4
			}
		}
		it := g.Item(rng, rar, lvl, "", g.smart(rng, s.Class), s.Reg)
		if big && it.Rar >= 4 && s.Diff >= 2 && rng.Float64() < 0.5 { // piezas de conjunto en Pesadilla o superior
			var pool []*content.ItemDef
			for d := 2; d <= min(3, s.Diff); d++ {
				pool = append(pool, g.ix.maz[d]...)
			}
			if d := g.pick(rng, pool, s.Class, lvl); d != nil {
				it = g.Make(rng, d, d.Rar, lvl)
			}
		}
		g.note(pt, it)
		out.Items = append(out.Items, it)
	}
	// objetos propios del jefe
	if s.Boss != "" && len(g.ix.boss[s.Boss]) > 0 {
		p := r.Uniq * (0.8 + 0.2*df.Loot) * (1 + math.Min(1, s.MF/400)) * share
		if rng.Float64() < p {
			if d := g.pick(rng, g.ix.boss[s.Boss], s.Class, max(lvl, 200)); d != nil {
				it := g.Make(rng, d, d.Rar, lvl)
				g.note(pt, it)
				out.Items = append(out.Items, it)
			}
		}
	}
	if s.Rule == "secreto" && rng.Float64() < 0.35*share {
		if d := g.pick(rng, g.ix.secr, s.Class, lvl); d != nil {
			it := g.Make(rng, d, d.Rar, lvl)
			g.note(pt, it)
			out.Items = append(out.Items, it)
		}
	}
	// ancestrales
	if big && lvl >= ct.Eco.Loot.MinLvl[6] {
		p := 0.0
		switch {
		case s.Rule == "secreto":
			p = ct.Eco.Loot.AncestralP["secreto"]
		case s.Fosa:
			p = ct.Eco.Loot.AncestralP["fosa"]
		case s.Diff >= 4:
			p = ct.Eco.Loot.AncestralP["apocalipsis"]
		case s.Diff == 3:
			p = ct.Eco.Loot.AncestralP["infernal"]
		}
		if p > 0 && share > 0.5 {
			if pt != nil {
				pt.Anc++
			}
			ap := ct.Eco.Loot.Pity["ancestral"]
			if rng.Float64() < p || (pt != nil && ap > 0 && pt.Anc >= ap) {
				if it := g.Ancestral(rng, s.Class, lvl, ""); it != nil {
					if pt != nil {
						pt.Anc = 0
					}
					out.Items = append(out.Items, it)
				}
			}
		}
	}
	g.mats(rng, s, r, df, out, share)
	return out
}

func (g *Gen) note(pt *Pity, it *Item) {
	if pt == nil {
		return
	}
	if it.Rar >= 4 {
		pt.Leg = 0
	}
	if it.Rar >= 5 {
		pt.Mit = 0
	}
}

// Ancestral elige un arma ancestral para la clase.
func (g *Gen) Ancestral(rng *rand.Rand, c *content.Class, lvl int, slot string) *Item {
	var l []*content.ItemDef
	for _, d := range g.ix.anc {
		if (c == nil || CanEquip(g.ct, c, d)) && (slot == "" || d.Slot == slot) {
			l = append(l, d)
			if d.Slot == "arma" { // las armas pesan el doble que las joyas
				l = append(l, d)
			}
		}
	}
	if len(l) == 0 {
		if slot != "" { // no existen ancestrales de todas las ranuras
			return g.Ancestral(rng, c, lvl, "")
		}
		return nil
	}
	return g.Make(rng, l[rng.Intn(len(l))], 6, max(100, lvl))
}

func (g *Gen) mats(rng *rand.Rand, s *Src, r *content.LootRule, df *content.Difficulty, out *Drops, share float64) {
	lvl := s.Lvl
	reg := s.Reg
	if reg == "" {
		reg = g.ct.World.Regions[max(0, min(7, lvl/13))].ID
	}
	k := df.Loot * share
	p := func(x float64) bool { return rng.Float64() < x }
	switch s.Rule {
	case "mob":
		if p(r.Mat * share) {
			switch v := rng.Float64(); {
			case v < 0.62:
				out.mat(g.regMat(reg, 1), 1+rnd(rng, 0.4*k))
			case v < 0.86:
				out.mat(g.regMat(reg, 2), 1)
			default:
				out.mat("piedra_forja", 1+rnd(rng, 0.4*k))
			}
		}
	case "elite", "champion":
		m := 1.0
		if s.Rule == "champion" {
			m = 1.8
		}
		out.mat(g.regMat(reg, 1), 1+rnd(rng, m*k))
		out.mat(g.regMat(reg, 2), rnd(rng, 0.8*m*k))
		out.mat(g.regMat(reg, 3), rnd(rng, 0.22*m*k))
		out.mat(stoneFor(lvl, s.Diff), rnd(rng, 0.45*m*k))
		if p(0.06 * m * k) {
			out.mat("tomo_habilidad", 1)
		}
	default:
		m := map[string]float64{"jefe": 1, "region": 1.6, "mundial": 2.2, "secreto": 2, "gremio": 1.6, "evento": 1.5}[s.Rule]
		out.mat(g.regMat(reg, 2), 1+rnd(rng, 1.5*m*k))
		out.mat(g.regMat(reg, 3), 1+rnd(rng, 0.6*m*k))
		if s.Rule != "jefe" {
			out.mat(g.regMat(reg, 4), 1+rnd(rng, 0.35*(m-1)*k))
		}
		out.mat(stoneFor(lvl, s.Diff), 1+rnd(rng, 1.4*m*k))
		if lvl >= 24 {
			out.mat("piedra_forja", 2+rnd(rng, 2*m*k))
		}
		out.mat("tomo_habilidad", rnd(rng, 0.55*m*math.Sqrt(k)))
		if lvl >= 12 {
			out.mat("polvo_arcano", 1+rnd(rng, 1.5*m*k))
		}
		if lvl >= 22 {
			out.mat("esencia_arcana", rnd(rng, 0.7*m*k))
		}
		if lvl >= 18 && p(0.05*m*math.Sqrt(k)) {
			out.mat("punzon_vharn", 1)
		}
		if lvl >= 40 && (s.Rule != "jefe" || s.Diff >= 2) && p(0.22*m*math.Sqrt(k)) {
			out.mat("tomo_maestro", 1)
		}
		if lvl >= 45 && s.Diff >= 2 {
			out.mat("piedra_forja_maestra", rnd(rng, 0.9*m*k*0.6))
		}
		if lvl >= 70 && (s.Diff >= 3 || s.Rule == "mundial") {
			out.mat("piedra_forja_estelar", rnd(rng, 0.5*m*k*0.6))
		}
		if s.Rule == "mundial" && lvl >= 30 {
			out.mat("quintaesencia", 1)
		}
		if s.Diff >= 3 {
			out.cur("fragmentos", rnd(rng, 0.8*m))
		}
		if s.Diff >= 4 && p(0.05*m*share) {
			out.mat("alma_ancestral", 1)
		}
		if s.Boss == "x_vharn" {
			out.mat("alma_ancestral", 1)
		}
		if s.Rule == "secreto" {
			out.cur("fragmentos", 3+rnd(rng, 3))
			out.mat("punzon_vharn", rnd(rng, 0.3))
		}
		if s.Rule == "evento" {
			out.cur("fichas", 20+rnd(rng, 15*math.Sqrt(k)))
		}
	}
	if s.EvDrop > 0 && p(s.EvDrop*share) { // fichas del evento activo en cualquier enemigo
		out.cur("fichas", 1)
	}
	if p(r.Gem * math.Sqrt(k)) {
		out.mat(g.gem(rng, lvl, 0.05*float64(s.Diff)), 1)
	}
}

// Chest abre un cofre.
func (g *Gen) Chest(rng *rand.Rand, kind string, lvl int, reg string, c *content.Class, mf, goldPct float64, pt *Pity) *Drops {
	ch := g.ct.Eco.Chests[kind]
	out := &Drops{}
	if ch == nil {
		return out
	}
	out.Gold = rnd(rng, KillGold(lvl)*ch.Gold*(0.8+0.4*rng.Float64())*(1+goldPct/100))
	n := ch.N[0] + rng.Intn(ch.N[1]-ch.N[0]+1)
	for i := 0; i < n; i++ {
		mr := max(0, ch.MinRar-1) // el primero cumple la rareza prometida y los demás quedan, como poco, un grado por debajo
		if i == 0 {
			mr = ch.MinRar
		}
		for mr > 0 && lvl < g.ct.Eco.Loot.MinLvl[min(6, mr)] {
			mr--
		}
		rar := g.RollRarity(rng, lvl, ch.MF+mf, mr)
		if pt != nil && ch.MF >= 200 {
			pt.Leg++
			pt.Mit++
			if lp := g.ct.Eco.Loot.Pity["legendaria"]; rar < 4 && pt.Leg >= lp && lvl >= g.ct.Eco.Loot.MinLvl[4] {
				rar = 4
			}
		}
		it := g.Item(rng, rar, lvl, "", g.smart(rng, c), reg)
		g.note(pt, it)
		out.Items = append(out.Items, it)
	}
	if ch.Uniq > 0 && rng.Float64() < ch.Uniq {
		if d := g.pick(rng, g.ix.secr, c, lvl); d != nil {
			it := g.Make(rng, d, d.Rar, lvl)
			g.note(pt, it)
			out.Items = append(out.Items, it)
		}
	}
	if reg == "" {
		reg = g.ct.World.Regions[max(0, min(7, lvl/13))].ID
	}
	for i := 0; i < ch.Mats; i++ {
		switch v := rng.Float64(); {
		case v < 0.3:
			out.mat(g.regMat(reg, 1), 1+int64(rng.Intn(3)))
		case v < 0.55:
			out.mat(g.regMat(reg, 2), 1+int64(rng.Intn(2)))
		case v < 0.65 && ch.MF >= 60:
			out.mat(g.regMat(reg, 3), 1)
		case v < 0.88:
			out.mat(stoneFor(lvl, 0), 1+int64(rng.Intn(3)))
		default:
			if ch.MF >= 60 || rng.Float64() < 0.3 {
				out.mat("tomo_habilidad", 1)
			} else {
				out.mat("piedra_forja", 2)
			}
		}
	}
	if ch.MF >= 250 {
		if lvl >= 20 {
			out.mat("punzon_vharn", rnd(rng, 0.25))
		}
		if lvl >= 40 {
			out.mat("carbon_estelar", rnd(rng, 0.5))
			out.mat("quintaesencia", rnd(rng, 0.4))
		}
	}
	if rng.Float64() < ch.Gem {
		out.mat(g.gem(rng, lvl, 0.1), 1)
	}
	if ch.Gemas != nil {
		out.cur("gemas", ch.Gemas[0]+int64(rng.Intn(int(ch.Gemas[1]-ch.Gemas[0]+1))))
	}
	return out
}

// Node es el material de una veta o planta.
func (g *Gen) Node(rng *rand.Rand, lvl int, reg string) *Drops {
	out := &Drops{}
	out.mat(g.regMat(reg, 1), 2+int64(rng.Intn(3)))
	if rng.Float64() < 0.55 {
		out.mat(g.regMat(reg, 2), 1+int64(rng.Intn(2)))
	}
	if rng.Float64() < 0.06 {
		out.mat(g.regMat(reg, 3), 1)
	}
	if rng.Float64() < 0.35 {
		out.mat(stoneFor(lvl, 0), 1)
	}
	return out
}
