class_name Temas
extends RefCounted
## Aspecto de cada escenario: suelos, muros, piezas y luz.
##   suelo: [base, variante, camino]  ·  kit: conjuntos de piezas con su peso
##   muro/cornisa: altura de los muros interiores o del escalón de los exteriores

const REG := {
	"bosque": {"claro": .2, "pared": "p_tierra", "cornisa": .75, "sube": .42, "techo": .82, "dens": 1.0, "hierba": [["hierba", 5], ["helecho", 3], ["flores", 1.2], ["trebol", 1]], "mata": .62},
	"montanas": {"lamp": .5, "claro": .55, "pared": "p_roca", "cornisa": 1.25, "sube": .75, "techo": .9, "dens": .8, "hierba": [["hierba_seca", 3], ["matojo", 2], ["trebol", 1]], "mata": .30},
	"desierto": {"lamp": .28, "claro": .65, "pared": "p_arenisca", "cornisa": 1.05, "sube": .6, "techo": .95, "dens": .62, "hierba": [["hierba_seca", 2], ["matojo", 3]], "mata": .12},
	"pantanos": {"claro": .2, "pared": "p_tierra", "cornisa": .5, "sube": .25, "techo": .8, "dens": 1.0, "hierba": [["junco", 4], ["helecho", 2], ["hierba", 2], ["trebol", 1]], "mata": .60},
	"congelado": {"lamp": .12, "claro": .95, "pared": "p_hielo", "cornisa": 1.0, "sube": .55, "techo": 1.0, "dens": .8, "hierba": [["hierba_nevada", 3], ["matojo", 1]], "mata": .22},
	"muertos": {"claro": .25, "pared": "p_roca", "cornisa": .7, "sube": .35, "techo": .75, "dens": .9, "hierba": [["hierba_muerta", 5], ["hierba_seca", 1]], "mata": .40},
	"dragon": {"claro": .1, "pared": "p_basalto", "cornisa": 1.15, "sube": .7, "techo": .7, "dens": .75, "hierba": [["brasas", 3], ["matojo", 1]], "mata": .16},
	"eclipse": {"claro": .1, "pared": "p_vacio", "cornisa": .9, "sube": .5, "techo": .8, "dens": .8, "hierba": [["hierba_eclipse", 4]], "mata": .34},
}

