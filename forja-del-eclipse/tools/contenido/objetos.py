"""Objetos: tipos de arma, armaduras, joyas, objetos únicos, conjuntos, afijos, poderes, runas."""
from dsl import *
from clases import al

# --------------------------------------------------------------------------- estadísticas
# base: valor a nivel de objeto 1; g: crecimiento por nivel de objeto; pct: es porcentaje
STATS = {
    "atk": {"name": "Ataque", "fmt": "+{v}"},
    "def": {"name": "Defensa", "fmt": "+{v}"},
    "hp": {"name": "Vida", "fmt": "+{v}"},
    "atk%": {"name": "Ataque", "pct": True}, "def%": {"name": "Defensa", "pct": True}, "hp%": {"name": "Vida", "pct": True},
    "crit": {"name": "Prob. de crítico", "pct": True}, "critd": {"name": "Daño crítico", "pct": True},
    "as": {"name": "Velocidad de ataque", "pct": True}, "ms": {"name": "Velocidad de movimiento", "pct": True},
    "cdr": {"name": "Reducción de reutilización", "pct": True}, "ls": {"name": "Robo de vida", "pct": True},
    "pen": {"name": "Penetración", "pct": True}, "dmg": {"name": "Daño total", "pct": True},
    "dmg_boss": {"name": "Daño a jefes", "pct": True}, "dmg_elite": {"name": "Daño a élites", "pct": True},
    "d_fis": {"name": "Daño físico", "pct": True}, "d_fue": {"name": "Daño de fuego", "pct": True},
    "d_hie": {"name": "Daño de hielo", "pct": True}, "d_ray": {"name": "Daño de rayo", "pct": True},
    "d_som": {"name": "Daño de sombra", "pct": True}, "d_luz": {"name": "Daño sagrado", "pct": True},
    "d_nat": {"name": "Daño de naturaleza", "pct": True},
    "r_fue": {"name": "Resistencia al fuego", "pct": True}, "r_hie": {"name": "Resistencia al hielo", "pct": True},
    "r_ray": {"name": "Resistencia al rayo", "pct": True}, "r_som": {"name": "Resistencia a la sombra", "pct": True},
    "r_luz": {"name": "Resistencia sagrada", "pct": True}, "r_nat": {"name": "Resistencia a la naturaleza", "pct": True},
    "r_all": {"name": "Todas las resistencias", "pct": True},
    "eva": {"name": "Evasión", "pct": True}, "blk": {"name": "Prob. de bloqueo", "pct": True}, "blkp": {"name": "Daño bloqueado", "pct": True},
    "regen": {"name": "Vida por segundo", "fmt": "+{v}"}, "regen%": {"name": "Vida máx. por segundo", "pct": True},
    "res": {"name": "Generación de recurso", "pct": True}, "area": {"name": "Área de efecto", "pct": True},
    "healp": {"name": "Poder de curación", "pct": True}, "shp": {"name": "Poder de escudos", "pct": True},
    "brk": {"name": "Poder de Quiebre", "pct": True}, "mf": {"name": "Fortuna", "pct": True},
    "gold": {"name": "Oro encontrado", "pct": True}, "xp": {"name": "Experiencia", "pct": True},
    "thorns": {"name": "Espinas", "pct": True}, "dur": {"name": "Duración de estados", "pct": True},
    "dot": {"name": "Daño en el tiempo", "pct": True}, "summ": {"name": "Daño de invocaciones", "pct": True},
    "red": {"name": "Reducción de daño", "pct": True}, "healin": {"name": "Curación recibida", "pct": True},
    "hit": {"name": "Precisión", "pct": True},
}

