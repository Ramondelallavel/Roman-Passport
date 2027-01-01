class_name Mando
extends Control
## Mandos táctiles de la partida. Sigue cada dedo por separado: la interfaz normal de Godot solo atiende al primero,
## y aquí hay que moverse, atacar y tocar un botón a la vez.

signal pide(slot: int, dir: Variant, dist: float)  ## acción pedida; `dir` nulo = puntería automática
signal boton(id: String)

const PALANCA_R := 66.0
const MUERTA := .13
## Ranura → [ángulo, distancia al botón principal, radio]
const SITIO := {0: [0.0, 0.0, 66.0], 1: [178.0, 152.0, 42.0], 2: [214.0, 152.0, 42.0], 3: [250.0, 152.0, 42.0], 4: [286.0, 152.0, 42.0], 5: [232.0, 254.0, 49.0], 6: [175.0, 254.0, 38.0], 7: [200.0, 264.0, 33.0]}

var partida: Partida
var activo := true
var mv := Vector2.ZERO           ## movimiento en ejes del servidor
var ataca := false
var ataca_dir: Variant = null
var apunta := {}                 ## {slot, vec (−1…1 en ejes del servidor), no: cancelar}
var uso := {}                    ## {txt, ic}: botón contextual
var botones := {}                ## botones del HUD: id → {q: Rect2, cb?, on}

var _dedos := {}
var _base := Vector2.ZERO        ## centro del botón principal
var _pal := Vector2.ZERO         ## centro de la palanca
var _pomo := Vector2.ZERO        ## −1…1 en pantalla
var _k := 1.0
var _hund := {}                  ## ranura → 0–1 (hundimiento del botón)
var _listo_t := {}               ## ranura → instante en que terminó su espera
var _antes := {}
var _t := 0.0


func _init() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _ready() -> void:
	resized.connect(coloca)
	Config.cambio.connect(func(k: String) -> void:
		if k in ["tam_botones", "zurdo", "palanca_fija"]:
			coloca())
	coloca()


## Vector de pantalla → ejes del servidor (la cámara mira en diagonal).
static func mundo(v: Vector2) -> Vector2:
	return Vector2(v.x + v.y, v.y - v.x) * .70710678


func _espejo(p: Vector2) -> Vector2:
	return Vector2(size.x - p.x, p.y) if Config.v("zurdo") else p


func coloca() -> void:
	_k = float(Config.v("tam_botones"))
	var der := Ui.borde.x if Config.v("zurdo") else Ui.borde.z
	_base = Vector2(size.x - der - 34 - 92 * _k, size.y - Ui.borde.w - 26 - 92 * _k)
	var izq := Ui.borde.z if Config.v("zurdo") else Ui.borde.x
	_pal = _espejo(Vector2(izq + 156, size.y - Ui.borde.w - 142))
	queue_redraw()


func centro(slot: int) -> Vector2:
	var s: Array = SITIO[slot]
	return _espejo(_base + Vector2.from_angle(deg_to_rad(s[0])) * s[1] * _k)


func radio(slot: int) -> float:
	return SITIO[slot][2] * _k


func caja_uso() -> Rect2:
	var c := _espejo(_base + Vector2(-346, -164) * _k)
	return Rect2(c - Vector2(112, 28), Vector2(224, 56))


func _cancela() -> Vector2:
	return _espejo(_base + Vector2(-44, -300) * _k)


func suelta_todo() -> void:
	_dedos.clear()
	mv = Vector2.ZERO
	_pomo = Vector2.ZERO
	ataca = false
	ataca_dir = null
	apunta = {}


func _notification(que: int) -> void:
	if que in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_WM_WINDOW_FOCUS_OUT]:
		suelta_todo()


# ───────────────────────── dedos ─────────────────────────
func _input(e: InputEvent) -> void:
	if not activo or not is_visible_in_tree():
		return
	if Ui.tapado():
		if not _dedos.is_empty():
			suelta_todo()
		return
	if e is InputEventScreenTouch:
		if e.pressed and not e.canceled:
			if _pulsa(e.index, e.position):
				get_viewport().set_input_as_handled()
		elif _dedos.has(e.index):
			_suelta(e.index, e.position, e.canceled)
			get_viewport().set_input_as_handled()
	elif e is InputEventScreenDrag and _dedos.has(e.index):
		_arrastra(e.index, e.position)
		get_viewport().set_input_as_handled()
	elif e is InputEventKey and not e.echo:
		_tecla(e)


