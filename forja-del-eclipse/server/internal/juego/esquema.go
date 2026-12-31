package juego

import (
	"context"
	"database/sql"
	"fmt"
)

// migraciones son los cambios de esquema en orden. Nunca se edita una ya publicada: se añade otra.
var migraciones = []string{
	`CREATE TABLE fe_account (
		uid UUID PRIMARY KEY,
		nick TEXT NOT NULL,
		creada TIMESTAMPTZ NOT NULL DEFAULT now(),
		vista TIMESTAMPTZ NOT NULL DEFAULT now(),
		doc JSONB NOT NULL,
		ver BIGINT NOT NULL DEFAULT 1,
		baneada TIMESTAMPTZ,
		motivo TEXT NOT NULL DEFAULT '',
		muda TIMESTAMPTZ
	);
	CREATE UNIQUE INDEX fe_account_nick ON fe_account (lower(nick));
	CREATE TABLE fe_currency (
		uid UUID NOT NULL REFERENCES fe_account(uid) ON DELETE CASCADE,
		cur TEXT NOT NULL,
		n BIGINT NOT NULL CHECK (n >= 0),
		PRIMARY KEY (uid, cur)
	);
	CREATE TABLE fe_material (
		uid UUID NOT NULL REFERENCES fe_account(uid) ON DELETE CASCADE,
		mat TEXT NOT NULL,
		n BIGINT NOT NULL CHECK (n >= 0),
		PRIMARY KEY (uid, mat)
	);
	CREATE TABLE fe_char (
		id BIGSERIAL PRIMARY KEY,
		uid UUID NOT NULL REFERENCES fe_account(uid) ON DELETE CASCADE,
		nombre TEXT NOT NULL,
		clase TEXT NOT NULL,
		lvl INT NOT NULL DEFAULT 1 CHECK (lvl BETWEEN 1 AND 100),
		xp BIGINT NOT NULL DEFAULT 0 CHECK (xp >= 0),
		prest INT NOT NULL DEFAULT 0 CHECK (prest >= 0),
		doc JSONB NOT NULL,
		creado TIMESTAMPTZ NOT NULL DEFAULT now(),
		jugado BIGINT NOT NULL DEFAULT 0,
		borrado TIMESTAMPTZ
	);
	CREATE INDEX fe_char_uid ON fe_char (uid) WHERE borrado IS NULL;
	CREATE TABLE fe_item (
		id BIGSERIAL PRIMARY KEY,
		uid UUID NOT NULL REFERENCES fe_account(uid) ON DELETE CASCADE,
		char_id BIGINT REFERENCES fe_char(id) ON DELETE SET NULL,
		eq TEXT,
		alijo BOOLEAN NOT NULL DEFAULT false,
		bloq BOOLEAN NOT NULL DEFAULT false,
		nuevo BOOLEAN NOT NULL DEFAULT true,
		def TEXT NOT NULL,
		rar INT NOT NULL,
		data JSONB NOT NULL,
		creado TIMESTAMPTZ NOT NULL DEFAULT now(),
		CHECK ((eq IS NULL) = (char_id IS NULL))
	);
	CREATE INDEX fe_item_uid ON fe_item (uid);
	CREATE UNIQUE INDEX fe_item_eq ON fe_item (char_id, eq) WHERE eq IS NOT NULL;
	CREATE TABLE fe_item_log (
		id BIGSERIAL PRIMARY KEY,
		at TIMESTAMPTZ NOT NULL DEFAULT now(),
		uid UUID NOT NULL,
		item BIGINT NOT NULL,
		que TEXT NOT NULL,
		data JSONB
	);
	CREATE INDEX fe_item_log_uid ON fe_item_log (uid, at);
	CREATE TABLE fe_ledger (
		id BIGSERIAL PRIMARY KEY,
		at TIMESTAMPTZ NOT NULL DEFAULT now(),
		uid UUID NOT NULL,
		motivo TEXT NOT NULL,
		clave TEXT,
		delta JSONB NOT NULL
	);
	CREATE INDEX fe_ledger_uid ON fe_ledger (uid, at);
	CREATE UNIQUE INDEX fe_ledger_clave ON fe_ledger (uid, clave) WHERE clave IS NOT NULL;
	CREATE FUNCTION fe_suma(a JSONB, b JSONB) RETURNS JSONB LANGUAGE sql IMMUTABLE AS $f$
		SELECT coalesce(jsonb_object_agg(k, v), '{}'::jsonb) FROM (
			SELECT k, sum(v::numeric) AS v FROM (
				SELECT key AS k, value AS v FROM jsonb_each_text(a) UNION ALL SELECT key, value FROM jsonb_each_text(b)
			) x GROUP BY k
		) y
	$f$;
	CREATE TABLE fe_idem (
		uid UUID NOT NULL,
		clave TEXT NOT NULL,
		at TIMESTAMPTZ NOT NULL DEFAULT now(),
		res JSONB,
		PRIMARY KEY (uid, clave)
	);
	CREATE INDEX fe_idem_at ON fe_idem (at);
	CREATE TABLE fe_mail (
		id BIGSERIAL PRIMARY KEY,
		uid UUID NOT NULL REFERENCES fe_account(uid) ON DELETE CASCADE,
		at TIMESTAMPTZ NOT NULL DEFAULT now(),
		caduca TIMESTAMPTZ NOT NULL,
		de TEXT NOT NULL,
		asunto TEXT NOT NULL,
		texto TEXT NOT NULL,
		rec JSONB,
		leido BOOLEAN NOT NULL DEFAULT false,
		cobrado BOOLEAN NOT NULL DEFAULT false
	);
	CREATE INDEX fe_mail_uid ON fe_mail (uid, at DESC);
	CREATE TABLE fe_serial (k TEXT PRIMARY KEY, n BIGINT NOT NULL);
	CREATE TABLE fe_run (
		id BIGSERIAL PRIMARY KEY,
		at TIMESTAMPTZ NOT NULL DEFAULT now(),
		partida TEXT NOT NULL,
		uid UUID NOT NULL,
		char_id BIGINT NOT NULL,
		modo TEXT NOT NULL,
		ref TEXT NOT NULL,
		dif INT NOT NULL,
		ok BOOLEAN NOT NULL,
		fin TEXT NOT NULL,
		dur REAL NOT NULL,
		puntos BIGINT NOT NULL,
		grupo INT NOT NULL,
		data JSONB
	);
	CREATE INDEX fe_run_uid ON fe_run (uid, at DESC);
	CREATE TABLE fe_active (
		uid UUID PRIMARY KEY,
		partida TEXT NOT NULL,
		modo TEXT NOT NULL,
		ref TEXT NOT NULL,
		dif INT NOT NULL,
		char_id BIGINT NOT NULL,
		at TIMESTAMPTZ NOT NULL DEFAULT now()
	);
	CREATE TABLE fe_vuelco (
		uid UUID NOT NULL,
		partida TEXT NOT NULL,
		seq INT NOT NULL,
		at TIMESTAMPTZ NOT NULL DEFAULT now(),
		PRIMARY KEY (uid, partida)
	);
	CREATE INDEX fe_vuelco_at ON fe_vuelco (at);
	CREATE TABLE fe_recovery (
		uid UUID NOT NULL REFERENCES fe_account(uid) ON DELETE CASCADE,
		tipo TEXT NOT NULL,
		sal BYTEA NOT NULL,
		hash BYTEA NOT NULL,
		at TIMESTAMPTZ NOT NULL DEFAULT now(),
		caduca TIMESTAMPTZ,
		PRIMARY KEY (uid, tipo)
	);
	CREATE TABLE fe_intento (k TEXT NOT NULL, at TIMESTAMPTZ NOT NULL DEFAULT now());
	CREATE INDEX fe_intento_k ON fe_intento (k, at);
	CREATE TABLE fe_guild (
		id UUID PRIMARY KEY,
		nombre TEXT NOT NULL,
		sigla TEXT NOT NULL,
		escudo INT NOT NULL DEFAULT 0,
		color INT NOT NULL DEFAULT 0,
		lema TEXT NOT NULL DEFAULT '',
		abierto BOOLEAN NOT NULL DEFAULT true,
		minlvl INT NOT NULL DEFAULT 1,
		lvl INT NOT NULL DEFAULT 1,
		xp BIGINT NOT NULL DEFAULT 0,
		miembros INT NOT NULL DEFAULT 0,
		victorias INT NOT NULL DEFAULT 0,
		creado TIMESTAMPTZ NOT NULL DEFAULT now(),
		tareas JSONB NOT NULL DEFAULT '{}'
	);
	CREATE UNIQUE INDEX fe_guild_nombre ON fe_guild (lower(nombre));
	CREATE UNIQUE INDEX fe_guild_sigla ON fe_guild (upper(sigla));
	CREATE TABLE fe_guild_member (
		uid UUID PRIMARY KEY REFERENCES fe_account(uid) ON DELETE CASCADE,
		guild UUID NOT NULL REFERENCES fe_guild(id) ON DELETE CASCADE,
		rango INT NOT NULL DEFAULT 3,
		entro TIMESTAMPTZ NOT NULL DEFAULT now(),
		puntos DOUBLE PRECISION NOT NULL DEFAULT 0
	);
	CREATE INDEX fe_guild_member_g ON fe_guild_member (guild);
	CREATE TABLE fe_guild_week (
		guild UUID NOT NULL REFERENCES fe_guild(id) ON DELETE CASCADE,
		semana BIGINT NOT NULL,
		uid UUID NOT NULL,
		pts DOUBLE PRECISION NOT NULL DEFAULT 0,
		PRIMARY KEY (guild, semana, uid)
	);
	CREATE TABLE fe_guild_request (
		guild UUID NOT NULL REFERENCES fe_guild(id) ON DELETE CASCADE,
		uid UUID NOT NULL REFERENCES fe_account(uid) ON DELETE CASCADE,
		tipo TEXT NOT NULL,
		at TIMESTAMPTZ NOT NULL DEFAULT now(),
		PRIMARY KEY (guild, uid)
	);
	CREATE TABLE fe_guild_log (
		id BIGSERIAL PRIMARY KEY,
		guild UUID NOT NULL REFERENCES fe_guild(id) ON DELETE CASCADE,
		at TIMESTAMPTZ NOT NULL DEFAULT now(),
		txt TEXT NOT NULL
	);
	CREATE INDEX fe_guild_log_g ON fe_guild_log (guild, at DESC);
	CREATE TABLE fe_guild_boss (
		guild UUID NOT NULL REFERENCES fe_guild(id) ON DELETE CASCADE,
		semana BIGINT NOT NULL,
		boss TEXT NOT NULL,
		lvl INT NOT NULL,
		vida DOUBLE PRECISION NOT NULL DEFAULT 1,
		factor DOUBLE PRECISION NOT NULL DEFAULT 1,
		hito INT NOT NULL DEFAULT 0,
		at TIMESTAMPTZ NOT NULL DEFAULT now(),
		vencido TIMESTAMPTZ,
		PRIMARY KEY (guild, semana, boss)
	);
	CREATE TABLE fe_guild_hit (
		guild UUID NOT NULL REFERENCES fe_guild(id) ON DELETE CASCADE,
		semana BIGINT NOT NULL,
		uid UUID NOT NULL,
		intentos INT NOT NULL DEFAULT 0,
		dano DOUBLE PRECISION NOT NULL DEFAULT 0,
		PRIMARY KEY (guild, semana, uid)
	);
	CREATE TABLE fe_guild_war (
		id BIGSERIAL PRIMARY KEY,
		semana BIGINT NOT NULL,
		a UUID NOT NULL,
		b UUID,
		pa DOUBLE PRECISION NOT NULL DEFAULT 0,
		pb DOUBLE PRECISION NOT NULL DEFAULT 0,
		cerrada BOOLEAN NOT NULL DEFAULT false
	);
	CREATE UNIQUE INDEX fe_guild_war_a ON fe_guild_war (semana, a);
	CREATE UNIQUE INDEX fe_guild_war_b ON fe_guild_war (semana, b) WHERE b IS NOT NULL;
	CREATE TABLE fe_reporte (
		id BIGSERIAL PRIMARY KEY,
		at TIMESTAMPTZ NOT NULL DEFAULT now(),
		de UUID NOT NULL,
		sobre UUID NOT NULL,
		motivo TEXT NOT NULL,
		texto TEXT NOT NULL,
		visto BOOLEAN NOT NULL DEFAULT false
	);
	CREATE TABLE fe_audit (
		id BIGSERIAL PRIMARY KEY,
		at TIMESTAMPTZ NOT NULL DEFAULT now(),
		quien TEXT NOT NULL,
		que TEXT NOT NULL,
		uid UUID,
		data JSONB
	);
	CREATE TABLE fe_ajuste (k TEXT PRIMARY KEY, v JSONB NOT NULL);
	CREATE SEQUENCE fe_cambio CACHE 1;`,

	// 2 · las sesiones iniciadas antes de «corte» (segundos) ya no valen, aunque el servidor se reinicie
	`ALTER TABLE fe_account ADD COLUMN corte BIGINT NOT NULL DEFAULT 0;`,
}

