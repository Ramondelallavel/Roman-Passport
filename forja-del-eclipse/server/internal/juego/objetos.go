package juego

import (
	"database/sql"
	"encoding/json"
	"fmt"
	"sort"
	"strings"

	"forja/internal/rpg"
)

func datosItem(it *rpg.Item) string {
	x := *it // lo que ya tiene columna propia no se repite en el documento
	x.ID, x.Def, x.Rar, x.Eq, x.Lock, x.New, x.Stash, x.Char = 0, "", 0, "", false, false, false, 0
	return js(x)
}

const colsItem = `id, char_id, eq, alijo, bloq, nuevo, def, rar, data`

func leeItem(r interface{ Scan(...any) error }) (*rpg.Item, error) {
	it := &rpg.Item{}
	var ch sql.NullInt64
	var eq sql.NullString
	var b []byte
	var id int64
	var alijo, bloq, nuevo bool
	var def string
	var rar int
	if err := r.Scan(&id, &ch, &eq, &alijo, &bloq, &nuevo, &def, &rar, &b); err != nil {
		return nil, err
	}
	if err := json.Unmarshal(b, it); err != nil {
		return nil, fmt.Errorf("objeto %d: %w", id, err)
	}
	it.ID, it.Char, it.Eq, it.Stash, it.Lock, it.New, it.Def, it.Rar = id, ch.Int64, eq.String, alijo, bloq, nuevo, def, rar
	return it, nil
}

func (t *Tx) guarda(it *rpg.Item) *rpg.Item {
	if t.its == nil {
		t.its = map[int64]*rpg.Item{}
	}
	if x := t.its[it.ID]; x != nil {
		return x
	}
	t.its[it.ID] = it
	return it
}

// objeto carga un objeto propio.
func (t *Tx) objeto(id int64) (*rpg.Item, error) {
	if it, ok := t.its[id]; ok {
		if it == nil {
			return nil, no("Ese objeto ya no existe")
		}
		return it, nil
	}
	it, err := leeItem(t.fila(`SELECT `+colsItem+` FROM fe_item WHERE id = $1 AND uid = $2`, id, t.UID))
	if err != nil {
		return nil, falta(err, "Ese objeto ya no existe")
	}
	return t.guarda(it), nil
}

func lista(ids []int64) string {
	s := make([]string, len(ids))
	for i, x := range ids {
		s[i] = fmt.Sprint(x)
	}
	return "{" + strings.Join(s, ",") + "}"
}

// objetosDe carga varios objetos propios a la vez, sin repeticiones.
func (t *Tx) objetosDe(ids []int64, tope int) ([]*rpg.Item, error) {
	if len(ids) == 0 || len(ids) > tope {
		return nil, no("Selección no válida")
	}
	visto := map[int64]bool{}
	for _, id := range ids {
		if visto[id] {
			return nil, no("Selección no válida")
		}
		visto[id] = true
	}
	err := t.filas(`SELECT `+colsItem+` FROM fe_item WHERE uid = $1 AND id = ANY($2::bigint[])`, func(r *sql.Rows) error {
		it, err := leeItem(r)
		if err == nil && (t.its == nil || !existe(t.its, it.ID)) {
			t.guarda(it)
		}
		return err
	}, t.UID, lista(ids))
	if err != nil {
		return nil, err
	}
	var out []*rpg.Item
	for _, id := range ids {
		it := t.its[id]
		if it == nil {
			return nil, no("Ese objeto ya no existe")
		}
		out = append(out, it)
	}
	return out, nil
}

func existe(m map[int64]*rpg.Item, id int64) bool { _, ok := m[id]; return ok }

// todos carga el inventario completo.
func (t *Tx) todos() (map[int64]*rpg.Item, error) {
	err := t.filas(`SELECT `+colsItem+` FROM fe_item WHERE uid = $1`, func(r *sql.Rows) error {
		it, err := leeItem(r)
		if err == nil && !existe(t.its, it.ID) {
			t.guarda(it)
		}
		return err
	}, t.UID)
	return t.its, err
}

// equipo carga lo que lleva puesto un héroe.
func (t *Tx) equipo(ch int64) ([]*rpg.Item, error) {
	err := t.filas(`SELECT `+colsItem+` FROM fe_item WHERE uid = $1 AND char_id = $2`, func(r *sql.Rows) error {
		it, err := leeItem(r)
		if err == nil && !existe(t.its, it.ID) {
			t.guarda(it)
		}
		return err
	}, t.UID, ch)
	if err != nil {
		return nil, err
	}
	var out []*rpg.Item
	for _, it := range t.its {
		if it != nil && it.Char == ch && it.Eq != "" {
			out = append(out, it)
		}
	}
	sort.Slice(out, func(a, b int) bool { return out[a].ID < out[b].ID })
	return out, nil
}

