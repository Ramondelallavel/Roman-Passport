class_name Efectos
extends Node3D
## Todo lo que brilla: avisos de suelo, tajos, proyectiles, rayos, chispas, columnas de luz y luces fugaces.
## Las partículas se calculan en la tarjeta gráfica; aquí solo se colocan y se reciclan nodos.

signal tiembla(k: float)

enum { CIRCULO, ARCO, LINEA, ANILLO }
enum { AVISO, ZONA, ONDA, REFUGIO, MANCHA, PUNTERO }
enum { FIS, FUE, HIE, RAY, SOM, LUZ, NAT }
const ALTO_SUELO := .045

const C1 := [Color(1.0, .90, .74), Color(1.0, .56, .16), Color(.60, .88, 1.0), Color(.66, .80, 1.0), Color(.70, .38, 1.0), Color(1.0, .88, .48), Color(.62, .95, .34)]
const C2 := [Color(.62, .52, .42), Color(.88, .16, .04), Color(.22, .46, .92), Color(.34, .30, 1.0), Color(.24, .04, .44), Color(1.0, .58, .16), Color(.16, .46, .12)]
## Color de los avisos enemigos: el elemento manda, el daño físico va en rojo.
const CA := [Color(1.0, .20, .12), Color(1.0, .42, .08), Color(.25, .72, 1.0), Color(.45, .50, 1.0), Color(.68, .22, 1.0), Color(1.0, .82, .25), Color(.42, .90, .20)]

const SOMBREADOR := {
	"zona": preload("res://sombreadores/zona.gdshader"), "tajo": preload("res://sombreadores/tajo.gdshader"), "cinta": preload("res://sombreadores/cinta.gdshader"),
	"chispas": preload("res://sombreadores/chispas.gdshader"), "burbuja": preload("res://sombreadores/burbuja.gdshader"), "solido": preload("res://sombreadores/solido.gdshader"),
}

static var _templada := -1    ## calidad gráfica con la que ya se han preparado los efectos

var reloj := 0.0
var calidad := 1
var altura := func(_x: float, _z: float) -> float: return 0.0

var _mat := {}
var _libres := {}
var _vivos: Array = []        ## [caduca, nodo]
var _luego: Array = []        ## [cuándo, función]
var _moviles: Array = []      ## objetos en vuelo
var _focos := [[0.0, 0.0, Vector3.ZERO, Color.BLACK, 0.0, 0.0], [0.0, 0.0, Vector3.ZERO, Color.BLACK, 0.0, 0.0]]
var _foco_on := [true, true]
var _rastros: Array = []      ## manchas recientes del suelo: [posición, radio, hasta cuándo]
var _ondas: Array = []        ## ondas recientes, para que muchas a la vez no lo quemen todo: [posición, radio, hasta cuándo]
var centro := Vector3.ZERO    ## lo que mira la cámara
var _fulgor := 0.0            ## cuánta luz de habilidades se ha soltado hace un momento cerca del centro
var _expo := 0.0              ## exposición automática 0–1: cuanto más fulgor, menos suman y más cubren los efectos
var _claro := -1.0


func _init() -> void:
	name = "Efectos"
	for k in SOMBREADOR:
		var m := ShaderMaterial.new()
		m.shader = SOMBREADOR[k]
		_mat[k] = m
		_libres[k] = []
	_mat.zona.render_priority = -1


func _exit_tree() -> void:
	for k in _libres:
		for n in _libres[k]:
			if is_instance_valid(n) and not n.is_inside_tree():
				n.free()
	_libres.clear()


func _process(d: float) -> void:
	reloj += d
	RenderingServer.global_shader_parameter_set("reloj", reloj)
	var i := 0
	while i < _luego.size():
		if _luego[i][0] <= reloj:
			var q: Array = _luego[i]
			_luego.remove_at(i)
			if is_instance_id_valid(q[2]):  # is_valid() no es de fiar si el dueño ya se ha borrado
				q[1].call()
		else:
			i += 1
	i = 0
	while i < _vivos.size():
		if _vivos[i][0] <= reloj:
			var n: Variant = _vivos[i][1]
			_vivos.remove_at(i)
			if is_instance_valid(n):
				quita(n)
		else:
			i += 1
	i = 0
	while i < _moviles.size():
		if _paso_movil(_moviles[i]):
			_moviles.remove_at(i)
		else:
			i += 1
	_luces()
	_exposicion(d)


## Con muchas habilidades a la vez los efectos dejan de sumar luz y pasan a cubrir: se ve la pelea y no un fogonazo blanco.
func _exposicion(d: float) -> void:
	_fulgor *= exp(-d / .45)
	var q := smoothstep(5.0, 22.0, _fulgor)
	_expo = move_toward(_expo, q, d * (10.0 if q > _expo else 1.8))
	var c := lerpf(Clima.claro, .95, _expo)
	if absf(c - _claro) > .004:
		_claro = c
		RenderingServer.global_shader_parameter_set("claridad", c)


func _brilla(p: Vector3, v: float) -> void:
	_fulgor += v * clampf(1.5 - Vector2(p.x - centro.x, p.z - centro.z).length() / 12.0, 0.0, 1.0)


## Aún no se ha dibujado ningún efecto con la calidad actual.
static func frio() -> bool:
	return _templada != Config.calidad()


## Dibuja una vez cada clase de efecto, a escondidas tras la pantalla de carga: el teléfono compila aquí los sombreadores y
## no en mitad del primer combate. `p`: punto que mira la cámara. Devuelve el nodo que hay que soltar unos cuadros después.
func templa(p: Vector3) -> Node3D:
	_templada = Config.calidad()
	for k: String in Formas.NOMBRES:
		Formas.una(k)
	var t := Node3D.new()
	t.position = p
	add_child(t)
	var c := Color(.5, .5, .5, .5)
	zona(CIRCULO, Vector3.ZERO, 0.0, .8, 0.0, PI, c, ZONA, 9.0, true, t)
	cinta(Vector3(0, .5, 0), Vector3(.8, 1, 0), .2, c, 2, 0.0, t)
	chispas(Vector3(0, .5, 0), 8, c, 1.0, {"bucle": true}, t)
	burbuja(Vector3(0, .6, 0), .4, c, 0.0, .5, t)
	solido("roca", Transform3D(Basis.from_scale(Vector3.ONE * .4), Vector3(.5, .4, 0)), Color.WHITE, 0.0, t)
	tajo(p, 0.0, 1.0, .8, c, .6)
	brota("hielo", [[p, .4, 0.0]], Color.WHITE, .6)
	for s: Shader in [preload("res://sombreadores/velo.gdshader"), preload("res://sombreadores/marea.gdshader"), preload("res://sombreadores/liquido.gdshader"), preload("res://sombreadores/pieza.gdshader")]:
		var n := MeshInstance3D.new()
		n.mesh = Formas.una("roca")
		var m := ShaderMaterial.new()
		m.shader = s
		n.material_override = m
		n.position.y = .5
		t.add_child(n)
	return t


## Borra todo lo que esté en pantalla (cambio de mapa o de ronda).
func limpia() -> void:
	_rastros.clear()
	_ondas.clear()
	_luego.clear()
	for v in _vivos:
		if is_instance_valid(v[1]):
			quita(v[1])
	_vivos.clear()
	for m in _moviles:
		if is_instance_valid(m.n):
			quita(m.n)
	_moviles.clear()


func tras(s: float, f: Callable) -> void:
	if s <= .01:
		f.call()
	else:
		_luego.append([reloj + s, f, f.get_object_id()])


# ───────────────────────── reciclaje ─────────────────────────
func _toma(k: String, malla: Mesh, padre: Node3D = null) -> MeshInstance3D:
	var n: MeshInstance3D = null
	while n == null and not _libres[k].is_empty():
		var x: Variant = _libres[k].pop_back()
		if is_instance_valid(x):
			n = x
	if n == null:
		n = MeshInstance3D.new()
		n.material_override = _mat[k]
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		n.set_meta("k", k)
	n.mesh = malla
	n.transform = Transform3D.IDENTITY
	n.visible = true
	(padre if padre else self).add_child(n)
	return n


