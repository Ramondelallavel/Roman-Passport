class_name Partida
extends Node3D
## Una partida en curso. Recibe lo que ocurre en el servidor, lo representa y le envía los controles del jugador.
## El servidor decide siempre; aquí se predice lo propio y se interpola lo ajeno.

signal termina(motivo: String)          ## fin · sale · error · perdida

const VERBO := {"npc": "Hablar", "mazmorra": "Entrar", "arena": "Entrar", "altar": "Invocar", "mundial": "Desafiar", "cofre": "Abrir", "santuario": "Rezar", "nodo": "Recolectar", "suceso": "Participar", "secreto": "Examinar", "portal": "Cruzar", "hoguera": "Descansar", "jaula": "Liberar", "oro": "Recoger", "llave": "Recoger", "muro": "Romper", "valvula": "Girar", "astro": "Girar", "palanca": "Accionar", "respiradero": "Cerrar", "vela": "Apagar", "brasero": "Encender", "lampara": "Encender", "escalera": "Descender", "salida": "Salir"}
const OFICIO := {"misiones": "Encargos", "herrera": "Forja", "mercader": "Tienda"}
## Gestos: [animación, segundos, se repite]
const GESTOS := [["g_saluda", 2.0, false], ["g_reverencia", 2.4, false], ["g_victoria", 2.4, false], ["g_baile", 6.0, true], ["g_baile2", 6.0, true], ["g_aplaude", 2.6, true], ["g_burla", 2.4, false], ["g_si", 1.6, false], ["g_no", 1.6, false], ["g_sienta", 9.0, true], ["g_reza", 4.0, true], ["g_ayuda", 2.4, false]]
const FORMA := {"circle": 0, "arc": 1, "line": 2, "ring": 3, "cross": 4, "wall": 5}
const CAMARA := 13.0

var destino := {}
var run := ""
var mapa := {}
var yo := 0
var equipo := 0
var id_clase := "caballero"
var color_clase := Color.WHITE
var elem_arma := -1

var unidades := {}                      ## uid → Unidad
var objetos := {}                       ## id → Objeto
var puertas: Array = []
var jefes := {}                         ## uid → {def, fase, nf, nom, eng}
var salas := {}                         ## sala → 1 en combate, 2 limpia
var u_yo: Unidad
var canal := 0.0                        ## progreso de la interacción
var _canal_t := 0                       ## cuándo llegó ese progreso
var caido := false
var caido_t := 0.0
var acabada := false
var sin_pociones := false
var quieto := false
var objetivo: Unidad:
	get:
		return ac.objetivo if ac else null

var plano: Plano
var ctl := ControlHeroe.new()
var efx: Efectos
var mec: Mecanicas
var vue: Vuelos
var ac: Acciones
var cam: CamaraPartida
var terreno: Terreno
var capa: Node3D                        ## zonas y demás cosas del suelo
var hud: Hud
var mando: Mando
var rot: Rotulos
var carga: Carga

var _capa_u: Node3D
var _amb: WorldEnvironment
var _sol: DirectionalLight3D
var _aire: Array[Tiempo] = []
var _fuego: MultiMeshInstance3D
var _agua: MeshInstance3D
var _agua_v := -.6
var _agua_o := -.6
var _anillo: MeshInstance3D
var _sombras := MultiMeshInstance3D.new()
var _ev := {}
var _gen := 0
var _monta := true                      ## el mapa se está preparando: los instantáneos esperan en la cola
var _cola: Array = []
var _hay_reloj := false
var _desf := 0.0                        ## reloj del servidor − reloj local
var _jit := 0.0
var _retraso := .15
var _ts := 0.0                          ## instante (servidor) del paquete que se está leyendo
var _tick_ult := 0
var _sal: Array = []                    ## controles por enviar
var _activo_t := 0.0
var _enf := Vector2(-999, -999)
var _uso_t := 0.0
var _marcas := {}
var _marca_obj: MeshInstance3D
var _obj_t := -9.0
var _mira: Array = []
var _golpe_t := -9.0
var _peligro_t := -9.0
var _observa: Unidad
var _musica := ""
var _saliendo := false


func _ready() -> void:
	capa = Node3D.new()
	add_child(capa)
	_capa_u = Node3D.new()
	add_child(_capa_u)
	efx = Efectos.new()
	efx.calidad = Config.calidad()
	efx.altura = altura
	efx.tiembla.connect(func(k: float) -> void: cam.sacude(k))
	add_child(efx)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = PlaneMesh.new()
	mm.mesh.size = Vector2.ONE
	mm.instance_count = 80
	mm.visible_instance_count = 0
	_sombras.multimesh = mm
	_sombras.material_override = ShaderMaterial.new()
	_sombras.material_override.shader = preload("res://sombreadores/sombra.gdshader")
	_sombras.material_override.render_priority = -2
	_sombras.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_sombras.custom_aabb = AABB(Vector3(-500, -50, -500), Vector3(1000, 100, 1000))
	add_child(_sombras)
	mec = Mecanicas.new()
	mec.efx = efx
	mec.unidades = unidades
	add_child(mec)
	cam = CamaraPartida.new()
	cam.dist = CAMARA
	cam.dist_obj = CAMARA
	add_child(cam)
	cam.make_current()
	_amb = WorldEnvironment.new()
	add_child(_amb)
	vue = Vuelos.new(self)
	ac = Acciones.new(self)
	hud = Hud.new()
	hud.partida = self
	add_child(hud)
	mando = hud.mando
	rot = hud.rot
	rot.cam = cam
	mando.pide.connect(func(s: int, dir: Variant, dist: float) -> void: ac.pide(s, dir, dist))
	carga = Carga.new()
	add_child(carga)
	for k in ["s", "x", "a", "c", "t", "T", "f", "m", "d", "h", "+", "-", "Q", "k", "rv", "LT", "P!", "PD", "S", "W", "hv", "ht", "tw", "B", "p", "P", "PR", "z", "Z", "tr", "TR", "b", "bd", "B-", "C", "R", "D", "sh", "hab", "gn", "cd", "no", "ch", "po", "o", "ob", "ob-", "ban", "am", "dr", "tp", "fin", "don", "sala", "clr", "mar", "pt", "cof", "ui", "msg", "M", "Mu", "Mx", "bt", "xp", "nv", "em", "mk", "tx", "ci", "gp"]:
		_ev[k] = Callable(self, "_ev_" + {"+": "mas", "-": "menos", "P!": "para", "B-": "bfin", "ob-": "obq", "T": "Tq", "P": "Pq", "Z": "Zq", "M": "Mp", "Mu": "Mc", "Mx": "Mq", "R": "Rv", "D": "Dw", "C": "Cd", "Q": "Qg", "S": "Sp", "W": "Wa", "B": "Bo", "TR": "TRq", "PR": "PRv", "LT": "LTe", "PD": "PDo"}.get(k, k))
	Config.cambio.connect(_ajusta)
	Ui.cambia_pila.connect(_pila)
	Sesion.cambia.connect(_cuenta)
	_ajusta("")
	set_process(false)


func _exit_tree() -> void:
	Config.ritmo.para()
	if get_viewport():
		get_viewport().disable_3d = false


func _ajusta(k: String) -> void:
	cam.fuerza_temblor = 1.0 if Config.v("temblor") else 0.0
	if k == "" or k == "calidad":
		efx.calidad = Config.calidad()


func _cuenta(_que: Dictionary) -> void:
	_marcas.clear()


func _pila() -> void:
	if not is_inside_tree():
		return
	var tapa := false
	for x in Ui.pantallas.get_children():
		if x is Pantalla and x.opaca and x.visible and not x.is_queued_for_deletion():
			tapa = true
	get_viewport().disable_3d = tapa
	if Ui.tapado():
		mando.suelta_todo()


# ───────────────────────── entrada, cortes y salida ─────────────────────────
## Une al jugador a la partida `e` = {run, modo, ref, dif}.
func entra(e: Dictionary) -> void:
	destino = e
	run = e.run
	Red.en_partida = run
	Ui.cierra_todo()
	carga.muestra(e)
	Red.dato.connect(_dato)
	Red.vuelta.connect(_vuelta)
	Red.estado_cambia.connect(_red)
	set_process(true)
	var x := await Red.une(run)
	if not x.ok and not acabada:
		if not Red.vivo():
			return  # se reintenta al recuperar la conexión
		Ui.aviso(x.e, "error")
		_cierra("error")


func _red(e: int) -> void:
	if e == Red.CAIDA:
		mando.suelta_todo()
		_sal.clear()
		hud.corte(true)
	elif e == Red.APAGADA:
		_cierra("error")


## La conexión ha vuelto y la cuenta está al día: el servidor guarda nuestro sitio.
func _vuelta() -> void:
	if acabada:
		hud.corte(false)
		return
	var q: Variant = Sesion.partida
	if not q is Dictionary or q.get("run", "") != run:
		Ui.aviso("La partida terminó mientras no tenías conexión", "aviso")
		_cierra("perdida")
		return
	var x := await Red.une(run)
	if not x.ok:
		if Red.vivo():
			Ui.aviso(x.e, "error")
			_cierra("perdida")
		return
	hud.corte(false)


