"""Objetos únicos (legendarios, míticos, ancestrales), conjuntos y sus poderes."""
from dsl import *
from clases import al

UNICOS = []


def U(id, name, slot, type, rar, ilvl, src, stats, power, lore, el=None, cls=None):
    d = {"id": id, "name": name, "slot": slot, "type": type, "rar": rar, "ilvl": ilvl, "src": src, "fix": stats, "pow": power, "lore": lore, "uniq": True}
    if el:
        d["el"] = el
    if cls:
        d["cls"] = cls
    UNICOS.append(d)


def P(name, txt, mods=None, on=None, sk=None, md=None):
    d = {"name": name, "txt": txt}
    if mods:
        d["mods"] = mods
    if on:
        d["on"] = on if isinstance(on, list) else [on]
    if sk:
        d["sk"] = sk
        d["md"] = md if isinstance(md, list) else [md]
    return d


L, M, X = 4, 5, 6  # legendaria, mítica, ancestral

# ===================================================================== ESPADAS
U("u_espada_eclipse", "Espada del Eclipse", "arma", "espada", L, 80, "boss:b_heraldos", {"dmg": 6, "as": 8, "critd": 14},
  P("Golpe Lunar", "Cada 5.º golpe libera una media luna que inflige 220% de daño de sombra a los enemigos frente a ti.", on=al("golpe_n", [arco(5, 120, 2.2, el="som", brk=8)], n=5)),
  "Forjada con el último rayo que cruzó el cielo antes de que el sol se apagara.", "som")
U("u_espada_rocio", "Rocío de Acero", "arma", "espada", L, 14, "boss:b_verdugo", {"crit": 4, "hp%": 5},
  P("Clemencia", "Matar a un enemigo te cura un 3% de tu vida.", on=al("muerte", [cura(3)])), "El Verdugo la usaba para terminar rápido. Decía que era piedad.")
U("u_espada_jarl", "Juramento del Jarl", "arma", "espada", L, 60, "boss:b_skoll", {"d_hie": 10, "blk": 5},
  P("Palabra Helada", "Bloquear congela al atacante 1,2 s (cada 4 s).", on=al("bloqueo", [arco(3, 120, 0.6, el="hie", st=st("congelado", 1.2))], icd=4)), "Skoll juró no soltarla jamás. Cumplió.", "hie")
U("u_espada_farero", "Luz de Naufragio", "arma", "espada", L, 48, "boss:x_farero", {"d_luz": 12, "ms": 4},
  P("Haz del Faro", "Tus habilidades proyectan un haz de luz que inflige 150% de daño (cada 4 s).", on=al("habilidad", [linea(10, 1.6, 1.5, el="luz", brk=6)], icd=4)), "Aún guía a los barcos. Hacia dónde, es otra cuestión.", "luz")
U("u_espada_reina", "Colmillo de la Reina", "arma", "espada", M, 58, "boss:b_isolde", {"d_hie": 14, "critd": 20, "cdr": 6},
  P("Invierno Interior", "Los enemigos congelados estallan al morir, congelando a los cercanos y causando 200% de daño de hielo.", on=al("muerte", [circulo(4, 2.0, el="hie", o="victim", st=st("congelado", 1.3))], cond="objetivo:congelado")), "Isolde la clavó en su propio corazón para no sentir nada más.", "hie")
U("u_espada_carmesi", "Voto Carmesí", "arma", "espada", M, 86, "boss:b_caedmon", {"atk%": 8, "ls": 3, "dmg_elite": 12},
  P("Duelo a Muerte", "Contra un único enemigo cercano infliges un 24% más de daño.", mods={}, on=al("pasivo", cond="solo_uno", mods={"dmg": 24})), "Caedmon nunca aceptó luchar contra dos a la vez.")
U("u_espada_alba", "Alborada, la Primera Hoja", "arma", "espada", X, 100, "ancestral", {"atk%": 12, "crit": 8, "critd": 35, "d_luz": 20},
  P("Primer Amanecer", "Cada 12 s, tu siguiente habilidad invoca un amanecer: 600% de daño sagrado en 7 m y cura un 10% a los aliados.", on=al("habilidad", [circulo(7, 6.0, el="luz", brk=30), cura(10, to="allies", r=10)], icd=12)), "Vharn la templó con la luz del primer día. No recuerda la oscuridad.", "luz")

# ===================================================================== MAZAS
U("u_maza_arzobispo", "Homilía", "arma", "maza", L, 72, "boss:b_malachar", {"healp": 12, "d_luz": 10},
  P("Sermón de Hueso", "Curar inflige a los enemigos cercanos un 120% de daño sagrado (cada 2 s).", on=al("curar", [circulo(5, 1.2, el="luz")], icd=2)), "Su último sermón duró tres noches. Nadie salió de la catedral.", "luz")
U("u_maza_sapo", "Eructo del Rey", "arma", "maza", L, 44, "boss:b_gorbag", {"hp%": 8, "d_nat": 10},
  P("Gas Real", "Al recibir daño, 15% de probabilidad de liberar una nube venenosa.", on=al("herido", [zona(3.2, 4, 0.5, el="nat", st=st("veneno", 5))], prob=0.15, icd=3)), "No preguntes de qué está hecha la cabeza.", "nat")
U("u_maza_gemela", "Hermana Mayor", "arma", "maza", L, 24, "boss:b_gemelos", {"brk": 16, "def%": 6},
  P("Compás de Forja", "Cada 4.º golpe inflige un 80% más de daño y el doble de Quiebre.", on=al("golpe_n", [arco(3.4, 110, 0.9, brk=14)], n=4)), "Existen dos. La otra sigue buscando a esta.")
U("u_maza_sol", "Cetro del Mediodía", "arma", "maza", M, 90, "mundo:eclipse", {"d_luz": 16, "atk%": 7, "res": 12},
  P("Sol en Alto", "Con el recurso por encima del 80%: +18% de daño y tus básicos queman.", on=[al("pasivo", cond="recurso>80", mods={"dmg": 18}), al("golpe", [paso("status", id="quemadura", dur=4)], prob=0.35)]), "Pesa menos a mediodía. Nadie sabe por qué.", "luz")
U("u_maza_vharn", "Mazo de Vharn", "arma", "maza", X, 100, "ancestral", {"atk%": 12, "brk": 35, "hp%": 12, "d_fue": 18},
  P("Golpe del Primer Herrero", "Romper la guardia de un enemigo provoca una erupción de 900% de daño de fuego y otorga +25% de daño a tu grupo 8 s.", on=al("quiebre", [circulo(8, 9.0, el="fue", brk=0), buff("u_vharn", 8, to="allies", r=15, mods={"dmg": 25}, name="Fragor de Vharn")])), "La herramienta que clavó las estrellas en el cielo.", "fue")

# ===================================================================== LANZAS
U("u_lanza_nomada", "Horizonte Quebrado", "arma", "lanza", L, 34, "mundo:desierto", {"pen": 8, "ms": 4},
  P("Paso de Duna", "Moverte acumula carga: tras 6 m, tu siguiente golpe lanza una onda de 180% de daño.", on=al("tras_mover", [linea(8, 1.8, 1.8, brk=6)], n=6)), "El desierto la afiló en trescientos años de viento.")
U("u_lanza_serpiente", "Colmillo de Nahasha", "arma", "lanza", L, 36, "boss:b_nahasha", {"dot": 14, "crit": 5},
  P("Mordida Abisal", "Los críticos aplican 2 cargas de Veneno.", on=al("critico", [paso("status", id="veneno", dur=6, n=2)])), "Sigue goteando.", "nat")
U("u_lanza_escama", "Rompecielos", "arma", "lanza", L, 82, "boss:b_vyrmathra", {"d_fue": 12, "dmg_boss": 10},
  P("Picado", "Tras esquivar, tu siguiente golpe inflige un 250% de daño de fuego adicional.", on=al("tras_esquivar", [linea(6, 2, 2.5, el="fue", brk=10)])), "Tallada en una costilla de la Matriarca.", "fue")
U("u_lanza_marea", "Tridente del Leviatán", "arma", "lanza", M, 52, "boss:b_leviatan", {"area": 10, "d_nat": 12, "hp%": 7},
  P("Marea Alta", "Cada 8 s, un golpe invoca una ola que barre 12 m, empuja y ralentiza (300% de daño).", on=al("golpe", [linea(12, 5, 3.0, el="nat", kb=3, st=st("ralentizado", 3), brk=12)], icd=8)), "El mar la reclama cada noche de tormenta.", "nat")
