extends Pantalla
## Ficha del héroe: atributos, habilidades, talentos y aspecto.

const TAB := [["atributos", "Atributos", "g:persona"], ["habil", "Habilidades", "g:habil"], ["talentos", "Talentos", "g:talento"], ["aspecto", "Aspecto", "g:corona"]]
const OFE := ["crit", "critd", "as", "pen", "dmg", "dmg_boss", "dmg_elite", "brk", "area", "dot", "dur", "summ", "hit", "d_fis", "d_fue", "d_hie", "d_ray", "d_som", "d_luz", "d_nat"]
const DEF := ["red", "eva", "blk", "blkp", "r_all", "r_fue", "r_hie", "r_ray", "r_som", "r_luz", "r_nat", "regen", "regen%", "ls", "thorns", "shp", "healin"]
const UTI := ["ms", "cdr", "res", "healp", "mf", "gold", "xp"]
const FIJAS := ["crit", "critd", "as", "red", "r_all", "ms", "cdr", "mf"]
const IC_EV := {"critico": "st_crit", "muerte": "g:calavera", "letal": "g:corazon", "bloqueo": "st_blk", "golpe": "g:espadas", "sigilo_fin": "st_eva", "esquiva": "esquiva", "curar": "st_healp", "aliado_bajo": "revive", "herido": "st_thorns", "pasivo": "g:sol"}
const NECESITA := [0, 0, 5, 5, 10, 10, 15, 15, 20, 20, 25]

var _ver := "atributos"
var _tabs: HBoxContainer
var _vit: Vitrina
var _hab := ""
var _tal: Array = []              ## reparto en edición
var _nodo := Vector2i(0, 0)
var _nodos := {}
var _look := {}
var _aura := ""
var _tit_id := ""
var _guarda_b: Button
var _guarda_t: Label
var _der: VBoxContainer
var _sep := {}


func monta() -> void:
	super()
	_tabs = pestanas(TAB, _ver, _cambia_tab)
	cabecera.add_child(_tabs)
	cabecera.move_child(_tabs, 2)


func abre(a: Dictionary) -> void:
	var v: String = a.get("ver", "")
	if v != "":
		_ver = v
	if a.has("hab"):
		_ver = "habil"
		_hab = a.hab
	_pon()


func _cambia_tab(k: String) -> void:
	if k == _ver:  # volver a tocar la pestaña abierta no debe borrar lo que se está editando
		return
	if _ver == "talentos" and k != "talentos" and _cambiado() and not await _pregunta_talentos():
		for x in _tabs.get_children():
			x.button_pressed = x.get_meta("clave") == _ver
		return
	_ver = k
	_pon()


func _pon() -> void:
	for x in _tabs.get_children():
		x.button_pressed = x.get_meta("clave") == _ver
	Pantalla.vacia(cuerpo)
	_vit = null
	match _ver:
		"atributos":
			_atributos()
		"habil":
			_habilidades()
		"talentos":
			_tal = _reparto()
			_talentos()
		"aspecto":
			var h := Sesion.heroe()
			_look = (h.get("look", {}) as Dictionary).duplicate()
			_aura = h.get("aura", "")
			_tit_id = h.get("title", "")
			_aspecto()


func refresca(q: Dictionary) -> void:
	if not (q.is_empty() or q.has("ch") or q.has("it") or q.has("mat") or q.has("doc")):
		return
	match _ver:
		"atributos":
			_atributos()
		"habil":
			_habilidades()
		"talentos":
			if not _cambiado() or q.has("ch"):
				_tal = _reparto()
				_talentos()


func vuelve() -> bool:
	if _ver == "talentos" and _cambiado():
		_sale()
		return true
	return false


func _sale() -> void:
	if await _pregunta_talentos():
		Ui.cierra(self)


static func _num(v: float) -> String:
	return Ficha.num(v)


