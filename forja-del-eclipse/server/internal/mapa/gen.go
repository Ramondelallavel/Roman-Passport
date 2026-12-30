package mapa

import (
	"fmt"
	"hash/fnv"
	"math"
	"math/rand"
	"sort"
	"strings"

	"forja/internal/content"
)

// Ruido de valor con interpolación suave.
type ruido struct{ s uint32 }

func (n ruido) h(x, y int32) float64 {
	v := uint32(x)*374761393 + uint32(y)*668265263 + n.s*2246822519
	v = (v ^ (v >> 13)) * 1274126177
	v ^= v >> 16
	return float64(v&0xffffff) / float64(0xffffff)
}

func (n ruido) v(x, y float64) float64 {
	xi, yi := math.Floor(x), math.Floor(y)
	fx, fy := x-xi, y-yi
	fx, fy = fx*fx*(3-2*fx), fy*fy*(3-2*fy)
	a, b := n.h(int32(xi), int32(yi)), n.h(int32(xi)+1, int32(yi))
	c, d := n.h(int32(xi), int32(yi)+1), n.h(int32(xi)+1, int32(yi)+1)
	return (a+(b-a)*fx)*(1-fy) + (c+(d-c)*fx)*fy
}

func (n ruido) fbm(x, y float64) float64 {
	return n.v(x, y)*0.55 + n.v(x*2.1+7, y*2.1+3)*0.3 + n.v(x*4.3+1, y*4.3+9)*0.15
}

// Semilla convierte un texto en semilla estable.
func Semilla(s string) int64 {
	h := fnv.New64a()
	h.Write([]byte(s))
	return int64(h.Sum64() >> 1)
}

func (m *Mapa) disco(c Vec, r float64, v uint8, f func(uint8) bool) {
	for y := int(c.Y - r - 1); y <= int(c.Y+r+1); y++ {
		for x := int(c.X - r - 1); x <= int(c.X+r+1); x++ {
			if m.In(x, y) && math.Hypot(float64(x)+0.5-c.X, float64(y)+0.5-c.Y) <= r && (f == nil || f(m.At(x, y))) {
				m.Set(x, y, v)
			}
		}
	}
}

// Plantilla de posiciones de los 8 lugares, el altar del jefe y puntos singulares (coordenadas 0-1).
var plLugares = [8][2]float64{{0.5, 0.88}, {0.2, 0.74}, {0.79, 0.72}, {0.47, 0.6}, {0.14, 0.42}, {0.83, 0.42}, {0.42, 0.32}, {0.7, 0.17}}
var plAltar = [2]float64{0.3, 0.11}
var plMaz = [3][2]float64{{0.33, 0.7}, {0.66, 0.52}, {0.2, 0.25}}
var plArena = [2]float64{0.9, 0.58}
var plMundial = [2]float64{0.58, 0.42}

type perfil struct {
	umbral float64 // más alto = más espacio abierto
	liq    float64 // densidad de charcos
	rio    int
	liqT   uint8
	bajo   float64
	escala float64
}

var perfiles = map[string]perfil{
	"bosque":    {0.56, 0.24, 1, Liquido, 0.012, 13},
	"montanas":  {0.545, 0.12, 0, Vacio, 0.016, 15},
	"desierto":  {0.62, 0.1, 0, Liquido, 0.01, 18},
	"pantanos":  {0.585, 0.36, 2, Liquido, 0.012, 12},
	"congelado": {0.58, 0.24, 1, Liquido, 0.012, 15},
	"muertos":   {0.57, 0.14, 1, Liquido, 0.018, 11},
	"dragon":    {0.56, 0.3, 2, Liquido, 0.014, 14},
	"eclipse":   {0.575, 0.36, 1, Vacio, 0.012, 13},
}

// motivos cuenta por qué se descartan intentos (diagnóstico de una generación).
type motivos map[string]int

// TamRegion es el lado del mapa de una región.
const TamRegion = 192

