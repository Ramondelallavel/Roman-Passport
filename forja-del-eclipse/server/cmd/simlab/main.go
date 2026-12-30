// Simlab mide el equilibrio del juego con pilotos automáticos: tiempos de combate, caídas y daño recibido
// por clase, nivel y dificultad. Es una herramienta de desarrollo; no forma parte del servidor.
package main

import (
	"flag"
	"fmt"
	"math/rand"
	"runtime"
	"sort"
	"strings"
	"sync"

	"forja/internal/content"
	"forja/internal/mapa"
	"forja/internal/piloto"
	"forja/internal/rpg"
	"forja/internal/sim"
)

type modo struct{ jefes int }

func (b *modo) Start(*sim.World) {}
func (b *modo) Tick(*sim.World)  {}
func (b *modo) Killed(w *sim.World, u, by *sim.Unit) {
	if u.IsBoss() {
		b.jefes++
	}
}
func (b *modo) Interact(*sim.World, *sim.Unit, *sim.Prop) {}
func (b *modo) Joined(*sim.World, *sim.Unit)              {}
func (b *modo) Info(*sim.World) []any                     { return nil }
func (b *modo) Spawn(w *sim.World, _ *sim.Unit) sim.V {
	return w.M.Cercano(w.M.Center.Add(sim.V{X: w.Rng.Float64()*4 - 2, Y: w.M.Radius * 0.7}), 0.5, false)
}

var (
	ct  *content.Content
	gen *rpg.Gen
)

type out struct {
	ok             bool
	t, taken, frac float64
	downs          int
}

func lvlOf(b *content.Boss) int {
	for _, d := range ct.World.DungeonL {
		if d.Boss == b.ID {
			return d.Lvl
		}
	}
	if g := ct.World.RegionBy[b.Reg]; g != nil {
		return g.Lvl[1]
	}
	return 60
}

func pelea(id string, cl []string, lvl, diff int, seed int64, max float64) out {
	b := ct.Bosses[id]
	reg := b.Reg
	if reg == "" {
		reg = "bosque"
	}
	m := mapa.Arena(reg, 17, 0, seed)
	df := ct.World.Diffs[diff]
	w := sim.New(sim.Cfg{C: ct, Map: m, Seed: seed, Diff: df})
	md := &modo{}
	w.Mode, w.ArC, w.ArR = md, m.Center, m.Radius
	var ls []*piloto.Local
	for i, c := range cl {
		o := rpg.KitOpt{}
		if diff >= 2 {
			o.Rar, o.Plus, o.Rank = 4, 10+diff, 8
		}
		if diff >= 4 {
			o.Rar = 5
		}
		pl := lvl + df.Lvl
		if pl > 100 {
			pl = 100
		}
		ch, its := rpg.Kit(gen, rand.New(rand.NewSource(seed*31+int64(i))), c, pl, o)
		w.AddPlayer(rpg.Build(ct, ch, its, nil))
	}
	boss := w.SpawnBoss(b, lvl+df.Lvl, m.Center, sim.SpawnOpt{})
	for i, u := range w.Players {
		l := piloto.NuevoLocal(w, u, seed*7+int64(i))
		l.P.V.Reac, l.P.V.Fallo = 0.28, 0.06
		ls = append(ls, l)
	}
	w.Out = w.Out[:0]
	r := out{}
	for w.T < max {
		for _, l := range ls {
			l.Juega()
		}
		w.Step()
		for _, l := range ls {
			l.Recibe()
		}
		w.Out, w.Notes = w.Out[:0], w.Notes[:0]
		if md.jefes > 0 {
			vivo := false
			for _, u := range w.Units {
				vivo = vivo || (u.IsBoss() && !u.Dead)
			}
			if !vivo {
				r.ok = true
				break
			}
		}
		todos := true
		for _, u := range w.Players {
			todos = todos && (u.Dead || (u.Down && u.P.Revives == 0))
		}
		if todos {
			break
		}
	}
	r.t = w.T
	r.frac = boss.Pct()
	for _, u := range w.Players {
		r.downs += u.P.N.Deaths
		r.taken += u.P.N.Taken / u.MaxHP / float64(len(w.Players))
	}
	return r
}

