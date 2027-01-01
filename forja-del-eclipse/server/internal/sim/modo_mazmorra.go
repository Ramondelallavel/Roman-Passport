package sim

import (
	"math"

	"forja/internal/content"
	"forja/internal/mapa"
)

// sala es el estado de una sala de mazmorra.
type sala struct {
	est    int // 0 cerrada, 1 preparada, 2 en combate, 3 limpia
	ola    int
	olas   int
	t0     float64
	us     []*Unit
	props  []*Prop
	zonas  []*Zone
	puntos []V
	next   float64
	next2  float64
	falta  int // objetos de mecánica pendientes para abrir
	duelo  *Unit
	extra  bool
}

// ModoMazmorra recorre las salas hasta el jefe. Cada mazmorra tiene su propia mecánica («gim»).
type ModoMazmorra struct {
	base
	D       *content.Dungeon
	R       *content.Region
	Lvl     int
	s       []*sala
	jefe    int // índice de la sala del jefe
	bolsa   *pesos
	Boss    *Unit
	llaves  int
	wipe    float64
	sinVida float64
	marea   float64
	mareaOn bool
	entrada float64
	cofres  int
}

func (m *ModoMazmorra) lvl(w *World) int { return m.Lvl + w.Diff.Lvl }

func (m *ModoMazmorra) Start(w *World) {
	m.t0 = w.T
	m.jefe = m.D.Rooms
	m.bolsa = mkPesos(m.D.Mobs)
	for i := range w.M.Salas {
		k := w.M.Salas[i].Kind
		s := &sala{}
		switch k {
		case "combate":
			s.olas = 2
			if m.D.Gim == "manada" {
				s.olas = 3
			}
			if w.Diff.ID >= 3 {
				s.olas++
			}
		case "elite":
			s.olas = 1 + w.Diff.ID/3
		}
		m.s = append(m.s, s)
		if m.D.Gim == "mareas" && k != "inicio" && k != "tesoro" {
			m.plataformas(w, i)
		}
	}
	m.s[0].est = 3
	for i, d := range w.M.Doors {
		if d.A == 0 || d.B == 0 {
			continue
		}
		w.M.PonPuerta(i, true)
	}
	for i, d := range w.M.Doors {
		if d.Kind != "muro" {
			continue
		}
		c := centroPuerta(d)
		a := w.M.Salas[min(d.A, d.B)].Centro()
		q := c.Add(a.Sub(c).Norm().Mul(1.4))
		if m.D.Gim == "explosivos" {
			w.AddProp(&Prop{K: "grieta", Name: "Muro agrietado: vuélalo", P: c, R: 0.1, Hold: 99, N: i})
		} else {
			w.AddProp(&Prop{K: "muro", Name: "Muro agrietado", P: q, R: 1.0, Hold: 2.0, N: i})
		}
	}
	m.prepara(w, 1)
	m.marea = w.T + 26
	w.Banner(m.D.Name, m.D.Desc, "mazmorra")
	m.obj(w)
}

func centroPuerta(d *mapa.Puerta) V {
	return V{X: float64(d.X) + float64(d.W)/2, Y: float64(d.Y) + float64(d.H)/2}
}

func (m *ModoMazmorra) plataformas(w *World, i int) {
	s := w.M.Salas[i]
	n := 3
	if s.Kind == "jefe" {
		n = 5
	}
	c := s.Centro()
	a0 := w.rnd(0, 6.283)
	for k := 0; k < n; k++ {
		r := math.Min(float64(s.W), float64(s.H)) * 0.3
		p := w.M.Cercano(c.Add(mapa.Pol(a0+float64(k)*2*math.Pi/float64(n), r)), 1, false)
		m.s2(i).puntos = append(m.s2(i).puntos, p)
		for y := int(p.Y) - 2; y <= int(p.Y)+2; y++ {
			for x := int(p.X) - 2; x <= int(p.X)+2; x++ {
				if math.Hypot(float64(x)+0.5-p.X, float64(y)+0.5-p.Y) < 2.2 && !w.M.Bloq(x, y, false) {
					w.M.Set(x, y, mapa.Alto)
				}
			}
		}
	}
}

func (m *ModoMazmorra) s2(i int) *sala {
	for len(m.s) <= i {
		m.s = append(m.s, &sala{})
	}
	return m.s[i]
}

func (m *ModoMazmorra) obj(w *World) {
	c := 0
	for i := 1; i < m.jefe; i++ {
		if m.s[i].est == 3 {
			c++
		}
	}
	if m.s[m.jefe].est >= 2 {
		w.Ob("maz", "Derrota "+w.C.Bosses[m.D.Boss].Con("a"), 0, 0, 0, "jefe")
		w.ObDel("llave")
		return
	}
	w.Ob("maz", "Salas superadas", float64(c), float64(m.jefe-1), 0, "mazmorra")
	if m.usaLlaves() {
		w.Ob("llave", "Llaves del sello", float64(m.llaves), 2, 0, "llave")
	}
}

