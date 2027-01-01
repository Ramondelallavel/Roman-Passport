package partida

import (
	"context"
	"math"
	"sort"
	"time"

	"forja/internal/juego"
	"forja/internal/seguro"
)

// NivelJcj es el nivel mínimo para los combates puntuables.
const NivelJcj = 10

// espera es un jugador (o una pareja) que busca rival.
type espera struct {
	uids []string
	modo string
	r    float64
	at   time.Time
}

func (a *Anfitrion) modoJcj(id string) (team, teams int) {
	for _, m := range a.J.C.Pvp.Modes {
		if m.ID == id {
			return m.Team, m.Teams
		}
	}
	return 0, 0
}

// Busca pone a un jugador en la cola de una modalidad puntuable; en «parejas» entra con su compañero de sala.
func (a *Anfitrion) Busca(ctx context.Context, uid, modo string) error {
	team, _ := a.modoJcj(modo)
	if team == 0 {
		return no("Modalidad no válida")
	}
	uids := []string{uid}
	if s := a.SalaDe(uid); s != nil && s.N() > 1 {
		if team != 2 || s.N() != 2 {
			return no("Con tu grupo solo puedes buscar rival en parejas de dos")
		}
		if s.Jefe() != uid {
			return no("Solo el líder del grupo puede buscar rival")
		}
		uids = s.Miembros()
	}
	r := 0.0
	for _, u := range uids {
		if p := a.De(u); p != nil && !p.Libre() {
			return ErrOcupado
		}
		t, err := a.J.Tarjeta(ctx, u)
		if err != nil {
			return err
		}
		if t.Lvl < NivelJcj && t.Prest == 0 {
			return no("El Coliseo exige nivel 10")
		}
		v, err := a.J.ValoracionDe(ctx, u, modo)
		if err != nil {
			return err
		}
		r += float64(v) / float64(len(uids))
	}
	a.mu.Lock()
	for _, x := range a.cola {
		for _, u := range x.uids {
			for _, v := range uids {
				if u == v {
					a.mu.Unlock()
					return no("Ya estás buscando rival")
				}
			}
		}
	}
	a.cola = append(a.cola, &espera{uids: uids, modo: modo, r: r, at: time.Now()})
	a.mu.Unlock()
	a.avisaCola(uids, map[string]any{"k": "busca", "modo": modo})
	return nil
}

func (a *Anfitrion) avisaCola(uids []string, v map[string]any) {
	for _, u := range uids {
		a.J.Ext.Avisa(u, juego.AvCola, "cola", v)
	}
}

// EnCola dice en qué modalidad está buscando rival y cuántos segundos lleva; vacío si no busca.
func (a *Anfitrion) EnCola(uid string) (string, int) {
	a.mu.Lock()
	defer a.mu.Unlock()
	for _, x := range a.cola {
		for _, u := range x.uids {
			if u == uid {
				return x.modo, int(time.Since(x.at).Seconds())
			}
		}
	}
	return "", 0
}

// DejaCola retira a un jugador (y a su pareja) de la cola.
func (a *Anfitrion) DejaCola(uid string) {
	a.mu.Lock()
	var fuera *espera
	for i, x := range a.cola {
		for _, u := range x.uids {
			if u == uid {
				fuera = x
			}
		}
		if fuera != nil {
			a.cola = append(a.cola[:i:i], a.cola[i+1:]...)
			break
		}
	}
	a.mu.Unlock()
	if fuera != nil {
		a.avisaCola(fuera.uids, map[string]any{"k": "fuera"})
	}
}

// grupoJcj busca en la cola un combate para la espera más antigua. Devuelve las esperas elegidas.
func grupoJcj(l []*espera, n, team int, now time.Time) []*espera {
	for _, x := range l { // de la más antigua a la más reciente
		seg := now.Sub(x.at).Seconds()
		margen := 120 + 12*seg
		if seg > 60 {
			margen = math.Inf(1)
		}
		cand := append([]*espera{}, l...)
		sort.SliceStable(cand, func(i, k int) bool { return math.Abs(cand[i].r-x.r) < math.Abs(cand[k].r-x.r) })
		el := []*espera{x}
		t := len(x.uids)
		parejas := 0
		if len(x.uids) > 1 {
			parejas++
		}
		for _, y := range cand {
			if y == x || t+len(y.uids) > n || math.Abs(y.r-x.r) > margen {
				continue
			}
			if len(y.uids) > 1 && parejas == 0 && t%2 == 1 { // un solitario no cabe junto a una pareja ya hecha
				continue
			}
			el = append(el, y)
			t += len(y.uids)
			if t == n {
				return el
			}
		}
		if n == 4 && team == 1 && (t == 3 && seg > 45 || t == 2 && seg > 90) { // «caos» con menos gente si no hay más
			return el
		}
	}
	return nil
}

