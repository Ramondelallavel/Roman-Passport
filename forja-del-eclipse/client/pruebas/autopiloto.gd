extends RefCounted
## Juega a través de los mandos de pantalla (no de la red) para probar el cliente en partidas enteras: esquiva los avisos,
## cumple las mecánicas de los jefes, reanima, abre puertas y recorre la mazmorra como lo haría una persona.

const INUTIL := ["grieta", "trampa", "npc", "mazmorra", "arena", "altar", "mundial", "portal", "salida", "suceso", "hoguera"]

var pa: Partida
var habs := {}
var usos := {}
var atascos := 0
var esquivas := 0
var caidas := 0
var meta := Vector2.INF

var _g: AStarGrid2D
var _plano: Plano
var _huella := 0
var _ruta: PackedVector2Array
var _i := 0
var _ruta_a := Vector2.INF
var _ruta_t := 0.0
var _mv := Vector2.ZERO
var _ata := false
var _pasa := 0.0
var _hab_t := 0.0
var _uso_t := 0.0
var _poc_t := 0.0
var _esq := 0.0
var _planta := 0.0
var _explora_t := 0.0
var _ult := Vector2.ZERO
var _ult_t := 0.0
var _veces := {}          ## objeto → veces que se ha intentado usar
var _hasta := {}          ## objeto → no volver antes de…
var _lado := 1.0
var _estaba := false
var _hace := {}           ## enemigo → última acción anunciada
var _golpes: Array = []   ## últimos golpes recibidos: [instante, % de la vida, qué estaba haciendo quien lo dio]


func _init(p: Partida) -> void:
	pa = p
	_lado = 1.0 if randf() < .5 else -1.0
	# escucha lo que recibe la partida, para poder contar de qué muere
	var ev_a: Callable = p._ev["a"]
	var ev_d: Callable = p._ev["d"]
	p._ev["a"] = func(a: Array, viejo: bool) -> void:
		_hace[int(a[0])] = a[1]
		ev_a.call(a, viejo)
	p._ev["d"] = func(a: Array, viejo: bool) -> void:
		if int(a[0]) == pa.yo and int(a[2]) & 96 == 0 and pa.u_yo:
			_golpes.append([pa.efx.reloj, 100.0 * float(a[1]) / maxf(1.0, pa.u_yo.hpmax), _hace.get(int(a[4]) if a.size() > 4 else 0, "?") + (" (con el tiempo)" if int(a[2]) & 128 else "")])
			if _golpes.size() > 14:
				_golpes.pop_front()
		ev_d.call(a, viejo)


# ───────────────────────── caminos ─────────────────────────
func _malla() -> void:
	var h := 0
	for i in pa.plano.puertas.size():
		if pa.plano.puertas[i].get("c", false):
			h += 1 << (i % 60)
	if _g and _plano == pa.plano and h == _huella:
		return
	_huella = h
	_plano = pa.plano
	_ruta.clear()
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


func _libre(q: Vector2) -> Vector2i:
	var c := Vector2i(floori(q.x), floori(q.y))
	for r in 6:
		for y in range(-r, r + 1):
			for x in range(-r, r + 1):
				if maxi(absi(x), absi(y)) == r and not _plano.bloq(c.x + x, c.y + y):
					return c + Vector2i(x, y)
	return c


func _camino(a: Vector2, b: Vector2, parcial := false) -> PackedVector2Array:
	_malla()
	return _g.get_id_path(_libre(a), _libre(b), parcial)


func va(m: Vector2) -> void:
	meta = m
	_ruta = _camino(pa.pos_heroe(), m, true)
	_i = 0


## Dirección para avanzar por la ruta (la usa también el robot para ir a un sitio).
func _sigue(d: float) -> Vector2:
	var p := pa.pos_heroe()
	_ruta_t += d
	if _ruta_t > 1.5:
		_ruta_t = 0.0
		if p.distance_to(_ult) < .5:
			atascos += 1
			_g = null
			va(meta)
		_ult = p
	return _rumbo(p)


func _rumbo(p: Vector2) -> Vector2:
	while _i < _ruta.size() and p.distance_to(_ruta[_i] + Vector2(.5, .5)) < .8:
		_i += 1
	if _i >= _ruta.size():
		return Vector2.ZERO
	return (_ruta[_i] + Vector2(.5, .5) - p).normalized()


