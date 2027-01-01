class_name Objeto
extends Node3D
## Objeto con el que se puede interactuar: personajes, cofres, altares, palancas, secretos…

const COLOR_COFRE := {"madera": Color(1, .85, .55), "hierro": Color(.75, .85, 1), "oro": Color(1, .82, .3), "eclipse": Color(.75, .4, 1), "secreto": Color(.4, 1, .8), "semanal": Color(.5, .75, 1), "temporada": Color(1, .5, .7), "rango": Color(1, .4, .3)}
const DE_REGION := {"bosque": Color(.55, .85, .35), "montanas": Color(.65, .75, .95), "desierto": Color(1, .75, .35), "pantanos": Color(.5, .9, .4), "congelado": Color(.55, .85, 1), "muertos": Color(.65, .5, .95), "dragon": Color(1, .4, .2), "eclipse": Color(.7, .4, 1)}
const PLANTA := ["bosque", "pantanos"]
## Sin nombre flotante ni botón: solo decoran o avisan.
const MUDOS := ["trampa"]
const ORIENTADO := ["npc", "mazmorra", "arena", "altar", "mundial", "portal", "cofre", "escalera", "salida"]

static var _mats := {}

var id := 0
var k := ""
var st := 0
var on := true
var nombre := ""
var espera := 0.0          ## segundos que hay que mantener pulsado
var clave := ""
var radio := 1.0
var n := 0
var srv := Vector2.ZERO
var tema := ""
var fig: Figura
var sube := 2.0            ## altura del rótulo
var visto := false         ## el héroe ya se acercó (saludo)

var _efx: Efectos
var _p := {}               ## nombre → pieza
var _fx := []
var _t := randf() * 10.0
var _abre := 0.0
var _st_v := 0.0
var _luz: Array = []


static func material(m: Modelo) -> ShaderMaterial:
	if not _mats.has(m.color):
		var s := ShaderMaterial.new()
		s.shader = preload("res://sombreadores/pieza.gdshader")
		s.set_shader_parameter("color", Arte.textura(m.color))
		s.set_shader_parameter("pack", Arte.textura(m.pack))
		_mats[m.color] = s
	return _mats[m.color]


static func pieza(nom: String, grupo := "mundo/comun") -> MeshInstance3D:
	var m := Arte.modelo(grupo)
	var mi := MeshInstance3D.new()
	if m == null or not m.mallas.has(nom):
		return mi
	mi.mesh = m.mallas[nom]
	mi.material_override = material(m)
	mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	var pv: Variant = m.meta[nom].get("pivote")
	if pv is Array:
		mi.position = Vector3(pv[0], pv[1], pv[2])
	return mi


func _pon(nom: String, e := 1.0) -> MeshInstance3D:
	var mi := pieza(nom)
	if e != 1.0:
		mi.scale = Vector3.ONE * e
		mi.position *= e
	add_child(mi)
	_p[nom] = mi
	return mi


