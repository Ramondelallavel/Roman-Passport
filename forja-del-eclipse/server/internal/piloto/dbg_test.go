package piloto

import (
	"fmt"
	"math/rand"
	"os"
	"sort"
	"strings"
	"testing"

	"forja/internal/content"
	"forja/internal/mapa"
	"forja/internal/rpg"
	"forja/internal/sim"
)

// TestTraza resume una pelea concreta: PELEA=clase:jefe:semilla
func TestTraza(t *testing.T) {
	v := os.Getenv("PELEA")
	if v == "" {
		t.Skip("sin PELEA")
	}
	f := strings.Split(v, ":")
	var seed int64
	fmt.Sscan(f[2], &seed)
	ct := content.MustLoad()
	gen := rpg.NewGen(ct)
	b := ct.Bosses[f[1]]
	lvl := 60
	for _, d := range ct.World.DungeonL {
		if d.Boss == b.ID {
			lvl = d.Lvl
		}
	}
	m := mapa.Arena(b.Reg, 17, 0, seed)
	w := sim.New(sim.Cfg{C: ct, Map: m, Seed: seed, Diff: ct.World.Diffs[0]})
	md := &modo{}
	w.Mode, w.ArC, w.ArR = md, m.Center, m.Radius
	ch, its := rpg.Kit(gen, rand.New(rand.NewSource(seed*31)), f[0], lvl, rpg.KitOpt{})
	w.AddPlayer(rpg.Build(ct, ch, its, nil))
	boss := w.SpawnBoss(b, lvl, m.Center, sim.SpawnOpt{})
	l := NuevoLocal(w, w.Players[0], seed*7)
	l.P.V.Reac, l.P.V.Fallo = 0.28, 0.06
	w.Out = w.Out[:0]
	usos := map[string]int{}
	mec := map[string]int{}
	next := 10.0
	last := 0.0
	for w.T < 400 && md.jefes == 0 {
		l.Juega()
		w.Step()
		l.Recibe()
		for _, e := range w.Out {
			if e.K == "a" && e.A[0] == w.Players[0].ID {
				usos[fmt.Sprint(e.A[1])]++
			}
			if e.K == "M" {
				mec[fmt.Sprint(e.A[1])]++
			}
		}
		w.Out, w.Notes = w.Out[:0], w.Notes[:0]
		if w.T > next && os.Getenv("BREVE") == "" {
			u := w.Players[0]
			fmt.Printf("t%4.0f jefe %3.0f%% fase %d | yo %3.0f%% rec %3.0f dist %4.1f dps %6.0f pots %d mec %v\n", w.T, boss.Pct()*100, boss.B.Phase, u.Pct()*100, u.P.Res, u.Pos.Dist(boss.Pos), (u.P.N.Dmg-last)/10, u.P.Potions, mec)
			last = u.P.N.Dmg
			next += 10
			mec = map[string]int{}
		}
	}
	type par struct {
		k string
		v float64
	}
	var by []par
	for k, x := range w.Players[0].P.N.By {
		by = append(by, par{k, x})
	}
	sort.Slice(by, func(i, j int) bool { return by[i].v > by[j].v })
	for i, x := range by {
		if i < 14 {
			fmt.Printf("  %-34s %5.1f%%\n", x.k, x.v/w.Players[0].P.N.Dmg*100)
		}
	}
	for _, it := range its {
		if d := it.DefOf(ct); d.Pow != nil || d.Set != "" {
			fmt.Printf("  %s(%s) ", it.Def, d.Set)
		}
	}
	fmt.Println()
	fmt.Printf("t=%.0f dps=%.0f\n", w.T, w.Players[0].P.N.Dmg/w.T)
	var ks []string
	for k, n := range usos {
		ks = append(ks, fmt.Sprintf("%s:%d", k, n))
	}
	sort.Strings(ks)
	fmt.Println(ks)
}
