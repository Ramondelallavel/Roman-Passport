// Package cliente es un cliente completo del servidor, sin gráficos: habla con Nakama por HTTP y WebSocket,
// mantiene su copia de la cuenta y puede jugar con el piloto. Es la referencia de lo que hace el juego en el
// móvil y lo usan las pruebas y el generador de carga.
package cliente

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"strconv"
	"strings"
	"sync"
	"time"

	"github.com/gorilla/websocket"

	"forja/internal/content"
	"forja/internal/copia"
	"forja/internal/juego"
	"forja/internal/nakama"
	"forja/internal/partida"
	"forja/internal/piloto"
	"forja/internal/red"
	"forja/internal/rpg"
	"forja/internal/sim"
)

// Fallo es un aviso del servidor pensado para el jugador.
type Fallo struct{ Txt, Clase string }

func (f *Fallo) Error() string { return f.Txt }

// EsFallo devuelve el aviso del servidor, si lo es.
func EsFallo(err error) *Fallo {
	var f *Fallo
	if errors.As(err, &f) {
		return f
	}
	return nil
}

// ErrCorte indica que se ha perdido la conexión antes de recibir respuesta.
var ErrCorte = errors.New("conexión perdida")

// Notif es un aviso inmediato del servidor.
type Notif struct {
	Cod    int
	Asunto string
	D      json.RawMessage
}

// Mensaje es un mensaje de chat.
type Mensaje struct {
	Canal string
	De    string // identificador de quien lo envía
	D     json.RawMessage
}

// Cliente es un jugador conectado al servidor.
type Cliente struct {
	copia.Copia
	URL      string // http://servidor:7350
	Clave    string // clave del juego (server_key)
	C        *content.Content
	Dev      string // identificador de la instalación
	UID      string
	Nick     string
	H        int64 // héroe elegido
	Token    string
	Refresco string
	Vars     map[string]string
	HTTP     *http.Client

	mu     sync.Mutex
	esc    sync.Mutex // un solo escritor a la vez
	ws     *websocket.Conn
	muerta chan struct{} // se cierra cuando cae la conexión en curso
	cid    int
	pend   map[string]chan map[string]json.RawMessage
	cola   []dato // mensajes de partida y sala sin procesar
	Notifs []Notif
	Chat   []Mensaje
	Sala   []map[string]any // estados de la sala, en orden

	Run     string // partida a la que está unido
	SalaRun string // sala a la que está unido
	SalaCod string
	R       *piloto.Remoto
	Avisos  []string
	Recib   int64 // bytes recibidos por el WebSocket
	Env     int64
	Lat     []time.Duration // latencia de las peticiones
}

type dato struct {
	run string
	op  int64
	b   []byte
}

// Nuevo prepara un cliente con una identidad recién generada.
func Nuevo(ct *content.Content, dir, clave string) *Cliente {
	b := make([]byte, 20)
	_, _ = rand.Read(b)
	return &Cliente{C: ct, URL: strings.TrimRight(dir, "/"), Clave: clave, Dev: "forja-" + hex.EncodeToString(b), pend: map[string]chan map[string]json.RawMessage{},
		Vars: map[string]string{"p": strconv.Itoa(nakama.Protocolo), "v": nakama.Version}, HTTP: &http.Client{Timeout: 20 * time.Second}}
}

type sesion struct {
	Token    string `json:"token"`
	Refresco string `json:"refresh_token"`
}

func (c *Cliente) pide(ctx context.Context, ruta, aut string, v, o any) error {
	b, _ := json.Marshal(v)
	r, err := http.NewRequestWithContext(ctx, "POST", c.URL+ruta, bytes.NewReader(b))
	if err != nil {
		return err
	}
	r.Header.Set("Content-Type", "application/json")
	r.Header.Set("Authorization", aut)
	x, err := c.HTTP.Do(r)
	if err != nil {
		return err
	}
	defer x.Body.Close()
	b, err = io.ReadAll(x.Body)
	if err != nil {
		return err
	}
	if x.StatusCode != 200 {
		var e struct {
			Message string `json:"message"`
		}
		_ = json.Unmarshal(b, &e)
		if e.Message == "" {
			e.Message = string(b)
		}
		return &Fallo{e.Message, "http" + strconv.Itoa(x.StatusCode)}
	}
	return json.Unmarshal(b, o)
}

