package piloto

import (
	"fmt"
	"math"
	"math/rand"
	"os"
	"sort"
	"strconv"
	"strings"
	"sync"
	"testing"

	"forja/internal/content"
	"forja/internal/mapa"
	"forja/internal/rpg"
	"forja/internal/sim"
)

// partida monta un mundo con pilotos y lo juega.
type partida struct {
	w     *sim.World
	ls    []*Local
	notas map[string]int
	desc  map[string]int
	bytes int64
}

func monta(m *mapa.Mapa, md sim.Mode, diff int, seed int64, pvp bool, clases []string, lvl int) *partida {
	df := ct.World.Diffs[diff]
	w := sim.New(sim.Cfg{C: ct, Map: m, Seed: seed, Diff: df, PvP: pvp})
	w.Mode = md
	p := &partida{w: w, notas: map[string]int{}, desc: map[string]int{}}
	if a, ok := md.(*sim.ModoDuelo); ok {
		for i := range clases {
			if a.Asigna[fmt.Sprint("u", i)] = i % a.Equipos; a.Equipos == 0 {
				a.Asigna[fmt.Sprint("u", i)] = i
			}
		}
	}
	md.Start(w)
	for i, c := range clases {
		ch, its := rpg.Kit(gen, rand.New(rand.NewSource(seed*31+int64(i))), c, min(100, lvl+df.Lvl), rpg.KitOpt{})
		s := rpg.Build(ct, ch, its, nil)
		s.UID, s.Name = fmt.Sprint("u", i), c
		w.AddPlayer(s)
	}
	for i, u := range w.Players {
		l := NuevoLocal(w, u, seed*7+int64(i))
		l.P.V.Reac, l.P.V.Fallo = 0.28, 0.06
		l.G.Activa = true
		p.ls = append(p.ls, l)
	}
	w.Out = w.Out[:0]
	return p
}

func (p *partida) paso() {
	w := p.w
	for _, l := range p.ls {
		l.Juega()
	}
	w.Step()
	for _, l := range p.ls {
		l.Recibe()
	}
	for _, n := range w.Notes {
		p.notas[n.K]++
		if n.ID != "" {
			p.desc[n.K+":"+n.ID]++
		}
	}
	w.Out, w.Notes = w.Out[:0], w.Notes[:0]
	for _, u := range w.Units {
		if math.IsNaN(u.Pos.X+u.Pos.Y+u.HP+u.Dir) || math.IsInf(u.HP, 0) || u.MaxHP <= 0 {
			panic(fmt.Sprintf("valores no válidos en %s", u.Name))
		}
		if !u.Dead && u.Kind != sim.KMob && !w.M.Libre(u.Pos, 0.3, u.Fly) && w.Tick%20 == 0 {
			det := ""
			for i, d := range w.M.Doors {
				if math.Abs(float64(d.X)-u.Pos.X) < 4 && math.Abs(float64(d.Y)-u.Pos.Y) < 4 {
					det += fmt.Sprintf(" puerta %d %s cerrada=%v %d,%d %dx%d", i, d.Kind, d.Closed, d.X, d.Y, d.W, d.H)
				}
			}
			for y := int(u.Pos.Y) - 3; y <= int(u.Pos.Y)+3; y++ {
				det += "\n"
				for x := int(u.Pos.X) - 5; x <= int(u.Pos.X)+5; x++ {
					c := "."
					if w.M.Bloq(x, y, false) {
						c = "#"
					}
					if x == int(u.Pos.X) && y == int(u.Pos.Y) {
						c = "Y"
					}
					det += c
				}
			}
			panic(fmt.Sprintf("%s dentro de un muro en %v t=%.2f forzado=%v%s", u.Name, u.Pos, w.T, u.Forced, det))
		}
	}
}

func (p *partida) juega(max float64) *sim.Fin {
	for p.w.T < max && p.w.End == nil {
		p.paso()
	}
	for _, l := range p.ls {
		p.bytes += l.E.Bytes
	}
	return p.w.End
}

func (p *partida) kbps() float64 {
	return float64(p.bytes) / float64(len(p.ls)) / math.Max(1, p.w.T) / 1024
}

func (p *partida) resumen() string {
	ks := make([]string, 0, len(p.notas))
	for k, v := range p.notas {
		if k != "habilidad" && k != "esquiva" {
			ks = append(ks, fmt.Sprint(k, "=", v))
		}
	}
	sort.Strings(ks)
	return strings.Join(ks, " ")
}

