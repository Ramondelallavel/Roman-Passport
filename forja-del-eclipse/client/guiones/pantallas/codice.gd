extends Pantalla
## El códice: todo lo que el jugador ha visto de Ardehm. Bestiario, jefes, colección, secretos, escritos y saber.

const VER := [["bestias", "Bestiario", "g:craneo"], ["jefes", "Jefes", "g:calavera"], ["coleccion", "Colección", "g:espadas"], ["secretos", "Secretos", "g:secreto"], ["escritos", "Escritos", "g:libro"], ["saber", "Saber", "g:info"]]
const FAM := {"bestia": "Bestia", "no-muerto": "No muerto", "humanoide": "Humanoide", "elemental": "Elemental", "planta": "Planta", "constructo": "Constructo", "dragon": "Dragón", "demonio": "Demonio"}
const TIPO := {"region": "Señor de región", "mundial": "Jefe mundial", "mazmorra": "Jefe de mazmorra", "secreto": "Jefe secreto", "evento": "Jefe de evento", "gremio": "Jefe de gremio"}

var _ver := "bestias"
var _tabs: HBoxContainer
var _filtro := {"bestias": "", "jefes": "region", "coleccion": "unicos"}
var _sel := {}                 ## criatura elegida en cada pestaña
var _der: VBoxContainer
var _cartas := {}


func monta() -> void:
	titulo = "Códice"
	monedas = []
	super()
	_tabs = pestanas(VER, _ver, func(k: String) -> void:
		_ver = k
		_pinta())
	cabecera.add_child(_tabs)
	cabecera.move_child(_tabs, 2)


func abre(a: Dictionary) -> void:
	_ver = a.get("ver", _ver)
	if a.has("id"):
		_sel[_ver] = a.id
		if _ver == "jefes":
			_filtro.jefes = Datos.jefes[a.id].kind
	for b in _tabs.get_children():
		b.set_pressed_no_signal(b.get_meta("clave") == _ver)
	_pinta()


func refresca(q: Dictionary) -> void:
	if q.has("doc"):
		_pinta()


func _pinta() -> void:
	Pantalla.vacia(cuerpo)
	_der = null
	_cartas = {}
	match _ver:
		"bestias":
			_criaturas(false)
		"jefes":
			_criaturas(true)
		"coleccion":
			_coleccion()
		"secretos":
			_secretos()
		"escritos":
			_escritos()
		"saber":
			_saber()


static func bajas(id: String) -> int:
	var b: Variant = Sesion.doc("bes")
	return int(b.get(id, 0)) if b is Dictionary else 0


static func lista(k: String) -> Array:
	var s: Variant = Sesion.doc("set")
	return Sesion._l(s, k) if s is Dictionary else []


## Botones de filtro en una tira que se desliza.
func _tira(l: Array, clave: String) -> Control:
	var f := Ui.fil(4)
	var g := ButtonGroup.new()
	for q in l:
		var b := Ui.pestana(q[1], func() -> void:
			_filtro[clave] = q[0]
			_pinta(), g, str(_filtro[clave]) == str(q[0]))
		f.add_child(b)
	var s := Ui.desliza(f, true)
	s.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	s.custom_minimum_size.y = 46
	return s


