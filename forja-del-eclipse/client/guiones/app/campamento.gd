class_name Campamento
extends Node3D
## Lugar de reposo entre partidas: un claro de la región actual con hoguera, tenderete, fragua y el grupo alrededor.
## Los personajes se tocan para abrir su pantalla. Todo es local: aquí no se juega ninguna partida.

const LADO := 52
const CEN := Vector2(23, 23)
const ADEL := Vector2(-.70710678, -.70710678)   ## hacia donde mira la cámara
const DER := Vector2(.70710678, -.70710678)     ## a su derecha
const DIST := 10.4
const CABECEO := .098
## Sitio de cada miembro del grupo: [derecha, adelante, giro]
const SITIOS := [[2.55, -.15, -.5], [1.75, 2.1, -.15], [-3.0, .9, .6]]
## Los suelos claros, con la hoguera encima, piden menos sol que en las partidas.
const LUZ := {"montanas": .74, "congelado": .74, "desierto": .92}
const OFICIO := {"misiones": ["Encargos", "misiones"], "herrera": ["Forja", "inventario"], "mercader": ["Tienda", "tienda"]}

var region := "bosque"
var listo := false
var cam := Camera3D.new()
var gente: Array = []          ## [{n, alto, r, t, sub, c, cb, on}] lo que se puede tocar o lleva rótulo
var plaza: Plaza

var _terreno: Terreno
var _efx: Efectos
var _cielo := MeshInstance3D.new()
var _amb := WorldEnvironment.new()
var _yo: Figura
var _firma := ""
var _grupo := {}               ## uid → {fig, firma, sitio}
var _t := 0.0
var _giro := 0.0
var _giro_o := 0.0
var _vela := 0.0
var _arde := 1.0


func _ready() -> void:
	var h := Sesion.heroe()
	region = h.get("reg", "bosque")
	if not Datos.reg.has(region):
		region = "bosque"
	cam.fov = 32
	cam.near = .3
	cam.far = 120
	add_child(cam)
	cam.make_current()
	add_child(_amb)
	_efx = Efectos.new()
	_efx.calidad = Config.calidad()
	add_child(_efx)
	plaza = Plaza.new()
	plaza.camp = self
	add_child(plaza)
	Ui.cambia_pila.connect(_pila)
	Sesion.cambia.connect(_cuenta)
	Grupo.cambia.connect(_reune)
	Grupo.gesto.connect(_gesto)
	_mira(0.0)
	_pila()
	Sonido.musica("campamento", 1.8)
	Sonido.ambiente("campamento")
	_levanta()


func _exit_tree() -> void:
	if get_viewport():
		get_viewport().disable_3d = false
	RenderingServer.global_shader_parameter_set("foco_b_color", Color(0, 0, 0, 0))


## Con una pantalla opaca delante no se dibuja el mundo: ahorra batería.
func _pila() -> void:
	if not is_inside_tree():
		return
	var tapa := false
	var algo := false
	for x in Ui.pantallas.get_children():
		if x is Pantalla and x.visible and not x.is_queued_for_deletion():
			algo = true
			tapa = tapa or x.opaca
	get_viewport().disable_3d = tapa
	plaza.visible = not algo


# ───────────────────────── escenario ─────────────────────────
static func sitio(der: float, adel: float) -> Vector3:
	var p := CEN + DER * der + ADEL * adel
	return Vector3(p.x, 0, p.y)


## Claro ovalado con una salida al fondo, por donde se ve el horizonte.
func _celdas() -> PackedByteArray:
	var c := PackedByteArray()
	c.resize(LADO * LADO)
	var ru := FastNoiseLite.new()
	ru.seed = 40 + Datos.regiones.find(Datos.reg.get(region))
	ru.frequency = .11
	for y in LADO:
		for x in LADO:
			var p := Vector2(x + .5, y + .5) - CEN
			var a := p.dot(ADEL)
			var l := p.dot(DER)
			var v := Terreno.SUELO
			var k := Vector2(l / 11.5, a / (8.5 if a > 0 else 17.0)).length() + ru.get_noise_2d(x, y) * .22
			var eje := 1.2 + sin(a * .23) * 1.5
			var ancho := 3.4 + maxf(0.0, a - 5.0) * .34
			if k > 1.0 and (a < 2.0 or absf(l - eje) > ancho + ru.get_noise_2d(y * 2.0, x * 2.0) * 1.6):
				v = Terreno.BLOQUE
			elif a > 1.6 and absf(l - eje) < 1.15 + ru.get_noise_2d(x * 3.0, y * 3.0) * .5:
				v = Terreno.CAMINO
			elif Vector2(l, a * 1.25).length() < 2.7 + ru.get_noise_2d(x * 2.0 + 90, y * 2.0) * 1.4:
				v = Terreno.CAMINO
			elif ru.get_noise_2d(x * 1.3 + 40, y * 1.3 + 40) > .22:
				v = Terreno.SUELO2
			c[y * LADO + x] = v
	return c


