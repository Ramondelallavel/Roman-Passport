extends Pantalla
## El gremio: miembros, encargos semanales, cacerías, guerra, chat y ajustes. Sin gremio, buscar o fundar uno.

const TAB := [["miembros", "Miembros", "g:grupo"], ["misiones", "Misiones", "g:mision"], ["jefes", "Cacerías", "g:craneo"], ["guerra", "Guerra", "g:espadas"], ["chat", "Chat", "g:chat"], ["mejoras", "Mejoras", "g:subir"], ["diario", "Diario", "g:libro"]]

var _ver := "miembros"
var _v := {}                 ## GremioVista
var _izq: VBoxContainer
var _der: VBoxContainer
var _lista: Array = []       ## búsqueda de gremios
var _busca := ""
var _f := {"n": "", "s": "", "e": 0, "c": 0, "l": "", "a": true}
var _funda := false
var _fresco := 0.0


func _init() -> void:
	super()
	monedas = ["oro", "emblemas"]


func monta() -> void:
	titulo = "Gremio"
	super()


func abre(a: Dictionary) -> void:
	if a.has("ver"):
		_ver = a.ver
	_v = Sesion.E.gremio if Sesion.E.get("gremio") is Dictionary else {}
	_todo()
	_lee()


func refresca(q: Dictionary) -> void:
	if q.is_empty() or q.has("gremio"):
		_lee()


func _process(d: float) -> void:
	if is_visible_in_tree() and not _v.is_empty() and _ver != "chat":
		_fresco += d
		if _fresco > 20:
			_lee()


func _lee() -> void:
	_fresco = 0.0
	var x := await Sesion.opera("gremio")
	if not is_inside_tree() or not x.ok:
		return
	_pon(x.r)


## Guarda la vista que devuelve el servidor y repinta.
func _pon(r: Variant) -> void:
	var antes := _v.is_empty()
	_v = r if r is Dictionary and r.has("id") else {}
	Sesion.E.gremio = _v if not _v.is_empty() else null
	_fresco = 0.0
	if antes != _v.is_empty():
		Sesion.cambia.emit({"gremio": 1})
		_todo()
	elif _v.is_empty():
		if _izq == null:
			_todo()
	else:
		_ficha()
		if _ver != "chat":
			_pinta()


func _op(op: String, d: Dictionary) -> bool:
	var r: Variant = await Ui.opera(op, d)
	if r == null or not is_inside_tree():
		return false
	if op == "gremio_sale":
		_pon(null)
	elif r is Dictionary and r.has("id"):
		_pon(r)
	else:
		_lee()
	return true


func _todo() -> void:
	Pantalla.vacia(cuerpo)
	_izq = null
	if _v.is_empty():
		pon_titulo("Gremios")
		_fuera()
		return
	pon_titulo("Gremio")
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	_izq = Ui.col(5)
	var p := Ui.panel("", _izq)
	p.custom_minimum_size.x = 306
	f.add_child(p)
	var d := Ui.col(8)
	d.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var tb := pestanas(TAB, _ver, func(k: String) -> void:
		_ver = k
		_pinta())
	tb.add_theme_constant_override("separation", 2)
	d.add_child(tb)
	_der = Ui.col(7)
	var pd := Ui.panel("", _der)
	pd.size_flags_vertical = Control.SIZE_EXPAND_FILL
	d.add_child(pd)
	f.add_child(d)
	_ficha()
	_pinta()


