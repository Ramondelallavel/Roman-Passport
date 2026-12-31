// Package juego contiene la lógica persistente del servidor: cuentas, héroes, inventario, economía, forja,
// misiones, logros, temporadas, gremios y correo. Toda operación se ejecuta en una transacción que bloquea la
// cuenta, de modo que dos peticiones simultáneas nunca duplican ni pierden nada.
package juego

import (
	"context"
	crand "crypto/rand"
	"database/sql"
	"encoding/binary"
	"encoding/json"
	"errors"
	"fmt"
	"math/rand"
	"strings"
	"sync/atomic"
	"time"

	"forja/internal/content"
	"forja/internal/rpg"
)

// Error es un fallo que se puede explicar al jugador.
type Error struct {
	Msg string
	Cod string // clase de fallo, cuando el cliente debe reaccionar de forma especial
}

// Clases de fallo que el cliente distingue.
const (
	SinCuenta  = "sin_cuenta" // aún no ha elegido nombre
	Suspendida = "suspendida"
	Ocupado    = "ocupado" // tiene una partida a medias
)

func (e *Error) Error() string { return e.Msg }

func no(f string, a ...any) error { return &Error{Msg: fmt.Sprintf(f, a...)} }

// Clase devuelve la clase de un fallo de juego ("" si no tiene).
func Clase(err error) string {
	var e *Error
	if errors.As(err, &e) {
		return e.Cod
	}
	return ""
}

// EsDeJuego distingue un aviso al jugador de un fallo interno.
func EsDeJuego(err error) (string, bool) {
	var e *Error
	if errors.As(err, &e) {
		return e.Msg, true
	}
	return "", false
}

// Exterior es lo que la lógica necesita del servidor que la aloja.
type Exterior interface {
	Avisa(uid string, cod int, asunto string, v any)
	Anuncia(asunto string, v any)
	Puntua(tabla, uid, nick string, puntos, sub int64, meta map[string]any)
	SaleDeGremio(uid, gremio string) // deja de tener acceso a su canal
	EnLinea(uid string) bool         // ¿está conectado ahora mismo?
}

type nulo struct{}

func (nulo) Avisa(string, int, string, any)                              {}
func (nulo) Anuncia(string, any)                                         {}
func (nulo) Puntua(string, string, string, int64, int64, map[string]any) {}
func (nulo) SaleDeGremio(string, string)                                 {}
func (nulo) EnLinea(string) bool                                         { return false }

// Códigos de aviso a los jugadores.
const (
	AvCorreo    = 1 // correo nuevo
	AvGremio    = 2 // cambio en el gremio
	AvInvita    = 3 // invitación a un gremio
	AvSala      = 4 // invitación a una sala
	AvSancion   = 5
	AvAnuncio   = 6  // anuncio general
	AvAncestral = 7  // alguien ha forjado un arma ancestral
	AvMundial   = 8  // aparece un jefe mundial
	AvPartida   = 9  // hay una partida lista a la que entrar
	AvCola      = 10 // la búsqueda de rival ha cambiado
	AvDatos     = 11 // cambios guardados al salir de una partida
)

// Juego reúne el contenido y la base de datos.
type Juego struct {
	C     *content.Content
	G     *rpg.Gen
	DB    *sql.DB
	Ext   Exterior
	Ahora func() time.Time
	Log   func(string, ...any)

	Repetidas atomic.Int64 // transacciones repetidas por choque con otra (deberían ser casi ninguna)
}

// Nuevo prepara la lógica sobre una base de datos ya migrada.
func Nuevo(ct *content.Content, db *sql.DB) *Juego {
	return &Juego{C: ct, G: rpg.NewGen(ct), DB: db, Ext: nulo{}, Ahora: time.Now, Log: func(string, ...any) {}}
}

// Azar crea un generador con semilla impredecible.
func Azar() *rand.Rand {
	var b [8]byte
	if _, err := crand.Read(b[:]); err != nil {
		return rand.New(rand.NewSource(time.Now().UnixNano()))
	}
	return rand.New(rand.NewSource(int64(binary.LittleEndian.Uint64(b[:]))))
}

