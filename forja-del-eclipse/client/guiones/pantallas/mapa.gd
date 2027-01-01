extends Pantalla
## Mapa del mundo: las ocho regiones pintadas y, al tocar una, todo lo que se puede hacer en ella.
## Con «ver» muestra las listas de mazmorras o arenas (así elige también la sala su próxima partida).

const VER := [["mundo", "Mundo", "g:mundo"], ["mazmorras", "Mazmorras", "g:puerta"], ["arenas", "Arenas", "g:coliseo"]]
## Centro de cada región en la pintura (en partes de su tamaño) y altura de su rótulo.
const SITIO := {"bosque": Vector2(.128, .30), "montanas": Vector2(.385, .30), "desierto": Vector2(.645, .28), "congelado": Vector2(.885, .30),
	"muertos": Vector2(.128, .735), "pantanos": Vector2(.375, .765), "dragon": Vector2(.645, .755), "eclipse": Vector2(.885, .765)}

var _ver := "mundo"
var _l := Lienzo.new()
var _tabs: HBoxContainer
var _hoja: PanelContainer
var _col: VBoxContainer
var _reg := ""
var _pie: HBoxContainer
var _lista: Control


func monta() -> void:
	titulo = "Mapa de Ardehm"
	super()
	add_child(_l)
	move_child(_l, 1)
	_tabs = pestanas(VER, _ver, func(k: String) -> void: _cambia_a(k))
	cabecera.add_child(_tabs)
	cabecera.move_child(_tabs, 2)
	cabecera.add_child(Ui.bi("g:ajustes", func() -> void: Ui.abre("ajustes"), 44))
	_l.toca.connect(_elige)


func abre(a: Dictionary) -> void:
	_cambia_a(a.get("ver", "mundo"))
	_l.pinta()
	await Destinos.pide()
	if not is_inside_tree():
		return
	_l.pinta()
	if _ver != "mundo":
		_cambia_a(_ver)
	elif a.has("reg"):
		_elige(a.reg)


func refresca(q: Dictionary) -> void:
	if q.is_empty() or q.has("doc") or q.has("ch"):
		if q.is_empty():
			await Destinos.pide()
			if not is_inside_tree():
				return
		_l.pinta()
		if _reg != "":
			_pinta_hoja()


func vuelve() -> bool:
	if _reg != "":
		_cierra_hoja()
		return true
	return false


func _cambia_a(k: String) -> void:
	_ver = k
	for b in _tabs.get_children():
		b.set_pressed_no_signal(b.get_meta("clave") == k)
	_cierra_hoja()
	_l.visible = k == "mundo"
	Pantalla.vacia(cuerpo)
	if k == "mundo":
		_pon_pie()
	else:
		_pon_lista(k)


# ───────────────────────── pie del mapa ─────────────────────────
func _pon_pie() -> void:
	var c := Ui.col(0)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.add_child(Ui.hueco())
	_pie = Ui.fil(10)
	_pie.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pie.alignment = BoxContainer.ALIGNMENT_CENTER
	for q in [["Jefes", "g:craneo", "jefes", {}], ["Fosa Infinita", "g:pozo", "fosa", {}], ["Coliseo", "g:espadas", "coliseo", {}], ["Multijugador", "g:grupo", "multijugador", {}]]:
		var b := Ui.b(q[0], "azul", func() -> void: Ui.abre(q[2], q[3]), 18, q[1])
		b.custom_minimum_size = Vector2(196, 52)
		_pie.add_child(b)
	c.add_child(_pie)
	cuerpo.add_child(c)


# ───────────────────────── hoja de la región ─────────────────────────
func _elige(r: String) -> void:
	if r == _reg:
		return
	Sonido.toca("abre")
	_reg = r
	_l.mira(r)
	if _pie:
		_pie.visible = false
	_pinta_hoja()


func _cierra_hoja() -> void:
	if _reg == "":
		return
	_reg = ""
	_l.mira("")
	if _hoja:
		_hoja.queue_free()
		_hoja = null
	if _pie:
		_pie.visible = true


static func _hechas(reg: String) -> Array:
	var h := Sesion.heroe()
	var hec: Array = h.hec if h.get("hec") is Array else []
	var n := 0
	var t := 0
	for q: Dictionary in Datos.misiones.values():
		if q.reg == reg:
			t += 1
			if q.id in hec:
				n += 1
	return [n, t]


static func _mem(clave: String) -> int:
	var m: Variant = Sesion.doc("mem")
	var n := 0
	if m is Dictionary:
		for k: String in m:
			if k.begins_with(clave):
				n += 1
	return n


