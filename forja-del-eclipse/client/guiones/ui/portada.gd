class_name Portada
extends Control
## Ilustración de portada a pantalla completa, con brasas, un leve vaivén y el título del juego.

var titulo := true
var velo := 0.0                ## oscurecimiento general (0–1)
var sombra := 0.0              ## degradado oscuro desde la derecha, para leer un panel encima
var _t := 0.0
var _b := []
var _logo: Texture2D
var _tx: Texture2D


func _init() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	clip_contents = true
	_tx = Arte.textura("res://arte/ui/portada.res")
	_logo = Arte.textura("res://arte/ui/logo.res")
	for i in 46:
		_b.append([randf(), randf(), randf_range(.03, .10), randf_range(.8, 2.6), randf() * TAU])


func _process(d: float) -> void:
	_t += d
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("#07060c"))
	if _tx:
		var s := _tx.get_size()
		var k := maxf(size.x / s.x, size.y / s.y) * (1.035 + .012 * sin(_t * .13))
		var r := s * k
		var p := (size - r) * Vector2(.5 + .22 * sin(_t * .09), .42)
		draw_texture_rect(_tx, Rect2(p, r), false)
	# brasas que suben
	for b in _b:
		var y := fposmod(b[1] - _t * b[2], 1.0)
		var x: float = b[0] + .018 * sin(_t * .9 + b[4]) + (1.0 - y) * .05
		var a := clampf(y * 1.6, 0, 1) * clampf((1.0 - y) * 6.0, 0, 1) * (.55 + .45 * sin(_t * 5.0 + b[4] * 3.0))
		var c := Vector2(x * size.x, y * size.y)
		draw_circle(c, b[3] * 2.6, Color(1, .35, .06, .16 * a))
		draw_circle(c, b[3], Color(1, .72, .32, .9 * a))
	# el pie se oscurece para que se lean los botones
	var no := Color(.01, .005, .02, 0)
	Ui.degradado(self, Rect2(0, size.y * .58, size.x, size.y * .22), no, Color(no, .26))
	Ui.degradado(self, Rect2(0, size.y * .80, size.x, size.y * .20), Color(no, .26), Color(no, .80))
	if sombra > 0:
		var so := Color(.015, .01, .03, 0)
		Ui.degradado(self, Rect2(size.x * .42, 0, size.x * .26, size.y), so, Color(so, sombra), true)
		draw_rect(Rect2(size.x * .68, 0, size.x * .32, size.y), Color(so, sombra))
	if velo > 0:
		draw_rect(Rect2(Vector2.ZERO, size), Color(.012, .010, .025, velo))
	if titulo and _logo:
		var q := caja_titulo()
		var br := .5 + .5 * sin(_t * 1.1)
		Ui.dibuja(self, "brillo", q.grow(q.size.x * .10), Color(1, .42, .12, .10 + .10 * br))
		draw_texture_rect(_logo, q, false)


func caja_titulo() -> Rect2:
	var s := _logo.get_size()
	var w := minf(size.x * .40, 560.0)
	var h := w * s.y / s.x
	return Rect2(size.x - w - 26 - Ui.borde.z, 12 + Ui.borde.y, w, h)
