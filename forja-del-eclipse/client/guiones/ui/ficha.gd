class_name Ficha
extends VBoxContainer
## Descripción completa de un objeto: estadísticas, afijos, gemas, poder, conjunto y comparación.

const NARANJA := Color("#ffb066")

var grande := false            ## con el objeto en grande, como en el inventario
const NOMBRE_RANURA := {"arma": "Arma", "secundaria": "Mano secundaria", "anillo": "Anillo", "anillo1": "Anillo I", "anillo2": "Anillo II"}


func _init() -> void:
	add_theme_constant_override("separation", 5)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size_flags_horizontal = Control.SIZE_EXPAND_FILL


# ───────────────────────── textos ─────────────────────────
static func num(v: float) -> String:
	if absf(v - roundf(v)) < .001:
		return Datos.miles(v)
	return ("%.1f" % v).replace(".", ",")


## «+3 % Prob. de crítico»
static func linea(s: String, v: float) -> String:
	var d: Dictionary = Datos.stats.get(s, {"name": s})
	var g := "+" if v >= 0 else "−"
	if d.get("pct", false):
		return "%s%s %% %s" % [g, num(absf(v)), d.name]
	return "%s%s %s" % [g, num(absf(v)), d.name]


static func mods(m: Dictionary) -> String:
	var l := []
	for k in m:
		l.append(linea(k, float(m[k])))
	return ", ".join(l)


## «Épica · Espada · Nivel 34»
static func clase_de(def: String) -> String:
	var d: Dictionary = Datos.objetos.get(def, {})
	if d.is_empty():
		return ""
	match d.slot:
		"arma":
			return Datos.bruto.objetos.weapons[d.type].name
		"secundaria":
			return Datos.bruto.objetos.offs[d.type].name
	var n: String = NOMBRE_RANURA.get(d.slot, String(d.slot).capitalize())
	if d.slot in Aspecto.PIEZAS:
		n += " · armadura " + String({"tela": "de tela", "ligera": "ligera", "media": "media", "pesada": "pesada"}[d.type])
	return n


## Pieza con la que se compara un objeto: la que lleva puesta el héroe en ese hueco (de dos anillos, el peor).
static func rival(it: Dictionary, puesto: Dictionary) -> Dictionary:
	var s: String = Datos.objetos.get(it.d, {}).get("slot", "")
	if s != "anillo":
		return puesto.get(s, {})
	var a: Dictionary = puesto.get("anillo1", {})
	var b: Dictionary = puesto.get("anillo2", {})
	if a.is_empty() or b.is_empty():
		return {}
	return a if float(a.pw) <= float(b.pw) else b


static func suma(it: Dictionary) -> Dictionary:
	var o := {}
	for l in Sesion._l(it, "ln"):
		o[l[0]] = o.get(l[0], 0.0) + float(l[1])
	return o


static func _curva(s: String, l: float) -> float:
	match s:
		"atk":
			return 3.4 + 1.15 * l + .0195 * l * l
		"def":
			return 2.2 + .75 * l
		"hp", "regen":
			return 14 + 1.6 * l + .032 * l * l
	return l


## Estadística y valor de un atributo a un nivel de objeto, calidad (0–1000) y mejora: la misma cuenta que hace el servidor.
static func afijo(i: String, ilvl: float, q: float, plus := 0) -> Array:
	var a: Dictionary = Datos.afijos.get(i, {})
	if a.is_empty():
		return ["", 0.0]
	var v := float(a.lo) + (float(a.hi) - float(a.lo)) * q / 1000.0
	if a.get("flat", false):
		v = maxf(1.0, roundf(v * _curva(a.stat, ilvl) / _curva(a.stat, 100.0)))
	else:
		v = maxf(.1, roundf(v * (.4 + .6 * minf(1.1, ilvl / 100.0)) * 10.0) / 10.0)
	return [a.stat, v * (1.35 if plus >= 20 else 1.2 if plus >= 15 else 1.1 if plus >= 10 else 1.0)]


## Hueco al que va un objeto (de dos anillos, el vacío o el peor).
static func ranura_de(it: Dictionary, puesto: Dictionary) -> String:
	var s: String = Datos.objetos[it.d].slot
	if s != "anillo":
		return s
	if not puesto.has("anillo1"):
		return "anillo1"
	if not puesto.has("anillo2"):
		return "anillo2"
	return "anillo1" if float(puesto.anillo1.pw) <= float(puesto.anillo2.pw) else "anillo2"