func quita(n: Node3D) -> void:
	if not is_instance_valid(n) or n.is_queued_for_deletion():
		return
	suelta_hijos(n)
	if n.get_parent():
		n.get_parent().remove_child(n)
	var k: String = n.get_meta("k", "")
	if k == "" or not _libres.has(k) or _libres[k].size() > 60:
		n.queue_free()
	elif not _libres[k].has(n):
		_libres[k].append(n)


func _caduca(n: Node3D, s: float) -> void:
	_vivos.append([reloj + s, n])


func apaga(n: Node3D, s := .3) -> void:
	## acorta la vida de un nodo que ya estaba programado
	for v in _vivos:
		if v[1] == n:
			v[0] = minf(v[0], reloj + s)
			return
	_caduca(n, s)


# ───────────────────────── primitivas ─────────────────────────
func _y(p: Vector3) -> float:
	return altura.call(p.x, p.z)


## Marca de suelo. `r`: radio o media longitud; `r2`: radio interior o media anchura; `medio`: medio ángulo.
func zona(forma: int, p: Vector3, dir: float, r: float, r2: float, medio: float, color: Color, modo: int, dur: float, permanente := false, padre: Node3D = null) -> MeshInstance3D:
	var n := _toma("zona", Formas.cuadro(), padre)
	var ex := r + .25
	var ez := (r2 if forma == LINEA else r) + .25
	var y := ALTO_SUELO + (.015 if modo == AVISO else (.0 if modo != MANCHA else -.015)) + fmod(p.x * .37 + p.z * .53, 1.0) * .008
	n.transform = Transform3D(Basis(Vector3.UP, -dir) * Basis.from_scale(Vector3(ex, 1, ez)), Vector3(p.x, y + (0.0 if padre else _y(p)), p.z))
	if modo == ONDA:
		_brilla(p, r * .5 * color.a)
		color.a *= _hueco(p, r)
	n.set_instance_shader_parameter("color", color)
	n.set_instance_shader_parameter("forma", Vector4(forma, r, r2, medio))
	n.set_instance_shader_parameter("marcha", Vector4(reloj, dur, modo, fmod(p.x * 3.1 + p.z * 1.7, 50.0)))
	if not permanente:
		_caduca(n, dur + .05)
	return n


## Fuerza con que se dibuja una onda según las que ya hay encima: en los combates multitudinarios cada una pesa menos.
func _hueco(p: Vector3, r: float) -> float:
	var n := 0
	for i in range(_ondas.size() - 1, -1, -1):
		var o: Array = _ondas[i]
		if o[2] < reloj:
			_ondas.remove_at(i)
		elif (o[0] as Vector3).distance_to(p) < (float(o[1]) + r) * .6:
			n += 1
	_ondas.append([p, r, reloj + .3])
	return 1.0 / (1.0 + .4 * n)


func retalla(n: MeshInstance3D, forma: int, r: float, r2 := 0.0, medio := 0.0) -> void:
	var t := n.transform
	n.transform = Transform3D(t.basis.orthonormalized() * Basis.from_scale(Vector3(r + .25, 1, (r2 if forma == LINEA else r) + .25)), t.origin)
	n.set_instance_shader_parameter("forma", Vector4(forma, r, r2, medio))


func tajo(p: Vector3, dir: float, ang: float, r: float, color: Color, dur := .26, lado := 1.0, incl := 0.0, dentro := .35) -> void:
	var n := _toma("tajo", Formas.tira(24))
	n.transform = Transform3D(Basis(Vector3.UP, -dir), p)
	n.custom_aabb = AABB(Vector3(-r, -r * .5, -r), Vector3(r * 2, r, r * 2))
	n.set_instance_shader_parameter("color", color)
	n.set_instance_shader_parameter("arco", Vector4(ang * lado, r, reloj, dur))
	n.set_instance_shader_parameter("extra", Vector4(dentro, incl, randf() * 40.0, 0))
	_caduca(n, dur)


static func _orienta(a: Vector3, b: Vector3) -> Transform3D:
	var x := (b - a).normalized()
	if x.length_squared() < .5:
		x = Vector3.RIGHT
	var up := Vector3.UP if absf(x.y) < .95 else Vector3.FORWARD
	var z := x.cross(up).normalized()
	return Transform3D(Basis(x, z.cross(x), z), a)


## modo: 0 rayo · 1 proyectil · 2 relámpago · 3 columna · 4 hilo · 5 estela
func cinta(a: Vector3, b: Vector3, ancho: float, color: Color, modo: int, dur := 0.0, padre: Node3D = null) -> MeshInstance3D:
	var n := _toma("cinta", Formas.tira(14), padre)
	estira(n, a, b)
	n.set_instance_shader_parameter("color", color)
	n.set_meta("ancho", ancho)
	n.set_meta("modo", modo)
	n.set_instance_shader_parameter("talla", Vector4(a.distance_to(b), ancho, modo, randf() * 60.0))
	n.set_instance_shader_parameter("marcha", Vector4(reloj, dur, 0, 0))
	if dur > 0.0:
		_caduca(n, dur)
	return n


func estira(n: MeshInstance3D, a: Vector3, b: Vector3) -> void:
	n.transform = _orienta(a, b)
	var l := a.distance_to(b)
	n.custom_aabb = AABB(Vector3(-l, -2, -2), Vector3(l * 2.0, 4, 4))
	if n.has_meta("modo"):
		n.set_instance_shader_parameter("talla", Vector4(l, n.get_meta("ancho"), n.get_meta("modo"), float(n.get_instance_id() % 60)))


## Partículas. o: modo, dib, v (velocidad), g (gravedad), t (tamaño), r (radio), ab (apertura), largo, c2, humo (0–1), dir, bucle
func chispas(p: Vector3, n_: int, color: Color, dur: float, o := {}, padre: Node3D = null) -> MeshInstance3D:
	var cu := 8 if n_ <= 8 else (16 if n_ <= 16 else (32 if n_ <= 32 else 64))
	var vis := float(n_) / cu
	if calidad == 0:
		vis *= .55
	var n := _toma("chispas", Formas.puntos(cu), padre)
	n.transform = Transform3D(Basis(Vector3.UP, -float(o.get("dir", 0.0))), p)
	var al: float = maxf(o.get("v", 4.0) * dur, o.get("r", .3)) + 2.0
	n.custom_aabb = AABB(Vector3(-al, -2, -al), Vector3(al * 2, al + 9, al * 2))
	var c2: Color = o.get("c2", color)
	c2.a = o.get("humo", 0.0)
	var bucle: bool = o.get("bucle", false)
	n.set_instance_shader_parameter("color", color)
	n.set_instance_shader_parameter("color_b", c2)
	n.set_instance_shader_parameter("marcha", Vector4(reloj, dur, o.get("modo", 0), -randf() - .01 if bucle else randf() + .01))
	n.set_instance_shader_parameter("fisica", Vector4(o.get("v", 4.0), o.get("g", 6.0), o.get("t", .12), o.get("r", .3)))
	n.set_instance_shader_parameter("extra", Vector4(o.get("dib", 0), o.get("ab", 1.0), o.get("largo", 0.0), vis))
	if not bucle:
		_caduca(n, dur * 1.12)
	return n


func burbuja(p: Vector3, r: float, color: Color, dur := 0.0, relleno := .0, padre: Node3D = null) -> MeshInstance3D:
	var n := _toma("burbuja", Formas.esfera(), padre)
	n.transform = Transform3D(Basis.from_scale(Vector3(r, r, r)), p)
	n.set_instance_shader_parameter("color", color)
	n.set_instance_shader_parameter("marcha", Vector4(reloj, dur, relleno, randf() * 9.0))
	if dur > 0.0:
		_caduca(n, dur)
	return n