// Region genera el mapa fijo de una región.
func Region(ct *content.Content, g *content.Region) *Mapa {
	motivo := motivos{}
	for intento := int64(0); ; intento++ {
		m := genRegion(ct, g, Semilla(g.ID)+intento*7919, motivo)
		if m != nil {
			return m
		}
		if intento > 60 {
			panic(fmt.Sprint("no se pudo generar ", g.ID, motivo))
		}
	}
}

func genRegion(ct *content.Content, g *content.Region, seed int64, motivo motivos) *Mapa {
	const N = TamRegion
	rng := rand.New(rand.NewSource(seed))
	pf := perfiles[g.ID]
	m := Nuevo(N, N, Bloque)
	m.Seed, m.Theme, m.Kind = seed, g.ID, "region"
	n1, n2, n3 := ruido{uint32(seed)}, ruido{uint32(seed >> 8)}, ruido{uint32(seed >> 16)}
	flip := rng.Intn(2) == 1
	pos := func(p [2]float64, jit float64) Vec {
		x, y := p[0], p[1]
		if flip {
			x = 1 - x
		}
		return Vec{x*N + (rng.Float64()-0.5)*jit, y*N + (rng.Float64()-0.5)*jit}
	}
	var nodes []Vec
	var radios []float64
	for i, p := range plLugares {
		nodes = append(nodes, pos(p, 10))
		r := 11 + rng.Float64()*3
		if i == 0 {
			r = 14
		}
		radios = append(radios, r)
	}
	altar := pos(plAltar, 6)
	mund := pos(plMundial, 6)
	arena := pos(plArena, 4)
	nodes, radios = append(nodes, altar, mund, arena), append(radios, 13, 17, 8)
	var maz []Vec
	for _, p := range plMaz {
		v := pos(p, 8)
		maz = append(maz, v)
		nodes, radios = append(nodes, v), append(radios, 7.5)
	}
	// Terreno base.
	for y := 0; y < N; y++ {
		for x := 0; x < N; x++ {
			fx, fy := float64(x)/pf.escala, float64(y)/pf.escala
			v := n1.fbm(fx, fy)
			borde := math.Min(math.Min(float64(x), float64(N-1-x)), math.Min(float64(y), float64(N-1-y)))
			v += math.Max(0, (9-borde+n2.v(fx*2, fy*2)*4)*0.05)
			if v < pf.umbral {
				m.Set(x, y, Suelo)
				if n3.fbm(fx*1.3, fy*1.3) > 0.58 {
					m.Set(x, y, Suelo2)
				}
			}
		}
	}
	// Charcos.
	for y := 0; y < N; y++ {
		for x := 0; x < N; x++ {
			borde := math.Min(math.Min(float64(x), float64(N-1-x)), math.Min(float64(y), float64(N-1-y)))
			if borde > 7 && n2.fbm(float64(x)/17+40, float64(y)/17+40) < pf.liq {
				m.Set(x, y, pf.liqT)
			}
		}
	}
	// Ríos que cruzan de lado a lado.
	for r := 0; r < pf.rio; r++ {
		y := N * (0.36 + 0.3*float64(r) + rng.Float64()*0.06)
		for x := 0.0; x < N; x += 0.5 {
			yy := y + (n3.fbm(x/26, float64(r)*9)-0.5)*46
			w := 2.2 + n2.v(x/14, float64(r)*5)*2.2
			m.disco(Vec{x, yy}, w, pf.liqT, nil)
		}
	}
	// Claros.
	for i, c := range nodes {
		r := radios[i]
		for y := int(c.Y - r - 4); y <= int(c.Y+r+4); y++ {
			for x := int(c.X - r - 4); x <= int(c.X+r+4); x++ {
				d := math.Hypot(float64(x)+0.5-c.X, float64(y)+0.5-c.Y)
				if m.In(x, y) && d < r+(n1.v(float64(x)/3, float64(y)/3)-0.5)*4 && x > 3 && y > 3 && x < N-4 && y < N-4 {
					if v := m.At(x, y); v == Bloque || v == Liquido || v == Vacio {
						m.Set(x, y, Suelo)
					}
				}
			}
		}
	}
	// Caminos: árbol de expansión mínima más algunos atajos.
	type ar struct {
		a, b int
		d    float64
	}
	var es []ar
	for i := range nodes {
		for j := i + 1; j < len(nodes); j++ {
			es = append(es, ar{i, j, nodes[i].Dist(nodes[j])})
		}
	}
	sort.Slice(es, func(i, j int) bool { return es[i].d < es[j].d })
	par := make([]int, len(nodes))
	for i := range par {
		par[i] = i
	}
	var find func(int) int
	find = func(i int) int {
		if par[i] != i {
			par[i] = find(par[i])
		}
		return par[i]
	}
	var use []ar
	extra := 0
	for _, e := range es {
		a, b := find(e.a), find(e.b)
		if a != b {
			par[a] = b
			use = append(use, e)
		} else if extra < 4 && e.d < 62 && e.d > 30 {
			use = append(use, e)
			extra++
		}
	}
	for k, e := range use {
		a, b := nodes[e.a], nodes[e.b]
		d := b.Sub(a)
		nor := Vec{-d.Y, d.X}.Norm()
		for t := 0.0; t <= 1; t += 0.4 / e.d {
			off := (n1.fbm(t*e.d/14, float64(k)*3.7) - 0.5) * 22 * math.Sin(t*math.Pi)
			p := a.Add(d.Mul(t)).Add(nor.Mul(off))
			p.X, p.Y = clamp(p.X, 6, N-6), clamp(p.Y, 6, N-6)
			m.disco(p, 2.9, Puente, func(v uint8) bool { return v == Liquido || v == Vacio })
			m.disco(p, 3.3, Suelo, func(v uint8) bool { return v == Bloque })
			m.disco(p, 1.35, Camino, func(v uint8) bool { return v == Suelo || v == Suelo2 })
		}
	}
	// Obstáculos bajos dispersos.
	for y := 6; y < N-6; y++ {
		for x := 6; x < N-6; x++ {
			if v := m.At(x, y); (v == Suelo || v == Suelo2) && rng.Float64() < pf.bajo {
				near := false
				for _, c := range nodes {
					if c.Dist(Vec{float64(x), float64(y)}) < 9 {
						near = true
					}
				}
				if !near {
					m.Set(x, y, Bajo)
				}
			}
		}
	}
	m.Start = m.Cercano(nodes[0].Add(Vec{0, 5}), 0.6, false)
	dist := m.inunda(m.Start)
	// Lo inalcanzable se sella; los charcos aislados se conservan.
	for i, v := range m.C {
		if dist[i] < 0 && (v == Suelo || v == Suelo2 || v == Camino || v == Puente || v == Alto) {
			m.C[i] = Bloque
		}
	}
	ok := 0
	maxd := 1
	for i, v := range dist {
		if v >= 0 {
			ok++
			maxd = max(maxd, v)
		}
		_ = i
	}
	if float64(ok) < 0.36*N*N {
		motivo[fmt.Sprintf("poco espacio %d%%", ok*100/(N*N))]++
		return nil
	}
	for i, c := range nodes {
		p := m.Cercano(c, 1.2, false)
		if p.Dist(c) > 7 || dist[int(p.Y)*N+int(p.X)] < 0 {
			motivo[fmt.Sprint("nodo ", i)]++
			return nil
		}
		nodes[i] = p
	}
	altar, mund, arena = nodes[8], nodes[9], nodes[10]
	copy(maz, nodes[11:])
	// Nivel por distancia recorrida desde el campamento.
	m.LvlW = N / 8
	m.Lvl = make([]uint8, m.LvlW*m.LvlW)
	da := float64(dist[int(altar.Y)*N+int(altar.X)])
	for cy := 0; cy < m.LvlW; cy++ {
		for cx := 0; cx < m.LvlW; cx++ {
			best := -1
			for y := cy * 8; y < cy*8+8; y++ {
				for x := cx * 8; x < cx*8+8; x++ {
					if d := dist[y*N+x]; d >= 0 && (best < 0 || d < best) {
						best = d
					}
				}
			}
			t := 1.0
			if best >= 0 {
				t = clamp((float64(best)-14)/(da*0.95), 0, 1)
			}
			m.Lvl[cy*m.LvlW+cx] = uint8(math.Round(float64(g.Lvl[0]) + (float64(g.Lvl[1])-1-float64(g.Lvl[0]))*math.Pow(t, 0.95)))
		}
	}
	add := func(p POI) { m.POIs = append(m.POIs, p) }
	lv := func(p Vec) int { return m.NivelEn(p) }
	for i, nm := range g.Places {
		add(POI{K: "lugar", ID: fmt.Sprintf("%s:%d", g.ID, i), Name: nm, X: nodes[i].X, Y: nodes[i].Y, R: radios[i] + 2, I: i, Lvl: lv(nodes[i])})
		h := m.Cercano(nodes[i].Add(Pol(rng.Float64()*6.28, 4)), 0.8, false)
		if i == 0 {
			h = m.Cercano(nodes[0], 1, false)
		}
		add(POI{K: "hoguera", ID: fmt.Sprintf("%s:%d", g.ID, i), Name: nm, X: h.X, Y: h.Y, I: i})
	}
	for i, n := range g.Npcs {
		p := m.Cercano(nodes[0].Add(Pol(-2.4+float64(i)*0.95, 6.5)), 0.7, false)
		add(POI{K: "npc", ID: n.ID, Name: n.Name, X: p.X, Y: p.Y, I: i})
	}
	for i, d := range g.Dungeons {
		add(POI{K: "mazmorra", ID: d.ID, Name: d.Name, X: maz[i].X, Y: maz[i].Y, R: 3, Lvl: d.Lvl, I: i})
	}
	add(POI{K: "arena", ID: g.Arena.ID, Name: g.Arena.Name, X: arena.X, Y: arena.Y, R: 3, Lvl: g.Arena.Lvl})
	add(POI{K: "altar", ID: g.Boss, Name: ct.Bosses[g.Boss].Name, X: altar.X, Y: altar.Y, R: 4, Lvl: g.Lvl[1]})
	add(POI{K: "mundial", ID: g.World, Name: ct.Bosses[g.World].Name, X: mund.X, Y: mund.Y, R: 5, Lvl: g.Lvl[1]})
	// Reparto con distancia mínima.
	var used []Vec
	for _, p := range m.POIs {
		used = append(used, p.Pos())
	}
	pick := func(minD, campD, r float64, cond func(Vec) bool) (Vec, bool) {
		for t := 0; t < 900; t++ {
			p := Vec{8 + rng.Float64()*(N-16), 8 + rng.Float64()*(N-16)}
			if m.At(int(p.X), int(p.Y)) == Puente || !m.Libre(p, r, false) || dist[int(p.Y)*N+int(p.X)] < 0 || p.Dist(nodes[0]) < campD || (cond != nil && !cond(p)) {
				continue
			}
			bad := false
			for _, u := range used {
				if u.Dist(p) < minD {
					bad = true
					break
				}
			}
			if !bad {
				used = append(used, p)
				return p, true
			}
		}
		return Vec{}, false
	}
	junto := func(p Vec) bool { // cerca de una pared: rincones para cofres y secretos
		for a := 0.0; a < 6.28; a += 0.79 {
			q := p.Add(Pol(a, 2))
			if m.At(int(q.X), int(q.Y)) == Bloque {
				return true
			}
		}
		return false
	}
	for _, s := range g.Secrets {
		if s.Kind == "cazar" {
			continue
		}
		near := -1
		for i, nm := range g.Places {
			for _, w := range strings.Fields(nm) {
				if len([]rune(w)) >= 5 && strings.Contains(s.Hint, w) {
					near = i
				}
			}
		}
		for k := 0; k < s.N; k++ {
			var p Vec
			ok := false
			if near >= 0 && s.N <= 5 {
				c, r := nodes[near], radios[near]
				p, ok = pick(4, 10, 0.9, func(v Vec) bool {
					return v.Dist(c) < r+6 && (s.Kind != "romper" || junto(v))
				})
			}
			if !ok {
				p, ok = pick(9, 26, 0.9, func(v Vec) bool { return s.Kind != "romper" || junto(v) })
			}
			if !ok {
				motivo["secreto "+s.ID]++
				return nil
			}
			add(POI{K: "secreto", ID: s.ID, Name: s.Obj, X: p.X, Y: p.Y, I: k, R: 1.4})
		}
	}
	put := func(k string, n int, minD, camp, r float64, cond func(Vec) bool) bool {
		for i := 0; i < n; i++ {
			p, ok := pick(minD, camp, r, cond)
			if !ok {
				motivo[fmt.Sprint(k, " ", i)]++
				return i >= n*2/3
			}
			if k == "suceso" {
				m.disco(p, 5.5, Suelo, func(v uint8) bool { return v == Bloque || v == Bajo })
			}
			add(POI{K: k, X: p.X, Y: p.Y, I: i, Lvl: lv(p)})
		}
		return true
	}
	if !put("suceso", 6, 17, 34, 2.4, nil) || !put("cofre", 16, 12, 22, 0.8, junto) || !put("santuario", 5, 16, 26, 1.0, nil) || !put("nodo", 30, 7, 14, 0.7, nil) {
		return nil
	}
	used = nil
	for _, p := range m.POIs {
		if p.K == "npc" || p.K == "hoguera" || p.K == "mazmorra" || p.K == "arena" {
			used = append(used, p.Pos())
		}
	}
	if !put("spawn", 74, 12.5, 24, 1.2, func(v Vec) bool { return v.Dist(altar) > 16 }) {
		return nil
	}
	return m
}

