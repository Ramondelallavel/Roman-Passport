class_name Taller
extends VBoxContainer
## Banco de trabajo del héroe: mejora, refundición, gemas, fusión, transmutación, recetas y Ritual de Forja Ancestral.
## Con `encanta` es la mesa de encantamientos. Todo lo decide el servidor: aquí solo se pide y se enseña.

const OPS := [["mejorar", "Mejorar", "g:subir"], ["refundir", "Refundir", "g:ciclo"], ["gemas", "Gemas", "g:gema"], ["fusion", "Fusión", "g:mas"],
	["recetas", "Recetas", "g:libro"], ["transmutar", "Transmutar", "g:portal"], ["ritual", "Ritual", "g:eclipse"]]
const ROMANO := ["", "I", "II", "III", "IV", "V"]
const DE_ITEM := ["mejorar", "refundir", "gemas", "ritual", "encantar"]

var _encanta := false
var _op := "mejorar"
var _it := 0
var _info := {}
var _pide := 0                     ## número de la última consulta: las respuestas viejas se descartan
var _tabs: HBoxContainer
var _izq := MarginContainer.new()
var _der := VBoxContainer.new()
var _rej: Rejilla
var _fx := Destello.new()
var _espera := false
var _sucio := false
# estado de cada oficio
var _carbon := 0
var _af := 0
var _hu := -1
var _gem := ""
var _fus: Array = []
var _fi := {}
var _aseg := false
var _mat := ""
var _rec := ""
var _enc := ""


func _init(encanta := false) -> void:
	_encanta = encanta
	if encanta:
		_op = "encantar"
	add_theme_constant_override("separation", 8)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	if not _encanta:
		_tabs = Ui.fil(3)
		var g := ButtonGroup.new()
		for q in OPS:
			var b := Ui.pestana(q[1], func() -> void: pon_op(q[0]), g, _op == q[0], q[2])
			b.set_meta("clave", q[0])
			b.add_theme_font_size_override("font_size", Ui.tam(16))
			b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			_tabs.add_child(b)
		add_child(_tabs)
	var f := Ui.fil(12)
	f.size_flags_vertical = Control.SIZE_EXPAND_FILL
	add_child(f)
	var a := Ui.panel("Hundido", _izq)
	a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(a)
	_der.add_theme_constant_override("separation", 8)
	var d := Ui.panel("", _der)
	d.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	d.size_flags_stretch_ratio = 1.32
	f.add_child(d)
	_fx.set_anchors_preset(Control.PRESET_FULL_RECT)
	var capa := Control.new()
	capa.mouse_filter = Control.MOUSE_FILTER_IGNORE
	capa.add_child(_fx)
	d.add_child(capa)
	_todo()


func pon_op(op: String, it := 0) -> void:
	if op == "encanta":
		op = "encantar"
	if op == "ritual" and it == 0:
		_it = 0
	_op = op
	_carbon = 0
	_hu = -1
	_fi = {}
	if it != 0:
		_it = it
	if _tabs:
		for x in _tabs.get_children():
			x.button_pressed = x.get_meta("clave") == op
	_info = {}
	if is_node_ready():
		_todo()


func elige(id: int) -> void:
	_it = id
	_info = {}
	_carbon = 0
	_af = 0
	_hu = -1
	_enc = ""
	if is_node_ready():
		_todo()


## Datos nuevos de la cuenta: se repinta una sola vez aunque lleguen varios cambios seguidos.
func refresca() -> void:
	if _sucio:
		return
	_sucio = true
	(func() -> void:
		_sucio = false
		if is_inside_tree():
			_todo()).call_deferred()


func _todo() -> void:
	_lista()
	_banco()
	if _op in DE_ITEM and _it != 0:
		_consulta()


# ───────────────────────── objetos ─────────────────────────
static func _forja() -> Dictionary:
	return Datos.econ.forge


func _candidatos() -> Array:
	var l := []
	for it: Dictionary in Sesion.E.get("it", []):
		var r := int(it.r)
		var s: String = Datos.objetos.get(it.d, {}).get("slot", "")
		var va := true
		match _op:
			"refundir":
				va = not Sesion._l(it, "a").is_empty()
			"gemas":
				va = int(it.get("s", 0)) > 0 or int(_forja().socket.max[r]) > 0
			"fusion":
				va = it.get("eq", "") == "" and not it.get("k", false) and float(_forja().fusion.chance[r]) > 0
			"ritual":
				va = r == int(_forja().ritual.min_rar)
			"encantar":
				va = Datos.encantos.values().any(func(e: Dictionary) -> bool: return e.slots.has(s))
		if va:
			l.append(it)
	var mio := int(Sesion.heroe().get("id", 0))
	l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var x := 2 if int(a.get("c", 0)) == mio else 1 if a.get("eq", "") != "" else 0
		var y := 2 if int(b.get("c", 0)) == mio else 1 if b.get("eq", "") != "" else 0
		if x != y:
			return x > y
		if _op == "fusion" and a.r != b.r:
			return float(a.r) > float(b.r)
		return float(a.pw) > float(b.pw) if a.pw != b.pw else int(a.id) > int(b.id))
	return l


func _lista() -> void:
	var y := 0
	var v: ScrollContainer = _izq.get_child(0) as ScrollContainer if _izq.get_child_count() else null
	if v and _izq.get_meta("op", "") == _op:
		y = v.scroll_vertical
	Pantalla.vacia(_izq)
	_izq.set_meta("op", _op)
	_rej = null
	var c: Control
	match _op:
		"transmutar":
			c = _l_mats()
		"recetas":
			c = _l_recetas()
		_:
			c = _l_items()
	_izq.add_child(c)
	if y > 0 and c is ScrollContainer:
		(func() -> void:
			if is_instance_valid(c):
				(c as ScrollContainer).scroll_vertical = y).call_deferred()


func _l_items() -> Control:
	var l := _candidatos()
	if l.is_empty():
		return _nada({"refundir": "Los objetos poco comunes o mejores tienen atributos que refundir", "gemas": "Los objetos raros o mejores pueden llevar gemas", "fusion": "Necesitas tres objetos de la misma rareza en la bolsa", "ritual": "Aún no tienes ninguna pieza mítica"}.get(_op, "No tienes nada que sirva aquí"))
	var cl: String = Sesion.heroe().get("cls", "")
	var e := []
	for it in l:
		var x := Rejilla.de_item(it, cl)
		x.w = false
		if _op == "mejorar" and int(it.get("p", 0)) >= int(Datos.bruto.objetos.rarities[int(it.r)].max_plus):
			x.off = true
		if _op == "ritual" and int(it.get("p", 0)) < int(_forja().ritual.min_plus):
			x.off = true
		e.append(x)
	_rej = Rejilla.new(74)
	_rej.pon(e, maxi(0, 20 - e.size()))
	if _op == "fusion":
		_fus = _fus.filter(func(id: int) -> bool: return l.any(func(it: Dictionary) -> bool: return int(it.id) == id))
	elif not l.any(func(it: Dictionary) -> bool: return int(it.id) == _it):
		_it = int(l[0].id)
		_info = {}
	for i in l.size():
		if _op == "fusion":
			if _fus.has(int(l[i].id)):
				_rej.multi[i] = 1
		elif int(l[i].id) == _it:
			_rej.sel = i
	_rej.toca.connect(_toca)
	return Ui.desliza(_rej)


