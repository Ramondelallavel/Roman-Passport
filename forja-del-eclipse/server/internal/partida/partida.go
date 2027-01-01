// Package partida une la simulación con los jugadores conectados y con el guardado: entradas, desconexiones,
// regresos, órdenes, reparto de recompensas y cierre. No depende de Nakama, de modo que las pruebas ejecutan
// exactamente el mismo código que el servidor.
package partida

import (
	"context"
	"encoding/json"
	"math"
	"sync"
	"time"

	"forja/internal/juego"
	"forja/internal/red"
	"forja/internal/seguro"
	"forja/internal/sim"
)

// Red entrega mensajes a los jugadores conectados a una partida o a una sala.
type Red interface {
	Manda(uid string, op int64, b []byte)
	Echa(uid string)
}

// Alojado es algo que vive en el servidor con su propio reloj: una partida o una sala.
type Alojado interface {
	Abre(run string, r Red)
	Ritmo() int // pasos por segundo
	Paso() bool // avanza un paso; false = ya se puede cerrar
	Admite(uid string) bool
	Entra(uid string)
	Cae(uid string)
	Mensaje(uid string, op int64, b []byte)
	Vuelca() // apagado ordenado
}

const (
	cadaGuardado = 8.0   // segundos entre guardados corrientes
	minGuardado  = 2.0   // separación mínima entre guardados urgentes
	sitio        = 180.0 // cuánto se guarda el sitio de un desconectado
	sitioRegion  = 90.0
	afkCerrada   = 180.0 // expulsión por inactividad
	afkRegion    = 600.0
	afkJcj       = 45.0
	despedida    = 90.0 // cuánto permanece abierta una partida terminada
	reservaDur   = 60 * time.Second
	esperaGrupo  = 15.0 // margen para que carguen todos los convocados
)

type hueco struct {
	uid     string
	f       *juego.Ficha
	u       *sim.Unit
	l       *juego.Libro
	e       *red.Enlace // nil mientras está desconectado
	con     bool
	ver     int
	vuelo   int     // guardados sin confirmar
	ult     float64 // último guardado
	act     float64 // última acción real
	aviso   bool    // ya se le ha avisado de su inactividad
	recarga bool    // su equipo ha cambiado fuera de la partida
	final   []byte  // resumen final, por si vuelve a conectarse
	marca   []byte  // resumen de quien se retira de un modo sin final
	cubo    float64 // caudal de órdenes disponible
	cuboAt  float64
	chat    float64
	res     float64
	grupo   bool // se le han enviado posiciones de compañeros
}

// Partida es una partida en curso.
type Partida struct {
	A        *Anfitrion
	Run      string // identificador de la partida (el de Nakama)
	hayGrupo bool
	P        *juego.Plan
	W        *sim.World
	R        *juego.Reparto
	Red      Red

	mu      sync.Mutex
	hs      map[string]*hueco
	orden   []*hueco
	res     map[string]*reserva
	Priv    bool           // instancia privada: no se ofrece a desconocidos
	rivales []*juego.Rival // JcJ: resultado definitivo
	todos   map[string]*juego.Rival
	mq      sync.Mutex
	vueltos []func()
	muerta  bool    // no habrá más pasos
	cerrada bool    // el desenlace ya se ha repartido
	finT    float64 // reloj tras el desenlace
	reloj   float64
	vacia   float64
	espera  float64
	nace    time.Time
	coste   time.Duration // tiempo de cálculo acumulado
	pasos   int64
}

// reserva es el sitio de quien ya ha pagado la entrada y está cargando.
type reserva struct {
	f  *juego.Ficha
	at time.Time
}

func nueva(a *Anfitrion, p *juego.Plan) (*Partida, error) {
	w, err := a.J.Simula(p)
	if err != nil {
		return nil, err
	}
	x := &Partida{A: a, P: p, W: w, hs: map[string]*hueco{}, res: map[string]*reserva{}, todos: map[string]*juego.Rival{}, nace: time.Now()}
	return x, nil
}

// Abre da nombre a la partida y la pone en marcha.
func (p *Partida) Abre(run string, r Red) {
	p.mu.Lock()
	defer p.mu.Unlock()
	p.Run, p.Red = run, r
	p.R = p.A.J.NuevoReparto(run, p.P, p.W)
	p.R.Juntos = p.A.Juntos
}

// Ritmo son los pasos por segundo.
func (p *Partida) Ritmo() int { return int(math.Round(1 / sim.DT)) }

