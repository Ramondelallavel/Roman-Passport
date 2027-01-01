extends CanvasLayer
## Tema, piezas, avisos, diálogos y navegación de la interfaz.

signal cambia_pila                     ## se ha abierto o cerrado una pantalla
signal atras_libre                     ## botón «atrás» sin nada abierto

const TXT := Color("#ece5d5")
const SUAVE := Color("#aab1c7")
const TENUE := Color("#77809a")
const ORO := Color("#ffcf72")
const BIEN := Color("#83e07d")
const MAL := Color("#ff6f60")
const AZUL := Color("#8fc6ff")
const LILA := Color("#c99bff")
const TIPOS := {"aviso": AZUL, "error": MAL, "bueno": BIEN, "tesoro": ORO, "secreto": LILA, "hoguera": Color("#ffa860")}

var P := {}                            ## piezas: x y ancho alto + márgenes
var _reg := {}                         ## nombre → [textura, región]
var _tex := {}                         ## nombre → AtlasTexture
var tx: Texture2D
var tx_gli: Texture2D
var fina: Font
var letra: Font
var gorda: Font
var cursiva: Font
var titular: Font
var negra: Font
var logo: Font
var tema := Theme.new()
var raiz := Control.new()
var pantallas := Control.new()
var encima := Control.new()
const AVISOS_Y := 74.0
var avisos := VBoxContainer.new()
var pila: Array[Pantalla] = []
var borde := Vector4.ZERO              ## zona no segura (muescas, esquinas): izquierda, arriba, derecha, abajo
var _dialogos: Array[Control] = []
var _ocupado := 0
var _rueda: Control
var _rueda_t := 0.0
var _teclado := 0.0


func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().quit_on_go_back = false
	_laminas()
	_tema()
	for c: Control in [raiz, pantallas, encima]:
		c.set_anchors_preset(Control.PRESET_FULL_RECT)
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	raiz.theme = tema
	add_child(raiz)
	raiz.add_child(pantallas)
	raiz.add_child(encima)
	avisos.set_anchors_preset(Control.PRESET_CENTER_TOP)
	avisos.grow_horizontal = Control.GROW_DIRECTION_BOTH
	avisos.offset_top = AVISOS_Y
	avisos.mouse_filter = Control.MOUSE_FILTER_IGNORE
	avisos.add_theme_constant_override("separation", 5)
	avisos.alignment = BoxContainer.ALIGNMENT_BEGIN
	raiz.add_child(avisos)
	_rueda = Rueda.new()
	_rueda.visible = false
	raiz.add_child(_rueda)
	get_viewport().size_changed.connect(_mide)
	Config.cambio.connect(func(k: String) -> void:
		if k == "texto":
			_tema())
	_mide()


# ───────────────────────── láminas y dibujo ─────────────────────────
func _laminas() -> void:
	P = _json("ui")
	tx = Arte.textura("res://arte/ui/ui.res")
	tx_gli = Arte.textura("res://arte/ui/glifos.res")
	for n in ["glifos", "retratos", "objetos", "iconos", "clases"]:
		var j := _json(n)
		if j.is_empty():
			continue
		var t := tx_gli if n == "glifos" else Arte.textura("res://arte/ui/%s.res" % n)
		for k in j:
			var a: Array = j[k]
			_reg[("g:" if n == "glifos" else "") + k] = [t, Rect2(a[0], a[1], a[2], a[3] if a.size() > 3 else a[2])]


func _json(n: String) -> Dictionary:
	var f := "res://arte/ui/%s.json" % n
	return JSON.parse_string(FileAccess.get_file_as_string(f)) if FileAccess.file_exists(f) else {}


func hay(n: String) -> bool:
	return _reg.has(n)


## Icono («bar_sismo», «mo_oro»…), glifo plano («g:mapa») o pieza del atlas como textura suelta.
func icono(n: String) -> Texture2D:
	if not _tex.has(n):
		var r: Array = _reg.get(n, [])
		if r.is_empty() and P.has(n):
			r = [tx, Rect2(P[n][0], P[n][1], P[n][2], P[n][3])]
		if r.is_empty():
			push_warning("ui: falta el icono " + n)
			r = _reg["g:info"]
		var a := AtlasTexture.new()
		a.atlas = r[0]
		a.region = r[1]
		_tex[n] = a
	return _tex[n]


## Dibuja un icono o pieza completa en `q`.
func dibuja(c: CanvasItem, n: String, q: Rect2, tinte := Color.WHITE) -> void:
	if _reg.has(n):
		c.draw_texture_rect_region(_reg[n][0], q, _reg[n][1], tinte)
	elif P.has(n):
		c.draw_texture_rect_region(tx, q, Rect2(P[n][0], P[n][1], P[n][2], P[n][3]), tinte)


