package rpg

import (
	"math/rand"

	"forja/internal/content"
)

// KitOpt ajusta el equipo de referencia.
type KitOpt struct {
	Rar, Plus int // -1/0: según nivel
	Naked     bool
	Rank      int
}

// Kit genera un personaje de referencia con el equipo esperable a su nivel (pruebas, equilibrio y JcJ normalizado).
func Kit(g *Gen, rng *rand.Rand, class string, lvl int, o KitOpt) (*Char, []*Item) {
	ct := g.ct
	c := ct.Classes[class]
	ch := NewChar(ct, class, c.Name, Look{})
	ch.Lvl = lvl
	ch.DefaultLoad(ct)
	// talentos repartidos por la rama principal y luego las demás
	pts := TalentPoints(ct, lvl)
	for again := true; again && pts > 0; {
		again = false
		for b := range c.Tree {
			for i, n := range c.Tree[b].Nodes {
				if pts == 0 {
					break
				}
				if ch.Talents[b][i] >= n.Max {
					continue
				}
				ch.Talents[b][i]++
				if CheckTalents(ct, c, lvl, ch.Talents) != nil {
					ch.Talents[b][i]--
					continue
				}
				pts--
				again = true
			}
		}
	}
	rk := o.Rank
	if rk == 0 {
		rk = 1 + lvl/14
	}
	for _, s := range c.Skills {
		if lvl >= s.Lvl {
			ch.Skills[s.ID] = &SkillSt{R: min(rk, ct.Eco.Prog.SkillRanks), A: 1}
		}
	}
	if o.Naked {
		return ch, nil
	}
	rar, plus := o.Rar, o.Plus
	if rar == 0 {
		rar = kitRar(lvl)
	}
	if plus == 0 {
		plus = min(lvl/9, 11)
	}
	var its []*Item
	for i, s := range EquipSlots {
		r := rar
		if i%3 == 2 && r > 0 { // equipo desigual, como el de verdad
			r--
		}
		it := g.Item(rng, r, max(1, lvl-1-rng.Intn(4)), s, c, "")
		it.Plus = min(plus, ct.Items.Rarities[it.Rar].MaxPlus)
		it.Eq = s
		its = append(its, it)
	}
	return ch, its
}

func kitRar(l int) int {
	switch {
	case l < 6:
		return 0
	case l < 15:
		return 1
	case l < 35:
		return 2
	case l < 70:
		return 3
	}
	return 4
}

// Starter: el equipo con el que nace un héroe de esa clase.
func Starter(g *Gen, rng *rand.Rand, c *content.Class) []*Item {
	var its []*Item
	for _, s := range []string{"arma", "secundaria", "pecho", "pantalones", "botas"} {
		var it *Item
		if d := g.base(rng, s, c.Weapons[0], 1); s == "arma" && d != nil { // siempre el arma con la que se presenta la clase
			it = g.Make(rng, d, 0, 1)
		} else {
			it = g.Item(rng, 0, 1, s, c, "bosque")
		}
		it.Eq, it.Q, it.New = s, 10, false
		its = append(its, it)
	}
	return its
}
