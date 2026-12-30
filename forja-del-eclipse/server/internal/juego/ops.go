package juego

import (
	"bytes"
	"context"
	"encoding/json"
)

// registra adapta una operación con parámetros propios a la forma común.
func registra[P any](f func(*Tx, *P) error) func(*Tx, json.RawMessage) error {
	return func(t *Tx, b json.RawMessage) error {
		p := new(P)
		if len(bytes.TrimSpace(b)) > 0 {
			if err := json.Unmarshal(b, p); err != nil {
				return no("Petición no válida")
			}
		}
		return f(t, p)
	}
}

// Ops son las operaciones que puede pedir un jugador sobre su propia cuenta.
var Ops = map[string]func(*Tx, json.RawMessage) error{
	"ajustes":         registra(opAjustes),
	"heroe_crear":     registra(opHeroeCrear),
	"heroe_borrar":    registra(opHeroeBorrar),
	"aspecto":         registra(opAspecto),
	"talentos":        registra(opTalentos),
	"habilidad":       registra(opHabilidad),
	"carga":           registra(opCarga),
	"prestigio":       registra(opPrestigio),
	"estrella":        registra(opEstrella),
	"equipar":         registra(opEquipar),
	"mejor_equipo":    registra(opMejorEquipo),
	"vender":          registra(opVender),
	"desguazar":       registra(opDesguazar),
	"bloquear":        registra(opBloquear),
	"visto":           registra(opVisto),
	"alijo":           registra(opAlijo),
	"forja_info":      registra(opForjaInfo),
	"mejorar":         registra(opMejorar),
	"refundir":        registra(opRefundir),
	"refundir_elige":  registra(opRefundirElige),
	"engarce":         registra(opEngarce),
	"gema":            registra(opGema),
	"gema_fusion":     registra(opGemaFusion),
	"encantar":        registra(opEncantar),
	"fusion_info":     registra(opFusionInfo),
	"fusionar":        registra(opFusionar),
	"ritual":          registra(opRitual),
	"receta":          registra(opReceta),
	"transmutar":      registra(opTransmutar),
	"tienda":          registra(opTienda),
	"comprar":         registra(opComprar),
	"cofre":           registra(opCofre),
	"mision_acepta":   registra(opMisionAcepta),
	"mision_deja":     registra(opMisionDeja),
	"mision_cobra":    registra(opMisionCobra),
	"tarea_cobra":     registra(opTareaCobra),
	"tarea_cambia":    registra(opTareaCambia),
	"temporada":       registra(opTemporada),
	"logro":           registra(opLogro),
	"correo_cobra":    registra(opCorreoCobra),
	"correo_borra":    registra(opCorreoBorra),
	"gremio":          registra(opGremio),
	"gremio_funda":    registra(opGremioFunda),
	"gremio_entra":    registra(opGremioEntra),
	"gremio_resuelve": registra(opGremioResuelve),
	"gremio_invita":   registra(opGremioInvita),
	"gremio_sale":     registra(opGremioSale),
	"gremio_expulsa":  registra(opGremioExpulsa),
	"gremio_rango":    registra(opGremioRango),
	"gremio_ajusta":   registra(opGremioAjusta),
	"gremio_invoca":   registra(opGremioInvoca),
	"reportar":        registra(opReportar),
	"destinos":        registra(opDestinos),
}

// Llama ejecuta una operación por su nombre. La clave, si la hay, evita repetir la operación cuando el cliente
// reintenta tras un corte.
func (j *Juego) Llama(ctx context.Context, uid, op, clave string, b json.RawMessage) (*Sinc, error) {
	f := Ops[op]
	if f == nil {
		return nil, no("Operación desconocida")
	}
	return j.Op(ctx, uid, op, clave, func(t *Tx) error { return f(t, b) })
}

