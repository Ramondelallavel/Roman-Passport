package sim

import (
	"math"
	"math/rand"
	"sort"

	"forja/internal/content"
	"forja/internal/mapa"
)

// Fin es el resultado de una partida.
type Fin struct {
	Ok     bool
	Why    string // victoria, caidos, tiempo, abandono, equipo, retirada
	T      float64
	Medal  int // 0 ninguna, 1 bronce, 2 plata, 3 oro
	Score  int
	Team   int // equipo vencedor (JcJ)
	Deaths int
}

type obLine struct {
	ID, Txt, Sty string
	Cur, Max     float64
	Until        float64
}

// Ob publica (o actualiza) una línea de objetivo.
func (w *World) Ob(id, txt string, cur, mx, until float64, sty string) {
	for i := range w.obs {
		o := &w.obs[i]
		if o.ID == id {
			if o.Txt == txt && o.Cur == cur && o.Max == mx && math.Abs(o.Until-until) < 0.3 && o.Sty == sty {
				return
			}
			o.Txt, o.Cur, o.Max, o.Until, o.Sty = txt, cur, mx, until, sty
			w.evOb(o, nil)
			return
		}
	}
	w.obs = append(w.obs, obLine{id, txt, sty, cur, mx, until})
	w.evOb(&w.obs[len(w.obs)-1], nil)
}

func (w *World) evOb(o *obLine, to *Unit) {
	rem := 0.0
	if o.Until > 0 {
		rem = math.Max(0.1, o.Until-w.T)
	}
	a := []any{o.ID, o.Txt, o.Cur, o.Max, rem, o.Sty}
	if to != nil {
		w.evTo(to, "ob", a...)
	} else {
		w.evAll("ob", a...)
	}
}

// ObDel retira una línea de objetivo.
func (w *World) ObDel(id string) {
	for i := range w.obs {
		if w.obs[i].ID == id {
			w.obs = append(w.obs[:i], w.obs[i+1:]...)
			w.evAll("ob-", id)
			return
		}
	}
}

// Banner muestra un rótulo grande a todos.
func (w *World) Banner(t, sub, sty string) { w.evAll("ban", t, sub, sty) }

// Amb cambia un efecto de ambiente (oscuridad, marea, anillo…): valor y duración de la transición.
func (w *World) Amb(k string, v, t float64) {
	if w.amb == nil {
		w.amb = map[string]float64{}
	}
	if v == 0 {
		delete(w.amb, k)
	} else {
		w.amb[k] = v
	}
	w.evAll("am", k, v, t)
}

// Sync reúne lo necesario para que un cliente que (re)entra reconstruya la partida.
func (w *World) Sync(u *Unit) []Ev {
	n := len(w.Out)
	for _, p := range w.Props {
		w.evProp(p, u)
	}
	for i, d := range w.M.Doors {
		w.evTo(u, "dr", i, d.Closed)
	}
	for i := range w.obs {
		w.evOb(&w.obs[i], u)
	}
	ks := make([]string, 0, len(w.amb))
	for k := range w.amb {
		ks = append(ks, k)
	}
	sort.Strings(ks)
	for _, k := range ks {
		w.evTo(u, "am", k, w.amb[k], 0.0)
	}
	for _, z := range w.zones {
		if e := w.zoneEv(z, z.Until-w.T); e.K != "" {
			w.evTo(u, e.K, e.A...)
		}
	}
	for _, t := range w.traps {
		w.evTo(u, "tr", int(t.ID), t.P, t.S.R, t.Until-w.T, t.E.U.Team, t.E.U.ID, t.E.A.ID)
	}
	for _, b := range w.beams {
		w.evTo(u, "b", int(b.ID), b.U.ID, b.D+b.Off, b.Len, b.S.W, b.Until-w.T, int(w.elem(b.E, b.S)), b.S.Turn)
	}
	for _, x := range w.Units {
		if x.B != nil && !x.Dead {
			w.evBossTo(x, 5, u)
		}
	}
	for _, m := range w.mechs {
		if m.Until > w.T {
			w.evTo(u, "M", int(m.ID), m.K, m.U.ID, m.Until-w.T, int(w.elem(m.E, m.S)), w.mpts(m), w.mids(m), append([]any{}, m.prm...), m.S.Sty)
		}
	}
	if u.P != nil {
		w.evHab(u)
		w.sendCD(u)
	}
	if s, ok := w.Mode.(interface{ Sincroniza(*World, *Unit) }); ok {
		s.Sincroniza(w, u)
	}
	out := append([]Ev{}, w.Out[n:]...)
	w.Out = w.Out[:n]
	return out
}

