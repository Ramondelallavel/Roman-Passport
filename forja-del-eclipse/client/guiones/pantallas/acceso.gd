extends Pantalla
## Portada y entrada en la cuenta: servidor, identidad, nombre y puesta al día de los datos.

signal dentro                          ## cuenta abierta y con nombre: se puede jugar

var _port := Portada.new()
var _zona := VBoxContainer.new()
var _pie: Label
var _esquina: HBoxContainer
var _est := {}                         ## respuesta de /forja/estado
var _motivo := ""
var _vez := 0                          ## invalida las esperas de un paso ya abandonado
var _atras := Callable()               ## qué hace «atrás» en el paso actual


func monta() -> void:
	cuerpo.free()  # esta pantalla no usa el armazón común
	add_child(_port)
	_zona.set_anchors_preset(Control.PRESET_FULL_RECT)
	_zona.alignment = BoxContainer.ALIGNMENT_END
	_zona.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_zona)
	_pie = Ui.t("", 15, Color(1, 1, 1, .66))
	_pie.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_pie.grow_vertical = Control.GROW_DIRECTION_BEGIN
	add_child(_pie)
	_esquina = Ui.fil(8)
	_esquina.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_esquina.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_esquina.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_esquina.add_child(Ui.bi("g:info", func() -> void: Ui.abre("creditos"), 46))
	_esquina.add_child(Ui.bi("g:red", func() -> void: _servidor(), 46))
	add_child(_esquina)
	ajusta()
	_firma()


func ajusta() -> void:
	_zona.offset_bottom = -24 - Ui.borde.w
	_pie.offset_left = 16 + Ui.borde.x
	_pie.offset_bottom = -10 - Ui.borde.w
	_esquina.offset_right = -16 - Ui.borde.z
	_esquina.offset_bottom = -12 - Ui.borde.w


func _firma() -> void:
	var s := "Versión " + Config.VERSION
	var q: Variant = _est.get("srv")
	if q is Dictionary:
		s += " · Servidor: %s" % q.get("nombre", "")
		if int(_est.get("jugando", 0)) > 0:
			s += " · %d en línea" % int(_est.jugando)
	_pie.text = s


func abre(args: Dictionary) -> void:
	_motivo = args.get("motivo", "")
	Sonido.musica("portada", .8)
	Sonido.ambiente("")
	_arranca()


func vuelve() -> bool:
	if _atras.is_valid():
		_atras.call()
	else:
		_sale()
	return true


func _sale() -> void:
	if await Ui.pregunta("Salir", "¿Quieres cerrar el juego?", ["Salir", "Seguir aquí"], ["rojo", "gris"]) == 0:
		get_tree().quit()


# ───────────────────────── piezas ─────────────────────────
func _paso(ancho := 0.0, atras_ := Callable()) -> VBoxContainer:
	_vez += 1
	_atras = atras_
	Pantalla.vacia(_zona)
	var c := Ui.col(10)
	if ancho > 0:
		var p := Ui.panel("Ventana", c)
		p.custom_minimum_size.x = ancho
		p.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		_zona.add_child(p)
		p.modulate.a = 0.0
		create_tween().tween_property(p, "modulate:a", 1.0, .15)
	else:
		c.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		_zona.add_child(c)
	_port.titulo = true
	return c


func _espera(s: String) -> void:
	var c := _paso()
	var f := Ui.fil(12)
	f.add_child(Giro.new(34))
	f.add_child(Ui.t(s, 21, Color("#ffe8bd"), Ui.gorda))
	c.add_child(Ui.panel("Negro", f))


func _botones(c: VBoxContainer, l: Array, ancho := 210.0) -> void:
	var f := Ui.fil(14)
	f.alignment = BoxContainer.ALIGNMENT_CENTER
	for q in l:
		var b := Ui.b(q[0], q[1], q[2], q[3] if q.size() > 3 else 19)
		b.custom_minimum_size.x = ancho
		f.add_child(b)
	c.add_child(f)


