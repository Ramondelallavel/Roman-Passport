class_name Terreno
extends Node3D
## Escenario de una partida: relieve, muros, líquidos, piezas y luz fija, a partir de la rejilla del servidor.
## La cámara mira siempre hacia (−x, −z): los muros que quedarían delante de ella se levantan poco.

signal listo

enum { SUELO, BLOQUE, LIQUIDO, CAMINO, SUELO2, VACIO, BAJO, PUENTE, ALTO }
const CH := 16                 ## lado de los trozos de malla
const CUBO := 8                ## lado de los grupos de piezas
const HONDO := -.55
const ABISMO := -5.0

var W := 0
var H := 0
var c := PackedByteArray()     ## celdas del servidor
var tema := {}
var tipo := ""
var sem := 0
var radio_vista := 30.0
var densidad := 1.0            ## calidad: proporción de hierba y adornos

var _cl := PackedByteArray()   ## clase de dibujo por celda
var _px := PackedFloat32Array()
var _pz := PackedFloat32Array()
var _alt := PackedFloat32Array()  ## altura de la coronación en cada esquina
var _dist := PackedByteArray()    ## celdas hasta el suelo transitable (dentro de los bloques)
var _rng := RandomNumberGenerator.new()
var _trozos := {}
var _hechos := {}
var _pend := {}
var _mat_suelo: ShaderMaterial
var _mat_pared: ShaderMaterial
var _mat_techo: ShaderMaterial
var _mat_liq: ShaderMaterial
var _mat_hondo: ShaderMaterial
var _piezas := []              ## [{malla, mat, cubos:{clave:PackedFloat32Array}, nodo, max}]
var _hierba := {}
var _nodo_hierba: MultiMeshInstance3D
var _cubo_act := Vector2i(-999, -999)
var luces: Array = []          ## [x, y, z, Color, radio]
var _lienzo: Image             ## luz fija: rgb = lámparas, a = sombra
var _control: Image
var _tex_luz: ImageTexture
var fuegos: Array = []         ## [Vector3, Color, escala] para las llamas
var _tarea := -1
var _foco := Vector2.ZERO
var preparado := false


# ───────────────────────── preparación ─────────────────────────
static func descifra(m: Dictionary) -> PackedByteArray:
	var raw := Marshalls.base64_to_raw(m.c)
	var r := PackedByteArray()
	r.resize(int(m.w) * int(m.h))
	var i := 0
	for k in range(0, raw.size() - 1, 2):
		var n := ((raw[k] & 15) << 8 | raw[k + 1]) + 1
		var v := raw[k] >> 4
		for j in n:
			r[i + j] = v
		i += n
	return r


func monta(m: Dictionary, celdas: PackedByteArray) -> void:
	W = int(m.w)
	H = int(m.h)
	c = celdas
	tipo = m.tipo
	sem = int(m.sem) & 0x7fffffff
	tema = Temas.de(m.tema, tipo)
	_foco = Vector2(m.ini[0], m.ini[1])
	var rutas := ["res://arte/suelo/madera.res", "res://arte/suelo/%s.res" % tema.pared, "res://arte/suelo/follaje.res"]
	for s in tema.suelo:
		rutas.append("res://arte/suelo/%s.res" % s)
	for k in tema.kit:
		rutas += Arte.rutas("mundo/" + k.get_slice(":", 0))
	rutas += Arte.rutas("mundo/comun")
	Arte.pide(rutas, func() -> void:
		var tx := []
		for k in tema.kit:
			tx += Arte.rutas_tex(Arte.modelo("mundo/" + k.get_slice(":", 0)))
		Arte.pide(tx, func() -> void:
			if is_instance_valid(self):
				_materiales()
				_tarea = WorkerThreadPool.add_task(_prepara)))


func _exit_tree() -> void:
	if _tarea >= 0:
		WorkerThreadPool.wait_for_task_completion(_tarea)
		_tarea = -1
	for k in _pend:
		WorkerThreadPool.wait_for_task_completion(_pend[k])
	_pend.clear()


## Trabajo pesado en un hilo aparte; termina en `_acaba`.
func _prepara() -> void:
	_rng.seed = sem + 17
	_clases()
	_suaviza()
	_alturas()
	_coloca()
	_ilumina()
	_acaba.call_deferred()


func _clases() -> void:
	_cl.resize(W * H)
	for i in W * H:
		_cl[i] = c[i]
	# Los pilares y rocas sueltos no se dibujan como muro: los sustituye una pieza.
	var visto := PackedByteArray()
	visto.resize(W * H)
	for i in W * H:
		if c[i] != BLOQUE or visto[i]:
			continue
		var pila := [i]
		var grupo := []
		visto[i] = 1
		while not pila.is_empty():
			var k: int = pila.pop_back()
			if grupo.size() < 9:
				grupo.append(k)
			else:
				grupo.append(-1)
			var x := k % W
			@warning_ignore("integer_division")
			var y := k / W
			if x > 0 and c[k - 1] == BLOQUE and not visto[k - 1]:
				visto[k - 1] = 1
				pila.append(k - 1)
			if x < W - 1 and c[k + 1] == BLOQUE and not visto[k + 1]:
				visto[k + 1] = 1
				pila.append(k + 1)
			if y > 0 and c[k - W] == BLOQUE and not visto[k - W]:
				visto[k - W] = 1
				pila.append(k - W)
			if y < H - 1 and c[k + W] == BLOQUE and not visto[k + W]:
				visto[k + W] = 1
				pila.append(k + W)
		if grupo.size() <= 8:
			var s := Vector2.ZERO
			for k in grupo:
				_cl[k] = SUELO
				@warning_ignore("integer_division")
				s += Vector2(k % W + .5, k / W + .5)
			_pilares.append([s / grupo.size(), sqrt(grupo.size() / PI) + .15])


var _pilares := []


func _clase(x: int, y: int) -> int:
	if x < 0 or y < 0 or x >= W or y >= H:
		return BLOQUE
	return _cl[y * W + x]


## Grupo de contorno: 0 suelo, 1 muro, 2 líquido, 3 abismo, 4 puente, 5 tarima.
const GRUPO := [0, 1, 2, 0, 0, 3, 0, 4, 5]


## Redondea los contornos escalonados de la rejilla sin apartarse más de 0,42 m de la colisión real.
var _contorno := PackedInt32Array()  ## ternas: esquina del contorno y sus dos vecinas en él