func (m *ModoMazmorra) usaLlaves() bool { return m.D.Gim == "llaves" }

// hueco busca sitio libre en una sala.
func (m *ModoMazmorra) hueco(w *World, i int, rad, lejos float64) V {
	s := w.M.Salas[i]
	for t := 0; t < 80; t++ {
		p := V{X: float64(s.X) + w.rnd(2, float64(s.W)-2), Y: float64(s.Y) + w.rnd(2, float64(s.H)-2)}
		if w.M.Libre(p, rad, false) && (lejos <= 0 || t > 55 || len(w.PlayersNear(p, lejos)) == 0) {
			return p
		}
	}
	return w.M.Cercano(s.Centro(), rad, false)
}

func (m *ModoMazmorra) crea(w *World, i int, d *content.Mob, o SpawnOpt, lejos float64) *Unit {
	o.Tag, o.Room = "sala", i
	u := w.SpawnMob(d, m.lvl(w), m.hueco(w, i, math.Max(0.5, d.R*0.9), lejos), o)
	m.s[i].us = append(m.s[i].us, u)
	return u
}

// prepara coloca a los enemigos de una sala antes de que se abra su puerta.
func (m *ModoMazmorra) prepara(w *World, i int) {
	s := m.s[i]
	if s.est != 0 {
		return
	}
	s.est = 1
	k := w.M.Salas[i].Kind
	switch k {
	case "jefe":
		c := w.M.Salas[i].Centro()
		w.ArC, w.ArR = c, w.M.Radius
		m.Boss = w.SpawnBoss(w.C.Bosses[m.D.Boss], m.lvl(w), c, SpawnOpt{Tag: "jefe", Room: i})
		return
	case "tesoro":
		m.tesoro(w, i)
		return
	}
	m.ola(w, i, false)
	m.gimPrepara(w, i)
}

func (m *ModoMazmorra) tesoro(w *World, i int) {
	c := w.M.Cercano(w.M.Salas[i].Centro(), 0.8, false)
	k := []string{"madera", "hierro", "hierro", "oro", "oro"}[w.Diff.ID]
	if w.chance(0.22) {
		u := w.SpawnMob(w.C.Mobs["m_mimico"], m.lvl(w), c, SpawnOpt{Tag: "sala", Room: i, HP: 1.6})
		m.s[i].us = append(m.s[i].us, u)
	} else {
		w.AddProp(&Prop{K: "cofre", Name: w.C.Chests[k].Name, P: c, R: 0.8, Hold: 0.7, Key: k, N: i, Lvl: m.lvl(w)})
		if w.chance(0.25 + 0.1*float64(w.Diff.ID)) {
			w.AddProp(&Prop{K: "cofre", Name: w.C.Chests["madera"].Name, P: w.libreEn(c, 2, 4, 0.8, 0), R: 0.8, Hold: 0.7, Key: "madera", N: i, Lvl: m.lvl(w)})
		}
		if w.Diff.ID >= 1 {
			d := w.C.Mobs[m.bolsa.saca(w.Rng)]
			es := w.afijosElite(m.R.Elites, max(1, w.Diff.Elite))
			m.crea(w, i, d, SpawnOpt{Elites: es, Name: nombreElite(d, es)}, 0)
		}
	}
	m.s[i].est = 3
}

// ola lanza la siguiente oleada de una sala.
func (m *ModoMazmorra) ola(w *World, i int, encima bool) {
	s := m.s[i]
	s.ola++
	np := len(w.presentes())
	k := w.M.Salas[i].Kind
	n := 4 + np/2 + min(2, i/3)
	lejos := 0.0
	if encima {
		lejos = 4
	}
	op := SpawnOpt{Aggro: encima}
	pon := func(d *content.Mob, o SpawnOpt) *Unit {
		u := m.crea(w, i, d, o, lejos)
		if encima {
			w.ev("hv", u.Pos, u.ID, u.Pos)
		}
		return u
	}
	if k == "elite" {
		d := w.C.Mobs[m.bolsa.saca(w.Rng)]
		es := w.afijosElite(m.R.Elites, max(1, w.Diff.Elite))
		o := op
		o.Elites, o.Name = es, nombreElite(d, es)
		if m.D.Gim == "duelos" || w.Diff.ID >= 2 && s.ola == 1 {
			o.Champion = true
			o.Name = "Campeón: " + o.Name
		}
		u := pon(d, o)
		if m.D.Gim == "duelos" {
			s.duelo = u
			return // duelo de honor: sin séquito
		}
		n = 2 + np
	}
	d := w.C.Mobs[m.bolsa.saca(w.Rng)]
	grandes := 0
	for j := 0; j < n; j++ {
		if j%2 == 0 {
			d = w.C.Mobs[m.bolsa.saca(w.Rng)]
		}
		if d.Big {
			if grandes++; grandes > 1 {
				d = w.C.Mobs[m.bolsa.saca(w.Rng)]
			}
		}
		o := op
		o.NoLoot = j > 3
		if k == "combate" && j == 0 && w.Diff.Elite > 0 && w.chance(0.3+0.1*float64(w.Diff.ID)) {
			o.Elites = w.afijosElite(m.R.Elites, w.Diff.Elite)
			o.Name = nombreElite(d, o.Elites)
		}
		if m.D.Gim == "manada" && k == "combate" && s.ola == s.olas && j == 0 {
			o.Champion, o.Name = true, "Alfa: "+d.Name
		}
		pon(d, o)
	}
}

