extends Pantalla
## Jugar con otros: la sala (hasta cuatro), los amigos y las partidas públicas.

const CON_DIF := ["mazmorra", "altar", "arena"]
const FILTRO := [["", "Todas"], ["mazmorra", "Mazmorras"], ["altar", "Jefes"], ["arena", "Arenas"], ["fosa", "Fosa"], ["jcj", "Coliseo"]]

var _ver := "sala"
var _izq := {}
var _cen: VBoxContainer
var _tit_chat: Label
var _conv: Conversacion
var _filtro := ""
var _publicas: Array = []
var _cada := 0.0
var _firma := ""
var _nom := ""


func monta() -> void:
	titulo = "Multijugador"
	super()
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	# izquierda: las cuatro puertas al juego en grupo
	var i := Ui.col(10)
	i.custom_minimum_size.x = 246
	for q in [["sala", "Crear partida", "g:mas", _crear], ["codigo", "Unirse por código", "g:llave", _codigo], ["amigos", "Invitar amigos", "g:amigo", func() -> void: _ir("amigos")], ["publicas", "Buscar partidas", "g:lupa", func() -> void: _ir("publicas")]]:
		var b := Ui.b(q[1], "azul", q[3], 20, q[2])
		b.custom_minimum_size.y = 68
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		_izq[q[0]] = b
		i.add_child(b)
	i.add_child(Ui.hueco())
	_izq.sal = Ui.b("Dejar la sala", "rojo", _dejar, 18, "g:salir")
	_izq.sal.custom_minimum_size.y = 52
	i.add_child(_izq.sal)
	f.add_child(i)
	# centro
	_cen = Ui.col(8)
	var p := Ui.panel("", _cen)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.size_flags_stretch_ratio = 1.55
	f.add_child(p)
	# derecha: charla
	var d := Ui.col(6)
	var t := Ui.fil(8)
	t.add_child(Ui.ico("g:chat", 24, Color("#ffe3ac")))
	_tit_chat = Ui.t("Chat", 20, Ui.ORO, Ui.titular)
	_tit_chat.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.add_child(_tit_chat)
	t.add_child(Ui.bi("g:lista", func() -> void: Ui.abre("chat"), 38))
	d.add_child(t)
	_conv = Conversacion.new("sala" if Grupo.dentro() else "mundo", Grupo.dentro())
	d.add_child(_conv)
	var pd := Ui.panel("", d)
	pd.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pd.custom_minimum_size.x = 330
	f.add_child(pd)
	Grupo.cambia.connect(rehaz.bind(_grupo))


func abre(a: Dictionary) -> void:
	_ver = a.get("ver", "sala")
	_pinta()
	await Destinos.pide()
	await Amigos.pide()
	rehaz(func() -> void:
		if _ver == "sala":
			_pinta())


func refresca(q: Dictionary) -> void:
	if q.is_empty() or q.has("amigos"):
		_pinta()


func _ir(v: String) -> void:
	_ver = v
	_cada = 0.0
	_pinta()


func _process(d: float) -> void:
	if not is_visible_in_tree():
		return
	_cada += d
	if _cada > (6.0 if _ver == "publicas" else 14.0) and _ver != "sala":
		_cada = 0.0
		if _ver == "publicas":
			_busca()
		else:
			await Amigos.pide(true)
			rehaz(func() -> void:
				if _ver == "amigos":
					_pinta())


func _grupo() -> void:
	if not is_inside_tree():
		return
	var k := "sala" if Grupo.dentro() else "mundo"
	if _conv.k != k:
		_conv.frases = k == "sala"
		_conv.pon(k)
	if _ver == "sala" or not Grupo.dentro():
		_pinta()
	else:
		_botones()


