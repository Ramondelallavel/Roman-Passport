// Command graba juega un combate con pilotos y guarda, tal como viajarían por la red, los mensajes que recibe uno de los
// héroes. El cliente los reproduce con client/pruebas/repite.tscn: así se revisan en pantalla todos los jefes, mazmorras
// y habilidades sin tener que llegar a ellos.
//
//	go run ./cmd/graba -modo jefe -ref b_tejedora -clases mago,paladin -seg 60 -o combate.bin
package main

import (
	"bufio"
	"encoding/binary"
	"flag"
	"fmt"
	"log"
	"math/rand"
	"os"
	"strings"

	"forja/internal/content"
	"forja/internal/mapa"
	"forja/internal/piloto"
	"forja/internal/red"
	"forja/internal/rpg"
	"forja/internal/sim"
)

// libre es un modo sin reglas: solo el jefe y los héroes.
type libre struct{}

func (libre) Start(*sim.World)                          {}
func (libre) Tick(*sim.World)                           {}
func (libre) Killed(*sim.World, *sim.Unit, *sim.Unit)   {}
func (libre) Interact(*sim.World, *sim.Unit, *sim.Prop) {}
func (libre) Joined(*sim.World, *sim.Unit)              {}
func (libre) Info(*sim.World) []any                     { return nil }
func (libre) Spawn(w *sim.World, _ *sim.Unit) sim.V     { return w.M.Start }

func main() {
	modo := flag.String("modo", "jefe", "jefe | mazmorra | arena | fosa | region | duelo | ffa")
	ref := flag.String("ref", "b_tejedora", "jefe, mazmorra, arena o región")
	clases := flag.String("clases", "caballero", "clases separadas por comas; se graba a la primera")
	lvl := flag.Int("lvl", 0, "nivel (0 = el del lugar)")
	dif := flag.Int("dif", 0, "dificultad")
	seg := flag.Float64("seg", 60, "segundos")
	sem := flag.Int64("sem", 5, "semilla")
	desde := flag.Float64("desde", 0, "empieza a grabar en este segundo")
	sal := flag.String("o", "combate.bin", "archivo")
	flag.Parse()
	ct := content.MustLoad()
	gen := rpg.NewGen(ct)
	df := ct.World.Diffs[*dif]
	cl := strings.Split(*clases, ",")
	var m *mapa.Mapa
	var md sim.Mode = libre{}
	nv := *lvl
	pon := func(l int) {
		if nv == 0 {
			nv = l
		}
	}
	var jefe *content.Boss
	switch *modo {
	case "jefe":
		jefe = ct.Bosses[*ref]
		if jefe == nil {
			log.Fatal("jefe desconocido")
		}
		reg := jefe.Reg
		if reg == "" {
			reg = "bosque"
		}
		r := 17.0
		if jefe.Kind == "mundial" {
			r = 24
		}
		m = mapa.Arena(reg, r, 0, *sem)
		pon(60)
	case "mazmorra":
		d := ct.World.Dungeons[*ref]
		m = mapa.Mazmorra(d, *sem)
		md = &sim.ModoMazmorra{D: d, R: ct.World.RegionBy[d.Reg], Lvl: d.Lvl}
		pon(d.Lvl)
	case "arena":
		for _, r := range ct.World.Regions {
			if r.Arena.ID == *ref || r.ID == *ref {
				m = mapa.Arena(r.Arena.Theme, 17, 5, *sem)
				md = &sim.ModoArena{Reg: r, Lvl: r.Arena.Lvl}
				pon(r.Arena.Lvl)
			}
		}
	case "fosa":
		pon(60)
		m, md = mapa.Cueva("bosque", *sem), &sim.ModoFosa{Lvl: nv, Piso: 1, Seed: *sem}
	case "region":
		for _, r := range ct.World.Regions {
			if r.ID == *ref {
				pon((r.Lvl[0] + r.Lvl[1]) / 2)
				m, md = mapa.Region(ct, r), &sim.ModoRegion{R: r}
			}
		}
	case "duelo", "ffa":
		x := &sim.ModoDuelo{Asigna: map[string]int{}, Equipos: 2, Meta: 2}
		if *modo == "ffa" {
			x.Equipos, x.FFA = len(cl), true
		}
		for i := range cl {
			x.Asigna[fmt.Sprint("u", i)] = i % x.Equipos
		}
		m, md = mapa.Duelo(*ref, x.Equipos, *sem), x
		pon(100)
	}
	if m == nil {
		log.Fatal("lugar desconocido")
	}
	w := sim.New(sim.Cfg{C: ct, Map: m, Seed: *sem, Diff: df, PvP: *modo == "duelo" || *modo == "ffa"})
	w.Mode = md
	md.Start(w)
	if jefe != nil {
		w.ArC, w.ArR = m.Center, m.Radius
	}
	for i, c := range cl {
		ch, its := rpg.Kit(gen, rand.New(rand.NewSource(*sem*31+int64(i))), c, min(100, nv+df.Lvl), rpg.KitOpt{})
		ch.Look = rpg.Look{Sex: i % 2, Skin: i % 8, Hair: i * 3 % 9, HCol: i * 5 % 12, Face: i % 9}
		s := rpg.Build(ct, ch, its, &rpg.Extras{UID: fmt.Sprint("u", i), Nick: ct.Classes[c].Name})
		s.UID, s.Name = fmt.Sprint("u", i), ct.Classes[c].Name
		w.AddPlayer(s)
	}
	if jefe != nil {
		w.SpawnBoss(jefe, nv+df.Lvl, m.Center, sim.SpawnOpt{})
	}
	var ls []*piloto.Local
	for i, u := range w.Players {
		l := piloto.NuevoLocal(w, u, *sem*7+int64(i))
		l.P.V.Reac, l.P.V.Fallo = .28, .06
		l.G.Activa = *modo != "jefe"
		ls = append(ls, l)
	}
	w.Out = w.Out[:0]
	f, err := os.Create(*sal)
	if err != nil {
		log.Fatal(err)
	}
	b := bufio.NewWriter(f)
	n := 0
	escribe := func(op byte, t float64, d []byte) {
		var c [9]byte
		c[0] = op
		binary.LittleEndian.PutUint32(c[1:], uint32(t*1000))
		binary.LittleEndian.PutUint32(c[5:], uint32(len(d)))
		b.Write(c[:])
		b.Write(d)
		n++
	}
	u := w.Players[0]
	var e *red.Enlace
	ver := -1
	t0 := 0.0
	for w.T < *desde+*seg && w.End == nil {
		for _, l := range ls {
			l.Juega()
		}
		w.Step()
		if w.T >= *desde {
			if e == nil {
				e, t0 = red.Nuevo(w, u), w.T
			}
			if ver != w.MapVer {
				ver = w.MapVer
				escribe(red.OpMapa, w.T-t0, red.JSON(red.Mapa(w, u)))
			}
			e.Recoge(w)
			if w.Tick%2 == 0 {
				escribe(red.OpTick, w.T-t0, e.Paquete(w))
			}
		}
		for _, l := range ls {
			l.Recibe()
		}
		w.Out, w.Notes = w.Out[:0], w.Notes[:0]
	}
	if err := b.Flush(); err != nil {
		log.Fatal(err)
	}
	if err := f.Close(); err != nil {
		log.Fatal(err)
	}
	fmt.Printf("%s: %d mensajes, %.0f s, nivel %d\n", *sal, n, w.T-t0, nv)
}