## Punto hacia el que andar para llegar a «m»: recto si se puede; si no, el siguiente de la ruta.
func _hacia(p: Vector2, m: Vector2) -> Vector2:
	var v := m - p
	if v.length() < .3 or pa.plano.barrido(p, v.angle(), v.length(), .42).distance_to(m) < .6:
		_ruta.clear()
		return m
	_malla()
	if _ruta.is_empty() or _ruta_a.distance_to(m) > 1.5 or _i >= _ruta.size():
		_ruta = _camino(p, m, true)
		_ruta_a = m
		_i = 0
	while _i < _ruta.size() and p.distance_to(_ruta[_i] + Vector2(.5, .5)) < .8:
		_i += 1
	return _ruta[_i] + Vector2(.5, .5) if _i < _ruta.size() else m


# ───────────────────────── a dónde ir ─────────────────────────
func _explora(p: Vector2) -> Vector2:
	var flecha := Guia.sigue(pa)   # como una persona: hacia donde apunta la flecha del radar
	if flecha != Vector2.INF:
		return flecha
	if pa.mapa.get("salas", []) is Array and not pa.mapa.salas.is_empty():
		for s in range(1, pa.mapa.salas.size()):
			var q: Dictionary = pa.mapa.salas[s]
			if int(pa.salas.get(s, 0)) >= 2 or q.k == "oculta":
				continue
			var c := Vector2(q.x + q.w / 2.0, q.y + q.h / 2.0)
			if p.distance_to(c) < 2.5:
				c = Vector2(q.x + randf() * q.w, q.y + randf() * q.h)
			if not _camino(p, c).is_empty():
				return c
	if pa.destino.get("modo", "") == "region":
		var l := Progreso.activas(Sesion.heroe())
		var m := Guia.busca(l[0], Sesion.heroe(), pa) if not l.is_empty() else Vector2.INF
		if m != Vector2.INF:
			return m
		var sitios: Array = pa.mapa.get("poi", []).filter(func(q: Dictionary) -> bool: return q.k in ["lugar", "arena", "altar", "hoguera"])
		if not sitios.is_empty():
			var q: Dictionary = sitios.pick_random()
			return Vector2(q.x, q.y)
	return Vector2(pa.mapa.cen[0], pa.mapa.cen[1])


func _sirve(o: Objeto) -> bool:
	if not o.on or o.k in INUTIL or o.k in Objeto.MUDOS or int(_veces.get(o.id, 0)) > 6 and o.k != "astro":
		return false
	match o.k:
		"astro":
			return "meta:%d" % o.st != o.clave
		"brasero", "lampara":
			return o.st == 0
	return true


func _util(p: Vector2, peligro: bool) -> Objeto:
	var b: Objeto = null
	var bd := 46.0
	for o: Objeto in pa.objetos.values():
		if not _sirve(o) or float(_hasta.get(o.id, 0.0)) > pa.efx.reloj:
			continue
		var d := o.srv.distance_to(p)
		if d >= bd or peligro and (d > 6.0 or o.espera > .6):
			continue
		if d > 4.0 and _camino(p, o.srv).is_empty():
			_hasta[o.id] = pa.efx.reloj + 4.0
			continue
		b = o
		bd = d
	return b


func _blanco(p: Vector2) -> Unidad:
	var b: Unidad = null
	var mejor := -1e9
	var pri := {}
	var solo := 0
	for m: Dictionary in pa.mec.activas.values():
		if m.k in ["pillars", "adds", "prison"]:
			for i: int in m.ids:
				pri[i] = 14.0
		elif m.k == "mirror" and not m.prm.is_empty():
			solo = int(m.prm[0])
	for x: Unidad in pa.unidades.values():
		if x.muerto or x.oculto or not x.enemigo_de(pa.equipo) or x.hp <= 0.0 or x.estados.has("invulnerable") or solo != 0 and x.jefe and x.uid != solo:
			continue
		var d := x.srv.distance_to(p)
		if d > 18.0 or not pa.plano.ve(p, x.srv):
			continue
		var s := -d + float(pri.get(x.uid, 0.0)) + (3.0 if pa.objetivo == x else 0.0) + (1.5 if x.hp < x.hpmax * .35 else 0.0)
		if s > mejor:
			mejor = s
			b = x
	return b


