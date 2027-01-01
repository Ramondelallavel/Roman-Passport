extends Node
## Conexión con el servidor (Nakama): sesión, canal de tiempo real, peticiones y reconexión automática.
## Todas las respuestas son diccionarios {ok, r | e, c}: «e» es un texto listo para el jugador y «c» su clase.

signal estado_cambia(e: int)
signal dato(run: String, op: int, b: PackedByteArray)
signal aviso(cod: int, d: Variant)
signal charla(m: Dictionary)
signal vuelta                          ## se ha recuperado la conexión y la cuenta está al día
signal expulsado(motivo: String)       ## la sesión ya no vale: hay que volver a identificarse
signal _llegada(cid: String)

enum { APAGADA, CONECTANDO, EN_LINEA, CAIDA }
enum { OP_INPUT = 1, OP_CMD, OP_TICK, OP_MAPA, OP_SALA, OP_DATOS, OP_FIN, OP_AVISO, OP_PING }

var estado := APAGADA
var uid := ""
var latencia := 0.0                    ## segundos (media móvil)
var recibido := 0
var enviado := 0
var ultimo_error := ""
var en_partida := ""                   ## partida a la que hay que volver tras un corte

var _token := ""
var _refresco := ""
var _caduca := 0.0
var _ws: WebSocketPeer
var _cid := 0
var _resp := {}
var _esperas := {}
var _abierto := false
var _intento := 0
var _reloj := 0.0
var _seq := 0                          ## cambia con cada conexión: invalida esperas antiguas
var _silencio := 0.0
var _pide_ping := 0.0
var _reconectando := false
var _motivo := ""                      ## por qué cierra el servidor (otro dispositivo, cuenta suspendida)


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func url() -> String:
	return Config.v("servidor")


func _pon(e: int) -> void:
	if estado != e:
		estado = e
		estado_cambia.emit(e)


## La cuenta ya está cargada: desde ahora los cortes se recuperan solos.
func en_linea() -> void:
	_motivo = ""
	_pon(EN_LINEA)


static func falla(e: String, c := "red") -> Dictionary:
	return {"ok": false, "e": e, "c": c}


# ───────────────────────── certificados ─────────────────────────
## Los teléfonos viejos no conocen las autoridades de hoy (Android 7.0 no reconoce a Let's Encrypt). Si el certificado no se puede
## comprobar, se repite el intento sumando a las del sistema las que lleva la aplicación.
const RAICES := "res://datos/raices.crt"
var _tls: TLSOptions


func _suma_raices() -> bool:
	if _tls:
		return false
	var ruta := RAICES
	if OS.has_feature("editor"):  # solo en las pruebas, nunca en la aplicación instalada
		for a in OS.get_cmdline_user_args():
			if a.begins_with("raices="):
				ruta = a.trim_prefix("raices=")
	var c := X509Certificate.new()
	if c.load_from_string(OS.get_system_ca_certificates() + "\n" + FileAccess.get_file_as_string(ruta)) != OK:
		return false
	_tls = TLSOptions.client(c)
	return true


# ───────────────────────── HTTP ─────────────────────────
func _http(metodo: int, ruta: String, aut: String, cuerpo: Variant, plazo := 15.0) -> Dictionary:
	var h := HTTPRequest.new()
	h.timeout = plazo
	h.accept_gzip = true
	h.use_threads = true  # no depende de los fotogramas: va igual de rápido mientras el juego carga
	if _tls:
		h.set_tls_options(_tls)
	add_child(h)
	var cab := PackedStringArray(["Content-Type: application/json"])
	if aut != "":
		cab.append("Authorization: " + aut)
	var s := "" if cuerpo == null else (cuerpo as String if cuerpo is String else JSON.stringify(limpio(cuerpo)))
	var e := h.request(url() + ruta, cab, metodo, s)
	if e != OK:
		h.queue_free()
		return falla("La dirección del servidor no es válida", "dir")
	var r: Array = await h.request_completed
	h.queue_free()
	if r[0] == HTTPRequest.RESULT_TLS_HANDSHAKE_ERROR and _suma_raices():
		return await _http(metodo, ruta, aut, cuerpo, plazo)
	if r[0] != HTTPRequest.RESULT_SUCCESS:
		var t: String = {
			HTTPRequest.RESULT_CANT_RESOLVE: "No se encuentra el servidor. Revisa la dirección y tu conexión",
			HTTPRequest.RESULT_CANT_CONNECT: "No se puede conectar con el servidor",
			HTTPRequest.RESULT_TLS_HANDSHAKE_ERROR: "No se puede comprobar la identidad del servidor. Mira si la fecha y la hora del teléfono son correctas",
			HTTPRequest.RESULT_TIMEOUT: "El servidor tarda demasiado en responder",
		}.get(r[0], "Se ha perdido la conexión")
		return falla(t)
	var j: Variant = JSON.parse_string(r[3].get_string_from_utf8())
	if r[1] != 200:
		var m := ""
		if j is Dictionary:
			m = str(j.get("message", ""))
		if m == "":
			m = "El servidor no está disponible (%d)" % r[1]
		var cod := int(j.get("code", 0)) if j is Dictionary else 0
		var c := "http%d" % r[1]
		if m.contains("|"):
			c = m.get_slice("|", 0)
			m = m.get_slice("|", 1)
		elif cod == 16 or r[1] == 401:
			c = "sesion"
		return falla(_traduce(m), c)
	return {"ok": true, "r": j}