## Marco de nueve piezas.
func nueve(ci: RID, n: String, q: Rect2, tinte := Color.WHITE, k := .5) -> void:
	var p: Array = P.get(n, [])
	if p.is_empty() or q.size.x <= 0 or q.size.y <= 0:
		return
	var t := tx.get_rid()
	if p.size() < 8:
		RenderingServer.canvas_item_add_texture_rect_region(ci, q, t, Rect2(p[0], p[1], p[2], p[3]), tinte, false, false)
		return
	var e := minf(k, minf(q.size.x / maxf(1.0, p[4] + p[6]), q.size.y / maxf(1.0, p[5] + p[7])))
	var sx := [p[0], p[0] + p[4], p[0] + p[2] - p[6], p[0] + p[2]]
	var sy := [p[1], p[1] + p[5], p[1] + p[3] - p[7], p[1] + p[3]]
	var dx := [q.position.x, q.position.x + p[4] * e, q.end.x - p[6] * e, q.end.x]
	var dy := [q.position.y, q.position.y + p[5] * e, q.end.y - p[7] * e, q.end.y]
	for i in 3:
		if dy[i + 1] - dy[i] < .01:
			continue
		for j in 3:
			if dx[j + 1] - dx[j] < .01:
				continue
			RenderingServer.canvas_item_add_texture_rect_region(ci, Rect2(dx[j], dy[i], dx[j + 1] - dx[j], dy[i + 1] - dy[i]), t, Rect2(sx[j], sy[i], sx[j + 1] - sx[j], sy[i + 1] - sy[i]), tinte, false, false)


## Rectángulo con degradado continuo entre dos colores.
func degradado(c: CanvasItem, q: Rect2, a: Color, b_: Color, horizontal := false) -> void:
	var e := q.end
	c.draw_polygon(PackedVector2Array([q.position, Vector2(e.x, q.position.y), e, Vector2(q.position.x, e.y)]), PackedColorArray([a, b_, b_, a] if horizontal else [a, a, b_, b_]))


## Texto con contorno dentro de un _draw. `al`: 0 izquierda, 1 centro, 2 derecha respecto a `p` (línea base).
func escribe(c: CanvasItem, f: Font, p: Vector2, s: String, tam: int, color: Color, al := 0, borde_ := 4, sombra := .85) -> void:
	if al != 0:
		p.x -= f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x * (.5 if al == 1 else 1.0)
	if borde_ > 0:
		c.draw_string_outline(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, borde_, Color(.02, .02, .04, sombra * color.a))
	c.draw_string(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, color)


# ───────────────────────── tema ─────────────────────────
func _fuente(n: String, tab := false) -> Font:
	var v := FontVariation.new()
	v.base_font = load("res://arte/letra/%s.woff2" % n)
	var ts := TextServerManager.get_primary_interface()
	var o := {ts.name_to_tag("lnum"): 1}
	if tab:
		o[ts.name_to_tag("tnum")] = 1
	v.opentype_features = o
	return v