// Reserva guarda sitio a un jugador que ya ha pagado su entrada.
func (p *Partida) Reserva(uid string, f *juego.Ficha) bool {
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.cerrada || p.W.End != nil {
		return false
	}
	p.res[uid] = &reserva{f, time.Now()}
	p.vacia = 0
	return true
}

// Admite indica si un jugador tiene sitio en la partida.
func (p *Partida) Admite(uid string) bool {
	p.mu.Lock()
	defer p.mu.Unlock()
	return p.hs[uid] != nil || p.res[uid] != nil && !p.cerrada
}

// encola deja un trabajo para el próximo paso de la partida; si ya no habrá más pasos, se hace en el acto.
func (p *Partida) encola(f func()) {
	p.mq.Lock()
	if !p.muerta {
		p.vueltos = append(p.vueltos, f)
		p.mq.Unlock()
		return
	}
	p.mq.Unlock()
	p.mu.Lock()
	defer p.mu.Unlock()
	f()
}

// muere atiende lo que quedara en la cola cuando la partida no va a dar más pasos (con p.mu tomado).
func (p *Partida) muere() {
	p.mq.Lock()
	l := p.vueltos
	p.vueltos, p.muerta = nil, true
	p.mq.Unlock()
	for _, f := range l {
		f()
	}
}

// entrega hace llegar unos cambios de la cuenta a su dueño: por la partida si sigue en ella o como aviso si no.
func (p *Partida) entrega(h *hueco, s *juego.Sinc) {
	if s == nil {
		return
	}
	if p.hs[h.uid] != h {
		p.A.J.Ext.Avisa(h.uid, juego.AvDatos, "datos", s)
	} else if h.con { // quien está desconectado pedirá el estado completo al volver
		p.Red.Manda(h.uid, red.OpDatos, red.JSON(s))
	}
}

func (p *Partida) recogeVueltos() {
	p.mq.Lock()
	l := p.vueltos
	p.vueltos = nil
	p.mq.Unlock()
	for _, f := range l {
		f()
	}
}

// Dentro indica si una cuenta tiene sitio en la partida.
func (p *Partida) Dentro(uid string) bool {
	p.mu.Lock()
	defer p.mu.Unlock()
	return p.hs[uid] != nil
}

// Sitio indica cuántos huecos libres quedan.
func (p *Partida) Sitio() int {
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.W.End != nil || p.cerrada {
		return 0
	}
	return p.P.Max - len(p.hs) - len(p.res)
}

// Libre indica si se puede salir sin perder nada: regiones y partidas ya terminadas.
func (p *Partida) Libre() bool {
	p.mu.Lock()
	defer p.mu.Unlock()
	return p.P.Modo == juego.MRegion || p.cerrada || p.W.End != nil
}

// Entra incorpora a un jugador con sitio reservado, o le devuelve el control si ya estaba.
func (p *Partida) Entra(uid string) {
	p.mu.Lock()
	defer p.mu.Unlock()
	h := p.hs[uid]
	if h == nil {
		x := p.res[uid]
		delete(p.res, uid)
		if x == nil || p.cerrada {
			p.Red.Echa(uid)
			return
		}
		f := x.f
		h = &hueco{uid: uid, f: f, ult: p.reloj, act: p.W.T, cubo: 10, chat: -9}
		h.u = p.W.AddPlayer(f.S)
		if p.P.Modo != juego.MJcj {
			h.l = p.R.Entra(h.u, f)
		} else {
			p.todos[uid] = &juego.Rival{UID: uid, H: f.H, Nick: f.Nick, Eq: p.P.Eq[uid]}
		}
		p.hs[uid] = h
		p.orden = append(p.orden, h)
	} else if h.u.P.Gone {
		p.W.Rejoin(h.u)
	}
	h.con, h.act, h.aviso, h.res = true, p.W.T, false, 0
	p.sincroniza(h)
	if h.final != nil {
		p.Red.Manda(h.uid, red.OpFin, h.final)
	}
}

// sincroniza envía el mapa y el estado completo a un jugador.
func (p *Partida) sincroniza(h *hueco) {
	p.Red.Manda(h.uid, red.OpMapa, red.JSON(red.Mapa(p.W, h.u)))
	h.ver = p.W.MapVer
	h.e = red.Nuevo(p.W, h.u)
	if h.l != nil {
		p.Red.Manda(h.uid, red.OpDatos, red.JSON(map[string]any{"xp": []int64{int64(h.l.Lvl), h.l.XP}}))
	}
	if !p.cerrada {
		p.Red.Manda(h.uid, red.OpTick, h.e.Paquete(p.W))
	}
}

