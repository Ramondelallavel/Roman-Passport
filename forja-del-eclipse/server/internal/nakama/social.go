package nakama

import (
	"context"
	"database/sql"
	"encoding/json"
	"sort"
	"strings"

	"github.com/heroiclabs/nakama-common/api"
	"github.com/heroiclabs/nakama-common/rtapi"
	"github.com/heroiclabs/nakama-common/runtime"

	"forja/internal/juego"
	"forja/internal/partida"
)

// ---- Amigos ----

// Estados de una amistad en Nakama.
const (
	esAmigo   = 0
	pedida    = 1 // la he pedido yo
	recibida  = 2 // me la han pedido
	bloqueado = 3
)

const maxAmigos = 120

func (m *Modulo) amistad(ctx context.Context, a, b string) (int, error) {
	n := -1
	err := m.db.QueryRowContext(ctx, `SELECT state FROM user_edge WHERE source_id = $1 AND destination_id = $2`, a, b).Scan(&n)
	if err == sql.ErrNoRows {
		return -1, nil
	}
	return n, err
}

// cercanos indica si dos jugadores se conocen: amigos, misma sala o mismo gremio (y ninguno ha bloqueado al otro).
func (m *Modulo) cercanos(ctx context.Context, a, b string) (bool, error) {
	f, err := m.J.Fichas(ctx, []string{a, b})
	if err != nil {
		return false, err
	}
	if f[a] == nil || f[b] == nil {
		return false, nil
	}
	x, err := m.amistad(ctx, a, b)
	if err != nil {
		return false, err
	}
	y, err := m.amistad(ctx, b, a)
	if err != nil || x == bloqueado || y == bloqueado {
		return false, err
	}
	return x == esAmigo && y == esAmigo || m.A.Juntos(a, b) || f[a].Gid != "" && f[a].Gid == f[b].Gid, nil
}

// Amigo es una entrada de la lista de amigos.
type Amigo struct {
	*juego.FichaJ
	St    int            `json:"st"` // 0 amigo, 1 pedida, 2 recibida, 3 bloqueado
	On    bool           `json:"on"`
	Lugar *partida.Lugar `json:"lugar,omitempty"`
}

func amigos(c *llamada) (any, error) {
	l, _, err := c.m.nk.FriendsList(c.ctx, c.uid, 1000, nil, "")
	if err != nil {
		return nil, err
	}
	var uids []string
	for _, a := range l {
		uids = append(uids, a.User.Id)
	}
	f, err := c.m.J.Fichas(c.ctx, uids)
	if err != nil {
		return nil, err
	}
	lug := c.m.A.Lugares(uids)
	o := []*Amigo{}
	for _, a := range l {
		x := f[a.User.Id]
		if x == nil {
			continue
		}
		y := &Amigo{FichaJ: x, St: int(a.State.GetValue())}
		if y.St == esAmigo {
			y.On = c.m.conectado(a.User.Id)
			if d, ok := lug[x.UID]; ok && y.On {
				y.Lugar = &d
			}
		} else {
			x.Vista = 0
		}
		o = append(o, y)
	}
	sort.SliceStable(o, func(i, k int) bool {
		if o[i].On != o[k].On {
			return o[i].On
		}
		return strings.ToLower(o[i].Nick) < strings.ToLower(o[k].Nick)
	})
	return o, nil
}

type pAmigo struct {
	U string `json:"u"`
	N string `json:"n"`
}

func (c *llamada) otro() (uid, nick string, err error) {
	var p pAmigo
	if err = c.lee(&p); err != nil {
		return
	}
	if p.U == "" {
		p.U = strings.TrimSpace(p.N)
	}
	if uid, nick, err = c.m.J.Quien(c.ctx, p.U); err != nil {
		if _, ok := juego.EsDeJuego(err); ok {
			err = no("No hay ningún jugador con ese nombre")
		}
		return
	}
	if uid == c.uid {
		err = no("Ese eres tú")
	}
	return
}

func amigoPide(c *llamada) (any, error) {
	u, n, err := c.otro()
	if err != nil {
		return nil, err
	}
	if !c.m.cabe("amigo:"+c.uid, 0.2, 15) {
		return nil, no("Espera un poco antes de enviar más solicitudes")
	}
	x, err := c.m.amistad(c.ctx, c.uid, u)
	if err != nil {
		return nil, err
	}
	switch x {
	case esAmigo:
		return nil, no(n + " ya está en tu lista de amigos")
	case pedida:
		return nil, no("Ya le habías enviado una solicitud")
	case bloqueado:
		return nil, no("Has bloqueado a " + n + ". Desbloquéalo primero")
	}
	k := 0
	if err = c.m.db.QueryRowContext(c.ctx, `SELECT count(*) FROM user_edge WHERE source_id = $1 AND state IN (0, 1)`, c.uid).Scan(&k); err != nil {
		return nil, err
	}
	if k >= maxAmigos {
		return nil, no("Tu lista de amigos está llena")
	}
	f, err := c.m.J.FichaDe(c.ctx, c.uid)
	if err != nil || f == nil {
		return nil, err
	}
	if err = c.m.nk.FriendsAdd(c.ctx, c.uid, f.Nick, []string{u}, nil, nil); err != nil {
		return nil, err
	}
	return map[string]any{"n": n, "ya": x == recibida}, nil
}

func amigoQuita(c *llamada) (any, error) {
	u, _, err := c.otro()
	if err != nil {
		return nil, err
	}
	return nil, c.m.nk.FriendsDelete(c.ctx, c.uid, c.nick, []string{u}, nil)
}

