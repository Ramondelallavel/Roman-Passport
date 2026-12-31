extends Pantalla
## Clasificaciones de héroes, gremios, Coliseo, arenas, mazmorras y Fosa.

const CAT := [["heroes", "Héroes", "g:persona"], ["gremios", "Gremios", "g:gremio"], ["coliseo", "Coliseo", "g:espadas"], ["retos", "Fosa", "g:pozo"], ["arenas", "Arenas", "g:coliseo"], ["mazmorras", "Mazmorras", "g:puerta"]]
const METAL := [Color("#ffd24a"), Color("#d4dce8"), Color("#d99055")]

var _tablas: Array = []
var _cat := "heroes"
var _id := ""
var _amigos := false
var _izq: VBoxContainer
var _der: VBoxContainer
var _d := {}
var _n := 0
var _tabs: HBoxContainer


func _init() -> void:
	super()
	monedas = []


func monta() -> void:
	titulo = "Clasificaciones"
	super()
	_tabs = pestanas(CAT, _cat, func(k: String) -> void:
		_cat = k
		_id = ""
		_lista())
	cabecera.add_child(_tabs)
	cabecera.move_child(_tabs, 2)
	_tit.visible = false
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	_izq = Ui.col(5)
	var p := Ui.panel("", Ui.desliza(_izq))
	p.custom_minimum_size.x = 300
	f.add_child(p)
	_der = Ui.col(7)
	var d := Ui.panel("", _der)
	d.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(d)


func abre(a: Dictionary) -> void:
	if a.has("tabla"):
		_id = a.tabla
	if _tablas.is_empty():
		_der.add_child(Giro.con("Consultando el gran libro…"))
		var x: Variant = await Ui.llama("tabla", {})
		if not is_inside_tree():
			return
		_tablas = x if x is Array else []
	for t: Dictionary in _tablas:
		if t.id == _id:
			_cat = t.g
	for b in _tabs.get_children():
		b.set_pressed_no_signal(b.get_meta("clave") == _cat)
	_lista()


func _lista() -> void:
	Pantalla.vacia(_izq)
	var l := _tablas.filter(func(t: Dictionary) -> bool: return t.g == _cat)
	if _id == "" and not l.is_empty():
		_id = l[0].id
	var reg := ""
	var g := ButtonGroup.new()
	for t: Dictionary in l:
		if _cat == "mazmorras":
			var r: String = Datos.mazmorras.get(t.id.trim_prefix("maz_"), {}).get("reg", "")
			if r != reg:
				reg = r
				_izq.add_child(Ui.t(Datos.reg.get(r, {}).get("name", ""), 15, Ui.ORO, Ui.titular))
		var b := Button.new()
		b.text = t.n
		b.theme_type_variation = "Fila"
		b.toggle_mode = true
		b.button_group = g
		b.button_pressed = t.id == _id
		b.focus_mode = Control.FOCUS_NONE
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.mouse_filter = Control.MOUSE_FILTER_PASS
		b.custom_minimum_size.y = 46
		b.clip_text = true
		b.pressed.connect(func() -> void:
			Sonido.toca("pestana")
			_id = t.id
			_pide())
		_izq.add_child(b)
	_pide()


func _pide(cur := "") -> void:
	_n += 1
	var n := _n
	if _id == "":
		return
	if cur == "":
		Pantalla.vacia(_der)
		_der.add_child(Giro.con("Consultando el gran libro…"))
	var x := await Red.llama("tabla", {"id": _id, "amigos": _amigos, "cur": cur})
	if n != _n or not is_inside_tree():
		return
	if not x.ok:
		Ui.aviso(x.e, "error")
		return
	if cur != "" and _d.get("l") is Array:
		x.r.l = _d.l + (x.r.l if x.r.get("l") is Array else [])
	_d = x.r
	_pinta(cur != "")


func _pinta(sigue: bool) -> void:
	var des := 0
	if sigue:
		for x in _der.get_children():
			if x is ScrollContainer:
				des = x.scroll_vertical
	Pantalla.vacia(_der)
	var t := {}
	for q: Dictionary in _tablas:
		if q.id == _id:
			t = q
	var f := Ui.fil(8)
	var a := Ui.col(-3)
	a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	a.add_child(Ui.t(t.get("n", ""), 22, Ui.ORO, Ui.titular))
	if float(_d.get("fin", 0)) > 0:
		a.add_child(Ui.t("Se cierra en %s · premios por correo a los 100 primeros" % Datos.tiempo(float(_d.fin) - Sesion.ahora()) if _id != "gremios" else "Se cierra en %s" % Datos.tiempo(float(_d.fin) - Sesion.ahora()), 15, Ui.SUAVE))
	f.add_child(a)
	if _id != "gremios":
		var g := ButtonGroup.new()
		f.add_child(Ui.pestana("Todos", func() -> void:
			_amigos = false
			_pide(), g, not _amigos))
		f.add_child(Ui.pestana("Amigos", func() -> void:
			_amigos = true
			_pide(), g, _amigos))
	_der.add_child(f)
	var l := Ui.col(5)
	if _id == "gremios":
		var gs: Array = _d.get("gremios") if _d.get("gremios") is Array else []
		var i := 0
		for g: Dictionary in gs:
			i += 1
			l.add_child(_gremio(i, g))
	else:
		var i := 0
		for m: Dictionary in (_d.get("l") if _d.get("l") is Array else []):
			i += 1
			l.add_child(_marca(m, i if _amigos else int(m.r)))
	if l.get_child_count() == 0:
		l.add_child(Ui.hueco(1, 40))
		var p := Ui.parrafo("Todavía no hay marcas%s.\n¡La primera puede ser la tuya!" % (" esta semana" if float(_d.get("fin", 0)) > 0 else ""), 18, Ui.SUAVE)
		p.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.add_child(p)
	if _d.get("sig", "") is String and _d.get("sig", "") != "" and not _amigos:
		var b := Ui.b("Ver más", "gris", func() -> void: _pide(_d.sig), 17)
		b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		l.add_child(b)
	_der.add_child(Ui.desliza(l))
	var yo: Variant = _d.get("yo")
	if yo is Dictionary and not _amigos:
		_der.add_child(Ui.divisor())
		_der.add_child(_marca(yo, int(yo.r)))
	if des > 0:
		await get_tree().process_frame
		for x in _der.get_children():
			if x is ScrollContainer:
				x.scroll_vertical = des