func (t *Tx) toca(it *rpg.Item) { t.tocaIt[it.ID] = true }

// Cabida es la capacidad de la bolsa.
func (t *Tx) Cabida() int { return t.J.C.Prog.Bag + t.D.Bol }

func (t *Tx) enBolsa() (int, error) {
	if t.bolsa >= 0 {
		return t.bolsa, nil
	}
	n := 0
	if err := t.fila(`SELECT count(*) FROM fe_item WHERE uid = $1 AND char_id IS NULL AND NOT alijo`, t.UID).Scan(&n); err != nil {
		return 0, err
	}
	t.bolsa, t.bolsaIni = n, n
	return n, nil
}

// DaItem entrega un objeto nuevo; si la bolsa está llena viajará al correo.
func (t *Tx) DaItem(it *rpg.Item, que string) error {
	if it == nil {
		return fmt.Errorf("objeto vacío (%s)", que)
	}
	if t.J.C.Defs[it.Def] == nil || it.Rar < 0 || it.Rar > 6 {
		return fmt.Errorf("objeto %q de rareza %d", it.Def, it.Rar)
	}
	n, err := t.enBolsa()
	if err != nil {
		return err
	}
	if err = t.estrena(it); err != nil {
		return err
	}
	if n >= t.Cabida() {
		t.sobra = append(t.sobra, it)
		t.gan().Cor++
		return nil
	}
	return t.inserta(it, que)
}

// estrena registra el hallazgo: estadísticas, colecciones y número de serie de las ancestrales.
func (t *Tx) estrena(it *rpg.Item) error {
	d := it.DefOf(t.J.C)
	t.suma(fmt.Sprintf("rar:%d", it.Rar), 1)
	if d.Uniq || d.Set != "" {
		t.coleccion("unicos", d.ID)
	}
	if it.Rar < 6 || it.Serial > 0 {
		return nil
	}
	if err := t.fila(`INSERT INTO fe_serial (k, n) VALUES ('ancestral', 1) ON CONFLICT (k) DO UPDATE SET n = fe_serial.n + 1 RETURNING n`).Scan(&it.Serial); err != nil {
		return err
	}
	if it.By == "" {
		it.By = t.Nick
	}
	if tiene(t.D.Cos, "aura_ancestral") {
		// ya la tenía
	} else if t.J.C.Cosmetics["aura_ancestral"] != nil {
		t.D.Cos = append(t.D.Cos, "aura_ancestral")
	}
	t.aviso("ancestral", it.Def, it.Serial, d.Name)
	nick, n, nom := t.Nick, it.Serial, d.Name
	t.Tras(func() {
		t.J.Ext.Anuncia("ancestral", map[string]any{"k": AvAncestral, "nick": nick, "def": it.Def, "nom": nom, "n": n})
	})
	return nil
}

func (t *Tx) inserta(it *rpg.Item, que string) error {
	it.New = true
	if _, err := t.enBolsa(); err != nil { // la cuenta se lee antes de insertar
		return err
	}
	var ch, eq any
	if it.Eq != "" {
		ch, eq = it.Char, it.Eq
	}
	if err := t.fila(`INSERT INTO fe_item (uid, char_id, eq, alijo, bloq, nuevo, def, rar, data) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9::jsonb) RETURNING id`,
		t.UID, ch, eq, it.Stash, it.Lock, it.New, it.Def, it.Rar, datosItem(it)).Scan(&it.ID); err != nil {
		return err
	}
	if t.its == nil {
		t.its = map[int64]*rpg.Item{}
	}
	t.its[it.ID] = it
	t.tocaIt[it.ID], t.nuevoIt[it.ID] = true, true
	if it.Eq == "" && !it.Stash {
		t.bolsa++
	}
	g := t.gan()
	g.It = append(g.It, it.ID)
	return t.anota(it, "+"+que)
}

func (t *Tx) anota(it *rpg.Item, que string) error {
	if it.Rar < 3 {
		return nil
	}
	_, err := t.exec(`INSERT INTO fe_item_log (uid, item, que, data) VALUES ($1, $2, $3, $4::jsonb)`, t.UID, it.ID, que, js(it))
	return err
}

func (t *Tx) borra(it *rpg.Item, que string) error {
	n, err := t.exec(`DELETE FROM fe_item WHERE id = $1 AND uid = $2`, it.ID, t.UID)
	if err != nil {
		return err
	}
	if n != 1 {
		return no("Ese objeto ya no existe")
	}
	if err = t.anota(it, "-"+que); err != nil {
		return err
	}
	if it.Eq == "" && !it.Stash && t.bolsa > 0 {
		t.bolsa--
	}
	t.its[it.ID] = nil
	delete(t.tocaIt, it.ID)
	t.S.Del = append(t.S.Del, it.ID)
	return nil
}