func solido(malla: String, tr: Transform3D, color := Color.WHITE, dur := 0.0, padre: Node3D = null) -> MeshInstance3D:
	var n := _toma("solido", Formas.una(malla), padre)
	n.transform = tr
	n.set_instance_shader_parameter("color", color)
	n.set_instance_shader_parameter("marcha", Vector4.ZERO)
	if dur > 0.0:
		_caduca(n, dur)
	return n


## Conjunto de puntas que salen del suelo y vuelven a hundirse. `l`: [posición, escala, retardo]
func brota(malla: String, l: Array, color: Color, dur: float, inclina := .25) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true  # sin color por ejemplar el motor lo lee negro cuando sí hay datos propios
	mm.use_custom_data = true
	mm.mesh = Formas.una(malla)
	mm.instance_count = l.size()
	var mx := 0.0
	var hm := 0.0
	for i in l.size():
		var p: Vector3 = l[i][0]
		var e: float = l[i][1]
		var b := Basis.from_euler(Vector3(randf_range(-inclina, inclina), randf() * TAU, randf_range(-inclina, inclina))) * Basis.from_scale(Vector3(e, e * randf_range(.8, 1.2), e))
		mm.set_instance_transform(i, Transform3D(b, Vector3(p.x, _y(p) - .05, p.z)))
		mm.set_instance_color(i, Color.WHITE)
		mm.set_instance_custom_data(i, Color(l[i][2], dur, 0, 0))
		mx = maxf(mx, l[i][2])
		hm = maxf(hm, e)
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.material_override = _mat.solido
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)
	n.set_instance_shader_parameter("color", color)
	n.set_instance_shader_parameter("marcha", Vector4(reloj, 1.0, 1.35, 0))
	_caduca(n, mx + dur)


## Objeto que viaja de a hasta b. o: arco (altura), giro (rad/s), mira (orienta hacia delante), fin (función)
func lanza(n: Node3D, a: Vector3, b: Vector3, dur: float, o := {}) -> void:
	n.position = a
	_moviles.append({"n": n, "a": a, "b": b, "t0": reloj, "dur": maxf(dur, .02), "arco": o.get("arco", 0.0), "giro": o.get("giro", 0.0), "mira": o.get("mira", false), "fin": o.get("fin"), "ac": o.get("ac", 1.0)})


func _paso_movil(m: Dictionary) -> bool:
	if not is_instance_valid(m.n):
		return true
	var t: float = (reloj - m.t0) / m.dur
	var fin := t >= 1.0
	t = pow(clampf(t, 0.0, 1.0), m.ac)
	var p: Vector3 = (m.a as Vector3).lerp(m.b, t)
	p.y += sin(t * PI) * m.arco
	var n: Node3D = m.n
	if m.mira:
		var ant := n.position
		if p.distance_squared_to(ant) > 1e-6:
			n.transform = _orienta(p, p + (p - ant))
	n.position = p
	if m.giro != 0.0:
		n.rotation = Vector3(n.rotation.x, n.rotation.y, -(reloj - m.t0) * m.giro)
	if fin:
		if m.fin is Callable:
			m.fin.call()
		quita(n)
	return fin


# ── luces fugaces ──
func luz(p: Vector3, color: Color, radio: float, fuerza: float, dur: float) -> void:
	var k := 0
	var menor := INF
	for i in 2:
		var f: Array = _focos[i]
		var q: float = f[5] * clampf(1.0 - (reloj - f[0]) / maxf(f[1], .01), 0.0, 1.0)
		if q < menor:
			menor = q
			k = i
	if fuerza < menor * .8:
		return
	_brilla(p, fuerza * 2.0)
	_focos[k] = [reloj, dur, p + Vector3(0, .8, 0), color, radio, fuerza]
	_foco_on[k] = true


func _luces() -> void:
	for i in 2:
		if not _foco_on[i]:
			continue
		var f: Array = _focos[i]
		var q := clampf(1.0 - (reloj - f[0]) / maxf(f[1], .01), 0.0, 1.0)
		var n := "foco_a" if i == 0 else "foco_b"
		RenderingServer.global_shader_parameter_set(n, Vector4(f[2].x, f[2].y, f[2].z, maxf(f[4], .001)))
		var c: Color = f[3]
		c.a = clampf(f[5] * q * q, 0.0, 1.0)
		RenderingServer.global_shader_parameter_set(n + "_color", c)
		if q <= 0.0:
			_foco_on[i] = false


# ───────────────────────── conjuntos por elemento ─────────────────────────
## Estallido en un punto con el carácter de su elemento.
func estallido(el: int, p: Vector3, r: float, k := 1.0) -> void:
	var c: Color = C1[el]
	var c2: Color = C2[el]
	var n := int(clampf(8 + r * 5.0, 10, 34) * k)
	var y := _y(p)
	var q := Vector3(p.x, y + .15, p.z)
	_brilla(p, (1.0 + r) * k)
	match el:
		FIS:
			chispas(q, n, Color(.62, .54, .46, .75), .7, {"dib": 3, "v": 2.4 + r * .8, "g": -.4, "t": .45 + r * .10, "r": r * .5, "humo": .8, "c2": Color(.40, .35, .31), "ab": 1.3})
			chispas(q, int(n * .7), Color(.85, .76, .62), .55, {"dib": 2, "v": 4.5 + r, "g": 14, "t": .10 + r * .012, "r": r * .4, "humo": 1.0, "c2": Color(.45, .39, .34)})
		FUE:
			chispas(q, n, c, .55, {"dib": 0, "v": 2.8 + r * 1.1, "g": -3.0, "t": .42 + r * .10, "r": r * .45, "c2": c2, "ab": 1.2})
			chispas(q, n, Color(1, .8, .35), .8, {"dib": 1, "v": 5.5 + r * 1.2, "g": 7, "t": .055, "largo": 3.0, "r": r * .3, "c2": c2})
			chispas(q + Vector3(0, .3, 0), int(n * .4), Color(.36, .29, .25, .55), 1.0, {"dib": 3, "v": 1.6 + r * .4, "g": -1.4, "t": .5 + r * .12, "r": r * .5, "humo": .5, "c2": Color(.24, .20, .19)})
			mancha(p, r * 1.05, Color(.09, .055, .035, .50), 4.0)
			luz(q, c, r * 2.6 + 3, .85 * k, .45)
		HIE:
			chispas(q, n, Color(.80, .95, 1), .7, {"dib": 2, "v": 4.2 + r, "g": 9, "t": .13 + r * .015, "r": r * .4, "humo": .55, "c2": Color(.45, .75, 1)})
			chispas(q, int(n * .7), Color(.52, .76, 1, .6), 1.1, {"dib": 3, "v": 1.5 + r * .7, "g": -.2, "t": .5 + r * .1, "r": r * .6, "humo": .62, "c2": Color(.42, .64, .92), "ab": 1.4})
			mancha(p, r, Color(.62, .85, 1, .42), 3.5)
			luz(q, c, r * 2.2 + 3, .6 * k, .4)
		RAY:
			for i in 2 + int(r > 3.0):
				var d := Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * r * .5
				cinta(q + d + Vector3(randf_range(-1, 1), 7.5, randf_range(-1, 1)), q + d, .55, c, 2, .28)
			chispas(q, n, Color(.85, .92, 1), .5, {"dib": 1, "v": 7 + r * 1.3, "g": 5, "t": .05, "largo": 4.0, "r": r * .2, "c2": c2})
			luz(q, c, r * 3.0 + 4, 1.0 * k, .30)
		SOM:
			chispas(q, n, Color(.62, .30, 1, .9), .75, {"dib": 0, "v": 2.4 + r, "g": -1.6, "t": .34 + r * .06, "r": r * .5, "c2": c2, "ab": 1.3})
			chispas(q, int(n * .6), Color(.20, .09, .32, .7), .95, {"dib": 3, "v": 1.8 + r * .7, "g": -.9, "t": .55 + r * .1, "r": r * .6, "humo": .6, "c2": Color(.10, .05, .18)})
			luz(q, c, r * 2.4 + 3, .6 * k, .45)
		LUZ:
			columna(p, c, r * .42 + .3, 7.0, .6)
			chispas(q, n, Color(1, .95, .7), .9, {"dib": 4, "modo": 1, "v": 2.6, "g": 1.0, "t": .16, "r": r * .8, "c2": c2})
			chispas(q, int(n * .6), c, .5, {"dib": 1, "v": 5 + r, "g": 3, "t": .06, "largo": 3.0, "r": r * .3, "c2": c2})
			luz(q, c, r * 2.6 + 4, .9 * k, .5)
		NAT:
			chispas(q, n, Color(.55, .80, .28), .9, {"dib": 5, "v": 3.4 + r, "g": 4.5, "t": .13, "r": r * .5, "humo": .9, "c2": Color(.34, .46, .16)})
			chispas(q, int(n * .7), Color(.62, .95, .34, .8), .8, {"dib": 0, "v": 2.0 + r * .7, "g": -.8, "t": .22, "r": r * .6, "c2": c2})
			luz(q, c, r * 2.0 + 3, .45 * k, .4)