// Cae marca a un jugador como desconectado; su sitio se conserva un tiempo.
func (p *Partida) Cae(uid string) {
	p.mu.Lock()
	defer p.mu.Unlock()
	h := p.hs[uid]
	if h == nil || !h.con {
		return
	}
	h.con, h.e = false, nil
	p.W.Leave(h.u)
	p.guarda(h) // lo ganado hasta ahora queda a salvo
}

// Abandona retira a un jugador de la partida para siempre.
// En los modos sin final devuelve el resumen de lo conseguido.
func (p *Partida) Abandona(uid string) json.RawMessage {
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.res[uid] != nil {
		delete(p.res, uid)
		p.olvida(uid)
		p.A.suelta(uid, p)
	}
	if h := p.hs[uid]; h != nil {
		p.Red.Echa(uid)
		p.quita(h, true)
		return h.marca
	}
	return nil
}

func (p *Partida) quita(h *hueco, huye bool) {
	if p.hs[h.uid] != h {
		return
	}
	var fin *Final
	if c, ok := p.W.Mode.(sim.ConMarca); ok && h.l != nil && p.W.End == nil && !p.cerrada {
		if f, ok := c.Marca(p.W); ok {
			p.R.Retira(h.u, f)
			fin = p.final(h, &f)
		}
	}
	delete(p.hs, h.uid)
	for i, x := range p.orden {
		if x == h {
			p.orden = append(p.orden[:i:i], p.orden[i+1:]...)
			break
		}
	}
	if h.l != nil {
		if l, x, seq := p.R.Sale(h.u); l != nil {
			uid := h.uid
			if fin != nil {
				h.marca = red.JSON(fin)
			}
			p.A.G.Manda(&juego.Guardado{UID: uid, Run: p.Run, H: h.f.H, P: p.P, Seq: seq, Lote: x, Fin: func(v *juego.Vuelto) {
				if v.S != nil { // ya no está en la partida: los cambios le llegan como aviso
					p.A.J.Ext.Avisa(uid, juego.AvDatos, "datos", v.S)
				}
			}})
		}
	} else if !p.cerrada {
		if r := p.todos[h.uid]; r != nil {
			r.Huye = huye
		}
		p.olvida(h.uid)
	}
	p.W.Drop(h.u)
	p.A.suelta(h.uid, p)
}

func (p *Partida) olvida(uid string) {
	run := p.Run
	seguro.Va("olvida", func() {
		ctx, c := context.WithTimeout(context.Background(), 20*time.Second)
		defer c()
		if err := p.A.J.Olvida(ctx, uid, run); err != nil {
			p.A.J.Log("olvida %s: %v", uid, err)
		}
	})
}

// guarda envía a la base de datos lo pendiente de un jugador (uno en vuelo como mucho).
func (p *Partida) guarda(h *hueco) {
	if h.l == nil || h.vuelo > 0 || p.cerrada {
		return
	}
	x, seq := p.R.Toma(h.l)
	h.ult = p.reloj
	h.vuelo++
	p.A.G.Manda(&juego.Guardado{UID: h.uid, Run: p.Run, H: h.f.H, P: p.P, Seq: seq, Lote: x, Fin: func(v *juego.Vuelto) {
		p.encola(func() { p.vuelve(h, v) })
	}})
}

// vuelve aplica el resultado de un guardado.
func (p *Partida) vuelve(h *hueco, v *juego.Vuelto) {
	h.vuelo--
	p.entrega(h, v.S)
	if p.hs[h.uid] != h {
		return
	}
	if v.Err != nil {
		p.avisa(h, "guardado", "No se ha podido guardar parte de tu progreso")
		return
	}
	if h.l == nil || v.Lvl == 0 {
		return
	}
	if v.F == nil {
		p.R.Nivela(h.l, v.Lvl, v.XP)
		return
	}
	antes := h.u.Lvl
	h.f = v.F
	p.R.Refresca(h.l, v.F)
	p.W.SetSheet(h.u, v.F.S)
	p.A.cambia(h.uid)
	if v.F.Lvl > antes {
		if h.u.Alive() {
			h.u.HP = h.u.MaxHP
		}
		p.W.Todos("nv", h.u.ID, v.F.Lvl)
	}
}

