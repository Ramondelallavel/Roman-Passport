package juego

import (
	"context"
	"database/sql"
	"fmt"
	"math/rand"
	"sort"

	"forja/internal/content"
	"forja/internal/mapa"
	"forja/internal/rpg"
	"forja/internal/sim"
)

// Modos de partida.
const (
	MRegion   = "region"
	MMazmorra = "mazmorra"
	MAltar    = "altar"
	MSecreto  = "secreto"
	MEvento   = "evento"
	MMundial  = "mundial"
	MGremio   = "gremio"
	MArena    = "arena"
	MFosa     = "fosa"
	MJcj      = "jcj"
)

// Plan describe una partida concreta: qué se juega y con qué reglas.
type Plan struct {
	Modo  string         `json:"modo"`
	Ref   string         `json:"ref"`
	Dif   int            `json:"dif"`
	Lvl   int            `json:"lvl"`
	Piso  int            `json:"piso,omitempty"`
	Af    []string       `json:"af,omitempty"`
	Max   int            `json:"max"`
	Ran   int64          `json:"ran,omitempty"`   // ranura del jefe mundial
	Tramo int            `json:"tramo,omitempty"` // tramo de nivel del jefe mundial
	Rank  bool           `json:"rank,omitempty"`  // combate puntuable
	Gid   string         `json:"gid,omitempty"`
	Sem   int64          `json:"sem,omitempty"`
	Fac   float64        `json:"-"` // cuántos combates completos equivale la vida del jefe de gremio
	Seed  int64          `json:"-"`
	Eq    map[string]int `json:"-"` // JcJ: equipo de cada cuenta
}

// Activa es la partida en la que participa una cuenta.
type Activa struct {
	Partida string `json:"partida"`
	Modo    string `json:"modo"`
	Ref     string `json:"ref"`
	Dif     int    `json:"dif"`
	H       int64  `json:"h"`
	At      int64  `json:"at"`
}

// PartidaActiva devuelve la partida a la que puede volver una cuenta tras una desconexión.
func (j *Juego) PartidaActiva(ctx context.Context, uid string) (*Activa, error) {
	a := &Activa{}
	err := j.DB.QueryRowContext(ctx, `SELECT partida, modo, ref, dif, char_id, extract(epoch FROM at)::bigint FROM fe_active WHERE uid = $1`, uid).Scan(&a.Partida, &a.Modo, &a.Ref, &a.Dif, &a.H, &a.At)
	if err == sql.ErrNoRows {
		return nil, nil
	}
	return a, err
}

// Olvida borra la partida activa de una cuenta (si sigue siendo la indicada).
func (j *Juego) Olvida(ctx context.Context, uid, partida string) error {
	_, err := j.DB.ExecContext(ctx, `DELETE FROM fe_active WHERE uid = $1 AND ($2 = '' OR partida = $2)`, uid, partida)
	return err
}

// OlvidaTodas limpia las partidas de un servidor que se ha reiniciado.
func (j *Juego) OlvidaTodas(ctx context.Context) error {
	_, err := j.DB.ExecContext(ctx, `DELETE FROM fe_active`)
	return err
}

// ---- Requisitos ----

// regionAbierta comprueba que el héroe ha llegado hasta una región.
func (t *Tx) regionAbierta(ch *rpg.Char, g *content.Region) error {
	if ch.Lvl < g.Lvl[0] {
		return no("Para entrar %s necesitas nivel %d", g.Con("en"), g.Lvl[0])
	}
	if g.Idx > 0 && ch.Prest == 0 {
		if b := t.J.C.Bosses[t.J.C.Regions[g.Idx-1].Boss]; ch.Prog["j:"+b.ID] == 0 {
			return no("Para llegar %s antes debes derrotar %s", g.Con("a"), b.Con("a"))
		}
	}
	return nil
}

