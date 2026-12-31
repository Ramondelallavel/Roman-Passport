extends Pantalla
## Temporada en curso: sesenta niveles de recompensas que se ganan jugando. No hay pase de pago.

const FUENTE := {"diaria": ["Tarea diaria", "g:calendario"], "semanal": ["Tarea semanal", "g:reloj"], "mazmorra": ["Mazmorra", "g:puerta"], "jefe": ["Jefe de región", "g:craneo"],
	"mundial": ["Jefe mundial", "g:mundo"], "arena": ["Oleada de arena", "g:coliseo"], "pvp": ["Combate del Coliseo", "g:espadas"], "fosa": ["Piso de la Fosa", "g:pozo"], "suceso": ["Suceso de región", "g:bandera"]}

var _reloj: Label
var _t := 0.0
var _des: ScrollContainer


func monta() -> void:
	titulo = "Temporada"
	monedas = ["sellos", "gemas"]
	super()


func abre(_a: Dictionary) -> void:
	_pinta(true)


func refresca(q: Dictionary) -> void:
	if q.is_empty() or q.has("doc"):
		_pinta(false)


func _process(d: float) -> void:
	_t += d
	if _t > 1.0:
		_t = 0.0
		if is_instance_valid(_reloj) and is_visible_in_tree():
			_reloj.text = _falta()


func _falta() -> String:
	return "Termina en %s" % Datos.tiempo(float(Sesion.E.get("mundo", {}).get("temfin", 0)) - Sesion.ahora())


static func datos() -> Dictionary:
	var t: Variant = Sesion.doc("tem")
	var S: Dictionary = Datos.econ.season
	var xp := float(t.get("xp", 0)) if t is Dictionary else 0.0
	var c: Array = t.c if t is Dictionary and t.get("c") is Array else []
	var niv := mini(S.tiers.size(), int(xp / float(S.xp)))
	return {"xp": xp, "c": c.map(func(x: Variant) -> int: return int(x)), "niv": niv}


## Niveles alcanzados que aún no se han cobrado.
static func por_cobrar() -> int:
	if Datos.econ.is_empty():
		return 0
	var d := datos()
	var n := 0
	for i in int(d.niv):
		n += 0 if d.c.has(i) else 1
	return n


func _pinta(centra: bool) -> void:
	var pos := _des.scroll_horizontal if is_instance_valid(_des) else 0
	Pantalla.vacia(cuerpo)
	var S: Dictionary = Datos.econ.season
	var d := datos()
	var niv := int(d.niv)
	var c := Ui.col(10)
	cuerpo.add_child(c)
	var f := Ui.fil(18)
	f.add_child(Ui.ico("me_temporada", 84))
	var a := Ui.col(3)
	a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	a.alignment = BoxContainer.ALIGNMENT_CENTER
	a.add_child(Ui.t(Sesion.E.get("mundo", {}).get("temnom", "Temporada"), 28, Ui.ORO, Ui.titular))
	_reloj = Ui.t(_falta(), 16, Ui.SUAVE)
	a.add_child(_reloj)
	var r := float(d.xp) - niv * float(S.xp)
	var fi := Ui.fil(10)
	fi.add_child(Ui.t("Nivel %d" % niv, 20, Ui.TXT, Ui.gorda))
	var tope: bool = niv >= S.tiers.size()
	var b := Barra.de(1 if tope else r, 1 if tope else S.xp, Color("#b98cff"), "Temporada completada" if tope else "%s / %s para el nivel %d" % [Datos.miles(r), Datos.miles(S.xp), niv + 1], 24)
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	fi.add_child(b)
	a.add_child(fi)
	f.add_child(a)
	var bs := Ui.col(8)
	bs.alignment = BoxContainer.ALIGNMENT_CENTER
	var n := por_cobrar()
	var x := Ui.b("Cobrar todo (%d)" % n if n else "Nada por cobrar", "verde", func() -> void: _cobra(-1), 18, "g:regalo")
	x.disabled = n == 0
	x.custom_minimum_size = Vector2(250, 50)
	bs.add_child(x)
	var y := Ui.b("Tienda de temporada", "azul", func() -> void: Ui.abre("tienda", {"ver": "temporada"}), 18, "g:tienda")
	y.custom_minimum_size = Vector2(250, 50)
	bs.add_child(y)
	f.add_child(bs)
	c.add_child(Ui.panel("", f))
	var h := Ui.fil(8)
	h.size_flags_vertical = Control.SIZE_EXPAND_FILL
	for i in S.tiers.size():
		h.add_child(Peldano.new(i, S.tiers[i], niv, d.c.has(i), func() -> void: _cobra(i)))
	_des = Ui.desliza(h, true)
	_des.custom_minimum_size.y = 262
	c.add_child(Ui.panel("", _des))
	(c.get_child(-1) as Control).size_flags_vertical = Control.SIZE_EXPAND_FILL
	var g := Ui.col(4)
	g.add_child(Ui.t("Cómo se gana experiencia de temporada", 17, Ui.ORO, Ui.titular))
	var m := HFlowContainer.new()
	m.add_theme_constant_override("h_separation", 22)
	m.add_theme_constant_override("v_separation", 4)
	for k: String in FUENTE:
		var q := Ui.fil(6)
		q.add_child(Ui.ico(FUENTE[k][1], 20, Ui.SUAVE))
		q.add_child(Ui.t(FUENTE[k][0], 16, Ui.SUAVE))
		q.add_child(Ui.t("+%s" % Datos.miles(S.xpsrc[k]), 16, Ui.LILA, Ui.gorda))
		m.add_child(q)
	g.add_child(m)
	c.add_child(Ui.panel("", g))
	await get_tree().process_frame
	await get_tree().process_frame
	if is_instance_valid(_des):
		_des.scroll_horizontal = pos if not centra else maxi(0, (niv - (1 if n == 0 else n)) * 158 - 300)


