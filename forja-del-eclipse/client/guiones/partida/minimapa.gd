class_name Minimapa
extends Control
## Radar redondo: plano del lugar, compañeros, enemigos a la vista, lugares de interés y dirección del objetivo.

const R := 74.0
const ALCANCE := 30.0                    ## metros del centro al borde
const LUGAR := {"hoguera": ["g:hoguera", "#ffb45a"], "npc": ["g:info", "#ffe08a"], "mazmorra": ["g:puerta", "#d9b3ff"], "arena": ["g:coliseo", "#ffb08a"], "altar": ["g:altar", "#ff8a7a"], "mundial": ["g:eclipse", "#ff7ae0"], "santuario": ["g:santuario", "#8ad8ff"], "cofre": ["g:cofre", "#ffd24a"], "nodo": ["g:mena", "#a8e0ff"], "secreto": ["g:secreto", "#c8a8ff"], "portal": ["g:portal", "#8ab8ff"], "suceso": ["g:bandera", "#ffb04a"], "escalera": ["g:escalera", "#ffe08a"], "salida": ["g:salir", "#ffe08a"], "llave": ["g:llave", "#ffd24a"], "valvula": ["g:rueda", "#ffb04a"], "palanca": ["g:palanca", "#ffb04a"], "respiradero": ["g:rueda", "#ffb04a"], "vela": ["g:vela", "#ffb04a"], "brasero": ["g:fuego", "#ffb04a"], "lampara": ["g:vela", "#ffb04a"], "jaula": ["g:jaula", "#ffd24a"], "astro": ["g:estrella", "#ffb04a"]}

var h: Hud
var memoria: Cartografo.Memoria
var img: ImageTexture
var meta := Vector2.INF                  ## objetivo de la misión seguida
var meta_n := ""
var marcas: Array = []                   ## [punto, instante en que se borra]
var _lam := ColorRect.new()
var _mat := ShaderMaterial.new()
var _sob := Control.new()
var _t := 0.0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(R, R) * 2
	_mat.shader = preload("res://sombreadores/minimapa.gdshader")
	_lam.material = _mat
	_lam.size = size
	_lam.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_lam)
	_sob.size = size
	_sob.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_sob.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_sob.draw.connect(_dibuja)
	add_child(_sob)


func pon(m: Dictionary, celdas: PackedByteArray) -> void:
	if memoria:
		memoria.guarda()
	img = ImageTexture.create_from_image(Cartografo.pinta(m, celdas))
	memoria = Cartografo.Memoria.new(m)
	_mat.set_shader_parameter("mapa", img)
	_mat.set_shader_parameter("visto", memoria.tx)
	_mat.set_shader_parameter("dim", Vector2(m.w, m.h))
	_mat.set_shader_parameter("cuadros", Vector2(memoria.w, memoria.h))
	_mat.set_shader_parameter("radio", ALCANCE)
	marcas.clear()
	meta = Vector2.INF


func _exit_tree() -> void:
	if memoria:
		memoria.guarda()


func _process(d: float) -> void:
	if memoria == null or h.partida.u_yo == null and h.partida.observado() == null:
		return
	var c := _centro()
	_mat.set_shader_parameter("centro", c)
	_t -= d
	if _t <= 0.0:
		_t = .05
		memoria.ve(c, Cartografo.RADIO if h.partida.destino.get("modo", "") == "region" else 17.0)
		_sob.queue_redraw()


func _centro() -> Vector2:
	var o := h.partida.observado()
	return Vector2(o.position.x, o.position.z) if o else h.partida.pos_heroe()


## Punto del mundo → punto del radar (sin recortar).
func _px(p: Vector2) -> Vector2:
	var v := (p - _centro()) / ALCANCE * R
	return size / 2 + Vector2(v.x - v.y, v.x + v.y) * .70710678


func _borde(p: Vector2, m := 9.0) -> Vector2:
	var v := p - size / 2
	return size / 2 + v.limit_length(R - m)


func _ico(p: Vector2, g: String, c: Color, l := 17.0) -> void:
	Ui.dibuja(_sob, g, Rect2(p - Vector2(l, l) / 2 + Vector2(0, 1.2), Vector2(l, l)), Color(0, 0, 0, .8 * c.a))
	Ui.dibuja(_sob, g, Rect2(p - Vector2(l, l) / 2, Vector2(l, l)), c)