func _nada(s: String) -> Control:
	var c := Ui.col(8)
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	var i := Ui.ico("me_forja", 80, Color(1, 1, 1, .45))
	i.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	c.add_child(i)
	var p := Ui.parrafo(s, 18, Ui.SUAVE)
	p.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	c.add_child(p)
	_it = 0 if _op in DE_ITEM else _it
	return c


func _toca(i: int) -> void:
	if i >= _rej.L.size() or _espera:
		return
	var it: Dictionary = _rej.L[i].it
	if _op == "fusion":
		var id := int(it.id)
		if _fus.has(id):
			_fus.erase(id)
		else:
			if not _fus.is_empty() and int(Sesion.item(_fus[0]).get("r", -1)) != int(it.r):
				_fus.clear()
			if _fus.size() >= 3:
				_fus.pop_front()
			_fus.append(id)
		_fi = {}
		_todo()
		return
	elige(int(it.id))


func _consulta() -> void:
	_pide += 1
	var n := _pide
	var r := await Sesion.opera("forja_info", {"it": _it})
	if n != _pide or not is_inside_tree():
		return
	if r.ok and r.r is Dictionary:
		_info = r.r
		_banco()


# ───────────────────────── piezas del banco ─────────────────────────
func _titulo(it: Dictionary, sub := "") -> Control:
	var f := Ui.fil(14)
	var r := int(it.r)
	f.add_child(Ficha.Joya.new(Aspecto.icono(it.d, r, Sesion.heroe().get("cls", "")), r, int(it.get("p", 0)), 128))
	var c := Ui.col(2)
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var p := int(it.get("p", 0))
	c.add_child(Ui.parrafo(String(Datos.objetos[it.d].name) + (" +%d" % p if p else ""), 22, Datos.rareza_c(r).lerp(Color.WHITE, .3), Ui.titular))
	c.add_child(Ui.parrafo("%s · %s · nivel %d" % [Datos.rareza_n(r), Ficha.clase_de(it.d), int(it.l)], 16, Ui.SUAVE))
	if sub != "":
		c.add_child(Ui.parrafo(sub, 17))
	f.add_child(c)
	return f


func _pago(c: Variant, n := 1) -> Control:
	var f := Ui.fil(12)
	f.add_child(Ui.t("Coste", 17, Ui.SUAVE))
	f.add_child(Premio.coste(c, n, 28))
	return Ui.panel("Hundido", f)


func _boton(s: String, estilo: String, cb: Callable, c: Variant = null, n := 1) -> Button:
	var b := Ui.b(s, estilo, cb, 21)
	b.custom_minimum_size = Vector2(250, 58)
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	if c != null and not Premio.puede(c, n):
		b.modulate = Color(.72, .72, .76)
	return b


## Hace una operación sin permitir otra a la vez. Devuelve null si falla o no alcanza.
func _haz(op: String, d: Dictionary, coste: Variant = null, n := 1) -> Variant:
	if _espera:
		return null
	if coste != null and not Premio.puede(coste, n):
		Ui.aviso(Premio.falta(coste, n), "error")
		return null
	_espera = true
	var r: Variant = await Ui.opera(op, d)
	_espera = false
	return r


func _pide_item() -> Dictionary:
	return Sesion.item(_it) if _it != 0 else {}


func _banco() -> void:
	if not is_node_ready():
		return
	Pantalla.vacia(_der)
	if _op in DE_ITEM and _pide_item().is_empty():
		var c := Ui.col(10)
		c.size_flags_vertical = Control.SIZE_EXPAND_FILL
		c.alignment = BoxContainer.ALIGNMENT_CENTER
		c.add_child(Ui.parrafo(AYUDA[_op], 19, Ui.SUAVE))
		(c.get_child(0) as Label).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_der.add_child(c)
		return
	match _op:
		"mejorar":
			_b_mejorar()
		"refundir":
			_b_refundir()
		"gemas":
			_b_gemas()
		"fusion":
			_b_fusion()
		"recetas":
			_b_receta()
		"transmutar":
			_b_transmutar()
		"ritual":
			_b_ritual()
		"encantar":
			_b_encantar()


const AYUDA := {
	"mejorar": "Cada nivel de forja aumenta la fuerza del objeto. Nunca se rompe ni baja de nivel.",
	"refundir": "Cambia un atributo por otro: el yunque ofrece dos alternativas y tú decides si conservas el tuyo.",
	"gemas": "Engarza gemas en los huecos de tu equipo.",
	"ritual": "El Ritual de Forja Ancestral despierta una pieza mítica con mejora +12 o superior y la convierte en un arma de leyenda numerada, única en todo el servidor.\n\nLas piezas míticas caen de los jefes en dificultad Infernal y Apocalipsis, de los jefes mundiales y de los cofres del eclipse.",
	"encantar": "Un encantamiento añade una bonificación fija. Puedes cambiarlo cuando quieras.",
}