func _cabeza(c: VBoxContainer, titulo_: String, texto := "") -> void:
	c.add_child(Ui.t(titulo_, 24, Ui.ORO, Ui.titular, 1))
	c.add_child(Ui.divisor())
	if texto != "":
		var p := Ui.parrafo(texto, 17, Ui.SUAVE)
		p.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		c.add_child(p)


func _campo(c: VBoxContainer, rotulo: String, sug: String, maximo: int, valor := "", secreto := false) -> LineEdit:
	var f := Ui.fil(10)
	var r := Ui.t(rotulo, 17, Ui.SUAVE)
	r.custom_minimum_size.x = 118
	f.add_child(r)
	var x := Ui.campo(sug, maximo, valor)
	x.secret = secreto
	f.add_child(x)
	if secreto:
		f.add_child(Ui.bi("g:ojo", func() -> void: x.secret = not x.secret, 40))
	c.add_child(f)
	return x


# ───────────────────────── conexión ─────────────────────────
func _arranca() -> void:
	if Config.v("servidor") == "":
		_espera("Buscando el servidor…")
		var v0 := _vez
		var d := await Red.directorio()
		if v0 != _vez or not is_inside_tree():
			return
		if d == "":
			_servidor()
			return
		Config.pon("servidor", d)
	_espera("Conectando con el servidor…")
	var yo := _vez
	var s := await Red.sondea()
	if yo != _vez or not is_inside_tree():
		return
	if not s.ok:
		_falla(s)
		return
	_est = s.r
	_firma()
	if _vieja(str(_est.get("min", ""))):
		_actualiza("")
		return
	if await Red.reconoce() and yo == _vez and is_inside_tree():
		Ui.aviso("Este servidor ha cambiado de dirección: sigues con tu cuenta de siempre", "bueno", "", 6.0)
	if yo != _vez or not is_inside_tree():
		return
	if Config.conocida() and not Config.fuera() and _motivo == "":
		_entra()
	else:
		_inicio()


static func _vieja(minima: String) -> bool:
	var a := minima.split(".")
	var b := Config.VERSION.split(".")
	for i in mini(a.size(), b.size()):
		if a[i].to_int() != b[i].to_int():
			return a[i].to_int() > b[i].to_int()
	return false


func _falla(x: Dictionary) -> void:
	match String(x.get("c", "")):
		"ACTUALIZA":
			_actualiza(x.e)
			return
		"MANTENIMIENTO":
			_mantenimiento(x.e)
			return
	var c := _paso(560)
	_cabeza(c, "No se puede entrar", x.get("e", "Algo ha fallado"))
	_botones(c, [["Reintentar", "oro", _arranca], ["Cambiar de servidor", "gris", func() -> void: _servidor()]], 230)
	if x.get("c", "") != "red":
		return
	# quizá se haya mudado: se mira si hay una dirección nueva anunciada
	var yo := _vez
	var d := await Red.directorio()
	if yo != _vez or not is_inside_tree() or d == "" or d == Config.v("servidor"):
		return
	c = _paso(640)
	_cabeza(c, "¿Se ha mudado el servidor?", "%s no responde, pero hay otra dirección anunciada:\n%s\nSi es el mismo servidor, seguirás con tu cuenta." % [_corta(Config.v("servidor")), _corta(d)])
	_botones(c, [["Probar la nueva", "oro", func() -> void:
		Config.pon("servidor", d)
		_arranca()], ["Reintentar", "gris", _arranca], ["Otro servidor", "gris", func() -> void: _servidor()]], 190)


static func _corta(u: String) -> String:
	return u.trim_prefix("https://").trim_prefix("http://")


