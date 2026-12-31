package juego

import (
	"context"
	"database/sql"
	"encoding/json"

	"forja/internal/content"
	"forja/internal/rpg"
)

// Envio es el contenido de una carta.
type Envio struct {
	R *content.Reward  `json:"r,omitempty"`
	D *rpg.Drops       `json:"d,omitempty"`
	C []string         `json:"c,omitempty"` // cofres
	S map[string]int64 `json:"s,omitempty"` // contadores que suma al recogerla
}

// Carta es un mensaje del buzón.
type Carta struct {
	ID     int64   `json:"id"`
	At     int64   `json:"at"`
	Caduca int64   `json:"cad"`
	De     string  `json:"de"`
	Asunto string  `json:"as"`
	Texto  string  `json:"tx"`
	Rec    *EnvioV `json:"rec,omitempty"`
	Leido  bool    `json:"l"`
	Cobr   bool    `json:"c"`
}

// EnvioV es la vista de un envío: los objetos llevan sus valores calculados.
type EnvioV struct {
	R   *content.Reward  `json:"r,omitempty"`
	Cur map[string]int64 `json:"cur,omitempty"`
	Mat map[string]int64 `json:"mat,omitempty"`
	It  []*ItemVista     `json:"it,omitempty"`
	C   []string         `json:"c,omitempty"`
}

func (j *Juego) vistaEnvio(e *Envio) *EnvioV {
	v := &EnvioV{R: e.R, C: e.C}
	if e.D != nil {
		v.Mat, v.Cur = e.D.Mats, map[string]int64{}
		for k, n := range e.D.Cur {
			v.Cur[k] = n
		}
		if e.D.Gold > 0 {
			v.Cur["oro"] += e.D.Gold
		}
		for _, it := range e.D.Items {
			v.It = append(v.It, j.Vista(it))
		}
	}
	return v
}

func mete(ctx context.Context, x interface {
	ExecContext(context.Context, string, ...any) (sql.Result, error)
}, uid, de, asunto, texto string, e *Envio, dias int) error {
	var rec any
	if e != nil {
		rec = js(e)
	}
	_, err := x.ExecContext(ctx, `INSERT INTO fe_mail (uid, caduca, de, asunto, texto, rec) VALUES ($1, now() + make_interval(days => $2), $3, $4, $5, $6::jsonb)`, uid, dias, de, asunto, texto, rec)
	return err
}

// correo deja una carta en el buzón propio.
func (t *Tx) correo(de, asunto, texto string, e *Envio, dias int) error {
	if err := mete(t.Ctx, t.tx, t.UID, de, asunto, texto, e, dias); err != nil {
		return err
	}
	t.aviso("correo", "", 1, asunto)
	return nil
}

// Correo deja una carta en el buzón de cualquier cuenta y se lo hace saber.
func (j *Juego) Correo(ctx context.Context, uid, de, asunto, texto string, e *Envio, dias int) error {
	if err := mete(ctx, j.DB, uid, de, asunto, texto, e, dias); err != nil {
		return err
	}
	j.Ext.Avisa(uid, AvCorreo, asunto, map[string]any{"de": de})
	return nil
}

const (
	porCarta  = 40
	maxCartas = 10
)

// correoBotin manda al buzón los objetos que no caben en la bolsa, agrupados en pocas cartas.
func (t *Tx) correoBotin(l []*rpg.Item) error {
	const asunto = "Botín sin sitio en la bolsa"
	for len(l) > 0 {
		var id int64
		var b []byte
		err := t.fila(`SELECT id, rec FROM fe_mail WHERE uid = $1 AND asunto = $2 AND NOT cobrado AND caduca > now() + interval '20 days' AND jsonb_array_length(rec->'d'->'i') < $3 ORDER BY id DESC LIMIT 1 FOR NO KEY UPDATE`, t.UID, asunto, porCarta).Scan(&id, &b)
		if err != nil && err != sql.ErrNoRows {
			return err
		}
		if err == sql.ErrNoRows {
			n := 0
			if err = t.fila(`SELECT count(*) FROM fe_mail WHERE uid = $1 AND asunto = $2 AND NOT cobrado AND caduca > now()`, t.UID, asunto).Scan(&n); err != nil {
				return err
			}
			if n >= maxCartas { // buzón saturado: lo corriente se convierte en materiales
				for _, it := range l {
					if it.Rar >= 4 {
						if err = mete(t.Ctx, t.tx, t.UID, "El Buhonero", asunto, "", &Envio{D: &rpg.Drops{Items: []*rpg.Item{it}}}, 30); err != nil {
							return err
						}
						continue
					}
					if err = t.da(t.J.G.Salvage(t.Rng, it), "desguace"); err != nil {
						return err
					}
				}
				t.aviso("buzon_lleno", "", int64(len(l)), "")
				return nil
			}
			k := min(len(l), porCarta)
			if err = t.correo("El Buhonero", asunto, "No te cabía nada más. Te lo guardo treinta días; luego lo vendo.", &Envio{D: &rpg.Drops{Items: l[:k]}}, 30); err != nil {
				return err
			}
			l = l[k:]
			continue
		}
		e := &Envio{}
		if err = json.Unmarshal(b, e); err != nil {
			return err
		}
		k := min(len(l), porCarta-len(e.D.Items))
		e.D.Items = append(e.D.Items, l[:k]...)
		l = l[k:]
		if _, err = t.exec(`UPDATE fe_mail SET rec = $2::jsonb, leido = false WHERE id = $1`, id, js(e)); err != nil {
			return err
		}
		t.aviso("correo", "", 1, asunto)
	}
	return nil
}