// ItemVista es un objeto con sus valores calculados.
type ItemVista struct {
	*rpg.Item
	Pod int      `json:"pw"`
	Ven int64    `json:"sv"`
	Req int      `json:"rq"`
	Ln  [][4]any `json:"ln"`
}

// Vista calcula lo que el cliente muestra de un objeto.
func (j *Juego) Vista(it *rpg.Item) *ItemVista {
	v := &ItemVista{Item: it, Pod: it.Power(j.C), Ven: it.SellGold(j.C), Req: it.Req()}
	for _, l := range it.Lines(j.C) {
		v.Ln = append(v.Ln, [4]any{l.S.Name(), l.V, l.K, l.Q})
	}
	return v
}

// HeroeVista es un héroe con su hoja calculada.
type HeroeVista struct {
	*rpg.Char
	Pod int                `json:"pw,omitempty"` // sin valor = no ha cambiado (igual que «est»)
	Est map[string]float64 `json:"est,omitempty"`
	XPS int64              `json:"xps"` // experiencia necesaria para el siguiente nivel
	Pts int                `json:"pts"` // puntos de talento libres
}

// Aviso es un acontecimiento que merece mostrarse (nivel, logro, misión…).
type Aviso struct {
	K  string `json:"k"`
	ID string `json:"id,omitempty"`
	N  int64  `json:"n,omitempty"`
	T  string `json:"t,omitempty"`
}

// Ganado resume lo obtenido por una operación.
type Ganado struct {
	XP  int64            `json:"xp,omitempty"`
	Cur map[string]int64 `json:"cur,omitempty"`
	Mat map[string]int64 `json:"mat,omitempty"`
	It  []int64          `json:"it,omitempty"`
	Otr []string         `json:"otr,omitempty"` // títulos, auras, ampliaciones
	Cor int              `json:"cor,omitempty"` // objetos enviados al correo por falta de sitio
	Cof string           `json:"cof,omitempty"` // el mejor cofre abierto, para enseñarlo
}

// Sinc es la respuesta de toda operación: solo lo que ha cambiado, con su valor nuevo. Los cambios pueden llegar
// al cliente por varios caminos (respuesta, partida, aviso) y en desorden: V crece con cada operación de una cuenta
// y un valor solo se aplica si su número es mayor que el del último aplicado a esa misma moneda, objeto o sección.
type Sinc struct {
	V   int64                      `json:"v"`
	Cur map[string]int64           `json:"cur,omitempty"`
	Mat map[string]int64           `json:"mat,omitempty"`
	It  []*ItemVista               `json:"it,omitempty"`
	Del []int64                    `json:"del,omitempty"`
	Ch  []*HeroeVista              `json:"ch,omitempty"`
	Doc map[string]json.RawMessage `json:"doc,omitempty"`
	Av  []Aviso                    `json:"av,omitempty"`
	Gan *Ganado                    `json:"gan,omitempty"`
	Res any                        `json:"res,omitempty"`
	Hoj []int64                    `json:"-"` // héroes cuya hoja de combate ha cambiado
	Niv bool                       `json:"-"` // algún héroe ha subido de nivel
	T   int64                      `json:"t"`
}

// Tx es una operación en curso sobre una cuenta bloqueada.
type Tx struct {
	J      *Juego
	Ctx    context.Context
	UID    string
	Nick   string
	Now    time.Time
	D      *Doc
	Rng    *rand.Rand
	Motivo string
	Clave  string // agrupa los movimientos de una misma partida
	S      *Sinc

	tx       *sql.Tx
	antes    map[string]json.RawMessage
	cur      map[string]int64
	mat      map[string]int64
	dcur     map[string]int64
	dmat     map[string]int64
	its      map[int64]*rpg.Item
	tocaIt   map[int64]bool
	nuevoIt  map[int64]bool
	chs      map[int64]*rpg.Char
	tocaCh   map[int64]bool
	hoja     map[int64]bool
	bolsa    int // objetos en la bolsa (-1 = sin contar)
	bolsaIni int
	sobra    []*rpg.Item
	stat     map[string]bool // estadísticas tocadas (para los logros)
	post     []func()
	seguro   bool
	gremio   *miGremio
	gremioOK bool
	gpts     float64
	gh       []Hecho
	hondo    int
	muda     bool
}