func _cierra(motivo: String) -> void:
	if _saliendo:
		return
	_saliendo = true
	acabada = true
	Red.en_partida = ""
	for s in [[Red.dato, _dato], [Red.vuelta, _vuelta], [Red.estado_cambia, _red]]:
		if s[0].is_connected(s[1]):
			s[0].disconnect(s[1])
	Sesion.partida = null
	termina.emit(motivo)


## Abandona la partida por decisión del jugador. Quien se retira de una arena o de la Fosa ve la marca que se lleva.
func sal() -> void:
	if _saliendo:
		return
	Ui.ocupa(1)
	var x := await Red.llama("salir")
	Ui.ocupa(-1)
	if x.ok and x.r is Dictionary:
		var fin: Variant = x.r.get("fin")
		x.r.erase("fin")
		Sesion.pon(x.r)
		if fin is Dictionary and not _saliendo:
			_final(fin, .1)
			return
	elif not x.ok and Red.vivo():
		Ui.aviso(x.e, "error")
		return
	_cierra("sale")


func ordena(d: Dictionary) -> void:
	Red.ordena(run, d)


func gesto(i: int) -> void:
	ordena({"k": "gesto", "a": i})


func di(t: String) -> void:
	ordena({"k": "chat", "t": t.left(140)})


# ───────────────────────── mensajes ─────────────────────────
func _dato(r: String, op: int, b: PackedByteArray) -> void:
	if r != run:
		return
	match op:
		Red.OP_MAPA:
			var m: Variant = JSON.parse_string(b.get_string_from_utf8())
			if m is Dictionary:
				_mapa(m)
		Red.OP_TICK:
			if _monta:
				_cola.append([efx.reloj, b])
				if _cola.size() > 300:  # diez instantáneas por segundo: medio minuto de espera
					_cola.remove_at(1)
			else:
				_tick(b, efx.reloj, false)
		Red.OP_DATOS:
			var j: Variant = JSON.parse_string(b.get_string_from_utf8())
			if j is Dictionary:
				if j.has("xp") and not j.has("v"):
					hud.pon_xp(int(j.xp[0]), float(j.xp[1]))
				else:
					if j.get("gan") is Dictionary:
						j.gan.partida = true  # ya se ha visto caer: no se vuelve a anunciar
					Sesion.aplica(j)
		Red.OP_FIN:
			var j: Variant = JSON.parse_string(b.get_string_from_utf8())
			if j is Dictionary:
				_final(j)
		Red.OP_AVISO:
			var j: Variant = JSON.parse_string(b.get_string_from_utf8())
			if j is Dictionary:
				_aviso(j)


func _aviso(j: Dictionary) -> void:
	match j.get("k", ""):
		"guardado":
			hud.guardado()
		"afk":
			Ui.aviso(j.get("t", "Has salido por inactividad"), "aviso")
			await Sesion.recarga()
			_cierra("sale")
		_:
			if j.get("t", "") != "":
				Ui.aviso(j.t, "aviso")
				Sonido.toca("aviso")


func _final(f: Dictionary, espera := 1.6) -> void:
	acabada = true
	Red.en_partida = ""
	Sesion.partida = null
	mando.suelta_todo()
	carga.fuera()
	await get_tree().create_timer(espera if u_yo else .1).timeout
	if _saliendo:
		return
	Ui.cierra_todo()
	var p := Ui.abre("resultado", {"fin": f, "destino": destino})
	if p:
		await p.tree_exited
	_cierra("fin")


# ───────────────────────── mapa ─────────────────────────
func _mapa(m: Dictionary) -> void:
	_gen += 1
	var g := _gen
	var igual: bool = terreno != null and terreno.preparado and mapa.get("c") == m.c and mapa.get("tema") == m.tema and mapa.get("w") == m.w
	mapa = m
	for k in ["salas", "puertas", "poi", "afijos"]:  # el servidor no envía lo que está vacío
		if not m.get(k) is Array:
			m[k] = []
	for q: Dictionary in m.poi:
		q.merge({"id": "", "n": "", "r": 0.0, "l": 0, "i": 0})
	yo = int(m.yo)
	mec.yo = yo
	_cola.clear()
	_monta = true
	_vacia()
	var celdas := Terreno.descifra(m)
	plano = Plano.new(m, celdas)
	ctl.plano = plano
	ctl.coloca(Vector2(m.ini[0], m.ini[1]))
	var ack := int(m.get("ack", 0))
	if ctl.seq == 0 or ControlHeroe._menor_igual(ctl.seq, ack):
		ctl.seq = ack
	sin_pociones = m.get("pvp", false)
	if not igual:
		carga.muestra(destino, m)
		if terreno:
			terreno.queue_free()
		terreno = Terreno.new()
		terreno.densidad = [.45, .8, 1.0][Config.calidad()]
		add_child(terreno)
		move_child(terreno, 0)
		terreno.monta(m, celdas)
		await terreno.listo
		if g != _gen or not is_inside_tree() or _saliendo:
			return
		_ambienta()
	for d in m.get("puertas", []) if m.get("puertas") is Array else []:
		var pu := Objeto.Puerta.new()
		add_child(pu)
		pu.monta(d, m.tema, efx)
		puertas.append(pu)
	hud.mapa_nuevo(m, celdas)
	ordena({"k": "listo"})
	_monta = false
	var l := _cola
	_cola = []
	for x in l:
		_tick(x[1], x[0], efx.reloj - x[0] > 1.0)
	_pon_musica()
	_pon_ambiente()
	_abre_telon(g)


## Quita la pantalla de carga cuando el héroe ya está vestido.
func _abre_telon(g: int) -> void:
	var t := 0.0
	while g == _gen and t < 8.0 and (u_yo == null or not is_instance_valid(u_yo) or not u_yo.fig.montada):
		await get_tree().process_frame
		t += get_process_delta_time()
	if g == _gen and is_inside_tree() and Efectos.frio() and u_yo and is_instance_valid(u_yo):
		var n := efx.templa(cam.global_position - cam.global_transform.basis.z * cam.dist)
		for i in 4:
			await get_tree().process_frame
		if is_instance_valid(n):
			efx.suelta_hijos(n)
			n.queue_free()
	if g == _gen and is_inside_tree():
		carga.fuera()
		Config.ritmo.arranca()


func _vacia() -> void:
	Config.ritmo.para()
	ac.limpia()
	vue.limpia()
	mec.limpia()
	efx.limpia()
	rot.limpia()
	for u: Variant in unidades.values():
		if is_instance_valid(u):
			u.queue_free()
	unidades.clear()
	for o: Objeto in objetos.values():
		o.queue_free()
	objetos.clear()
	for p in puertas:
		p.queue_free()
	puertas.clear()
	jefes.clear()
	salas.clear()
	u_yo = null
	_observa = null
	caido = false
	canal = 0.0
	quieto = false
	_hay_reloj = false
	_sal.clear()
	_enf = Vector2(-999, -999)
	_borra_marcas()
	_agua_o = -.6
	hud.limpia()


## Retira los indicadores permanentes del suelo.
func _borra_marcas() -> void:
	for n: Variant in _mira + [_marca_obj, _anillo]:
		if n != null and is_instance_valid(n):
			efx.quita(n)
	_mira.clear()
	_marca_obj = null
	_anillo = null


func _ambienta() -> void:
	Clima.aplica(terreno.tema)
	_amb.environment = Clima.entorno(terreno.tema, cam.dist)
	if _sol:
		_sol.queue_free()
	_sol = Clima.sol(terreno.tema)
	_sol.shadow_enabled = Config.calidad() > 0
	add_child(_sol)
	for n in _aire:
		n.queue_free()
	_aire = Tiempo.del_tema(terreno.tema, Config.calidad())
	for n in _aire:
		add_child(n)
	if _fuego:
		_fuego.queue_free()
		_fuego = null
	if not terreno.fuegos.is_empty():
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.use_custom_data = true
		mm.mesh = QuadMesh.new()
		mm.instance_count = terreno.fuegos.size()
		for i in terreno.fuegos.size():
			var f: Array = terreno.fuegos[i]
			mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * float(f[2])), f[0]))
			mm.set_instance_color(i, f[1])
			mm.set_instance_custom_data(i, Color(fmod(i * .618, 1.0), 0, 0, 0))
		_fuego = MultiMeshInstance3D.new()
		_fuego.multimesh = mm
		var s := ShaderMaterial.new()
		s.shader = preload("res://sombreadores/llama.gdshader")
		_fuego.material_override = s
		_fuego.custom_aabb = AABB(Vector3(-20, -5, -20), Vector3(terreno.W + 40, 30, terreno.H + 40))
		_fuego.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_fuego)


func _pon_musica() -> void:
	var info: Array = mapa.info if mapa.get("info") is Array else []
	var clave := "bosque"
	match String(info[0]) if not info.is_empty() else "":
		"region":
			clave = info[1]
		"mazmorra":
			clave = "mazmorra"
		"arena", "fosa":
			clave = info[0]
		"jefe":
			clave = "tension"
		"jcj":
			clave = "coliseo"
	for id in jefes:
		if jefes[id].eng:
			clave = _musica_jefe(jefes[id].def)
	if clave != _musica:
		_musica = clave
		Sonido.musica(clave, 1.6)


