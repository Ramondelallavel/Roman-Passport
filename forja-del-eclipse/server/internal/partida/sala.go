package partida

import (
	"context"
	"encoding/json"
	"math"
	"math/rand"
	"sort"
	"strings"
	"sync"
	"time"

	"forja/internal/juego"
	"forja/internal/red"
	"forja/internal/seguro"
)

const (
	salaMax   = 4
	salaRitmo = 4
	salaSitio = 75.0 // segundos que se conserva el sitio de un desconectado
)

// Miembro es un jugador dentro de una sala.
type Miembro struct {
	*juego.Tarjeta
	Ok    bool   `json:"ok"`  // preparado
	Con   bool   `json:"con"` // conectado
	Eq    int    `json:"eq"`  // equipo en los combates amistosos
	En    string `json:"en,omitempty"`
	fuera float64
	chat  float64
	cubo  float64
	at    float64
}

// Sala es un grupo de hasta cuatro jugadores que se mantiene de una partida a otra.
type Sala struct {
	A   *Anfitrion
	Cod string
	Run string
	Pub bool
	Red Red

	mu      sync.Mutex
	ms      []*Miembro
	jefe    string
	act     Destino
	est     string // "", "inicia"
	sucia   bool
	reloj   float64
	vacia   float64
	res     map[string]*reservaSala
	mq      sync.Mutex
	vueltos []func()
	cerrada bool
}

type reservaSala struct {
	t  *juego.Tarjeta
	at time.Time
}

const letras = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

func codigo(r *rand.Rand) string {
	b := make([]byte, 5)
	for i := range b {
		b[i] = letras[r.Intn(len(letras))]
	}
	return string(b)
}

// vale comprueba que la actividad elegida existe.
func (a *Anfitrion) vale(d *Destino) bool {
	ct := a.J.C
	d.Con, d.Priv, d.Fuerza = "", false, false
	if d.Dif < 0 || d.Dif >= len(ct.Diffs) || d.Piso < 0 || d.Piso > 9999 {
		return false
	}
	jefe := func(k string) bool { b := ct.Bosses[d.Ref]; return b != nil && b.Kind == k }
	switch d.Modo {
	case "":
		*d = Destino{}
		return true
	case juego.MRegion:
		return ct.RegionBy[d.Ref] != nil
	case juego.MMazmorra:
		return ct.Dungeons[d.Ref] != nil
	case juego.MAltar:
		return jefe("region")
	case juego.MSecreto:
		return jefe("secreto")
	case juego.MEvento:
		return jefe("evento")
	case juego.MMundial:
		return jefe("mundial")
	case juego.MGremio:
		return jefe("gremio")
	case juego.MArena:
		for _, g := range ct.Regions {
			if g.Arena.ID == d.Ref {
				return true
			}
		}
	case juego.MFosa:
		d.Ref = "fosa"
		return true
	case juego.MJcj:
		t, _ := a.modoJcj(d.Ref)
		return t > 0
	}
	return false
}

// CreaSala abre una sala y reserva el sitio del líder.
func (a *Anfitrion) CreaSala(ctx context.Context, uid string, d Destino, pub bool) (*Sala, error) {
	if !a.vale(&d) {
		return nil, no("Esa actividad no existe")
	}
	t, err := a.J.Tarjeta(ctx, uid)
	if err != nil {
		return nil, err
	}
	a.DejaSala(uid)
	s := &Sala{A: a, Pub: pub, jefe: uid, act: d, res: map[string]*reservaSala{uid: {t, time.Now()}}}
	r := juego.Azar()
	a.mu.Lock()
	if a.cerrado {
		a.mu.Unlock()
		return nil, no("El servidor se está reiniciando")
	}
	for s.Cod = codigo(r); a.salas[s.Cod] != nil; {
		s.Cod = codigo(r)
	}
	a.salas[s.Cod] = s
	a.sala[uid] = s
	a.mu.Unlock()
	if _, err = a.Fab.Aloja(s); err != nil {
		a.CierraSala(s)
		return nil, err
	}
	return s, nil
}

