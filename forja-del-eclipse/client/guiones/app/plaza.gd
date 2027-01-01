class_name Plaza
extends CanvasLayer
## Interfaz del campamento: ficha del héroe, accesos a cada pantalla, misión en curso, grupo, charla y salida a la aventura.

var camp: Campamento
var _raiz := Control.new()
var _dedo := Dedo.new()
var _nombres := Nombres.new()
var _ficha := FichaHeroe.new()
var _izq := Ui.col(2)
var _der := Ui.col(2)
var _arr := Ui.fil(8)
var _suceso := Suceso.new()
var _tira := TiraCharla.new()
var _bajo := PanelContainer.new()
var _ave := Aventura.new()
var _b := {}
var _sucio := true
var _sala := false
var _t := 0.0


func _init() -> void:
	layer = 5


func _ready() -> void:
	_raiz.set_anchors_preset(Control.PRESET_FULL_RECT)
	_raiz.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_raiz.theme = Ui.tema
	add_child(_raiz)
	_dedo.plaza = self
	_nombres.plaza = self
	for c in [_nombres, _dedo, _ficha, _izq, _der, _arr, _suceso, _tira, _bajo, _ave]:
		_raiz.add_child(c)
	_boton(_izq, "inventario", "me_bolsa", "Inventario", Color("#ffb35a"))
	_boton(_izq, "heroe", "me_habilidades", "Héroe", Color("#7fb4ff"))
	_boton(_izq, "forja", "me_forja", "Forja", Color("#ff7a3a"), "inventario", {"ver": "forja"})
	_boton(_izq, "misiones", "me_misiones", "Misiones", Color("#ffd45a"))
	_boton(_izq, "codice", "me_codice", "Códice", Color("#b48cff"))
	_boton(_der, "multijugador", "me_grupo", "Multijugador", Color("#6fd0ff"))
	_boton(_der, "gremio", "me_gremio", "Gremio", Color("#ff6a5a"))
	_boton(_der, "coliseo", "me_pvp", "Coliseo", Color("#ff9a4a"))
	_boton(_der, "clasificaciones", "me_ranking", "Ranking", Color("#ffd45a"))
	_boton(_der, "tienda", "me_tienda", "Tienda", Color("#8ae07a"))
	for k in ["oro", "gemas"]:
		var m := Pantalla.Contador.new()
		m.clave = k
		_arr.add_child(m)
	for q in [["temporada", "me_temporada"], ["correo", "me_correo"], ["menu", "g:lista"]]:
		var x := Ui.bi(q[1], func() -> void: Ui.abre(q[0]), 48)
		_arr.add_child(x)
		_b[q[0]] = x
	_ave.pressed.connect(func() -> void:
		Sonido.toca("cuerno", .7)
		Ui.abre("mapa"))
	_tira.pressed.connect(func() -> void: Ui.abre("chat"))
	_raiz.resized.connect(_coloca)
	Ui.cambia_pila.connect(_coloca)
	Sesion.cambia.connect(func(_q: Dictionary) -> void: _sucio = true)
	_consejos()
	Grupo.cambia.connect(func() -> void: _sucio = true)
	Charla.nueva.connect(func(_k: String, _l: Dictionary) -> void: _tira.pon())
	Charla.cambia.connect(_tira.pon)
	Grupo.charla.connect(func(_u: String, _n: String, _x: String) -> void: _tira.pon())
	Config.cambio.connect(func(k: String) -> void:
		if k in ["texto", "sigue"]:
			_sucio = true)
	_coloca()


func _boton(c: Container, k: String, ic: String, t: String, col: Color, pan := "", args := {}) -> void:
	var x := BotonMenu.new(ic, t, func() -> void: Ui.abre(pan if pan != "" else k, args), 62)
	x.color = col
	c.add_child(x)
	_b[k] = x