func par(n int, f func(i int)) {
	var wg sync.WaitGroup
	sem := make(chan struct{}, runtime.NumCPU())
	for i := 0; i < n; i++ {
		wg.Add(1)
		sem <- struct{}{}
		go func() { defer wg.Done(); f(i); <-sem }()
	}
	wg.Wait()
}

func main() {
	what := flag.String("que", "clases", "clases | jefes")
	diff := flag.Int("dif", 0, "dificultad")
	seeds := flag.Int("n", 2, "repeticiones")
	filt := flag.String("jefe", "", "filtro de jefe")
	flag.Parse()
	ct = content.MustLoad()
	gen = rpg.NewGen(ct)
	bosses := []string{"b_tejedora", "b_kragh", "b_akhem", "b_gorbag", "b_urgamok", "b_osario", "b_thuzgar", "b_serafel"}
	switch *what {
	case "clases":
		type key struct {
			c, b string
		}
		res := map[key][]out{}
		var mu sync.Mutex
		var ks []key
		for _, c := range ct.ClassL {
			for _, b := range bosses {
				ks = append(ks, key{c.ID, b})
			}
		}
		par(len(ks)*(*seeds), func(i int) {
			k := ks[i%len(ks)]
			r := pelea(k.b, []string{k.c}, lvlOf(ct.Bosses[k.b]), *diff, int64(i/len(ks))*17+3, 400)
			mu.Lock()
			res[k] = append(res[k], r)
			mu.Unlock()
		})
		fmt.Printf("%-12s", "clase")
		for _, b := range bosses {
			fmt.Printf(" %-17s", fmt.Sprintf("%s L%d", b[2:], lvlOf(ct.Bosses[b])))
		}
		fmt.Println(" MEDIA")
		for _, c := range ct.ClassL {
			fmt.Printf("%-12s", c.ID)
			st, sd, stk, n := 0.0, 0.0, 0.0, 0.0
			for _, b := range bosses {
				t, d, tk, bad := 0.0, 0.0, 0.0, 0
				l := res[key{c.ID, b}]
				for _, r := range l {
					t += r.t
					d += float64(r.downs)
					tk += r.taken
					if !r.ok {
						bad++
					}
				}
				m := float64(len(l))
				f := " "
				if bad > 0 {
					f = fmt.Sprintf("X%d", bad)
				}
				fmt.Printf(" %4.0fs c%.1f r%.1f %-3s", t/m, d/m, tk/m, f)
				st, sd, stk, n = st+t/m, sd+d/m, stk+tk/m, n+1
			}
			fmt.Printf(" %4.0fs c%.1f r%.1f\n", st/n, sd/n, stk/n)
		}
	case "jefes":
		var ids []string
		for _, b := range ct.BossL {
			if strings.Contains(b.ID, *filt) {
				ids = append(ids, b.ID)
			}
		}
		lines := make([]string, len(ids))
		par(len(ids), func(i int) {
			b := ct.Bosses[ids[i]]
			g1 := []string{"barbaro"}
			g2 := []string{"mago"}
			g4 := []string{"caballero", "asesino", "mago", "paladin"}
			if b.Kind == "mundial" || b.Kind == "gremio" {
				g1 = []string{"barbaro", "mago", "paladin"}
				g2 = []string{"caballero", "asesino", "mago", "paladin", "cazador", "druida"}
				g4 = append(append([]string{}, g2...), "nigromante", "segador", "forjarrunas", "barbaro")
			}
			s := fmt.Sprintf("%-18s L%-3d", b.ID, lvlOf(b))
			for _, g := range [][]string{g1, g2, g4} {
				r := pelea(b.ID, g, lvlOf(b), *diff, 5, 600)
				f := "ok"
				if !r.ok {
					f = fmt.Sprintf("NO(%2.0f%%)", r.frac*100)
				}
				s += fmt.Sprintf("  | x%-2d %4.0fs caidas %d recib %.1f %-7s", len(g), r.t, r.downs, r.taken, f)
			}
			lines[i] = s
		})
		sort.SliceStable(lines, func(i, j int) bool { return false })
		for _, l := range lines {
			fmt.Println(l)
		}
	}
}