# ───────────────────────── atributos ─────────────────────────
func _atributos() -> void:
	var h := Sesion.heroe()
	if h.is_empty():
		return
	if _vit == null:
		Pantalla.vacia(cuerpo)
		var f := Ui.fil(12)
		cuerpo.add_child(f)
		var c := Ui.col(6)
		c.size_flags_vertical = Control.SIZE_EXPAND_FILL
		_vit = Vitrina.new()
		_vit.size_flags_vertical = Control.SIZE_EXPAND_FILL
		_vit.alto = 2.2
		var iz := Ui.col(0)
		iz.name = "cab"
		c.add_child(iz)
		c.add_child(_vit)
		var ab := Ui.col(6)
		ab.name = "pie"
		c.add_child(ab)
		var p := Ui.panel("", c)
		p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		p.size_flags_stretch_ratio = .82
		f.add_child(p)
		_der = Ui.col(6)
		var d := Ui.panel("", _der)
		d.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		f.add_child(d)
	var col: Color = Datos.CLASE_C.get(h.cls, Ui.ORO)
	_vit.luz = col
	_vit.heroe(Aspecto.de_heroe(h, Sesion.equipo()))
	var cab: Control = _vit.get_parent().get_node("cab")
	var pie: Control = _vit.get_parent().get_node("pie")
	Pantalla.vacia(cab)
	Pantalla.vacia(pie)
	var pr := int(h.get("pr", 0))
	cab.add_child(Ui.t(h.name, 25, Ui.ORO, Ui.titular, 1))
	var ti: Dictionary = Datos.titulos.get(h.get("title", ""), {})
	if not ti.is_empty():
		cab.add_child(Ui.t("«%s»" % ti.name, 17, Color(ti.get("color", "#ffffff")).lerp(Color.WHITE, .2), Ui.cursiva, 1))
	cab.add_child(Ui.t("%s · nivel %d%s" % [Datos.clases[h.cls].name, int(h.lvl), " · prestigio %d" % pr if pr else ""], 17, col.lerp(Color.WHITE, .4), null, 1))
	var tope := int(h.lvl) >= int(Datos.econ.progress.max_level)
	var falta := float(h.get("xps", 0))
	pie.add_child(Barra.de(1.0 if tope else float(h.get("xp", 0)), 1.0 if tope else maxf(1.0, falta), Color("#b06bff"), "Nivel máximo" if tope else "%s / %s de experiencia" % [Datos.corto(h.get("xp", 0)), Datos.corto(falta)], 24))
	var b := Ui.fil(6)
	var bs := [["Equipo", "azul", func() -> void: Ui.abre("inventario", {"ver": "equipo"}), "g:equipo"], ["Héroes", "gris", func() -> void: Ui.abre("heroes"), "g:persona"]]
	if tope:
		bs.append(["Prestigio", "morado", func() -> void: Ui.abre("prestigio"), "g:corona"])
	else:
		bs.append(["Prestigio", "gris", func() -> void: Ui.abre("prestigio"), "g:corona"])
	for q in bs:
		var x := Ui.b(q[0], q[1], q[2], 17, q[3])
		x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_child(x)
	pie.add_child(b)
	# cifras
	Pantalla.vacia(_der)
	var est: Dictionary = h.get("est", {}) if h.get("est") is Dictionary else {}
	var g := Ui.fil(8)
	for q in [["g:espadas", "Poder", h.get("pw", 0), Ui.ORO], ["st_atk", "Ataque", est.get("_atk", 0), Ui.TXT], ["st_def", "Defensa", est.get("_def", 0), Ui.TXT], ["st_hp", "Vida", est.get("_hp", 0), Ui.TXT]]:
		var v := Ui.fil(6)
		v.add_child(Ui.ico(q[0], 34, Color("#ffe3ac") if String(q[0]).begins_with("g:") else Color.WHITE))
		var w := Ui.col(-4)
		w.add_child(Ui.t(q[1], 14, Ui.SUAVE))
		w.add_child(Ui.t(Datos.miles(float(q[2])), 20, q[3], Ui.gorda))
		v.add_child(w)
		var pa := Ui.panel("Hundido", v)
		pa.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		g.add_child(pa)
	_der.add_child(g)
	var l := Ui.col(4)
	for gr in [["Ofensiva", OFE], ["Defensa", DEF], ["Utilidad", UTI]]:
		l.add_child(Ui.t(gr[0], 18, Ui.ORO, Ui.titular))
		var m := Ui.malla(2, 18, 3)
		for k: String in gr[1]:
			var v := float(est.get(k, 0))
			if v == 0 and not k in FIJAS:
				continue
			m.add_child(_cifra(k, v))
		l.add_child(m)
	_der.add_child(Ui.desliza(l))
	if int(h.get("pts", 0)) > 0:
		var q := Ui.b("Tienes %d punto%s de talento" % [int(h.pts), "" if int(h.pts) == 1 else "s"], "oro", func() -> void: _cambia_tab("talentos"), 18, "g:talento")
		_der.add_child(q)


func _cifra(k: String, v: float) -> Control:
	var f := Ui.fil(6)
	f.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(Ui.ico("st_" + k if Ui.hay("st_" + k) else "g:estrella", 26))
	var a := Ui.t(Datos.stats[k].name, 16, Ui.SUAVE)
	a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	a.clip_text = true
	f.add_child(a)
	f.add_child(Ui.t(_num(v) + (" %" if Datos.stats[k].get("pct", false) else ""), 17, Ui.TXT if v >= 0 else Ui.MAL, Ui.gorda))
	return f