# ───────────────────────── mejorar ─────────────────────────
func _b_mejorar() -> void:
	var it := _pide_item()
	var p := int(it.get("p", 0))
	var tope := int(Datos.bruto.objetos.rarities[int(it.r)].max_plus)
	_der.add_child(_titulo(it))
	_der.add_child(Escalera.new(p, tope))
	if p >= tope:
		_der.add_child(Ui.hueco())
		_der.add_child(Ui.t("Este objeto está en su máximo de forja", 20, Ui.ORO, Ui.titular, 1))
		_der.add_child(Ui.t("El límite depende de la rareza: %s llega a +%d" % [Datos.rareza_n(int(it.r)).to_lower(), tope], 17, Ui.SUAVE, null, 1))
		_der.add_child(Ui.hueco())
		return
	if _info.is_empty():
		_der.add_child(Giro.con(""))
		return
	var prob := minf(1.0, float(_info.prob) + _carbon * float(_forja().coal))
	var f := Ui.fil(16)
	f.size_flags_vertical = Control.SIZE_EXPAND_FILL
	f.add_child(Aro.new(prob))
	var c := Ui.col(3)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	c.add_child(Ui.t("+%d  »  +%d" % [p, p + 1], 25, Ui.ORO, Ui.gorda))
	var s: Dictionary = _info.get("sig", {}) if _info.get("sig") is Dictionary else {}
	if not s.is_empty():
		var a := Ficha.suma(it)
		var b := Ficha.suma(s)
		var n := 0
		for k: String in b:
			var dif: float = b[k] - a.get(k, 0.0)
			if absf(dif) >= .05 and n < 5:
				n += 1
				var g := Ui.fil(8)
				g.add_child(Ui.t(Datos.stats[k].name, 17, Ui.SUAVE))
				g.add_child(Ui.t("%s » %s" % [Ficha.num(a.get(k, 0.0)), Ficha.num(b[k])], 17, Ui.TXT, Ui.gorda))
				g.add_child(Ui.t("+" + Ficha.num(dif), 17, Ui.BIEN, Ui.gorda))
				c.add_child(g)
		c.add_child(Ui.t("Poder %s » %s" % [Datos.miles(it.pw), Datos.miles(s.pw)], 17, Ui.ORO, Ui.gorda))
	f.add_child(c)
	_der.add_child(f)
	var h := _hito(p)
	if h != "":
		_der.add_child(Ui.parrafo(h, 16, Color("#ffcf9a")))
	var co: Dictionary = (_info.mej as Dictionary).duplicate(true)
	if float(_info.prob) < 1.0:
		var g := Ui.fil(8)
		g.add_child(Ui.ico("ma_carbon_estelar", 34))
		g.add_child(Ui.t("Carbón Estelar", 17))
		g.add_child(Ui.t("(tienes %d)" % Sesion.material("carbon_estelar"), 16, Ui.TENUE))
		g.add_child(Ui.hueco())
		var mas := mini(5, int(ceilf((1.0 - float(_info.prob)) / float(_forja().coal) - .001)))
		_carbon = mini(_carbon, mas)
		g.add_child(Ui.b("−", "gris", func() -> void: _pon_carbon(-1), 20))
		var n := Ui.t("%d" % _carbon, 22, Ui.ORO, Ui.gorda, 1)
		n.custom_minimum_size.x = 34
		g.add_child(n)
		g.add_child(Ui.b("+", "gris", func() -> void: _pon_carbon(1), 20))
		g.add_child(Ui.t("+%d %%" % int(round(_carbon * float(_forja().coal) * 100)), 18, Ui.BIEN if _carbon else Ui.TENUE, Ui.gorda))
		_der.add_child(Ui.panel("Hundido", g))
	if _carbon > 0:
		if not co.get("m") is Dictionary:
			co.m = {}
		co.m["carbon_estelar"] = float(co.m.get("carbon_estelar", 0)) + _carbon
	_der.add_child(_pago(co))
	_der.add_child(_boton("Mejorar", "oro", func() -> void: _mejora(co), co))
	if float(_info.get("bono", 0)) > 0:
		_der.add_child(Ui.t("Tu héroe añade un %s %% a la probabilidad" % Ficha.num(float(_info.bono)), 15, Ui.TENUE, null, 1))


func _pon_carbon(d: int) -> void:
	var mas := mini(5, int(ceilf((1.0 - float(_info.get("prob", 1))) / float(_forja().coal) - .001)))
	_carbon = clampi(_carbon + d, 0, mas)
	_banco()


static func _hito(p: int) -> String:
	for k in _forja().milestones:
		var n := int(k)
		if p < n:
			return "Hito +%d, %s: %s." % [n, _forja().milestones[k], {5: "el objeto empieza a brillar", 10: "sus atributos crecen un 10 %", 15: "despierta un aura y sus atributos crecen un 20 %", 20: "sus atributos crecen un 35 %"}.get(n, "")]
	return ""


func _mejora(co: Dictionary) -> void:
	var r: Variant = await _haz("mejorar", {"it": _it, "c": _carbon}, co)
	if r == null:
		return
	if r.get("ok", false):
		var n := int(r.plus)
		var g := n in [5, 10, 15, 20]
		Sonido.toca("cae_legen" if g else "fanfarria" if n >= 10 else "cae_epica")
		_fx.salta("+%d" % n, "¡%s!" % _forja().milestones[str(n)] if g else "Mejora conseguida", Color("#ffcf72"), true, 1.5 if g else 1.0)
	else:
		Sonido.toca("quiebre", .7, .8)
		_fx.salta("Ha fallado", "El próximo intento será más fácil", Color("#8fa0c8"), false)


# ───────────────────────── refundir ─────────────────────────
func _b_refundir() -> void:
	var ref: Variant = Sesion.doc("ref")
	if ref is Dictionary and int(ref.get("it", 0)) != 0 and not Sesion.item(int(ref.it)).is_empty():
		_it = int(ref.it)
		_elige_ref(ref)
		return
	var it := _pide_item()
	_der.add_child(_titulo(it, "Elige el atributo que quieres cambiar"))
	var l: Array = Sesion._l(it, "a")
	_af = clampi(_af, 0, maxi(0, l.size() - 1))
	var c := Ui.col(5)
	var g := ButtonGroup.new()
	for i in l.size():
		var b := Button.new()
		b.theme_type_variation = "Fila"
		b.toggle_mode = true
		b.button_group = g
		b.button_pressed = i == _af
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_filter = Control.MOUSE_FILTER_PASS
		b.custom_minimum_size.y = 46
		b.pressed.connect(func() -> void:
			Sonido.toca("clic")
			_af = i)
		var q := float(l[i].q)
		var v := Ficha.afijo(l[i].i, float(it.l), q, int(it.get("p", 0)))
		b.add_child(_af_fila(v, q))
		c.add_child(b)
	_der.add_child(Ui.desliza(c))
	if _info.is_empty():
		_der.add_child(Giro.new())
		return
	_der.add_child(Ui.parrafo("El yunque te ofrecerá dos atributos nuevos y podrás quedarte con el actual.", 16, Ui.SUAVE))
	_der.add_child(_pago(_info.ref))
	_der.add_child(_boton("Refundir", "oro", func() -> void:
		if await _haz("refundir", {"it": _it, "i": _af}, _info.ref) != null:
			Sonido.toca("pica")
			_fx.salta("", "", Color("#ffb066"), true, .7), _info.ref))


func _af_fila(v: Array, q: float) -> Control:
	var f := Ui.fil(8)
	f.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 10)
	var k := Ficha.Calidad.new()
	k.q = q / 1000.0
	k.custom_minimum_size = Vector2(24, 24)
	f.add_child(k)
	f.add_child(Ui.t(Ficha.linea(v[0], v[1]), 19, Ui.AZUL if q < 900 else Color("#7dffd0"), Ui.gorda))
	f.add_child(Ui.hueco())
	f.add_child(Ui.t("calidad %d %%" % int(q / 10), 16, Ui.TENUE))
	return f


