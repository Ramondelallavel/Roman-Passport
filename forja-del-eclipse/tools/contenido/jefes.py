"""Jefes de región y de mazmorra. Los mundiales, de gremio, de evento y secretos están en jefes2.py.

Cada jefe tiene fases por porcentaje de vida; cada fase habilita una lista de ataques.
`dmin` (0 Normal … 4 Apocalipsis) añade pasos y ataques nuevos en dificultades altas.
"""
from dsl import *
from clases import al
from enemigos import A

JEFES = []


def F(hp, name, atks, say=None, enter=None, **kw):
    d = {"hp": hp, "name": name, "atk": atks.split()}
    if say:
        d["say"] = say
    if enter:
        d["enter"] = enter
    d.update(kw)
    return d


def J(id, name, title, kind, reg, model, scale, r, hp, atk, ms, phases, attacks, guia, lore, **kw):
    d = {"id": id, "name": name, "title": title, "kind": kind, "reg": reg, "model": model, "scale": scale, "r": r, "hp": hp, "atk": atk, "ms": ms,
         "phases": phases, "attacks": attacks, "guide": guia, "lore": lore}
    d.update(kw)
    JEFES.append(d)


mec = mecanica

# ############################################################################### BOSQUE
J("b_tejedora", "La Madre Tejedora", "Reina del Dosel", "mazmorra", "bosque", "j_tejedora", 1.0, 2.0, 0.85, 1.0, 3.2, [
    F(1.0, "La Tela", "mor red saco esc", say="Qué bien os vais a conservar…"),
    F(0.55, "El Nido", "mor red saco esc nido hilo", say="¡Mis hijas! ¡La cena camina!", enter=[invoca("m_huevo", 5, 60)]),
    F(0.2, "Hambre", "mor red salto nido hilo", enter=[buff("frenesi", 9999, n=4)])], [
    A("tej_mor", "Quelíceros", [arco(4.2, 90, 1.2, st=st("veneno", 6))], cast=0.55, cd=1.8, rng=4.0, anim="bite", k="mor"),
    A("tej_red", "Lluvia de Seda", [circulo(2.2, 0.5, o="target", rep=4, every=0.35, jit=4, at=0.8, st=st("enraizado", 1.5))], cast=0.5, cd=8, rng=14, w=9, anim="cast_aoe", k="red"),
    A("tej_esc", "Escupitajo Ácido", [proy(0.9, n=3, ang=40, spd=12, rng=15, el="nat", ex=[zona(1.8, 5, 0.35, el="nat")])], cast=0.7, cd=6, rng=14, min=4, w=10, anim="breath", k="esc"),
    A("tej_saco", "Capullo", [mec("prison", n=1, t=8, hp=6, c=2.5, txt="¡Romped el capullo!")], cast=0.8, cd=22, rng=16, w=30, anim="cast_a", k="saco"),
    A("tej_nido", "Eclosión", [invoca("m_cria_arana", 4, 40, max=10)], cast=1.0, cd=16, rng=20, w=14, anim="shout", tele=False, k="nido"),
    A("tej_hilo", "Hilo Maestro", [mec("tether", d=9, t=6, c=0.5, txt="¡Separaos para cortar el hilo!")], cast=0.7, cd=20, rng=20, w=16, anim="channel", k="hilo"),
    A("tej_salto", "Caída desde el Dosel", [salto(14, 1.4, hide=True), circulo(4.2, 2.4, at=1.4, kb=2, st=st("aturdido", 1.0)), anillo(4.2, 7.5, 1.4, at=1.9, dmin=2)], cast=0.6, cd=9, rng=14, w=16, anim="leap", aim="point", k="salto")],
  "Débil al fuego. Destruye los huevos antes de que eclosionen y rompe los capullos de tus aliados. Cuando os una con el Hilo Maestro, corred en direcciones opuestas.",
  "El bosque entero es su telar, y cada caminante perdido, un nudo más en el dibujo.", weak=["fue"], res={"nat": 50}, music="jefe_bosque", mat="bosque")

J("b_verdugo", "El Verdugo Sin Rostro", "Última Voz del Cadalso", "mazmorra", "bosque", "j_verdugo", 1.0, 1.3, 0.9, 1.1, 3.6, [
    F(1.0, "Lectura de Cargos", "taj des lanza", say="Se os acusa de seguir vivos."),
    F(0.6, "Sentencia", "taj des lanza sent grito", say="El acusado queda condenado."),
    F(0.25, "Ejecución", "taj des giro sent grito", enter=[buff("enfurecido", 9999), dice("¡Que ruede!")])], [
    A("ver_taj", "Tajo de Oficio", [arco(4.0, 110, 1.3)], cast=0.65, cd=2.0, rng=3.6, anim="2h_a", k="taj"),
    A("ver_des", "Descabezar", [linea(7, 1.8, 2.4, st=st("sangrado", 6, n=2)), linea(7, 1.8, 1.6, ang=45, at=0.5, dmin=1), linea(7, 1.8, 1.6, ang=-45, at=0.5, dmin=1)], cast=1.1, cd=6, rng=6.5, w=12, anim="2h_slam", k="des"),
    A("ver_lanza", "Hacha Arrojada", [proy(1.5, spd=14, rng=16, w=1.0, ret=True)], cast=0.8, cd=8, rng=15, min=5, w=12, anim="throw", k="lanza"),
    A("ver_sent", "Marca del Condenado", [mec("chase", dur=8, r=2.2, spd=3.4, c=0.5, txt="¡La sentencia te persigue! Corre")], cast=0.7, cd=18, rng=20, w=18, anim="point", k="sent"),
    A("ver_grito", "Cadenas del Cadalso", [mec("runes", n=2, t=7, r=1.8, c=3.0, txt="¡Pisad las trampillas!")], cast=0.9, cd=26, rng=20, w=22, anim="shout", k="grito"),
    A("ver_giro", "Giro del Reo", [circulo(4.6, 0.8, rep=6, every=0.35, kb=0.6)], cast=0.9, cd=9, rng=5, w=12, anim="spin", mv=1.1, ch=2.1, k="giro")],
  "Sus golpes son lentos y muy anunciados: esquiva hacia los lados. Cada trampilla del cadalso necesita a alguien encima; si juegas solo, solo se abrirá una.",
  "Nadie recuerda su cara porque nadie se atrevió a mirarla. Él tampoco.", weak=["luz"], res={"som": 30}, brk=1.1, music="jefe_bosque", mat="bosque")

J("b_colmillo", "Colmillo Negro", "Alfa de la Luna de Cobre", "mazmorra", "bosque", "j_lobo_alfa", 1.0, 1.7, 0.8, 1.05, 5.6, [
    F(1.0, "Acecho", "mor zar salto", say="…"),
    F(0.65, "La Manada", "mor zar salto aull niebla", enter=[invoca("m_lobo", 3, 60)]),
    F(0.3, "Luna Llena", "mor zar salto aull caza", enter=[buff("frenesi", 9999, n=5)])], [
    A("col_mor", "Mandíbula de Acero", [arco(3.2, 80, 1.3, st=st("sangrado", 6))], cast=0.42, cd=1.5, rng=3.0, anim="bite", k="mor"),
    A("col_zar", "Doble Zarpa", [arco(3.6, 130, 0.9), arco(3.6, 130, 0.9, at=0.3)], cast=0.5, cd=3.0, rng=3.2, anim="flurry", k="zar"),
    A("col_salto", "Salto Predador", [embestida(12, 24, 1.8, 2.0, kb=1.5), embestida(12, 24, 1.6, 2.0, at=0.9, re=True, dmin=1)], cast=0.7, cd=6, rng=13, min=4, w=16, anim="charge", k="salto"),
    A("col_aull", "Aullido de Caza", [invoca("m_lobo", 2, 40, max=5), circulo(8, 0.6, st=st("miedo", 1.2))], cast=1.2, cd=20, rng=20, w=16, anim="shout", k="aull"),
    A("col_niebla", "Entre la Niebla", [parpadeo(12, tgt="behind"), arco(4, 140, 2.0, at=0.55)], cast=0.6, cd=10, rng=16, w=12, anim="vanish", k="niebla"),
    A("col_caza", "Cacería Salvaje", [mec("multidash", n=5, len=16, w=2.0, c=1.5, every=0.6)], cast=0.8, cd=16, rng=20, w=18, anim="charge", k="caza")],
  "Rápido y nunca viene solo. Elimina primero a la manada y guarda la esquiva para la Cacería Salvaje: las líneas indican el orden exacto de las cargas.",
  "La luna lo hizo grande. El hambre lo hizo sabio.", weak=["fue"], brk=0.8, music="jefe_bosque", mat="bosque")

J("b_morvath", "Morvath, el Ent Ahorcado", "Guardián del Bosque de los Condenados", "region", "bosque", "j_morvath", 1.0, 2.8, 1.25, 1.1, 2.0, [
    F(1.0, "Corteza", "bar raiz sem ahor", say="Cada rama… un nombre… Cada nombre… el mío…"),
    F(0.66, "Savia Negra", "bar raiz sem ahor pilar cosecha", say="¡COLGAD… CONMIGO!", enter=[invoca("m_condenado", 4, 60)]),
    F(0.33, "Raíz Podrida", "bar raiz ahor pilar cosecha bosque", enter=[mec("arena", r=13, dur=9999, c=0.4, txt="El bosque se cierra"), buff("enfurecido", 9999)])], [
    A("mor_bar", "Barrido del Verdugo", [arco(6.0, 150, 1.4, kb=2.2)], cast=0.85, cd=2.6, rng=5.4, anim="2h_a", k="bar"),
    A("mor_raiz", "Erupción de Raíces", [linea(16, 1.8, 1.7, el="nat", n=3, ang=35, st=st("enraizado", 1.2)), linea(16, 1.8, 1.7, el="nat", n=3, ang=35, at=0.8, off=0.1, rot=17, dmin=2)], cast=1.0, cd=7, rng=15, w=12, anim="slam", k="raiz"),
    A("mor_sem", "Semillas de Ahorcado", [circulo(2.0, 1.4, o="random", rep=8, every=0.2, jit=9, el="nat", at=1.0)], cast=0.6, cd=9, rng=18, w=10, anim="shout", k="sem"),
    A("mor_ahor", "La Soga", [mec("prison", n=1, t=9, hp=8, c=3.0, sty="soga", txt="¡Cortad la soga!")], cast=1.0, cd=24, rng=18, w=28, anim="throw", k="ahor"),
    A("mor_pilar", "Árboles del Pacto", [mec("pillars", n=3, hp=10, heal=1.2, u="m_totem_cieno", txt="Los árboles lo sanan: ¡derribadlos!")], cast=1.2, cd=40, rng=25, w=30, anim="channel", k="pilar"),
    A("mor_cosecha", "Cosecha de Hojas", [mec("bullets", pat="spiral", n=4, dur=5, spd=7, rate=6, c=0.7, el="nat")], cast=0.8, cd=16, rng=25, w=14, anim="spin", k="cosecha"),
    A("mor_bosque", "El Bosque Recuerda", [mec("safe", n=2, r=2.8, t=4.0, c=4.0, el="nat", txt="¡A la luz de los claros!")], cast=0.6, cd=30, rng=25, w=30, anim="ascend", k="bosque")],
  "El fuego lo devora. Cuando invoque los Árboles del Pacto, córtalos de inmediato o se curará. En la última fase solo los claros iluminados te salvan de «El Bosque Recuerda».",
  "De sus ramas colgaron a trescientos inocentes. Él contó cada uno. Cuando murió el último, abrió los ojos.", weak=["fue"], res={"nat": 70, "fis": 10}, brk=1.4, big=True, music="jefe_region", mat="bosque")