func _pulsa(i: int, p: Vector2) -> bool:
	for id in botones:
		var b: Dictionary = botones[id]
		if b.get("on", true) and (b.q as Rect2).grow(5).has_point(p):
			_dedos[i] = {"t": "btn", "id": id}
			b.p = true
			return true
	if not partida or not partida.puede_mandar():
		return false
	if not uso.is_empty() and caja_uso().grow(8).has_point(p):
		_dedos[i] = {"t": "uso"}
		_hund[8] = 1.0
		pide.emit(8, null, 0.0)
		return true
	var mejor := -1
	var md := 1e9
	for s: int in SITIO:
		var d := p.distance_to(centro(s)) / radio(s)
		if d < 1.2 and d < md:
			md = d
			mejor = s
	if mejor >= 0:
		_hund[mejor] = 1.0
		var ya := mejor in [6, 7]
		if mejor == 0:
			ataca = true
			ataca_dir = null
		elif not ya:
			ya = partida.apuntado(mejor) == "self"
		_dedos[i] = {"t": "slot", "s": mejor, "p0": p, "hecho": ya}
		if ya:
			pide.emit(mejor, null, 0.0)
		return true
	var zx := size.x - p.x if Config.v("zurdo") else p.x
	if zx < size.x * .47 and p.y > size.y * .24:
		for d in _dedos.values():
			if d.t == "pal":
				return false
		var o := p
		if Config.v("palanca_fija"):
			if p.distance_to(_pal) > PALANCA_R * 2.1:
				return false
			o = _pal
		_dedos[i] = {"t": "pal", "o": o}
		_arrastra(i, p)
		return true
	return false


func _arrastra(i: int, p: Vector2) -> void:
	var d: Dictionary = _dedos[i]
	match d.t:
		"pal":
			var v: Vector2 = (p - d.o) / PALANCA_R
			var l := v.length()
			if l > 1.4 and not Config.v("palanca_fija"):
				d.o = p - v / l * PALANCA_R * 1.4
			_pomo = v.limit_length(1.0)
			_mueve()
		"btn":
			botones[d.id].p = (botones[d.id].q as Rect2).grow(16).has_point(p)
		"slot":
			var v: Vector2 = p - d.p0
			if d.s == 0:
				ataca_dir = mundo(v).angle() if v.length() > 26.0 else null
			elif not d.hecho:
				if v.length() > 17.0 or not apunta.is_empty() and apunta.slot == d.s:
					apunta = {"slot": d.s, "vec": mundo(v / 96.0).limit_length(1.0), "no": p.distance_to(_cancela()) < 50.0}


func _suelta(i: int, p: Vector2, anulado := false) -> void:
	var d: Dictionary = _dedos[i]
	_dedos.erase(i)
	match d.t:
		"pal":
			_pomo = Vector2.ZERO
			_mueve()
		"btn":
			var b: Dictionary = botones.get(d.id, {})
			if not b.is_empty():
				b.p = false
				if not anulado and (b.q as Rect2).grow(16).has_point(p):
					Sonido.toca("clic")
					if b.has("cb"):
						b.cb.call()
					else:
						boton.emit(d.id)
		"slot":
			if d.s == 0:
				ataca = false
				ataca_dir = null
			elif not d.hecho and not anulado:
				if not apunta.is_empty() and apunta.slot == d.s:
					if not apunta.no:
						var v: Vector2 = apunta.vec
						if v.length() < .12:
							pide.emit(d.s, null, 0.0)
						else:
							pide.emit(d.s, v.angle(), v.length() * partida.alcance(d.s))
				else:
					pide.emit(d.s, null, 0.0)
			if not apunta.is_empty() and apunta.slot == d.s:
				apunta = {}


func _mueve() -> void:
	var l := _pomo.length()
	if l < MUERTA:
		mv = Vector2.ZERO
	else:
		var k := clampf((l - MUERTA) / (.82 - MUERTA), 0.0, 1.0)
		mv = mundo(_pomo / l) * (1.0 if k > .75 else maxf(.35, k))


# Teclado (tabletas con funda, Chromebook y pruebas).
const TECLAS := {KEY_1: 1, KEY_2: 2, KEY_3: 3, KEY_4: 4, KEY_R: 5, KEY_SPACE: 6, KEY_Q: 7, KEY_E: 8}
var _cruz := {}


