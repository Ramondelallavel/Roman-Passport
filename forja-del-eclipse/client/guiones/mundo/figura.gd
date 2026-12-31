class_name Figura
extends Node3D
## Personaje, criatura o jefe: montaje del modelo, equipo, animación y efectos de cuerpo.

signal lista

const TONOS := [Color(1.0, .90, .82), Color(.98, .82, .70), Color(.90, .70, .55), Color(.73, .55, .43), Color(.53, .39, .30), Color(.34, .25, .20), Color(.78, .84, .80), Color(.70, .66, .82)]
const CABELLOS := [Color(.10, .08, .08), Color(.24, .15, .09), Color(.42, .25, .13), Color(.56, .37, .21), Color(.80, .64, .42), Color(.84, .77, .64), Color(.52, .19, .11), Color(.66, .66, .70), Color(.35, .08, .12), Color(.14, .26, .44), Color(.30, .14, .42), Color(.16, .38, .28)]
const PIEZAS := ["yelmo", "hombreras", "pecho", "guantes", "pantalones", "botas"]
const ARRIBA := ["spine_01", "spine_02", "spine_03", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r", "neck_01", "head", "hombro_l", "hombro_r", "capa_1", "capa_2", "capa_3"]
const EN_MANO := Transform3D(Basis(Vector3(0, 1, 0), Vector3(0, 0, 1), Vector3(1, 0, 0)), Vector3.ZERO)
const EN_BRAZO := Transform3D(Basis(Vector3(0, -1, 0), Vector3(0, 0, 1), Vector3(-1, 0, 0)), Vector3(-.075, .15, .01))
const DOBLES := ["dagas", "garras"]
## Estilo de animación por tipo de arma.
const ESTILO := {"espada": "1m", "maza": "1m", "lanza": "baston", "dagas": "dual", "garras": "dual", "gran_hacha": "2m", "mandoble": "2m", "gran_martillo": "2m", "guadana": "2m", "arco": "arco", "ballesta": "ballesta", "baston": "baston", "varita": "1m"}

var ruta := ""
var rig := ""
var estilo := ""
var arma := ""             ## tipo de arma empuñada
var esq: Skeleton3D
var anim: AnimationPlayer
var arbol: AnimationTree
var mallas: Array[MeshInstance3D] = []
var altura := 1.8          ## metros, ya escalada
var escala := 1.0
var vuelo := 0.0           ## altura a la que flota
var montada := false
var jugador := false
var helada := false

var _lib: AnimationLibrary
var _clips := {}
var _alias := {}
var _loco := ""
var _acc := ""
var _acc_t := 0.0
var _acc_car := 0.0        ## segundos de clip hasta el final de la carga
var _acc_imp := 0.0
var _acc_dur := 0.0
var _acc_golpe := 0.0      ## segundos reales hasta el golpe
var _acc_v := 1.0
var _acc_bucle := false
var _acc_fin := 0.0        ## segundos reales tras los que vuelve al reposo
var _muerta := false
var _golpe := 0.0
var _aura := Color(0, 0, 0, 0)
var _estado := Color(0, 0, 0, 0)
var _vivo := Vector4(0, 1, 0, 0)
var _velo := 0.0
var estudio := false       ## luz propia de vitrina en vez de la del escenario
var _alas: Array[int] = []
var _cola: Array[int] = []
var _alas_r: Array[Quaternion] = []
var _t := randf() * 10.0
var _lado := 0             ## capa activa de cada par (a/b)
var _lado_l := 0
var _mez_l := 0.0
var _mez_a := 0.0
var _peso := 0.0
var _peso_obj := 0.0
var _mueve := false
var _look := {}
var _equipo := {}
var _clase := ""
var _pendiente := 0


# ───────────────────────── montaje ─────────────────────────
static func cuerpo_de(meta: Dictionary, g: int) -> Array:
	## [nombre del cuerpo, sufijo de la malla] según el género pedido
	var h: bool = String(meta.cuerpo).begins_with("hombre")
	return [meta.cuerpo, ""] if h == (g == 0) else [meta.otro, "_b"]


## Personaje jugador. eq: pieza → [nivel visual 1–5, tinte, fuerza de la luz]; armas: [tipo, estilo 0–8, tinte].
func viste(clase: String, look: Dictionary, eq: Dictionary, arma_: Array, sec: Array) -> void:
	jugador = true
	_clase = clase
	_look = look
	_pendiente += 1
	var yo := _pendiente
	var g := int(look.get("g", 0)) & 1
	var niveles := {}
	for p in PIEZAS:
		if eq.has(p):
			niveles[int(eq[p][0])] = true
	var ref := "heroe/%s_%d" % [clase, niveles.keys()[0] if not niveles.is_empty() else 1]
	Arte.pide(Arte.rutas(ref) + Arte.rutas("anim/human"), func() -> void:
		var suf := cuerpo_de(Arte.modelo(ref).meta, g)
		var f := int(look.get("f", 0))
		var cara: int = f % 3
		@warning_ignore("integer_division")
		var barba: int = f / 3 if g == 0 else 0
		var piel := "piel/%s_%d" % [suf[0], cara]
		var h := int(look.get("h", 0)) % 9
		var pelo := "pelo/%s%d" % ["m" if g else "h", h] if h else ""     # el 0, al ras, va pintado en la piel
		var r := [piel]
		if h:
			r.append(pelo)
		if barba:
			r.append("pelo/b%d" % ((barba - 1) % 3))
		for n in niveles:
			r.append("heroe/%s_%d%s" % [clase, n, suf[1]])
			r.append("heroe/%s_%d" % [clase, n])
		if not arma_.is_empty():
			r.append("arma/%s_%d" % [arma_[0], arma_[1]])
		if not sec.is_empty():
			r.append("sec/%s_%d" % [sec[0], sec[1]])
		var q := []
		for x in r:
			q += Arte.rutas(x)
		Arte.pide(q, func() -> void:
			var tx := []
			for x in r:
				if Arte.modelo(x):
					tx += Arte.rutas_tex(Arte.modelo(x))
			Arte.pide(tx, func() -> void:
				if is_instance_valid(self) and yo == _pendiente:
					_monta_jugador(piel, pelo, barba, suf[1], eq, arma_, sec))))


func _monta_jugador(piel: String, pelo: String, barba: int, suf: String, eq: Dictionary, arma_: Array, sec: Array) -> void:
	_vacia()
	var m := Arte.modelo(piel)
	altura = m.meta.alto
	_esqueleto(m)
	var tapa := {}
	for p in PIEZAS:
		if not eq.has(p):
			continue
		var base := Arte.modelo("heroe/%s_%d" % [_clase, eq[p][0]])
		var mm := Arte.modelo("heroe/%s_%d%s" % [_clase, eq[p][0], suf])
		for k in base.meta.cubre.get(p, []):
			tapa[k] = true
		if mm.mallas.has(p):
			var tinte: Color = eq[p][1] if eq[p].size() > 1 else Color(1, 1, 1, 0)
			_malla(mm.mallas[p], mm.enlace, Arte.material(base, tinte))
	var tono: Color = TONOS[int(_look.get("s", 1)) % TONOS.size()]
	var mp := Arte.material(m, Color(1, 1, 1, 0), 1.0).duplicate() as ShaderMaterial
	var cab: Color = CABELLOS[int(_look.get("hc", 1)) % CABELLOS.size()]
	mp.set_shader_parameter("piel", tono)
	mp.set_shader_parameter("pelo", Arte.lineal(cab))
	for k in m.mallas:
		if not tapa.has(k):
			_malla(m.mallas[k], m.enlace, mp)
	var ph := Arte.modelo(pelo) if pelo != "" else null
	if ph and not tapa.has("pelo"):
		_pelo(ph, cab)
	if barba and not tapa.has("barba"):
		_pelo(Arte.modelo("pelo/b%d" % ((barba - 1) % 3)), cab)
	arma = "" if arma_.is_empty() else String(arma_[0])
	estilo = ESTILO.get(arma, "puno")
	if not sec.is_empty() and sec[0] == "escudo" and estilo in ["1m", "baston"]:
		estilo = "escudo"
	if arma != "":
		_empuna(arma_)
	if not sec.is_empty():
		_secundaria(sec)
	_dedos()
	_arbol()
	_acaba()


func _pelo(m: Modelo, c: Color) -> void:
	var mt := Arte.cabello(m, c)
	# los peinados se esculpen para la cabeza de referencia: se ajustan a la de este cuerpo
	var b: Array = Arte.modelo("piel/%s" % _nombre_piel()).meta.cabeza
	var a: Array = m.meta.cabeza
	var n := _malla(m.mallas.pelo, null, mt)
	n.skeleton = NodePath()
	var at := _anclaje("head")
	n.reparent(at, false)
	var hr := esq.get_bone_global_rest(esq.find_bone("head"))
	var e := Vector3(b[3] / a[3], b[4] / a[4], b[5] / a[5])
	n.transform = hr.affine_inverse() * Transform3D(Basis.from_scale(e), Vector3(b[0], b[1], b[2]) - e * Vector3(a[0], a[1], a[2]))


func _nombre_piel() -> String:
	return ruta


## Criatura, jefe o personaje no jugador.
func criatura(ruta_: String, alto := 0.0, tinte := Color(1, 1, 1, 0)) -> void:
	ruta = ruta_
	_pendiente += 1
	var yo := _pendiente
	Arte.pide(Arte.rutas(ruta_), func() -> void:
		var m := Arte.modelo(ruta_)
		if m == null:
			return
		var q := Arte.rutas_tex(m) + Arte.rutas("anim/" + _rig_anim(m))
		for a in m.meta.get("armas", []):
			q += Arte.rutas(_ruta_arma(a[0]))
		Arte.pide(q, func() -> void:
			var t2 := []
			for a in m.meta.get("armas", []):
				var x := Arte.modelo(_ruta_arma(a[0]))
				if x:
					t2 += Arte.rutas_tex(x)
			Arte.pide(t2, func() -> void:
				if is_instance_valid(self) and yo == _pendiente:
					_monta_criatura(m, alto, tinte))))


static func _ruta_arma(n: String) -> String:
	return ("sec/" if n.begins_with("escudo") or n.begins_with("grimorio") or n.begins_with("farol") else "arma/") + n


func _rig_anim(m: Modelo) -> String:
	if ruta.ends_with("/escorpion"):
		return "escorpion"
	if ruta.ends_with("/sekhara"):
		return "sekhara"
	return m.rig if m.rig != "" else "fijo"


func _monta_criatura(m: Modelo, alto: float, tinte: Color) -> void:
	_vacia()
	_esqueleto(m)
	var h0 := maxf(m.mallas.values()[0].get_meta("alto", m.caja.end.y), .1)
	escala = alto / h0 if alto > 0.0 else 1.0
	altura = h0 * escala
	esq.scale = Vector3.ONE * escala
	var mt := Arte.material(m, tinte)
	if altura > 3.4:
		mt.set_shader_parameter("hueco", 1.0)
	for k in m.mallas:
		if not String(k).begins_with("_"):
			_malla(m.mallas[k], m.enlace, mt)
	vuelo = m.meta.get("vuela", 0.0) * escala
	esq.position.y = vuelo
	estilo = Arte.modelos_estilo.get(ruta, PERFIL.get(m.meta.get("perfil", ""), "serpiente" if m.rig == "snake" else "bestia"))
	for a in m.meta.get("armas", []):
		var x := Arte.modelo(_ruta_arma(a[0]))
		if x:
			arma = String(a[0]).get_slice("_", 0) if String(a[0]).count("_") == 1 else String(a[0]).rsplit("_", true, 1)[0]
			_pon(x, a[1], EN_BRAZO if a[1] == "lowerarm_l" else _agarre(String(a[1]).right(1)), a[2])
	for i in esq.get_bone_count():
		var n := esq.get_bone_name(i)
		if n.begins_with("ala_"):
			_alas.append(i)
		elif n.begins_with("cola_") and rig == "human":
			_cola.append(i)
	for i in _alas + _cola:
		_alas_r.append(esq.get_bone_rest(i).basis.get_rotation_quaternion())
	if rig == "human":
		_dedos()
	_reproductor()
	_acaba()


const PERFIL := {"zombi": "zombi", "arquero": "arco", "mago": "mago", "pesado": "bruto", "guerrero": "escudo", "ballestero": "ballesta", "trasgo": "sigilo", "bruto": "guerrero", "espadachin": "sigilo", "elemental": "flota", "lancero": "baston", "arpia": "flota", "dosmanos": "2m", "espectro": "flota", "necrofago": "zombi", "duelista": "dual", "titan": "bruto", "liche": "2m", "emperatriz": "flota_mago", "reina_escorpion": "guerrero", "pnj": "pnj"}


func _vacia() -> void:
	if esq:
		remove_child(esq)
		esq.queue_free()
	if anim:
		anim.queue_free()
		anim = null
	if arbol:
		arbol.queue_free()
		arbol = null
	mallas.clear()
	_alas.clear()
	_cola.clear()
	_alas_r.clear()
	_loco = ""


func _esqueleto(m: Modelo) -> void:
	esq = m.esqueleto()
	if jugador:
		ruta = m.color.trim_prefix("res://arte/piel/").trim_suffix("_c.res")
	rig = _rig_anim(m)
	add_child(esq)


func _malla(am: Mesh, enlace: Skin, mt: Material) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = am
	n.material_override = mt
	n.skin = enlace
	esq.add_child(n)
	if enlace:
		n.skeleton = NodePath("..")
	n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	mallas.append(n)
	return n


func _anclaje(hueso: String) -> BoneAttachment3D:
	var a := esq.get_node_or_null("ancla_" + hueso) as BoneAttachment3D
	if a == null:
		a = BoneAttachment3D.new()
		a.name = "ancla_" + hueso
		esq.add_child(a)
		a.bone_name = hueso
	return a


## Altura y posición de la cabeza en el espacio de la figura (para los primeros planos).
func cabeza() -> Vector3:
	var i := esq.find_bone("head") if esq else -1
	return esq.transform * (esq.get_bone_global_pose(i) * Vector3(0, .085, 0)) if i >= 0 else Vector3(0, altura * .9, 0)


## Esconde lo que lleva en las manos y a la espalda.
func desarma(si: bool) -> void:
	if esq:
		for n in esq.get_children():
			if n is BoneAttachment3D and n.name != "ancla_head":
				(n as Node3D).visible = not si


func _agarre(lado: String) -> Transform3D:
	var s := -1.0 if lado == "r" else 1.0
	return Transform3D(EN_MANO.basis, Vector3(.032 * s, .088, .0))


func _pon(m: Modelo, hueso: String, tr: Transform3D, e := 1.0, tinte := Color(1, 1, 1, 0)) -> Node3D:
	var n := _malla(m.mallas.values()[0], null, Arte.material(m, tinte))
	n.reparent(_anclaje(hueso), false)
	n.transform = tr * Transform3D(Basis.from_scale(Vector3.ONE * e), Vector3.ZERO)
	return n


func _empuna(a: Array) -> void:
	var m := Arte.modelo("arma/%s_%d" % [a[0], a[1]])
	if m == null:
		return
	var tinte: Color = a[2] if a.size() > 2 else Color(1, 1, 1, 0)
	var mano := "hand_l" if a[0] == "arco" else "hand_r"
	_pon(m, mano, _agarre(mano.right(1)), 1.0, tinte)
	if a[0] in DOBLES:
		_pon(m, "hand_l", _agarre("l"), 1.0, tinte)


func _secundaria(s: Array) -> void:
	var m := Arte.modelo("sec/%s_%d" % [s[0], s[1]])
	if m == null:
		return
	var tinte: Color = s[2] if s.size() > 2 else Color(1, 1, 1, 0)
	var k := altura / 1.8
	match s[0]:
		"escudo":
			_pon(m, "lowerarm_l", EN_BRAZO, k, tinte)
		"carcaj":
			_en_modelo(m, "spine_03", Transform3D(Basis.from_euler(Vector3(.12, 0, -.45)), Vector3(-.06, .10, -.20) * k), tinte)
		"orbe", "runa":
			_en_modelo(m, "spine_03", Transform3D(Basis(), Vector3(.46, .42, .06) * k), tinte)
		"grimorio":
			_en_modelo(m, "pelvis", Transform3D(Basis.from_euler(Vector3(0, 1.5, 0)), Vector3(.24, -.02, .02) * k), tinte)
		_:
			_en_modelo(m, "pelvis", Transform3D(Basis.from_euler(Vector3(0, .5, 0)), Vector3(.21, .0, -.09) * k), tinte)


## Objeto sujeto a un hueso, con la colocación expresada en los ejes del modelo.
func _en_modelo(m: Modelo, hueso: String, tr: Transform3D, tinte: Color) -> void:
	var g := esq.get_bone_global_rest(esq.find_bone(hueso))
	_pon(m, hueso, g.affine_inverse() * Transform3D(tr.basis, g.origin + tr.origin), 1.0, tinte)


func _dedos() -> void:
	var p := "garra"
	if jugador or arma != "":
		p = "puno"
	for lado in ["l", "r"]:
		var q := p
		if jugador and lado == "l" and estilo in ["1m"]:
			q = "relajada"
		var d := Arte.postura(q)
		for h in d:
			if String(h).ends_with("_" + lado):
				var i := esq.find_bone(h)
				if i >= 0:
					esq.set_bone_pose_rotation(i, Quaternion(d[h][0], d[h][1], d[h][2], d[h][3]))


func _acaba() -> void:
	montada = true
	_aplica()
	loco("idle")
	lista.emit()


# ───────────────────────── animación ─────────────────────────
func _prepara_lib() -> void:
	_lib = Arte.animaciones(rig)
	_clips = _lib.get_meta("clips")
	_alias = _lib.get_meta("alias")


func _reproductor() -> void:
	_prepara_lib()
	anim = AnimationPlayer.new()
	anim.add_animation_library("", _lib)
	anim.root_node = NodePath("..")
	add_child(anim)


## Clip real para un nombre: primero la variante del estilo, luego el sinónimo.
func clip(n: String) -> String:
	for x in [n + "__" + estilo, n]:
		if _clips.has(x):
			return x
		if _alias.has(x):
			return clip_de(_alias[x])
	return ""


func clip_de(n: String) -> String:
	return n if _clips.has(n) else (clip_de(_alias[n]) if _alias.has(n) else "")


func _loco_clip(n: String) -> String:
	var e: Dictionary = Arte.estilos.get(estilo, {})
	var x := String(e.get(n, e.get("corre" if n in ["rapido", "camina"] else n, n))).replace("@", "__")
	var r := clip_de(x)
	return r if r != "" else clip_de("idle")


## Movimiento de base: idle, calma, camina, corre, rapido. `vel` en m/s reales.
func loco(n: String, vel := 0.0) -> void:
	if not montada or _muerta:
		return
	var c := _loco_clip(n)
	var v: float = _clips[c].vel * (esq.motion_scale if esq.motion_scale > 0 else 1.0) * escala
	var k := clampf(vel / v, .55, 2.4) if v > .05 and vel > .05 else 1.0
	if n == "idle" and escala > 2.2:
		k = clampf(1.0 / sqrt(escala / 2.2), .55, 1.0)
	_mueve = n != "idle" and n != "calma"
	if arbol:
		_loco_arbol(c, k)
		return
	if _acc != "":
		_loco = c
		_acc_v = k
		return
	if _loco != c or not anim.is_playing():
		_loco = c
		anim.play(c, .18)
	anim.speed_scale = k


## Acción con aviso: `golpe` = segundos hasta el impacto; `resto` = recuperación tras él.
func accion(n: String, golpe := -1.0, resto := -1.0, bucle := false) -> bool:
	if not montada or _muerta:
		return false
	var c := clip(n)
	if c == "":
		c = clip("cast_a")
	if c == "":
		return false
	var i: Dictionary = _clips[c]
	_acc = c
	_acc_t = 0.0
	_acc_dur = i.dur
	_acc_imp = i.get("imp", i.dur * .4)
	_acc_car = i.get("car", _acc_imp * .5)
	_acc_golpe = golpe if golpe >= 0.0 else _acc_imp
	_acc_bucle = bucle or i.ciclo
	_acc_fin = INF if _acc_bucle and resto < 0 else _acc_golpe + (resto if resto >= 0.0 else i.dur - _acc_imp)
	var mez := .10 if golpe < 0 or golpe > .15 else .05
	if arbol:
		_acc_arbol(c)
	else:
		anim.play(c, mez)
		anim.seek(0.0, true)
	_ritmo()
	return true


## Reparte el tiempo: la preparación se estira o encoge y el golpe conserva su velocidad natural.
func _ritmo() -> float:
	if _acc_bucle:
		return 1.0
	var natural := _acc_imp - _acc_car
	if _acc_t < _acc_golpe:
		if _acc_golpe <= natural + .02:
			return _acc_imp / maxf(_acc_golpe, .03)
		if _acc_t < _acc_golpe - natural:
			return _acc_car / maxf(_acc_golpe - natural, .03)
		return 1.0
	var queda := _acc_fin - _acc_golpe
	var clip_q := _acc_dur - _acc_imp
	return clampf(clip_q / maxf(queda, .05), .5, 2.6)


func detiene(mez := .15) -> void:
	if _acc == "":
		return
	_acc = ""
	_peso_obj = 0.0
	if anim and not arbol and not _muerta:
		anim.play(_loco if _loco != "" else clip_de("idle"), mez)
		anim.speed_scale = _acc_v


func ocupada() -> bool:
	return _acc != ""


## Detiene la animación en seco (hielo, piedra).
func congela(si: bool) -> void:
	if not montada or helada == si:
		return
	helada = si
	if arbol:
		arbol.active = not si
	elif anim:
		if si:
			anim.pause()
		else:
			anim.play()


func muere() -> void:
	if not montada or _muerta:
		return
	_acc = ""
	var e: Dictionary = Arte.estilos.get(estilo, {})
	var c := clip_de(String(e.get("muere", "muere")).replace("@", "__"))
	if c == "":
		c = clip_de("muere")
	_muerta = true
	if arbol:
		_acc_arbol(c)
		_peso_obj = 1.0
		_mueve = false
	elif c != "":
		anim.speed_scale = 1.0 if escala < 2.2 else .8
		anim.play(c, .12)
	if vuelo > 0.0:
		create_tween().tween_property(esq, "position:y", 0.0, .5).set_ease(Tween.EASE_IN).set_trans(Tween.TRANS_QUAD)


func revive() -> void:
	_muerta = false
	_acc = ""
	_peso_obj = 0.0
	_vivo.z = 0.0
	if esq == null:  # aún se está cargando: nacerá ya en pie
		return
	esq.position.y = vuelo
	_aplica()
	if jugador:
		accion("reanima")
	loco("idle")


## Encogimiento por daño (solo si no está haciendo otra cosa).
func dolor(fuerte := false) -> void:
	_golpe = 1.0 if fuerte else .7
	if _acc == "" and not _muerta and montada and (fuerte or randf() < .35):
		accion("dano")


func _process(d: float) -> void:
	if not montada:
		return
	if _golpe > 0.0:
		_golpe = maxf(0.0, _golpe - d * 6.5)
		_vivo.x = _golpe * _golpe
		_aplica_vivo()
	if helada:
		return
	_t += d
	if _acc != "":
		_acc_t += d
		var k := _ritmo()
		if arbol:
			_ritmo_arbol(k)
		else:
			anim.speed_scale = k
		if _acc_t >= _acc_fin or (not _acc_bucle and not arbol and not anim.is_playing()):
			detiene()
	if arbol:
		_paso_arbol(d)
	if not _alas.is_empty():
		_aletea()
	if not _cola.is_empty():
		_colea()


func _aletea() -> void:
	var f := 5.2 if vuelo > .01 else 1.3
	var a := .50 if vuelo > .01 else .07
	if _muerta:
		a = .02
	for k in _alas.size():
		var n := esq.get_bone_name(_alas[k])
		var s := 1.0 if n.ends_with("_l") else -1.0
		var i := int(n.get_slice("_", 1))
		var g := sin(_t * f - i * .75) * a * (.6 if i == 1 else .85) + (.12 if vuelo > .01 else 0.0)
		_gira_modelo(_alas[k], _alas_r[k], Vector3(0, 0, 1), g * s)


func _colea() -> void:
	for k in _cola.size():
		_gira_modelo(_cola[k], _alas_r[_alas.size() + k], Vector3.UP, sin(_t * 2.1 - k * .8) * .16)


## Giro alrededor de un eje del modelo sobre la postura de reposo.
func _gira_modelo(h: int, r: Quaternion, eje: Vector3, ang: float) -> void:
	var p := esq.get_bone_parent(h)
	var q := esq.get_bone_global_rest(p).basis.get_rotation_quaternion() if p >= 0 else Quaternion.IDENTITY
	esq.set_bone_pose_rotation(h, q.inverse() * Quaternion(eje, ang) * q * r)


# ── árbol de los jugadores: dos pistas de paso y dos de acción; tronco y piernas se mezclan por separado ──
const PISTAS := {"mez_l": ["la", "lb"], "mez_a": ["a", "b"], "mez_p": ["pa", "pb"]}
static var _abajo: Array = []


func _arbol() -> void:
	_prepara_lib()
	anim = AnimationPlayer.new()
	anim.name = "Reproductor"
	anim.add_animation_library("", _lib)
	anim.root_node = NodePath("..")
	add_child(anim)
	var b := AnimationNodeBlendTree.new()
	for mz in PISTAS:
		var x := AnimationNodeBlend2.new()
		x.sync = true
		b.add_node(mz, x)
		for i in 2:
			var l: String = PISTAS[mz][i]
			var n := AnimationNodeAnimation.new()
			n.animation = clip_de("idle")
			b.add_node("clip_" + l, n)
			b.add_node("ini_" + l, AnimationNodeTimeSeek.new())
			b.add_node("esc_" + l, AnimationNodeTimeScale.new())
			b.connect_node("ini_" + l, 0, "clip_" + l)
			b.connect_node("esc_" + l, 0, "ini_" + l)
			b.connect_node(mz, i, "esc_" + l)
	if _abajo.is_empty():
		for i in esq.get_bone_count():
			if not ARRIBA.has(esq.get_bone_name(i)):
				_abajo.append(esq.get_bone_name(i))
	for par in [["arriba", "mez_l", "mez_a", ARRIBA], ["todo", "arriba", "mez_p", _abajo]]:
		var x := AnimationNodeBlend2.new()
		x.sync = true
		x.filter_enabled = true
		for h in par[3]:
			x.set_filter_path(NodePath("Esqueleto:" + h), true)
		b.add_node(par[0], x)
		b.connect_node(par[0], 0, par[1])
		b.connect_node(par[0], 1, par[2])
	b.connect_node("output", 0, "todo")
	arbol = AnimationTree.new()
	arbol.tree_root = b
	arbol.root_node = NodePath("..")
	arbol.anim_player = NodePath("../Reproductor")
	add_child(arbol)
	arbol.active = true
	_lado = 0
	_lado_l = 0
	_mez_l = 0.0
	_mez_a = 0.0
	_piernas = 1.0


var _piernas := 1.0        ## 1 = la acción mueve también las piernas


func _pista(l: String, c: String) -> void:
	(arbol.tree_root.get_node("clip_" + l) as AnimationNodeAnimation).animation = c
	arbol.set("parameters/ini_%s/seek_request" % l, 0.0)


func _loco_arbol(c: String, k: float) -> void:
	if _loco != c:
		_loco = c
		_lado_l = 1 - _lado_l
		_pista(PISTAS.mez_l[_lado_l], c)
	arbol.set("parameters/esc_%s/scale" % PISTAS.mez_l[_lado_l], k)


func _acc_arbol(c: String) -> void:
	_lado = 1 - _lado
	for mz in ["mez_a", "mez_p"]:
		_pista(PISTAS[mz][_lado], c)
	_ritmo_arbol(1.0)
	if _peso < .05:
		_mez_a = float(_lado)
	_peso_obj = 1.0


func _ritmo_arbol(k: float) -> void:
	for mz in ["mez_a", "mez_p"]:
		arbol.set("parameters/esc_%s/scale" % PISTAS[mz][_lado], k)


func _paso_arbol(d: float) -> void:
	_mez_l = move_toward(_mez_l, float(_lado_l), d / .14)
	_mez_a = move_toward(_mez_a, float(_lado), d / .08)
	_peso = move_toward(_peso, _peso_obj, d / (.07 if _peso_obj > .5 else .16))
	_piernas = move_toward(_piernas, 0.0 if _mueve and not _muerta else 1.0, d / .12)
	var a := smoothstep(0.0, 1.0, _mez_a)
	var p := smoothstep(0.0, 1.0, _peso)
	arbol.set("parameters/mez_l/blend_amount", smoothstep(0.0, 1.0, _mez_l))
	arbol.set("parameters/mez_a/blend_amount", a)
	arbol.set("parameters/mez_p/blend_amount", a)
	arbol.set("parameters/arriba/blend_amount", p)
	arbol.set("parameters/todo/blend_amount", p * _piernas)


# ───────────────────────── aspecto ─────────────────────────
func pon_aura(c: Color) -> void:
	_aura = c
	_aplica()


func pon_estado(c: Color) -> void:
	_estado = c
	_aplica()


func brillo(k: float) -> void:
	_vivo.y = k
	_aplica_vivo()


func disuelve(k: float) -> void:
	_vivo.z = k
	_aplica_vivo()


func oscurece(k: float) -> void:
	_vivo.w = k
	_aplica_vivo()


## Transparencia por trama: 0 visible, 1 invisible.
func vela(k: float) -> void:
	_velo = k
	for m in mallas:
		m.set_instance_shader_parameter("velado", Vector2(k, 1.0 if estudio else 0.0))


func _aplica() -> void:
	for m in mallas:
		m.set_instance_shader_parameter("velado", Vector2(_velo, 1.0 if estudio else 0.0))
		m.set_instance_shader_parameter("aura", _aura)
		m.set_instance_shader_parameter("estado", _estado)
	_aplica_vivo()


func _aplica_vivo() -> void:
	for m in mallas:
		m.set_instance_shader_parameter("vivo", _vivo)
