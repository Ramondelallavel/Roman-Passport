class_name Acciones
extends RefCounted
## Lo que hace el héroe propio: esperas, recurso, cola de botones, puntería automática y adelanto de animaciones,
## tajos y proyectiles. El servidor decide siempre; esto solo evita que se note el viaje de ida y vuelta.

const COLA := .32                ## un botón pulsado un poco antes de tiempo se guarda este rato
const COMBO := .9                ## pausa que reinicia la cadena de golpes
const FALTA := {"vacio": "Equipa una habilidad en esta ranura", "cd": "Todavía no está lista", "silencio": "Estás silenciado", "objetivo": "No hay ningún objetivo al alcance", "esquiva": "Aún no puedes esquivar", "enraizado": "Estás enraizado", "prohibido": "Aquí no se puede usar", "pocion": "No te quedan pociones", "vida": "Ya tienes toda la vida", "nada": "No hay nada que usar aquí"}

var p: Partida
var hab: Array = []              ## ranuras 1–5: {} o ficha efectiva
var basicos: Array = []
var oso: Array = []
var recurso := 0.0
var recurso_max := 100.0
var listo: Array[float] = [0, 0, 0, 0, 0, 0, 0, 0]   ## instante en que vuelve cada ranura
var total: Array[float] = [1, 1, 1, 1, 1, 1, 1, 1]
var cargas: Array[int] = [0, 0, 0, 0, 0, 0]
var esquivas := 2
var esquivas_max := 2
var esq_listo := 0.0
var esq_cd := 3.2
var pociones := 0
var reanima := 0
var objetivo: Unidad             ## último blanco
var va_a: Unidad                 ## enemigo hacia el que se camina con el ataque pulsado

var _cola := {}
var _ac := {}                    ## acción en curso {id, s, t, fin, ch, ok:[bool]}
var _hechas: Array = []          ## adelantadas sin confirmar {id, t}
var _combo := 0
var _combo_fin := -9.0
var _vel_b := 1.0
var _vel_h := 1.0
var _gasto: Array = []           ## [secuencia, coste] sin confirmar
var _corte_t := -9.0
var negadas := {}                ## «ranura motivo» → veces que el servidor ha dicho que no (para las pruebas)
var _antes := {}                 ## ranura → [listo, cargas] antes de usarla (por si el servidor la niega)
var _queja_t := -9.0
var _alc := {}


func _init(partida: Partida) -> void:
	p = partida
	for i in 3:
		var d: Dictionary = Datos.acciones["oso_%d" % (i + 1)]
		oso.append(_ficha(["oso_%d" % (i + 1), 0, 0, 0, 0, 0, d.rec, 0, .4, d.steps[0].at]))


# ───────────────────────── lo que dice el servidor ─────────────────────────
func _ficha(l: Variant) -> Dictionary:
	if not l is Array:
		return {}
	var d: Dictionary = Datos.acciones.get(l[0], {})
	return {"id": l[0], "coste": float(l[1]), "cd": float(l[2]), "rng": float(l[3]), "cargas": int(l[4]), "cast": float(l[5]), "rec": float(l[6]), "ch": float(l[7]), "mv": float(l[8]), "tarde": float(l[9]), "mov": l[10] if l.size() > 10 else null, "d": d, "apunta": d.get("aim", "dir"), "alc": float(l[3]) if float(l[3]) > 0 else alcance_de(d)}


## hab [ranuras], [básicos], [esquivas, % distancia, espera, velocidad de ataque]
func equipa(a: Array) -> void:
	hab.clear()
	for x in a[0]:
		hab.append(_ficha(x))
	basicos.clear()
	for x in a[1]:
		basicos.append(_ficha(x))
	esquivas_max = int(a[2][0])
	p.ctl.esquiva_mas = float(a[2][1])
	esq_cd = maxf(.3, float(a[2][2]))
	_vel_b = maxf(.5, 1.0 + float(a[2][3]) / 100.0)
	_vel_h = 1.0 + maxf(-40.0, float(a[2][3])) / 200.0


