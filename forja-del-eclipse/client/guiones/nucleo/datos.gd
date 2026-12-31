extends Node
## Contenido del juego (los mismos ficheros que usa el servidor) con índices por identificador.
## Si el servidor publica un contenido más nuevo se descarga, se comprueba y se guarda en el teléfono.

const FICHEROS := ["clases", "codice", "economia", "enemigos", "estados", "jefes", "misiones", "objetos", "regiones"]
const ELEM := ["fis", "fue", "hie", "ray", "som", "luz", "nat"]
const ELEM_N := {"fis": "Físico", "fue": "Fuego", "hie": "Hielo", "ray": "Rayo", "som": "Sombra", "luz": "Sagrado", "nat": "Naturaleza"}
const CLASE_C := {"barbaro": Color("e2482d"), "caballero": Color("d8b04a"), "asesino": Color("c9d14a"), "mago": Color("3f7dff"), "cazador": Color("5fc36a"), "paladin": Color("ffd76a"), "nigromante": Color("6fe0b0"), "druida": Color("86d94f"), "forjarrunas": Color("ff9a2e"), "segador": Color("c06bff")}
const ELEM_C := [Color("ffe6c8"), Color("ff7a2a"), Color("7fd4ff"), Color("8fb0ff"), Color("a45cff"), Color("ffe07a"), Color("7de05a")]

var bruto := {}
var huella := ""
var clases := {}          ## id → clase
var lista_clases: Array = []
var acciones := {}        ## id → acción (habilidades, básicos, ataques de enemigos, jefes e invocaciones)
var hab_clase := {}       ## id de habilidad → id de clase
var estados := {}
var mobs := {}
var elites := {}
var jefes := {}
var mascotas := {}
var regiones: Array = []
var reg := {}
var difs: Array = []
var eclipse := {}
var mazmorras := {}       ## id → ficha (con «reg»)
var arenas := {}
var secretos := {}
var npcs := {}
var objetos := {}         ## definición de objeto → ficha
var conjuntos := {}
var stats := {}
var rarezas: Array = []
var ranuras: Array = []
var gemas := {}
var encantos := {}
var afijos := {}
var monedas := {}
var materiales := {}
var cofres := {}
var titulos := {}
var logros := {}
var misiones := {}
var capitulos := {}
var tareas := {}          ## diarias, semanales y de gremio
var eventos := {}
var cosmeticos := {}
var econ := {}
var paginas := {}
var consejos: Array = []


func _ready() -> void:
	carga()


func carga() -> void:
	for f in FICHEROS:
		bruto[f] = lee(f)
	var v: Variant = lee("version")
	huella = v.hash if v is Dictionary else ""
	_indiza()


func lee(n: String) -> Variant:
	var u := "user://datos/%s.json" % n
	if FileAccess.file_exists("user://datos/version.json") and FileAccess.file_exists(u):
		var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(u))
		if j != null:
			return j
	return JSON.parse_string(FileAccess.get_file_as_string("res://datos/%s.json" % n))


static func _por_id(l: Array) -> Dictionary:
	var o := {}
	for x in l:
		o[x.id] = x
	return o


func _indiza() -> void:
	lista_clases = bruto.clases.classes
	clases = _por_id(lista_clases)
	acciones.clear()
	hab_clase.clear()
	for c in lista_clases:
		for a in c.basic + c.skills:
			acciones[a.id] = a
			hab_clase[a.id] = c.id
	mascotas = _por_id(bruto.clases.pets)
	mobs = _por_id(bruto.enemigos.mobs)
	elites = _por_id(bruto.enemigos.elites)
	jefes = _por_id(bruto.jefes)
	for g in [mascotas, mobs, jefes]:
		for k in g:
			for a in g[k].get("attacks", []):
				acciones[a.id] = a
	for i in 3:
		acciones["oso_%d" % (i + 1)] = {"id": "oso_%d" % (i + 1), "name": "Zarpazo", "anim": ["2h_a", "2h_b", "2h_slam"][i], "rec": [.46, .46, .62][i], "steps": [{"at": [.18, .18, .3][i]}]}
	estados = _por_id(bruto.estados)
	regiones = bruto.regiones.regions
	reg = _por_id(regiones)
	difs = bruto.regiones.diffs
	eclipse = _por_id(bruto.regiones.eclipse_affixes)
	mazmorras.clear()
	arenas.clear()
	secretos.clear()
	npcs.clear()
	for r in regiones:
		for d in r.dungeons:
			d.reg = r.id
			mazmorras[d.id] = d
		r.arena.reg = r.id
		arenas[r.arena.id] = r.arena
		for s in r.secrets:
			s.reg = r.id
			secretos[s.id] = s
		for n in r.npcs:
			n.reg = r.id
			npcs[n.id] = n
	var o: Dictionary = bruto.objetos
	objetos = _por_id(o.bases + o.uniques + o.set_items)
	conjuntos = _por_id(o.sets)
	stats = o.stats
	rarezas = o.rarities
	ranuras = o.slots
	gemas = _por_id(o.gems)
	encantos = _por_id(o.enchants)
	afijos = _por_id(o.affixes)
	econ = bruto.economia
	monedas = _por_id(econ.currencies)
	materiales = _por_id(econ.materials)
	cofres = econ.chests
	titulos = _por_id(econ.titles)
	logros = _por_id(econ.achievements)
	eventos = _por_id(econ.events)
	cosmeticos = _por_id(econ.cosmetics)
	for g: Dictionary in [jefes, materiales, eventos]:  # «sin región» llega como null y casi todo espera un texto
		for x: Dictionary in g.values():
			if x.get("reg") == null:
				x.reg = ""
	misiones = _por_id(bruto.misiones.quests)
	capitulos.clear()
	for c in bruto.misiones.chapters:
		capitulos[c.get("reg", c.get("id", ""))] = c
	tareas = _por_id(bruto.misiones.daily + bruto.misiones.weekly + bruto.misiones.guild)
	paginas = bruto.codice.pages
	consejos = bruto.codice.tips


