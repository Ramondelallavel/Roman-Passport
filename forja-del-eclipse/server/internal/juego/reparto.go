package juego

import (
	"context"
	"fmt"
	"math"
	"math/rand"
	"strings"

	"forja/internal/content"
	"forja/internal/rpg"
	"forja/internal/sim"
)

// Lote es lo que un jugador ha ganado desde el último guardado. Se calcula en memoria mientras se juega y se
// aplica de una sola vez en una transacción.
type Lote struct {
	XP   int64
	D    rpg.Drops
	Hs   []Hecho
	St   map[string]int64 // contadores que se suman
	Mx   map[string]int64 // marcas que se superan
	Mem  map[string]int64
	Lim  map[string]Limite
	Col  [][2]string
	Tit  []string
	Pie  [3]racha
	Seg  float64
	Fin  *Cierre
	Sale bool // deja la partida
	Vac  bool // nada que guardar salvo el tiempo
}

// racha resume cómo ha cambiado un contador de mala suerte: si se reinició y cuánto ha subido desde entonces.
type racha struct {
	Cero bool
	N    int
}

func (r *racha) mueve(antes, ahora int) {
	if ahora < antes {
		r.Cero, r.N = true, ahora
	} else {
		r.N += ahora - antes
	}
}

func (r racha) sobre(v int) int {
	if r.Cero {
		return r.N
	}
	return v + r.N
}

// Cierre es el desenlace de una partida cerrada.
type Cierre struct {
	Ok     bool    `json:"ok"`
	Why    string  `json:"why"`
	T      float64 `json:"t"`
	Medal  int     `json:"medal"`
	Score  int     `json:"score"`
	Deaths int     `json:"deaths"`
	N      int     `json:"n"` // héroes en el grupo
	Kills  int     `json:"kills"`
	Dano   float64 `json:"dano"`
	Cura   float64 `json:"cura"`
	Clase  string  `json:"clase"`
	Lvl    int     `json:"lvl"`
}

// Libro lleva la cuenta de un jugador durante una partida.
type Libro struct {
	F    *Ficha
	U    *sim.Unit
	Lvl  int
	XP   int64
	L    *Lote
	Urge bool // conviene guardar cuanto antes
	seq  int
	n    sim.Counters // contadores ya guardados
	dxp  int64
	t0   float64
	// resumen de toda la partida
	Tot struct {
		XP    int64            `json:"xp"`
		Oro   int64            `json:"oro"`
		Mat   map[string]int64 `json:"mat"`
		Cur   map[string]int64 `json:"cur"`
		It    []*ItemVista     `json:"it"`
		Kills int              `json:"kills"`
		Dano  float64          `json:"dano"`
		Tomo  float64          `json:"recibido"`
		Cura  float64          `json:"cura"`
		Caid  int              `json:"caidas"`
	}
}

// Peticion es algo que la simulación pide a la capa persistente.
type Peticion struct {
	U    *sim.Unit
	Sec  string
	Prop int
}

// Reparto convierte lo que ocurre en una partida en experiencia, botín y progreso de cada jugador.
type Reparto struct {
	J       *Juego
	P       *Plan
	Run     string
	W       *sim.World
	L       map[*sim.Unit]*Libro
	Juntos  func(a, b string) bool // en las regiones: ¿van en el mismo grupo?
	Pide    []Peticion
	rng     *rand.Rand
	reg     *content.Region
	df      *content.Difficulty
	evDrop  float64
	ultPide map[string]float64
	acabado bool
}

// NuevoReparto prepara el reparto de una partida.
func (j *Juego) NuevoReparto(run string, p *Plan, w *sim.World) *Reparto {
	r := &Reparto{J: j, P: p, Run: run, W: w, L: map[*sim.Unit]*Libro{}, rng: Azar(), df: j.C.Diffs[p.Dif], ultPide: map[string]float64{}}
	switch p.Modo {
	case MRegion:
		r.reg = j.C.RegionBy[p.Ref]
	case MMazmorra:
		r.reg = j.C.RegionBy[j.C.Dungeons[p.Ref].Reg]
	case MArena:
		for _, g := range j.C.Regions {
			if g.Arena.ID == p.Ref {
				r.reg = g
			}
		}
	default:
		if b := j.C.Bosses[p.Ref]; b != nil {
			r.reg = j.C.RegionBy[b.Reg]
			if r.reg == nil {
				r.reg = j.C.RegionBy[b.Mat]
			}
		}
	}
	ev, _ := j.Eventos(j.Ahora())
	for _, e := range ev {
		r.evDrop += e.Drop
	}
	return r
}

// Entra abre el libro de un héroe recién incorporado.
func (r *Reparto) Entra(u *sim.Unit, f *Ficha) *Libro {
	l := &Libro{F: f, U: u, Lvl: f.Lvl, XP: f.XP, L: &Lote{}, t0: r.W.T}
	l.Tot.Mat, l.Tot.Cur, l.Tot.It = map[string]int64{}, map[string]int64{}, []*ItemVista{}
	r.L[u] = l
	return l
}

// Libro devuelve el libro de un héroe (nil si no lo tiene).
func (r *Reparto) Libro(u *sim.Unit) *Libro { return r.L[u] }