func monta(a: Array, efx: Efectos, tm: String, altura: float) -> void:
	_efx = efx
	tema = tm
	id = int(a[0])
	k = a[1]
	srv = Vector2(a[2], a[3])
	espera = a[7]
	radio = a[9]
	n = int(a[10])
	name = "o%d" % id
	position = Vector3(srv.x, altura, srv.y)
	clave = a[8]
	nombre = a[6]
	st = int(a[4])
	on = int(a[5]) == 1
	# de frente a la cámara, con un punto de variedad
	rotation.y = PI / 4 + (0.0 if k in ORIENTADO else float(id % 7 - 3) * .22)
	match k:
		"npc":
			var d: Dictionary = Datos.npcs.get(clave, {})
			fig = Figura.new()
			add_child(fig)
			fig.criatura("pnj/" + String(d.get("model", "guardia")))
			sube = 2.35
		"cofre":
			var c := "cofre_" + (clave if COLOR_COFRE.has(clave) else "madera")
			_pon(c, 1.15)
			_pon(c + "_tapa", 1.15)
			sube = 1.5
			if on and clave != "madera":
				_fx.append(_efx.chispas(Vector3(0, .3, 0), 8, COLOR_COFRE.get(clave, Color.WHITE), 1.6, {"dib": 4, "modo": 1, "v": .8, "g": 0, "t": .10, "r": .7, "bucle": true}, self))
		"mazmorra", "arena", "altar", "mundial", "santuario":
			_pon(k, 1.15 if k != "mundial" else 1.3)
			sube = {"mazmorra": 4.6, "arena": 4.9, "altar": 2.6, "mundial": 5.8, "santuario": 2.9}[k]
			var c: Color = {"mazmorra": Color(.5, .7, 1), "arena": Color(1, .5, .25), "altar": Color(1, .35, .3), "mundial": Color(.7, .45, 1), "santuario": Color(1, .85, .5)}[k]
			_fx.append(_efx.chispas(Vector3(0, .4, 0), 16, c, 2.2, {"dib": 0, "modo": 5, "v": 1.4, "g": 1.6, "t": .16, "r": 1.0 if k != "mundial" else 1.9, "bucle": true, "c2": c.darkened(.4)}, self))
		"nodo":
			_pon("nodo_planta" if clave in PLANTA else "nodo_mena", 1.25)
			sube = 1.7
			var c: Color = DE_REGION.get(clave, Color.WHITE)
			_fx.append(_efx.chispas(Vector3(0, .5, 0), 8, c, 1.4, {"dib": 4, "modo": 5, "v": .6, "g": .9, "t": .12, "r": .7, "bucle": true}, self))
		"suceso":
			_pon("suceso", 1.2)
			sube = 3.9
		"portal", "salida":
			_pon("portal")
			_velo("portal_velo", Color(.6, .45, 1) if k == "portal" else Color(.45, .75, 1))
			sube = 4.0
		"hoguera":
			_pon("hoguera", 1.1)
			_fx.append(_efx.chispas(Vector3(0, .45, 0), 16, Color(1, .62, .2), .9, {"dib": 0, "modo": 1, "v": 1.9, "g": 0, "t": .42, "r": .28, "bucle": true, "c2": Color(.9, .15, .03)}, self))
			_fx.append(_efx.chispas(Vector3(0, .6, 0), 8, Color(1, .7, .3), 1.8, {"dib": 1, "modo": 1, "v": 1.9, "g": 0, "t": .035, "r": .3, "bucle": true, "c2": Color(1, .3, .1)}, self))
			sube = 2.5
		"jaula":
			_pon("jaula")
			fig = Figura.new()
			add_child(fig)
			fig.criatura("pnj/" + ["guia", "mercader", "anciano", "nomada_amiga"][id % 4])
			sube = 3.0
		"oro":
			_pon("oro" if id % 3 else "saco", 1.3)
			sube = 1.0
			_fx.append(_efx.chispas(Vector3(0, .2, 0), 8, Color(1, .85, .4), 1.3, {"dib": 4, "modo": 1, "v": .5, "g": 0, "t": .10, "r": .4, "bucle": true}, self))
		"llave":
			_pon("llave", 1.5)
			sube = 1.8
			_fx.append(_efx.chispas(Vector3(0, .5, 0), 8, Color(1, .85, .4), 1.3, {"dib": 4, "modo": 5, "v": .8, "g": .5, "t": .14, "r": .5, "bucle": true}, self))
		"valvula":
			_pon("valvula", 1.4)
			_pon("valvula_rueda", 1.4)
			sube = 1.9
		"trampa":
			_pon("trampa")
			_pon("trampa_puas").position.y = -.75
			rotation.y = 0.0
		"palanca":
			_pon("palanca", 1.4)
			_pon("palanca_brazo", 1.4)
			sube = 1.7
		"respiradero":
			_pon("respiradero")
			sube = 1.5
		"vela":
			_pon("cirio", 1.2)
			sube = 2.2
		"brasero":
			_pon("brasero", 1.2)
			sube = 2.2
		"lampara":
			_pon("lampara", 1.1)
			sube = 2.8
		"astro":
			_pon("astro", 1.2)
			for x in ["astro_sol", "astro_luna", "astro_estrella", "astro_eclipse"]:
				_pon(x, 1.2)
			rotation.y = PI / 4
			sube = 3.4
		"escalera":
			_pon("escalera")
			sube = 1.8
			_fx.append(_efx.chispas(Vector3(0, .1, 0), 16, Color(.6, .75, 1), 1.8, {"dib": 0, "modo": 1, "v": 1.2, "g": 0, "t": .16, "r": 1.0, "bucle": true}, self))
		"secreto":
			_secreto()
	estado(st, on, clave, true)


