package piloto

import (
	"fmt"
	"math"
	"math/rand"
	"os"
	"sync"
	"testing"

	"forja/internal/content"
	"forja/internal/mapa"
	"forja/internal/rpg"
	"forja/internal/sim"
)

func TestDbgPvP(t *testing.T) {
	if os.Getenv("DBGPVP") == "" {
		t.Skip()
	}
	n := len(ct.ClassL)
	type ac struct{ dmg, rec, cur, t, hp, near, hits float64 }
	a := make([]ac, n)
	var mu sync.Mutex
	type job struct{ a, b, s int }
	var js []job
	for x := 0; x < n; x++ {
		for y := 0; y < n; y++ {
			if x != y {
				for s := 0; s < 4; s++ {
					js = append(js, job{x, y, s})
				}
			}
		}
	}
	gana := make([][]float64, n)
	for i := range gana {
		gana[i] = make([]float64, n)
	}
	by := make([]map[string]float64, n)
	for i := range by {
		by[i] = map[string]float64{}
	}
	enParalelo(len(js), func(i int) {
		j := js[i]
		md := &sim.ModoDuelo{Asigna: map[string]int{}, Equipos: 2, Meta: 2}
		p := monta(mapa.Duelo("bosque", 2, int64(3+j.s)), md, 0, int64(5+j.s*31), true, []string{ct.ClassL[j.a].ID, ct.ClassL[j.b].ID}, 100)
		for _, l := range p.ls {
			l.P.V.Reac = 0.55
		}
		p.juega(900)
		mu.Lock()
		r := math.Max(1, float64(md.Marc[0]+md.Marc[1]))
		gana[j.a][j.b] += float64(md.Marc[0]) / r / 8
		gana[j.b][j.a] += float64(md.Marc[1]) / r / 8
		for k, c := range []int{j.a, j.b} {
			u := p.w.Players[k]
			a[c].dmg += u.P.N.Dmg
			a[c].rec += u.P.N.Taken
			a[c].cur += u.P.N.Healed
			a[c].t += p.w.T
			a[c].hp = u.MaxHP
			for o, v := range u.P.N.By {
				by[c][o] += v
			}
		}
		mu.Unlock()
	})
	h := "            "
	for _, c := range ct.ClassL {
		h += c.ID[:3] + "  "
	}
	t.Log("gana " + h)
	for i, c := range ct.ClassL {
		x := ""
		for k := range ct.ClassL {
			x += fmt.Sprintf("%3.0f  ", gana[i][k]*100)
		}
		t.Logf("gana %-11s %s", c.ID, x)
	}
	for i, c := range ct.ClassL {
		ch, its := rpg.Kit(gen, rand.New(rand.NewSource(1)), c.ID, 100, rpg.KitOpt{})
		s := rpg.Build(ct, ch, its, nil)
		b := s.Base
		tot := 0.0
		for _, v := range by[i] {
			tot += v
		}
		x := ""
		for k := 0; k < 7; k++ {
			m, mk := -1.0, ""
			for o, v := range by[i] {
				if v > m {
					m, mk = v, o
				}
			}
			x += fmt.Sprintf("%s %.0f%% ", mk, 100*m/math.Max(1, tot))
			delete(by[i], mk)
		}
		t.Logf("%-11s vida %6.0f def %5.0f bloq %2.0f%% esq %2.0f%% red %2.0f%% · %5.0f dps %5.0f recibe/s %4.0f cura/s · %s · carga %v", c.ID, a[i].hp, b[content.Def]*(1+b[content.DefP]/100), b[content.Blk], b[content.Eva], b[content.Red], a[i].dmg/a[i].t, a[i].rec/a[i].t, a[i].cur/a[i].t, x, ch.Load)
	}
}
