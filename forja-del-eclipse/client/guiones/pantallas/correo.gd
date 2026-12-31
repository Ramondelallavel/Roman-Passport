extends Pantalla
## Buzón: cartas del juego con sus regalos.

var _l := []
var _sel := -1
var _cargado := false


func monta() -> void:
	titulo = "Correo"
	super()


func abre(_a: Dictionary) -> void:
	_pinta()
	await _trae()


func refresca(q: Dictionary) -> void:
	if q.is_empty():
		_trae()


func _trae() -> void:
	var r: Variant = await Ui.llama("buzon")
	if not is_inside_tree():
		return
	_cargado = true
	if r is Array:
		_l = r
	Sesion.E.correo = 0
	Sesion.cambia.emit({"correo": 1})
	if _uno(_sel).is_empty():
		_sel = int(_l[0].id) if _l.size() else -1
	_pinta()


func _uno(id: int) -> Dictionary:
	for c: Dictionary in _l:
		if int(c.id) == id:
			return c
	return {}


static func lleva(c: Dictionary) -> bool:
	var r: Variant = c.get("rec")
	if not r is Dictionary:
		return false
	for k in r:
		if (r[k] is Dictionary or r[k] is Array) and not r[k].is_empty():
			return true
	return false


func _pinta() -> void:
	Pantalla.vacia(cuerpo)
	if _l.is_empty():
		var v := Ui.col(10)
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		var i := Ui.ico("g:correo", 90, Color(1, 1, 1, .18))
		i.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		v.add_child(i)
		v.add_child(Ui.t("El buzón está vacío" if _cargado else "Abriendo el buzón…", 22, Ui.SUAVE, Ui.titular, 1))
		cuerpo.add_child(Ui.panel("", v))
		return
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	var iz := Ui.col(8)
	iz.custom_minimum_size.x = 440
	f.add_child(iz)
	var l := Ui.col(5)
	for c: Dictionary in _l:
		l.add_child(_fila(c))
	var p := Ui.panel("", Ui.desliza(l))
	p.size_flags_vertical = Control.SIZE_EXPAND_FILL
	iz.add_child(p)
	var b := Ui.fil(8)
	var hay := _l.any(func(c: Dictionary) -> bool: return lleva(c) and not c.get("c", false))
	var x := Ui.b("Cobrar todo", "verde", func() -> void: _cobra(0), 18, "g:regalo")
	x.disabled = not hay
	x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.add_child(x)
	var y := Ui.b("Limpiar", "gris", func() -> void: _borra(0), 18, "g:basura")
	y.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.add_child(y)
	iz.add_child(b)
	var d := Ui.col(10)
	var q := Ui.panel("", d)
	q.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(q)
	var c := _uno(_sel)
	if not c.is_empty():
		_carta(d, c)


func _fila(c: Dictionary) -> Control:
	var f := Ui.fil(10)
	var ll: bool = lleva(c)
	var ya: bool = c.get("c", false)
	f.add_child(Ui.ico("g:regalo" if ll and not ya else "g:correo", 30, Ui.ORO if ll and not ya else Ui.SUAVE))
	var t := Ui.col(-3)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var a := Ui.t(c.as, 17, Ui.TXT, Ui.gorda)
	a.clip_text = true
	a.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	t.add_child(a)
	t.add_child(Ui.t("%s · %s" % [c.de, Persona.hace(Sesion.ahora() - float(c.at))], 14, Ui.SUAVE))
	f.add_child(t)
	var b := Button.new()
	b.theme_type_variation = "Fila"
	b.toggle_mode = true
	b.button_pressed = int(c.id) == _sel
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_filter = Control.MOUSE_FILTER_PASS
	b.pressed.connect(func() -> void:
		Sonido.toca("clic")
		_sel = int(c.id)
		_pinta())
	return Contiene.new(b, f, Vector4(10, 6, 10, 6))


func _carta(d: VBoxContainer, c: Dictionary) -> void:
	d.add_child(Ui.parrafo(c.as, 24, Ui.ORO, Ui.titular))
	d.add_child(Ui.t("De %s · %s" % [c.de, Persona.hace(Sesion.ahora() - float(c.at))], 16, Ui.SUAVE))
	d.add_child(Ui.divisor())
	var v := Ui.col(12)
	v.add_child(Ui.parrafo(c.get("tx", ""), 18))
	var ya: bool = c.get("c", false)
	if lleva(c):
		v.add_child(Ui.t("Adjunto", 18, Ui.ORO, Ui.titular))
		var r: Dictionary = c.rec
		var l := []
		if r.get("r") is Dictionary:
			l.append_array(Premio.lista(r.r))
		l.append_array(Premio.lista({"cur": r.get("cur"), "mat": r.get("mat")}))
		for k in (r.c if r.get("c") is Array else []):
			l.append(Premio.cofre(k))
		var its: Array = r.it if r.get("it") is Array else []
		var h := Sesion.heroe()
		var g := Rejilla.new(66, 0)
		g.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		for i: Dictionary in its:
			var e := Rejilla.de_item(i, h.get("cls", ""))
			e.w = false
			l.append(e)
		for e: Dictionary in l:
			e.off = ya
		g.pon(l)
		g.toca.connect(func(i: int) -> void:
			var n := i - (l.size() - its.size())
			if n >= 0:
				_ve(its[n])
			else:
				Fichas.cosa(l[i]))
		v.add_child(g)
	d.add_child(Ui.desliza(v))
	d.add_child(Ui.t("Se borra sola en %s" % Datos.tiempo(float(c.cad) - Sesion.ahora()), 14, Ui.TENUE))
	var b := Ui.fil(8)
	if lleva(c) and not ya:
		var x := Ui.b("Cobrar", "verde", func() -> void: _cobra(int(c.id)), 20, "g:regalo")
		x.custom_minimum_size.y = 56
		x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_child(x)
	else:
		if ya:
			b.add_child(Ui.ico("g:ok", 26, Ui.BIEN))
			b.add_child(Ui.t("Adjunto cobrado", 17, Ui.BIEN))
		b.add_child(Ui.hueco())
		var x := Ui.b("Borrar", "rojo", func() -> void: _borra(int(c.id)), 18, "g:basura")
		x.custom_minimum_size = Vector2(170, 52)
		b.add_child(x)
	d.add_child(b)


func _ve(it: Dictionary) -> void:
	Sonido.toca("clic")
	var d := Ui.dialogo("", 540, true)
	var h := Sesion.heroe()
	var fi := Ficha.new()
	fi.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var s := Ui.desliza(fi)
	s.custom_minimum_size.y = 400
	d[1].add_child(s)
	fi.pon(it, h.get("cls", ""), Sesion.equipo() if not h.is_empty() else {})
	Fichas._cierra(d)


func _cobra(id: int) -> void:
	var r: Variant = await Ui.opera("correo_cobra", {"id": id})
	if r == null:
		return
	Sonido.toca("oro")
	if is_inside_tree():
		await _trae()


func _borra(id: int) -> void:
	if id == 0:
		if await Ui.pregunta("Limpiar el buzón", "Se borrarán las cartas leídas que no tengan nada por cobrar.", ["Limpiar", "Cancelar"], ["rojo", "gris"]) != 0:
			return
	if await Ui.opera("correo_borra", {"id": id}) != null and is_inside_tree():
		if id == _sel:
			_sel = -1
		await _trae()
