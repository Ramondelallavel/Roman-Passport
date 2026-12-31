class_name Rotulos
extends Control
## Todo lo que se escribe sobre el mundo: nombres, vidas, estados, números de daño, bocadillos y marcas de misión.

const VIDA_E := Color("#e2412c")
const VIDA_A := Color("#5fd05a")
const VIDA_I := Color("#5aa9e8")

var partida: Partida
var cam: Camera3D
var numeros := true
var nombres := true
var _num: Array = []       ## números en el aire
var _boca := {}            ## unidad → {txt, fin, lin}
var _marca: Array = []     ## marcas de los compañeros
var _t := 0.0


func _init() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _ready() -> void:
	var lee := func(_k := "") -> void:
		numeros = Config.v("numeros")
		nombres = Config.v("nombres")
	Config.cambio.connect(lee)
	lee.call()


func limpia() -> void:
	_num.clear()
	_boca.clear()
	_marca.clear()


## Número o palabra que salta de un cuerpo.
func numero(p: Vector3, txt: String, c: Color, tam := 22, fuerte := false, lento := false) -> void:
	if _num.size() > 46:
		_num.pop_front()
	_num.append({"p": p + Vector3(randf_range(-.3, .3), randf_range(-.1, .25), randf_range(-.3, .3)), "t": _t, "s": txt, "c": c, "n": tam, "f": fuerte, "vx": randf_range(-26, 26), "d": 1.25 if lento else (1.0 if fuerte else .8)})


func dano(u: Unidad, v: float, fl: int, el: int, propio: bool) -> void:
	if not numeros:
		return
	var p := u.centro() + Vector3(0, minf(u.alto() * .35, 1.6), 0)
	if fl & 32:
		numero(p, "Esquivado" if u.propia else "Fallo", Color("#cfd6e6"), 18)
		return
	if fl & 64:
		numero(p, "Inmune", Color("#cfd6e6"), 18)
		return
	if v < 1.0 and fl & 16:
		numero(p, "Absorbido", Color("#9fdcff"), 17)
		return
	if v < 1.0:
		return
	var s := Datos.corto(v)
	var c := Color("#fff4dc")
	var n := 23
	if u.propia:
		c = Color("#ff5a4a")
		n = 24
	elif not propio:
		c = Color("#c9c2b4")
		n = 17
	elif el > 0:
		c = Datos.ELEM_C[el].lightened(.25)
	if fl & 128:
		n = 17
		c = c.darkened(.08)
	if fl & 2:
		n += 3
	if fl & 4:
		n -= 4
		c = c.lerp(Color("#8a90a0"), .5)
	var crit := bool(fl & 1) and not fl & 128
	if crit:
		n = int(n * 1.42)
		if not u.propia:
			c = c.lerp(Color("#ffb52e"), .75)
	if fl & 8:
		s += " bloq."
		n -= 3
	numero(p, s, c, n, crit)
	if fl & 2 and propio and randf() < .4:
		numero(p + Vector3(0, .5, 0), "¡Débil!", Color("#ffd36a"), 15)


func cura(u: Unidad, v: float) -> void:
	if numeros and v >= 1.0:
		numero(u.centro() + Vector3(0, .7, 0), "+" + Datos.corto(v), Color("#8cf08a"), 20)


func dice(uid: int, txt: String, seg := 4.5) -> void:
	if txt == "":
		_boca.erase(uid)
		return
	_boca[uid] = {"s": txt, "fin": _t + maxf(seg, 1.6 + txt.length() * .055)}


func marca(p: Vector3, nombre: String) -> void:
	_marca.append({"p": p, "n": nombre, "fin": _t + 6.0})
	if _marca.size() > 4:
		_marca.pop_front()


func _process(d: float) -> void:
	_t += d
	queue_redraw()


func _px(p: Vector3) -> Vector2:
	return cam.unproject_position(p)


func _dentro(p: Vector2, m := 60.0) -> bool:
	return p.x > -m and p.y > -m and p.x < size.x + m and p.y < size.y + m


func _draw() -> void:
	if partida == null or cam == null or not cam.is_inside_tree():
		return
	for o in partida.objetos.values():
		_objeto(o)
	for u in partida.unidades.values():
		_unidad(u)
	for m in _marca.duplicate():
		if _t > m.fin:
			_marca.erase(m)
			continue
		var p := _px(m.p + Vector3(0, .6 + absf(sin(_t * 4.0)) * .35, 0))
		p = p.clamp(Vector2(40, 90), size - Vector2(40, 60))
		Ui.dibuja(self, "g:diana", Rect2(p - Vector2(17, 34), Vector2(34, 34)), Color(1, .85, .4))
		Ui.escribe(self, Ui.gorda, p + Vector2(0, 14), m.n, 14, Ui.ORO, 1, 4)
	_numeros()
	for uid in _boca.keys():
		var b: Dictionary = _boca[uid]
		var u: Unidad = partida.unidades.get(uid)
		if _t > b.fin or u == null or not is_instance_valid(u):
			_boca.erase(uid)
			continue
		_bocadillo(u, b)