// inunda calcula la distancia en pasos desde p (−1 = inalcanzable).
func (m *Mapa) inunda(p Vec) []int {
	d := make([]int, len(m.C))
	for i := range d {
		d[i] = -1
	}
	s := int(p.Y)*m.W + int(p.X)
	d[s] = 0
	q := []int{s}
	for len(q) > 0 {
		i := q[0]
		q = q[1:]
		x, y := i%m.W, i/m.W
		for _, o := range [4][2]int{{1, 0}, {-1, 0}, {0, 1}, {0, -1}} {
			nx, ny := x+o[0], y+o[1]
			if m.In(nx, ny) && !m.Bloq(nx, ny, false) && d[ny*m.W+nx] < 0 {
				// Exige paso de 2 celdas de ancho para que quepa un personaje.
				if m.Libre(Vec{float64(nx) + 0.5, float64(ny) + 0.5}, 0.48, false) {
					d[ny*m.W+nx] = d[i] + 1
					q = append(q, ny*m.W+nx)
				}
			}
		}
	}
	return d
}

// Mazmorra genera una mazmorra procedural.
func Mazmorra(d *content.Dungeon, seed int64) *Mapa {
	for i := int64(0); ; i++ {
		if m := genMazmorra(d.Theme, d.Rooms, d.Gim, seed+i*104729); m != nil {
			return m
		}
	}
}

