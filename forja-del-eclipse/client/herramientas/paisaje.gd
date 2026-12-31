extends Node3D
## Revisión de escenarios: paisaje.tscn -- <mapa.json> <salida.png> [x=] [y=] [dist=16] [cab=52] [poi=indice]


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var m: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(a[0]))
	var o := {"x": m.ini[0], "y": m.ini[1], "dist": 13.0, "cab": 50.0, "poi": -1.0, "fov": 38.0}
	for x in a.slice(2):
		o[x.get_slice("=", 0)] = float(x.get_slice("=", 1))
	if o.poi >= 0:
		o.x = m.poi[int(o.poi)].x
		o.y = m.poi[int(o.poi)].y
	var t := Terreno.new()
	add_child(t)
	m.ini = [o.x, o.y]
	var t0 := Time.get_ticks_msec()
	RenderingServer.render_loop_enabled = false  # necesita --fixed-fps
	t.monta(m, Terreno.descifra(m))
	await t.listo
	print("terreno en ", Time.get_ticks_msec() - t0, " ms · piezas ", t._piezas.size(), " · luces ", t.luces.size())
	var tm: Dictionary = t.tema
	var am: Array = tm.amb
	RenderingServer.global_shader_parameter_set("amb_cielo", Color(am[0]))
	RenderingServer.global_shader_parameter_set("amb_suelo", Color(am[1]))
	RenderingServer.global_shader_parameter_set("sol_color", Color(tm.sol) * float(tm.sole))
	RenderingServer.global_shader_parameter_set("heroe", Vector3(o.x, 0, o.y))
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(tm.niebla)
	e.fog_enabled = true
	e.fog_light_color = Color(tm.niebla)
	e.fog_mode = Environment.FOG_MODE_DEPTH
	e.fog_depth_begin = o.dist + 6
	e.fog_depth_end = o.dist + 26
	e.fog_depth_curve = 1.3
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_white = 1.6
	var we := WorldEnvironment.new()
	we.environment = e
	add_child(we)
	var sol := DirectionalLight3D.new()
	sol.look_at_from_position(Vector3(-.55, .78, -.25), Vector3.ZERO)
	sol.light_color = Color(tm.sol)
	sol.light_energy = float(tm.sole)
	sol.shadow_enabled = true
	sol.directional_shadow_max_distance = 45
	add_child(sol)
	var f := Figura.new()
	add_child(f)
	f.criatura("bicho/esqueleto" if Arte.hay("bicho/esqueleto") else "bicho/ent")
	f.position = Vector3(o.x, t.altura(o.x, o.y), o.y)
	f.rotation.y = .6
	var c := Camera3D.new()
	c.fov = o.fov
	add_child(c)
	var r := deg_to_rad(o.cab)
	var obj := Vector3(o.x, .8, o.y)
	c.look_at_from_position(obj + Vector3(cos(r) * .7071, sin(r), cos(r) * .7071) * o.dist, obj)
	for i in 30:
		await get_tree().process_frame
	RenderingServer.render_loop_enabled = true
	for i in 4:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(a[1])
	print("captura · dibujos ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " · primitivas ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	get_tree().quit()
