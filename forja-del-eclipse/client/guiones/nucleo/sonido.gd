extends Node
## Música, ambiente y efectos. Los efectos del mundo se oyen más flojos cuanto más lejos y hacia el lado en que ocurren;
## al explorar, la música descansa entre pieza y pieza y deja oír el lugar.

const FX := "res://arte/son/"
const MUS := "res://arte/mus/"
const VOCES := 12                 ## voces para lo que ocurre en el mundo
const VOCES_YO := 7               ## voces para la interfaz y los avisos
const ALIAS := {"arena": "coliseo", "fosa": "mazmorra"}
## Piezas de fondo: suenan más flojas, se interrumpen con un descanso y siguen donde se quedaron.
const FONDO := ["campamento", "bosque", "montanas", "desierto", "pantanos", "congelado", "muertos", "dragon", "eclipse"]
const GANANCIA := {"mazmorra": -4.0, "tension": -3.0, "portada": -1.0}
## Momentos importantes: la música se aparta mientras suenan (segundos).
const MOMENTOS := {"victoria": 5.2, "derrota": 6.4, "nivel": 2.8, "cae_legen": 2.8, "cae_mitica": 4.4, "cae_ancestral": 9.0, "ancestral": 1.8, "jefe_muere": 4.2, "fanfarria": 3.2, "milagro": 2.6,
	"emboscada": 1.6, "secreto": 4.0, "gong": 2.2, "hallazgo": 1.8, "cuerno": 1.8, "caida": 1.6}

var oido := Vector3.ZERO                 ## dónde está el héroe
var _v: Array[AudioStreamPlayer2D] = []
var _y: Array[AudioStreamPlayer] = []
var _uso := {}                           ## nombre → instante del último uso (evita el efecto ametralladora)
var _s := {}
var _mus: Array[AudioStreamPlayer] = []
var _amb: Array[AudioStreamPlayer] = []
var _lado := 0
var _lado_a := 0
var _clave := ""
var _amb_c := ""
var _pide := ""                          ## pieza que se está cargando
var _fund := 1.6
var _tw: Tween
var _tw_a: Tween
var _tw_g: Tween
var _baja := 0.0                         ## cuánto se aparta la música ahora (dB)
var _sigue := {}                         ## pieza de fondo → [segundo en que se quedó, cuándo]
var _descansa := -1.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var lim := AudioEffectHardLimiter.new()
	lim.ceiling_db = -.8
	AudioServer.add_bus_effect(0, lim)
	for n in ["Musica", "Efectos", "Ambiente"]:
		AudioServer.add_bus()
		var i := AudioServer.bus_count - 1
		AudioServer.set_bus_name(i, n)
		AudioServer.set_bus_send(i, "Master")
	for i in VOCES:
		var p := AudioStreamPlayer2D.new()
		p.bus = "Efectos"
		p.max_distance = 100000.0
		p.attenuation = .001
		p.panning_strength = 2.4
		p.area_mask = 0
		add_child(p)
		_v.append(p)
	for i in VOCES_YO:
		_y.append(_voz("Efectos"))
	for i in 2:
		_mus.append(_voz("Musica"))
		_mus[i].finished.connect(_acaba.bind(i))
		_amb.append(_voz("Ambiente"))
	Config.cambio.connect(func(k: String) -> void:
		if k in ["musica", "efectos"]:
			_volumen())
	_volumen()


func _voz(bus: String) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.bus = bus
	add_child(p)
	return p


func _volumen() -> void:
	for q: Array in [["Musica", "musica", _baja], ["Efectos", "efectos", 0.0], ["Ambiente", "efectos", 5.0]]:
		var i := AudioServer.get_bus_index(q[0])
		var v := float(Config.v(q[1]))
		AudioServer.set_bus_volume_db(i, linear_to_db(maxf(v * v, .0001)) + float(q[2]))
		AudioServer.set_bus_mute(i, v < .01)


# ───────────────────────── efectos ─────────────────────────
## Variantes «nombre», «nombre_2», «nombre_3»…
func _variantes(n: String) -> Array:
	if not _s.has(n):
		var l := []
		for k in ["", "_2", "_3", "_4"]:
			var r: String = FX + n + k + ".res"
			if ResourceLoader.exists(r):
				l.append(load(r))
		_s[n] = l
	return _s[n]


func hay(n: String) -> bool:
	return not _variantes(n).is_empty()


## Elige una variante distinta de la última; null si acaba de sonar o no existe.
func _escoge(n: String, vol: float, minimo: float) -> AudioStream:
	var l := _variantes(n)
	if l.is_empty() or vol < .03:
		return null
	var t := Time.get_ticks_msec() / 1000.0
	var u: Array = _uso.get(n, [-9.0, -1])
	if t - float(u[0]) < minimo:
		return null
	var i := randi() % l.size()
	if l.size() > 1 and i == int(u[1]):
		i = (i + 1) % l.size()
	_uso[n] = [t, i]
	if MOMENTOS.has(n):
		_aparta(float(MOMENTOS[n]))
	return l[i]


func toca(n: String, vol := 1.0, tono := 1.0, minimo := .05) -> void:
	var s := _escoge(n, vol, minimo)
	if s == null:
		return
	var p := _y[0]
	for x in _y:
		if not x.playing:
			p = x
			break
		if x.volume_db < p.volume_db:      # se roba la voz más floja
			p = x
	p.stream = s
	p.volume_db = linear_to_db(vol)
	p.pitch_scale = tono if MOMENTOS.has(n) else tono * randf_range(.96, 1.04)
	p.play()


