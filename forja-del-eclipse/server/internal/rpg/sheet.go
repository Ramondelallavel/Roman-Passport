package rpg

import (
	"encoding/json"
	"errors"
	"math"

	"forja/internal/content"
	"forja/internal/sim"
)

// SkillSt es el progreso de una habilidad.
type SkillSt struct {
	R int `json:"r"`
	A int `json:"a,omitempty"` // modificación elegida (1..2)
}

// Look es el aspecto elegido al crear el personaje.
type Look struct {
	Sex  int `json:"g"`
	Skin int `json:"s"`
	Hair int `json:"h"`
	HCol int `json:"hc"`
	Face int `json:"f"`
}

// Char es el estado persistente de un personaje.
type Char struct {
	ID      int64               `json:"id"`
	UID     string              `json:"-"`
	Name    string              `json:"name"`
	Class   string              `json:"cls"`
	Lvl     int                 `json:"lvl"`
	XP      int64               `json:"xp"`
	Prest   int                 `json:"pr"`
	Talents [3][]int            `json:"tal"`
	Skills  map[string]*SkillSt `json:"sk"`
	Load    [5]string           `json:"load"`
	Look    Look                `json:"look"`
	Aura    string              `json:"aura,omitempty"`
	Title   string              `json:"title,omitempty"`
	Reg     string              `json:"reg"`
	Prog    map[string]int      `json:"prog"`          // jefes vencidos y avance del personaje
	Mis     map[string][]int    `json:"mis"`           // misiones activas y progreso de sus objetivos
	Hec     []string            `json:"hec"`           // misiones completadas
	Libre   int                 `json:"lib,omitempty"` // reinicios de talentos gratuitos
}

// Extras son las mejoras de cuenta que se suman a la hoja.
type Extras struct {
	Stars    map[string]int
	GuildLvl int
	Guild    string
	Events   []*content.LiveEvent
	Tag      string
	UID      string // identidad pública, para señalar a los compañeros
	Nick     string
}

// Errores de validación de talentos.
var (
	ErrPuntos = errors.New("no tienes puntos suficientes")
	ErrNodo   = errors.New("talento no válido")
	ErrRama   = errors.New("faltan puntos en la rama")
)

// CheckTalents valida un reparto completo de talentos.
func CheckTalents(ct *content.Content, c *content.Class, lvl int, t [3][]int) error {
	total := 0
	for b := range t {
		if b >= len(c.Tree) {
			if len(t[b]) > 0 {
				return ErrNodo
			}
			continue
		}
		nodes := c.Tree[b].Nodes
		if len(t[b]) > len(nodes) {
			return ErrNodo
		}
		sum := 0
		// un talento exige NeedP puntos en los niveles anteriores de su rama
		for i, r := range t[b] {
			if r < 0 || r > nodes[i].Max {
				return ErrNodo
			}
			if r > 0 {
				prev := 0
				for j := 0; j < i; j++ {
					if nodes[j].NeedP < nodes[i].NeedP {
						prev += t[b][j]
					}
				}
				if prev < nodes[i].NeedP {
					return ErrRama
				}
			}
			sum += r
		}
		total += sum
	}
	if total > TalentPoints(ct, lvl) {
		return ErrPuntos
	}
	return nil
}

// SkillLvl es el nivel de desbloqueo de una habilidad.
func skillOK(s *content.Skill, lvl int) bool { return s != nil && lvl >= s.Lvl }

// DefaultLoad rellena las ranuras vacías con lo desbloqueado.
func (ch *Char) DefaultLoad(ct *content.Content) {
	c := ct.Classes[ch.Class]
	used := map[string]bool{}
	for i := range ch.Load {
		s := ct.Skills[ch.Load[i]]
		if s == nil || s.Class != ch.Class || !skillOK(s, ch.Lvl) || s.Ult != (i == 4) || used[ch.Load[i]] {
			ch.Load[i] = ""
			continue
		}
		used[ch.Load[i]] = true
	}
	for _, s := range c.Skills {
		if used[s.ID] || !skillOK(s, ch.Lvl) {
			continue
		}
		if s.Ult {
			if ch.Load[4] == "" {
				ch.Load[4] = s.ID
			}
			continue
		}
		for i := 0; i < 4; i++ {
			if ch.Load[i] == "" {
				ch.Load[i] = s.ID
				break
			}
		}
	}
}

