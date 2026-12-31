class_name Cara
extends Control
## Retrato redondo de un jugador, un personaje o un jefe, con aro, nivel y estado de conexión.

var tex := ""                    ## retrato de la lámina («r_c_mago», «r_b_nyxar»…)
var color := Color("#c9a45c")
var nivel := 0
var luz := -1                    ## −1 nada · 0 desconectado · 1 conectado · 2 jugando
var corona := false
var apagada := false
var _a := {}                     ## aspecto real de un jugador
var _foto: Texture2D


func _init(lado := 56.0) -> void:
	custom_minimum_size = Vector2(lado, lado)
	size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	size_flags_vertical = Control.SIZE_SHRINK_CENTER
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


static func clase(c: String, lado := 56.0, nivel_ := 0) -> Cara:
	var x := Cara.new(lado)
	x.tex = "r_c_" + c
	x.color = Datos.CLASE_C.get(c, Color("#c9a45c"))
	x.nivel = nivel_
	return x


static func de(t: String, lado := 56.0, c := Color("#c9a45c")) -> Cara:
	var x := Cara.new(lado)
	x.tex = t
	x.color = c
	return x


## Con el aspecto real del héroe (argumentos de Aspecto).
static func heroe(a: Dictionary, lado := 56.0, nivel_ := 0) -> Cara:
	var x := clase(a.clase, lado, nivel_)
	x._a = a
	return x


func _ready() -> void:
	if not _a.is_empty():
		_busca("")
		Retrato.aviso().connect(_busca)


func _busca(_f: String) -> void:
	if _foto == null:
		_foto = Retrato.de(_a)
		if _foto:
			queue_redraw()


func _draw() -> void:
	var c := size / 2
	var r := minf(size.x, size.y) / 2
	var os := Color(.45, .45, .5) if apagada else Color.WHITE
	draw_circle(c, r, Color("#12141f"))
	if _foto:
		Retrato.redondo(self, _foto, c, r - 3, os)
	elif Ui.hay(tex):
		var t := Ui.icono(tex) as AtlasTexture
		if t:  # recorte circular de la lámina
			var pts := PackedVector2Array()
			var uv := PackedVector2Array()
			var g := t.region
			var s := t.atlas.get_size()
			for v in Mando._cir:
				pts.append(c + v * (r - 3))
				uv.append((g.position + g.size * (Vector2(.5, .5) + v * .5)) / s)
			draw_colored_polygon(pts, os, uv, t.atlas)
	draw_arc(c, r - 2, 0, TAU, 48, Color(.02, .02, .04), 5.0, true)
	draw_arc(c, r - 2, 0, TAU, 48, color.lerp(Color.WHITE, .15) if not apagada else color.darkened(.5), 2.6, true)
	if corona:
		Ui.dibuja(self, "g:corona", Rect2(c.x - r * .36, -r * .34, r * .72, r * .72), Color("#ffd24a"))
	if nivel > 0:
		var w := r * .92
		draw_circle(Vector2(c.x, size.y - 4), w * .42, Color("#0c0e17"))
		draw_arc(Vector2(c.x, size.y - 4), w * .42, 0, TAU, 28, color, 1.6, true)
		Ui.escribe(self, Ui.gorda, Vector2(c.x, size.y - 4 + r * .16), str(nivel), int(maxf(11, r * .42)), Color.WHITE, 1, 3)
	if luz >= 0:
		var p := c + Vector2(r, 0).rotated(-.8) * .88
		draw_circle(p, 6.5, Color("#0a0c14"))
		draw_circle(p, 4.6, [Color("#6a7080"), Color("#6fe06a"), Color("#ffb648")][luz])
