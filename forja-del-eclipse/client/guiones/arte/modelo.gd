class_name Modelo
extends Resource
## Modelo ya convertido: mallas por pieza, esqueleto y texturas (véase herramientas/convierte.gd).

@export var rig := ""                      ## biblioteca de animación
@export var marcha := 1.0                  ## escala de los desplazamientos de cadera
@export var huesos := PackedStringArray()
@export var padres := PackedInt32Array()
@export var reposo: Array[Transform3D] = []
@export var enlace: Skin
@export var mallas := {}                   ## pieza → ArrayMesh
@export var meta := {}
@export var color := ""                    ## rutas de las texturas
@export var pack := ""
@export var caja := AABB()


## Esqueleto nuevo en postura de reposo.
func esqueleto() -> Skeleton3D:
	var s := Skeleton3D.new()
	s.name = "Esqueleto"
	for i in huesos.size():
		s.add_bone(huesos[i])
		s.set_bone_rest(i, reposo[i])
		if padres[i] >= 0:
			s.set_bone_parent(i, padres[i])
	s.reset_bone_poses()
	s.motion_scale = marcha
	return s
