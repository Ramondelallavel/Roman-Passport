package juego

import (
	"context"
	"encoding/json"
	"fmt"
	"math/rand"
	"strings"
	"testing"
	"time"

	"forja/internal/content"
	"forja/internal/rpg"
)

// cumple construye el hecho que satisface un objetivo, tal como lo emite el juego.
func (b *banco) cumple(o *content.Objective) []Hecho {
	h := Hecho{T: o.T, ID: o.ID, N: int64(o.N), Dif: o.Diff}
	ct := b.C
	switch o.T {
	case "kill":
		h.ID = "m_lobo"
		if f, ok := strings.CutPrefix(o.ID, "fam:"); ok {
			h.Fam = f
		} else if o.ID == "elite" {
			h.Eli = true
		} else if o.ID != "" && o.ID != "any" {
			h.ID = o.ID
			if ct.Mobs[o.ID] == nil {
				b.t.Errorf("objetivo de cacería imposible: %+v", *o)
			}
		}
	case "boss":
		if k, ok := strings.CutPrefix(o.ID, "kind:"); ok {
			h.ID, h.Kind = "b_morvath", k
		} else if o.ID == "" || o.ID == "any" {
			h.ID, h.Kind = "b_morvath", "region"
		} else if ct.Bosses[o.ID] == nil {
			b.t.Errorf("jefe imposible: %+v", *o)
		}
	case "event":
		h.ID, h.Reg = "asedio", o.ID
	case "forge":
		if o.ID != "" && o.ID != "any" && !tiene([]string{"mejorar", "fusionar", "encantar", "engarzar", "desguazar", "ritual", "receta"}, o.ID) {
			b.t.Errorf("trabajo de forja imposible: %+v", *o)
		}
	case "collect":
		if !(&Tx{J: b.Juego}).matOK(o.ID) {
			b.t.Errorf("material imposible: %+v", *o)
		}
	case "stat":
		if !tiene([]string{"criticos", "quiebres", "esquivas_perfectas", "reanimar", "oro"}, o.ID) {
			b.t.Errorf("estadística que nadie emite: %+v", *o)
		}
	case "visit":
		ok := false
		for _, g := range ct.Regions {
			for i := range g.Places {
				ok = ok || o.ID == fmt.Sprintf("%s:%d", g.ID, i) || o.ID == g.Places[i]
			}
		}
		if !ok {
			b.t.Logf("lugar %q (se comprueba en las pruebas de regiones)", o.ID)
		}
	case "dungeon":
		if o.ID != "" && o.ID != "any" && ct.Dungeons[o.ID] == nil {
			b.t.Errorf("mazmorra imposible: %+v", *o)
		}
	case "node", "world", "chest", "wave", "arena", "coop", "pvp", "guild", "abyss", "daily", "guildboss", "equip", "plus":
	default:
		b.t.Errorf("objetivo desconocido: %+v", *o)
	}
	return []Hecho{h}
}