const INT := {
	"cueva_bosque": {"suelo": ["cueva", "bosque_b", "bosque_c"], "pared": "p_tierra", "kit": {"cueva": 1.0}, "luz": "#ffb45a", "amb": ["#4a6a5a", "#20281e"], "niebla": "#0c1512", "liq": "#25463a", "muro": 2.7, "natural": 1},
	"cueva_arena": {"claro": .35, "suelo": ["desierto_c", "desierto_a", "cueva"], "pared": "p_arenisca", "kit": {"cueva": 1.0, "desierto:columna,columna_rota,vasija,huesos,costillar": .5}, "luz": "#ffa03a", "amb": ["#7a5a44", "#30201a"], "niebla": "#1a100a", "liq": "#ff7a2a", "muro": 2.7, "natural": 1},
	"cueva_pantano": {"suelo": ["cueva", "pantanos_a", "pantanos_c"], "pared": "p_tierra", "kit": {"cueva": 1.0, "pantanos:seta_gigante,juncos": .5}, "luz": "#a8ff7a", "amb": ["#4a6a48", "#1c2818"], "niebla": "#0c150c", "liq": "#3a5a22", "muro": 2.6, "natural": 1},
	"cueva_hielo": {"claro": .45, "lamp": .55, "suelo": ["congelado_c", "congelado_a", "cueva"], "pared": "p_hielo", "kit": {"cueva:estalagmita_a,estalagmita_b,roca_a,risco_a,huesos,brillo": 1.0, "congelado:hielo_a,hielo_b,monticulo": .8}, "luz": "#8adcff", "amb": ["#4c6c94", "#1f2d42"], "niebla": "#0e1a28", "liq": "#4a90c8", "muro": 2.8, "natural": 1},
	"cripta": {"suelo": ["cripta", "muertos_c", "cripta"], "pared": "p_sillar", "kit": {"cripta": 1.0}, "luz": "#ffc87a", "amb": ["#4a5474", "#22222c"], "niebla": "#0b0c14", "liq": "#1f4a44", "muro": 3.0},
	"tumba": {"claro": .35, "suelo": ["templo", "desierto_b", "templo"], "pared": "p_arenisca", "kit": {"cripta:sarcofago_a,sarcofago_b,urna,osario": 1.0, "templo:columna,columna_rota,guardian,esfinge,obelisco,brasero": 1.0}, "luz": "#ffb04a", "amb": ["#80684a", "#34281e"], "niebla": "#160f08", "liq": "#ff7a2a", "muro": 3.2, "tinte": "#ffe2b0"},
	"cripta_hielo": {"claro": .55, "suelo": ["cripta", "congelado_c", "cripta"], "pared": "p_hielo", "kit": {"cripta": 1.0, "congelado:hielo_a,hielo_b": .6}, "luz": "#8ad8ff", "amb": ["#6888b0", "#283448"], "niebla": "#0c1626", "liq": "#4a90c8", "muro": 3.0, "tinte": "#d8ecff"},
	"mina": {"suelo": ["mina", "montanas_c", "mina"], "pared": "p_roca", "kit": {"montanas:mena,puntal,vagoneta,caja,farol,roca_a": 1.0, "forja:barril,lingotes": .5}, "luz": "#ffb050", "amb": ["#5a6070", "#282624"], "niebla": "#0e0d0e", "liq": "#2a3a48", "muro": 2.6, "natural": 1},
	"forja": {"suelo": ["forja", "mina", "forja"], "pared": "p_ladrillo", "kit": {"forja": 1.0}, "luz": "#ff8a3a", "amb": ["#6a5048", "#30201a"], "niebla": "#150a06", "liq": "#ff6a1a", "muro": 3.0},
	"volcan": {"suelo": ["dragon_c", "dragon_a", "cueva"], "pared": "p_basalto", "kit": {"cueva:estalagmita_a,estalagmita_b,roca_a,risco_a,huevos,huesos": 1.0, "dragon:craneo,brasero,cadena": .5}, "luz": "#ff6a2a", "amb": ["#7a4a3c", "#381c14"], "niebla": "#180805", "liq": "#ff5a1a", "muro": 2.8, "natural": 1},
	"templo": {"claro": .35, "suelo": ["templo", "desierto_b", "templo"], "pared": "p_templo", "kit": {"templo": 1.0}, "luz": "#ffc45a", "amb": ["#8a7656", "#383024"], "niebla": "#171108", "liq": "#ff8a2a", "muro": 3.2},
	"templo_agua": {"suelo": ["templo", "pantanos_c", "templo"], "pared": "p_templo", "kit": {"templo:columna,columna_rota,guardian,pila,losa,brasero": 1.0}, "luz": "#6affc8", "amb": ["#4a8078", "#1c3430"], "niebla": "#071614", "liq": "#1f6a5a", "muro": 3.0, "tinte": "#a8e8d8"},
	"observatorio": {"suelo": ["templo", "eclipse_b", "templo"], "pared": "p_estrellas", "kit": {"templo:columna,astrolabio,obelisco,pila,losa": 1.0, "biblioteca:globo,atril,libros": .6}, "luz": "#b89aff", "amb": ["#6a62a8", "#262040"], "niebla": "#0a0818", "liq": "#5a2aa0", "muro": 3.1, "tinte": "#c8b8ff"},
	"cielo": {"suelo": ["eclipse_a", "eclipse_b", "templo"], "pared": "p_vacio", "kit": {"eclipse:cristal_a,cristal_b,roca_a,arco_roto,columna,monolito,estatua,esfera,esquirlas,farol": 1.0}, "luz": "#ffc85a", "amb": ["#7a70c0", "#2a2444"], "niebla": "#120c26", "liq": "#5a2aa0", "muro": 1.1},
	"castillo": {"claro": .5, "suelo": ["castillo", "cripta", "castillo"], "pared": "p_sillar", "kit": {"castillo": 1.0}, "luz": "#ffae5a", "amb": ["#5c5a72", "#2a2428"], "niebla": "#0e0b10", "liq": "#7a1a1a", "muro": 3.2},
	"palacio": {"claro": .6, "suelo": ["castillo", "congelado_b", "castillo"], "pared": "p_hielo", "kit": {"castillo": 1.0, "congelado:hielo_a,hielo_b": .6}, "luz": "#8ad8ff", "amb": ["#7098c8", "#2c3a54"], "niebla": "#0e1a2c", "liq": "#4a90c8", "muro": 3.2, "tinte": "#d0e8ff"},
	"catedral": {"claro": .5, "suelo": ["castillo", "cripta", "castillo"], "pared": "p_sillar", "kit": {"castillo:columna,estandarte,banco,candelabro,vitral": 1.0, "cripta:estatua,velas,osario": .7}, "luz": "#ffd08a", "amb": ["#565a84", "#26243a"], "niebla": "#0b0b16", "liq": "#1f4a44", "muro": 3.4},
	"mansion": {"suelo": ["madera", "castillo", "madera"], "pared": "p_madera", "kit": {"castillo:armadura,mesa,candelabro,espejo,estandarte": 1.0, "biblioteca:estanteria_a,libros,velas": .7}, "luz": "#ffb86a", "amb": ["#5e5668", "#2a2224"], "niebla": "#0e0a0c", "liq": "#5a1a1a", "muro": 3.0},
	"casa_bruja": {"suelo": ["madera", "pantanos_b", "madera"], "pared": "p_madera", "kit": {"biblioteca": 1.0, "pantanos:seta_gigante": .3}, "luz": "#a8ff8a", "amb": ["#566a50", "#26281e"], "niebla": "#0b1009", "liq": "#4a7a22", "muro": 2.8},
	"biblioteca": {"suelo": ["madera", "eclipse_b", "templo"], "pared": "p_estrellas", "kit": {"biblioteca": 1.0, "templo:astrolabio": .3}, "luz": "#c8a8ff", "amb": ["#645c98", "#28223c"], "niebla": "#0b0918", "liq": "#5a2aa0", "muro": 3.2},
}