func (t *Tx) guardaSobra() error {
	if len(t.sobra) == 0 {
		return nil
	}
	l := t.sobra
	t.sobra = nil
	return t.correoBotin(l)
}

// ---- Operaciones de inventario ----

type pIDs struct {
	Its []int64 `json:"its"`
	V   bool    `json:"v"`
}

func (t *Tx) libre(it *rpg.Item) error {
	if it.Eq != "" {
		return no("Quítate el objeto antes")
	}
	if it.Lock {
		return no("El objeto está protegido con candado")
	}
	return nil
}

func opVender(t *Tx, p *pIDs) error {
	l, err := t.objetosDe(p.Its, 200)
	if err != nil {
		return err
	}
	oro := int64(0)
	for _, it := range l {
		if err = t.libre(it); err != nil {
			return err
		}
		if it.Rar >= 6 {
			return no("Ningún mercader puede pagar un arma ancestral")
		}
		oro += it.SellGold(t.J.C)
		if err = t.borra(it, "venta"); err != nil {
			return err
		}
	}
	return t.Da("oro", oro)
}

func opDesguazar(t *Tx, p *pIDs) error {
	l, err := t.objetosDe(p.Its, 200)
	if err != nil {
		return err
	}
	for _, it := range l {
		if err = t.libre(it); err != nil {
			return err
		}
		if it.Rar >= 6 {
			return no("Un arma ancestral no puede desguazarse")
		}
		if err = t.da(t.J.G.Salvage(t.Rng, it), "desguace"); err != nil {
			return err
		}
		if err = t.borra(it, "desguace"); err != nil {
			return err
		}
	}
	return t.hecho(nil, Hecho{T: "forge", ID: "desguazar", N: int64(len(l))})
}

func opBloquear(t *Tx, p *pIDs) error {
	l, err := t.objetosDe(p.Its, 200)
	if err != nil {
		return err
	}
	for _, it := range l {
		it.Lock = p.V
		t.toca(it)
	}
	return nil
}

func opVisto(t *Tx, p *pIDs) error {
	l, err := t.objetosDe(p.Its, 400)
	if err != nil {
		return err
	}
	for _, it := range l {
		if it.New {
			it.New = false
			t.toca(it)
		}
	}
	return nil
}

func opAlijo(t *Tx, p *pIDs) error {
	l, err := t.objetosDe(p.Its, 200)
	if err != nil {
		return err
	}
	n := 0
	if p.V {
		if err = t.fila(`SELECT count(*) FROM fe_item WHERE uid = $1 AND alijo`, t.UID).Scan(&n); err != nil {
			return err
		}
	} else if n, err = t.enBolsa(); err != nil {
		return err
	}
	tope := t.J.C.Prog.Stash
	if !p.V {
		tope = t.Cabida()
	}
	for _, it := range l {
		if it.Eq != "" {
			return no("Quítate el objeto antes")
		}
		if it.Stash == p.V {
			continue
		}
		if n++; n > tope {
			if p.V {
				return no("El alijo está lleno")
			}
			return no("La bolsa está llena")
		}
		it.Stash = p.V
		t.toca(it)
	}
	return nil
}

type pEquipar struct {
	H   int64            `json:"h"`
	It  int64            `json:"it"`
	Eq  string           `json:"eq"`
	Eqs map[string]int64 `json:"eqs"` // varios a la vez: ranura → objeto (0 = vaciar)
}

func ranuraOK(eq string) bool { return tiene(rpg.EquipSlots, eq) }

func (t *Tx) quita(it *rpg.Item) error {
	n, err := t.enBolsa()
	if err != nil {
		return err
	}
	// hay que soltarla ya en la base para no chocar con la unicidad de la ranura
	if _, err = t.exec(`UPDATE fe_item SET char_id = NULL, eq = NULL WHERE id = $1 AND uid = $2`, it.ID, t.UID); err != nil {
		return err
	}
	t.bolsa = n + 1
	it.Eq, it.Char = "", 0
	t.toca(it)
	return nil
}

