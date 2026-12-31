package juego

import (
	"context"
	"database/sql"
	"fmt"
	"math"
	"time"

	"forja/internal/content"
)

// Reloj ejecuta las tareas periódicas. Puede llamarse cada minuto desde varios servidores: un bloqueo asegura
// que solo uno trabaje y las marcas impiden repetir nada.
func (j *Juego) Reloj(ctx context.Context) error {
	c, err := j.DB.Conn(ctx)
	if err != nil {
		return err
	}
	defer c.Close()
	ok := false
	if err = c.QueryRowContext(ctx, `SELECT pg_try_advisory_lock($1)`, candado+1).Scan(&ok); err != nil || !ok {
		return err
	}
	defer c.ExecContext(context.WithoutCancel(ctx), `SELECT pg_advisory_unlock($1)`, candado+1)
	now := j.Ahora().UTC()
	// anuncio del jefe mundial
	if m := j.JefeMundial(now); m.Activo {
		if nuevo, err := j.marca(ctx, "mundial", m.Ranura); err != nil {
			return err
		} else if nuevo && now.Unix()-m.Ini < 5*60 {
			b := j.C.Bosses[m.Boss]
			j.Ext.Anuncia("mundial", map[string]any{"k": AvMundial, "boss": b.ID, "nom": b.Name, "reg": m.Reg, "fin": m.Fin})
		}
	}
	if err = j.guerras(ctx, now); err != nil {
		return fmt.Errorf("guerras: %w", err)
	}
	if err = j.premiaGremios(ctx, Semana(now)-1); err != nil {
		return fmt.Errorf("clasificación de gremios: %w", err)
	}
	if nuevo, err := j.marca(ctx, "limpieza", now.Unix()/3600); err != nil || !nuevo {
		return err
	}
	return j.limpia(ctx)
}

// marca avanza un contador y devuelve true si el valor es nuevo.
func (j *Juego) marca(ctx context.Context, k string, v int64) (bool, error) {
	r, err := j.DB.ExecContext(ctx, `INSERT INTO fe_meta (k, v) VALUES ($1, $2) ON CONFLICT (k) DO UPDATE SET v = EXCLUDED.v WHERE fe_meta.v < EXCLUDED.v`, k, v)
	if err != nil {
		return false, err
	}
	n, err := r.RowsAffected()
	return n == 1, err
}

// Marcado indica si un contador ya ha alcanzado un valor.
func (j *Juego) Marcado(ctx context.Context, k string, v int64) (bool, error) {
	n := int64(0)
	err := j.DB.QueryRowContext(ctx, `SELECT v FROM fe_meta WHERE k = $1`, k).Scan(&n)
	if err == sql.ErrNoRows {
		return false, nil
	}
	return n >= v, err
}

func (j *Juego) limpia(ctx context.Context) error {
	for _, q := range []string{
		`DELETE FROM fe_idem WHERE at < now() - interval '2 days'`,
		`DELETE FROM fe_vuelco WHERE at < now() - interval '2 days'`,
		`DELETE FROM fe_intento WHERE at < now() - interval '2 days'`,
		`DELETE FROM fe_mail WHERE caduca < now() - interval '3 days' OR (cobrado AND at < now() - interval '14 days')`,
		`DELETE FROM fe_ledger WHERE at < now() - interval '90 days'`,
		`DELETE FROM fe_item_log WHERE at < now() - interval '180 days'`,
		`DELETE FROM fe_run WHERE at < now() - interval '180 days'`,
		`DELETE FROM fe_guild_log WHERE at < now() - interval '60 days'`,
		`DELETE FROM fe_guild_request WHERE at < now() - interval '14 days'`,
		`DELETE FROM fe_active WHERE at < now() - interval '1 day'`,
		`DELETE FROM fe_recovery WHERE caduca IS NOT NULL AND caduca < now()`,
	} {
		if _, err := j.DB.ExecContext(ctx, q); err != nil {
			return fmt.Errorf("limpieza: %w", err)
		}
	}
	return nil
}

// guerras cierra las guerras de la semana anterior y empareja las nuevas.
func (j *Juego) guerras(ctx context.Context, now time.Time) error {
	sem := Semana(now)
	type guerra struct {
		id   int64
		s    int64
		a, b string
	}
	var l []guerra
	if err := consulta(ctx, j.DB, `SELECT id, semana, a, coalesce(b::text, '') FROM fe_guild_war WHERE NOT cerrada AND semana < $1 ORDER BY id LIMIT 200`, func(r *sql.Rows) error {
		var g guerra
		err := r.Scan(&g.id, &g.s, &g.a, &g.b)
		l = append(l, g)
		return err
	}, sem); err != nil {
		return err
	}
	for _, g := range l {
		if err := j.cierraGuerra(ctx, g.id, g.s, g.a, g.b); err != nil {
			return err
		}
	}
	nuevo, err := j.marca(ctx, "guerras", sem)
	if err != nil || !nuevo {
		return err
	}
	var gs []string // gremios con actividad la semana pasada, del más al menos activo
	if err = consulta(ctx, j.DB, `SELECT g.id FROM fe_guild g JOIN fe_guild_week w ON w.guild = g.id AND w.semana = $1 GROUP BY g.id HAVING sum(w.pts) >= 20 ORDER BY sum(w.pts) DESC, g.id`, func(r *sql.Rows) error {
		var s string
		err := r.Scan(&s)
		gs = append(gs, s)
		return err
	}, sem-1); err != nil {
		return err
	}
	for i := 0; i+1 < len(gs); i += 2 {
		if _, err = j.DB.ExecContext(ctx, `INSERT INTO fe_guild_war (semana, a, b) VALUES ($1, $2, $3) ON CONFLICT DO NOTHING`, sem, gs[i], gs[i+1]); err != nil {
			return err
		}
	}
	return nil
}

