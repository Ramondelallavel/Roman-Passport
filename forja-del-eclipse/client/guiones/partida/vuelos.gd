class_name Vuelos
extends RefCounted
## Lo que está en el aire o en el suelo y no es un ser vivo: avisos de ataque, proyectiles, zonas, trampas y rayos.
## Lo hostil se muestra adelantado al momento en que llegarán los controles del jugador: así lo que se ve es lo que hay
## que esquivar.

var p: Partida
var avisos := {}                 ## id → nodos
var vuelos := {}                 ## id → proyectil
var zonas := {}
var trampas := {}
var rayos := {}
var _fant: Array = []            ## proyectiles propios adelantados: {n, id, t, p, a, v}


func _init(partida: Partida) -> void:
	p = partida


func limpia() -> void:
	for i in avisos.keys():
		_borra_aviso(i)
	for i in vuelos.keys():
		_suelta(vuelos[i].n)
	vuelos.clear()
	for i in zonas.keys():
		fin_zona(i, true)
	for i in trampas.keys():
		_quita_trampa(i)
	for i in rayos.keys():
		fin_rayo(i)
	olvida_fantasmas()


func _suelta(n: Node3D) -> void:
	if is_instance_valid(n):
		p.efx.suelta_hijos(n)
		n.queue_free()


func _v3(q: Vector2, y := 0.0) -> Vector3:
	return Vector3(q.x, p.altura(q.x, q.y) + y, q.y)


func hostil(equipo: int) -> bool:
	return equipo != p.equipo


# ───────────────────────── avisos de ataque ─────────────────────────
## t: id, forma, x, y, dir, r, r2, ángulo, largo, ancho, n, completa, dura, elemento, equipo, unidad
func aviso(a: Array, viejo := false) -> void:
	var id := int(a[0])
	_borra_aviso(id)
	var mal := hostil(int(a[14]))
	var dur := maxf(.1, float(a[12]) - (Red.latencia if mal else 0.0))
	var q := _v3(Vector2(a[2], a[3]))
	var sh := int(a[1])
	avisos[id] = {"n": p.efx.aviso(sh, q, a[4], a[5], a[6], a[7], a[8], a[9], int(a[10]), int(a[11]) == 1, dur, int(a[13]), mal), "fin": p.efx.reloj + dur, "a": a}
	if viejo:
		return
	if sh == 0:
		var u: Unidad = p.unidades.get(int(a[15]))
		if u == null or u.srv.distance_to(Vector2(a[2], a[3])) > maxf(2.4, float(a[5]) * .7):
			p.efx.presagio(int(a[13]), q, a[5], dur)
	if mal and dur > .5 and Vector2(a[2], a[3]).distance_to(p.pos_heroe()) < float(a[5]) + float(a[8]) + 1.0:
		Sonido.toca("alerta", .35, 1.0, .5)


func _borra_aviso(id: int) -> void:
	var v: Dictionary = avisos.get(id, {})
	if not v.is_empty() and p.efx.reloj < v.fin:  # después sus nodos ya se han reciclado
		for n in v.n:
			p.efx.apaga(n, .02)
	avisos.erase(id)


func quita_aviso(id: int) -> void:
	_borra_aviso(id)


# ───────────────────────── proyectiles ─────────────────────────
## Proyectil propio que sale ya; cuando el servidor lo confirme se enlaza con el de verdad.
func fantasma(d: Dictionary, x: Dictionary, dir: float) -> void:
	var u := p.u_yo
	if u == null:
		return
	var n := maxi(1, int(x.get("n", 1)))
	var ab := deg_to_rad(float(x.get("ang", 0.0)))
	if n > 1 and ab == 0.0:
		ab = .16 * (n - 1)
	for i in mini(n, 16):
		var a := dir
		if n > 1:
			a += i * TAU / n if float(x.get("ang", 0)) >= 360.0 else (float(i) / (n - 1) - .5) * ab
		var el := Datos.ELEM.find(x.get("el", "fis"))
		var w := float(x.get("w", .4))
		var nodo := p.efx.proyectil(d, maxi(0, el), w, true, p.elem_arma)
		var o := Vector2(p.ctl.x, p.ctl.y) + Vector2.from_angle(a) * .4
		_fant.append({"n": nodo, "id": d.id, "t": p.efx.reloj, "p": o, "a": a, "v": float(x.get("spd", 18.0)), "h": _mano(u)})
		_coloca(nodo, o, a, _mano(u), 0.0)