## Lo que se oye de fondo en cada lugar.
const AMBIENTES := {"volcan": "dragon", "forja": "dragon", "cielo": "eclipse", "observatorio": "eclipse", "cueva_pantano": "pantanos", "templo_agua": "pantanos", "palacio": "congelado", "cueva_hielo": "congelado", "cripta_hielo": "congelado"}
## Suelo que pisa el héroe: [general, camino].
const PASOS := {"bosque": ["hierba", "arena"], "montanas": ["piedra", "piedra"], "desierto": ["arena", "piedra"], "pantanos": ["hierba", "madera"], "congelado": ["nieve", "nieve"], "muertos": ["hierba", "piedra"],
	"cueva_arena": ["arena", "arena"], "cueva_hielo": ["nieve", "piedra"], "cueva_bosque": ["hierba", "piedra"], "cueva_pantano": ["agua", "piedra"], "mansion": ["madera", "madera"], "casa_bruja": ["madera", "madera"], "biblioteca": ["madera", "piedra"]}
var _paso_p := Vector2.ZERO
var _paso_d := 0.0


func _pon_ambiente() -> void:
	var info: Array = mapa.info if mapa.get("info") is Array else []
	var tipo := String(info[0]) if not info.is_empty() else ""
	var tema := String(mapa.get("tema", ""))
	Sonido.ambiente(tema if tipo == "region" else ("coliseo" if tipo in ["arena", "jcj"] else String(AMBIENTES.get(tema, "mazmorra"))))


func _pasos() -> void:
	var p: Vector2 = ctl.pos()
	var d := p.distance_to(_paso_p)
	_paso_p = p
	if d > 1.5 or not ctl.mueve or u_yo._alza > .1 or caido or u_yo.muerto:
		return
	_paso_d += d
	if _paso_d < 1.35:
		return
	_paso_d = 0.0
	var s: Array = PASOS.get(String(mapa.get("tema", "")), ["piedra", "piedra"])
	var c := plano.celda(int(p.x), int(p.y))
	Sonido.toca("paso_" + ("agua" if _agua_v > -.2 else "madera" if c == Plano.PUENTE else String(s[1 if c == Plano.CAMINO else 0])), .75, randf_range(.95, 1.05), .16)


func _musica_jefe(def: String) -> String:
	return Datos.jefes.get(def, {}).get("music", "jefe_region")


# ───────────────────────── instantáneas ─────────────────────────
func _tick(b: PackedByteArray, lleg: float, viejo: bool) -> void:
	if b.size() < 39 or b[0] != 1:
		return
	var tick := b.decode_u32(1)
	_tick_ult = tick
	_ts = tick * .05
	if not viejo:
		_sincroniza(_ts - lleg)
	elif not _hay_reloj:
		_desf = _ts - lleg
	var ack := b.decode_u16(5)
	var sx := b.decode_float(7)
	var sy := b.decode_float(11)
	var vel := b.decode_u16(16) / 1000.0
	var vida := float(b.decode_u32(18))
	var vmax := float(b.decode_u32(22))
	var esc := b.decode_u16(26) / 1000.0
	var res := b.decode_u16(28) / 10.0
	var resm := b.decode_u16(30) / 10.0
	var st := b[32]
	var mvm := b[33] / 100.0
	var lock := b.decode_u16(34) / 1000.0
	var arr := Vector2(b.decode_s8(36), b.decode_s8(37)) / 16.0
	var n := b[38]
	var o := 39
	var l := []
	for i in n:
		var x := [b.decode_u16(o), Vector2(b.decode_u16(o + 2), b.decode_u16(o + 4)) / 256.0, b[o + 6] / 256.0 * TAU, b[o + 7], -1.0, -1.0, -1.0]
		o += 8
		if x[3] & 2:
			x[4] = b.decode_u16(o) / 65535.0
			o += 2
		if x[3] & 4:
			x[5] = b[o] / 255.0
			o += 1
		if x[3] & 8:
			x[6] = b[o] / 255.0
			o += 1
		l.append(x)
	if o < b.size():
		var ev: Variant = JSON.parse_string(b.slice(o).get_string_from_utf8())
		if ev is Array:
			_sucesos(ev, viejo)
	# el héroe propio
	if u_yo:
		u_yo.hp = vida
		u_yo.hpmax = maxf(1.0, vmax)
		u_yo.escudo = esc
		u_yo.srv = Vector2(sx, sy)
	ac.pon_recurso(res, resm, ack)
	quieto = st & ControlHeroe.QUIETO
	ctl.corrige(ack, sx, sy, {"st": st, "vel": vel, "arr": arr, "mv": mvm, "lock": lock})
	for x in l:
		var u: Unidad = unidades.get(x[0])
		if u == null:
			continue
		if x[4] >= 0.0:
			if not u.muerto:
				u.hp = x[4] * u.hpmax
		if x[5] >= 0.0:
			u.escudo = x[5]
		if x[6] >= 0.0:
			u.quiebre = x[6]
		if u != u_yo:
			u.muestra(_ts, x[1], x[2], x[3] & 1, .1)
	hud.sucio = true


## Ajusta el reloj del servidor con el paquete más puntual y mide la irregularidad de la red.
func _sincroniza(d: float) -> void:
	if not _hay_reloj or absf(d - _desf) > 1.0:
		_hay_reloj = true
		_desf = d
		_jit = .02
		_retraso = .15
		return
	_desf = lerpf(_desf, d, .25 if d > _desf else .02)
	_jit = maxf(_jit * .985, _desf - d)


## Primero las apariciones: el resto de sucesos del paquete puede referirse a ellas.
func _sucesos(l: Array, viejo: bool) -> void:
	for e in l:
		if e is Array and not e.is_empty() and e[0] == "s":
			_ev_s(e.slice(1), viejo)
	for e in l:
		if not e is Array or e.is_empty() or e[0] == "s":
			continue
		var f: Variant = _ev.get(e[0])
		if f:
			f.call(e.slice(1), viejo)


func u(a: Variant) -> Unidad:
	return unidades.get(int(a))


func ahora_srv() -> float:
	return efx.reloj + _desf


# ───────────────────────── cada fotograma ─────────────────────────
func _process(d: float) -> void:
	if terreno == null or not terreno.preparado or _monta:
		return
	var t := efx.reloj
	_retraso = move_toward(_retraso, clampf(.11 + 1.1 * _jit, .13, .32), d * .06)
	if u_yo and Red.estado == Red.EN_LINEA and not acabada:
		var mv := mando.mv if puede_mandar() else Vector2.ZERO
		if mv == Vector2.ZERO:
			mv = ac.acerca()
		_manda(ctl.avanza(d, mv, ac.control), t)
	_hay_enemigos()
	var ts := t + _desf
	for x: Unidad in unidades.values():
		var h := altura(x.position.x, x.position.z)
		if x == u_yo:
			x.actualiza(d, ts, [ctl.pos(), ctl.dir, ctl.mueve], h)
		else:
			x.actualiza(d, ts - _retraso, null, h)
	_pinta_sombras()
	_camara(d, t)
	if u_yo and not acabada:
		_pasos()
	vue.avanza(d)
	_punto_de_mira()
	if _agua_v != _agua_o or _agua_v > -.55:
		_marea(d)
	_uso_t -= d
	if _uso_t <= 0.0:
		_uso_t = .12
		_busca_uso()


## Sombra bajo cada cuerpo y aro de color bajo el grupo, los rivales y los campeones.
func _pinta_sombras() -> void:
	var mm := _sombras.multimesh
	var n := 0
	var fz := .62 if Config.calidad() == 0 else .36
	for x: Unidad in unidades.values():
		if n >= mm.instance_count or not x.visible or x.muerto or x.oculto or x.fig == null or not x.fig.visible:
			continue
		var sube := maxf(0.0, x._alza + x.fig.vuelo)
		var r := x.radio * (2.9 + minf(sube, 3.0) * .5) * (1.0 if x.tipo != Unidad.JUGADOR else 1.25)
		var aro := 0.0
		var c := Color.WHITE
		if x.tipo == Unidad.JUGADOR:
			aro = .85
			c = Color("#ff5a48") if x.enemigo_de(equipo) else (Color("#5ad2ff") if x == u_yo else Color("#66e07a"))
			if x == u_yo:
				aro = .5
			if x.caido or x.ausente:
				aro *= .4
		elif x.campeon or not x.elites.is_empty():
			aro = .9
			c = Color("#ffbe4a") if x.elites.is_empty() else Color(Datos.elites.get(x.elites[0], {}).get("color", "#ffbe4a"))
		var p := x.position
		mm.set_instance_transform(n, Transform3D(Basis.from_scale(Vector3(r, 1, r)), Vector3(p.x, p.y - x._alza + .035, p.z)))
		mm.set_instance_color(n, c)
		mm.set_instance_custom_data(n, Color(fz / (1.0 + sube * .5), aro, 0, 0))
		n += 1
	mm.visible_instance_count = n


## Un mensaje por control al moverse o actuar; en reposo se agrupan para gastar menos datos y batería.
func _manda(l: Array, t: float) -> void:
	var ya := false
	for i in l:
		_sal.append(i)
		if i[1] != 0.0 or i[2] != 0.0 or i[3] != 255:
			_activo_t = t
			ya = true
	if _sal.is_empty():
		return
	var q := t - _activo_t
	if ya or _sal.size() >= (2 if q < 1.0 else 4):
		Red.envia(run, Red.OP_INPUT, ctl.codifica(_sal.slice(-12)))
		_sal.clear()


