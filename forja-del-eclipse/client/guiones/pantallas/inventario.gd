extends Pantalla
## Mesa de trabajo del héroe: inventario, equipamiento, forja y encantamientos.

const TAB := [["bolsa", "Inventario", "g:bolsa"], ["equipo", "Equipamiento", "g:equipo"], ["forja", "Forja", "g:forja"], ["encanta", "Encantamientos", "g:luna"]]
const FIL := [["", "Todo"], ["arma", "Armas"], ["armadura", "Armadura"], ["joya", "Joyas"], ["mat", "Materiales"], ["gema", "Gemas"]]
const ORD := {"nuevo": "Más nuevos", "poder": "Poder", "rareza": "Rareza", "nivel": "Nivel"}

var _ver := "bolsa"
var _fil := ""
var _alijo := false
var _multi := false
var _sel: Variant = null           ## id de objeto (int) o clave de material (String)
var _ran := "arma"
var _tabs: HBoxContainer
var _rej: Rejilla
var _det: VBoxContainer
var _pie: HBoxContainer
var _filas: Container
var _man: Maniqui
var _taller: Taller
var _firma := ""


func monta() -> void:
	super()
	_tabs = pestanas(TAB, _ver, _cambia_tab)
	cabecera.add_child(_tabs)
	cabecera.move_child(_tabs, 2)


func abre(a: Dictionary) -> void:
	var v: String = a.get("ver", "")
	if v == "alijo":
		_alijo = true
		v = "bolsa"
	if v in ["bolsa", "equipo", "forja", "encanta"]:
		_ver = v
	if a.has("it"):
		_sel = int(a.it)
	_pon_tab()
	if _ver == "forja" and a.has("op"):
		_taller.pon_op(a.op, int(a.get("it", 0)))
	elif _ver in ["forja", "encanta"] and a.has("it"):
		_taller.elige(int(a.it))


func _cambia_tab(k: String) -> void:
	_ver = k
	_pon_tab()


func _pon_tab() -> void:
	for x in _tabs.get_children():
		x.button_pressed = x.get_meta("clave") == _ver
	Pantalla.vacia(cuerpo)
	_rej = null
	_man = null
	_taller = null
	_firma = ""
	match _ver:
		"bolsa":
			_m_bolsa()
		"equipo":
			_m_equipo()
		_:
			_taller = Taller.new(_ver == "encanta")
			cuerpo.add_child(_taller)


func refresca(q: Dictionary) -> void:
	if not (q.is_empty() or q.has("it") or q.has("mat") or q.has("ch") or q.has("cur") or q.has("doc")):
		return
	match _ver:
		"bolsa":
			_pinta_bolsa()
		"equipo":
			_pinta_equipo()
		_:
			_taller.refresca()


func vuelve() -> bool:
	if _multi:
		_multi = false
		_pinta_bolsa()
		return true
	return false


func al_cerrar() -> void:
	_visto()


## Al salir, lo nuevo deja de serlo.
func _visto() -> void:
	var l := []
	for it in Sesion.bolsa():
		if it.get("w", false):
			l.append(int(it.id))
	if not l.is_empty() and Red.vivo():
		Sesion.opera("visto", {"its": l.slice(0, 400)})


static func clase() -> String:
	return Sesion.heroe().get("cls", "")


# ───────────────────────── inventario ─────────────────────────
func _m_bolsa() -> void:
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	var c := Ui.col(8)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.size_flags_stretch_ratio = 1.42
	f.add_child(c)
	var t := Ui.fil(3)
	var g := ButtonGroup.new()
	for q in FIL:
		var b := Ui.pestana(q[1], func() -> void:
			_fil = q[0]
			_multi = false
			_sel = null
			_pinta_bolsa(), g, _fil == q[0])
		b.add_theme_font_size_override("font_size", Ui.tam(16))
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		t.add_child(b)
	c.add_child(t)
	_rej = Rejilla.new(82)
	_rej.toca.connect(_toca)
	_rej.mantiene.connect(func(i: int) -> void:
		if _rej.L[i].it is Dictionary and not _multi:
			_multi = true
			_pinta_bolsa()
			_toca(i))
	var p := Ui.panel("Hundido", Ui.desliza(_rej))
	p.size_flags_vertical = Control.SIZE_EXPAND_FILL
	c.add_child(p)
	_pie = Ui.fil(8)
	_pie.custom_minimum_size.y = 50
	c.add_child(_pie)
	_det = Ui.col(8)
	var d := Ui.panel("", _det)
	d.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(d)
	_pinta_bolsa()


