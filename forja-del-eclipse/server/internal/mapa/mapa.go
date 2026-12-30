// Package mapa contiene la rejilla del mundo, las colisiones, la búsqueda de rutas y los generadores.
package mapa

import (
	"encoding/base64"
	"math"
)

// Tipos de celda. La celda mide 1 m.
const (
	Suelo   = 0 // transitable
	Bloque  = 1 // muro, roca o arboleda: bloquea paso y visión
	Liquido = 2 // agua, lava, cieno: bloquea el paso salvo a voladores
	Camino  = 3
	Suelo2  = 4 // variante decorativa
	Vacio   = 5 // abismo: bloquea paso, no visión
	Bajo    = 6 // obstáculo bajo: bloquea paso, no visión
	Puente  = 7
	Alto    = 8 // terreno elevado transitable (a salvo de mareas)
)

// Vec es una posición o dirección en metros.
type Vec struct{ X, Y float64 }

func (a Vec) Add(b Vec) Vec             { return Vec{a.X + b.X, a.Y + b.Y} }
func (a Vec) Sub(b Vec) Vec             { return Vec{a.X - b.X, a.Y - b.Y} }
func (a Vec) Mul(k float64) Vec         { return Vec{a.X * k, a.Y * k} }
func (a Vec) Len() float64              { return math.Hypot(a.X, a.Y) }
func (a Vec) Dist(b Vec) float64        { return math.Hypot(a.X-b.X, a.Y-b.Y) }
func (a Vec) Dot(b Vec) float64         { return a.X*b.X + a.Y*b.Y }
func (a Vec) Ang() float64              { return math.Atan2(a.Y, a.X) }
func Pol(ang, r float64) Vec            { return Vec{math.Cos(ang) * r, math.Sin(ang) * r} }
func (a Vec) Lerp(b Vec, t float64) Vec { return Vec{a.X + (b.X-a.X)*t, a.Y + (b.Y-a.Y)*t} }

// Lim recorta la longitud del vector.
func (a Vec) Lim(l float64) Vec {
	if n := a.Len(); n > l && n > 0 {
		return a.Mul(l / n)
	}
	return a
}

func (a Vec) Norm() Vec {
	l := a.Len()
	if l < 1e-9 {
		return Vec{}
	}
	return Vec{a.X / l, a.Y / l}
}

// Rot gira el vector.
func (a Vec) Rot(ang float64) Vec {
	s, c := math.Sincos(ang)
	return Vec{a.X*c - a.Y*s, a.X*s + a.Y*c}
}

// POI es un punto de interés del mapa.
type POI struct {
	K    string  `json:"k"`
	ID   string  `json:"id,omitempty"`
	Name string  `json:"n,omitempty"`
	X    float64 `json:"x"`
	Y    float64 `json:"y"`
	R    float64 `json:"r,omitempty"`
	Lvl  int     `json:"l,omitempty"`
	I    int     `json:"i,omitempty"`
}

func (p POI) Pos() Vec { return Vec{p.X, p.Y} }

// Sala de mazmorra.
type Sala struct {
	X, Y, W, H int
	Kind       string // inicio, combate, elite, tesoro, jefe, mecanica
	Doors      []int  // índices de puertas
	Depth      int
}

func (s Sala) Centro() Vec { return Vec{float64(s.X) + float64(s.W)/2, float64(s.Y) + float64(s.H)/2} }

// Dentro indica si un punto está en la sala (con margen).
func (s Sala) Dentro(p Vec, m float64) bool {
	return p.X >= float64(s.X)+m && p.Y >= float64(s.Y)+m && p.X <= float64(s.X+s.W)-m && p.Y <= float64(s.Y+s.H)-m
}

// Puerta es un conjunto de celdas que se abre o cierra.
type Puerta struct {
	X, Y, W, H int
	Kind       string // reja, muro (rompible), sello (jefe)
	A, B       int    // salas que comunica
	Closed     bool
}

// Mapa es la rejilla con sus puntos de interés.
type Mapa struct {
	W, H   int
	C      []uint8
	Dyn    []uint8 // celdas bloqueadas dinámicamente (puertas cerradas, muros de hueso…)
	Theme  string
	Seed   int64
	Start  Vec
	POIs   []POI
	Salas  []Sala
	Doors  []*Puerta
	Lvl    []uint8 // nivel sugerido por celda de 8 m (regiones)
	LvlW   int
	Kind   string
	Radius float64 // arenas circulares
	Center Vec
}

