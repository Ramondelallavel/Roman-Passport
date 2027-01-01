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
					cd, cargas := u.P.CD[slot], u.P.Ch[slot]
					w.Step()
					if u.P.CD[slot] > cd+0.01 || u.P.Ch[slot] < cargas {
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

// TestTareaInterrumpida comprueba que toda tarea que se corta (abrir un cofre, reanimar) se comunica a quien la veía
// avanzar, y que después se puede volver a empezar.
func TestTareaInterrumpida(t *testing.T) {
	canal := func(w *sim.World, u *sim.Unit, v float64) float64 { // último progreso comunicado a «u»
		for _, e := range w.Out {
			if e.K == "ch" && e.To == u {
				v = e.A[0].(float64)
			}
		}
		w.Out = w.Out[:0]
		return v
	}
	for _, c := range []struct {
		n     string
		corta func(w *sim.World, u *sim.Unit, in *sim.Input)
	}{
		{"moverse", func(w *sim.World, u *sim.Unit, in *sim.Input) { in.MX = -1 }},
		{"atacar", func(w *sim.World, u *sim.Unit, in *sim.Input) { in.Slot = sim.SlotBasic }},
		{"esquivar", func(w *sim.World, u *sim.Unit, in *sim.Input) { in.Slot = sim.SlotDodge }},
		{"habilidad", func(w *sim.World, u *sim.Unit, in *sim.Input) { in.Slot = 1 }},
		{"golpe", func(w *sim.World, u *sim.Unit, in *sim.Input) { w.Golpea(u) }},
		{"caer", func(w *sim.World, u *sim.Unit, in *sim.Input) { w.Derriba(u) }},
		{"desconexión", func(w *sim.World, u *sim.Unit, in *sim.Input) { w.Leave(u) }},
		{"objeto retirado", func(w *sim.World, u *sim.Unit, in *sim.Input) { w.SetProp(w.Props[0], 1, false) }},
		{"acabar", nil},
	} {
		w, _ := mundo(3, 0)
		u := heroe(w, "caballero", 30, 1)
		u.P.Ready = true
		w.AddProp(&sim.Prop{K: "cofre", Name: "Cofre", P: u.Pos.Add(sim.V{X: 1}), R: 0.8, Hold: 2.5, Key: "madera"})
		seq, v, visto := uint16(0), 0.0, 0.0
		paso := func(in sim.Input) {
			seq++
			in.Seq = seq
			w.Push(u, in)
			w.Step()
			v = canal(w, u, v)
			visto = math.Max(visto, v)
		}
		paso(sim.Input{Slot: sim.SlotUse})
		for i := 0; i < 20; i++ {
			paso(sim.Input{Slot: -1})
		}
		if visto < 0.2 {
			t.Fatalf("%s: la tarea no avanza (%v)", c.n, visto)
		}
		// repetir la pulsación no la reinicia
		antes := v
		paso(sim.Input{Slot: sim.SlotUse})
		for i := 0; i < 4; i++ {
			paso(sim.Input{Slot: -1})
		}
		if v < antes {
			t.Errorf("%s: pulsar otra vez la reinicia (%v → %v)", c.n, antes, v)
		}
		for i := 0; i < 60; i++ {
			in := sim.Input{Slot: -1}
			if c.corta != nil && (i == 0 || c.n == "moverse") {
				c.corta(w, u, &in)
			}
			paso(in)
		}
		if v != 0 {
			t.Errorf("%s: el teléfono se queda creyendo que la tarea sigue al %.0f %%", c.n, v*100)
		}
	}
}

// Las habilidades que guardan varias cargas tienen que decir la verdad al jugador: sin cargas el botón muestra lo que
// falta para la siguiente, los efectos que acortan esperas también les valen y se recargan hasta el máximo.
func TestCargas(t *testing.T) {
	n := 0
	for _, c := range ct.ClassL {
		for _, sk := range c.Skills {
			for aug := 0; aug <= len(sk.Augs); aug++ {
				if sk.Ult {
					continue
				}
				w, _ := mundo(int64(aug)+3, 0)
				ch, its := rpg.Kit(gen, rand.New(rand.NewSource(1)), c.ID, 60, rpg.KitOpt{})
				ch.Load = [5]string{sk.ID}
				ch.Skills[sk.ID] = &rpg.SkillSt{R: 5, A: aug}
				u := w.AddPlayer(rpg.Build(ct, ch, its, nil))
				w.SpawnMob(ct.Mobs["m_condenado"], 60, w.M.Cercano(u.Pos.Add(mapa.Pol(-math.Pi/2, 3)), 0.5, false), sim.SpawnOpt{HP: 4000, Dmg: 0.01})
				a := u.P.S.Slots[0]
				if a == nil || a.Charges <= 1 {
					continue
				}
				n++
				que := fmt.Sprintf("%s/%s (%d)", c.ID, sk.ID, aug)
				seq := uint16(0)
				paso := func(slot int) {
					seq++
					u.HP = u.MaxHP
					u.P.Res = 100
					w.Push(u, sim.Input{Seq: seq, Slot: slot, Dir: -math.Pi / 2, Dist: 3})
					w.Step()
				}
				for i := 0; i < 20 && !u.P.Ready; i++ {
					paso(-1)
				}
				if u.P.Ch[1] != a.Charges {
					t.Fatalf("%s: empieza con %d cargas de %d", que, u.P.Ch[1], a.Charges)
				}
				for i := 0; i < 20*6 && u.P.Ch[1] > 0; i++ {
					if i%8 == 0 {
						paso(1)
					} else {
						paso(-1)
					}
				}
				if u.P.Ch[1] != 0 {
					t.Errorf("%s: no consigue gastar las cargas: quedan %d", que, u.P.Ch[1])
					continue
				}
				falta := w.Vuelve(u, 1)
				if falta < 0.3 {
					t.Errorf("%s: sin cargas, pero el botón dice que faltan %.2f s", que, falta)
				}
				w.Acorta(u, 1)
				if d := falta - w.Vuelve(u, 1); falta > 1 && (d < 0.99 || d > 1.01) {
					t.Errorf("%s: acortar un segundo ha quitado %.2f", que, d)
				}
				falta = w.Vuelve(u, 1)
				for i := 0; i < int(falta*20)+2 && u.P.Ch[1] == 0; i++ {
					paso(-1)
				}
				if u.P.Ch[1] != 1 {
					t.Errorf("%s: pasado su tiempo tiene %d cargas", que, u.P.Ch[1])
				}
				for i := 0; i < 20*90 && u.P.Ch[1] < a.Charges; i++ {
					paso(-1)
				}
				if u.P.Ch[1] != a.Charges || w.Vuelve(u, 1) > 0.05 {
					t.Errorf("%s: no se recarga del todo: %d de %d, faltan %.1f", que, u.P.Ch[1], a.Charges, w.Vuelve(u, 1))
				}
			}
		}
	}
	if n < 5 {
		t.Fatalf("solo se han probado %d habilidades con cargas", n)
	}
	t.Logf("%d habilidades con varias cargas", n)
}

// TestVelocidad comprueba que los porcentajes de velocidad mejoran los metros por segundo de la clase (y no se suman a
// ellos), que tienen tope y que la ventaja de ir fuera de combate aparece y desaparece cuando toca.
func TestVelocidad(t *testing.T) {
	for _, c := range ct.ClassL {
		base := 0.0
		for _, m := range c.Base {
			if m.S == content.MS {
				base = m.V
			}
		}
		ch, its := rpg.Kit(gen, rand.New(rand.NewSource(3)), c.ID, 100, rpg.KitOpt{})
		s := rpg.Build(ct, ch, its, nil)
		if s.Spd != base {
			t.Fatalf("%s: la velocidad de la clase es %.2f y la hoja dice %.2f", c.ID, base, s.Spd)
		}
		for _, x := range []struct{ pct, fuera, quiere, luego float64 }{{0, 0, 1, 1}, {6, 0, 1.06, 1.06}, {5, 10, 1.15, 1.05}, {300, 0, 1.45, 1.45}} {
			s.Base[content.MS], s.Base[content.MsOoc] = x.pct, x.fuera
			w, _ := mundo(5, 0)
			u := w.AddPlayer(s)
			anda := func(seg float64) float64 {
				p, seq := u.Pos, u.P.Ack
				for i := 0; i < int(seg*20); i++ {
					seq++
					w.Push(u, sim.Input{Seq: seq, MX: 1, Slot: -1})
					w.Step()
				}
				return u.Pos.Dist(p) / seg
			}
			w.Push(u, sim.Input{Seq: 1, Slot: -1})
			w.Step()
			v := anda(1)
			u.LastHit = w.T
			w.Step()
			if h := anda(.5); math.Abs(v-base*x.quiere) > base*.06 || math.Abs(h-base*x.luego) > base*.11 {
				t.Errorf("%s con +%.0f%% (y +%.0f%% fuera de combate): anda a %.2f m/s y tras un golpe a %.2f; debía ser %.2f y %.2f", c.ID, x.pct, x.fuera, v, h, base*x.quiere, base*x.luego)
			}
		}
	}
}