func _mantenimiento(s: String) -> void:
	var c := _paso(560)
	_cabeza(c, "Servidor en mantenimiento", s + "\nVolveremos a intentarlo solos dentro de unos segundos.")
	_botones(c, [["Reintentar ahora", "oro", _arranca]], 230)
	var yo := _vez
	await get_tree().create_timer(25.0).timeout
	if yo == _vez and is_inside_tree():
		_arranca()


func _actualiza(s: String) -> void:
	var c := _paso(560)
	_cabeza(c, "Hay una versión nueva", s if s != "" else "Este servidor necesita una versión más reciente del juego. Tu progreso está guardado en tu cuenta.")
	var q: Variant = _est.get("srv")
	var u: String = Config.v("servidor") + "/forja"
	if q is Dictionary and q.get("url", "") != "":
		u = q.url
	_botones(c, [["Descargar", "oro", func() -> void: OS.shell_open(u)], ["Reintentar", "gris", _arranca]])


func _servidor() -> void:
	var antes: String = Config.v("servidor")
	var vuelve_ := func() -> void: _arranca()
	var c := _paso(620, vuelve_ if antes != "" else Callable())
	_cabeza(c, "Servidor del juego", "Forja del Eclipse se juega en línea con otras personas. Escribe la dirección del servidor en el que quieres jugar; te la da quien lo administra.")
	var x := Ui.campo("por ejemplo: eclipse.duckdns.org", 120, antes)
	x.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_URL
	c.add_child(x)
	var va := func() -> void:
		var u := Config.normaliza(x.text)
		if u == "":
			Ui.aviso("Escribe la dirección del servidor", "error")
			return
		Red.cierra()
		Config.pon("servidor", u)
		_motivo = ""
		_est = {}
		_arranca()
	x.text_submitted.connect(func(_s: String) -> void: va.call())
	var l := [["Conectar", "oro", va]]
	if antes != "":
		l.append(["Volver", "gris", vuelve_])
	_botones(c, l)


# ───────────────────────── cuenta ─────────────────────────
func _inicio(aviso := "") -> void:
	if aviso == "":
		aviso = _motivo
	_motivo = ""
	var c := _paso(560 if aviso != "" else 0)
	if aviso != "":
		_cabeza(c, "Sesión cerrada", aviso)
	var ya := Config.conocida()
	var l := [["Continuar" if ya else "Empezar a jugar", "oro", func() -> void: _entra(), 25],
		["Usar otra cuenta" if ya else "Ya tengo una cuenta", "azul", func() -> void: _otra(), 21]]
	_botones(c, l, 270)
	for b: Button in c.get_child(-1).get_children():
		b.custom_minimum_size.y = 62


func _otra() -> void:
	var c := _paso(620, func() -> void: _inicio())
	_cabeza(c, "¿Cómo quieres entrar?")
	_botones(c, [["Correo y contraseña", "azul", func() -> void: _correo()], ["Código de recuperación", "azul", func() -> void: _codigo()]], 270)
	if Config.conocida():
		_botones(c, [["Crear una cuenta nueva", "gris", _nueva], ["Volver", "gris", func() -> void: _inicio()]], 270)
	else:
		_botones(c, [["Volver", "gris", func() -> void: _inicio()]], 270)


func _nueva() -> void:
	var i := await Ui.pregunta("Cuenta nueva", "Este teléfono dejará de abrir la cuenta anterior. Solo podrás volver a ella si tiene un [b]correo[/b] o guardaste su [b]código de recuperación[/b].", ["Crear cuenta nueva", "Cancelar"], ["rojo", "gris"])
	if i == 0:
		Config.nuevo_dispositivo()
		Config.pon_conocida(false)
		_entra()


