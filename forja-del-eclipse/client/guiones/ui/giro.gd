class_name Giro
extends Control
## Rueda de espera pequeña.


func _init(lado := 34.0) -> void:
	custom_minimum_size = Vector2(lado, lado)
	size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	size_flags_vertical = Control.SIZE_SHRINK_CENTER
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _process(_d: float) -> void:
	if is_visible_in_tree():
		queue_redraw()


func _draw() -> void:
	var c := size / 2
	var r := minf(size.x, size.y) / 2
	var t := Time.get_ticks_msec() / 1000.0
	draw_circle(c, r * .58, Color(.02, .02, .04))
	for i in 24:
		var k := i / 24.0
		var v := Vector2.from_angle(k * TAU + t * 3.2)
		draw_line(c + v * r * .66, c + v * r * (.76 + .22 * k), Color(1, .72, .3, k), maxf(1.5, r * .09), true)


## Rueda con un texto debajo, centrada.
static func con(s: String) -> VBoxContainer:
	var c := Ui.col(8)
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.add_child(Giro.new(44))
	if s != "":
		c.add_child(Ui.t(s, 18, Ui.SUAVE, null, 1))
	return c
