package sim

import (
	"math"
	"strings"

	"forja/internal/content"
	"forja/internal/mapa"
)

// foco es un punto donde aparece una manada.
type foco struct {
	P    V
	Lvl  int
	us   []*Unit
	next float64
}

// ModoRegion es la exploración libre de una región con el grupo.
type ModoRegion struct {
	base
	R       *content.Region
	focos   []*foco
	bolsa   *pesos
	hog     []*Prop
	lug     []mapa.POI
	suc     []*suceso
	sec     map[string][]*Prop
	estado  map[string]map[int]bool // secretos no persistentes: índices activados por el grupo
	visto   map[string]bool         // uid:lugar ya anunciado
	urraca  float64
	Sucesos []string // sucesos posibles
}

// Ahora es la hora real (segundos Unix) según el reloj de la partida.
func (w *World) Ahora() int64 { return w.Unix + int64(w.T) }

func (m *ModoRegion) Start(w *World) {
	m.t0 = w.T
	w.Respawn = true
	w.RiseCD = 3
	m.bolsa = mkPesos(m.R.Mobs)
	m.sec = map[string][]*Prop{}
	m.estado = map[string]map[int]bool{}
	m.visto = map[string]bool{}
	m.urraca = w.T + w.rnd(120, 260)
	npc := map[string]content.Npc{}
	for _, n := range m.R.Npcs {
		npc[n.ID] = n
	}
	for _, p := range w.M.POIs {
		switch p.K {
		case "spawn":
			m.focos = append(m.focos, &foco{P: p.Pos(), Lvl: max(1, p.Lvl)})
		case "hoguera":
			m.hog = append(m.hog, w.AddProp(&Prop{K: "hoguera", Name: p.Name, P: p.Pos(), R: 1.0, Key: p.ID, N: p.I}))
		case "lugar":
			m.lug = append(m.lug, p)
		case "npc":
			w.AddProp(&Prop{K: "npc", Name: p.Name, P: p.Pos(), R: 0.6, Key: p.ID, Lvl: 0, St: 0})
		case "mazmorra", "arena", "altar", "mundial":
			w.AddProp(&Prop{K: p.K, Name: p.Name, P: p.Pos(), R: p.R * 0.7, Key: p.ID, N: p.Lvl, Lvl: p.Lvl})
		case "cofre":
			k := "madera"
			if p.I%8 == 7 {
				k = "oro"
			} else if p.I%3 == 2 {
				k = "hierro"
			}
			w.AddProp(&Prop{K: "cofre", Name: w.C.Chests[k].Name, P: p.Pos(), R: 0.7, Hold: 0.7, Key: k, N: p.I, Lvl: max(1, p.Lvl)})
		case "santuario":
			d := []string{"don_fuerza", "don_piedra", "don_viento", "don_fortuna", "don_saber"}[p.I%5]
			w.AddProp(&Prop{K: "santuario", Name: w.C.Statuses[d].Name, P: p.Pos(), R: 0.9, Hold: 0.8, Key: d, N: p.I})
		case "nodo":
			w.AddProp(&Prop{K: "nodo", Name: "Yacimiento", P: p.Pos(), R: 0.7, Hold: 1.2, Key: m.R.ID, N: p.I, Lvl: max(1, p.Lvl)})
		case "suceso":
			pr := w.AddProp(&Prop{K: "suceso", Name: "Suceso", P: p.Pos(), R: 6, N: p.I, Lvl: max(1, p.Lvl)})
			ev := m.R.Events[w.Rng.Intn(len(m.R.Events))]
			m.suc = append(m.suc, &suceso{pr: pr, id: ev, lvl: max(1, p.Lvl)})
			pr.Key = ev
			pr.Name = w.C.World.RegEvents[ev].Name
			w.SetProp(pr, 0, w.Rng.Float64() < 0.6)
			if !pr.On {
				m.suc[len(m.suc)-1].next = w.T + w.rnd(90, 300)
			}
		case "secreto":
			s := w.C.World.Secrets[p.ID]
			h := 0.9
			if s.Kind == "romper" {
				h = 2.2
			}
			m.sec[s.ID] = append(m.sec[s.ID], w.AddProp(&Prop{K: "secreto", Name: nombreSecreto(p.Name), P: p.Pos(), R: 0.8, Hold: h, Key: s.ID, N: p.I, Data: s, Lvl: m.R.Lvl[1]}))
		}
	}
	w.Banner(m.R.Name, "Niveles "+itoa(m.R.Lvl[0])+"–"+itoa(m.R.Lvl[1]), "region")
}

