package sim

import (
	"math"

	"forja/internal/content"
	"forja/internal/mapa"
)

// ModoJefe es un combate contra un jefe: altar de región, secreto, evento, gremio o mundial.
type ModoJefe struct {
	base
	B     *content.Boss
	Lvl   int
	Tipo  string  // altar, secreto, evento, gremio, mundial
	TMax  float64 // límite de tiempo (0 = sin límite)
	HP0   float64 // fracción de vida con la que empieza (jefes de gremio persistentes)
	Boss  *Unit
	wipe  float64
	aviso bool
}

func (m *ModoJefe) Start(w *World) {
	m.t0 = w.T
	w.ArC, w.ArR = w.M.Center, w.M.Radius
	m.Boss = w.SpawnBoss(m.B, m.Lvl+w.Diff.Lvl, w.M.Center, SpawnOpt{Tag: "jefe"})
	for _, u := range m.todos() {
		if m.HP0 > 0 && m.HP0 < 1 {
			u.HP = u.MaxHP * m.HP0
		}
	}
	if m.Tipo == "mundial" {
		w.Respawn, w.RiseCD = true, 8
	}
	if m.TMax > 0 {
		w.Ob("jefe", "Derrota "+m.B.Con("a"), 0, 0, w.T+m.TMax, "jefe")
	} else {
		w.Ob("jefe", "Derrota "+m.B.Con("a"), 0, 0, 0, "jefe")
	}
}

func (m *ModoJefe) todos() []*Unit {
	if len(m.Boss.B.Twins) > 0 {
		return m.Boss.B.Twins
	}
	return []*Unit{m.Boss}
}

// Vida es la fracción de vida que le queda al jefe.
func (m *ModoJefe) Vida() float64 {
	h, x := 0.0, 0.0
	for _, u := range m.todos() {
		if !u.Dead {
			h += u.HP
		}
		x += u.MaxHP
	}
	return h / math.Max(1, x)
}

func (m *ModoJefe) Tick(w *World) {
	if m.cierra(w) {
		return
	}
	if m.TMax > 0 {
		left := m.t0 + m.TMax - w.T
		if left < 60 && !m.aviso {
			m.aviso = true
			w.Banner("Queda un minuto", m.B.Name+" se prepara para marcharse", "aviso")
		}
		if left <= 0 {
			m.acaba(w, Fin{Why: "tiempo", Score: int((1 - m.Vida()) * 1000)}, 1)
			return
		}
	}
	if m.Tipo != "mundial" {
		if w.vencidos() {
			if m.wipe == 0 {
				m.wipe = w.T + 2.5
			} else if w.T > m.wipe {
				m.acaba(w, Fin{Why: "caidos", Score: int((1 - m.Vida()) * 1000)}, 0.5)
			}
		} else {
			m.wipe = 0
		}
	}
}

func (m *ModoJefe) Killed(w *World, u, by *Unit) {
	if u.B == nil || m.fin != nil {
		return
	}
	for _, x := range m.todos() {
		if !x.Dead {
			return
		}
	}
	w.ObDel("jefe")
	w.Banner(m.B.HaCaido(), "Victoria", "victoria")
	md := 1
	d := 0
	for _, p := range w.Players {
		d += p.P.N.Deaths
	}
	if t := w.T - m.Boss.B.T0; t < 150 && d == 0 {
		md = 3
	} else if d <= 1 {
		md = 2
	}
	m.acaba(w, Fin{Ok: true, Why: "victoria", Medal: md, Score: 1000}, 4)
}

func (m *ModoJefe) Interact(*World, *Unit, *Prop) {}

func (m *ModoJefe) Joined(w *World, p *Unit) {
	if m.Boss != nil {
		for _, u := range m.todos() {
			w.Rescale(u, len(w.presentes()))
		}
	}
}

func (m *ModoJefe) Spawn(w *World, p *Unit) V {
	return w.sueltos(p, func() V {
		a := math.Pi/2 + w.rnd(-0.5, 0.5)
		if m.Tipo == "mundial" {
			a = w.rnd(-math.Pi, math.Pi)
		}
		return w.M.Cercano(w.M.Center.Add(mapa.Pol(a, w.M.Radius*0.78)), 0.5, false)
	})
}

