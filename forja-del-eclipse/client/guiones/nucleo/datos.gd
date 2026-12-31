extends Node
## Contenido del juego (los mismos ficheros que usa el servidor) con índices por identificador.

var clases := {}
var regiones: Array = []


func _ready() -> void:
	regiones = lee("regiones").regions


func lee(n: String) -> Variant:
	return JSON.parse_string(FileAccess.get_file_as_string("res://datos/%s.json" % n))
