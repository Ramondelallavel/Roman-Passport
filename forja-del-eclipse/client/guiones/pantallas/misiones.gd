extends Pantalla
## Diario: historia y encargos en curso, tareas diarias y semanales, las del gremio y los logros.

const VER := [["diario", "Diario", "g:mision"], ["dia", "Diarias", "g:calendario"], ["sem", "Semanales", "g:reloj"], ["gremio", "Gremio", "g:gremio"], ["logros", "Logros", "g:trofeo"]]
const XP := {"principal": .35, "secundaria": .22, "diaria": .05, "semanal": .2}
const ORO := {"principal": 22.0, "secundaria": 16.0, "diaria": 14.0, "semanal": 80.0}

var _ver := "diario"
var _sel := ""
var _cat := "Por reclamar"
var _tabs: HBoxContainer
var _reloj: Label
var _t := 0.0


## Oro y experiencia fijos de una misión, con la misma cuenta que hace el servidor.
static func paga(tipo: String, l: int) -> Dictionary:
	var g: float = floorf((2.0 + .72 * l + .006 * l * l) * float(ORO.get(tipo, 14.0)))
	return {"cur": {"oro": g}, "xp": floorf(Progreso.xp_para(l) * float(XP.get(tipo, .2)))}


static func con_paga(q: Dictionary) -> Array:
	var r: Dictionary = (q.get("rew", {}) as Dictionary).duplicate(true) if q.get("rew") is Dictionary else {}
	var p := paga(q.type, maxi(1, int(q.lvl)))
	r.xp = float(r.get("xp", 0)) + p.xp
	var c: Dictionary = r.get("cur", {}) if r.get("cur") is Dictionary else {}
	c = c.duplicate()
	c.oro = float(c.get("oro", 0)) + p.cur.oro
	r.cur = c
	return Premio.lista(r)


func monta() -> void:
	titulo = "Misiones"
	super()
	_tabs = pestanas(VER, _ver, func(k: String) -> void:
		_ver = k
		_pinta())
	cabecera.add_child(_tabs)
	cabecera.move_child(_tabs, 2)


func abre(a: Dictionary) -> void:
	_ver = a.get("ver", _ver)
	if a.has("id"):
		_sel = a.id
	for b in _tabs.get_children():
		b.set_pressed_no_signal(b.get_meta("clave") == _ver)
	_pinta()


func refresca(q: Dictionary) -> void:
	if q.is_empty() or q.has("doc") or q.has("ch") or q.has("gremio"):
		_pinta()


func _process(d: float) -> void:
	_t += d
	if _t > 1.0:
		_t = 0.0
		if is_instance_valid(_reloj) and is_visible_in_tree():
			_reloj.text = _falta()


func _pinta() -> void:
	Pantalla.vacia(cuerpo)
	_reloj = null
	for b: Button in _tabs.get_children():
		var n := 0
		match String(b.get_meta("clave")):
			"diario":
				for q in Progreso.activas(Sesion.heroe()):
					n += 1 if Progreso.estado(q, Sesion.heroe()) == "lista" else 0
			"dia", "sem":
				for x in Progreso.tareas(b.get_meta("clave")):
					n += 1 if x[2] == 1 else 0
			"logros":
				n = _reclamables().size()
		_punto(b, n)
	match _ver:
		"diario":
			_diario()
		"dia", "sem":
			_tareas()
		"gremio":
			_gremio()
		"logros":
			_logros()


## Globo rojo con cuántas cosas esperan en esa pestaña.
func _punto(b: Button, n: int) -> void:
	for c in b.get_children():
		if c is Globo:
			c.queue_free()
	if n > 0:
		b.add_child(Globo.new(n))


class Globo extends Control:
	var n := 0

	func _init(k: int) -> void:
		n = k
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	func _draw() -> void:
		Ui.globo(self, Vector2(size.x - 9, 8), n)


