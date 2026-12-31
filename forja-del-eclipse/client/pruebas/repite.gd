extends Node
## Reproduce sin servidor un combate grabado con server/cmd/graba. Argumentos (tras «--»):
##   bin=<archivo> vel=<velocidad> sal=<carpeta> fotos=<segundo,segundo,…> desde=<segundo> calidad=<0–2>

var a := {}
var pa: Partida
var _m: Array = []


func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		if s.contains("="):
			a[s.get_slice("=", 0)] = s.substr(s.find("=") + 1)
	Config._v.calidad = int(a.get("calidad", "2"))
	Config.aplica()
	await get_tree().process_frame
	RenderingServer.render_loop_enabled = false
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
	while i < _m.size():
		while i < _m.size() and _m[i][1] <= t:
			var x: Array = _m[i]
			pa._dato("x", x[0], x[2])
			i += 1
			if x[0] == Red.OP_MAPA:
				while pa._monta:
					await get_tree().process_frame
		var ya := Time.get_ticks_usec()
		await get_tree().process_frame
		peor = maxf(peor, (Time.get_ticks_usec() - ya) / 1000.0)
		t += get_process_delta_time()
		if not fotos.is_empty() and t >= fotos[0]:
			fotos.pop_front()
			nf += 1
			RenderingServer.render_loop_enabled = true
			Engine.time_scale = .02
			for k in 4:
				await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/f%d.png" % [a.get("sal", "."), nf])
			RenderingServer.render_loop_enabled = false
			Engine.time_scale = vel
	print("%s: %.0f s · unidades %d · nodos %d · efectos %d · peor cuadro %.0f ms" % [String(a.bin).get_file(), t, pa.unidades.size(), Performance.get_monitor(Performance.OBJECT_NODE_COUNT), pa.efx.get_child_count(), peor])
	get_tree().quit()
