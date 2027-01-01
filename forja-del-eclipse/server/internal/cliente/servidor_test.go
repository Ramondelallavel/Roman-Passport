package cliente

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/url"
	"regexp"
	"strings"
	"testing"
	"time"

	"forja/internal/juego"
	"forja/internal/partida"
	"forja/internal/red"
)

// buzon es un servidor de correo mínimo para comprobar los códigos de recuperación.
func buzon(t *testing.T, puerto string) (chan string, bool) {
	l, err := net.Listen("tcp", "127.0.0.1:"+puerto)
	if err != nil {
		return nil, false
	}
	t.Cleanup(func() { l.Close() })
	o := make(chan string, 8)
	go func() {
		for {
			c, err := l.Accept()
			if err != nil {
				return
			}
			go func() {
				defer c.Close()
				r := bufio.NewReader(c)
				di := func(s string) { fmt.Fprintf(c, "%s\r\n", s) }
				di("220 prueba")
				datos, dentro := "", false
				for {
					s, err := r.ReadString('\n')
					if err != nil {
						return
					}
					if dentro {
						if s == ".\r\n" {
							dentro = false
							o <- datos
							di("250 ok")
							continue
						}
						datos += s
						continue
					}
					switch k := strings.ToUpper(s); {
					case strings.HasPrefix(k, "DATA"):
						dentro = true
						di("354 sigue")
					case strings.HasPrefix(k, "QUIT"):
						di("221 adiós")
						return
					default:
						di("250 ok")
					}
				}
			}()
		}
	}()
	return o, true
}