func (j *Juego) cierraGuerra(ctx context.Context, id, sem int64, a, b string) error {
	tx, err := j.DB.BeginTx(ctx, nil)
	if err != nil {
		return err
	}
	defer tx.Rollback()
	r, err := tx.ExecContext(ctx, `UPDATE fe_guild_war SET cerrada = true WHERE id = $1 AND NOT cerrada`, id)
	if err != nil {
		return err
	}
	if n, _ := r.RowsAffected(); n == 0 {
		return nil
	}
	pts := func(g string) (p float64, nom string, err error) {
		if g == "" {
			return 0, "", nil
		}
		if err = tx.QueryRowContext(ctx, `SELECT coalesce(sum(pts), 0) FROM fe_guild_week WHERE guild = $1 AND semana = $2`, g, sem).Scan(&p); err != nil {
			return
		}
		if err = tx.QueryRowContext(ctx, `SELECT nombre FROM fe_guild WHERE id = $1`, g).Scan(&nom); err == sql.ErrNoRows {
			err = nil
		}
		return math.Round(p), nom, err
	}
	pa, na, err := pts(a)
	if err != nil {
		return err
	}
	pb, nb, err := pts(b)
	if err != nil {
		return err
	}
	if _, err = tx.ExecContext(ctx, `UPDATE fe_guild_war SET pa = $2, pb = $3 WHERE id = $1`, id, pa, pb); err != nil {
		return err
	}
	var uids []string
	for _, x := range []struct {
		g, nom, riv string
		mio, suyo   float64
	}{{a, na, nb, pa, pb}, {b, nb, na, pb, pa}} {
		if x.nom == "" {
			continue
		}
		e := &Envio{R: &content.Reward{Cur: map[string]int64{"emblemas": 120, "gemas": 10}}}
		as := "Guerra perdida contra " + x.riv
		if x.riv == "" {
			as = "El rival se ha disuelto"
		}
		switch {
		case x.mio > x.suyo:
			as = "¡Victoria sobre " + x.riv + "!"
			if x.riv == "" {
				as = "Victoria por abandono"
			}
			e = &Envio{R: &content.Reward{Cur: map[string]int64{"emblemas": 300, "gemas": 30}}, C: []string{"eclipse"}, S: map[string]int64{"guild_guerras": 1}}
			if _, err = tx.ExecContext(ctx, `UPDATE fe_guild SET victorias = victorias + 1 WHERE id = $1`, x.g); err != nil {
				return err
			}
		case x.mio == x.suyo:
			as = "Empate con " + x.riv
			e.R.Cur["emblemas"] = 200
		}
		txt := fmt.Sprintf("%s %d – %d %s", x.nom, int64(x.mio), int64(x.suyo), x.riv)
		if _, err = tx.ExecContext(ctx, `INSERT INTO fe_guild_log (guild, txt) VALUES ($1, $2)`, x.g, as+" ("+txt+")"); err != nil {
			return err
		}
		var l []string
		if err = consulta(ctx, tx, `SELECT m.uid FROM fe_guild_member m JOIN fe_guild_week w ON w.guild = m.guild AND w.uid = m.uid AND w.semana = $2 WHERE m.guild = $1 AND w.pts >= 5`, func(r *sql.Rows) error {
			var u string
			err := r.Scan(&u)
			l = append(l, u)
			return err
		}, x.g, sem); err != nil {
			return err
		}
		for _, u := range l {
			if err = mete(ctx, tx, u, "Heraldo de Guerra", as, txt, e, 30); err != nil {
				return err
			}
		}
		uids = append(uids, l...)
	}
	if err = tx.Commit(); err != nil {
		return err
	}
	for _, u := range uids {
		j.Ext.Avisa(u, AvCorreo, "Guerra de gremios", map[string]any{"de": "Heraldo de Guerra"})
	}
	return nil
}

// Puesto es la posición final de un jugador en una clasificación.
type Puesto struct {
	UID    string
	Rango  int
	Puntos int64
}

// PremiaTabla reparte los premios de una clasificación al cerrarse un periodo (una sola vez).
func (j *Juego) PremiaTabla(ctx context.Context, tabla, nombre string, periodo int64, k float64, l []Puesto) error {
	nuevo, err := j.marca(ctx, "rk:"+tabla, periodo)
	if err != nil || !nuevo {
		return err
	}
	for _, p := range l {
		g, f, c := int64(0), int64(0), 0
		switch {
		case p.Rango == 1:
			g, f, c = 300, 30, 2
		case p.Rango <= 3:
			g, f, c = 200, 20, 1
		case p.Rango <= 10:
			g, f, c = 120, 10, 1
		case p.Rango <= 50:
			g, f = 60, 4
		case p.Rango <= 100:
			g = 30
		default:
			continue
		}
		e := &Envio{R: &content.Reward{Cur: map[string]int64{"gemas": max(5, int64(float64(g)*k))}}}
		if v := int64(float64(f) * k); v > 0 {
			e.R.Cur["fragmentos"] = v
		}
		for i := 0; i < c && k >= 0.5; i++ {
			e.C = append(e.C, "eclipse")
		}
		if err = j.Correo(ctx, p.UID, "El Cronista", fmt.Sprintf("Puesto %d en %s", p.Rango, nombre), "Ardehm recuerda a quienes destacan.", e, 30); err != nil {
			j.Log("premio de %s a %s: %v", tabla, p.UID, err)
		}
	}
	return nil
}