U("u_lanza_horizonte", "Vigía del Umbral", "arma", "lanza", X, 100, "ancestral", {"atk%": 12, "pen": 14, "crit": 8, "ms": 8},
  P("Mil Lanzas", "Cada 10 golpes caen lanzas espectrales sobre los enemigos en 9 m: 5 impactos de 150% de daño.", on=al("golpe_n", [circulo(9, 1.5, rep=5, every=0.15, el="luz", brk=4)], n=10)), "El guardián que la empuñaba aún no ha dormido.", "luz")

# ===================================================================== DAGAS
U("u_dagas_tejedora", "Quelíceros", "arma", "dagas", L, 10, "boss:b_tejedora", {"dot": 10, "as": 5},
  P("Seda Venenosa", "20% de probabilidad de enraizar 1 s al golpear (cada 5 s).", on=al("golpe", [paso("status", id="enraizado", dur=1.0)], prob=0.2, icd=5)), "La Madre las echa de menos.", "nat")
U("u_dagas_viuda", "Doce Campanadas", "arma", "dagas", L, 74, "boss:b_viuda", {"crit": 6, "d_som": 10},
  P("Medianoche", "Cada 12.º golpe es un crítico garantizado que inflige 400% de daño.", on=al("golpe_n", [arco(2.8, 90, 4.0, el="som", brk=8)], n=12)), "Se clavaron solas en el reloj. Desde entonces siempre es medianoche.", "som")
U("u_dagas_urraca", "Lo Tuyo es Mío", "arma", "dagas", L, 40, "boss:x_urraca", {"gold": 35, "mf": 18},
  P("Hurto", "Los golpes críticos roban monedas al enemigo.", on=al("critico", [paso("steal", v=1)], prob=0.5, icd=0.5)), "Brillan demasiado para no ser robadas.")
U("u_dagas_reflejo", "Dos Verdades", "arma", "dagas", M, 95, "boss:x_reflejo", {"critd": 26, "eva": 6, "as": 8},
  P("Desdoblarse", "Esquivar crea un reflejo que ataca durante 5 s con el 45% de tu daño (cada 6 s).", on=al("esquiva", [invoca("pet_reflejo", 1, 5)], icd=6)), "Una miente. La otra también.", "som")
U("u_dagas_eclipse", "Umbra y Penumbra", "arma", "dagas", X, 100, "ancestral", {"atk%": 11, "crit": 12, "critd": 40, "as": 10},
  P("Danza de la Totalidad", "Los críticos acumulan Umbra (máx. 20). Al llegar a 20, liberas 12 cortes de 120% y ganas sigilo 2 s.", on=al("critico_n", [circulo(4, 1.2, rep=12, every=0.07, el="som", brk=2), buff("sigilo", 2)], n=20)), "Fueron una sola hoja hasta que el eclipse la partió.", "som")

# ===================================================================== GARRAS
U("u_garras_colmillo", "Herencia del Alfa", "arma", "garras", L, 12, "boss:b_colmillo", {"as": 7, "d_fis": 8},
  P("Aullido", "Matar otorga Frenesí a ti y a tus aliados cercanos.", on=al("muerte", [buff("frenesi", 6, to="allies", r=8)])), "Huelen a luna y a hambre.")
U("u_garras_yeti", "Zarpas de Urgamok", "arma", "garras", L, 58, "boss:b_urgamok", {"d_hie": 12, "hp%": 7},
  P("Zarpazo Glacial", "Cada 6.º golpe congela a los enemigos frente a ti.", on=al("golpe_n", [arco(3.4, 110, 1.4, el="hie", st=st("congelado", 1.3))], n=6)), "Cada garra es más vieja que el glaciar.", "hie")
U("u_garras_abismo", "Hambre sin Fondo", "arma", "garras", M, 92, "mundo:eclipse", {"ls": 4, "as": 9, "d_som": 14},
  P("Devorar", "Por debajo del 40% de vida, tu robo de vida se triplica.", on=al("pasivo", cond="vida<40", mods={"ls": 8})), "No las mires cuando comen.", "som")
U("u_garras_lobo", "Garras del Último Lobo", "arma", "garras", X, 100, "ancestral", {"atk%": 12, "as": 14, "crit": 9, "ls": 4},
  P("Manada Eterna", "Cada 20 s aparecen tres lobos espectrales que luchan 10 s contigo.", on=al("golpe", [invoca("pet_lobo", 3, 10)], icd=20)), "Cuando murió el último, el bosque dejó de aullar.")

# ===================================================================== GRANDES HACHAS
U("u_hacha_verdugo", "Sin Rostro, Sin Nombre", "arma", "gran_hacha", L, 16, "boss:b_verdugo", {"critd": 18, "dmg_elite": 8},
  P("Sentencia", "Infliges un 30% más de daño a enemigos con menos del 30% de vida.", on=al("golpe", cond="objetivo:vida<30", mods={"dmg": 30})), "El filo recuerda cada cuello.")
U("u_hacha_kragh", "Devoravetas", "arma", "gran_hacha", L, 26, "boss:b_kragh", {"pen": 8, "def%": 6},
  P("Roca Viva", "Los golpes críticos lanzan esquirlas de roca (3 × 60%).", on=al("critico", [proy(0.6, n=3, ang=50, spd=18, rng=7, brk=3)], icd=0.4)), "La montaña intentó tragársela. Perdió.")
U("u_hacha_draconica", "Ala Cercenada", "arma", "gran_hacha", L, 84, "boss:b_dragon_infernal", {"d_fue": 14, "area": 8},
  P("Batir de Llamas", "Tu tercer golpe básico lanza una onda de fuego de 200%.", on=al("remate", [arco(6, 90, 2.0, el="fue", brk=8, st=st("quemadura", 4))])), "El Dragón Infernal voló cien años con una sola ala buena.", "fue")
U("u_hacha_sangre", "Sed de Mil Inviernos", "arma", "gran_hacha", M, 88, "boss:e_luna_sangre", {"ls": 4, "critd": 28, "atk%": 6},
  P("Marea Roja", "Cada enemigo sangrando a menos de 8 m te da +6% de daño (máx. +36%).", on=al("pasivo", cond="cerca:sangrado", mods={"dmg": 6}, stack=6)), "Solo se deja empuñar bajo la luna roja.")
U("u_hacha_titan", "Finisterra", "arma", "gran_hacha", X, 100, "ancestral", {"atk%": 14, "critd": 45, "brk": 25, "area": 12},
  P("Partir el Mundo", "Tu tercer golpe básico abre una grieta de 14 m que inflige 500% de daño y aturde (cada 6 s).", on=al("remate", [linea(14, 3, 5.0, brk=30, st=st("aturdido", 1.2))], icd=6)), "Donde termina el mapa, empezó su filo.")

# ===================================================================== MANDOBLES
U("u_mandoble_akhem", "Juicio de Arena", "arma", "mandoble", L, 38, "boss:b_akhem", {"d_fue": 10, "pen": 7},
  P("Tormenta de Arena", "Tus habilidades levantan una tormenta que te sigue 5 s (45% por impacto).", on=al("habilidad", [zona(3.4, 5, 0.45, tick=0.5, fol="self", el="fue")], icd=8)), "El faraón pesaba los corazones con ella. Todos pesaban demasiado.")
U("u_mandoble_mausoleo", "Epitafio", "arma", "mandoble", L, 70, "boss:b_osario", {"hp%": 8, "d_som": 10},
  P("Aquí Yace", "Matar deja una tumba que estalla tras 1 s: 200% de daño de sombra.", on=al("muerte", [circulo(3.5, 2.0, el="som", o="victim", at=1.0, brk=8)], icd=0.5)), "El texto de la hoja cambia con cada portador.", "som")
U("u_mandoble_obsidiana", "Medianoche de Vidrio", "arma", "mandoble", M, 94, "boss:b_nyxar", {"crit": 7, "critd": 30, "d_som": 14},
  P("Cristal Negro", "Los críticos dejan vidrio en el suelo que inflige 60% cada 0,5 s durante 3 s.", on=al("critico", [zona(2.2, 3, 0.6, el="som", o="victim")], icd=1)), "Un trozo de la corona, afilado por el odio.", "som")