func (m *ModoMazmorra) vivos(i int) int {
	n := 0
	for _, u := range m.s[i].us {
		if !u.Dead && (!u.Mob.Sub || u.Mob.ID == "m_pira") {
			n++
		}
	}
	return n
}

func (m *ModoMazmorra) Tick(w *World) {
	if m.cierra(w) {
		return
	}
	if w.vencidos() {
		if m.wipe == 0 {
			m.wipe = w.T + 2.5
		} else if w.T > m.wipe {
			m.acaba(w, Fin{Why: "caidos"}, 0.5)
		}
		return
	}
	m.wipe = 0
	if m.D.Gim == "mareas" {
		m.mareas(w)
	}
	for i := range m.s {
		if m.s[i].est == 2 && i != m.jefe {
			m.gimTick(w, i)
		}
	}
	if m.s[m.jefe].est == 2 {
		m.jefeTick(w)
	}
	if w.Tick%5 != 0 {
		return
	}
	for i := 1; i < len(m.s); i++ {
		s := m.s[i]
		switch s.est {
		case 1:
			r := w.M.Salas[i]
			for _, p := range w.alivePlayers() {
				if r.Dentro(p.Pos, 1.2) {
					m.activa(w, i)
					break
				}
			}
		case 2:
			if i != m.jefe && w.T-s.t0 > 6 { // si solo quedan emboscados, salen a por el grupo
				n, h := m.vivos(i), 0
				for _, u := range s.us {
					if !u.Dead && u.Hidden {
						h++
					}
				}
				if h > 0 && h == n {
					for _, u := range s.us {
						if !u.Dead && u.Hidden {
							w.reveal(u)
							if t := w.nearest(u, u.Pos, 40, nil); t != nil {
								u.AI.Tgt, u.AI.State = t, aiChase
							}
						}
					}
				}
			}
			if i != m.jefe && w.Tick%60 == 0 {
				m.rescata(w, i)
			}
			if i != m.jefe && m.vivos(i) == 0 {
				if s.ola < s.olas {
					m.ola(w, i, true)
				} else if s.falta <= 0 {
					m.limpia(w, i)
				}
			}
		}
	}
	// respawn de quien agotó el tiempo de caído pero el grupo ha limpiado la sala
	for _, p := range w.Players {
		if p.Dead && !p.P.Gone && m.enCalma(w) {
			p.Pos = m.Spawn(w, p)
			w.reviveUnit(p, nil, 0.5)
			w.Teleporta(p, p.Pos)
		}
	}
}

// rescata devuelve a la sala a los enemigos que hayan acabado en un lugar sin acceso.
func (m *ModoMazmorra) rescata(w *World, i int) {
	r := w.M.Salas[i]
	c := r.Centro()
	for _, u := range m.s[i].us {
		if !u.Dead && u.Forced == nil && !r.Dentro(u.Pos, 1) && !w.alcanza(u, w.M.Cercano(c, 0.6, false)) {
			w.reubica(u, c, 4)
		}
	}
}

// reubica recoloca a un enemigo cerca de un punto.
func (w *World) reubica(u *Unit, c V, r float64) {
	w.cancelAct(u, true)
	u.Forced = nil
	u.Pos = w.libreEn(c, 0, r, u.R, 0)
	w.ev("hv", u.Pos, u.ID, u.Pos)
}

func (m *ModoMazmorra) enCalma(w *World) bool {
	for i := range m.s {
		if m.s[i].est == 2 {
			return false
		}
	}
	return true
}

func (m *ModoMazmorra) activa(w *World, i int) {
	s := m.s[i]
	s.est, s.t0 = 2, w.T
	w.evAll("sala", i, 1)
	if i == m.jefe {
		m.entrada = w.T + 4
		m.obj(w)
		return
	}
	for _, u := range s.us {
		if !u.Dead && u.AI.Tgt == nil && u.Mob.MS > 0 {
			if t := w.nearest(u, u.Pos, 40, nil); t != nil && w.chance(0.8) {
				u.AI.Tgt, u.AI.State = t, aiChase
			}
		}
	}
	m.gimActiva(w, i)
}

