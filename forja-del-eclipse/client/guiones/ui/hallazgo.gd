class_name Hallazgo
extends Control
## Momento de la recompensa: el cofre se abre en 3D, los objetos salen de uno en uno y los ancestrales tienen su propia escena.
## Las peticiones se encolan; se cierran tocando la pantalla o con «Recoger».

signal cerrado

const PASO := .13
const SONIDO := ["cae", "cae", "cae_rara", "cae_epica", "cae_legen", "cae_mitica", "cae_ancestral"]

static var _cola: Array = []
static var _act: Hallazgo = null

var q := {}
var _t := 0.0
var _t0 := .25                     ## instante en que empiezan a salir los objetos
var _n := 0                        ## objetos ya mostrados
var _foco := -1                    ## objeto grande en primer plano
var _foco_t := 0.0
var _vistos := {}
var _mejor := 0
var _abierto := false
var _vp: SubViewport
var _tapa: Node3D
var _caja: Node3D
var _boton: Button
var _chispas: Array = []
var _flash := 0.0
var _pide := false
var _suelta := false               ## no captura el dedo (en plena partida)
var _carga := false                ## el cofre aún se está cargando: el tiempo no corre


## Ventana de recompensas. `l`: entradas de Rejilla con «txt».
static func premios(titulo: String, l: Array, sub := "", cofre := "") -> void:
	if l.is_empty():
		return
	_pon({"k": "premios", "t": titulo, "sub": sub, "l": l, "cofre": cofre})


static func ancestral(def: String, serie: int, clase := "", nick := "", suelta := false) -> void:
	_pon({"k": "ancestral", "def": def, "n": serie, "clase": clase, "nick": nick, "suelta": suelta})


static func _pon(d: Dictionary) -> void:
	_cola.append(d)
	_sigue()


static func ocupado() -> bool:
	return _act != null and is_instance_valid(_act)


static func _sigue() -> void:
	if ocupado() or _cola.is_empty():
		return
	_act = Hallazgo.new()
	_act.q = _cola.pop_front()
	Ui.encima.add_child(_act)


func _init() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_suelta = q.get("suelta", false)
	mouse_filter = Control.MOUSE_FILTER_IGNORE if _suelta else Control.MOUSE_FILTER_STOP
	if q.k == "ancestral":
		_pon_arma()
		Sonido.toca("ancestral")
		return
	for x in q.l:
		_mejor = maxi(_mejor, int(x.get("r", 0)))
	if q.cofre != "":
		_t0 = 1.55
		_carga = true
		var yo: WeakRef = weakref(self)
		Arca.prepara(func() -> void:
			if yo.get_ref() and is_inside_tree():
				_carga = false
				_pon_cofre(q.cofre)
				Sonido.toca("pica", .5, .8))
	else:
		Sonido.toca("hallazgo", .8)
	_boton = Ui.b("Recoger", "oro", _cierra, 21)
	_boton.custom_minimum_size = Vector2(210, 56)
	_boton.modulate.a = 0.0
	add_child(_boton)


func _exit_tree() -> void:
	if _act == self:
		_act = null


func _cierra() -> void:
	if _pide:
		return
	_pide = true
	_act = null
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	cerrado.emit()
	var t := create_tween()
	t.tween_property(self, "modulate:a", 0.0, .16)
	t.tween_callback(queue_free)
	_sigue()


func _gui_input(e: InputEvent) -> void:
	if _suelta or not (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT):
		return
	if q.k == "ancestral":
		if _t > 4.2:
			_cierra()
		return
	if _foco >= 0:
		_foco_t = maxf(_foco_t, 1.1)
	elif _t < _t0 and q.cofre != "":
		_t = maxf(_t, _t0 - .55)
	elif _n >= q.l.size() and _t > _t0 + .4:
		var i := _en(e.position)
		if i >= 0:
			var x: Dictionary = q.l[i]
			Ui.aviso(x.get("txt", ""), "tesoro", x.ic if not String(x.ic).begins_with("g:") else "")
		else:
			_cierra()