// repartoEq asigna equipos: las parejas hechas van juntas y los sueltos se equilibran por valoración.
func repartoEq(el []*espera, team int) map[string]int {
	eq := map[string]int{}
	if team == 1 {
		n := 0
		for _, x := range el {
			for _, u := range x.uids {
				eq[u] = n
				n++
			}
		}
		return eq
	}
	sort.SliceStable(el, func(i, k int) bool {
		if len(el[i].uids) != len(el[k].uids) {
			return len(el[i].uids) > len(el[k].uids)
		}
		return el[i].r > el[k].r
	})
	if len(el) == 4 { // mejor con peor
		for i, e := range []int{0, 1, 1, 0} {
			eq[el[i].uids[0]] = e
		}
		return eq
	}
	n := [2]int{}
	for _, x := range el {
		e := 0
		if n[0]+len(x.uids) > team {
			e = 1
		}
		n[e] += len(x.uids)
		for _, u := range x.uids {
			eq[u] = e
		}
	}
	return eq
}

func (a *Anfitrion) empareja() {
	now := time.Now()
	var listos [][]*espera
	a.mu.Lock()
	for _, m := range a.J.C.Pvp.Modes {
		for {
			var l []*espera
			for _, x := range a.cola {
				if x.modo == m.ID {
					l = append(l, x)
				}
			}
			el := grupoJcj(l, m.Team*m.Teams, m.Team, now)
			if el == nil {
				break
			}
			dentro := map[*espera]bool{}
			for _, x := range el {
				dentro[x] = true
			}
			q := a.cola[:0:0]
			for _, x := range a.cola {
				if !dentro[x] {
					q = append(q, x)
				}
			}
			a.cola = q
			listos = append(listos, el)
		}
	}
	a.mu.Unlock()
	for _, el := range listos {
		seguro.Va("enfrenta", func() { a.enfrenta(el) })
	}
}

// enfrenta crea el combate puntuable y convoca a todos.
func (a *Anfitrion) enfrenta(el []*espera) {
	ctx, c := context.WithTimeout(context.Background(), 40*time.Second)
	defer c()
	modo := el[0].modo
	team, _ := a.modoJcj(modo)
	eq := repartoEq(el, team)
	var uids []string
	for u := range eq {
		uids = append(uids, u)
	}
	sort.Strings(uids)
	p := &juego.Plan{Modo: juego.MJcj, Ref: modo, Lvl: a.J.C.Pvp.Norm.Lvl, Max: len(uids), Rank: true, Eq: eq, Seed: juego.Azar().Int63()}
	mal, x, err := a.convoca(ctx, uids, p, nil)
	if err == nil {
		return
	}
	a.J.Log("combate %s: %v", modo, err)
	if x != nil {
		for _, u := range uids {
			x.Abandona(u)
		}
	}
	// quien no tuvo la culpa vuelve al principio de la cola
	a.mu.Lock()
	for _, e := range el {
		ok := true
		for _, u := range e.uids {
			ok = ok && mal[u] == nil
		}
		if ok {
			a.cola = append([]*espera{e}, a.cola...)
		}
	}
	a.mu.Unlock()
	for u, e := range mal {
		t, _ := juego.EsDeJuego(e)
		a.avisaCola([]string{u}, map[string]any{"k": "fuera", "t": t})
	}
}

// convoca crea una partida, mete a todos los jugadores y les avisa. Devuelve quién no ha podido entrar; si no
// quedan participantes suficientes, también un error.
func (a *Anfitrion) convoca(ctx context.Context, uids []string, p *juego.Plan, x *Partida) (map[string]error, *Partida, error) {
	mal := map[string]error{}
	var tomados []string
	defer func() {
		for _, u := range tomados {
			a.libera(u)
		}
	}()
	for _, u := range uids {
		if !a.ocupa(u) {
			mal[u] = no("Ya estás entrando en otra partida")
			continue
		}
		tomados = append(tomados, u)
		if err := a.deja(ctx, u, false); err != nil {
			mal[u] = err
		}
	}
	if len(mal) > 0 {
		return mal, nil, errors2(mal)
	}
	var err error
	if x == nil {
		if x, err = a.crea(p, false); err != nil {
			return mal, nil, err
		}
	}
	var dentro []string
	eqs := map[int]bool{}
	for _, u := range uids {
		if err := a.mete(ctx, u, x); err != nil {
			mal[u] = err
			continue
		}
		dentro = append(dentro, u)
		eqs[p.Eq[u]] = true
	}
	if len(dentro) == 0 || p.Modo == juego.MJcj && len(eqs) < 2 {
		return mal, x, errors2(mal)
	}
	for _, u := range dentro {
		a.J.Ext.Avisa(u, juego.AvPartida, "partida", a.entrada(x))
	}
	return mal, x, nil
}

func errors2(m map[string]error) error {
	for _, e := range m {
		return e
	}
	return no("No se ha podido preparar la partida")
}
