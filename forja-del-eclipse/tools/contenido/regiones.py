"""Las ocho regiones de Ardehm: mapa, mazmorras, arenas, secretos, personajes y sucesos."""

REGIONES = []


def R(id, name, lo, hi, desc, lore, mobs, boss, world, dungeons, arena, npcs, places, secrets, look, elite, events, **kw):
    d = {"id": id, "name": name, "lvl": [lo, hi], "desc": desc, "lore": lore, "mobs": mobs, "boss": boss, "world": world, "dungeons": dungeons,
         "arena": arena, "npcs": npcs, "places": places, "secrets": secrets, "look": look, "elites": elite, "events": events}
    d.update(kw)
    REGIONES.append(d)


def D(id, name, lvl, boss, mobs, theme, rooms, desc, mods=None, gim=None):
    """Mazmorra: rooms = nº de salas; gim = peculiaridad (llaves, sacerdotes, oscuridad…)."""
    return {"id": id, "name": name, "lvl": lvl, "boss": boss, "mobs": mobs, "theme": theme, "rooms": rooms, "desc": desc, "gim": gim or "limpiar", "mods": mods or {}}


def N(id, name, role, model, hi, tint=None):
    d = {"id": id, "name": name, "role": role, "model": model, "hi": hi}
    if tint:
        d["tint"] = tint
    return d


def S(id, name, kind, n, obj, hint, reward, persist=False, **kw):
    """Secreto: kind = tocar | encender | leer | ofrenda | cazar | romper | espejo."""
    d = {"id": id, "name": name, "kind": kind, "n": n, "obj": obj, "hint": hint, "rew": reward, "persist": persist}
    d.update(kw)
    return d


R("bosque", "Bosque de los Condenados", 1, 14,
  "Árboles que recuerdan, niebla que susurra y una luna de cobre que no se pone.",
  "Aquí ahorcaba el rey Halvard a los que no podían pagar el diezmo. Los árboles crecieron con ellos dentro.",
  {"m_lobo": 10, "m_condenado": 10, "m_ahorcado": 6, "m_arana": 7, "m_bruja_zarzal": 4, "m_ent": 3, "m_fatuo": 4}, "b_morvath", "w_behemot",
  [D("d_tejedora", "Nido de la Tejedora", 6, "b_tejedora", {"m_arana": 10, "m_cria_arana": 8, "m_condenado": 3}, "cueva_bosque", 6, "Seda en las paredes, silencio en el techo. No mires arriba.", gim="huevos"),
   D("d_cadalso", "El Cadalso Hundido", 10, "b_verdugo", {"m_condenado": 10, "m_ahorcado": 7, "m_fatuo": 4, "m_bruja_zarzal": 3}, "cripta", 7, "La justicia del rey Halvard, tres pisos bajo tierra.", gim="llaves"),
   D("d_guarida", "Guarida de Colmillo Negro", 14, "b_colmillo", {"m_lobo": 12, "m_ent": 3, "m_bruja_zarzal": 4}, "cueva_bosque", 7, "Los huesos de la entrada son decoración. Los del fondo, no.", gim="manada")],
  {"id": "a_bosque", "name": "Claro del Último Aliento", "lvl": 8, "theme": "bosque"},
  [N("n_eldwin", "Capitana Eldwin", "misiones", "guardia", "Si has cruzado la niebla, sirves. Si vuelves, serás de los nuestros."),
   N("n_bruna", "Bruna la Tuerta", "herrera", "herrera", "Me falta un ojo, no puntería. ¿Qué te arreglo?"),
   N("n_tobb", "Tobb el Buhonero", "mercader", "mercader", "Todo lo que ves se vende. Lo que no ves, también.")],
  ["Campamento del Umbral", "Molino de los Colgados", "Arboleda Susurrante", "Laguna Negra", "Cementerio de Halvard", "Puente del Verdugo", "Círculo de Raíces", "Claro de la Luna"],
  [S("s_luciernagas", "Siete Luces Doradas", "tocar", 7, "luciernaga", "Entre los fuegos fatuos hay siete que no quieren matarte. Síguelas en una misma expedición.", {"boss": "x_astado"}),
   S("s_tronco", "El Tronco Hueco", "romper", 1, "muro_raices", "Las raíces de la Arboleda suenan a hueco.", {"chest": "secreto"}),
   S("s_diario_leñador", "Diario del Leñador", "leer", 5, "pagina", "Un leñador dejó páginas clavadas en los árboles.", {"codex": "h_lenador", "item": "epica", "title": "t_lenador"}, persist=True),
   S("s_ofrenda_luna", "Ofrenda a la Luna de Cobre", "ofrenda", 1, "altar_luna", "El altar del claro pide 10 de Savia Negra.", {"chest": "secreto", "buff": "don_fortuna"}, cost={"savia_negra": 10})],
  {"sky": ["#1b2a33", "#7a5a3a"], "fog": "#3b4a48", "fogd": 0.018, "sun": "#ffb27a", "sune": 0.9, "amb": "#5d7a78", "ground": ["#3c4a2c", "#4d4630", "#2b3326"], "path": "#6a5a42", "liquid": "#1f3a35", "weather": "niebla", "part": "hojas"},
  ["veloz", "maldito", "regenerador", "ponzonoso"], ["emboscada", "caravana", "ritual"], music="bosque")