// NewChar crea un personaje de nivel 1.
func NewChar(ct *content.Content, class, name string, look Look) *Char {
	ch := &Char{Name: name, Class: class, Lvl: 1, Skills: map[string]*SkillSt{}, Look: look, Reg: ct.World.Regions[0].ID, Prog: map[string]int{}, Mis: map[string][]int{}}
	c := ct.Classes[class]
	for b := range ch.Talents {
		ch.Talents[b] = make([]int, len(c.Tree[b].Nodes))
	}
	ch.DefaultLoad(ct)
	return ch
}

func applyMd(a *content.Action, ms []content.Md, rank int) {
	for i := range ms {
		n := 1
		if len(ms[i].St) == 0 && len(ms[i].Steps) == 0 && len(ms[i].OnHit) == 0 && ms[i].P != "" {
			n = rank // los modificadores numéricos se acumulan por rango
		}
		for ; n > 0; n-- {
			a.Apply(ms[i : i+1])
		}
	}
}

func scaleSkill(a *content.Action, k float64) {
	if k == 1 {
		return
	}
	a.Each(func(s *content.Step) {
		s.C *= k
		s.HP *= 1 + (k-1)*0.5
	})
}

func scaleArea(a *content.Action, area float64) {
	if area == 0 {
		return
	}
	k := 1 + math.Max(-50, math.Min(80, area))/100
	a.Each(func(s *content.Step) {
		switch s.K {
		case content.KHit, content.KZone, content.KTrap:
			s.R *= k
			s.R2 *= k
			s.W *= k
			s.Len *= 1 + (k-1)*0.6
		case content.KProj:
			s.Ex *= k
			s.W *= 1 + (k-1)*0.5
		}
	})
}

type skMod struct {
	md   []content.Md
	rank int
}

