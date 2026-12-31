extends Node
## Carga todos los guiones y sombreadores para detectar errores de compilación.
## godot --headless --path . res://pruebas/compila.tscn


func _ready() -> void:
	var malos := 0
	var n := 0
	for f in _busca("res://guiones") + _busca("res://herramientas") + _busca("res://pruebas"):
		n += 1
		var s: Script = load(f)
		if s == null or not s.can_instantiate():
			print("✘ ", f)
			malos += 1
	print("guiones: %d · con error: %d" % [n, malos])
	get_tree().quit(1 if malos else 0)


func _busca(d: String) -> Array:
	var o := []
	for x in DirAccess.get_directories_at(d):
		o += _busca(d + "/" + x)
	for x in DirAccess.get_files_at(d):
		if x.ends_with(".gd"):
			o.append(d + "/" + x)
	return o