# ############################################################################### MONTAÑAS
J("b_kragh", "Kragh, Devorador de Vetas", "El Hambre Bajo la Montaña", "mazmorra", "montanas", "j_kragh", 1.0, 2.4, 1.0, 1.1, 3.0, [
    F(1.0, "Excavar", "mor tierra piedras", say="*la roca cruje*"),
    F(0.6, "Digestión", "mor tierra piedras vomito iman"),
    F(0.25, "Derrumbe", "mor tierra vomito iman derrumbe", enter=[buff("frenesi", 9999, n=3)])], [
    A("kra_mor", "Mandíbulas de Mena", [arco(4.6, 90, 1.4, st=st("armadura_rota", 6))], cast=0.6, cd=2.0, rng=4.2, anim="bite", k="mor"),
    A("kra_tierra", "Emerger", [salto(16, 1.8, hide=True), circulo(4.0, 2.4, at=1.8, kb=2.5), cruz(9, 1.6, 1.4, at=2.4, n=4, dmin=1)], cast=0.6, cd=8, rng=18, w=16, anim="burrow", aim="point", k="tierra"),
    A("kra_piedras", "Lluvia de Escombros", [circulo(2.2, 1.4, o="random", rep=7, every=0.25, jit=8, at=1.0)], cast=0.6, cd=9, rng=20, w=10, anim="shout", k="piedras"),
    A("kra_vomito", "Mena Fundida", [arco(8, 60, 1.6, el="fue"), zona(2.2, 6, 0.4, el="fue", off=3), zona(2.6, 6, 0.4, el="fue", off=6)], cast=1.0, cd=10, rng=7, w=12, anim="breath", k="vomito"),
    A("kra_iman", "Hambre Magnética", [mec("drag", dur=3.0, pull=5, r=12, c=2.8, rf=5.0, txt="¡Huye del centro!")], cast=0.7, cd=20, rng=20, w=18, anim="channel", k="iman"),
    A("kra_derrumbe", "Derrumbe", [mec("hide", n=3, t=4.5, c=4.2, txt="¡Tras las rocas!")], cast=0.6, cd=28, rng=25, w=26, anim="slam", k="derrumbe")],
  "Débil al rayo. Cuando desaparezca bajo tierra, no dejes de moverte. En el Derrumbe colócate detrás de una roca grande, con ella entre Kragh y tú.",
  "Se comió la veta madre. Luego a los mineros. Luego la luz.", weak=["ray"], res={"nat": 50, "fis": 15}, brk=1.3, big=True, music="jefe_montanas", mat="montanas")

J("b_ignarok", "Ignarok, el Crisol Viviente", "La Fragua que Aprendió a Odiar", "mazmorra", "montanas", "j_ignarok", 1.0, 2.0, 1.05, 1.1, 2.4, [
    F(1.0, "Encendido", "pun gota chorro", say="MÁS… CARBÓN…"),
    F(0.6, "Al Rojo", "pun gota chorro colada temple", enter=[buff("fortaleza", 10)]),
    F(0.25, "Fusión", "pun chorro colada temple vapor", enter=[buff("enfurecido", 9999)])], [
    A("ign_pun", "Martillo Pilón", [circulo(3.4, 1.5, off=3.0, el="fue"), anillo(3.4, 6.4, 1.1, off=3.0, at=0.5, el="fue", dmin=1)], cast=0.8, cd=2.6, rng=5, anim="2h_slam", k="pun"),
    A("ign_gota", "Gotas de Metal", [proy(1.0, n=5, ang=70, spd=11, rng=15, el="fue", ex=[zona(1.5, 6, 0.35, el="fue")])], cast=0.7, cd=6, rng=14, w=11, anim="throw", k="gota"),
    A("ign_chorro", "Chorro de Colada", [rayo(13, 1.6, 2.4, 0.5, tick=0.2, el="fue", turn=40)], cast=1.0, cd=10, rng=12, w=12, anim="breath", k="chorro"),
    A("ign_colada", "Suelo Fundido", [mec("floor", pat="sectors", n=6, rep=3, every=1.6, r=16, c=2.0, el="fue", txt="¡Busca el suelo frío!")], cast=0.8, cd=20, rng=25, w=18, anim="slam", k="colada"),
    A("ign_temple", "Temple", [mec("interrupt", t=5, brk=1.0, heal=8, c=3.0, txt="¡Romped su coraza antes de que se temple!")], cast=0.4, cd=28, rng=25, w=24, anim="channel", k="temple"),
    A("ign_vapor", "Válvulas de Vapor", [mec("rotate", n=3, spd=38, len=14, w=1.3, c=0.8, dur=6, el="fue")], cast=1.0, cd=22, rng=25, w=18, anim="spin", k="vapor")],
  "Resiste casi por completo el fuego; el hielo lo agrieta. Guarda habilidades de Quiebre para interrumpir el Temple o recuperará vida.",
  "La forjaron para no apagarse nunca. Nadie pensó en qué comería.", weak=["hie"], res={"fue": 85, "nat": 40}, brk=1.6, big=True, music="jefe_montanas", mat="montanas")

J("b_gemelos", "Los Gemelos de Hierro", "Brann y Orla", "mazmorra", "montanas", "j_gemelo", 1.0, 1.4, 0.62, 1.0, 3.8, [
    F(1.0, "Compás", "mar carga onda", say="—¿Izquierda? —Derecha."),
    F(0.5, "Contratiempo", "mar carga onda dueto eslabon", say="—¡Más rápido! —¡Más fuerte!", enter=[buff("frenesi", 9999, n=3)])], [
    A("gem_mar", "Martillazo", [arco(3.8, 100, 1.2, kb=1.0)], cast=0.6, cd=1.9, rng=3.4, anim="1h_slam", k="mar"),
    A("gem_carga", "Carga Cruzada", [embestida(13, 20, 1.7, 1.8, kb=2.0)], cast=0.8, cd=8, rng=13, min=4, w=13, anim="shield_charge", k="carga"),
    A("gem_onda", "Onda de Yunque", [anillo(0.5, 3.0, 1.2), anillo(3.0, 6.0, 1.2, at=0.45), anillo(6.0, 9.0, 1.2, at=0.9)], cast=0.9, cd=9, rng=7, w=11, anim="slam", k="onda"),
    A("gem_dueto", "Dueto de Forja", [mec("stack", t=4, r=3.0, c=4.5, txt="¡Reuníos para repartir el golpe!")], cast=0.6, cd=20, rng=25, w=20, anim="leap", k="dueto"),
    A("gem_eslabon", "Último Eslabón", [mec("link", dur=8, red=60, d=9, txt="¡Separa a los gemelos: unidos son casi inmunes!")], cast=0.8, cd=24, rng=25, w=20, anim="shout", k="eslabon")],
  "Son dos y comparten destino: cuando uno cae, el otro revive a su hermano si tardáis más de 12 segundos en derribarlo. Mantened alejados a los gemelos cuando se encadenen.",
  "Un solo corazón, dos martillos. Discuten hasta el orden de los funerales.", weak=["ray"], brk=1.2, twin={"u": "b_gemelos", "name": ["Brann", "Orla"], "revive": 12}, music="jefe_montanas", mat="montanas")

J("b_gorrak", "Gorrak Puño-de-Yunque", "Rey Bajo la Montaña", "region", "montanas", "j_gorrak", 1.0, 2.2, 1.3, 1.15, 3.0, [
    F(1.0, "El Rey Trabaja", "gol yunque carga lava", say="¿Otro que quiere mi corona? ¡Haced cola!"),
    F(0.66, "El Rey se Enfada", "gol yunque carga lava grito columnas", say="¡ESTA MONTAÑA ES MÍA!", enter=[invoca("m_saqueador", 4, 60)]),
    F(0.33, "El Rey Arde", "gol yunque lava columnas forja cadena", enter=[buff("enfurecido", 9999), dice("¡FORJARÉ VUESTROS HUESOS!")])], [
    A("gor_gol", "Uno-Dos", [arco(4.4, 100, 1.1), circulo(3.0, 1.5, off=2.5, at=0.65, st=st("ralentizado", 1.0))], cast=0.7, cd=2.8, rng=3.9, anim="1h_c", k="gol"),
    A("gor_yunque", "Yunque a Domicilio", [circulo(3.0, 2.0, o="target", at=1.25, kb=2.0), circulo(3.0, 1.9, o="target", at=2.05, kb=2.0, dmin=1), circulo(3.0, 1.9, o="target", at=2.85, kb=2.0, dmin=3)], cast=0.5, cd=8, rng=18, w=13, anim="throw", k="yunque"),
    A("gor_carga", "Embestida Real", [embestida(16, 18, 2.0, 2.6, kb=3.0, st=st("derribado", 1.0))], cast=1.0, cd=10, rng=16, min=5, w=12, anim="charge", k="carga"),
    A("gor_lava", "Grieta de Lava", [linea(18, 2.0, 1.8, el="fue", n=4, ang=90, full=True), zona(2.0, 6, 0.45, el="fue", off=4)], cast=1.0, cd=11, rng=16, w=11, anim="slam", k="lava"),
    A("gor_grito", "¡A Mí la Guardia!", [invoca("m_ballestero", 2, 50, max=4), invoca("m_trasgo", 3, 50, max=6)], cast=1.0, cd=26, rng=25, w=16, anim="shout", tele=False, k="grito"),
    A("gor_columnas", "Columnas del Reino", [mec("pillars", n=2, hp=12, red=70, u="m_golem_mena", txt="Las columnas protegen al rey: ¡destruidlas!")], cast=1.0, cd=45, rng=25, w=28, anim="buff", k="columnas"),
    A("gor_forja", "Obra Maestra", [mec("runes", n=3, t=8, r=2.0, c=3.6, txt="¡Cubrid los fuelles!")], cast=0.8, cd=30, rng=25, w=24, anim="channel", k="forja"),
    A("gor_cadena", "Cadena del Esclavo", [mec("tether", d=10, t=7, c=0.6, txt="¡Tensad la cadena hasta romperla!")], cast=0.7, cd=22, rng=25, w=16, anim="throw", k="cadena")],
  "Su yunque cae donde estabas, no donde estás: muévete siempre. En la segunda fase protege su cuerpo con columnas; hasta que caigan, apenas recibirá daño.",
  "Mató al rey bajo la montaña con la corona del rey bajo la montaña. Le pareció eficiente.", weak=["ray"], res={"fue": 40, "fis": 10}, brk=1.4, big=True, music="jefe_region", mat="montanas")

