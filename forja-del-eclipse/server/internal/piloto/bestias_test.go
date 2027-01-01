package piloto

import (
	"fmt"
	"math"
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

// TestBestiario: cada enemigo se enfrenta a dos héroes; todos sus ataques deben usarse, dañar y dejarse vencer.
func TestBestiario(t *testing.T) {
	var ms []*content.Mob
	for _, m := range ct.MobL {
		if s := os.Getenv("BICHO"); s == "" || strings.Contains(m.ID, s) {
			ms = append(ms, m)
		}
	}
	out, mal := make([]string, len(ms)), make([]string, len(ms))
	enParalelo(len(ms), func(i int) {
		usos := map[string]int{}
		for v := 0; v < 3; v++ { // un ataque que depende de la distancia puede no darse en un combate: hasta tres
			if out[i], mal[i] = bestia(ms[i], i+v*100, usos); mal[i] == "" {
				return
			}
		}
	})
	for i, s := range out {
		if mal[i] != "" {
			t.Errorf("%s → %s", s, mal[i])
		} else if testing.Verbose() {
			t.Log(s)
		}
	}
}

// bestia enfrenta a dos héroes con un enemigo y cuenta los ataques que usa. Devuelve un resumen y lo que no va bien.
func bestia(m *content.Mob, i int, usos map[string]int) (string, string) {
	mal := ""
	lvl := 40
	if g := ct.World.RegionBy[m.Reg]; g != nil {
		lvl = (g.Lvl[0] + g.Lvl[1]) / 2
	}
	mp := mapa.Arena("bosque", 15, 3, int64(i))
	w := sim.New(sim.Cfg{C: ct, Map: mp, Seed: int64(i) + 1})
	w.Mode = &modo{}
	var ls []*Local
	for k, c := range []string{"caballero", "cazador"} {
		ch, its := rpg.Kit(gen, rand.New(rand.NewSource(int64(i*7+k))), c, lvl, rpg.KitOpt{})
		w.AddPlayer(rpg.Build(ct, ch, its, nil))
	}
	n := max(1, m.Pack[0])
	for k := 0; k < n; k++ {
		at := mp.Center
		if m.AI == "flee" { // a quien huye hay que sorprenderlo de cerca
			at = mp.Cercano(w.Players[0].Pos.Add(sim.V{X: 2}), 0.5, false)
		}
		w.SpawnMob(m, lvl, at, sim.SpawnOpt{HP: 6, Aggro: true, Tag: "sala"})
	}
	for k, u := range w.Players {
		ls = append(ls, NuevoLocal(w, u, int64(i*3+k)))
	}
	vivos := func() int {
		c := 0
		for _, u := range w.Units {
			if u.Kind == sim.KMob && !u.Dead && u.Team == sim.TeamMob {
				c++
			}
		}
		return c
	}
	mata := 0
	// Primera parte: los héroes no se defienden (se ven todos los ataques). Después, combate normal.
	pasivo := 50.0
	if m.Life > 0 {
		pasivo = 0
	}
	ally := w.SpawnMob(ct.Mobs["m_ent"], lvl, mp.Center, sim.SpawnOpt{HP: 60, Dmg: 0.01, Aggro: true, Tag: "sala"})
	for w.T < pasivo+150 && vivos() > 0 {
		if w.T < pasivo {
			if ally != nil && ally.Pct() > 0.5 {
				ally.HP = ally.MaxHP * 0.4
			}
			for _, u := range w.Units {
				if u.Mob == m && w.T > 25 && u.Pct() > 0.55 {
					u.HP = u.MaxHP * 0.5
				}
			}
			for _, u := range w.Players {
				in := sim.Input{Seq: uint16(w.Tick), Slot: -1}
				if w.T > 24 && w.T < 38 { // un rato pegados a él para provocar sus defensas de cerca
					for _, x := range w.Units {
						if x.Mob == m && !x.Dead && x.Pos.Dist(u.Pos) > 1.2 {
							in.MX, in.MY = x.Pos.X-u.Pos.X, x.Pos.Y-u.Pos.Y
							break
						}
					}
				}
				if w.T > 38 { // y otro alejándose para provocar cargas y saltos
					in.MX = math.Cos(w.T * 1.3)
					in.MY = math.Sin(w.T * 1.3)
				}
				w.Push(u, in)
			}
		} else {
			if ally != nil && !ally.Dead {
				w.Remove(ally, "fin")
			}
			for _, l := range ls {
				l.Juega()
			}
		}
		w.Step()
		for _, l := range ls {
			l.Recibe()
		}
		for _, e := range w.Out {
			if e.K == "a" {
				usos[fmt.Sprint(e.A[1])]++
			}
		}
		for _, x := range w.Notes {
			if x.K == "muerte" && x.U != nil && x.U.Mob == m {
				mata++
			}
		}
		w.Out, w.Notes = w.Out[:0], w.Notes[:0]
		for _, u := range w.Players { // no interesa la supervivencia, solo ver todos los ataques
			if u.Down || u.HP < u.MaxHP*0.3 {
				u.HP = u.MaxHP
				u.Down = false
			}
		}
	}
	var us, faltan []string
	dano := 0.0
	for _, u := range w.Players {
		dano += u.P.N.Taken
	}
	for _, a := range m.Attacks {
		us = append(us, fmt.Sprint(a.ID, "=", usos[a.ID]))
		if usos[a.ID] == 0 {
			faltan = append(faltan, a.ID)
		}
	}
	sort.Strings(us)
	if len(faltan) > 0 {
		mal += " ataques sin usar: " + strings.Join(faltan, ",")
	}
	if vivos() > 0 && m.Life == 0 {
		mal += " no se puede vencer"
	}
	if len(m.Attacks) > 0 && dano == 0 && m.AI != "flee" { // las ladronas roban y huyen: pegar es lo de menos
		mal += " no hace daño"
	}
	return fmt.Sprintf("%-18s %-8s L%-3d x%d t=%4.0f bajas=%d daño=%6.0f %v", m.ID, m.AI, lvl, n, w.T, mata, dano, us), mal
}

// TestElites: todos los modificadores de élite funcionan sobre varios enemigos.
func TestElites(t *testing.T) {
	es := ct.EliteL
	out, mal := make([]string, len(es)), make([]bool, len(es))
	enParalelo(len(es), func(i int) {
		e := es[i]
		mp := mapa.Arena("muertos", 15, 3, int64(i))
		w := sim.New(sim.Cfg{C: ct, Map: mp, Seed: int64(i) + 1})
		w.Mode = &modo{}
		for k, c := range []string{"paladin", "mago"} {
			ch, its := rpg.Kit(gen, rand.New(rand.NewSource(int64(i*7+k))), c, 50, rpg.KitOpt{})
			w.AddPlayer(rpg.Build(ct, ch, its, nil))
		}
		for _, m := range []string{"m_lobo", "m_acolito", "m_troll", "m_yeti"} {
			if d := ct.Mobs[m]; d != nil {
				w.SpawnMob(d, 50, mp.Center, sim.SpawnOpt{HP: 2.5, Elites: []*content.Elite{e}, Aggro: true, Tag: "sala"})
			}
		}
		var ls []*Local
		for k, u := range w.Players {
			ls = append(ls, NuevoLocal(w, u, int64(i*3+k)))
		}
		vivos := 1
		for w.T < 240 && vivos > 0 {
			for _, l := range ls {
				if w.T < 20 {
					w.Push(l.U, sim.Input{Seq: uint16(w.Tick), Slot: -1})
				} else {
					l.Juega()
				}
			}
			w.Step()
			for _, l := range ls {
				l.Recibe()
			}
			w.Out, w.Notes = w.Out[:0], w.Notes[:0]
			vivos = 0
			for _, u := range w.Units {
				if u.Kind == sim.KMob && !u.Dead {
					vivos++
				}
			}
			for _, u := range w.Players {
				if u.Down || u.HP < u.MaxHP*0.2 {
					u.HP, u.Down = u.MaxHP, false
				}
			}
		}
		mal[i] = vivos > 0
		out[i] = fmt.Sprintf("%-16s t=%4.0f quedan=%d recibido=%.1f vidas", e.ID, w.T, vivos, w.Players[0].P.N.Taken/w.Players[0].MaxHP+w.Players[1].P.N.Taken/w.Players[1].MaxHP)
	})
	for i, s := range out {
		if mal[i] {
			t.Error(s)
		} else {
			t.Log(s)
		}
	}
}
