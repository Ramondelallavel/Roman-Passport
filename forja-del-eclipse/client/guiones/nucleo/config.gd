extends Node
## Ajustes del teléfono e identidad de esta instalación.

signal cambio(clave: String)

const RUTA := "user://ajustes.cfg"
const RUTA_ID := "user://identidad.cfg"
const VERSION := "1.0.0"
const PROTOCOLO := "1"
const CLAVE_JUEGO := "forja-del-eclipse"
const PUERTO_LAN := 7350
## Archivo público donde quien administra puede anunciar la dirección de su servidor. Solo se consulta si la aplicación no conoce
## ninguna (la versión de la tienda) o si la que conoce no responde (una mudanza).
const DIRECTORIO := "https://raw.githubusercontent.com/ramondelallavel/roman-passport/claude/fervent-lovelace-9dcnh4/forja-del-eclipse/servidor.txt"

const DEFECTO := {
	"servidor": "", "marca": "", "calidad": -1, "fps": 0, "ahorro": false, "escala": 0, "techo": 2, "ritmo": [],
	"musica": .8, "efectos": .8, "vibra": true, "numeros": true, "temblor": true, "apunta": true,
	"palanca_fija": false, "zurdo": false, "tam_botones": 1.0, "nombres": true, "chat": true,
	"heroe": 0, "avisos": true, "tutorial": {}, "texto": 1.0,
	"sigue": "", "noticia": 0, "orden": "nuevo", "filtro": "",
}

var ritmo := Ritmo.new()
var _v := {}
var _cf := ConfigFile.new()
var _id := ConfigFile.new()


func _ready() -> void:
	_v = DEFECTO.duplicate(true)
	if _cf.load(RUTA) == OK:
		for k in DEFECTO:
			var x: Variant = _cf.get_value("ajustes", k, DEFECTO[k])
			if typeof(x) == typeof(DEFECTO[k]) or (x is float and DEFECTO[k] is int) or (x is int and DEFECTO[k] is float):
				_v[k] = x
	# dirección que trae la propia aplicación: la graba la página de la que se descarga, o quien la prepara para la tienda
	var m := normaliza(Marca.direccion())
	if m == "" and FileAccess.file_exists("res://servidor.txt"):
		m = normaliza(FileAccess.get_file_as_string("res://servidor.txt"))
	if m != "" and m != _v.marca:  # recién instalada, o actualizada desde una página con otra dirección: manda la nueva
		for k in ["marca", "servidor"]:
			_v[k] = m
			_cf.set_value("ajustes", k, m)
		_cf.save(RUTA)
	for a in OS.get_cmdline_user_args():  # pruebas con varios clientes en el mismo equipo
		if a.begins_with("servidor="):
			_v.servidor = normaliza(a.trim_prefix("servidor="))
	add_child(ritmo)
	var sv := Suavizado.new()
	sv.sabido.connect(aplica)
	add_child(sv)
	aplica()


func v(k: String) -> Variant:
	return _v.get(k)


func pon(k: String, x: Variant) -> void:
	if _v.get(k) == x:
		return
	_v[k] = x
	_cf.set_value("ajustes", k, x)
	_cf.save(RUTA)
	if k in ["fps", "ahorro", "calidad", "escala"]:
		if k == "calidad":  # nueva elección: se olvida lo aprendido
			pon("techo", 2)
			pon("ritmo", [])
		aplica()
	cambio.emit(k)


## 0 baja · 1 media · 2 alta. Sin elección, según la potencia del teléfono y lo que haya demostrado en partida (Ritmo).
func calidad() -> int:
	if _v.calidad >= 0:
		return mini(_v.calidad, 2)
	return mini(_potencia(), _v.techo)


var fuerza := -1  ## potencia supuesta, para las pruebas


func _potencia() -> int:
	if fuerza >= 0:
		return fuerza
	var n := OS.get_processor_count()
	var ram: float = OS.get_memory_info().get("physical", 0) / 1073741824.0
	if n >= 8 and ram > 7.0:
		return 2
	if n >= 6 and ram > 3.4:
		return 1
	return 0


func aplica() -> void:
	var f: int = _v.fps
	if f == 0:
		f = ritmo.tope()
	if _v.ahorro:
		f = 30
	Engine.max_fps = f
	var e: int = _v.escala
	if e == 0:
		e = ritmo.escala()
	if _v.ahorro:
		e = mini(e, 75)
	if is_inside_tree():
		get_viewport().scaling_3d_scale = e / 100.0
		get_viewport().msaa_3d = Viewport.MSAA_2X if Suavizado.va and calidad() >= 2 and ritmo.nit == 0 and not _v.ahorro else Viewport.MSAA_DISABLED


