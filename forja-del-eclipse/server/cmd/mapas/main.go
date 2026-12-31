// Mapas vuelca fichas de mapa como las que recibe el cliente, para revisar los escenarios sin servidor.
//
//	go run ./cmd/mapas <carpeta>
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"

	"forja/internal/content"
	"forja/internal/mapa"
	"forja/internal/red"
)

func main() {
	if len(os.Args) < 2 {
		fmt.Println("uso: mapas <carpeta>")
		os.Exit(2)
	}
	dir := os.Args[1]
	if err := os.MkdirAll(dir, 0o755); err != nil {
		panic(err)
	}
	ct := content.MustLoad()
	pon := func(n string, m *mapa.Mapa) {
		o := &red.MsgMapa{W: m.W, H: m.H, C: m.Codifica(), Tema: m.Theme, Sem: m.Seed, Tipo: m.Kind, Ini: [2]float64{m.Start.X, m.Start.Y}, Radio: m.Radius, Cen: [2]float64{m.Center.X, m.Center.Y}, POI: m.POIs}
		for _, s := range m.Salas {
			o.Salas = append(o.Salas, red.MsgSala{X: s.X, Y: s.Y, W: s.W, H: s.H, Kind: s.Kind})
		}
		for _, d := range m.Doors {
			o.Puerta = append(o.Puerta, red.MsgPuerta{X: d.X, Y: d.Y, W: d.W, H: d.H, Kind: d.Kind, A: d.A, B: d.B, Closed: true})
		}
		b, err := json.Marshal(o)
		if err == nil {
			err = os.WriteFile(filepath.Join(dir, n+".json"), b, 0o644)
		}
		if err != nil {
			panic(err)
		}
	}
	for _, g := range ct.Regions {
		pon(g.ID, mapa.Region(ct, g))
		pon("arena_"+g.ID, mapa.Arena(g.ID, 17, 5, 7))
		pon("jefe_"+g.ID, mapa.Arena(g.ID, 17, 0, 7))
		pon("fosa_"+g.ID, mapa.Cueva(g.ID, 7))
		pon("duelo_"+g.ID, mapa.Duelo(g.ID, 2, 7))
	}
	for id, d := range ct.Dungeons {
		pon(id, mapa.Mazmorra(d, 7))
	}
}
