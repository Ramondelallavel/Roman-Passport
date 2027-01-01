extends Node
## Maneja la aplicación entera como lo haría una persona, siguiendo un guion:
##   godot … res://pruebas/robot.tscn -- servidor=… perfil=… sal=<carpeta> "guion=e,2;f,uno;T,Jugar;fin"
## Órdenes: e,<seg> espera · f,<nombre> foto · t,x,y toca · T,<texto>[,n] toca el botón con ese texto · w,<texto>[,seg] espera un texto
##   c,<n>,<texto> escribe en el campo n · a,<pantalla>[,json] abre · z cierra · Z cierra todo · b atrás · arr,x0,y0,x1,y1 arrastra
##   v,{"modo":…,"ref":…,"dif":0} viaja a una partida
##   g,<nombre> graba el sonido hasta la siguiente «g» · son dice qué suena
##   ir,<clase o id de sitio>[,seg] camina hasta él · auto,<seg>[,foto cada] juega solo con los mandos de pantalla · usa toca el botón de usar
##   k,<tecla>,<seg> mantiene una tecla · p lista lo que se ve · op,<operación>[,json] · x,<expresión> · fin

var arg := {}
var _sal := "user://"
var _dib := true
var _n := 0


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.contains("="):
			arg[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
	_sal = arg.get("sal", OS.get_user_data_dir())
	if arg.has("calidad"):
		Config.pon("calidad", int(arg.calidad))
	Config.pon("musica", float(arg.get("musica", 0.0)))
	if arg.has("musica"):
		Config.pon("efectos", .9)
	_dib = DisplayServer.get_name() != "headless"
	_dibuja(false)
	add_child((load("res://principal.tscn") as PackedScene).instantiate())
	_sigue()


## Memoria que el sistema cuenta al proceso (solo en Linux), en MB.
static func _rss() -> float:
	var f := FileAccess.open("/proc/self/status", FileAccess.READ)
	while f and not f.eof_reached():
		var l := f.get_line()
		if l.begins_with("VmRSS"):
			return l.replace("VmRSS:", "").strip_edges().to_int() / 1024.0
	return 0.0


func _dibuja(v: bool) -> void:
	if _dib and arg.get("dibuja", "") != "siempre":  # «siempre»: para medir la fluidez de verdad
		RenderingServer.render_loop_enabled = v


func _sigue() -> void:
	var l: PackedStringArray = String(arg.get("guion", "e,3;f,foto;fin")).split(";", false)
	for o in l:
		o = o.strip_edges()
		var k := o.get_slice(",", 0)
		var r := o.substr(k.length() + 1)
		match k:
			"e":
				await get_tree().create_timer(r.to_float(), true, false, true).timeout
			"f":
				await _foto(r)
			"t":
				await _toca(Vector2(r.get_slice(",", 0).to_float(), r.get_slice(",", 1).to_float()))
			"T":
				await _toca_texto(r)
			"TT":   # TT,<texto>[,s]: pulsa el botón en cuanto esté activo
				await _toca_en_cuanto(r.get_slice(",", 0), r.get_slice(",", 1).to_float() if r.contains(",") else 30.0)
			"w":
				await _espera(r)
			"c":
				_campo(r.get_slice(",", 0).to_int(), r.substr(r.find(",") + 1))
			"a":
				var n := r.get_slice(",", 0)
				var j: Variant = JSON.parse_string(r.substr(n.length() + 1)) if r.contains(",") else {}
				Ui.abre(n, j if j is Dictionary else {})
				await get_tree().create_timer(.35).timeout
			"z":
				Ui.cierra()
			"Z":
				Ui.cierra_todo()
			"b":
				Ui.atras()
			"arr":
				var v := r.split_floats(",")
				await _arrastra(Vector2(v[0], v[1]), Vector2(v[2], v[3]), v[4] if v.size() > 4 else .4)
			"g":
				_graba(r)
			"son":
				print("ROBOT sonido: ", Sonido.estado())
			"v":   # v,{"modo":"region","ref":"bosque","dif":0} entra en una partida
				print("ROBOT viaja: ", await Viaje.a(JSON.parse_string(r)))
			"en":   # en,{"modo":…}: espera a estar dentro (o viaja) y a que el mundo esté listo para jugar
				await _dentro_de(JSON.parse_string(r))
			"es":   # es,<s>: espera a que empiece la partida del grupo y a poder moverse
				var t1 := Time.get_ticks_msec() + int(r.to_float() * 1000.0)
				while Time.get_ticks_msec() < t1 and not (_partida() and _partida().puede_mandar() and _partida().terreno and _partida().terreno.preparado and _partida().plano):
					await get_tree().create_timer(.2).timeout
				await get_tree().create_timer(.8).timeout
			"orf":
				Node.print_orphan_nodes()
			"p":
				print("ROBOT ve: ", _ve())
			"op":
				var n := r.get_slice(",", 0)
				var j: Variant = JSON.parse_string(r.substr(n.length() + 1)) if r.contains(",") else null
				var x := await Sesion.opera(n, j)
				print("ROBOT op ", n, ": ", JSON.stringify(x).left(600))
			"ll":
				var n := r.get_slice(",", 0)
				var j: Variant = JSON.parse_string(r.substr(n.length() + 1)) if r.contains(",") else null
				var x := await Red.llama(n, j)
				print("ROBOT llama ", n, ": ", JSON.stringify(x).left(900))
			"x":
				var ex := Expression.new()
				var er := ex.parse(r, ["Sesion", "Datos", "Ui", "Red", "Grupo", "Config", "Charla"])
				print("ROBOT x ", r, " = ", ex.get_error_text() if er != OK else str(ex.execute([Sesion, Datos, Ui, Red, Grupo, Config, Charla], self)).left(4000))
			"cp":  # cp,<archivo> guarda lo copiado con un botón «Copiar»
				FileAccess.open(r, FileAccess.WRITE).store_string(DisplayServer.clipboard_get())
			"cf":  # cf,<n>,<archivo> escribe en el campo n lo que dice un archivo (espera a que exista)
				var ar := r.get_slice(",", 1)
				for _i in 60:
					if FileAccess.file_exists(ar):
						break
					await get_tree().create_timer(.5).timeout
				_campo(r.get_slice(",", 0).to_int(), FileAccess.get_file_as_string(ar).strip_edges())
			"k":   # k,W+D,1.5 mantiene pulsadas las teclas ese tiempo
				var te: Array = Array(r.get_slice(",", 0).split("+"))
				for v in [true, false]:
					for c: String in te:
						var ev := InputEventKey.new()
						ev.physical_keycode = OS.find_keycode_from_string(c)
						ev.keycode = ev.physical_keycode
						ev.pressed = v
						Input.parse_input_event(ev)
					if v:
						await get_tree().create_timer(maxf(.1, r.get_slice(",", 1).to_float())).timeout
			"ir":
				await _camina(r.get_slice(",", 0), r.get_slice(",", 1).to_float() if r.contains(",") else 25.0)
			"auto":
				await _auto(r.get_slice(",", 0).to_float(), r.get_slice(",", 1).to_float() if r.contains(",") else 0.0)
			"usa":
				if _partida():
					_partida().ac.pide(8, null, 0.0)
			"ev":   # ev,ui|no|msg escribe esos sucesos tal como llegan
				_oye = r.split("|", false)
				if not Red.dato.is_connected(_suceso):
					Red.dato.connect(_suceso)
			"dep":   # estado del control en la partida
				var q := _partida()
				if q:
					print("ROBOT control: t=", Time.get_ticks_msec(), " seq=", q.ctl.seq, " pend=", q.ctl._pend.size(), " fps=", Engine.get_frames_per_second(), " st=", q.ctl.st, " cola=", q.ac._cola, " uso=", q.mando.uso, " pos=", q.pos_heroe(), " canal=", q.canal, " mandar=", q.puede_mandar(), " obj=", q.objetos.values().filter(func(o: Objeto) -> bool: return o.srv.distance_to(q.pos_heroe()) < 4.0).map(func(o: Objeto) -> String: return "%s %s %.1f" % [o.k, o.clave if "clave" in o else "", o.srv.distance_to(q.pos_heroe())]))
			"lib":   # deja la partida y la sala que tuviera a medias
				var p: Partida = Novedades.yo.partida if Novedades.yo else null
				if p:
					p.sal()
					await get_tree().create_timer(3.0).timeout
				if Grupo.dentro():
					await Grupo.sal()
				Ui.cierra_todo()
				print("ROBOT libre")
			"mem":  # mem,<nombre>: memoria y objetos vivos, para buscar fugas en sesiones largas
				var mo := func(x: int) -> float: return Performance.get_monitor(x)
				print("ROBOT memoria %s: %.1f MB · proceso %.0f MB · objetos %d · nodos %d · huérfanos %d · recursos %d · texturas %.1f MB · mallas %.1f MB" % [r, mo.call(Performance.MEMORY_STATIC) / 1048576, _rss(), mo.call(Performance.OBJECT_COUNT), mo.call(Performance.OBJECT_NODE_COUNT), mo.call(Performance.OBJECT_ORPHAN_NODE_COUNT), mo.call(Performance.OBJECT_RESOURCE_COUNT), mo.call(Performance.RENDER_TEXTURE_MEM_USED) / 1048576, mo.call(Performance.RENDER_BUFFER_MEM_USED) / 1048576])
			"est":
				print("ROBOT estado: pila=", Ui.pila.map(func(p: Pantalla) -> String: return p.nombre), " dlg=", Ui._dialogos.size(), " red=", Red.estado, " heroe=", Sesion.heroe().get("name", "-"), " nodos=", Performance.get_monitor(Performance.OBJECT_NODE_COUNT), " huérfanos=", Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT))
			"fin":
				break
	_graba("") if _rec else null
	print("ROBOT fin")
	_dibuja(true)
	get_tree().quit()


