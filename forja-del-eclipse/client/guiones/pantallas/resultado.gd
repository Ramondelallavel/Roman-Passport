extends Pantalla
## Final de una partida: desenlace, marca, botín y actuación de cada uno. En el Coliseo, el podio y la valoración.

const MOTIVO := {"tiempo": "El tiempo se ha agotado", "caidos": "Todo el grupo ha caído", "victoria": "", "abandono": "El rival se ha retirado", "puntos": "", "limite": "El tiempo se ha agotado", "retirada": "Te has retirado"}
const MEDALLA := ["", "Medalla de bronce", "Medalla de plata", "Medalla de oro"]
const MED_C := [Color.WHITE, Color("#d08a52"), Color("#cfd8e6"), Color("#ffd24a")]

var f := {}
var destino := {}
var _col: VBoxContainer


func _init() -> void:
	super()
	opaca = false
	monedas = []


func monta() -> void:
	titulo = ""
	super()
	cabecera.hide()
	_col = Ui.col(8)
	cuerpo.add_child(_col)


func vuelve() -> bool:
	return true


func abre(a: Dictionary) -> void:
	f = a.get("fin", {})
	destino = a.get("destino", {})
	var gana: bool = f.get("ok", false)
	Pantalla.vacia(_col)
	var t := Titulo.new(gana, _titulo(), _sub(), int(f.get("medal", 0)))
	_col.add_child(t)
	var c := Ui.fil(12)
	c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_col.add_child(c)
	if f.get("modo", "") == "jcj":
		_jcj(c)
	else:
		_botin(c)
		_grupo(c)
	if f.get("perdido", false):
		var p := Ui.fil(8)
		p.add_child(Ui.ico("g:info", 24, Ui.ORO))
		p.add_child(Ui.parrafo("El servidor aún no ha podido confirmar el guardado de esta partida y lo está reintentando. Si al volver al campamento falta algo, espera un momento y entra de nuevo.", 15, Ui.ORO))
		_col.add_child(Ui.panel("Hundido", p))
	_col.add_child(_botones())
	get_tree().create_timer(3.4).timeout.connect(_calma)
	# entra con un suave fundido
	modulate.a = 0
	var tw := create_tween()
	tw.tween_property(self, "modulate:a", 1.0, .35)


## Tras la fanfarria, la música tranquila del campamento.
func _calma() -> void:
	if is_inside_tree() and not is_queued_for_deletion():
		Sonido.musica("campamento", 3.0)


func _titulo() -> String:
	var gana: bool = f.get("ok", false)
	match String(f.get("modo", "")):
		"jcj":
			return "¡Victoria!" if gana else "Derrota"
		"arena":
			return "Oleada %d" % int(f.get("score", 0)) if gana else "La arena te ha podido"
		"fosa":
			return "Piso %d" % int(f.get("score", 0)) if gana else "La Fosa te ha escupido"
	return "¡Victoria!" if gana else "Derrota"


func _sub() -> String:
	var l := []
	var n := ""
	match String(destino.get("modo", "")):
		"jcj":
			n = Datos.lugar("jcj", destino.get("ref", ""))
		"fosa":
			n = "Fosa Infinita"
		"":
			pass
		_:
			n = Viaje.dice(destino)
	if n != "":
		l.append(n)
	if float(f.get("t", 0)) > 0:
		l.append("%d:%02d" % [int(f.t) / 60, int(f.t) % 60])
	var m: String = MOTIVO.get(f.get("why", ""), "")
	if m != "" and not (f.get("modo", "") in ["arena", "fosa"] and f.get("ok", false) and f.why == "caidos"):
		l.append(m)
	return "  ·  ".join(l)