# ───────────────────────── criaturas y jefes ─────────────────────────
func _criaturas(jefes: bool) -> void:
	var l := []
	var todos := []
	var fi := []
	if jefes:
		for k in ["region", "mazmorra", "mundial", "secreto", "evento", "gremio"]:
			fi.append([k, {"region": "De región", "mazmorra": "De mazmorra", "mundial": "Mundiales", "secreto": "Secretos", "evento": "De evento", "gremio": "De gremio"}[k]])
		todos = Datos.jefes.values()
		l = todos.filter(func(j: Dictionary) -> bool: return j.kind == _filtro.jefes)
	else:
		fi.append(["", "Todas"])
		for r: Dictionary in Datos.regiones:
			fi.append([r.id, r.name])
		todos = Datos.bruto.enemigos.mobs.filter(func(m: Dictionary) -> bool: return not m.get("sub", false) or bajas(m.id) > 0)
		l = todos.filter(func(m: Dictionary) -> bool: return _filtro.bestias == "" or m.reg == _filtro.bestias or m.reg == "todas")
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	var c := Ui.col(8)
	var p := Ui.panel("", c)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(p)
	c.add_child(_tira(fi, "jefes" if jefes else "bestias"))
	var vistos := 0
	for x: Dictionary in todos:
		vistos += 1 if bajas(x.id) > 0 else 0
	c.add_child(Barra.de(vistos, todos.size(), Color("#b98cff"), "%d de %d %s" % [vistos, todos.size(), "jefes vencidos" if jefes else "criaturas descubiertas"], 20))
	var m := HFlowContainer.new()
	m.add_theme_constant_override("h_separation", 8)
	m.add_theme_constant_override("v_separation", 8)
	m.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var k := "jefes" if jefes else "bestias"
	for x: Dictionary in l:
		var q := Carta.new(x)
		q.pressed.connect(func() -> void:
			Sonido.toca("clic")
			_elige(k, x.id))
		m.add_child(q)
		_cartas[x.id] = q
	c.add_child(Ui.desliza(m))
	_der = Ui.col(6)
	var d := Ui.panel("", _der)
	d.custom_minimum_size.x = 456
	f.add_child(d)
	var s: String = _sel.get(k, "")
	if not _cartas.has(s):
		s = ""
		for x: Dictionary in l:
			if bajas(x.id) > 0:
				s = x.id
				break
		if s == "" and l.size():
			s = l[0].id
	if s != "":
		_elige(k, s)


func _elige(k: String, id: String) -> void:
	_sel[k] = id
	for i in _cartas:
		var c: Carta = _cartas[i]
		c.on = i == id
		c.queue_redraw()
	Pantalla.vacia(_der)
	if k == "jefes":
		_jefe(Datos.jefes[id])
	else:
		_bestia(Datos.mobs[id])


func _vitrina(ruta: String, tinte: Color, ve: bool, luz: Color) -> void:
	if ve:
		var v := Vitrina.new()
		v.custom_minimum_size.y = 236
		v.luz = luz
		v.alto = 2.3
		v.criatura(ruta, 2.0, tinte)
		_der.add_child(v)
	else:
		var v := Sombra.new()
		v.custom_minimum_size.y = 236
		_der.add_child(v)


func _elementos(d: Dictionary, l: VBoxContainer) -> void:
	var w: Array = d.weak if d.get("weak") is Array else []
	var r: Dictionary = d.res if d.get("res") is Dictionary else {}
	for q in [["Débil a", w, Ui.BIEN], ["Resiste", r.keys(), Ui.MAL]]:
		if q[1].is_empty():
			continue
		var f := HFlowContainer.new()
		f.add_theme_constant_override("h_separation", 10)
		f.add_child(Ui.t(q[0], 16, q[2], Ui.gorda))
		for e: String in q[1]:
			var x := Ui.fil(4)
			x.add_child(Ui.ico("st_d_" + e if e != "fis" else "st_atk", 22))
			x.add_child(Ui.t(String(Datos.ELEM_N.get(e, e)) + (" %d%%" % int(r[e]) if q[0] == "Resiste" else ""), 16))
			f.add_child(x)
		l.add_child(f)


func _tecnicas(l: VBoxContainer, at: Array) -> void:
	l.add_child(Ui.t("Técnicas", 17, Ui.ORO, Ui.titular))
	var n := []
	for a: Dictionary in at:
		if a.get("name", "") != "" and not n.has(a.name):
			n.append(a.name)
	l.add_child(Ui.parrafo(" · ".join(n), 15, Ui.SUAVE))