func _dibuja() -> void:
	var pa := h.partida
	var c := size / 2
	if memoria:
		var hay := {}
		for o: Objeto in pa.objetos.values():
			if LUGAR.has(o.k) and (o.on or o.k in ["npc", "mazmorra", "arena", "altar", "mundial", "hoguera"]):
				var p := _px(o.srv)
				if p.distance_to(c) < R - 8:
					var mk := pa.marca_objeto(o)
					if mk > 0:
						Ui.escribe(_sob, Ui.negra, p + Vector2(0, 8), "!" if mk == 1 else "?", 22, Color("#ffd24a") if mk < 3 else Color("#8fb8ff"), 1, 6)
					else:
						_ico(p, LUGAR[o.k][0], Color(LUGAR[o.k][1]))
				hay[o.k + o.clave] = 1
		var poi: Variant = pa.mapa.get("poi")
		for q in (poi if poi is Array else []):
			if not LUGAR.has(q.k) or not q.k in ["hoguera", "npc", "mazmorra", "arena", "altar", "mundial"] or hay.has(q.k + str(q.get("id", ""))):
				continue
			var p := _px(Vector2(q.x, q.y))
			if p.distance_to(c) < R - 8 and memoria.sabe(Vector2(q.x, q.y)):
				_ico(p, LUGAR[q.k][0], Color(LUGAR[q.k][1], .85), 15)
		for u: Unidad in pa.unidades.values():
			if u == pa.u_yo or u.oculto or u.muerto or not u.visible:
				continue
			var p := _px(Vector2(u.position.x, u.position.z))
			var fuera := p.distance_to(c) > R - 7
			if u.jefe:
				_ico(_borde(p, 12), "g:calavera", Color("#ff5a4a"), 22)
			elif fuera:
				continue
			elif u.enemigo_de(pa.equipo):
				var fuerte := u.campeon or not u.elites.is_empty()
				_sob.draw_circle(p, 4.2 if fuerte else 3.2, Color(0, 0, 0, .7))
				_sob.draw_circle(p, 3.3 if fuerte else 2.4, Color("#ffb02e") if fuerte else Color("#ff4a38"))
			elif u.tipo == Unidad.JUGADOR and not Grupo.es(u.ficha.get("u", "")):
				_sob.draw_circle(p, 3.6, Color(0, 0, 0, .7))
				_sob.draw_circle(p, 2.7, Color("#7ac8ff"))
		var ts := Time.get_ticks_msec() / 1000.0
		for m in marcas.duplicate():
			if ts > m[1]:
				marcas.erase(m)
			else:
				_ico(_borde(_px(m[0])), "g:diana", Color(1, .85, .35, .6 + .4 * sin(ts * 7.0)), 20)
		if meta != Vector2.INF:
			var p := _px(meta)
			if p.distance_to(c) > R - 10:
				var a := (p - c).angle()
				var q := c + Vector2.from_angle(a) * (R - 8)
				_sob.draw_set_transform(q, a)
				_sob.draw_colored_polygon([Vector2(9, 0), Vector2(-6, -8), Vector2(-2, 0), Vector2(-6, 8)], Color(0, 0, 0, .8))
				_sob.draw_colored_polygon([Vector2(7, 0), Vector2(-4, -5.5), Vector2(-1, 0), Vector2(-4, 5.5)], Color("#ffd24a"))
				_sob.draw_set_transform(Vector2.ZERO)
			else:
				Ui.dibuja(_sob, "marca_mision", Rect2(p - Vector2(10, 10), Vector2(20, 20)))
		for g in h.companeros():
			var p := _borde(_px(g.pos), 10)
			_sob.draw_circle(p, 7.0, Color(0, 0, 0, .8))
			_sob.draw_circle(p, 5.6, Color("#ff5a4a") if g.est in [1, 2] else (Color("#7a8090") if g.est == 3 else Color("#5fe07a")))
			_sob.draw_circle(p, 2.4, Color(1, 1, 1, .9))
	# el héroe: flecha en su dirección
	if pa.u_yo and pa.observado() == null:
		var a := Vector2.from_angle(pa.ctl.dir)
		var g := Vector2(a.x - a.y, a.x + a.y).angle()
		_sob.draw_set_transform(c, g)
		_sob.draw_colored_polygon([Vector2(11, 0), Vector2(-8, -8), Vector2(-4, 0), Vector2(-8, 8)], Color(0, 0, 0, .85))
		_sob.draw_colored_polygon([Vector2(8.5, 0), Vector2(-6, -5.6), Vector2(-3, 0), Vector2(-6, 5.6)], Color("#fff1c8"))
		_sob.draw_set_transform(Vector2.ZERO)
	var q := R * 1.105
	Ui.dibuja(_sob, "aro_grande", Rect2(c - Vector2(q, q), Vector2(q, q) * 2))
