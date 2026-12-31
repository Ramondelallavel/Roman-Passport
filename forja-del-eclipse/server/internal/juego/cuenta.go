package juego

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"regexp"
	"sort"
	"strings"
	"unicode"
	"unicode/utf8"

	"forja/internal/content"
	"forja/internal/rpg"
)

// Doc es la parte de la cuenta que comparten todos sus héroes.
type Doc struct {
	St  map[string]int64           `json:"st"`  // contadores de toda la vida
	Bes map[string]int64           `json:"bes"` // bestiario: derrotas por criatura
	Set map[string]map[string]int8 `json:"set"` // colecciones: unicos, paginas, mundial, secreto
	Log map[string]int             `json:"log"` // logros: 1 conseguido, 2 cobrado
	Clr map[string]int             `json:"clr"` // dificultades superadas (bits) por mazmorra, jefe o arena
	Rec map[string]int64           `json:"rec"` // mejores marcas
	Des []string                   `json:"des"` // clases desbloqueadas
	Cos []string                   `json:"cos"` // auras
	Tit []string                   `json:"tit"` // títulos
	Est map[string]int             `json:"est"` // constelación
	Pie rpg.Pity                   `json:"pie"`
	Bol int                        `json:"bol"` // ampliaciones de la bolsa
	Ran int                        `json:"ran"` // ranuras de héroe adicionales
	Rei int                        `json:"rei"` // reinicios de talentos disponibles
	Dia Tareas                     `json:"dia"`
	Sem Tareas                     `json:"sem"`
	Tem TemporadaSt                `json:"tem"`
	Lim map[string]Limite          `json:"lim"` // compras con límite
	Rot *Rotacion                  `json:"rot"`
	Pvp map[string]*PvpSt          `json:"pvp"`
	Mem map[string]int64           `json:"mem"` // cofres, hogueras, lugares, secretos y accesos
	Tut map[string]int             `json:"tut"`
	Aut int                        `json:"aut"` // desguace automático: rarezas inferiores a este valor
	Sel int64                      `json:"sel"` // héroe elegido
	Ref *Refundido                 `json:"ref"`
}

// Limite cuenta las compras de un artículo en un periodo.
type Limite struct {
	P int64 `json:"p"` // día o semana
	N int   `json:"n"`
}

// PvpSt es la situación de una modalidad competitiva.
type PvpSt struct {
	R   int   `json:"r"`
	Max int   `json:"max"`
	W   int   `json:"w"`
	L   int   `json:"l"`
	Rac int   `json:"rac"`
	T   int64 `json:"t"` // temporada
}

func leeDoc(b []byte) (*Doc, error) {
	d := &Doc{}
	if len(b) > 0 {
		if err := json.Unmarshal(b, d); err != nil {
			return nil, err
		}
	}
	d.arregla()
	return d, nil
}

func (d *Doc) arregla() {
	ini := func(m *map[string]int64) {
		if *m == nil {
			*m = map[string]int64{}
		}
	}
	ini(&d.St)
	ini(&d.Bes)
	ini(&d.Rec)
	ini(&d.Mem)
	if d.Set == nil {
		d.Set = map[string]map[string]int8{}
	}
	for _, m := range []*map[string]int{&d.Log, &d.Clr, &d.Est, &d.Tut} {
		if *m == nil {
			*m = map[string]int{}
		}
	}
	if d.Lim == nil {
		d.Lim = map[string]Limite{}
	}
	if d.Pvp == nil {
		d.Pvp = map[string]*PvpSt{}
	}
}

func (d *Doc) secciones() map[string]json.RawMessage {
	b, err := json.Marshal(d)
	if err != nil {
		panic(err)
	}
	out := map[string]json.RawMessage{}
	if err = json.Unmarshal(b, &out); err != nil {
		panic(err)
	}
	return out
}

func tiene(l []string, s string) bool {
	for _, x := range l {
		if x == s {
			return true
		}
	}
	return false
}

// ---- Alta de cuentas ----

var nickOK = regexp.MustCompile(`^[\p{L}\p{N}_.\-]{3,16}$`)

// NickValido comprueba el formato de un nombre de cuenta.
func NickValido(n string) error {
	if !nickOK.MatchString(n) || utf8.RuneCountInString(n) > 16 {
		return no("El nombre debe tener entre 3 y 16 letras, números, puntos o guiones")
	}
	if Grosero(n) {
		return no("Ese nombre no está permitido")
	}
	return nil
}

