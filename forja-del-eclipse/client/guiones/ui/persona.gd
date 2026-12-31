class_name Persona
extends RefCounted
## Otros jugadores en la interfaz: su fila (retrato, nombre, estado) y lo que se puede hacer con ellos.

const MOTIVOS := ["Insultos o acoso", "Trampas", "Nombre inapropiado", "Publicidad o estafa", "Otro"]


static func color(clase: String) -> Color:
	return Datos.CLASE_C.get(clase, Ui.ORO).lerp(Color.WHITE, .35)


## Retrato: con su aspecto real si se conoce; si no, el de su clase.
static func cara(j: Dictionary, lado := 56.0) -> Cara:
	var k: Variant = j.get("look")
	var c: Cara
	if k is Dictionary and k.has("c"):
		c = Cara.heroe(Aspecto.jugador(k), lado, int(j.get("l", 0)))
	else:
		c = Cara.clase(j.get("c", "caballero"), lado, int(j.get("l", 0)))
	return c


## «Aldara · Caballero · Prestigio 2».
static func sub(j: Dictionary) -> String:
	var l := []
	var h: String = j.get("hn", j.get("h", "") if j.get("h") is String else "")
	if h != "":
		l.append(h)
	if Datos.clases.has(j.get("c", "")):
		l.append(Datos.clases[j.c].name)
	if int(j.get("p", 0)) > 0:
		l.append("prestigio %d" % int(j.p))
	return " · ".join(l)


static func hace(seg: float) -> String:
	if seg < 90:
		return "hace un momento"
	if seg < 3600:
		return "hace %d min" % int(seg / 60)
	if seg < 86400:
		return "hace %d h" % int(seg / 3600)
	if seg < 86400 * 60:
		var d := int(seg / 86400)
		return "hace %d día%s" % [d, "" if d == 1 else "s"]
	return "hace %d meses" % int(seg / 86400 / 30)


## Dónde está un amigo conectado, o cuándo se le vio.
static func donde(a: Dictionary) -> String:
	if a.get("on", false):
		var g: Variant = a.get("lugar")
		if g is Dictionary:
			if g.modo == "region":
				return "Explorando " + Datos.lugar("region", g.ref)
			if g.modo != "":
				return "Jugando: " + Viaje.dice({"modo": g.modo, "ref": g.ref})
			return "En una sala"
		return "En el campamento"
	var v := float(a.get("vista", 0))
	return "Desconectado" if v <= 0 else "Visto " + hace(Sesion.ahora() - v)


## Fila de un jugador. `extras` son controles a la derecha; `cb` es lo que pasa al tocarla.
static func fila(j: Dictionary, detalle := "", extras := [], cb := Callable(), luz := -1, lado := 52.0) -> Control:
	var f := Ui.fil(12)
	var c := cara(j, lado)
	c.luz = luz
	c.apagada = luz == 0
	f.add_child(c)
	var t := Ui.col(0)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.alignment = BoxContainer.ALIGNMENT_CENTER
	var n := Ui.fil(7)
	if j.get("jefe", false):
		n.add_child(Ui.ico("g:corona", 21, Color("#ffd24a")))
	var nom := Ui.t(j.get("n", "?"), 19, color(j.get("c", "")) if luz != 0 else Ui.SUAVE, Ui.gorda)
	n.add_child(nom)
	if j.get("g", "") is String and j.get("g", "") != "":
		n.add_child(Ui.t("‹%s›" % j.g, 16, Color("#8cf0a0") if luz != 0 else Ui.TENUE))
	t.add_child(n)
	if detalle == "":
		detalle = sub(j)
	if detalle != "":
		var s := Ui.t(detalle, 15, Ui.SUAVE if luz != 0 else Ui.TENUE)
		s.clip_text = true
		s.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		t.add_child(s)
	f.add_child(t)
	for x: Control in extras:
		x.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		f.add_child(x)
	var b := Button.new()
	b.theme_type_variation = "Fila"
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_filter = Control.MOUSE_FILTER_PASS
	if cb.is_valid():
		b.pressed.connect(func() -> void:
			Sonido.toca("clic")
			cb.call())
	return Contiene.new(b, f, Vector4(10, 5, 10, 5))