## Exposición: los suelos claros (arena, nieve) piden menos luz.
const EXPO := {"bosque": 1.05, "montanas": .9, "desierto": .62, "pantanos": 1.2, "congelado": .36, "muertos": 1.15, "dragon": 1.05, "eclipse": 1.0}
const PARED_ARENA := {"bosque": "p_tierra", "montanas": "p_roca", "desierto": "p_arenisca", "pantanos": "p_tierra", "congelado": "p_hielo", "muertos": "p_sillar", "dragon": "p_basalto", "eclipse": "p_estrellas"}


## Ficha completa para el tema y tipo de mapa pedidos.
static func de(tema: String, tipo: String) -> Dictionary:
	if INT.has(tema):
		var t: Dictionary = INT[tema].duplicate()
		t.interior = true
		t.sol = "#cfd8ff"
		t.sole = .30
		t.amb = [Color(t.amb[0]).darkened(.12), Color(t.amb[1]).darkened(.1)]
		t.nieblad = .012
		t.cielo = t.niebla
		t.part = {"cueva_pantano": "esporas", "templo_agua": "esporas", "volcan": "ascuas", "forja": "ascuas", "cueva_arena": "polvo", "observatorio": "estrellas", "cielo": "estrellas", "biblioteca": "estrellas", "cueva_hielo": "nieve"}.get(tema, "polvo")
		return t
	var id := tema if REG.has(tema) else "bosque"
	var r: Dictionary = REG[id].duplicate()
	var lk: Dictionary = {}
	for g in Datos.regiones:
		if g.id == id:
			lk = g.look
	r.suelo = [id + "_a", id + "_b", id + "_c"]
	r.kit = {id: 1.0}
	r.interior = false
	var am := Color(lk.get("amb", "#7a7a7a"))
	var ex: float = EXPO[id]
	am = am * ex
	r.amb = [am.lightened(.12), am.darkened(.5)]
	r.niebla = lk.get("fog", "#404040")
	r.nieblad = lk.get("fogd", .012)
	r.sol = lk.get("sun", "#ffffff")
	r.sole = float(lk.get("sune", 1.0)) * ex
	r.liq = lk.get("liquid", "#203040")
	r.cielo = lk.get("sky", ["#202020", "#404040"])[0]
	r.part = lk.get("part", "")
	r.cae = lk.get("weather", "")
	r.luz = "#ffb45a"
	r.lamp = clampf(ex, .5, 1.0)
	if tipo == "fosa":
		r.merge({"interior": true, "natural": 1, "muro": 2.6, "sole": .5, "nieblad": .014}, true)
		r.amb = [am.darkened(.12), am.darkened(.68)]
		r.niebla = Color(r.niebla).darkened(.72)
		r.cielo = r.niebla
		r.kit = {id: .8, "cueva:estalagmita_a,estalagmita_b,antorcha,brillo,huesos": .8}
	elif tipo in ["arena", "duelo"]:
		r.anillo = true
		r.pared = PARED_ARENA[id]
		r.cornisa = 2.1
	return r
