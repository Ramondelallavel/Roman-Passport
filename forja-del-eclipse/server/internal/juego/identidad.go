package juego

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"crypto/subtle"
	"database/sql"
	"encoding/json"
	"math/big"
	"strings"
	"time"

	"forja/internal/rpg"
)

// Sin letras ni cifras que se confundan al copiarlas a mano.
const alfabeto = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"

func aleatorio(n int, abc string) (string, error) {
	b := make([]byte, n)
	for i := range b {
		k, err := rand.Int(rand.Reader, big.NewInt(int64(len(abc))))
		if err != nil {
			return "", err
		}
		b[i] = abc[k.Int64()]
	}
	return string(b), nil
}

func limpiaCodigo(s string) string {
	return strings.Map(func(r rune) rune {
		if r >= 'a' && r <= 'z' {
			r -= 32
		}
		if (r >= 'A' && r <= 'Z') || (r >= '0' && r <= '9') {
			return r
		}
		return -1
	}, s)
}

func sello(sal []byte, cod string) []byte {
	h := sha256.Sum256(append(append([]byte{}, sal...), cod...))
	for i := 0; i < 20000; i++ { // encarece las pruebas masivas si alguien robara la base de datos
		h = sha256.Sum256(append(h[:], sal...))
	}
	return h[:]
}

func (j *Juego) guardaCodigo(ctx context.Context, uid, tipo, cod string, dura time.Duration) error {
	sal := make([]byte, 16)
	if _, err := rand.Read(sal); err != nil {
		return err
	}
	var cad any
	if dura > 0 {
		cad = j.Ahora().Add(dura)
	}
	_, err := j.DB.ExecContext(ctx, `INSERT INTO fe_recovery (uid, tipo, sal, hash, caduca) VALUES ($1, $2, $3, $4, $5) ON CONFLICT (uid, tipo) DO UPDATE SET sal = EXCLUDED.sal, hash = EXCLUDED.hash, at = now(), caduca = EXCLUDED.caduca`,
		uid, tipo, sal, sello(sal, cod), cad)
	return err
}

// CreaCodigo genera un código de recuperación nuevo (el anterior deja de valer).
func (j *Juego) CreaCodigo(ctx context.Context, uid string) (string, error) {
	c, err := aleatorio(20, alfabeto)
	if err != nil {
		return "", err
	}
	if err = j.guardaCodigo(ctx, uid, "codigo", c, 0); err != nil {
		return "", err
	}
	return c[:5] + "-" + c[5:10] + "-" + c[10:15] + "-" + c[15:], nil
}

// CreaPin genera un código corto y temporal para restablecer la contraseña por correo electrónico.
func (j *Juego) CreaPin(ctx context.Context, uid string) (string, error) {
	c, err := aleatorio(8, "0123456789")
	if err != nil {
		return "", err
	}
	return c, j.guardaCodigo(ctx, uid, "correo", c, 20*time.Minute)
}

// TieneCodigo indica cuándo se creó el código de recuperación vigente.
func (j *Juego) TieneCodigo(ctx context.Context, uid string) (int64, error) {
	var at int64
	err := j.DB.QueryRowContext(ctx, `SELECT extract(epoch FROM at)::bigint FROM fe_recovery WHERE uid = $1 AND tipo = 'codigo'`, uid).Scan(&at)
	if err == sql.ErrNoRows {
		return 0, nil
	}
	return at, err
}

// Veces cuenta cuántas veces se ha repetido una acción sensible en una ventana de tiempo (dos días como máximo).
func (j *Juego) Veces(ctx context.Context, k string, ventana time.Duration) (n int, err error) {
	err = j.DB.QueryRowContext(ctx, `SELECT count(*) FROM fe_intento WHERE k = $1 AND at > now() - make_interval(secs => $2)`, k, ventana.Seconds()).Scan(&n)
	return
}

// Anota registra una acción sensible.
func (j *Juego) Anota(ctx context.Context, k string) error {
	_, err := j.DB.ExecContext(ctx, `INSERT INTO fe_intento (k) VALUES ($1)`, k)
	return err
}