# mult: multiplicador de la estadística principal · afijos: número · venta/desguace: rendimiento
RAREZAS = [
    {"id": 0, "key": "comun", "name": "Común", "color": "#b8b8b8", "mult": 1.00, "aff": 0, "max_plus": 5, "w": 6000},
    {"id": 1, "key": "poco_comun", "name": "Poco común", "color": "#4fc84f", "mult": 1.12, "aff": 1, "max_plus": 8, "w": 2700},
    {"id": 2, "key": "rara", "name": "Rara", "color": "#3f8cff", "mult": 1.28, "aff": 2, "max_plus": 10, "w": 980},
    {"id": 3, "key": "epica", "name": "Épica", "color": "#b04dff", "mult": 1.48, "aff": 3, "max_plus": 12, "w": 245},
    {"id": 4, "key": "legendaria", "name": "Legendaria", "color": "#ff9a1f", "mult": 1.72, "aff": 4, "max_plus": 15, "w": 34},
    {"id": 5, "key": "mitica", "name": "Mítica", "color": "#ff3b4e", "mult": 2.00, "aff": 5, "max_plus": 18, "w": 2.6},
    {"id": 6, "key": "ancestral", "name": "Ancestral", "color": "#59f0ff", "mult": 2.35, "aff": 6, "max_plus": 20, "w": 0.0},
]

RANURAS = [
    {"id": "arma", "name": "Arma"}, {"id": "secundaria", "name": "Mano secundaria"}, {"id": "yelmo", "name": "Yelmo"},
    {"id": "hombreras", "name": "Hombreras"}, {"id": "pecho", "name": "Pecho"}, {"id": "guantes", "name": "Guantes"},
    {"id": "pantalones", "name": "Pantalones"}, {"id": "botas", "name": "Botas"}, {"id": "amuleto", "name": "Amuleto"},
    {"id": "anillo1", "name": "Anillo I"}, {"id": "anillo2", "name": "Anillo II"}, {"id": "reliquia", "name": "Reliquia"},
]

# Estadística principal de cada ranura: fracción del presupuesto del nivel de objeto
PRINCIPAL = {
    "arma": {"atk": 1.00}, "secundaria": {"atk": 0.22, "def": 0.45}, "yelmo": {"def": 0.60, "hp": 0.60},
    "hombreras": {"def": 0.55, "hp": 0.45}, "pecho": {"def": 1.00, "hp": 1.00}, "guantes": {"def": 0.40, "atk": 0.12},
    "pantalones": {"def": 0.75, "hp": 0.75}, "botas": {"def": 0.45, "hp": 0.40}, "amuleto": {"atk": 0.18, "hp": 0.60},
    "anillo": {"atk": 0.14, "hp": 0.35}, "reliquia": {"atk": 0.16, "hp": 0.50, "def": 0.20},
}
PESO_ARM = {"pesada": {"def": 1.25, "hp": 1.05}, "media": {"def": 1.0, "hp": 1.0}, "ligera": {"def": 0.80, "hp": 0.95}, "tela": {"def": 0.62, "hp": 0.90}}

TIPOS_ARMA = {
    "espada": {"name": "Espada", "mult": 1.00, "m2": {"crit": 3}}, "maza": {"name": "Maza", "mult": 1.03, "m2": {"brk": 8}},
    "lanza": {"name": "Lanza", "mult": 1.02, "m2": {"pen": 4}}, "dagas": {"name": "Dagas gemelas", "mult": 0.96, "m2": {"crit": 5}},
    "garras": {"name": "Garras", "mult": 0.97, "m2": {"as": 5}}, "gran_hacha": {"name": "Gran hacha", "mult": 1.10, "m2": {"critd": 12}},
    "mandoble": {"name": "Mandoble", "mult": 1.08, "m2": {"dmg_elite": 6}}, "gran_martillo": {"name": "Gran martillo", "mult": 1.12, "m2": {"brk": 14}},
    "arco": {"name": "Arco", "mult": 1.00, "m2": {"crit": 4}}, "ballesta": {"name": "Ballesta", "mult": 1.07, "m2": {"pen": 6}},
    "baston": {"name": "Bastón", "mult": 1.05, "m2": {"area": 5}}, "varita": {"name": "Varita", "mult": 0.97, "m2": {"cdr": 4}},
    "guadana": {"name": "Guadaña", "mult": 1.07, "m2": {"ls": 2}},
}
TIPOS_SEC = {
    "escudo": {"name": "Escudo", "m2": {"blk": 8}, "main": {"def": 1.1, "hp": 0.4}}, "trofeo": {"name": "Trofeo de guerra", "m2": {"ls": 1.5}, "main": {"atk": 0.24, "hp": 0.5}},
    "veneno": {"name": "Frasco de veneno", "m2": {"dot": 10}, "main": {"atk": 0.28}}, "orbe": {"name": "Orbe", "m2": {"res": 10}, "main": {"atk": 0.28}},
    "carcaj": {"name": "Carcaj", "m2": {"as": 4}, "main": {"atk": 0.28}}, "grimorio": {"name": "Grimorio", "m2": {"summ": 10}, "main": {"atk": 0.26, "hp": 0.2}},
    "totem": {"name": "Tótem tallado", "m2": {"healp": 10}, "main": {"atk": 0.22, "hp": 0.45}}, "runa": {"name": "Piedra rúnica", "m2": {"cdr": 3}, "main": {"atk": 0.20, "def": 0.5}},
    "farol": {"name": "Farol de almas", "m2": {"crit": 3}, "main": {"atk": 0.28}},
}

