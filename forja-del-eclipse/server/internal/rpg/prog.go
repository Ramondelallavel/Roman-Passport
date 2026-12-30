package rpg

import (
	"math"

	"forja/internal/content"
)

// KillXP es la experiencia base por derrotar a un enemigo de nivel ml siendo de nivel pl.
func KillXP(ct *content.Content, ml, pl int, mul float64) float64 {
	p := &ct.Eco.Prog
	v := (p.KillA + p.KillB*float64(ml)) * mul
	d := pl - ml // enemigos muy por debajo dan menos
	if d > 5 {
		v *= math.Max(0.1, 1-0.09*float64(d-5))
	} else if d < -8 { // y los muy por encima no regalan niveles
		v *= math.Max(0.5, 1-0.05*float64(-d-8))
	}
	return v
}

// KillGold es el oro base de un enemigo.
func KillGold(ml int) float64 { l := float64(ml); return 2 + 0.75*l + 0.011*l*l }

// QuestXP es la experiencia de una misión de nivel l.
func QuestXP(ct *content.Content, typ string, l int) int64 {
	f := map[string]float64{"principal": 0.42, "secundaria": 0.30, "cadena": 0.35, "prestigio": 0.35, "diaria": 0.10, "semanal": 0.5}[typ]
	if f == 0 {
		f = 0.25
	}
	return int64(float64(ct.Eco.Prog.XPFor(l)) * f)
}

// QuestGold es el oro de una misión de nivel l.
func QuestGold(typ string, l int) int64 {
	f := map[string]float64{"principal": 22, "secundaria": 16, "cadena": 20, "prestigio": 24, "diaria": 14, "semanal": 80}[typ]
	if f == 0 {
		f = 14
	}
	return int64(KillGold(l) * f)
}

// AddXP suma experiencia y devuelve los niveles ganados.
func AddXP(ct *content.Content, lvl int, xp, gain int64) (int, int64, int) {
	up := 0
	xp += gain
	for lvl < ct.Eco.Prog.MaxLevel && xp >= ct.Eco.Prog.XPFor(lvl) {
		xp -= ct.Eco.Prog.XPFor(lvl)
		lvl++
		up++
	}
	if lvl >= ct.Eco.Prog.MaxLevel {
		xp = 0
	}
	return lvl, xp, up
}

// TalentPoints son los puntos de talento disponibles a un nivel.
func TalentPoints(ct *content.Content, lvl int) int {
	n := lvl - ct.Eco.Prog.TalentFrom + 1
	if n < 0 {
		return 0
	}
	return n
}