# ───────────────────────── acciones ─────────────────────────
## Menú de un jugador. `mas`: [[texto, estilo, callable, icono]] propios de la pantalla (van delante).
static func opciones(uid: String, nick: String, mas := []) -> void:
	if uid == "" or uid == Red.uid:
		Ui.abre("perfil")
		return
	Ui.ocupa(1)
	await Amigos.pide()
	Ui.ocupa(-1)
	var a := Amigos.de(uid)
	var st := int(a.get("st", -1))
	var d := Ui.dialogo(nick, 520)
	var g := Ui.malla(2, 10, 10)
	d[1].add_child(g)
	var l := mas.duplicate()
	l.append(["Ver perfil", "azul", func() -> void: Ui.abre("perfil", {"u": uid}), "g:persona"])
	if not Grupo.es(uid):
		l.append(["Invitar a la sala", "verde", func() -> void: invita(uid, nick), "g:grupo"])
	if st == 0:
		l.append(["Mensaje privado", "azul", func() -> void: Ui.abre("chat", {"con": uid, "n": nick}), "g:chat"])
		l.append(["Quitar de amigos", "gris", func() -> void: quita(uid, nick), "g:no"])
	elif st == 3:
		l.append(["Desbloquear", "gris", func() -> void: _social("amigo_quita", uid, "Ya no está bloqueado"), "g:abierto"])
	elif st == 1:
		l.append(["Retirar solicitud", "gris", func() -> void: _social("amigo_quita", uid, "Solicitud retirada"), "g:no"])
	else:
		l.append(["Aceptar amistad" if st == 2 else "Añadir amigo", "verde" if st == 2 else "azul", func() -> void: pide(uid), "g:amigo"])
	var gr: Variant = Sesion.E.get("gremio")
	if gr is Dictionary and int(gr.get("r", gr.get("rango", 3))) <= 2:
		l.append(["Invitar al gremio", "azul", func() -> void:
			if await Ui.opera("gremio_invita", {"u": uid}) != null:
				Ui.aviso("Invitación enviada a %s" % nick, "bueno"), "g:gremio"])
	if st != 3:
		l.append(["Bloquear", "gris", func() -> void: bloquea(uid, nick), "g:mudo"])
	l.append(["Denunciar", "rojo", func() -> void: denuncia(nick), "g:bandera"])
	for x in l:
		var b := Ui.b(x[0], x[1], func() -> void:
			Ui.quita_dialogo(d[0])
			x[2].call(), 18, x[3])
		b.custom_minimum_size = Vector2(226, 52)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		g.add_child(b)
	var c := Ui.b("Cerrar", "gris", func() -> void: Ui.quita_dialogo(d[0]), 18)
	c.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	c.custom_minimum_size.x = 160
	d[1].add_child(c)


## Invita a la sala; si no hay, abre una.
static func invita(uid: String, nick := "") -> bool:
	if not Grupo.dentro() and not await Grupo.crea():
		return false
	if Grupo.ms.size() >= Grupo.maximo:
		Ui.aviso("La sala está completa", "error")
		return false
	if await Ui.llama("sala_invita", {"u": uid}) == null:
		return false
	Ui.aviso("Invitación enviada" + (" a " + nick if nick != "" else ""), "bueno", "me_grupo")
	return true


static func pide(uid: String) -> bool:
	return await _pide({"u": uid})


static func pide_nombre(nick: String) -> bool:
	return await _pide({"n": nick})


static func _pide(d: Dictionary) -> bool:
	var r: Variant = await Ui.llama("amigo_pide", d)
	if r == null:
		return false
	Ui.aviso("%s y tú ya sois amigos" % r.n if r.get("ya", false) else "Solicitud enviada a %s" % r.n, "bueno", "me_amigos")
	await Amigos.pide(true)
	Sesion.cambia.emit({"amigos": 1})
	return true


static func quita(uid: String, nick: String) -> void:
	if await Ui.pregunta("Quitar amigo", "¿Quitar a [b]%s[/b] de tu lista de amigos?" % nick, ["Quitar", "Cancelar"], ["rojo", "gris"]) == 0:
		await _social("amigo_quita", uid, "%s ya no está en tu lista" % nick)


static func bloquea(uid: String, nick: String) -> void:
	if await Ui.pregunta("Bloquear", "[b]%s[/b] no podrá escribirte ni invitarte, y dejaréis de ser amigos." % nick, ["Bloquear", "Cancelar"], ["rojo", "gris"]) == 0:
		await _social("amigo_bloquea", uid, "Has bloqueado a %s" % nick)


static func _social(op: String, uid: String, hecho: String) -> void:
	if await Ui.llama(op, {"u": uid}) != null:
		Ui.aviso(hecho, "bueno")
		await Amigos.pide(true)
		Sesion.cambia.emit({"amigos": 1})


static func denuncia(nick: String) -> void:
	var c := Ui.col(8)
	var m := [0]
	var g := ButtonGroup.new()
	for i in MOTIVOS.size():
		var b := Ui.casilla(MOTIVOS[i], i == 0, func(v: bool) -> void:
			if v:
				m[0] = i)
		b.button_group = g
		c.add_child(b)
	var t := Ui.campo("Cuenta qué ha pasado (opcional)", 300)
	c.add_child(t)
	var x := [""]
	t.text_changed.connect(func(s: String) -> void: x[0] = s)
	if await Ui.pregunta("Denunciar a " + nick, "Una persona del equipo revisará la denuncia.", ["Enviar", "Cancelar"], ["rojo", "gris"], c) == 0:
		if await Ui.opera("reportar", {"n": nick, "m": MOTIVOS[m[0]], "x": x[0]}) != null:
			Ui.aviso("Denuncia enviada. Gracias por avisar", "bueno")
