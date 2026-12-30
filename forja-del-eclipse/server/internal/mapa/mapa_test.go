package mapa

import (
	"fmt"
	"os"
	"testing"

	"forja/internal/content"
)

func dibuja(m *Mapa, f string) {
	o, _ := os.Create(f)
	defer o.Close()
	fmt.Fprintf(o, "P3\n%d %d\n255\n", m.W, m.H)
	col := []string{"120 140 90 ", "30 40 30 ", "40 90 160 ", "190 160 110 ", "100 120 80 ", "10 0 20 ", "90 80 70 ", "150 100 50 ", "200 200 160 "}
	pt := map[int]string{}
	pc := map[string]string{"cofre": "255 220 0 ", "nodo": "0 255 160 ", "secreto": "255 0 255 ", "spawn": "255 60 40 ", "hoguera": "255 160 0 ", "mazmorra": "255 255 255 ", "altar": "255 0 0 ", "npc": "0 255 255 ", "santuario": "120 160 255 ", "suceso": "255 128 160 ", "arena": "200 255 0 ", "mundial": "180 0 0 "}
	for _, p := range m.POIs {
		if c := pc[p.K]; c != "" {
			for d := 0; d < 4; d++ {
				pt[(int(p.Y)+d/2)*m.W+int(p.X)+d%2] = c
			}
		}
	}
	for i, c := range m.C {
		if s := pt[i]; s != "" {
			fmt.Fprint(o, s)
		} else {
			fmt.Fprint(o, col[c])
		}
	}
}

func TestRegiones(t *testing.T) {
	c := content.MustLoad()
	for _, g := range c.Regions {
		m := Region(c, g)
		n := map[string]int{}
		for _, p := range m.POIs {
			n[p.K]++
			if !m.Libre(p.Pos(), 0.6, false) {
				t.Errorf("%s: POI %s %s en celda bloqueada", g.ID, p.K, p.ID)
			}
			if r := m.Ruta(m.Start, p.Pos(), 0.45, false, 40000); r == nil || r[len(r)-1].Dist(p.Pos()) > 2 {
				t.Errorf("%s: POI %s %s inalcanzable", g.ID, p.K, p.ID)
			}
		}
		want := 0
		for _, s := range g.Secrets {
			if s.Kind != "cazar" {
				want += s.N
			}
		}
		if n["lugar"] != 8 || n["mazmorra"] != 3 || n["secreto"] != want || n["npc"] != 3 || n["altar"] != 1 {
			t.Errorf("%s: faltan POIs %v (secretos %d)", g.ID, n, want)
		}
		if d := os.Getenv("DIBUJA"); d != "" {
			dibuja(m, d+"/"+g.ID+".ppm")
		}
		t.Log(g.ID, n, "RLE", len(m.Codifica()), "nivel", m.NivelEn(m.Start), m.NivelEn(m.POI("altar", "").Pos()))
	}
}

func TestMazmorras(t *testing.T) {
	c := content.MustLoad()
	for _, d := range c.DungeonL {
		for s := int64(1); s <= 25; s++ {
			m := Mazmorra(d, s)
			if len(m.Salas) < d.Rooms+2 {
				t.Fatalf("%s: %d salas", d.ID, len(m.Salas))
			}
			for i := range m.Doors {
				m.PonPuerta(i, true)
			}
			// Con todas las puertas cerradas no se puede salir de la primera sala.
			if r := m.Ruta(m.Start, m.Salas[1].Centro(), 0.45, false, 40000); r != nil && r[len(r)-1].Dist(m.Salas[1].Centro()) < 3 {
				t.Fatalf("%s semilla %d: la puerta no cierra", d.ID, s)
			}
			for i := range m.Doors {
				m.PonPuerta(i, false)
			}
			b := m.Salas[d.Rooms].Centro()
			if r := m.Ruta(m.Start, b, 0.45, false, 60000); r == nil || r[len(r)-1].Dist(b) > 3 {
				t.Fatalf("%s semilla %d: jefe inalcanzable", d.ID, s)
			}
			if s == 1 {
				if o := os.Getenv("DIBUJA"); o != "" {
					dibuja(m, o+"/"+d.ID+".ppm")
				}
			}
		}
	}
	for s := int64(1); s < 40; s++ {
		m := Cueva("fosa", s)
		for _, p := range m.POIs {
			if r := m.Ruta(m.Start, p.Pos(), 0.45, false, 20000); p.K == "foco" && (r == nil || r[len(r)-1].Dist(p.Pos()) > 2) {
				t.Fatalf("fosa %d: foco inalcanzable", s)
			}
		}
	}
	for n := 2; n <= 4; n++ {
		for s := int64(1); s < 10; s++ {
			m := Duelo("bosque", n, s)
			for _, p := range m.POIs {
				if !m.Libre(p.Pos(), 0.6, false) {
					t.Fatal("inicio de duelo bloqueado")
				}
			}
		}
	}
}