## Descarga el contenido del servidor si no coincide con el de la aplicación.
func iguala(h: String) -> bool:
	if h == "" or h == huella:
		return true
	var nuevo := {}
	for f in FICHEROS + ["version"]:
		var x := await Red._http(HTTPClient.METHOD_GET, "/forja/datos/%s.json" % f, "", null, 30.0)
		if not x.ok or x.r == null:
			return false
		nuevo[f] = x.r
	if nuevo.version.get("hash", "") != h:
		return false
	DirAccess.make_dir_recursive_absolute("user://datos")
	for f in FICHEROS + ["version"]:  # la versión, la última: si se corta antes, siguen valiendo los de la aplicación
		var a := FileAccess.open("user://datos/%s.json" % f, FileAccess.WRITE)
		if a == null:
			return false
		a.store_string(JSON.stringify(nuevo[f]))
		a.close()
	carga()
	return huella == h


# ───────────────────────── consultas ─────────────────────────
func unidad(def: String) -> Dictionary:
	return mobs.get(def, jefes.get(def, mascotas.get(def, {})))


func rareza_c(r: Variant) -> Color:
	return Color(rarezas[clampi(int(r), 0, 6)].color)


func rareza_n(r: Variant) -> String:
	return rarezas[clampi(int(r), 0, 6)].name


func estado_c(id: String) -> Color:
	return Color(estados[id].color) if estados.has(id) else Color("ffd98a")


## Nombre legible de un destino de juego.
func lugar(modo: String, ref: String) -> String:
	match modo:
		"region":
			return reg.get(ref, {}).get("name", "Región")
		"mazmorra":
			return mazmorras.get(ref, {}).get("name", "Mazmorra")
		"arena":
			return arenas.get(ref, {}).get("name", "Arena")
		"altar", "secreto", "evento", "mundial", "gremio":
			return jefes.get(ref, {}).get("name", "Jefe")
		"fosa":
			return "La Fosa Infinita"
		"jcj":
			return {"duelo": "Coliseo · Duelo", "parejas": "Coliseo · Parejas", "caos": "Coliseo · Caos"}.get(ref, "Coliseo")
	return ref


## Calidad de una gema, concordando con su nombre: «Rubí Perfecto», «Esmeralda Perfecta».
func calidad_gema(q: int, gema := "") -> String:
	var l: Array = bruto.objetos.gem_q
	var n: String = l[clampi(q, 0, l.size() - 1)]
	if gema != "" and not gema in ["g_esmeralda", "g_amatista"] and n.ends_with("a"):
		n = n.left(-1) + "o"
	return n


func moneda_n(k: String) -> String:
	return monedas.get(k, {}).get("name", k)


## Preposición y artículo ante un nombre propio: con("a", región) → «al Bosque de los Condenados».
static func con(prep: String, x: Dictionary) -> String:
	var n: String = x.get("name", "")
	var art: String = x.get("art", "")
	for a in ["El ", "La ", "Los ", "Las "]:
		if n.begins_with(a):
			art = a.strip_edges().to_lower()
			n = n.substr(a.length())
			break
	if art == "el" and prep in ["a", "de"]:
		return ("al " if prep == "a" else "del ") + n
	return " ".join([prep, art, n].filter(func(s: String) -> bool: return s != ""))


static func miles(n: Variant) -> String:
	var s := str(absi(int(n)))
	var o := ""
	while s.length() > 3:
		o = "." + s.right(3) + o
		s = s.left(-3)
	return ("-" if int(n) < 0 else "") + s + o


static func corto(n: Variant) -> String:
	var v := float(n)
	if v >= 1e9:
		return ("%.1f" % (v / 1e9)).trim_suffix(".0").replace(".", ",") + " MM"
	if v >= 1e6:
		return ("%.1f" % (v / 1e6)).trim_suffix(".0").replace(".", ",") + " M"
	if v >= 1e4:
		return ("%.1f" % (v / 1e3)).trim_suffix(".0").replace(".", ",") + " k"
	return miles(v)


static func tiempo(s: float) -> String:
	var t := maxi(0, int(ceilf(s)))
	@warning_ignore("integer_division")
	if t >= 86400:
		return "%d d %d h" % [t / 86400, (t % 86400) / 3600]
	@warning_ignore("integer_division")
	if t >= 3600:
		return "%d h %d min" % [t / 3600, (t % 3600) / 60]
	@warning_ignore("integer_division")
	return "%d:%02d" % [t / 60, t % 60]