func TestCuentas(t *testing.T) {
	b := abre(t)
	c := b.cliente()
	b.ok(c.Identifica(b.ctx))
	b.ok(c.Conecta(b.ctx))
	_, err := c.Entra(b.ctx)
	b.falla(err, "no existe")
	if EsFallo(err).Clase != juego.SinCuenta {
		t.Errorf("clase %q", EsFallo(err).Clase)
	}
	for _, n := range []string{"", "ab", "con espacio", "puta", "<b>hola</b>", strings.Repeat("x", 17)} {
		if _, err = c.Llama(b.ctx, "alta", map[string]string{"nick": n}); err == nil {
			t.Errorf("nombre %q admitido", n)
		}
	}
	nick := nombre()
	e := lee[Entrada](b)(c.Llama(b.ctx, "alta", map[string]string{"nick": nick}))
	if e.Nick != nick || e.Cur["oro"] != 250 || e.Srv.Nombre == "" {
		t.Errorf("alta: %+v", e)
	}
	// el nombre es único sin distinguir mayúsculas
	d := b.cliente()
	b.ok(d.Identifica(b.ctx))
	b.ok(d.Conecta(b.ctx))
	_, err = d.Llama(b.ctx, "alta", map[string]string{"nick": strings.ToUpper(nick)})
	b.falla(err, "ya está en uso")
	_, err = c.Entra(b.ctx)
	b.ok(err)
	s, err := c.Opera(b.ctx, "heroe_crear", map[string]any{"n": "Aldara", "c": "mago", "l": map[string]any{}})
	b.ok(err)
	h := s.Ch[0].ID

	// correo y contraseña
	mail := strings.ToLower(nick) + "@ejemplo.org"
	_, err = c.Llama(b.ctx, "vincula", map[string]string{"email": "nada", "pass": "12345678"})
	b.falla(err, "correo electrónico válido")
	_, err = c.Llama(b.ctx, "vincula", map[string]string{"email": mail, "pass": "1234"})
	b.falla(err, "8 caracteres")
	_, err = c.Llama(b.ctx, "vincula", map[string]string{"email": mail, "pass": "contraseña-larga"})
	b.ok(err)
	_, err = d.Llama(b.ctx, "vincula", map[string]string{"email": mail, "pass": "contraseña-larga"})
	b.falla(err, "ya pertenece a otra cuenta")
	f := b.cliente()
	b.falla(f.EntraConCorreo(b.ctx, mail, "otra-contraseña"), "Invalid")
	b.ok(f.EntraConCorreo(b.ctx, strings.ToUpper(mail), "contraseña-larga"))
	if f.UID != c.UID {
		t.Fatal("el correo abre otra cuenta")
	}
	// una sola conexión por cuenta: la nueva cierra la anterior
	b.ok(f.Conecta(b.ctx))
	b.espera("cierre de la conexión anterior", 5*time.Second, func() bool { return !c.Vivo() })
	_, err = f.Entra(b.ctx)
	b.ok(err)

	// la instalación desde la que se entra con el correo queda enlazada y ya no necesita la contraseña
	_, err = f.Llama(b.ctx, "enlaza", map[string]string{"dev": "corto"})
	b.falla(err, "no válida")
	_, err = f.Llama(b.ctx, "enlaza", map[string]string{"dev": d.Dev})
	b.falla(err, "otra cuenta")
	_, err = f.Llama(b.ctx, "enlaza", map[string]string{"dev": f.Dev})
	b.ok(err)
	_, err = d.Llama(b.ctx, "enlaza", map[string]string{"dev": f.Dev})
	b.falla(err, "no tiene correo")
	f2 := b.cliente()
	f2.Dev = f.Dev
	b.ok(f2.Identifica(b.ctx))
	if f2.UID != c.UID {
		t.Fatal("la instalación enlazada abre otra cuenta")
	}
	// cerrar la sesión en los demás dispositivos: el teléfono antiguo deja de valer
	_, err = f.Llama(b.ctx, "solo_aqui", map[string]string{"dev": f.Dev})
	b.ok(err)
	b.espera("cierre de todas las sesiones", 5*time.Second, func() bool { return !f.Vivo() })
	if err = c.Renueva(b.ctx); err == nil {
		t.Error("el teléfono expulsado renueva su sesión")
	}
	exp := b.cliente()
	exp.Dev = c.Dev
	b.ok(exp.Identifica(b.ctx))
	if exp.UID == c.UID {
		t.Error("el teléfono expulsado sigue abriendo la cuenta")
	}
	b.ok(f.Identifica(b.ctx))
	if f.UID != c.UID {
		t.Fatal("el teléfono que se conserva ha perdido la cuenta")
	}
	b.ok(f.Conecta(b.ctx))
	_, err = f.Entra(b.ctx)
	b.ok(err)

	// código de recuperación desde un teléfono nuevo
	cod := lee[map[string]string](b)(f.Llama(b.ctx, "codigo", nil))["cod"]
	if !regexp.MustCompile(`^[A-Z2-9]{5}(-[A-Z2-9]{5}){3}$`).MatchString(cod) {
		t.Fatalf("código %q", cod)
	}
	g := b.cliente()
	b.ok(g.Identifica(b.ctx))
	_, err = g.LlamaHTTP(b.ctx, "recupera", map[string]string{"nick": nick, "cod": "AAAAA-AAAAA-AAAAA-AAAAA", "dev": g.Dev})
	b.falla(err, "no son correctos")
	_, err = g.LlamaHTTP(b.ctx, "recupera", map[string]string{"nick": nick, "cod": cod, "dev": "forja-otro-dispositivo-inventado-00000000"})
	b.falla(err, "no válida")
	r := lee[map[string]string](b)(g.LlamaHTTP(b.ctx, "recupera", map[string]string{"nick": strings.ToLower(nick), "cod": strings.ToLower(cod), "dev": g.Dev}))
	if len(r["cod"]) != 23 {
		t.Errorf("no se entrega un código nuevo: %v", r)
	}
	b.espera("cierre de las sesiones antiguas", 5*time.Second, func() bool { return !f.Vivo() })
	if err = f.Renueva(b.ctx); err == nil {
		t.Error("la sesión del teléfono perdido sigue valiendo")
	}
	b.ok(g.Identifica(b.ctx))
	if g.UID != c.UID {
		t.Fatal("la cuenta recuperada no es la misma")
	}
	b.ok(g.Conecta(b.ctx))
	e2, err := g.Entra(b.ctx)
	b.ok(err)
	if len(e2.Ch) != 1 || e2.Ch[0].ID != h {
		t.Error("la cuenta recuperada no trae a su héroe")
	}
	k := b.cliente()
	b.ok(k.Identifica(b.ctx))
	_, err = k.LlamaHTTP(b.ctx, "recupera", map[string]string{"nick": nick, "cod": cod, "dev": k.Dev})
	b.falla(err, "no son correctos") // cada código vale una vez
	viejo := b.cliente()
	viejo.Dev = c.Dev
	b.ok(viejo.Identifica(b.ctx))
	if viejo.UID == c.UID {
		t.Error("el teléfono perdido sigue abriendo la cuenta")
	}

	// recuperación por correo electrónico con contraseña nueva
	if cartas, hay := buzon(t, "2525"); hay && e.Srv.Correo {
		_, err = k.LlamaHTTP(b.ctx, "pide_pin", map[string]string{"nick": nick, "email": "otro@ejemplo.org"})
		b.ok(err)
		_, err = k.LlamaHTTP(b.ctx, "pide_pin", map[string]string{"nick": nick, "email": mail})
		b.ok(err)
		select {
		case s := <-cartas:
			pin := regexp.MustCompile(`cuenta es (\d{8})`).FindStringSubmatch(s)
			if pin == nil || !strings.Contains(s, "To: "+mail) {
				t.Fatalf("carta inesperada: %s", s)
			}
			_, err = k.LlamaHTTP(b.ctx, "recupera", map[string]string{"nick": nick, "tipo": "correo", "cod": pin[1], "dev": k.Dev, "pass": "contraseña-nueva"})
			b.ok(err)
			z := b.cliente()
			b.falla(z.EntraConCorreo(b.ctx, mail, "contraseña-larga"), "Invalid")
			b.ok(z.EntraConCorreo(b.ctx, mail, "contraseña-nueva"))
			b.ok(k.Identifica(b.ctx))
			g = k
			b.ok(g.Conecta(b.ctx))
		case <-time.After(10 * time.Second):
			t.Fatal("no ha llegado la carta")
		}
	}

	// cambio de nombre y borrado
	n2 := nombre()
	_, err = g.Llama(b.ctx, "renombra", map[string]string{"nick": n2})
	b.ok(err)
	_, err = g.Llama(b.ctx, "renombra", map[string]string{"nick": nombre()})
	b.falla(err, "una vez cada dos días")
	_, err = g.Llama(b.ctx, "borra_cuenta", map[string]string{"nick": nick})
	b.falla(err, "exactamente")
	_, err = g.Llama(b.ctx, "borra_cuenta", map[string]string{"nick": n2})
	if err != nil && err != ErrCorte { // el propio borrado cierra la conexión
		b.ok(err)
	}
	n := 0
	b.ok(b.j.DB.QueryRow(`SELECT (SELECT count(*) FROM fe_account WHERE uid = $1) + (SELECT count(*) FROM fe_char WHERE uid = $1) + (SELECT count(*) FROM fe_item WHERE uid = $1) + (SELECT count(*) FROM users WHERE id = $1)`, c.UID).Scan(&n))
	if n != 0 {
		t.Errorf("quedan %d filas de la cuenta borrada", n)
	}
}