func _pinta_hoja() -> void:
	var r: Dictionary = Datos.reg[_reg]
	var des := 0
	if _hoja == null:
		_hoja = Ui.panel("Ventana")
		_hoja.set_anchors_and_offsets_preset(Control.PRESET_RIGHT_WIDE)
		_hoja.anchor_left = 1
		_hoja.offset_left = -486 - Ui.borde.z
		_hoja.offset_right = -10 - Ui.borde.z
		_hoja.offset_top = 66 + Ui.borde.y
		_hoja.offset_bottom = -8 - Ui.borde.w
		add_child(_hoja)
		_hoja.modulate.a = 0
		create_tween().tween_property(_hoja, "modulate:a", 1.0, .2)
	else:
		for x in _hoja.find_children("*", "ScrollContainer", true, false):
			des = (x as ScrollContainer).scroll_vertical
		Pantalla.vacia(_hoja)
	_col = Ui.col(6)
	_hoja.add_child(_col)
	var c := Ui.fil(8)
	var t := Ui.col(-3)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.add_child(Ui.t(r.name, 23, Ui.ORO, Ui.titular))
	t.add_child(Ui.t("Niveles %d a %d" % [int(r.lvl[0]), int(r.lvl[1])], 16, Ui.SUAVE))
	c.add_child(t)
	c.add_child(Ui.bi("g:no", _cierra_hoja, 42))
	_col.add_child(c)
	var l := Ui.col(7)
	l.add_child(Ui.parrafo(r.desc, 16, Ui.TXT, Ui.cursiva))
	var h := _hechas(_reg)
	var se: Variant = Sesion.doc("set")
	var sec: Variant = se.get("s_" + _reg) if se is Dictionary else null
	var f := Ui.fil(8)
	for q in [["g:mision", "Misiones", h[0], h[1]], ["g:bandera", "Lugares", _mem("v:%s:" % _reg), r.places.size()], ["g:secreto", "Secretos", sec.size() if sec is Dictionary else 0, r.secrets.size()]]:
		var x := Ui.col(1)
		x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		x.add_child(Ui.t(q[1], 14, Ui.SUAVE, null, 1))
		x.add_child(Barra.de(q[2], q[3], Color("#c9a45c"), "%d / %d" % [q[2], q[3]], 20))
		f.add_child(x)
	l.add_child(f)
	var ab := Destinos.abierto(_reg)
	if not ab:
		var p := Ui.fil(8)
		p.add_child(Ui.ico("g:candado", 24, Ui.MAL))
		p.add_child(Ui.parrafo(Destinos.por(_reg), 16, Color("#ffb0a4")))
		l.add_child(Ui.panel("Hundido", p))
	l.add_child(_fila_boss("altar", r.boss, "Jefe de la región"))
	for d: Dictionary in r.dungeons:
		l.add_child(fila("mazmorra", d.id, "r_" + d.boss, d.name, "Mazmorra · nivel %d" % int(d.lvl)))
	l.add_child(fila("arena", r.arena.id, "me_arena", r.arena.name, "Arena de supervivencia · nivel %d" % int(r.arena.lvl)))
	var m: Variant = Sesion.E.get("mundo", {}).get("mun")
	var act: bool = m is Dictionary and m.reg == _reg
	l.add_child(fila("mundial", r.world, "r_" + r.world, Datos.jefes[r.world].name, "Jefe mundial%s" % (" · ¡está aquí!" if act and m.act else "")))
	_col.add_child(Ui.desliza(l))
	var b := Ui.b("Explorar", "oro", func() -> void:
		Viaje.a({"modo": "region", "ref": _reg, "dif": 0}), 23, "g:brujula")
	b.custom_minimum_size.y = 60
	b.disabled = not ab
	_col.add_child(b)
	if des > 0:
		await get_tree().process_frame
		if _hoja:
			for x in _hoja.find_children("*", "ScrollContainer", true, false):
				(x as ScrollContainer).scroll_vertical = des


func _fila_boss(tipo: String, id: String, sub: String) -> Control:
	return fila(tipo, id, "r_" + id, Datos.jefes[id].name, sub)


