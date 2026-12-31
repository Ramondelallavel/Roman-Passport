package nakama

import (
	"context"
	"database/sql"
	"encoding/base64"
	"encoding/json"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"time"

	"github.com/heroiclabs/nakama-common/api"
	"github.com/heroiclabs/nakama-common/runtime"
	"google.golang.org/protobuf/types/known/wrapperspb"

	"forja/internal/juego"
)

// La identidad de cada instalación es una clave aleatoria que genera el juego la primera vez (nunca un dato del
// teléfono). A esa cuenta se le puede añadir correo y contraseña, y un código de recuperación para volver a
// entrar desde otro teléfono aunque no se tenga correo.

var claveOK = regexp.MustCompile(`^[A-Za-z0-9_-]{32,64}$`)

func compara(a, b string) int {
	x, y := strings.Split(a, "."), strings.Split(b, ".")
	for i := 0; i < max(len(x), len(y)); i++ {
		n, m := 0, 0
		if i < len(x) {
			n, _ = strconv.Atoi(x[i])
		}
		if i < len(y) {
			m, _ = strconv.Atoi(y[i])
		}
		if n != m {
			return n - m
		}
	}
	return 0
}

// puerta decide si un cliente puede iniciar sesión: servidor abierto y versión compatible.
func (m *Modulo) puerta(vars map[string]string) error {
	if x := m.enMantenimiento(); x != nil {
		t := x.Texto
		if t == "" {
			t = "El servidor está en mantenimiento. Vuelve en unos minutos"
		}
		return runtime.NewError("MANTENIMIENTO|"+t, 14)
	}
	min := ""
	if s := m.minima.Load(); s != nil {
		min = *s
	}
	if vars["p"] != strconv.Itoa(Protocolo) || min != "" && compara(vars["v"], min) < 0 {
		return runtime.NewError("ACTUALIZA|Hay una versión nueva del juego. Actualízala para seguir jugando", 9)
	}
	return nil
}

func (m *Modulo) registraCuentas(ini runtime.Initializer) error {
	if err := ini.RegisterBeforeAuthenticateDevice(func(ctx context.Context, _ runtime.Logger, _ *sql.DB, _ runtime.NakamaModule, in *api.AuthenticateDeviceRequest) (*api.AuthenticateDeviceRequest, error) {
		if in.Account == nil || !claveOK.MatchString(in.Account.Id) {
			return nil, runtime.NewError("Identificador no válido", 3)
		}
		if err := m.puerta(in.Account.Vars); err != nil {
			return nil, err
		}
		in.Username = "" // el nombre se elige dentro del juego, con sus propias reglas
		n := 0
		if err := m.db.QueryRowContext(ctx, `SELECT count(*) FROM user_device WHERE id = $1`, in.Account.Id).Scan(&n); err != nil {
			m.log.Error("dispositivo: %v", err)
			return nil, runtime.NewError("El servidor ha tenido un problema. Inténtalo de nuevo", 13)
		}
		if n == 0 && (in.Create == nil || in.Create.Value) {
			if err := m.J.Intento(ctx, "alta@"+valor(ctx, runtime.RUNTIME_CTX_CLIENT_IP), m.cfg.Altas, time.Hour); err != nil {
				t, ok := juego.EsDeJuego(err)
				if !ok {
					m.log.Error("alta: %v", err)
					t = "El servidor ha tenido un problema. Inténtalo de nuevo"
				}
				return nil, runtime.NewError(t, 8)
			}
		}
		return in, nil
	}); err != nil {
		return err
	}
	if err := ini.RegisterBeforeAuthenticateEmail(func(ctx context.Context, _ runtime.Logger, _ *sql.DB, _ runtime.NakamaModule, in *api.AuthenticateEmailRequest) (*api.AuthenticateEmailRequest, error) {
		if in.Account == nil || in.Account.Email == "" {
			return nil, runtime.NewError("Escribe tu correo electrónico", 3)
		}
		if err := m.puerta(in.Account.Vars); err != nil {
			return nil, err
		}
		in.Account.Email = strings.ToLower(strings.TrimSpace(in.Account.Email))
		in.Username = ""
		in.Create = wrapperspb.Bool(false)
		return in, nil
	}); err != nil {
		return err
	}
	if err := ini.RegisterBeforeSessionRefresh(func(ctx context.Context, _ runtime.Logger, _ *sql.DB, _ runtime.NakamaModule, in *api.SessionRefreshRequest) (*api.SessionRefreshRequest, error) {
		if err := m.puerta(in.Vars); err != nil {
			return nil, err
		}
		if uid, t := testigo(in.Token); uid != "" { // la firma la comprueba Nakama a continuación
			ok, err := m.J.Vigente(ctx, uid, t)
			if err != nil {
				m.log.Error("renovación de sesión: %v", err)
				return nil, runtime.NewError("El servidor ha tenido un problema. Inténtalo de nuevo", 13)
			}
			if !ok {
				return nil, runtime.NewError("La sesión se ha cerrado desde otro dispositivo. Vuelve a entrar", 16)
			}
		}
		return in, nil
	}); err != nil {
		return err
	}
	return ini.RegisterEventSessionEnd(func(ctx context.Context, _ runtime.Logger, _ *api.Event) {
		uid := valor(ctx, runtime.RUNTIME_CTX_USER_ID)
		time.AfterFunc(10*time.Second, func() { // si no ha vuelto, deja de buscar rival
			if uid != "" && !m.conectado(uid) {
				m.A.DejaCola(uid)
			}
		})
	})
}