func _levanta() -> void:
	var otros := []
	for k in ["congelado", "montanas", "forja"]:
		otros += Arte.rutas("mundo/" + k)
	for n in Datos.reg[region].npcs:
		otros += Arte.rutas("pnj/" + String(n.model))
	_terreno = Terreno.new()
	_terreno.densidad = [.45, .8, 1.0][Config.calidad()]
	add_child(_terreno)
	_terreno.monta({"w": LADO, "h": LADO, "tema": region, "tipo": "region", "sem": 7 + Datos.regiones.find(Datos.reg[region]), "ini": [CEN.x, CEN.y]}, _celdas())
	await _terreno.listo
	Arte.pide(otros, func() -> void:
		var tx := []
		for k in ["congelado", "montanas", "forja"]:
			if Arte.modelo("mundo/" + k):
				tx += Arte.rutas_tex(Arte.modelo("mundo/" + k))
		Arte.pide(tx, func() -> void:
			if is_instance_valid(self) and is_inside_tree():
				_puebla()))


func _pieza(con: String, nom: String, der: float, adel: float, giro := 0.0, esc := 1.0, y := 0.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var m := Arte.modelo("mundo/" + con)
	if m == null or not m.mallas.has(nom):
		return mi
	mi.mesh = m.mallas[nom]
	mi.material_override = Objeto.material(m)
	mi.position = sitio(der, adel) + Vector3(0, y, 0)
	mi.rotation.y = PI / 4 + giro
	mi.scale = Vector3.ONE * esc
	add_child(mi)
	return mi


func _puebla() -> void:
	var tm := _terreno.tema.duplicate()
	var luz: float = LUZ.get(region, 1.0)
	tm.sole = float(tm.sole) * luz
	tm.amb = [Color(tm.amb[0]) * luz, Color(tm.amb[1]) * luz]
	Clima.aplica(tm)
	var e := Clima.entorno(tm, DIST)
	e.fog_depth_begin = DIST + 7
	e.fog_depth_end = DIST + 27
	_amb.environment = e
	var sol := Clima.sol(tm)
	sol.shadow_enabled = Config.calidad() > 0
	add_child(sol)
	for n in Tiempo.del_tema(tm, Config.calidad()):
		add_child(n)
	_pon_cielo(tm)
	RenderingServer.global_shader_parameter_set("heroe", sitio(0, 0))
	# hoguera
	var f := Objeto.new()
	add_child(f)
	f.monta([1, "hoguera", sitio(.75, .1).x, sitio(.75, .1).z, 1, 1, "", 0.0, "", 1.0, 0], _efx, region, 0.0)
	_terreno.alumbra(f.position.x, f.position.z, Color(1, .62, .28), 8.5, 1.35 * luz)
	# fragua, tenderete y tienda de campaña
	_pieza("congelado", "tienda", 5.6, 5.0, -.5, 1.18)
	_pieza("forja", "yunque", 3.75, 2.2, .4, 1.1)
	_pieza("forja", "barril", 6.6, 2.6, 0, 1.05)
	_pieza("forja", "lingotes", 5.95, 1.5, .8, 1.2)
	_pieza("forja", "brasero", 6.9, 3.6, 0, .8)
	_pieza("montanas", "caja", -4.55, 1.95, .3, 1.15)
	_pieza("montanas", "caja", -5.35, 2.55, -.4, 1.15)
	_pieza("montanas", "caja", -4.75, 2.15, .9, .95, .84)
	_pieza("forja", "barril", -3.35, 2.65, 0, 1.0)
	_pieza("montanas", "caja", -6.4, 1.2, .1, 1.0)
	_terreno.alumbra(sitio(6.9, 3.6).x, sitio(6.9, 3.6).z, Color(1, .6, .25), 4.0, .9)
	_terreno.alumbra(sitio(-4.9, 2.2).x, sitio(-4.9, 2.2).z, Color(1, .7, .4), 4.0, .8)
	_terreno.refresca_luz()
	var co := Objeto.new()
	add_child(co)
	co.monta([2, "cofre", sitio(3.55, -.95).x, sitio(3.55, -.95).z, 0, 1, "", 0.0, "oro", 1.0, 0], _efx, region, 0.0)
	co.rotation.y = PI / 4 - .5
	gente.append({"n": co, "alto": .9, "r": .7, "t": "", "sub": "", "c": Ui.ORO, "cb": func() -> void: Ui.abre("tienda", {"ver": "cofres"}), "on": true})
	# gente de la región
	var lug := {"misiones": [-.75, 3.7, .12], "herrera": [4.55, 2.5, -.5], "mercader": [-3.95, 3.3, .5]}
	for n: Dictionary in Datos.reg[region].npcs:
		if not lug.has(n.role):
			continue
		var g := Figura.new()
		add_child(g)
		g.criatura("pnj/" + String(n.model))
		g.position = sitio(lug[n.role][0], lug[n.role][1])
		g.rotation.y = PI / 4 + float(lug[n.role][2])
		g.loco("idle", 0.0)
		var rol: String = n.role
		var id: String = n.id
		gente.append({"n": g, "alto": 1.9, "r": .55, "t": n.name, "sub": OFICIO[rol][0], "c": Color("#ffd98a"), "on": true, "cb": func() -> void:
			g.accion("g_saluda", .4, 1.4)
			Ui.abre("personaje", {"npc": id})})
	_yo = Figura.new()
	add_child(_yo)
	_yo.position = sitio(-1.55, -1.0)
	_yo.rotation.y = PI / 4 + .22
	gente.append({"n": _yo, "alto": 1.9, "r": .6, "t": "", "sub": "", "c": Color.WHITE, "on": true, "yo": true, "cb": func() -> void: Ui.abre("heroe")})
	_viste()
	_reune()
	_llamas()
	listo = true


## Llamas de los faroles y braseros de la región.
func _llamas() -> void:
	var l: Array = _terreno.fuegos.duplicate()
	l.append([sitio(6.9, 3.6) + Vector3(0, 1.28, 0), Color(1, .62, .25), .55])
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = QuadMesh.new()
	mm.instance_count = l.size()
	for i in l.size():
		mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * float(l[i][2])), l[i][0]))
		mm.set_instance_color(i, l[i][1])
		mm.set_instance_custom_data(i, Color(fmod(i * .618, 1.0), 0, 0, 0))
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	var s := ShaderMaterial.new()
	s.shader = preload("res://sombreadores/llama.gdshader")
	n.material_override = s
	n.custom_aabb = AABB(Vector3(-20, -5, -20), Vector3(LADO + 40, 30, LADO + 40))
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)


