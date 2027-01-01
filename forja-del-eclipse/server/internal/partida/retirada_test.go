package partida

import (
	"encoding/json"
	"testing"

	"forja/internal/juego"
	"forja/internal/sim"
)

// TestRetirada: quien deja una arena o la Fosa conserva la marca de lo que ha completado, se vaya como se vaya.
func TestRetirada(t *testing.T) {
	m := abre(t)
	a, b, c, d := m.nuevo(1, "barbaro", 40), m.nuevo(2, "mago", 40), m.nuevo(3, "cazador", 40), m.nuevo(4, "paladin", 40)
	rec := func(j *jugador, k string) int64 {
		s, err := m.Entra(bg, j.uid)
		m.ok(err)
		var r map[string]int64
		if x := s.Doc["rec"]; len(x) > 0 {
			m.ok(json.Unmarshal(x, &r))
		}
		return r[k]
	}
	ola := func(j *jugador) *sim.ModoArena { return m.a.De(j.uid).W.Mode.(*sim.ModoArena) }

	// sin una sola oleada completa no hay marca
	a.juega(Destino{Modo: juego.MArena, Ref: "a_bosque"})
	m.hasta(20, func() bool { return ola(a).Ola == 1 })
	x, err := m.a.Retirada(bg, a.uid)
	m.ok(err)
	if x != nil || rec(a, "are:a_bosque") != 0 {
		t.Fatalf("marca sin oleadas completas: %s", x)
	}
	a.sinPartida()

	// a mano, con la cuarta oleada a medias
	a.juega(Destino{Modo: juego.MArena, Ref: "a_bosque"})
	if !m.hasta(400, func() bool { return ola(a).Ola == 4 }) {
		m.vuelcaEstado(a)
		t.Fatal("la arena no llega a la cuarta oleada")
	}
	m.seg(1)
	x, err = m.a.Retirada(bg, a.uid)
	m.ok(err)
	var f Final
	if x == nil || json.Unmarshal(x, &f) != nil || f.Score != 3 || f.Why != "retirada" || !f.Ok || len(f.Grupo) != 1 || f.Tot == nil {
		t.Fatalf("resumen de la retirada: %s", x)
	}
	if n := rec(a, "are:a_bosque"); n != 3 || m.ptos["a_bosque/"+a.uid] != 3 {
		t.Fatalf("marca %d, clasificación %v", n, m.ptos)
	}
	a.sinPartida()
	a.refresca()
	m.cuadra(a)

	// sin batería: nadie vuelve y el sitio caduca
	b.juega(Destino{Modo: juego.MArena, Ref: "a_bosque"})
	if !m.hasta(400, func() bool { return ola(b).Ola == 3 }) {
		t.Fatal("la arena no llega a la tercera oleada")
	}
	b.pierde()
	m.hasta(sitio+20, func() bool { return m.a.De(b.uid) == nil })
	m.reposa()
	if n := rec(b, "are:a_bosque"); n != 2 {
		t.Errorf("quien se queda sin conexión pierde la marca: %d", n)
	}

	// en la Fosa cuenta el último piso superado, también si se apaga el servidor
	c.juega(Destino{Modo: juego.MFosa, Piso: 1})
	d.juega(Destino{Modo: juego.MFosa, Piso: 1})
	piso := func(j *jugador) int { return m.a.De(j.uid).W.Mode.(*sim.ModoFosa).Piso }
	if !m.hasta(900, func() bool { return piso(c) >= 2 && piso(d) >= 2 }) {
		m.vuelcaEstado(c, d)
		t.Fatal("nadie pasa del primer piso")
	}
	pc, pd := int64(piso(c)-1), int64(piso(d)-1)
	x, err = m.a.Retirada(bg, c.uid)
	m.ok(err)
	if json.Unmarshal(x, &f) != nil || int64(f.Score) < pc || rec(c, "fosa") < pc {
		t.Errorf("Fosa: piso %d, marca %d: %s", pc, rec(c, "fosa"), x)
	}
	m.a.De(d.uid).Vuelca()
	m.reposa()
	if rec(d, "fosa") < pd {
		t.Errorf("el apagado pierde la marca de la Fosa: %d < %d", rec(d, "fosa"), pd)
	}
	m.cuadra(c)
}