# ───────────────────────── peligros ─────────────────────────
## ¿Toca la figura un círculo de radio r en q? Misma prueba que hace el servidor.
func _dentro(sh: int, o: Vector2, dir: float, r0: float, r2: float, ang: float, largo: float, w: float, n: int, full: bool, q: Vector2, r: float) -> bool:
	var v := q - o
	var l := v.length()
	match sh:
		0:
			return l <= r0 + r
		3:
			return l <= r0 + r and l >= r2 - r
		1:
			if l > r0 + r:
				return false
			return ang >= 360.0 or l < r + .35 or absf(angle_difference(dir, v.angle())) <= deg_to_rad(ang) / 2.0 + asin(minf(1.0, r / l))
	n = 1 if sh == 5 else maxi(1, n)
	var paso := TAU / n if sh == 4 else deg_to_rad(ang)
	for i in n:
		var a := dir + PI / 2 if sh == 5 else dir + (i * paso if sh == 4 else (i - (n - 1) / 2.0) * paso)
		var x := v.dot(Vector2.from_angle(a))
		var y := v.dot(Vector2.from_angle(a + PI / 2))
		if x >= (-largo / 2.0 if sh == 5 else (-largo if full else 0.0)) - r and x <= (largo / 2.0 if sh == 5 else largo) + r and absf(y) <= w / 2.0 + r:
			return true
	return false


func _golpe(a: Array, q: Vector2, r: float) -> bool:
	return _dentro(int(a[1]), Vector2(a[2], a[3]), a[4], a[5], a[6], a[7], a[8], a[9], int(a[10]), int(a[11]) == 1, q, r)


func _peligro(p: Vector2, v: Vector2, tau: float) -> float:
	var t := pa.efx.reloj
	var c := 0.0
	for x: Dictionary in pa.vue.avisos.values():
		if int(x.a[14]) == pa.equipo:
			continue
		var dt: float = maxf(0.0, x.fin - t)
		if dt < 2.6 and _golpe(x.a, p + v * minf(tau, dt), .66):
			c += 420.0 / (.5 + dt)
	for z: Dictionary in pa.vue.zonas.values():
		if int(z.a[10]) == pa.equipo or int(z.a[14] if z.a.size() > 14 else 2) & 2 == 0:
			continue
		var o := Vector2(z.raiz.position.x, z.raiz.position.z)
		for k: float in [.4, 1.2]:
			if _dentro(int(z.a[4]), o, z.a[3], z.a[5], 0.0, 0.0, z.a[6], z.a[7], 1, false, p + v * minf(tau, k), .6):
				c += 45.0
	for b: Dictionary in pa.vue.rayos.values():
		var u: Unidad = pa.unidades.get(b.uid)
		if u == null or not b.mal:
			continue
		for k: float in [.1, .35, .7, 1.1]:
			if t + k < b.fin and _dentro(2, u.srv, b.a + b.giro * k, 0.0, 0.0, 0.0, b.l, b.w, 1, false, p + v * minf(tau, k), .8):
				c += 150.0 / (.5 + k)
	for m: Dictionary in pa.vue.vuelos.values():
		if not m.mal:
			continue
		for k: float in [.1, .25, .45, .7]:
			if (m.p + Vector2.from_angle(m.a) * m.v * k).distance_to(p + v * minf(tau, k)) < m.w / 2.0 + .8:
				c += 90.0
				break
	return c


func _otros(q: Vector2, r: float) -> float:
	var s := 0.0
	for u: Unidad in pa.unidades.values():
		if u.tipo == Unidad.JUGADOR and u != pa.u_yo and not u.caido and not u.muerto:
			s += maxf(0.0, r + 1.2 - u.srv.distance_to(q))
	return s


func _cerca(l: Array, q: Vector2) -> float:
	var d := 1e9
	for x: Vector2 in l:
		d = minf(d, x.distance_to(q))
	return d


