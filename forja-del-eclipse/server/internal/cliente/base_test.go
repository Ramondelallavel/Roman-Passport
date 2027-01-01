package cliente

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"math/rand"
	"net/http"
	"os"
	"strconv"
	"strings"
	"sync"
	"testing"
	"time"

	_ "github.com/jackc/pgx/v5/stdlib"

	"forja/internal/content"
	"forja/internal/juego"
	"forja/internal/prueba"
	"forja/internal/rpg"
)

// Estas pruebas hablan con un servidor Nakama de verdad, por la red y con el módulo cargado. FORJA_SRV indica su
// dirección y FORJA_SRV_DB su base de datos (solo se usa para preparar héroes de nivel alto).

func env(k, d string) string {
	if s := os.Getenv(k); s != "" {
		return s
	}
	return d
}

type banco struct {
	*testing.T
	dir string
	ct  *content.Content
	j   *juego.Juego
	ctx context.Context
	cl  []*Cliente
}

func abre(t *testing.T) *banco {
	b := &banco{T: t, dir: env("FORJA_SRV", "http://127.0.0.1:7350"), ct: content.MustLoad()}
	h := &http.Client{Timeout: 3 * time.Second}
	r, err := h.Get(b.dir + "/forja/estado")
	if err != nil {
		if os.Getenv("FORJA_SRV") == "" {
			t.Skipf("sin servidor de pruebas (FORJA_SRV): %v", err)
		}
		t.Fatal(err)
	}
	r.Body.Close()
	db, err := sql.Open("pgx", env("FORJA_SRV_DB", "postgres://forja@127.0.0.1:5433/nakama"))
	if err != nil {
		t.Fatal(err)
	}
	b.j = juego.Nuevo(b.ct, db)
	plazo, _ := strconv.Atoi(env("FORJA_PLAZO", "600"))
	ctx, c := context.WithTimeout(context.Background(), time.Duration(plazo)*time.Second)
	b.ctx = ctx
	t.Cleanup(func() {
		for _, x := range b.cl {
			x.Corta()
		}
		c()
		db.Close()
	})
	return b
}

func (b *banco) ok(err error) {
	b.Helper()
	if err != nil {
		b.Fatal(err)
	}
}

func (b *banco) falla(err error, trozo string) {
	b.Helper()
	if err == nil {
		b.Fatalf("debería haber fallado con %q", trozo)
	}
	if !strings.Contains(err.Error(), trozo) {
		b.Fatalf("fallo inesperado: %v (se esperaba %q)", err, trozo)
	}
}

func (b *banco) cliente() *Cliente {
	c := Nuevo(b.ct, b.dir, env("FORJA_SRV_CLAVE", "clave_juego"))
	b.cl = append(b.cl, c)
	return c
}

var consonantes, vocales = "bcdfglmnprstvz", "aeiou"

func nombre() string {
	s := ""
	for i := 0; i < 4; i++ {
		s += string(consonantes[rand.Intn(len(consonantes))]) + string(vocales[rand.Intn(5)])
	}
	return strings.ToUpper(s[:1]) + s[1:] + fmt.Sprint(rand.Intn(1000))
}

// jugador crea una cuenta con un héroe del nivel indicado y lo deja conectado.
func (b *banco) jugador(clase string, lvl int) *Cliente {
	b.Helper()
	c := b.cliente()
	b.ok(c.Identifica(b.ctx))
	_, err := c.LlamaHTTP(b.ctx, "alta", map[string]string{"nick": nombre()})
	for i := 0; i < 5 && err != nil && strings.Contains(err.Error(), "no está permitido"); i++ { // al azar salen palabras malsonantes
		_, err = c.LlamaHTTP(b.ctx, "alta", map[string]string{"nick": nombre()})
	}
	b.ok(err)
	b.ok(c.Renueva(b.ctx))
	b.ok(c.Conecta(b.ctx))
	_, err = c.Entra(b.ctx)
	b.ok(err)
	if clase != "barbaro" && clase != "caballero" && clase != "asesino" && clase != "mago" && clase != "cazador" && clase != "paladin" {
		b.Fatalf("clase %s no inicial", clase)
	}
	s, err := c.Opera(b.ctx, "heroe_crear", map[string]any{"n": "Aldara", "c": clase, "l": rpg.Look{}})
	b.ok(err)
	c.H = s.Ch[0].ID
	if lvl > 1 {
		b.ok(prueba.Sube(b.ctx, b.j, c.UID, c.H, clase, lvl, rand.Int63()))
	}
	_, err = c.Entra(b.ctx)
	b.ok(err)
	return c
}

// iguala comprueba que la copia del cliente es idéntica a la del servidor y que los saldos cuadran con el libro.
func (b *banco) iguala(c *Cliente) {
	b.Helper()
	time.Sleep(300 * time.Millisecond)
	c.Procesa()
	c.Recoge()
	r, err := c.Llama(b.ctx, "entrar", nil)
	b.ok(err)
	e := &Entrada{}
	b.ok(json.Unmarshal(r, e))
	for _, d := range c.Diferencias(&e.Estado) {
		b.Errorf("%s: %s", c.Nick, d)
	}
	c.Pon(&e.Estado)
	b.cuadra(c)
}

func (b *banco) cuadra(c *Cliente) {
	b.Helper()
	if err := prueba.Cuadra(b.ctx, b.j.DB, c.UID); err != nil {
		b.Errorf("%s: %v", c.Nick, err)
	}
}

// todos ejecuta f a la vez para cada cliente.
func (b *banco) todos(l []*Cliente, f func(*Cliente) error) {
	b.Helper()
	var wg sync.WaitGroup
	es := make([]error, len(l))
	for i, c := range l {
		wg.Add(1)
		go func() { defer wg.Done(); es[i] = f(c) }()
	}
	wg.Wait()
	for i, e := range es {
		if e != nil {
			b.Fatalf("%s: %v", l[i].Nick, e)
		}
	}
}

// amigan hace amigos a dos jugadores.
func (b *banco) amigan(x, y *Cliente) {
	b.Helper()
	_, err := x.Llama(b.ctx, "amigo_pide", map[string]string{"n": strings.ToUpper(y.Nick)})
	b.ok(err)
	_, err = y.Llama(b.ctx, "amigo_pide", map[string]string{"n": x.Nick})
	b.ok(err)
}

// espera repite una comprobación hasta que se cumple.
func (b *banco) espera(que string, tope time.Duration, f func() bool) {
	b.Helper()
	t0 := time.Now()
	for !f() {
		if time.Since(t0) > tope {
			b.Fatalf("no ha ocurrido a tiempo: %s", que)
		}
		time.Sleep(25 * time.Millisecond)
	}
}

// lee interpreta la respuesta de una petición que debe salir bien: lee[T](b)(c.Llama(…)).
func lee[T any](b *banco) func(json.RawMessage, error) T {
	return func(r json.RawMessage, err error) T {
		b.Helper()
		b.ok(err)
		var v T
		b.ok(json.Unmarshal(r, &v))
		return v
	}
}
