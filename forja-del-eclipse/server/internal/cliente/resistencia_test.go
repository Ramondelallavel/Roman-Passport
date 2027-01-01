package cliente

import (
	"encoding/json"
	"errors"
	"fmt"
	"math/rand"
	"os"
	"slices"
	"strconv"
	"sync"
	"testing"
	"time"

	"forja/internal/juego"
	"forja/internal/partida"
)

// TestResistencia tiene a mucha gente jugando sin parar durante el tiempo que se pida (RESISTE jugadores, SEGUNDOS):
// regiones, mazmorras, arenas, la Fosa y duelos, con cortes de red al azar, y entre partida y partida compran, forjan,
// venden, cobran encargos y charlan. Al acabar, lo que ve cada uno tiene que ser igual a lo guardado y los saldos tienen que
// cuadrar con el libro.
func TestResistencia(t *testing.T) {
	n, _ := strconv.Atoi(os.Getenv("RESISTE"))
	if n == 0 {
		t.Skip("sin RESISTE")
	}
	seg, _ := strconv.Atoi(env("SEGUNDOS", "600"))
	t.Setenv("FORJA_PLAZO", strconv.Itoa(seg+900))
	b := abre(t)
	cl := []string{"barbaro", "caballero", "asesino", "mago", "cazador", "paladin"}
	l := make([]*Cliente, n)
	for i := range l {
		l[i] = b.jugador(cl[i%6], 8+i%50)
	}
	t.Logf("%d jugadores conectados", n)
	var mu sync.Mutex
	cuenta := map[string]int{}
	pon := func(k string) { mu.Lock(); cuenta[k]++; mu.Unlock() }
	fin := time.Now().Add(time.Duration(seg) * time.Second)
	b.todos(l, func(c *Cliente) error {
		i := slices.Index(l, c)
		r := rand.New(rand.NewSource(int64(i) + 77))
		time.Sleep(time.Duration(r.Intn(8000)) * time.Millisecond)
		for v := 0; time.Now().Before(fin); v++ {
			if err := vida(b, c, r, 8+i%50, fin, pon); err != nil {
				return fmt.Errorf("vuelta %d: %w", v, err)
			}
			if err := campamento(b, c, r, pon); err != nil {
				return fmt.Errorf("campamento %d: %w", v, err)
			}
		}
		return nil
	})
	for _, c := range l {
		b.iguala(c)
	}
	var lat []time.Duration
	for _, c := range l {
		lat = append(lat, c.Lat...)
	}
	slices.Sort(lat)
	t.Logf("peticiones %d: mediana %v, p99 %v, máxima %v", len(lat), lat[len(lat)/2].Round(time.Millisecond), lat[len(lat)*99/100].Round(time.Millisecond), lat[len(lat)-1].Round(time.Millisecond))
	ks := []string{}
	for k := range cuenta {
		ks = append(ks, k)
	}
	slices.Sort(ks)
	for _, k := range ks {
		t.Logf("%-28s %d", k, cuenta[k])
	}
}

// vida es una partida entera, con sus cortes.
func vida(b *banco, c *Cliente, r *rand.Rand, lvl int, fin time.Time, pon func(string)) error {
	d := map[string]any{"modo": "region", "ref": "bosque"}
	dura := 30 + r.Intn(50)
	switch x := r.Intn(10); {
	case x < 4:
		d["modo"], d["ref"], dura = "mazmorra", []string{"d_tejedora", "d_cadalso", "d_guarida"}[min(2, max(0, (lvl-4)/4))], 150
	case x < 6:
		d["modo"], d["ref"] = "arena", "a_bosque"
	case x < 7:
		d["modo"], d["ref"], d["piso"] = "fosa", "fosa", 1
	case x < 8 && lvl >= 10:
		return duelo(b, c, r, fin, pon)
	}
	var e partida.Entrada
	j, err := c.Llama(b.ctx, "jugar", d)
	if f := EsFallo(err); f != nil {
		pon("no puede entrar: " + f.Txt)
		return nil
	} else if err != nil {
		return err
	}
	if err = json.Unmarshal(j, &e); err != nil {
		return err
	}
	return juega(b, c, r, e.Run, d["modo"].(string), antes(fin, dura), pon)
}

// antes es la hora de irse: cuando pasen esos segundos, o poco después de que acabe la prueba.
func antes(fin time.Time, seg int) time.Time {
	x := time.Now().Add(time.Duration(seg) * time.Second)
	if f := fin.Add(10 * time.Second); f.Before(x) {
		return f
	}
	return x
}

