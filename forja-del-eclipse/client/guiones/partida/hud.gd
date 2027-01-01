class_name Hud
extends CanvasLayer
## Todo lo que se dibuja sobre la partida: vida y recursos, grupo, jefes, radar, objetivos, avisos, botín y mandos.
## Los paneles se dibujan a mano y los toques los reparte `Mando`, que sigue varios dedos a la vez.

var partida: Partida
var rot := Rotulos.new()
var mando := Mando.new()
var radar := Minimapa.new()
var sucio := true                        ## han cambiado vida, recursos o estados
var sucio_grupo := true
var sucio_jefes := true

var _raiz := Control.new()
var _velo := ColorRect.new()
var _vm := ShaderMaterial.new()
var _yo := Propio.new()
var _grupo := Companeros.new()
var _jefes := Jefes.new()
var _der := Derecha.new()
var _menu := Menu.new()
var _charla := Tira.new()
var _botin := Botin.new()
var _cartel := Cartel.new()
var _dones := Dones.new()
var _suelo := Caido.new()
var _hall := Trofeo.new()
var _red := Corte.new()
var lec := Lecciones.new()

var _gp := {}                            ## compañeros según el servidor: cuenta → [apodo, clase, nivel, punto, vida, estado]
var _dano := 0.0
var _oscuro := 0.0
var _oscuro_o := 0.0
var _osc_v := 1.0
var _negro := 0.0
var _negro_o := 0.0
var _neg_v := 1.0


func _init() -> void:
	layer = 5
	_raiz.set_anchors_preset(Control.PRESET_FULL_RECT)
	_raiz.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_raiz)
	_raiz.add_child(rot)
	_vm.shader = preload("res://sombreadores/velo_hud.gdshader")
	_velo.material = _vm
	_velo.set_anchors_preset(Control.PRESET_FULL_RECT)
	_velo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_raiz.add_child(_velo)
	for p in [_charla, _botin, _grupo, _yo, _jefes, _der]:
		p.h = self
		_raiz.add_child(p)
	radar.h = self
	_raiz.add_child(radar)
	_menu.h = self
	_raiz.add_child(_menu)
	_raiz.add_child(mando)
	lec.hud = self
	_raiz.add_child(lec)
	for p in [_cartel, _suelo, _dones, _hall, _red]:
		p.h = self
		_raiz.add_child(p)


func _ready() -> void:
	rot.partida = partida
	mando.partida = partida
	_raiz.resized.connect(_coloca)
	Ui.cambia_pila.connect(_coloca)
	Config.cambio.connect(func(k: String) -> void:
		if k in ["zurdo", "tam_botones", "texto"]:
			_coloca())
	Sesion.cambia.connect(func(_q: Dictionary) -> void:
		_der.sucio = true
		_menu.sucio = true)
	Grupo.cambia.connect(func() -> void: sucio_grupo = true)
	Grupo.charla.connect(func(_u: String, n: String, t: String) -> void: linea(n, t, Color("#8cf0a0")))
	_coloca()


func _coloca() -> void:
	var s := _raiz.size
	var b := Ui.borde
	_yo.position = Vector2(b.x + 8, b.y + 6)
	_grupo.position = Vector2(b.x + 12, b.y + 124)
	radar.position = Vector2(s.x - b.z - 14 - Minimapa.R * 2, b.y + 12)
	_der.position = Vector2(s.x - b.z - 276, b.y + 164)
	_menu.position = Vector2(radar.position.x - 10 - Menu.PASO * Menu.LISTA.size(), b.y + 12)
	_jefes.position = Vector2(s.x / 2, b.y + 8)
	_jefes.ancho = clampf(minf(s.x / 2 - _menu_ancho() - 26, s.x / 2 - b.x - 372) * 2.0, 340.0, 560.0)
	_charla.position = Vector2(s.x / 2 - 215, s.y - b.w - 96)
	_botin.position = Vector2(b.x + 16, b.y + 300)
	for p in [_yo, _grupo, _der, _menu, _jefes, _charla, _botin, _cartel, _dones, _suelo, _hall]:
		p.queue_redraw()
	_menu.sucio = true
	mando.coloca()


func _menu_ancho() -> float:
	return _raiz.size.x - _menu.position.x


## ¿Hay un panel en ese punto? Los rótulos del mundo no se escriben debajo.
func tapa(p: Vector2) -> bool:
	var s := _raiz.size
	if p.y < _yo.position.y + 108 and p.x < _yo.position.x + 350:
		return true
	if p.x > _menu.position.x - 30 and p.y < _menu.position.y + 74 or p.x > radar.position.x - 34 and p.y < _der.position.y + 36:
		return true
	return p.y < _jefes.position.y + _jefes.alto() and absf(p.x - s.x / 2) < _jefes.ancho / 2 + 20


# ───────────────────────── vida de la partida ─────────────────────────
func limpia() -> void:
	_cartel.limpia()
	_jefes.mal.clear()
	_der.obs.clear()
	_dones.pon([], 0)
	_suelo.visible = false
	_gp.clear()
	_oscuro_o = 0.0
	_negro_o = 0.0
	_osc_v = 9.0
	_neg_v = 9.0
	sucio = true
	sucio_grupo = true
	sucio_jefes = true


func mapa_nuevo(m: Dictionary, celdas: PackedByteArray) -> void:
	radar.pon(m, celdas)
	_der.marc = []
	_der.jug = {}
	_der.sucio = true


func heroe_listo() -> void:
	_yo.foto = null
	sucio = true
	mando.queue_redraw()


func puerta(_i: int, _cerrada: bool) -> void:
	pass


func sala(i: int, st: int) -> void:
	if st == 2 and i > 0:
		linea("", "Sala despejada", Ui.BIEN)


func _process(d: float) -> void:
	_dano = maxf(0.0, _dano - d * 1.9)
	_oscuro = move_toward(_oscuro, _oscuro_o, d * _osc_v)
	_negro = move_toward(_negro, _negro_o, d * _neg_v)
	var u := partida.u_yo
	var k := 1.0
	if u and not partida.caido:
		k = clampf(u.hp / u.hpmax, 0.0, 1.0)
	var baja := clampf((.32 - k) / .32, 0.0, 1.0)
	var ve := _dano > .01 or baja > .01 or _oscuro > .01 or _negro > .01
	_velo.visible = ve
	if ve:
		_vm.set_shader_parameter("dano", _dano)
		_vm.set_shader_parameter("baja", baja)
		_vm.set_shader_parameter("oscuro", _oscuro)
		_vm.set_shader_parameter("negro", _negro)
		_vm.set_shader_parameter("asp", _raiz.size.x / maxf(1.0, _raiz.size.y))
		if u and _oscuro > .01:
			var p := partida.cam.unproject_position(u.position + Vector3(0, .9, 0))
			_vm.set_shader_parameter("foco", p / _raiz.size)


# ───────────────────────── mensajes que recibe de la partida ─────────────────────────
func golpe(k: float) -> void:
	_dano = maxf(_dano, k)


func velo(tipo: String, v: float, tr: float) -> void:
	if tipo == "negro":
		_negro_o = v
		_neg_v = 1.0 / maxf(.05, tr)
	else:
		_oscuro_o = v
		_osc_v = 1.0 / maxf(.05, tr)


func queja(txt: String) -> void:
	_cartel.queja(txt)


func advierte(txt: String, dur: float) -> void:
	_cartel.aviso(txt, dur)
	Sonido.toca("alerta", .9, 1.0, .4)


func rotulo(t: String, sub: String, sty: String) -> void:
	_cartel.rotulo(t, sub, sty)


func objetivo(a: Array) -> void:
	var f := 0.0
	if float(a[4]) > 0.0:
		f = partida._ts + float(a[4])
	_der.obs[a[0]] = {"txt": a[1], "cur": float(a[2]), "max": float(a[3]), "fin": f, "sty": a[5], "t": partida.efx.reloj}
	_der.sucio = true


func quita_objetivo(id: String) -> void:
	_der.obs.erase(id)
	_der.sucio = true


func mecanica(m: Dictionary) -> void:
	_cartel.mecanica(m)


func fin_mecanica(id: int, ok: bool) -> void:
	_cartel.fin_mecanica(id, ok)


func dones(l: Array, seg: float) -> void:
	_dones.pon(l, seg)


