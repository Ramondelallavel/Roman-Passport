package piloto

import (
	"os"
	"strconv"
	"strings"
	"testing"

	"forja/internal/mapa"
	"forja/internal/sim"
)

// TestVerArena muestra qué hacen los enemigos que quedan cuando una arena se atasca.
func TestVerArena(t *testing.T) {
	id := os.Getenv("ARENA")
	if id == "" {
		t.Skip()
	}
	r := ct.World.RegionBy[id]
	md := &sim.ModoArena{Reg: r, Lvl: r.Arena.Lvl}
	p := monta(mapa.Arena(r.Arena.Theme, 17, 5, 9), md, 0, 5, false, grupo4, r.Arena.Lvl)
	p.juega(1200)
	for _, u := range p.w.Units {
		if u.Dead {
			continue
		}
		if u.AI != nil {
			t.Logf("%s id=%d pos=%.1f,%.1f hp=%.0f%% estado=%d tgt=%v oculto=%v ms=%v efs=%d act=%v", u.Name, u.ID, u.Pos.X, u.Pos.Y, u.Pct()*100, u.AI.State, u.AI.Tgt != nil, u.Hidden, u.Spd, len(u.Effs), u.Act != nil)
		} else {
			t.Logf("%s pos=%.1f,%.1f hp=%.0f%%", u.Name, u.Pos.X, u.Pos.Y, u.Pct()*100)
		}
	}
	for _, l := range p.ls {
		v := l.P.V
		for i, u := range v.Us {
			t.Logf("%s ve %d %s pos=%.1f,%.1f hp=%.0f/%.0f oculto=%v muerto=%v equipo=%d st=%v", l.U.Name, i, u.Def, u.P.X, u.P.Y, u.HP, u.Max, u.Hidden, u.Dead, u.Team, u.St)
		}
		for _, m := range v.ms {
			t.Logf("MEC %d %s uid=%d desde=%.1f hasta=%.1f ids=%v pts=%v prm=%v fl=%v", m.id, m.k, m.uid, m.t0, m.until, m.ids, m.pts, m.prm, m.fl)
		}
		t.Logf("T=%.1f meta=%v usa=%v tgt=%d ms=%d tels=%d zs=%d", v.T, v.Goal, l.P.Usa, l.P.Tgt, len(v.ms), len(v.tels), len(v.zs))
	}
	t.Log(md.Ola, p.w.M.Center, p.w.M.Radius)
}

// TestVerFosa muestra el estado cuando un descenso se detiene.
func TestVerFosa(t *testing.T) {
	if os.Getenv("FOSA") == "" {
		t.Skip()
	}
	md := &sim.ModoFosa{Piso: 1, Lvl: 50, Seed: 5}
	p := monta(mapa.Cueva("bosque", 5+104729), md, 0, 5, false, []string{"cazador"}, 50)
	p.juega(600)
	l := p.ls[0]
	v := l.P.V
	for _, x := range p.w.Units {
		if x.Dead {
			continue
		}
		t.Logf("%s pos=%.1f,%.1f hp=%.0f%% oculto=%v", x.Name, x.Pos.X, x.Pos.Y, x.Pct()*100, x.Hidden)
	}
	for _, x := range v.Props {
		t.Logf("obj %d %s %v on=%v usado=%d hasta=%.1f", x.ID, x.K, x.P, x.On, l.G.usado[x.ID], l.G.hasta[x.ID])
	}
	q := v.M.Cercano(sim.V{X: 27.13, Y: 44.51}, 0.5, false)
	t.Log("ruta", len(v.M.Ruta(l.U.Pos, q, 0.4, false, 30000)), "paso", v.M.PasoLibre(l.U.Pos, q, 0.4, false), "libre", v.M.Libre(q, 1.2, false))
	for y := 36; y < 50; y++ {
		r := ""
		for x := 14; x < 40; x++ {
			c := "."
			if v.M.Bloq(x, y, false) {
				c = "#"
			}
			if x == int(l.U.Pos.X) && y == int(l.U.Pos.Y) {
				c = "Y"
			}
			if x == 27 && y == 44 {
				c = "E"
			}
			r += c
		}
		t.Log(r)
	}
	t.Logf("T=%.1f yo=%v meta=%v usa=%v usaT=%.1f tgt=%d res=%.0f obs=%v usos=%v dones=%d", v.T, l.U.Pos, v.Goal, l.P.Usa, l.P.usaT, l.P.Tgt, l.P.Res, v.Obs, l.G.Usos, v.Dones)
}

// TestVerMaz muestra el estado de una mazmorra atascada: MAZV=id:segundos[:grupo].
func TestVerMaz(t *testing.T) {
	x := strings.Split(os.Getenv("MAZV"), ":")
	if len(x) < 2 {
		t.Skip()
	}
	d := ct.World.Dungeons[x[0]]
	mx, _ := strconv.ParseFloat(x[1], 64)
	g := []string{"barbaro"}
	if len(x) > 2 {
		g = grupo4
	}
	md := &sim.ModoMazmorra{D: d, R: ct.World.RegionBy[d.Reg], Lvl: d.Lvl}
	p := monta(mapa.Mazmorra(d, 77), md, difEnv(), 5, false, g, d.Lvl)
	p.juega(mx)
	for _, x := range p.w.Units {
		if !x.Dead {
			t.Logf("%s id=%d sala=%d pos=%.1f,%.1f hp=%.0f%% oculto=%v", x.Name, x.ID, x.Room, x.Pos.X, x.Pos.Y, x.Pct()*100, x.Hidden)
		}
	}
	for _, x := range p.w.Depura() {
		t.Log(x)
	}
	for _, l := range p.ls {
		v := l.P.V
		for _, x := range v.Props {
			if x.On {
				t.Logf("obj %d %s %v st=%d usado=%d hasta=%.1f", x.ID, x.K, x.P, x.St, l.G.usado[x.ID], l.G.hasta[x.ID])
			}
		}
		me := v.Us[v.Me]
		t.Logf("vista: muerto=%v caido=%v hp=%.0f st=%v pelig=%.0f res=%.0f", me.Dead, me.Down, me.HP, me.St, l.P.peligro(me.P, cand{stop: true}, me.Team), l.P.Res)
		if u := v.Us[l.P.Tgt]; u != nil {
			t.Logf("objetivo %s %v hp=%.0f/%.0f oculto=%v st=%v ve=%v boss=%v", u.Def, u.P, u.HP, u.Max, u.Hidden, u.St, v.M.Ve(me.P, u.P), u.Boss)
		}
		t.Logf("T=%.1f yo=%v sala=%d alc=%v salas=%v meta=%v usa=%v tgt=%d obs=%v", v.T, l.U.Pos, l.G.sala(me.P), l.G.alcanzables(me.P), v.Salas, v.Goal, l.P.Usa, l.P.Tgt, v.Obs)
	}
}
