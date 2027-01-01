extends Pantalla
## Créditos, licencias de lo que se usa y privacidad.

const TXT := """[center][font_size=30][color=#ffcf72]FORJA DEL ECLIPSE: REINOS DE GUERRA[/color][/font_size]
Versión %s[/center]

[b][color=#ffcf72]El juego[/color][/b]
Mundo, historia, personajes, jefes, reglas, interfaz, modelos, texturas, ilustraciones, música y efectos hechos para este juego con ayuda de inteligencia artificial. La portada y el mapa del mundo son imágenes de los propios modelos del juego.

[b][color=#ffcf72]Motor y servidor[/color][/b]
[b]Godot Engine[/b] — © 2014-presente, colaboradores de Godot Engine; © 2007-2014 Juan Linietsky y Ariel Manzur. Licencia MIT. godotengine.org/license
[b]Nakama[/b] — © Heroic Labs. Licencia Apache 2.0. github.com/heroiclabs/nakama
[b]PostgreSQL[/b] — © The PostgreSQL Global Development Group. Licencia PostgreSQL.
[b]Caddy[/b] — © Matthew Holt y colaboradores. Licencia Apache 2.0.

[b][color=#ffcf72]Iconos[/color][/b]
Los glifos de la interfaz proceden de [b]Game-icons.net[/b], de Lorc, Delapouite y colaboradores, con licencia Creative Commons Reconocimiento 3.0 (CC BY 3.0), recoloreados y combinados sobre fondos propios. game-icons.net · creativecommons.org/licenses/by/3.0

[b][color=#ffcf72]Anatomía y movimiento[/color][/b]
Proporciones del cuerpo humano a partir de [b]MakeHuman[/b] (CC0). Esqueletos y animaciones de base de [b]Mesh2Motion[/b] (CC0), con ajustes y animaciones propias.

[b][color=#ffcf72]Música y sonido[/color][/b]
Composición, mezcla, ambientes y efectos propios. Las notas musicales se tocan con el banco de instrumentos [b]FluidR3 GM[/b] — © 2000-2002, 2008 Frank Wen. Licencia MIT.

[b][color=#ffcf72]Letra[/color][/b]
[b]Alegreya Sans[/b] — © Juan Pablo del Peral, Huerta Tipográfica. SIL Open Font License 1.1.
[b]Cinzel[/b] y [b]Cinzel Decorative[/b] — © Natanael Gama. SIL Open Font License 1.1.

[b][color=#ffcf72]Biblioteca del motor[/color][/b]
%s

[b][color=#ffcf72]Tus datos[/color][/b]
El juego guarda en su servidor un identificador del teléfono, tu nombre de jugador, tus héroes y su progreso, y el correo solo si tú lo enlazas. No hay anuncios ni compras, y no se comparten datos con nadie. Puedes borrar la cuenta cuando quieras en Ajustes → Cuenta.
"""


func _init() -> void:
	super()
	monedas = []


func monta() -> void:
	titulo = "Créditos y licencias"
	super()
	var l := PackedStringArray()
	for x in Engine.get_copyright_info():
		if x.name != "Godot Engine":
			l.append(String(x.name))
	var r := Ui.rico(TXT % [Config.VERSION, "Incluye además componentes libres con sus propias licencias: " + ", ".join(l) + "."], 17)
	var m := Ui.margen(r, 30, 16, 30, 20)
	var p := Ui.panel("", Ui.desliza(m))
	p.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var c := Ui.col(8)
	c.add_child(p)
	var f := Ui.fil(12)
	f.alignment = BoxContainer.ALIGNMENT_CENTER
	f.add_child(Ui.b("Licencias completas", "gris", _textos, 17))
	if Sesion.srv is Dictionary and Red.url() != "":
		f.add_child(Ui.b("Política de privacidad", "gris", func() -> void: OS.shell_open(Red.url() + "/forja/privacidad"), 17))
	c.add_child(f)
	cuerpo.add_child(c)


## Textos íntegros de las licencias, como piden sus autores.
func _textos() -> void:
	var d := Ui.dialogo("Licencias", 900)
	var s := ""
	var li := Engine.get_license_info()
	s += Engine.get_license_text() + "\n\n"
	for k in li:
		s += "———— %s ————\n%s\n\n" % [k, li[k]]
	var t := TextEdit.new()
	t.editable = false
	t.text = s
	t.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	t.custom_minimum_size = Vector2(0, 440)
	t.add_theme_font_size_override("font_size", 14)
	d[1].add_child(t)
	d[1].add_child(Ui.b("Cerrar", "oro", func() -> void: Ui.quita_dialogo(d[0])))
