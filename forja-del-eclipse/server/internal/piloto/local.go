package piloto

import (
	"math/rand"

	"forja/internal/red"
	"forja/internal/sim"
)

// Local conecta un piloto con un mundo del mismo proceso a través del mismo protocolo que usa un cliente real:
// todo lo que ve y todo lo que envía pasa por la codificación de red.
type Local struct {
	W *sim.World
	U *sim.Unit
	E *red.Enlace
	P *Piloto
	G *Guia
	v int
}

// NuevoLocal crea el enlace y recibe el estado inicial.
func NuevoLocal(w *sim.World, u *sim.Unit, seed int64) *Local {
	r := rand.New(rand.NewSource(seed))
	v := Nueva(w.C, w.M, int(u.ID), r.Float64)
	l := &Local{W: w, U: u, P: NuevoPiloto(v, u.P.S), E: red.Nuevo(w, u), v: w.MapVer}
	if err := v.Mapa(red.JSON(red.Mapa(w, u))); err != nil {
		panic(err)
	}
	l.G = NuevaGuia(l.P)
	l.G.Orden = l.orden
	l.entrega()
	u.P.Ready = true
	return l
}

// orden ejecuta una orden de partida como lo haría el servidor.
func (l *Local) orden(k string, a int) {
	switch k {
	case "don":
		l.W.Pick(l.U, a)
	case "viaja":
		if m, ok := l.W.Mode.(*sim.ModoRegion); ok {
			m.Viaja(l.W, l.U, a)
		}
	}
}

func (l *Local) entrega() {
	if err := l.P.V.Tick(l.E.Paquete(l.W)); err != nil {
		panic(err)
	}
	l.P.Res, l.P.Spd, l.P.S = l.P.V.Prop0.Res, l.P.V.Prop0.Spd, l.U.P.S
}

// Recibe procesa el último paso (llamar tras Step y antes de vaciar Out). Las instantáneas llegan a 10 Hz.
func (l *Local) Recibe() {
	if l.v != l.W.MapVer {
		l.v = l.W.MapVer
		if err := l.P.V.Mapa(red.JSON(red.Mapa(l.W, l.U))); err != nil {
			panic(err)
		}
		l.G.Reinicia()
	}
	l.E.Recoge(l.W)
	if l.W.Tick%2 == 0 {
		l.entrega()
	} else {
		l.P.V.T = l.W.T
	}
}

// Juega envía el control de este paso (codificado y decodificado como en la red).
func (l *Local) Juega() {
	var in sim.Input
	if l.G.Activa {
		in = l.G.Piensa()
	} else {
		in = l.P.Piensa()
	}
	for _, x := range red.LeeInputs(red.PonInputs([]sim.Input{in})) {
		l.W.Push(l.U, x)
	}
}