// Buzon devuelve las cartas vigentes.
func (j *Juego) Buzon(ctx context.Context, uid string) ([]*Carta, error) {
	out := []*Carta{}
	err := consulta(ctx, j.DB, `SELECT id, extract(epoch FROM at)::bigint, extract(epoch FROM caduca)::bigint, de, asunto, texto, rec, leido, cobrado FROM fe_mail WHERE uid = $1 AND caduca > now() ORDER BY id DESC LIMIT 100`, func(r *sql.Rows) error {
		c := &Carta{}
		var b []byte
		if err := r.Scan(&c.ID, &c.At, &c.Caduca, &c.De, &c.Asunto, &c.Texto, &b, &c.Leido, &c.Cobr); err != nil {
			return err
		}
		if len(b) > 0 {
			e := &Envio{}
			if err := json.Unmarshal(b, e); err != nil {
				return err
			}
			c.Rec = j.vistaEnvio(e)
		}
		out = append(out, c)
		return nil
	}, uid)
	if err != nil {
		return nil, err
	}
	_, err = j.DB.ExecContext(ctx, `UPDATE fe_mail SET leido = true WHERE uid = $1 AND NOT leido`, uid)
	return out, err
}

func opCorreoCobra(t *Tx, p *struct {
	ID int64 `json:"id"` // 0 = todas
}) error {
	ch, err := t.elegido()
	if err != nil {
		return err
	}
	type carta struct {
		id int64
		e  *Envio
	}
	var l []carta
	err = t.filas(`SELECT id, rec FROM fe_mail WHERE uid = $1 AND ($2::bigint = 0 OR id = $2::bigint) AND NOT cobrado AND rec IS NOT NULL AND caduca > now() ORDER BY id FOR NO KEY UPDATE`, func(r *sql.Rows) error {
		c := carta{e: &Envio{}}
		var b []byte
		if err := r.Scan(&c.id, &b); err != nil {
			return err
		}
		l = append(l, c)
		return json.Unmarshal(b, l[len(l)-1].e)
	}, t.UID, p.ID)
	if err != nil {
		return err
	}
	if len(l) == 0 {
		return no("No hay nada que recoger")
	}
	n := 0
	for _, c := range l {
		b, err := t.enBolsa()
		if err != nil {
			return err
		}
		pide := len(c.e.C) * 3
		if c.e.D != nil {
			pide += len(c.e.D.Items)
		}
		if c.e.R != nil && (c.e.R.Item != nil || c.e.R.Chest != "") {
			pide += 3
		}
		if pide > 0 && b+pide > t.Cabida() {
			// si la carta solo trae objetos se recoge lo que quepa
			if c.e.D == nil || c.e.R != nil || len(c.e.C) > 0 || b >= t.Cabida() {
				if n > 0 {
					break
				}
				return no("Haz sitio en la bolsa: necesitas %d huecos", pide)
			}
			k := t.Cabida() - b
			resto := &Envio{D: &rpg.Drops{Items: c.e.D.Items[k:]}}
			c.e.D.Items = c.e.D.Items[:k]
			if err = t.entrega(ch, c.e); err != nil {
				return err
			}
			if _, err = t.exec(`UPDATE fe_mail SET rec = $2::jsonb WHERE id = $1`, c.id, js(resto)); err != nil {
				return err
			}
			n++
			break
		}
		if _, err = t.exec(`UPDATE fe_mail SET cobrado = true, leido = true WHERE id = $1 AND NOT cobrado`, c.id); err != nil {
			return err
		}
		if err = t.entrega(ch, c.e); err != nil {
			return err
		}
		n++
	}
	t.S.Res = map[string]any{"n": n}
	return nil
}

func (t *Tx) entrega(ch *rpg.Char, e *Envio) error {
	for k, n := range e.S {
		t.suma(k, n)
	}
	if e.R != nil {
		if err := t.Premio(ch, e.R, "correo"); err != nil {
			return err
		}
	}
	for _, c := range e.C {
		if err := t.Premio(ch, &content.Reward{Chest: c}, "correo"); err != nil {
			return err
		}
	}
	if e.D == nil {
		return nil
	}
	its := e.D.Items
	e.D.Items = nil
	if err := t.da(e.D, "correo"); err != nil {
		return err
	}
	for _, it := range its { // el hallazgo ya se anotó cuando apareció
		it.ID, it.Eq, it.Char = 0, "", 0
		if err := t.inserta(it, "correo"); err != nil {
			return err
		}
	}
	return nil
}

func opCorreoBorra(t *Tx, p *struct {
	ID int64 `json:"id"` // 0 = todas las leídas y vacías
}) error {
	n, err := t.exec(`DELETE FROM fe_mail WHERE uid = $1 AND ($2::bigint = 0 OR id = $2::bigint) AND (cobrado OR rec IS NULL)`, t.UID, p.ID)
	if err != nil {
		return err
	}
	if n == 0 {
		return no("Recoge antes su contenido")
	}
	t.S.Res = map[string]any{"n": n}
	return nil
}
