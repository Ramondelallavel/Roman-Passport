extends Node3D
## Escenario de revisión: godot --path client res://herramientas/escaparate.tscn -- salida.png [dist=6] [cab=12] [alto=1] [t=1.0] elemento…
##   elemento: h:clase:nivel[:g:s:h:hc:f][:clip]  ·  c:ruta[:alto][:clip]  ·  m:ruta/pieza

var figs: Array[Figura] = []


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var sal := a[0]
	var o := {"dist": 6.0, "cab": 12.0, "alto": 1.0, "t": 1.0, "sep": 1.6, "giro": 25.0, "fov": 36.0}
	var el := []
	for x in a.slice(1):
		if x.contains("=") and o.has(x.get_slice("=", 0)):
			o[x.get_slice("=", 0)] = float(x.get_slice("=", 1))
		else:
			el.append(x)
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(.13, .15, .19)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(.42, .5, .62)
	e.ambient_light_energy = .9
	e.tonemap_mode = Environment.TONE_MAPPER_ACES
	var we := WorldEnvironment.new()
	we.environment = e
	add_child(we)
	var sol := DirectionalLight3D.new()
	sol.look_at_from_position(Vector3(-.55, .78, .45), Vector3.ZERO)
	sol.light_color = Color(1, .88, .7)
	sol.light_energy = 1.5
	sol.shadow_enabled = true
	add_child(sol)
	var su := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(60, 60)
	su.mesh = pm
	var sm := StandardMaterial3D.new()
	sm.albedo_color = Color(.22, .23, .25)
	su.material_override = sm
	add_child(su)
	var n := el.size()
	for i in n:
		var p: PackedStringArray = el[i].split(":")
		var x: float = (i - (n - 1) / 2.0) * o.sep
		match p[0]:
			"h":
				var f := Figura.new()
				add_child(f)
				figs.append(f)
				var v := int(p[2])
				var eq := {}
				for q in Figura.PIEZAS:
					eq[q] = [v]
				var C: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://datos/clases.json"))
				var cl: Dictionary = C.classes.filter(func(z: Dictionary) -> bool: return z.id == p[1])[0]
				var L := {"g": 0, "s": 1, "h": 3, "hc": 1, "f": 0}
				if p.size() > 7:
					L = {"g": int(p[3]), "s": int(p[4]), "h": int(p[5]), "hc": int(p[6]), "f": int(p[7])}
				f.lista.connect(_clip.bind(f, p[3] if p.size() == 4 else (p[8] if p.size() > 8 else "")))
				f.viste(p[1], L, eq, [cl.weapons[0], [0, 1, 3, 5, 7, 8][v]], [cl.off, [0, 1, 3, 5, 6, 7][v]])
				f.position.x = x
				f.rotation.y = deg_to_rad(o.giro)
			"c":
				var f := Figura.new()
				add_child(f)
				figs.append(f)
				f.lista.connect(_clip.bind(f, p[3] if p.size() > 3 else ""))
				f.criatura(p[1], float(p[2]) if p.size() > 2 else 0.0)
				f.position.x = x
				f.rotation.y = deg_to_rad(o.giro)
			"m":
				var k := p[1].rsplit("/", true, 1)
				var m := Arte.modelo(k[0])
				var mi := MeshInstance3D.new()
				mi.mesh = m.mallas[k[1]]
				mi.material_override = Arte.material(m)
				mi.position.x = x
				mi.rotation.y = deg_to_rad(o.giro)
				add_child(mi)
	var c := Camera3D.new()
	c.fov = o.fov
	add_child(c)
	var r := deg_to_rad(o.cab)
	c.look_at_from_position(Vector3(0, o.alto + sin(r) * o.dist, cos(r) * o.dist), Vector3(0, o.alto, 0))
	# Solo se dibujan los últimos fotogramas (necesita --fixed-fps; no usar si hay partículas de GPU).
	RenderingServer.render_loop_enabled = false
	var t0 := Time.get_ticks_msec()
	while not figs.all(func(f: Figura) -> bool: return f.montada) and Time.get_ticks_msec() - t0 < 30000:
		await get_tree().process_frame
	var t := 0.0
	while t < o.t:
		await get_tree().process_frame
		t += get_process_delta_time()
	RenderingServer.render_loop_enabled = true
	for i in 4:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(sal)
	print("captura ", sal, " · dibujos ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " · primitivas ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	get_tree().quit()


func _clip(f: Figura, n: String) -> void:
	if n != "":
		f.accion(n, .5, 5.0)