// testigo lee la cuenta y el momento de emisión de un testigo de sesión, sin comprobar su firma.
func testigo(s string) (string, int64) {
	p := strings.Split(s, ".")
	if len(p) != 3 {
		return "", 0
	}
	b, err := base64.RawURLEncoding.DecodeString(p[1])
	if err != nil {
		return "", 0
	}
	var x struct {
		UID string `json:"uid"`
		T   int64  `json:"iat"`
	}
	if json.Unmarshal(b, &x) != nil || !esUID(x.UID) {
		return "", 0
	}
	return x.UID, x.T
}

// anula cierra las sesiones de una cuenta y deja sin valor todos sus testigos. Nakama solo recuerda las sesiones
// anuladas mientras está encendido, así que la fecha de corte se guarda además en la base de datos.
func (m *Modulo) anula(ctx context.Context, uid string) error {
	t := time.Now().Unix() + 1
	if err := m.J.Corta(ctx, uid, t); err != nil {
		return err
	}
	time.Sleep(time.Until(time.Unix(t, 0))) // los testigos llevan la hora en segundos: los siguientes ya son posteriores
	m.desconecta(ctx, uid)
	return nil
}

// repasaCortes vuelve a anular, tras un reinicio, los testigos de sesión que aún no habrían caducado solos.
func (m *Modulo) repasaCortes(ctx context.Context, ini runtime.Initializer) error {
	c, err := ini.GetConfig()
	if err != nil {
		return err
	}
	l, err := m.J.Cortadas(ctx, time.Now().Unix()-c.GetSession().GetTokenExpirySec())
	if err != nil {
		return err
	}
	for _, uid := range l {
		if err = m.nk.SessionLogout(uid, "", ""); err != nil {
			return err
		}
	}
	return nil
}

// conectado indica si una cuenta tiene una conexión abierta.
// EnLinea dice si la cuenta tiene una conexión abierta.
func (m *Modulo) EnLinea(uid string) bool { return m.conectado(uid) }

func (m *Modulo) conectado(uid string) bool {
	n, err := m.nk.StreamCount(0, uid, "", "")
	return err == nil && n > 0
}

func alta(c *llamada) (any, error) {
	var p struct {
		Nick string `json:"nick"`
	}
	if err := c.lee(&p); err != nil {
		return nil, err
	}
	p.Nick = strings.TrimSpace(p.Nick)
	if err := juego.NickValido(p.Nick); err != nil {
		return nil, err
	}
	if err := c.m.J.Alta(c.ctx, c.uid, p.Nick); err != nil {
		return nil, err
	}
	c.nombra(p.Nick)
	return entrar(c)
}

// nombra copia el nombre a la identidad de Nakama (solo sirve para reconocerla en su consola).
func (c *llamada) nombra(nick string) {
	if err := c.m.nk.AccountUpdateId(c.ctx, c.uid, nick, nil, nick, "", "", "", ""); err != nil {
		c.m.log.Warn("nombre de %s: %v", c.uid, err)
	}
}