func marcador(marc: Array, meta: int) -> void:
	_der.marc = marc
	_der.meta = meta
	_jefes.queue_redraw()


func puntos_de(uid: int, nick: String, eq: int, bajas: int, muertes: int) -> void:
	_der.jug[uid] = [nick, eq, bajas, muertes]
	_jefes.queue_redraw()


func caida(seg: float, reanima: int, por: Unidad) -> void:
	_suelo.pon(seg, reanima, por, false)


func muerto(por: Unidad) -> void:
	_suelo.pon(0.0, 0, por, true)


func reanimaciones(n: int) -> void:
	_suelo.reanima = n


func en_pie() -> void:
	_suelo.visible = false
	mando.botones.erase("levanta")
	sucio = true


func pon_xp(lvl: int, xp: float) -> void:
	_charla.nivel = lvl
	_charla.xp = xp
	_charla.queue_redraw()


func gana_xp(g: float, lvl: int, xp: float) -> void:
	pon_xp(lvl, xp)
	_charla.suma(g)


func linea(nick: String, txt: String, c: Color) -> void:
	_charla.linea(nick, txt, c)


func mensaje(txt: String, tipo := "aviso") -> void:
	Ui.aviso(txt, tipo)


func botin(b: Dictionary) -> void:
	_botin.pon(b)


func guardado() -> void:
	_menu.guardado = Time.get_ticks_msec() + 1600
	_menu.queue_redraw()


func marca_mapa(p: Vector2) -> void:
	radar.marcas.append([p, Time.get_ticks_msec() / 1000.0 + 8.0])


func corte(si: bool) -> void:
	_red.visible = si


func pon_companeros(l: Array) -> void:
	_gp.clear()
	for x in l:
		_gp[x[0]] = [x[1], x[2], int(x[3]), Vector2(x[4], x[5]), float(x[6]) / 100.0, int(x[7])]
	sucio_grupo = true


## Los del grupo, estén o no a la vista: {u, n, clase, nivel, pos, vida, est (0 bien, 1 caído, 2 muerto, 3 sin conexión), uni}.
func companeros() -> Array:
	var l := []
	var visto := {}
	var abierta: bool = partida.destino.get("modo", "") in ["region", "mundial"]
	for u: Unidad in partida.unidades.values():
		if u.tipo != Unidad.JUGADOR or u == partida.u_yo or u.enemigo_de(partida.equipo):
			continue
		var id: String = u.ficha.get("u", "")
		if abierta and not Grupo.es(id):
			continue
		visto[id] = true
		l.append({"u": id, "n": u.ficha.get("n", u.nombre), "clase": u.def, "nivel": u.nivel, "pos": Vector2(u.position.x, u.position.z), "vida": 0.0 if u.caido or u.muerto else clampf(u.hp / u.hpmax, 0.0, 1.0), "est": 3 if u.ausente else (2 if u.muerto else (1 if u.caido else 0)), "uni": u})
	for id in _gp:
		if not visto.has(id):
			var g: Array = _gp[id]
			l.append({"u": id, "n": g[0], "clase": g[1], "nivel": g[2], "pos": g[3], "vida": g[4], "est": g[5], "uni": null})
	return l