func _tecla(e: InputEventKey) -> void:
	var k := e.physical_keycode
	if k in [KEY_W, KEY_A, KEY_S, KEY_D]:
		_cruz[k] = e.pressed
		var v := Vector2(float(_cruz.get(KEY_D, false)) - float(_cruz.get(KEY_A, false)), float(_cruz.get(KEY_S, false)) - float(_cruz.get(KEY_W, false)))
		mv = mundo(v.normalized())
	elif k == KEY_J:
		ataca = e.pressed
	elif e.pressed and TECLAS.has(k) and partida and partida.puede_mandar():
		_hund[TECLAS[k]] = 1.0
		pide.emit(TECLAS[k], null, 0.0)


# ───────────────────────── dibujo ─────────────────────────
func _process(d: float) -> void:
	_t += d
	for s in _hund.keys():
		var quieto := true
		for x in _dedos.values():
			if x.t == "slot" and x.s == s or s == 8 and x.t == "uso":
				quieto = false
		if quieto:
			_hund[s] = maxf(0.0, _hund[s] - d * 7.0)
			if _hund[s] <= 0.0:
				_hund.erase(s)
	queue_redraw()


static func _circulo(n := 40) -> PackedVector2Array:
	var o := PackedVector2Array()
	for i in n:
		o.append(Vector2.from_angle(TAU * i / n))
	return o


static var _cir := _circulo()


## Icono recortado en círculo.
static func redondo(c: CanvasItem, ic: String, p: Vector2, r: float, tinte := Color.WHITE, z := 1.0) -> void:
	if not Ui._reg.has(ic):
		return
	var q: Array = Ui._reg[ic]
	var t: Texture2D = q[0]
	var reg: Rect2 = q[1]
	var ts := t.get_size()
	var pts := PackedVector2Array()
	var uv := PackedVector2Array()
	var m := reg.get_center()
	var h := (reg.size.x * .5 - 1.0) / z
	for v in _cir:
		pts.append(p + v * r)
		uv.append((m + v * h) / ts)
	c.draw_colored_polygon(pts, tinte, uv, t)


## Sector que falta por recargar (en sentido horario desde arriba).
static func tarta(c: CanvasItem, p: Vector2, r: float, k: float, color: Color) -> void:
	if k <= .003:
		return
	if k > .997:
		c.draw_circle(p, r, color)
		return
	var n := maxi(3, int(36 * k) + 1)
	var pts := PackedVector2Array([p])
	for i in n + 1:
		pts.append(p + Vector2.from_angle(-PI / 2 - TAU * k * i / n) * r)
	c.draw_colored_polygon(pts, color)


func _draw() -> void:
	if not activo or partida == null:
		return
	_dibuja_palanca()
	if partida.mandos_visibles():
		for s: int in [6, 7, 1, 2, 3, 4, 5, 0]:
			_dibuja_slot(s)
		if not uso.is_empty():
			_dibuja_uso()
		if not apunta.is_empty():
			var c := _cancela()
			draw_circle(c, 40, Color(.35, .03, .03, .85 if apunta.no else .5))
			Ui.dibuja(self, "aro", Rect2(c - Vector2(44, 44), Vector2(88, 88)), Color(1, .5, .45) if apunta.no else Color(1, .8, .8, .7))
			Ui.dibuja(self, "g:no", Rect2(c - Vector2(18, 18), Vector2(36, 36)), Color(1, .75, .7))


func _dibuja_palanca() -> void:
	var o := _pal
	var on := false
	for d in _dedos.values():
		if d.t == "pal":
			o = d.o
			on = true
	var r := PALANCA_R * 1.28
	Ui.dibuja(self, "palanca", Rect2(o - Vector2(r, r), Vector2(r, r) * 2), Color(1, 1, 1, .78 if on else .34))
	var p := o + _pomo * PALANCA_R
	var q := 33.0
	Ui.dibuja(self, "palanca_pomo", Rect2(p - Vector2(q, q), Vector2(q, q) * 2), Color(1, 1, 1, .95 if on else .5))