// EntraSala reserva sitio en una sala por su código.
func (a *Anfitrion) EntraSala(ctx context.Context, uid, cod string) (*Sala, error) {
	cod = strings.ToUpper(strings.TrimSpace(cod))
	a.mu.Lock()
	s := a.salas[cod]
	mia := a.sala[uid]
	a.mu.Unlock()
	if s == nil {
		return nil, no("No hay ninguna sala con ese código")
	}
	if s == mia {
		return s, nil
	}
	t, err := a.J.Tarjeta(ctx, uid)
	if err != nil {
		return nil, err
	}
	a.DejaCola(uid)
	a.DejaSala(uid)
	s.mu.Lock()
	if s.cerrada || len(s.ms)+len(s.res) >= salaMax {
		s.mu.Unlock()
		return nil, no("La sala está completa")
	}
	s.res[uid] = &reservaSala{t, time.Now()}
	s.mu.Unlock()
	a.mu.Lock()
	a.sala[uid] = s
	a.mu.Unlock()
	return s, nil
}

// DejaSala saca a una cuenta de su sala.
func (a *Anfitrion) DejaSala(uid string) {
	if s := a.SalaDe(uid); s != nil {
		s.mu.Lock()
		s.quita(uid, "")
		s.mu.Unlock()
	}
}

// CierraSala olvida una sala vacía o que ha fallado.
func (a *Anfitrion) CierraSala(s *Sala) {
	a.mu.Lock()
	delete(a.salas, s.Cod)
	for u, x := range a.sala {
		if x == s {
			delete(a.sala, u)
		}
	}
	a.mu.Unlock()
}

// SalaVista es una sala en el listado público.
type SalaVista struct {
	Cod  string  `json:"cod"`
	Jefe string  `json:"jefe"`
	Act  Destino `json:"act"`
	N    int     `json:"n"`
	Lvl  int     `json:"l"`
}

// Salas lista las salas públicas con sitio libre, primero las de la actividad pedida.
func (a *Anfitrion) Salas(modo, ref string) []SalaVista {
	a.mu.Lock()
	var l []*Sala
	for _, s := range a.salas {
		l = append(l, s)
	}
	a.mu.Unlock()
	o := []SalaVista{}
	for _, s := range l {
		s.mu.Lock()
		if s.Pub && !s.cerrada && len(s.ms) > 0 && len(s.ms)+len(s.res) < salaMax && s.est == "" {
			v := SalaVista{Cod: s.Cod, Act: s.act, N: len(s.ms)}
			for _, m := range s.ms {
				if m.UID == s.jefe {
					v.Jefe, v.Lvl = m.Nick, m.Lvl
				}
			}
			if modo == "" || s.act.Modo == modo && (ref == "" || s.act.Ref == ref) {
				o = append(o, v)
			}
		}
		s.mu.Unlock()
	}
	sort.Slice(o, func(i, k int) bool {
		if o[i].N != o[k].N {
			return o[i].N > o[k].N
		}
		return o[i].Cod < o[k].Cod
	})
	if len(o) > 40 {
		o = o[:40]
	}
	return o
}

// Rapida une al jugador a una sala pública con la misma actividad o abre una nueva.
func (a *Anfitrion) Rapida(ctx context.Context, uid string, d Destino) (*Sala, error) {
	if !a.vale(&d) || d.Modo == "" {
		return nil, no("Elige antes una actividad")
	}
	for _, v := range a.Salas(d.Modo, d.Ref) {
		if v.Act.Dif != d.Dif {
			continue
		}
		if s, err := a.EntraSala(ctx, uid, v.Cod); err == nil {
			return s, nil
		}
	}
	return a.CreaSala(ctx, uid, d, true)
}

// ---- Vida de la sala ----

// Abre da nombre a la sala.
func (s *Sala) Abre(run string, r Red) {
	s.mu.Lock()
	s.Run, s.Red = run, r
	s.mu.Unlock()
}

// Ritmo son los pasos por segundo.
func (s *Sala) Ritmo() int { return salaRitmo }

func (s *Sala) toca() { s.encola(func() { s.sucia = true }) }

func (s *Sala) encola(f func()) {
	s.mq.Lock()
	s.vueltos = append(s.vueltos, f)
	s.mq.Unlock()
}

// N es el número de miembros.
func (s *Sala) N() int {
	s.mu.Lock()
	defer s.mu.Unlock()
	return len(s.ms)
}

// Jefe es el líder.
func (s *Sala) Jefe() string {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.jefe
}

// Actividad es lo que el grupo piensa jugar.
func (s *Sala) Actividad() Destino {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.act
}

// Miembros son las cuentas de la sala.
func (s *Sala) Miembros() []string {
	s.mu.Lock()
	defer s.mu.Unlock()
	var o []string
	for _, m := range s.ms {
		o = append(o, m.UID)
	}
	return o
}