func _barra(p: Vector2, w: float, h: float, k: float, c: Color, rastro := 0.0, escudo := 0.0) -> void:
	var q := Rect2(p - Vector2(w / 2, 0), Vector2(w, h))
	draw_rect(q.grow(1.5), Color(.01, .01, .02, .82))
	if rastro > k:
		draw_rect(Rect2(q.position, Vector2(w * rastro, h)), Color(1, .88, .6, .8))
	if k > 0:
		draw_rect(Rect2(q.position, Vector2(w * k, h)), c)
		draw_rect(Rect2(q.position, Vector2(w * k, h * .38)), Color(1, 1, 1, .22))
	if escudo > 0:
		draw_rect(Rect2(q.position - Vector2(0, 2), Vector2(w * minf(1.0, escudo), 2.5)), Color(.75, .93, 1))


func _estados(u: Unidad, p: Vector2, lado: float, maximo := 6) -> void:
	var l := []
	for id in u.estados:
		if Ui.hay("es_" + id):
			l.append(id)
	if l.is_empty():
		return
	l = l.slice(0, maximo)
	var x := p.x - l.size() * (lado + 2) / 2
	for id in l:
		Ui.dibuja(self, "es_" + id, Rect2(x, p.y - lado, lado, lado))
		var n: int = u.estados[id].n
		if n > 1:
			Ui.escribe(self, Ui.gorda, Vector2(x + lado, p.y + 1), str(n), 12, Color.WHITE, 2, 3)
		x += lado + 2


func _unidad(u: Unidad) -> void:
	if not is_instance_valid(u) or not u.visible or u.muerto or u.oculto:
		return
	if u.jefe and partida.jefes.has(u.uid):
		return  # su barra está arriba
	var p := _px(u.position + Vector3(0, u.alto() + .28, 0))
	if not _dentro(p) or cam.is_position_behind(u.position):
		return
	var k := clampf(u.hp / u.hpmax, 0.0, 1.0)
	if u.propia:
		if partida.canal > 0.0:
			_barra(p - Vector2(0, 6), 84, 7, partida.canal, Color(1, .82, .35))
		_estados(u, p - Vector2(0, 10 if partida.canal > 0.0 else 0), 20)
		return
	if partida.hud.tapa(p):
		return
	var enemigo := u.enemigo_de(partida.equipo)
	if u.tipo == Unidad.JUGADOR:
		var c := VIDA_E if enemigo else VIDA_A
		_barra(p - Vector2(0, 7), 74, 6, k, c, u.hp_vista, u.escudo)
		if nombres:
			var col: Color = Color("#ffb1a6") if enemigo else Color("#bfe9ff")
			if u.ausente:
				col = Color("#8b90a0")
			Ui.escribe(self, Ui.letra, p - Vector2(0, 13), u.apodo() + (" (sin conexión)" if u.ausente else ""), 16, col, 1, 4)
			var ti: String = Datos.titulos.get(u.ficha.get("ti", ""), {}).get("name", "")
			if ti != "":
				Ui.escribe(self, Ui.cursiva, p - Vector2(0, 29), ti, 13, Color("#e8c987"), 1, 3)
		_estados(u, p - Vector2(0, 44), 16, 4)
		return
	if u.tipo == Unidad.INVOCADO:
		if k < 1.0 or enemigo:
			_barra(p - Vector2(0, 4), 40, 4, k, VIDA_E if enemigo else VIDA_I)
		return
	var fuerte := u.campeon or not u.elites.is_empty()
	if k >= 1.0 and not fuerte and u != partida.objetivo and u.estados.is_empty():
		return
	var w := clampf(34.0 + u.radio * 44.0, 44.0, 110.0)
	_barra(p - Vector2(0, 7), w, 6 if not fuerte else 7, k, VIDA_E if enemigo else VIDA_I, u.hp_vista, u.escudo)
	if fuerte and nombres:
		var c := Color("#ffd27a")
		if not u.elites.is_empty():
			c = Color(Datos.elites.get(u.elites[0], {}).get("color", "#ffd27a")).lightened(.25)
		Ui.escribe(self, Ui.gorda, p - Vector2(0, 13), u.nombre, 15, c, 1, 4)
	elif u == partida.objetivo and nombres:
		Ui.escribe(self, Ui.letra, p - Vector2(0, 13), "%s · %d" % [u.nombre, u.nivel], 14, Color("#ffd9d0"), 1, 4)
	_estados(u, p - Vector2(0, 30 if fuerte or u == partida.objetivo else 12), 17)


