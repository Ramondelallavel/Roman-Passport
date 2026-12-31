// Package prueba reúne utilidades comunes a las pruebas que usan la base de datos.
package prueba

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"math/rand"

	"forja/internal/juego"
	"forja/internal/rpg"
)

func js(v any) []byte {
	b, err := json.Marshal(v)
	if err != nil {
		panic(err)
	}
	return b
}

// Sube lleva a un héroe a un nivel con el equipo, los talentos y las regiones abiertas de quien ha llegado jugando.
func Sube(ctx context.Context, j *juego.Juego, uid string, h int64, clase string, lvl int, semilla int64) error {
	k, its := rpg.Kit(j.G, rand.New(rand.NewSource(semilla)), clase, lvl, rpg.KitOpt{})
	var doc, kd map[string]json.RawMessage
	var b []byte
	if err := j.DB.QueryRowContext(ctx, `SELECT doc FROM fe_char WHERE id = $1`, h).Scan(&b); err != nil {
		return err
	}
	if err := json.Unmarshal(b, &doc); err != nil {
		return err
	}
	if err := json.Unmarshal(js(k), &kd); err != nil {
		return err
	}
	for _, c := range []string{"tal", "sk", "load"} {
		if v := kd[c]; v != nil {
			doc[c] = v
		}
	}
	prog := map[string]int{}
	for _, g := range j.C.Regions {
		if g.Lvl[0] < lvl {
			prog["j:"+g.Boss] = 1
		}
	}
	doc["prog"] = js(prog)
	if _, err := j.DB.ExecContext(ctx, `UPDATE fe_char SET lvl = $2, doc = $3 WHERE id = $1`, h, lvl, string(js(doc))); err != nil {
		return err
	}
	if _, err := j.DB.ExecContext(ctx, `DELETE FROM fe_item WHERE uid = $1 AND char_id = $2`, uid, h); err != nil {
		return err
	}
	for _, it := range its {
		if _, err := j.DB.ExecContext(ctx, `INSERT INTO fe_item (uid, char_id, eq, def, rar, data) VALUES ($1, $2, $3, $4, $5, $6)`, uid, h, it.Eq, it.Def, it.Rar, string(js(it))); err != nil {
			return err
		}
	}
	return nil
}

// Cuadra comprueba que los saldos de una cuenta son exactamente la suma de sus movimientos.
func Cuadra(ctx context.Context, db *sql.DB, uid string) error {
	r, err := db.QueryContext(ctx, `SELECT k, sum(v)::bigint FROM (
		SELECT cur AS k, n AS v FROM fe_currency WHERE uid = $1 UNION ALL SELECT mat, n FROM fe_material WHERE uid = $1
		UNION ALL SELECT k, -(v::numeric)::bigint FROM fe_ledger, jsonb_each_text(delta) AS x(k, v) WHERE uid = $1) y GROUP BY k HAVING sum(v) <> 0`, uid)
	if err != nil {
		return err
	}
	defer r.Close()
	mal := ""
	for r.Next() {
		var k string
		var n int64
		if err = r.Scan(&k, &n); err != nil {
			return err
		}
		mal += fmt.Sprintf(" %s:%+d", k, n)
	}
	if mal != "" {
		return fmt.Errorf("saldos que no cuadran con el libro:%s", mal)
	}
	return r.Err()
}
