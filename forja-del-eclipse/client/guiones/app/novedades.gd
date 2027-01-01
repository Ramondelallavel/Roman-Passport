class_name Novedades
extends CanvasLayer
## Todo lo que el servidor cuenta fuera de turno: recompensas, progreso, invitaciones, anuncios y la espera del Coliseo.

const CART := {"nivel": "g:subir", "mision": "me_misiones", "clase": "me_heroes", "logro": "me_logros", "temporada": "me_temporada", "titulo": "me_ranking", "secreto": "me_codice", "prestigio": "me_prestigio", "mundial": "me_mundial", "record": "me_mazmorra"}

static var yo: Novedades
static var cola_modo := ""         ## modo del Coliseo en el que se busca rival
static var cola_t := 0.0
static var anc := {}               ## ancestrales ya celebrados en la partida: def → instante

var partida: Partida = null
var _llena := -60000             ## último aviso de bolsa llena durante una partida
var _raiz := Control.new()
var _rot := Rotulo.new()
var _tarj := VBoxContainer.new()
var _busca := Busca.new()


func _init() -> void:
	layer = 21
	yo = self
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	_raiz.set_anchors_preset(Control.PRESET_FULL_RECT)
	_raiz.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_raiz.theme = Ui.tema
	add_child(_raiz)
	_rot.set_anchors_preset(Control.PRESET_FULL_RECT)
	_raiz.add_child(_rot)
	_tarj.set_anchors_preset(Control.PRESET_CENTER_RIGHT)
	_tarj.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_tarj.grow_vertical = Control.GROW_DIRECTION_BOTH
	_tarj.offset_right = -14
	_tarj.add_theme_constant_override("separation", 8)
	_tarj.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_raiz.add_child(_tarj)
	_raiz.add_child(_busca)
	Sesion.hecho.connect(_hecho)
	Sesion.ganado.connect(_ganado)
	Red.aviso.connect(_aviso)
	Red.estado_cambia.connect(func(e: int) -> void:
		if e != Red.EN_LINEA:
			cola_modo = "")


## Tras un corte breve, o al volver a abrir el juego, se puede seguir en la cola del Coliseo.
static func retoma_cola() -> void:
	if Sesion.cola is Dictionary:
		cola_modo = Sesion.cola.get("modo", "")
		cola_t = Time.get_ticks_msec() / 1000.0 - float(Sesion.cola.get("seg", 0))


## Jugando, sin ninguna ventana delante: ahí manda el HUD de la partida.
func _en_juego() -> bool:
	return partida != null and is_instance_valid(partida) and not Ui.tapado()


# ───────────────────────── recompensas ─────────────────────────
func _ganado(g: Dictionary) -> void:
	if g.get("partida", false) or _en_juego():
		# el botín de la partida lo enseña su HUD en cuanto cae; aquí solo lo que no se ve
		if int(g.get("cor", 0)) > 0 and Time.get_ticks_msec() - _llena > 60000:
			_llena = Time.get_ticks_msec()
			Ui.aviso("Tu bolsa está llena: lo que recojas te espera en el correo", "aviso", "me_correo", 5.0)
		return
	var l := lista(g)
	for a: Dictionary in Sesion._l(g, "av"):
		if a.k == "ancestral":  # sale aparte, en su cinemática: aquí le quitaría la sorpresa
			l = l.filter(func(e: Dictionary) -> bool: return not (e.get("it") is Dictionary and int(e.it.r) == 6 and e.it.d == a.id))
	if g.get("otr") is Array:
		for s in g.otr:
			Ui.aviso(str(s), "tesoro")
	if int(g.get("cor", 0)) > 0:
		Ui.aviso("Tu bolsa está llena: %d objetos te esperan en el correo" % int(g.cor), "aviso", "me_correo", 5.0)
	if l.is_empty():
		return
	var cofre: String = g.get("cof", "")
	if cofre != "" or not Sesion._l(g, "it").is_empty() or l.size() > 4:
		Hallazgo.premios(Datos.cofres.get(cofre, {}).get("name", "¡Recompensa!"), l, "", cofre)
	else:
		cosas(l)