U("u_mandoble_rey", "Última Corona", "arma", "mandoble", X, 100, "ancestral", {"atk%": 13, "hp%": 14, "dmg_boss": 22, "red": 6},
  P("Rey sin Reino", "Contra jefes, cada 15 s invocas la guardia real: 4 cortes de 260% y un escudo del 20%.", on=al("golpe", [circulo(6, 2.6, rep=4, every=0.2, el="luz", brk=8), escudo(20, 8)], icd=15, cond="objetivo:jefe")), "Los ocho reinos juraron ante esta hoja. Ya solo queda la hoja.", "luz")

# ===================================================================== GRANDES MARTILLOS
U("u_martillo_ignarok", "Corazón de Crisol", "arma", "gran_martillo", L, 28, "boss:b_ignarok", {"d_fue": 12, "brk": 14},
  P("Metal Fundido", "Los golpes con más de 60% de Quiebre en el enemigo salpican metal: 120% de fuego.", on=al("golpe", [circulo(3, 1.2, el="fue", o="victim", st=st("quemadura", 4))], prob=0.25, icd=1)), "Sigue caliente. Siempre.", "fue")
U("u_martillo_gorrak", "Puño-de-Yunque", "arma", "gran_martillo", L, 24, "boss:b_gorrak", {"brk": 18, "hp%": 6},
  P("Réplica de Hierro", "Tu tercer golpe básico repite su daño medio segundo después.", on=al("remate", [circulo(3.4, 1.7, off=1.5, at=0.5, brk=12)])), "El puño que faltaba en la estatua del rey bajo la montaña.")
U("u_martillo_thuzgar", "Templador de Escamas", "arma", "gran_martillo", M, 86, "boss:b_thuzgar", {"d_fue": 16, "brk": 22, "def%": 8},
  P("Golpe Templado", "Usar una habilidad templa el arma: +8% de daño por carga, máx. 5, 6 s.", on=al("habilidad", [buff("u_templado", 6, mods={"dmg": 8}, name="Arma al Rojo", max=5)])), "Thuzgar forjó con él las cadenas de sus hermanos.", "fue")
U("u_martillo_mundo", "Yunque del Mundo", "arma", "gran_martillo", X, 100, "ancestral", {"atk%": 13, "brk": 45, "def%": 15, "hp%": 10},
  P("Forjar Montañas", "Aturdir o romper la guardia de un enemigo invoca un yunque celeste: 800% de daño en 6 m (cada 10 s).", on=al("quiebre", [circulo(6, 8.0, el="fue", at=0.8, o="victim", brk=20)], icd=10)), "Los truenos son el recuerdo de su sonido.", "fue")

# ===================================================================== ARCOS
U("u_arco_ahorcado", "Cuerda del Ahorcado", "arma", "arco", L, 12, "boss:b_morvath", {"crit": 5, "d_som": 8},
  P("Nudo Corredizo", "10% de probabilidad de enraizar y silenciar 1,2 s (cada 4 s).", on=al("golpe", [paso("status", id="enraizado", dur=1.2), paso("status", id="silenciado", dur=1.2)], prob=0.1, icd=4)), "La cuerda sigue tensa. Alguien sigue colgando.", "som")
U("u_arco_tormenta", "Voz de Tiamorr", "arma", "arco", L, 30, "boss:w_tiamorr", {"d_ray": 14, "as": 6},
  P("Trueno Encadenado", "Los críticos liberan un relámpago que salta a 3 enemigos (90%).", on=al("critico", [paso("chain", c=0.9, n=3, r=7, el="ray")], icd=0.5)), "Cada flecha suena un segundo después de matar.", "ray")
U("u_arco_boreal", "Aurora Susurrante", "arma", "arco", L, 56, "mundo:congelado", {"d_hie": 12, "critd": 14},
  P("Luces del Norte", "Tus proyectiles atraviesan un enemigo adicional y aplican Frío.", on=al("golpe", [paso("status", id="frio", dur=4)], prob=0.4), mods={"pierce+": 1}), "Se oye cantar en las noches despejadas.", "hie")
U("u_arco_serafin", "Pluma Caída", "arma", "arco", M, 92, "boss:b_serafel", {"d_luz": 16, "crit": 8, "ms": 5},
  P("Lluvia de Plumas", "Cada 8 golpes caen 6 plumas de luz en 6 m (110% cada una).", on=al("golpe_n", [circulo(6, 1.1, rep=6, every=0.12, el="luz", o="victim")], n=8)), "Serafel la buscó hasta quedarse ciego.", "luz")
U("u_arco_estrella", "Cazaestrellas", "arma", "arco", X, 100, "ancestral", {"atk%": 12, "crit": 10, "critd": 38, "pen": 10},
  P("Derribar el Cielo", "Cada 14 s, un disparo hace caer una estrella: 750% de daño en 6 m.", on=al("golpe", [circulo(6, 7.5, el="luz", o="victim", at=0.6, brk=28)], icd=14)), "Faltan siete estrellas en el cielo. Pregúntale al arco.", "luz")

# ===================================================================== BALLESTAS
U("u_ballesta_capataz", "Última Paga", "arma", "ballesta", L, 22, "mundo:montanas", {"gold": 22, "pen": 7},
  P("Bonificación", "Los enemigos de élite que matas sueltan el doble de oro.", on=al("muerte", [paso("steal", v=8)], cond="objetivo:elite")), "El capataz pagaba a tiempo. Una sola vez.")
U("u_ballesta_comadres", "Las Tres Hermanas", "arma", "ballesta", L, 46, "boss:b_comadres", {"d_nat": 10, "area": 7},
  P("Tres Maldiciones", "Cada golpe aplica al azar Veneno, Maldición o Ralentización (30%).", on=al("golpe", [paso("status_rand", ids=["veneno", "maldicion", "ralentizado"], dur=5)], prob=0.3)), "Dispara tres virotes. Cada una elige el suyo.", "nat")
U("u_ballesta_guardia", "Relevo de Guardia", "arma", "ballesta", M, 76, "boss:w_segador", {"d_som": 14, "pen": 10, "critd": 20},
  P("Disparo del Relevo", "Quedarte quieto 1 s carga un disparo perforante de 380%.", on=al("quieto", [linea(14, 1.4, 3.8, el="som", brk=14)], n=1, icd=3)), "El centinela murió de pie. La ballesta siguió vigilando.", "som")
U("u_ballesta_infinito", "Balista del Infinito", "arma", "ballesta", X, 100, "ancestral", {"atk%": 13, "pen": 18, "dmg_boss": 20, "critd": 30},
  P("Virote del Fin", "Los proyectiles ganan un 8% de daño por metro recorrido (máx. +80%).", on=al("golpe", cond="distancia", mods={"dmg": 80})), "Todavía no ha caído el primer virote que disparó.")

# ===================================================================== BASTONES
U("u_baston_zahir", "Lengua de Sol Negro", "arma", "baston", L, 36, "boss:b_zahir", {"d_fue": 12, "area": 7},
  P("Oración Ardiente", "Tus zonas de fuego y quemaduras infligen un 25% más de daño.", mods={"dot": 25}), "Zahir rezaba con la boca llena de brasas.", "fue")
U("u_baston_aurora", "Vela Polar", "arma", "baston", L, 54, "mundo:congelado", {"d_hie": 12, "cdr": 5},
  P("Escarcha Profunda", "Congelar a un enemigo reduce 1 s tus reutilizaciones.", on=al("aplica:congelado", [paso("cdr", v=1.0)], icd=0.5)), "Arde en azul. No calienta.", "hie")
U("u_baston_bibliotecario", "Índice Prohibido", "arma", "baston", M, 90, "boss:b_bibliotecario", {"cdr": 10, "area": 10, "d_som": 12},
  P("Nota al Pie", "Cada 4.ª habilidad se lanza de nuevo con un 60% de poder.", on=al("habilidad_n", [paso("recast", v=60)], n=4)), "Contiene todos los hechizos menos uno. El Bibliotecario sigue buscándolo.", "som")
U("u_baston_raiz", "Raíz Madre", "arma", "baston", M, 48, "boss:b_ulgoth", {"d_nat": 14, "healp": 14, "hp%": 6},
  P("Germinar", "Tus habilidades curan un 3% a los aliados cercanos y hacen brotar espinas (80%).", on=al("habilidad", [cura(3, to="allies", r=8), circulo(4, 0.8, el="nat")], icd=1.5)), "Plántala y tendrás un bosque. Y luego problemas.", "nat")
