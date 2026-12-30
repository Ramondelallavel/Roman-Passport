package mapa

import (
	"fmt"
	"testing"

	"forja/internal/content"
)

// islas cuenta las celdas libres a las que no se puede llegar andando desde el inicio.
func islas(m *Mapa) (n int, ej string) {
	ok := make([]bool, m.W*m.H)
	q := []int{int(m.Start.Y)*m.W + int(m.Start.X)}
	ok[q[0]] = true
	for len(q) > 0 {
		i := q[len(q)-1]
		q = q[:len(q)-1]
		x, y := i%m.W, i/m.W
		for _, d := range [4][2]int{{1, 0}, {-1, 0}, {0, 1}, {0, -1}} {
			nx, ny := x+d[0], y+d[1]
			if m.In(nx, ny) && !ok[ny*m.W+nx] && !m.Bloq(nx, ny, false) {
				ok[ny*m.W+nx] = true
				q = append(q, ny*m.W+nx)
			}
		}
	}
	for i := range ok {
		x, y := i%m.W, i/m.W
		if !ok[i] && !m.Bloq(x, y, false) {
			n++
			if m.Libre(Vec{float64(x) + .5, float64(y) + .5}, 0.45, false) {
				ej = fmt.Sprintf("%d,%d", x, y)
			}
		}
	}
	return
}

// TestIslas: en ningún mapa queda suelo aislado donde alguien pudiera quedar atrapado.
func TestIslas(t *testing.T) {
	c := content.MustLoad()
	ver := func(nom string, m *Mapa) {
		for i := range m.Doors {
			m.PonPuerta(i, false)
		}
		if n, ej := islas(m); n > 0 {
			t.Errorf("%s: %d celdas aisladas (p. ej. %s)", nom, n, ej)
		}
	}
	for _, g := range c.Regions {
		ver("región "+g.ID, Region(c, g))
		ver("arena "+g.ID, Arena(g.Arena.Theme, 22, 6, 5))
	}
	for _, d := range c.DungeonL {
		for s := int64(1); s <= 8; s++ {
			ver(fmt.Sprint("mazmorra ", d.ID, " ", s), Mazmorra(d, s))
		}
	}
	for s := int64(1); s < 40; s++ {
		ver(fmt.Sprint("cueva ", s), Cueva("fosa", s))
	}
	for n := 2; n <= 4; n++ {
		ver(fmt.Sprint("duelo ", n), Duelo("bosque", n, 3))
	}
}