type conSQLState interface{ SQLState() string }

func reintentable(err error) bool {
	var e conSQLState
	if errors.As(err, &e) {
		s := e.SQLState()
		return s == "40001" || s == "40P01"
	}
	return false
}

func duplicado(err error) bool {
	var e conSQLState
	return errors.As(err, &e) && e.SQLState() == "23505"
}

// DatoMalo indica que la base de datos ha rechazado un valor por su forma (un identificador que no lo es, un
// carácter nulo…): la petición era incorrecta, no ha fallado el servidor.
func DatoMalo(err error) bool {
	var e conSQLState
	return errors.As(err, &e) && strings.HasPrefix(e.SQLState(), "22")
}

// Op ejecuta f como una transacción sobre la cuenta uid. Si clave no está vacía y ya se usó, devuelve la
// respuesta original sin repetir la operación.
func (j *Juego) Op(ctx context.Context, uid, motivo, clave string, f func(*Tx) error) (*Sinc, error) {
	for n := 0; ; n++ {
		s, err := j.op(ctx, uid, motivo, clave, f)
		if err != nil && n < 4 && reintentable(err) && ctx.Err() == nil {
			j.Repetidas.Add(1)
			time.Sleep(time.Duration(5+rand.Intn(20*(n+1))) * time.Millisecond)
			continue
		}
		return s, err
	}
}

func (j *Juego) op(ctx context.Context, uid, motivo, clave string, f func(*Tx) error) (s *Sinc, err error) {
	if len(clave) > 64 {
		return nil, no("Petición no válida")
	}
	tx, err := j.DB.BeginTx(ctx, nil)
	if err != nil {
		return nil, err
	}
	hecho := false
	defer func() {
		if !hecho {
			_ = tx.Rollback()
		}
	}()
	t := &Tx{J: j, Ctx: ctx, UID: uid, Now: j.Ahora().UTC(), Rng: Azar(), Motivo: motivo, tx: tx, bolsa: -1,
		dcur: map[string]int64{}, dmat: map[string]int64{}, tocaIt: map[int64]bool{}, nuevoIt: map[int64]bool{}, tocaCh: map[int64]bool{}, hoja: map[int64]bool{}, stat: map[string]bool{}}
	t.S = &Sinc{T: t.Now.Unix()}
	var doc []byte
	var ban, muda sql.NullTime
	var mot string
	err = tx.QueryRowContext(ctx, `SELECT nick, doc, baneada, motivo, muda FROM fe_account WHERE uid = $1 FOR NO KEY UPDATE`, uid).Scan(&t.Nick, &doc, &ban, &mot, &muda)
	if err == sql.ErrNoRows {
		return nil, &Error{"La cuenta no existe", SinCuenta}
	}
	if err != nil {
		return nil, err
	}
	if ban.Valid && ban.Time.After(t.Now) {
		return nil, &Error{fmt.Sprintf("Cuenta suspendida hasta el %s: %s", ban.Time.Format("02/01/2006"), mot), Suspendida}
	}
	t.muda = muda.Valid && muda.Time.After(t.Now)
	if clave != "" {
		r, err := tx.ExecContext(ctx, `INSERT INTO fe_idem (uid, clave) VALUES ($1, $2) ON CONFLICT DO NOTHING`, uid, clave)
		if err != nil {
			return nil, err
		}
		if n, _ := r.RowsAffected(); n == 0 {
			var res sql.NullString
			if err = tx.QueryRowContext(ctx, `SELECT res FROM fe_idem WHERE uid = $1 AND clave = $2`, uid, clave).Scan(&res); err != nil {
				return nil, err
			}
			s := &Sinc{}
			if res.Valid {
				err = json.Unmarshal([]byte(res.String), s)
			}
			return s, err
		}
	}
	if t.D, err = leeDoc(doc); err != nil {
		return nil, fmt.Errorf("documento de %s: %w", uid, err)
	}
	t.antes = t.D.secciones()
	if err = t.renueva(); err != nil {
		return nil, err
	}
	if err = f(t); err != nil {
		return nil, err
	}
	if err = t.cierra(); err != nil {
		return nil, err
	}
	// con la cuenta bloqueada los números salen en el mismo orden en que se confirman los cambios
	if err = t.fila(`SELECT nextval('fe_cambio')`).Scan(&t.S.V); err != nil {
		return nil, err
	}
	if clave != "" {
		b, err := json.Marshal(t.S)
		if err != nil {
			return nil, err
		}
		if _, err = tx.ExecContext(ctx, `UPDATE fe_idem SET res = $3::jsonb WHERE uid = $1 AND clave = $2`, uid, clave, string(b)); err != nil {
			return nil, err
		}
	}
	if err = tx.Commit(); err != nil {
		return nil, err
	}
	hecho = true
	for _, p := range t.post {
		p()
	}
	return t.S, nil
}