## Fila de una actividad: retrato, nombre, estado y dificultades vencidas. Al tocarla se abre su ficha.
static func fila(tipo: String, id: String, ic: String, nombre_: String, sub: String) -> Control:
	var ab := Destinos.abierto(id)
	var f := Ui.fil(10)
	var ca: Control
	if ic.begins_with("r_"):
		ca = Cara.de(ic, 50, Color("#c9a45c") if ab else Color("#5a5f70"))
		(ca as Cara).apagada = not ab
	else:
		ca = Medallon.new(ic, 50, Color("#c9a45c") if ab else Color("#5a5f70"))
		(ca as Medallon).apagado = not ab
		ca.mouse_filter = Control.MOUSE_FILTER_IGNORE
	f.add_child(ca)
	var c := Ui.col(-3)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	var n := Ui.t(nombre_, 18, Ui.TXT if ab else Ui.TENUE, Ui.gorda)
	n.clip_text = true
	n.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	c.add_child(n)
	c.add_child(Ui.t(sub, 14, Ui.SUAVE if ab else Ui.TENUE))
	f.add_child(c)
	if tipo != "mundial":
		f.add_child(Hechas.new(id))
	if not ab:
		f.add_child(Ui.ico("g:candado", 22, Color("#8a90a2")))
	var b := Button.new()
	b.theme_type_variation = "Fila"
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_filter = Control.MOUSE_FILTER_PASS
	b.pressed.connect(func() -> void:
		Sonido.toca("clic")
		Ui.abre("jefes" if tipo == "mundial" else "desafio", {"ver": "mundial", "id": id} if tipo == "mundial" else {"tipo": tipo, "id": id}))
	return Contiene.new(b, f, Vector4(8, 4, 10, 4))


# ───────────────────────── listas ─────────────────────────
func _pon_lista(k: String) -> void:
	var c := Ui.col(6)
	if Viaje.en_grupo():
		var p := Ui.fil(8)
		p.add_child(Ui.ico("g:grupo", 24, Color("#8cf0a0")))
		p.add_child(Ui.t("Eliges para la sala: la partida se prepara y cada uno confirma que está listo." if Grupo.soy_jefe() else "Estás en un grupo: la próxima partida la elige quien dirige la sala.", 16, Ui.SUAVE))
		c.add_child(Ui.panel("PFino", p))
	var m := Ui.malla(2, 12, 8)
	for r: Dictionary in Datos.regiones:
		if k == "arenas":
			m.add_child(_ancha(fila("arena", r.arena.id, "me_arena", r.arena.name, "%s · nivel %d" % [r.name, int(r.arena.lvl)])))
		else:
			for d: Dictionary in r.dungeons:
				m.add_child(_ancha(fila("mazmorra", d.id, "r_" + d.boss, d.name, "%s · nivel %d" % [r.name, int(d.lvl)])))
	c.add_child(Ui.desliza(m))
	var p := Ui.panel("", c)
	cuerpo.add_child(p)


static func _ancha(c: Control) -> Control:
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return c


## Cinco puntos con el color de cada dificultad vencida.
class Hechas extends Control:
	var _r := ""

	func _init(ref: String) -> void:
		_r = ref
		custom_minimum_size = Vector2(70, 14)
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		for i in Datos.difs.size():
			var p := Vector2(7 + i * 14, 7)
			draw_circle(p, 5.2, Color(0, 0, 0, .7))
			if Destinos.hecho(_r, i):
				draw_circle(p, 4.2, Color(Datos.difs[i].color))
			else:
				draw_arc(p, 4, 0, TAU, 16, Color(1, 1, 1, .22), 1.2, true)