var _oye := PackedStringArray()


func _suceso(_r: String, op: int, b: PackedByteArray) -> void:
	if op != Red.OP_TICK:
		return
	var h := b.hex_encode()
	for k in _oye:
		var i := h.find(("[\"%s\"" % k).to_utf8_buffer().hex_encode())
		if i >= 0:
			print("ROBOT suceso t=", Time.get_ticks_msec(), " ", b.slice(i / 2).get_string_from_utf8().left(160))


func _partida() -> Partida:
	return Novedades.yo.partida if Novedades.yo and is_instance_valid(Novedades.yo.partida) else null


func _dentro_de(d: Dictionary) -> void:
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < 45000:
		await get_tree().create_timer(.2).timeout
		var pa := _partida()
		if pa:
			if pa.destino.get("modo", "") != d.modo or pa.destino.get("ref", "") != d.get("ref", ""):
				pa.sal()
				await get_tree().create_timer(3.0).timeout
				continue
			if pa.puede_mandar() and pa.terreno and pa.terreno.preparado and pa.plano:
				await get_tree().create_timer(.8).timeout
				print("ROBOT dentro de ", d.modo, " ", d.get("ref", ""), " en ", (Time.get_ticks_msec() - t0) / 1000.0, " s")
				return
		elif Novedades.yo and _ve().contains("AVENTURA"):
			await Viaje.a(d)
	print("ROBOT ✘ no consigue entrar en ", d)