# ───────────────────────── botín ─────────────────────────
func _botin(c: HBoxContainer) -> void:
	var t: Dictionary = f.get("tot", {}) if f.get("tot") is Dictionary else {}
	var d := Ui.col(8)
	var p := Ui.panel("", d)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.size_flags_stretch_ratio = 1.0
	c.add_child(p)
	d.add_child(Ui.t("Lo que te llevas", 20, Ui.ORO, Ui.titular))
	var h := Sesion.heroe()
	var lv := int(f.get("lvl", h.get("lvl", 1)))
	var fi := Ui.fil(10)
	fi.add_child(Ui.t("Nivel %d" % lv, 18, Ui.TXT, Ui.gorda))
	var xp := float(h.get("xp", 0))
	var tope := Progreso.xp_para(lv)
	var b := Barra.de(xp if lv < 100 else 1.0, tope if lv < 100 else 1.0, Color("#7fb2ff"), "+%s de experiencia" % Datos.miles(t.get("xp", 0)) if lv < 100 else "Nivel máximo", 22)
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	fi.add_child(b)
	d.add_child(fi)
	var l := []
	if float(t.get("oro", 0)) > 0:
		l.append(Premio.cosa("oro", t.oro))
	for g in ["cur", "mat"]:
		if t.get(g) is Dictionary:
			for k: String in t[g]:
				if float(t[g][k]) > 0 and k != "oro":
					l.append(Premio.cosa(k, t[g][k]))
	var its: Array = t.it if t.get("it") is Array else []
	its = its.duplicate()
	its.sort_custom(func(a: Dictionary, b2: Dictionary) -> bool: return float(a.r) > float(b2.r))
	var li := []
	for i: Dictionary in its:
		var e := Rejilla.de_def(i.d, int(i.r), h.get("cls", ""))
		li.append(e)
	var s := Ui.col(8)
	if li.is_empty() and l.is_empty():
		s.add_child(Ui.parrafo("Esta vez vuelves con las manos vacías, pero sabiendo más que antes.", 17, Ui.SUAVE, Ui.cursiva))
	if not li.is_empty():
		var g := Rejilla.new(72, 0)
		g.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		g.pon(li)
		g.toca.connect(func(i: int) -> void: _objeto(its[i]))
		s.add_child(g)
	if not l.is_empty():
		var g := Rejilla.new(58, 0)
		g.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		g.pon(l)
		g.toca.connect(func(i: int) -> void: Fichas.cosa(l[i]))
		s.add_child(g)
	d.add_child(Ui.desliza(s))
	if li.any(func(e: Dictionary) -> bool: return int(e.r) >= 3) and f.get("ok", false):
		d.add_child(Ui.t("Tus objetos ya están en la bolsa", 15, Ui.TENUE))


## Si el objeto sigue en la bolsa se enseña tal cual ha salido; si no, su ficha de catálogo.
func _objeto(i: Dictionary) -> void:
	var it := Sesion.item(int(i.get("id", 0)))
	var mio := not it.is_empty()
	if not mio:   # ya no está: se desguazó solo o espera en el correo
		it = i
		if not it.get("ln") is Array:
			Fichas.objeto(i.d, int(i.r))
			return
	Sonido.toca("clic")
	var d := Ui.dialogo("", 540, true)
	var h := Sesion.heroe()
	var fi := Ficha.new()
	fi.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var s := Ui.desliza(fi)
	s.custom_minimum_size.y = 400
	d[1].add_child(s)
	fi.pon(it, h.get("cls", ""), Sesion.equipo())
	var b := Ui.fil(8)
	if mio and it.get("eq", "") == "" and Aspecto.puede(h.get("cls", ""), it.d) and float(h.get("lvl", 1)) >= float(it.get("rq", 1)):
		var e := Ui.b("Equipar", "oro", func() -> void:
			Ui.quita_dialogo(d[0])
			if await Ui.opera("equipar", {"h": h.id, "it": it.id, "eq": Ficha.ranura_de(it, Sesion.equipo())}) != null:
				Sonido.toca("equipa"), 19, "g:equipo")
		e.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_child(e)
	var x := Ui.b("Cerrar", "gris", func() -> void: Ui.quita_dialogo(d[0]), 19)
	x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.add_child(x)
	d[1].add_child(b)