func _coloca() -> void:
	var s := _raiz.size
	var b := Ui.borde
	_ficha.position = Vector2(b.x + 10, b.y + 8)
	_izq.position = Vector2(b.x + 14, b.y + 118)
	_der.reset_size()
	_der.position = Vector2(s.x - b.z - 14 - 76, b.y + 72)
	_arr.reset_size()
	_arr.position = Vector2(s.x - b.z - 12 - _arr.get_combined_minimum_size().x, b.y + 10)
	_arr.size = _arr.get_combined_minimum_size()
	_tira.size = Vector2(370, 66)
	_tira.position = Vector2(b.x + 12, s.y - b.w - 76)
	_ave.size = Vector2(286, 92)
	_ave.position = Vector2(s.x - b.z - 298, s.y - b.w - 102)
	_bajo_pon()


func _bajo_pon() -> void:
	var s := _raiz.size
	var x0 := _tira.position.x + _tira.size.x + 12
	var x1 := _ave.position.x - 12
	var an := minf(560.0, x1 - x0)
	_bajo.custom_minimum_size.x = an
	_bajo.reset_size()
	_bajo.position = Vector2((x0 + x1) / 2 - an / 2, s.y - Ui.borde.w - 10 - _bajo.size.y)


## La primera visita al campamento y, más adelante, un recordatorio para no perder la cuenta con el teléfono.
func _consejos() -> void:
	await get_tree().create_timer(1.6).timeout
	if not is_inside_tree() or Ui.tapado() or Hallazgo.ocupado():
		return
	var nv := int(Sesion.heroe().get("lvl", 1))
	if nv < Lecciones.VETERANO and not Lecciones.vista("campamento"):
		Lecciones.apunta("campamento")
		await Ui.pregunta("Tu campamento", "Aquí descansas entre viajes. Habla con quien tiene encargos, mejora tu equipo en la forja y toca a tu héroe para vestirlo.\n\nCuando quieras volver al mundo, pulsa [b]Aventura[/b].", ["Entendido"], ["oro"])
		return
	for x: Array in [[30, "cuenta3"], [15, "cuenta2"], [5, "cuenta"]]:
		if nv < int(x[0]) or Lecciones.vista(x[1]):
			continue
		var r := await Red.llama("cuenta")
		if not r.ok or not is_inside_tree() or Ui.tapado():
			return
		for k in ["cuenta", "cuenta2", "cuenta3"].slice(0, 3 if x[0] == 30 else 2 if x[0] == 15 else 1):
			Lecciones.apunta(k)
		if r.r.get("email", "") != "" or r.r.get("cod", false):
			return
		if await Ui.pregunta("Protege tu progreso", "Tu cuenta vive en este teléfono. Si lo pierdes o lo cambias, solo podrás recuperarla con un [b]correo vinculado[/b] o con tu [b]código de recuperación[/b].", ["Protegerla ahora", "Más tarde"], ["oro", "gris"]) == 0:
			Ui.abre("ajustes", {"ver": "cuenta"})
		return


func _process(d: float) -> void:
	_t -= d
	if _t <= 0:
		_t = 1.0
		_suceso.pon()
		_suceso.position = Vector2(_raiz.size.x / 2 - _suceso.size.x / 2, Ui.borde.y + 8)
	if _sucio and not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		_sucio = false
		_pinta()


func _pinta() -> void:
	var h := Sesion.heroe()
	_ficha.pon(h)
	var nuevos := 0
	for it in Sesion.bolsa():
		if it.get("w", false):
			nuevos += 1
	_b.inventario.aviso = nuevos
	_b.heroe.aviso = -1 if int(h.get("pts", 0)) > 0 else 0
	_b.misiones.aviso = Progreso.por_cobrar()
	_b.multijugador.aviso = Grupo.ms.size() if Grupo.dentro() and Grupo.ms.size() > 1 else 0
	_b.correo.aviso = int(Sesion.E.get("correo", 0))
	_b.temporada.aviso = por_cobrar_temporada()
	_b.coliseo.apagado = int(h.get("lvl", 1)) < 10 and int(h.get("pr", 0)) == 0
	_b.coliseo.queue_redraw()
	_b.menu.aviso = Charla.sin_leer()
	Pantalla.vacia(_bajo)
	_sala = Grupo.dentro() and Grupo.ms.size() > 1
	_bajo.theme_type_variation = "PFino"
	if _sala:
		_carta_sala()
	else:
		_carta_mision(h)
	_bajo_pon.call_deferred()
	_nombres.sucio = true