# ───────────────────────── diario ─────────────────────────
func _diario() -> void:
	var h := Sesion.heroe()
	if h.is_empty():
		cuerpo.add_child(Ui.t("Crea antes un héroe", 20, Ui.SUAVE, null, 1))
		return
	var act := Progreso.activas(h)
	var lib := []
	for id in Datos.misiones:
		var q: Dictionary = Datos.misiones[id]
		if Progreso.estado(q, h) == "libre" and float(q.lvl) >= float(h.lvl) - 25:
			lib.append(q)
	lib.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.lvl) > float(b.lvl) if a.type == b.type else a.type == "principal")
	var ids := act.map(func(q: Dictionary) -> String: return q.id) + lib.map(func(q: Dictionary) -> String: return q.id)
	if not ids.has(_sel):
		_sel = ids[0] if ids.size() else ""
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	var l := Ui.col(5)
	var p := Ui.panel("", Ui.desliza(l))
	p.custom_minimum_size.x = 440
	f.add_child(p)
	l.add_child(Ui.t("En curso (%d de 25)" % act.size(), 17, Ui.ORO, Ui.titular))
	for q in act:
		l.add_child(_renglon(q, h))
	if act.is_empty():
		l.add_child(Ui.parrafo("No tienes ninguna misión en curso.", 16, Ui.SUAVE))
	if not lib.is_empty():
		l.add_child(Ui.hueco(0, 4))
		l.add_child(Ui.t("Alguien te busca", 17, Ui.ORO, Ui.titular))
		for q in lib.slice(0, 30):
			l.add_child(_renglon(q, h))
	var d := Ui.col(8)
	var q := Ui.panel("", d)
	q.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(q)
	if _sel == "":
		d.add_child(Ui.hueco())
		d.add_child(Ui.t("Todo el mundo está servido… por ahora.", 20, Ui.SUAVE, Ui.cursiva, 1))
		d.add_child(Ui.hueco())
	else:
		_ficha(d, Datos.misiones[_sel], h)


func _renglon(q: Dictionary, h: Dictionary) -> Control:
	var e := Progreso.estado(q, h)
	var f := Ui.fil(9)
	f.add_child(Ui.ico("g:corona" if q.type == "principal" else "g:mision", 26, Ui.BIEN if e == "lista" else Ui.ORO if q.type == "principal" else Color("#9fc0f0")))
	var c := Ui.col(-3)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.add_child(Ui.t(q.name, 17, Ui.TXT, Ui.gorda))
	var s: String = "%s · nivel %d" % [Datos.reg[q.reg].name, int(q.lvl)]
	if e == "lista":
		s = "¡Lista para cobrar!"
	elif e == "activa":
		var li := Progreso.lineas(q, h)
		for x in li:
			if x[1] < x[2]:
				s = "%s  %s/%s" % [x[0], Datos.corto(x[1]), Datos.corto(x[2])]
				break
	c.add_child(Ui.t(s, 14, Ui.BIEN if e == "lista" else Ui.SUAVE))
	f.add_child(c)
	if Config.v("sigue") == q.id:
		f.add_child(Ui.ico("g:diana", 20, Ui.ORO))
	var b := Button.new()
	b.theme_type_variation = "Fila"
	b.toggle_mode = true
	b.button_pressed = q.id == _sel
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_filter = Control.MOUSE_FILTER_PASS
	b.pressed.connect(func() -> void:
		Sonido.toca("clic")
		_sel = q.id
		_pinta())
	return Contiene.new(b, f, Vector4(9, 4, 9, 4))


static func de_npc(id: String) -> Dictionary:
	for r: Dictionary in Datos.regiones:
		for n: Dictionary in r.npcs:
			if n.id == id:
				return n
	return {}