func _tema() -> void:
	if fina == null:
		fina = _fuente("alegreya-sans-latin-500-normal")
		letra = _fuente("alegreya-sans-latin-700-normal")
		gorda = _fuente("alegreya-sans-latin-800-normal", true)
		cursiva = _fuente("alegreya-sans-latin-500-italic")
		titular = _fuente("cinzel-latin-700-normal")
		negra = _fuente("cinzel-latin-900-normal")
		logo = _fuente("cinzel-decorative-latin-900-normal")
	var t := tema
	t.default_font = letra
	t.default_font_size = tam(18)
	t.set_color("font_color", "Label", TXT)
	t.set_color("font_shadow_color", "Label", Color(0, 0, 0, .55))
	t.set_constant("shadow_offset_y", "Label", 1)
	t.set_constant("line_spacing", "Label", 0)
	t.set_color("default_color", "RichTextLabel", TXT)
	t.set_font("normal_font", "RichTextLabel", letra)
	t.set_font("bold_font", "RichTextLabel", gorda)
	t.set_font("italics_font", "RichTextLabel", cursiva)
	t.set_font("mono_font", "RichTextLabel", titular)
	for f in ["normal", "bold", "italics", "mono"]:
		t.set_font_size(f + "_font_size", "RichTextLabel", tam(17))
	t.set_color("font_shadow_color", "RichTextLabel", Color(0, 0, 0, .5))
	t.set_constant("shadow_offset_y", "RichTextLabel", 1)
	t.set_constant("line_separation", "RichTextLabel", 1)
	# botones
	var vacio := StyleBoxEmpty.new()
	for e in ["azul", "oro", "rojo", "verde", "gris", "morado"]:
		var n: String = "B_" + e
		t.set_type_variation(n, "Button")
		var m := Vector4(18, 9, 18, 11)
		t.set_stylebox("normal", n, Caja.de("b_" + e, m))
		t.set_stylebox("hover", n, Caja.de("b_" + e, m, Vector4.ZERO, Color(1.08, 1.08, 1.08)))
		t.set_stylebox("pressed", n, Caja.de("b_%s_p" % e, m + Vector4(0, 1, 0, -1)))
		t.set_stylebox("disabled", n, Caja.de("b_off", m))
		t.set_stylebox("focus", n, vacio)
		t.set_font("font", n, gorda)
		t.set_font_size("font_size", n, tam(19))
		t.set_color("font_color", n, Color("#fff6e0"))
		t.set_color("font_hover_color", n, Color.WHITE)
		t.set_color("font_pressed_color", n, Color("#ffe9b8"))
		t.set_color("font_disabled_color", n, Color("#8a90a2"))
		t.set_color("font_outline_color", n, Color(.03, .025, .05, .85))
		t.set_constant("outline_size", n, 5)
		t.set_constant("h_separation", n, 8)
		t.set_constant("icon_max_width", n, 26)
		t.set_color("icon_disabled_color", n, Color(1, 1, 1, .4))
	for q in [["normal", "b_gris"], ["hover", "b_gris"], ["pressed", "b_gris_p"], ["disabled", "b_off"]]:
		t.set_stylebox(q[0], "Button", Caja.de(q[1], Vector4(16, 8, 16, 10)))
	t.set_stylebox("focus", "Button", vacio)
	# pestañas: botones con estado
	t.set_type_variation("Pestana", "Button")
	for q in [["normal", "pestana"], ["hover", "pestana"], ["pressed", "pestana_on"], ["hover_pressed", "pestana_on"], ["disabled", "pestana"]]:
		t.set_stylebox(q[0], "Pestana", Caja.de(q[1], Vector4(16, 8, 16, 6)))
	t.set_stylebox("focus", "Pestana", vacio)
	t.set_font("font", "Pestana", gorda)
	t.set_font_size("font_size", "Pestana", tam(18))
	t.set_color("font_color", "Pestana", SUAVE)
	t.set_color("font_hover_color", "Pestana", TXT)
	t.set_color("font_pressed_color", "Pestana", Color("#fff3d0"))
	t.set_color("font_hover_pressed_color", "Pestana", Color("#fff3d0"))
	t.set_color("font_outline_color", "Pestana", Color(.03, .025, .05, .8))
	t.set_constant("outline_size", "Pestana", 4)
	t.set_constant("icon_max_width", "Pestana", 24)
	# botón sin fondo y botón de fila
	t.set_type_variation("Llano", "Button")
	for q in ["normal", "hover", "pressed", "focus", "disabled"]:
		t.set_stylebox(q, "Llano", vacio)
	t.set_type_variation("Fila", "Button")
	t.set_stylebox("normal", "Fila", Caja.de("fila", Vector4(12, 7, 12, 7)))
	t.set_stylebox("hover", "Fila", Caja.de("fila", Vector4(12, 7, 12, 7), Vector4.ZERO, Color(1.12, 1.12, 1.12)))
	t.set_stylebox("pressed", "Fila", Caja.de("fila_on", Vector4(12, 7, 12, 7)))
	t.set_stylebox("hover_pressed", "Fila", Caja.de("fila_on", Vector4(12, 7, 12, 7)))
	t.set_stylebox("disabled", "Fila", Caja.de("fila", Vector4(12, 7, 12, 7), Vector4.ZERO, Color(.7, .7, .75)))
	t.set_stylebox("focus", "Fila", vacio)
	# paneles
	t.set_stylebox("panel", "PanelContainer", Caja.de("panel", Vector4(12, 10, 12, 10)))
	for q in [["Ventana", "ventana", Vector4(24, 20, 24, 20), Vector4(4, 4, 4, 4)], ["PFino", "panel_fino", Vector4(10, 8, 10, 8), Vector4.ZERO], ["Hundido", "hundido", Vector4(8, 7, 8, 7), Vector4.ZERO],
			["Negro", "negro", Vector4(10, 5, 10, 5), Vector4.ZERO], ["PFila", "fila", Vector4(10, 6, 10, 6), Vector4.ZERO], ["PFilaOn", "fila_on", Vector4(10, 6, 10, 6), Vector4.ZERO], ["Placa", "placa", Vector4(26, 7, 26, 8), Vector4.ZERO], ["Titulo", "titulo", Vector4(34, 6, 34, 8), Vector4.ZERO]]:
		t.set_type_variation(q[0], "PanelContainer")
		t.set_stylebox("panel", q[0], Caja.de(q[1], q[2], q[3]))
	# campos de texto
	for q in ["LineEdit", "TextEdit"]:
		t.set_stylebox("normal", q, Caja.de("hundido", Vector4(12, 9, 12, 9)))
		t.set_stylebox("focus", q, Caja.de("ranura_borde", Vector4(12, 9, 12, 9), Vector4.ZERO, Color(1, .8, .42, .9)))
		t.set_stylebox("read_only", q, Caja.de("hundido", Vector4(12, 9, 12, 9), Vector4.ZERO, Color(.8, .8, .8)))
		t.set_color("font_color", q, TXT)
		t.set_color("font_placeholder_color", q, TENUE)
		t.set_color("caret_color", q, ORO)
		t.set_color("selection_color", q, Color(.3, .5, .9, .5))
		t.set_font("font", q, letra)
		t.set_font_size("font_size", q, tam(19))
	# barras de desplazamiento
	for q in ["VScrollBar", "HScrollBar"]:
		var a := StyleBoxFlat.new()
		a.bg_color = Color(0, 0, 0, .28)
		a.set_corner_radius_all(3)
		a.content_margin_left = 3
		a.content_margin_right = 3
		a.content_margin_top = 3
		a.content_margin_bottom = 3
		var b := StyleBoxFlat.new()
		b.bg_color = Color(.70, .52, .28, .75)
		b.set_corner_radius_all(3)
		b.content_margin_left = 3
		b.content_margin_right = 3
		b.content_margin_top = 3
		b.content_margin_bottom = 3
		t.set_stylebox("scroll", q, a)
		for g in ["grabber", "grabber_highlight", "grabber_pressed"]:
			t.set_stylebox(g, q, b)
	# deslizadores
	t.set_stylebox("slider", "HSlider", Caja.de("carril", Vector4(6, 7, 6, 7)))
	var gr := StyleBoxFlat.new()
	gr.bg_color = Color(.95, .66, .24)
	gr.set_corner_radius_all(4)
	gr.content_margin_top = 4
	gr.content_margin_bottom = 4
	gr.set_expand_margin_all(-3)
	t.set_stylebox("grabber_area", "HSlider", gr)
	t.set_stylebox("grabber_area_highlight", "HSlider", gr)
	var po := _media("pomo")
	for q in ["grabber", "grabber_highlight", "grabber_disabled"]:
		t.set_icon(q, "HSlider", po)
	# casillas
	var c0 := _media("casilla")
	var c1 := _media("casilla_on")
	for q in ["unchecked", "unchecked_disabled"]:
		t.set_icon(q, "CheckBox", c0)
	for q in ["checked", "checked_disabled"]:
		t.set_icon(q, "CheckBox", c1)
	for q in ["normal", "hover", "pressed", "hover_pressed", "focus", "disabled"]:
		t.set_stylebox(q, "CheckBox", vacio)
	t.set_font_size("font_size", "CheckBox", tam(18))
	t.set_color("font_color", "CheckBox", TXT)
	t.set_color("font_pressed_color", "CheckBox", TXT)
	t.set_color("font_hover_color", "CheckBox", TXT)
	t.set_color("font_hover_pressed_color", "CheckBox", TXT)
	t.set_constant("h_separation", "CheckBox", 8)