func suma64(m *map[string]int64, k string, n int64) {
	if n == 0 {
		return
	}
	if *m == nil {
		*m = map[string]int64{}
	}
	(*m)[k] += n
}

func (l *Libro) hecho(h Hecho) {
	if h.N <= 0 {
		return
	}
	for i := range l.L.Hs {
		x := &l.L.Hs[i]
		if x.T == h.T && x.ID == h.ID && x.Dif == h.Dif && x.Eli == h.Eli && x.Reg == h.Reg && x.Kind == h.Kind && x.Fam == h.Fam {
			if h.T == "arena" {
				x.N = max(x.N, h.N)
			} else {
				x.N += h.N
			}
			return
		}
	}
	l.L.Hs = append(l.L.Hs, h)
}

func (l *Libro) recuerda(k string, v int64) {
	l.F.Mem[k] = v
	if l.L.Mem == nil {
		l.L.Mem = map[string]int64{}
	}
	l.L.Mem[k] = v
}

// cupo gasta una de las n recompensas completas del periodo; devuelve false si ya no quedan.
func (l *Libro) cupo(k string, n int, per int64) bool {
	x := l.F.Lim[k]
	if x.P != per {
		x = Limite{P: per}
	}
	if x.N >= n {
		return false
	}
	x.N++
	l.F.Lim[k] = x
	if l.L.Lim == nil {
		l.L.Lim = map[string]Limite{}
	}
	y := l.L.Lim[k]
	if y.P != per {
		y = Limite{P: per}
	}
	y.N++
	l.L.Lim[k] = y
	return true
}

// ---- Experiencia y botín ----

func (r *Reparto) grupo() int {
	n := 0
	for u := range r.L {
		if !u.P.Gone {
			n++
		}
	}
	return max(1, n)
}

func (r *Reparto) bonoGrupo() float64 {
	if r.P.Modo == MRegion || r.P.Modo == MMundial {
		return 1
	}
	return 1 + 0.08*float64(min(3, r.grupo()-1))
}

func (r *Reparto) daXP(l *Libro, v float64) {
	v *= r.df.XP * (1 + l.U.P.S.Base[content.XP]/100) * r.bonoGrupo()
	if l.F.Prest > 0 {
		v *= 2
	}
	n := int64(v)
	if r.rng.Float64() < v-float64(n) {
		n++
	}
	if n <= 0 || l.Lvl >= r.J.C.Prog.MaxLevel {
		return
	}
	l.L.XP += n
	l.Tot.XP += n
	l.dxp += n
	up := 0
	l.Lvl, l.XP, up = rpg.AddXP(r.J.C, l.Lvl, l.XP, n)
	if up > 0 {
		l.Urge = true
	}
}

// hallazgoXP es la experiencia (en bajas) por descubrir un lugar; el campamento de llegada no cuenta como hallazgo.
func hallazgoXP(id string) float64 {
	if strings.HasSuffix(id, ":0") {
		return 0
	}
	return 6
}

func (r *Reparto) kXP(l *Libro, lvl int, mul float64) { r.daXP(l, rpg.KillXP(r.J.C, lvl, l.Lvl, mul)) }

// nivelBotin evita que el botín quede muy por encima de lo que el héroe puede usar.
func (l *Libro) nivelBotin(lvl int) int { return max(1, min(rpg.MaxILvl, lvl, l.Lvl+4)) }

func (l *Libro) mf(r *Reparto) float64 {
	return l.U.P.S.Base[content.MF] + 8*float64(min(3, r.grupo()-1))
}

func (r *Reparto) region(lvl int) *content.Region {
	if r.reg != nil {
		return r.reg
	}
	return r.J.regionDe(lvl)
}

// tira hace una tirada de botín cuidando los contadores de mala suerte.
func (r *Reparto) tira(l *Libro, f func(*rpg.Pity) *rpg.Drops) *rpg.Drops {
	a := l.F.Pie
	d := f(&l.F.Pie)
	b := l.F.Pie
	l.L.Pie[0].mueve(a.Leg, b.Leg)
	l.L.Pie[1].mueve(a.Mit, b.Mit)
	l.L.Pie[2].mueve(a.Anc, b.Anc)
	return d
}

// entrega suma un botín al lote y se lo enseña al jugador.
func (r *Reparto) entrega(l *Libro, d *rpg.Drops, que string, at sim.V) {
	if d == nil || d.Empty() {
		return
	}
	var its []*rpg.Item
	desg := int64(0)
	for _, it := range d.Items {
		def := it.DefOf(r.J.C)
		if it.Rar < l.F.Aut && !def.Uniq && def.Set == "" { // desguace automático elegido por el jugador
			x := r.J.G.Salvage(r.rng, it)
			d.Merge(&rpg.Drops{Gold: x.Gold, Mats: x.Mats, Cur: x.Cur})
			desg++
			continue
		}
		its = append(its, it)
		if it.Rar >= 4 {
			l.Urge = true
		}
	}
	d.Items = its
	if desg > 0 {
		l.hecho(Hecho{T: "forge", ID: "desguazar", N: desg})
	}
	l.L.D.Merge(d)
	l.Tot.Oro += d.Gold
	for k, n := range d.Mats {
		l.Tot.Mat[k] += n
		l.hecho(Hecho{T: "collect", ID: k, N: n})
	}
	for k, n := range d.Cur {
		l.Tot.Cur[k] += n
	}
	v := map[string]any{"k": que}
	if d.Gold > 0 {
		v["g"] = d.Gold
	}
	if len(d.Mats) > 0 {
		v["m"] = d.Mats
	}
	if len(d.Cur) > 0 {
		v["c"] = d.Cur
	}
	if len(its) > 0 {
		var iv []*ItemVista
		for _, it := range its {
			x := r.J.Vista(it)
			iv = append(iv, x)
			if it.Rar >= 2 && len(l.Tot.It) < 60 {
				l.Tot.It = append(l.Tot.It, x)
			}
		}
		v["i"] = iv
	}
	r.W.Para(l.U, "bt", at, sim.Raw(js(v)))
}

