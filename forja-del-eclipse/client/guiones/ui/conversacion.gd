class_name Conversacion
extends VBoxContainer
## Una conversación: mensajes y caja para escribir. Canales: «mundo», «gremio», «sala» o el uid de un amigo.

const FRASES := ["¡Listos!", "Un momento", "¡Vamos!", "¡Buena partida!", "Necesito ayuda", "¡Gracias!", "¿Repetimos?"]

var k := ""
var frases := false                 ## fila de frases rápidas
var _l := Ui.col(7)
var _des: ScrollContainer
var _caja := Ui.fil(8)
var _campo: LineEdit
var _frases: ScrollContainer
var _vacio: Label
var _pinta := 0
var _espera := 0.0


func _init(canal := "", con_frases := false) -> void:
	k = canal
	frases = con_frases
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	add_theme_constant_override("separation", 7)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	_vacio = Ui.parrafo("", 16, Ui.TENUE)
	_vacio.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(_vacio)
	_des = Ui.desliza(_l)
	add_child(_des)
	var ff := Ui.fil(6)
	for s: String in FRASES:
		var b := Ui.b(s, "gris", func() -> void: _di(s), 15)
		b.custom_minimum_size.y = 38
		ff.add_child(b)
	_frases = Ui.desliza(ff, true)
	_frases.size_flags_vertical = Control.SIZE_SHRINK_END
	_frases.custom_minimum_size.y = 42
	_frases.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
	add_child(_frases)
	_campo = Ui.campo("Escribe un mensaje…", 200)
	_campo.text_submitted.connect(func(s: String) -> void: _di(s))
	_caja.add_child(_campo)
	var e := Ui.bi("volver_f", func() -> void: _di(_campo.text), 48, "redondo")
	e.espejo = true
	_caja.add_child(e)
	add_child(_caja)
	Charla.nueva.connect(func(q: String, x: Dictionary) -> void:
		if q == k:
			_suma(x))
	Charla.cambia.connect(func() -> void:
		await Ui.suelto()
		if is_inside_tree() and k != "sala" and _cuantas() != _pinta:
			_todo())
	Grupo.charla.connect(func(u: String, n: String, t: String) -> void:
		if k == "sala":
			_suma(_de_sala([u, n, t])))
	pon(k)


## Cambia de canal.
func pon(canal: String) -> void:
	k = canal
	_todo()


func _notification(q: int) -> void:
	if q == NOTIFICATION_VISIBILITY_CHANGED and is_node_ready():
		_mira()
	elif q == NOTIFICATION_EXIT_TREE and Charla.mirando == k:
		Charla.mirando = ""


func _mira() -> void:
	if is_visible_in_tree():
		if k != "sala":
			Charla.mirando = k
			Charla.leido(k)
		_baja()
	elif Charla.mirando == k:
		Charla.mirando = ""


func _lineas() -> Array:
	if k == "sala":
		return Grupo.lineas.map(_de_sala)
	return Charla.canales.get(k, {}).get("l", [])


func _cuantas() -> int:
	return _lineas().size() if k == "sala" or Charla.canales.has(k) else -1


func _de_sala(x: Array) -> Dictionary:
	var m := Grupo.miembro(x[0])
	return {"u": x[0], "n": x[1], "t": x[2], "c": m.get("c", ""), "l": int(m.get("l", 0)), "g": m.get("g", ""), "ti": "", "f": "", "look": m.get("look")}


func _todo() -> void:
	if not is_node_ready():
		return
	Pantalla.vacia(_l)
	var hay: bool = k == "sala" or Charla.canales.has(k)
	var l := _lineas()
	_pinta = _cuantas()
	for x: Dictionary in l:
		_l.add_child(_linea(x))
	_vacio.visible = l.is_empty()
	if not Config.v("chat") and k != "sala":
		_vacio.text = "El chat está desactivado. Puedes activarlo en Ajustes."
	elif not hay:
		_vacio.text = "Conectando con la conversación…"
	else:
		_vacio.text = "Todavía no hay mensajes. ¡Rompe el hielo!"
	_caja.visible = hay
	_frases.visible = hay and frases
	_mira()


func _suma(x: Dictionary) -> void:
	_vacio.visible = false
	_pinta += 1
	var abajo := _des.scroll_vertical >= _des.get_v_scroll_bar().max_value - _des.size.y - 40
	_l.add_child(_linea(x))
	while _l.get_child_count() > Charla.TOPE:
		var v := _l.get_child(0)
		_l.remove_child(v)
		v.queue_free()
	if abajo or x.u == Red.uid:
		_baja()
	if k != "sala":
		_pinta = _cuantas()


func _baja() -> void:
	for i in 3:
		await get_tree().process_frame
		if not is_instance_valid(_des) or not is_inside_tree():
			return
		_des.scroll_vertical = int(_des.get_v_scroll_bar().max_value)


func _linea(x: Dictionary) -> Control:
	var mio: bool = x.u == Red.uid
	var f := Ui.fil(8)
	var c := Persona.cara({"c": x.c if x.c != "" else "caballero", "look": x.get("look")}, 38)
	c.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	f.add_child(c)
	var t := Ui.col(-1)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var n := Ui.fil(6)
	n.add_child(Ui.t(x.n, 16, Persona.color(x.c) if not mio else Ui.ORO, Ui.gorda))
	if x.g != "" and k != "gremio":
		n.add_child(Ui.t("‹%s›" % x.g, 14, Color("#8cf0a0")))
	var ti: Dictionary = Datos.titulos.get(x.ti, {})
	if not ti.is_empty():
		n.add_child(Ui.t(ti.name, 14, Color(ti.color).lerp(Color.WHITE, .2), Ui.cursiva))
	n.add_child(Ui.hueco())
	var h := _hora(x.f)
	if h != "":
		n.add_child(Ui.t(h, 13, Ui.TENUE))
	t.add_child(n)
	t.add_child(Ui.parrafo(x.t, 17))
	f.add_child(t)
	var b := Button.new()
	b.theme_type_variation = "Llano"
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_filter = Control.MOUSE_FILTER_PASS
	if not mio:
		b.pressed.connect(func() -> void: Persona.opciones(x.u, x.n))
	return Contiene.new(b, f, Vector4(2, 1, 2, 1))


static func _hora(f: String) -> String:
	if f == "":
		return ""
	var t := Time.get_unix_time_from_datetime_string(f.left(19))
	var z := int(Time.get_time_zone_from_system().get("bias", 0)) * 60
	var hoy := Sesion.ahora()
	var d := Time.get_datetime_dict_from_unix_time(int(t) + z)
	if hoy - t > 86400:
		return "%d/%d %02d:%02d" % [d.day, d.month, d.hour, d.minute]
	return "%02d:%02d" % [d.hour, d.minute]


func _di(s: String) -> void:
	s = s.strip_edges()
	var t := Time.get_ticks_msec() / 1000.0
	if s == "":
		return
	if t < _espera:
		Ui.aviso("Espera un instante antes de escribir otra vez", "aviso")
		return
	_espera = t + .9
	if k == "sala":
		if not Grupo.dentro():
			return
		Grupo.ordena({"k": "chat", "t": s})
	elif not await Charla.di(k, s):
		return
	if is_instance_valid(_campo):
		_campo.clear()
