class_name Marca
extends RefCounted
## Dirección del servidor grabada en el propio APK. Cada servidor la escribe en el archivo que reparte (server/internal/marca),
## dentro del bloque de firma, así que quien instala el juego desde su página ya entra en el sitio correcto.

const PROPIO := 0x464f524a
const MAGIA := [0x20676953204b5041, 0x3234206b636f6c42]  # «APK Sig Block 42»


## La dirección, o vacío si no lleva ninguna (o si no estamos en Android).
static func direccion() -> String:
	if OS.get_name() != "Android" or not Engine.has_singleton("AndroidRuntime"):
		return ""
	var act: Variant = Engine.get_singleton("AndroidRuntime").getActivity()
	var cl: Variant = JavaClassWrapper.wrap("java.io.RandomAccessFile")
	if act == null or cl == null:
		return ""
	var r: Variant = cl.RandomAccessFile(str(act.getPackageCodePath()), "r")
	if r == null:
		return ""
	var s := lee(r)
	r.close()
	return s


## `r`: java.io.RandomAccessFile o Fichero; ambos leen los números con el byte alto primero.
static func lee(r: Object) -> String:
	var n: int = r.length()
	if n < 64:
		return ""
	r.seek(n - 22)
	if _vuelta(r.readInt(), 4) != 0x06054b50:
		return ""
	r.seek(n - 6)
	var ind := _vuelta(r.readInt(), 4)
	if ind < 32 or ind > n - 22:
		return ""
	r.seek(ind - 24)
	var largo := _vuelta(r.readLong(), 8)
	if _vuelta(r.readLong(), 8) != MAGIA[0] or _vuelta(r.readLong(), 8) != MAGIA[1] or largo < 24 or largo > ind - 8:
		return ""
	var p := ind - largo
	while p + 12 <= ind - 24:
		r.seek(p)
		var l := _vuelta(r.readLong(), 8)
		if l < 4 or p + 8 + l > ind - 24:
			return ""
		if _vuelta(r.readInt(), 4) == PROPIO:
			var s: Variant = r.readLine() if l > 5 and l < 1200 else null
			return str(s).strip_edges() if s != null else ""
		p += 8 + l
	return ""


static func _vuelta(x: int, n: int) -> int:
	var o := 0
	for i in n:
		o = (o << 8) | (x & 255)
		x >>= 8
	return o


## Lo mismo sobre un archivo corriente, para las pruebas en el ordenador.
class Fichero extends RefCounted:
	var f: FileAccess

	func _init(ruta: String) -> void:
		f = FileAccess.open(ruta, FileAccess.READ)
		f.big_endian = true

	func length() -> int:
		return f.get_length()

	func seek(p: int) -> void:
		f.seek(p)

	func readInt() -> int:
		var x := f.get_32()
		return x - 0x100000000 if x & 0x80000000 else x

	func readLong() -> int:
		return f.get_64()

	func readLine() -> String:
		return f.get_line()
