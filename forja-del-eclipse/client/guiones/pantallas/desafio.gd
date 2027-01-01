extends Pantalla
## Ficha de una mazmorra, una arena o un jefe: contra quién, a qué dificultad, qué se gana y con quién entrar.

const MEDALLA := [Color("#5a5f70"), Color("#d99055"), Color("#d4dce8"), Color("#ffd24a")]

static var _ultima := {}            ## última dificultad elegida en cada sitio

var _t := ""
var _id := ""
var _dif := 0
var _izq: VBoxContainer
var _der: VBoxContainer
var _pie: HBoxContainer
var _vit: Vitrina


func monta() -> void:
	titulo = "Desafío"
	super()
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	_izq = Ui.col(4)
	var p := Ui.panel("", _izq)
	p.custom_minimum_size.x = 500
	f.add_child(p)
	var c := Ui.col(8)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(c)
	_der = Ui.col(8)
	var d := Ui.panel("", _der)
	d.size_flags_vertical = Control.SIZE_EXPAND_FILL
	c.add_child(d)
	_pie = Ui.fil(10)
	c.add_child(_pie)
	Grupo.cambia.connect(rehaz.bind(func() -> void:
		if _id != "":
			_botones()))


func abre(a: Dictionary) -> void:
	_t = a.get("tipo", _t)
	_id = a.get("id", _id)
	if _t == "jefe":
		_t = String({"region": "altar", "secreto": "secreto", "evento": "evento", "mundial": "mundial", "gremio": "gremio"}.get(Datos.jefes[_id].kind, "altar"))
	_dif = int(_ultima.get(_id, 0))
	pon_titulo(Datos.lugar(_t, _id))
	_cara()
	_pinta()
	await Destinos.pide()
	if is_inside_tree():
		if not a.has("dif") and not _ultima.has(_id) and Destinos.abierto(_id):
			# de entrada, la dificultad más alta que ya se ha abierto y aún no se ha superado
			var m := int(Destinos.de(_id).get("dif", 0))
			_dif = m if _t in ["mazmorra", "arena", "altar"] else 0
		_dif = int(a.get("dif", _dif))
		_pinta()


func refresca(q: Dictionary) -> void:
	if _id == "":
		return
	if q.is_empty() or q.has("ch"):
		await Destinos.pide()
		if not is_inside_tree():
			return
	if q.is_empty() or q.has("doc") or q.has("ch"):
		_pinta()


## Modo de partida que corresponde al sitio.
func _modo() -> String:
	return _t


func _jefe() -> String:
	return Datos.mazmorras[_id].boss if _t == "mazmorra" else "" if _t == "arena" else _id


func _destino() -> Dictionary:
	return {"modo": _modo(), "ref": _id, "dif": _dif}


