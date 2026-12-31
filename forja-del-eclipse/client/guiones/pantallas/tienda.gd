extends Pantalla
## Tiendas: el Buhonero (oro, con género nuevo cada día), el Joyero (gemas) y las de honor, gremio, temporada, fragmentos y evento.
## Todo se paga con monedas que solo se ganan jugando.

const ORDEN := ["general", "gemas", "cofres", "fragmentos", "temporada", "honor", "gremio", "evento"]
const NOM := {"general": ["Buhonero", "g:tienda"], "gemas": ["Joyero", "g:gema"], "cofres": ["Cofres", "g:cofre"], "fragmentos": ["Fragmentos", "g:eclipse"], "temporada": ["Temporada", "g:calendario"], "honor": ["Honor", "g:espadas"], "gremio": ["Gremio", "g:gremio"], "evento": ["Evento", "g:regalo"]}

var _t := "general"
var _lim := {}
var _rot := []
var _tabs: HBoxContainer
var _pie: Label
var _seg := 0.0


func monta() -> void:
	titulo = "Tienda"
	super()
	var f := Ui.fil(10)
	cuerpo.add_child(f)


func abre(a: Dictionary) -> void:
	_t = a.get("ver", _t)
	if not ORDEN.has(_t):
		_t = "general"
	await _carga()


func refresca(q: Dictionary) -> void:
	if q.is_empty() or q.has("cur") or q.has("mat") or q.has("doc"):
		_pinta()


func _process(d: float) -> void:
	_seg += d
	if _seg > 1.0:
		_seg = 0.0
		if is_instance_valid(_pie) and is_visible_in_tree():
			_pie.text = _plazo()


func _evento() -> bool:
	for e: Dictionary in Sesion._l(Sesion.E.get("mundo", {}), "ev"):
		return true
	return false


func _carga() -> void:
	_pinta()
	if _t == "cofres":
		return
	var cual := _t
	var r: Variant = await Ui.opera("tienda", {"t": _t})
	if r is Dictionary and is_inside_tree() and cual == _t:
		_lim = r.lim if r.get("lim") is Dictionary else {}
		_rot = r.rot if r.get("rot") is Array else []
		_pinta()


func _plazo() -> String:
	var M: GDScript = load("res://guiones/pantallas/misiones.gd")
	if _t == "general":
		return "Género nuevo en %s" % Datos.tiempo(M.falta_dia())
	return "Los límites semanales se renuevan en %s" % Datos.tiempo(M.falta_sem())


func _pinta() -> void:
	Pantalla.vacia(cuerpo)
	_pie = null
	var f := Ui.fil(10)
	cuerpo.add_child(f)
	var l := Ui.col(5)
	var g := ButtonGroup.new()
	for k: String in ORDEN:
		if k == "evento" and not _evento():
			continue
		var b := Button.new()
		b.theme_type_variation = "Fila"
		b.toggle_mode = true
		b.button_group = g
		b.button_pressed = k == _t
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_filter = Control.MOUSE_FILTER_PASS
		b.pressed.connect(func() -> void:
			if _t != k:
				Sonido.toca("pestana")
				_t = k
				_carga())
		var x := Ui.fil(10)
		x.add_child(Ui.ico(NOM[k][1], 26, Ui.ORO if k == _t else Ui.SUAVE))
		x.add_child(Ui.t(NOM[k][0], 18, Ui.TXT, Ui.gorda))
		l.add_child(Contiene.new(b, x, Vector4(12, 10, 12, 10)))
	var p := Ui.panel("", Ui.desliza(l))
	p.custom_minimum_size.x = 216
	f.add_child(p)
	var d := Ui.col(8)
	var q := Ui.panel("", d)
	q.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(q)
	if _t == "cofres":
		_cofres(d)
		return
	var s: Dictionary = Datos.econ.shops[_t]
	var ca := Ui.fil(12)
	var n := Ui.col(-2)
	n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	n.add_child(Ui.t(s.name, 22, Ui.ORO, Ui.titular))
	n.add_child(Ui.parrafo(_donde(s.cur), 15, Ui.SUAVE))
	ca.add_child(n)
	ca.add_child(Ui.coste(s.cur, Ui.tengo(s.cur), -1, 32))
	d.add_child(ca)
	var c := Ui.col(10)
	if _t == "general":
		c.add_child(Ui.t("Género de hoy", 18, Ui.ORO, Ui.titular))
		var m := Ui.malla(4, 8, 8)
		for i in _rot.size():
			m.add_child(_genero(i))
		if _rot.is_empty():
			m.add_child(Ui.t("Desplegando la manta…", 16, Ui.SUAVE, Ui.cursiva))
		c.add_child(m)
		c.add_child(Ui.t("Siempre a mano", 18, Ui.ORO, Ui.titular))
	var m := Ui.malla(3, 8, 8)
	for i: Dictionary in s["items"]:
		m.add_child(_articulo(i))
	c.add_child(m)
	d.add_child(Ui.desliza(c))
	_pie = Ui.t(_plazo(), 15, Ui.TENUE)
	d.add_child(_pie)


