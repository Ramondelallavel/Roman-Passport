extends Pantalla
## Menú general. En plena partida ofrece también seguir o abandonarla.

const LISTA := [["heroe", "me_habilidades", "Héroe"], ["inventario", "me_bolsa", "Inventario"], ["misiones", "me_misiones", "Misiones"], ["mapa", "me_mapa", "Mapa"],
	["multijugador", "me_grupo", "Multijugador"], ["amigos", "me_amigos", "Amigos"], ["gremio", "me_gremio", "Gremio"], ["chat", "me_chat", "Chat"],
	["jefes", "me_jefe", "Jefes"], ["coliseo", "me_pvp", "Coliseo"], ["fosa", "me_fosa", "Fosa Infinita"], ["clasificaciones", "me_ranking", "Ranking"],
	["logros", "me_logros", "Logros"], ["temporada", "me_temporada", "Temporada"], ["prestigio", "me_prestigio", "Prestigio"], ["codice", "me_codice", "Códice"],
	["tienda", "me_tienda", "Tienda"], ["correo", "me_correo", "Correo"], ["perfil", "me_perfil", "Perfil"], ["heroes", "me_heroes", "Cambiar héroe"], ["ajustes", "me_ajustes", "Ajustes"]]

var _m: GridContainer
var _abajo: HBoxContainer


func _init() -> void:
	super()
	opaca = false


func monta() -> void:
	titulo = "Menú"
	super()
	var c := Ui.col(14)
	c.alignment = BoxContainer.ALIGNMENT_CENTER
	cuerpo.add_child(c)
	_m = Ui.malla(7, 22, 16)
	_m.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	c.add_child(_m)
	_abajo = Ui.fil(16)
	_abajo.alignment = BoxContainer.ALIGNMENT_CENTER
	c.add_child(_abajo)


func abre(_a: Dictionary) -> void:
	_pinta()


func refresca(_q: Dictionary) -> void:
	_pinta()


func _pinta() -> void:
	Pantalla.vacia(_m)
	Pantalla.vacia(_abajo)
	var p := Novedades.yo.partida
	pon_titulo("Menú" if p == null else "Pausa · la partida sigue en marcha")
	var h := Sesion.heroe()
	for q in LISTA:
		if p and q[0] == "heroes":
			continue
		var b := BotonMenu.new(q[1], q[2], func() -> void:
			if q[0] == "amigos":
				Ui.abre("multijugador", {"ver": "amigos"})
			elif q[0] == "logros":
				Ui.abre("misiones", {"ver": "logros"})
			else:
				Ui.abre(q[0]), 84)
		match q[0]:
			"correo":
				b.aviso = int(Sesion.E.get("correo", 0))
			"chat":
				b.aviso = Charla.sin_leer()
			"misiones":
				b.aviso = Progreso.por_cobrar()
			"temporada":
				b.aviso = Plaza.por_cobrar_temporada()
			"heroe":
				b.aviso = -1 if int(h.get("pts", 0)) > 0 else 0
			"multijugador":
				b.aviso = Grupo.ms.size() if Grupo.ms.size() > 1 else 0
		_m.add_child(b)
	if p:
		_boton("Seguir jugando", "oro", func() -> void: Ui.cierra_todo())
		_boton("Salir de la partida", "rojo", _sal)
	else:
		_boton("Volver al campamento", "oro", func() -> void: Ui.cierra_todo())
		_boton("Créditos y licencias", "gris", func() -> void: Ui.abre("creditos"))


func _boton(t: String, e: String, cb: Callable) -> void:
	var b := Ui.b(t, e, cb, 20)
	b.custom_minimum_size = Vector2(270, 60)
	_abajo.add_child(b)


func _sal() -> void:
	var p := Novedades.yo.partida
	if p == null:
		return
	var t := "Si abandonas ahora, perderás la recompensa final. Lo que ya has recogido es tuyo."
	var b := "Salir"
	match String(p.destino.get("modo", "")):
		"region":
			t = "Volverás al campamento. Todo lo que has conseguido está guardado."
		"arena":
			t = "Se guardará tu marca: cuentan las oleadas completas. Todo lo que has recogido es tuyo."
			b = "Retirarme"
		"fosa":
			t = "Se guardará tu marca: cuenta el último piso superado. Todo lo que has recogido es tuyo."
			b = "Retirarme"
	if await Ui.pregunta("Salir de la partida", t, [b, "Seguir jugando"], ["rojo", "oro"]) == 0:
		Ui.cierra_todo()
		if is_instance_valid(p):
			p.sal()