var objNombre = map[string]string{"luciernaga": "Luz dorada", "muro_raices": "Raíces huecas", "pagina": "Página suelta", "altar_luna": "Altar de la Luna", "muro_mena": "Veta hueca", "yunque": "Yunque frío",
	"obelisco": "Obelisco", "tablilla": "Tablilla", "muro_arena": "Pared nueva", "altar_sol": "Altar del Sol", "lampara": "Lámpara del faro", "altar_cieno": "Altar de Cieno", "estatua": "Bailarines de hielo",
	"muro_hielo": "Hielo transparente", "altar_hielo": "Altar del Invierno", "lapida": "Lápida tachada", "campana": "Campana", "muro_piedra": "Muro sospechoso", "fragua_primera": "La Fragua Primera",
	"estandarte": "Estandarte caído", "muro_obsidiana": "Obsidiana tibia", "espejo_negro": "Espejo Negro", "perla": "Perla de luz", "muro_vacio": "Falla"}

func nombreSecreto(o string) string {
	if n := objNombre[o]; n != "" {
		return n
	}
	return "Algo extraño"
}

func (m *ModoRegion) Killed(w *World, u, by *Unit) {
	for _, s := range m.suc {
		s.killed(w, u)
	}
	if u.Mob != nil && u.Mob.Treasure { // secretos de caza
		for _, sc := range m.R.Secrets {
			if sc.Kind == "cazar" && sc.Obj == u.Mob.ID {
				for _, p := range w.PlayersNear(u.Pos, 60) {
					w.note(Note{K: "secreto", P: p, ID: sc.ID, N: -1, At: u.Pos})
				}
			}
		}
	}
}

func (m *ModoRegion) Joined(w *World, p *Unit) {
	mem := p.P.S.Mem
	now := w.Ahora()
	for _, pr := range w.Props {
		switch pr.K {
		case "cofre":
			if pr.N < 100 && mem["c:"+m.R.ID+":"+itoa(pr.N)] > now {
				w.Gasta(pr, p)
			}
		case "hoguera":
			if mem["h:"+pr.Key] > 0 {
				m.visto[p.P.S.UID+pr.Key] = true
			}
		case "secreto":
			s := pr.Data.(*content.Secret)
			v := mem["s:"+s.ID]
			if s.Persist && v&(1<<uint(pr.N)) != 0 || !s.Persist && v > now {
				w.Gasta(pr, p)
			}
		}
	}
	for _, l := range m.lug {
		if mem["v:"+l.ID] > 0 {
			m.visto[p.P.S.UID+"v"+l.ID] = true
		}
	}
}

// Spawn: la última hoguera del héroe (o el campamento).
func (m *ModoRegion) Spawn(w *World, p *Unit) V {
	b := w.M.Start
	if p.P.Bonfire != (V{}) && p.HP >= 0 && p.Born < w.T {
		b = p.P.Bonfire
	}
	return w.sueltos(p, func() V { return w.libreEn(b, 1.4, 3.2, 0.5, 0) })
}

func (m *ModoRegion) Info(w *World) []any {
	return []any{"region", m.R.ID, m.R.ID, m.R.Lvl[0], 0}
}

