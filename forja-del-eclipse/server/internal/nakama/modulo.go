// Package nakama une el juego con Nakama: cuentas y sesiones, partidas y salas, peticiones, amigos, chat,
// clasificaciones, avisos, administración y apagado ordenado. Toda la lógica vive en los paquetes juego y
// partida; aquí solo se traduce entre unos y otros.
package nakama

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"hash/fnv"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/heroiclabs/nakama-common/runtime"

	"forja/internal/content"
	"forja/internal/juego"
	"forja/internal/partida"
	"forja/internal/seguro"
)

// Version es la versión del servidor.
const Version = "1.0.0"

// Protocolo es la versión del protocolo entre cliente y servidor. Un cliente con otro número no puede jugar.
const Protocolo = 1

// Config son los ajustes que se leen de runtime.env.
type Config struct {
	Nombre   string // nombre visible del servidor
	URL      string // dirección pública (para los enlaces de invitación)
	Clave    string // contraseña del panel de administración (vacía = panel cerrado)
	Contacto string // correo que figura en la política de privacidad
	APK      string // enlace de descarga del juego
	SMTP     SMTP
	Altas    int // cuentas nuevas por dirección y hora
}

// Modulo es el servidor de juego cargado dentro de Nakama.
type Modulo struct {
	C   *content.Content
	J   *juego.Juego
	G   *juego.Guardador
	A   *partida.Anfitrion
	nk  runtime.NakamaModule
	db  *sql.DB
	log runtime.Logger
	cfg Config

	mu      sync.Mutex
	espera  map[string]partida.Alojado // partidas a punto de arrancar
	n       int64
	cubos   map[string]*cubo
	invita  map[string]time.Time
	noticia atomic.Pointer[Aviso]
	mant    atomic.Pointer[Mantenimiento]
	minima  atomic.Pointer[string]
	smtp    atomic.Pointer[SMTP]
	gremios struct {
		sync.Mutex
		at time.Time
		l  []juego.PuestoG
	}
	archivos []string // nombres de los datos del juego
	colas    [8]chan func()
	colaWG   sync.WaitGroup
	fin      chan struct{}
	nace     time.Time
}

// Aviso es la noticia que se muestra al entrar.
type Aviso struct {
	Titulo string `json:"titulo"`
	Texto  string `json:"texto"`
	At     int64  `json:"at"`
}

// Mantenimiento cierra la entrada de jugadores.
type Mantenimiento struct {
	On    bool   `json:"on"`
	Texto string `json:"texto"`
	Fin   int64  `json:"fin,omitempty"`
}

func leeConfig(ctx context.Context) Config {
	env, _ := ctx.Value(runtime.RUNTIME_CTX_ENV).(map[string]string)
	v := func(k, d string) string {
		if s := strings.TrimSpace(env[k]); s != "" {
			return s
		}
		return d
	}
	num := func(k string, d int) int {
		if n, err := strconv.Atoi(v(k, "")); err == nil {
			return n
		}
		return d
	}
	return Config{
		Nombre: v("FORJA_NOMBRE", "Ardehm"), URL: strings.TrimRight(v("FORJA_URL", ""), "/"), Clave: v("FORJA_ADMIN_CLAVE", ""),
		Contacto: v("FORJA_CONTACTO", ""), APK: v("FORJA_APK", ""), Altas: num("FORJA_ALTAS_HORA", 20),
		SMTP: SMTP{Host: v("FORJA_SMTP_HOST", ""), Puerto: num("FORJA_SMTP_PUERTO", 587), Usuario: v("FORJA_SMTP_USUARIO", ""), Clave: v("FORJA_SMTP_CLAVE", ""), De: v("FORJA_SMTP_DE", "")},
	}
}