# ───────────────────────── grupo ─────────────────────────
func _grupo(c: HBoxContainer) -> void:
	var g: Array = f.grupo if f.get("grupo") is Array else []
	if g.is_empty():
		return
	var d := Ui.col(6)
	var p := Ui.panel("", d)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.size_flags_stretch_ratio = 1.15 if g.size() > 1 else .8
	c.add_child(p)
	if g.size() == 1:
		d.add_child(Ui.t("Tu actuación", 20, Ui.ORO, Ui.titular))
		var y: Dictionary = g[0]
		for q in [["st_atk", "Daño infligido", y.d], ["st_healp", "Vida curada", y.h], ["st_def", "Daño recibido", y.r], ["g:calavera", "Enemigos derrotados", y.k], ["g:corazon", "Veces que has caído", y.m]]:
			var r := Ui.fil(10)
			r.add_child(Ui.ico(q[0], 30))
			var n := Ui.t(q[1], 18, Ui.SUAVE)
			n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			r.add_child(n)
			r.add_child(Ui.t(Datos.miles(q[2]), 21, Ui.TXT, Ui.gorda))
			d.add_child(Ui.panel("PFila", r))
		return
	d.add_child(Ui.t("Actuación del grupo", 20, Ui.ORO, Ui.titular))
	var md := 1.0
	for x: Dictionary in g:
		md = maxf(md, float(x.d))
	var l := g.duplicate()
	l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.d) > float(b.d))
	var v := Ui.col(6)
	for x: Dictionary in l:
		var r := Ui.fil(10)
		r.add_child(Cara.clase(x.c, 54, int(x.l)))
		var k := Ui.col(2)
		k.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		k.add_child(Ui.t(x.n + ("  (tú)" if x.get("yo", false) else ""), 18, Ui.ORO if x.get("yo", false) else Ui.TXT, Ui.gorda))
		k.add_child(Barra.de(x.d, md, Datos.CLASE_C.get(x.c, Color("#d07040")), "%s de daño" % Datos.corto(x.d), 18))
		var z := Ui.fil(14)
		for q in [["st_healp", x.h], ["st_def", x.r], ["g:calavera", x.k], ["g:corazon", x.m], ["g:reanimar", x.rv]]:
			var w := Ui.fil(4)
			w.add_child(Ui.ico(q[0], 18, Color.WHITE if not String(q[0]).begins_with("g:") else Ui.SUAVE))
			w.add_child(Ui.t(Datos.corto(q[1]), 15, Ui.SUAVE))
			z.add_child(w)
		k.add_child(z)
		r.add_child(k)
		v.add_child(Ui.panel("PFilaOn" if x.get("yo", false) else "PFila", r))
	d.add_child(Ui.desliza(v))
	var le := HFlowContainer.new()
	le.add_theme_constant_override("h_separation", 12)
	for q in [["st_healp", "curación"], ["st_def", "daño recibido"], ["g:calavera", "bajas"], ["g:corazon", "caídas"], ["g:reanimar", "auxilios"]]:
		var w := Ui.fil(4)
		w.add_child(Ui.ico(q[0], 16, Color.WHITE if not String(q[0]).begins_with("g:") else Ui.TENUE))
		w.add_child(Ui.t(q[1], 13, Ui.TENUE))
		le.add_child(w)
	d.add_child(le)


