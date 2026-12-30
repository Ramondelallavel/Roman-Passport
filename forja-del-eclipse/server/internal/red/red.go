// Package red define el protocolo de partida: instantáneas binarias y sucesos filtrados por zona de interés.
// Lo usan el servidor, los clientes de prueba y (reescrito en GDScript) el juego.
package red

import (
	"encoding/binary"
	"errors"
	"math"

	"forja/internal/mapa"
	"forja/internal/sim"
)

// Códigos de operación de la partida (cliente → servidor y servidor → cliente).
const (
	OpInput  = 1 // C→S binario: paquetes de control
	OpCmd    = 2 // C→S JSON: órdenes de partida (listo, elegir don, viajar…)
	OpTick   = 3 // S→C binario: instantánea + sucesos
	OpMapa   = 4 // S→C JSON: mapa y ficha de la partida
	OpSala   = 5 // S→C JSON: estado de la sala de espera
	OpDatos  = 6 // S→C JSON: cambios de progresión (botín, misiones, monedas)
	OpFin    = 7 // S→C JSON: resumen final
	OpAviso  = 8 // S→C JSON: errores o avisos sueltos
	OpPing   = 9 // C→S / S→C: medida de latencia (eco)
	Entra    = 44.0
	Sale     = 52.0
	vistaObj = 48.0
)

type vis struct {
	x, y   uint16
	dir    uint8
	hp     uint16
	sh     uint8
	brk    uint8
	fl     uint8
	propia bool
	fin    bool // ya se le ha comunicado su muerte o retirada
}

// Enlace es lo que un cliente concreto conoce de la partida.
type Enlace struct {
	U     *sim.Unit
	vis   map[*sim.Unit]*vis
	obj   map[int]bool
	ev    []byte
	n     int
	Bytes int64
	unid  []byte
	ver   int
}

// Nuevo crea el enlace de un jugador (al entrar o al reconectarse).
func Nuevo(w *sim.World, u *sim.Unit) *Enlace {
	e := &Enlace{U: u, vis: map[*sim.Unit]*vis{}, obj: map[int]bool{}, ver: w.MapVer}
	e.descubre(w)
	for _, x := range w.Sync(u) {
		e.pon(w, &x)
	}
	return e
}

func (e *Enlace) mete(x *sim.Ev) {
	if e.n > 0 {
		e.ev = append(e.ev, ',')
	}
	e.ev = x.Append(e.ev)
	e.n++
}

// objetos que se anuncian solo al acercarse (evita revelar secretos y ahorra datos).
func cercano(k string) bool {
	switch k {
	case "cofre", "secreto", "nodo", "santuario", "oro", "jaula":
		return true
	}
	return false
}

func (e *Enlace) pon(w *sim.World, x *sim.Ev) {
	if x.To != nil && x.To != e.U && x.To2 != e.U {
		return
	}
	if x.Near > 0 && e.U.Pos.Dist(x.At) > x.Near {
		return
	}
	switch x.K {
	case "s": // las apariciones las gobierna la zona de interés
		return
	case "k", "x":
		if v := e.vis[w.ByID[id16(x.A[0])]]; v != nil {
			v.fin = true
		}
	case "o":
		if p := w.Prop(x.A[0].(int)); p != nil && cercano(p.K) && !e.obj[p.ID] {
			return
		}
	}
	e.mete(x)
}