func _botones() -> void:
	var g := Grupo.dentro()
	_izq.sala.text = "Tu sala" if g else "Crear partida"
	_izq.sala.icon = Ui.icono("g:grupo" if g else "g:mas")
	_izq.sal.visible = g
	_izq.codigo.disabled = g
	for k in ["sala", "amigos", "publicas"]:
		_izq[k].theme_type_variation = "B_oro" if _ver == k and (g or k != "sala") else "B_azul"
	_tit_chat.text = "Chat de la sala" if g else "Chat del mundo"


func _pinta() -> void:
	if not is_node_ready():
		return
	_botones()
	var des := 0
	for x in _cen.get_children():
		if x is ScrollContainer:
			des = x.scroll_vertical
	Pantalla.vacia(_cen)
	match _ver:
		"amigos":
			_amigos()
		"publicas":
			_salas()
			if _publicas.is_empty() and _firma != "salas":
				_busca()
			_firma = "salas"
		_:
			if Grupo.dentro():
				_sala()
			else:
				_sin_sala()
	if des > 0:
		for x in _cen.get_children():
			if x is ScrollContainer:
				await get_tree().process_frame
				if is_instance_valid(x):
					x.scroll_vertical = des


# ───────────────────────── puertas ─────────────────────────
func _crear() -> void:
	_ver = "sala"
	if Grupo.dentro():
		_pinta()
		return
	await Grupo.crea()
	_pinta()


func _codigo() -> void:
	var c: Variant = await Ui.pide("Unirse por código", "Escribe las cinco letras y números que te ha pasado tu amigo.", "", 5, "7F3KQ")
	if c is String and c != "":
		if c.length() != 5:
			Ui.aviso("El código tiene cinco caracteres", "error")
			return
		if await Grupo.entra(c):
			_ir("sala")


func _dejar() -> void:
	if Grupo.ms.size() > 1 and await Ui.pregunta("Dejar la sala", "¿Seguro que quieres dejar el grupo?", ["Dejarlo", "Quedarme"], ["rojo", "gris"]) != 0:
		return
	await Grupo.sal()
	_pinta()


# ───────────────────────── sin sala ─────────────────────────
func _sin_sala() -> void:
	_cen.add_child(Ui.t("Juega con hasta tres amigos", 25, Ui.ORO, Ui.titular, 1))
	_cen.add_child(Ui.divisor())
	for q in [["g:mas", "Crea una partida", "Recibes un código. Quien lo escriba en su teléfono entra en tu sala, esté donde esté."],
			["g:amigo", "O invita a un amigo", "Le llega un aviso al momento, aunque esté en mitad de una región."],
			["g:espadas", "Elegid qué jugar", "Mazmorras, jefes, arenas, la Fosa Infinita o un combate amistoso. Todos ven lo mismo en tiempo real."]]:
		var f := Ui.fil(14)
		f.add_child(Medallon.new(q[0], 58, Ui.ORO))
		var c := Ui.col(0)
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c.add_child(Ui.t(q[1], 19, Ui.TXT, Ui.gorda))
		c.add_child(Ui.parrafo(q[2], 16, Ui.SUAVE))
		f.add_child(c)
		_cen.add_child(f)
	_cen.add_child(Ui.hueco())
	var on := Amigos.con_estado(0).filter(func(a: Dictionary) -> bool: return a.get("on", false))
	if not on.is_empty():
		_cen.add_child(Ui.t("Amigos conectados", 18, Ui.ORO, Ui.titular))
		var l := Ui.col(5)
		for a: Dictionary in on.slice(0, 3):
			l.add_child(_fila_amigo(a))
		_cen.add_child(l)
	var b := Ui.fil(12)
	for q in [["Sala privada", "oro", false], ["Sala pública", "azul", true]]:
		var x := Ui.b(q[0], q[1], func() -> void:
			await Grupo.crea({}, q[2])
			_pinta(), 20)
		x.custom_minimum_size.y = 60
		x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_child(x)
	_cen.add_child(b)