# ───────────────────────── el rival ─────────────────────────
func _cara() -> void:
	Pantalla.vacia(_izq)
	_vit = Vitrina.new()
	_vit.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_vit.custom_minimum_size.y = 250
	_izq.add_child(_vit)
	var b := _jefe()
	if b == "":
		# arena: el enemigo más corpulento de la región
		var a: Dictionary = Datos.arenas[_id]
		var mejor := ""
		for m: String in Datos.reg[a.reg].mobs:
			if mejor == "" or float(Datos.mobs[m].get("r", .5)) > float(Datos.mobs[mejor].get("r", .5)):
				mejor = m
		var mm: Dictionary = Datos.mobs[mejor]
		_vit.criatura("bicho/" + String(mm.model), 2.0, _tinte(mm))
		_vit.luz = Color("#ff8a4a")
		_izq.add_child(Ui.t(a.name, 23, Ui.ORO, Ui.titular, 1))
		_izq.add_child(Ui.t(Datos.reg[a.reg].name, 16, Ui.SUAVE, null, 1))
		var p := Ui.parrafo("Cincuenta oleadas, cada una más dura que la anterior. Cada cinco viene un campeón y cada diez, un jefe. Cada tres eliges un don para el resto del combate. Retírate cuando quieras: tu marca se guarda.", 16, Ui.TXT)
		p.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_izq.add_child(p)
		return
	var bo: Dictionary = Datos.jefes[b]
	if bo.model == "j_reflejo":
		_vit.heroe(Aspecto.de_heroe(Sesion.heroe(), Sesion.equipo()))
		_vit.luz = Color("#7a4aff")
	else:
		_vit.criatura("jefe/" + String(bo.model).trim_prefix("j_"), 2.0, _tinte(bo))
		_vit.luz = Color("#ff5a3a")
		_vit.alto = 2.35
	_vit.giro = .45
	_izq.add_child(Ui.t(bo.name, 23, Ui.ORO, Ui.titular, 1))
	_izq.add_child(Ui.t(bo.title, 16, Ui.SUAVE, Ui.cursiva, 1))
	var f := Ui.fil(16)
	f.alignment = BoxContainer.ALIGNMENT_CENTER
	var dbl: Array = bo.weak if bo.get("weak") is Array else []
	for q in [["Débil a", dbl, Ui.BIEN], ["Resiste", (bo.res as Dictionary).keys().filter(func(k: String) -> bool: return float(bo.res[k]) >= 30) if bo.get("res") is Dictionary else [], Ui.MAL]]:
		if q[1].is_empty():
			continue
		var x := Ui.fil(5)
		x.add_child(Ui.t(q[0], 16, q[2]))
		for e: String in q[1]:
			x.add_child(Ui.ico("st_d_" + e if Ui.hay("st_d_" + e) else "st_atk", 28))
			x.add_child(Ui.t(Datos.ELEM_N.get(e, e), 16, Ui.TXT))
		f.add_child(x)
	_izq.add_child(f)
	_izq.add_child(Ui.t("%d fase%s" % [bo.phases.size(), "" if bo.phases.size() == 1 else "s"], 15, Ui.TENUE, null, 1))


static func _tinte(d: Dictionary) -> Color:
	if not d.has("tint"):
		return Color(1, 1, 1, 0)
	var c := Color(d.tint)
	c.a = .55
	return c


# ───────────────────────── la ficha ─────────────────────────
func _nivel() -> int:
	match _t:
		"mazmorra":
			return int(Datos.mazmorras[_id].lvl)
		"arena":
			return int(Datos.arenas[_id].lvl)
	var b: Dictionary = Datos.jefes[_id]
	if b.get("reg", "") != "" and Datos.reg.has(b.reg):
		return int(Datos.reg[b.reg].lvl[1])
	return int(Sesion.heroe().get("lvl", 1))