// Nuevo crea un mapa lleno de la celda dada.
func Nuevo(w, h int, fill uint8) *Mapa {
	m := &Mapa{W: w, H: h, C: make([]uint8, w*h), Dyn: make([]uint8, w*h)}
	for i := range m.C {
		m.C[i] = fill
	}
	return m
}

func (m *Mapa) In(x, y int) bool { return x >= 0 && y >= 0 && x < m.W && y < m.H }

// At devuelve la celda (fuera del mapa = bloque).
func (m *Mapa) At(x, y int) uint8 {
	if !m.In(x, y) {
		return Bloque
	}
	return m.C[y*m.W+x]
}

func (m *Mapa) Set(x, y int, v uint8) {
	if m.In(x, y) {
		m.C[y*m.W+x] = v
	}
}

// Bloq indica si la celda impide el paso.
func (m *Mapa) Bloq(x, y int, vuela bool) bool {
	if !m.In(x, y) {
		return true
	}
	i := y*m.W + x
	if m.Dyn[i] != 0 {
		return true
	}
	switch m.C[i] {
	case Bloque:
		return true
	case Liquido, Vacio, Bajo:
		return !vuela
	}
	return false
}

// Opaca indica si la celda bloquea visión y proyectiles.
func (m *Mapa) Opaca(x, y int) bool {
	if !m.In(x, y) {
		return true
	}
	i := y*m.W + x
	return m.C[i] == Bloque || m.Dyn[i] == 1
}

// BloqP indica si el punto cae en una celda no transitable.
func (m *Mapa) BloqP(p Vec, vuela bool) bool {
	return m.Bloq(int(math.Floor(p.X)), int(math.Floor(p.Y)), vuela)
}

// Libre indica si un círculo cabe en la posición.
func (m *Mapa) Libre(p Vec, r float64, vuela bool) bool {
	x0, x1 := int(math.Floor(p.X-r)), int(math.Floor(p.X+r))
	y0, y1 := int(math.Floor(p.Y-r)), int(math.Floor(p.Y+r))
	for y := y0; y <= y1; y++ {
		for x := x0; x <= x1; x++ {
			if m.Bloq(x, y, vuela) {
				cx := clamp(p.X, float64(x), float64(x+1))
				cy := clamp(p.Y, float64(y), float64(y+1))
				dx, dy := p.X-cx, p.Y-cy
				if dx*dx+dy*dy < r*r {
					return false
				}
			}
		}
	}
	return true
}

func clamp(v, a, b float64) float64 { return math.Max(a, math.Min(b, v)) }

// Resuelve empuja el círculo fuera de las celdas bloqueadas. El cliente replica este mismo algoritmo.
func (m *Mapa) Resuelve(p Vec, r float64, vuela bool) Vec {
	for it := 0; it < 3; it++ {
		moved := false
		x0, x1 := int(math.Floor(p.X-r)), int(math.Floor(p.X+r))
		y0, y1 := int(math.Floor(p.Y-r)), int(math.Floor(p.Y+r))
		for y := y0; y <= y1; y++ {
			for x := x0; x <= x1; x++ {
				if !m.Bloq(x, y, vuela) {
					continue
				}
				fx, fy := float64(x), float64(y)
				cx := clamp(p.X, fx, fx+1)
				cy := clamp(p.Y, fy, fy+1)
				dx, dy := p.X-cx, p.Y-cy
				d2 := dx*dx + dy*dy
				if d2 >= r*r {
					continue
				}
				if d2 > 1e-12 {
					d := math.Sqrt(d2)
					k := (r - d) / d
					p.X += dx * k
					p.Y += dy * k
				} else {
					// Centro dentro de la celda: sale por el lado más corto.
					l, rr, u, dn := p.X-fx, fx+1-p.X, p.Y-fy, fy+1-p.Y
					mn := math.Min(math.Min(l, rr), math.Min(u, dn))
					switch mn {
					case l:
						p.X = fx - r
					case rr:
						p.X = fx + 1 + r
					case u:
						p.Y = fy - r
					default:
						p.Y = fy + 1 + r
					}
				}
				moved = true
			}
		}
		if !moved {
			break
		}
	}
	return p
}

// Mueve desplaza un círculo con deslizamiento por paredes.
func (m *Mapa) Mueve(p, d Vec, r float64, vuela bool) Vec {
	l := d.Len()
	n := int(math.Ceil(l / 0.4))
	if n < 1 {
		return p
	}
	st := d.Mul(1 / float64(n))
	for i := 0; i < n; i++ {
		q := m.Resuelve(p.Add(st), r, vuela)
		if !m.Libre(q, r*0.9, vuela) {
			return p
		}
		p = q
	}
	return p
}