// limpia da una sala por superada y abre el camino.
func (m *ModoMazmorra) limpia(w *World, i int) {
	s := m.s[i]
	s.est = 3
	for _, z := range s.zonas {
		w.quitaZona(z)
	}
	for _, p := range s.props {
		if p.On && p.K != "llave" {
			w.SetProp(p, 1, false)
		}
	}
	for _, u := range s.us {
		if !u.Dead {
			w.Remove(u, "fin")
		}
	}
	w.ObDel("gim")
	w.Amb("oscuro", 0, 1)
	w.evAll("sala", i, 2)
	w.note(Note{K: "sala", ID: m.D.ID, N: float64(i)})
	for _, p := range w.Players {
		if p.Down {
			w.reviveUnit(p, nil, 0.4)
		}
	}
	k := w.M.Salas[i].Kind
	c := w.M.Cercano(w.M.Salas[i].Centro(), 0.8, false)
	if k == "elite" {
		w.AddProp(&Prop{K: "cofre", Name: w.C.Chests["madera"].Name, P: w.libreEn(c, 1.5, 4, 0.8, 0), R: 0.8, Hold: 0.7, Key: "madera", N: 200 + i, Lvl: m.lvl(w)})
		if m.usaLlaves() {
			w.AddProp(&Prop{K: "llave", Name: "Llave del sello", P: c, R: 1.2, N: i})
			w.Banner("Una llave del sello", "Recógela para abrir la cámara del jefe", "llave")
		}
	}
	if s.extra {
		w.AddProp(&Prop{K: "cofre", Name: w.C.Chests["oro"].Name, P: c, R: 0.8, Hold: 0.7, Key: "oro", N: 300 + i, Lvl: m.lvl(w)})
	}
	for _, j := range w.M.Salas[i].Doors {
		d := w.M.Doors[j]
		o := d.A + d.B - i
		if o < i && o < m.jefe || d.Kind == "muro" {
			continue
		}
		if d.Kind == "sello" && m.usaLlaves() && m.llaves < 2 {
			continue
		}
		m.abre(w, j)
	}
	m.obj(w)
}

func (m *ModoMazmorra) abre(w *World, j int) {
	d := w.M.Doors[j]
	m.prepara(w, max(d.A, d.B))
	w.Puerta(j, false)
	if d.Kind == "sello" {
		w.Banner("El sello se ha roto", w.C.Bosses[m.D.Boss].Name+map[bool]string{true: " te esperan", false: " te espera"}[w.C.Bosses[m.D.Boss].Plural()], "jefe")
	}
}

func (m *ModoMazmorra) jefeTick(w *World) {
	r := w.M.Salas[m.jefe]
	pj := -1
	for _, j := range r.Doors {
		if w.M.Doors[j].Kind == "sello" {
			pj = j
		}
	}
	if m.Boss.B.Engaged && m.entrada > 0 && w.T >= m.entrada {
		m.entrada = 0
		if pj >= 0 {
			w.Puerta(pj, true)
		}
	}
	if m.Boss.B.Engaged && m.entrada == 0 && pj >= 0 && w.M.Doors[pj].Closed && w.Tick%5 == 0 { // con la sala sellada nadie se queda fuera
		for _, p := range w.Players {
			if !p.P.Gone && !p.Dead && !r.Dentro(p.Pos, 0) {
				w.Teleporta(p, w.libreEn(w.ArC.Add(centroPuerta(w.M.Doors[pj]).Sub(w.ArC).Norm().Mul(w.ArR*0.7)), 0, 2, 0.5, 0))
			}
		}
		for _, u := range w.Units {
			if u.Kind == KMob && !u.Dead && u.Forced == nil && (u.B != nil || u.Room == m.jefe) && !r.Dentro(u.Pos, 0) {
				w.reubica(u, w.ArC, w.ArR*0.6)
			}
		}
	}
	dentro := 0
	for _, p := range w.alivePlayers() {
		if r.Dentro(p.Pos, -1) {
			dentro++
		}
	}
	if m.Boss.B.Engaged && !m.Boss.Dead && dentro == 0 {
		if m.sinVida == 0 {
			m.sinVida = w.T + 6
		} else if w.T > m.sinVida { // el jefe se recompone si no queda nadie en pie en la sala
			m.sinVida = 0
			for _, u := range m.gemelos() {
				if !u.Dead {
					w.ResetBoss(u)
				}
			}
			if pj >= 0 {
				w.Puerta(pj, false)
			}
			m.entrada = 1e9
		}
	} else {
		m.sinVida = 0
	}
	if m.entrada > 1e8 && m.Boss.B.Engaged {
		m.entrada = w.T + 4
	}
}

