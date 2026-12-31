extends Pantalla
## La Fosa Infinita: pisos sin fin contra el reloj, solo o en grupo.

var _izq: VBoxContainer
var _der: VBoxContainer
var _pie: HBoxContainer
var _piso := 1


func monta() -> void:
	titulo = "La Fosa Infinita"
	super()
	var f := Ui.fil(12)
	cuerpo.add_child(f)
	_izq = Ui.col(8)
	var p := Ui.panel("", _izq)
	p.custom_minimum_size.x = 430
	f.add_child(p)
	var c := Ui.col(8)
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f.add_child(c)
	_der = Ui.col(8)
	var d := Ui.panel("", _der)
	d.size_flags_vertical = Control.SIZE_EXPAND_FILL
	c.add_child(d)
	_pie = Ui.fil(10)
	c.add_child(_pie)
	Grupo.cambia.connect(func() -> void:
		if is_inside_tree():
			_botones())


func abre(_a: Dictionary) -> void:
	_pinta()
	await Destinos.pide()
	if is_inside_tree():
		_piso = Destinos.piso
		_pinta()


func refresca(q: Dictionary) -> void:
	if q.is_empty() or q.has("doc") or q.has("ch"):
		_pinta()


func _record() -> int:
	var r: Variant = Sesion.doc("rec")
	return int(r.get("fosa", 0)) if r is Dictionary else 0


func _pinta() -> void:
	var A: Dictionary = Datos.econ.abyss
	Pantalla.vacia(_izq)
	var m := Pozo.new(_piso)
	m.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_izq.add_child(m)
	var fi := Ui.fil(8)
	for q in [["Tu mejor piso", str(_record()) if _record() > 0 else "—", Ui.ORO], ["Empiezas en", "Piso %d" % _piso, Ui.TXT]]:
		var x := Ui.col(-3)
		x.add_child(Ui.t(q[0], 14, Ui.SUAVE, null, 1))
		x.add_child(Ui.t(q[1], 24, q[2], Ui.gorda, 1))
		var p := Ui.panel("Hundido", x)
		p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		fi.add_child(p)
	_izq.add_child(fi)
	Pantalla.vacia(_der)
	var l := Ui.col(14)
	l.add_child(Ui.parrafo("Bajo la Forja hay un pozo al que nadie ha visto el fondo. Cada piso es más cruel que el anterior y el reloj no perdona.", 18, Ui.SUAVE, Ui.cursiva))
	for q in [["g:reloj", "Cada piso, un reloj", "Limpia el piso en menos de %d minutos para bajar al siguiente." % int(float(A.time) / 60)],
			["g:craneo", "Un jefe cada %d pisos" % int(A.boss_every), "Y tras él, un cofre y un don que te acompaña el resto del descenso."],
			["g:subir", "Más hondo, más duro", "La vida enemiga crece un %s %% por piso y su daño un %s %%." % [Ficha.num((float(A.per.hp) - 1) * 100), Ficha.num((float(A.per.dmg) - 1) * 100)]],
			["g:regalo", "Botín del fondo", "Gemas en cada piso, Fragmentos Ancestrales cada %d y un Alma Ancestral cada %d." % [int(A.rewards.fragmentos_every), int(A.rewards.alma_every)]],
			["g:trofeo", "Clasificación semanal", "Los cien más profundos de la semana reciben premio por correo."]]:
		var f := Ui.fil(12)
		f.add_child(Medallon.new(q[0], 56, Color("#b98cff")))
		(f.get_child(0) as Control).mouse_filter = Control.MOUSE_FILTER_IGNORE
		var c := Ui.col(-2)
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c.add_child(Ui.t(q[1], 20, Ui.TXT, Ui.gorda))
		c.add_child(Ui.parrafo(q[2], 17, Ui.SUAVE))
		f.add_child(c)
		l.add_child(f)
	if Destinos.piso > 1:
		l.add_child(Ui.t("¿Desde qué piso?", 18, Ui.ORO, Ui.titular))
		var h := HFlowContainer.new()
		h.add_theme_constant_override("h_separation", 6)
		h.add_theme_constant_override("v_separation", 6)
		var g := ButtonGroup.new()
		var ops := [1]
		var paso := maxi(10, int(ceilf(Destinos.piso / 80.0)) * 10)
		var i := 1 + paso
		while i < Destinos.piso:
			ops.append(i)
			i += paso
		ops.append(Destinos.piso)
		for k: int in ops:
			h.add_child(Ui.pestana("Piso %d" % k, func() -> void:
				_piso = k
				_pinta(), g, k == _piso))
		l.add_child(h)
	_der.add_child(Ui.desliza(l))
	_botones()


