extends Pantalla
## Una página encontrada durante la aventura (o releída desde el códice).

var _id := ""
var _n := 0
var _lee := false       ## releída desde el códice
var _hoja: VBoxContainer


func _init() -> void:
	super()
	opaca = false
	monedas = []


## Libro al que pertenece un secreto de lectura.
static func libro(id: String) -> Dictionary:
	var s: Dictionary = Datos.secretos.get(id, {})
	var k: String = s.rew.get("codex", "") if s.get("rew") is Dictionary and s.rew.get("codex") != null else ""
	return Datos.paginas.get(k if k != "" else id, {})


## Páginas ya encontradas de un libro.
static func tiene(id: String, n: int) -> bool:
	var l := Sesion._l(Sesion.doc("set") if Sesion.doc("set") is Dictionary else {}, "paginas")
	return l.has("%s:%d" % [id, n])


func monta() -> void:
	titulo = ""
	super()
	cabecera.hide()
	var c := CenterContainer.new()
	cuerpo.add_child(c)
	var p := Papel.new()
	p.custom_minimum_size = Vector2(620, 560)
	c.add_child(p)
	_hoja = Ui.col(10)
	var m := Ui.margen(_hoja, 56, 46, 56, 34)
	m.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	p.add_child(m)


func abre(a: Dictionary) -> void:
	_id = str(a.get("id", ""))
	_n = int(a.get("n", 0))
	_lee = a.get("lee", false)
	Sonido.toca("abre")
	_pinta()


func _pinta() -> void:
	Pantalla.vacia(_hoja)
	var b := libro(_id)
	if b.is_empty() or _n >= b.pages.size():
		Ui.atras.call_deferred()
		return
	var tinta := Color("#3a2614")
	var t := _escrito(b.name, 26, tinta, Ui.titular)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hoja.add_child(t)
	var s := _escrito("%s · hoja %d de %d" % [Datos.reg.get(b.reg, {}).get("name", ""), _n + 1, b.pages.size()], 15, Color("#7a5a38"), Ui.letra)
	s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hoja.add_child(s)
	var x := _escrito(b.pages[_n], 23, tinta, Ui.cursiva)
	x.size_flags_vertical = Control.SIZE_EXPAND_FILL
	x.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_hoja.add_child(x)
	var f := Ui.fil(10)
	f.alignment = BoxContainer.ALIGNMENT_CENTER
	var an := _otra(-1)
	var sg := _otra(1)
	if an >= 0:
		f.add_child(Ui.b("Anterior", "gris", func() -> void: _ve(an), 17))
	var c := Ui.b("Cerrar" if _lee else "Guardar en el códice", "oro", func() -> void: Ui.atras(), 18)
	c.custom_minimum_size = Vector2(230, 50)
	f.add_child(c)
	if sg >= 0:
		f.add_child(Ui.b("Siguiente", "gris", func() -> void: _ve(sg), 17))
	_hoja.add_child(f)


func _ve(n: int) -> void:
	Sonido.toca("clic")
	_n = n
	_pinta()


## Hoja encontrada más próxima en ese sentido, o −1.
func _otra(d: int) -> int:
	var b := libro(_id)
	var i := _n + d
	while i >= 0 and i < b.pages.size():
		if tiene(_id, i):
			return i
		i += d
	return -1


static func _escrito(s: String, n: int, c: Color, fu: Font) -> Label:
	var l := Ui.parrafo(s, n, c, fu)
	l.add_theme_constant_override("outline_size", 0)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0))
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return l


## Pergamino con bordes rotos.
class Papel extends Control:
	var _pts := PackedVector2Array()

	func _draw() -> void:
		if _pts.is_empty():
			var r := RandomNumberGenerator.new()
			r.seed = 7
			var w := size.x
			var h := size.y
			for i in 40:
				_pts.append(Vector2(w * i / 40.0, r.randf_range(0, 9)))
			for i in 36:
				_pts.append(Vector2(w - r.randf_range(0, 9), h * i / 36.0))
			for i in 40:
				_pts.append(Vector2(w - w * i / 40.0, h - r.randf_range(0, 9)))
			for i in 36:
				_pts.append(Vector2(r.randf_range(0, 9), h - h * i / 36.0))
		draw_set_transform(Vector2(6, 10))
		draw_colored_polygon(_pts, Color(0, 0, 0, .5))
		draw_set_transform(Vector2.ZERO)
		var cols := PackedColorArray()
		for p in _pts:
			var q := p / size - Vector2(.5, .5)
			cols.append(Color("#c9a877").lerp(Color("#8d6a3e"), clampf(q.length() * 1.15, 0, 1)))
		draw_polygon(_pts, cols)
		Ui.dibuja(self, "brillo", Rect2(-size * .1, size * 1.2), Color(1, .93, .74, .62))
		var pl := _pts.duplicate()
		pl.append(_pts[0])
		draw_polyline(pl, Color("#5a3d20", .8), 2.0, true)
		draw_rect(Rect2(28, 26, size.x - 56, size.y - 52), Color("#6b4a28", .35), false, 1.4)