func (r *Reparto) oro(l *Libro, lvl int, k float64) int64 {
	return int64(rpg.KillGold(lvl) * k * (1 + l.U.P.S.Base[content.Gold]/100) * math.Sqrt(r.df.Loot))
}

// presentes son los libros de quienes siguen conectados.
func (r *Reparto) presentes() []*Libro {
	var out []*Libro
	for _, p := range r.W.Players { // orden estable
		if l := r.L[p]; l != nil && !p.P.Gone {
			out = append(out, l)
		}
	}
	return out
}

// merecen decide quién recibe recompensa por un enemigo abatido.
func (r *Reparto) merecen(u *sim.Unit, at sim.V) []*Libro {
	l := r.presentes()
	switch r.P.Modo {
	case MRegion:
		si := map[*Libro]bool{}
		for _, x := range l {
			if u.Credit[x.U] >= 0.02*u.MaxHP {
				si[x] = true
			}
		}
		for _, x := range l { // los compañeros cercanos comparten
			if si[x] || x.U.Pos.Dist(at) > 40 || r.Juntos == nil {
				continue
			}
			for _, y := range l {
				if y != x && u.Credit[y.U] >= 0.02*u.MaxHP && r.Juntos(x.F.UID, y.F.UID) {
					si[x] = true
				}
			}
		}
		var out []*Libro
		for _, x := range l {
			if si[x] {
				out = append(out, x)
			}
		}
		return out
	case MMundial:
		var out []*Libro
		for _, x := range l {
			if x.U.P.N.Dmg > 0 || x.U.P.N.Healed > 0 {
				out = append(out, x)
			}
		}
		return out
	}
	return l
}

var xpJefe = map[string]float64{"mazmorra": 45, "region": 45, "mundial": 60, "secreto": 60, "gremio": 40, "evento": 45}

var reglaJefe = map[string]string{"mazmorra": "jefe", "region": "region", "mundial": "mundial", "secreto": "secreto", "gremio": "gremio", "evento": "evento"}

// Lee procesa las notas del último paso de la simulación.
func (r *Reparto) Lee() {
	if r.P.Modo == MJcj {
		return
	}
	suc := map[string]int{}
	for i := range r.W.Notes {
		if n := &r.W.Notes[i]; n.K == "suceso" {
			suc[n.ID]++
		}
	}
	for i := range r.W.Notes {
		r.nota(&r.W.Notes[i], suc)
	}
	for _, l := range r.L {
		if l.dxp > 0 {
			r.W.Para(l.U, "xp", l.dxp, l.Lvl, l.XP)
			l.dxp = 0
		}
	}
}