func (m *ModoRegion) Tick(w *World) {
	if m.cierra(w) {
		return
	}
	for _, s := range m.suc {
		s.tick(w, m)
	}
	if w.Tick%10 != 0 {
		return
	}
	ps := []*Unit{}
	for _, p := range w.Players {
		if !p.P.Gone {
			ps = append(ps, p)
		}
	}
	m.descubre(w, ps)
	for _, f := range m.focos {
		d := 1e9
		for _, p := range ps {
			d = math.Min(d, p.Pos.Dist(f.P))
		}
		vivos := 0
		for _, u := range f.us {
			if !u.Dead {
				vivos++
			}
		}
		switch {
		case len(f.us) == 0 && w.T >= f.next && d < 46 && d > 13:
			m.puebla(w, f)
		case len(f.us) > 0 && vivos == 0:
			f.us, f.next = nil, w.T+w.rnd(75, 120)
		case len(f.us) > 0 && d > 66:
			quieto := true
			for _, u := range f.us {
				quieto = quieto && (u.Dead || u.AI.State == aiIdle || w.T-u.LastHurt > 12)
			}
			if quieto {
				for _, u := range f.us {
					if !u.Dead {
						w.Remove(u, "lejos")
					}
				}
				if vivos < len(f.us) {
					f.next = w.T + 45
				}
				f.us = nil
			}
		}
	}
	if w.T > m.urraca && len(ps) > 0 {
		m.urraca = w.T + w.rnd(260, 520)
		p := ps[w.Rng.Intn(len(ps))]
		if d := w.C.Mobs["m_urraca"]; d != nil && p.Alive() && p.Pos.Dist(w.M.Start) > 25 {
			w.SpawnMob(d, max(1, w.M.NivelEn(p.Pos)), w.libreEn(p.Pos, 8, 13, 0.6, 7), SpawnOpt{Tag: "campo"})
			w.evTo(p, "msg", "Algo tintinea cerca…", "tesoro")
		}
	}
	for _, pr := range w.Props { // los objetos compartidos se renuevan
		if !pr.On && pr.Until > 0 && w.T >= pr.Until {
			pr.Until = 0
			w.SetProp(pr, 0, true)
		}
	}
}

func (m *ModoRegion) descubre(w *World, ps []*Unit) {
	for _, p := range ps {
		if !p.Alive() {
			continue
		}
		for _, h := range m.hog {
			if h.P.Dist(p.Pos) < 6 {
				p.P.Bonfire = h.P
				if k := p.P.S.UID + h.Key; !m.visto[k] {
					m.visto[k] = true
					w.note(Note{K: "hoguera", P: p, ID: h.Key})
					w.evTo(p, "msg", "Hoguera descubierta: "+h.Name, "hoguera")
				}
			}
		}
		for i := range m.lug {
			l := &m.lug[i]
			if l.Pos().Dist(p.Pos) < l.R+2 {
				if k := p.P.S.UID + "v" + l.ID; !m.visto[k] {
					m.visto[k] = true
					w.note(Note{K: "visita", P: p, ID: l.ID})
					w.evTo(p, "ban", l.Name, m.R.Name, "lugar")
				}
			}
		}
	}
}

func (m *ModoRegion) puebla(w *World, f *foco) {
	d := w.C.Mobs[m.bolsa.saca(w.Rng)]
	n := 1
	if d.Pack[1] > 0 {
		n = d.Pack[0] + w.Rng.Intn(d.Pack[1]-d.Pack[0]+1)
	}
	lvl := max(1, f.Lvl+w.Rng.Intn(3)-1)
	var op SpawnOpt
	op.Tag = "campo"
	r := w.Rng.Float64()
	for i := 0; i < n; i++ {
		o := op
		if i == 0 && f.Lvl >= 3 && r < 0.13 {
			k := 1
			if f.Lvl > 45 {
				k = 2
			}
			o.Elites = w.afijosElite(m.R.Elites, k)
			o.Name = nombreElite(d, o.Elites)
		} else if i == 0 && f.Lvl >= 8 && r < 0.165 {
			o.Champion = true
			o.Elites = w.afijosElite(m.R.Elites, 1)
			o.Name = "Campeón: " + nombreElite(d, o.Elites)
		}
		f.us = append(f.us, w.SpawnMob(d, lvl, w.libreEn(f.P, 0, 2.4, 0.6, 0), o))
	}
	if n <= 2 && w.chance(0.55) { // compañía variada
		if e := w.C.Mobs[m.bolsa.saca(w.Rng)]; !e.Big && e != d {
			for i := 0; i < 2; i++ {
				f.us = append(f.us, w.SpawnMob(e, lvl, w.libreEn(f.P, 1, 3.2, 0.6, 0), op))
			}
		}
	}
}

// Viaja lleva a un héroe a otra hoguera conocida.
func (m *ModoRegion) Viaja(w *World, p *Unit, i int) string {
	if !p.Alive() || w.T-p.LastHurt < 4 || w.T-p.LastHit < 4 {
		return "En combate no puedes viajar"
	}
	for _, h := range m.hog {
		if h.N == i {
			if !m.visto[p.P.S.UID+h.Key] {
				return "Aún no has descubierto esa hoguera"
			}
			w.Teleporta(p, w.libreEn(h.P, 1.4, 3, 0.5, 0))
			p.P.Bonfire = h.P
			return ""
		}
	}
	return "Hoguera desconocida"
}

