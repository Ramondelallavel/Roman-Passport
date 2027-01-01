class_name Vitrina
extends Control
## Ventana 3D dentro de la interfaz: muestra un héroe, una criatura o un arma y se gira con el dedo.

var vp := SubViewport.new()
var cam := Camera3D.new()
var fig: Figura
var giro := .35
var alto := 2.15               ## metros visibles en vertical
var centro := .50              ## altura del centro, en partes de la estatura
var gira := true               ## se puede girar con el dedo
var cara := false              ## primer plano del rostro
var luz := Color("#ffb45a")    ## halo de fondo
var _g := .35
var _pts := PackedVector3Array()   ## puntos del cuerpo de una criatura, para encuadrarla entera desde cualquier lado
var _ancho := 0.0              ## lo que ocupa en horizontal vista desde donde está la cámara
var _medio := 0.0              ## y dónde queda el centro de ese ancho
var _cx := 0.0
var _g_m := 1e9                ## giro para el que está medido
var _ve := 0.0
var _ce := .50
var _pc := 0.0
var _sin_armas := false
var _arr := false
var _piso: MeshInstance3D


func _init(gira_ := true) -> void:
	gira = gira_
	mouse_filter = Control.MOUSE_FILTER_STOP if gira else Control.MOUSE_FILTER_IGNORE
	vp.own_world_3d = true
	vp.transparent_bg = true
	vp.msaa_3d = Viewport.MSAA_4X
	vp.handle_input_locally = false
	vp.gui_disable_input = true
	add_child(vp)
	var e := Environment.new()
	e.background_mode = Environment.BG_CLEAR_COLOR
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_white = 1.7
	cam.environment = e
	cam.fov = 24
	vp.add_child(cam)
	for q in [[Vector3(-.55, .75, .62), Color(1, .90, .74), 1.55], [Vector3(.9, .25, -.55), Color(.55, .72, 1.0), 1.1], [Vector3(.62, .18, .80), Color(1, .88, .80), .42]]:
		var s := DirectionalLight3D.new()
		s.look_at_from_position(q[0], Vector3.ZERO)
		s.light_color = q[1]
		s.light_energy = q[2]
		vp.add_child(s)
	var m := CanvasItemMaterial.new()
	m.blend_mode = CanvasItemMaterial.BLEND_MODE_PREMULT_ALPHA
	var t := Lamina.new()
	t.vp = vp
	t.material = m
	t.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(t)


func _notification(q: int) -> void:
	if q == NOTIFICATION_RESIZED or q == NOTIFICATION_VISIBILITY_CHANGED or q == NOTIFICATION_ENTER_TREE:
		_mide()


func _mide() -> void:
	if not is_inside_tree():
		return
	var ve := is_visible_in_tree()
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS if ve else SubViewport.UPDATE_DISABLED
	var k: float = get_viewport().get_screen_transform().get_scale().x * float([.75, 1.0, 1.0][Config.calidad()])
	var t := Vector2i((size * clampf(k, .5, 2.0)).ceil())
	if t.x > 1 and t.y > 1 and vp.size != t:
		vp.size = t


## Botón redondo en la esquina para alternar cuerpo entero y primer plano.
func con_lupa() -> void:
	var b := Ui.bi("g:lupa", func() -> void: cara = not cara, 50)
	b.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_MINSIZE, 8)
	add_child(b)
	b.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT, Control.PRESET_MODE_MINSIZE, 8)


func _figura() -> Figura:
	if fig:
		fig.queue_free()
	fig = Figura.new()
	fig.estudio = true
	vp.add_child(fig)
	return fig


## Personaje jugador a partir de los argumentos de Aspecto.jugador / de_heroe.
func heroe(a: Dictionary) -> void:
	# al cambiar de equipo se conserva la figura para que no parpadee
	if fig == null or not fig.jugador and fig.montada:
		_figura()
	Aspecto.viste(fig, a)
	fig.set_meta("clase", a.clase)


func criatura(ruta: String, alto_ := 2.0, tinte := Color(1, 1, 1, 0)) -> void:
	_ancho = 0.0
	_medio = 0.0
	_pts.clear()
	var f := _figura()
	f.lista.connect(func() -> void:
		await get_tree().process_frame   # con la animación ya aplicada
		await get_tree().process_frame
		if is_instance_valid(f) and f == fig:
			_pts = _puntos(f)
			_g_m = 1e9, CONNECT_ONE_SHOT)
	f.criatura(ruta, alto_, tinte)


