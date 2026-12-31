class_name Guia
extends RefCounted
## Hacia dónde ir para avanzar en una misión dentro de la región actual.

static func _poi(m: Dictionary, k: String, id := "") -> Vector2:
	var l: Variant = m.get("poi")
	for q in (l if l is Array else []):
		if q.k == k and (id == "" or q.get("id", "") == id):
			return Vector2(q.x, q.y)
	return Vector2.INF


## Lugar de la región cuyo nivel se parece más al pedido.
static func _nivel(m: Dictionary, lvl: float) -> Vector2:
	var o := Vector2.INF
	var mejor := 1e9
	for q in m.get("poi", []):
		if q.k == "lugar" and int(q.get("i", 0)) > 0:
			var d := absf(float(q.get("l", 1)) - lvl)
			if d < mejor:
				mejor = d
				o = Vector2(q.x, q.y)
	return o


static func _herrera(m: Dictionary) -> Vector2:
	for q in m.get("poi", []):
		if q.k == "npc" and Datos.npcs.get(q.get("id", ""), {}).get("role", "") == "herrera":
			return Vector2(q.x, q.y)
	return Vector2.INF


## Punto del siguiente paso, o INF si no está en esta región o no tiene un sitio fijo.
static func busca(q: Dictionary, h: Dictionary, p: Partida) -> Vector2:
	var m := p.mapa
	var reg: String = p.destino.get("ref", "")
	if not m.get("poi") is Array:
		return Vector2.INF
	if Progreso.estado(q, h) == "lista":
		return _poi(m, "npc", q.npc)
	var mis: Variant = h.get("mis")
	var pr: Array = mis.get(q.id, []) if mis is Dictionary else []
	for i in q.obj.size():
		var o: Dictionary = q.obj[i]
		if i < pr.size() and float(pr[i]) >= float(o.n):
			continue
		var id: String = o.get("id", "")
		var r := Vector2.INF
		match o.t:
			"visit":
				if id.get_slice(":", 0) == reg:
					r = _poi(m, "lugar", id)
			"kill":
				var d: Dictionary = Datos.mobs.get(id, {})
				if d.is_empty() or d.get("reg", reg) == reg:
					r = _cerca(p, id)
					if r == Vector2.INF and q.reg == reg:
						r = _nivel(m, q.lvl)
			"dungeon":
				r = _poi(m, "mazmorra", id if not id in ["any", ""] else "")
			"arena":
				r = _poi(m, "arena", id if not id in ["any", ""] else "")
			"boss":
				r = _poi(m, "altar", id if not id in ["any", "", "kind:region"] else "")
			"world":
				r = _poi(m, "mundial", id if not id in ["any", ""] else "")
			"forge", "plus":
				r = _herrera(m)
		if r != Vector2.INF:
			return r
	return Vector2.INF


## El enemigo pedido más cercano entre los que están a la vista.
static func _cerca(p: Partida, id: String) -> Vector2:
	var o := Vector2.INF
	var mejor := 1e9
	var yo := p.pos_heroe()
	for u: Unidad in p.unidades.values():
		if u.muerto or u.oculto or not u.enemigo_de(p.equipo) or u.tipo != Unidad.BICHO:
			continue
		if id == "elite" and u.elites.is_empty() or id.begins_with("fam:") and u.datos.get("fam", "") != id.substr(4) or Datos.mobs.has(id) and u.def != id:
			continue
		var d := u.srv.distance_to(yo)
		if d < mejor:
			mejor = d
			o = u.srv
	return o