# ═════════════════════════ piezas ═════════════════════════
class Pieza extends Control:
	var h: Hud

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	## Barra con marco, rastro de lo perdido y escudo.
	func barra(q: Rect2, k: float, c: Color, rastro := 0.0, escudo := 0.0, marco := "carril") -> void:
		var ci := get_canvas_item()
		Ui.nueve(ci, marco, q)
		var g := 3.0 if marco == "carril" else 2.0
		var d := q.grow(-g)
		if rastro > k + .002:
			draw_rect(Rect2(d.position, Vector2(d.size.x * minf(1.0, rastro), d.size.y)), Color(1, .86, .6, .8))
		if k > .002:
			Ui.nueve(ci, "relleno", Rect2(d.position, Vector2(maxf(3.0, d.size.x * k), d.size.y)), c)
		if escudo > .004:
			draw_rect(Rect2(d.position, Vector2(d.size.x * minf(1.0, escudo), d.size.y * .40)), Color(.78, .94, 1, .85))

	## Escribe encogiendo la letra hasta que quepa en `an`; si ni así cabe, acaba en puntos suspensivos.
	func encaja(f: Font, p: Vector2, s: String, tam: int, minimo: int, an: float, c: Color, al := 1, borde := 4) -> void:
		while tam > minimo and f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x > an:
			tam -= 1
		if f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x > an:
			while s.length() > 1 and f.get_string_size(s + "…", HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x > an:
				s = s.left(-1)
			s = s.strip_edges() + "…"
		Ui.escribe(self, f, p, s, tam, c, al, borde)

	## Banda horizontal que se desvanece hacia los lados y hacia arriba y abajo.
	func banda(c: Vector2, w: float, al: float, col: Color) -> void:
		var n := 12
		var tr := Color(col, 0.0)
		for i in n:
			var a := float(i) / n * 2.0 - 1.0
			var b := float(i + 1) / n * 2.0 - 1.0
			var ca := Color(col, col.a * pow(cos(a * PI / 2), 1.4))
			var cb := Color(col, col.a * pow(cos(b * PI / 2), 1.4))
			var xa := c.x + a * w / 2
			var xb := c.x + b * w / 2
			var y0 := c.y - al / 2
			var y1 := c.y - al * .28
			var y2 := c.y + al * .28
			var y3 := c.y + al / 2
			draw_polygon(PackedVector2Array([Vector2(xa, y0), Vector2(xb, y0), Vector2(xb, y1), Vector2(xa, y1)]), PackedColorArray([tr, tr, cb, ca]))
			draw_polygon(PackedVector2Array([Vector2(xa, y1), Vector2(xb, y1), Vector2(xb, y2), Vector2(xa, y2)]), PackedColorArray([ca, cb, cb, ca]))
			draw_polygon(PackedVector2Array([Vector2(xa, y2), Vector2(xb, y2), Vector2(xb, y3), Vector2(xa, y3)]), PackedColorArray([ca, cb, tr, tr]))

	## Fila de estados con el tiempo que les queda.
	func estados(u: Unidad, p: Vector2, lado: float, maximo: int) -> void:
		var ts := h.partida.ahora_srv()
		var l := []
		for id in u.estados:
			if Ui.hay("es_" + id):
				l.append(id)
		var x := p.x
		for id in l.slice(0, maximo):
			var e: Dictionary = u.estados[id]
			var malo: bool = Datos.estados.get(id, {}).get("bad", false)
			var q := Rect2(x, p.y, lado, lado)
			draw_rect(q.grow(1), Color(.03, .03, .06, .75))
			Ui.dibuja(self, "es_" + id, q)
			var falta: float = clampf((float(e.fin) - ts) / maxf(.1, float(e.dur)), 0.0, 1.0)
			if float(e.dur) < 600.0:
				draw_rect(Rect2(x, p.y, lado, lado * (1.0 - falta)), Color(0, 0, 0, .55))
			draw_rect(q.grow(1), Color("#e0503e") if malo else Color("#6fb7e8"), false, 1.5)
			if int(e.n) > 1:
				Ui.escribe(self, Ui.gorda, Vector2(x + lado + 1, p.y + lado + 1), str(int(e.n)), 13, Color.WHITE, 2, 4)
			x += lado + 5


## Retrato, vida, recurso y estados del jugador.
class Propio extends Pieza:
	var foto: Texture2D
	var _t := 0.0

	func _ready() -> void:
		size = Vector2(370, 112)
		h.mando.botones["retrato"] = {"q": Rect2(), "on": true, "cb": func() -> void: Ui.abre("heroe")}

	func _process(d: float) -> void:
		_t -= d
		if _t <= 0.0:
			_t = .05
			h.mando.botones.retrato.q = Rect2(position, Vector2(104, 104))
			queue_redraw()

	func _draw() -> void:
		var pa := h.partida
		var u := pa.u_yo
		var c := Vector2(52, 52)
		var r := 41.0
		if u and foto == null:
			foto = Retrato.de(Aspecto.jugador(u.ficha))
		draw_circle(c, r + 2, Color(.03, .035, .06))
		if foto:
			Retrato.redondo(self, foto, c, r)
		else:
			Mando.redondo(self, "r_c_" + pa.id_clase, c, r)
		if pa.caido:
			draw_circle(c, r, Color(.35, .02, .02, .55))
			Ui.dibuja(self, "g:calavera", Rect2(c - Vector2(20, 20), Vector2(40, 40)), Color(1, .8, .75))
		var g := r * 1.115
		Ui.dibuja(self, "aro_grande", Rect2(c - Vector2(g, g), Vector2(g, g) * 2))
		if u == null:
			return
		var p := c + Vector2(29, 31)
		draw_circle(p, 15, Color(.05, .045, .07))
		draw_arc(p, 15, 0, TAU, 28, Color(.88, .68, .34), 2.2, true)
		Ui.escribe(self, Ui.gorda, p + Vector2(0, 6), str(u.nivel), 17, Color("#ffe6b0"), 1, 3)
		var k := clampf(u.hp / u.hpmax, 0.0, 1.0)
		var q := Rect2(98, 13, 238, 25)
		barra(q, k, Color("#d8281f").lerp(Color("#ff5b3a"), .25 + .25 * sin(Time.get_ticks_msec() / 130.0) if k < .3 else 0.0), u.hp_vista, u.escudo)
		var tx := "%s / %s" % [Datos.miles(maxf(0.0, u.hp)), Datos.miles(u.hpmax)]
		if u.escudo > .004:
			tx += "  (+%s)" % Datos.corto(u.escudo * u.hpmax)
		Ui.escribe(self, Ui.gorda, Vector2(q.get_center().x, 31), tx, 16, Color.WHITE, 1, 4)
		var res: Dictionary = pa.clase().get("res", {})
		var q2 := Rect2(96, 41, 206, 17)
		var kr := clampf(pa.ac.recurso / maxf(1.0, pa.ac.recurso_max), 0.0, 1.0)
		barra(q2, kr, Color(res.get("color", "#4a8cff")))
		Ui.escribe(self, Ui.gorda, Vector2(q2.get_center().x, 54), "%d" % int(pa.ac.recurso), 13, Color(1, 1, 1, .95), 1, 3)
		estados(u, Vector2(100, 66), 25, 8)


## El resto del grupo.
class Companeros extends Pieza:
	var _t := 0.0
	var _l: Array = []

	func _ready() -> void:
		size = Vector2(230, 180)

	func _process(d: float) -> void:
		_t -= d
		if _t <= 0.0 or h.sucio_grupo and _t < .08:
			_t = .12
			h.sucio_grupo = false
			var antes := _l.size()
			_l = h.companeros()
			if antes or not _l.is_empty():
				queue_redraw()
			h._botin.position.y = position.y + maxf(176.0, 8.0 + _l.size() * 52.0)

	func _draw() -> void:
		var y := 0.0
		for g: Dictionary in _l.slice(0, 3):
			var c := Vector2(23, y + 23)
			var mal: bool = g.est in [1, 2]
			var gris: bool = g.est == 3
			draw_circle(c, 20, Color(.03, .035, .06))
			var t: Texture2D = Retrato.de(Aspecto.jugador(g.uni.ficha)) if g.uni else null
			var tin := Color(1, .45, .4) if mal else (Color(.45, .47, .55) if gris else Color.WHITE)
			if t:
				Retrato.redondo(self, t, c, 19, tin)
			else:
				Mando.redondo(self, "r_c_" + g.clase, c, 19, tin)
			Ui.dibuja(self, "aro", Rect2(c - Vector2(23, 23), Vector2(46, 46)), Color(1, .5, .45) if mal else Color.WHITE)
			Ui.escribe(self, Ui.letra, Vector2(50, y + 17), String(g.n).left(16), 15, Color("#aeb6c8") if gris else Color("#d9efff"), 0, 4)
			barra(Rect2(49, y + 22, 132, 12), g.vida, Color("#49b94a") if not gris else Color("#6b7284"), 0.0, g.uni.escudo if g.uni else 0.0, "barra_fina")
			if mal:
				Ui.escribe(self, Ui.gorda, Vector2(115, y + 33), "CAÍDO" if g.est == 1 else "MUERTO", 13, Color("#ff9a8a"), 1, 4)
			elif gris:
				Ui.escribe(self, Ui.letra, Vector2(115, y + 33), "sin conexión", 12, Color("#c0c6d6"), 1, 3)
			else:
				var m: float = g.pos.distance_to(h.partida.pos_heroe())
				if m > 32.0:
					Ui.escribe(self, Ui.letra, Vector2(186, y + 33), "%d m" % int(m), 13, Color("#a8b2c8"), 0, 3)
			y += 52


## Barras de los jefes y marcador del Coliseo.
class Jefes extends Pieza:
	var ancho := 460.0
	var mal := {}
	var _t := 0.0

	func _process(d: float) -> void:
		_t -= d
		if _t <= 0.0:
			_t = .05
			queue_redraw()
			h.sucio_jefes = false

	func alto() -> float:
		var n := 0
		for id in h.partida.jefes:
			if h.partida.jefes[id].eng:
				n += 1
		if n == 0:
			return 40.0 if not h._der.marc.is_empty() else 0.0
		return 84.0 + (mini(n, 4) - 1) * 26.0

	func _draw() -> void:
		var pa := h.partida
		var l := []
		for id in pa.jefes:
			var u: Unidad = pa.unidades.get(id)
			if u and pa.jefes[id].eng and not u.muerto:
				l.append([u, pa.jefes[id]])
		if l.is_empty():
			if not h._der.marc.is_empty():
				_marcador()
			return
		l.sort_custom(func(a: Array, b: Array) -> bool: return a[0].hpmax > b[0].hpmax)
		_uno(l[0][0], l[0][1])
		var y := 88.0
		for x in l.slice(1, 4):
			var u: Unidad = x[0]
			var w := ancho * .56
			Ui.escribe(self, Ui.letra, Vector2(-w / 2 - 8, y + 11), u.apodo(), 14, Color("#ffd9b8"), 2, 4)
			barra(Rect2(-w / 2, y, w, 13), clampf(u.hp / u.hpmax, 0, 1), Color("#c22a1c"), u.hp_vista, u.escudo, "barra_fina")
			y += 22

	func _uno(u: Unidad, j: Dictionary) -> void:
		var d: Dictionary = Datos.jefes.get(j.def, {})
		var w := ancho
		var x := -w / 2
		var c := Vector2(x + 14, 36)
		Ui.nueve(get_canvas_item(), "sombra9", Rect2(x - 6, -6, w + 24, 80), Color(1, 1, 1, .55))
		Ui.escribe(self, Ui.titular, Vector2(14, 20), String(d.get("name", u.nombre)), 20, Color("#ffdf9e"), 1, 7)
		var q := Rect2(x + 30, 27, w - 40, 26)
		Ui.nueve(get_canvas_item(), "barra", q.grow_individual(10, 1, 14, 1))
		var b := q.grow_individual(-8, -5, -8, -5)
		var k := clampf(u.hp / u.hpmax, 0.0, 1.0)
		if u.hp_vista > k + .001:
			draw_rect(Rect2(b.position, Vector2(b.size.x * u.hp_vista, b.size.y)), Color(1, .85, .55, .85))
		if k > .001:
			Ui.nueve(get_canvas_item(), "relleno", Rect2(b.position, Vector2(maxf(3, b.size.x * k), b.size.y)), Color("#c9201a"))
		if u.escudo > .003:
			draw_rect(Rect2(b.position, Vector2(b.size.x * minf(1.0, u.escudo), b.size.y * .42)), Color(.75, .93, 1, .85))
		var fs: Array = d.get("phases", [])
		for i in range(1, fs.size()):
			var fx := b.position.x + b.size.x * float(fs[i].hp)
			draw_rect(Rect2(fx - 1.5, b.position.y - 1, 3, b.size.y + 2), Color(.05, .02, .02, .9))
			draw_rect(Rect2(fx - .5, b.position.y - 1, 1, b.size.y + 2), Color(1, .85, .5, .8))
		Ui.escribe(self, Ui.gorda, Vector2(b.get_center().x, 46), "%s · %s %%" % [Datos.corto(maxf(0, u.hp)), ("%.1f" % (k * 100.0)).replace(".", ",") if k < .1 else str(int(ceil(k * 100.0)))], 15, Color.WHITE, 1, 4)
		# guardia: al vaciarse queda aturdido
		var g := Rect2(x + 44, 55, w - 66, 7)
		draw_rect(g.grow(1), Color(.02, .02, .04, .8))
		draw_rect(Rect2(g.position, Vector2(g.size.x * clampf(u.quiebre, 0, 1), g.size.y)), Color("#ffc23a"))
		draw_circle(c, 25, Color(.05, .03, .05))
		Mando.redondo(self, "r_" + String(j.def), c, 24)
		Ui.dibuja(self, "aro", Rect2(c - Vector2(28, 28), Vector2(56, 56)))
		var p := c + Vector2(17, 20)
		draw_circle(p, 12, Color(.05, .045, .07))
		draw_arc(p, 12, 0, TAU, 24, Color(.88, .42, .26), 2.0, true)
		Ui.escribe(self, Ui.gorda, p + Vector2(0, 5), str(u.nivel), 13, Color("#ffd2c0"), 1, 2)
		if int(j.nf) > 1:
			for i in int(j.nf):
				var pt := Vector2(x + w - 14 - (int(j.nf) - 1 - i) * 13, 68)
				draw_circle(pt, 4.6, Color(.03, .03, .05))
				draw_circle(pt, 3.4, Color("#ff8a3a") if i == int(j.fase) else (Color("#5a2a20") if i < int(j.fase) else Color("#8a8494")))
		estados(u, Vector2(x + 46, 65), 20, 9)

	func _marcador() -> void:
		var pa := h.partida
		var marc: Array = h._der.marc
		var l := []
		for uid in h._der.jug:
			var j: Array = h._der.jug[uid]
			var x: Unidad = pa.unidades.get(uid)
			if x and x.ficha.get("n", "") != "":
				j[0] = x.ficha.n  # el apodo de la cuenta: dos héroes pueden llamarse igual
			l.append([j[0], int(j[1]), int(j[2]), uid])
		if marc.size() == 2:
			var mio := pa.equipo if pa.equipo in [0, 1] else 0
			var yo := []
			var ri := []
			for j in l:
				(yo if j[1] == mio else ri).append(j[0])
			for s in 2:
				var a: Array = yo if s == 0 else ri
				var an := ancho / 2 - 44.0
				var q := Rect2(-44 - an if s == 0 else 44.0, 2, an, 40)
				Ui.nueve(get_canvas_item(), "titulo", q, Color(.7, .85, 1) if s == 0 else Color(1, .72, .68))
				var col := Color("#cfe8ff") if s == 0 else Color("#ffd0c8")
				var junto := " y ".join(a)
				if a.size() < 2 or Ui.gorda.get_string_size(junto, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x <= an - 34:
					encaja(Ui.gorda, Vector2(q.get_center().x, 28), junto, 16, 13, an - 34, col)
				else:  # no caben seguidos: uno encima del otro
					for i in 2:
						encaja(Ui.gorda, Vector2(q.get_center().x, 19 + i * 15), a[i], 14, 11, an - 34, col, 1, 3)
			Ui.escribe(self, Ui.negra, Vector2(0, 36), "%d – %d" % [int(marc[mio]), int(marc[1 - mio])], 32, Color("#ffe3a8"), 1, 8)
			return
		var tot := []
		for j in l:
			tot.append([j[0], int(marc[j[1]]) if j[1] < marc.size() else j[2], j[3] == pa.yo])
		tot.sort_custom(func(a: Array, b: Array) -> bool: return a[1] > b[1])
		var an := minf(124.0, ancho / maxi(1, tot.size()))
		var x := -tot.size() * an / 2
		for j in tot:
			var q := Rect2(x + 3, 2, an - 6, 38)
			Ui.nueve(get_canvas_item(), "negro", q, Color(1, .9, .6) if j[2] else Color.WHITE)
			encaja(Ui.letra, Vector2(q.position.x + 9, 27), j[0], 15, 12, an - 46, Color("#ffe3a8") if j[2] else Ui.TXT, 0, 3)
			Ui.escribe(self, Ui.gorda, Vector2(q.end.x - 9, 28), str(j[1]), 19, Color("#ffe3a8"), 2, 4)
			x += an


## Reloj o lugar bajo el radar, objetivos de la partida y misión seguida.
class Derecha extends Pieza:
	var obs := {}
	var marc: Array = []
	var meta := 0
	var jug := {}
	var sucio := true
	var _t := 0.0
	var _lin: Array = []                 ## [tipo, texto, detalle, color]
	var _q := {}
	var _cuenta := -1

	func _ready() -> void:
		size = Vector2(262, 210)
		h.mando.botones["mision"] = {"q": Rect2(), "on": false, "cb": func() -> void: Ui.abre("misiones")}

	func _process(d: float) -> void:
		_t -= d
		if _t <= 0.0 or sucio and _t < .2:
			_t = .25
			sucio = false
			_calcula()
			queue_redraw()
		# cuenta atrás en grande
		for id in obs:
			var o: Dictionary = obs[id]
			if o.sty == "cuenta" and o.fin > 0.0:
				var f := int(ceil(o.fin - h.partida.ahora_srv()))
				if f != _cuenta and f <= 5 and f > 0:
					h._cartel.cuenta(f)
					Sonido.toca("cuenta", .8, 1.0 + (5 - f) * .06)
				_cuenta = f

	func lugar() -> String:
		var pa := h.partida
		var poi: Variant = pa.mapa.get("poi")
		var p := pa.pos_heroe()
		for q in (poi if poi is Array else []):
			if q.k == "lugar" and p.distance_to(Vector2(q.x, q.y)) < float(q.get("r", 12)) + 2.0:
				return q.n
		return Datos.reg.get(pa.destino.get("ref", ""), {}).get("name", "")

	func _calcula() -> void:
		_lin.clear()
		var pa := h.partida
		_q = {}
		h.radar.meta = Vector2.INF
		if pa.destino.get("modo", "") != "region":
			h.radar.meta = Guia.sigue(pa)
			return
		var he := Sesion.heroe()
		var l := Progreso.activas(he)
		var sig: String = Config.v("sigue") if Config.v("sigue") is String else ""
		for q in l:
			if q.id == sig:
				_q = q
		if _q.is_empty() and not l.is_empty():
			_q = l[0]
			var aqui: Array = l.filter(func(q: Dictionary) -> bool: return q.reg == pa.destino.get("ref", ""))
			if not aqui.is_empty():
				_q = aqui[0]
		if not _q.is_empty():
			var g := Guia.busca(_q, he, pa)
			h.radar.meta = g

	func _draw() -> void:
		var pa := h.partida
		var ts := pa.ahora_srv()
		# placa bajo el radar
		var cx := size.x - Minimapa.R - 0.0
		var txt := ""
		var c := Color("#ffe6b8")
		if pa.destino.get("modo", "") == "region":
			txt = lugar()
		else:
			var f := 0.0
			for id in obs:
				if obs[id].fin > 0.0:
					f = obs[id].fin
			if f > 0.0:
				var s := f - ts
				txt = Datos.tiempo(maxf(0.0, s))
				if s < 30.0:
					c = Color("#ff7a5a")
			else:
				txt = Datos.tiempo(maxf(0.0, ts))
		if txt != "":
			var tm := 17 if txt.length() < 9 else 15
			var w := maxf(84.0, Ui.gorda.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, tm).x + 44)
			var q := Rect2(minf(cx - w / 2, size.x - w), -2, w, 28)
			Ui.nueve(get_canvas_item(), "placa", q)
			Ui.escribe(self, Ui.gorda, Vector2(q.get_center().x, 18), txt, tm, c, 1, 3)
		var y := 50.0
		var x1 := size.x - 2
		for id in obs:
			var o: Dictionary = obs[id]
			if o.sty == "cuenta":
				continue
			var s: String = o.txt
			var det := ""
			if o.max > 0.0:
				det = "%d/%d" % [int(o.cur), int(o.max)] if o.sty != "fosa" else "%d %%" % int(o.cur)
			elif o.cur > 0.0:
				det = str(int(o.cur))
			if o.fin > 0.0 and o.sty != "fosa":
				det += ("  " if det != "" else "") + Datos.tiempo(maxf(0, o.fin - ts))
			y = _linea(s, det, y, x1, Color("#ffe3a8"), true)
			if o.sty == "fosa" and o.max > 0.0:
				barra(Rect2(x1 - 214, y - 4, 214, 11), clampf(o.cur / o.max, 0, 1), Color("#a45cff"), 0, 0, "barra_fina")
				y += 14
		var bt: Dictionary = h.mando.botones.mision
		bt.on = false
		if not _q.is_empty():
			var y0 := y
			var he := Sesion.heroe()
			var pr: bool = _q.type == "principal"
			var listo := Progreso.estado(_q, he) == "lista"
			y = _linea(_q.name, "", y + 2, x1, Color("#ffd24a") if pr else Color("#a8d0ff"), true)
			if listo:
				y = _linea("Vuelve con " + Datos.npcs.get(_q.npc, {}).get("name", "quien te la encargó"), "", y - 2, x1, Ui.BIEN, false)
			else:
				for l in Progreso.lineas(_q, he).slice(0, 3):
					var ya: bool = l[1] >= l[2]
					y = _linea(l[0], "%s/%s" % [Datos.corto(l[1]), Datos.corto(l[2])] if l[2] > 1 else "", y - 2, x1, Color("#8f98a8") if ya else Ui.TXT, false)
			bt.q = Rect2(position + Vector2(20, y0 - 18), Vector2(size.x - 20, y - y0 + 14))
			bt.on = true

	func _linea(s: String, det: String, y: float, x1: float, c: Color, titulo: bool) -> float:
		var f: Font = Ui.gorda if titulo else Ui.letra
		var n := 16 if titulo else 15
		var w := size.x - 26.0
		if det != "":
			var dw := Ui.gorda.get_string_size(det, HORIZONTAL_ALIGNMENT_LEFT, -1, n).x
			Ui.escribe(self, Ui.gorda, Vector2(x1, y), det, n, Color("#fff2cf"), 2, 5)
			w -= dw + 10
			x1 -= dw + 10
		var ls := _parte(f, s, n, w)
		for i in ls.size():
			Ui.escribe(self, f, Vector2(x1, y), ls[i], n, c, 2, 5)
			y += n + 4
		if titulo:
			var an := f.get_string_size(ls[0], HORIZONTAL_ALIGNMENT_LEFT, -1, n).x
			Ui.dibuja(self, "marca_mision", Rect2(x1 - an - 21, y - ls.size() * (n + 4) - 13, 14, 17))
		return y + (3 if titulo else 0)

	func _parte(f: Font, s: String, n: int, w: float) -> Array:
		if f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, n).x <= w:
			return [s]
		var o := [""]
		for p in s.split(" "):
			var t: String = (o[-1] + " " + p).strip_edges()
			if f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, n).x > w and o[-1] != "":
				if o.size() == 2:
					o[-1] = o[-1] + "…"
					break
				o.append(p)
			else:
				o[-1] = t
		return o