func _ficha(d: VBoxContainer, q: Dictionary, h: Dictionary) -> void:
	var e := Progreso.estado(q, h)
	var n := de_npc(q.npc)
	var f := Ui.fil(14)
	f.add_child(Cara.de("r_n_" + String(n.get("model", "guardia")), 92, Color("#d9a95a")))
	var c := Ui.col(0)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	c.add_child(Ui.parrafo(q.name, 25, Ui.ORO, Ui.titular))
	c.add_child(Ui.t("%s · %s" % [n.get("name", ""), Datos.reg[q.reg].name], 16, Ui.SUAVE))
	c.add_child(Ui.t("%s · nivel %d" % ["Historia principal" if q.type == "principal" else "Encargo", int(q.lvl)], 15, Ui.TENUE))
	f.add_child(c)
	d.add_child(f)
	var l := Ui.col(9)
	if q.type == "principal" and int(q.i) == 1:
		var ca: Dictionary = Datos.capitulos.get(q.reg, {})
		if ca.has("intro"):
			l.add_child(Ui.t("Capítulo " + String(ca.name), 17, Ui.LILA, Ui.titular))
			l.add_child(Ui.parrafo(ca.intro, 16, Ui.SUAVE, Ui.cursiva))
	l.add_child(Ui.parrafo("«%s»" % (q.done if e == "lista" else q.text), 18, Ui.TXT, Ui.cursiva))
	l.add_child(Ui.divisor())
	l.add_child(Ui.t("Objetivos", 18, Ui.ORO, Ui.titular))
	for x in Progreso.lineas(q, h):
		var g := Ui.fil(10)
		var ya: bool = x[1] >= x[2]
		g.add_child(Ui.ico("g:ok" if ya else "g:diana", 22, Ui.BIEN if ya else Ui.SUAVE))
		var t := Ui.parrafo(x[0], 17, Ui.BIEN if ya else Ui.TXT)
		t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		g.add_child(t)
		if x[2] > 1:
			g.add_child(Barra.de(x[1], x[2], Ui.BIEN if ya else Color("#5a8fe0"), "%s / %s" % [Datos.corto(x[1]), Datos.corto(x[2])], 20, 170))
		l.add_child(g)
	l.add_child(Ui.t("Recompensa", 18, Ui.ORO, Ui.titular))
	l.add_child(Premio.fila(con_paga(q), 60, 9))
	d.add_child(Ui.desliza(l))
	var b := Ui.fil(8)
	d.add_child(b)
	match e:
		"lista":
			_bot(b, "Cobrar", "verde", func() -> void: _cobra(q), "g:regalo")
		"activa":
			_bot(b, "Ir", "oro", func() -> void: Viaje.hacia(Viaje.falta(q, h), q.reg), "g:brujula")
			var s: bool = Config.v("sigue") == q.id
			_bot(b, "Dejar de seguir" if s else "Seguir", "azul", func() -> void:
				Config.pon("sigue", "" if s else q.id)
				Ui.aviso("Se muestra siempre la historia principal" if s else "La verás destacada durante la aventura", "aviso")
				_pinta(), "g:diana")
			if q.type != "principal":
				_bot(b, "Abandonar", "rojo", func() -> void:
					if await Ui.pregunta("Abandonar misión", "Perderás lo que llevas hecho en [b]%s[/b]. Podrás volver a aceptarla." % q.name, ["Abandonar", "Seguir con ella"], ["rojo", "gris"]) == 0:
						if await Ui.opera("mision_deja", {"h": h.id, "id": q.id}) != null:
							_pinta())
		"libre":
			_bot(b, "Aceptar", "oro", func() -> void:
				if await Ui.opera("mision_acepta", {"h": h.id, "id": q.id}) != null:
					Sonido.toca("mision")
					_pinta(), "g:ok")
			_bot(b, "Hablar en persona", "azul", func() -> void: Viaje.a({"modo": "region", "ref": q.reg, "dif": 0}), "g:chat")


func _bot(b: HBoxContainer, t: String, e: String, cb: Callable, ic := "") -> void:
	var x := Ui.b(t, e, cb, 19, ic)
	x.custom_minimum_size.y = 56
	x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.add_child(x)


func _cobra(q: Dictionary) -> void:
	var r: Variant = await Ui.opera("mision_cobra", {"h": Sesion.heroe().id, "id": q.id})
	if r == null:
		return
	Sonido.toca("mision")
	if Config.v("sigue") == q.id:
		Config.pon("sigue", "")
	if is_inside_tree():
		_sel = ""
		_pinta()


# ───────────────────────── tareas diarias y semanales ─────────────────────────
func _falta() -> String:
	return "Se renuevan en %s" % Datos.tiempo(falta_dia() if _ver == "dia" else falta_sem())


## Segundos hasta el cambio de día del juego (04:00 UTC) y de semana (lunes a la misma hora).
static func falta_dia() -> float:
	return 86400.0 - fposmod(Sesion.ahora() - 4 * 3600.0, 86400.0)


static func falta_sem() -> float:
	return 604800.0 - fposmod(Sesion.ahora() - 4 * 3600.0 - 4 * 86400.0, 604800.0)