func _hay_enemigos() -> void:
	if u_yo == null:
		return
	var p := u_yo.srv
	var cerca := false
	for x: Unidad in unidades.values():
		if not x.muerto and not x.oculto and x.enemigo_de(equipo) and x.srv.distance_squared_to(p) < 196.0:
			cerca = true
			break
	for x: Unidad in unidades.values():
		if x.tipo == Unidad.JUGADOR:
			x.enemigo_cerca = cerca


func _camara(d: float, t: float) -> void:
	var q: Vector3 = cam.foco
	if u_yo:
		q = u_yo.position - Vector3(0, u_yo._alza, 0)
		_observa = null
		if (caido or u_yo.muerto) and t - caido_t > 3.0:
			for x: Unidad in unidades.values():
				if x.tipo == Unidad.JUGADOR and x != u_yo and not x.caido and not x.muerto and not x.enemigo_de(equipo):
					_observa = x
					q = x.position
					break
	var lejos := CAMARA
	cam.sesgo_obj = Vector3.ZERO
	for id in jefes:
		var j: Unidad = unidades.get(id)
		if j and jefes[id].eng and not j.muerto:
			var k := clampf(13.5 + j.radio * 1.7, 14.0, 19.5)
			if k > lejos and not j.oculto and j.position.distance_to(q) < 20.0:
				cam.sesgo_obj = Vector3(j.position.x - q.x, 0, j.position.z - q.z).limit_length(11.0) * .4
				# los jefes altos piden subir la vista si están por detrás del héroe (hacia el fondo de la pantalla)
				var fondo := clampf(.5 - (j.position.x - q.x + j.position.z - q.z) * .12, 0.0, 1.0)
				cam.sesgo_obj.y = clampf((j.alto() - 3.5) * .28, 0.0, 1.9) * fondo
			lejos = maxf(lejos, k)
	if absf(cam.dist_obj - lejos) > .1:
		cam.dist_obj = lejos
	cam.sigue(d, q)
	if _amb.environment:
		Clima.niebla(_amb.environment, cam.dist)
	var p := Vector2(q.x, q.z)
	if p.distance_squared_to(_enf) > 1.0:
		terreno.enfoca(p, p.distance_squared_to(_enf) > 400.0)
		_enf = p
	RenderingServer.global_shader_parameter_set("heroe", q)
	Sonido.oido = q
	efx.centro = q


func altura(x: float, z: float) -> float:
	return terreno.altura(x, z) if terreno and terreno.preparado else 0.0


func pos_heroe() -> Vector2:
	return ctl.pos()


func clase() -> Dictionary:
	return Datos.clases.get(id_clase, {})


func observado() -> Unidad:
	return _observa


# ───────────────────────── mandos ─────────────────────────
func puede_mandar() -> bool:
	return not acabada and not caido and not _monta and u_yo != null and not u_yo.muerto and Red.estado == Red.EN_LINEA


func mandos_visibles() -> bool:
	return not caido and u_yo != null and not u_yo.muerto and not acabada


func apuntado(s: int) -> String:
	return "self" if s >= 6 else ac.apuntado(s)


func alcance(s: int) -> float:
	return ac.alcance(s)


func ranura(s: int) -> Dictionary:
	return ac.ranura(s)


## Botón contextual: aliado caído, o el objeto útil más cercano.
func _busca_uso() -> void:
	if canal > 0.0 and Time.get_ticks_msec() - _canal_t > 1500:
		canal = 0.0   # el servidor lo cuenta cinco veces por segundo: si calla, ya no hay tarea
	var antes: Dictionary = mando.uso
	var nuevo := {}
	if puede_mandar() and canal <= 0.0:
		var p := pos_heroe()
		var dm := 2.6
		for x: Unidad in unidades.values():
			if x.tipo == Unidad.JUGADOR and x != u_yo and x.caido and not x.muerto and not x.enemigo_de(equipo):
				var q := x.srv.distance_to(p)
				if q < dm:
					dm = q
					nuevo = {"txt": "Reanimar a " + x.apodo(), "ic": "revive"}
		if nuevo.is_empty():
			var mejor: Objeto = null
			dm = 1e9
			for o: Objeto in objetos.values():
				if not o.on or o.k in Objeto.MUDOS or o.k == "grieta":
					continue
				var q := o.srv.distance_to(p)
				if q < o.radio + 1.3 and q < dm:
					dm = q
					mejor = o
			if mejor:
				nuevo = {"txt": VERBO.get(mejor.k, "Usar"), "ic": "hablar" if mejor.k == "npc" else "usar", "o": mejor.id}
			for o: Objeto in objetos.values():
				o.resalta(1.0 if o == mejor else 0.0)
	if nuevo.get("o", -1) != antes.get("o", -1) and nuevo.has("o"):
		Sonido.toca("cerca", .35)
	mando.uso = nuevo


## Marca bajo el enemigo elegido e indicador de puntería al arrastrar un botón.
func _punto_de_mira() -> void:
	var b := objetivo
	var si: bool = b != null and is_instance_valid(b) and not b.muerto and unidades.get(b.uid) == b and b.srv.distance_to(pos_heroe()) < 18.0
	if si:
		if _marca_obj == null or not is_instance_valid(_marca_obj):
			_marca_obj = efx.zona(Efectos.CIRCULO, Vector3.ZERO, 0, 1.0, 0, 0, Color(1, .28, .16, .85), Efectos.PUNTERO, 9999, true)
		_marca_obj.position = Vector3(b.position.x, altura(b.position.x, b.position.z) + .06, b.position.z)
		var r := b.radio + .22
		if absf(r - float(_marca_obj.get_meta("r", 0.0))) > .01:
			_marca_obj.set_meta("r", r)
			efx.retalla(_marca_obj, Efectos.CIRCULO, r)
	if _marca_obj and is_instance_valid(_marca_obj):
		_marca_obj.visible = si
	var a := mando.apunta
	if a.is_empty() or int(a.get("slot", 0)) < 1 or int(a.slot) > 5 or a.vec.length() < .05:
		for n in _mira:
			n.visible = false
		return
	if _mira.is_empty():
		for i in 2:
			_mira.append(efx.zona(Efectos.CIRCULO, Vector3.ZERO, 0, 1, 0, 0, Color.WHITE, Efectos.PUNTERO, 9999, true))
	var c := Color(1, .25, .2, .5) if a.get("no", false) else Color(color_clase.lightened(.25), .8)
	var p := pos_heroe()
	var alc := alcance(a.slot)
	var f := _forma_de(ac.hab[a.slot - 1].d, ac.hab[a.slot - 1].apunta, alc)
	var ang: float = a.vec.angle()
	var q := p
	if f[0] == Efectos.CIRCULO:
		q = p + Vector2.from_angle(ang) * minf(1.0, a.vec.length()) * alc
	elif f[0] == Efectos.LINEA:
		q = p + Vector2.from_angle(ang) * f[1]
	var y := altura(p.x, p.y) + .07
	_mira[0].transform = Transform3D(Basis(Vector3.UP, -ang), Vector3(q.x, y, q.y))
	efx.retalla(_mira[0], f[0], f[1], f[2], f[3])
	_mira[0].set_instance_shader_parameter("color", c)
	_mira[0].visible = true
	_mira[1].transform = Transform3D(Basis(), Vector3(p.x, y - .01, p.y))
	efx.retalla(_mira[1], Efectos.CIRCULO, alc)
	_mira[1].set_instance_shader_parameter("color", Color(c, .22))
	_mira[1].visible = f[0] == Efectos.CIRCULO


## [forma, r, r2, medio ángulo] del indicador de una habilidad.
static func _forma_de(d: Dictionary, ap: String, alc: float) -> Array:
	var radio := 0.0
	for s in d.get("steps", []):
		var sh: String = s.get("sh", "circle")
		match s.get("k", ""):
			"hit", "zone":
				if ap == "point":
					radio = maxf(radio, float(s.get("r", 0.0)))
					if sh in ["line", "wall"]:
						radio = maxf(radio, float(s.get("len", 4.0)) / 2.0)
				elif sh == "arc":
					return [Efectos.ARCO, float(s.get("r", alc)), 0.0, deg_to_rad(float(s.get("ang", 90.0))) / 2.0]
				elif sh == "line":
					return [Efectos.LINEA, float(s.get("len", alc)) / 2.0, maxf(.5, float(s.get("w", 1.0)) / 2.0), 0.0]
			"proj":
				if ap != "point":
					if float(s.get("ang", 0)) > 20 and int(s.get("n", 1)) > 1 and float(s.get("ang", 0)) < 360:
						return [Efectos.ARCO, alc, 0.0, deg_to_rad(float(s.ang)) / 2.0]
					return [Efectos.LINEA, alc / 2.0, maxf(.45, float(s.get("w", .4))), 0.0]
			"beam", "dash":
				if ap != "point":
					return [Efectos.LINEA, alc / 2.0, maxf(.5, float(s.get("w", 1.2)) / 2.0), 0.0]
	if ap == "point":
		return [Efectos.CIRCULO, maxf(1.0, radio), 0.0, 0.0]
	return [Efectos.LINEA, alc / 2.0, .5, 0.0]


