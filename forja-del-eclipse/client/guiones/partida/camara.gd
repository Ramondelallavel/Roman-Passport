class_name CamaraPartida
extends Camera3D
## Cámara isométrica: sigue al héroe, se abre con los jefes, tiembla con los impactos y se acerca en las escenas.

const CABECEO := deg_to_rad(50.0)
var foco := Vector3.ZERO
var dist := 13.0
var dist_obj := 13.0
var zoom := 1.0            ## ajuste del jugador (0,8–1,3)
var sesgo := Vector3.ZERO  ## desplazamiento hacia el jefe para que quepan los dos
var sesgo_obj := Vector3.ZERO
var temblor := 0.0
var fuerza_temblor := 1.0
var _t := 0.0
var _escena := 0.0
var _esc_p := Vector3.ZERO
var _esc_d := 8.0
var _k := 0.0


func _init() -> void:
	fov = 38.0
	near = .5
	far = 120.0


func sacude(k: float) -> void:
	temblor = minf(1.2, maxf(temblor, k))


## Encuadra un punto durante unos segundos (entrada de un jefe, cofre, victoria).
func mira(p: Vector3, d: float, seg: float) -> void:
	_esc_p = p
	_esc_d = d
	_escena = seg


func sigue(d: float, p: Vector3, ya := false) -> void:
	_t += d
	_escena = maxf(0.0, _escena - d)
	_k = move_toward(_k, 1.0 if _escena > 0.0 else 0.0, d * 1.8)
	foco = p if ya or foco.distance_squared_to(p) > 400.0 else foco.lerp(p, 1.0 - exp(-d * 9.0))
	sesgo = Vector3.ZERO if ya else sesgo.lerp(sesgo_obj, 1.0 - exp(-d * 1.8))
	dist = dist_obj * zoom if ya else lerpf(dist, dist_obj * zoom, 1.0 - exp(-d * 2.2))
	var e := smoothstep(0.0, 1.0, _k)
	var f := (foco + sesgo).lerp(_esc_p, e)
	var di := lerpf(dist, _esc_d, e)
	temblor = maxf(0.0, temblor - d * 1.9)
	var q := temblor * temblor * .42 * fuerza_temblor
	var s := Vector3(sin(_t * 47.0) + sin(_t * 31.0), sin(_t * 53.0 + 1.0) + sin(_t * 37.0), sin(_t * 41.0 + 2.0)) * q * .5
	var o := f + Vector3(0, .8, 0) + s
	look_at_from_position(o + Vector3(cos(CABECEO) * .70710678, sin(CABECEO), cos(CABECEO) * .70710678) * di, o)


## Punto del suelo bajo una posición de pantalla.
func suelo(p: Vector2, y := 0.0) -> Vector3:
	var a := project_ray_origin(p)
	var v := project_ray_normal(p)
	if v.y > -.01:
		return a
	return a + v * ((y - a.y) / v.y)
