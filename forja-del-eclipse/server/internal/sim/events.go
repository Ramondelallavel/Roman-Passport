package sim

import (
	"math"
	"strconv"

	"forja/internal/mapa"
)

// V es un vector del mundo.
type V = mapa.Vec

// Ev es un suceso visible para los clientes. Se codifica como lista JSON compacta: ["k",a,b,…].
type Ev struct {
	K    string
	A    []any
	At   V
	Near float64 // 0 = todos los jugadores de la partida
	To   *Unit   // solo este jugador…
	To2  *Unit   // …y este
}

// Note es un suceso para la capa de progresión (misiones, botín, logros).
type Note struct {
	K    string
	P    *Unit // jugador afectado (nil = todos los presentes)
	U    *Unit // enemigo implicado
	ID   string
	N    float64
	At   V
	Data any
}

const vista = 46.0

func (w *World) ev(k string, at V, a ...any) {
	w.Out = append(w.Out, Ev{K: k, A: a, At: at, Near: vista})
}

func (w *World) evAll(k string, a ...any) { w.Out = append(w.Out, Ev{K: k, A: a}) }

func (w *World) evTo(u *Unit, k string, a ...any) {
	if u != nil && u.Kind == KPlayer {
		w.Out = append(w.Out, Ev{K: k, A: a, To: u})
	}
}

// Para manda un suceso privado a un héroe (capa de progresión).
func (w *World) Para(u *Unit, k string, a ...any) { w.evTo(u, k, a...) }

// Todos manda un suceso a todos los presentes.
func (w *World) Todos(k string, a ...any) { w.evAll(k, a...) }

func (w *World) note(n Note) { w.Notes = append(w.Notes, n) }

// Append codifica el suceso.
func (e *Ev) Append(b []byte) []byte {
	b = append(b, '[')
	b = strconv.AppendQuote(b, e.K)
	for _, a := range e.A {
		b = append(b, ',')
		b = appendAny(b, a)
	}
	return append(b, ']')
}

func appendNum(b []byte, f float64) []byte {
	if math.IsNaN(f) || math.IsInf(f, 0) {
		return append(b, '0')
	}
	f = math.Round(f*100) / 100
	return strconv.AppendFloat(b, f, 'f', -1, 64)
}

func appendAny(b []byte, a any) []byte {
	switch v := a.(type) {
	case nil:
		return append(b, "null"...)
	case bool:
		if v {
			return append(b, '1')
		}
		return append(b, '0')
	case int:
		return strconv.AppendInt(b, int64(v), 10)
	case int64:
		return strconv.AppendInt(b, v, 10)
	case uint16:
		return strconv.AppendInt(b, int64(v), 10)
	case uint8:
		return strconv.AppendInt(b, int64(v), 10)
	case float64:
		return appendNum(b, v)
	case string:
		return appendStr(b, v)
	case V:
		b = appendNum(b, v.X)
		b = append(b, ',')
		return appendNum(b, v.Y)
	case []any:
		b = append(b, '[')
		for i, x := range v {
			if i > 0 {
				b = append(b, ',')
			}
			b = appendAny(b, x)
		}
		return append(b, ']')
	case []string:
		b = append(b, '[')
		for i, x := range v {
			if i > 0 {
				b = append(b, ',')
			}
			b = appendStr(b, x)
		}
		return append(b, ']')
	case []int:
		b = append(b, '[')
		for i, x := range v {
			if i > 0 {
				b = append(b, ',')
			}
			b = strconv.AppendInt(b, int64(x), 10)
		}
		return append(b, ']')
	case []uint16:
		b = append(b, '[')
		for i, x := range v {
			if i > 0 {
				b = append(b, ',')
			}
			b = strconv.AppendInt(b, int64(x), 10)
		}
		return append(b, ']')
	case Raw:
		return append(b, v...)
	}
	panic("tipo de suceso no soportado")
}

// Raw es JSON ya codificado.
type Raw []byte

func appendStr(b []byte, s string) []byte {
	b = append(b, '"')
	for _, r := range s {
		switch {
		case r == '"' || r == '\\':
			b = append(b, '\\', byte(r))
		case r == '\n':
			b = append(b, '\\', 'n')
		case r < 0x20:
			b = append(b, ' ')
		default:
			b = append(b, string(r)...)
		}
	}
	return append(b, '"')
}
