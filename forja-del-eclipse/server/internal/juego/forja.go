package juego

import (
	"fmt"

	"forja/internal/content"
	"forja/internal/rpg"
)

// Refundido son las opciones pendientes de elegir tras refundir un atributo.
type Refundido struct {
	It int64      `json:"it"`
	I  int        `json:"i"`
	O  []rpg.Roll `json:"o"`
}

// bonoForja es la probabilidad adicional de mejora del héroe elegido.
func (t *Tx) bonoForja() (float64, error) {
	ch, err := t.elegido()
	if err != nil || ch == nil {
		return 0, err
	}
	s, err := t.hojaDe(ch)
	if err != nil {
		return 0, err
	}
	return s.Base[content.ForgeAdd], nil
}

func (t *Tx) clase() (*content.Class, *rpg.Char, error) {
	ch, err := t.elegido()
	if err != nil {
		return nil, nil, err
	}
	if ch == nil {
		return nil, nil, no("Elige antes un héroe")
	}
	return t.J.C.Classes[ch.Class], ch, nil
}

// tocaObjeto guarda un objeto modificado y, si lo lleva alguien, recalcula su hoja.
func (t *Tx) tocaObjeto(it *rpg.Item) error {
	t.toca(it)
	if it.Eq == "" {
		return nil
	}
	ch, err := t.heroe(it.Char)
	if err != nil {
		return err
	}
	t.hoja[ch.ID] = true
	t.tocaHeroe(ch)
	return nil
}

type pItem struct {
	It int64  `json:"it"`
	I  int    `json:"i"`
	N  int    `json:"n"`
	ID string `json:"id"`
}

// InfoForja reúne precios y probabilidades de todo lo que puede hacerse con un objeto.
type InfoForja struct {
	Mej  *rpg.Cost            `json:"mej,omitempty"`
	Prob float64              `json:"prob"`
	Bono float64              `json:"bono"`
	Sig  *ItemVista           `json:"sig,omitempty"` // cómo quedaría con un nivel más
	Ref  *rpg.Cost            `json:"ref,omitempty"`
	Hue  *rpg.Cost            `json:"hue,omitempty"`
	Enc  map[string]*rpg.Cost `json:"enc,omitempty"`
	EncT int                  `json:"enct"`
	Rit  *rpg.Cost            `json:"rit,omitempty"`
	Des  map[string][2]int64  `json:"des,omitempty"` // lo que daría al desguazarlo
}

func opForjaInfo(t *Tx, p *pItem) error {
	it, err := t.objeto(p.It)
	if err != nil {
		return err
	}
	ct := t.J.C
	f := &InfoForja{Enc: map[string]*rpg.Cost{}, Des: map[string][2]int64{}}
	if f.Bono, err = t.bonoForja(); err != nil {
		return err
	}
	if c, e := rpg.UpgradeCost(ct, it); e == nil {
		f.Mej = &c
		f.Prob = rpg.UpgradeChance(ct, it, 0, f.Bono)
		x := *it
		x.Plus++
		f.Sig = t.J.Vista(&x)
	}
	if len(it.Aff) > 0 {
		c := rpg.RerollCost(ct, it)
		f.Ref = &c
	}
	if c, e := rpg.SocketCost(ct, it); e == nil {
		f.Hue = &c
	}
	for id := range ct.Enchants {
		if n, c, e := rpg.EnchantCost(ct, it, id); e == nil {
			c := c
			f.Enc[id], f.EncT = &c, n
		}
	}
	if ch, _ := t.elegido(); ch != nil {
		if c, e := rpg.RitualCost(ct, it, ch.Lvl); e == nil {
			f.Rit = &c
		}
	}
	for k, r := range ct.Forge.Salvage[it.Rar] {
		f.Des[k] = r
	}
	if n := ct.Forge.SalvageFrag[it.Rar]; n > 0 {
		f.Des["fragmentos"] = [2]int64{n, n}
	}
	t.S.Res = f
	return nil
}

func opMejorar(t *Tx, p *struct {
	It int64 `json:"it"`
	C  int   `json:"c"` // carbón estelar
}) error {
	it, err := t.objeto(p.It)
	if err != nil {
		return err
	}
	if p.C < 0 || p.C > 5 {
		return no("Como máximo cinco piezas de carbón")
	}
	c, err := rpg.UpgradeCost(t.J.C, it)
	if err != nil {
		return no("El objeto %s", err)
	}
	b, err := t.bonoForja()
	if err != nil {
		return err
	}
	if p.C > 0 {
		c.Mat["carbon_estelar"] += int64(p.C)
	}
	if err = t.Paga(c, 1); err != nil {
		return err
	}
	ok := rpg.Upgrade(t.J.C, t.Rng, it, p.C, b)
	if err = t.tocaObjeto(it); err != nil {
		return err
	}
	if ok {
		if err = t.hecho(nil, Hecho{T: "forge", ID: "mejorar", N: 1}); err != nil {
			return err
		}
		if err = t.hecho(nil, Hecho{T: "plus", N: int64(it.Plus)}); err != nil {
			return err
		}
		if err = t.anota(it, fmt.Sprintf("mejora +%d", it.Plus)); err != nil {
			return err
		}
	}
	t.S.Res = map[string]any{"ok": ok, "plus": it.Plus, "prob": rpg.UpgradeChance(t.J.C, it, 0, b)}
	return nil
}

