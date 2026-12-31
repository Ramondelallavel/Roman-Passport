extends Node
## Muestrario del núcleo de la interfaz, sin servidor: muestra_ui.tscn -- <salida.png> [vista]


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var vista: String = a[1] if a.size() > 1 else "general"
	get_viewport().disable_3d = true
	Config.pon("heroe", 7)
	var it := []
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var defs := Datos.objetos.keys()
	for i in 60:
		var d: Dictionary = Datos.objetos[defs[rng.randi() % defs.size()]]
		var r := int(d.get("rar", rng.randi() % 5))
		it.append({"id": i + 1, "d": d.id, "r": r, "l": int(d.ilvl), "p": rng.randi() % 9 if rng.randi() % 2 else 0, "q": rng.randi() % 21, "pw": 40 + rng.randi() % 900, "sv": rng.randi() % 5000, "rq": maxi(1, int(d.ilvl) - 2),
			"a": [], "w": rng.randi() % 5 == 0, "k": rng.randi() % 7 == 0, "ln": [["atk", 120 + rng.randi() % 500, "p", 0], ["crit", 3, "i", 0], ["critd", 14.5, "a", rng.randi() % 1000], ["d_fue", 8.2, "a", 960], ["hp%", 5, "e", 0]], "e": "e_ira", "et": 2, "s": 2, "g": ["g_rubi:2", ""]})
	for q in [["arma", "u_espada_eclipse", 4], ["secundaria", "s_escudo_5", 3], ["yelmo", "c_cab_1_yelmo", 4], ["pecho", "c_cab_1_pecho", 4]]:
		if Datos.objetos.has(q[1]):
			it.append({"id": it.size() + 1, "d": q[1], "r": q[2], "l": 60, "p": 7, "q": 15, "pw": 600, "sv": 900, "rq": 58, "eq": q[0], "c": 7, "ln": [["atk", 420, "p", 0], ["dmg", 6, "f", 0], ["critd", 14, "a", 700]], "s": 1, "g": ["g_zafiro:3"]})
	Sesion.pon({"v": 1, "uid": "x", "nick": "Prueba", "cur": {"oro": 1234567, "gemas": 890, "honor": 450}, "mat": {"piedra_forja": 32, "polvo_arcano": 1240, "g_rubi:2": 3}, "it": it, "doc": {}, "mundo": {"t": Time.get_unix_time_from_system()},
		"ch": [{"id": 7, "name": "Aldric", "cls": "caballero", "lvl": 62, "look": {"g": 0, "s": 1, "h": 2, "hc": 2, "f": 0}, "pw": 4200}]})
	RenderingServer.render_loop_enabled = false
	match vista:
		"general": _general()
		"dialogo": _dialogo()
		"bolsa": _bolsa()
	for i in 50:
		await get_tree().process_frame
	RenderingServer.render_loop_enabled = true
	for i in 4:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(a[0])
	get_tree().quit()


func _pant(t: String) -> Pantalla:
	var p := Pantalla.new()
	p.titulo = t
	p.nombre = "muestra"
	Ui.pila.append(p)
	Ui.pantallas.add_child(p)
	p.monta()
	return p