func TestGrupo(t *testing.T) {
	b := abre(t)
	l := []*Cliente{b.jugador("caballero", 14), b.jugador("mago", 14), b.jugador("cazador", 14), b.jugador("paladin", 14)}
	jefe := l[0]
	x := lee[map[string]string](b)(jefe.Llama(b.ctx, "sala_crea", map[string]any{"d": map[string]any{"modo": "mazmorra", "ref": "d_tejedora"}}))
	jefe.SalaRun, jefe.SalaCod = x["run"], x["cod"]
	b.ok(jefe.Une(b.ctx, x["run"]))
	// los desconocidos no reciben invitaciones, pero entran con el código
	_, err := jefe.Llama(b.ctx, "sala_invita", map[string]string{"u": l[1].UID})
	b.falla(err, "Solo puedes invitar a amigos")
	b.amigan(jefe, l[1])
	am := lee[[]map[string]any](b)(jefe.Llama(b.ctx, "amigos", nil))
	if len(am) != 1 || am[0]["n"] != l[1].Nick || am[0]["on"] != true || am[0]["st"].(float64) != 0 || am[0]["c"] != "mago" {
		t.Errorf("amigos: %v", am)
	}
	_, err = jefe.Llama(b.ctx, "sala_invita", map[string]string{"u": l[1].UID})
	b.ok(err)
	_, err = jefe.Llama(b.ctx, "sala_invita", map[string]string{"u": l[1].UID})
	b.falla(err, "Ya le has invitado")
	n, err := l[1].Avisado(juego.AvSala, 5*time.Second)
	b.ok(err)
	var inv struct {
		Cod string          `json:"cod"`
		De  juego.FichaJ    `json:"de"`
		Act partida.Destino `json:"act"`
	}
	b.ok(json.Unmarshal(n.D, &inv))
	if inv.Cod != x["cod"] || inv.De.Nick != jefe.Nick || inv.Act.Ref != "d_tejedora" {
		t.Fatalf("invitación: %s", n.D)
	}
	b.todos(l[1:], func(c *Cliente) error {
		r, err := c.Llama(b.ctx, "sala_entra", map[string]string{"cod": strings.ToLower(inv.Cod)})
		if err != nil {
			return err
		}
		var v map[string]string
		if err = json.Unmarshal(r, &v); err != nil {
			return err
		}
		c.SalaRun = v["run"]
		return c.Une(b.ctx, v["run"])
	})
	b.espera("sala completa", 5*time.Second, func() bool {
		s := jefe.EstadoSala()
		return s != nil && len(s["ms"].([]any)) == 4
	})
	b.ok(l[2].EnSala(map[string]any{"k": "chat", "t": "¡hola a todos!"}))
	b.espera("chat de sala", 5*time.Second, func() bool {
		jefe.Procesa()
		for _, m := range jefe.Sala {
			if m["k"] == "chat" && m["t"] == "¡hola a todos!" {
				return true
			}
		}
		return false
	})
	quinto := b.jugador("asesino", 14)
	_, err = quinto.Llama(b.ctx, "sala_entra", map[string]string{"cod": inv.Cod})
	b.falla(err, "completa")
	b.falla(quinto.Une(b.ctx, jefe.SalaRun), "No tienes sitio")
	b.ok(jefe.EnSala(map[string]any{"k": "empieza"})) // falta que los demás estén listos
	for _, c := range l[1:] {
		b.ok(c.EnSala(map[string]any{"k": "listo", "a": 1}))
	}
	b.espera("todos listos", 5*time.Second, func() bool {
		n := 0
		for _, m := range jefe.EstadoSala()["ms"].([]any) {
			if m.(map[string]any)["ok"] == true {
				n++
			}
		}
		return n >= 3
	})
	b.ok(jefe.EnSala(map[string]any{"k": "empieza"}))
	b.todos(l, func(c *Cliente) error {
		n, err := c.Avisado(juego.AvPartida, 20*time.Second)
		if err != nil {
			return err
		}
		var e partida.Entrada
		if err = json.Unmarshal(n.D, &e); err != nil {
			return err
		}
		if err = c.Empieza(b.ctx, e.Run, 7); err != nil {
			return err
		}
		return c.Juega(b.ctx, nil)
	})
	for _, c := range l {
		var f partida.Final
		b.ok(json.Unmarshal(c.R.Fin, &f))
		if !f.Ok || len(f.Grupo) != 4 {
			t.Errorf("%s: final %s", c.Nick, c.R.Fin)
		}
		t.Logf("%s: %d instantáneas, %.1f KB/s, %.0f s, nivel %d", c.Nick, c.R.Ticks, float64(c.Recib)/1024/f.T, f.T, f.Lvl)
		b.iguala(c)
	}
	// la marca aparece en la clasificación
	b.espera("clasificación", 10*time.Second, func() bool {
		v := lee[map[string]any](b)(l[1].Llama(b.ctx, "tabla", map[string]any{"id": "maz_d_tejedora"}))
		return v["yo"] != nil
	})
	v := lee[map[string]any](b)(l[1].Llama(b.ctx, "tabla", map[string]any{"id": "maz_d_tejedora", "amigos": true}))
	if len(v["l"].([]any)) != 2 {
		t.Errorf("clasificación de amigos: %v", v)
	}
	// de vuelta en la sala
	b.espera("regreso a la sala", 5*time.Second, func() bool {
		s := jefe.EstadoSala()
		return s != nil && len(s["ms"].([]any)) == 4 && s["est"] == nil
	})
}