# --------------------------------------------------------------------------- bases por región (nivel de objeto)
REGIONES_ORDEN = ["bosque", "montanas", "desierto", "pantanos", "congelado", "muertos", "dragon", "eclipse"]
# (sustantivo femenino/masculino se resuelve a mano: cada región aporta un epíteto natural)
ARMAS_REGION = {
    "espada": ["Espada del Leñador", "Hoja de Mena Negra", "Alfanje de Ceniza", "Espada Cenagosa", "Filo de Escarcha", "Espada Sepulcral", "Acero de Escama Roja", "Espada de Penumbra"],
    "maza": ["Porra de Raíz", "Maza del Minero", "Cetro de Arenisca", "Maza de Fango Fósil", "Mazo Glacial", "Maza de la Cripta", "Maza de Magma", "Maza del Cenit Negro"],
    "lanza": ["Lanza de Fresno", "Pica de Hierro", "Lanza del Nómada", "Arpón del Cieno", "Lanza Carámbano", "Lanza del Sepulturero", "Lanza Dracónica", "Lanza del Vacío"],
    "dagas": ["Colmillos de Lobo", "Picos Gemelos", "Aguijones de Escorpión", "Dientes de Sanguijuela", "Esquirlas de Hielo", "Dagas del Enterrador", "Garfios de Ascua", "Susurros del Eclipse"],
    "garras": ["Garras de Zarza", "Zarpas de Cobre", "Garras del Buitre", "Uñas de Bruja", "Zarpas del Yeti", "Garras de Necrófago", "Zarpas de Cría Dracónica", "Garras del Abismo"],
    "gran_hacha": ["Hacha del Talador", "Hacha de Veta", "Segadora de Dunas", "Tronchajuncos", "Rajaglaciares", "Hacha del Verdugo", "Partescamas", "Hacha del Sol Muerto"],
    "mandoble": ["Mandoble del Condenado", "Mandoble de Hierro Bruto", "Hoja del Simún", "Mandoble Mohoso", "Mandoble de Hielo Azul", "Mandoble del Mausoleo", "Mandoble Carmesí", "Mandoble de Obsidiana"],
    "gran_martillo": ["Tronco Ferrado", "Martillo de Cantera", "Martillo del Coloso de Arena", "Martillo de Turba", "Rompehielos", "Martillo Funerario", "Yunque de Dragón", "Martillo de la Corona"],
    "arco": ["Arco de Tejo Maldito", "Arco de Poleas", "Arco de Hueso Tostado", "Arco de Junco Negro", "Arco Boreal", "Arco de Tendones", "Arco de Ala de Dragón", "Arco del Horizonte"],
    "ballesta": ["Ballesta de Caza", "Ballesta de la Mina", "Ballesta de Escorpión", "Ballesta de Ponzoña", "Ballesta de Témpano", "Ballesta de la Guardia Muerta", "Ballesta de Fuego Vivo", "Ballesta Umbría"],
    "baston": ["Bastón de Rama Hueca", "Bastón de Cristal de Mina", "Bastón del Espejismo", "Bastón de Raíz Podrida", "Bastón de Aurora", "Bastón de Vértebras", "Bastón de Lava", "Bastón del Eclipse Menor"],
    "varita": ["Varita de Saúco", "Varita de Cobre Rúnico", "Varita de Vidrio Solar", "Varita de Ojo de Sapo", "Varita de Nieve Eterna", "Varita de Falange", "Varita de Ascua", "Varita de Medianoche"],
    "guadana": ["Guadaña del Segador Pobre", "Guadaña de Hierro Viejo", "Guadaña de Arena", "Hoz del Pantano", "Guadaña de Invierno", "Guadaña del Camposanto", "Guadaña de Ala Roja", "Guadaña de Media Sombra"],
}
SEC_REGION = {
    "escudo": ["Escudo de Corteza", "Rodela de Hierro", "Escudo Solar Roto", "Escudo de Caparazón", "Muro de Hielo", "Escudo de la Cripta", "Escudo de Escamas", "Égida de Obsidiana"],
    "trofeo": ["Cráneo de Lobo", "Mandíbula de Trasgo", "Cola de Escorpión", "Lengua de Sapo Rey", "Cuerno de Yeti", "Mano Momificada", "Colmillo de Dragón", "Ojo del Vacío Disecado"],
    "veneno": ["Frasco de Belladona", "Ácido de Batería", "Veneno de Víbora", "Ponzoña de Ciénaga", "Escarcha Líquida", "Icor de Tumba", "Sangre de Dragón", "Tinta de Eclipse"],
    "orbe": ["Orbe de Savia", "Orbe de Cuarzo", "Orbe de Fuego Cautivo", "Orbe de Lodo Vivo", "Orbe Glacial", "Orbe de Calavera", "Orbe de Magma", "Orbe del Sol Negro"],
    "carcaj": ["Carcaj de Piel", "Carcaj Remachado", "Carcaj del Nómada", "Carcaj de Anguila", "Carcaj Polar", "Carcaj de Costillas", "Carcaj Dracónico", "Carcaj de Sombras"],
    "grimorio": ["Diario del Ahorcado", "Códice del Capataz", "Libro de las Arenas", "Recetario de la Bruja", "Tomo Congelado", "Libro de los Muertos Menores", "Crónica Dracónica", "Grimorio del Sol Muerto"],
    "totem": ["Tótem de Ciervo", "Tótem de Topo", "Tótem de Buitre", "Tótem de Caimán", "Tótem de Lobo Blanco", "Tótem de Cuervo", "Tótem de Wyverna", "Tótem de Polilla Lunar"],
    "runa": ["Runa de Roble", "Runa de Hierro", "Runa de Sol", "Runa de Cieno", "Runa de Hielo", "Runa de Muerte", "Runa de Dragón", "Runa de Eclipse"],
    "farol": ["Farol de Fuego Fatuo", "Lámpara de Minero", "Candil del Desierto", "Farol de Niebla", "Farol de Aurora", "Farol de Ánimas", "Farol de Brasas", "Farol del Ocaso"],
}
PIEZA = {
    "tela": {"yelmo": "Capucha", "hombreras": "Hombreras", "pecho": "Túnica", "guantes": "Guantes", "pantalones": "Faldón", "botas": "Sandalias"},
    "ligera": {"yelmo": "Embozo", "hombreras": "Espaldarcetes", "pecho": "Jubón", "guantes": "Mitones", "pantalones": "Calzas", "botas": "Botines"},
    "media": {"yelmo": "Casco", "hombreras": "Hombreras", "pecho": "Cota", "guantes": "Brazales", "pantalones": "Quijotes", "botas": "Botas"},
    "pesada": {"yelmo": "Yelmo", "hombreras": "Guardahombros", "pecho": "Coraza", "guantes": "Guanteletes", "pantalones": "Escarcelas", "botas": "Escarpes"},
}
EPITETO = {
    "tela": ["del Zarzal", "del Alquimista Minero", "de la Tormenta de Arena", "de la Ciénaga", "de la Aurora", "del Oficiante Muerto", "del Culto Dracónico", "de la Noche Total"],
    "ligera": ["del Furtivo", "del Contrabandista", "del Errante", "de Piel de Anguila", "del Trampero Blanco", "del Saqueador de Tumbas", "de Escama Joven", "del Velo Oscuro"],
    "media": ["de Lobo", "del Saqueador", "del Jinete de Dunas", "de Caimán", "de Mamut", "de Hueso Tallado", "de Draconiano", "del Heraldo"],
    "pesada": ["de Hierro Oxidado", "de Mena Forjada", "de Bronce Solar", "de Hierro Verdoso", "de Acero Glacial", "de la Guardia Sepulcral", "de Acero Rojo", "de Obsidiana"],
}
JOYAS_REGION = {
    "amuleto": ["Amuleto de Bellota Negra", "Colgante de Pepita", "Medallón del Sol Roto", "Amuleto de Sapo", "Lágrima de Hielo", "Relicario Funerario", "Colgante de Corazón de Dragón", "Medallón del Eclipse"],
    "anillo": ["Anillo de Raíz", "Anillo de Cobre", "Sello de Ceniza", "Anillo de Musgo", "Anillo de Escarcha", "Anillo de Hueso", "Anillo de Brasa", "Anillo de la Corona"],
    "anillo_b": ["Anillo del Cazador Furtivo", "Anillo del Capataz", "Anillo del Nómada", "Anillo de la Comadre", "Anillo del Jarl", "Anillo del Enterrador", "Anillo del Domador", "Anillo del Heraldo"],
    "reliquia": ["Corteza Parlante", "Engranaje Antiguo", "Escarabajo Dorado", "Ojo de Bruja", "Copo Imperecedero", "Falange del Santo", "Huevo Petrificado", "Fragmento de Sol"],
}