R("montanas", "Montañas de Hierro", 12, 26,
  "Minas que respiran, forjas robadas y un rey que se coronó a martillazos.",
  "Las Montañas dieron hierro a los ocho reinos hasta que alguien bajó demasiado. El hierro empezó a pedir algo a cambio.",
  {"m_saqueador": 10, "m_ballestero": 6, "m_trasgo": 9, "m_golem_mena": 3, "m_murcielago": 6, "m_capataz": 3, "m_escarabajo": 5}, "b_gorrak", "w_tiamorr",
  [D("d_vetas", "Las Vetas Vacías", 17, "b_kragh", {"m_trasgo": 10, "m_murcielago": 8, "m_escarabajo": 5}, "mina", 7, "Se llevaron el hierro. Algo se está llevando la montaña.", gim="explosivos"),
   D("d_fragua", "La Fragua Perdida", 21, "b_ignarok", {"m_saqueador": 8, "m_capataz": 3, "m_golem_mena": 5, "m_ballestero": 5}, "forja", 7, "Mil años sin herreros y sigue encendida.", gim="valvulas"),
   D("d_gemela", "Bóveda de los Gemelos", 25, "b_gemelos", {"m_golem_mena": 5, "m_saqueador": 8, "m_ballestero": 6, "m_escarabajo": 4}, "forja", 8, "Dos cerraduras, dos llaves, dos guardianes.", gim="llaves")],
  {"id": "a_montanas", "name": "El Yunque", "lvl": 20, "theme": "montanas"},
  [N("n_dorn", "Dorn Barbagris", "misiones", "enano", "Gorrak me quitó la mina, la corona y la jarra. Lo de la jarra no se lo perdono."),
   N("n_hilde", "Hilde Mazafina", "herrera", "herrera", "Más fuego, menos charla."),
   N("n_pico", "Pico el Contrabandista", "mercader", "mercader", "Nada de esto es robado. Está… reubicado.")],
  ["Bastión de Dorn", "Mina del Ahogo", "Cantera Partida", "Puente de Cadenas", "Pozo de los Grilletes", "Mirador del Trueno", "Fundición Vieja", "Paso del Carnero"],
  [S("s_nidos", "Tres Nidos de Urraca", "cazar", 3, "m_urraca", "Las Urracas Ladronas vuelven siempre al mismo nido. Atrapa a tres.", {"boss": "x_urraca"}, persist=True),
   S("s_veta", "La Veta que Canta", "romper", 1, "muro_mena", "Pega la oreja a la roca, cerca del Pozo de los Grilletes.", {"chest": "secreto"}),
   S("s_cartas_mineros", "Cartas de los Mineros", "leer", 6, "pagina", "Los mineros escribían a casa. Nadie bajó a recoger el correo.", {"codex": "h_mineros", "item": "epica"}, persist=True),
   S("s_yunques", "Los Cuatro Yunques", "encender", 4, "yunque", "Cuatro yunques fríos esperan un golpe. En el mismo día.", {"chest": "secreto", "buff": "don_fuerza"})],
  {"sky": ["#5b7590", "#c9b9a0"], "fog": "#8b98a5", "fogd": 0.009, "sun": "#ffe3bd", "sune": 1.15, "amb": "#7e8ea0", "ground": ["#6b665f", "#59544e", "#7d776c"], "path": "#8a7a60", "liquid": "#3a4a58", "weather": "viento", "part": "polvo"},
  ["blindado", "berserker", "explosivo", "veloz"], ["emboscada", "rescate", "derrumbe"], music="montanas")

