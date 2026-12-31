package cliente

import (
	"encoding/json"
	"fmt"
	"net/http"
	"os"
	"slices"
	"strconv"
	"sync"
	"testing"
	"time"

	"forja/internal/partida"
)

// TestCarga conecta a muchos jugadores a la vez y mide retrasos, tráfico y coste. CARGA=n jugadores.
func TestCarga(t *testing.T) {
	n, _ := strconv.Atoi(os.Getenv("CARGA"))
	if n == 0 {
		t.Skip("sin CARGA")
	}
	seg, _ := strconv.Atoi(env("SEGUNDOS", "40"))
	b := abre(t)
	cl := []string{"barbaro", "caballero", "asesino", "mago", "cazador", "paladin"}
	l := make([]*Cliente, n)
	for i := range l {
		l[i] = b.jugador(cl[i%6], 10+i%40)
	}
	t.Logf("%d jugadores conectados", n)
	var mu sync.Mutex
	var saltos []float64 // milisegundos entre instantáneas
	var lat []time.Duration
	t0 := time.Now()
	b.todos(l, func(c *Cliente) error {
		i := slices.Index(l, c)
		d := map[string]any{"modo": "region", "ref": []string{"bosque", "montanas", "desierto"}[min(i%3, (10+i%40)/14)]}
		if i%4 == 3 {
			d = map[string]any{"modo": "arena", "ref": "a_bosque"}
		}
		r, err := c.Llama(b.ctx, "jugar", d)
		if err != nil {
			return err
		}
		var e partida.Entrada
		if err = json.Unmarshal(r, &e); err != nil {
			return err
		}
		if err = c.Empieza(b.ctx, e.Run, int64(i)); err != nil {
			return err
		}
		ult, at := 0, time.Now()
		var s []float64
		err = c.Juega(b.ctx, func() bool {
			if c.R.Ultimo != ult {
				if ult != 0 {
					s = append(s, float64(time.Since(at).Milliseconds())/float64(max(1, (c.R.Ultimo-ult)/2)))
				}
				ult, at = c.R.Ultimo, time.Now()
			}
			return time.Since(t0) > time.Duration(seg)*time.Second
		})
		mu.Lock()
		saltos = append(saltos, s...)
		lat = append(lat, c.Lat...)
		mu.Unlock()
		return err
	})
	el := time.Since(t0).Seconds()
	slices.Sort(saltos)
	slices.Sort(lat)
	var rec, env int64
	for _, c := range l {
		rec += c.Recib
		env += c.Env
	}
	p := func(q float64) float64 { return saltos[int(q*float64(len(saltos)-1))] }
	t.Logf("instantáneas: %d, intervalo mediano %.0f ms, p95 %.0f, p99 %.0f, máximo %.0f", len(saltos), p(.5), p(.95), p(.99), p(1))
	t.Logf("peticiones: mediana %v, p99 %v", lat[len(lat)/2].Round(time.Millisecond), lat[len(lat)*99/100].Round(time.Millisecond))
	t.Logf("tráfico por jugador: baja %.1f KB/s, sube %.1f KB/s (JSON)", float64(rec)/1024/el/float64(n), float64(env)/1024/el/float64(n))
	r, err := http.Get(b.dir + "/forja/estado")
	b.ok(err)
	defer r.Body.Close()
	var e map[string]any
	b.ok(json.NewDecoder(r.Body).Decode(&e))
	t.Log(fmt.Sprint("estado: jugando ", e["jugando"]))
	for _, c := range l[:min(n, 12)] {
		b.iguala(c)
	}
}
