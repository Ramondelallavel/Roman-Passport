package nakama

import (
	"context"
	"encoding/json"
	"time"

	"github.com/heroiclabs/nakama-common/api"
	"github.com/heroiclabs/nakama-common/runtime"

	"forja/internal/juego"
)

// Clasificaciones. Las semanales se cierran con la semana de juego (lunes a las 04:00 UTC) y reparten premios.

type tablaDef struct {
	ID      string  `json:"id"`
	Nombre  string  `json:"n"`
	Grupo   string  `json:"g"`
	Semanal bool    `json:"sem"`
	Fija    bool    `json:"-"` // el valor puede bajar: vale el último
	Premio  float64 `json:"-"`
}

const cierreSemanal = "0 4 * * 1"

func (m *Modulo) tablas() []tablaDef {
	l := []tablaDef{
		{ID: "gremios", Nombre: "Gremios", Grupo: "gremios", Semanal: true},
		{ID: "nivel", Nombre: "Nivel y prestigio", Grupo: "heroes"},
		{ID: "poder", Nombre: "Poder", Grupo: "heroes"},
		{ID: "logros", Nombre: "Logros", Grupo: "heroes"},
		{ID: "fosa", Nombre: "La Fosa", Grupo: "retos", Semanal: true, Premio: 1},
	}
	for _, x := range m.C.Pvp.Modes {
		l = append(l, tablaDef{ID: "jcj_" + x.ID, Nombre: x.Name, Grupo: "coliseo", Semanal: true, Fija: true, Premio: 1})
	}
	for _, g := range m.C.Regions {
		l = append(l, tablaDef{ID: g.Arena.ID, Nombre: g.Arena.Name, Grupo: "arenas", Semanal: true, Premio: 0.35})
	}
	for _, g := range m.C.Regions {
		for _, d := range g.Dungeons {
			l = append(l, tablaDef{ID: "maz_" + d.ID, Nombre: d.Name, Grupo: "mazmorras", Semanal: true, Premio: 0.2})
		}
	}
	return l
}

func (m *Modulo) registraTablas(runtime.Initializer) error {
	ctx := context.Background()
	for _, t := range m.tablas() {
		if t.ID == "gremios" {
			continue
		}
		op, cierre := "best", ""
		if t.Fija {
			op = "set"
		}
		if t.Semanal {
			cierre = cierreSemanal
		}
		if err := m.nk.LeaderboardCreate(ctx, t.ID, true, "desc", op, cierre, map[string]any{"n": t.Nombre, "g": t.Grupo}, true); err != nil {
			return err
		}
	}
	return nil
}

// Puntua anota una marca en una clasificación (juego.Exterior).
func (m *Modulo) Puntua(tabla, uid, nick string, puntos, sub int64, meta map[string]any) {
	m.encola(uid, func() {
		ctx, f := context.WithTimeout(context.Background(), 10*time.Second)
		defer f()
		if _, err := m.nk.LeaderboardRecordWrite(ctx, tabla, uid, nick, puntos, sub, meta, nil); err != nil {
			m.log.Error("clasificación %s de %s: %v", tabla, uid, err)
		}
	})
}

// Marca es una fila de una clasificación.
type Marca struct {
	R  int64           `json:"r"`
	U  string          `json:"u"`
	N  string          `json:"n"`
	P  int64           `json:"p"`
	S  int64           `json:"s,omitempty"`
	M  json.RawMessage `json:"m,omitempty"`
	Yo bool            `json:"yo,omitempty"`
}

func marcas(l []*api.LeaderboardRecord, yo string) []Marca {
	o := []Marca{}
	for _, r := range l {
		x := Marca{R: r.Rank, U: r.OwnerId, N: r.Username.GetValue(), P: r.Score, S: r.Subscore, Yo: r.OwnerId == yo}
		if json.Valid([]byte(r.Metadata)) && r.Metadata != "{}" {
			x.M = json.RawMessage(r.Metadata)
		}
		o = append(o, x)
	}
	return o
}

