extends Node
## Música con fundidos y efectos con voces reutilizadas. Los efectos del mundo se atenúan con la distancia al héroe.

const CARPETA := "res://arte/son/"
const VOCES := 14

var oido := Vector3.ZERO                 ## dónde está el héroe
var _v: Array[AudioStreamPlayer] = []
var _uso := {}                           ## nombre → instante del último uso (evita el efecto ametralladora)
var _s := {}
var _mus: Array[AudioStreamPlayer] = []
var _lado := 0
var _clave := ""
var _tw: Tween


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for n in ["Musica", "Efectos"]:
		AudioServer.add_bus()
		var i := AudioServer.bus_count - 1
		AudioServer.set_bus_name(i, n)
		AudioServer.set_bus_send(i, "Master")
	for i in VOCES:
		var p := AudioStreamPlayer.new()
		p.bus = "Efectos"
		add_child(p)
		_v.append(p)
	for i in 2:
		var p := AudioStreamPlayer.new()
		p.bus = "Musica"
		add_child(p)
		_mus.append(p)
	Config.cambio.connect(func(k: String) -> void:
		if k in ["musica", "efectos"]:
			_volumen())
	_volumen()


func _volumen() -> void:
	for q in [["Musica", "musica"], ["Efectos", "efectos"]]:
		var i := AudioServer.get_bus_index(q[0])
		var v := float(Config.v(q[1]))
		AudioServer.set_bus_volume_db(i, linear_to_db(maxf(v * v, .0001)))
		AudioServer.set_bus_mute(i, v < .01)


## Variantes «nombre», «nombre_2», «nombre_3»…
func _variantes(n: String) -> Array:
	if not _s.has(n):
		var l := []
		for k in ["", "_2", "_3", "_4"]:
			var r: String = CARPETA + n + k + ".ogg"
			if ResourceLoader.exists(r):
				l.append(load(r))
		_s[n] = l
	return _s[n]


func hay(n: String) -> bool:
	return not _variantes(n).is_empty()


func toca(n: String, vol := 1.0, tono := 1.0, minimo := .05) -> void:
	var l := _variantes(n)
	if l.is_empty() or vol < .02:
		return
	var t := Time.get_ticks_msec() / 1000.0
	if t - float(_uso.get(n, -9.0)) < minimo:
		return
	_uso[n] = t
	var p: AudioStreamPlayer = null
	for x in _v:
		if not x.playing:
			p = x
			break
	if p == null:  # se roba la voz más floja
		p = _v[0]
		for x in _v:
			if x.volume_db < p.volume_db:
				p = x
	p.stream = l[randi() % l.size()]
	p.volume_db = linear_to_db(vol)
	p.pitch_scale = tono * randf_range(.95, 1.05)
	p.play()


## Efecto situado en el mundo.
func en(n: String, pos: Vector3, vol := 1.0, tono := 1.0, minimo := .05) -> void:
	var d := Vector2(pos.x - oido.x, pos.z - oido.z).length()
	toca(n, vol * clampf(1.15 - d / 20.0, 0.0, 1.0), tono, minimo)


func musica(clave: String, fundido := 1.6) -> void:
	if clave == _clave:
		return
	_clave = clave
	var s: AudioStream = null
	var r := CARPETA + "mus_" + clave + ".ogg"
	if clave != "" and ResourceLoader.exists(r):
		s = load(r)
		if s is AudioStreamOggVorbis:
			s.loop = true
	var a := _mus[_lado]
	_lado = 1 - _lado
	var b := _mus[_lado]
	if _tw:
		_tw.kill()
	_tw = create_tween().set_parallel()
	_tw.tween_property(a, "volume_db", -50.0, fundido)
	_tw.chain().tween_callback(a.stop)
	if s:
		b.stream = s
		b.volume_db = -40.0
		b.play()
		_tw.set_parallel()
		create_tween().tween_property(b, "volume_db", 0.0, fundido).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_EXPO)
	else:
		b.stop()