// accesoSecreto indica si la cuenta puede desafiar a un jefe secreto.
func (t *Tx) accesoSecreto(boss string) error {
	if t.D.Mem["k:"+boss] > t.Now.Unix() {
		return no("Ese enemigo no volverá a mostrarse hasta la próxima semana")
	}
	if t.D.Mem["a:"+boss] > t.Now.Unix() {
		return nil
	}
	for _, s := range t.J.C.Secrets {
		if s.Rew.Boss == boss && s.Persist && s.Kind == "leer" && t.D.Mem["s:"+s.ID] == 1<<uint(s.N)-1 {
			return nil
		}
	}
	return no("Todavía no has encontrado el camino hasta ese enemigo")
}

// eventoDe busca el evento activo que trae a un jefe.
func (j *Juego) eventoDe(boss string, t *Tx) *content.LiveEvent {
	l, _ := j.Eventos(t.Now)
	for _, e := range l {
		if e.Boss == boss {
			return e
		}
	}
	return nil
}

// permite comprueba si un héroe puede jugar un plan. Quien abre la partida debe tener el contenido desbloqueado;
// a los invitados les basta con el nivel, para que los amigos puedan ayudarse.
func (t *Tx) permite(ch *rpg.Char, p *Plan, abre bool) error {
	ct := t.J.C
	if p.Dif < 0 || p.Dif >= len(ct.Diffs) {
		return no("Dificultad no válida")
	}
	df := ct.Diffs[p.Dif]
	base := func(g *content.Region, lvl int) error {
		if ch.Lvl < min(lvl-2, 95) {
			return no("Necesitas nivel %d", min(lvl-2, 95))
		}
		if ch.Lvl < df.Req.Lvl {
			return no("La dificultad %s exige nivel %d", df.Name, df.Req.Lvl)
		}
		if !abre {
			return nil
		}
		if err := t.regionAbierta(ch, g); err != nil {
			return err
		}
		if df.Req.Clear != nil && p.Dif > 0 && t.D.Clr[p.Ref]>>uint(*df.Req.Clear) == 0 {
			return no("Antes debes superarla en %s", ct.Diffs[*df.Req.Clear].Name)
		}
		p.Lvl = max(lvl, df.Req.Lvl)
		return nil
	}
	p.Max = 4
	if p.Dif >= 4 {
		p.Af = t.J.AfijosEclipse(t.Now)
	}
	sinDif := func() error {
		if p.Dif != 0 {
			return no("Ese combate no admite dificultades")
		}
		return nil
	}
	switch p.Modo {
	case MRegion:
		g := ct.RegionBy[p.Ref]
		if g == nil {
			return no("Región no válida")
		}
		p.Dif, p.Max, p.Lvl, p.Af = 0, 8, g.Lvl[0], nil
		if abre {
			return t.regionAbierta(ch, g)
		}
		if ch.Lvl < g.Lvl[0]-2 {
			return no("Para entrar %s necesitas nivel %d", g.Con("en"), g.Lvl[0]-2)
		}
		return nil
	case MMazmorra:
		d := ct.Dungeons[p.Ref]
		if d == nil {
			return no("Mazmorra no válida")
		}
		return base(ct.RegionBy[d.Reg], d.Lvl)
	case MAltar:
		b := ct.Bosses[p.Ref]
		if b == nil || b.Kind != "region" {
			return no("Altar no válido")
		}
		g := ct.RegionBy[b.Reg]
		return base(g, g.Lvl[1])
	case MArena:
		for _, g := range ct.Regions {
			if g.Arena.ID == p.Ref {
				return base(g, g.Arena.Lvl)
			}
		}
		return no("Arena no válida")
	case MSecreto:
		b := ct.Bosses[p.Ref]
		if b == nil || b.Kind != "secreto" {
			return no("Enemigo no válido")
		}
		if err := sinDif(); err != nil {
			return err
		}
		p.Lvl = 100
		if g := ct.RegionBy[b.Reg]; g != nil && b.ID != "x_vharn" {
			p.Lvl = g.Lvl[1]
		}
		if ch.Lvl < p.Lvl-12 {
			return no("Necesitas nivel %d", p.Lvl-12)
		}
		if abre {
			return t.accesoSecreto(b.ID)
		}
		return nil
	case MEvento:
		b := ct.Bosses[p.Ref]
		if b == nil || t.J.eventoDe(p.Ref, t) == nil {
			return no("Ese evento no está activo")
		}
		if err := sinDif(); err != nil {
			return err
		}
		if ch.Lvl < 10 {
			return no("Necesitas nivel 10")
		}
		if abre {
			p.Lvl = max(12, ch.Lvl)
		} else if ch.Lvl < p.Lvl-20 {
			return no("Necesitas nivel %d", p.Lvl-20)
		}
		return nil
	case MMundial:
		m := t.J.JefeMundial(t.Now)
		if !m.Activo || m.Boss != p.Ref || (p.Ran != 0 && p.Ran != m.Ranura) {
			return no("Ese jefe mundial no está en Ardehm ahora mismo")
		}
		if err := sinDif(); err != nil {
			return err
		}
		if ch.Lvl < 12 {
			return no("Necesitas nivel 12")
		}
		tr, lvl := Tramo(ch.Lvl)
		if abre {
			p.Tramo, p.Lvl, p.Ran = tr, lvl, m.Ranura
		} else if tr != p.Tramo {
			return no("Tu nivel corresponde a otra batalla")
		}
		p.Max = 12
		return nil
	case MGremio:
		if err := sinDif(); err != nil {
			return err
		}
		g, err := t.enGremio(recluta)
		if err != nil {
			return err
		}
		sem := Semana(t.Now)
		if abre {
			p.Gid, p.Sem = g.ID, sem
			p.Lvl = max(20, ch.Lvl)
		}
		if g.ID != p.Gid || sem != p.Sem {
			return no("Solo pueden participar miembros del mismo gremio")
		}
		x := JefeG{}
		if err = t.fila(`SELECT vida, factor FROM fe_guild_boss WHERE guild = $1 AND semana = $2 AND boss = $3`, g.ID, sem, p.Ref).Scan(&x.Vida, &x.Fac); err != nil {
			return falta(err, "Tu gremio no ha convocado esa cacería")
		}
		if x.Vida <= 0 {
			return no("Ese jefe ya ha caído esta semana")
		}
		if ch.Lvl < p.Lvl-25 {
			return no("Necesitas nivel %d", p.Lvl-25)
		}
		p.Fac = max(1, x.Fac)
		return nil
	case MFosa:
		if err := sinDif(); err != nil {
			return err
		}
		p.Ref = "fosa"
		if ch.Lvl < ct.Abyss.Lvl {
			return no("La Fosa Infinita exige nivel %d", ct.Abyss.Lvl)
		}
		if abre {
			p.Piso = max(1, p.Piso)
			mejor := int(t.D.St["max:fosa"])
			if p.Piso > 1 && (p.Piso%10 != 1 || p.Piso > mejor-9) {
				return no("Solo puedes bajar directamente hasta diez pisos antes de tu mejor marca")
			}
			p.Lvl = max(ct.Abyss.Lvl, ch.Lvl)
		} else {
			p.Lvl = max(p.Lvl, ch.Lvl)
		}
		return nil
	}
	return no("Modo de juego no válido")
}