R("desierto", "Desierto de las Cenizas", 24, 38,
  "La arena todavía está caliente del día en que el sol se apagó.",
  "Fue el reino más luminoso del mundo. Miraban el eclipse desde las azoteas cuando el cielo cayó encendido.",
  {"m_escorpion": 8, "m_nomada": 9, "m_cultista": 7, "m_elem_ascuas": 5, "m_vibora": 7, "m_momia": 4, "m_buitre": 6}, "b_sekhara", "w_kharzul",
  [D("d_piramide", "Pirámide de Akhem-Ra", 29, "b_akhem", {"m_momia": 9, "m_vibora": 6, "m_escorpion": 6, "m_cultista": 4}, "tumba", 8, "La cámara está intacta. Los saqueadores también: siguen dentro.", gim="trampas"),
   D("d_abismo", "Foso de Nahasha", 33, "b_nahasha", {"m_vibora": 12, "m_escorpion": 8, "m_nomada": 5}, "cueva_arena", 7, "Baja en espiral, como ella.", gim="veneno"),
   D("d_templo_sol", "Templo del Sol Negro", 37, "b_zahir", {"m_cultista": 10, "m_elem_ascuas": 8, "m_nomada": 5}, "templo", 8, "Misa diaria. Combustible incluido: tú.", gim="rituales")],
  {"id": "a_desierto", "name": "Coliseo de Vidrio", "lvl": 31, "theme": "desierto"},
  [N("n_yasira", "Yasira, Voz del Pozo", "misiones", "nomada_amiga", "Bebe. Aquí el agua se ofrece antes que el nombre."),
   N("n_omar", "Omar Manosceniza", "herrera", "herrero", "Vidrio, hueso, hierro. Todo se afila."),
   N("n_zeb", "Zeb Tres Camellos", "mercader", "mercader", "Eran cuatro. No quiero hablar del cuarto.")],
  ["Oasis de Yasira", "Ciudad Enterrada", "Dunas del Vidrio", "Osario del Camello", "Obeliscos Gemelos", "Cañón de los Buitres", "Pozo de Ascuas", "Azoteas Caídas"],
  [S("s_obeliscos", "La Sombra de los Obeliscos", "encender", 3, "obelisco", "Tres obeliscos deben mirar al sol que ya no está.", {"chest": "secreto", "buff": "don_saber"}),
   S("s_tablillas", "Tablillas del Último Día", "leer", 6, "tablilla", "Alguien escribió la crónica del eclipse mientras ocurría.", {"codex": "h_ultimo_dia", "item": "epica"}, persist=True),
   S("s_camara", "La Cámara Vacía", "romper", 1, "muro_arena", "Una pared de la Ciudad Enterrada es más nueva que las demás.", {"chest": "secreto"}),
   S("s_ofrenda_sol", "Pan para el Sol", "ofrenda", 1, "altar_sol", "El altar del Pozo de Ascuas pide 10 de Vidrio Solar.", {"chest": "secreto", "buff": "don_fuerza"}, cost={"vidrio_solar": 10})],
  {"sky": ["#6b3a2a", "#e0a060"], "fog": "#b07850", "fogd": 0.011, "sun": "#ffc27a", "sune": 1.35, "amb": "#a0806a", "ground": ["#b08a5a", "#9a744a", "#6f5a48"], "path": "#c9a878", "liquid": "#ff7a2a", "weather": "ceniza", "part": "ascuas"},
  ["igneo", "veloz", "explosivo", "reflectante"], ["emboscada", "caravana", "tormenta"], music="desierto")

