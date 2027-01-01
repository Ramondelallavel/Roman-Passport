class_name Plano
extends RefCounted
## Rejilla de colisión. Réplica exacta de la del servidor (internal/mapa) para predecir el movimiento propio.

enum { SUELO, BLOQUE, LIQUIDO, CAMINO, SUELO2, VACIO, BAJO, PUENTE, ALTO }

var W := 0
var H := 0
var c := PackedByteArray()
var dyn := PackedByteArray()
var puertas: Array = []


func _init(m: Dictionary, celdas: PackedByteArray) -> void:
	W = int(m.w)
	H = int(m.h)
	c = celdas
	dyn.resize(W * H)
	var p: Variant = m.get("puertas")
	if p is Array:
		puertas = p
		for i in puertas.size():
			puerta(i, puertas[i].get("c", false))


func puerta(i: int, cerrada: bool) -> void:
	if i < 0 or i >= puertas.size():
		return
	var d: Dictionary = puertas[i]
	d.c = cerrada
	for y in range(int(d.y), int(d.y) + int(d.h)):
		for x in range(int(d.x), int(d.x) + int(d.w)):
			if x >= 0 and y >= 0 and x < W and y < H:
				dyn[y * W + x] = 1 if cerrada else 0


func celda(x: int, y: int) -> int:
	return BLOQUE if x < 0 or y < 0 or x >= W or y >= H else c[y * W + x]


func bloq(x: int, y: int) -> bool:
	if x < 0 or y < 0 or x >= W or y >= H:
		return true
	var i := y * W + x
	if dyn[i] != 0:
		return true
	var v := c[i]
	return v == BLOQUE or v == LIQUIDO or v == VACIO or v == BAJO


## Casillas a las que se puede ir andando desde un punto (1 = sí), con las puertas como están ahora.
func alcanza(p: Vector2) -> PackedByteArray:
	var r := PackedByteArray()
	r.resize(W * H)
	var x0 := clampi(floori(p.x), 1, W - 2)
	var y0 := clampi(floori(p.y), 1, H - 2)
	var cola := PackedInt32Array([y0 * W + x0])
	r[cola[0]] = 1
	var i := 0
	while i < cola.size():
		var q := cola[i]
		i += 1
		for s: int in [1, -1, W, -W]:
			var k := q + s
			if k >= 0 and k < r.size() and r[k] == 0 and not bloq(k % W, k / W):
				r[k] = 1
				cola.append(k)
	return r


func opaca(x: int, y: int) -> bool:
	if x < 0 or y < 0 or x >= W or y >= H:
		return true
	var i := y * W + x
	return c[i] == BLOQUE or dyn[i] == 1


# Coma flotante de 64 bits (como el servidor): por eso las posiciones viajan en pares de float y no en Vector2.
var _x := 0.0
var _y := 0.0


func _libre(px: float, py: float, r: float) -> bool:
	for y in range(floori(py - r), floori(py + r) + 1):
		for x in range(floori(px - r), floori(px + r) + 1):
			if bloq(x, y):
				var dx := px - clampf(px, x, x + 1.0)
				var dy := py - clampf(py, y, y + 1.0)
				if dx * dx + dy * dy < r * r:
					return false
	return true


func libre(p: Vector2, r: float) -> bool:
	return _libre(p.x, p.y, r)


func _resuelve(px: float, py: float, r: float) -> void:
	for it in 3:
		var movido := false
		var x0 := floori(px - r)
		var x1 := floori(px + r)
		var y0 := floori(py - r)
		var y1 := floori(py + r)
		for y in range(y0, y1 + 1):
			for x in range(x0, x1 + 1):
				if not bloq(x, y):
					continue
				var fx := float(x)
				var fy := float(y)
				var dx := px - clampf(px, fx, fx + 1.0)
				var dy := py - clampf(py, fy, fy + 1.0)
				var d2 := dx * dx + dy * dy
				if d2 >= r * r:
					continue
				if d2 > 1e-12:
					var d := sqrt(d2)
					var k := (r - d) / d
					px += dx * k
					py += dy * k
				else:
					var l := px - fx
					var rr := fx + 1.0 - px
					var u := py - fy
					var dn := fy + 1.0 - py
					var mn := minf(minf(l, rr), minf(u, dn))
					if mn == l:
						px = fx - r
					elif mn == rr:
						px = fx + 1.0 + r
					elif mn == u:
						py = fy - r
					else:
						py = fy + 1.0 + r
				movido = true
		if not movido:
			break
	_x = px
	_y = py


## Desplaza un círculo con deslizamiento por las paredes. El resultado queda en _x, _y.
func mueve(px: float, py: float, dx: float, dy: float, r: float) -> void:
	var n := ceili(sqrt(dx * dx + dy * dy) / .4)
	_x = px
	_y = py
	if n < 1:
		return
	var sx := dx / n
	var sy := dy / n
	for i in n:
		var ax := _x
		var ay := _y
		_resuelve(ax + sx, ay + sy, r)
		if not _libre(_x, _y, r * .9):
			_x = ax
			_y = ay
			return


## Avanza en línea recta hasta chocar.
func barrido(p: Vector2, ang: float, dist: float, r: float) -> Vector2:
	var px := float(p.x)
	var py := float(p.y)
	var sx := cos(ang) * .25
	var sy := sin(ang) * .25
	var d := 0.0
	while d < dist:
		if not _libre(px + sx, py + sy, r):
			break
		px += sx
		py += sy
		d += .25
	return Vector2(px, py)


func ve(a: Vector2, b: Vector2) -> bool:
	var d := b - a
	var n := ceili(d.length() / .5)
	for i in range(1, n):
		var p := a + d * (float(i) / n)
		if opaca(floori(p.x), floori(p.y)):
			return false
	return true