# ───────────────────────── la sala ─────────────────────────
func _sala() -> void:
	var jefe := Grupo.soy_jefe()
	var act: Dictionary = Grupo.act if Grupo.act is Dictionary else {}
	var modo: String = act.get("modo", "")
	# nombre y código
	var f := Ui.fil(10)
	var q := Ui.col(-3)
	q.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	q.add_child(Ui.t("Sala de %s" % Grupo.miembro(Grupo.jefe).get("n", "…"), 23, Ui.ORO, Ui.titular))
	q.add_child(Ui.t("Pública: cualquiera puede unirse" if Grupo.publica else "Privada: solo con código o invitación", 15, Ui.SUAVE))
	f.add_child(q)
	var co := Ui.fil(8)
	co.add_child(Ui.t("Código", 16, Ui.SUAVE))
	co.add_child(Ui.t(Grupo.cod, 27, Color.WHITE, Ui.gorda))
	f.add_child(Ui.panel("Hundido", co))
	f.add_child(Ui.bi("g:lista", func() -> void: Compartir.copia(Grupo.cod, "Código %s copiado" % Grupo.cod), 48))
	f.add_child(Ui.bi("g:compartir", func() -> void: Compartir.sala(Grupo.cod), 48))
	_cen.add_child(f)
	# actividad
	var a := Ui.fil(12)
	var ca := Viaje.cara(act)
	a.add_child(Cara.de(ca, 62) if ca.begins_with("r_") else Ui.ico(ca, 58))
	var ac := Ui.col(0)
	ac.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ac.alignment = BoxContainer.ALIGNMENT_CENTER
	ac.add_child(Ui.t(Viaje.NOMBRE.get(modo, "Próxima partida"), 15, Ui.SUAVE))
	var n := Viaje.dice({"modo": modo, "ref": act.get("ref", ""), "piso": act.get("piso", 1)}) if modo != "" else ("Elige qué vais a jugar" if jefe else "El líder está eligiendo")
	ac.add_child(Ui.t(n, 20, Ui.TXT, Ui.gorda))
	a.add_child(ac)
	if jefe:
		var b := Ui.b("Cambiar" if modo != "" else "Elegir", "azul" if modo != "" else "oro", func() -> void: Ui.abre("mapa", {"ver": "mazmorras"}), 18)
		b.custom_minimum_size = Vector2(124, 50)
		a.add_child(b)
	_cen.add_child(Ui.panel("Hundido", a))
	if modo in CON_DIF:
		_cen.add_child(_difs(act, jefe))
	elif modo == "fosa":
		_cen.add_child(_pisos(act, jefe))
	# miembros
	var l := Ui.col(6)
	var parejas: bool = modo == "jcj" and act.get("ref", "") == "parejas"
	for m: Dictionary in Grupo.ms:
		l.add_child(_miembro(m, jefe, parejas))
	for i in range(Grupo.ms.size(), Grupo.maximo):
		var v := Ui.fil(10)
		v.add_child(Medallon.new("g:mas", 46, Color("#7f8aa8")))
		var t := Ui.t("Sitio libre · invita a un amigo", 17, Ui.TENUE)
		t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		v.add_child(t)
		var b := Button.new()
		b.theme_type_variation = "Fila"
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_filter = Control.MOUSE_FILTER_PASS
		b.pressed.connect(func() -> void: _ir("amigos"))
		l.add_child(Contiene.new(b, v, Vector4(12, 4, 10, 4)))
	_cen.add_child(Ui.desliza(l))
	# inicio
	var pie := Ui.fil(12)
	if jefe:
		var c := Ui.casilla("Pública", Grupo.publica, func(v: bool) -> void: Grupo.ordena({"k": "pub", "a": 1 if v else 0}))
		pie.add_child(c)
		var falta := _falta()
		var b := Ui.b("Abriendo la partida…" if Grupo.est == "inicia" else "Iniciar partida", "verde", func() -> void: Grupo.ordena({"k": "empieza"}), 23)
		b.custom_minimum_size.y = 64
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.disabled = falta != "" or Grupo.est == "inicia"
		pie.add_child(b)
		if falta != "":
			_cen.add_child(Ui.t(falta, 16, Color("#ffce7a"), null, 1))
	else:
		var ok: bool = Grupo.yo().get("ok", false)
		var b := Ui.b("Abriendo la partida…" if Grupo.est == "inicia" else ("Esperando al líder · tocar para cancelar" if ok else "Estoy listo"), "gris" if ok else "verde", func() -> void: Grupo.ordena({"k": "listo", "a": 0 if ok else 1}), 22)
		b.custom_minimum_size.y = 64
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.disabled = Grupo.est == "inicia" or modo == ""
		pie.add_child(b)
	_cen.add_child(pie)