func opRefundir(t *Tx, p *pItem) error {
	it, err := t.objeto(p.It)
	if err != nil {
		return err
	}
	ops, err := t.J.G.RerollOptions(t.Rng, it, p.I)
	if err != nil {
		return no("%s", err)
	}
	if err = t.Paga(rpg.RerollCost(t.J.C, it), 1); err != nil {
		return err
	}
	t.D.Ref = &Refundido{It: it.ID, I: p.I, O: ops}
	type op struct {
		I string  `json:"i"`
		S string  `json:"s"`
		V float64 `json:"v"`
		Q int     `json:"q"`
	}
	var l []op
	for _, o := range ops {
		a := t.J.C.AffixBy[o.I]
		l = append(l, op{o.I, a.Stat, rpg.AffVal(a, it.ILvl, o.Q) * rpg.AffBoost(it.Plus), o.Q})
	}
	t.suma("refundidos", 1)
	t.S.Res = map[string]any{"ops": l}
	return nil
}

func opRefundirElige(t *Tx, p *struct {
	K int `json:"k"` // 0 = conservar el actual
}) error {
	r := t.D.Ref
	if r == nil {
		return no("No hay ningún atributo pendiente")
	}
	t.D.Ref = nil
	if p.K <= 0 {
		return nil
	}
	if p.K > len(r.O) {
		return no("Opción no válida")
	}
	it, err := t.objeto(r.It)
	if err != nil {
		return err
	}
	if r.I >= len(it.Aff) {
		return no("Opción no válida")
	}
	it.Aff[r.I] = r.O[p.K-1]
	return t.tocaObjeto(it)
}

func opEngarce(t *Tx, p *pItem) error {
	it, err := t.objeto(p.It)
	if err != nil {
		return err
	}
	c, err := rpg.SocketCost(t.J.C, it)
	if err != nil {
		return no("El objeto %s", err)
	}
	if err = t.Paga(c, 1); err != nil {
		return err
	}
	rpg.AddSocket(it)
	return t.tocaObjeto(it)
}

func opGema(t *Tx, p *pItem) error {
	it, err := t.objeto(p.It)
	if err != nil {
		return err
	}
	if p.I < 0 || p.I >= len(it.Gems) {
		return no("Ese engarce no existe")
	}
	if p.ID != "" {
		if g, _ := rpg.ParseGem(t.J.C, p.ID); g == nil {
			return no("Gema no válida")
		}
		if err = t.Paga(rpg.Cost{Mat: map[string]int64{p.ID: 1}}, 1); err != nil {
			return err
		}
	}
	if old := it.Gems[p.I]; old != "" { // las gemas se recuperan intactas
		if err = t.DaMat(old, 1); err != nil {
			return err
		}
		t.S.Gan = nil
	}
	it.Gems[p.I] = p.ID
	if p.ID != "" {
		if err = t.hecho(nil, Hecho{T: "forge", ID: "engarzar", N: 1}); err != nil {
			return err
		}
	}
	return t.tocaObjeto(it)
}

func opGemaFusion(t *Tx, p *pItem) error {
	id, c, err := rpg.GemFuse(t.J.C, p.ID)
	if err != nil {
		return no("%s", err)
	}
	n := int64(max(1, p.N))
	if err = t.Paga(c, n); err != nil {
		return err
	}
	return t.DaMat(id, n)
}

func opEncantar(t *Tx, p *pItem) error {
	it, err := t.objeto(p.It)
	if err != nil {
		return err
	}
	n, c, err := rpg.EnchantCost(t.J.C, it, p.ID)
	if err != nil {
		return no("%s", err)
	}
	if it.Ench == p.ID && it.EnchT >= n {
		return no("Ya lleva ese encantamiento")
	}
	if err = t.Paga(c, 1); err != nil {
		return err
	}
	it.Ench, it.EnchT = p.ID, n
	if err = t.hecho(nil, Hecho{T: "forge", ID: "encantar", N: 1}); err != nil {
		return err
	}
	return t.tocaObjeto(it)
}

