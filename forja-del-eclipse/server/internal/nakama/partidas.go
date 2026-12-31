package nakama

import (
	"context"
	"database/sql"
	"errors"
	"strconv"
	"sync"

	"github.com/heroiclabs/nakama-common/runtime"

	"forja/internal/partida"
	"forja/internal/seguro"
)

const modulo = "forja"

// sesion es una partida o una sala alojada en Nakama.
type sesion struct {
	m  *Modulo
	a  partida.Alojado
	id string

	mu sync.Mutex
	d  runtime.MatchDispatcher
	ps map[string]runtime.Presence // cuenta → su conexión vigente
}

func (m *Modulo) registraPartidas(ini runtime.Initializer) error {
	return ini.RegisterMatch(modulo, func(context.Context, runtime.Logger, *sql.DB, runtime.NakamaModule) (runtime.Match, error) {
		return &sesion{m: m, ps: map[string]runtime.Presence{}}, nil
	})
}

// Aloja crea la «match» de Nakama que da vida a una partida o a una sala.
func (m *Modulo) Aloja(a partida.Alojado) (string, error) {
	m.mu.Lock()
	m.n++
	k := strconv.FormatInt(m.n, 36)
	m.espera[k] = a
	m.mu.Unlock()
	id, err := m.nk.MatchCreate(context.Background(), modulo, map[string]any{"k": k})
	m.mu.Lock()
	delete(m.espera, k)
	m.mu.Unlock()
	return id, err
}

// Manda entrega un mensaje a un jugador conectado (partida.Red).
func (s *sesion) Manda(uid string, op int64, b []byte) {
	s.mu.Lock()
	p, d := s.ps[uid], s.d
	s.mu.Unlock()
	if p == nil || d == nil {
		return
	}
	if err := d.BroadcastMessage(op, b, []runtime.Presence{p}, nil, true); err != nil {
		s.m.log.Debug("mensaje %d a %s: %v", op, uid, err)
	}
}

// Echa retira a un jugador de la partida (partida.Red).
func (s *sesion) Echa(uid string) {
	s.mu.Lock()
	p, d := s.ps[uid], s.d
	delete(s.ps, uid)
	s.mu.Unlock()
	if p == nil || d == nil {
		return
	}
	if err := d.MatchKick([]runtime.Presence{p}); err != nil {
		s.m.log.Debug("expulsión de %s: %v", uid, err)
	}
}

func (s *sesion) fija(d runtime.MatchDispatcher) {
	s.mu.Lock()
	s.d = d
	s.mu.Unlock()
}

func (s *sesion) MatchInit(ctx context.Context, log runtime.Logger, _ *sql.DB, _ runtime.NakamaModule, p map[string]any) (any, int, string) {
	k, _ := p["k"].(string)
	s.m.mu.Lock()
	s.a = s.m.espera[k]
	s.m.mu.Unlock()
	if s.a == nil {
		return nil, 0, "" // creada desde fuera del juego: Nakama la descarta
	}
	s.id, _ = ctx.Value(runtime.RUNTIME_CTX_MATCH_ID).(string)
	s.a.Abre(s.id, s)
	return s, s.a.Ritmo(), ""
}

func (s *sesion) MatchJoinAttempt(_ context.Context, _ runtime.Logger, _ *sql.DB, _ runtime.NakamaModule, d runtime.MatchDispatcher, _ int64, _ any, p runtime.Presence, _ map[string]string) (any, bool, string) {
	s.fija(d)
	ok := false
	seguro.Corre("admisión", func() { ok = s.a.Admite(p.GetUserId()) })
	if !ok {
		return s, false, "No tienes sitio en esta partida"
	}
	return s, true, ""
}

func (s *sesion) MatchJoin(_ context.Context, _ runtime.Logger, _ *sql.DB, _ runtime.NakamaModule, d runtime.MatchDispatcher, _ int64, _ any, l []runtime.Presence) any {
	s.fija(d)
	for _, p := range l {
		s.mu.Lock()
		s.ps[p.GetUserId()] = p // si vuelve con otra conexión, la nueva sustituye a la anterior
		s.mu.Unlock()
		seguro.Corre("entrada", func() { s.a.Entra(p.GetUserId()) })
	}
	return s
}

func (s *sesion) MatchLeave(_ context.Context, _ runtime.Logger, _ *sql.DB, _ runtime.NakamaModule, _ runtime.MatchDispatcher, _ int64, _ any, l []runtime.Presence) any {
	for _, p := range l {
		s.mu.Lock()
		x := s.ps[p.GetUserId()]
		mia := x != nil && x.GetSessionId() == p.GetSessionId()
		if mia {
			delete(s.ps, p.GetUserId())
		}
		s.mu.Unlock()
		if mia {
			seguro.Corre("salida", func() { s.a.Cae(p.GetUserId()) })
		}
	}
	return s
}

func (s *sesion) MatchLoop(_ context.Context, _ runtime.Logger, _ *sql.DB, _ runtime.NakamaModule, d runtime.MatchDispatcher, _ int64, _ any, l []runtime.MatchData) any {
	for _, x := range l {
		s.mu.Lock()
		p := s.ps[x.GetUserId()]
		s.mu.Unlock()
		if p == nil || p.GetSessionId() != x.GetSessionId() {
			continue
		}
		seguro.Corre("mensaje", func() { s.a.Mensaje(x.GetUserId(), x.GetOpCode(), x.GetData()) })
	}
	sigue := false
	if !seguro.Corre("paso de "+s.id, func() { sigue = s.a.Paso() }) {
		s.acaba() // la partida ha fallado: se salva lo ganado y se cierra sin afectar a las demás
		return nil
	}
	if !sigue {
		if p, ok := s.a.(*partida.Partida); ok {
			s.m.A.Cierra(p)
		}
		return nil
	}
	return s
}

// acaba guarda lo que se pueda de una partida y la olvida.
func (s *sesion) acaba() {
	seguro.Corre("cierre de "+s.id, s.a.Vuelca)
	switch x := s.a.(type) {
	case *partida.Partida:
		s.m.A.Cierra(x)
	case *partida.Sala:
		s.m.A.CierraSala(x)
	}
}

func (s *sesion) MatchTerminate(_ context.Context, _ runtime.Logger, _ *sql.DB, _ runtime.NakamaModule, _ runtime.MatchDispatcher, _ int64, _ any, _ int) any {
	s.acaba()
	return nil
}

func (s *sesion) MatchSignal(context.Context, runtime.Logger, *sql.DB, runtime.NakamaModule, runtime.MatchDispatcher, int64, any, string) (any, string) {
	return s, ""
}

var errServidor = errors.New("error interno del servidor")