// Consultas son las lecturas que no modifican la cuenta.
var Consultas = map[string]func(*Juego, context.Context, string, json.RawMessage) (any, error){
	"entrar": func(j *Juego, ctx context.Context, uid string, _ json.RawMessage) (any, error) {
		return j.Entra(ctx, uid)
	},
	"mundo": func(j *Juego, _ context.Context, _ string, _ json.RawMessage) (any, error) { return j.Mundo(), nil },
	"buzon": func(j *Juego, ctx context.Context, uid string, _ json.RawMessage) (any, error) {
		return j.Buzon(ctx, uid)
	},
	"gremios": func(j *Juego, ctx context.Context, uid string, b json.RawMessage) (any, error) {
		var p struct {
			Q string `json:"q"`
		}
		if len(b) > 0 && json.Unmarshal(b, &p) != nil {
			return nil, no("Petición no válida")
		}
		return j.BuscaGremios(ctx, uid, p.Q)
	},
	"perfil": func(j *Juego, ctx context.Context, uid string, b json.RawMessage) (any, error) {
		var p struct {
			U string `json:"u"`
			N string `json:"n"`
		}
		if len(b) > 0 && json.Unmarshal(b, &p) != nil {
			return nil, no("Petición no válida")
		}
		return j.Perfil(ctx, p.U, p.N)
	},
}

// Destino indica si un contenido está abierto para el héroe elegido.
type Destino struct {
	Ok  bool   `json:"ok"`
	Por string `json:"por,omitempty"`
	Dif int    `json:"dif"` // dificultad más alta disponible
}

// opDestinos resume qué puede jugar ahora mismo el héroe elegido.
func opDestinos(t *Tx, _ *struct{}) error {
	_, ch, err := t.clase()
	if err != nil {
		return err
	}
	out := map[string]*Destino{}
	mira := func(modo, ref string, difs int) error {
		d := &Destino{}
		for k := 0; k < difs; k++ {
			err := t.permite(ch, &Plan{Modo: modo, Ref: ref, Dif: k}, true)
			if err == nil {
				d.Ok, d.Dif = true, k
				continue
			}
			m, ok := EsDeJuego(err)
			if !ok {
				return err
			}
			if k == 0 {
				d.Por = m
				break
			}
		}
		out[ref] = d
		return nil
	}
	n := len(t.J.C.Diffs)
	for _, g := range t.J.C.Regions {
		if err = mira(MRegion, g.ID, 1); err != nil {
			return err
		}
		if err = mira(MAltar, g.Boss, n); err != nil {
			return err
		}
		if err = mira(MArena, g.Arena.ID, n); err != nil {
			return err
		}
		for _, d := range g.Dungeons {
			if err = mira(MMazmorra, d.ID, n); err != nil {
				return err
			}
		}
	}
	for _, b := range t.J.C.BossL {
		switch b.Kind {
		case "secreto":
			err = mira(MSecreto, b.ID, 1)
		case "evento":
			err = mira(MEvento, b.ID, 1)
		case "mundial":
			err = mira(MMundial, b.ID, 1)
		case "gremio":
			if t.gremio != nil {
				err = mira(MGremio, b.ID, 1)
			}
		}
		if err != nil {
			return err
		}
	}
	if err = mira(MFosa, "fosa", 1); err != nil {
		return err
	}
	t.S.Res = map[string]any{"h": ch.ID, "d": out, "piso": max(1, (int(t.D.St["max:fosa"])/10-1)*10+1)}
	return nil
}

func opReportar(t *Tx, p *struct {
	N string `json:"n"`
	M string `json:"m"`
	X string `json:"x"`
}) error {
	u, err := t.porNick(p.N)
	if err != nil {
		return err
	}
	if u == t.UID {
		return no("No puedes denunciarte a ti mismo")
	}
	k := "reportes"
	l := t.D.Lim[k]
	if l.P != Dia(t.Now) {
		l = Limite{P: Dia(t.Now)}
	}
	if l.N++; l.N > 10 {
		return no("Has enviado demasiadas denuncias hoy")
	}
	t.D.Lim[k] = l
	if _, err = t.exec(`INSERT INTO fe_reporte (de, sobre, motivo, texto) VALUES ($1, $2, $3, $4)`, t.UID, u, corta(p.M, 40), corta(p.X, 500)); err != nil {
		return err
	}
	return nil
}
