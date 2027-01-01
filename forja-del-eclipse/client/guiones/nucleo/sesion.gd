extends Node
## Copia local de la cuenta. El servidor manda: aquí solo se aplican sus paquetes de cambios.

signal cambia(que: Dictionary)         ## conjuntos cambiados: cur, mat, it, ch, doc, gremio, mundo
signal ganado(g: Dictionary)
signal hecho(av: Array)                ## logros, misiones y otros avisos de progreso
signal entra_en(e: Dictionary)         ## hay una partida en curso a la que volver

var E := {}
var _ver := {}
var srv := {}
var partida: Variant = null
var sala: Variant = null
var cola: Variant = null               ## {modo, seg}: al entrar seguía buscando rival
var _desfase := 0.0                    ## hora del servidor − hora del teléfono
var _items := {}


func _ready() -> void:
	Red.aviso.connect(func(c: int, d: Variant) -> void:
		if c == 11:  # cambios de la cuenta que no vienen de una petición propia
			aplica(d))


func dentro() -> bool:
	return not E.is_empty()


## Pide el estado completo. Devuelve {ok, e, c}; c = "sin_cuenta" si falta elegir nombre.
func recarga() -> Dictionary:
	var x := await Red.llama("entrar")
	if x.ok:
		pon(x.r)
	return x


func pon(e: Dictionary) -> void:
	srv = e.get("srv", srv)
	partida = e.get("partida")
	sala = e.get("sala")
	cola = e.get("cola")
	for k in ["it", "ch"]:
		if not e.get(k) is Array:
			e[k] = []
	for k in ["cur", "mat", "doc"]:
		if not e.get(k) is Dictionary:
			e[k] = {}
	E = e
	_ver.clear()
	_items.clear()
	for it in E.it:
		_items[int(it.id)] = _entero(it)
	for h in E.ch:
		_heroe_entero(h)
	_reloj(e.get("mundo", {}).get("t", 0))
	if heroe().is_empty() and not E.ch.is_empty():
		Config.pon("heroe", int(E.ch[0].id))
	Config.pon_conocida(true)
	cambia.emit({"cur": 1, "mat": 1, "it": 1, "ch": 1, "doc": 1, "gremio": 1, "mundo": 1})


func vacia() -> void:
	E = {}
	_items.clear()
	_ver.clear()
	partida = null
	sala = null


func _reloj(t: float) -> void:
	if t > 0:
		_desfase = t - Time.get_unix_time_from_system()


## Hora del servidor (segundos).
func ahora() -> float:
	return Time.get_unix_time_from_system() + _desfase


func _pasa(v: float, k: String) -> bool:
	if v <= _ver.get(k, 0.0):
		return false
	_ver[k] = v
	return true


## Incorpora un paquete de cambios (los tardíos o repetidos no pisan datos más nuevos).
func aplica(x: Variant) -> void:
	if not x is Dictionary or E.is_empty():
		return
	_reloj(x.get("t", 0))
	var v: float = x.get("v", 0)
	var que := {}
	if v != 0 and v > E.v:
		for par in [["cur", "c:"], ["mat", "m:"]]:
			var d: Variant = x.get(par[0])
			if d is Dictionary:
				for k in d:
					if _pasa(v, par[1] + k):
						E[par[0]][k] = d[k]
						que[par[0]] = 1
		for it in _l(x, "it"):
			if _pasa(v, "i:%d" % int(it.id)):
				_quita(int(it.id))
				_entero(it)
				E.it.append(it)
				_items[int(it.id)] = it
				que.it = 1
		for id in _l(x, "del"):
			if _pasa(v, "i:%d" % int(id)):
				_quita(int(id))
				que.it = 1
		for h in _l(x, "ch"):
			que.ch = 1
			var i := 0
			while i < E.ch.size() and E.ch[i].id != h.id:
				i += 1
			if i == E.ch.size():
				_ver["p:%d" % int(h.id)] = v
				_ver["h:%d" % int(h.id)] = v
				E.ch.append(_heroe_entero(h))
				continue
			var pw: Variant = E.ch[i].get("pw", 0)
			var est: Variant = E.ch[i].get("est")
			if float(h.get("pw", 0)) > 0 and _pasa(v, "p:%d" % int(h.id)):
				pw = h.pw
				est = h.get("est")
			if _pasa(v, "h:%d" % int(h.id)):
				E.ch[i] = _heroe_entero(h)
			E.ch[i].pw = pw
			E.ch[i].est = est
		var dc: Variant = x.get("doc")
		if dc is Dictionary:
			for k in dc:
				if _pasa(v, "d:" + k):
					if dc[k] == null:
						E.doc.erase(k)
					else:
						E.doc[k] = dc[k]
					que.doc = 1
	if not que.is_empty():
		cambia.emit(que)
	if x.get("gan") is Dictionary:
		x.gan.av = x.get("av")  # quien enseña el botín sabe así qué piezas tendrán su propia escena
		ganado.emit(x.gan)
	if x.get("av") is Array and not x.av.is_empty():
		hecho.emit(x.av)


## El servidor calla los campos que valen cero o están vacíos: aquí se completan para que nadie tropiece con ellos.
static func _entero(it: Dictionary) -> Dictionary:
	it.merge({"p": 0, "e": "", "et": 0, "s": 0, "y": 0, "n": 0, "b": "", "eq": "", "k": false, "w": false, "st": false, "c": 0})
	for k in ["a", "g", "ln"]:
		if not it.get(k) is Array:
			it[k] = []
	return it


static func _heroe_entero(h: Dictionary) -> Dictionary:
	h.merge({"aura": "", "title": "", "lib": 0})
	return h


static func _l(d: Dictionary, k: String) -> Array:
	var v: Variant = d.get(k)
	return v if v is Array else []


func _quita(id: int) -> void:
	_items.erase(id)
	for i in E.it.size():
		if int(E.it[i].id) == id:
			E.it.remove_at(i)
			return


## Operación de la cuenta: aplica los cambios y devuelve {ok, r: resultado, e, c}.
func opera(op: String, d: Variant = null) -> Dictionary:
	var x := await Red.opera(op, d)
	if x.ok and x.r is Dictionary:
		aplica(x.r)
		return {"ok": true, "r": x.r.get("res"), "s": x.r}
	return x


# ───────────────────────── consultas ─────────────────────────
func heroe() -> Dictionary:
	for h in E.get("ch", []):
		if int(h.id) == int(Config.v("heroe")):
			return h
	return {}


func item(id: Variant) -> Dictionary:
	return _items.get(int(id), {})


func moneda(k: String) -> int:
	return int(E.get("cur", {}).get(k, 0))


func material(k: String) -> int:
	return int(E.get("mat", {}).get(k, 0))


func doc(k: String, defecto: Variant = null) -> Variant:
	var d: Variant = E.get("doc", {}).get(k)
	return defecto if d == null else d


## Objetos que lleva puestos un héroe: ranura → objeto.
func equipo(id := -1) -> Dictionary:
	if id < 0:
		id = int(heroe().get("id", 0))
	var o := {}
	for it in E.get("it", []):
		if it.get("eq", "") != "" and int(it.get("c", 0)) == id:
			o[it.eq] = it
	return o


func bolsa(alijo := false) -> Array:
	return E.get("it", []).filter(func(it: Dictionary) -> bool: return it.get("eq", "") == "" and it.get("st", false) == alijo)
