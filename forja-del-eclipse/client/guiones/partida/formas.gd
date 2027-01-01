class_name Formas
extends RefCounted
## Mallas pequeñas hechas por código para proyectiles y efectos.

const NOMBRES := ["flecha", "virote", "cuchillo", "hacha", "martillo", "yunque", "lanza_hueso", "calavera", "roca", "piedra", "meteoro", "estaca", "espina", "hielo", "hueso", "lava", "cadena", "luna", "halcon", "abeja", "estandarte", "cepo", "runa", "capullo"]

static var _cache := {}


static func una(n: String) -> ArrayMesh:
	if not _cache.has(n):
		_cache[n] = _haz(n)
	return _cache[n]


## Une primitivas: cada pieza es [malla, transformación, color] (alfa < 1 = brillo propio).
static func _une(l: Array) -> ArrayMesh:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var c := PackedColorArray()
	var ix := PackedInt32Array()
	for p in l:
		var a: Array = (p[0] as PrimitiveMesh).get_mesh_arrays()
		var t: Transform3D = p[1]
		var b := v.size()
		var nb := t.basis.inverse().transposed()
		for q in a[Mesh.ARRAY_VERTEX]:
			v.append(t * q)
			c.append(p[2])
		for q in a[Mesh.ARRAY_NORMAL]:
			n.append((nb * q).normalized())
		for q in a[Mesh.ARRAY_INDEX]:
			ix.append(b + q)
	var o := []
	o.resize(Mesh.ARRAY_MAX)
	o[Mesh.ARRAY_VERTEX] = v
	o[Mesh.ARRAY_NORMAL] = n
	o[Mesh.ARRAY_COLOR] = c
	o[Mesh.ARRAY_INDEX] = ix
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, o)
	return m


static func caja(x: float, y: float, z: float) -> BoxMesh:
	var m := BoxMesh.new()
	m.size = Vector3(x, y, z)
	return m


static func cono(r0: float, r1: float, h: float, lados := 6) -> CylinderMesh:
	var m := CylinderMesh.new()
	m.bottom_radius = r0
	m.top_radius = r1
	m.height = h
	m.radial_segments = lados
	m.rings = 0
	return m


static func bola(r: float, s := 8) -> SphereMesh:
	var m := SphereMesh.new()
	m.radius = r
	m.height = r * 2
	m.radial_segments = s
	@warning_ignore("integer_division")
	m.rings = s / 2
	return m


static func aro(r0: float, r1: float, s := 10) -> TorusMesh:
	var m := TorusMesh.new()
	m.inner_radius = r0
	m.outer_radius = r1
	m.rings = s
	m.ring_segments = 5
	return m


static func T(p := Vector3.ZERO, g := Vector3.ZERO, e := Vector3.ONE) -> Transform3D:
	return Transform3D(Basis.from_euler(g) * Basis.from_scale(e), p)


