extends Pantalla
## Conversación con un personaje: su saludo, las misiones que ofrece o cobra y su oficio (forja o tienda).

const OFICIO := {"misiones": "Capitanía", "herrera": "Forja", "mercader": "Tienda"}

var _npc := {}
var _reg := {}
var _q := ""            ## misión de la que se habla
var _hace := ""         ## frase tras aceptar o cobrar
var _c: VBoxContainer
var _v: Vitrina


func _init() -> void:
	super()
	opaca = false
	monedas = []


func monta() -> void:
	titulo = ""
	super()
	var f := Ui.fil(0)
	cuerpo.add_child(f)
	_v = Vitrina.new()
	_v.custom_minimum_size.x = 380
	_v.size_flags_vertical = Control.SIZE_EXPAND_FILL
	f.add_child(_v)
	_c = Ui.col(8)
	var p := Ui.panel("Ventana", _c)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	f.add_child(p)
	f.add_child(Ui.hueco(40, 0))


func abre(a: Dictionary) -> void:
	for r: Dictionary in Datos.regiones:
		for n: Dictionary in r.npcs:
			if n.id == a.get("npc", ""):
				_npc = n
				_reg = r
	if _npc.is_empty():
		Ui.atras.call_deferred()
		return
	pon_titulo(_npc.name)
	_v.criatura("pnj/" + String(_npc.model), 1.8)
	_v.luz = Color("#ffcf8a")
	_v.accion("g_saluda")
	Sonido.toca("abre")
	var l := _misiones()
	# si algo está listo para cobrar o solo hay una cosa que decir, se va al grano
	if l.size() and Progreso.estado(l[0], Sesion.heroe()) == "lista":
		_q = l[0].id
	_pinta()


func refresca(q: Dictionary) -> void:
	if q.is_empty() or q.has("ch"):
		_pinta()


## Misiones de este personaje: listas, nuevas y en curso, por ese orden.
func _misiones() -> Array:
	var h := Sesion.heroe()
	var l := []
	for id in Datos.misiones:
		var q: Dictionary = Datos.misiones[id]
		if q.npc == _npc.id and Progreso.estado(q, h) in ["lista", "libre", "activa"]:
			l.append(q)
	var o := {"lista": 0, "libre": 1, "activa": 2}
	l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var x: int = o[Progreso.estado(a, h)]
		var y: int = o[Progreso.estado(b, h)]
		if x != y:
			return x < y
		if (a.type == "principal") != (b.type == "principal"):
			return a.type == "principal"
		return float(a.lvl) < float(b.lvl))
	return l


func _pinta() -> void:
	if _npc.is_empty():
		return
	Pantalla.vacia(_c)
	var h := Sesion.heroe()
	var ca := Ui.fil(8)
	var n := Ui.col(-3)
	n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	n.add_child(Ui.t(_npc.name, 25, Ui.ORO, Ui.titular))
	n.add_child(Ui.t("%s · %s" % [OFICIO.get(_npc.role, ""), _reg.name], 15, Ui.SUAVE))
	ca.add_child(n)
	_c.add_child(ca)
	if _q != "" and Progreso.estado(Datos.misiones[_q], h) in ["lista", "libre", "activa"]:
		_habla(Datos.misiones[_q], h)
		return
	_q = ""
	var frase := Ui.parrafo("«%s»" % (_hace if _hace != "" else _npc.hi), 19, Ui.TXT, Ui.cursiva)
	_c.add_child(Ui.panel("Hundido", frase))
	var l := _misiones()
	if l.size():
		var c := Ui.col(5)
		for q: Dictionary in l:
			c.add_child(_renglon(q, h))
		var d := Ui.desliza(c)
		d.custom_minimum_size.y = minf(270, l.size() * 62.0)
		_c.add_child(d)
	elif _npc.role == "misiones":
		_c.add_child(Ui.parrafo("Ahora mismo no tiene nada para ti. Vuelve cuando seas más fuerte o hayas avanzado en la historia.", 16, Ui.SUAVE))
	var b := Ui.fil(8)
	match String(_npc.role):
		"herrera":
			_bot(b, "Forja", "oro", func() -> void: Ui.abre("inventario", {"ver": "forja"}), "g:yunque")
			_bot(b, "Encantar", "morado", func() -> void: Ui.abre("inventario", {"ver": "encanta"}), "g:estrella")
		"mercader":
			_bot(b, "Ver género", "oro", func() -> void: Ui.abre("tienda"), "g:tienda")
			_bot(b, "Vender", "azul", func() -> void: Ui.abre("inventario"), "g:bolsa")
		"misiones":
			_bot(b, "Diario", "azul", func() -> void: Ui.abre("misiones"), "g:mision")
	_bot(b, "Adiós", "gris", func() -> void: Ui.atras())
	_c.add_child(b)