func muertes(w *sim.World) int {
	n := 0
	for _, u := range w.Players {
		n += u.P.N.Deaths
	}
	return n
}

func enParalelo(n int, f func(i int)) {
	var wg sync.WaitGroup
	sem := make(chan struct{}, 4)
	for i := 0; i < n; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			sem <- struct{}{}
			defer func() { <-sem }()
			f(i)
		}()
	}
	wg.Wait()
}

var grupo4 = []string{"caballero", "asesino", "mago", "paladin"}

func difEnv() int {
	if d := os.Getenv("DIF"); d != "" {
		return int(d[0] - '0')
	}
	return 0
}

// TestMazmorras: las 24 mazmorras se completan en solitario y en grupo, con sus mecánicas propias.
func TestMazmorras(t *testing.T) {
	type job struct {
		d *content.Dungeon
		g []string
	}
	var jobs []job
	for _, d := range ct.World.DungeonL {
		if s := os.Getenv("MAZ"); s != "" && !strings.Contains(d.ID, s) {
			continue
		}
		jobs = append(jobs, job{d, []string{"barbaro"}}, job{d, grupo4})
	}
	out, mal := make([]string, len(jobs)), make([]bool, len(jobs))
	enParalelo(len(jobs), func(i int) {
		j := jobs[i]
		md := &sim.ModoMazmorra{D: j.d, R: ct.World.RegionBy[j.d.Reg], Lvl: j.d.Lvl}
		p := monta(mapa.Mazmorra(j.d, 77), md, difEnv(), 5, false, j.g, j.d.Lvl)
		f := p.juega(1100)
		s := "FALLA"
		why := "límite de tiempo"
		if f != nil {
			why = f.Why
			if f.Ok {
				s = "OK   "
			}
		}
		mal[i] = f == nil || !f.Ok
		uso := map[string]int{}
		at := 0
		for _, l := range p.ls {
			for k, v := range l.G.Usos {
				uso[k] += v
			}
			at += l.G.Atasco
		}
		out[i] = fmt.Sprintf("%s %-20s %-12s L%-3d x%d t=%5.0f muertes=%d atascos=%d %4.1f KB/s fin=%s salas=%v usos=%v | %s", s, j.d.ID, j.d.Gim, j.d.Lvl, len(j.g), p.w.T, muertes(p.w), at, p.kbps(), why, p.ls[0].P.V.Salas, uso, p.resumen())
	})
	n := 0
	for i, s := range out {
		t.Log(s)
		if mal[i] {
			n++
		}
	}
	t.Logf("superadas %d de %d en dificultad %d", len(jobs)-n, len(jobs), difEnv())
	if n > 0 && difEnv() == 0 {
		t.Errorf("mazmorras sin completar: %d de %d", n, len(jobs))
	}
}

// TestArenas: la arena de oleadas progresa y termina.
func TestArenas(t *testing.T) {
	type job struct {
		r *content.Region
		g []string
	}
	var jobs []job
	for _, r := range ct.World.Regions {
		jobs = append(jobs, job{r, []string{"barbaro"}}, job{r, grupo4})
	}
	out, mal := make([]string, len(jobs)), make([]bool, len(jobs))
	enParalelo(len(jobs), func(i int) {
		j := jobs[i]
		md := &sim.ModoArena{Reg: j.r, Lvl: j.r.Arena.Lvl, Max: 0}
		p := monta(mapa.Arena(j.r.Arena.Theme, 17, 5, 9), md, difEnv(), 5, false, j.g, j.r.Arena.Lvl)
		f := p.juega(1500)
		sc := md.Ola
		why := "límite de la prueba"
		if f != nil {
			sc, why = f.Score, f.Why
		}
		mal[i] = sc < 4
		out[i] = fmt.Sprintf("%-10s L%-3d x%d oleadas=%d t=%5.0f muertes=%d fin=%s %4.1f KB/s | %s", j.r.ID, j.r.Arena.Lvl, len(j.g), sc, p.w.T, muertes(p.w), why, p.kbps(), p.resumen())
	})
	for i, s := range out {
		t.Log(s)
		if mal[i] {
			t.Errorf("arena %d demasiado corta", i)
		}
	}
}

