class_name Premio
extends RefCounted
## Recompensas y costes: qué contienen, cómo se nombran y las filas que los muestran.

const COFRE_R := {"madera": 0, "hierro": 1, "oro": 3, "eclipse": 5, "secreto": 3, "semanal": 4, "temporada": 4, "rango": 5}


static func cosa(k: String, n: Variant) -> Dictionary:
	var x := Rejilla.de_cosa(k, n)
	x.txt = "%s ×%s" % [Ui.nombre_de(k), Datos.miles(n)]
	return x


static func cofre(k: String) -> Dictionary:
	return {"ic": "me_cofres", "r": COFRE_R.get(k, 1), "txt": Datos.cofres.get(k, {}).get("name", "Cofre"), "it": "cofre:" + k}


static func _objeto(i: Dictionary) -> Dictionary:
	var r := int(i.get("rar", 0))
	if i.get("def", "") != "":
		var x := Rejilla.de_def(i.def, r, Sesion.heroe().get("cls", ""))
		x.txt = "%s (%s)" % [Datos.objetos.get(i.def, {}).get("name", "Objeto"), Datos.rareza_n(r).to_lower()]
		return x
	var s: String = i.get("slot", "")
	var n: String = {"": "Objeto", "arma": "Arma", "secundaria": "Mano secundaria", "anillo": "Anillo"}.get(s, s.capitalize())
	return {"ic": {"": "me_equipo", "arma": "bas_" + String(Sesion.heroe().get("cls", "caballero"))}.get(s, "me_equipo"), "r": r, "txt": "%s de rareza %s para tu clase" % [n, Datos.rareza_n(r).to_lower()], "it": "objeto"}


## Contenido de una recompensa ({cur, mat, item, chest, cos, title, slots, charslot, respec, xp, sxp}) como entradas de Rejilla.
static func lista(r: Variant) -> Array:
	var o := []
	if not r is Dictionary:
		return o
	if float(r.get("xp", 0)) > 0:
		o.append({"ic": "st_xp" if Ui.hay("st_xp") else "g:subir", "r": -1, "n": Datos.corto(r.xp), "txt": "%s de experiencia" % Datos.miles(r.xp), "it": "xp"})
	for g in ["cur", "mat"]:
		var d: Variant = r.get(g)
		if d is Dictionary:
			for k: String in d:
				if float(d[k]) > 0:
					o.append(cosa(k, d[k]))
	if r.get("item") is Dictionary:
		o.append(_objeto(r.item))
	if r.get("chest", "") != "":
		o.append(cofre(r.chest))
	if r.get("cos", "") != "":
		var c: Dictionary = Datos.cosmeticos.get(r.cos, {})
		o.append({"ic": "me_apariencia", "t": Color(c.get("color", "#ffffff")).lerp(Color.WHITE, .35), "r": 4, "txt": "Aura: %s" % c.get("name", ""), "it": "cos:" + r.cos})
	if r.get("title", "") != "":
		var t: Dictionary = Datos.titulos.get(r.title, {})
		o.append({"ic": "me_ranking", "t": Color(t.get("color", "#ffffff")).lerp(Color.WHITE, .35), "r": 3, "txt": "Título: %s" % t.get("name", ""), "it": "titulo:" + r.title})
	if int(r.get("slots", 0)) > 0:
		o.append({"ic": "me_bolsa", "r": 2, "n": "+%d" % int(r.slots), "txt": "+%d huecos de bolsa" % int(r.slots), "it": "slots"})
	if int(r.get("charslot", 0)) > 0:
		o.append({"ic": "me_heroes", "r": 3, "n": "+%d" % int(r.charslot), "txt": "+%d ranura de héroe" % int(r.charslot), "it": "charslot"})
	if int(r.get("respec", 0)) > 0:
		o.append({"ic": "me_talentos", "r": 2, "n": "×%d" % int(r.respec), "txt": "Reinicio de talentos", "it": "respec"})
	if float(r.get("sxp", 0)) > 0:
		o.append({"ic": "me_temporada", "r": -1, "n": Datos.corto(r.sxp), "txt": "%s de experiencia de temporada" % Datos.miles(r.sxp), "it": "sxp"})
	return o


static func texto(r: Variant) -> String:
	var l := []
	for x in lista(r):
		l.append(x.txt)
	return " · ".join(l)


## Fila de iconos; al tocar uno se lee qué es.
static func fila(l: Array, lado := 52.0, tope := 0) -> Rejilla:
	var g := Rejilla.new(lado, maxi(1, l.size() if tope == 0 else mini(l.size(), tope)))
	g.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	g.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	g.pon(l)
	g.toca.connect(func(i: int) -> void: Ui.aviso(g.L[i].get("txt", ""), "aviso", g.L[i].ic if not String(g.L[i].ic).begins_with("g:") else ""))
	return g


# ───────────────────────── costes {c: monedas, m: materiales} ─────────────────────────
static func partes(c: Variant) -> Array:
	var o := []
	if c is Dictionary:
		for g in ["c", "m"]:
			var d: Variant = c.get(g)
			if d is Dictionary:
				for k: String in d:
					if float(d[k]) > 0:
						o.append([k, d[k]])
	return o


static func coste(c: Variant, n := 1, lado := 26.0) -> HFlowContainer:
	var f := HFlowContainer.new()
	f.add_theme_constant_override("h_separation", 14)
	f.add_theme_constant_override("v_separation", 4)
	f.mouse_filter = Control.MOUSE_FILTER_IGNORE
	f.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for p in partes(c):
		f.add_child(Ui.coste(p[0], float(p[1]) * n, Ui.tengo(p[0]), lado))
	return f


static func puede(c: Variant, n := 1) -> bool:
	for p in partes(c):
		if Ui.tengo(p[0]) < float(p[1]) * n:
			return false
	return true


## Lo primero que falta, dicho con palabras.
static func falta(c: Variant, n := 1) -> String:
	for p in partes(c):
		var d := float(p[1]) * n - Ui.tengo(p[0])
		if d > 0:
			return "Te faltan %s de %s" % [Datos.miles(d), Ui.nombre_de(p[0])]
	return ""