func _falta() -> String:
	if Grupo.act.get("modo", "") == "":
		return "Elige qué vais a jugar"
	for m: Dictionary in Grupo.ms:
		if m.u != Red.uid:
			if not m.con:
				return "%s está desconectado" % m.n
			if not m.ok:
				return "Esperando a que %s esté listo" % m.n
	if Grupo.act.modo == "jcj" and Grupo.ms.size() < 2:
		return "Hace falta al menos un rival"
	return ""


func _difs(act: Dictionary, jefe: bool) -> Control:
	var d := Dificultades.new(act.ref, int(act.get("dif", 0)), not jefe)
	d.elige.connect(func(i: int) -> void:
		var n := act.duplicate()
		n.dif = i
		Grupo.ordena({"k": "act", "d": n}))
	return d


func _pisos(act: Dictionary, jefe: bool) -> Control:
	var f := Ui.fil(6)
	f.add_child(Ui.t("Empezar en", 16, Ui.SUAVE))
	var l := [1]
	if Destinos.piso > 1:
		l.append(Destinos.piso)
	if not l.has(int(act.get("piso", 1))) and int(act.get("piso", 1)) > 0:
		l.append(int(act.piso))
	for p: int in l:
		var on := maxi(1, int(act.get("piso", 1))) == p
		var b := Ui.b("Piso %d" % p, "oro" if on else "gris", func() -> void:
			if jefe and not on:
				var n := act.duplicate()
				n.piso = p
				Grupo.ordena({"k": "act", "d": n}), 16)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		f.add_child(b)
	return f


func _miembro(m: Dictionary, jefe: bool, parejas: bool) -> Control:
	var yo: bool = m.u == Red.uid
	var es_jefe: bool = m.u == Grupo.jefe
	var est := "Listo"
	var col := Ui.BIEN
	var luz := 1
	var en: String = m.get("en", "")
	if not m.con:
		est = "Desconectado"
		col = Ui.MAL
		luz = 0
	elif en != "":
		est = "Jugando"
		col = Color("#ffb648")
		luz = 2
	elif es_jefe:
		est = "Líder"
		col = Color("#ffd24a")
	elif not m.ok:
		est = "Preparándose"
		col = Ui.SUAVE
	var x := []
	if parejas:
		var e := int(m.get("eq", 0)) % 2
		var b := Ui.b("Equipo %s" % ["Sol", "Luna"][e], ["oro", "morado"][e], func() -> void:
			if yo:
				Grupo.ordena({"k": "eq", "a": 1 - e})
			else:
				Ui.aviso("Cada jugador elige su equipo", "aviso"), 15)
		b.custom_minimum_size = Vector2(118, 40)
		x.append(b)
	x.append(Ui.t(est, 17, col, Ui.gorda))
	var j := m.duplicate()
	j.jefe = es_jefe
	var h := "%s · %s · poder %s" % [m.get("hn", ""), Datos.clases.get(m.c, {}).get("name", ""), Datos.miles(int(m.get("pw", 0)))]
	return Persona.fila(j, h, x, func() -> void:
		if yo:
			Ui.abre("heroe")
			return
		var mas := []
		if jefe:
			mas = [["Hacer líder", "oro", func() -> void: Grupo.ordena({"k": "jefe", "t": m.u}), "g:corona"], ["Sacar de la sala", "rojo", func() -> void: Grupo.ordena({"k": "echa", "t": m.u}), "g:salir"]]
		Persona.opciones(m.u, m.n, mas), luz, 50)


