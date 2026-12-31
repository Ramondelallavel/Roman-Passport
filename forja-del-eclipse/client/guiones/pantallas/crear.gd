extends Pantalla
## Creación de un héroe: primero la clase, después el aspecto y el nombre.

signal hecho

const N_M := [["Al", "Bran", "Cor", "Dan", "Ed", "Fen", "Gar", "Hal", "Is", "Jor", "Kal", "Lor", "Mor", "Nor", "Od", "Per", "Rod", "Sar", "Tor", "Ul", "Var", "Wul", "Yor", "Zan"], ["dric", "gan", "mir", "ren", "thas", "von", "rik", "dan", "leth", "gor", "nar", "bran", "kar", "win", "mund", "ian"]]
const N_F := [["Al", "Bri", "Cae", "Dru", "El", "Fre", "Gis", "Hel", "Is", "Ka", "Li", "Mae", "Ny", "Or", "Ro", "Sel", "Ta", "Vi", "Ya", "Zi"], ["dara", "lia", "sandra", "wen", "thea", "ria", "lyn", "nara", "seda", "mira", "gunda", "vela", "rena", "tris"]]

var _cl := "barbaro"
var _primera := false
var _fase := 0
var _look := {"g": 0, "s": 1, "h": 1, "hc": 2, "f": 0}
var _cartas := {}
var _bajo: PanelContainer
var _vit: Vitrina
var _nom: LineEdit
var _auto := ""                    ## último nombre propuesto
var _gala := false
var _pide := false


func _init() -> void:
	super()
	monedas = []


func monta() -> void:
	titulo = "Elige tu clase"
	super()


func abre(a: Dictionary) -> void:
	_primera = a.get("primera", false)
	(cabecera.get_child(0) as Control).visible = not _primera
	_clases()


func vuelve() -> bool:
	if _fase == 1:
		_clases()
		return true
	return _primera


static func abierta(c: String) -> bool:
	return Datos.clases[c].get("unlock") == null or Sesion._l(Sesion.E.get("doc", {}), "des").has(c)


# ───────────────────────── 1 · clase ─────────────────────────
func _clases() -> void:
	_fase = 0
	(cabecera.get_child(0) as Control).visible = not _primera
	pon_titulo("Elige tu clase")
	Pantalla.vacia(cuerpo)
	_cartas.clear()
	var c := Ui.col(10)
	cuerpo.add_child(c)
	var f := Ui.fil(10)
	var d := Ui.desliza(f, true)
	d.size_flags_vertical = Control.SIZE_EXPAND_FILL
	f.size_flags_vertical = Control.SIZE_EXPAND_FILL
	c.add_child(d)
	for q: Dictionary in Datos.lista_clases:
		var k: String = q.id
		var x := Carta.new()
		x.clase = k
		x.cerrada = not abierta(k)
		x.pressed.connect(func() -> void:
			Sonido.toca("pestana")
			if _cl == k and not x.cerrada:
				_aspecto()
				return
			_cl = k
			_elige())
		f.add_child(x)
		_cartas[k] = x
	_bajo = Ui.panel("PFino")
	_bajo.custom_minimum_size.y = 122
	c.add_child(_bajo)
	_mide()
	_elige()


func ajusta() -> void:
	super()
	_mide.call_deferred()


func _mide() -> void:
	var an := (size.x - 28 - Ui.borde.x - Ui.borde.z - 50) / 6.0
	for k in _cartas:
		_cartas[k].custom_minimum_size.x = clampf(an, 170, 260)


func _elige() -> void:
	for k in _cartas:
		_cartas[k].on = k == _cl
	Pantalla.vacia(_bajo)
	var k: Dictionary = Datos.clases[_cl]
	var col: Color = Datos.CLASE_C.get(_cl, Ui.ORO)
	var f := Ui.fil(16)
	_bajo.add_child(f)
	f.add_child(Cara.clase(_cl, 96))
	var t := Ui.col(1)
	t.alignment = BoxContainer.ALIGNMENT_CENTER
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var g := Ui.fil(12)
	g.add_child(Ui.t(k.name, 27, col.lerp(Color.WHITE, .28), Ui.titular))
	g.add_child(Ui.t(k.role, 17, Ui.SUAVE))
	t.add_child(g)
	t.add_child(Ui.parrafo(k.desc, 18))
	f.add_child(t)
	var ab := abierta(_cl)
	if ab:
		var h := Ui.fil(6)
		h.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		for i in 5:
			var s: Dictionary = k.skills[i]
			h.add_child(Medallon.new(s.id, 56, col, func() -> void: _habil(s)))
		f.add_child(h)
		var b := Ui.b("Seleccionar", "oro", _aspecto, 23)
		b.custom_minimum_size = Vector2(230, 72)
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		f.add_child(b)
	else:
		var p := Ui.fil(10)
		p.custom_minimum_size.x = minf(500, size.x * .4)
		p.add_child(Ui.ico("g:candado", 40, Ui.ORO))
		var q := Ui.parrafo(k.unlock.txt, 17, Color("#ffd9a0"))
		q.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		p.add_child(q)
		f.add_child(p)