## Fila de botones junto al radar.
class Menu extends Pieza:
	const PASO := 52.0
	const LISTA := [["inventario", "me_bolsa", "Bolsa"], ["misiones", "me_misiones", "Misiones"], ["mapa", "me_mapa", "Mapa"], ["multijugador", "me_grupo", "Grupo"], ["menu", "me_ajustes", "Menú"]]
	var sucio := true
	var guardado := 0
	var _n := {}
	var _t := 0.0

	func _ready() -> void:
		size = Vector2(PASO * LISTA.size(), 66)
		for l in LISTA:
			var id: String = l[0]
			h.mando.botones["m_" + id] = {"q": Rect2(), "on": true, "cb": func() -> void: Ui.abre(id)}

	func _process(d: float) -> void:
		_t -= d
		if _t > 0.0:
			return
		_t = .1
		if sucio:
			sucio = false
			for i in LISTA.size():
				h.mando.botones["m_" + LISTA[i][0]].q = Rect2(position + Vector2(i * PASO, 0), Vector2(PASO - 4, 60))
			var b := Sesion.bolsa()
			var nu := 0
			for it in b:
				if it.get("w", false):
					nu += 1
			_n = {"inventario": nu, "misiones": Progreso.por_cobrar(), "lleno": b.size() >= int(Datos.econ.progress.bag)}
		queue_redraw()

	func _draw() -> void:
		for i in LISTA.size():
			var l: Array = LISTA[i]
			var p := Vector2(i * PASO + 24, 24)
			var on: bool = h.mando.botones["m_" + l[0]].get("p", false)
			var r := 23.0 if not on else 21.5
			Ui.dibuja(self, "redondo_p" if on else "redondo", Rect2(p - Vector2(r, r) * 1.06, Vector2(r, r) * 2.12))
			Ui.dibuja(self, l[1], Rect2(p - Vector2(r, r) * .68, Vector2(r, r) * 1.36))
			Ui.escribe(self, Ui.letra, p + Vector2(0, 37), l[2], 13, Color("#d8d2c4"), 1, 4)
			var n: int = _n.get(l[0], 0)
			if l[0] == "inventario" and _n.get("lleno", false):
				Ui.nueve(get_canvas_item(), "aviso_n", Rect2(p.x + 6, p.y - 25, 22, 22))
				Ui.escribe(self, Ui.gorda, Vector2(p.x + 17, p.y - 8), "!", 15, Color.WHITE, 1, 0)
			elif n > 0:
				Ui.globo(self, p + Vector2(17, -15), n)
		if Red.latencia > .35 and Red.estado == Red.EN_LINEA:
			Ui.dibuja(self, "g:red", Rect2(-30, 12, 22, 22), Color("#ff9a5a"))
		elif guardado > Time.get_ticks_msec():
			var a := clampf((guardado - Time.get_ticks_msec()) / 500.0, 0, 1)
			Ui.dibuja(self, "g:pluma", Rect2(-30, 12, 22, 22), Color(.8, .9, 1, .8 * a))