func renombra(c *llamada) (any, error) {
	var p struct {
		Nick string `json:"nick"`
	}
	if err := c.lee(&p); err != nil {
		return nil, err
	}
	p.Nick = strings.TrimSpace(p.Nick)
	n, err := c.m.J.Veces(c.ctx, "nick:"+c.uid, 47*time.Hour)
	if err != nil {
		return nil, err
	}
	if n > 0 {
		return nil, no("Solo puedes cambiar de nombre una vez cada dos días")
	}
	if err = c.m.J.Renombra(c.ctx, c.uid, p.Nick); err != nil {
		return nil, err
	}
	if err = c.m.J.Anota(c.ctx, "nick:"+c.uid); err != nil {
		return nil, err
	}
	c.nombra(p.Nick)
	return map[string]string{"nick": p.Nick}, nil
}

// cuenta resume cómo está protegida la cuenta.
func cuenta(c *llamada) (any, error) {
	a, err := c.m.nk.AccountGetId(c.ctx, c.uid)
	if err != nil {
		return nil, err
	}
	t, err := c.m.J.TieneCodigo(c.ctx, c.uid)
	if err != nil {
		return nil, err
	}
	f, err := c.m.J.FichaDe(c.ctx, c.uid)
	if err != nil {
		return nil, err
	}
	o := map[string]any{"email": a.Email, "disp": len(a.Devices), "cod": t, "uid": c.uid}
	if f != nil {
		o["nick"] = f.Nick
	}
	return o, nil
}

func codigo(c *llamada) (any, error) {
	if f, err := c.m.J.FichaDe(c.ctx, c.uid); err != nil || f == nil {
		if err == nil {
			err = no("Crea antes tu cuenta")
		}
		return nil, err
	}
	if err := c.m.J.Intento(c.ctx, "cod:"+c.uid, 10, 24*time.Hour); err != nil {
		return nil, err
	}
	s, err := c.m.J.CreaCodigo(c.ctx, c.uid)
	return map[string]string{"cod": s}, err
}

var correoOK = regexp.MustCompile(`^[^@\s]{1,64}@[^@\s]+\.[^@\s.]{2,}$`)

func claveFuerte(p string) error {
	switch {
	case len([]rune(p)) < 8:
		return no("La contraseña debe tener al menos 8 caracteres")
	case len(p) > 72:
		return no("La contraseña es demasiado larga")
	}
	return nil
}

func (m *Modulo) ponCorreo(ctx context.Context, uid, email, pass string) error {
	err := m.nk.LinkEmail(ctx, uid, email, pass)
	if err != nil && strings.Contains(err.Error(), "already in use") {
		return no("Ese correo ya pertenece a otra cuenta")
	}
	return err
}

// vincula añade (o cambia) el correo y la contraseña de la cuenta.
func vincula(c *llamada) (any, error) {
	var p struct {
		Email string `json:"email"`
		Pass  string `json:"pass"`
	}
	if err := c.lee(&p); err != nil {
		return nil, err
	}
	p.Email = strings.ToLower(strings.TrimSpace(p.Email))
	if !correoOK.MatchString(p.Email) || len(p.Email) < 10 || len(p.Email) > 200 {
		return nil, no("Escribe un correo electrónico válido")
	}
	if err := claveFuerte(p.Pass); err != nil {
		return nil, err
	}
	if err := c.m.J.Intento(c.ctx, "correo:"+c.uid, 10, 24*time.Hour); err != nil {
		return nil, err
	}
	if err := c.m.ponCorreo(c.ctx, c.uid, p.Email, p.Pass); err != nil {
		return nil, err
	}
	return cuenta(c)
}