# ───────────────────────── ficha ─────────────────────────
func _ficha() -> void:
	Pantalla.vacia(_izq)
	var r := int(_v.rango)
	_izq.add_child(Estandarte.new(int(_v.escudo), int(_v.color), 168))
	_izq.add_child(Ui.t(_v.nombre, 22, Ui.ORO, Ui.titular, 1))
	_izq.add_child(Ui.t("‹%s› · %s" % [_v.sigla, Datos.econ.guilds.ranks[r].name], 16, Color("#8cf0a0"), null, 1))
	if _v.lema != "":
		var l := Ui.parrafo("«%s»" % _v.lema, 15, Ui.SUAVE, Ui.cursiva)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_izq.add_child(l)
	var tope := int(_v.lvl) >= int(Datos.econ.guilds.max_level)
	_izq.add_child(Barra.de(1.0 if tope else float(_v.xp), 1.0 if tope else maxf(1, float(_v.xps)), Color("#5fd06a"), "Nivel %d%s" % [int(_v.lvl), "" if tope else " · %s / %s" % [Datos.corto(_v.xp), Datos.corto(_v.xps)]], 24))
	var on: int = _v.mi.filter(func(m: Dictionary) -> bool: return m.get("on", false) or m.uid == Red.uid).size()
	var sem := 0.0
	for m: Dictionary in _v.mi:
		sem += float(m.sem)
	for q in [["g:grupo", "Miembros", "%d / %d" % [_v.mi.size(), int(_v.max)]], ["g:sol", "En línea", str(on)], ["g:estrella", "Puntos esta semana", Datos.miles(sem)], ["g:laurel", "Guerras ganadas", str(int(_v.vic))]]:
		var f := Ui.fil(8)
		f.add_child(Ui.ico(q[0], 22, Color("#ffe3ac")))
		var t := Ui.t(q[1], 16, Ui.SUAVE)
		t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		f.add_child(t)
		f.add_child(Ui.t(q[2], 17, Ui.TXT, Ui.gorda))
		_izq.add_child(f)
	_izq.add_child(Ui.hueco())
	var b := Ui.fil(8)
	var bs := [["Tienda", "azul", func() -> void: Ui.abre("tienda", {"ver": "gremio"}), "g:tienda"]]
	if r <= 1:
		bs.append(["Ajustes", "gris", _ajustes, "g:ajustes"])
	else:
		bs.append(["Salir", "gris", _salir, "g:salir"])
	for q in bs:
		var x := Ui.b(q[0], q[1], q[2], 17, q[3])
		x.custom_minimum_size.y = 48
		x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_child(x)
	_izq.add_child(b)


func _pinta() -> void:
	if _der == null or _v.is_empty():
		return
	var des := 0
	if _der.has_meta("ver") and _der.get_meta("ver") == _ver:
		for x in _der.get_children():
			if x is ScrollContainer:
				des = x.scroll_vertical
	_der.set_meta("ver", _ver)
	Pantalla.vacia(_der)
	match _ver:
		"miembros":
			_miembros()
		"misiones":
			_misiones()
		"jefes":
			_jefes()
		"guerra":
			_guerra()
		"chat":
			_der.add_child(Conversacion.new("gremio"))
		"mejoras":
			_mejoras()
		"diario":
			_diario()
	if des > 0:
		await get_tree().process_frame
		for x in _der.get_children():
			if x is ScrollContainer:
				x.scroll_vertical = des


# ───────────────────────── miembros ─────────────────────────
func _miembros() -> void:
	var l := Ui.col(5)
	var pide: Array = _v.pide if _v.get("pide") is Array else []
	if not pide.is_empty():
		l.add_child(Ui.t("Quieren entrar", 18, Ui.ORO, Ui.titular))
		for m: Dictionary in pide:
			l.add_child(Persona.fila(_j(m), "%s · %s %d" % [m.h, Datos.clases.get(m.c, {}).get("name", ""), int(m.l)], [
				Ui.b("Aceptar", "verde", func() -> void: _op("gremio_resuelve", {"u": m.uid, "ok": true}), 16),
				Ui.bi("g:no", func() -> void: _op("gremio_resuelve", {"u": m.uid, "ok": false}), 42)], func() -> void: Persona.opciones(m.uid, m.nick)))
		l.add_child(Ui.divisor())
	var mi: Array = _v.mi.duplicate()
	mi.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.sem) > float(b.sem) if float(a.sem) != float(b.sem) else float(a.pts) > float(b.pts))
	var i := 0
	for m: Dictionary in mi:
		i += 1
		var on: bool = m.get("on", false) or m.uid == Red.uid
		var pu := Ui.col(-3)
		pu.add_child(Ui.t("%s pts" % Datos.miles(m.sem), 17, Ui.ORO, Ui.gorda, 2))
		pu.add_child(Ui.t("total %s" % Datos.corto(m.pts), 13, Ui.TENUE, null, 2))
		var ra := Ui.t(Datos.econ.guilds.ranks[int(m.r)].name, 16, [Color("#ffd24a"), Color("#9fc4ff"), Color("#8cf0a0"), Ui.SUAVE][int(m.r)], Ui.gorda, 1)
		ra.custom_minimum_size.x = 84
		var es := Ui.t("En línea" if on else Persona.hace(Sesion.ahora() - float(m.v)), 15, Ui.BIEN if on else Ui.TENUE, null, 1)
		es.custom_minimum_size.x = 112
		var j := _j(m)
		j.jefe = int(m.r) == 0
		var f := Persona.fila(j, "%s · %s%s" % [m.h, Datos.clases.get(m.c, {}).get("name", ""), " · prestigio %d" % int(m.p) if int(m.p) > 0 else ""], [es, ra, pu], func() -> void: _toca(m), 1 if on else 0, 46)
		l.add_child(f)
	_der.add_child(Ui.desliza(l))
	if int(_v.rango) <= 2:
		var b := Ui.b("Invitar a un jugador", "azul", _invita, 18, "g:mas")
		b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		b.custom_minimum_size = Vector2(290, 50)
		_der.add_child(b)


