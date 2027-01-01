extends Node3D
## Láminas de carga: el grupo ante el jefe de cada región, con los modelos y los escenarios del propio juego.
##   lugar.tscn -- <mapa.json de la sala del jefe> <salida.png> <jefe> [op=valor…]   (necesita --fixed-fps)

## Cada clase: aspecto [género, piel, peinado, color, rostro], nivel de la armadura, arma, accesorio y si lleva yelmo
const GENTE := {
	"barbaro": [[0, 1, 4, 6, 7], 4, ["gran_hacha", 6], ["trofeo", 5], false],
	"caballero": [[0, 1, 1, 1, 0], 3, ["espada", 8], ["escudo", 2], true],
	"asesino": [[1, 1, 2, 0, 1], 5, ["dagas", 7], ["veneno", 4], true],
	"mago": [[1, 1, 6, 7, 0], 4, ["baston", 4], ["orbe", 7], false],
	"cazador": [[1, 2, 3, 6, 0], 4, ["arco", 8], ["carcaj", 2], false],
	"paladin": [[1, 0, 8, 4, 0], 4, ["maza", 8], ["escudo", 1], false],
	"nigromante": [[0, 6, 5, 0, 1], 5, ["guadana", 5], ["grimorio", 5], true],
	"druida": [[1, 3, 6, 2, 0], 4, ["baston", 3], ["totem", 3], false],
	"forjarrunas": [[0, 4, 7, 0, 3], 4, ["gran_martillo", 6], ["runa", 6], false],
	"segador": [[1, 0, 1, 7, 2], 5, ["guadana", 7], ["farol", 7], true],
}
const GRUPO := {
	"bosque": ["barbaro", "caballero", "mago", "cazador"],
	"montanas": ["forjarrunas", "paladin", "barbaro", "asesino"],
	"desierto": ["cazador", "caballero", "segador", "mago"],
	"pantanos": ["druida", "asesino", "caballero", "cazador"],
	"congelado": ["barbaro", "paladin", "mago", "cazador"],
	"muertos": ["nigromante", "paladin", "asesino", "forjarrunas"],
	"dragon": ["barbaro", "caballero", "mago", "cazador"],
	"eclipse": ["segador", "caballero", "paladin", "nigromante"],
}

## Cielo de cada región: horizonte, alto, astro [color, radio, halo, x, y, eclipse], nubes [color, cantidad], montes [alto, oscuridad], estrellas, aurora
const CIELO := {
	"bosque": {"hor": "#6f8078", "alto": "#1b2d3f", "astro": ["#ff9a55", .095, .7, -.38, .26, 0.0], "nubes": ["#8a6a58", .55], "montes": [.13, .55], "estrellas": .35, "aurora": 0.0},
	"montanas": {"hor": "#8a95a8", "alto": "#1b2740", "astro": ["#ffe9c8", .05, .8, .44, .25, 0.0], "nubes": ["#59647c", .95], "montes": [.34, .6], "estrellas": 0.0, "aurora": 0.0},
	"desierto": {"hor": "#e0a05a", "alto": "#5a2c33", "astro": ["#ffd27a", .10, 1.0, .36, .25, 1.0], "nubes": ["#f0b070", .35], "montes": [.12, .45], "estrellas": 0.0, "aurora": 0.0},
	"pantanos": {"hor": "#55705a", "alto": "#0c1a1c", "astro": ["#cfe8a0", .08, .7, -.42, .25, 0.0], "nubes": ["#4f6a58", .8], "montes": [.07, .5], "estrellas": .15, "aurora": 0.0},
	"congelado": {"hor": "#8fb4d6", "alto": "#0b1838", "astro": ["#e8f4ff", .055, .5, .48, .28, 0.0], "nubes": ["#9fc0e0", .3], "montes": [.30, .5], "estrellas": 1.0, "aurora": 1.0},
	"muertos": {"hor": "#5f5a80", "alto": "#120e24", "astro": ["#e6dcff", .115, .7, .38, .25, 0.0], "nubes": ["#5a5078", .75], "montes": [.10, .6], "estrellas": .4, "aurora": 0.0},
	"dragon": {"hor": "#b8482a", "alto": "#1c0808", "astro": ["#ffb060", .07, 1.0, -.44, .25, 0.0], "nubes": ["#3a1512", 1.0], "montes": [.32, .75], "estrellas": 0.0, "aurora": 0.0},
	"eclipse": {"hor": "#6a3f8c", "alto": "#07040f", "astro": ["#ffb0e0", .20, 1.3, 0.0, .22, 1.0], "nubes": ["#4a2a68", .5], "montes": [.20, .7], "estrellas": 1.0, "aurora": 0.0},
}

