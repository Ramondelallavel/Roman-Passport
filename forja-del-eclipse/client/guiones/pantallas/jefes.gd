extends Pantalla
## Todos los jefes que se pueden desafiar: el mundial (con su cuenta atrás), los de región, los de evento y los secretos.

const VER := [["mundial", "Mundiales", "g:mundo"], ["region", "De región", "g:craneo"], ["evento", "De evento", "g:calendario"], ["secreto", "Secretos", "g:secreto"]]

var _ver := "mundial"
var _tabs: HBoxContainer
var _t := 0.0
var _reloj: Label
var _mun: Dictionary = {}


func monta() -> void:
	titulo = "Jefes"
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
	await Destinos.pide()
	var x := await Red.llama("mundo")
	if x.ok and x.r is Dictionary:
		Sesion.E.mundo = x.r
	if is_inside_tree():
		_pinta()


func refresca(q: Dictionary) -> void:
	if q.is_empty() or q.has("mundo") or q.has("doc"):
		_pinta()


func _process(d: float) -> void:
	_t += d
	if _t > .5 and is_visible_in_tree():
		_t = 0.0
		if is_instance_valid(_reloj):
			_reloj.text = _cuenta()
			if Sesion.ahora() > (float(_mun.fin) if _mun.act else float(_mun.ini)) + 2:
				_mun = {}
				abre({})


func _cuenta() -> String:
	if _mun.is_empty():
		return ""
	if _mun.act:
		return "Se marcha en %s" % Datos.tiempo(float(_mun.fin) - Sesion.ahora())
	return "Llega en %s" % Datos.tiempo(float(_mun.ini) - Sesion.ahora())


func _pinta() -> void:
	Pantalla.vacia(cuerpo)
	_reloj = null
	match _ver:
		"mundial":
			_mundial()
		"region":
			_galeria(Datos.regiones.map(func(r: Dictionary) -> String: return r.boss), "Cada región tiene un señor. Vencerlo abre el camino a la siguiente.")
		"evento":
			_galeria(_de("evento"), "Solo aparecen mientras dura su evento.")
		"secreto":
			_galeria(_de("secreto"), "No están en ningún mapa: hay que encontrar el camino hasta ellos. Vuelven cada semana.")


func _de(k: String) -> Array:
	var o := []
	for j: Dictionary in Datos.jefes.values():
		if j.kind == k:
			o.append(j.id)
	return o


# ───────────────────────── jefe mundial ─────────────────────────
func _mundial() -> void:
	var m: Variant = Sesion.E.get("mundo", {}).get("mun")
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	var c := Ui.col(6)
	var p := Ui.panel("", c)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(p)
	if not m is Dictionary:
		c.add_child(Ui.t("Ningún jefe mundial a la vista", 20, Ui.SUAVE, null, 1))
	else:
		_mun = m
		var b: Dictionary = Datos.jefes[m.boss]
		var v := Vitrina.new()
		v.size_flags_vertical = Control.SIZE_EXPAND_FILL
		v.criatura("jefe/" + String(b.model).trim_prefix("j_"), 2.0)
		v.alto = 2.3
		v.giro = .45
		v.luz = Color("#ff5a3a") if m.act else Color("#6a78b0")
		c.add_child(v)
		c.add_child(Ui.t(b.name, 26, Ui.ORO, Ui.titular, 1))
		c.add_child(Ui.t("%s · %s" % [b.title, Datos.reg[m.reg].name], 16, Ui.SUAVE, null, 1))
		_reloj = Ui.t(_cuenta(), 21, Ui.BIEN if m.act else Ui.TXT, Ui.gorda, 1)
		c.add_child(_reloj)
		var pa := Ui.parrafo(b.guide, 16, Ui.TXT)
		pa.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		c.add_child(pa)
		var no := Destinos.por(m.boss)
		if m.act:
			var x := Ui.b("¡Al combate!" if no == "" else no, "oro", func() -> void: Viaje.a({"modo": "mundial", "ref": m.boss, "dif": 0}), 22, "g:espadas")
			x.custom_minimum_size.y = 64
			x.disabled = no != ""
			c.add_child(x)
	var d := Ui.col(7)
	var q := Ui.panel("", d)
	q.custom_minimum_size.x = 500
	f.add_child(q)
	d.add_child(Ui.t("Los ocho titanes", 20, Ui.ORO, Ui.titular))
	d.add_child(Ui.parrafo("Cada tres horas uno de ellos pisa Ardehm durante media hora. Hasta doce Forjados pueden plantarle cara a la vez; el botín se recoge una vez por aparición.", 15, Ui.SUAVE))
	var l := Ui.col(6)
	for r: Dictionary in Datos.regiones:
		l.add_child(_fila(r.world, "%s · nivel %d" % [r.name, int(r.lvl[1])], m is Dictionary and m.boss == r.world))
	d.add_child(Ui.desliza(l))


## Veces que se ha vencido a un jefe.
static func bajas(id: String) -> int:
	var b: Variant = Sesion.doc("bes")
	return int(b.get(id, 0)) if b is Dictionary else 0