func _camina(k: String, seg: float) -> void:
	var pa := _partida()
	if pa == null or pa.plano == null:
		print("ROBOT ✘ no está en una partida")
		return
	var m := Vector2.INF
	for q: Dictionary in pa.mapa.poi:
		var v := Vector2(q.x, q.y)
		if (q.k == k or q.id == k) and (m == Vector2.INF or v.distance_to(pa.pos_heroe()) < m.distance_to(pa.pos_heroe())):
			m = v
	for o: Objeto in pa.objetos.values():
		if o.k == k and (m == Vector2.INF or o.srv.distance_to(pa.pos_heroe()) < m.distance_to(pa.pos_heroe())):
			m = o.srv
	if m == Vector2.INF:
		print("ROBOT ✘ no hay ningún sitio «", k, "»")
		return
	var pl: RefCounted = load("res://pruebas/autopiloto.gd").new(pa)
	pl.va(m)
	var t := 0.0
	while t < seg and is_instance_valid(pa) and pa.pos_heroe().distance_to(m) > 1.7:
		var d := get_process_delta_time()
		t += d
		pa.mando.mv = pl._sigue(d)
		await get_tree().process_frame
	if is_instance_valid(pa):
		pa.mando.mv = Vector2.ZERO
		print("ROBOT camina hasta ", k, ": a ", snappedf(pa.pos_heroe().distance_to(m), .1), " m en ", snappedf(t, .1), " s")


