class_name Mecanicas
extends Node3D
## Representa las mecánicas de los jefes: refugios, vínculos, muros móviles, runas, miradas, cristales…

const SEGURO := Color(.35, 1, .62)
const PELIGRO := Color(1, .22, .12)
## Texto breve que explica qué hacer (el servidor añade además su propio aviso).
const GUIA := {
	"safe": "Entra en una zona segura", "runes": "Ocupad las runas", "stack": "Juntaos para repartir el daño", "spread": "Separaos", "bomb": "¡Eres una bomba! Aléjate", "bomb_otro": "Aléjate del marcado",
	"tether": "Rompe el vínculo: aléjate", "link": "Matadlos a la vez y mantenedlos separados", "hide": "Escóndete tras un pilar", "gaze": "No mires al jefe", "interrupt": "¡Interrúmpelo a golpes!", "grab": "¡Libera a tu aliado!",
	"orbs": "Intercepta los orbes", "polarity": "Ve al polo de tu color", "prison": "Rompe los cristales", "chase": "Huye de la zona que te sigue", "dark": "No salgas de la luz", "drag": "Resiste la corriente", "wall": "Cruza por el hueco",
	"rotate": "Gira con el rayo", "bullets": "Esquiva los proyectiles", "mirror": "Encuentra al verdadero", "pillars": "Destruye los pilares", "adds": "Acaba con los refuerzos", "arena": "No salgas del círculo", "focus": "Repartíos el golpe", "multidash": "Esquiva las embestidas", "floor": "Mira el suelo",
}

var efx: Efectos
var unidades := {}         ## compartido con la partida
var yo := 0
var activas := {}          ## id → datos


func limpia() -> void:
	for i in activas.keys():
		_fuera(i)


func pon(a: Array) -> Dictionary:
	var m := {"id": int(a[0]), "k": a[1], "uid": int(a[2]), "t0": efx.reloj, "dur": float(a[3]), "el": int(a[4]), "pts": [], "ids": [], "prm": [], "sty": a[8] if a.size() > 8 and a[8] is String else "", "nodos": [], "hechos": {}, "muros": []}
	var p: Array = a[5] if a[5] is Array else []
	for i in range(0, p.size() - 1, 2):
		m.pts.append(Vector2(p[i], p[i + 1]))
	for x in (a[6] if a[6] is Array else []):
		m.ids.append(int(x))
	for x in (a[7] if a[7] is Array else []):
		m.prm.append(float(x))
	activas[m.id] = m
	_monta(m)
	return m


func _v3(p: Vector2, y := 0.0) -> Vector3:
	return Vector3(p.x, y, p.y)


func _circulo(m: Dictionary, p: Vector2, r: float, c: Color, modo: int, padre: Node3D = null) -> MeshInstance3D:
	var n := efx.zona(Efectos.CIRCULO, _v3(p) if padre == null else Vector3.ZERO, 0, r, 0, 0, c, modo, m.dur + .3, true, padre)
	m.nodos.append(n)
	return n


