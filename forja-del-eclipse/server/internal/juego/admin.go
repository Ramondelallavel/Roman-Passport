package juego

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"time"
)

// Audita deja constancia de una acción administrativa.
func (j *Juego) Audita(ctx context.Context, quien, que, uid string, data any) error {
	var u any
	if uid != "" {
		u = uid
	}
	_, err := j.DB.ExecContext(ctx, `INSERT INTO fe_audit (quien, que, uid, data) VALUES ($1, $2, $3, $4::jsonb)`, quien, que, u, js(data))
	return err
}

// Quien resuelve una cuenta por identificador o por nombre.
func (j *Juego) Quien(ctx context.Context, s string) (uid, nick string, err error) {
	err = falta(j.DB.QueryRowContext(ctx, `SELECT uid, nick FROM fe_account WHERE uid::text = $1 OR lower(nick) = lower($1)`, s).Scan(&uid, &nick), "No existe la cuenta %q", s)
	return
}

// AdmDa envía un regalo por correo a una cuenta ("*" = todas).
func (j *Juego) AdmDa(ctx context.Context, quien, a, asunto, texto string, e *Envio) (int64, error) {
	if e != nil && e.R != nil {
		for k, n := range e.R.Cur {
			if j.C.CurBy[k] == nil || n <= 0 {
				return 0, no("Moneda no válida: %s", k)
			}
		}
		t := &Tx{J: j}
		for k, n := range e.R.Mat {
			if !t.matOK(k) || n <= 0 {
				return 0, no("Material no válido: %s", k)
			}
		}
		if e.R.Chest != "" && j.C.Chests[e.R.Chest] == nil {
			return 0, no("Cofre no válido: %s", e.R.Chest)
		}
		if i := e.R.Item; i != nil && i.Def != "" && j.C.Defs[i.Def] == nil {
			return 0, no("Objeto no válido: %s", i.Def)
		}
		if e.R.Cos != "" && j.C.Cosmetics[e.R.Cos] == nil || e.R.Title != "" && j.C.Titles[e.R.Title] == nil {
			return 0, no("Aura o título no válido")
		}
	}
	if a == "*" {
		var rec any
		if e != nil {
			rec = js(e)
		}
		r, err := j.DB.ExecContext(ctx, `INSERT INTO fe_mail (uid, caduca, de, asunto, texto, rec) SELECT uid, now() + interval '30 days', 'Ardehm', $1, $2, $3::jsonb FROM fe_account`, asunto, texto, rec)
		if err != nil {
			return 0, err
		}
		n, _ := r.RowsAffected()
		j.Ext.Anuncia("correo", map[string]any{"k": AvCorreo, "asunto": asunto})
		return n, j.Audita(ctx, quien, "regalo general", "", map[string]any{"asunto": asunto, "rec": e, "n": n})
	}
	uid, _, err := j.Quien(ctx, a)
	if err != nil {
		return 0, err
	}
	if err = j.Correo(ctx, uid, "Ardehm", asunto, texto, e, 30); err != nil {
		return 0, err
	}
	return 1, j.Audita(ctx, quien, "regalo", uid, map[string]any{"asunto": asunto, "rec": e})
}

// AdmSuspende suspende una cuenta durante un tiempo (0 = levanta la suspensión).
func (j *Juego) AdmSuspende(ctx context.Context, quien, a, motivo string, d time.Duration) (string, error) {
	uid, _, err := j.Quien(ctx, a)
	if err != nil {
		return "", err
	}
	var h any
	if d > 0 {
		h = j.Ahora().Add(d)
	}
	if _, err = j.DB.ExecContext(ctx, `UPDATE fe_account SET baneada = $2, motivo = $3 WHERE uid = $1`, uid, h, motivo); err != nil {
		return "", err
	}
	return uid, j.Audita(ctx, quien, "suspensión", uid, map[string]any{"horas": d.Hours(), "motivo": motivo})
}