func _suaviza() -> void:
	var n := (W + 1) * (H + 1)
	_px.resize(n)
	_pz.resize(n)
	var lista := PackedInt32Array()
	for y in H + 1:
		for x in W + 1:
			var i := y * (W + 1) + x
			_px[i] = x
			_pz[i] = y
			if x == 0 or y == 0 or x == W or y == H:
				continue
			var k := y * W + x
			var a: int = GRUPO[_cl[k - W - 1]]
			var b: int = GRUPO[_cl[k - W]]
			var d: int = GRUPO[_cl[k - 1]]
			var e: int = GRUPO[_cl[k]]
			if a == b and a == d and a == e:
				continue
			var v := []
			if a != b:
				v.append(i - W - 1)
			if d != e:
				v.append(i + W + 1)
			if a != d:
				v.append(i - 1)
			if b != e:
				v.append(i + 1)
			if v.size() == 2:
				lista.append(i)
				lista.append(v[0])
				lista.append(v[1])
	for it in 4:
		var nx := PackedFloat32Array()
		var nz := PackedFloat32Array()
		@warning_ignore("integer_division")
		nx.resize(lista.size() / 3)
		nz.resize(nx.size())
		for q in nx.size():
			var i := lista[q * 3]
			var a := lista[q * 3 + 1]
			var b := lista[q * 3 + 2]
			nx[q] = _px[i] * .45 + (_px[a] + _px[b]) * .275
			nz[q] = _pz[i] * .45 + (_pz[a] + _pz[b]) * .275
		for q in nx.size():
			var i := lista[q * 3]
			var x := i % (W + 1)
			@warning_ignore("integer_division")
			var y := i / (W + 1)
			_px[i] = clampf(nx[q], x - .42, x + .42)
			_pz[i] = clampf(nz[q], y - .42, y + .42)
	_contorno = lista


func _fbm(n: FastNoiseLite, x: float, y: float) -> float:
	return n.get_noise_2d(x, y) * .5 + .5


func _alturas() -> void:
	# distancia dentro de los bloques (en celdas) hasta algo que no lo es
	_dist.resize(W * H)
	for y in H:
		for x in W:
			var i := y * W + x
			if _cl[i] != BLOQUE:
				_dist[i] = 0
				continue
			var d := 12
			if x > 0:
				d = mini(d, _dist[i - 1] + 1)
				if y > 0:
					d = mini(d, _dist[i - W - 1] + 1)
			if y > 0:
				d = mini(d, _dist[i - W] + 1)
				if x < W - 1:
					d = mini(d, _dist[i - W + 1] + 1)
			_dist[i] = d
	for y in range(H - 1, -1, -1):
		for x in range(W - 1, -1, -1):
			var i := y * W + x
			var d := _dist[i]
			if d == 0:
				continue
			if x < W - 1:
				d = mini(d, _dist[i + 1] + 1)
				if y < H - 1:
					d = mini(d, _dist[i + W + 1] + 1)
			if y < H - 1:
				d = mini(d, _dist[i + W] + 1)
				if x > 0:
					d = mini(d, _dist[i + W - 1] + 1)
			_dist[i] = d
	var ru := FastNoiseLite.new()
	ru.seed = sem
	ru.frequency = .16
	var n := (W + 1) * (H + 1)
	_alt.resize(n)
	var tapa := PackedFloat32Array()  # distancia al suelo que esta esquina taparía a la cámara
	tapa.resize(n)
	var inte: bool = tema.interior
	var muro: float = tema.get("muro", 3.0)
	var cor: float = tema.get("cornisa", .8)
	var sube: float = tema.get("sube", .4)
	var nat: bool = tema.has("natural") or not inte
	for y in H + 1:
		for x in W + 1:
			var i := y * (W + 1) + x
			var a := _clase(x - 1, y - 1)
			var t := 0.0
			if a == BLOQUE:
				t = 9.0
				if x > 0 and y > 0:
					t = minf(t, tapa[i - W - 2] + 1.41)
				if x > 0:
					t = minf(t, tapa[i - 1] + 1.0)
				if y > 0:
					t = minf(t, tapa[i - W - 1] + 1.0)
			tapa[i] = t
			var h := 0.0
			var r := _fbm(ru, x, y)
			if inte:
				h = minf(muro * (.82 + .36 * r if nat else 1.0), .42 + t * 1.05)
			else:
				var d := 99
				for q in [[x - 1, y - 1], [x, y - 1], [x - 1, y], [x, y]]:
					if q[0] >= 0 and q[1] >= 0 and q[0] < W and q[1] < H:
						d = mini(d, _dist[q[1] * W + q[0]])
				h = minf(cor * (.7 + .6 * r) + mini(d, 5) * sube * (.4 + 1.2 * r), .45 + t * .85)
			_alt[i] = h
	if inte:
		# en los muros en diagonal las esquinas alternan alta y baja: manda la baja, y el borde queda seguido
		var antes := _alt.duplicate()
		for q in range(0, _contorno.size(), 3):
			_alt[_contorno[q]] = minf(antes[_contorno[q]], minf(antes[_contorno[q + 1]], antes[_contorno[q + 2]]))
	if nat:
		_lima(.45 if inte else .38)


## Entre esquinas vecinas de roca la altura cambia poco a poco: sin dientes donde el muro alto pasa a bajo.
## Solo rebaja, así que nada que antes se veía queda tapado.
func _lima(k: float) -> void:
	var S := W + 1
	var roca := PackedByteArray()
	roca.resize(S * (H + 1))
	for y in H + 1:
		for x in S:
			roca[y * S + x] = 1 if _clase(x, y) == BLOQUE or _clase(x - 1, y) == BLOQUE or _clase(x, y - 1) == BLOQUE or _clase(x - 1, y - 1) == BLOQUE else 0
	var k2 := k * 1.41
	for pasada in 2:
		var o := 1 if pasada == 0 else -1
		for j in H + 1:
			var y := j if o == 1 else H - j
			for l in S:
				var x := l if o == 1 else W - l
				var i := y * S + x
				if roca[i] == 0:
					continue
				var h := _alt[i]
				var hx := x - o >= 0 and x - o <= W
				if hx and roca[i - o]:
					h = minf(h, _alt[i - o] + k)
				if y - o >= 0 and y - o <= H:
					var u := i - S * o
					if roca[u]:
						h = minf(h, _alt[u] + k)
					if hx and roca[u - o]:
						h = minf(h, _alt[u - o] + k2)
					if x + o >= 0 and x + o <= W and roca[u + o]:
						h = minf(h, _alt[u + o] + k2)
				_alt[i] = h


## Altura visible del suelo en un punto (tarimas).
func altura(x: float, z: float) -> float:
	return .34 if _clase(int(floor(x)), int(floor(z))) == ALTO else 0.0


