class_name Ritmo
extends Node
## Fluidez automática. No hay dos teléfonos iguales y sus características engañan: durante la partida se cuentan las imágenes
## por segundo que salen de verdad y, si faltan, se baja la nitidez del mundo 3D (nunca la de la interfaz). Si bajarla no sirve,
## lo que falta es procesador: se deja como estaba y se limitan las imágenes por segundo, que así salen regulares. Cuando sobra
## fuerza se vuelve a subir. Solo toca lo que el jugador haya dejado en «Automática».

const VENTANA := 2.0                     ## segundos de cada medida
const NITIDEZ := [100, 85, 70, 60, 50]   ## % de resolución del mundo
const TOPES := [60, 45, 30]              ## imágenes por segundo

var activo := false
var nit := 0                             ## escalones de nitidez bajados
var fre := 0                             ## escalones de imágenes por segundo bajados
var cpu := false                         ## bajar la nitidez no ayuda
var agotado := false                     ## ya no queda nada que bajar sin cambiar de calidad
var diario: Array[String] = []           ## lo que ha ido decidiendo, para las pruebas

var _t := 0
var _n := 0
var _gracia := 0
var _mal := 0
var _bien := 0
var _h: Array[float] = []                ## fluidez antes de cada bajada seguida de nitidez
var _prueba := ""                        ## lo último que se subió, por si hay que deshacerlo
var _hace := 0                           ## medidas desde entonces
var _fallos := 0                         ## subidas que hubo que deshacer en esta partida
var _ultimo := false                     ## ya se dio la última oportunidad a la nitidez


# ───────────────────────── valores en uso ─────────────────────────
func _nit0() -> int:
	return [2, 1, 0][Config.calidad()]


func _fre0() -> int:
	return 0 if Config.calidad() >= 1 else 1


func escala() -> int:
	return NITIDEZ[mini(_nit0() + nit, NITIDEZ.size() - 1)]


func tope() -> int:
	return TOPES[mini(_fre0() + fre, TOPES.size() - 1)]


func _auto_nit() -> bool:
	return Config.v("escala") == 0


func _auto_fps() -> bool:
	return Config.v("fps") == 0 and not Config.v("ahorro")


func meta() -> float:
	var r := DisplayServer.screen_get_refresh_rate()
	return minf(Engine.max_fps, r) if r > 20.0 else float(Engine.max_fps)


## Cuánto se puede bajar la nitidez con ese límite de imágenes: antes de un mundo borroso a 60 se prefiere uno nítido a 45.
func _suelo(f: int) -> int:
	var minimo: int = [70, 60, 50][mini(_fre0() + f, 2)] if _auto_fps() else 50
	var k := 0
	while _nit0() + k + 1 < NITIDEZ.size() and NITIDEZ[_nit0() + k + 1] >= minimo:
		k += 1
	return k


# ───────────────────────── medida ─────────────────────────
func arranca() -> void:
	if not OS.has_feature("mobile") and not "ritmo=1" in OS.get_cmdline_user_args():
		return
	var g: Array = Config.v("ritmo")
	if g.size() == 4 and g[0] == Config.calidad():
		nit = g[1]
		fre = g[2]
		cpu = g[3] == 1
	else:
		nit = 0
		fre = 0
		cpu = false
	_mal = 0
	_bien = 0
	_h.clear()
	_prueba = ""
	_fallos = 0
	_ultimo = false
	agotado = false
	activo = true
	_t = 0
	_gracia = 3
	Config.aplica()


func para() -> void:
	if not activo:
		return
	activo = false
	if agotado and Config.v("calidad") < 0 and Config.calidad() > 0:   # en la próxima zona, una calidad menos
		Config.pon("techo", Config.calidad() - 1)
		Config.pon("ritmo", [])
	else:
		Config.pon("ritmo", [Config.calidad(), nit, fre, 1 if cpu else 0])


func _process(_d: float) -> void:
	if not activo:
		return
	var a := Time.get_ticks_usec()
	if _t == 0 or Ui.tapado() or not DisplayServer.window_is_focused():
		_t = a
		_n = 0
		return
	_n += 1
	var s := (a - _t) / 1e6
	if s >= VENTANA:
		if _gracia > 0:                    # al entrar aún se está cargando: no cuenta
			_gracia -= 1
		elif _n >= 4 and s < VENTANA + 1.5 and mira(_n / s):
			Config.aplica()
		_t = a
		_n = 0


## Recibe una medida y decide. Devuelve si ha cambiado algo.
func mira(fps: float) -> bool:
	_hace += 1
	var q := meta()
	if fps < q * .86:
		_bien = 0
		_mal += 1
		if _mal < 2:
			return false
		_mal = 0
		var b := not agotado and _baja(fps)
		if b:
			_apunta(fps, "baja")
		return b
	_mal = 0
	_h.clear()                             # va bien: lo de antes ya no sirve para comparar
	_bien = _bien + 1 if fps > q * .95 else 0
	if _bien >= 12 and _fallos < 2:
		_bien = 0
		if _sube():
			_apunta(fps, "sube")
			return true
	return false


func _apunta(fps: float, que: String) -> void:
	diario.append("%.1f i/s · %s · nitidez %d %% · límite %d%s" % [fps, que, escala(), tope(), " · procesador" if cpu else ""])


func _baja(fps: float) -> bool:
	if _prueba != "":                      # la última subida era demasiado; si ha fallado enseguida, no se vuelve a intentar
		if _prueba == "nit":
			nit += 1
		else:
			fre += 1
		_prueba = ""
		_fallos += 2 if _hace <= 6 else 1
		return true
	if _auto_nit() and not cpu:
		var nulo := not _h.is_empty() and fps < _h[0] * (1.05 if _h.size() == 1 else 1.1)
		if nulo and (_h.size() >= 2 or nit >= _suelo(fre)):   # menos nitidez y apenas se nota: falta procesador
			cpu = true
			nit = maxi(0, nit - _h.size())
			_h.clear()
			_frena(fps)
			return true
		if nit < _suelo(fre):
			_h.append(fps)
			nit += 1
			return true
	_h.clear()
	return _frena(fps)


func _frena(fps: float) -> bool:
	if _auto_fps() and _fre0() + fre < TOPES.size() - 1:
		fre += 1
		return true
	if cpu and _auto_nit() and not _ultimo:   # quizá se juzgó mal: último intento con la nitidez
		_ultimo = true
		cpu = false
		_h = [fps]
		nit += 1
		return true
	agotado = true
	return false


func _sube() -> bool:
	_hace = 0
	if _auto_nit() and nit > 0 and (fre == 0 or nit > _suelo(fre - 1)):
		nit -= 1
		_prueba = "nit"
	elif _auto_fps() and fre > 0:
		fre -= 1
		_prueba = "fre"
	else:
		return false
	return true