func amigoBloquea(c *llamada) (any, error) {
	u, _, err := c.otro()
	if err != nil {
		return nil, err
	}
	return nil, c.m.nk.FriendsBlock(c.ctx, c.uid, c.nick, []string{u}, nil)
}

// ---- Chat ----

// Los canales son «mundo» (todos), «g.<gremio>» (miembros) y los mensajes directos entre amigos. El servidor
// reescribe cada mensaje: el texto se limpia y la firma sale de la base de datos, nunca del cliente.

const salaMundo = "mundo"

func gremioDe(canal string) (string, bool) {
	// identificador de canal de Nakama: «modo.sujeto.contexto.etiqueta»; las salas usan el modo 2
	if p := strings.SplitN(canal, ".", 4); len(p) == 4 && p[0] == "2" {
		return strings.CutPrefix(p[3], "g.")
	}
	return "", false
}

func rechaza(t string) error { return runtime.NewError(t, 7) }

func (m *Modulo) canalPermitido(ctx context.Context, uid string, in *rtapi.ChannelJoin) error {
	switch rtapi.ChannelJoin_Type(in.Type) {
	case rtapi.ChannelJoin_ROOM:
		if in.Target == salaMundo {
			return nil
		}
		if g, ok := strings.CutPrefix(in.Target, "g."); ok {
			if si, err := m.J.EsMiembro(ctx, uid, g); err == nil && si {
				return nil
			}
		}
	case rtapi.ChannelJoin_DIRECT_MESSAGE:
		x, err := m.amistad(ctx, uid, in.Target)
		if err != nil {
			return rechaza("El chat no está disponible ahora")
		}
		if x == esAmigo {
			return nil
		}
		return rechaza("Solo puedes escribir a tus amigos")
	}
	return rechaza("Ese canal no existe")
}

type sobre struct {
	T string `json:"t"`
}

func (m *Modulo) mensajeChat(ctx context.Context, uid string, in *rtapi.ChannelMessageSend) error {
	if !m.cabe("chat:"+uid, 0.6, 5) {
		return rechaza("Escribes demasiado rápido")
	}
	var s sobre
	if len(in.Content) > 2000 || json.Unmarshal([]byte(in.Content), &s) != nil {
		return rechaza("Mensaje no válido")
	}
	t := juego.LimpiaTexto(s.T, 200)
	if t == "" {
		return rechaza("Escribe algo")
	}
	f, err := m.J.FichaDe(ctx, uid)
	if err != nil {
		m.log.Error("chat de %s: %v", uid, err)
		return rechaza("El chat no está disponible ahora")
	}
	switch {
	case f == nil || f.Clase == "":
		return rechaza("Crea antes un héroe")
	case f.Muda:
		return rechaza("No puedes escribir en el chat por ahora")
	}
	if g, ok := gremioDe(in.ChannelId); ok && g != f.Gid {
		return rechaza("Ya no perteneces a ese gremio")
	}
	b, err := json.Marshal(map[string]any{"t": juego.Censura(t), "n": f.Nick, "c": f.Clase, "l": f.Lvl, "p": f.Prest, "g": f.Sigla, "ti": f.Titulo})
	if err != nil {
		return rechaza("Mensaje no válido")
	}
	in.Content = string(b)
	return nil
}

func (m *Modulo) registraSocial(ini runtime.Initializer) error {
	if err := ini.RegisterBeforeRt("ChannelJoin", func(ctx context.Context, _ runtime.Logger, _ *sql.DB, _ runtime.NakamaModule, in *rtapi.Envelope) (*rtapi.Envelope, error) {
		j := in.GetChannelJoin()
		if j == nil {
			return nil, rechaza("Ese canal no existe")
		}
		return in, m.canalPermitido(ctx, valor(ctx, runtime.RUNTIME_CTX_USER_ID), j)
	}); err != nil {
		return err
	}
	if err := ini.RegisterBeforeRt("ChannelMessageSend", func(ctx context.Context, _ runtime.Logger, _ *sql.DB, _ runtime.NakamaModule, in *rtapi.Envelope) (*rtapi.Envelope, error) {
		x := in.GetChannelMessageSend()
		if x == nil {
			return nil, rechaza("Mensaje no válido")
		}
		return in, m.mensajeChat(ctx, valor(ctx, runtime.RUNTIME_CTX_USER_ID), x)
	}); err != nil {
		return err
	}
	return ini.RegisterBeforeListChannelMessages(func(ctx context.Context, _ runtime.Logger, _ *sql.DB, _ runtime.NakamaModule, in *api.ListChannelMessagesRequest) (*api.ListChannelMessagesRequest, error) {
		if g, ok := gremioDe(in.ChannelId); ok {
			if si, err := m.J.EsMiembro(ctx, valor(ctx, runtime.RUNTIME_CTX_USER_ID), g); err != nil || !si {
				return nil, rechaza("Ya no perteneces a ese gremio")
			}
		}
		return in, nil
	})
}

// SaleDeGremio retira a un jugador del canal de un gremio al que ya no pertenece (juego.Exterior).
func (m *Modulo) SaleDeGremio(uid, gremio string) {
	m.encola(uid, func() {
		l, err := m.nk.StreamUserList(2, "", "", "g."+gremio, true, true)
		if err != nil {
			m.log.Warn("canal de gremio: %v", err)
			return
		}
		for _, p := range l {
			if p.GetUserId() == uid {
				_ = m.nk.StreamUserLeave(2, "", "", "g."+gremio, uid, p.GetSessionId())
			}
		}
	})
}