## Entradas de Rejilla para lo ganado; los objetos primero y de mayor a menor rareza.
static func lista(g: Dictionary) -> Array:
	var l := []
	var clase: String = Sesion.heroe().get("cls", "")
	for id in Sesion._l(g, "it"):
		var it := Sesion.item(id)
		if it.is_empty():
			continue
		var x := Rejilla.de_item(it, clase)
		x.w = false
		x.nom = Datos.objetos.get(it.d, {}).get("name", "Objeto")
		x.txt = "%s · %s · poder %d" % [x.nom, Datos.rareza_n(int(it.r)), int(it.get("pw", 0))]
		l.append(x)
	l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return int(a.r) < int(b.r))
	for x in Premio.lista({"xp": g.get("xp", 0), "cur": g.get("cur"), "mat": g.get("mat")}):
		l.append(x)
	return l


## Aviso breve con iconos y cantidades.
static func cosas(l: Array) -> void:
	var f := Ui.fil(14)
	for x in l:
		var g := Ui.fil(4)
		g.add_child(Ui.ico(x.ic, 30))
		g.add_child(Ui.t("+" + String(x.get("n", "1")).trim_prefix("×").trim_prefix("+"), 20, Ui.ORO, Ui.gorda))
		f.add_child(g)
	var p := Ui.panel("Negro", f)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	p.set_meta("txt", "")
	p.set_meta("fin", Time.get_ticks_msec() + 2600)
	Ui.avisos.add_child(p)
	Sonido.toca("oro")


# ───────────────────────── progreso ─────────────────────────
func rotulo(t: String, sub := "", ic := "", c := Ui.ORO) -> void:
	if _en_juego():
		partida.hud.rotulo(t, sub, "mision")
	else:
		_rot.pon(t, sub, ic, c)


func _hecho(av: Array) -> void:
	for a: Dictionary in av:
		var n := int(a.get("n", 0))
		var t: String = a.get("t", "")
		match String(a.k):
			"nivel":
				if not _en_juego():
					rotulo("¡Nivel %d!" % n, t, CART.nivel)
					Sonido.toca("nivel")
			"mision":
				rotulo("Nueva misión", t, CART.mision)
			"mision_lista":
				rotulo("Misión completada", t, CART.mision, Color("#a8f08a"))
				Sonido.toca("mision")
			"tarea":
				Ui.aviso("Encargo completado: " + t, "bueno", "me_misiones")
			"tareas_todas":
				rotulo("¡Todos los encargos del día!" if a.id == "dia" else "¡Todos los encargos de la semana!", "Tienes un cofre de regalo", CART.mision)
			"prestigio":
				rotulo("Prestigio %d" % n, t + " vuelve a empezar, más fuerte que nunca", CART.prestigio, Color("#ffb46a"))
				Sonido.toca("fanfarria")
			"clase":
				rotulo("¡Nueva clase!", "%s ya está disponible al crear un héroe" % t, CART.clase, Datos.CLASE_C.get(a.id, Ui.ORO))
				Sonido.toca("fanfarria")
			"ancestral":
				if Time.get_ticks_msec() - int(anc.get(a.id, -99999)) < 40000:  # la escena salió al recogerlo
					anc.erase(a.id)
					Ui.aviso("%s: ancestral n.º %d del mundo" % [t, n], "tesoro", "", 7.0)
				else:
					Hallazgo.ancestral(a.id, n, Sesion.heroe().get("cls", ""), "", _en_juego())
			"correo":
				Sesion.E.correo = int(Sesion.E.get("correo", 0)) + maxi(1, n)
				Sesion.cambia.emit({"correo": 1})
				Ui.aviso("Correo nuevo" + (": " + t if t != "" else ""), "aviso", "me_correo")
			"buzon_lleno":
				Ui.aviso("Tu buzón está lleno: recoge tus cartas", "error", "me_correo", 5.0)
			"logro":
				rotulo("Logro conseguido", t, CART.logro, Color("#ffe08a"))
				Sonido.toca("aviso")
			"temporada":
				Ui.aviso("Nivel %d de temporada" % n, "bueno", "me_temporada")
			"secreto":
				rotulo("Secreto descubierto", t, CART.secreto, Color("#c8a8ff"))
			"titulo":
				Ui.aviso("Nuevo título: " + t, "tesoro", "me_ranking")
			"record":
				rotulo("¡Nuevo récord!", "%s en %s" % [t, Datos.tiempo(n)], CART.record)


