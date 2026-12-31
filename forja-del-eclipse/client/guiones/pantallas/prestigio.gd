extends Pantalla
## Prestigio: volver a empezar más fuerte. Y la constelación donde se gastan los puntos que concede.

const VER := [["camino", "Prestigio", "g:corona"], ["estrellas", "Constelación", "g:estrella"]]

var _ver := "camino"
var _tabs: HBoxContainer
var _sel := "cs_nucleo"
var _der: VBoxContainer
var _cielo: Cielo


func monta() -> void:
	titulo = "Prestigio"
	monedas = ["fragmentos", "gemas"]
	super()
	_tabs = pestanas(VER, _ver, func(k: String) -> void:
		_ver = k
		_pinta())
	cabecera.add_child(_tabs)
	cabecera.move_child(_tabs, 2)


func abre(a: Dictionary) -> void:
	_ver = a.get("ver", _ver)
	for b in _tabs.get_children():
		b.set_pressed_no_signal(b.get_meta("clave") == _ver)
	_pinta()


func refresca(q: Dictionary) -> void:
	if q.is_empty() or q.has("doc") or q.has("ch"):
		_pinta()


func _pinta() -> void:
	_cielo = null
	_der = null
	Pantalla.vacia(cuerpo)
	if _ver == "camino":
		_camino()
	else:
		_estrellas()


static func rangos() -> Dictionary:
	var e: Variant = Sesion.doc("est")
	return e if e is Dictionary else {}


## Puntos ganados y gastados en la constelación.
static func puntos() -> Array:
	var s: Variant = Sesion.doc("st")
	var g := int(s.get("prestigios", 0)) * int(Datos.econ.prestige.points) if s is Dictionary else 0
	var u := 0
	var e := rangos()
	for x: Dictionary in Datos.econ.constellation:
		u += int(e.get(x.id, 0)) * int(x.cost)
	return [g, u]


# ───────────────────────── prestigio ─────────────────────────
func _camino() -> void:
	var P: Dictionary = Datos.econ.prestige
	var h := Sesion.heroe()
	var pr := int(h.get("pr", 0))
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	var a := Ui.col(8)
	var p := Ui.panel("", a)
	p.custom_minimum_size.x = 420
	f.add_child(p)
	var co := Corona.new()
	co.n = pr
	co.custom_minimum_size.y = 210
	a.add_child(co)
	a.add_child(Ui.t(h.get("name", ""), 24, Ui.ORO, Ui.titular, 1))
	a.add_child(Ui.t("Prestigio %d de %d" % [pr, int(P.max)] if pr > 0 else "Sin prestigio todavía", 17, Ui.SUAVE, null, 1))
	a.add_child(Ui.parrafo("Al llegar a la cima, un Forjado puede devolver su fuerza al fuego y nacer de nuevo. Lo aprendido no se olvida: queda escrito en las estrellas.", 16, Color("#b9a988"), Ui.cursiva))
	a.add_child(Ui.hueco())
	var hec: Array = h.hec if h.get("hec") is Array else []
	var ult: String = "p_%s_8" % Datos.regiones[-1].id
	for q in [["Nivel %d" % int(P.lvl), float(h.get("lvl", 1)) >= float(P.lvl), "vas por el %d" % int(h.get("lvl", 1))], ["Historia de Ardehm completada", hec.has(ult), "derrota a Nyxar, la Corona Negra"]]:
		var x := Ui.fil(8)
		x.add_child(Ui.ico("g:ok" if q[1] else "g:candado", 22, Ui.BIEN if q[1] else Ui.SUAVE))
		x.add_child(Ui.t(q[0], 17, Ui.TXT if q[1] else Ui.SUAVE, Ui.gorda))
		if not q[1]:
			x.add_child(Ui.t("· " + String(q[2]), 15, Ui.TENUE))
		a.add_child(x)
	var puede: bool = float(h.get("lvl", 1)) >= float(P.lvl) and hec.has(ult) and pr < int(P.max)
	var b := Ui.b("Prestigio máximo" if pr >= int(P.max) else "Ascender al prestigio %d" % (pr + 1), "oro", _asciende, 20, "g:corona")
	b.custom_minimum_size.y = 60
	b.disabled = not puede
	a.add_child(b)
	var c := Ui.col(10)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(c)
	var g := Ui.fil(10)
	c.add_child(g)
	for q in [["Vuelve a empezar", P.resets, "g:ciclo", Color("#ffb070")], ["Se queda contigo", P.keeps, "g:escudo", Ui.BIEN], ["Ganas para siempre", ["+%d%% de experiencia por cada prestigio" % int(P.xp), "%d puntos de constelación para toda la cuenta" % int(P.points), "Aura y título de prestigio en los hitos", "Un número junto a tu nombre que nadie regala"], "g:estrella", Ui.ORO]]:
		var v := Ui.col(5)
		var t := Ui.fil(6)
		t.add_child(Ui.ico(q[2], 22, q[3]))
		t.add_child(Ui.t(q[0], 18, q[3], Ui.titular))
		v.add_child(t)
		for s: String in q[1]:
			v.add_child(Ui.parrafo("· " + s, 15))
		var z := Ui.panel("", v)
		z.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		g.add_child(z)
	var r := Ui.col(6)
	r.add_child(Ui.t("Recompensas de cada ascenso", 19, Ui.ORO, Ui.titular))
	var l := Ui.col(5)
	for i in range(1, int(P.max) + 1):
		var x := Ui.fil(12)
		var ya := i <= pr
		var n := Ui.t(str(i), 24, Ui.ORO if ya else Ui.SUAVE, Ui.titular, 1)
		n.custom_minimum_size.x = 40
		x.add_child(n)
		var li := Premio.lista(P.rewards.get(str(i), {}))
		for e: Dictionary in li:
			e.off = ya
		var pf := Premio.fila(li, 50, 0)
		pf.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		x.add_child(pf)
		if ya:
			x.add_child(Ui.ico("g:ok", 24, Ui.BIEN))
		l.add_child(Ui.panel("PFilaOn" if i == pr + 1 else "PFila", x))
	r.add_child(Ui.desliza(l))
	var z := Ui.panel("", r)
	z.size_flags_vertical = Control.SIZE_EXPAND_FILL
	c.add_child(z)


