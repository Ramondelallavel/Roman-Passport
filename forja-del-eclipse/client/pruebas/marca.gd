extends Node
## Lee la dirección grabada en un APK: godot --headless --path client res://pruebas/marca.tscn -- apk=<archivo>

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("apk="):
			print("MARCA «%s»" % Marca.lee(Marca.Fichero.new(a.trim_prefix("apk="))))
	get_tree().quit()