# ############################################################################### DESIERTO
J("b_akhem", "Akhem-Ra, Faraón de Ceniza", "El que Pesa los Corazones", "mazmorra", "desierto", "j_akhem", 1.0, 1.5, 1.0, 1.15, 3.0, [
    F(1.0, "La Balanza", "cet orbe arena", say="Colocad el corazón sobre el platillo."),
    F(0.6, "El Séquito", "cet orbe arena momias balanza", say="Pesa. Demasiado.", enter=[invoca("m_momia", 2, 60)]),
    F(0.25, "El Juicio", "cet orbe balanza sol tormenta", enter=[buff("enfurecido", 9999)])], [
    A("akh_cet", "Cetro y Flagelo", [arco(4.2, 120, 1.0, el="fue"), linea(7, 1.6, 1.5, at=0.5, el="fue")], cast=0.6, cd=2.4, rng=3.8, anim="1h_b", k="cet"),
    A("akh_orbe", "Escarabeos Solares", [proy(0.8, n=6, ang=360, spd=7, rng=18, el="fue", home=1.2)], cast=0.8, cd=8, rng=18, w=11, anim="cast_aoe", k="orbe"),
    A("akh_arena", "Reloj de Arena", [mec("chase", dur=9, r=2.6, spd=3.0, c=0.5, n=2, txt="¡El remolino te sigue!")], cast=0.7, cd=16, rng=20, w=13, anim="cast_a", k="arena"),
    A("akh_momias", "Procesión Funeraria", [invoca("m_momia", 2, 50, max=3), invoca("m_escorpion", 2, 50, max=4)], cast=1.2, cd=28, rng=25, w=14, anim="summon", tele=False, k="momias"),
    A("akh_balanza", "Pesar el Corazón", [mec("polarity", t=6, r=3.2, c=3.6, txt="¡Al platillo de tu color!")], cast=0.8, cd=24, rng=25, w=24, anim="channel", k="balanza"),
    A("akh_sol", "Ojo del Sol Negro", [mec("safe", n=2, r=2.6, t=4.0, c=4.2, el="fue", txt="¡A la sombra de los obeliscos!")], cast=0.6, cd=30, rng=25, w=24, anim="ascend", k="sol"),
    A("akh_tormenta", "Simún", [mec("wall", n=3, gap=4.5, spd=6, c=2.2, every=2.2, el="fue")], cast=0.8, cd=22, rng=25, w=16, anim="cast_b", k="tormenta")],
  "Pesar el Corazón os marca con el Sol o la Luna: colócate en el círculo de tu mismo color antes de que baje la balanza.",
  "Ordenó construir la tumba más grande del mundo. Después ordenó llenarla.", weak=["hie"], res={"fue": 60, "som": 30}, brk=1.1, music="jefe_desierto", mat="desierto")

J("b_nahasha", "Nahasha, la Serpiente Abisal", "Hija de las Dunas", "mazmorra", "desierto", "j_nahasha", 1.0, 1.9, 0.95, 1.1, 4.0, [
    F(1.0, "Hipnosis", "mor cola ven", say="Quietosss…"),
    F(0.6, "Muda", "mor cola ven anillo mirada", enter=[cura(5), invoca("m_vibora", 3, 50)]),
    F(0.25, "Veneno Puro", "mor cola anillo mirada lluvia", enter=[buff("frenesi", 9999, n=5)])], [
    A("nah_mor", "Colmillos Gemelos", [linea(5, 1.4, 1.2, st=st("veneno", 6, n=2)), linea(5, 1.4, 1.2, at=0.35, st=st("veneno", 6, n=2))], cast=0.5, cd=2.2, rng=4.4, anim="bite", k="mor"),
    A("nah_cola", "Latigazo de Cola", [arco(6, 200, 1.4, kb=2.5)], cast=0.75, cd=6, rng=5, w=11, anim="spin", k="cola"),
    A("nah_ven", "Géiser Venenoso", [circulo(2.4, 1.3, o="target", rep=3, every=0.6, at=0.9, el="nat"), zona(2.2, 6, 0.35, el="nat", o="target", at=0.9)], cast=0.5, cd=8, rng=18, w=12, anim="breath", k="ven"),
    A("nah_anillo", "Constricción", [mec("prison", n=1, t=7, hp=8, c=3.2, sty="anillo", txt="¡Liberad a vuestro aliado!")], cast=0.9, cd=22, rng=18, w=20, anim="charge", k="anillo"),
    A("nah_mirada", "Mirada Petrificante", [mec("gaze", t=2.6, c=2.0, stun=2.5, txt="¡No la mires! Date la vuelta")], cast=0.4, cd=18, rng=25, w=18, anim="shout", k="mirada"),
    A("nah_lluvia", "Diluvio de Ponzoña", [mec("bullets", pat="rings", n=16, dur=6, spd=6, rate=1.1, c=0.8, el="nat")], cast=0.9, cd=18, rng=25, w=16, anim="ascend", k="lluvia")],
  "Durante la Mirada Petrificante gira a tu personaje para darle la espalda. El veneno se acumula sin límite: lleva pociones o un sanador.",
  "Las caravanas le dejan leche en las rocas. Prefiere las caravanas.", weak=["hie"], res={"nat": 70}, brk=0.95, big=True, music="jefe_desierto", mat="desierto")

J("b_zahir", "Zahir, Sumo Pirómano", "Boca del Sol Negro", "mazmorra", "desierto", "j_zahir", 1.0, 1.2, 0.85, 1.25, 3.4, [
    F(1.0, "Plegaria", "bola pil cadena", say="¡Arded y sed perdonados!"),
    F(0.6, "Comunión", "bola pil cadena fieles bomba", say="¡Fieles míos! ¡A la hoguera!", enter=[invoca("m_cultista", 3, 60)]),
    F(0.3, "Sol Negro", "bola pil bomba eclipse espiral", enter=[buff("imparable", 9999)])], [
    A("zah_bola", "Bola de Azufre", [proy(1.4, spd=13, rng=18, w=0.8, el="fue", ex=[circulo(2.6, 0.9, el="fue")])], cast=0.55, cd=1.9, rng=16, anim="cast_a", tele=False, k="bola"),
    A("zah_pil", "Pilares del Templo", [circulo(2.2, 1.8, o="target", el="fue", at=0.9), circulo(2.2, 1.6, o="target", el="fue", at=1.4), circulo(2.2, 1.6, o="target", el="fue", at=1.9), circulo(2.2, 1.6, o="random", rep=5, every=0.15, jit=8, el="fue", at=1.2, dmin=1)], cast=0.5, cd=7, rng=18, w=12, anim="cast_aoe", k="pil"),
    A("zah_cadena", "Paso de Humo", [parpadeo(12, tgt="away"), circulo(4, 1.6, o="origin", at=0.4, el="fue")], cast=0.3, cd=9, rng=5, w=20, anim="vanish", k="cadena"),
    A("zah_fieles", "Inmolación", [mec("orbs", n=4, spd=2.0, heal=4, el="fue", txt="¡Interceptad las llamas antes de que lleguen a él!")], cast=1.0, cd=26, rng=25, w=20, anim="channel", k="fieles"),
    A("zah_bomba", "Corazón en Llamas", [mec("spread", t=4, r=4.0, c=2.4, el="fue", txt="¡Separaos!")], cast=0.6, cd=16, rng=25, w=16, anim="point", k="bomba"),
    A("zah_eclipse", "Eclipse de Fuego", [mec("floor", pat="rings", n=4, rep=2, every=1.3, r=15, c=2.3, el="fue")], cast=0.8, cd=20, rng=25, w=16, anim="ascend", k="eclipse"),
    A("zah_espiral", "Girasol Negro", [mec("bullets", pat="spiral", n=6, dur=6, spd=6.5, rate=5, c=0.7, el="fue")], cast=0.9, cd=20, rng=25, w=14, anim="spin", k="espiral")],
  "Frágil pero móvil: no le des distancia. Cuando invoque llamas vivas, tócalas tú antes de que lleguen a él; te quemarán un poco, pero a él lo curarían.",
  "Aprendió a rezar en voz alta. Cuanto más alta la llama, más cerca el dios.", weak=["hie"], res={"fue": 80}, brk=0.9, music="jefe_desierto", mat="desierto")

J("b_sekhara", "Sekhara, Reina Escorpión", "Señora de las Cenizas", "region", "desierto", "j_sekhara", 1.0, 2.6, 1.3, 1.2, 3.2, [
    F(1.0, "La Reina Danza", "pin agu lluvia arena", say="Arrodillaos o romperé vuestras rodillas."),
    F(0.66, "La Reina Caza", "pin agu lluvia arena entierro nidada", say="¡Hijos, a la mesa!", enter=[invoca("m_escorpion", 3, 60)]),
    F(0.33, "La Reina Muere", "pin agu entierro duelo cristal furia", enter=[buff("enfurecido", 9999), dice("¡SI CAIGO, EL DESIERTO CAE CONMIGO!")])], [
    A("sek_pin", "Tenazas Reales", [arco(4.8, 80, 1.0), arco(4.8, 80, 1.0, at=0.35, rot=30), arco(4.8, 80, 1.0, at=0.7, rot=-30)], cast=0.7, cd=2.8, rng=4.2, anim="dual_a", k="pin"),
    A("sek_agu", "Aguijón Imperial", [circulo(2.0, 2.0, o="target", at=0.95, el="nat", st=st("veneno", 6, n=3)), circulo(2.0, 1.8, o="target", at=1.6, el="nat", st=st("veneno", 6, n=3), dmin=1)], cast=0.5, cd=6, rng=11, w=13, anim="stab", k="agu"),
    A("sek_lluvia", "Aguijones de Vidrio", [proy(0.8, n=9, ang=120, spd=15, rng=17), proy(0.8, n=8, ang=105, spd=15, rng=17, at=0.5)], cast=0.8, cd=8, rng=16, w=11, anim="spin", k="lluvia"),
    A("sek_arena", "Arenas Movedizas", [mec("chase", dur=10, r=3.2, spd=2.4, c=0.45, n=2, txt="¡Sal de las arenas!")], cast=0.7, cd=20, rng=25, w=11, anim="slam", k="arena"),
    A("sek_entierro", "Bajo la Duna", [salto(20, 2.0, hide=True), circulo(5.0, 2.6, at=2.0, kb=3), invoca("m_vibora", 2, 40, max=4, at=2.0)], cast=0.5, cd=14, rng=25, w=14, anim="burrow", aim="point", k="entierro"),
    A("sek_nidada", "Nidada", [mec("adds", u="m_huevo", n=5, t=14, buff="enfurecido", txt="¡Destruid los huevos!")], cast=1.0, cd=34, rng=25, w=22, anim="shout", tele=False, k="nidada"),
    A("sek_duelo", "Duelo de Reinas", [mec("focus", t=6, c=3.8, txt="¡Un solo elegido! Los demás, protegedlo")], cast=0.8, cd=26, rng=25, w=18, anim="point", k="duelo"),
    A("sek_cristal", "Prisión de Vidrio", [mec("prison", n=2, t=8, hp=8, c=3.4, sty="vidrio", txt="¡Romped el vidrio!")], cast=0.9, cd=26, rng=25, w=18, anim="cast_aoe", k="cristal"),
    A("sek_furia", "Tormenta de Aguijones", [mec("rotate", n=4, spd=30, len=16, w=1.2, c=0.8, dur=7, el="nat")], cast=0.9, cd=22, rng=25, w=16, anim="spin", k="furia")],
  "El hielo ralentiza su danza. El Aguijón Imperial cae sobre tu posición: deja de atacar y muévete. En Duelo de Reinas marca a un héroe; los demás pueden interponerse para repartir el daño.",
  "El desierto tuvo muchos reyes. Ella se casó con todos.", weak=["hie"], res={"nat": 50, "fue": 50}, brk=1.3, big=True, music="jefe_region", mat="desierto")

