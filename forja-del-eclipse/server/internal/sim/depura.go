package sim

import "fmt"

// Depura describe el estado interno (zonas, mecánicas, jefes) para las pruebas.
func (w *World) Depura() []string {
	var out []string
	for i, d := range w.M.Doors {
		if d.Closed {
			out = append(out, fmt.Sprintf("puerta %d %s %d,%d %dx%d", i, d.Kind, d.X, d.Y, d.W, d.H))
		}
	}
	for _, u := range w.Players {
		out = append(out, fmt.Sprintf("héroe %s (%.1f, %.1f) vida %.0f/%.0f caído=%v muerto=%v ausente=%v listo=%v reanima=%d", u.Name, u.Pos.X, u.Pos.Y, u.HP, u.MaxHP, u.Down, u.Dead, u.P.Gone, u.P.Ready, u.P.Revives))
	}
	if m, ok := w.Mode.(*ModoMazmorra); ok {
		for i, s := range m.s {
			d := w.M.Salas[i]
			l := fmt.Sprintf("sala %d %s [%d,%d %dx%d] est=%d ola=%d/%d falta=%d", i, d.Kind, d.X, d.Y, d.W, d.H, s.est, s.ola, s.olas, s.falta)
			for _, u := range s.us {
				if !u.Dead {
					l += fmt.Sprintf(" | %s (%.1f, %.1f) %.0f oculto=%v", u.Name, u.Pos.X, u.Pos.Y, u.HP, u.Hidden)
				}
			}
			for _, p := range s.props {
				l += fmt.Sprintf(" | %s:%d on=%v (%.1f, %.1f)", p.K, p.St, p.On, p.P.X, p.P.Y)
			}
			out = append(out, l)
		}
	}
	for _, z := range w.zones {
		out = append(out, fmt.Sprintf("zona %d (%.1f, %.1f) r=%.1f equipo=%d queda=%.1f", z.ID, z.P.X, z.P.Y, z.S.R, z.E.U.Team, z.Until-w.T))
	}
	for _, x := range w.mechs {
		out = append(out, fmt.Sprintf("mecánica %d %s ct=%v r=%.1f queda=%.1f pts=%v", x.ID, x.K, x.Ct, x.R, x.Until-w.T, x.Pts))
	}
	for _, x := range w.Units {
		if !x.IsBoss() || x.Dead {
			continue
		}
		b := x.Pos
		det := ""
		for y := int(b.Y) - 12; y <= int(b.Y)+12; y++ {
			det += "\n"
			for xx := int(b.X) - 8; xx <= int(b.X)+32; xx++ {
				c := "."
				if w.M.Bloq(xx, y, false) {
					c = "#"
				}
				if xx == int(b.X) && y == int(b.Y) {
					c = "J"
				}
				for _, u := range w.Players {
					if int(u.Pos.X) == xx && int(u.Pos.Y) == y {
						c = "h"
					}
				}
				det += c
			}
		}
		out = append(out, fmt.Sprintf("jefe %s fase=%d r=%.1f vuela=%v forzado=%v acción=%v arena=%v r=%.1f%s", x.Name, x.B.Phase, x.R, x.Fly, x.Forced, x.Act != nil, w.ArC, w.ArR, det))
	}
	return out
}