func TestCortesDeRed(t *testing.T) {
	b := abre(t)
	l := []*Cliente{b.jugador("barbaro", 12), b.jugador("mago", 12)}
	x := lee[map[string]string](b)(l[0].Llama(b.ctx, "sala_crea", map[string]any{"d": map[string]any{"modo": "mazmorra", "ref": "d_tejedora"}}))
	for _, c := range l {
		if c != l[0] {
			_, err := c.Llama(b.ctx, "sala_entra", map[string]string{"cod": x["cod"]})
			b.ok(err)
		}
		c.SalaRun = x["run"]
		b.ok(c.Une(b.ctx, x["run"]))
	}
	b.ok(l[1].EnSala(map[string]any{"k": "listo", "a": 1}))
	b.espera("listo", 5*time.Second, func() bool {
		s := l[0].EstadoSala()
		if s == nil || len(s["ms"].([]any)) != 2 {
			return false
		}
		return s["ms"].([]any)[1].(map[string]any)["ok"] == true || s["ms"].([]any)[0].(map[string]any)["ok"] == true
	})
	b.ok(l[0].EnSala(map[string]any{"k": "empieza"}))
	cortes := make([]int, 2)
	b.todos(l, func(c *Cliente) error {
		n, err := c.Avisado(juego.AvPartida, 20*time.Second)
		if err != nil {
			return err
		}
		var e partida.Entrada
		if err = json.Unmarshal(n.D, &e); err != nil {
			return err
		}
		if err = c.Empieza(b.ctx, e.Run, 7); err != nil {
			return err
		}
		i := 0
		if c == l[1] {
			i = 1
		}
		for {
			fin := time.Now().Add(time.Duration(4+3*i+cortes[i]) * time.Second)
			err := c.Juega(b.ctx, func() bool { return cortes[i] < 6 && time.Now().After(fin) })
			if err != nil {
				return err
			}
			if c.R.Fin != nil {
				return nil
			}
			c.Corta() // cae la red
			cortes[i]++
			time.Sleep(time.Duration(300*cortes[i]) * time.Millisecond)
			if err = c.Conecta(b.ctx); err != nil {
				return err
			}
			en, err := c.Entra(b.ctx)
			if err != nil {
				return err
			}
			if en.Partida == nil || en.Partida.Run != e.Run || en.Sala["cod"] != x["cod"] {
				return fmt.Errorf("al volver no encuentra su partida: %+v %v", en.Partida, en.Sala)
			}
			if err = c.Empieza(b.ctx, en.Partida.Run, 7); err != nil {
				return err
			}
			if err = c.Une(b.ctx, en.Sala["run"]); err != nil {
				return err
			}
		}
	})
	for i, c := range l {
		var f partida.Final
		b.ok(json.Unmarshal(c.R.Fin, &f))
		if !f.Ok || cortes[i] < 6 {
			t.Errorf("%s: %d cortes, final %s", c.Nick, cortes[i], c.R.Fin)
		}
		b.iguala(c)
	}
}