# ───────────────────────── Coliseo ─────────────────────────
func _jcj(c: HBoxContainer) -> void:
	var l: Array = f.riv if f.get("riv") is Array else []
	l = l.duplicate()
	l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.pos) < float(b.pos) if a.pos != b.pos else float(a.k) > float(b.k))
	var yo := {}
	for r: Dictionary in l:
		if r.uid == Red.uid:
			yo = r
	var d := Ui.col(6)
	var p := Ui.panel("", d)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.add_child(p)
	d.add_child(Ui.t("Clasificación", 20, Ui.ORO, Ui.titular))
	var cls := {}
	for g in (f.grupo if f.get("grupo") is Array else []):
		cls[g.n] = [g.c, g.l]
	var v := Ui.col(6)
	for r: Dictionary in l:
		var x := Ui.fil(12)
		x.add_child(Ui.t("%d.º" % int(r.pos), 24, Ui.ORO if int(r.pos) == 1 else Ui.SUAVE, Ui.titular))
		(x.get_child(0) as Control).custom_minimum_size.x = 48
		if cls.has(r.nick):
			x.add_child(Cara.clase(cls[r.nick][0], 50, int(cls[r.nick][1])))
		var n := Ui.col(-2)
		n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		n.add_child(Ui.t(r.nick, 19, Ui.ORO if r == yo else Ui.TXT, Ui.gorda))
		n.add_child(Ui.t("Se ha retirado" if r.get("huye", false) else "%d bajas · %d caídas" % [int(r.k), int(r.d)], 15, Ui.MAL if r.get("huye", false) else Ui.SUAVE))
		x.add_child(n)
		if float(r.r1) > 0 or float(r.r0) > 0:
			var de := int(r.r1) - int(r.r0)
			x.add_child(Ui.t("%d" % int(r.r1), 20, Ui.TXT, Ui.gorda))
			x.add_child(Ui.t("%+d" % de, 18, Ui.BIEN if de >= 0 else Ui.MAL, Ui.gorda))
		v.add_child(Ui.panel("PFilaOn" if r == yo else "PFila", x))
	d.add_child(Ui.desliza(v))
	if yo.is_empty():
		return
	var e := Ui.col(10)
	e.alignment = BoxContainer.ALIGNMENT_CENTER
	var q := Ui.panel("", e)
	q.custom_minimum_size.x = 380
	c.add_child(q)
	if float(yo.r1) > 0:
		var ra := Rango.de(float(yo.r1))
		var an := Rango.de(float(yo.r0))
		var co := Color(ra.color)
		e.add_child(_centro(Ui.ico("g:trofeo", 84, co)))
		e.add_child(Ui.t(ra.name, 28, co.lerp(Color.WHITE, .25), Ui.titular, 1))
		if ra.name != an.name:
			e.add_child(Ui.t("¡Has ascendido!" if float(yo.r1) > float(yo.r0) else "Has bajado de rango", 18, Ui.BIEN if float(yo.r1) > float(yo.r0) else Ui.MAL, Ui.gorda, 1))
		var si := Rango.siguiente(float(yo.r1))
		if not si.is_empty():
			e.add_child(Barra.de(float(yo.r1) - float(ra.r), float(si.r) - float(ra.r), co, "%d puntos para %s" % [int(si.r) - int(yo.r1), si.name], 22))
	else:
		e.add_child(_centro(Ui.ico("g:espadas", 84, Ui.ORO)))
		e.add_child(Ui.t("Combate amistoso", 24, Ui.ORO, Ui.titular, 1))
		e.add_child(Ui.t("No cambia tu valoración", 16, Ui.SUAVE, null, 1))
	if float(yo.get("honor", 0)) > 0:
		var h := Ui.fil(8)
		h.alignment = BoxContainer.ALIGNMENT_CENTER
		h.add_child(Ui.ico("mo_honor", 34))
		h.add_child(Ui.t("+%s de honor" % Datos.miles(yo.honor), 20, Ui.TXT, Ui.gorda))
		e.add_child(h)


func _centro(c: Control) -> Control:
	c.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	return c