// Intento registra una acción sensible y falla si se ha repetido demasiado.
func (j *Juego) Intento(ctx context.Context, k string, tope int, ventana time.Duration) error {
	n, err := j.Veces(ctx, k, ventana)
	if err != nil {
		return err
	}
	if n >= tope {
		return no("Demasiados intentos. Espera un rato y vuelve a probar")
	}
	return j.Anota(ctx, k)
}

// VerificaCodigo comprueba un código y lo invalida si es correcto. Devuelve la cuenta a la que pertenece.
func (j *Juego) VerificaCodigo(ctx context.Context, nick, tipo, cod, origen string) (string, error) {
	nick = strings.ToLower(strings.TrimSpace(nick))
	if err := j.Intento(ctx, "rec:"+nick, 8, time.Hour); err != nil {
		return "", err
	}
	if origen != "" {
		if err := j.Intento(ctx, "rec@"+origen, 25, time.Hour); err != nil {
			return "", err
		}
	}
	mal := no("El nombre o el código no son correctos")
	var uid string
	var sal, hash []byte
	var cad sql.NullTime
	err := j.DB.QueryRowContext(ctx, `SELECT a.uid, r.sal, r.hash, r.caduca FROM fe_account a JOIN fe_recovery r ON r.uid = a.uid AND r.tipo = $2 WHERE lower(a.nick) = $1`, nick, tipo).Scan(&uid, &sal, &hash, &cad)
	if err == sql.ErrNoRows {
		return "", mal
	}
	if err != nil {
		return "", err
	}
	if subtle.ConstantTimeCompare(sello(sal, limpiaCodigo(cod)), hash) != 1 || (cad.Valid && cad.Time.Before(j.Ahora())) {
		return "", mal
	}
	r, err := j.DB.ExecContext(ctx, `DELETE FROM fe_recovery WHERE uid = $1 AND tipo = $2 AND hash = $3`, uid, tipo, hash)
	if err != nil {
		return "", err
	}
	if n, _ := r.RowsAffected(); n != 1 { // dos usos a la vez: solo vale uno
		return "", mal
	}
	return uid, nil
}

// ---- Perfiles públicos ----

// PerfilHeroe es un héroe visto por otros jugadores.
type PerfilHeroe struct {
	Nombre string          `json:"n"`
	Clase  string          `json:"c"`
	Lvl    int             `json:"l"`
	Prest  int             `json:"p"`
	Pod    int             `json:"pw"`
	Titulo string          `json:"t"`
	Look   json.RawMessage `json:"look"`
	It     []*ItemVista    `json:"it"`
}

// Perfil es la ficha pública de una cuenta.
type Perfil struct {
	UID    string            `json:"uid"`
	Nick   string            `json:"nick"`
	Creada int64             `json:"creada"`
	Vista  int64             `json:"vista"`
	Gremio string            `json:"gremio"`
	Sigla  string            `json:"sigla"`
	Heroe  *PerfilHeroe      `json:"heroe"`
	Est    map[string]int64  `json:"est"`
	Pvp    map[string]*PvpSt `json:"pvp"`
	Logros int               `json:"logros"`
	Rec    map[string]int64  `json:"rec"`
}