U("u_baston_vacio", "Aguja del Tiempo", "arma", "baston", X, 100, "ancestral", {"atk%": 12, "cdr": 14, "area": 15, "res": 20},
  P("Instante Robado", "Tu habilidad definitiva reduce a cero el resto de reutilizaciones y se recarga un 25% más rápido.", on=al("definitiva", [paso("cdr", v=99, noult=True)]), mods={"cdr_ult": 25}), "Se detuvo una vez. Nadie recuerda cuánto duró.", "ray")

# ===================================================================== VARITAS
U("u_varita_bruja", "Dedo Acusador", "arma", "varita", L, 42, "mundo:pantanos", {"d_nat": 10, "dot": 10},
  P("Mal de Ojo", "Marcar 1 enemigo cada 6 s: recibe un 20% más de daño durante 5 s.", on=al("golpe", [paso("status", id="marcado", dur=5)], icd=6)), "Señala. Con eso basta.", "nat")
U("u_varita_nevada", "Solsticio", "arma", "varita", L, 66, "boss:e_nevastra", {"d_hie": 14, "res": 10},
  P("Nevada", "Cada 5 s, tus golpes lanzan tres copos buscadores (90%).", on=al("golpe", [proy(0.9, n=3, ang=70, spd=11, rng=14, el="hie", home=5, st=st("frio", 4))], icd=5)), "Nevastra la regala. Siempre vuelve a cobrarla.", "hie")
U("u_varita_medianoche", "Fósforo de las Ánimas", "arma", "varita", M, 78, "boss:b_valdrak", {"summ": 24, "d_som": 14, "cdr": 6},
  P("Procesión", "Matar tiene un 30% de probabilidad de alzar un esqueleto 12 s.", on=al("muerte", [invoca("pet_esqueleto", 1, 12, max=6)], prob=0.3)), "Valdrak enciende con ella las velas de sus invitados.", "som")
U("u_varita_genesis", "Chispa del Génesis", "arma", "varita", X, 100, "ancestral", {"atk%": 12, "crit": 10, "d_fue": 14, "d_hie": 14, "d_ray": 14},
  P("Tres Creaciones", "Cada 3.er golpe detona fuego, hielo o rayo por turnos (260% en 4 m).", on=al("golpe_n", [paso("tri", c=2.6, r=4)], n=3)), "Con ella se encendió la primera fragua.", "ray")

# ===================================================================== GUADAÑAS
U("u_guadana_invierno", "Cosecha Blanca", "arma", "guadana", L, 56, "boss:b_golem_invierno", {"d_hie": 12, "area": 8},
  P("Siega Fría", "Golpear a 3 o más enemigos a la vez aplica Frío y cura un 2%.", on=al("golpe_multi", [circulo(4, 0.5, el="hie", st=st("frio", 5, n=2)), cura(2)], n=3, icd=1)), "El Gólem la llevaba clavada desde antes del hielo.", "hie")
U("u_guadana_camposanto", "Descanso Eterno", "arma", "guadana", L, 68, "mundo:muertos", {"ls": 3, "d_som": 10},
  P("Paz", "Matar restaura un 10% de tu recurso.", on=al("muerte", [recurso(10)])), "Su dueño descansa. Tú no.", "som")
U("u_guadana_coloso", "Hora Final", "arma", "guadana", M, 78, "boss:w_segador", {"crit": 7, "d_som": 16, "dmg_elite": 14},
  P("Reclamar", "10% de probabilidad de infligir un 500% a enemigos por debajo del 40% de vida (cada 3 s).", on=al("golpe", [circulo(2.6, 5.0, el="som", o="victim", brk=12)], prob=0.1, icd=3, cond="objetivo:vida<40")), "Marca siempre la misma hora: la tuya.", "som")
U("u_guadana_eclipse", "Corona de Totalidad", "arma", "guadana", X, 100, "ancestral", {"atk%": 13, "ls": 4, "d_som": 20, "d_luz": 20},
  P("Eclipse Vivo", "Alternas Sol y Luna cada 6 s: Sol cura un 1,5% por golpe; Luna inflige un 25% más de daño.", on=[al("ciclo", mods={"dmg": 25}, n=6), al("golpe", [cura(1.5)], cond="ciclo:sol", icd=0.3)]), "El arco exacto del borde del sol en el instante en que murió.", "som")

# ===================================================================== MANO SECUNDARIA
U("u_escudo_baluarte", "Puerta de la Ciudadela", "secundaria", "escudo", L, 50, "boss:g_baluarte", {"blk": 10, "def%": 10},
  P("Nadie Pasa", "Bloquear otorga a los aliados cercanos un escudo del 4% (cada 2 s).", on=al("bloqueo", [escudo(4, 5, to="allies", r=7)], icd=2)), "Literalmente era la puerta.")
U("u_escudo_sol", "Sol Partido", "secundaria", "escudo", M, 92, "boss:b_heraldos", {"blk": 12, "d_luz": 14, "r_all": 8},
  P("Reflejo Solar", "Bloquear devuelve un 300% de daño sagrado.", on=al("bloqueo", [arco(5, 100, 3.0, el="luz", brk=8)], icd=1.5)), "Una mitad. La otra es el eclipse.", "luz")
U("u_trofeo_cornamenta", "Cornamenta del Rey Astado", "secundaria", "trofeo", L, 45, "boss:x_astado", {"atk%": 5, "hp%": 6},
  P("Embestida Real", "Tus embestidas infligen un 40% más de daño y Quiebre.", mods={"dash+": 40}), "El bosque se inclina a su paso.")
U("u_veneno_basilisco", "Lágrima de Basilisco", "secundaria", "veneno", L, 44, "boss:w_kharzul", {"dot": 18, "crit": 4},
  P("Petrificar", "Con 10 cargas de Veneno, el enemigo queda aturdido 1,5 s.", on=al("estado_max:veneno", [paso("status", id="aturdido", dur=1.5)], icd=4)), "Lloró una sola vez. Bastó.", "nat")
U("u_orbe_singular", "Pupila de Nadie", "secundaria", "orbe", M, 88, "boss:b_bibliotecario", {"area": 9, "cdr": 6, "res": 14},
  P("Mirada", "Tus habilidades en área atraen ligeramente a los enemigos y les infligen un 12% más.", mods={"dmg": 6}, on=al("habilidad", [circulo(6, 0.3, pull=1.6, el="som")], icd=1.5)), "Parpadea cuando no miras.", "som")
U("u_carcaj_infinito", "Carcaj de las Mil Bajas", "secundaria", "carcaj", L, 62, "secreto", {"as": 7, "crit": 5},
  P("Flecha Extra", "20% de probabilidad de disparar una flecha adicional.", on=al("basico", [proy(0.8, spd=26, rng=13, w=0.35)], prob=0.2)), "Se rellena cada vez que alguien muere por él.")
U("u_grimorio_madre", "Evangelio de Huesos", "secundaria", "grimorio", L, 72, "boss:b_malachar", {"summ": 22, "hp%": 6},
  P("Coro", "Tus invocaciones estallan al desaparecer: 180% de sombra.", on=al("invocacion_muere", [circulo(3.5, 1.8, el="som", o="victim")])), "Los márgenes están escritos con uñas.", "som")
U("u_totem_abuelo", "Abuelo Roble", "secundaria", "totem", L, 48, "boss:w_behemot", {"healp": 16, "regen%": 0.6},
  P("Sombra del Roble", "Permanecer quieto regenera un 2% adicional de vida por segundo.", on=al("pasivo", cond="quieto", mods={"regen%": 2})), "Cuenta historias si lo riegas.", "nat")
U("u_runa_primera", "Primera Runa", "secundaria", "runa", M, 90, "boss:x_vharn", {"cdr": 8, "def%": 10, "brk": 14},
  P("Palabra de Forja", "Cada 10 s tu siguiente habilidad no tiene coste e inflige un 40% más.", on=al("habilidad", [buff("u_runa1", 2, mods={"dmg": 40}, name="Palabra de Forja")], icd=10)), "Significa «sé».", "fue")