R("pantanos", "Pantanos Oscuros", 36, 50,
  "Agua sin fondo, luces que mienten y un rey que croa.",
  "Tres hermanas pidieron un deseo a la ciénaga. La ciénaga cumplió los tres con todo el que pasaba por allí.",
  {"m_hombre_lagarto": 9, "m_sapo": 6, "m_chaman": 4, "m_sanguijuela": 6, "m_cosa": 3, "m_mosquito": 7, "m_bruja_cienaga": 5}, "b_ulgoth", "w_kraken",
  [D("d_charca", "La Charca Real", 41, "b_gorbag", {"m_sapo": 8, "m_mosquito": 9, "m_hombre_lagarto": 6}, "cueva_pantano", 7, "Protocolo real: arrodíllate, no resbales, no parezcas una mosca.", gim="veneno"),
   D("d_casa_torcida", "La Casa Torcida", 45, "b_comadres", {"m_bruja_cienaga": 8, "m_cosa": 4, "m_chaman": 4, "m_sanguijuela": 5}, "casa_bruja", 7, "Por dentro es más grande. Por dentro tiene hambre.", gim="rituales"),
   D("d_templo_sumergido", "Templo Sumergido", 49, "b_leviatan", {"m_hombre_lagarto": 10, "m_chaman": 5, "m_sanguijuela": 7, "m_cosa": 3}, "templo_agua", 8, "La marea sube cada vez que alguien reza.", gim="mareas")],
  {"id": "a_pantanos", "name": "Foso de los Croadores", "lvl": 43, "theme": "pantanos"},
  [N("n_moira", "Moira la Guía", "misiones", "guia", "Pisa donde yo piso. No, ahí no. Ahí tampoco."),
   N("n_cort", "Cort Herrumbre", "herrera", "herrero", "Aquí el acero dura una semana. Mejor te lo forjo dos veces."),
   N("n_pez", "El Hombre del Pez", "mercader", "mercader", "El pez es quien pone los precios.")],
  ["Palafitos de Moira", "Isla de los Faroles", "Bosque de Mangles", "Aldea Hundida", "Círculo de las Comadres", "Costa Muerta", "Trono de Lodo", "Embarcadero Podrido"],
  [S("s_lamparas", "Las Cuatro Lámparas", "encender", 4, "lampara", "En la Costa Muerta hubo un faro. Sus lámparas siguen llenas.", {"boss": "x_farero"}),
   S("s_nanas", "Nanas de las Comadres", "leer", 6, "pagina", "Tres hermanas cantaban. Las letras flotan en botellas.", {"codex": "h_comadres", "item": "epica"}, persist=True),
   S("s_tumba_agua", "La Tumba de Agua", "romper", 1, "muro_raices", "Bajo los mangles hay una puerta que respira.", {"chest": "secreto"}),
   S("s_ofrenda_cieno", "Diezmo del Cieno", "ofrenda", 1, "altar_cieno", "El altar del Trono de Lodo pide 10 de Esporas Pálidas.", {"chest": "secreto", "buff": "don_fortuna"}, cost={"esporas_palidas": 10})],
  {"sky": ["#1c2a24", "#5a6a40"], "fog": "#3f5240", "fogd": 0.024, "sun": "#cfe08a", "sune": 0.7, "amb": "#5f7a5a", "ground": ["#3a4028", "#4a4a30", "#2a3022"], "path": "#5a4c36", "liquid": "#2f4a2a", "weather": "lluvia", "part": "luciernagas"},
  ["ponzonoso", "regenerador", "invocador", "maldito"], ["emboscada", "ritual", "rescate"], music="pantanos")