# ───────────────────────── acciones ─────────────────────────
## Representa una acción: gesto, adorno propio, golpes básicos y sonido. `ok[0]` pasa a falso si se interrumpe.
func representa(x: Unidad, d: Dictionary, dir: float, aim: Vector2, cast: float, bloq: float, vel: float, ch: float, s: int, ok: Array) -> void:
	x.actua(d, dir, cast, bloq, ch, vel)
	var g := Unidad.golpe_en(d, cast, vel)
	if x.tipo == Unidad.JUGADOR and s != 0:
		efx.habilidad(x, d.get("fx", ""), dir, Vector3(aim.x, altura(aim.x, aim.y), aim.y), g, ch)
	if x == u_yo and s == 0:
		for p in d.get("steps", []):
			if p.get("k", "") != "hit":
				continue
			var at := cast + float(p.get("at", 0.0)) / maxf(.2, vel)
			var el := maxi(0, Datos.ELEM.find(p.get("el", ""))) if p.has("el") else maxi(0, elem_arma)
			efx.tras(at, func() -> void:
				if ok[0] and u_yo:
					var q := Vector3(u_yo.position.x, altura(u_yo.position.x, u_yo.position.z), u_yo.position.z)
					efx.impacto(FORMA.get(p.get("sh", "circle"), 0), q, ctl.dir if bloq <= 0.0 else dir, float(p.get("r", 2.5)), float(p.get("r2", 0.0)), float(p.get("ang", 120.0)), float(p.get("len", 3.0)), float(p.get("w", 1.0)), int(p.get("n", 1)), p.get("full", false), el, true, true)
					_tajo(u_yo, p, dir, el))
	_son_accion(x, d, g, s)


## Estela del arma en los golpes cuerpo a cuerpo.
func _tajo(x: Unidad, p: Dictionary, dir: float, el: int) -> void:
	if p.get("sh", "circle") != "arc":
		return
	var c: Color = Efectos.C1[el]
	if el == 0:
		c = color_clase.lerp(Color(1, .95, .85), .6) if x == u_yo else Color(1, .93, .8)
	efx.tajo(x.position + Vector3(0, .95, 0), dir, deg_to_rad(float(p.get("ang", 120.0))), float(p.get("r", 2.5)), c, .24, 1.0 if randf() < .5 else -1.0, randf_range(-.18, .18))


func _son_accion(x: Unidad, d: Dictionary, g: float, s: int) -> void:
	var vol := 1.0 if x == u_yo else .55
	var el := 0
	var proy := false
	var golpe := false
	for p in d.get("steps", []):
		if p.has("el") and el == 0:
			el = maxi(0, Datos.ELEM.find(p.el))
		proy = proy or p.get("k", "") == "proj"
		golpe = golpe or p.get("k", "") in ["hit", "dash", "leap"]
	var n := ""
	if x.jefe or x.radio > 1.2:
		n = "bruto"
	elif proy and (x.def in ["cazador"] or String(d.get("anim", "")).contains("shoot") or String(d.get("anim", "")).contains("arco")):
		n = "arco"
	elif s > 0 and x.tipo == Unidad.JUGADOR or proy:
		n = "conj_" + Datos.ELEM[el]
	elif golpe:
		n = "tajo"
	else:
		n = "conj_" + Datos.ELEM[el]
	var pos := x.position
	efx.tras(maxf(0.0, g - .06), func() -> void: Sonido.en(n, pos, vol, randf_range(.94, 1.07), .05))


# ───────────────────────── sucesos: unidades ─────────────────────────
func _ev_s(a: Array, _v: bool) -> void:
	var id := int(a[0])
	var vieja: Variant = unidades.get(id)
	if vieja != null and is_instance_valid(vieja):
		vieja.queue_free()
		unidades.erase(id)
	var x := Unidad.new()
	_capa_u.add_child(x)
	x.monta(a, efx)
	x.visto = efx.reloj
	x.position = Vector3(x.srv.x, altura(x.srv.x, x.srv.y), x.srv.y)
	x._y = x.position.y
	unidades[id] = x
	if id == yo:
		x.propia = true
		u_yo = x
		equipo = x.equipo
		id_clase = x.def
		color_clase = Datos.CLASE_C.get(id_clase, Color.WHITE)
		_mira_arma()
		caido = x.caido
		ctl.coloca(x.srv)
		ctl.dir = x.dir
		cam.sigue(0.0, x.position, true)
		_enf = Vector2(-999, -999)
		hud.heroe_listo()
	elif x.tipo == Unidad.JUGADOR:
		hud.sucio_grupo = true


func _mira_arma() -> void:
	elem_arma = -1
	var eq: Variant = u_yo.ficha.get("eq")
	if eq is Dictionary and eq.get("arma") is Array:
		var e: String = Datos.objetos.get(eq.arma[0], {}).get("el", "")
		if e != "":
			elem_arma = Datos.ELEM.find(e)


func _ev_x(a: Array, _v: bool) -> void:
	var x := u(a[0])
	if x == null:
		return
	unidades.erase(x.uid)
	jefes.erase(x.uid)
	if x == u_yo:
		u_yo = null
	x.marcha(a[1])
	if x.tipo == Unidad.JUGADOR:
		hud.sucio_grupo = true
	hud.sucio_jefes = true


func _ev_a(a: Array, viejo: bool) -> void:
	var id := int(a[0])
	if viejo:
		return
	if id == yo:
		ac.confirma(a)
		return
	var x := u(id)
	if x == null or x.muerto:
		return
	var d: Dictionary = Datos.acciones.get(a[1], {})
	if d.is_empty():
		return
	representa(x, d, a[2], Vector2(a[3], a[4]), a[5], a[6], a[7], d.get("ch", 0.0), int(a[9]) if x.tipo == Unidad.JUGADOR else 0, [true])


func _ev_c(a: Array, _v: bool) -> void:
	if int(a[0]) == yo:
		ac.cancelada()
	elif u(a[0]):
		u(a[0]).corta(efx)


func _ev_t(a: Array, viejo: bool) -> void:
	if not viejo or float(a[12]) > 1.2:
		vue.aviso(a, viejo)
	if not viejo and int(a[14]) != equipo and pos_heroe().distance_to(Vector2(a[2], a[3])) < maxf(float(a[5]), float(a[8])) + 1.0:
		hud.lec.peligro()


func _ev_Tq(a: Array, _v: bool) -> void:
	vue.quita_aviso(int(a[0]))


## f: forma, x, y, dir, r, r2, ángulo, largo, ancho, n, completa, elemento, unidad, básico
func _ev_f(a: Array, viejo: bool) -> void:
	if viejo:
		return
	var id := int(a[12])
	var basico := int(a[13]) == 1
	if basico and id == yo:
		return
	var x := u(id)
	var propio := x != null and not x.enemigo_de(equipo)
	var el := int(a[11])
	var p := Vector3(a[1], altura(a[1], a[2]), a[2])
	efx.impacto(int(a[0]), p, a[3], a[4], a[5], a[6], a[7], a[8], int(a[9]), int(a[10]) == 1, el, propio, basico)
	if basico and x and int(a[0]) == 1:
		efx.tajo(x.position + Vector3(0, minf(1.4, x.alto() * .5), 0), a[3], deg_to_rad(a[6]), a[4], Efectos.C1[el].lerp(Color(1, .93, .8), .5) if propio else Efectos.CA[el].lerp(Color(1, .9, .8), .35), .24, 1.0 if randf() < .5 else -1.0, randf_range(-.18, .18))
	if not basico:
		Sonido.en("ex_" + Datos.ELEM[el], p, clampf(.35 + maxf(float(a[4]), float(a[8])) * .12, .4, 1.0), randf_range(.92, 1.08), .04)


## m: unidad, clase, ax, ay, bx, by, dura
func _ev_m(a: Array, viejo: bool) -> void:
	var x := u(a[0])
	if x == null:
		return
	var o := Vector2(a[2], a[3])
	var q := Vector2(a[4], a[5])
	var dur := float(a[6])
	if x == u_yo:
		ctl.impuesto(a[1], o, q, dur)
		if a[1] == "leap":
			x.desplaza(_ts, a[1], o, q, dur, 0.0)
		if a[1] == "dodge" or viejo:
			return
		if a[1] == "dash":
			_estela(x, o, q, dur, 0.0)
		elif a[1] == "blink":
			_parpadeo(o, q)
		return
	x.desplaza(_ts, a[1], o, q, dur, _retraso)
	if viejo:
		return
	match a[1]:
		"dodge":
			efx.tras(_retraso, func() -> void:
				if is_instance_valid(x) and not x.muerto:
					x.rueda((q - o).angle(), efx))
		"dash":
			_estela(x, o, q, dur, _retraso)
		"blink":
			efx.tras(_retraso, _parpadeo.bind(o, q))


func _estela(x: Unidad, o: Vector2, q: Vector2, dur: float, tarda: float) -> void:
	if o.distance_to(q) < 1.2:
		return
	var c: Color = Datos.CLASE_C.get(x.def, Color(1, .6, .4)) if x.tipo == Unidad.JUGADOR else Color(1, .55, .35)
	efx.tras(tarda, func() -> void:
		var a := Vector3(o.x, altura(o.x, o.y) + .9, o.y)
		var b := Vector3(q.x, altura(q.x, q.y) + .9, q.y)
		efx.cinta(a, b, clampf(x.radio * 2.0 if is_instance_valid(x) else 1.0, .9, 3.2), Color(c, .6), 5, dur + .22)
		efx.humo(Vector3(o.x, altura(o.x, o.y), o.y), .8, Color(.62, .58, .52, .5), 8, .6))