func _mano(u: Unidad) -> float:
	return clampf(u.alto() * .62, .7, 3.4)


func olvida_fantasmas() -> void:
	for f in _fant:
		_suelta(f.n)
	_fant.clear()


func _coloca(n: Node3D, q: Vector2, a: float, h: float, d: float) -> void:
	n.position = Vector3(q.x, p.altura(q.x, q.y) + h, q.y)
	n.rotation.y = -a
	var g: float = n.get_meta("giro", 0.0)
	if g != 0.0:
		n.rotation.z -= g * d
	var gy: float = n.get_meta("gira_y", 0.0)
	if gy != 0.0:
		n.rotation.y = fmod(p.efx.reloj * gy, TAU)


## p: id, unidad, acción, x, y, ángulo, velocidad, alcance, ancho, elemento, blanco, persigue, vuelve
func proyectil(a: Array, viejo := false) -> void:
	var id := int(a[0])
	var uid := int(a[1])
	var u: Unidad = p.unidades.get(uid)
	var mal := u != null and u.enemigo_de(p.equipo)
	if u == null:
		mal = true
	var d: Dictionary = Datos.acciones.get(a[2], {})
	var o := Vector2(a[3], a[4])
	var m := {"p": o, "a": float(a[5]), "v": float(a[6]), "queda": float(a[7]), "w": float(a[8]), "el": int(a[9]), "tid": int(a[10]), "home": float(a[11]), "ret": int(a[12]) == 1, "uid": uid, "mal": mal, "vuelta": false, "off": Vector2.ZERO, "h": 1.2, "t": p.efx.reloj, "n": null, "roza": -1.0}
	if u:
		m.h = _mano(u)
	if uid == p.yo and not _fant.is_empty():
		for i in _fant.size():
			var f: Dictionary = _fant[i]
			if f.id == a[2] and absf(angle_difference(f.a, m.a)) < .7:
				m.n = f.n
				m.off = f.p - o
				_fant.remove_at(i)
				break
	if m.n == null:
		if viejo:
			return
		m.n = p.efx.proyectil(d, m.el, m.w, not mal, p.elem_arma if uid == p.yo else -1)
		if u:
			var q := Vector2(u.position.x, u.position.z)
			if q.distance_to(o) < 3.0:
				m.off = q - o
	vuelos[id] = m
	if mal:
		_mueve(m, Red.latencia)
	_coloca(m.n, m.p + m.off, m.a, m.h, 0.0)


func _mueve(m: Dictionary, d: float) -> void:
	if m.vuelta:
		var u: Unidad = p.unidades.get(m.uid)
		if u:
			var q: Vector2 = Vector2(u.position.x, u.position.z) - m.p
			m.a = q.angle()
		m.p += Vector2.from_angle(m.a) * m.v * 1.15 * d
		return
	if m.home > 0.0 and m.tid != 0:
		var u: Unidad = p.unidades.get(m.tid)
		if u and not u.muerto:
			var q := (p.pos_heroe() if u == p.u_yo else u.srv) - (m.p as Vector2)
			m.a = rotate_toward(m.a, q.angle(), m.home * d)
	m.p += Vector2.from_angle(m.a) * m.v * d
	m.queda -= m.v * d


## P: id, x, y, radio, acierta
func acaba(a: Array) -> void:
	var id := int(a[0])
	var m: Dictionary = vuelos.get(id, {})
	if m.is_empty():
		return
	vuelos.erase(id)
	var q := Vector2(a[1], a[2])
	var alto: float = clampf(m.h, .5, 1.6)
	if m.n != null and is_instance_valid(m.n):
		p.efx.rompe(m.n, _v3(q, alto if float(a[3]) < 1.2 else 0.0), m.el, float(a[3]), int(a[4]) == 1)
	if float(a[3]) > 1.2:
		Sonido.en("ex_" + Datos.ELEM[m.el], _v3(q), .8)


func vuelve(a: Array) -> void:
	var m: Dictionary = vuelos.get(int(a[0]), {})
	if not m.is_empty():
		m.vuelta = true
		m.off = m.p + m.off - Vector2(a[1], a[2])
		m.p = Vector2(a[1], a[2])
		m.queda = 60.0