func _j(m: Dictionary) -> Dictionary:
	return {"u": m.uid, "n": m.nick, "c": m.c if m.c != "" else "caballero", "l": m.l, "p": m.p, "h": m.h}


func _invita() -> void:
	var n: Variant = await Ui.pide("Invitar al gremio", "Nombre exacto del jugador.", "", 16)
	if n is String and n != "" and await Ui.opera("gremio_invita", {"n": n}) != null:
		Ui.aviso("Invitación enviada a %s" % n, "bueno", "me_gremio")


func _toca(m: Dictionary) -> void:
	if m.uid == Red.uid:
		Ui.abre("perfil")
		return
	var yo := int(_v.rango)
	var su := int(m.r)
	var mas := []
	if yo < su and yo <= 1:
		var ar := su - 1
		if ar >= 1 and ar > yo:
			mas.append(["Ascender a %s" % Datos.econ.guilds.ranks[ar].name, "oro", func() -> void: _op("gremio_rango", {"u": m.uid, "r": ar}), "g:subir"])
		if su < 3:
			mas.append(["Bajar a %s" % Datos.econ.guilds.ranks[su + 1].name, "gris", func() -> void: _op("gremio_rango", {"u": m.uid, "r": su + 1}), "g:flecha"])
		if yo == 0:
			mas.append(["Ceder el mando", "morado", func() -> void:
				if await Ui.pregunta("Ceder el mando", "[b]%s[/b] será quien dirija el gremio y tú pasarás a oficial." % m.nick, ["Ceder", "Cancelar"], ["rojo", "gris"]) == 0:
					_op("gremio_rango", {"u": m.uid, "r": 0}), "g:corona"])
		mas.append(["Expulsar", "rojo", func() -> void:
			if await Ui.pregunta("Expulsar", "¿Echar a [b]%s[/b] del gremio?" % m.nick, ["Expulsar", "Cancelar"], ["rojo", "gris"]) == 0:
				_op("gremio_expulsa", {"u": m.uid}), "g:salir"])
	elif su == 0 and yo == 1 and Sesion.ahora() - float(m.v) > 86400 * 14:
		mas.append(["Relevar al maestro", "morado", func() -> void: _op("gremio_rango", {"u": m.uid, "r": -1}), "g:corona"])
	Persona.opciones(m.uid, m.nick, mas)