## Rastro que deja un golpe en el suelo. Los golpes seguidos en el mismo sitio no lo ennegrecen más.
func mancha(p: Vector3, r: float, c: Color, dur: float) -> void:
	_rastros = _rastros.filter(func(q: Array) -> bool: return reloj < q[2])
	for q: Array in _rastros:
		var o: Vector3 = q[0]
		if o.distance_to(p) < maxf(r, float(q[1])) * .8 and r < float(q[1]) * 1.6:
			return
	_rastros.append([p, r, reloj + dur * .5])
	zona(CIRCULO, p, 0, r, 0, 0, c, MANCHA, dur)


func columna(p: Vector3, c: Color, radio: float, alto := 8.0, dur := .7) -> void:
	var b := Vector3(p.x, _y(p) + .02, p.z)
	cinta(b, b + Vector3(0, alto, 0), radio * 2.4, c, 3, dur)


func humo(p: Vector3, r: float, c := Color(.6, .54, .47, .7), n := 14, dur := .8) -> void:
	chispas(Vector3(p.x, _y(p) + .12, p.z), n, c, dur, {"dib": 3, "modo": 6, "v": 2.2 + r, "g": .6, "t": .42 + r * .08, "r": r * .4, "humo": .75, "c2": c.darkened(.3)})


## Golpe que acierta en un cuerpo.
func pega(p: Vector3, el: int, fuerte := false, desde := Vector3.ZERO) -> void:
	var c: Color = C1[el]
	var d := 0.0
	if desde != Vector3.ZERO:
		d = atan2(p.z - desde.z, p.x - desde.x)
	chispas(p, 14 if fuerte else 8, c.lightened(.3), .32, {"dib": 1, "modo": 4, "v": 9.0 if fuerte else 6.5, "g": -6, "t": .055, "largo": 3.5, "ab": .8, "dir": d, "r": .2, "c2": C2[el]})
	chispas(p, 1, c.lightened(.5), .16, {"dib": 4, "v": 0, "g": 0, "t": 1.0 if fuerte else .6, "r": 0})


## Impacto de área con la forma exacta del golpe del servidor.
func impacto(sh: int, p: Vector3, dir: float, r: float, r2: float, ang: float, largo: float, w: float, n: int, full: bool, el: int, propio: bool, sutil := false) -> void:
	var c: Color = C1[el] if propio else CA[el].lerp(C1[el], .5)
	var k := .75 if propio else 1.0
	match sh:
		0, 1, 3:
			if sh == 1 and ang < 350:
				zona(ARCO, p, dir, r, 0, deg_to_rad(ang) / 2, Color(c, k * (.45 if sutil else 1.0)), ONDA, .38)
				if not sutil:
					var m := p + Vector3(cos(dir), 0, sin(dir)) * r * .55
					estallido(el, m, r * .42, .8)
			elif sh == 3:
				zona(ANILLO, p, 0, r, r2, 0, Color(c, k), ONDA, .45)
				var q := clampi(int(r * 1.3), 5, 9)
				for i in q:
					var a := TAU * i / q + randf() * .4
					estallido(el, p + Vector3(cos(a), 0, sin(a)) * (r + r2) * .5, (r - r2) * .45, .35)
			else:
				zona(CIRCULO, p, 0, r, 0, 0, Color(c, k * (.5 if sutil else 1.0)), ONDA, .45)
				if not sutil:
					estallido(el, p, r)
			if not sutil and r > 3.5:
				tiembla.emit(clampf(r * .055, .1, .6))
		_:
			for l in lineas(sh, p, dir, ang, largo, w, n, full):
				zona(LINEA, l[0], l[1], l[2], l[3], 0, Color(c, k), ONDA, .40)
				if not sutil:
					var pasos := clampi(int(l[2] * .8), 2, 5)
					for i in pasos:
						var t := (float(i) + .5) / pasos * 2.0 - 1.0
						var m: Vector3 = l[0] + Vector3(cos(l[1]), 0, sin(l[1])) * l[2] * t
						tras(i * .025, estallido.bind(el, m, maxf(l[3], .5), .4))


## Descompone líneas, cruces y muros en rectángulos [centro, ángulo, media longitud, media anchura].
static func lineas(sh: int, p: Vector3, dir: float, ang: float, largo: float, w: float, n: int, full: bool) -> Array:
	var o := []
	var paso := deg_to_rad(ang)
	if sh == 4:
		paso = TAU / n
	if sh == 5:
		return [[p, dir + PI / 2, largo / 2, w / 2]]
	for i in n:
		var a := dir + (i * paso if sh == 4 else (i - (n - 1) / 2.0) * paso)
		if full:
			o.append([p, a, largo, w / 2])
		else:
			o.append([p + Vector3(cos(a), 0, sin(a)) * largo / 2, a, largo / 2, w / 2])
	return o


## Aviso de ataque: devuelve los nodos para poder cancelarlo.
func aviso(sh: int, p: Vector3, dir: float, r: float, r2: float, ang: float, largo: float, w: float, n: int, full: bool, dur: float, el: int, enemigo: bool) -> Array:
	var c: Color = CA[el] if enemigo else Color(C1[el], .32)
	var md := AVISO if enemigo else PUNTERO
	match sh:
		0:
			return [zona(CIRCULO, p, 0, r, 0, 0, c, md, dur)]
		1:
			return [zona(ARCO if ang < 350 else CIRCULO, p, dir, r, 0, deg_to_rad(ang) / 2, c, md, dur)]
		3:
			return [zona(ANILLO, p, 0, r, r2, 0, c, md, dur)]
	var o := []
	for l in lineas(sh, p, dir, ang, largo, w, n, full):
		o.append(zona(LINEA, l[0], l[1], l[2], l[3], 0, c, md, dur))
	return o


