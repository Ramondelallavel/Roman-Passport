extends Node
## Carga de recursos de arte con caché y peticiones en segundo plano.

const FIGURA := preload("res://sombreadores/personaje.gdshader")
const CABELLO := preload("res://sombreadores/cabello.gdshader")

var _res := {}        ## ruta → Resource
var _tex := {}        ## ruta → ImageTexture
var _mat := {}        ## clave → ShaderMaterial
var _cola: Array[Dictionary] = []
var _pedidos := {}
var poses := {}       ## posturas de los dedos
var estilos := {}
var modelos_estilo := {}
var astc := true


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	astc = RenderingServer.has_os_feature("astc")
	var e: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://arte/anim/estilos.json"))
	estilos = e.estilos
	modelos_estilo = e.modelos


## Pide recursos en segundo plano y llama a `cb` cuando están todos.
func pide(rutas: Array, cb: Callable) -> void:
	var falta := []
	for r in rutas:
		if r != "" and not _res.has(r) and not _tex.has(r):
			if not _pedidos.has(r):
				if not ResourceLoader.exists(r):
					push_warning("arte: falta " + r)
					_res[r] = null
					continue
				ResourceLoader.load_threaded_request(r)
				_pedidos[r] = true
			falta.append(r)
	# la identidad de quien pide se guarda ahora: is_valid() no es de fiar si para entonces ya se ha borrado
	_cola.append({"f": falta, "cb": cb, "de": cb.get_object_id()})
	set_process(true)


func _process(_d: float) -> void:
	for r in _pedidos.keys():
		var e := ResourceLoader.load_threaded_get_status(r)
		if e == ResourceLoader.THREAD_LOAD_LOADED:
			_res[r] = ResourceLoader.load_threaded_get(r)
			_pedidos.erase(r)
		elif e != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			push_warning("arte: no se pudo cargar " + r)
			_res[r] = null
			_pedidos.erase(r)
	var t := Time.get_ticks_msec()
	var i := 0
	while i < _cola.size():
		if _cola[i].f.all(func(x: String) -> bool: return _res.has(x) or _tex.has(x)):
			var q: Dictionary = _cola[i]
			_cola.remove_at(i)
			if is_instance_id_valid(q.de):
				q.cb.call()
			if Time.get_ticks_msec() - t > 6:  # reparte el trabajo entre fotogramas
				return
		else:
			i += 1
	if _cola.is_empty() and _pedidos.is_empty():
		set_process(false)


func res(ruta: String) -> Resource:
	if not _res.has(ruta):
		_res[ruta] = load(ruta) if ResourceLoader.exists(ruta) else null
	return _res[ruta]


func modelo(ruta: String) -> Modelo:
	return res("res://arte/%s.res" % ruta)


func hay(ruta: String) -> bool:
	return ResourceLoader.exists("res://arte/%s.res" % ruta)


func textura(ruta: String) -> Texture2D:
	if not _tex.has(ruta):
		var im: Image = res(ruta)
		if im == null:
			return null
		if not astc and im.is_compressed():
			im = im.duplicate()
			im.decompress()
		_tex[ruta] = ImageTexture.create_from_image(im)
		_res.erase(ruta)  # la copia de la GPU basta
	return _tex[ruta]


## Material de figura; `tinte` distingue piezas del mismo modelo por región o rareza.
func material(m: Modelo, tinte := Color(1, 1, 1, 0), mate := 0.0) -> ShaderMaterial:
	var k := "%s|%s|%.1f" % [m.color, tinte.to_html(), mate]
	if not _mat.has(k):
		var s := ShaderMaterial.new()
		s.shader = FIGURA
		s.set_shader_parameter("color", textura(m.color))
		s.set_shader_parameter("pack", textura(m.pack))
		s.set_shader_parameter("tinte", tinte)
		s.set_shader_parameter("mate", mate)
		_mat[k] = s
	return _mat[k]


static func lineal(c: Color) -> Vector3:
	var l := c.srgb_to_linear()
	return Vector3(l.r, l.g, l.b)


## Mechones de peinados y barbas, del color pedido.
func cabello(m: Modelo, c: Color) -> ShaderMaterial:
	var k := "pelo|" + c.to_html()
	if not _mat.has(k):
		var s := ShaderMaterial.new()
		s.shader = CABELLO
		s.set_shader_parameter("color", textura(m.color))
		s.set_shader_parameter("pack", textura(m.pack))
		s.set_shader_parameter("pelo", lineal(c))
		_mat[k] = s
	return _mat[k]


func rutas(ruta: String) -> Array:
	return ["res://arte/%s.res" % ruta]


func rutas_tex(m: Modelo) -> Array:
	return [m.color, m.pack].filter(func(x: String) -> bool: return not _tex.has(x))


func animaciones(rig: String) -> AnimationLibrary:
	return res("res://arte/anim/%s.res" % rig)


func postura(nombre: String) -> Dictionary:
	if poses.is_empty():
		poses = animaciones("human").get_meta("poses")
	return poses.get(nombre, {})


## Suelta lo que ya no usa nadie (al cambiar de zona).
func limpia() -> void:
	_mat.clear()
	_tex.clear()
	for k in _res.keys():
		if not k.contains("/anim/"):
			_res.erase(k)