# ───────────────────────── avisos del servidor ─────────────────────────
func _aviso(cod: int, d: Variant) -> void:
	var x: Dictionary = d if d is Dictionary else {}
	match cod:
		-2:
			tarjeta("Solicitud de amistad", "[b]%s[/b] quiere ser tu amigo" % x.get("n", "Alguien"), "me_amigos", "Aceptar", func() -> void: Persona.pide(x.u))
			Amigos.olvida()
			Sesion.cambia.emit({"amigos": 1})
		-3:
			Ui.aviso("%s y tú ya sois amigos" % x.get("n", ""), "bueno", "me_amigos")
			Amigos.olvida()
			Sesion.cambia.emit({"amigos": 1})
		1:
			Sesion.E.correo = int(Sesion.E.get("correo", 0)) + 1
			Sesion.cambia.emit({"correo": 1})
			Ui.aviso("Correo nuevo" + (": " + String(x.asunto) if x.get("asunto", "") != "" else ""), "aviso", "me_correo")
		2:
			_gremio(x)
		3:
			tarjeta("Invitación de gremio", "%s te invita a unirte a [b]%s[/b]" % [x.get("de", "Alguien"), x.get("nombre", "")], "me_gremio", "Unirme", func() -> void:
				var r: Variant = await Ui.opera("gremio_entra", {"g": x.g})
				if r != null:
					Sonido.toca("entra")
					Sesion.recarga())
		4:
			if Grupo.cod == x.get("cod", "-"):
				return
			var de: Dictionary = x.get("de", {}) if x.get("de") is Dictionary else {}
			tarjeta("Invitación a jugar", "[b]%s[/b] te invita: %s" % [de.get("n", "Un amigo"), Viaje.dice(x.get("act"))], de, "Unirme", func() -> void:
				if Grupo.dentro():
					await Grupo.sal()
				if await Grupo.entra(x.cod) and not _en_juego():
					Ui.abre("multijugador"))
			Sonido.toca("cuerno")
		5:
			Ui.pregunta("Aviso del servidor", x.get("t", ""), ["Entendido"], ["oro"])
		6:
			rotulo("Anuncio", x.get("t", ""), "me_noticias", Ui.AZUL)
			Ui.aviso(x.get("t", ""), "aviso", "me_noticias", 9.0)
		7 when Config.v("avisos"):
			_pregona("%s ha conseguido %s, ancestral n.º %d del mundo" % [x.get("nick", ""), x.get("nom", ""), int(x.get("n", 0))], x.get("nick", "") == Sesion.E.get("nick", ""))
		8:
			var m: Variant = Sesion.E.get("mundo", {}).get("mun")
			if m is Dictionary:
				m.merge({"boss": x.get("boss", ""), "reg": x.get("reg", ""), "fin": x.get("fin", 0), "act": true}, true)
			rotulo(x.get("nom", "Jefe mundial"), "Ha despertado un jefe mundial %s" % Datos.con("en", Datos.reg.get(x.get("reg", ""), {"name": "Ardehm"})), CART.mundial, Color("#ff9a7a"))
			Sonido.toca("rugido", .7)
			Sesion.cambia.emit({"mundo": 1})
		10:
			if x.get("k", "") == "busca":
				cola_modo = x.modo
				cola_t = Time.get_ticks_msec() / 1000.0
			else:
				cola_modo = ""
				if x.get("t", "") != "":
					Ui.aviso(x.t, "aviso")