// Arranca prepara la base de datos y registra todo en Nakama.
func Arranca(ctx context.Context, log runtime.Logger, db *sql.DB, nk runtime.NakamaModule, ini runtime.Initializer) error {
	t0 := time.Now()
	ct, err := content.Load()
	if err != nil {
		return fmt.Errorf("contenido: %w", err)
	}
	v, err := juego.Migra(ctx, db)
	if err != nil {
		return fmt.Errorf("base de datos: %w", err)
	}
	m := &Modulo{C: ct, J: juego.Nuevo(ct, db), nk: nk, db: db, log: log, cfg: leeConfig(ctx), espera: map[string]partida.Alojado{}, cubos: map[string]*cubo{}, invita: map[string]time.Time{}, fin: make(chan struct{}), nace: time.Now()}
	anota := func(f string, a ...any) { log.Warn(f, a...) }
	m.J.Log, m.J.Ext = anota, m
	seguro.Registra(func(f string, a ...any) { log.Error(f, a...) })
	m.G = juego.NuevoGuardador(m.J)
	m.A = partida.Nuevo(m.J, m.G, m)
	for i := range m.colas {
		m.colas[i] = make(chan func(), 2048)
		m.colaWG.Add(1)
		go m.reparte(m.colas[i])
	}
	if err = m.J.OlvidaTodas(ctx); err != nil {
		return err
	}
	if err = m.ajustes(ctx); err != nil {
		return err
	}
	if err = m.repasaCortes(ctx, ini); err != nil {
		return err
	}
	for _, f := range []func(runtime.Initializer) error{m.registraTablas, m.registraPartidas, m.registraCuentas, m.registraSocial, m.registraPeticiones, m.registraWeb, m.cierraLoDemas} {
		if err = f(ini); err != nil {
			return err
		}
	}
	if err = ini.RegisterShutdown(m.apaga); err != nil {
		return err
	}
	go m.reloj()
	log.Info("Forja del Eclipse %s: esquema %d, contenido %s, listo en %d ms", Version, v, ct.Hash, time.Since(t0).Milliseconds())
	return nil
}

// ajustes lee de la base de datos el mantenimiento, la noticia y la versión mínima.
func (m *Modulo) ajustes(ctx context.Context) error {
	x := &Mantenimiento{}
	if _, err := m.J.Ajuste(ctx, "mantenimiento", x); err != nil {
		return err
	}
	m.mant.Store(x)
	a := &Aviso{}
	if _, err := m.J.Ajuste(ctx, "noticia", a); err != nil {
		return err
	}
	m.noticia.Store(a)
	s := ""
	if _, err := m.J.Ajuste(ctx, "version_min", &s); err != nil {
		return err
	}
	m.minima.Store(&s)
	c := m.cfg.SMTP // lo guardado desde el panel manda sobre el archivo .env
	if _, err := m.J.Ajuste(ctx, "correo", &c); err != nil {
		return err
	}
	m.smtp.Store(&c)
	return nil
}

// correo son los datos con los que se envían los mensajes de recuperación.
func (m *Modulo) correo() SMTP {
	if x := m.smtp.Load(); x != nil {
		return *x
	}
	return m.cfg.SMTP
}

func (m *Modulo) enMantenimiento() *Mantenimiento {
	if x := m.mant.Load(); x != nil && x.On && (x.Fin == 0 || x.Fin > time.Now().Unix()) {
		return x
	}
	return nil
}

// reloj atiende las tareas periódicas hasta el apagado.
func (m *Modulo) reloj() {
	t := time.NewTicker(time.Second)
	defer t.Stop()
	var ocupado atomic.Bool
	for n := 1; ; n++ {
		select {
		case <-m.fin:
			return
		case <-t.C:
		}
		seguro.Corre("emparejamiento", m.A.Late)
		if n%20 != 0 || !ocupado.CompareAndSwap(false, true) {
			continue
		}
		k := n
		seguro.Va("tareas", func() {
			defer ocupado.Store(false)
			ctx, c := context.WithTimeout(context.Background(), 2*time.Minute)
			defer c()
			if err := m.J.Reloj(ctx); err != nil {
				m.log.Error("tareas periódicas: %v", err)
			}
			m.premiaTablas(ctx)
			if err := m.ajustes(ctx); err != nil {
				m.log.Error("ajustes: %v", err)
			}
			m.olvidaCubos()
			if k%3600 == 0 || k == 60 {
				m.limpia(ctx)
			}
			m.mide()
		})
	}
}

func (m *Modulo) mide() {
	c := m.A.Carga()
	m.nk.MetricsGaugeSet("forja_partidas", nil, float64(c.Partidas))
	m.nk.MetricsGaugeSet("forja_jugando", nil, float64(c.Jugando))
	m.nk.MetricsGaugeSet("forja_salas", nil, float64(c.Salas))
	m.nk.MetricsGaugeSet("forja_cola", nil, float64(c.Cola))
	m.nk.MetricsGaugeSet("forja_paso_ms", nil, c.Coste)
	m.nk.MetricsGaugeSet("forja_guardando", nil, float64(c.Guarda))
	m.nk.MetricsGaugeSet("forja_fallos", nil, float64(seguro.Fallos()))
}