# ───────────────────────── habilidades ─────────────────────────
func _habilidades() -> void:
	var h := Sesion.heroe()
	var k: Dictionary = Datos.clases[h.cls]
	var col: Color = Datos.CLASE_C.get(h.cls, Ui.ORO)
	var carga: Array = Sesion._l(h, "load")
	while carga.size() < 5:
		carga.append("")
	if _hab == "":
		_hab = carga[0] if carga[0] != "" else k.skills[0].id
	Pantalla.vacia(cuerpo)
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	var c := Ui.col(8)
	var p := Ui.panel("", c)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.size_flags_stretch_ratio = 1.05
	f.add_child(p)
	c.add_child(Ui.t("En combate", 19, Ui.ORO, Ui.titular, 1))
	var sel := _skill(k, _hab)
	var g := Ui.fil(16)
	g.alignment = BoxContainer.ALIGNMENT_CENTER
	for i in 5:
		var id: String = carga[i]
		var cab: bool = (i == 4) == bool(sel.get("ult", false)) and int(h.lvl) >= int(sel.lvl)
		var m := Medallon.new(id if id != "" else "g:mas", 86 if i < 4 else 100, col if i < 4 else Ui.ORO, func() -> void: _toca_ranura(i))
		m.apagado = id == ""
		m.on = id == _hab
		m.late = cab and id != _hab and not carga.has(_hab)
		m.pie = str(i + 1) if i < 4 else "Definitiva"
		g.add_child(m)
	c.add_child(g)
	c.add_child(Ui.divisor())
	c.add_child(Ui.t("Todas las habilidades", 19, Ui.ORO, Ui.titular, 1))
	var ma := Ui.malla(5, 10, 8)
	ma.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	for s in k.skills:
		var v := Ui.col(2)
		v.custom_minimum_size.x = 112
		var m := Medallon.new(s.id, 82, Ui.ORO if s.get("ult", false) else col, func() -> void:
			_hab = s.id
			_habilidades())
		var ab: bool = int(h.lvl) >= int(s.lvl)
		m.on = s.id == _hab
		if ab:
			m.pie = "%d" % _rango(h, s.id)
		else:
			m.candado = "nv. %d" % int(s.lvl)
		v.add_child(m)
		var n := Ui.parrafo(s.name, 15, Ui.TXT if ab else Ui.TENUE)
		n.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(n)
		ma.add_child(v)
	c.add_child(Ui.desliza(ma))
	_der = Ui.col(7)
	var d := Ui.panel("", _der)
	d.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(d)
	_det_hab(h, _skill(k, _hab), col, carga)


static func _skill(k: Dictionary, id: String) -> Dictionary:
	for s in k.skills:
		if s.id == id:
			return s
	return k.skills[0]


static func _rango(h: Dictionary, id: String) -> int:
	var sk: Variant = h.get("sk")
	return int(sk[id].r) if sk is Dictionary and sk.has(id) else 1


static func _mod(h: Dictionary, id: String) -> int:
	var sk: Variant = h.get("sk")
	return int(sk[id].get("a", 0)) if sk is Dictionary and sk.has(id) else 0