func _va(it: Dictionary) -> bool:
	var s: String = Datos.objetos.get(it.d, {}).get("slot", "")
	match _fil:
		"arma":
			return s in ["arma", "secundaria"]
		"armadura":
			return s in Aspecto.PIEZAS
		"joya":
			return s in ["amuleto", "anillo", "reliquia"]
	return true


static func ordena(l: Array, por: String) -> void:
	match por:
		"poder":
			l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.pw) > float(b.pw) if a.pw != b.pw else int(a.id) > int(b.id))
		"rareza":
			l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.r) > float(b.r) if a.r != b.r else float(a.pw) > float(b.pw))
		"nivel":
			l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.l) > float(b.l) if a.l != b.l else float(a.pw) > float(b.pw))
		_:
			l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return int(a.id) > int(b.id))


func _entradas() -> Array:
	var o := []
	if _fil in ["mat", "gema"]:
		var m: Dictionary = Sesion.E.get("mat", {})
		var ks := m.keys().filter(func(k: String) -> bool: return float(m[k]) > 0 and k.begins_with("g_") == (_fil == "gema"))
		if _fil == "gema":
			ks.sort_custom(func(a: String, b: String) -> bool: return a.get_slice(":", 1) + a > b.get_slice(":", 1) + b)
		else:
			var ord := Datos.materiales.keys()
			ks.sort_custom(func(a: String, b: String) -> bool: return ord.find(a) < ord.find(b))
		for k: String in ks:
			o.append(Rejilla.de_cosa(k, m[k]))
		return o
	var l := Sesion.bolsa(_alijo).filter(_va)
	ordena(l, Config.v("orden"))
	var cl := clase()
	var pu := Sesion.equipo()
	for it in l:
		var x := Rejilla.de_item(it, cl, pu)
		if x.get("ajena", false):
			x.off = true
		o.append(x)
	return o


func _pinta_bolsa() -> void:
	if _rej == null:
		return
	var marc := {}
	for i in _rej.multi:
		if i < _rej.L.size() and _rej.L[i].it is Dictionary:
			marc[int(_rej.L[i].it.id)] = 1
	var l := _entradas()
	var cab := int(Datos.econ.progress.bag) + int(Sesion.doc("bol", 0))
	var tope := int(Datos.econ.progress.stash) if _alijo else cab
	var hu := 0
	if _fil == "":
		hu = maxi(0, tope - l.size())
	_rej.pon(l, mini(hu, 60) if hu > 0 else maxi(0, 24 - l.size()))
	_rej.sel = -1
	for i in l.size():
		var x: Variant = l[i].it
		if x is Dictionary:
			if _multi and marc.has(int(x.id)):
				_rej.multi[i] = 1
			if not _multi and _sel is int and int(x.id) == _sel:
				_rej.sel = i
		elif _sel is String and x == _sel:
			_rej.sel = i
	if _rej.sel < 0 and not _multi and not l.is_empty():
		_rej.sel = 0
		_sel = int(l[0].it.id) if l[0].it is Dictionary else l[0].it
	_rej.queue_redraw()
	_pinta_pie(tope)
	_detalle()


func _toca(i: int) -> void:
	if i >= _rej.L.size():
		return
	var x: Variant = _rej.L[i].it
	if _multi and x is Dictionary:
		if x.get("k", false):
			Ui.aviso("Ese objeto está bloqueado", "aviso")
		elif _rej.multi.has(i):
			_rej.multi.erase(i)
		else:
			_rej.multi[i] = 1
		_rej.queue_redraw()
		_pinta_pie(0)
		return
	_sel = int(x.id) if x is Dictionary else x
	_rej.sel = i
	_rej.queue_redraw()
	_detalle()


func _marcados() -> Array:
	var o := []
	for i in _rej.multi:
		o.append(_rej.L[i].it)
	return o