R("congelado", "Reino Congelado", 48, 62,
  "Un reino entero detenido a mitad de un baile.",
  "La reina Isolde pidió que el invierno esperara a su esposo. El invierno, muy educado, esperó. Y esperó.",
  {"m_lobo_glacial": 9, "m_escarchado": 8, "m_arpia": 6, "m_yeti": 3, "m_hechicera": 5, "m_elem_hielo": 5, "m_draugr": 5}, "b_golem_invierno", "w_ymirion",
  [D("d_palacio", "Palacio de Escarcha", 53, "b_isolde", {"m_escarchado": 10, "m_hechicera": 6, "m_elem_hielo": 5}, "palacio", 8, "Los invitados siguen en pie. La orquesta, también.", gim="hielo"),
   D("d_cueva_yeti", "Cueva del Abuelo", 57, "b_urgamok", {"m_yeti": 5, "m_lobo_glacial": 9, "m_arpia": 5}, "cueva_hielo", 7, "Cuatrocientas botas izquierdas ordenadas por talla.", gim="manada"),
   D("d_tumulo", "Túmulo de los Jarls", 61, "b_skoll", {"m_draugr": 10, "m_escarchado": 7, "m_elem_hielo": 4}, "cripta_hielo", 8, "Aquí descansan los reyes del norte. Descansaban.", gim="llaves")],
  {"id": "a_congelado", "name": "Lago de las Espadas", "lvl": 55, "theme": "congelado"},
  [N("n_sigrun", "Sigrun Lanzablanca", "misiones", "nordica", "Si dejas de temblar, es que te estás muriendo. Muévete."),
   N("n_ulf", "Ulf Martillosordo", "herrera", "herrero", "¿Eh? ¿Qué? ¡Más alto, que tengo la fragua encendida!"),
   N("n_inga", "Inga la Peletera", "mercader", "mercader", "Botas derechas a mitad de precio. No preguntes.")],
  ["Refugio de Sigrun", "Salón Helado", "Lago de las Espadas", "Bosque de Cristal", "Atalaya Rota", "Paso de los Yetis", "Campo de Estatuas", "Glaciar Madre"],
  [S("s_estatuas", "El Baile Interrumpido", "encender", 5, "estatua", "Cinco parejas de hielo esperan que alguien les devuelva la música.", {"chest": "secreto", "buff": "don_viento"}),
   S("s_cartas_isolde", "Cartas a un Esposo", "leer", 7, "pagina", "La reina escribió una carta cada invierno. Encuentra siete.", {"codex": "h_isolde", "item": "legendaria"}, persist=True),
   S("s_grieta", "La Grieta Azul", "romper", 1, "muro_hielo", "En el Glaciar Madre el hielo es demasiado transparente.", {"chest": "secreto"}),
   S("s_ofrenda_hielo", "Calor para el Invierno", "ofrenda", 1, "altar_hielo", "El altar de la Atalaya Rota pide 10 de Piel de Yeti.", {"chest": "secreto", "buff": "don_piedra"}, cost={"piel_yeti": 10})],
  {"sky": ["#4a6a90", "#d8e8f4"], "fog": "#b8cfe0", "fogd": 0.013, "sun": "#e8f2ff", "sune": 1.1, "amb": "#8fb0d0", "ground": ["#dfe8f0", "#c4d2e0", "#9fb4c8"], "path": "#aebccb", "liquid": "#6fb0e0", "weather": "nieve", "part": "nieve"},
  ["gelido", "blindado", "colosal", "guardian"], ["emboscada", "rescate", "tormenta"], music="congelado")

R("muertos", "Ciudad de los Muertos", 60, 74,
  "La capital sigue funcionando. Solo que nadie respira en ella.",
  "Valdrak prohibió morir por decreto. Desde entonces los muertos acuden puntuales a trabajar.",
  {"m_esqueleto": 10, "m_esq_arquero": 7, "m_nigro_menor": 4, "m_espectro": 6, "m_gargola": 4, "m_carronero": 7, "m_abominacion": 3}, "b_valdrak", "w_segador",
  [D("d_osario", "Osario Real", 65, "b_osario", {"m_esqueleto": 10, "m_carronero": 7, "m_esq_arquero": 6}, "cripta", 8, "Un millón de vecinos. Bien apilados.", gim="reanimar"),
   D("d_catedral", "Catedral Invertida", 69, "b_malachar", {"m_nigro_menor": 6, "m_espectro": 8, "m_gargola": 5, "m_esqueleto": 6}, "catedral", 8, "El campanario señala hacia abajo. Las campanas suenan hacia dentro.", gim="rituales"),
   D("d_mansion", "Mansión Medianoche", 73, "b_viuda", {"m_espectro": 9, "m_abominacion": 3, "m_gargola": 5, "m_nigro_menor": 5}, "mansion", 8, "Doce habitaciones. Doce retratos. Once ojos cerrados.", gim="oscuridad")],
  {"id": "a_muertos", "name": "Plaza de las Ejecuciones", "lvl": 67, "theme": "muertos"},
  [N("n_aldous", "Aldous el Último Vivo", "misiones", "anciano", "Llevo treinta años sin hablar con nadie que parpadee."),
   N("n_greta", "Greta Clavos", "herrera", "herrera", "Antes hacía ataúdes. El mercado se saturó."),
   N("n_sepult", "El Sepulturero", "mercader", "mercader", "Artículos de segunda vida.")],
  ["Barrio de las Velas", "Plaza del Decreto", "Mercado Mudo", "Puente de las Ánimas", "Cementerio Sin Nombres", "Torre del Reloj", "Jardín Marchito", "Palacio del Liche"],
  [S("s_lapidas", "Siete Lápidas sin Nombre", "leer", 7, "lapida", "Siete lápidas tachadas. Alguien quiso que nadie las leyera.", {"boss": "x_olvidado"}, persist=True),
   S("s_reloj", "La Hora Exacta", "encender", 4, "campana", "Las cuatro campanas de la Torre deben sonar en la misma visita.", {"chest": "secreto", "buff": "don_saber"}),
   S("s_decretos", "Decretos de Valdrak", "leer", 6, "pagina", "El rey legisló hasta después de muerto.", {"codex": "h_valdrak", "item": "legendaria"}, persist=True),
   S("s_cripta", "La Cripta de Nadie", "romper", 1, "muro_piedra", "En el Jardín Marchito, una estatua mira a un muro.", {"chest": "secreto"})],
  {"sky": ["#1a2230", "#4a4a68"], "fog": "#3a4256", "fogd": 0.017, "sun": "#b8c8ff", "sune": 0.8, "amb": "#66709a", "ground": ["#4a4a52", "#3c3c46", "#5a5660"], "path": "#6a6672", "liquid": "#2a5a50", "weather": "niebla", "part": "animas"},
  ["maldito", "vampirico", "invocador", "fugaz"], ["emboscada", "ritual", "asedio"], music="muertos")