func _asciende() -> void:
	var h := Sesion.heroe()
	var P: Dictionary = Datos.econ.prestige
	if await Ui.pregunta("Ascender al prestigio %d" % (int(h.get("pr", 0)) + 1), "[b]%s[/b] volverá al nivel 1 en el Bosque de los Condenados y la historia empezará de nuevo.\n\nTu equipo irá a la bolsa: conservas todos los objetos, mejoras, materiales y monedas.\n\n[color=#ffb070]Esto no se puede deshacer.[/color]" % h.name, ["Ascender", "Aún no"], ["oro", "gris"]) != 0:
		return
	var n: Variant = await Ui.pide("Confirma el ascenso", "Escribe el nombre de tu héroe para devolver su fuerza al fuego:", "", 14, h.name)
	if n == null:
		return
	if String(n).strip_edges().to_lower() != String(h.name).to_lower():
		Ui.aviso("El nombre no coincide: no se ha hecho nada", "aviso")
		return
	if await Ui.opera("prestigio", {"h": int(h.id)}) != null:
		Sonido.toca("fanfarria")
		if is_inside_tree():
			_ver = "estrellas"
			for b in _tabs.get_children():
				b.set_pressed_no_signal(b.get_meta("clave") == _ver)
			_pinta()
			Ui.aviso("Has ganado %d puntos de constelación" % int(P.points), "tesoro", "g:estrella")


# ───────────────────────── constelación ─────────────────────────
func _estrellas() -> void:
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	_cielo = Cielo.new()
	_cielo.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_cielo.sel = _sel
	_cielo.toca.connect(func(id: String) -> void:
		Sonido.toca("clic")
		_sel = id
		_detalle())
	var p := Ui.panel("Hundido", _cielo)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(p)
	_der = Ui.col(10)
	var d := Ui.panel("", _der)
	d.custom_minimum_size.x = 360
	f.add_child(d)
	_detalle()


static func estrella(id: String) -> Dictionary:
	for x: Dictionary in Datos.econ.constellation:
		if x.id == id:
			return x
	return {}


static func alcanza(x: Dictionary) -> bool:
	var e := rangos()
	return x.req.is_empty() or x.req.any(func(r: String) -> bool: return int(e.get(r, 0)) > 0)