func _det_hab(h: Dictionary, s: Dictionary, col: Color, carga: Array) -> void:
	var P: Dictionary = Datos.econ.progress
	var r := _rango(h, s.id)
	var ab: bool = int(h.lvl) >= int(s.lvl)
	var f := Ui.fil(12)
	f.add_child(Medallon.new(s.id, 84, Ui.ORO if s.get("ult", false) else col))
	var c := Ui.col(0)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	c.add_child(Ui.parrafo(s.name, 23, Ui.ORO, Ui.titular))
	var l := []
	var res: Dictionary = Datos.clases[h.cls].res
	if float(s.get("cost", 0)) > 0:
		l.append("%d de %s" % [int(s.cost), res.name])
	if float(s.get("cd", 0)) > 0:
		l.append("%s s de espera" % _num(float(s.cd)))
	if s.get("ult", false):
		l.push_front("Definitiva")
	c.add_child(Ui.parrafo(" · ".join(l), 16, Ui.SUAVE))
	f.add_child(c)
	_der.add_child(f)
	var z := Ui.col(7)
	z.add_child(Ui.parrafo(s.desc, 18))
	if not ab:
		z.add_child(Ui.t("Se desbloquea al nivel %d" % int(s.lvl), 18, Ui.MAL, Ui.gorda))
	# rango
	var tope := int(P.skill_ranks)
	var g := Ui.fil(8)
	g.add_child(Ui.t("Rango %d" % r, 18, Ui.ORO, Ui.gorda))
	g.add_child(Barra.de(r, tope, col, "", 14))
	z.add_child(g)
	z.add_child(Ui.t("+%d %% de efecto por los rangos (+%d %% cada uno)" % [int(round((r - 1) * float(P.skill_gain) * 100)), int(round(float(P.skill_gain) * 100))], 15, Ui.SUAVE))
	# modificaciones
	z.add_child(Ui.divisor())
	z.add_child(Ui.t("Modificación" + ("" if r >= int(P.aug_rank) else " (se abre en el rango %d)" % int(P.aug_rank)), 18, Ui.ORO, Ui.titular))
	var act := _mod(h, s.id)
	var au: Array = s.get("aug", [])
	for i in range(0, au.size() + 1):
		var b := Button.new()
		b.theme_type_variation = "Fila"
		b.toggle_mode = true
		b.button_pressed = act == i
		b.focus_mode = Control.FOCUS_NONE
		b.mouse_filter = Control.MOUSE_FILTER_PASS
		b.disabled = not ab or r < int(P.aug_rank)
		var v := Ui.col(0)
		if i == 0:
			v.add_child(Ui.t("Sin modificar", 17, Ui.SUAVE))
		else:
			v.add_child(Ui.t(au[i - 1].name, 18, Ui.TXT if not b.disabled else Ui.TENUE, Ui.gorda))
			v.add_child(Ui.parrafo(au[i - 1].txt, 16, Ui.SUAVE))
		b.toggled.connect(func(_on: bool) -> void:
			b.set_pressed_no_signal(act == i)
			if act != i and await Ui.opera("habilidad", {"h": int(h.id), "s": s.id, "m": i}) != null:
				Sonido.toca("don_ok"))
		var caja := Contiene.new(b, v)
		z.add_child(caja)
	_der.add_child(Ui.desliza(z))
	if not ab:
		return
	if r < tope:
		var co := {"c": {"oro": float(P.ranks_gold[r - 1])}, "m": {"tomo_habilidad" if r <= 5 else "tomo_maestro": float(P.ranks_cost[r - 1])}}
		var q := Ui.fil(10)
		q.add_child(Premio.coste(co))
		var b := Ui.b("Subir a rango %d" % (r + 1), "oro", func() -> void:
			if not Premio.puede(co):
				Ui.aviso(Premio.falta(co), "error")
			elif await Ui.opera("habilidad", {"h": int(h.id), "s": s.id}) != null:
				Sonido.toca("nivel", .7), 18)
		b.custom_minimum_size.y = 52
		if not Premio.puede(co):
			b.modulate = Color(.72, .72, .76)
		q.add_child(b)
		_der.add_child(Ui.panel("Hundido", q))
	else:
		_der.add_child(Ui.t("Rango máximo", 18, Ui.BIEN, Ui.gorda, 1))
	if not carga.has(s.id):
		_der.add_child(Ui.t("Toca una ranura para llevarla al combate", 16, Ui.AZUL, null, 1))


## Coloca la habilidad elegida en la ranura tocada, o elige la que hay en ella.
func _toca_ranura(i: int) -> void:
	var h := Sesion.heroe()
	var carga: Array = Sesion._l(h, "load").duplicate()
	while carga.size() < 5:
		carga.append("")
	var s := _skill(Datos.clases[h.cls], _hab)
	var ult: bool = s.get("ult", false)
	var sirve: bool = ult == (i == 4) and int(h.lvl) >= int(s.lvl)
	if carga[i] == _hab or not sirve:
		if carga[i] != "":
			_hab = carga[i]
			_habilidades()
		return
	var j := carga.find(_hab)
	if j >= 0:  # ya equipada: se intercambian
		carga[j] = carga[i]
	carga[i] = _hab
	if await Ui.opera("carga", {"h": int(h.id), "l": carga.slice(0, 5)}) != null:
		Sonido.toca("don_ok")


# ───────────────────────── talentos ─────────────────────────
func _reparto() -> Array:
	var h := Sesion.heroe()
	var t: Array = Sesion._l(h, "tal")
	var o := []
	for b in 3:
		var n: int = Datos.clases[h.cls].tree[b].nodes.size()
		var l := []
		for i in n:
			l.append(int(t[b][i]) if b < t.size() and t[b] is Array and i < t[b].size() else 0)
		o.append(l)
	return o