static func por_cobrar_temporada() -> int:
	var t: Variant = Sesion.doc("tem")
	if not t is Dictionary:
		return 0
	var n := mini(int(float(t.get("xp", 0)) / float(Datos.econ.season.xp)), Datos.econ.season.tiers.size())
	return maxi(0, n - (t.c.size() if t.get("c") is Array else 0))


# ───────────────────────── tarjetas de abajo ─────────────────────────
func _carta_mision(h: Dictionary) -> void:
	var q := {}
	var act := Progreso.activas(h)
	var sig: String = Config.v("sigue")
	for x in act:
		if x.id == sig:
			q = x
	for x in act:  # lo que ya se puede cobrar va primero
		if Progreso.estado(x, h) == "lista":
			q = x
			break
	if q.is_empty() and not act.is_empty():
		q = act[0]
	var f := Ui.fil(12)
	_bajo.add_child(f)
	if q.is_empty():
		f.add_child(Ui.ico("me_misiones", 56))
		var c0 := Ui.col(0)
		c0.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c0.alignment = BoxContainer.ALIGNMENT_CENTER
		c0.add_child(Ui.t("Sin misión en curso", 19, Ui.ORO, Ui.gorda))
		c0.add_child(Ui.t("Habla con la gente de la región o abre tu diario", 16, Ui.SUAVE))
		f.add_child(c0)
		f.add_child(_centrado(Ui.b("Diario", "azul", func() -> void: Ui.abre("misiones"), 18)))
		return
	var lista: bool = Progreso.estado(q, h) == "lista"
	f.add_child(Ui.ico("me_misiones" if q.type == "principal" else "me_noticias", 60))
	var c := Ui.col(1)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	f.add_child(c)
	var cab := Ui.t(("Historia · " if q.type == "principal" else "Encargo · ") + String(Datos.reg.get(q.reg, {}).get("name", "")), 14, Ui.SUAVE)
	c.add_child(cab)
	var nom := Ui.t(q.name, 20, Ui.ORO, Ui.gorda)
	nom.clip_text = true
	nom.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	c.add_child(nom)
	if lista:
		c.add_child(Ui.t("¡Completada! Recoge tu recompensa", 16, Ui.BIEN))
		f.add_child(_centrado(Ui.b("Cobrar", "verde", func() -> void:
			var r: Variant = await Ui.opera("mision_cobra", {"h": h.id, "id": q.id})
			if r != null:
				Sonido.toca("mision"), 19)))
		return
	for l in Progreso.lineas(q, h):
		if int(l[1]) >= int(l[2]):
			continue
		var g := Ui.fil(8)
		var tx := Ui.t(l[0], 16, Ui.TXT)
		tx.clip_text = true
		tx.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		tx.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		g.add_child(tx)
		var ba := Barra.de(l[1], l[2], Color("#ffb43a"), "%s / %s" % [Datos.miles(l[1]), Datos.miles(l[2])], 18, 120)
		ba.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		g.add_child(ba)
		c.add_child(g)
		break
	f.add_child(_centrado(Ui.b("Continuar", "azul", func() -> void: Viaje.hacia(Viaje.falta(q, h), q.reg), 18)))


func _carta_sala() -> void:
	var f := Ui.fil(12)
	_bajo.add_child(f)
	var ca := Cara.de(Viaje.cara(Grupo.act), 60)
	f.add_child(ca)
	var c := Ui.col(3)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	f.add_child(c)
	var nom := Ui.t(Viaje.dice(Grupo.act), 18, Ui.ORO, Ui.gorda)
	nom.clip_text = true
	nom.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	c.add_child(nom)
	var g := Ui.fil(8)
	c.add_child(g)
	for m in Grupo.ms:
		var x := Cara.clase(m.get("c", ""), 38, 0)
		x.corona = m.u == Grupo.jefe
		x.apagada = not m.get("con", true)
		x.luz = 1 if m.get("ok", false) or m.u == Grupo.jefe else 2
		g.add_child(x)
	var bt: Button
	if Grupo.soy_jefe():
		var li := true
		for m in Grupo.ms:
			if m.u != Red.uid and not (m.get("ok", false) and m.get("con", true)):
				li = false
		if li and Grupo.act.get("modo", "") != "":
			bt = Ui.b("Empezar", "verde", func() -> void: Grupo.ordena({"k": "empieza"}), 19)
		else:
			bt = Ui.b("Sala", "azul", func() -> void: Ui.abre("multijugador"), 19)
	else:
		var ok: bool = Grupo.yo().get("ok", false)
		bt = Ui.b("Listo" if not ok else "Esperar", "verde" if not ok else "gris", func() -> void: Grupo.ordena({"k": "listo", "a": 0 if ok else 1}), 19)
	f.add_child(_centrado(bt))
	if not Grupo.soy_jefe():
		f.add_child(_centrado(Ui.bi("g:grupo", func() -> void: Ui.abre("multijugador"), 46)))