func _detalle() -> void:
	Pantalla.vacia(_der)
	_cielo.sel = _sel
	_cielo.queue_redraw()
	var q := puntos()
	var li := int(q[0]) - int(q[1])
	var x := estrella(_sel)
	var n := int(rangos().get(_sel, 0))
	var t := Ui.fil(10)
	t.alignment = BoxContainer.ALIGNMENT_CENTER
	t.add_child(Ui.ico("g:estrella", 30, Ui.ORO))
	t.add_child(Ui.t("%d" % li, 32, Ui.ORO if li > 0 else Ui.SUAVE, Ui.titular))
	t.add_child(Ui.t("punto%s por gastar" % ("" if li == 1 else "s"), 17, Ui.SUAVE))
	_der.add_child(t)
	_der.add_child(Ui.divisor())
	_der.add_child(Ui.t(x.name, 24, Ui.ORO, Ui.titular, 1))
	_der.add_child(Ui.t("Rango %d de %d" % [n, int(x.max)], 17, Ui.BIEN if n >= int(x.max) else Ui.TXT, Ui.gorda, 1))
	var tx := Ui.parrafo(x.desc, 18)
	tx.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_der.add_child(tx)
	if n > 0 and int(x.max) > 1:
		var ac := []
		for s: String in x.mods:
			ac.append(Ficha.linea(s, float(x.mods[s]) * n) if Datos.stats.has(s) else "")
		var su := " · ".join(ac.filter(func(s: String) -> bool: return s != ""))
		if su != "":
			var pa := Ui.parrafo("Ahora: " + su, 16, Ui.BIEN)
			pa.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			_der.add_child(pa)
	_der.add_child(Ui.hueco())
	var no := ""
	if n >= int(x.max):
		no = "Brilla al máximo"
	elif not alcanza(x):
		no = "Enciende antes una vecina"
	elif li < int(x.cost):
		no = "Faltan puntos (%d)" % int(x.cost)
	var b := Ui.b(no if no != "" else "Encender · %d punto%s" % [int(x.cost), "" if int(x.cost) == 1 else "s"], "oro", _enciende, 19, "g:estrella" if no == "" else "")
	b.custom_minimum_size.y = 58
	b.disabled = no != ""
	_der.add_child(b)
	var r := Ui.b("Apagar todo (100 gemas)", "gris", _reinicia, 16, "g:ciclo")
	r.disabled = int(q[1]) == 0
	_der.add_child(r)
	_der.add_child(Ui.parrafo("Cada prestigio de cualquiera de tus héroes suma %d puntos. Las estrellas valen para todos ellos." % int(Datos.econ.prestige.points), 14, Ui.TENUE))


func _enciende() -> void:
	var id := _sel
	if await Ui.opera("estrella", {"id": id}) != null:
		Sonido.toca("don_ok")
		if is_instance_valid(_cielo):
			_cielo.brinda(id)
			_detalle()


func _reinicia() -> void:
	if await Ui.pregunta("Apagar la constelación", "Recuperas todos los puntos para repartirlos de nuevo. Cuesta 100 Gemas del Eclipse.", ["Apagar todo", "Cancelar"], ["rojo", "gris"]) != 0:
		return
	if await Ui.opera("estrella", {"r": true}) != null and is_instance_valid(_cielo):
		_detalle()


