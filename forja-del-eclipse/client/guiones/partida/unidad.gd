class_name Unidad
extends Node3D
## Un ser vivo de la partida: jugador, enemigo, jefe o invocación. Interpola lo que manda el servidor y lo representa.

enum { JUGADOR, BICHO, INVOCADO }
const HISTORIA := 12
## Metros de alto (o factor de escala) por metro de radio de colisión, según el esqueleto del jefe.
const TALLA_JEFE := {"dragon": .66, "spider": 1.05, "fox": .95, "kaiju": .92, "snake": 1.25, "sapo": 1.12, "leviatan": .82, "hidra5": .82, "hidra7": .80, "horse": .78, "gusano": .62, "kraken": .60, "devorador": .62, "bird": 1.1}
const TINTES := {"quemadura": Color(1, .42, .12, .30), "veneno": Color(.45, .9, .2, .34), "maldicion": Color(.55, .25, .9, .30), "frio": Color(.55, .82, 1, .34), "congelado": Color(.66, .90, 1, .80), "electrizado": Color(.55, .70, 1, .25), "prision": Color(.6, .85, 1, .70), "enfurecido": Color(1, .15, .08, .32), "frenesi": Color(1, .3, .1, .22), "bar_ira": Color(1, .1, .1, .30), "seg_totalidad": Color(.5, .2, .8, .35), "ase_eclipse": Color(.35, .12, .6, .45), "ase_acecho": Color(.35, .12, .6, .3), "dru_avatar": Color(.3, .8, .25, .30), "caz_temporada": Color(1, .7, .2, .22), "for_temple": Color(1, .5, .12, .26)}

var uid := 0
var tipo := BICHO
var def := ""
var datos := {}
var nivel := 1
var nombre := ""
var hp := 1.0
var hpmax := 1.0
var escudo := 0.0          ## fracción de la vida máxima
var quiebre := 0.0         ## 0–1 (jefes)
var equipo := 0
var elites: Array = []
var campeon := false
var jefe := false
var oculto := false
var caido := false
var muerto := false
var ausente := false
var dueno := 0
var ficha := {}
var radio := .5
var escala := 1.0
var fig: Figura
var estados := {}          ## id → {n, fin, dur, nombre, src}
var propia := false
var propuesta := ""        ## texto de charla
var visto := 0.0           ## instante en que apareció
var hp_vista := 1.0        ## barra que persigue a la vida real
var dano_t := -9.0
var levanta := {}          ## salto en curso {t, dur, alto}

var srv := Vector2.ZERO    ## última posición conocida
var dir := 0.0
var rapidez := 0.0
var corte := 0             ## sube cada vez que se interrumpe una acción: lo que estaba previsto ya no ocurre
var canal_fx: Array = []   ## [nodo, caduca] del efecto de la acción canalizada
var _h: Array = []         ## [t, x, y, dir, mueve]
var _fx := {}
var _dir_v := 0.0
var _muertes := 0
var _disuelta := false     ## el cadáver ya se ha deshecho
var _suelta := false       ## la partida ya no la cuenta
var _entra := 0.0
var _efectos: Efectos
var _alza := 0.0
var _y := 0.0
var _hueco_loco := 0.0


func monta(e: Array, efx: Efectos) -> void:
	_efectos = efx
	uid = int(e[0])
	tipo = int(e[1])
	def = e[2]
	nivel = int(e[3])
	srv = Vector2(e[4], e[5])
	dir = e[6]
	_dir_v = dir
	hpmax = maxf(1.0, e[8])
	hp = e[7]
	hp_vista = hp / hpmax
	equipo = int(e[9])
	var fl := int(e[10])
	campeon = fl & 1
	jefe = fl & 2
	oculto = fl & 4
	caido = fl & 8
	nombre = e[11]
	elites = e[12] if e[12] is Array else []
	escala = maxf(.01, e[13])
	dueno = int(e[14])
	if e[15] is Dictionary:
		ficha = e[15]
	escudo = float(e[16]) / hpmax
	datos = Datos.unidad(def) if tipo != JUGADOR else Datos.clases.get(def, {})
	if tipo == JUGADOR:
		radio = .42
	else:
		radio = float(datos.get("r", .5)) * (escala / maxf(.01, float(datos.get("scale", 1.0))) if tipo == BICHO else 1.0)
	name = "u%d" % uid
	fig = Figura.new()
	add_child(fig)
	_viste()
	_h = [[-1.0, srv.x, srv.y, dir, false]]
	visible = not oculto
	_entra = .35
	if caido:
		fig.lista.connect(func() -> void: fig.muere(), CONNECT_ONE_SHOT)


