package juego

import (
	"database/sql"
	"encoding/json"
	"fmt"
	"math"
	"sort"

	"forja/internal/content"
	"forja/internal/rpg"
	"forja/internal/sim"
)

const colsHeroe = `id, nombre, clase, lvl, xp, prest, doc`

func leeHeroe(r interface{ Scan(...any) error }) (*rpg.Char, error) {
	ch := &rpg.Char{}
	var id, xp int64
	var nom, cl string
	var lvl, pr int
	var b []byte
	if err := r.Scan(&id, &nom, &cl, &lvl, &xp, &pr, &b); err != nil {
		return nil, err
	}
	if err := json.Unmarshal(b, ch); err != nil {
		return nil, fmt.Errorf("héroe %d: %w", id, err)
	}
	ch.ID, ch.Name, ch.Class, ch.Lvl, ch.XP, ch.Prest = id, nom, cl, lvl, xp, pr
	if ch.Skills == nil {
		ch.Skills = map[string]*rpg.SkillSt{}
	}
	if ch.Prog == nil {
		ch.Prog = map[string]int{}
	}
	if ch.Mis == nil {
		ch.Mis = map[string][]int{}
	}
	return ch, nil
}

func (t *Tx) guardaCh(ch *rpg.Char) *rpg.Char {
	if t.chs == nil {
		t.chs = map[int64]*rpg.Char{}
	}
	if x := t.chs[ch.ID]; x != nil {
		return x
	}
	ch.UID = t.UID
	t.chs[ch.ID] = ch
	return ch
}

// heroe carga un héroe propio.
func (t *Tx) heroe(id int64) (*rpg.Char, error) {
	if ch := t.chs[id]; ch != nil {
		return ch, nil
	}
	ch, err := leeHeroe(t.fila(`SELECT `+colsHeroe+` FROM fe_char WHERE id = $1 AND uid = $2 AND borrado IS NULL`, id, t.UID))
	if err != nil {
		return nil, falta(err, "Ese héroe no existe")
	}
	return t.guardaCh(ch), nil
}

// heroes carga todos los héroes de la cuenta.
func (t *Tx) heroes() ([]*rpg.Char, error) {
	var out []*rpg.Char
	err := t.filas(`SELECT `+colsHeroe+` FROM fe_char WHERE uid = $1 AND borrado IS NULL ORDER BY id`, func(r *sql.Rows) error {
		ch, err := leeHeroe(r)
		if err == nil {
			out = append(out, t.guardaCh(ch))
		}
		return err
	}, t.UID)
	return out, err
}

// nivelCuenta es el nivel más alto entre los héroes actuales.
func (t *Tx) nivelCuenta() (int, error) {
	l, err := t.heroes()
	n := 1
	for _, ch := range l {
		n = max(n, ch.Lvl)
	}
	return n, err
}

func (t *Tx) tocaHeroe(ch *rpg.Char) { t.tocaCh[ch.ID] = true }

// extras reúne las mejoras de cuenta que se suman a la hoja.
func (t *Tx) extras() (*rpg.Extras, error) {
	g, err := t.miGremio()
	if err != nil {
		return nil, err
	}
	ex := &rpg.Extras{Stars: t.D.Est, UID: t.UID, Nick: t.Nick}
	ex.Events, _ = t.J.Eventos(t.Now)
	if g != nil {
		ex.GuildLvl, ex.Guild, ex.Tag = g.Lvl, g.ID, g.Sigla
	}
	return ex, nil
}

func (t *Tx) hojaDe(ch *rpg.Char) (*sim.Sheet, error) {
	its, err := t.equipo(ch.ID)
	if err != nil {
		return nil, err
	}
	ex, err := t.extras()
	if err != nil {
		return nil, err
	}
	s := rpg.Build(t.J.C, ch, its, ex)
	s.UID = t.UID
	s.CID = fmt.Sprint(ch.ID)
	s.Mem = t.D.Mem
	for _, it := range its {
		if it.Rar >= 6 && it.Eq == "arma" {
			s.Anc = true
		}
	}
	return s, nil
}