func (p *Partida) avisa(h *hueco, k, txt string) {
	if h.con {
		p.Red.Manda(h.uid, red.OpAviso, red.JSON(map[string]string{"k": k, "t": txt}))
	}
}

// Equipo avisa de que un jugador ha cambiado su equipo o sus talentos desde los menús.
func (p *Partida) Equipo(uid string) {
	p.mu.Lock()
	defer p.mu.Unlock()
	if h := p.hs[uid]; h != nil && h.l != nil {
		h.recarga = true
	}
}

// Paso avanza un tic (20 por segundo). Devuelve false cuando la partida ya puede cerrarse.
func (p *Partida) Paso() bool {
	p.mu.Lock()
	defer p.mu.Unlock()
	t0 := time.Now()
	defer func() { p.coste += time.Since(t0); p.pasos++ }()
	p.recogeVueltos()
	p.reloj += sim.DT
	p.caducan()
	if p.cerrada {
		p.finT += sim.DT
		for _, h := range append([]*hueco{}, p.orden...) {
			if !h.con {
				h.res += sim.DT
			}
			if !h.con && h.vuelo == 0 && h.res > 40 { // margen para volver y ver el resumen
				p.quita(h, false)
			}
		}
		if len(p.orden) == 0 && p.finT > 2 || p.finT > despedida && (!p.guardando() || p.finT > despedida+600) {
			for _, h := range append([]*hueco{}, p.orden...) {
				p.Red.Echa(h.uid)
				p.quita(h, false)
			}
			p.muere()
			return false
		}
		return true
	}
	w := p.W
	if len(p.orden) == 0 {
		if len(p.res) > 0 {
			return true
		}
		if p.vacia += sim.DT; p.vacia > 30 {
			p.cerrada = true
			p.muere()
			return false
		}
		return true // nadie dentro: no se gasta cálculo
	}
	p.vacia = 0
	conectados := 0
	for _, h := range p.orden {
		if h.con {
			conectados++
		}
	}
	if conectados == 0 { // todos desconectados: la partida queda en pausa hasta que alguien vuelva
		for _, h := range append([]*hueco{}, p.orden...) {
			p.tope(h)
		}
		return true
	}
	if len(p.res) > 0 && w.Tick == 0 && p.P.Modo != juego.MRegion && p.P.Modo != juego.MMundial {
		if p.espera += sim.DT; p.espera < esperaGrupo {
			return true // se espera a que carguen todos los convocados
		}
	}
	w.Step()
	if w.Tick%20 == 10 {
		p.companeros()
	}
	p.R.Lee()
	w.Notes = w.Notes[:0]
	p.ofrendas()
	fin := w.End != nil
	if fin {
		p.R.Acaba()
	}
	for _, h := range p.orden {
		if h.e == nil {
			continue
		}
		if h.ver != w.MapVer {
			h.ver = w.MapVer
			p.Red.Manda(h.uid, red.OpMapa, red.JSON(red.Mapa(w, h.u)))
		}
		h.e.Recoge(w)
		if w.Tick%2 == 0 || fin {
			p.Red.Manda(h.uid, red.OpTick, h.e.Paquete(w))
		}
	}
	w.Out = w.Out[:0]
	if fin {
		p.termina()
		return true
	}
	for _, h := range append([]*hueco{}, p.orden...) {
		p.cuida(h)
	}
	return true
}

// companeros cuenta a cada jugador dónde están los suyos, aunque no los tenga a la vista:
// [cuenta, apodo, clase, nivel, x, y, vida %, estado (0 bien, 1 caído, 2 muerto, 3 sin conexión)].
func (p *Partida) companeros() {
	if len(p.orden) < 2 && !p.hayGrupo || p.P.Modo == juego.MJcj {
		return
	}
	p.hayGrupo = false
	abierta := compartida(p.P.Modo)
	for _, h := range p.orden {
		if !h.con {
			continue
		}
		l := []any{}
		for _, o := range p.orden {
			if o == h || abierta && !p.A.Juntos(h.uid, o.uid) {
				continue
			}
			st := 0
			switch {
			case !o.con:
				st = 3
			case o.u.Dead:
				st = 2
			case o.u.Down:
				st = 1
			}
			l = append(l, []any{o.uid, o.f.Nick, o.u.P.S.Class.ID, o.u.Lvl, math.Round(o.u.Pos.X), math.Round(o.u.Pos.Y), int(100 * o.u.HP / math.Max(1, o.u.MaxHP)), st})
		}
		if len(l) > 0 || h.grupo {
			p.W.Para(h.u, "gp", l)
		}
		h.grupo = len(l) > 0
		p.hayGrupo = p.hayGrupo || h.grupo
	}
}

