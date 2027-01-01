extends Node
## Reproduce sin servidor un combate grabado con server/cmd/graba. Argumentos (tras «--»):
##   bin=<archivo> vel=<velocidad> sal=<carpeta> fotos=<segundo,segundo,…> desde=<segundo> calidad=<0–2>
##   tirones=1 dibuja siempre y dice qué cuadros tardan más (frio=1: sin preparar antes los efectos)

var a := {}
var pa: Partida
var _m: Array = []
var _ms: Array[float] = []   ## lo que tarda cada cuadro en el procesador, sin dibujar


func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		if s.contains("="):
			a[s.get_slice("=", 0)] = s.substr(s.find("=") + 1)
	Config._v.calidad = int(a.get("calidad", "2"))
	Config.aplica()
	await get_tree().process_frame
	RenderingServer.render_loop_enabled = a.has("tirones")
	if a.has("frio"):
		Efectos._templada = Config.calidad()
	var f := FileAccess.open(a.bin, FileAccess.READ)
	if f == null:
		print("✘ no se puede abrir ", a.bin)
		get_tree().quit(1)
		return
	while f.get_position() < f.get_length():
		var op := f.get_8()
		var t := f.get_32() / 1000.0
		_m.append([op, t, f.get_buffer(f.get_32())])
	var mapa: Dictionary = JSON.parse_string(_m[0][2].get_string_from_utf8())
	var info: Array = mapa.info if mapa.get("info") is Array else []
	pa = Partida.new()
	add_child(pa)
	pa.hud.lec.process_mode = Node.PROCESS_MODE_DISABLED  # nadie maneja: los consejos solo taparían la vista
	pa.hud.lec.hide()
	pa.destino = {"run": "x", "modo": {"region": "region", "mazmorra": "mazmorra", "arena": "arena", "fosa": "fosa", "jcj": "jcj"}.get(String(info[0]) if not info.is_empty() else "", "altar"), "ref": info[1] if info.size() > 1 else "", "dif": 0}
	pa.run = "x"
	pa.set_process(true)
	var fotos := []
	for s in String(a.get("fotos", "")).split(",", false):
		fotos.append(s.to_float())
	var vel := float(a.get("vel", "1"))
	Engine.time_scale = vel
	var i := 0
	var t := 0.0
	var peor := 0.0
	var nf := 0
	var lentos := []
	var telon := false
	while i < _m.size() and t < float(a.get("hasta", "9999")):
		while i < _m.size() and _m[i][1] <= t:
			var x: Array = _m[i]
			pa._dato("x", x[0], x[2])
			i += 1
			if x[0] == Red.OP_MAPA:
				while pa._monta:
					await get_tree().process_frame
		var ya := Time.get_ticks_usec()
		await get_tree().process_frame
		var ms := (Time.get_ticks_usec() - ya) / 1000.0
		peor = maxf(peor, ms)
		_ms.append(ms)
		if a.has("tirones"):
			lentos.append([ms, t])
			if not telon and not pa.carga.visible_() and pa.u_yo:
				telon = true
				printerr("TELÓN ABIERTO a los %.1f s" % t)
		t += get_process_delta_time()
		if not fotos.is_empty() and t >= fotos[0]:
			fotos.pop_front()
			nf += 1
			RenderingServer.render_loop_enabled = true
			Engine.time_scale = .02
			for k in 4:
				await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/f%d.png" % [a.get("sal", "."), nf])
			print("DIBUJO %.0f s · llamadas %d · triángulos %d k · objetos %d · texturas %d MB · mallas %d MB · unidades %d" % [t, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576, pa.unidades.size()])
			RenderingServer.render_loop_enabled = false
			Engine.time_scale = vel
	if a.has("tirones"):
		lentos.sort_custom(func(x: Array, y: Array) -> bool: return x[0] > y[0])
		print("TIRONES ", ", ".join(lentos.slice(0, 12).map(func(x: Array) -> String: return "%.0f ms a los %.1f s" % x)))
	_ms.sort()
	print("cuadros %d · medio %.2f ms · p95 %.2f · p99 %.2f" % [_ms.size(), _ms.reduce(func(x: float, y: float) -> float: return x + y, 0.0) / maxi(1, _ms.size()), _ms[int(_ms.size() * .95)], _ms[int(_ms.size() * .99)]])
	print("%s: %.0f s · unidades %d · nodos %d · efectos %d · peor cuadro %.0f ms" % [String(a.bin).get_file(), t, pa.unidades.size(), Performance.get_monitor(Performance.OBJECT_NODE_COUNT), pa.efx.get_child_count(), peor])
	get_tree().quit()
