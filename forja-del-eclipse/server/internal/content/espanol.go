package content

import "strings"

// Con antepone una preposición y el artículo que corresponda a un nombre propio:
// Con("a", "el", "Gólem del Invierno") → «al Gólem del Invierno»; Con("de", "", "El Osario") → «del Osario».
func Con(prep, art, nombre string) string {
	for _, a := range []string{"El ", "La ", "Los ", "Las "} {
		if strings.HasPrefix(nombre, a) {
			art, nombre = strings.ToLower(a[:len(a)-1]), nombre[len(a):]
			break
		}
	}
	switch {
	case prep == "a" && art == "el":
		return "al " + nombre
	case prep == "de" && art == "el":
		return "del " + nombre
	}
	if art != "" {
		nombre = art + " " + nombre
	}
	if prep != "" {
		nombre = prep + " " + nombre
	}
	return nombre
}

func mayuscula(s string) string {
	for i, r := range s {
		if i == 0 {
			return strings.ToUpper(string(r)) + s[len(string(r)):]
		}
	}
	return s
}

// Con dice el nombre de la región con su artículo: «al Bosque de los Condenados».
func (g *Region) Con(prep string) string {
	if prep == "" {
		return mayuscula(Con("", g.Art, g.Name))
	}
	return Con(prep, g.Art, g.Name)
}

// Con dice el nombre del jefe con su artículo: «al Dragón Infernal», «a la Urraca Reina».
func (b *Boss) Con(prep string) string {
	if prep == "" {
		return mayuscula(Con("", b.Art, b.Name))
	}
	return Con(prep, b.Art, b.Name)
}

// Plural indica si el nombre pide el verbo en plural («Los Gemelos de Hierro han caído»).
func (b *Boss) Plural() bool {
	return strings.HasPrefix(b.Name, "Los ") || strings.HasPrefix(b.Name, "Las ")
}

// HaCaido es la frase de la victoria.
func (b *Boss) HaCaido() string {
	if b.Plural() {
		return b.Con("") + " han caído"
	}
	return b.Con("") + " ha caído"
}