func _pinta() -> void:
	Pantalla.vacia(_der)
	var l := Ui.col(9)
	var desc: String = Datos.mazmorras[_id].desc if _t == "mazmorra" else Datos.reg[Datos.arenas[_id].reg].desc if _t == "arena" else Datos.jefes[_id].lore
	l.add_child(Ui.parrafo("«%s»" % desc, 17, Ui.SUAVE, Ui.cursiva))
	var con_dif := _t in ["mazmorra", "arena", "altar"]
	var d: Dictionary = Datos.difs[_dif]
	var nv := _nivel()
	var suyo := nv + (int(d.lvl) if con_dif else 0)
	var mio := int(Sesion.heroe().get("lvl", 1))
	if con_dif:
		l.add_child(Ui.t("Dificultad", 18, Ui.ORO, Ui.titular))
		var s := Dificultades.new(_id, _dif, false)
		s.elige.connect(func(i: int) -> void:
			_dif = i
			_ultima[_id] = i
			_pinta())
		l.add_child(s)
		l.add_child(Ui.parrafo(d.desc, 16, Ui.TXT))
		if _dif > 0:
			var x := ["Vida enemiga ×%s" % Ficha.num(float(d.hp)), "daño ×%s" % Ficha.num(float(d.dmg)), "ritmo ×%s" % Ficha.num(float(d.spd)), "experiencia ×%s" % Ficha.num(float(d.xp)), "botín ×%s" % Ficha.num(float(d.loot))]
			l.add_child(Ui.parrafo(" · ".join(x), 15, Ui.SUAVE))
		if _dif == 4:
			var af: Variant = Sesion.E.get("mundo", {}).get("af")
			if af is Array:
				var p := Ui.col(2)
				p.add_child(Ui.t("Eclipse de esta semana", 16, Ui.LILA, Ui.titular))
				for k in af:
					var a: Dictionary = Datos.eclipse.get(k, {})
					if not a.is_empty():
						p.add_child(Ui.rico("[b][color=#%s]%s.[/color][/b] %s" % [Color(a.color).lerp(Color.WHITE, .3).to_html(false), a.name, a.desc], 15))
				l.add_child(Ui.panel("Hundido", p))
	var fi := Ui.fil(8)
	fi.add_child(_dato("Nivel del enemigo" if _t != "mazmorra" else "Nivel", str(suyo) if _t != "mundial" else str(nv), Ui.BIEN if mio >= suyo else Ui.ORO if mio >= suyo - 3 else Ui.MAL))
	fi.add_child(_dato("Tu nivel", str(mio), Ui.TXT))
	if _t == "mazmorra":
		fi.add_child(_dato("Salas", str(int(Datos.mazmorras[_id].rooms)), Ui.TXT))
	fi.add_child(_dato("Jugadores", "1 a 12" if _t == "mundial" else "1 a 4", Ui.TXT))
	var m := _marca()
	if m[0] != "":
		fi.add_child(_dato(m[1], m[0], Ui.ORO, m[2]))
	l.add_child(fi)
	_botin(l)
	var g: String = Datos.jefes[_jefe()].get("guide", "") if _jefe() != "" else ""
	if g != "":
		l.add_child(Ui.t("Lo que se cuenta del combate", 18, Ui.ORO, Ui.titular))
		l.add_child(Ui.parrafo(g, 16, Ui.TXT))
	_der.add_child(Ui.desliza(l))
	_botones()


func _dato(k: String, v: String, c: Color, medalla := 0) -> Control:
	var x := Ui.col(-3)
	x.add_child(Ui.t(k, 14, Ui.SUAVE, null, 1))
	if medalla > 0:
		var f := Ui.fil(4)
		f.alignment = BoxContainer.ALIGNMENT_CENTER
		f.add_child(Ui.ico("g:medalla", 22, MEDALLA[medalla]))
		f.add_child(Ui.t(v, 21, c, Ui.gorda, 1))
		x.add_child(f)
	else:
		x.add_child(Ui.t(v, 21, c, Ui.gorda, 1))
	var p := Ui.panel("Hundido", x)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return p


## Mejor marca en la dificultad elegida: [texto, título, medalla].
func _marca() -> Array:
	var r: Variant = Sesion.doc("rec")
	if not r is Dictionary:
		return ["", "", 0]
	match _t:
		"mazmorra":
			var md := int(r.get("med:%s:%d" % [_id, _dif], 0))
			var v := int(r.get("maz:" + _id, 0))
			if v > 0 and int(v / 100000.0) == _dif:
				return [Datos.tiempo((36000 - v % 100000) / 10.0), "Mejor tiempo", md]
			if md > 0:
				return ["Superada", "Medalla", md]
		"arena":
			var v := int(r.get("are:" + _id, 0))
			if v > 0 and int(v / 1000.0) == _dif:
				return [str(v % 1000), "Mejor oleada", clampi(int(v % 1000 / 10.0), 0, 3)]
		_:
			var v := int(r.get("jefe:%s:%d" % [_id, _dif], 0))
			if v > 0:
				return [Datos.tiempo((36000 - v) / 10.0), "Mejor tiempo", 0]
	return ["", "", 0]


