class_name Clima
extends RefCounted
## Luz ambiente, niebla y sol de cada escenario.

static var claro := .15   ## lo claro que es el suelo del lugar: 0 oscuro · 1 nieve


static func aplica(tm: Dictionary) -> void:
	RenderingServer.global_shader_parameter_set("amb_cielo", Color(tm.amb[0]))
	RenderingServer.global_shader_parameter_set("amb_suelo", Color(tm.amb[1]))
	RenderingServer.global_shader_parameter_set("sol_color", Color(tm.sol) * float(tm.sole))
	claro = float(tm.get("claro", .15))
	RenderingServer.global_shader_parameter_set("claridad", claro)
	RenderingServer.global_shader_parameter_set("candil", .16 * (1.0 if tm.get("interior", false) else clampf(1.15 - 1.2 * claro, 0.0, 1.0)))


static func entorno(tm: Dictionary, dist: float) -> Environment:
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(tm.niebla)
	e.fog_enabled = true
	e.fog_light_color = Color(tm.niebla)
	e.fog_mode = Environment.FOG_MODE_DEPTH
	e.fog_depth_curve = 1.3
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.tonemap_white = 1.6
	niebla(e, dist)
	return e


static func niebla(e: Environment, dist: float) -> void:
	e.fog_depth_begin = dist + 6
	e.fog_depth_end = dist + 26


static func sol(tm: Dictionary) -> DirectionalLight3D:
	var s := DirectionalLight3D.new()
	s.look_at_from_position(Vector3(-.55, .78, -.25), Vector3.ZERO)
	s.light_color = Color(tm.sol)
	s.light_energy = float(tm.sole)
	s.shadow_enabled = true
	s.directional_shadow_max_distance = 45
	return s