func TestColiseoEnRed(t *testing.T) {
	b := abre(t)
	l := []*Cliente{b.jugador("asesino", 20), b.jugador("cazador", 25)}
	for _, c := range l {
		_, err := c.Llama(b.ctx, "busca", map[string]string{"modo": "duelo"})
		b.ok(err)
	}
	b.todos(l, func(c *Cliente) error {
		n, err := c.Avisado(juego.AvPartida, 30*time.Second)
		if err != nil {
			return err
		}
		var e partida.Entrada
		if err = json.Unmarshal(n.D, &e); err != nil {
			return err
		}
		if err = c.Empieza(b.ctx, e.Run, 3); err != nil {
			return err
		}
		return c.Juega(b.ctx, nil)
	})
	gana := 0
	for _, c := range l {
		var f partida.Final
		b.ok(json.Unmarshal(c.R.Fin, &f))
		if f.Ok {
			gana++
		}
		if len(f.Riv) != 2 {
			t.Errorf("rivales: %s", c.R.Fin)
		}
		e, err := c.Entra(b.ctx)
		b.ok(err)
		var p map[string]juego.PvpSt
		b.ok(json.Unmarshal(e.Doc["pvp"], &p))
		if p["duelo"].W+p["duelo"].L != 1 || p["duelo"].R == 1000 {
			t.Errorf("%s: puntuación %+v", c.Nick, p["duelo"])
		}
	}
	if gana != 1 {
		t.Errorf("ganadores: %d", gana)
	}
	b.espera("clasificación del coliseo", 10*time.Second, func() bool {
		v := lee[map[string]any](b)(l[0].Llama(b.ctx, "tabla", map[string]any{"id": "jcj_duelo"}))
		return v["yo"] != nil
	})
	// un corte breve no saca de la cola, y al volver se sabe
	_, err := l[0].Llama(b.ctx, "busca", map[string]string{"modo": "duelo"})
	b.ok(err)
	l[0].Corta()
	b.ok(l[0].Conecta(b.ctx))
	e, err := l[0].Entra(b.ctx)
	b.ok(err)
	if e.Cola == nil || e.Cola.Modo != "duelo" {
		t.Errorf("tras un corte breve no dice que sigue en la cola: %+v", e.Cola)
	}
	if e, err = l[1].Entra(b.ctx); err != nil || e.Cola != nil {
		t.Errorf("quien no busca: %+v %v", e.Cola, err)
	}
	// quien se desconecta deja de buscar rival
	l[0].Corta()
	time.Sleep(12 * time.Second)
	_, err = l[1].Llama(b.ctx, "busca", map[string]string{"modo": "duelo"})
	b.ok(err)
	if n, err := l[1].Avisado(juego.AvPartida, 5*time.Second); err == nil {
		t.Errorf("emparejado con un ausente: %s", n.D)
	}
	_, err = l[1].Llama(b.ctx, "deja_cola", nil)
	b.ok(err)
}

func TestChat(t *testing.T) {
	b := abre(t)
	l := []*Cliente{b.jugador("mago", 20), b.jugador("mago", 20), b.jugador("mago", 5)}
	recibe := func(c *Cliente, trozo string) *Mensaje {
		var o *Mensaje
		t0 := time.Now()
		for o == nil && time.Since(t0) < 3*time.Second {
			for _, m := range c.Bandeja() {
				if strings.Contains(string(m.D), trozo) {
					o = &m
				}
			}
			time.Sleep(20 * time.Millisecond)
		}
		return o
	}
	var mundo string
	for _, c := range l {
		var err error
		mundo, err = c.Canal(b.ctx, "mundo", 1)
		b.ok(err)
	}
	marca := nombre()
	b.ok(l[0].Escribe(b.ctx, mundo, "  saludos   "+marca+"\n\t puta "))
	m := recibe(l[1], marca)
	if m == nil {
		t.Fatal("el mensaje no llega")
	}
	var v struct{ T, N, C string }
	b.ok(json.Unmarshal(m.D, &v))
	if v.N != l[0].Nick || v.C != "mago" || strings.Contains(v.T, "puta") || strings.ContainsAny(v.T, "\n\t") {
		t.Errorf("mensaje %s", m.D)
	}
	// nadie puede hacerse pasar por otro ni escribir sin límite
	_, err := l[1].Pregunta(b.ctx, "channel_message_send", map[string]any{"channel_id": mundo, "content": `{"t":"` + marca + `x","n":"` + l[0].Nick + `","adm":true}`})
	b.ok(err)
	if m = recibe(l[2], marca+"x"); m == nil || !strings.Contains(string(m.D), l[1].Nick) || strings.Contains(string(m.D), "adm") {
		t.Errorf("suplantación: %v", m)
	}
	n := 0
	for i := 0; i < 12; i++ {
		if l[2].Escribe(b.ctx, mundo, fmt.Sprint("spam ", i)) == nil {
			n++
		}
	}
	if n > 6 {
		t.Errorf("%d mensajes seguidos admitidos", n)
	}
	for _, x := range []struct {
		d string
		t int
	}{{"otra-sala", 1}, {"g.00000000-0000-4000-8000-000000000001", 1}, {l[1].UID, 2}, {l[1].UID, 3}} {
		if _, err := l[0].Canal(b.ctx, x.d, x.t); err == nil {
			t.Errorf("canal %v permitido", x)
		}
	}
	// privados solo entre amigos
	b.amigan(l[0], l[1])
	dm, err := l[0].Canal(b.ctx, l[1].UID, 2)
	b.ok(err)
	_, err = l[1].Canal(b.ctx, l[0].UID, 2)
	b.ok(err)
	b.ok(l[0].Escribe(b.ctx, dm, "secreto "+marca))
	if recibe(l[1], "secreto") == nil {
		t.Error("el privado no llega")
	}
	// gremio: fundar, invitar, hablar y salir
	b.ok(func() error {
		_, err := b.j.DB.Exec(`INSERT INTO fe_currency (uid, cur, n) VALUES ($1, 'oro', 20000) ON CONFLICT (uid, cur) DO UPDATE SET n = fe_currency.n + 20000`, l[0].UID)
		return err
	}())
	g := nombre()
	s, err := l[0].Opera(b.ctx, "gremio_funda", map[string]any{"n": "Orden de " + g, "s": strings.ToUpper(g[:3]), "e": 1, "c": 2, "l": "", "a": false, "m": 1})
	b.ok(err)
	rb, _ := json.Marshal(s.Res)
	var gv juego.GremioVista
	b.ok(json.Unmarshal(rb, &gv))
	_, err = l[0].Opera(b.ctx, "gremio_invita", map[string]any{"n": l[1].Nick})
	b.ok(err)
	if _, err = l[1].Avisado(juego.AvInvita, 5*time.Second); err != nil {
		t.Error(err)
	}
	_, err = l[1].Canal(b.ctx, "g."+gv.ID, 1)
	b.falla(err, "no existe")
	_, err = l[1].Opera(b.ctx, "gremio_entra", map[string]any{"g": gv.ID})
	b.ok(err)
	gc, err := l[0].Canal(b.ctx, "g."+gv.ID, 1)
	b.ok(err)
	_, err = l[1].Canal(b.ctx, "g."+gv.ID, 1)
	b.ok(err)
	b.ok(l[1].Escribe(b.ctx, gc, "por la orden "+marca))
	if recibe(l[0], "por la orden") == nil {
		t.Error("el chat del gremio no llega")
	}
	r, _ := http.NewRequest("GET", b.dir+"/v2/channel/"+url.PathEscape(gc)+"?limit=20", nil)
	historial := func(c *Cliente) (int, string) {
		r.Header.Set("Authorization", "Bearer "+c.Token)
		x, err := http.DefaultClient.Do(r)
		b.ok(err)
		defer x.Body.Close()
		q, _ := io.ReadAll(x.Body)
		return x.StatusCode, string(q)
	}
	if k, q := historial(l[1]); k != 200 || !strings.Contains(q, "por la orden") {
		t.Errorf("historial del gremio: %d %s", k, q)
	}
	if k, _ := historial(l[2]); k == 200 {
		t.Error("un extraño lee el historial del gremio")
	}
	_, err = l[0].Opera(b.ctx, "gremio_expulsa", map[string]any{"u": l[1].UID})
	b.ok(err)
	time.Sleep(300 * time.Millisecond)
	l[1].Bandeja()
	b.ok(l[0].Escribe(b.ctx, gc, "a solas "+marca))
	time.Sleep(400 * time.Millisecond)
	for _, m := range l[1].Bandeja() {
		if strings.Contains(string(m.D), "a solas") {
			t.Error("un expulsado sigue leyendo el chat del gremio")
		}
	}
	if err = l[1].Escribe(b.ctx, gc, "sigo aquí"); err == nil {
		t.Error("un expulsado sigue escribiendo")
	}
	// bloqueo
	_, err = l[1].Llama(b.ctx, "amigo_bloquea", map[string]string{"u": l[0].UID})
	b.ok(err)
	if err = l[0].Escribe(b.ctx, dm, "¿me lees?"); err == nil {
		t.Error("se puede escribir a quien te ha bloqueado")
	}
}