R("dragon", "Fortaleza del Dragón", 72, 88,
  "Murallas negras sobre ríos de magma. Arriba, algo muy viejo ronca.",
  "La orden Carmesí juró vigilar al dragón hasta el fin de los tiempos. El dragón los convenció de cambiar de bando.",
  {"m_draconiano": 9, "m_draconiano_l": 6, "m_cria": 5, "m_sacerdote_dragon": 4, "m_salamandra": 6, "m_guardian_magma": 3, "m_caballero_carmesi": 4}, "b_dragon_infernal", "w_vulkanor",
  [D("d_nidal", "Nidal de Ceniza", 77, "b_vyrmathra", {"m_cria": 8, "m_salamandra": 8, "m_draconiano": 6}, "volcan", 8, "Calor de hogar. Demasiado hogar.", gim="huevos"),
   D("d_forja_draconica", "Forja Dracónica", 82, "b_thuzgar", {"m_draconiano": 8, "m_guardian_magma": 5, "m_sacerdote_dragon": 4, "m_draconiano_l": 6}, "forja", 9, "Aquí se forjaron las cadenas de los dragones.", gim="valvulas"),
   D("d_salon_carmesi", "Salón Carmesí", 87, "b_caedmon", {"m_caballero_carmesi": 9, "m_draconiano_l": 6, "m_sacerdote_dragon": 4}, "castillo", 9, "La mesa está puesta para cien caballeros. Todos han llegado.", gim="duelos")],
  {"id": "a_dragon", "name": "Caldera del Campeón", "lvl": 80, "theme": "dragon"},
  [N("n_rowena", "Rowena Sincapa", "misiones", "guardia", "Fui Carmesí. Me arranqué la capa el día que nos hicieron arrodillarnos."),
   N("n_brokk", "Brokk Hijo del Fuego", "herrera", "herrero", "Con este calor, la fragua soy yo."),
   N("n_lira", "Lira la Osada", "mercader", "mercader", "Vendo escamas. Sí, las recojo yo. Sí, despierto.")],
  ["Puesto de Rowena", "Puente de Magma", "Patio de Armas", "Torre Partida", "Establos de Dragones", "Cantera de Obsidiana", "Murallas Negras", "La Cima"],
  [S("s_fragua_primera", "La Fragua Primera", "ofrenda", 1, "fragua_primera", "Solo un arma Ancestral abre la puerta del Primer Herrero.", {"boss": "x_vharn"}, need="ancestral"),
   S("s_estandartes", "Capas Carmesí", "encender", 5, "estandarte", "Cinco caballeros se negaron a arrodillarse. Alza sus estandartes.", {"chest": "secreto", "buff": "don_fuerza"}),
   S("s_votos", "Votos de la Orden", "leer", 7, "pagina", "Los juramentos de la Orden, tachados uno a uno.", {"codex": "h_carmesi", "item": "legendaria"}, persist=True),
   S("s_tubo", "El Conducto", "romper", 1, "muro_obsidiana", "Una pared de la Cantera quema menos que las otras.", {"chest": "secreto"})],
  {"sky": ["#2a1414", "#c0502a"], "fog": "#6a3024", "fogd": 0.014, "sun": "#ff9a5a", "sune": 1.1, "amb": "#9a5a48", "ground": ["#3a2c2a", "#4a3430", "#2a2222"], "path": "#6a4a3c", "liquid": "#ff5a1a", "weather": "ceniza", "part": "ascuas"},
  ["igneo", "berserker", "colosal", "explosivo"], ["emboscada", "asedio", "derrumbe"], music="dragon")