func _tareas() -> void:
	var dia := _ver == "dia"
	var l := Progreso.tareas(_ver)
	var h := Sesion.heroe()
	var lv := maxi(1, int(h.get("lvl", 1)))
	var hechas := l.filter(func(x: Array) -> bool: return x[2] > 0).size()
	var cobr := l.filter(func(x: Array) -> bool: return x[2] == 1).size()
	var c := Ui.col(10)
	cuerpo.add_child(c)
	# cabecera con el premio por completarlas todas
	var f := Ui.fil(16)
	var a := Ui.col(4)
	a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	a.add_child(Ui.t("Tareas del día" if dia else "Tareas de la semana", 22, Ui.ORO, Ui.titular))
	a.add_child(Barra.de(hechas, maxi(1, l.size()), Ui.BIEN, "%d de %d completadas" % [hechas, l.size()], 22))
	_reloj = Ui.t(_falta(), 15, Ui.SUAVE)
	a.add_child(_reloj)
	f.add_child(a)
	var tod: Dictionary = {"chest": "oro", "mat": {"tomo_habilidad": 1}} if dia else {"chest": "semanal", "mat": {"llave_eclipse": 2, "carbon_estelar": 1}}
	var g := Ui.col(2)
	var ya: Variant = Sesion.doc(_ver)
	var fin: bool = ya is Dictionary and ya.get("f", false)
	g.add_child(Ui.t("Premio cobrado" if fin else "Si las completas todas", 15, Ui.BIEN if fin else Ui.SUAVE, null, 1))
	g.add_child(Premio.fila(Premio.lista(tod), 60))
	f.add_child(g)
	if cobr > 0:
		var b := Ui.b("Cobrar todo", "verde", func() -> void: _cobra_tarea("*"), 19, "g:regalo")
		b.custom_minimum_size = Vector2(190, 56)
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		f.add_child(b)
	c.add_child(Ui.panel("", f))
	var m := Ui.malla(2, 10, 10)
	var cambia: bool = dia and ya is Dictionary and int(ya.get("c", 0)) < 1
	for x: Array in l:
		m.add_child(_tarea(x, lv, cambia))
	var s := Ui.desliza(m)
	c.add_child(s)
	if l.is_empty():
		c.add_child(Ui.t("Las tareas llegarán con el próximo amanecer", 18, Ui.SUAVE, null, 1))


func _tarea(x: Array, lv: int, cambia: bool) -> Control:
	var t: Dictionary = x[0]
	var dia := _ver == "dia"
	var c := Ui.col(5)
	var f := Ui.fil(8)
	var n := Ui.t(t.name, 18, Ui.ORO if x[2] < 2 else Ui.TENUE, Ui.titular)
	n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(n)
	if x[2] == 0 and cambia:
		var r := Ui.bi("g:ciclo", func() -> void:
			if await Ui.pregunta("Cambiar de tarea", "Puedes cambiar una tarea al día por otra distinta. ¿Cambiar «%s»?" % t.name, ["Cambiar", "Dejarla"], ["azul", "gris"]) == 0:
				if await Ui.opera("tarea_cambia", {"id": t.id}) != null:
					_pinta(), 38)
		f.add_child(r)
	c.add_child(f)
	c.add_child(Ui.parrafo(Progreso.texto_tarea(t), 16, Ui.TXT if x[2] < 2 else Ui.TENUE))
	c.add_child(Barra.de(minf(x[1], t.obj.n), t.obj.n, Ui.BIEN if x[2] > 0 else Color("#5a8fe0"), "%s / %s" % [Datos.corto(minf(x[1], t.obj.n)), Datos.corto(t.obj.n)], 18))
	var tipo := "diaria" if dia else "semanal"
	var pa := paga(tipo, lv)
	var r := {"xp": pa.xp, "cur": {"oro": pa.cur.oro, "gemas": 4 if dia else 20}, "sxp": Datos.econ.season.xpsrc[tipo]}
	if not dia:
		r.cur.sellos = 40
	if Sesion.E.get("gremio") is Dictionary:
		r.cur.emblemas = 15 if dia else 80
	var g := Ui.fil(8)
	g.add_child(Premio.fila(Premio.lista(r), 46))
	g.add_child(Ui.hueco())
	match int(x[2]):
		0:
			g.add_child(_peq("Ir", "azul", func() -> void: Viaje.hacia(t.obj)))
		1:
			g.add_child(_peq("Cobrar", "verde", func() -> void: _cobra_tarea(t.id)))
		2:
			g.add_child(Ui.ico("g:ok", 26, Ui.BIEN))
			g.add_child(Ui.t("Cobrada", 16, Ui.BIEN))
	c.add_child(g)
	var p := Ui.panel("Hundido" if x[2] == 2 else "", c)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return p


