package nakama

import (
	"context"
	"database/sql"
	"encoding/json"
	"regexp"
	"strings"
	"time"

	"github.com/heroiclabs/nakama-common/runtime"

	"forja/internal/juego"
	"forja/internal/partida"
	"forja/internal/seguro"
)

// Las peticiones se registran como «fe_<nombre>». El cliente envía {"k":clave,"d":{…}} y recibe {"r":resultado}
// o {"e":"texto para el jugador","c":"clase"}. La clave es opcional: si se repite, la operación no se ejecuta otra
// vez y se devuelve la respuesta original, de modo que reintentar tras un corte es siempre seguro.

type peticion struct {
	K string          `json:"k"`
	D json.RawMessage `json:"d"`
}

type respuesta struct {
	R any    `json:"r,omitempty"`
	E string `json:"e,omitempty"`
	C string `json:"c,omitempty"`
}

// Clases de fallo propias de esta capa (las demás están en juego).
const (
	claseRegla   = "regla"   // no se cumplen las condiciones
	claseLimite  = "limite"  // demasiadas peticiones
	claseInterno = "interno" // fallo del servidor
)

type llamada struct {
	m     *Modulo
	ctx   context.Context
	uid   string
	nick  string // nombre con el que se abrió la sesión
	ip    string
	clave string
	d     json.RawMessage
}

// lee descodifica los parámetros.
func (c *llamada) lee(v any) error {
	if len(c.d) == 0 || string(c.d) == "null" {
		return nil
	}
	if json.Unmarshal(c.d, v) != nil {
		return no("Petición no válida")
	}
	return nil
}

func no(t string) error { return &juego.Error{Msg: t} }

type manejador func(*llamada) (any, error)

// ---- Límite de peticiones ----

// cubo reparte un caudal: se llena a un ritmo fijo y cada uso gasta una unidad.
type cubo struct {
	n  float64
	at time.Time
}

func (m *Modulo) cabe(k string, ritmo, tope float64) bool {
	m.mu.Lock()
	defer m.mu.Unlock()
	now := time.Now()
	c := m.cubos[k]
	if c == nil {
		c = &cubo{tope, now}
		m.cubos[k] = c
	}
	c.n = min(tope, c.n+now.Sub(c.at).Seconds()*ritmo)
	c.at = now
	if c.n < 1 {
		return false
	}
	c.n--
	return true
}

func (m *Modulo) olvidaCubos() {
	m.mu.Lock()
	defer m.mu.Unlock()
	for k, c := range m.cubos {
		if time.Since(c.at) > 5*time.Minute {
			delete(m.cubos, k)
		}
	}
	for k, t := range m.invita {
		if time.Since(t) > time.Minute {
			delete(m.invita, k)
		}
	}
}

var uidOK = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)

// esUID indica si un texto tiene la forma de un identificador de cuenta.
func esUID(s string) bool { return uidOK.MatchString(s) }

func valor(ctx context.Context, k any) string {
	s, _ := ctx.Value(k).(string)
	return s
}

func responde(r *respuesta) (string, error) {
	b, err := json.Marshal(r)
	if err != nil {
		return "", runtime.NewError(errServidor.Error(), 13)
	}
	return string(b), nil
}

// atiende envuelve un manejador con límites, protección ante fallos y traducción de errores.
func (m *Modulo) atiende(nombre string, f manejador) func(context.Context, runtime.Logger, *sql.DB, runtime.NakamaModule, string) (string, error) {
	return func(ctx context.Context, _ runtime.Logger, _ *sql.DB, _ runtime.NakamaModule, carga string) (string, error) {
		uid := valor(ctx, runtime.RUNTIME_CTX_USER_ID)
		if uid == "" {
			return "", runtime.NewError("Inicia sesión", 16)
		}
		if !m.cabe(uid, 15, 60) {
			return responde(&respuesta{E: "Vas demasiado rápido. Espera un momento", C: claseLimite})
		}
		if len(carga) > 32<<10 {
			return responde(&respuesta{E: "Petición no válida", C: claseRegla})
		}
		var p peticion
		if s := strings.TrimSpace(carga); s != "" && json.Unmarshal([]byte(s), &p) != nil {
			return responde(&respuesta{E: "Petición no válida", C: claseRegla})
		}
		// la operación termina aunque el jugador pierda la conexión a mitad: al volver verá el resultado
		c2, fin := context.WithTimeout(context.WithoutCancel(ctx), 25*time.Second)
		defer fin()
		var v any
		var err error
		if !seguro.Corre("petición "+nombre, func() {
			v, err = f(&llamada{m: m, ctx: c2, uid: uid, nick: valor(ctx, runtime.RUNTIME_CTX_USERNAME), ip: valor(ctx, runtime.RUNTIME_CTX_CLIENT_IP), clave: p.K, d: p.D})
		}) {
			err = errServidor
		}
		if err != nil {
			t, ok := juego.EsDeJuego(err)
			if !ok && juego.DatoMalo(err) {
				m.log.Warn("petición %s de %s con datos incorrectos: %v", nombre, uid, err)
				return responde(&respuesta{E: "Petición no válida", C: claseRegla})
			}
			if !ok {
				m.log.Error("petición %s de %s: %v", nombre, uid, err)
				return responde(&respuesta{E: "El servidor ha tenido un problema. Inténtalo de nuevo", C: claseInterno})
			}
			c := juego.Clase(err)
			if c == "" {
				c = claseRegla
			}
			return responde(&respuesta{E: t, C: c})
		}
		if v == nil {
			v = struct{}{}
		}
		return responde(&respuesta{R: v})
	}
}