func _velo(nom: String, c: Color) -> void:
	var v := _pon(nom)
	var m := ShaderMaterial.new()
	m.shader = preload("res://sombreadores/velo.gdshader")
	v.material_override = m
	v.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	v.set_instance_shader_parameter("color", c)


func _secreto() -> void:
	var o: String = Datos.secretos.get(clave, {}).get("obj", "")
	if o == "estandarte":
		o = "pendon"
	var m := Arte.modelo("mundo/comun")
	if m and m.mallas.has(o):
		_pon(o, 1.35 if o in ["pagina", "perla", "luciernaga"] else 1.0)
		sube = maxf(1.2, m.meta[o].caja[4] + .7)
	var c := Color(.6, 1, .85)
	if o == "luciernaga":
		c = Color(.85, 1, .45)
		_p[o].position.y = 1.0
		sube = 2.0
	_fx.append(_efx.chispas(Vector3(0, .6, 0), 8, c, 2.0, {"dib": 4, "modo": 5, "v": .5, "g": .8, "t": .09, "r": .7, "bucle": true}, self))


## Cambia de estado con su animación.
func estado(s: int, activo: bool, cl: String, inicio := false) -> void:
	var antes := on
	var st0 := st
	st = s
	on = activo
	clave = cl
	match k:
		"cofre":
			if not on and (antes or inicio):
				_abre = 1.0 if inicio else .001
				_limpia_fx()
				if not inicio:
					var c: Color = COLOR_COFRE.get(clave, Color.WHITE)
					_efx.chispas(position + Vector3(0, .7, 0), 30, c, 1.1, {"dib": 4, "v": 4.5, "g": 5, "t": .16, "ab": .6})
					_efx.columna(position, c, .7, 5, .9)
					_efx.luz(position, c, 7, .9, .7)
		"vela":  # las del ritual arden desde el principio: hay que apagarlas
			if st == 0 and _fx.is_empty():
				_fx.append(_efx.chispas(Vector3(0, 1.5, 0), 12, Color(.72, .45, 1), .7, {"dib": 0, "modo": 1, "v": 1.2, "g": 0, "t": .28, "r": .13, "bucle": true, "c2": Color(.35, .08, .8)}, self))
			elif st != 0:
				_limpia_fx()
				if antes and not inicio:
					_efx.chispas(position + Vector3(0, 1.5, 0), 10, Color(.5, .48, .55, .7), 1.1, {"dib": 3, "modo": 1, "v": .9, "g": 0, "t": .5, "r": .15, "humo": .5})
		"brasero":
			_enciende(st == 1, Vector3(0, 1.15, 0), 1.5)
		"lampara":
			_enciende(st == 1, Vector3(.33, 1.75, 0), .7)
		"respiradero":
			if on and st == 0 and _fx.is_empty():
				_fx.append(_efx.chispas(Vector3(0, .2, 0), 16, Color(.55, .9, .3, .8), 1.7, {"dib": 3, "modo": 1, "v": 1.3, "g": 0, "t": .8, "r": .5, "bucle": true, "humo": .45, "c2": Color(.25, .4, .1)}, self))
			elif not on or st != 0:
				_limpia_fx()
		"santuario", "nodo", "altar", "mundial":
			if not on:
				_limpia_fx()
			_apaga(0.0 if on else 1.0)
			if antes and not on and not inicio:
				_efx.chispas(position + Vector3(0, 1.2, 0), 26, Color(1, .88, .5) if k == "santuario" else DE_REGION.get(clave, Color.WHITE), .9, {"dib": 4 if k == "santuario" else 2, "v": 3.5, "g": 4, "t": .14})
		"suceso":
			if on and st == 1 and _luz.is_empty():
				var a := _efx.zona(Efectos.CIRCULO, Vector3.ZERO, 0, 6.0, 0, 0, Color(1, .75, .3, .7), Efectos.REFUGIO, 9999, true, self)
				_luz.append(a)
			elif (not on or st != 1) and not _luz.is_empty():
				for x in _luz:
					_efx.quita(x)
				_luz.clear()
			visible = on
		"llave", "oro", "jaula", "secreto":
			if antes and not on and not inicio:
				_efx.chispas(position + Vector3(0, .8, 0), 20, Color(1, .88, .5), .8, {"dib": 4, "v": 3.5, "g": 3, "t": .15})
			var q := on or (k == "secreto" and _p.keys().any(func(x: String) -> bool: return not x in ["pagina", "perla", "luciernaga"] and not x.begins_with("muro_")))
			visible = q
			if k == "secreto":
				_apaga(0.0 if on else .8)
				if not on:
					_limpia_fx()
		"astro":
			for i in 4:
				var x: MeshInstance3D = _p[["astro_sol", "astro_luna", "astro_estrella", "astro_eclipse"][i]]
				x.visible = i == st
			var meta := int(clave.get_slice(":", 1)) if clave.begins_with("meta:") else -1
			if meta >= 0 and not _p.has("meta"):
				var g := pieza(["astro_sol", "astro_luna", "astro_estrella", "astro_eclipse"][meta])
				g.position = Vector3(0, 2.75, 0)
				g.scale = Vector3.ONE * .8
				add_child(g)
				_p["meta"] = g
				g.set_instance_shader_parameter("aura", Color(1, .8, .35, 1))
			if st0 != st and not inicio:
				_efx.chispas(position + Vector3(0, 1.7, 0), 14, Color(.7, .8, 1), .5, {"dib": 4, "v": 2.5, "g": 0, "t": .12})
		"hoguera":
			pass
		"portal", "salida", "escalera":
			visible = on