func _monta(m: Dictionary) -> void:
	var r: float = m.prm[0] if not m.prm.is_empty() else 3.0
	match m.k:
		"safe":
			for p in m.pts:
				_circulo(m, p, r, SEGURO, Efectos.REFUGIO)
				m.nodos.append(efx.cinta(_v3(p), _v3(p, 6), r * 1.4, Color(SEGURO, .45), 3, 0.0))
		"dark":
			for p in m.pts:
				_circulo(m, p, r, Color(1, .9, .6), Efectos.REFUGIO)
				m.nodos.append(efx.cinta(_v3(p), _v3(p, 7), r * 1.7, Color(1, .9, .6, .5), 3, 0.0))
		"runes":
			for p in m.pts:
				_circulo(m, p, r, Color(.55, .75, 1), Efectos.REFUGIO)
				m.nodos.append(efx.cinta(_v3(p), _v3(p, 5), r * 1.2, Color(.5, .7, 1, .5), 3, 0.0))
		"arena":
			if not m.pts.is_empty():
				var n := efx.zona(Efectos.ANILLO, _v3(m.pts[0]), 0, r + 9.0, r, 0, Color(PELIGRO, .9), Efectos.ZONA, 9999, true)
				m.nodos.append(n)
		"bomb", "spread":
			for i in m.ids:
				var u: Unidad = unidades.get(i)
				if u:
					_circulo(m, Vector2.ZERO, r, PELIGRO if m.k == "bomb" else Color(1, .6, .2), Efectos.AVISO, u)
		"stack", "focus":
			var q: Array = m.ids if not m.ids.is_empty() else [m.uid]
			for i in q:
				var u: Unidad = unidades.get(i)
				if u:
					_circulo(m, Vector2.ZERO, r, Color(.45, .8, 1), Efectos.AVISO, u)
		"chase":
			for p in m.pts:
				_circulo(m, p, r, PELIGRO, Efectos.ZONA)
		"polarity":
			for i in mini(2, m.pts.size()):
				var c := Color(1, .8, .3) if i == 0 else Color(.55, .5, 1)
				_circulo(m, m.pts[i], r, c, Efectos.REFUGIO)
				m.nodos.append(efx.cinta(_v3(m.pts[i]), _v3(m.pts[i], 6), r * 1.4, Color(c, .5), 3, 0.0))
		"hide":
			for p in m.pts:
				_circulo(m, p, r + .9, Color(SEGURO, .6), Efectos.PUNTERO)
		"link":
			m.nodos.append(efx.cinta(Vector3.ZERO, Vector3.RIGHT, .35, Color(1, .4, .5), 4))
		"tether":
			var pares := maxi(1, int(m.ids.size() / 2.0) if m.pts.is_empty() else m.ids.size())
			for i in pares:
				m.nodos.append(efx.cinta(Vector3.ZERO, Vector3.RIGHT, .30, Color(1, .45, .2), 4))
		"orbs":
			for p in m.pts:
				var b := efx.burbuja(_v3(p, 1.1), .45, Efectos.C1[m.el], 0.0, .55)
				m.nodos.append(b)
		"drag":
			if not m.pts.is_empty():
				var rr: float = m.prm[1] if m.prm.size() > 1 else 14.0
				var n := efx.chispas(_v3(m.pts[0], .3), 48, Color(.75, .8, 1, .8), 1.8, {"dib": 1, "modo": 2, "v": 1, "g": 0, "t": .10, "largo": 5.0, "r": minf(rr, 15.0), "bucle": true})
				m.nodos.append(n)
				if m.prm.size() > 2 and m.prm[2] > 0:
					_circulo(m, m.pts[0], m.prm[2], PELIGRO, Efectos.ZONA)
		"interrupt":
			var u: Unidad = unidades.get(m.uid)
			if u:
				m.nodos.append(efx.burbuja(Vector3(0, u.alto() * .5, 0), maxf(u.alto() * .62, u.radio + .6), Color(1, .5, .2, .8), 0.0, .02, u))
		"grab", "prison":
			for i in range(0, m.ids.size(), 2 if m.k == "prison" else 1):
				var u: Unidad = unidades.get(m.ids[i + 1] if m.k == "prison" and i + 1 < m.ids.size() else m.ids[i])
				if u:
					var c := Color(.6, .85, 1, .9)
					if m.sty in ["tentaculo", "soga"]:
						c = Color(.5, .75, .4, .9)
					m.nodos.append(efx.burbuja(Vector3(0, 1, 0), 1.35, c, 0.0, .06, u))
		"gaze":
			var u: Unidad = unidades.get(m.uid)
			if u:
				m.nodos.append(efx.cinta(u.position, u.position + Vector3(0, 9, 0), 3.0, Color(.8, .3, 1, .7), 3, 0.0))
				m.nodos.append(efx.chispas(u.centro(), 32, Color(.8, .35, 1), 1.0, {"dib": 4, "modo": 2, "v": 1, "g": 0, "t": .2, "r": u.radio + 3.0, "bucle": true}))
		"pillars":
			for i in m.ids:
				var u: Unidad = unidades.get(i)
				if u:
					m.nodos.append(efx.cinta(u.position, Vector3.UP, .35, Color(1, .8, .4), 4))


func cambia(a: Array) -> void:
	var m: Dictionary = activas.get(int(a[0]), {})
	if m.is_empty():
		return
	var b := a.slice(1)
	match m.k:
		"chase", "dark":
			for i in range(0, b.size() - 1, 2):
				@warning_ignore("integer_division")
				var j := i / 2
				if j < m.pts.size():
					m.pts[j] = Vector2(b[i], b[i + 1])
		"wall":
			if b[0] is String and b[0] == "n":
				# ángulo, hueco, retraso, velocidad, ancho del hueco, radio, centro
				var w := {"a": float(b[1]), "g": float(b[2]), "t0": efx.reloj + float(b[3]), "v": float(b[4]), "hueco": float(b[5]), "R": float(b[6]), "c": Vector2(b[7], b[8]), "n": []}
				for i in 2:
					w.n.append(efx.zona(Efectos.LINEA, _v3(w.c), w.a + PI / 2, 1, .7, 0, PELIGRO, Efectos.ZONA, 9999, true))
					w.n.append(efx.cinta(_v3(w.c, .9), _v3(w.c, .9) + Vector3.RIGHT, 2.4, Efectos.CA[m.el], 0))
				# línea de guía del hueco por el que hay que pasar
				var d := Vector2(cos(w.a), sin(w.a))
				var s := Vector2(-d.y, d.x)
				w.n.append(efx.zona(Efectos.LINEA, _v3(w.c + s * w.g), w.a, w.R, w.hueco / 2, 0, Color(SEGURO, .35), Efectos.PUNTERO, 9999, true))
				m.muros.append(w)
		"runes", "orbs", "tether":
			m.hechos[int(b[0])] = float(b[1])
			if m.k == "orbs" and int(b[0]) < m.nodos.size():
				var n: Node3D = m.nodos[int(b[0])]
				if is_instance_valid(n) and n.is_inside_tree():
					efx.chispas(n.position, 14, Efectos.C1[m.el] if b[1] == 1 else PELIGRO, .5, {"dib": 4, "v": 4, "g": 0, "t": .2})
					n.visible = false
		"grab", "interrupt":
			m.hechos[0] = float(b[0])