// guardando indica si a alguien que sigue conectado le falta la confirmación de lo ganado.
func (p *Partida) guardando() bool {
	for _, h := range p.orden {
		if h.con && h.vuelo > 0 {
			return true
		}
	}
	return false
}

// caducan anula las reservas de quien no ha llegado a entrar.
func (p *Partida) caducan() {
	for uid, x := range p.res {
		if time.Since(x.at) > reservaDur {
			delete(p.res, uid)
			p.olvida(uid)
			p.A.suelta(uid, p)
		}
	}
}

// tope retira a quien lleva demasiado tiempo desconectado.
func (p *Partida) tope(h *hueco) bool {
	if h.con {
		return false
	}
	h.res += sim.DT // tiempo real fuera: el reloj de la simulación puede estar en pausa
	t := sitio
	if p.P.Modo == juego.MRegion {
		t = sitioRegion
	}
	if h.res > t {
		p.quita(h, true)
		return true
	}
	return false
}

// cuida atiende el guardado, la inactividad y los cambios de equipo de un jugador.
func (p *Partida) cuida(h *hueco) {
	w := p.W
	if p.tope(h) {
		return
	}
	if h.con {
		h.res = 0
		if !h.u.Alive() { // quien espera a que lo levanten no está inactivo
			h.act = w.T
		}
		lim := afkCerrada
		switch p.P.Modo {
		case juego.MRegion:
			lim = afkRegion
		case juego.MJcj:
			lim = afkJcj
		}
		if q := w.T - h.act; q > lim {
			p.avisa(h, "afk", "Has salido por inactividad")
			p.Red.Echa(h.uid)
			p.quita(h, true)
			return
		} else if q > lim-20 && !h.aviso {
			h.aviso = true
			p.avisa(h, "inactivo", "¿Sigues ahí? Saldrás en 20 segundos")
		}
	}
	if h.l == nil || h.vuelo > 0 {
		return
	}
	if h.recarga && w.T-h.u.LastHit > 3 && w.T-h.u.LastHurt > 3 {
		h.recarga = false
		h.vuelo++
		p.A.G.Manda(&juego.Guardado{UID: h.uid, Run: p.Run, H: h.f.H, P: p.P, Fin: func(v *juego.Vuelto) {
			p.encola(func() { p.vuelve(h, v) })
		}})
		return
	}
	if d := p.reloj - h.ult; d >= cadaGuardado || h.l.Urge && d >= minGuardado {
		p.guarda(h)
	}
}

// ofrendas cobra los materiales que piden los altares secretos.
func (p *Partida) ofrendas() {
	l := p.R.Pide
	p.R.Pide = nil
	m, ok := p.W.Mode.(*sim.ModoRegion)
	if !ok {
		return
	}
	for _, x := range l {
		x := x
		b := p.R.Libro(x.U)
		if b == nil {
			continue
		}
		uid := b.F.UID
		h := p.hs[uid]
		if h == nil {
			continue
		}
		seguro.Va("ofrenda", func() {
			ctx, c := context.WithTimeout(context.Background(), 20*time.Second)
			defer c()
			s, err := p.A.J.Ofrenda(ctx, uid, x.Sec)
			if _, j := juego.EsDeJuego(err); err != nil && !j {
				p.A.J.Log("ofrenda de %s: %v", uid, err)
			}
			p.encola(func() {
				p.entrega(h, s)
				m.Ofrenda(p.W, x.U, x.Sec, err == nil)
			})
		})
	}
}

// Final es el resumen que recibe cada jugador al terminar.
type Final struct {
	Ok     bool           `json:"ok"`
	Why    string         `json:"why"`
	T      float64        `json:"t"`
	Medal  int            `json:"medal"`
	Score  int            `json:"score"`
	Modo   string         `json:"modo"`
	Ref    string         `json:"ref"`
	Dif    int            `json:"dif"`
	Tot    any            `json:"tot,omitempty"`
	Grupo  []Companero    `json:"grupo,omitempty"`
	Riv    []*juego.Rival `json:"riv,omitempty"`
	Eq     int            `json:"eq"`
	Lvl    int            `json:"lvl"`
	Perder bool           `json:"perdido,omitempty"` // no se pudo confirmar el guardado
}