// La historia completa, todas las secundarias y el prestigio se pueden jugar de principio a fin.
func TestMisiones(t *testing.T) {
	b := abre(t)
	u, h := b.alta(1, "barbaro", 1)
	hechas := 0
	hace := func(q *content.Quest) {
		b.op(u, func(tx *Tx) error {
			ch, err := tx.heroe(h)
			if err != nil {
				return err
			}
			for i := range q.Obj {
				for _, x := range b.cumple(&q.Obj[i]) {
					if err := tx.hecho(ch, x); err != nil {
						return err
					}
				}
			}
			if p := ch.Mis[q.ID]; !completa(q, p) {
				return fmt.Errorf("%s no se completa: %v de %+v", q.ID, p, q.Obj)
			}
			return nil
		})
		b.llama(u, "mision_cobra", map[string]any{"h": h, "id": q.ID})
		b.falla(u, "mision_cobra", map[string]any{"h": h, "id": q.ID})
		hechas++
	}
	nivel := func(l int) {
		b.op(u, func(tx *Tx) error {
			ch, err := tx.heroe(h)
			if err != nil {
				return err
			}
			for ch.Lvl < l {
				if err = tx.ganaXP(ch, b.C.Prog.XPFor(ch.Lvl)-ch.XP); err != nil {
					return err
				}
			}
			return nil
		})
	}
	for _, q := range b.C.QuestL {
		if q.Type != "principal" {
			continue
		}
		nivel(q.Lvl)
		e := b.entra(u)
		if e.Ch[0].Mis[q.ID] == nil {
			t.Fatalf("la historia no llega sola a %s: %v", q.ID, e.Ch[0].Mis)
		}
		hace(q)
	}
	for _, q := range b.C.QuestL {
		if q.Type == "principal" {
			continue
		}
		nivel(q.Lvl)
		b.llama(u, "mision_acepta", map[string]any{"h": h, "id": q.ID})
		b.falla(u, "mision_acepta", map[string]any{"h": h, "id": q.ID})
		b.falla(u, "mision_cobra", map[string]any{"h": h, "id": q.ID})
		hace(q)
	}
	e := b.entra(u)
	t.Logf("%d misiones; nivel %d, oro %d, %d objetos, %d por correo", hechas, e.Ch[0].Lvl, e.Cur["oro"], len(e.It), len(b.buzon(u)))
	if hechas != len(b.C.QuestL) {
		t.Fatalf("faltan misiones: %d de %d", hechas, len(b.C.QuestL))
	}
	b.cuadra(u)
	// prestigio
	nivel(100)
	eq := 0
	for _, it := range b.entra(u).It {
		if it.Eq != "" {
			eq++
		}
	}
	b.llama(u, "prestigio", map[string]any{"h": h})
	e = b.entra(u)
	c := e.Ch[0]
	if c.Lvl != 1 || c.Prest != 1 || c.Mis["p_bosque_1"] == nil || len(c.Hec) != len(b.C.QuestL)-64 {
		t.Fatalf("prestigio: %+v", c.Char)
	}
	b.falla(u, "prestigio", map[string]any{"h": h})
	b.falla(u, "estrella", map[string]any{"id": "nada"})
	pr := 0
	for _, s := range b.C.Stars {
		if len(s.Req) == 0 {
			b.llama(u, "estrella", map[string]any{"id": s.ID})
			pr++
			break
		}
	}
	if pr == 0 {
		t.Fatal("ninguna estrella inicial")
	}
	b.op(u, func(tx *Tx) error { tx.suma("prestigios", 200); return nil }) // puntos de sobra para recorrerla entera
	for ronda := 0; ronda < 40; ronda++ {
		for _, s := range b.C.Stars {
			if e = nil; s != nil {
				_, _ = b.prueba(u, "estrella", map[string]any{"id": s.ID})
			}
		}
		var est map[string]int
		_ = json.Unmarshal(b.entra(u).Doc["est"], &est)
		if len(est) == len(b.C.Stars) {
			break
		}
	}
	var est map[string]int
	_ = json.Unmarshal(b.entra(u).Doc["est"], &est)
	if len(est) != len(b.C.Stars) {
		t.Fatalf("solo se encienden %d de %d estrellas", len(est), len(b.C.Stars))
	}
	b.da(u, map[string]int64{"gemas": 100}, nil)
	b.llama(u, "estrella", map[string]any{"r": true})
	b.cuadra(u)
}

func (b *banco) buzon(u string) []*Carta {
	b.t.Helper()
	l, err := b.Buzon(context.Background(), u)
	if err != nil {
		b.t.Fatal(err)
	}
	return l
}

