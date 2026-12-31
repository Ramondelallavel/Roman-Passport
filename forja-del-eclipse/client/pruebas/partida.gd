extends Node
## Recorre una partida real contra un servidor y toma capturas. Argumentos (tras «--»):
##   servidor= perfil= nick= clase= modo= ref= dif= sal=<carpeta> guion=<acciones>
## guion: lista separada por «;» de  <segundos>:<orden>   órdenes:
##   ve,x,y · ir,poi[,id] · ataca · para · hab,n · esquiva · pocion · usa · foto,nombre · abre,pantalla · cierra · gesto,n · di,texto · corte · sal · fin
## Mientras se espera no se dibuja (en esta máquina no hay tarjeta gráfica) salvo que se pida dibuja=1.

var a := {}
var pa: Partida
var meta := Vector2.INF
var fallos := 0
var _errores := 0


func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		if s.contains("="):
			a[s.get_slice("=", 0)] = s.substr(s.find("=") + 1)
	Config._v.calidad = int(a.get("calidad", "2"))
	Config.aplica()
	await get_tree().process_frame
	RenderingServer.render_loop_enabled = a.get("dibuja", "") == "1"
	if a.has("sal"):
		DirAccess.make_dir_recursive_absolute(a.sal)
	var x := await _entra()
	if not x:
		get_tree().quit(1)
		return
	var d := {"modo": a.get("modo", "region"), "ref": a.get("ref", "bosque"), "dif": int(a.get("dif", "0"))}
	if d.modo == "fosa":
		d.piso = int(a.get("piso", "1"))
	var e: Dictionary = {}
	if a.has("une"):
		var t0 := Time.get_ticks_msec()
		while Time.get_ticks_msec() - t0 < 60000 and e.is_empty():
			await get_tree().create_timer(.3).timeout
	else:
		if Sesion.partida != null and a.get("vuelve", "") != "1":
			await Red.opera("salir")
		var r := await Red.opera("jugar", d)
		if not r.ok:
			print("✘ jugar: ", r)
			get_tree().quit(1)
			return
		e = r.r
	pa = Partida.new()
	add_child(pa)
	pa.termina.connect(func(m: String) -> void:
		print("termina: ", m, " t=", Time.get_ticks_msec() / 1000.0)
		pa.queue_free()
		pa = null)
	pa.entra(e)
	var t := 0.0
	while pa and (pa.u_yo == null or pa.carga.visible_()) and t < 40.0:
		await get_tree().process_frame
		t += get_process_delta_time()
	print("dentro en %.2f s · unidades %d · objetos %d" % [t, pa.unidades.size() if pa else 0, pa.objetos.size() if pa else 0])
	await _guion(a.get("guion", "2:foto,inicio;1:fin"))
	print("fin · fallos ", fallos)
	if pa and a.get("queda", "") != "1":
		await Red.llama("salir")
	Red.cierra()
	await get_tree().create_timer(.2).timeout
	get_tree().quit()


func _entra() -> bool:
	var x := await Red.identifica()
	if not x.ok:
		print("✘ identifica ", x)
		return false
	x = await Red.conecta()
	if not x.ok:
		print("✘ conecta ", x)
		return false
	Red._pon(Red.EN_LINEA)
	x = await Sesion.recarga()
	if not x.ok and x.c == "sin_cuenta":
		x = await Red.opera("alta", {"nick": a.get("nick", "Gd%x" % (randi() & 0xffffff))})
		if not x.ok:
			print("✘ alta ", x)
			return false
		Sesion.pon(x.r)
	if Sesion.E.ch.is_empty():
		x = await Sesion.opera("heroe_crear", {"n": a.get("heroe", "Aldara"), "c": a.get("clase", "caballero"), "l": {"g": int(a.get("g", "0")), "s": 2, "h": 3, "hc": 4, "f": 1}})
		if not x.ok:
			print("✘ héroe ", x)
			return false
	Config.pon("heroe", int(Sesion.E.ch[0].id))
	print("cuenta ", Sesion.E.nick, " héroe ", Sesion.heroe().cls, " nv ", Sesion.heroe().lvl)
	return true