func _viste() -> void:
	if tipo == JUGADOR or def == "x_reflejo":
		if ficha.is_empty():
			ficha = {"c": def if tipo == JUGADOR else "caballero", "l": {}}
		Aspecto.viste(fig, Aspecto.jugador(ficha))
		if def == "x_reflejo":
			fig.scale = Vector3.ONE * (1.15 * escala)
			fig.lista.connect(func() -> void:
				fig.pon_estado(Color(.10, .06, .22, .85))
				fig.pon_aura(Color(.55, .35, 1, .9)))
		return
	var m := String(datos.get("model", "sombra"))
	var ruta := "jefe/" + m.substr(2) if m.begins_with("j_") else "bicho/" + m
	var tinte := Color(1, 1, 1, 0)
	if datos.has("tint"):
		tinte = Color(datos.tint)
		tinte.a = .55
	fig.criatura(ruta, 0.0, tinte)
	fig.lista.connect(_ajusta.bind(ruta))
	if tipo == INVOCADO and def in ["pet_esqueleto", "pet_golem_carne", "pet_reflejo"]:
		fig.pon_aura(Color(.35, .95, .75, .55))


## Talla final: los enemigos, la que se les dio al esculpirlos; los jefes, la que llena su cuerpo de colisión.
func _ajusta(ruta: String) -> void:
	var m := Arte.modelo(ruta)
	var k: float = m.meta.get("escala", 1.0) * escala
	if jefe or ruta.begins_with("jefe/"):
		var r := float(datos.get("r", 1.5)) * escala
		if TALLA_JEFE.has(m.rig):
			k = r * TALLA_JEFE[m.rig]
		elif ruta.ends_with("sekhara"):
			k = r * .98
		else:
			k = maxf(r * 2.35, 2.9 * escala) / fig.altura
	fig.escala = k
	fig.altura *= k
	fig.vuelo *= k
	fig.esq.scale = Vector3.ONE * k
	fig.esq.position.y = fig.vuelo
	if fig.altura > 3.4:
		for n in fig.mallas:
			(n.material_override as ShaderMaterial).set_shader_parameter("hueco", 1.0)
	fig.loco("idle")
	if campeon or not elites.is_empty():
		var c := Color("ffcf5a")
		if not elites.is_empty():
			c = Color(Datos.elites.get(elites[0], {}).get("color", "#ffcf5a"))
		c.a = .75
		fig.pon_aura(c)


func alto() -> float:
	return (fig.altura if fig.montada else 1.8) + fig.vuelo + _alza


## Punto del cuerpo donde estallan los golpes.
func centro() -> Vector3:
	return position + Vector3(0, (fig.altura * .55 if fig.montada else 1.0) + fig.vuelo + _alza, 0)


func enemigo_de(e: int) -> bool:
	return equipo != e


# ───────────────────────── movimiento ─────────────────────────
## Muestra del servidor en el instante t (reloj del servidor).
func muestra(t: float, p: Vector2, d: float, mueve: bool, paso: float) -> void:
	srv = p
	dir = d
	var u: Array = _h[-1]
	if u[0] >= 0.0 and t - u[0] > paso * 1.6:
		_h.append([t - paso, u[1], u[2], u[3], u[4]])  # estuvo quieto: no se arrastra desde la muestra vieja
	_h.append([t, p.x, p.y, d, mueve])
	if _h.size() > HISTORIA:
		_h.pop_front()


func salta(t: float, p: Vector2) -> void:
	srv = p
	_h = [[t, p.x, p.y, dir, false]]
	position = Vector3(p.x, _y, p.y)


## Desplazamiento impuesto: embestida, salto, empujón o parpadeo.
func desplaza(t: float, clase: String, a: Vector2, b: Vector2, dur: float, retraso: float) -> void:
	if clase == "blink" or dur <= 0.0:
		_efectos.tras(retraso, func() -> void:
			if is_instance_valid(self):
				_efectos.chispas(centro(), 12, Color(.7, .55, 1), .4, {"dib": 0, "v": 3, "g": 0, "t": .22}))
		_h.append([t - .001, a.x, a.y, dir, false])
		_h.append([t, b.x, b.y, dir, false])
		return
	if clase == "leap":
		levanta = {"t": -retraso, "dur": dur, "alto": clampf(a.distance_to(b) * .28, 1.6, 6.0)}


