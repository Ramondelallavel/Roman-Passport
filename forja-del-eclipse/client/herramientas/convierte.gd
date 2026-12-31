extends SceneTree
## Convierte la salida de tools/arte en recursos nativos dentro de res://arte.
##   godot --headless --path client --script res://herramientas/convierte.gd -- <salida> [filtro…] [--forzar]

const Mod := preload("res://guiones/arte/modelo.gd")
## grupo → [lado del color, lado del pack, niveles de detalle]
const GRUPOS := {
	"piel": [1024, 512, true], "pelo": [1024, 512, true], "heroe": [1024, 512, true], "bicho": [512, 512, true], "pnj": [1024, 512, true],
	"jefe": [1024, 512, true], "arma": [256, 256, true], "sec": [256, 256, true], "joya": [128, 128, false], "mundo": [1024, 512, true],
}
var sal := ""
var hechos := 0
var iguales := 0
var forzar := false
var sella := false          ## --sella: da por buenos los recursos que ya existen
const VERSION := "1"        ## subir al cambiar el formato de modelos o texturas


func _init() -> void:
	var a := Array(OS.get_cmdline_user_args())
	forzar = a.has("--forzar")
	a.erase("--forzar")
	sella = a.has("--sella")
	a.erase("--sella")
	sal = a.pop_front()
	var t := Time.get_ticks_msec()
	for g in GRUPOS:
		var d := DirAccess.open(sal + "/" + g)
		if d == null:
			continue
		for f in d.get_files():
			if f.ends_with(".glb") and _entra(a, g + "/" + f.get_basename()):
				_modelo(g, f.get_basename())
	if _entra(a, "pelo/hebras") and FileAccess.file_exists(sal + "/pelo/hebras_c.png"):   # mechones comunes a todos los peinados
		_textura(sal + "/pelo/hebras_c.png", "res://arte/pelo/hebras_c.res", 1024, false)
		_textura(sal + "/pelo/hebras_n.png", "res://arte/pelo/hebras_n.res", 512, true)
	for f in DirAccess.get_files_at(sal + "/anim"):
		if f.ends_with(".json") and f != "estilos.json" and _entra(a, "anim/" + f.get_basename()):
			_anim(f.get_basename())
	if _entra(a, "anim/estilos"):
		DirAccess.make_dir_recursive_absolute("res://arte/anim")
		DirAccess.copy_absolute(sal + "/anim/estilos.json", ProjectSettings.globalize_path("res://arte/anim/estilos.json"))
	for f in DirAccess.get_files_at(sal + "/suelo"):
		if f.ends_with(".png") and not f.begins_with("_") and _entra(a, "suelo/" + f.get_basename()):
			_textura(sal + "/suelo/" + f, "res://arte/suelo/" + f.get_basename() + ".res", 1024 if f == "follaje.png" else 512, true)
	for f in DirAccess.get_files_at(sal + "/ui"):
		if _entra(a, "ui/" + f.get_basename()):
			_ui(f)
	for g in ["son", "mus"]:
		for f in DirAccess.get_files_at(sal + "/" + g):
			if f.get_extension() in ["wav", "ogg"] and _entra(a, g + "/" + f.get_basename()):
				_audio(g, f)
	print("%d convertidos, %d sin cambios · %.1f s" % [hechos, iguales, (Time.get_ticks_msec() - t) / 1000.0])
	quit()


func _entra(fil: Array, n: String) -> bool:
	return fil.is_empty() or fil.any(func(x: String) -> bool: return n.begins_with(x))


## ¿Hay que rehacer `destino`? Compara el contenido del origen con la marca guardada.
func _cambia(origenes: Array, destino: String, extra := "") -> bool:
	var h := VERSION + extra
	for o in origenes:
		h += FileAccess.get_md5(o)
	h = h.md5_text()
	var m := ProjectSettings.globalize_path("res://.godot/marcas/") + destino.md5_text()
	if not forzar and FileAccess.file_exists(m) and ResourceLoader.exists(destino) and FileAccess.get_file_as_string(m) == h:
		iguales += 1
		return false
	DirAccess.make_dir_recursive_absolute(m.get_base_dir())
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(destino.get_base_dir()))
	var f := FileAccess.open(m, FileAccess.WRITE)
	f.store_string(h)
	if sella and ResourceLoader.exists(destino):
		iguales += 1
		return false
	hechos += 1
	return true


func _guarda(r: Resource, ruta: String) -> void:
	var e := ResourceSaver.save(r, ruta, ResourceSaver.FLAG_COMPRESS)
	assert(e == OK, ruta)


