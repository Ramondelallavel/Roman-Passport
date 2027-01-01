extends Node
## Estudio fotográfico: retrata objetos, criaturas y clases con fondo transparente.
##   estudio.tscn -- objetos|retratos|clases <carpeta de salida> [parte/partes] [filtro] [lado]

var vp := SubViewport.new()
var cam := Camera3D.new()
var sal := ""
var filtro := ""
var lado := 0


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	sal = a[1]
	DirAccess.make_dir_recursive_absolute(sal)
	vp.own_world_3d = true
	vp.transparent_bg = true
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(vp)
	var e := Environment.new()
	e.background_mode = Environment.BG_CLEAR_COLOR
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_white = 1.7
	cam.environment = e
	vp.add_child(cam)
	for q in [[Vector3(-.55, .75, .62), Color(1, .90, .74), 1.55], [Vector3(.9, .25, -.55), Color(.55, .72, 1.0), 1.1]]:
		var s := DirectionalLight3D.new()
		s.look_at_from_position(q[0], Vector3.ZERO)
		s.light_color = q[1]
		s.light_energy = q[2]
		vp.add_child(s)
	get_viewport().disable_3d = true
	var p := [0, 1]
	if a.size() > 2:
		p = [int(a[2].get_slice("/", 0)), int(a[2].get_slice("/", 1))]
	if a.size() > 3:
		filtro = a[3]
	if a.size() > 4:
		lado = int(a[4])
	match a[0]:
		"objetos": await _objetos(p)
		"retratos": await _retratos(p)
		"clases": await _clases(p)
	get_tree().quit()


func _dispara(n: String, w: int, h: int) -> void:
	vp.size = Vector2i(w, h)
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png("%s/%s.png" % [sal, n])


func _pide(rutas: Array) -> void:
	var l := [false]
	var q := []
	for r in rutas:
		q += Arte.rutas(r)
	Arte.pide(q, func() -> void: l[0] = true)
	while not l[0]:
		await get_tree().process_frame


## Inclinación propia de cada clase de objeto (grados).
const POSE := {"arma": Vector3(0, 0, 45), "yelmo": Vector3(8, 28, 0), "hombreras": Vector3(14, 22, 0), "pecho": Vector3(4, 24, 0), "guantes": Vector3(10, 20, 0), "pantalones": Vector3(2, 22, 0), "botas": Vector3(14, 38, 0)}