// Tras programa un efecto para después de confirmar la transacción.
func (t *Tx) Tras(f func()) { t.post = append(t.post, f) }

func (t *Tx) aviso(k, id string, n int64, txt string) {
	t.S.Av = append(t.S.Av, Aviso{k, id, n, txt})
}

func (t *Tx) gan() *Ganado {
	if t.S.Gan == nil {
		t.S.Gan = &Ganado{}
	}
	return t.S.Gan
}

func (t *Tx) exec(q string, a ...any) (int64, error) {
	r, err := t.tx.ExecContext(t.Ctx, q, a...)
	if err != nil {
		return 0, err
	}
	n, err := r.RowsAffected()
	return n, err
}

func (t *Tx) fila(q string, a ...any) *sql.Row { return t.tx.QueryRowContext(t.Ctx, q, a...) }

func (t *Tx) filas(q string, f func(*sql.Rows) error, a ...any) error {
	return consulta(t.Ctx, t.tx, q, f, a...)
}

type lector interface {
	QueryContext(context.Context, string, ...any) (*sql.Rows, error)
}

func consulta(ctx context.Context, db lector, q string, f func(*sql.Rows) error, a ...any) error {
	r, err := db.QueryContext(ctx, q, a...)
	if err != nil {
		return err
	}
	defer r.Close()
	for r.Next() {
		if err = f(r); err != nil {
			return err
		}
	}
	return r.Err()
}

func js(v any) string {
	b, err := json.Marshal(v)
	if err != nil {
		panic(err)
	}
	return string(b)
}

// ---- Monedas y materiales ----

func (t *Tx) cargaSaldos() error {
	if t.cur != nil {
		return nil
	}
	cur, mat := map[string]int64{}, map[string]int64{}
	err := t.filas(`SELECT 0, cur, n FROM fe_currency WHERE uid = $1 UNION ALL SELECT 1, mat, n FROM fe_material WHERE uid = $1`, func(r *sql.Rows) error {
		var k int
		var id string
		var n int64
		if err := r.Scan(&k, &id, &n); err != nil {
			return err
		}
		if k == 0 {
			cur[id] = n
		} else {
			mat[id] = n
		}
		return nil
	}, t.UID)
	if err == nil {
		t.cur, t.mat = cur, mat
	}
	return err
}

// Tiene devuelve el saldo de una moneda.
func (t *Tx) Tiene(c string) (int64, error) {
	err := t.cargaSaldos()
	return t.cur[c], err
}

// TieneMat devuelve la cantidad de un material.
func (t *Tx) TieneMat(m string) (int64, error) {
	err := t.cargaSaldos()
	return t.mat[m], err
}

const topeMat = 9_999_999