func duelo(b *banco, c *Cliente, r *rand.Rand, fin time.Time, pon func(string)) error {
	if _, err := c.Llama(b.ctx, "busca", map[string]string{"modo": "duelo"}); err != nil {
		if EsFallo(err) != nil {
			pon("duelo rechazado")
			return nil
		}
		return err
	}
	n, err := c.Avisado(juego.AvPartida, 25*time.Second)
	if err != nil {
		pon("duelo sin rival")
		if _, err = c.Llama(b.ctx, "deja_cola", nil); err != nil && EsFallo(err) == nil {
			return err
		}
		if n, err = c.Avisado(juego.AvPartida, 300*time.Millisecond); err != nil { // emparejado justo al irse
			return nil
		}
	}
	var e partida.Entrada
	if err = json.Unmarshal(n.D, &e); err != nil {
		return err
	}
	return juega(b, c, r, e.Run, "duelo", antes(fin, 150), pon)
}

// juega maneja la partida hasta el final o hasta la hora de irse, y de vez en cuando se queda sin red.
func juega(b *banco, c *Cliente, r *rand.Rand, run, modo string, hasta time.Time, pon func(string)) error {
	if err := c.Empieza(b.ctx, run, r.Int63()); err != nil {
		if EsFallo(err) != nil {
			pon("ya había terminado: " + modo)
			return nil
		}
		return err
	}
	pon("partidas " + modo)
	corte := time.Now().Add(time.Duration(15+r.Intn(160)) * time.Second)
	for {
		err := c.Juega(b.ctx, func() bool { return time.Now().After(hasta) || time.Now().After(corte) })
		if err != nil && !errors.Is(err, ErrCorte) {
			return err
		}
		if c.R.Fin != nil {
			var f partida.Final
			if err = json.Unmarshal(c.R.Fin, &f); err != nil {
				return err
			}
			pon(fmt.Sprintf("final %s: %s", modo, f.Why))
			c.R = nil
			return nil
		}
		if err == nil && time.Now().After(hasta) {
			if _, err = c.Llama(b.ctx, "salir", nil); err != nil {
				return fmt.Errorf("salir: %w", err)
			}
			c.R = nil
			pon("se marcha de " + modo)
			_, err = c.Entra(b.ctx)
			return err
		}
		// se ha quedado sin red (a propósito o no): vuelve y sigue donde estaba
		if err == nil {
			c.Corta()
			pon("cortes de red")
		} else {
			pon("caídas no buscadas")
		}
		time.Sleep(time.Duration(200+r.Intn(6000)) * time.Millisecond)
		if err = c.Conecta(b.ctx); err != nil {
			return fmt.Errorf("al volver: %w", err)
		}
		en, err := c.Entra(b.ctx)
		if err != nil {
			return fmt.Errorf("al volver: %w", err)
		}
		if en.Partida == nil || en.Partida.Run != run {
			pon("acabó sin él: " + modo)
			c.R = nil
			return nil
		}
		if err = c.Empieza(b.ctx, run, r.Int63()); err != nil {
			if EsFallo(err) != nil {
				pon("acabó sin él: " + modo)
				c.R = nil
				return nil
			}
			return err
		}
		pon("vuelve a " + modo)
		corte = time.Now().Add(time.Duration(30+r.Intn(200)) * time.Second)
	}
}

// campamento es lo que se hace entre partidas.
func campamento(b *banco, c *Cliente, r *rand.Rand, pon func(string)) error {
	op := func(op string, v any) error {
		_, err := c.Opera(b.ctx, op, v)
		if f := EsFallo(err); f != nil {
			pon("no: " + op)
			return nil
		}
		if err == nil {
			pon("sí: " + op)
		}
		return err
	}
	var bolsa, sobra []int64
	for _, x := range c.E.It {
		if x.Eq == "" && !x.Stash {
			bolsa = append(bolsa, x.ID)
			if len(bolsa) > 40 && !x.Lock {
				sobra = append(sobra, x.ID)
			}
		}
	}
	l := [][2]any{{"mejor_equipo", map[string]any{"h": c.H}}, {"correo_cobra", map[string]any{"id": 0}}, {"tarea_cobra", map[string]any{"id": "*"}}, {"logro", map[string]any{"id": "*"}}, {"temporada", map[string]any{"i": -1}}, {"cofre", map[string]any{"k": "madera", "n": 1}}, {"comprar", map[string]any{"t": "general", "i": r.Intn(6)}}}
	if len(bolsa) > 0 {
		x := bolsa[r.Intn(len(bolsa))]
		l = append(l, [2]any{"mejorar", map[string]any{"it": x, "c": 0}}, [2]any{"equipar", map[string]any{"h": c.H, "it": x}}, [2]any{"vender", map[string]any{"its": []int64{bolsa[0]}}})
	}
	if len(sobra) > 0 {
		l = append(l, [2]any{"desguazar", map[string]any{"its": sobra[:min(150, len(sobra))]}})
	}
	r.Shuffle(len(l), func(i, j int) { l[i], l[j] = l[j], l[i] })
	for _, x := range l[:3+r.Intn(len(l)-2)] {
		if err := op(x[0].(string), x[1]); err != nil {
			return err
		}
		time.Sleep(time.Duration(100+r.Intn(900)) * time.Millisecond)
	}
	return nil
}