func _pinta_pie(tope: int) -> void:
	Pantalla.vacia(_pie)
	if _multi:
		var m := _marcados()
		var oro := 0.0
		for it in m:
			oro += float(it.get("sv", 0))
		_pie.add_child(Ui.t("%d marcados" % m.size(), 17, Ui.TXT, Ui.gorda))
		_pie.add_child(_bp("Marcar…", "azul", _marca))
		_pie.add_child(Ui.hueco())
		var v := _bp("Vender %s" % Datos.corto(oro) if oro > 0 else "Vender", "gris", func() -> void: _vende(m), "mo_oro")
		var d := _bp("Desguazar", "oro", func() -> void: _desguaza(m), "g:martillo")
		var a := _bp("Sacar" if _alijo else "Guardar", "azul", func() -> void: _guarda(m), "g:cofre")
		for b in [v, d, a]:
			b.disabled = m.is_empty()
			_pie.add_child(b)
		_pie.add_child(Ui.bi("g:no", func() -> void:
			_multi = false
			_pinta_bolsa(), 44))
		return
	var n := Sesion.bolsa(_alijo).size()
	_pie.add_child(Ui.ico("me_alijo" if _alijo else "me_bolsa", 34))
	_pie.add_child(Ui.t("%d / %d" % [n, tope], 19, Ui.MAL if n >= tope else Ui.TXT, Ui.gorda))
	_pie.add_child(Ui.hueco())
	if not _fil in ["mat", "gema"]:
		_pie.add_child(_bp(ORD.get(Config.v("orden"), "Orden"), "gris", _orden, "g:filtro"))
		_pie.add_child(_bp("Seleccionar", "gris", func() -> void:
			_multi = true
			_pinta_bolsa(), "g:ok"))
	_pie.add_child(_bp("Ver bolsa" if _alijo else "Alijo", "azul", func() -> void:
		_alijo = not _alijo
		_sel = null
		if _fil in ["mat", "gema"]:
			_fil = ""
			_pon_tab()
		else:
			_pinta_bolsa(), "g:cofre"))


static func _bp(t: String, e: String, cb: Callable, ic := "") -> Button:
	var b := Ui.b(t, e, cb, 16, ic)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return b


func _orden() -> void:
	var ks := ORD.keys()
	Config.pon("orden", ks[(ks.find(Config.v("orden")) + 1) % ks.size()])
	_pinta_bolsa()


## Marca de golpe todo lo que sobra hasta una rareza.
func _marca() -> void:
	var ops := []
	var es := []
	for r in 4:
		ops.append(Datos.rareza_n(r))
		es.append(["gris", "verde", "azul", "morado"][r])
	var i := await Ui.pregunta("Marcar objetos", "Se marcan los objetos hasta esa rareza que no están bloqueados ni mejoran lo que llevas puesto.", ops, es)
	if i < 0 or not is_instance_valid(_rej):
		return
	_rej.multi.clear()
	for j in _rej.L.size():
		var x: Dictionary = _rej.L[j]
		if x.it is Dictionary and int(x.r) <= i and not x.get("k", false) and x.get("up", 0) != 1:
			_rej.multi[j] = 1
	_rej.queue_redraw()
	_pinta_pie(0)


func _ids(l: Array) -> Array:
	return l.map(func(it: Dictionary) -> int: return int(it.id))


func _vende(l: Array) -> void:
	var oro := 0.0
	var alto := 0
	for it in l:
		oro += float(it.get("sv", 0))
		if int(it.r) >= 4:
			alto += 1
	var t := "Recibirás [b]%s de oro[/b] por %d objeto%s." % [Datos.miles(oro), l.size(), "" if l.size() == 1 else "s"]
	if alto > 0:
		t += "\n[color=#ff8a70]Hay %d de rareza legendaria o superior.[/color]" % alto
	if await Ui.pregunta("Vender", t, ["Vender", "Cancelar"], ["oro", "gris"]) != 0:
		return
	if await _lotes("vender", _ids(l)):
		Sonido.toca("oro")
		_multi = false
		_pinta_bolsa()


func _desguaza(l: Array) -> void:
	var alto := 0
	for it in l:
		if int(it.r) >= 4:
			alto += 1
	var t := "%d objeto%s se convertirá%s en piedras de forja y materiales." % [l.size(), "" if l.size() == 1 else "s", "" if l.size() == 1 else "n"]
	if alto > 0:
		t += "\n[color=#ff8a70]Hay %d de rareza legendaria o superior.[/color]" % alto
	if await Ui.pregunta("Desguazar", t, ["Desguazar", "Cancelar"], ["oro", "gris"]) != 0:
		return
	if await _lotes("desguazar", _ids(l)):
		Sonido.toca("quiebre")
		_multi = false
		_pinta_bolsa()


func _guarda(l: Array) -> void:
	if await _lotes("alijo", _ids(l), {"v": not _alijo}):
		_multi = false
		_pinta_bolsa()