## Los iconos del tema se dibujan a su tamaño: hace falta una copia reducida a la mitad.
func _media(n: String) -> Texture2D:
	var p: Array = P[n]
	var im: Image = tx.get_image()
	im = im.get_region(Rect2i(int(p[0]), int(p[1]), int(p[2]), int(p[3])))
	im.clear_mipmaps()
	var t := ImageTexture.create_from_image(im)
	@warning_ignore("integer_division")
	t.set_size_override(Vector2i(int(p[2]) / 2, int(p[3]) / 2))
	return t


func tam(n: float) -> int:
	return int(round(n * float(Config.v("texto"))))


# ───────────────────────── constructores ─────────────────────────
func t(s: String, n := 18, color := TXT, f: Font = null, al := 0) -> Label:
	var l := Label.new()
	l.text = s
	l.add_theme_font_size_override("font_size", tam(n))
	if color != TXT:
		l.add_theme_color_override("font_color", color)
	if f:
		l.add_theme_font_override("font", f)
	l.horizontal_alignment = al as HorizontalAlignment
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


## Texto de varias líneas que se ajusta al ancho.
func parrafo(s: String, n := 17, color := TXT, f: Font = null) -> Label:
	var l := t(s, n, color, f)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return l


func rico(bb: String, n := 17) -> RichTextLabel:
	var r := RichTextLabel.new()
	r.bbcode_enabled = true
	r.fit_content = true
	r.scroll_active = false
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for f in ["normal", "bold", "italics", "mono"]:
		r.add_theme_font_size_override(f + "_font_size", tam(n))
	r.text = bb
	return r


func b(s: String, estilo: String, cb := Callable(), n := 19, ic := "") -> Button:
	var x := Button.new()
	x.text = s
	x.theme_type_variation = "B_" + estilo
	x.mouse_filter = Control.MOUSE_FILTER_PASS
	x.focus_mode = Control.FOCUS_NONE
	if n != 19:
		x.add_theme_font_size_override("font_size", tam(n))
	if ic != "":
		x.icon = icono(ic)
		x.expand_icon = false
	_suena(x)
	if cb.is_valid():
		x.pressed.connect(cb)
	return x


## Botón redondo con glifo.
func bi(ic: String, cb: Callable, lado := 46.0, estilo := "redondo", color := Color("#ffe3ac")) -> BotonRedondo:
	var x := BotonRedondo.new()
	x.icono = ic
	x.estilo = estilo
	x.color = color
	x.custom_minimum_size = Vector2(lado, lado)
	_suena(x)
	x.pressed.connect(cb)
	return x


func pestana(s: String, cb: Callable, grupo: ButtonGroup, on := false, ic := "") -> Button:
	var x := Button.new()
	x.text = s
	x.theme_type_variation = "Pestana"
	x.toggle_mode = true
	x.button_group = grupo
	x.button_pressed = on
	x.focus_mode = Control.FOCUS_NONE
	x.mouse_filter = Control.MOUSE_FILTER_PASS
	if ic != "":
		x.icon = icono(ic)
	_suena(x, "pestana")
	x.pressed.connect(cb)
	return x


