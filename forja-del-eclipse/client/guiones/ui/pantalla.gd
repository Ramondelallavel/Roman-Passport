class_name Pantalla
extends Control
## Base de las pantallas: fondo, cabecera con «volver», monedas y cuerpo.

var nombre := ""
var titulo := ""
var opaca := true              ## tapa el mundo: se deja de dibujar en 3D
var monedas: Array = ["oro", "gemas"]
var cuerpo := MarginContainer.new()
var cabecera: HBoxContainer
var _tit: Label
var _mon := {}


func _init() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP


func _ready() -> void:
	Sesion.cambia.connect(_cambia)


## Construye el armazón. Las pantallas lo amplían llamando a super().
func monta() -> void:
	var f := Fondo.new()
	f.opaco = opaca
	add_child(f)
	var c := Ui.col(6)
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.name = "col"
	add_child(c)
	cabecera = Ui.fil(12)
	cabecera.custom_minimum_size.y = 54
	c.add_child(cabecera)
	cabecera.add_child(Ui.bi("g:flecha", func() -> void: Ui.atras(), 50, "volver"))
	(cabecera.get_child(0) as Ui.BotonRedondo).icono = "volver_f"
	_tit = Ui.t(titulo, 25, Ui.ORO, Ui.titular)
	cabecera.add_child(_tit)
	cabecera.add_child(Ui.hueco())
	for k in monedas:
		var m := Contador.new()
		m.clave = k
		_mon[k] = m
		cabecera.add_child(m)
	cuerpo.size_flags_vertical = Control.SIZE_EXPAND_FILL
	cuerpo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.add_child(cuerpo)
	ajusta()


func ajusta() -> void:
	var c := get_node_or_null("col") as Control
	if c:
		c.offset_left = 14 + Ui.borde.x
		c.offset_top = 8 + Ui.borde.y
		c.offset_right = -14 - Ui.borde.z
		c.offset_bottom = -10 - Ui.borde.w


func pon_titulo(s: String) -> void:
	titulo = s
	if _tit:
		_tit.text = s


## Se llama al abrir (y al reabrir con otros argumentos).
func abre(_args: Dictionary) -> void:
	pass


## Han cambiado datos de la cuenta (o se vuelve de otra pantalla si `que` está vacío).
func refresca(_que: Dictionary) -> void:
	pass


## Botón «atrás»: true si la pantalla lo ha usado para algo suyo.
func vuelve() -> bool:
	return false


func al_cerrar() -> void:
	pass


func _cambia(que: Dictionary) -> void:
	if que.has("cur"):
		for k in _mon:
			_mon[k].queue_redraw()
	if visible:
		rehaz(refresca.bind(que))


## Llama a `cb`, que rehace una parte de la pantalla, en cuanto no haya un dedo puesto.
func rehaz(cb: Callable) -> void:
	await Ui.suelto()
	if is_inside_tree() and not is_queued_for_deletion():
		cb.call()


## Fila de pestañas. `l`: [clave, texto, icono?]; `cb` recibe la clave.
func pestanas(l: Array, activa: String, cb: Callable) -> HBoxContainer:
	var f := Ui.fil(4)
	var g := ButtonGroup.new()
	for q in l:
		var p := Ui.pestana(q[1], cb.bind(q[0]), g, q[0] == activa, q[2] if q.size() > 2 else "")
		p.set_meta("clave", q[0])
		f.add_child(p)
	return f


static func vacia(c: Node) -> void:
	for x in c.get_children():
		c.remove_child(x)
		x.queue_free()


class Fondo extends Control:
	var opaco := true
	static var tx: Texture2D

	func _init() -> void:
		set_anchors_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		if not opaco:
			draw_rect(Rect2(Vector2.ZERO, size), Color(.015, .018, .035, .78))
			return
		if tx == null and ResourceLoader.exists("res://arte/ui/fondo.res"):
			tx = Arte.textura("res://arte/ui/fondo.res")
		draw_rect(Rect2(Vector2.ZERO, size), Color("#0a0c15"))
		if tx:
			var s := tx.get_size()
			var k := maxf(size.x / s.x, size.y / s.y)
			var r := size / k
			draw_texture_rect_region(tx, Rect2(Vector2.ZERO, size), Rect2((s - r) / 2, r))
		# franja de la cabecera
		Ui.degradado(self, Rect2(0, 0, size.x, 74), Color(0, 0, 0, .55), Color(0, 0, 0, 0))


## Moneda con su cantidad.
class Contador extends Control:
	var clave := "oro"
	var _v := -1.0

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		custom_minimum_size = Vector2(118, 36)
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _process(_d: float) -> void:
		var o := float(Sesion.moneda(clave))
		if _v < 0:
			_v = o
			queue_redraw()
		elif _v != o:
			_v = move_toward(lerpf(_v, o, .18), o, 1.0)
			queue_redraw()

	func _draw() -> void:
		var s := Datos.miles(int(_v)) if _v < 1e7 else Datos.corto(_v)
		var w := Ui.gorda.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x + 50
		if absf(custom_minimum_size.x - w) > 6:
			custom_minimum_size.x = w
		Ui.nueve(get_canvas_item(), "negro", Rect2(14, 4, size.x - 14, 28))
		Ui.dibuja(self, "mo_" + clave, Rect2(0, 1, 34, 34))
		Ui.escribe(self, Ui.gorda, Vector2(size.x - 9, 24), s, 18, Ui.TXT, 2, 3)