## cd1…cd7, esquivas, espera de esquiva, pociones, reanimaciones, cargas1…5
func esperas(a: Array) -> void:
	var t := p.efx.reloj
	for i in range(1, 8):
		var v: float = maxf(0.0, float(a[i - 1]))
		# lo recién usado aún no lo sabe el servidor: no se borra su espera
		if v <= .05 and _antes.has(i) and t - float(_antes[i][2]) < Red.latencia + .15:
			continue
		listo[i] = t + v
		var tot := 12.0
		if i <= 5 and i <= hab.size() and not hab[i - 1].is_empty():
			tot = hab[i - 1].cd
		total[i] = maxf(tot, v)
	if t - _corte_t > Red.latencia + .15 or int(a[7]) < esquivas:
		esquivas = int(a[7])
	esq_listo = t + float(a[8])
	pociones = int(a[9])
	reanima = int(a[10])
	for i in range(1, 6):
		if a.size() > 10 + i:
			if _antes.has(i) and int(a[10 + i]) > cargas[i] and t - float(_antes[i][2]) < Red.latencia + .15:
				continue  # la carga recién gastada tampoco la sabe todavía
			cargas[i] = int(a[10 + i])


## Recurso del servidor menos lo gastado en controles que aún no ha visto.
func pon_recurso(v: float, m: float, ack: int) -> void:
	recurso_max = maxf(1.0, m)
	while not _gasto.is_empty() and ControlHeroe._menor_igual(_gasto[0][0], ack):
		_gasto.pop_front()
	for g in _gasto:
		v -= g[1]
	recurso = clampf(v, 0.0, recurso_max)


## El servidor confirma una acción propia: [uid, acción, dir, x, y, preparación, bloqueo, velocidad, objetivo, ranura]
func confirma(a: Array) -> void:
	var id: String = a[1]
	var s := int(a[9])
	var t := p.efx.reloj
	var d: Dictionary = Datos.acciones.get(id, {})
	if float(d.get("ch", 0)) <= 0.0:
		if s == 0:
			_vel_b = float(a[7])
		elif s < 6:
			_vel_h = float(a[7])
	for i in _hechas.size():
		if _hechas[i].id == id and t - float(_hechas[i].t) < 1.5:
			_hechas = _hechas.slice(i + 1)
			return
	# no se había adelantado: se representa ahora
	var l := _lista()
	if s == 0:
		for i in l.size():
			if l[i].id == id:
				_combo = i + 1
				_combo_fin = t + float(a[6])
	var f := _ficha([id, 0, 0, d.get("rng", 0), 0, float(a[5]) * float(a[7]), 0, d.get("ch", 0), 0, 0])
	_representa(f, s, float(a[2]), Vector2(a[3], a[4]), float(a[7]), float(a[6]), t)


func niega(s: int, por: String) -> void:
	var t := p.efx.reloj
	var k := "%d %s" % [s, por]
	negadas[k] = int(negadas.get(k, 0)) + 1
	if _antes.has(s) and t - float(_antes[s][2]) < 1.5:
		listo[s] = _antes[s][0]
		if s < 6:
			cargas[s] = _antes[s][1]
		_antes.erase(s)
	if s == 6:
		_corte_t = -9.0
	_gasto.clear()
	if not _ac.is_empty() and int(_ac.s) == s:
		corta()
	queja(por, s)


## La acción en curso se ha interrumpido en el servidor.
func cancelada() -> void:
	if p.efx.reloj - _corte_t < Red.latencia + .4:
		return  # la cortó la esquiva, que aquí ya se vio
	corta()
	p.ctl.bloqueo = 0.0


func corta() -> void:
	if _ac.is_empty() or p.efx.reloj > _ac.fin:
		return
	_ac.ok[0] = false
	_ac = {}
	p.vue.olvida_fantasmas()
	var u := p.u_yo
	if u and is_instance_valid(u):
		u.corta(p.efx)


func limpia() -> void:
	_cola = {}
	_ac = {}
	_hechas.clear()
	_gasto.clear()
	_antes.clear()
	_combo = 0
	objetivo = null