func _bestia(m: Dictionary) -> void:
	var n := bajas(m.id)
	var t := Color(1, 1, 1, 0)
	if m.has("tint"):
		t = Color(m.tint)
		t.a = .55
	_vitrina("bicho/" + String(m.model), t, n > 0, Color("#8a6ad0"))
	var reg: String = Datos.reg[m.reg].name if Datos.reg.has(m.reg) else "Todo Ardehm"
	_der.add_child(Ui.t(m.name if n > 0 else "Criatura desconocida", 23, Ui.ORO if n > 0 else Ui.SUAVE, Ui.titular, 1))
	_der.add_child(Ui.t("%s · %s" % [FAM.get(m.fam, m.fam), reg] if n > 0 else reg, 15, Ui.SUAVE, null, 1))
	var l := Ui.col(8)
	if n > 0:
		l.add_child(Ui.parrafo("«%s»" % m.lore, 16, Color("#b9a988"), Ui.cursiva))
		var f := Ui.fil(8)
		f.add_child(Ui.ico("g:calavera", 20, Color("#ffd98a")))
		f.add_child(Ui.t("Has derrotado a %s" % Datos.miles(n), 16, Ui.TXT, Ui.gorda))
		l.add_child(f)
		_elementos(m, l)
		_tecnicas(l, m.attacks if m.get("attacks") is Array else [])
	else:
		l.add_child(Ui.parrafo("Derrota a una para que su página del códice se escriba sola.", 16, Ui.SUAVE))
	_der.add_child(Ui.desliza(l))


func _jefe(b: Dictionary) -> void:
	var n := bajas(b.id)
	var ve: bool = n > 0 or b.kind in ["region", "mundial", "gremio"]
	_vitrina("jefe/" + String(b.model).trim_prefix("j_"), Color(1, 1, 1, 0), ve and b.model != "j_reflejo", Color("#ff7a4a"))
	_der.add_child(Ui.t(b.name if ve else "¿?", 23, Ui.ORO if ve else Ui.SUAVE, Ui.titular, 1))
	var reg: String = Datos.reg[b.reg].name if b.get("reg") != null and Datos.reg.has(b.reg) else ""
	_der.add_child(Ui.t("%s%s" % [TIPO.get(b.kind, ""), " · " + reg if reg != "" else ""], 15, Ui.SUAVE, null, 1))
	var l := Ui.col(8)
	if ve:
		l.add_child(Ui.parrafo("«%s»" % b.lore, 16, Color("#b9a988"), Ui.cursiva))
	if n > 0:
		var f := Ui.fil(8)
		f.add_child(Ui.ico("g:calavera", 20, Color("#ffd98a")))
		f.add_child(Ui.t("Vencido %s" % ("una vez" if n == 1 else "%s veces" % Datos.miles(n)), 16, Ui.TXT, Ui.gorda))
		l.add_child(f)
	if ve or b.kind == "mazmorra":
		l.add_child(Ui.parrafo(b.guide, 16))
	_elementos(b, l)
	if n > 0:
		_tecnicas(l, b.attacks if b.get("attacks") is Array else [])
	var li := []
	var un := lista("unicos")
	for u: Dictionary in Datos.bruto.objetos.uniques:
		if u.src == "boss:" + b.id:
			var e := Rejilla.de_def(u.id, int(u.rar), Sesion.heroe().get("cls", ""))
			e.off = not un.has(u.id)
			li.append(e)
	if not li.is_empty():
		l.add_child(Ui.t("Lo que guarda", 17, Ui.ORO, Ui.titular))
		l.add_child(Premio.fila(li, 58, 6))
	_der.add_child(Ui.desliza(l))