## Últimas líneas de conversación y barra de experiencia.
class Tira extends Pieza:
	var nivel := 0
	var xp := 0.0
	var _l: Array = []
	var _g := 0.0
	var _gt := -9.0
	var _t := 0.0
	var _k := -1.0

	func _ready() -> void:
		size = Vector2(430, 90)
		h.mando.botones["chat"] = {"q": Rect2(), "on": true, "cb": func() -> void: Ui.abre("chat")}

	func linea(n: String, t: String, c: Color) -> void:
		if n == "" and not _l.is_empty() and _l[-1][0] == "" and _l[-1][1] == t:
			_l[-1][3] = Time.get_ticks_msec() / 1000.0
			queue_redraw()
			return
		_l.append([n, t, c, Time.get_ticks_msec() / 1000.0])
		if _l.size() > 4:
			_l.pop_front()
		queue_redraw()

	func suma(g: float) -> void:
		var t := Time.get_ticks_msec() / 1000.0
		_g = _g + g if t - _gt < 2.2 else g
		_gt = t
		queue_redraw()

	func _process(d: float) -> void:
		_t -= d
		if _t <= 0.0:
			_t = .1
			var y := size.y + 2
			h.mando.botones.chat.q = Rect2(position + Vector2(-4, 34), Vector2(44, 44)) if y > 0 else Rect2()
			queue_redraw()

	func _draw() -> void:
		var t := Time.get_ticks_msec() / 1000.0
		var y := 74.0
		Ui.dibuja(self, "redondo", Rect2(0, 38, 36, 36), Color(1, 1, 1, .8))
		Ui.dibuja(self, "g:chat", Rect2(9, 47, 18, 18), Color("#ffe3ac"))
		for i in range(_l.size() - 1, -1, -1):
			var x: Array = _l[i]
			var a := clampf((x[3] + 9.0 - t) / 1.5, 0.0, 1.0)
			if a <= 0.0:
				break
			var p := Vector2(44, y)
			if x[0] != "":
				var n: String = x[0] + ": "
				Ui.escribe(self, Ui.gorda, p, n, 15, Color(x[2], a), 0, 4)
				p.x += Ui.gorda.get_string_size(n, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
			var s: String = x[1]
			while s.length() > 4 and Ui.letra.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x > size.x - p.x:
				s = s.left(-4) + "…"
			Ui.escribe(self, Ui.letra, p, s, 15, Color(1, .98, .94, a) if x[0] != "" else Color(x[2], a), 0, 4)
			y -= 20
		if nivel > 0:
			var tope := Progreso.xp_para(nivel)
			var k := clampf(xp / tope, 0.0, 1.0) if nivel < 100 else 1.0
			_k = k if _k < 0 or k < _k else lerpf(_k, k, .35)
			var x0 := -position.x
			var an := h._raiz.size.x
			var yy := h._raiz.size.y - position.y - 5
			draw_rect(Rect2(x0, yy, an, 5), Color(.02, .02, .05, .75))
			draw_rect(Rect2(x0, yy + 1, an * _k, 3), Color("#ffb43a"))
			for i in range(1, 10):
				draw_rect(Rect2(x0 + an * i / 10.0, yy, 1, 5), Color(0, 0, 0, .6))
			var q := t - _gt
			if q < 2.2:
				Ui.escribe(self, Ui.gorda, Vector2(size.x + 8, 74), "+%s XP" % Datos.miles(_g), 16, Color(1, .82, .4, clampf((2.2 - q) * 2.0, 0, 1)), 0, 4)


## Lista de lo recogido.
class Botin extends Pieza:
	var _l: Array = []                   ## {k, ic, tin, txt, n, c, t, r}

	func _ready() -> void:
		size = Vector2(300, 160)

	func _suma(k: String, ic: String, txt: String, n: float, c: Color) -> void:
		var t := Time.get_ticks_msec() / 1000.0
		for x in _l:
			if x.k == k:
				x.n += n
				x.t = t
				return
		_l.append({"k": k, "ic": ic, "tin": Color.WHITE, "txt": txt, "n": n, "c": c, "t": t, "r": -1})

	func pon(b: Dictionary) -> void:
		if float(b.get("g", 0)) > 0:
			_suma("oro", "mo_oro", "oro", b.g, Color("#ffd45a"))
		for p in ["c", "m"]:
			var d: Variant = b.get(p)
			if d is Dictionary:
				for k in d:
					_suma(k, Ui.icono_de(k), Ui.nombre_de(k), d[k], Color("#d8e6ff") if p == "m" else Color("#ffe08a"))
		var its: Variant = b.get("i")
		if its is Array:
			for it in its:
				var a := Aspecto.icono(it.d, int(it.r), h.partida.id_clase)
				var n: String = Datos.objetos.get(it.d, {}).get("name", it.d)
				_l.append({"k": "it%d" % int(it.id), "ic": a[0], "tin": a[1], "txt": n, "n": 0.0, "c": Datos.rareza_c(it.r), "t": Time.get_ticks_msec() / 1000.0, "r": int(it.r)})
				if int(it.r) >= 4:
					h._hall.pon(it, h.partida.id_clase)
		while _l.size() > 6:
			_l.pop_front()
		queue_redraw()

	func _process(_d: float) -> void:
		if not _l.is_empty():
			var t := Time.get_ticks_msec() / 1000.0
			_l = _l.filter(func(x: Dictionary) -> bool: return t - x.t < (5.0 if x.r >= 2 else 3.2))
			queue_redraw()

	func _draw() -> void:
		var t := Time.get_ticks_msec() / 1000.0
		var y := 0.0
		for i in range(_l.size() - 1, -1, -1):
			var x: Dictionary = _l[i]
			var q: float = t - x.t
			var dura := 5.0 if x.r >= 2 else 3.2
			var a := clampf((dura - q) * 2.0, 0.0, 1.0)
			var s: String = "+%s %s" % [Datos.miles(x.n), x.txt] if x.r < 0 else x.txt
			var f: Font = Ui.letra if x.r < 0 else Ui.gorda
			var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
			Ui.nueve(get_canvas_item(), "negro", Rect2(-6, y, w + 48, 27), Color(1, 1, 1, .62 * a))
			if x.r >= 2:
				draw_rect(Rect2(-6, y + 3, 3, 21), Color(x.c, a))
			Ui.dibuja(self, x.ic, Rect2(0, y + 1, 25, 25), Color(1, 1, 1, a))
			Ui.escribe(self, f, Vector2(31, y + 19), s, 16, Color(x.c, a), 0, 4)
			y += 29


## Rótulos grandes, avisos de mecánicas, cuenta atrás y quejas («no hay maná»).
class Cartel extends Pieza:
	const EST := {"region": ["#ffe3a8", 3.4, ""], "lugar": ["#ffe3a8", 2.4, "lugar"], "mazmorra": ["#e6c8ff", 3.6, "gong"], "jefe": ["#ff9a7a", 3.0, "gong"], "fase": ["#ff8a5a", 2.6, ""], "victoria": ["#ffe08a", 3.4, "fanfarria"], "derrota": ["#ff8a7a", 3.2, "derrota"], "suceso": ["#ffc06a", 3.2, "cuerno"], "secreto": ["#c8a8ff", 3.4, "secreto"], "llave": ["#ffd24a", 3.0, "aviso"], "ola": ["#ffb07a", 2.0, "cuerno"], "piso": ["#c8a8ff", 2.4, "gong"], "aviso": ["#ffb07a", 3.0, "alerta"], "cuenta": ["#ffe3a8", 1.8, "gong"], "lucha": ["#ff9a5a", 1.5, "cuerno"], "ronda": ["#ffe3a8", 2.0, "gong"], "nivel": ["#ffe08a", 3.0, ""], "mision": ["#ffe08a", 3.0, "mision"]}
	var _cola: Array = []
	var _act := {}
	var _t := 0.0
	var _av: Array = []                  ## [texto, instante, duración]
	var _ultimo := ""
	var _ultimo_t := -99.0
	var _mec: Array = []
	var _q := ""
	var _qt := -9.0
	var _n := 0
	var _nt := -9.0
	var _vivo := false

	func _ready() -> void:
		set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	func limpia() -> void:
		_av.clear()
		_mec.clear()
		_n = 0

	func rotulo(t: String, sub: String, sty: String) -> void:
		if t == "":
			return
		if sty == "lugar":  # poco importante: no hace esperar a nada
			for x in _cola:
				if x.sty == "lugar":
					_cola.erase(x)
					break
		_cola.append({"t": t, "sub": sub, "sty": sty})
		if _cola.size() > 4:
			_cola.pop_front()

	## Grito en grande: pocos segundos, que tapa la pelea. Lo que dure la mecánica lo recuerda su renglón pequeño.
	func aviso(t: String, d: float) -> void:
		var dur := clampf(d, 1.4, 3.2)
		for x in _av:
			if x[0] == t:
				if _t - float(x[1]) > dur * .6:
					x[1] = _t - .2
				return
		if t == _ultimo and _t - _ultimo_t < 9.0:
			return
		_ultimo = t
		_ultimo_t = _t
		_av.append([t, _t, dur])
		if _av.size() > 2:
			_av.pop_front()

	func mecanica(m: Dictionary) -> void:
		if m.is_empty() or not Mecanicas.GUIA.has(m.k):
			return
		for x in _mec:
			if x.id == m.id:
				_mec.erase(x)
				break
		var yo := h.partida.yo
		var mia: bool = m.ids.has(yo) or m.uid == yo
		var s: String = Mecanicas.GUIA[m.k]
		if m.k == "bomb" and not mia:
			s = Mecanicas.GUIA.bomb_otro
		_mec.append({"id": m.id, "s": s, "mia": mia and m.k in ["bomb", "spread", "stack", "chase", "tether", "focus", "polarity", "grab"], "t0": _t, "dur": m.dur, "fin": -1.0, "ok": false})
		if _mec.size() > 4:
			_mec.pop_front()

	func fin_mecanica(id: int, ok: bool) -> void:
		for x in _mec:
			if x.id == id and x.fin < 0:
				x.fin = _t
				x.ok = ok

	func cuenta(n: int) -> void:
		_n = n
		_nt = _t

	func queja(s: String) -> void:
		_q = s
		_qt = _t

	func _exit_tree() -> void:
		Ui.avisos.offset_top = Ui.AVISOS_Y

	func _process(d: float) -> void:
		_t += d
		# los mensajes corrientes se apartan para no tapar la mecánica del jefe
		var ay := Ui.AVISOS_Y if _mec.is_empty() else maxf(Ui.AVISOS_Y, h._jefes.position.y + h._jefes.alto() + 10 + _mec.size() * 31)
		if Ui.avisos.offset_top != ay:
			Ui.avisos.offset_top = ay
		if _act.is_empty() and not _cola.is_empty() and not h.partida.carga.visible_():
			_act = _cola.pop_front()
			_act.t0 = _t
			var e: Array = EST.get(_act.sty, EST.aviso)
			if e[2] != "":
				Sonido.toca(e[2], .8)
		var vivo := not _act.is_empty() or not _av.is_empty() or not _mec.is_empty() or _t - _qt < 1.3 or _t - _nt < 1.0
		if vivo or _vivo:
			queue_redraw()
		_vivo = vivo

	func _draw() -> void:
		var c := size.x / 2
		var y := h._jefes.position.y + h._jefes.alto() + 6
		for x in _mec.duplicate():
			var q: float = _t - x.t0
			if x.fin >= 0.0 and _t - x.fin > .7 or x.dur > 0 and q > x.dur + .5 or x.dur <= 0 and q > 5.0 or x.dur > 25.0 and q > 6.0 and x.fin < 0:
				_mec.erase(x)
				continue
			var w := Ui.gorda.get_string_size(x.s, HORIZONTAL_ALIGNMENT_LEFT, -1, 17).x + 40
			var p := Rect2(c - w / 2, y, w, 27)
			var col := Color("#ffd9a0")
			if x.fin >= 0.0:
				col = Ui.BIEN if x.ok else Ui.MAL
			elif x.mia:
				col = Color("#ff8a6a").lerp(Color("#ffe0a0"), .5 + .5 * sin(_t * 9.0))
			Ui.nueve(get_canvas_item(), "negro", p, Color(1, .75, .7) if x.mia else Color.WHITE)
			Ui.escribe(self, Ui.gorda, Vector2(c, y + 19), x.s, 17, col, 1, 4)
			if x.dur > 0 and x.dur < 60 and x.fin < 0:
				var k := clampf(1.0 - q / x.dur, 0, 1)
				draw_rect(Rect2(p.position.x + 8, p.end.y - 4, (w - 16) * k, 2.5), Color(col, .9))
			y += 31
		y = maxf(y + 34, 186)
		if Ui.avisos.get_child_count() > 0:
			y = maxf(y, Ui.avisos.offset_top + Ui.avisos.get_combined_minimum_size().y + 30)
		for x in _av.duplicate():
			var q: float = _t - x[1]
			if q > x[2]:
				_av.erase(x)
				continue
			var z := 1.0 + .35 * maxf(0.0, 1.0 - q / .14)
			var a := clampf((x[2] - q) * 3.0, 0, 1)
			var n := int(27 * z)
			while Ui.negra.get_string_size(x[0], HORIZONTAL_ALIGNMENT_LEFT, -1, n).x > size.x - 360 and n > 14:
				n -= 1
			Ui.escribe(self, Ui.negra, Vector2(c, y), x[0], n, Color(1, .42 + .22 * sin(_t * 10.0), .20, a), 1, 9)
			y += 34
		if not _act.is_empty():
			_rotulo(c)
		if _t - _qt < 1.3:
			var q := _t - _qt
			Ui.escribe(self, Ui.gorda, Vector2(c, size.y * .5 + 118 - q * 10), _q, 18, Color(1, .72, .6, clampf((1.3 - q) * 2.5, 0, 1)), 1, 5)
		var qn := _t - _nt
		if qn < 1.0 and _n > 0:
			Ui.escribe(self, Ui.logo, Vector2(c, size.y * .47), str(_n), int(150 - 40 * minf(1.0, qn * 4)), Color(1, .86, .5, clampf((1.0 - qn) * 3.0, 0, 1)), 1, 16)

	func _rotulo(c: float) -> void:
		var e: Array = EST.get(_act.sty, EST.aviso)
		var q: float = _t - _act.t0
		var dura: float = e[1]
		if not _cola.is_empty():
			dura = minf(dura, 1.9)
		if q > dura:
			_act = {}
			return
		var a := clampf(q / .22, 0, 1) * clampf((dura - q) / .4, 0, 1)
		var col := Color(e[0])
		var chico: bool = _act.sty == "lugar"
		var y := size.y * (.30 if not chico else .245)
		var n := 46 if not chico else 30
		while Ui.titular.get_string_size(_act.t, HORIZONTAL_ALIGNMENT_LEFT, -1, n).x > size.x - 420 and n > 20:
			n -= 2
		var z := 1.0 + .18 * pow(1.0 - clampf(q / .25, 0, 1), 2)
		if not chico:
			banda(Vector2(c, y - (2 if _act.sub != "" else 14)), minf(size.x * .86, 1000.0), 132 if _act.sub != "" else 100, Color(.015, .015, .035, .72 * a))
			if _act.sty in ["victoria", "nivel", "secreto", "mision"]:
				var r := 190.0
				draw_set_transform(Vector2(c, y - 12), _t * .35)
				Ui.dibuja(self, "rayos", Rect2(-r, -r, r * 2, r * 2), Color(col, .30 * a))
				draw_set_transform(Vector2.ZERO)
		Ui.escribe(self, Ui.titular, Vector2(c, y), _act.t, int(n * z), Color(col, a), 1, 11 if not chico else 7)
		if not chico:
			var w := 170.0 + 90.0 * clampf(q / .5, 0, 1)
			Ui.nueve(get_canvas_item(), "divisor", Rect2(c - w, y + 11, w * 2, 8), Color(1, 1, 1, a))
			Ui.dibuja(self, "nudo", Rect2(c - 17, y + 8, 34, 14), Color(1, 1, 1, a))
		if _act.sub != "":
			var m := 21 if not chico else 16
			while Ui.cursiva.get_string_size(_act.sub, HORIZONTAL_ALIGNMENT_LEFT, -1, m).x > size.x - 300 and m > 12:
				m -= 1
			Ui.escribe(self, Ui.cursiva, Vector2(c, y + (42 if not chico else 22)), _act.sub, m, Color(.93, .93, 1, a), 1, 6)


## Elección de un don entre tres (arenas y Fosa).
class Dones extends Pieza:
	var _l: Array = []
	var _fin := 0.0
	var _tot := 1.0
	var _t := 0.0

	func _ready() -> void:
		set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		visible = false

	func pon(l: Array, seg: float) -> void:
		for i in 3:
			h.mando.botones.erase("don%d" % i)
		_l = l
		visible = not l.is_empty()
		if not visible:
			return
		_t = 0.0
		_tot = maxf(.1, seg)
		_fin = seg
		Sonido.toca("don")
		for i in l.size():
			h.mando.botones["don%d" % i] = {"q": _caja(i), "on": true, "cb": func() -> void:
				h.partida.ordena({"k": "don", "a": i})
				Sonido.toca("don_ok")
				pon([], 0)}

	func _caja(i: int) -> Rect2:
		var w := 226.0
		var x := size.x / 2 + (i - (_l.size() - 1) / 2.0) * (w + 18) - w / 2
		return Rect2(x, size.y * .5 - 142, w, 236)

	func _process(d: float) -> void:
		if visible:
			_t += d
			_fin -= d
			if _fin <= 0.0:
				pon([], 0)
			queue_redraw()

	func _draw() -> void:
		if _l.is_empty():
			return
		var a := clampf(_t / .2, 0, 1)
		draw_rect(Rect2(0, size.y * .5 - 214, size.x, 358), Color(.01, .012, .03, .62 * a))
		Ui.escribe(self, Ui.titular, Vector2(size.x / 2, size.y * .5 - 172), "Elige un don", 30, Color("#ffe3a8", a), 1, 9)
		for i in _l.size():
			var x: Array = _l[i]
			var q := _caja(i)
			var on: bool = h.mando.botones.get("don%d" % i, {}).get("p", false)
			q.position.y += (1.0 - a) * 26.0 + (3.0 if on else 0.0)
			var c := Color(x[3]) if String(x[3]).begins_with("#") else Ui.ORO
			Ui.nueve(get_canvas_item(), "sombra9", q.grow(13), Color(c, .55 * a))
			Ui.nueve(get_canvas_item(), "panel", q, Color(1, 1, 1, a))
			var p := Vector2(q.get_center().x, q.position.y + 64)
			Ui.dibuja(self, "brillo", Rect2(p - Vector2(58, 58), Vector2(116, 116)), Color(c, .8 * a))
			draw_circle(p, 33, Color(c.darkened(.72), a))
			var ic := "g:" + String({"dn_manos": "mano", "dn_halcon": "ojo", "dn_brutal": "espadas", "dn_mente": "ciclo", "dn_viento": "hoja", "dn_sed": "corazon", "dn_quiebra": "martillo", "dn_caudal": "moneda", "dn_espinas": "escudo", "dn_vasto": "diana", "dn_elite": "corona", "dn_frasco": "pocion", "dn_fenix": "reanimar"}.get(x[0], "estrella"))
			Ui.dibuja(self, ic, Rect2(p - Vector2(21, 21), Vector2(42, 42)), Color(c.lightened(.55), a))
			Ui.dibuja(self, "aro", Rect2(p - Vector2(39, 39), Vector2(78, 78)), Color(1, 1, 1, a))
			Ui.escribe(self, Ui.gorda, Vector2(p.x, q.position.y + 130), x[1], 20, Color(c.lightened(.4), a), 1, 5)
			draw_multiline_string(Ui.letra, Vector2(q.position.x + 14, q.position.y + 156), x[2], HORIZONTAL_ALIGNMENT_CENTER, q.size.x - 28, 16, 4, Color(.92, .93, 1, a))
		var w := 420.0
		barra(Rect2(size.x / 2 - w / 2, size.y * .5 + 112, w, 12), clampf(_fin / _tot, 0, 1), Color("#ffb43a"), 0, 0, "barra_fina")


## El héroe ha caído.
class Caido extends Pieza:
	var reanima := 0
	var _seg := 0.0
	var _t := 0.0
	var _por := ""
	var _muerte := false

	func _ready() -> void:
		set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		visible = false

	func pon(seg: float, n: int, por: Unidad, muerte: bool) -> void:
		visible = true
		_seg = seg
		reanima = n
		_t = 0.0
		_por = ""
		if por and por != h.partida.u_yo:
			if por.tipo == Unidad.JUGADOR:
				_por = "de " + por.apodo()
			elif Datos.jefes.has(por.def):
				_por = Datos.con("de", Datos.jefes[por.def])
			else:
				_por = ("de una " if por.datos.get("fem", false) else "de un ") + por.nombre
		_muerte = muerte

	func _process(d: float) -> void:
		if not visible:
			return
		_t += d
		queue_redraw()
		var puede: bool = not _muerte and _t > 1.2 and (reanima > 0 or h.partida.destino.get("modo", "") == "region")
		if puede and not h.partida.acabada:
			h.mando.botones["levanta"] = h.mando.botones.get("levanta", {"on": true, "cb": func() -> void: h.partida.ac.pide(8, null, 0.0)})
			h.mando.botones.levanta.q = Rect2(size.x / 2 - 150, size.y * .62, 300, 58)
		else:
			h.mando.botones.erase("levanta")

	func _draw() -> void:
		var a := clampf(_t / .5, 0, 1)
		var c := size.x / 2
		banda(Vector2(c, size.y * .5 - 34), size.x * 1.15, 250, Color(.06, 0, 0, .74 * a))
		Ui.escribe(self, Ui.titular, Vector2(c, size.y * .5 - 62), "Has caído" if not _muerte else "Has muerto", 46, Color(1, .42, .34, a), 1, 11)
		if _por != "":
			Ui.escribe(self, Ui.cursiva, Vector2(c, size.y * .5 - 32), "a manos " + _por, 19, Color(1, .86, .8, a), 1, 5)
		var reg: bool = h.partida.destino.get("modo", "") == "region"
		var falta := maxf(0.0, _seg - _t)
		var s := ""
		if _muerte:
			s = "Volverás al combate enseguida" if h.partida.sin_pociones else "Espera a que tu grupo termine el combate"
		elif reg:
			s = "Un aliado puede reanimarte"
		elif reanima > 0:
			s = "Un aliado puede reanimarte · te levantarás en %d s" % int(ceil(falta))
		else:
			s = "Solo un aliado puede reanimarte · %d s" % int(ceil(falta))
		Ui.escribe(self, Ui.letra, Vector2(c, size.y * .5 + 6), s, 18, Color(.95, .93, .9, a), 1, 5)
		var b: Dictionary = h.mando.botones.get("levanta", {})
		if not b.is_empty():
			Ui.nueve(get_canvas_item(), "b_oro_p" if b.get("p", false) else "b_oro", b.q)
			Ui.escribe(self, Ui.gorda, Vector2(c, b.q.get_center().y + 7), "Volver a la hoguera" if reg else "Levantarse (quedan %d)" % reanima, 21, Color("#fff6e0"), 1, 5)
		if h.partida.observado():
			Ui.escribe(self, Ui.letra, Vector2(c, size.y - 120), "Observas a " + h.partida.observado().apodo(), 17, Color("#cfe8ff"), 1, 5)


## Hallazgo de un objeto legendario o mítico (los ancestrales tienen su propia escena: véase Hallazgo).
class Trofeo extends Pieza:
	var _cola: Array = []
	var _it := {}
	var _t := 0.0
	const _dura := 3.2

	func _ready() -> void:
		set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		visible = false

	func pon(it: Dictionary, clase: String) -> void:
		if int(it.r) >= 6:
			Novedades.anc[it.d] = Time.get_ticks_msec()
			Hallazgo.ancestral(it.d, 0, clase, "", true)
			h.partida.cam.sacude(1.0)
			h.partida.vibra(400)
			return
		_cola.append([it, clase])

	func _process(d: float) -> void:
		if _it.is_empty():
			if _cola.is_empty():
				return
			var x: Array = _cola.pop_front()
			_it = x[0]
			_it.ic = Aspecto.icono(_it.d, int(_it.r), x[1])
			_t = 0.0
			visible = true
			Sonido.toca("hallazgo")
		_t += d
		if _t > _dura:
			_it = {}
			visible = false
			return
		queue_redraw()

	func _draw() -> void:
		if _it.is_empty():
			return
		var r := int(_it.r)
		var col: Color = Datos.rareza_c(r)
		var a := clampf(_t / .18, 0, 1) * clampf((_dura - _t) / .5, 0, 1)
		var c := Vector2(size.x / 2, size.y * .30)
		var e := 1.0 + .5 * pow(1.0 - clampf(_t / .32, 0, 1), 3)
		var R := 128.0 * (.9 + .1 * sin(_t * 3.0))
		draw_set_transform(c, _t * .5)
		Ui.dibuja(self, "rayos", Rect2(-R, -R, R * 2, R * 2), Color(col, .75 * a))
		draw_set_transform(c, -_t * .33)
		Ui.dibuja(self, "rayos", Rect2(-R * .8, -R * .8, R * 1.6, R * 1.6), Color(col.lightened(.4), .5 * a))
		draw_set_transform(Vector2.ZERO)
		Ui.dibuja(self, "brillo", Rect2(c - Vector2(R, R) * .8, Vector2(R, R) * 1.6), Color(col, .8 * a))
		var l := 92.0 * e
		var ti: Color = _it.ic[1]
		Ui.dibuja(self, _it.ic[0], Rect2(c - Vector2(l, l) / 2, Vector2(l, l)), Color(1, 1, 1, a).lerp(Color(ti.r, ti.g, ti.b, a), ti.a * .5))
		var y := c.y + 76.0
		var d: Dictionary = Datos.objetos.get(_it.d, {})
		Ui.escribe(self, Ui.titular, Vector2(c.x, y), d.get("name", ""), 28, Color(col.lightened(.25), a), 1, 9)
		Ui.escribe(self, Ui.gorda, Vector2(c.x, y + 24), "RAREZA " + Datos.rareza_n(r).to_upper(), 16, Color(1, .95, .85, a), 1, 5)


## Se ha perdido la conexión.
class Corte extends Pieza:
	func _ready() -> void:
		set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		visible = false

	func _process(_d: float) -> void:
		if visible:
			queue_redraw()

	func _draw() -> void:
		var c := size / 2
		draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, .45))
		Ui.nueve(get_canvas_item(), "negro", Rect2(c - Vector2(230, 62), Vector2(460, 124)))
		var t := Time.get_ticks_msec() / 1000.0
		for i in 12:
			var a := i / 12.0 * TAU + floorf(t * 12.0) / 12.0 * TAU
			draw_line(c + Vector2(-178, 0) + Vector2.from_angle(a) * 13, c + Vector2(-178, 0) + Vector2.from_angle(a) * 24, Color(1, .72, .3, float(i) / 12.0), 3.0, true)
		Ui.escribe(self, Ui.gorda, c + Vector2(-140, -8), "Recuperando la conexión…", 22, Color("#ffe3a8"), 0, 4)
		Ui.escribe(self, Ui.letra, c + Vector2(-140, 20), "Tu sitio en la partida está guardado", 17, Ui.TXT, 0, 3)