// Build calcula la hoja de combate completa de un personaje.
func Build(ct *content.Content, ch *Char, items []*Item, ex *Extras) *sim.Sheet {
	c := ct.Classes[ch.Class]
	if ex == nil {
		ex = &Extras{}
	}
	s := &sim.Sheet{UID: ch.UID, Name: ch.Name, Class: c, Lvl: ch.Lvl, Title: ch.Title, Guild: ex.Tag, Prest: ch.Prest}
	st := &s.Base
	st[content.CritD] = 50
	st[content.BlkP] = 30
	st.Add(c.Base, 1)
	s.Spd, st[content.MS] = st[content.MS], 0 // los metros por segundo de la clase no se mezclan con los porcentajes
	st.Add(c.Grow, float64(ch.Lvl-1))
	mods := map[string][]skMod{}
	addPow := func(p *content.Power) {
		if p == nil {
			return
		}
		st.Add(p.Mods, 1)
		for i := range p.On {
			s.Trigs = append(s.Trigs, sim.TrigDef{T: &p.On[i], P: p.On[i].P, Mag: 1})
		}
		for _, k := range p.Sk {
			mods[k] = append(mods[k], skMod{p.Md, 1})
		}
	}
	// equipo
	sets := map[string]int{}
	pw := 0
	seen := map[string]bool{}
	for _, it := range items {
		d := it.DefOf(ct)
		if d == nil || it.Eq == "" || seen[it.Eq] || !Fits(d.Slot, it.Eq) || !CanEquip(ct, c, d) {
			continue
		}
		seen[it.Eq] = true
		for _, l := range it.Lines(ct) {
			st[l.S] += l.V
		}
		addPow(d.Pow)
		if d.Set != "" {
			sets[d.Set]++
		}
		pw += it.Power(ct)
	}
	for _, sd := range ct.Items.SetL {
		if n := sets[sd.ID]; n > 0 {
			for _, k := range []int{2, 3, 4, 5, 6} {
				if n >= k {
					addPow(sd.B[k])
				}
			}
		}
	}
	// talentos
	for b, br := range c.Tree {
		for i, nd := range br.Nodes {
			if i >= len(ch.Talents[b]) || ch.Talents[b][i] <= 0 {
				continue
			}
			r := ch.Talents[b][i]
			st.Add(nd.Mods, float64(r))
			for j := range nd.On {
				t := &nd.On[j]
				d := sim.TrigDef{T: t, P: t.P, Mag: 1}
				if t.P > 0 && t.P < 0.999 {
					d.P = math.Min(1, t.P*float64(r))
				} else {
					d.Mag = float64(r)
				}
				s.Trigs = append(s.Trigs, d)
			}
			for _, k := range nd.Sk {
				mods[k] = append(mods[k], skMod{nd.Md, r})
			}
		}
	}
	// constelación, gremio y eventos
	for _, x := range ct.Eco.Stars {
		if r := ex.Stars[x.ID]; r > 0 {
			st.Add(x.Mods, float64(min(r, x.Max)))
		}
	}
	for i := range ct.Eco.Guild.Perks {
		if ex.GuildLvl >= ct.Eco.Guild.Perks[i].Lvl {
			st.Add(ct.Eco.Guild.Perks[i].Mods, 1)
		}
	}
	for _, e := range ex.Events {
		st.Add(e.Mods, 1)
	}
	st[content.XP] += ct.Eco.Prestige.XP * float64(ch.Prest)
	// topes
	for _, x := range []struct {
		s content.Stat
		v float64
	}{{content.Crit, 80}, {content.CDR, 45}, {content.Eva, 35}, {content.Blk, 65}, {content.BlkP, 75}, {content.LS, 18}, {content.Pen, 50}, {content.Red, 45}, {content.MS, 45}, {content.AS, 90}} {
		if st[x.s] > x.v {
			st[x.s] = x.v
		}
	}
	// habilidades
	all := func(a *content.Action, id string) {
		for _, m := range mods[id] {
			applyMd(a, m.md, m.rank)
		}
		for _, m := range mods["*"] {
			applyMd(a, m.md, m.rank)
		}
		scaleArea(a, st[content.Area])
	}
	for i, id := range ch.Load {
		sk := ct.Skills[id]
		if sk == nil || sk.Class != ch.Class || !skillOK(sk, ch.Lvl) || sk.Ult != (i == 4) {
			continue
		}
		a := sk.Action.Clone()
		if g := ch.Skills[id]; g != nil {
			if g.A > 0 && g.A <= len(sk.Augs) && g.R >= ct.Eco.Prog.AugRank {
				a.Apply(sk.Augs[g.A-1].Md)
			}
			scaleSkill(a, 1+ct.Eco.Prog.SkillGain*float64(max(0, g.R-1)))
		}
		all(a, id)
		s.Slots[i] = a
	}
	for _, b := range c.Basic {
		a := b.Clone()
		all(a, c.ID+"_basico")
		s.Basic = append(s.Basic, a)
	}
	s.Power = pw + ch.Lvl*8
	s.Look = LookJSON(ct, ch, items)
	if ex.UID != "" {
		id, _ := json.Marshal(map[string]string{"u": ex.UID, "n": ex.Nick, "g": ex.Tag})
		s.Look = append(append(s.Look[:len(s.Look)-1], ','), id[1:]...)
	}
	return s
}

// LookJSON describe el aspecto visible (clase, rostro, equipo, aura).
func LookJSON(ct *content.Content, ch *Char, items []*Item) []byte {
	eq := map[string][]any{}
	for _, it := range items {
		if it.Eq == "" || it.Eq == "anillo1" || it.Eq == "anillo2" || it.Eq == "amuleto" || it.Eq == "reliquia" {
			continue
		}
		eq[it.Eq] = []any{it.Def, it.Rar, it.Plus}
	}
	b, _ := json.Marshal(map[string]any{"c": ch.Class, "l": ch.Look, "eq": eq, "au": ch.Aura, "ti": ch.Title, "pr": ch.Prest, "lv": ch.Lvl})
	return b
}