func (m *ModoMazmorra) gemelos() []*Unit {
	if len(m.Boss.B.Twins) > 0 {
		return m.Boss.B.Twins
	}
	return []*Unit{m.Boss}
}

func (m *ModoMazmorra) Killed(w *World, u, by *Unit) {
	if u.Kind != KMob {
		return
	}
	if u.Mob.ID == "m_barril" && m.D.Gim == "explosivos" {
		at := u.Pos
		w.after(0.4, func() { m.explota(w, at) })
	}
	if u.B != nil && m.fin == nil && m.Boss != nil {
		for _, x := range m.gemelos() {
			if !x.Dead {
				return
			}
		}
		m.victoria(w)
		return
	}
	i := u.Room
	if i <= 0 || i >= len(m.s) || i == m.jefe {
		return
	}
	s := m.s[i]
	if m.D.Gim == "manada" && u.Champion { // sin su alfa, la manada se quiebra
		for _, x := range s.us {
			if !x.Dead && x != u {
				w.apply(w.env(u.Lvl), x, w.C.Statuses["miedo"], 3, 1)
				w.apply(w.env(u.Lvl), x, w.C.Statuses["vulnerable"], 9, 1)
			}
		}
		w.evAll("msg", "La manada ha perdido a su alfa", "bueno")
	}
	if s.duelo == u && w.T-s.t0 < 45 {
		s.extra = true
		w.Banner("Duelo perfecto", "Aparece un cofre de oro", "victoria")
	}
	if m.D.Gim == "reanimar" && !u.Mob.Sub && !u.Revived && len(u.Elites) == 0 && s.est == 2 {
		for _, x := range s.us {
			if x.Mob.ID == "m_pira" && !x.Dead {
				d, p, lvl := u.Mob, u.Pos, u.Lvl
				w.ev("rv", p, p, u.ID, 4.0)
				w.after(4, func() {
					if !x.Dead && s.est == 2 {
						r := w.SpawnMob(d, lvl, p, SpawnOpt{HP: 0.5, NoLoot: true, Aggro: true, Tag: "sala", Room: i})
						r.XPMul = 0
						s.us = append(s.us, r)
					}
				})
				break
			}
		}
	}
}

func (m *ModoMazmorra) explota(w *World, p V) {
	for i, d := range w.M.Doors {
		if d.Kind == "muro" && d.Closed && centroPuerta(d).Dist(p) < 6.5 {
			m.derriba(w, i)
		}
	}
}

func (m *ModoMazmorra) derriba(w *World, i int) {
	for _, pr := range w.Props {
		if (pr.K == "muro" || pr.K == "grieta") && pr.N == i {
			w.SetProp(pr, 1, false)
		}
	}
	m.abre(w, i)
	w.Banner("Pasaje secreto", "Has abierto una cámara oculta", "secreto")
	w.note(Note{K: "oculta", ID: m.D.ID})
}

func (m *ModoMazmorra) victoria(w *World) {
	c := w.M.Salas[m.jefe].Centro()
	for _, j := range w.M.Salas[m.jefe].Doors {
		w.Puerta(j, false)
	}
	w.ObDel("maz")
	k := []string{"hierro", "hierro", "oro", "oro", "oro"}[w.Diff.ID]
	t := w.T - m.t0
	par := 55*float64(m.jefe) + 170
	d := 0
	for _, p := range w.Players {
		d += p.P.N.Deaths
	}
	md := 1
	if t < par && d == 0 {
		md = 3
	} else if t < par*1.35 && d <= 1+len(w.Players)/2 {
		md = 2
	}
	if md == 3 {
		k = "oro"
	}
	w.cofrePara(k, c, 0, m.lvl(w), "mazmorra")
	w.Banner(w.C.Bosses[m.D.Boss].HaCaido(), "Mazmorra completada", "victoria")
	m.acaba(w, Fin{Ok: true, Why: "victoria", Medal: md, Score: int(t)}, 5)
}

func (m *ModoMazmorra) Interact(w *World, p *Unit, pr *Prop) {
	switch pr.K {
	case "cofre":
		w.SetProp(pr, 1, false)
		m.cofres++
		w.cofrePara(pr.Key, pr.P, 0, pr.Lvl, "mazmorra")
	case "muro":
		m.derriba(w, pr.N)
	case "llave":
		w.SetProp(pr, 1, false)
		m.llaves++
		w.note(Note{K: "llave", P: p})
		m.obj(w)
		if m.llaves >= 2 {
			for j, d := range w.M.Doors {
				if d.Kind == "sello" && d.Closed && m.s[m.jefe-1].est == 3 {
					m.abre(w, j)
				}
			}
		}
	default:
		m.gimUsa(w, p, pr)
	}
}

func (m *ModoMazmorra) Joined(w *World, p *Unit) {}

func (m *ModoMazmorra) Sincroniza(w *World, u *Unit) {
	for i, s := range m.s {
		if s.est >= 2 {
			w.evTo(u, "sala", i, s.est-1)
		}
	}
}

