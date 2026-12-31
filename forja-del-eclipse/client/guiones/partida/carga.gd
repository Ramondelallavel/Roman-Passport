class_name Carga
extends CanvasLayer
## Pantalla de carga: lugar al que se viaja, un consejo y el avance.

var _r := Control.new()
var _tit := ""
var _sub := ""
var _cons := ""
var _tx: Texture2D
var _t := 0.0
var _k := 0.0
var _meta := 0.0
var _yendo := false


func _init() -> void:
	layer = 19
	_r.set_anchors_preset(Control.PRESET_FULL_RECT)
	_r.mouse_filter = Control.MOUSE_FILTER_STOP
	_r.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_r.draw.connect(_dibuja)
	_r.visible = false
	add_child(_r)


## `e` = destino {modo, ref, dif}; `m` = mapa recibido (si ya se conoce).
func muestra(e: Dictionary, m := {}) -> void:
	var modo: String = e.get("modo", "")
	var ref: String = e.get("ref", "")
	_tit = Datos.lugar(modo, ref)
	var reg := ref if modo == "region" else ""
	match modo:
		"mazmorra":
			reg = Datos.mazmorras.get(ref, {}).get("reg", "")
		"arena":
			reg = Datos.arenas.get(ref, {}).get("reg", "")
		"altar", "mundial", "secreto", "evento", "gremio":
			reg = Datos.jefes.get(ref, {}).get("reg", "")
	_sub = Datos.reg.get(reg, {}).get("name", "") if modo != "region" else Datos.reg.get(ref, {}).get("desc", "")
	if modo != "region" and int(e.get("dif", 0)) > 0:
		_sub += (" · " if _sub != "" else "") + String(Datos.difs[int(e.dif)].name)
	if not _r.visible or _cons == "":
		_cons = Datos.consejos[randi() % Datos.consejos.size()] if not Datos.consejos.is_empty() else ""
		_k = 0.0
	var f := "res://arte/ui/lugar_%s.res" % reg
	_tx = Arte.textura(f if ResourceLoader.exists(f) else "res://arte/ui/fondo.res")
	_meta = .55 if m.is_empty() else .92
	_yendo = false
	_r.modulate.a = 1.0
	_r.visible = true
	set_process(true)


func fuera() -> void:
	if not _r.visible or _yendo:
		return
	_yendo = true
	_k = 1.0
	_r.queue_redraw()
	var t := create_tween()
	t.tween_interval(.08)
	t.tween_property(_r, "modulate:a", 0.0, .45)
	t.tween_callback(func() -> void:
		if _yendo:
			_r.visible = false
			_yendo = false
			_cons = ""
			set_process(false))


func visible_() -> bool:
	return _r.visible and not _yendo


func _process(d: float) -> void:
	_t += d
	_k = maxf(_k, lerpf(_k, _meta, 1.0 - exp(-d * 1.4)))
	_r.queue_redraw()


func _dibuja() -> void:
	var s := _r.size
	_r.draw_rect(Rect2(Vector2.ZERO, s), Color("#07080f"))
	if _tx:
		var ts := _tx.get_size()
		var k := maxf(s.x / ts.x, s.y / ts.y) * (1.02 + .02 * sin(_t * .12))
		var r := s / k
		_r.draw_texture_rect_region(_tx, Rect2(Vector2.ZERO, s), Rect2((ts - r) / 2, r), Color(.8, .8, .85))
	for i in 14:  # penumbra arriba y abajo
		var a := .85 * (1.0 - i / 14.0)
		_r.draw_rect(Rect2(0, s.y - (i + 1) * 20.0, s.x, 20), Color(.015, .018, .035, a))
		_r.draw_rect(Rect2(0, i * 9.0, s.x, 9), Color(.015, .018, .035, a * .7))
	var c := s.x / 2
	var y := s.y - 178.0
	Ui.escribe(_r, Ui.titular, Vector2(c, y), _tit, 44, Color("#ffe3a8"), 1, 10)
	Ui.nueve(_r.get_canvas_item(), "divisor", Rect2(c - 210, y + 15, 420, 8))
	Ui.dibuja(_r, "nudo", Rect2(c - 17, y + 12, 34, 14))
	if _sub != "":
		Ui.escribe(_r, Ui.cursiva, Vector2(c, y + 48), _sub, 20, Color("#d8dcec"), 1, 6)
	var w := minf(560.0, s.x - 120)
	var q := Rect2(c - w / 2, s.y - 92, w, 14)
	Ui.nueve(_r.get_canvas_item(), "barra_fina", q)
	Ui.nueve(_r.get_canvas_item(), "relleno", Rect2(q.position + Vector2(2, 2), Vector2(maxf(4, (w - 4) * _k), 10)), Color("#ffae3a"))
	if _cons != "":
		var f := Ui.letra
		var an := minf(780.0, s.x - 80)
		_r.draw_multiline_string_outline(f, Vector2(c - an / 2, s.y - 52), _cons, HORIZONTAL_ALIGNMENT_CENTER, an, 17, 2, 5, Color(0, 0, 0, .8))
		_r.draw_multiline_string(f, Vector2(c - an / 2, s.y - 52), _cons, HORIZONTAL_ALIGNMENT_CENTER, an, 17, 2, Color("#c9cfe2"))