# ───────────────────────── amigos ─────────────────────────
func _amigos() -> void:
	var f := Ui.fil(8)
	var c := Ui.campo("Nombre exacto del jugador", 16, _nom)
	c.text_changed.connect(func(s: String) -> void: _nom = s)
	var pide := func() -> void:
		if _nom.strip_edges().length() < 3:
			Ui.aviso("Escribe el nombre completo del jugador", "aviso")
		elif await Persona.pide_nombre(_nom.strip_edges()):
			_nom = ""
			_pinta()
	c.text_submitted.connect(func(_s: String) -> void: pide.call())
	f.add_child(c)
	f.add_child(Ui.b("Añadir amigo", "oro", pide, 18, "g:amigo"))
	_cen.add_child(f)
	if _firma != "amigos":
		_firma = "amigos"
		await Amigos.pide(true)
		if is_inside_tree() and _ver == "amigos":
			_pinta()
		return
	var l := Ui.col(6)
	var amigos := Amigos.con_estado(0)
	var rec := Amigos.con_estado(2)
	if not rec.is_empty():
		l.add_child(Ui.t("Quieren ser tus amigos", 18, Ui.ORO, Ui.titular))
		for a: Dictionary in rec:
			l.add_child(Persona.fila(a, "", [Ui.b("Aceptar", "verde", func() -> void: Persona.pide(a.u), 17), Ui.bi("g:no", func() -> void: Persona._social("amigo_quita", a.u, "Solicitud rechazada"), 42)], func() -> void: Persona.opciones(a.u, a.n)))
	var on := amigos.filter(func(a: Dictionary) -> bool: return a.get("on", false))
	var off := amigos.filter(func(a: Dictionary) -> bool: return not a.get("on", false))
	off.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.get("vista", 0)) > float(b.get("vista", 0)))
	for g in [["Conectados · %d" % on.size(), on], ["Desconectados · %d" % off.size(), off]]:
		if g[1].is_empty():
			continue
		l.add_child(Ui.t(g[0], 18, Ui.ORO, Ui.titular))
		for a: Dictionary in g[1]:
			l.add_child(_fila_amigo(a))
	for g in [["Solicitudes enviadas", Amigos.con_estado(1), "Pendiente de respuesta"], ["Bloqueados", Amigos.con_estado(3), "No puede escribirte ni invitarte"]]:
		if not g[1].is_empty():
			l.add_child(Ui.t(g[0], 18, Ui.SUAVE, Ui.titular))
			for a: Dictionary in g[1]:
				l.add_child(Persona.fila(a, g[2], [], func() -> void: Persona.opciones(a.u, a.n), 0))
	if Amigos.l.is_empty():
		l.add_child(Ui.hueco(1, 20))
		var p := Ui.parrafo("Aún no tienes amigos en la lista.\nEscribe arriba su nombre de jugador, o añádelos desde el chat, el gremio o las clasificaciones.\n\nTu nombre es [%s]" % Sesion.E.get("nick", ""), 18, Ui.SUAVE)
		p.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.add_child(p)
		var b := Ui.b("Compartir mi nombre", "azul", func() -> void: Compartir.texto("Juega conmigo a Forja del Eclipse. Mi nombre de jugador es %s" % Sesion.E.get("nick", "")), 18, "g:compartir")
		b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		l.add_child(b)
	_cen.add_child(Ui.desliza(l))