func _mecanicas(p: Vector2, v: Vector2, tau: float) -> float:
	var c := 0.0
	var q := p + v * minf(tau, .9)
	for m: Dictionary in pa.mec.activas.values():
		var queda: float = m.t0 + m.dur - pa.efx.reloj
		var urge := 40.0 / (.6 + maxf(0.0, queda - 1.2))
		var mia: bool = m.ids.has(pa.yo)
		var jefe: Unidad = pa.unidades.get(m.uid)
		var r: float = m.prm[0] if not m.prm.is_empty() else 3.0
		match m.k:
			"arena":
				if not m.pts.is_empty():
					var d: float = q.distance_to(m.pts[0])
					if d > r - .8:
						c += 60.0 * (d - r + 1.8)
			"bomb":
				if mia:
					c += urge * _otros(q, r)
				else:
					for i: int in m.ids:
						var u: Unidad = pa.unidades.get(i)
						if u:
							c += urge * maxf(0.0, r + 1.2 - u.srv.distance_to(q))
			"chase":
				for x: Vector2 in m.pts:
					c += 120.0 * maxf(0.0, r + 1.6 - x.distance_to(q))
			"dark":
				c += 30.0 * maxf(0.0, _cerca(m.pts, q) - r + 1.0)
			"drag":
				if jefe and m.prm.size() > 2:
					c += 30.0 * maxf(0.0, m.prm[2] + 3.5 - jefe.srv.distance_to(q))
			"focus", "stack":
				if not mia:
					for i: int in m.ids:
						var u: Unidad = pa.unidades.get(i)
						if u:
							c += urge * maxf(0.0, u.srv.distance_to(q) - 1.8)
			"gaze":
				if jefe and queda < .75 and (v == Vector2.ZERO or absf(angle_difference(v.angle(), (jefe.srv - q).angle())) < 1.75):
					c += 900.0
			"hide":
				if jefe:
					var d := 1e9
					for x: Vector2 in m.pts:
						d = minf(d, (x + (x - jefe.srv).normalized() * 1.7).distance_to(q))
					c += urge * maxf(0.0, d - .35)
			"orbs":
				var d := 1e9
				for i in m.pts.size():
					if float(m.hechos.get(i, 0.0)) <= 0.0:
						d = minf(d, m.pts[i].distance_to(q))
				if d < 1e8:
					c += 9.0 * d
			"polarity":
				if m.pts.size() == 2:
					c += urge * maxf(0.0, m.pts[1 if pa.u_yo.estados.has("polo_luna") else 0].distance_to(q) - 1.0)
			"runes":
				var d := 1e9
				for i in m.pts.size():
					if float(m.hechos.get(i, 0.0)) >= 100.0:
						continue
					var ocupada := false
					for u: Unidad in pa.unidades.values():
						if u.tipo == Unidad.JUGADOR and not u.caido and not u.muerto and u.uid < pa.yo and u.srv.distance_to(m.pts[i]) < r + 3.0:
							ocupada = true
					if not ocupada:
						d = minf(d, m.pts[i].distance_to(q))
				if d < 1e8:
					c += 45.0 * maxf(0.0, d - .8)
			"safe":
				c += urge * maxf(0.0, _cerca(m.pts, q) - r * .55)
			"spread":
				c += urge * _otros(q, r)
			"tether":
				for i in range(0, m.ids.size() - (1 if m.pts.is_empty() else 0), 2 if m.pts.is_empty() else 1):
					var o := Vector2.INF
					if m.pts.is_empty():
						if m.ids[i] == pa.yo or m.ids[i + 1] == pa.yo:
							var u: Unidad = pa.unidades.get(m.ids[i + 1] if m.ids[i] == pa.yo else m.ids[i])
							o = u.srv if u else o
					elif m.ids[i] == pa.yo:
						o = m.pts[mini(i, m.pts.size() - 1)]
					if o != Vector2.INF:
						c += 60.0 * maxf(0.0, r + .5 - o.distance_to(q))
			"wall":
				for w: Dictionary in m.muros:
					var e: Vector2 = q - w.c
					var x := e.dot(Vector2.from_angle(w.a))
					var y := e.dot(Vector2.from_angle(w.a + PI / 2))
					var frente: float = -w.R + w.v * maxf(0.0, pa.efx.reloj - w.t0)
					var eta: float = (x - frente) / maxf(.1, w.v) + maxf(0.0, w.t0 - pa.efx.reloj)
					if x > frente - .6 and eta < 3.0:
						c += 200.0 / (.4 + eta) * clampf(absf(y - w.g) - w.hueco / 2.0 + .7, 0.0, 6.0) / 3.0
	return c