## Anuncia en el aire lo que va a caer sobre un aviso circular (rocas, hielo, rayos…).
func presagio(el: int, p: Vector3, r: float, dur: float) -> void:
	if dur < .45 or calidad == 0 and r < 2.0:
		return
	var b := Vector3(p.x, _y(p), p.z)
	match el:
		FUE:
			var cae := minf(dur, .55)
			tras(dur - cae, func() -> void:
				var n := solido("meteoro", Transform3D(Basis.from_scale(Vector3.ONE * clampf(r * .32, .3, 1.5)), b))
				chispas(Vector3.ZERO, 16, C1[FUE], .4, {"dib": 0, "modo": 1, "v": 5, "g": 0, "t": .5, "r": .3, "bucle": true, "c2": C2[FUE]}, n)
				_lanza_con_hijos(n, b + Vector3(3.2, 11, 2.0), b, cae, 5.0))
		FIS:
			if r < 3.2:
				var cae := minf(dur, .5)
				tras(dur - cae, func() -> void:
					var n := solido("roca", Transform3D(Basis.from_scale(Vector3.ONE * clampf(r * .5, .4, 1.6)), b))
					_lanza_con_hijos(n, b + Vector3(1.0, 10, .6), b, cae, 4.0))
		HIE:
			tras(dur - .02, func() -> void:
				var l := []
				for i in clampi(int(r * 3), 4, 12):
					var a := randf() * TAU
					var d := sqrt(randf()) * r * .8
					l.append([b + Vector3(cos(a) * d, 0, sin(a) * d), randf_range(.7, 1.3) * clampf(r * .5, .7, 1.7), randf() * .08])
				brota("hielo", l, Color(.74, .88, 1), .9))
		NAT:
			tras(dur - .02, func() -> void:
				var l := []
				for i in clampi(int(r * 3), 4, 12):
					var a := randf() * TAU
					var d := sqrt(randf()) * r * .8
					l.append([b + Vector3(cos(a) * d, 0, sin(a) * d), randf_range(.7, 1.3) * clampf(r * .5, .7, 1.7), randf() * .08])
				brota("espina", l, Color.WHITE, .9))
		SOM, LUZ, RAY:
			chispas(b + Vector3(0, .3, 0), 14, C1[el], dur * .9, {"dib": 1 if el == RAY else 0, "modo": 2, "v": 1, "g": 0, "t": .10 if el != RAY else .06, "r": r, "largo": 2.0 if el == RAY else 0.0, "c2": C2[el]})


## Los hijos (humo o fuego pegado a un proyectil) se reciclan con él.
func _lanza_con_hijos(n: Node3D, a: Vector3, b: Vector3, dur: float, giro := 0.0, arco := 0.0, fin: Variant = null) -> void:
	lanza(n, a, b, dur, {"giro": giro, "arco": arco, "ac": 1.4 if arco == 0.0 else 1.0, "fin": func() -> void:
		suelta_hijos(n)
		if fin is Callable:
			fin.call()})


func suelta_hijos(n: Node) -> void:
	if is_instance_valid(n):
		for h in n.get_children():
			if h.has_meta("k"):
				quita(h)


## Relámpago entre dos puntos con destello en cada extremo.
func relampago(a: Vector3, b: Vector3, c: Color, ancho := .5, dur := .28) -> void:
	cinta(a, b, ancho, c, 2, dur)
	chispas(b, 8, c.lightened(.4), .3, {"dib": 1, "v": 5, "g": 3, "t": .05, "largo": 3.0})


# ───────────────────────── habilidades ─────────────────────────
func _corro(p: Vector3, r: float, n: int, e := 1.0, ret := 0.0) -> Array:
	var l := []
	for i in n:
		var a := TAU * i / n
		l.append([p + Vector3(cos(a), 0, sin(a)) * r, e * randf_range(.85, 1.15), ret * i / n])
	return l


func _fila(p: Vector3, dir: float, d0: float, d1: float, n: int, ancho: float, e: float, ret: float) -> Array:
	var l := []
	var d := Vector3(cos(dir), 0, sin(dir))
	var s := Vector3(-d.z, 0, d.x)
	for i in n:
		var t := float(i) / maxf(1, n - 1)
		l.append([p + d * lerpf(d0, d1, t) + s * randf_range(-ancho, ancho), e * randf_range(.75, 1.25), ret * t])
	return l


func _abanico(p: Vector3, dir: float, ang: float, r: float, n: int, e: float, ret: float) -> Array:
	var l := []
	for i in n:
		var d := randf_range(.25, 1.0)
		var a := dir + randf_range(-.5, .5) * ang
		l.append([p + Vector3(cos(a), 0, sin(a)) * r * d, e * randf_range(.7, 1.25), ret * d])
	return l


## Programa algo que hace un cuerpo; no ocurre si para entonces ya no está o se ha interrumpido.
func _con(u: Node3D, s: float, f: Callable) -> void:
	var q: int = u.corte if u is Unidad else 0
	tras(s, func() -> void:
		if is_instance_valid(u) and (not u is Unidad or u.corte == q):
			f.call())


func _pega_canal(u: Node3D, n: Node3D, dura: float) -> void:
	if u is Unidad:
		u.canal_fx = [n, reloj + dura - .05]