## Eje +X hacia delante.
static func _haz(n: String) -> ArrayMesh:
	var X := Vector3(0, 0, -PI / 2)  # tumba un cilindro hacia +X
	var mad := Color(.42, .28, .16)
	var ace := Color(.80, .84, .90)
	var hue := Color(.90, .86, .74)
	match n:
		"flecha":
			return _une([[cono(.016, .016, .72, 5), T(Vector3(-.1, 0, 0), X), mad], [cono(.045, 0, .16, 4), T(Vector3(.33, 0, 0), X), ace], [caja(.16, .10, .008), T(Vector3(-.40, 0, 0)), Color(.8, .78, .7)], [caja(.16, .008, .10), T(Vector3(-.40, 0, 0)), Color(.8, .78, .7)]])
		"virote":
			return _une([[cono(.025, .025, .46, 5), T(Vector3.ZERO, X), mad], [cono(.06, 0, .18, 4), T(Vector3(.30, 0, 0), X), ace], [caja(.12, .12, .01), T(Vector3(-.2, 0, 0)), Color(.5, .1, .1)]])
		"cuchillo":
			return _une([[caja(.30, .012, .055), T(Vector3(.12, 0, 0)), ace], [cono(.030, 0, .14, 4), T(Vector3(.33, 0, 0), X, Vector3(1, 1, .3)), ace], [cono(.018, .018, .14, 5), T(Vector3(-.10, 0, 0), X), Color(.16, .13, .14)]])
		"hacha":
			return _une([[cono(.022, .026, .72, 5), T(Vector3(0, 0, 0)), mad], [caja(.26, .24, .03), T(Vector3(.14, .24, 0)), ace], [caja(.10, .34, .015), T(Vector3(.28, .24, 0)), ace]])
		"martillo":
			return _une([[cono(.035, .035, .80, 6), T(), Color(.62, .44, .16)], [caja(.58, .32, .32), T(Vector3(0, .42, 0)), Color(1.0, .82, .42, .45)], [caja(.10, .38, .38), T(Vector3(.24, .42, 0)), Color(1, .92, .7, .3)], [caja(.10, .38, .38), T(Vector3(-.24, .42, 0)), Color(1, .92, .7, .3)]])
		"yunque":
			return _une([[caja(.95, .22, .42), T(Vector3(0, .42, 0)), Color(.34, .35, .40)], [cono(.18, .02, .5, 6), T(Vector3(.68, .42, 0), X), Color(.34, .35, .40)], [caja(.42, .26, .30), T(Vector3(0, .20, 0)), Color(.26, .27, .31)], [caja(.72, .14, .46), T(Vector3(0, .04, 0)), Color(.30, .31, .36)], [caja(.80, .02, .30), T(Vector3(0, .54, 0)), Color(1, .5, .15, .3)]])
		"lanza_hueso":
			return _une([[cono(.07, .05, 1.0, 5), T(Vector3(-.15, 0, 0), X), hue], [cono(.11, 0, .5, 5), T(Vector3(.58, 0, 0), X), hue], [cono(.05, 0, .28, 4), T(Vector3(.2, .10, 0), Vector3(0, 0, .9)), hue], [cono(.05, 0, .28, 4), T(Vector3(.05, -.10, 0), Vector3(0, 0, 2.3)), hue]])
		"calavera":
			return _une([[bola(.19, 9), T(Vector3(0, .05, 0)), hue], [caja(.20, .14, .20), T(Vector3(.06, -.12, 0)), hue], [bola(.05, 5), T(Vector3(.17, .05, .075)), Color(.7, .3, 1, .1)], [bola(.05, 5), T(Vector3(.17, .05, -.075)), Color(.7, .3, 1, .1)]])
		"roca":
			return _roca(.5, 3, Color(.40, .37, .35))
		"piedra":
			return _roca(.20, 7, Color(.46, .43, .40))
		"meteoro":
			return _roca(.9, 11, Color(.34, .17, .11, .55))
		"estaca":
			return _une([[cono(.16, 0, 1.0, 5), T(Vector3(0, .5, 0)), Color(.86, .87, .90)], [cono(.10, 0, .6, 5), T(Vector3(.16, .28, .05), Vector3(.1, 0, -.35)), Color(.78, .80, .85)]])
		"espina":
			return _une([[cono(.12, 0, 1.0, 5), T(Vector3(0, .45, 0), Vector3(0, 0, .15)), Color(.33, .42, .17)], [cono(.07, 0, .6, 4), T(Vector3(-.1, .25, .05), Vector3(.1, 0, .6)), Color(.42, .52, .20)], [cono(.05, 0, .35, 4), T(Vector3(.10, .5, 0), Vector3(0, 0, -.8)), Color(.60, .66, .30)]])
		"hielo":
			return _une([[cono(.17, 0, 1.0, 5), T(Vector3(0, .45, 0), Vector3(.05, 0, .1)), Color(.62, .85, 1, .72)], [cono(.11, 0, .65, 5), T(Vector3(.17, .26, .04), Vector3(0, 0, -.4)), Color(.72, .92, 1, .72)], [cono(.09, 0, .5, 5), T(Vector3(-.13, .2, -.06), Vector3(.2, 0, .5)), Color(.55, .80, 1, .72)]])
		"hueso":
			return _une([[cono(.10, .03, 1.2, 5), T(Vector3(0, .55, 0), Vector3(0, 0, .12)), hue], [cono(.05, 0, .5, 5), T(Vector3(.05, 1.25, 0), Vector3(0, 0, -.9)), hue]])
		"lava":
			return _une([[cono(.20, .02, .9, 5), T(Vector3(0, .4, 0)), Color(.22, .12, .10)], [cono(.09, 0, .95, 5), T(Vector3(.02, .44, .02)), Color(1, .45, .1, .1)]])
		"cadena":
			var l := []
			for i in 7:
				l.append([aro(.05, .09, 7), T(Vector3(-i * .15, 0, 0), Vector3(PI / 2 if i % 2 else 0.0, 0, 0), Vector3(1.35, 1, 1)), Color(.52, .55, .60)])
			l.append([cono(.07, 0, .26, 4), T(Vector3(.18, 0, 0), X), ace])
			return _une(l)
		"luna":
			return _luna()
		"halcon":
			return _une([[cono(.13, .03, .9, 6), T(Vector3(.05, 0, 0), X), Color(.45, .25, .75, .5)], [caja(.42, .02, 1.1), T(Vector3(-.05, .05, .62), Vector3(-.28, .35, 0)), Color(.56, .32, .92, .35)], [caja(.42, .02, 1.1), T(Vector3(-.05, .05, -.62), Vector3(.28, -.35, 0)), Color(.56, .32, .92, .35)], [caja(.34, .02, .26), T(Vector3(-.52, 0, 0)), Color(.5, .28, .85, .4)], [cono(.05, 0, .16, 4), T(Vector3(.56, 0, 0), X), Color(1, .8, .3, .3)]])
		"abeja":
			return _une([[bola(.07, 6), T(Vector3.ZERO, Vector3.ZERO, Vector3(1.6, 1, 1)), Color(.82, .74, .16, .7)], [caja(.05, .01, .22), T(Vector3(0, .06, 0)), Color(.8, 1, .8, .4)]])
		"estandarte":
			return _une([[cono(.045, .035, 3.1, 6), T(Vector3(0, 1.55, 0)), mad], [cono(.09, 0, .3, 5), T(Vector3(0, 3.2, 0)), Color(1, .8, .35)], [caja(.05, .05, 1.1), T(Vector3(0, 2.9, .0)), mad], [caja(.03, 1.5, 1.0), T(Vector3(.02, 2.1, 0)), Color(.16, .30, .66)], [caja(.035, 1.5, .10), T(Vector3(.022, 2.1, .46)), Color(.95, .74, .3)], [caja(.035, 1.5, .10), T(Vector3(.022, 2.1, -.46)), Color(.95, .74, .3)], [bola(.24, 8), T(Vector3(.03, 2.2, 0), Vector3.ZERO, Vector3(.12, 1, 1)), Color(1, .84, .4, .6)]])
		"cepo":
			return _une([[aro(.34, .40, 12), T(Vector3(0, .05, 0)), Color(.40, .42, .46)]] + range(10).map(func(i: int) -> Array: return [cono(.05, 0, .22, 4), T(Vector3(cos(i * TAU / 10) * .37, .15, sin(i * TAU / 10) * .37)), Color(.72, .75, .80)]))
		"runa":
			return _une([[cono(.55, .50, .08, 8), T(Vector3(0, .04, 0)), Color(.32, .30, .32)], [aro(.30, .36, 10), T(Vector3(0, .09, 0)), Color(1, .6, .2, .1)], [caja(.5, .02, .07), T(Vector3(0, .09, 0), Vector3(0, .8, 0)), Color(1, .6, .2, .1)], [caja(.5, .02, .07), T(Vector3(0, .09, 0), Vector3(0, -.8, 0)), Color(1, .6, .2, .1)]])
		"capullo":
			return _une([[bola(.55, 9), T(Vector3(0, .95, 0), Vector3.ZERO, Vector3(.75, 1.7, .75)), Color(.86, .87, .84)]])
	return _une([[bola(.15, 6), T(), Color(1, 1, 1, .3)]])