static func _traduce(m: String) -> String:
	return {
		"User account not found.": "No hay ninguna cuenta con ese correo",
		"Invalid credentials.": "Correo o contraseña incorrectos",
		"Server key invalid": "Esta aplicación no corresponde a ese servidor",
		"Auth token invalid": "La sesión ha caducado",
		"Refresh token invalid or expired.": "La sesión ha caducado",
		"User account banned.": "Esta cuenta está suspendida",
	}.get(m, m)


## ¿Responde un servidor del juego en esta dirección?
func sondea() -> Dictionary:
	var x := await _http(HTTPClient.METHOD_GET, "/forja/estado", "", null, 8.0)
	if x.ok and not (x.r is Dictionary and x.r.get("juego", "") == "forja-del-eclipse"):
		return falla("En esa dirección no hay un servidor de Forja del Eclipse", "dir")
	return x


## El servidor puede haber cambiado de dirección con todas sus cuentas dentro. Se le pregunta si conoce alguna de las que este
## teléfono tiene en otras direcciones. Solo se envía un resumen, y la respuesta demuestra que ya sabía el identificador entero.
func reconoce() -> bool:
	if not Config.sin_usar():
		return false
	for q in Config.otras():
		var dev: String = q.dev
		var n := Crypto.new().generate_random_bytes(16).hex_encode()
		var x := await _http(HTTPClient.METHOD_GET, "/forja/conozco?h=%s&n=%s&u=%s" % [dev.sha256_text(), n, url().uri_encode()], "", null, 8.0)
		if not x.ok:
			return false
		if x.r is Dictionary and str(x.r.get("p", "")) == ("%s|%s|%s" % [dev, n, url()]).sha256_text():
			Config.adopta(q.s)
			return true
	return false


## Dirección anunciada en el archivo público del proyecto, o vacío.
func directorio() -> String:
	var h := HTTPRequest.new()
	h.timeout = 6.0
	h.use_threads = true
	h.body_size_limit = 8192
	if _tls:
		h.set_tls_options(_tls)
	add_child(h)
	if h.request(Config.directorio()) != OK:
		h.queue_free()
		return ""
	var r: Array = await h.request_completed
	h.queue_free()
	if r[0] == HTTPRequest.RESULT_TLS_HANDSHAKE_ERROR and _suma_raices():
		return await directorio()
	if r[0] != HTTPRequest.RESULT_SUCCESS or r[1] != 200:
		return ""
	for l: String in (r[3] as PackedByteArray).get_string_from_utf8().split("\n"):
		l = l.strip_edges()
		if l != "" and not l.begins_with("#"):
			return Config.normaliza(l) if l.length() < 200 and not l.contains(" ") and (l.contains(".") or l.contains(":")) else ""
	return ""


func _basica() -> String:
	return "Basic " + Marshalls.utf8_to_base64(Config.CLAVE_JUEGO + ":")


func _vars() -> Dictionary:
	return {"p": Config.PROTOCOLO, "v": Config.VERSION}


