package partida

import (
	"os"
	"sync"
	"testing"

	"forja/internal/juego"
)

// TestRitmo mide cuánta experiencia y oro por minuto se consigue a cada nivel (RITMO=1). El piloto juega sin
// pausas ni menús: a una persona le cuesta alrededor del doble.
func TestRitmo(t *testing.T) {
	if os.Getenv("RITMO") == "" {
		t.Skip("RITMO=1 para medir la progresión")
	}
	type punto struct {
		lvl                         int
		campo, maz, oro, caidas, un float64
	}
	niveles := []int{1, 6, 12, 20, 30, 40, 50, 60, 70, 80, 90, 98}
	pts := make([]punto, len(niveles))
	var wg sync.WaitGroup
	sem := make(chan struct{}, 4)
	for i, lvl := range niveles {
		wg.Add(1)
		go func() {
			defer wg.Done()
			sem <- struct{}{}
			defer func() { <-sem }()
			m := abre(t)
			reg := m.C.World.Regions[0]
			for _, g := range m.C.World.Regions {
				if lvl >= g.Lvl[0] {
					reg = g
				}
			}
			maz, ml := "", 0
			for _, d := range m.C.World.Dungeons {
				if d.Lvl <= lvl+2 && lvl >= 6 && d.Lvl > ml {
					maz, ml = d.ID, d.Lvl
				}
			}
			pt := punto{lvl: lvl}
			clases := []string{"barbaro", "cazador"}
			for k, c := range clases {
				j := m.nuevo(k+1, c, lvl)
				x0, o0 := j.xpTotal(), j.est.Cur["oro"]
				j.juega(Destino{Modo: juego.MRegion, Ref: reg.ID, Priv: true})
				m.seg(300)
				m.ok(m.a.Abandona(bg, j.uid))
				m.reposa()
				pt.campo += float64(j.xpTotal()-x0) / 5 / float64(len(clases))
				pt.oro += float64(j.est.Cur["oro"]-o0) / 5 / float64(len(clases))
				if maz != "" {
					_, x := foto(j)
					j.juega(Destino{Modo: juego.MMazmorra, Ref: maz})
					if m.acaban(900, j) {
						m.reposa()
						f := j.final()
						if f.Ok {
							pt.maz += float64(j.xpTotal()-x[j]) / (f.T/60 + 0.5)
							pt.un++
						}
					}
				}
			}
			if pt.un > 0 {
				pt.maz /= pt.un
			}
			pts[i] = pt
		}()
	}
	wg.Wait()
	ct := abre(t).C
	h := 0.0
	for i, p := range pts {
		sig := 100
		if i+1 < len(pts) {
			sig = pts[i+1].lvl
		}
		xpm := p.campo
		if p.maz > 0 {
			xpm = (p.campo + p.maz) / 2
		}
		tr := 0.0
		for l := p.lvl; l < sig; l++ {
			f := 1.0
			if i+1 < len(pts) { // el rendimiento crece entre los dos puntos medidos
				b := pts[i+1].campo
				if pts[i+1].maz > 0 {
					b = (b + pts[i+1].maz) / 2
				}
				f = 1 + (b/xpm-1)*float64(l-p.lvl)/float64(sig-p.lvl)
			}
			tr += float64(ct.Prog.XPFor(l)) / (xpm * f)
		}
		h += tr / 60
		t.Logf("nv %3d: región %7.0f xp/min · mazmorra %7.0f xp/min (%.0f/2) · oro %6.0f/min · siguiente nivel %6.0f xp (%.1f min) · hasta nv %d: %.1f h · acumulado %.1f h", p.lvl, p.campo, p.maz, p.un, p.oro, float64(ct.Prog.XPFor(p.lvl)), float64(ct.Prog.XPFor(p.lvl))/xpm, sig, tr/60, h)
	}
}