# ───────────────────────── misiones de la semana ─────────────────────────
func _misiones() -> void:
	_der.add_child(Ui.t("Encargos de la semana", 20, Ui.ORO, Ui.titular))
	_der.add_child(Ui.parrafo("Todo lo que hacéis suma. Al completarse, cada miembro recibe la recompensa por correo.", 16, Ui.SUAVE))
	var l := Ui.col(8)
	for x: Dictionary in _v.tar.l:
		var t: Dictionary = Datos.tareas.get(x.id, {})
		if t.is_empty():
			continue
		var n := float(_v.metas.get(x.id, t.obj.n))
		var hecho: bool = int(x.h) > 0 or float(x.p) >= n
		var c := Ui.col(4)
		var f := Ui.fil(8)
		f.add_child(Ui.ico("g:ok" if hecho else "g:bandera", 26, Ui.BIEN if hecho else Color("#ffe3ac")))
		var a := Ui.t(t.name, 19, Ui.TXT, Ui.gorda)
		a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		f.add_child(a)
		f.add_child(Ui.t("Completado" if hecho else "%d %%" % int(100 * float(x.p) / n), 17, Ui.BIEN if hecho else Ui.ORO, Ui.gorda))
		c.add_child(f)
		c.add_child(Ui.parrafo(String(t.text).replace("{n}", Datos.miles(n)), 16, Ui.SUAVE))
		c.add_child(Barra.de(minf(float(x.p), n), n, Color("#5fd06a") if hecho else Color("#ffb43a"), "%s / %s" % [Datos.miles(minf(float(x.p), n)), Datos.miles(n)], 22))
		l.add_child(Ui.panel("PFila", c))
	_der.add_child(Ui.desliza(l))


# ───────────────────────── cacerías ─────────────────────────
func _jefes() -> void:
	var G: Dictionary = Datos.econ.guilds
	_der.add_child(Ui.parrafo("Cada semana el gremio puede convocar jefes gigantes con una vida común: cada miembro dispone de %d asaltos, solo o en grupo, y el daño de todos se acumula." % int(G.tries), 16, Ui.SUAVE))
	var act := {}
	var caidos := {}
	for j: Dictionary in _v.jefes:
		if float(j.vida) > 0:
			act = j
		else:
			caidos[j.boss] = true
	var l := Ui.col(8)
	for b: Dictionary in G.bosses:
		var bo: Dictionary = Datos.jefes[b.id]
		var es: bool = not act.is_empty() and act.boss == b.id
		var f := Ui.fil(14)
		var ca := Cara.de("r_" + b.id, 92 if es else 74, Color("#ff7a4a") if es else Color("#c9a45c"))
		ca.apagada = int(_v.lvl) < int(b.lvl) or caidos.has(b.id)
		f.add_child(ca)
		var c := Ui.col(3)
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c.alignment = BoxContainer.ALIGNMENT_CENTER
		c.add_child(Ui.t(bo.name, 20, Ui.TXT if not ca.apagada else Ui.TENUE, Ui.titular))
		if es:
			c.add_child(Barra.de(float(act.vida), 1.0, Color("#e2412d"), "Vida restante: %s %%" % Ficha.num(roundf(float(act.vida) * 1000) / 10), 26))
			var hs := Ui.fil(8)
			for h: Dictionary in G.milestones:
				var ok: bool = (1.0 - float(act.vida)) * 100 >= float(h.p)
				var hf := Ui.fil(3)
				hf.add_child(Ui.ico("g:ok" if ok else "g:regalo", 18, Ui.BIEN if ok else Ui.SUAVE))
				hf.add_child(Ui.t("%d %%: %d" % [int(h.p), int(h.emblemas)], 14, Ui.BIEN if ok else Ui.SUAVE))
				hf.add_child(Ui.ico("mo_emblemas", 18))
				hs.add_child(hf)
			c.add_child(hs)
			c.add_child(Ui.t("Tu daño: %s · asaltos usados: %d de %d" % [Datos.corto(act.dano), int(act.int), int(G.tries)], 15, Ui.SUAVE))
			f.add_child(c)
			var x := Ui.b("Atacar", "oro", func() -> void: Viaje.a({"modo": "gremio", "ref": b.id, "dif": 0}), 20, "g:espadas")
			x.custom_minimum_size = Vector2(150, 62)
			x.disabled = int(act.int) >= int(G.tries)
			x.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			f.add_child(x)
		else:
			c.add_child(Ui.t(bo.title, 15, Ui.SUAVE))
			f.add_child(c)
			if caidos.has(b.id):
				f.add_child(Ui.t("Derrotado", 18, Ui.BIEN, Ui.gorda))
			elif int(_v.lvl) < int(b.lvl):
				f.add_child(Ui.t("Gremio de nivel %d" % int(b.lvl), 16, Ui.TENUE))
			elif act.is_empty():
				var x := Ui.b("Convocar", "azul", func() -> void:
					if await Ui.pregunta("Convocar cacería", "¿Convocar a [b]%s[/b]? Se avisará a todo el gremio." % bo.name, ["Convocar", "Cancelar"], ["oro", "gris"]) == 0:
						if await _op("gremio_invoca", {"b": b.id}):
							Sonido.toca("cuerno"), 18)
				x.disabled = int(_v.rango) > 1
				x.size_flags_vertical = Control.SIZE_SHRINK_CENTER
				f.add_child(x)
		l.add_child(Ui.panel("PFilaOn" if es else "PFila", f))
	_der.add_child(Ui.desliza(l))
	if act.is_empty() and int(_v.rango) > 1:
		_der.add_child(Ui.t("Solo el maestro y los oficiales pueden convocar", 15, Ui.TENUE, null, 1))


