// Package copia mantiene la cuenta tal como la ve el cliente. Es la referencia de cómo el juego del móvil aplica
// los cambios que envía el servidor.
package copia

import (
	"encoding/json"
	"fmt"
	"reflect"
	"sort"

	"forja/internal/juego"
)

// Copia es la cuenta tal como la conoce el cliente. Cada valor recuerda el número del cambio que lo puso, de modo
// que los paquetes que llegan tarde o repetidos nunca pisan datos más nuevos.
type Copia struct {
	E   *juego.Estado
	ver map[string]int64
}

// Pon sustituye la copia por un estado completo.
func (c *Copia) Pon(e *juego.Estado) { c.E, c.ver = e, map[string]int64{} }

// Aplica incorpora un paquete de cambios.
func (c *Copia) Aplica(b []byte) error {
	x := &juego.Sinc{}
	if err := json.Unmarshal(b, x); err != nil {
		return fmt.Errorf("cambios ilegibles: %w", err)
	}
	e := c.E
	if e == nil || x.V == 0 || x.V <= e.V {
		return nil
	}
	pasa := func(k string) bool {
		if x.V <= c.ver[k] {
			return false
		}
		c.ver[k] = x.V
		return true
	}
	for k, v := range x.Cur {
		if pasa("c:" + k) {
			e.Cur[k] = v
		}
	}
	for k, v := range x.Mat {
		if pasa("m:" + k) {
			e.Mat[k] = v
		}
	}
	quita := func(id int64) {
		for i := range e.It {
			if e.It[i].ID == id {
				e.It = append(e.It[:i:i], e.It[i+1:]...)
				return
			}
		}
	}
	for _, it := range x.It {
		if pasa(fmt.Sprint("i:", it.ID)) {
			quita(it.ID)
			e.It = append(e.It, it)
		}
	}
	for _, id := range x.Del {
		if pasa(fmt.Sprint("i:", id)) {
			quita(id)
		}
	}
	for _, h := range x.Ch {
		i := 0
		for i < len(e.Ch) && e.Ch[i].ID != h.ID {
			i++
		}
		if i == len(e.Ch) { // héroe recién creado
			c.ver[fmt.Sprint("p:", h.ID)], c.ver[fmt.Sprint("h:", h.ID)] = x.V, x.V
			e.Ch = append(e.Ch, h)
			continue
		}
		pod, est := e.Ch[i].Pod, e.Ch[i].Est
		if h.Pod > 0 && pasa(fmt.Sprint("p:", h.ID)) { // poder y características solo viajan cuando cambian
			pod, est = h.Pod, h.Est
		}
		if pasa(fmt.Sprint("h:", h.ID)) {
			e.Ch[i] = h
		}
		e.Ch[i].Pod, e.Ch[i].Est = pod, est
	}
	for k, v := range x.Doc {
		if !pasa("d:" + k) {
			continue
		}
		if string(v) == "null" {
			delete(e.Doc, k)
		} else {
			e.Doc[k] = v
		}
	}
	return nil
}

// Diferencias compara la copia con un estado recién leído del servidor.
func (c *Copia) Diferencias(e *juego.Estado) []string {
	var o []string
	dif := func(f string, a ...any) { o = append(o, fmt.Sprintf(f, a...)) }
	norm := func(m map[string]int64) map[string]int64 {
		o := map[string]int64{}
		for k, v := range m {
			if v != 0 {
				o[k] = v
			}
		}
		return o
	}
	if !reflect.DeepEqual(norm(e.Cur), norm(c.E.Cur)) {
		dif("monedas del cliente %v, del servidor %v", c.E.Cur, e.Cur)
	}
	if !reflect.DeepEqual(norm(e.Mat), norm(c.E.Mat)) {
		dif("materiales del cliente %v, del servidor %v", c.E.Mat, e.Mat)
	}
	ids := func(l []*juego.ItemVista) string {
		var s []string
		for _, x := range l {
			s = append(s, fmt.Sprintf("%d:%s:%d:%s", x.ID, x.Def, x.Pod, x.Eq))
		}
		sort.Strings(s)
		return fmt.Sprint(s)
	}
	if a, b := ids(e.It), ids(c.E.It); a != b {
		dif("objetos distintos\ncliente  %s\nservidor %s", b, a)
	}
	if len(e.Ch) != len(c.E.Ch) {
		dif("el cliente tiene %d héroes y el servidor %d", len(c.E.Ch), len(e.Ch))
		return o
	}
	for i := range e.Ch {
		if a, b := e.Ch[i], c.E.Ch[i]; a.ID != b.ID || a.Lvl != b.Lvl || a.XP != b.XP || a.Pod != b.Pod || a.Pts != b.Pts {
			dif("héroe del cliente nv%d xp%d pod%d pts%d, del servidor nv%d xp%d pod%d pts%d", b.Lvl, b.XP, b.Pod, b.Pts, a.Lvl, a.XP, a.Pod, a.Pts)
		}
	}
	for k, v := range e.Doc {
		var a, b any
		_ = json.Unmarshal(v, &a)
		_ = json.Unmarshal(c.E.Doc[k], &b)
		if !reflect.DeepEqual(a, b) {
			dif("sección %q distinta\ncliente  %.300s\nservidor %.300s", k, c.E.Doc[k], v)
		}
	}
	return o
}