func (m *ModoRegion) Interact(w *World, p *Unit, pr *Prop) {
	switch pr.K {
	case "npc":
		w.evTo(p, "ui", "npc", pr.Key)
	case "mazmorra", "arena", "altar", "mundial":
		w.evTo(p, "ui", pr.K, pr.Key)
	case "portal":
		w.evTo(p, "ui", "secreto", pr.Key)
	case "hoguera":
		p.HP = p.MaxHP
		p.P.Potions = w.C.Prog.Potions + int(p.Cur[content.PotAdd])
		p.P.Revives = w.C.Prog.FreeRev
		p.P.Bonfire = pr.P
		p.P.cdDirty = true
		w.evHeal(p, p, 1)
		w.evTo(p, "ui", "hoguera", pr.Key)
	case "cofre":
		lvl := pr.Lvl
		w.Gasta(pr, p)
		w.ev("cof", pr.P, pr.ID, p.ID, pr.Key)
		w.note(Note{K: "cofre", P: p, ID: pr.Key, N: float64(lvl), At: pr.P, Data: "region:" + m.R.ID + ":" + itoa(pr.N)})
	case "santuario":
		w.setEff(p, p, w.C.Statuses[pr.Key], w.C.Statuses[pr.Key].Dur, 1)
		for _, q := range w.PlayersNear(pr.P, 14) {
			if q != p {
				w.setEff(p, q, w.C.Statuses[pr.Key], w.C.Statuses[pr.Key].Dur, 1)
			}
		}
		pr.Until = w.T + 240
		w.SetProp(pr, 1, false)
		w.note(Note{K: "santuario", P: p, ID: pr.Key})
	case "nodo":
		pr.Until = w.T + 420
		w.SetProp(pr, 1, false)
		w.note(Note{K: "nodo", P: p, ID: m.R.ID, N: float64(pr.Lvl), At: pr.P})
	case "jaula", "oro":
		for _, s := range m.suc {
			s.usa(w, p, pr)
		}
	case "secreto":
		m.secreto(w, p, pr)
	}
}

func (m *ModoRegion) secreto(w *World, p *Unit, pr *Prop) {
	s := pr.Data.(*content.Secret)
	switch s.Kind {
	case "leer": // colección personal y permanente
		w.Gasta(pr, p)
		w.evTo(p, "ui", "pagina", s.ID, pr.N)
		w.note(Note{K: "secreto", P: p, ID: s.ID, N: float64(pr.N), At: pr.P})
	case "tocar", "encender":
		st := m.estado[s.ID]
		if st == nil {
			st = map[int]bool{}
			m.estado[s.ID] = st
		}
		st[pr.N] = true
		w.SetProp(pr, 1, false)
		w.evAll("msg", s.Name+" "+itoa(len(st))+"/"+itoa(s.N), "secreto")
		if len(st) >= s.N {
			m.revela(w, p, s, pr.P)
		}
	case "romper":
		w.SetProp(pr, 1, false)
		m.revela(w, p, s, pr.P)
	case "ofrenda":
		if s.Need == "ancestral" && !p.P.S.Anc {
			w.evTo(p, "msg", "La puerta no responde. Solo reconoce un arma ancestral.", "error")
			return
		}
		if len(s.Cost) > 0 { // la capa de progresión cobra la ofrenda y luego llama a Ofrenda
			w.note(Note{K: "ofrenda", P: p, ID: s.ID, N: float64(pr.ID)})
			return
		}
		w.SetProp(pr, 1, false)
		m.revela(w, p, s, pr.P)
	case "espejo":
		w.evTo(p, "ui", "secreto", s.Rew.Boss)
		w.note(Note{K: "acceso", P: p, ID: s.Rew.Boss})
	}
}