func _objetos(p: Array) -> void:
	var l := []
	for c in Datos.lista_clases:
		for n in range(1, 6):
			for q in Aspecto.PIEZAS:
				l.append(["heroe/%s_%d" % [c.id, n], q, "h_%s_%d_%s" % [c.id, n, q], q])
	for t in Datos.bruto.objetos.weapons:
		for n in 9:
			l.append(["arma/%s_%d" % [t, n], "", "a_%s_%d" % [t, n], "arma"])
	for t in Datos.bruto.objetos.offs:
		for n in 8:
			l.append(["sec/%s_%d" % [t, n], "", "s_%s_%d" % [t, n], t])
	for t in ["amuleto", "anillo", "anillo_b", "reliquia"]:
		for n in 8:
			l.append(["joya/%s_%d" % [t, n], "", "j_%s_%d" % [t, n], t])
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 1.0
	cam.near = .01
	cam.far = 20
	cam.position = Vector3(0, 0, 6)
	for i in l.size():
		if i % p[1] != p[0]:
			continue
		var x: Array = l[i]
		if filtro != "" and not filtro.split(",").has(x[2]):
			continue
		if not Arte.hay(x[0]):
			print("falta ", x[0])
			continue
		await _pide([x[0]])
		var m := Arte.modelo(x[0])
		var am: Mesh = m.mallas.get(x[1]) if x[1] != "" else m.mallas.values()[0]
		if am == null:
			continue
		if x[3] in ["guantes", "hombreras"]:
			am = _mitad(am)
		var piv := Node3D.new()
		var mi := MeshInstance3D.new()
		mi.mesh = am
		mi.material_override = Arte.material(m)
		piv.add_child(mi)
		vp.add_child(piv)
		mi.set_instance_shader_parameter("velado", Vector2(0, 1))
		var g: Vector3 = POSE.get(x[3], Vector3(6, 20, 0))
		var b := Basis.from_euler(Vector3(deg_to_rad(g.x), deg_to_rad(g.y), 0))
		if x[3] == "arma":
			# largo en diagonal, hoja hacia arriba a la derecha y la cara ancha a la vista
			var c := am.get_aabb()
			var giro := Basis(Vector3.UP, PI / 2) if c.size.z > c.size.x else Basis()
			b = Basis(Vector3(0, 0, 1), deg_to_rad(-45)) * Basis(Vector3.UP, .35) * giro
			if String(x[0]).contains("/arco") or String(x[0]).contains("/ballesta"):
				b = Basis(Vector3(0, 0, 1), deg_to_rad(-45)) * giro
		elif x[3] == "guantes":  # brazo extendido en la postura de reposo: se pone en vertical con el puño arriba
			b = Basis.from_euler(Vector3(.15, .5, 0)) * Basis(Vector3(0, 0, 1), PI / 2 - .35)
		elif x[3] == "hombreras":
			b = Basis.from_euler(Vector3(.22, -.25, .25))
		piv.basis = b
		# encuadre por los vértices ya girados
		var mn := Vector3.INF
		var mx := -Vector3.INF
		for s in am.get_surface_count():
			for v: Vector3 in am.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]:
				var q := b * v
				mn = mn.min(q)
				mx = mx.max(q)
		var t := maxf(mx.x - mn.x, mx.y - mn.y)
		var e := .93 / t
		piv.scale = Vector3.ONE * e
		piv.position = -(mn + mx) / 2 * e
		var zoom: float = {"lanza": 1.75, "baston": 1.7, "guadana": 1.32, "gran_hacha": 1.3, "gran_martillo": 1.3, "arco": 1.12, "varita": 1.12}.get(String(x[0]).get_slice("/", 1).rsplit("_", true, 1)[0], 1.0)
		if zoom > 1.0:  # armas largas: se acerca la cabeza y el asta sale por la esquina
			piv.scale *= zoom
			piv.position *= zoom
			piv.position -= Vector3(1, 1, 0) * .465 * (zoom - 1.0)
		await _dispara(x[2], lado if lado else 192, lado if lado else 192)
		piv.queue_free()
		if i % 60 == p[0]:
			Arte.limpia()
			print(x[2])


## Solo la pieza izquierda de un par separado (guantes, hombreras).
func _mitad(am: Mesh) -> Mesh:
	var o := ArrayMesh.new()
	for s in am.get_surface_count():
		var a := am.surface_get_arrays(s)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var hay_centro := false
		for q in v:
			if absf(q.x) < .02:
				hay_centro = true
				break
		if hay_centro:
			return am
		var n := PackedInt32Array()
		for i in range(0, ix.size(), 3):
			if v[ix[i]].x > 0:
				n.append_array([ix[i], ix[i + 1], ix[i + 2]])
		if n.is_empty():
			return am
		# solo los vértices usados, para que el encuadre no cuente la otra pieza
		var mapa := {}
		var b := []
		b.resize(Mesh.ARRAY_MAX)
		var nv := PackedVector3Array()
		var nn := PackedVector3Array()
		var nt := PackedFloat32Array()
		var nu := PackedVector2Array()
		var ni := PackedInt32Array()
		for i in n:
			if not mapa.has(i):
				mapa[i] = nv.size()
				nv.append(v[i])
				nn.append(a[Mesh.ARRAY_NORMAL][i])
				nu.append(a[Mesh.ARRAY_TEX_UV][i])
				for k in 4:
					nt.append(a[Mesh.ARRAY_TANGENT][i * 4 + k])
			ni.append(mapa[i])
		b[Mesh.ARRAY_VERTEX] = nv
		b[Mesh.ARRAY_NORMAL] = nn
		b[Mesh.ARRAY_TANGENT] = nt
		b[Mesh.ARRAY_TEX_UV] = nu
		b[Mesh.ARRAY_INDEX] = ni
		o.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b)
	return o


