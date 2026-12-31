package juego

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"math"
	"regexp"
	"strings"
	"unicode/utf8"

	"forja/internal/content"
	"forja/internal/rpg"
)

// miGremio es la pertenencia de la cuenta a un gremio.
type miGremio struct {
	ID, Nombre, Sigla string
	Lvl, Rango        int
	XP                int64
	Miembros          int
}

const (
	maestro  = 0
	oficial  = 1
	veterano = 2
	recluta  = 3
)

func (t *Tx) miGremio() (*miGremio, error) {
	if t.gremioOK {
		return t.gremio, nil
	}
	g := &miGremio{}
	err := t.fila(`SELECT g.id, g.nombre, g.sigla, g.lvl, g.xp, g.miembros, m.rango FROM fe_guild_member m JOIN fe_guild g ON g.id = m.guild WHERE m.uid = $1`, t.UID).Scan(&g.ID, &g.Nombre, &g.Sigla, &g.Lvl, &g.XP, &g.Miembros, &g.Rango)
	if err == sql.ErrNoRows {
		t.gremio, t.gremioOK = nil, true
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	t.gremio, t.gremioOK = g, true
	return g, nil
}

// enGremio exige pertenecer a un gremio con un rango suficiente.
func (t *Tx) enGremio(rango int) (*miGremio, error) {
	g, err := t.miGremio()
	if err != nil {
		return nil, err
	}
	if g == nil {
		return nil, no("No perteneces a ningún gremio")
	}
	if g.Rango > rango {
		return nil, no("Tu rango no permite hacer eso")
	}
	return g, nil
}

// TareasG son las misiones semanales del gremio.
type TareasG struct {
	N int64     `json:"n"`
	L []TareaSt `json:"l"`
}

func (j *Juego) tareasGremio(gid string, sem int64) TareasG {
	l := j.C.GuildT
	h := int64(0)
	for _, r := range gid {
		h = h*31 + int64(r)
	}
	out := TareasG{N: sem}
	usado := map[int]bool{}
	for k := int64(0); len(out.L) < 3; k++ {
		i := int(uint64(h+sem*7+k*5) % uint64(len(l)))
		if !usado[i] {
			usado[i] = true
			out.L = append(out.L, TareaSt{ID: l[i].ID})
		}
	}
	return out
}

func (j *Juego) metaGremio(k *content.Task, miembros int) int64 {
	// las metas están pensadas para gremios medianos; los pequeños no quedan excluidos
	f := math.Max(0.2, math.Min(1.4, float64(miembros)/20))
	return max(1, int64(math.Round(float64(k.Obj.N)*f)))
}

func (t *Tx) hechoGremio(h *Hecho) error {
	g, err := t.miGremio()
	if err != nil || g == nil {
		return err
	}
	if h.T == "guild" || h.T == "stat" {
		return nil
	}
	t.gpts += t.J.puntosGremio(h)
	t.gh = append(t.gh, *h)
	return nil
}

// cierraGremio vuelca los puntos y el avance de las misiones comunes.
func (t *Tx) cierraGremio() error {
	for n := 0; n < 4 && (t.gpts > 0 || len(t.gh) > 0); n++ {
		g := t.gremio
		pts, hs := t.gpts, t.gh
		t.gpts, t.gh = 0, nil
		if g == nil {
			return nil
		}
		sem := Semana(t.Now)
		antes := 0.0
		if pts > 0 {
			var total float64
			if err := t.fila(`UPDATE fe_guild_member SET puntos = puntos + $2 WHERE uid = $1 RETURNING puntos`, t.UID, pts).Scan(&total); err != nil {
				return err
			}
			antes = total - pts
			if _, err := t.exec(`INSERT INTO fe_guild_week (guild, semana, uid, pts) VALUES ($1, $2, $3, $4) ON CONFLICT (guild, semana, uid) DO UPDATE SET pts = fe_guild_week.pts + EXCLUDED.pts`, g.ID, sem, t.UID, pts); err != nil {
				return err
			}
		}
		d := int64(math.Floor(antes+pts+1e-9) - math.Floor(antes+1e-9))
		mueve := d > 0
		for i := range hs {
			mueve = mueve || t.J.cuentaParaGremio(&hs[i])
		}
		if !mueve {
			continue
		}
		var lvl, mi int
		var xp int64
		var b []byte
		if err := t.fila(`SELECT lvl, xp, miembros, tareas FROM fe_guild WHERE id = $1 FOR NO KEY UPDATE`, g.ID).Scan(&lvl, &xp, &mi, &b); err != nil {
			return err
		}
		tg := TareasG{}
		_ = json.Unmarshal(b, &tg)
		if tg.N != sem || len(tg.L) == 0 {
			tg = t.J.tareasGremio(g.ID, sem)
		}
		var hechas []*content.Task
		for i := range tg.L {
			x := &tg.L[i]
			k := t.J.C.TaskBy[x.ID]
			if k == nil || x.H != 0 {
				continue
			}
			o := k.Obj
			o.N = int(t.J.metaGremio(k, mi))
			for j := range hs {
				x.P = aplica(&o, &hs[j], x.P)
			}
			if x.P >= int64(o.N) {
				x.H = 2
				hechas = append(hechas, k)
				xp += int64(150 * k.Tier)
			}
		}
		xp += d
		sube := false
		for lvl < t.J.C.Guild.MaxLevel && xp >= t.J.C.Guild.XP[lvl] {
			lvl++
			sube = true
		}
		if _, err := t.exec(`UPDATE fe_guild SET lvl = $2, xp = $3, tareas = $4::jsonb WHERE id = $1`, g.ID, lvl, xp, js(tg)); err != nil {
			return err
		}
		if sube {
			g.Lvl = lvl
			if err := t.apunta(g.ID, fmt.Sprintf("El gremio alcanza el nivel %d", lvl)); err != nil {
				return err
			}
			t.difunde(g.ID, "nivel", map[string]any{"n": lvl})
			if ch, err := t.elegido(); err != nil {
				return err
			} else if ch != nil {
				t.hoja[ch.ID] = true
				t.tocaHeroe(ch)
			}
		}
		g.XP = xp
		for _, k := range hechas {
			if err := t.apunta(g.ID, "Misión de gremio completada: "+k.Name); err != nil {
				return err
			}
			gid, nom, tier, sem := g.ID, k.Name, int64(k.Tier), sem
			t.Tras(func() {
				t.J.premiaGremio(gid, sem, 1, "Misión de gremio: "+nom, "Lo habéis conseguido entre todos.", &Envio{R: &content.Reward{Cur: map[string]int64{"emblemas": 90 * tier, "gemas": 6 * tier}, Mat: map[string]int64{"marca_gremio": 1}}})
			})
		}
		if d > 0 {
			if err := t.Da("emblemas", d); err != nil {
				return err
			}
			t.suma("guild_puntos", d)
			if err := t.hecho(nil, Hecho{T: "guild", ID: "puntos", N: d}); err != nil {
				return err
			}
		}
	}
	return nil
}

func (j *Juego) cuentaParaGremio(h *Hecho) bool {
	for _, k := range j.C.GuildT {
		if n, _ := avance(&k.Obj, h); n > 0 {
			return true
		}
	}
	return false
}

// premiaGremio envía una carta a cada miembro que haya participado esa semana.
func (j *Juego) premiaGremio(gid string, sem int64, minPts float64, asunto, texto string, e *Envio) {
	ctx := context.Background()
	var l []string
	err := consulta(ctx, j.DB, `SELECT m.uid FROM fe_guild_member m JOIN fe_guild_week w ON w.guild = m.guild AND w.uid = m.uid AND w.semana = $2 WHERE m.guild = $1 AND w.pts >= $3`, func(r *sql.Rows) error {
		var u string
		err := r.Scan(&u)
		l = append(l, u)
		return err
	}, gid, sem, minPts)
	if err != nil {
		j.Log("premio de gremio %s: %v", gid, err)
	}
	for _, u := range l {
		if err := j.Correo(ctx, u, "El Tesorero", asunto, texto, e, 30); err != nil {
			j.Log("premio de gremio a %s: %v", u, err)
		}
	}
}

func (t *Tx) apunta(gid, txt string) error {
	_, err := t.exec(`INSERT INTO fe_guild_log (guild, txt) VALUES ($1, $2)`, gid, txt)
	return err
}

// difunde avisa a todos los miembros después de confirmar la operación.
func (t *Tx) difunde(gid, k string, v map[string]any) {
	if v == nil {
		v = map[string]any{}
	}
	v["k"] = k
	yo := t.UID
	t.Tras(func() {
		var l []string
		_ = consulta(context.Background(), t.J.DB, `SELECT uid FROM fe_guild_member WHERE guild = $1`, func(r *sql.Rows) error {
			var u string
			err := r.Scan(&u)
			l = append(l, u)
			return err
		}, gid)
		for _, u := range l {
			if u != yo {
				t.J.Ext.Avisa(u, AvGremio, "gremio", v)
			}
		}
	})
}

// ---- Vistas ----

// MiembroV es un miembro del gremio.
type MiembroV struct {
	UID   string  `json:"uid"`
	Nick  string  `json:"nick"`
	Rango int     `json:"r"`
	Heroe string  `json:"h"`
	Clase string  `json:"c"`
	Lvl   int     `json:"l"`
	Prest int     `json:"p"`
	Pts   float64 `json:"pts"`
	Sem   float64 `json:"sem"`
	Vista int64   `json:"v"`
	On    bool    `json:"on,omitempty"`
}

// JefeG es el estado del jefe de gremio de la semana.
type JefeG struct {
	Boss string  `json:"boss"`
	Lvl  int     `json:"lvl"`
	Vida float64 `json:"vida"`
	Hito int     `json:"hito"`
	Fac  float64 `json:"-"`
	Mis  int     `json:"int"` // asaltos gastados
	Dano float64 `json:"dano"`
}

// GuerraV es la guerra en curso.
type GuerraV struct {
	Riv   string  `json:"riv"`
	Sigla string  `json:"sigla"`
	Lvl   int     `json:"lvl"`
	Pts   float64 `json:"pts"`
	PtsR  float64 `json:"ptsr"`
	Fin   int64   `json:"fin"`
}

// GremioVista es la ficha completa del gremio propio.
type GremioVista struct {
	ID     string           `json:"id"`
	Nombre string           `json:"nombre"`
	Sigla  string           `json:"sigla"`
	Escudo int              `json:"escudo"`
	Color  int              `json:"color"`
	Lema   string           `json:"lema"`
	Ab     bool             `json:"abierto"`
	MinLvl int              `json:"minlvl"`
	Lvl    int              `json:"lvl"`
	XP     int64            `json:"xp"`
	XPS    int64            `json:"xps"`
	Max    int              `json:"max"`
	Vic    int              `json:"vic"`
	Rango  int              `json:"rango"`
	Mi     []MiembroV       `json:"mi"`
	Tar    TareasG          `json:"tar"`
	Metas  map[string]int64 `json:"metas"`
	Jefes  []JefeG          `json:"jefes"`
	Gue    *GuerraV         `json:"guerra,omitempty"`
	Pide   []MiembroV       `json:"pide,omitempty"`
	Diario []string         `json:"diario"`
}

func (j *Juego) maxMiembros(lvl int) int {
	g := &j.C.Guild
	return min(g.MaxMembers, g.BaseMembers+g.PerLevel*(lvl-1))
}

func (t *Tx) vistaGremio() (*GremioVista, error) {
	g, err := t.miGremio()
	if err != nil || g == nil {
		return nil, err
	}
	sem := Semana(t.Now)
	v := &GremioVista{ID: g.ID, Rango: g.Rango, Metas: map[string]int64{}, Mi: []MiembroV{}, Jefes: []JefeG{}, Diario: []string{}}
	var b []byte
	var n int
	if err = t.fila(`SELECT nombre, sigla, escudo, color, lema, abierto, minlvl, lvl, xp, miembros, victorias, tareas FROM fe_guild WHERE id = $1`, g.ID).Scan(&v.Nombre, &v.Sigla, &v.Escudo, &v.Color, &v.Lema, &v.Ab, &v.MinLvl, &v.Lvl, &v.XP, &n, &v.Vic, &b); err != nil {
		return nil, err
	}
	_ = json.Unmarshal(b, &v.Tar)
	if v.Tar.N != sem || len(v.Tar.L) == 0 {
		v.Tar = t.J.tareasGremio(g.ID, sem)
	}
	for _, x := range v.Tar.L {
		v.Metas[x.ID] = t.J.metaGremio(t.J.C.TaskBy[x.ID], n)
	}
	v.Max = t.J.maxMiembros(v.Lvl)
	if v.Lvl < t.J.C.Guild.MaxLevel {
		v.XPS = t.J.C.Guild.XP[v.Lvl]
	}
	miembro := `SELECT a.uid, a.nick, %s, coalesce(c.nombre, ''), coalesce(c.clase, ''), coalesce(c.lvl, 1), coalesce(c.prest, 0), %s, extract(epoch FROM a.vista)::bigint
		FROM %s JOIN fe_account a ON a.uid = m.uid LEFT JOIN fe_char c ON c.id = nullif(a.doc->>'sel', '0')::bigint AND c.borrado IS NULL %s`
	lee := func(out *[]MiembroV) func(*sql.Rows) error {
		return func(r *sql.Rows) error {
			var m MiembroV
			err := r.Scan(&m.UID, &m.Nick, &m.Rango, &m.Heroe, &m.Clase, &m.Lvl, &m.Prest, &m.Pts, &m.Sem, &m.Vista)
			m.Pts, m.Sem = math.Round(m.Pts), math.Round(m.Sem)
			m.On = t.J.Ext.EnLinea(m.UID)
			*out = append(*out, m)
			return err
		}
	}
	if err = t.filas(fmt.Sprintf(miembro, "m.rango", "m.puntos, coalesce(w.pts, 0)", "fe_guild_member m LEFT JOIN fe_guild_week w ON w.guild = m.guild AND w.uid = m.uid AND w.semana = $2", "WHERE m.guild = $1 ORDER BY m.rango, m.puntos DESC"), lee(&v.Mi), g.ID, sem); err != nil {
		return nil, err
	}
	if g.Rango <= oficial {
		if err = t.filas(fmt.Sprintf(miembro, "3", "0, 0", "fe_guild_request m", "WHERE m.guild = $1 AND m.tipo = 'pide' ORDER BY m.at LIMIT 50"), lee(&v.Pide), g.ID); err != nil {
			return nil, err
		}
	}
	if err = t.filas(`SELECT txt FROM fe_guild_log WHERE guild = $1 ORDER BY id DESC LIMIT 25`, func(r *sql.Rows) error {
		var s string
		err := r.Scan(&s)
		v.Diario = append(v.Diario, s)
		return err
	}, g.ID); err != nil {
		return nil, err
	}
	if err = t.filas(`SELECT b.boss, b.lvl, b.vida, b.hito, b.factor, coalesce(h.intentos, 0), coalesce(h.dano, 0) FROM fe_guild_boss b LEFT JOIN fe_guild_hit h ON h.guild = b.guild AND h.semana = b.semana AND h.uid = $3 WHERE b.guild = $1 AND b.semana = $2 ORDER BY b.at`, func(r *sql.Rows) error {
		var x JefeG
		err := r.Scan(&x.Boss, &x.Lvl, &x.Vida, &x.Hito, &x.Fac, &x.Mis, &x.Dano)
		v.Jefes = append(v.Jefes, x)
		return err
	}, g.ID, sem, t.UID); err != nil {
		return nil, err
	}
	v.Gue, err = t.guerra(g.ID, sem)
	return v, err
}

func (t *Tx) ptsSemana(gid string, sem int64) (p float64, err error) {
	err = t.fila(`SELECT coalesce(sum(pts), 0) FROM fe_guild_week WHERE guild = $1 AND semana = $2`, gid, sem).Scan(&p)
	return math.Round(p), err
}

func (t *Tx) guerra(gid string, sem int64) (*GuerraV, error) {
	var riv sql.NullString
	err := t.fila(`SELECT CASE WHEN a = $1 THEN b ELSE a END FROM fe_guild_war WHERE semana = $2 AND (a = $1 OR b = $1)`, gid, sem).Scan(&riv)
	if err == sql.ErrNoRows || (err == nil && !riv.Valid) {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	v := &GuerraV{Fin: FinSemana(t.Now)}
	if err = t.fila(`SELECT nombre, sigla, lvl FROM fe_guild WHERE id = $1`, riv.String).Scan(&v.Riv, &v.Sigla, &v.Lvl); err == sql.ErrNoRows {
		return nil, nil // el rival se ha disuelto
	} else if err != nil {
		return nil, err
	}
	if v.Pts, err = t.ptsSemana(gid, sem); err != nil {
		return nil, err
	}
	v.PtsR, err = t.ptsSemana(riv.String, sem)
	return v, err
}

// ---- Operaciones ----

var siglaOK = regexp.MustCompile(`^[\p{L}\p{N}]{2,5}$`)

func nombreGremio(n, s string) (string, string, error) {
	n = strings.Join(strings.Fields(n), " ")
	s = strings.ToUpper(strings.TrimSpace(s))
	if k := utf8.RuneCountInString(n); k < 3 || k > 24 {
		return "", "", no("El nombre del gremio debe tener entre 3 y 24 letras")
	}
	for _, r := range n {
		if r < ' ' || strings.ContainsRune(`<>{}[]\"`, r) {
			return "", "", no("El nombre contiene símbolos no permitidos")
		}
	}
	if !siglaOK.MatchString(s) {
		return "", "", no("La sigla debe tener entre 2 y 5 letras o números")
	}
	if Grosero(n) || Grosero(s) {
		return "", "", no("Ese nombre no está permitido")
	}
	return n, s, nil
}

func opGremio(t *Tx, _ *struct{}) (err error) {
	t.S.Res, err = t.vistaGremio()
	return err
}

func opGremioFunda(t *Tx, p *struct {
	N string `json:"n"`
	S string `json:"s"`
	E int    `json:"e"`
	C int    `json:"c"`
	L string `json:"l"`
	A bool   `json:"a"`
}) error {
	n, s, err := nombreGremio(p.N, p.S)
	if err != nil {
		return err
	}
	if g, err := t.miGremio(); err != nil {
		return err
	} else if g != nil {
		return no("Ya perteneces a un gremio")
	}
	lvl, err := t.nivelCuenta()
	if err != nil {
		return err
	}
	d := &t.J.C.Guild
	if lvl < d.Lvl {
		return no("Necesitas un héroe de nivel %d", d.Lvl)
	}
	if p.E < 0 || p.E >= d.Crests || p.C < 0 || p.C >= len(d.Colors) {
		return no("Emblema no válido")
	}
	if err = t.Paga(rpg.Cost{Cur: map[string]int64{"oro": d.Cost}}, 1); err != nil {
		return err
	}
	var id string
	err = t.fila(`INSERT INTO fe_guild (id, nombre, sigla, escudo, color, lema, abierto, miembros) VALUES (gen_random_uuid(), $1, $2, $3, $4, $5, $6, 1) RETURNING id`, n, s, p.E, p.C, Censura(corta(p.L, 120)), p.A).Scan(&id)
	if duplicado(err) {
		return no("Ya existe un gremio con ese nombre o esa sigla")
	}
	if err != nil {
		return err
	}
	if _, err = t.exec(`INSERT INTO fe_guild_member (uid, guild, rango) VALUES ($1, $2, 0)`, t.UID, id); err != nil {
		return err
	}
	if err = t.apunta(id, t.Nick+" ha fundado el gremio"); err != nil {
		return err
	}
	return t.cambioGremio()
}

// cambioGremio refresca la hoja y devuelve la ficha tras entrar o salir.
func (t *Tx) cambioGremio() (err error) {
	t.gremioOK = false
	if _, err = t.exec(`DELETE FROM fe_guild_request WHERE uid = $1`, t.UID); err != nil {
		return err
	}
	if _, err = t.miGremio(); err != nil {
		return err
	}
	l, err := t.heroes()
	if err != nil {
		return err
	}
	for _, ch := range l {
		t.hoja[ch.ID] = true
		t.tocaHeroe(ch)
	}
	t.S.Res, err = t.vistaGremio()
	return err
}

func corta(s string, n int) string {
	r := []rune(strings.TrimSpace(s))
	if len(r) > n {
		r = r[:n]
	}
	return string(r)
}

// FichaG es el resumen público de un gremio.
type FichaG struct {
	ID     string  `json:"id"`
	Nombre string  `json:"nombre"`
	Sigla  string  `json:"sigla"`
	Escudo int     `json:"escudo"`
	Color  int     `json:"color"`
	Lema   string  `json:"lema"`
	Ab     bool    `json:"abierto"`
	MinLvl int     `json:"minlvl"`
	Lvl    int     `json:"lvl"`
	N      int     `json:"n"`
	Max    int     `json:"max"`
	Vic    int     `json:"vic"`
	Sem    float64 `json:"sem"`
	Tipo   string  `json:"tipo,omitempty"` // pide / invita
}

// BuscaGremios lista gremios por nombre (o los más activos).
func (j *Juego) BuscaGremios(ctx context.Context, uid, q string) ([]FichaG, error) {
	out := []FichaG{}
	q = corta(q, 24)
	err := consulta(ctx, j.DB, `SELECT g.id, g.nombre, g.sigla, g.escudo, g.color, g.lema, g.abierto, g.minlvl, g.lvl, g.miembros, g.victorias,
		(SELECT coalesce(sum(w.pts), 0) FROM fe_guild_week w WHERE w.guild = g.id AND w.semana = $2) AS s, coalesce(r.tipo, '')
		FROM fe_guild g LEFT JOIN fe_guild_request r ON r.guild = g.id AND r.uid = $3
		WHERE $1 = '' OR g.nombre ILIKE '%' || $4 || '%' OR upper(g.sigla) = upper($1) ORDER BY (r.tipo IS NOT DISTINCT FROM 'invita') DESC, s DESC, g.lvl DESC LIMIT 40`, func(r *sql.Rows) error {
		var f FichaG
		err := r.Scan(&f.ID, &f.Nombre, &f.Sigla, &f.Escudo, &f.Color, &f.Lema, &f.Ab, &f.MinLvl, &f.Lvl, &f.N, &f.Vic, &f.Sem, &f.Tipo)
		f.Max, f.Sem = j.maxMiembros(f.Lvl), math.Round(f.Sem)
		out = append(out, f)
		return err
	}, q, Semana(j.Ahora()), uid, strings.NewReplacer(`\`, `\\`, `%`, `\%`, `_`, `\_`).Replace(q))
	return out, err
}

type pGremio struct {
	G string `json:"g"`
	U string `json:"u"`
	N string `json:"n"`
	R int    `json:"r"`
}

var uuidOK = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)

// ingresa añade una cuenta a un gremio respetando el aforo.
func (t *Tx) ingresa(gid, uid, nick string) error {
	var n, lvl int
	if err := t.fila(`SELECT miembros, lvl FROM fe_guild WHERE id = $1 FOR NO KEY UPDATE`, gid).Scan(&n, &lvl); err != nil {
		return falta(err, "Ese gremio ya no existe")
	}
	if n >= t.J.maxMiembros(lvl) {
		return no("El gremio está completo")
	}
	k, err := t.exec(`INSERT INTO fe_guild_member (uid, guild, rango) VALUES ($1, $2, 3) ON CONFLICT (uid) DO NOTHING`, uid, gid)
	if err != nil {
		return err
	}
	if k == 0 {
		return no("Ya pertenece a un gremio")
	}
	if _, err = t.exec(`UPDATE fe_guild SET miembros = miembros + 1 WHERE id = $1`, gid); err != nil {
		return err
	}
	if _, err = t.exec(`DELETE FROM fe_guild_request WHERE uid = $1`, uid); err != nil {
		return err
	}
	t.difunde(gid, "entra", map[string]any{"nick": nick})
	return t.apunta(gid, nick+" se une al gremio")
}

// opGremioEntra acepta una invitación, entra en un gremio abierto o envía una solicitud.
func opGremioEntra(t *Tx, p *pGremio) error {
	if !uuidOK.MatchString(p.G) {
		return no("Gremio no válido")
	}
	if g, err := t.miGremio(); err != nil {
		return err
	} else if g != nil {
		return no("Ya perteneces a un gremio")
	}
	var ab bool
	var ml int
	var tipo string
	if err := t.fila(`SELECT g.abierto, g.minlvl, coalesce(r.tipo, '') FROM fe_guild g LEFT JOIN fe_guild_request r ON r.guild = g.id AND r.uid = $2 WHERE g.id = $1`, p.G, t.UID).Scan(&ab, &ml, &tipo); err != nil {
		return falta(err, "Ese gremio ya no existe")
	}
	lvl, err := t.nivelCuenta()
	if err != nil {
		return err
	}
	if tipo != "invita" && lvl < ml {
		return no("El gremio exige nivel %d", ml)
	}
	if tipo == "invita" || ab {
		if err = t.ingresa(p.G, t.UID, t.Nick); err != nil {
			return err
		}
		return t.cambioGremio()
	}
	n := 0
	if err = t.fila(`SELECT count(*) FROM fe_guild_request WHERE uid = $1 AND tipo = 'pide'`, t.UID).Scan(&n); err != nil {
		return err
	}
	if n >= 5 {
		return no("Tienes demasiadas solicitudes pendientes")
	}
	if _, err = t.exec(`INSERT INTO fe_guild_request (guild, uid, tipo) VALUES ($1, $2, 'pide') ON CONFLICT DO NOTHING`, p.G, t.UID); err != nil {
		return err
	}
	t.difunde(p.G, "pide", map[string]any{"nick": t.Nick})
	t.S.Res = map[string]any{"pide": true}
	return nil
}

// opGremioResuelve acepta o rechaza la solicitud de otro jugador.
func opGremioResuelve(t *Tx, p *struct {
	U  string `json:"u"`
	Ok bool   `json:"ok"`
}) error {
	g, err := t.enGremio(oficial)
	if err != nil {
		return err
	}
	if !uuidOK.MatchString(p.U) {
		return no("Jugador no válido")
	}
	var nick string
	if err = t.fila(`SELECT a.nick FROM fe_guild_request r JOIN fe_account a ON a.uid = r.uid WHERE r.guild = $1 AND r.uid = $2 AND r.tipo = 'pide'`, g.ID, p.U).Scan(&nick); err != nil {
		return falta(err, "Esa solicitud ya no existe")
	}
	if p.Ok {
		if err = t.ingresa(g.ID, p.U, nick); err != nil {
			return err
		}
	} else if _, err = t.exec(`DELETE FROM fe_guild_request WHERE guild = $1 AND uid = $2`, g.ID, p.U); err != nil {
		return err
	}
	t.S.Res, err = t.vistaGremio()
	return err
}

func (t *Tx) porNick(nick string) (uid string, err error) {
	err = falta(t.fila(`SELECT uid FROM fe_account WHERE lower(nick) = lower($1)`, strings.TrimSpace(nick)).Scan(&uid), "No existe ningún jugador llamado %s", corta(nick, 20))
	return
}

func opGremioInvita(t *Tx, p *pGremio) error {
	g, err := t.enGremio(veterano)
	if err != nil {
		return err
	}
	u := p.U
	if u == "" {
		if u, err = t.porNick(p.N); err != nil {
			return err
		}
	}
	if !uuidOK.MatchString(u) {
		return no("Jugador no válido")
	}
	n := 0
	if err = t.fila(`SELECT count(*) FROM fe_guild_member WHERE uid = $1`, u).Scan(&n); err != nil {
		return err
	}
	if n > 0 {
		return no("Ese jugador ya pertenece a un gremio")
	}
	if err = t.fila(`SELECT count(*) FROM fe_guild_request WHERE guild = $1 AND tipo = 'invita' AND at > now() - interval '1 day'`, g.ID).Scan(&n); err != nil {
		return err
	}
	if n >= 60 {
		return no("Tu gremio ha enviado demasiadas invitaciones hoy")
	}
	if _, err = t.exec(`INSERT INTO fe_guild_request (guild, uid, tipo) VALUES ($1, $2, 'invita') ON CONFLICT (guild, uid) DO UPDATE SET tipo = 'invita', at = now()`, g.ID, u); err != nil {
		return err
	}
	nick, nom, id := t.Nick, g.Nombre, g.ID
	t.Tras(func() {
		t.J.Ext.Avisa(u, AvInvita, "Invitación de gremio", map[string]any{"g": id, "nombre": nom, "de": nick})
	})
	return nil
}

func opGremioSale(t *Tx, p *struct {
	Dis bool `json:"dis"` // disolver
}) error {
	g, err := t.enGremio(recluta)
	if err != nil {
		return err
	}
	var n int
	if err = t.fila(`SELECT miembros FROM fe_guild WHERE id = $1 FOR NO KEY UPDATE`, g.ID).Scan(&n); err != nil {
		return err
	}
	if n <= 1 || p.Dis {
		if g.Rango != maestro {
			return no("Solo el Maestro puede disolver el gremio")
		}
		t.difunde(g.ID, "disuelto", map[string]any{"nombre": g.Nombre})
		if _, err = t.exec(`DELETE FROM fe_guild_war WHERE semana = $2 AND (a = $1 OR b = $1)`, g.ID, Semana(t.Now)); err != nil {
			return err
		}
		if _, err = t.exec(`DELETE FROM fe_guild WHERE id = $1`, g.ID); err != nil {
			return err
		}
	} else {
		if g.Rango == maestro {
			return no("Cede antes el mando a otro miembro")
		}
		if err = t.expulsa(g.ID, t.UID); err != nil {
			return err
		}
		if err = t.apunta(g.ID, t.Nick+" abandona el gremio"); err != nil {
			return err
		}
	}
	return t.cambioGremio()
}

func (t *Tx) expulsa(gid, uid string) error {
	n, err := t.exec(`DELETE FROM fe_guild_member WHERE guild = $1 AND uid = $2`, gid, uid)
	if err != nil {
		return err
	}
	if n == 0 {
		return no("Ya no pertenece al gremio")
	}
	t.Tras(func() { t.J.Ext.SaleDeGremio(uid, gid) })
	_, err = t.exec(`UPDATE fe_guild SET miembros = miembros - 1 WHERE id = $1`, gid)
	return err
}

func (t *Tx) otroMiembro(g *miGremio, uid string) (nick string, rango int, vista int64, err error) {
	if !uuidOK.MatchString(uid) || uid == t.UID {
		return "", 0, 0, no("Jugador no válido")
	}
	err = falta(t.fila(`SELECT a.nick, m.rango, extract(epoch FROM a.vista)::bigint FROM fe_guild_member m JOIN fe_account a ON a.uid = m.uid WHERE m.guild = $1 AND m.uid = $2`, g.ID, uid).Scan(&nick, &rango, &vista), "Ya no pertenece al gremio")
	return
}

func opGremioExpulsa(t *Tx, p *pGremio) error {
	g, err := t.enGremio(oficial)
	if err != nil {
		return err
	}
	nick, r, _, err := t.otroMiembro(g, p.U)
	if err != nil {
		return err
	}
	if r <= g.Rango {
		return no("No puedes expulsar a alguien de tu mismo rango o superior")
	}
	if err = t.expulsa(g.ID, p.U); err != nil {
		return err
	}
	if err = t.apunta(g.ID, nick+" ha sido expulsado por "+t.Nick); err != nil {
		return err
	}
	u, nom := p.U, g.Nombre
	t.Tras(func() { t.J.Ext.Avisa(u, AvGremio, "gremio", map[string]any{"k": "expulsado", "nombre": nom}) })
	t.S.Res, err = t.vistaGremio()
	return err
}

func opGremioRango(t *Tx, p *pGremio) error {
	g, err := t.enGremio(recluta)
	if err != nil {
		return err
	}
	nick, r, vista, err := t.otroMiembro(g, p.U)
	if err != nil {
		return err
	}
	if p.R == -1 { // un maestro ausente durante tres semanas puede ser relevado por un oficial
		if r != maestro || g.Rango != oficial || t.Now.Unix()-vista < 21*dia {
			return no("El Maestro sigue en activo")
		}
		if _, err = t.exec(`UPDATE fe_guild_member SET rango = CASE WHEN uid = $2 THEN 1 ELSE 0 END WHERE guild = $1 AND uid IN ($2, $3)`, g.ID, p.U, t.UID); err != nil {
			return err
		}
		if err = t.apunta(g.ID, t.Nick+" releva a "+nick+" al mando"); err != nil {
			return err
		}
	} else {
		if g.Rango > oficial || p.R < maestro || p.R > recluta {
			return no("Tu rango no permite hacer eso")
		}
		if g.Rango == oficial && (p.R <= oficial || r <= oficial) {
			return no("Solo el Maestro puede nombrar oficiales")
		}
		if p.R == maestro {
			if _, err = t.exec(`UPDATE fe_guild_member SET rango = 1 WHERE uid = $1`, t.UID); err != nil {
				return err
			}
		}
		if _, err = t.exec(`UPDATE fe_guild_member SET rango = $3 WHERE guild = $1 AND uid = $2`, g.ID, p.U, p.R); err != nil {
			return err
		}
		if err = t.apunta(g.ID, nick+" es ahora "+t.J.C.Guild.Ranks[p.R].Name); err != nil {
			return err
		}
	}
	t.gremioOK = false
	t.difunde(g.ID, "rango", map[string]any{"nick": nick})
	t.S.Res, err = t.vistaGremio()
	return err
}

func opGremioAjusta(t *Tx, p *struct {
	L  *string `json:"l"`
	A  *bool   `json:"a"`
	ML *int    `json:"ml"`
	E  *int    `json:"e"`
	C  *int    `json:"c"`
}) error {
	g, err := t.enGremio(oficial)
	if err != nil {
		return err
	}
	d := &t.J.C.Guild
	if p.L != nil {
		if _, err = t.exec(`UPDATE fe_guild SET lema = $2 WHERE id = $1`, g.ID, Censura(corta(*p.L, 120))); err != nil {
			return err
		}
	}
	if p.A != nil {
		if _, err = t.exec(`UPDATE fe_guild SET abierto = $2 WHERE id = $1`, g.ID, *p.A); err != nil {
			return err
		}
	}
	if p.ML != nil {
		if *p.ML < 1 || *p.ML > 100 {
			return no("Nivel no válido")
		}
		if _, err = t.exec(`UPDATE fe_guild SET minlvl = $2 WHERE id = $1`, g.ID, *p.ML); err != nil {
			return err
		}
	}
	if p.E != nil || p.C != nil {
		if p.E == nil || p.C == nil || *p.E < 0 || *p.E >= d.Crests || *p.C < 0 || *p.C >= len(d.Colors) {
			return no("Emblema no válido")
		}
		if _, err = t.exec(`UPDATE fe_guild SET escudo = $2, color = $3 WHERE id = $1`, g.ID, *p.E, *p.C); err != nil {
			return err
		}
	}
	t.S.Res, err = t.vistaGremio()
	return err
}

// ---- Jefe de gremio ----

// opGremioInvoca abre la cacería de un jefe de gremio para esta semana.
func opGremioInvoca(t *Tx, p *struct {
	B string `json:"b"`
}) error {
	g, err := t.enGremio(oficial)
	if err != nil {
		return err
	}
	ok := false
	for _, b := range t.J.C.Guild.Bosses {
		if b.ID == p.B {
			if g.Lvl < b.Lvl {
				return no("Tu gremio debe alcanzar el nivel %d", b.Lvl)
			}
			ok = true
		}
	}
	if !ok {
		return no("Jefe no válido")
	}
	sem := Semana(t.Now)
	var n, mi int
	if err = t.fila(`SELECT miembros FROM fe_guild WHERE id = $1 FOR NO KEY UPDATE`, g.ID).Scan(&mi); err != nil {
		return err
	}
	if err = t.fila(`SELECT count(*) FROM fe_guild_boss WHERE guild = $1 AND semana = $2 AND (vida > 0 OR boss = $3)`, g.ID, sem, p.B).Scan(&n); err != nil {
		return err
	}
	if n > 0 {
		return no("Ya hay una cacería en marcha o ese jefe ya ha caído esta semana")
	}
	if _, err = t.exec(`INSERT INTO fe_guild_boss (guild, semana, boss, lvl, factor) VALUES ($1, $2, $3, $4, $5)`, g.ID, sem, p.B, g.Lvl, 1+0.45*float64(mi)); err != nil {
		return err
	}
	if err = t.apunta(g.ID, t.Nick+" convoca la cacería "+t.J.C.Bosses[p.B].Con("de")); err != nil {
		return err
	}
	t.difunde(g.ID, "jefe", map[string]any{"boss": p.B})
	t.S.Res, err = t.vistaGremio()
	return err
}

// asalto comprueba y descuenta un intento contra el jefe de gremio.
func (t *Tx) asalto() (*JefeG, error) {
	g, err := t.enGremio(recluta)
	if err != nil {
		return nil, err
	}
	sem := Semana(t.Now)
	x := &JefeG{}
	if err = t.fila(`SELECT boss, lvl, vida, factor FROM fe_guild_boss WHERE guild = $1 AND semana = $2 AND vida > 0`, g.ID, sem).Scan(&x.Boss, &x.Lvl, &x.Vida, &x.Fac); err != nil {
		return nil, falta(err, "Tu gremio no tiene ninguna cacería en marcha")
	}
	if err = t.fila(`INSERT INTO fe_guild_hit (guild, semana, uid, intentos) VALUES ($1, $2, $3, 1) ON CONFLICT (guild, semana, uid) DO UPDATE SET intentos = fe_guild_hit.intentos + 1 RETURNING intentos`, g.ID, sem, t.UID).Scan(&x.Mis); err != nil {
		return nil, err
	}
	if x.Mis > t.J.C.Guild.Tries { // a partir del tercero cuesta una Marca de Gremio
		if err = t.Paga(rpg.Cost{Mat: map[string]int64{"marca_gremio": 1}}, 1); err != nil {
			return nil, no("Has gastado tus %d asaltos de la semana. Una Marca de Gremio concede otro.", t.J.C.Guild.Tries)
		}
	}
	return x, nil
}

// DanoJefeGremio descuenta la vida arrebatada por un grupo y reparte los hitos alcanzados.
func (j *Juego) DanoJefeGremio(ctx context.Context, gid, boss string, sem int64, frac float64, parte map[string]float64) error {
	if frac <= 0 {
		return nil
	}
	tx, err := j.DB.BeginTx(ctx, nil)
	if err != nil {
		return err
	}
	defer tx.Rollback()
	var vida float64
	var hito int
	if err = tx.QueryRowContext(ctx, `SELECT vida, hito FROM fe_guild_boss WHERE guild = $1 AND semana = $2 AND boss = $3 FOR NO KEY UPDATE`, gid, sem, boss).Scan(&vida, &hito); err != nil {
		return err
	}
	vida = math.Max(0, vida-frac)
	if vida < 0.0005 {
		vida = 0
	}
	n := hito
	for n < len(j.C.Guild.Milestones) && (1-vida)*100 >= float64(j.C.Guild.Milestones[n].P)-1e-6 {
		n++
	}
	if _, err = tx.ExecContext(ctx, `UPDATE fe_guild_boss SET vida = $4, hito = $5, vencido = CASE WHEN $4::float8 <= 0 THEN coalesce(vencido, now()) END WHERE guild = $1 AND semana = $2 AND boss = $3`, gid, sem, boss, vida, n); err != nil {
		return err
	}
	for u, d := range parte {
		if _, err = tx.ExecContext(ctx, `UPDATE fe_guild_hit SET dano = dano + $4 WHERE guild = $1 AND semana = $2 AND uid = $3`, gid, sem, u, d); err != nil {
			return err
		}
	}
	nom := j.C.Bosses[boss].Name
	if vida == 0 && hito < n {
		if _, err = tx.ExecContext(ctx, `INSERT INTO fe_guild_log (guild, txt) VALUES ($1, $2)`, gid, j.C.Bosses[boss].HaCaido()+" ante el gremio"); err != nil {
			return err
		}
	}
	var uids []string // los hitos se premian en la misma transacción: ni se pierden ni se repiten
	if hito < n {
		if err = consulta(ctx, tx, `SELECT h.uid FROM fe_guild_hit h JOIN fe_guild_member g ON g.uid = h.uid AND g.guild = h.guild WHERE h.guild = $1 AND h.semana = $2`, func(r *sql.Rows) error {
			var u string
			err := r.Scan(&u)
			uids = append(uids, u)
			return err
		}, gid, sem); err != nil {
			return err
		}
	}
	for i := hito; i < n; i++ {
		m := j.C.Guild.Milestones[i]
		e := &Envio{R: &content.Reward{Cur: map[string]int64{"emblemas": m.Emblemas, "gemas": m.Gemas}}}
		if m.Chest != "" {
			e.C = []string{m.Chest}
		}
		for _, u := range uids {
			if err = mete(ctx, tx, u, "El Tesorero", fmt.Sprintf("%s: %d%% de daño", nom, m.P), "La cacería del gremio avanza.", e, 30); err != nil {
				return err
			}
		}
	}
	if err = tx.Commit(); err != nil {
		return err
	}
	for _, u := range uids {
		j.Ext.Avisa(u, AvCorreo, "Cacería de gremio", map[string]any{"de": "El Tesorero"})
	}
	return nil
}
