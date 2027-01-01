extends Pantalla
## El Coliseo: combates entre jugadores con rango, y amistosos dentro de la sala.

const ARTE := {"duelo": "g:espadas", "parejas": "g:grupo", "caos": "g:calavera"}
const DICE := {"duelo": "Uno contra uno: gana quien consiga antes tres asaltos.", "parejas": "Dos contra dos, a tres asaltos ganados. Entra con un amigo o a solas.", "caos": "Cuatro Forjados y ninguna alianza: gana quien antes logre diez bajas."}

var _caj := {}
var _pie: HBoxContainer
var _sel := "duelo"
var _esc: Escala


func _init() -> void:
	super()
	monedas = ["honor", "gemas"]


func monta() -> void:
	titulo = "Coliseo"
	super()
	var c := Ui.col(10)
	cuerpo.add_child(c)
	var f := Ui.fil(12)
	f.size_flags_vertical = Control.SIZE_EXPAND_FILL
	c.add_child(f)
	for m: Dictionary in Datos.econ.pvp.modes:
		var x := Ui.col(6)
		var p := Ui.panel("", x)
		p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_caj[m.id] = x
		f.add_child(p)
	_esc = Escala.new()
	c.add_child(Ui.panel("PFino", _esc))
	_pie = Ui.fil(10)
	c.add_child(_pie)
	Red.aviso.connect(func(cod: int, _d: Variant) -> void:
		if cod == 10:
			rehaz.call_deferred(_pinta))
	Grupo.cambia.connect(rehaz.bind(_pinta))
	Red.vuelta.connect(func() -> void: rehaz.call_deferred(_pinta))  # tras un corte se puede seguir en la cola


func abre(a: Dictionary) -> void:
	if a.has("modo"):
		_sel = a.modo
	_pinta()


func refresca(q: Dictionary) -> void:
	if q.is_empty() or q.has("doc") or q.has("ch"):
		_pinta()


func _mia(m: String) -> Dictionary:
	var p: Variant = Sesion.doc("pvp")
	var d := {"r": Datos.econ.pvp.start, "w": 0, "l": 0, "rac": 0, "max": 0}
	if p is Dictionary and p.get(m) is Dictionary:
		d.merge(p[m], true)
	return d


func _pinta() -> void:
	if not is_inside_tree():
		return
	var h := Sesion.heroe()
	var nivel: bool = float(h.get("lvl", 1)) >= 10 or float(h.get("pr", 0)) > 0
	for m: Dictionary in Datos.econ.pvp.modes:
		var c: VBoxContainer = _caj[m.id]
		Pantalla.vacia(c)
		var y := _mia(m.id)
		var rg := Rango.de(float(y.r))
		var col := Color(rg.color)
		c.add_child(Ui.t(m.name, 21, Ui.ORO, Ui.titular, 1))
		var es := Escudo.new(ARTE[m.id], col, func() -> void:
			_sel = m.id
			_esc.pon(float(y.r)))
		c.add_child(es)
		c.add_child(Ui.t(rg.name, 23, col.lerp(Color.WHITE, .3), Ui.titular, 1))
		c.add_child(Ui.t("%d puntos" % int(y.r), 18, Ui.TXT, Ui.gorda, 1))
		var ra := int(y.get("rac", 0))
		var s := "%d victorias · %d derrotas" % [int(y.w), int(y.l)]
		if ra >= 2:
			s += " · racha de %d" % ra
		c.add_child(Ui.t(s if int(y.w) + int(y.l) > 0 else "Aún sin combates esta temporada", 15, Ui.SUAVE, null, 1))
		c.add_child(Ui.hueco())
		var p := Ui.parrafo(DICE[m.id], 16, Ui.SUAVE)
		p.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		c.add_child(p)
		if Novedades.cola_modo == m.id:
			c.add_child(Espera.new())
			var b := Ui.b("Dejar de buscar", "gris", func() -> void:
				if await Ui.llama("deja_cola") != null:
					Novedades.cola_modo = ""
					_pinta(), 19)
			b.custom_minimum_size.y = 58
			c.add_child(b)
			continue
		var b := Ui.b("Buscar rival", "oro", func() -> void: _busca(m.id), 21, "g:espadas")
		b.custom_minimum_size.y = 58
		b.disabled = not nivel or Novedades.cola_modo != ""
		c.add_child(b)
		var a := Ui.b("Amistoso en la sala", "azul", func() -> void: _amistoso(m.id), 17)
		a.disabled = not nivel
		c.add_child(a)
	_esc.pon(float(_mia(_sel).r))
	Pantalla.vacia(_pie)
	var t := Ui.parrafo("El nivel y el equipo se igualan: aquí manda la destreza. Ganar da %d de honor y perder %d. Los rangos se premian al acabar la semana." % [int(Datos.econ.pvp.honor.win), int(Datos.econ.pvp.honor.loss)] if nivel else "El Coliseo se abre al nivel 10.", 16, Ui.SUAVE if nivel else Ui.MAL)
	_pie.add_child(t)
	for q in [["Tienda de honor", "azul", func() -> void: Ui.abre("tienda", {"ver": "honor"}), "g:tienda"], ["Clasificación", "azul", func() -> void: Ui.abre("clasificaciones", {"tabla": "jcj_" + _sel}), "g:trofeo"]]:
		var b := Ui.b(q[0], q[1], q[2], 18, q[3])
		b.custom_minimum_size = Vector2(210, 52)
		_pie.add_child(b)