func _cambiado() -> bool:
	return not _tal.is_empty() and str(_tal) != str(_reparto())


func _libres() -> int:
	var n := maxi(0, int(Sesion.heroe().get("lvl", 1)) - int(Datos.econ.progress.talent_from) + 1)
	for l in _tal:
		for v: int in l:
			n -= v
	return n


func _pregunta_talentos() -> bool:
	var i := await Ui.pregunta("Talentos", "Has cambiado el reparto de talentos sin guardarlo.", ["Guardar", "Descartar", "Seguir editando"], ["oro", "gris", "azul"])
	if i == 0:
		return await _guarda_tal()
	if i == 1:
		_tal = _reparto()
		return true
	return false


## ¿Se sostiene la rama con ese reparto?
static func _valida(l: Array) -> bool:
	for i in l.size():
		if int(l[i]) > 0 and Rama.suma(l, NECESITA[i]) < NECESITA[i]:
			return false
	return true


func _talentos() -> void:
	var h := Sesion.heroe()
	var k: Dictionary = Datos.clases[h.cls]
	var col: Color = Datos.CLASE_C.get(h.cls, Ui.ORO)
	Pantalla.vacia(cuerpo)
	_nodos.clear()
	var c := Ui.col(8)
	cuerpo.add_child(c)
	var f := Ui.fil(10)
	f.size_flags_vertical = Control.SIZE_EXPAND_FILL
	c.add_child(f)
	for b in 3:
		var r := Rama.new(k, b, col, k.tree[b].nodes.map(func(n: Dictionary) -> String: return icono_nodo(n, k.id)), func(i: int) -> void:
			_nodo = Vector2i(b, i)
			_pinta_tal())
		_nodos[b] = r
		var p := Ui.panel("PFino", r)
		p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		f.add_child(p)
	_der = Ui.col(4)
	var d := Ui.panel("", _der)
	d.custom_minimum_size.y = 128
	c.add_child(d)
	_pinta_tal()


func _pinta_tal() -> void:
	var h := Sesion.heroe()
	var k: Dictionary = Datos.clases[h.cls]
	var lib := _libres()
	for b in 3:
		_nodos[b].pon(_tal[b], _nodo.y if _nodo.x == b else -1, lib)
	Pantalla.vacia(_der)
	var n: Dictionary = k.tree[_nodo.x].nodes[_nodo.y]
	var r := int(_tal[_nodo.x][_nodo.y])
	var mx := int(n.max)
	var nec: int = NECESITA[_nodo.y]
	var hay := Rama.suma(_tal[_nodo.x], nec) >= nec
	var f := Ui.fil(12)
	_der.add_child(f)
	var c := Ui.col(0)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.add_child(Ui.t("%s  %d/%d" % [n.name, r, mx], 20, Ui.ORO, Ui.titular))
	if r > 0:
		c.add_child(Ui.parrafo(texto_nodo(n, r), 17))
	if r < mx:
		c.add_child(Ui.parrafo(("Siguiente: " if r > 0 else "") + texto_nodo(n, r + 1), 17, Ui.SUAVE if r > 0 else Ui.TXT))
	if not hay:
		c.add_child(Ui.t("Necesita %d puntos en los niveles anteriores de «%s»" % [nec, k.tree[_nodo.x].name], 16, Ui.MAL))
	f.add_child(c)
	var q := Ui.fil(8)
	q.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var me := Ui.b("−", "gris", func() -> void: _mueve(-1), 24)
	me.custom_minimum_size = Vector2(58, 58)
	me.disabled = r <= 0
	var ma := Ui.b("+", "verde", func() -> void: _mueve(1), 24)
	ma.custom_minimum_size = Vector2(58, 58)
	ma.disabled = r >= mx or lib <= 0 or not hay
	q.add_child(me)
	q.add_child(ma)
	f.add_child(q)
	var v := Ui.col(5)
	v.custom_minimum_size.x = 260
	v.add_child(Ui.t("Puntos libres: %d" % lib, 20, Ui.BIEN if lib > 0 else Ui.SUAVE, Ui.gorda, 1))
	var w := Ui.fil(6)
	if _cambiado():
		var g := Ui.b("Guardar", "oro", _guarda_tal, 18)
		var x := Ui.b("Deshacer", "gris", func() -> void:
			_tal = _reparto()
			_pinta_tal(), 18)
		for y in [g, x]:
			y.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			w.add_child(y)
	else:
		var x := Ui.b("Quitar todos", "gris", func() -> void:
			for l in _tal:
				l.fill(0)
			_pinta_tal(), 17)
		x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		x.disabled = Rama.suma(_tal[0]) + Rama.suma(_tal[1]) + Rama.suma(_tal[2]) == 0
		w.add_child(x)
	v.add_child(w)
	v.add_child(Ui.t(_texto_reinicio(), 14, Ui.TENUE, null, 1))
	f.add_child(v)