func _auto(seg: float, cada: float) -> void:
	var pa := _partida()
	if pa == null:
		print("ROBOT ✘ no está en una partida")
		return
	var pl: RefCounted = load("res://pruebas/autopiloto.gd").new(pa)
	var t := 0.0
	var f := cada
	var act := pa.destino
	var tapa := 0.0
	var fin := {}
	while t < seg:
		var d := get_process_delta_time()
		t += d
		if not is_instance_valid(pa) or not pa.is_inside_tree():
			break
		if pa.mapa and not Ui.tapado():
			pl.paso(d)
			tapa = 0.0
		else:  # algo se ha abierto encima: lo mira un momento y lo cierra
			tapa += d
			if pa.acabada and fin.is_empty():
				for p: Pantalla in Ui.pila:
					if is_instance_valid(p) and p.nombre == "resultado":
						fin = p.get("f")
						print("ROBOT final de ", act.get("modo", ""), " ", act.get("ref", ""), ": ok=", fin.get("ok"), " why=", fin.get("why"), " t=", fin.get("t"), " medalla=", fin.get("medal"), " botín=", (fin.get("tot", {}).get("it") if fin.get("tot", {}).get("it") is Array else []).size(), " cofre=", fin.get("tot", {}).get("cof", ""))
						if cada > 0.0:
							await get_tree().create_timer(3.5).timeout
							await _foto("resultado")
			if tapa > 1.2:
				Ui.cierra_todo()
		if cada > 0.0 and t >= f:
			f += cada
			await _foto("auto")
		if OS.has_environment("TRAZA") and int(t / _cada_traza) != int((t - get_process_delta_time()) / _cada_traza):
			_traza(pa, pl, t)
		await get_tree().process_frame
	if is_instance_valid(pa) and pa.mando:
		pa.mando.mv = Vector2.ZERO
		pa.mando.ataca = false
	print("ROBOT juega ", snappedf(t, .1), " s en ", act, ": habilidades ", pl.habs, " usos ", pl.usos, " atascos ", pl.atascos, " esquivas ", pl.esquivas, " caídas ", pl.caidas, " negadas ", pa.ac.negadas if is_instance_valid(pa) else {}, " salas ", pa.salas if is_instance_valid(pa) else {}, " vida ", snappedf(pa.u_yo.hp, 1) if is_instance_valid(pa) and pa.u_yo else -1.0)


var _cada_traza := maxf(.5, OS.get_environment("TRAZA").to_float())


## Con TRAZA=<segundos>: cada cuánto cuenta dónde está, a dónde va y qué tiene cerca.
func _traza(pa: Partida, pl: RefCounted, t: float) -> void:
	if not is_instance_valid(pa):
		return
	var p := pa.pos_heroe()
	var en := []
	for u: Unidad in pa.unidades.values():
		if u.enemigo_de(pa.equipo) and not u.muerto:
			en.append([snappedf(u.srv.distance_to(p), .1), u.def, u.oculto, pa.plano.ve(p, u.srv)])
	en.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	print("TRAZA %.0f s · pos (%.1f, %.1f) · meta %s · anda %s vel %.1f · ataca %s alcance %.1f recurso %d · flecha %s · enemigos %d %s · objetivos %s" % [t, p.x, p.y, pl.meta, pa.mando.mv.snappedf(.1), pa.ctl.vel, pa.mando.ataca, pa.ac.alcance(0), int(pa.ac.recurso), Guia.sigue(pa), en.size(), en.slice(0, 3), pa.hud._der.obs.values().map(func(o: Dictionary) -> String: return "%s %d/%d" % [o.txt, int(o.cur), int(o.max)])])


var _rec: AudioEffectRecord
var _rec_n := ""


## Graba lo que saldría por los altavoces, ya mezclado y limitado.
func _graba(n: String) -> void:
	if _rec == null:
		_rec = AudioEffectRecord.new()
		AudioServer.add_bus_effect(0, _rec)
	if _rec.is_recording_active():
		var w := _rec.get_recording()
		_rec.set_recording_active(false)
		if w:
			w.save_to_wav("%s/%s.wav" % [_sal, _rec_n])
	if n != "":
		_rec_n = n
		_rec.set_recording_active(true)


func _foto(n: String) -> void:
	if not _dib:
		return
	_n += 1
	_dibuja(true)
	for i in 4:
		await RenderingServer.frame_post_draw
	var im := get_viewport().get_texture().get_image()
	im.save_png("%s/%02d_%s.png" % [_sal, _n, n])
	_dibuja(false)


func _boton(p: Vector2, on: bool) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_LEFT
	e.pressed = on
	e.position = p * (Vector2(DisplayServer.window_get_size()) / get_viewport().get_visible_rect().size)
	e.global_position = e.position
	e.button_mask = MOUSE_BUTTON_MASK_LEFT if on else 0
	Input.parse_input_event(e)