# ───────────────────────── botones ─────────────────────────
func queja(por: String, s := -1) -> void:
	var t := p.efx.reloj
	if t - _queja_t < .7:
		return
	_queja_t = t
	var txt: String = FALTA.get(por, "")
	if por == "recurso":
		txt = "No tienes suficiente " + String(p.clase().get("res", {}).get("name", "energía"))
	if txt != "":
		p.hud.queja(txt)
		Sonido.toca("no", .5)


func pide(s: int, dir: Variant, dist: float) -> void:
	var t := p.efx.reloj
	if s >= 1 and s <= 5:
		if s > hab.size() or hab[s - 1].is_empty():
			queja("vacio")
			return
		if listo[s] - t > COLA and not (int(hab[s - 1].cargas) > 1 and cargas[s] > 0):
			queja("cd")
			return
		if recurso < hab[s - 1].coste and not _gratis():
			queja("recurso")
			return
	elif s == 6 and esquivas <= 0 and esq_listo - t > COLA:
		queja("esquiva")
		return
	elif s == 7:
		if p.sin_pociones:
			queja("prohibido")
			return
		if pociones <= 0:
			queja("pocion")
			return
		if listo[7] - t > COLA:
			queja("cd")
			return
	_cola = {"s": s, "dir": dir, "dist": dist, "fin": t + COLA}


func _gratis() -> bool:
	var u := p.u_yo
	return u != null and u.estados.has("caz_temporada")


func _lista() -> Array:
	return oso if p.u_yo and p.u_yo.estados.has("dru_oso") else basicos


## Ficha de una ranura para dibujar su botón.
func ranura(s: int) -> Dictionary:
	var t := p.efx.reloj
	var c := p.color_clase
	if s == 0:
		return {"vacio": false, "cd": 0.0, "tot": 1.0, "ok": true, "ic": "bas_" + p.id_clase, "c": c, "num": -1}
	if s <= 5:
		if s > hab.size() or hab[s - 1].is_empty():
			return {"vacio": true, "cd": 0.0, "tot": 1.0, "ok": false, "ic": "", "c": c, "num": -1}
		var h: Dictionary = hab[s - 1]
		var varias := int(h.cargas) > 1
		var cd := maxf(0.0, listo[s] - t)
		if varias and cargas[s] > 0:
			cd = 0.0
		var u := p.u_yo
		var mudo := u != null and u.estados.has("silenciado")
		return {"vacio": false, "cd": cd, "tot": total[s], "otra": clampf(1.0 - (listo[s] - t) / maxf(.1, total[s]), 0.0, 1.0) if varias and cargas[s] > 0 and cargas[s] < int(h.cargas) else -1.0, "ok": (recurso >= h.coste or _gratis()) and not mudo, "ic": h.id, "c": c, "num": cargas[s] if varias else -1}
	if s == 6:
		return {"vacio": false, "cd": maxf(0.0, esq_listo - t) if esquivas <= 0 else 0.0, "tot": esq_cd, "ok": true, "ic": "esquiva", "c": Color(.7, .85, 1), "num": esquivas if esquivas_max > 1 else -1}
	if p.sin_pociones:
		return {}
	return {"vacio": false, "cd": maxf(0.0, listo[7] - t), "tot": 12.0, "ok": pociones > 0, "ic": "pocion", "c": Color(1, .4, .4), "num": pociones}


func apuntado(s: int) -> String:
	return hab[s - 1].apunta if s >= 1 and s <= hab.size() and not hab[s - 1].is_empty() else "self"


func alcance(s: int) -> float:
	if s == 0:
		return _lista()[0].alc if not _lista().is_empty() else 2.6
	return hab[s - 1].alc if s >= 1 and s <= hab.size() and not hab[s - 1].is_empty() else 6.0


## Alcance real de una acción según sus golpes, proyectiles y desplazamientos.
static func alcance_de(d: Dictionary) -> float:
	var r := float(d.get("rng", 0.0))
	if r > 0.0:
		return r
	for s in d.get("steps", []):
		if s.get("o", "") == "aim":
			continue
		match s.get("k", ""):
			"hit":
				r = maxf(r, float(s.get("len", 0.0)) if s.get("sh", "circle") in ["line", "cross", "wall"] else float(s.get("r", 2.6)))
			"proj":
				r = maxf(r, float(s.get("rng", 12.0)))
			"beam":
				r = maxf(r, float(s.get("len", 10.0)))
			"dash":
				r = maxf(r, float(s.get("dist", 6.0)))
			"blink", "leap", "chain_dash":
				r = maxf(r, float(s.get("rng", 7.0)))
			"zone":
				r = maxf(r, float(s.get("r", 3.0)))
	return r if r > 0.0 else 8.0