// Puerta abre o cierra una puerta y lo anuncia; nadie queda dentro de la hoja.
func (w *World) Puerta(i int, cerrada bool) {
	d := w.M.Doors[i]
	if d.Closed == cerrada {
		return
	}
	w.M.PonPuerta(i, cerrada)
	w.evAll("dr", i, cerrada)
	if cerrada {
		for _, u := range w.Units {
			if !u.Dead && !w.M.Libre(u.Pos, u.R*0.8, u.Fly) {
				u.Pos = w.M.Cercano(u.Pos, u.R, u.Fly)
				w.ev("hv", u.Pos, u.ID, u.Pos)
			}
		}
	}
}

// Teleporta mueve a un héroe de golpe.
func (w *World) Teleporta(u *Unit, p V) {
	w.cancelAct(u, true)
	u.Forced = nil
	w.sueltaCanal(u)
	u.Pos = w.M.Cercano(p, PlayerR+0.05, false)
	u.P.LastPos = u.Pos
	w.evAll("tp", u.ID, u.Pos)
}

// base reúne lo común a todos los modos.
type base struct {
	finAt float64
	fin   *Fin
	t0    float64
}

// acaba programa el final de la partida.
func (b *base) acaba(w *World, f Fin, espera float64) {
	if b.fin != nil {
		return
	}
	f.T = w.T - b.t0
	for _, p := range w.Players {
		f.Deaths += p.P.N.Deaths
	}
	b.fin, b.finAt = &f, w.T+espera
}

// ConMarca lo cumplen los modos sin final (arena y Fosa): quien se marcha conserva lo que ha conseguido.
type ConMarca interface {
	Marca(w *World) (Fin, bool)
}

// marca completa el desenlace de quien se marcha de un modo sin final.
func (b *base) marca(w *World, f Fin) (Fin, bool) {
	if b.fin != nil {
		return *b.fin, b.fin.Ok
	}
	f.T = w.T - b.t0
	for _, p := range w.Players {
		f.Deaths += p.P.N.Deaths
	}
	return f, f.Ok
}

func (b *base) cierra(w *World) bool {
	if b.fin == nil {
		return false
	}
	if w.T >= b.finAt && w.End == nil {
		w.End = b.fin
		w.Over = true
		w.evAll("fin", b.fin.Ok, b.fin.Why, b.fin.T, b.fin.Medal, b.fin.Score, b.fin.Team)
	}
	return true
}

// vencidos indica si no queda nadie capaz de seguir.
func (w *World) vencidos() bool {
	n := 0
	for _, p := range w.Players {
		if p.P.Gone {
			continue
		}
		n++
		if p.Alive() || (p.Down && p.P.Revives > 0 && !w.NoRise) {
			return false
		}
	}
	return n > 0
}

// listos indica si todos los presentes han cargado (o ha pasado el margen).
func (w *World) listos(t float64) bool {
	if w.T >= t {
		return true
	}
	n := 0
	for _, p := range w.Players {
		if !p.P.Gone {
			if !p.P.Ready {
				return false
			}
			n++
		}
	}
	return n > 0
}

// NivelGrupo es el nivel medio del grupo.
func (w *World) NivelGrupo() int {
	s, n := 0, 0
	for _, p := range w.Players {
		s += p.Lvl
		n++
	}
	if n == 0 {
		return 1
	}
	return int(math.Round(float64(s) / float64(n)))
}

// Pesos es una bolsa ponderada de enemigos.
type pesos struct {
	ids []string
	w   []float64
	tot float64
}

func mkPesos(m map[string]float64) *pesos {
	p := &pesos{}
	for k := range m {
		p.ids = append(p.ids, k)
	}
	sort.Strings(p.ids)
	for _, k := range p.ids {
		p.w = append(p.w, m[k])
		p.tot += m[k]
	}
	return p
}

func (p *pesos) saca(r *rand.Rand) string {
	x := r.Float64() * p.tot
	for i, v := range p.w {
		if x -= v; x <= 0 {
			return p.ids[i]
		}
	}
	return p.ids[len(p.ids)-1]
}

// afijosElite sortea modificadores de élite distintos.
var aguante = map[string]bool{"guardian": true, "regenerador": true, "vampirico": true, "blindado": true, "colosal": true}

func (w *World) afijosElite(pref []string, n int) []*content.Elite {
	var out []*content.Elite
	usado := map[string]bool{}
	for t := 0; len(out) < n && t < 40; t++ {
		var e *content.Elite
		if len(pref) > 0 && w.chance(0.65) {
			e = w.C.Elites[pref[w.Rng.Intn(len(pref))]]
		} else {
			e = w.C.EliteL[w.Rng.Intn(len(w.C.EliteL))]
		}
		if e == nil || usado[e.ID] || aguante[e.ID] && usado["aguante"] {
			continue
		}
		usado[e.ID] = true
		if aguante[e.ID] { // dos de estos juntos harían el combate interminable
			usado["aguante"] = true
		}
		out = append(out, e)
	}
	return out
}

