package nakama

import (
	"context"
	"net/mail"
	"sort"
	"strings"
	"time"

	"forja/internal/content"
	"forja/internal/juego"
	"forja/internal/seguro"
)

// Orden es una petición del panel de administración.
type Orden struct {
	Que    string          `json:"que"`
	A      string          `json:"a"` // cuenta (nombre o identificador; «*» = todas)
	Horas  float64         `json:"horas"`
	Motivo string          `json:"motivo"`
	Asunto string          `json:"asunto"`
	Texto  string          `json:"texto"`
	Rec    *content.Reward `json:"rec"`
	Cofres []string        `json:"cofres"`
	ID     int64           `json:"id"`
	On     bool            `json:"on"`
	V      string          `json:"v"`
	Correo *SMTP           `json:"correo"`
}

func (m *Modulo) administra(ctx context.Context, quien string, o *Orden) (any, error) {
	d := time.Duration(o.Horas * float64(time.Hour))
	switch o.Que {
	case "estado":
		f, err := m.J.AdmConsulta(ctx, "estado", "")
		if err != nil {
			return nil, err
		}
		v := map[string]any{"db": f, "carga": m.A.Carga(), "version": Version, "desde": m.nace.Unix(), "fallos": seguro.Fallos(), "repetidas": m.J.Repetidas.Load(),
			"mant": m.mant.Load(), "noticia": m.noticia.Load(), "min": m.minima.Load(), "mundo": m.J.Mundo(), "smtp": m.correo().Lista()}
		if n, err := m.nk.StreamCount(0, "", "", ""); err == nil {
			v["conectados"] = n
		}
		return v, nil
	case "catalogo": // nombres para los desplegables del panel
		type par [2]string
		v := map[string][]par{}
		for _, c := range m.C.Currencies {
			v["cur"] = append(v["cur"], par{c.ID, c.Name})
		}
		for _, x := range m.C.Materials {
			v["mat"] = append(v["mat"], par{x.ID, x.Name})
		}
		for id, x := range m.C.Chests {
			v["cofre"] = append(v["cofre"], par{id, x.Name})
		}
		sort.Slice(v["cofre"], func(i, k int) bool { return v["cofre"][i][1] < v["cofre"][k][1] })
		return v, nil
	case "da":
		if strings.TrimSpace(o.Asunto) == "" {
			return nil, no("Escribe un asunto")
		}
		var e *juego.Envio
		if o.Rec != nil || len(o.Cofres) > 0 {
			e = &juego.Envio{R: o.Rec, C: o.Cofres}
			for _, c := range o.Cofres {
				if m.C.Chests[c] == nil {
					return nil, no("Cofre no válido: " + c)
				}
			}
		}
		return m.J.AdmDa(ctx, quien, o.A, o.Asunto, o.Texto, e)
	case "suspende":
		uid, err := m.J.AdmSuspende(ctx, quien, o.A, o.Motivo, d)
		if err != nil || d <= 0 {
			return uid, err
		}
		m.Avisa(uid, juego.AvSancion, "sanción", map[string]any{"t": "Cuenta suspendida: " + o.Motivo})
		m.A.DejaSala(uid)
		seguro.Va("suspensión", func() {
			c, f := context.WithTimeout(context.Background(), 30*time.Second)
			defer f()
			_ = m.A.Abandona(c, uid)
			m.desconecta(c, uid)
		})
		return uid, nil
	case "calla":
		uid, err := m.J.AdmCalla(ctx, quien, o.A, d)
		if err == nil && d > 0 {
			m.Avisa(uid, juego.AvSancion, "sanción", map[string]any{"t": "Se te ha retirado la palabra en los chats durante un tiempo"})
		}
		return uid, err
	case "desconecta":
		uid, _, err := m.J.Quien(ctx, o.A)
		if err != nil {
			return nil, err
		}
		m.desconecta(ctx, uid)
		return uid, m.J.Audita(ctx, quien, "desconexión", uid, nil)
	case "codigo": // para quien ha perdido el acceso y demuestra ser el dueño por otra vía
		uid, nick, err := m.J.Quien(ctx, o.A)
		if err != nil {
			return nil, err
		}
		c, err := m.J.CreaCodigo(ctx, uid)
		if err != nil {
			return nil, err
		}
		return map[string]string{"nick": nick, "cod": c}, m.J.Audita(ctx, quien, "código de recuperación", uid, nil)
	case "atiende":
		return nil, m.J.AdmAtiende(ctx, quien, o.ID)
	case "anuncia":
		if strings.TrimSpace(o.Texto) == "" {
			return nil, no("Escribe el anuncio")
		}
		m.Anuncia("anuncio", map[string]any{"k": juego.AvAnuncio, "t": o.Texto})
		return nil, m.J.Audita(ctx, quien, "anuncio", "", map[string]any{"t": o.Texto})
	case "noticia":
		a := &Aviso{Titulo: o.Asunto, Texto: o.Texto, At: time.Now().Unix()}
		if err := m.J.PonAjuste(ctx, quien, "noticia", a); err != nil {
			return nil, err
		}
		return a, m.ajustes(ctx)
	case "mantenimiento":
		x := &Mantenimiento{On: o.On, Texto: o.Texto}
		if o.On && o.Horas > 0 {
			x.Fin = time.Now().Add(d).Unix()
		}
		if err := m.J.PonAjuste(ctx, quien, "mantenimiento", x); err != nil {
			return nil, err
		}
		if o.On {
			t := o.Texto
			if t == "" {
				t = "El servidor va a cerrar por mantenimiento. Termina lo que estés haciendo: tu progreso se guarda solo"
			}
			m.Anuncia("anuncio", map[string]any{"k": juego.AvAnuncio, "t": t})
		}
		return x, m.ajustes(ctx)
	case "correo": // sin datos, solo consulta; con una dirección en A, envía una prueba
		if o.Correo != nil {
			if o.Correo.Clave == "" && o.Correo.Host == m.correo().Host {
				o.Correo.Clave = m.correo().Clave // no se ha tocado
			}
			if err := o.Correo.revisa(); err != nil {
				return nil, err
			}
			if err := m.J.PonSecreto(ctx, quien, "correo", o.Correo); err != nil {
				return nil, err
			}
			if err := m.ajustes(ctx); err != nil {
				return nil, err
			}
		}
		s := m.correo()
		if o.A != "" {
			if _, err := mail.ParseAddress(o.A); err != nil || !s.Lista() {
				return nil, no("Guarda antes los datos y escribe una dirección de correo válida")
			}
			if err := s.Envia(o.A, "Prueba de correo de Forja del Eclipse", "El correo de tu servidor funciona: los jugadores ya pueden recuperar su contraseña.\r\n"); err != nil {
				return nil, no("No se ha podido enviar: " + err.Error())
			}
		}
		return map[string]any{"host": s.Host, "puerto": s.Puerto, "usuario": s.Usuario, "de": s.De, "clave": s.Clave != ""}, nil
	case "maquina": // sin V, solo consulta
		if o.V != "" {
			if err := laMaquina.pide(o.V, time.Now()); err != nil {
				return nil, err
			}
			if err := m.J.Audita(ctx, quien, "servidor", "", map[string]any{"orden": o.V}); err != nil {
				return nil, err
			}
		}
		return laMaquina.mira(time.Now()), nil
	case "version_min":
		if err := m.J.PonAjuste(ctx, quien, "version_min", strings.TrimSpace(o.V)); err != nil {
			return nil, err
		}
		return o.V, m.ajustes(ctx)
	}
	return m.J.AdmConsulta(ctx, o.Que, o.A)
}