// descubre anuncia unidades y objetos que entran o salen de la zona de interés.
func (e *Enlace) descubre(w *sim.World) {
	for _, u := range w.Units {
		v := e.vis[u]
		if u.Dead && u.Kind != sim.KPlayer {
			if v != nil && w.T-u.DeadAt > sim.DT*1.5 {
				delete(e.vis, u)
				if !v.fin { // murió fuera de su alcance: no debe quedar un fantasma en el cliente
					e.mete(&sim.Ev{K: "x", A: []any{u.ID, "fin"}})
				}
			}
			continue
		}
		d := u.Pos.Dist(e.U.Pos)
		lejos := u.Kind == sim.KMob && !u.IsBoss() || u.Kind == sim.KPet
		if v == nil {
			if lejos && d > Entra || u.Hidden && u.Mob != nil && u.Mob.Model != "mimico" { // los emboscados no se anuncian
				continue
			}
			e.vis[u] = &vis{propia: u == e.U}
			x := w.SpawnEv(u, e.U)
			e.mete(&x)
			for _, f := range u.Effs {
				if f.Hidden || f.Until-w.T <= 0 {
					continue
				}
				src := 0
				if f.Src != nil {
					src = int(f.Src.ID)
				}
				e.mete(&sim.Ev{K: "+", A: []any{u.ID, f.ID, f.N, f.Until - w.T, f.Name, src}})
			}
		} else if lejos && d > Sale {
			delete(e.vis, u)
			e.mete(&sim.Ev{K: "x", A: []any{u.ID, "lejos"}})
		}
	}
	if w.Tick%4 == 0 || len(e.obj) == 0 {
		rev := e.U.P.S.Base[sim.StatReveal] > 0
		for _, p := range w.Props {
			if cercano(p.K) && !e.obj[p.ID] && (p.P.Dist(e.U.Pos) < vistaObj || rev && p.K == "secreto") {
				e.obj[p.ID] = true
				x := w.PropEv(p, e.U)
				e.mete(&x)
			}
		}
	}
}

// Recoge incorpora los sucesos del último paso de simulación.
func (e *Enlace) Recoge(w *sim.World) {
	if e.ver != w.MapVer { // mapa nuevo: todo lo conocido deja de valer
		e.ver = w.MapVer
		e.vis, e.obj = map[*sim.Unit]*vis{}, map[int]bool{}
	}
	e.descubre(w)
	for i := range w.Out {
		e.pon(w, &w.Out[i])
	}
}

func id16(a any) uint16 {
	switch v := a.(type) {
	case uint16:
		return v
	case int:
		return uint16(v)
	}
	return 0
}

func cuant(f float64) uint16 { return uint16(math.Max(0, math.Min(65535, math.Round(f*256)))) }
func ang8(a float64) uint8 {
	return uint8(int(math.Round(a/(2*math.Pi)*256)) & 255)
}
func frac(a, b float64, m float64) float64 {
	if b <= 0 {
		return 0
	}
	return math.Max(0, math.Min(m, math.Ceil(a/b*m)))
}

// Bits de estado propio.
const (
	EMueve   = 1
	EBloq    = 2
	ERaiz    = 4
	EAturd   = 8
	EMiedo   = 16
	EForzado = 32
	EQuieto  = 64
	EFuera   = 128 // caído o muerto
	fMueve   = 1
	fVida    = 2
	fEscudo  = 4
	fQuiebre = 8
	Cabecera = 1 + 4 + 2 + 8 + 1 + 2 + 4 + 4 + 2 + 2 + 2 + 1 + 1 + 2 + 2 + 1
)

