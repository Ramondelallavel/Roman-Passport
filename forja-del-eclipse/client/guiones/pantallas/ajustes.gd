extends Pantalla
## Ajustes: gráficos, sonido, controles, juego, cuenta y servidor.

const SEC := [["graficos", "Gráficos", "g:ojo"], ["sonido", "Sonido", "g:altavoz"], ["controles", "Controles", "g:mano"], ["juego", "Juego", "g:espadas"], ["cuenta", "Cuenta", "g:persona"], ["servidor", "Servidor", "g:red"]]

var _ver := "graficos"
var _c: VBoxContainer
var _pes: VBoxContainer
var _cta := {}


func _init() -> void:
	super()
	monedas = []


func monta() -> void:
	titulo = "Ajustes"
	super()
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	_pes = Ui.col(6)
	_pes.custom_minimum_size.x = 220
	f.add_child(_pes)
	_c = Ui.col(10)
	var p := Ui.panel("", Ui.desliza(Ui.margen(_c, 16, 10, 16, 10)))
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(p)


func abre(a: Dictionary) -> void:
	_ver = a.get("ver", _ver)
	_pinta()


func _pinta() -> void:
	Pantalla.vacia(_pes)
	var g := ButtonGroup.new()
	for q in SEC:
		if not Sesion.dentro() and q[0] in ["cuenta", "juego"]:
			continue
		var b := Ui.pestana(q[1], func() -> void:
			_ver = q[0]
			_pinta(), g, _ver == q[0], q[2])
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.custom_minimum_size.y = 54
		_pes.add_child(b)
	Pantalla.vacia(_c)
	call("_" + _ver)


# ───────────────────────── piezas ─────────────────────────
func _linea(t: String, sub := "") -> HBoxContainer:
	var f := Ui.fil(14)
	f.custom_minimum_size.y = 50
	var c := Ui.col(0)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	c.add_child(Ui.t(t, 19))
	if sub != "":
		c.add_child(Ui.parrafo(sub, 15, Ui.SUAVE))
	f.add_child(c)
	_c.add_child(f)
	return f


func _elige(t: String, k: String, ops: Array, sub := "", tras := Callable()) -> void:
	var f := _linea(t, sub)
	var g := ButtonGroup.new()
	var h := Ui.fil(4)
	h.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	for o in ops:
		h.add_child(Ui.pestana(o[1], func() -> void:
			Config.pon(k, o[0])
			if tras.is_valid():
				tras.call(), g, Config.v(k) == o[0]))
	f.add_child(h)


func _si(t: String, k: String, sub := "", tras := Callable()) -> void:
	var f := _linea(t, sub)
	var x := Ui.casilla("", Config.v(k), func(v: bool) -> void:
		Config.pon(k, v)
		if tras.is_valid():
			tras.call())
	x.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	f.add_child(x)


func _barra(t: String, k: String, mn: float, mx: float, paso: float, pinta: Callable, sub := "", al_soltar := Callable()) -> void:
	var f := _linea(t, sub)
	var l := Ui.t(pinta.call(float(Config.v(k))), 18, Ui.ORO, Ui.gorda, 2)
	l.custom_minimum_size.x = 64
	var s := HSlider.new()
	s.min_value = mn
	s.max_value = mx
	s.step = paso
	s.value = float(Config.v(k))
	s.custom_minimum_size = Vector2(320, 44)
	s.focus_mode = Control.FOCUS_NONE
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	s.value_changed.connect(func(v: float) -> void:
		l.text = pinta.call(v)
		if not al_soltar.is_valid():
			Config.pon(k, v))
	s.drag_ended.connect(func(_x: bool) -> void:
		if al_soltar.is_valid():
			al_soltar.call(s.value))
	f.add_child(s)
	f.add_child(l)


