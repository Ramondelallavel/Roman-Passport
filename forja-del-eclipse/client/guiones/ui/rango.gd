class_name Rango
extends RefCounted
## Rangos del Coliseo según la puntuación.

static func de(r: float) -> Dictionary:
	var o: Dictionary = Datos.econ.pvp.ranks[0]
	for x: Dictionary in Datos.econ.pvp.ranks:
		if r >= float(x.r):
			o = x
	return o


## El rango siguiente, o vacío si ya es el último.
static func siguiente(r: float) -> Dictionary:
	for x: Dictionary in Datos.econ.pvp.ranks:
		if r < float(x.r):
			return x
	return {}