# ───────────────────────── zonas ─────────────────────────
## z: id, x, y, dir, forma, r, largo, ancho, dura, elemento, equipo, sigue, velocidad, acción, tipo (1 cura · 2 daña · 4 frena)
func zona(a: Array) -> void:
	var id := int(a[0])
	fin_zona(id, true)
	var o := Vector2(a[1], a[2])
	var sh := int(a[4])
	var r := float(a[5])
	var dur := float(a[8])
	var el := int(a[9])
	var mal := hostil(int(a[10]))
	var tipo := int(a[14]) if a.size() > 14 else 2
	var ac := String(a[13])
	var c: Color = Efectos.CA[el] if mal else Color(Efectos.C1[el], .42)
	if tipo == 1 and not mal:
		c = Color(.45, 1, .55, .45)
	var z := {"p": o, "v": Vector2.from_angle(a[3]) * float(a[12]), "sig": int(a[11]), "nodos": [], "t": p.efx.reloj, "fin": p.efx.reloj + dur, "r": r, "raiz": Node3D.new(), "sh": sh, "a": a}
	p.capa.add_child(z.raiz)
	z.raiz.position = _v3(o)
	var modo := Efectos.ZONA if mal or tipo & 2 else Efectos.REFUGIO
	if sh in [2, 4, 5]:
		for l in Efectos.lineas(sh, Vector3.ZERO, a[3], 0.0, a[6], a[7], 1, false):
			z.nodos.append(p.efx.zona(Efectos.LINEA, l[0], l[1], l[2], l[3], 0, c, modo, dur, true, z.raiz))
			z.largo = l
	elif r > 0.0:
		z.nodos.append(p.efx.zona(Efectos.CIRCULO, Vector3.ZERO, 0, r, 0, 0, c, modo, dur, true, z.raiz))
	_adorna(z, ac, el, r, dur, a)
	zonas[id] = z


func _chispa(z: Dictionary, n: int, c: Color, dur: float, o: Dictionary, y := .1) -> void:
	o.bucle = true
	z.nodos.append(p.efx.chispas(Vector3(0, y, 0), n, c, dur, o, z.raiz))


