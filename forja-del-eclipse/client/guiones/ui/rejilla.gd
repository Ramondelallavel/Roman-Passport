class_name Rejilla
extends Control
## Cuadrícula de objetos dibujada de una vez: fondo de rareza, icono, marcas y selección.
## Cada entrada: {ic, t: tinte, r: rareza (−1 sin ella), mas, n: texto, k: bloqueado, w: nuevo, e: puesto,
##                up: 1 mejor · −1 peor, off: apagada, it: lo que representa}

signal toca(i: int)
signal mantiene(i: int)

const SEP := 7.0

var lado := 72.0
var L: Array = []
var sel := -1
var multi := {}                ## índices marcados
var vacias := 0                ## huecos vacíos al final
var columnas := 0              ## 0 = las que quepan
var _c := 1
var _ini := Vector2.ZERO
var _puls := -1
var _t := 0.0
var _des: ScrollContainer


func _init(lado_ := 72.0, columnas_ := 0) -> void:
	lado = lado_
	columnas = columnas_
	mouse_filter = Control.MOUSE_FILTER_PASS
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	size_flags_horizontal = Control.SIZE_EXPAND_FILL


func _enter_tree() -> void:
	var p := get_parent()
	while p and not p is ScrollContainer:
		p = p.get_parent()
	if p and p != _des:
		_des = p
		_des.get_v_scroll_bar().value_changed.connect(func(_v: float) -> void: queue_redraw())
		_des.resized.connect(queue_redraw)


func pon(l: Array, huecos := 0) -> void:
	L = l
	vacias = huecos
	multi.clear()
	if sel >= L.size():
		sel = -1
	_mide()
	queue_redraw()


func _notification(q: int) -> void:
	if q == NOTIFICATION_RESIZED:
		_mide()
	elif q == NOTIFICATION_SCROLL_BEGIN:
		_puls = -1
		queue_redraw()


func _mide() -> void:
	_c = columnas if columnas > 0 else maxi(1, int((size.x + SEP) / (lado + SEP)))
	var n := maxi(1, ceili(float(L.size() + vacias) / _c))
	var m := Vector2(columnas * (lado + SEP) - SEP if columnas > 0 else lado, n * (lado + SEP) - SEP)
	if custom_minimum_size != m:
		custom_minimum_size = m


func _caja(i: int) -> Rect2:
	var x := 0.0 if columnas > 0 else maxf(0.0, (size.x - (_c * (lado + SEP) - SEP)) / 2)
	@warning_ignore("integer_division")
	return Rect2(x + (i % _c) * (lado + SEP), (i / _c) * (lado + SEP), lado, lado)


func en(p: Vector2) -> int:
	for i in L.size():
		if _caja(i).grow(SEP / 2).has_point(p):
			return i
	return -1


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			_puls = en(e.position)
			_ini = e.position
			_t = 0.0
			queue_redraw()
		elif _puls >= 0:
			var i := _puls
			_puls = -1
			queue_redraw()
			if _ini.distance_to(e.position) < 14:
				Sonido.toca("clic")
				toca.emit(i)
	elif e is InputEventMouseMotion and _puls >= 0 and _ini.distance_to(e.position) >= 14:
		_puls = -1
		queue_redraw()


func _process(d: float) -> void:
	if _puls < 0:
		return
	_t += d
	if _t > .42:
		var i := _puls
		_puls = -1
		queue_redraw()
		mantiene.emit(i)


