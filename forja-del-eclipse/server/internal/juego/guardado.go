package juego

import (
	"context"
	"errors"
	"sync"
	"time"

	"forja/internal/seguro"
)

// Guardador lleva cada lote a la base de datos exactamente una vez y en orden, aunque haya cortes: cada cuenta
// tiene su cola y un envío fallido se repite con el mismo número de secuencia hasta que se confirma.
type Guardador struct {
	J     *Juego
	mu    sync.Mutex
	colas map[string]*cola
	wg    sync.WaitGroup
	Tope  time.Duration // cuánto se insiste antes de darlo por perdido
}

type cola struct {
	l      []*Guardado
	activa bool
	vacia  chan struct{}
}

// Guardado es un envío a la base de datos: un lote de partida o una simple recarga de la ficha.
type Guardado struct {
	UID, Run string
	H        int64
	P        *Plan
	Seq      int
	Lote     *Lote // nil = solo volver a leer la ficha
	Fin      func(*Vuelto)
}

// Vuelto es lo que queda guardado tras un envío.
type Vuelto struct {
	G   *Guardado
	S   *Sinc
	F   *Ficha // solo si ha cambiado la hoja de combate
	Lvl int    // nivel guardado (0 = sin datos)
	XP  int64
	Err error
}

// NuevoGuardador crea el guardador de un servidor.
func NuevoGuardador(j *Juego) *Guardador {
	return &Guardador{J: j, colas: map[string]*cola{}, Tope: 10 * time.Minute}
}

// Manda pone un envío en la cola de su cuenta.
func (g *Guardador) Manda(x *Guardado) {
	g.mu.Lock()
	defer g.mu.Unlock()
	c := g.colas[x.UID]
	if c == nil {
		c = &cola{vacia: make(chan struct{})}
		g.colas[x.UID] = c
	}
	c.l = append(c.l, x)
	if !c.activa {
		c.activa = true
		g.wg.Add(1)
		go g.trabaja(x.UID, c)
	}
}

func (g *Guardador) trabaja(uid string, c *cola) {
	defer g.wg.Done()
	for {
		g.mu.Lock()
		if len(c.l) == 0 {
			c.activa = false
			delete(g.colas, uid)
			close(c.vacia)
			g.mu.Unlock()
			return
		}
		x := c.l[0]
		c.l = c.l[1:]
		g.mu.Unlock()
		var v *Vuelto
		if !seguro.Corre("guardado", func() { v = g.guarda(x) }) {
			v = &Vuelto{G: x, Err: errors.New("fallo interno al guardar")}
		}
		if x.Fin != nil {
			seguro.Corre("aviso de guardado", func() { x.Fin(v) })
		}
	}
}

func (g *Guardador) guarda(x *Guardado) *Vuelto {
	v := &Vuelto{G: x}
	t0 := time.Now()
	for n := 0; ; n++ {
		ctx, cancela := context.WithTimeout(context.Background(), 15*time.Second)
		if x.Lote == nil {
			v.F, v.Err = g.J.Recarga(ctx, x.UID, x.H)
		} else {
			v.S, v.F, v.Err = g.J.Vuelca(ctx, x.UID, x.Run, x.H, x.P, x.Seq, x.Lote)
		}
		cancela()
		if v.Err == nil {
			break
		}
		if _, ok := EsDeJuego(v.Err); ok || time.Since(t0) > g.Tope {
			g.J.Log("guardado %s/%s #%d perdido: %v", x.UID, x.Run, x.Seq, v.Err)
			return v
		}
		if n == 0 {
			g.J.Log("guardado %s/%s #%d: %v (se reintenta)", x.UID, x.Run, x.Seq, v.Err)
		}
		time.Sleep(min(10*time.Second, time.Duration(200<<min(n, 6))*time.Millisecond))
	}
	if v.F != nil {
		v.Lvl, v.XP = v.F.Lvl, v.F.XP
	} else if v.S != nil {
		for _, c := range v.S.Ch {
			if c.ID == x.H {
				v.Lvl, v.XP = c.Lvl, c.XP
			}
		}
	}
	return v
}

// Espera aguarda a que una cuenta no tenga nada pendiente de guardar.
func (g *Guardador) Espera(ctx context.Context, uid string) error {
	g.mu.Lock()
	c := g.colas[uid]
	g.mu.Unlock()
	if c == nil {
		return nil
	}
	select {
	case <-c.vacia:
		return nil
	case <-ctx.Done():
		return ctx.Err()
	}
}

// Ocupa retiene el apagado mientras haya escrituras ajenas a las colas (n = 1 al empezar, −1 al acabar).
func (g *Guardador) Ocupa(n int) { g.wg.Add(n) }

// Pendientes es el número de cuentas con envíos sin confirmar.
func (g *Guardador) Pendientes() int {
	g.mu.Lock()
	defer g.mu.Unlock()
	return len(g.colas)
}

// Termina aguarda a que se vacíen todas las colas (apagado del servidor).
func (g *Guardador) Termina(tope time.Duration) bool {
	f := make(chan struct{})
	go func() { g.wg.Wait(); close(f) }()
	select {
	case <-f:
		return true
	case <-time.After(tope):
		return false
	}
}
