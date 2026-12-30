package content

import (
	"fmt"
	"testing"
)

func TestCarga(t *testing.T) {
	c, err := Load()
	if err != nil {
		t.Fatal(err)
	}
	if len(c.ClassL) != 10 || len(c.BossL) != 54 || len(c.QuestL) != 144 || len(c.Defs) < 600 {
		t.Fatalf("recuento inesperado: %d clases %d jefes %d misiones %d objetos", len(c.ClassL), len(c.BossL), len(c.QuestL), len(c.Defs))
	}
	// Cada aumento y talento debe poder aplicarse sin perder pasos ni crear valores absurdos.
	for _, s := range c.Skills {
		for _, a := range s.Augs {
			x := s.Action.Clone()
			x.Apply(a.Md)
			if len(x.Steps) < len(s.Steps) {
				t.Errorf("%s/%s pierde pasos", s.ID, a.Name)
			}
			for _, st := range x.Steps {
				if st.O == OImpact || st.O == OPath {
					t.Errorf("%s/%s: paso sin portador", s.ID, a.Name)
				}
				if st.Rep > 40 || st.C > 40 {
					t.Errorf("%s/%s: valores absurdos rep=%d c=%f", s.ID, a.Name, st.Rep, st.C)
				}
			}
			same := dump(x) == dump(s.Action)
			if same {
				t.Errorf("%s/%s no cambia nada", s.ID, a.Name)
			}
		}
	}
	// Ídem para modificadores de talentos, únicos y conjuntos.
	chk := func(where string, sk []string, md []Md) {
		for _, id := range sk {
			x := c.Skills[id].Action.Clone()
			x.Apply(md)
		}
		if len(sk) > 0 && len(md) == 0 {
			t.Errorf("%s: habilidades sin modificador", where)
		}
	}
	for _, k := range c.ClassL {
		for _, b := range k.Tree {
			for _, n := range b.Nodes {
				chk(n.Name, n.Sk, n.Md)
				if len(n.Mods)+len(n.On)+len(n.Md) == 0 {
					t.Errorf("%s: talento vacío", n.Name)
				}
			}
		}
	}
	for _, s := range c.SetL {
		for n, p := range s.B {
			chk(s.ID, p.Sk, p.Md)
			if len(p.Mods)+len(p.On)+len(p.Md) == 0 {
				t.Errorf("%s/%d: bonificación vacía", s.ID, n)
			}
		}
	}
}

// dump resume una acción (con sus pasos anidados) para detectar modificadores sin efecto.
func dump(a *Action) string {
	out := fmt.Sprint(a.CD, a.Cost, a.Charges, a.Ch, a.Rng, len(a.Steps))
	a.Each(func(s *Step) {
		c := *s
		c.BasicAdd, c.Do, c.ExSteps, c.OnImpact, c.OnPath, c.Burst, c.BSt, c.Rand, c.BuffSt = nil, nil, nil, nil, nil, nil, nil, nil, nil
		au := ""
		if c.Aura != nil {
			au = fmt.Sprint(c.Aura.Mods)
			c.Aura = nil
		}
		st := ""
		for _, x := range append(append([]StApply(nil), c.St...), c.OnHit...) {
			st += fmt.Sprint(x.St.ID, x.Dur, x.P, x.N)
		}
		c.St, c.OnHit = nil, nil
		out += fmt.Sprintf("|%+v%s%s", c, au, st)
	})
	return out
}
