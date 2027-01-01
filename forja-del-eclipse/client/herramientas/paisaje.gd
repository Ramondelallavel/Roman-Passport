extends Node3D
## Revisión de escenarios: paisaje.tscn -- <mapa.json> <salida.png> [x=] [y=] [dist=16] [cab=52] [poi=indice] [luz=indice] [giro=45] [alza=.8] [fov=38] [fig=0]


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var m: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(a[0]))
	var o := {"x": m.ini[0], "y": m.ini[1], "dist": 13.0, "cab": 50.0, "poi": -1.0, "luz": -1.0, "fov": 38.0, "giro": 45.0, "alza": .8, "fig": 1.0}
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
	if o.luz >= 0 and o.luz < t.luces.size():  # encuadra una lámpara
		o.x = t.luces[int(o.luz)][0]
		o.y = t.luces[int(o.luz)][2]
		t.enfoca(Vector2(o.x, o.y), true)
	var tm: Dictionary = t.tema
	Clima.aplica(tm)
	RenderingServer.global_shader_parameter_set("heroe", Vector3(o.x, 0, o.y))
	var we := WorldEnvironment.new()
	we.environment = Clima.entorno(tm, o.dist)
	add_child(we)
	add_child(Clima.sol(tm))
	for n in Tiempo.del_tema(tm, 2):
		add_child(n)
	if o.fig > 0:
		var f := Figura.new()
		add_child(f)
		f.criatura("bicho/esqueleto" if Arte.hay("bicho/esqueleto") else "bicho/ent")
		f.position = Vector3(o.x, t.altura(o.x, o.y), o.y)
		f.rotation.y = .6
	var c := Camera3D.new()
	c.fov = o.fov
	add_child(c)
	var r := deg_to_rad(o.cab)
	var obj := Vector3(o.x, o.alza, o.y)
	var g := deg_to_rad(o.giro)
	c.look_at_from_position(obj + Vector3(cos(r) * cos(g), sin(r), cos(r) * sin(g)) * o.dist, obj)
	for i in 30:
		await get_tree().process_frame
		RenderingServer.global_shader_parameter_set("reloj", 20.0 + i / 60.0)
	RenderingServer.render_loop_enabled = true
	for i in 4:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(a[1])
	print("captura · dibujos ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " · primitivas ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	get_tree().quit()