## Coloca la figura en el instante `t` (los demás) o donde diga la predicción (el propio).
func actualiza(d: float, t: float, pp: Variant, yv: float) -> void:
	var p: Vector2
	var dd := dir
	var mv := false
	if pp is Array:
		p = pp[0]
		dd = pp[1]
		mv = pp[2]
	else:
		var i := _h.size() - 1
		while i > 0 and _h[i][0] > t:
			i -= 1
		var a: Array = _h[i]
		if i < _h.size() - 1 and a[0] >= 0.0:
			var b: Array = _h[i + 1]
			var k := clampf((t - a[0]) / maxf(b[0] - a[0], .001), 0.0, 1.0)
			p = Vector2(lerpf(a[1], b[1], k), lerpf(a[2], b[2], k))
			dd = lerp_angle(a[3], b[3], k)
			mv = b[4]
		else:
			p = Vector2(a[1], a[2])
			dd = a[3]
			mv = a[4] and t - a[0] < .25
	var y := yv
	_y = move_toward(_y, y, d * 4.0) if absf(_y - y) < 1.0 else y
	if not levanta.is_empty():
		levanta.t += d
		var k: float = levanta.t / levanta.dur
		if k >= 1.0:
			levanta = {}
			_alza = 0.0
		elif k > 0.0:
			_alza = sin(k * PI) * levanta.alto
	var np := Vector3(p.x, _y + _alza, p.y)
	var dist := Vector2(np.x - position.x, np.z - position.z).length()
	var v := dist / maxf(d, .001)
	if dist > 3.0:
		v = 0.0
	rapidez = lerpf(rapidez, v, 1.0 - exp(-d * 14.0))
	position = np
	_dir_v = lerp_angle(_dir_v, dd, 1.0 - exp(-d * (18.0 if radio < 1.5 else 7.0)))
	fig.rotation.y = PI / 2 - _dir_v
	if _entra > 0.0:
		_entra -= d
		fig.vela(clampf(_entra / .35, 0.0, 1.0) if not estados.has("sigilo") else .6)
	hp_vista = move_toward(hp_vista, hp / hpmax, d * (.35 if hp_vista > hp / hpmax else 3.0))
	if muerto or caido:
		return
	_hueco_loco -= d
	if mv and rapidez > .25 or rapidez > .9:
		_hueco_loco = .12
		var n := "camina" if rapidez < 2.1 * fig.escala else "corre"
		fig.loco(n, rapidez)
	elif _hueco_loco <= 0.0:
		fig.loco("idle" if enemigo_cerca or tipo != JUGADOR else "calma")
	for id in estados.keys():
		if estados[id].fin < t - 1.0:
			quita_estado(id)


var enemigo_cerca := true


# ───────────────────────── sucesos ─────────────────────────
func pon_estado(id: String, n: int, fin: float, dur: float, nom: String, src: int) -> void:
	var nuevo := not estados.has(id)
	estados[id] = {"n": n, "fin": fin, "dur": dur, "nombre": nom, "src": src, "malo": Datos.estados.get(id, {}).get("bad", false)}
	if not nuevo:
		return
	if not _fx.has(id) and fig:
		var h := _efectos.estado(id, self, fig.altura if fig.montada else 1.8, radio)
		if h:
			_fx[id] = h
	if id in ["congelado", "prision"]:
		fig.congela(true)
	if id == "sigilo":
		fig.vela(.62)
	if id == "enraizado":
		var l := []
		for i in 6:
			var a := TAU * i / 6
			l.append([position + Vector3(cos(a), 0, sin(a)) * radio * .9, .7 * maxf(1.0, radio), i * .02])
		_efectos.brota("espina", l, Color.WHITE, maxf(.6, dur))
	_tinta()


func quita_estado(id: String) -> void:
	if not estados.erase(id):
		return
	if _fx.has(id):
		_efectos.quita(_fx[id])
		_fx.erase(id)
	if id in ["congelado", "prision"] and not (estados.has("congelado") or estados.has("prision")):
		fig.congela(false)
		_efectos.estallido(Efectos.HIE, position, radio, .5)
	if id == "sigilo":
		fig.vela(0.0)
	_tinta()


func _tinta() -> void:
	var c := Color(0, 0, 0, 0)
	for id in estados:
		if TINTES.has(id) and TINTES[id].a > c.a:
			c = TINTES[id]
	if radio > .85:  # los jefes pasan el combate cargados de estados: conservan sus colores
		c.a *= .26
	fig.pon_estado(c)


func aturdido() -> bool:
	for id in ["aturdido", "congelado", "derribado", "prision", "quebrado"]:
		if estados.has(id):
			return true
	return false


## Segundos desde que empieza una acción hasta su primer golpe.
static func golpe_en(accion: Dictionary, cast: float, vel := 1.0) -> float:
	for s in accion.get("steps", []):
		if s.get("k") in ["hit", "proj", "dash", "leap", "zone", "beam", "summon", "blink"]:
			var at: Variant = s.get("at", 0.0)
			var g := float(at[0]) if at is Array else float(at)
			if s.k == "leap":
				g += float(s.get("dur", .5))
			return cast + g / maxf(.2, vel)
	return cast