func casilla(s: String, v: bool, cb: Callable) -> CheckBox:
	var x := CheckBox.new()
	x.text = s
	x.button_pressed = v
	x.focus_mode = Control.FOCUS_NONE
	x.mouse_filter = Control.MOUSE_FILTER_PASS
	_suena(x)
	x.toggled.connect(cb)
	return x


func campo(sug := "", maximo := 24, v := "") -> LineEdit:
	var x := LineEdit.new()
	x.placeholder_text = sug
	x.max_length = maximo
	x.text = v
	x.context_menu_enabled = false
	x.custom_minimum_size.y = 46
	x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return x


func col(sep := 8) -> VBoxContainer:
	var x := VBoxContainer.new()
	x.add_theme_constant_override("separation", sep)
	x.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return x


func fil(sep := 8) -> HBoxContainer:
	var x := HBoxContainer.new()
	x.add_theme_constant_override("separation", sep)
	x.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return x


func malla(c: int, h := 8, v := 8) -> GridContainer:
	var x := GridContainer.new()
	x.columns = c
	x.add_theme_constant_override("h_separation", h)
	x.add_theme_constant_override("v_separation", v)
	x.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return x


func panel(estilo := "", hijo: Control = null) -> PanelContainer:
	var x := PanelContainer.new()
	x.theme_type_variation = estilo
	x.mouse_filter = Control.MOUSE_FILTER_PASS
	if hijo:
		x.add_child(hijo)
	return x


func margen(hijo: Control, l := 8, a := 8, r := 8, ab := 8) -> MarginContainer:
	var x := MarginContainer.new()
	x.add_theme_constant_override("margin_left", l)
	x.add_theme_constant_override("margin_top", a)
	x.add_theme_constant_override("margin_right", r)
	x.add_theme_constant_override("margin_bottom", ab)
	x.mouse_filter = Control.MOUSE_FILTER_IGNORE
	x.add_child(hijo)
	return x


## Zona que se desplaza con el dedo; el contenido se añade a `hijo`.
func desliza(hijo: Control, horizontal := false) -> ScrollContainer:
	var x := ScrollContainer.new()
	x.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO if horizontal else ScrollContainer.SCROLL_MODE_DISABLED
	x.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED if horizontal else ScrollContainer.SCROLL_MODE_AUTO
	x.scroll_deadzone = 10
	x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	x.size_flags_vertical = Control.SIZE_EXPAND_FILL
	hijo.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	x.add_child(hijo)
	return x


func ico(n: String, lado := 32.0, color := Color.WHITE) -> TextureRect:
	var x := TextureRect.new()
	x.texture = icono(n)
	x.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	x.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	x.custom_minimum_size = Vector2(lado, lado)
	x.modulate = color
	x.mouse_filter = Control.MOUSE_FILTER_IGNORE
	x.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	return x


func hueco(w := 0.0, h := 0.0) -> Control:
	var x := Control.new()
	x.custom_minimum_size = Vector2(w, h)
	x.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if w == 0.0 and h == 0.0:
		x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		x.size_flags_vertical = Control.SIZE_EXPAND_FILL
	return x


func divisor() -> Control:
	var x := Trazo.new()
	x.custom_minimum_size.y = 14
	x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return x


## Cantidad con su icono: moneda («oro»), material o gema («g_rubi:2»).
func coste(k: String, n: Variant, tengo := -1.0, lado := 24.0) -> HBoxContainer:
	var f := fil(4)
	f.add_child(ico(icono_de(k), lado))
	var s := Datos.miles(n)
	var c := TXT
	if tengo >= 0:
		c = BIEN if tengo >= float(n) else MAL
		if not Datos.monedas.has(k):
			s = "%s/%s" % [Datos.corto(tengo), Datos.miles(n)]
	f.add_child(t(s, 17, c, gorda))
	return f


## Icono de una moneda, material o gema.
func icono_de(k: String) -> String:
	if Datos.monedas.has(k):
		return "mo_" + k
	if k.begins_with("g_"):
		return "ge_" + k.get_slice(":", 0)
	return "ma_" + k


func nombre_de(k: String) -> String:
	if Datos.monedas.has(k):
		return Datos.monedas[k].name
	if k.begins_with("g_"):
		var q := k.get_slice(":", 1)
		var g: Dictionary = Datos.gemas.get(k.get_slice(":", 0), {})
		return "%s %s" % [g.get("name", k), Datos.calidad_gema(int(q), k.get_slice(":", 0))] if k.contains(":") else String(g.get("name", k))
	return Datos.materiales.get(k, {}).get("name", k)


## Lo que se tiene de una moneda, material o gema.
func tengo(k: String) -> int:
	return Sesion.moneda(k) if Datos.monedas.has(k) else Sesion.material(k)


func _suena(x: BaseButton, s := "clic") -> void:
	x.pressed.connect(func() -> void: Sonido.toca(s))