## Mapa de estrellas.
class Cielo extends Control:
	signal toca(id: String)
	var sel := ""
	var _t := 0.0
	var _fx := {}                 ## id → instante en que se encendió
	var _polvo := []

	func _init() -> void:
		clip_contents = true
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		var r := RandomNumberGenerator.new()
		r.seed = 11
		for i in 150:
			_polvo.append([Vector2(r.randf(), r.randf()), r.randf_range(.5, 1.7), r.randf_range(0, TAU), r.randf_range(.4, 1.6)])

	func brinda(id: String) -> void:
		_fx[id] = _t

	func _pos(x: Dictionary) -> Vector2:
		var k := minf((size.x - 90) / 10.0, (size.y - 100) / 9.0)
		var kx := (size.x - 110) / 10.0
		return Vector2(size.x / 2 + float(x.x) * kx, 52 + (float(x.y) + 3) * maxf(k, (size.y - 110) / 9.0))

	func _process(d: float) -> void:
		_t += d
		if is_visible_in_tree() and Engine.get_process_frames() % 2 == 0:
			queue_redraw()

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			var m := 44.0
			var q := ""
			for x: Dictionary in Datos.econ.constellation:
				var d := _pos(x).distance_to(e.position)
				if d < m:
					m = d
					q = x.id
			if q != "":
				toca.emit(q)

	func _draw() -> void:
		Ui.degradado(self, Rect2(Vector2.ZERO, size), Color("#0a0b1c"), Color("#1c1030"), false)
		Ui.dibuja(self, "brillo", Rect2(size * Vector2(.1, -.1), size * Vector2(.8, 1.1)), Color(.45, .25, .8, .22))
		for p in _polvo:
			var a: float = .35 + .35 * sin(_t * p[3] + p[2])
			draw_circle(p[0] * size, p[1], Color(.85, .88, 1, a))
		var est: Variant = Sesion.doc("est")
		var e: Dictionary = est if est is Dictionary else {}
		var por := {}
		for x: Dictionary in Datos.econ.constellation:
			por[x.id] = x
		for x: Dictionary in Datos.econ.constellation:
			for r: String in x.req:
				var a := _pos(x)
				var b := _pos(por[r])
				var on: bool = int(e.get(x.id, 0)) > 0 and int(e.get(r, 0)) > 0
				var me: bool = int(e.get(r, 0)) > 0
				if on:
					draw_line(a, b, Color(1, .75, .35, .25), 9, true)
				draw_line(a, b, Color("#ffd98a") if on else Color("#8f7bd0", .75) if me else Color("#4a4a70", .7), 2.6 if on else 1.8, true)
		for x: Dictionary in Datos.econ.constellation:
			var p := _pos(x)
			var n := int(e.get(x.id, 0))
			var ma := int(x.max)
			var ll: bool = n >= ma
			var al: bool = x.req.is_empty() or x.req.any(func(r: String) -> bool: return int(e.get(r, 0)) > 0)
			var R := 25.0 if int(x.cost) >= 3 else 20.0
			if n > 0:
				var g := R * (3.4 + .3 * sin(_t * 2 + p.x))
				Ui.dibuja(self, "brillo", Rect2(p - Vector2(g, g), Vector2(g, g) * 2), Color(1, .72, .32, .55 if ll else .32))
			if x.id == sel:
				draw_arc(p, R + 8, 0, TAU, 48, Color.WHITE, 2.2, true)
			if _fx.has(x.id):
				var k: float = (_t - _fx[x.id]) / .9
				if k < 1:
					draw_arc(p, R + 90 * k, 0, TAU, 64, Color(1, .85, .5, 1 - k), 5 * (1 - k) + 1, true)
			draw_circle(p, R, Color("#2a1c0c") if n > 0 else Color("#12132a"))
			draw_arc(p, R, 0, TAU, 40, Color("#ffd36a") if n > 0 else Color("#a78bff") if al else Color("#4a4a70"), 2.4, true)
			Ui.dibuja(self, "g:estrella", Rect2(p - Vector2(R, R) * .58, Vector2(R, R) * 1.16), Color("#ffe9a8") if n > 0 else Color("#8f80c8") if al else Color("#4a4a70"))
			if ma > 1:
				Ui.escribe(self, Ui.gorda, p + Vector2(0, R + 16), "%d/%d" % [n, ma], 13, Ui.ORO if ll else Ui.TXT if al else Ui.TENUE, 1, 3)


## Corona con llamas que crece con el prestigio.
class Corona extends Control:
	var n := 0
	var _t := 0.0

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _process(d: float) -> void:
		_t += d
		queue_redraw()

	func _draw() -> void:
		var c := size / 2
		draw_set_transform(c, _t * .12, Vector2.ONE)
		Ui.dibuja(self, "rayos", Rect2(-170, -170, 340, 340), Color(1, .6, .25, .10 + .03 * n))
		draw_set_transform(Vector2.ZERO)
		var g := 150 + 8 * sin(_t * 2)
		Ui.dibuja(self, "brillo", Rect2(c - Vector2(g, g), Vector2(g, g) * 2), Color(1, .55, .2, .25 + .04 * n))
		Ui.dibuja(self, "me_prestigio", Rect2(c - Vector2(78, 78), Vector2(156, 156)), Color.WHITE if n > 0 else Color(.62, .62, .7))
		if n > 0:
			Ui.escribe(self, Ui.titular, c + Vector2(0, 100), str(n), 40, Color("#ffe9a8"), 1, 9)