func (m *Modulo) registraPeticiones(ini runtime.Initializer) error {
	pon := func(n string, f manejador) error { return ini.RegisterRpc("fe_"+n, m.atiende(n, f)) }
	for op := range juego.Ops {
		if err := pon(op, func(c *llamada) (any, error) {
			s, err := c.m.J.Llama(c.ctx, c.uid, op, c.clave, c.d)
			if err != nil {
				return nil, err
			}
			if len(s.Ch) > 0 { // su equipo, sus talentos o su aspecto pueden haber cambiado
				c.m.A.Equipo(c.uid)
			}
			return s, nil
		}); err != nil {
			return err
		}
	}
	for op, f := range juego.Consultas {
		if op == "entrar" {
			continue
		}
		if err := pon(op, func(c *llamada) (any, error) { return f(c.m.J, c.ctx, c.uid, c.d) }); err != nil {
			return err
		}
	}
	for n, f := range map[string]manejador{
		"entrar":        entrar,
		"alta":          alta,
		"renombra":      renombra,
		"cuenta":        cuenta,
		"codigo":        codigo,
		"vincula":       vincula,
		"recupera":      recupera,
		"pide_pin":      pidePin,
		"enlaza":        enlaza,
		"solo_aqui":     soloAqui,
		"borra_cuenta":  borraCuenta,
		"jugar":         jugar,
		"vuelve":        vuelve,
		"salir":         salir,
		"sala_crea":     salaCrea,
		"sala_entra":    salaEntra,
		"sala_sale":     salaSale,
		"sala_invita":   salaInvita,
		"salas":         salas,
		"rapida":        rapida,
		"busca":         busca,
		"deja_cola":     dejaCola,
		"amigos":        amigos,
		"amigo_pide":    amigoPide,
		"amigo_quita":   amigoQuita,
		"amigo_bloquea": amigoBloquea,
		"tabla":         tabla,
	} {
		if err := pon(n, f); err != nil {
			return err
		}
	}
	return nil
}

// ---- Entrada ----

// Entra es la respuesta a la entrada en el juego.
type Entra struct {
	*juego.Estado
	Srv     Servidor          `json:"srv"`
	Partida *partida.Entrada  `json:"partida,omitempty"` // partida a la que se puede volver
	Sala    map[string]string `json:"sala,omitempty"`    // sala en la que sigue teniendo sitio
	Cola    *Cola             `json:"cola,omitempty"`    // sigue buscando rival (volvió antes de que se le retirara)
}

// Cola es la búsqueda de rival en curso.
type Cola struct {
	Modo string `json:"modo"`
	Seg  int    `json:"seg"`
}

// Servidor describe el servidor al que se conecta el jugador.
type Servidor struct {
	Nombre  string `json:"nombre"`
	Version string `json:"version"`
	Prot    int    `json:"prot"`
	URL     string `json:"url,omitempty"`
	APK     string `json:"apk,omitempty"`
	Correo  bool   `json:"correo"` // puede enviar códigos por correo electrónico
	Noticia *Aviso `json:"noticia,omitempty"`
}

func (m *Modulo) servidor() Servidor {
	s := Servidor{Nombre: m.cfg.Nombre, Version: Version, Prot: Protocolo, URL: m.cfg.URL, APK: m.cfg.APK, Correo: m.correo().Lista()}
	if a := m.noticia.Load(); a != nil && a.Titulo != "" {
		s.Noticia = a
	}
	return s
}

func entrar(c *llamada) (any, error) {
	e, err := c.m.J.Entra(c.ctx, c.uid)
	if err != nil {
		return nil, err
	}
	o := &Entra{Estado: e, Srv: c.m.servidor()}
	if o.Partida, err = c.m.A.Vuelve(c.ctx, c.uid); err != nil {
		return nil, err
	}
	o.Sala = c.m.salaDe(c.uid)
	if modo, seg := c.m.A.EnCola(c.uid); modo != "" {
		o.Cola = &Cola{modo, seg}
	}
	return o, nil
}

func (m *Modulo) salaDe(uid string) map[string]string {
	if s := m.A.SalaDe(uid); s != nil && s.Admite(uid) {
		return map[string]string{"run": s.Run, "cod": s.Cod}
	}
	return nil
}

// ---- Partidas ----