// Todos los encargos pueden completarse y cobrarse una sola vez.
func TestEncargos(t *testing.T) {
	b := abre(t)
	u, h := b.alta(1, "mago", 60)
	b.da(u, map[string]int64{"oro": 10_000}, nil)
	b.llama(u, "gremio_funda", map[string]any{"n": "Prueba", "s": "PRU"})
	pon := func(dia, sem []*content.Task) {
		b.op(u, func(tx *Tx) error {
			tx.D.Dia, tx.D.Sem = Tareas{N: Dia(tx.Now)}, Tareas{N: Semana(tx.Now)}
			for _, k := range dia {
				tx.D.Dia.L = append(tx.D.Dia.L, TareaSt{ID: k.ID})
			}
			for _, k := range sem {
				tx.D.Sem.L = append(tx.D.Sem.L, TareaSt{ID: k.ID})
			}
			return nil
		})
	}
	pon(b.C.Daily, b.C.Weekly)
	antes := b.entra(u)
	for _, k := range append(append([]*content.Task{}, b.C.Daily...), b.C.Weekly...) {
		o := k.Obj
		b.op(u, func(tx *Tx) error {
			ch, err := tx.heroe(h)
			if err != nil {
				return err
			}
			for _, x := range b.cumple(&o) {
				if o.T == "guild" || o.T == "daily" {
					err = tx.avanzaTareas(&x)
				} else {
					err = tx.hecho(ch, x)
				}
				if err != nil {
					return err
				}
			}
			return nil
		})
		var d struct{ L []TareaSt }
		ok := false
		e := b.entra(u)
		for _, s := range []string{"dia", "sem"} {
			_ = json.Unmarshal(e.Doc[s], &d)
			for _, x := range d.L {
				ok = ok || (x.ID == k.ID && x.H == 1)
			}
		}
		if !ok {
			t.Errorf("%s no se completa: %+v", k.ID, k.Obj)
		}
	}
	b.llama(u, "tarea_cobra", map[string]any{"id": b.C.Daily[0].ID})
	b.falla(u, "tarea_cobra", map[string]any{"id": b.C.Daily[0].ID})
	s := b.llama(u, "tarea_cobra", map[string]any{"id": "*"})
	b.falla(u, "tarea_cobra", map[string]any{"id": "*"})
	todas := 0
	for _, a := range s.Av {
		if a.K == "tareas_todas" {
			todas++
		}
	}
	if todas != 2 {
		t.Errorf("premios por completarlas todas: %d", todas)
	}
	e := b.entra(u)
	t.Logf("oro %d → %d, gemas %d → %d, temporada %s", antes.Cur["oro"], e.Cur["oro"], antes.Cur["gemas"], e.Cur["gemas"], e.Doc["tem"])
	// al día siguiente hay encargos nuevos; se puede cambiar uno
	b.avanza(24 * time.Hour)
	e = b.entra(u)
	var d Tareas
	_ = json.Unmarshal(e.Doc["dia"], &d)
	if len(d.L) != 5 || d.L[0].H != 0 {
		t.Fatalf("encargos del día siguiente: %s", e.Doc["dia"])
	}
	b.llama(u, "tarea_cambia", map[string]any{"id": d.L[1].ID})
	b.falla(u, "tarea_cambia", map[string]any{"id": d.L[2].ID})
	b.cuadra(u)
	// misiones de gremio
	for _, k := range b.C.GuildT {
		for _, x := range b.cumple(&k.Obj) {
			if n, _ := avance(&k.Obj, &x); n <= 0 {
				t.Errorf("misión de gremio imposible: %s %+v", k.ID, k.Obj)
			}
		}
	}
}

// Todos los logros se consiguen con las estadísticas que emite el juego y sus premios son válidos.
func TestLogros(t *testing.T) {
	b := abre(t)
	u, _ := b.alta(1, "paladin", 5)
	b.op(u, func(tx *Tx) error {
		for k, l := range b.C.AchByStat {
			m := int64(0)
			for _, a := range l {
				m = max(m, a.N)
			}
			tx.maximo(k, m)
		}
		return nil
	})
	var log map[string]int
	_ = json.Unmarshal(b.entra(u).Doc["log"], &log)
	if len(log) != len(b.C.Achs) {
		t.Fatalf("logros conseguidos: %d de %d", len(log), len(b.C.Achs))
	}
	b.llama(u, "logro", map[string]any{"id": b.C.Achs[0].ID})
	b.falla(u, "logro", map[string]any{"id": b.C.Achs[0].ID})
	b.llama(u, "logro", map[string]any{"id": "*"})
	b.falla(u, "logro", map[string]any{"id": "*"})
	e := b.entra(u)
	t.Logf("tras %d logros: gemas %d, títulos %s", len(log), e.Cur["gemas"], e.Doc["tit"])
	b.cuadra(u)
}