# ───────────────────────── guerra ─────────────────────────
func _guerra() -> void:
	var g: Variant = _v.get("guerra")
	_der.add_child(Ui.t("Guerra de gremios", 20, Ui.ORO, Ui.titular))
	_der.add_child(Ui.parrafo("Cada semana tu gremio se mide con otro de su nivel. Suma puntos todo lo que hacéis: jefes, mazmorras, sucesos, combates del Coliseo… Gana quien más acumule.", 16, Ui.SUAVE))
	if not g is Dictionary:
		_der.add_child(Ui.hueco())
		_der.add_child(Ui.ico("g:espadas", 90, Color(1, .9, .7, .4)))
		_der.add_child(Ui.t("Aún no hay rival esta semana", 20, Ui.TXT, Ui.gorda, 1))
		var p := Ui.parrafo("Los emparejamientos se hacen al empezar la semana entre gremios activos.", 16, Ui.SUAVE)
		p.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_der.add_child(p)
		_der.add_child(Ui.hueco())
		return
	_der.add_child(Ui.hueco())
	var f := Ui.fil(20)
	f.alignment = BoxContainer.ALIGNMENT_CENTER
	for q in [[_v.nombre, _v.sigla, g.pts, _v.lvl, Color("#7fe08a")], null, [g.riv, g.sigla, g.ptsr, g.lvl, Color("#ff8a7a")]]:
		if q == null:
			var v := Ui.col(4)
			v.alignment = BoxContainer.ALIGNMENT_CENTER
			v.add_child(Ui.ico("g:espadas", 74, Color("#ffe3ac")))
			v.add_child(Ui.t("Termina en %s" % Datos.tiempo(float(g.fin) - Sesion.ahora()), 16, Ui.SUAVE, null, 1))
			f.add_child(v)
			continue
		var c := Ui.col(2)
		c.custom_minimum_size.x = 250
		c.add_child(Ui.t(q[0], 22, q[4].lerp(Color.WHITE, .2), Ui.titular, 1))
		c.add_child(Ui.t("‹%s› · nivel %d" % [q[1], int(q[3])], 16, Ui.SUAVE, null, 1))
		c.add_child(Ui.t(Datos.miles(q[2]), 40, q[4], Ui.gorda, 1))
		c.add_child(Ui.t("puntos", 15, Ui.SUAVE, null, 1))
		f.add_child(Ui.panel("Hundido", c))
	_der.add_child(f)
	var t := float(g.pts) + float(g.ptsr)
	_der.add_child(Barra.de(float(g.pts) if t > 0 else 1.0, t if t > 0 else 2.0, Color("#5fd06a"), "", 18))
	_der.add_child(Ui.hueco())