func _habil(s: Dictionary) -> void:
	var c := Ui.fil(14)
	c.add_child(Medallon.new(s.id, 84, Datos.CLASE_C.get(_cl, Ui.ORO)))
	c.add_child(Ui.parrafo(s.desc, 18))
	Ui.pregunta(s.name, "", ["Entendido"], ["oro"], c)


# ───────────────────────── 2 · aspecto y nombre ─────────────────────────
func _aspecto() -> void:
	if not abierta(_cl):
		return
	_fase = 1
	(cabecera.get_child(0) as Control).visible = true
	var k: Dictionary = Datos.clases[_cl]
	var col: Color = Datos.CLASE_C.get(_cl, Ui.ORO)
	pon_titulo("Tu %s" % String(k.name).to_lower())
	Pantalla.vacia(cuerpo)
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	# izquierda: aspecto
	var izq := Ui.col(9)
	var pi := Ui.panel("", izq)
	pi.custom_minimum_size.x = 372
	f.add_child(pi)
	var ra := Rasgos.new(_look)
	ra.cambia.connect(func(l: Dictionary) -> void:
		var otro := int(l.g) != int(_look.g)
		_look = l
		if otro and _nom.text == _auto:  # el nombre propuesto acompaña al cambio; el escrito a mano no se toca
			_nom.text = _al_azar()
		_viste())
	ra.azar.connect(func() -> void: _nom.text = _al_azar())
	izq.add_child(ra)
	# centro: el héroe
	_vit = Vitrina.new()
	_vit.luz = col
	_vit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_vit.giro = .32
	_vit.con_lupa()
	ra.mira.connect(func(c: bool) -> void: _vit.cara = c)
	f.add_child(_vit)
	_viste()
	# derecha: clase y nombre
	var de := Ui.col(9)
	var pd := Ui.panel("", de)
	pd.custom_minimum_size.x = 372
	f.add_child(pd)
	var g := Ui.fil(12)
	g.add_child(Cara.clase(_cl, 74))
	var t := Ui.col(0)
	t.alignment = BoxContainer.ALIGNMENT_CENTER
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.add_child(Ui.t(k.name, 25, col.lerp(Color.WHITE, .28), Ui.titular))
	t.add_child(Ui.parrafo(k.role, 16, Ui.SUAVE))
	g.add_child(t)
	de.add_child(g)
	de.add_child(Ui.divisor())
	var l := Ui.col(4)
	for i in 5:
		var s: Dictionary = k.skills[i]
		var h := Ui.fil(10)
		h.add_child(Medallon.new(s.id, 42, col, func() -> void: _habil(s)))
		h.add_child(Ui.t(s.name, 17))
		l.add_child(h)
	var sc := Ui.desliza(l)
	de.add_child(sc)
	var gala := Ui.casilla("Ver con equipo legendario", _gala, func(v: bool) -> void:
		_gala = v
		_viste())
	de.add_child(gala)
	de.add_child(Ui.divisor())
	var n := Ui.fil(8)
	_nom = Ui.campo("Nombre del héroe", 14, _nom.text if is_instance_valid(_nom) else _al_azar())
	n.add_child(_nom)
	n.add_child(Ui.bi("g:dados", func() -> void: _nom.text = _al_azar(), 46))
	de.add_child(n)
	var b := Ui.b("Crear héroe", "oro", _crea, 22)
	b.custom_minimum_size.y = 62
	de.add_child(b)


func _al_azar() -> String:
	var l: Array = N_F if int(_look.g) == 1 else N_M
	_auto = String(l[0].pick_random()) + String(l[1].pick_random())
	return _auto