# ───────────────────────── mallas ─────────────────────────
var _v: PackedVector3Array
var _n: PackedVector3Array
var _u: PackedVector2Array
var _k: PackedColorArray


## Trozo de terreno: devuelve los datos de cada superficie {nombre: [vértices, normales, uv, colores, índices]}.
func _trozo(cx: int, cy: int) -> Dictionary:
	var s := {}
	for q in ["suelo", "techo", "pared", "liq"]:
		s[q] = [PackedVector3Array(), PackedVector3Array(), PackedVector2Array(), PackedColorArray(), PackedInt32Array()]
	var S := W + 1
	var vacio_bajo: bool = true
	for y in range(cy * CH, mini(cy * CH + CH, H)):
		for x in range(cx * CH, mini(cx * CH + CH, W)):
			var k := y * W + x
			var v := _cl[k]
			var i0 := y * S + x
			var i1 := i0 + 1
			var i2 := i0 + S
			var i3 := i2 + 1
			if v == BLOQUE:
				if _dist[k] > 11:
					continue
				_cara(s.techo, i0, i1, i2, i3, _alt[i0], _alt[i1], _alt[i2], _alt[i3], _tono_techo(i0), _tono_techo(i1), _tono_techo(i2), _tono_techo(i3))
				continue
			if v == LIQUIDO:
				_cara(s.suelo, i0, i1, i2, i3, _orilla(x, y), _orilla(x + 1, y), _orilla(x, y + 1), _orilla(x + 1, y + 1), Color.BLACK, Color.BLACK, Color.BLACK, Color.BLACK)
				_cara(s.liq, i0, i1, i2, i3, -.15, -.15, -.15, -.15, _fondo(x, y), _fondo(x + 1, y), _fondo(x, y + 1), _fondo(x + 1, y + 1))
			elif v != VACIO:
				var h := .34 if v == ALTO else (.03 if v == PUENTE else 0.0)
				_cara(s.suelo, i0, i1, i2, i3, h, h, h, h, Color.WHITE, Color.WHITE, Color.WHITE, Color.WHITE)
			# paredes en los cuatro lados: (vecino, esquinas del borde en sentido visible desde aquí)
			var g: int = GRUPO[v]
			for q in [[x, y - 1, i0, i1], [x + 1, y, i1, i3], [x, y + 1, i3, i2], [x - 1, y, i2, i0]]:
				var w := _clase(q[0], q[1])
				var gw: int = GRUPO[w]
				if gw == g:
					continue
				if w == BLOQUE:
					var b := 0.0 if g != 2 else HONDO
					if g == 3:
						b = ABISMO
					_muro(s.pared, q[2], q[3], b, b, _alt[q[2]], _alt[q[3]], .12, 0.0)
				elif g == 3 and vacio_bajo:   # borde del abismo: la pared baja desde el suelo vecino
					var h2 := .34 if w == ALTO else 0.0
					_muro(s.pared, q[2], q[3], ABISMO, ABISMO, h2, h2, 0.0, 1.0)
				elif g == 2 and gw == 4:      # costado del puente sobre el agua
					_muro(s.pared, q[2], q[3], HONDO, HONDO, .03, .03, 0.0, 2.0)
				elif gw == 5 and g != 3:      # escalón de la tarima
					_muro(s.pared, q[2], q[3], 0.0 if g != 2 else HONDO, 0.0 if g != 2 else HONDO, .34, .34, 0.0, 0.0)
	return s


func _tono_techo(i: int) -> Color:
	return Color(clampf(_alt[i] / 3.0, 0, 1), 0, 0)


## Altura del fondo en una esquina de líquido: a ras donde toca tierra, honda en el interior.
func _orilla(x: int, y: int) -> float:
	for q in [[x - 1, y - 1], [x, y - 1], [x - 1, y], [x, y]]:
		var g: int = GRUPO[_clase(q[0], q[1])]
		if g == 0 or g == 5:
			return 0.0
	return HONDO


func _fondo(x: int, y: int) -> Color:
	var t := 0.0
	for q in [[x - 1, y - 1], [x, y - 1], [x - 1, y], [x, y]]:
		if _clase(q[0], q[1]) == LIQUIDO:
			t += .25
	return Color(t, 0, 0) if t < 1.0 else Color(1, 0, 0)


func _cara(s: Array, i0: int, i1: int, i2: int, i3: int, h0: float, h1: float, h2: float, h3: float, c0: Color, c1: Color, c2: Color, c3: Color) -> void:
	var a := Vector3(_px[i0], h0, _pz[i0])
	var b := Vector3(_px[i1], h1, _pz[i1])
	var d := Vector3(_px[i2], h2, _pz[i2])
	var e := Vector3(_px[i3], h3, _pz[i3])
	var n := (d - b).cross(e - a).normalized() if h0 != h1 or h0 != h2 or h0 != h3 else Vector3.UP
	if n.y < 0:
		n = -n
	var o: int = s[0].size()
	s[0].append_array(PackedVector3Array([a, b, d, e]))
	s[1].append_array(PackedVector3Array([n, n, n, n]))
	s[3].append_array(PackedColorArray([c0, c1, c2, c3]))
	if absf(h0 - h3) < absf(h1 - h2):
		s[4].append_array(PackedInt32Array([o, o + 1, o + 3, o, o + 3, o + 2]))
	else:
		s[4].append_array(PackedInt32Array([o, o + 1, o + 2, o + 1, o + 3, o + 2]))


## Pared vertical entre dos esquinas. `talud`: cuánto se retira la coronación. k: 0 muro, 1 abismo, 2 madera.
func _muro(s: Array, i: int, j: int, b0: float, b1: float, t0: float, t1: float, talud: float, k: float) -> void:
	var p := Vector2(_px[i], _pz[i])
	var q := Vector2(_px[j], _pz[j])
	var d := q - p
	var l := d.length()
	if l < .001:
		return
	# recorriendo el borde de la celda abierta en sentido horario, el interior queda a la derecha
	var n2 := Vector2(-d.y, d.x) / l
	var n := Vector3(n2.x, talud, n2.y).normalized()
	var o: int = s[0].size()
	s[0].append_array(PackedVector3Array([Vector3(p.x, b0, p.y), Vector3(q.x, b1, q.y), Vector3(p.x, t0, p.y), Vector3(q.x, t1, q.y)]))
	s[1].append_array(PackedVector3Array([n, n, n, n]))
	var co := Color(k * .5, 0, 0)
	s[3].append_array(PackedColorArray([co, co, co, co]))
	s[4].append_array(PackedInt32Array([o, o + 2, o + 1, o + 1, o + 2, o + 3]))


