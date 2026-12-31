class_name Retrato
extends Node
## Retratos de los héroes con su aspecto real. Se fotografían una vez y se guardan en memoria.

const LADO := 176
const TOPE := 40

static var _c := {}                ## firma → textura
static var _yo: Retrato

signal listo(firma: String)

var _cola: Array = []
var _vp: SubViewport
var _cam: Camera3D
var _env: Environment
var _ocupado := false


static func _taller() -> Retrato:
	if _yo == null or not is_instance_valid(_yo):
		_yo = Retrato.new()
		Ui.add_child(_yo)
	return _yo


## Textura del retrato, o null mientras se prepara. `a`: argumentos de Aspecto.jugador / Aspecto.de_heroe.
static func de(a: Dictionary) -> Texture2D:
	var q := {}
	for k in ["yelmo", "hombreras", "pecho"]:
		q[k] = a.get("eq", {}).get(k)
	var f := str([a.clase, a.look, q]).md5_text()
	if _c.has(f):
		return _c[f]
	var t := _taller()
	for x in t._cola:
		if x[0] == f:
			return null
	t._cola.append([f, a.duplicate(true)])
	t._sigue()
	return null


static func aviso() -> Signal:
	return _taller().listo


## Dibuja una textura recortada en círculo.
static func redondo(c: CanvasItem, t: Texture2D, p: Vector2, r: float, tinte := Color.WHITE) -> void:
	var pts := PackedVector2Array()
	var uv := PackedVector2Array()
	for v in Mando._cir:
		pts.append(p + v * r)
		uv.append(Vector2(.5, .5) + v * .5)
	c.draw_colored_polygon(pts, tinte, uv, t)


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_vp = SubViewport.new()
	_vp.own_world_3d = true
	_vp.size = Vector2i(LADO, LADO)
	_vp.msaa_3d = Viewport.MSAA_4X
	_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_vp)
	_env = Environment.new()
	_env.background_mode = Environment.BG_COLOR
	_env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	_env.tonemap_white = 1.7
	_cam = Camera3D.new()
	_cam.environment = _env
	_cam.fov = 26
	_vp.add_child(_cam)
	for q in [[Vector3(-.55, .75, .62), Color(1, .90, .74), 1.55], [Vector3(.9, .25, -.55), Color(.55, .72, 1.0), 1.1]]:
		var s := DirectionalLight3D.new()
		s.look_at_from_position(q[0], Vector3.ZERO)
		s.light_color = q[1]
		s.light_energy = q[2]
		_vp.add_child(s)


func _sigue() -> void:
	if _ocupado or not is_inside_tree():
		return
	_ocupado = true
	while not _cola.is_empty():
		var x: Array = _cola[0]
		var a: Dictionary = x[1]
		var c: Color = Datos.CLASE_C.get(a.clase, Color("#8090b0"))
		_env.background_color = c.darkened(.72).lerp(Color("#10131f"), .35)
		var f := Figura.new()
		f.estudio = true
		_vp.add_child(f)
		Aspecto.viste(f, a)
		var t := 0.0
		while not f.montada and t < 8.0:
			await get_tree().process_frame
			t += get_process_delta_time()
		if f.montada:
			f.loco("calma")
			for i in 6:
				await get_tree().process_frame
			var ob := Vector3(0, f.altura * .92, 0)
			var gi := .42
			var h := f.esq.find_bone("head")
			if h >= 0:
				var g := f.esq.global_transform * f.esq.get_bone_global_pose(h)
				ob = g.origin + Vector3(0, .02, 0)
				var fr := g.basis.z.normalized()
				if absf(fr.y) < .8:
					gi = lerp_angle(atan2(fr.x, fr.z), 0.0, .35) + .38
			var d := .74 / 2 / tan(deg_to_rad(13))
			_cam.look_at_from_position(ob + Vector3(sin(gi), .10, cos(gi)) * d, ob)
			_cam.near = .05
			_cam.far = d + 6
			_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			var im := _vp.get_texture().get_image()
			if im and not im.is_empty():
				im.convert(Image.FORMAT_RGB8)
				im.generate_mipmaps()
				if _c.size() >= TOPE:
					_c.erase(_c.keys()[0])
				_c[x[0]] = ImageTexture.create_from_image(im)
		f.queue_free()
		_cola.pop_front()
		listo.emit(x[0])
	_ocupado = false
