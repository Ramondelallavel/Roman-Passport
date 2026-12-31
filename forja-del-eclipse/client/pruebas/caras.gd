extends Control
## Primeros planos de los rasgos del héroe: caras.tscn -- sal=<archivo.png> [alto=.62] [centro=.9] [giro=.3]

func _ready() -> void:
	RenderingServer.render_loop_enabled = false
	var sal := ""
	var alto := .62
	var centro := .90
	var giro := .3
	for a in OS.get_cmdline_user_args():
		if a.begins_with("sal="): sal = a.substr(4)
		if a.begins_with("alto="): alto = a.substr(5).to_float()
		if a.begins_with("centro="): centro = a.substr(7).to_float()
		if a.begins_with("giro="): giro = a.substr(5).to_float()
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var g := GridContainer.new()
	g.columns = 5
	add_child(g)
	var l := [{"g": 0, "s": 1, "h": 1, "hc": 2, "f": 0}, {"g": 0, "s": 3, "h": 3, "hc": 0, "f": 4}, {"g": 0, "s": 0, "h": 5, "hc": 4, "f": 8}, {"g": 0, "s": 5, "h": 7, "hc": 7, "f": 11}, {"g": 0, "s": 2, "h": 0, "hc": 3, "f": 6},
		{"g": 1, "s": 1, "h": 1, "hc": 2, "f": 0}, {"g": 1, "s": 0, "h": 3, "hc": 4, "f": 1}, {"g": 1, "s": 4, "h": 5, "hc": 0, "f": 2}, {"g": 1, "s": 2, "h": 7, "hc": 6, "f": 0}, {"g": 1, "s": 5, "h": 8, "hc": 7, "f": 1}]
	var no := Color(1, 1, 1, 0)
	var cl := ["caballero", "barbaro", "mago", "paladin", "cazador", "asesino", "mago", "caballero", "paladin", "cazador"]
	for i in l.size():
		var v := Vitrina.new()
		v.custom_minimum_size = Vector2(252, 352)
		v.alto = alto
		v.centro = centro
		v.giro = giro
		v.cara = alto < .8
		g.add_child(v)
		v.heroe({"clase": cl[i], "look": l[i], "eq": {"pecho": [1, no], "pantalones": [1, no], "botas": [1, no]}, "arma": [Datos.clases[cl[i]].weapons[0], 0, no, no], "sec": [], "aura": ""})
	await get_tree().create_timer(6.0).timeout
	RenderingServer.render_loop_enabled = true
	for i in 6:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(sal)
	get_tree().quit()