# ───────────────────────── montaje ─────────────────────────
## `puesto`: equipo del héroe para comparar; `corta`: sin historia ni precio.
func pon(it: Dictionary, clase := "", puesto := {}, corta := false) -> Ficha:
	Pantalla.vacia(self)
	var d: Dictionary = Datos.objetos.get(it.d, {})
	if d.is_empty():
		add_child(Ui.t("Objeto desconocido", 18, Ui.MAL))
		return self
	var rar := int(it.r)
	var c := Datos.rareza_c(rar)
	var cla := c.lerp(Color.WHITE, .30)
	var plus := int(it.get("p", 0))
	var riv := rival(it, puesto) if it.get("eq", "") == "" else {}
	var f := Ui.fil(12)
	var h := Ui.col(1)
	h.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_child(Ui.parrafo(String(d.name) + (" +%d" % plus if plus else ""), 23 if grande else 20, cla, Ui.titular))
	h.add_child(Ui.parrafo("%s · %s" % [Datos.rareza_n(rar), clase_de(it.d)], 16, Ui.SUAVE))
	var pw := Ui.fil(6)
	pw.add_child(Ui.t("Poder %s" % Datos.miles(it.pw), 19, Ui.ORO, Ui.gorda))
	if not riv.is_empty():
		_dif(pw, float(it.pw) - float(riv.pw), 17)
	pw.add_child(Ui.t("· Nivel %d" % int(it.l), 16, Ui.SUAVE))
	h.add_child(pw)
	if grande:
		f.add_child(h)
		f.add_child(Joya.new(Aspecto.icono(it.d, rar, clase), rar, plus))
	else:
		var r := Rejilla.new(86, 1)
		r.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		r.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var x := Rejilla.de_item(it, clase)
		x.w = false
		r.pon([x])
		f.add_child(r)
		f.add_child(h)
	add_child(f)
	var avisos := []
	if clase != "" and not Aspecto.puede(clase, it.d):
		var q: String = d.get("cls", "")
		avisos.append(["Solo para %s" % Datos.clases[q].name if q != "" else "Tu clase no puede llevarlo", Ui.MAL])
	var hn := int(Sesion.heroe().get("lvl", 100))
	if hn < int(it.get("rq", 0)):
		avisos.append(["Requiere nivel %d" % int(it.rq), Ui.MAL])
	for a in avisos:
		add_child(Ui.t(a[0], 16, a[1]))
	add_child(Ui.divisor())
	# estadísticas
	var sr := suma(riv)
	var sm := suma(it)
	for l in Sesion._l(it, "ln"):
		var v := float(l[1])
		match l[2]:
			"p":
				var g := Ui.fil(8)
				g.add_child(Ui.t(Datos.stats[l[0]].name, 18, Ui.SUAVE))
				g.add_child(Ui.t(num(v), 20, Ui.TXT, Ui.gorda))
				if not riv.is_empty():
					_dif(g, sm[l[0]] - sr.get(l[0], 0.0), 16)
				add_child(g)
			"i":
				add_child(Ui.t(linea(l[0], v), 16, Ui.SUAVE))
			"f":
				add_child(_punto(linea(l[0], v), NARANJA))
			"a":
				add_child(_afijo(linea(l[0], v), float(l[3]) / 1000.0))
	if it.get("e", "") != "" and Datos.encantos.has(it.e):
		var e: Dictionary = Datos.encantos[it.e]
		var niv := int(it.get("et", 1))
		add_child(_punto("%s %s: %s" % [String(e.name).trim_prefix("Encantamiento: "), ["", "I", "II", "III", "IV", "V"][clampi(niv, 0, 5)], linea(e.stat, float(e.v[niv - 1]))], Ui.LILA, "me_encantar"))
	var hu := int(it.get("s", 0))
	if hu > 0:
		var gm: Array = Sesion._l(it, "g")
		for i in hu:
			var g: String = gm[i] if i < gm.size() else ""
			if g == "":
				add_child(_punto("Hueco vacío", Ui.TENUE, "g:gema"))
			else:
				var gd: Dictionary = Datos.gemas[g.get_slice(":", 0)]
				var gl := _punto("%s · %s" % [Ui.nombre_de(g), linea(gd.stat, float(gd.v[int(g.get_slice(":", 1))]))], Color(gd.color).lerp(Color.WHITE, .45), Ui.icono_de(g))
				add_child(gl)
	# poder único
	if d.has("pow"):
		var p := Ui.col(2)
		p.add_child(Ui.t(d.pow.name, 18, NARANJA, Ui.titular))
		p.add_child(Ui.parrafo(d.pow.txt, 16))
		add_child(Ui.panel("Hundido", p))
	if d.has("set"):
		_conjunto(d, clase, puesto)
	if corta:
		return self
	if d.has("lore"):
		add_child(Ui.parrafo("«%s»" % d.lore, 16, Color("#b9a988"), Ui.cursiva))
	if int(it.get("n", 0)) > 0:
		add_child(Ui.parrafo("Pieza ancestral n.º %d%s" % [int(it.n), " · Forjada por %s" % it.b if it.get("b", "") != "" else ""], 16, Datos.rareza_c(6)))
	var pie := Ui.fil(10)
	pie.add_child(Ui.t("Calidad %d %%" % (90 + int(it.get("q", 10))), 15, Ui.TENUE))
	pie.add_child(Ui.t("Nivel necesario %d" % int(it.get("rq", 1)), 15, Ui.TENUE))
	pie.add_child(Ui.hueco())
	pie.add_child(Ui.coste("oro", it.get("sv", 0), -1, 20))
	add_child(pie)
	return self