## Adorno propio de cada zona según la habilidad que la crea; las de los enemigos, según su elemento.
func _adorna(z: Dictionary, ac: String, el: int, r: float, dur: float, a: Array) -> void:
	var c: Color = Efectos.C1[el]
	var c2: Color = Efectos.C2[el]
	match ac:
		"cab_estandarte":
			z.nodos.append(p.efx.solido("estandarte", Transform3D(Basis(Vector3.UP, PI / 4), Vector3.ZERO), Color.WHITE, 0.0, z.raiz))
			_chispa(z, 16, Color(1, .85, .5), 2.0, {"dib": 4, "modo": 1, "v": 1.0, "g": 0, "t": .12, "r": r * .8})
		"cab_bastion":
			z.nodos.append(p.efx.burbuja(Vector3.ZERO, r, Color(1, .86, .5, .75), 0.0, .02, z.raiz))
		"ase_humo":
			_chispa(z, 32, Color(.24, .24, .30, .85), 2.4, {"dib": 3, "modo": 5, "v": .7, "g": .5, "t": 1.7, "r": r * .7, "humo": .9, "c2": Color(.13, .13, .17)}, .5)
		"mag_muro":
			var l: Array = z.get("largo", [])
			if l.size() > 1:
				var d := Vector3(cos(l[1]), 0, sin(l[1]))
				var n := 5
				for i in n:
					var q: Vector3 = d * l[2] * ((i + .5) / n * 2.0 - 1.0)
					z.nodos.append(p.efx.chispas(q + Vector3(0, .1, 0), 16, c, .75, {"dib": 0, "modo": 1, "v": 3.4, "g": 0, "t": .75, "r": .7, "bucle": true, "c2": c2}, z.raiz))
		"mag_ventisca", "caz_lluvia":
			var hielo := ac == "mag_ventisca"
			_chispa(z, 48, Color(.85, .95, 1) if hielo else Color(1, .92, .75), .55 if not hielo else .8, {"dib": 2 if hielo else 1, "modo": 3, "v": 9.0 if hielo else 15.0, "g": 0, "t": .13 if hielo else .06, "largo": 1.5 if hielo else 7.0, "r": r * .9, "humo": .4 if hielo else 0.0, "c2": Color(.5, .75, 1) if hielo else Color(.8, .55, .3)}, .1)
			if hielo:
				_chispa(z, 16, Color(.75, .88, 1, .5), 1.4, {"dib": 3, "modo": 5, "v": 1.5, "g": .6, "t": 1.3, "r": r * .7, "humo": .3}, .3)
		"mag_singularidad", "for_gravedad":
			pass  # la habilidad ya dibuja el remolino
		"caz_salto":
			p.efx.brota("espina", _reparte(z.p, r * .8, 12, .38), Color(.75, .75, .8), dur, .4)
		"pal_consagrar", "pal_alas":
			_chispa(z, 24, Color(1, .95, .7), 1.6, {"dib": 4, "modo": 1, "v": 1.6, "g": 0, "t": .14, "r": r * .85, "c2": c2})
		"nig_decadencia":
			_chispa(z, 32, Color(.35, .75, .5, .7), 1.7, {"dib": 3, "modo": 5, "v": .6, "g": .6, "t": 1.2, "r": r * .7, "humo": .5, "c2": Color(.10, .05, .18)}, .3)
			_chispa(z, 12, Color(.55, 1, .75), 1.5, {"dib": 0, "modo": 1, "v": 1.6, "g": 0, "t": .25, "r": r * .7, "c2": Color(.1, .4, .3)})
		"dru_huracan":
			_chispa(z, 48, Color(.8, .92, .95, .7), .9, {"dib": 3, "modo": 5, "v": 9, "g": 6.0, "t": 1.0, "r": r * .45, "humo": .4, "c2": Color(.45, .6, .65)}, .2)
			_chispa(z, 24, Color(.6, .85, .35), .8, {"dib": 5, "modo": 5, "v": 11, "g": 5.0, "t": .15, "r": r * .6, "humo": .9, "c2": Color(.4, .6, .2)}, .2)
			_chispa(z, 8, Efectos.C1[Efectos.RAY], .3, {"dib": 1, "modo": 0, "v": 6, "g": 0, "t": .05, "largo": 5, "r": r * .4, "c2": Efectos.C2[Efectos.RAY]}, 1.4)
		"dru_avatar", "dru_colera":
			_chispa(z, 24, Color(.6, .9, .35), 1.6, {"dib": 5, "modo": 5, "v": 2.5, "g": 1.2, "t": .15, "r": r * .75, "humo": .9, "c2": Color(.35, .5, .15)})
		"for_forja_viva":
			_chispa(z, 32, c, .9, {"dib": 0, "modo": 1, "v": 1.8, "g": 0, "t": .55, "r": r * .85, "c2": c2})
		"seg_corona", "seg_totalidad":
			_chispa(z, 24, c, 1.0, {"dib": 0, "modo": 5, "v": 7, "g": .6, "t": .28, "r": r * .8, "c2": c2}, .5)
		_:
			match el:
				Efectos.FUE:
					_chispa(z, clampi(int(r * 6), 8, 32), c, .9, {"dib": 0, "modo": 1, "v": 1.6, "g": 0, "t": .5, "r": r * .8, "c2": c2})
				Efectos.NAT:
					_chispa(z, clampi(int(r * 5), 8, 24), Color(.55, .85, .25, .7), 1.6, {"dib": 3, "modo": 1, "v": .6, "g": 0, "t": .7, "r": r * .75, "humo": .5, "c2": Color(.2, .34, .08)})
				Efectos.HIE:
					_chispa(z, clampi(int(r * 5), 8, 24), Color(.75, .92, 1, .5), 1.6, {"dib": 3, "modo": 1, "v": .5, "g": 0, "t": .7, "r": r * .8, "humo": .3})
				Efectos.SOM:
					_chispa(z, clampi(int(r * 5), 8, 24), c, 1.2, {"dib": 0, "modo": 1, "v": 1.2, "g": 0, "t": .28, "r": r * .8, "c2": c2})
				Efectos.RAY:
					_chispa(z, 12, c, .35, {"dib": 1, "modo": 1, "v": 3.0, "g": 0, "t": .05, "largo": 5, "r": r * .8, "c2": c2})
				Efectos.LUZ:
					_chispa(z, 16, c, 1.4, {"dib": 4, "modo": 1, "v": 1.4, "g": 0, "t": .14, "r": r * .8, "c2": c2})


