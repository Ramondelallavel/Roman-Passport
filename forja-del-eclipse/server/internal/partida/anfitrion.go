package partida

import (
	"context"
	"encoding/json"
	"errors"
	"sort"
	"sync"
	"time"

	"forja/internal/juego"
	"forja/internal/sim"
)

// Fabrica aloja partidas y salas (en Nakama, cada una es una «match» autoritativa).
type Fabrica interface {
	Aloja(a Alojado) (run string, err error)
}

// Anfitrion sabe qué se está jugando y quién está en cada sitio. Nunca llama a una partida con su candado echado.
type Anfitrion struct {
	J   *juego.Juego
	G   *juego.Guardador
	Fab Fabrica

	mu       sync.Mutex
	partidas map[string]*Partida
	donde    map[string]*Partida // cuenta → partida
	salas    map[string]*Sala    // código → sala
	sala     map[string]*Sala    // cuenta → sala
	ocupado  map[string]bool     // cuentas con una entrada en trámite
	cola     []*espera
	cerrado  bool
}

// Nuevo crea el anfitrión.
func Nuevo(j *juego.Juego, g *juego.Guardador, f Fabrica) *Anfitrion {
	return &Anfitrion{J: j, G: g, Fab: f, partidas: map[string]*Partida{}, donde: map[string]*Partida{}, salas: map[string]*Sala{}, sala: map[string]*Sala{}, ocupado: map[string]bool{}}
}

// Entrada es la partida a la que debe conectarse un jugador.
type Entrada struct {
	Run  string `json:"run"`
	Modo string `json:"modo"`
	Ref  string `json:"ref"`
	Dif  int    `json:"dif"`
}

// Destino es lo que alguien quiere jugar.
type Destino struct {
	Modo   string `json:"modo"`
	Ref    string `json:"ref"`
	Dif    int    `json:"dif"`
	Piso   int    `json:"piso"`
	Con    string `json:"con"`    // unirse a la región de un amigo o compañero
	Priv   bool   `json:"priv"`   // explorar sin desconocidos
	Fuerza bool   `json:"fuerza"` // abandonar la partida en curso
}

func no(t string) error { return &juego.Error{Msg: t} }

// ErrOcupado avisa de que hay una partida a medias: el cliente ofrece volver o abandonarla.
var ErrOcupado error = &juego.Error{Msg: "Tienes una partida en curso", Cod: juego.Ocupado}

func (a *Anfitrion) ocupa(uid string) bool {
	a.mu.Lock()
	defer a.mu.Unlock()
	if a.ocupado[uid] || a.cerrado {
		return false
	}
	a.ocupado[uid] = true
	return true
}

func (a *Anfitrion) libera(uid string) {
	a.mu.Lock()
	delete(a.ocupado, uid)
	a.mu.Unlock()
}

// De devuelve la partida en la que está una cuenta.
func (a *Anfitrion) De(uid string) *Partida {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.donde[uid]
}

// SalaDe devuelve la sala de una cuenta.
func (a *Anfitrion) SalaDe(uid string) *Sala {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.sala[uid]
}

// Juntos indica si dos cuentas van en el mismo grupo.
func (a *Anfitrion) Juntos(x, y string) bool {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.sala[x] != nil && a.sala[x] == a.sala[y]
}

// suelta anota que una cuenta ya no está jugando una partida.
func (a *Anfitrion) suelta(uid string, p *Partida) {
	a.mu.Lock()
	if a.donde[uid] == p {
		delete(a.donde, uid)
	}
	s := a.sala[uid]
	a.mu.Unlock()
	if s != nil {
		s.toca()
	}
}

// cambia avisa de que la ficha de un jugador es distinta: su tarjeta de la sala se vuelve a leer.
func (a *Anfitrion) cambia(uid string) {
	if s := a.SalaDe(uid); s != nil {
		s.renueva(uid)
	}
}

// Equipo avisa de un cambio de equipo, talentos o nivel hecho desde los menús.
func (a *Anfitrion) Equipo(uid string) {
	if p := a.De(uid); p != nil {
		p.Equipo(uid)
	}
	a.cambia(uid)
}

// deja saca a una cuenta de donde esté y espera a que todo su progreso quede guardado.
func (a *Anfitrion) deja(ctx context.Context, uid string, fuerza bool) error {
	_, err := a.retira(ctx, uid, fuerza)
	return err
}

func (a *Anfitrion) retira(ctx context.Context, uid string, fuerza bool) (marca json.RawMessage, err error) {
	if p := a.De(uid); p != nil {
		if !fuerza && !p.Libre() {
			return nil, ErrOcupado
		}
		marca = p.Abandona(uid)
	}
	a.DejaCola(uid)
	ctx, c := context.WithTimeout(ctx, 12*time.Second)
	defer c()
	if err := a.G.Espera(ctx, uid); err != nil {
		return nil, no("El servidor aún está guardando tu progreso. Inténtalo de nuevo en unos segundos")
	}
	return marca, nil
}