U("u_farol_faro", "Candil del Farero", "secundaria", "farol", L, 52, "boss:x_farero", {"mf": 14, "d_luz": 10},
  P("Encontrar el Camino", "Revela en el minimapa los secretos cercanos y otorga +10% de fortuna.", mods={"mf": 10, "reveal": 1}), "No ilumina el camino. Ilumina lo que se esconde al lado.", "luz")

# ===================================================================== ARMADURAS LEGENDARIAS Y MÍTICAS
U("u_yelmo_astado", "Yelmo del Rey Astado", "yelmo", "media", L, 14, "boss:b_morvath", {"hp%": 7, "atk%": 3},
  P("Corazón del Bosque", "Al bajar del 40% de vida ganas Regeneración 6 s (cada 25 s).", on=al("vida_baja", [buff("regeneracion", 6, n=3)], icd=25)), "Las astas siguen creciendo.")
U("u_yelmo_faraon", "Nemes de Akhem-Ra", "yelmo", "tela", L, 38, "boss:b_akhem", {"cdr": 6, "d_fue": 8},
  P("Mandato", "Tu habilidad definitiva se recarga un 15% más rápido.", mods={"cdr_ult": 15}), "Susurra órdenes en una lengua muerta.")
U("u_yelmo_liche", "Corona de Escarcha Funeraria", "yelmo", "tela", M, 78, "boss:b_valdrak", {"d_som": 14, "cdr": 8, "hp%": 6},
  P("Reinado sin Fin", "Los enemigos que matas dejan un alma. Con 10 almas: explosión de 500% en 8 m.", on=al("muerte_n", [circulo(8, 5.0, el="som", brk=20)], n=10)), "Pesa como un reino.", "som")
U("u_yelmo_bufon", "Máscara del Espantajo", "yelmo", "ligera", L, 60, "boss:e_espantajo", {"eva": 4, "mf": 10},
  P("Susto", "Esquivar aterroriza a los enemigos cercanos 1 s (cada 5 s).", on=al("esquiva", [circulo(4, 0.5, el="som", st=st("miedo", 1.0))], icd=5)), "La sonrisa cambia de lado.")
U("u_yelmo_dragon", "Cráneo de Cría Alfa", "yelmo", "pesada", L, 84, "boss:b_vyrmathra", {"r_fue": 25, "def%": 8},
  P("Aliento Heredado", "Cada 12 s, tu siguiente habilidad exhala fuego: 250% en cono.", on=al("habilidad", [arco(7, 60, 2.5, el="fue", brk=8, st=st("quemadura", 4))], icd=12)), "Todavía tose humo.", "fue")
U("u_hombreras_gemelas", "Hombros del Coloso", "hombreras", "pesada", L, 26, "boss:b_gemelos", {"brk": 12, "hp%": 5},
  P("Peso Muerto", "Los enemigos que golpeas quedan un 15% más lentos.", on=al("golpe", [paso("status", id="ralentizado", dur=1.5)], prob=0.15)), "Una para cada gemelo. Ahora ambas son tuyas.")
U("u_hombreras_cuervo", "Manto de Cuervos", "hombreras", "tela", L, 70, "mundo:muertos", {"eva": 3, "d_som": 8},
  P("Bandada", "Al recibir daño, 20% de probabilidad de liberar cuervos (5 × 50%).", on=al("herido", [proy(0.5, n=5, ang=360, spd=13, rng=10, el="som", home=4)], prob=0.2, icd=2)), "Cuentan hasta siete. Luego empiezan otra vez.", "som")
U("u_hombreras_tormenta", "Pararrayos de Tiamorr", "hombreras", "media", L, 32, "boss:w_tiamorr", {"d_ray": 12, "r_ray": 20},
  P("Imán de Tormentas", "Cada 6 s un rayo golpea a un enemigo cercano (220%).", on=al("intervalo", [paso("chain", c=2.2, n=1, r=8, el="ray")], icd=6)), "No es recomendable para gente alta.", "ray")
U("u_pecho_mamut", "Pellejo de Urgamok", "pecho", "media", L, 58, "boss:b_urgamok", {"hp%": 10, "r_hie": 25},
  P("Grasa de Yeti", "Recibes un 8% menos de daño; el doble si estás congelado o ralentizado.", mods={"red": 8}), "Abriga. Huele. Abriga mucho.")
U("u_pecho_coraza_viva", "Coraza que Respira", "pecho", "pesada", M, 82, "boss:g_coloso", {"def%": 14, "hp%": 10, "regen%": 0.5},
  P("Metal Vivo", "Cada 5 s sin recibir daño ganas un escudo del 12%.", on=al("sin_dano", [escudo(12, 30)], n=5)), "Inspira cuando tú espiras.")
U("u_pecho_sombra", "Segunda Piel", "pecho", "ligera", L, 74, "boss:b_viuda", {"eva": 5, "crit": 4},
  P("Mudar de Piel", "Un golpe que te quite más del 25% de la vida se reduce a la mitad (cada 20 s).", on=al("golpe_grande", [paso("half")], icd=20)), "Te queda perfecta. Eso es lo inquietante.")
U("u_pecho_reina", "Vestido de Invierno", "pecho", "tela", M, 58, "boss:b_isolde", {"d_hie": 16, "shp": 14, "hp%": 6},
  P("Ventisca Cortés", "Los enemigos a menos de 5 m sufren Frío cada 2 s.", on=al("intervalo", [circulo(5, 0.4, el="hie", st=st("frio", 4))], icd=2)), "Isolde bailó con él una única vez.", "hie")
U("u_pecho_magma", "Peto de Vulkanor", "pecho", "pesada", L, 86, "boss:w_vulkanor", {"d_fue": 10, "thorns": 40},
  P("Superficie Fundida", "Quien te golpea cuerpo a cuerpo sufre Quemadura.", on=al("herido", [circulo(3, 0.4, el="fue", st=st("quemadura", 4))], icd=0.5)), "Se enfría en unos doscientos años.", "fue")
U("u_guantes_verdugo", "Manos Limpias", "guantes", "media", L, 18, "boss:b_verdugo", {"crit": 4, "critd": 12},
  P("Sin Culpa", "Los críticos restauran un 2% de tu recurso.", on=al("critico", [recurso(3)], icd=0.3)), "Lavadas mil veces.")
U("u_guantes_relojero", "Dedos del Relojero", "guantes", "ligera", L, 72, "secreto", {"as": 6, "cdr": 5},
  P("Tic, Tac", "Cada golpe básico reduce 0,15 s tus reutilizaciones.", on=al("basico", [paso("cdr", v=0.15)])), "Aún giran solos cuando duermes.")
U("u_guantes_fragua", "Guanteletes de la Fragua Perdida", "guantes", "pesada", L, 30, "boss:b_ignarok", {"d_fue": 8, "brk": 12},
  P("Al Rojo Vivo", "Tus golpes básicos tienen un 25% de probabilidad de quemar.", on=al("golpe", [paso("status", id="quemadura", dur=4)], prob=0.25)), "No los uses para saludar.", "fue")
U("u_guantes_titiritero", "Hilos de la Comadre", "guantes", "tela", L, 46, "boss:b_comadres", {"summ": 16, "dot": 10},
  P("Marionetas", "Tus invocaciones duran un 40% más.", mods={"summ_dur": 40}), "Si tiras del correcto, sonríe.")
U("u_pant_duna", "Faldón de los Mil Pasos", "pantalones", "ligera", L, 36, "boss:b_nahasha", {"ms": 5, "eva": 3},
  P("Espejismo", "Esquivar con éxito deja un espejismo que distrae a los enemigos 3 s.", on=al("esquiva", [invoca("pet_senuelo", 1, 3)], icd=8)), "Has dado novecientos noventa y nueve.")
U("u_pant_osario", "Escarcelas del Osario", "pantalones", "pesada", L, 70, "boss:b_osario", {"def%": 9, "r_som": 20},
  P("Refuerzo Óseo", "Cada enemigo a menos de 6 m te da +3% de defensa (máx. +24%).", on=al("pasivo", cond="cerca", mods={"def%": 3}, stack=8)), "Hechas de rodillas ajenas.")
U("u_pant_marea", "Calzas de Anguila Eléctrica", "pantalones", "media", L, 50, "boss:w_kraken", {"d_ray": 9, "r_ray": 15},
  P("Descarga", "Al esquivar, electrocutas a los enemigos cercanos (150%).", on=al("esquiva", [circulo(4, 1.5, el="ray", st=st("electrizado", 5, n=2))], icd=3)), "No mojar.", "ray")