// Spawn: la entrada o la última sala superada.
func (m *ModoMazmorra) Spawn(w *World, p *Unit) V {
	c := w.M.Start
	if len(m.s) > 0 {
		for i := 0; i < m.jefe; i++ {
			if m.s[i].est == 3 {
				c = w.M.Salas[i].Centro()
			}
		}
	}
	c = w.M.Cercano(c, 0.6, false)
	return w.sueltos(p, func() V { return w.libreEn(c, 0.3, 2.8, 0.5, 0) })
}

func (m *ModoMazmorra) Info(w *World) []any {
	return []any{"mazmorra", m.D.ID, m.R.ID, m.lvl(w), w.Diff.ID}
}

// ---- Mecánicas propias de cada mazmorra ----

func (m *ModoMazmorra) obj3(w *World, i int, k, name string, n int, hold, r float64) {
	for j := 0; j < n; j++ {
		p := w.AddProp(&Prop{K: k, Name: name, P: m.hueco(w, i, 1.0, 0), R: r, Hold: hold, N: j, Room: i})
		m.s[i].props = append(m.s[i].props, p)
	}
}

func (m *ModoMazmorra) gimPrepara(w *World, i int) {
	s := m.s[i]
	combate := w.M.Salas[i].Kind == "combate"
	switch m.D.Gim {
	case "huevos":
		if combate {
			for j := 0; j < 3+len(w.presentes()); j++ {
				m.crea(w, i, w.C.Mobs["m_huevo"], SpawnOpt{NoLoot: true}, 0)
			}
		}
	case "explosivos":
		for j := 0; j < 3; j++ {
			m.crea(w, i, w.C.Mobs["m_barril"], SpawnOpt{NoLoot: true}, 0)
		}
		for _, dj := range w.M.Salas[i].Doors { // siempre hay un barril junto al muro
			if d := w.M.Doors[dj]; d.Kind == "muro" {
				c := centroPuerta(d)
				q := w.M.Cercano(c.Add(w.M.Salas[i].Centro().Sub(c).Norm().Mul(2.4)), 0.5, false)
				u := w.SpawnMob(w.C.Mobs["m_barril"], m.lvl(w), q, SpawnOpt{NoLoot: true, Tag: "sala", Room: i})
				s.us = append(s.us, u)
			}
		}
	case "valvulas":
		if combate {
			m.obj3(w, i, "valvula", "Válvula de vapor", 2, 1.5, 0.8) // cabe entre dos chorros también a solas
			s.falta = 2
		}
	case "trampas":
		n := 6 + w.Diff.ID
		for j := 0; j < n; j++ {
			p := m.hueco(w, i, 1.2, 0)
			s.puntos = append(s.puntos, p)
			s.props = append(s.props, w.AddProp(&Prop{K: "trampa", Name: "", P: p, R: 0.01, Hold: 99, N: j, Room: i}))
		}
		m.obj3(w, i, "palanca", "Palanca de las trampas", 1, 1.2, 0.8)
	case "veneno":
		if combate {
			m.obj3(w, i, "respiradero", "Respiradero tóxico", 3, 1.4, 0.9)
			s.falta = 3
		}
	case "rituales":
		if combate {
			m.obj3(w, i, "vela", "Vela ritual", 3, 1.0, 0.8)
			s.falta = 3
		}
	case "hielo":
		m.obj3(w, i, "brasero", "Brasero", 2, 0.8, 1.0)
	case "reanimar":
		if combate {
			m.crea(w, i, w.C.Mobs["m_pira"], SpawnOpt{NoLoot: true}, 0)
		}
	case "oscuridad":
		m.obj3(w, i, "lampara", "Lámpara apagada", 2, 0.9, 0.9)
	case "alineacion":
		if !combate {
			m.obj3(w, i, "astro", "Esfera celeste", 3, 0, 1.0)
			for j, p := range s.props {
				p.Key = itoa(w.Rng.Intn(4)) // orientación que pide la constelación
				p.St = (int(p.Key[0]-'0') + 1 + w.Rng.Intn(3)) % 4
				w.SetProp(p, p.St, true)
				_ = j
			}
			s.falta = 3
		}
	}
}

func (m *ModoMazmorra) gimActiva(w *World, i int) {
	s := m.s[i]
	s.next, s.next2 = w.T+4, w.T+8
	switch m.D.Gim {
	case "veneno":
		for _, p := range s.props {
			if p.On {
				s.zonas = append(s.zonas, w.zonaEntorno(p.P, 3.2, 0.3, 600, content.Nat, []content.StApply{{St: w.C.Statuses["veneno"], Dur: 2, P: 1, N: 1}}, m.lvl(w)))
			}
		}
	case "oscuridad":
		w.Amb("oscuro", 1, 1.5)
	case "rituales":
		if s.falta > 0 {
			s.next2 = w.T + 45
		}
	}
	m.gimOb(w, i)
}