func _lotes(op: String, ids: Array, extra := {}) -> bool:
	for i in range(0, ids.size(), 200):
		var d := extra.duplicate()
		d.its = ids.slice(i, i + 200)
		if await Ui.opera(op, d) == null:
			return false
	return true


# ───────────────────────── detalle ─────────────────────────
func _detalle() -> void:
	Pantalla.vacia(_det)
	if _sel == null or _rej.L.is_empty():
		var v := Ui.col(10)
		v.size_flags_vertical = Control.SIZE_EXPAND_FILL
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		v.add_child(_centro(Ui.ico("me_alijo" if _alijo else "me_bolsa", 96, Color(1, 1, 1, .55))))
		v.add_child(Ui.t("El alijo está vacío" if _alijo else "Aquí no hay nada todavía", 19, Ui.SUAVE, null, 1))
		_det.add_child(v)
		return
	if _sel is String:
		_det_cosa(_sel)
		return
	var it := Sesion.item(_sel)
	if it.is_empty():
		return
	var f := Ficha.new()
	f.grande = true
	f.pon(it, clase(), Sesion.equipo())
	_det.add_child(Ui.desliza(f))
	_det.add_child(acciones(it))


static func _centro(c: Control) -> Control:
	c.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	return c


## Botones de un objeto de la bolsa.
func acciones(it: Dictionary) -> Control:
	var c := Ui.col(6)
	var h := Sesion.heroe()
	var a := Ui.fil(8)
	var puesto: bool = it.get("eq", "") != ""
	var e := Ui.b("Quitar" if puesto else "Equipar", "azul", func() -> void: _equipa(it), 19)
	e.disabled = not puesto and (not Aspecto.puede(clase(), it.d) or int(h.get("lvl", 1)) < int(it.get("rq", 0)) or it.get("st", false))
	var m := Ui.b("Mejorar", "oro", func() -> void: _al_taller("mejorar", it), 19)
	var n := Ui.b("Encantar", "azul", func() -> void: _al_taller("encanta", it), 19)
	for b in [e, m, n]:
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.custom_minimum_size.y = 54
		a.add_child(b)
	c.add_child(a)
	var z := Ui.fil(8)
	z.alignment = BoxContainer.ALIGNMENT_CENTER
	z.add_child(_bp("Desbloquear" if it.get("k", false) else "Bloquear", "gris", func() -> void: Ui.opera("bloquear", {"its": [int(it.id)], "v": not it.get("k", false)}), "g:abierto" if it.get("k", false) else "g:candado"))
	if not puesto:
		z.add_child(_bp("Sacar" if it.get("st", false) else "Guardar", "gris", func() -> void: Ui.opera("alijo", {"its": [int(it.id)], "v": not it.get("st", false)}), "g:cofre"))
		if not it.get("k", false) and int(it.r) < 6:
			z.add_child(_bp("Vender", "gris", func() -> void: _vende([it]), "g:moneda"))
			z.add_child(_bp("Desguazar", "gris", func() -> void: _desguaza([it]), "g:martillo"))
	c.add_child(z)
	return c


func _al_taller(op: String, it: Dictionary) -> void:
	_ver = "encanta" if op == "encanta" else "forja"
	_pon_tab()
	if _ver == "forja":
		_taller.pon_op(op, int(it.id))
	else:
		_taller.elige(int(it.id))


## Hueco al que va un objeto (de dos anillos, el vacío o el peor).
static func ranura_de(it: Dictionary, puesto: Dictionary) -> String:
	var s: String = Datos.objetos[it.d].slot
	if s != "anillo":
		return s
	if not puesto.has("anillo1"):
		return "anillo1"
	if not puesto.has("anillo2"):
		return "anillo2"
	return "anillo1" if float(puesto.anillo1.pw) <= float(puesto.anillo2.pw) else "anillo2"


func _equipa(it: Dictionary, eq := "") -> void:
	var h := Sesion.heroe()
	var r: Variant
	if it.get("eq", "") != "":
		r = await Ui.opera("equipar", {"h": int(h.id), "it": 0, "eq": it.eq})
	else:
		r = await Ui.opera("equipar", {"h": int(h.id), "it": int(it.id), "eq": eq if eq != "" else ranura_de(it, Sesion.equipo())})
	if r != null:
		Sonido.toca("puerta" if Datos.objetos[it.d].slot in Aspecto.PIEZAS else "tajo", .7)