// resumen traduce la hoja a las cifras que enseña la ficha del héroe.
func resumen(b *content.Stats) map[string]float64 {
	out := map[string]float64{}
	for i := content.Stat(0); i < content.NStats; i++ {
		if b[i] != 0 {
			out[i.Name()] = math.Round(b[i]*10) / 10
		}
	}
	out["_atk"] = math.Round(math.Max(1, b[content.Atk]*(1+b[content.AtkP]/100)))
	out["_def"] = math.Round(math.Max(0, b[content.Def]*(1+b[content.DefP]/100)))
	out["_hp"] = math.Round(math.Max(1, b[content.HP]*(1+b[content.HPP]/100)))
	return out
}

func (t *Tx) vistaHeroe(ch *rpg.Char, conHoja bool) (*HeroeVista, error) {
	v := &HeroeVista{Char: ch, XPS: t.J.C.Prog.XPFor(ch.Lvl)}
	n := rpg.TalentPoints(t.J.C, ch.Lvl)
	for _, b := range ch.Talents {
		for _, r := range b {
			n -= r
		}
	}
	v.Pts = n
	if conHoja {
		s, err := t.hojaDe(ch)
		if err != nil {
			return nil, err
		}
		v.Pod, v.Est = s.Power, resumen(&s.Base)
		if t.maximo("max:poder", int64(s.Power)) {
			nick, uid, pod, m := t.Nick, t.UID, int64(s.Power), map[string]any{"h": ch.Name, "c": ch.Class, "l": ch.Lvl, "p": ch.Prest}
			t.Tras(func() { t.J.Ext.Puntua("poder", uid, nick, pod, int64(ch.Lvl), m) })
		}
	}
	return v, nil
}

// fueraDePartida impide los cambios que no tienen sentido en plena aventura.
func (t *Tx) fueraDePartida() error {
	n := 0
	if err := t.fila(`SELECT count(*) FROM fe_active WHERE uid = $1`, t.UID).Scan(&n); err != nil {
		return err
	}
	if n > 0 {
		return no("Termina antes la aventura en curso")
	}
	return nil
}

// ---- Creación y borrado ----

func opHeroeCrear(t *Tx, p *struct {
	N string   `json:"n"`
	C string   `json:"c"`
	L rpg.Look `json:"l"`
}) error {
	nom, err := nombreHeroe(p.N)
	if err != nil {
		return err
	}
	c := t.J.C.Classes[p.C]
	if c == nil {
		return no("Clase no válida")
	}
	if !tiene(t.D.Des, c.ID) {
		return no("Aún no has desbloqueado esa clase")
	}
	l, err := t.heroes()
	if err != nil {
		return err
	}
	if len(l) >= t.J.C.Prog.CharSlots+t.D.Ran {
		return no("No te quedan ranuras de héroe")
	}
	for _, v := range []int{p.L.Sex, p.L.Skin, p.L.Hair, p.L.HCol, p.L.Face} {
		if v < 0 || v > 15 {
			return no("Aspecto no válido")
		}
	}
	ch := rpg.NewChar(t.J.C, c.ID, nom, p.L)
	ch.UID = t.UID
	if err = t.fila(`INSERT INTO fe_char (uid, nombre, clase, doc) VALUES ($1, $2, $3, $4::jsonb) RETURNING id`, t.UID, nom, c.ID, js(ch)).Scan(&ch.ID); err != nil {
		return err
	}
	t.guardaCh(ch)
	for _, it := range rpg.Starter(t.J.G, t.Rng, c) {
		it.Char = ch.ID
		if err = t.inserta(it, "inicio"); err != nil {
			return err
		}
	}
	t.D.Sel = ch.ID
	t.S.Gan = nil // el equipo inicial no es una recompensa
	t.tocaHeroe(ch)
	t.hoja[ch.ID] = true
	t.maximo("max:nivel", 1)
	return t.ordenaMisiones()
}