# ───────────────────────── secciones ─────────────────────────
func _graficos() -> void:
	_elige("Calidad", "calidad", [[-1, "Automática"], [0, "Baja"], [1, "Media"], [2, "Alta"]], "Sombras, vegetación, partículas y nitidez. Los árboles y el suelo cambian al entrar en la próxima zona.", _aplica)
	_elige("Imágenes por segundo", "fps", [[0, "Automático"], [30, "30"], [45, "45"], [60, "60"]], "Más imágenes: más suave, pero gasta más batería.", _aplica)
	_elige("Resolución del mundo", "escala", [[0, "Automática"], [60, "60 %"], [75, "75 %"], [100, "100 %"]], "En automática se adapta sola a tu teléfono mientras juegas. La interfaz no pierde nitidez.", _aplica)
	_si("Ahorro de batería", "ahorro", "30 imágenes por segundo y menor resolución. Recomendado para partidas largas.", _aplica)
	_si("Temblor de cámara", "temblor", "La cámara tiembla con los golpes fuertes.")
	_barra("Tamaño del texto", "texto", .85, 1.25, .05, func(v: float) -> String: return "%d %%" % roundi(v * 100), "", func(v: float) -> void:
		Config.pon("texto", v)
		Ui.aviso("El nuevo tamaño se verá al abrir cada pantalla", "aviso")
		_pinta.call_deferred())


func _aplica() -> void:
	Config.aplica()


func _sonido() -> void:
	var pc := func(v: float) -> String: return "%d %%" % roundi(v * 100)
	_barra("Música", "musica", 0, 1, .05, pc)
	_barra("Efectos", "efectos", 0, 1, .05, pc)
	_si("Vibración", "vibra", "El teléfono vibra con los golpes fuertes y los grandes hallazgos.")


func _controles() -> void:
	_si("Ayuda para apuntar", "apunta", "Los ataques se dirigen solos al enemigo más cercano a donde miras. Arrastra una habilidad para apuntar tú.")
	_si("Palanca fija", "palanca_fija", "Si está desactivada, la palanca aparece donde pones el dedo.")
	_si("Modo zurdo", "zurdo", "Cambia de lado la palanca y los botones de combate.")
	_barra("Tamaño de los botones", "tam_botones", .8, 1.3, .05, func(v: float) -> String: return "%d %%" % roundi(v * 100))
	_c.add_child(Ui.divisor())
	_c.add_child(Ui.parrafo("Con teclado: WASD para moverte, clic o J para atacar, 1–4 habilidades, R definitiva, Espacio esquivar, Q poción y E usar.", 16, Ui.SUAVE))


func _juego() -> void:
	_si("Números de daño", "numeros")
	_si("Nombres sobre los jugadores", "nombres")
	_si("Chat", "chat", "Recibe los mensajes del mundo, del gremio y de tus amigos.", func() -> void:
		if Config.v("chat"):
			Charla.entra()
		else:
			Charla.vacia())
	_si("Anuncios de otros jugadores", "avisos", "Avisa cuando alguien del servidor consigue un objeto ancestral.")
	var f := _linea("Desguace automático", "Al recogerlos, los objetos de estas rarezas se convierten en materiales. Los que superan tu poder actual se conservan.")
	var g := ButtonGroup.new()
	var h := Ui.malla(3, 4, 4)
	h.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var act := int(Sesion.doc("aut", 0))
	for i in 5:
		var t: String = "Nunca" if i == 0 else ("Comunes" if i == 1 else "Hasta " + Datos.rareza_n(i - 1).to_lower())
		h.add_child(Ui.pestana(t, func() -> void: Ui.opera("ajustes", {"aut": i}), g, act == i))
	f.add_child(h)
	var r := _linea("Consejos de la guía", "Vuelve a enseñar las explicaciones de los primeros pasos.")
	r.add_child(_a_la_derecha(Ui.b("Repetir", "gris", func() -> void:
		await Lecciones.olvida()
		Ui.aviso("La guía volverá a aparecer", "bueno"), 17)))


static func _a_la_derecha(b: Control) -> Control:
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.custom_minimum_size.x = 190
	return b