## Convierte lo que escribe el jugador (dominio, IP o dirección completa) en la raíz del servidor.
static func normaliza(s: String) -> String:
	s = s.strip_edges().trim_suffix("/")
	for x in ["/forja/unirse", "/forja"]:
		if s.contains(x):
			s = s.get_slice(x, 0)
	s = s.to_lower()
	if s == "":
		return ""
	if s.begins_with("http://") and not s.trim_prefix("http://").contains(":"):  # sin puerto: cifrado si es de Internet
		s = s.trim_prefix("http://")
	if not s.contains("://"):
		var h := s.get_slice(":", 0)
		var local := h == "localhost" or h.begins_with("192.168.") or h.begins_with("10.") or h.begins_with("127.") or h.ends_with(".local")
		if not local and h.begins_with("172."):
			var n := h.get_slice(".", 1).to_int()
			local = n >= 16 and n < 32
		s = ("http://" if local else "https://") + s
		if local and not s.trim_prefix("http://").contains(":"):
			s += ":%d" % PUERTO_LAN
	return s


# ───────────────────────── identidad ─────────────────────────
## Identificador aleatorio de esta instalación: nunca un dato del teléfono.
func dispositivo() -> String:
	var s := _secc()
	var d: String = _carga().get_value(s, "dev", "")
	if d.length() < 32:
		d = nuevo_dispositivo()
	return d


func nuevo_dispositivo() -> String:
	var d := "forja-" + Crypto.new().generate_random_bytes(20).hex_encode()
	_guarda("dev", d)
	return d


func pon_dispositivo(d: String) -> void:
	_guarda("dev", d)


func refresco() -> String:
	return _carga().get_value(_secc(), "ref", "")


func pon_refresco(t: String) -> void:
	_guarda("ref", t)


## ¿Se cerró la sesión a propósito? Entonces no se entra solo.
func fuera() -> bool:
	return _carga().get_value(_secc(), "fuera", false)


func pon_fuera(x: bool) -> void:
	_guarda("fuera", x)


## ¿Hay ya una cuenta creada desde esta instalación en este servidor?
func conocida() -> bool:
	return _carga().get_value(_secc(), "alta", false)


func pon_conocida(x: bool) -> void:
	_guarda("alta", x)


## ¿Nunca se ha entrado en esta dirección desde aquí?
func sin_usar() -> bool:
	return not _carga().has_section_key(_secc(), "dev")


## Cuentas que este teléfono tiene en otras direcciones, la última primero.
func otras() -> Array[Dictionary]:
	var l: Array[Dictionary] = []
	var yo := _secc()
	var antes := yo.trim_suffix(String(_v.servidor))
	for s: String in _carga().get_sections():
		if s != yo and s.begins_with(antes) and (antes != "" or not s.begins_with("perfil=")) and _carga().get_value(s, "alta", false):
			l.push_front({"s": s, "dev": str(_carga().get_value(s, "dev", ""))})
	return l.slice(0, 6)


## El servidor de la sección `s` es el mismo que este: se sigue con la misma cuenta.
func adopta(s: String) -> void:
	_guarda("dev", _carga().get_value(s, "dev", ""))
	_guarda("fuera", _carga().get_value(s, "fuera", false))
	_guarda("alta", true)


func directorio() -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("directorio="):
			return a.trim_prefix("directorio=")
	return DIRECTORIO


func _secc() -> String:
	var perfil := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("perfil="):
			perfil = a + "|"
	return perfil + String(_v.servidor)


var _cargado := false


func _carga() -> ConfigFile:
	if not _cargado:
		_cargado = true
		for f: String in [RUTA_ID, RUTA_ID + ".copia"]:
			if FileAccess.file_exists(f) and _id.load_encrypted_pass(f, _candado()) == OK and not _id.get_sections().is_empty():
				break
			_id.clear()
	return _id


func _guarda(k: String, x: Variant) -> void:
	_carga().set_value(_secc(), k, x)
	# escritura segura: primero a un fichero nuevo y conservando el anterior, para no perder la identidad en un apagón
	var r := ProjectSettings.globalize_path(RUTA_ID)
	if _id.save_encrypted_pass(RUTA_ID + ".nuevo", _candado()) == OK:
		if FileAccess.file_exists(RUTA_ID):
			DirAccess.rename_absolute(r, r + ".copia")
		DirAccess.rename_absolute(r + ".nuevo", r)


func _candado() -> String:
	return "forja" + OS.get_unique_id()