## Lo que significa la puntuación en cada tabla: [cifra, detalle].
func _cifra(m: Dictionary) -> Array:
	var p := float(m.p)
	var k: Dictionary = m.m if m.get("m") is Dictionary else {}
	match _cat:
		"heroes":
			match _id:
				"nivel":
					var pr := int(p / 1000)
					return ["Nivel %d" % (int(p) % 1000), "Prestigio %d" % pr if pr > 0 else ""]
				"poder":
					return [Datos.miles(p), "de poder"]
				"logros":
					return [Datos.miles(p), "logros"]
		"coliseo":
			return [str(int(p)), "%d V · %d D" % [int(k.get("w", 0)), int(k.get("l", 0))]]
		"retos":
			return ["Piso %d" % int(p), "en grupo de %d" % int(k.get("n", 1)) if int(k.get("n", 1)) > 1 else "en solitario"]
		"arenas":
			return ["Oleada %d" % (int(p) % 1000), Datos.difs[clampi(int(p / 1000), 0, 4)].name]
		"mazmorras":
			var d := clampi(int(p / 100000), 0, 4)
			var s := float(k.get("t", (36000 - (int(p) % 100000)) / 10.0))
			return [Datos.tiempo(s), Datos.difs[d].name + (" · grupo de %d" % int(k.n) if int(k.get("n", 1)) > 1 else "")]
	return [Datos.miles(p), ""]


func _marca(m: Dictionary, r: int) -> Control:
	var k: Dictionary = m.m if m.get("m") is Dictionary else {}
	var c := _cifra(m)
	var v := Ui.col(-3)
	v.add_child(Ui.t(c[0], 19, Ui.ORO, Ui.gorda, 2))
	if c[1] != "":
		v.add_child(Ui.t(c[1], 14, Ui.SUAVE, null, 2))
	v.custom_minimum_size.x = 130
	var ex := [v]
	var det := ""
	if _cat == "coliseo":
		var rg := Rango.de(float(m.p))
		det = rg.name
		ex.push_front(Ui.ico("g:laurel", 30, Color(rg.color)))
	else:
		var l := []
		if k.get("h", "") != "":
			l.append(k.h)
		if Datos.clases.has(k.get("c", "")):
			l.append("%s %d" % [Datos.clases[k.c].name, int(k.get("l", 1))])
		det = " · ".join(l)
	var j := {"u": m.u, "n": m.n, "c": k.get("c", "caballero"), "l": 0}
	var fi := Persona.fila(j, det, ex, func() -> void: Persona.opciones(m.u, m.n), -1, 46)
	return _con_puesto(r, fi, m.get("yo", false))


func _con_puesto(r: int, fi: Control, yo: bool) -> Control:
	var h := Ui.fil(4)
	h.add_child(Puesto.new(r))
	fi.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if yo:
		(fi.get_child(0) as Button).toggle_mode = true
		(fi.get_child(0) as Button).set_pressed_no_signal(true)
		(fi.get_child(0) as Button).toggled.connect(func(_v: bool) -> void: (fi.get_child(0) as Button).set_pressed_no_signal(true))
	h.add_child(fi)
	return h


func _gremio(r: int, g: Dictionary) -> Control:
	var f := Ui.fil(12)
	f.add_child(Estandarte.new(int(g.e), int(g.c), 54))
	var t := Ui.col(-2)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.add_child(Ui.t("%s ‹%s›" % [g.n, g.s], 19, Ui.TXT, Ui.gorda))
	t.add_child(Ui.t("Nivel %d · %d miembros · %d guerras ganadas" % [int(g.l), int(g.mi), int(g.v)], 15, Ui.SUAVE))
	f.add_child(t)
	f.add_child(Ui.t("%s pts" % Datos.miles(g.p), 19, Ui.ORO, Ui.gorda))
	var b := Button.new()
	b.theme_type_variation = "Fila"
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_filter = Control.MOUSE_FILTER_PASS
	var mio: bool = Sesion.E.get("gremio") is Dictionary and Sesion.E.gremio.id == g.id
	return _con_puesto(r, Contiene.new(b, f, Vector4(10, 5, 10, 5)), mio)


## Puesto en la tabla; los tres primeros, con su corona de laurel.
class Puesto extends Control:
	var n := 0

	func _init(r: int) -> void:
		n = r
		custom_minimum_size = Vector2(58, 50)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _draw() -> void:
		var c := size / 2
		if n >= 1 and n <= 3:
			Ui.dibuja(self, "brillo", Rect2(c - Vector2(34, 34), Vector2(68, 68)), Color(METAL[n - 1], .45))
			Ui.dibuja(self, "g:laurel", Rect2(c - Vector2(24, 24), Vector2(48, 48)), METAL[n - 1])
			Ui.escribe(self, Ui.gorda, c + Vector2(0, 7), str(n), 20, Color.WHITE, 1, 6)
		else:
			Ui.escribe(self, Ui.gorda, c + Vector2(0, 7), str(n), 20 if n < 1000 else 16, Ui.SUAVE, 1, 4)
