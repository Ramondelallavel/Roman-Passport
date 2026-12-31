class_name Medallon
extends BaseButton
## Icono redondo con aro: habilidades, talentos y ranuras.

var ic := ""
var col := Color.WHITE
var on := false:                 ## elegido
	set(v):
		on = v
		queue_redraw()
var apagado := false             ## sin conseguir
var candado := ""                ## texto del requisito, con candado encima
var pie := ""                    ## rango u otra cifra sobre el borde inferior
var pie_c := Color("#ffe9a8")
var late := false                ## invita a tocarlo


func _init(icono := "", lado := 56.0, color := Color.WHITE, cb := Callable()) -> void:
	ic = icono
	col = color
	custom_minimum_size = Vector2(lado, lado)
	focus_mode = Control.FOCUS_NONE
	size_flags_vertical = Control.SIZE_SHRINK_CENTER
	size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	mouse_filter = Control.MOUSE_FILTER_PASS if cb.is_valid() else Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	if cb.is_valid():
		pressed.connect(func() -> void:
			Sonido.toca("clic")
			cb.call())


func _process(_d: float) -> void:
	if late and is_visible_in_tree():
		queue_redraw()


func _draw() -> void:
	var c := size / 2
	var r := minf(size.x, size.y) / 2 - 4
	if is_pressed():
		r -= 1.5
	if late:
		draw_circle(c, r + 4, Color(col.lerp(Color.WHITE, .3), .25 + .25 * sin(Time.get_ticks_msec() / 200.0)))
	draw_circle(c, r, Color(.025, .025, .05))
	var t := Color(.36, .37, .44) if apagado or candado != "" else Color.WHITE
	if ic.begins_with("g:"):
		Ui.dibuja(self, ic, Rect2(c - Vector2(r, r) * .58, Vector2(r, r) * 1.16), Color("#ffe3ac") * t)
	elif ic != "" and Ui.hay(ic):
		Mando.redondo(self, ic, c, r, t)
	draw_arc(c, r, 0, TAU, 48, Color(.02, .02, .04), 5.0, true)
	var a := Color(.36, .38, .46) if apagado or candado != "" else col.lerp(Color.WHITE, .2)
	draw_arc(c, r, 0, TAU, 48, a, 2.4, true)
	if on:
		draw_arc(c, r + 2.5, 0, TAU, 48, Color("#ffd98a"), 3.6, true)
	if candado != "":
		Ui.dibuja(self, "g:candado", Rect2(c - Vector2(r, r) * .36 - Vector2(0, r * .12), Vector2(r, r) * .72), Color(.95, .86, .66))
		Ui.escribe(self, Ui.gorda, c + Vector2(0, r * .74), candado, int(clampf(r * .36, 12, 17)), Ui.SUAVE, 1, 5)
	elif pie != "":
		var w := Ui.gorda.get_string_size(pie, HORIZONTAL_ALIGNMENT_LEFT, -1, int(clampf(r * .42, 13, 19))).x + 14
		var q := Rect2(c.x - w / 2, c.y + r - 11, w, 20)
		Ui.nueve(get_canvas_item(), "negro", q)
		Ui.escribe(self, Ui.gorda, Vector2(c.x, q.end.y - 5), pie, int(clampf(r * .42, 13, 19)), pie_c, 1, 3)