func nombreElite(d *content.Mob, es []*content.Elite) string {
	s := d.Name
	for i, e := range es {
		switch {
		case i == 0:
			s += " " + e.Name
		case i == len(es)-1:
			s += " y " + e.Name
		default:
			s += ", " + e.Name
		}
	}
	return s
}

// libreEn busca un hueco dentro de un radio, lejos de los héroes si puede.
func (w *World) libreEn(c V, r0, r1, rad float64, lejos float64) V {
	for t := 0; t < 60; t++ {
		p := c.Add(mapa.Pol(w.rnd(0, 6.283), w.rnd(r0, r1)))
		if !w.M.Libre(p, rad, false) || !w.M.PasoLibre(c, p, 0.4, false) && t < 40 {
			continue
		}
		if lejos > 0 && t < 45 && len(w.PlayersNear(p, lejos)) > 0 {
			continue
		}
		return p
	}
	return w.M.Cercano(c, rad, false)
}

// sueltos repite el sorteo de un punto de aparición hasta que nadie quede encima de otro.
func (w *World) sueltos(p *Unit, sorteo func() V) V {
	var mejor V
	md := -1.0
	for t := 0; t < 16; t++ {
		q, d := sorteo(), 99.0
		for _, o := range w.presentes() {
			if o != p && o.Alive() {
				d = math.Min(d, o.Pos.Dist(q))
			}
		}
		if d >= 1.4 {
			return q
		}
		if d > md {
			mejor, md = q, d
		}
	}
	return mejor
}

// trampaAct firma los golpes del escenario.
var trampaAct = &content.Action{ID: "entorno", Name: "Entorno"}

// golpeEntorno lanza un golpe del escenario con aviso en el suelo.
func (w *World) golpeEntorno(p V, dir float64, s content.Step, lvl int) {
	s.K, s.O, s.Rep, s.Dmax = content.KHit, content.OVictim, 1, 99
	if s.N == 0 {
		s.N = 1
	}
	e := w.env(lvl)
	w.run(e, []*content.Step{&s}, Exec{A: trampaAct, VicPos: p, Aim: p, Org: p, Dir: dir})
}

// zonaEntorno deja una zona dañina del escenario.
func (w *World) zonaEntorno(p V, r, c, dur float64, el content.Elem, st []content.StApply, lvl int) *Zone {
	e := w.env(lvl)
	s := &content.Step{K: content.KZone, Sh: content.ShCircle, R: r, Dur: dur, Tick: 0.8, C: c, El: el, HasEl: true, St: st, Rep: 1, N: 1, Dmax: 99}
	return w.addZone(&Exec{U: e, A: trampaAct, Mult: 1}, s, Pose{p, 0})
}

// quitaZona apaga una zona.
func (w *World) quitaZona(z *Zone) {
	if z != nil && z.Until > w.T {
		z.Until = w.T
	}
}

// cofrePara entrega un cofre a cada héroe presente cerca.
func (w *World) cofrePara(id string, at V, r float64, lvl int, src string) {
	for _, p := range w.Players {
		if !p.P.Gone && (r <= 0 || p.Pos.Dist(at) <= r) {
			w.note(Note{K: "cofre", P: p, ID: id, N: float64(lvl), At: at, Data: src})
		}
	}
}

// ---- Dones (mejoras de partida elegidas por el jugador) ----

// Don es una mejora temporal que se elige durante arenas y fosas.
type Don struct {
	ID, Name, Txt, Color string
	Mods                 []content.Mod
	Pot, Rev             int
	Cura                 float64
}

func dm(s content.Stat, v float64) content.Mod { return content.Mod{S: s, V: v} }