func _acepta(x: Dictionary) -> Dictionary:
	if not x.ok:
		return x
	var j: Dictionary = x.r
	var p := String(j.get("token", "")).split(".")
	if p.size() != 3:
		return falla("Respuesta de sesión no válida")
	var b := p[1].replace("-", "+").replace("_", "/")
	while b.length() % 4:
		b += "="
	var d: Dictionary = JSON.parse_string(Marshalls.base64_to_utf8(b))
	_token = j.token
	_refresco = j.get("refresh_token", _refresco)
	uid = d.uid
	_caduca = Time.get_ticks_msec() / 1000.0 + maxf(60.0, float(d.exp) - float(d.get("iat", d.exp - 3600)))
	Config.pon_refresco(_refresco)
	Config.pon_fuera(false)
	return {"ok": true, "r": null}


## Sesión con la identidad de esta instalación.
func identifica() -> Dictionary:
	return _acepta(await _http(HTTPClient.METHOD_POST, "/v2/account/authenticate/device?create=true", _basica(), {"id": Config.dispositivo(), "vars": _vars()}))


func entra_correo(email: String, clave: String) -> Dictionary:
	return _acepta(await _http(HTTPClient.METHOD_POST, "/v2/account/authenticate/email?create=false", _basica(), {"email": email.strip_edges().to_lower(), "password": clave, "vars": _vars()}))


func renueva() -> Dictionary:
	if _refresco == "":
		_refresco = Config.refresco()
	if _refresco == "":
		return falla("No hay sesión", "sesion")
	return _acepta(await _http(HTTPClient.METHOD_POST, "/v2/account/session/refresh", _basica(), {"token": _refresco, "vars": _vars()}))


## Petición sin canal de tiempo real (recuperación de cuentas).
func llama_http(op: String, d: Variant) -> Dictionary:
	var x := await _http(HTTPClient.METHOD_POST, "/v2/rpc/fe_" + op, "Bearer " + _token, JSON.stringify(JSON.stringify(limpio({"d": d}))))
	return _abre(x.r.payload) if x.ok and x.r is Dictionary and x.r.has("payload") else x


# ───────────────────────── canal de tiempo real ─────────────────────────
func conecta() -> Dictionary:
	corta()
	_seq += 1
	var yo := _seq
	if estado != CAIDA:
		_pon(CONECTANDO)
	_ws = WebSocketPeer.new()
	_ws.inbound_buffer_size = 8 << 20
	_ws.outbound_buffer_size = 1 << 20
	_ws.max_queued_packets = 8192
	_ws.heartbeat_interval = 0
	var dir := url().replace("http", "ws") + "/ws?lang=es&status=false&format=json&token=" + _token.uri_encode()
	if _ws.connect_to_url(dir, _tls) != OK:
		_ws = null
		return falla("No se puede conectar con el servidor")
	var t := 0.0
	while _ws and yo == _seq and _ws.get_ready_state() == WebSocketPeer.STATE_CONNECTING and t < 15.0:
		await get_tree().process_frame
		t += get_process_delta_time()
	if yo != _seq or _ws == null:
		return falla("Conexión interrumpida")
	if _ws.get_ready_state() != WebSocketPeer.STATE_OPEN:
		_ws = null
		return falla("No se puede conectar con el servidor")
	_ws.set_no_delay(true)
	_abierto = true
	_silencio = 0.0
	_pide_ping = 4.0
	return {"ok": true, "r": null}


func vivo() -> bool:
	return _abierto and _ws != null and _ws.get_ready_state() == WebSocketPeer.STATE_OPEN


## Cierra el canal y despierta a quien estuviera esperando respuesta.
func corta() -> void:
	_seq += 1
	if _ws:
		_ws.close()
		_ws = null
	_abierto = false
	_resp.clear()
	var l := _esperas.keys()
	_esperas.clear()
	for k in l:
		_llegada.emit(k)


func cierra() -> void:
	en_partida = ""
	corta()
	_pon(APAGADA)


func _process(d: float) -> void:
	if _ws:
		_ws.poll()
		var s := _ws.get_ready_state()
		while _ws and _ws.get_available_packet_count() > 0:
			var b := _ws.get_packet()
			recibido += b.size()
			_silencio = 0.0
			_recibe(b)
		if _abierto:
			_silencio += d
			_pide_ping -= d
			if _pide_ping <= 0.0:
				_pide_ping = 5.0
				_mide()
			if s == WebSocketPeer.STATE_CLOSED or _silencio > 16.0:
				_cae()
	elif estado == EN_LINEA:
		_cae()
	if estado == EN_LINEA and Time.get_ticks_msec() / 1000.0 > _caduca - 120.0:
		_caduca += 300.0
		renueva()