func _elige_ref(ref: Dictionary) -> void:
	var it := _pide_item()
	_der.add_child(_titulo(it, "¿Con cuál te quedas?"))
	var l: Array = Sesion._l(it, "a")
	var i := int(ref.get("i", 0))
	var ops := [[l[i] if i < l.size() else {}, "Conservar el actual"]]
	for o in Sesion._l(ref, "o"):
		ops.append([o, "Atributo nuevo"])
	var c := Ui.col(9)
	c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	for k in ops.size():
		var a: Dictionary = ops[k][0]
		if a.is_empty():
			continue
		var b := Ui.b("", "gris" if k == 0 else "azul", func() -> void:
			if await _haz("refundir_elige", {"k": k}) != null and k > 0:
				Sonido.toca("cae_rara")
				_fx.salta("", "Atributo cambiado", Color("#7dffd0"), true, .8))
		b.custom_minimum_size.y = 76
		var v := Ficha.afijo(a.i, float(it.l), float(a.q), int(it.get("p", 0)))
		var h := Ui.col(0)
		h.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 10)
		h.alignment = BoxContainer.ALIGNMENT_CENTER
		h.add_child(Ui.t(Ficha.linea(v[0], v[1]), 21, Color.WHITE, Ui.gorda, 1))
		h.add_child(Ui.t("%s · calidad %d %%" % [ops[k][1], int(float(a.q) / 10)], 15, Color("#dfe6ff"), null, 1))
		b.add_child(h)
		c.add_child(b)
	_der.add_child(c)


# ───────────────────────── gemas ─────────────────────────
func _b_gemas() -> void:
	var it := _pide_item()
	var s := int(it.get("s", 0))
	var tope := int(_forja().socket.max[int(it.r)])
	var gm: Array = Sesion._l(it, "g")
	_der.add_child(_titulo(it, "%d de %d huecos abiertos" % [s, maxi(tope, s)]))
	var f := Ui.fil(12)
	f.alignment = BoxContainer.ALIGNMENT_CENTER
	if _hu >= s:
		_hu = -1
	if _hu < 0 and s > 0:
		_hu = maxi(0, range(s).map(func(i: int) -> bool: return i >= gm.size() or gm[i] == "").find(true))
	for i in maxi(tope, s):
		var g: String = gm[i] if i < gm.size() else ""
		var e := Engarce.new(g, i < s, i == _hu)
		e.pressed.connect(func() -> void:
			if i < s:
				_hu = i
				Sonido.toca("clic")
				_banco())
		f.add_child(e)
	_der.add_child(f)
	var act: String = gm[_hu] if _hu >= 0 and _hu < gm.size() else ""
	if _info.get("hue") is Dictionary and s < tope:
		var h := Ui.fil(10)
		h.add_child(Premio.coste(_info.hue, 1, 24))
		var b := Ui.b("Abrir hueco", "azul", func() -> void:
			if await _haz("engarce", {"it": _it}, _info.hue) != null:
				Sonido.toca("pica")
				_fx.salta("", "Hueco abierto", Color("#8fc6ff"), true, .8), 17)
		h.add_child(b)
		_der.add_child(Ui.panel("Hundido", h))
	# gemas de la bolsa
	var m: Dictionary = Sesion.E.get("mat", {})
	var ks := m.keys().filter(func(k: String) -> bool: return k.begins_with("g_") and float(m[k]) > 0)
	ks.sort_custom(func(a: String, b: String) -> bool: return a.get_slice(":", 1) + a > b.get_slice(":", 1) + b)
	if ks.is_empty():
		_der.add_child(Ui.hueco())
		_der.add_child(Ui.parrafo("No tienes gemas sueltas. Salen de cofres, jefes y vetas de mineral.", 17, Ui.SUAVE))
		_der.add_child(Ui.hueco())
	else:
		if not ks.has(_gem):
			_gem = ks[0]
		var r := Rejilla.new(62)
		r.pon(ks.map(func(k: String) -> Dictionary: return Rejilla.de_cosa(k, m[k])))
		r.sel = ks.find(_gem)
		r.toca.connect(func(i: int) -> void:
			if i < ks.size():
				_gem = ks[i]
				_banco())
		_der.add_child(Ui.panel("Hundido", Ui.desliza(r)))
		(_der.get_child(-1) as Control).size_flags_vertical = Control.SIZE_EXPAND_FILL
		var g: Dictionary = Datos.gemas[_gem.get_slice(":", 0)]
		var q := int(_gem.get_slice(":", 1))
		_der.add_child(Ui.t("%s: %s" % [Ui.nombre_de(_gem), Ficha.linea(g.stat, float(g.v[q]))], 18, Color(g.color).lerp(Color.WHITE, .45), Ui.gorda, 1))
	var a := Ui.fil(10)
	a.alignment = BoxContainer.ALIGNMENT_CENTER
	if act != "":
		a.add_child(Ui.b("Quitar gema", "gris", func() -> void:
			if await _haz("gema", {"it": _it, "i": _hu, "id": ""}) != null:
				Sonido.toca("cae"), 18))
	if not ks.is_empty():
		var n := int(m[_gem])
		if _hu >= 0:
			a.add_child(Ui.b("Cambiar" if act != "" else "Engarzar", "oro", func() -> void:
				if await _haz("gema", {"it": _it, "i": _hu, "id": _gem}) != null:
					Sonido.toca("cae_rara")
					_hu = -1
					_fx.salta("", "Gema engarzada", Color(Datos.gemas[_gem.get_slice(":", 0)].color), true, .8), 18))
		if int(_gem.get_slice(":", 1)) < 4:
			var oro: float = [500, 3000, 15000, 70000][int(_gem.get_slice(":", 1))]
			var b := Ui.b("Combinar 3 en 1", "morado", func() -> void: _combina(_gem, n, oro), 18)
			b.disabled = n < 3
			a.add_child(b)
	for b in a.get_children():
		b.custom_minimum_size = Vector2(150, 52)
	_der.add_child(a)


func _combina(k: String, n: int, oro: float) -> void:
	var sig := "%s:%d" % [k.get_slice(":", 0), int(k.get_slice(":", 1)) + 1]
	@warning_ignore("integer_division")
	var x := await Ui.cantidad("Combinar gemas", n / 3, func(v: int) -> String: return "%d %s » %d %s\n[color=#ffcf72]%s de oro[/color]" % [v * 3, Ui.nombre_de(k), v, Ui.nombre_de(sig), Datos.miles(oro * v)])
	if x < 1:
		return
	if await _haz("gema_fusion", {"id": k, "n": x}, {"c": {"oro": oro}}, x) != null:
		_gem = sig
		Sonido.toca("cae_epica")
		_fx.salta("", Ui.nombre_de(sig), Color(Datos.gemas[k.get_slice(":", 0)].color), true, .9)