func nombreHeroe(n string) (string, error) {
	n = strings.Join(strings.Fields(n), " ")
	k := utf8.RuneCountInString(n)
	if k < 2 || k > 14 {
		return "", no("El nombre del héroe debe tener entre 2 y 14 letras")
	}
	for _, r := range n {
		if !unicode.IsLetter(r) && r != ' ' && r != '\'' && r != '-' {
			return "", no("El nombre del héroe solo admite letras")
		}
	}
	if Grosero(n) {
		return "", no("Ese nombre no está permitido")
	}
	return n, nil
}

// Alta crea la ficha de una cuenta si aún no existe.
func (j *Juego) Alta(ctx context.Context, uid, nick string) error {
	d := &Doc{}
	d.arregla()
	for _, c := range j.C.ClassL {
		if len(c.Unlock) == 0 {
			d.Des = append(d.Des, c.ID)
		}
	}
	r, err := j.DB.ExecContext(ctx, `INSERT INTO fe_account (uid, nick, doc) VALUES ($1, $2, $3::jsonb) ON CONFLICT (uid) DO NOTHING`, uid, nick, js(d))
	if err != nil {
		if duplicado(err) {
			return no("Ese nombre ya está en uso")
		}
		return err
	}
	if n, _ := r.RowsAffected(); n == 0 {
		return nil
	}
	_, err = j.Op(ctx, uid, "alta", "", func(t *Tx) error {
		if err := t.Da("oro", 250); err != nil {
			return err
		}
		if err := t.Da("gemas", 50); err != nil {
			return err
		}
		return t.DaMat("piedra_forja", 10)
	})
	return err
}

// Renombra cambia el nombre de la cuenta (el servidor de identidad lo cambia a la vez).
func (j *Juego) Renombra(ctx context.Context, uid, nick string) error {
	if err := NickValido(nick); err != nil {
		return err
	}
	_, err := j.DB.ExecContext(ctx, `UPDATE fe_account SET nick = $2 WHERE uid = $1`, uid, nick)
	if duplicado(err) {
		return no("Ese nombre ya está en uso")
	}
	return err
}

// ---- Estado completo ----

// Estado es todo lo que el cliente necesita al conectarse.
type Estado struct {
	V      int64                      `json:"v"` // número del último cambio incluido (véase Sinc)
	UID    string                     `json:"uid"`
	Nick   string                     `json:"nick"`
	Cur    map[string]int64           `json:"cur"`
	Mat    map[string]int64           `json:"mat"`
	It     []*ItemVista               `json:"it"`
	Ch     []*HeroeVista              `json:"ch"`
	Doc    map[string]json.RawMessage `json:"doc"`
	Correo int                        `json:"correo"`
	Gremio *GremioVista               `json:"gremio"`
	Mundo  MundoVista                 `json:"mundo"`
	Activa *Activa                    `json:"activa,omitempty"`
}

// MundoVista son los datos comunes a todos los jugadores.
type MundoVista struct {
	T      int64      `json:"t"`
	Dia    int64      `json:"dia"` // fin del día
	Sem    int64      `json:"sem"` // fin de la semana
	TemN   int64      `json:"tem"`
	TemNom string     `json:"temnom"`
	TemFin int64      `json:"temfin"`
	Ev     []EventoSt `json:"ev"`
	Mun    Mundial    `json:"mun"`
	Af     []string   `json:"af"`
	Hash   string     `json:"hash"`
}

// EventoSt es un evento activo.
type EventoSt struct {
	ID  string `json:"id"`
	Fin int64  `json:"fin"`
}

// Mundo describe el calendario actual.
func (j *Juego) Mundo() MundoVista {
	t := j.Ahora().UTC()
	n, _, fin := j.Temporada(t)
	v := MundoVista{T: t.Unix(), Dia: FinDia(t), Sem: FinSemana(t), TemN: n, TemNom: j.NombreTemporada(n), TemFin: fin, Mun: j.JefeMundial(t), Af: j.AfijosEclipse(t), Hash: j.C.Hash, Ev: []EventoSt{}}
	ev, f := j.Eventos(t)
	for i, e := range ev {
		v.Ev = append(v.Ev, EventoSt{e.ID, f[i]})
	}
	return v
}