func (s *Sala) de(uid string) *Miembro {
	for _, m := range s.ms {
		if m.UID == uid {
			return m
		}
	}
	return nil
}

// Admite indica si una cuenta tiene sitio.
func (s *Sala) Admite(uid string) bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	return !s.cerrada && (s.de(uid) != nil || s.res[uid] != nil)
}

// Entra incorpora a un jugador con sitio reservado o que vuelve.
func (s *Sala) Entra(uid string) {
	s.mu.Lock()
	defer s.mu.Unlock()
	m := s.de(uid)
	if m == nil {
		x := s.res[uid]
		if x == nil {
			s.Red.Echa(uid)
			return
		}
		delete(s.res, uid)
		m = &Miembro{Tarjeta: x.t, cubo: 8, at: s.reloj, chat: -9}
		m.Eq = s.equipoLibre()
		s.ms = append(s.ms, m)
		s.manda(map[string]any{"k": "entra", "u": uid, "n": m.Nick}, uid)
	}
	m.Con, m.fuera = true, 0
	s.sucia = true
	s.publica()
}

func (s *Sala) equipoLibre() int {
	n := map[int]int{}
	for _, m := range s.ms {
		n[m.Eq]++
	}
	for e := 0; e < salaMax; e++ {
		if n[e] == 0 {
			return e
		}
	}
	return 0
}

// Cae marca a un miembro como desconectado.
func (s *Sala) Cae(uid string) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if m := s.de(uid); m != nil {
		m.Con, m.Ok = false, false
		s.sucia = true
	}
}

// quita saca a un miembro; por = motivo que se le muestra.
func (s *Sala) quita(uid, por string) {
	delete(s.res, uid)
	a := s.A
	a.mu.Lock()
	if a.sala[uid] == s {
		delete(a.sala, uid)
	}
	a.mu.Unlock()
	for i, m := range s.ms {
		if m.UID != uid {
			continue
		}
		s.ms = append(s.ms[:i:i], s.ms[i+1:]...)
		if m.Con && s.Red != nil {
			s.Red.Manda(uid, red.OpSala, red.JSON(map[string]any{"k": "fuera", "t": por}))
			s.Red.Echa(uid)
		}
		s.manda(map[string]any{"k": "sale", "u": uid, "n": m.Nick}, uid)
		s.sucia = true
		break
	}
	if s.jefe == uid {
		s.nuevoJefe()
	}
}

func (s *Sala) nuevoJefe() {
	for _, m := range s.ms {
		if m.Con && m.UID != s.jefe {
			s.jefe, m.Ok = m.UID, false
			s.sucia = true
			return
		}
	}
	if s.de(s.jefe) == nil && len(s.ms) > 0 {
		s.jefe = s.ms[0].UID
	}
}

func (s *Sala) manda(v any, menos string) {
	if s.Red == nil {
		return
	}
	b := red.JSON(v)
	for _, m := range s.ms {
		if m.Con && m.UID != menos {
			s.Red.Manda(m.UID, red.OpSala, b)
		}
	}
}

type salaEstado struct {
	K    string     `json:"k"`
	Cod  string     `json:"cod"`
	Jefe string     `json:"jefe"`
	Pub  bool       `json:"pub"`
	Act  Destino    `json:"act"`
	Max  int        `json:"max"`
	Est  string     `json:"est,omitempty"`
	Ms   []*Miembro `json:"ms"`
}

func (s *Sala) publica() {
	for _, m := range s.ms {
		m.En = ""
		if p := s.A.De(m.UID); p != nil && !p.termina_() {
			m.En = p.P.Modo + ":" + p.P.Ref
		}
	}
	s.manda(&salaEstado{"sala", s.Cod, s.jefe, s.Pub, s.act, salaMax, s.est, s.ms}, "")
	s.sucia = false
}

// termina_ indica si el desenlace ya se ha repartido (sin esperar al candado de una partida ocupada).
func (p *Partida) termina_() bool {
	p.mu.Lock()
	defer p.mu.Unlock()
	return p.cerrada
}

// renueva vuelve a leer la tarjeta de un miembro.
func (s *Sala) renueva(uid string) {
	seguro.Va("tarjeta", func() {
		ctx, c := context.WithTimeout(context.Background(), 10*time.Second)
		defer c()
		t, err := s.A.J.Tarjeta(ctx, uid)
		if err != nil {
			return
		}
		s.encola(func() {
			if m := s.de(uid); m != nil {
				m.Tarjeta = t
				s.sucia = true
			}
		})
	})
}

