class_name ControlHeroe
extends RefCounted
## Predicción del héroe propio: ejecuta los controles al instante con las mismas reglas que el servidor
## y corrige cuando llega la instantánea autoritativa.

const DT := .05
const RADIO := .42
const ESQUIVA_D := 4.4
const ESQUIVA_T := .28
enum { MUEVE = 1, BLOQ = 2, RAIZ = 4, ATURDIDO = 8, MIEDO = 16, FORZADO = 32, QUIETO = 64, FUERA = 128 }

var plano: Plano
var x := 0.0
var y := 0.0
var px := 0.0              ## posición del paso anterior (para interpolar)
var py := 0.0
var dir := 0.0
var mueve := false
var vel := 5.0
var st := 0
var mvmul := 1.0
var bloqueo := 0.0         ## segundos de bloqueo que quedan
var arr := Vector2.ZERO
var seq := 0
var esquiva_mas := 0.0     ## % de distancia de esquiva
var forz := {}             ## {ax, ay, bx, by, dur, t, tipo}
var error := Vector2.ZERO  ## diferencia visual que se va absorbiendo

var _pend: Array = []      ## controles enviados sin confirmar: [seq, mx, my, slot, dir, dist, bloqueo, mvmul, desplazamiento]
var _acum := 0.0
var _servidor := false


func coloca(p: Vector2) -> void:
	x = p.x
	y = p.y
	px = x
	py = y
	error = Vector2.ZERO
	forz = {}
	_pend.clear()


func pos() -> Vector2:
	var k := clampf(_acum / DT, 0.0, 1.0)
	return Vector2(lerpf(px, x, k), lerpf(py, y, k)) + error


## Avanza el reloj; devuelve los controles nuevos que hay que enviar (uno por cada 50 ms).
func avanza(d: float, mv: Vector2, pide: Callable) -> Array:
	error = error * exp(-d * 11.0)
	if error.length_squared() < 1e-5:
		error = Vector2.ZERO
	_acum += d
	var fuera := []
	var n := 0
	while _acum >= DT and n < 4:
		_acum -= DT
		n += 1
		seq = (seq + 1) & 0xffff
		var q: Dictionary = pide.call()
		var i := [seq, roundf(clampf(mv.x, -1, 1) * 127) / 127.0, roundf(clampf(mv.y, -1, 1) * 127) / 127.0, int(q.get("slot", 255)), float(q.get("dir", dir)), float(q.get("dist", 0.0)), float(q.get("bloqueo", 0.0)), float(q.get("mvmul", 1.0)), q.get("mov")]
		px = x
		py = y
		_paso(i)
		_pend.append(i)
		fuera.append(i)
	if _acum > .2:
		_acum = 0.0
	if _pend.size() > 60:
		_pend = _pend.slice(-60)
	return fuera


func _paso(i: Array) -> void:
	bloqueo = maxf(0.0, bloqueo - DT)
	var mx: float = i[1]
	var my: float = i[2]
	var s: int = i[3]
	if st & QUIETO:
		mx = 0.0
		my = 0.0
		s = 255
	if st & FUERA:
		mueve = false
		return
	var l := sqrt(mx * mx + my * my)
	if l > 1.0:
		mx /= l
		my /= l
		l = 1.0
	mueve = false
	if not forz.is_empty():
		forz.t += DT
		var k := minf(1.0, forz.t / maxf(forz.dur, .001))
		x = lerpf(forz.ax, forz.bx, k)
		y = lerpf(forz.ay, forz.by, k)
		if k >= 1.0:
			forz = {}
	elif st & (ATURDIDO | MIEDO):
		pass
	else:
		var k := 1.0
		if bloqueo > 0.0:
			k = mvmul
		if st & RAIZ:
			k = 0.0
		var vx := mx * vel * k + arr.x
		var vy := my * vel * k + arr.y
		if vx != 0.0 or vy != 0.0:
			plano.mueve(x, y, vx * DT, vy * DT, RADIO)
			x = plano._x
			y = plano._y
		if l > .1 and k > 0.0:
			mueve = true
			if bloqueo <= 0.0:
				dir = atan2(my, mx)
	if s == 6 and forz.is_empty() and not (st & (RAIZ | ATURDIDO | MIEDO)):
		_esquiva(atan2(my, mx) if l > 0.0 else float(i[4]))
	elif s < 6 and i[6] > 0.0:
		bloqueo = i[6]
		mvmul = i[7]
		dir = i[4]
		if i[8] is Array and forz.is_empty() and not (st & (ATURDIDO | MIEDO)):
			_embiste(i[8], i[4], i[5])