func _parpadeo(o: Vector2, q: Vector2) -> void:
	for p: Vector2 in [o, q]:
		var v := Vector3(p.x, altura(p.x, p.y) + 1.0, p.y)
		efx.chispas(v, 18, Color(.72, .55, 1), .45, {"dib": 0, "v": 4, "g": 0, "t": .24})
	efx.luz(Vector3(q.x, 1, q.y), Color(.7, .5, 1), 6, .7, .35)


## d: víctima, daño, marcas, elemento, autor
func _ev_d(a: Array, viejo: bool) -> void:
	var x := u(a[0])
	if x == null or viejo:
		return
	var v := float(a[1])
	var fl := int(a[2])
	var el := int(a[3])
	var src := int(a[4]) if a.size() > 4 else 0
	var autor := u(src)
	var mio := src == yo or autor != null and autor.dueno == yo and yo != 0
	rot.dano(x, v, fl, el, mio)
	if fl & 32 or fl & 64 or v < 1.0:
		return
	x.dano_t = efx.reloj
	var crit := fl & 1 != 0
	var fuerte := crit or v > x.hpmax * .12
	if not fl & 128:
		var desde := autor.position if autor else x.position
		efx.pega(x.centro() + (desde - x.position).normalized() * minf(x.radio, 1.4) * .7, el, fuerte, desde)
		x.fig.brillo(1.0)
		if fuerte and not x.jefe and x.radio < 1.2:
			x.fig.dolor(true)
		Sonido.en("da_crit" if crit and mio else "da_" + Datos.ELEM[el], x.position, 1.0 if mio or x == u_yo else .4, randf_range(.92, 1.1), .045)
	if x == u_yo:
		_golpe_t = efx.reloj
		var k := clampf(v / x.hpmax * 3.2, .12, 1.0)
		hud.golpe(k)
		if not fl & 128:
			cam.sacude(clampf(k * .6, .1, .6))
			if k > .3:
				vibra(int(18 + k * 40))
		if Ui.tapado() and efx.reloj - _peligro_t > 4.0:
			_peligro_t = efx.reloj
			Ui.aviso("¡Te están atacando!", "error")
			vibra(60)
	elif mio and crit:
		cam.sacude(.16 if v < x.hpmax * .2 else .3)


func _ev_h(a: Array, viejo: bool) -> void:
	var x := u(a[0])
	if x and not viejo:
		rot.cura(x, a[1])
		if a[1] > x.hpmax * .08:
			efx.chispas(x.centro(), 10, Color(.55, 1, .6), .7, {"dib": 4, "modo": 1, "v": 1.6, "g": 0, "t": .16, "r": .6})


func _ev_mas(a: Array, _v: bool) -> void:
	var x := u(a[0])
	if x:
		x.pon_estado(a[1], int(a[2]), _ts + float(a[3]), float(a[3]), str(a[4]) if a.size() > 4 else "", int(a[5]) if a.size() > 5 else 0)
		hud.sucio = true


func _ev_menos(a: Array, _v: bool) -> void:
	var x := u(a[0])
	if x:
		x.quita_estado(a[1])
		hud.sucio = true


func _ev_Qg(a: Array, viejo: bool) -> void:
	var x := u(a[0])
	if x == null or viejo:
		return
	x.corta(efx)
	if float(a[1]) < 3.0:  # un esbirro aturdido: sin alardes
		rot.numero(x.centro() + Vector3(0, x.alto() * .4, 0), "Aturdido", Color("#ffd98a"), 16, false, true)
		efx.chispas(x.centro(), 12, Color(1, .85, .4), .5, {"dib": 1, "v": 7, "g": 9, "t": .055, "largo": 3})
		Sonido.en("quiebre", x.position, .35, 1.25, .1)
		return
	rot.numero(x.centro() + Vector3(0, x.alto() * .4, 0), "¡GUARDIA ROTA!", Color("#ffd24a"), 30, true, true)
	efx.zona(Efectos.CIRCULO, x.position, 0, x.radio + 2.6, 0, 0, Color(1, .85, .35), Efectos.ONDA, .7)
	efx.chispas(x.centro(), 34, Color(1, .85, .4), .8, {"dib": 1, "v": 11, "g": 9, "t": .07, "largo": 4})
	cam.sacude(.5)
	Sonido.en("quiebre", x.position)


func _ev_k(a: Array, viejo: bool) -> void:
	var x := u(a[0])
	if x == null:
		return
	if viejo and x.tipo != Unidad.JUGADOR:
		unidades.erase(x.uid)
		x.queue_free()
		return
	x.muere(int(a[1]))
	if x == u_yo:
		caido = true
		caido_t = efx.reloj
		ac.limpia()
		mando.suelta_todo()
		hud.muerto(u(a[1]))
		return
	if x.tipo == Unidad.JUGADOR:
		hud.sucio_grupo = true
	if not viejo:
		Sonido.en("muerte_g" if x.radio > .8 else "muerte", x.position, .8, randf_range(.9, 1.1), .06)
		if int(a[1]) == yo:
			efx.chispas(x.centro(), 10, Color(1, .85, .5), .5, {"dib": 4, "modo": 1, "v": 2.2, "g": 0, "t": .16, "r": .4})


func _ev_rv(a: Array, viejo: bool) -> void:
	if viejo:
		return
	var p := Vector3(a[0], altura(a[0], a[1]), a[1])
	efx.zona(Efectos.CIRCULO, p, 0, 1.3, 0, 0, Color(.6, .3, 1), Efectos.AVISO, a[3])
	efx.chispas(p, 16, Color(.6, .35, 1), a[3], {"dib": 0, "modo": 1, "v": 1.6, "g": 0, "t": .22, "r": 1.0, "bucle": true})


func _ev_LTe(a: Array, viejo: bool) -> void:
	var x := u(a[0])
	if x and not viejo:
		efx.estallido(Efectos.LUZ, x.position, 2.6)
		rot.numero(x.centro() + Vector3(0, 1, 0), "¡Burlas a la muerte!" if x == u_yo else "¡Sigue en pie!", Color("#ffe08a"), 24, true, true)
		Sonido.en("milagro", x.position)


func _ev_para(a: Array, viejo: bool) -> void:
	var x := u(a[0])
	if x and not viejo:
		rot.numero(x.centro() + Vector3(0, .8, 0), "¡Parada!", Color("#ffe9b0"), 24, true)
		efx.chispas(x.centro(), 24, Color(1, .95, .75), .4, {"dib": 1, "v": 9, "g": 4, "t": .06, "largo": 4})
		efx.luz(x.position, Color(1, .9, .6), 6, .9, .25)
		Sonido.en("parada", x.position)


func _ev_PDo(_a: Array, viejo: bool) -> void:
	if u_yo == null or viejo:
		return
	rot.numero(u_yo.centro() + Vector3(0, .9, 0), "¡Esquiva perfecta!", Color("#9fe8ff"), 24, true, true)
	efx.zona(Efectos.CIRCULO, u_yo.position, 0, 2.6, 0, 0, Color(.55, .85, 1), Efectos.ONDA, .5)
	Sonido.toca("perfecta")
	vibra(25)


func _ev_Sp(a: Array, viejo: bool) -> void:
	if not viejo:
		rot.dice(int(a[0]), a[1])


func _ev_Wa(a: Array, viejo: bool) -> void:
	if not viejo:
		hud.advierte(a[1], float(a[2]))


func _ev_hv(a: Array, viejo: bool) -> void:
	var p := Vector3(a[1], altura(a[1], a[2]), a[2])
	var x := u(a[0])
	if x:
		if x.oculto:
			x.oculto = false
			x.visible = true
			x._entra = .2
		x.salta(_ts, Vector2(a[1], a[2]))
	if not viejo:
		efx.humo(p, 1.4, Color(.45, .42, .36, .8), 14, .8)
		if x:
			Sonido.en("emboscada", p, .9, 1.0, .2)


func _ev_ht(a: Array, _v: bool) -> void:
	var x := u(a[0])
	if x:
		efx.zona(Efectos.CIRCULO, x.position, 0, x.radio + 1.2, 0, 0, Color(1, .5, .2), Efectos.AVISO, a[1])


func _ev_tw(a: Array, _v: bool) -> void:
	var x := u(a[0])
	if x == null:
		return
	if float(a[1]) > 0.0:
		x.caido = true
		x.fig.muere()
		rot.numero(x.centro() + Vector3(0, 1.5, 0), "Volverá en %d s" % int(a[1]), Color("#ffb04a"), 20, false, true)
	else:
		x.caido = false
		x.fig.revive()
		efx.columna(x.position, Color(1, .4, .3), x.radio + .6)


