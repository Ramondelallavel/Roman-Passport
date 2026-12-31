class_name Amigos
extends RefCounted
## Lista de amigos, recordada unos segundos para no pedirla en cada pantalla.
## Estados: 0 amigo · 1 solicitud enviada · 2 solicitud recibida · 3 bloqueado.

static var l: Array = []
static var _t := -1000000


static func pide(ya := false) -> bool:
	if not ya and Time.get_ticks_msec() - _t < 12000:
		return true
	var x := await Red.llama("amigos")
	if x.ok:
		l = x.r if x.r is Array else []
		_t = Time.get_ticks_msec()
	return x.ok


static func olvida() -> void:
	_t = -1000000


static func vacia() -> void:
	l = []
	olvida()


static func de(uid: String) -> Dictionary:
	for a: Dictionary in l:
		if a.u == uid:
			return a
	return {}


static func es(uid: String) -> bool:
	var a := de(uid)
	return not a.is_empty() and int(a.st) == 0


static func con_estado(st: int) -> Array:
	return l.filter(func(a: Dictionary) -> bool: return int(a.st) == st)


## Solicitudes por responder.
static func por_responder() -> int:
	return con_estado(2).size()