func _coste_reinicio() -> int:
	return int(60 * pow(float(Sesion.heroe().get("lvl", 1)), 1.55))


func _texto_reinicio() -> String:
	var h := Sesion.heroe()
	if int(h.lvl) <= 20:
		return "Cambiar talentos es gratis hasta el nivel 20"
	var n := int(h.get("lib", 0)) + int(Sesion.doc("rei", 0))
	if n > 0:
		return "Tienes %d reinicio%s gratis" % [n, "" if n == 1 else "s"]
	return "Quitar puntos cuesta %s de oro" % Datos.miles(_coste_reinicio())


func _mueve(d: int) -> void:
	var l: Array = _tal[_nodo.x]
	var v := int(l[_nodo.y]) + d
	if v < 0 or v > int(Datos.clases[Sesion.heroe().cls].tree[_nodo.x].nodes[_nodo.y].max) or d > 0 and _libres() <= 0:
		return
	l[_nodo.y] = v
	if not _valida(l):
		l[_nodo.y] = v - d
		Ui.aviso("Otros talentos de la rama dependen de este punto" if d < 0 else "Faltan puntos en la rama", "aviso")
		return
	Sonido.toca("don" if d > 0 else "clic")
	_pinta_tal()


func _guarda_tal() -> bool:
	var h := Sesion.heroe()
	var a := _reparto()
	var quita := false
	for b in 3:
		for i in a[b].size():
			quita = quita or int(_tal[b][i]) < int(a[b][i])
	if quita and int(h.lvl) > 20 and int(h.get("lib", 0)) + int(Sesion.doc("rei", 0)) == 0:
		if await Ui.pregunta("Cambiar talentos", "Quitar puntos ya guardados cuesta [b]%s de oro[/b]." % Datos.miles(_coste_reinicio()), ["Pagar", "Cancelar"], ["oro", "gris"]) != 0:
			return false
	var r: Variant = await Ui.opera("talentos", {"h": int(h.id), "t": _tal})
	if r == null:
		return false
	Sonido.toca("don_ok")
	Ui.aviso("Talentos guardados", "bueno")
	return true


const DE_P := {"c": "de daño", "hp": "de curación o escudo", "cd": "de tiempo de espera", "r": "de radio", "dur": "de duración", "n": "", "brk": "de Quiebre"}


static func texto_nodo(n: Dictionary, r: int) -> String:
	if n.has("txt"):
		var s: String = n.txt
		var re := RegEx.create_from_string("\\{(\\d+)r\\}")
		var m := re.search(s)
		while m:
			s = s.replace(m.get_string(), str(mini(100, int(m.get_string(1)) * r)))
			m = re.search(s)
		return s
	var l := []
	if n.has("mods"):
		for k in n.mods:
			l.append(Ficha.linea(k, float(n.mods[k]) * r))
	if n.has("sk"):
		var nom: String = "Ataque básico" if String(n.sk).ends_with("_basico") else "Todas tus habilidades" if n.sk == "*" else Datos.acciones.get(n.sk, {}).get("name", "")
		var x := []
		for m in n.get("md", []):
			var q: String = DE_P.get(m.get("p", ""), "")
			if m.has("mul"):
				var v := (pow(float(m.mul), r) - 1.0) * 100.0
				x.append("%s%s %% %s" % ["+" if v >= 0 else "−", Ficha.num(absf(roundf(v * 10) / 10)), q])
			elif m.has("add"):
				x.append("+%d impactos" % int(float(m.add) * r))
		l.append("%s: %s" % [nom, ", ".join(x)])
	return ", ".join(l)


static func icono_nodo(n: Dictionary, clase: String) -> String:
	if n.has("sk"):
		return n.sk if Ui.hay(n.sk) else "bas_" + clase
	if n.has("mods"):
		var k: String = n.mods.keys()[0]
		return "st_" + k if Ui.hay("st_" + k) else "g:estrella"
	var e: String = n.get("on", {}).get("ev", "")
	return "bas_" + clase if e == "habilidad" else IC_EV.get(e, "g:estrella")


