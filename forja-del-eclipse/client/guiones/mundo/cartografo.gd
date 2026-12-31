class_name Cartografo
extends RefCounted
## Plano visto desde arriba de un escenario (un punto por metro) y memoria de las zonas ya exploradas.

const REG := {
	"bosque": ["#4c5530", "#8a734c", "#1b2314", "#2f6f78"],
	"montanas": ["#716c62", "#a08d6c", "#2f3033", "#3f7f98"],
	"desierto": ["#a9875a", "#d2b27a", "#59402b", "#d9682a"],
	"pantanos": ["#4a4c2e", "#7d6a45", "#1d2114", "#4f7a35"],
	"congelado": ["#a9bccd", "#dfe9f2", "#46586c", "#3f8fc0"],
	"muertos": ["#55555e", "#85818a", "#202127", "#4b7f63"],
	"dragon": ["#54372e", "#8a5a42", "#1d1312", "#ff6a22"],
	"eclipse": ["#54476a", "#8c7ab0", "#1c1528", "#8a45e0"],
}
const BLOQUE_M := 8                       ## lado, en metros, de cada cuadro de niebla
const RADIO := 26.0


## [suelo, camino, muro, líquido] del tema.
static func colores(tema: String, tipo: String) -> Array:
	if REG.has(tema):
		var l := []
		for c in REG[tema]:
			l.append(Color(c))
		if tipo == "fosa":
			l[0] = l[0].darkened(.25)
		return l
	var t := Temas.de(tema, tipo)
	var luz := Color(t.luz)
	var s := Color(t.amb[0]).lerp(luz, .28).lightened(.10)
	return [s, s.lightened(.22), Color(t.niebla).lightened(.06), Color(t.liq).lightened(.12)]


static func pinta(m: Dictionary, c: PackedByteArray) -> Image:
	var w := int(m.w)
	var h := int(m.h)
	var k := colores(m.tema, m.tipo)
	var su: Color = k[0]
	var ca: Color = k[1]
	var mu: Color = k[2]
	var li: Color = k[3]
	var vac := Color(mu.r * .4, mu.g * .4, mu.b * .5)
	var pto := Color("#9a7448")
	var o := PackedByteArray()
	o.resize(w * h * 4)
	var i := 0
	for y in h:
		for x in w:
			var t := c[i]
			var q := su
			match t:
				1:
					q = mu
				2:
					q = li
				3:
					q = ca
				4:
					q = su.lightened(.10)
				5:
					q = vac
				6:
					q = su.darkened(.12)
				7:
					q = pto
				8:
					q = su.lightened(.18)
			var f := 1.0
			var solido := t == 1
			if x > 0 and y > 0 and x < w - 1 and y < h - 1:
				# borde claro del muro y sombra a su pie: el plano se lee de un vistazo
				var a := (int(c[i - 1] == 1) + int(c[i + 1] == 1) + int(c[i - w] == 1) + int(c[i + w] == 1))
				if solido and a < 4:
					q = mu.lerp(su, .62).lightened(.12)
				elif not solido and a > 0:
					f = .80
				elif t == 2 and (c[i - 1] != 2 or c[i + 1] != 2 or c[i - w] != 2 or c[i + w] != 2):
					f = 1.28
			f *= .95 + .10 * float((x * 73 + y * 151 + x * y * 7) % 13) / 13.0
			var j := i * 4
			o[j] = clampi(int(q.r * f * 255.0), 0, 255)
			o[j + 1] = clampi(int(q.g * f * 255.0), 0, 255)
			o[j + 2] = clampi(int(q.b * f * 255.0), 0, 255)
			o[j + 3] = 255
			i += 1
	return Image.create_from_data(w, h, false, Image.FORMAT_RGBA8, o)


## Zonas exploradas. En las regiones se recuerdan en el teléfono; en el resto duran lo que la partida.
class Memoria extends RefCounted:
	var clave := ""
	var w := 1
	var h := 1
	var v := PackedByteArray()
	var tx: ImageTexture
	var _sucia := false
	var _nuevas := 0
	var _ult := Vector2(-999, -999)

	func _init(m: Dictionary) -> void:
		w = ceili(float(m.w) / BLOQUE_M)
		h = ceili(float(m.h) / BLOQUE_M)
		v.resize(w * h)
		if m.tipo == "region":
			clave = ruta(m.info[1])
			if FileAccess.file_exists(clave):
				var b := FileAccess.get_file_as_bytes(clave)
				if b.size() == v.size():
					v = b
		elif m.tipo in ["arena", "duelo"]:
			v.fill(255)
		tx = ImageTexture.create_from_image(_im())

	static func ruta(reg: String) -> String:
		return "user://visto_%s_%s.bin" % [Red.uid.left(8), reg]

	func _im() -> Image:
		return Image.create_from_data(w, h, false, Image.FORMAT_L8, v)

	## Descubre lo que rodea a `p`. Devuelve si hay algo nuevo.
	func ve(p: Vector2, r := RADIO) -> bool:
		if p.distance_squared_to(_ult) < 4.0:
			return false
		_ult = p
		var n := false
		var a := p / BLOQUE_M
		var q := r / BLOQUE_M
		for y in range(maxi(0, floori(a.y - q)), mini(h, ceili(a.y + q) + 1)):
			for x in range(maxi(0, floori(a.x - q)), mini(w, ceili(a.x + q) + 1)):
				var i := y * w + x
				if v[i] != 255 and Vector2(x + .5, y + .5).distance_to(a) < q:
					v[i] = 255
					n = true
					_nuevas += 1
		if n:
			tx.update(_im())
			_sucia = true
			if _nuevas > 12:
				guarda()
		return n

	func sabe(p: Vector2) -> bool:
		var x := floori(p.x / BLOQUE_M)
		var y := floori(p.y / BLOQUE_M)
		return x >= 0 and y >= 0 and x < w and y < h and v[y * w + x] > 0

	func parte() -> float:
		return float(v.count(255)) / maxf(1.0, v.size())

	func guarda() -> void:
		if clave == "" or not _sucia:
			return
		var f := FileAccess.open(clave, FileAccess.WRITE)
		if f:
			f.store_buffer(v)
			_sucia = false
			_nuevas = 0