# ───────────────────────── mejoras y diario ─────────────────────────
func _mejoras() -> void:
	_der.add_child(Ui.parrafo("Al subir de nivel, el gremio mejora a todos sus miembros y admite a más gente.", 16, Ui.SUAVE))
	var m := Ui.malla(2, 10, 7)
	for p: Dictionary in Datos.econ.guilds.perks:
		var ok: bool = int(_v.lvl) >= int(p.lvl)
		var f := Ui.fil(10)
		f.add_child(Medallon.new("st_" + String(p.mods.keys()[0]) if Ui.hay("st_" + String(p.mods.keys()[0])) else "g:yunque", 48, Ui.ORO if ok else Color("#667")))
		(f.get_child(0) as Medallon).apagado = not ok
		var c := Ui.col(-2)
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c.add_child(Ui.t(p.txt, 17, Ui.TXT if ok else Ui.TENUE, Ui.gorda))
		c.add_child(Ui.t("Activa" if ok else "Nivel %d de gremio" % int(p.lvl), 14, Ui.BIEN if ok else Ui.TENUE))
		f.add_child(c)
		var q := Ui.panel("PFila", f)
		q.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		m.add_child(q)
	_der.add_child(Ui.desliza(m))


func _diario() -> void:
	var l := Ui.col(6)
	for s in _v.diario:
		var f := Ui.fil(8)
		f.add_child(Ui.ico("g:pluma", 20, Color("#ffe3ac")))
		var p := Ui.parrafo(s, 17)
		f.add_child(p)
		l.add_child(f)
	if _v.diario.is_empty():
		l.add_child(Ui.t("El diario está en blanco", 17, Ui.TENUE, null, 1))
	_der.add_child(Ui.desliza(l))


# ───────────────────────── ajustes y salida ─────────────────────────
func _ajustes() -> void:
	var d := Ui.dialogo("Ajustes del gremio", 700)
	var x := {"l": _v.lema, "a": _v.abierto, "ml": int(_v.minlvl), "e": int(_v.escudo), "c": int(_v.color)}
	var f := Ui.fil(16)
	d[1].add_child(f)
	var es := Estandarte.new(x.e, x.c, 190)
	f.add_child(es)
	var c := Ui.col(8)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(c)
	c.add_child(_emblemas(x, es))
	var l := Ui.campo("Lema del gremio", 120, x.l)
	l.text_changed.connect(func(s: String) -> void: x.l = s)
	c.add_child(l)
	c.add_child(Ui.casilla("Entrada libre (sin aprobar solicitudes)", x.a, func(v: bool) -> void: x.a = v))
	var n := Ui.fil(8)
	n.add_child(Ui.t("Nivel mínimo", 17, Ui.SUAVE))
	var num := Ui.t(str(x.ml), 20, Ui.TXT, Ui.gorda, 1)
	num.custom_minimum_size.x = 60
	n.add_child(Rasgos.Punta.new(-1, func() -> void:
		x.ml = maxi(1, x.ml - 5)
		num.text = str(x.ml)))
	n.add_child(num)
	n.add_child(Rasgos.Punta.new(1, func() -> void:
		x.ml = mini(100, x.ml + (4 if x.ml == 1 else 5))
		num.text = str(x.ml)))
	c.add_child(n)
	var b := Ui.fil(12)
	b.alignment = BoxContainer.ALIGNMENT_CENTER
	b.add_child(Ui.b("Guardar", "oro", func() -> void:
		if await _op("gremio_ajusta", x):
			Ui.quita_dialogo(d[0])
			Ui.aviso("Ajustes guardados", "bueno")))
	b.add_child(Ui.b("Cancelar", "gris", func() -> void: Ui.quita_dialogo(d[0])))
	b.add_child(Ui.b("Dejar el gremio", "rojo", func() -> void:
		Ui.quita_dialogo(d[0])
		_salir(), 17))
	d[1].add_child(b)


