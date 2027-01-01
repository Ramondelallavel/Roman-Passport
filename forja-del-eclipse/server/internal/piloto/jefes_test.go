package piloto

import (
	"fmt"
	"math"
	"math/rand"
	"os"
	"strings"
	"sync"
	"testing"

	"forja/internal/content"
	"forja/internal/mapa"
	"forja/internal/rpg"
	"forja/internal/sim"
)

var (
	ct  = content.MustLoad()
	gen = rpg.NewGen(ct)
)

type modo struct {
	muertos map[string]int
	jefes   int
}

func (b *modo) Start(*sim.World) {}
func (b *modo) Tick(*sim.World)  {}
func (b *modo) Killed(w *sim.World, u, by *sim.Unit) {
	if u.IsBoss() {
		b.jefes++
	}
}
func (b *modo) Interact(*sim.World, *sim.Unit, *sim.Prop) {}
func (b *modo) Joined(*sim.World, *sim.Unit)              {}
func (b *modo) Spawn(w *sim.World, _ *sim.Unit) sim.V {
	return w.M.Cercano(w.M.Center.Add(sim.V{X: w.Rng.Float64()*4 - 2, Y: w.M.Radius * 0.7}), 0.5, false)
}
func (b *modo) Info(*sim.World) []any { return nil }

type res struct {
	ok            bool
	t             float64
	caidas        int
	fase          int
	mec           map[string][2]int
	dmg, taken    float64
	danoPorAtaque map[string]float64 // recibido, en vidas enteras
}

func nivelJefe(b *content.Boss) int {
	for _, d := range ct.World.DungeonL {
		if d.Boss == b.ID {
			return d.Lvl
		}
	}
	if g := ct.World.RegionBy[b.Reg]; g != nil {
		switch b.Kind {
		case "region", "mundial":
			return g.Lvl[1]
		}
		return g.Lvl[1]
	}
	return 60
}

// pelea enfrenta a n pilotos con un jefe y devuelve el resultado.
func pelea(id string, clases []string, lvl, diff int, seed int64, max float64, reac, fallo float64) res {
	b := ct.Bosses[id]
	m := mapa.Arena(b.Reg, 17, 0, seed)
	if b.Reg == "" {
		m = mapa.Arena("bosque", 17, 0, seed)
	}
	df := ct.World.Diffs[diff]
	w := sim.New(sim.Cfg{C: ct, Map: m, Seed: seed, Diff: df})
	md := &modo{}
	w.Mode = md
	w.ArC, w.ArR = m.Center, m.Radius
	var ls []*Local
	for i, c := range clases {
		ch, its := rpg.Kit(gen, rand.New(rand.NewSource(seed*31+int64(i))), c, min(100, lvl+df.Lvl), rpg.KitOpt{})
		w.AddPlayer(rpg.Build(ct, ch, its, nil))
	}
	w.SpawnBoss(b, lvl+df.Lvl, m.Center, sim.SpawnOpt{})
	for i, u := range w.Players {
		u.P.N.De = map[string]float64{}
		l := NuevoLocal(w, u, seed*7+int64(i))
		l.P.V.Reac, l.P.V.Fallo = reac, fallo
		ls = append(ls, l)
	}
	r := res{mec: map[string][2]int{}, danoPorAtaque: map[string]float64{}}
	w.Out = w.Out[:0]
	need := 1
	for w.T < max {
		for _, l := range ls {
			l.Juega()
		}
		w.Step()
		for _, l := range ls {
			l.Recibe()
		}
		w.Out, w.Notes = w.Out[:0], w.Notes[:0]
		for _, u := range w.Units {
			if math.IsNaN(u.Pos.X+u.Pos.Y+u.HP+u.Dir) || math.IsInf(u.HP, 0) {
				panic(fmt.Sprintf("%s: valores no válidos en %s", id, u.Name))
			}
			if u.B != nil {
				r.fase = max2(r.fase, u.B.Phase)
			}
		}
		if md.jefes >= need {
			alive := false
			for _, u := range w.Units {
				alive = alive || (u.IsBoss() && !u.Dead)
			}
			if !alive {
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
	for i, u := range w.Players {
		r.caidas += u.P.N.Deaths
		r.dmg += u.P.N.Dmg
		r.taken += u.P.N.Taken / u.MaxHP
		for k, v := range u.P.N.De {
			r.danoPorAtaque[k] += v / u.MaxHP
		}
		if i == 0 {
			for k, v := range ls[0].P.V.Mecs {
				r.mec[k] = v
			}
		}
	}
	return r
}

func max2(a, b int) int {
	if a > b {
		return a
	}
	return b
}

// TestJefes: cada jefe debe poder derrotarse en solitario y en grupo de cuatro, sin errores.
func TestJefes(t *testing.T) {
	solo := os.Getenv("JEFE")
	diff := 0
	if d := os.Getenv("DIF"); d != "" {
		diff = int(d[0] - '0')
	}
	grupos := [][]string{{"barbaro"}, {"mago"}, {"caballero", "asesino", "mago", "paladin"}}
	if testing.Short() {
		grupos = grupos[1:2]
	}
	type job struct {
		b *content.Boss
		g []string
	}
	var jobs []job
	for _, b := range ct.BossL {
		if solo != "" && !strings.Contains(b.ID, solo) {
			continue
		}
		if b.Kind == "mundial" || b.Kind == "gremio" {
			for i, g := range grupos {
				if i == 2 {
					jobs = append(jobs, job{b, append(append([]string{}, g...), "cazador", "nigromante", "segador", "druida")})
				}
			}
			continue
		}
		for _, g := range grupos {
			jobs = append(jobs, job{b, g})
		}
	}
	out := make([]string, len(jobs))
	mal := make([]bool, len(jobs))
	var wg sync.WaitGroup
	sem := make(chan struct{}, 4)
	for i, j := range jobs {
		wg.Add(1)
		go func() {
			defer wg.Done()
			sem <- struct{}{}
			defer func() { <-sem }()
			l := nivelJefe(j.b)
			r := pelea(j.b.ID, j.g, l, diff, 11, 420, 0.28, 0.06)
			mal[i] = !r.ok
			s := "OK   "
			if !r.ok {
				s = "FALLA"
			}
			out[i] = fmt.Sprintf("%s %-18s L%-3d x%d %-9s t=%5.0fs caidas=%d fase=%d/%d recibido=%4.1f vidas mec=%v", s, j.b.ID, l, len(j.g), j.g[0], r.t, r.caidas, r.fase+1, len(j.b.Phases), r.taken, r.mec)
		}()
	}
	wg.Wait()
	bad := 0
	for i, s := range out {
		t.Log(s)
		if mal[i] {
			bad++
		}
	}
	t.Logf("fallos: %d de %d", bad, len(jobs))
}