static func _donde(k: String) -> String:
	return {"oro": "Paga en oro: enemigos, misiones y lo que vendas de tu bolsa.",
		"gemas": "Las gemas se ganan con tareas, logros, cofres y clasificaciones. No se venden con dinero real.",
		"fragmentos": "Se consiguen en jefes, la Fosa, temporadas y clasificaciones.",
		"sellos": "Se consiguen con tareas semanales y niveles de temporada.",
		"honor": "Se gana en el Coliseo, se gane o se pierda.",
		"emblemas": "Se ganan con las tareas y las cazas de tu gremio.",
		"fichas": "Las sueltan los enemigos y jefes del evento en curso."}.get(k, "")


# ───────────────────────── artículos fijos ─────────────────────────
func _que(i: Dictionary) -> Dictionary:
	var l := Premio.lista(i.give)
	var x: Dictionary = l[0] if l.size() else {"ic": "me_tienda", "txt": "Artículo", "it": ""}
	x = x.duplicate()
	if i.get("name", "") != "":
		x.txt = i.name
	return x


func _llevas(i: Dictionary) -> int:
	var x: Variant = _lim.get(i.id)
	if not x is Dictionary or not i.has("limit"):
		return 0
	# el servidor numera días y semanas desde 1970 con el cambio a las 04:00 UTC
	var t := Sesion.ahora() - 4 * 3600.0
	var per := int(floorf(t / 86400.0)) if i.get("period", "") == "dia" else int(floorf((t / 86400.0 + 3) / 7.0))
	return int(x.n) if absi(int(x.p) - per) <= 0 or i.get("period", "") == "" else (int(x.n) if int(x.p) > per else 0)


## Motivo por el que no se puede comprar (o vacío).
func _no(i: Dictionary) -> String:
	var q: Dictionary = i.get("req", {}) if i.get("req") is Dictionary else {}
	if float(q.get("lvl", 0)) > float(Sesion.heroe().get("lvl", 1)):
		return "Nivel %d" % int(q.lvl)
	if q.has("rating"):
		var m := 0.0
		var pv: Variant = Sesion.doc("pvp")
		if pv is Dictionary:
			for k in pv:
				m = maxf(m, float(pv[k].get("max", 0)))
		if m < float(q.rating):
			return "Rango %s" % Rango.de(float(q.rating)).name
	var g: Variant = Sesion.E.get("gremio")
	if _t == "gremio" and not g is Dictionary:
		return "Sin gremio"
	if q.has("guild") and float(g.lvl) < float(q.guild):
		return "Gremio nv. %d" % int(q.guild)
	for k in [["cos", "cos"], ["title", "tit"]]:
		if i.give.get(k[0], "") != "":
			var l: Variant = Sesion.doc(k[1])
			if l is Array and l.has(i.give[k[0]]):
				return "Ya lo tienes"
	if i.has("limit") and _llevas(i) >= int(i.limit):
		return "Agotado"
	return ""