func opHeroeBorrar(t *Tx, p *struct {
	H int64  `json:"h"`
	N string `json:"n"`
}) error {
	ch, err := t.heroe(p.H)
	if err != nil {
		return err
	}
	if p.N != ch.Name {
		return no("Escribe el nombre del héroe para confirmar")
	}
	if err = t.fueraDePartida(); err != nil {
		return err
	}
	l, err := t.equipo(ch.ID)
	if err != nil {
		return err
	}
	for _, it := range l { // su equipo no se pierde
		if err = t.quita(it); err != nil {
			return err
		}
	}
	if _, err = t.exec(`UPDATE fe_char SET borrado = now() WHERE id = $1 AND uid = $2`, ch.ID, t.UID); err != nil {
		return err
	}
	delete(t.chs, ch.ID)
	delete(t.tocaCh, ch.ID)
	if t.D.Sel == ch.ID {
		t.D.Sel = 0
		for id := range t.chs {
			t.D.Sel = max(t.D.Sel, id)
		}
	}
	t.S.Res = map[string]any{"borrado": ch.ID}
	return nil
}

func opAspecto(t *Tx, p *struct {
	H int64     `json:"h"`
	A *string   `json:"a"` // aura
	T *string   `json:"t"` // título
	L *rpg.Look `json:"l"`
}) error {
	ch, err := t.heroe(p.H)
	if err != nil {
		return err
	}
	if p.A != nil {
		if *p.A != "" && !tiene(t.D.Cos, *p.A) {
			return no("No tienes esa aura")
		}
		ch.Aura = *p.A
	}
	if p.T != nil {
		if *p.T != "" && !tiene(t.D.Tit, *p.T) {
			return no("No tienes ese título")
		}
		ch.Title = *p.T
	}
	if p.L != nil {
		for _, v := range []int{p.L.Sex, p.L.Skin, p.L.Hair, p.L.HCol, p.L.Face} {
			if v < 0 || v > 15 {
				return no("Aspecto no válido")
			}
		}
		if *p.L != ch.Look {
			if err = t.Paga(rpg.Cost{Cur: map[string]int64{"oro": 1000}}, 1); err != nil {
				return err
			}
			ch.Look = *p.L
		}
	}
	t.tocaHeroe(ch)
	t.hoja[ch.ID] = true
	return nil
}

// ---- Talentos y habilidades ----

func opTalentos(t *Tx, p *struct {
	H int64    `json:"h"`
	T [3][]int `json:"t"`
}) error {
	ch, err := t.heroe(p.H)
	if err != nil {
		return err
	}
	c := t.J.C.Classes[ch.Class]
	for b := range p.T {
		if len(p.T[b]) != len(c.Tree[b].Nodes) {
			return no("Reparto de talentos no válido")
		}
	}
	if err = rpg.CheckTalents(t.J.C, c, ch.Lvl, p.T); err != nil {
		return no("%s", err)
	}
	quita := false
	for b := range p.T {
		for i := range p.T[b] {
			quita = quita || (i < len(ch.Talents[b]) && p.T[b][i] < ch.Talents[b][i])
		}
	}
	if quita { // redistribuir cuesta un reinicio; hasta el nivel 20 es gratis
		switch {
		case ch.Lvl <= 20:
		case ch.Libre > 0:
			ch.Libre--
		case t.D.Rei > 0:
			t.D.Rei--
		default:
			if err = t.Paga(rpg.RespecCost(ch.Lvl), 1); err != nil {
				return err
			}
		}
	}
	ch.Talents = p.T
	t.tocaHeroe(ch)
	t.hoja[ch.ID] = true
	return nil
}