const PINTA := """shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled, cull_disabled;
uniform vec3 hor; uniform vec3 alto; uniform vec3 astro; uniform vec4 forma; uniform float eclipse; uniform float radio;
uniform vec3 nube; uniform float nubes; uniform vec2 montes; uniform float estrellas; uniform float aurora; uniform float centro; uniform float base;
varying vec3 d;
float h(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
float fb(vec2 p){ float s = 0.0, a = .5; for (int i = 0; i < 6; i++) { s += a * n(p); p = p * 2.03 + 17.1; a *= .5; } return s; }
void vertex(){ d = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz - (INV_VIEW_MATRIX * vec4(0, 0, 0, 1)).xyz; }
void fragment(){
	vec3 r = normalize(d); float e = r.y - base; float az = atan(r.z, r.x) - centro; az = mod(az + PI, TAU) - PI;
	vec2 p = vec2(az, e);
	vec3 c = mix(hor, alto, pow(clamp(e / .62, 0.0, 1.0), .72));
	vec2 q = p - forma.xy; float l = length(q);
	c += astro * forma.z * (.22 * exp(-l * 3.4) + .30 * exp(-l * 12.0));
	c += estrellas * vec3(.9, .95, 1.0) * smoothstep(.985, 1.0, h(floor(p * 210.0))) * smoothstep(.08, .4, e) * smoothstep(radio, radio * 2.2, l) * (1.0 - length(fract(p * 210.0) - .5));
	float au = aurora * smoothstep(.10, .30, e) * (1.0 - smoothstep(.36, .62, e));
	float cu = fb(vec2(az * 2.2 + 3.0 * n(vec2(az * 3.0, 2.0)), e * .8));
	c += au * pow(smoothstep(.36, .62, cu), 1.5) * mix(vec3(.10, .95, .55), vec3(.35, .30, 1.0), smoothstep(.2, .5, e)) * (.5 + .6 * n(vec2(az * 60.0, e * 2.0)));
	float disco = smoothstep(radio, radio * .965, l);
	vec3 cara = astro * (.86 + .22 * fb(q / radio * 2.6 + 4.0));
	float anillo = exp(-abs(l - radio) / radio * 9.0) + .55 * exp(-max(l - radio, 0.0) / radio * 2.6) * (.6 + .8 * n(vec2(atan(q.y, q.x) * 9.0, 1.0)));
	c = mix(mix(c, cara, disco), mix(c + astro * anillo * 1.25, vec3(.012, .008, .02), disco), eclipse);
	float nb = fb(vec2(az * 2.4, e * 7.0) + vec2(3.0, 9.0)); nb = smoothstep(.64 - .3 * nubes, .95 - .2 * nubes, nb) * smoothstep(.03, .20, e);
	vec3 luz = nube * (.78 + .8 * fb(vec2(az * 5.0 + .25, e * 13.0))) + astro * forma.z * .42 * exp(-l * 3.6);
	c = mix(c, luz, nb * .82);
	for (int i = 0; i < 3; i++) {
		float k = float(i); float al = montes.x * (1.0 - .28 * k) * (.25 + 1.15 * fb(vec2(az * (2.3 + 1.7 * k) + 7.3 * k + 1.7, k * 3.1)) ) - .03 * k;
		al += montes.x * .10 * (n(vec2(az * 26.0, k)) - .5);
		float m = smoothstep(al + .004, al - .002, e);
		vec3 t = mix(hor, alto * .8, montes.y * (.35 + .3 * k)); t = mix(t, hor, .88 * smoothstep(al, al - .05 - .5 * montes.x, e));
		c = mix(c, t, m);
	}
	ALBEDO = c;
}"""


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var m: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(a[0]))
	var o := {"dist": 12.5, "alt": 2.3, "mira": 2.7, "fov": 44.0, "giro": 45.0, "jefe": 3.6, "talla": 1.0, "anim": "", "t": .5, "lado": 0.0, "n": 4.0, "reg": "bosque", "luz": 1.0, "abre": 1.0, "cerca": 0.0}
	for x in a.slice(3):
		var v := x.get_slice("=", 1)
		o[x.get_slice("=", 0)] = float(v) if v.is_valid_float() else v
	var c := Vector2(m.cen[0], m.cen[1]) if m.get("cen") is Array else Vector2(24, 24)
	var g := deg_to_rad(o.giro)
	var u := Vector2(cos(g), sin(g))
	var l := Vector2(u.y, -u.x)
	var t := Terreno.new()
	add_child(t)
	RenderingServer.render_loop_enabled = false
	t.monta(m, Terreno.descifra(m))
	await t.listo
	var tm: Dictionary = t.tema
	Clima.aplica(tm)
	RenderingServer.global_shader_parameter_set("heroe", Vector3(-500, 0, -500))  # nada se aparta para dejar ver a nadie
	var we := WorldEnvironment.new()
	we.environment = Clima.entorno(tm, 20.0)
	add_child(we)
	add_child(Clima.sol(tm))
	for n in Tiempo.del_tema(tm, 2):
		add_child(n)
	var figs: Array[Figura] = []
	var b: Dictionary = Datos.jefes[a[2]]
	var f := Figura.new()
	add_child(f)
	f.criatura("jefe/" + String(b.model).trim_prefix("j_"))
	while not f.montada:
		await get_tree().process_frame
	var k: float = float(o.talla) * maxf(float(b.get("r", 1.5)) * 2.35, 2.9) / f.altura
	f.altura *= k
	f.vuelo *= k
	f.esq.scale = Vector3.ONE * k
	f.esq.position.y = f.vuelo
	for q in f.mallas:
		(q.material_override as ShaderMaterial).set_shader_parameter("hueco", 0.0)
	var p := c - u * float(o.jefe) + l * float(o.lado)
	f.position = Vector3(p.x, t.altura(p.x, p.y), p.y)
	f.rotation.y = PI / 2 - u.angle()
	print("jefe ", a[2], " alto ", snappedf(f.altura, .1), " clips ", f._clips.keys())
	figs.append(f)
	for i in int(o.n):
		var cl: String = GRUPO[o.reg][i]
		var x: Array = GENTE[cl]
		var h := Figura.new()
		add_child(h)
		var eq := {}
		for q in Aspecto.PIEZAS:
			if q != "yelmo" or x[4]:
				eq[q] = [x[1]]
		h.viste(cl, {"g": x[0][0], "s": x[0][1], "h": x[0][2], "hc": x[0][3], "f": x[0][4]}, eq, x[2], x[3])
		while not h.montada:
			await get_tree().process_frame
		var d: Array = [[-3.1, 5.3], [-1.15, 6.4], [.95, 6.1], [3.0, 5.0]][i]
		p = c + u * (float(d[1]) + float(o.cerca)) + l * float(d[0]) * float(o.abre)
		h.position = Vector3(p.x, t.altura(p.x, p.y), p.y)
		h.rotation.y = PI / 2 - (f.position - h.position).signed_angle_to(Vector3.RIGHT, Vector3.UP)
		h.loco("idle")
		figs.append(h)
	f.loco("idle")
	for i in 40:
		await get_tree().process_frame
	if String(o.anim) != "":
		f.accion(o.anim, 1.0, 1.0)
	for i in int(float(o.t) * 60):
		await get_tree().process_frame
		RenderingServer.global_shader_parameter_set("reloj", 20.0 + i / 60.0)
	var cam := Camera3D.new()
	cam.fov = o.fov
	add_child(cam)
	var q := c + u * float(o.dist)
	cam.look_at_from_position(Vector3(q.x, t.altura(c.x, c.y) + float(o.alt), q.y), Vector3(c.x - u.x * 2.0, t.altura(c.x, c.y) + float(o.mira), c.y - u.y * 2.0))
	_cielo(cam, CIELO[o.reg], atan2(-u.y, -u.x), we.environment)
	RenderingServer.render_loop_enabled = true
	for i in 4:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(a[1])
	get_tree().quit()


