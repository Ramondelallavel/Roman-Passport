extends Pantalla
## Lista de héroes de la cuenta: elegir con cuál se juega, crear otro o borrarlo.

var _sel := 0
var _lista: VBoxContainer
var _vit: Vitrina
var _der: VBoxContainer


func _init() -> void:
	super()
	monedas = []


func monta() -> void:
	titulo = "Tus héroes"
	super()
	var f := Ui.fil(14)
	cuerpo.add_child(f)
	_lista = Ui.col(8)
	var d := Ui.desliza(_lista)
	d.custom_minimum_size.x = 470
	d.size_flags_horizontal = Control.SIZE_FILL
	f.add_child(d)
	_vit = Vitrina.new()
	_vit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(_vit)
	_der = Ui.col(8)
	var p := Ui.panel("", _der)
	p.custom_minimum_size.x = 300
	f.add_child(p)


func abre(_a: Dictionary) -> void:
	_sel = int(Sesion.heroe().get("id", 0))
	_pinta()


func refresca(q: Dictionary) -> void:
	if q.is_empty() or q.has("ch") or q.has("it"):
		_pinta()


func _pinta() -> void:
	Pantalla.vacia(_lista)
	var ran := int(Datos.econ.progress.char_slots) + int(Sesion.doc("ran", 0))
	var l: Array = Sesion.E.get("ch", [])
	for h: Dictionary in l:
		var b := Button.new()
		b.theme_type_variation = "Fila"
		b.toggle_mode = true
		b.button_pressed = int(h.id) == _sel
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_filter = Control.MOUSE_FILTER_PASS
		b.custom_minimum_size.y = 104
		b.pressed.connect(func() -> void:
			Sonido.toca("pestana")
			_sel = int(h.id)
			_pinta())
		var f := Ui.fil(12)
		f.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 10)
		b.add_child(f)
		f.add_child(Cara.heroe(Aspecto.de_heroe(h, Sesion.equipo(int(h.id))), 78, int(h.lvl)))
		var c := Ui.col(0)
		c.alignment = BoxContainer.ALIGNMENT_CENTER
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c.add_child(Ui.t(h.name, 21, Ui.ORO, Ui.gorda))
		var pr := int(h.get("pr", 0))
		c.add_child(Ui.t("%s · nivel %d%s" % [Datos.clases[h.cls].name, int(h.lvl), " · prestigio %d" % pr if pr > 0 else ""], 16, Datos.CLASE_C.get(h.cls, Ui.TXT).lerp(Color.WHITE, .4)))
		c.add_child(Ui.t("%s · poder %s" % [Datos.reg.get(h.get("reg", ""), {}).get("name", ""), Datos.miles(int(h.get("pw", 0)))], 15, Ui.SUAVE))
		f.add_child(c)
		if int(h.id) == int(Sesion.heroe().get("id", 0)):
			f.add_child(Ui.t("En uso", 15, Ui.BIEN, Ui.gorda))
		_lista.add_child(b)
	for i in range(l.size(), ran):
		var b := Ui.b("Crear un héroe", "azul", func() -> void: Ui.abre("crear"), 20, "g:mas")
		b.custom_minimum_size.y = 74
		_lista.add_child(b)
	_lista.add_child(Ui.parrafo("Tienes %d de %d ranuras. La bolsa, el oro, los materiales y los logros son de la cuenta: los comparten todos tus héroes." % [l.size(), ran], 15, Ui.SUAVE))
	_elegido()


func _elegido() -> void:
	Pantalla.vacia(_der)
	var h := {}
	for x: Dictionary in Sesion.E.get("ch", []):
		if int(x.id) == _sel:
			h = x
	_vit.visible = not h.is_empty()
	if h.is_empty():
		return
	_vit.luz = Datos.CLASE_C.get(h.cls, Ui.ORO)
	_vit.heroe(Aspecto.de_heroe(h, Sesion.equipo(_sel)))
	_der.add_child(Ui.t(h.name, 25, Ui.ORO, Ui.titular, 1))
	_der.add_child(Ui.divisor())
	var est: Dictionary = h.get("est", {}) if h.get("est") is Dictionary else {}
	for q in [["Nivel", str(int(h.lvl))], ["Prestigio", str(int(h.get("pr", 0)))], ["Poder", Datos.miles(int(h.get("pw", 0)))], ["Ataque", Datos.miles(float(est.get("_atk", 0)))], ["Defensa", Datos.miles(float(est.get("_def", 0)))], ["Vida", Datos.miles(float(est.get("_hp", 0)))], ["Misiones", str(Sesion._l(h, "hec").size())]]:
		var f := Ui.fil(8)
		var a := Ui.t(q[0], 17, Ui.SUAVE)
		a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		f.add_child(a)
		f.add_child(Ui.t(q[1], 18, Ui.TXT, Ui.gorda))
		_der.add_child(f)
	_der.add_child(Ui.hueco())
	var en_uso := _sel == int(Sesion.heroe().get("id", 0))
	var b := Ui.b("En uso" if en_uso else "Jugar con %s" % h.name, "oro", func() -> void: _usa(h), 20)
	b.custom_minimum_size.y = 58
	b.disabled = en_uso
	_der.add_child(b)
	_der.add_child(Ui.b("Borrar héroe", "rojo", func() -> void: _borra(h), 16))


func _usa(h: Dictionary) -> void:
	var r: Variant = await Ui.opera("ajustes", {"sel": int(h.id)})
	if r == null:
		return
	Config.pon("heroe", int(h.id))
	Sesion.cambia.emit({"ch": 1, "it": 1})
	Sonido.toca("entra")
	Ui.cierra_todo()


func _borra(h: Dictionary) -> void:
	var n: Variant = await Ui.pide("Borrar a %s" % h.name, "Se perderán su nivel, sus talentos y sus misiones, y no se puede deshacer. Su equipo volverá a la bolsa.\n\nEscribe [b]%s[/b] para confirmar." % h.name, "", 14, "Nombre del héroe")
	if n == null:
		return
	if n != h.name:
		Ui.aviso("El nombre no coincide", "error")
		return
	var r: Variant = await Ui.opera("heroe_borrar", {"h": int(h.id), "n": n})
	if r != null:
		Ui.aviso("%s descansa para siempre" % h.name, "aviso")
		_sel = int(Sesion.doc("sel", 0))
		if _sel == 0 and not Sesion.E.ch.is_empty():
			_sel = int(Sesion.E.ch[0].id)
		Config.pon("heroe", _sel)
		Sesion.cambia.emit({"ch": 1, "it": 1})
