class_name Estandarte
extends Control
## Estandarte de un gremio: paño de su color con el emblema en oro.

const EMBLEMAS := ["g:dragon", "g:corona", "g:espadas", "g:calavera", "g:craneo", "g:fuego", "g:hielo", "g:rayo", "g:luna", "g:sol", "g:hoja", "g:eclipse", "g:estrella", "g:corazon", "g:escudo", "g:martillo", "g:yunque", "g:ojo", "g:huella", "g:brujula", "g:gema", "g:llave", "g:laurel", "g:punyo"]

var emblema := 0:
	set(v):
		emblema = v
		queue_redraw()
var tono := 0:
	set(v):
		tono = v
		queue_redraw()


func _init(e := 0, c := 0, alto := 120.0) -> void:
	emblema = e
	tono = c
	custom_minimum_size = Vector2(alto * 240.0 / 336.0, alto)
	size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	size_flags_vertical = Control.SIZE_SHRINK_CENTER
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


static func color(i: int) -> Color:
	var l: Array = Datos.econ.guilds.colors
	return Color(l[clampi(i, 0, l.size() - 1)])


func _draw() -> void:
	var h := size.y
	var w := h * 240.0 / 336.0
	var q := Rect2((size.x - w) / 2, 0, w, h)
	var c := color(tono)
	Ui.dibuja(self, "estandarte", q, Color(c.r, c.g, c.b).lerp(Color.WHITE, .12))
	Ui.dibuja(self, "estandarte_oro", q)
	var l := w * .54
	var r := Rect2(q.get_center() - Vector2(l / 2, l * .60), Vector2(l, l))
	Ui.dibuja(self, EMBLEMAS[clampi(emblema, 0, EMBLEMAS.size() - 1)], Rect2(r.position + Vector2(0, h * .012), r.size), Color(0, 0, 0, .55))
	Ui.dibuja(self, EMBLEMAS[clampi(emblema, 0, EMBLEMAS.size() - 1)], r, Color("#ffdf9a"))