func _guion(s: String) -> void:
	for p in s.split(";"):
		var seg := p.get_slice(":", 0).to_float()
		await _espera(seg)
		var o := p.get_slice(":", 1).split(",")
		if pa == null and not o[0] in ["foto", "fin", "abre"]:
			print("sin partida: ", p)
			continue
		match o[0]:
			"ve":
				meta = Vector2(o[1].to_float(), o[2].to_float())
			"ir":
				meta = Vector2.INF
				var mejor := 1e9
				for q in pa.mapa.get("poi", []):
					if q.k == o[1] and (o.size() < 3 or str(q.get("id", "")) == o[2]):
						var v := Vector2(q.x, q.y)
						if v.distance_to(pa.pos_heroe()) < mejor:
							mejor = v.distance_to(pa.pos_heroe())
							meta = v
				print("ir a ", o[1], " ", meta, " a ", mejor, " m")
			"mv":
				pa.mando.mv = Vector2(o[1].to_float(), o[2].to_float())
				meta = Vector2.INF
			"para":
				meta = Vector2.INF
				pa.mando.mv = Vector2.ZERO
				pa.mando.ataca = false
			"ataca":
				pa.mando.ataca = true
			"hab":
				pa.ac.pide(int(o[1]), null, 0.0)
			"apunta":
				pa.mando.apunta = {"slot": int(o[1]), "vec": Vector2(o[2].to_float(), o[3].to_float()), "no": false}
			"noapunta":
				pa.mando.apunta = {}
			"esquiva":
				pa.ac.pide(6, null, 0.0)
			"pocion":
				pa.ac.pide(7, null, 0.0)
			"usa":
				print("usa: ", pa.mando.uso)
				pa.ac.pide(8, null, 0.0)
			"gesto":
				pa.gesto(int(o[1]))
			"di":
				pa.di(o[1])
			"abre":
				Ui.abre(o[1])
			"cierra":
				Ui.cierra_todo()
			"corte":
				Red._ws.close(-1)
				Red._cae()
			"sal":
				pa.sal()
			"auto":
				await _auto(o[1].to_float())
			"estado":
				_estado()
			"foto":
				await _foto(o[1])
			"fin":
				return


func _estado() -> void:
	var u := pa.u_yo
	print("  t=%.1f pos=%s vida=%d/%d res=%d desf=%.3f jit=%.3f lat=%.3f error=%.3f unidades=%d nodos_fx=%d fps=%d" % [pa.efx.reloj, pa.pos_heroe().snapped(Vector2(.1, .1)), u.hp if u else 0.0, u.hpmax if u else 0.0, pa.ac.recurso, pa._desf, pa._jit, Red.latencia, pa.ctl.error.length(), pa.unidades.size(), pa.efx.get_child_count(), Engine.get_frames_per_second()])


## El piloto juega un rato; con fotos=<n> guarda una captura cada n segundos.
func _auto(seg: float) -> void:
	var pl: RefCounted = load("res://pruebas/autopiloto.gd").new(pa)
	var t0 := Time.get_ticks_msec()
	var cada := float(a.get("fotos", "0"))
	var sig := cada
	var nf := 0
	var peor := 0.0
	var ant := Time.get_ticks_msec()
	while pa and not pa.acabada and Time.get_ticks_msec() - t0 < seg * 1000.0:
		pl.paso(get_process_delta_time())
		await get_tree().process_frame
		var ya := Time.get_ticks_msec()
		peor = maxf(peor, ya - ant)
		ant = ya
		if cada > 0.0 and (ya - t0) / 1000.0 > sig:
			sig += cada
			nf += 1
			if pa:
				_estado()
			await _foto("f%d" % nf)
			ant = Time.get_ticks_msec()
	if pa:
		pa.mando.mv = Vector2.ZERO
		pa.mando.ataca = false
	print("piloto: %.0f s · habilidades %s · usos %d · peor cuadro %.0f ms · nodos %d · acabada %s" % [(Time.get_ticks_msec() - t0) / 1000.0, pl.habs, pl.usos, peor, Performance.get_monitor(Performance.OBJECT_NODE_COUNT), pa == null or pa.acabada])


func _espera(seg: float) -> void:
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < seg * 1000.0:
		if pa and pa.u_yo and meta != Vector2.INF:
			var v := meta - pa.pos_heroe()
			if v.length() < 1.2:
				pa.mando.mv = Vector2.ZERO
				meta = Vector2.INF
			else:
				pa.mando.mv = v.normalized()
		await get_tree().process_frame


func _foto(n: String) -> void:
	var antes := RenderingServer.render_loop_enabled
	RenderingServer.render_loop_enabled = true
	for i in 3:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [a.get("sal", "."), n])
	RenderingServer.render_loop_enabled = antes
	print("foto ", n)
