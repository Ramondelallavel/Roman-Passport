class_name Fichas
extends RefCounted
## Ventanas que explican una cosa al tocarla: un material, una moneda, un cofre, un aura o un arma con nombre propio.


## De dónde sale un objeto con nombre propio.
static func procede(src: String) -> String:
	var a := src.get_slice(":", 0)
	var b := src.get_slice(":", 1)
	match a:
		"boss":
			return "En poder %s" % Datos.con("de", Datos.jefes.get(b, {"name": "un jefe"}))
		"mundo":
			return "Puede aparecer en cualquier rincón %s" % Datos.con("de", Datos.reg.get(b, {"name": "Ardehm"}))
		"mazmorra":
			return "Jefes de mazmorra, desde la dificultad %s" % Datos.difs[clampi(int(b) - 1, 0, 4)].name
		"infernal":
			return "Mazmorras y jefes de región en Infernal y Apocalipsis"
		"secreto":
			return "Secretos y jefes secretos"
		"ancestral":
			return "Jefes secretos, la Fosa Infinita, Infernal y Apocalipsis… o el ritual de la Forja"
	return ""


static func _titulo(k: String) -> Array:   ## [nombre, bajo el nombre, color, texto, procedencia]
	if Datos.materiales.has(k):
		var m: Dictionary = Datos.materiales[k]
		return [m.name, "Material" + (" · " + String(Datos.reg[m.reg].name) if m.get("reg", "") != "" and Datos.reg.has(m.reg) else ""), Datos.rareza_c(int(m.get("tier", 1))), m.get("desc", ""), m.get("src", "")]
	if Datos.monedas.has(k):
		return [Datos.monedas[k].name, "Moneda", Ui.ORO, Datos.monedas[k].desc, ""]
	if k.begins_with("g_"):
		var g: Dictionary = Datos.gemas[k.get_slice(":", 0)]
		var q := int(k.get_slice(":", 1))
		return [Ui.nombre_de(k), "Gema", Color(g.color).lerp(Color.WHITE, .3), "[b]%s[/b] engastada en un hueco de tu equipo." % Ficha.linea(g.stat, float(g.v[q])), "Jefes, cofres y vetas. Tres iguales se funden en una mejor."]
	if k.begins_with("cofre:"):
		var c: Dictionary = Datos.cofres[k.get_slice(":", 1)]
		var t := "%s objetos%s, oro y %d materiales." % ["%d" % int(c.n[0]) if int(c.n[0]) == int(c.n[1]) else "De %d a %d" % [int(c.n[0]), int(c.n[1])], " de rareza %s o mejor (uno, al menos, %s)" % [Datos.rareza_n(int(c.minrar) - 1).to_lower(), Datos.rareza_n(int(c.minrar)).to_lower()] if c.has("minrar") else "", int(c.mats)]
		if c.has("gemas"):
			t += " Entre %d y %d Gemas del Eclipse." % [int(c.gemas[0]), int(c.gemas[1])]
		if c.has("uniq"):
			t += " Puede guardar un objeto único."
		if c.get("key", "") != "":
			t += "\nSe abre con [b]%s[/b]." % Ui.nombre_de(c.key)
		return [c.name, "Cofre", Datos.rareza_c(int(Premio.COFRE_R.get(k.get_slice(":", 1), 1))), t, ""]
	if k.begins_with("cos:"):
		var a: Dictionary = Datos.cosmeticos[k.get_slice(":", 1)]
		return [a.name, "Aura", Color(a.color).lerp(Color.WHITE, .3), a.desc, ""]
	if k.begins_with("titulo:"):
		var a: Dictionary = Datos.titulos[k.get_slice(":", 1)]
		return [a.name, "Título", Color(a.color).lerp(Color.WHITE, .3), a.desc, ""]
	return []