def bases():
    out = []
    ilv = [1, 13, 25, 37, 49, 61, 73, 87]
    for t, nombres in ARMAS_REGION.items():
        for i, n in enumerate(nombres):
            out.append({"id": f"a_{t}_{i+1}", "name": n, "slot": "arma", "type": t, "reg": REGIONES_ORDEN[i], "ilvl": ilv[i], "icon": f"arma_{t}:{i}"})
    for t, nombres in SEC_REGION.items():
        for i, n in enumerate(nombres):
            out.append({"id": f"s_{t}_{i+1}", "name": n, "slot": "secundaria", "type": t, "reg": REGIONES_ORDEN[i], "ilvl": ilv[i], "icon": f"sec_{t}:{i}"})
    for peso, piezas in PIEZA.items():
        for ran, pn in piezas.items():
            for i in range(8):
                out.append({"id": f"p_{peso}_{ran}_{i+1}", "name": f"{pn} {EPITETO[peso][i]}", "slot": ran, "type": peso, "reg": REGIONES_ORDEN[i], "ilvl": ilv[i], "icon": f"arm_{ran}_{peso}:{i}"})
    for t, nombres in JOYAS_REGION.items():
        slot = "anillo" if t.startswith("anillo") else t
        for i, n in enumerate(nombres):
            out.append({"id": f"j_{t}_{i+1}", "name": n, "slot": slot, "type": "joya", "reg": REGIONES_ORDEN[i], "ilvl": ilv[i], "icon": f"joya_{t}:{i}"})
    return out


