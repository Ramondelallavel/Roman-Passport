class_name Arca
extends Control
## Cofre en 3D que se mece despacio entre rayos: para la tienda y los premios grandes.

var _t := 0.0
var _k := ""
var _color := Color(.62, .38, 1)
var _vp: SubViewport
var _caja: Node3D


func _init(modelo := "eclipse", color := Color(.62, .38, 1)) -> void:
	_k = modelo
	_color = color
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _ready() -> void:
	var yo: WeakRef = weakref(self)
	prepara(func() -> void:
		if yo.get_ref() and is_inside_tree():
			_monta())


## Carga en segundo plano el modelo y sus láminas; después llama a `cb`.
static func prepara(cb: Callable) -> void:
	Arte.pide(Arte.rutas("mundo/arcas"), func() -> void:
		var m := Arte.modelo("mundo/arcas")
		if m == null:
			cb.call()
			return
		Arte.pide(Arte.rutas_tex(m), cb))


func _monta() -> void:
	_vp = SubViewport.new()
	_vp.own_world_3d = true
	_vp.transparent_bg = true
	_vp.msaa_3d = Viewport.MSAA_4X
	_vp.size = Vector2i(640, 560)
	_vp.render_target_update_mode = SubViewport.UPDATE_WHEN_PARENT_VISIBLE
	add_child(_vp)
	var c := Camera3D.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_CLEAR_COLOR
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_white = 1.7
	c.environment = e
	c.fov = 28
	_vp.add_child(c)
	c.look_at_from_position(Vector3(0, 1.55, 3.6), Vector3(0, .44, 0))
	for l in [[Vector3(-.5, .8, .7), Color(1, .9, .74), 1.7], [Vector3(.9, .3, -.5), Color(.55, .7, 1), 1.3]]:
		var s := DirectionalLight3D.new()
		s.look_at_from_position(l[0], Vector3.ZERO)
		s.light_color = l[1]
		s.light_energy = l[2]
		_vp.add_child(s)
	_caja = Node3D.new()
	_vp.add_child(_caja)
	_caja.add_child(Objeto.pieza("arca_" + _k, "mundo/arcas"))
	_caja.add_child(Objeto.pieza("arca_" + _k + "_tapa", "mundo/arcas"))


func _process(d: float) -> void:
	if not is_visible_in_tree():
		return
	_t += d
	if _caja:
		_caja.rotation.y = -.42 + sin(_t * .55) * .38
		_caja.position.y = sin(_t * 1.3) * .035
	queue_redraw()


func _draw() -> void:
	var c := size / 2
	var r := minf(size.x, size.y) * .46
	draw_set_transform(c, _t * .12)
	Ui.dibuja(self, "rayos", Rect2(-Vector2(r, r) * 1.35, Vector2(r, r) * 2.7), Color(_color.lightened(.2), .5))
	draw_set_transform(Vector2.ZERO)
	Ui.dibuja(self, "brillo", Rect2(c - Vector2(r, r) * 1.25, Vector2(r, r) * 2.5), Color(_color, .55))
	if _vp:
		var t := _vp.get_texture()
		var w := minf(size.x, size.y * 640.0 / 560.0) * 1.02
		var q := Vector2(w, w * 560.0 / 640.0)
		draw_texture_rect(t, Rect2(c - q / 2, q), false)