func (m *ModoJefe) Info(w *World) []any {
	return []any{"jefe", m.B.ID, m.Tipo, m.Lvl + w.Diff.Lvl, w.Diff.ID}
}

// ---- Arena de oleadas ----

// ModoArena es la supervivencia por oleadas.
type ModoArena struct {
	base
	Reg    *content.Region
	Lvl    int
	Ola    int
	Jefes  []string
	bolsa  *pesos
	quedan int
	next   float64
	estado int // 0 espera, 1 combate
	el     map[*Unit]*eleccion
	wipe   float64
	Max    int
}

func (m *ModoArena) dones() map[*Unit]*eleccion { return m.el }

func (m *ModoArena) Start(w *World) {
	m.t0 = w.T
	m.bolsa = mkPesos(m.Reg.Mobs)
	m.el = map[*Unit]*eleccion{}
	m.next = w.T + 6
	for _, d := range m.Reg.Dungeons {
		m.Jefes = append(m.Jefes, d.Boss)
	}
	m.Jefes = append(m.Jefes, m.Reg.Boss)
	w.ArC, w.ArR = w.M.Center, w.M.Radius
	w.Ob("ola", "Prepárate para la primera oleada", 0, 0, m.next, "ola")
}

func (m *ModoArena) esc(o int) (hp, dmg float64) {
	x := float64(o - 1)
	return math.Pow(1.055, x), math.Pow(1.038, x)
}

func (m *ModoArena) lanza(w *World) {
	m.Ola++
	m.estado = 1
	o := m.Ola
	np := len(w.presentes())
	hp, dmg := m.esc(o)
	lvl := m.Lvl + w.Diff.Lvl + min(12, o/3)
	punto := func() V { return w.libreEn(w.M.Center, w.M.Radius*0.55, w.M.Radius*0.92, 0.8, 6) }
	if o%10 == 0 {
		b := w.C.Bosses[m.Jefes[(o/10-1)%len(m.Jefes)]]
		w.Banner("Oleada "+itoa(o), b.Name, "jefe")
		w.SpawnBoss(b, lvl, w.M.Center, SpawnOpt{HP: 0.42 * hp, Dmg: dmg * 0.9, Tag: "arena", Aggro: true})
		w.Ob("ola", "Oleada "+itoa(o)+": derrota al jefe", 0, 0, 0, "ola")
		return
	}
	n := 4 + min(8, o/2) + np
	if o%5 == 0 {
		n = 4 + np
	}
	w.Banner("Oleada "+itoa(o), "", "ola")
	tipo := m.bolsa.saca(w.Rng)
	for i := 0; i < n; i++ {
		if i%3 == 0 {
			tipo = m.bolsa.saca(w.Rng)
		}
		d := w.C.Mobs[tipo]
		op := SpawnOpt{Tag: "arena", Aggro: true, HP: hp * 0.9, Dmg: dmg, NoLoot: i%2 == 1}
		switch {
		case o%5 == 0 && i == 0:
			op.Champion = true
			op.Elites = w.afijosElite(m.Reg.Elites, 1+w.Diff.Elite/2)
			op.HP *= 0.7
			op.NoLoot = false
		case o >= 3 && i == 0 && !d.Big:
			op.Elites = w.afijosElite(m.Reg.Elites, max(1, w.Diff.Elite))
			op.HP *= 0.7
			op.NoLoot = false
		}
		if len(op.Elites) > 0 {
			op.Name = nombreElite(d, op.Elites)
		}
		p := punto()
		w.ev("hv", p, 0, p)
		w.after(0.25*float64(i), func() { w.SpawnMob(d, lvl, p, op) })
	}
	m.next = w.T + 0.3*float64(n) + 0.5
	w.Ob("ola", "Oleada "+itoa(o), 0, 0, 0, "ola")
}

func (m *ModoArena) vivos(w *World) int {
	n := 0
	for _, u := range w.Units {
		if u.Kind == KMob && !u.Dead && u.Team == TeamMob && u.Tag == "arena" {
			n++
		}
	}
	return n
}

