class_name Tiempo
extends MeshInstance3D
## Lo que flota en el aire de cada región: hojas, nieve, ascuas, luciérnagas, lluvia, ánimas…
## Es una sola malla que acompaña al héroe; todo el movimiento lo calcula la tarjeta gráfica.

const TIPOS := {
	"hojas": {"n": 150, "a": Color(.80, .45, .16), "b": Color(.55, .50, .16), "v": Vector3(.7, -.75, .35), "vai": .9, "tam": .085, "dib": 1, "suma": 0.0},
	"polvo": {"n": 130, "a": Color(1, .92, .75, .50), "b": Color(.85, .85, .9, .35), "v": Vector3(.5, -.05, .25), "vai": .7, "tam": .040, "dib": 0, "suma": 1.0},
	"ascuas": {"n": 210, "a": Color(1, .45, .10), "b": Color(1, .75, .30), "v": Vector3(.5, .85, .2), "vai": .8, "tam": .042, "dib": 0, "suma": 1.0, "par": .6},
	"luciernagas": {"n": 110, "a": Color(.75, 1, .35), "b": Color(1, .95, .45), "v": Vector3(.08, .02, .05), "vai": 1.5, "tam": .070, "dib": 0, "suma": 1.0, "par": 1.0, "alto": 4.0},
	"nieve": {"n": 360, "a": Color(.97, .99, 1, .95), "b": Color(.74, .85, .97, .9), "v": Vector3(.8, -1.5, .4), "vai": .5, "tam": .052, "dib": 0, "suma": 0.0},
	"animas": {"n": 54, "a": Color(.45, .95, .80, .7), "b": Color(.62, .58, 1, .7), "v": Vector3(.15, .30, .1), "vai": 1.3, "tam": .26, "dib": 4, "suma": 1.0, "par": .8, "alto": 6.0},
	"estrellas": {"n": 150, "a": Color(.85, .62, 1), "b": Color(1, .82, .45), "v": Vector3(.05, .22, .03), "vai": .5, "tam": .12, "dib": 3, "suma": 1.0, "par": 1.0},
	"esporas": {"n": 130, "a": Color(.70, 1, .55, .8), "b": Color(.55, .9, .85, .6), "v": Vector3(.10, .16, .08), "vai": .9, "tam": .050, "dib": 0, "suma": 1.0, "par": .5, "alto": 5.0},
	"lluvia": {"n": 260, "a": Color(.62, .74, .78, .42), "b": Color(.75, .86, .9, .32), "v": Vector3(1.2, -13.0, .5), "vai": 0.0, "tam": .105, "dib": 2, "suma": .7},
}

static var _mallas := {}


## Todo lo que cae o flota en un escenario.
static func del_tema(tm: Dictionary, calidad: int) -> Array[Tiempo]:
	var o: Array[Tiempo] = []
	for k in [tm.get("part", ""), "lluvia" if tm.get("cae", "") == "lluvia" else ""]:
		var n := de(k, calidad)
		if n:
			o.append(n)
	return o


static func de(tipo: String, calidad: int) -> Tiempo:
	if not TIPOS.has(tipo):
		return null
	var t: Dictionary = TIPOS[tipo]
	var n := Tiempo.new()
	n.mesh = _malla(int(t.n * [.4, .75, 1.0][calidad]))
	var m := ShaderMaterial.new()
	m.shader = preload("res://sombreadores/tiempo.gdshader")
	m.render_priority = 3
	m.set_shader_parameter("tono_a", t.a)
	m.set_shader_parameter("tono_b", t.b)
	m.set_shader_parameter("marcha", t.v)
	m.set_shader_parameter("vaiven", t.vai)
	m.set_shader_parameter("tam", t.tam)
	m.set_shader_parameter("dibujo", t.dib)
	m.set_shader_parameter("suma", t.suma)
	m.set_shader_parameter("parpadeo", t.get("par", 0.0))
	m.set_shader_parameter("caja", Vector3(30, t.get("alto", 11.0), 30))
	n.material_override = m
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.custom_aabb = AABB(Vector3(-4000, -50, -4000), Vector3(8000, 100, 8000))
	return n


static func _malla(n: int) -> ArrayMesh:
	if _mallas.has(n):
		return _mallas[n]
	var v := PackedVector3Array()
	var u := PackedVector2Array()
	var c := PackedColorArray()
	var ix := PackedInt32Array()
	var r := RandomNumberGenerator.new()
	r.seed = 77
	for i in n:
		var k := Color(r.randf(), r.randf(), r.randf(), r.randf())
		for e in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
			v.append(Vector3.ZERO)
			u.append(e)
			c.append(k)
		for j in [0, 1, 2, 0, 2, 3]:
			ix.append(i * 4 + j)
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_TEX_UV] = u
	a[Mesh.ARRAY_COLOR] = c
	a[Mesh.ARRAY_INDEX] = ix
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	_mallas[n] = m
	return m
