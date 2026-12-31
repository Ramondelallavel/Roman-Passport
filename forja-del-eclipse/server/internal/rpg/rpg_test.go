package rpg

import (
	"math/rand"
	"testing"

	"forja/internal/content"
)

var ct = content.MustLoad()

// Equipa genera un equipo completo acorde al nivel.
func TestKitYHoja(t *testing.T) {
	g := NewGen(ct)
	for _, c := range ct.ClassL {
		for _, l := range []int{1, 10, 40, 85, 100} {
			rng := rand.New(rand.NewSource(int64(l)))
			ch, its := Kit(g, rng, c.ID, l, KitOpt{})
			if err := CheckTalents(ct, c, l, ch.Talents); err != nil {
				t.Fatalf("%s L%d: talentos: %v", c.ID, l, err)
			}
			s := Build(ct, ch, its, nil)
			if l == 85 || l == 1 {
				b := s.Base
				t.Logf("%-11s L%-3d poder %5d atk %6.0f def %5.0f vida %6.0f crit %3.0f habs %d", c.ID, l, s.Power, b[content.Atk]*(1+b[content.AtkP]/100), b[content.Def]*(1+b[content.DefP]/100), b[content.HP]*(1+b[content.HPP]/100), b[content.Crit], len(s.Slots))
			}
		}
	}
}

func TestRarezas(t *testing.T) {
	g := NewGen(ct)
	rng := rand.New(rand.NewSource(1))
	for _, x := range []struct {
		l  int
		mf float64
		mr int
	}{{1, 0, 0}, {10, 0, 0}, {50, 0, 0}, {60, 300, 0}, {60, 300, 2}, {95, 700, 2}} {
		var n [7]int
		for i := 0; i < 100000; i++ {
			r := g.RollRarity(rng, x.l, x.mf, x.mr)
			n[r]++
			if r < x.mr {
				t.Fatalf("rareza %d por debajo del mínimo %d", r, x.mr)
			}
			if x.mr == 0 && x.l < ct.Eco.Loot.MinLvl[r] {
				t.Fatalf("rareza %d a nivel %d", r, x.l)
			}
		}
		t.Logf("L%d mf%.0f min%d: %v", x.l, x.mf, x.mr, n)
	}
}

func TestBotin(t *testing.T) {
	g := NewGen(ct)
	rng := rand.New(rand.NewSource(2))
	pt := &Pity{}
	c := ct.ClassL[0]
	var tot [7]int
	gold := int64(0)
	uniq := map[string]int{}
	mats := map[string]int64{}
	usable, n := 0, 0
	for i := 0; i < 4000; i++ {
		d := g.Kill(rng, &Src{Rule: "region", Lvl: 74, Reg: "muertos", Class: c, MF: 40, Boss: "b_valdrak", Diff: i % 5}, pt)
		gold += d.Gold
		for k, v := range d.Mats {
			mats[k] += v
		}
		for _, it := range d.Items {
			tot[it.Rar]++
			n++
			if CanEquip(ct, c, it.DefOf(ct)) {
				usable++
			}
			if it.DefOf(ct).Uniq {
				uniq[it.Def]++
			}
			if len(it.Lines(ct)) == 0 || it.Power(ct) <= 0 || it.SellGold(ct) <= 0 {
				t.Fatal("objeto sin datos", it)
			}
		}
	}
	t.Logf("jefe de región ×4000: rarezas %v oro medio %d utilizables %d%% únicos %d distintos", tot, gold/4000, usable*100/n, len(uniq))
	t.Log(mats)
	if tot[6] == 0 {
		// L74 < 90: no puede haber ancestrales
		t.Log("sin ancestrales por debajo de nivel 90 (correcto)")
	}
	if tot[6] > 0 {
		t.Fatal("ancestral antes del nivel 90")
	}
	anc := 0
	for i := 0; i < 20000; i++ {
		d := g.Kill(rng, &Src{Rule: "jefe", Lvl: 100, Reg: "eclipse", Class: c, MF: 60, Diff: 4}, pt)
		for _, it := range d.Items {
			if it.Rar == 6 {
				anc++
			}
		}
	}
	t.Logf("ancestrales en 20000 jefes de Apocalipsis: %d (1 cada %d)", anc, 20000/max(1, anc))
	for k := range ct.Eco.Chests {
		d := g.Chest(rng, k, 50, "congelado", c, 20, 0, pt)
		if d.Empty() {
			t.Fatal("cofre vacío", k)
		}
		for j := 0; j < 400; j++ {
			mej := 0
			for _, it := range g.Chest(rng, k, 50, "congelado", c, 20, 0, pt).Items {
				if mej = max(mej, it.Rar); it.Rar < ct.Eco.Chests[k].MinRar-1 {
					t.Fatalf("cofre %s: objeto de rareza %d con mínimo %d", k, it.Rar, ct.Eco.Chests[k].MinRar)
				}
			}
			if mej < ct.Eco.Chests[k].MinRar {
				t.Fatalf("cofre %s: el mejor es de rareza %d y promete %d", k, mej, ct.Eco.Chests[k].MinRar)
			}
		}
	}
}