// TestFosa: descenso con cambio de mapa entre pisos.
func TestFosa(t *testing.T) {
	out := make([]string, 6)
	mal := make([]bool, 6)
	enParalelo(6, func(i int) {
		g := []string{"cazador"}
		if i%2 == 1 {
			g = grupo4
		}
		lvl := []int{20, 20, 50, 50, 100, 100}[i]
		md := &sim.ModoFosa{Piso: 1, Lvl: lvl, Seed: int64(i + 3)}
		p := monta(mapa.Cueva("bosque", int64(i+3)+104729), md, 0, 5, false, g, lvl)
		f := p.juega(2400)
		sc, why := md.Piso, "límite de la prueba"
		if f != nil {
			sc, why = f.Score, f.Why
		}
		mal[i] = sc < 3
		at := 0
		for _, l := range p.ls {
			at += l.G.Atasco
		}
		out[i] = fmt.Sprintf("L%-3d x%d pisos=%d t=%5.0f muertes=%d atascos=%d fin=%s %4.1f KB/s | %s", lvl, len(g), sc, p.w.T, muertes(p.w), at, why, p.kbps(), p.resumen())
	})
	for i, s := range out {
		t.Log(s)
		if mal[i] {
			t.Errorf("fosa %d: muy pocos pisos", i)
		}
	}
}

// TestDuelos: todos los modos JcJ terminan con un vencedor.
func TestDuelos(t *testing.T) {
	type job struct {
		n, eq int
		ffa   bool
		g     []string
	}
	var jobs []job
	paso := []int{3}
	if os.Getenv("DUELOS") != "" { // tabla completa de clase contra clase
		paso = []int{1, 2, 3, 4, 5, 6, 7, 8, 9}
	}
	for i := range ct.ClassL {
		for _, k := range paso {
			jobs = append(jobs, job{2, 2, false, []string{ct.ClassL[i].ID, ct.ClassL[(i+k)%len(ct.ClassL)].ID}})
		}
	}
	jobs = append(jobs, job{4, 2, false, []string{"caballero", "mago", "asesino", "paladin"}}, job{4, 2, false, []string{"barbaro", "cazador", "nigromante", "druida"}},
		job{4, 4, true, []string{"barbaro", "cazador", "segador", "mago"}})
	out, mal, avisos := make([]string, len(jobs)), make([]bool, len(jobs)), make([]string, len(jobs))
	gana, pierde := map[string]int{}, map[string]int{}
	tot, rondas := 0.0, 0.0
	var mu sync.Mutex
	enParalelo(len(jobs), func(i int) {
		j := jobs[i]
		md := &sim.ModoDuelo{Asigna: map[string]int{}, Equipos: j.eq, FFA: j.ffa, Meta: 2}
		if j.ffa {
			md.Meta = 8
		}
		p := monta(mapa.Duelo("bosque", j.eq, 3), md, 0, 5, true, j.g, 100)
		f := p.juega(900)
		mal[i] = f == nil || f.Team < 0
		for k, l := range p.ls { // quien ya ha vuelto al combate no puede seguir viendo la cuenta atrás de su regreso
			if u := p.w.Players[k]; j.ffa && u.Alive() && l.P.V.Obs["vuelta"] != "" {
				avisos[i] = "«Vuelves al combate» sigue en pantalla de " + u.Name
			}
		}
		if f == nil {
			f = &sim.Fin{Why: "sin terminar"}
		} else if j.n == 2 {
			mu.Lock()
			gana[j.g[f.Team]]++
			pierde[j.g[1-f.Team]]++
			r := float64(md.Marc[0] + md.Marc[1])
			rondas += r
			tot += p.w.T - 7.5 - r*4 - (r-1)*3.5
			mu.Unlock()
		}
		out[i] = fmt.Sprintf("%v ffa=%v gana=%d marcador=%v t=%4.0f fin=%s %4.1f KB/s", j.g, j.ffa, f.Team, md.Marc, p.w.T, f.Why, p.kbps())
	})
	for i, s := range out {
		if len(jobs) < 30 {
			t.Log(s)
		}
		if mal[i] {
			t.Errorf("duelo %d sin resolver", i)
		}
		if avisos[i] != "" {
			t.Errorf("duelo %d: %s", i, avisos[i])
		}
	}
	for _, c := range ct.ClassL {
		if gana[c.ID]+pierde[c.ID] > 3 {
			t.Logf("%-12s gana %2d de %2d", c.ID, gana[c.ID], gana[c.ID]+pierde[c.ID])
		}
	}
	t.Logf("duración media por ronda: %.1f s", tot/math.Max(1, rondas))
}