func _cielo(cam: Camera3D, c: Dictionary, az: float, env: Environment) -> void:
	var s := Shader.new()
	s.code = PINTA
	var m := ShaderMaterial.new()
	m.shader = s
	var v := func(x: String) -> Vector3:
		var k := Color(x)  # se mezcla y se muestra tal cual, sin pasar por la luz de la escena
		return Vector3(k.r, k.g, k.b)
	m.set_shader_parameter("hor", v.call(c.hor))
	m.set_shader_parameter("alto", v.call(c.alto))
	m.set_shader_parameter("astro", v.call(c.astro[0]))
	m.set_shader_parameter("radio", c.astro[1])
	m.set_shader_parameter("forma", Vector4(c.astro[3], c.astro[4], c.astro[2], 0))
	m.set_shader_parameter("eclipse", c.astro[5])
	m.set_shader_parameter("nube", v.call(c.nubes[0]))
	m.set_shader_parameter("nubes", c.nubes[1])
	m.set_shader_parameter("montes", Vector2(c.montes[0], c.montes[1]))
	m.set_shader_parameter("estrellas", c.estrellas)
	m.set_shader_parameter("aurora", c.aurora)
	m.set_shader_parameter("centro", az)
	m.set_shader_parameter("base", 0.0)
	var q := QuadMesh.new()
	q.size = Vector2(900, 600)
	var mi := MeshInstance3D.new()
	mi.mesh = q
	mi.material_override = m
	mi.position = Vector3(0, 0, -300)
	mi.extra_cull_margin = 4000
	cam.far = 1000
	cam.add_child(mi)
	env.fog_light_color = Color(c.hor)
	env.fog_depth_begin = 20.0
	env.fog_depth_end = 78.0