# ───────────────────────── 3D ─────────────────────────
func _escena(lado: Vector2i, alto: float) -> Camera3D:
	_vp = SubViewport.new()
	_vp.own_world_3d = true
	_vp.transparent_bg = true
	_vp.msaa_3d = Viewport.MSAA_4X
	_vp.size = lado
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_vp)
	var c := Camera3D.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_CLEAR_COLOR
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_white = 1.7
	c.environment = e
	c.fov = 28
	c.position = Vector3(0, alto, 0)
	_vp.add_child(c)
	for l in [[Vector3(-.5, .8, .7), Color(1, .9, .74), 1.7], [Vector3(.9, .3, -.5), Color(.55, .7, 1), 1.3]]:
		var s := DirectionalLight3D.new()
		s.look_at_from_position(l[0], Vector3.ZERO)
		s.light_color = l[1]
		s.light_energy = l[2]
		_vp.add_child(s)
	return c


func _pon_cofre(k: String) -> void:
	var c := _escena(Vector2i(560, 460), 0)
	c.look_at_from_position(Vector3(0, 1.75, 3.7), Vector3(0, .42, 0))
	_caja = Node3D.new()
	_vp.add_child(_caja)
	var nom := "arca_" + (k if Objeto.COLOR_COFRE.has(k) else "madera")
	_caja.add_child(Objeto.pieza(nom, "mundo/arcas"))
	_tapa = Objeto.pieza(nom + "_tapa", "mundo/arcas")
	_caja.add_child(_tapa)
	_caja.rotation.y = -.42


## El arma o joya ancestral gira en el centro.
func _pon_arma() -> void:
	var d: Dictionary = Datos.objetos.get(q.def, {})
	var a: Array = Aspecto.arma(q.def, 6, 0) if d.get("slot", "") == "arma" else []
	if a.is_empty():
		return
	var ruta := "arma/%s_%d" % [a[0], a[1]]
	Arte.pide(Arte.rutas(ruta), func() -> void:
		var m := Arte.modelo(ruta)
		if m == null or not is_instance_valid(self):
			return
		Arte.pide(Arte.rutas_tex(m), func() -> void:
			if not is_instance_valid(self) or not is_inside_tree():
				return
			var c := _escena(Vector2i(720, 720), 0)
			var caja := AABB()
			_caja = Node3D.new()
			_vp.add_child(_caja)
			var dentro := Node3D.new()
			_caja.add_child(dentro)
			for k in m.mallas:
				var n := MeshInstance3D.new()
				n.mesh = m.mallas[k]
				n.material_override = Arte.material(m, a[2] if a.size() > 2 else Color(1, 1, 1, 0))
				n.set_instance_shader_parameter("velado", Vector2(0, 1))
				dentro.add_child(n)
				caja = n.mesh.get_aabb() if caja.size == Vector3.ZERO else caja.merge(n.mesh.get_aabb())
			dentro.position = -caja.get_center()
			# en diagonal, con la parte larga hacia arriba
			var ej := caja.size.max_axis_index()
			dentro.position = -caja.get_center()
			_caja.rotation = Vector3(0, 0, .55) if ej == 1 else (Vector3(-PI / 2, 0, .55) if ej == 2 else Vector3(0, 0, PI / 2 - .55))
			var l := caja.size[ej]
			c.look_at_from_position(Vector3(0, 0, l * 2.15), Vector3.ZERO)
			_caja.set_meta("ej", _caja.rotation)))


# ───────────────────────── tiempo ─────────────────────────
func _process(d: float) -> void:
	if _carga:
		return
	_t += d
	_flash = maxf(0.0, _flash - d * 2.4)
	for x in _chispas:
		x[0] += x[1] * d
		x[1] = (x[1] as Vector2) * (1.0 - d * 1.4) + Vector2(0, 260) * d
		x[2] -= d
	_chispas = _chispas.filter(func(x: Array) -> bool: return x[2] > 0)
	if q.k == "ancestral":
		_paso_ancestral(d)
	else:
		_paso_premios(d)
	queue_redraw()


