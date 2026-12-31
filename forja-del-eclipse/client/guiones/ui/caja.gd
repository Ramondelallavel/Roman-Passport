class_name Caja
extends StyleBox
## Marco de nueve piezas dibujado desde el atlas de interfaz (que está a doble resolución).

var pieza := ""
var tinte := Color.WHITE
var sale := Vector4.ZERO      ## lo que el dibujo sobresale del control: izquierda, arriba, derecha, abajo
var k := .5                   ## tamaño del dibujo respecto al atlas


static func de(n: String, margen := Vector4(10, 6, 10, 6), sale_ := Vector4.ZERO, tinte_ := Color.WHITE, k_ := .5) -> Caja:
	var c := Caja.new()
	c.pieza = n
	c.sale = sale_
	c.tinte = tinte_
	c.k = k_
	c.content_margin_left = margen.x
	c.content_margin_top = margen.y
	c.content_margin_right = margen.z
	c.content_margin_bottom = margen.w
	return c


func _draw(ci: RID, q: Rect2) -> void:
	Ui.nueve(ci, pieza, q.grow_individual(sale.x, sale.y, sale.z, sale.w), tinte, k)


func _get_draw_rect(q: Rect2) -> Rect2:
	return q.grow_individual(sale.x, sale.y, sale.z, sale.w)