static func _roca(r: float, sem: int, c: Color) -> ArrayMesh:
	var s := bola(r, 9)
	var a := s.get_mesh_arrays()
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var ru := FastNoiseLite.new()
	ru.seed = sem
	ru.frequency = 1.4 / r
	var k := PackedColorArray()
	for i in v.size():
		var q := v[i]
		var n := ru.get_noise_3dv(q)
		v[i] = q * (1.0 + n * .55)
		var t := c.lightened(maxf(n, 0) * .35) if n > -.1 else (Color(1, .42, .08, .05) if c.a < 1 else c.darkened(.25))
		k.append(t)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_COLOR] = k
	a[Mesh.ARRAY_TANGENT] = null
	a[Mesh.ARRAY_TEX_UV] = null
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m


static func _luna() -> ArrayMesh:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var c := PackedColorArray()
	var ix := PackedInt32Array()
	for i in 13:
		var a := (i / 12.0 - .5) * 2.7
		var g := cos((i / 12.0 - .5) * PI)
		v.append(Vector3(cos(a) * .8, 0, sin(a) * .8))
		v.append(Vector3(cos(a) * (.8 - .34 * g), 0, sin(a) * (.8 - .34 * g)))
		for q in 2:
			n.append(Vector3.UP)
			c.append(Color(1, .93, .72, .1) if q == 0 else Color(.6, .4, .9, .4))
		if i:
			ix.append_array([i * 2 - 2, i * 2 - 1, i * 2, i * 2 - 1, i * 2 + 1, i * 2])
	var o := []
	o.resize(Mesh.ARRAY_MAX)
	o[Mesh.ARRAY_VERTEX] = v
	o[Mesh.ARRAY_NORMAL] = n
	o[Mesh.ARRAY_COLOR] = c
	o[Mesh.ARRAY_INDEX] = ix
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, o)
	return m