func _enciende(si: bool, p: Vector3, e: float) -> void:
	if si and _fx.is_empty():
		_fx.append(_efx.chispas(p, 12, Color(1, .68, .25), .7, {"dib": 0, "modo": 1, "v": 1.2 * e, "g": 0, "t": .26 * e, "r": .13 * e, "bucle": true, "c2": Color(.9, .2, .04)}, self))
		_efx.luz(position, Color(1, .7, .3), 6, .6, .5)
	elif not si:
		_limpia_fx()


func _limpia_fx() -> void:
	for x in _fx:
		_efx.quita(x)
	_fx.clear()


func _apaga(v: float) -> void:
	for x in _p:
		_p[x].set_instance_shader_parameter("apaga", v)


## Resalte cuando se puede usar.
func resalta(v: float) -> void:
	for x in _p:
		if _p[x].material_override and x != "meta":
			_p[x].set_instance_shader_parameter("aura", Color(1, .85, .5, v))
	if fig:
		fig.pon_aura(Color(1, .85, .5, v))


func _process(d: float) -> void:
	if not visible:
		return
	_t += d
	match k:
		"cofre":
			if _abre > 0.0:
				_abre = minf(1.0, _abre + d * 2.6)
				for x in _p:
					if x.ends_with("_tapa"):
						_p[x].rotation.x = -1.95 * (1.0 - pow(1.0 - _abre, 3.0))
		"llave":
			_p.llave.rotation.y = _t * 2.0
			_p.llave.position.y = .25 + sin(_t * 2.2) * .12
		"trampa":
			_st_v = move_toward(_st_v, 1.0 if st == 1 else 0.0, d * (9.0 if st == 1 else 2.5))
			_p.trampa_puas.position.y = lerpf(-.75, .02, _st_v)
		"palanca":
			_st_v = move_toward(_st_v, 1.0 if st == 1 or not on else 0.0, d * 4.0)
			_p.palanca_brazo.rotation.z = lerpf(.7, -.7, _st_v)
		"valvula":
			_st_v = move_toward(_st_v, 1.0 if st == 1 or not on else 0.0, d * 1.2)
			_p.valvula_rueda.rotation.z = _st_v * 9.0
		"secreto":
			for x in ["pagina", "perla", "luciernaga"]:
				if _p.has(x):
					_p[x].rotation.y = _t * 1.4
					_p[x].position.y = (1.1 if x == "luciernaga" else .35) + sin(_t * 1.8) * .14
		"astro":
			if _p.has("meta"):
				_p.meta.position.y = 2.75 + sin(_t * 2.0) * .06