func _pon_trozo(clave: Vector2i, s: Dictionary) -> void:
	_pend.erase(clave)
	var m := ArrayMesh.new()
	var mats := []
	for q in s:
		var a: Array = s[q]
		if a[0].is_empty():
			continue
		var ar := []
		ar.resize(Mesh.ARRAY_MAX)
		ar[Mesh.ARRAY_VERTEX] = a[0]
		ar[Mesh.ARRAY_NORMAL] = a[1]
		ar[Mesh.ARRAY_COLOR] = a[3]
		ar[Mesh.ARRAY_INDEX] = a[4]
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ar)
		mats.append({"suelo": _mat_suelo, "techo": _mat_techo, "pared": _mat_pared, "liq": _mat_liq}[q])
	if mats.is_empty():
		_trozos[clave] = null
		return
	var n := MeshInstance3D.new()
	n.mesh = m
	for i in mats.size():
		n.set_surface_override_material(i, mats[i])
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if tema.interior or tema.has("anillo") else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)
	_trozos[clave] = n


func _materiales() -> void:
	var capas: Array[Image] = []
	for q in [tema.suelo[0], tema.suelo[1], tema.suelo[2], "madera"]:
		capas.append(Arte.res("res://arte/suelo/%s.res" % q))
	if not Arte.astc:
		for i in capas.size():
			capas[i] = capas[i].duplicate()
			capas[i].decompress()
	var ta := Texture2DArray.new()
	ta.create_from_images(capas)
	_mat_suelo = ShaderMaterial.new()
	_mat_suelo.shader = preload("res://sombreadores/suelo.gdshader")
	_mat_suelo.set_shader_parameter("capas", ta)
	_mat_suelo.set_shader_parameter("escala", 3.2 if tema.interior and not tema.has("natural") else 4.2)
	_mat_suelo.set_shader_parameter("tinte", Color(tema.get("tinte", "#ffffff")))
	_mat_pared = ShaderMaterial.new()
	_mat_pared.shader = preload("res://sombreadores/pared.gdshader")
	_mat_pared.set_shader_parameter("muro", Arte.textura("res://arte/suelo/%s.res" % tema.pared))
	_mat_pared.set_shader_parameter("madera", Arte.textura("res://arte/suelo/madera.res"))
	_mat_pared.set_shader_parameter("fondo", Color(tema.niebla))
	_mat_techo = ShaderMaterial.new()
	_mat_techo.shader = preload("res://sombreadores/techo.gdshader")
	_mat_techo.set_shader_parameter("capa", Arte.textura("res://arte/suelo/%s.res" % (tema.pared if tema.interior else tema.suelo[0])))
	_mat_techo.set_shader_parameter("roca", Arte.textura("res://arte/suelo/%s.res" % tema.pared))
	_mat_techo.set_shader_parameter("oscuro", 1.0 if tema.interior else 0.0)
	_mat_techo.set_shader_parameter("claro", tema.get("techo", .85))
	_mat_techo.set_shader_parameter("fondo", Color(tema.niebla))
	_mat_liq = ShaderMaterial.new()
	_mat_liq.shader = preload("res://sombreadores/liquido.gdshader")
	var lc := Color(tema.liq)
	_mat_liq.set_shader_parameter("tono", lc)
	_mat_liq.set_shader_parameter("lava", 1.0 if lc.r > .85 and lc.g > .25 and lc.b < .3 else 0.0)
	_mat_liq.set_shader_parameter("ondas", _ondas())


static var _tex_ondas: ImageTexture


static func _ondas() -> ImageTexture:
	if _tex_ondas == null:
		var n := FastNoiseLite.new()
		n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		n.frequency = .035
		n.fractal_octaves = 3
		var im := n.get_seamless_image(128, 128)
		im.generate_mipmaps()
		_tex_ondas = ImageTexture.create_from_image(im)
	return _tex_ondas


func _acaba() -> void:
	if _tarea >= 0:
		WorkerThreadPool.wait_for_task_completion(_tarea)
		_tarea = -1
	_tex_luz = ImageTexture.create_from_image(_lienzo)
	RenderingServer.global_shader_parameter_set("mapa_luz", _tex_luz)
	RenderingServer.global_shader_parameter_set("mapa_dim", Vector2(W, H))
	_mat_suelo.set_shader_parameter("control", ImageTexture.create_from_image(_control))
	for p in _piezas:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = p.malla
		var n := MultiMeshInstance3D.new()
		n.multimesh = mm
		n.material_override = p.mat
		n.custom_aabb = AABB(Vector3(-20, -8, -20), Vector3(W + 40, 20, H + 40))
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if p.sombra else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(n)
		p.nodo = n
	if not _hierba.is_empty():
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = _malla_hierba()
		_nodo_hierba = MultiMeshInstance3D.new()
		_nodo_hierba.multimesh = mm
		var mt := ShaderMaterial.new()
		mt.shader = preload("res://sombreadores/hierba.gdshader")
		mt.set_shader_parameter("hojas", Arte.textura("res://arte/suelo/follaje.res"))
		_nodo_hierba.material_override = mt
		_nodo_hierba.custom_aabb = AABB(Vector3(-20, -8, -20), Vector3(W + 40, 20, H + 40))
		_nodo_hierba.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_nodo_hierba)
	_orla()
	enfoca(_foco, true)
	preparado = true
	listo.emit()


## Mantiene cargado el entorno del punto de vista. Con `ya` construye todo antes de volver.
func enfoca(p: Vector2, ya := false) -> void:
	_foco = p
	if _mat_suelo == null or _alt.is_empty():
		return
	var r := radio_vista
	for cy in range(maxi(0, int((p.y - r) / CH)), mini(ceili(float(H) / CH), int((p.y + r) / CH) + 1)):
		for cx in range(maxi(0, int((p.x - r) / CH)), mini(ceili(float(W) / CH), int((p.x + r) / CH) + 1)):
			var k := Vector2i(cx, cy)
			if _trozos.has(k) or _pend.has(k):
				continue
			if ya:
				_pon_trozo(k, _trozo(cx, cy))
			else:
				_pend[k] = WorkerThreadPool.add_task(_teje.bind(k))
	var cb := Vector2i(int(p.x / CUBO), int(p.y / CUBO))
	if cb != _cubo_act:
		_cubo_act = cb
		_reparte()


func _teje(k: Vector2i) -> void:
	_tejido.call_deferred(k, _trozo(k.x, k.y))