func _destino() -> Dictionary:
	return {"modo": "fosa", "ref": "fosa", "dif": 0, "piso": _piso}


func _botones() -> void:
	Pantalla.vacia(_pie)
	var no := Destinos.por("fosa")
	if no != "" and Destinos.d.size() > 0:
		var p := Ui.fil(8)
		p.add_child(Ui.ico("g:candado", 26, Ui.MAL))
		p.add_child(Ui.parrafo(no, 17, Color("#ffb0a4")))
		var h := Ui.panel("Hundido", p)
		h.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_pie.add_child(h)
	elif Viaje.en_grupo() and not Grupo.soy_jefe():
		_pie.add_child(Ui.parrafo("Estás en un grupo: quien dirige la sala elige la próxima partida.", 17, Ui.SUAVE))
	else:
		_bot("Elegir para la sala" if Viaje.en_grupo() else "Descender", "oro", func() -> void: Viaje.a(_destino()), "g:pozo")
		if not Viaje.en_grupo():
			_bot("Con amigos", "azul", func() -> void:
				if Grupo.dentro():
					Grupo.ordena({"k": "act", "d": _destino()})
				elif not await Grupo.crea(_destino()):
					return
				Ui.abre("multijugador", {"ver": "amigos"}), "g:amigo")
	_bot("Clasificación", "azul", func() -> void: Ui.abre("clasificaciones", {"tabla": "fosa"}), "g:trofeo")


func _bot(t: String, e: String, cb: Callable, ic: String) -> void:
	var b := Ui.b(t, e, cb, 20, ic)
	b.custom_minimum_size.y = 62
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_pie.add_child(b)


## Pozo de anillos que se hunde.
class Pozo extends Control:
	var _n := 1
	var _t := 0.0

	func _init(n: int) -> void:
		_n = n
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		clip_contents = true
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _process(d: float) -> void:
		if is_visible_in_tree():
			_t += d
			queue_redraw()

	func _draw() -> void:
		var c := size / 2
		var r := minf(size.x, size.y) * .5
		Ui.dibuja(self, "brillo", Rect2(c - Vector2(r, r) * 1.5, Vector2(r, r) * 3), Color(.55, .3, 1, .35))
		for i in 9:
			var k := fmod(i / 9.0 + _t * .035, 1.0)
			var q := r * pow(1.0 - k, 1.35) * 1.06
			var a := smoothstep(0.0, .12, k)
			draw_circle(c + Vector2(0, k * 14), q, Color(.10 * (1 - k), .07 * (1 - k), .19 * (1 - k), 1))
			draw_arc(c + Vector2(0, k * 14), q, 0, TAU, 72, Color(.75 - k * .3, .52 - k * .25, 1, .75 * a * (1.0 - k * .5)), 2.4, true)
			for j in 12:
				var an := j * TAU / 12 + i * .35 + _t * .03
				draw_line(c + Vector2(0, k * 14) + Vector2.from_angle(an) * q, c + Vector2(0, k * 14) + Vector2.from_angle(an) * q * .955, Color(.8, .62, 1, .55 * a), 3, true)
		Ui.dibuja(self, "g:eclipse", Rect2(c + Vector2(0, 12) - Vector2(22, 22), Vector2(44, 44)), Color(.86, .7, 1, .55 + .25 * sin(_t * 1.7)))
