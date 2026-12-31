package piloto

import (
	"encoding/json"
	"math/rand"

	"forja/internal/content"
	"forja/internal/red"
	"forja/internal/sim"
)

// Remoto es un piloto que solo conoce los mensajes de red: el mismo papel que cumple el juego en el móvil.
// Lo usan las pruebas de partida y el cliente de pruebas que se conecta al servidor real.
type Remoto struct {
	C     *content.Content
	S     *sim.Sheet
	V     *Vista
	P     *Piloto
	G     *Guia
	Envia func(op int64, b []byte)
	Datos func([]byte) // cambios de la cuenta
	Aviso func(string)
	Quiet bool // conectado pero sin jugar

	Fin    json.RawMessage
	Mapas  int
	Ticks  int
	Ultimo int
	Bytes  int64
	Err    error
	rng    *rand.Rand
	Nivel  int
	Lvl    int
	XP     int64
	NvUp   int // subidas de nivel vistas
	Botin  int // recogidas vistas
}

// NuevoRemoto prepara un piloto que hablará a través de envia.
func NuevoRemoto(c *content.Content, s *sim.Sheet, seed int64, envia func(op int64, b []byte)) *Remoto {
	return &Remoto{C: c, S: s, Envia: envia, rng: rand.New(rand.NewSource(seed))}
}

// Orden envía una orden de partida.
func (r *Remoto) Orden(k string, a int) {
	r.Envia(red.OpCmd, red.JSON(map[string]any{"k": k, "a": a}))
}

// Recibe procesa un mensaje del servidor.
func (r *Remoto) Recibe(op int64, b []byte) {
	r.Bytes += int64(len(b))
	fallo := func(err error) {
		if err != nil && r.Err == nil {
			r.Err = err
		}
	}
	switch op {
	case red.OpMapa:
		if r.V == nil {
			r.V = Nueva(r.C, nil, 0, r.rng.Float64)
			r.V.Reac, r.V.Fallo = 0.28, 0.06
		}
		if err := r.V.Mapa(b); err != nil {
			fallo(err)
			return
		}
		r.Mapas++
		if r.P == nil {
			r.P = NuevoPiloto(r.V, r.S)
			r.G = NuevaGuia(r.P)
			r.G.Activa, r.G.Orden = true, r.Orden
		}
		if int16(r.P.seq-r.V.Ack) < 0 {
			r.P.seq = r.V.Ack
		}
		r.G.Nivel = r.Nivel
		r.G.Reinicia()
		r.Orden("listo", 0)
	case red.OpTick:
		if r.V == nil {
			return
		}
		r.Ticks++
		n, m := r.V.Seen["nv"], r.V.Seen["bt"]
		fallo(r.V.Tick(b))
		r.NvUp += r.V.Seen["nv"] - n
		r.Botin += r.V.Seen["bt"] - m
		r.Ultimo = int(r.V.Prop0.Tick)
		r.P.Res, r.P.Spd, r.P.S = r.V.Prop0.Res, r.V.Prop0.Spd, r.S
	case red.OpDatos:
		if r.Datos != nil {
			r.Datos(b)
		}
	case red.OpFin:
		r.Fin = append(json.RawMessage(nil), b...)
	case red.OpAviso:
		if r.Aviso != nil {
			r.Aviso(string(b))
		}
	}
}

// Juega decide y envía el control de un paso de 50 ms.
func (r *Remoto) Juega() {
	if r.V == nil || r.V.M == nil || r.Quiet || r.Fin != nil || r.V.Us[r.V.Me] == nil {
		return
	}
	r.V.T += sim.DT / 2 // entre instantáneas el reloj local sigue avanzando
	var in sim.Input
	if r.G.Activa {
		in = r.G.Piensa()
	} else {
		in = r.P.Piensa()
	}
	r.Envia(red.OpInput, red.PonInputs([]sim.Input{in}))
}

// Olvida descarta el estado de la partida (se ha perdido la conexión).
func (r *Remoto) Olvida() {
	r.V, r.P, r.G, r.Fin = nil, nil, nil, nil
}