func (m *ModoArena) Tick(w *World) {
	if m.cierra(w) {
		return
	}
	w.venceDones(m.el)
	if w.vencidos() {
		if m.wipe == 0 {
			m.wipe = w.T + 2.5
		} else if w.T > m.wipe {
			m.termina(w, "caidos")
		}
		return
	}
	m.wipe = 0
	if w.Tick%5 != 0 {
		return
	}
	if m.estado == 0 {
		if w.T >= m.next && (len(m.el) == 0 || w.T >= m.next+12) {
			m.lanza(w)
		}
		return
	}
	if w.T < m.next {
		return
	}
	n := m.vivos(w)
	if n != m.quedan {
		m.quedan = n
		w.Ob("ola", "Oleada "+itoa(m.Ola)+" · enemigos restantes", float64(n), 0, 0, "ola")
	}
	if n > 0 {
		return
	}
	// oleada superada
	m.estado = 0
	m.next = w.T + 5
	w.note(Note{K: "oleada", N: float64(m.Ola)})
	for _, p := range w.Players {
		if p.Alive() {
			w.evHeal(p, p, w.healRaw(p, p, p.MaxHP*0.12))
		} else if p.Down {
			w.reviveUnit(p, nil, 0.5)
		} else if p.Dead && !p.P.Gone {
			p.Pos = m.Spawn(w, p)
			w.reviveUnit(p, nil, 0.4)
		}
	}
	if m.Ola%5 == 0 {
		for _, p := range w.Players {
			p.P.Potions++
			p.P.cdDirty = true
		}
		c := "madera"
		if m.Ola%10 == 0 {
			c = "hierro"
		}
		if m.Ola%20 == 0 {
			c = "oro"
		}
		w.cofrePara(c, w.M.Center, 0, m.Lvl+w.Diff.Lvl+m.Ola/3, "arena")
	}
	if m.Max > 0 && m.Ola >= m.Max {
		w.Banner("Arena conquistada", "Has superado las "+itoa(m.Max)+" oleadas", "victoria")
		m.termina(w, "victoria")
		return
	}
	if m.Ola%3 == 0 {
		w.ofreceDones(m.el, 14)
		m.next = w.T + 6
	}
	w.Ob("ola", "Siguiente oleada", 0, 0, m.next, "ola")
}

func (m *ModoArena) termina(w *World, why string) { m.acaba(w, m.desenlace(why), 2) }

// Marca es lo que se lleva quien se retira: las oleadas completas.
func (m *ModoArena) Marca(w *World) (Fin, bool) { return m.marca(w, m.desenlace("retirada")) }

func (m *ModoArena) desenlace(why string) Fin {
	o := m.Ola
	if m.estado == 1 { // la oleada a medias no cuenta
		o--
	}
	md := 0
	switch {
	case o >= 30:
		md = 3
	case o >= 20:
		md = 2
	case o >= 10:
		md = 1
	}
	return Fin{Ok: o > 0, Why: why, Score: max(0, o), Medal: md}
}

func (m *ModoArena) Killed(*World, *Unit, *Unit)   {}
func (m *ModoArena) Interact(*World, *Unit, *Prop) {}
func (m *ModoArena) Joined(w *World, p *Unit)      { p.P.Revives = 1 }
func (m *ModoArena) Sincroniza(w *World, p *Unit) {
	if e := m.el[p]; e != nil {
		w.evDones(p, e)
	}
}

func (m *ModoArena) Spawn(w *World, p *Unit) V {
	return w.sueltos(p, func() V { return w.libreEn(w.M.Center, 0, 3, 0.5, 0) })
}

func (m *ModoArena) Info(w *World) []any {
	return []any{"arena", m.Reg.Arena.ID, m.Reg.ID, m.Lvl + w.Diff.Lvl, w.Diff.ID}
}

func itoa(n int) string {
	if n == 0 {
		return "0"
	}
	s, neg := "", n < 0
	if neg {
		n = -n
	}
	for n > 0 {
		s = string(rune('0'+n%10)) + s
		n /= 10
	}
	if neg {
		s = "-" + s
	}
	return s
}

// ---- La Fosa Infinita ----

// ModoFosa es el descenso sin final: cada piso es más duro y tiene límite de tiempo.
type ModoFosa struct {
	base
	Piso   int
	Lvl    int
	Seed   int64
	prog   float64
	need   float64
	limite float64
	sig    float64
	hecho  bool
	el     map[*Unit]*eleccion
	wipe   float64
	focos  []V
	boss   *Unit
	Ini    int
}

func (m *ModoFosa) dones() map[*Unit]*eleccion { return m.el }

