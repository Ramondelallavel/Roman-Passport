extends Node
## Sala del jugador: el grupo de hasta cuatro personas, que se mantiene de una partida a otra.

signal cambia                                     ## miembros, actividad o ajustes
signal charla(uid: String, nick: String, txt: String)
signal gesto(uid: String, i: int)

var run := ""
var cod := ""
var jefe := ""
var publica := false
var act := {}
var maximo := 4
var est := ""                                     ## "" o "inicia"
var ms: Array = []                                ## tarjetas de los miembros (con ok, con, eq, en)
var lineas: Array = []                            ## chat reciente: [uid, nick, texto]
var _pedido := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Red.dato.connect(_dato)
	Red.vuelta.connect(_vuelta)


func dentro() -> bool:
	return run != ""


func soy_jefe() -> bool:
	return dentro() and jefe == Red.uid


func miembro(uid: String) -> Dictionary:
	for m in ms:
		if m.u == uid:
			return m
	return {}


func yo() -> Dictionary:
	return miembro(Red.uid)


## ¿Esta cuenta va conmigo en el grupo?
func es(uid: String) -> bool:
	return uid != "" and uid != Red.uid and not miembro(uid).is_empty()


func vacia() -> void:
	run = ""
	cod = ""
	jefe = ""
	act = {}
	est = ""
	ms = []
	lineas.clear()
	cambia.emit()


func _pasa(x: Variant) -> bool:
	if not x is Dictionary or not x.has("run"):
		return false
	var antes := run
	run = x.run
	cod = x.get("cod", cod)
	var r := await Red.une(run)
	if not r.ok:
		run = antes if antes != x.run else ""
		if run == "":
			vacia()
		Ui.aviso(r.e, "error")
		return false
	cambia.emit()
	return true


## Vuelve a la sala en la que se conserva el sitio.
func retoma(x: Variant) -> void:
	if x is Dictionary and x.get("run", "") != "" and x.run != run:
		await _pasa(x)


func crea(d: Dictionary = {}, pub := false) -> bool:
	if _pedido:
		return false
	_pedido = true
	var r: Variant = await Ui.llama("sala_crea", {"d": d, "pub": pub} if not d.is_empty() else {"pub": pub})
	_pedido = false
	return r != null and await _pasa(r)


func entra(codigo: String) -> bool:
	if _pedido:
		return false
	_pedido = true
	var r: Variant = await Ui.llama("sala_entra", {"cod": codigo.strip_edges().to_upper()})
	_pedido = false
	return r != null and await _pasa(r)


## Une a una sala pública con la misma actividad, o abre una nueva.
func rapida(d: Dictionary) -> bool:
	var r: Variant = await Ui.llama("rapida", {"d": d})
	return r != null and await _pasa(r)


func sal() -> void:
	if not dentro():
		return
	var r := run
	var x := await Red.llama("sala_sale")
	if not x.ok:
		ordena({"k": "salir"})
	Red.deja(r)
	vacia()


func ordena(d: Dictionary) -> void:
	if dentro():
		Red.ordena(run, d)


func _vuelta() -> void:
	if not dentro():
		return
	var x := await Red.une(run)
	if not x.ok and Red.vivo():
		vacia()
		Ui.aviso("La sala se ha cerrado", "aviso")


func _dato(r: String, op: int, b: PackedByteArray) -> void:
	if r != run or op != Red.OP_SALA:
		return
	var j: Variant = JSON.parse_string(b.get_string_from_utf8())
	if not j is Dictionary:
		return
	match j.get("k", ""):
		"sala":
			cod = j.cod
			jefe = j.jefe
			publica = j.pub
			act = j.act
			maximo = int(j.max)
			est = j.get("est", "")
			ms = j.ms if j.ms is Array else []
			cambia.emit()
		"entra":
			Ui.aviso(j.n + " se ha unido al grupo", "bueno")
			Sonido.toca("entra")
		"sale":
			Ui.aviso(j.n + " ha dejado el grupo", "aviso")
		"chat":
			lineas.append([j.u, j.n, j.t])
			if lineas.size() > 60:
				lineas.pop_front()
			charla.emit(j.u, j.n, j.t)
		"gesto":
			gesto.emit(j.u, int(j.a))
		"error":
			Ui.aviso(j.t, "error")
		"fuera":
			vacia()
			if j.get("t", "") != "":
				Ui.aviso(j.t, "aviso")
