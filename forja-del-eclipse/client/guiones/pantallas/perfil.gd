extends Pantalla
## Ficha pública de un jugador: su héroe, su equipo y sus hazañas.

const HECHOS := [["kills", "Enemigos vencidos", "g:calavera"], ["bosses", "Jefes derrotados", "g:craneo"], ["worldbosses", "Jefes mundiales", "g:mundo"], ["dungeons", "Mazmorras superadas", "g:puerta"], ["coops", "Partidas en grupo", "g:grupo"],
	["max:fosa", "Piso más hondo de la Fosa", "g:pozo"], ["max:oleada", "Mejor oleada", "g:coliseo"], ["max:golpe", "Golpe más fuerte", "g:punyo"], ["pvp_wins", "Victorias en el Coliseo", "g:espadas"], ["secretreg", "Secretos encontrados", "g:secreto"], ["rar:6", "Objetos ancestrales", "g:eclipse"], ["max:prestigio", "Prestigio más alto", "g:corona"]]

var _p := {}
var _vit: Vitrina


func _init() -> void:
	super()
	monedas = []


func monta() -> void:
	titulo = "Jugador"
	super()


func abre(a: Dictionary) -> void:
	var d := {}
	if a.get("u", "") != "":
		d.u = a.u
	elif a.get("n", "") != "":
		d.n = a.n
	else:
		d.u = Red.uid
	Pantalla.vacia(cuerpo)
	cuerpo.add_child(Giro.con("Buscando al jugador…"))
	var x: Variant = await Ui.llama("perfil", d)
	await Amigos.pide()
	if not is_inside_tree():
		return
	if x == null:
		Ui.cierra(self)
		return
	_p = x
	_pinta()


func refresca(q: Dictionary) -> void:
	if q.has("amigos") and not _p.is_empty():
		_pinta()


