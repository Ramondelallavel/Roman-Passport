package juego

import (
	"fmt"
	"strings"

	"forja/internal/content"
	"forja/internal/rpg"
)

// Hecho es algo que ha logrado un jugador y puede hacer avanzar misiones, tareas, logros y gremio.
type Hecho struct {
	T    string // mismo vocabulario que los objetivos de las misiones
	ID   string
	N    int64
	Dif  int
	Fam  string
	Reg  string
	Kind string // tipo de jefe
	Eli  bool   // élite o campeón
}

// avance devuelve cuánto suma un hecho a un objetivo; abs indica que es un valor alcanzado y no una suma.
func avance(o *content.Objective, h *Hecho) (n int64, abs bool) {
	if o.T != h.T {
		return 0, false
	}
	any := o.ID == "" || o.ID == "any"
	switch o.T {
	case "kill":
		if any || o.ID == h.ID || (o.ID == "elite" && h.Eli) || (h.Fam != "" && o.ID == "fam:"+h.Fam) {
			return h.N, false
		}
	case "boss":
		if h.Dif >= o.Diff && (any || o.ID == h.ID || o.ID == "kind:"+h.Kind) {
			return h.N, false
		}
	case "dungeon":
		if h.Dif >= o.Diff && (any || o.ID == h.ID) {
			return h.N, false
		}
	case "event":
		if any || o.ID == h.Reg || o.ID == h.ID {
			return h.N, false
		}
	case "arena":
		if any || o.ID == h.ID {
			return h.N, true
		}
	case "equip":
		if o.ID == h.ID {
			return h.N, true
		}
	case "plus":
		return h.N, true
	case "guild":
		return h.N, false
	default: // collect, wave, visit, chest, node, forge, coop, world, pvp, stat, abyss, daily, guildboss
		if any || o.ID == h.ID {
			return h.N, false
		}
	}
	return 0, false
}

func aplica(o *content.Objective, h *Hecho, p int64) int64 {
	n, abs := avance(o, h)
	if n <= 0 {
		return p
	}
	if abs {
		p = max(p, n)
	} else {
		p += n
	}
	return min(p, int64(o.N))
}

// puntosGremio traduce un hecho en puntos para el gremio.
func (j *Juego) puntosGremio(h *Hecho) float64 {
	p := j.C.Guild.Points
	n := float64(h.N)
	switch h.T {
	case "kill":
		if h.Eli {
			return p["elite"] * n
		}
		return p["kill"] * n
	case "boss":
		return p["jefe"] * n
	case "dungeon":
		return p["mazmorra"] * n * (1 + 0.25*float64(h.Dif))
	case "world":
		return p["mundial"] * n
	case "pvp":
		if h.ID == "win" {
			return p["pvp"] * n
		}
	case "abyss":
		return p["fosa"] * n
	case "event":
		return p["suceso"] * n
	case "wave":
		return p["oleada"] * n
	case "daily":
		return p["diaria"] * n
	}
	return 0
}

// hecho registra un logro de la cuenta (ch puede ser nil si no depende de un héroe).
func (t *Tx) hecho(ch *rpg.Char, h Hecho) error {
	if h.N <= 0 {
		return nil
	}
	if t.hondo++; t.hondo > 12 {
		t.hondo--
		return nil
	}
	defer func() { t.hondo-- }()
	t.cuenta(ch, &h)
	if ch != nil {
		t.avanzaMisiones(ch, &h)
	} else if l, err := t.heroesCargados(); err != nil {
		return err
	} else {
		for _, c := range l {
			t.avanzaMisiones(c, &h)
		}
	}
	if err := t.avanzaTareas(&h); err != nil {
		return err
	}
	if x := t.J.C.Season.XPSrc; true { // experiencia de temporada
		switch h.T {
		case "dungeon":
			t.xpTemporada(x["mazmorra"] * h.N * int64(4+h.Dif) / 4)
		case "boss":
			t.xpTemporada(x["jefe"] * h.N)
		case "world":
			t.xpTemporada(x["mundial"] * h.N)
		case "wave":
			t.xpTemporada(x["arena"] * h.N)
		case "abyss":
			t.xpTemporada(x["fosa"] * h.N)
		case "event":
			t.xpTemporada(x["suceso"] * h.N)
		case "pvp":
			if h.ID == "play" {
				t.xpTemporada(x["pvp"] * h.N)
			}
		}
	}
	return t.hechoGremio(&h)
}

