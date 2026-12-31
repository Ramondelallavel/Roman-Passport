package juego

import (
	"context"
	"encoding/json"
)

// Tarjeta es la presentación de un jugador en salas y colas.
type Tarjeta struct {
	UID   string          `json:"u"`
	Nick  string          `json:"n"`
	H     int64           `json:"h"`
	Heroe string          `json:"hn"`
	Clase string          `json:"c"`
	Lvl   int             `json:"l"`
	Prest int             `json:"p"`
	Pod   int             `json:"pw"`
	Tit   string          `json:"t,omitempty"`
	Gre   string          `json:"g,omitempty"`
	Look  json.RawMessage `json:"look"`
	Muda  bool            `json:"-"`
}

// Tarjeta lee la presentación del héroe elegido por una cuenta.
func (j *Juego) Tarjeta(ctx context.Context, uid string) (*Tarjeta, error) {
	var o *Tarjeta
	_, err := j.Op(ctx, uid, "tarjeta", "", func(t *Tx) error {
		_, ch, err := t.clase()
		if err != nil {
			return err
		}
		f, err := t.ficha(ch)
		if err != nil {
			return err
		}
		o = &Tarjeta{UID: uid, Nick: t.Nick, H: ch.ID, Heroe: ch.Name, Clase: ch.Class, Lvl: ch.Lvl, Prest: ch.Prest, Pod: f.S.Power, Tit: f.S.Title, Gre: f.S.Guild, Look: f.S.Look, Muda: t.muda}
		return nil
	})
	return o, err
}