// Paquete construye el mensaje OpTick con el estado y los sucesos acumulados, y vacía la cola.
func (e *Enlace) Paquete(w *sim.World) []byte {
	u, p := e.U, e.U.P
	b := make([]byte, 0, Cabecera+len(w.Units)*9+len(e.ev)+2)
	b = append(b, 1)
	b = binary.LittleEndian.AppendUint32(b, uint32(w.Tick))
	b = binary.LittleEndian.AppendUint16(b, p.Ack)
	b = binary.LittleEndian.AppendUint32(b, math.Float32bits(float32(u.Pos.X)))
	b = binary.LittleEndian.AppendUint32(b, math.Float32bits(float32(u.Pos.Y)))
	b = append(b, ang8(u.Dir))
	b = binary.LittleEndian.AppendUint16(b, uint16(math.Min(65535, u.Spd*1000)))
	b = binary.LittleEndian.AppendUint32(b, uint32(math.Ceil(math.Max(0, u.HP))))
	b = binary.LittleEndian.AppendUint32(b, uint32(math.Ceil(u.MaxHP)))
	b = binary.LittleEndian.AppendUint16(b, uint16(math.Min(65535, frac(u.ShieldHP(), u.MaxHP, 1)*1000)))
	b = binary.LittleEndian.AppendUint16(b, uint16(math.Max(0, p.Res)*10))
	b = binary.LittleEndian.AppendUint16(b, uint16(math.Max(0, p.ResMax(u))*10))
	st := uint8(0)
	pon := func(ok bool, k uint8) {
		if ok {
			st |= k
		}
	}
	lock := math.Max(0, p.LockClk-p.Clk)
	pon(u.Moving, EMueve)
	pon(lock > 0, EBloq)
	pon(u.Rooted(), ERaiz)
	pon(u.Stunned(), EAturd)
	pon(u.Feared(), EMiedo)
	pon(u.Forced != nil, EForzado)
	pon(w.Quieto, EQuieto)
	pon(!u.Alive(), EFuera)
	b = append(b, st, uint8(math.Max(0, math.Min(255, u.MvMul*100))))
	b = binary.LittleEndian.AppendUint16(b, uint16(math.Min(65535, lock*1000)))
	ar := w.Arrastre(u)
	b = append(b, uint8(int8(math.Max(-127, math.Min(127, ar.X*16)))), uint8(int8(math.Max(-127, math.Min(127, ar.Y*16)))))
	at := len(b)
	b = append(b, 0)
	n := 0
	for _, x := range w.Units {
		v := e.vis[x]
		if v == nil || x.Dead && x.Kind != sim.KPlayer || n == 255 {
			continue
		}
		nx, ny, nd := cuant(x.Pos.X), cuant(x.Pos.Y), ang8(x.Dir)
		hp := uint16(frac(x.HP, x.MaxHP, 65535))
		sh := uint8(frac(x.ShieldHP(), x.MaxHP, 255))
		bk := uint8(frac(x.Brk, x.BrkMax, 255))
		fl := uint8(0)
		if x.Moving {
			fl |= fMueve
		}
		if hp != v.hp {
			fl |= fVida
		}
		if sh != v.sh {
			fl |= fEscudo
		}
		if bk != v.brk {
			fl |= fQuiebre
		}
		if nx == v.x && ny == v.y && nd == v.dir && fl == v.fl&fMueve && w.Tick%40 != 0 {
			continue
		}
		b = binary.LittleEndian.AppendUint16(b, x.ID)
		b = binary.LittleEndian.AppendUint16(b, nx)
		b = binary.LittleEndian.AppendUint16(b, ny)
		b = append(b, nd, fl)
		if fl&fVida != 0 {
			b = binary.LittleEndian.AppendUint16(b, hp)
		}
		if fl&fEscudo != 0 {
			b = append(b, sh)
		}
		if fl&fQuiebre != 0 {
			b = append(b, bk)
		}
		v.x, v.y, v.dir, v.hp, v.sh, v.brk, v.fl = nx, ny, nd, hp, sh, bk, fl
		n++
	}
	b[at] = uint8(n)
	if e.n > 0 {
		b = append(b, '[')
		b = append(b, e.ev...)
		b = append(b, ']')
	}
	e.ev, e.n = e.ev[:0], 0
	e.Bytes += int64(len(b))
	return b
}

// ---- Lectura (clientes de prueba) ----

// Propio es el estado autoritativo del héroe del cliente.
type Propio struct {
	Tick         uint32
	Ack          uint16
	P            mapa.Vec
	Dir, Spd     float64
	HP, Max, Esc float64
	Res, ResMax  float64
	St           uint8
	MvMul, Lock  float64
	Arr          mapa.Vec
	GCD          float64
	Unidades     []Vista
	Sucesos      []byte
}

// Vista es una unidad en una instantánea.
type Vista struct {
	ID          uint16
	P           mapa.Vec
	Dir         float64
	Mueve       bool
	HP, Sh, Brk float64 // −1 si no ha cambiado
}

var errCorto = errors.New("paquete incompleto")