# ───────────────────────── puntería ─────────────────────────
## Mejor enemigo a mano: cerca, en la dirección en la que se mira y, si puede ser, el mismo de antes.
func blanco(alc: float, hacia: Variant = null) -> Unidad:
	var yo := Vector2(p.ctl.x, p.ctl.y)
	var mira: float = p.ctl.dir
	if hacia is float:
		mira = hacia
	elif p.mando.mv != Vector2.ZERO:
		mira = p.mando.mv.angle()
	var mejor: Unidad = null
	var mk := 1e9
	for u: Unidad in p.unidades.values():
		if u.muerto or u.caido or u.oculto or u.ausente or not u.enemigo_de(p.equipo) or u.estados.has("sigilo") and u.tipo == Unidad.JUGADOR:
			continue
		var v := u.srv - yo
		var d := v.length() - u.radio
		if d > alc:
			continue
		var k := d + 2.2 * (1.0 - cos(angle_difference(v.angle(), mira)))
		if hacia is float:
			k += 5.0 * (1.0 - cos(angle_difference(v.angle(), mira)))
		if u == objetivo:
			k -= 1.5
		if u.jefe:
			k -= .6
		if u.estados.has("invulnerable"):
			k += 6.0
		if u.datos.get("sub", false):
			k += .5
		if k < mk and p.plano.ve(yo, u.srv):
			mk = k
			mejor = u
	return mejor


## Punto al que hay que tirar para acertar a un cuerpo en movimiento.
func _adelanta(u: Unidad, d: Dictionary, espera: float) -> Vector2:
	var vel := 0.0
	for s in d.get("steps", []):
		if s.get("k") == "proj" and float(s.get("home", 0)) <= 0.0:
			vel = float(s.get("spd", 18.0))
			break
	var v := u.velocidad()
	if vel <= 0.0 or v.length() < .4:
		return u.srv
	var dist := u.srv.distance_to(Vector2(p.ctl.x, p.ctl.y))
	return u.srv + v * minf(.8, dist / vel + espera)


## Dirección, distancia y blanco de una acción. Vacío si exige un enemigo y no lo hay.
func _punteria(f: Dictionary, s: int, dir: Variant, dist: float) -> Dictionary:
	var yo := Vector2(p.ctl.x, p.ctl.y)
	var ap: String = f.apunta if s > 0 else "dir"
	if ap == "self":
		return {"dir": p.ctl.dir if p.mando.mv == Vector2.ZERO else p.mando.mv.angle(), "dist": 0.0}
	var alc: float = f.alc
	if dir is float:
		if ap == "target":
			var b := blanco(alc + 1.5, dir)
			if b == null:
				return {}
			objetivo = b
			return {"dir": (b.srv - yo).angle(), "dist": yo.distance_to(b.srv), "u": b}
		return {"dir": dir, "dist": maxf(1.0, dist) if ap == "point" else alc}
	var u: Unidad = null
	if Config.v("apunta") or ap == "target":
		var busca := alc
		if s == 0:
			busca = alc + (1.7 if alc < 5.0 else 0.0)
		elif ap == "dir" and alc < 5.0:
			busca = alc + 2.0
		elif ap == "target":
			busca = alc + 1.5
		u = blanco(busca)
	if u:
		objetivo = u
		var q := _adelanta(u, f.d, (f.cast + f.tarde) * .7) if ap == "dir" else u.srv
		return {"dir": (q - yo).angle(), "dist": maxf(1.0, yo.distance_to(q)), "u": u}
	if ap == "target":
		return {}
	var a: float = p.mando.mv.angle() if p.mando.mv != Vector2.ZERO else p.ctl.dir
	return {"dir": a, "dist": minf(alc, 6.0) if ap == "point" else alc}