func (a *Anfitrion) crea(p *juego.Plan, priv bool) (*Partida, error) {
	x, err := nueva(a, p)
	if err != nil {
		return nil, err
	}
	x.Priv = priv
	run, err := a.Fab.Aloja(x)
	if err != nil {
		return nil, err
	}
	a.mu.Lock()
	a.partidas[run] = x
	a.mu.Unlock()
	return x, nil
}

// Cierra olvida una partida terminada.
func (a *Anfitrion) Cierra(p *Partida) {
	a.mu.Lock()
	delete(a.partidas, p.Run)
	for u, x := range a.donde {
		if x == p {
			delete(a.donde, u)
		}
	}
	a.mu.Unlock()
}

// mete cobra la entrada a una cuenta y le reserva sitio.
func (a *Anfitrion) mete(ctx context.Context, uid string, p *Partida) error {
	f, _, err := a.J.Incorpora(ctx, uid, p.Run, p.P, false)
	if err != nil {
		return err
	}
	if !p.Reserva(uid, f) {
		p.olvida(uid)
		return errLlena
	}
	a.mu.Lock()
	a.donde[uid] = p
	a.mu.Unlock()
	return nil
}

var errLlena = errors.New("la partida se ha cerrado")

// instancia busca sitio en una región o jefe mundial compartidos, o abre una copia nueva.
func (a *Anfitrion) instancia(p *juego.Plan, n int, con string, priv bool) (*Partida, error) {
	if !priv || con != "" {
		if x := a.De(con); x != nil && con != "" && x.P.Modo == p.Modo && x.P.Ref == p.Ref && x.Sitio() >= n {
			return x, nil
		}
		a.mu.Lock()
		var l []*Partida
		for _, x := range a.partidas {
			if x.P.Modo == p.Modo && x.P.Ref == p.Ref && x.P.Ran == p.Ran && x.P.Tramo == p.Tramo && !x.Priv {
				l = append(l, x)
			}
		}
		a.mu.Unlock()
		sort.Slice(l, func(i, k int) bool { return l[i].nace.Before(l[k].nace) })
		var mejor *Partida
		sitio := 1 << 30
		for _, x := range l {
			if s := x.Sitio(); s >= n && s < sitio && x.viva() { // la más concurrida
				mejor, sitio = x, s
			}
		}
		if mejor != nil && !priv {
			return mejor, nil
		}
	}
	return a.crea(p, priv)
}

// viva indica si aún merece la pena unirse (un jefe mundial casi vencido ya no).
func (p *Partida) viva() bool {
	p.mu.Lock()
	defer p.mu.Unlock()
	if m, ok := p.W.Mode.(*sim.ModoJefe); ok {
		return m.Vida() > 0.35 && p.W.T < 420
	}
	return true
}

func compartida(modo string) bool { return modo == juego.MRegion || modo == juego.MMundial }

func (a *Anfitrion) entrada(p *Partida) *Entrada {
	return &Entrada{Run: p.Run, Modo: p.P.Modo, Ref: p.P.Ref, Dif: p.P.Dif}
}

// Juega lleva a un jugador por su cuenta a una partida.
func (a *Anfitrion) Juega(ctx context.Context, uid string, d Destino) (*Entrada, error) {
	if d.Modo == juego.MJcj {
		return nil, no("Busca rival desde el Coliseo")
	}
	if s := a.SalaDe(uid); s != nil && d.Modo != juego.MRegion && s.N() > 1 {
		return nil, no("Estás en un grupo: prepara la partida desde la sala")
	}
	if !a.ocupa(uid) {
		return nil, no("Espera un momento")
	}
	defer a.libera(uid)
	if x := a.yaEsta(uid, d); x != nil {
		return a.entrada(x), nil
	}
	if err := a.deja(ctx, uid, d.Fuerza); err != nil {
		return nil, err
	}
	p := &juego.Plan{Modo: d.Modo, Ref: d.Ref, Dif: d.Dif, Piso: d.Piso}
	if d.Modo != juego.MFosa {
		p.Piso = 0
	}
	if d.Con != "" { // basta con el nivel para reunirse con un amigo en su región
		x := a.De(d.Con)
		if x == nil || x.P.Modo != juego.MRegion {
			return nil, no("Ese jugador no está explorando ninguna región")
		}
		if x.Sitio() < 1 {
			return nil, no("La región de ese jugador está llena")
		}
		p.Modo, p.Ref = x.P.Modo, x.P.Ref
		if err := a.J.Admite(ctx, uid, p); err != nil {
			return nil, err
		}
	} else if err := a.J.Prepara(ctx, uid, p); err != nil {
		return nil, err
	}
	for n := 0; ; n++ {
		var x *Partida
		var err error
		if compartida(p.Modo) {
			x, err = a.instancia(p, 1, d.Con, d.Priv)
		} else {
			x, err = a.crea(p, false)
		}
		if err != nil {
			return nil, err
		}
		if err = a.mete(ctx, uid, x); err == errLlena && n < 3 {
			continue
		} else if err != nil {
			return nil, err
		}
		return a.entrada(x), nil
	}
}