func TestTemporada(t *testing.T) {
	b := abre(t)
	u, _ := b.alta(1, "paladin", 40)
	v, _ := b.alta(2, "mago", 40)
	s := &b.C.Season
	b.falla(u, "temporada", map[string]any{"i": 0})
	for _, x := range []string{u, v} {
		b.op(x, func(tx *Tx) error { tx.xpTemporada(s.XP * 1000); return nil })
	}
	b.llama(u, "temporada", map[string]any{"i": 3})
	b.falla(u, "temporada", map[string]any{"i": 3})
	b.llama(u, "temporada", map[string]any{"i": -1})
	b.falla(u, "temporada", map[string]any{"i": -1})
	e := b.entra(u)
	t.Logf("temporada completa: %v %v, %d objetos", e.Cur, e.Mat, len(e.It))
	// la cuenta que no recogió nada lo recibe por correo al cambiar la temporada
	b.op(v, func(tx *Tx) error {
		tx.D.Pvp["duelo"] = &PvpSt{R: 1620, Max: 1710, W: 20, L: 10, T: tx.D.Tem.N}
		return nil
	})
	b.avanza(time.Duration(s.Weeks) * 7 * 24 * time.Hour)
	b.entra(v)
	l := b.buzon(v)
	if len(l) != 2 {
		t.Fatalf("cartas de fin de temporada: %d", len(l))
	}
	b.llama(v, "correo_cobra", map[string]any{"id": 0})
	b.falla(v, "correo_cobra", map[string]any{"id": 0})
	e2 := b.entra(v)
	if e2.Cur["gemas"] < e.Cur["gemas"] {
		t.Errorf("por correo llegaron %d gemas; recogiendo a mano, %d", e2.Cur["gemas"], e.Cur["gemas"])
	}
	var p map[string]*PvpSt
	_ = json.Unmarshal(e2.Doc["pvp"], &p)
	if p["duelo"].R != 1310 || p["duelo"].W != 0 {
		t.Errorf("reinicio de rango: %+v", p["duelo"])
	}
	b.llama(v, "correo_borra", map[string]any{"id": 0})
	if n := len(b.buzon(v)); n != 0 {
		t.Errorf("quedan %d cartas", n)
	}
	b.cuadra(u)
	b.cuadra(v)
}