func opHabilidad(t *Tx, p *struct {
	H int64  `json:"h"`
	S string `json:"s"`
	M *int   `json:"m"` // modificación elegida; nil = subir de rango
}) error {
	ch, err := t.heroe(p.H)
	if err != nil {
		return err
	}
	sk := t.J.C.Skills[p.S]
	if sk == nil || sk.Class != ch.Class {
		return no("Habilidad no válida")
	}
	if ch.Lvl < sk.Lvl {
		return no("Se desbloquea al nivel %d", sk.Lvl)
	}
	st := ch.Skills[sk.ID]
	if st == nil {
		st = &rpg.SkillSt{R: 1}
		ch.Skills[sk.ID] = st
	}
	if p.M != nil {
		if *p.M < 0 || *p.M > len(sk.Augs) {
			return no("Modificación no válida")
		}
		if *p.M > 0 && st.R < t.J.C.Prog.AugRank {
			return no("Las modificaciones se abren al rango %d", t.J.C.Prog.AugRank)
		}
		st.A = *p.M
	} else {
		if st.R >= t.J.C.Prog.SkillRanks {
			return no("La habilidad ya está al máximo")
		}
		c, err := rpg.SkillCost(t.J.C, st.R)
		if err != nil {
			return no("%s", err)
		}
		if err = t.Paga(c, 1); err != nil {
			return err
		}
		st.R++
		t.maximo("max:rango", int64(st.R))
	}
	t.tocaHeroe(ch)
	t.hoja[ch.ID] = true
	return nil
}

func opCarga(t *Tx, p *struct {
	H int64     `json:"h"`
	L [5]string `json:"l"`
}) error {
	ch, err := t.heroe(p.H)
	if err != nil {
		return err
	}
	visto := map[string]bool{}
	for i, id := range p.L {
		if id == "" {
			continue
		}
		sk := t.J.C.Skills[id]
		if sk == nil || sk.Class != ch.Class || sk.Lvl > ch.Lvl || sk.Ult != (i == 4) || visto[id] {
			return no("Habilidad no válida en esa ranura")
		}
		visto[id] = true
	}
	ch.Load = p.L
	t.tocaHeroe(ch)
	t.hoja[ch.ID] = true
	return nil
}

// ---- Prestigio y constelación ----

func opPrestigio(t *Tx, p *struct {
	H int64 `json:"h"`
}) error {
	ch, err := t.heroe(p.H)
	if err != nil {
		return err
	}
	if err = t.fueraDePartida(); err != nil {
		return err
	}
	pr := &t.J.C.Prestige
	if ch.Lvl < pr.Lvl {
		return no("El prestigio exige nivel %d", pr.Lvl)
	}
	if ch.Prest >= pr.Max {
		return no("Has alcanzado el prestigio máximo")
	}
	if !t.hecha(ch, "p_"+t.J.C.Regions[len(t.J.C.Regions)-1].ID+"_8") {
		return no("Antes debes completar la historia de Ardehm")
	}
	l, err := t.equipo(ch.ID)
	if err != nil {
		return err
	}
	ch.Prest++
	ch.Lvl, ch.XP = 1, 0
	ch.Reg = t.J.C.Regions[0].ID
	c := t.J.C.Classes[ch.Class]
	for b := range ch.Talents {
		ch.Talents[b] = make([]int, len(c.Tree[b].Nodes))
	}
	for _, s := range ch.Skills {
		s.R = min(s.R, 5)
		if s.R < t.J.C.Prog.AugRank {
			s.A = 0
		}
	}
	ch.Load = [5]string{}
	ch.DefaultLoad(t.J.C)
	// la historia vuelve a empezar; las secundarias ya hechas se conservan
	var hec []string
	for _, id := range ch.Hec {
		if q := t.J.C.QuestBy[id]; q != nil && q.Type != "principal" {
			hec = append(hec, id)
		}
	}
	ch.Hec = hec
	for id := range ch.Mis {
		if q := t.J.C.QuestBy[id]; q == nil || q.Type == "principal" {
			delete(ch.Mis, id)
		}
	}
	for k := range ch.Prog {
		delete(ch.Prog, k)
	}
	for _, it := range l { // el equipo de nivel alto espera en la bolsa
		if err = t.quita(it); err != nil {
			return err
		}
	}
	for _, it := range rpg.Starter(t.J.G, t.Rng, c) {
		it.Char = ch.ID
		if err = t.inserta(it, "prestigio"); err != nil {
			return err
		}
	}
	t.tocaHeroe(ch)
	t.hoja[ch.ID] = true
	t.suma("prestigios", 1)
	t.maximo("max:prestigio", int64(ch.Prest))
	t.S.Gan = nil
	if r := pr.Rewards[fmt.Sprint(ch.Prest)]; r != nil {
		if err = t.Premio(ch, r, "prestigio"); err != nil {
			return err
		}
	}
	t.aviso("prestigio", ch.Class, int64(ch.Prest), ch.Name)
	t.desbloqueos()
	return t.ordenaMisiones()
}