// Companero es la actuación de cada miembro del grupo.
type Companero struct {
	Nick  string  `json:"n"`
	Clase string  `json:"c"`
	Lvl   int     `json:"l"`
	Dano  float64 `json:"d"`
	Cura  float64 `json:"h"`
	Tomo  float64 `json:"r"`
	Bajas int     `json:"k"`
	Caid  int     `json:"m"`
	Rean  int     `json:"rv"`
	Yo    bool    `json:"yo,omitempty"`
}

func (p *Partida) final(h *hueco, f *sim.Fin) *Final {
	x := &Final{Ok: f.Ok, Why: f.Why, T: math.Round(f.T*10) / 10, Medal: f.Medal, Score: f.Score, Modo: p.P.Modo, Ref: p.P.Ref, Dif: p.P.Dif, Lvl: h.u.Lvl}
	if h.l != nil {
		x.Tot, x.Lvl = &h.l.Tot, h.l.Lvl
	}
	for _, o := range p.orden {
		n := &o.u.P.N
		x.Grupo = append(x.Grupo, Companero{o.f.Nick, o.u.P.S.Class.ID, o.u.Lvl, math.Round(n.Dmg), math.Round(n.Healed), math.Round(n.Taken), n.Kills, n.Deaths, n.Revives, o == h})
	}
	return x
}

func (p *Partida) despide(h *hueco, f *Final) {
	h.final = red.JSON(f)
	if h.con && p.hs[h.uid] == h {
		p.Red.Manda(h.uid, red.OpFin, h.final)
	}
	if s := p.A.SalaDe(h.uid); s != nil {
		s.toca()
	}
}

// termina reparte el desenlace y avisa a todos cuando su progreso está guardado.
func (p *Partida) termina() {
	if p.P.Modo == juego.MJcj {
		p.terminaJcj()
		return
	}
	if fr, parte := p.R.Asalto(); fr > 0 {
		seguro.Va("asalto", func() {
			p.insiste("asalto", func(ctx context.Context) error {
				return p.A.J.DanoJefeGremio(ctx, p.P.Gid, p.P.Ref, p.P.Sem, fr, parte)
			})
		})
	}
	for _, h := range p.orden {
		h := h
		x, seq := p.R.Toma(h.l)
		x.Vac = false
		fin := p.final(h, p.W.End)
		h.vuelo++
		p.A.G.Manda(&juego.Guardado{UID: h.uid, Run: p.Run, H: h.f.H, P: p.P, Seq: seq, Lote: x, Fin: func(v *juego.Vuelto) {
			p.encola(func() {
				h.vuelo--
				p.entrega(h, v.S)
				if v.Lvl > 0 {
					fin.Lvl = v.Lvl
				}
				fin.Perder = v.Err != nil
				p.despide(h, fin)
			})
		}})
	}
	p.cerrada = true
}

func (p *Partida) terminaJcj() {
	m := p.W.Mode.(*sim.ModoDuelo)
	pts := func(r *juego.Rival) int {
		if r.Huye && m.Marc != nil && r.Eq != p.W.End.Team {
			return -1
		}
		if r.Eq >= 0 && r.Eq < len(m.Marc) {
			return m.Marc[r.Eq]
		}
		return 0
	}
	var l []*juego.Rival
	for _, r := range p.todos {
		r.Bajas, r.Caidas = m.Kills[r.UID], m.Muertes[r.UID]
		r.Puesto = 1
		l = append(l, r)
	}
	for _, r := range l { // puesto por equipos: 1 + equipos que quedan por delante
		if r.Eq == p.W.End.Team {
			continue
		}
		r.Puesto = 2
		visto := map[int]bool{r.Eq: true, p.W.End.Team: true}
		for _, o := range l {
			if !visto[o.Eq] && pts(o) > pts(r) {
				visto[o.Eq] = true
				r.Puesto++
			}
		}
	}
	p.rivales = l
	p.cerrada = true
	for _, h := range p.orden {
		h.vuelo++
	}
	seguro.Va("jcj", func() {
		p.insiste("jcj", func(ctx context.Context) error { return p.A.J.TerminaJcj(ctx, p.Run, p.P, l) })
		for _, r := range l {
			p.insiste("olvida", func(ctx context.Context) error { return p.A.J.Olvida(ctx, r.UID, p.Run) })
		}
		p.encola(func() {
			for _, h := range p.orden {
				h.vuelo--
				f := p.final(h, p.W.End)
				f.Riv, f.Eq = l, p.P.Eq[h.uid]
				f.Ok = f.Eq == p.W.End.Team
				p.despide(h, f)
			}
		})
	})
}

