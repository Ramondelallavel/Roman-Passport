package juego

import (
	"strings"
	"unicode"
)

// prohibidas en cualquier posición de una palabra; enteras solo si la palabra coincide completa.
var (
	prohibidas = []string{"puta", "puto", "mierda", "cabron", "gilipoll", "maricon", "zorra", "polla", "follar", "follad", "pendej", "chingad", "chingar", "malparid", "subnormal", "retrasad",
		"negrata", "sudaca", "hitler", "violador", "pederast", "fuck", "shit", "bitch", "nigger", "nigga", "faggot", "whore", "rapist", "dickhead", "asshole", "motherf"}
	enteras    = []string{"coño", "joder", "verga", "culero", "nazi", "cunt", "slut", "retard", "violar", "chinga", "maric", "negro de mierda"}
	reservadas = []string{"admin", "moderador", "sistema", "soporte", "forjadeleclipse"}
	inocentes  = strings.NewReplacer("comput", "", "disput", "", "reput", "", "imput", "", "diput", "", "amput", "", "caput", "", "permut", "")
	trad       = map[rune]rune{'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u', 'ü': 'u', '0': 'o', '1': 'i', '3': 'e', '4': 'a', '5': 's', '7': 't', '@': 'a', '$': 's', '!': 'i'}
)

// llano devuelve el texto en minúsculas y solo con letras: tal cual y sin letras repetidas.
func llano(s string) (string, string) {
	var a, b strings.Builder
	var ant rune
	for _, r := range strings.ToLower(s) {
		if x, ok := trad[r]; ok {
			r = x
		}
		if !unicode.IsLetter(r) {
			continue
		}
		a.WriteRune(r)
		if r != ant {
			b.WriteRune(r)
		}
		ant = r
	}
	return inocentes.Replace(a.String()), inocentes.Replace(b.String())
}

func dobles(s string) bool {
	var ant rune
	for _, r := range s {
		if r == ant {
			return true
		}
		ant = r
	}
	return false
}

func contiene(a, b, raiz string) bool {
	return strings.Contains(a, raiz) || (!dobles(raiz) && strings.Contains(b, raiz))
}

func ofensiva(p string) bool {
	a, b := llano(p)
	for _, r := range prohibidas {
		if contiene(a, b, r) {
			return true
		}
	}
	for _, r := range enteras {
		if a == r || b == r || a == r+"s" {
			return true
		}
	}
	return false
}

// Grosero indica si un nombre contiene palabras no permitidas.
func Grosero(s string) bool {
	if ofensiva(s) {
		return true
	}
	a, b := llano(s)
	for _, r := range reservadas {
		if contiene(a, b, r) {
			return true
		}
	}
	return false
}

// Censura cubre con asteriscos las palabras ofensivas de un mensaje.
func Censura(s string) string {
	w := strings.Split(s, " ")
	for i, p := range w {
		if ofensiva(p) {
			w[i] = strings.Repeat("*", len([]rune(p)))
		}
	}
	return strings.Join(w, " ")
}

// LimpiaTexto prepara un mensaje de chat: sin caracteres de control ni saltos, y con una longitud máxima.
func LimpiaTexto(s string, n int) string {
	s = strings.Map(func(r rune) rune {
		if r == '\n' || r == '\t' {
			return ' '
		}
		if unicode.IsControl(r) || (r >= 0x202a && r <= 0x202e) || (r >= 0x2066 && r <= 0x2069) {
			return -1
		}
		return r
	}, s)
	s = strings.Join(strings.Fields(s), " ")
	if r := []rune(s); len(r) > n {
		s = string(r[:n])
	}
	return s
}
