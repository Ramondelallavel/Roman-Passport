package cliente

import (
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"testing"
	"time"

	"forja/internal/partida"
)

// TestReinicio para y mata el servidor con gente jugando y comprueba qué se conserva. Necesita permiso para
// manejarlo: FORJA_SRV_PARA y FORJA_SRV_ARRANCA son las órdenes que lo detienen y lo vuelven a encender.
func TestReinicio(t *testing.T) {
	para, arranca := os.Getenv("FORJA_SRV_PARA"), os.Getenv("FORJA_SRV_ARRANCA")
	if para == "" || arranca == "" {
		t.Skip("sin órdenes para reiniciar el servidor")
	}
	b := abre(t)
	brusco := strings.Contains(para, "kill")
	l := []*Cliente{b.jugador("barbaro", 20), b.jugador("cazador", 30)}
	juega := func(c *Cliente, seg float64) error {
		r, err := c.Llama(b.ctx, "jugar", map[string]any{"modo": "region", "ref": "bosque", "priv": true})
		if err != nil {
			return err
		}
		var e partida.Entrada
		if err = json.Unmarshal(r, &e); err != nil {
			return err
		}
		if err = c.Empieza(b.ctx, e.Run, 5); err != nil {
			return err
		}
		fin := time.Now().Add(time.Duration(seg * float64(time.Second)))
		return c.Juega(b.ctx, func() bool { return time.Now().After(fin) })
	}
	b.todos(l, func(c *Cliente) error { return juega(c, 22) })
	oro := []int64{l[0].E.Cur["oro"], l[1].E.Cur["oro"]}
	xp := []int64{l[0].E.Ch[0].XP, l[1].E.Ch[0].XP}
	viejo := l[0].Refresco
	t0 := time.Now()
	go func() { _ = exec.Command("sh", "-c", para).Run() }()
	for _, c := range l { // siguen jugando hasta que se corta
		go func() { _ = c.Juega(b.ctx, func() bool { return !c.Vivo() }) }()
	}
	b.espera("corte", 60*time.Second, func() bool { return !l[0].Vivo() && !l[1].Vivo() })
	t.Logf("corte a los %.1f s", time.Since(t0).Seconds())
	time.Sleep(2 * time.Second)
	if o, err := exec.Command("sh", "-c", arranca).CombinedOutput(); err != nil {
		t.Fatalf("%v: %s", err, o)
	}
	for i, c := range l {
		c.Corta()
		b.espera("servidor de vuelta", 60*time.Second, func() bool { return c.Renueva(b.ctx) == nil })
		b.ok(c.Conecta(b.ctx))
		e, err := c.Entra(b.ctx)
		b.ok(err)
		if e.Partida != nil {
			t.Errorf("%s: apunta a una partida que ya no existe", c.Nick)
		}
		t.Logf("%s: oro %d → %d, experiencia %d → %d", c.Nick, oro[i], e.Cur["oro"], xp[i], e.Ch[0].XP)
		if e.Cur["oro"] < oro[i] || e.Ch[0].Lvl == l[i].E.Ch[0].Lvl && e.Ch[0].XP < xp[i] {
			t.Errorf("%s: se ha perdido progreso ya confirmado", c.Nick)
		}
		b.cuadra(c)
	}
	b.todos(l, func(c *Cliente) error { return juega(c, 5) }) // y se puede seguir jugando
	_ = viejo
	n := 0
	b.ok(b.j.DB.QueryRow(`SELECT count(*) FROM fe_vuelco`).Scan(&n))
	t.Log(fmt.Sprintf("brusco=%v, %d vuelcos registrados", brusco, n))
}