# --------------------------------------------------------------------------- afijos
# lo/hi: rango a nivel de objeto 100 (los planos escalan con el nivel, los % entre 45% y 100%)
def A(id, stat, lo, hi, slots="*", w=10, pre=None, plano=False):
    return {"id": id, "stat": stat, "lo": lo, "hi": hi, "slots": slots, "w": w, "pre": pre, "flat": plano}


OF = ["arma", "secundaria", "guantes", "amuleto", "anillo", "reliquia"]
DF = ["secundaria", "yelmo", "hombreras", "pecho", "pantalones", "botas", "amuleto", "reliquia"]
AFIJOS = [
    A("atk", "atk", 22, 46, OF, 12, "Afilado", True), A("def", "def", 30, 62, DF, 12, "Robusto", True), A("hp", "hp", 170, 360, "*", 12, "Vital", True),
    A("atkp", "atk%", 3, 7, OF, 8, "Feroz"), A("defp", "def%", 4, 9, DF, 8, "Blindado"), A("hpp", "hp%", 3, 7, DF, 8, "Colosal"),
    A("crit", "crit", 2, 5, OF + ["yelmo"], 9, "Certero"), A("critd", "critd", 8, 20, OF, 9, "Brutal"),
    A("as", "as", 2, 6, ["arma", "guantes", "anillo", "secundaria"], 7, "Veloz"), A("ms", "ms", 2, 6, ["botas", "amuleto", "pantalones"], 6, "Ágil"),
    A("cdr", "cdr", 2, 6, ["yelmo", "amuleto", "reliquia", "secundaria"], 7, "Lúcido"), A("ls", "ls", 0.8, 2.4, ["arma", "anillo", "guantes"], 4, "Vampírico"),
    A("pen", "pen", 2, 6, ["arma", "guantes", "anillo"], 6, "Perforante"), A("dmgb", "dmg_boss", 3, 9, OF, 6, "Matagigantes"), A("dmge", "dmg_elite", 3, 9, OF, 6, "Implacable"),
    A("dfis", "d_fis", 4, 10, OF, 5, "Contundente"), A("dfue", "d_fue", 4, 10, OF, 5, "Ígneo"), A("dhie", "d_hie", 4, 10, OF, 5, "Gélido"),
    A("dray", "d_ray", 4, 10, OF, 5, "Tronante"), A("dsom", "d_som", 4, 10, OF, 5, "Sombrío"), A("dluz", "d_luz", 4, 10, OF, 5, "Sagrado"), A("dnat", "d_nat", 4, 10, OF, 5, "Silvestre"),
    A("rfue", "r_fue", 6, 16, DF + ["anillo"], 5, "Ignífugo"), A("rhie", "r_hie", 6, 16, DF + ["anillo"], 5, "Templado"), A("rray", "r_ray", 6, 16, DF + ["anillo"], 5, "Aislante"),
    A("rsom", "r_som", 6, 16, DF + ["anillo"], 5, "Bendito"), A("rnat", "r_nat", 6, 16, DF + ["anillo"], 5, "Antídoto"), A("rall", "r_all", 2, 6, DF + ["anillo"], 4, "Prismático"),
    A("eva", "eva", 1, 4, ["botas", "hombreras", "pantalones", "pecho"], 5, "Escurridizo"), A("blk", "blk", 2, 5, ["secundaria"], 5, "Guardián"),
    A("regen", "regen", 6, 16, DF, 6, "Regenerador", True), A("res", "res", 4, 10, ["yelmo", "secundaria", "amuleto", "reliquia"], 6, "Caudaloso"),
    A("area", "area", 3, 8, ["arma", "secundaria", "reliquia", "guantes"], 5, "Amplio"), A("healp", "healp", 4, 11, ["secundaria", "amuleto", "yelmo", "reliquia"], 4, "Piadoso"),
    A("shp", "shp", 4, 11, ["secundaria", "pecho", "reliquia"], 4, "Tutelar"), A("brk", "brk", 5, 13, ["arma", "guantes", "hombreras"], 5, "Quebrantador"),
    A("mf", "mf", 4, 12, ["amuleto", "anillo", "reliquia", "botas"], 4, "Afortunado"), A("gold", "gold", 6, 18, ["amuleto", "anillo", "guantes", "botas"], 4, "Codicioso"),
    A("xp", "xp", 2, 6, ["amuleto", "reliquia", "yelmo"], 3, "Sabio"), A("dot", "dot", 5, 13, ["arma", "secundaria", "anillo"], 4, "Corrosivo"), A("summ", "summ", 5, 14, ["arma", "secundaria", "yelmo"], 4, "Dominante"),
    A("thorns", "thorns", 12, 34, ["hombreras", "pecho", "secundaria"], 3, "Erizado"), A("red", "red", 1, 3, ["pecho", "pantalones", "yelmo"], 3, "Inquebrantable"),
]