# ───────────────────────── fusión ─────────────────────────
func _b_fusion() -> void:
	_der.add_child(Ui.t("Fusión", 23, Ui.ORO, Ui.titular, 1))
	_der.add_child(Ui.parrafo("Tres objetos de la misma rareza se funden en uno de rareza superior. Si los tres son del mismo tipo, el resultado también. Recuperas las gemas y la mitad de las piedras invertidas.", 16, Ui.SUAVE))
	var f := Ui.fil(8)
	f.alignment = BoxContainer.ALIGNMENT_CENTER
	f.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var cl: String = Sesion.heroe().get("cls", "")
	var rar := -1
	for i in 3:
		var r := Rejilla.new(96, 1)
		r.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		r.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		if i < _fus.size():
			var it := Sesion.item(_fus[i])
			rar = int(it.r)
			var x := Rejilla.de_item(it, cl)
			x.w = false
			r.pon([x])
			r.toca.connect(func(_j: int) -> void:
				_fus.remove_at(i)
				_fi = {}
				_todo())
		else:
			r.pon([], 1)
		f.add_child(r)
		f.add_child(_centrado(Ui.ico("g:mas", 26, Ui.ORO) if i < 2 else _punta(28)))
	var q := Incognita.new(rar + 1 if rar >= 0 else -1)
	f.add_child(q)
	_der.add_child(f)
	if _fus.size() < 3:
		_der.add_child(Ui.t("Elige %s de la lista" % ["tres objetos", "dos objetos más", "un objeto más"][_fus.size()], 18, Ui.SUAVE, null, 1))
		_der.add_child(Ui.hueco())
		var b := _boton("Elegir por mí", "azul", _rellena)
		_der.add_child(b)
		return
	if _fi.is_empty():
		_der.add_child(Giro.con(""))
		_consulta_fus()
		return
	var seg: bool = _aseg and float(_fi.p) < 1.0
	var p: float = _fi.p2 if seg else _fi.p
	var co: Dictionary = _fi.c2 if seg else _fi.c
	_der.add_child(Ui.t("Probabilidad de éxito: %d %%" % int(round(p * 100)), 21, Ui.BIEN if p >= 1.0 else Ui.ORO, Ui.gorda, 1))
	if float(_fi.p) < 1.0:
		var c := Ui.casilla("Asegurar con Esquirlas de Fusión", _aseg, func(v: bool) -> void:
			_aseg = v
			_banco())
		c.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		_der.add_child(c)
		_der.add_child(Ui.t("Si falla, los objetos se pierden y recibes %d esquirlas" % (2 + rar) if not seg else "No puede fallar", 16, Ui.MAL if not seg else Ui.BIEN, null, 1))
	_der.add_child(_pago(co))
	_der.add_child(_boton("Fusionar", "oro", func() -> void: _fusiona(co, p, rar), co))


## Flecha hacia la derecha: «esto se convierte en aquello».
static func _punta(lado: int) -> TextureRect:
	var i := Ui.ico("volver_f", lado, Ui.ORO)
	i.flip_h = true
	return i


static func _centrado(c: Control) -> Control:
	c.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	c.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	return c


func _consulta_fus() -> void:
	_pide += 1
	var n := _pide
	var r := await Sesion.opera("fusion_info", {"its": _fus})
	if n != _pide or not is_inside_tree() or _op != "fusion":
		return
	if r.ok:
		_fi = r.r
		_banco()
	else:
		Ui.aviso(r.e, "error")


## Los tres peores objetos de la rareza más baja de la que haya tres.
func _rellena() -> void:
	var g := {}
	for it in _candidatos():
		var r := int(it.r)
		if not g.has(r):
			g[r] = []
		g[r].append(it)
	var ks := g.keys()
	ks.sort()
	for r in ks:
		var l: Array = g[r]
		if l.size() >= 3:
			l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.pw) < float(b.pw))
			_fus = [int(l[0].id), int(l[1].id), int(l[2].id)]
			_fi = {}
			_todo()
			return
	Ui.aviso("No tienes tres objetos libres de la misma rareza", "aviso")


func _fusiona(co: Dictionary, p: float, rar: int) -> void:
	if rar >= 3:
		var t := "Los tres objetos desaparecerán." + ("" if p >= 1.0 else "\n[color=#ff8a70]Hay un %d %% de probabilidad de que falle.[/color]" % int(round((1.0 - p) * 100)))
		if await Ui.pregunta("Fusionar", t, ["Fusionar", "Cancelar"], ["oro", "gris"]) != 0:
			return
	var its := _fus.duplicate()
	var r: Variant = await _haz("fusionar", {"its": its, "e": _aseg and p >= 1.0 and float(_fi.p) < 1.0}, co)
	if r == null:
		return
	_fus = []
	_fi = {}
	if r.get("ok", false):
		_fx.salta("", "Fusión lograda", Datos.rareza_c(rar + 1), true, 1.2)
	else:
		Sonido.toca("quiebre")
		_fx.salta("Ha fallado", "Recibes esquirlas de fusión", Color("#8fa0c8"), false)
	_todo()


# ───────────────────────── transmutar ─────────────────────────
func _l_mats() -> Control:
	var c := Ui.col(4)
	for rg in Datos.regiones:
		var ks := []
		for m in Datos.materiales.values():
			if m.get("reg") == rg.id:
				ks.append(m.id)
		if ks.size() < 2:
			continue
		var f := Ui.fil(8)
		var t := Ui.parrafo(rg.name, 16, Ui.SUAVE)
		t.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		f.add_child(t)
		var r := Rejilla.new(64, 4)
		r.size_flags_horizontal = Control.SIZE_SHRINK_END
		r.pon(ks.map(func(k: String) -> Dictionary:
			var x := Rejilla.de_cosa(k, Sesion.material(k))
			x.off = Sesion.material(k) == 0
			return x))
		r.sel = ks.find(_mat)
		r.toca.connect(func(i: int) -> void:
			_mat = ks[i]
			_todo())
		f.add_child(r)
		c.add_child(f)
	return Ui.desliza(c)


func _b_transmutar() -> void:
	_der.add_child(Ui.t("Transmutación", 23, Ui.ORO, Ui.titular, 1))
	_der.add_child(Ui.parrafo("Convierte los materiales de una región en los de una categoría vecina de esa misma región.", 16, Ui.SUAVE))
	if _mat == "":
		_der.add_child(Ui.hueco())
		_der.add_child(Ui.t("Elige un material de la lista", 19, Ui.SUAVE, null, 1))
		_der.add_child(Ui.hueco())
		return
	var m: Dictionary = Datos.materiales[_mat]
	var tr: Dictionary = _forja().transmute
	var c := Ui.col(12)
	c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	for d: int in [1, -1]:
		var o := ""
		for x in Datos.materiales.values():
			if x.get("reg") == m.reg and int(x.tier) == int(m.tier) + d:
				o = x.id
		if o == "":
			continue
		var pide := int(tr.up) if d > 0 else 1
		var da := 1 if d > 0 else int(tr.down)
		var oro: float = tr.gold[clampi(mini(int(m.tier), int(m.tier) + d) - 1, 0, 2)]
		var f := Ui.fil(12)
		for q in [[_mat, pide], [o, da]]:
			var v := Ui.col(0)
			v.custom_minimum_size.x = 132
			v.add_child(_centrado(Ui.ico(Ui.icono_de(q[0]), 60)))
			v.add_child(Ui.t("%d ×" % q[1], 19, Ui.TXT, Ui.gorda, 1))
			var n := Ui.parrafo(Ui.nombre_de(q[0]), 15, Datos.rareza_c(int(Datos.materiales[q[0]].tier)).lerp(Color.WHITE, .3))
			n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			v.add_child(n)
			f.add_child(v)
			if q[0] == _mat:
				f.add_child(_centrado(_punta(32)))
		var z := Ui.col(4)
		z.alignment = BoxContainer.ALIGNMENT_CENTER
		z.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		z.add_child(_centrado(Ui.coste("oro", oro, Sesion.moneda("oro"), 24)))
		@warning_ignore("integer_division")
		var mx := mini(999, mini(Sesion.material(_mat) / pide, int(Sesion.moneda("oro") / oro)))
		var b := Ui.b("Subir" if d > 0 else "Bajar", "oro" if d > 0 else "azul", func() -> void: _transmuta(o, mx, pide, da, oro), 18)
		b.disabled = mx < 1
		z.add_child(b)
		f.add_child(z)
		c.add_child(Ui.panel("Hundido", f))
	_der.add_child(c)
	_der.add_child(Ui.t("Tienes %s de %s" % [Datos.miles(Sesion.material(_mat)), Ui.nombre_de(_mat)], 17, Ui.TXT, null, 1))