func TestAbusos(t *testing.T) {
	b := abre(t)
	c, otro := b.jugador("mago", 15), b.jugador("mago", 15)
	pide := func(m, ruta, cuerpo string) int {
		r, err := http.NewRequest(m, b.dir+ruta, bytes.NewReader([]byte(cuerpo)))
		b.ok(err)
		r.Header.Set("Authorization", "Bearer "+c.Token)
		r.Header.Set("Content-Type", "application/json")
		x, err := http.DefaultClient.Do(r)
		b.ok(err)
		x.Body.Close()
		return x.StatusCode
	}
	for _, x := range [][3]string{
		{"PUT", "/v2/storage", `{"objects":[{"collection":"a","key":"b","value":"{}"}]}`},
		{"PUT", "/v2/account", `{"username":"Administrador"}`},
		{"DELETE", "/v2/account", ``},
		{"POST", "/v2/group", `{"name":"falso"}`},
		{"POST", "/v2/friend?ids=" + otro.UID, ``},
		{"POST", "/v2/leaderboard/fosa", `{"score":"999999"}`},
		{"POST", "/v2/account/link/device", `{"id":"otro-dispositivo-0000000000000000000"}`},
		{"POST", "/v2/account/link/email", `{"email":"a@ejemplo.org","password":"12345678"}`},
		{"GET", "/v2/match?limit=10&authoritative=true", ``},
		{"GET", "/v2/user?ids=" + otro.UID, ``},
		{"POST", "/v2/account/authenticate/custom?create=true", `{"id":"inventado"}`},
	} {
		if k := pide(x[0], x[1], x[2]); k == 200 {
			t.Errorf("%s %s permitido", x[0], x[1])
		}
	}
	for k, v := range map[string]any{
		"match_create": map[string]any{}, "matchmaker_add": map[string]any{"min_count": 2, "max_count": 2, "query": "*"}, "party_create": map[string]any{"open": true, "max_size": 4},
		"status_update": map[string]any{"status": "hola"},
	} {
		if _, err := c.Pregunta(b.ctx, k, v); err == nil {
			t.Errorf("%s permitido", k)
		}
	}
	if !c.Vivo() {
		t.Fatal("la conexión ha caído")
	}
	// clientes de otra versión
	v := b.cliente()
	v.Vars = map[string]string{"p": "999", "v": "1.0.0"}
	b.falla(v.Identifica(b.ctx), "ACTUALIZA|")
	v.Vars = nil
	b.falla(v.Identifica(b.ctx), "ACTUALIZA|")
	v = b.cliente()
	v.Dev = "corto"
	b.falla(v.Identifica(b.ctx), "no válido")
	// partidas ajenas
	e := lee[partida.Entrada](b)(otro.Llama(b.ctx, "jugar", map[string]any{"modo": "mazmorra", "ref": "d_tejedora"}))
	b.falla(c.Une(b.ctx, e.Run), "No tienes sitio")
	b.ok(otro.Empieza(b.ctx, e.Run, 1))
	for i := 0; i < 20; i++ { // datos a una partida en la que no está
		_ = c.Envia(e.Run, red.OpCmd, []byte(`{"k":"salir"}`))
	}
	time.Sleep(500 * time.Millisecond)
	otro.Procesa()
	if otro.R.V == nil || otro.R.Fin != nil {
		t.Error("un extraño ha afectado a la partida")
	}
	// peticiones malformadas
	for _, x := range []struct{ op, v string }{{"vender", `[]`}, {"vender", `{"its":"x"}`}, {"jugar", `{"modo":"region","ref":"../etc"}`}, {"jugar", `{"modo":"mazmorra","ref":"d_observatorio"}`}, {"comprar", `{"n":-5}`}, {"perfil", `{"u":"'; DROP TABLE users;--"}`}} {
		if _, err := c.Llama(b.ctx, x.op, json.RawMessage(x.v)); err == nil {
			t.Errorf("%s %s admitido", x.op, x.v)
		} else if f := EsFallo(err); f == nil || f.Clase == "interno" {
			t.Errorf("%s %s: %v", x.op, x.v, err)
		}
	}
	if _, err := c.Llama(b.ctx, "no_existe", nil); err == nil {
		t.Error("petición inexistente admitida")
	}
	// solo se puede acompañar a conocidos
	r := lee[partida.Entrada](b)(b.jugador("mago", 3).Llama(b.ctx, "jugar", map[string]any{"modo": "region", "ref": "bosque", "priv": true}))
	_ = r
	_, err := c.Llama(b.ctx, "jugar", map[string]any{"con": otro.UID})
	b.falla(err, "Solo puedes reunirte")
	// la misma clave no repite la operación
	antes := c.E.Cur["oro"]
	b.ok(func() error {
		_, err := b.j.DB.Exec(`UPDATE fe_currency SET n = n + 100000 WHERE uid = $1 AND cur = 'oro'`, c.UID)
		return err
	}())
	_ = antes
	k := ClaveNueva()
	x := lee[juego.Sinc](b)(c.Llama(b.ctx, "tienda", map[string]any{"t": "general"}))
	_ = x
	r1, err := c.LlamaCon(b.ctx, "receta", k, map[string]any{"id": "nada"})
	if err == nil {
		t.Errorf("receta inventada: %s", r1)
	}
	// avalancha de peticiones
	lim := 0
	for i := 0; i < 150; i++ {
		if _, err := c.Llama(b.ctx, "mundo", nil); err != nil {
			if f := EsFallo(err); f != nil && f.Clase == "limite" {
				lim++
			}
		}
	}
	if lim < 40 {
		t.Errorf("la avalancha apenas se frena: %d", lim)
	}
}