func jugar(c *llamada) (any, error) {
	var d partida.Destino
	if err := c.lee(&d); err != nil {
		return nil, err
	}
	if d.Con != "" {
		ok, err := c.m.cercanos(c.ctx, c.uid, d.Con)
		if err != nil {
			return nil, err
		}
		if !ok {
			return nil, no("Solo puedes reunirte con amigos, compañeros de sala o miembros de tu gremio")
		}
	}
	return c.m.A.Juega(c.ctx, c.uid, d)
}

func vuelve(c *llamada) (any, error) {
	e, err := c.m.A.Vuelve(c.ctx, c.uid)
	if err != nil {
		return nil, err
	}
	return map[string]any{"partida": e, "sala": c.m.salaDe(c.uid)}, nil
}

// salir abandona la partida y devuelve la cuenta con todo lo ganado ya guardado.
// Quien deja una arena o la Fosa recibe además el resumen de la marca conseguida.
func salir(c *llamada) (any, error) {
	marca, err := c.m.A.Retirada(c.ctx, c.uid)
	if err != nil {
		return nil, err
	}
	e, err := c.m.J.Entra(c.ctx, c.uid)
	if err != nil {
		return nil, err
	}
	return struct {
		*juego.Estado
		Fin json.RawMessage `json:"fin,omitempty"`
	}{e, marca}, nil
}

// ---- Salas ----

type pSala struct {
	D   partida.Destino `json:"d"`
	Pub bool            `json:"pub"`
	Cod string          `json:"cod"`
	U   string          `json:"u"`
}

func vistaSala(s *partida.Sala, err error) (any, error) {
	if err != nil {
		return nil, err
	}
	return map[string]string{"run": s.Run, "cod": s.Cod}, nil
}

func salaCrea(c *llamada) (any, error) {
	var p pSala
	if err := c.lee(&p); err != nil {
		return nil, err
	}
	if !c.m.cabe("sala:"+c.uid, 0.2, 6) {
		return nil, no("Espera un poco antes de abrir otra sala")
	}
	return vistaSala(c.m.A.CreaSala(c.ctx, c.uid, p.D, p.Pub))
}

func salaEntra(c *llamada) (any, error) {
	var p pSala
	if err := c.lee(&p); err != nil {
		return nil, err
	}
	if !c.m.cabe("cod:"+c.uid, 0.1, 10) || !c.m.cabe("cod@"+c.ip, 0.5, 40) { // nadie puede probar códigos al azar
		return nil, no("Demasiados intentos. Espera un momento")
	}
	return vistaSala(c.m.A.EntraSala(c.ctx, c.uid, p.Cod))
}

func salaSale(c *llamada) (any, error) {
	c.m.A.DejaSala(c.uid)
	return nil, nil
}

func salaInvita(c *llamada) (any, error) {
	var p pSala
	if err := c.lee(&p); err != nil {
		return nil, err
	}
	s := c.m.A.SalaDe(c.uid)
	if s == nil {
		return nil, no("Crea antes una sala")
	}
	if p.U == c.uid {
		return nil, no("Ya estás en la sala")
	}
	ok, err := c.m.cercanos(c.ctx, c.uid, p.U)
	if err != nil {
		return nil, err
	}
	if !ok {
		return nil, no("Solo puedes invitar a amigos o a miembros de tu gremio. Con los demás, comparte el código de la sala")
	}
	if !c.m.conectado(p.U) {
		return nil, no("Ese jugador no está conectado. Pásale el código de la sala")
	}
	k := c.uid + ">" + p.U
	c.m.mu.Lock()
	reciente := time.Since(c.m.invita[k]) < 8*time.Second
	if !reciente {
		c.m.invita[k] = time.Now()
	}
	c.m.mu.Unlock()
	if reciente {
		return nil, no("Ya le has invitado. Dale unos segundos para responder")
	}
	f, err := c.m.J.FichaDe(c.ctx, c.uid)
	if err != nil || f == nil {
		return nil, err
	}
	c.m.Avisa(p.U, juego.AvSala, "sala", map[string]any{"cod": s.Cod, "de": f, "act": s.Actividad(), "n": s.N()})
	return nil, nil
}

func salas(c *llamada) (any, error) {
	var d partida.Destino
	if err := c.lee(&d); err != nil {
		return nil, err
	}
	return c.m.A.Salas(d.Modo, d.Ref), nil
}

func rapida(c *llamada) (any, error) {
	var d partida.Destino
	if err := c.lee(&d); err != nil {
		return nil, err
	}
	return vistaSala(c.m.A.Rapida(c.ctx, c.uid, d))
}

func busca(c *llamada) (any, error) {
	var p struct {
		Modo string `json:"modo"`
	}
	if err := c.lee(&p); err != nil {
		return nil, err
	}
	return nil, c.m.A.Busca(c.ctx, c.uid, p.Modo)
}

func dejaCola(c *llamada) (any, error) {
	c.m.A.DejaCola(c.uid)
	return nil, nil
}