## Puntos del cuerpo con la postura que tiene ahora: los huesos si los hay; si no, las esquinas de las mallas.
func _puntos(f: Figura) -> PackedVector3Array:
	var l := PackedVector3Array()
	for e: Skeleton3D in f.find_children("*", "Skeleton3D", true, false):
		var t := _hasta(e, f)
		for i in e.get_bone_count():
			l.append(t * e.get_bone_global_pose(i).origin)
	if l.is_empty():
		for m: MeshInstance3D in f.find_children("*", "MeshInstance3D", true, false):
			if m.mesh != null:
				var b := _hasta(m, f) * m.get_aabb()
				for i in 8:
					l.append(b.get_endpoint(i))
	return l


## Ancho y centro de la criatura en la pantalla con el giro `g`, contando que lo cercano se ve mayor.
func _mide_ancho(g: float) -> void:
	_g_m = g
	var di := maxf(_ve, alto) * 2.35
	var a := INF
	var b := -INF
	for p in _pts:
		var x := p.x * cos(g) + p.z * sin(g)
		x *= 1.0 + clampf((p.z * cos(g) - p.x * sin(g)) / di, -.5, .6)
		a = minf(a, x)
		b = maxf(b, x)
	_ancho = (b - a) * 1.06 + .22
	_medio = (a + b) * .5


static func _hasta(n: Node3D, f: Node3D) -> Transform3D:
	var t := n.transform
	var p := n.get_parent()
	while p != f and p is Node3D:
		t = (p as Node3D).transform * t
		p = p.get_parent()
	return t


func accion(n: String) -> void:
	if fig and fig.montada:
		fig.accion(n, .35, .9)


func _process(d: float) -> void:
	if not is_visible_in_tree():
		return
	_g = lerp_angle(_g, giro, minf(1.0, d * 12))
	if fig:
		fig.rotation.y = _g
		if not _pts.is_empty() and absf(_g - _g_m) > .02:
			_mide_ancho(_g)
		var ve := maxf(alto, _ancho / maxf(.2, size.x / maxf(1.0, size.y)))
		var ce := centro
		if cara:
			ve = fig.altura * .33
			ce = .895
		if absf(ve - _ve) > .002 or absf(ce - _ce) > .001 or absf(_medio - _cx) > .002:
			var k := 1.0 if _ve == 0.0 else minf(1.0, d * 7)
			_ve = lerpf(_ve, ve, k)
			_ce = lerpf(_ce, ce, k)
			_cx = lerpf(_cx, _medio, k)
			queue_redraw()
		var ob := Vector3(_cx, fig.altura * _ce + fig.vuelo, 0)
		_pc = move_toward(_pc, 1.0 if cara else 0.0, d * 5) if _ve != ve or _pc > 0.0 or cara else 0.0
		if _pc > 0.0:   # sigue a la cabeza, esté agachado o erguido
			ob = ob.lerp(fig.transform * fig.cabeza(), smoothstep(0.0, 1.0, _pc))
			fig.desarma(_pc > .5)
			_sin_armas = true
		elif _sin_armas:   # al volver (aunque sea de un salto, con pocos fotogramas) recupera lo que lleva
			fig.desarma(false)
			_sin_armas = false
		var di := _ve / 2 / tan(deg_to_rad(cam.fov / 2))
		cam.look_at_from_position(ob + Vector3(0, .10, 1).normalized() * di, ob)
		cam.near = maxf(.05, di - 6)
		cam.far = di + 12


func _gui_input(e: InputEvent) -> void:
	if not gira:
		return
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_arr = e.pressed
	elif e is InputEventMouseMotion and _arr:
		giro += e.relative.x * .011


func _draw() -> void:
	if luz.a > 0:
		var c := Vector2(size.x / 2, size.y * .52)
		var r := minf(size.x, size.y) * .72
		Ui.dibuja(self, "brillo", Rect2(c - Vector2(r, r), Vector2(r, r) * 2), Color(luz.r, luz.g, luz.b, luz.a * .22))
	# sombra en el suelo
	var v := _ve if _ve > 0.0 else alto
	var y := size.y * (.5 + (_ce * (fig.altura if fig else 1.8)) / v)
	var w := size.y / v * maxf(.75, _ancho * .42)
	if y < size.y + 20:
		draw_set_transform(Vector2(size.x / 2 - _cx * size.y / v, y), 0, Vector2(1, .20))
		for i in 6:
			draw_circle(Vector2.ZERO, w * (1.0 - i * .13), Color(0, 0, 0, .10))
		draw_set_transform(Vector2.ZERO)


class Lamina extends Control:
	var vp: SubViewport

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		draw_texture_rect(vp.get_texture(), Rect2(Vector2.ZERO, size), false)
