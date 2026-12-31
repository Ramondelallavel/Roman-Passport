class_name Viaje
extends RefCounted
## Pide sitio en una partida y entra en ella. Un destino es {modo, ref, dif, piso, con, priv}.

const NOMBRE := {"region": "Explorar", "mazmorra": "Mazmorra", "altar": "Jefe de región", "secreto": "Jefe secreto", "evento": "Jefe de evento",
	"mundial": "Jefe mundial", "gremio": "Jefe de gremio", "arena": "Arena de supervivencia", "fosa": "Fosa Infinita", "jcj": "Coliseo"}
const ICONO := {"region": "me_mapa", "mazmorra": "me_mazmorra", "altar": "me_jefe", "secreto": "me_jefe", "evento": "me_evento",
	"mundial": "me_mundial", "gremio": "me_gremio", "arena": "me_arena", "fosa": "me_fosa", "jcj": "me_pvp"}

static var _pide := false


## ¿Se decide entre todos en la sala? Explorar una región es siempre cosa de cada uno.
static func en_grupo() -> bool:
	return Grupo.dentro() and Grupo.ms.size() > 1


static func a(d: Dictionary) -> bool:
	if _pide:
		return false
	if en_grupo() and d.modo != "region":
		if not Grupo.soy_jefe():
			Ui.aviso("El líder del grupo elige la próxima partida", "aviso")
			return false
		Grupo.ordena({"k": "act", "d": d})
		Ui.abre("multijugador")
		return false
	_pide = true
	Ui.ocupa(1)
	var x := await Red.llama("jugar", d)
	Ui.ocupa(-1)
	if not x.ok and x.c == "ocupado":
		var i := await Ui.pregunta("Partida en curso", "Tienes una partida a medias. ¿Quieres volver a ella o abandonarla?", ["Volver a ella", "Abandonarla"], ["oro", "rojo"])
		if i < 0:
			_pide = false
			return false
		Ui.ocupa(1)
		if i == 0:
			x = await Red.llama("vuelve")
			if x.ok:
				x.r = x.r.get("partida")
		else:
			d = d.duplicate()
			d.fuerza = true
			x = await Red.llama("jugar", d)
		Ui.ocupa(-1)
	_pide = false
	if not x.ok:
		Ui.aviso(x.e, "error")
		return false
	if not x.r is Dictionary:
		Ui.aviso("Aquella partida ya ha terminado", "aviso")
		return false
	Sesion.entra_en.emit(x.r)
	return true


## Nombre de un destino: «Guarida de Colmillo · Pesadilla».
static func dice(d: Variant) -> String:
	if not d is Dictionary or d.get("modo", "") == "":
		return "Por elegir"
	var ref: String = d.get("ref", "")
	var n := Datos.lugar(d.modo, ref)
	if n == "":
		n = NOMBRE.get(d.modo, "")
	if d.modo == "fosa":
		return "Fosa Infinita · piso %d" % maxi(1, int(d.get("piso", 1)))
	var k := int(d.get("dif", 0))
	return "%s · %s" % [n, Datos.difs[k].name] if k > 0 else n


## Retrato o icono que representa el destino.
static func cara(d: Variant) -> String:
	if not d is Dictionary or d.get("modo", "") == "":
		return "me_mapa"
	var j := ""
	match d.modo:
		"mazmorra":
			j = Datos.mazmorras.get(d.ref, {}).get("boss", "")
		"altar", "secreto", "evento", "mundial", "gremio":
			j = d.ref
	return "r_" + j if j != "" and Ui.hay("r_" + j) else String(ICONO.get(d.modo, "me_mapa"))