// Prepara valida el plan de quien abre una partida y completa sus datos.
func (j *Juego) Prepara(ctx context.Context, uid string, p *Plan) error {
	_, err := j.Op(ctx, uid, "prepara", "", func(t *Tx) error {
		_, ch, err := t.clase()
		if err != nil {
			return err
		}
		return t.permite(ch, p, true)
	})
	p.Seed = Azar().Int63()
	return err
}

// Admite comprueba que un invitado cumple los requisitos (sin cobrar nada).
func (j *Juego) Admite(ctx context.Context, uid string, p *Plan) error {
	_, err := j.Op(ctx, uid, "admite", "", func(t *Tx) error {
		_, ch, err := t.clase()
		if err != nil {
			return err
		}
		return t.permite(ch, p, false)
	})
	return err
}

// Ficha es todo lo que una partida necesita saber de un jugador.
type Ficha struct {
	S     *sim.Sheet
	UID   string
	Nick  string
	H     int64
	Lvl   int
	XP    int64
	Prest int
	Pie   rpg.Pity
	Aut   int
	Mem   map[string]int64
	Lim   map[string]Limite
	Sec   map[string]bool // secretos ya descubiertos alguna vez
	Gid   string
	Muda  bool // no puede escribir en los chats
}

func (t *Tx) ficha(ch *rpg.Char) (*Ficha, error) {
	s, err := t.hojaDe(ch)
	if err != nil {
		return nil, err
	}
	f := &Ficha{S: s, UID: t.UID, Nick: t.Nick, H: ch.ID, Lvl: ch.Lvl, XP: ch.XP, Prest: ch.Prest, Pie: t.D.Pie, Aut: t.D.Aut, Mem: map[string]int64{}, Lim: map[string]Limite{}, Sec: map[string]bool{}, Muda: t.muda}
	for k, v := range t.D.Mem {
		f.Mem[k] = v
	}
	s.Mem = f.Mem
	for k, v := range t.D.Lim {
		f.Lim[k] = v
	}
	for k, m := range t.D.Set {
		if len(k) > 2 && k[:2] == "s_" {
			for id := range m {
				f.Sec[id] = true
			}
		}
	}
	if t.gremio != nil {
		f.Gid = t.gremio.ID
	}
	return f, nil
}