// yaEsta devuelve la región en la que ya se encuentra quien pide viajar a ella. Sacarlo y volver a meterlo en la misma
// partida dejaría a su teléfono, que no ha salido de ella, sin el mando del héroe.
func (a *Anfitrion) yaEsta(uid string, d Destino) *Partida {
	x := a.De(uid)
	if x == nil || d.Fuerza || d.Modo != juego.MRegion || x.P.Modo != juego.MRegion || !x.Admite(uid) {
		return nil
	}
	if d.Con != "" && a.De(d.Con) == x || d.Con == "" && d.Ref == x.P.Ref && d.Priv == x.Priv {
		return x
	}
	return nil
}

// Vuelve indica a qué partida puede regresar una cuenta tras un corte (nil si a ninguna).
func (a *Anfitrion) Vuelve(ctx context.Context, uid string) (*Entrada, error) {
	if p := a.De(uid); p != nil && p.Admite(uid) {
		return a.entrada(p), nil
	}
	x, err := a.J.PartidaActiva(ctx, uid)
	if err != nil || x == nil {
		return nil, err
	}
	a.mu.Lock()
	busy := a.ocupado[uid]
	a.mu.Unlock()
	if busy {
		return nil, nil
	}
	return nil, a.J.Olvida(ctx, uid, x.Partida) // la partida ya no existe
}

// Abandona saca a una cuenta de su partida sin entrar en otra.
func (a *Anfitrion) Abandona(ctx context.Context, uid string) error {
	return a.deja(ctx, uid, true)
}

// Retirada saca a una cuenta de su partida y devuelve el resumen de lo conseguido si era un modo sin final.
func (a *Anfitrion) Retirada(ctx context.Context, uid string) (json.RawMessage, error) {
	return a.retira(ctx, uid, true)
}

// PartidaDe localiza una partida por su identificador.
func (a *Anfitrion) PartidaDe(run string) *Partida {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.partidas[run]
}

// Lugar resume qué está haciendo una cuenta (para la lista de amigos).
type Lugar struct {
	Modo string `json:"modo"`
	Ref  string `json:"ref"`
	Sala string `json:"sala,omitempty"`
}

// Lugares informa de dónde está cada cuenta.
func (a *Anfitrion) Lugares(uids []string) map[string]Lugar {
	a.mu.Lock()
	defer a.mu.Unlock()
	o := map[string]Lugar{}
	for _, u := range uids {
		var l Lugar
		if p := a.donde[u]; p != nil {
			l.Modo, l.Ref = p.P.Modo, p.P.Ref
		}
		if s := a.sala[u]; s != nil && s.Pub {
			l.Sala = s.Cod
		}
		if l != (Lugar{}) {
			o[u] = l
		}
	}
	return o
}

// Carga resume la actividad del servidor.
type Carga struct {
	Partidas int            `json:"partidas"`
	Salas    int            `json:"salas"`
	Jugando  int            `json:"jugando"`
	Cola     int            `json:"cola"`
	Modos    map[string]int `json:"modos"`
	Coste    float64        `json:"coste_ms"` // peor media por paso
	Guarda   int            `json:"guardando"`
}

// Carga mide la actividad del servidor.
func (a *Anfitrion) Carga() Carga {
	a.mu.Lock()
	c := Carga{Partidas: len(a.partidas), Salas: len(a.salas), Jugando: len(a.donde), Cola: len(a.cola), Modos: map[string]int{}}
	var l []*Partida
	for _, p := range a.partidas {
		c.Modos[p.P.Modo]++
		l = append(l, p)
	}
	a.mu.Unlock()
	for _, p := range l {
		c.Coste = max(c.Coste, float64(p.Coste().Microseconds())/1000)
	}
	c.Guarda = a.G.Pendientes()
	return c
}

// Late atiende la cola de rivales; se llama una vez por segundo.
func (a *Anfitrion) Late() { a.empareja() }

// Apaga guarda todo y deja de admitir jugadores.
func (a *Anfitrion) Apaga(tope time.Duration) bool {
	a.mu.Lock()
	a.cerrado = true
	var l []*Partida
	for _, p := range a.partidas {
		l = append(l, p)
	}
	a.mu.Unlock()
	for _, p := range l {
		p.Vuelca()
	}
	return a.G.Termina(tope)
}
