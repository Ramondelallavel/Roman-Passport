extends Node3D
## Fija figuras del juego en una postura y guarda su geometría para las ilustraciones (tools/arte/lienzo.py).
##   posa.tscn -- <poses.json> <carpeta>
## Necesita dibujo (sin tarjeta gráfica: xvfb-run -a godot --path client --rendering-driver opengl3 --audio-driver Dummy res://herramientas/posa.tscn -- …)
## poses.json: [{"n": nombre, "clase","look","eq","arma","sec" | "ruta","alto", "anim": clip, "t": segundos, "gira": {hueso: [x, y, z] en grados}}]

func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	DirAccess.make_dir_recursive_absolute(a[1])
	for x: Dictionary in JSON.parse_string(FileAccess.get_file_as_string(a[0])):
		var f := Figura.new()
		add_child(f)
		if x.has("ruta"):
			f.criatura(x.ruta, float(x.get("alto", 0.0)))
		else:
			var eq := {}
			for p: String in x.eq:
				var q: Array = x.eq[p] if x.eq[p] is Array else [x.eq[p]]
				eq[p] = [int(q[0]), Color(q[1]) if q.size() > 1 else Color(1, 1, 1, 0)]
			f.viste(x.clase, x.look, eq, _arma(x.get("arma", [])), _arma(x.get("sec", [])))
		if not f.montada:
			await f.lista
		await get_tree().process_frame
		_postura(f, x)
		await get_tree().process_frame
		_guarda(f, a[1] + "/" + String(x.n))
		print(x.n, " ", f.mallas.size(), " mallas · altura ", snappedf(f.altura, .01))
		f.queue_free()
	get_tree().quit()


func _arma(l: Array) -> Array:
	return [] if l.is_empty() else [l[0], int(l[1]), Color(1, 1, 1, 0), Color(1, 1, 1, 0)]


func _postura(f: Figura, x: Dictionary) -> void:
	f.set_process(false)
	if f.arbol:
		f.arbol.active = false
	if f.anim:
		f.anim.stop(true)
	if x.has("anim"):
		var ap := AnimationPlayer.new()
		f.add_child(ap)
		ap.root_node = NodePath("..")
		ap.add_animation_library("", Arte.animaciones(f.rig))
		var c := String(x.anim).replace("@", "__")
		assert(ap.has_animation(c), "falta el clip " + c)
		ap.play(c)
		ap.seek(float(x.get("t", 0.0)), true)
		ap.advance(0)
		ap.pause()
	var g: Dictionary = x.get("gira", {})
	for h: String in g:
		var i := f.esq.find_bone(h)
		assert(i >= 0, "falta el hueso " + h)
		# giro en ejes del modelo, no del hueso: x cabecea, y gira, z ladea
		var q := Quaternion.from_euler(Vector3(deg_to_rad(g[h][0]), deg_to_rad(g[h][1]), deg_to_rad(g[h][2])))
		var p := f.esq.get_bone_parent(i)
		var gp := f.esq.get_bone_global_pose(p).basis.get_rotation_quaternion() if p >= 0 else Quaternion()
		f.esq.set_bone_pose_rotation(i, gp.inverse() * q * gp * f.esq.get_bone_pose_rotation(i))
	f.esq.force_update_all_bone_transforms()


func _guarda(f: Figura, d: String) -> void:
	var bin := FileAccess.open(d + ".bin", FileAccess.WRITE)
	var l := []
	for m in f.mallas:
		if not m.is_visible_in_tree():
			continue
		var me: Mesh = m.bake_mesh_from_current_skeleton_pose() if m.skin else m.mesh
		var t := f.global_transform.affine_inverse() * m.global_transform
		var mt := m.material_override as ShaderMaterial
		var co: Texture2D = mt.get_shader_parameter("color")
		var tex := ""
		for r: String in Arte._tex:
			if Arte._tex[r] == co:
				tex = r.trim_prefix("res://arte/").trim_suffix("_c.res")
		for s in me.get_surface_count():
			var ar := me.surface_get_arrays(s)
			var v: PackedVector3Array = ar[Mesh.ARRAY_VERTEX]
			var n: PackedVector3Array = ar[Mesh.ARRAY_NORMAL]
			var uv: PackedVector2Array = ar[Mesh.ARRAY_TEX_UV]
			var c := PackedColorArray()
			if ar[Mesh.ARRAY_COLOR] != null:
				c = ar[Mesh.ARRAY_COLOR]
			var ix: PackedInt32Array = ar[Mesh.ARRAY_INDEX]
			var b := t.basis.orthonormalized()
			for i in v.size():
				v[i] = t * v[i]
				n[i] = b * n[i]
			var ti: Variant = mt.get_shader_parameter("tinte")
			var pi_: Variant = mt.get_shader_parameter("piel")
			var pe: Variant = mt.get_shader_parameter("pelo")
			var ma: Variant = mt.get_shader_parameter("mate")
			l.append({"n": m.mesh.resource_name, "tex": tex, "nv": v.size(), "ni": ix.size(), "c": c.size() > 0, "pos": bin.get_position(),
				"pelo": mt.shader == Arte.CABELLO, "mate": ma if ma != null else 0.0, "tinte": [ti.r, ti.g, ti.b, ti.a] if ti is Color else [1, 1, 1, 0],
				"piel": [pi_.r, pi_.g, pi_.b] if pi_ is Color else [1, 1, 1], "cab": [pe.x, pe.y, pe.z] if pe is Vector3 else [.05, .03, .02]})
			bin.store_buffer(v.to_byte_array())
			bin.store_buffer(n.to_byte_array())
			bin.store_buffer(uv.to_byte_array())
			if c.size() > 0:
				bin.store_buffer(c.to_byte_array())
			bin.store_buffer(ix.to_byte_array())
	var j := FileAccess.open(d + ".json", FileAccess.WRITE)
	j.store_string(JSON.stringify({"altura": f.altura, "mallas": l}))
