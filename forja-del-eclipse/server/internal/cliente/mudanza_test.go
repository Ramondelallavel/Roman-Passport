package cliente

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net/http"
	"net/url"
	"strings"
	"testing"
)

// TestMudanza: un teléfono reconoce a su servidor en una dirección nueva, y nadie más puede hacerse pasar por él.
func TestMudanza(t *testing.T) {
	b := abre(t)
	c := b.jugador("mago", 1)
	resumen := func(s string) string { x := sha256.Sum256([]byte(s)); return hex.EncodeToString(x[:]) }
	const n = "00112233445566778899aabbccddeeff"
	pide := func(h, n, u, puerta string) (int, string) {
		r, err := http.NewRequestWithContext(b.ctx, "GET", b.dir+"/forja/conozco?"+url.Values{"h": {h}, "n": {n}, "u": {u}}.Encode(), nil)
		b.ok(err)
		if puerta != "" { // como si entrara por Caddy desde fuera
			r.Header.Set("X-Forwarded-For", puerta)
		}
		x, err := http.DefaultClient.Do(r)
		b.ok(err)
		defer x.Body.Close()
		var o struct{ P string }
		_ = json.NewDecoder(x.Body).Decode(&o)
		return x.StatusCode, o.P
	}
	var e struct {
		Srv struct{ URL string } `json:"srv"`
	}
	x, err := http.Get(b.dir + "/forja/estado")
	b.ok(err)
	b.ok(json.NewDecoder(x.Body).Decode(&e))
	x.Body.Close()
	type caso struct {
		que, h, n, u, puerta string
		cod                  int
		si                   bool
	}
	casa := "http://192.168.1.77:7350"
	l := []caso{
		{"misma red, dirección nueva", resumen(c.Dev), n, casa, "", 200, true},
		{"cuenta desconocida", resumen("forja-otra"), n, casa, "", 200, false},
		{"servidor ajeno que hace de intermediario", resumen(c.Dev), n, "https://tramposo.example", "203.0.113.9", 200, false},
		{"intermediario sin puerta", resumen(c.Dev), n, "https://tramposo.example", "", 200, false},
		{"dirección local pedida desde fuera", resumen(c.Dev), n, casa, "203.0.113.9", 200, false},
		{"resumen mal formado", "abc", n, casa, "", 400, false},
		{"sin número al azar", resumen(c.Dev), "", casa, "", 400, false},
	}
	if e.Srv.URL != "" {
		l = append(l, caso{"la dirección pública", resumen(c.Dev), n, strings.ToUpper(e.Srv.URL), "203.0.113.9", 200, true})
	}
	for _, k := range l {
		cod, p := pide(k.h, k.n, k.u, k.puerta)
		if cod != k.cod || (p != "") != k.si {
			t.Errorf("%s: código %d, respuesta %q", k.que, cod, p)
		}
		if k.si && p != resumen(c.Dev+"|"+k.n+"|"+strings.ToLower(k.u)) {
			t.Errorf("%s: la prueba no cuadra", k.que)
		}
	}
	// quien pregunta sin parar deja de recibir respuesta
	veces := 0
	for i := 0; i < 30; i++ {
		if _, p := pide(resumen(c.Dev), n, casa, ""); p != "" {
			veces++
		}
	}
	if veces > 14 {
		t.Errorf("sin límite: %d respuestas", veces)
	}
}
