package juego

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"sync"
	"testing"
	"time"

	_ "github.com/jackc/pgx/v5/stdlib"

	"forja/internal/content"
	"forja/internal/rpg"
)

// La base de datos de pruebas se indica con FORJA_DB; cada prueba usa un esquema propio que se borra al acabar.
func dsn() string {
	if s := os.Getenv("FORJA_DB"); s != "" {
		return s
	}
	return "postgres://forja@127.0.0.1:5433/pruebas"
}

type externo struct {
	mu     sync.Mutex
	avisos []string
	anun   []string
	puntos map[string]int64
	linea  string // cuenta que figura como conectada
}

func (e *externo) Avisa(uid string, cod int, asunto string, v any) {
	e.mu.Lock()
	defer e.mu.Unlock()
	e.avisos = append(e.avisos, fmt.Sprintf("%s/%d/%s", uid, cod, asunto))
}

func (e *externo) Anuncia(asunto string, v any) {
	e.mu.Lock()
	defer e.mu.Unlock()
	e.anun = append(e.anun, asunto)
}

func (e *externo) SaleDeGremio(uid, g string) {}
func (e *externo) EnLinea(uid string) bool    { return uid == e.linea }

func (e *externo) Puntua(tabla, uid, nick string, p, s int64, m map[string]any) {
	e.mu.Lock()
	defer e.mu.Unlock()
	if e.puntos == nil {
		e.puntos = map[string]int64{}
	}
	e.puntos[tabla+"/"+uid] = max(e.puntos[tabla+"/"+uid], p)
}

type banco struct {
	*Juego
	t   testing.TB
	ext *externo
	mu  sync.Mutex
	off time.Duration
}

func (b *banco) avanza(d time.Duration) {
	b.mu.Lock()
	b.off += d
	b.mu.Unlock()
}

func abre(t testing.TB) *banco {
	t.Helper()
	ct, err := content.Load()
	if err != nil {
		t.Fatal(err)
	}
	ctx := context.Background()
	raiz, err := sql.Open("pgx", dsn())
	if err != nil {
		t.Fatal(err)
	}
	if err = raiz.PingContext(ctx); err != nil {
		if os.Getenv("FORJA_DB") == "" {
			t.Skipf("sin base de datos de pruebas (FORJA_DB): %v", err)
		}
		t.Fatal(err)
	}
	esq := fmt.Sprintf("t_%d_%d", time.Now().UnixNano(), rand.Intn(1e6))
	if _, err = raiz.Exec(`CREATE SCHEMA ` + esq); err != nil {
		t.Fatal(err)
	}
	sep := "?"
	db, err := sql.Open("pgx", dsn()+sep+"search_path="+esq+"%2Cpublic")
	if err != nil {
		t.Fatal(err)
	}
	db.SetMaxOpenConns(24)
	t.Cleanup(func() {
		db.Close()
		_, _ = raiz.Exec(`DROP SCHEMA ` + esq + ` CASCADE`)
		raiz.Close()
	})
	if _, err = Migra(ctx, db); err != nil {
		t.Fatal(err)
	}
	b := &banco{Juego: Nuevo(ct, db), t: t, ext: &externo{}}
	b.Juego.Ext = b.ext
	b.Juego.Log = func(f string, a ...any) { t.Logf("LOG "+f, a...) }
	b.Juego.Ahora = func() time.Time {
		b.mu.Lock()
		defer b.mu.Unlock()
		return time.Now().Add(b.off)
	}
	return b
}

func uid(n int) string { return fmt.Sprintf("00000000-0000-4000-8000-%012d", n) }

// alta crea una cuenta con un héroe de la clase y el nivel indicados.
func (b *banco) alta(n int, clase string, lvl int) (string, int64) {
	b.t.Helper()
	ctx := context.Background()
	u := uid(n)
	if err := b.Alta(ctx, u, fmt.Sprintf("Probador%d", n)); err != nil {
		b.t.Fatal(err)
	}
	b.op(u, func(t *Tx) error {
		if !tiene(t.D.Des, clase) {
			t.D.Des = append(t.D.Des, clase)
		}
		return nil
	})
	s := b.llama(u, "heroe_crear", map[string]any{"n": "Aldara", "c": clase, "l": rpg.Look{}})
	if len(s.Ch) != 1 {
		b.t.Fatalf("héroe no creado: %+v", s)
	}
	h := s.Ch[0].ID
	if lvl > 1 {
		b.op(u, func(t *Tx) error {
			ch, err := t.heroe(h)
			if err != nil {
				return err
			}
			n := int64(0)
			for l := 1; l < lvl; l++ {
				n += b.C.Prog.XPFor(l)
			}
			return t.ganaXP(ch, n)
		})
	}
	return u, h
}

func (b *banco) op(u string, f func(*Tx) error) *Sinc {
	b.t.Helper()
	s, err := b.Op(context.Background(), u, "prueba", "", f)
	if err != nil {
		b.t.Fatalf("op: %v", err)
	}
	return s
}

func (b *banco) llama(u, op string, p any) *Sinc {
	b.t.Helper()
	s, err := b.prueba(u, op, p)
	if err != nil {
		b.t.Fatalf("%s %s: %v", op, js(p), err)
	}
	return s
}

func (b *banco) prueba(u, op string, p any) (*Sinc, error) {
	return b.Llama(context.Background(), u, op, "", json.RawMessage(js(p)))
}

// falla exige que una operación sea rechazada con un aviso al jugador.
func (b *banco) falla(u, op string, p any) string {
	b.t.Helper()
	_, err := b.prueba(u, op, p)
	if err == nil {
		b.t.Fatalf("%s %s debería haber fallado", op, js(p))
	}
	m, ok := EsDeJuego(err)
	if !ok {
		b.t.Fatalf("%s %s: fallo interno %v", op, js(p), err)
	}
	return m
}

func (b *banco) da(u string, cur, mat map[string]int64) {
	b.t.Helper()
	b.op(u, func(t *Tx) error {
		for k, n := range cur {
			if err := t.Da(k, n); err != nil {
				return err
			}
		}
		for k, n := range mat {
			if err := t.DaMat(k, n); err != nil {
				return err
			}
		}
		return nil
	})
}

func (b *banco) entra(u string) *Estado {
	b.t.Helper()
	e, err := b.Entra(context.Background(), u)
	if err != nil {
		b.t.Fatal(err)
	}
	return e
}

// cuadra comprueba que los saldos coinciden con la suma del libro de movimientos.
func (b *banco) cuadra(u string) {
	b.t.Helper()
	e := b.entra(u)
	sum := map[string]int64{}
	if err := consulta(context.Background(), b.DB, `SELECT k, sum(v::numeric)::bigint FROM fe_ledger, jsonb_each_text(delta) AS x(k, v) WHERE uid = $1 GROUP BY k`, func(r *sql.Rows) error {
		var k string
		var n int64
		err := r.Scan(&k, &n)
		sum[k] = n
		return err
	}, u); err != nil {
		b.t.Fatal(err)
	}
	for _, m := range []map[string]int64{e.Cur, e.Mat} {
		for k, n := range m {
			if n < 0 {
				b.t.Errorf("saldo negativo %s = %d", k, n)
			}
			if sum[k] != n {
				b.t.Errorf("descuadre de %s: saldo %d, libro %d", k, n, sum[k])
			}
			delete(sum, k)
		}
	}
	for k, n := range sum {
		if n != 0 {
			b.t.Errorf("descuadre de %s: saldo 0, libro %d", k, n)
		}
	}
}