U("u_botas_siete", "Botas de Siete Tumbas", "botas", "media", L, 66, "secreto", {"ms": 7, "hp%": 4},
  P("Pasos de Muerto", "Caminas un 10% más rápido fuera de combate y no activas trampas de suelo.", mods={"ms_ooc": 10, "notrap": 1}), "Cada bota perteneció a un difunto distinto. No insistas en lo de los números.")
U("u_botas_hermes", "Talones del Halcón", "botas", "ligera", M, 88, "mundo:dragon", {"ms": 9, "eva": 6, "crit": 5},
  P("Segundo Viento", "Ganas una carga adicional de esquiva.", mods={"dodge+": 1}), "El halcón pidió que se las devolvieras.")
U("u_botas_glaciar", "Huella de Glaciar", "botas", "pesada", L, 60, "boss:b_golem_invierno", {"def%": 7, "d_hie": 8},
  P("Escarcha a tu Paso", "Dejas un rastro helado que ralentiza a los enemigos.", on=al("tras_mover", [zona(1.8, 3, 0.2, el="hie", st=st("ralentizado", 1.5))], n=2.5)), "El suelo cruje antes de que llegues.", "hie")
U("u_botas_brasa", "Paso Ígneo", "botas", "tela", L, 86, "mundo:dragon", {"ms": 5, "d_fue": 9},
  P("Rastro de Brasas", "Esquivar deja un rastro de fuego (90% cada 0,5 s).", on=al("esquiva", [zona(2.0, 3, 0.9, el="fue")], icd=1.5)), "Evitar alfombras.", "fue")

# ===================================================================== JOYAS
U("u_amu_morvath", "Semilla Negra", "amuleto", "joya", L, 14, "boss:b_morvath", {"hp%": 5, "regen%": 0.4}, P("Germen", "Las pociones curan un 30% más.", mods={"pot": 30}), "Late despacio.")
U("u_amu_capataz", "Silbato del Capataz", "amuleto", "joya", L, 24, "mundo:montanas", {"cdr": 5, "ms": 3}, P("¡A Trabajar!", "Usar una habilidad te acelera un 10% durante 3 s.", on=al("habilidad", [buff("u_silbato", 3, mods={"ms": 10, "as": 6}, name="¡A Trabajar!")])), "Lo oyes a veces, muy al fondo de la mina.")
U("u_amu_escorpion", "Aguijón de Sekhara", "amuleto", "joya", L, 36, "boss:b_sekhara", {"crit": 5, "dot": 10}, P("Picadura Real", "Los críticos contra enemigos envenenados infligen un 25% más.", on=al("golpe", cond="objetivo:veneno", mods={"critd": 25})), "La reina tenía tres.", "nat")
U("u_amu_luna", "Lágrima de Luna Roja", "amuleto", "joya", M, 90, "boss:e_luna_sangre", {"critd": 24, "ls": 2, "crit": 5}, P("Hemorragia", "Los críticos siempre causan Sangrado.", on=al("critico", [paso("status", id="sangrado", dur=5)])), "Llora una vez al mes.")
U("u_amu_devorador", "Boca de Soles", "amuleto", "joya", M, 98, "boss:w_devorador", {"dmg": 8, "d_som": 12, "hp%": 8}, P("Hambre Estelar", "Cada élite o jefe derrotado te da +4% de daño hasta salir (máx. +20%).", on=al("muerte", [buff("u_hambre", 9999, mods={"dmg": 4}, name="Hambre Estelar", max=5)], cond="objetivo:elite")), "No la acerques a una vela.", "som")
U("u_amu_corazon", "Corazón de la Forja", "amuleto", "joya", X, 100, "ancestral", {"atk%": 10, "hp%": 12, "cdr": 8, "r_all": 10}, P("Latido Primordial", "Cada 10 s, un latido te cura un 8%, limpia un estado negativo y da +15% de daño 4 s.", on=al("intervalo", [cura(8), paso("cleanse", to="self"), buff("u_latido", 4, mods={"dmg": 15}, name="Latido Primordial")], icd=10)), "Late desde antes que tú. Latirá después.", "fue")
U("u_ani_alianza", "Alianza Rota", "anillo", "joya", L, 20, "boss:b_gemelos", {"atk%": 4, "def%": 4}, P("Dos Mitades", "Con un aliado a menos de 6 m: +10% de daño.", on=al("pasivo", cond="aliado<6", mods={"dmg": 10})), "Falta la otra mitad.")
U("u_ani_sapo", "Verruga de Oro", "anillo", "joya", L, 44, "boss:b_gorbag", {"gold": 25, "mf": 12}, P("Croar de Fortuna", "Los cofres dan un 25% más de oro.", mods={"chest_gold": 25}), "Técnicamente es una joya.")
U("u_ani_glaciar", "Nudo de Hielo", "anillo", "joya", L, 58, "boss:b_golem_invierno", {"d_hie": 10, "critd": 10}, P("Quebrar", "Los enemigos congelados reciben un 20% más de daño tuyo.", on=al("golpe", cond="objetivo:congelado", mods={"dmg": 20})), "No sale. Nunca.", "hie")
U("u_ani_muerte", "Sello de Valdrak", "anillo", "joya", L, 74, "boss:b_valdrak", {"d_som": 10, "summ": 14}, P("Vasallaje", "+1 al máximo de esqueletos y torretas.", mods={"summ_max": 1}), "Firma cartas él solo.", "som")
U("u_ani_ouroboros", "Ouroboros de Ascua", "anillo", "joya", L, 86, "boss:b_dragon_infernal", {"d_fue": 10, "atk%": 4}, P("Ciclo Ígneo", "Tus quemaduras duran el doble.", mods={"dur": 25, "dot": 15}), "Se muerde la cola para no morderte a ti.", "fue")
U("u_ani_silencio", "Anillo del Olvidado", "anillo", "joya", M, 96, "boss:x_olvidado", {"dmg": 6, "crit": 6, "critd": 16}, P("Nadie te Recuerda", "Los enemigos te detectan a la mitad de distancia; el primer golpe inflige un 150% más.", mods={"aggro-": 50}, on=al("primer_golpe", mods={"dmg": 150})), "¿De quién era?")
U("u_ani_reina", "Alianza de Isolde", "anillo", "joya", L, 58, "boss:b_isolde", {"cdr": 5, "d_hie": 8}, P("Promesa Helada", "Tu definitiva congela a los enemigos cercanos 2 s.", on=al("definitiva", [circulo(7, 1.0, el="hie", st=st("congelado", 2))])), "Él dijo que volvería en primavera.", "hie")
U("u_ani_eclipse", "Anillo de Bailey", "anillo", "joya", M, 98, "boss:b_nyxar", {"d_som": 12, "d_luz": 12, "crit": 5}, P("Perlas de Luz", "Cada 7.º golpe libera perlas de luz (5 × 90%).", on=al("golpe_n", [proy(0.9, n=5, ang=360, spd=14, rng=9, el="luz", home=4)], n=7)), "El último destello antes de la totalidad.", "luz")
U("u_rel_huevo", "Huevo que Aún Late", "reliquia", "joya", L, 84, "boss:b_vyrmathra", {"d_fue": 10, "hp%": 5}, P("Eclosión", "Cada 45 s nace una cría de dragón que lucha 15 s contigo.", on=al("golpe", [invoca("pet_cria", 1, 15)], icd=45)), "Mantener caliente.", "fue")
U("u_rel_reloj", "Reloj sin Manecillas", "reliquia", "joya", L, 72, "boss:b_viuda", {"cdr": 7, "eva": 3}, P("Hora Perdida", "Al caer, vuelves a la vida 5 s antes (una vez por partida).", on=al("letal", [cura(50), buff("invulnerable", 2)], icd=9999)), "Marca la hora correcta. Tú vas tarde.")
U("u_rel_yunque", "Yunque de Bolsillo", "reliquia", "joya", L, 46, "boss:x_vharn", {"brk": 14, "atk%": 4}, P("Bien Templado", "Tus mejoras de forja tienen un 5% más de probabilidad de éxito.", mods={"forge+": 5}), "Pesa exactamente lo mismo que uno grande.")
U("u_rel_mercader", "Libro de Cuentas Dorado", "reliquia", "joya", L, 50, "boss:e_mercader", {"gold": 40, "mf": 14}, P("Interés Compuesto", "Cada 10.000 de oro que llevas da +0,5% de daño (máx. +10%).", on=al("pasivo", cond="oro", mods={"dmg": 10})), "Todas las deudas siguen abiertas.")
U("u_rel_eclipse", "Astrolabio de Vharn", "reliquia", "joya", X, 100, "ancestral", {"atk%": 9, "crit": 8, "area": 10, "mf": 25}, P("Alineación Perfecta", "Cada 30 s se alinean los astros 8 s: todas tus habilidades se recargan el doble de rápido y +20% de daño.", on=al("intervalo", [buff("u_astro", 8, mods={"dmg": 20, "cdr": 35}, name="Alineación Perfecta")], icd=30)), "Predice exactamente un eclipse. Este.", "luz")


