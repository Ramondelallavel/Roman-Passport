extends Node
## Raíz de la aplicación: acceso → campamento ↔ partidas. Aquí se decide qué se ve en cada momento.

var camp: Campamento
var part: Partida
var nov := Novedades.new()
var _dentro_ya := false
var _banda: Banda


func _ready() -> void:
	randomize()
	RenderingServer.set_default_clear_color(Color("#06070d"))
	add_child(nov)
	_banda = Banda.new()
	add_child(_banda)
	Red.aviso.connect(func(c: int, d: Variant) -> void:
		if c == 9 and d is Dictionary:
			juega(d))
	Red.expulsado.connect(func(m: String) -> void: _acceso(m))
	Red.vuelta.connect(_vuelta)
	Sesion.entra_en.connect(juega)
	Ui.atras_libre.connect(_atras)
	Ui.cambia_pila.connect(_ahorra)
	_acceso("")


# ───────────────────────── entrada y salida de la cuenta ─────────────────────────
func _acceso(motivo: String) -> void:
	_dentro_ya = false
	Ui.cierra_todo()
	_quita_partida()
	_quita_camp()
	Novedades.cola_modo = ""
	Charla.vacia()
	Grupo.vacia()
	Amigos.vacia()
	Destinos.olvida()
	Sesion.vacia()
	Arte.limpia()
	var p := Ui.abre("acceso", {"motivo": motivo})
	await p.dentro
	Ui.cierra_todo()
	_dentro()


func _dentro() -> void:
	_dentro_ya = true
	Charla.entra()
	if Sesion.E.get("ch", []).is_empty():
		var c := Ui.abre("crear", {"primera": true})
		await c.hecho
		Ui.cierra_todo()
		if not _dentro_ya:
			return
		if await Viaje.a({"modo": "region", "ref": "bosque", "dif": 0}):
			return
	if Sesion.sala is Dictionary:
		await Grupo.retoma(Sesion.sala)
	if Sesion.partida is Dictionary:
		Ui.aviso("Vuelves a tu partida", "bueno")
		juega(Sesion.partida)
		return
	Novedades.retoma_cola()
	_campamento()
	_noticia()


## Noticia publicada por quien administra el servidor: se enseña una sola vez.
func _noticia() -> void:
	var n: Variant = Sesion.srv.get("noticia")
	if n is Dictionary and int(n.get("at", 0)) > int(Config.v("noticia")):
		Config.pon("noticia", int(n.at))
		Ui.pregunta(n.get("titulo", "Noticias"), n.get("texto", ""), ["Entendido"], ["oro"])


# ───────────────────────── campamento ─────────────────────────
func _campamento() -> void:
	if camp or part:
		return
	camp = Campamento.new()
	camp.cambia_region.connect(_rehace)
	add_child(camp)
	move_child(camp, 0)


func _rehace() -> void:
	if camp:
		_quita_camp()
		_campamento.call_deferred()


func _quita_camp() -> void:
	if camp:
		remove_child(camp)
		camp.queue_free()
		camp = null


# ───────────────────────── partidas ─────────────────────────
func juega(e: Dictionary) -> void:
	if e.get("run", "") == "":
		return
	if part:
		if part.run == e.run:  # ya estamos ahí
			Ui.cierra_todo()
			return
		_quita_partida()
	Novedades.cola_modo = ""
	Viaje.luego = null
	_quita_camp()
	Arte.limpia()
	part = Partida.new()
	add_child(part)
	move_child(part, 0)
	nov.partida = part
	var p := part
	part.termina.connect(func(m: String) -> void: _termina(p, m))
	part.entra(e)


func _quita_partida() -> void:
	if part:
		var p := part
		part = null
		nov.partida = null
		for c in p.termina.get_connections():
			p.termina.disconnect(c.callable)
		p._cierra("cambio")
		if p.get_parent():
			p.get_parent().remove_child(p)
		p.queue_free()


func _termina(p: Partida, _motivo: String) -> void:
	if p != part:
		return
	part = null
	nov.partida = null
	remove_child(p)
	p.queue_free()
	if not _dentro_ya:
		return
	var d: Variant = Viaje.luego
	Viaje.luego = null
	var abre: String = d.get("_abre", "") if d is Dictionary else ""
	if d is Dictionary and abre == "" and await Viaje.a(d):
		return
	if part:
		return
	Arte.limpia()
	_campamento()
	if Grupo.dentro() and Grupo.ms.size() > 1:
		Ui.abre("multijugador")
	elif abre != "":
		Ui.abre(abre)
	if Red.vivo():
		await Sesion.recarga()


## Se ha recuperado la conexión: si el sitio en una partida sigue guardado, se vuelve a ella.
func _vuelta() -> void:
	if part == null and _dentro_ya and Sesion.partida is Dictionary:
		juega(Sesion.partida)
	else:
		Novedades.retoma_cola()


func _atras() -> void:
	if part:
		Ui.abre("menu")
	elif camp:
		if await Ui.pregunta("Salir del juego", "¿Quieres cerrar Forja del Eclipse?", ["Salir", "Seguir aquí"], ["rojo", "oro"]) == 0:
			get_tree().quit()


## Con una pantalla opaca delante solo se redibuja lo que cambia.
func _ahorra() -> void:
	var tapa := false
	for x in Ui.pila:
		if x.opaca and x.visible:
			tapa = true
	OS.low_processor_usage_mode = tapa and part == null


func _notification(que: int) -> void:
	if que == NOTIFICATION_APPLICATION_PAUSED:
		AudioServer.set_bus_mute(0, true)
	elif que == NOTIFICATION_APPLICATION_RESUMED:
		AudioServer.set_bus_mute(0, false)


## Aviso discreto mientras se recupera la conexión fuera de una partida.
class Banda extends CanvasLayer:
	var _p: PanelContainer
	var _t := 0.0

	func _init() -> void:
		layer = 22

	func _ready() -> void:
		var f := Ui.fil(10)
		f.add_child(Giro.new(26))
		f.add_child(Ui.t("Sin conexión. Reconectando…", 17, Color("#ffc890"), Ui.gorda))
		_p = Ui.panel("Placa", f)
		_p.theme = Ui.tema
		_p.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_p.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
		_p.grow_horizontal = Control.GROW_DIRECTION_BOTH
		_p.grow_vertical = Control.GROW_DIRECTION_BEGIN
		_p.offset_bottom = -110
		_p.visible = false
		add_child(_p)

	func _process(d: float) -> void:
		var mal: bool = Red.estado == Red.CAIDA and Novedades.yo.partida == null
		_t = _t + d if mal else 0.0
		_p.visible = _t > .8
