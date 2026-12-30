package juego

import (
	"fmt"
	"math"
	"strings"

	"forja/internal/content"
	"forja/internal/rpg"
)

// Tareas son los encargos de un día o de una semana.
type Tareas struct {
	N int64     `json:"n"` // día o semana
	L []TareaSt `json:"l"`
	C int       `json:"c"` // cambios gastados
	F bool      `json:"f"` // premio por completarlas todas ya entregado
}

// TareaSt es el progreso de un encargo: H = 0 en curso, 1 completada, 2 cobrada.
type TareaSt struct {
	ID string `json:"id"`
	P  int64  `json:"p"`
	H  int    `json:"h"`
}

// TemporadaSt es el avance en la temporada.
type TemporadaSt struct {
	N  int64 `json:"n"`
	XP int64 `json:"xp"`
	C  []int `json:"c"` // niveles cobrados
}

func (t *Tx) hecha(ch *rpg.Char, id string) bool { return tiene(ch.Hec, id) }

// disponible indica si un héroe puede aceptar una misión.
func (t *Tx) disponible(ch *rpg.Char, q *content.Quest) error {
	if t.hecha(ch, q.ID) {
		return no("Ya has completado esa misión")
	}
	if _, ok := ch.Mis[q.ID]; ok {
		return no("Esa misión ya está en tu diario")
	}
	if q.Req != "" && !t.hecha(ch, q.Req) {
		return no("Antes debes completar «%s»", t.J.C.QuestBy[q.Req].Name)
	}
	if ch.Lvl < q.Lvl-2 {
		return no("Necesitas nivel %d", q.Lvl-2)
	}
	return nil
}

func (t *Tx) acepta(ch *rpg.Char, q *content.Quest) error {
	p := make([]int, len(q.Obj))
	for i, o := range q.Obj { // lo que ya se cumple cuenta desde el principio
		switch o.T {
		case "visit":
			if t.D.Mem["v:"+o.ID] > 0 {
				p[i] = o.N
			}
		case "plus":
			p[i] = min(o.N, int(t.D.St["max:mejora"]))
		}
	}
	ch.Mis[q.ID] = p
	t.tocaHeroe(ch)
	t.aviso("mision", q.ID, 0, q.Name)
	for _, o := range q.Obj {
		if o.T == "equip" {
			return t.revisaEquipo(ch)
		}
	}
	return nil
}

// ordenaMisiones mantiene activa la siguiente misión de la historia de cada héroe.
func (t *Tx) ordenaMisiones() error {
	for _, ch := range t.chs {
		activa := false
		for id := range ch.Mis {
			q := t.J.C.QuestBy[id]
			if q == nil {
				delete(ch.Mis, id)
				t.tocaHeroe(ch)
				continue
			}
			activa = activa || q.Type == "principal"
		}
		if activa {
			continue
		}
		for _, q := range t.J.C.QuestL {
			if q.Type != "principal" || t.disponible(ch, q) != nil {
				continue
			}
			if err := t.acepta(ch, q); err != nil {
				return err
			}
			break
		}
	}
	return nil
}

func completa(q *content.Quest, p []int) bool {
	for i, o := range q.Obj {
		if i >= len(p) || p[i] < o.N {
			return false
		}
	}
	return true
}

func (t *Tx) avanzaMisiones(ch *rpg.Char, h *Hecho) {
	for id, p := range ch.Mis {
		q := t.J.C.QuestBy[id]
		if q == nil || completa(q, p) {
			continue
		}
		cambio := false
		for i := range q.Obj {
			if i >= len(p) {
				break
			}
			if n := int(aplica(&q.Obj[i], h, int64(p[i]))); n != p[i] {
				p[i] = n
				cambio = true
			}
		}
		if cambio {
			t.tocaHeroe(ch)
			if completa(q, p) {
				t.aviso("mision_lista", q.ID, 0, q.Name)
			}
		}
	}
}

type pMision struct {
	H  int64  `json:"h"`
	ID string `json:"id"`
}

func (t *Tx) mision(p *pMision) (*rpg.Char, *content.Quest, error) {
	ch, err := t.heroe(p.H)
	if err != nil {
		return nil, nil, err
	}
	q := t.J.C.QuestBy[p.ID]
	if q == nil {
		return nil, nil, no("Esa misión no existe")
	}
	return ch, q, nil
}