## Adorno propio de cada habilidad de clase. `g`: segundos hasta el primer golpe.
func habilidad(u: Node3D, fx: String, dir: float, aim: Vector3, g: float, canal: float) -> void:
	var o := u.position
	var d := Vector3(cos(dir), 0, sin(dir))
	var alto := Vector3(0, 1.0, 0)
	match fx:
		# ── bárbaro ──
		"onda_suelo":
			_con(u, g, func() -> void:
				brota("roca", _abanico(u.position, dir, 1.1, 5.0, 13, .55, .16), Color(.9, .82, .74), .7, .6)
				tiembla.emit(.45))
		"torbellino", "cosecha":
			var c := C1[FIS] if fx == "torbellino" else C1[SOM]
			var t := 0.0
			while t < maxf(canal, .6):
				_con(u, t + .05, func() -> void:
					tajo(u.position + Vector3(0, randf_range(.7, 1.3), 0), randf() * TAU, TAU * .85, 3.0 if fx == "torbellino" else 5.6, c, .34, 1.0, randf_range(-.08, .08), .45)
					if fx == "torbellino":
						humo(u.position, 1.6, Color(.6, .54, .47, .5), 6, .6))
				t += .17
		"grito", "provocar":
			var c := Color(1, .55, .22) if fx == "grito" else Color(1, .28, .2)
			for i in 3:
				_con(u, .12 + i * .14, func() -> void: zona(CIRCULO, u.position, 0, 9.0 if fx == "grito" else 7.5, 0, 0, Color(c, .8 - i * .2), ONDA, .7))
			_con(u, .12, func() -> void:
				chispas(u.position + Vector3(0, 1.5, 0), 20, c, .6, {"dib": 1, "modo": 6, "v": 11, "g": 2, "t": .06, "largo": 5.0, "r": .5, "c2": Color(.7, .1, .05)})
				tiembla.emit(.3))
		"salto":
			humo(o, 1.5)
			_con(u, g, func() -> void:
				brota("roca", _corro(aim, 2.2, 9, .6, .0), Color(.9, .82, .74), .7, .7)
				tiembla.emit(.6))
		"aura_sangre", "ira":
			var c := Color(1, .16, .12)
			chispas(o + alto * .3, 24, c, .8, {"dib": 0, "modo": 2, "v": 1, "g": 0, "t": .16, "r": 3.0, "c2": Color(.4, 0, 0)})
			_con(u, .3, func() -> void:
				zona(CIRCULO, u.position, 0, 3.0, 0, 0, c, ONDA, .6)
				chispas(u.position, 30, c, 1.0, {"dib": 1, "modo": 1, "v": 5, "g": 0, "t": .07, "largo": 4.0, "r": 1.0, "c2": Color(.5, 0, .05)})
				if fx == "ira":
					columna(u.position, Color(.75, .15, .25), 1.6, 9, 1.0)
					luz(u.position, c, 10, .9, .9)
					tiembla.emit(.6))
		"ejecucion", "golpe_maestro", "destino":
			var c: Color = Color(1, .25, .15) if fx == "ejecucion" else (C1[FUE] if fx == "golpe_maestro" else C1[SOM])
			chispas(o + Vector3(0, 2.3, 0), 18, c, g, {"dib": 0, "modo": 2, "v": 1, "g": 0, "t": .14, "r": 1.8, "c2": c.darkened(.5)})
			_con(u, g - .08, func() -> void:
				var q := u.position + d * 1.4
				cinta(q + Vector3(0, 5, 0), q + d * 1.2, 1.1, c, 5, .3)
				tiembla.emit(.55))
		"cataclismo":
			for i in 3:
				_con(u, g + [0.0, .45, .9][i], func() -> void:
					var r: float = [2.8, 5.2, 8.2][i]
					brota("lava" if i == 2 else "roca", _corro(u.position, r, [8, 13, 18][i], [.7, .85, 1.1][i], .05), Color.WHITE, .8, .5)
					tiembla.emit([.5, .65, .9][i]))
		# ── caballero ──
		"golpe_escudo":
			_con(u, g, func() -> void:
				var q := u.position + d * 1.2 + alto
				chispas(q, 1, Color(1, .95, .75), .2, {"dib": 4, "v": 0, "g": 0, "t": 1.6, "r": 0})
				tajo(q - d * .4, dir, 1.9, 2.4, Color(1, .88, .6), .22, 1, 0, .7))
		"estocada":
			_con(u, g - .03, func() -> void: cinta(u.position + alto, u.position + alto + d * 4.9, .9, Color(1, .95, .8), 5, .22))
		"muro":
			var n := burbuja(alto * .9, 1.35, Color(1, .85, .5, .8), maxf(canal, .5), 0.0, u)
			_pega_canal(u, n, canal)
		"contra":
			burbuja(o + alto * .9, 1.2, Color(1, .95, .8, .9), .9)
		"juicio", "mil_cortes", "filos":
			var c := Color(1, .92, .7) if fx == "juicio" else (Color(.8, .5, 1) if fx == "filos" else Color(1, .5, .55))
			var t := g
			var paso := .11 if fx == "mil_cortes" else .13
			while t < maxf(canal, .75):
				_con(u, t, func() -> void:
					tajo(u.position + Vector3(0, randf_range(.6, 1.5), 0), dir + randf_range(-.35, .35), 2.0, randf_range(2.3, 3.1), c, .18, 1.0 if randf() < .5 else -1.0, randf_range(-.6, .6), .3))
				t += paso
		"legion":
			_con(u, g - .15, func() -> void:
				var s := Vector3(-d.z, 0, d.x)
				for i in 4:
					var q := u.position + s * (i - 1.5) * 2.2 - d * 1.5
					var n := chispas(q + alto, 24, Color(.7, .85, 1), .8, {"dib": 0, "modo": 1, "v": 1, "g": 0, "t": .4, "r": .4, "bucle": true, "c2": Color(.3, .5, 1)})
					lanza(n, q + alto, q + d * 15.0 + alto, .75)
					cinta(q + alto, q + d * 15 + alto, 1.7, Color(.6, .8, 1, .7), 5, .8))
		# ── asesino ──
		"punalada":
			_con(u, g - .02, func() -> void: cinta(u.position + alto, u.position + alto + d * 2.5, .5, Color(1, .4, .4), 5, .18))
		"sombra_paso", "parpadeo", "velo":
			var c := C1[SOM] if fx != "parpadeo" else Color(.45, .65, 1)
			chispas(o + alto, 22, c, .5, {"dib": 0, "v": 3, "g": -1, "t": .26, "r": .4, "c2": c.darkened(.6)})
			chispas(o, 14, Color(.10, .05, .18, .8), .8, {"dib": 3, "v": 1.6, "g": -.8, "t": .7, "r": .5, "humo": .8, "c2": Color(.04, .02, .08)})
		"humo":
			chispas(o + alto * .4, 32, Color(.26, .26, .32, .9), 1.6, {"dib": 3, "modo": 6, "v": 3.2, "g": .4, "t": 1.4, "r": .5, "humo": .95, "c2": Color(.14, .14, .18)})
		"aura_veneno", "eclipse", "temporada", "temple", "aura_solar", "forja_viva", "transformar", "avatar", "armadura_huesos":
			var c: Color = {"aura_veneno": C1[NAT], "eclipse": C1[SOM], "temporada": Color(1, .7, .25), "temple": Color(1, .6, .2), "aura_solar": C1[LUZ], "forja_viva": C1[FUE], "transformar": C1[NAT], "avatar": C1[NAT], "armadura_huesos": Color(.9, .86, .74)}[fx]
			chispas(o, 26, c, .9, {"dib": 5 if fx in ["transformar", "avatar"] else 0, "modo": 5, "v": 5, "g": 2.4, "t": .17, "r": 1.2, "c2": c.darkened(.5)})
			_con(u, .25, func() -> void:
				zona(CIRCULO, u.position, 0, 2.4, 0, 0, c, ONDA, .55)
				luz(u.position, c, 7, .7, .6)
				if fx in ["eclipse", "avatar", "forja_viva", "temporada"]:
					columna(u.position, c, 1.3, 8, .9)
					tiembla.emit(.35)
				if fx == "armadura_huesos":
					brota("hueso", _corro(u.position, 1.1, 8, .8, .1), Color.WHITE, .8, .1))
		"marca", "maldicion":
			var c := Color(1, .75, .2) if fx == "marca" else C1[SOM]
			cinta(o + alto * 1.3, Vector3(aim.x, _y(aim) + 1.2, aim.z), .22, c, 5, .35)
			if fx == "maldicion":
				chispas(Vector3(aim.x, _y(aim), aim.z), 26, Color(.3, .1, .5, .9), 1.3, {"dib": 3, "modo": 1, "v": 1.6, "g": 0, "t": .8, "r": 4.5, "humo": .7, "c2": Color(.08, .02, .14)})
		# ── mago ──
		"nova_hielo":
			_con(u, g, func() -> void:
				brota("hielo", _corro(u.position, 2.2, 9, .8) + _corro(u.position, 4.2, 15, 1.1, .1), Color(.74, .88, 1), .9, .4)
				tiembla.emit(.3))
		"barrera", "escudo_luz":
			zona(CIRCULO, o, 0, 3.0, 0, 0, Color(.5, .75, 1) if fx == "barrera" else C1[LUZ], ONDA, .6)
		"meteoro":
			var b := Vector3(aim.x, _y(aim), aim.z)
			zona(CIRCULO, aim, 0, 6, 0, 0, Color(1, .5, .15, .5), PUNTERO, g)
			_con(u, maxf(0.0, g - .7), func() -> void:
				var n := solido("meteoro", Transform3D(Basis.from_scale(Vector3.ONE * 1.9), b))
				chispas(Vector3.ZERO, 32, C1[FUE], .45, {"dib": 0, "modo": 1, "v": 5, "g": 0, "t": .7, "r": .6, "bucle": true, "c2": C2[FUE]}, n)
				_lanza_con_hijos(n, b + Vector3(5, 14, 3), b, .7, 5.0, 0.0, func() -> void:
					tiembla.emit(1.0)
					luz(b, C1[FUE], 14, 1.0, .8)
					brota("lava", _corro(b, 3.6, 12, 1.1), Color.WHITE, 1.2, .5)))
		"singularidad", "gravedad":
			var c := C1[SOM] if fx == "singularidad" else Color(.55, .6, 1)
			var b := Vector3(aim.x, _y(aim) + 1.2, aim.z)
			chispas(b, 48, c, 3.0, {"dib": 1, "modo": 2, "v": 1, "g": 0, "t": .07, "largo": 3.0, "r": 6.0, "bucle": false, "c2": C2[SOM]})
			for i in 5:
				_con(u, i * .55, func() -> void: chispas(b, 24, c, .7, {"dib": 0, "modo": 2, "v": 1, "g": 0, "t": .16, "r": 5.0, "c2": C2[SOM]}))
			var n := burbuja(b, .9, Color(c, 1.0), 3.0, .05)
			n.set_meta("k", "burbuja")
		# ── cazador ──
		"salto_atras":
			humo(o, 1.0)
		"halcon":
			_con(u, maxf(0, g - .25), func() -> void:
				var a := u.position - d * 3 + Vector3(0, 2.6, 0)
				var n := solido("halcon", Transform3D(Basis.from_scale(Vector3.ONE * 2.2), a))
				var ho := chispas(Vector3.ZERO, 32, C1[SOM], .5, {"dib": 0, "modo": 1, "v": .6, "g": 0, "t": .5, "r": .5, "bucle": true, "c2": C2[SOM]}, n)
				ho.scale = Vector3.ONE * .5
				n.transform = _orienta(a, a + d)
				n.scale = Vector3.ONE * 2.2
				lanza(n, a, u.position + d * 17 + Vector3(0, 1.1, 0), .6, {"fin": suelta_hijos.bind(n)}))
		"invocar_bestia", "invocar_huesos", "invocar_golem", "ejercito", "totem", "torreta":
			var c: Color = {"invocar_bestia": C1[NAT], "totem": C1[NAT], "torreta": C1[FUE]}.get(fx, C1[SOM])
			var q := o if fx in ["ejercito", "invocar_huesos", "invocar_bestia", "invocar_golem"] else aim
			zona(CIRCULO, q, 0, 4.5 if fx == "ejercito" else 2.2, 0, 0, c, REFUGIO, 1.0)
			chispas(Vector3(q.x, _y(q), q.z), 28, c, 1.0, {"dib": 0, "modo": 1, "v": 2.6, "g": 0, "t": .2, "r": 4.0 if fx == "ejercito" else 1.4, "c2": c.darkened(.5)})
			if fx in ["ejercito", "invocar_huesos"]:
				brota("hueso", _corro(q, 3.6 if fx == "ejercito" else 1.7, 14 if fx == "ejercito" else 7, .7, .3), Color.WHITE, .9, .3)
		# ── paladín ──
		"curar", "curar_nat":
			var c := C1[LUZ] if fx == "curar" else C1[NAT]
			zona(CIRCULO, o, 0, 6.0, 0, 0, Color(c, .8), ONDA, .8)
			columna(o, c, 1.2, 6, .8)
		"aura_luz", "alas":
			var c := C1[LUZ]
			zona(CIRCULO, o, 0, 7.0, 0, 0, c, ONDA, .9)
			columna(o, c, 1.8, 10, 1.1)
			chispas(o, 40, Color(1, .95, .75), 1.6, {"dib": 5, "modo": 5, "v": 3, "g": 3.0, "t": .16, "r": 1.8, "c2": C2[LUZ]})
			luz(o, c, 12, .9, 1.0)
		"cadenas_luz":
			for i in 7:
				var a := TAU * i / 7
				_con(u, g, func() -> void: cinta(u.position + alto, u.position + Vector3(cos(a) * 6.8, .3, sin(a) * 6.8), .28, C1[LUZ], 4, .55))
		"juicio_final":
			chispas(o + Vector3(0, 3.5, 0), 40, C1[LUZ], g, {"dib": 0, "modo": 2, "v": 1, "g": 0, "t": .2, "r": 6.0, "c2": C2[LUZ]})
			_con(u, g, func() -> void:
				for i in 9:
					var a := TAU * i / 9
					_con(u, i * .035, columna.bind(u.position + Vector3(cos(a), 0, sin(a)) * (3.0 if i % 2 else 6.8), C1[LUZ], 1.3, 11, .8))
				columna(u.position, Color(1, .97, .85), 2.6, 13, 1.0)
				luz(u.position, C1[LUZ], 16, 1.0, .9)
				tiembla.emit(.9))
		# ── nigromante ──
		"explosion_huesos":
			_con(u, g, func() -> void: brota("hueso", _corro(aim, 1.9, 9, .9), Color.WHITE, .6, .7))
		"jaula_huesos":
			_con(u, maxf(0, g - .1), func() -> void: brota("hueso", _corro(aim, 2.5, 14, 1.35, .12), Color.WHITE, 2.4, .1))
		"segar":
			_con(u, g - .25, func() -> void:
				tajo(u.position + Vector3(0, .9, 0), dir, TAU * .95, 8.0, C1[SOM], .5, 1.0, 0, .55)
				tiembla.emit(.4))
		# ── druida ──
		"zarzas":
			_con(u, maxf(0, g - .15), func() -> void: brota("espina", _fila(u.position, dir, 1.0, 8.0, 18, .8, 1.0, .22), Color.WHITE, .9, .5))
		"espinas_suelo":
			for i in 3:
				_con(u, g + i * .3, func() -> void: brota("espina", _corro(u.position, [1.6, 4.2, 6.7][i], [7, 13, 19][i], 1.0), Color.WHITE, .7, .5))
		"esporas":
			for i in 2:
				_con(u, g + i * .7, func() -> void: chispas(Vector3(aim.x, _y(aim) + .2, aim.z), 32, Color(.62, .85, .25, .85), 1.4, {"dib": 3, "modo": 6, "v": 2.6, "g": .5, "t": 1.0, "r": .6, "humo": .6, "c2": Color(.25, .38, .08)}))
		"terremoto":
			for i in 8:
				_con(u, i * .5, func() -> void:
					brota("roca", _corro(u.position, randf_range(2.5, 8.0), 7, .6, .1), Color(.85, .82, .7), .7, .7)
					tiembla.emit(.35))
		# ── forjarrunas ──
		"impacto_fuego":
			_con(u, g, func() -> void:
				brota("lava", _abanico(u.position, dir, 1.5, 3.2, 8, .6, .06), Color.WHITE, .7, .5)
				tiembla.emit(.35))
		"yunque":
			var b := Vector3(aim.x, _y(aim), aim.z)
			var n := solido("yunque", Transform3D(Basis(), o + alto))
			lanza(n, o + alto * 1.4, b, g, {"arco": 3.2, "giro": 9.0, "fin": func() -> void:
				tiembla.emit(.6)
				solido("yunque", Transform3D(Basis(Vector3.UP, randf() * TAU), b), Color.WHITE, 1.2)
				brota("roca", _corro(b, 1.8, 8, .5), Color(.9, .82, .74), .7, .7)})
		"chorro_fuego":
			# cuelga de la figura (que gira con el héroe): su frente es +Z
			var n := chispas(Vector3(0, 1.0, 0), 64, C1[FUE], .55, {"dib": 0, "modo": 4, "v": 12, "g": 1.5, "t": .55, "r": .5, "ab": .32, "bucle": true, "c2": C2[FUE]}, (u as Unidad).fig)
			n.transform = Transform3D(Basis(Vector3.UP, -PI / 2), Vector3(0, 1.0, .5))
			_caduca(n, maxf(canal, .4))
			_pega_canal(u, n, maxf(canal, .4))
		# ── segador ──
		"siega_luna":
			_con(u, g - .06, func() -> void: tajo(u.position + Vector3(0, .95, 0), dir, 3.1, 4.4, Color(.78, .55, 1), .34, 1, .06, .55))
		"paso_ocaso":
			cinta(o + alto, o + alto + d * 7.5, 1.2, C1[SOM], 5, .45)
		"corona", "totalidad":
			var c := C1[SOM]
			chispas(o + Vector3(0, 2.8, 0), 32, c, .8, {"dib": 0, "modo": 2, "v": 1, "g": 0, "t": .2, "r": 4.0, "c2": C2[SOM]})
			_con(u, .4, func() -> void:
				zona(ANILLO, u.position, 0, 7.5 if fx == "totalidad" else 3.6, 3.0 if fx == "totalidad" else 1.5, 0, c, ONDA, .8)
				if fx == "totalidad":
					columna(u.position, Color(1, .8, .4), 2.0, 13, 1.3)
					luz(u.position, Color(1, .7, .3), 14, 1.0, 1.2)
					tiembla.emit(.8))
		"fin_dias":
			zona(LINEA, o + d * 9, dir, 9, 2, 0, Color(.8, .4, 1, .6), PUNTERO, g)
			chispas(o + Vector3(0, 3, 0), 40, C1[SOM], g, {"dib": 0, "modo": 2, "v": 1, "g": 0, "t": .22, "r": 5.0, "c2": C2[SOM]})
			_con(u, g, func() -> void:
				cinta(u.position + alto * .4, u.position + alto * .4 + d * 18, 4.5, Color(1, .75, .45), 0, .5)
				tiembla.emit(1.0)
				luz(u.position + d * 8, Color(1, .7, .4), 16, 1.0, .7))