# ───────────────────────── soportes de los sombreadores ─────────────────────────
static func cuadro() -> ArrayMesh:
	if not _cache.has("_cuadro"):
		var o := []
		o.resize(Mesh.ARRAY_MAX)
		o[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-1, 0, -1), Vector3(1, 0, -1), Vector3(-1, 0, 1), Vector3(1, 0, 1)])
		o[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.UP, Vector3.UP, Vector3.UP, Vector3.UP])
		o[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 1, 3, 2])
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, o)
		_cache["_cuadro"] = m
	return _cache["_cuadro"]


static func tira(n: int) -> ArrayMesh:
	var k := "_tira%d" % n
	if not _cache.has(k):
		var v := PackedVector3Array()
		var u := PackedVector2Array()
		var ix := PackedInt32Array()
		for i in n + 1:
			for j in 2:
				v.append(Vector3(float(i) / n, j, 0))
				u.append(Vector2(float(i) / n, j))
			if i:
				ix.append_array([i * 2 - 2, i * 2 - 1, i * 2, i * 2 - 1, i * 2 + 1, i * 2])
		var o := []
		o.resize(Mesh.ARRAY_MAX)
		o[Mesh.ARRAY_VERTEX] = v
		o[Mesh.ARRAY_TEX_UV] = u
		o[Mesh.ARRAY_INDEX] = ix
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, o)
		_cache[k] = m
	return _cache[k]


static func puntos(n: int) -> ArrayMesh:
	var k := "_puntos%d" % n
	if not _cache.has(k):
		var g := RandomNumberGenerator.new()
		g.seed = 99 + n
		var v := PackedVector3Array()
		var u := PackedVector2Array()
		var s := PackedVector2Array()
		var ix := PackedInt32Array()
		for i in n:
			var z := Vector2(fposmod(i * .61803 + g.randf() * .05, 1.0), g.randf())
			for q in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
				v.append(Vector3(q.x, q.y, 0))
				u.append(q * .5 + Vector2(.5, .5))
				s.append(z)
			var b := i * 4
			ix.append_array([b, b + 1, b + 2, b + 1, b + 3, b + 2])
		var o := []
		o.resize(Mesh.ARRAY_MAX)
		o[Mesh.ARRAY_VERTEX] = v
		o[Mesh.ARRAY_TEX_UV] = u
		o[Mesh.ARRAY_TEX_UV2] = s
		o[Mesh.ARRAY_INDEX] = ix
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, o)
		_cache[k] = m
	return _cache[k]


static func esfera() -> SphereMesh:
	if not _cache.has("_esfera"):
		_cache["_esfera"] = bola(1.0, 24)
	return _cache["_esfera"]
