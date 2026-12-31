class_name Destinos
extends RefCounted
## Qué puede jugar ahora mismo el héroe elegido. Lo decide el servidor; aquí se recuerda un momento.

static var d := {}
static var piso := 1
static var _t := -1000000
static var _h := -1


static func pide(ya := false) -> bool:
	var h := int(Sesion.heroe().get("id", 0))
	if not ya and h == _h and Time.get_ticks_msec() - _t < 15000:
		return true
	var x := await Sesion.opera("destinos")
	if not x.ok or not x.r is Dictionary:
		return false
	d = x.r.d if x.r.get("d") is Dictionary else {}
	piso = int(x.r.get("piso", 1))
	_h = h
	_t = Time.get_ticks_msec()
	return true


static func olvida() -> void:
	_t = -1000000


static func de(ref: String) -> Dictionary:
	return d.get(ref, {"ok": false, "por": "", "dif": 0})


static func abierto(ref: String) -> bool:
	return de(ref).get("ok", false)


## ¿Por qué no se puede? (vacío si se puede)
static func por(ref: String, dif := 0) -> String:
	var x := de(ref)
	if not x.get("ok", false):
		return x.por if x.get("por", "") != "" else "Aún no está disponible"
	if dif > int(x.get("dif", 0)):
		var c: Variant = Sesion.E.get("doc", {}).get("clr")
		if not c is Dictionary or int(c.get(ref, 0)) >> (dif - 1) == 0:
			return "Supérala antes en %s" % Datos.difs[dif - 1].name
		return "%s exige nivel %d" % [Datos.difs[dif].name, int(Datos.difs[dif].req.get("lvl", 1))]
	return ""


## ¿Se ha vencido ya con esa dificultad?
static func hecho(ref: String, dif := 0) -> bool:
	var c: Variant = Sesion.E.get("doc", {}).get("clr")
	return c is Dictionary and (int(c.get(ref, 0)) >> dif) & 1 == 1


## Mejor marca en segundos (0 si no hay).
static func marca(clave: String, dif: int) -> float:
	var r: Variant = Sesion.E.get("doc", {}).get("rec")
	return float(r.get("%s:%d" % [clave, dif], 0)) if r is Dictionary else 0.0