func _reparte(o: Vector2, r: float, n: int, e: float) -> Array:
	var l := []
	for i in n:
		var q := o + Vector2.from_angle(randf() * TAU) * sqrt(randf()) * r
		l.append([_v3(q), e * randf_range(.7, 1.3), randf() * .15])
	return l


func fin_zona(id: int, ya := false) -> void:
	var z: Dictionary = zonas.get(id, {})
	if z.is_empty():
		return
	zonas.erase(id)
	if not ya and z.fin - p.efx.reloj > .3:
		p.efx.humo(z.raiz.position, minf(z.r, 2.5), Color(.6, .6, .65, .4), 8, .5)
	_suelta(z.raiz)


# ───────────────────────── trampas ─────────────────────────
## tr: id, x, y, r, dura, equipo, unidad, acción
func trampa(a: Array) -> void:
	var id := int(a[0])
	_quita_trampa(id)
	var o := _v3(Vector2(a[1], a[2]))
	var malla: String = {"ase_trampa": "espina", "caz_trampa": "cepo", "for_runa": "runa"}.get(a[7], "runa")
	var c: Color = {"ase_trampa": Color(.7, .9, .3), "caz_trampa": Color(1, .85, .6), "for_runa": Color(1, .6, .2)}.get(a[7], Color(1, .4, .3))
	var mal := hostil(int(a[5]))
	if mal:
		c = Color(1, .3, .2)
	var l := [p.efx.zona(Efectos.CIRCULO, o, 0, a[3], 0, 0, Color(c, .55), Efectos.PUNTERO, a[4], true)]
	l.append(p.efx.solido(malla, Transform3D(Basis(Vector3.UP, randf() * TAU), o + Vector3(0, .02, 0)), Color.WHITE if malla != "runa" else c))
	trampas[id] = {"l": l, "p": o, "c": c, "fin": p.efx.reloj + float(a[4]) + .3}


func _quita_trampa(id: int) -> void:
	if trampas.has(id):
		for n in trampas[id].l:
			p.efx.quita(n)
		trampas.erase(id)


func salta_trampa(a: Array) -> void:
	var id := int(a[0])
	if trampas.has(id) and int(a[1]) == 1:
		p.efx.chispas(trampas[id].p + Vector3(0, .3, 0), 20, trampas[id].c, .5, {"dib": 1, "v": 7, "g": 8, "t": .06, "largo": 3})
		Sonido.en("cepo", trampas[id].p, .8)
	_quita_trampa(id)


# ───────────────────────── rayos sostenidos ─────────────────────────
## b: id, unidad, ángulo, largo, ancho, dura, elemento, giro (°/s; cambia con cada «bd», porque casi todos persiguen a alguien)
func rayo(a: Array) -> void:
	var id := int(a[0])
	fin_rayo(id)
	var u: Unidad = p.unidades.get(int(a[1]))
	var mal := u == null or u.enemigo_de(p.equipo)
	var el := int(a[6])
	var c: Color = Efectos.CA[el].lerp(Efectos.C1[el], .35) if mal else Efectos.C1[el]
	var b := {"uid": int(a[1]), "a": float(a[2]), "obj": float(a[2]), "l": float(a[3]), "w": float(a[4]), "fin": p.efx.reloj + float(a[5]) + .25, "giro": deg_to_rad(float(a[7])), "mal": mal, "el": el, "c": c, "n": []}
	b.n.append(p.efx.cinta(Vector3.ZERO, Vector3.RIGHT, b.w * 2.1, c, 0))
	b.n.append(p.efx.zona(Efectos.LINEA, Vector3.ZERO, 0, 1, b.w / 2, 0, Color(c, .8 if mal else .4), Efectos.ZONA, 999, true))
	b.n.append(p.efx.chispas(Vector3.ZERO, 16, c, .3, {"dib": 1, "v": 5, "g": 4, "t": .06, "largo": 3, "r": .3, "bucle": true, "c2": Efectos.C2[el]}))
	rayos[id] = b
	_pinta_rayo(b, 0.0)