func _esquiva(a: float) -> void:
	var b := plano.barrido(Vector2(x, y), a, ESQUIVA_D * (1.0 + esquiva_mas / 100.0), RADIO)
	dir = a
	bloqueo = 0.0
	forz = {"ax": x, "ay": y, "bx": b.x, "by": b.y, "dur": ESQUIVA_T, "t": 0.0, "tipo": "dodge"}


## Embestida, salto o parpadeo propios: [tipo, distancia, velocidad o duración, hacia atrás]
func _embiste(m: Array, a: float, dist: float) -> void:
	var o := Vector2(x, y)
	if m[0] == "dash":
		var b := plano.barrido(o, a + (PI if m[3] else 0.0), m[1], RADIO * .9)
		forz = {"ax": x, "ay": y, "bx": b.x, "by": b.y, "dur": maxf(.05, b.distance_to(o) / maxf(1.0, m[2])), "t": 0.0, "tipo": "dash"}
		if m[3]:
			dir = a
		return
	var b := o + Vector2.from_angle(a) * (minf(m[1], dist) if m[0] == "leap" else float(m[1]))
	if not plano.libre(b, RADIO * .9) or not plano.ve(o, b):
		return  # el punto de caída lo decide el servidor
	if m[0] == "leap":
		forz = {"ax": x, "ay": y, "bx": b.x, "by": b.y, "dur": m[2], "t": 0.0, "tipo": "leap"}
	else:
		x = b.x
		y = b.y
		px = x
		py = y


## Movimiento impuesto por el servidor (embestida, salto, empujón…).
func impuesto(tipo: String, a: Vector2, b: Vector2, dur: float) -> void:
	if not forz.is_empty() and forz.tipo == tipo and dur > 0.0:
		forz.merge({"ax": a.x, "ay": a.y, "bx": b.x, "by": b.y, "dur": dur}, true)  # ya predicho: solo se ajusta
		return
	if dur <= 0.0:
		var antes := pos()
		x = b.x
		y = b.y
		px = x
		py = y
		forz = {}
		error = Vector2.ZERO if antes.distance_to(b) > 1.0 else antes - b
		return
	forz = {"ax": a.x, "ay": a.y, "bx": b.x, "by": b.y, "dur": dur, "t": 0.0, "tipo": tipo}


## Instantánea del servidor: parte de su posición y repite los controles que aún no ha procesado.
func corrige(ack: int, sx: float, sy: float, e: Dictionary) -> void:
	var antes := pos()
	while not _pend.is_empty() and _menor_igual(_pend[0][0], ack):
		_pend.pop_front()
	st = e.st
	vel = e.vel
	arr = e.arr
	mvmul = e.mv
	bloqueo = e.lock
	if st & FORZADO:
		if forz.is_empty():
			# el aviso del movimiento viene en este mismo paquete o se perdió: se sigue al servidor
			x = sx
			y = sy
			px = sx
			py = sy
			error = antes - pos()
			return
		var ab := Vector2(forz.bx - forz.ax, forz.by - forz.ay)
		var l2 := ab.length_squared()
		var k := clampf(Vector2(sx - forz.ax, sy - forz.ay).dot(ab) / l2, 0.0, 1.0) if l2 > 1e-6 else 1.0
		forz.t = k * forz.dur
	else:
		forz = {}  # si la esquiva predicha aún no está confirmada, se rehace al repetir los controles
	x = sx
	y = sy
	px = x
	py = y
	for i in _pend:
		px = x
		py = y
		_paso(i)
	var d := antes - pos()
	if d.length() > 2.5:
		error = Vector2.ZERO  # corrección grande: se acepta de golpe
	else:
		error = d


static func _menor_igual(a: int, b: int) -> bool:
	return ((b - a) & 0xffff) < 0x8000


func codifica(l: Array) -> PackedByteArray:
	var b := PackedByteArray()
	b.resize(1 + l.size() * 8)
	b[0] = l.size()
	for k in l.size():
		var i: Array = l[k]
		var o := 1 + k * 8
		b.encode_u16(o, i[0])
		b.encode_s8(o + 2, int(roundf(i[1] * 127)))
		b.encode_s8(o + 3, int(roundf(i[2] * 127)))
		b[o + 4] = i[3]
		b.encode_u16(o + 5, int(roundf(fposmod(i[4], TAU) / TAU * 65536)) & 65535)
		b[o + 7] = clampi(int(roundf(i[5] * 8)), 0, 255)
	return b