func (c *Cliente) basica() string {
	return "Basic " + base64.StdEncoding.EncodeToString([]byte(c.Clave+":"))
}

func (c *Cliente) acepta(s *sesion) error {
	p := strings.Split(s.Token, ".")
	if len(p) != 3 {
		return errors.New("sesión ilegible")
	}
	b, err := base64.RawURLEncoding.DecodeString(p[1])
	if err != nil {
		return err
	}
	var x struct {
		UID string `json:"uid"`
	}
	if err = json.Unmarshal(b, &x); err != nil {
		return err
	}
	c.Token, c.Refresco, c.UID = s.Token, s.Refresco, x.UID
	return nil
}

// Identifica inicia sesión con la identidad de esta instalación (la crea si hace falta).
func (c *Cliente) Identifica(ctx context.Context) error {
	var s sesion
	if err := c.pide(ctx, "/v2/account/authenticate/device?create=true", c.basica(), map[string]any{"id": c.Dev, "vars": c.Vars}, &s); err != nil {
		return err
	}
	return c.acepta(&s)
}

// EntraConCorreo inicia sesión con correo y contraseña.
func (c *Cliente) EntraConCorreo(ctx context.Context, email, pass string) error {
	var s sesion
	if err := c.pide(ctx, "/v2/account/authenticate/email?create=false", c.basica(), map[string]any{"email": email, "password": pass, "vars": c.Vars}, &s); err != nil {
		return err
	}
	return c.acepta(&s)
}

// Renueva pide un testigo de sesión nuevo.
func (c *Cliente) Renueva(ctx context.Context) error {
	var s sesion
	if err := c.pide(ctx, "/v2/account/session/refresh", c.basica(), map[string]any{"token": c.Refresco, "vars": c.Vars}, &s); err != nil {
		return err
	}
	return c.acepta(&s)
}

// Conecta abre el canal de tiempo real.
func (c *Cliente) Conecta(ctx context.Context) error {
	c.Corta()
	d := *websocket.DefaultDialer
	d.HandshakeTimeout = 15 * time.Second
	ws, r, err := d.DialContext(ctx, "ws"+strings.TrimPrefix(c.URL, "http")+"/ws?lang=es&status=false&format=json&token="+url.QueryEscape(c.Token), nil)
	if err != nil {
		if r != nil {
			return &Fallo{"no se ha podido abrir el canal: " + r.Status, "http" + strconv.Itoa(r.StatusCode)}
		}
		return err
	}
	c.mu.Lock()
	c.ws, c.muerta = ws, make(chan struct{})
	c.pend = map[string]chan map[string]json.RawMessage{}
	c.cola = nil
	m := c.muerta
	c.mu.Unlock()
	go c.escucha(ws, m)
	return nil
}

// Vivo indica si la conexión sigue abierta.
func (c *Cliente) Vivo() bool {
	c.mu.Lock()
	m := c.muerta
	c.mu.Unlock()
	if m == nil {
		return false
	}
	select {
	case <-m:
		return false
	default:
		return true
	}
}

// Corta cierra la conexión de golpe, sin despedirse, como cuando el móvil pierde la cobertura.
func (c *Cliente) Corta() {
	c.mu.Lock()
	ws, m := c.ws, c.muerta
	c.ws = nil
	c.mu.Unlock()
	if ws != nil {
		_ = ws.NetConn().Close()
		<-m
	}
	c.Run, c.SalaRun = "", ""
	if c.R != nil {
		c.R.Olvida()
	}
}