# ############################################################################### PANTANOS
J("b_gorbag", "Gorbag, el Sapo Rey", "Su Viscosidad", "mazmorra", "pantanos", "j_gorbag", 1.0, 2.6, 1.15, 1.1, 2.4, [
    F(1.0, "Audiencia", "len salto burb", say="¡CROAAAC! ¡Besad la mano! ¡O el anca!"),
    F(0.6, "Banquete", "len salto burb trag lluvia", say="¡TENGO HAMBRE!", enter=[invoca("m_sapo", 2, 60)]),
    F(0.25, "Indigestión", "len salto trag lluvia gas", enter=[buff("enfurecido", 9999)])], [
    A("gob_len", "Lengua Real", [linea(13, 1.4, 1.2, pull=9), arco(4, 100, 1.4, at=0.7)], cast=0.8, cd=4, rng=12, anim="bite", k="len"),
    A("gob_salto", "Audiencia Aplastante", [salto(12, 0.9), circulo(4.0, 1.9, at=0.9, kb=2.0), salto(12, 0.9, at=1.4, re=True, dmin=1), circulo(4.0, 1.9, at=2.3, kb=2.0, dmin=1)], cast=0.6, cd=7, rng=14, w=14, anim="leap", aim="point", k="salto"),
    A("gob_burb", "Burbujas de Cieno", [proy(0.7, n=8, ang=360, spd=5, rng=16, w=0.9, el="nat", st=st("ralentizado", 2))], cast=0.6, cd=8, rng=16, w=10, anim="breath", k="burb"),
    A("gob_trag", "¡A la Boca!", [mec("grab", t=7, hp=9, c=3.5, txt="¡Se ha tragado a un aliado! Golpeadle la barriga")], cast=1.0, cd=22, rng=16, w=22, anim="bite", k="trag"),
    A("gob_lluvia", "Lluvia de Renacuajos", [circulo(2.0, 1.2, o="random", rep=10, every=0.18, jit=9, el="nat", at=1.0)], cast=0.7, cd=12, rng=20, w=11, anim="shout", k="lluvia"),
    A("gob_gas", "Gases del Reino", [mec("arena", r=10, dur=14, c=0.6, el="nat", txt="¡Al centro! ¡El gas rodea la charca!")], cast=0.8, cd=30, rng=25, w=20, anim="channel", k="gas")],
  "Lento pero de lengua larguísima. Si se traga a alguien, golpéalo con todo para que lo escupa. Solo, él intentará tragarte a ti: esquiva la lengua lateralmente.",
  "Coronado por unanimidad: se comió a los que votaron en contra.", weak=["ray"], res={"nat": 60}, brk=1.3, big=True, music="jefe_pantanos", mat="pantanos")

J("b_comadres", "Las Tres Comadres", "Hilo, Nudo y Tijera", "mazmorra", "pantanos", "j_comadre", 1.0, 1.1, 0.42, 1.05, 3.0, [
    F(1.0, "El Hilo", "ray cald mald", say="—Tres para el té. —Tres para el caldo. —Tres para el hoyo."),
    F(0.5, "La Tijera", "ray cald mald corro ajuste", enter=[buff("frenesi", 9999, n=3)])], [
    A("com_ray", "Dedo Torcido", [proy(1.0, spd=11, rng=16, el="nat", home=1.6)], cast=0.6, cd=2.4, rng=15, anim="cast_a", tele=False, k="ray"),
    A("com_cald", "Caldero Común", [circulo(3.0, 1.6, o="target", at=1.0, el="nat"), zona(3.0, 6, 0.4, el="nat", o="target", at=1.0, st=st("ralentizado", 1))], cast=0.5, cd=8, rng=16, w=11, anim="throw", k="cald"),
    A("com_mald", "Muñeco de Paja", [mec("bomb", t=5, r=5, c=2.6, el="som", txt="¡Lleva la maldición lejos del grupo!")], cast=0.7, cd=17, rng=20, w=14, anim="point", k="mald"),
    A("com_corro", "Corro de Brujas", [mec("bullets", pat="cross", n=4, dur=5, spd=6, rate=4, c=0.7, el="som")], cast=0.8, cd=18, rng=25, w=14, anim="spin", k="corro"),
    A("com_ajuste", "Zurcir", [mec("interrupt", t=4.5, brk=0.7, heal=18, c=1.5, txt="¡Interrumpid el remiendo!")], cast=0.4, cd=26, rng=25, w=18, anim="channel", k="ajuste")],
  "Las tres deben caer casi a la vez: la última en pie zurce a sus hermanas. Reparte el daño entre ellas e interrumpe el Zurcido.",
  "Nadie sabe cuál es la mayor. Preguntarlo es la prueba que nadie supera.", weak=["fue"], res={"nat": 40, "som": 30}, brk=0.8, twin={"u": "b_comadres", "name": ["Hilda", "Nudela", "Tijera"], "revive": 15}, music="jefe_pantanos", mat="pantanos")

J("b_leviatan", "Leviatán del Cieno", "Lo que Duerme Abajo", "mazmorra", "pantanos", "j_leviatan", 1.0, 2.8, 1.15, 1.15, 3.2, [
    F(1.0, "Superficie", "mor ola tent", say="*burbujas*"),
    F(0.6, "Marejada", "mor ola tent remol sumerg", enter=[invoca("m_sanguijuela", 3, 60)]),
    F(0.25, "Profundidad", "mor ola remol sumerg diluvio", enter=[buff("enfurecido", 9999)])], [
    A("lev_mor", "Fauces", [arco(5.4, 90, 1.5, st=st("sangrado", 6, n=2))], cast=0.7, cd=2.2, rng=4.8, anim="bite", k="mor"),
    A("lev_ola", "Marejada", [mec("wall", n=2, gap=5, spd=7, c=1.9, every=2.4, el="nat")], cast=0.8, cd=12, rng=25, w=12, anim="spin", k="ola"),
    A("lev_tent", "Coletazos", [linea(14, 2.2, 1.6, kb=2.0, n=3, ang=45), linea(14, 2.2, 1.6, kb=2.0, n=2, ang=45, at=0.7)], cast=0.9, cd=8, rng=13, w=12, anim="slam", k="tent"),
    A("lev_remol", "Remolino", [mec("drag", dur=4.0, pull=5.5, r=14, c=3.0, rf=5.5, txt="¡Nada hacia fuera!")], cast=0.7, cd=20, rng=25, w=16, anim="channel", k="remol"),
    A("lev_sumerg", "Inmersión", [salto(20, 2.2, hide=True), circulo(5.2, 2.6, at=2.2, kb=3, el="nat"), circulo(2.4, 1.2, o="random", rep=8, every=0.12, jit=9, at=1.2, el="nat")], cast=0.5, cd=14, rng=25, w=14, anim="burrow", aim="point", k="sumerg"),
    A("lev_diluvio", "Gran Diluvio", [mec("safe", n=1, r=4.0, t=5.0, c=4.5, el="nat", txt="¡Todos a la roca que asoma!")], cast=0.6, cd=32, rng=25, w=24, anim="ascend", k="diluvio")],
  "El rayo lo recorre entero. En las Marejadas busca el hueco del muro de agua. El Gran Diluvio solo perdona a quien suba a la roca.",
  "El pantano no tiene fondo. Tiene boca.", weak=["ray"], res={"nat": 60, "fue": 30}, brk=1.3, big=True, music="jefe_pantanos", mat="pantanos")

J("b_ulgoth", "Ulgoth, la Hidra del Cieno", "Cinco Hambres", "region", "pantanos", "j_ulgoth", 1.0, 3.0, 1.4, 1.2, 2.2, [
    F(1.0, "Cinco Cabezas", "mor esc bar huevo", say="—Carne. —Hueso. —Miedo. —Más. —¡MÁS!"),
    F(0.66, "Cabezas Nuevas", "mor esc bar huevo regen aliento", enter=[cura(4), invoca("m_hombre_lagarto", 3, 60)]),
    F(0.33, "Todas a la Vez", "mor bar regen aliento coro lodo", enter=[buff("enfurecido", 9999)])], [
    A("ulg_mor", "Turnos de Mordida", [circulo(2.1, 0.8, o="target", rep=2, every=0.6, at=1.1, st=st("veneno", 4)), circulo(2.1, 0.8, o="target", at=2.3, dmin=1, st=st("veneno", 4))], cast=0.4, cd=3.8, rng=7.5, anim="bite", k="mor"),
    A("ulg_esc", "Tres Venenos", [proy(1.0, n=3, ang=50, spd=11, rng=18, w=0.8, el="nat", ex=[zona(2.4, 7, 0.4, el="nat")])], cast=0.7, cd=7, rng=17, w=11, anim="breath", k="esc"),
    A("ulg_bar", "Cuellos Cruzados", [arco(8, 100, 1.4, rot=50, kb=2), arco(8, 100, 1.4, rot=-50, at=0.7, kb=2)], cast=0.9, cd=7, rng=7, w=11, anim="spin", k="bar"),
    A("ulg_huevo", "Mirad Dónde Pisáis", [circulo(2.2, 1.4, o="random", rep=9, every=0.18, jit=10, el="nat", at=1.1)], cast=0.6, cd=10, rng=22, w=10, anim="shout", k="huevo"),
    A("ulg_regen", "Cabeza por Cabeza", [mec("pillars", n=3, hp=9, heal=1.6, u="m_totem_cieno", txt="¡Cauterizad los muñones! (el fuego hace doble daño)", vs="fue")], cast=1.0, cd=36, rng=25, w=26, anim="channel", k="regen"),
    A("ulg_aliento", "Aliento Cruzado", [rayo(16, 2.0, 3.0, 0.45, tick=0.2, el="nat", turn=26), rayo(16, 2.0, 3.0, 0.45, tick=0.2, el="nat", turn=-26, rot=180, dmin=1)], cast=1.0, cd=14, rng=16, w=13, anim="breath", k="aliento"),
    A("ulg_coro", "Coro de la Hidra", [mec("spread", t=4, r=4.2, c=2.4, el="nat", txt="¡Separaos!"), mec("stack", t=8, r=3.2, c=5.0, at=4.5, txt="¡Y ahora juntaos!")], cast=0.8, cd=26, rng=25, w=20, anim="shout", k="coro"),
    A("ulg_lodo", "Marea de Lodo", [mec("floor", pat="checker", n=5, rep=4, every=1.4, r=16, c=2.0, el="nat")], cast=0.8, cd=20, rng=25, w=14, anim="slam", k="lodo")],
  "Regenera cabezas: cauteriza los muñones con fuego (hacen falta aliados con daño de fuego o encantamientos ígneos). El Coro exige separarse primero y reunirse después.",
  "Los héroes le cortaron una cabeza. Las canciones no cuentan el final.", weak=["fue"], res={"nat": 80}, brk=1.4, big=True, music="jefe_region", mat="pantanos")