func _fila_amigo(a: Dictionary) -> Control:
	var x := []
	var on: bool = a.get("on", false)
	var g: Variant = a.get("lugar")
	if on:
		if Grupo.es(a.u):
			x.append(Ui.t("En tu sala", 16, Ui.BIEN, Ui.gorda))
		else:
			if g is Dictionary and g.modo == "region":
				x.append(Ui.b("Acompañar", "azul", func() -> void: Viaje.a({"modo": "region", "ref": g.ref, "dif": 0, "con": a.u}), 16))
			x.append(Ui.b("Invitar", "verde", func() -> void: Persona.invita(a.u, a.n), 16))
	x.append(Ui.bi("g:chat", func() -> void: Ui.abre("chat", {"con": a.u, "n": a.n}), 42))
	return Persona.fila(a, Persona.donde(a), x, func() -> void: Persona.opciones(a.u, a.n), (2 if g is Dictionary and g.modo != "" else 1) if on else 0)


# ───────────────────────── partidas públicas ─────────────────────────
func _busca() -> void:
	var r := await Red.llama("salas", {"modo": _filtro, "ref": ""})
	await Ui.suelto()
	if not is_inside_tree() or _ver != "publicas":
		return
	_publicas = r.r if r.ok and r.r is Array else []
	_pinta()


func _salas() -> void:
	var f := Ui.fil(4)
	var g := ButtonGroup.new()
	for q in FILTRO:
		f.add_child(Ui.pestana(q[1], func() -> void:
			_filtro = q[0]
			_busca(), g, _filtro == q[0]))
	_cen.add_child(f)
	var l := Ui.col(6)
	for s: Dictionary in _publicas:
		if s.cod == Grupo.cod:
			continue
		var h := Ui.fil(12)
		var ca := Viaje.cara(s.act)
		h.add_child(Cara.de(ca, 54) if ca.begins_with("r_") else Ui.ico(ca, 50))
		var t := Ui.col(0)
		t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		t.alignment = BoxContainer.ALIGNMENT_CENTER
		t.add_child(Ui.t(Viaje.dice(s.act), 19, Ui.TXT, Ui.gorda))
		t.add_child(Ui.t("%s · nivel %d" % [s.jefe, int(s.l)], 15, Ui.SUAVE))
		h.add_child(t)
		var puestos := Ui.fil(3)
		for i in 4:
			puestos.add_child(Ui.ico("g:persona", 20, Ui.ORO if i < int(s.n) else Color(.35, .37, .45)))
		h.add_child(puestos)
		var b := Ui.b("Unirse", "verde", func() -> void:
			if Grupo.dentro():
				if Grupo.ms.size() > 1 and await Ui.pregunta("Cambiar de sala", "Dejarás el grupo en el que estás.", ["Cambiar", "Cancelar"], ["oro", "gris"]) != 0:
					return
				await Grupo.sal()
			if await Grupo.entra(s.cod):
				_ir("sala"), 18)
		h.add_child(b)
		l.add_child(Ui.panel("PFila", h))
	if l.get_child_count() == 0:
		l.add_child(Ui.hueco(1, 30))
		var p := Ui.parrafo("Ahora mismo no hay salas públicas de este tipo.\nCrea tú una y otros jugadores podrán entrar en ella.", 18, Ui.SUAVE)
		p.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.add_child(p)
	_cen.add_child(Ui.desliza(l))
	var pie := Ui.fil(10)
	var b1 := Ui.b("Actualizar", "gris", _busca, 18, "g:ciclo")
	var b2 := Ui.b("Crear sala pública", "oro", func() -> void:
		if not Grupo.dentro():
			await Grupo.crea({}, true)
		else:
			Grupo.ordena({"k": "pub", "a": 1})
		_ir("sala"), 19)
	for b in [b1, b2]:
		b.custom_minimum_size.y = 54
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		pie.add_child(b)
	_cen.add_child(pie)