func (r *Reparto) nota(n *sim.Note, suc map[string]int) {
	var l *Libro
	if n.P != nil {
		l = r.L[n.P]
	}
	now := r.W.Ahora()
	switch n.K {
	case "muerte":
		if n.U.Mob != nil && n.U.B == nil && n.U.Kind == sim.KMob && n.U.Team == sim.TeamMob {
			r.baja(n)
		}
	case "jefe":
		r.jefe(n)
	case "oleada":
		id := r.reg.Arena.ID
		for _, l := range r.presentes() {
			l.hecho(Hecho{T: "wave", ID: id, N: 1, Dif: r.P.Dif, Reg: r.reg.ID})
			l.hecho(Hecho{T: "arena", ID: id, N: int64(n.N), Dif: r.P.Dif, Reg: r.reg.ID})
			lv := r.P.Lvl + r.df.Lvl
			r.kXP(l, lv, 3)
			r.entrega(l, &rpg.Drops{Gold: r.oro(l, lv, 2.5)}, "oleada", l.U.Pos)
		}
	case "piso":
		r.piso(int(n.N))
	}
	if l == nil {
		return
	}
	switch n.K {
	case "cofre":
		src, _ := n.Data.(string)
		reg := r.region(int(n.N)).ID
		if k, ok := strings.CutPrefix(src, "region:"); ok {
			k = "c:" + k
			if l.F.Mem[k] > now {
				return
			}
			fin := FinDia(r.J.Ahora())
			if n.ID == "oro" {
				fin = FinSemana(r.J.Ahora())
			}
			l.recuerda(k, fin)
		}
		lv := l.nivelBotin(int(n.N))
		b := &l.U.P.S.Base
		d := r.tira(l, func(p *rpg.Pity) *rpg.Drops {
			return r.J.G.Chest(r.rng, n.ID, lv, reg, l.U.P.S.Class, l.mf(r)+r.df.MF*0.5, b[content.Gold]+b[content.ChestGold], p)
		})
		l.hecho(Hecho{T: "chest", ID: n.ID, N: 1, Reg: reg})
		r.entrega(l, d, "cofre", n.At)
	case "nodo":
		l.hecho(Hecho{T: "node", ID: n.ID, N: 1, Reg: n.ID})
		r.entrega(l, r.J.G.Node(r.rng, l.nivelBotin(int(n.N)), n.ID), "nodo", n.At)
		r.kXP(l, int(n.N), 1.5)
	case "suceso":
		lv := int(n.N)
		l.hecho(Hecho{T: "event", ID: n.ID, N: 1, Reg: r.P.Ref})
		if suc[n.ID] > 1 {
			l.hecho(Hecho{T: "coop", N: 1})
		}
		r.kXP(l, lv, 20)
		r.entrega(l, &rpg.Drops{Gold: r.oro(l, lv, 14)}, "suceso", n.At)
	case "monton":
		r.entrega(l, &rpg.Drops{Gold: r.oro(l, int(n.N), 2+2*r.rng.Float64())}, "oro", n.At)
	case "secreto":
		r.secreto(l, n, now)
	case "acceso":
		if l.F.Mem["a:"+n.ID] < now+600 {
			l.recuerda("a:"+n.ID, now+1800)
			l.Urge = true
		}
	case "ofrenda":
		k := l.F.UID + n.ID
		if r.W.T-r.ultPide[k] < 2 && r.ultPide[k] > 0 {
			return
		}
		r.ultPide[k] = r.W.T
		r.Pide = append(r.Pide, Peticion{U: l.U, Sec: n.ID, Prop: int(n.N)})
	case "visita":
		if l.F.Mem["v:"+n.ID] == 0 {
			l.recuerda("v:"+n.ID, 1)
			l.hecho(Hecho{T: "visit", ID: n.ID, N: 1, Reg: r.P.Ref})
			r.kXP(l, r.lvlRegion(l), hallazgoXP(n.ID))
		}
	case "hoguera":
		if l.F.Mem["h:"+n.ID] == 0 {
			l.recuerda("h:"+n.ID, 1)
			suma64(&l.L.St, "hogueras", 1)
			r.kXP(l, r.lvlRegion(l), hallazgoXP(n.ID))
		}
	case "reanimar":
		l.hecho(Hecho{T: "stat", ID: "reanimar", N: 1})
	case "caida":
		suma64(&l.L.St, "caidas", 1)
	case "mecanica":
		suma64(&l.L.St, "mecanicas", 1)
	case "robo": // la urraca se lleva parte de lo recién ganado; atraparla lo devuelve con creces
		x := min(l.L.D.Gold, int64(rpg.KillGold(n.U.Lvl)*3))
		if x > 0 {
			l.L.D.Gold -= x
			l.Tot.Oro -= x
			r.W.Para(l.U, "msg", fmt.Sprintf("¡Te han robado %d de oro!", x), "error")
		}
	}
}

func (r *Reparto) lvlRegion(l *Libro) int {
	if r.reg == nil {
		return l.Lvl
	}
	return max(r.reg.Lvl[0], min(r.reg.Lvl[1], l.Lvl))
}

// baja reparte un enemigo corriente, de élite o campeón.
func (r *Reparto) baja(n *sim.Note) {
	u := n.U
	d := u.Mob
	rule, mul, eli := "mob", u.XPMul, false
	switch {
	case u.Champion:
		rule, mul, eli = "champion", mul*9, true
	case len(u.Elites) > 0:
		rule, mul, eli = "elite", mul*4.5, true
	case d.Treasure:
		rule = "elite"
	case d.Big:
		mul *= 1.6
	}
	gx := 1.0
	if d.Treasure {
		gx = 4
	}
	reg := r.region(u.Lvl).ID
	for _, l := range r.merecen(u, n.At) {
		l.Tot.Kills++
		if !u.Revived {
			l.hecho(Hecho{T: "kill", ID: d.ID, N: 1, Fam: d.Fam, Reg: reg, Eli: eli})
		}
		if mul > 0 {
			r.kXP(l, u.Lvl, mul)
		}
		if u.NoLoot {
			continue
		}
		b := &l.U.P.S.Base
		drop := r.tira(l, func(p *rpg.Pity) *rpg.Drops {
			return r.J.G.Kill(r.rng, &rpg.Src{Rule: rule, Lvl: l.nivelBotin(u.Lvl), Reg: reg, Class: l.U.P.S.Class, MF: l.mf(r), Gold: b[content.Gold], Diff: r.P.Dif, GoldX: gx, EvDrop: r.evDrop * 0.25}, p)
		})
		r.entrega(l, drop, rule, n.At)
	}
}