func _pon_cielo(tm: Dictionary) -> void:
	var m := SphereMesh.new()
	m.radius = 70
	m.height = 140
	m.radial_segments = 32
	m.rings = 16
	_cielo.mesh = m
	_cielo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var s := ShaderMaterial.new()
	s.shader = preload("res://sombreadores/cielo.gdshader")
	var lk: Dictionary = Datos.reg[region].look
	var ci: Array = lk.sky
	var no: float = {"bosque": .5, "muertos": .8, "eclipse": 1.0, "pantanos": .3, "dragon": .35, "congelado": .15}.get(region, .1)
	s.set_shader_parameter("alto_c", Color(ci[0]).darkened(.35))
	s.set_shader_parameter("medio_c", Color(ci[1]).darkened(.22))
	s.set_shader_parameter("bajo_c", Color(tm.niebla))
	s.set_shader_parameter("corona", Color(lk.sun).lerp(Color(1, .58, .22), .55) if region != "eclipse" else Color(1, .70, .34))
	s.set_shader_parameter("noche", no)
	s.set_shader_parameter("capas", 3 if Config.calidad() > 0 else 2)
	_cielo.material_override = s
	add_child(_cielo)


# ───────────────────────── héroe y grupo ─────────────────────────
func _viste() -> void:
	var h := Sesion.heroe()
	if h.is_empty() or _yo == null:
		return
	var a := Aspecto.de_heroe(h, Sesion.equipo())
	var f := var_to_str(a)
	if f == _firma:
		return
	_firma = f
	Aspecto.viste(_yo, a)