// TestAjustePvP busca multiplicadores por clase que acerquen los duelos al equilibrio (AJUSTE=iteraciones).
func TestAjustePvP(t *testing.T) {
	it, _ := strconv.Atoi(os.Getenv("AJUSTE"))
	if it == 0 {
		t.Skip()
	}
	if v, err := strconv.ParseFloat(os.Getenv("CURA"), 64); err == nil {
		ct.Pvp.Norm.Heal = v
	}
	n := len(ct.ClassL)
	k := map[string][2]float64{}
	for _, c := range ct.ClassL {
		k[c.ID] = [2]float64{1, 1}
		if v, ok := ct.Pvp.Clase[c.ID]; ok {
			k[c.ID] = v
		}
	}
	sem := 3
	if v, _ := strconv.Atoi(os.Getenv("SEMILLAS")); v > 0 {
		sem = v
	}
	for q := 0; q < it; q++ {
		ct.Pvp.Clase = map[string][2]float64{}
		for a, b := range k {
			ct.Pvp.Clase[a] = b
		}
		type job struct{ a, b, s int }
		var js []job
		for a := 0; a < n; a++ {
			for b := 0; b < n; b++ {
				if a != b {
					for s := 0; s < sem; s++ {
						js = append(js, job{a, b, s + q*sem})
					}
				}
			}
		}
		ptos := make([]float64, n)
		var mu sync.Mutex
		rt, rn := 0.0, 0.0
		enParalelo(len(js), func(i int) {
			j := js[i]
			md := &sim.ModoDuelo{Asigna: map[string]int{}, Equipos: 2, Meta: 2}
			p := monta(mapa.Duelo("bosque", 2, int64(3+j.s)), md, 0, int64(5+j.s*31), true, []string{ct.ClassL[j.a].ID, ct.ClassL[j.b].ID}, 100)
			for _, l := range p.ls { // reflejos de una persona con un teléfono: las flechas rara vez se esquivan andando
				l.P.V.Reac = 0.55
			}
			p.juega(900)
			mu.Lock()
			r := float64(md.Marc[0] + md.Marc[1])
			ptos[j.a] += float64(md.Marc[0]) / math.Max(1, r)
			ptos[j.b] += float64(md.Marc[1]) / math.Max(1, r)
			rn += r
			rt += p.w.T - 7.5 - r*4 - (r-1)*3.5
			mu.Unlock()
		})
		s := ""
		for i, c := range ct.ClassL {
			f := ptos[i] / float64(2*(n-1)*sem)
			s += fmt.Sprintf("%s %.0f%% (%.2f/%.2f)  ", c.ID[:3], f*100, k[c.ID][0], k[c.ID][1])
			g := 1 + (0.5-f)*0.5
			v := k[c.ID]
			v[0] = math.Max(0.7, math.Min(1.5, v[0]*math.Sqrt(g)))
			v[1] = math.Max(0.65, math.Min(1.4, v[1]/math.Sqrt(g)))
			k[c.ID] = v
		}
		t.Logf("%d · ronda %.1f s · %s", q, rt/math.Max(1, rn), s)
	}
}

// TestRegiones: exploración libre con combate, cofres, sucesos, santuarios y secretos.
func TestRegiones(t *testing.T) {
	n := len(ct.World.Regions)
	out, mal := make([]string, n*2), make([]bool, n*2)
	enParalelo(n*2, func(i int) {
		r := ct.World.Regions[i%n]
		g := []string{"barbaro"}
		if i >= n {
			g = grupo4
		}
		lvl := (r.Lvl[0] + r.Lvl[1]) / 2
		md := &sim.ModoRegion{R: r}
		p := monta(mapa.Region(ct, r), md, 0, 5, false, g, lvl)
		for _, l := range p.ls {
			l.G.Nivel = lvl + 4
		}
		mx := 900.0
		p.juega(mx)
		at := 0
		for _, l := range p.ls {
			at += l.G.Atasco
		}
		mal[i] = p.notas["muerte"] < 40 || p.notas["cofre"] == 0
		out[i] = fmt.Sprintf("%-10s x%d L%d muertes=%d atascos=%d %4.1f KB/s | %s", r.ID, len(g), lvl, muertes(p.w), at, p.kbps(), p.resumen())
	})
	for i, s := range out {
		t.Log(s)
		if mal[i] {
			t.Errorf("región %d: muy poca actividad", i)
		}
	}
}