func _objeto(o: Objeto) -> void:
	if not o.visible or o.k in Objeto.MUDOS:
		return
	var yo := partida.pos_heroe()
	var d := Vector2(o.position.x, o.position.z).distance_to(yo)
	var mk := partida.marca_objeto(o)
	if d > 17.0 and mk == 0:
		return
	var p := _px(o.position + Vector3(0, o.sube, 0))
	if not _dentro(p):
		return
	if mk > 0 and not partida.hud.tapa(p - Vector2(0, 30)):
		var y := absf(sin(_t * 2.6)) * 5.0
		var c: Color = [Color.WHITE, Color("#ffd24a"), Color("#ffd24a"), Color("#8fb8ff")][mk]
		var s: String = ["", "!", "?", "?"][mk]
		Ui.dibuja(self, "brillo", Rect2(p - Vector2(30, 62 + y), Vector2(60, 60)), Color(c, .55))
		Ui.escribe(self, Ui.negra, p - Vector2(0, 16 + y), s, 40, c, 1, 9)
	if not o.on and not o.k in ["npc", "mazmorra", "arena", "altar", "mundial"]:
		return
	var n := o.nombre
	if n == "" or d > (12.0 if o.k in ["npc", "mazmorra", "arena", "altar", "mundial", "hoguera", "portal"] else 5.0):
		return
	if partida.hud.tapa(p):
		return
	var a := clampf((12.5 - d) / 2.0, 0.0, 1.0)
	Ui.escribe(self, Ui.gorda, p + Vector2(0, 2), n, 16, Color(1, .90, .66, a), 1, 5)
	if o.k == "npc":
		var hi: String = Datos.npcs.get(o.clave, {}).get("role", "")
		if hi != "":
			Ui.escribe(self, Ui.cursiva, p + Vector2(0, 17), partida.oficio(hi), 13, Color(.75, .82, .95, a), 1, 3)


func _numeros() -> void:
	var i := 0
	while i < _num.size():
		var m: Dictionary = _num[i]
		var k: float = (_t - m.t) / m.d
		if k >= 1.0:
			_num.remove_at(i)
			continue
		i += 1
		var p := _px(m.p)
		if not _dentro(p):
			continue
		p += Vector2(m.vx * k, -58.0 * (1.0 - pow(1.0 - k, 2.2)))
		var z := 1.0
		if k < .16:
			z = lerpf(1.9 if m.f else 1.35, 1.0, k / .16)
		var c: Color = m.c
		c.a = clampf((1.0 - k) * 2.6, 0.0, 1.0)
		var n: int = maxi(8, int(m.n * z))
		if m.f:
			Ui.escribe(self, Ui.negra, p, m.s, n, c, 1, 8)
		else:
			Ui.escribe(self, Ui.gorda, p, m.s, n, c, 1, 6)


func _bocadillo(u: Unidad, b: Dictionary) -> void:
	if u.jefe:
		_subtitulo(u, b)
		return
	var p := _px(u.position + Vector3(0, u.alto() + .4, 0))
	if not _dentro(p, 220):
		return
	var f := Ui.letra
	var w := minf(f.get_string_size(b.s, HORIZONTAL_ALIGNMENT_LEFT, -1, 17).x, 290.0)
	var t := f.get_multiline_string_size(b.s, HORIZONTAL_ALIGNMENT_CENTER, w + 1, 17)
	var q := Rect2(p.x - t.x / 2 - 12, p.y - t.y - 40, t.x + 24, t.y + 14)
	q.position.x = clampf(q.position.x, 8.0, maxf(8.0, size.x - q.size.x - 8))
	q.position.y = maxf(q.position.y, 118.0)
	var a := clampf((b.fin - _t) * 3.0, 0.0, 1.0)
	Ui.nueve(get_canvas_item(), "negro", q, Color(1, 1, 1, .92 * a))
	draw_multiline_string(f, q.position + Vector2(12, 7 + f.get_ascent(17)), b.s, HORIZONTAL_ALIGNMENT_CENTER, t.x, 17, -1, Color(1, .96, .88, a))


## Lo que dicen los jefes va abajo, donde siempre se puede leer.
func _subtitulo(u: Unidad, b: Dictionary) -> void:
	var a := clampf((b.fin - _t) * 3.0, 0.0, 1.0)
	var c := Vector2(size.x / 2 - 40, size.y - 142)
	var t := Ui.cursiva.get_multiline_string_size(b.s, HORIZONTAL_ALIGNMENT_CENTER, 460, 21)
	var q := Rect2(c.x - 230, c.y - t.y + 14, 460, t.y + 6)
	Ui.escribe(self, Ui.gorda, Vector2(c.x, q.position.y - 4), u.nombre, 14, Color(1, .72, .5, a), 1, 4)
	draw_multiline_string_outline(Ui.cursiva, q.position + Vector2(0, Ui.cursiva.get_ascent(21)), b.s, HORIZONTAL_ALIGNMENT_CENTER, 460, 21, -1, 6, Color(0, 0, 0, .85 * a))
	draw_multiline_string(Ui.cursiva, q.position + Vector2(0, Ui.cursiva.get_ascent(21)), b.s, HORIZONTAL_ALIGNMENT_CENTER, 460, 21, -1, Color(1, .95, .86, a))