# ############################################################################### CONGELADO
J("b_isolde", "Isolde, la Reina Escarchada", "La que Dejó de Sentir", "mazmorra", "congelado", "j_isolde", 1.0, 1.3, 0.95, 1.25, 3.6, [
    F(1.0, "Vals", "lan vent paso", say="¿Bailamos? Es nuestra canción."),
    F(0.6, "Invierno", "lan vent paso ataud espejos", say="Me prometiste primavera."),
    F(0.25, "Silencio", "lan paso ataud espejos cero", enter=[buff("imparable", 9999), dice("…")])], [
    A("iso_lan", "Carámbanos", [proy(0.9, n=5, ang=50, spd=16, rng=18, el="hie", st=st("frio", 4))], cast=0.55, cd=2.4, rng=16, anim="cast_a", tele=False, k="lan"),
    A("iso_vent", "Ventisca", [zona(3.4, 6, 0.4, tick=0.5, el="hie", o="target", st=st("frio", 3)), zona(3.4, 6, 0.4, tick=0.5, el="hie", o="random", rep=2, every=0.2, st=st("frio", 3), dmin=1)], cast=0.7, cd=9, rng=18, w=11, anim="cast_aoe", k="vent"),
    A("iso_paso", "Paso de Vals", [embestida(9, 18, 1.4, 1.6, el="hie", st=st("frio", 4, n=2)), circulo(4, 1.5, at=0.6, el="hie")], cast=0.5, cd=7, rng=12, w=12, anim="spin", k="paso"),
    A("iso_ataud", "Ataúd de Hielo", [mec("prison", n=1, t=8, hp=8, c=3.2, sty="hielo", txt="¡Romped el hielo! (el fuego lo funde)", vs="fue")], cast=0.8, cd=22, rng=25, w=20, anim="point", k="ataud"),
    A("iso_espejos", "Salón de Espejos", [mec("mirror", n=3, t=14, c=2.0, txt="Solo una proyecta sombra…")], cast=0.8, cd=34, rng=25, w=20, anim="vanish", k="espejos"),
    A("iso_cero", "Cero Absoluto", [mec("safe", n=3, r=2.0, t=4.5, c=4.5, el="hie", txt="¡A las hogueras!")], cast=0.6, cd=28, rng=25, w=24, anim="ascend", k="cero")],
  "El fuego funde sus ataúdes de hielo. En el Salón de Espejos, la verdadera Isolde es la única que proyecta sombra en el suelo.",
  "Esperó junto a la ventana cien inviernos. Al ciento uno, abrió.", weak=["fue"], res={"hie": 85}, brk=0.95, music="jefe_congelado", mat="congelado")

J("b_urgamok", "Urgamok, el Yeti Ancestral", "El Abuelo", "mazmorra", "congelado", "j_urgamok", 1.0, 2.4, 1.2, 1.2, 3.2, [
    F(1.0, "Curiosidad", "zar bola salto", say="¿BOTA?"),
    F(0.6, "Rabieta", "zar bola salto alud pisot", say="¡BOTA!"),
    F(0.25, "Avalancha", "zar salto alud pisot rodar", enter=[buff("enfurecido", 9999)])], [
    A("urg_zar", "Zarpazos", [arco(4.6, 110, 1.1), arco(4.6, 110, 1.1, at=0.35), circulo(3.6, 1.6, off=2.4, at=0.85, kb=2.0)], cast=0.6, cd=2.8, rng=4.2, anim="1h_c", k="zar"),
    A("urg_bola", "Bola de Nieve Gigante", [proy(2.0, spd=10, rng=20, w=1.8, el="hie", kb=3.0, st=st("frio", 5, n=3))], cast=0.9, cd=7, rng=18, min=4, w=12, anim="throw", k="bola"),
    A("urg_salto", "Salto del Abuelo", [salto(14, 1.0), circulo(4.4, 2.1, at=1.0, kb=2.5), anillo(4.4, 8.4, 1.3, at=1.5, el="hie", dmin=1)], cast=0.7, cd=9, rng=15, w=13, anim="leap", aim="point", k="salto"),
    A("urg_alud", "Alud", [mec("wall", n=3, gap=4.2, spd=8, c=2.3, every=1.8, el="hie")], cast=0.8, cd=18, rng=25, w=15, anim="shout", k="alud"),
    A("urg_pisot", "Berrinche", [circulo(3.0, 1.2, o="self", rep=5, every=0.45), circulo(2.0, 1.3, o="random", rep=8, every=0.25, jit=9, el="hie", at=1.0)], cast=0.8, cd=12, rng=20, w=12, anim="slam", k="pisot"),
    A("urg_rodar", "Bola de Yeti", [mec("multidash", n=6, len=20, w=3.0, c=1.9, every=0.75)], cast=1.0, cd=18, rng=25, w=18, anim="charge", k="rodar")],
  "Tosco pero brutal. Mantente cerca de sus piernas: la mayoría de sus golpes caen delante. El fuego derrite su pelaje y le quita resistencia.",
  "Colecciona botas izquierdas. Nadie le ha explicado lo de las derechas.", weak=["fue"], res={"hie": 70}, brk=1.4, big=True, music="jefe_congelado", mat="congelado")

J("b_skoll", "Jarl Skoll", "El Juramentado", "mazmorra", "congelado", "j_skoll", 1.0, 1.4, 1.05, 1.25, 3.8, [
    F(1.0, "Juramento", "esp esc hacha", say="Juré guardar esta puerta. Nada más recuerdo."),
    F(0.6, "Hermandad", "esp esc hacha muro cuerno", say="¡HERMANOS! ¡UNA ÚLTIMA VEZ!", enter=[invoca("m_draugr", 2, 60)]),
    F(0.25, "Valhir", "esp hacha muro duelo tormenta", enter=[buff("enfurecido", 9999)])], [
    A("sko_esp", "Tres Cortes del Norte", [arco(3.8, 110, 1.0, el="hie"), arco(3.8, 110, 1.0, at=0.35, el="hie"), linea(6, 1.8, 1.7, at=0.9, el="hie", st=st("frio", 5, n=2))], cast=0.5, cd=2.8, rng=3.5, anim="1h_c", k="esp"),
    A("sko_esc", "Baluarte", [paso("parry", dur=2.0, do=[arco(5, 140, 2.2, kb=3, st=st("aturdido", 1.0))])], cast=0.25, cd=9, rng=6, w=11, anim="block", tele=False, k="esc", warn="¡No le ataques mientras se cubre!"),
    A("sko_hacha", "Hachas Gemelas", [proy(1.2, n=2, ang=36, spd=15, rng=15, w=0.8, ret=True)], cast=0.7, cd=7, rng=14, min=4, w=11, anim="throw", k="hacha"),
    A("sko_muro", "Muro de Escudos", [mec("adds", u="m_escarchado", n=3, t=18, buff="fortaleza", txt="¡Romped el muro de escudos!")], cast=1.0, cd=36, rng=25, w=18, anim="shout", tele=False, k="muro"),
    A("sko_cuerno", "Cuerno de Guerra", [mec("runes", n=2, t=7, r=1.9, c=3.2, txt="¡Tomad los estandartes!")], cast=0.9, cd=28, rng=25, w=18, anim="shout", k="cuerno"),
    A("sko_duelo", "Holmgang", [mec("focus", t=6, c=4.0, txt="¡Duelo! Interponeos para repartir el golpe")], cast=0.7, cd=24, rng=25, w=16, anim="point", k="duelo"),
    A("sko_tormenta", "Corte de la Aurora", [linea(22, 2.0, 2.0, el="hie", n=6, ang=60, full=True), linea(22, 2.0, 2.0, el="hie", n=6, ang=60, full=True, rot=30, at=0.9)], cast=1.1, cd=16, rng=25, w=14, anim="2h_slam", k="tormenta")],
  "Cuando alce el escudo, detente: devuelve cada golpe con el triple de fuerza. Rompe su Quiebre para abrir una ventana de daño enorme.",
  "Su juramento sobrevivió a su reino, a su dios y a su corazón, por ese orden.", weak=["fue", "luz"], res={"hie": 60}, brk=1.2, front=35, music="jefe_congelado", mat="congelado")

J("b_golem_invierno", "Gólem del Invierno", "Corazón del Reino Congelado", "region", "congelado", "j_golem_invierno", 1.0, 3.4, 1.5, 1.25, 2.2, [
    F(1.0, "Deshielo", "pun pis carm lluvia", say="*el glaciar despierta*"),
    F(0.66, "Glaciación", "pun pis carm lluvia nucleos aliento", enter=[invoca("m_elem_hielo", 2, 60)]),
    F(0.33, "Era de Hielo", "pun pis carm aliento prision cero", enter=[mec("arena", r=14, dur=9999, c=0.5, el="hie", txt="El hielo avanza"), buff("enfurecido", 9999)])], [
    A("gol_pun", "Puño Glaciar", [circulo(4.0, 1.7, off=4.0, el="hie", kb=2.0)], cast=0.85, cd=2.4, rng=6.5, anim="1h_slam", k="pun"),
    A("gol_pis", "Pisada Sísmica", [anillo(0.5, 4.5, 1.6), anillo(4.5, 8.5, 1.4, at=0.55), anillo(8.5, 12.5, 1.2, at=1.1, dmin=1)], cast=1.1, cd=9, rng=10, w=11, anim="slam", k="pis"),
    A("gol_carm", "Estalagmitas", [linea(18, 2.0, 1.7, el="hie", n=5, ang=72, full=True, st=st("frio", 5, n=2)), linea(18, 2.0, 1.7, el="hie", n=5, ang=72, full=True, rot=36, at=0.9, dmin=2)], cast=1.1, cd=10, rng=17, w=12, anim="2h_slam", k="carm"),
    A("gol_lluvia", "Granizo Titánico", [circulo(2.8, 1.8, o="target", rep=4, every=0.5, jit=2, el="hie", at=1.1), circulo(2.4, 1.5, o="random", rep=8, every=0.25, jit=11, el="hie", at=1.1)], cast=0.6, cd=11, rng=25, w=12, anim="shout", k="lluvia"),
    A("gol_nucleos", "Núcleos Gélidos", [mec("pillars", n=4, hp=8, red=80, u="m_cristal", txt="¡Destruid los núcleos para agrietar su coraza!", vs="fue")], cast=1.0, cd=45, rng=25, w=30, anim="channel", k="nucleos"),
    A("gol_aliento", "Aliento Polar", [rayo(18, 2.6, 3.4, 0.5, tick=0.2, el="hie", turn=30, st=st("frio", 3))], cast=1.2, cd=15, rng=17, w=14, anim="breath", k="aliento"),
    A("gol_prision", "Tumba Glacial", [mec("prison", n=2, t=8, hp=9, c=3.6, sty="hielo", txt="¡Romped el hielo!", vs="fue")], cast=0.9, cd=24, rng=25, w=20, anim="throw", k="prision"),
    A("gol_cero", "Aliento del Fin", [mec("hide", n=3, t=5.0, c=4.6, el="hie", txt="¡Tras los pilares de hielo!")], cast=0.6, cd=32, rng=25, w=26, anim="ascend", k="cero")],
  "Su coraza anula casi todo el daño hasta que caen los Núcleos Gélidos. Camina con las ondas de la Pisada Sísmica: entra en el anillo que ya ha estallado. Tras los pilares te protegerás del Aliento del Fin.",
  "El invierno no llegó al reino. Salió de él.", weak=["fue"], res={"hie": 90, "fis": 15, "nat": 40}, brk=1.6, big=True, music="jefe_region", mat="congelado")