func _espera(f: Figura) -> void:
	while not f.montada:
		await get_tree().process_frame


func _retratos(p: Array) -> void:
	var l := []
	for k in Datos.mobs:
		l.append(["r_" + k, "bicho/" + String(Datos.mobs[k].get("model", k)).trim_prefix("m_"), Datos.mobs[k]])
	for k in Datos.jefes:
		l.append(["r_" + k, "jefe/" + String(Datos.jefes[k].get("model", k)).trim_prefix("j_"), Datos.jefes[k]])
	for k in Datos.npcs:
		var n := String(Datos.npcs[k].model)
		if not l.any(func(z: Array) -> bool: return z[0] == "r_n_" + n):
			l.append(["r_n_" + n, "pnj/" + n, {}])
	cam.projection = Camera3D.PROJECTION_PERSPECTIVE
	cam.fov = 26
	for i in l.size():
		if i % p[1] != p[0]:
			continue
		var x: Array = l[i]
		if not Arte.hay(x[1]):
			print("falta ", x[0], " ", x[1])
			continue
		var f := Figura.new()
		f.estudio = true
		vp.add_child(f)
		var t := Color(1, 1, 1, 0)
		if x[2].has("tint"):
			t = Color(x[2].tint)
			t.a = .5
		f.criatura(x[1], 2.0, t)
		await _espera(f)
		for k in 24:
			await get_tree().process_frame
		var c := _caja(f)
		var ob := c.get_center()
		var alto := maxf(c.size.y * 1.08, maxf(c.size.x, c.size.z) * .95)
		var gi := .5
		var ca := -1
		for h in ["head", "cabeza", "cabeza_2", "cabeza_3"]:
			if ca < 0:
				ca = f.esq.find_bone(h)
		if ca >= 0:
			var h := f.esq.global_transform * f.esq.get_bone_global_pose(ca)
			if f.rig == "human":
				ob = h.origin + Vector3(0, -.03, 0)
				alto = 1.0
				var fr := h.basis.z.normalized()   # hacia dónde mira la cabeza
				if absf(fr.y) < .8:
					gi = lerp_angle(atan2(fr.x, fr.z), 0.0, .35) + .38
			elif f.rig in ["dragon", "fox", "kaiju", "horse", "spider"]:
				ob = h.origin.lerp(ob, .38)
				alto *= .62
			elif f.rig in ["snake", "leviatan", "bird", "hidra5", "hidra7"]:
				ob = h.origin.lerp(ob, .5)
				alto *= .72
		f.rotation.y = 0
		var d := alto / 2 / tan(deg_to_rad(13))
		cam.look_at_from_position(ob + Vector3(sin(gi), .16, cos(gi)) * d, ob)
		cam.near = maxf(.05, d - 5)
		cam.far = d + 9
		await _dispara(x[0], 256, 256)
		f.queue_free()
		if i % 24 == p[0]:
			Arte.limpia()
			print(x[0])


## Volumen real de la figura en su postura (vértices deformados por los huesos, muestreados).
func _caja(f: Figura) -> AABB:
	var o := AABB()
	var ya := false
	for mi in f.mallas:
		var pose := []
		if mi.skin:
			for i in mi.skin.get_bind_count():
				pose.append(f.esq.global_transform * f.esq.get_bone_global_pose(f.esq.find_bone(mi.skin.get_bind_name(i))) * mi.skin.get_bind_pose(i))
		for s in mi.mesh.get_surface_count():
			var a := mi.mesh.surface_get_arrays(s)
			var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			var w: int = a[Mesh.ARRAY_BONES].size() / v.size() if a[Mesh.ARRAY_BONES] != null else 0
			for i in range(0, v.size(), 7):
				var q := v[i]
				if pose.is_empty() or w == 0:
					q = mi.global_transform * q
				else:
					var mej := 0
					for k in w:
						if a[Mesh.ARRAY_WEIGHTS][i * w + k] > a[Mesh.ARRAY_WEIGHTS][i * w + mej]:
							mej = k
					q = pose[a[Mesh.ARRAY_BONES][i * w + mej]] * q
				o = o.expand(q) if ya else AABB(q, Vector3.ZERO)
				ya = true
	return o