static func _centrado(b: Control) -> Control:
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return b


# ───────────────────────── piezas ─────────────────────────
## Toques en el escenario: abre al personaje tocado o gira la vista.
class Dedo extends Control:
	var plaza: Plaza
	var _p := Vector2.INF
	var _mv := 0.0

	func _init() -> void:
		set_anchors_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_STOP

	func _gui_input(e: InputEvent) -> void:
		var c := plaza.camp
		if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
			if e.pressed:
				_p = e.position
				_mv = 0.0
			elif _p != Vector2.INF:
				_p = Vector2.INF
				c.suelta()
				if _mv < 14.0:
					var g := c.en(e.position)
					if not g.is_empty():
						Sonido.toca("clic")
						g.cb.call()
		elif e is InputEventMouseMotion and _p != Vector2.INF:
			_mv += absf(e.relative.x) + absf(e.relative.y)
			c.gira(e.relative.x)


## Nombres sobre las cabezas y marcas de misión.
class Nombres extends Control:
	var plaza: Plaza
	var sucio := true
	var _marca := {}

	func _init() -> void:
		set_anchors_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _process(_d: float) -> void:
		if plaza.camp.listo:
			queue_redraw()

	func _draw() -> void:
		var c := plaza.camp
		if not c.listo:
			return
		if sucio:
			sucio = false
			_marca.clear()
			for n: Dictionary in Datos.reg[c.region].npcs:
				_marca[n.name] = Progreso.de_npc(n.id, Sesion.heroe())
		var t0 := Time.get_ticks_msec() / 1000.0
		for g in c.gente:
			if not is_instance_valid(g.n) or String(g.t) == "":
				continue
			var p: Vector2 = c.cam.unproject_position(g.n.global_position + Vector3(0, float(g.alto) + .16, 0))
			var y := p.y
			if String(g.sub) != "":
				Ui.escribe(self, Ui.letra, Vector2(p.x, y), g.sub, Ui.tam(15), Color(1, 1, 1, .82), 1, 5)
				y -= 17
			Ui.escribe(self, Ui.gorda, Vector2(p.x, y), g.t, Ui.tam(17), g.c, 1, 6)
			var m: int = _marca.get(g.t, 0)
			if m > 0 and m < 3:
				var q := Rect2(p.x - 15, y - 58 + sin(t0 * 2.6) * 3.0, 30, 36)
				Ui.dibuja(self, "marca_mision", q, Color.WHITE if m == 2 else Color(1, .85, .45))