func TestForja(t *testing.T) {
	g := NewGen(ct)
	rng := rand.New(rand.NewSource(3))
	c := ct.Classes["mago"]
	// coste y tiradas para llevar una mítica a su máximo
	for _, rar := range []int{2, 4, 5} {
		tries, gold := 0, int64(0)
		const N = 300
		for i := 0; i < N; i++ {
			it := g.Item(rng, rar, 90, "arma", c, "")
			for {
				co, err := UpgradeCost(ct, it)
				if err != nil {
					break
				}
				p := it.Plus
				ok := Upgrade(ct, rng, it, 0, 0)
				if !ok && it.Plus != p {
					t.Fatal("un fallo cambió el nivel de forja")
				}
				gold += co.Cur["oro"]
				tries++
				if tries > N*2000 {
					t.Fatal("mejora interminable")
				}
			}
			if it.Plus != ct.Items.Rarities[rar].MaxPlus {
				t.Fatal("no llegó al máximo")
			}
		}
		t.Logf("rareza %d hasta el máximo: %d intentos y %d de oro de media", rar, tries/N, gold/N)
	}
	it := g.Item(rng, 5, 100, "arma", c, "")
	it.Plus = 12
	if _, err := RitualCost(ct, it, 95); err != nil {
		t.Fatal(err)
	}
	a := g.Ritual(rng, it, c)
	if a.Rar != 6 || a.Plus != 12 || a.DefOf(ct).Src != "ancestral" || !CanEquip(ct, c, a.DefOf(ct)) {
		t.Fatal("ritual incorrecto", a)
	}
	b := g.Item(rng, 5, 100, "pecho", c, "")
	b.Plus = 12
	x := g.Ritual(rng, b, c)
	if x.Rar != 6 || x.Def != b.Def || len(x.Aff) <= len(b.Aff) || x.Power(ct) <= b.Power(ct) {
		t.Fatal("ritual de armadura incorrecto")
	}
	for r := 0; r < 7; r++ {
		y := g.Item(rng, r, 60, "", c, "")
		if g.Salvage(rng, y).Empty() {
			t.Fatal("desguace vacío")
		}
	}
	for _, e := range ct.Items.Enchants {
		y := g.Item(rng, 3, 60, e.Slots[0], c, "")
		if _, _, err := EnchantCost(ct, y, e.ID); err != nil {
			t.Fatal(e.ID, err)
		}
	}
}

func TestExperiencia(t *testing.T) {
	kills := 0.0
	for l := 1; l < 100; l++ {
		kills += float64(ct.Eco.Prog.XPFor(l)) / KillXP(ct, l, l, 1)
	}
	t.Logf("bajas equivalentes hasta el nivel 100: %.0f", kills)
	l, xp, up := AddXP(ct, 1, 0, 1_000_000)
	if l <= 1 || up != l-1 || xp < 0 || xp >= ct.Eco.Prog.XPFor(l) {
		t.Fatal(l, xp, up)
	}
	if l, xp, _ := AddXP(ct, 99, 0, 1<<50); l != 100 || xp != 0 {
		t.Fatal("tope", l, xp)
	}
}

// Todas las clases pueden conseguir objeto para cada ranura en cada nivel.
func TestCobertura(t *testing.T) {
	g := NewGen(ct)
	rng := rand.New(rand.NewSource(4))
	for _, c := range ct.ClassL {
		for l := 1; l <= 110; l += 7 {
			for _, s := range EquipSlots {
				for r := 0; r <= 5; r++ {
					it := g.Item(rng, r, l, s, c, "")
					d := it.DefOf(ct)
					if !Fits(d.Slot, s) || !CanEquip(ct, c, d) || it.Rar != r {
						t.Fatalf("%s L%d %s r%d → %s (%s/%s) r%d", c.ID, l, s, r, d.ID, d.Slot, d.Type, it.Rar)
					}
					seen := map[string]bool{}
					for _, a := range it.Aff {
						if seen[a.I] {
							t.Fatal("afijo repetido", it)
						}
						seen[a.I] = true
					}
				}
			}
		}
	}
}

// El arma inicial es la que cada clase enseña al elegirla.
func TestArmaInicial(t *testing.T) {
	g := NewGen(ct)
	rng := rand.New(rand.NewSource(5))
	for id, c := range ct.Classes {
		for i := 0; i < 40; i++ {
			l := Starter(g, rng, c)
			if len(l) != 5 || l[0].Eq != "arma" {
				t.Fatalf("%s: equipo inicial incompleto", id)
			}
			if d := ct.Items.Defs[l[0].Def]; d == nil || d.Type != c.Weapons[0] {
				t.Fatalf("%s nace con %s", id, l[0].Def)
			}
		}
	}
}