func (c *Cliente) escucha(ws *websocket.Conn, m chan struct{}) {
	defer close(m)
	ws.SetPingHandler(func(s string) error {
		return ws.WriteControl(websocket.PongMessage, []byte(s), time.Now().Add(5*time.Second))
	})
	for {
		_, b, err := ws.ReadMessage()
		if err != nil {
			return
		}
		var e map[string]json.RawMessage
		if json.Unmarshal(b, &e) != nil {
			continue
		}
		c.mu.Lock()
		c.Recib += int64(len(b))
		if x := e["cid"]; x != nil {
			var k string
			_ = json.Unmarshal(x, &k)
			if ch := c.pend[k]; ch != nil {
				delete(c.pend, k)
				ch <- e
			}
		} else if x := e["match_data"]; x != nil {
			var d struct {
				Run  string `json:"match_id"`
				Op   string `json:"op_code"`
				Data []byte `json:"data"`
			}
			if json.Unmarshal(x, &d) == nil {
				op, _ := strconv.ParseInt(d.Op, 10, 64)
				c.cola = append(c.cola, dato{d.Run, op, d.Data})
			}
		} else if x := e["notifications"]; x != nil {
			var l struct {
				N []struct {
					Subject string `json:"subject"`
					Content string `json:"content"`
					Code    int    `json:"code"`
				} `json:"notifications"`
			}
			if json.Unmarshal(x, &l) == nil {
				for _, n := range l.N {
					var d struct {
						D json.RawMessage `json:"d"`
					}
					_ = json.Unmarshal([]byte(n.Content), &d)
					c.Notifs = append(c.Notifs, Notif{n.Code, n.Subject, d.D})
				}
			}
		} else if x := e["channel_message"]; x != nil {
			var d struct {
				Canal string `json:"channel_id"`
				De    string `json:"sender_id"`
				Cont  string `json:"content"`
			}
			if json.Unmarshal(x, &d) == nil {
				c.Chat = append(c.Chat, Mensaje{d.Canal, d.De, json.RawMessage(d.Cont)})
			}
		}
		c.mu.Unlock()
	}
}

func (c *Cliente) manda(v any) error {
	c.mu.Lock()
	ws := c.ws
	c.mu.Unlock()
	if ws == nil {
		return ErrCorte
	}
	b, err := json.Marshal(v)
	if err != nil {
		return err
	}
	c.esc.Lock()
	defer c.esc.Unlock()
	c.Env += int64(len(b))
	_ = ws.SetWriteDeadline(time.Now().Add(10 * time.Second))
	if err = ws.WriteMessage(websocket.TextMessage, b); err != nil {
		return ErrCorte
	}
	return nil
}

// Pregunta envía un mensaje y espera su respuesta.
func (c *Cliente) Pregunta(ctx context.Context, tipo string, v any) (map[string]json.RawMessage, error) {
	c.mu.Lock()
	c.cid++
	k := strconv.Itoa(c.cid)
	ch := make(chan map[string]json.RawMessage, 1)
	c.pend[k] = ch
	m := c.muerta
	c.mu.Unlock()
	if m == nil {
		return nil, ErrCorte
	}
	t0 := time.Now()
	if err := c.manda(map[string]any{"cid": k, tipo: v}); err != nil {
		return nil, err
	}
	select {
	case e := <-ch:
		c.mu.Lock()
		c.Lat = append(c.Lat, time.Since(t0))
		c.mu.Unlock()
		if x := e["error"]; x != nil {
			var f struct {
				Message string `json:"message"`
				Code    int    `json:"code"`
			}
			_ = json.Unmarshal(x, &f)
			return e, &Fallo{f.Message, "ws" + strconv.Itoa(f.Code)}
		}
		return e, nil
	case <-m:
		return nil, ErrCorte
	case <-ctx.Done():
		return nil, ctx.Err()
	}
}

// ClaveNueva genera una clave para que una operación no se repita al reintentarla.
func ClaveNueva() string {
	b := make([]byte, 12)
	_, _ = rand.Read(b)
	return hex.EncodeToString(b)
}

type respuesta struct {
	R json.RawMessage `json:"r"`
	E string          `json:"e"`
	C string          `json:"c"`
}

func (r *respuesta) da() (json.RawMessage, error) {
	if r.E != "" {
		return nil, &Fallo{r.E, r.C}
	}
	return r.R, nil
}

// Llama ejecuta una petición «fe_<op>» por el canal de tiempo real.
func (c *Cliente) Llama(ctx context.Context, op string, v any) (json.RawMessage, error) {
	return c.LlamaCon(ctx, op, "", v)
}