# ############################################################################### MUERTOS
J("b_osario", "El Osario", "Mil Voces, un Esqueleto", "mazmorra", "muertos", "j_osario", 1.0, 2.6, 1.15, 1.2, 2.6, [
    F(1.0, "Recuento", "bar lan mont", say="Uno falta… uno falta… uno…"),
    F(0.6, "Reclutamiento", "bar lan mont alzar cripta", enter=[invoca("m_esbirro_hueso", 6, 60)]),
    F(0.25, "Desmoronarse", "bar lan alzar cripta avalancha", enter=[buff("enfurecido", 9999)])], [
    A("osa_bar", "Costillar", [arco(5.4, 140, 1.4, st=st("sangrado", 5))], cast=0.75, cd=2.4, rng=4.9, anim="2h_a", k="bar"),
    A("osa_lan", "Fémures", [proy(1.0, n=7, ang=80, spd=15, rng=18), proy(1.0, n=6, ang=70, spd=15, rng=18, at=0.45, dmin=1)], cast=0.7, cd=6, rng=17, w=12, anim="throw", k="lan"),
    A("osa_mont", "Fosa Común", [circulo(2.6, 1.6, o="target", rep=3, every=0.55, el="som", at=0.95), zona(2.4, 5, 0.4, el="som", o="target", at=1.0)], cast=0.5, cd=8, rng=18, w=11, anim="slam", k="mont"),
    A("osa_alzar", "Leva Forzosa", [mec("adds", u="m_esbirro_hueso", n=7, t=14, buff="enfurecido", txt="¡Limpiad a los reclutas!")], cast=1.0, cd=28, rng=25, w=18, anim="shout", tele=False, k="alzar"),
    A("osa_cripta", "Jaula de Costillas", [mec("prison", n=2, t=8, hp=8, c=3.0, sty="hueso", txt="¡Romped las jaulas!")], cast=0.9, cd=24, rng=25, w=18, anim="cast_aoe", k="cripta"),
    A("osa_avalancha", "Avalancha de Huesos", [mec("wall", n=4, gap=4.0, spd=8, c=2.3, every=1.5)], cast=0.9, cd=20, rng=25, w=16, anim="slam", k="avalancha")],
  "Lo sagrado lo deshace. No dejes reclutas vivos cuando termine la leva: los absorberá para enfurecerse.",
  "Cuando la ciudad se quedó sin sitio para enterrar, los muertos se organizaron.", weak=["luz"], res={"som": 60, "nat": 80}, brk=1.2, big=True, music="jefe_muertos", mat="muertos")

J("b_malachar", "Arzobispo Malachar", "Pastor de los que No Descansan", "mazmorra", "muertos", "j_malachar", 1.0, 1.3, 0.95, 1.25, 3.2, [
    F(1.0, "Introito", "vara luz pro", say="Hermanos, hemos venido a no morir."),
    F(0.6, "Ofertorio", "vara luz pro velas confes", say="Dad. Dadlo todo."),
    F(0.25, "Ite, Mors Est", "vara luz velas confes organo", enter=[buff("imparable", 9999), invoca("m_espectro", 3, 60)])], [
    A("mal_vara", "Báculo", [arco(4, 110, 1.2, el="som"), circulo(2.8, 1.4, off=2.6, at=0.5, el="luz")], cast=0.6, cd=2.4, rng=3.6, anim="staff_a", k="vara"),
    A("mal_luz", "Haces de Vidriera", [linea(24, 1.6, 1.7, o="random", rep=6, every=0.3, at=1.0, el="luz", rnd=True)], cast=0.6, cd=9, rng=25, w=12, anim="cast_aoe", k="luz"),
    A("mal_pro", "Procesión de Ánimas", [proy(0.9, n=10, ang=360, spd=5.5, rng=20, el="som", w=0.7), proy(0.9, n=10, ang=360, spd=5.5, rng=20, el="som", w=0.7, at=1.0, rot=18)], cast=0.8, cd=9, rng=25, w=11, anim="channel", k="pro"),
    A("mal_velas", "Las Últimas Velas", [mec("runes", n=3, t=8, r=1.8, c=3.4, txt="¡Encended las velas pisándolas!")], cast=0.8, cd=28, rng=25, w=20, anim="point", k="velas"),
    A("mal_confes", "Confesión", [mec("polarity", t=6, r=3.0, c=3.6, txt="¡Pecadores a la Luna, justos al Sol!")], cast=0.8, cd=24, rng=25, w=18, anim="shout", k="confes"),
    A("mal_organo", "Órgano de Hueso", [mec("floor", pat="stripes", n=7, rep=5, every=1.0, r=16, c=2.0, el="som")], cast=0.8, cd=20, rng=25, w=16, anim="cast_b", k="organo")],
  "Alterna luz y sombra: lee los colores del suelo. Las velas deben pisarse a la vez; reparte los puestos antes del combate.",
  "Prometió vida eterna. Leyó mal la letra pequeña, o la leyó muy bien.", weak=["fue"], res={"som": 60, "luz": 30}, brk=1.0, music="jefe_muertos", mat="muertos")

J("b_viuda", "La Viuda de la Medianoche", "Doce Maridos, Doce Campanadas", "mazmorra", "muertos", "j_viuda", 1.0, 1.2, 0.9, 1.3, 4.6, [
    F(1.0, "Las Nueve", "dag aba paso", say="Llegáis pronto al velatorio."),
    F(0.6, "Las Once", "dag aba paso maridos reloj", say="Os presento a mis maridos.", enter=[invoca("m_espectro", 3, 60)]),
    F(0.25, "Medianoche", "dag aba paso reloj campana beso", enter=[buff("frenesi", 9999, n=5), dice("Las doce.")])], [
    A("viu_dag", "Alfileres", [arco(3.0, 90, 0.6, rep=4, every=0.15), linea(6, 1.2, 1.4, at=0.8, st=st("sangrado", 5, n=2))], cast=0.45, cd=2.4, rng=2.8, anim="flurry", k="dag"),
    A("viu_aba", "Abanico de Agujas", [proy(0.8, n=7, ang=70, spd=18, rng=16), proy(0.8, n=6, ang=60, spd=18, rng=16, at=0.35)], cast=0.6, cd=6, rng=15, w=12, anim="throw", k="aba"),
    A("viu_paso", "Velo Negro", [parpadeo(14, tgt="behind"), arco(3.6, 130, 1.8, at=0.5, el="som"), parpadeo(14, tgt="behind", at=1.1, re=True, dmin=1), arco(3.6, 130, 1.8, at=1.6, el="som", dmin=1)], cast=0.4, cd=8, rng=18, w=13, anim="vanish", k="paso"),
    A("viu_maridos", "Los Difuntos", [mec("mirror", n=3, t=14, c=1.8, txt="Solo la Viuda parpadea…")], cast=0.7, cd=34, rng=25, w=18, anim="summon", k="maridos"),
    A("viu_reloj", "Manecillas", [mec("rotate", n=2, spd=55, len=18, w=1.4, c=1.0, dur=7, el="som", rev=True)], cast=0.9, cd=20, rng=25, w=18, anim="spin", k="reloj"),
    A("viu_campana", "Las Doce Campanadas", [mec("floor", pat="clock", n=12, rep=12, every=0.45, r=17, c=2.1, el="som", txt="¡Sigue las horas!")], cast=0.8, cd=26, rng=25, w=20, anim="ascend", k="campana"),
    A("viu_beso", "Beso de Luto", [mec("bomb", t=5, r=6, c=3.2, el="som", txt="¡Aléjate del grupo!")], cast=0.5, cd=16, rng=25, w=14, anim="point", k="beso")],
  "Las Manecillas giran y cambian de sentido. En Las Doce Campanadas estallan los sectores en orden horario: camina justo detrás de la última campanada.",
  "Los doce murieron de amor. Ella, por si acaso, los volvió a matar.", weak=["luz"], res={"som": 50}, brk=0.85, music="jefe_muertos", mat="muertos")

J("b_valdrak", "Valdrak, el Rey Liche", "Señor de la Ciudad de los Muertos", "region", "muertos", "j_valdrak", 1.0, 1.9, 1.35, 1.3, 2.8, [
    F(1.0, "La Corte", "gua orbe tumba fila", say="Mi reino no tiene súbditos. Tiene inventario."),
    F(0.66, "El Trono", "gua orbe tumba fila filact grito", say="La muerte no es el final. Es la nómina.", enter=[invoca("m_esqueleto", 4, 60)]),
    F(0.33, "La Filacteria", "gua orbe fila filact plaga noche", enter=[buff("enfurecido", 9999), dice("¡YO DECIDO CUÁNDO TERMINA!")])], [
    A("val_gua", "Mandoble Funerario", [arco(5.2, 130, 1.4, el="som"), proy(1.0, n=5, ang=70, spd=13, rng=16, el="hie", at=0.45, dmin=1)], cast=0.7, cd=2.6, rng=4.6, anim="2h_a", k="gua"),
    A("val_orbe", "Almas en Pena", [proy(1.0, n=4, ang=60, spd=7, rng=22, el="som", home=2.0, w=0.8)], cast=0.7, cd=7, rng=20, w=11, anim="cast_a", k="orbe"),
    A("val_tumba", "Cementerio", [circulo(2.4, 1.6, o="random", rep=10, every=0.15, jit=10, el="som", at=1.1), invoca("m_esbirro_hueso", 3, 40, max=8, at=1.6)], cast=0.7, cd=14, rng=25, w=11, anim="slam", k="tumba"),
    A("val_fila", "Desfile de la Guardia", [mec("wall", n=3, gap=4.4, spd=6, c=2.2, every=2.0, el="som", u="m_esbirro_hueso")], cast=0.8, cd=18, rng=25, w=13, anim="point", k="fila"),
    A("val_filact", "Filacterias", [mec("pillars", n=3, hp=11, red=100, heal=0.6, u="m_cristal", txt="¡Es inmortal mientras existan las filacterias!", vs="luz")], cast=1.0, cd=50, rng=25, w=32, anim="channel", k="filact"),
    A("val_grito", "Pánico Regio", [mec("gaze", t=2.8, c=1.8, stun=2.5, txt="¡Aparta la mirada!")], cast=0.4, cd=22, rng=25, w=14, anim="shout", k="grito"),
    A("val_plaga", "Peste Regia", [mec("spread", t=4, r=4.0, c=2.6, el="som", txt="¡Separaos! La peste salta")], cast=0.7, cd=20, rng=25, w=15, anim="point", k="plaga"),
    A("val_noche", "Noche Perpetua", [mec("dark", dur=10, n=3, r=3.0, c=0.8, el="som", txt="¡Permaneced en la luz de las velas!")], cast=0.8, cd=34, rng=25, w=20, anim="ascend", k="noche")],
  "Mientras quede una Filacteria en pie no morirá: lo sagrado las quiebra el doble de rápido. En Noche Perpetua, la luz de las velas se mueve; sigue su resplandor.",
  "Firmó un decreto aboliendo la muerte. Nadie se atrevió a preguntar si era retroactivo.", weak=["luz"], res={"som": 70, "hie": 50, "nat": 60}, brk=1.3, music="jefe_region", mat="muertos")

# ############################################################################### DRAGÓN
J("b_vyrmathra", "Vyrmathra, la Matriarca", "Madre de las Llamas", "mazmorra", "dragon", "j_vyrmathra", 1.0, 2.8, 1.2, 1.25, 3.4, [
    F(1.0, "El Nido", "mor ali cola", say="Oléis a ladrones de huevos."),
    F(0.6, "Las Crías", "mor ali cola vuelo nido", enter=[invoca("m_cria", 2, 60)]),
    F(0.25, "Furia Materna", "mor ali vuelo nido lluvia", enter=[buff("enfurecido", 9999)])], [
    A("vyr_mor", "Dentellada", [arco(5.4, 80, 1.5)], cast=0.6, cd=2.1, rng=4.8, anim="bite", k="mor"),
    A("vyr_ali", "Aliento de Madre", [arco(11, 50, 2.0, el="fue", st=st("quemadura", 5, n=2)), zona(3.0, 6, 0.4, el="fue", off=5), zona(3.0, 6, 0.4, el="fue", off=9, dmin=1)], cast=1.1, cd=8, rng=10, w=13, anim="breath", k="ali"),
    A("vyr_cola", "Barrido de Cola", [arco(7, 160, 1.4, rot=180, kb=3), arco(7, 160, 1.4, at=0.6, kb=3, dmin=2)], cast=0.8, cd=7, rng=6, w=11, anim="spin", k="cola"),
    A("vyr_vuelo", "Pasada Rasante", [mec("multidash", n=3, len=26, w=4.0, c=2.0, every=1.1, el="fue", burn=True)], cast=1.0, cd=18, rng=25, w=16, anim="fly", k="vuelo"),
    A("vyr_nido", "Calentar los Huevos", [mec("adds", u="m_huevo", n=4, t=12, buff="enfurecido", txt="¡Romped los huevos antes de que nazcan!")], cast=1.0, cd=36, rng=25, w=18, anim="channel", tele=False, k="nido"),
    A("vyr_lluvia", "Lluvia de Ascuas", [circulo(2.6, 1.7, o="random", rep=14, every=0.18, jit=12, el="fue", at=1.1)], cast=0.7, cd=14, rng=25, w=14, anim="shout", k="lluvia")],
  "Nunca te coloques detrás: su cola llega más lejos que sus garras. En la Pasada Rasante observa la sombra para saber por dónde cruzará.",
  "Ha enterrado a siete héroes en el nido. Las crías necesitan calcio.", weak=["hie"], res={"fue": 85}, brk=1.4, big=True, music="jefe_dragon", mat="dragon")