const celdaSala = 34

func genMazmorra(theme string, rooms int, gim string, seed int64) *Mapa {
	rng := rand.New(rand.NewSource(seed))
	// Paseo aleatorio sobre una cuadrícula de salas.
	type gp struct{ x, y int }
	path := []gp{{0, 0}}
	occ := map[gp]bool{{0, 0}: true}
	for len(path) < rooms+1 {
		c := path[len(path)-1]
		opts := []gp{{c.x + 1, c.y}, {c.x, c.y + 1}, {c.x, c.y - 1}, {c.x - 1, c.y}}
		rng.Shuffle(len(opts), func(i, j int) { opts[i], opts[j] = opts[j], opts[i] })
		ok := false
		for _, o := range opts {
			if occ[o] || o.x < -2 || o.x > 3 || o.y < -2 || o.y > 2 {
				continue
			}
			path = append(path, o)
			occ[o] = true
			ok = true
			break
		}
		if !ok {
			return nil
		}
	}
	type side struct {
		p    gp
		from int
	}
	var sides []side
	want := 2
	if gim == "explosivos" {
		want = 3
	}
	for t := 0; t < 40 && len(sides) < want; t++ {
		f := 1 + rng.Intn(len(path)-2)
		c := path[f]
		o := []gp{{c.x + 1, c.y}, {c.x, c.y + 1}, {c.x, c.y - 1}, {c.x - 1, c.y}}[rng.Intn(4)]
		if occ[o] || o.x < -2 || o.x > 3 || o.y < -2 || o.y > 2 {
			continue
		}
		occ[o] = true
		sides = append(sides, side{o, f})
	}
	if len(sides) < 1 {
		return nil
	}
	minx, miny, maxx, maxy := 99, 99, -99, -99
	for p := range occ {
		minx, miny, maxx, maxy = min(minx, p.x), min(miny, p.y), max(maxx, p.x), max(maxy, p.y)
	}
	const pad = 4
	m := Nuevo((maxx-minx+1)*celdaSala+pad*2, (maxy-miny+1)*celdaSala+pad*2, Bloque)
	m.Seed, m.Theme, m.Kind = seed, theme, "mazmorra"
	ns := ruido{uint32(seed)}
	mk := func(p gp, kind string, depth int) Sala {
		w, h := 17+rng.Intn(7), 17+rng.Intn(7)
		switch kind {
		case "jefe":
			w, h = 30, 30
		case "inicio":
			w, h = 13, 13
		case "tesoro":
			w, h = 12, 12
		}
		cx, cy := pad+(p.x-minx)*celdaSala+celdaSala/2, pad+(p.y-miny)*celdaSala+celdaSala/2
		s := Sala{X: cx - w/2, Y: cy - h/2, W: w, H: h, Kind: kind, Depth: depth}
		forma := rng.Intn(4)
		if kind == "jefe" {
			forma = 1
		}
		for y := s.Y; y < s.Y+h; y++ {
			for x := s.X; x < s.X+w; x++ {
				u, v := (float64(x)+0.5-float64(cx))/(float64(w)/2), (float64(y)+0.5-float64(cy))/(float64(h)/2)
				in := true
				switch forma {
				case 1:
					in = u*u+v*v <= 1.0
				case 2:
					in = math.Abs(u)+math.Abs(v) < 1.45
				case 3:
					in = math.Pow(math.Abs(u), 4)+math.Pow(math.Abs(v), 4) < 0.95+(ns.v(float64(x)/2.5, float64(y)/2.5)-0.5)*0.5
				}
				if in {
					c := uint8(Suelo)
					if ns.fbm(float64(x)/6, float64(y)/6) > 0.6 {
						c = Suelo2
					}
					m.Set(x, y, c)
				}
			}
		}
		// Pilares y obstáculos.
		if kind == "combate" || kind == "elite" || kind == "mecanica" {
			switch rng.Intn(4) {
			case 0:
				for _, o := range [4][2]int{{-1, -1}, {1, -1}, {-1, 1}, {1, 1}} {
					px, py := cx+o[0]*w/4, cy+o[1]*h/4
					m.rect(px-1, py-1, 2, 2, Bloque)
				}
			case 1:
				for i := 0; i < 5; i++ {
					px, py := cx+rng.Intn(w-8)-(w-8)/2, cy+rng.Intn(h-8)-(h-8)/2
					if abs(px-cx) > 2 || abs(py-cy) > 2 {
						m.rect(px, py, 1+rng.Intn(2), 1+rng.Intn(2), Bajo)
					}
				}
			case 2:
				m.disco(Vec{float64(cx), float64(cy)}, 2.6, Liquido, nil)
			}
		}
		return s
	}
	for i, p := range path {
		k := "combate"
		switch {
		case i == 0:
			k = "inicio"
		case i == len(path)-1:
			k = "jefe"
		case i == (len(path)-1)/2 || i == len(path)-2:
			k = "elite"
		}
		m.Salas = append(m.Salas, mk(p, k, i))
	}
	for _, s := range sides {
		m.Salas = append(m.Salas, mk(s.p, "tesoro", s.from))
	}
	link := func(a, b int, kind string) {
		sa, sb := &m.Salas[a], &m.Salas[b]
		ca, cb := sa.Centro(), sb.Centro()
		const w = 4
		if math.Abs(ca.X-cb.X) > math.Abs(ca.Y-cb.Y) {
			if ca.X > cb.X {
				ca, cb = cb, ca
			}
			y := int(ca.Y) - w/2
			for x := int(ca.X); x <= int(cb.X); x++ {
				for k := 0; k < w; k++ {
					if m.At(x, y+k) == Bloque || m.At(x, y+k) == Bajo {
						m.Set(x, y+k, Suelo)
					}
				}
			}
			mx := (int(ca.X) + int(cb.X)) / 2
			m.Doors = append(m.Doors, &Puerta{X: mx, Y: y - 1, W: 1, H: w + 2, Kind: kind, A: a, B: b})
		} else {
			if ca.Y > cb.Y {
				ca, cb = cb, ca
			}
			x := int(ca.X) - w/2
			for y := int(ca.Y); y <= int(cb.Y); y++ {
				for k := 0; k < w; k++ {
					if m.At(x+k, y) == Bloque || m.At(x+k, y) == Bajo {
						m.Set(x+k, y, Suelo)
					}
				}
			}
			my := (int(ca.Y) + int(cb.Y)) / 2
			m.Doors = append(m.Doors, &Puerta{X: x - 1, Y: my, W: w + 2, H: 1, Kind: kind, A: a, B: b})
		}
		i := len(m.Doors) - 1
		sa.Doors, sb.Doors = append(sa.Doors, i), append(sb.Doors, i)
	}
	for i := 0; i+1 < len(path); i++ {
		k := "reja"
		if i+1 == len(path)-1 {
			k = "sello"
		}
		link(i, i+1, k)
	}
	for i, s := range sides {
		k := "reja"
		if i == 0 || gim == "explosivos" {
			k = "muro"
		}
		link(s.from, len(path)+i, k)
	}
	m.Start = m.Salas[0].Centro()
	// El centro de cada sala debe ser alcanzable con las puertas abiertas.
	d := m.inunda(m.Cercano(m.Start, 0.6, false))
	for _, s := range m.Salas {
		c := m.Cercano(s.Centro(), 0.8, false)
		if c.Dist(s.Centro()) > 6 || d[int(c.Y)*m.W+int(c.X)] < 0 {
			return nil
		}
	}
	for i, v := range m.C {
		if d[i] < 0 && v != Liquido && v != Bajo && v != Vacio {
			m.C[i] = Bloque
		}
	}
	m.POIs = append(m.POIs, POI{K: "inicio", X: m.Start.X, Y: m.Start.Y})
	b := m.Salas[len(path)-1].Centro()
	m.Center, m.Radius = b, 14
	m.POIs = append(m.POIs, POI{K: "jefe", X: b.X, Y: b.Y, R: 14})
	return m
}

