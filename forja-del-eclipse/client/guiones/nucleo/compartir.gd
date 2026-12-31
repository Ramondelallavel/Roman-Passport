class_name Compartir
extends RefCounted
## Envía un texto con el menú «Compartir» del teléfono; donde no existe, lo copia al portapapeles.

static func texto(t: String, titulo := "Compartir") -> void:
	if OS.get_name() == "Android" and Engine.has_singleton("AndroidRuntime"):
		var act: Variant = Engine.get_singleton("AndroidRuntime").getActivity()
		var I: Variant = JavaClassWrapper.wrap("android.content.Intent")
		if act and I:
			var i: Variant = I.Intent()
			i.setAction(I.ACTION_SEND)
			i.putExtra(I.EXTRA_TEXT, t)
			i.setType("text/plain")
			act.startActivity(I.createChooser(i, titulo))
			return
	copia(t, "Invitación copiada: pégala donde quieras")


static func copia(t: String, aviso := "Copiado") -> void:
	DisplayServer.clipboard_set(t)
	Ui.aviso(aviso, "bueno")


## Invitación a una sala, con enlace para quien aún no tiene el juego.
static func sala(cod: String) -> void:
	var u: String = Sesion.srv.get("url", "") if Sesion.srv is Dictionary else ""
	var s := "¡Únete a mi partida en Forja del Eclipse! Código de sala: %s" % cod
	if u != "":
		s += "\n%s/forja/unirse/%s" % [u.trim_suffix("/"), cod]
	texto(s, "Invitar a la sala")