// jefe reparte la derrota de un jefe.
func (r *Reparto) jefe(n *sim.Note) {
	u := n.U
	b := u.B.B
	eco := u.Tag == "arena" || u.Tag == "fosa" // versiones menores que aparecen en arenas y fosas
	reg := r.region(u.Lvl).ID
	if b.Mat != "" {
		reg = b.Mat
	}
	rule := reglaJefe[b.Kind]
	hoy := Dia(r.J.Ahora())
	for _, l := range r.merecen(u, n.At) {
		l.Tot.Kills++
		l.Urge = true
		share, mul, da := 1.0, xpJefe[b.Kind], true
		switch {
		case eco:
			share, mul = 0.45, 14
			l.hecho(Hecho{T: "kill", ID: b.ID, N: 1, Fam: "jefe", Reg: reg, Eli: true})
		default:
			l.hecho(Hecho{T: "boss", ID: b.ID, N: 1, Dif: r.P.Dif, Reg: reg, Kind: b.Kind})
			switch b.Kind {
			case "region":
				if !l.cupo("j:"+b.ID, 3, hoy) {
					share = 0.4
				}
				if r.P.Dif >= 2 && l.U.P.N.Taken == 0 {
					suma64(&l.L.St, "perfectos", 1)
				}
			case "evento":
				if !l.cupo("j:evento", 4, hoy) {
					share = 0.3
				}
			case "secreto":
				if l.F.Mem["k:"+b.ID] > r.W.Ahora() {
					da = false
				} else {
					l.recuerda("k:"+b.ID, FinSemana(r.J.Ahora()))
				}
			case "mundial":
				l.hecho(Hecho{T: "world", ID: b.ID, N: 1, Reg: reg})
				if l.F.Mem["w:"+b.ID] >= r.P.Ran {
					da = false
				} else {
					l.recuerda("w:"+b.ID, r.P.Ran)
				}
			case "gremio":
				da = false // se reparte al terminar el asalto, según el daño del grupo
			}
		}
		r.kXP(l, u.Lvl, mul)
		if !da {
			if b.Kind != "gremio" {
				r.W.Para(l.U, "msg", "Ya habías recogido este botín", "aviso")
			}
			continue
		}
		bs := &l.U.P.S.Base
		src := &rpg.Src{Rule: rule, Lvl: l.nivelBotin(u.Lvl), Reg: reg, Class: l.U.P.S.Class, MF: l.mf(r), Gold: bs[content.Gold], Diff: r.P.Dif, Boss: b.ID, GoldX: b.GoldX, Share: share, EvDrop: r.evDrop}
		if eco {
			src.Rule, src.Boss, src.Fosa = "jefe", "", u.Tag == "fosa"
		}
		drop := r.tira(l, func(p *rpg.Pity) *rpg.Drops { return r.J.G.Kill(r.rng, src, p) })
		r.entrega(l, drop, "jefe", n.At)
	}
}

// piso premia un piso superado de la fosa.
func (r *Reparto) piso(n int) {
	a := &r.J.C.Abyss
	sem := Semana(r.J.Ahora())
	for _, l := range r.presentes() {
		l.hecho(Hecho{T: "abyss", N: 1})
		if l.L.Mx == nil {
			l.L.Mx = map[string]int64{}
		}
		l.L.Mx["max:fosa"] = max(l.L.Mx["max:fosa"], int64(n))
		r.kXP(l, r.P.Lvl, 8*math.Pow(1.012, float64(n-1)))
		d := &rpg.Drops{Gold: r.oro(l, r.P.Lvl, 6*math.Pow(1.012, float64(n-1)))}
		x := l.F.Lim["fosa"]
		if x.P != sem {
			x = Limite{P: sem}
		}
		if n > x.N { // premios fijos: solo la primera vez que se alcanza cada piso en la semana
			d.Cur, d.Mats = map[string]int64{"gemas": a.Rewards["gemas"]}, map[string]int64{}
			if n%int(a.Rewards["fragmentos_every"]) == 0 {
				d.Cur["fragmentos"] = a.Rewards["fragmentos"]
			}
			if n%int(a.Rewards["alma_every"]) == 0 {
				d.Mats["alma_ancestral"] = 1
			}
			x.N = n
			l.F.Lim["fosa"] = x
			if l.L.Lim == nil {
				l.L.Lim = map[string]Limite{}
			}
			l.L.Lim["fosa"] = x
		}
		r.entrega(l, d, "piso", l.U.Pos)
	}
}

// secreto resuelve páginas, cacerías y secretos completos.
func (r *Reparto) secreto(l *Libro, n *sim.Note, now int64) {
	s := r.J.C.Secrets[n.ID]
	if s == nil {
		return
	}
	k := "s:" + s.ID
	fin, _ := n.Data.(string)
	switch {
	case fin == "fin": // luces, yunques, muros, altares
		if l.F.Mem[k] > now {
			return
		}
		l.recuerda(k, FinSemana(r.J.Ahora()))
		r.descubre(l, s, n.At)
	case n.N < 0: // cacerías
		v := l.F.Mem[k] + 1
		if v >= int64(s.N) {
			v = 0
			if s.Rew.Boss != "" {
				l.recuerda("a:"+s.Rew.Boss, now+1800)
				r.W.Para(l.U, "msg", "Has encontrado el camino "+r.J.C.Bosses[s.Rew.Boss].Con("hasta"), "secreto")
			}
			r.descubre(l, s, n.At)
		} else {
			r.W.Para(l.U, "msg", fmt.Sprintf("%s %d/%d", s.Name, v, s.N), "secreto")
		}
		l.recuerda(k, v)
	default: // páginas de una historia
		bit := int64(1) << uint(n.N)
		v := l.F.Mem[k]
		if v&bit != 0 {
			return
		}
		v |= bit
		l.recuerda(k, v)
		l.L.Col = append(l.L.Col, [2]string{"paginas", fmt.Sprintf("%s:%d", s.ID, int(n.N))})
		r.kXP(l, r.lvlRegion(l), 5)
		if v == 1<<uint(s.N)-1 {
			r.descubre(l, s, n.At)
		}
	}
	l.Urge = true
}