func _botin(l: VBoxContainer) -> void:
	var b := _jefe()
	var clase: String = Sesion.heroe().get("cls", "caballero")
	var li := []
	var un := []
	if b != "":
		for u: Dictionary in Datos.bruto.objetos.uniques:
			if u.src == "boss:" + b:
				un.append(u)
	for u: Dictionary in un:
		li.append(Rejilla.de_def(u.id, int(u.rar), clase))
	var reg: String = Datos.arenas[_id].reg if _t == "arena" else Datos.mazmorras[_id].reg if _t == "mazmorra" else Datos.jefes[_id].get("reg", "")
	if reg != "":
		var ms := []
		for k: String in Datos.materiales:
			if Datos.materiales[k].get("reg", "") == reg:
				ms.append(k)
		ms.sort_custom(func(x: String, y: String) -> bool: return int(Datos.materiales[x].tier) < int(Datos.materiales[y].tier))
		for k: String in ms.slice(1 if _t != "arena" else 0):
			li.append(Rejilla.de_cosa(k, ""))
	if _t == "mazmorra":
		li.append(Rejilla.de_cosa("esquirla_fusion", ""))
	if _t in ["mazmorra", "altar"] and _dif >= 3:
		li.append(Rejilla.de_cosa("alma_ancestral", ""))
	if li.is_empty():
		return
	l.add_child(Ui.t("Botín destacado", 18, Ui.ORO, Ui.titular))
	var r := Rejilla.new(60)
	r.pon(li)
	r.toca.connect(func(i: int) -> void: Fichas.cosa(li[i]))
	l.add_child(r)
	var cj := []
	for s: Dictionary in Datos.bruto.objetos.sets:
		var src: String = s.src
		var vale: bool = (_t == "mazmorra" and src.begins_with("mazmorra:") and _dif >= int(src.get_slice(":", 1)) - 1) or (src == "infernal" and _dif >= 3 and _t in ["mazmorra", "altar"])
		if vale and (s.get("cls") == null or s.cls == clase):
			cj.append(s.name)
	if not cj.is_empty():
		l.add_child(Ui.parrafo("Piezas de conjunto: %s." % ", ".join(cj), 15, Color("#8fe39a")))


# ───────────────────────── entrar ─────────────────────────
func _botones() -> void:
	Pantalla.vacia(_pie)
	var no := Destinos.por(_id, _dif)
	if no != "" and Destinos.d.size() > 0:
		var p := Ui.fil(8)
		p.add_child(Ui.ico("g:candado", 26, Ui.MAL))
		p.add_child(Ui.parrafo(no, 17, Color("#ffb0a4")))
		var h := Ui.panel("Hundido", p)
		h.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_pie.add_child(h)
		return
	if Viaje.en_grupo():
		if Grupo.soy_jefe():
			_bot("Elegir para la sala", "oro", func() -> void: Viaje.a(_destino()), "g:grupo")
		else:
			_pie.add_child(Ui.parrafo("Estás en un grupo: quien dirige la sala elige la próxima partida.", 17, Ui.SUAVE))
			_bot("Ver la sala", "azul", func() -> void: Ui.abre("multijugador"), "g:grupo")
		return
	_bot("Entrar", "oro", func() -> void: Viaje.a(_destino()), "g:espadas")
	if _t == "mundial":
		return
	_bot("Con amigos", "azul", _amigos, "g:amigo")
	_bot("Buscar grupo", "azul", func() -> void:
		if await Grupo.rapida(_destino()):
			Ui.abre("multijugador"), "g:lupa")


func _bot(t: String, e: String, cb: Callable, ic: String) -> void:
	var b := Ui.b(t, e, cb, 20, ic)
	b.custom_minimum_size.y = 62
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_pie.add_child(b)


func _amigos() -> void:
	if Grupo.dentro():
		Grupo.ordena({"k": "act", "d": _destino()})
	elif not await Grupo.crea(_destino()):
		return
	Ui.abre("multijugador", {"ver": "amigos"})