func _fila(id: String, sub: String, on: bool) -> Control:
	var b: Dictionary = Datos.jefes[id]
	var f := Ui.fil(10)
	var n := bajas(id)
	var c := Cara.de("r_" + id, 48, Color("#ff7a4a") if on else Color("#c9a45c"))
	f.add_child(c)
	var t := Ui.col(-3)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.add_child(Ui.t(b.name, 18, Ui.TXT, Ui.gorda))
	t.add_child(Ui.t(sub, 14, Ui.SUAVE))
	f.add_child(t)
	if n > 0:
		f.add_child(Ui.ico("g:calavera", 20, Color("#ffd98a")))
		f.add_child(Ui.t("×%d" % n, 17, Ui.ORO, Ui.gorda))
	var x := Button.new()
	x.theme_type_variation = "Fila"
	x.focus_mode = Control.FOCUS_NONE
	x.mouse_filter = Control.MOUSE_FILTER_PASS
	x.toggle_mode = on
	x.button_pressed = on
	x.pressed.connect(func() -> void:
		if on:
			x.set_pressed_no_signal(true)
		_cuenta_de(id))
	return Contiene.new(x, f, Vector4(8, 4, 12, 4))


## Lo que se sabe de un jefe: historia, consejo y botín.
func _cuenta_de(id: String) -> void:
	Sonido.toca("clic")
	var b: Dictionary = Datos.jefes[id]
	var d := Ui.dialogo(b.name, 640, true)
	var t := Ui.t(b.title, 16, Ui.SUAVE, Ui.cursiva, 1)
	d[1].add_child(t)
	d[1].add_child(Ui.parrafo("«%s»" % b.lore, 16, Color("#b9a988"), Ui.cursiva))
	d[1].add_child(Ui.parrafo(b.guide, 17))
	var li := []
	for u: Dictionary in Datos.bruto.objetos.uniques:
		if u.src == "boss:" + id:
			li.append(Rejilla.de_def(u.id, int(u.rar), Sesion.heroe().get("cls", "")))
	if not li.is_empty():
		d[1].add_child(Ui.t("Lo que guarda", 18, Ui.ORO, Ui.titular))
		d[1].add_child(Premio.fila(li, 62, 8))
	Fichas._cierra(d)


# ───────────────────────── galería ─────────────────────────
func _galeria(l: Array, txt: String) -> void:
	var c := Ui.col(8)
	cuerpo.add_child(Ui.panel("", c))
	c.add_child(Ui.parrafo(txt, 16, Ui.SUAVE))
	var m := Ui.malla(4, 10, 10)
	for id: String in l:
		var x := Carta.new(id)
		x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		x.pressed.connect(func() -> void:
			Sonido.toca("clic")
			if x.oculto:
				Ui.aviso("Todavía no has dado con su rastro. Los secretos de las regiones llevan hasta aquí", "secreto")
			else:
				Ui.abre("desafio", {"tipo": "jefe", "id": id}))
		m.add_child(x)
	c.add_child(Ui.desliza(m))


## Retrato grande de un jefe con su estado.
class Carta extends BaseButton:
	var id := ""
	var oculto := false

	func _init(i: String) -> void:
		id = i
		custom_minimum_size = Vector2(250, 262)
		focus_mode = Control.FOCUS_NONE
		mouse_filter = Control.MOUSE_FILTER_PASS
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		oculto = Datos.jefes[i].kind == "secreto" and not Destinos.abierto(i) and bajas_de(i) == 0
		if not oculto:
			var ab := Destinos.abierto(id)
			var c := Cara.de("r_" + id, 156, Color("#d9a95a") if ab else Color("#5a5f70"))
			c.apagada = not ab
			c.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
			c.position = Vector2(-78, 14)
			add_child(c)

	static func bajas_de(i: String) -> int:
		var b: Variant = Sesion.doc("bes")
		return int(b.get(i, 0)) if b is Dictionary else 0

	func _draw() -> void:
		var b: Dictionary = Datos.jefes[id]
		var ab := Destinos.abierto(id)
		Ui.nueve(get_canvas_item(), "fila_on" if button_pressed else "fila", Rect2(Vector2.ZERO, size))
		var c := Vector2(size.x / 2, 92)
		Ui.dibuja(self, "brillo", Rect2(c - Vector2(120, 120), Vector2(240, 240)), Color(1, .5, .25, .34 if ab else .08))
		if oculto:
			draw_circle(c, 74, Color(.02, .02, .05))
			Ui.dibuja(self, "g:ojo", Rect2(c - Vector2(34, 34), Vector2(68, 68)), Color(.5, .42, .7, .8))
			draw_arc(c, 74, 0, TAU, 72, Color("#5a5f70"), 4, true)
		var n: String = "¿?" if oculto else b.name
		var tam := 19
		while tam > 13 and Ui.titular.get_string_size(n, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x > size.x - 20:
			tam -= 1
		Ui.escribe(self, Ui.titular, Vector2(c.x, 198), n, tam, Color("#ffe6b0") if ab else Color("#9aa0b0"), 1, 4)
		var s: String = "Camino por descubrir" if oculto else "Desafiar" if ab else Destinos.por(id)
		var y := 219.0
		for t in _parte(s, size.x - 24, 14):
			Ui.escribe(self, Ui.letra, Vector2(c.x, y), t, 14, Ui.BIEN if ab else Ui.SUAVE, 1, 3)
			y += 17
		var v := bajas_de(id)
		if v > 0:
			var s2 := str(v)
			var w := Ui.gorda.get_string_size(s2, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
			Ui.dibuja(self, "g:calavera", Rect2(size.x - 38 - w, 12, 20, 20), Color("#ffd98a"))
			Ui.escribe(self, Ui.gorda, Vector2(size.x - 14, 28), s2, 16, Ui.ORO, 2, 4)

	static func _parte(s: String, w: float, tam: int) -> Array:
		var o := []
		var a := ""
		for p in s.split(" "):
			var b := p if a == "" else a + " " + p
			if Ui.letra.get_string_size(b, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x > w and a != "":
				o.append(a)
				a = p
			else:
				a = b
		if a != "":
			o.append(a)
		return o.slice(0, 2)
