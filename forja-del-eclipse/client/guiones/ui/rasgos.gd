class_name Rasgos
extends VBoxContainer
## Editor del aspecto de un héroe: sexo, rostro, peinado, barba, piel y color del pelo.

signal cambia(look: Dictionary)
signal azar
signal mira(cara: bool)          ## conviene ver de cerca el rostro o el cuerpo entero

var look := {"g": 0, "s": 1, "h": 1, "hc": 1, "f": 0}


static func al_azar(g := -1) -> Dictionary:
	var m := randi() % 2 == 0 if g < 0 else g == 0
	return {"g": 0 if m else 1, "s": randi() % 6, "h": randi_range(1, 8), "hc": randi() % 8, "f": randi() % 3 + (3 * (randi() % 4) if m else 0)}


func _init(l: Dictionary) -> void:
	look = l.duplicate()
	add_theme_constant_override("separation", 9)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size_flags_vertical = Control.SIZE_EXPAND_FILL


func _ready() -> void:
	pinta()


func pon(l: Dictionary) -> void:
	look = l.duplicate()
	pinta()


func _da(k: String, v: int) -> void:
	look[k] = v
	cambia.emit(look)
	mira.emit(k != "g")


func pinta() -> void:
	Pantalla.vacia(self)
	var g := Ui.fil(6)
	var gr := ButtonGroup.new()
	for i in 2:
		var p := Ui.pestana(["Hombre", "Mujer"][i], func() -> void:
			look.f = int(look.get("f", 0)) % 3
			_da("g", i)
			pinta(), gr, int(look.get("g", 0)) == i)
		p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		g.add_child(p)
	add_child(g)
	var f := int(look.get("f", 0))
	_flechas("Rostro", f % 3, 3, func(v: int) -> void: _da("f", v + 3 * int(int(look.f) / 3.0)))
	_flechas("Peinado", int(look.get("h", 0)), 9, func(v: int) -> void: _da("h", v))
	if int(look.get("g", 0)) == 0:
		_flechas("Barba", int(f / 3.0), 4, func(v: int) -> void: _da("f", int(look.f) % 3 + 3 * v), "Sin barba")
	_colores("Piel", Figura.TONOS, int(look.get("s", 0)), 8, func(v: int) -> void: _da("s", v))
	_colores("Color del pelo", Figura.CABELLOS, int(look.get("hc", 0)), 6, func(v: int) -> void: _da("hc", v))
	add_child(Ui.hueco())
	add_child(Ui.b("Al azar", "azul", func() -> void:
		look = al_azar(int(look.get("g", 0)))
		pinta()
		cambia.emit(look)
		mira.emit(false)
		azar.emit(), 18, "g:dados"))


func _flechas(t: String, v: int, n: int, cb: Callable, cero := "") -> void:
	var f := Ui.fil(4)
	var a := Ui.t(t, 17, Ui.SUAVE)
	a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(a)
	var num := [v]
	var l := Ui.t("", 18, Ui.TXT, Ui.gorda, 1)
	l.custom_minimum_size.x = 96
	var pon_ := func() -> void:
		l.text = cero if cero != "" and num[0] == 0 else "%d de %d" % [num[0] + (1 if cero == "" else 0), n - (0 if cero == "" else 1)]
	var mueve := func(d: int) -> void:
		num[0] = posmod(num[0] + d, n)
		pon_.call()
		cb.call(num[0])
	f.add_child(Punta.new(-1, mueve.bind(-1)))
	f.add_child(l)
	f.add_child(Punta.new(1, mueve.bind(1)))
	pon_.call()
	add_child(f)


func _colores(t: String, l: Array, v: int, cols: int, cb: Callable) -> void:
	add_child(Ui.t(t, 17, Ui.SUAVE))
	var m := Ui.malla(cols, 6, 6)
	var ps := []
	for i in l.size():
		var p := Muestra.new()
		p.color = l[i]
		p.on = i == v
		p.pressed.connect(func() -> void:
			Sonido.toca("clic")
			for q in ps:
				q.on = q == p
			cb.call(i))
		ps.append(p)
		m.add_child(p)
	add_child(m)


## Botón con una punta de flecha a izquierda (−1) o derecha (1).
class Punta extends BaseButton:
	var _s := 1

	func _init(s := 1, cb := Callable()) -> void:
		_s = s
		custom_minimum_size = Vector2(46, 44)
		focus_mode = Control.FOCUS_NONE
		mouse_filter = Control.MOUSE_FILTER_PASS
		pressed.connect(func() -> void:
			Sonido.toca("clic")
			cb.call())

	func _draw() -> void:
		Ui.nueve(get_canvas_item(), "b_off" if disabled else "b_gris_p" if is_pressed() else "b_gris", Rect2(Vector2.ZERO, size))
		var c := size / 2 - Vector2(0, 1)
		draw_colored_polygon(PackedVector2Array([c + Vector2(-6 * _s, -10), c + Vector2(8 * _s, 0), c + Vector2(-6 * _s, 10)]), Color("#ffe3ac") if not disabled else Color(.5, .5, .55))


class Muestra extends BaseButton:
	var color := Color.WHITE
	var on := false:
		set(v):
			on = v
			queue_redraw()

	func _init() -> void:
		custom_minimum_size = Vector2(38, 38)
		focus_mode = Control.FOCUS_NONE
		mouse_filter = Control.MOUSE_FILTER_PASS

	func _draw() -> void:
		var c := size / 2
		draw_circle(c, 18, Color(.02, .02, .04))
		draw_circle(c, 15.5, color)
		draw_circle(c - Vector2(5, 6), 5, Color(1, 1, 1, .16))
		if on:
			draw_arc(c, 17.5, 0, TAU, 32, Ui.ORO, 3.0, true)