func _dibuja_slot(s: int) -> void:
	var f := partida.ranura(s)
	if f.is_empty():
		return
	var h: float = _hund.get(s, 0.0)
	var r := radio(s) * (1.0 - h * .07)
	var c := centro(s)
	var cd: float = f.cd
	if _antes.get(s, 0.0) > .05 and cd <= .05:
		_listo_t[s] = _t
	_antes[s] = cd
	if f.vacio:
		draw_circle(c, r, Color(.02, .025, .05, .45))
		Ui.dibuja(self, "aro", Rect2(c - Vector2(r, r) * 1.12, Vector2(r, r) * 2.24), Color(.6, .6, .7, .5))
		Ui.dibuja(self, "g:candado", Rect2(c - Vector2(12, 12), Vector2(24, 24)), Color(.7, .72, .8, .7))
		return
	var lista: bool = cd <= .05 and f.ok
	if s == 5 and lista:
		var b := r * (1.75 + sin(_t * 4.0) * .10)
		Ui.dibuja(self, "brillo", Rect2(c - Vector2(b, b), Vector2(b, b) * 2), Color(f.c, .75))
	draw_circle(c, r * .98, Color(.02, .025, .05, .9))
	var tin := Color.WHITE if f.ok else Color(.42, .46, .62)
	if cd > .05:
		tin = Color(.55, .55, .6)
	redondo(self, f.ic, c, r * .93, tin.lightened(h * .25))
	if cd > .05:
		tarta(self, c, r * .93, clampf(cd / maxf(f.tot, .1), 0.0, 1.0), Color(0, 0, .02, .66))
		var txt := str(ceili(cd)) if cd >= 1.0 else ("%.1f" % cd).replace(".", ",")
		Ui.escribe(self, Ui.gorda, c + Vector2(0, 8 * _k), txt, int(24 * _k) if s != 5 else int(27 * _k), Color(1, .96, .85), 1, 6)
	else:
		var q := _t - float(_listo_t.get(s, -9.0))
		if q < .45:
			var z := r * (1.0 + q * 1.3)
			draw_arc(c, z, 0, TAU, 40, Color(f.c.lightened(.4), 1.0 - q / .45), 4.0, true)
	Ui.dibuja(self, "cristal", Rect2(c - Vector2(r, r), Vector2(r, r) * 2), Color(1, 1, 1, .8))
	if s == 0 or s == 5:
		var g := r * 1.115
		Ui.dibuja(self, "aro_grande", Rect2(c - Vector2(g, g), Vector2(g, g) * 2), Color(1, .97, .9) if s == 0 or lista else Color(.72, .72, .8))
	else:
		var g := r * 1.13
		Ui.dibuja(self, "aro", Rect2(c - Vector2(g, g), Vector2(g, g) * 2), Color.WHITE if f.ok else Color(.72, .74, .85))
	if f.num >= 0:
		var p := c + Vector2(r * .68, r * .68)
		draw_circle(p, 13 * _k, Color(.03, .03, .06, .95))
		var otra: float = f.get("otra", -1.0)
		draw_arc(p, 13 * _k, 0, TAU, 24, Color(.86, .66, .32) if otra < 0.0 else Color(.4, .34, .26), 2.0, true)
		if otra > 0.0:  # cuánto falta para la carga siguiente
			draw_arc(p, 13 * _k, -PI / 2, -PI / 2 + TAU * otra, 24, Color(1, .85, .45), 3.0, true)
		Ui.escribe(self, Ui.gorda, p + Vector2(0, 6 * _k), str(f.num), int(17 * _k), Color(1, .95, .8) if f.num > 0 else Ui.MAL, 1, 2)
	if s == 0 and ataca_dir != null or not apunta.is_empty() and apunta.slot == s:
		var g := r * 1.55
		Ui.dibuja(self, "apunta", Rect2(c - Vector2(g, g), Vector2(g, g) * 2), Color(1, .85, .5, .6))


func _dibuja_uso() -> void:
	var q := caja_uso()
	var h: float = _hund.get(8, 0.0)
	q = q.grow(-h * 3.0)
	var pul := .5 + .5 * sin(_t * 5.0)
	Ui.nueve(get_canvas_item(), "sombra9", q.grow(10), Color(1, .75, .3, .35 + pul * .25))
	Ui.nueve(get_canvas_item(), "b_oro_p" if h > .3 else "b_oro", q)
	redondo(self, uso.ic, Vector2(q.position.x + 30, q.get_center().y), 20)
	var g := 23.0
	Ui.dibuja(self, "aro", Rect2(Vector2(q.position.x + 30 - g, q.get_center().y - g), Vector2(g, g) * 2))
	var tam := 20
	var w := Ui.gorda.get_string_size(uso.txt, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x
	if w > q.size.x - 72:
		tam = int(tam * (q.size.x - 72) / w)
	Ui.escribe(self, Ui.gorda, Vector2(q.position.x + 60 + (q.size.x - 72) / 2, q.get_center().y + 7), uso.txt, tam, Color("#fff6e0"), 1, 5)