func _mide() -> void:
	var t0 := Time.get_ticks_usec()
	var r := await pregunta("ping", {}, 12.0)
	if r.ok:
		var l := (Time.get_ticks_usec() - t0) / 1e6
		latencia = l if latencia == 0.0 else lerpf(latencia, l, .3)


func _cae() -> void:
	corta()
	if _motivo != "":
		var m := _motivo
		_motivo = ""
		cierra()
		expulsado.emit(m)
	elif estado == EN_LINEA or estado == CAIDA:
		_pon(CAIDA)
		_reconecta()


## Vuelve a entrar con espera creciente; no se rinde mientras el juego siga abierto.
func _reconecta() -> void:
	if _reconectando:
		return
	_reconectando = true
	_intento = 0
	while estado == CAIDA:
		var espera: float = [.4, 1.0, 2.0, 3.0, 5.0, 8.0][mini(_intento, 5)]
		_intento += 1
		await get_tree().create_timer(espera, true, false, true).timeout
		if estado != CAIDA:
			break
		if Time.get_ticks_msec() / 1000.0 > _caduca - 60.0 or _intento > 1:
			var x := await renueva()
			if not x.ok:
				if x.c == "sesion":  # el testigo ya no vale: la identidad de la instalación sigue siendo buena
					x = await identifica()
				if not x.ok:
					ultimo_error = x.e
					if x.c in ["ACTUALIZA", "sesion"]:
						_reconectando = false
						cierra()
						expulsado.emit(x.e)
						return
					continue
		var c := await conecta()
		if not c.ok:
			ultimo_error = c.e
			continue
		var e := await Sesion.recarga()
		if not e.ok:
			ultimo_error = e.e
			corta()
			if e.c in ["sin_cuenta", "suspendida"]:  # borrada, recuperada desde otro teléfono o suspendida
				_reconectando = false
				cierra()
				expulsado.emit(e.e if e.c == "suspendida" else "Esta cuenta ya no está en este dispositivo")
				return
			continue
		_pon(EN_LINEA)
		vuelta.emit()
		break
	_reconectando = false


func _recibe(b: PackedByteArray) -> void:
	var e: Variant = JSON.parse_string(b.get_string_from_utf8())
	if not e is Dictionary:
		return
	if e.has("cid"):
		if _esperas.has(e.cid):
			_esperas.erase(e.cid)
			_resp[e.cid] = e
			_llegada.emit(e.cid)
	elif e.has("match_data"):
		var m: Dictionary = e.match_data
		dato.emit(m.match_id, int(m.op_code), Marshalls.base64_to_raw(m.get("data", "")) if m.get("data", "") != "" else PackedByteArray())
	elif e.has("notifications"):
		for n in e.notifications.get("notifications", []):
			var c: Variant = JSON.parse_string(n.get("content", "null"))
			match int(n.get("code", 0)):
				-9:  # alguien nos ha quitado de su lista: no se anuncia
					continue
				-7:
					_motivo = "Tu cuenta se ha abierto en otro dispositivo"
				-8:
					_motivo = "Esta cuenta está suspendida"
				-1, -2, -3:  # un amigo abre conversación, pide amistad o la acepta
					aviso.emit(int(n.code), {"u": n.get("sender_id", ""), "n": c.get("username", "") if c is Dictionary else ""})
					continue
			aviso.emit(int(n.get("code", 0)), c.get("d") if c is Dictionary else null)
	elif e.has("channel_message"):
		charla.emit(e.channel_message)
	elif e.has("ping"):
		_manda({"pong": {}})


func _manda(v: Dictionary) -> bool:
	if not vivo():
		return false
	var s := JSON.stringify(v)
	enviado += s.length()
	return _ws.send_text(s) == OK


## Envía un mensaje y espera su respuesta.
func pregunta(tipo: String, v: Variant, plazo := 15.0) -> Dictionary:
	if not vivo():
		return falla("Sin conexión con el servidor")
	_cid += 1
	var k := str(_cid)
	_esperas[k] = true
	if not _manda({"cid": k, tipo: limpio(v)}):
		_esperas.erase(k)
		return falla("Sin conexión con el servidor")
	var reloj := get_tree().create_timer(plazo, true, false, true)
	var fin := func() -> void:
		if _esperas.has(k):
			_esperas.erase(k)
			_llegada.emit(k)
	reloj.timeout.connect(fin)
	while true:
		var c: String = await _llegada
		if c == k:
			break
	if reloj.timeout.is_connected(fin):
		reloj.timeout.disconnect(fin)
	if not _resp.has(k):
		return falla("Se ha perdido la conexión" if not vivo() else "El servidor tarda demasiado en responder")
	var e: Dictionary = _resp[k]
	_resp.erase(k)
	if e.has("error"):
		return falla(str(e.error.get("message", "Error")), "ws%d" % int(e.error.get("code", 0)))
	return {"ok": true, "r": e.get(tipo)  if e.has(tipo) else e}