J("b_thuzgar", "Thuzgar, Herrero Dracónico", "Forjador de Cadenas", "mazmorra", "dragon", "j_thuzgar", 1.0, 1.8, 1.1, 1.3, 3.0, [
    F(1.0, "Trabajo", "mar tena ascua", say="¿Encargo o devolución?"),
    F(0.6, "Horas Extra", "mar tena ascua cadena molde", say="¡Os haré a medida!"),
    F(0.25, "Obra Final", "mar ascua cadena molde forja", enter=[buff("enfurecido", 9999), invoca("m_brasa", 5, 40)])], [
    A("thu_mar", "Martillo de Escamas", [arco(4.6, 100, 1.2, el="fue"), circulo(3.8, 1.9, off=2.8, at=0.7, el="fue", st=st("aturdido", 0.6))], cast=0.65, cd=2.7, rng=4.2, anim="2h_c", k="mar"),
    A("thu_tena", "Tenazas", [linea(12, 1.5, 1.0, pull=9), arco(4.6, 120, 1.9, at=0.75, el="fue")], cast=0.8, cd=8, rng=11, min=4, w=13, anim="throw", k="tena"),
    A("thu_ascua", "Chispas", [proy(0.8, n=12, ang=360, spd=9, rng=16, el="fue", ex=[zona(1.2, 3, 0.3, el="fue")])], cast=0.7, cd=8, rng=18, w=11, anim="slam", k="ascua"),
    A("thu_cadena", "Eslabones", [mec("tether", d=11, t=6, c=0.6, n=2, txt="¡Tensad y romped las cadenas!")], cast=0.7, cd=20, rng=25, w=16, anim="throw", k="cadena"),
    A("thu_molde", "Molde", [mec("interrupt", t=5, brk=1.1, heal=6, c=3.4, el="fue", txt="¡Romped el molde!")], cast=0.4, cd=28, rng=25, w=20, anim="channel", k="molde"),
    A("thu_forja", "Fuelles del Infierno", [mec("floor", pat="rings", n=5, rep=3, every=1.1, r=17, c=2.2, el="fue"), mec("rotate", n=2, spd=35, len=16, w=1.4, c=0.8, dur=6, el="fue", dmin=2)], cast=0.9, cd=22, rng=25, w=18, anim="slam", k="forja")],
  "Acude a la mesa de forja con calma: cada golpe suyo es lento. Rompe el Molde con habilidades de Quiebre; si lo termina, forjará una coraza y se curará.",
  "Forjó las cadenas de su propia estirpe. Las cobró por adelantado.", weak=["hie"], res={"fue": 80, "fis": 10}, brk=1.4, music="jefe_dragon", mat="dragon")

J("b_caedmon", "Sir Caedmon, Espada del Rey", "El Caballero que Eligió Quedarse", "mazmorra", "dragon", "j_caedmon", 1.0, 1.3, 1.05, 1.35, 4.4, [
    F(1.0, "Saludo", "est cor gua", say="En guardia. Por favor."),
    F(0.6, "Pasos de Fuego", "est cor gua estoc fuego", say="Bien. Muy bien. Más."),
    F(0.25, "Sin Reservas", "est cor estoc fuego danza duelo", enter=[buff("frenesi", 9999, n=5), dice("Gracias por no contenerte.")])], [
    A("cae_est", "Estocada Perfecta", [linea(6.5, 1.3, 1.6, st=st("sangrado", 5))], cast=0.5, cd=2.2, rng=5.5, anim="thrust", k="est"),
    A("cae_cor", "Cinco Cortes", [arco(3.6, 110, 0.8, rep=4, every=0.28), arco(4.2, 160, 1.5, at=1.35, el="fue")], cast=0.45, cd=4.0, rng=3.4, w=12, anim="1h_c", k="cor"),
    A("cae_gua", "Riposta", [paso("parry", dur=1.6, do=[linea(8, 1.6, 2.6, st=st("aturdido", 1.0))])], cast=0.2, cd=8, rng=6, w=12, anim="block", tele=False, k="gua", warn="¡Riposta! Deja de atacar"),
    A("cae_estoc", "Destello", [embestida(12, 30, 1.8, 1.5), embestida(12, 30, 1.6, 1.5, at=0.65, re=True), embestida(12, 30, 1.6, 1.5, at=1.3, re=True, dmin=1)], cast=0.6, cd=8, rng=14, min=3, w=13, anim="dash_slash", k="estoc"),
    A("cae_fuego", "Filo del Alba Roja", [arco(4, 160, 1.2, el="fue"), proy(1.2, n=3, ang=40, spd=14, rng=18, w=1.0, el="fue", at=0.3)], cast=0.6, cd=7, rng=16, w=11, anim="spin_slash", k="fuego"),
    A("cae_danza", "Danza de las Espadas", [mec("multidash", n=8, len=18, w=1.8, c=1.6, every=0.42)], cast=0.8, cd=20, rng=25, w=18, anim="dash_slash", k="danza"),
    A("cae_duelo", "Duelo de Honor", [mec("focus", t=5, c=3.8, txt="¡Reta a uno! Repartid el golpe")], cast=0.6, cd=24, rng=25, w=14, anim="point", k="duelo")],
  "Un duelista puro. No machaques el botón de ataque: castiga cada golpe imprudente con su Riposta. Aprende su ritmo y ataca tras los Cinco Cortes.",
  "Le ofrecieron la inmortalidad. Preguntó si habría rivales.", weak=["hie"], res={"fue": 40}, brk=1.0, music="jefe_dragon", mat="dragon")

J("b_dragon_infernal", "Dragón Infernal", "Pyraxis, Tirano de la Fortaleza", "region", "dragon", "j_dragon_infernal", 1.0, 3.6, 1.55, 1.35, 3.0, [
    F(1.0, "El Tirano", "mor ali gar cola", say="Mil años de siesta. Y me despertáis vosotros."),
    F(0.7, "Cielo en Llamas", "mor ali gar cola vuelo meteoro", say="¡ARDERÉIS DESDE ARRIBA!", enter=[invoca("m_draconiano", 3, 60)]),
    F(0.4, "Corazón de Magma", "mor ali cola vuelo meteoro escamas fuego", enter=[mec("arena", r=15, dur=9999, c=0.6, el="fue", txt="El magma rodea la cima")]),
    F(0.15, "Última Llama", "mor ali vuelo fuego nova", enter=[buff("enfurecido", 9999), dice("¡SOY EL INCENDIO!")])], [
    A("dra_mor", "Mordisco Tirano", [arco(6.0, 80, 1.6, st=st("sangrado", 5, n=2))], cast=0.65, cd=2.2, rng=5.4, anim="bite", k="mor"),
    A("dra_ali", "Aliento Infernal", [rayo(16, 4.0, 2.6, 0.55, tick=0.2, el="fue", turn=28, st=st("quemadura", 4))], cast=1.2, cd=10, rng=15, w=14, anim="breath", k="ali"),
    A("dra_gar", "Garras de Obsidiana", [arco(6.4, 110, 1.2, rot=30), arco(6.4, 110, 1.2, rot=-30, at=0.5), circulo(4.6, 1.8, off=3, at=1.15, kb=2.5)], cast=0.7, cd=5, rng=5.6, w=12, anim="dual_a", k="gar"),
    A("dra_cola", "Cola Demoledora", [arco(8.5, 170, 1.6, rot=180, kb=4)], cast=0.8, cd=8, rng=8, w=10, anim="spin", k="cola"),
    A("dra_vuelo", "Vuelo de Castigo", [mec("multidash", n=3, len=32, w=4.0, c=2.1, every=1.35, el="fue", burn=True), circulo(6, 2.6, at=4.85, o="target", kb=4, el="fue")], cast=1.2, cd=24, rng=30, w=18, anim="fly", k="vuelo"),
    A("dra_meteoro", "Lluvia de Meteoros", [circulo(3.0, 2.0, o="target", rep=4, every=0.55, jit=1, el="fue", at=1.2), circulo(3.0, 1.8, o="random", rep=10, every=0.22, jit=13, el="fue", at=1.2), zona(2.2, 6, 0.4, el="fue", o="target", at=1.3, dmin=1)], cast=0.8, cd=15, rng=30, w=14, anim="shout", k="meteoro"),
    A("dra_escamas", "Escamas Ardientes", [mec("interrupt", t=6, brk=1.3, heal=5, c=4.0, el="fue", txt="¡Quebrad sus escamas antes de la explosión!")], cast=0.4, cd=34, rng=30, w=24, anim="channel", k="escamas"),
    A("dra_fuego", "Reparto de Cenizas", [mec("stack", t=4.5, r=3.4, c=6.0, el="fue", txt="¡Todos juntos bajo la llama!"), mec("spread", t=4, r=4.4, c=2.6, el="fue", at=5.0, txt="¡Separaos ahora!")], cast=0.7, cd=26, rng=30, w=20, anim="fly", k="fuego"),
    A("dra_nova", "Supernova Dracónica", [mec("hide", n=3, t=5.0, c=5.0, el="fue", txt="¡Tras las columnas!")], cast=0.6, cd=26, rng=30, w=30, anim="ascend", k="nova")],
  "El hielo es la clave. Permanece en los costados, entre las garras y la cola. Cuando sus escamas ardan, usa todo tu Quiebre. En la Supernova, refúgiate detrás de una columna o morirás.",
  "La fortaleza no se construyó para protegerse de él. Se construyó para que no saliera.", weak=["hie"], res={"fue": 95, "fis": 10}, brk=1.6, big=True, music="jefe_dragon_infernal", mat="dragon")