# ───────────────────────── la pintura ─────────────────────────
class Lienzo extends Control:
	signal toca(r: String)

	static var tx: Texture2D
	var _mira := ""
	var _k := 0.0                     ## 0 mapa entero · 1 acercado a la región
	var _de := Vector2(.5, .5)
	var _r := {}
	var _p := ""
	var _ini := Vector2.ZERO

	func _init() -> void:
		set_anchors_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_STOP
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		clip_contents = true

	func pinta() -> void:
		queue_redraw()

	func mira(r: String) -> void:
		if r != "":
			_mira = r
			_de = SITIO[r]
		var t := create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		t.tween_method(func(v: float) -> void:
			_k = v
			queue_redraw(), _k, 1.0 if r != "" else 0.0, .45)
		if r == "":
			t.tween_callback(func() -> void: _mira = "")

	## Rectángulo de la pintura en pantalla.
	func _marco() -> Rect2:
		var s := Vector2(2048, 1152)
		# en pantallas cuadradas (tabletas) no se llena el alto: se perderían las regiones de los lados
		var e := maxf(size.x / s.x, minf(size.y / s.y, size.x / s.x * 1.12))
		var z := 1.0 + .55 * _k
		var q := s * e * z
		# el centro visible: el del mapa o, con la hoja abierta, la región en el hueco de la izquierda
		var hueco := Vector2((size.x - 490) / 2, size.y / 2 + 20)
		var o := (size - q) / 2
		var o2 := hueco - q * (_de - Vector2(0, .06))
		o = o.lerp(o2, _k)
		o.x = clampf(o.x, size.x - q.x, 0)
		o.y = clampf(o.y, size.y - q.y, 0) if q.y > size.y else (size.y - q.y) / 2
		return Rect2(o, q)

	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color("#0a0c15"))
		if tx == null and ResourceLoader.exists("res://arte/ui/mundo.res"):
			tx = Arte.textura("res://arte/ui/mundo.res")
		var m := _marco()
		if tx:
			draw_texture_rect(tx, m, false)
			if m.position.y > 0:
				var f := Color("#0a0c15")
				Ui.degradado(self, Rect2(0, m.position.y - 1, size.x, 80), f, Color(f, 0))
				Ui.degradado(self, Rect2(0, m.end.y - 79, size.x, 80), Color(f, 0), f)
		Ui.degradado(self, Rect2(0, size.y - 90, size.x, 90), Color(0, 0, 0, 0), Color(0, 0, 0, .7))
		_r.clear()
		var h := Sesion.heroe()
		var mu: Variant = Sesion.E.get("mundo", {}).get("mun")
		for r: Dictionary in Datos.regiones:
			var ab := Destinos.abierto(r.id)
			var c: Vector2 = m.position + m.size * (SITIO[r.id] as Vector2)
			_rotulo(r, c, ab, h.get("reg", "") == r.id, mu is Dictionary and mu.reg == r.id and mu.act)
		# la cabecera va por encima de los rótulos: al acercarse, los vecinos pasan por debajo
		draw_rect(Rect2(0, 0, size.x, 46), Color(.015, .018, .035, .90))
		Ui.degradado(self, Rect2(0, 46, size.x, 52), Color(.015, .018, .035, .90), Color(.015, .018, .035, 0))

	func _rotulo(r: Dictionary, c: Vector2, ab: bool, aqui: bool, mundial: bool) -> void:
		var pal: PackedStringArray = r.name.split(" ")
		var l := [r.name]
		if r.name.length() > 13:         # dos líneas equilibradas
			var mejor := 999
			for i in range(1, pal.size()):
				var a := " ".join(pal.slice(0, i))
				var b := " ".join(pal.slice(i))
				if maxi(a.length(), b.length()) < mejor:
					mejor = maxi(a.length(), b.length())
					l = [a, b]
		var w := 0.0
		for s: String in l:
			w = maxf(w, Ui.titular.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 19).x)
		var q := Rect2(c - Vector2(w / 2 + 30, 10), Vector2(w + 60, 22 * l.size() + 38))
		# con el mapa entero, los rótulos no se salen ni quedan bajo los botones de abajo
		q.position = q.position.lerp(q.position.clamp(Vector2(6, 90), size - q.size - Vector2(6, 68)), 1.0 - _k)
		c.x = q.get_center().x
		_r[r.id] = q.grow_individual(20, 78, 20, 10)
		var on: bool = _p == r.id or (_mira == r.id and _k > .3)
		if on:
			Ui.dibuja(self, "brillo", q.grow(70), Color(1, .75, .35, .5))
		Ui.nueve(get_canvas_item(), "placa", q, Color.WHITE if ab else Color(.62, .64, .72))
		var y := q.position.y + 29
		for s: String in l:
			Ui.escribe(self, Ui.titular, Vector2(c.x, y), s, 19, (Color("#ffe6b0") if ab else Color("#9aa0b0")), 1, 5)
			y += 22
		Ui.escribe(self, Ui.gorda, Vector2(c.x, y - 1), "Nivel %d – %d" % [int(r.lvl[0]), int(r.lvl[1])], 14, Color("#8cf0a0") if ab else Color("#ff9a8a"), 1, 4)
		var ic := []
		if not ab:
			ic.append(["g:candado", Color("#c8ccd8")])
		if aqui:
			ic.append(["g:brujula", Color("#ffd24a")])
		if mundial:
			ic.append(["g:craneo", Color("#ff6a4a")])
		var x := c.x - (ic.size() - 1) * 19.0
		for i: Array in ic:
			var p := Vector2(x, q.position.y - 15)
			draw_circle(p, 17, Color(.03, .03, .06, .92))
			draw_arc(p, 17, 0, TAU, 32, Color("#c9a45c"), 2, true)
			Ui.dibuja(self, i[0], Rect2(p - Vector2(11, 11), Vector2(22, 22)), i[1])
			x += 38

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
			var r := ""
			for k: String in _r:
				if (_r[k] as Rect2).has_point(e.position):
					r = k
			if r == "" and _k < .1:        # fuera del rótulo vale la región más cercana
				var m := _marco()
				var mejor := .2
				for k: String in SITIO:
					var d: Vector2 = ((e.position - m.position) / m.size - ((SITIO[k] as Vector2) - Vector2(0, .08))) * Vector2(1.6, 1)
					if d.length() < mejor:
						mejor = d.length()
						r = k
			if e.pressed:
				_p = r
				_ini = e.position
			else:
				if r != "" and r == _p and _ini.distance_to(e.position) < 40:
					toca.emit(r)
				_p = ""
			queue_redraw()