func _transmuta(o: String, mx: int, pide: int, da: int, oro: float) -> void:
	var de := _mat
	var n := await Ui.cantidad("Transmutar", mx, func(v: int) -> String: return "%d %s » %d %s\n[color=#ffcf72]%s de oro[/color]" % [v * pide, Ui.nombre_de(de), v * da, Ui.nombre_de(o), Datos.miles(oro * v)])
	if n < 1:
		return
	if await _haz("transmutar", {"de": de, "a": o, "n": n}) != null:
		Sonido.toca("cae_rara")
		_fx.salta("", "%d %s" % [n * da, Ui.nombre_de(o)], Datos.rareza_c(int(Datos.materiales[o].tier)), true, .8)


# ───────────────────────── recetas ─────────────────────────
func _l_recetas() -> Control:
	var c := Ui.col(4)
	var g := ButtonGroup.new()
	var lv := int(Sesion.heroe().get("lvl", 1))
	if _rec == "":
		_rec = Datos.econ.recipes[0].id
	for r in Datos.econ.recipes:
		var b := Button.new()
		b.theme_type_variation = "Fila"
		b.toggle_mode = true
		b.button_group = g
		b.button_pressed = r.id == _rec
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_filter = Control.MOUSE_FILTER_PASS
		b.custom_minimum_size.y = 50
		b.pressed.connect(func() -> void:
			Sonido.toca("clic")
			_rec = r.id
			_banco())
		var f := Ui.fil(8)
		f.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 8)
		var e: Dictionary = Premio.lista(r.out)[0]
		f.add_child(Ui.ico(e.ic, 34))
		var n := Ui.t(r.name, 17, Datos.rareza_c(maxi(0, int(e.get("r", 1)))).lerp(Color.WHITE, .35) if lv >= int(r.lvl) else Ui.TENUE)
		n.clip_text = true
		n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		f.add_child(n)
		if lv < int(r.lvl):
			f.add_child(Ui.t("nivel %d" % int(r.lvl), 15, Ui.MAL))
		elif Premio.puede({"c": {"oro": r.gold}, "m": r.mat}):
			f.add_child(_centrado(Ui.ico("g:ok", 20, Ui.BIEN)))
		b.add_child(f)
		c.add_child(b)
	return Ui.desliza(c)


func _b_receta() -> void:
	var r: Dictionary = {}
	for x in Datos.econ.recipes:
		if x.id == _rec:
			r = x
	var e: Dictionary = Premio.lista(r.out)[0]
	_der.add_child(Ui.t(r.name, 22, Ui.ORO, Ui.titular, 1))
	_der.add_child(_centrado(Ficha.Joya.new([e.ic, e.get("t", Color.WHITE)], maxi(0, int(e.get("r", 1))), 0, 150)))
	_der.add_child(Ui.t(e.txt, 18, Ui.TXT, null, 1))
	if r.out.has("item"):
		_der.add_child(Ui.t("Nivel de objeto %d" % int(r.out.item.get("ilvl", 1)), 16, Ui.SUAVE, null, 1))
	_der.add_child(Ui.hueco())
	var co := {"c": {"oro": r.gold}, "m": r.mat}
	_der.add_child(_pago(co))
	var lv := int(Sesion.heroe().get("lvl", 1))
	if lv < int(r.lvl):
		_der.add_child(Ui.t("Necesitas nivel %d" % int(r.lvl), 18, Ui.MAL, Ui.gorda, 1))
		return
	_der.add_child(_boton("Crear", "oro", func() -> void: _crea(r, co), co))


func _crea(r: Dictionary, co: Dictionary) -> void:
	var mx := 999
	for p in Premio.partes(co):
		mx = mini(mx, int(Ui.tengo(p[0]) / float(p[1])))
	if mx < 1:
		Ui.aviso(Premio.falta(co), "error")
		return
	var n := 1
	if not r.out.has("item"):
		n = await Ui.cantidad(r.name, mx, func(v: int) -> String: return "[color=#ffcf72]%s de oro[/color]" % Datos.miles(float(r.gold) * v))
		if n < 1:
			return
	if await _haz("receta", {"id": r.id, "n": n}, co, n) != null:
		Sonido.toca("cae_epica")
		if not r.out.has("item"):
			_fx.salta("", "%s ×%d" % [r.name, n], Color("#ffcf72"), true, .9)


# ───────────────────────── ritual ─────────────────────────
func _b_ritual() -> void:
	var it := _pide_item()
	var R: Dictionary = _forja().ritual
	_der.add_child(Ui.t("Ritual de Forja Ancestral", 24, Datos.rareza_c(6), Ui.titular, 1))
	var a := Altar.new(it)
	a.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_der.add_child(a)
	var plus := int(it.get("p", 0))
	var lv := int(Sesion.heroe().get("lvl", 1))
	var falta := ""
	if plus < int(R.min_plus):
		falta = "La pieza debe tener mejora +%d (ahora +%d)" % [int(R.min_plus), plus]
	elif lv < int(R.lvl):
		falta = "Tu héroe necesita nivel %d" % int(R.lvl)
	elif it.get("eq", "") != "":
		falta = "Quítate la pieza antes de empezar"
	elif it.get("k", false):
		falta = "La pieza está bloqueada con candado"
	var co := {"c": {"oro": R.gold, "fragmentos": R.fragmentos}, "m": R.mat}
	var def: Dictionary = Datos.objetos.get(it.get("d", ""), {})
	var leyenda: bool = def.get("slot", "") in ["amuleto", "reliquia"] or def.get("slot", "") == "arma" and Aspecto.puede(Sesion.heroe().get("cls", ""), it.d)
	_der.add_child(Ui.parrafo(("La pieza mítica se consume y renace como una ancestral de leyenda, con nombre y poder propios." if leyenda else "La pieza mítica se consume y renace como ancestral: sus atributos mejoran y despierta uno más.") + " Queda numerada y se anuncia a todo el servidor. Conserva su mejora, su encantamiento y sus gemas.", 16, Ui.SUAVE))
	_der.add_child(_pago(co))
	if falta != "":
		_der.add_child(Ui.t(falta, 18, Ui.MAL, Ui.gorda, 1))
		return
	_der.add_child(_boton("Iniciar el ritual", "morado", func() -> void: _ritual(it, co), co))


