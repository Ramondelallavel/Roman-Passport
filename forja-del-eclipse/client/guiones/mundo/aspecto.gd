class_name Aspecto
extends RefCounted
## Traduce objetos y fichas de jugador al modelo, estilo y color con que se dibujan.

## Color de las piezas de armadura de cada región (alfa = intensidad del tinte).
const TINTE_REG := {
	"bosque": Color(.62, .60, .42, .0), "montanas": Color(.62, .68, .80, .38), "desierto": Color(.95, .74, .40, .42), "pantanos": Color(.42, .62, .44, .46),
	"congelado": Color(.62, .84, 1.0, .44), "muertos": Color(.62, .54, .74, .40), "dragon": Color(.92, .34, .24, .46), "eclipse": Color(.56, .42, .92, .34),
}
const NIVEL_REG := {"bosque": 1, "montanas": 2, "desierto": 2, "pantanos": 3, "congelado": 4, "muertos": 4, "dragon": 5, "eclipse": 5}
const LUZ_RAR := [0.0, 0.0, 0.0, .28, .5, .8, 1.25]
const PIEZAS := ["yelmo", "hombreras", "pecho", "guantes", "pantalones", "botas"]


static func indice_reg(ilvl: float) -> int:
	return clampi(int(floor((ilvl + 1.0) / 12.5)), 0, 7)


static func _region(d: Dictionary) -> String:
	if d.has("reg"):
		return d.reg
	return Datos.regiones[indice_reg(d.get("ilvl", 1.0))].id


## Pieza de armadura → [nivel visual 1–5, tinte].
static func pieza(def: String, rar: int) -> Array:
	var d: Dictionary = Datos.objetos.get(def, {})
	if d.is_empty():
		return [1, Color(1, 1, 1, 0)]
	var r := _region(d)
	var n: int = NIVEL_REG.get(r, 1)
	var t: Color = TINTE_REG.get(r, Color(1, 1, 1, 0))
	if d.has("set"):
		var h := float(hash(d.set) % 1000) / 1000.0
		n = 4 if float(d.ilvl) < 60 else 5
		t = Color.from_hsv(h, .55, .95, .50)
	elif rar >= 5:
		n = maxi(n, 5)
		t = Datos.rareza_c(rar)
		t.a = .36
	return [n, t]


## Arma o secundaria → [tipo, estilo, tinte, luz].
static func arma(def: String, rar: int, mejora := 0) -> Array:
	var d: Dictionary = Datos.objetos.get(def, {})
	if d.is_empty():
		return []
	var est := 0
	if d.has("icon"):
		est = int(String(d.icon).get_slice(":", 1))
	else:
		est = indice_reg(d.ilvl)
	if rar >= 6 and d.slot == "arma":
		est = 8
	var t := Color(1, 1, 1, 0)
	if d.has("el") and rar < 6 and rar >= 4:
		t = Datos.ELEM_C[Datos.ELEM.find(d.el)]
		t.a = .34
	var luz := Datos.rareza_c(rar)
	luz.a = LUZ_RAR[clampi(rar, 0, 6)] + clampf((mejora - 6) * .05, 0.0, .6)
	return [d.type, est, t, luz]


const CLASE_DE := {"tela": "mago", "ligera": "cazador", "media": "barbaro", "pesada": "caballero"}


## Icono de un objeto → [nombre en la lámina, tinte]. La armadura se ve como la lleva `clase`.
static func icono(def: String, rar := 0, clase := "") -> Array:
	var d: Dictionary = Datos.objetos.get(def, {})
	if d.is_empty():
		return ["g:info", Color.WHITE]
	match d.slot:
		"arma", "secundaria":
			var a := arma(def, rar)
			return ["%s_%s_%d" % ["a" if d.slot == "arma" else "s", a[0], a[1]], _tenido(a[2])]
		"amuleto", "anillo", "reliquia":
			var n := indice_reg(d.ilvl)
			var g: String = d.slot
			if d.has("icon"):
				g = String(d.icon).get_slice(":", 0).trim_prefix("joya_")
				n = int(String(d.icon).get_slice(":", 1))
			elif g == "anillo" and hash(def) & 1:
				g = "anillo_b"
			return ["j_%s_%d" % [g, n], Color.WHITE]
	if d.has("cls"):
		clase = d.cls
	elif Datos.clases.get(clase, {}).get("armor", "") != d.type:
		clase = CLASE_DE.get(d.type, "caballero")
	var p := pieza(def, rar)
	return ["h_%s_%d_%s" % [clase, p[0], d.slot], _tenido(p[1])]


static func _tenido(t: Color) -> Color:
	var m := maxf(maxf(t.r, t.g), maxf(t.b, .01))
	return Color.WHITE.lerp(Color(t.r / m, t.g / m, t.b / m), clampf(t.a * 1.15, 0.0, .8))


## ¿Puede esa clase llevar el objeto?
static func puede(clase: String, def: String) -> bool:
	var d: Dictionary = Datos.objetos.get(def, {})
	var c: Dictionary = Datos.clases.get(clase, {})
	if d.is_empty() or c.is_empty() or d.get("cls", clase) != clase:
		return false
	match d.slot:
		"arma":
			return c.weapons.has(d.type)
		"secundaria":
			return d.type == c.off
		"amuleto", "anillo", "reliquia":
			return true
	return d.type == c.armor


## Ficha LookJSON de un jugador → argumentos de Figura.viste.
static func jugador(k: Dictionary) -> Dictionary:
	var eq := {}
	var ar := []
	var sec := []
	var q: Variant = k.get("eq")
	if q is Dictionary:
		for r in q:
			var x: Array = q[r]
			if r in PIEZAS:
				eq[r] = pieza(x[0], int(x[1]))
			elif r == "arma":
				ar = arma(x[0], int(x[1]), int(x[2]))
			elif r == "secundaria":
				sec = arma(x[0], int(x[1]), int(x[2]))
	for r in ["pecho", "pantalones", "botas"]:  # nadie va desnudo: ropa sencilla de su clase
		if not eq.has(r):
			eq[r] = [1, Color(1, 1, 1, 0)]
	return {"clase": k.get("c", "caballero"), "look": k.get("l") if k.get("l") is Dictionary else {}, "eq": eq, "arma": ar, "sec": sec, "aura": k.get("au", "")}


## La misma ficha a partir de un héroe propio y su equipo.
static func de_heroe(h: Dictionary, puesto: Dictionary) -> Dictionary:
	var q := {}
	for r in puesto:
		q[r] = [puesto[r].d, puesto[r].r, int(puesto[r].get("p", 0))]  # «p» no viaja cuando es 0
	return jugador({"c": h.cls, "l": h.look, "eq": q, "au": h.get("aura", "")})


static func viste(f: Figura, a: Dictionary) -> void:
	f.viste(a.clase, a.look, a.eq, a.arma, a.sec)
	if a.aura != "" and Datos.cosmeticos.has(a.aura):
		var c := Color(Datos.cosmeticos[a.aura].get("color", "#ffd98a"))
		c.a = .85
		f.pon_aura(c)