// PuntosEstrella son los puntos de constelación conseguidos y gastados.
func (t *Tx) puntosEstrella() (gan, gas int) {
	gan = int(t.D.St["prestigios"]) * t.J.C.Prestige.Points
	for id, n := range t.D.Est {
		if s := t.J.C.StarBy[id]; s != nil {
			gas += s.Cost * n
		}
	}
	return
}

func opEstrella(t *Tx, p *struct {
	ID string `json:"id"`
	R  bool   `json:"r"` // reiniciar la constelación
}) error {
	if p.R {
		if len(t.D.Est) == 0 {
			return no("La constelación está vacía")
		}
		if err := t.Paga(rpg.Cost{Cur: map[string]int64{"gemas": 100}}, 1); err != nil {
			return err
		}
		t.D.Est = map[string]int{}
	} else {
		s := t.J.C.StarBy[p.ID]
		if s == nil {
			return no("Estrella no válida")
		}
		if t.D.Est[s.ID] >= s.Max {
			return no("Esa estrella ya brilla al máximo")
		}
		for i, r := range s.Req {
			if t.D.Est[r] > 0 {
				break
			}
			if i == len(s.Req)-1 {
				return no("Antes debes encender una estrella vecina")
			}
		}
		gan, gas := t.puntosEstrella()
		if gan-gas < s.Cost {
			return no("No te quedan puntos de constelación")
		}
		t.D.Est[s.ID]++
	}
	l, err := t.heroes()
	if err != nil {
		return err
	}
	for _, ch := range l {
		t.hoja[ch.ID] = true
		t.tocaHeroe(ch)
	}
	return nil
}

// ---- Experiencia ----

// ganaXP suma experiencia a un héroe y aplica las subidas de nivel.
func (t *Tx) ganaXP(ch *rpg.Char, n int64) error {
	if ch == nil || n <= 0 || ch.Lvl >= t.J.C.Prog.MaxLevel {
		return nil
	}
	antes := ch.Lvl
	ch.Lvl, ch.XP, _ = rpg.AddXP(t.J.C, ch.Lvl, ch.XP, n)
	t.gan().XP += n
	t.tocaHeroe(ch)
	if ch.Lvl == antes {
		return nil
	}
	ch.DefaultLoad(t.J.C)
	t.hoja[ch.ID] = true
	t.S.Niv = true
	t.aviso("nivel", "", int64(ch.Lvl), ch.Name)
	t.maximo("max:nivel", int64(ch.Lvl))
	if err := t.clases50(); err != nil {
		return err
	}
	nick, uid, lv, m := t.Nick, t.UID, int64(ch.Prest*1000+ch.Lvl), map[string]any{"h": ch.Name, "c": ch.Class, "l": ch.Lvl, "p": ch.Prest}
	t.Tras(func() { t.J.Ext.Puntua("nivel", uid, nick, lv, 0, m) })
	t.desbloqueos()
	return t.ordenaMisiones()
}

func (t *Tx) clases50() error {
	l, err := t.heroes()
	if err != nil {
		return err
	}
	cl := map[string]bool{}
	for _, ch := range l {
		if ch.Lvl >= 50 || ch.Prest > 0 {
			cl[ch.Class] = true
		}
	}
	t.maximo("clases50", int64(len(cl)))
	return nil
}

// bonoXP es el multiplicador de experiencia de misiones y recompensas fijas: el mismo que rige en combate.
func (t *Tx) bonoXP(ch *rpg.Char) float64 {
	k := 1.0
	if s, err := t.hojaDe(ch); err == nil {
		k += s.Base[content.XP] / 100
	}
	if ch.Prest > 0 {
		k *= 2
	}
	return k
}

func ordena(m map[string]int64) []string {
	l := make([]string, 0, len(m))
	for k := range m {
		l = append(l, k)
	}
	sort.Strings(l)
	return l
}