func _articulo(i: Dictionary) -> Control:
	var x := _que(i)
	var no := _no(i)
	var f := Ui.fil(10)
	var r := Rejilla.new(64, 1)
	r.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	r.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var e := x.duplicate()
	e.off = no != ""
	r.pon([e])
	r.toca.connect(func(_k: int) -> void: Fichas.cosa(x))
	f.add_child(r)
	var c := Ui.col(1)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	c.add_child(Ui.parrafo(x.txt, 16, Ui.TXT if no == "" else Ui.TENUE, Ui.gorda))
	if i.has("limit"):
		c.add_child(Ui.t("%d de %d %s" % [int(i.limit) - _llevas(i), int(i.limit), "hoy" if i.period == "dia" else "esta semana"], 13, Ui.SUAVE))
	var k: String = i.cost.keys()[0]
	if no != "":
		var z := Ui.fil(5)
		z.add_child(Ui.ico("g:candado" if no != "Agotado" and no != "Ya lo tienes" else "g:ok", 18, Ui.SUAVE))
		z.add_child(Ui.t(no, 15, Ui.SUAVE))
		c.add_child(z)
	else:
		c.add_child(Ui.coste(k, i.cost[k], Ui.tengo(k), 22))
	f.add_child(c)
	var b := Button.new()
	b.theme_type_variation = "Fila"
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_filter = Control.MOUSE_FILTER_PASS
	b.disabled = no != ""
	b.pressed.connect(func() -> void: _compra(i, x))
	var w := Contiene.new(b, f, Vector4(8, 8, 10, 8))
	w.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	w.custom_minimum_size.y = 96
	return w


func _compra(i: Dictionary, x: Dictionary) -> void:
	Sonido.toca("clic")
	var k: String = i.cost.keys()[0]
	var p := float(i.cost[k])
	var tope := int(floorf(Ui.tengo(k) / p))
	if tope < 1:
		Ui.aviso("Te faltan %s de %s" % [Datos.miles(p - Ui.tengo(k)), Ui.nombre_de(k)], "error", Ui.icono_de(k))
		return
	if i.has("limit"):
		tope = mini(tope, int(i.limit) - _llevas(i))
	if i.give.has("cos") or i.give.has("title") or i.give.has("charslot"):
		tope = 1
	if i.give.has("slots"):
		tope = mini(tope, int((200 - float(Sesion.doc("bol", 0))) / float(i.give.slots)))
	tope = mini(tope, 99)
	var n := 1
	if tope > 1:
		n = await Ui.cantidad(x.txt, tope, func(c: int) -> Control: return Ui.coste(k, p * c, Ui.tengo(k), 30))
	elif await Ui.pregunta(x.txt, "¿Comprarlo por [b]%s[/b] de %s?" % [Datos.miles(p), Ui.nombre_de(k)], ["Comprar", "Cancelar"], ["oro", "gris"]) != 0:
		n = 0
	if n < 1 or not is_inside_tree():
		return
	if await Ui.opera("comprar", {"t": _t, "id": i.id, "n": n}) != null:
		Sonido.toca("oro")
		await _carga()


# ───────────────────────── género del día ─────────────────────────
func _genero(i: int) -> Control:
	var g: Dictionary = _rot[i]
	var it: Dictionary = g.it
	var h := Sesion.heroe()
	var clase: String = h.get("cls", "")
	var f := Ui.col(3)
	var r := Rejilla.new(74, 1)
	r.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var e := Rejilla.de_item(it, clase, Sesion.equipo() if not h.is_empty() else {})
	e.off = g.v
	e.w = false
	r.pon([e])
	f.add_child(r)
	var n := Ui.t(Datos.objetos.get(it.d, {}).get("name", "Objeto"), 14, Datos.rareza_c(int(it.r)).lerp(Color.WHITE, .3), Ui.gorda, 1)
	n.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	n.clip_text = true
	f.add_child(n)
	if g.v:
		f.add_child(Ui.t("Vendido", 15, Ui.TENUE, null, 1))
	else:
		var c := Ui.coste("oro", g.p, Ui.tengo("oro"), 20)
		c.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		f.add_child(c)
	var b := Button.new()
	b.theme_type_variation = "Fila"
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_filter = Control.MOUSE_FILTER_PASS
	b.disabled = g.v
	b.pressed.connect(func() -> void: _ve_genero(i))
	var w := Contiene.new(b, f, Vector4(6, 8, 6, 8))
	w.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return w