## El hallazgo propio se anuncia cuando termina su cinemática.
func _pregona(s: String, mio: bool) -> void:
	if mio:
		await get_tree().create_timer(2.5).timeout
		while Hallazgo.ocupado():
			await get_tree().create_timer(.4).timeout
	Ui.aviso(s, "tesoro", "", 7.0)


func _gremio(x: Dictionary) -> void:
	var n: String = x.get("nombre", "")
	match String(x.get("k", "")):
		"entra":
			Ui.aviso("Has entrado en el gremio %s" % n, "bueno", "me_gremio", 5.0)
			Sesion.recarga()
		"pide":
			Ui.aviso("%s quiere entrar en tu gremio" % x.get("de", x.get("nick", "Alguien")), "aviso", "me_gremio")
		"rango":
			Ui.aviso("Ha cambiado tu rango en el gremio", "bueno", "me_gremio")
			Sesion.recarga()
		"nivel":
			rotulo("¡Tu gremio sube de nivel!", n, "me_gremio", Color("#a8f08a"))
		"jefe":
			rotulo("Jefe de gremio invocado", "Ayuda a los tuyos a derribarlo", "me_gremio", Color("#ff9a7a"))
		"disuelto":
			Ui.aviso("El gremio %s se ha disuelto" % n, "aviso", "me_gremio", 5.0)
			Sesion.recarga()
		"expulsado":
			Ui.aviso("Has dejado de pertenecer a %s" % n, "aviso", "me_gremio", 5.0)
			Sesion.recarga()


## Tarjeta con respuesta que no interrumpe lo que se está haciendo.
func tarjeta(titulo: String, texto: String, cara: Variant, si: String, cb: Callable, dura := 30.0) -> void:
	while _tarj.get_child_count() >= 3:
		var v := _tarj.get_child(0)
		_tarj.remove_child(v)
		v.queue_free()
	var c := Ui.col(8)
	var f := Ui.fil(12)
	if cara is Dictionary and cara.has("c"):
		f.add_child(Cara.clase(cara.c, 60, int(cara.get("l", 0))))
	else:
		f.add_child(Ui.ico(cara if cara is String else "me_grupo", 54))
	var t := Ui.col(2)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.add_child(Ui.t(titulo, 19, Ui.ORO, Ui.gorda))
	t.add_child(Ui.rico(texto, 17))
	f.add_child(t)
	c.add_child(f)
	var b := Ui.fil(10)
	b.alignment = BoxContainer.ALIGNMENT_END
	var p := Ui.panel("Ventana", c)
	p.custom_minimum_size.x = 380
	p.mouse_filter = Control.MOUSE_FILTER_STOP
	var fuera := func() -> void:
		if is_instance_valid(p) and not p.is_queued_for_deletion():
			p.queue_free()
	b.add_child(Ui.b("Ahora no", "gris", fuera, 17))
	b.add_child(Ui.b(si, "verde", func() -> void:
		fuera.call()
		cb.call(), 17))
	c.add_child(b)
	var bar := Barra.de(1, 1, Color("#ffb43a"), "", 6)
	bar.suave = false
	c.add_child(bar)
	_tarj.add_child(p)
	p.modulate.a = 0
	var tw := p.create_tween()
	tw.tween_property(p, "modulate:a", 1.0, .2)
	tw.tween_method(func(v: float) -> void: bar.pon(v, 1), 1.0, 0.0, dura)
	tw.tween_callback(fuera)