// Barrido avanza en línea recta hasta chocar; devuelve el punto final.
func (m *Mapa) Barrido(p Vec, dir, dist, r float64, vuela bool) Vec {
	st := Pol(dir, 0.25)
	for d := 0.0; d < dist; d += 0.25 {
		q := p.Add(st)
		if !m.Libre(q, r, vuela) {
			return p
		}
		p = q
	}
	return p
}

// Cercano devuelve la posición libre más próxima a p.
func (m *Mapa) Cercano(p Vec, r float64, vuela bool) Vec {
	if m.Libre(p, r, vuela) {
		return p
	}
	for d := 0.5; d < 24; d += 0.5 {
		n := 8 + int(d*4)
		for i := 0; i < n; i++ {
			q := p.Add(Pol(float64(i)*2*math.Pi/float64(n), d))
			if m.Libre(q, r, vuela) {
				return q
			}
		}
	}
	return m.Start
}

// Ve indica si hay línea de visión entre dos puntos.
func (m *Mapa) Ve(a, b Vec) bool {
	d := b.Sub(a)
	n := int(math.Ceil(d.Len() / 0.5))
	for i := 1; i < n; i++ {
		p := a.Add(d.Mul(float64(i) / float64(n)))
		if m.Opaca(int(math.Floor(p.X)), int(math.Floor(p.Y))) {
			return false
		}
	}
	return true
}

// Cruza indica si una línea recta no atraviesa muros ni puertas cerradas (sí fosos y obstáculos bajos).
func (m *Mapa) Cruza(a, b Vec) bool {
	d := b.Sub(a)
	n := int(math.Ceil(d.Len() / 0.25))
	for i := 0; i <= n; i++ {
		p := a.Add(d.Mul(float64(i) / float64(max(1, n))))
		x, y := int(math.Floor(p.X)), int(math.Floor(p.Y))
		if !m.In(x, y) || m.C[y*m.W+x] == Bloque || m.Dyn[y*m.W+x] != 0 {
			return false
		}
	}
	return true
}

// Llega indica si existe un camino completo entre dos puntos.
func (m *Mapa) Llega(a, b Vec, r float64, vuela bool, nodos int) bool {
	if m.PasoLibre(a, b, r*0.8, vuela) {
		return true
	}
	c := m.Ruta(a, b, math.Min(r, 0.75), vuela, nodos)
	if len(c) == 0 {
		return int(a.X) == int(b.X) && int(a.Y) == int(b.Y)
	}
	f := c[len(c)-1]
	return int(f.X) == int(b.X) && int(f.Y) == int(b.Y)
}

// PasoLibre indica si un círculo puede ir en línea recta de a a b.
func (m *Mapa) PasoLibre(a, b Vec, r float64, vuela bool) bool {
	d := b.Sub(a)
	n := int(math.Ceil(d.Len() / 0.3))
	for i := 1; i <= n; i++ {
		if !m.Libre(a.Add(d.Mul(float64(i)/float64(n))), r, vuela) {
			return false
		}
	}
	return true
}

type nodo struct {
	i    int32
	f, g float32
}