// Dones es la lista de mejoras.
var Dones = []Don{
	{ID: "dn_filo", Name: "Filo Voraz", Txt: "+14% de daño", Color: "#ff7a4a", Mods: []content.Mod{dm(content.Dmg, 14)}},
	{ID: "dn_hierro", Name: "Piel de Hierro", Txt: "+15% de defensa y +6% de reducción de daño", Color: "#b9b2a4", Mods: []content.Mod{dm(content.DefP, 15), dm(content.Red, 6)}},
	{ID: "dn_coloso", Name: "Sangre del Coloso", Txt: "+18% de vida máxima", Color: "#ff5a5a", Mods: []content.Mod{dm(content.HPP, 18)}, Cura: 0.2},
	{ID: "dn_manos", Name: "Manos Veloces", Txt: "+14% de velocidad de ataque", Color: "#ffe08a", Mods: []content.Mod{dm(content.AS, 14)}},
	{ID: "dn_halcon", Name: "Ojo del Halcón", Txt: "+9% de probabilidad de crítico", Color: "#ffd24a", Mods: []content.Mod{dm(content.Crit, 9)}},
	{ID: "dn_brutal", Name: "Golpe Brutal", Txt: "+35% de daño crítico", Color: "#ff9a1f", Mods: []content.Mod{dm(content.CritD, 35)}},
	{ID: "dn_mente", Name: "Mente Clara", Txt: "+9% de reducción de enfriamiento", Color: "#8fd8ff", Mods: []content.Mod{dm(content.CDR, 9)}},
	{ID: "dn_viento", Name: "Pies de Viento", Txt: "+10% de velocidad y volteretas un 20% más rápidas", Color: "#9ff0e0", Mods: []content.Mod{dm(content.MS, 10), dm(content.DodgeCd, 20)}},
	{ID: "dn_sed", Name: "Sed de Batalla", Txt: "+3% de robo de vida", Color: "#d23b3b", Mods: []content.Mod{dm(content.LS, 3)}},
	{ID: "dn_quiebra", Name: "Rompehuesos", Txt: "+30% de daño de Quiebre", Color: "#c08a5a", Mods: []content.Mod{dm(content.Brk, 30)}},
	{ID: "dn_caudal", Name: "Caudal Interior", Txt: "+22% de generación de recurso", Color: "#7ab8ff", Mods: []content.Mod{dm(content.Res, 22)}},
	{ID: "dn_espinas", Name: "Manto de Espinas", Txt: "Devuelves un 45% del daño recibido", Color: "#8bd46a", Mods: []content.Mod{dm(content.Thorns, 45)}},
	{ID: "dn_vasto", Name: "Gesto Amplio", Txt: "+14% de área de efecto", Color: "#c89bff", Mods: []content.Mod{dm(content.Area, 14)}},
	{ID: "dn_elite", Name: "Cazador de Colosos", Txt: "+18% de daño a élites y jefes", Color: "#ff6bd0", Mods: []content.Mod{dm(content.DmgElite, 18), dm(content.DmgBoss, 18)}},
	{ID: "dn_frasco", Name: "Frasco Rebosante", Txt: "Recuperas 2 pociones", Color: "#ff4a6a", Pot: 2, Cura: 0.3},
	{ID: "dn_fenix", Name: "Pluma de Fénix", Txt: "+1 reanimación", Color: "#ffb347", Rev: 1},
}

type eleccion struct {
	ops   []int
	until float64
}

// ofreceDones propone tres mejoras a cada héroe.
func (w *World) ofreceDones(m map[*Unit]*eleccion, t float64) {
	for _, p := range w.Players {
		if p.P.Gone {
			continue
		}
		e := &eleccion{until: w.T + t}
		for _, i := range w.Rng.Perm(len(Dones)) {
			e.ops = append(e.ops, i)
			if len(e.ops) == 3 {
				break
			}
		}
		m[p] = e
		w.evDones(p, e)
	}
}

func (w *World) evDones(p *Unit, e *eleccion) {
	var a []any
	for _, i := range e.ops {
		d := &Dones[i]
		a = append(a, []any{d.ID, d.Name, d.Txt, d.Color})
	}
	w.evTo(p, "don", a, math.Max(0.1, e.until-w.T))
}

// Pick aplica la mejora elegida por un héroe.
func (w *World) Pick(p *Unit, i int) {
	if m, ok := w.Mode.(interface{ dones() map[*Unit]*eleccion }); ok {
		if e := m.dones()[p]; e != nil && i >= 0 && i < len(e.ops) {
			delete(m.dones(), p)
			w.daDon(p, &Dones[e.ops[i]])
			w.evTo(p, "don", []any{}, 0.0)
		}
	}
}

func (w *World) daDon(p *Unit, d *Don) {
	if len(d.Mods) > 0 {
		w.buff(p, p, &content.Step{K: content.KBuff, ID: d.ID, Name: d.Name, Mods: d.Mods, Dur: 99999, Max: 20, N: 1}, nil)
	}
	if d.Pot > 0 {
		p.P.Potions += d.Pot
	}
	if d.Rev > 0 {
		p.P.Revives += d.Rev
	}
	p.P.cdDirty = true
	if d.Cura > 0 && p.Alive() {
		w.recalc(p)
		w.evHeal(p, p, w.healRaw(p, p, p.MaxHP*d.Cura))
	}
	w.note(Note{K: "don", P: p, ID: d.ID})
}

func (w *World) venceDones(m map[*Unit]*eleccion) {
	for p, e := range m {
		if w.T >= e.until {
			w.Pick(p, w.Rng.Intn(len(e.ops)))
		}
	}
}