func _abre(payload: String) -> Dictionary:
	var j: Variant = JSON.parse_string(payload)
	if not j is Dictionary:
		return falla("Respuesta no válida del servidor")
	if j.get("e", "") != "":
		return falla(j.e, j.get("c", "regla"))
	return {"ok": true, "r": j.get("r")}


## Ejecuta una petición del juego.
func llama(op: String, d: Variant = null, clave := "") -> Dictionary:
	var x := await pregunta("rpc", {"id": "fe_" + op, "payload": JSON.stringify(limpio({"k": clave, "d": d}))})
	if not x.ok:
		return x
	return _abre(x.r.get("payload", "{}"))


## Petición que cambia algo: lleva una clave única, así que tras un corte se repite sin riesgo de duplicarla.
func opera(op: String, d: Variant = null) -> Dictionary:
	var clave := Crypto.new().generate_random_bytes(12).hex_encode()
	var x := falla("Sin conexión con el servidor")
	for i in 3:
		if not vivo():
			var t := 0.0
			while not vivo() or estado != EN_LINEA:
				await get_tree().process_frame
				t += get_process_delta_time()
				if t > 20.0 or estado == APAGADA:
					return x
		x = await llama(op, d, clave)
		if x.ok or x.c != "red":
			return x
	return x


func une(run: String) -> Dictionary:
	return await pregunta("match_join", {"match_id": run})


func deja(run: String) -> void:
	if vivo():
		await pregunta("match_leave", {"match_id": run}, 5.0)


func envia(run: String, op: int, b: PackedByteArray) -> bool:
	return _manda({"match_data_send": {"match_id": run, "op_code": str(op), "data": Marshalls.raw_to_base64(b)}})


func ordena(run: String, v: Dictionary) -> bool:
	return envia(run, OP_CMD, JSON.stringify(limpio(v)).to_utf8_buffer())


func canal(destino: String, tipo: int) -> Dictionary:
	return await pregunta("channel_join", {"target": destino, "type": tipo, "persistence": true})


func historial(id: String, n := 40) -> Dictionary:
	return await _http(HTTPClient.METHOD_GET, "/v2/channel/%s?limit=%d&forward=false" % [id.uri_encode(), n], "Bearer " + _token, null)


## Amigos que escribieron mientras no había conexión: [[uid, nombre]]. Se borran al leerlos.
func pendientes() -> Array:
	var x := await _http(HTTPClient.METHOD_GET, "/v2/notification?limit=60", "Bearer " + _token, null)
	var o := []
	var ids := []
	if x.ok and x.r is Dictionary and x.r.get("notifications") is Array:
		for n in x.r.notifications:
			ids.append("ids=" + String(n.get("id", "")).uri_encode())
			if int(n.get("code", 0)) == -1:
				var c: Variant = JSON.parse_string(n.get("content", "null"))
				var par := [n.get("sender_id", ""), c.get("username", "") if c is Dictionary else ""]
				if not o.has(par):
					o.append(par)
	if not ids.is_empty():
		_http(HTTPClient.METHOD_DELETE, "/v2/notification?" + "&".join(ids), "Bearer " + _token, null)
	return o


func escribe(id: String, txt: String) -> Dictionary:
	return await pregunta("channel_message_send", {"channel_id": id, "content": JSON.stringify({"t": txt})})


## Los números de GDScript que vienen de JSON son decimales: el servidor espera enteros sin «.0».
static func limpio(v: Variant) -> Variant:
	if v is float:
		return int(v) if v == floorf(v) and absf(v) < 9e15 else v
	if v is Dictionary:
		var o := {}
		for k in v:
			o[k] = limpio(v[k])
		return o
	if v is Array or v is PackedStringArray:
		var l := []
		for x in v:
			l.append(limpio(x))
		return l
	return v
