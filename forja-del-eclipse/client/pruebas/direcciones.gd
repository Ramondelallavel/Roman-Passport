extends Node
## Comprueba cómo se interpreta la dirección del servidor y que la cuenta no se pierde cuando cambia.
##   XDG_DATA_HOME=<carpeta vacía> godot --headless --path client res://pruebas/direcciones.tscn

const CASOS := {
	"mireino.duckdns.org": "https://mireino.duckdns.org",
	" MiReino.DuckDNS.org/ ": "https://mireino.duckdns.org",
	"http://mireino.duckdns.org": "https://mireino.duckdns.org",
	"https://mireino.duckdns.org/forja": "https://mireino.duckdns.org",
	"https://mireino.duckdns.org/forja/unirse/7F3KQ": "https://mireino.duckdns.org",
	"203.0.113.25": "https://203.0.113.25",
	"https://203.0.113.25/": "https://203.0.113.25",
	"http://203.0.113.25:7350": "http://203.0.113.25:7350",
	"192.168.1.40": "http://192.168.1.40:7350",
	"http://192.168.1.40": "http://192.168.1.40:7350",
	"192.168.1.40:8000": "http://192.168.1.40:8000",
	"172.17.0.1": "http://172.17.0.1:7350",
	"172.40.0.1": "https://172.40.0.1",
	"localhost": "http://localhost:7350",
	"": "",
}
var _mal := 0


func _vale(que: String, x: Variant, y: Variant) -> void:
	if x != y:
		_mal += 1
		print("✘ ", que, ": ", x, " en vez de ", y)


func _ready() -> void:
	for k: String in CASOS:
		_vale("dirección «%s»" % k, Config.normaliza(k), CASOS[k])
	# una cuenta hecha con la IP; después el servidor estrena dominio
	Config._v.servidor = "https://203.0.113.25"
	_vale("instalación limpia", Config.sin_usar() and Config.otras().is_empty(), true)
	var dev := Config.dispositivo()
	Config.pon_conocida(true)
	Config._v.servidor = "https://otro.example"
	Config.dispositivo()  # aquí solo se ha mirado: nunca llegó a tener cuenta
	Config._v.servidor = "https://mireino.duckdns.org"
	_vale("dirección nueva", Config.sin_usar(), true)
	_vale("cuentas de otras direcciones", Config.otras().size(), 1)
	Config.adopta(Config.otras()[0].s)
	_vale("misma identidad", Config.dispositivo(), dev)
	_vale("cuenta conocida", Config.conocida() and not Config.fuera() and not Config.sin_usar(), true)
	# y sigue ahí después de cerrar la aplicación
	Config._cargado = false
	_vale("identidad guardada", Config.dispositivo(), dev)
	# quien cerró la sesión a propósito no vuelve a entrar solo
	Config.pon_fuera(true)
	Config._v.servidor = "https://tercera.example"
	Config.adopta(Config.otras()[0].s)
	_vale("sesión cerrada", Config.fuera(), true)
	# quien pide una cuenta nueva no recupera la antigua
	Config._v.servidor = "https://cuarta.example"
	Config.nuevo_dispositivo()
	_vale("cuenta nueva a propósito", Config.sin_usar(), false)
	print("direcciones e identidades: %s" % ("correcto" if _mal == 0 else "%d fallos" % _mal))
	get_tree().quit(_mal)