func _ritual(it: Dictionary, co: Dictionary) -> void:
	if not Premio.puede(co):
		Ui.aviso(Premio.falta(co), "error")
		return
	if await Ui.pregunta("Ritual de Forja Ancestral", "[b]%s[/b] se consumirá en el fuego de la Primera Forja y renacerá como pieza ancestral.\nNo hay vuelta atrás, y no puede fallar." % Datos.objetos[it.d].name, ["Iniciar el ritual", "Todavía no"], ["morado", "gris"]) != 0:
		return
	Sonido.toca("gong")
	_fx.salta("", "El eclipse responde…", Color("#c06bff"), true, 1.6)
	await get_tree().create_timer(1.1).timeout
	if await _haz("ritual", {"it": int(it.id)}, co) != null:
		_it = 0


# ───────────────────────── encantamientos ─────────────────────────
func _b_encantar() -> void:
	var it := _pide_item()
	var s: String = Datos.objetos[it.d].slot
	var act: String = it.get("e", "")
	var sub := "Sin encantamiento"
	if Datos.encantos.has(act):
		var e: Dictionary = Datos.encantos[act]
		var n := clampi(int(it.get("et", 1)), 1, 5)
		sub = "%s %s: %s" % [String(e.name).trim_prefix("Encantamiento: "), ROMANO[n], Ficha.linea(e.stat, float(e.v[n - 1]))]
	_der.add_child(_titulo(it, sub))
	if _info.is_empty():
		_der.add_child(Giro.con(""))
		return
	var tier := int(_info.get("enct", 0))
	var enc: Dictionary = _info.get("enc", {}) if _info.get("enc") is Dictionary else {}
	var c := Ui.col(5)
	var g := ButtonGroup.new()
	var ks := enc.keys()
	ks.sort()
	if not ks.has(_enc):
		_enc = act if ks.has(act) else (ks[0] if not ks.is_empty() else "")
	for k: String in ks:
		var e: Dictionary = Datos.encantos[k]
		var b := Button.new()
		b.theme_type_variation = "Fila"
		b.toggle_mode = true
		b.button_group = g
		b.button_pressed = k == _enc
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_filter = Control.MOUSE_FILTER_PASS
		b.custom_minimum_size.y = 54
		b.pressed.connect(func() -> void:
			Sonido.toca("clic")
			_enc = k
			_banco())
		var f := Ui.fil(10)
		f.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 8)
		f.add_child(Ui.ico("st_" + e.stat if Ui.hay("st_" + e.stat) else "me_encantar", 36))
		var n := Ui.t("%s %s" % [String(e.name).trim_prefix("Encantamiento: "), ROMANO[clampi(tier, 0, 5)]], 18, Ui.LILA.lerp(Color.WHITE, .3), Ui.gorda)
		n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		f.add_child(n)
		if k == act:
			f.add_child(_centrado(Ui.ico("g:ok", 20, Ui.BIEN)))
		f.add_child(Ui.t(Ficha.linea(e.stat, float(e.v[tier - 1])), 18))
		b.add_child(f)
		c.add_child(b)
	_der.add_child(Ui.desliza(c))
	if tier < 5:
		_der.add_child(Ui.t("La potencia depende del nivel del objeto: nivel %d para la categoría %s" % [int(_forja().enchant.tiers[tier].ilvl), ROMANO[tier + 1]], 15, Ui.TENUE, null, 1))
	if _enc == "":
		return
	_der.add_child(_pago(enc[_enc]))
	var ya: bool = _enc == act and int(it.get("et", 0)) >= tier
	var b := _boton("Encantar", "oro", func() -> void:
		if await _haz("encantar", {"it": _it, "id": _enc}, enc[_enc]) != null:
			Sonido.toca("cae_epica")
			_fx.salta("", String(Datos.encantos[_enc].name).trim_prefix("Encantamiento: "), Ui.LILA, true, 1.0), enc[_enc])
	b.disabled = ya
	if ya:
		b.text = "Ya lo lleva"
	_der.add_child(b)


# ───────────────────────── dibujos ─────────────────────────
## Probabilidad en un aro.
class Aro extends Control:
	var p := 1.0

	func _init(v: float) -> void:
		p = v
		custom_minimum_size = Vector2(142, 142)
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var c := size / 2
		var r := size.x * .42
		var k := Color("#ff6a50").lerp(Color("#ffcf5a"), clampf(p * 2, 0, 1)) if p < .5 else Color("#ffcf5a").lerp(Color("#7de07a"), clampf(p * 2 - 1, 0, 1))
		draw_circle(c, r + 12, Color(.03, .03, .05, .8))
		draw_arc(c, r, 0, TAU, 72, Color(1, 1, 1, .10), 11, true)
		draw_arc(c, r, -PI / 2, -PI / 2 + TAU * clampf(p, .004, 1.0), 72, k, 11, true)
		draw_arc(c, r + 8.5, 0, TAU, 72, Color("#8a6a3c"), 2.0, true)
		draw_arc(c, r - 8.5, 0, TAU, 72, Color("#8a6a3c"), 1.5, true)
		Ui.escribe(self, Ui.gorda, c + Vector2(0, 8), "%d %%" % int(round(p * 100)), 31, k.lerp(Color.WHITE, .35), 1, 5)
		Ui.escribe(self, Ui.letra, c + Vector2(0, 28), "de éxito", 15, Ui.SUAVE, 1, 3)


## Niveles de forja conseguidos y por conseguir, con sus hitos.
class Escalera extends Control:
	var p := 0
	var n := 20

	func _init(v: int, tope: int) -> void:
		p = v
		n = tope
		custom_minimum_size.y = 30
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var w := size.x / n
		for i in n:
			var h := (i + 1) % 5 == 0
			var c := Vector2(w * (i + .5), 15)
			var on := i < p
			var r := 9.0 if h else 5.5
			if i > 0:
				draw_line(Vector2(w * (i - .5), 15), c, Color("#ffb547") if on else Color(1, 1, 1, .12), 3)
			draw_set_transform(c, PI / 4)
			draw_rect(Rect2(-r - 2, -r - 2, r * 2 + 4, r * 2 + 4), Color("#1a1420"))
			draw_rect(Rect2(-r, -r, r * 2, r * 2), (Color("#ffcf5a") if h else Color("#f08a2c")) if on else Color(.22, .24, .32))
			draw_set_transform(Vector2.ZERO)
			if i == p:
				draw_arc(c, r + 5, 0, TAU, 28, Color(1, .85, .5, .8), 2, true)