// Ofrenda completa un altar una vez cobrados los materiales.
func (m *ModoRegion) Ofrenda(w *World, p *Unit, id string, ok bool) {
	for _, pr := range m.sec[id] {
		if !pr.On {
			continue
		}
		s := pr.Data.(*content.Secret)
		if !ok {
			var fs []string
			for k, n := range s.Cost {
				fs = append(fs, itoa(n)+" de "+w.C.MatBy[k].Name)
			}
			w.evTo(p, "msg", "El altar pide "+strings.Join(fs, " y "), "error")
			return
		}
		w.SetProp(pr, 1, false)
		m.revela(w, p, s, pr.P)
		return
	}
}

// revela entrega la recompensa de un secreto a todo el grupo presente.
func (m *ModoRegion) revela(w *World, p *Unit, s *content.Secret, at V) {
	w.Banner("Secreto descubierto", s.Name, "secreto")
	for _, q := range w.Players {
		if q.P.Gone {
			continue
		}
		w.note(Note{K: "secreto", P: q, ID: s.ID, N: float64(s.N), At: at, Data: "fin"})
		if b := w.C.Statuses[s.Rew.Buff]; b != nil && q.Alive() {
			w.setEff(q, q, b, 1800, 1)
		}
		if s.Rew.Boss != "" {
			w.note(Note{K: "acceso", P: q, ID: s.Rew.Boss})
		}
	}
	if b := w.C.Bosses[s.Rew.Boss]; b != nil {
		w.AddProp(&Prop{K: "portal", Name: b.Name, P: w.libreEn(at, 1.5, 3, 1, 0), R: 1.2, Key: b.ID})
	}
}

// ---- Sucesos de región ----

type suceso struct {
	pr     *Prop
	id     string
	lvl    int
	est    int // 0 disponible, 1 en curso, 2 terminado
	next   float64
	t0     float64
	fin    float64
	ola    int
	us     []*Unit
	prot   *Unit
	props  []*Prop
	cuenta int
	prog   float64
	solo   float64
	gente  map[*Unit]bool
}

func (s *suceso) mios(w *World) int {
	n := 0
	for _, u := range s.us {
		if !u.Dead {
			n++
		}
	}
	return n
}

func (s *suceso) ob() string { return "suc" + itoa(s.pr.N) }

func (s *suceso) empieza(w *World, m *ModoRegion) {
	d := w.C.World.RegEvents[s.id]
	s.est, s.t0, s.ola, s.cuenta, s.prog, s.us, s.props, s.prot, s.solo = 1, w.T, 0, 0, 0, nil, nil, nil, 0
	s.gente = map[*Unit]bool{}
	w.SetProp(s.pr, 1, true)
	w.Banner(d.Name, d.Txt, "suceso")
	c := s.pr.P
	s.fin = 0
	if d.T > 0 {
		s.fin = w.T + d.T
	}
	np := len(w.PlayersNear(c, 45))
	switch d.Kind {
	case "waves":
		s.oleada(w, m, 4+np)
	case "defend":
		s.prot = w.SpawnMob(w.C.Mobs["m_caravana"], s.lvl, c, SpawnOpt{Team: TeamHero, NoLoot: true, Tag: "aliado"})
		s.oleada(w, m, 3+np)
	case "ritual", "destroy":
		for i := 0; i < d.N; i++ {
			u := w.SpawnMob(w.C.Mobs["m_cristal"], s.lvl, w.libreEn(c.Add(mapa.Pol(float64(i)*2*math.Pi/float64(d.N), 5)), 0, 1.5, 0.8, 0), SpawnOpt{Tag: "suceso", NoLoot: true, HP: 3})
			s.us = append(s.us, u)
		}
		s.oleada(w, m, 3+np)
	case "rescue":
		for i := 0; i < d.N; i++ {
			s.props = append(s.props, w.AddProp(&Prop{K: "jaula", Name: "Prisionero", P: w.libreEn(c.Add(mapa.Pol(float64(i)*2*math.Pi/float64(d.N), 6)), 0, 1.5, 0.8, 0), R: 0.8, Hold: 1.6, N: s.pr.N}))
		}
		s.oleada(w, m, 5+np)
	case "gold":
		for i := 0; i < 14; i++ {
			s.props = append(s.props, w.AddProp(&Prop{K: "oro", Name: "Botín", P: w.libreEn(c, 1, 9, 0.6, 0), R: 0.4, N: s.pr.N}))
		}
	case "hold":
		s.oleada(w, m, 4+np)
	}
	s.linea(w)
}