func (m *Mapa) rect(x, y, w, h int, v uint8) {
	for j := y; j < y+h; j++ {
		for i := x; i < x+w; i++ {
			m.Set(i, j, v)
		}
	}
}

func abs(a int) int {
	if a < 0 {
		return -a
	}
	return a
}

// Arena genera un recinto circular. pil = número de pilares.
func Arena(theme string, r float64, pil int, seed int64) *Mapa {
	n := int(r*2) + 14
	m := Nuevo(n, n, Bloque)
	m.Theme, m.Seed, m.Kind, m.Radius = theme, seed, "arena", r
	c := Vec{float64(n) / 2, float64(n) / 2}
	m.Center = c
	ns := ruido{uint32(seed)}
	for y := 0; y < n; y++ {
		for x := 0; x < n; x++ {
			if math.Hypot(float64(x)+0.5-c.X, float64(y)+0.5-c.Y) < r {
				v := uint8(Suelo)
				if ns.fbm(float64(x)/7, float64(y)/7) > 0.6 {
					v = Suelo2
				}
				m.Set(x, y, v)
			}
		}
	}
	for i := 0; i < pil; i++ {
		a := float64(i)*2*math.Pi/float64(pil) + 0.4
		p := c.Add(Pol(a, r*0.62))
		m.rect(int(p.X)-1, int(p.Y)-1, 2, 2, Bloque)
	}
	m.Start = c.Add(Vec{0, r * 0.7})
	m.POIs = append(m.POIs, POI{K: "inicio", X: m.Start.X, Y: m.Start.Y}, POI{K: "centro", X: c.X, Y: c.Y, R: r})
	return m
}