# ───────────────────────── y ahora qué ─────────────────────────
func _botones() -> Control:
	var b := Ui.fil(10)
	b.alignment = BoxContainer.ALIGNMENT_CENTER
	var modo: String = destino.get("modo", "")
	if Viaje.en_grupo():
		_bot(b, "Volver a la sala", "oro", null, "g:grupo")
		return b
	_bot(b, "Campamento", "gris", null, "g:hoguera")
	if modo == "jcj":
		_bot(b, "Otro combate", "azul", {"_abre": "coliseo"}, "g:espadas")
	elif modo in ["mazmorra", "arena", "altar", "fosa"]:
		var d := {"modo": modo, "ref": destino.ref, "dif": int(destino.get("dif", 0))}
		if modo == "fosa":
			d.piso = maxi(1, int(destino.get("piso", 1)))
		_bot(b, "Repetir", "azul", d, "g:ciclo")
		if f.get("ok", false) and modo in ["mazmorra", "altar"] and int(d.dif) < 4:
			var s := d.duplicate()
			s.dif += 1
			if float(Sesion.heroe().get("lvl", 1)) >= float(Datos.difs[s.dif].req.get("lvl", 0)):
				_bot(b, "Subir a %s" % Datos.difs[s.dif].name, "morado", s, "g:subir")
	var r := _region()
	if r != "" and modo != "jcj":
		_bot(b, "Explorar", "oro", {"modo": "region", "ref": r, "dif": 0}, "g:brujula")
	return b


## Región a la que pertenece el lugar donde se ha jugado.
func _region() -> String:
	var ref: String = destino.get("ref", "")
	if Datos.mazmorras.has(ref):
		return Datos.mazmorras[ref].reg
	if Datos.arenas.has(ref):
		return Datos.arenas[ref].reg
	var g: String = Datos.jefes.get(ref, {}).get("reg", "")
	return g if Datos.reg.has(g) else ""


func _bot(b: HBoxContainer, t: String, e: String, d: Variant, ic: String) -> void:
	var x := Ui.b(t, e, func() -> void:
		Viaje.luego = d
		Ui.cierra(self), 20, ic)
	x.custom_minimum_size = Vector2(236, 60)
	b.add_child(x)


## Cabecera con rayos, título grande y medalla.
class Titulo extends Control:
	var gana := false
	var txt := ""
	var sub := ""
	var med := 0
	var _t := 0.0

	func _init(g: bool, t: String, s: String, m: int) -> void:
		gana = g
		txt = t
		sub = s
		med = m
		custom_minimum_size.y = 132
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _process(d: float) -> void:
		_t += d
		queue_redraw()

	func _draw() -> void:
		var c := Vector2(size.x / 2, 62)
		var k := 1.0 - pow(1.0 - clampf(_t / .5, 0, 1), 3)
		var col := Color("#ffd98a") if gana else Color("#d9705e")
		Ui.degradado(self, Rect2(c.x - 520, 4, 520, 124), Color(0, 0, 0, 0), Color(0, 0, 0, .55), true)
		Ui.degradado(self, Rect2(c.x, 4, 520, 124), Color(0, 0, 0, .55), Color(0, 0, 0, 0), true)
		if gana:
			draw_set_transform(c, _t * .1, Vector2.ONE * k)
			Ui.dibuja(self, "rayos", Rect2(-260, -260, 520, 520), Color(1, .75, .35, .30))
			draw_set_transform(Vector2.ZERO)
		var s := lerpf(1.7, 1.0, k)
		draw_set_transform(c, 0, Vector2(s, s))
		Ui.escribe(self, Ui.titular, Vector2(0, 14), txt, 54, Color(col, k), 1, 12)
		draw_set_transform(Vector2.ZERO)
		Ui.escribe(self, Ui.letra, Vector2(c.x, 106), sub, 18, Color(.93, .92, .88, k), 1, 5)
		if med > 0:
			var w := Ui.titular.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 54).x / 2 + 62
			var q := clampf((_t - .5) / .4, 0, 1)
			var z := lerpf(2.4, 1.0, q)
			for x: float in [-w, w]:
				var o := c + Vector2(x, -4)
				Ui.dibuja(self, "brillo", Rect2(o - Vector2(50, 50) * z, Vector2(100, 100) * z), Color(MED_C[med], .5 * q))
				Ui.dibuja(self, "g:medalla", Rect2(o - Vector2(27, 27) * z, Vector2(54, 54) * z), Color(MED_C[med], q))