// LlamaCon es Llama con una clave que evita repetir la operación.
func (c *Cliente) LlamaCon(ctx context.Context, op, clave string, v any) (json.RawMessage, error) {
	p, err := json.Marshal(map[string]any{"k": clave, "d": v})
	if err != nil {
		return nil, err
	}
	e, err := c.Pregunta(ctx, "rpc", map[string]string{"id": "fe_" + op, "payload": string(p)})
	if err != nil {
		return nil, err
	}
	var x struct {
		Payload string `json:"payload"`
	}
	if err = json.Unmarshal(e["rpc"], &x); err != nil {
		return nil, err
	}
	var r respuesta
	if err = json.Unmarshal([]byte(x.Payload), &r); err != nil {
		return nil, err
	}
	return r.da()
}

// LlamaHTTP ejecuta una petición sin canal de tiempo real (recuperación de cuentas).
func (c *Cliente) LlamaHTTP(ctx context.Context, op string, v any) (json.RawMessage, error) {
	p, err := json.Marshal(map[string]any{"d": v})
	if err != nil {
		return nil, err
	}
	var o struct {
		Payload string `json:"payload"`
	}
	if err = c.pide(ctx, "/v2/rpc/fe_"+op, "Bearer "+c.Token, string(p), &o); err != nil {
		return nil, err
	}
	var r respuesta
	if err = json.Unmarshal([]byte(o.Payload), &r); err != nil {
		return nil, err
	}
	return r.da()
}

// Opera ejecuta una operación de la cuenta y aplica los cambios a la copia local.
func (c *Cliente) Opera(ctx context.Context, op string, v any) (*juego.Sinc, error) {
	b, err := c.LlamaCon(ctx, op, ClaveNueva(), v)
	if err != nil {
		return nil, err
	}
	s := &juego.Sinc{}
	if err = json.Unmarshal(b, s); err != nil {
		return nil, err
	}
	return s, c.Aplica(b)
}

// Entrada es la respuesta a «entrar».
type Entrada struct {
	juego.Estado
	Srv     nakama.Servidor   `json:"srv"`
	Partida *partida.Entrada  `json:"partida"`
	Sala    map[string]string `json:"sala"`
	Cola    *nakama.Cola      `json:"cola"`
}

// Entra pide el estado completo de la cuenta.
func (c *Cliente) Entra(ctx context.Context) (*Entrada, error) {
	b, err := c.Llama(ctx, "entrar", nil)
	if err != nil {
		return nil, err
	}
	e := &Entrada{}
	if err = json.Unmarshal(b, e); err != nil {
		return nil, err
	}
	c.Pon(&e.Estado)
	c.Nick = e.Nick
	for _, h := range e.Ch {
		if c.H == 0 {
			c.H = h.ID
		}
	}
	return e, nil
}

// Une conecta con una partida o una sala.
func (c *Cliente) Une(ctx context.Context, run string) error {
	_, err := c.Pregunta(ctx, "match_join", map[string]any{"match_id": run})
	return err
}

// Deja se desconecta de una partida o de una sala sin cerrar la conexión.
func (c *Cliente) Deja(ctx context.Context, run string) error {
	_, err := c.Pregunta(ctx, "match_leave", map[string]any{"match_id": run})
	return err
}

// Envia manda un mensaje a una partida o a una sala.
func (c *Cliente) Envia(run string, op int64, b []byte) error {
	return c.manda(map[string]any{"match_data_send": map[string]any{"match_id": run, "op_code": strconv.FormatInt(op, 10), "data": b}})
}

// EnSala envía una orden a la sala.
func (c *Cliente) EnSala(v any) error { return c.Envia(c.SalaRun, red.OpCmd, red.JSON(v)) }

// Hoja calcula la hoja de combate del héroe elegido a partir de la copia local.
func (c *Cliente) Hoja() *sim.Sheet {
	for _, h := range c.E.Ch {
		if h.ID != c.H {
			continue
		}
		var its []*rpg.Item
		for _, it := range c.E.It {
			if it.Eq != "" && it.Char == h.ID {
				its = append(its, it.Item)
			}
		}
		return rpg.Build(c.C, h.Char, its, nil)
	}
	return nil
}