// Todo lo que se vende se puede comprar, respeta sus límites y entrega lo prometido.
func TestTiendas(t *testing.T) {
	b := abre(t)
	u, _ := b.alta(1, "cazador", 100)
	rico := map[string]int64{}
	for _, c := range b.C.Currencies {
		rico[c.ID] = c.Cap
	}
	b.op(u, func(tx *Tx) error {
		tx.D.Pvp["duelo"] = &PvpSt{R: 2500, Max: 2500, W: 1, T: tx.D.Tem.N}
		return nil
	})
	b.da(u, rico, nil)
	b.falla(u, "comprar", map[string]any{"t": "gremio", "id": b.C.Shops["gremio"].Items[0].ID})
	b.llama(u, "gremio_funda", map[string]any{"n": "Prueba", "s": "PRU"})
	if _, err := b.DB.Exec(`UPDATE fe_guild SET lvl = 20`); err != nil {
		t.Fatal(err)
	}
	n := 0
	for id, s := range b.C.Shops {
		for _, i := range s.Items {
			b.da(u, rico, nil)
			b.vacia(u)
			veces := 1
			if i.Limit > 0 {
				veces = i.Limit
			}
			for k := 0; k < min(veces, 12); k++ {
				if _, err := b.prueba(u, "comprar", map[string]any{"t": id, "id": i.ID, "n": 1}); err != nil {
					m, ok := EsDeJuego(err)
					if !ok || !(strings.Contains(m, "Ya") || strings.Contains(m, "más")) {
						t.Errorf("%s/%s: %v", id, i.ID, err)
					}
					break
				}
				n++
			}
			if i.Limit > 0 && i.Limit <= 12 {
				if _, err := b.prueba(u, "comprar", map[string]any{"t": id, "id": i.ID, "n": 1}); err == nil {
					t.Errorf("%s/%s supera su límite", id, i.ID)
				}
			}
		}
		s1 := b.llama(u, "tienda", map[string]any{"t": id})
		if s.Rot > 0 {
			for k := 0; k < s.Rot; k++ {
				b.da(u, rico, nil)
				b.vacia(u)
				b.llama(u, "comprar", map[string]any{"t": id, "i": k})
				b.falla(u, "comprar", map[string]any{"t": id, "i": k})
			}
			b.op(u, func(tx *Tx) error {
				van := map[string]bool{}
				for _, g := range tx.D.Rot.L {
					sl := b.C.Items.Defs[g.It.Def].Slot
					if van[sl] {
						t.Errorf("dos piezas de %s en el género del mismo día", sl)
					}
					van[sl] = true
				}
				if !van["arma"] {
					t.Error("ningún arma en el género del día")
				}
				return nil
			})
			s2 := b.llama(u, "tienda", map[string]any{"t": id})
			if js(s1.Res) == js(s2.Res) {
				t.Error("el género vendido sigue a la venta")
			}
		}
	}
	for _, x := range []map[string]any{{"t": "nada", "id": "x"}, {"t": "general", "id": "x"}, {"t": "general", "id": b.C.Shops["general"].Items[0].ID, "n": 100}, {"t": "general", "i": 99}, {"t": "general", "i": -1}} {
		b.falla(u, "comprar", x)
	}
	pobre, _ := b.alta(2, "mago", 1)
	for id, s := range b.C.Shops {
		for _, i := range s.Items {
			if _, err := b.prueba(pobre, "comprar", map[string]any{"t": id, "id": i.ID, "n": 99}); err == nil {
				t.Errorf("%s/%s: comprado sin dinero", id, i.ID)
			}
		}
	}
	t.Logf("%d compras", n)
	b.cuadra(u)
	b.cuadra(pobre)
}

// vacia deshace la bolsa para que nunca se llene durante una prueba.
func (b *banco) vacia(u string) {
	b.t.Helper()
	b.op(u, func(tx *Tx) error {
		l, err := tx.todos()
		if err != nil {
			return err
		}
		for _, it := range l {
			if it != nil && it.Eq == "" && !it.Stash {
				if err = tx.borra(it, "prueba"); err != nil {
					return err
				}
			}
		}
		return nil
	})
}