## Placa del héroe elegido.
class FichaHeroe extends BaseButton:
	var _h := {}
	var _firma := ""
	var _c: Cara

	func _init() -> void:
		custom_minimum_size = Vector2(336, 98)
		size = custom_minimum_size
		focus_mode = Control.FOCUS_NONE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		pressed.connect(func() -> void:
			Sonido.toca("clic")
			Ui.abre("heroe"))

	func pon(h: Dictionary) -> void:
		_h = h
		if not h.is_empty():
			var a := Aspecto.de_heroe(h, Sesion.equipo())
			var f := "%s|%d" % [var_to_str(a), int(h.lvl)]
			if f != _firma:
				_firma = f
				if _c:
					_c.queue_free()
				_c = Cara.heroe(a, 86, int(h.lvl))
				_c.position = Vector2(4, 4)
				add_child(_c)
				_c.size = Vector2(86, 86)
		queue_redraw()

	func _draw() -> void:
		if _h.is_empty():
			return
		var ci := get_canvas_item()
		Ui.nueve(ci, "placa", Rect2(40, 4, size.x - 40, 74), Color(1, 1, 1, .96))
		var x := 98.0
		Ui.escribe(self, Ui.gorda, Vector2(x, 28), _h.name, Ui.tam(21), Ui.ORO, 0, 5)
		var cl: Dictionary = Datos.clases.get(_h.cls, {})
		var pr := int(_h.get("pr", 0))
		Ui.escribe(self, Ui.letra, Vector2(x, 47), "%s · nivel %d%s" % [cl.get("name", ""), int(_h.lvl), " · prestigio %d" % pr if pr > 0 else ""], Ui.tam(15), Datos.CLASE_C.get(_h.cls, Ui.TXT).lerp(Color.WHITE, .45), 0, 4)
		var tope := Progreso.xp_para(int(_h.lvl))
		var k := clampf(float(_h.get("xp", 0)) / tope, 0, 1) if int(_h.lvl) < 100 else 1.0
		var q := Rect2(x, 54, size.x - x - 26, 11)
		Ui.nueve(ci, "barra_fina", q)
		if k > .01:
			Ui.nueve(ci, "relleno", Rect2(q.position + Vector2(3, 3), Vector2((q.size.x - 6) * k, q.size.y - 6)), Color("#ffb43a"))
		Ui.dibuja(self, "g:espadas", Rect2(x - 2, 73, 20, 20), Color("#ffe3ac"))
		Ui.escribe(self, Ui.gorda, Vector2(x + 22, 89), "Poder %s" % Datos.miles(int(_h.get("pw", 0))), Ui.tam(17), Color("#ffe9c4"), 0, 5)


## Cuenta atrás del jefe mundial o suceso en curso.
class Suceso extends BaseButton:
	var _a := ""
	var _b := ""
	var _ic := "me_mundial"
	var _vivo := false
	var _n := 0

	func _init() -> void:
		custom_minimum_size = Vector2(300, 52)
		size = custom_minimum_size
		focus_mode = Control.FOCUS_NONE
		visible = false
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		pressed.connect(func() -> void:
			Sonido.toca("clic")
			Ui.abre("jefes"))

	func pon() -> void:
		var m: Variant = Sesion.E.get("mundo")
		if not m is Dictionary:
			visible = false
			return
		var t := Sesion.ahora()
		var j: Variant = m.get("mun")
		var ev: Array = m.get("ev", []) if m.get("ev") is Array else []
		_n += 1
		var a := ""
		var b := ""
		_vivo = false
		if j is Dictionary:
			var nom: String = Datos.jefes.get(j.boss, {}).get("name", "Jefe mundial")
			if t >= float(j.ini) and t < float(j.fin):
				_vivo = true
				a = nom
				b = "¡Ha despertado! Quedan %s" % Datos.tiempo(float(j.fin) - t)
			elif t < float(j.ini):
				a = nom
				b = "Despierta en %s" % Datos.tiempo(float(j.ini) - t)
			_ic = "me_mundial"
		if not _vivo and not ev.is_empty() and (a == "" or _n % 14 >= 7):
			var e: Dictionary = {}
			for x: Dictionary in Datos.eventos.values() if Datos.eventos is Dictionary else Datos.eventos:
				if x.id == ev[0].id:
					e = x
			if not e.is_empty():
				a = e.name
				b = "Termina en %s" % Datos.tiempo(float(ev[0].fin) - t)
				_ic = "me_evento"
		visible = a != ""
		if a != _a or b != _b:
			_a = a
			_b = b
			var w := maxf(Ui.gorda.get_string_size(a, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.tam(18)).x, Ui.letra.get_string_size(b, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.tam(15)).x) + 104
			size = Vector2(maxf(230, w), 52)
			queue_redraw()

	func _draw() -> void:
		Ui.nueve(get_canvas_item(), "placa", Rect2(Vector2.ZERO, size), Color(1.0, .74, .68) if _vivo else Color.WHITE)
		Ui.dibuja(self, _ic, Rect2(22, 5, 42, 42))
		Ui.escribe(self, Ui.gorda, Vector2(70, 23), _a, Ui.tam(18), Color("#ff9a7a") if _vivo else Ui.ORO, 0, 5)
		Ui.escribe(self, Ui.letra, Vector2(70, 41), _b, Ui.tam(15), Color.WHITE if _vivo else Ui.SUAVE, 0, 4)