# ───────────────────────── avisos ─────────────────────────
func aviso(s: String, tipo := "aviso", ic := "", dura := 3.2) -> void:
	if s == "":
		return
	for x in avisos.get_children():  # el mismo mensaje no se apila
		if x.get_meta("txt", "") == s:
			x.set_meta("fin", Time.get_ticks_msec() + int(dura * 1000))
			return
	while avisos.get_child_count() >= 4:
		var v := avisos.get_child(0)
		avisos.remove_child(v)
		v.queue_free()
	var f := fil(8)
	if ic != "":
		f.add_child(ico(ic, 26))
	var l := t(s, 18, TIPOS.get(tipo, AZUL).lerp(Color.WHITE, .25))
	l.custom_minimum_size.x = 0
	f.add_child(l)
	var ancho := raiz.size.x * .62
	if l.get_theme_font("font").get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, tam(18)).x > ancho:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size.x = ancho
	var p := panel("Negro", f)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	p.set_meta("txt", s)
	p.set_meta("fin", Time.get_ticks_msec() + int(dura * 1000))
	p.modulate.a = 0.0
	avisos.add_child(p)
	create_tween().tween_property(p, "modulate:a", 1.0, .15)
	if tipo == "error":
		Sonido.toca("error")
	elif tipo in ["bueno", "tesoro", "secreto"]:
		Sonido.toca("aviso")


## Espera visible mientras responde el servidor (solo aparece si tarda).
func ocupa(n: int) -> void:
	_ocupado = maxi(0, _ocupado + n)
	if _ocupado == 0:
		_rueda.visible = false
		_rueda_t = 0.0


## Espera (un segundo como mucho) a que no haya un dedo en la pantalla: si una lista se rehace mientras se pulsa
## uno de sus botones, ese toque se pierde.
func suelto() -> void:
	var tope := Time.get_ticks_msec() + 1000
	while Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) and Time.get_ticks_msec() < tope:
		await get_tree().process_frame


## Operación de cuenta con espera y aviso de error. Devuelve el resultado, o null si falla.
func opera(op: String, d: Variant = null) -> Variant:
	ocupa(1)
	var r := await Sesion.opera(op, d)
	ocupa(-1)
	await suelto()
	if not r.ok:
		aviso(r.e, "error")
		return null
	return {} if r.r == null else r.r


## Consulta con espera y aviso de error.
func llama(op: String, d: Variant = null) -> Variant:
	ocupa(1)
	var r := await Red.llama(op, d)
	ocupa(-1)
	await suelto()
	if not r.ok:
		aviso(r.e, "error")
		return null
	return {} if r.r == null else r.r


