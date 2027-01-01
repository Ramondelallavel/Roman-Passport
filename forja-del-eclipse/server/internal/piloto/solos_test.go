package piloto

import (
	"cmp"
	"fmt"
	"maps"
	"os"
	"slices"
	"strconv"
	"strings"
	"sync"
	"testing"

	"forja/internal/sim"
)

// TestSolos: cuántas veces gana cada clase, en solitario, a los jefes que hay que vencer para avanzar (SOLOS=intentos, DIF, JEFE=identificador o tipo,
// REACCION, ATAQUE, DOT, VEL).
func TestSolos(t *testing.T) {
	n, _ := strconv.Atoi(os.Getenv("SOLOS"))
	if n == 0 {
		t.Skip("SOLOS=intentos para medirlo")
	}
	dif, _ := strconv.Atoi(os.Getenv("DIF"))
	reac := 0.28
	if v, err := strconv.ParseFloat(os.Getenv("REACCION"), 64); err == nil {
		reac = v
	}
	if v, err := strconv.ParseFloat(os.Getenv("DOT"), 64); err == nil {
		sim.DotEnemigo = v
	}
	if v, err := strconv.ParseFloat(os.Getenv("VEL"), 64); err == nil {
		ct.World.Diffs[0].Spd = v
	}
	cl := []string{}
	for _, c := range ct.Classes {
		cl = append(cl, c.ID)
	}
	tot := make([]int, len(cl))
	cab := fmt.Sprintf("%-20s", "")
	for _, c := range cl {
		cab += fmt.Sprintf("%10.9s", c)
	}
	t.Log(cab)
	for _, b := range ct.BossL {
		if s := os.Getenv("JEFE"); s == "" && b.Kind != "region" || s != "" && s != b.Kind && !strings.Contains(b.ID, s) {
			continue
		}
		if v, err := strconv.ParseFloat(os.Getenv("ATAQUE"), 64); err == nil { // para probar otro valor sin tocar los datos
			b.M.Atk = v
		}
		gana, tpo := make([]int, len(cl)), make([]float64, len(cl))
		de, mal := map[string]float64{}, 0.0 // de dónde viene el daño en los combates perdidos, en vidas
		var wg sync.WaitGroup
		var mu sync.Mutex
		sem := make(chan struct{}, 4)
		for i, c := range cl {
			for s := 0; s < n; s++ {
				wg.Add(1)
				go func() {
					defer wg.Done()
					sem <- struct{}{}
					defer func() { <-sem }()
					r := pelea(b.ID, []string{c}, nivelJefe(b), dif, int64(11+s*7), 600, reac, 0.06)
					mu.Lock()
					defer mu.Unlock()
					tpo[i] += r.t
					if r.ok {
						gana[i]++
						tot[i]++
						return
					}
					mal++
					for k, v := range r.danoPorAtaque {
						de[k] += v
					}
				}()
			}
		}
		wg.Wait()
		f := fmt.Sprintf("%-20s", b.ID)
		for i := range cl {
			f += fmt.Sprintf("  %d/%d %4.0fs", gana[i], n, tpo[i]/float64(n))
		}
		t.Log(f)
		ks := slices.SortedFunc(maps.Keys(de), func(a, b string) int { return cmp.Compare(de[b], de[a]) })
		f = ""
		for _, k := range ks[:min(7, len(ks))] {
			f += fmt.Sprintf("  %s %.2f", k, de[k]/mal)
		}
		if mal > 0 {
			t.Logf("%-20s%s", fmt.Sprintf("  perdidos %.0f:", mal), f)
		}
	}
	f := fmt.Sprintf("%-20s", "total")
	for i := range cl {
		f += fmt.Sprintf("%10d", tot[i])
	}
	t.Log(f)
}
