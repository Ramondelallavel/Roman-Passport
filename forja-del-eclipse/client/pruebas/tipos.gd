extends Node
## Comprueba que cada bucle con tipo sobre `Datos` recorre de verdad elementos de ese tipo.
## Un `for k: String in lista_de_diccionarios` compila pero revienta al ejecutarse; aquí se detecta sin abrir pantallas.

const TIPOS := {"String": TYPE_STRING, "int": TYPE_INT, "float": TYPE_FLOAT, "Dictionary": TYPE_DICTIONARY, "Array": TYPE_ARRAY}


func _ready() -> void:
	var n := 0
	var mal := 0
	var re := RegEx.create_from_string("for\\s+(\\w+)\\s*:\\s*(\\w+)\\s+in\\s+(Datos\\.[\\w\\.\\(\\)]+)\\s*(?=:|if)")
	for ruta in _guiones("res://guiones"):
		var lin := 0
		for l in FileAccess.get_file_as_string(ruta).split("\n"):
			lin += 1
			for m in re.search_all(l):
				var e := Expression.new()
				if e.parse(m.get_string(3).trim_prefix("Datos.").trim_suffix("."), []) != OK:
					continue
				var v: Variant = e.execute([], Datos, false)
				if e.has_execute_failed():
					continue
				n += 1
				var o: Array = v.keys() if v is Dictionary else (v if v is Array else [])
				var t: int = TIPOS.get(m.get_string(2), -1)
				if t < 0 or o.is_empty():
					continue
				if o.any(func(x: Variant) -> bool: return typeof(x) != t):
					mal += 1
					print("✘ %s:%d  %s" % [ruta, lin, l.strip_edges()])
	print("bucles comprobados: %d · con tipo equivocado: %d" % [n, mal])
	get_tree().quit(1 if mal else 0)


func _guiones(d: String) -> Array[String]:
	var o: Array[String] = []
	for f in DirAccess.get_files_at(d):
		if f.ends_with(".gd"):
			o.append(d.path_join(f))
	for s in DirAccess.get_directories_at(d):
		o.append_array(_guiones(d.path_join(s)))
	return o