func _draw() -> void:
	var ini := 0
	var fin := L.size() + vacias
	if _des and fin > 40:   # las bolsas grandes solo pintan lo que se ve
		var v := _des.get_global_rect()
		var y := v.position.y - global_position.y
		ini = maxi(0, int(floorf(y / (lado + SEP)))) * _c
		fin = mini(fin, (int(ceilf((y + v.size.y) / (lado + SEP))) + 1) * _c)
	var ci := get_canvas_item()
	# por capas, para que cada lámina se pinte de una vez
	for i in range(ini, fin):
		var q := _caja(i)
		Ui.nueve(ci, "ranura", q)
		if i < L.size():
			var r: int = L[i].get("r", -1)
			if r >= 0:
				var c := Datos.rareza_c(r)
				c.a = (.55 if r > 0 else .28) * (.3 if L[i].get("off", false) else 1.0)
				Ui.dibuja(self, "ranura_luz", q, c)
	for i in range(ini, mini(fin, L.size())):
		var x: Dictionary = L[i]
		var q := _caja(i).grow(-lado * (.11 if i == _puls else .07))
		var t: Color = x.get("t", Color.WHITE)
		if x.get("off", false):
			t = t.darkened(.62)
		Ui.dibuja(self, x.ic, q, t)
	var f := lado / 72.0
	for i in range(ini, mini(fin, L.size())):
		var x: Dictionary = L[i]
		var q := _caja(i)
		var r: int = x.get("r", -1)
		if r > 0:
			var c := Datos.rareza_c(r)
			if x.get("off", false):
				c = c.darkened(.5)
			Ui.nueve(ci, "ranura_borde", q, c)
		if x.get("w", false):
			Ui.dibuja(self, "punto", Rect2(q.position + Vector2(3, 3), Vector2(14, 14) * f), Color(1, .35, .25))
		if i == sel:
			Ui.nueve(ci, "ranura_sel", q.grow(4))
	for i in range(ini, mini(fin, L.size())):
		var x: Dictionary = L[i]
		var q := _caja(i)
		if x.get("k", false):
			Ui.dibuja(self, "g:candado", Rect2(q.position + Vector2(4, q.size.y - 20 * f), Vector2(16, 16) * f), Color(1, .85, .5))
		if x.get("e", false):
			Ui.dibuja(self, "g:persona", Rect2(q.position + Vector2(4, 4), Vector2(18, 18) * f), Color(.55, 1, .6))
		var up: int = x.get("up", 0)
		if up != 0:
			Ui.dibuja(self, "g:subir", Rect2(q.position + Vector2(4, q.size.y - 22 * f), Vector2(18, 18 * up) * f), Ui.BIEN if up > 0 else Ui.MAL)
		if multi.has(i):
			draw_rect(q, Color(.2, .9, .3, .20))
			Ui.dibuja(self, "g:ok", Rect2(q.get_center() - Vector2(18, 18) * f, Vector2(36, 36) * f), Color(.6, 1, .5))
	for i in range(ini, mini(fin, L.size())):
		var x: Dictionary = L[i]
		var q := _caja(i)
		if x.get("mas", 0) > 0:
			Ui.escribe(self, Ui.gorda, Vector2(q.end.x - 5, q.position.y + 17 * f), "+%d" % int(x.mas), int(16 * f), Color("#ffe9a8"), 2, 5)
		if x.get("n", "") != "":
			Ui.escribe(self, Ui.gorda, Vector2(q.end.x - 5, q.end.y - 6), x.n, int(16 * f), Color.WHITE, 2, 5)


# ───────────────────────── entradas ─────────────────────────
static func de_item(it: Dictionary, clase := "", puesto := {}) -> Dictionary:
	var ic := Aspecto.icono(it.d, int(it.r), clase)
	var o := {"ic": ic[0], "t": ic[1], "r": int(it.r), "mas": int(it.get("p", 0)), "k": it.get("k", false), "w": it.get("w", false), "e": it.get("eq", "") != "", "it": it}
	if clase != "" and it.get("eq", "") == "":
		if not Aspecto.puede(clase, it.d):
			o.up = 0
			o.ajena = true
		elif not puesto.is_empty():
			var s: String = Datos.objetos[it.d].slot
			var p := 0.0
			if s == "anillo":
				p = minf(puesto.get("anillo1", {}).get("pw", 0), puesto.get("anillo2", {}).get("pw", 0))
			else:
				p = puesto.get(s, {}).get("pw", 0)
			if float(it.pw) > p * 1.01:
				o.up = 1
	return o


## Moneda, material o gema con su cantidad.
static func de_cosa(k: String, n: Variant) -> Dictionary:
	var r := -1
	if Datos.materiales.has(k):
		r = int(Datos.materiales[k].get("tier", 1))
	elif k.begins_with("g_"):
		r = int(k.get_slice(":", 1)) + 1
	return {"ic": Ui.icono_de(k), "r": r, "n": Datos.corto(n) if not n is String else n, "it": k}


static func de_def(def: String, rar: int, clase := "") -> Dictionary:
	var ic := Aspecto.icono(def, rar, clase)
	return {"ic": ic[0], "t": ic[1], "r": rar, "it": def}