## Una función con nombre, y no una anónima: si entretanto se deja la partida, el motor sabe que este nodo ya no existe.
func _tejido(k: Vector2i, s: Variant) -> void:
	if _pend.has(k):
		WorkerThreadPool.wait_for_task_completion(_pend[k])
		_pon_trozo(k, s)


## Vuelca en cada MultiMesh las piezas de los grupos a la vista.
func _reparte() -> void:
	var ks := []
	var n := ceili(radio_vista / CUBO)
	for y in range(-n, n + 1):
		for x in range(-n, n + 1):
			# detrás de la cámara (hacia +x+z) no se ve nada
			if x + y <= n and Vector2(x, y).length() <= n + .5 and x + y >= -2 * n + 1:
				ks.append(_cubo_act + Vector2i(x, y))
	for p in _piezas:
		_vuelca(p.nodo.multimesh, p.cubos, ks, 12)
	if _nodo_hierba:
		_vuelca(_nodo_hierba.multimesh, _hierba, ks, 16)


func _vuelca(mm: MultiMesh, cubos: Dictionary, ks: Array, paso: int) -> void:
	var b := PackedFloat32Array()
	for k in ks:
		if cubos.has(k):
			b.append_array(cubos[k])
	@warning_ignore("integer_division")
	var n := b.size() / paso
	if n > mm.instance_count:
		mm.instance_count = n + n / 3 + 4
	mm.visible_instance_count = n
	if n > 0:
		b.resize(mm.instance_count * paso)
		mm.buffer = b


# ───────────────────────── piezas ─────────────────────────
var _por_uso := {}


func _registra(kit: String, factor: float) -> void:
	var con := kit.get_slice(":", 0)
	var solo := Array(kit.get_slice(":", 1).split(",")) if kit.contains(":") else []
	var m := Arte.modelo("mundo/" + con)
	for n in m.meta:
		if not solo.is_empty() and not solo.has(n):
			continue
		var f: Dictionary = m.meta[n]
		var e := {"con": con, "n": n, "r": float(f.get("r", .5)), "peso": float(f.get("peso", 1)) * factor, "esc": f.get("esc", [.9, 1.15]), "luz": f.get("luz"), "flota": f.has("flota"), "caja": f.get("caja", [0, 0, 0, 0, 1, 0]), "uso": f.uso, "ids": []}
		for suf in ["", "_hojas"]:
			if m.mallas.has(n + suf):
				var hoja: bool = suf != ""
				e.ids.append(_piezas.size())
				_piezas.append({"malla": m.mallas[n + suf], "mat": _mat_pieza(m, hoja, f), "cubos": {}, "sombra": e.uso != "suelto"})
		if not _por_uso.has(f.uso):
			_por_uso[f.uso] = []
		_por_uso[f.uso].append(e)


var _mats_p := {}


func _mat_pieza(m: Modelo, hoja: bool, f: Dictionary) -> ShaderMaterial:
	var k := "%s%s%s" % [m.color, hoja, f.has("vaiven")]
	if not _mats_p.has(k):
		var s := ShaderMaterial.new()
		s.shader = preload("res://sombreadores/follaje.gdshader") if hoja else preload("res://sombreadores/pieza.gdshader")
		if hoja:
			s.set_shader_parameter("hojas", Arte.textura("res://arte/suelo/follaje.res"))
		else:
			s.set_shader_parameter("color", Arte.textura(m.color))
			s.set_shader_parameter("pack", Arte.textura(m.pack))
		_mats_p[k] = s
	return _mats_p[k]


func _elige(uso: String, maxr := 99.0, minr := 0.0) -> Dictionary:
	var l: Array = _por_uso.get(uso, [])
	var t := 0.0
	for e in l:
		if e.r <= maxr and e.r >= minr:
			t += e.peso
	if t <= 0.0:
		return {}
	var x := _rng.randf() * t
	for e in l:
		if e.r <= maxr and e.r >= minr:
			x -= e.peso
			if x <= 0.0:
				return e
	return {}


## Piezas verticales y sólidas para sustituir a los pilares de salas y ruedos.
func _elige_pilar() -> Dictionary:
	var l: Array = _por_uso.get("bloque", []).filter(func(e: Dictionary) -> bool:
		return ["columna", "monolito", "totem", "estatua", "estalagmita_a", "risco_a", "roca_a", "cristal_a", "hielo_a", "obelisco", "guardian", "puntal", "engranaje", "tuberia", "estanteria_a", "angel", "coloso"].has(e.n))
	return l[_rng.randi() % l.size()] if not l.is_empty() else _elige("bloque", 1.3, .55)


## Añade una pieza al escenario (con su luz, si la tiene).
func _planta(e: Dictionary, x: float, y: float, z: float, ang: float, esc: float) -> void:
	var b := Basis(Vector3.UP, ang).scaled(Vector3.ONE * esc)
	var k := Vector2i(int(x / CUBO), int(z / CUBO))
	var f := PackedFloat32Array([b.x.x, b.y.x, b.z.x, x, b.x.y, b.y.y, b.z.y, y, b.x.z, b.y.z, b.z.z, z])
	for i in e.ids:
		if not _piezas[i].cubos.has(k):
			_piezas[i].cubos[k] = PackedFloat32Array()
		_piezas[i].cubos[k].append_array(f)
	if e.luz:
		var o := b * Vector3(e.luz[0], e.luz[1], e.luz[2])
		var col := Color(e.luz[3])
		if tema.interior and e.luz[4] >= 4.0 and tema.has("luz"):
			col = Color(tema.luz)
		luces.append([x + o.x, y + o.y, z + o.z, col, float(e.luz[4]) * sqrt(esc)])
		if col.r > .9 and col.g > .5 and col.b < .55 and e.luz[4] >= 4.0:
			fuegos.append([Vector3(x + o.x, y + o.y, z + o.z), col, esc])


