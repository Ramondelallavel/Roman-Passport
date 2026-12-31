extends RefCounted
## Juega a través de los mandos de pantalla (no de la red): sirve para probar el cliente en partidas largas.

var pa: Partida
var bajas := 0
var habs := {}
var usos := 0
var _g: AStarGrid2D
var _plano: Plano
var _ruta: PackedVector2Array
var _i := 0
var _meta := Vector2.INF
var _t := 0.0
var _hab_t := 0.0
var _uso_t := 0.0
var _quieto_t := 0.0
var _ult := Vector2.ZERO
var _vistos := {}
var _lado := 1.0
var _esq := 0.0


func _init(p: Partida) -> void:
	pa = p


func _malla() -> void:
	_plano = pa.plano
	_g = AStarGrid2D.new()
	_g.region = Rect2i(0, 0, _plano.W, _plano.H)
	_g.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_g.update()
	for y in _plano.H:
		for x in _plano.W:
			if _plano.bloq(x, y):
				_g.set_point_solid(Vector2i(x, y))
			elif _plano.bloq(x + 1, y) or _plano.bloq(x - 1, y) or _plano.bloq(x, y + 1) or _plano.bloq(x, y - 1):
				_g.set_point_weight_scale(Vector2i(x, y), 4.0)


func va(m: Vector2) -> void:
	if _g == null or _plano != pa.plano:
		_malla()
	_meta = m
	var a := Vector2i(pa.pos_heroe())
	_ruta = _g.get_id_path(a, Vector2i(m), true)
	_i = 0


func _sigue(d: float) -> Vector2:
	var p := pa.pos_heroe()
	while _i < _ruta.size() and p.distance_to(Vector2(_ruta[_i]) + Vector2(.5, .5)) < .8:
		_i += 1
	if _i >= _ruta.size():
		return Vector2.ZERO
	if p.distance_to(_ult) < .02:
		_quieto_t += d
		if _quieto_t > 1.5:  # atascado: vuelve a calcular con las puertas de ahora
			_quieto_t = 0.0
			_malla()
			va(_meta)
	else:
		_quieto_t = 0.0
	_ult = p
	if _i >= _ruta.size():
		return Vector2.ZERO
	return (Vector2(_ruta[_i]) + Vector2(.5, .5) - p).normalized()


func _objetivo() -> Vector2:
	var p := pa.pos_heroe()
	var modo: String = pa.destino.get("modo", "")
	if modo == "mazmorra" or modo == "secreto":
		for s in pa.mapa.salas.size():
			if pa.salas.get(s, 0) == 2 or s == 0 or pa.mapa.salas[s].k == "oculta":
				continue
			var q: Dictionary = pa.mapa.salas[s]
			var c := Vector2(q.x + q.w / 2, q.y + q.h / 2)
			if p.distance_to(c) > 3.0:
				return c
			# la sala pide usar algo
			for o: Objeto in pa.objetos.values():
				if o.on and not _vistos.has(o.id) and o.srv.distance_to(p) < 16.0 and not o.k in ["npc", "trampa"]:
					return o.srv
			return c + Vector2.from_angle(randf() * TAU) * 4.0
	var m := Guia.busca(Progreso.activas(Sesion.heroe())[0], Sesion.heroe(), pa) if modo == "region" and not Progreso.activas(Sesion.heroe()).is_empty() else Vector2.INF
	if m != Vector2.INF:
		return m
	var l: Array = pa.mapa.get("poi", []).filter(func(q: Dictionary) -> bool: return q.k in ["lugar", "arena", "altar", "hoguera"])
	if not l.is_empty():
		var q: Dictionary = l[randi() % l.size()]
		return Vector2(q.x, q.y)
	return Vector2(pa.mapa.cen[0], pa.mapa.cen[1])


## ¿Lo que tiene al lado solo abre una pantalla? Entonces no lo toca.
func _abre_algo(p: Vector2) -> bool:
	for o: Objeto in pa.objetos.values():
		if o.srv.distance_to(p) < o.radio + 1.3 and o.k in ["npc", "hoguera", "mazmorra", "arena", "altar", "mundial", "portal"]:
			return true
	return false


func paso(d: float) -> void:
	if pa.u_yo == null or not pa.puede_mandar():
		pa.mando.mv = Vector2.ZERO
		if pa.caido and pa.ac.reanima > 0:
			pa.ac.pide(8, null, 0.0)
		return
	_t -= d
	_hab_t -= d
	_uso_t -= d
	_esq -= d
	var p := pa.pos_heroe()
	var ob: Unidad
	var mejor := 17.0
	for x: Unidad in pa.unidades.values():
		if x.muerto or x.oculto or not x.enemigo_de(pa.equipo) or x.estados.has("invulnerable"):
			continue
		var q := x.srv.distance_to(p) - x.radio
		if q < mejor and pa.plano.ve(p, x.srv):
			mejor = q
			ob = x
	if pa.u_yo.hp < pa.u_yo.hpmax * .45:
		pa.ac.pide(7, null, 0.0)
	var mv := Vector2.ZERO
	pa.mando.ataca = ob != null
	if ob:
		var alc := maxf(1.6, pa.ac.alcance(0) * .8)
		var v := ob.srv - p
		if mejor > alc:
			mv = v.normalized()
		elif alc > 5.0 and mejor < 4.0:
			mv = -v.normalized()
		else:
			mv = v.orthogonal().normalized() * _lado * .7
			if randf() < d * .5:
				_lado = -_lado
		if _hab_t <= 0.0:
			_hab_t = .45
			var l := []
			for s in range(1, 6):
				var r := pa.ranura(s)
				if r.get("ok", false) and not r.get("vacio", false) and float(r.get("cd", 0)) <= 0.0:
					l.append(s)
			if not l.is_empty():
				var s: int = l[randi() % l.size()]
				pa.ac.pide(s, null, 0.0)
				habs[s] = habs.get(s, 0) + 1
		if _esq <= 0.0 and pa.efx.reloj - pa.u_yo.dano_t < .2:
			_esq = 2.5
			pa.ac.pide(6, null, 0.0)
	else:
		if _t <= 0.0 or _i >= _ruta.size():
			_t = 6.0
			va(_objetivo())
		mv = _sigue(d)
	if _uso_t <= 0.0 and pa.mando.uso.get("txt", "") != "" and not _abre_algo(p):
		_uso_t = 3.0
		usos += 1
		pa.ac.pide(8, null, 0.0)
		for o: Objeto in pa.objetos.values():
			if o.srv.distance_to(p) < 3.0:
				_vistos[o.id] = true
	if pa.canal > 0.0:
		mv = Vector2.ZERO
	pa.mando.mv = mv
	for i in 3:
		if pa.mando.botones.has("don%d" % i):
			pa.mando.botones["don%d" % i].cb.call()
			break