// La forja completa sobre todos los tipos de objeto.
func TestForjaCompleta(t *testing.T) {
	b := abre(t)
	u, h := b.alta(1, "caballero", 100)
	mats := map[string]int64{}
	for _, m := range b.C.Materials {
		mats[m.ID] = 5_000_000
	}
	for _, g := range b.C.GemL {
		for q := range b.C.GemQ {
			mats[fmt.Sprintf("%s:%d", g.ID, q)] = 5000
		}
	}
	rico := map[string]int64{"oro": 2_000_000_000, "fragmentos": 500_000, "gemas": 1_000_000}
	b.da(u, rico, mats)
	rng := rand.New(rand.NewSource(4))
	cre := func(rar int, slot string) *ItemVista {
		var id int64
		b.op(u, func(tx *Tx) error {
			var it *rpg.Item
			if rar == 6 {
				it = b.G.Ancestral(rng, b.C.Classes["caballero"], 100, slot)
			} else {
				it = b.G.Item(rng, rar, 90+rng.Intn(10), slot, b.C.Classes["caballero"], "")
			}
			err := tx.DaItem(it, "prueba")
			id = it.ID
			return err
		})
		return b.item(u, id)
	}
	ranuras := []string{"arma", "secundaria", "yelmo", "hombreras", "pecho", "guantes", "pantalones", "botas", "amuleto", "anillo", "reliquia"}
	encs := map[string]bool{}
	for rar := 0; rar <= 6; rar++ {
		for _, sl := range ranuras {
			b.da(u, rico, nil)
			it := cre(rar, sl)
			p := map[string]any{"it": it.ID}
			b.llama(u, "forja_info", p)
			tope := b.C.Rarities[rar].MaxPlus
			for n := 0; b.item(u, it.ID).Plus < tope; n++ {
				if n > 400 {
					t.Fatalf("%s no llega a +%d", it.Def, tope)
				}
				b.llama(u, "mejorar", map[string]any{"it": it.ID, "c": n % 3})
				if n%25 == 0 {
					b.da(u, rico, nil)
				}
			}
			b.falla(u, "mejorar", p)
			b.falla(u, "mejorar", map[string]any{"it": it.ID, "c": 9})
			for i := range it.Aff {
				s := b.llama(u, "refundir", map[string]any{"it": it.ID, "i": i})
				var r struct{ Ops []any }
				_ = json.Unmarshal([]byte(js(s.Res)), &r)
				b.llama(u, "refundir_elige", map[string]any{"k": len(r.Ops)})
				b.falla(u, "refundir_elige", map[string]any{"k": 1})
			}
			b.falla(u, "refundir", map[string]any{"it": it.ID, "i": 99})
			b.falla(u, "refundir", map[string]any{"it": it.ID, "i": -1})
			for k := 0; k < 6; k++ {
				if _, err := b.prueba(u, "engarce", p); err != nil {
					break
				}
			}
			it = b.item(u, it.ID)
			if len(it.Gems) != b.C.Forge.Socket.Max[rar] {
				t.Errorf("%s: %d engarces, máximo %d", it.Def, len(it.Gems), b.C.Forge.Socket.Max[rar])
			}
			for i := range it.Gems {
				b.llama(u, "gema", map[string]any{"it": it.ID, "i": i, "id": fmt.Sprintf("%s:2", b.C.GemL[(i+rar)%len(b.C.GemL)].ID)})
				b.llama(u, "gema", map[string]any{"it": it.ID, "i": i, "id": fmt.Sprintf("%s:3", b.C.GemL[i%len(b.C.GemL)].ID)})
			}
			b.falla(u, "gema", map[string]any{"it": it.ID, "i": 9, "id": "g_rubi:1"})
			for id := range b.C.Enchants {
				if _, err := b.prueba(u, "encantar", map[string]any{"it": it.ID, "id": id}); err == nil {
					encs[id] = true
				} else if _, ok := EsDeJuego(err); !ok {
					t.Error(err)
				}
			}
			if x := b.item(u, it.ID); x.Pod < it.Pod || x.Pod <= 0 {
				t.Errorf("%s pierde poder: %d → %d", it.Def, it.Pod, x.Pod)
			}
			b.vacia(u)
		}
	}
	if len(encs) != len(b.C.Enchants) {
		t.Errorf("encantamientos aplicados: %d de %d", len(encs), len(b.C.Enchants))
	}
	// fusión en cada rareza
	for rar := 0; rar < 5; rar++ {
		ok, ko := 0, 0
		for n := 0; n < 40 && (ok == 0 || (ko == 0 && b.C.Forge.Fusion.Chance[rar] < 1)); n++ {
			var ids []int64
			for k := 0; k < 3; k++ {
				ids = append(ids, cre(rar, "").ID)
			}
			b.llama(u, "fusion_info", map[string]any{"its": ids})
			b.falla(u, "fusionar", map[string]any{"its": []int64{ids[0], ids[0], ids[1]}})
			s := b.llama(u, "fusionar", map[string]any{"its": ids, "e": n%2 == 1})
			if strings.Contains(js(s.Res), `"ok":true`) {
				ok++
				if len(s.It) != 1 || s.It[0].Rar != rar+1 {
					t.Errorf("fusión de rareza %d: %s", rar, js(s.It))
				}
			} else {
				ko++
			}
			b.falla(u, "fusionar", map[string]any{"its": ids})
			b.vacia(u)
			b.da(u, rico, nil)
		}
		t.Logf("fusión %d: %d éxitos, %d fracasos (probabilidad %.2f)", rar, ok, ko, b.C.Forge.Fusion.Chance[rar])
	}
	// ritual ancestral
	it := cre(5, "arma")
	b.falla(u, "ritual", map[string]any{"it": it.ID})
	b.op(u, func(tx *Tx) error {
		x, err := tx.objeto(it.ID)
		if err != nil {
			return err
		}
		x.Plus = b.C.Forge.Ritual.MinPlus
		tx.toca(x)
		return nil
	})
	s := b.llama(u, "ritual", map[string]any{"it": it.ID})
	b.falla(u, "ritual", map[string]any{"it": it.ID})
	var r struct {
		It  int64
		Def string
		N   int64
	}
	_ = json.Unmarshal([]byte(js(s.Res)), &r)
	x := b.item(u, r.It)
	if x.Rar != 6 || x.Serial == 0 || x.By != "Probador1" || !x.Lock {
		t.Fatalf("ancestral: %s", js(x))
	}
	if !tiene(b.ext.anun, "ancestral") {
		t.Errorf("sin anuncio del ritual: %v", b.ext.anun)
	}
	b.falla(u, "vender", map[string]any{"its": []int64{r.It}}) // nace bloqueado
	// recetas, gemas y transmutaciones
	for id, rc := range b.C.Recipes {
		b.da(u, rico, nil)
		b.llama(u, "receta", map[string]any{"id": id, "n": 1})
		_ = rc
	}
	for _, g := range b.C.GemL {
		for q := 0; q+1 < len(b.C.GemQ); q++ {
			b.llama(u, "gema_fusion", map[string]any{"id": fmt.Sprintf("%s:%d", g.ID, q), "n": 2})
		}
		b.falla(u, "gema_fusion", map[string]any{"id": fmt.Sprintf("%s:%d", g.ID, len(b.C.GemQ)-1)})
	}
	nt := 0
	for _, m := range b.C.Materials {
		for _, o := range b.C.Materials {
			if m.Reg == nil || o.Reg == nil || *m.Reg != *o.Reg || m.ID == o.ID {
				continue
			}
			d := o.Tier - m.Tier
			if d == 1 || d == -1 {
				b.da(u, rico, nil)
				b.llama(u, "transmutar", map[string]any{"de": m.ID, "a": o.ID, "n": 3})
				nt++
			} else {
				b.falla(u, "transmutar", map[string]any{"de": m.ID, "a": o.ID, "n": 3})
			}
		}
	}
	t.Logf("%d transmutaciones", nt)
	b.da(u, nil, map[string]int64{"llave_eclipse": 30})
	b.vacia(u)
	b.llama(u, "cofre", map[string]any{"k": "eclipse", "n": 10})
	b.falla(u, "cofre", map[string]any{"k": "madera", "n": 1})
	b.llama(u, "mejor_equipo", map[string]any{"h": h})
	b.cuadra(u)
}

