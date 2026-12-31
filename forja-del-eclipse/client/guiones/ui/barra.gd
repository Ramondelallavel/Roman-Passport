class_name Barra
extends Control
## Barra de progreso: relleno teñido con brillo, rastro de lo perdido, escudo y texto.

var valor := 0.0
var maximo := 1.0
var color := Color("#e2482d")
var texto := ""
var icono := ""
var escudo := 0.0            ## parte del máximo cubierta por escudo
var tam := 15
var suave := true
var marcas: Array = []       ## posiciones (0–1) con una marca: fases de un jefe, hitos…
var fina := false

var _v := -1.0
var _r := 0.0
var _esp := 0.0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(80, 20)


static func de(v: float, m: float, c: Color, s := "", alto := 20.0, ancho := 0.0) -> Barra:
	var b := Barra.new()
	b.valor = v
	b.maximo = m
	b.color = c
	b.texto = s
	b.fina = alto < 13
	b.custom_minimum_size = Vector2(maxf(60.0, ancho), alto)
	if ancho <= 0:
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return b


func pon(v: float, m: float, s: String = texto) -> void:
	if v == valor and m == maximo and s == texto:
		return
	if v < valor:
		_esp = .35
	valor = v
	maximo = m
	texto = s
	queue_redraw()


func _process(d: float) -> void:
	var o := clampf(valor / maxf(maximo, .0001), 0.0, 1.0)
	if _v < 0 or not suave:
		_v = o
		_r = o
		return
	if absf(_v - o) > .0005 or _r > _v + .0005:
		_v = lerpf(_v, o, minf(1.0, d * 14.0)) if absf(_v - o) > .002 else o
		_esp -= d
		if _r < _v:
			_r = _v
		elif _esp <= 0.0:
			_r = move_toward(_r, _v, d * .8)
		queue_redraw()


func _draw() -> void:
	var ci := get_canvas_item()
	var q := Rect2(Vector2.ZERO, size)
	Ui.nueve(ci, "barra_fina" if fina else "carril", q)
	var g := 2.0 if fina else 3.0
	var d := q.grow(-g)
	var k := _v if _v >= 0 else clampf(valor / maxf(maximo, .0001), 0.0, 1.0)
	if _r > k + .001:
		draw_rect(Rect2(d.position, Vector2(d.size.x * _r, d.size.y)), Color(1, .9, .7, .55))
	if k > .001:
		Ui.nueve(ci, "relleno", Rect2(d.position, Vector2(maxf(2.0, d.size.x * k), d.size.y)), color)
	if escudo > 0:
		draw_rect(Rect2(d.position, Vector2(d.size.x * minf(1.0, escudo), d.size.y * .42)), Color(.75, .92, 1, .75))
	for m: float in marcas:
		draw_rect(Rect2(d.position.x + d.size.x * m - 1, d.position.y, 2, d.size.y), Color(0, 0, 0, .75))
	var x := 0.0
	if icono != "":
		x = size.y + 8
		Ui.dibuja(self, icono, Rect2(-6, (size.y - x) / 2, x, x))
	if texto != "":
		Ui.escribe(self, Ui.gorda, Vector2(size.x / 2, size.y / 2 + tam * .34), texto, Ui.tam(tam), Color.WHITE, 1, 4)
