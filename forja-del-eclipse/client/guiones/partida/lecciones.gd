class_name Lecciones
extends Control
## Lecciones breves que salen justo cuando hacen falta (moverse, atacar, esquivar, curarse…) y señalan el botón del que hablan.
## Cada una se enseña una vez por cuenta: queda apuntada en el teléfono y en el servidor. Nunca tapan un control ni paran el juego.

## id → [qué señala, texto, icono]
const L := {
	"mover": ["palanca", "Desliza el pulgar para [b]moverte[/b]", "g:mano"],
	"usar": ["uso", "Acércate a algo que brille y toca el botón para [b]hablar, abrir o recoger[/b]", "usar"],
	"atacar": ["0", "Deja pulsado el botón grande para [b]atacar[/b]", "bas"],
	"esquivar": ["6", "¡El suelo rojo avisa del golpe! Sal de ahí o [b]esquiva[/b]: durante el salto nada te hiere", "esquiva"],
	"pocion": ["7", "Estás malherido: bebe una [b]poción[/b]. Se rellenan en las hogueras", "pocion"],
	"habilidad": ["1", "Tu primera [b]habilidad[/b]: tócala para lanzarla o arrástrala para apuntar", "hab"],
	"mision": ["radar", "Sigue el [b]rombo dorado[/b] del mapa: lleva a tu encargo", "marca_mision"],
	"cobrar": ["b:mision", "¡Encargo completado! Vuelve con quien te lo dio, o [b]tócalo[/b] para cobrarlo", "me_misiones"],
	"bolsa": ["b:m_inventario", "Llevas en la [b]bolsa[/b] algo mejor que lo que vistes: ábrela y equípalo", "me_bolsa"],
	"hoguera": ["uso", "Las [b]hogueras[/b] curan, rellenan pociones y te dejan viajar entre ellas", "g:hoguera"],
	"talentos": ["yo", "Tienes [b]puntos de talento[/b]: toca tu retrato para repartirlos", "me_talentos"],
	"grupo": ["b:m_multijugador", "Se lucha mejor en compañía: abre [b]Grupo[/b], crea una sala y pasa el código a tus amigos", "me_grupo"],
	"mapa": ["b:m_mapa", "El [b]mapa[/b] te enseña mazmorras, arenas, jefes y todo lo que has descubierto", "me_mapa"],
}
const ORDEN := ["mover", "esquivar", "pocion", "atacar", "habilidad", "cobrar", "usar", "hoguera", "bolsa", "mision", "talentos", "mapa", "grupo"]
const BASICAS := ["mover", "usar", "atacar", "esquivar", "pocion", "habilidad", "mision", "cobrar", "hoguera", "mapa", "bolsa"]
const VETERANO := 12                    ## a partir de este nivel ya no se explican las básicas

var hud: Hud
var _act := ""
var _t := 0.0
var _bien := 0.0
var _pausa := 1.6
var _mira := 0.0
var _cerca := 99.0                      ## enemigo más próximo
var _peligro := -9.0
var _reloj := 0.0
var _andado := 0.0
var _antes := Vector2.INF
var _usos := {}
var _abierta := {}
var _mejor := false
var _caja: PanelContainer
var _txt: RichTextLabel
var _ico: TextureRect


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	set_anchors_preset(Control.PRESET_FULL_RECT)


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var f := Ui.fil(12)
	_ico = Ui.ico("g:mano", 40)
	_ico.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	f.add_child(_ico)
	_txt = Ui.rico("", 20)
	_txt.autowrap_mode = TextServer.AUTOWRAP_OFF
	_txt.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	f.add_child(_txt)
	_caja = Ui.panel("Negro", Ui.margen(f, 10, 5, 14, 5))
	_caja.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_caja.visible = false
	add_child(_caja)
	hud.mando.pide.connect(func(s: int, _d: Variant, _r: float) -> void: _usos[s] = int(_usos.get(s, 0)) + 1)
	Ui.cambia_pila.connect(func() -> void:
		for p in Ui.pila:
			if is_instance_valid(p):
				_abierta[p.nombre] = true)


static func vista(id: String) -> bool:
	return int((Config.v("tutorial") as Dictionary).get(id, 0)) == 1 or int(Sesion.doc("tut", {}).get(id, 0)) == 1


static func apunta(id: String) -> void:
	if vista(id):
		return
	var d: Dictionary = (Config.v("tutorial") as Dictionary).duplicate()
	d[id] = 1
	Config.pon("tutorial", d)
	Sesion.opera("ajustes", {"tut": {id: 1}})


