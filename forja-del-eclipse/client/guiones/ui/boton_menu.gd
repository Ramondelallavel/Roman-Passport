class_name BotonMenu
extends BaseButton
## Acceso a una pantalla: icono sobre su placa, nombre debajo y contador de novedades.

var icono := ""
var texto := ""
var aviso := 0:                ## número en el globo; −1 = punto sin número
	set(v):
		if v != aviso:
			aviso = v
			queue_redraw()
var apagado := false
var color := Color("#ffb35a")


func _init(ic := "", tx := "", cb := Callable(), lado := 66.0) -> void:
	icono = ic
	texto = tx
	custom_minimum_size = Vector2(lado + 14, lado + 17)
	focus_mode = Control.FOCUS_NONE
	mouse_filter = Control.MOUSE_FILTER_PASS
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	pressed.connect(func() -> void:
		Sonido.toca("clic")
		if cb.is_valid():
			cb.call())
	button_down.connect(queue_redraw)
	button_up.connect(queue_redraw)


func _draw() -> void:
	var l := size.y - 17
	var q := Rect2((size.x - l) / 2, 0, l, l)
	var hun := button_pressed or is_pressed()
	if hun:
		q = q.grow(-2)
	var ci := get_canvas_item()
	Ui.nueve(ci, "sombra9", q.grow(6), Color(0, 0, 0, .55))
	Ui.nueve(ci, "b_azul_p" if hun else "b_azul", q, Color(.86, .88, .95) if not apagado else Color(.5, .5, .55))
	Ui.dibuja(self, "brillo", q.grow(-2), Color(color.r, color.g, color.b, .34))
	Ui.dibuja(self, icono, q.grow(-l * .075), Color.WHITE if not apagado else Color(.45, .45, .5))
	if texto != "":
		var t := Ui.tam(15)
		while t > 9 and Ui.gorda.get_string_size(texto, HORIZONTAL_ALIGNMENT_LEFT, -1, t).x > size.x + 6:
			t -= 1
		Ui.escribe(self, Ui.gorda, Vector2(size.x / 2, size.y - 5), texto, t, Color("#f6ead2") if not apagado else Color("#8a8f9e"), 1, 5)
	if aviso > 0:
		Ui.globo(self, Vector2(q.end.x - 6, q.position.y + 8), aviso)
	elif aviso < 0:
		Ui.dibuja(self, "punto", Rect2(q.end.x - 15, q.position.y - 1, 17, 17), Color(1, .32, .22))