# ───────────────────────── proyectiles ─────────────────────────
const PROY_FX := {"cadena": "cadena", "cuchillos": "cuchillo", "flecha_perforante": "flecha", "flecha_explosiva": "flecha", "rafaga": "flecha", "martillo_luz": "martillo", "lanza_hueso": "lanza_hueso", "enjambre": "abeja", "media_luna": "luna"}


## Nodo visual de un proyectil. Devuelve [nodo, ¿gira?].
func proyectil(accion: Dictionary, el: int, w: float, propio: bool, elem_arma := -1) -> Node3D:
	var n := Node3D.new()
	add_child(n)
	var fx: String = accion.get("fx", "")
	var an: String = accion.get("anim", "")
	var malla: String = PROY_FX.get(fx, "")
	if malla == "":
		if an.begins_with("bow") or an.begins_with("crossbow"):
			malla = "flecha"
		elif an.begins_with("xbow"):
			malla = "virote"
		elif el == FIS and an in ["throw", "slam", "2h_slam", "1h_slam"]:
			malla = "piedra" if w < .7 else "roca"
		elif el == FIS and an in ["stab", "dual_a", "dual_b", "spin_throw"]:
			malla = "cuchillo"
		elif el == HIE:
			malla = "hielo"
	var c: Color = C1[el] if propio else CA[el].lerp(C1[el], .45)
	if elem_arma > 0 and el == FIS:
		c = C1[elem_arma]
	n.set_meta("giro", 0.0)
	if malla != "":
		var m := solido(malla, Transform3D.IDENTITY, Color.WHITE, 0.0, n)
		var e := 1.0
		match malla:
			"piedra", "roca":
				e = clampf(w / .5, .7, 2.0)
				n.set_meta("giro", 9.0)
			"martillo":
				e = 1.15
				n.set_meta("giro", 14.0)
			"luna":
				e = 1.5
				n.set_meta("gira_y", 15.0)
			"hielo":
				m.rotation = Vector3(0, 0, -PI / 2)
				e = clampf(w * 1.6, .5, 1.6)
			"abeja":
				e = 1.3
		m.scale = Vector3.ONE * e
	var brillo := el != FIS or malla == ""
	if malla in ["flecha", "virote", "cuchillo", "lanza_hueso", "cadena"] or brillo or not propio:
		var l := 1.6 if malla != "" else 1.9
		var q := cinta(Vector3.ZERO, Vector3(l * (1.0 if brillo else .8), 0, 0), maxf(w * (2.3 if brillo else .9), .22), Color(c, 1.0 if brillo else (.55 if propio else .8)), 1, 0.0, n)
		q.set_meta("k", "cinta")
	if brillo and calidad > 0:
		chispas(Vector3.ZERO, 8, c, .35, {"dib": 1 if el == RAY else 0, "modo": 1, "v": .8, "g": 0, "t": .16 if el != RAY else .07, "r": w * .5, "bucle": true, "c2": C2[el]}, n)
	return n


