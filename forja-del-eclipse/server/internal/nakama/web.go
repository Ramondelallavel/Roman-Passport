package nakama

import (
	"bytes"
	"compress/gzip"
	"context"
	"crypto/sha256"
	"crypto/subtle"
	"database/sql"
	"embed"
	"encoding/hex"
	"encoding/json"
	"errors"
	"html"
	"io"
	"io/fs"
	"net"
	"net/http"
	"net/url"
	"path"
	"regexp"
	"sort"
	"strings"
	"time"

	"github.com/heroiclabs/nakama-common/runtime"

	"forja/internal/juego"
	"forja/internal/seguro"
)

//go:embed web/*.html web/*.jpg web/*.webp web/*.png
var paginas embed.FS

// Páginas y datos públicos del servidor, en el mismo puerto que el juego:
//
//	GET  /forja                página de presentación y descarga
//	GET  /forja/estado         estado del servidor (lo consulta el juego antes de iniciar sesión)
//	GET  /forja/conozco        prueba de que una cuenta vive aquí aunque el servidor haya cambiado de dirección
//	GET  /forja/datos/<x>.json contenido del juego, para actualizarlo sin reinstalar
//	GET  /forja/unirse/<cod>   invitación a una sala
//	GET  /forja/arte/<x>       imágenes de estas páginas
//	GET  /forja/privacidad     política de privacidad
//	GET  /forja/borrar         borrado de cuenta (también con POST)
//	GET  /forja/panel          panel de administración
//	POST /forja/adm            órdenes del panel

func ipDe(r *http.Request) string {
	if x := r.Header.Get("X-Forwarded-For"); x != "" {
		return strings.TrimSpace(strings.Split(x, ",")[0])
	}
	h, _, err := net.SplitHostPort(r.RemoteAddr)
	if err != nil {
		return r.RemoteAddr
	}
	return h
}

func escribe(w http.ResponseWriter, cod int, v any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(cod)
	_ = json.NewEncoder(w).Encode(v)
}

// pagina sirve una plantilla sustituyendo sus marcas por texto escapado.
func (m *Modulo) pagina(w http.ResponseWriter, cod int, nombre string, v map[string]string) {
	b, err := paginas.ReadFile("web/" + nombre)
	if err != nil {
		http.Error(w, "no encontrada", http.StatusNotFound)
		return
	}
	marca, _ := paginas.ReadFile("web/estilo.html")
	s := strings.Replace(string(b), "{{estilo}}", string(marca), 1)
	x := map[string]string{"nombre": m.cfg.Nombre, "contacto": m.cfg.Contacto, "apk": m.cfg.APK, "url": m.cfg.URL, "version": Version, "logoalto": logoAlto}
	if x["contacto"] == "" {
		x["contacto"] = "la persona que administra este servidor"
	}
	for k, t := range v {
		x[k] = t
	}
	var p []string
	for k, t := range x {
		p = append(p, "{{"+k+"}}", html.EscapeString(t))
	}
	h := w.Header()
	h.Set("Content-Type", "text/html; charset=utf-8")
	h.Set("X-Content-Type-Options", "nosniff")
	h.Set("X-Frame-Options", "DENY")
	h.Set("Referrer-Policy", "no-referrer")
	h.Set("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; form-action 'self'; base-uri 'none'")
	w.WriteHeader(cod)
	_, _ = io.WriteString(w, strings.NewReplacer(p...).Replace(s))
}

// alto del logotipo cuando mide 900 de ancho (evita saltos mientras carga la página)
const logoAlto = "498"

var salaOK = regexp.MustCompile(`^[A-Za-z0-9]{4,8}$`)