// descubre entrega la recompensa de un secreto; la primera vez incluye los premios únicos.
func (r *Reparto) descubre(l *Libro, s *content.Secret, at sim.V) {
	lv := r.lvlRegion(l)
	nuevo := !l.F.Sec[s.ID]
	if nuevo {
		l.F.Sec[s.ID] = true
		l.L.Col = append(l.L.Col, [2]string{"s_" + s.Reg, s.ID})
		if s.Rew.Codex != "" {
			l.L.Col = append(l.L.Col, [2]string{"codice", s.Rew.Codex})
		}
		if s.Rew.Title != "" {
			l.L.Tit = append(l.L.Tit, s.Rew.Title)
		}
		r.kXP(l, lv, 30)
	} else {
		r.kXP(l, lv, 10)
	}
	if s.Rew.Item != "" && nuevo {
		it := r.J.G.Item(r.rng, rarezas[s.Rew.Item], l.nivelBotin(lv), "", l.U.P.S.Class, s.Reg)
		r.entrega(l, &rpg.Drops{Items: []*rpg.Item{it}}, "secreto", at)
	}
	if s.Rew.Chest != "" {
		d := r.tira(l, func(p *rpg.Pity) *rpg.Drops {
			return r.J.G.Chest(r.rng, s.Rew.Chest, l.nivelBotin(lv), s.Reg, l.U.P.S.Class, l.mf(r), l.U.P.S.Base[content.Gold], p)
		})
		l.hecho(Hecho{T: "chest", ID: s.Rew.Chest, N: 1, Reg: s.Reg})
		r.entrega(l, d, "secreto", at)
	}
}

// Ofrenda cobra los materiales que pide un altar.
func (j *Juego) Ofrenda(ctx context.Context, uid, id string) (*Sinc, error) {
	s := j.C.Secrets[id]
	if s == nil {
		return nil, no("Altar no válido")
	}
	return j.Op(ctx, uid, "ofrenda", "", func(t *Tx) error {
		m := map[string]int64{}
		for k, n := range s.Cost {
			m[k] = int64(n)
		}
		return t.Paga(rpg.Cost{Mat: m}, 1)
	})
}

// Acaba reparte los premios del desenlace. Se llama una vez, cuando la partida termina.
func (r *Reparto) Acaba() {
	if r.acabado || r.W.End == nil {
		return
	}
	r.acabado = true
	f := r.W.End
	n := len(r.L)
	hizo := 0.0
	if m, ok := r.W.Mode.(*sim.ModoJefe); ok && r.P.Modo == MGremio {
		hizo = 1 - m.Vida()
	}
	for _, p := range r.W.Players {
		l := r.L[p]
		if l == nil {
			continue
		}
		r.remata(p, l, f, n, hizo)
	}
}

// Retira cierra las cuentas de quien se marcha de un modo sin final: conserva su marca.
func (r *Reparto) Retira(p *sim.Unit, f sim.Fin) {
	if l := r.L[p]; l != nil && !r.acabado {
		r.remata(p, l, &f, len(r.L), 0)
	}
}

// remata apunta el desenlace de un jugador y le da lo que corresponda.
func (r *Reparto) remata(p *sim.Unit, l *Libro, f *sim.Fin, n int, hizo float64) {
	lv := r.P.Lvl + r.df.Lvl
	c := &Cierre{Ok: f.Ok, Why: f.Why, T: f.T, Medal: f.Medal, Score: f.Score, Deaths: f.Deaths, N: n, Kills: p.P.N.Kills, Dano: math.Round(p.P.N.Dmg), Cura: math.Round(p.P.N.Healed), Clase: p.P.S.Class.ID, Lvl: l.Lvl}
	l.L.Fin = c
	coop := n > 1
	switch r.P.Modo {
	case MMazmorra:
		if !f.Ok {
			coop = false
			break
		}
		l.hecho(Hecho{T: "dungeon", ID: r.P.Ref, N: 1, Dif: r.P.Dif, Reg: r.reg.ID})
		if f.T < 360 {
			suma64(&l.L.St, "dun_rapidas", 1)
		}
		if f.Deaths == 0 {
			suma64(&l.L.St, "dun_sin_muertes", 1)
		}
		r.kXP(l, lv, 60+15*float64(f.Medal))
		r.entrega(l, &rpg.Drops{Gold: r.oro(l, lv, 22+5*float64(f.Medal))}, "final", p.Pos)
	case MArena:
		coop = coop && f.Score >= 5
	case MFosa:
		coop = coop && f.Ok
	case MGremio:
		coop = coop && hizo > 0.05
		if hizo > 0.02 {
			l.hecho(Hecho{T: "guildboss", ID: r.P.Ref, N: 1})
			b := r.J.C.Bosses[r.P.Ref]
			d := r.tira(l, func(pt *rpg.Pity) *rpg.Drops {
				return r.J.G.Kill(r.rng, &rpg.Src{Rule: "gremio", Lvl: l.nivelBotin(lv), Reg: r.region(lv).ID, Class: p.P.S.Class, MF: l.mf(r), Gold: p.P.S.Base[content.Gold], Boss: b.ID, Share: math.Max(0.25, math.Min(1, hizo))}, pt)
			})
			r.entrega(l, d, "jefe", p.Pos)
		}
	default:
		coop = coop && f.Ok
	}
	if coop {
		l.hecho(Hecho{T: "coop", N: 1})
	}
	if l.dxp > 0 {
		r.W.Para(l.U, "xp", l.dxp, l.Lvl, l.XP)
		l.dxp = 0
	}
}