// Entra valida, cobra la entrada (una sola vez por partida) y devuelve la ficha del héroe elegido.
func (j *Juego) Incorpora(ctx context.Context, uid, run string, p *Plan, vuelve bool) (*Ficha, *Sinc, error) {
	var f *Ficha
	s, err := j.Op(ctx, uid, "entrada", "", func(t *Tx) error {
		_, ch, err := t.clase()
		if err != nil {
			return err
		}
		var a Activa
		err = t.fila(`SELECT partida, modo, char_id, extract(epoch FROM at)::bigint FROM fe_active WHERE uid = $1`, uid).Scan(&a.Partida, &a.Modo, &a.H, &a.At)
		if err != nil && err != sql.ErrNoRows {
			return err
		}
		if err == nil && a.Partida == run { // regreso tras una desconexión: con el mismo héroe y sin volver a pagar
			if ch, err = t.heroe(a.H); err != nil {
				return err
			}
			f, err = t.ficha(ch)
			return err
		}
		if vuelve {
			return no("Esa partida ya ha terminado")
		}
		if err == nil {
			return no("Ya estás en otra partida")
		}
		if p.Modo != MJcj {
			if err = t.permite(ch, p, false); err != nil {
				return err
			}
		}
		switch p.Modo {
		case MGremio:
			x, err := t.asalto()
			if err != nil {
				return err
			}
			if x.Boss != p.Ref {
				return no("Tu gremio está cazando a otro enemigo")
			}
		case MFosa:
			if p.Piso >= t.J.C.Abyss.KeyFloor {
				if err = t.Paga(rpg.Cost{Mat: map[string]int64{"llave_eclipse": 1}}, 1); err != nil {
					return no("Bajar directamente a esas profundidades exige una Llave del Eclipse")
				}
			}
		}
		if _, err = t.exec(`INSERT INTO fe_active (uid, partida, modo, ref, dif, char_id) VALUES ($1, $2, $3, $4, $5, $6)`, uid, run, p.Modo, p.Ref, p.Dif, ch.ID); err != nil {
			return err
		}
		if p.Modo == MRegion && ch.Reg != p.Ref {
			ch.Reg = p.Ref
			t.tocaHeroe(ch)
		}
		if p.Modo == MJcj && p.Rank {
			f, err = t.fichaJcj(ch)
			return err
		}
		f, err = t.ficha(ch)
		return err
	})
	return f, s, err
}