// heroesCargados: los hechos sin héroe concreto (forja, tiendas…) cuentan para el elegido.
func (t *Tx) heroesCargados() ([]*rpg.Char, error) {
	if t.D.Sel == 0 {
		return nil, nil
	}
	ch, err := t.heroe(t.D.Sel)
	if _, ok := EsDeJuego(err); ok {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	return []*rpg.Char{ch}, nil
}

// cuenta actualiza los contadores de toda la vida.
func (t *Tx) cuenta(ch *rpg.Char, h *Hecho) {
	switch h.T {
	case "kill":
		t.suma("kills", h.N)
		if h.Eli {
			t.suma("elites", h.N)
		}
		if h.Fam != "" {
			t.suma("fam:"+h.Fam, h.N)
		}
		t.bestiario(h.ID, h.N)
	case "boss":
		t.suma("bosses", h.N)
		t.bestiario(h.ID, h.N)
		t.maximo("bossdiff:"+h.ID, int64(h.Dif)+1)
		if h.Kind == "secreto" {
			t.coleccion("secreto", h.ID)
		}
		t.D.Clr[h.ID] |= 1 << uint(h.Dif)
		if h.ID == "b_nyxar" && h.Dif >= 4 {
			t.suma("apoc_nyxar", h.N)
		}
		if ch != nil {
			if ch.Prog["j:"+h.ID] < h.Dif+1 {
				ch.Prog["j:"+h.ID] = h.Dif + 1
				t.tocaHeroe(ch)
			}
		}
		t.desbloqueos()
	case "dungeon":
		t.suma("dungeons", h.N)
		t.suma("dunreg:"+h.Reg, h.N)
		t.D.Clr[h.ID] |= 1 << uint(h.Dif)
		t.maximo(fmt.Sprintf("dundiff:%d", h.Dif), 1)
	case "world":
		t.suma("worldbosses", h.N)
		t.coleccion("mundial", h.ID)
	case "event":
		t.suma("events", h.N)
	case "chest":
		t.suma("chests", h.N)
	case "node":
		t.suma("nodes", h.N)
	case "wave":
		t.suma("waves", h.N)
	case "arena":
		t.maximo("max:oleada", h.N)
	case "coop":
		t.suma("coops", h.N)
	case "pvp":
		if h.ID == "win" {
			t.suma("pvp_wins", h.N)
		} else {
			t.suma("pvp_play", h.N)
		}
	case "stat":
		t.suma(h.ID, h.N)
	case "forge":
		t.suma("forja:"+h.ID, h.N)
		if h.ID != "desguazar" {
			t.suma("forjados", h.N)
			t.desbloqueos()
		}
	case "plus":
		t.maximo("max:mejora", h.N)
		t.desbloqueos()
	case "daily":
		t.suma("diarias", h.N)
	case "guildboss":
		t.suma("jefe_gremio", h.N)
	}
}

func (t *Tx) bestiario(id string, n int64) {
	if id == "" {
		return
	}
	if t.D.Bes[id] == 0 {
		t.D.Bes[id] = n
		t.maximo("uniq:criaturas", int64(len(t.D.Bes)))
	} else {
		t.D.Bes[id] += n
	}
	if k := "mob:" + id; t.J.C.AchByStat[k] != nil {
		t.suma(k, n)
	}
}

// ---- Logros ----

// logros marca los conseguidos por las estadísticas que han cambiado.
func (t *Tx) logros() error {
	nuevo := false
	for k := range t.stat {
		v := t.D.St[k]
		for _, a := range t.J.C.AchByStat[k] {
			if v >= a.N && t.D.Log[a.ID] == 0 {
				t.D.Log[a.ID] = 1
				t.aviso("logro", a.ID, a.N, a.Name)
				nuevo = true
			}
		}
	}
	if nuevo {
		n := int64(0)
		for _, v := range t.D.Log {
			if v > 0 {
				n++
			}
		}
		uid, nick := t.UID, t.Nick
		t.Tras(func() { t.J.Ext.Puntua("logros", uid, nick, n, 0, nil) })
	}
	return nil
}

func opLogro(t *Tx, p *struct {
	ID string `json:"id"` // "*" = todos
}) error {
	ch, err := t.elegido()
	if err != nil {
		return err
	}
	n := 0
	for _, a := range t.J.C.Achs {
		if (p.ID == "*" || p.ID == a.ID) && t.D.Log[a.ID] == 1 {
			t.D.Log[a.ID] = 2
			if err = t.Premio(ch, &a.Rew, "logro"); err != nil {
				return err
			}
			n++
		}
	}
	if n == 0 {
		return no("No hay ninguna recompensa que recoger")
	}
	return nil
}

// elegido es el héroe con el que juega la cuenta (nil si no tiene ninguno).
func (t *Tx) elegido() (*rpg.Char, error) {
	if t.D.Sel == 0 {
		return nil, nil
	}
	ch, err := t.heroe(t.D.Sel)
	if _, ok := EsDeJuego(err); ok {
		return nil, nil
	}
	return ch, err
}

func (t *Tx) xpTemporada(n int64) {
	if n <= 0 {
		return
	}
	s := &t.J.C.Season
	tope := s.XP * int64(len(s.Tiers))
	a := t.D.Tem.XP / s.XP
	t.D.Tem.XP = min(tope, t.D.Tem.XP+n)
	if b := t.D.Tem.XP / s.XP; b > a {
		t.aviso("temporada", "", b, "")
	}
}

// ReqTexto explica un requisito de clase con su avance.
func (t *Tx) ReqTexto(r *content.UnlockReq) string {
	a, n := t.avanceReq(r)
	k := strings.TrimSpace(strings.Join([]string{r.Boss, r.Stat}, " "))
	return fmt.Sprintf("%s %d/%d", k, a, n)
}