func _salir() -> void:
	var solo: bool = _v.mi.size() == 1
	if int(_v.rango) == 0 and not solo:
		var i := await Ui.pregunta("Eres quien dirige el gremio", "Antes de marcharte cede el mando a otro miembro (tócalo en la lista). También puedes disolver el gremio para siempre.", ["Entendido", "Disolver"], ["oro", "rojo"])
		if i != 1:
			return
		var t: Variant = await Ui.pide("Disolver el gremio", "Se perderán el nivel, los puntos y el diario. Escribe el nombre del gremio para confirmar.", "", 30, _v.nombre)
		if t != _v.nombre:
			if t != null:
				Ui.aviso("El nombre no coincide", "error")
			return
		await _op("gremio_sale", {"dis": true})
		return
	if await Ui.pregunta("Dejar el gremio", "Perderás tus puntos en [b]%s[/b].%s" % [_v.nombre, "\nEres el último miembro: el gremio desaparecerá." if solo else ""], ["Dejarlo", "Quedarme"], ["rojo", "gris"]) == 0:
		await _op("gremio_sale", {"dis": solo})


## Rejilla de emblemas y colores que edita `x.e` y `x.c`.
func _emblemas(x: Dictionary, es: Estandarte) -> Control:
	var c := Ui.col(6)
	var m := Ui.malla(12, 3, 3)
	var bs := []
	for i in Estandarte.EMBLEMAS.size():
		var b := Medallon.new(Estandarte.EMBLEMAS[i], 38, Color("#c9a45c"), func() -> void:
			x.e = i
			es.emblema = i
			for k in bs.size():
				bs[k].on = k == i)
		b.on = i == x.e
		bs.append(b)
		m.add_child(b)
	c.add_child(m)
	var f := Ui.fil(6)
	var cs := []
	for i in Datos.econ.guilds.colors.size():
		var b := Rasgos.Muestra.new()
		b.color = Estandarte.color(i)
		b.on = i == x.c
		b.pressed.connect(func() -> void:
			Sonido.toca("clic")
			x.c = i
			es.tono = i
			for k in cs.size():
				cs[k].on = k == i)
		cs.append(b)
		f.add_child(b)
	c.add_child(f)
	return c


# ───────────────────────── sin gremio ─────────────────────────
func _fuera() -> void:
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	_izq = Ui.col(8)
	var p := Ui.panel("", _izq)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.size_flags_stretch_ratio = 1.25
	f.add_child(p)
	_der = Ui.col(8)
	var d := Ui.panel("", _der)
	d.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(d)
	_buscador()
	_fundar()
	_pide_lista()


func _pide_lista() -> void:
	var x := await Red.llama("gremios", {"q": _busca})
	if is_inside_tree() and _v.is_empty() and x.ok:
		_lista = x.r if x.r is Array else []
		_buscador()


func _buscador() -> void:
	Pantalla.vacia(_izq)
	var f := Ui.fil(8)
	var c := Ui.campo("Buscar por nombre o sigla", 24, _busca)
	c.text_changed.connect(func(s: String) -> void: _busca = s)
	c.text_submitted.connect(func(_s: String) -> void: _pide_lista())
	f.add_child(c)
	f.add_child(Ui.bi("g:lupa", _pide_lista, 48))
	_izq.add_child(f)
	var l := Ui.col(6)
	for g: Dictionary in _lista:
		var r := Ui.fil(12)
		r.add_child(Estandarte.new(int(g.escudo), int(g.color), 66))
		var t := Ui.col(-1)
		t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		t.alignment = BoxContainer.ALIGNMENT_CENTER
		t.add_child(Ui.t("%s ‹%s›" % [g.nombre, g.sigla], 19, Ui.TXT, Ui.gorda))
		t.add_child(Ui.t("Nivel %d · %d/%d miembros%s" % [int(g.lvl), int(g.n), int(g.max), " · nivel mínimo %d" % int(g.minlvl) if int(g.minlvl) > 1 else ""], 15, Ui.SUAVE))
		if g.lema != "":
			var le := Ui.t("«%s»" % g.lema, 14, Ui.TENUE, Ui.cursiva)
			le.clip_text = true
			le.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
			t.add_child(le)
		r.add_child(t)
		var tipo: String = g.get("tipo", "")
		var b := Ui.b("Aceptar invitación" if tipo == "invita" else "Pendiente" if tipo == "pide" else "Unirme" if g.abierto else "Solicitar", "verde" if tipo == "invita" or g.abierto else "azul", func() -> void:
			var x: Variant = await Ui.opera("gremio_entra", {"g": g.id})
			if x == null:
				return
			if x is Dictionary and x.has("id"):
				_pon(x)
				Ui.aviso("Bienvenido a %s" % g.nombre, "tesoro", "me_gremio")
				Sonido.toca("fanfarria")
			else:
				Ui.aviso("Solicitud enviada. Te avisaremos cuando la resuelvan", "bueno")
				_pide_lista(), 17)
		b.disabled = tipo == "pide"
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		r.add_child(b)
		l.add_child(Ui.panel("PFilaOn" if tipo == "invita" else "PFila", r))
	if _lista.is_empty():
		l.add_child(Ui.hueco(1, 30))
		var p := Ui.parrafo("No hay gremios que mostrar.\n¡Sé quien funde el primero!" if _busca == "" else "Ningún gremio coincide con la búsqueda.", 18, Ui.SUAVE)
		p.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.add_child(p)
	_izq.add_child(Ui.desliza(l))