// Empieza se une a una partida y pone al piloto a los mandos.
func (c *Cliente) Empieza(ctx context.Context, run string, semilla int64) error {
	c.R = piloto.NuevoRemoto(c.C, c.Hoja(), semilla, func(op int64, b []byte) { _ = c.Envia(run, op, b) })
	c.R.Datos = func(b []byte) { _ = c.Aplica(b) }
	c.R.Aviso = func(s string) { c.Avisos = append(c.Avisos, s) }
	c.Run = run
	return c.Une(ctx, run)
}

// Procesa atiende los mensajes recibidos desde la última vez.
func (c *Cliente) Procesa() {
	c.mu.Lock()
	l := c.cola
	c.cola = nil
	c.mu.Unlock()
	for _, x := range l {
		switch {
		case x.op == red.OpSala:
			var v map[string]any
			if json.Unmarshal(x.b, &v) == nil {
				c.mu.Lock()
				c.Sala = append(c.Sala, v)
				c.mu.Unlock()
			}
		case x.run == c.Run && c.R != nil:
			c.R.Recibe(x.op, x.b)
			if x.op == red.OpDatos {
				c.R.S = c.Hoja()
			}
		case x.op == red.OpDatos:
			_ = c.Aplica(x.b)
		}
	}
}

// Juega maneja al héroe hasta que termina la partida, se cumple el plazo, cae la conexión o para devuelve true.
func (c *Cliente) Juega(ctx context.Context, para func() bool) error {
	t := time.NewTicker(50 * time.Millisecond)
	defer t.Stop()
	for {
		c.Procesa()
		if c.R == nil || c.R.Fin != nil {
			return nil
		}
		if c.R.Err != nil {
			return c.R.Err
		}
		if !c.Vivo() {
			return ErrCorte
		}
		if para != nil && para() {
			return nil
		}
		c.R.Juega()
		select {
		case <-ctx.Done():
			return ctx.Err()
		case <-t.C:
		}
	}
}

// Avisado busca (y consume) un aviso inmediato con un código dado, esperando si hace falta.
func (c *Cliente) Avisado(cod int, tope time.Duration) (*Notif, error) {
	t0 := time.Now()
	for {
		c.mu.Lock()
		for i, n := range c.Notifs {
			if n.Cod == cod {
				c.Notifs = append(c.Notifs[:i:i], c.Notifs[i+1:]...)
				c.mu.Unlock()
				return &n, nil
			}
		}
		c.mu.Unlock()
		if time.Since(t0) > tope {
			return nil, fmt.Errorf("%s no ha recibido el aviso %d", c.Nick, cod)
		}
		time.Sleep(20 * time.Millisecond)
	}
}

// Recoge aplica los cambios de cuenta que han llegado como aviso.
func (c *Cliente) Recoge() {
	for {
		n, err := c.Avisado(juego.AvDatos, 0)
		if err != nil {
			return
		}
		_ = c.Aplica(n.D)
	}
}

// Canal entra en un canal de chat (tipo 1 = sala, 2 = privado) y devuelve su identificador.
func (c *Cliente) Canal(ctx context.Context, destino string, tipo int) (string, error) {
	e, err := c.Pregunta(ctx, "channel_join", map[string]any{"target": destino, "type": tipo, "persistence": true})
	if err != nil {
		return "", err
	}
	var x struct {
		ID string `json:"id"`
	}
	return x.ID, errors.Join(json.Unmarshal(e["channel"], &x))
}

// Escribe envía un mensaje de chat.
func (c *Cliente) Escribe(ctx context.Context, canal, txt string) error {
	b, _ := json.Marshal(map[string]string{"t": txt})
	_, err := c.Pregunta(ctx, "channel_message_send", map[string]any{"channel_id": canal, "content": string(b)})
	return err
}

// Bandeja devuelve y vacía los mensajes de chat recibidos.
func (c *Cliente) Bandeja() []Mensaje {
	c.mu.Lock()
	defer c.mu.Unlock()
	l := c.Chat
	c.Chat = nil
	return l
}

// EstadoSala es el último estado conocido de la sala.
func (c *Cliente) EstadoSala() map[string]any {
	c.Procesa()
	c.mu.Lock()
	defer c.mu.Unlock()
	for i := len(c.Sala) - 1; i >= 0; i-- {
		if c.Sala[i]["k"] == "sala" {
			return c.Sala[i]
		}
	}
	return nil
}