func _clases(p: Array) -> void:
	cam.projection = Camera3D.PROJECTION_PERSPECTIVE
	cam.fov = 24
	const LK := {"barbaro": [0, 1, 4, 6, 7], "caballero": [0, 1, 0, 1, 0], "asesino": [1, 1, 2, 0, 1], "mago": [0, 1, 4, 7, 6], "cazador": [1, 2, 3, 6, 0], "paladin": [1, 0, 8, 4, 0], "nigromante": [0, 6, 5, 0, 1], "druida": [1, 3, 6, 2, 0], "forjarrunas": [0, 4, 7, 0, 3], "segador": [1, 0, 1, 7, 2]}
	const NV := {"barbaro": 4, "caballero": 3, "asesino": 5, "mago": 4, "cazador": 4, "paladin": 4, "nigromante": 5, "druida": 4, "forjarrunas": 4, "segador": 5}
	const SIN_YELMO := ["barbaro", "paladin", "forjarrunas", "druida"]   # a cara descubierta
	# arma y accesorio a juego con cada clase
	const AR := {"barbaro": ["gran_hacha", 6, "trofeo", 5], "caballero": ["espada", 8, "escudo", 2], "asesino": ["dagas", 7, "veneno", 4], "mago": ["baston", 4, "orbe", 7], "cazador": ["arco", 8, "carcaj", 2], "paladin": ["maza", 8, "escudo", 1], "nigromante": ["guadana", 5, "grimorio", 5], "druida": ["baston", 3, "totem", 3], "forjarrunas": ["gran_martillo", 6, "runa", 6], "segador": ["guadana", 7, "farol", 7]}
	# giro de la cámara, altura del centro (partes de la estatura) y campo vertical en metros
	const VI := {"barbaro": [.30, .70, 1.30], "caballero": [.50, .72, 1.34], "asesino": [.20, .73, 1.24], "mago": [-.30, .72, 1.45], "cazador": [.42, .74, 1.35], "paladin": [.48, .75, 1.34], "nigromante": [-.32, .74, 1.32], "druida": [-.35, .76, 1.40], "forjarrunas": [.40, .72, 1.34], "segador": [-.28, .72, 1.34]}
	for i in Datos.lista_clases.size():
		if i % p[1] != p[0]:
			continue
		var c: Dictionary = Datos.lista_clases[i]
		var f := Figura.new()
		f.estudio = true
		vp.add_child(f)
		var k: Array = LK[c.id]
		var n: int = NV[c.id]
		var eq := {}
		for q in Aspecto.PIEZAS:
			if q != "yelmo" or not c.id in SIN_YELMO:
				eq[q] = [n]
		f.viste(c.id, {"g": k[0], "s": k[1], "h": k[2], "hc": k[3], "f": k[4]}, eq, [AR[c.id][0], AR[c.id][1]], [AR[c.id][2], AR[c.id][3]])
		await _espera(f)
		f.loco("calma")
		for z in 40:
			await get_tree().process_frame
		var w: Array = VI[c.id]
		var ob := Vector3(0, f.altura * w[1], 0)
		var d: float = w[2] / 2 / tan(deg_to_rad(12))
		cam.look_at_from_position(ob + Vector3(sin(w[0]), -.10, cos(w[0])) * d, ob)
		cam.near = .1
		cam.far = 40
		await _dispara("c_" + c.id, 512, 768)
		f.queue_free()
		print(c.id)