// Ruta busca un camino con A* (límite de nodos). Si no llega, conduce hasta el punto alcanzable más próximo.
func (m *Mapa) Ruta(a, b Vec, r float64, vuela bool, lim int) []Vec {
	ax, ay := int(a.X), int(a.Y)
	bx, by := int(b.X), int(b.Y)
	if !m.In(ax, ay) || !m.In(bx, by) {
		return nil
	}
	pad := 0
	if r > 0.75 {
		pad = int(math.Ceil(r - 0.5))
	}
	free := func(x, y int) bool {
		if pad == 0 {
			return !m.Bloq(x, y, vuela)
		}
		return m.Libre(Vec{float64(x) + 0.5, float64(y) + 0.5}, r, vuela)
	}
	start, goal := int32(ay*m.W+ax), int32(by*m.W+bx)
	came := make(map[int32]int32, 256)
	gs := map[int32]float32{start: 0}
	h := func(i int32) float32 {
		dx := math.Abs(float64(int(i)%m.W - bx))
		dy := math.Abs(float64(int(i)/m.W - by))
		return float32(math.Max(dx, dy) + 0.41*math.Min(dx, dy))
	}
	heap := []nodo{{start, h(start), 0}}
	push := func(n nodo) {
		heap = append(heap, n)
		i := len(heap) - 1
		for i > 0 {
			p := (i - 1) / 2
			if heap[p].f <= heap[i].f {
				break
			}
			heap[p], heap[i] = heap[i], heap[p]
			i = p
		}
	}
	pop := func() nodo {
		n := heap[0]
		l := len(heap) - 1
		heap[0] = heap[l]
		heap = heap[:l]
		i := 0
		for {
			c := 2*i + 1
			if c >= l {
				break
			}
			if c+1 < l && heap[c+1].f < heap[c].f {
				c++
			}
			if heap[i].f <= heap[c].f {
				break
			}
			heap[i], heap[c] = heap[c], heap[i]
			i = c
		}
		return n
	}
	best, bestH := start, h(start)
	closed := map[int32]bool{}
	for it := 0; len(heap) > 0 && it < lim; it++ {
		n := pop()
		if n.i == goal {
			best = goal
			break
		}
		if closed[n.i] {
			continue
		}
		closed[n.i] = true
		x, y := int(n.i)%m.W, int(n.i)/m.W
		if hh := h(n.i); hh < bestH {
			best, bestH = n.i, hh
		}
		for dy := -1; dy <= 1; dy++ {
			for dx := -1; dx <= 1; dx++ {
				if dx == 0 && dy == 0 {
					continue
				}
				nx, ny := x+dx, y+dy
				if !free(nx, ny) {
					continue
				}
				c := float32(1)
				if dx != 0 && dy != 0 {
					if !free(x+dx, y) || !free(x, y+dy) {
						continue
					}
					c = 1.41
				}
				ni := int32(ny*m.W + nx)
				g := n.g + c
				if o, ok := gs[ni]; ok && o <= g {
					continue
				}
				gs[ni] = g
				came[ni] = n.i
				push(nodo{ni, g + h(ni), g})
			}
		}
	}
	if best == start {
		return nil
	}
	var rev []Vec
	for i := best; i != start; i = came[i] {
		rev = append(rev, Vec{float64(int(i)%m.W) + 0.5, float64(int(i)/m.W) + 0.5})
	}
	out := make([]Vec, 0, len(rev))
	for i := len(rev) - 1; i >= 0; i-- {
		out = append(out, rev[i])
	}
	// Suaviza saltando puntos con paso directo.
	sm := out[:0:0]
	cur := a
	for i := 0; i < len(out); {
		j := i
		for k := min(len(out)-1, i+12); k > i; k-- {
			if m.PasoLibre(cur, out[k], r, vuela) {
				j = k
				break
			}
		}
		sm = append(sm, out[j])
		cur = out[j]
		i = j + 1
	}
	return sm
}

// PonPuerta cierra o abre una puerta. El valor 2 deja ver a través (rejas).
func (m *Mapa) PonPuerta(i int, cerrada bool) {
	d := m.Doors[i]
	d.Closed = cerrada
	v := uint8(0)
	if cerrada {
		v = 2
		if d.Kind == "muro" {
			v = 1
		}
	}
	for y := d.Y; y < d.Y+d.H; y++ {
		for x := d.X; x < d.X+d.W; x++ {
			if m.In(x, y) {
				m.Dyn[y*m.W+x] = v
			}
		}
	}
}

// NivelEn devuelve el nivel sugerido de una posición.
func (m *Mapa) NivelEn(p Vec) int {
	if len(m.Lvl) == 0 {
		return 0
	}
	x, y := int(p.X)/8, int(p.Y)/8
	x, y = max(0, min(m.LvlW-1, x)), max(0, min(len(m.Lvl)/m.LvlW-1, y))
	return int(m.Lvl[y*m.LvlW+x])
}

// Codifica comprime la rejilla (RLE + base64) para el cliente.
func (m *Mapa) Codifica() string {
	out := make([]byte, 0, len(m.C)/4)
	for i := 0; i < len(m.C); {
		j := i
		for j < len(m.C) && m.C[j] == m.C[i] && j-i < 4096 {
			j++
		}
		n := j - i
		// 4 bits de tipo; longitud en 12 bits.
		out = append(out, m.C[i]<<4|byte((n-1)>>8), byte(n-1))
		i = j
	}
	return base64.StdEncoding.EncodeToString(out)
}

// POI busca un punto por tipo e id.
func (m *Mapa) POI(k, id string) *POI {
	for i := range m.POIs {
		if m.POIs[i].K == k && (id == "" || m.POIs[i].ID == id) {
			return &m.POIs[i]
		}
	}
	return nil
}