func _coloca() -> void:
	for k in tema.kit:
		_registra(k, tema.kit[k])
	var ru := FastNoiseLite.new()
	ru.seed = sem + 5
	ru.frequency = .07
	var ocup := PackedByteArray()
	ocup.resize(W * H)
	var inte: bool = tema.interior
	# pilares y rocas sueltas
	for p in _pilares:
		var e := _elige_pilar() if tema.has("anillo") or inte else _elige("bloque", 1.3, .55)
		if e.is_empty():
			e = _elige("bajo")
		if e.is_empty():
			continue
		var esc := clampf(p[1] * 1.12 / e.r, .8, 1.7)
		_planta(e, p[0].x, 0, p[0].y, _rng.randf() * TAU if tema.has("natural") or not inte else _rng.randi() % 4 * PI / 2, esc)
	# obstáculos bajos
	for y in H:
		for x in W:
			if c[y * W + x] != BAJO or ocup[y * W + x]:
				continue
			var w := 1
			var h := 1
			if x + 1 < W and c[y * W + x + 1] == BAJO:
				w = 2
			if y + 1 < H and c[(y + 1) * W + x] == BAJO:
				h = 2
			for j in h:
				for i in w:
					ocup[(y + j) * W + x + i] = 1
			var e := _elige("bajo", .75 if w * h < 3 else 9.0, 0.0 if w * h < 3 else .5)
			if e.is_empty():
				e = _elige("bajo")
			if not e.is_empty():
				_planta(e, x + w * .5, 0, y + h * .5, _rng.randf() * TAU if not inte or w * h == 1 else (0.0 if w >= h else PI / 2), clampf(.62 * sqrt(w * h) / e.r, .8, 1.45))
	if inte:
		_interior(ocup)
	elif tema.has("anillo"):
		_anillo()
	else:
		_exterior(ocup, ru)
	if not inte:
		_alrededor()
	_adornos(ocup, ru, inte)


## Bosques, riscos y ruinas sobre los terrenos bloqueados.
func _exterior(ocup: PackedByteArray, ru: FastNoiseLite) -> void:
	var dens: float = tema.dens
	var orden := PackedInt32Array()
	for i in W * H:
		if _cl[i] == BLOQUE and _dist[i] <= 6:
			orden.append(i)
	for i in range(orden.size() - 1, 0, -1):
		var j := _rng.randi_range(0, i)
		var t := orden[i]
		orden[i] = orden[j]
		orden[j] = t
	for i in orden:
		if ocup[i]:
			continue
		var d := _dist[i]
		var x := i % W
		@warning_ignore("integer_division")
		var y := i / W
		var bosq := _fbm(ru, x, y)
		if _rng.randf() > dens * (.55 + .9 * bosq) * (1.0 if d < 5 else .7):
			continue
		var e := _elige("bloque", d + .15) if d > 1 or _rng.randf() < .55 else _elige("bajo", .8)
		if e.is_empty():
			e = _elige("bajo", .9)
		if e.is_empty():
			continue
		var esc := _rng.randf_range(e.esc[0], e.esc[1]) * (1.0 if e.uso == "bajo" else 1.12)
		var r: float = e.r * esc
		if r > d + .35:
			continue
		var px := x + .5 + _rng.randf_range(-.3, .3)
		var pz := y + .5 + _rng.randf_range(-.3, .3)
		_planta(e, px, _cima(px, pz) - .05, pz, _rng.randf() * TAU, esc)
		var m := ceili(r * .95)
		for yy in range(maxi(0, y - m), mini(H, y + m + 1)):
			for xx in range(maxi(0, x - m), mini(W, x + m + 1)):
				if Vector2(xx - x, yy - y).length() < r * 1.05:
					ocup[yy * W + xx] = 1
	# faroles a la vera de los caminos
	var faro := {}
	for e in _por_uso.get("bajo", []):
		if e.n == "farol":
			faro = e
	if faro.is_empty():
		return
	var puestos := []
	for i in orden:
		if _dist[i] != 1:
			continue
		var x := i % W
		@warning_ignore("integer_division")
		var y := i / W
		var cam := false
		for q in [Vector2i(2, 0), Vector2i(-2, 0), Vector2i(0, 2), Vector2i(0, -2), Vector2i(3, 0), Vector2i(0, 3), Vector2i(-3, 0), Vector2i(0, -3)]:
			if _clase(x + q.x, y + q.y) == CAMINO:
				cam = true
		if not cam or puestos.any(func(v: Vector2) -> bool: return v.distance_squared_to(Vector2(x, y)) < 170):
			continue
		puestos.append(Vector2(x, y))
		_planta(faro, x + .5, _cima(x + .5, y + .5) - .05, y + .5, _rng.randf() * TAU, 1.15)


const ORLA := 20.0

## Piezas por fuera del mapa: en los claros de los jefes la cámara asoma por encima del borde.
func _alrededor() -> void:
	var puestos := []
	var ancho := 11.0
	var mayor := maxf(W, H)
	for i in int((W + H) * 2 * ancho * .16 * clampf(tema.get("dens", .6) * 1.5, .5, 1.2)):
		var p := Vector2(_rng.randf_range(-ancho, W + ancho), _rng.randf_range(-ancho, H + ancho))
		if mayor > 90.0:  # en las regiones casi todo caería dentro: se reparte por los cuatro lados
			var a := _rng.randf_range(-ancho, .0)
			match _rng.randi() % 4:
				0: p.x = a
				1: p.y = a
				2: p.x = W - a
				3: p.y = H - a
		if Rect2(-.6, -.6, W + 1.2, H + 1.2).has_point(p) or not _borde_firme(p):
			continue
		var e := _elige("bloque")
		if e.is_empty():
			return
		var esc := _rng.randf_range(e.esc[0], e.esc[1]) * 1.12
		var r: float = e.r * esc
		if puestos.any(func(q: Vector3) -> bool: return Vector2(q.x, q.z).distance_to(p) < (q.y + r) * .85):
			continue
		puestos.append(Vector3(p.x, r, p.y))
		if puestos.size() > 160:
			puestos.pop_front()
		_planta(e, p.x, _cima(clampf(p.x, .05, W - .05), clampf(p.y, .05, H - .05)) - .05, p.y, _rng.randf() * TAU, esc)


## ¿El terreno llega hasta el borde en esa dirección? Donde hay abismo o agua no se inventa nada.
func _borde_firme(p: Vector2) -> bool:
	return _cl[clampi(int(p.y), 0, H - 1) * W + clampi(int(p.x), 0, W - 1)] == BLOQUE