## Últimas líneas de la charla.
class TiraCharla extends BaseButton:
	const COL := {"mundo": "#cfd6e8", "gremio": "#8cf0a0"}
	var _l: Array = []

	func _init() -> void:
		focus_mode = Control.FOCUS_NONE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _ready() -> void:
		pon()

	func pon() -> void:
		_l = []
		for x in Charla.ultimas(3):
			_l.append([x[1].n, x[1].t, Color(COL.get(x[0], "#ffb0e0"))])
		if Grupo.dentro():
			for x in Grupo.lineas.slice(-2):
				_l.append([x[1], x[2], Color("#8cd0ff")])
		_l = _l.slice(-3)
		queue_redraw()

	func _draw() -> void:
		Ui.nueve(get_canvas_item(), "negro", Rect2(Vector2.ZERO, size), Color(1, 1, 1, .85))
		Ui.dibuja(self, "redondo", Rect2(8, 14, 38, 38))
		Ui.dibuja(self, "g:chat", Rect2(18, 24, 18, 18), Color("#ffe3ac"))
		if _l.is_empty():
			Ui.escribe(self, Ui.letra, Vector2(56, 39), "Charla con otros Forjados" if Config.v("chat") else "El chat está desactivado", Ui.tam(16), Ui.TENUE, 0, 3)
			return
		var y := 58.0 - (3 - _l.size()) * 10.0
		for i in range(_l.size() - 1, -1, -1):
			var x: Array = _l[i]
			var n: String = x[0] + ": "
			var w := Ui.gorda.get_string_size(n, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
			Ui.escribe(self, Ui.gorda, Vector2(56, y), n, 15, x[2], 0, 3)
			var s: String = x[1]
			if Ui.letra.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x > size.x - 68 - w:
				while s.length() > 2 and Ui.letra.get_string_size(s + "…", HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x > size.x - 68 - w:
					s = s.left(-1)
				s += "…"
			Ui.escribe(self, Ui.letra, Vector2(56 + w, y), s, 15, Ui.TXT, 0, 3)
			y -= 19


## Gran botón dorado que abre el mapa del mundo.
class Aventura extends BaseButton:
	var _t := 0.0

	func _init() -> void:
		focus_mode = Control.FOCUS_NONE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _process(d: float) -> void:
		if is_visible_in_tree():
			_t += d
			queue_redraw()

	func _draw() -> void:
		var ci := get_canvas_item()
		var p := is_pressed()
		var q := Rect2(Vector2.ZERO, size).grow(-2 if p else 0)
		Ui.nueve(ci, "sombra9", q.grow(8), Color(0, 0, 0, .6))
		Ui.nueve(ci, "b_oro_p" if p else "b_oro", q, Color.WHITE, .72)
		var br := fmod(_t, 4.2) / .8  # un reflejo cruza el botón de vez en cuando
		if br < 1.0:
			var x := lerpf(-30, size.x + 30, br)
			for i in 6:
				var a := .10 * (1.0 - absf(i - 2.5) / 3.0)
				draw_colored_polygon(PackedVector2Array([Vector2(clampf(x + i * 7, 8, size.x - 8), 10), Vector2(clampf(x + i * 7 + 9, 8, size.x - 8), 10), Vector2(clampf(x + i * 7 - 11, 8, size.x - 8), size.y - 12), Vector2(clampf(x + i * 7 - 20, 8, size.x - 8), size.y - 12)]), Color(1, 1, .9, a)) if x + i * 7 > 34 and x + i * 7 < size.x - 24 else null
		Ui.dibuja(self, "me_mapa", Rect2(18, 13, 64, 64))
		Ui.escribe(self, Ui.negra, Vector2(88, 47), "AVENTURA", Ui.tam(28), Color("#fff4d6"), 0, 9)
		var r: Dictionary = Datos.reg.get(Sesion.heroe().get("reg", ""), {})
		Ui.escribe(self, Ui.gorda, Vector2(89, 69), r.get("name", "Elige tu destino"), Ui.tam(15), Color("#ffe3ac"), 0, 5)