// Da entrega moneda respetando el tope.
func (t *Tx) Da(c string, n int64) error {
	if n == 0 {
		return nil
	}
	d := t.J.C.CurBy[c]
	if d == nil || n < 0 {
		return fmt.Errorf("moneda %q × %d", c, n)
	}
	if err := t.cargaSaldos(); err != nil {
		return err
	}
	if n = min(n, d.Cap-t.cur[c]); n <= 0 {
		return nil
	}
	t.cur[c] += n
	t.dcur[c] += n
	g := t.gan()
	if g.Cur == nil {
		g.Cur = map[string]int64{}
	}
	g.Cur[c] += n
	if c == "oro" {
		return t.hecho(nil, Hecho{T: "stat", ID: "oro", N: n})
	}
	return nil
}

func (t *Tx) matOK(m string) bool {
	if t.J.C.MatBy[m] != nil {
		return true
	}
	g, _ := rpg.ParseGem(t.J.C, m)
	return g != nil
}

// DaMat entrega un material o una gema.
func (t *Tx) DaMat(m string, n int64) error {
	if n == 0 {
		return nil
	}
	if n < 0 || !t.matOK(m) {
		return fmt.Errorf("material %q × %d", m, n)
	}
	if err := t.cargaSaldos(); err != nil {
		return err
	}
	if n = min(n, topeMat-t.mat[m]); n <= 0 {
		return nil
	}
	t.mat[m] += n
	t.dmat[m] += n
	g := t.gan()
	if g.Mat == nil {
		g.Mat = map[string]int64{}
	}
	g.Mat[m] += n
	return nil
}

// Paga cobra un precio completo o no cobra nada.
func (t *Tx) Paga(c rpg.Cost, veces int64) error {
	if veces < 1 || veces > 9999 {
		return no("Cantidad no válida")
	}
	if err := t.cargaSaldos(); err != nil {
		return err
	}
	for _, k := range ordena(c.Cur) { // siempre se avisa de lo mismo
		n := c.Cur[k]
		if n < 0 || t.J.C.CurBy[k] == nil {
			return fmt.Errorf("precio %q × %d", k, n)
		}
		if f := n*veces - t.cur[k]; f > 0 {
			return no("Te falta %s: %d más", t.J.C.CurBy[k].Name, f)
		}
	}
	for _, k := range ordena(c.Mat) {
		n := c.Mat[k]
		if n < 0 || !t.matOK(k) {
			return fmt.Errorf("precio %q × %d", k, n)
		}
		if f := n*veces - t.mat[k]; f > 0 {
			return no("Te falta %s: %d más", t.J.nomMat(k), f)
		}
	}
	for k, n := range c.Cur {
		t.cur[k] -= n * veces
		t.dcur[k] -= n * veces
	}
	for k, n := range c.Mat {
		t.mat[k] -= n * veces
		t.dmat[k] -= n * veces
	}
	return nil
}

func (j *Juego) nomMat(k string) string {
	if m := j.C.MatBy[k]; m != nil {
		return m.Name
	}
	if g, q := rpg.ParseGem(j.C, k); g != nil {
		return g.Name + " " + concuerda(g.ID, j.C.GemQ[q])
	}
	return k
}

// concuerda pone en masculino la calidad de las gemas de nombre masculino: «Rubí Perfecto», «Esmeralda Perfecta».
func concuerda(gema, calidad string) string {
	if gema != "g_esmeralda" && gema != "g_amatista" && strings.HasSuffix(calidad, "a") {
		return strings.TrimSuffix(calidad, "a") + "o"
	}
	return calidad
}

// ---- Cierre ----