func (s *suceso) linea(w *World) {
	d := w.C.World.RegEvents[s.id]
	switch d.Kind {
	case "waves":
		w.Ob(s.ob(), d.Name+": oleada", float64(s.ola), float64(d.N), 0, "suceso")
	case "defend":
		w.Ob(s.ob(), d.Name+": protege la caravana", 0, 0, s.fin, "suceso")
	case "ritual", "destroy":
		k := 0
		for _, u := range s.us[:min(len(s.us), d.N)] {
			if u.Dead {
				k++
			}
		}
		w.Ob(s.ob(), d.Name+": cristales destruidos", float64(k), float64(d.N), s.fin, "suceso")
	case "rescue":
		w.Ob(s.ob(), d.Name+": prisioneros libres", float64(s.cuenta), float64(d.N), 0, "suceso")
	case "gold":
		w.Ob(s.ob(), d.Name+": botín recogido", float64(s.cuenta), 14, s.fin, "suceso")
	case "hold":
		w.Ob(s.ob(), d.Name+": resiste en el ojo", math.Floor(s.prog), d.T, 0, "suceso")
	}
}

func (s *suceso) oleada(w *World, m *ModoRegion, n int) {
	s.ola++
	d := w.C.Mobs[m.bolsa.saca(w.Rng)]
	for i := 0; i < n; i++ {
		if i > 0 && i%2 == 0 {
			d = w.C.Mobs[m.bolsa.saca(w.Rng)]
		}
		if d.Big && i > 0 {
			d = w.C.Mobs[m.bolsa.saca(w.Rng)]
		}
		o := SpawnOpt{Tag: "suceso", Aggro: true, HP: 0.85, NoLoot: i > 2}
		if i == 0 && s.ola >= 3 {
			o.Elites = w.afijosElite(m.R.Elites, 1)
			o.Name = nombreElite(d, o.Elites)
		}
		s.us = append(s.us, w.SpawnMob(d, s.lvl, w.libreEn(s.pr.P, 7, 11, 0.7, 4), o))
	}
}

func (s *suceso) killed(w *World, u *Unit) {
	if s.est != 1 {
		return
	}
	for _, x := range s.us {
		if x == u {
			s.linea(w)
			return
		}
	}
	if u == s.prot {
		s.acaba(w, false)
	}
}

func (s *suceso) usa(w *World, p *Unit, pr *Prop) {
	if s.est != 1 || pr.N != s.pr.N {
		return
	}
	for _, x := range s.props {
		if x == pr && pr.On {
			s.cuenta++
			w.SetProp(pr, 1, false)
			if pr.K == "oro" {
				w.note(Note{K: "monton", P: p, N: float64(s.lvl), At: pr.P})
			}
			s.linea(w)
		}
	}
}