// Duelo genera una arena simétrica para combates entre héroes.
func Duelo(theme string, teams int, seed int64) *Mapa {
	r := 15.0
	if teams > 2 {
		r = 18
	}
	m := Arena(theme, r, 0, seed)
	c := m.Center
	rng := rand.New(rand.NewSource(seed))
	k := 2 * max(2, teams)
	for i := 0; i < k; i++ {
		p := c.Add(Pol(float64(i)*2*math.Pi/float64(k)+math.Pi/float64(k), r*0.55))
		if rng.Intn(3) > 0 {
			m.rect(int(math.Round(p.X))-1, int(math.Round(p.Y))-1, 2, 2, Bloque)
		} else {
			m.rect(int(math.Round(p.X))-1, int(math.Round(p.Y))-1, 2, 2, Bajo)
		}
	}
	m.POIs = nil
	for i := 0; i < teams; i++ {
		p := c.Add(Pol(float64(i)*2*math.Pi/float64(teams)+math.Pi/2, r*0.8))
		m.POIs = append(m.POIs, POI{K: "inicio", X: p.X, Y: p.Y, I: i})
	}
	m.Start = m.POIs[0].Pos()
	m.Kind = "duelo"
	return m
}

// Cueva genera un piso pequeño de la Fosa Infinita.
func Cueva(theme string, seed int64) *Mapa {
	for i := int64(0); ; i++ {
		if m := genCueva(theme, seed+i*31337); m != nil {
			return m
		}
	}
}

