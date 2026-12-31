class_name Maniqui
extends HBoxContainer
## El héroe en 3D con sus doce huecos de equipo a los lados.

signal toca(ranura: String)

const IZQ := ["yelmo", "hombreras", "pecho", "guantes", "pantalones", "botas"]
const DER := ["arma", "secundaria", "amuleto", "anillo1", "anillo2", "reliquia"]
const NOM := {"yelmo": "Yelmo", "hombreras": "Hombreras", "pecho": "Pecho", "guantes": "Guantes", "pantalones": "Pantalones", "botas": "Botas",
	"arma": "Arma", "secundaria": "Mano secundaria", "amuleto": "Amuleto", "anillo1": "Anillo I", "anillo2": "Anillo II", "reliquia": "Reliquia"}

var vit := Vitrina.new()
var sel := "":
	set(v):
		sel = v
		for k in _h:
			_h[k].on = k == v
			_h[k].queue_redraw()
var _h := {}
var _clase := ""


func _init(lado := 78.0) -> void:
	add_theme_constant_override("separation", 4)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var a := _col(IZQ, lado)
	var b := _col(DER, lado)
	add_child(a)
	vit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	vit.alto = 2.22
	add_child(vit)
	add_child(b)


func _col(l: Array, lado: float) -> VBoxContainer:
	var c := Ui.col(6)
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	for k: String in l:
		var x := Hueco.new()
		x.ranura = k
		x.custom_minimum_size = Vector2(lado, lado)
		x.pressed.connect(func() -> void:
			Sonido.toca("clic")
			toca.emit(k))
		_h[k] = x
		c.add_child(x)
	return c


## `asp`: argumentos de Aspecto; `puesto`: ranura → objeto; `mejores`: ranuras con algo mejor en la bolsa.
func pon(asp: Dictionary, puesto: Dictionary, clase: String, mejores := {}) -> void:
	_clase = clase
	vit.luz = Datos.CLASE_C.get(clase, Ui.ORO)
	vit.heroe(asp)
	for k in _h:
		_h[k].it = puesto.get(k, {})
		_h[k].clase = clase
		_h[k].mejor = mejores.has(k)
		_h[k].queue_redraw()


class Hueco extends BaseButton:
	var ranura := ""
	var clase := ""
	var it := {}
	var on := false
	var mejor := false

	func _init() -> void:
		focus_mode = Control.FOCUS_NONE
		mouse_filter = Control.MOUSE_FILTER_PASS
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _vacio() -> String:
		match ranura:
			"arma":
				return "bas_" + clase
			"secundaria":
				return "g:escudo"
			"amuleto":
				return "g:medalla"
			"anillo1", "anillo2":
				return "g:gema"
			"reliquia":
				return "g:vela"
		return "h_%s_1_%s" % [clase, ranura]

	func _draw() -> void:
		var q := Rect2(Vector2.ZERO, size)
		var ci := get_canvas_item()
		Ui.nueve(ci, "ranura", q)
		if it.is_empty():
			var n := _vacio()
			if Ui.hay(n):
				Ui.dibuja(self, n, q.grow(-size.x * (.26 if n.begins_with("g:") else .16)), Color(.32, .34, .42, .55))
		else:
			var r := int(it.r)
			var c := Datos.rareza_c(r)
			Ui.dibuja(self, "ranura_luz", q, Color(c, .55 if r > 0 else .28))
			var ic := Aspecto.icono(it.d, r, clase)
			Ui.dibuja(self, ic[0], q.grow(-size.x * (.10 if is_pressed() else .06)), ic[1])
			if r > 0:
				Ui.nueve(ci, "ranura_borde", q, c)
			if int(it.get("p", 0)) > 0:
				Ui.escribe(self, Ui.gorda, Vector2(q.end.x - 5, 18), "+%d" % int(it.p), 17, Color("#ffe9a8"), 2, 5)
			var gm: Array = Sesion._l(it, "g")
			for i in int(it.get("s", 0)):
				var g: String = gm[i] if i < gm.size() else ""
				var p := Vector2(11 + i * 15, size.y - 10)
				draw_circle(p, 6, Color(.02, .02, .04))
				draw_circle(p, 4.4, Color(Datos.gemas[g.get_slice(":", 0)].color).lerp(Color.WHITE, .2) if g != "" else Color(.25, .27, .34))
		if mejor:
			Ui.dibuja(self, "g:subir", Rect2(size.x - 23, size.y - 23, 20, 20), Ui.BIEN)
		if on:
			Ui.nueve(ci, "ranura_sel", q.grow(4))