func _exit_tree() -> void:
	_limpia_fx()
	for x in _luz:
		_efx.quita(x)
	_luz.clear()


# ───────────────────────── puertas de mazmorra ─────────────────────────
class Puerta extends Node3D:
	var cerrada := true
	var tipo := ""
	var _k := 1.0
	var _efx: Efectos

	func monta(d: Dictionary, tema: String, efx: Efectos) -> void:
		_efx = efx
		tipo = d.k
		cerrada = d.c
		_k = 1.0 if cerrada else 0.0
		var largo := maxf(d.w, d.h)
		var horiz: bool = d.w >= d.h
		position = Vector3(d.x + d.w / 2.0, 0, d.y + d.h / 2.0)
		rotation.y = 0.0 if horiz else PI / 2
		var nom := tipo
		if tipo == "muro":
			nom = "muro_" + {"cueva_hielo": "hielo", "palacio": "hielo", "cripta_hielo": "hielo", "tumba": "arena", "cueva_arena": "arena", "templo": "arena", "mina": "mena", "volcan": "obsidiana", "forja": "obsidiana", "cueva_bosque": "raices", "cueva_pantano": "raices", "cielo": "vacio", "observatorio": "vacio"}.get(tema, "piedra")
		var cuantos := maxi(1, roundi(largo / 3.0))
		for i in cuantos:
			var p := Objeto.pieza(nom)
			p.position.x = (i - (cuantos - 1) / 2.0) * largo / cuantos
			p.scale = Vector3(largo / cuantos / 3.0, 1.0, 1.0)
			add_child(p)
		_pinta()

	func pon(c: bool) -> void:
		if c == cerrada:
			return
		cerrada = c
		if not c:
			if tipo == "muro":
				_efx.estallido(0, position, 2.2)
				_efx.brota("roca", range(9).map(func(_i: int) -> Array: return [position + Vector3(randf_range(-2, 2), 0, randf_range(-2, 2)), randf_range(.5, 1.0), 0.0]), Color(.9, .85, .8), 1.0, .8)
				_efx.tiembla.emit(.6)
			elif tipo == "sello":
				_efx.chispas(position + Vector3(0, 1.5, 0), 40, Color(.75, .55, 1), 1.0, {"dib": 0, "v": 5, "g": 0, "t": .3, "r": 1.4})
				_efx.luz(position, Color(.7, .45, 1), 9, .9, .8)

	func _process(d: float) -> void:
		var o := 1.0 if cerrada else 0.0
		if _k != o:
			_k = move_toward(_k, o, d * (1.4 if tipo != "muro" else 9.0))
			_pinta()

	func _pinta() -> void:
		visible = _k > .001
		for h in get_children():
			h.position.y = -3.0 * (1.0 - _k) if tipo != "muro" else 0.0