# ───────────────────────── cuenta ─────────────────────────
func _cuenta() -> void:
	var yo := _ver
	var es := Ui.col(0)
	es.add_child(Giro.con("Consultando tu cuenta…"))
	_c.add_child(es)
	var r := await Red.llama("cuenta")
	if not is_inside_tree() or _ver != yo or not is_instance_valid(es):
		return
	Pantalla.vacia(_c)
	if not r.ok:
		_c.add_child(Ui.t(r.e, 18, Ui.MAL))
		_c.add_child(Ui.b("Reintentar", "azul", _pinta))
		return
	_cta = r.r
	var correo: String = _cta.get("email", "") if _cta.get("email") is String else ""
	var f := _linea("Jugador: %s" % _cta.get("nick", ""), "Es el nombre que ven los demás. Se puede cambiar una vez cada dos días.")
	f.add_child(_a_la_derecha(Ui.b("Cambiar nombre", "azul", _renombra, 17)))
	if correo == "" and not _cta.get("cod", false):
		var av := Ui.fil(10)
		av.add_child(Ui.ico("g:info", 26, Color("#ffb066")))
		av.add_child(Ui.parrafo("Tu cuenta solo existe en este teléfono. Enlaza un correo o guarda un código de recuperación para no perderla nunca.", 17, Color("#ffcf9a")))
		_c.add_child(Ui.panel("Negro", av))
	f = _linea("Correo: " + (correo if correo != "" else "sin enlazar"), "Con el correo y una contraseña entras en tu cuenta desde cualquier teléfono.")
	f.add_child(_a_la_derecha(Ui.b("Enlazar correo" if correo == "" else "Cambiar", "oro" if correo == "" else "azul", _enlaza, 17)))
	f = _linea("Código de recuperación" + (": creado" if _cta.get("cod", false) else ": sin crear"), "Otra forma de recuperar la cuenta si pierdes el teléfono. Al crear uno nuevo, el anterior deja de servir.")
	f.add_child(_a_la_derecha(Ui.b("Crear código", "oro" if not _cta.get("cod", false) else "azul", _codigo, 17)))
	f = _linea("Dispositivos: %d" % int(_cta.get("disp", 1)), "Cierra la sesión en todos los demás teléfonos si has perdido uno o crees que alguien usa tu cuenta.")
	f.add_child(_a_la_derecha(Ui.b("Solo este", "azul", _solo, 17)))
	_c.add_child(Ui.divisor())
	f = _linea("Cerrar sesión", "Vuelve a la pantalla de acceso para entrar con otra cuenta.")
	f.add_child(_a_la_derecha(Ui.b("Cerrar sesión", "gris", _sal, 17)))
	f = _linea("Borrar la cuenta", "Elimina para siempre tus héroes, objetos y datos.")
	f.add_child(_a_la_derecha(Ui.b("Borrar cuenta", "rojo", _borra, 17)))


func _renombra() -> void:
	var n: Variant = await Ui.pide("Cambiar nombre de jugador", "Entre 3 y 16 letras, números o guiones bajos.", _cta.get("nick", ""), 16)
	if n == null or n == "" or n == _cta.get("nick", ""):
		return
	var r: Variant = await Ui.llama("renombra", {"nick": n})
	if r != null:
		Sesion.E.nick = r.get("nick", n)
		Ui.aviso("Ahora te llamas %s" % Sesion.E.nick, "bueno")
		_pinta()


func _enlaza() -> void:
	var d := Ui.dialogo("Enlazar correo")
	d[1].add_child(Ui.parrafo("Servirá para entrar en tu cuenta desde otro teléfono. No se usa para nada más.", 17, Ui.SUAVE))
	var m := Ui.campo("Correo electrónico", 100, _cta.get("email", "") if _cta.get("email") is String else "")
	m.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_EMAIL_ADDRESS
	var p := Ui.campo("Contraseña (8 caracteres o más)", 72)
	p.secret = true
	var p2 := Ui.campo("Repite la contraseña", 72)
	p2.secret = true
	for x in [m, p, p2]:
		d[1].add_child(x)
	var f := Ui.fil(14)
	f.alignment = BoxContainer.ALIGNMENT_CENTER
	f.add_child(Ui.b("Enlazar", "oro", func() -> void:
		if p.text != p2.text:
			Ui.aviso("Las contraseñas no coinciden", "error")
			return
		var r: Variant = await Ui.llama("vincula", {"email": m.text.strip_edges(), "pass": p.text})
		if r != null:
			Ui.quita_dialogo(d[0])
			Ui.aviso("Correo enlazado: ya puedes entrar con él desde cualquier teléfono", "bueno", "", 5.0)
			_pinta()))
	f.add_child(Ui.b("Cancelar", "gris", func() -> void: Ui.quita_dialogo(d[0])))
	d[1].add_child(f)


