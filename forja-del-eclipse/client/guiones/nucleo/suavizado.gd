class_name Suavizado
extends SubViewport
## Comprueba al arrancar que el suavizado de bordes (MSAA) llega a la imagen: pinta un color, lo lee y, si no está, el juego
## prescinde de él. En algún OpenGL ES la imagen se queda vacía y, con la calidad alta, no se vería nada.

signal sabido

static var va := false       ## este teléfono puede suavizar

var _n := 0


func _init() -> void:
	size = Vector2i(16, 16)
	own_world_3d = true
	msaa_3d = Viewport.MSAA_4X
	gui_disable_input = true
	render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0, 1, 0)
	var c := Camera3D.new()
	c.environment = e
	add_child(c)


func _ready() -> void:
	RenderingServer.frame_post_draw.connect(_mira)


func _mira() -> void:
	_n += 1
	if _n < 3:
		return
	RenderingServer.frame_post_draw.disconnect(_mira)
	var im := get_texture().get_image()
	va = im != null and not im.is_empty() and im.get_pixel(8, 8).g > .5
	if not va:
		print("gráficos: sin suavizado de bordes en este dispositivo")
	sabido.emit()
	queue_free()


## Prepara un visor de la interfaz: con suavizado o, si no se puede, dibujándolo algo mayor de lo que se enseña.
static func pon(vp: SubViewport, lado: Vector2i) -> void:
	vp.msaa_3d = Viewport.MSAA_4X if va else Viewport.MSAA_DISABLED
	var t := lado if va else Vector2i(Vector2(lado) * 1.4)
	if vp.size != t:
		vp.size = t