# ############################################################################### ECLIPSE
J("b_bibliotecario", "El Bibliotecario Ciego", "Custodio del Último Tomo", "mazmorra", "eclipse", "j_bibliotecario", 1.0, 1.4, 1.0, 1.35, 3.0, [
    F(1.0, "Prólogo", "pag tinta sello", say="Silencio en la sala."),
    F(0.6, "Nudo", "pag tinta sello capit indice", say="Ese final… no es el correcto."),
    F(0.25, "Desenlace", "pag tinta capit indice olvido", enter=[buff("imparable", 9999), invoca("m_ojo", 2, 60)])], [
    A("bib_pag", "Páginas Cortantes", [proy(0.8, n=6, ang=60, spd=15, rng=18), proy(0.8, n=5, ang=50, spd=15, rng=18, at=0.4)], cast=0.55, cd=2.6, rng=16, anim="cast_a", tele=False, k="pag"),
    A("bib_tinta", "Tintero Volcado", [circulo(2.6, 1.5, o="target", rep=3, every=0.5, at=1.0, el="som"), zona(2.6, 7, 0.35, el="som", o="target", at=1.0, st=st("ralentizado", 1))], cast=0.5, cd=8, rng=20, w=11, anim="throw", k="tinta"),
    A("bib_sello", "Sello de Silencio", [mec("bomb", t=5, r=5, c=2.4, el="som", sil=4, txt="¡Llévate el sello lejos!")], cast=0.6, cd=16, rng=25, w=13, anim="point", k="sello"),
    A("bib_capit", "Pasar Página", [mec("floor", pat="halves", n=2, rep=5, every=1.5, r=18, c=2.5, el="som", txt="¡Cambia de página!")], cast=0.7, cd=20, rng=25, w=16, anim="cast_b", k="capit"),
    A("bib_indice", "Referencias Cruzadas", [mec("tether", d=9, t=6, c=0.5, n=2, txt="¡Rompe las referencias!"), mec("bullets", pat="cross", n=4, dur=5, spd=6, rate=3.5, c=0.7, el="som", dmin=1)], cast=0.7, cd=20, rng=25, w=15, anim="channel", k="indice"),
    A("bib_olvido", "Libro del Olvido", [mec("dark", dur=11, n=2, r=3.2, c=0.9, el="som", txt="¡Quedaos junto a los candiles!")], cast=0.8, cd=30, rng=25, w=20, anim="ascend", k="olvido")],
  "Pasar Página parte la sala en dos mitades que estallan por turnos. Fíjate en cuál brilla primero y cruza justo después de la explosión.",
  "Lo leyó todo menos una página. La arrancaste tú, en otra vida.", weak=["luz", "fue"], res={"som": 60}, brk=0.95, music="jefe_eclipse", mat="eclipse")

J("b_serafel", "Serafel, el Ángel Roto", "Luz que Cayó Dos Veces", "mazmorra", "eclipse", "j_serafel", 1.0, 1.5, 1.05, 1.4, 4.2, [
    F(1.0, "Gracia", "lan plu cruz", say="No me miréis. Ya casi no queda luz."),
    F(0.6, "Culpa", "lan plu cruz alas juicio", say="¡Yo os guardaba! ¡YO OS GUARDABA!"),
    F(0.25, "Caída", "lan plu alas juicio ocaso", enter=[buff("enfurecido", 9999)])], [
    A("ser_lan", "Lanza del Alba", [linea(9, 1.6, 1.6, el="luz"), circulo(3, 1.3, off=8, at=0.35, el="luz")], cast=0.6, cd=2.4, rng=8, anim="thrust", k="lan"),
    A("ser_plu", "Pluma por Pluma", [circulo(1.8, 1.3, o="target", rep=6, every=0.3, jit=1.5, el="luz", at=0.85)], cast=0.5, cd=7, rng=20, w=12, anim="cast_aoe", k="plu"),
    A("ser_cruz", "Cruz Invertida", [cruz(16, 1.8, 1.8, el="luz", n=4), cruz(16, 1.8, 1.8, el="som", n=4, rot=45, at=0.9)], cast=1.0, cd=9, rng=16, w=12, anim="slam", k="cruz"),
    A("ser_alas", "Batir de Alas Rotas", [mec("bullets", pat="fan", n=9, dur=5, spd=8, rate=2.4, c=0.8, el="luz")], cast=0.8, cd=16, rng=25, w=14, anim="spread", k="alas"),
    A("ser_juicio", "Luz y Tiniebla", [mec("polarity", t=5.5, r=3.2, c=3.8, txt="¡Cada cual con su color!")], cast=0.7, cd=22, rng=25, w=18, anim="ascend", k="juicio"),
    A("ser_ocaso", "Ocaso", [mec("stack", t=4.5, r=3.2, c=5.5, el="luz", txt="¡Sostened la luz juntos!"), mec("wall", n=2, gap=4.5, spd=8, c=2.2, every=2.0, el="som", at=5.0)], cast=0.7, cd=26, rng=25, w=18, anim="fly", k="ocaso")],
  "Vuela y ataca desde lejos: las clases a distancia brillan. En Ocaso sostened juntos la columna de luz y preparaos para saltar por el hueco del muro de sombra.",
  "Cayó por amor. Volvió a caer por orgullo. La segunda dolió más.", weak=["som"], res={"luz": 70}, brk=1.05, music="jefe_eclipse", mat="eclipse")

J("b_heraldos", "Los Heraldos Gemelos", "Solárion y Selenne", "mazmorra", "eclipse", "j_heraldo", 1.0, 1.4, 0.62, 1.3, 4.0, [
    F(1.0, "Alternancia", "gol orb hal", say="—El día. —La noche. —Nunca vosotros."),
    F(0.5, "Conjunción", "gol orb hal conj lluvia eclipse", say="—Ahora. —Juntos.", enter=[buff("frenesi", 9999, n=4)])], [
    A("her_gol", "Danza Astral", [arco(4, 140, 1.1, el="luz"), arco(4, 140, 1.1, at=0.4, el="som")], cast=0.55, cd=2.2, rng=3.6, anim="spin_slash", k="gol"),
    A("her_orb", "Satélites", [proy(0.9, n=5, ang=360, spd=7, rng=18, el="som", w=0.8), proy(0.9, n=5, ang=360, spd=7, rng=18, el="luz", w=0.8, at=0.6, rot=36)], cast=0.7, cd=7, rng=20, w=11, anim="cast_aoe", k="orb"),
    A("her_hal", "Halo", [anillo(3.5, 7.5, 1.9, el="luz"), circulo(3.5, 1.9, at=0.9, el="som")], cast=0.95, cd=9, rng=8, w=12, anim="slam", k="hal"),
    A("her_conj", "Conjunción", [mec("polarity", t=5, r=3.0, c=4.0, txt="¡Sol con Sol, Luna con Luna!")], cast=0.7, cd=20, rng=25, w=18, anim="channel", k="conj"),
    A("her_lluvia", "Lluvia de Perseidas", [circulo(2.4, 1.7, o="random", rep=14, every=0.15, jit=12, el="luz", at=1.1)], cast=0.7, cd=13, rng=25, w=12, anim="ascend", k="lluvia"),
    A("her_eclipse", "Eclipse Parcial", [mec("safe", n=2, r=2.6, t=4.0, c=4.4, el="som", txt="¡A la penumbra!")], cast=0.6, cd=28, rng=25, w=20, anim="fly", k="eclipse")],
  "Uno sana cuando el otro recibe demasiado daño: mantén su vida pareja. Si uno cae, tenéis 12 segundos para derribar al otro.",
  "Anuncian a la Corona. Ensayaron el discurso durante eones.", weak=[], res={"som": 40, "luz": 40}, brk=1.05, twin={"u": "b_heraldos", "name": ["Solárion", "Selenne"], "revive": 12}, music="jefe_eclipse", mat="eclipse")

J("b_nyxar", "Nyxar, la Corona Negra", "El Eclipse Hecho Carne", "region", "eclipse", "j_nyxar", 1.0, 3.2, 1.7, 1.45, 3.2, [
    F(1.0, "Primer Contacto", "cor lan ani aste", say="Vharn os forjó para detenerme. Yo os forjaré para olvidarlo."),
    F(0.75, "Penumbra", "cor lan ani aste ecos polar", say="Mirad cómo muerde la sombra el borde del sol.", enter=[invoca("m_eco", 4, 60)]),
    F(0.5, "Totalidad", "cor lan ani polar pilares oscur rot", say="AHORA. MIRAD HACIA ARRIBA.", enter=[mec("dark", dur=12, n=3, r=3.2, c=0.8, el="som", txt="¡Totalidad! Buscad las perlas de luz")]),
    F(0.2, "Anillo de Diamante", "cor lan ani rot juicio fin", enter=[buff("enfurecido", 9999), dice("¡NO HABRÁ OTRO AMANECER!")])], [
    A("nyx_cor", "Cetro de la Corona", [arco(6, 140, 1.4, el="som"), arco(6, 140, 1.4, at=0.45, el="luz", dmin=1)], cast=0.65, cd=2.3, rng=5.4, anim="2h_a", k="cor"),
    A("nyx_lan", "Lanzas de Protuberancia", [linea(20, 1.8, 1.8, el="fue", n=5, ang=60), linea(20, 1.8, 1.8, el="som", n=4, ang=45, at=0.8)], cast=0.9, cd=7, rng=19, w=12, anim="throw", k="lan"),
    A("nyx_ani", "Anillos de Eclipse", [anillo(0.5, 4.0, 1.7, el="som"), anillo(4.0, 8.0, 1.7, at=0.6, el="luz"), anillo(8.0, 12.0, 1.7, at=1.2, el="som"), anillo(4.0, 8.0, 1.7, at=1.8, el="luz", dmin=2)], cast=0.9, cd=10, rng=14, w=12, anim="slam", k="ani"),
    A("nyx_aste", "Llanto de Estrellas", [circulo(2.8, 1.9, o="target", rep=4, every=0.5, jit=1, el="luz", at=1.1), circulo(2.6, 1.7, o="random", rep=12, every=0.18, jit=13, el="som", at=1.1)], cast=0.7, cd=13, rng=30, w=13, anim="ascend", k="aste"),
    A("nyx_ecos", "Ecos de la Corona", [mec("adds", u="m_eco", n=4, t=15, buff="enfurecido", txt="¡Silenciad los ecos!")], cast=0.9, cd=34, rng=30, w=18, anim="summon", tele=False, k="ecos"),
    A("nyx_polar", "Sicigia", [mec("polarity", t=5, r=3.0, c=4.2, txt="¡Alinéate con tu astro!")], cast=0.7, cd=24, rng=30, w=20, anim="channel", k="polar"),
    A("nyx_pilares", "Las Cuatro Puntas", [mec("pillars", n=4, hp=9, red=90, u="m_cristal", txt="¡Romped las puntas de la corona!", vs="luz"), mec("rotate", n=2, spd=24, len=18, w=1.4, c=0.8, dur=10, el="som", dmin=1)], cast=1.0, cd=48, rng=30, w=30, anim="buff", k="pilares"),
    A("nyx_oscur", "Trago de Luz", [mec("drag", dur=4.0, pull=6, r=16, c=3.6, rf=6.0, el="som", txt="¡Lejos de Nyxar!")], cast=0.7, cd=22, rng=30, w=16, anim="channel", k="oscur"),
    A("nyx_rot", "Órbitas", [mec("bullets", pat="spiral", n=5, dur=7, spd=7, rate=5, c=0.8, el="som", alt="luz")], cast=0.8, cd=20, rng=30, w=15, anim="spin", k="rot"),
    A("nyx_juicio", "Perlas de Bailey", [mec("runes", n=4, t=8, r=2.0, c=4.0, txt="¡Recoged las cuatro perlas!")], cast=0.7, cd=28, rng=30, w=22, anim="point", k="juicio"),
    A("nyx_fin", "Fin del Mundo", [mec("safe", n=1, r=3.4, t=5.0, c=6.0, el="som", txt="¡AL ANILLO DE DIAMANTE!")], cast=0.6, cd=30, rng=30, w=30, anim="fly", k="fin")],
  "Combina todo lo aprendido: polaridades, puntas de la corona, perlas y oscuridad. Reserva pociones y revivir para la última fase; el Fin del Mundo solo deja un refugio.",
  "Fue la primera hija de la Forja. Pidió brillar. Le dieron un mundo entero que tapar.", weak=["luz"], res={"som": 80, "fis": 10, "fue": 30}, brk=1.6, big=True, music="jefe_final", mat="eclipse")