func rompe(n: Node3D, p: Vector3, el: int, r: float, acierta: bool) -> void:
	suelta_hijos(n)
	n.queue_free()
	if r > 1.2:
		impacto(0, p, 0, r, 0, 0, 0, 0, 1, false, el, true)
	elif acierta:
		chispas(p, 10, C1[el], .35, {"dib": 1, "v": 5, "g": 5, "t": .05, "largo": 2.5, "c2": C2[el]})
	else:
		chispas(p, 6, C1[el].darkened(.2), .3, {"dib": 0, "v": 2, "g": 2, "t": .12, "c2": C2[el]})


# ───────────────────────── estados ─────────────────────────
## Partículas pegadas a un cuerpo mientras dura un estado. Devuelve nulo si no lleva.
func estado(id: String, u: Node3D, alto: float, r: float) -> Node3D:
	var p := Vector3(0, alto * .15, 0)
	match id:
		"quemadura":
			return chispas(p, 12, C1[FUE], .7, {"dib": 0, "modo": 1, "v": 1.7 * alto / 1.8, "g": 0, "t": .22 * maxf(1, r), "r": r * .8, "bucle": true, "c2": C2[FUE]}, u)
		"veneno":
			return chispas(p, 10, Color(.55, .9, .25), 1.1, {"dib": 0, "modo": 1, "v": 1.0, "g": 0, "t": .12 * maxf(1, r), "r": r * .8, "bucle": true, "c2": C2[NAT]}, u)
		"sangrado":
			return chispas(p + Vector3(0, alto * .4, 0), 8, Color(.75, .05, .05), .7, {"dib": 0, "v": .8, "g": 6, "t": .07, "r": r * .6, "bucle": true, "humo": .9, "c2": Color(.35, 0, 0)}, u)
		"maldicion", "miedo":
			return chispas(p, 10, C1[SOM], 1.2, {"dib": 0, "modo": 5, "v": 1.6, "g": alto * .7, "t": .16, "r": r + .3, "bucle": true, "c2": C2[SOM]}, u)
		"frio", "congelado":
			return chispas(p, 8, Color(.75, .92, 1, .5), 1.3, {"dib": 3, "modo": 1, "v": .5, "g": 0, "t": .45 * maxf(1, r), "r": r, "bucle": true, "humo": .25, "c2": Color(.6, .8, 1)}, u)
		"electrizado":
			return chispas(p + Vector3(0, alto * .35, 0), 8, C1[RAY], .35, {"dib": 1, "v": 3.5, "g": 0, "t": .04, "largo": 4.0, "r": r * .6, "bucle": true, "c2": C2[RAY]}, u)
		"aturdido", "derribado", "quebrado":
			return chispas(Vector3(0, alto * 1.08, 0), 8, Color(1, .88, .45), 1.4, {"dib": 4, "modo": 5, "v": 1.6, "g": .1, "t": .15 * maxf(1, r * .8), "r": .35 * maxf(1, r * 1.3), "bucle": true, "c2": Color(1, .7, .2)}, u)
		"regeneracion":
			return chispas(p, 8, Color(.5, 1, .55), 1.3, {"dib": 4, "modo": 1, "v": 1.1, "g": 0, "t": .11, "r": r + .2, "bucle": true, "c2": Color(.2, .8, .4)}, u)
		"frenesi", "enfurecido", "bar_ira", "bar_sed":
			return chispas(p, 12, Color(1, .25, .15), .8, {"dib": 0, "modo": 1, "v": 1.8, "g": 0, "t": .18 * maxf(1, r * .8), "r": r * .9, "bucle": true, "c2": Color(.5, 0, .05)}, u)
		"escudado":
			return burbuja(Vector3(0, alto * .52, 0), maxf(alto * .62, r + .35), Color(1, .88, .55, .55), 0.0, 0.0, u)
		"invulnerable":
			return burbuja(Vector3(0, alto * .52, 0), maxf(alto * .66, r + .4), Color(.9, .95, 1, .8), 0.0, .04, u)
		"prision":
			return burbuja(Vector3(0, alto * .52, 0), maxf(alto * .66, r + .4), Color(.55, .8, 1, .9), 0.0, .08, u)
		"pal_alas":
			return chispas(p, 14, Color(1, .93, .7), 1.6, {"dib": 5, "modo": 5, "v": 1.6, "g": alto, "t": .13, "r": r + .7, "bucle": true, "c2": C2[LUZ]}, u)
		"polo_sol":
			return chispas(Vector3(0, alto * 1.15, 0), 8, Color(1, .82, .3), .9, {"dib": 0, "modo": 5, "v": 2.0, "g": .1, "t": .2, "r": .45, "bucle": true, "c2": Color(1, .5, .1)}, u)
		"polo_luna":
			return chispas(Vector3(0, alto * 1.15, 0), 8, Color(.6, .5, 1), .9, {"dib": 0, "modo": 5, "v": 2.0, "g": .1, "t": .2, "r": .45, "bucle": true, "c2": Color(.3, .2, .9)}, u)
	return null