# ───────────────────────── decisiones ─────────────────────────
func paso(d: float) -> void:
	_hab_t -= d
	_uso_t -= d
	_poc_t -= d
	_esq -= d
	_pasa -= d
	_planta -= d
	_explora_t -= d
	if pa.u_yo == null or pa.plano == null or not pa.puede_mandar():
		pa.mando.mv = Vector2.ZERO
		pa.mando.ataca = false
		if pa.caido:
			if not _estaba:
				caidas += 1
				var sala: Variant = pa.salas.find_key(1) if pa.salas is Dictionary else "-"
				print("ROBOT cae en %s, sala %s, a manos %s; lleva %s; golpes: %s" % [pa.pos_heroe().round(), sala, pa.hud._suelo._por, pa.u_yo.estados.keys() if pa.u_yo else [], ", ".join(_golpes.map(func(g: Array) -> String: return "-%.0f%% %s hace %.1f s" % [g[1], g[2], pa.efx.reloj - g[0]]))])
			_estaba = true
			if pa.ac.reanima > 0 and _uso_t <= 0.0:
				_uso_t = 1.0
				pa.ac.pide(8, null, 0.0)
		return
	_estaba = false
	if _planta > 0.0:   # acaba de pulsar «usar»: se queda quieto hasta que el servidor empieza la tarea
		_mv = Vector2.ZERO
		_ata = false
	elif _pasa <= 0.0:
		_pasa = .1
		_decide()
	pa.mando.mv = _mv
	pa.mando.ataca = _ata


## Con la marea alta solo se está a salvo en las plataformas: la más cercana, o INF si aquí no hay ninguna.
func _seco(p: Vector2) -> Vector2:
	var mejor := Vector2.INF
	var menos := 16.0
	for y in range(int(p.y) - 15, int(p.y) + 16):
		for x in range(int(p.x) - 15, int(p.x) + 16):
			if pa.plano.celda(x, y) == 8:
				var d := p.distance_to(Vector2(x + .5, y + .5))
				if d < menos and not pa.plano.bloq(x, y):
					menos = d
					mejor = Vector2(x + .5, y + .5)
	return mejor