func _textura(png: String, destino: String, lado: int, alfa: bool, perfil := Image.COMPRESS_PROFILE_MAX_COMPRESSION) -> void:
	if not _cambia([png], destino, str(lado) + ("" if perfil == Image.COMPRESS_PROFILE_MAX_COMPRESSION else str(perfil))):
		return
	var im := Image.load_from_file(png)
	if im.get_width() != lado:
		im.resize(lado, lado * im.get_height() / im.get_width(), Image.INTERPOLATE_LANCZOS)
	if not alfa:
		im.convert(Image.FORMAT_RGB8)
	im.generate_mipmaps()
	im.compress_from_channels(Image.COMPRESS_ASTC, Image.USED_CHANNELS_RGBA if alfa else Image.USED_CHANNELS_RGB, perfil)
	_guarda(im, destino)


## Efectos cortos en QOA (barato de leer); ambientes, fanfarrias y música en Ogg Vorbis.
func _audio(g: String, f: String) -> void:
	var o := "%s/%s/%s" % [sal, g, f]
	var d := "res://arte/%s/%s.res" % [g, f.get_basename()]
	var b := o.get_basename() + ".bucle"
	var bucle := f.begins_with("amb_") or FileAccess.file_exists(b) and FileAccess.get_file_as_string(b) == "1"
	if not _cambia([o], d, str(bucle)):
		return
	var r: AudioStream
	if f.ends_with(".wav"):
		r = AudioStreamWAV.load_from_file(o, {"compress/mode": 2})
	else:
		r = AudioStreamOggVorbis.load_from_file(o)
		(r as AudioStreamOggVorbis).loop = bucle
	assert(r != null, o)
	assert(ResourceSaver.save(r, d) == OK, d)


## Láminas de interfaz: marcos sin pérdida, iconos en ASTC 4×4 y pinturas en 6×6.
func _ui(f: String) -> void:
	var n := f.get_basename()
	var d := "res://arte/ui/%s.res" % n
	if f.ends_with(".json"):
		DirAccess.make_dir_recursive_absolute("res://arte/ui")
		DirAccess.copy_absolute(sal + "/ui/" + f, ProjectSettings.globalize_path("res://arte/ui/" + f))
		return
	if not f.get_extension() in ["png", "jpg"] or not _cambia([sal + "/ui/" + f], d):
		return
	var im := Image.load_from_file(sal + "/ui/" + f)
	if n == "glifos":
		im.convert(Image.FORMAT_RGBA8)
	im.generate_mipmaps()
	if f.ends_with(".jpg"):
		im.convert(Image.FORMAT_RGB8)
		im.compress_from_channels(Image.COMPRESS_ASTC, Image.USED_CHANNELS_RGB, Image.COMPRESS_PROFILE_COMPRESSED)
	elif n in ["iconos", "objetos", "retratos", "clases"]:
		im.compress_from_channels(Image.COMPRESS_ASTC, Image.USED_CHANNELS_RGBA, Image.COMPRESS_PROFILE_MAX_QUALITY)
	_guarda(im, d)


# ───────────────────────── modelos ─────────────────────────
var j := {}
var bin := PackedByteArray()


func _lee(ruta: String) -> void:
	var b := FileAccess.get_file_as_bytes(ruta)
	var n := b.decode_u32(12)
	j = JSON.parse_string(b.slice(20, 20 + n).get_string_from_utf8())
	bin = b.slice(28 + n)


func _acc(k: int) -> PackedByteArray:
	var a: Dictionary = j.accessors[k]
	var v: Dictionary = j.bufferViews[int(a.bufferView)]
	var o := int(v.get("byteOffset", 0)) + int(a.get("byteOffset", 0))
	var tam: int = {5121: 1, 5123: 2, 5125: 4, 5126: 4}[int(a.componentType)] * {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a.type]
	return bin.slice(o, o + int(a.count) * tam)


func _matriz(f: PackedFloat32Array, i: int) -> Transform3D:
	return Transform3D(Vector3(f[i], f[i + 1], f[i + 2]), Vector3(f[i + 4], f[i + 5], f[i + 6]), Vector3(f[i + 8], f[i + 9], f[i + 10]), Vector3(f[i + 12], f[i + 13], f[i + 14]))


func _local(n: Dictionary) -> Transform3D:
	var t: Array = n.get("translation", [0, 0, 0])
	var q: Array = n.get("rotation", [0, 0, 0, 1])
	var s: Array = n.get("scale", [1, 1, 1])
	return Transform3D(Basis(Quaternion(q[0], q[1], q[2], q[3]).normalized()).scaled_local(Vector3(s[0], s[1], s[2])), Vector3(t[0], t[1], t[2]))