func _viste() -> void:
	if not is_instance_valid(_vit):
		return
	var k: Dictionary = Datos.clases[_cl]
	var no := Color(1, 1, 1, 0)
	var n := 5 if _gala else 1
	var eq := {"pecho": [n, no], "pantalones": [n, no], "botas": [n, no]}
	if _gala:
		for p in ["yelmo", "hombreras", "guantes"]:
			eq[p] = [n, no]
	var luz := Datos.rareza_c(4)
	luz.a = .6
	_vit.heroe({"clase": _cl, "look": _look.duplicate(), "eq": eq, "arma": [k.weapons[0], 7, no, luz] if _gala else [k.weapons[0], 0, no, no], "sec": [k.off, 6, no, no] if _gala else [], "aura": ""})


func _crea() -> void:
	if _pide:
		return
	var n := _nom.text.strip_edges()
	if n.length() < 2:
		Ui.aviso("Escribe el nombre de tu héroe", "error")
		return
	_pide = true
	var r: Variant = await Ui.opera("heroe_crear", {"n": n, "c": _cl, "l": _look})
	_pide = false
	if r == null:
		return
	Config.pon("heroe", int(Sesion.doc("sel", 0)))
	Sesion.cambia.emit({"ch": 1, "it": 1})
	Sonido.toca("fanfarria")
	if not _primera:
		Ui.cierra_todo()
		Novedades.yo.rotulo(n, "Un nuevo Forjado llega al campamento", "me_heroes", Datos.CLASE_C.get(_cl, Ui.ORO))
	hecho.emit()


# ───────────────────────── piezas ─────────────────────────
class Carta extends BaseButton:
	var clase := ""
	var cerrada := false
	var on := false:
		set(v):
			on = v
			queue_redraw()

	func _init() -> void:
		focus_mode = Control.FOCUS_NONE
		mouse_filter = Control.MOUSE_FILTER_PASS
		size_flags_vertical = Control.SIZE_EXPAND_FILL
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _process(_d: float) -> void:
		if on and is_visible_in_tree():
			queue_redraw()

	func _draw() -> void:
		var col: Color = Datos.CLASE_C.get(clase, Ui.ORO)
		var q := Rect2(Vector2(4, 4), size - Vector2(8, 8))
		var ci := get_canvas_item()
		draw_rect(q, Color("#0a0c15"))
		var t := Ui.icono("c_" + clase) as AtlasTexture
		if t:
			var g := t.region
			var k := maxf(q.size.x / g.size.x, q.size.y / g.size.y)
			var r := q.size / k
			var de := Rect2(g.position + Vector2((g.size.x - r.x) / 2, (g.size.y - r.y) * .25), r)
			draw_texture_rect_region(t.atlas, q, de, Color.WHITE if on else (Color(.34, .34, .40) if cerrada else Color(.74, .74, .78)))
		Ui.degradado(self, Rect2(q.position.x, q.end.y - 150, q.size.x, 150), Color(0, 0, 0, 0), Color(col.r * .16, col.g * .16, col.b * .16, .96))
		if on:
			var a := .55 + .25 * sin(Time.get_ticks_msec() / 260.0)
			Ui.degradado(self, Rect2(q.position.x, q.end.y - 220, q.size.x, 220), Color(col, 0), Color(col, .30 * a))
		Ui.dibuja(self, "cla_" + clase, Rect2(q.get_center().x - 22, q.end.y - 96, 44, 44), Color.WHITE if on else Color(.8, .8, .85))
		var n: String = Datos.clases[clase].name
		var tm := 24
		while tm > 14 and Ui.titular.get_string_size(n, HORIZONTAL_ALIGNMENT_LEFT, -1, tm).x > q.size.x - 16:
			tm -= 1
		Ui.escribe(self, Ui.titular, Vector2(q.get_center().x, q.end.y - 22), n, tm, Color("#fff1cf") if on else Color("#d6d2c8"), 1, 7)
		if cerrada:
			Ui.dibuja(self, "g:candado", Rect2(q.get_center().x - 32, q.get_center().y - 60, 64, 64), Color(0, 0, 0, .7))
			Ui.dibuja(self, "g:candado", Rect2(q.get_center().x - 32, q.get_center().y - 63, 64, 64), Color("#ffd98a"))
		Ui.nueve(ci, "marco_luz" if on else "ranura_borde", q.grow(4 if on else 1), col.lerp(Color.WHITE, .35) if on else Color(.62, .56, .46))