# ───────────────────────── colección ─────────────────────────
func _coleccion() -> void:
	var c := Ui.col(8)
	cuerpo.add_child(Ui.panel("", c))
	var un := lista("unicos")
	c.add_child(_tira([["unicos", "Objetos con nombre"], ["ancestral", "Ancestrales"], ["conjuntos", "Conjuntos"]], "coleccion"))
	var cl: String = Sesion.heroe().get("cls", "")
	if _filtro.coleccion == "conjuntos":
		var hay := 0
		var tot := 0
		var l := Ui.col(8)
		for s: Dictionary in Datos.bruto.objetos.sets:
			var li := []
			var n := 0
			for o: Dictionary in Datos.bruto.objetos.set_items:
				if o.set == s.id:
					var e := Rejilla.de_def(o.id, int(o.rar), cl)
					e.off = not un.has(o.id)
					n += 0 if e.off else 1
					li.append(e)
			hay += n
			tot += li.size()
			var f := Ui.fil(12)
			var t := Ui.col(0)
			t.custom_minimum_size.x = 330
			t.add_child(Ui.t(s.name, 18, Color("#8fe39a") if n > 0 else Ui.TXT, Ui.titular))
			var q := "%s · %d de %d piezas" % [Datos.clases[s.cls].name if s.get("cls") != null and s.cls != "" else {"tela": "Tela", "ligera": "Ligera", "media": "Media", "pesada": "Pesada"}.get(s.get("type", ""), "Cualquier clase"), n, li.size()]
			t.add_child(Ui.t(q, 15, Ui.SUAVE))
			t.add_child(Ui.parrafo(Fichas.procede(s.src), 14, Ui.TENUE))
			f.add_child(t)
			var r := Premio.fila(li, 58, 0)
			r.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			r.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			f.add_child(r)
			l.add_child(Ui.panel("PFila", f))
		c.add_child(Barra.de(hay, tot, Color("#8fe39a"), "%d de %d piezas de conjunto" % [hay, tot], 20))
		c.add_child(Ui.desliza(l))
		return
	var an: bool = _filtro.coleccion == "ancestral"
	var li := []
	var n := 0
	for u: Dictionary in Datos.bruto.objetos.uniques:
		if (int(u.rar) >= 6) == an:
			var e := Rejilla.de_def(u.id, int(u.rar), cl)
			e.off = not un.has(u.id)
			n += 0 if e.off else 1
			li.append(e)
	li.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(Datos.objetos[a.it].ilvl) < float(Datos.objetos[b.it].ilvl))
	c.add_child(Barra.de(n, li.size(), Datos.rareza_c(6 if an else 4), "%d de %d %s" % [n, li.size(), "reliquias ancestrales" if an else "objetos con nombre propio"], 20))
	c.add_child(Ui.parrafo("Las armas que forjó el propio Vharn. Cada una que aparece recibe un número de serie único en todo Ardehm." if an else "Toca cualquiera para saber qué hace y dónde encontrarlo, aunque todavía no sea tuyo.", 15, Ui.SUAVE))
	var g := Rejilla.new(92 if an else 78, 0)
	g.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	g.pon(li)
	g.toca.connect(func(i: int) -> void: Fichas.cosa(li[i]))
	c.add_child(Ui.desliza(g))


# ───────────────────────── secretos ─────────────────────────
func _secretos() -> void:
	var c := Ui.col(8)
	cuerpo.add_child(Ui.panel("", c))
	var n := 0
	var m := Ui.malla(2, 10, 10)
	m.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var lv := float(Sesion.heroe().get("lvl", 1))
	for r: Dictionary in Datos.regiones:
		var ha := lista("s_" + r.id)
		var v := Ui.col(5)
		var f := Ui.fil(8)
		f.add_child(Ui.t(r.name, 19, Ui.ORO, Ui.titular))
		f.add_child(Ui.hueco())
		f.add_child(Ui.t("%d/%d" % [ha.size(), r.secrets.size()], 17, Ui.BIEN if ha.size() >= r.secrets.size() else Ui.SUAVE, Ui.gorda))
		v.add_child(f)
		var ab: bool = lv >= float(r.lvl[0]) or int(Sesion.heroe().get("pr", 0)) > 0
		for s: Dictionary in r.secrets:
			var si := ha.has(s.id)
			n += 1 if si else 0
			var q := Ui.fil(8)
			q.add_child(Ui.ico("g:ok" if si else "g:secreto" if ab else "g:candado", 22, Ui.BIEN if si else Color("#b48cff") if ab else Color("#5a5f70")))
			var t := Ui.col(-2)
			t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			t.add_child(Ui.t(s.name if ab or si else "¿?", 16, Ui.TXT if si else Ui.SUAVE, Ui.gorda))
			t.add_child(Ui.parrafo(s.hint if ab or si else "Llega a esta región para oír los rumores.", 14, Ui.TENUE if si else Color("#b9a988"), Ui.cursiva))
			q.add_child(t)
			v.add_child(q)
		var p := Ui.panel("Hundido", v)
		p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		m.add_child(p)
	c.add_child(Barra.de(n, Datos.secretos.size(), Color("#b48cff"), "%d de %d secretos resueltos" % [n, Datos.secretos.size()], 20))
	c.add_child(Ui.desliza(m))


