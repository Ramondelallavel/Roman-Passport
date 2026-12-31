package content

import "testing"

func TestCon(t *testing.T) {
	for _, c := range [][4]string{
		{"a", "el", "Gólem del Invierno", "al Gólem del Invierno"}, {"de", "", "El Osario", "del Osario"}, {"a", "", "La Urraca Reina", "a la Urraca Reina"},
		{"en", "las", "Montañas de Hierro", "en las Montañas de Hierro"}, {"a", "", "Morvath, el Ent Ahorcado", "a Morvath, el Ent Ahorcado"},
		{"de", "", "Los Gemelos de Hierro", "de los Gemelos de Hierro"}, {"", "la", "Fortaleza del Dragón", "la Fortaleza del Dragón"},
	} {
		if r := Con(c[0], c[1], c[2]); r != c[3] {
			t.Errorf("Con(%q, %q, %q) = %q; se esperaba %q", c[0], c[1], c[2], r, c[3])
		}
	}
	ct, err := Load()
	if err != nil {
		t.Fatal(err)
	}
	for _, g := range ct.Regions {
		if g.Art == "" {
			t.Errorf("la región %s no tiene artículo", g.ID)
		}
	}
	if s := ct.Bosses["b_gemelos"].HaCaido(); s != "Los Gemelos de Hierro han caído" {
		t.Error(s)
	}
	if s := ct.Bosses["b_dragon_infernal"].HaCaido(); s != "El Dragón Infernal ha caído" {
		t.Error(s)
	}
	if s := ct.RegionBy["desierto"].Con("a"); s != "al Desierto de las Cenizas" {
		t.Error(s)
	}
}
