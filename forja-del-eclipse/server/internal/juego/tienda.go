package juego

import (
	"fmt"
	"hash/fnv"
	"math/rand"

	"forja/internal/rpg"
)

// Rotacion es el género del día del Buhonero.
type Rotacion struct {
	D int64     `json:"d"`
	L []*Genero `json:"l"`
}

// Genero es un objeto a la venta.
type Genero struct {
	It *rpg.Item `json:"it"`
	P  int64     `json:"p"`
	V  bool      `json:"v"` // vendido
}

// GeneroV es la vista de un objeto a la venta.
type GeneroV struct {
	It *ItemVista `json:"it"`
	P  int64      `json:"p"`
	V  bool       `json:"v"`
}

func (t *Tx) rotacion(n int) (*Rotacion, error) {
	d := Dia(t.Now)
	if t.D.Rot != nil && t.D.Rot.D == d {
		return t.D.Rot, nil
	}
	cl, ch, err := t.clase()
	if err != nil {
		return nil, err
	}
	h := fnv.New64a()
	fmt.Fprintf(h, "%s/%d", t.UID, d)
	rng := rand.New(rand.NewSource(int64(h.Sum64())))
	r := &Rotacion{D: d}
	// cada pieza ocupa una ranura distinta, y el arma nunca falta entre las del propio héroe
	sl := []string{"secundaria", "yelmo", "hombreras", "pecho", "guantes", "pantalones", "botas", "amuleto", "anillo", "reliquia"}
	rng.Shuffle(len(sl), func(a, b int) { sl[a], sl[b] = sl[b], sl[a] })
	sl = append([]string{"arma"}, sl...)
	for i := 0; i < n; i++ {
		rar := t.J.G.RollRarity(rng, ch.Lvl, 60, 1)
		if rar > 4 {
			rar = 4
		}
		c := cl
		if i >= n*3/4 { // parte del género es para otros héroes
			c = nil
		}
		it := t.J.G.Item(rng, rar, max(1, ch.Lvl-rng.Intn(3)), sl[i%len(sl)], c, "")
		r.L = append(r.L, &Genero{It: it, P: it.SellGold(t.J.C) * []int64{5, 6, 8, 12, 20}[it.Rar]})
	}
	t.D.Rot = r
	return r, nil
}

func opTienda(t *Tx, p *struct {
	T string `json:"t"`
}) error {
	s := t.J.C.Shops[p.T]
	if s == nil {
		return no("Esa tienda no existe")
	}
	res := map[string]any{"lim": t.D.Lim}
	if s.Rot > 0 {
		r, err := t.rotacion(s.Rot)
		if err != nil {
			return err
		}
		l := []GeneroV{}
		for _, g := range r.L {
			l = append(l, GeneroV{t.J.Vista(g.It), g.P, g.V})
		}
		res["rot"] = l
	}
	t.S.Res = res
	return nil
}

func (t *Tx) periodo(p string) int64 {
	switch p {
	case "dia":
		return Dia(t.Now)
	case "semana":
		return Semana(t.Now)
	}
	return -1
}

func opComprar(t *Tx, p *struct {
	T  string `json:"t"`
	ID string `json:"id"`
	I  int    `json:"i"` // género del día: posición
	N  int    `json:"n"`
}) error {
	s := t.J.C.Shops[p.T]
	if s == nil {
		return no("Esa tienda no existe")
	}
	if p.ID == "" { // equipo del día
		if s.Rot == 0 {
			return no("Artículo no válido")
		}
		r, err := t.rotacion(s.Rot)
		if err != nil {
			return err
		}
		if p.I < 0 || p.I >= len(r.L) {
			return no("Artículo no válido")
		}
		g := r.L[p.I]
		if g.V {
			return no("Ese objeto ya está vendido")
		}
		if n, err := t.enBolsa(); err != nil {
			return err
		} else if n >= t.Cabida() {
			return no("La bolsa está llena")
		}
		if err = t.Paga(rpg.Cost{Cur: map[string]int64{"oro": g.P}}, 1); err != nil {
			return err
		}
		g.V = true
		x := *g.It
		t.suma("compras", 1)
		return t.DaItem(&x, "tienda")
	}
	n := max(1, p.N)
	if n > 99 {
		return no("Cantidad no válida")
	}
	for _, i := range s.Items {
		if i.ID != p.ID {
			continue
		}
		ch, err := t.elegido()
		if err != nil {
			return err
		}
		lvl := 1
		if ch != nil {
			lvl = ch.Lvl
		}
		if lvl < i.Req.Lvl {
			return no("Necesitas nivel %d", i.Req.Lvl)
		}
		if i.Req.Rating > 0 {
			mejor := 0
			for _, x := range t.D.Pvp {
				mejor = max(mejor, x.Max)
			}
			if mejor < i.Req.Rating {
				return no("Necesitas haber alcanzado %d puntos de rango esta temporada", i.Req.Rating)
			}
		}
		if p.T == "gremio" || i.Req.Guild > 0 {
			g, err := t.miGremio()
			if err != nil {
				return err
			}
			if g == nil {
				return no("Necesitas pertenecer a un gremio")
			}
			if g.Lvl < i.Req.Guild {
				return no("Tu gremio debe alcanzar el nivel %d", i.Req.Guild)
			}
		}
		if (i.Give.Cos != "" && tiene(t.D.Cos, i.Give.Cos)) || (i.Give.Title != "" && tiene(t.D.Tit, i.Give.Title)) {
			return no("Ya lo tienes")
		}
		if i.Give.Cos != "" || i.Give.Title != "" {
			n = 1
		}
		if i.Give.Slots > 0 && t.D.Bol+i.Give.Slots*n > 200 {
			return no("La bolsa ya no puede crecer más")
		}
		if i.Give.CharSlot > 0 && t.D.Ran+i.Give.CharSlot*n > 6 {
			return no("Ya tienes todas las ranuras de héroe")
		}
		if (i.Give.Item != nil || i.Give.Chest != "") && ch == nil {
			return no("Elige antes un héroe")
		}
		if i.Limit > 0 {
			per := t.periodo(i.Period)
			k := i.ID
			l := t.D.Lim[k]
			if l.P != per {
				l = Limite{P: per}
			}
			if l.N+n > i.Limit {
				return no("Has alcanzado el límite de compra")
			}
			l.N += n
			t.D.Lim[k] = l
		}
		if err = t.Paga(rpg.Cost{Cur: i.Cost}, int64(n)); err != nil {
			return err
		}
		for k := 0; k < n; k++ {
			if err = t.Premio(ch, &i.Give, "tienda"); err != nil {
				return err
			}
		}
		t.suma("compras", int64(n))
		return nil
	}
	return no("Artículo no válido")
}

// opCofre abre cofres que necesitan llave.
func opCofre(t *Tx, p *struct {
	K string `json:"k"`
	N int    `json:"n"`
}) error {
	c := t.J.C.Chests[p.K]
	if c == nil || c.Key == "" {
		return no("Cofre no válido")
	}
	_, ch, err := t.clase()
	if err != nil {
		return err
	}
	n := max(1, min(10, p.N))
	if err = t.Paga(rpg.Cost{Mat: map[string]int64{c.Key: 1}}, int64(n)); err != nil {
		return err
	}
	for i := 0; i < n; i++ {
		if err = t.cofre(ch, p.K, ch.Lvl, "", 0, "cofre "+p.K); err != nil {
			return err
		}
	}
	return t.hecho(ch, Hecho{T: "chest", ID: p.K, N: int64(n)})
}