func quita(a: Array) -> void:
	var i := int(a[0])
	if activas.has(i):
		var m: Dictionary = activas[i]
		if int(a[1]) == 1 and m.k in ["interrupt", "runes", "orbs", "grab", "prison", "pillars", "link", "polarity"]:
			var u: Unidad = unidades.get(m.uid)
			if u:
				efx.chispas(u.centro(), 30, Color(1, .9, .5), .8, {"dib": 4, "v": 6, "g": 3, "t": .22})
		_fuera(i)


func _fuera(i: int) -> void:
	var m: Dictionary = activas[i]
	for n in m.nodos:
		efx.quita(n)
	for w in m.muros:
		for n in w.n:
			efx.quita(n)
	activas.erase(i)


## Progreso 0–1 del tiempo de una mecánica.
func avance(m: Dictionary) -> float:
	return clampf((efx.reloj - m.t0) / maxf(m.dur, .1), 0.0, 1.0)


func _process(d: float) -> void:
	for i in activas.keys():
		var m: Dictionary = activas[i]
		if efx.reloj > m.t0 + m.dur + 2.5 and m.dur > 0.0 and m.dur < 900.0:
			_fuera(i)
			continue
		match m.k:
			"chase", "dark":
				for j in m.pts.size():
					var paso := 1 if m.k == "chase" else 2
					if j * paso < m.nodos.size():
						var n: Node3D = m.nodos[j * paso]
						n.position = n.position.lerp(_v3(m.pts[j], n.position.y), 1.0 - exp(-d * 9.0))
						if paso == 2:
							var c: MeshInstance3D = m.nodos[j * 2 + 1]
							efx.estira(c, Vector3(n.position.x, 0, n.position.z), Vector3(n.position.x, 7, n.position.z))
			"link":
				if m.ids.size() >= 2:
					_une(m.nodos[0], m.ids[0], m.ids[1])
			"tether":
				for j in m.nodos.size():
					if m.hechos.has(j):
						m.nodos[j].visible = false
					elif m.pts.is_empty():
						if j * 2 + 1 < m.ids.size():
							_une(m.nodos[j], m.ids[j * 2], m.ids[j * 2 + 1])
					else:
						var u: Unidad = unidades.get(m.ids[j]) if j < m.ids.size() else null
						if u:
							efx.estira(m.nodos[j], u.centro(), _v3(m.pts[mini(j, m.pts.size() - 1)], .6))
			"pillars":
				var b: Unidad = unidades.get(m.uid)
				for j in m.nodos.size():
					var u: Unidad = unidades.get(m.ids[j])
					if u and b and not u.muerto:
						efx.estira(m.nodos[j], u.centro(), b.centro())
					else:
						m.nodos[j].visible = false
			"orbs":
				var b: Unidad = unidades.get(m.uid)
				if b:
					var v: float = m.prm[0] if not m.prm.is_empty() else 2.0
					for j in mini(m.nodos.size(), m.pts.size()):
						var p: Vector2 = m.pts[j].move_toward(Vector2(b.position.x, b.position.z), v * d)
						m.pts[j] = p
						m.nodos[j].position = _v3(p, 1.1 + sin(efx.reloj * 3.0 + j) * .15)
			"wall":
				for w in m.muros:
					_mueve_muro(w)


func _une(n: MeshInstance3D, a: int, b: int) -> void:
	var u: Unidad = unidades.get(a)
	var v: Unidad = unidades.get(b)
	n.visible = u != null and v != null and not u.muerto and not v.muerto
	if n.visible:
		efx.estira(n, u.centro(), v.centro())


func _mueve_muro(w: Dictionary) -> void:
	var t: float = efx.reloj - w.t0
	var s: float = -w.R + maxf(0.0, t) * w.v
	var d := Vector2(cos(w.a), sin(w.a))
	var l := Vector2(-d.y, d.x)
	var hay: bool = s < w.R
	var media := sqrt(maxf(0.0, w.R * w.R - s * s))
	var c: Vector2 = w.c + d * s
	var tramos := [[-media, w.g - w.hueco / 2], [w.g + w.hueco / 2, media]]
	for i in 2:
		var a: float = maxf(-media, tramos[i][0])
		var b: float = minf(media, tramos[i][1])
		var si: bool = hay and b - a > .1
		w.n[i * 2].visible = si
		w.n[i * 2 + 1].visible = si
		if si:
			var p := c + l * (a + b) / 2
			w.n[i * 2].transform = Transform3D(Basis(Vector3.UP, -(w.a + PI / 2)), _v3(p, .06))
			efx.retalla(w.n[i * 2], Efectos.LINEA, (b - a) / 2, .7)
			efx.estira(w.n[i * 2 + 1], _v3(c + l * a, .9), _v3(c + l * b, .9))
	w.n[4].visible = hay
