// Package seguro evita que un fallo imprevisto en una partida o en una petición tumbe el servidor entero: el
// módulo comparte proceso con Nakama, así que un pánico sin atender desconectaría a todos los jugadores.
package seguro

import (
	"runtime/debug"
	"sync/atomic"
)

var (
	registro atomic.Pointer[func(string, ...any)]
	fallos   atomic.Int64
)

// Registra fija dónde se anotan los fallos.
func Registra(f func(string, ...any)) { registro.Store(&f) }

// Fallos es el número de pánicos contenidos desde el arranque.
func Fallos() int64 { return fallos.Load() }

// Corre ejecuta f y convierte un pánico en una anotación con su traza. Devuelve false si lo hubo.
func Corre(que string, f func()) (ok bool) {
	defer func() {
		if r := recover(); r != nil {
			fallos.Add(1)
			if l := registro.Load(); l != nil {
				(*l)("PÁNICO en %s: %v\n%s", que, r, debug.Stack())
			}
			ok = false
		}
	}()
	f()
	return true
}

// Va ejecuta f en segundo plano con la misma protección.
func Va(que string, f func()) { go Corre(que, f) }