func (m *ModoMazmorra) gimOb(w *World, i int) {
	s := m.s[i]
	c := func(tot int) float64 { return float64(tot - s.falta) }
	switch m.D.Gim {
	case "valvulas":
		if s.falta > 0 {
			w.Ob("gim", "Cierra las válvulas", c(2), 2, 0, "mecanica")
			return
		}
	case "veneno":
		if s.falta > 0 {
			w.Ob("gim", "Sella los respiraderos", c(3), 3, 0, "mecanica")
			return
		}
	case "rituales":
		if s.falta > 0 {
			w.Ob("gim", "Apaga las velas del ritual", c(3), 3, s.next2, "mecanica")
			return
		}
	case "alineacion":
		if s.falta > 0 {
			w.Ob("gim", "Alinea las esferas con su constelación", c(3), 3, 0, "mecanica")
			return
		}
	case "reanimar":
		for _, u := range s.us {
			if u.Mob.ID == "m_pira" && !u.Dead {
				w.Ob("gim", "Destruye la Pira de Almas", 0, 0, 0, "mecanica")
				return
			}
		}
	case "duelos":
		if s.duelo != nil && !s.duelo.Dead {
			w.Ob("gim", "Duelo de honor: véncelo a tiempo", 0, 0, s.t0+45, "mecanica")
			return
		}
	case "oscuridad":
		n := 0
		for _, p := range s.props {
			if p.K == "lampara" && p.St == 1 {
				n++
			}
		}
		if n < 2 {
			w.Ob("gim", "Enciende las lámparas", float64(n), 2, 0, "mecanica")
			return
		}
	}
	w.ObDel("gim")
}

func (m *ModoMazmorra) gimTick(w *World, i int) {
	s := m.s[i]
	r := w.M.Salas[i]
	vapor := w.Diff.Spd
	switch m.D.Gim {
	case "valvulas":
		if s.falta > 0 && w.T >= s.next {
			s.next = w.T + 3.4/vapor
			for k := 0; k < 2+w.Diff.ID/2+len(w.presentes())/2; k++ {
				p := m.hueco(w, i, 0.5, 0)
				if k == 0 {
					if ps := w.PlayersNear(r.Centro(), 20); len(ps) > 0 {
						p = ps[w.Rng.Intn(len(ps))].Pos
					}
				}
				w.golpeEntorno(p, w.rnd(0, 6.283), content.Step{Sh: content.ShLine, Len: 9, W: 1.7, C: 1.2, El: content.Fue, HasEl: true, At: 1.15 / vapor, St: []content.StApply{{St: w.C.Statuses["quemadura"], Dur: 3, P: 1, N: 1}}}, m.lvl(w))
			}
		}
	case "trampas":
		if w.T >= s.next && s.next > 0 {
			s.next = w.T + 4.2/vapor
			for j, p := range s.puntos {
				if (j+s.ola+int(w.T/4))%2 == 0 {
					w.golpeEntorno(p, 0, content.Step{Sh: content.ShCircle, R: 1.5, C: 1.25, El: content.Fis, HasEl: true, At: 0.95 / vapor}, m.lvl(w))
				}
			}
		}
	case "rituales":
		if s.falta <= 0 {
			return
		}
		if w.T >= s.next {
			s.next = w.T + 9
			for _, u := range s.us {
				if !u.Dead && !u.Mob.Sub {
					w.shield(u, u, u.MaxHP*0.16, 9, &content.Step{}, trampaAct)
				}
			}
		}
		if w.T >= s.next2 { // el ritual termina: llega lo que llamaban
			s.falta = 0
			for _, p := range s.props {
				if p.On {
					w.SetProp(p, 2, false)
				}
			}
			d := w.C.Mobs[m.bolsa.saca(w.Rng)]
			es := w.afijosElite(m.R.Elites, max(1, w.Diff.Elite))
			u := m.crea(w, i, d, SpawnOpt{Champion: true, Elites: es, Aggro: true, Name: "Invocado: " + d.Name}, 3)
			w.Banner("El ritual se ha completado", u.Name, "aviso")
			m.gimOb(w, i)
		}
	case "hielo":
		if w.Tick%50 == 0 {
			for _, p := range w.PlayersNear(r.Centro(), 20) {
				if !p.Alive() || !r.Dentro(p.Pos, -2) {
					continue
				}
				calor := false
				for _, b := range s.props {
					if b.K == "brasero" && b.St == 1 && b.P.Dist(p.Pos) < 5 {
						calor = true
					}
				}
				if calor {
					w.dropEff(p, "frio", false)
				} else {
					w.apply(w.env(m.lvl(w)), p, w.C.Statuses["frio"], 6, 1)
				}
			}
		}
		for _, b := range s.props {
			if b.K == "brasero" && b.St == 1 && w.T >= b.Until {
				w.SetProp(b, 0, true)
			}
		}
	case "oscuridad":
		luz := 0
		for _, b := range s.props {
			if b.K == "lampara" && b.St == 1 {
				luz++
			}
		}
		if luz >= 2 {
			return
		}
		if w.Tick%20 == 0 {
			for _, p := range w.PlayersNear(r.Centro(), 20) {
				claro := false
				for _, b := range s.props {
					if b.K == "lampara" && b.St == 1 && b.P.Dist(p.Pos) < 6 {
						claro = true
					}
				}
				if p.Alive() && !claro {
					w.setEff(w.env(m.lvl(w)), p, w.C.Statuses["vulnerable"], 1.4, 1)
				}
			}
		}
		if w.T >= s.next2 && s.extraN() < 4 {
			s.next2 = w.T + 9
			d := w.C.Mobs["m_eco"]
			m.crea(w, i, d, SpawnOpt{NoLoot: true, Aggro: true, HP: 0.7}, 3)
		}
	}
	if (m.D.Gim == "reanimar" || m.D.Gim == "duelos") && w.Tick%10 == 0 {
		m.gimOb(w, i)
	}
}