## Una rama del árbol: once nudos en seis alturas unidos por líneas.
class Rama extends Control:
	var _k := {}
	var _b := 0
	var _c := Color.WHITE
	var _m: Array[Medallon] = []
	var _l: Array = []

	## Puntos puestos en los niveles que exigen menos de `hasta`.
	static func suma(l: Array, hasta := 99) -> int:
		var n := 0
		for i in l.size():
			if NECESITA[i] < hasta:
				n += int(l[i])
		return n

	func _init(k: Dictionary, b: int, c: Color, ics: Array, cb: Callable) -> void:
		_k = k
		_b = b
		_c = c
		size_flags_vertical = Control.SIZE_EXPAND_FILL
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		var ns: Array = k.tree[b].nodes
		for i in ns.size():
			var m := Medallon.new(ics[i], 74 if i < 10 else 88, c if i < 10 else Ui.ORO, cb.bind(i))
			add_child(m)
			_m.append(m)

	func _pos(i: int) -> Vector2:
		var f := int(i / 2.0)
		var al := (size.y - 44) / 6.0
		var y := 44 + al * (f + .5)
		if i == 10:
			return Vector2(size.x / 2, y - 2)
		return Vector2(size.x * (.30 if i % 2 == 0 else .70), y)

	func _notification(q: int) -> void:
		if q == NOTIFICATION_RESIZED:
			var al := (size.y - 44) / 6.0
			for i in _m.size():
				var l := minf(74.0 if i < 10 else 88.0, al - 4 + (10 if i == 10 else 0))
				_m[i].custom_minimum_size = Vector2(l, l)
				_m[i].size = Vector2(l, l)
				_m[i].position = _pos(i) - Vector2(l, l) / 2

	func pon(l: Array, sel: int, libres: int) -> void:
		_l = l
		var ns: Array = _k.tree[_b].nodes
		for i in _m.size():
			var nec: int = NECESITA[i]
			var hay := suma(l, nec) >= nec
			_m[i].on = i == sel
			_m[i].apagado = int(l[i]) == 0
			_m[i].late = hay and libres > 0 and int(l[i]) < int(ns[i].max) and int(l[i]) == 0
			_m[i].pie = "%d/%d" % [int(l[i]), int(ns[i].max)]
			_m[i].pie_c = Color("#ffe9a8") if int(l[i]) > 0 else Color("#8f95a8")
			_m[i].queue_redraw()
		queue_redraw()

	func _draw() -> void:
		Ui.escribe(self, Ui.titular, Vector2(size.x / 2, 22), _k.tree[_b].name, 19, _c.lerp(Color.WHITE, .35), 1, 5)
		if _l.is_empty():
			return
		Ui.escribe(self, Ui.gorda, Vector2(size.x / 2, 40), "%d punto%s" % [suma(_l), "" if suma(_l) == 1 else "s"], 15, Ui.SUAVE, 1, 3)
		for i in range(2, _m.size()):
			var ac := int(_l[i]) > 0
			var pa := [i - 2] if i < 10 else [8, 9]
			for j: int in pa:
				var k := Color(_c.lerp(Color.WHITE, .25), .9) if ac and int(_l[j]) > 0 else Color(1, 1, 1, .13)
				draw_line(_pos(j), _pos(i), Color(0, 0, 0, .6), 7, true)
				draw_line(_pos(j), _pos(i), k, 3.4, true)


# ───────────────────────── aspecto ─────────────────────────
func _aspecto() -> void:
	var h := Sesion.heroe()
	Pantalla.vacia(cuerpo)
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	var ra := Rasgos.new(_look)
	var pi := Ui.panel("", ra)
	pi.custom_minimum_size.x = 366
	f.add_child(pi)
	ra.cambia.connect(func(l: Dictionary) -> void:
		_look = l
		_ve_aspecto())
	var ce := Ui.col(6)
	ce.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_vit = Vitrina.new()
	_vit.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_vit.luz = Datos.CLASE_C.get(h.cls, Ui.ORO)
	_vit.con_lupa()
	ce.add_child(_vit)
	_sep = {"yelmo": true}
	var ye := Ui.casilla("Ver con el yelmo puesto", true, func(v: bool) -> void:
		_sep.yelmo = v
		_ve_aspecto())
	ce.add_child(ye)
	ra.mira.connect(func(c: bool) -> void:   # para elegir rostro o peinado hay que verlos
		_vit.cara = c
		if c and _sep.yelmo:
			ye.button_pressed = false)
	(ce.get_child(-1) as Control).size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	f.add_child(ce)
	_der = Ui.col(6)
	var d := Ui.panel("", _der)
	d.custom_minimum_size.x = 380
	f.add_child(d)
	_pinta_gala()
	_ve_aspecto()