// Perfil devuelve la ficha pública de un jugador por identificador o por nombre.
func (j *Juego) Perfil(ctx context.Context, uid, nick string) (*Perfil, error) {
	if uid != "" && !uuidOK.MatchString(uid) {
		return nil, no("Jugador no válido")
	}
	p := &Perfil{Est: map[string]int64{}}
	var doc []byte
	var g, s sql.NullString
	err := j.DB.QueryRowContext(ctx, `SELECT a.uid, a.nick, extract(epoch FROM a.creada)::bigint, extract(epoch FROM a.vista)::bigint, a.doc, g.nombre, g.sigla FROM fe_account a LEFT JOIN fe_guild_member m ON m.uid = a.uid LEFT JOIN fe_guild g ON g.id = m.guild
		WHERE ($1 <> '' AND a.uid::text = $1) OR ($1 = '' AND lower(a.nick) = lower($2))`, uid, strings.TrimSpace(nick)).Scan(&p.UID, &p.Nick, &p.Creada, &p.Vista, &doc, &g, &s)
	if err != nil {
		return nil, falta(err, "Ese jugador no existe")
	}
	p.Gremio, p.Sigla = g.String, s.String
	d, err := leeDoc(doc)
	if err != nil {
		return nil, err
	}
	for _, k := range []string{"kills", "bosses", "dungeons", "worldbosses", "pvp_wins", "max:fosa", "max:oleada", "coops", "segundos", "rar:6", "max:golpe", "secretreg", "max:nivel", "max:prestigio"} {
		p.Est[k] = d.St[k]
	}
	for _, v := range d.Log {
		if v > 0 {
			p.Logros++
		}
	}
	p.Pvp, p.Rec = d.Pvp, d.Rec
	ch, err := leeHeroe(j.DB.QueryRowContext(ctx, `SELECT `+colsHeroe+` FROM fe_char WHERE id = $1 AND uid = $2 AND borrado IS NULL`, d.Sel, p.UID))
	if err == sql.ErrNoRows {
		return p, nil
	}
	if err != nil {
		return nil, err
	}
	var its []*rpg.Item
	if err = consulta(ctx, j.DB, `SELECT `+colsItem+` FROM fe_item WHERE uid = $1 AND char_id = $2`, func(r *sql.Rows) error {
		it, err := leeItem(r)
		its = append(its, it)
		return err
	}, p.UID, ch.ID); err != nil {
		return nil, err
	}
	h := &PerfilHeroe{Nombre: ch.Name, Clase: ch.Class, Lvl: ch.Lvl, Prest: ch.Prest, Titulo: ch.Title, Look: rpg.LookJSON(j.C, ch, its)}
	h.Pod = ch.Lvl * 8
	for _, it := range its {
		h.Pod += it.Power(j.C)
		h.It = append(h.It, j.Vista(it))
	}
	p.Heroe = h
	return p, nil
}

// Muda indica si una cuenta tiene prohibido escribir en los chats.
func (j *Juego) Muda(ctx context.Context, uid string) (bool, error) {
	var t sql.NullTime
	err := j.DB.QueryRowContext(ctx, `SELECT muda FROM fe_account WHERE uid = $1`, uid).Scan(&t)
	if err == sql.ErrNoRows {
		return false, nil
	}
	return t.Valid && t.Time.After(j.Ahora()), err
}

// EsMiembro indica si una cuenta pertenece a un gremio.
func (j *Juego) EsMiembro(ctx context.Context, uid, gid string) (bool, error) {
	n := 0
	if !uuidOK.MatchString(gid) {
		return false, nil
	}
	err := j.DB.QueryRowContext(ctx, `SELECT count(*) FROM fe_guild_member WHERE uid = $1 AND guild = $2`, uid, gid).Scan(&n)
	return n > 0, err
}

// Corta anula todas las sesiones de una cuenta iniciadas antes de t (segundos).
func (j *Juego) Corta(ctx context.Context, uid string, t int64) error {
	_, err := j.DB.ExecContext(ctx, `UPDATE fe_account SET corte = GREATEST(corte, $2) WHERE uid = $1`, uid, t)
	return err
}

// Vigente indica si una sesión iniciada en el segundo t sigue valiendo.
func (j *Juego) Vigente(ctx context.Context, uid string, t int64) (bool, error) {
	var c int64
	err := j.DB.QueryRowContext(ctx, `SELECT corte FROM fe_account WHERE uid = $1`, uid).Scan(&c)
	if err == sql.ErrNoRows {
		return true, nil // identidad sin cuenta todavía
	}
	return t >= c, err
}

// Cortadas devuelve las cuentas cuyas sesiones se anularon después de t.
func (j *Juego) Cortadas(ctx context.Context, t int64) ([]string, error) {
	r, err := j.DB.QueryContext(ctx, `SELECT uid::text FROM fe_account WHERE corte > $1`, t)
	if err != nil {
		return nil, err
	}
	defer r.Close()
	var l []string
	for r.Next() {
		var s string
		if err = r.Scan(&s); err != nil {
			return nil, err
		}
		l = append(l, s)
	}
	return l, r.Err()
}