func (m *ModoFosa) Start(w *World) {
	m.t0 = w.T
	m.el = map[*Unit]*eleccion{}
	if m.Piso < 1 {
		m.Piso = 1
	}
	m.Ini = m.Piso
	m.monta(w)
}

// Tema del piso: recorre las ocho regiones.
func (m *ModoFosa) region(w *World) *content.Region {
	return w.C.World.Regions[((m.Piso-1)/3)%len(w.C.World.Regions)]
}

func (m *ModoFosa) monta(w *World) {
	g := m.region(w)
	a := w.C.Abyss
	w.HPMul = math.Pow(a.Per["hp"], float64(m.Piso-1))
	w.DmgMul = math.Pow(a.Per["dmg"], float64(m.Piso-1))
	m.hecho, m.prog, m.sig, m.boss = false, 0, 0, nil
	jefe := m.Piso%a.BossEvery == 0
	lvl := m.Lvl
	bolsa := mkPesos(g.Mobs)
	if m.Piso%2 == 0 { // mezcla con la siguiente región
		o := w.C.World.Regions[(g.Idx+1)%len(w.C.World.Regions)]
		mix := map[string]float64{}
		for k, v := range g.Mobs {
			mix[k] = v
		}
		for k, v := range o.Mobs {
			mix[k] += v * 0.7
		}
		bolsa = mkPesos(mix)
	}
	m.focos = nil
	for _, p := range w.M.POIs {
		if p.K == "foco" {
			m.focos = append(m.focos, p.Pos())
		}
	}
	t := a.Time
	if jefe {
		t += 60
		c := w.M.Center
		w.ArC, w.ArR = c, 11
		all := []*content.Boss{}
		for _, b := range w.C.BossL {
			if b.Kind == "mazmorra" || b.Kind == "region" {
				all = append(all, b)
			}
		}
		b := all[int(uint64(m.Seed+int64(m.Piso)*7919)%uint64(len(all)))]
		m.boss = w.SpawnBoss(b, lvl, c, SpawnOpt{HP: 0.5, Tag: "fosa"})
		w.Banner("Piso "+itoa(m.Piso), b.Name, "jefe")
		m.need = 1
	} else {
		w.Banner("Piso "+itoa(m.Piso), g.Name, "piso")
		m.need = 0
		packs := 5 + min(3, m.Piso/8)
		for i := 0; i < packs; i++ {
			c := m.focos[i%len(m.focos)]
			d := w.C.Mobs[bolsa.saca(w.Rng)]
			n := 3 + w.Rng.Intn(3)
			if len(w.presentes()) <= 1 { // quien baja solo encuentra grupos más pequeños
				n = 2 + w.Rng.Intn(2)
			}
			if d.Big {
				n = 1
			}
			elite := i%3 == 2
			for j := 0; j < n; j++ {
				op := SpawnOpt{Tag: "fosa", NoLoot: j > 1}
				if elite && j == 0 {
					op.Elites = w.afijosElite(g.Elites, 1+min(2, m.Piso/20))
					op.Name = nombreElite(d, op.Elites)
					op.NoLoot = false
				}
				u := w.SpawnMob(d, lvl, w.libreEn(c, 0.5, 5.5, 0.7, 5), op)
				m.need += m.valor(u)
				if j == 0 && n > 2 {
					d = w.C.Mobs[bolsa.saca(w.Rng)]
					if d.Big {
						d = u.Mob
					}
				}
			}
		}
		m.need *= 0.88
	}
	m.limite = w.T + t
	m.obj(w)
}

func (m *ModoFosa) valor(u *Unit) float64 {
	v := 1.0
	if u.Mob.Big {
		v = 2.5
	}
	if len(u.Elites) > 0 || u.Champion {
		v = 4
	}
	return v
}

func (m *ModoFosa) obj(w *World) {
	if m.hecho {
		w.Ob("piso", "Baja por la escalera", 0, 0, 0, "fosa")
		return
	}
	txt := "Piso " + itoa(m.Piso) + ": purga la fosa"
	if m.boss != nil {
		txt = "Piso " + itoa(m.Piso) + ": derrota al guardián"
	}
	w.Ob("piso", txt, math.Floor(math.Min(1, m.prog/m.need)*100), 100, m.limite, "fosa")
}