func _correo() -> void:
	var c := _paso(620, func() -> void: _otra())
	_cabeza(c, "Entrar con tu correo")
	var m := _campo(c, "Correo", "tu@correo.com", 200)
	m.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_EMAIL_ADDRESS
	var k := _campo(c, "Contraseña", "", 72, "", true)
	k.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_PASSWORD
	var va := func() -> void:
		if not m.text.contains("@") or k.text == "":
			Ui.aviso("Escribe tu correo y tu contraseña", "error")
			return
		Ui.ocupa(1)
		var x := await Red.entra_correo(m.text, k.text)
		Ui.ocupa(-1)
		if not x.ok:
			if x.c in ["ACTUALIZA", "MANTENIMIENTO"]:
				_falla(x)
			else:
				Ui.aviso(x.e, "error")
			return
		_sigue("correo")
	m.text_submitted.connect(func(_s: String) -> void: k.grab_focus())
	k.text_submitted.connect(func(_s: String) -> void: va.call())
	var l := [["Entrar", "oro", va], ["Volver", "gris", func() -> void: _otra()]]
	if _con_correo():
		l.insert(1, ["He olvidado la clave", "azul", func() -> void: _codigo(true)])
	_botones(c, l, 180)


func _con_correo() -> bool:
	return _est.get("srv") is Dictionary and _est.srv.get("correo", false)


## Recuperación con el código guardado, o con el que se envía al correo.
func _codigo(correo := false) -> void:
	var c := _paso(640, func() -> void: _otra())
	_cabeza(c, "Recuperar tu cuenta", "Te enviaremos un código al correo unido a tu cuenta." if correo else "Escribe tu nombre de jugador y el código que guardaste.")
	var n := _campo(c, "Jugador", "tu nombre en el juego", 16)
	var m: LineEdit
	var k: LineEdit
	if correo:
		m = _campo(c, "Correo", "tu@correo.com", 200)
		m.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_EMAIL_ADDRESS
	var q := _campo(c, "Código", "el que has recibido" if correo else "XXXXX-XXXXX-XXXXX-XXXXX", 24)
	if correo:
		k = _campo(c, "Clave nueva", "8 letras o más", 72, "", true)
	var va := func() -> void:
		var d := {"nick": n.text.strip_edges(), "cod": q.text.strip_edges()}
		if d.nick == "" or d.cod == "":
			Ui.aviso("Faltan tu nombre o el código", "error")
			return
		if correo:
			d.tipo = "correo"
			if k.text.length() < 8:
				Ui.aviso("La clave nueva necesita 8 caracteres o más", "error")
				return
			d.pass = k.text
		_recupera(d)
	var l := [["Recuperar", "oro", va], ["Volver", "gris", func() -> void: _otra()]]
	if correo:
		l.push_front(["Enviar código", "azul", func() -> void:
			var x := await _anonimo("pide_pin", {"nick": n.text.strip_edges(), "email": m.text.strip_edges()})
			Ui.aviso(x.r.t if x.ok else x.e, "bueno" if x.ok else "error", "", 6.0)])
	_botones(c, l, 180)


## Petición antes de tener cuenta: usa una identidad provisional que no pisa la de este teléfono.
func _anonimo(op: String, d: Dictionary) -> Dictionary:
	Ui.ocupa(1)
	var viejo := Config.dispositivo()
	var alta := Config.conocida()
	if _provisional == "":
		_provisional = Config.nuevo_dispositivo()
	else:
		Config.pon_dispositivo(_provisional)
	var x := await Red.identifica()
	if x.ok:
		if op == "recupera":
			d.dev = _provisional
		x = await Red.llama_http(op, d)
	if op != "recupera" or not x.ok:
		Config.pon_dispositivo(viejo)
		Config.pon_conocida(alta)
	Ui.ocupa(-1)
	return x


var _provisional := ""


func _recupera(d: Dictionary) -> void:
	var x := await _anonimo("recupera", d)
	if not x.ok:
		Ui.aviso(x.e, "error", "", 5.0)
		return
	_provisional = ""
	Config.pon_conocida(true)
	var cod: String = x.r.get("cod", "") if x.r is Dictionary else ""
	if cod != "":
		await muestra_codigo(cod, "Cuenta recuperada. Por seguridad, tu código anterior ya no vale: guarda este nuevo.")
	_entra()


