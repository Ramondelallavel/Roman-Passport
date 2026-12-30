package piloto

import (
	"math/rand"

	"forja/internal/sim"
)

// Local conecta un piloto con un mundo en el mismo proceso, a través del mismo protocolo que usa un cliente.
type Local struct {
	W *sim.World
	U *sim.Unit
	P *Piloto
	b []byte
}

// NuevoLocal crea el enlace y recibe las unidades ya presentes.
func NuevoLocal(w *sim.World, u *sim.Unit, seed int64) *Local {
	r := rand.New(rand.NewSource(seed))
	v := Nueva(w.C, w.M, int(u.ID), r.Float64)
	l := &Local{W: w, U: u, P: NuevoPiloto(v, u.P.S)}
	v.T = w.T
	for _, x := range w.Units {
		if !x.Dead {
			e := w.SpawnEv(x, u)
			l.ev(&e)
		}
	}
	return l
}

func (l *Local) ev(e *sim.Ev) {
	if e.To != nil && e.To != l.U && e.To2 != l.U {
		return
	}
	if e.Near > 0 && l.U.Pos.Dist(e.At) > e.Near {
		return
	}
	l.b = e.Append(l.b[:0])
	if err := l.P.V.EvJSON(l.b); err != nil {
		panic(string(l.b) + ": " + err.Error())
	}
}

// Recibe procesa los sucesos del último paso y las posiciones visibles.
func (l *Local) Recibe() {
	v := l.P.V
	v.Avanza(l.W.T)
	v.M = l.W.M
	for i := range l.W.Out {
		l.ev(&l.W.Out[i])
	}
	for _, x := range l.W.Units {
		if x.Dead || x.Pos.Dist(l.U.Pos) > 44 {
			continue
		}
		u := v.Us[int(x.ID)]
		if u == nil {
			continue
		}
		u.P, u.Dir, u.HP, u.Max, u.Down = x.Pos, x.Dir, x.HP, x.MaxHP, x.Down
	}
	l.P.Res = l.U.P.Res
	l.P.S = l.U.P.S
	l.P.Spd = l.U.Spd
}

// Juega envía el control de este paso.
func (l *Local) Juega() { l.W.Push(l.U, l.P.Piensa()) }