## Efecto situado en el mundo.
func en(n: String, pos: Vector3, vol := 1.0, tono := 1.0, minimo := .05) -> void:
	var dx := pos.x - oido.x
	var dz := pos.z - oido.z
	vol *= clampf(1.15 - Vector2(dx, dz).length() / 20.0, 0.0, 1.0)
	var s := _escoge(n, vol, minimo)
	if s == null:
		return
	var p := _v[0]
	for x in _v:
		if not x.playing:
			p = x
			break
		if x.volume_db < p.volume_db:
			p = x
	var z := get_viewport().get_visible_rect().size
	p.position = z * .5 + Vector2(clampf((dx - dz) * .7071 / 13.0, -1.0, 1.0) * z.x * .5, 0)
	p.stream = s
	p.volume_db = linear_to_db(vol) + 6.0   # el paneo reparte la señal entre los dos lados
	p.pitch_scale = tono * randf_range(.95, 1.05)
	p.play()


# ───────────────────────── música ─────────────────────────
func _ruta(clave: String) -> String:
	var c: String = ALIAS.get(clave, clave)
	if clave != "" and not ResourceLoader.exists(MUS + c + ".res"):
		c = "jefe_region" if clave.begins_with("jefe") else ""
	return MUS + c + ".res" if c != "" else ""


func musica(clave: String, fundido := 1.6) -> void:
	if clave == _clave:
		return
	var a := _mus[_lado]
	if _clave in FONDO:
		_sigue[_clave] = [a.get_playback_position() if a.playing else 0.0, Time.get_ticks_msec()]
	_clave = clave
	_fund = fundido
	_descansa = -1.0
	if _tw:
		_tw.kill()
	if a.playing:
		_tw = create_tween()
		_tw.tween_property(a, "volume_db", -50.0, fundido)
		_tw.tween_callback(a.stop)
	_pide = _ruta(clave)
	if _pide != "":
		ResourceLoader.load_threaded_request(_pide)


func _process(d: float) -> void:
	if _pide != "":
		match ResourceLoader.load_threaded_get_status(_pide):
			ResourceLoader.THREAD_LOAD_LOADED:
				var s: AudioStream = ResourceLoader.load_threaded_get(_pide)
				_pide = ""
				_empieza(s)
			ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				pass
			_:
				_pide = ""
	elif _descansa > 0.0:
		_descansa -= d
		if _descansa <= 0.0 and _mus[_lado].stream:
			_mus[_lado].volume_db = _nivel()
			_mus[_lado].play()


func _nivel() -> float:
	return -4.0 if _clave in FONDO else float(GANANCIA.get(ALIAS.get(_clave, _clave), 0.0))


func _empieza(s: AudioStream) -> void:
	_lado = 1 - _lado
	var b := _mus[_lado]
	var de := 0.0
	var g: Array = _sigue.get(_clave, [])
	if not g.is_empty() and Time.get_ticks_msec() - int(g[1]) < 240000 and float(g[0]) < s.get_length() - 8.0:
		de = float(g[0])
	b.stream = s
	b.volume_db = -36.0 if de > 0.0 or _fund > 1.0 else _nivel() - 8.0
	b.play(de)
	create_tween().tween_property(b, "volume_db", _nivel(), maxf(.4, _fund if de > 0.0 else _fund * .5)).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_EXPO)


## Las piezas de fondo no se repiten sin fin: un rato de silencio y vuelta a empezar.
func _acaba(i: int) -> void:
	if i == _lado and _clave != "" and _pide == "":
		_descansa = randf_range(16.0, 38.0)


## La música deja sitio durante unos segundos.
func _aparta(seg: float) -> void:
	if _tw_g:
		_tw_g.kill()
	_tw_g = create_tween()
	var f := func(x: float) -> void:
		_baja = x
		_volumen()
	_tw_g.tween_method(f, _baja, -9.0, .12)
	_tw_g.tween_interval(maxf(.1, seg - .8))
	_tw_g.tween_method(f, -9.0, 0.0, 1.4)


# ───────────────────────── ambiente ─────────────────────────
func ambiente(clave: String, fundido := 2.5) -> void:
	if clave == _amb_c:
		return
	_amb_c = clave
	var a := _amb[_lado_a]
	_lado_a = 1 - _lado_a
	var b := _amb[_lado_a]
	if _tw_a:
		_tw_a.kill()
	_tw_a = create_tween().set_parallel()
	if a.playing:
		_tw_a.tween_property(a, "volume_db", -50.0, fundido)
		_tw_a.tween_callback(a.stop).set_delay(fundido)
	b.stop()
	var r := FX + "amb_" + clave + ".res"
	if clave != "" and ResourceLoader.exists(r):
		b.stream = load(r)
		b.volume_db = -40.0
		b.play()
		_tw_a.tween_property(b, "volume_db", 0.0, fundido).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_EXPO)


## Para las pruebas: qué suena ahora.
func estado() -> Dictionary:
	var m := _mus[_lado]
	return {"musica": _clave, "suena": m.playing, "seg": m.get_playback_position() if m.playing else 0.0, "ambiente": _amb_c, "amb": _amb[_lado_a].playing, "descansa": _descansa}