func (s *sala) extraN() int {
	n := 0
	for _, u := range s.us {
		if !u.Dead && u.Mob.ID == "m_eco" {
			n++
		}
	}
	return n
}

func (m *ModoMazmorra) gimUsa(w *World, p *Unit, pr *Prop) {
	i := pr.Room
	if i <= 0 || i >= len(m.s) {
		return
	}
	s := m.s[i]
	switch pr.K {
	case "valvula", "vela":
		w.SetProp(pr, 1, false)
		s.falta--
	case "respiradero":
		w.SetProp(pr, 1, false)
		s.falta--
		for _, z := range s.zonas {
			if z.P.Dist(pr.P) < 0.5 {
				w.quitaZona(z)
			}
		}
	case "palanca":
		w.SetProp(pr, 1, false)
		s.next = 0
		for _, t := range s.props {
			if t.K == "trampa" {
				w.SetProp(t, 1, false)
			}
		}
		w.evAll("msg", "Trampas desactivadas", "bueno")
	case "brasero":
		pr.Until = w.T + 22
		w.SetProp(pr, 1, true)
	case "lampara":
		if pr.St == 1 {
			return
		}
		w.SetProp(pr, 1, true)
		n := 0
		for _, t := range s.props {
			if t.K == "lampara" && t.St == 1 {
				n++
			}
		}
		if n >= 2 {
			w.Amb("oscuro", 0, 1.5)
			for _, u := range s.us {
				if !u.Dead && u.Mob.ID == "m_eco" {
					w.Remove(u, "luz")
				}
			}
		}
	case "astro":
		w.SetProp(pr, (pr.St+1)%4, true)
		s.falta = 0
		for _, t := range s.props {
			if t.K == "astro" && itoa(t.St) != t.Key {
				s.falta++
			}
		}
		if s.falta == 0 {
			for _, t := range s.props {
				w.SetProp(t, t.St, false)
			}
			w.evAll("msg", "Las esferas están alineadas", "bueno")
		}
	}
	w.note(Note{K: "mecanica", P: p, ID: pr.K})
	m.gimOb(w, i)
}

// mareas sube y baja el agua en toda la mazmorra; solo las plataformas quedan a salvo.
func (m *ModoMazmorra) mareas(w *World) {
	if w.T >= m.marea {
		if !m.mareaOn {
			m.mareaOn = true
			w.Amb("marea", 1, 3)
			w.evAll("msg", "¡Sube la marea! Busca terreno alto", "aviso")
			m.marea = w.T + 9.5
		} else {
			m.mareaOn = false
			w.Amb("marea", 0, 2)
			m.marea = w.T + 24/w.Diff.Spd
		}
	}
	if m.mareaOn && w.T > m.marea-6.5 && w.Tick%10 == 0 {
		for _, p := range w.alivePlayers() {
			if w.M.At(int(p.Pos.X), int(p.Pos.Y)) == mapa.Alto || w.M.Salas[0].Dentro(p.Pos, 0) {
				continue
			}
			enSala := false // los pasillos quedan por encima del agua
			for i, r := range w.M.Salas {
				if i > 0 && r.Kind != "tesoro" && r.Dentro(p.Pos, 0) {
					enSala = true
				}
			}
			if enSala {
				w.hurt(w.env(p.Lvl), p, Hit{Flat: p.MaxHP * 0.035, El: content.Hie, Dot: true, Proc: true, Fix: true, Tag: "marea"})
				w.setEff(w.env(p.Lvl), p, w.C.Statuses["ralentizado"], 0.8, 1)
			}
		}
	}
}