func _modelo(g: String, n: String) -> void:
	var o := "%s/%s/%s" % [sal, g, n]
	var d := "res://arte/%s/%s" % [g, n]
	var base := n
	if not FileAccess.file_exists(o + "_c.png"):  # variante de cuerpo: comparte texturas
		base = n.trim_suffix("_b")
	var lados: Array = GRUPOS[g]
	var u: int = 2 if n == "comun" else 1
	if base == n and g != "pelo":
		_textura(o + "_c.png", d + "_c.res", lados[0] * u, false, Image.COMPRESS_PROFILE_COMPRESSED if g == "piel" else Image.COMPRESS_PROFILE_MAX_COMPRESSION)   # las caras, más nítidas
		_textura(o + "_n.png", d + "_n.res", lados[1] * u, true)
	var meta := {}
	var fj := o + ".json"
	if not FileAccess.file_exists(fj):
		fj = "%s/%s/%s.json" % [sal, g, base]
	if FileAccess.file_exists(fj):
		meta = JSON.parse_string(FileAccess.get_file_as_string(fj))
	if not _cambia([o + ".glb"] + ([fj] if FileAccess.file_exists(fj) else []), d + ".res", str(lados)):
		return
	_lee(o + ".glb")
	var m := Mod.new()
	m.meta = meta
	var tex: String = meta.get("tex", "%s/%s" % [g, base])
	m.color = "res://arte/%s_c.res" % tex
	m.pack = "res://arte/%s_n.res" % tex
	m.rig = meta.get("rig", "human" if g in ["piel", "pelo", "heroe", "pnj"] else "")
	m.marcha = meta.get("marcha", 1.0)
	var reposos := []
	if j.has("skins"):
		var sk: Dictionary = j.skins[0]
		var js: Array = sk.joints
		var pa := {}
		for i in j.nodes.size():
			for h in j.nodes[i].get("children", []):
				pa[int(h)] = i
		var ib := _acc(int(sk.inverseBindMatrices)).to_float32_array()
		m.enlace = Skin.new()
		var gl: Array[Transform3D] = []
		for i in js.size():
			var nd: Dictionary = j.nodes[int(js[i])]
			m.huesos.append(nd.name)
			var p := js.find(float(pa.get(int(js[i]), -1)))
			m.padres.append(p)
			m.reposo.append(_local(nd))
			m.enlace.add_named_bind(nd.name, _matriz(ib, i * 16))
			gl.append(gl[p] * m.reposo[i] if p >= 0 else m.reposo[i])
		reposos = gl.map(func(x: Transform3D) -> Transform3D: return x)
	var caja := AABB()
	for nd in j.nodes:
		if not nd.has("mesh"):
			continue
		var im := ImporterMesh.new()
		for p in j.meshes[int(nd.mesh)].primitives:
			var ar := []
			ar.resize(Mesh.ARRAY_MAX)
			var at: Dictionary = p.attributes
			var piel: bool = at.has("JOINTS_0")
			var hojas: bool = at.has("TEXCOORD_1")
			ar[Mesh.ARRAY_VERTEX] = _acc(int(at.POSITION)).to_vector3_array()
			ar[Mesh.ARRAY_NORMAL] = _acc(int(at.NORMAL)).to_vector3_array()
			if at.has("TANGENT") and not hojas:
				ar[Mesh.ARRAY_TANGENT] = _acc(int(at.TANGENT)).to_float32_array()
			ar[Mesh.ARRAY_TEX_UV] = _acc(int(at.TEXCOORD_0)).to_vector2_array()
			if hojas:
				ar[Mesh.ARRAY_TEX_UV2] = _acc(int(at.TEXCOORD_1)).to_vector2_array()
			if at.has("COLOR_0"):
				ar[Mesh.ARRAY_COLOR] = _color(int(at.COLOR_0))
			if piel:
				var b := _acc(int(at.JOINTS_0))
				var bi := PackedInt32Array()
				bi.resize(b.size())
				for i in b.size():
					bi[i] = b[i]
				ar[Mesh.ARRAY_BONES] = bi
				ar[Mesh.ARRAY_WEIGHTS] = _acc(int(at.WEIGHTS_0)).to_float32_array()
			ar[Mesh.ARRAY_INDEX] = _indices(int(p.indices))
			im.add_surface(Mesh.PRIMITIVE_TRIANGLES, ar, [], {}, null, "", 0 if piel or hojas else Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
			if lados[2] and not hojas and ar[Mesh.ARRAY_INDEX].size() > 600:
				im.generate_lods(25.0, 60.0, [])
		var am := im.get_mesh()
		am.resource_name = nd.name
		var c := am.get_aabb()
		if j.has("skins"):
			c = c.grow(maxf(c.get_longest_axis_size() * .35, .3))
			am.custom_aabb = c
		m.mallas[nd.name] = am
		caja = am.get_aabb() if caja.size == Vector3.ZERO else caja.merge(am.get_aabb())
	m.caja = caja
	_guarda(m, d + ".res")


func _color(k: int) -> PackedColorArray:
	var a: Dictionary = j.accessors[k]
	var b := _acc(k)
	var r := PackedColorArray()
	var c := 4 if a.type == "VEC4" else 3
	r.resize(int(a.count))
	if int(a.componentType) == 5126:
		var f := b.to_float32_array()
		for i in r.size():
			r[i] = Color(f[i * c], f[i * c + 1], f[i * c + 2], f[i * c + 3] if c == 4 else 1.0)
	else:
		var esc := 255.0 if int(a.componentType) == 5121 else 65535.0
		for i in r.size():
			if esc > 256:
				r[i] = Color(b.decode_u16(i * c * 2) / esc, b.decode_u16(i * c * 2 + 2) / esc, b.decode_u16(i * c * 2 + 4) / esc)
			else:
				r[i] = Color8(b[i * c], b[i * c + 1], b[i * c + 2], b[i * c + 3] if c == 4 else 255)
	return r


## Índices con el sentido de giro que espera Godot.
func _indices(k: int) -> PackedInt32Array:
	var a: Dictionary = j.accessors[k]
	var b := _acc(k)
	var r := PackedInt32Array()
	var n := int(a.count)
	r.resize(n)
	var corto := int(a.componentType) == 5123
	for i in range(0, n, 3):
		if corto:
			r[i] = b.decode_u16(i * 2)
			r[i + 1] = b.decode_u16(i * 2 + 4)
			r[i + 2] = b.decode_u16(i * 2 + 2)
		else:
			r[i] = b.decode_u32(i * 4)
			r[i + 1] = b.decode_u32(i * 4 + 8)
			r[i + 2] = b.decode_u32(i * 4 + 4)
	return r


# ───────────────────────── animaciones ─────────────────────────
func _anim(n: String) -> void:
	var d := "res://arte/anim/%s.res" % n
	if not _cambia([sal + "/anim/" + n + ".json", sal + "/anim/" + n + ".bin"], d):
		return
	var q: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(sal + "/anim/" + n + ".json"))
	var b := FileAccess.get_file_as_bytes(sal + "/anim/" + n + ".bin")
	var L := AnimationLibrary.new()
	var hs: Array = q.huesos
	var info := {}
	var fps := float(q.fps)
	for c in q.clips:
		var x: Dictionary = q.clips[c]
		var N := int(x.n)
		var f := b.slice(int(x.pos), int(x.pos) + N * (hs.size() * 16 + 12)).to_float32_array()
		var an := Animation.new()
		an.length = (N - 1) / fps
		an.loop_mode = Animation.LOOP_LINEAR if x.ciclo else Animation.LOOP_NONE
		for h in hs.size():
			if x.pres[h] == "0":
				continue
			var t := an.add_track(Animation.TYPE_ROTATION_3D)
			an.track_set_path(t, NodePath("Esqueleto:" + hs[h]))
			for i in ([0] if x.fijo[h] == "1" else range(N)):
				var o: int = (i * hs.size() + h) * 4
				an.rotation_track_insert_key(t, i / fps, Quaternion(f[o], f[o + 1], f[o + 2], f[o + 3]).normalized())
		var tp := an.add_track(Animation.TYPE_POSITION_3D)
		an.track_set_path(tp, NodePath("Esqueleto:" + q.mov))
		for i in N:
			var o := N * hs.size() * 4 + i * 3
			an.position_track_insert_key(tp, i / fps, Vector3(f[o], f[o + 1], f[o + 2]))
		an.optimize(.008, .008, 3)
		var nombre: String = c.replace("@", "__")
		L.add_animation(nombre, an)
		info[nombre] = {"dur": an.length, "ciclo": x.ciclo, "vel": x.vel}
		if x.imp != null:
			info[nombre].car = x.car
			info[nombre].imp = x.imp
	L.set_meta("clips", info)
	var al := {}
	for a in q.alias:
		al[a.replace("@", "__")] = q.alias[a].replace("@", "__")
	L.set_meta("alias", al)
	L.set_meta("poses", q.poses)
	_guarda(L, d)