func _renglon(q: Dictionary, h: Dictionary) -> Control:
	var e := Progreso.estado(q, h)
	var f := Ui.fil(10)
	f.add_child(Ui.ico({"lista": "g:ok", "libre": "marca_mision", "activa": "g:mision"}[e], 28, {"lista": Ui.BIEN, "libre": Color.WHITE, "activa": Ui.SUAVE}[e]))
	var c := Ui.col(-3)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.add_child(Ui.t(q.name, 18, Ui.ORO if q.type == "principal" else Ui.TXT, Ui.gorda))
	c.add_child(Ui.t({"lista": "Lista para cobrar", "libre": "Nueva · nivel %d" % int(q.lvl), "activa": "En curso"}[e], 14, Ui.BIEN if e == "lista" else Ui.SUAVE))
	f.add_child(c)
	var b := Button.new()
	b.theme_type_variation = "Fila"
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_filter = Control.MOUSE_FILTER_PASS
	b.pressed.connect(func() -> void:
		Sonido.toca("clic")
		_q = q.id
		_v.accion("g_si")
		_pinta())
	return Contiene.new(b, f, Vector4(10, 5, 12, 5))


func _habla(q: Dictionary, h: Dictionary) -> void:
	var e := Progreso.estado(q, h)
	_c.add_child(Ui.t(q.name, 21, Ui.TXT, Ui.titular))
	_c.add_child(Ui.panel("Hundido", Ui.parrafo("«%s»" % (q.done if e == "lista" else q.text), 19, Ui.TXT, Ui.cursiva)))
	for x in Progreso.lineas(q, h):
		var g := Ui.fil(8)
		var ya: bool = x[1] >= x[2]
		g.add_child(Ui.ico("g:ok" if ya else "g:diana", 20, Ui.BIEN if ya else Ui.SUAVE))
		var t := Ui.parrafo(x[0] + ("  ×%s" % Datos.miles(x[2]) if e == "libre" and x[2] > 1 else ""), 17, Ui.BIEN if ya else Ui.TXT)
		t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		g.add_child(t)
		if e != "libre" and x[2] > 1:
			g.add_child(Ui.t("%s / %s" % [Datos.miles(x[1]), Datos.miles(x[2])], 17, Ui.BIEN if ya else Ui.SUAVE, Ui.gorda))
		_c.add_child(g)
	_c.add_child(Premio.fila((load("res://guiones/pantallas/misiones.gd") as GDScript).con_paga(q), 58, 9))
	var b := Ui.fil(8)
	match e:
		"lista":
			_bot(b, "Cobrar", "verde", func() -> void: _hecho("mision_cobra", q), "g:regalo")
		"libre":
			_bot(b, "Aceptar", "oro", func() -> void: _hecho("mision_acepta", q), "g:ok")
	_bot(b, "Volver", "gris", func() -> void:
		_q = ""
		_hace = ""
		_pinta())
	_c.add_child(b)


func _hecho(op: String, q: Dictionary) -> void:
	if await Ui.opera(op, {"h": Sesion.heroe().id, "id": q.id}) == null:
		return
	Sonido.toca("mision")
	if not is_inside_tree():
		return
	_v.accion("g_victoria" if op == "mision_cobra" else "g_reverencia")
	_q = ""
	_hace = q.done if op == "mision_cobra" else "Cuento contigo."
	# si queda algo nuevo que contar, se cuenta seguido
	var l := _misiones()
	if op == "mision_cobra" and l.size() and l[0].type == "principal" and Progreso.estado(l[0], Sesion.heroe()) in ["libre", "lista"]:
		_q = l[0].id
	_pinta()


func _bot(b: HBoxContainer, t: String, e: String, cb: Callable, ic := "") -> void:
	var x := Ui.b(t, e, cb, 19, ic)
	x.custom_minimum_size.y = 54
	x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.add_child(x)