func _ve_genero(i: int) -> void:
	Sonido.toca("clic")
	var g: Dictionary = _rot[i]
	var d := Ui.dialogo("", 540, true)
	var h := Sesion.heroe()
	var fi := Ficha.new()
	fi.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var s := Ui.desliza(fi)
	s.custom_minimum_size.y = 400
	d[1].add_child(s)
	fi.pon(g.it, h.get("cls", ""), Sesion.equipo() if not h.is_empty() else {})
	var b := Ui.fil(8)
	var x := Ui.b("Comprar por %s" % Datos.miles(g.p), "oro", func() -> void:
		Ui.quita_dialogo(d[0])
		if await Ui.opera("comprar", {"t": "general", "i": i}) != null:
			Sonido.toca("oro")
			if is_inside_tree():
				await _carga(), 19, "mo_oro")
	x.disabled = Ui.tengo("oro") < float(g.p)
	x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.add_child(x)
	b.add_child(Ui.b("Cerrar", "gris", func() -> void: Ui.quita_dialogo(d[0]), 19))
	d[1].add_child(b)


# ───────────────────────── cofres con llave ─────────────────────────
func _cofres(d: VBoxContainer) -> void:
	d.add_child(Ui.t("Cofres con llave", 22, Ui.ORO, Ui.titular))
	d.add_child(Ui.parrafo("Los demás cofres se abren solos al ganarlos. El del Eclipse espera a quien traiga su llave.", 15, Ui.SUAVE))
	var f := Ui.fil(16)
	f.size_flags_vertical = Control.SIZE_EXPAND_FILL
	d.add_child(f)
	var v := Arca.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.size_flags_vertical = Control.SIZE_EXPAND_FILL
	f.add_child(v)
	var c := Ui.col(10)
	c.custom_minimum_size.x = 460
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	f.add_child(c)
	var k: Dictionary = Datos.cofres.eclipse
	c.add_child(Ui.t(k.name, 26, Datos.rareza_c(5).lerp(Color.WHITE, .3), Ui.titular, 1))
	for t in ["De %d a %d objetos de rareza %s o mejor" % [int(k.n[0]), int(k.n[1]), Datos.rareza_n(int(k.minrar)).to_lower()], "%d materiales, oro y gemas para engarzar" % int(k.mats), "Entre %d y %d Gemas del Eclipse" % [int(k.gemas[0]), int(k.gemas[1])]]:
		var l := Ui.fil(8)
		l.add_child(Ui.ico("g:estrella", 18, Ui.LILA))
		l.add_child(Ui.parrafo(t, 17))
		c.add_child(l)
	var n := int(Ui.tengo("llave_eclipse"))
	var ll := Ui.fil(8)
	ll.alignment = BoxContainer.ALIGNMENT_CENTER
	ll.add_child(Ui.t("Tienes", 18, Ui.SUAVE))
	ll.add_child(Ui.coste("llave_eclipse", n, -1, 34))
	c.add_child(ll)
	var b := Ui.fil(8)
	for x: int in [1, 10]:
		var q := Ui.b("Abrir %d" % x, "oro" if x == 1 else "morado", func() -> void:
			if await Ui.opera("cofre", {"k": "eclipse", "n": x}) != null:
				Sonido.toca("cofre")
				if is_inside_tree():
					_pinta(), 21, "g:llave")
		q.custom_minimum_size.y = 62
		q.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		q.disabled = n < x
		b.add_child(q)
	c.add_child(b)
	c.add_child(Ui.parrafo("Las llaves salen de jefes de alta dificultad, tareas semanales y la tienda de gemas, gremio o temporada.", 15, Ui.TENUE))


## Cofre en 3D girando despacio.
class Arca extends Control:
	var _t := 0.0

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _process(d: float) -> void:
		if is_visible_in_tree():
			_t += d
			queue_redraw()

	func _draw() -> void:
		var c := size / 2
		var r := minf(size.x, size.y) * .42
		draw_set_transform(c, _t * .12)
		Ui.dibuja(self, "rayos", Rect2(-Vector2(r, r) * 1.35, Vector2(r, r) * 2.7), Color(.68, .42, 1, .5))
		draw_set_transform(Vector2.ZERO)
		Ui.dibuja(self, "brillo", Rect2(c - Vector2(r, r) * 1.2, Vector2(r, r) * 2.4), Color(.6, .35, 1, .55))
		var y := sin(_t * 1.3) * 6
		Ui.dibuja(self, "me_cofres", Rect2(c - Vector2(r, r) * .72 + Vector2(0, y), Vector2(r, r) * 1.44), Color.WHITE)