## Enseña un código de recuperación y deja copiarlo.
static func muestra_codigo(cod: String, texto: String) -> void:
	var c := Ui.col(10)
	var t := Ui.t(cod, 27, Ui.ORO, Ui.gorda, 1)
	c.add_child(Ui.panel("Hundido", t))
	var b := Ui.b("Copiar", "azul", func() -> void:
		DisplayServer.clipboard_set(cod)
		Ui.aviso("Código copiado", "bueno"))
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	c.add_child(b)
	await Ui.pregunta("Código de recuperación", texto + "\nCon él y tu nombre podrás abrir tu cuenta en cualquier teléfono. No se lo des a nadie.", ["Ya lo he guardado"], ["oro"], c)


## Entra con la identidad de esta instalación (crea la cuenta si es la primera vez).
func _entra() -> void:
	_espera("Entrando…")
	var yo := _vez
	var x := await Red.identifica()
	if yo != _vez:
		return
	if not x.ok:
		_falla(x)
		return
	_sigue("telefono")


func _sigue(modo: String) -> void:
	_espera("Abriendo tu cuenta…")
	var yo := _vez
	var x := await Red.conecta()
	if yo != _vez:
		return
	if not x.ok:
		_falla(x)
		return
	x = await Sesion.recarga()
	if yo != _vez:
		return
	if not x.ok:
		if x.c != "sin_cuenta":
			Red.cierra()
			_falla(x)
		elif Config.conocida() and modo == "telefono":
			Red.cierra()
			Config.pon_conocida(false)
			_inicio("Este teléfono ya no está unido a ninguna cuenta. Si la tuya tiene correo o código de recuperación, entra con ellos.")
		else:
			_nombre()
		return
	if modo == "correo":  # la próxima vez se entra solo
		x = await Red.llama("enlaza", {"dev": Config.dispositivo()})
		if not x.ok and x.c == "regla":
			Config.pon_refresco("")
			x = await Red.llama("enlaza", {"dev": Config.nuevo_dispositivo()})
			Config.pon_conocida(true)
		if not x.ok:
			push_warning("enlaza: " + x.e)
	_datos()


func _nombre() -> void:
	var c := _paso(600)
	_cabeza(c, "¿Cómo te llamas?", "Tu nombre de jugador es único. Así te verán tus amigos y tu gremio.")
	var x := Ui.campo("de 3 a 16 letras y números", 16)
	c.add_child(x)
	var va := func() -> void:
		var n := x.text.strip_edges()
		if n.length() < 3:
			Ui.aviso("El nombre necesita al menos 3 letras", "error")
			return
		var r: Variant = await Ui.llama("alta", {"nick": n})
		if r is Dictionary and r.has("nick"):
			Sesion.pon(r)
			_datos()
	x.text_submitted.connect(func(_s: String) -> void: va.call())
	_botones(c, [["Continuar", "oro", va]], 230)
	var f := Ui.fil(4)
	f.alignment = BoxContainer.ALIGNMENT_CENTER
	f.add_child(Ui.t("Al continuar aceptas la", 15, Ui.TENUE))
	var p := Ui.b("política de privacidad", "azul", func() -> void: OS.shell_open(Config.v("servidor") + "/forja/privacidad"), 15)
	p.theme_type_variation = "Llano"
	p.add_theme_color_override("font_color", Ui.AZUL)
	f.add_child(p)
	c.add_child(f)


func _datos() -> void:
	var h: String = Sesion.E.get("mundo", {}).get("hash", "")
	if h != "" and h != Datos.huella:
		_espera("Poniendo al día los datos del juego…")
		if not await Datos.iguala(h):
			Red.cierra()
			_falla({"e": "No se han podido descargar los datos nuevos del juego"})
			return
	_espera("Preparando el campamento…")
	Red.en_linea()
	dentro.emit()