R("eclipse", "Reino del Eclipse", 86, 100,
  "Donde el cielo se rompió. El suelo flota y las estrellas se pueden tocar.",
  "Aquí estaba la primera Forja del mundo. Aquí nació la Corona Negra. Aquí te hicieron a ti.",
  {"m_acolito": 8, "m_sombra": 10, "m_angel_caido": 5, "m_centinela": 3, "m_hoja_vacio": 6, "m_ojo": 5, "m_heraldo_menor": 3}, "b_nyxar", "w_devorador",
  [D("d_biblioteca", "Biblioteca del Vacío", 91, "b_bibliotecario", {"m_acolito": 9, "m_ojo": 7, "m_sombra": 7}, "biblioteca", 9, "Contiene todos los libros que nadie llegó a escribir.", gim="oscuridad"),
   D("d_cielo_roto", "Cielo Roto", 95, "b_serafel", {"m_angel_caido": 8, "m_centinela": 4, "m_hoja_vacio": 6}, "cielo", 9, "Las escaleras bajan hacia arriba. No lo pienses mucho.", gim="duelos"),
   D("d_observatorio", "Observatorio de la Corona", 99, "b_heraldos", {"m_heraldo_menor": 4, "m_acolito": 8, "m_hoja_vacio": 7, "m_ojo": 5}, "observatorio", 10, "Aquí calcularon la hora exacta del fin del mundo. Acertaron.", gim="alineacion")],
  {"id": "a_eclipse", "name": "El Umbral", "lvl": 92, "theme": "eclipse"},
  [N("n_eco", "El Eco de Vharn", "misiones", "espectro_amigo", "Te hice con prisas. Has salido mejor de lo que esperaba."),
   N("n_ascua", "Ascua", "herrera", "herrera", "Fui una chispa de la Primera Forja. Ahora fumo y arreglo espadas."),
   N("n_vacio", "Nadie", "mercader", "mercader", "Compro recuerdos. Vendo olvidos.")],
  ["Último Rescoldo", "Escalera Rota", "Jardín de Meteoros", "Lago de Tinta", "Campo de Coronas", "Puerta de Obsidiana", "Espejo Negro", "Trono del Eclipse"],
  [S("s_espejo", "El Espejo Negro", "espejo", 1, "espejo_negro", "Entra solo. O casi.", {"boss": "x_reflejo"}),
   S("s_perlas", "Perlas de Bailey", "tocar", 7, "perla", "Siete perlas de luz flotan donde el sol se escapa.", {"chest": "secreto", "buff": "don_fortuna"}),
   S("s_memorias", "Memorias de la Forja", "leer", 7, "tablilla", "Vharn escribió instrucciones. Para ti.", {"codex": "h_vharn", "item": "legendaria"}, persist=True),
   S("s_falla", "La Falla", "romper", 1, "muro_vacio", "En el Lago de Tinta hay un reflejo sin dueño.", {"chest": "secreto"})],
  {"sky": ["#0a0814", "#5a2a7a"], "fog": "#2a1c40", "fogd": 0.012, "sun": "#ffb84a", "sune": 0.95, "amb": "#7a68b0", "ground": ["#2c2638", "#3a3048", "#1e1a2a"], "path": "#54486a", "liquid": "#5a2aa0", "weather": "vacio", "part": "estrellas"},
  ["fugaz", "maldito", "tormentoso", "reflectante", "colosal"], ["emboscada", "ritual", "asedio"], music="eclipse")