// Paso atiende la sala cuatro veces por segundo.
func (s *Sala) Paso() bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.reloj += 1.0 / salaRitmo
	s.mq.Lock()
	l := s.vueltos
	s.vueltos = nil
	s.mq.Unlock()
	for _, f := range l {
		f()
	}
	for uid, x := range s.res {
		if time.Since(x.at) > reservaDur {
			s.quita(uid, "")
		}
	}
	for _, m := range append([]*Miembro{}, s.ms...) {
		if m.Con {
			continue
		}
		if m.fuera += 1.0 / salaRitmo; m.fuera > salaSitio && s.A.De(m.UID) == nil {
			s.quita(m.UID, "")
		} else if m.fuera > 15 && s.jefe == m.UID {
			s.nuevoJefe()
		}
	}
	if s.sucia {
		s.publica()
	}
	if len(s.ms)+len(s.res) == 0 {
		if s.vacia += 1.0 / salaRitmo; s.vacia > 3 || s.cerrada {
			s.cerrada = true
			s.A.CierraSala(s)
			return false
		}
	} else {
		s.vacia = 0
	}
	return true
}

// Vuelca cierra la sala al apagar el servidor.
func (s *Sala) Vuelca() {
	s.mu.Lock()
	s.cerrada = true
	s.mu.Unlock()
}

type ordenSala struct {
	K string  `json:"k"`
	A int     `json:"a"`
	T string  `json:"t"`
	D Destino `json:"d"`
}

func (s *Sala) falla(uid, t string) {
	s.Red.Manda(uid, red.OpSala, red.JSON(map[string]any{"k": "error", "t": t}))
}