func _codigo() -> void:
	if _cta.get("cod", false) and await Ui.pregunta("Crear otro código", "El código anterior dejará de funcionar.", ["Crear", "Cancelar"]) != 0:
		return
	var r: Variant = await Ui.llama("codigo")
	if r != null:
		await preload("res://guiones/pantallas/acceso.gd").muestra_codigo(r.cod, "Apúntalo o guárdalo en un lugar seguro: no volverá a mostrarse.")
		_pinta()


func _solo() -> void:
	if await Ui.pregunta("Cerrar las demás sesiones", "Los otros teléfonos dejarán de tener acceso a tu cuenta. Para volver a entrar desde ellos harán falta el correo o el código.", ["Cerrar las demás", "Cancelar"]) != 0:
		return
	var r: Variant = await Ui.llama("solo_aqui", {"dev": Config.dispositivo()})
	if r != null:
		Ui.aviso("Listo: tu cuenta solo está abierta aquí", "bueno")
		await Red.renueva()
		_pinta()


func _sal() -> void:
	var sin_nada: bool = not (_cta.get("email") is String and _cta.email != "") and not _cta.get("cod", false)
	var t := "Podrás volver a entrar desde este teléfono." if not sin_nada else "Esta cuenta no tiene correo ni código de recuperación. Podrás volver a ella desde este teléfono mientras no borres los datos del juego."
	if await Ui.pregunta("Cerrar sesión", t, ["Cerrar sesión", "Cancelar"], ["rojo", "gris"]) != 0:
		return
	Red.cierra()
	Config.pon_fuera(true)
	Red.expulsado.emit("")


func _borra() -> void:
	var n: Variant = await Ui.pide("Borrar la cuenta", "Se eliminarán tus héroes, tus objetos, tus logros y todos tus datos. [b]No se puede deshacer.[/b]\n\nEscribe tu nombre de jugador, [b]%s[/b], para confirmar." % _cta.get("nick", ""), "", 16)
	if n == null:
		return
	if n != _cta.get("nick", ""):
		Ui.aviso("El nombre no coincide", "error")
		return
	var r: Variant = await Ui.llama("borra_cuenta", {"nick": n})
	if r == null:
		return
	Red.cierra()
	Config.nuevo_dispositivo()
	Config.pon_refresco("")
	Config.pon_conocida(false)
	Red.expulsado.emit("Tu cuenta y todos sus datos se han borrado")


# ───────────────────────── servidor ─────────────────────────
func _servidor() -> void:
	var s: Dictionary = Sesion.srv if Sesion.srv is Dictionary else {}
	var f := _linea("Servidor: %s" % s.get("nombre", "sin conexión"), Red.url())
	var l := Ui.t("%d ms" % int(Red.latencia) if Red.vivo() else "Desconectado", 19, Ui.BIEN if Red.vivo() and Red.latencia < 120 else Color("#ffb066"), Ui.gorda)
	f.add_child(l)
	f = _linea("Versión del juego", "Aplicación %s · servidor %s · protocolo %s" % [Config.VERSION, s.get("version", "—"), Config.PROTOCOLO])
	if s.get("apk", "") != "":
		f.add_child(_a_la_derecha(Ui.b("Descargar la última", "gris", func() -> void: OS.shell_open(s.apk), 16)))
	f = _linea("Datos usados en esta sesión", "Recibidos %s · enviados %s" % [_mb(Red.recibido), _mb(Red.enviado)])
	_c.add_child(Ui.divisor())
	f = _linea("Cambiar de servidor", "Cada servidor tiene sus propias cuentas. Se elige en la pantalla de acceso.")
	f.add_child(_a_la_derecha(Ui.b("Ir al acceso", "gris", func() -> void:
		if await Ui.pregunta("Cambiar de servidor", "Se cerrará la partida y volverás a la pantalla de acceso.", ["Continuar", "Cancelar"]) == 0:
			Red.cierra()
			Config.pon_fuera(true)
			Red.expulsado.emit(""), 17)))


static func _mb(b: float) -> String:
	return "%s MB" % ("%.1f" % (b / 1048576.0)).replace(".", ",")