func gira_rayo(a: Array) -> void:
	var b: Dictionary = rayos.get(int(a[0]), {})
	if not b.is_empty():
		b.giro = deg_to_rad(float(a[3]))
		b.obj = float(a[1]) + (b.giro * Red.latencia if b.mal else 0.0)
		b.l = float(a[2])


func fin_rayo(id: int) -> void:
	if rayos.has(id):
		for n in rayos[id].n:
			p.efx.quita(n)
		rayos.erase(id)


func _pinta_rayo(b: Dictionary, d: float) -> void:
	var u: Unidad = p.unidades.get(b.uid)
	if u == null:
		return
	if b.uid == p.yo:
		b.a = p.ctl.dir
	else:
		b.obj += b.giro * d
		b.a = lerp_angle(b.a, b.obj, 1.0 - exp(-d * 16.0)) if d > 0.0 else b.obj
	var o := Vector2(u.position.x, u.position.z)
	var v := Vector2.from_angle(b.a)
	var h := _mano(u)
	var ini := Vector3(o.x, u.position.y + h, o.y) + Vector3(v.x, 0, v.y) * minf(u.radio, 1.6) * .8
	var fin := Vector3(o.x + v.x * b.l, p.altura(o.x, o.y) + minf(h, 1.2), o.y + v.y * b.l)
	p.efx.estira(b.n[0], ini, fin)
	var m: Vector2 = o + v * b.l / 2
	b.n[1].transform = Transform3D(Basis(Vector3.UP, -b.a), Vector3(m.x, .06 + p.altura(m.x, m.y), m.y))
	p.efx.retalla(b.n[1], Efectos.LINEA, b.l / 2, b.w / 2)
	b.n[2].position = fin


# ───────────────────────── cada fotograma ─────────────────────────
func avanza(d: float) -> void:
	var t := p.efx.reloj
	var i := 0
	while i < _fant.size():
		var f: Dictionary = _fant[i]
		f.p += Vector2.from_angle(f.a) * f.v * d * .8  # algo más lento: así el de verdad lo alcanza sin tirones
		if t - f.t > .45 + Red.latencia * 1.5 or p.plano.opaca(int(f.p.x), int(f.p.y)):
			_suelta(f.n)
			_fant.remove_at(i)
			continue
		_coloca(f.n, f.p, f.a, f.h, d)
		i += 1
	for id in vuelos.keys():
		var m: Dictionary = vuelos[id]
		_mueve(m, d)
		m.off *= exp(-d * 7.0)
		m.h = lerpf(m.h, 1.0, 1.0 - exp(-d * 3.5))
		var q: Vector2 = m.p + m.off
		if m.queda < -m.v * (.25 + Red.latencia) or not is_instance_valid(m.n):
			_suelta(m.n)
			vuelos.erase(id)
			continue
		if m.mal and m.roza < 0.0 and p.u_yo and not p.caido and p.pos_heroe().distance_to(q) < m.w + .42 and p.ctl.forz.is_empty():
			m.roza = t
			m.n.visible = false
			p.efx.chispas(m.n.position, 8, Efectos.C1[m.el], .25, {"dib": 1, "v": 5, "g": 4, "t": .05, "largo": 2.5})
		elif m.roza > 0.0 and t - m.roza > .2 + Red.latencia:
			m.n.visible = true
		_coloca(m.n, q, m.a, m.h, d)
	for id in zonas.keys():
		var z: Dictionary = zonas[id]
		if t > z.fin + .4:
			fin_zona(id)
			continue
		if z.sig != 0:
			var u: Unidad = p.unidades.get(z.sig)
			if u:
				z.raiz.position = Vector3(u.position.x, p.altura(u.position.x, u.position.z), u.position.z)
		elif z.v != Vector2.ZERO:
			p.plano.mueve(z.p.x, z.p.y, z.v.x * d, z.v.y * d, .5)
			z.p = Vector2(p.plano._x, p.plano._y)
			z.raiz.position = _v3(z.p)
	for id in trampas.keys():
		if t > trampas[id].fin:
			_quita_trampa(id)
	for id in rayos.keys():
		if t > rayos[id].fin or not p.unidades.has(rayos[id].uid):
			fin_rayo(id)
		else:
			_pinta_rayo(rayos[id], d)
	for id in avisos.keys():
		if t >= avisos[id].fin:
			avisos.erase(id)
