package sim_test

import (
	"fmt"
	"math"
	"math/rand"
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

// banco es un modo mínimo para pruebas.
type banco struct {
	kills int
	at    sim.V
}

func (b *banco) Start(*sim.World)                          {}
func (b *banco) Tick(*sim.World)                           {}
func (b *banco) Killed(_ *sim.World, u, by *sim.Unit)      { b.kills++ }
func (b *banco) Interact(*sim.World, *sim.Unit, *sim.Prop) {}
func (b *banco) Joined(*sim.World, *sim.Unit)              {}
func (b *banco) Spawn(w *sim.World, _ *sim.Unit) sim.V     { return w.M.Start }
func (b *banco) Info(*sim.World) []any                     { return nil }

func mundo(seed int64, diff int) (*sim.World, *banco) {
	m := mapa.Arena("bosque", 22, 0, seed)
	w := sim.New(sim.Cfg{C: ct, Map: m, Seed: seed, Diff: ct.World.Diffs[diff]})
	b := &banco{}
	w.Mode = b
	return w, b
}

func heroe(w *sim.World, class string, lvl int, seed int64, load ...string) *sim.Unit {
	ch, its := rpg.Kit(gen, rand.New(rand.NewSource(seed)), class, lvl, rpg.KitOpt{})
	for i, id := range load {
		if id == "" {
			continue
		}
		if ct.Skills[id].Ult {
			ch.Load[4] = id
		} else {
			for j := range ch.Load {
				if ch.Load[j] == id {
					ch.Load[j] = ""
				}
			}
			ch.Load[i] = id
		}
	}
	s := rpg.Build(ct, ch, its, nil)
	s.UID, s.CID = fmt.Sprint("u", seed), fmt.Sprint("c", seed)
	return w.AddPlayer(s)
}

// sano comprueba que no hay valores imposibles.
func sano(t *testing.T, w *sim.World, where string) {
	t.Helper()
	for _, u := range w.Units {
		if math.IsNaN(u.Pos.X) || math.IsNaN(u.Pos.Y) || math.IsNaN(u.HP) || math.IsInf(u.HP, 0) || math.IsNaN(u.Dir) {
			t.Fatalf("%s: %s con valores no válidos pos=%v hp=%v dir=%v", where, u.Name, u.Pos, u.HP, u.Dir)
		}
		if u.HP > u.MaxHP+0.01 {
			t.Fatalf("%s: %s con más vida que la máxima %v/%v", where, u.Name, u.HP, u.MaxHP)
		}
		if u.Kind == sim.KPlayer && u.Alive() && w.M.BloqP(u.Pos, false) {
			t.Fatalf("%s: %s dentro de una pared en %v", where, u.Name, u.Pos)
		}
	}
	for _, e := range w.Out {
		_ = e.Append(nil)
	}
	w.Out, w.Notes = w.Out[:0], w.Notes[:0]
}

// TestHabilidades ejecuta cada habilidad con cada modificación contra un grupo de enemigos.
func TestHabilidades(t *testing.T) {
	for _, c := range ct.ClassL {
		for _, sk := range c.Skills {
			for aug := 0; aug <= len(sk.Augs); aug++ {
				w, _ := mundo(int64(aug)+7, 0)
				ch, its := rpg.Kit(gen, rand.New(rand.NewSource(1)), c.ID, 60, rpg.KitOpt{})
				ch.Load = [5]string{}
				slot := 1
				if sk.Ult {
					ch.Load[4], slot = sk.ID, 5
				} else {
					ch.Load[0] = sk.ID
				}
				ch.Skills[sk.ID] = &rpg.SkillSt{R: 5, A: aug}
				u := w.AddPlayer(rpg.Build(ct, ch, its, nil))
				var ms []*sim.Unit
				for i := 0; i < 5; i++ {
					p := u.Pos.Add(mapa.Pol(-math.Pi/2+float64(i-2)*0.35, 3.2))
					m := w.SpawnMob(ct.Mobs["m_condenado"], 60, w.M.Cercano(p, 0.5, false), sim.SpawnOpt{HP: 40, Dmg: 0.05})
					ms = append(ms, m)
				}
				seq := uint16(0)
				u.P.Res = 100
				u.HP = u.MaxHP * 0.6
				hp0 := 0.0
				for _, m := range ms {
					hp0 += m.HP
				}
				used := 0
				for i := 0; i < 20*14; i++ {
					seq++
					in := sim.Input{Seq: seq, Slot: -1, Dir: -math.Pi / 2, Dist: 3.2}
					if i%40 == 20 {
						in.Slot = slot
					} else if i%20 == 5 {
						in.Slot = 0
					}
					w.Push(u, in)
					cd := u.P.CD[slot]
					w.Step()
					if u.P.CD[slot] > cd+0.01 {
						used++
					}
					u.P.Res = math.Max(u.P.Res, 60)
					if i%10 == 0 {
						sano(t, w, sk.ID)
					}
				}
				hp1 := 0.0
				for _, m := range ms {
					hp1 += math.Max(0, m.HP)
				}
				if used == 0 {
					t.Errorf("%s (mod %d): no se pudo usar", sk.ID, aug)
				}
				if aug == 0 {
					t.Logf("%-18s usos %d daño %6.0f%% de ataque", sk.ID, used, 100*(hp0-hp1)/u.AtkV)
				}
			}
		}
	}
}
