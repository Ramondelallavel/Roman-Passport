class_name Progreso
extends RefCounted
## Consultas sobre misiones, encargos y objetivos: qué se puede aceptar, qué falta y cómo se describe.

const FORJA := {"mejorar": "Mejora %s en la forja", "desguazar": "Desguaza %s", "encantar": "Encanta %s", "fusionar": "Fusiona %s", "engarzar": "Engarza %s", "refundir": "Refunde %s", "gema": "Combina gemas %s"}
const ESTAD := {"quiebres": "Rompe la guardia de %d enemigos", "esquivas_perfectas": "Esquiva a la perfección %d ataques", "criticos": "Asesta %d golpes críticos", "oro": "Consigue %d de oro", "reanimar": "Reanima a aliados %d veces"}
const FAMILIA := {"bestia": "bestias", "no-muerto": "no-muertos", "humanoide": "humanoides", "elemental": "elementales", "demonio": "demonios", "constructo": "constructos", "dragon": "dragones", "planta": "plantas", "aberracion": "aberraciones", "espiritu": "espíritus"}


static func _veces(n: int) -> String:
	return "una vez" if n == 1 else "%d veces" % n


## Frase de un objetivo.
static func objetivo(o: Dictionary) -> String:
	var n := int(o.get("n", 1))
	var id: String = o.get("id", "")
	match o.t:
		"kill":
			if id == "elite":
				return "Derrota enemigos de élite"
			if id.begins_with("fam:"):
				return "Derrota " + FAMILIA.get(id.substr(4), id.substr(4))
			if Datos.mobs.has(id):
				return "Derrota: " + Datos.mobs[id].name
			return "Derrota enemigos"
		"visit":
			var r: Dictionary = Datos.reg.get(id.get_slice(":", 0), {})
			var l: Array = r.get("places", [])
			var i := id.get_slice(":", 1).to_int()
			return "Llega a: " + (String(l[i]) if i < l.size() else r.get("name", id))
		"dungeon":
			var d := int(o.get("diff", 0))
			var s: String = "Completa mazmorras" if id in ["any", ""] else "Completa: " + Datos.mazmorras.get(id, {}).get("name", id)
			if d > 0:
				s += " (%s o más)" % Datos.difs[mini(d, 4)].name
			return s
		"boss":
			if id == "kind:region":
				return "Derrota jefes de región"
			return "Derrota jefes" if id in ["any", ""] else "Vence " + Datos.con("a", Datos.jefes.get(id, {"name": id}))
		"world":
			return "Participa contra jefes mundiales" if id in ["any", ""] else "Vence " + Datos.con("a", Datos.jefes.get(id, {"name": id}))
		"collect":
			return "Reúne: " + Ui.nombre_de(id)
		"chest":
			return "Abre cofres"
		"node":
			return "Recolecta vetas y plantas"
		"arena":
			return "Supera: " + Datos.arenas.get(id, {}).get("name", "una arena")
		"wave":
			return "Resiste oleadas en las arenas"
		"event":
			return "Completa sucesos" if id in ["any", ""] else "Completa sucesos " + Datos.con("en", Datos.reg.get(id, {"name": id}))
		"forge":
			return (FORJA.get(id, "Usa la forja %s") % _veces(n))
		"equip":
			return "Equípate con piezas " + {"epica": "épicas", "legendaria": "legendarias", "mitica": "míticas", "ancestral": "ancestrales"}.get(id, id)
		"plus":
			return "Mejora un objeto a +%d" % n
		"coop":
			return "Juega partidas en grupo"
		"pvp":
			return "Gana combates en el Coliseo" if id == "win" else "Combate en el Coliseo"
		"abyss":
			return "Desciende pisos de la Fosa Infinita"
		"guild":
			return "Suma puntos para tu gremio"
		"guildboss":
			return "Ataca a un jefe de gremio"
		"daily":
			return "Completa encargos diarios"
		"stat":
			return (ESTAD[id] % n) if ESTAD.has(id) else id
	return str(o.t)