// Recarga devuelve la ficha actualizada de un héroe en plena partida.
func (j *Juego) Recarga(ctx context.Context, uid string, h int64) (*Ficha, error) {
	var f *Ficha
	_, err := j.Op(ctx, uid, "recarga", "", func(t *Tx) error {
		ch, err := t.heroe(h)
		if err != nil {
			return err
		}
		f, err = t.ficha(ch)
		return err
	})
	return f, err
}

// fichaJcj prepara a un héroe para un combate puntuable: todos llevan el mismo equipo de nivel 100 y solo
// deciden la clase, los talentos, las habilidades elegidas y la destreza.
func (t *Tx) fichaJcj(ch *rpg.Char) (*Ficha, error) {
	f, err := t.ficha(ch)
	if err != nil {
		return nil, err
	}
	ct := t.J.C
	n := ct.Pvp.Norm.Lvl
	c := ct.Classes[ch.Class]
	k, its := rpg.Kit(t.J.G, rand.New(rand.NewSource(mapa.Semilla("jcj:"+ch.Class))), ch.Class, n, rpg.KitOpt{})
	k.UID, k.ID, k.Name, k.Look, k.Title, k.Prest, k.Aura = ch.UID, ch.ID, ch.Name, ch.Look, ch.Title, 0, ch.Aura
	pts := 0
	for _, b := range ch.Talents {
		for _, r := range b {
			pts += r
		}
	}
	if pts >= rpg.TalentPoints(ct, n) && rpg.CheckTalents(ct, c, n, ch.Talents) == nil {
		k.Talents = ch.Talents
	}
	llena := true
	for i, id := range ch.Load {
		sk := ct.Skills[id]
		llena = llena && sk != nil && sk.Class == ch.Class && sk.Ult == (i == 4)
	}
	if llena {
		k.Load = ch.Load
	}
	for id, s := range k.Skills {
		if x := ch.Skills[id]; x != nil && x.A > 0 {
			s.A = x.A
		}
	}
	s := rpg.Build(ct, k, its, &rpg.Extras{UID: t.UID, Nick: t.Nick, Tag: f.S.Guild})
	s.UID, s.CID, s.Guild, s.Mem = f.S.UID, f.S.CID, f.S.Guild, f.Mem
	f.S = s
	return f, nil
}

// ---- Construcción de la partida ----