func opFusionar(t *Tx, p *struct {
	Its []int64 `json:"its"`
	E   bool    `json:"e"` // asegurar con esquirlas
}) error {
	l, err := t.objetosDe(p.Its, 3)
	if err != nil {
		return err
	}
	for _, it := range l {
		if err = t.libre(it); err != nil {
			return err
		}
	}
	c, prob, err := rpg.FusionInfo(t.J.C, l, p.E)
	if err != nil {
		return no("%s", err)
	}
	if err = t.Paga(c, 1); err != nil {
		return err
	}
	cl, _, err := t.clase()
	if err != nil {
		return err
	}
	for _, it := range l {
		if it.Plus > 0 { // las piedras invertidas se recuperan
			for i := 0; i < it.Plus; i++ {
				if err = t.DaMat(t.J.C.Forge.Stone[i], t.J.C.Forge.Stones[i]/2); err != nil {
					return err
				}
			}
		}
		for _, g := range it.Gems {
			if g != "" {
				if err = t.DaMat(g, 1); err != nil {
					return err
				}
			}
		}
		if err = t.borra(it, "fusion"); err != nil {
			return err
		}
	}
	it, esq := t.J.G.Fuse(t.Rng, l, cl, prob)
	if it != nil {
		if err = t.DaItem(it, "fusion"); err != nil {
			return err
		}
		if err = t.hecho(nil, Hecho{T: "forge", ID: "fusionar", N: 1}); err != nil {
			return err
		}
	} else if err = t.DaMat("esquirla_fusion", esq); err != nil {
		return err
	}
	t.S.Res = map[string]any{"ok": it != nil, "prob": prob}
	return nil
}

func opFusionInfo(t *Tx, p *struct {
	Its []int64 `json:"its"`
}) error {
	l, err := t.objetosDe(p.Its, 3)
	if err != nil {
		return err
	}
	a, pa, err := rpg.FusionInfo(t.J.C, l, false)
	if err != nil {
		return no("%s", err)
	}
	b, pb, err := rpg.FusionInfo(t.J.C, l, true)
	if err != nil {
		return no("%s", err)
	}
	t.S.Res = map[string]any{"c": a, "p": pa, "c2": b, "p2": pb, "r": l[0].Rar + 1}
	return nil
}

// opRitual es el Ritual de Forja Ancestral: el momento más raro y celebrado del juego.
func opRitual(t *Tx, p *pItem) error {
	it, err := t.objeto(p.It)
	if err != nil {
		return err
	}
	cl, ch, err := t.clase()
	if err != nil {
		return err
	}
	c, err := rpg.RitualCost(t.J.C, it, ch.Lvl)
	if err != nil {
		return no("%s", err)
	}
	if err = t.libre(it); err != nil {
		return err
	}
	if err = t.Paga(c, 1); err != nil {
		return err
	}
	n := t.J.G.Ritual(t.Rng, it, cl)
	if n == nil {
		return fmt.Errorf("ritual sin resultado para %s", it.Def)
	}
	x := *n
	x.ID, x.Eq, x.Char, x.Serial, x.By, x.Lock = 0, "", 0, 0, t.Nick, true
	if err = t.borra(it, "ritual"); err != nil {
		return err
	}
	if err = t.DaItem(&x, "ritual"); err != nil {
		return err
	}
	t.suma("rituales", 1)
	if err = t.hecho(nil, Hecho{T: "forge", ID: "ritual", N: 1}); err != nil {
		return err
	}
	t.S.Res = map[string]any{"it": x.ID, "def": x.Def, "n": x.Serial}
	return nil
}

func opReceta(t *Tx, p *pItem) error {
	r := t.J.C.Recipes[p.ID]
	if r == nil {
		return no("Receta no válida")
	}
	_, ch, err := t.clase()
	if err != nil {
		return err
	}
	if ch.Lvl < r.Lvl {
		return no("Necesitas nivel %d", r.Lvl)
	}
	n := max(1, p.N)
	if r.Out.Item != nil {
		n = 1
	}
	if n > 999 {
		return no("Cantidad no válida")
	}
	if err = t.Paga(rpg.Cost{Cur: map[string]int64{"oro": r.Gold}, Mat: r.Mat}, int64(n)); err != nil {
		return err
	}
	if r.Out.Item != nil {
		if err = t.Premio(ch, &r.Out, "receta"); err != nil {
			return err
		}
		return t.hecho(nil, Hecho{T: "forge", ID: "receta", N: 1})
	}
	for _, k := range ordena(r.Out.Mat) {
		if err = t.DaMat(k, r.Out.Mat[k]*int64(n)); err != nil {
			return err
		}
	}
	return nil
}

// opTransmutar convierte materiales de una misma región en los de la categoría vecina.
func opTransmutar(t *Tx, p *struct {
	De string `json:"de"`
	A  string `json:"a"`
	N  int64  `json:"n"`
}) error {
	x, y := t.J.C.MatBy[p.De], t.J.C.MatBy[p.A]
	if x == nil || y == nil || x.Reg == nil || y.Reg == nil || *x.Reg != *y.Reg || p.N < 1 || p.N > 999 {
		return no("Transmutación no válida")
	}
	f := &t.J.C.Forge.Transmute
	pide, da := f.Up, int64(1)
	switch y.Tier - x.Tier {
	case 1:
	case -1:
		pide, da = 1, f.Down
	default:
		return no("Solo entre categorías vecinas")
	}
	oro := f.Gold[max(0, min(len(f.Gold)-1, min(x.Tier, y.Tier)-1))]
	if err := t.Paga(rpg.Cost{Cur: map[string]int64{"oro": oro}, Mat: map[string]int64{x.ID: pide}}, p.N); err != nil {
		return err
	}
	return t.DaMat(y.ID, da*p.N)
}