# --------------------------------------------------------------------------- encantamientos (los aplica el encantador)
ENCANTOS = [
    {"id": "e_filo", "name": "Encantamiento: Filo Eterno", "stat": "atk%", "v": [3, 5, 7, 9, 12], "slots": ["arma"]},
    {"id": "e_ira", "name": "Encantamiento: Ira", "stat": "critd", "v": [8, 13, 18, 24, 32], "slots": ["arma", "guantes"]},
    {"id": "e_ojo", "name": "Encantamiento: Ojo Certero", "stat": "crit", "v": [2, 3, 4, 5, 7], "slots": ["arma", "yelmo", "anillo"]},
    {"id": "e_titan", "name": "Encantamiento: Matatitanes", "stat": "dmg_boss", "v": [4, 7, 10, 13, 18], "slots": ["arma", "guantes"]},
    {"id": "e_vampiro", "name": "Encantamiento: Sed Roja", "stat": "ls", "v": [0.8, 1.3, 1.8, 2.4, 3.2], "slots": ["arma"]},
    {"id": "e_muralla", "name": "Encantamiento: Muralla", "stat": "def%", "v": [4, 6, 9, 12, 16], "slots": ["secundaria", "pecho", "pantalones", "hombreras", "yelmo"]},
    {"id": "e_vida", "name": "Encantamiento: Vitalidad", "stat": "hp%", "v": [3, 5, 7, 9, 12], "slots": ["pecho", "pantalones", "yelmo", "hombreras"]},
    {"id": "e_prisma", "name": "Encantamiento: Prisma", "stat": "r_all", "v": [3, 5, 7, 9, 12], "slots": ["pecho", "hombreras", "secundaria", "amuleto", "anillo"]},
    {"id": "e_viento", "name": "Encantamiento: Viento", "stat": "ms", "v": [2, 3, 4, 5, 7], "slots": ["botas"]},
    {"id": "e_danza", "name": "Encantamiento: Danza", "stat": "eva", "v": [1.5, 2.5, 3.5, 4.5, 6], "slots": ["botas", "pantalones"]},
    {"id": "e_presteza", "name": "Encantamiento: Presteza", "stat": "as", "v": [2, 3, 5, 7, 9], "slots": ["guantes", "arma"]},
    {"id": "e_mente", "name": "Encantamiento: Mente Clara", "stat": "cdr", "v": [2, 3, 4, 6, 8], "slots": ["yelmo", "amuleto", "secundaria", "reliquia"]},
    {"id": "e_caudal", "name": "Encantamiento: Caudal", "stat": "res", "v": [4, 7, 10, 13, 18], "slots": ["amuleto", "reliquia", "yelmo", "secundaria"]},
    {"id": "e_fortuna", "name": "Encantamiento: Fortuna", "stat": "mf", "v": [5, 9, 13, 18, 25], "slots": ["amuleto", "anillo", "reliquia", "botas"]},
    {"id": "e_luz", "name": "Encantamiento: Manos Santas", "stat": "healp", "v": [5, 8, 12, 16, 22], "slots": ["guantes", "amuleto", "secundaria"]},
    {"id": "e_quiebre", "name": "Encantamiento: Demolición", "stat": "brk", "v": [6, 10, 14, 19, 26], "slots": ["arma", "guantes", "hombreras"]},
]