# ===================================================================== TROFEOS DE JEFES DE GREMIO Y MUNDIALES
U("u_martillo_ymirion", "Primer Invierno", "arma", "gran_martillo", L, 62, "boss:w_ymirion", {"d_hie": 14, "brk": 16},
  P("Paso del Titán", "Tu tercer golpe básico lanza un anillo helado de 6 m que inflige 180% y aplica Frío.", on=al("remate", [anillo(2.0, 6.0, 1.8, el="hie", brk=8, st=st("frio", 5, n=2))])), "Un dedo de Ymirion. El meñique.", "hie")
U("u_tridente_belzaroth", "Cláusula Final", "arma", "lanza", M, 88, "boss:g_belzaroth", {"d_fue": 16, "dmg_elite": 14, "ls": 3},
  P("Letra Pequeña", "Tus golpes firman un contrato: tras 3 s, el enemigo sufre 350% de daño de fuego (cada 5 s).", on=al("golpe", [circulo(2.5, 3.5, el="fue", o="victim", at=3.0, brk=10)], icd=5)), "Firmado con sangre. La tuya, si no lees.", "fue")
U("u_relicario_hidra", "Séptimo Juramento", "reliquia", "joya", M, 90, "boss:g_hidra", {"hp%": 9, "dmg": 6, "regen%": 0.5},
  P("Una Cabeza Más", "Al caer, regeneras un 40% de la vida y atacas un 30% más rápido 6 s (cada 120 s).", on=al("letal", [cura(40), buff("u_hidra7", 6, mods={"as": 30, "dmg": 15}, name="Una Cabeza Más")], icd=120)), "Seis ya cumplieron. Falta la que muerde.", "nat")

# --------------------------------------------------------------------------- mascotas creadas por objetos
MASCOTAS_OBJ = [
    {"id": "pet_reflejo", "name": "Reflejo", "model": "sombra", "tint": "#7a6bff", "scale": 1.0, "hp": 0.3, "atk": 0.45, "ms": 6.5, "r": 0.4, "ai": "melee",
     "attacks": [accion("pet_ref_t", "Corte", [arco(2.1, 90, 1.0, at=0.15, el="som")], cd=0.7, rng=1.9, rec=0.3, anim="1h_a")]},
    {"id": "pet_cria", "name": "Cría de Dragón", "model": "cria_dragon", "tint": "#ff8a4a", "scale": 0.8, "hp": 0.5, "atk": 0.6, "ms": 6.0, "r": 0.5, "ai": "ranged",
     "attacks": [accion("pet_cria_f", "Llamita", [arco(4.5, 45, 1.0, at=0.25, el="fue", st=st("quemadura", 3))], cd=1.5, rng=4.0, rec=0.4, anim="breath")]},
    {"id": "pet_senuelo", "name": "Espejismo", "model": "sombra", "tint": "#ffe0a0", "scale": 1.0, "hp": 0.6, "atk": 0.0, "ms": 0, "r": 0.4, "ai": "decoy", "taunt": True, "attacks": []},
]

# --------------------------------------------------------------------------- conjuntos
CONJUNTOS = []


def C(id, name, peso, cls, ilvl, src, b2, b4, b6, lore, piezas=("yelmo", "hombreras", "pecho", "guantes", "pantalones", "botas")):
    CONJUNTOS.append({"id": id, "name": name, "type": peso, "cls": cls, "ilvl": ilvl, "src": src, "pieces": list(piezas), "b": {"2": b2, "4": b4, "6": b6} if len(piezas) == 6 else {"2": b2, "3": b4}, "lore": lore})


C("c_bar_1", "Furia del Clan Oso", "media", "barbaro", 40, "mazmorra:2", {"mods": {"hp%": 8}}, P("Garra de Oso", "Torbellino cuesta la mitad.", sk="bar_torbellino", md=m("cost", 0.5)),
  P("Madre Osa", "Torbellino inflige un 60% más de daño y te da un 20% de reducción de daño mientras dura.", sk="bar_torbellino", md=[m("c", 1.6), {"add": [buff("c_osa", 3, mods={"red": 20}, name="Madre Osa")]}]), "El clan marchó al sur. Solo volvieron las armaduras.")
C("c_bar_2", "Regalía del Cataclismo", "media", "barbaro", 85, "infernal", {"mods": {"atk%": 7}}, P("Tierra Rota", "Golpe Sísmico se recarga un 40% más rápido.", sk="bar_sismo", md=m("cd", 0.6)),
  P("Señor del Seísmo", "Golpe Sísmico y Salto Demoledor infligen un 80% más de daño.", sk="bar_sismo,bar_salto", md=m("c", 1.8)), "Las grietas del peto siguen abriéndose.")
C("c_cab_1", "Guardia de la Ciudadela", "pesada", "caballero", 40, "mazmorra:2", {"mods": {"def%": 10}}, P("Formación", "Golpe de Escudo otorga Fortaleza 4 s.", sk="cab_golpe", md={"add": [buff("fortaleza", 4)]}),
  P("Nadie Cae", "Mientras tengas más del 60% de vida, los aliados a 8 m reciben un 15% menos de daño.", on=al("intervalo", [buff("c_guardia", 1.6, to="allies", r=8, mods={"red": 15}, name="Nadie Cae")], icd=1, cond="vida>60")), "La puerta cayó. La guardia no.")
C("c_cab_2", "Juramento del Contragolpe", "pesada", "caballero", 85, "infernal", {"mods": {"blk": 8}}, P("Paciencia", "Contraataque dura el doble.", sk="cab_contra", md=m("dur", 2.0)),
  P("Ojo por Ojo", "Contraataque inflige un 150% más de daño y golpea a todos los enemigos cercanos.", sk="cab_contra", md=[m("c", 2.5), m("r", 1.4)]), "Nunca golpearon primero.")
C("c_ase_1", "Hermandad del Silencio", "ligera", "asesino", 40, "mazmorra:2", {"mods": {"crit": 5}}, P("Desde la Sombra", "Paso Sombrío se recarga un 40% más rápido.", sk="ase_paso", md=m("cd", 0.6)),
  P("Ejecución Perfecta", "Puñalada Trapera inflige un 90% más y siempre cuenta como por la espalda.", sk="ase_punalada", md=[m("c", 1.9), {"back": True}]), "Nadie ha visto a ninguno. Ni siquiera ellos entre sí.")
C("c_ase_2", "Segunda Muda de la Víbora", "ligera", "asesino", 85, "infernal", {"mods": {"dot": 18}}, P("Colmillos", "Hojas Envenenadas aplica 1 carga adicional.", sk="ase_hoja", md={"onhit": [st("veneno", 6)]}),
  P("Veneno Real", "El Veneno inflige un 80% más de daño.", mods={"dot": 80}), "La primera muda sigue en el nido.")
C("c_mag_1", "Vestiduras del Incendiario", "tela", "mago", 40, "mazmorra:2", {"mods": {"d_fue": 12}}, P("Mecha Corta", "Bola de Fuego cuesta un 40% menos y se recarga un 30% más rápido.", sk="mag_bola", md=[m("cost", 0.6), m("cd", 0.7)]),
  P("Incendio", "Bola de Fuego inflige un 70% más y explota un 30% más grande.", sk="mag_bola", md=[m("c", 1.7), m("r", 1.3)]), "Huele a biblioteca quemada.")