func opMisionAcepta(t *Tx, p *pMision) error {
	ch, q, err := t.mision(p)
	if err != nil {
		return err
	}
	if err = t.disponible(ch, q); err != nil {
		return err
	}
	if len(ch.Mis) >= 25 {
		return no("Tu diario está lleno")
	}
	return t.acepta(ch, q)
}

func opMisionDeja(t *Tx, p *pMision) error {
	ch, q, err := t.mision(p)
	if err != nil {
		return err
	}
	if _, ok := ch.Mis[q.ID]; !ok || q.Type == "principal" {
		return no("Esa misión no puede abandonarse")
	}
	delete(ch.Mis, q.ID)
	t.tocaHeroe(ch)
	return nil
}

func opMisionCobra(t *Tx, p *pMision) error {
	ch, q, err := t.mision(p)
	if err != nil {
		return err
	}
	pr, ok := ch.Mis[q.ID]
	if !ok || !completa(q, pr) {
		return no("Aún no has completado esa misión")
	}
	delete(ch.Mis, q.ID)
	ch.Hec = append(ch.Hec, q.ID)
	t.tocaHeroe(ch)
	lvl := max(q.Lvl, 1)
	if err = t.Da("oro", rpg.QuestGold(q.Type, lvl)); err != nil {
		return err
	}
	if err = t.Premio(ch, &q.Rew, "mision"); err != nil {
		return err
	}
	if q.Type == "principal" {
		if q.I == 8 {
			t.maximo("capitulos", int64(t.J.C.RegionBy[q.Reg].Idx)+1)
			if ch.Prest > 0 {
				if err = t.Da("fragmentos", int64(8+2*ch.Prest)); err != nil {
					return err
				}
			}
		}
	} else {
		t.suma("secundarias", 1)
	}
	if err = t.ganaXP(ch, int64(float64(rpg.QuestXP(t.J.C, q.Type, lvl))*t.bonoXP(ch))); err != nil {
		return err
	}
	return t.ordenaMisiones()
}

// ---- Encargos diarios y semanales ----

// nivelTarea es el nivel mínimo con el que tiene sentido un encargo.
func nivelTarea(o *content.Objective) int {
	switch o.T {
	case "dungeon":
		return []int{6, 15, 30, 62, 87}[min(4, o.Diff)]
	case "boss":
		return 12
	case "wave", "coop":
		return 7
	case "event":
		return 3
	case "forge":
		return map[string]int{"mejorar": 3, "desguazar": 3, "encantar": 12, "fusionar": 14}[o.ID]
	case "pvp":
		return 10
	case "world":
		return 12
	case "abyss":
		return 20
	case "stat":
		if o.ID == "reanimar" {
			return 8
		}
	case "daily":
		return 5
	}
	return 1
}

func esCoop(id string) bool {
	switch id {
	case "di_coop", "di_coop2", "di_mundial", "di_gremio", "di_caidos":
		return true
	}
	return false
}

// sortea elige n encargos distintos posibles para la cuenta.
func (t *Tx) sortea(l []*content.Task, n, lvl int, ya map[string]bool, cond func(*content.Task) bool) []TareaSt {
	var ok []*content.Task
	for _, x := range l {
		if ya[x.ID] || lvl < nivelTarea(&x.Obj) || (x.Obj.T == "guild" && t.gremio == nil) || (cond != nil && !cond(x)) {
			continue
		}
		ok = append(ok, x)
	}
	t.Rng.Shuffle(len(ok), func(a, b int) { ok[a], ok[b] = ok[b], ok[a] })
	var out []TareaSt
	tipos := map[string]bool{}
	for _, x := range ok { // variedad: primero un encargo de cada tipo
		if len(out) < n && !tipos[x.Obj.T] {
			tipos[x.Obj.T] = true
			ya[x.ID] = true
			out = append(out, TareaSt{ID: x.ID})
		}
	}
	for _, x := range ok {
		if len(out) < n && !ya[x.ID] {
			ya[x.ID] = true
			out = append(out, TareaSt{ID: x.ID})
		}
	}
	return out
}