func _paso_premios(d: float) -> void:
	if _caja:
		var k := clampf(_t / .28, 0, 1)
		_caja.scale = Vector3.ONE * (1.0 + .25 * sin(k * PI)) * k
		if _t > .35 and _t < _t0 - .45:
			var f := (_t - .35) * 1.6
			_caja.rotation.z = sin(_t * 46.0) * .035 * f
			_caja.position.y = absf(sin(_t * 23.0)) * .05 * f
		elif _t >= _t0 - .45:
			_caja.rotation.z = 0
			_caja.position.y = 0
			if not _abierto:
				_abierto = true
				_flash = .75 if _mejor >= 4 else .4
				Sonido.toca("cofre")
				if _mejor >= 4 and Config.v("vibra"):
					Input.vibrate_handheld(120)
				_estalla(_centro_cofre(), Datos.rareza_c(_mejor), 46)
			var a := clampf((_t - _t0 + .45) / .4, 0, 1)
			_tapa.rotation.x = -1.95 * (1.0 - pow(1.0 - a, 3.0))
	if _foco >= 0:
		_foco_t += d
		if _foco_t > 1.75:
			_foco = -1
		return
	if _t > _t0 and _n < q.l.size() and _t > _t0 + _n * PASO:
		var x: Dictionary = q.l[_n]
		var r := int(x.get("r", 0))
		_vistos[_n] = _t
		_n += 1
		if r >= 4 and x.get("it") is Dictionary:
			_foco = _n - 1
			_foco_t = 0.0
			_t0 += 1.75
			_flash = .5
			_estalla(size / 2 + Vector2(0, -30), Datos.rareza_c(r), 50)
			Sonido.toca(SONIDO[mini(r, 6)])
			if Config.v("vibra"):
				Input.vibrate_handheld(60 + r * 30)
		elif r >= 2:
			Sonido.toca(SONIDO[mini(r, 6)], .8)
		else:
			Sonido.toca("oro", .6, randf_range(.95, 1.1))
	if _boton:
		_boton.position = Vector2(size.x / 2 - _boton.size.x / 2, size.y - 24 - Ui.borde.w - _boton.size.y)
		_boton.modulate.a = move_toward(_boton.modulate.a, 1.0 if _n >= q.l.size() else 0.0, d * 5)
		_boton.disabled = _n < q.l.size()


func _paso_ancestral(d: float) -> void:
	if _t > 1.55 and not _abierto:
		_abierto = true
		_flash = 1.0
		Sonido.toca("cae_ancestral")
		if Config.v("vibra"):
			Input.vibrate_handheld(500)
		_estalla(size / 2 + Vector2(0, -60), Color(1, .74, .34), 90)
		_estalla(size / 2 + Vector2(0, -60), Color(.8, .4, 1), 60)
	if _caja:
		_caja.rotate_y(d * .9)
		_caja.scale = Vector3.ONE * clampf((_t - 1.5) * 3.0, 0.001, 1.0)
	if _suelta and _t > 7.5 or _t > 60.0:
		_cierra()


func _estalla(c: Vector2, col: Color, n: int) -> void:
	if Config.calidad() == 0:
		@warning_ignore("integer_division")
		n = n / 2
	for i in n:
		_chispas.append([c, Vector2.from_angle(randf() * TAU) * randf_range(120, 620) - Vector2(0, 90), randf_range(.5, 1.3), col.lerp(Color.WHITE, randf() * .6), randf_range(1.6, 4.2)])


# ───────────────────────── dibujo ─────────────────────────
func _centro_cofre() -> Vector2:
	return Vector2(size.x / 2, size.y * .345)


func _lado() -> float:
	return 84.0 if q.l.size() <= 14 else (70.0 if q.l.size() <= 27 else 56.0)


func _celda(i: int) -> Rect2:
	var l := _lado()
	var con: bool = q.l.size() <= 5
	var sep := 14.0 if not con else 58.0
	var cols: int = mini(q.l.size(), maxi(1, int(minf(size.x - 80, 980.0) / (l + sep))))
	var filas: int = ceili(float(q.l.size()) / cols)
	@warning_ignore("integer_division")
	var f := i / cols
	var en_f: int = cols if f < filas - 1 else q.l.size() - cols * (filas - 1)
	var y0 := size.y * (.60 if q.cofre != "" else .43) - (0.0 if filas == 1 else (filas - 1) * (l + 14) * .32)
	return Rect2(size.x / 2 - (en_f * (l + sep) - sep) / 2 + (i % cols) * (l + sep), y0 + f * (l + 14), l, l)


func _en(p: Vector2) -> int:
	for i in q.l.size():
		if _celda(i).grow(6).has_point(p):
			return i
	return -1


func _rayos(c: Vector2, r: float, col: Color, a: float) -> void:
	draw_set_transform(c, _t * .35)
	Ui.dibuja(self, "rayos", Rect2(-r, -r, r * 2, r * 2), Color(col, .75 * a))
	draw_set_transform(c, -_t * .22)
	Ui.dibuja(self, "rayos", Rect2(-r * .8, -r * .8, r * 1.6, r * 1.6), Color(col.lightened(.4), .5 * a))
	draw_set_transform(Vector2.ZERO)
	Ui.dibuja(self, "brillo", Rect2(c - Vector2(r, r) * .8, Vector2(r, r) * 1.6), Color(col, .8 * a))


