package juego

import (
	"fmt"

	"forja/internal/content"
	"forja/internal/rpg"
)

// da entrega un botín ya sorteado.
func (t *Tx) da(d *rpg.Drops, que string) error {
	if d == nil {
		return nil
	}
	if err := t.Da("oro", d.Gold); err != nil {
		return err
	}
	for _, k := range ordena(d.Cur) {
		if err := t.Da(k, d.Cur[k]); err != nil {
			return err
		}
	}
	for _, k := range ordena(d.Mats) {
		if err := t.DaMat(k, d.Mats[k]); err != nil {
			return err
		}
	}
	for _, it := range d.Items {
		if err := t.DaItem(it, que); err != nil {
			return err
		}
	}
	return nil
}

var rarezas = map[string]int{"comun": 0, "poco_comun": 1, "rara": 2, "epica": 3, "legendaria": 4, "mitica": 5, "ancestral": 6}

// regionDe es la región que corresponde a un nivel.
func (j *Juego) regionDe(lvl int) *content.Region {
	g := j.C.Regions[0]
	for _, x := range j.C.Regions {
		if lvl >= x.Lvl[0] {
			g = x
		}
	}
	return g
}

// Premio entrega un paquete de recompensas a la cuenta (y al héroe, si lo hay).
func (t *Tx) Premio(ch *rpg.Char, r *content.Reward, que string) error {
	for _, k := range ordena(r.Cur) {
		if err := t.Da(k, r.Cur[k]); err != nil {
			return err
		}
	}
	for _, k := range ordena(r.Mat) {
		if err := t.DaMat(k, r.Mat[k]); err != nil {
			return err
		}
	}
	lvl := 1
	var cl *content.Class
	if ch != nil {
		lvl, cl = ch.Lvl, t.J.C.Classes[ch.Class]
	} else {
		n, err := t.nivelCuenta()
		if err != nil {
			return err
		}
		lvl = n
	}
	if i := r.Item; i != nil {
		il := i.ILvl
		if il == 0 {
			il = lvl
		}
		il = min(il, rpg.MaxILvl)
		var it *rpg.Item
		if d := t.J.C.Defs[i.Def]; d != nil {
			it = t.J.G.Make(t.Rng, d, max(0, i.Rar), il)
		} else if i.Rar >= 6 {
			it = t.J.G.Ancestral(t.Rng, cl, lvl, i.Slot)
		} else {
			it = t.J.G.Item(t.Rng, i.Rar, il, i.Slot, cl, "")
		}
		if err := t.DaItem(it, que); err != nil {
			return err
		}
	}
	if r.Chest != "" {
		if err := t.cofre(ch, r.Chest, lvl, "", 0, que); err != nil {
			return err
		}
	}
	g := t.gan()
	if r.Cos != "" && !tiene(t.D.Cos, r.Cos) {
		t.D.Cos = append(t.D.Cos, r.Cos)
		g.Otr = append(g.Otr, t.J.C.Cosmetics[r.Cos].Name)
	}
	if r.Title != "" && !tiene(t.D.Tit, r.Title) {
		t.D.Tit = append(t.D.Tit, r.Title)
		g.Otr = append(g.Otr, "Título: "+t.J.C.Titles[r.Title].Name)
	}
	if r.Slots > 0 {
		t.D.Bol += r.Slots
		g.Otr = append(g.Otr, fmt.Sprintf("+%d huecos de bolsa", r.Slots))
	}
	if r.CharSlot > 0 {
		t.D.Ran += r.CharSlot
		g.Otr = append(g.Otr, fmt.Sprintf("+%d ranura de héroe", r.CharSlot))
	}
	if r.Respec > 0 {
		t.D.Rei += r.Respec
		g.Otr = append(g.Otr, fmt.Sprintf("+%d reinicio de talentos", r.Respec))
	}
	if r.XP > 0 {
		if err := t.ganaXP(ch, r.XP); err != nil {
			return err
		}
	}
	if r.SXP > 0 {
		t.xpTemporada(r.SXP)
	}
	return nil
}

// cofre abre un cofre y entrega su contenido.
func (t *Tx) cofre(ch *rpg.Char, kind string, lvl int, reg string, mf float64, que string) error {
	if t.J.C.Chests[kind] == nil {
		return fmt.Errorf("cofre %q", kind)
	}
	if reg == "" {
		reg = t.J.regionDe(lvl).ID
	}
	var cl *content.Class
	if ch != nil {
		cl = t.J.C.Classes[ch.Class]
	}
	if g := t.gan(); g.Cof == "" || t.J.C.Chests[kind].MF > t.J.C.Chests[g.Cof].MF {
		g.Cof = kind
	}
	return t.da(t.J.G.Chest(t.Rng, kind, min(lvl, rpg.MaxILvl), reg, cl, mf, 0, &t.D.Pie), que)
}
