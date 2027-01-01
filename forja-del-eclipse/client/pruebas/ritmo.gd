extends Node
## Comprueba la fluidez automática con teléfonos imaginarios: cuánto tardan su procesador y su tarjeta gráfica en cada imagen.
##   godot --headless --path client res://pruebas/ritmo.tscn

var _mal := 0
var g := RandomNumberGenerator.new()


func _ready() -> void:
	get_viewport().scaling_3d_scale = 1.0
	# nombre · calidad · ajustes · procesador ms · gráfica ms a toda resolución · ¿pantalla sin triple búfer? · [nitidez, límite, procesador] esperados
	_caso("potente", 2, {}, 5, 9, false, [100, 60, false])
	_caso("gráfica justa", 2, {}, 6, 24, false, [85, 60, false])
	_caso("gráfica floja", 2, {}, 8, 32, false, [70, 60, false])
	_caso("gráfica muy floja", 2, {}, 8, 80, false, [60, 30, false])
	_caso("procesador justo", 2, {}, 24, 6, false, [100, 45, true])
	_caso("procesador flojo", 2, {}, 31, 6, false, [100, 30, true])
	_caso("procesador justo, media", 1, {}, 24, 6, false, [85, 45, true])
	_caso("gráfica floja, media", 1, {}, 8, 40, false, [70, 45, false])
	_caso("gráfica floja, baja", 0, {}, 12, 60, false, [60, 45, false])
	_caso("pantalla a saltos, gráfica", 2, {}, 6, 20, true, [85, 60, false])
	_caso("pantalla a saltos, procesador", 2, {}, 20, 6, true, [100, 30, true])
	_caso("imágenes fijadas por el jugador", 2, {"fps": 60}, 24, 6, false, [100, 60, true])
	_caso("nitidez fijada por el jugador", 2, {"escala": 100}, 6, 24, false, [100, 30, false])
	_caso("todo fijado", 2, {"escala": 75, "fps": 45}, 30, 40, false, [75, 45, false])
	_caso("ahorro de batería", 2, {"ahorro": true}, 20, 20, false, [75, 30, false])
	_caso("imposible", 2, {}, 20, 400, false, [50, 30, false], true)
	_ruido("gráfica floja", 2, 8, 60, false)
	_ruido("gráfica muy floja", 2, 10, 120, false)
	_ruido("procesador justo", 2, 26, 6, true)
	_aprende()
	print("RITMO ", "correcto" if _mal == 0 else "CON %d FALLOS" % _mal)
	get_tree().quit(1 if _mal else 0)


func _caso(nom: String, calidad: int, aj: Dictionary, cpu: float, gpu: float, saltos: bool, esp: Array, agota := false) -> void:
	for k in ["fps", "escala", "ahorro"]:
		Config._v[k] = aj.get(k, Config.DEFECTO[k])
	Config._v.calidad = calidad
	Config._v.ritmo = []
	var r := Ritmo.new()
	Config.ritmo = r
	r.activo = true
	Config.aplica()
	var ult := 0.0
	var cambios := 0
	g.seed = hash(nom)
	var t := 0.0
	while t < 900.0:                       # un cuarto de hora de partida
		t += Ritmo.VENTANA
		var e := get_viewport().scaling_3d_scale
		var ms := maxf(cpu, 1.5 + gpu * e * e) * g.randf_range(.97, 1.03)
		if saltos:
			ms = ceilf(ms / 16.67) * 16.67
		if r.mira(minf(Engine.max_fps, 1000.0 / ms)):
			Config.aplica()
			cambios += 1
			ult = t
	var sal := [roundi(get_viewport().scaling_3d_scale * 100), Engine.max_fps, r.cpu]
	var bien: bool = sal == esp and cambios <= 8 and r.agotado == (agota or nom in ["imágenes fijadas por el jugador", "todo fijado"])
	if not bien:
		_mal += 1
		for l in r.diario:
			print("      ", l)
	print("%s %s → nitidez %d %%, %d i/s%s · %d cambios, el último a los %d s%s" % ["✓" if bien else "✘", nom, sal[0], sal[1], ", falta procesador" if sal[2] else "", cambios, int(ult), " · agotado" if r.agotado else ""])
	r.free()


## Un teléfono que se cree potente y no lo es: lo aprendido se recuerda entre partidas y, si no basta, baja de calidad.
func _aprende() -> void:
	for k in ["fps", "escala", "ahorro", "calidad", "techo", "ritmo"]:
		Config._v[k] = Config.DEFECTO[k]
	Config.fuerza = 2
	var r := Ritmo.new()
	Config.ritmo = r
	var sal := []
	for partida in 4:
		r.arranca()
		for v in 60:
			var e := get_viewport().scaling_3d_scale
			if r.mira(minf(Engine.max_fps, 1000.0 / ([40.0, 46.0, 130.0][Config.calidad()] * e * e + 12))):
				Config.aplica()
		sal.append([Config.calidad(), roundi(get_viewport().scaling_3d_scale * 100), Engine.max_fps])
		r.para()
	var bien: bool = sal[0][0] == 2 and sal[1][0] == 1 and sal[2] == sal[3] and sal[3][0] == 1
	if not bien:
		_mal += 1
	print("%s aprende de una partida a otra [calidad, nitidez, límite]: %s" % ["✓" if bien else "✘", sal])
	r.free()
	Config.fuerza = -1


## Lo mismo con escenas que pesan hasta un 20 % más o menos según el momento: cuántas veces acierta qué es lo que falta.
func _ruido(nom: String, calidad: int, cpu: float, gpu: float, esp: bool) -> void:
	var bien := 0
	var cambios := 0
	for i in 200:
		for k in ["fps", "escala", "ahorro"]:
			Config._v[k] = Config.DEFECTO[k]
		Config._v.calidad = calidad
		var r := Ritmo.new()
		Config.ritmo = r
		r.activo = true
		Config.aplica()
		g.seed = i
		var peso := 1.0
		for v in 300:
			peso = clampf(peso + g.randf_range(-.06, .06), .8, 1.2)
			var e := get_viewport().scaling_3d_scale
			if r.mira(minf(Engine.max_fps, 1000.0 / (maxf(cpu, 1.5 + gpu * e * e) * peso))):
				Config.aplica()
				cambios += 1
		bien += 1 if r.cpu == esp else 0
		r.free()
	if bien < 180:
		_mal += 1
	print("%s %s con escenas desiguales: acierta %d de 200, %.1f cambios por partida" % ["✓" if bien >= 180 else "✘", nom, bien, cambios / 200.0])