func _dif(f: Container, v: float, n: int) -> void:
	if absf(v) < .05:
		f.add_child(Ui.t("=", n, Ui.TENUE, Ui.gorda))
		return
	f.add_child(Ui.t(("+" if v > 0 else "−") + num(absf(v)), n, Ui.BIEN if v > 0 else Ui.MAL, Ui.gorda))


func _punto(s: String, c: Color, ic := "g:estrella") -> Control:
	var f := Ui.fil(6)
	var i := Ui.ico(ic, 18, c if ic.begins_with("g:") else Color.WHITE)
	i.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	f.add_child(i)
	f.add_child(Ui.parrafo(s, 17, c))
	return f


## Afijo con la barrita de su calidad dentro del rango posible.
func _afijo(s: String, q: float) -> Control:
	var f := Ui.fil(6)
	var b := Calidad.new()
	b.q = q
	f.add_child(b)
	f.add_child(Ui.parrafo(s, 17, Ui.AZUL if q < .9 else Color("#7dffd0")))
	return f


func _conjunto(d: Dictionary, clase: String, puesto: Dictionary) -> void:
	var s: Dictionary = Datos.conjuntos.get(d.set, {})
	if s.is_empty():
		return
	var n := 0
	for r in puesto:
		if Datos.objetos.get(puesto[r].d, {}).get("set", "") == d.set:
			n += 1
	var c := Ui.col(3)
	c.add_child(Ui.t("%s (%d/%d)" % [s.name, n, s.pieces.size()], 18, Color("#8be08a"), Ui.titular))
	for k in s.b:
		var b: Dictionary = s.b[k]
		var on := n >= int(k)
		var tx: String = "(%s) " % k
		if b.has("name"):
			tx += "%s: %s" % [b.name, b.txt]
		else:
			tx += mods(b.get("mods", {}))
		c.add_child(Ui.parrafo(tx, 16, Color("#a8f0a0") if on else Ui.TENUE))
	add_child(Ui.panel("Hundido", c))
	if clase == "":
		return


class Calidad extends Control:
	var q := 0.0

	func _init() -> void:
		custom_minimum_size = Vector2(18, 18)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		size_flags_vertical = Control.SIZE_SHRINK_CENTER

	func _draw() -> void:
		var c := Color("#5a7bd8").lerp(Color("#7dffd0"), q)
		draw_arc(size / 2, 6.5, 0, TAU, 20, Color(1, 1, 1, .14), 2.5, true)
		draw_arc(size / 2, 6.5, -PI / 2, -PI / 2 + TAU * maxf(.04, q), 20, c, 2.5, true)


## El objeto en grande sobre un halo de su rareza.
class Joya extends Control:
	var _ic: Array
	var _r := 0
	var _p := 0

	func _init(ic: Array, r: int, p := 0, lado := 156.0) -> void:
		_ic = ic
		_r = r
		_p = p
		custom_minimum_size = Vector2(lado, lado)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _draw() -> void:
		var c := Datos.rareza_c(_r)
		var l := size.x
		Ui.dibuja(self, "brillo", Rect2(-l * .14, -l * .14, l * 1.28, l * 1.28), Color(c, .62))
		if _r >= 3:
			Ui.dibuja(self, "rayos", Rect2(-l * .10, -l * .10, l * 1.2, l * 1.2), Color(c.lerp(Color.WHITE, .25), .42))
		var t: Color = _ic[1]
		Ui.dibuja(self, _ic[0], Rect2(l * .03, l * .05, l * .94, l * .94), Color(0, 0, 0, .45))
		Ui.dibuja(self, _ic[0], Rect2(l * .03, l * .02, l * .94, l * .94), t)
		if _p > 0:
			Ui.escribe(self, Ui.gorda, Vector2(l - 6, 26), "+%d" % _p, 25, Color("#ffe9a8"), 2, 7)
