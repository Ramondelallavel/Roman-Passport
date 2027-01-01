extends Node
## Enseña o repara las identidades guardadas en este equipo (solo para pruebas con varios perfiles).
##   identidades.tscn -- ver | pon=<sección>=<dispositivo> | nueva (crea una y la enseña) | sigue (la que se usaría ahora)


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a == "nueva":
			Config.nuevo_dispositivo()
			Config.pon_conocida(true)
			Config.pon_refresco("x")
		if a in ["nueva", "sigue"]:
			print("IDENTIDAD ", Config.dispositivo(), " ", Config.conocida())
		if a.begins_with("pon="):
			var q := a.trim_prefix("pon=")
			var i := q.rfind("=")
			var c: ConfigFile = Config._carga()
			c.set_value(q.left(i), "dev", q.substr(i + 1))
			c.set_value(q.left(i), "alta", true)
			c.set_value(q.left(i), "fuera", false)
			c.save_encrypted_pass(Config.RUTA_ID, Config._candado())
	for s: String in Config._carga().get_sections():
		print(s, " · ", String(Config._carga().get_value(s, "dev", "")).left(14), " · alta ", Config._carga().get_value(s, "alta", false), " · fuera ", Config._carga().get_value(s, "fuera", false))
	get_tree().quit()