func actua(accion: Dictionary, d: float, cast: float, bloqueo: float, canal: float, vel := 1.0) -> void:
	dir = d
	_dir_v = lerp_angle(_dir_v, d, .7)
	var n: String = accion.get("anim", "cast_a")
	if canal > 0.0:
		fig.accion(n, cast, canal, true)
	else:
		var g := maxf(golpe_en(accion, cast, vel), .06)
		fig.accion(n, g, maxf(.12, bloqueo - g))


## Interrumpe la acción en curso y lo que quedaba de ella.
func corta(efx: Efectos) -> void:
	corte += 1
	fig.detiene()
	if not canal_fx.is_empty() and efx.reloj < canal_fx[1]:
		efx.quita(canal_fx[0])
	canal_fx = []


## Voltereta de esquiva.
func rueda(a: float, efx: Efectos) -> void:
	corta(efx)
	dir = a
	_dir_v = a
	fig.accion("rueda", .05, .30)
	efx.humo(position, .7, Color(.62, .58, .52, .45), 6, .5)


## Velocidad aparente (m/s) según las dos últimas noticias del servidor.
func velocidad() -> Vector2:
	if _h.size() < 2 or not _h[-1][4]:
		return Vector2.ZERO
	var a: Array = _h[-2]
	var b: Array = _h[-1]
	var dt: float = b[0] - a[0]
	if a[0] < 0.0 or dt <= .02 or dt > .4:
		return Vector2.ZERO
	return (Vector2(b[1] - a[1], b[2] - a[2]) / dt).limit_length(9.0)


## Cómo se le llama a un jugador: por el apodo que conocen sus amigos, con las siglas de su gremio.
func apodo() -> String:
	var n: String = ficha.get("n", "")
	if tipo != JUGADOR or n == "":
		return nombre
	return "[%s] %s" % [ficha.g, n] if ficha.get("g", "") != "" else n


## Ha subido de nivel o cambiado de equipo.
func cambia_ficha(lv: int, vida: float, f: Variant, nom: String) -> void:
	nivel = lv
	hpmax = maxf(1.0, vida)
	nombre = nom
	if f is Dictionary and JSON.stringify(f.get("eq")) + JSON.stringify(f.get("l")) + str(f.get("au", "")) != JSON.stringify(ficha.get("eq")) + JSON.stringify(ficha.get("l")) + str(ficha.get("au", "")):
		ficha = f
		_viste()
	elif f is Dictionary:
		ficha = f


func muere(_asesino := 0) -> void:
	muerto = true
	hp = 0.0
	_muertes += 1
	for id in estados.keys():
		quita_estado(id)
	fig.congela(false)
	fig.muere()
	if tipo == JUGADOR:
		return
	var esp := 1.5
	if jefe:
		esp = 3.4
	elif datos.get("model", "") in ["barril", "cristal", "huevo", "totem", "pira", "torreta"]:
		esp = .05
	var vez := _muertes
	_efectos.tras(esp, func() -> void:
		if is_instance_valid(self) and muerto and _muertes == vez:
			var t := create_tween()
			t.tween_method(fig.disuelve, 0.0, 1.0, .9 if not jefe else 1.8)
			t.tween_callback(_deshecha.bind(vez)))


func _deshecha(vez: int) -> void:
	if vez != _muertes or not muerto:
		return
	_disuelta = true
	visible = false
	if _suelta:
		queue_free()


func revive(p: Vector2, vida: float, t: float) -> void:
	muerto = false
	caido = false
	hp = vida
	_muertes += 1
	_disuelta = false
	visible = not oculto
	salta(t, p)
	fig.disuelve(0.0)
	fig.revive()


## La partida deja de contarla: se deshace o se desvanece por su cuenta.
func marcha(por: String) -> void:
	_suelta = true
	if muerto and tipo != JUGADOR and por in ["fin", "lejos"]:
		if _disuelta:
			queue_free()
		return
	if por in ["clon", "luz"]:
		_efectos.chispas(centro(), 18, Color(.7, .5, 1) if por == "clon" else Color(1, .9, .6), .6, {"dib": 0, "v": 3.5, "g": -1, "t": .3})
	for id in _fx.keys():
		_efectos.quita(_fx[id])
	_fx.clear()
	var tw := create_tween()
	tw.tween_method(fig.vela, 0.0, 1.0, .4)
	tw.tween_callback(queue_free)


func _exit_tree() -> void:
	for id in _fx.keys():
		if is_instance_valid(_fx[id]):
			_efectos.quita(_fx[id])
	_fx.clear()
