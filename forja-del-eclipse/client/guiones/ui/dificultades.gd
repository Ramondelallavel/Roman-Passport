class_name Dificultades
extends Control
## Las cinco dificultades en fila: la elegida, las superadas y las que aún están cerradas.

signal elige(i: int)

var sel := 0:
	set(v):
		sel = v
		queue_redraw()
var ref := ""                      ## actividad: decide qué está abierto y qué se ha superado
var fija := false                  ## solo informa (quien no es líder de la sala)
var _toca := -1


func _init(ref_ := "", sel_ := 0, fija_ := false) -> void:
	ref = ref_
	sel = sel_
	fija = fija_
	custom_minimum_size = Vector2(380, 46)
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mouse_filter = Control.MOUSE_FILTER_PASS
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _caja(i: int) -> Rect2:
	var n := Datos.difs.size()
	var w := (size.x - 6.0 * (n - 1)) / n
	return Rect2(i * (w + 6), 0, w, size.y)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		var i := -1
		for k in Datos.difs.size():
			if _caja(k).has_point(e.position):
				i = k
		if e.pressed:
			_toca = i
		elif i >= 0 and i == _toca:
			_toca = -1
			_pulsa(i)
		queue_redraw()


func _notification(q: int) -> void:
	if q == NOTIFICATION_SCROLL_BEGIN:
		_toca = -1
		queue_redraw()


func _pulsa(i: int) -> void:
	if fija:
		Ui.aviso("El líder del grupo elige la dificultad", "aviso")
		return
	var no := Destinos.por(ref, i) if ref != "" else ""
	if no != "":
		Ui.aviso(no, "aviso")
		return
	Sonido.toca("pestana")
	if i != sel:
		sel = i
		elige.emit(i)


func _draw() -> void:
	for i in Datos.difs.size():
		var d: Dictionary = Datos.difs[i]
		var q := _caja(i)
		var on := i == sel
		var cerrada := not fija and ref != "" and Destinos.por(ref, i) != ""
		var c := Color(d.color)
		Ui.nueve(get_canvas_item(), "b_oro" if on else "b_gris_p" if i == _toca else "b_gris", q, Color.WHITE if on or not cerrada else Color(.62, .62, .68))
		var tam := 16
		var w := Ui.gorda.get_string_size(d.name, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x
		while tam > 11 and w > q.size.x - 18:
			tam -= 1
			w = Ui.gorda.get_string_size(d.name, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x
		var y := q.get_center().y + tam * .36
		Ui.escribe(self, Ui.gorda, Vector2(q.get_center().x, y - 1), d.name, tam, Color.WHITE if on else (Color("#7d8292") if cerrada else c.lerp(Color.WHITE, .45)), 1, 4)
		if cerrada:
			Ui.dibuja(self, "g:candado", Rect2(q.end.x - 21, 3, 15, 15), Color("#a8adbd"))
		elif ref != "" and Destinos.hecho(ref, i):
			Ui.dibuja(self, "g:ok", Rect2(q.end.x - 21, 3, 15, 15), Ui.BIEN)