# ───────────────────────── escritos ─────────────────────────
func _escritos() -> void:
	var c := Ui.col(8)
	cuerpo.add_child(Ui.panel("", c))
	var pa := lista("paginas")
	var hay := 0
	var tot := 0
	var m := Ui.malla(3, 10, 10)
	m.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var P: GDScript = load("res://guiones/pantallas/pagina.gd")
	for r: Dictionary in Datos.regiones:
		for s: Dictionary in r.secrets:
			if s.kind != "leer":
				continue
			var b: Dictionary = P.libro(s.id)
			if b.is_empty():
				continue
			var t: int = b.pages.size()
			var n := 0
			var primera := -1
			for i in t:
				if pa.has("%s:%d" % [s.id, i]):
					n += 1
					if primera < 0:
						primera = i
			hay += n
			tot += t
			var x := Libro.new(b.name, r.name, n, t)
			x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			x.pressed.connect(func() -> void:
				Sonido.toca("clic")
				if primera >= 0:
					Ui.abre("pagina", {"id": s.id, "n": primera, "lee": true})
				else:
					Ui.aviso(s.hint, "secreto"))
			m.add_child(x)
	c.add_child(Barra.de(hay, tot, Color("#d9b27a"), "%d de %d páginas encontradas" % [hay, tot], 20))
	c.add_child(Ui.desliza(m))


# ───────────────────────── saber ─────────────────────────
func _saber() -> void:
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	var a := Ui.col(6)
	var p := Ui.panel("", a)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(p)
	a.add_child(Ui.t("Estados", 20, Ui.ORO, Ui.titular))
	var l := Ui.col(4)
	for e: Dictionary in Datos.estados.values():
		var q := Ui.fil(10)
		q.add_child(Ui.ico("es_" + e.id if Ui.hay("es_" + e.id) else "g:st_" + e.id, 36))
		var t := Ui.col(-2)
		t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		t.alignment = BoxContainer.ALIGNMENT_CENTER
		t.add_child(Ui.t(e.name, 17, Color(e.get("color", "#ffffff")).lerp(Color.WHITE, .25), Ui.gorda))
		t.add_child(Ui.parrafo(e.get("desc", ""), 15, Ui.SUAVE))
		q.add_child(t)
		l.add_child(q)
	a.add_child(Ui.desliza(l))
	var b := Ui.col(6)
	var z := Ui.panel("", b)
	z.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(z)
	b.add_child(Ui.t("Consejos de veterano", 20, Ui.ORO, Ui.titular))
	var v := Ui.col(9)
	for s: String in Datos.consejos:
		var q := Ui.fil(10)
		var i := Ui.ico("g:estrella", 18, Color("#d9a95a"))
		i.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		q.add_child(i)
		q.add_child(Ui.parrafo(s, 16))
		v.add_child(q)
	b.add_child(Ui.desliza(v))