## Vuelve a enseñarlas todas (desde Ajustes).
static func olvida() -> void:
	var d := {}
	for k in L:
		d[k] = 0
	for k: String in Config.v("tutorial"):
		d[k] = 0
	Config.pon("tutorial", {})
	await Sesion.opera("ajustes", {"tut": d})


## La partida avisa de un ataque enemigo que va a caer sobre el héroe.
func peligro() -> void:
	_peligro = _reloj


# ───────────────────────── cuándo ─────────────────────────
func _process(d: float) -> void:
	_reloj += d
	var pa := hud.partida
	if pa == null or pa.u_yo == null or pa.caido or pa.acabada or Ui.tapado() or Hallazgo.ocupado():
		_caja.visible = false
		queue_redraw()
		return
	var p := pa.pos_heroe()
	if _antes != Vector2.INF:
		_andado += minf(1.0, p.distance_to(_antes))
	_antes = p
	if hud.mando.ataca:
		_usos[0] = float(_usos.get(0, 0)) + d * 2.0
	_mira -= d
	if _mira <= 0.0:
		_mira = .3
		_observa(p)
	if _act == "":
		_pausa -= d
		if _pausa <= 0.0 and _mira == .3:
			for id: String in ORDEN:
				if not vista(id) and (int(Sesion.heroe().get("lvl", 1)) < VETERANO or not id in BASICAS) and _toca(id):
					_muestra(id)
					break
	else:
		_t += d
		if _bien > 0.0:
			_bien -= d
			if _bien <= 0.0:
				_act = ""
				_pausa = 1.4
		elif _hecha(_act):
			apunta(_act)
			_bien = .9
			_ico.texture = Ui.icono("g:ok")
			_ico.modulate = Ui.BIEN
			Sonido.toca("don_ok", .5)
		elif _t > 5.0 and not _toca(_act) or _t > 30.0:   # ya no viene al caso: volverá a salir
			_act = ""
			_pausa = 6.0 if _t > 30.0 else 2.0
	_pinta()
	queue_redraw()


func _observa(p: Vector2) -> void:
	_cerca = 99.0
	for x: Unidad in hud.partida.unidades.values():
		if is_instance_valid(x) and not x.muerto and x.tipo != Unidad.JUGADOR and x.enemigo_de(hud.partida.equipo):
			_cerca = minf(_cerca, x.srv.distance_to(p))
	_mejor = _hay_mejor()


func _hay_mejor() -> bool:
	if vista("bolsa"):
		return false
	var h := Sesion.heroe()
	var puesto := Sesion.equipo()
	for it: Dictionary in Sesion.bolsa():
		if int(it.get("rq", 1)) > int(h.get("lvl", 1)) or not Aspecto.puede(h.get("cls", ""), it.d):
			continue
		var r := Ficha.ranura_de(it, puesto)
		if r != "" and float(it.get("pw", 0)) > float(puesto.get(r, {}).get("pw", 0)):
			return true
	return false


func _toca(id: String) -> bool:
	var pa := hud.partida
	var calma := _cerca > 13.0
	match id:
		"mover":
			return pa.puede_mandar()
		"atacar":
			return _cerca < 9.0
		"habilidad":
			return _cerca < 9.0 and vista("atacar") and _lista(1)
		"esquivar":
			return _reloj - _peligro < 1.0 and _lista(6)
		"pocion":
			return pa.u_yo.hp < pa.u_yo.hpmax * .5 and _lista(7) and not pa.sin_pociones
		"usar":
			return not hud.mando.uso.is_empty() and calma
		"hoguera":
			var o: Variant = pa.objetos.get(hud.mando.uso.get("o", -1))
			return o is Objeto and is_instance_valid(o) and (o as Objeto).k == "hoguera" and calma and vista("usar")
		"cobrar":
			return pa.destino.get("modo", "") == "region" and Progreso.por_cobrar() > 0 and hud.mando.botones.mision.on
		"mision":
			return vista("mover") and calma and hud.radar.meta != Vector2.INF
		"bolsa":
			return calma and _mejor
		"talentos":
			return calma and int(Sesion.heroe().get("pts", 0)) > 0
		"mapa":
			return calma and vista("mision") and _reloj > 100.0
		"grupo":
			return calma and pa.destino.get("modo", "") == "region" and int(Sesion.heroe().get("lvl", 1)) >= 3 and not Grupo.dentro() and _reloj > 60.0
	return false


