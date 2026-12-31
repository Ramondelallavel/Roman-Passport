class_name Contiene
extends Container
## Botón con contenido propio (varias líneas, iconos…): el botón toma el tamaño de lo que lleva dentro.

var _b: BaseButton
var _c: Control
var _m := Vector4(12, 7, 12, 7)


func _init(boton: BaseButton, contenido: Control, margen := Vector4(12, 7, 12, 7)) -> void:
	_b = boton
	_c = contenido
	_m = margen
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	add_child(_b)
	add_child(_c)
	_mudo(_c)


## Lo de dentro no captura el dedo salvo que sea a su vez un botón.
func _mudo(n: Control) -> void:
	if not n is BaseButton:
		n.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for x in n.get_children():
		if x is Control:
			_mudo(x)


func _get_minimum_size() -> Vector2:
	var s := _c.get_combined_minimum_size() + Vector2(_m.x + _m.z, _m.y + _m.w)
	return s.max(_b.custom_minimum_size)


func _notification(q: int) -> void:
	if q == NOTIFICATION_SORT_CHILDREN:
		fit_child_in_rect(_b, Rect2(Vector2.ZERO, size))
		fit_child_in_rect(_c, Rect2(Vector2(_m.x, _m.y), size - Vector2(_m.x + _m.z, _m.y + _m.w)))