// insiste repite una escritura hasta que se confirma.
func (p *Partida) insiste(que string, f func(context.Context) error) {
	p.A.G.Ocupa(1)
	defer p.A.G.Ocupa(-1)
	for n := 0; n < 40; n++ {
		ctx, c := context.WithTimeout(context.Background(), 20*time.Second)
		err := f(ctx)
		c()
		if err == nil {
			return
		}
		if _, ok := juego.EsDeJuego(err); ok || n == 39 {
			p.A.J.Log("%s de %s: %v", que, p.Run, err)
			return
		}
		time.Sleep(min(10*time.Second, time.Duration(200<<min(n, 6))*time.Millisecond))
	}
}

// ---- Mensajes ----

type orden struct {
	K string  `json:"k"`
	A int     `json:"a"`
	T string  `json:"t"`
	X float64 `json:"x"`
	Y float64 `json:"y"`
}

// Mensaje procesa lo que envía un jugador.
func (p *Partida) Mensaje(uid string, op int64, b []byte) {
	p.mu.Lock()
	defer p.mu.Unlock()
	h := p.hs[uid]
	if h == nil || !h.con {
		return
	}
	switch op {
	case red.OpInput:
		if p.cerrada {
			return
		}
		for _, in := range red.LeeInputs(b) {
			if in.MX != 0 || in.MY != 0 || in.Slot >= 0 {
				h.act, h.aviso = p.W.T, false
			}
			p.W.Push(h.u, in)
		}
		return
	case red.OpPing:
		if len(b) <= 16 {
			p.Red.Manda(uid, red.OpPing, b)
		}
		return
	case red.OpCmd:
	default:
		return
	}
	h.cubo = math.Min(12, h.cubo+(p.reloj-h.cuboAt)*4)
	h.cuboAt = p.reloj
	if h.cubo < 1 || len(b) > 2048 {
		return
	}
	h.cubo--
	var o orden
	if json.Unmarshal(b, &o) != nil {
		return
	}
	w := p.W
	switch o.K {
	case "listo":
		h.u.P.Ready = true
	case "salir":
		p.Red.Echa(uid)
		p.quita(h, true)
	case "res":
		p.sincroniza(h)
	case "don":
		h.act = w.T
		w.Pick(h.u, o.A)
	case "viaja":
		h.act = w.T
		if m, ok := w.Mode.(*sim.ModoRegion); ok {
			if t := m.Viaja(w, h.u, o.A); t != "" {
				w.Para(h.u, "msg", t, "error")
			}
		}
	case "gesto":
		if o.A >= 0 && o.A < 12 && p.reloj-h.chat > 0.8 {
			h.chat = p.reloj
			w.Todos("em", h.u.ID, o.A)
		}
	case "marca":
		if q := (sim.V{X: o.X, Y: o.Y}); !math.IsNaN(o.X+o.Y) && w.M.In(int(o.X), int(o.Y)) {
			w.Todos("mk", h.u.ID, q)
		}
	case "chat":
		t := juego.LimpiaTexto(o.T, 140)
		if t == "" || p.reloj-h.chat < 0.8 {
			return
		}
		if h.f.Muda {
			w.Para(h.u, "msg", "No puedes escribir en el chat", "error")
			return
		}
		h.chat = p.reloj
		w.Todos("tx", h.u.ID, h.f.Nick, juego.Censura(t))
	}
}

// Vuelca guarda lo pendiente de todos (apagado ordenado del servidor).
func (p *Partida) Vuelca() {
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.cerrada {
		return
	}
	for _, h := range append([]*hueco{}, p.orden...) {
		p.avisa(h, "cierre", "El servidor se reinicia. Tu progreso está a salvo")
		p.quita(h, false)
	}
	p.res = map[string]*reserva{}
	p.cerrada = true
	p.muere()
}

// Coste es el tiempo medio de cálculo por tic.
func (p *Partida) Coste() time.Duration {
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.pasos == 0 {
		return 0
	}
	return p.coste / time.Duration(p.pasos)
}