func _general() -> void:
	var p := _pant("Muestrario")
	var f := Ui.fil(12)
	p.cuerpo.add_child(f)
	var c := Ui.col(8)
	var g := Ui.fil(8)
	for e in ["azul", "oro", "rojo", "verde", "gris", "morado"]:
		g.add_child(Ui.b(e.capitalize(), e))
	c.add_child(g)
	g = Ui.fil(8)
	var x := Ui.b("Apagado", "oro")
	x.disabled = true
	g.add_child(x)
	g.add_child(Ui.b("Con icono", "azul", Callable(), 19, "g:espadas"))
	g.add_child(Ui.b("Pequeño", "gris", Callable(), 15))
	for i in ["bolsa", "talento", "mision", "gremio", "ajustes"]:
		var r := Ui.bi("g:" + i, func() -> void: pass)
		r.aviso = 3 if i == "mision" else 0
		g.add_child(r)
	c.add_child(g)
	c.add_child(p.pestanas([["a", "Equipo", "g:equipo"], ["b", "Forja", "g:forja"], ["c", "Encantar"]], "a", func(_q: String) -> void: pass))
	for n in ["", "PFino", "Hundido", "Negro", "PFila", "PFilaOn", "Placa", "Titulo"]:
		c.add_child(Ui.panel(n, Ui.t("Panel " + (n if n else "normal"), 17)))
	f.add_child(c)
	c = Ui.col(8)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.add_child(Ui.campo("Escribe un nombre"))
	c.add_child(Ui.casilla("Casilla marcada", true, func(_v: bool) -> void: pass))
	c.add_child(Ui.casilla("Casilla vacía", false, func(_v: bool) -> void: pass))
	var s := HSlider.new()
	s.value = 40
	s.custom_minimum_size.y = 34
	c.add_child(s)
	c.add_child(Barra.de(3400, 5000, Color("#d8382c"), "3.400 / 5.000", 24))
	var b := Barra.de(60, 100, Color("#3f8cff"), "60 / 100", 20)
	b.escudo = .3
	c.add_child(b)
	c.add_child(Barra.de(30, 100, Color("#ffcf72"), "", 10))
	c.add_child(Ui.divisor())
	c.add_child(Ui.rico("Texto [b]enriquecido[/b] con [color=#ffcf72]oro[/color] e [i]itálica[/i]. Áéíóú ñ ¿Qué? ¡Sí! 1.234.567"))
	g = Ui.fil(14)
	g.add_child(Ui.coste("oro", 12500, 1234567))
	g.add_child(Ui.coste("piedra_forja", 40, 32))
	g.add_child(Ui.coste("g_rubi:2", 1, 3))
	c.add_child(g)
	var r2 := Rejilla.new(64)
	var l := []
	for k in ["piedra_forja", "polvo_arcano", "g_rubi:2", "oro", "gemas", "alma_ancestral"]:
		l.append(Rejilla.de_cosa(k, 1234))
	r2.pon(l, 2)
	c.add_child(r2)
	f.add_child(c)
	Ui.aviso("Has conseguido 3 fragmentos del eclipse", "tesoro", "mo_fragmentos")
	Ui.aviso("No tienes oro suficiente", "error")


func _dialogo() -> void:
	_pant("Bajo el diálogo")
	Ui.pregunta("¿Desguazar 3 objetos?", "Vas a recibir [color=#ffcf72]12 piedras de forja[/color] y [color=#ffcf72]340 de polvo arcano[/color]. Esta acción no se puede deshacer.", ["Desguazar", "Cancelar"], ["rojo", "gris"])


func _bolsa() -> void:
	var p := _pant("Inventario")
	var f := Ui.fil(12)
	p.cuerpo.add_child(f)
	var v := Vitrina.new()
	v.custom_minimum_size.x = 330
	v.size_flags_vertical = Control.SIZE_EXPAND_FILL
	f.add_child(v)
	v.heroe(Aspecto.de_heroe(Sesion.heroe(), Sesion.equipo()))
	var r := Rejilla.new(74)
	var l := []
	for it in Sesion.bolsa():
		l.append(Rejilla.de_item(it, "caballero", Sesion.equipo()))
	r.pon(l, 10)
	r.sel = 3
	r.multi = {5: 1, 6: 1}
	f.add_child(Ui.panel("", Ui.desliza(r)))
	f.get_child(1).size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var fi := Ficha.new().pon(Sesion.equipo().get("yelmo", Sesion.E.it[0]), "caballero", Sesion.equipo())
	var q := Ui.panel("", Ui.desliza(fi))
	q.custom_minimum_size.x = 360
	f.add_child(q)