## ¿Han cambiado los rasgos? Es lo único que se paga.
func _otros_rasgos() -> bool:
	var a: Dictionary = Sesion.heroe().get("look", {})
	for k in _look:
		if int(_look[k]) != int(a.get(k, 0)):
			return true
	return false


func _ve_aspecto() -> void:
	_pie_gala()
	var h := Sesion.heroe().duplicate()
	h.look = _look
	h.aura = _aura
	var pu := Sesion.equipo()
	if not _sep.get("yelmo", true):
		pu.erase("yelmo")
	if _aura == "" and _vit.fig:
		_vit.fig.pon_aura(Color(0, 0, 0, 0))
	_vit.heroe(Aspecto.de_heroe(h, pu))


func _pinta_gala() -> void:
	Pantalla.vacia(_der)
	var c := Ui.col(5)
	c.add_child(Ui.t("Aura", 19, Ui.ORO, Ui.titular))
	var mias: Array = Sesion._l(Sesion.E.get("doc", {}), "cos")
	c.add_child(_fila_gala("", "Ninguna", "", Ui.SUAVE, _aura == "", true, func() -> void: _aura = ""))
	var l: Array = Datos.cosmeticos.values()
	l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return mias.has(a.id) and not mias.has(b.id))
	for x in l:
		c.add_child(_fila_gala(x.id, x.name, x.desc, Color(x.color), _aura == x.id, mias.has(x.id), func() -> void: _aura = x.id))
	c.add_child(Ui.divisor())
	c.add_child(Ui.t("Título", 19, Ui.ORO, Ui.titular))
	var tit: Array = Sesion._l(Sesion.E.get("doc", {}), "tit")
	c.add_child(_fila_gala("", "Sin título", "", Ui.SUAVE, _tit_id == "", true, func() -> void: _tit_id = ""))
	var t: Array = Datos.titulos.values()
	t.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return tit.has(a.id) and not tit.has(b.id))
	for x in t:
		c.add_child(_fila_gala(x.id, x.name, x.desc, Color(x.color), _tit_id == x.id, tit.has(x.id), func() -> void: _tit_id = x.id))
	_der.add_child(Ui.desliza(c))
	_guarda_b = Ui.b("Guardar aspecto", "oro", _guarda_asp, 20)
	_guarda_b.custom_minimum_size.y = 56
	_der.add_child(_guarda_b)
	_guarda_t = Ui.t("", 14, Ui.TENUE, null, 1)
	_der.add_child(_guarda_t)
	_pie_gala()


func _pie_gala() -> void:
	if not is_instance_valid(_guarda_b):
		return
	var h := Sesion.heroe()
	var paga := _otros_rasgos()
	_guarda_b.disabled = not (paga or _aura != h.get("aura", "") or _tit_id != h.get("title", ""))
	_guarda_b.text = "Guardar por 1.000 de oro" if paga else "Guardar aspecto"
	_guarda_t.text = "Las auras y los títulos se cambian gratis"


func _fila_gala(_id: String, n: String, desc: String, col: Color, on: bool, mia: bool, cb: Callable) -> Control:
	var b := Button.new()
	b.theme_type_variation = "Fila"
	b.toggle_mode = true
	b.set_pressed_no_signal(on)
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_filter = Control.MOUSE_FILTER_PASS
	b.toggled.connect(func(_v: bool) -> void:
		Sonido.toca("clic")
		if not mia:
			b.set_pressed_no_signal(false)
			Ui.aviso(desc, "aviso")
			return
		cb.call()
		_ve_aspecto()
		_pinta_gala())
	var v := Ui.fil(8)
	v.add_child(Ui.ico("g:sol" if mia else "g:candado", 22, col.lerp(Color.WHITE, .2) if mia else Ui.TENUE))
	var w := Ui.col(-2)
	w.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	w.add_child(Ui.t(n, 17, col.lerp(Color.WHITE, .35) if mia else Ui.TENUE, Ui.gorda))
	if desc != "":
		w.add_child(Ui.parrafo(desc, 14, Ui.SUAVE if mia else Ui.TENUE))
	v.add_child(w)
	return Contiene.new(b, v)


func _guarda_asp() -> void:
	var h := Sesion.heroe()
	var d := {"h": int(h.id), "a": _aura, "t": _tit_id}
	if _otros_rasgos():
		if Sesion.moneda("oro") < 1000:
			Ui.aviso("Te faltan %s de oro" % Datos.miles(1000 - Sesion.moneda("oro")), "error")
			return
		d.l = _look
	if await Ui.opera("aspecto", d) != null:
		Sonido.toca("don_ok")
		Ui.aviso("Aspecto guardado", "bueno")
		_pinta_gala()