func _pinta() -> void:
	Pantalla.vacia(cuerpo)
	var yo: bool = _p.uid == Red.uid
	pon_titulo(_p.nick)
	var h: Dictionary = _p.heroe if _p.get("heroe") is Dictionary else {}
	var col: Color = Datos.CLASE_C.get(h.get("c", ""), Ui.ORO)
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	# el héroe
	var c := Ui.col(4)
	c.add_child(Ui.t(_p.nick, 26, Ui.ORO, Ui.titular, 1))
	var ti: Dictionary = Datos.titulos.get(h.get("t", ""), {})
	if not ti.is_empty():
		c.add_child(Ui.t("«%s»" % ti.name, 17, Color(ti.color).lerp(Color.WHITE, .2), Ui.cursiva, 1))
	if not h.is_empty():
		c.add_child(Ui.t("%s · %s %d%s" % [h.n, Datos.clases[h.c].name, int(h.l), " · prestigio %d" % int(h.p) if int(h.p) > 0 else ""], 17, col.lerp(Color.WHITE, .4), null, 1))
	if _p.get("gremio", "") != "":
		c.add_child(Ui.t("‹%s› %s" % [_p.sigla, _p.gremio], 17, Color("#8cf0a0"), null, 1))
	_vit = Vitrina.new()
	_vit.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_vit.luz = col
	c.add_child(_vit)
	if not h.is_empty() and h.get("look") is Dictionary:
		_vit.heroe(Aspecto.jugador(h.look))
		c.add_child(Ui.t("Poder %s" % Datos.miles(int(h.pw)), 21, Ui.ORO, Ui.gorda, 1))
	var a := Amigos.de(_p.uid)
	var v := "Eres tú" if yo else Persona.donde(a) if int(a.get("st", -1)) == 0 else "Visto " + Persona.hace(Sesion.ahora() - float(_p.vista))
	c.add_child(Ui.t(v, 15, Ui.SUAVE, null, 1))
	var p := Ui.panel("", c)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.size_flags_stretch_ratio = .8
	f.add_child(p)
	# equipo y hazañas
	var d := Ui.col(7)
	if h.get("it") is Array and not h.it.is_empty():
		d.add_child(Ui.t("Equipo", 19, Ui.ORO, Ui.titular))
		var r := Rejilla.new(66, 6)
		var l: Array = h.it.duplicate()
		var orden := Datos.ranuras.map(func(q: Dictionary) -> String: return q.id)
		l.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return orden.find(x.eq) < orden.find(y.eq))
		r.pon(l.map(func(it: Dictionary) -> Dictionary:
			var e := Rejilla.de_item(it, h.c)
			e.w = false
			e.k = false
			e.e = false
			return e), maxi(0, 12 - l.size()))
		r.toca.connect(func(i: int) -> void: _objeto(l[i], h))
		d.add_child(r)
	d.add_child(Ui.t("Hazañas", 19, Ui.ORO, Ui.titular))
	var g := Ui.malla(2, 18, 3)
	var est: Dictionary = _p.get("est", {})
	for q in HECHOS:
		var n := int(est.get(q[0], 0))
		if n == 0 and q[0] in ["max:prestigio", "rar:6"]:
			continue
		var x := Ui.fil(7)
		x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		x.add_child(Ui.ico(q[2], 22, Color("#ffe3ac")))
		var t := Ui.t(q[1], 16, Ui.SUAVE)
		t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		x.add_child(t)
		x.add_child(Ui.t(Datos.miles(n) if n < 1e7 else Datos.corto(n), 17, Ui.TXT, Ui.gorda))
		g.add_child(x)
	for q in [["Logros", "%d de %d" % [int(_p.get("logros", 0)), Datos.logros.size()], "g:trofeo"], ["Tiempo de juego", "%d h" % int(float(est.get("segundos", 0)) / 3600), "g:reloj"]]:
		var x := Ui.fil(7)
		x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		x.add_child(Ui.ico(q[2], 22, Color("#ffe3ac")))
		var t := Ui.t(q[0], 16, Ui.SUAVE)
		t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		x.add_child(t)
		x.add_child(Ui.t(q[1], 17, Ui.TXT, Ui.gorda))
		g.add_child(x)
	var z := Ui.col(7)
	z.add_child(g)
	var pvp: Variant = _p.get("pvp")
	if pvp is Dictionary and not pvp.is_empty():
		z.add_child(Ui.divisor())
		z.add_child(Ui.t("Coliseo", 19, Ui.ORO, Ui.titular))
		for m: Dictionary in Datos.econ.pvp.modes:
			if not pvp.has(m.id):
				continue
			var s: Dictionary = pvp[m.id]
			var rg := Rango.de(float(s.r))
			var x := Ui.fil(8)
			x.add_child(Ui.ico("g:laurel", 24, Color(rg.color)))
			var t := Ui.t(m.name, 17, Ui.TXT)
			t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			x.add_child(t)
			x.add_child(Ui.t("%s · %d" % [rg.name, int(s.r)], 17, Color(rg.color).lerp(Color.WHITE, .25), Ui.gorda))
			x.add_child(Ui.t("%d V · %d D" % [int(s.w), int(s.l)], 16, Ui.SUAVE))
			z.add_child(x)
	d.add_child(Ui.desliza(z))
	var pd := Ui.panel("", d)
	pd.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pd.size_flags_stretch_ratio = 1.15
	f.add_child(pd)
	# acciones
	var o := Ui.col(9)
	o.custom_minimum_size.x = 214
	f.add_child(o)
	var bs := []
	if yo:
		bs = [["Mi héroe", "oro", func() -> void: Ui.abre("heroe"), "g:persona"], ["Logros", "azul", func() -> void: Ui.abre("misiones", {"ver": "logros"}), "g:trofeo"], ["Clasificaciones", "azul", func() -> void: Ui.abre("clasificaciones"), "g:laurel"], ["Compartir nombre", "gris", func() -> void: Compartir.texto("Juega conmigo a Forja del Eclipse. Mi nombre de jugador es %s" % _p.nick), "g:compartir"]]
	else:
		var st := int(a.get("st", -1))
		if st != 3:
			bs.append(["Invitar a jugar", "verde", func() -> void: Persona.invita(_p.uid, _p.nick), "g:grupo"])
		if st == 0:
			bs.append(["Mensaje", "azul", func() -> void: Ui.abre("chat", {"con": _p.uid, "n": _p.nick}), "g:chat"])
		elif st == 1:
			bs.append(["Solicitud enviada", "gris", func() -> void: pass, "g:amigo"])
		elif st != 3:
			bs.append(["Aceptar amistad" if st == 2 else "Añadir amigo", "oro", func() -> void: Persona.pide(_p.uid), "g:amigo"])
		bs.append(["Más opciones", "gris", func() -> void: Persona.opciones(_p.uid, _p.nick), "g:lista"])
	for q in bs:
		var b := Ui.b(q[0], q[1], q[2], 18, q[3])
		b.custom_minimum_size.y = 56
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		o.add_child(b)
	o.add_child(Ui.hueco())
	o.add_child(Ui.t("Forjado desde el", 14, Ui.TENUE, null, 1))
	var fe := Time.get_datetime_dict_from_unix_time(int(_p.creada))
	o.add_child(Ui.t("%d/%d/%d" % [fe.day, fe.month, fe.year], 16, Ui.SUAVE, null, 1))


func _objeto(it: Dictionary, h: Dictionary) -> void:
	var d := Ui.dialogo("", 520)
	var f := Ficha.new()
	f.pon(it, h.c, {}, false)
	f.custom_minimum_size.y = 430
	d[1].add_child(f)
	var b := Ui.b("Cerrar", "gris", func() -> void: Ui.quita_dialogo(d[0]))
	b.custom_minimum_size.x = 160
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	d[1].add_child(b)