func _mueve(p: Vector2, q: Vector2) -> void:
	var k := Vector2(DisplayServer.window_get_size()) / get_viewport().get_visible_rect().size
	var e := InputEventMouseMotion.new()
	e.position = p * k
	e.global_position = e.position
	e.relative = q * k
	e.button_mask = MOUSE_BUTTON_MASK_LEFT
	Input.parse_input_event(e)


func _toca(p: Vector2) -> void:
	_boton(p, true)
	await get_tree().create_timer(.09).timeout
	_boton(p, false)
	await get_tree().create_timer(.25).timeout


func _arrastra(a: Vector2, b: Vector2, seg: float) -> void:
	_boton(a, true)
	await get_tree().process_frame
	var n := 14
	for i in n:
		_mueve(a.lerp(b, (i + 1.0) / n), (b - a) / n)
		await get_tree().create_timer(seg / n).timeout
	_boton(b, false)
	await get_tree().create_timer(.3).timeout


func _todos(n: Node, f: Callable, l: Array) -> void:
	for c in n.get_children(true):
		if c is CanvasItem and not c.visible or c is CanvasLayer and not c.visible:
			continue
		if f.call(c):
			l.append(c)
		_todos(c, f, l)


static func _dice(c: Node) -> String:
	var s := ""
	if c is Button or c is Label or c is RichTextLabel or c is LineEdit:
		s = c.get_parsed_text() if c is RichTextLabel else c.text
	elif "texto" in c and c.texto is String:
		s = c.texto
	elif c is Plaza.Aventura:
		s = "AVENTURA"
	return s


func _raices() -> Array:
	# lo que recibe el toque: diálogos, luego la pantalla de arriba y por último la plaza o la partida
	return [Ui.encima, Ui.pantallas, Novedades.yo, self]


func _toca_texto(r: String) -> void:
	var n := 0
	var t := r
	if r.contains(",") and r.get_slice(",", r.get_slice_count(",") - 1).is_valid_int():
		n = r.get_slice(",", r.get_slice_count(",") - 1).to_int()
		t = r.substr(0, r.rfind(","))
	for z in _raices():
		var l := []
		_todos(z, func(c: Node) -> bool: return c is BaseButton and not c.disabled and _junta(c).findn(t) >= 0, l)
		if l.size() > n:
			var c: Control = l[n]
			var q := c.get_global_rect()
			var pad: Node = c.get_parent()
			while pad:  # si está fuera de la zona visible de una lista, se desplaza
				if pad is ScrollContainer:
					(pad as ScrollContainer).ensure_control_visible(c)
					await get_tree().process_frame
					await get_tree().process_frame
					q = c.get_global_rect().intersection(pad.get_global_rect())
					break
				pad = pad.get_parent()
			await _toca(q.get_center() * 1.0)
			return
	print("ROBOT ✘ no encuentra el botón «", t, "»; ve: ", _ve().left(500))


func _toca_en_cuanto(t: String, tope: float) -> void:
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < tope * 1000:
		for z in _raices():
			var l := []
			_todos(z, func(c: Node) -> bool: return c is BaseButton and not c.disabled and _junta(c).findn(t) >= 0, l)
			if not l.is_empty():
				await _toca_texto(t)
				return
		await get_tree().create_timer(.25).timeout
	print("ROBOT ✘ no se activa el botón «", t, "»; ve: ", _ve().left(700))


## Texto de un botón, incluidos los rótulos que lleva dentro.
static func _junta(c: Node) -> String:
	var s := _dice(c)
	for x in c.get_children():
		s += " " + _junta(x)
	return s


func _espera(r: String) -> void:
	var t := r.get_slice(",", 0)
	var tope := r.get_slice(",", 1).to_float() if r.contains(",") else 15.0
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < tope * 1000:
		if _ve().findn(t) >= 0:
			return
		await get_tree().create_timer(.1).timeout
	print("ROBOT ✘ no aparece «", t, "»; ve: ", _ve().left(700))


func _ve() -> String:
	var o := PackedStringArray()
	var l := []
	for z in _raices():
		_todos(z, func(c: Node) -> bool: return _dice(c) != "", l)
	for c in l:
		o.append(_dice(c))
	return " | ".join(o)


func _campo(n: int, t: String) -> void:
	for z in _raices():
		var l := []
		_todos(z, func(c: Node) -> bool: return c is LineEdit, l)
		if l.size() > n:
			l[n].text = t
			l[n].text_changed.emit(t)
			return
	print("ROBOT ✘ no hay campo ", n)