## Retrato de una criatura; en sombra si aún no se conoce.
class Carta extends BaseButton:
	var d := {}
	var on := false
	var n := 0
	var ve := false

	func _init(x: Dictionary) -> void:
		d = x
		custom_minimum_size = Vector2(114, 134)
		focus_mode = Control.FOCUS_NONE
		mouse_filter = Control.MOUSE_FILTER_PASS
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		var b: Variant = Sesion.doc("bes")
		n = int(b.get(x.id, 0)) if b is Dictionary else 0
		ve = n > 0 or x.get("kind", "") in ["region", "mundial", "gremio"]
		if ve:
			var c := Cara.de("r_" + String(x.id), 82, Color("#d9a95a") if n > 0 else Color("#5a5f70"))
			c.apagada = n == 0
			c.position = Vector2(16, 8)
			c.size = Vector2(82, 82)
			add_child(c)

	func _draw() -> void:
		Ui.nueve(get_canvas_item(), "fila_on" if on else "fila", Rect2(Vector2.ZERO, size))
		var c := Vector2(size.x / 2, 49)
		if not ve:
			draw_circle(c, 39, Color(.02, .02, .05))
			draw_arc(c, 39, 0, TAU, 48, Color("#3d4152"), 2.4, true)
			Ui.escribe(self, Ui.titular, c + Vector2(0, 13), "?", 38, Color("#4d5268"), 1, 3)
		var s: String = d.name if ve else "Sin descubrir"
		var y := 107.0
		var l := _parte(s, size.x - 10, 13)
		if l.size() == 1:
			y += 7
		for t: String in l:
			Ui.escribe(self, Ui.letra, Vector2(c.x, y), t, 13, Ui.TXT if n > 0 else Ui.TENUE, 1, 3)
			y += 15
		if n > 0:
			var q := Datos.corto(n)
			var w := Ui.gorda.get_string_size(q, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
			var r := Rect2(size.x - w - 14, 5, w + 9, 19)
			draw_rect(r, Color(0, 0, 0, .7))
			Ui.escribe(self, Ui.gorda, Vector2(r.get_center().x, 20), q, 14, Ui.ORO, 1, 2)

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
		if o.size() > 2:
			o = [o[0], o[1] + "…"]
		return o


## Hueco de lo desconocido.
class Sombra extends Control:
	func _draw() -> void:
		var c := size / 2
		Ui.dibuja(self, "brillo", Rect2(c - Vector2(150, 130), Vector2(300, 260)), Color(.4, .3, .7, .25))
		Ui.escribe(self, Ui.titular, c + Vector2(0, 44), "?", 130, Color(.36, .32, .5, .9), 1, 6)


## Un libro del códice.
class Libro extends BaseButton:
	var t := ""
	var s := ""
	var n := 0
	var m := 1

	func _init(a: String, b: String, c: int, d: int) -> void:
		t = a
		s = b
		n = c
		m = d
		custom_minimum_size = Vector2(300, 128)
		focus_mode = Control.FOCUS_NONE
		mouse_filter = Control.MOUSE_FILTER_PASS
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _draw() -> void:
		Ui.nueve(get_canvas_item(), "fila_on" if n >= m else "fila", Rect2(Vector2.ZERO, size))
		var q := Rect2(16, 26, 74, 74)
		if n > 0:
			Ui.dibuja(self, "brillo", q.grow(24), Color(1, .75, .4, .35))
		Ui.dibuja(self, "g:libro", q, Color("#e2b877") if n > 0 else Color("#4b4f60"))
		Ui.escribe(self, Ui.titular, Vector2(106, 48), t if n > 0 else "Escrito perdido", 18, Ui.ORO if n > 0 else Ui.SUAVE, 0, 4)
		Ui.escribe(self, Ui.letra, Vector2(106, 70), s, 15, Ui.SUAVE, 0, 3)
		for i in m:
			var r := Rect2(106 + i * 24, 84, 18, 22)
			draw_rect(r, Color("#e8cf9c") if i < n else Color(.12, .12, .18))
			draw_rect(r, Color("#6b4a28") if i < n else Color("#3d4152"), false, 1.2)