func (m *Modulo) registraWeb(ini runtime.Initializer) error {
	pon := func(ruta string, f http.HandlerFunc, metodos ...string) error {
		return ini.RegisterHttp(ruta, func(w http.ResponseWriter, r *http.Request) {
			if !m.cabe("web@"+ipDe(r), 5, 60) {
				http.Error(w, "demasiadas peticiones", http.StatusTooManyRequests)
				return
			}
			if !seguro.Corre("web "+ruta, func() { f(w, r) }) {
				http.Error(w, "error del servidor", http.StatusInternalServerError)
			}
		}, metodos...)
	}
	datos := map[string][]byte{}
	for n, b := range m.C.Files {
		var z bytes.Buffer
		g, _ := gzip.NewWriterLevel(&z, gzip.BestCompression)
		_, _ = g.Write(b)
		if err := g.Close(); err != nil {
			return err
		}
		datos[n+".json"] = z.Bytes()
		m.archivos = append(m.archivos, n)
	}
	sort.Strings(m.archivos)
	for _, x := range []struct {
		ruta    string
		f       http.HandlerFunc
		metodos []string
	}{
		{"/forja", func(w http.ResponseWriter, r *http.Request) { m.pagina(w, 200, "inicio.html", nil) }, []string{"GET"}},
		{"/forja/estado", func(w http.ResponseWriter, r *http.Request) { escribe(w, 200, m.estado()) }, []string{"GET"}},
		{"/forja/conozco", m.conozco, []string{"GET"}},
		{"/forja/datos/{f}", func(w http.ResponseWriter, r *http.Request) {
			b, ok := datos[strings.TrimPrefix(r.URL.Path, "/forja/datos/")]
			if !ok {
				http.NotFound(w, r)
				return
			}
			h := w.Header()
			h.Set("Content-Type", "application/json; charset=utf-8")
			h.Set("Cache-Control", "no-cache")
			h.Set("ETag", `"`+m.C.Hash+`"`)
			if r.Header.Get("If-None-Match") == `"`+m.C.Hash+`"` {
				w.WriteHeader(http.StatusNotModified)
				return
			}
			if strings.Contains(r.Header.Get("Accept-Encoding"), "gzip") {
				h.Set("Content-Encoding", "gzip")
				_, _ = w.Write(b)
				return
			}
			g, err := gzip.NewReader(bytes.NewReader(b))
			if err == nil {
				_, _ = io.Copy(w, g)
			}
		}, []string{"GET"}},
		{"/forja/unirse/{cod}", func(w http.ResponseWriter, r *http.Request) {
			c := strings.TrimPrefix(r.URL.Path, "/forja/unirse/")
			if !salaOK.MatchString(c) {
				http.NotFound(w, r)
				return
			}
			m.pagina(w, 200, "unirse.html", map[string]string{"cod": strings.ToUpper(c)})
		}, []string{"GET"}},
		{"/forja/arte/{f}", func(w http.ResponseWriter, r *http.Request) {
			n := strings.TrimPrefix(r.URL.Path, "/forja/arte/")
			b, err := paginas.ReadFile("web/" + n)
			if err != nil || strings.HasSuffix(n, ".html") || !fs.ValidPath(n) {
				http.NotFound(w, r)
				return
			}
			h := w.Header()
			h.Set("Content-Type", map[string]string{".jpg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}[path.Ext(n)])
			h.Set("X-Content-Type-Options", "nosniff")
			h.Set("Cache-Control", "public, max-age=86400")
			_, _ = w.Write(b)
		}, []string{"GET"}},
		{"/forja/privacidad", func(w http.ResponseWriter, r *http.Request) { m.pagina(w, 200, "privacidad.html", nil) }, []string{"GET"}},
		{"/forja/borrar", m.webBorrar, []string{"GET", "POST"}},
		{"/forja/panel", func(w http.ResponseWriter, r *http.Request) {
			if m.cfg.Clave == "" {
				http.Error(w, "El panel está desactivado: falta FORJA_ADMIN_CLAVE", http.StatusNotFound)
				return
			}
			m.pagina(w, 200, "panel.html", nil)
		}, []string{"GET"}},
		{"/forja/adm", m.webAdm, []string{"POST"}},
	} {
		if err := pon(x.ruta, x.f, x.metodos...); err != nil {
			return err
		}
	}
	return nil
}

// estado es lo que el juego consulta antes de iniciar sesión.
func (m *Modulo) estado() map[string]any {
	c := m.A.Carga()
	min := ""
	if s := m.minima.Load(); s != nil {
		min = *s
	}
	o := map[string]any{"juego": "forja-del-eclipse", "srv": m.servidor(), "min": min, "hash": m.C.Hash, "t": time.Now().Unix(), "jugando": c.Jugando, "archivos": m.archivos}
	if x := m.enMantenimiento(); x != nil {
		o["mant"] = x
	}
	return o
}

var (
	huellaOK = regexp.MustCompile(`^[0-9a-f]{64}$`)
	azarOK   = regexp.MustCompile(`^[0-9a-f]{16,64}$`)
)

// conozco demuestra a un teléfono que su cuenta está en este servidor aunque la dirección sea nueva (se ha puesto un dominio o se
// ha mudado de máquina), para que no empiece de cero. El teléfono envía solo el resumen de su identificador, y la respuesta no se
// puede calcular sin saber el identificador entero. La dirección a la que se ha conectado entra en la cuenta y tiene que ser la
// nuestra: así un servidor ajeno no puede hacer de intermediario para que el teléfono confíe en él.
func (m *Modulo) conozco(w http.ResponseWriter, r *http.Request) {
	q := r.URL.Query()
	h, n, u := q.Get("h"), q.Get("n"), strings.ToLower(q.Get("u"))
	if !huellaOK.MatchString(h) || !azarOK.MatchString(n) || len(u) > 260 {
		escribe(w, 400, map[string]string{"e": "Petición no válida"})
		return
	}
	nada := map[string]string{}
	if !m.cabe("conozco@"+ipDe(r), 0.2, 12) || !(m.cfg.URL != "" && u == strings.ToLower(m.cfg.URL) || enCasa(u, r)) {
		escribe(w, 200, nada)
		return
	}
	var id string
	err := m.db.QueryRowContext(r.Context(), `select id from user_device where encode(sha256(convert_to(id, 'UTF8')), 'hex') = $1 limit 1`, h).Scan(&id)
	if err != nil {
		if !errors.Is(err, sql.ErrNoRows) {
			m.log.Error("conozco: %v", err)
		}
		escribe(w, 200, nada)
		return
	}
	p := sha256.Sum256([]byte(id + "|" + n + "|" + u))
	escribe(w, 200, map[string]string{"p": hex.EncodeToString(p[:])})
}

// enCasa dice si la petición llega por la red local y sin pasar por la puerta pública: ahí la dirección cambia con el router.
func enCasa(u string, r *http.Request) bool {
	x, err := url.Parse(u)
	if err != nil || x.Scheme != "http" || r.Header.Get("X-Forwarded-For") != "" {
		return false
	}
	de := net.ParseIP(ipDe(r))
	if de == nil || !de.IsPrivate() && !de.IsLoopback() {
		return false
	}
	h := x.Hostname()
	a := net.ParseIP(h)
	return h == "localhost" || strings.HasSuffix(h, ".local") || a != nil && (a.IsPrivate() || a.IsLoopback())
}

// webBorrar permite eliminar una cuenta desde el navegador con el nombre y el código de recuperación.
func (m *Modulo) webBorrar(w http.ResponseWriter, r *http.Request) {
	if r.Method == http.MethodGet {
		m.pagina(w, 200, "borrar.html", map[string]string{"aviso": ""})
		return
	}
	r.Body = http.MaxBytesReader(w, r.Body, 4096)
	ctx, c := context.WithTimeout(context.WithoutCancel(r.Context()), 30*time.Second)
	defer c()
	uid, err := m.J.VerificaCodigo(ctx, r.PostFormValue("nick"), "codigo", r.PostFormValue("cod"), ipDe(r))
	if err == nil {
		err = m.borra(ctx, uid)
	}
	if err != nil {
		t, ok := juego.EsDeJuego(err)
		if !ok {
			m.log.Error("borrado web: %v", err)
			t = "El servidor ha tenido un problema. Inténtalo de nuevo más tarde"
		}
		m.pagina(w, 400, "borrar.html", map[string]string{"aviso": t})
		return
	}
	m.log.Info("cuenta %s borrada desde la web", uid)
	m.pagina(w, 200, "borrar.html", map[string]string{"aviso": "Tu cuenta y todos sus datos se han eliminado"})
}

// ---- Administración ----

func (m *Modulo) webAdm(w http.ResponseWriter, r *http.Request) {
	ip := ipDe(r)
	if m.cfg.Clave == "" {
		escribe(w, 404, map[string]string{"e": "El panel está desactivado"})
		return
	}
	if n, err := m.J.Veces(r.Context(), "adm@"+ip, 15*time.Minute); err != nil || n >= 10 {
		escribe(w, 429, map[string]string{"e": "Demasiados intentos fallidos. Espera quince minutos"})
		return
	}
	if subtle.ConstantTimeCompare([]byte(r.Header.Get("X-Clave")), []byte(m.cfg.Clave)) != 1 {
		_ = m.J.Anota(r.Context(), "adm@"+ip)
		escribe(w, 403, map[string]string{"e": "Contraseña incorrecta"})
		return
	}
	var o Orden
	if err := json.NewDecoder(http.MaxBytesReader(w, r.Body, 64<<10)).Decode(&o); err != nil {
		escribe(w, 400, map[string]string{"e": "Petición no válida"})
		return
	}
	ctx, c := context.WithTimeout(context.WithoutCancel(r.Context()), 60*time.Second)
	defer c()
	v, err := m.administra(ctx, "panel@"+ip, &o)
	if err != nil {
		t, ok := juego.EsDeJuego(err)
		if !ok {
			m.log.Error("panel %s: %v", o.Que, err)
			t = err.Error()
		}
		escribe(w, 400, map[string]string{"e": t})
		return
	}
	escribe(w, 200, map[string]any{"r": v})
}