# ───────────────────────── un paso de control (50 ms) ─────────────────────────
func control() -> Dictionary:
	var u := p.u_yo
	if u == null or p.acabada:
		return {}
	var t := p.efx.reloj
	if not _cola.is_empty() and t > _cola.fin:
		_cola = {}
	if p.caido:
		if not _cola.is_empty() and _cola.s == 8:
			_cola = {}
			return {"slot": 8}
		return {}
	if p.ctl.st & (ControlHeroe.ATURDIDO | ControlHeroe.MIEDO | ControlHeroe.FUERA | ControlHeroe.QUIETO):
		return {}
	if not _cola.is_empty():
		var r := _prueba(_cola)
		if r.has("slot"):
			_cola = {}
			return r
		if r.has("fuera"):
			_cola = {}
	if not _ac.is_empty() and _ac.ch > 0.0 and t < _ac.fin:
		return _gira(t)
	if p.mando.ataca and p.ctl.bloqueo <= 0.0 and p.ctl.forz.is_empty() and va_a == null and not _persigue(t):
		return _basico(t)
	return {}


## Con la palanca empujada y el ataque pulsado, si el enemigo aún está fuera de alcance el golpe espera: dado al aire
## solo serviría para frenar la carrera. En cuanto entra en alcance, golpea.
func _persigue(t: float) -> bool:
	if p.mando.mv == Vector2.ZERO or p.mando.ataca_dir is float or not Config.v("apunta"):
		return false
	var l := _lista()
	if l.is_empty():
		return false
	var alc: float = l[(0 if t - _combo_fin > COMBO else _combo) % l.size()].alc
	return blanco(alc + .25) == null and blanco(alc + 8.0) != null


## Con el ataque pulsado y la palanca quieta, el héroe camina hasta el enemigo más cercano.
func acerca() -> Vector2:
	va_a = null
	if not p.mando.ataca or p.mando.mv != Vector2.ZERO or p.mando.ataca_dir is float or not Config.v("apunta") or p.ctl.bloqueo > 0.0:
		return Vector2.ZERO
	var l := _lista()
	if l.is_empty():
		return Vector2.ZERO
	var alc: float = l[0].alc
	var u := blanco(maxf(9.0, alc))
	if u == null:
		return Vector2.ZERO
	var v := u.srv - Vector2(p.ctl.x, p.ctl.y)
	if v.length() - u.radio <= alc - .3:
		return Vector2.ZERO
	va_a = u
	objetivo = u
	return v.normalized()


## Mientras se canaliza se sigue apuntando: el servidor gira al héroe poco a poco.
func _gira(_t: float) -> Dictionary:
	var a: float = p.ctl.dir
	if not p.mando.apunta.is_empty() and p.mando.apunta.vec.length() > .15:
		a = p.mando.apunta.vec.angle()
	elif p.mando.ataca_dir is float:
		a = p.mando.ataca_dir
	else:
		var b := blanco(_ac.alc + 1.0) if Config.v("apunta") else null
		if b:
			a = (b.srv - Vector2(p.ctl.x, p.ctl.y)).angle()
		elif p.mando.mv != Vector2.ZERO:
			a = p.mando.mv.angle()
	p.ctl.dir = rotate_toward(p.ctl.dir, a, 3.6 * ControlHeroe.DT)
	return {"dir": a, "dist": minf(12.0, _ac.alc)}


func _basico(t: float) -> Dictionary:
	var l := _lista()
	if l.is_empty():
		return {}
	if t - _combo_fin > COMBO:
		_combo = 0
	var f: Dictionary = l[_combo % l.size()]
	_combo += 1
	var q := _punteria(f, 0, p.mando.ataca_dir, f.alc)
	return _lanza(f, 0, q, t)