func _fundar() -> void:
	Pantalla.vacia(_der)
	var G: Dictionary = Datos.econ.guilds
	_der.add_child(Ui.t("Fundar un gremio", 22, Ui.ORO, Ui.titular, 1))
	if not _funda:
		_der.add_child(Ui.hueco())
		_der.add_child(Estandarte.new(0, 0, 190))
		for q in [["g:mision", "Encargos semanales entre todos"], ["g:craneo", "Jefes gigantes con vida compartida"], ["g:espadas", "Guerras contra otros gremios"], ["g:subir", "Mejoras permanentes para cada miembro"], ["g:chat", "Chat propio y tienda de emblemas"]]:
			var f := Ui.fil(10)
			f.add_child(Ui.ico(q[0], 24, Color("#ffe3ac")))
			f.add_child(Ui.t(q[1], 17, Ui.TXT))
			_der.add_child(f)
		_der.add_child(Ui.hueco())
		var b := Ui.b("Fundar el mío · %s de oro" % Datos.miles(G.cost), "oro", func() -> void:
			_funda = true
			_fundar(), 19)
		b.custom_minimum_size.y = 58
		_der.add_child(b)
		_der.add_child(Ui.t("Hace falta un héroe de nivel %d" % int(G.lvl), 15, Ui.TENUE, null, 1))
		return
	var fi := Ui.fil(12)
	var es := Estandarte.new(_f.e, _f.c, 130)
	fi.add_child(es)
	var c := Ui.col(7)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var n := Ui.campo("Nombre del gremio", 24, _f.n)
	n.text_changed.connect(func(s: String) -> void: _f.n = s)
	var s_ := Ui.campo("Sigla (2 a 5 letras)", 5, _f.s)
	s_.text_changed.connect(func(s: String) -> void: _f.s = s.to_upper())
	c.add_child(n)
	c.add_child(s_)
	fi.add_child(c)
	_der.add_child(fi)
	var em := _emblemas(_f, es)
	(em.get_child(0) as GridContainer).columns = 12
	_der.add_child(em)
	var l := Ui.campo("Lema (opcional)", 120, _f.l)
	l.text_changed.connect(func(s: String) -> void: _f.l = s)
	_der.add_child(l)
	_der.add_child(Ui.casilla("Entrada libre", _f.a, func(v: bool) -> void: _f.a = v))
	_der.add_child(Ui.hueco())
	var b := Ui.fil(10)
	var ok := Ui.b("Fundar · %s de oro" % Datos.miles(G.cost), "oro", func() -> void:
		var x: Variant = await Ui.opera("gremio_funda", _f)
		if x != null:
			Sonido.toca("fanfarria")
			Ui.aviso("¡Has fundado %s!" % _f.n, "tesoro", "me_gremio", 5.0)
			_funda = false
			_pon(x), 19)
	var no := Ui.b("Volver", "gris", func() -> void:
		_funda = false
		_fundar(), 18)
	for q in [ok, no]:
		q.custom_minimum_size.y = 54
		q.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_child(q)
	_der.add_child(b)