func (b *banco) item(u string, id int64) *ItemVista {
	b.t.Helper()
	for _, it := range b.entra(u).It {
		if it.ID == id {
			return it
		}
	}
	b.t.Fatalf("falta el objeto %d", id)
	return nil
}

// La bolsa llena nunca pierde botín: pasa al correo y se recoge después.
func TestBolsaLlena(t *testing.T) {
	b := abre(t)
	u, _ := b.alta(1, "asesino", 50)
	rng := rand.New(rand.NewSource(1))
	mete := func(n, rar int) {
		b.op(u, func(tx *Tx) error {
			for i := 0; i < n; i++ {
				if err := tx.DaItem(b.G.Item(rng, rar, 50, "", nil, ""), "prueba"); err != nil {
					return err
				}
			}
			return nil
		})
	}
	libre := func() int {
		n := 0
		for _, it := range b.entra(u).It {
			if it.Eq == "" && !it.Stash {
				n++
			}
		}
		return b.C.Prog.Bag - n
	}
	mete(libre()+100, 3)
	if libre() != 0 {
		t.Fatalf("huecos: %d", libre())
	}
	n := 0
	for _, c := range b.buzon(u) {
		n += len(c.Rec.It)
	}
	if n != 100 {
		t.Fatalf("objetos en el correo: %d", n)
	}
	b.falla(u, "correo_cobra", map[string]any{"id": 0})
	b.falla(u, "correo_borra", map[string]any{"id": b.buzon(u)[0].ID})
	// haciendo sitio se recoge todo, por partes
	rec := 0
	for v := 0; v < 5; v++ {
		var ids []int64
		for _, it := range b.entra(u).It {
			if it.Eq == "" && len(ids) < 30 {
				ids = append(ids, it.ID)
			}
		}
		b.llama(u, "desguazar", map[string]any{"its": ids})
		if _, err := b.prueba(u, "correo_cobra", map[string]any{"id": 0}); err != nil {
			t.Log(err)
			break
		}
		rec++
	}
	n = 0
	for _, c := range b.buzon(u) {
		if !c.Cobr {
			n += len(c.Rec.It)
		}
	}
	if n != 0 {
		t.Fatalf("tras %d recogidas quedan %d objetos en el correo", rec, n)
	}
	// un aluvión enorme acaba en materiales, salvo lo valioso
	mete(700, 2)
	mete(5, 4)
	leg := 0
	for _, c := range b.buzon(u) {
		if !c.Cobr && c.Rec != nil {
			for _, it := range c.Rec.It {
				if it.Rar == 4 {
					leg++
				}
			}
		}
	}
	for _, it := range b.entra(u).It {
		if it.Rar == 4 {
			leg++
		}
	}
	if leg != 5 {
		t.Fatalf("legendarios conservados: %d de 5", leg)
	}
	b.cuadra(u)
}