// Lee interpreta un mensaje OpTick.
func Lee(b []byte) (*Propio, error) {
	if len(b) < Cabecera || b[0] != 1 {
		return nil, errCorto
	}
	le := binary.LittleEndian
	p := &Propio{Tick: le.Uint32(b[1:]), Ack: le.Uint16(b[5:])}
	p.P = mapa.Vec{X: float64(math.Float32frombits(le.Uint32(b[7:]))), Y: float64(math.Float32frombits(le.Uint32(b[11:])))}
	p.Dir = float64(b[15]) / 256 * 2 * math.Pi
	p.Spd = float64(le.Uint16(b[16:])) / 1000
	p.HP, p.Max = float64(le.Uint32(b[18:])), float64(le.Uint32(b[22:]))
	p.Esc = float64(le.Uint16(b[26:])) / 1000
	p.Res, p.ResMax = float64(le.Uint16(b[28:]))/10, float64(le.Uint16(b[30:]))/10
	p.St, p.MvMul = b[32], float64(b[33])/100
	p.Lock = float64(le.Uint16(b[34:])) / 1000
	p.Arr = mapa.Vec{X: float64(int8(b[36])) / 16, Y: float64(int8(b[37])) / 16}
	n := int(b[38])
	i := Cabecera
	for k := 0; k < n; k++ {
		if i+8 > len(b) {
			return nil, errCorto
		}
		v := Vista{ID: le.Uint16(b[i:]), P: mapa.Vec{X: float64(le.Uint16(b[i+2:])) / 256, Y: float64(le.Uint16(b[i+4:])) / 256}, Dir: float64(b[i+6]) / 256 * 2 * math.Pi, HP: -1, Sh: -1, Brk: -1}
		fl := b[i+7]
		i += 8
		v.Mueve = fl&fMueve != 0
		if fl&fVida != 0 {
			if i+2 > len(b) {
				return nil, errCorto
			}
			v.HP = float64(le.Uint16(b[i:])) / 65535
			i += 2
		}
		if fl&fEscudo != 0 {
			if i >= len(b) {
				return nil, errCorto
			}
			v.Sh = float64(b[i]) / 255
			i++
		}
		if fl&fQuiebre != 0 {
			if i >= len(b) {
				return nil, errCorto
			}
			v.Brk = float64(b[i]) / 255
			i++
		}
		p.Unidades = append(p.Unidades, v)
	}
	p.Sucesos = b[i:]
	return p, nil
}

// PonInputs codifica paquetes de control (cliente → servidor).
func PonInputs(in []sim.Input) []byte {
	b := []byte{uint8(len(in))}
	for _, x := range in {
		b = binary.LittleEndian.AppendUint16(b, x.Seq)
		b = append(b, uint8(int8(math.Round(x.MX*127))), uint8(int8(math.Round(x.MY*127))))
		s := uint8(255)
		if x.Slot >= 0 {
			s = uint8(x.Slot)
		}
		b = append(b, s)
		b = binary.LittleEndian.AppendUint16(b, uint16(int(math.Round(x.Dir/(2*math.Pi)*65536))&65535))
		b = append(b, uint8(math.Max(0, math.Min(255, math.Round(x.Dist*8)))))
	}
	return b
}

// LeeInputs interpreta paquetes de control; descarta cualquier dato fuera de rango.
func LeeInputs(b []byte) []sim.Input {
	if len(b) < 1 {
		return nil
	}
	n := int(b[0])
	if n > 12 || len(b) != 1+n*8 {
		return nil
	}
	out := make([]sim.Input, 0, n)
	for i := 0; i < n; i++ {
		c := b[1+i*8:]
		x := sim.Input{Seq: binary.LittleEndian.Uint16(c), MX: float64(int8(c[2])) / 127, MY: float64(int8(c[3])) / 127, Slot: int(c[4]), Dir: float64(binary.LittleEndian.Uint16(c[5:])) / 65536 * 2 * math.Pi, Dist: float64(c[7]) / 8}
		if x.Slot >= sim.NSlots {
			x.Slot = -1
		}
		out = append(out, x)
	}
	return out
}