func _process(_d: float) -> void:
	_busca.visible = cola_modo != "" and not (Ui.pila.size() > 0 and Ui.pila.back().nombre == "coliseo")
	_busca.position = Vector2(_raiz.size.x / 2 - _busca.size.x / 2, 8 + Ui.borde.y)


# ───────────────────────── rótulo grande ─────────────────────────
class Rotulo extends Control:
	var _cola: Array = []
	var _a := {}
	var _t := 0.0

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func pon(t: String, sub: String, ic: String, c: Color) -> void:
		if _cola.size() > 7:
			_cola.pop_front()
		_cola.append({"t": t, "sub": sub, "ic": ic, "c": c})

	func _process(d: float) -> void:
		if _a.is_empty():
			if _cola.is_empty() or Hallazgo.ocupado():
				return
			_a = _cola.pop_front()
			_t = 0.0
		_t += d
		if _t > (2.9 if _cola.is_empty() else 1.9):
			_a = {}
		queue_redraw()

	func _draw() -> void:
		if _a.is_empty():
			return
		var fin := 2.9 if _cola.is_empty() else 1.9
		var a := clampf(_t / .18, 0, 1) * clampf((fin - _t) / .35, 0, 1)
		var e := 1.0 + .22 * pow(1.0 - clampf(_t / .22, 0, 1), 3)
		var c := Vector2(size.x / 2, size.y * .235)
		var tw := Ui.titular.get_string_size(_a.t, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.tam(30)).x
		var sw := Ui.letra.get_string_size(_a.sub, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.tam(19)).x
		var w := maxf(tw, sw) + (190.0 if _a.ic != "" else 120.0)
		draw_set_transform(c, 0, Vector2(e, e))
		for i in 14:  # franja oscura que se desvanece a los lados
			var f := 1.0 - i / 14.0
			draw_rect(Rect2(-w / 2 - 60 + 60 * (1 - f) * 2, -46, w + 120 - 120 * (1 - f) * 2, 92), Color(.02, .015, .035, .085 * a))
		Ui.nueve(get_canvas_item(), "divisor", Rect2(-w / 2 - 20, -50, w + 40, 8), Color(1, 1, 1, a))
		Ui.nueve(get_canvas_item(), "divisor", Rect2(-w / 2 - 20, 43, w + 40, 8), Color(1, 1, 1, a))
		var x := 0.0
		if _a.ic != "":
			x = 34.0
			Ui.dibuja(self, "brillo", Rect2(-w / 2 - 14, -56, 112, 112), Color(_a.c, .55 * a))
			Ui.dibuja(self, _a.ic, Rect2(-w / 2 + 8, -34, 68, 68), Color(1, 1, 1, a))
		Ui.escribe(self, Ui.titular, Vector2(x, 2 if _a.sub != "" else 11), _a.t, Ui.tam(30), Color(_a.c, a), 1, 8)
		if _a.sub != "":
			Ui.escribe(self, Ui.letra, Vector2(x, 29), _a.sub, Ui.tam(19), Color(1, .97, .9, a), 1, 5)
		draw_set_transform(Vector2.ZERO)


## Espera de rival en el Coliseo, visible desde cualquier pantalla.
class Busca extends PanelContainer:
	var _l: Label

	func _init() -> void:
		theme_type_variation = "Placa"
		visible = false

	func _ready() -> void:
		var f := Ui.fil(10)
		f.add_child(Giro.new(28))
		_l = Ui.t("", 18, Ui.TXT, Ui.gorda)
		f.add_child(_l)
		f.add_child(Ui.bi("g:no", func() -> void:
			var x: Variant = await Ui.llama("deja_cola")
			if x != null:
				Novedades.cola_modo = "", 34))
		add_child(f)

	func _process(_d: float) -> void:
		if visible:
			var s := "Buscando rival · %s" % Datos.tiempo(Time.get_ticks_msec() / 1000.0 - Novedades.cola_t)
			if s != _l.text:
				_l.text = s