# --------------------------------------------------------------------------- dificultades
DIFICULTADES = [
    {"id": 0, "name": "Normal", "hp": 1.0, "dmg": 1.0, "spd": 0.9, "lvl": 0, "xp": 1.0, "loot": 1.0, "mf": 0, "elite": 0, "extra": 0, "color": "#b8b8b8", "req": {}, "desc": "Para conocer a los enemigos y sus patrones."},
    {"id": 1, "name": "Difícil", "hp": 1.35, "dmg": 1.3, "spd": 1.08, "lvl": 3, "xp": 1.3, "loot": 1.25, "mf": 25, "elite": 1, "extra": 1, "color": "#4fc84f", "req": {"clear": 0}, "desc": "Los jefes encadenan más ataques y aparecen élites con un modificador."},
    {"id": 2, "name": "Pesadilla", "hp": 1.7, "dmg": 1.6, "spd": 1.16, "lvl": 6, "xp": 1.7, "loot": 1.6, "mf": 60, "elite": 2, "extra": 2, "color": "#3f8cff", "req": {"clear": 1}, "desc": "Nuevos patrones de jefe, avisos más cortos y élites con dos modificadores."},
    {"id": 3, "name": "Infernal", "hp": 2.1, "dmg": 2.0, "spd": 1.25, "lvl": 10, "xp": 2.2, "loot": 2.1, "mf": 110, "elite": 2, "extra": 3, "color": "#ff9a1f", "req": {"clear": 2, "lvl": 60}, "desc": "Menos margen de error: las mecánicas falladas son letales. Conjuntos infernales."},
    {"id": 4, "name": "Apocalipsis", "hp": 2.6, "dmg": 2.5, "spd": 1.35, "lvl": 15, "xp": 3.0, "loot": 2.8, "mf": 180, "elite": 3, "extra": 4, "color": "#ff3b4e", "req": {"clear": 3, "lvl": 85}, "desc": "Todos los patrones, afijos del Eclipse semanales y la única fuente estable de Almas Ancestrales."},
]

# Afijos semanales del Eclipse (Infernal y Apocalipsis)
AFIJOS_ECLIPSE = [
    {"id": "ax_sangre", "name": "Marea de Sangre", "desc": "Los enemigos dejan charcos que los curan al morir.", "color": "#d23b3b"},
    {"id": "ax_tormenta", "name": "Tormenta Errante", "desc": "Cada 12 s un rayo busca a un héroe.", "color": "#7ab8ff"},
    {"id": "ax_cadena", "name": "Vínculo Forjado", "desc": "Los élites comparten el 40% del daño recibido.", "color": "#ffb347"},
    {"id": "ax_vacio", "name": "Hambre del Vacío", "desc": "Fuera de combate pierdes un 1% de vida por segundo.", "color": "#9b5cff"},
    {"id": "ax_furia", "name": "Agonía", "desc": "Los enemigos por debajo del 30% de vida se enfurecen.", "color": "#ff3b1f"},
    {"id": "ax_ecos", "name": "Ecos", "desc": "Al morir, los élites dejan un eco que explota.", "color": "#8c7bff"},
    {"id": "ax_escarcha", "name": "Aliento Helado", "desc": "Quedarse quieto acumula Frío.", "color": "#8fd8ff"},
    {"id": "ax_oscuro", "name": "Eclipse Total", "desc": "Los avisos del suelo aparecen un 20% más tarde.", "color": "#59508a"},
]

# Sucesos dinámicos durante la exploración
SUCESOS = {
    "emboscada": {"name": "Emboscada", "txt": "¡Es una trampa! Sobrevivid a la emboscada.", "kind": "waves", "n": 3},
    "caravana": {"name": "Caravana en Apuros", "txt": "Defended la caravana hasta que repare la rueda.", "kind": "defend", "t": 60, "u": "caravana"},
    "ritual": {"name": "Ritual en Curso", "txt": "Interrumpid el ritual antes de que se complete.", "kind": "ritual", "t": 75, "n": 3},
    "rescate": {"name": "Prisioneros", "txt": "Liberad a los prisioneros de sus jaulas.", "kind": "rescue", "n": 4},
    "derrumbe": {"name": "Derrumbe", "txt": "¡Salid de la zona antes del derrumbe y recoged el botín!", "kind": "gold", "t": 30},
    "tormenta": {"name": "Ojo de la Tormenta", "txt": "Resistid dentro del ojo de la tormenta.", "kind": "hold", "t": 45},
    "asedio": {"name": "Asedio", "txt": "Romped los cristales que alimentan el asedio.", "kind": "destroy", "n": 3, "u": "m_cristal"},
}