func _ev_Rv(a: Array, viejo: bool) -> void:
	var x := u(a[0])
	if x == null:
		return
	x.revive(Vector2(a[1], a[2]), a[4], _ts)
	if x == u_yo:
		caido = false
		ctl.coloca(Vector2(a[1], a[2]))
		hud.en_pie()
		vibra(40)
	else:
		hud.sucio_grupo = true
	if not viejo:
		efx.columna(x.position, Color(1, .9, .6), 1.2)
		efx.estallido(Efectos.LUZ, x.position, 2.2)
		Sonido.en("revive", x.position)


## D: unidad, segundos en el suelo, reanimaciones que quedan, autor
func _ev_Dw(a: Array, viejo: bool) -> void:
	var x := u(a[0])
	if x == null:
		return
	x.caido = true
	x.hp = 0.0
	x.fig.muere()
	x.corte += 1
	if x == u_yo:
		caido = true
		caido_t = efx.reloj
		ac.limpia()
		mando.suelta_todo()
		hud.caida(float(a[1]), int(a[2]), u(a[3]))
		if not viejo:
			cam.sacude(.6)
			vibra(180)
			Sonido.toca("caida")
	else:
		hud.sucio_grupo = true
		if not viejo and x.equipo == equipo:
			hud.mensaje(x.apodo() + " ha caído. ¡Acércate para reanimarlo!", "error")
			Sonido.toca("aliado_cae", .7)


func _ev_sh(a: Array, _v: bool) -> void:
	var x := u(a[0])
	if x == null:
		return
	x.cambia_ficha(int(a[1]), a[2], a[3], a[4])
	if x == u_yo:
		_mira_arma()
		hud.heroe_listo()
	else:
		hud.sucio_grupo = true


func _ev_gn(a: Array, _v: bool) -> void:
	var x := u(a[0])
	if x:
		x.ausente = int(a[1]) == 1
		hud.sucio_grupo = true
		if x != u_yo:
			hud.mensaje(x.apodo() + (" ha perdido la conexión" if x.ausente else " ha vuelto"), "aviso")


func _ev_po(a: Array, viejo: bool) -> void:
	var x := u(a[0])
	if x and not viejo:
		efx.chispas(x.centro(), 18, Color(1, .35, .35), .8, {"dib": 4, "modo": 1, "v": 2.0, "g": 0, "t": .18, "r": .6, "c2": Color(.6, .05, .1)})
		if not x.fig.ocupada():
			x.fig.accion("bebe", .25, .45)
		Sonido.en("pocion", x.position)


func _ev_Cd(a: Array, viejo: bool) -> void:
	if viejo:
		return
	var p: Array = a[0]
	var el := int(a[1])
	for i in range(0, p.size() - 3, 2):
		var o := Vector3(p[i], altura(p[i], p[i + 1]) + 1.1, p[i + 1])
		var q := Vector3(p[i + 2], altura(p[i + 2], p[i + 3]) + 1.1, p[i + 3])
		efx.tras(i * .03, efx.relampago.bind(o, q, Efectos.C1[el], .6))
	if p.size() > 1:
		Sonido.en("ex_ray", Vector3(p[0], 0, p[1]), .6)


# ───────────────────────── sucesos: jefes ─────────────────────────
## B: unidad, jefe, fase, fases, nombre de la fase, frase, tipo, en combate
func _ev_Bo(a: Array, viejo: bool) -> void:
	var id := int(a[0])
	var x := u(id)
	var tipo := int(a[6])
	var d: Dictionary = Datos.jefes.get(a[1], {})
	if tipo == 3:
		jefes.erase(id)
		hud.sucio_jefes = true
		_pon_musica()
		if x and not viejo:
			var nj: String = d.get("name", x.nombre)
			hud.rotulo(nj, "han caído" if nj.begins_with("Los ") or nj.begins_with("Las ") else "ha caído", "victoria")
			cam.mira(x.position + Vector3(0, 1, 0), 11.0, 2.2)
			cam.sacude(.9)
			vibra(220)
			for i in 6:
				efx.tras(i * .28, func() -> void:
					if is_instance_valid(x):
						efx.estallido(randi() % 6, x.position + Vector3(randf_range(-2, 2), 0, randf_range(-2, 2)), 1.8, .7))
			Sonido.toca("jefe_muere")
		return
	var antes: Dictionary = jefes.get(id, {})
	jefes[id] = {"uid": id, "def": a[1], "fase": int(a[2]), "nf": int(a[3]), "nom": a[4], "eng": int(a[7]) == 1, "t": efx.reloj}
	hud.sucio_jefes = true
	if viejo or x == null:
		_pon_musica()
		return
	match tipo:
		1:
			hud.rotulo(d.get("name", x.nombre), d.get("title", ""), "jefe")
			cam.mira(x.position + Vector3(0, minf(3.0, x.alto() * .4), 0), clampf(8.0 + x.radio * 2.2, 9.0, 17.0), 2.0)
			cam.sacude(.7)
			vibra(120)
			Sonido.toca("rugido")
			if x.fig.montada and not x.fig.ocupada():
				x.fig.accion("grito", .5, .9)
		2:
			hud.rotulo(str(a[4]), d.get("name", ""), "fase")
			efx.zona(Efectos.CIRCULO, x.position, 0, x.radio + 8.0, 0, 0, Color(1, .4, .2), Efectos.ONDA, .9)
			efx.columna(x.position, Color(1, .45, .25), x.radio + 1.0, 10.0, 1.2)
			cam.sacude(1.0)
			vibra(160)
			Sonido.toca("rugido", 1.0, .85)
			if x.fig.montada:
				x.fig.accion("grito", .5, .9)
		4:
			if antes.get("eng", false):
				hud.mensaje("El jefe recupera sus fuerzas", "aviso")
	if str(a[5]) != "" and a[5] is String:
		rot.dice(id, a[5], 5.0)
	_pon_musica()


func _ev_Mp(a: Array, _v: bool) -> void:
	hud.mecanica(mec.pon(a))


func _ev_Mc(a: Array, _v: bool) -> void:
	mec.cambia(a)


func _ev_Mq(a: Array, _v: bool) -> void:
	hud.fin_mecanica(int(a[0]), int(a[1]) == 1)
	mec.quita(a)


# ───────────────────────── sucesos: proyectiles, zonas, trampas y rayos ─────────────────────────
func _ev_p(a: Array, viejo: bool) -> void:
	vue.proyectil(a, viejo)


func _ev_Pq(a: Array, _v: bool) -> void:
	vue.acaba(a)


func _ev_PRv(a: Array, _v: bool) -> void:
	vue.vuelve(a)


func _ev_z(a: Array, _v: bool) -> void:
	vue.zona(a)


func _ev_Zq(a: Array, _v: bool) -> void:
	vue.fin_zona(int(a[0]))


func _ev_tr(a: Array, _v: bool) -> void:
	vue.trampa(a)


func _ev_TRq(a: Array, _v: bool) -> void:
	vue.salta_trampa(a)


func _ev_b(a: Array, _v: bool) -> void:
	vue.rayo(a)


func _ev_bd(a: Array, _v: bool) -> void:
	vue.gira_rayo(a)


func _ev_bfin(a: Array, _v: bool) -> void:
	vue.fin_rayo(int(a[0]))


# ───────────────────────── sucesos: lo propio ─────────────────────────
func _ev_hab(a: Array, _v: bool) -> void:
	ac.equipa(a)
	mando.queue_redraw()


func _ev_cd(a: Array, _v: bool) -> void:
	ac.esperas(a)
	hud.reanimaciones(ac.reanima)


func _ev_no(a: Array, _v: bool) -> void:
	ac.niega(int(a[0]), a[1])


func _ev_ch(a: Array, _v: bool) -> void:
	canal = float(a[0])
	_canal_t = Time.get_ticks_msec()
	if u_yo and canal > 0.0 and not u_yo.fig.ocupada() and not caido:
		u_yo.fig.accion("g_ayuda" if mando.uso.get("ic", "") == "revive" else "recoge", .2, .5)


func _ev_ci(_a: Array, _v: bool) -> void:
	pass


func _ev_ui(a: Array, _v: bool) -> void:
	var k: String = a[0]
	var clave := str(a[1]) if a.size() > 1 else ""
	match k:
		"npc":
			Ui.abre("personaje", {"npc": clave})
		"mazmorra", "arena", "altar", "mundial":
			Ui.abre("desafio", {"tipo": k, "id": clave})
		"secreto":
			Ui.abre("desafio", {"tipo": "secreto", "id": clave})
		"hoguera":
			Ui.abre("hoguera", {"id": clave})
		"pagina":
			Ui.abre("pagina", {"id": clave, "n": int(a[2]) if a.size() > 2 else 0})


func _ev_msg(a: Array, viejo: bool) -> void:
	if not viejo:
		hud.mensaje(a[0], a[1] if a.size() > 1 else "aviso")


# ───────────────────────── sucesos: escenario y modo ─────────────────────────
func _ev_o(a: Array, viejo: bool) -> void:
	var id := int(a[0])
	var o: Objeto = objetos.get(id)
	if o:
		var antes := o.st
		o.estado(int(a[4]), int(a[5]) == 1, str(a[8]))
		if not viejo and antes != o.st:
			Sonido.en({"cofre": "cofre", "palanca": "palanca", "valvula": "palanca", "astro": "palanca", "brasero": "fuego", "lampara": "fuego", "nodo": "pica", "santuario": "bendicion", "jaula": "puerta", "vela": "apaga"}.get(o.k, "cerca"), o.position)
		return
	o = Objeto.new()
	add_child(o)
	o.monta(a, efx, mapa.tema, altura(a[2], a[3]))
	objetos[id] = o