func (m *ModoFosa) Tick(w *World) {
	if m.cierra(w) {
		return
	}
	w.venceDones(m.el)
	if m.sig > 0 {
		if w.T >= m.sig {
			m.Piso++
			g := m.region(w)
			for _, p := range w.Players { // lo que se arrastraba del piso anterior se queda arriba
				if p.Down || p.Dead && !p.P.Gone {
					w.reviveUnit(p, nil, 0.5)
				}
			}
			w.SwapMap(mapa.Cueva(g.ID, m.Seed+int64(m.Piso)*104729))
			w.MapVer++
			for _, p := range w.Players {
				w.Teleporta(p, m.Spawn(w, p))
				w.setEff(p, p, w.C.Statuses["invulnerable"], 3, 1)
			}
			m.monta(w)
		}
		return
	}
	if w.vencidos() {
		if m.wipe == 0 {
			m.wipe = w.T + 2.5
		} else if w.T > m.wipe {
			m.termina(w, "caidos")
		}
		return
	}
	m.wipe = 0
	if !m.hecho && w.T >= m.limite {
		m.termina(w, "tiempo")
	}
}

func (m *ModoFosa) termina(w *World, why string) { m.acaba(w, m.desenlace(why), 2) }

// Marca es lo que se lleva quien se retira: el último piso superado.
func (m *ModoFosa) Marca(w *World) (Fin, bool) { return m.marca(w, m.desenlace("retirada")) }

func (m *ModoFosa) desenlace(why string) Fin {
	n := m.Piso
	if !m.hecho {
		n--
	}
	if n < m.Ini {
		n = 0 // ni un piso completado en este descenso
	}
	return Fin{Ok: n > 0, Why: why, Score: n, Medal: min(3, n/10)}
}

func (m *ModoFosa) Killed(w *World, u, by *Unit) {
	if m.hecho || u.Kind != KMob || u.Tag != "fosa" || u.Revived {
		return
	}
	if m.boss != nil {
		if u.B == nil {
			return
		}
		for _, x := range u.B.Twins {
			if !x.Dead {
				return
			}
		}
		m.prog = 1
	} else if !u.Mob.Sub {
		m.prog += m.valor(u)
	}
	if m.prog >= m.need-1e-9 {
		m.supera(w, u.Pos)
	}
	m.obj(w)
}

func (m *ModoFosa) supera(w *World, at V) {
	m.hecho = true
	w.note(Note{K: "piso", N: float64(m.Piso)})
	w.Banner("Piso "+itoa(m.Piso)+" superado", "La escalera se abre", "victoria")
	for _, p := range w.Players {
		if p.Down {
			w.reviveUnit(p, nil, 0.5)
		}
	}
	if m.Piso%w.C.Abyss.ChestEvery == 0 {
		w.cofrePara([]string{"hierro", "oro", "oro"}[min(2, m.Piso/20)], at, 0, min(110, m.Lvl+m.Piso/2), "fosa")
	}
	if m.Piso%2 == 0 {
		w.ofreceDones(m.el, 25)
	}
	p := w.M.Cercano(at, 1.2, false)
	w.AddProp(&Prop{K: "escalera", Name: "Escalera", P: p, R: 1.2, Hold: 1.0})
	w.AddProp(&Prop{K: "salida", Name: "Abandonar la fosa", P: w.libreEn(p, 4, 6, 1, 0), R: 1.0, Hold: 2.0})
}

func (m *ModoFosa) Interact(w *World, p *Unit, pr *Prop) {
	if m.sig > 0 || m.fin != nil {
		return
	}
	switch pr.K {
	case "escalera":
		m.sig = w.T + 1.2
		w.evAll("am", "negro", 1.0, 1.0)
	case "salida":
		m.termina(w, "victoria")
	}
}

func (m *ModoFosa) Joined(w *World, p *Unit) { p.P.Revives = 1 }

func (m *ModoFosa) Sincroniza(w *World, p *Unit) {
	if e := m.el[p]; e != nil {
		w.evDones(p, e)
	}
}

func (m *ModoFosa) Spawn(w *World, p *Unit) V {
	return w.sueltos(p, func() V { return w.libreEn(w.M.Start, 0, 2.4, 0.5, 0) })
}

func (m *ModoFosa) Info(w *World) []any {
	return []any{"fosa", "fosa", m.region(w).ID, m.Lvl, 0, m.Piso}
}