func _peq(t: String, e: String, cb: Callable) -> Button:
	var b := Ui.b(t, e, cb, 17)
	b.custom_minimum_size = Vector2(108, 46)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return b


func _cobra_tarea(id: String) -> void:
	if await Ui.opera("tarea_cobra", {"id": id}) != null:
		Sonido.toca("oro")
		if is_inside_tree():
			_pinta()


# ───────────────────────── gremio ─────────────────────────
func _gremio() -> void:
	var g: Variant = Sesion.E.get("gremio")
	var c := Ui.col(10)
	cuerpo.add_child(c)
	if not g is Dictionary:
		var p := Ui.col(12)
		p.alignment = BoxContainer.ALIGNMENT_CENTER
		p.add_child(Ui.hueco())
		p.add_child(Ui.t("Todavía no perteneces a ningún gremio", 24, Ui.ORO, Ui.titular, 1))
		var t := Ui.parrafo("Los gremios comparten tareas semanales, cazas contra jefes gigantes, guerras y mejoras para todos sus miembros.", 18, Ui.SUAVE)
		t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		p.add_child(t)
		var b := Ui.b("Buscar gremio", "oro", func() -> void: Ui.abre("gremio"), 20, "g:gremio")
		b.custom_minimum_size = Vector2(280, 60)
		b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		p.add_child(b)
		p.add_child(Ui.hueco())
		c.add_child(Ui.panel("", p))
		(c.get_child(0) as Control).size_flags_vertical = Control.SIZE_EXPAND_FILL
		return
	var ta: Variant = g.get("tar")
	var m := Ui.malla(2, 10, 10)
	if ta is Dictionary:
		for x: Dictionary in Sesion._l(ta, "l"):
			var t: Dictionary = Datos.tareas.get(x.id, {})
			if t.is_empty():
				continue
			var meta := float(g.metas.get(x.id, t.obj.n))
			var k := Ui.col(6)
			k.add_child(Ui.t(t.name, 18, Ui.ORO, Ui.titular))
			k.add_child(Ui.parrafo(String(t.text).replace("{n}", Datos.miles(meta)), 16))
			var ya := int(x.h) > 0
			k.add_child(Barra.de(minf(x.p, meta), meta, Ui.BIEN if ya else Color("#b98cff"), "¡Conseguida entre todos!" if ya else "%s / %s" % [Datos.corto(x.p), Datos.corto(meta)], 20))
			var f := Ui.fil(6)
			f.add_child(Ui.hueco())
			if not ya:
				f.add_child(_peq("Ir", "azul", func() -> void: Viaje.hacia(t.obj)))
			k.add_child(f)
			var p := Ui.panel("", k)
			p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			m.add_child(p)
	c.add_child(Ui.t("Lo que hace cada miembro cuenta para todos. Los premios llegan por correo a quien haya participado.", 16, Ui.SUAVE))
	c.add_child(Ui.desliza(m))


# ───────────────────────── logros ─────────────────────────
static func _log(id: String) -> int:
	var l: Variant = Sesion.doc("log")
	return int(l.get(id, 0)) if l is Dictionary else 0


static func _reclamables() -> Array:
	return Datos.logros.values().filter(func(a: Dictionary) -> bool: return _log(a.id) == 1)


