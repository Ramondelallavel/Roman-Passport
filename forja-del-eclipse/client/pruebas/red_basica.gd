extends Node
## Prueba de la capa de red contra un servidor real: alta, héroe, operaciones, partida y cortes de conexión.
## godot --headless --path client res://pruebas/red_basica.tscn -- servidor=http://127.0.0.1:7350 perfil=p1

var fallos := 0


func ok(c: bool, t: String, d: Variant = "") -> void:
	print("  ", "✔" if c else "✘", " ", t, "" if c else "  → " + str(d).left(300))
	if not c:
		fallos += 1


func _ready() -> void:
	await get_tree().process_frame
	var x := await Red.sondea()
	ok(x.ok, "sondeo del servidor", x)
	Config.nuevo_dispositivo()
	x = await Red.identifica()
	ok(x.ok and Red.uid != "", "sesión de invitado", x)
	x = await Red.conecta()
	ok(x.ok, "canal de tiempo real", x)
	Red._pon(Red.EN_LINEA)
	x = await Sesion.recarga()
	ok(not x.ok and x.c == "sin_cuenta", "cuenta sin crear", x)
	var nick := "Gd%x" % (randi() & 0xffffff)
	x = await Red.opera("alta", {"nick": nick})
	ok(x.ok and x.r.nick == nick, "alta", x)
	Sesion.pon(x.r)
	x = await Red.renueva()
	ok(x.ok, "renovación de sesión", x)
	x = await Sesion.opera("heroe_crear", {"n": "Aldara", "c": "caballero", "l": {"g": 1, "s": 2, "h": 3, "hc": 4, "f": 1}})
	ok(x.ok, "crear héroe", x)
	ok(Sesion.E.ch.size() == 1 and Sesion.E.it.size() > 0, "el héroe llega con equipo", Sesion.E)
	Config.pon("heroe", int(Sesion.E.ch[0].id))
	ok(Sesion.equipo().has("arma"), "arma equipada", Sesion.equipo().keys())
	x = await Sesion.opera("talentos", {"h": Sesion.heroe().id, "t": {"no_existe": 1}})
	ok(not x.ok and x.c == "regla", "error de reglas legible", x)
	var t0 := Time.get_ticks_msec()
	for i in 20:
		await Red.llama("mundo")
	print("  latencia media de petición: %.1f ms" % ((Time.get_ticks_msec() - t0) / 20.0))
	# partida
	var datos := []
	Red.dato.connect(func(run: String, op: int, b: PackedByteArray) -> void: datos.append([run, op, b]))
	x = await Red.opera("jugar", {"modo": "region", "ref": "bosque", "dif": 0})
	ok(x.ok and x.r.run != "", "entrar en la región", x)
	var run: String = x.r.run
	x = await Red.une(run)
	ok(x.ok, "unirse a la partida", x)
	Red.en_partida = run
	await get_tree().create_timer(.5).timeout
	Red.ordena(run, {"k": "listo"})
	await get_tree().create_timer(2.0).timeout
	var ops := {}
	for d in datos:
		ops[d[1]] = ops.get(d[1], 0) + 1
	ok(ops.get(Red.OP_MAPA, 0) == 1 and ops.get(Red.OP_TICK, 0) > 10, "mapa e instantáneas", ops)
	# corte brusco: el canal se cierra sin despedirse
	var vuelto := [false]
	Red.vuelta.connect(func() -> void: vuelto[0] = true)
	Red._ws.close(-1)
	Red._cae()
	ok(Red.estado == Red.CAIDA, "detecta la caída")
	var op := Sesion.opera.bind("ajustes", {"x": 1})
	t0 = Time.get_ticks_msec()
	while not vuelto[0] and Time.get_ticks_msec() - t0 < 15000:
		await get_tree().process_frame
	ok(vuelto[0] and Red.estado == Red.EN_LINEA, "reconexión en %d ms" % (Time.get_ticks_msec() - t0))
	ok(Sesion.partida != null and Sesion.partida.run == run, "el servidor recuerda la partida", Sesion.partida)
	datos.clear()
	x = await Red.une(run)
	await get_tree().create_timer(1.0).timeout
	ok(datos.any(func(d: Array) -> bool: return d[1] == Red.OP_MAPA), "vuelve a recibir el mapa")
	# operación lanzada justo cuando cae la red: se repite sola
	Red._ws.close(-1)
	Red._cae()
	x = await Sesion.opera("mejor_equipo", {"h": Sesion.heroe().id})
	ok(x.ok or x.c == "regla", "operación en pleno corte se completa al volver", x)
	x = await Red.opera("salir")
	ok(x.ok, "salir de la partida", x)
	x = await Red.opera("codigo")
	ok(x.ok and x.r.cod.length() > 8, "código de recuperación", x)
	var cod: String = x.r.cod if x.ok else ""
	# instalación nueva: recupera la cuenta con el código
	Red.cierra()
	Sesion.vacia()
	var dev := Config.nuevo_dispositivo()
	x = await Red.identifica()
	var u2 := Red.uid
	ok(x.ok, "identidad nueva", x)
	x = await Red.llama_http("recupera", {"nick": nick, "cod": cod, "tipo": "codigo", "dev": dev, "pass": ""})
	ok(x.ok, "recuperar la cuenta con el código", x)
	x = await Red.identifica()
	ok(x.ok and Red.uid != u2, "la instalación nueva entra en la cuenta antigua", x)
	x = await Red.conecta()
	x = await Sesion.recarga()
	ok(x.ok and Sesion.E.nick == nick and Sesion.E.ch.size() == 1, "todo el progreso sigue ahí", x)
	Red.cierra()
	print("FALLOS: ", fallos)
	get_tree().quit(1 if fallos else 0)
