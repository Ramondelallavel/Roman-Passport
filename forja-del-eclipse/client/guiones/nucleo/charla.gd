extends Node
## Conversaciones: el canal del mundo, el del gremio y los mensajes privados entre amigos.
## El servidor firma cada mensaje (nombre, clase, nivel, gremio y título); aquí solo se guardan y se cuentan.

signal nueva(k: String, l: Dictionary)
signal cambia

const TOPE := 80

var canales := {}              ## «mundo», «gremio» o uid → {id, l: líneas, n: sin leer, t: título, u}
var mirando := ""              ## canal abierto en pantalla: no acumula «sin leer»
var _gremio := ""
var _en_ello := {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Red.charla.connect(_llega)
	Red.vuelta.connect(entra)
	Red.aviso.connect(func(c: int, d: Variant) -> void:
		if c == -1 and d is Dictionary and d.u != "":
			_escriben(d.u, d.n))
	Sesion.cambia.connect(func(q: Dictionary) -> void:
		if q.has("gremio"):
			_une_gremio())


func vacia() -> void:
	canales.clear()
	_gremio = ""
	_en_ello.clear()
	cambia.emit()


## Al entrar en la cuenta y tras cada corte: vuelve a unirse a los canales abiertos.
func entra() -> void:
	if not Config.v("chat") or not Sesion.dentro():
		return
	_une("mundo", "mundo", 1, "Mundo")
	_gremio = ""
	_une_gremio()
	for k: String in canales.keys():
		if canales[k].get("u", "") != "":
			_une(k, k, 2, canales[k].t)


	for p: Array in await Red.pendientes():
		_escriben(p[0], p[1])


## Un amigo ha abierto una conversación: se une al canal y se marca como pendiente.
func _escriben(uid: String, nick: String) -> void:
	if canales.has(uid) or not Config.v("chat"):
		return
	if await _une(uid, uid, 2, nick, true) and uid != mirando:
		var l: Array = canales[uid].l
		if l.is_empty() or l.back().u == Red.uid:
			return
		canales[uid].n = maxi(1, int(canales[uid].n))
		cambia.emit()
		Ui.aviso("%s te ha escrito" % nick, "aviso", "me_chat")


func _une_gremio() -> void:
	if not Config.v("chat") or not Red.vivo():
		return
	var g: Variant = Sesion.E.get("gremio")
	var id: String = g.get("id", "") if g is Dictionary else ""
	if id == _gremio:
		return
	_gremio = id
	if id == "":
		canales.erase("gremio")
		cambia.emit()
	else:
		canales.erase("gremio")
		_une("gremio", "g." + id, 1, "Gremio")


## Abre (o recupera) la conversación privada con un amigo.
func privada(uid: String, nick: String) -> bool:
	if canales.has(uid) and canales[uid].id != "":
		return true
	return await _une(uid, uid, 2, nick)


func _une(k: String, destino: String, tipo: int, titulo: String, callado := false) -> bool:
	if _en_ello.has(k):
		return false
	_en_ello[k] = 1
	var x := await Red.canal(destino, tipo)
	_en_ello.erase(k)
	if not x.ok or not x.r is Dictionary:
		if tipo == 2 and not callado:
			Ui.aviso(x.get("e", "No se puede abrir la conversación"), "error")
		return false
	var q: Variant = x.r.get("channel", x.r)
	var id: String = q.get("id", "") if q is Dictionary else ""
	if id == "":
		return false
	var c: Dictionary = canales.get(k, {"l": [], "n": 0})
	c.id = id
	c.t = titulo
	c.u = k if tipo == 2 else ""
	canales[k] = c
	var h := await Red.historial(id, 40)
	if h.ok and h.r is Dictionary and h.r.get("messages") is Array:
		var l := []
		for m in h.r.messages:
			var y := _linea(m)
			if not y.is_empty():
				l.push_front(y)
		l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.f < b.f)
		c.l = l
	cambia.emit()
	return true


static func _linea(m: Dictionary) -> Dictionary:
	var c: Variant = JSON.parse_string(m.get("content", "null"))
	if not c is Dictionary or not c.has("t") or int(m.get("code", 0)) != 0:
		return {}
	return {"id": m.get("message_id", ""), "u": m.get("sender_id", ""), "n": c.get("n", "?"), "t": c.t, "c": c.get("c", ""), "l": int(c.get("l", 0)), "p": int(c.get("p", 0)),
		"g": c.get("g", ""), "ti": c.get("ti", ""), "f": m.get("create_time", "")}


func _llega(m: Dictionary) -> void:
	var l := _linea(m)
	if l.is_empty():
		return
	for k: String in canales:
		var c: Dictionary = canales[k]
		if c.id != m.get("channel_id", ""):
			continue
		if c.l.any(func(x: Dictionary) -> bool: return x.id == l.id):
			return
		c.l.append(l)
		if c.l.size() > TOPE:
			c.l.pop_front()
		if k != mirando and l.u != Red.uid:
			c.n = int(c.n) + 1
		nueva.emit(k, l)
		return


func di(k: String, txt: String) -> bool:
	txt = txt.strip_edges()
	if txt == "":
		return false
	if not canales.has(k):
		Ui.aviso("Esa conversación no está abierta", "error")
		return false
	var x := await Red.escribe(canales[k].id, txt.left(200))
	if not x.ok:
		Ui.aviso(x.e, "error")
	return x.ok


func leido(k: String) -> void:
	if canales.has(k) and int(canales[k].n) > 0:
		canales[k].n = 0
		cambia.emit()


## Mensajes sin leer que merecen un aviso: gremio y privados.
func sin_leer() -> int:
	var n := 0
	for k: String in canales:
		if k != "mundo":
			n += int(canales[k].n)
	return n


## Últimas líneas de los canales abiertos, para la tira del campamento.
func ultimas(n: int) -> Array:
	var l := []
	for k: String in canales:
		for x: Dictionary in canales[k].l.slice(-n):
			l.append([k, x])
	l.sort_custom(func(a: Array, b: Array) -> bool: return a[1].f < b[1].f)
	return l.slice(-n)