func _logros() -> void:
	var todos: Array = Datos.logros.values()
	var cats := ["Por reclamar"]
	var cu := {}
	for a: Dictionary in todos:
		if not cats.has(a.cat):
			cats.append(a.cat)
		var k: Array = cu.get(a.cat, [0, 0])
		k[1] += 1
		k[0] += 1 if _log(a.id) > 0 else 0
		cu[a.cat] = k
	var re := _reclamables()
	if _cat == "Por reclamar" and re.is_empty():
		_cat = cats[1]
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	var l := Ui.col(4)
	var g := ButtonGroup.new()
	for c: String in cats:
		var b := Button.new()
		b.theme_type_variation = "Fila"
		b.toggle_mode = true
		b.button_group = g
		b.button_pressed = c == _cat
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_filter = Control.MOUSE_FILTER_PASS
		b.pressed.connect(func() -> void:
			Sonido.toca("pestana")
			_cat = c
			_pinta())
		var x := Ui.fil(8)
		var n := Ui.t(c, 17, Ui.TXT, Ui.gorda)
		n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		x.add_child(n)
		if c == "Por reclamar":
			x.add_child(Ui.t(str(re.size()), 17, Ui.BIEN if re.size() else Ui.TENUE, Ui.gorda))
		else:
			x.add_child(Ui.t("%d/%d" % cu[c], 15, Ui.SUAVE))
		l.add_child(Contiene.new(b, x, Vector4(12, 7, 12, 7)))
	var p := Ui.panel("", Ui.desliza(l))
	p.custom_minimum_size.x = 290
	f.add_child(p)
	var d := Ui.col(8)
	d.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(d)
	var ca := Ui.fil(12)
	var he := todos.filter(func(a: Dictionary) -> bool: return _log(a.id) > 0).size()
	var ba := Barra.de(he, todos.size(), Ui.ORO, "%d de %d logros" % [he, todos.size()], 24)
	ba.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ba.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	ca.add_child(ba)
	if re.size() > 0:
		ca.add_child(_peq("Reclamar todo", "verde", func() -> void:
			if await Ui.opera("logro", {"id": "*"}) != null:
				Sonido.toca("oro")
				if is_inside_tree():
					_pinta()))
		(ca.get_child(-1) as Control).custom_minimum_size.x = 170
	d.add_child(ca)
	var li: Array = re if _cat == "Por reclamar" else todos.filter(func(a: Dictionary) -> bool: return a.cat == _cat)
	li.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var x: int = [1, 0, 2][_log(a.id)]
		var y: int = [1, 0, 2][_log(b.id)]
		return x < y)
	# de cada familia solo se enseña el siguiente escalón que falta
	var vis := []
	var fam := {}
	for a: Dictionary in li:
		var e := _log(a.id)
		if e == 0:
			if fam.has(a.stat):
				continue
			fam[a.stat] = 1
		vis.append(a)
	var v := Ui.col(6)
	for a: Dictionary in vis:
		v.add_child(_logro(a))
	var s := Ui.desliza(v)
	var q := Ui.panel("", s)
	q.size_flags_vertical = Control.SIZE_EXPAND_FILL
	d.add_child(q)


## Valor actual de lo que mide un logro.
static func medida(st: String) -> float:
	var s: Variant = Sesion.doc("st")
	return float(s.get(st, 0)) if s is Dictionary else 0.0


func _logro(a: Dictionary) -> Control:
	var e := _log(a.id)
	var f := Ui.fil(12)
	f.add_child(Ui.ico("g:trofeo", 36, [Color("#56607a"), Ui.ORO, Color("#c9a45c")][e]))
	var c := Ui.col(-1)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.add_child(Ui.t(a.name, 18, Ui.TXT if e < 2 else Ui.SUAVE, Ui.gorda))
	c.add_child(Ui.parrafo(a.desc, 15, Ui.SUAVE))
	if e == 0 and float(a.n) > 1:
		var m := medida(a.stat)
		c.add_child(Barra.de(minf(m, a.n), a.n, Color("#5a8fe0"), "%s / %s" % [Datos.corto(minf(m, a.n)), Datos.corto(a.n)], 16))
	f.add_child(c)
	f.add_child(Premio.fila(Premio.lista(a.get("rew")), 46))
	if e == 1:
		f.add_child(_peq("Reclamar", "verde", func() -> void:
			if await Ui.opera("logro", {"id": a.id}) != null:
				Sonido.toca("oro")
				if is_inside_tree():
					_pinta()))
	elif e == 2:
		f.add_child(Ui.ico("g:ok", 26, Ui.BIEN))
	return Ui.panel("PFilaOn" if e == 1 else "PFila", f)
