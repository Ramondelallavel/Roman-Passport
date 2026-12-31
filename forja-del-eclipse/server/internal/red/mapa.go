package red

import (
	"encoding/base64"
	"encoding/json"
	"errors"

	"forja/internal/mapa"
	"forja/internal/sim"
)

// MsgMapa es la ficha de la partida que recibe un cliente al entrar (o al cambiar de mapa).
type MsgMapa struct {
	Ver    int         `json:"ver"`
	W      int         `json:"w"`
	H      int         `json:"h"`
	C      string      `json:"c"`
	Tema   string      `json:"tema"`
	Sem    int64       `json:"sem"`
	Tipo   string      `json:"tipo"`
	Ini    [2]float64  `json:"ini"`
	Radio  float64     `json:"radio"`
	Cen    [2]float64  `json:"cen"`
	Salas  []MsgSala   `json:"salas,omitempty"`
	Puerta []MsgPuerta `json:"puertas,omitempty"`
	POI    []mapa.POI  `json:"poi,omitempty"`
	Info   []any       `json:"info"`
	Yo     int         `json:"yo"`
	Tick   int         `json:"tick"`
	Ack    uint16      `json:"ack"` // último control procesado: quien se reconecta numera a partir de aquí
	PvP    bool        `json:"pvp"`
	Dif    int         `json:"dif"`
	Afijos []string    `json:"afijos,omitempty"`
}

// MsgSala es una sala de mazmorra.
type MsgSala struct {
	X    int    `json:"x"`
	Y    int    `json:"y"`
	W    int    `json:"w"`
	H    int    `json:"h"`
	Kind string `json:"k"`
}

// MsgPuerta es una puerta.
type MsgPuerta struct {
	X      int    `json:"x"`
	Y      int    `json:"y"`
	W      int    `json:"w"`
	H      int    `json:"h"`
	Kind   string `json:"k"`
	A      int    `json:"a"`
	B      int    `json:"b"`
	Closed bool   `json:"c"`
}

// públicos son los puntos de interés que el mapa muestra desde el principio.
func publico(k string) bool {
	switch k {
	case "lugar", "hoguera", "npc", "mazmorra", "arena", "altar", "mundial":
		return true
	}
	return false
}

// Mapa construye la ficha del mapa para un jugador.
func Mapa(w *sim.World, u *sim.Unit) *MsgMapa {
	m := w.M
	o := &MsgMapa{Ver: w.MapVer, W: m.W, H: m.H, C: m.Codifica(), Tema: m.Theme, Sem: m.Seed, Tipo: m.Kind, Ini: [2]float64{m.Start.X, m.Start.Y}, Radio: m.Radius, Cen: [2]float64{m.Center.X, m.Center.Y}, Tick: w.Tick, PvP: w.PvP, Dif: w.Diff.ID}
	if u != nil {
		o.Yo = int(u.ID)
		if u.P != nil {
			o.Ack = u.P.Ack
		}
	}
	if w.Mode != nil {
		o.Info = w.Mode.Info(w)
	}
	for a := range w.Affix {
		o.Afijos = append(o.Afijos, a)
	}
	for _, s := range m.Salas {
		k := s.Kind
		if k == "tesoro" { // las cámaras ocultas no se anuncian
			k = "oculta"
		}
		o.Salas = append(o.Salas, MsgSala{s.X, s.Y, s.W, s.H, k})
	}
	for _, d := range m.Doors {
		o.Puerta = append(o.Puerta, MsgPuerta{d.X, d.Y, d.W, d.H, d.Kind, d.A, d.B, d.Closed})
	}
	for _, p := range m.POIs {
		if publico(p.K) {
			o.POI = append(o.POI, p)
		}
	}
	return o
}

// Abre reconstruye el mapa en el cliente de pruebas.
func (o *MsgMapa) Abre() (*mapa.Mapa, error) {
	if o.W <= 0 || o.H <= 0 || o.W > 1024 || o.H > 1024 {
		return nil, errors.New("tamaño de mapa no válido")
	}
	raw, err := base64.StdEncoding.DecodeString(o.C)
	if err != nil {
		return nil, err
	}
	m := mapa.Nuevo(o.W, o.H, mapa.Bloque)
	i := 0
	for k := 0; k+1 < len(raw); k += 2 {
		n := (int(raw[k]&15)<<8 | int(raw[k+1])) + 1
		for ; n > 0 && i < len(m.C); n-- {
			m.C[i] = raw[k] >> 4
			i++
		}
	}
	if i != len(m.C) {
		return nil, errors.New("rejilla incompleta")
	}
	m.Theme, m.Seed, m.Kind, m.Radius = o.Tema, o.Sem, o.Tipo, o.Radio
	m.Start, m.Center = mapa.Vec{X: o.Ini[0], Y: o.Ini[1]}, mapa.Vec{X: o.Cen[0], Y: o.Cen[1]}
	m.POIs = o.POI
	for _, s := range o.Salas {
		m.Salas = append(m.Salas, mapa.Sala{X: s.X, Y: s.Y, W: s.W, H: s.H, Kind: s.Kind})
	}
	for i, d := range o.Puerta {
		m.Doors = append(m.Doors, &mapa.Puerta{X: d.X, Y: d.Y, W: d.W, H: d.H, Kind: d.Kind, A: d.A, B: d.B})
		m.PonPuerta(i, d.Closed)
		for _, s := range []int{d.A, d.B} {
			if s >= 0 && s < len(m.Salas) {
				m.Salas[s].Doors = append(m.Salas[s].Doors, i)
			}
		}
	}
	return m, nil
}

// JSON codifica cualquier mensaje.
func JSON(v any) []byte {
	b, err := json.Marshal(v)
	if err != nil {
		return []byte("{}")
	}
	return b
}