func _lista(s: int) -> bool:
	var r := hud.partida.ranura(s)
	return not r.is_empty() and not r.vacio and r.ok and float(r.cd) <= 0.0


func _hecha(id: String) -> bool:
	match id:
		"mover":
			return _andado > 5.0
		"atacar":
			return float(_usos.get(0, 0)) >= 1.4
		"habilidad":
			for s in range(1, 6):
				if int(_usos.get(s, 0)) > 0:
					return true
			return false
		"esquivar":
			return int(_usos.get(6, 0)) > 0
		"pocion":
			return int(_usos.get(7, 0)) > 0
		"usar", "hoguera":
			return int(_usos.get(8, 0)) > 0
		"mision":
			return _t > 7.0
		"cobrar":
			return Progreso.por_cobrar() == 0 or _abierta.has("misiones")
		"bolsa":
			return _abierta.has("inventario")
		"talentos":
			return _abierta.has("heroe")
		"mapa":
			return _abierta.has("mapa") or _t > 9.0
		"grupo":
			return _abierta.has("multijugador") or _t > 12.0
	return true


func _muestra(id: String) -> void:
	_act = id
	_t = 0.0
	_bien = 0.0
	if id in ["usar", "hoguera"]:
		_usos.erase(8)
	elif id == "mover":
		_andado = 0.0
	_abierta.clear()
	var ic: String = L[id][2]
	if ic == "bas":
		ic = "bas_" + String(Sesion.heroe().get("cls", "caballero"))
	elif ic == "hab":
		var l: Array = Sesion._l(Sesion.heroe(), "load")
		ic = l[0] if not l.is_empty() and Ui.hay(str(l[0])) else "me_habilidades"
	_ico.texture = Ui.icono(ic)
	_ico.modulate = Color.WHITE
	_txt.text = L[id][1]
	_caja.reset_size()
	Sonido.toca("don", .45)


# ───────────────────────── dibujo ─────────────────────────
func _pinta() -> void:
	_caja.visible = _act != ""
	if _act == "":
		return
	var a := clampf(_t / .25, 0.0, 1.0)
	if _bien > 0.0:
		a = clampf(_bien / .35, 0.0, 1.0)
	_caja.modulate.a = a
	var y := Ui.borde.y + maxf(108.0, hud._jefes.alto() + 20.0)
	_caja.position = Vector2(size.x / 2 - _caja.size.x / 2, y - (1.0 - a) * 14.0)


## Rectángulo (y si es redondo) de lo que señala la lección.
func _blanco(que: String) -> Array:
	var m := hud.mando
	match que:
		"palanca":
			return [_cir(m._pal, Mando.PALANCA_R), true]
		"uso":
			return [m.caja_uso(), false]
		"radar":
			return [Rect2(hud.radar.position, Vector2.ONE * Minimapa.R * 2), true]
		"yo":
			return [Rect2(hud._yo.position, Vector2(92, 92)), true]
	if que.begins_with("b:"):
		var b: Dictionary = m.botones.get(que.substr(2), {})
		return [b.get("q", Rect2()), false]
	var s := que.to_int()
	return [_cir(m.centro(s), m.radio(s)), true]


static func _cir(c: Vector2, r: float) -> Rect2:
	return Rect2(c - Vector2(r, r), Vector2(r, r) * 2)


func _draw() -> void:
	if _act == "" or _bien > 0.0 or not _caja.visible:
		return
	if L[_act][0] == "uso" and hud.mando.uso.is_empty():
		return
	var b := _blanco(L[_act][0])
	var q: Rect2 = b[0]
	if q.size.x <= 0.0:
		return
	for i in 2:
		var k := fposmod(_t * .9 + i * .5, 1.0)
		var c := Color(1, .86, .42, (1.0 - k) * .95)
		if b[1]:
			Ui.dibuja(self, "aro_grande", q.grow(q.size.x * (.02 + .24 * k)), c)
		else:
			Ui.nueve(get_canvas_item(), "marco_luz", q.grow(3.0 + 12.0 * k), c)
	if _act == "mover":
		var v := Vector2.from_angle(sin(_t * 1.5) * 1.5 - PI / 2) * Mando.PALANCA_R * .8 * clampf(sin(_t * 1.5) * .5 + 1.0, 0, 1)
		Ui.dibuja(self, "g:mano", Rect2(q.get_center() + v - Vector2(6, 4), Vector2(46, 46)), Color(1, .95, .8, .95))