// Asalto devuelve la fracción de vida arrebatada al jefe de gremio y la parte de cada uno.
func (r *Reparto) Asalto() (float64, map[string]float64) {
	m, ok := r.W.Mode.(*sim.ModoJefe)
	if !ok || r.P.Modo != MGremio {
		return 0, nil
	}
	fr := (1 - m.Vida()) / math.Max(1, r.P.Fac)
	tot := 0.0
	for u := range r.L {
		tot += u.P.N.Dmg
	}
	parte := map[string]float64{}
	for u, l := range r.L {
		if tot > 0 {
			parte[l.F.UID] = fr * u.P.N.Dmg / tot
		}
	}
	return fr, parte
}

// Toma cierra el lote pendiente de un jugador para guardarlo y abre otro.
func (r *Reparto) Toma(l *Libro) (*Lote, int) {
	n := &l.U.P.N
	o := &l.n
	if r.P.Modo != MJcj {
		for _, x := range []struct {
			k string
			v int
		}{{"criticos", n.Crits - o.Crits}, {"quiebres", n.Breaks - o.Breaks}, {"esquivas_perfectas", n.Dodges - o.Dodges}} {
			l.hecho(Hecho{T: "stat", ID: x.k, N: int64(x.v)})
		}
		suma64(&l.L.St, "distancia", int64(n.Walk)-int64(o.Walk))
		suma64(&l.L.St, "bloqueos", int64(n.Blocks-o.Blocks+n.Parries-o.Parries))
		suma64(&l.L.St, "curado", int64(n.Healed)-int64(o.Healed))
		suma64(&l.L.St, "dano", int64(n.Dmg)-int64(o.Dmg))
		if n.MaxHit > o.MaxHit {
			if l.L.Mx == nil {
				l.L.Mx = map[string]int64{}
			}
			l.L.Mx["max:golpe"] = int64(n.MaxHit)
		}
	}
	l.Tot.Dano, l.Tot.Tomo, l.Tot.Cura, l.Tot.Caid = math.Round(n.Dmg), math.Round(n.Taken), math.Round(n.Healed), n.Deaths
	l.n = *n
	l.L.Seg = r.W.T - l.t0
	l.t0 = r.W.T
	x := l.L
	x.Vac = x.XP == 0 && x.D.Empty() && len(x.Hs) == 0 && len(x.Mem) == 0 && len(x.Col) == 0 && x.Fin == nil
	l.L = &Lote{}
	l.Urge = false
	l.seq++
	return x, l.seq
}

// Refresca adopta la ficha guardada más reciente y le suma lo que aún está sin guardar.
func (r *Reparto) Refresca(l *Libro, f *Ficha) {
	f.Pie.Leg, f.Pie.Mit, f.Pie.Anc = l.L.Pie[0].sobre(f.Pie.Leg), l.L.Pie[1].sobre(f.Pie.Mit), l.L.Pie[2].sobre(f.Pie.Anc)
	for k, v := range l.L.Mem {
		f.Mem[k] = v
	}
	f.Lim, f.Sec, f.Nick = l.F.Lim, l.F.Sec, l.F.Nick
	l.F = f
	r.Nivela(l, f.Lvl, f.XP)
}

// Nivela ajusta nivel y experiencia a los valores guardados más lo pendiente.
func (r *Reparto) Nivela(l *Libro, lvl int, xp int64) {
	l.Lvl, l.XP, _ = rpg.AddXP(r.J.C, lvl, xp, l.L.XP)
}

// Sale cierra el libro de quien abandona la partida y devuelve su último lote.
func (r *Reparto) Sale(u *sim.Unit) (*Libro, *Lote, int) {
	l := r.L[u]
	if l == nil {
		return nil, nil, 0
	}
	x, seq := r.Toma(l)
	x.Sale, x.Vac = true, false
	delete(r.L, u)
	return l, x, seq
}

// ---- Guardado ----

// Vuelca aplica un lote a la cuenta. Es idempotente: repetir el mismo número de secuencia no tiene efecto.
func (j *Juego) Vuelca(ctx context.Context, uid, run string, h int64, p *Plan, seq int, x *Lote) (*Sinc, *Ficha, error) {
	var f *Ficha
	s, err := j.Op(ctx, uid, p.Modo, "", func(t *Tx) error {
		t.Clave = "p:" + run
		n, err := t.exec(`INSERT INTO fe_vuelco (uid, partida, seq) VALUES ($1, $2, $3) ON CONFLICT (uid, partida) DO UPDATE SET seq = EXCLUDED.seq, at = now() WHERE fe_vuelco.seq < EXCLUDED.seq`, uid, run, seq)
		if err != nil {
			return err
		}
		ch, err := t.heroe(h)
		if _, ok := EsDeJuego(err); ok {
			ch = nil
		} else if err != nil {
			return err
		}
		if n == 1 {
			if err = t.aplica(ch, run, h, p, x); err != nil {
				return err
			}
		}
		if ch != nil && (t.S.Niv || t.hoja[ch.ID]) {
			f, err = t.ficha(ch)
		}
		return err
	})
	return s, f, err
}