const candado = 0x46453031 // identifica el bloqueo de migración y de tareas periódicas

// Migra actualiza el esquema. Puede llamarse desde varios servidores a la vez.
func Migra(ctx context.Context, db *sql.DB) (int, error) {
	c, err := db.Conn(ctx)
	if err != nil {
		return 0, err
	}
	defer c.Close()
	if _, err = c.ExecContext(ctx, `SELECT pg_advisory_lock($1)`, candado); err != nil {
		return 0, err
	}
	defer c.ExecContext(context.WithoutCancel(ctx), `SELECT pg_advisory_unlock($1)`, candado)
	if _, err = c.ExecContext(ctx, `CREATE TABLE IF NOT EXISTS fe_meta (k TEXT PRIMARY KEY, v BIGINT NOT NULL)`); err != nil {
		return 0, err
	}
	v := 0
	if err = c.QueryRowContext(ctx, `SELECT v FROM fe_meta WHERE k = 'esquema'`).Scan(&v); err != nil && err != sql.ErrNoRows {
		return 0, err
	}
	if v > len(migraciones) {
		return v, fmt.Errorf("la base de datos es de una versión más nueva (%d) que este servidor (%d)", v, len(migraciones))
	}
	for ; v < len(migraciones); v++ {
		tx, err := c.BeginTx(ctx, nil)
		if err != nil {
			return v, err
		}
		if _, err = tx.ExecContext(ctx, migraciones[v]); err == nil {
			_, err = tx.ExecContext(ctx, `INSERT INTO fe_meta (k, v) VALUES ('esquema', $1) ON CONFLICT (k) DO UPDATE SET v = EXCLUDED.v`, v+1)
		}
		if err != nil {
			_ = tx.Rollback()
			return v, fmt.Errorf("migración %d: %w", v+1, err)
		}
		if err = tx.Commit(); err != nil {
			return v, err
		}
	}
	return v, nil
}