func genCueva(theme string, seed int64) *Mapa {
	const N = 60
	rng := rand.New(rand.NewSource(seed))
	m := Nuevo(N, N, Bloque)
	m.Theme, m.Seed, m.Kind = theme, seed, "fosa"
	ns := ruido{uint32(seed)}
	var cs []Vec
	k := 3 + rng.Intn(3)
	a0 := rng.Float64() * 6.28
	for i := 0; i < k; i++ {
		cs = append(cs, Vec{N / 2, N / 2}.Add(Pol(a0+float64(i)*2*math.Pi/float64(k), 13+rng.Float64()*5)))
	}
	for i, c := range cs {
		r := 7 + rng.Float64()*3
		for y := 3; y < N-3; y++ {
			for x := 3; x < N-3; x++ {
				if math.Hypot(float64(x)-c.X, float64(y)-c.Y) < r+(ns.v(float64(x)/3, float64(y)/3)-0.5)*4 {
					m.Set(x, y, Suelo)
				}
			}
		}
		d := cs[(i+1)%k].Sub(c)
		for t := 0.0; t < 1; t += 0.02 {
			m.disco(c.Add(d.Mul(t)), 2.6, Suelo, func(v uint8) bool { return v == Bloque })
		}
	}
	for i := 0; i < 14; i++ {
		x, y := 5+rng.Intn(N-10), 5+rng.Intn(N-10)
		if m.At(x, y) == Suelo {
			m.Set(x, y, Bajo)
		}
	}
	m.Start = m.Cercano(cs[0], 1, false)
	d := m.inunda(m.Start)
	n := 0
	for i, v := range m.C {
		if v == Suelo && d[i] < 0 {
			m.C[i] = Bloque
		} else if v == Suelo {
			n++
		}
	}
	if n < 500 {
		return nil
	}
	m.POIs = append(m.POIs, POI{K: "inicio", X: m.Start.X, Y: m.Start.Y})
	for i := 1; i < k; i++ {
		p := m.Cercano(cs[i], 1, false)
		m.POIs = append(m.POIs, POI{K: "foco", X: p.X, Y: p.Y, I: i})
	}
	m.Center = m.POIs[len(m.POIs)-1].Pos()
	return m
}