func (s *suceso) tick(w *World, m *ModoRegion) {
	c := s.pr.P
	if s.est != 1 {
		if w.Tick%10 != 0 {
			return
		}
		if !s.pr.On {
			if s.next > 0 && w.T >= s.next && len(w.PlayersNear(c, 25)) == 0 {
				s.next, s.est = 0, 0
				s.id = m.R.Events[w.Rng.Intn(len(m.R.Events))]
				s.pr.Key, s.pr.Name = s.id, w.C.World.RegEvents[s.id].Name
				w.SetProp(s.pr, 0, true)
			}
			return
		}
		for _, p := range w.PlayersNear(c, 6.5) {
			if p.Alive() {
				s.empieza(w, m)
				return
			}
		}
		return
	}
	cerca := w.PlayersNear(c, 40)
	if len(cerca) == 0 {
		if s.solo == 0 {
			s.solo = w.T + 12
		} else if w.T > s.solo {
			s.acaba(w, false)
		}
		return
	}
	s.solo = 0
	for _, p := range cerca {
		s.gente[p] = true
	}
	d := w.C.World.RegEvents[s.id]
	if w.Tick%5 != 0 {
		return
	}
	switch d.Kind {
	case "waves":
		if s.mios(w) == 0 {
			if s.ola >= d.N {
				s.acaba(w, true)
				return
			}
			s.oleada(w, m, 4+len(cerca)+s.ola)
			s.linea(w)
		}
	case "defend":
		if w.T >= s.fin {
			s.acaba(w, true)
			return
		}
		if w.T-s.t0 > float64(s.ola)*13 && s.ola < 5 {
			s.oleada(w, m, 3+len(cerca))
		}
	case "ritual", "destroy":
		k := 0
		for _, u := range s.us[:d.N] {
			if u.Dead {
				k++
			}
		}
		if k >= d.N {
			s.acaba(w, true)
			return
		}
		if s.fin > 0 && w.T >= s.fin { // ritual completado: aparece algo peor
			big := w.C.Mobs[m.bolsa.saca(w.Rng)]
			u := w.SpawnMob(big, s.lvl+2, c, SpawnOpt{Champion: true, Elites: w.afijosElite(m.R.Elites, 1), Tag: "campo", Aggro: true, Name: "Invocación del ritual"})
			_ = u
			s.acaba(w, false)
			return
		}
		if w.T-s.t0 > float64(s.ola)*20 && s.ola < 4 {
			s.oleada(w, m, 2+len(cerca))
		}
	case "rescue":
		if s.cuenta >= d.N {
			s.acaba(w, true)
			return
		}
		if w.T-s.t0 > float64(s.ola)*25 && s.ola < 4 {
			s.oleada(w, m, 3+len(cerca))
		}
	case "gold":
		if w.Tick%15 == 0 {
			for i := 0; i < 2+len(cerca); i++ {
				p := cerca[w.Rng.Intn(len(cerca))]
				w.golpeEntorno(p.Pos.Add(mapa.Pol(w.rnd(0, 6.283), w.rnd(0, 4))), 0, content.Step{Sh: content.ShCircle, R: 1.9, C: 1.5, El: content.Fis, HasEl: true, At: 1.15}, s.lvl)
			}
		}
		if s.cuenta >= len(s.props) || w.T >= s.fin {
			s.acaba(w, s.cuenta >= 7)
		}
	case "hold":
		dentro := 0
		for _, p := range cerca {
			if p.Alive() && p.Pos.Dist(c) < 5.2 {
				dentro++
			}
		}
		if dentro > 0 {
			s.prog += 0.25
			if w.Tick%20 == 0 {
				s.linea(w)
			}
		}
		if w.Tick%30 == 0 { // la tormenta castiga fuera del ojo
			for _, p := range cerca {
				if p.Alive() && p.Pos.Dist(c) > 5.2 && p.Pos.Dist(c) < 20 {
					w.golpeEntorno(p.Pos, 0, content.Step{Sh: content.ShCircle, R: 2.0, C: 1.3, El: content.Ray, HasEl: true, At: 1.0}, s.lvl)
				}
			}
		}
		if s.prog >= d.T {
			s.acaba(w, true)
			return
		}
		if w.T-s.t0 > float64(s.ola)*11 && s.ola < 8 && s.mios(w) < 10 {
			s.oleada(w, m, 3+len(cerca))
		}
	}
}

func (s *suceso) acaba(w *World, ok bool) {
	d := w.C.World.RegEvents[s.id]
	s.est, s.next = 2, w.T+w.rnd(300, 480)
	w.ObDel(s.ob())
	w.SetProp(s.pr, 2, false)
	for _, p := range s.props {
		if p.On {
			w.SetProp(p, 2, false)
		}
	}
	if s.prot != nil && !s.prot.Dead {
		pr := s.prot
		w.after(4, func() { w.Remove(pr, "fin") })
	}
	if !ok {
		for _, u := range s.us {
			if !u.Dead {
				u.Tag = "campo"
				if u.Mob.MS == 0 {
					w.Remove(u, "fin")
				}
			}
		}
		w.Banner(d.Name, "Suceso fallido", "derrota")
		return
	}
	for _, u := range s.us {
		if !u.Dead {
			w.Remove(u, "huida")
		}
	}
	w.Banner(d.Name, "¡Suceso completado!", "victoria")
	for p := range s.gente {
		if !p.P.Gone && p.Pos.Dist(s.pr.P) < 45 {
			w.note(Note{K: "suceso", P: p, ID: s.id, N: float64(s.lvl), At: s.pr.P})
			w.note(Note{K: "cofre", P: p, ID: "hierro", N: float64(s.lvl), At: s.pr.P, Data: "suceso"})
		}
	}
}