// Mensaje procesa las órdenes de un miembro.
func (s *Sala) Mensaje(uid string, op int64, b []byte) {
	if op != red.OpCmd || len(b) > 2048 {
		return
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	m := s.de(uid)
	if m == nil || !m.Con {
		return
	}
	m.cubo = math.Min(8, m.cubo+(s.reloj-m.at)*3)
	m.at = s.reloj
	if m.cubo < 1 {
		return
	}
	m.cubo--
	var o ordenSala
	if json.Unmarshal(b, &o) != nil {
		return
	}
	jefe := s.jefe == uid
	switch o.K {
	case "listo":
		m.Ok = o.A != 0
		s.sucia = true
	case "act":
		if !jefe || s.est != "" || !s.A.vale(&o.D) {
			return
		}
		s.act = o.D
		for _, x := range s.ms { // lo aceptado era otra cosa
			x.Ok = false
		}
		s.sucia = true
	case "pub":
		if jefe {
			s.A.mu.Lock()
			s.Pub = o.A != 0
			s.A.mu.Unlock()
			s.sucia = true
		}
	case "eq":
		if o.A >= 0 && o.A < salaMax {
			m.Eq, m.Ok = o.A, false
			s.sucia = true
		}
	case "echa":
		if jefe && o.T != uid && s.de(o.T) != nil {
			s.quita(o.T, "El líder te ha sacado de la sala")
		}
	case "jefe":
		if x := s.de(o.T); jefe && x != nil && x.Con {
			s.jefe = x.UID
			s.sucia = true
		}
	case "salir":
		s.quita(uid, "")
	case "chat":
		t := juego.LimpiaTexto(o.T, 200)
		if t == "" || s.reloj-m.chat < 0.8 {
			return
		}
		if m.Muda {
			s.falla(uid, "No puedes escribir en el chat")
			return
		}
		m.chat = s.reloj
		s.manda(map[string]any{"k": "chat", "u": uid, "n": m.Nick, "t": juego.Censura(t)}, "")
	case "gesto":
		if o.A >= 0 && o.A < 12 && s.reloj-m.chat > 0.8 {
			m.chat = s.reloj
			s.manda(map[string]any{"k": "gesto", "u": uid, "a": o.A}, "")
		}
	case "empieza":
		s.empieza(uid, jefe)
	}
}

func (s *Sala) empieza(uid string, jefe bool) {
	if !jefe {
		s.falla(uid, "Solo el líder puede iniciar la partida")
		return
	}
	if s.est != "" {
		return
	}
	if s.act.Modo == "" {
		s.falla(uid, "Elige antes qué vais a jugar")
		return
	}
	d := s.act
	uids := []string{uid}
	nicks := map[string]string{}
	eq := map[string]int{}
	n := map[int]int{}
	for _, m := range s.ms {
		if m.UID != uid {
			if !m.Con {
				s.falla(uid, m.Nick+" está desconectado")
				return
			}
			if !m.Ok {
				s.falla(uid, m.Nick+" aún no está listo")
				return
			}
			uids = append(uids, m.UID)
		}
		nicks[m.UID] = m.Nick
		eq[m.UID] = m.Eq
		n[m.Eq]++
	}
	if d.Modo == juego.MJcj {
		team, _ := s.A.modoJcj(d.Ref)
		e, t := equiposSala(uids, eq, n, team)
		if t != "" {
			s.falla(uid, t)
			return
		}
		eq = e
	}
	s.est = "inicia"
	s.publica()
	seguro.Va("lanza", func() { s.lanza(uids, nicks, eq, d) })
}

// equiposSala valida y numera los equipos de un combate amistoso.
func equiposSala(uids []string, eq map[string]int, n map[int]int, team int) (map[string]int, string) {
	o := map[string]int{}
	switch {
	case team == 1:
		if len(uids) < 2 {
			return nil, "Hace falta al menos un rival"
		}
		for i, u := range uids {
			o[u] = i
		}
		return o, ""
	case len(uids) != 4 && len(uids) != 2:
		return nil, "El combate por parejas necesita dos equipos iguales"
	}
	if len(n) != 2 || n[eq[uids[0]]]*2 != len(uids) {
		return nil, "Repartíos en dos equipos iguales"
	}
	for _, u := range uids {
		if eq[u] != eq[uids[0]] {
			o[u] = 1
		} else {
			o[u] = 0
		}
	}
	return o, ""
}

// lanza comprueba los requisitos de todos, abre la partida y los lleva a ella.
func (s *Sala) lanza(uids []string, nicks map[string]string, eq map[string]int, d Destino) {
	ctx, c := context.WithTimeout(context.Background(), 40*time.Second)
	defer c()
	mal, err := s.prepara(ctx, uids, eq, d)
	s.encola(func() {
		s.est = ""
		for _, m := range s.ms {
			m.Ok = false
		}
		s.sucia = true
		for u, e := range mal {
			t, ok := juego.EsDeJuego(e)
			if !ok {
				t = "error del servidor"
				s.A.J.Log("sala %s: %s: %v", s.Cod, u, e)
			}
			s.manda(map[string]any{"k": "error", "t": nicks[u] + ": " + t}, "")
		}
		if err != nil && len(mal) == 0 {
			t, ok := juego.EsDeJuego(err)
			if !ok {
				t = "No se ha podido abrir la partida"
				s.A.J.Log("sala %s: %v", s.Cod, err)
			}
			s.manda(map[string]any{"k": "error", "t": t}, "")
		}
	})
}

func (s *Sala) prepara(ctx context.Context, uids []string, eq map[string]int, d Destino) (map[string]error, error) {
	a := s.A
	mal := map[string]error{}
	for _, u := range uids {
		if p := a.De(u); p != nil && !p.Libre() {
			mal[u] = ErrOcupado
		}
	}
	if len(mal) > 0 {
		return mal, errors2(mal)
	}
	p := &juego.Plan{Modo: d.Modo, Ref: d.Ref, Dif: d.Dif, Piso: d.Piso}
	if d.Modo == juego.MJcj {
		p.Lvl, p.Max, p.Eq, p.Seed, p.Dif, p.Piso = a.J.C.Pvp.Norm.Lvl, len(uids), eq, juego.Azar().Int63(), 0, 0
	} else {
		if err := a.J.Prepara(ctx, uids[0], p); err != nil {
			mal[uids[0]] = err
			return mal, err
		}
		for _, u := range uids[1:] {
			if err := a.J.Admite(ctx, u, p); err != nil {
				mal[u] = err
			}
		}
		if len(mal) > 0 {
			return mal, errors2(mal)
		}
	}
	var x *Partida
	if compartida(d.Modo) {
		var err error
		if x, err = a.instancia(p, len(uids), "", false); err != nil {
			return mal, err
		}
	}
	mal, x, err := a.convoca(ctx, uids, p, x)
	if err != nil && x != nil {
		for _, u := range uids {
			x.Abandona(u)
		}
	}
	return mal, err
}