// Mundo crea la simulación que corresponde a un plan.
func (j *Juego) Simula(p *Plan) (*sim.World, error) {
	ct := j.C
	cfg := sim.Cfg{C: ct, Diff: ct.Diffs[p.Dif], Seed: p.Seed, Affixes: p.Af, Unix: j.Ahora().Unix()}
	var md sim.Mode
	jefe := func(tipo string, tmax float64) error {
		b := ct.Bosses[p.Ref]
		if b == nil {
			return fmt.Errorf("jefe %q", p.Ref)
		}
		tema := b.Reg
		if tema == "" {
			tema = j.regionDe(p.Lvl).ID
		}
		r := 17.0
		if tipo == "mundial" {
			r = 24
		}
		cfg.Map = mapa.Arena(tema, r, 0, p.Seed)
		md = &sim.ModoJefe{B: b, Lvl: p.Lvl, Tipo: tipo, TMax: tmax}
		return nil
	}
	var err error
	switch p.Modo {
	case MRegion:
		g := ct.RegionBy[p.Ref]
		cfg.Map = mapa.Region(ct, g)
		md = &sim.ModoRegion{R: g}
	case MMazmorra:
		d := ct.Dungeons[p.Ref]
		cfg.Map = mapa.Mazmorra(d, p.Seed)
		md = &sim.ModoMazmorra{D: d, R: ct.RegionBy[d.Reg], Lvl: p.Lvl}
	case MAltar:
		err = jefe("altar", 0)
	case MSecreto:
		err = jefe("secreto", 0)
	case MEvento:
		err = jefe("evento", 0)
	case MMundial:
		err = jefe("mundial", 900)
	case MGremio:
		err = jefe("gremio", 360)
	case MArena:
		for _, g := range ct.Regions {
			if g.Arena.ID == p.Ref {
				cfg.Map = mapa.Arena(g.Arena.Theme, 17, 5, p.Seed)
				md = &sim.ModoArena{Reg: g, Lvl: p.Lvl, Max: 50}
			}
		}
	case MFosa:
		piso := max(1, p.Piso)
		seed := p.Seed % (1 << 40)
		cfg.Map = mapa.Cueva(ct.Regions[(piso-1)/5%len(ct.Regions)].ID, seed+int64(piso)*104729)
		md = &sim.ModoFosa{Piso: piso, Lvl: p.Lvl, Seed: seed}
	case MJcj:
		x := j.modoJcj(p.Ref)
		if x == nil {
			return nil, fmt.Errorf("modalidad %q", p.Ref)
		}
		temas := ct.Regions
		cfg.PvP = true
		cfg.Map = mapa.Duelo(temas[int(uint64(p.Seed)%uint64(len(temas)))].ID, x.Teams, p.Seed)
		meta := x.Rounds
		if x.Kills > 0 {
			meta = x.Kills
		}
		md = &sim.ModoDuelo{Asigna: p.Eq, Equipos: x.Teams, FFA: x.ID == "caos", Meta: meta, Ranked: p.Rank}
	default:
		err = fmt.Errorf("modo %q", p.Modo)
	}
	if err != nil {
		return nil, err
	}
	if md == nil || cfg.Map == nil {
		return nil, fmt.Errorf("plan %s/%s no realizable", p.Modo, p.Ref)
	}
	w := sim.New(cfg)
	w.Mode = md
	md.Start(w)
	return w, nil
}

func (j *Juego) modoJcj(id string) *content.PvpMode {
	for _, m := range j.C.Pvp.Modes {
		if m.ID == id {
			return m
		}
	}
	return nil
}

// ---- Combates entre jugadores ----

// Rival es el resultado de un participante en un combate.
type Rival struct {
	UID    string `json:"uid"`
	H      int64  `json:"h"`
	Nick   string `json:"nick"`
	Eq     int    `json:"eq"`
	Puesto int    `json:"pos"` // 1 = ganador
	Bajas  int    `json:"k"`
	Caidas int    `json:"d"`
	Huye   bool   `json:"huye"`
	R0     int    `json:"r0"` // valoración antes y después
	R1     int    `json:"r1"`
	Honor  int64  `json:"honor"`
}

// ValoracionDe devuelve la puntuación de una cuenta en una modalidad.
func (j *Juego) ValoracionDe(ctx context.Context, uid, modo string) (int, error) {
	r := j.C.Pvp.Start
	_, err := j.Op(ctx, uid, "valoracion", "", func(t *Tx) error {
		r = t.pvp(modo).R
		return nil
	})
	return r, err
}

func (t *Tx) pvp(modo string) *PvpSt {
	p := t.D.Pvp[modo]
	if p == nil {
		p = &PvpSt{R: t.J.C.Pvp.Start, Max: t.J.C.Pvp.Start}
		t.D.Pvp[modo] = p
	}
	return p
}

func elo(a, b float64) float64 { return 1 / (1 + pow10((b-a)/400)) }

