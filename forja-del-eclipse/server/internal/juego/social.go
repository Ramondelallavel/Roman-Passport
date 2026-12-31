package juego

import (
	"context"
	"database/sql"
	"fmt"
	"math"

	"forja/internal/content"
)

// FichaJ es la presentación breve de un jugador en listas de amigos, chats y clasificaciones.
type FichaJ struct {
	UID    string `json:"u"`
	Nick   string `json:"n"`
	Heroe  string `json:"h"`
	Clase  string `json:"c"`
	Lvl    int    `json:"l"`
	Prest  int    `json:"p"`
	Titulo string `json:"t,omitempty"`
	Sigla  string `json:"g,omitempty"`
	Gid    string `json:"-"`
	Vista  int64  `json:"vista"`
	Muda   bool   `json:"-"`
}

// Fichas lee la presentación de varias cuentas a la vez.
func (j *Juego) Fichas(ctx context.Context, uids []string) (map[string]*FichaJ, error) {
	o := map[string]*FichaJ{}
	var l []string
	for _, u := range uids {
		if uuidOK.MatchString(u) {
			l = append(l, u)
		}
	}
	if len(l) == 0 {
		return o, nil
	}
	now := j.Ahora()
	err := consulta(ctx, j.DB, `SELECT a.uid::text, a.nick, extract(epoch FROM a.vista)::bigint, a.muda, coalesce(c.nombre, ''), coalesce(c.clase, ''), coalesce(c.lvl, 0), coalesce(c.prest, 0), coalesce(c.doc->>'title', ''), coalesce(g.sigla, ''), coalesce(g.id::text, '')
		FROM unnest($1::text[]) AS x(u) JOIN fe_account a ON a.uid = x.u::uuid
		LEFT JOIN fe_char c ON c.id = (a.doc->>'sel')::bigint AND c.uid = a.uid AND c.borrado IS NULL
		LEFT JOIN fe_guild_member m ON m.uid = a.uid LEFT JOIN fe_guild g ON g.id = m.guild`, func(r *sql.Rows) error {
		f := &FichaJ{}
		var m sql.NullTime
		err := r.Scan(&f.UID, &f.Nick, &f.Vista, &m, &f.Heroe, &f.Clase, &f.Lvl, &f.Prest, &f.Titulo, &f.Sigla, &f.Gid)
		f.Muda = m.Valid && m.Time.After(now)
		o[f.UID] = f
		return err
	}, l)
	return o, err
}

// FichaDe lee la presentación de una cuenta (nil si no existe).
func (j *Juego) FichaDe(ctx context.Context, uid string) (*FichaJ, error) {
	m, err := j.Fichas(ctx, []string{uid})
	return m[uid], err
}

// PuestoG es la posición de un gremio en la clasificación semanal.
type PuestoG struct {
	ID     string `json:"id"`
	Nombre string `json:"n"`
	Sigla  string `json:"s"`
	Escudo int    `json:"e"`
	Color  int    `json:"c"`
	Lvl    int    `json:"l"`
	N      int    `json:"mi"`
	Vic    int    `json:"v"`
	Pts    int64  `json:"p"`
}

// TablaGremios ordena los gremios por los puntos conseguidos en una semana.
func (j *Juego) TablaGremios(ctx context.Context, sem int64, n int) ([]PuestoG, error) {
	o := []PuestoG{}
	err := consulta(ctx, j.DB, `SELECT g.id::text, g.nombre, g.sigla, g.escudo, g.color, g.lvl, g.miembros, g.victorias, s.p FROM (SELECT guild, sum(pts) AS p FROM fe_guild_week WHERE semana = $1 GROUP BY guild) s
		JOIN fe_guild g ON g.id = s.guild WHERE s.p >= 1 ORDER BY s.p DESC, g.lvl DESC, g.id LIMIT $2`, func(r *sql.Rows) error {
		var g PuestoG
		var p float64
		err := r.Scan(&g.ID, &g.Nombre, &g.Sigla, &g.Escudo, &g.Color, &g.Lvl, &g.N, &g.Vic, &p)
		g.Pts = int64(math.Round(p))
		o = append(o, g)
		return err
	}, sem, n)
	return o, err
}

// premiaGremios recompensa a los diez gremios más activos de la semana que acaba de cerrarse.
func (j *Juego) premiaGremios(ctx context.Context, sem int64) error {
	nuevo, err := j.marca(ctx, "rk:gremios", sem)
	if err != nil || !nuevo {
		return err
	}
	l, err := j.TablaGremios(ctx, sem, 10)
	if err != nil {
		return err
	}
	for i, g := range l {
		if g.Pts < 50 {
			break
		}
		em, ge, co := int64(200), int64(20), []string(nil)
		switch {
		case i == 0:
			em, ge, co = 500, 80, []string{"eclipse", "eclipse"}
		case i < 3:
			em, ge, co = 350, 50, []string{"eclipse"}
		}
		var us []string
		if err = consulta(ctx, j.DB, `SELECT m.uid::text FROM fe_guild_member m JOIN fe_guild_week w ON w.guild = m.guild AND w.uid = m.uid AND w.semana = $2 WHERE m.guild = $1 AND w.pts >= 5`, func(r *sql.Rows) error {
			var u string
			err := r.Scan(&u)
			us = append(us, u)
			return err
		}, g.ID, sem); err != nil {
			return err
		}
		for _, u := range us {
			e := &Envio{R: &content.Reward{Cur: map[string]int64{"emblemas": em, "gemas": ge}}, C: co}
			if err = j.Correo(ctx, u, "El Cronista", fmt.Sprintf("%s, puesto %d entre los gremios", g.Nombre, i+1), "Ardehm recuerda a quienes luchan unidos.", e, 30); err != nil {
				j.Log("premio de gremio a %s: %v", u, err)
			}
		}
		if _, err = j.DB.ExecContext(ctx, `INSERT INTO fe_guild_log (guild, txt) VALUES ($1, $2)`, g.ID, fmt.Sprintf("Puesto %d en la clasificación semanal de gremios", i+1)); err != nil {
			return err
		}
	}
	return nil
}