// Entra devuelve el estado completo de la cuenta.
func (j *Juego) Entra(ctx context.Context, uid string) (*Estado, error) {
	e := &Estado{UID: uid, Mundo: j.Mundo()}
	_, err := j.Op(ctx, uid, "entrar", "", func(t *Tx) error {
		e.Nick = t.Nick
		if err := t.cargaSaldos(); err != nil {
			return err
		}
		if _, err := t.todos(); err != nil {
			return err
		}
		chs, err := t.heroes()
		if err != nil {
			return err
		}
		if err = t.ordenaMisiones(); err != nil {
			return err
		}
		t.seguro = true
		for _, ch := range chs {
			v, err := t.vistaHeroe(ch, true)
			if err != nil {
				return err
			}
			e.Ch = append(e.Ch, v)
		}
		if err = t.fila(`SELECT count(*) FROM fe_mail WHERE uid = $1 AND NOT leido AND caduca > now()`, uid).Scan(&e.Correo); err != nil {
			return err
		}
		if e.Gremio, err = t.vistaGremio(); err != nil {
			return err
		}
		t.Tras(func() { // después de cerrar, con todo ya guardado
			e.V, e.Cur, e.Mat = t.S.V, t.cur, t.mat
			for _, it := range t.its {
				e.It = append(e.It, j.Vista(it))
			}
			sort.Slice(e.It, func(a, b int) bool { return e.It[a].ID < e.It[b].ID })
			e.Doc = t.D.secciones()
			delete(e.Doc, "pie")
		})
		return nil
	})
	if err != nil {
		return nil, err
	}
	if e.Activa, err = j.PartidaActiva(ctx, uid); err != nil {
		return nil, err
	}
	return e, nil
}

// ---- Contadores ----

func (t *Tx) suma(k string, n int64) {
	if n <= 0 {
		return
	}
	t.D.St[k] += n
	t.stat[k] = true
}

func (t *Tx) maximo(k string, v int64) bool {
	if v <= t.D.St[k] {
		return false
	}
	t.D.St[k] = v
	t.stat[k] = true
	return true
}

func (t *Tx) coleccion(k, id string) bool {
	m := t.D.Set[k]
	if m == nil {
		m = map[string]int8{}
		t.D.Set[k] = m
	}
	if m[id] != 0 {
		return false
	}
	m[id] = 1
	t.maximo("uniq:"+k, int64(len(m)))
	return true
}

// ---- Desbloqueo de clases ----

func (t *Tx) desbloqueos() {
	for _, c := range t.J.C.ClassL {
		if len(c.Unlock) == 0 || tiene(t.D.Des, c.ID) {
			continue
		}
		ok := true
		for _, r := range c.Unlock {
			a, n := t.avanceReq(&r)
			ok = ok && a >= n
		}
		if ok {
			t.D.Des = append(t.D.Des, c.ID)
			t.aviso("clase", c.ID, 0, c.Name)
		}
	}
}

func (t *Tx) avanceReq(r *content.UnlockReq) (a, n int64) {
	switch {
	case r.Boss != "":
		if t.D.Clr[r.Boss]>>uint(r.Diff) != 0 {
			a = 1
		}
		return a, 1
	case r.Level > 0:
		return t.D.St["max:nivel"], int64(r.Level)
	case r.Prestige > 0:
		return t.D.St["max:prestigio"], int64(r.Prestige)
	case r.Secrets > 0:
		for _, g := range r.Regions {
			a += t.D.St["secretreg:"+g]
		}
		return a, int64(r.Secrets)
	case r.Stat != "":
		k := r.Stat
		if k == "mejora_max" {
			k = "max:mejora"
		}
		return t.D.St[k], int64(r.N)
	}
	return 0, 1
}

// ---- Preferencias ----

func opAjustes(t *Tx, p *struct {
	Aut *int           `json:"aut"`
	Tut map[string]int `json:"tut"`
	Sel int64          `json:"sel"`
}) error {
	if p.Aut != nil {
		if *p.Aut < 0 || *p.Aut > 4 {
			return no("Rareza no válida")
		}
		t.D.Aut = *p.Aut
	}
	for k, v := range p.Tut {
		if len(k) > 24 || len(t.D.Tut) > 60 {
			return no("Tutorial no válido")
		}
		t.D.Tut[k] = v
	}
	if p.Sel != 0 && p.Sel != t.D.Sel {
		if err := t.fueraDePartida(); err != nil {
			return err
		}
		if _, err := t.heroe(p.Sel); err != nil {
			return err
		}
		t.D.Sel = p.Sel
		return t.ordenaMisiones()
	}
	return nil
}

// sql.ErrNoRows convertido en un aviso comprensible.
func falta(err error, f string, a ...any) error {
	if err == sql.ErrNoRows {
		return no(f, a...)
	}
	if err != nil {
		return fmt.Errorf("consulta: %w", err)
	}
	return nil
}