// TerminaJcj reparte valoración, honor y estadísticas al acabar un combate. Puede repetirse sin duplicar nada.
func (j *Juego) TerminaJcj(ctx context.Context, run string, p *Plan, l []*Rival) error {
	sort.SliceStable(l, func(a, b int) bool { return l[a].Puesto < l[b].Puesto })
	antes := map[string]int{}
	for _, r := range l {
		v, err := j.ValoracionDe(ctx, r.UID, p.Ref)
		if err != nil {
			return err
		}
		antes[r.UID] = v
	}
	media := map[int]float64{}
	n := map[int]float64{}
	for _, r := range l {
		media[r.Eq] += float64(antes[r.UID])
		n[r.Eq]++
	}
	for k := range media {
		media[k] /= n[k]
	}
	var bono float64
	ev, _ := j.Eventos(j.Ahora())
	for _, e := range ev {
		bono += e.RMods["honor"]
	}
	for _, r := range l {
		r := r
		_, err := j.Op(ctx, r.UID, "jcj", "jcj:"+run, func(t *Tx) error {
			st := t.pvp(p.Ref)
			gana := r.Puesto == 1
			d := 0.0
			riv := 0
			rep := 0
			for _, o := range l {
				if o.Eq == r.Eq {
					continue
				}
				riv++
				k := "vs:" + o.UID // los mismos rivales una y otra vez dejan de puntuar
				x := t.D.Lim[k]
				if x.P != Dia(t.Now) {
					x = Limite{P: Dia(t.Now)}
				}
				rep = max(rep, x.N)
				x.N++
				t.D.Lim[k] = x
			}
			visto := map[int]bool{r.Eq: true}
			for _, o := range l {
				if visto[o.Eq] {
					continue
				}
				visto[o.Eq] = true
				s := 0.5
				if r.Puesto < o.Puesto {
					s = 1
				} else if r.Puesto > o.Puesto {
					s = 0
				}
				d += s - elo(media[r.Eq], media[o.Eq])
			}
			r.R0, r.R1 = st.R, st.R
			if p.Rank && riv > 0 {
				k := j.C.Pvp.K
				if st.W+st.L < 10 {
					k *= 1.5
				}
				k /= max(1, float64(len(visto)-1)*0.75)
				if rep >= 5 {
					k = 0
				}
				st.R = max(100, st.R+round(k*d))
				st.Max = max(st.Max, st.R)
				if gana {
					st.W++
					st.Rac = max(1, st.Rac+1)
				} else {
					st.L++
					st.Rac = min(-1, st.Rac-1)
				}
				st.T = t.D.Tem.N
				r.R1 = st.R
				t.maximo("max:rating", int64(st.R))
				nick, v, m := t.Nick, int64(st.R), map[string]any{"w": st.W, "l": st.L}
				t.Tras(func() { t.J.Ext.Puntua("jcj_"+p.Ref, r.UID, nick, v, int64(st.W), m) })
			}
			if r.Huye {
				return t.anotaPartida(run, p, r.H, false, "huida", 0, 0, len(l), r)
			}
			if p.Rank && rep < 10 {
				h := j.C.Pvp.Honor["loss"]
				if gana {
					h = j.C.Pvp.Honor["win"]
				}
				r.Honor = int64(float64(h) * (1 + bono/100))
				if err := t.Da("honor", r.Honor); err != nil {
					return err
				}
				ch, err := t.heroe(r.H)
				if _, ok := EsDeJuego(err); ok {
					ch = nil
				} else if err != nil {
					return err
				}
				if err = t.hecho(ch, Hecho{T: "pvp", ID: "play", N: 1}); err != nil {
					return err
				}
				if gana {
					if err = t.hecho(ch, Hecho{T: "pvp", ID: "win", N: 1}); err != nil {
						return err
					}
				}
			}
			return t.anotaPartida(run, p, r.H, gana, "fin", 0, int64(r.Bajas), len(l), r)
		})
		if err != nil {
			return err
		}
	}
	return nil
}

func (t *Tx) anotaPartida(run string, p *Plan, h int64, ok bool, why string, dur float64, pts int64, n int, data any) error {
	_, err := t.exec(`INSERT INTO fe_run (partida, uid, char_id, modo, ref, dif, ok, fin, dur, puntos, grupo, data) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12::jsonb)`,
		run, t.UID, h, p.Modo, p.Ref, p.Dif, ok, why, dur, pts, n, js(data))
	return err
}