func _decide() -> void:
	var p := pa.pos_heroe()
	var t := pa.efx.reloj
	var u := pa.u_yo
	var ob := _blanco(p)
	var vel := pa.ctl.vel
	for i in 3:
		if pa.mando.botones.has("don%d" % i):
			pa.mando.botones["don%d" % ((i + randi() % 3) if pa.mando.botones.has("don2") and i == 0 else i)].cb.call()
			break
	if u.hp < u.hpmax * .45 and _poc_t <= 0.0:
		_poc_t = 1.5
		pa.ac.pide(7, null, 0.0)
	if randf() < .02:
		_lado = -_lado
	var amigo: Unidad = null
	for x: Unidad in pa.unidades.values():
		if x.tipo == Unidad.JUGADOR and x != u and x.caido and not x.muerto and not x.enemigo_de(pa.equipo) and x.srv.distance_to(p) < 14.0:
			amigo = x
	var quieto := _peligro(p, Vector2.ZERO, 0.0) + _mecanicas(p, Vector2.ZERO, 0.0)
	if pa.canal > 0.0 and quieto < 400.0:
		_mv = Vector2.ZERO
		_ata = false
		return
	# destino
	var usa: Objeto = null
	var pref := .3
	var seco := _seco(p) if pa._agua_o > 0.0 else Vector2.INF
	if seco != Vector2.INF:
		meta = seco
	elif amigo and quieto < 90.0:
		meta = amigo.srv
		pref = 1.0
		if amigo.srv.distance_to(p) < 2.3 and String(pa.mando.uso.get("txt", "")).begins_with("Reanimar") and _uso_t <= 0.0:
			_uso_t = 1.0
			usos["reanimar"] = int(usos.get("reanimar", 0)) + 1
			_mv = Vector2.ZERO
			pa.ac.pide(8, null, 0.0)
			return
	else:
		usa = _util(p, ob != null)
		if usa:
			meta = usa.srv
			pref = .4
			if pa.mando.uso.get("o", -1) == usa.id and p.distance_to(usa.srv) < usa.radio + 1.1 and _uso_t <= 0.0:
				_uso_t = .7
				_veces[usa.id] = int(_veces.get(usa.id, 0)) + 1
				_hasta[usa.id] = t + usa.espera + 1.4
				usos[usa.k] = int(usos.get(usa.k, 0)) + 1
				_planta = .4
				_mv = Vector2.ZERO
				pa.ac.pide(8, null, 0.0)
				return
		elif ob:
			var lejos := pa.ac.alcance(0) > 5.0
			meta = ob.srv
			pref = ob.radio + (7.0 if lejos else 1.5)
			_explora_t = 0.0
		elif _explora_t <= 0.0 or meta.distance_to(p) < 1.2:
			_explora_t = 5.0
			meta = _explora(p)
	var wp := _hacia(p, meta)
	if wp != meta:
		pref = .1
	# mejor rumbo: 16 direcciones y tres duraciones
	var mejor := Vector2.ZERO
	var menos := 1e18
	for i in range(-1, 16):
		for tau: float in ([.0] if i < 0 else [.2, .5, 1.0]):
			var v := Vector2.ZERO if i < 0 else Vector2.from_angle(i * PI / 8) * vel
			var s := _peligro(p, v, tau) * (.06 if usa else 1.0) + _mecanicas(p, v, tau)
			s += 5.0 * absf((p + v * minf(tau, .6)).distance_to(wp) - pref)
			if i >= 0:
				if pa.plano.barrido(p, v.angle(), vel * tau, .4).distance_to(p) < vel * tau * .55:
					s += 70.0
				if ob and not usa:
					s += 1.2 * (1.0 - cos(angle_difference(v.angle(), (ob.srv - p).angle() + _lado * PI / 2)))
				s += 1.5
			if s < menos:
				menos = s
				mejor = v
	# en los pasos estrechos, seguir la ruta al milímetro
	if wp != meta or usa or not ob:
		var r := (wp - p).normalized() * vel
		if p.distance_to(wp) > pref + .05 and _peligro(p, r, .3) + _mecanicas(p, r, .3) < 30.0:
			mejor = r
	_mv = mejor.normalized() if mejor != Vector2.ZERO else Vector2.ZERO
	# voltereta si ni aun así se evita el golpe
	if _esq <= 0.0 and pa.ac.esquivas > 0:
		for x: Dictionary in pa.vue.avisos.values():
			if int(x.a[14]) != pa.equipo and x.fin - t > 0.0 and x.fin - t < .25 and _golpe(x.a, p + _mv * vel * (x.fin - t), .5):
				_esq = .5
				esquivas += 1
				pa.ac.pide(6, null, 0.0)
				return
		for b: Dictionary in pa.vue.rayos.values():
			var q: Unidad = pa.unidades.get(b.uid)
			if q and b.mal and b.fin - t > .5 and _mv != Vector2.ZERO and _dentro(2, q.srv, b.a, 0.0, 0.0, 0.0, b.l, b.w, 1, false, p, .3) and _dentro(2, q.srv, b.a + b.giro * .3, 0.0, 0.0, 0.0, b.l, b.w, 1, false, p + _mv * vel * .3, .3):
				_esq = .5
				esquivas += 1
				pa.ac.pide(6, null, 0.0)
				return
	var calla := false
	for m: Dictionary in pa.mec.activas.values():
		calla = calla or m.k == "gaze" and m.t0 + m.dur - t < .8
	_ata = ob != null and not calla and not (usa and p.distance_to(ob.srv) > 5.0) and menos < 150.0
	if _ata and _hab_t <= 0.0:
		_hab_t = .35
		var l := []
		for s in range(1, 6):
			var r := pa.ranura(s)
			if r.get("ok", false) and not r.get("vacio", false) and float(r.get("cd", 0)) <= 0.0 and p.distance_to(ob.srv) - ob.radio < maxf(2.0, pa.ac.alcance(s)):
				l.append(s)
		if not l.is_empty():
			var s: int = l.pick_random()
			pa.ac.pide(s, null, 0.0)
			habs[s] = int(habs.get(s, 0)) + 1
	# atasco: si no avanza, olvida la meta
	if t - _ult_t > 3.0:
		if _ult.distance_to(p) < .8 and ob == null and amigo == null:
			atascos += 1
			_explora_t = 0.0
			_g = null
			if usa:
				_hasta[usa.id] = t + 10.0
		_ult = p
		_ult_t = t