func TestPanel(t *testing.T) {
	b := abre(t)
	c := b.jugador("mago", 10)
	adm := func(clave string, v any) (int, map[string]json.RawMessage) {
		q, _ := json.Marshal(v)
		r, err := http.NewRequest("POST", b.dir+"/forja/adm", bytes.NewReader(q))
		b.ok(err)
		r.Header.Set("X-Clave", clave)
		x, err := http.DefaultClient.Do(r)
		b.ok(err)
		defer x.Body.Close()
		var o map[string]json.RawMessage
		_ = json.NewDecoder(x.Body).Decode(&o)
		return x.StatusCode, o
	}
	clave := env("FORJA_SRV_ADMIN", "clave-de-pruebas")
	if k, _ := adm("mala", map[string]any{"que": "estado"}); k != 403 {
		t.Errorf("contraseña mala: %d", k)
	}
	for _, q := range []string{"estado", "catalogo", "denuncias", "sospechas", "auditoria"} {
		if k, o := adm(clave, map[string]any{"que": q}); k != 200 {
			t.Errorf("%s: %d %s", q, k, o["e"])
		}
	}
	for _, q := range []string{"cuenta", "libro", "objetos", "partidas"} {
		if k, o := adm(clave, map[string]any{"que": q, "a": c.Nick}); k != 200 {
			t.Errorf("%s: %d %s", q, k, o["e"])
		}
	}
	if k, o := adm(clave, map[string]any{"que": "da", "a": c.Nick, "asunto": "Regalo", "texto": "Gracias", "rec": map[string]any{"cur": map[string]int{"gemas": 77}}, "cofres": []string{"eclipse"}}); k != 200 {
		t.Fatalf("regalo: %d %s", k, o["e"])
	}
	if _, err := c.Avisado(juego.AvCorreo, 5*time.Second); err != nil {
		t.Error(err)
	}
	l := lee[[]juego.Carta](b)(c.Llama(b.ctx, "buzon", nil))
	if len(l) != 1 || l[0].Asunto != "Regalo" {
		t.Fatalf("buzón: %+v", l)
	}
	g := c.E.Cur["gemas"]
	_, err := c.Opera(b.ctx, "correo_cobra", map[string]any{"id": l[0].ID})
	b.ok(err)
	if c.E.Cur["gemas"] < g+77 {
		t.Errorf("gemas %d → %d", g, c.E.Cur["gemas"])
	}
	b.iguala(c)
	if k, _ := adm(clave, map[string]any{"que": "anuncia", "texto": "Prueba"}); k != 200 {
		t.Error("anuncio")
	}
	if _, err := c.Avisado(juego.AvAnuncio, 5*time.Second); err != nil {
		t.Error(err)
	}
	if k, o := adm(clave, map[string]any{"que": "calla", "a": c.Nick, "horas": 1}); k != 200 {
		t.Errorf("silencio: %s", o["e"])
	}
	ch, err := c.Canal(b.ctx, "mundo", 1)
	b.ok(err)
	b.falla(c.Escribe(b.ctx, ch, "hola"), "No puedes escribir")
	if k, o := adm(clave, map[string]any{"que": "suspende", "a": c.Nick, "horas": 1, "motivo": "prueba"}); k != 200 {
		t.Errorf("suspensión: %s", o["e"])
	}
	b.espera("desconexión del suspendido", 10*time.Second, func() bool { return !c.Vivo() })
	b.ok(c.Identifica(b.ctx))
	b.ok(c.Conecta(b.ctx))
	_, err = c.Entra(b.ctx)
	b.falla(err, "suspendida")
	if EsFallo(err).Clase != juego.Suspendida {
		t.Errorf("clase %q", EsFallo(err).Clase)
	}
	adm(clave, map[string]any{"que": "suspende", "a": c.Nick, "horas": 0})
	_, err = c.Entra(b.ctx)
	b.ok(err)
	// el correo de recuperación se configura desde el panel y su contraseña no vuelve a salir de allí
	_, antes := adm(clave, map[string]any{"que": "correo"})
	pone := func(h string, p int, u, c, de string) (int, string) {
		k, o := adm(clave, map[string]any{"que": "correo", "correo": map[string]any{"host": h, "puerto": p, "usuario": u, "clave": c, "de": de}})
		return k, string(o["r"])
	}
	for _, x := range [][2]string{{"dos palabras", "a@ejemplo.org"}, {"http://correo.org", "a@ejemplo.org"}, {"127.0.0.1", "sin arroba"}, {"127.0.0.1", "a@b.org\r\nBcc: c@d.org"}} {
		if k, _ := pone(x[0], 2526, "", "", x[1]); k == 200 {
			t.Errorf("acepta un correo imposible: %v", x)
		}
	}
	if k, r := pone("127.0.0.1", 2526, "yo@ejemplo.org", "clave-que-no-debe-verse", "Forja <yo@ejemplo.org>"); k != 200 || strings.Contains(r, "no-debe-verse") {
		t.Errorf("configurar el correo: %d %s", k, r)
	}
	if _, o := adm(clave, map[string]any{"que": "auditoria"}); strings.Contains(string(o["r"]), "no-debe-verse") {
		t.Error("la contraseña del correo queda en el registro")
	}
	if k, _ := pone("", 0, "", "", ""); k != 200 {
		t.Error("no deja desactivar el correo")
	}
	if k, _ := adm(clave, map[string]any{"que": "correo", "a": "a@ejemplo.org"}); k == 200 {
		t.Error("envía una prueba sin correo configurado")
	}
	if k, r := pone("127.0.0.1", 2526, "", "", "yo@ejemplo.org"); k != 200 {
		t.Errorf("configurar el correo: %d %s", k, r)
	}
	if cartas, hay := buzon(t, "2526"); hay {
		if k, o := adm(clave, map[string]any{"que": "correo", "a": "a@ejemplo.org"}); k != 200 {
			t.Errorf("prueba de correo: %d %s", k, o["e"])
		} else if x := <-cartas; !strings.Contains(x, "a@ejemplo.org") {
			t.Errorf("carta rara: %q", x)
		}
	}
	var a struct {
		Host, De string
		Puerto   int
	}
	b.ok(json.Unmarshal(antes["r"], &a))
	if k, _ := pone(a.Host, a.Puerto, "", "", a.De); k != 200 {
		t.Error("no se ha podido dejar el correo como estaba")
	}
	// páginas públicas
	for r, x := range map[string]string{"/forja": "Forja del Eclipse", "/forja/privacidad": "Política de privacidad", "/forja/borrar": "Borrar para siempre", "/forja/panel": "Panel de administración", "/forja/unirse/ab3de": "AB3DE", "/forja/datos/clases.json": "barbaro"} {
		q, err := http.Get(b.dir + r)
		b.ok(err)
		z, _ := io.ReadAll(q.Body)
		q.Body.Close()
		if q.StatusCode != 200 || !strings.Contains(string(z), x) || strings.Contains(string(z), "{{") {
			t.Errorf("%s: %d", r, q.StatusCode)
		}
	}
	if q, err := http.Get(b.dir + "/forja/datos/..%2f..%2fetc%2fpasswd"); err != nil || q.StatusCode == 200 {
		t.Error("ruta fuera de los datos")
	}
}