func _cuenta(que: Dictionary) -> void:
	if que.has("it") or que.has("ch"):
		_viste()
	if String(Sesion.heroe().get("reg", region)) != region:
		cambia_region.emit()


signal cambia_region


func _reune() -> void:
	if not listo and _yo == null:
		return
	var quedan := {}
	var i := 0
	for m in Grupo.ms:
		if m.u == Red.uid:
			continue
		if i >= SITIOS.size():
			break
		quedan[m.u] = 1
		var a := Aspecto.jugador(m.get("look", {}) if m.get("look") is Dictionary else {"c": m.c})
		var fir := var_to_str(a)
		var g: Dictionary = _grupo.get(m.u, {})
		if g.is_empty():
			var f := Figura.new()
			add_child(f)
			g = {"fig": f, "firma": ""}
			_grupo[m.u] = g
			var u: String = m.u
			g.ficha = {"n": f, "alto": 1.95, "r": .55, "t": m.n, "sub": "", "c": Color("#9fd0ff"), "on": true, "cb": func() -> void: Ui.abre("perfil", {"u": u})}
			gente.append(g.ficha)
		var s: Array = SITIOS[i]
		g.fig.position = sitio(s[0], s[1])
		g.fig.rotation.y = PI / 4 + float(s[2])
		if g.firma != fir:
			g.firma = fir
			Aspecto.viste(g.fig, a)
		g.ficha.t = m.n
		g.ficha.sub = "Desconectado" if not m.get("con", true) else ("Listo" if m.get("ok", false) else "")
		g.ficha.c = Color("#8a90a0") if not m.get("con", true) else (Color("#9dff8a") if m.get("ok", false) else Color("#9fd0ff"))
		i += 1
	for u in _grupo.keys():
		if not quedan.has(u):
			gente.erase(_grupo[u].ficha)
			_grupo[u].fig.queue_free()
			_grupo.erase(u)


func _gesto(uid: String, i: int) -> void:
	var f: Figura = _yo if uid == Red.uid else (_grupo[uid].fig if _grupo.has(uid) else null)
	if f and f.montada and i >= 0 and i < Partida.GESTOS.size():
		var g: Array = Partida.GESTOS[i]
		f.accion(g[0], .4, float(g[1]) - .4)


# ───────────────────────── cámara y toques ─────────────────────────
func _mira(d: float) -> void:
	_t += d
	_giro = lerpf(_giro, _giro_o, 1.0 - exp(-d * 7.0)) if d > 0 else _giro_o
	var a := _giro + sin(_t * .16) * .014
	var o := sitio(.35, .4) + Vector3(0, 1.28, 0)
	var di := maxf(DIST, DIST * 1.55 / maxf(1.0, get_viewport().get_visible_rect().size.aspect()))
	var v := Vector3(.70710678, 0, .70710678).rotated(Vector3.UP, a) * cos(CABECEO) + Vector3(0, sin(CABECEO) + sin(_t * .21) * .004, 0)
	cam.look_at_from_position(o + v * di, o)
	_cielo.position = cam.position


func gira(dx: float) -> void:
	_giro_o = clampf(_giro_o - dx * .0016, -.30, .30)


func suelta() -> void:
	_giro_o = 0.0


## Quién está bajo el dedo.
func en(p: Vector2) -> Dictionary:
	var mejor := {}
	var md := INF
	for g in gente:
		if not is_instance_valid(g.n) or cam.is_position_behind(g.n.global_position):
			continue
		var a := cam.unproject_position(g.n.global_position)
		var b := cam.unproject_position(g.n.global_position + Vector3(0, g.alto, 0))
		var an := absf(a.y - b.y) / float(g.alto) * float(g.r)
		var q := Rect2(a.x - an, b.y, an * 2, a.y - b.y).grow(8)
		if q.has_point(p):
			var d: float = cam.global_position.distance_to(g.n.global_position)
			if d < md:
				md = d
				mejor = g
	return mejor


func _process(d: float) -> void:
	_mira(d)
	if not listo:
		return
	# la hoguera titila
	_vela -= d
	if _vela <= 0:
		_vela = randf_range(.05, .13)
		_arde = randf_range(.72, 1.0)
	var c := Color(1, .56, .22, .34 * _arde)
	var p := sitio(.75, .1)
	RenderingServer.global_shader_parameter_set("foco_b", Vector4(p.x, 1.0, p.z, 6.4 + _arde * .8))
	RenderingServer.global_shader_parameter_set("foco_b_color", c)
