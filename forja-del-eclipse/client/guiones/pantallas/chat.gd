extends Pantalla
## Conversaciones: el mundo, el gremio, la sala y los mensajes privados.

var _k := "mundo"
var _lista: VBoxContainer
var _conv: Conversacion
var _tit_c: Label
var _pie: HBoxContainer


func monta() -> void:
	titulo = "Chat"
	super()
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	_lista = Ui.col(6)
	var p := Ui.panel("", Ui.desliza(_lista))
	p.custom_minimum_size.x = 330
	f.add_child(p)
	var d := Ui.col(6)
	_tit_c = Ui.t("", 21, Ui.ORO, Ui.titular)
	_pie = Ui.fil(8)
	_pie.add_child(_tit_c)
	_tit_c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	d.add_child(_pie)
	_conv = Conversacion.new("mundo", false)
	d.add_child(_conv)
	var q := Ui.panel("", d)
	q.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(q)
	Charla.cambia.connect(rehaz.bind(_canales))
	Charla.nueva.connect(func(_c: String, _l: Dictionary) -> void: rehaz(_canales))
	Grupo.cambia.connect(rehaz.bind(_canales))


func abre(a: Dictionary) -> void:
	if a.get("con", "") != "":
		_canales()
		if await Charla.privada(a.con, a.get("n", "")):
			_pon(a.con)
		return
	if a.has("canal"):
		_k = a.canal
	elif not (Charla.canales.has(_k) or _k == "sala"):
		_k = "sala" if Grupo.dentro() else "mundo"
	_pon(_k)
	if await Amigos.pide() and is_inside_tree():
		_canales()


func refresca(q: Dictionary) -> void:
	if q.is_empty() or q.has("amigos") or q.has("gremio"):
		_canales()


func _pon(k: String) -> void:
	_k = k
	_conv.frases = k == "sala"
	_conv.pon(k)
	_canales()


func _canales() -> void:
	if not is_inside_tree():
		return
	var des := (_lista.get_parent() as ScrollContainer).scroll_vertical
	Pantalla.vacia(_lista)
	_fila("mundo", "Mundo", "Todos los Forjados", "g:mundo", Color("#9fc4ff"))
	if Sesion.E.get("gremio") is Dictionary:
		_fila("gremio", Sesion.E.gremio.get("nombre", "Gremio"), "Tu gremio", "g:gremio", Color("#8cf0a0"))
	if Grupo.dentro():
		_fila("sala", "Sala %s" % Grupo.cod, "%d de %d jugadores" % [Grupo.ms.size(), Grupo.maximo], "g:grupo", Color("#8cd0ff"))
	var priv: Array = Charla.canales.keys().filter(func(k: String) -> bool: return Charla.canales[k].get("u", "") != "")
	priv.sort_custom(func(a: String, b: String) -> bool: return _fecha(a) > _fecha(b))
	if not priv.is_empty():
		_lista.add_child(Ui.t("Privados", 17, Ui.ORO, Ui.titular))
		for k: String in priv:
			_amigo(k, Amigos.de(k), Charla.canales[k].t)
	var otros := Amigos.con_estado(0).filter(func(a: Dictionary) -> bool: return not Charla.canales.has(a.u))
	if not otros.is_empty():
		_lista.add_child(Ui.t("Escribir a un amigo", 17, Ui.ORO, Ui.titular))
		for a: Dictionary in otros:
			_amigo(a.u, a, a.n)
	(_lista.get_parent() as ScrollContainer).set_deferred("scroll_vertical", des)
	# cabecera de la conversación
	while _pie.get_child_count() > 1:
		var v := _pie.get_child(1)
		_pie.remove_child(v)
		v.queue_free()
	match _k:
		"mundo":
			_tit_c.text = "Chat del mundo"
		"gremio":
			_tit_c.text = "Chat del gremio"
		"sala":
			_tit_c.text = "Chat de la sala"
		_:
			var n: String = Charla.canales.get(_k, {}).get("t", "")
			_tit_c.text = n
			_pie.add_child(Ui.b("Opciones", "gris", func() -> void: Persona.opciones(_k, n), 16))


func _fecha(k: String) -> String:
	var l: Array = Charla.canales[k].l
	return "" if l.is_empty() else String(l.back().f)


func _boton(k: String, f: Control) -> void:
	var b := Button.new()
	b.theme_type_variation = "Fila"
	b.toggle_mode = true
	b.set_pressed_no_signal(k == _k)
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_filter = Control.MOUSE_FILTER_PASS
	b.toggled.connect(func(_v: bool) -> void:
		Sonido.toca("pestana")
		if Charla.canales.has(k) or k == "sala":
			_pon(k)
		else:
			abre({"con": k, "n": Amigos.de(k).get("n", "")}))
	_lista.add_child(Contiene.new(b, f, Vector4(10, 6, 10, 6)))


func _globo(k: String) -> int:
	return int(Charla.canales.get(k, {}).get("n", 0)) if k != _k else 0


func _fila(k: String, n: String, s: String, ic: String, c: Color) -> void:
	var f := Ui.fil(10)
	f.add_child(Medallon.new(ic, 46, c))
	var t := Ui.col(-2)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.add_child(Ui.t(n, 18, c.lerp(Color.WHITE, .4), Ui.gorda))
	t.add_child(Ui.t(s, 14, Ui.SUAVE))
	f.add_child(t)
	if _globo(k) > 0:
		f.add_child(Globo.new(_globo(k)))
	_boton(k, f)


func _amigo(k: String, a: Dictionary, n: String) -> void:
	var f := Ui.fil(10)
	var c := Persona.cara(a if not a.is_empty() else {"c": _clase_de(k)}, 46)
	c.nivel = 0
	c.luz = 1 if a.get("on", false) else 0
	f.add_child(c)
	var t := Ui.col(-2)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.add_child(Ui.t(n, 18, Ui.TXT, Ui.gorda))
	var l: Array = Charla.canales.get(k, {}).get("l", [])
	var s := Ui.t(l.back().t if not l.is_empty() else Persona.donde(a) if not a.is_empty() else "", 14, Ui.SUAVE)
	s.clip_text = true
	s.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	t.add_child(s)
	f.add_child(t)
	if _globo(k) > 0:
		f.add_child(Globo.new(_globo(k)))
	_boton(k, f)


func _clase_de(k: String) -> String:
	for x: Dictionary in Charla.canales.get(k, {}).get("l", []):
		if x.u == k and x.c != "":
			return x.c
	return "caballero"


class Globo extends Control:
	var n := 0

	func _init(v: int) -> void:
		n = v
		custom_minimum_size = Vector2(30, 30)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		size_flags_vertical = Control.SIZE_SHRINK_CENTER

	func _draw() -> void:
		Ui.globo(self, size / 2, n)