func _busca(m: String) -> void:
	if m == "parejas":
		if Grupo.ms.size() > 2:
			Ui.aviso("Las parejas son de dos y en tu sala sois más. Para un combate entre vosotros, elige «Amistoso»", "aviso", "", 4.5)
			return
		if Grupo.ms.size() < 2:
			var i := await Ui.pregunta("Combate por parejas", "Entra con un amigo desde una sala de dos, o busca a solas: tu pareja será otra persona que también esté buscando.", ["Buscar a solas", "Ir a la sala", "Cancelar"], ["oro", "azul", "gris"])
			if i == 1:
				Ui.abre("multijugador")
			if i != 0:
				return
		elif not Grupo.soy_jefe():
			Ui.aviso("Quien dirige la sala inicia la búsqueda", "aviso")
			return
	elif Grupo.ms.size() > 1:
		Ui.aviso("Con un grupo solo se busca rival por parejas. Para un combate entre vosotros, elige «Amistoso»", "aviso", "", 4.5)
		return
	if await Ui.llama("busca", {"modo": m}) != null:
		Novedades.cola_modo = m
		Novedades.cola_t = Time.get_ticks_msec() / 1000.0
		Sonido.toca("cuerno")
		_pinta()


func _amistoso(m: String) -> void:
	var d := {"modo": "jcj", "ref": m, "dif": 0}
	if not Grupo.dentro():
		if not await Grupo.crea(d):
			return
	elif Grupo.soy_jefe():
		Grupo.ordena({"k": "act", "d": d})
	else:
		Ui.aviso("El líder del grupo elige la próxima partida", "aviso")
		return
	Ui.abre("multijugador")


## Emblema del modo sobre el color del rango.
class Escudo extends BaseButton:
	var _i := ""
	var _c := Color.WHITE

	func _init(ic: String, c: Color, cb: Callable) -> void:
		_i = ic
		_c = c
		custom_minimum_size = Vector2(150, 138)
		size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		focus_mode = Control.FOCUS_NONE
		mouse_filter = Control.MOUSE_FILTER_PASS
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		pressed.connect(cb)

	func _draw() -> void:
		var c := size / 2
		Ui.dibuja(self, "rayos", Rect2(c - Vector2(100, 100), Vector2(200, 200)), Color(_c, .32))
		Ui.dibuja(self, "g:laurel", Rect2(c - Vector2(66, 62), Vector2(132, 132)), _c)
		draw_circle(c, 39, Color(.03, .03, .06))
		draw_arc(c, 39, 0, TAU, 48, _c, 3, true)
		Ui.dibuja(self, _i, Rect2(c - Vector2(25, 25), Vector2(50, 50)), Color("#ffe9c0"))


class Espera extends HBoxContainer:
	var _l := Ui.t("", 18, Ui.TXT, Ui.gorda)

	func _init() -> void:
		alignment = BoxContainer.ALIGNMENT_CENTER
		add_theme_constant_override("separation", 10)
		add_child(Giro.new(30))
		add_child(_l)

	func _process(_d: float) -> void:
		_l.text = "Buscando rival · %s" % Datos.tiempo(Time.get_ticks_msec() / 1000.0 - Novedades.cola_t)


## Escala de rangos con la posición propia.
class Escala extends Control:
	var _r := 0.0

	func _init() -> void:
		custom_minimum_size = Vector2(600, 64)
		size_flags_horizontal = Control.SIZE_EXPAND_FILL
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func pon(r: float) -> void:
		_r = r
		queue_redraw()

	func _draw() -> void:
		var l: Array = Datos.econ.pvp.ranks
		var w := size.x / l.size()
		var act := Rango.de(_r)
		for i in l.size():
			var x: Dictionary = l[i]
			var c := Color(x.color)
			var q := Rect2(i * w + 4, 4, w - 8, 34)
			var on: bool = x.name == act.name
			var pas: bool = _r >= float(x.r)
			Ui.nueve(get_canvas_item(), "fila_on" if on else "fila", q)
			Ui.dibuja(self, "g:laurel", Rect2(q.position + Vector2(8, 5), Vector2(24, 24)), c if pas else Color(c, .35))
			Ui.escribe(self, Ui.gorda, Vector2(q.position.x + 38, q.end.y - 10), x.name, 16, c.lerp(Color.WHITE, .3) if pas else Color(.5, .52, .6), 0, 3)
			Ui.escribe(self, Ui.letra, Vector2(q.get_center().x, 56), "%d" % int(x.r), 14, Ui.SUAVE, 1, 3)
			if on:
				var s: Dictionary = Rango.siguiente(_r)
				if not s.is_empty():
					var k := clampf((_r - float(x.r)) / (float(s.r) - float(x.r)), 0, 1)
					draw_rect(Rect2(q.position + Vector2(6, q.size.y - 5), Vector2((q.size.x - 12) * k, 3)), c)