// renueva pone al día encargos, límites y temporada al empezar cada operación.
func (t *Tx) renueva() error {
	d, s := Dia(t.Now), Semana(t.Now)
	n, _, _ := t.J.Temporada(t.Now)
	if t.D.Tem.N != n {
		if err := t.cambiaTemporada(n); err != nil {
			return err
		}
	}
	nd, ns := t.D.Dia.N != d || len(t.D.Dia.L) == 0, t.D.Sem.N != s || len(t.D.Sem.L) == 0
	if !nd && !ns {
		return nil
	}
	l, err := t.heroes()
	if err != nil || len(l) == 0 {
		return err
	}
	lvl, err := t.nivelCuenta()
	if err != nil {
		return err
	}
	if _, err = t.miGremio(); err != nil {
		return err
	}
	if nd {
		ya := map[string]bool{}
		x := t.sortea(t.J.C.Daily, 1, lvl, ya, func(k *content.Task) bool { return esCoop(k.ID) })
		x = append(x, t.sortea(t.J.C.Daily, 5-len(x), lvl, ya, func(k *content.Task) bool { return !esCoop(k.ID) })...)
		t.D.Dia = Tareas{N: d, L: x}
		for k, v := range t.D.Mem { // recuerdos caducados
			if (strings.HasPrefix(k, "c:") || strings.HasPrefix(k, "a:")) && v < t.Now.Unix() {
				delete(t.D.Mem, k)
			}
		}
		for k, v := range t.D.Lim {
			if v.P >= 0 && v.P != d && v.P != s {
				delete(t.D.Lim, k)
			}
		}
	}
	if ns {
		t.D.Sem = Tareas{N: s, L: t.sortea(t.J.C.Weekly, 4, lvl, map[string]bool{}, nil)}
	}
	return nil
}

func (t *Tx) avanzaTareas(h *Hecho) error {
	for _, ts := range []*Tareas{&t.D.Dia, &t.D.Sem} {
		for i := range ts.L {
			x := &ts.L[i]
			k := t.J.C.TaskBy[x.ID]
			if k == nil || x.H != 0 {
				continue
			}
			p := aplica(&k.Obj, h, x.P)
			if p == x.P {
				continue
			}
			if x.P = p; p >= int64(k.Obj.N) {
				x.H = 1
				t.aviso("tarea", x.ID, 0, k.Name)
				if ts == &t.D.Dia {
					if err := t.hecho(nil, Hecho{T: "daily", N: 1}); err != nil {
						return err
					}
				}
			}
		}
	}
	return nil
}

func opTareaCobra(t *Tx, p *struct {
	ID string `json:"id"` // "*" = todas
}) error {
	ch, err := t.elegido()
	if err != nil {
		return err
	}
	if ch == nil {
		return no("Elige antes un héroe")
	}
	n := 0
	for _, ts := range []*Tareas{&t.D.Dia, &t.D.Sem} {
		diaria := ts == &t.D.Dia
		todas := len(ts.L) > 0
		for i := range ts.L {
			x := &ts.L[i]
			if x.H == 1 && (p.ID == "*" || p.ID == x.ID) {
				x.H = 2
				n++
				typ, cur, sxp := "diaria", map[string]int64{"gemas": 4}, t.J.C.Season.XPSrc["diaria"]
				if !diaria {
					typ, cur, sxp = "semanal", map[string]int64{"gemas": 20, "sellos": 40}, t.J.C.Season.XPSrc["semanal"]
				}
				if t.gremio != nil || func() bool { g, _ := t.miGremio(); return g != nil }() {
					cur["emblemas"] = map[bool]int64{true: 15, false: 80}[diaria]
				}
				cur["oro"] = rpg.QuestGold(typ, ch.Lvl)
				if err = t.Premio(ch, &content.Reward{Cur: cur, SXP: sxp}, typ); err != nil {
					return err
				}
				if err = t.ganaXP(ch, int64(float64(rpg.QuestXP(t.J.C, typ, ch.Lvl))*t.bonoXP(ch))); err != nil {
					return err
				}
			}
			todas = todas && x.H == 2
		}
		if todas && !ts.F {
			ts.F = true
			r := &content.Reward{Chest: "oro", Mat: map[string]int64{"tomo_habilidad": 1}}
			if !diaria {
				r = &content.Reward{Chest: "semanal", Mat: map[string]int64{"llave_eclipse": 2, "carbon_estelar": 1}}
			}
			if err = t.Premio(ch, r, "tareas"); err != nil {
				return err
			}
			t.aviso("tareas_todas", map[bool]string{true: "dia", false: "semana"}[diaria], 0, "")
		}
	}
	if n == 0 {
		return no("No hay ningún encargo que cobrar")
	}
	return nil
}