func TestEquipoYAlijo(t *testing.T) {
	b := abre(t)
	for i, c := range b.C.ClassL {
		u, h := b.alta(i+1, c.ID, 45)
		rng := rand.New(rand.NewSource(int64(i)))
		b.op(u, func(tx *Tx) error {
			for k := 0; k < 60; k++ {
				if err := tx.DaItem(b.G.Item(rng, 2+rng.Intn(3), 40+rng.Intn(5), "", c, ""), "prueba"); err != nil {
					return err
				}
			}
			return tx.DaItem(b.G.Item(rng, 3, 90, "arma", c, ""), "prueba")
		})
		antes := b.entra(u).Ch[0].Pod
		s := b.llama(u, "mejor_equipo", map[string]any{"h": h})
		e := b.entra(u)
		if e.Ch[0].Pod <= antes {
			t.Errorf("%s: poder %d → %d (%s)", c.ID, antes, e.Ch[0].Pod, js(s.Res))
		}
		pr := map[string]int{}
		var alto, eqd *ItemVista
		for _, it := range e.It {
			if it.Eq != "" {
				pr[it.Eq]++
				if it.Req > 45 {
					t.Errorf("%s lleva un objeto de nivel %d", c.ID, it.Req)
				}
				eqd = it
			} else if it.Req > 45 {
				alto = it
			}
		}
		for k, n := range pr {
			if n > 1 {
				t.Errorf("%s: %d objetos en %s", c.ID, n, k)
			}
		}
		if len(pr) < 8 {
			t.Errorf("%s: solo %d ranuras ocupadas", c.ID, len(pr))
		}
		if alto != nil {
			b.falla(u, "equipar", map[string]any{"h": h, "it": alto.ID, "eq": "arma"})
			b.llama(u, "alijo", map[string]any{"its": []int64{alto.ID}, "v": true})
			b.falla(u, "vender", map[string]any{"its": []int64{alto.ID, alto.ID}})
		}
		b.falla(u, "vender", map[string]any{"its": []int64{eqd.ID}})
		b.falla(u, "desguazar", map[string]any{"its": []int64{eqd.ID}})
		b.falla(u, "vender", map[string]any{"its": []int64{}})
		b.falla(u, "equipar", map[string]any{"h": h, "it": eqd.ID, "eq": "nariz"})
		b.llama(u, "equipar", map[string]any{"h": h, "it": 0, "eq": eqd.Eq}) // quitar
		b.cuadra(u)
	}
}
