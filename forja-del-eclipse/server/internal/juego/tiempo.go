package juego

import (
	"math"
	"time"

	"forja/internal/content"
)

// El día de juego cambia a las 04:00 UTC y la semana, el lunes a la misma hora.
const (
	hora    = 3600
	dia     = 24 * hora
	corteD  = 4 * hora
	corteS  = corteD + 4*dia // 1970-01-05 fue lunes
	ranuraM = 3 * hora       // un jefe mundial cada tres horas
	abierto = 30 * 60        // durante media hora
)

func div(a, b int64) int64 {
	q := a / b
	if a%b < 0 {
		q--
	}
	return q
}

// Dia es el número de día de juego.
func Dia(t time.Time) int64 { return div(t.Unix()-corteD, dia) }

// Semana es el número de semana de juego.
func Semana(t time.Time) int64 { return div(t.Unix()-corteS, 7*dia) }

// FinDia es el instante en que termina el día de juego.
func FinDia(t time.Time) int64 { return (Dia(t)+1)*dia + corteD }

// FinSemana es el instante en que termina la semana de juego.
func FinSemana(t time.Time) int64 { return (Semana(t)+1)*7*dia + corteS }

// Temporada devuelve el número de la temporada en curso, su inicio y su final.
func (j *Juego) Temporada(t time.Time) (n, ini, fin int64) {
	s := &j.C.Season
	e, err := time.Parse("2006-01-02", s.Epoch)
	if err != nil {
		e = time.Unix(corteS, 0)
	}
	e0 := e.Unix() + corteD
	d := int64(s.Weeks) * 7 * dia
	n = max(0, div(t.Unix()-e0, d))
	return n, e0 + n*d, e0 + (n+1)*d
}

// NombreTemporada es el nombre visible de una temporada.
func (j *Juego) NombreTemporada(n int64) string {
	l := j.C.Season.Names
	return l[int(n)%len(l)]
}

// Eventos devuelve los eventos activos y el instante en que acaba cada uno.
func (j *Juego) Eventos(t time.Time) (out []*content.LiveEvent, fin []int64) {
	t = time.Unix(t.Unix()-corteD, 0).UTC()
	hoy := time.Date(t.Year(), t.Month(), t.Day(), 0, 0, 0, 0, time.UTC)
	for _, e := range j.C.LiveEvents {
		activo := func(d time.Time) bool {
			switch {
			case e.From != "":
				k := d.Format("01-02")
				if e.From <= e.To {
					return k >= e.From && k <= e.To
				}
				return k >= e.From || k <= e.To
			case len(e.Dom) > 0:
				for _, x := range e.Dom {
					if d.Day() == x {
						return true
					}
				}
			case len(e.Week) == 2:
				return int(Semana(d.Add(corteD*time.Second)))%e.Week[1] == e.Week[0]
			}
			return false
		}
		if !activo(hoy) {
			continue
		}
		d := hoy
		for i := 0; i < 60 && activo(d); i++ {
			d = d.AddDate(0, 0, 1)
		}
		out = append(out, e)
		fin = append(fin, d.Unix()+corteD)
	}
	return
}

// Mundial describe el jefe mundial de la ranura en curso (o de la siguiente).
type Mundial struct {
	Boss   string `json:"boss"`
	Reg    string `json:"reg"`
	Ranura int64  `json:"n"`
	Ini    int64  `json:"ini"`
	Fin    int64  `json:"fin"`
	Activo bool   `json:"act"`
}

// JefeMundial devuelve el jefe mundial activo o el próximo en aparecer.
func (j *Juego) JefeMundial(t time.Time) Mundial {
	n := div(t.Unix(), ranuraM)
	if t.Unix() >= n*ranuraM+abierto {
		n++
	}
	return j.mundialDe(n, t)
}

func (j *Juego) mundialDe(n int64, t time.Time) Mundial {
	// recorrido fijo que visita las ocho regiones sin repetir y cambia de orden cada día
	k := int((n*3 + n/8) % int64(len(j.C.Regions)))
	g := j.C.Regions[k]
	return Mundial{Boss: g.World, Reg: g.ID, Ranura: n, Ini: n * ranuraM, Fin: n*ranuraM + abierto, Activo: t.Unix() >= n*ranuraM && t.Unix() < n*ranuraM+abierto}
}

// Tramo agrupa a los héroes por nivel en los jefes mundiales; devuelve el tramo y el nivel del jefe.
func Tramo(lvl int) (int, int) {
	switch {
	case lvl < 30:
		return 0, 24
	case lvl < 55:
		return 1, 45
	case lvl < 80:
		return 2, 70
	}
	return 3, 100
}

// AfijosEclipse son los afijos de la semana en dificultad Apocalipsis.
func (j *Juego) AfijosEclipse(t time.Time) []string {
	l := j.C.EclAffix
	s := int(Semana(t))
	a := s % len(l)
	b := (s/len(l)*3 + s*5 + 3) % len(l)
	if a == b {
		b = (b + 1) % len(l)
	}
	return []string{l[a].ID, l[b].ID}
}

func pow10(x float64) float64 { return math.Pow(10, x) }

func round(x float64) int { return int(math.Round(x)) }