// AdmCalla impide escribir en los chats durante un tiempo.
func (j *Juego) AdmCalla(ctx context.Context, quien, a string, d time.Duration) (string, error) {
	uid, _, err := j.Quien(ctx, a)
	if err != nil {
		return "", err
	}
	var h any
	if d > 0 {
		h = j.Ahora().Add(d)
	}
	if _, err = j.DB.ExecContext(ctx, `UPDATE fe_account SET muda = $2 WHERE uid = $1`, uid, h); err != nil {
		return "", err
	}
	return uid, j.Audita(ctx, quien, "silencio", uid, map[string]any{"horas": d.Hours()})
}

// filasJSON ejecuta una consulta administrativa y devuelve sus filas.
func (j *Juego) filasJSON(ctx context.Context, q string, a ...any) ([]json.RawMessage, error) {
	out := []json.RawMessage{}
	err := consulta(ctx, j.DB, `SELECT row_to_json(x) FROM (`+q+`) x`, func(r *sql.Rows) error {
		var b []byte
		err := r.Scan(&b)
		out = append(out, b)
		return err
	}, a...)
	return out, err
}

// AdmConsulta reúne las consultas de soporte y vigilancia.
func (j *Juego) AdmConsulta(ctx context.Context, que, a string) (any, error) {
	uid := ""
	switch que {
	case "cuenta", "libro", "objetos", "partidas":
		var err error
		if uid, _, err = j.Quien(ctx, a); err != nil {
			return nil, err
		}
	}
	switch que {
	case "estado":
		return j.filasJSON(ctx, `SELECT (SELECT count(*) FROM fe_account) AS cuentas, (SELECT count(*) FROM fe_account WHERE vista > now() - interval '1 day') AS activas_dia, (SELECT count(*) FROM fe_account WHERE vista > now() - interval '7 days') AS activas_semana,
			(SELECT count(*) FROM fe_active) AS en_partida, (SELECT count(*) FROM fe_char WHERE borrado IS NULL) AS heroes, (SELECT count(*) FROM fe_item) AS objetos, (SELECT count(*) FROM fe_guild) AS gremios,
			(SELECT count(*) FROM fe_reporte WHERE NOT visto) AS denuncias, (SELECT coalesce(sum(n), 0) FROM fe_currency WHERE cur = 'oro') AS oro_total, pg_database_size(current_database()) AS bytes`)
	case "cuenta":
		return j.filasJSON(ctx, `SELECT a.uid, a.nick, a.creada, a.vista, a.baneada, a.motivo, a.muda, (SELECT json_object_agg(cur, n) FROM fe_currency WHERE uid = a.uid) AS saldos,
			(SELECT json_agg(json_build_object('id', id, 'nombre', nombre, 'clase', clase, 'lvl', lvl, 'prest', prest, 'horas', round(jugado / 3600.0, 1), 'borrado', borrado)) FROM fe_char WHERE uid = a.uid) AS heroes,
			(SELECT count(*) FROM fe_item WHERE uid = a.uid) AS objetos FROM fe_account a WHERE a.uid = $1`, uid)
	case "libro":
		return j.filasJSON(ctx, `SELECT at, motivo, delta FROM fe_ledger WHERE uid = $1 ORDER BY id DESC LIMIT 200`, uid)
	case "objetos":
		return j.filasJSON(ctx, `SELECT at, item, que, data FROM fe_item_log WHERE uid = $1 ORDER BY id DESC LIMIT 200`, uid)
	case "partidas":
		return j.filasJSON(ctx, `SELECT at, modo, ref, dif, ok, fin, dur, puntos, grupo, data FROM fe_run WHERE uid = $1 ORDER BY id DESC LIMIT 100`, uid)
	case "denuncias":
		return j.filasJSON(ctx, `SELECT r.id, r.at, d.nick AS de, c.nick AS contra, r.motivo, r.texto FROM fe_reporte r LEFT JOIN fe_account d ON d.uid = r.de LEFT JOIN fe_account c ON c.uid = r.sobre WHERE NOT r.visto ORDER BY r.id LIMIT 100`)
	case "sospechas": // ganancias diarias fuera de lo común
		return j.filasJSON(ctx, `SELECT a.nick, l.uid, sum((l.delta->>'oro')::numeric) AS oro, count(*) AS movimientos FROM fe_ledger l JOIN fe_account a ON a.uid = l.uid WHERE l.at > now() - interval '1 day' AND (l.delta->>'oro')::numeric > 0 GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 30`)
	case "auditoria":
		return j.filasJSON(ctx, `SELECT at, quien, que, uid, data FROM fe_audit ORDER BY id DESC LIMIT 100`)
	}
	return nil, no("Consulta desconocida: %s", que)
}