// recupera entrega a esta instalación una cuenta anterior a partir de su nombre y su código. La llama una
// identidad recién creada, sin progreso, que desaparece en el proceso.
func recupera(c *llamada) (any, error) {
	var p struct {
		Nick string `json:"nick"`
		Cod  string `json:"cod"`
		Tipo string `json:"tipo"` // codigo / correo
		Dev  string `json:"dev"`  // identificador de esta instalación
		Pass string `json:"pass"` // contraseña nueva (opcional)
	}
	if err := c.lee(&p); err != nil {
		return nil, err
	}
	if p.Tipo != "correo" {
		p.Tipo = "codigo"
	}
	if f, err := c.m.J.FichaDe(c.ctx, c.uid); err != nil {
		return nil, err
	} else if f != nil {
		return nil, no("Cierra antes la sesión de " + f.Nick)
	}
	yo, err := c.m.nk.AccountGetId(c.ctx, c.uid)
	if err != nil {
		return nil, err
	}
	if !slices.ContainsFunc(yo.Devices, func(d *api.AccountDevice) bool { return d.Id == p.Dev }) {
		return nil, no("Petición no válida")
	}
	if p.Pass != "" {
		if err = claveFuerte(p.Pass); err != nil {
			return nil, err
		}
	}
	uid, err := c.m.J.VerificaCodigo(c.ctx, p.Nick, p.Tipo, p.Cod, c.ip)
	if err != nil {
		return nil, err
	}
	a, err := c.m.nk.AccountGetId(c.ctx, uid)
	if err != nil {
		return nil, err
	}
	if p.Pass != "" && a.Email != "" {
		if err = c.m.ponCorreo(c.ctx, uid, a.Email, p.Pass); err != nil {
			return nil, err
		}
	}
	if err = c.m.nk.AccountDeleteId(c.ctx, c.uid, false); err != nil {
		return nil, err
	}
	if err = c.m.nk.LinkDevice(c.ctx, uid, p.Dev); err != nil {
		return nil, err
	}
	for _, d := range a.Devices { // quien recupera una cuenta suele haber perdido el teléfono: se cierra lo demás
		if err := c.m.nk.UnlinkDevice(c.ctx, uid, d.Id); err != nil {
			c.m.log.Warn("desvincular de %s: %v", uid, err)
		}
	}
	if err = c.m.anula(c.ctx, uid); err != nil {
		return nil, err
	}
	cod, err := c.m.J.CreaCodigo(c.ctx, uid) // el anterior ya no vale
	if err != nil {
		c.m.log.Error("código nuevo de %s: %v", uid, err)
	}
	c.m.log.Info("cuenta %s recuperada desde %s", uid, c.ip)
	return map[string]string{"cod": cod}, nil
}

const maxDispositivos = 6

// enlaza une esta instalación a la cuenta con la que se ha entrado por correo, para no volver a pedir la contraseña.
func enlaza(c *llamada) (any, error) {
	var p struct {
		Dev string `json:"dev"`
	}
	if err := c.lee(&p); err != nil {
		return nil, err
	}
	if !claveOK.MatchString(p.Dev) {
		return nil, no("Petición no válida")
	}
	a, err := c.m.nk.AccountGetId(c.ctx, c.uid)
	if err != nil {
		return nil, err
	}
	if slices.ContainsFunc(a.Devices, func(d *api.AccountDevice) bool { return d.Id == p.Dev }) {
		return nil, nil
	}
	if a.Email == "" { // solo quien ha entrado con su correo necesita enlazar
		return nil, no("Esta cuenta no tiene correo")
	}
	if err = c.m.J.Intento(c.ctx, "enlaza:"+c.uid, 10, 24*time.Hour); err != nil {
		return nil, err
	}
	if err = c.m.nk.LinkDevice(c.ctx, c.uid, p.Dev); err != nil {
		if strings.Contains(err.Error(), "already in use") {
			return nil, no("Esta instalación pertenece a otra cuenta")
		}
		return nil, err
	}
	for i := 0; i+maxDispositivos <= len(a.Devices); i++ { // las instalaciones más antiguas dejan sitio
		if err := c.m.nk.UnlinkDevice(c.ctx, c.uid, a.Devices[i].Id); err != nil {
			c.m.log.Warn("desvincular de %s: %v", c.uid, err)
		}
	}
	return nil, nil
}