// limpia borra mensajes y avisos antiguos y las identidades provisionales que nunca llegaron a jugar.
func (m *Modulo) limpia(ctx context.Context) {
	for _, q := range []string{
		`DELETE FROM message WHERE stream_mode = 2 AND stream_label = 'mundo' AND create_time < now() - interval '3 days'`,
		`DELETE FROM message WHERE create_time < now() - interval '30 days'`,
		`DELETE FROM notification WHERE create_time < now() - interval '7 days'`,
		`DELETE FROM leaderboard_record WHERE expiry_time > '1970-01-02' AND expiry_time < now() - interval '60 days'`,
	} {
		if _, err := m.db.ExecContext(ctx, q); err != nil {
			m.log.Error("limpieza: %v", err)
		}
	}
	r, err := m.db.QueryContext(ctx, `SELECT u.id::text FROM users u LEFT JOIN fe_account a ON a.uid = u.id WHERE a.uid IS NULL AND u.create_time < now() - interval '3 days' AND u.id <> '00000000-0000-0000-0000-000000000000' LIMIT 500`)
	if err != nil {
		m.log.Error("limpieza: %v", err)
		return
	}
	var l []string
	for r.Next() {
		var s string
		if r.Scan(&s) == nil {
			l = append(l, s)
		}
	}
	r.Close()
	for _, u := range l {
		if err := m.nk.AccountDeleteId(ctx, u, false); err != nil {
			m.log.Error("limpieza de %s: %v", u, err)
			return
		}
	}
}

// apaga guarda el progreso de todos antes de que Nakama se detenga.
func (m *Modulo) apaga(ctx context.Context, log runtime.Logger, _ *sql.DB, _ runtime.NakamaModule) {
	log.Info("Apagado: guardando el progreso de todos los jugadores")
	close(m.fin)
	tope := 25 * time.Second
	if d, ok := ctx.Deadline(); ok {
		tope = max(time.Second, time.Until(d)-time.Second)
	}
	if !m.A.Apaga(tope) {
		log.Error("Apagado: quedaban %d cuentas por guardar", m.G.Pendientes())
	}
	for i := range m.colas {
		f := make(chan struct{})
		m.colas[i] <- func() { close(f) }
		select {
		case <-f:
		case <-time.After(2 * time.Second):
		}
	}
	log.Info("Apagado: progreso a salvo")
}

// ---- Avisos (juego.Exterior) ----

func (m *Modulo) reparte(c chan func()) {
	defer m.colaWG.Done()
	for f := range c {
		seguro.Corre("aviso", f)
	}
}

// encola ejecuta f en segundo plano conservando el orden entre los trabajos de una misma clave.
func (m *Modulo) encola(k string, f func()) {
	h := fnv.New32a()
	h.Write([]byte(k))
	select {
	case m.colas[h.Sum32()%uint32(len(m.colas))] <- f:
	default: // cola saturada: mejor desordenado que perdido (los cambios de cuenta van numerados)
		seguro.Va("aviso", f)
	}
}

func contenido(v any) map[string]any {
	b, err := json.Marshal(v)
	if err != nil {
		return map[string]any{}
	}
	return map[string]any{"d": json.RawMessage(b)}
}

// Avisa manda un aviso inmediato a un jugador conectado.
func (m *Modulo) Avisa(uid string, cod int, asunto string, v any) {
	c := contenido(v)
	m.encola(uid, func() {
		ctx, f := context.WithTimeout(context.Background(), 10*time.Second)
		defer f()
		if err := m.nk.NotificationSend(ctx, uid, asunto, c, cod, "", false); err != nil {
			m.log.Warn("aviso %d a %s: %v", cod, uid, err)
		}
	})
}

// Anuncia avisa a todos los jugadores conectados.
func (m *Modulo) Anuncia(asunto string, v any) {
	cod := juego.AvAnuncio
	if x, ok := v.(map[string]any); ok {
		if k, ok := x["k"].(int); ok {
			cod = k
		}
	}
	c := contenido(v)
	m.encola("*", func() {
		ctx, f := context.WithTimeout(context.Background(), 10*time.Second)
		defer f()
		if err := m.nk.NotificationSendAll(ctx, asunto, c, cod, false); err != nil {
			m.log.Warn("anuncio %d: %v", cod, err)
		}
	})
}