// AdmAtiende marca una denuncia como revisada.
func (j *Juego) AdmAtiende(ctx context.Context, quien string, id int64) error {
	if _, err := j.DB.ExecContext(ctx, `UPDATE fe_reporte SET visto = true WHERE id = $1`, id); err != nil {
		return err
	}
	return j.Audita(ctx, quien, "denuncia revisada", "", map[string]any{"id": id})
}

// Ajuste lee un ajuste del servidor (mantenimiento, versión mínima…).
func (j *Juego) Ajuste(ctx context.Context, k string, v any) (bool, error) {
	var b []byte
	err := j.DB.QueryRowContext(ctx, `SELECT v FROM fe_ajuste WHERE k = $1`, k).Scan(&b)
	if err == sql.ErrNoRows {
		return false, nil
	}
	if err != nil {
		return false, err
	}
	return true, json.Unmarshal(b, v)
}

// PonAjuste guarda un ajuste del servidor.
func (j *Juego) PonAjuste(ctx context.Context, quien, k string, v any) error {
	return j.ponAjuste(ctx, quien, k, v, v)
}

// PonSecreto guarda un ajuste sin dejar su valor en el registro de administración.
func (j *Juego) PonSecreto(ctx context.Context, quien, k string, v any) error {
	return j.ponAjuste(ctx, quien, k, v, nil)
}

func (j *Juego) ponAjuste(ctx context.Context, quien, k string, v, consta any) error {
	if _, err := j.DB.ExecContext(ctx, `INSERT INTO fe_ajuste (k, v) VALUES ($1, $2::jsonb) ON CONFLICT (k) DO UPDATE SET v = EXCLUDED.v`, k, js(v)); err != nil {
		return err
	}
	return j.Audita(ctx, quien, "ajuste "+k, "", consta)
}

// BorraCuenta elimina todos los datos personales de una cuenta (derecho de supresión).
func (j *Juego) BorraCuenta(ctx context.Context, uid string) error {
	s, err := j.Op(ctx, uid, "baja", "", func(t *Tx) error {
		if err := t.fueraDePartida(); err != nil {
			return err
		}
		g, err := t.miGremio()
		if err != nil || g == nil {
			return err
		}
		if g.Rango == maestro && g.Miembros > 1 { // el mando pasa al miembro de más rango y antigüedad
			var h string
			if err = t.fila(`UPDATE fe_guild_member SET rango = 0 WHERE uid = (SELECT uid FROM fe_guild_member WHERE guild = $1 AND uid <> $2 ORDER BY rango, entro LIMIT 1) RETURNING uid`, g.ID, uid).Scan(&h); err != nil {
				return err
			}
			if _, err = t.exec(`UPDATE fe_guild_member SET rango = 3 WHERE uid = $1`, uid); err != nil {
				return err
			}
			t.gremioOK = false
		}
		return opGremioSale(t, &struct {
			Dis bool `json:"dis"`
		}{})
	})
	_ = s
	if err != nil {
		return err
	}
	tx, err := j.DB.BeginTx(ctx, nil)
	if err != nil {
		return err
	}
	defer tx.Rollback()
	for _, q := range []string{`DELETE FROM fe_ledger WHERE uid = $1`, `DELETE FROM fe_item_log WHERE uid = $1`, `DELETE FROM fe_run WHERE uid = $1`, `DELETE FROM fe_idem WHERE uid = $1`, `DELETE FROM fe_vuelco WHERE uid = $1`,
		`DELETE FROM fe_active WHERE uid = $1`, `DELETE FROM fe_guild_week WHERE uid = $1`, `DELETE FROM fe_guild_hit WHERE uid = $1`, `DELETE FROM fe_reporte WHERE de = $1`, `DELETE FROM fe_account WHERE uid = $1`} {
		if _, err = tx.ExecContext(ctx, q, uid); err != nil {
			return fmt.Errorf("baja: %w", err)
		}
	}
	return tx.Commit()
}