func opTareaCambia(t *Tx, p *struct {
	ID string `json:"id"`
}) error {
	if t.D.Dia.C >= 1 {
		return no("Solo puedes cambiar un encargo al día")
	}
	for i := range t.D.Dia.L {
		x := &t.D.Dia.L[i]
		if x.ID != p.ID {
			continue
		}
		if x.H != 0 {
			return no("Ese encargo ya está completado")
		}
		lvl, err := t.nivelCuenta()
		if err != nil {
			return err
		}
		if _, err = t.miGremio(); err != nil {
			return err
		}
		ya := map[string]bool{}
		for _, y := range t.D.Dia.L {
			ya[y.ID] = true
		}
		l := t.sortea(t.J.C.Daily, 1, lvl, ya, func(k *content.Task) bool { return !esCoop(k.ID) })
		if len(l) == 0 {
			return no("No hay otro encargo disponible")
		}
		t.D.Dia.L[i] = l[0]
		t.D.Dia.C++
		return nil
	}
	return no("Ese encargo no existe")
}

// ---- Temporada ----

func (t *Tx) cambiaTemporada(n int64) error {
	v := t.D.Tem
	t.D.Tem = TemporadaSt{N: n}
	s := &t.J.C.Season
	sum := &content.Reward{Cur: map[string]int64{}, Mat: map[string]int64{}}
	var cofres []string
	hay := false
	for i := range s.Tiers { // lo ganado y no recogido llega por correo
		if v.XP < s.XP*int64(i+1) || func() bool {
			for _, c := range v.C {
				if c == i {
					return true
				}
			}
			return false
		}() {
			continue
		}
		hay = true
		r := &s.Tiers[i]
		for k, x := range r.Cur {
			sum.Cur[k] += x
		}
		for k, x := range r.Mat {
			sum.Mat[k] += x
		}
		if r.Chest != "" {
			cofres = append(cofres, r.Chest)
		}
		if r.Cos != "" {
			sum.Cos = r.Cos
		}
		if r.Title != "" {
			sum.Title = r.Title
		}
	}
	if hay {
		if err := t.correo("El Archivero", "Recompensas de "+t.J.NombreTemporada(v.N), "La temporada ha terminado. Esto es lo que dejaste sin recoger.", &Envio{R: sum, C: cofres}, 60); err != nil {
			return err
		}
	}
	for m, p := range t.D.Pvp { // reinicio suave de la puntuación y premio por el rango alcanzado
		if p.W+p.L >= 5 {
			k := 0
			for i, r := range t.J.C.Pvp.Ranks {
				if p.Max >= r.R {
					k = i
				}
			}
			r := &content.Reward{Cur: map[string]int64{"honor": int64(200 + 250*k), "gemas": int64(20 + 20*k)}}
			var c []string
			for i := 0; i < 1+k/2; i++ {
				c = append(c, "rango")
			}
			if err := t.correo("Intendente de Honor", "Rango "+t.J.C.Pvp.Ranks[k].Name+" · "+m, "Tu mejor rango de la temporada merece recompensa.", &Envio{R: r, C: c}, 60); err != nil {
				return err
			}
		}
		p.R = t.J.C.Pvp.Start + int(math.Round(float64(p.R-t.J.C.Pvp.Start)*0.5))
		p.Max, p.W, p.L, p.Rac, p.T = p.R, 0, 0, 0, n
	}
	return nil
}

func opTemporada(t *Tx, p *struct {
	I int `json:"i"` // nivel que se cobra (-1 = todos)
}) error {
	ch, err := t.elegido()
	if err != nil {
		return err
	}
	s := &t.J.C.Season
	ya := map[int]bool{}
	for _, c := range t.D.Tem.C {
		ya[c] = true
	}
	n := 0
	for i := range s.Tiers {
		if (p.I != -1 && p.I != i) || ya[i] || t.D.Tem.XP < s.XP*int64(i+1) {
			continue
		}
		t.D.Tem.C = append(t.D.Tem.C, i)
		if err = t.Premio(ch, &s.Tiers[i], fmt.Sprintf("temporada %d", i+1)); err != nil {
			return err
		}
		n++
	}
	if n == 0 {
		return no("Todavía no has alcanzado esa recompensa")
	}
	return nil
}
