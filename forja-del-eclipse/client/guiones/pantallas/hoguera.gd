extends Pantalla
## Descanso en una hoguera: viajar a otra ya encendida de la región o preparar al héroe.

var _c: VBoxContainer
var _aqui := -1


func _init() -> void:
	super()
	opaca = false
	monedas = []


func monta() -> void:
	titulo = "Hoguera"
	super()
	var f := Ui.fil(0)
	cuerpo.add_child(f)
	f.add_child(Ui.hueco())
	_c = Ui.col(8)
	var p := Ui.panel("Ventana", _c)
	p.custom_minimum_size = Vector2(620, 0)
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	f.add_child(p)
	f.add_child(Ui.hueco())


func abre(a: Dictionary) -> void:
	var k := str(a.get("id", "-1"))
	_aqui = k.get_slice(":", 1).to_int() if k.contains(":") else k.to_int()
	Pantalla.vacia(_c)
	var p: Partida = Novedades.yo.partida if Novedades.yo else null
	if p == null:
		Ui.atras.call_deferred()
		return
	var r: Dictionary = Datos.reg.get(p.destino.ref, {})
	if r.is_empty():
		Ui.atras.call_deferred()
		return
	_c.add_child(Ui.t("El fuego recuerda tu nombre", 21, Ui.ORO, Ui.titular, 1))
	var t := Ui.parrafo("Has recuperado la vida, las pociones y los auxilios. Si caes %s despertarás aquí, y desde el fuego puedes viajar a cualquier otra hoguera que ya hayas encendido." % Datos.con("en", r), 16, Ui.SUAVE)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_c.add_child(t)
	var m: Variant = Sesion.doc("mem")
	var l := Ui.col(6)
	var hay := 0
	for q: Dictionary in p.mapa.get("poi", []):
		if q.k != "hoguera":
			continue
		var i := int(q.i)
		var on: bool = (m is Dictionary and m.has("h:%s:%d" % [r.id, i])) or i == _aqui
		var f := Ui.fil(10)
		f.add_child(Ui.ico("g:hoguera", 30, Color("#ffb45a") if on else Color("#5a5f70")))
		var n := Ui.t(q.n if on else "Hoguera sin encender", 18, Ui.TXT if on else Ui.TENUE, Ui.gorda)
		n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		f.add_child(n)
		if i == _aqui:
			f.add_child(Ui.t("Estás aquí", 16, Ui.BIEN))
		elif on:
			hay += 1
			f.add_child(Ui.b("Viajar", "azul", func() -> void:
				p.ordena({"k": "viaja", "a": i})
				Ui.cierra_todo(), 17))
		l.add_child(Ui.panel("PFilaOn" if i == _aqui else "PFila", f))
	var d := Ui.desliza(l)
	d.custom_minimum_size.y = minf(330, l.get_child_count() * 60.0)
	_c.add_child(d)
	if hay == 0:
		_c.add_child(Ui.t("Enciende más hogueras para poder viajar entre ellas", 15, Ui.TENUE, null, 1))
	var b := Ui.fil(8)
	for q in [["Inventario", "inventario", "g:bolsa"], ["Habilidades", "heroe", "g:habil"], ["Misiones", "misiones", "g:mision"]]:
		var x := Ui.b(q[0], "gris", func() -> void: Ui.abre(q[1], {"ver": "habil"} if q[1] == "heroe" else {}), 17, q[2])
		x.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_child(x)
	_c.add_child(b)
	var s := Ui.b("Seguir", "oro", func() -> void: Ui.atras(), 20)
	s.custom_minimum_size = Vector2(240, 54)
	s.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_c.add_child(s)