func _det_cosa(k: String) -> void:
	var c := Ui.col(8)
	var f := Ui.fil(12)
	var t := Ui.col(1)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.alignment = BoxContainer.ALIGNMENT_CENTER
	var m: Dictionary = Datos.materiales.get(k, {})
	var ti := int(m.get("tier", 1)) if not k.begins_with("g_") else int(k.get_slice(":", 1)) + 1
	t.add_child(Ui.parrafo(Ui.nombre_de(k), 23, Datos.rareza_c(ti).lerp(Color.WHITE, .3), Ui.titular))
	t.add_child(Ui.t("Tienes %s" % Datos.miles(Ui.tengo(k)), 19, Ui.ORO, Ui.gorda))
	f.add_child(t)
	f.add_child(Ficha.Joya.new([Ui.icono_de(k), Color.WHITE], ti, 0, 140))
	c.add_child(f)
	c.add_child(Ui.divisor())
	if k.begins_with("g_"):
		var g: Dictionary = Datos.gemas[k.get_slice(":", 0)]
		var q := int(k.get_slice(":", 1))
		c.add_child(Ui.t(Ficha.linea(g.stat, float(g.v[q])), 20, Color(g.color).lerp(Color.WHITE, .45), Ui.gorda))
		c.add_child(Ui.parrafo("Engárzala en un objeto con huecos desde la forja. Se recupera intacta al cambiarla.", 17, Ui.SUAVE))
		if q < 4:
			c.add_child(Ui.parrafo("Tres iguales se combinan en una %s: %s." % [Ui.nombre_de("%s:%d" % [k.get_slice(":", 0), q + 1]), Ficha.linea(g.stat, float(g.v[q + 1]))], 17, Ui.SUAVE))
		_det.add_child(Ui.desliza(c))
		var b := Ui.b("Ir a las gemas", "oro", func() -> void:
			_ver = "forja"
			_pon_tab()
			_taller.pon_op("gemas"), 19)
		_det.add_child(b)
		return
	if m.get("desc", "") != "":
		c.add_child(Ui.parrafo("«%s»" % m.desc, 17, Color("#b9a988"), Ui.cursiva))
	if m.get("src", "") != "":
		c.add_child(Ui.parrafo("Se consigue: %s" % m.src, 17))
	if m.has("reg") and m.reg != null and Datos.reg.has(m.reg):
		c.add_child(Ui.parrafo("Región: %s" % Datos.reg[m.reg].name, 17, Ui.SUAVE))
	var us := usos(k)
	if not us.is_empty():
		c.add_child(Ui.t("Sirve para", 18, Ui.ORO, Ui.gorda))
		c.add_child(Ui.parrafo("; ".join(us) + ".", 17))
	_det.add_child(Ui.desliza(c))
	if m.has("reg") and m.reg != null:
		_det.add_child(Ui.b("Transmutar", "azul", func() -> void:
			_ver = "forja"
			_pon_tab()
			_taller.pon_op("transmutar"), 18))


static func usos(k: String) -> Array:
	var o := []
	var f: Dictionary = Datos.econ.forge
	if f.stone.has(k):
		o.append("mejorar objetos")
	if k == "carbon_estelar":
		o.append("asegurar las mejoras difíciles")
	if f.reroll.mat.has(k):
		o.append("refundir atributos")
	if f.socket.mat.has(k):
		o.append("abrir huecos para gemas")
	if f.enchant.tiers.any(func(t: Dictionary) -> bool: return t.mat.has(k)):
		o.append("encantar")
	if f.ritual.mat.has(k):
		o.append("el Ritual de Forja Ancestral")
	if k == "esquirla_fusion":
		o.append("asegurar fusiones")
	if k in ["tomo_habilidad", "tomo_maestro"]:
		o.append("subir el rango de tus habilidades")
	for r in Datos.econ.recipes:
		if r.mat.has(k):
			o.append("la receta «%s»" % r.name)
	return o


# ───────────────────────── equipamiento ─────────────────────────
func _m_equipo() -> void:
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	var c := Ui.col(6)
	c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_man = Maniqui.new(80)
	_man.toca.connect(func(k: String) -> void:
		_ran = k
		_sel = null
		_pinta_equipo())
	c.add_child(_man)
	_pie = Ui.fil(10)
	c.add_child(_pie)
	var p := Ui.panel("", c)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.size_flags_stretch_ratio = 1.16
	f.add_child(p)
	_det = Ui.col(8)
	var d := Ui.panel("", _det)
	d.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(d)
	_pinta_equipo()