## Prolonga la coronación del borde hacia fuera con la misma altura y la misma tierra.
func _orla() -> void:
	if tema.interior:
		return
	var s := [PackedVector3Array(), PackedVector3Array(), PackedVector2Array(), PackedColorArray(), PackedInt32Array()]
	var S := W + 1
	for x in W:
		if _cl[x] == BLOQUE:
			_faldon(s, x, x + 1, Vector2(0, -ORLA), true)
		if _cl[(H - 1) * W + x] == BLOQUE:
			_faldon(s, H * S + x, H * S + x + 1, Vector2(0, ORLA), false)
	for y in H:
		if _cl[y * W] == BLOQUE:
			_faldon(s, y * S, (y + 1) * S, Vector2(-ORLA, 0), false)
		if _cl[y * W + W - 1] == BLOQUE:
			_faldon(s, y * S + W, (y + 1) * S + W, Vector2(ORLA, 0), true)
	for q in [[0, -1, -1], [W, 1, -1], [H * S, -1, 1], [H * S + W, 1, 1]]:
		if not _borde_firme(Vector2(_px[q[0]], _pz[q[0]]) - Vector2(q[1], q[2]) * .5):
			continue
		var p := Vector3(_px[q[0]], _alt[q[0]], _pz[q[0]])
		var a := Vector3(q[1] * ORLA, 0, 0)
		var b := Vector3(0, 0, q[2] * ORLA)
		var o: int = s[0].size()
		s[0].append_array(PackedVector3Array([p, p + a, p + b, p + a + b]))
		s[1].append_array(PackedVector3Array([Vector3.UP, Vector3.UP, Vector3.UP, Vector3.UP]))
		var t := _tono_techo(q[0])
		s[3].append_array(PackedColorArray([t, t, t, t]))
		s[4].append_array(PackedInt32Array([o, o + 1, o + 2, o + 1, o + 3, o + 2] if q[1] * q[2] > 0 else [o, o + 2, o + 1, o + 1, o + 2, o + 3]))
	if s[0].is_empty():
		return
	var ar := []
	ar.resize(Mesh.ARRAY_MAX)
	ar[Mesh.ARRAY_VERTEX] = s[0]
	ar[Mesh.ARRAY_NORMAL] = s[1]
	ar[Mesh.ARRAY_COLOR] = s[3]
	ar[Mesh.ARRAY_INDEX] = s[4]
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ar)
	var n := MeshInstance3D.new()
	n.mesh = m
	n.material_override = _mat_techo
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)


func _faldon(s: Array, i: int, j: int, f: Vector2, inv: bool) -> void:
	var a := Vector3(_px[i], _alt[i], _pz[i])
	var b := Vector3(_px[j], _alt[j], _pz[j])
	var v := Vector3(f.x, 0, f.y)
	var o: int = s[0].size()
	s[0].append_array(PackedVector3Array([a, b, a + v, b + v]))
	s[1].append_array(PackedVector3Array([Vector3.UP, Vector3.UP, Vector3.UP, Vector3.UP]))
	var t := _tono_techo(i)
	var u := _tono_techo(j)
	s[3].append_array(PackedColorArray([t, u, t, u]))
	s[4].append_array(PackedInt32Array([o, o + 2, o + 1, o + 1, o + 2, o + 3] if inv else [o, o + 1, o + 2, o + 1, o + 3, o + 2]))


## Altura de la coronación en un punto de los bloques.
func _cima(x: float, z: float) -> float:
	var i := clampi(int(z), 0, H - 1) * (W + 1) + clampi(int(x), 0, W - 1)
	var u := x - floorf(x)
	var v := z - floorf(z)
	return lerpf(lerpf(_alt[i], _alt[i + 1], u), lerpf(_alt[i + W + 1], _alt[i + W + 2], u), v)


## Lámparas y enseres junto a los muros de las mazmorras.
func _interior(ocup: PackedByteArray) -> void:
	var lamp: Array = []
	var pared: Array = []
	for u in _por_uso:
		for e in _por_uso[u]:
			if e.luz and e.luz[4] >= 4.0 and e.r < .8:
				lamp.append(e)
			elif u != "objeto" and e.r <= 1.25:
				pared.append(e)
	var luc := []
	var cos_ := []
	for y in range(2, H - 2):
		for x in range(2, W - 2):
			var i := y * W + x
			if _cl[i] != SUELO and _cl[i] != SUELO2 or ocup[i]:
				continue
			# contra un muro del fondo (al norte o al oeste), que es el que se ve entero
			var no := _clase(x, y - 1) == BLOQUE
			var oe := _clase(x - 1, y) == BLOQUE
			if not no and not oe:
				continue
			var p := Vector2(x, y)
			if not lamp.is_empty() and not luc.any(func(v: Vector2) -> bool: return v.distance_squared_to(p) < 42):
				luc.append(p)
				var e: Dictionary = lamp[_rng.randi() % lamp.size()]
				_planta(e, x + (.32 if oe else .5), 0, y + (.32 if no else .5), 0.0 if no else PI / 2, _rng.randf_range(.95, 1.1))
				ocup[i] = 1
			elif not pared.is_empty() and _rng.randf() < .16 and not cos_.any(func(v: Vector2) -> bool: return v.distance_squared_to(p) < 9):
				# dentro del grosor del muro, para no estorbar donde el servidor deja pasar
				var e: Dictionary = pared[_rng.randi() % pared.size()]
				if e.uso == "bloque" and e.caja[4] < 1.0:
					continue
				cos_.append(p)
				var q: float = minf(e.r, .9) * .55
				_planta(e, x + (q - .25 if oe else .5), 0, y + (q - .25 if no else .5), (0.0 if no else PI / 2) + (_rng.randf_range(-.2, .2)), _rng.randf_range(.8, .95))
				ocup[i] = 1


## Gradas de las arenas: estandartes, braseros y piezas grandes alrededor del ruedo.
func _anillo() -> void:
	var cen := Vector2(W / 2.0, H / 2.0)
	var r := W / 2.0 - 7.0
	var lamp: Array = []
	var gr: Array = []
	for u in _por_uso:
		for e in _por_uso[u]:
			if e.luz and e.luz[4] >= 4.0:
				lamp.append(e)
			elif u == "bloque":
				gr.append(e)
	var n := 28
	for i in n:
		var a := i * TAU / n
		var fuera := i % 4 != 0
		var e: Dictionary = gr[_rng.randi() % gr.size()] if fuera and not gr.is_empty() else (lamp[_rng.randi() % lamp.size()] if not lamp.is_empty() else {})
		if e.is_empty():
			continue
		var p := cen + Vector2.from_angle(a) * (r + (2.6 + _rng.randf() * 1.6 if fuera else .9))
		_planta(e, p.x, _cima(p.x, p.y) - .04, p.y, PI / 2 - a + PI, _rng.randf_range(1.0, 1.3) if fuera else 1.2)