# --------------------------------------------------------------------------- gemas engarzables (5 calidades)
GEMAS = [
    {"id": "g_rubi", "name": "Rubí", "stat": "atk%", "v": [1.5, 2.5, 3.5, 5, 7], "color": "#ff3b4e"},
    {"id": "g_zafiro", "name": "Zafiro", "stat": "cdr", "v": [1, 1.6, 2.4, 3.4, 5], "color": "#3f8cff"},
    {"id": "g_esmeralda", "name": "Esmeralda", "stat": "hp%", "v": [1.5, 2.5, 3.5, 5, 7], "color": "#4fd67a"},
    {"id": "g_topacio", "name": "Topacio", "stat": "crit", "v": [1, 1.6, 2.4, 3.2, 4.5], "color": "#ffc83d"},
    {"id": "g_amatista", "name": "Amatista", "stat": "critd", "v": [4, 7, 10, 14, 20], "color": "#b04dff"},
    {"id": "g_diamante", "name": "Diamante", "stat": "def%", "v": [2, 3.5, 5, 7, 10], "color": "#e8f4ff"},
    {"id": "g_opalo", "name": "Ópalo", "stat": "r_all", "v": [1.5, 2.5, 3.5, 5, 7], "color": "#ffd6f0"},
    {"id": "g_onice", "name": "Ónice", "stat": "dmg_boss", "v": [2, 3.5, 5, 7, 10], "color": "#5a5468"},
]
CALIDAD_GEMA = ["Astillada", "Pulida", "Radiante", "Perfecta", "Eclipsada"]
