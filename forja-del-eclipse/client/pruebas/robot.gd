extends Node
## Maneja la aplicación entera como lo haría una persona, siguiendo un guion:
##   godot … res://pruebas/robot.tscn -- servidor=… perfil=… sal=<carpeta> "guion=e,2;f,uno;T,Jugar;fin"
## Órdenes: e,<seg> espera · f,<nombre> foto · t,x,y toca · T,<texto>[,n] toca el botón con ese texto · w,<texto>[,seg] espera un texto
##   c,<n>,<texto> escribe en el campo n · a,<pantalla>[,json] abre · z cierra · Z cierra todo · b atrás · arr,x0,y0,x1,y1 arrastra
##   v,{"modo":…,"ref":…,"dif":0} viaja a una partida
##   g,<nombre> graba el sonido hasta la siguiente «g» · son dice qué suena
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


func _dibuja(v: bool) -> void:
	if _dib:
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
			"lib":   # deja la partida y la sala que tuviera a medias
				var p: Partida = Novedades.yo.partida if Novedades.yo else null
				if p:
					p.sal()
					await get_tree().create_timer(3.0).timeout
				if Grupo.dentro():
					await Grupo.sal()
				Ui.cierra_todo()
				print("ROBOT libre")
			"est":
				print("ROBOT estado: pila=", Ui.pila.map(func(p: Pantalla) -> String: return p.nombre), " dlg=", Ui._dialogos.size(), " red=", Red.estado, " heroe=", Sesion.heroe().get("name", "-"), " nodos=", Performance.get_monitor(Performance.OBJECT_NODE_COUNT), " huérfanos=", Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT))
			"fin":
				break
	_graba("") if _rec else null
	print("ROBOT fin")
	_dibuja(true)
	get_tree().quit()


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