C("c_mag_2", "Atuendo del Ojo de la Tormenta", "tela", "mago", 85, "infernal", {"mods": {"d_ray": 14}}, P("Conductividad", "Cadena de Relámpagos rebota 3 veces más.", sk="mag_cadena", md=m("n", add=3)),
  P("Tormenta Perfecta", "Cadena de Relámpagos y Rayo Desintegrador infligen un 85% más.", sk="mag_cadena,mag_rayo", md=m("c", 1.85)), "Dentro siempre está en calma.")
C("c_caz_1", "Pieles del Rastreador", "ligera", "cazador", 40, "mazmorra:2", {"mods": {"as": 7}}, P("Rastro Fresco", "Tus trampas se recargan un 40% más rápido.", sk="caz_trampa", md=m("cd", 0.6)),
  P("Coto de Caza", "Trampas y Lluvia de Flechas infligen un 80% más.", sk="caz_trampa,caz_lluvia", md=m("c", 1.8)), "Cada piel tiene un nombre bordado por dentro.")
C("c_caz_2", "Plumaje del Halcón Eclipsado", "ligera", "cazador", 85, "infernal", {"mods": {"critd": 24}}, P("Ojos Arriba", "Halcón del Eclipse se recarga un 30% más rápido.", sk="caz_halcon", md=m("cd", 0.7)),
  P("Rey del Cielo", "Disparo Perforante y Ráfaga Múltiple infligen un 70% más.", sk="caz_perforante,caz_rafaga", md=m("c", 1.7)), "Las plumas apuntan siempre al sol que falta.")
C("c_pal_1", "Hábito del Alba", "pesada", "paladin", 40, "mazmorra:2", {"mods": {"healp": 14}}, P("Manos Abiertas", "Luz Sanadora se recarga un 35% más rápido.", sk="pal_sanar", md=m("cd", 0.65)),
  P("Milagro Común", "Luz Sanadora cura también a todos los aliados cercanos un 14%.", sk="pal_sanar", md={"add": [cura(14, to="allies", r=10)]}), "Remendado por generaciones de fieles.")
C("c_pal_2", "Arnés del Juicio", "pesada", "paladin", 85, "infernal", {"mods": {"d_luz": 14}}, P("Peso de la Ley", "Castigo se recarga un 35% más rápido.", sk="pal_castigo", md=m("cd", 0.65)),
  P("Veredicto", "Castigo y Martillo Sagrado infligen un 85% más.", sk="pal_castigo,pal_martillo", md=m("c", 1.85)), "La balanza grabada nunca está equilibrada.")
C("c_nig_1", "Sudario del Enterrador", "tela", "nigromante", 60, "mazmorra:3", {"mods": {"summ": 16}}, P("Tierra Removida", "Alzar Esqueletos invoca 1 más.", sk="nig_alzar", md=m("n", add=1)),
  P("Cementerio Andante", "Tus invocaciones infligen un 80% más de daño.", mods={"summ": 80}), "La tierra de los bolsillos es de siete cementerios.")
C("c_nig_2", "Galas del Hueso Blanco", "tela", "nigromante", 85, "infernal", {"mods": {"crit": 6}}, P("Astillar", "Lanza de Hueso no tiene coste.", sk="nig_lanza", md=m("cost", 0.0)),
  P("Catedral Ósea", "Lanza de Hueso y Explosión Cadavérica infligen un 90% más.", sk="nig_lanza,nig_explosion", md=m("c", 1.9)), "Blanqueado con esmero.")
C("c_dru_1", "Corteza del Anciano", "ligera", "druida", 45, "mazmorra:3", {"mods": {"hp%": 9}}, P("Piel de Oso", "Forma de Oso se recarga un 35% más rápido.", sk="dru_oso", md=m("cd", 0.65)),
  P("El Gran Oso", "En Forma de Oso infliges un 60% más de daño.", on=al("pasivo", cond="forma", mods={"dmg": 60})), "Crece un anillo cada año.")
C("c_dru_2", "Manto del Vendaval", "ligera", "druida", 85, "infernal", {"mods": {"d_nat": 14}}, P("Viento Cambiante", "Huracán se recarga un 35% más rápido.", sk="dru_huracan", md=m("cd", 0.65)),
  P("Tempestad Verde", "Huracán, Enjambre y Zarzas infligen un 80% más.", sk="dru_huracan,dru_enjambre,dru_zarzas", md=m("c", 1.8)), "Nunca está seco. Nunca está quieto.")
C("c_for_1", "Mandil del Maestro", "pesada", "forjarrunas", 45, "mazmorra:3", {"mods": {"brk": 16}}, P("Runas Prestas", "Runa Explosiva se recarga un 40% más rápido.", sk="for_runa", md=m("cd", 0.6)),
  P("Campo Rúnico", "Runa Explosiva y Yunque Arrojado infligen un 90% más.", sk="for_runa,for_yunque", md=m("c", 1.9)), "Los bolsillos siguen llenos de clavos.")
C("c_for_2", "Chasis del Autómata", "pesada", "forjarrunas", 85, "infernal", {"mods": {"summ": 18}}, P("Producción", "Torreta de Runas construye 1 más.", sk="for_torreta", md=m("n", add=1)),
  P("Ejército de Hierro", "Torretas y Coloso infligen un 90% más de daño.", mods={"summ": 90}), "Los remaches se aprietan solos.")
C("c_seg_1", "Mortaja Lunar", "media", "segador", 60, "mazmorra:3", {"mods": {"d_som": 12}}, P("Marea Nocturna", "Siega Lunar se recarga un 35% más rápido.", sk="seg_siega", md=m("cd", 0.65)),
  P("Luna Nueva", "Siega Lunar y Cosecha infligen un 80% más.", sk="seg_siega,seg_cosecha", md=m("c", 1.8)), "No proyecta sombra. La sombra la lleva puesta.")
C("c_seg_2", "Regalía de la Totalidad", "media", "segador", 85, "infernal", {"mods": {"critd": 26}}, P("Oscurecer", "Totalidad dura un 40% más.", sk="seg_totalidad", md=m("dur", 1.4)),
  P("Destino Cumplido", "Guadaña del Destino y Media Luna infligen un 90% más.", sk="seg_destino,seg_media_luna", md=m("c", 1.9)), "Se viste una sola vez.")
JO = ("amuleto", "anillo", "reliquia")
C("c_joya_forja", "Legado del Herrero", "joya", None, 50, "secreto", {"mods": {"atk%": 5, "brk": 8}}, P("Buen Acero", "+12% de daño a jefes y +12% de Quiebre.", mods={"dmg_boss": 12, "brk": 12}), None, "Pequeñas cosas hechas por manos enormes.", JO)
C("c_joya_fortuna", "Tesoro de la Urraca", "joya", None, 40, "secreto", {"mods": {"mf": 15}}, P("Brillo Ajeno", "+30% de oro y +20% de fortuna.", mods={"gold": 30, "mf": 20}), None, "Devuélvelo. O no.", JO)
C("c_joya_luna", "Fases de la Luna", "joya", None, 80, "infernal", {"mods": {"crit": 5}}, P("Luna Llena", "+30% de daño crítico y +8% de robo de recurso.", mods={"critd": 30, "res": 8}), None, "Tres joyas. Siempre falta la nueva.", JO)
C("c_joya_sol", "Reliquias del Sol Vivo", "joya", None, 80, "infernal", {"mods": {"hp%": 6}}, P("Mediodía Eterno", "+10% de reducción de daño y +12% de poder de curación.", mods={"red": 10, "healp": 12}), None, "Todavía dan calor.", JO)

NOMBRE_PIEZA = {"yelmo": "Yelmo", "hombreras": "Hombreras", "pecho": "Peto", "guantes": "Guanteletes", "pantalones": "Grebas", "botas": "Botas", "amuleto": "Amuleto", "anillo": "Anillo", "reliquia": "Reliquia"}


def piezas_conjunto():
    out = []
    for c in CONJUNTOS:
        for p in c["pieces"]:
            out.append({"id": f"{c['id']}_{p}", "name": f"{NOMBRE_PIEZA[p]} · {c['name']}", "slot": p, "type": c["type"], "rar": 4, "ilvl": c["ilvl"], "src": c["src"], "set": c["id"],
                        **({"cls": c["cls"]} if c["cls"] else {}), "lore": c["lore"], "uniq": True})
    return out