func (t *Tx) aplica(ch *rpg.Char, run string, h int64, p *Plan, x *Lote) error {
	for k, v := range x.St {
		t.suma(k, v)
	}
	for k, v := range x.Mx {
		t.maximo(k, v)
	}
	for k, v := range x.Mem {
		t.D.Mem[k] = v
	}
	for k, v := range x.Lim {
		l := t.D.Lim[k]
		if l.P != v.P {
			l = Limite{P: v.P}
		}
		if k == "fosa" {
			l.N = max(l.N, v.N)
		} else {
			l.N += v.N
		}
		t.D.Lim[k] = l
	}
	for _, c := range x.Col {
		if t.coleccion(c[0], c[1]) && strings.HasPrefix(c[0], "s_") {
			t.suma("secretreg:"+c[0][2:], 1)
			t.aviso("secreto", c[1], 0, t.J.C.Secrets[c[1]].Name)
			t.desbloqueos()
		}
	}
	for _, id := range x.Tit {
		if !tiene(t.D.Tit, id) {
			t.D.Tit = append(t.D.Tit, id)
			t.aviso("titulo", id, 0, t.J.C.Titles[id].Name)
		}
	}
	t.D.Pie.Leg, t.D.Pie.Mit, t.D.Pie.Anc = x.Pie[0].sobre(t.D.Pie.Leg), x.Pie[1].sobre(t.D.Pie.Mit), x.Pie[2].sobre(t.D.Pie.Anc)
	d := x.D // copia: si la transacción se repite, el lote original sigue intacto
	d.Items = nil
	for _, it := range x.D.Items {
		c := *it
		d.Items = append(d.Items, &c)
	}
	if err := t.da(&d, p.Modo); err != nil {
		return err
	}
	if err := t.ganaXP(ch, x.XP); err != nil {
		return err
	}
	for _, y := range x.Hs {
		if err := t.hecho(ch, y); err != nil {
			return err
		}
	}
	if x.Seg >= 1 {
		if _, err := t.exec(`UPDATE fe_char SET jugado = jugado + $3 WHERE id = $1 AND uid = $2`, h, t.UID, int64(x.Seg)); err != nil {
			return err
		}
		t.suma("segundos", int64(x.Seg))
	}
	if x.Sale || x.Fin != nil {
		if _, err := t.exec(`DELETE FROM fe_active WHERE uid = $1 AND partida = $2`, t.UID, run); err != nil {
			return err
		}
	}
	if x.Fin == nil || p.Modo == MRegion {
		return nil
	}
	return t.desenlace(run, h, p, x.Fin)
}

// desenlace anota la partida, las mejores marcas y las clasificaciones.
func (t *Tx) desenlace(run string, h int64, p *Plan, c *Cierre) error {
	pts := int64(c.Score)
	m := map[string]any{"c": c.Clase, "l": c.Lvl, "n": c.N}
	nick, uid := t.Nick, t.UID
	marca := func(k string, v int64) bool {
		if v <= t.D.Rec[k] {
			return false
		}
		t.D.Rec[k] = v
		return true
	}
	switch p.Modo {
	case MMazmorra:
		if c.Ok {
			pts = int64(p.Dif)*100000 + max(0, 36000-int64(c.T*10)) // antes la dificultad, después el tiempo
			if marca("maz:"+p.Ref, pts) {
				t.aviso("record", p.Ref, int64(c.T), t.J.C.Dungeons[p.Ref].Name)
			}
			marca(fmt.Sprintf("med:%s:%d", p.Ref, p.Dif), int64(c.Medal))
			m["t"] = math.Round(c.T*10) / 10
			m["d"] = p.Dif
			t.Tras(func() { t.J.Ext.Puntua("maz_"+p.Ref, uid, nick, pts, 0, m) })
		}
	case MArena:
		if c.Score > 0 {
			pts = int64(p.Dif)*1000 + int64(c.Score)
			marca("are:"+p.Ref, pts)
			if c.Score >= 15 {
				t.D.Clr[p.Ref] |= 1 << uint(p.Dif)
			}
			m["d"] = p.Dif
			t.Tras(func() { t.J.Ext.Puntua(p.Ref, uid, nick, pts, 0, m) })
		}
	case MFosa:
		if c.Ok {
			marca("fosa", pts)
			t.Tras(func() { t.J.Ext.Puntua("fosa", uid, nick, pts, int64(c.Lvl), m) })
		}
	default:
		if c.Ok {
			pts = max(0, 36000-int64(c.T*10))
			marca(fmt.Sprintf("jefe:%s:%d", p.Ref, p.Dif), pts)
		}
	}
	return t.anotaPartida(run, p, h, c.Ok, c.Why, c.T, pts, c.N, c)
}