# ───────────────────────── diálogos ─────────────────────────
## Cuadro modal. Devuelve [raíz, columna]; se cierra con `quita_dialogo`.
func dialogo(titulo := "", ancho := 520.0, cierra_fuera := true) -> Array:
	var velo_ := ColorRect.new()
	velo_.color = Color(.01, .01, .03, .68)
	velo_.set_anchors_preset(Control.PRESET_FULL_RECT)
	velo_.mouse_filter = Control.MOUSE_FILTER_STOP
	var ce := CenterContainer.new()
	ce.set_anchors_preset(Control.PRESET_FULL_RECT)
	ce.mouse_filter = Control.MOUSE_FILTER_IGNORE
	velo_.add_child(ce)
	var c := col(12)
	var v := panel("Ventana", c)
	v.mouse_filter = Control.MOUSE_FILTER_STOP
	v.custom_minimum_size.x = minf(ancho, raiz.size.x - 40)
	ce.add_child(v)
	if titulo != "":
		c.add_child(t(titulo, 24, ORO, titular, 1))
		c.add_child(divisor())
	velo_.set_meta("cierra", cierra_fuera)
	velo_.gui_input.connect(func(e: InputEvent) -> void:
		if cierra_fuera and e is InputEventMouseButton and e.pressed:
			quita_dialogo(velo_))
	encima.add_child(velo_)
	_dialogos.append(velo_)
	velo_.modulate.a = 0.0
	v.pivot_offset = Vector2(ancho / 2, 120)
	v.scale = Vector2(.94, .94)
	var tw := create_tween().set_parallel()
	tw.tween_property(velo_, "modulate:a", 1.0, .12)
	tw.tween_property(v, "scale", Vector2.ONE, .16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	Sonido.toca("abre")
	cambia_pila.emit()
	return [velo_, c]


func quita_dialogo(d: Control) -> void:
	if not is_instance_valid(d) or d.get_meta("ido", false):
		return
	d.set_meta("ido", true)
	_dialogos.erase(d)
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	d.tree_exiting.emit()  # quien espere el cierre continúa ya
	var tw := create_tween()
	tw.tween_property(d, "modulate:a", 0.0, .1)
	tw.tween_callback(d.queue_free)
	cambia_pila.emit()


## Pregunta con botones; devuelve el índice elegido o −1 si se cierra.
func pregunta(titulo: String, texto: String, ops := ["Aceptar", "Cancelar"], estilos := ["oro", "gris"], extra: Control = null) -> int:
	var d := dialogo(titulo)
	var r := [-1]
	if texto != "":
		var l := rico("[center]%s[/center]" % texto, 18)
		d[1].add_child(l)
	if extra:
		d[1].add_child(extra)
	var f := fil(14)
	f.alignment = BoxContainer.ALIGNMENT_CENTER
	d[1].add_child(hueco(1, 4))
	d[1].add_child(f)
	for i in ops.size():
		var x := b(ops[i], estilos[i] if i < estilos.size() else "gris", func() -> void:
			r[0] = i
			quita_dialogo(d[0]))
		x.custom_minimum_size.x = 150
		f.add_child(x)
	await (d[0] as Control).tree_exiting
	return r[0]


## Pide un texto; devuelve null si se cancela.
func pide(titulo: String, texto: String, valor := "", maximo := 24, sugerencia := "", secreto := false) -> Variant:
	var d := dialogo(titulo)
	var r := [null]
	if texto != "":
		d[1].add_child(rico("[center]%s[/center]" % texto, 17))
	var c := campo(sugerencia, maximo, valor)
	c.secret = secreto
	d[1].add_child(c)
	var ok := func() -> void:
		r[0] = c.text.strip_edges()
		quita_dialogo(d[0])
	c.text_submitted.connect(func(_s: String) -> void: ok.call())
	var f := fil(14)
	f.alignment = BoxContainer.ALIGNMENT_CENTER
	d[1].add_child(f)
	for q in [["Aceptar", "oro", ok], ["Cancelar", "gris", func() -> void: quita_dialogo(d[0])]]:
		var x := b(q[0], q[1], q[2])
		x.custom_minimum_size.x = 150
		f.add_child(x)
	c.grab_focus.call_deferred()
	await (d[0] as Control).tree_exiting
	return r[0]


## Selector de cantidad con botones y deslizador. Devuelve 0 si se cancela.
## `detalle` recibe la cantidad y devuelve un texto o un control ya montado (un coste, por ejemplo).
func cantidad(titulo: String, maximo: int, detalle := Callable()) -> int:
	if maximo <= 1:
		return maximo
	var d := dialogo(titulo)
	var r := [0]
	var n := [1]
	var l := t("1", 30, ORO, gorda, 1)
	var det := rico("", 17)
	var otro := CenterContainer.new()
	var s := HSlider.new()
	s.min_value = 1
	s.max_value = maximo
	s.step = 1
	s.custom_minimum_size.y = 40
	var pon := func(v: float) -> void:
		n[0] = clampi(int(v), 1, maximo)
		l.text = "%s / %s" % [Datos.miles(n[0]), Datos.miles(maximo)]
		if detalle.is_valid():
			var x: Variant = detalle.call(n[0])
			det.visible = not x is Control
			otro.visible = x is Control
			if x is Control:
				Pantalla.vacia(otro)
				otro.add_child(x)
			else:
				det.text = "[center]%s[/center]" % x
	s.value_changed.connect(pon)
	d[1].add_child(l)
	var f := fil(8)
	f.add_child(b("−", "gris", func() -> void: s.value -= 1))
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	f.add_child(s)
	f.add_child(b("+", "gris", func() -> void: s.value += 1))
	f.add_child(b("Máx.", "gris", func() -> void: s.value = maximo))
	d[1].add_child(f)
	d[1].add_child(det)
	d[1].add_child(otro)
	pon.call(1.0)
	var g := fil(14)
	g.alignment = BoxContainer.ALIGNMENT_CENTER
	g.add_child(b("Aceptar", "oro", func() -> void:
		r[0] = n[0]
		quita_dialogo(d[0])))
	g.add_child(b("Cancelar", "gris", func() -> void: quita_dialogo(d[0])))
	d[1].add_child(g)
	await (d[0] as Control).tree_exiting
	return r[0]


# ───────────────────────── navegación ─────────────────────────
func abre(nombre: String, args := {}) -> Pantalla:
	if not pila.is_empty() and pila.back().nombre == nombre:
		pila.back().abre(args)
		return pila.back()
	for i in pila.size():  # volver a una ya abierta en vez de apilar dos iguales
		if pila[i].nombre == nombre:
			while pila.size() > i + 1:
				_suelta(pila.back())
			pila.back().visible = true
			pila.back().abre(args)
			cambia_pila.emit()
			return pila.back()
	var p: Pantalla = (load("res://guiones/pantallas/%s.gd" % nombre) as GDScript).new()
	p.nombre = nombre
	if not pila.is_empty():
		pila.back().visible = false
	pila.append(p)
	pantallas.add_child(p)
	p.monta()
	p.abre(args)
	p.modulate.a = 0.0
	create_tween().tween_property(p, "modulate:a", 1.0, .14)
	Sonido.toca("abre")
	cambia_pila.emit()
	return p


func _suelta(p: Pantalla) -> void:
	pila.erase(p)
	p.al_cerrar()
	p.queue_free()


func cierra(p: Pantalla = null) -> void:
	if pila.is_empty():
		return
	if p == null:
		p = pila.back()
	if not pila.has(p):
		return
	_suelta(p)
	if not pila.is_empty():
		pila.back().visible = true
		pila.back().refresca({})
	Sonido.toca("cierra")
	cambia_pila.emit()


func cierra_todo() -> void:
	for d in _dialogos.duplicate():
		quita_dialogo(d)
	while not pila.is_empty():
		_suelta(pila.back())
	cambia_pila.emit()


## ¿Hay algo encima del juego?
func tapado() -> bool:
	return not pila.is_empty() or not _dialogos.is_empty()


func atras() -> void:
	if not _dialogos.is_empty():
		var d: Control = _dialogos.back()
		if d.get_meta("cierra", true):
			quita_dialogo(d)
		return
	if not pila.is_empty():
		if not pila.back().vuelve():
			cierra()
		return
	atras_libre.emit()


func _notification(que: int) -> void:
	if que == NOTIFICATION_WM_GO_BACK_REQUEST:
		atras()


func _unhandled_key_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel"):
		atras()


func _mide() -> void:
	var v := Vector2(DisplayServer.window_get_size())
	if v.x < 1 or v.y < 1:
		return
	if OS.has_feature("mobile"):
		var k := raiz.get_viewport_rect().size / v
		var s := DisplayServer.get_display_safe_area()
		borde = Vector4(maxf(0, s.position.x * k.x), maxf(0, s.position.y * k.y), maxf(0, (v.x - s.end.x) * k.x), maxf(0, (v.y - s.end.y) * k.y))
	for p in pila:
		p.ajusta()
	cambia_pila.emit()


func _process(d: float) -> void:
	var t_ := Time.get_ticks_msec()
	for x in avisos.get_children():
		var f: int = x.get_meta("fin", 0)
		if t_ > f:
			x.modulate.a -= d * 4.0
			if x.modulate.a <= 0.0:
				x.queue_free()
	if _ocupado > 0:
		_rueda_t += d
		_rueda.visible = _rueda_t > .35
	# sube la interfaz para que el teclado no tape el campo
	var h := 0.0
	if DisplayServer.has_feature(DisplayServer.FEATURE_VIRTUAL_KEYBOARD):
		var alto := float(DisplayServer.virtual_keyboard_get_height())
		var c := raiz.get_viewport().gui_get_focus_owner()
		if alto > 0 and c:
			alto *= raiz.size.y / maxf(1.0, DisplayServer.window_get_size().y)
			h = clampf(c.get_global_rect().end.y + _teclado + 14 - (raiz.size.y - alto), 0.0, alto)
	if absf(h - _teclado) > .5:
		_teclado = lerpf(_teclado, h, minf(1.0, d * 14))
		raiz.position.y = -_teclado
	elif _teclado != h:
		_teclado = h
		raiz.position.y = -h


# ───────────────────────── piezas pequeñas ─────────────────────────
class BotonRedondo extends BaseButton:
	var icono := ""
	var estilo := "redondo"
	var color := Color.WHITE
	var espejo := false                 ## dibuja el icono mirando al otro lado
	var aviso := 0:                     ## contador rojo
		set(v):
			aviso = v
			queue_redraw()

	func _init() -> void:
		focus_mode = Control.FOCUS_NONE
		mouse_filter = Control.MOUSE_FILTER_PASS
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _draw() -> void:
		var q := Rect2(Vector2.ZERO, size)
		var p := button_pressed or is_pressed()
		Ui.dibuja(self, estilo + ("_p" if p else ""), q.grow(size.x * .05))
		var l := size.x * .56
		var r := Rect2((size - Vector2(l, l)) / 2 + Vector2(0, 1 if p else 0), Vector2(l, l))
		if espejo:
			draw_set_transform(Vector2(size.x, 0), 0, Vector2(-1, 1))
		if icono.begins_with("g:"):
			Ui.dibuja(self, icono, Rect2(r.position + Vector2(0, 1.5), r.size), Color(0, 0, 0, .7))
		Ui.dibuja(self, icono, r, color if not disabled else Color(.5, .5, .55))
		if espejo:
			draw_set_transform(Vector2.ZERO)
		if aviso > 0:
			Ui.globo(self, Vector2(size.x - 7, 7), aviso)


class Trazo extends Control:
	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		Ui.nueve(get_canvas_item(), "divisor", Rect2(0, size.y / 2 - 4, size.x, 8))
		Ui.dibuja(self, "nudo", Rect2(size.x / 2 - 17, size.y / 2 - 7, 34, 14))


class Rueda extends Control:
	func _init() -> void:
		set_anchors_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_STOP

	func _process(_d: float) -> void:
		if visible:
			queue_redraw()

	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, .35))
		var c := size / 2
		var t0 := Time.get_ticks_msec() / 1000.0
		Ui.dibuja(self, "brillo", Rect2(c - Vector2(60, 60), Vector2(120, 120)), Color(1, .55, .15, .5))
		draw_circle(c, 21, Color(.02, .02, .04))
		for i in 28:
			var a := i / 28.0 * TAU + t0 * 3.0
			var k := float(i) / 28.0
			draw_line(c + Vector2.from_angle(a) * 24, c + Vector2.from_angle(a) * (28 + k * 9), Color(1, .72, .3, k), 2.5, true)


## Globo rojo de contador.
func globo(c: CanvasItem, p: Vector2, n: int) -> void:
	var s := "9+" if n > 9 else str(n)
	var w := 20.0 if s.length() < 2 else 26.0
	nueve(c.get_canvas_item(), "aviso_n", Rect2(p.x - w / 2 - 1, p.y - 11, w + 2, 22))
	escribe(c, gorda, Vector2(p.x, p.y + 5), s, 14, Color.WHITE, 1, 0)