func _draw() -> void:
	if q.k == "ancestral":
		_dibuja_ancestral()
		return
	var a := clampf(_t / .2, 0, 1)
	draw_rect(Rect2(Vector2.ZERO, size), Color(.012, .010, .025, .84 * a))
	var col: Color = Datos.rareza_c(_mejor)
	var ab := clampf((_t - _t0 + .45) / .5, 0, 1) if q.cofre != "" else a
	var cc := _centro_cofre() if q.cofre != "" else Vector2(size.x / 2, size.y * .40)
	_rayos(cc, 250.0 if q.cofre != "" else 330.0, col, ab * (.85 if _foco < 0 else .3))
	if _vp and q.cofre != "":
		var w := 460.0
		draw_texture_rect(_vp.get_texture(), Rect2(cc.x - w / 2, cc.y - w * 460 / 560 / 2 - 18, w, w * 460 / 560), false, Color(a, a, a, a) if _foco < 0 else Color(.35, .35, .35, 1))
	var y := (46.0 if q.cofre != "" else size.y * .22) + Ui.borde.y
	Ui.escribe(self, Ui.titular, Vector2(size.x / 2, y), q.t, Ui.tam(33), Color(Ui.ORO, a), 1, 9)
	if q.sub != "":
		Ui.escribe(self, Ui.letra, Vector2(size.x / 2, y + 28), q.sub, Ui.tam(18), Color(Ui.SUAVE, a), 1, 5)
	var ci := get_canvas_item()
	var clase: String = Sesion.heroe().get("cls", "")
	for i in _n:
		if i == _foco:
			continue
		var x: Dictionary = q.l[i]
		var k := clampf((_t - float(_vistos[i])) / .22, 0, 1)
		var c := _celda(i)
		var e := k * (1.0 + .35 * sin(k * PI))
		var r := Rect2(c.get_center() - c.size * e / 2, c.size * e)
		var ra := int(x.get("r", -1))
		var osc := Color.WHITE if _foco < 0 else Color(.4, .4, .45)
		Ui.nueve(ci, "ranura", r, osc)
		if ra > 0:
			Ui.dibuja(self, "ranura_luz", r, Color(Datos.rareza_c(ra), .6) * osc)
		Ui.dibuja(self, x.ic, r.grow(-r.size.x * .07), Color(x.get("t", Color.WHITE)) * osc)
		if ra > 0:
			Ui.nueve(ci, "ranura_borde", r, Datos.rareza_c(ra) * osc)
		if x.get("n", "") != "":
			Ui.escribe(self, Ui.gorda, Vector2(r.end.x - 5, r.end.y - 6), x.n, int(17 * _lado() / 84.0 + 2), osc, 2, 5)
		if q.l.size() <= 5 and k >= 1.0:
			_nombre(x, Vector2(c.get_center().x, c.end.y + 22), 134.0, osc)
	if _foco >= 0:
		_dibuja_foco(q.l[_foco], clase)
	for x in _chispas:
		draw_circle(x[0], x[4], Color(x[3], clampf(x[2] * 1.6, 0, 1)))
	if _flash > 0:
		draw_rect(Rect2(Vector2.ZERO, size), Color(1, .96, .88, _flash * .8))


func _nombre(x: Dictionary, p: Vector2, ancho: float, osc: Color) -> void:
	var s: String = x.get("nom", x.get("txt", ""))
	var c: Color = Datos.rareza_c(int(x.r)).lightened(.2) if int(x.get("r", -1)) > 0 else Ui.TXT
	draw_multiline_string_outline(Ui.gorda, p - Vector2(ancho / 2, 0), s, HORIZONTAL_ALIGNMENT_CENTER, ancho, 15, 2, 5, Color(0, 0, 0, .85))
	draw_multiline_string(Ui.gorda, p - Vector2(ancho / 2, 0), s, HORIZONTAL_ALIGNMENT_CENTER, ancho, 15, 2, c * osc)