static func completa(q: Dictionary, p: Array) -> bool:
	for i in q.obj.size():
		if i >= p.size() or float(p[i]) < float(q.obj[i].n):
			return false
	return true


## Estado de una misión: hecha, lista (para cobrar), activa, libre (se puede aceptar) o cerrada.
static func estado(q: Dictionary, h: Dictionary) -> String:
	if h.is_empty():
		return "cerrada"
	if Sesion._l(h, "hec").has(q.id):
		return "hecha"
	var mis: Variant = h.get("mis")
	if mis is Dictionary and mis.has(q.id):
		return "lista" if completa(q, mis[q.id]) else "activa"
	if q.get("req", "") != "" and not Sesion._l(h, "hec").has(q.req):
		return "cerrada"
	return "libre" if float(h.lvl) >= float(q.lvl) - 2 else "cerrada"


## Misiones en curso del héroe: la principal primero.
static func activas(h: Dictionary) -> Array:
	var mis: Variant = h.get("mis")
	var l := []
	if mis is Dictionary:
		for id in mis:
			var q: Dictionary = Datos.misiones.get(id, {})
			if not q.is_empty():
				l.append(q)
	l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		if (a.type == "principal") != (b.type == "principal"):
			return a.type == "principal"
		return float(a.lvl) < float(b.lvl))
	return l


## Lo que un personaje tiene para el héroe: 0 nada, 1 misión nueva, 2 lista para cobrar, 3 en curso.
static func de_npc(npc: String, h: Dictionary) -> int:
	var v := 0
	for id in Datos.misiones:
		var q: Dictionary = Datos.misiones[id]
		if q.npc != npc:
			continue
		match estado(q, h):
			"lista":
				return 2
			"libre":
				v = 1
			"activa":
				if v == 0:
					v = 3
	return v


## Líneas de progreso [texto, hecho, total] de una misión activa.
static func lineas(q: Dictionary, h: Dictionary) -> Array:
	var mis: Variant = h.get("mis")
	var p: Array = mis.get(q.id, []) if mis is Dictionary else []
	var l := []
	for i in q.obj.size():
		var o: Dictionary = q.obj[i]
		var n := int(o.n) if o.t != "forge" and o.t != "plus" and o.t != "stat" else int(o.n)
		l.append([objetivo(o), int(p[i]) if i < p.size() else 0, n])
	return l


## Encargos (diarios o semanales) con su ficha: [ficha, progreso, estado 0 en curso · 1 completo · 2 cobrado].
static func tareas(k: String) -> Array:
	var d: Variant = Sesion.doc(k)
	var l := []
	if d is Dictionary and d.get("l") is Array:
		for x in d.l:
			if Datos.tareas.has(x.id):
				l.append([Datos.tareas[x.id], int(x.p), int(x.h)])
	return l


static func texto_tarea(t: Dictionary) -> String:
	return String(t.text).replace("{n}", Datos.miles(t.obj.n))


## Cuántas cosas hay por cobrar en misiones, encargos y logros.
static func por_cobrar() -> int:
	var n := 0
	var h := Sesion.heroe()
	for q in activas(h):
		if estado(q, h) == "lista":
			n += 1
	for k in ["dia", "sem"]:
		for x in tareas(k):
			if x[2] == 1:
				n += 1
	return n


## Experiencia que pide el nivel `l` para pasar al siguiente (la misma cuenta que hace el servidor).
static func xp_para(l: int) -> float:
	var p: Dictionary = Datos.econ.progress
	var v: float = p.xp_a + p.xp_b * pow(l, p.xp_pow)
	if p.xp_k > 0:
		v *= 1.0 + pow(l / float(p.xp_k), p.xp_q)
	return maxf(1.0, round(v / 5.0) * 5.0)