## Adornos sin colisión: matas, huesos, setas y hierba.
func _adornos(ocup: PackedByteArray, ru: FastNoiseLite, inte: bool) -> void:
	var mata: float = tema.get("mata", 0.0) * densidad
	if inte:
		mata *= .35
	var tipos: Array = tema.get("hierba", [])
	var tot := 0.0
	for t in tipos:
		tot += t[1]
	for y in range(1, H - 1):
		for x in range(1, W - 1):
			var i := y * W + x
			var v := _cl[i]
			if ocup[i] or (v != SUELO and v != SUELO2):
				if v != BLOQUE or _dist[i] > 5 or inte:
					continue
			var borde := 0
			for q in [i - 1, i + 1, i - W, i + W]:
				if _cl[q] == BLOQUE:
					borde += 1
			if v != BLOQUE and _rng.randf() < (.012 + borde * .03) * densidad:
				var e := _elige("suelto")
				if not e.is_empty():
					_planta(e, x + _rng.randf(), 0, y + _rng.randf(), _rng.randf() * TAU, _rng.randf_range(e.esc[0], e.esc[1]))
			if tot <= 0.0:
				continue
			var f := _fbm(ru, x * 2.3 + 60, y * 2.3)
			var p := mata * (smoothstep(.42, .7, f) * 1.5 + borde * .35) * (.35 if v == SUELO2 else 1.0)
			var h := 0.0
			while _rng.randf() < p:
				p -= .55
				var px := x + _rng.randf()
				var pz := y + _rng.randf()
				if v == BLOQUE:
					h = _cima(px, pz)
				var q := _rng.randf() * tot
				var cel := ""
				for t in tipos:
					q -= t[1]
					cel = t[0]
					if q <= 0:
						break
				_mata(px, h, pz, cel)


const CELDAS := ["roble", "otono", "sauce", "mangle", "hierba", "flores", "helecho", "hierba_seca", "matojo", "junco", "hierba_nevada", "hierba_muerta", "brasas", "hierba_eclipse", "palma", "trebol"]


func _mata(x: float, y: float, z: float, cel: String) -> void:
	var e := _rng.randf_range(.55, .95) * (1.5 if cel == "junco" else (.6 if cel in ["trebol", "flores"] else 1.0))
	var a := _rng.randf() * TAU
	var b := Basis(Vector3.UP, a).scaled(Vector3(e, e * _rng.randf_range(.75, 1.05), e))
	var k := Vector2i(int(x / CUBO), int(z / CUBO))
	if not _hierba.has(k):
		_hierba[k] = PackedFloat32Array()
	var i := CELDAS.find(cel)
	@warning_ignore("integer_division")
	_hierba[k].append_array(PackedFloat32Array([b.x.x, b.y.x, b.z.x, x, b.x.y, b.y.y, b.z.y, y, b.x.z, b.y.z, b.z.z, z, (i % 4) * .25, (i / 4) * .25, _rng.randf(), 0]))


static func _malla_hierba() -> ArrayMesh:
	var ar := []
	ar.resize(Mesh.ARRAY_MAX)
	ar[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-.5, 0, 0), Vector3(.5, 0, 0), Vector3(.5, 1, 0), Vector3(-.5, 1, 0)])
	ar[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.UP, Vector3.UP, Vector3.UP, Vector3.UP])
	ar[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(.02, .98), Vector2(.98, .98), Vector2(.98, .02), Vector2(.02, .02)])
	ar[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ar)
	return m


# ───────────────────────── luz fija ─────────────────────────
## Añade una luz al lienzo (también en partida: hogueras, altares…). Llamar a `refresca_luz` después.
func alumbra(x: float, z: float, col: Color, radio: float, fuerza := 1.0) -> void:
	var r := radio * 1.25
	for y in range(maxi(0, int(z - r)), mini(H, int(z + r) + 1)):
		for xx in range(maxi(0, int(x - r)), mini(W, int(x + r) + 1)):
			var d := Vector2(xx + .5 - x, y + .5 - z).length() / r
			if d < 1.0:
				var k := (1.0 - d * d)
				k = k * k * .62 * fuerza
				var q := _lienzo.get_pixel(xx, y)
				_lienzo.set_pixel(xx, y, Color(minf(1.0, q.r + col.r * k), minf(1.0, q.g + col.g * k), minf(1.0, q.b + col.b * k), q.a))


func refresca_luz() -> void:
	if _tex_luz:
		_tex_luz.update(_lienzo)


func _ilumina() -> void:
	_lienzo = Image.create_empty(W, H, false, Image.FORMAT_RGBA8)
	_control = Image.create_empty(W, H, false, Image.FORMAT_RGBA8)
	var ru := FastNoiseLite.new()
	ru.seed = sem + 9
	ru.frequency = .05
	ru.fractal_octaves = 3
	var inte: bool = tema.interior
	for y in H:
		for x in W:
			var i := y * W + x
			var v := _cl[i]
			var s := 1.0
			if v != BLOQUE:
				# los muros altos (al norte y al oeste) dan algo de sombra a su pie
				for q in [[-1, 0, .12], [0, -1, .12], [1, 0, .06], [0, 1, .06], [-1, -1, .07], [1, 1, .03]]:
					if _clase(x + q[0], y + q[1]) == BLOQUE:
						s -= q[2] * (1.5 if inte else 1.0)
			else:
				s = 1.0 - minf(_dist[i], 4) * (.05 if not inte else .0)
			_lienzo.set_pixel(x, y, Color(0, 0, 0, s))
			var m := _fbm(ru, x, y)
			var pu := 1.0 if v == PUENTE else 0.0
			_control.set_pixel(x, y, Color(1.0 if v == SUELO2 or v == ALTO else 0.0, 1.0 if v == CAMINO or v == PUENTE else 0.0, pu, m))
	# sombra de copas y riscos
	for p in _piezas:
		if not p.sombra or inte:
			continue
		var cj: AABB = p.malla.get_aabb()
		if cj.end.y < 1.6:
			continue
		var rr := (cj.size.x + cj.size.z) * .25
		for k in p.cubos:
			var b: PackedFloat32Array = p.cubos[k]
			for o in range(0, b.size(), 12):
				_sombrea(b[o + 3] + .35 * cj.end.y * .5, b[o + 11] + .16 * cj.end.y * .5, rr * 1.1, .16)
	for l in luces:
		alumbra(l[0], l[2], l[3], l[4], tema.get("lamp", 1.0))


func _sombrea(x: float, z: float, r: float, k: float) -> void:
	for y in range(maxi(0, int(z - r)), mini(H, int(z + r) + 1)):
		for xx in range(maxi(0, int(x - r)), mini(W, int(x + r) + 1)):
			var d := Vector2(xx + .5 - x, y + .5 - z).length() / r
			if d < 1.0:
				var q := _lienzo.get_pixel(xx, y)
				q.a = maxf(.45, q.a - k * (1.0 - d * d))
				_lienzo.set_pixel(xx, y, q)