func _cobra(i: int) -> void:
	if await Ui.opera("temporada", {"i": i}) != null:
		Sonido.toca("oro")
		if is_inside_tree():
			_pinta(false)


## Una recompensa del camino.
class Peldano extends BaseButton:
	var i := 0
	var e := 0       ## 0 sin llegar · 1 por cobrar · 2 cobrado
	var l := []

	func _init(k: int, r: Dictionary, niv: int, ya: bool, cb: Callable) -> void:
		i = k
		e = 2 if ya else 1 if k < niv else 0
		l = Premio.lista(r)
		custom_minimum_size = Vector2(150, 240)
		size_flags_vertical = Control.SIZE_EXPAND_FILL
		focus_mode = Control.FOCUS_NONE
		mouse_filter = Control.MOUSE_FILTER_PASS
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		pressed.connect(func() -> void:
			if e == 1:
				cb.call()
			elif l.size():
				Fichas.cosa(l[0]))

	func _notification(q: int) -> void:
		if q == NOTIFICATION_MOUSE_EXIT or q == NOTIFICATION_SCROLL_BEGIN:
			queue_redraw()

	func _draw() -> void:
		var ci := get_canvas_item()
		var hito := (i + 1) % 10 == 0
		# camino
		draw_rect(Rect2(-8, 26, size.x + 16, 6), Color(.16, .14, .22))
		if e > 0:
			draw_rect(Rect2(-8, 26, size.x + 16, 6), Color("#8f63e8"))
		var c := Vector2(size.x / 2, 29)
		draw_circle(c, 20 if hito else 16, Color("#0c0a14"))
		draw_arc(c, 20 if hito else 16, 0, TAU, 40, Color("#b98cff") if e > 0 else Color("#4a4460"), 2.6, true)
		Ui.escribe(self, Ui.gorda, c + Vector2(0, 6), str(i + 1), 17, Color.WHITE if e > 0 else Ui.TENUE, 1, 3)
		var q := Rect2(0, 58, size.x, size.y - 58)
		Ui.nueve(ci, "fila_on" if e == 1 else "fila", q)
		if e == 1:
			Ui.dibuja(self, "brillo", Rect2(q.get_center() - Vector2(80, 90), Vector2(160, 160)), Color(1, .8, .4, .35))
		var os := Color(.5, .5, .55) if e == 2 else Color.WHITE if e == 1 else Color(.82, .82, .86)
		var n := mini(3, l.size())
		var w := 92.0 if n == 1 else 62.0 if n == 2 else 54.0
		var alto := w if n < 3 else w * 2 + 6
		var y := q.position.y + (q.size.y - 34 - alto) / 2
		for j in n:
			var x: Dictionary = l[j]
			var fila := j / 2
			var cols := 1 if n == 1 or (n == 3 and fila == 1) else 2
			var p := Vector2(size.x / 2 - (w / 2 if cols == 1 else w + 3 - (j % 2) * (w + 6)), y + fila * (w + 6))
			var r := Rect2(p, Vector2(w, w))
			if int(x.get("r", -1)) > 0:
				Ui.dibuja(self, "brillo", r.grow(w * .25), Color(Datos.rareza_c(int(x.r)), .4))
			Ui.dibuja(self, x.ic, r, (x.get("t", Color.WHITE) as Color) * os)
			if str(x.get("n", "")) != "":
				Ui.escribe(self, Ui.gorda, r.position + Vector2(w - 2, w), str(x.n), 19 if n == 1 else 15, Color.WHITE, 2, 4)
		var s: String = ["", "¡Cobrar!", "Cobrado"][e]
		if s != "":
			Ui.escribe(self, Ui.gorda, Vector2(size.x / 2, size.y - 14), s, 16, Ui.BIEN if e == 1 else Ui.TENUE, 1, 4)
		else:
			Ui.dibuja(self, "g:candado", Rect2(size.x / 2 - 9, size.y - 32, 18, 18), Color("#5a5f70"))