func _dibuja_foco(x: Dictionary, _clase: String) -> void:
	var r := int(x.r)
	var col: Color = Datos.rareza_c(r)
	var a := clampf(_foco_t / .12, 0, 1) * clampf((1.75 - _foco_t) / .25, 0, 1)
	var c := size / 2 + Vector2(0, -40)
	draw_rect(Rect2(Vector2.ZERO, size), Color(.01, .008, .02, .55 * a))
	_rayos(c, 260.0, col, a)
	var l := 168.0 * (1.0 + .6 * pow(1.0 - clampf(_foco_t / .28, 0, 1), 3))
	var t: Color = x.get("t", Color.WHITE)
	Ui.dibuja(self, x.ic, Rect2(c - Vector2(l, l) / 2, Vector2(l, l)), Color(t.r, t.g, t.b, a))
	Ui.escribe(self, Ui.titular, Vector2(c.x, c.y + 140), x.get("nom", ""), Ui.tam(36), Color(col.lightened(.25), a), 1, 9)
	Ui.escribe(self, Ui.gorda, Vector2(c.x, c.y + 170), "RAREZA " + Datos.rareza_n(r).to_upper(), Ui.tam(19), Color(1, .95, .85, a), 1, 5)


func _dibuja_ancestral() -> void:
	var d: Dictionary = Datos.objetos.get(q.def, {})
	var a := clampf(_t / .5, 0, 1) * (clampf((7.5 - _t) / .6, 0, 1) if _suelta else 1.0)
	draw_rect(Rect2(Vector2.ZERO, size), Color(.008, .004, .016, (.80 if _suelta else .95) * a))
	var c := Vector2(size.x / 2, size.y * .40)
	var oro := Color(1, .74, .34)
	var mor := Color(.72, .38, 1)
	# el eclipse crece hasta estallar
	var k := clampf(_t / 1.55, 0, 1)
	var R := lerpf(30, 190, k * k) if _t < 1.55 else 190.0 + 16.0 * sin(_t * 1.7)
	var lu := a * (k if _t < 1.55 else 1.0)
	_rayos(c, R * 2.1, oro, lu)
	_rayos(c, R * 1.6, mor, lu * .8)
	draw_circle(c, R * .74, Color(.01, .005, .02, a * .92))
	draw_arc(c, R * .74, 0, TAU, 72, Color(1, .86, .6, a), 3.0 + 2.0 * sin(_t * 9.0), true)
	if _t > 1.5:
		var e := clampf((_t - 1.5) / .5, 0, 1)
		if _vp:
			var l := R * 2.5
			draw_texture_rect(_vp.get_texture(), Rect2(c - Vector2(l, l) / 2, Vector2(l, l)), false, Color(a, a, a, a))
		else:
			var ic := Aspecto.icono(q.def, 6, q.clase)
			var l := 230.0 * (1.0 + .6 * pow(1.0 - e, 3))
			Ui.dibuja(self, ic[0], Rect2(c - Vector2(l, l) / 2, Vector2(l, l)), Color(1, 1, 1, a * e))
		var y := size.y * .40 + R + 62
		var nom: String = d.get("name", "")
		var sale := clampi(int((_t - 1.9) * 22.0), 0, nom.length())
		if sale > 0:
			Ui.escribe(self, Ui.negra, Vector2(c.x, y), nom.left(sale), Ui.tam(46), Color(1, .86, .56, a), 1, 11)
		if _t > 2.6:
			var b := clampf((_t - 2.6) / .5, 0, 1) * a
			Ui.escribe(self, Ui.gorda, Vector2(c.x, y + 34), "OBJETO ANCESTRAL" + (" · N.º %d DEL MUNDO" % int(q.n) if int(q.n) > 0 else ""), Ui.tam(20), Color(1, .95, .85, b), 1, 5)
		if _t > 3.2 and d.get("lore", "") != "":
			var b := clampf((_t - 3.2) / .7, 0, 1) * a
			var an := minf(760.0, size.x - 160)
			draw_multiline_string_outline(Ui.cursiva, Vector2(c.x - an / 2, y + 68), d.lore, HORIZONTAL_ALIGNMENT_CENTER, an, 20, 3, 5, Color(0, 0, 0, .8 * b))
			draw_multiline_string(Ui.cursiva, Vector2(c.x - an / 2, y + 68), d.lore, HORIZONTAL_ALIGNMENT_CENTER, an, 20, 3, Color(.93, .88, 1, b))
		if _t > 4.2 and not _suelta:
			Ui.escribe(self, Ui.letra, Vector2(c.x, size.y - 22 - Ui.borde.w), "Toca para continuar", Ui.tam(17), Color(1, 1, 1, .4 + .25 * sin(_t * 3.0)), 1, 4)
	for x in _chispas:
		draw_circle(x[0], x[4], Color(x[3], clampf(x[2] * 1.6, 0, 1) * a))
	if _flash > 0:
		draw_rect(Rect2(Vector2.ZERO, size), Color(1, .95, .85, _flash))