## Abre la explicación de una entrada de Rejilla (usa `it`, `ic`, `t`, `r` y `txt`).
static func cosa(x: Dictionary) -> void:
	var k := String(x.get("it", ""))
	if Datos.objetos.has(k):
		objeto(k, int(x.get("r", Datos.objetos[k].get("rar", 0))))
		return
	var i := _titulo(k)
	if i.is_empty():
		if x.get("txt", "") != "":
			Ui.aviso(x.txt, "aviso", x.ic if not String(x.get("ic", "g:")).begins_with("g:") else "")
		return
	Sonido.toca("clic")
	var d := Ui.dialogo("", 480, true)
	var f := Ui.fil(14)
	var r := Rejilla.new(92, 1)
	r.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r.pon([{"ic": x.ic, "t": x.get("t", Color.WHITE), "r": x.get("r", -1)}])
	f.add_child(r)
	var c := Ui.col(0)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	c.add_child(Ui.parrafo(i[0], 22, (i[2] as Color).lerp(Color.WHITE, .2), Ui.titular))
	c.add_child(Ui.t(i[1], 16, Ui.SUAVE))
	if Datos.materiales.has(k) or Datos.monedas.has(k) or k.begins_with("g_"):
		c.add_child(Ui.t("Tienes %s" % Datos.miles(Ui.tengo(k)), 17, Ui.TXT, Ui.gorda))
	f.add_child(c)
	d[1].add_child(f)
	d[1].add_child(Ui.rico(i[3], 17))
	if i[4] != "":
		var p := Ui.fil(8)
		p.add_child(Ui.ico("g:lupa", 20, Ui.SUAVE))
		p.add_child(Ui.parrafo(i[4], 16, Ui.SUAVE))
		d[1].add_child(p)
	_cierra(d)


static func _cierra(d: Array) -> void:
	var b := Ui.b("Cerrar", "gris", func() -> void: Ui.quita_dialogo(d[0]), 18)
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	b.custom_minimum_size.x = 180
	d[1].add_child(b)


## Un arma, armadura o joya del catálogo, sin tirada concreta.
static func objeto(def: String, rar := -1) -> void:
	var o: Dictionary = Datos.objetos.get(def, {})
	if o.is_empty():
		return
	Sonido.toca("clic")
	if rar < 0:
		rar = int(o.get("rar", 0))
	var clase: String = Sesion.heroe().get("cls", "")
	var d := Ui.dialogo("", 600, true)
	var c := Datos.rareza_c(rar)
	var f := Ui.fil(14)
	var h := Ui.col(1)
	h.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_child(Ui.parrafo(o.name, 24, c.lerp(Color.WHITE, .3), Ui.titular))
	h.add_child(Ui.parrafo("%s · %s" % [Datos.rareza_n(rar), Ficha.clase_de(def)], 16, Ui.SUAVE))
	h.add_child(Ui.t("Nivel de objeto %d%s" % [int(o.get("ilvl", 1)), " o más" if o.get("uniq", false) else ""], 15, Ui.TENUE))
	if clase != "" and not Aspecto.puede(clase, def):
		var q: String = o.get("cls", "") if o.get("cls") != null else ""
		h.add_child(Ui.t("Solo para %s" % Datos.clases[q].name if q != "" else "Tu clase no puede llevarlo", 15, Ui.MAL))
	f.add_child(h)
	f.add_child(Ficha.Joya.new(Aspecto.icono(def, rar, clase), rar, 0, 130))
	d[1].add_child(f)
	var l := Ui.col(5)
	if o.get("fix") is Dictionary:
		for s: String in o.fix:
			l.add_child(Ui.t(Ficha.linea(s, float(o.fix[s])), 17, Ficha.NARANJA))
	if o.get("pow") is Dictionary:
		var p := Ui.col(2)
		p.add_child(Ui.t(o.pow.name, 19, Ficha.NARANJA, Ui.titular))
		p.add_child(Ui.parrafo(o.pow.txt, 16))
		l.add_child(Ui.panel("Hundido", p))
	if o.has("set"):
		for s: Dictionary in Datos.bruto.objetos.sets:
			if s.id == o.set:
				l.add_child(Ui.t("Conjunto: %s" % s.name, 17, Color("#8fe39a"), Ui.gorda))
				for n in s.b:
					var b: Dictionary = s.b[n]
					var t: String = Ficha.mods(b.mods) if b.has("mods") else "%s. %s" % [b.get("name", ""), b.get("txt", "")]
					l.add_child(Ui.parrafo("(%s) %s" % [n, t], 15, Ui.SUAVE))
	if o.get("lore", "") != "":
		l.add_child(Ui.parrafo("«%s»" % o.lore, 16, Color("#b9a988"), Ui.cursiva))
	if o.get("src", "") != "":
		var p := Ui.fil(8)
		p.add_child(Ui.ico("g:lupa", 20, Ui.SUAVE))
		p.add_child(Ui.parrafo(procede(o.src), 16, Ui.SUAVE))
		l.add_child(p)
	d[1].add_child(l)
	_cierra(d)