class Engarce extends BaseButton:
	var g := ""
	var abierto := true
	var on := false

	func _init(gema: String, abre: bool, sel: bool) -> void:
		g = gema
		abierto = abre
		on = sel
		custom_minimum_size = Vector2(78, 78)
		focus_mode = Control.FOCUS_NONE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _draw() -> void:
		var c := size / 2
		Ui.dibuja(self, "aro", Rect2(3, 3, 72, 72), Color.WHITE if abierto else Color(.4, .4, .45))
		draw_circle(c, 25, Color(.03, .03, .06))
		if not abierto:
			Ui.dibuja(self, "g:candado", Rect2(c - Vector2(13, 13), Vector2(26, 26)), Color(.5, .52, .6))
		elif g != "":
			var k: Color = Datos.gemas[g.get_slice(":", 0)].color
			draw_circle(c, 25, Color(k, .30))
			Ui.dibuja(self, Ui.icono_de(g), Rect2(c - Vector2(25, 25), Vector2(50, 50)))
		if on:
			draw_arc(c, 35, 0, TAU, 48, Color("#ffd27a"), 3.5, true)


## Resultado aún desconocido de una fusión.
class Incognita extends Control:
	var r := -1

	func _init(rar: int) -> void:
		r = rar
		custom_minimum_size = Vector2(112, 112)
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _process(_d: float) -> void:
		if r >= 0 and is_visible_in_tree():
			queue_redraw()

	func _draw() -> void:
		var q := Rect2(Vector2.ZERO, size)
		Ui.nueve(get_canvas_item(), "ranura", q)
		var c := Datos.rareza_c(r) if r >= 0 else Color(.4, .42, .5)
		if r >= 0:
			var k := .5 + .3 * sin(Time.get_ticks_msec() / 260.0)
			Ui.dibuja(self, "ranura_luz", q, Color(c, k))
			Ui.nueve(get_canvas_item(), "ranura_borde", q, c)
		Ui.escribe(self, Ui.negra, Vector2(size.x / 2, size.y / 2 + 20), "?", 54, c.lerp(Color.WHITE, .3), 1, 8)
		if r >= 0:
			Ui.escribe(self, Ui.gorda, Vector2(size.x / 2, size.y - 9), Datos.rareza_n(r), 15, c.lerp(Color.WHITE, .4), 1, 4)


## El eclipse del ritual con la pieza en el centro.
class Altar extends Control:
	var it := {}

	func _init(x: Dictionary) -> void:
		it = x
		custom_minimum_size.y = 170
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		clip_contents = true
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _process(_d: float) -> void:
		if is_visible_in_tree():
			queue_redraw()

	func _draw() -> void:
		var c := size / 2
		var r := minf(size.x, size.y) * .40
		var t := Time.get_ticks_msec() / 1000.0
		var a := Datos.rareza_c(6)
		Ui.dibuja(self, "brillo", Rect2(c - Vector2(r, r) * 2.4, Vector2(r, r) * 4.8), Color(a, .5 + .1 * sin(t * 2)))
		draw_set_transform(c, t * .15)
		Ui.dibuja(self, "rayos", Rect2(-Vector2(r, r) * 1.9, Vector2(r, r) * 3.8), Color(.72, .5, 1, .5))
		draw_set_transform(Vector2.ZERO)
		draw_circle(c, r * 1.04, Color(1, .8, .5))
		draw_circle(c, r, Color(.012, .01, .03))
		for i in 12:
			var v := Vector2.from_angle(i / 12.0 * TAU + t * .4)
			draw_circle(c + v * r * 1.28, 3.0 + 1.5 * sin(t * 3 + i), Color(a, .8))
		if not it.is_empty():
			var ic := Aspecto.icono(it.d, int(it.r), Sesion.heroe().get("cls", ""))
			var l := r * 1.7
			Ui.dibuja(self, ic[0], Rect2(c - Vector2(l, l) / 2 + Vector2(0, sin(t * 1.6) * 4), Vector2(l, l)), ic[1])


## Fogonazo sobre el banco: logrado o fallido.
class Destello extends Control:
	var _t := 9.0
	var _a := ""
	var _b := ""
	var _c := Color.WHITE
	var _ok := true
	var _k := 1.0
	var _ch: Array = []

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		set_process(false)
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func salta(a: String, b: String, c: Color, ok: bool, k := 1.0) -> void:
		_t = 0.0
		_a = a
		_b = b
		_c = c
		_ok = ok
		_k = k
		_ch.clear()
		for i in int((46 if ok else 14) * k):
			var v := Vector2.from_angle(randf() * TAU) * randf_range(90, 460) * k
			_ch.append([v, randf_range(.5, 1.15), randf_range(2.0, 5.0)])
		set_process(true)
		queue_redraw()

	func _process(d: float) -> void:
		_t += d
		queue_redraw()
		if _t > 1.7:
			set_process(false)

	func _draw() -> void:
		if _t > 1.7:
			return
		var c := Vector2(size.x / 2, size.y * .40)
		var f := clampf(1.0 - _t / 1.5, 0, 1)
		if _ok:
			var r := 330.0 * _k * (.55 + .45 * ease(minf(1, _t * 3), .4))
			Ui.dibuja(self, "brillo", Rect2(c - Vector2(r, r), Vector2(r, r) * 2), Color(_c.lerp(Color.WHITE, .3), f * .95))
			draw_set_transform(c, _t * .7)
			Ui.dibuja(self, "rayos", Rect2(-Vector2(r, r), Vector2(r, r) * 2), Color(_c, f * .8))
			draw_set_transform(Vector2.ZERO)
			var o := 260.0 * _k * ease(minf(1, _t * 1.6), .35)
			draw_arc(c, o, 0, TAU, 64, Color(_c.lerp(Color.WHITE, .5), f * f), 7 * f + 1, true)
		for x in _ch:
			var vi: float = x[1]
			if _t < vi:
				var u := _t / vi
				var p: Vector2 = c + (x[0] as Vector2) * ease(u, .45) + Vector2(0, 150 * u * u)
				draw_circle(p, float(x[2]) * (1.0 - u), Color(_c.lerp(Color.WHITE, .6 * (1 - u)), 1.0 - u))
		var e := 1.0 + .5 * maxf(0, .18 - _t) / .18
		var al := clampf(minf(_t * 9, (1.7 - _t) * 3), 0, 1)
		var y := c.y - 8
		if _a != "":
			Ui.escribe(self, Ui.negra, Vector2(c.x, y), _a, int(58 * e), Color(_c.lerp(Color.WHITE, .35), al), 1, 14)
			y += 40
		if _b != "":
			Ui.escribe(self, Ui.titular, Vector2(c.x, y), _b, int(27 * e), Color(1, 1, 1, al), 1, 10)