func opEquipar(t *Tx, p *pEquipar) error {
	ch, err := t.heroe(p.H)
	if err != nil {
		return err
	}
	if len(p.Eqs) == 0 {
		p.Eqs = map[string]int64{p.Eq: p.It}
	}
	if len(p.Eqs) > len(rpg.EquipSlots) {
		return no("Selección no válida")
	}
	puesto, err := t.equipo(ch.ID)
	if err != nil {
		return err
	}
	c := t.J.C.Classes[ch.Class]
	var ranuras []string
	for eq := range p.Eqs {
		ranuras = append(ranuras, eq)
	}
	sort.Strings(ranuras)
	usados := map[int64]bool{}
	for _, eq := range ranuras {
		id := p.Eqs[eq]
		if !ranuraOK(eq) {
			return no("Ranura no válida")
		}
		var it *rpg.Item
		if id != 0 {
			if usados[id] {
				return no("Selección no válida")
			}
			usados[id] = true
			if it, err = t.objeto(id); err != nil {
				return err
			}
			d := it.DefOf(t.J.C)
			switch {
			case it.Char != 0 && it.Char != ch.ID:
				return no("Lo lleva puesto otro de tus héroes")
			case !rpg.Fits(d.Slot, eq):
				return no("Ese objeto no va ahí")
			case !rpg.CanEquip(t.J.C, c, d):
				return no("Tu clase no puede llevar ese objeto")
			case ch.Lvl < it.Req():
				return no("Necesitas nivel %d", it.Req())
			}
			if it.Eq == eq {
				continue
			}
		}
		for _, x := range puesto {
			if x.Eq == eq {
				if err = t.quita(x); err != nil {
					return err
				}
			}
		}
		if it == nil {
			continue
		}
		enBolsa := it.Eq == "" && !it.Stash
		if it.Eq != "" { // de un anillo al otro
			if err = t.quita(it); err != nil {
				return err
			}
			enBolsa = true
		}
		if _, err = t.enBolsa(); err != nil {
			return err
		}
		if enBolsa {
			t.bolsa--
		}
		it.Eq, it.Char, it.Stash, it.New = eq, ch.ID, false, false
		if _, err = t.exec(`UPDATE fe_item SET char_id = $3, eq = $4, alijo = false WHERE id = $1 AND uid = $2`, it.ID, t.UID, ch.ID, eq); err != nil {
			return err
		}
		t.toca(it)
		puesto = append(puesto, it)
	}
	if t.bolsa > t.Cabida() && t.bolsa > t.bolsaIni {
		return no("La bolsa está llena")
	}
	t.hoja[ch.ID] = true
	t.tocaCh[ch.ID] = true
	return t.revisaEquipo(ch)
}

// revisaEquipo actualiza las metas que dependen del equipo puesto.
func (t *Tx) revisaEquipo(ch *rpg.Char) error {
	l, err := t.equipo(ch.ID)
	if err != nil {
		return err
	}
	var n [7]int64
	sets := map[string]int64{}
	for _, it := range l {
		n[it.Rar]++
		if d := it.DefOf(t.J.C); d.Set != "" {
			sets[d.Set]++
			t.maximo("max:conjunto", sets[d.Set])
		}
	}
	for r, id := range map[int]string{3: "epica", 4: "legendaria", 5: "mitica"} {
		x := int64(0)
		for k := r; k < 7; k++ {
			x += n[k]
		}
		if err = t.hecho(ch, Hecho{T: "equip", ID: id, N: x}); err != nil {
			return err
		}
	}
	return nil
}

// opMejorEquipo se pone en cada ranura la pieza utilizable con más poder.
func opMejorEquipo(t *Tx, p *struct {
	H int64 `json:"h"`
}) error {
	ch, err := t.heroe(p.H)
	if err != nil {
		return err
	}
	l, err := t.todos()
	if err != nil {
		return err
	}
	c := t.J.C.Classes[ch.Class]
	var ok []*rpg.Item
	for _, it := range l {
		if it != nil && !it.Stash && (it.Char == 0 || it.Char == ch.ID) && ch.Lvl >= it.Req() && rpg.CanEquip(t.J.C, c, it.DefOf(t.J.C)) {
			ok = append(ok, it)
		}
	}
	sort.Slice(ok, func(a, b int) bool {
		x, y := ok[a].Power(t.J.C), ok[b].Power(t.J.C)
		if x != y {
			return x > y
		}
		if (ok[a].Eq != "") != (ok[b].Eq != "") {
			return ok[a].Eq != ""
		}
		return ok[a].ID < ok[b].ID
	})
	eqs := map[string]int64{}
	usado := map[int64]bool{}
	for _, eq := range rpg.EquipSlots {
		for _, it := range ok {
			if !usado[it.ID] && rpg.Fits(it.DefOf(t.J.C).Slot, eq) {
				usado[it.ID] = true
				if it.Eq != eq {
					eqs[eq] = it.ID
				}
				break
			}
		}
	}
	// si solo se trata de intercambiar los anillos de sitio no hay nada que mejorar
	if len(eqs) == 2 && eqs["anillo1"] != 0 && eqs["anillo2"] != 0 {
		a, b := t.its[eqs["anillo1"]], t.its[eqs["anillo2"]]
		if a.Eq == "anillo2" && b.Eq == "anillo1" {
			eqs = nil
		}
	}
	if len(eqs) == 0 {
		return no("Ya llevas lo mejor que tienes")
	}
	return opEquipar(t, &pEquipar{H: p.H, Eqs: eqs})
}