func _ev_cof(a: Array, viejo: bool) -> void:
	var o: Objeto = objetos.get(int(a[0]))
	if o and not viejo and int(a[1]) == yo:
		cam.sacude(.2)


func _ev_ob(a: Array, _v: bool) -> void:
	hud.objetivo(a)


func _ev_obq(a: Array, _v: bool) -> void:
	hud.quita_objetivo(a[0])


func _ev_ban(a: Array, viejo: bool) -> void:
	if not viejo:
		hud.rotulo(a[0], a[1], a[2])


func _ev_am(a: Array, _v: bool) -> void:
	var v := float(a[1])
	var tr := float(a[2])
	match a[0]:
		"oscuro", "negro":
			hud.velo(a[0], v, tr)
		"marea":
			_agua_o = lerpf(-.42, .25, clampf(v, 0.0, 1.0)) if v > 0.0 else -.6
		"quieto":
			quieto = v > 0.0
		"anillo":
			_cierra_anillo(v, tr)


func _marea(d: float) -> void:
	if _agua == null:
		_agua = MeshInstance3D.new()
		var pl := PlaneMesh.new()
		pl.size = Vector2(120, 120)
		_agua.mesh = pl
		var s := ShaderMaterial.new()
		s.shader = preload("res://sombreadores/marea.gdshader")
		_agua.material_override = s
		_agua.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_agua)
	_agua_v = move_toward(_agua_v, _agua_o, d * .22)
	_agua.position = Vector3(cam.foco.x, _agua_v, cam.foco.z)
	_agua.visible = _agua_v > -.5


var _anillo_r := 0.0
func _cierra_anillo(r: float, tr: float) -> void:
	if r <= 0.0:
		if _anillo and is_instance_valid(_anillo):
			efx.quita(_anillo)
		_anillo = null
		_anillo_r = 0.0
		return
	var c := Vector3(mapa.cen[0], 0, mapa.cen[1])
	if _anillo == null or not is_instance_valid(_anillo):
		_anillo_r = maxf(r, float(mapa.get("radio", r)))
		_anillo = efx.zona(Efectos.ANILLO, c, 0, _anillo_r + 12.0, _anillo_r, 0, Color(.75, .2, 1, .9), Efectos.ZONA, 9999, true)
	var n := _anillo
	var tw := create_tween()
	tw.tween_method(func(x: float) -> void:
		_anillo_r = x
		if is_instance_valid(n) and n == _anillo:
			efx.retalla(n, Efectos.ANILLO, x + 12.0, x), _anillo_r, r, maxf(.05, tr))


func _ev_dr(a: Array, viejo: bool) -> void:
	var i := int(a[0])
	var c := int(a[1]) == 1
	plano.puerta(i, c)
	if i < puertas.size():
		var p: Objeto.Puerta = puertas[i]
		if p.cerrada != c and not viejo:
			Sonido.en("muro_cae" if p.tipo == "muro" else "reja", p.position)
		p.pon(c)
	hud.puerta(i, c)


func _ev_tp(a: Array, viejo: bool) -> void:
	var x := u(a[0])
	if x == null:
		return
	var p := Vector2(a[1], a[2])
	var antes := x.srv
	x.salta(_ts, p)
	x.levanta = {}
	x._alza = 0.0
	if x == u_yo:
		ac.limpia()
		ctl.coloca(p)
		cam.sigue(0.0, Vector3(p.x, altura(p.x, p.y), p.y), antes.distance_to(p) > 12.0)
	if not viejo:
		efx.columna(Vector3(p.x, altura(p.x, p.y), p.y), Color(.6, .75, 1), 1.0)
		Sonido.en("portal", x.position, .8)


func _ev_fin(a: Array, _v: bool) -> void:
	var ok := int(a[0]) == 1
	mando.suelta_todo()
	acabada = true
	hud.dones([], 0.0)
	Sonido.toca("victoria" if ok else "derrota")
	Sonido.musica("", 2.0)
	Sonido.ambiente("", 3.0)
	_musica = ""


func _ev_don(a: Array, _v: bool) -> void:
	hud.dones(a[0] if a[0] is Array else [], float(a[1]) if a.size() > 1 else 0.0)


func _ev_sala(a: Array, _v: bool) -> void:
	salas[int(a[0])] = int(a[1])
	hud.sala(int(a[0]), int(a[1]))


func _ev_clr(_a: Array, _v: bool) -> void:
	vue.limpia()
	mec.limpia()
	_borra_marcas()
	efx.limpia()


func _ev_mar(a: Array, _v: bool) -> void:
	hud.marcador(a[0] if a[0] is Array else [], int(a[1]))


func _ev_pt(a: Array, _v: bool) -> void:
	hud.puntos_de(int(a[0]), a[1], int(a[2]), int(a[3]), int(a[4]))


# ───────────────────────── sucesos: recompensas y compañía ─────────────────────────
func _ev_bt(a: Array, viejo: bool) -> void:
	var p := Vector3(a[0], altura(a[0], a[1]), a[1])
	var b: Dictionary = a[2]
	hud.botin(b)
	if viejo:
		return
	var n := clampi(int(log(maxf(1.0, float(b.get("g", 0)))) * 2.2), 0, 20)
	if n > 0:
		efx.chispas(p + Vector3(0, .4, 0), n, Color(1, .82, .3), .8, {"dib": 4, "v": 5, "g": 11, "t": .15, "ab": .6})
		Sonido.toca("oro", .6, randf_range(.95, 1.08), .12)
	var mejor := -1
	for it in b.get("i", []) if b.get("i") is Array else []:
		mejor = maxi(mejor, int(it.r))
	if mejor >= 0:
		var c: Color = Datos.rareza_c(mejor)
		efx.chispas(p + Vector3(0, .5, 0), 10 + mejor * 5, c, .9, {"dib": 4, "v": 4 + mejor, "g": 6, "t": .16, "ab": .7})
		if mejor >= 3:
			efx.columna(p, c, .5 + mejor * .12, 6.0 + mejor, 1.4 + mejor * .25)
			efx.luz(p, c, 7, .8, 1.2)
		Sonido.toca(["cae", "cae", "cae_rara", "cae_epica", "cae_legen", "cae_mitica", "cae_ancestral"][mejor], .8)
		if mejor >= 4:
			vibra(90 + mejor * 30)


func _ev_xp(a: Array, _v: bool) -> void:
	hud.gana_xp(float(a[0]), int(a[1]), float(a[2]))


func _ev_nv(a: Array, viejo: bool) -> void:
	var x := u(a[0])
	if x == null:
		return
	x.nivel = int(a[1])
	if viejo:
		return
	efx.columna(x.position, Color(1, .85, .4), 1.3, 9.0, 1.5)
	efx.chispas(x.position, 40, Color(1, .9, .5), 1.3, {"dib": 4, "modo": 1, "v": 4, "g": 0, "t": .2, "r": 1.0})
	efx.zona(Efectos.CIRCULO, x.position, 0, 4.0, 0, 0, Color(1, .85, .4), Efectos.ONDA, .8)
	if x == u_yo:
		hud.rotulo("¡Nivel %d!" % x.nivel, "Tu poder aumenta", "nivel")
		Sonido.toca("nivel")
		vibra(120)
	else:
		rot.numero(x.centro() + Vector3(0, 1, 0), "¡Nivel %d!" % x.nivel, Color("#ffe08a"), 22, true, true)


func _ev_em(a: Array, viejo: bool) -> void:
	var x := u(a[0])
	var i := int(a[1])
	if x and not viejo and not x.muerto and not x.caido and i >= 0 and i < GESTOS.size():
		var g: Array = GESTOS[i]
		x.fig.accion(g[0], .3, float(g[1]) - .3, g[2])


func _ev_mk(a: Array, viejo: bool) -> void:
	if viejo:
		return
	var x := u(a[0])
	var p := Vector3(a[1], altura(a[1], a[2]), a[2])
	rot.marca(p, x.apodo() if x else "")
	hud.marca_mapa(Vector2(a[1], a[2]))
	efx.zona(Efectos.CIRCULO, p, 0, 1.2, 0, 0, Color(1, .8, .3), Efectos.ONDA, .8)
	Sonido.toca("marca", .6)


func _ev_gp(a: Array, _v: bool) -> void:
	hud.pon_companeros(a[0] if a[0] is Array else [])


func _ev_tx(a: Array, viejo: bool) -> void:
	hud.linea(a[1], a[2], Color("#bfe3ff"))
	if not viejo:
		rot.dice(int(a[0]), a[2])


# ───────────────────────── utilidades ─────────────────────────
func vibra(ms: int) -> void:
	if Config.v("vibra"):
		Input.vibrate_handheld(ms)


func oficio(r: String) -> String:
	return OFICIO.get(r, r.capitalize())


## Marca de misión sobre un personaje o lugar (se recuerda hasta que cambia la cuenta).
func marca_objeto(o: Objeto) -> int:
	if o.k != "npc":
		return 0
	if not _marcas.has(o.clave):
		_marcas[o.clave] = Progreso.de_npc(o.clave, Sesion.heroe())
	return _marcas[o.clave]