static func cabe(it: Dictionary, ran: String) -> bool:
	var s: String = Datos.objetos.get(it.d, {}).get("slot", "")
	return s == ran or s == "anillo" and ran.begins_with("anillo")


func _pinta_equipo() -> void:
	if _man == null:
		return
	var h := Sesion.heroe()
	var pu := Sesion.equipo()
	var cl := clase()
	var bol := Sesion.bolsa().filter(func(it: Dictionary) -> bool: return Aspecto.puede(cl, it.d) and int(it.get("rq", 0)) <= int(h.get("lvl", 1)))
	var mej := {}
	for k in Maniqui.NOM:
		var pw: float = pu.get(k, {}).get("pw", 0)
		for it in bol:
			if cabe(it, k) and float(it.pw) > pw * 1.01:
				mej[k] = 1
				break
	_man.pon(Aspecto.de_heroe(h, pu), pu, cl, mej)
	_man.sel = _ran
	Pantalla.vacia(_pie)
	var est: Dictionary = h.get("est", {}) if h.get("est") is Dictionary else {}
	for q in [["g:espadas", "pw", h.get("pw", 0)], ["st_atk", "_atk", est.get("_atk", 0)], ["st_def", "_def", est.get("_def", 0)], ["st_hp", "_hp", est.get("_hp", 0)]]:
		var g := Ui.fil(4)
		g.add_child(Ui.ico(q[0], 24, Color("#ffe3ac") if q[1] == "pw" else Color.WHITE))
		g.add_child(Ui.t(Datos.miles(float(q[2])), 18, Ui.ORO if q[1] == "pw" else Ui.TXT, Ui.gorda))
		_pie.add_child(g)
	_pie.add_child(Ui.hueco())
	var b := _bp("Mejor equipo", "oro", func() -> void:
		if await Ui.opera("mejor_equipo", {"h": int(h.id)}) != null:
			Sonido.toca("puerta"), "g:subir")
	b.disabled = mej.is_empty()
	_pie.add_child(b)
	# derecha: lo puesto y las alternativas
	Pantalla.vacia(_det)
	var act: Dictionary = pu.get(_ran, {})
	var alt := bol.filter(func(it: Dictionary) -> bool: return cabe(it, _ran))
	ordena(alt, "poder")
	var ver: Dictionary = act
	if _sel is int:
		for it in alt:
			if int(it.id) == _sel:
				ver = it
	_det.add_child(Ui.t(Maniqui.NOM[_ran], 19, Ui.SUAVE, Ui.gorda, 1))
	if ver.is_empty():
		var v := Ui.col(6)
		v.size_flags_vertical = Control.SIZE_EXPAND_FILL
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		v.add_child(Ui.t("Hueco vacío", 21, Ui.TENUE, Ui.titular, 1))
		v.add_child(Ui.t("Elige algo de tu bolsa" if not alt.is_empty() else "No llevas nada para este hueco", 17, Ui.SUAVE, null, 1))
		_det.add_child(v)
	else:
		var fi := Ficha.new()
		fi.pon(ver, cl, pu if ver != act else {}, true)
		_det.add_child(Ui.desliza(fi))
		var a := Ui.fil(8)
		var e := Ui.b("Quitar" if ver == act else "Equipar", "gris" if ver == act else "oro", func() -> void:
			_sel = null
			_equipa(ver, _ran), 19)
		var m := Ui.b("Mejorar", "azul", func() -> void: _al_taller("mejorar", ver), 19)
		for x in [e, m]:
			x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			a.add_child(x)
		_det.add_child(a)
	var g := Rejilla.new(66)
	var l := []
	for it in alt:
		l.append(Rejilla.de_item(it, cl, pu))
	g.pon(l, maxi(0, 6 - l.size()))
	for i in alt.size():
		if _sel is int and int(alt[i].id) == _sel:
			g.sel = i
	g.toca.connect(func(i: int) -> void:
		if i < alt.size():
			_sel = int(alt[i].id) if not (_sel is int and _sel == int(alt[i].id)) else null
			_pinta_equipo())
	var gs := Ui.desliza(g)
	gs.size_flags_vertical = Control.SIZE_FILL
	gs.custom_minimum_size.y = 146
	_det.add_child(Ui.panel("Hundido", gs))