func (t *Tx) cierra() error {
	for n := 0; n < 3; n++ { // guardar el sobrante puede entregar materiales y estos, logros
		if err := t.cierraGremio(); err != nil {
			return err
		}
		if err := t.guardaSobra(); err != nil {
			return err
		}
	}
	if err := t.logros(); err != nil {
		return err
	}
	delta := map[string]int64{}
	for _, x := range []struct {
		tabla, col string
		d, v       map[string]int64
		out        *map[string]int64
	}{{"fe_currency", "cur", t.dcur, t.cur, &t.S.Cur}, {"fe_material", "mat", t.dmat, t.mat, &t.S.Mat}} {
		for k, d := range x.d {
			if d == 0 {
				continue
			}
			delta[k] = d
			var err error
			var n int64
			if d > 0 {
				n, err = t.exec(`INSERT INTO `+x.tabla+` (uid, `+x.col+`, n) VALUES ($1, $2, $3) ON CONFLICT (uid, `+x.col+`) DO UPDATE SET n = `+x.tabla+`.n + EXCLUDED.n`, t.UID, k, d)
			} else {
				n, err = t.exec(`UPDATE `+x.tabla+` SET n = n + $3 WHERE uid = $1 AND `+x.col+` = $2`, t.UID, k, d)
			}
			if err != nil {
				return err
			}
			if n != 1 {
				return fmt.Errorf("saldo %s de %s no actualizado", k, t.UID)
			}
			if *x.out == nil {
				*x.out = map[string]int64{}
			}
			(*x.out)[k] = x.v[k]
		}
	}
	if len(delta) > 0 {
		var err error
		if t.Clave != "" {
			_, err = t.exec(`INSERT INTO fe_ledger (uid, motivo, clave, delta) VALUES ($1, $2, $3, $4::jsonb) ON CONFLICT (uid, clave) WHERE clave IS NOT NULL DO UPDATE SET delta = fe_suma(fe_ledger.delta, EXCLUDED.delta), at = now()`,
				t.UID, t.Motivo, t.Clave, js(delta))
		} else {
			_, err = t.exec(`INSERT INTO fe_ledger (uid, motivo, delta) VALUES ($1, $2, $3::jsonb)`, t.UID, t.Motivo, js(delta))
		}
		if err != nil {
			return err
		}
	}
	for id := range t.tocaIt {
		it := t.its[id]
		if it == nil {
			continue
		}
		if !t.nuevoIt[id] {
			var ch, eq any
			if it.Eq != "" {
				ch, eq = it.Char, it.Eq
			}
			n, err := t.exec(`UPDATE fe_item SET char_id = $3, eq = $4, alijo = $5, bloq = $6, nuevo = $7, def = $8, rar = $9, data = $10::jsonb WHERE id = $1 AND uid = $2`,
				it.ID, t.UID, ch, eq, it.Stash, it.Lock, it.New, it.Def, it.Rar, datosItem(it))
			if err != nil {
				return err
			}
			if n != 1 {
				return fmt.Errorf("objeto %d de %s no actualizado", it.ID, t.UID)
			}
		}
		t.S.It = append(t.S.It, t.J.Vista(it))
	}
	for id := range t.tocaCh {
		ch := t.chs[id]
		if ch == nil {
			continue
		}
		n, err := t.exec(`UPDATE fe_char SET nombre = $3, clase = $4, lvl = $5, xp = $6, prest = $7, doc = $8::jsonb WHERE id = $1 AND uid = $2`, ch.ID, t.UID, ch.Name, ch.Class, ch.Lvl, ch.XP, ch.Prest, js(ch))
		if err != nil {
			return err
		}
		if n != 1 {
			return fmt.Errorf("héroe %d de %s no actualizado", id, t.UID)
		}
		v, err := t.vistaHeroe(ch, t.hoja[id])
		if err != nil {
			return err
		}
		t.S.Ch = append(t.S.Ch, v)
	}
	for id := range t.hoja {
		t.S.Hoj = append(t.S.Hoj, id)
	}
	des := t.D.secciones()
	for k := range t.antes {
		if _, ok := des[k]; !ok { // sección vaciada
			des[k] = json.RawMessage("null")
		}
	}
	for k, v := range des {
		if string(t.antes[k]) != string(v) {
			if t.S.Doc == nil {
				t.S.Doc = map[string]json.RawMessage{}
			}
			if k != "pie" { // la suerte acumulada no se enseña
				t.S.Doc[k] = v
			}
			t.seguro = true
		}
	}
	if t.seguro {
		if _, err := t.exec(`UPDATE fe_account SET doc = $2::jsonb, ver = ver + 1, vista = now() WHERE uid = $1`, t.UID, js(t.D)); err != nil {
			return err
		}
	}
	return nil
}