// tabla devuelve una página de una clasificación: la lista de tablas si no se pide ninguna.
func tabla(c *llamada) (any, error) {
	var p struct {
		ID  string `json:"id"`
		Cur string `json:"cur"`
		Am  bool   `json:"amigos"`
	}
	if err := c.lee(&p); err != nil {
		return nil, err
	}
	l := c.m.tablas()
	if p.ID == "" {
		return l, nil
	}
	var d *tablaDef
	for i := range l {
		if l[i].ID == p.ID {
			d = &l[i]
		}
	}
	if d == nil {
		return nil, no("Esa clasificación no existe")
	}
	fin := int64(0)
	if d.Semanal {
		fin = juego.FinSemana(c.m.J.Ahora())
	}
	if d.ID == "gremios" {
		g, err := c.m.gremiosSemana(c.ctx)
		return map[string]any{"id": d.ID, "gremios": g, "fin": fin}, err
	}
	duenos := []string{c.uid}
	n := 50
	if p.Am {
		s := esAmigo
		f, _, err := c.m.nk.FriendsList(c.ctx, c.uid, 1000, &s, "")
		if err != nil {
			return nil, err
		}
		for _, x := range f {
			duenos = append(duenos, x.User.Id)
		}
		n, p.Cur = 1, ""
	}
	rs, mios, sig, _, err := c.m.nk.LeaderboardRecordsList(c.ctx, d.ID, duenos, n, p.Cur, 0)
	if err != nil {
		if p.Cur != "" {
			return nil, no("Esa página ya no existe")
		}
		return nil, err
	}
	o := map[string]any{"id": d.ID, "fin": fin}
	if p.Am {
		o["l"] = marcas(mios, c.uid)
		return o, nil
	}
	o["l"], o["sig"] = marcas(rs, c.uid), sig
	if len(mios) > 0 {
		o["yo"] = marcas(mios, c.uid)[0]
	}
	return o, nil
}

// gremiosSemana guarda un minuto la clasificación de gremios: la consultan muchos jugadores a la vez.
func (m *Modulo) gremiosSemana(ctx context.Context) ([]juego.PuestoG, error) {
	m.gremios.Lock()
	defer m.gremios.Unlock()
	if m.gremios.l != nil && time.Since(m.gremios.at) < time.Minute {
		return m.gremios.l, nil
	}
	l, err := m.J.TablaGremios(ctx, juego.Semana(m.J.Ahora()), 100)
	if err == nil {
		m.gremios.l, m.gremios.at = l, time.Now()
	}
	return l, err
}

// premiaTablas reparte los premios de las clasificaciones de la semana anterior. Se comprueba en cada vuelta del
// reloj, de modo que un servidor apagado durante el cierre los reparte al volver.
func (m *Modulo) premiaTablas(ctx context.Context) {
	now := m.J.Ahora()
	sem := juego.Semana(now)
	cierre := juego.FinSemana(now) - 7*24*3600
	for _, t := range m.tablas() {
		if t.Premio == 0 {
			continue
		}
		if ya, err := m.J.Marcado(ctx, "rk:"+t.ID, sem-1); err != nil || ya {
			continue
		}
		l, _, _, _, err := m.nk.LeaderboardRecordsList(ctx, t.ID, nil, 100, "", cierre)
		if err != nil {
			m.log.Error("premios de %s: %v", t.ID, err)
			continue
		}
		var p []juego.Puesto
		for i, r := range l {
			p = append(p, juego.Puesto{UID: r.OwnerId, Rango: i + 1, Puntos: r.Score})
		}
		if err = m.J.PremiaTabla(ctx, t.ID, t.Nombre, sem-1, t.Premio, p); err != nil {
			m.log.Error("premios de %s: %v", t.ID, err)
		}
	}
}