// soloAqui cierra la sesión en todos los demás dispositivos. También corta la conexión que la pide, que vuelve a
// entrar sola con su identidad.
func soloAqui(c *llamada) (any, error) {
	var p struct {
		Dev string `json:"dev"`
	}
	if err := c.lee(&p); err != nil {
		return nil, err
	}
	a, err := c.m.nk.AccountGetId(c.ctx, c.uid)
	if err != nil {
		return nil, err
	}
	if !slices.ContainsFunc(a.Devices, func(d *api.AccountDevice) bool { return d.Id == p.Dev }) {
		return nil, no("Vuelve a entrar en tu cuenta antes de cerrar las demás sesiones")
	}
	if err = c.m.J.Intento(c.ctx, "solo:"+c.uid, 6, 24*time.Hour); err != nil {
		return nil, err
	}
	n := 0
	for _, d := range a.Devices {
		if d.Id == p.Dev {
			continue
		}
		if err := c.m.nk.UnlinkDevice(c.ctx, c.uid, d.Id); err != nil {
			return nil, err
		}
		n++
	}
	time.AfterFunc(400*time.Millisecond, func() { // después de responder
		ctx, f := context.WithTimeout(context.Background(), 15*time.Second)
		defer f()
		if err := c.m.anula(ctx, c.uid); err != nil {
			c.m.log.Error("cierre de las sesiones de %s: %v", c.uid, err)
		}
	})
	return map[string]int{"n": n}, nil
}

// desconecta cierra todas las sesiones de una cuenta.
func (m *Modulo) desconecta(ctx context.Context, uid string) {
	if err := m.nk.SessionLogout(uid, "", ""); err != nil {
		m.log.Warn("cierre de sesión de %s: %v", uid, err)
	}
	l, err := m.nk.StreamUserList(0, uid, "", "", true, true)
	if err != nil {
		m.log.Warn("conexiones de %s: %v", uid, err)
	}
	for _, p := range l {
		_ = m.nk.SessionDisconnect(ctx, p.GetSessionId())
	}
}

// pidePin envía un código temporal al correo de la cuenta.
func pidePin(c *llamada) (any, error) {
	var p struct {
		Nick  string `json:"nick"`
		Email string `json:"email"`
	}
	if err := c.lee(&p); err != nil {
		return nil, err
	}
	if !c.m.cfg.SMTP.Lista() {
		return nil, no("Este servidor no envía correos. Usa tu código de recuperación")
	}
	if err := c.m.J.Intento(c.ctx, "pin@"+c.ip, 10, time.Hour); err != nil {
		return nil, err
	}
	p.Nick, p.Email = strings.TrimSpace(p.Nick), strings.ToLower(strings.TrimSpace(p.Email))
	ok := map[string]string{"t": "Si los datos son correctos, recibirás un código en unos minutos"}
	uid, nick, err := c.m.J.Quien(c.ctx, p.Nick)
	if err != nil {
		if _, j := juego.EsDeJuego(err); j {
			return ok, nil // no se revela si la cuenta existe
		}
		return nil, err
	}
	a, err := c.m.nk.AccountGetId(c.ctx, uid)
	if err != nil || a.Email == "" || !strings.EqualFold(a.Email, p.Email) {
		return ok, err
	}
	if err = c.m.J.Intento(c.ctx, "pin:"+uid, 4, time.Hour); err != nil {
		return ok, nil
	}
	pin, err := c.m.J.CreaPin(c.ctx, uid)
	if err != nil {
		return nil, err
	}
	c.m.encola(uid, func() {
		if err := c.m.cfg.SMTP.Envia(a.Email, "Tu código de Forja del Eclipse", "Hola, "+nick+":\r\n\r\nTu código para recuperar la cuenta es "+pin+". Caduca en 20 minutos.\r\n\r\nSi no lo has pedido tú, ignora este mensaje: tu cuenta sigue a salvo.\r\n"); err != nil {
			c.m.log.Error("correo de recuperación: %v", err)
		}
	})
	return ok, nil
}

// borraCuenta elimina la cuenta y todos sus datos.
func borraCuenta(c *llamada) (any, error) {
	var p struct {
		Nick string `json:"nick"`
	}
	if err := c.lee(&p); err != nil {
		return nil, err
	}
	f, err := c.m.J.FichaDe(c.ctx, c.uid)
	if err != nil {
		return nil, err
	}
	if f == nil || !strings.EqualFold(strings.TrimSpace(p.Nick), f.Nick) {
		return nil, no("Escribe tu nombre exactamente para confirmar")
	}
	return nil, c.m.borra(c.ctx, c.uid)
}

func (m *Modulo) borra(ctx context.Context, uid string) error {
	m.A.DejaSala(uid)
	if err := m.A.Abandona(ctx, uid); err != nil {
		return err
	}
	if err := m.J.BorraCuenta(ctx, uid); err != nil {
		return err
	}
	return m.nk.AccountDeleteId(ctx, uid, false)
}