func _prueba(c: Dictionary) -> Dictionary:
	var t := p.efx.reloj
	var s: int = c.s
	match s:
		6:
			if p.ctl.st & ControlHeroe.RAIZ:
				queja("enraizado")
				return {"fuera": 1}
			if esquivas <= 0 or not p.ctl.forz.is_empty():
				return {}
			corta()
			_corte_t = t
			_combo = 0
			if esquivas == esquivas_max:
				esq_listo = t + esq_cd
			esquivas -= 1
			var a: float = p.ctl.dir
			if p.mando.mv != Vector2.ZERO:
				a = p.mando.mv.angle()
			elif c.dir is float:
				a = c.dir
			p.u_yo.rueda(a, p.efx)
			return {"slot": 6, "dir": a}
		7:
			if p.ctl.bloqueo > 0.0 and not _ac.is_empty():
				return {}
			return {"slot": 7}
		8:
			return {"slot": 8}
	if p.ctl.bloqueo > 0.0 or not p.ctl.forz.is_empty():
		return {}
	var f: Dictionary = hab[s - 1]
	var varias := int(f.cargas) > 1
	if varias:
		if cargas[s] <= 0:
			return {}
	elif listo[s] - t > .03:
		return {}
	if p.u_yo.estados.has("silenciado"):
		queja("silencio")
		return {"fuera": 1}
	if recurso < f.coste and not _gratis():
		queja("recurso")
		return {"fuera": 1}
	var q := _punteria(f, s, c.dir, c.dist)
	if q.is_empty():
		queja("objetivo")
		return {"fuera": 1}
	_antes[s] = [listo[s], cargas[s], t]
	if varias:
		cargas[s] -= 1
		if listo[s] < t:
			listo[s] = t + f.cd
			total[s] = f.cd
	else:
		listo[s] = t + f.cd
		total[s] = maxf(.1, f.cd)
	if f.coste > 0.0 and not _gratis():
		_gasto.append([(p.ctl.seq) & 0xffff, f.coste])
		recurso = maxf(0.0, recurso - f.coste)
	return _lanza(f, s, q, t)


## Calcula el bloqueo como el servidor, lo representa y devuelve el control que hay que enviar.
func _lanza(f: Dictionary, s: int, q: Dictionary, t: float) -> Dictionary:
	var spd := 1.0 if f.ch > 0.0 else (_vel_b if s == 0 else _vel_h)
	var cast: float = f.cast / spd
	var bloq: float = cast + f.rec / spd
	if f.ch > 0.0:
		bloq = cast + f.ch + .08
	elif f.tarde > 0.0:
		bloq = maxf(bloq, cast + f.tarde / spd + .08)
	if s == 0:
		_combo_fin = t + bloq
	var yo := Vector2(p.ctl.x, p.ctl.y)
	var aim := yo + Vector2.from_angle(q.dir) * minf(f.rng if f.rng > 0.0 else 12.0, q.dist)
	_hechas.append({"id": f.id, "t": t})
	if _hechas.size() > 8:
		_hechas.pop_front()
	_representa(f, s, q.dir, aim, spd, bloq, t)
	return {"slot": s, "dir": q.dir, "dist": q.dist, "bloqueo": bloq, "mvmul": f.mv, "mov": f.mov}


func _representa(f: Dictionary, s: int, dir: float, aim: Vector2, spd: float, bloq: float, t: float) -> void:
	if not _ac.is_empty():
		_ac.ok[0] = false
	var ok := [true]
	_ac = {"id": f.id, "s": s, "t": t, "fin": t + bloq, "ch": f.ch, "ok": ok, "alc": f.alc}
	var u := p.u_yo
	var cast: float = f.cast / spd
	p.representa(u, f.d, dir, aim, cast, bloq, spd, f.ch, s, ok)
	# proyectiles que salen de la mano sin esperar al servidor
	for x in f.d.get("steps", []):
		if x.get("k", "") != "proj" or x.has("o"):
			continue
		var at := float(x.get("at", 0.0)) if not x.get("at") is Array else float(x.at[0])
		var cada := float(x.get("every", 0.0))
		for r in mini(int(x.get("rep", 1)), 12):
			var cuando := cast + (at + cada * r) / spd
			if cuando < 2.6:
				p.efx.tras(cuando, func() -> void:
					if ok[0]:
						p.vue.fantasma(f.d, x, p.ctl.dir if f.ch > 0.0 or r > 0 else dir))
