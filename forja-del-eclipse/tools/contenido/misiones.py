"""Historia principal (8 capítulos × 8), secundarias (10 por región), diarias, semanales y de gremio."""

MISIONES = []
CAPITULOS = [
    {"reg": "bosque", "name": "I · La Luna de Cobre", "intro": "Despiertas en un yunque frío, en mitad de un bosque que no recuerdas. Tus manos sí recuerdan: saben empuñar un arma. En el cielo, el sol es solo un anillo."},
    {"reg": "montanas", "name": "II · El Rey Bajo la Montaña", "intro": "El metal del que estás hecho salió de estas montañas. Alguien más lo está extrayendo, y no para forjar héroes."},
    {"reg": "desierto", "name": "III · El Último Mediodía", "intro": "Donde cayó el primer fuego del cielo, un culto reza para que caiga el resto."},
    {"reg": "pantanos", "name": "IV · Tres Deseos", "intro": "La segunda pieza de la Corona se hundió en un pantano que concede deseos. Nadie ha pedido nunca que pare."},
    {"reg": "congelado", "name": "V · Un Baile Interrumpido", "intro": "Isolde guarda la tercera pieza en el pecho, donde antes tenía un corazón."},
    {"reg": "muertos", "name": "VI · Prohibido Morir", "intro": "Valdrak no quiere la Corona. Quiere que no exista nadie capaz de usarla contra él. Ni siquiera la muerte."},
    {"reg": "dragon", "name": "VII · Capa Carmesí", "intro": "El Dragón Infernal guarda la última pieza. También guarda un secreto sobre quién te forjó."},
    {"reg": "eclipse", "name": "VIII · La Corona Negra", "intro": "Ya no queda cielo. Solo una puerta, una forja apagada y la primera hija de tu creador."},
]


def o(t, id=None, n=1, **kw):
    d = {"t": t, "n": n}
    if id is not None:
        d["id"] = id
    d.update(kw)
    return d


def _q(tipo, reg, i, lvl, name, npc, text, done, obj, rar=None, slot=None, **kw):
    q = {"id": f"{'p' if tipo == 'principal' else 's'}_{reg}_{i}", "type": tipo, "reg": reg, "i": i, "lvl": lvl, "name": name, "npc": npc,
         "text": text, "done": done, "obj": obj if isinstance(obj, list) else [obj], "rew": {}}
    if rar is not None:
        q["rew"]["item"] = {"rar": rar, **({"slot": slot} if slot else {})}
    if tipo == "principal":
        orden = [c["reg"] for c in CAPITULOS]
        if i > 1:
            q["req"] = f"p_{reg}_{i-1}"
        elif orden.index(reg) > 0:
            q["req"] = f"p_{orden[orden.index(reg) - 1]}_8"
    q.update(kw)
    MISIONES.append(q)


def P(reg, filas):
    for i, f in enumerate(filas, 1):
        _q("principal", reg, i, *f)


def S(reg, filas):
    for i, f in enumerate(filas, 1):
        _q("secundaria", reg, i, *f)


# ============================================================================= BOSQUE
P("bosque", [
    (1, "Manos que Recuerdan", "n_eldwin", "No sé qué eres, pero has salido andando de un yunque y eso aquí cuenta como currículum. Enséñame si sabes pelear.", "Bien. Eres un Forjado. Creía que eran cuentos.", o("kill", "any", 8), 1, "arma"),
    (2, "El Molino de los Colgados", "n_eldwin", "Mandé una patrulla al molino. Volvieron las botas. Ve a ver.", "Condenados… Entonces Morvath ha despertado.", [o("visit", "bosque:1"), o("kill", "m_condenado", 10)], 1, "pecho"),
    (4, "Un Filo Decente", "n_bruna", "Esa arma llora. Ven, te enseño a mejorarla antes de que te mate de vergüenza.", "¿Ves? Ahora da miedo. Poquito.", o("forge", "mejorar", 1), 1, "botas"),
    (5, "Seda y Silencio", "n_eldwin", "Hay telarañas en el camino. Las telarañas, normalmente, no llevan cascos dentro.", "¿Huevos? ¿De qué tamaño? … Olvida que he preguntado.", [o("kill", "m_arana", 10), o("dungeon", "d_tejedora", 1)], 2, "guantes"),
    (7, "La Bruja Debe un Favor", "n_eldwin", "Las brujas del zarzal cuidan las raíces de Morvath. Quita las cuidadoras.", "Una de ellas gritó un nombre al caer: «Nyxar». No me gusta cómo suena.", o("kill", "m_bruja_zarzal", 7), 2),
    (9, "Tres Pisos Bajo Tierra", "n_eldwin", "El cadalso del rey Halvard está debajo del cementerio. El verdugo sigue en nómina.", "Libres. Todos ellos. Has tardado menos que la justicia.", o("dungeon", "d_cadalso", 1), 2, "yelmo"),
    (11, "La Luna no se Mueve", "n_eldwin", "Colmillo Negro protege el claro. Sin él, Morvath se queda sin perros.", "La luna ha parpadeado. Lo has visto, ¿no? Dime que lo has visto.", [o("dungeon", "d_guarida", 1), o("kill", "elite", 5)], 2),
    (13, "El que Contaba los Nombres", "n_eldwin", "Morvath tiene trescientos nombres en la corteza. No dejes que escriba el tuyo.", "Lo que llevaba dentro… es un trozo de corona. Y está caliente. Hay más, Forjado. Siempre hay más.", o("boss", "b_morvath", 1), 3, "arma"),
])
S("bosque", [
    (2, "Leña para el Invierno", "n_tobb", "Compro madera maldita. No, no la quemo. Bueno, una vez.", "Fantástico. Aléjala de las velas.", o("collect", "madera_maldita", 12), 1),
    (3, "Perros que Fueron Perros", "n_eldwin", "Los lobos eran de los pastores. Hazles el favor.", "Gracias. Conocía a algunos por su nombre.", o("kill", "m_lobo", 16), 1),
    (5, "El Correo Nunca Falla", "n_tobb", "Tenía tres paquetes para la Laguna Negra. Uno hacía ruido.", "¿Se ha escapado? Entonces la entrega está hecha.", [o("visit", "bosque:3"), o("chest", None, 3)], 1),
    (6, "Flechas de Vuelta", "n_bruna", "Los ahorcados tiran con mis flechas. MIS flechas. Recupéralas.", "Torcidas. Todas torcidas. Qué falta de respeto.", o("kill", "m_ahorcado", 12), 2),
    (7, "Luces que Mienten", "n_eldwin", "Apaga fuegos fatuos antes de que alguien los siga.", "Dormiremos un poco. Con la vela encendida.", o("kill", "m_fatuo", 12), 1),
    (8, "Podar al Vecino", "n_bruna", "Un ent me ha pisado el horno. Los hornos no crecen en los árboles.", "Arderá bien. Digo… descansará bien.", o("kill", "m_ent", 6), 2),
    (9, "Aguantar la Noche", "n_eldwin", "En el Claro del Último Aliento la niebla trae oleadas. Resiste y aprenderemos de dónde vienen.", "Vienen de todas partes. Fantástico.", o("arena", "a_bosque", 8), 2),
    (10, "Un Buhonero en Apuros", "n_tobb", "Mis caravanas no llegan. Mis clientes sí. Ayúdame antes de que se den cuenta.", "Te haría un descuento. Lo haría.", o("event", "bosque", 3), 2),
    (12, "Savia Negra", "n_bruna", "La savia negra templa el acero como nada. También mancha como nada.", "Precioso. Tóxico y precioso.", o("collect", "savia_negra", 8), 2),
    (13, "Jinetes sin Jinete", "n_eldwin", "Hay campeones entre los condenados. Oficiales de Halvard. Degrádalos.", "Ascendidos a difuntos. Enhorabuena a todos.", o("kill", "elite", 12), 3),
])
# ============================================================================= MONTAÑAS
P("montanas", [
    (12, "La Jarra de Dorn", "n_dorn", "¡Un Forjado! Mi abuelo contaba que salisteis de aquí. Ayúdame con los saqueadores y te cuento el resto. Y busca mi jarra.", "La jarra no está. La guerra es horrible.", o("kill", "m_saqueador", 14), 2),
    (14, "Ruidos en el Pozo", "n_dorn", "En la Mina del Ahogo pican sin mineros. Baja.", "Están excavando hacia abajo. Ahí abajo no hay hierro. Hay… él.", [o("visit", "montanas:1"), o("kill", "m_trasgo", 16)], 2),
    (16, "Engarces", "n_hilde", "Una piedra bien puesta vale más que un músculo. Ponle una gema a algo.", "Mira cómo brilla. Mira cómo brillas.", o("forge", "engarzar", 1), 2, "anillo"),
    (17, "Las Vetas Vacías", "n_dorn", "Kragh se come la montaña desde dentro. Si se la acaba, nos caemos todos.", "¿Has oído eso? Silencio. Hacía años.", o("dungeon", "d_vetas", 1), 2, "hombreras"),
    (19, "Grilletes", "n_dorn", "Los capataces de Gorrak llevan las llaves colgadas del cuello. El resto lo dejo a tu criterio.", "Ciento doce libres. Uno te ha hecho un dibujo.", [o("kill", "m_capataz", 7), o("event", "montanas", 2)], 2),
    (21, "La Fragua Encendida", "n_hilde", "La Fragua Perdida lleva mil años encendida. Nadie la alimenta. Nadie humano.", "Has apagado un milagro. Era un milagro malísimo.", o("dungeon", "d_fragua", 1), 3, "guantes"),
    (23, "Dos Cerraduras", "n_dorn", "Los Gemelos guardan la escalera real. Discuten mucho; aprovéchalo.", "¿Uno esperó al otro? … Yo también lo haría.", o("dungeon", "d_gemela", 1), 3),
    (25, "¡Esa Corona!", "n_dorn", "Es la hora. Gorrak, su yunque y mi jarra. Por ese orden.", "¡LA JARRA! … y otro trozo de corona negra. Tuyo. La jarra no se toca.", o("boss", "b_gorrak", 1), 3, "arma"),
])
S("montanas", [
    (12, "Munición Ajena", "n_hilde", "Los ballesteros malgastan buen hierro clavándolo en gente. Tráeme sus virotes. Todos.", "Refundidos valdrán para algo útil. Cucharas.", o("kill", "m_ballestero", 12), 1),
    (14, "Techo de Alas", "n_dorn", "Murciélagos en la despensa. Beben cerveza. ¡Cerveza!", "Brindo por ti con lo que queda.", o("kill", "m_murcielago", 20), 2),
    (15, "Mineral de Primera", "n_hilde", "Mena de hierro de la buena, de la que pesa.", "Esto sí. Esto suena.", o("collect", "mena_hierro", 14), 2),
    (17, "Caparazones", "n_pico", "Un caparazón de escarabajo se vende como escudo. Ocho se venden como escudos.", "Hay uno abollado. Lo venderé como antiguo.", o("kill", "m_escarabajo", 10), 2),
    (18, "Contrabando", "n_pico", "Dejé unos cofres por ahí. Bueno, los dejaron por ahí. Ábrelos por mí.", "Mitad para ti. ¿Tercio? Tercio.", o("chest", None, 8), 2),
    (20, "El Yunque", "n_dorn", "En la arena del Yunque probamos a los nuestros. Enséñales cómo se hace.", "El público pedía la cabeza de alguien. Les di una ronda.", o("arena", "a_montanas", 10), 2),
    (21, "Piedra contra Piedra", "n_hilde", "Los núcleos de gólem calientan como el demonio. Necesito dos.", "Uno para la fragua y otro para el baño. No juzgues.", o("collect", "nucleo_golem", 2), 3),
    (22, "Rutas Seguras", "n_pico", "Mis clientes mueren por el camino. Es malo para la fidelidad.", "Han llegado todos vivos. Me piden descuento.", o("event", "montanas", 4), 2),
    (24, "Oficiales de Hierro", "n_dorn", "Gorrak reparte galones a los más bestias. Arráncalos.", "Me haré un cinturón.", o("kill", "elite", 15), 3),
    (25, "Trabajo en Equipo", "n_dorn", "Mi gente dice que nadie forja solo. Baja a una mazmorra con alguien de confianza.", "¿Ves? Medio miedo, doble botín.", o("coop", None, 2), 3),
])
# ============================================================================= DESIERTO
P("desierto", [
    (24, "El Pozo Habla", "n_yasira", "El pozo dijo que vendrías. También dijo que traerías agua. A veces se confunde.", "Los nómadas cenicientos no tienen sombra, ¿te has fijado? La vendieron.", o("kill", "m_nomada", 16), 2),
    (26, "Ciudad Enterrada", "n_yasira", "Bajo la arena hay una ciudad que miraba al cielo. Mira tú también.", "Todos murieron mirando hacia arriba. Todos sonreían.", [o("visit", "desierto:1"), o("kill", "m_vibora", 14)], 2),
    (28, "El Peso de un Corazón", "n_yasira", "El faraón sabe quién vendió el sol. Pregúntale. Con educación o con acero.", "«Lo vendió la primera hija del herrero». ¿Qué herrero?", o("dungeon", "d_piramide", 1), 3, "yelmo"),
    (30, "Runas para el Camino", "n_omar", "La arena se come el filo, no la magia. Encanta algo.", "Ahora corta incluso cuando no quieres.", o("forge", "encantar", 1), 2, "amuleto"),
    (32, "La que Espera Abajo", "n_yasira", "Nahasha bebió del pozo negro. Desde entonces el pozo no habla: sisea.", "Vuelve a hablar. Dice gracias. Y dice «cuidado».", o("dungeon", "d_abismo", 1), 3, "pantalones"),
    (34, "Predicadores", "n_yasira", "El Sol Negro recluta entre los que tienen frío. En un desierto. Son muy buenos.", "Queman lo que aman para que brille un poco. Qué pena más grande.", [o("kill", "m_cultista", 14), o("event", "desierto", 2)], 2),
    (36, "Misa de Fuego", "n_yasira", "Zahir oficia al mediodía. Aquí siempre es mediodía.", "Su dios no contestó. El tuyo tampoco habla mucho, ¿verdad?", o("dungeon", "d_templo_sol", 1), 3),
    (37, "Arrodillarse o No", "n_yasira", "Sekhara lleva la pieza clavada en la frente. Dice que le da visiones. Le da órdenes.", "La tercera. Se atraen entre sí. ¿No la oyes? Tararea.", o("boss", "b_sekhara", 1), 3, "arma"),
])
S("desierto", [
    (24, "Colas Calientes", "n_omar", "La quitina de escorpión no arde. Ideal para guantes. Fatal para el escorpión.", "Todavía se mueve. Mejor, así sé que es fresca.", o("kill", "m_escorpion", 12), 2),
    (26, "Vidrio Solar", "n_omar", "Donde cayó fuego del cielo la arena se hizo vidrio. Tráemelo sin mirarlo mucho.", "Se ve el último día del sol dentro. Dije que no miraras.", o("collect", "vidrio_solar", 8), 2),
    (27, "Aves de Mal Agüero", "n_zeb", "Los buitres saben cuándo muere una caravana. Creo que votan.", "Voto anulado.", o("kill", "m_buitre", 16), 2),
    (29, "El Cuarto Camello", "n_zeb", "Vale. Sí quiero hablar del cuarto camello. Búscalo en el Osario.", "Sabía que no volvería. Era muy independiente.", [o("visit", "desierto:3"), o("chest", None, 5)], 2),
    (30, "Vendas Viejas", "n_yasira", "Las momias caminan porque alguien las llama. Haz que no contesten.", "Descansan. Ha costado más que morirse.", o("kill", "m_momia", 10), 2),
    (31, "Coliseo de Vidrio", "n_omar", "El suelo es de cristal. Si te caes, no te levantes deprisa.", "Diez oleadas y sin un corte. Bueno, uno.", o("arena", "a_desierto", 10), 2),
    (33, "Hogueras que Andan", "n_yasira", "Los elementales son despedidas que nadie dijo. Despídelos.", "Adiós, adiós, adiós.", o("kill", "m_elem_ascuas", 12), 2),
    (34, "Comprar Barato", "n_zeb", "Ayuda a mis caravanas y te vendo a precio de coste. Mi coste.", "He subido el coste.", o("event", "desierto", 4), 2),
    (36, "Hijos del Sol Negro", "n_yasira", "Sus mejores fanáticos llevan máscara de oro. Quítasela.", "Debajo de la máscara había otra máscara.", o("kill", "elite", 18), 3),
    (37, "El Gran Gusano", "n_yasira", "Cuando Khar'Zul sale, todos los pueblos olvidan sus peleas. Únete a la cacería.", "Hoy hemos cenado gusano. Mañana también.", o("world", "w_kharzul", 1), 3),
])
# ============================================================================= PANTANOS
P("pantanos", [
    (36, "Pisa Donde Yo Piso", "n_moira", "La ciénaga concede deseos. Si te pregunta qué quieres, contesta «nada, gracias».", "No le has pedido nada. Le caes fatal.", o("kill", "m_hombre_lagarto", 16), 2),
    (38, "Faroles", "n_moira", "Los faroles de la isla los encienden las comadres. Cada luz, un trato.", "Había uno con tu nombre. Recién encendido.", [o("visit", "pantanos:1"), o("kill", "m_mosquito", 20)], 2),
    (40, "Su Viscosidad", "n_moira", "Gorbag se comió el mapa. Necesitamos el mapa.", "Está… legible. Lávate las manos.", o("dungeon", "d_charca", 1), 3, "botas"),
    (42, "Caldo de Tres", "n_moira", "Las brujas de la ciénaga aprenden de las comadres. Reduce la clase.", "Una me dejó una receta. Lleva «Forjado al gusto».", o("kill", "m_bruja_cienaga", 14), 2),
    (44, "La Casa Torcida", "n_moira", "Hilo, Nudo y Tijera. No aceptes té.", "La primera deseó no morir, la segunda no estar sola, la tercera no olvidar. Mira qué bien.", o("dungeon", "d_casa_torcida", 1), 3, "anillo"),
    (46, "Fusión", "n_cort", "Con esta humedad, dos espadas mediocres no hacen una buena. Tres, sí.", "¡JA! Mírala. Nació del óxido.", o("forge", "fusionar", 1), 3),
    (48, "Marea Alta", "n_moira", "Bajo el agua hay un templo y bajo el templo hay hambre.", "Lo que rezaban allí no era a un dios. Era una lista de la compra.", o("dungeon", "d_templo_sumergido", 1), 3, "pecho"),
    (49, "Cinco Hambres", "n_moira", "Ulgoth se tragó la pieza hace un siglo. Una de las cabezas todavía la mastica.", "Cuatro. Y el pantano ha dejado de preguntar qué quieres. Te tiene miedo.", o("boss", "b_ulgoth", 1), 3, "arma"),
])
S("pantanos", [
    (36, "Ancas", "n_pez", "El pez quiere ancas. Yo no pregunto.", "El pez dice que faltaba sal.", o("kill", "m_sapo", 12), 2),
    (38, "Bajo el Agua", "n_moira", "Las sanguijuelas esperan junto al embarcadero. Haz que esperen en otro sitio.", "Se puede cruzar. De puntillas.", o("kill", "m_sanguijuela", 14), 2),
    (39, "Esporas", "n_cort", "Las esporas pálidas evitan el óxido. También evitan dormir.", "Llevo tres días despierto. ¡Qué bien sueldo!", o("collect", "esporas_palidas", 10), 2),
    (41, "Cánticos", "n_moira", "Los chamanes despiertan a la ciénaga cantando. Desafinan a propósito.", "Silencio. Bendito y húmedo silencio.", o("kill", "m_chaman", 12), 2),
    (42, "Lo que Fue Alguien", "n_moira", "Las Cosas del Pantano pidieron ser fuertes. Que descansen.", "Una llevaba un anillo de boda. Lo he enterrado.", o("kill", "m_cosa", 7), 2),
    (43, "Foso de los Croadores", "n_pez", "El pez ha apostado por ti. Doce oleadas. No le decepciones.", "El pez ha ganado mucho dinero.", o("arena", "a_pantanos", 12), 2),
    (45, "Pescados", "n_moira", "Hay gente enjaulada en los mangles. Los guardan para la cena.", "Uno me ha preguntado si seguía en el menú.", o("event", "pantanos", 4), 2),
    (46, "Tesoro Mojado", "n_pez", "El pez dice que hay cofres. El pez nunca se equivoca. Se equivoca muchísimo.", "¡Acertó! No se lo digas.", o("chest", None, 10), 2),
    (48, "Reyes Pequeños", "n_moira", "Donde muere un monstruo grande, se corona uno mediano.", "Destronados todos.", o("kill", "elite", 20), 3),
    (49, "Ocho Brazos", "n_moira", "El Kraken ha subido. Si suena el cuerno, corre hacia el agua. Hacia, sí.", "Ha perdido tres. Le quedan cinco. Ya vamos mejor.", o("world", "w_kraken", 1), 3),
])
# ============================================================================= CONGELADO
P("congelado", [
    (48, "Moverse o Morir", "n_sigrun", "Aquí el frío es un ejército. Empieza por los soldados.", "Has dejado de temblar por los motivos correctos.", o("kill", "m_escarchado", 16), 2),
    (50, "Invitados de Hielo", "n_sigrun", "En el Salón Helado sigue el baile. Nadie se ha movido en cien años. O eso creo.", "¿Una te ha hecho una reverencia? … Vámonos.", [o("visit", "congelado:1"), o("kill", "m_elem_hielo", 12)], 2),
    (52, "La Última Pieza de Baile", "n_sigrun", "Isolde fue mi reina. Hazlo rápido. Hazlo con respeto.", "Dijo «por fin», ¿verdad? Lo imaginaba.", o("dungeon", "d_palacio", 1), 3, "pecho"),
    (54, "Conjunto", "n_ulf", "¡Un héroe con piezas sueltas parece un mercadillo! ¡Ponte algo épico en cada mano!", "¡Ahora sí! ¡¿Qué?! ¡Que ahora sí!", o("equip", "epica", 4), 3),
    (56, "El Abuelo", "n_sigrun", "Urgamok no es malo. Está solo y tiene mucha fuerza. Es casi peor.", "Me ha regalado una bota. Es izquierda.", o("dungeon", "d_cueva_yeti", 1), 3, "hombreras"),
    (58, "Hechiceras", "n_sigrun", "Las hechiceras cambiaron el corazón por el frío. Devuélveles el cambio.", "Una lloró al final. Lágrimas de verdad, calientes.", [o("kill", "m_hechicera", 12), o("event", "congelado", 2)], 3),
    (60, "Lo que Juró Skoll", "n_sigrun", "Los jarls custodian la entrada al glaciar. Skoll fue mi bisabuelo. No me esperes para cenar.", "Tenía mis ojos, dices. Gracias. De verdad.", o("dungeon", "d_tumulo", 1), 3, "reliquia"),
    (61, "El Invierno en Persona", "n_sigrun", "El Gólem no protege la pieza: ES la pieza. El invierno entero creció alrededor.", "Está deshelando. ¿Oyes las goteras? Es lo más bonito que he oído nunca.", o("boss", "b_golem_invierno", 1), 4, "arma"),
])
S("congelado", [
    (48, "Pieles", "n_inga", "Piel de lobo glacial: abriga, no moja, no muerde. Ya no.", "Suavísima. ¿Ves? No todo es drama.", o("kill", "m_lobo_glacial", 18), 2),
    (50, "Nanas Heladas", "n_sigrun", "Las arpías cantan con la voz de los desaparecidos. No contestes.", "Una cantaba con la mía.", o("kill", "m_arpia", 14), 2),
    (52, "Escarcha Pura", "n_ulf", "¡Para templar! ¡Escarcha! ¡LIMPIA! ¡No como la de Inga!", "¡Perfecta! ¡Me has traído la perfecta!", o("collect", "escarcha_pura", 14), 2),
    (53, "Botas Derechas", "n_inga", "Tengo cuatrocientas botas derechas sin pareja. Abre cofres. Todos.", "Ninguna izquierda. Seguiré buscando.", o("chest", None, 12), 2),
    (54, "Los que No Descansan", "n_sigrun", "Los draugr fueron de los nuestros. Que vuelvan a serlo.", "Te invito a su funeral. Al segundo.", o("kill", "m_draugr", 12), 2),
    (55, "Lago de las Espadas", "n_ulf", "¡Clavadas en el hielo hay cien espadas de cien duelos! ¡Añade la tuya!", "¡No la dejes ahí! ¡Era una forma de hablar!", o("arena", "a_congelado", 12), 3),
    (57, "Yetis", "n_inga", "No te pido que los mates. Te pido que los convenzas. Con el hacha.", "Convencidísimos.", o("kill", "m_yeti", 7), 2),
    (58, "Rescate en la Nieve", "n_sigrun", "Hay exploradores atrapados. Media hora de vida, como mucho.", "Todos. ¡Todos! Dioses, qué día.", o("event", "congelado", 5), 3),
    (60, "Campeones de Hielo", "n_sigrun", "Los mejores guerreros de Isolde siguen de guardia. Relévalos.", "Descansen, soldados.", o("kill", "elite", 22), 3),
    (61, "El Titán", "n_sigrun", "Ymirion camina. Cada paso es una aldea. Reúne a quien puedas.", "Ha retrocedido. El invierno, retrocediendo. Escribe eso.", o("world", "w_ymirion", 1), 3),
])
# ============================================================================= MUERTOS
P("muertos", [
    (60, "Horario de Oficina", "n_aldous", "Entran a las seis, salen a las ocho, no cobran. Si te ven respirar, te contratan.", "Has faltado al trabajo con mucha contundencia.", o("kill", "m_esqueleto", 20), 3),
    (62, "El Decreto", "n_aldous", "En la plaza está clavado el decreto: «Queda prohibido morir». Quítalo.", "Al arrancarlo se han caído cuarenta personas. Sonreían.", [o("visit", "muertos:1"), o("kill", "m_espectro", 16)], 3),
    (64, "Mil Voces", "n_aldous", "Mi mujer está en el osario. En alguna parte. No hace falta que la busques. Solo… que paren.", "Gracias. Ahora sí es silencio. El otro no lo era.", o("dungeon", "d_osario", 1), 3, "pantalones"),
    (66, "Aprendices", "n_aldous", "Los nigromantes menores practican con los vecinos. Suspéndelos a todos.", "Suspensos. Sin recuperación.", o("kill", "m_nigro_menor", 12), 3),
    (68, "Catedral Hacia Abajo", "n_aldous", "Malachar bendijo el decreto. Fui su monaguillo. Le robaba el vino.", "Preguntó por mí. … ¿Lo del vino? ¿Todavía?", o("dungeon", "d_catedral", 1), 3, "amuleto"),
    (70, "Acero para un Rey", "n_greta", "Contra Valdrak no vale «bastante bueno». Llévate algo legendario o llévate flores.", "Eso es un arma. Las flores, para él.", o("equip", "legendaria", 1), 4),
    (72, "Las Doce", "n_aldous", "La Viuda guarda el reloj de la ciudad. Mientras siga siendo medianoche, el rey no puede morir.", "Las doce y un minuto. Me tiemblan las piernas.", o("dungeon", "d_mansion", 1), 3),
    (73, "Se Deroga el Decreto", "n_aldous", "Es la hora de que el rey haga lo que prohibió.", "Todos se han echado a dormir en la calle, donde estaban. Yo… creo que también voy a sentarme un rato. Llévate la pieza. Ha sido un honor.", o("boss", "b_valdrak", 1), 4, "arma"),
])
S("muertos", [
    (60, "Sin Ojos", "n_greta", "Un arquero sin ojos que acierta siempre. Ofende al gremio.", "Ofensa resuelta.", o("kill", "m_esq_arquero", 16), 2),
    (62, "Polvo de Hueso", "n_greta", "El polvo de hueso endurece el acero. No preguntes de quién. Yo no pregunto.", "Es de buena familia. Se nota en el grano.", o("collect", "polvo_hueso", 16), 2),
    (64, "Banquetes", "n_sepult", "Los carroñeros me desentierran la mercancía. ¡Recién puesta!", "Ya puedo enterrar tranquilo.", o("kill", "m_carronero", 18), 2),
    (65, "Cornisas", "n_aldous", "Las gárgolas se mueven cuando no miras. Pues mira.", "Las que quedan me saludan. Qué educadas.", o("kill", "m_gargola", 12), 3),
    (66, "Objetos Perdidos", "n_sepult", "La gente se entierra con cosas buenísimas. Yo solo facilito la circulación.", "Reciclar es amar.", o("chest", None, 14), 2),
    (67, "Plaza de las Ejecuciones", "n_aldous", "Aquí ejecutaban a quien intentaba morirse. Imagínate la confusión.", "El verdugo ha pedido la baja.", o("arena", "a_muertos", 14), 3),
    (69, "Once Voluntarios", "n_greta", "Una abominación son once ataúdes que me deben.", "Con esto cuadro las cuentas.", o("kill", "m_abominacion", 8), 3),
    (70, "Asedio de Medianoche", "n_aldous", "Rodean el Barrio de las Velas todas las noches. Quedo yo. Ayúdame.", "Siguen encendidas. Todas.", o("event", "muertos", 5), 3),
    (72, "La Guardia del Rey", "n_aldous", "La guardia de honor. De mucho honor y poca carne.", "Licenciados.", o("kill", "elite", 25), 3),
    (73, "Cosechador", "n_aldous", "El Segador Colosal no distingue vivos de muertos. En eso es justo.", "Se ha ido con la guadaña mellada. Que se fastidie.", o("world", "w_segador", 1), 3),
])
# ============================================================================= DRAGÓN
P("dragon", [
    (72, "Sin Capa", "n_rowena", "Fui la mejor de la Orden Carmesí. Ahora soy la única. Demuestra que no vienes a arrodillarte.", "No te has arrodillado ni para atarte las botas. Me gustas.", o("kill", "m_draconiano", 20), 3),
    (74, "Puente de Magma", "n_rowena", "El puente está tomado. Los lanceros cargan de tres en tres.", "Dos de esos lanceros me enseñaron a montar. Sigamos.", [o("visit", "dragon:1"), o("kill", "m_draconiano_l", 14)], 3),
    (76, "Madre", "n_rowena", "Vyrmathra puso cien huevos. Cada huevo, un asedio dentro de diez años.", "¿Has dejado uno? … No he oído nada.", o("dungeon", "d_nidal", 1), 4, "yelmo"),
    (78, "Sermones de Fuego", "n_rowena", "Los sacerdotes convencieron a la Orden con palabras. Con palabras no se les va a desconvencer.", "Hablaban de ti en los sermones. «El metal que camina». Desde antes de que nacieras.", [o("kill", "m_sacerdote_dragon", 12), o("event", "dragon", 2)], 3),
    (81, "Cadenas", "n_rowena", "Thuzgar forjó los collares de los dragones. Y los de mi orden, aunque no se vean.", "Tenía planos. De un cuerpo. De metal. Es tu cuerpo, Forjado.", o("dungeon", "d_forja_draconica", 1), 4, "guantes"),
    (83, "Al Límite", "n_brokk", "Tu acero puede dar más. Todos podemos. Llévalo a +10 y hablamos.", "¿Oyes cómo canta? Ya no es un arma. Es un compañero.", o("plus", None, 10), 4),
    (86, "Cien Sillas", "n_rowena", "Caedmon era… Caedmon es mi hermano. Dale lo que quiere: un rival.", "«Dile que la capa le sentaba mejor a ella». Idiota. Idiota hasta el final.", o("dungeon", "d_salon_carmesi", 1), 4, "hombreras"),
    (87, "El Tirano", "n_rowena", "Mil años de siesta. Vamos a despertarlo mal.", "Dijo algo al caer. «Vharn os hizo a TODOS, incluida ella». ¿A quién, Forjado? ¿A quién hizo?", o("boss", "b_dragon_infernal", 1), 4, "arma"),
])
S("dragon", [
    (72, "Escamas", "n_lira", "Escamas de dragón. Pequeñas, grandes, con dueño o sin dueño.", "Esta todavía tiene dueño. Lo pongo en la etiqueta.", o("collect", "escama_draconica", 14), 3),
    (74, "Baño Caliente", "n_brokk", "Salamandras en mi foso de temple. Se creen que es un balneario.", "Desalojadas.", o("kill", "m_salamandra", 16), 3),
    (76, "Guardería", "n_lira", "Las crías me han quemado el puesto cuatro veces. CUATRO.", "Una me sigue. Le he puesto nombre. Ayuda.", o("kill", "m_cria", 14), 3),
    (78, "Corazones Calientes", "n_brokk", "El núcleo de un guardián de magma da para una semana de fragua.", "O para una explosión preciosa.", o("kill", "m_guardian_magma", 8), 3),
    (79, "Traidores", "n_rowena", "Eran mis hermanos de armas. Que no lo sean del dragón ni un día más.", "Diré sus nombres esta noche. Quédate, si quieres.", o("kill", "m_caballero_carmesi", 12), 3),
    (80, "Caldera del Campeón", "n_rowena", "En la caldera entrenábamos sobre lava. Las normas de seguridad eran «no te caigas».", "Nadie duraba quince oleadas. Nadie.", o("arena", "a_dragon", 15), 3),
    (81, "Oro de Dragón", "n_lira", "Hay un dicho: «lo que es del dragón, es del dragón». Es un dicho del dragón.", "Mitad y mitad. ¡Es broma! Es broma. ¿No?", o("chest", None, 16), 3),
    (84, "Máquinas de Asedio", "n_rowena", "Apuntan hacia fuera. Al mundo. Reviéntalas.", "El mundo te debe una. No se lo cuentes, se acostumbra.", o("event", "dragon", 5), 3),
    (86, "Plana Mayor", "n_rowena", "Los oficiales llevan galones de escama. Colecciono galones.", "Me faltan dos para el juego completo.", o("kill", "elite", 28), 4),
    (87, "La Montaña Despierta", "n_brokk", "Vulkanor late debajo de nosotros. Cuando se levante, hará falta algo más que cubos de agua.", "Se ha vuelto a dormir. Baja la voz.", o("world", "w_vulkanor", 1), 4),
])
# ============================================================================= ECLIPSE
P("eclipse", [
    (86, "El que Te Hizo", "n_eco", "Hola, hijo. O hija. O martillo. No recuerdo qué estaba haciendo cuando te hice; estaba llorando.", "Caminas bien. Pesas bien. Me alegro mucho de verte.", o("kill", "m_acolito", 18), 3),
    (88, "Escalera Rota", "n_eco", "Nyxar fue la primera. Le puse el sol en la frente para que no tuviera miedo de noche.", "Quiso saber qué había detrás del sol. Yo le dije que nada. Fue la peor mentira de mi vida.", [o("visit", "eclipse:1"), o("kill", "m_sombra", 22)], 4),
    (90, "La Página Arrancada", "n_eco", "El Bibliotecario busca una página. Dice cómo se desforja a un dios. La arranqué yo.", "Ahora la tienes tú. No la leas en voz alta.", o("dungeon", "d_biblioteca", 1), 4, "reliquia"),
    (92, "Ojos Abiertos", "n_eco", "Los Ojos ven para ella. Déjala a ciegas.", "Ha dejado de cantar. ¿Te habías dado cuenta de que cantaba?", [o("kill", "m_ojo", 14), o("event", "eclipse", 2)], 4),
    (94, "El que se Quedó", "n_eco", "Serafel se quedó a cuidarla cuando todos se fueron. Mira qué le ha hecho cuidar.", "Le dije que lo sentía. Creo que me ha oído.", o("dungeon", "d_cielo_roto", 1), 4, "botas"),
    (96, "Forja Primera", "n_ascua", "Para lo que viene necesitas metal que no exista. Vamos a hacer que exista.", "Ahora sí. Ahora parece que vas a ganar.", o("equip", "legendaria", 5), 4),
    (98, "La Hora Exacta", "n_eco", "Los Heraldos saben la hora de la Totalidad. Hazlos llegar tarde.", "Queda un anillo de luz. Uno. Es suficiente para herrar un mundo.", o("dungeon", "d_observatorio", 1), 4, "amuleto"),
    (99, "La Corona Negra", "n_eco", "No te pido que la mates. Te pido que la despiertes. Si las dos cosas son la misma… lo sabré cuando vuelvas a encender el cielo.", "Amanece. … Amanece. Mira. Míralo. Lo has hecho tú. Los dos lo habéis hecho. Gracias, Forjado. Ahora ve: el mundo es muy grande y está despierto, y aún le quedan sombras.", o("boss", "b_nyxar", 1), 5, "arma"),
])
S("eclipse", [
    (86, "Chispas", "n_ascua", "Ángeles caídos. Tenían buen acero antes de caer. Recupéralo.", "Mellado por la soberbia. Se arregla.", o("kill", "m_angel_caido", 12), 3),
    (88, "Seda del Vacío", "n_ascua", "La seda del vacío no arde, no pesa, no existe del todo. Diez ovillos.", "¿Había diez? Cuento once. Cuento nueve.", o("collect", "seda_vacio", 10), 3),
    (90, "Filos que Aún No Han Golpeado", "n_eco", "Las Hojas del Vacío ya te han matado en algún futuro. Quítales el futuro.", "Has cambiado el final de tres historias. Todas tuyas.", o("kill", "m_hoja_vacio", 16), 4),
    (91, "Obsidiana", "n_ascua", "Los centinelas son espejos con piernas. Rómpelos: siete años de suerte, invertida.", "Llevamos un milenio de mala suerte. No se nota.", o("kill", "m_centinela", 8), 4),
    (92, "El Umbral", "n_eco", "La última arena no la construyó nadie. Se abrió.", "Dieciocho. Yo aposté por doce. Perdona.", o("arena", "a_eclipse", 18), 4),
    (93, "Recuerdos en Venta", "n_vacio", "Tráeme cofres. Te doy olvidos.", "¿Quién eras? Ah. El de los cofres.", o("chest", None, 18), 3),
    (94, "Proclamas", "n_eco", "Los heraldos menores anuncian tu muerte cada mañana. Corrígelos.", "Han publicado una rectificación.", o("kill", "m_heraldo_menor", 9), 4),
    (95, "Rituales de Penumbra", "n_eco", "Cada ritual estira el eclipse un minuto. Recorta.", "Nueve minutos de sol. Los guardaré.", o("event", "eclipse", 6), 4),
    (97, "Los Mejores de Ella", "n_eco", "Sus campeones llevan un trozo de corona en el pecho. Como tú. Cuidado.", "Ganaste porque dudaste. Ellos ya no saben.", o("kill", "elite", 32), 4),
    (99, "Lo que Mordió el Cielo", "n_eco", "El Devorador tiene hambre de nuevo. Que muerda acero.", "Ha escupido un sol pequeñito. ¿Lo quieres?", o("world", "w_devorador", 1), 4),
])

# ============================================================================= DIARIAS (se eligen 5 al día según nivel; 1 siempre cooperativa)
DIARIAS = [
    ("di_matar", "Caza Mayor", "Derrota a {n} enemigos.", o("kill", "any", 60)),
    ("di_elites", "Cabezas de Cartel", "Derrota a {n} enemigos de élite.", o("kill", "elite", 6)),
    ("di_bestias", "Control de Plagas", "Derrota a {n} bestias.", o("kill", "fam:bestia", 25)),
    ("di_muertos", "Descanso Merecido", "Derrota a {n} no-muertos.", o("kill", "fam:no-muerto", 25)),
    ("di_humanos", "Se Busca", "Derrota a {n} humanoides.", o("kill", "fam:humanoide", 25)),
    ("di_mazmorra", "Bajo Tierra", "Completa {n} mazmorra.", o("dungeon", "any", 1)),
    ("di_mazmorra2", "Doble Turno", "Completa {n} mazmorras.", o("dungeon", "any", 2)),
    ("di_jefe", "Cita con un Gigante", "Derrota a {n} jefe de región.", o("boss", "kind:region", 1)),
    ("di_arena", "Pan y Circo", "Supera {n} oleadas de arena.", o("wave", "any", 10)),
    ("di_cofres", "Manos Largas", "Abre {n} cofres.", o("chest", None, 6)),
    ("di_sucesos", "Buen Samaritano", "Completa {n} sucesos del mundo.", o("event", "any", 2)),
    ("di_nodos", "Recolectar", "Recolecta {n} vetas o plantas.", o("node", "any", 10)),
    ("di_forja", "Chispas", "Mejora {n} objetos en la forja.", o("forge", "mejorar", 3)),
    ("di_desguace", "Chatarrero", "Desguaza {n} objetos.", o("forge", "desguazar", 10)),
    ("di_encantar", "Tinta y Runas", "Encanta {n} objeto.", o("forge", "encantar", 1)),
    ("di_coop", "Mejor Juntos", "Completa {n} actividad con otro jugador.", o("coop", None, 1)),
    ("di_coop2", "Hermandad", "Completa {n} actividades en grupo.", o("coop", None, 2)),
    ("di_pvp", "Honor", "Libra {n} combates de honor.", o("pvp", "play", 2)),
    ("di_pvpw", "Gloria", "Gana {n} combate de honor.", o("pvp", "win", 1)),
    ("di_quiebre", "Rompeguardias", "Rompe la guardia de {n} enemigos.", o("stat", "quiebres", 6)),
    ("di_esquiva", "Paso de Baile", "Esquiva {n} ataques en el último instante.", o("stat", "esquivas_perfectas", 8)),
    ("di_criticos", "Puntería", "Asesta {n} golpes críticos.", o("stat", "criticos", 120)),
    ("di_oro", "Bolsillos Llenos", "Consigue {n} de oro.", o("stat", "oro", 3000)),
    ("di_mundial", "Llamada a las Armas", "Lucha contra {n} jefe mundial.", o("world", "any", 1)),
    ("di_gremio", "Por el Estandarte", "Aporta {n} puntos a tu gremio.", o("guild", "puntos", 50)),
    ("di_abismo", "Mirar Abajo", "Supera {n} pisos de la Fosa Infinita.", o("abyss", None, 3)),
    ("di_caidos", "Mano Amiga", "Reanima a {n} aliado.", o("stat", "reanimar", 1)),
    ("di_dificil", "Sin Red", "Completa {n} mazmorra en Difícil o superior.", o("dungeon", "any", 1, diff=1)),
]
DIARIAS = [{"id": a, "name": b, "text": c, "obj": d} for a, b, c, d in DIARIAS]

SEMANALES = [
    ("se_mazmorras", "Espeleología", "Completa {n} mazmorras.", o("dungeon", "any", 12)),
    ("se_jefes", "Cazagigantes", "Derrota a {n} jefes.", o("boss", "any", 15)),
    ("se_mundial", "Alianza de Ardehm", "Participa en {n} jefes mundiales.", o("world", "any", 3)),
    ("se_elites", "Lista Negra", "Derrota a {n} enemigos de élite.", o("kill", "elite", 60)),
    ("se_matar", "Marea Baja", "Derrota a {n} enemigos.", o("kill", "any", 600)),
    ("se_coop", "Compañía de Armas", "Completa {n} actividades en grupo.", o("coop", None, 8)),
    ("se_pvp", "Temporada de Duelos", "Gana {n} combates de honor.", o("pvp", "win", 6)),
    ("se_arena", "El Público Ruge", "Supera {n} oleadas de arena.", o("wave", "any", 60)),
    ("se_abismo", "Descenso", "Supera {n} pisos de la Fosa Infinita.", o("abyss", None, 15)),
    ("se_forja", "Maestro Herrero", "Mejora {n} objetos con éxito.", o("forge", "mejorar", 15)),
    ("se_fusion", "Tres en Uno", "Fusiona {n} objetos.", o("forge", "fusionar", 3)),
    ("se_cofres", "Coleccionista", "Abre {n} cofres.", o("chest", None, 40)),
    ("se_sucesos", "Alguacil", "Completa {n} sucesos del mundo.", o("event", "any", 12)),
    ("se_diarias", "Constancia", "Completa {n} misiones diarias.", o("daily", None, 20)),
    ("se_dificil", "Sangre Fría", "Completa {n} mazmorras en Pesadilla o superior.", o("dungeon", "any", 4, diff=2)),
    ("se_gremio", "Pilar del Gremio", "Aporta {n} puntos a tu gremio.", o("guild", "puntos", 400)),
]
SEMANALES = [{"id": a, "name": b, "text": c, "obj": d} for a, b, c, d in SEMANALES]

# Misiones colectivas de gremio (progreso de todos los miembros durante la semana)
GREMIO = [
    ("gr_matar", "Guerra Total", "Entre todos, derrotad a {n} enemigos.", o("kill", "any", 4000), 1),
    ("gr_elites", "Trofeos para el Salón", "Entre todos, derrotad a {n} élites.", o("kill", "elite", 350), 1),
    ("gr_mazmorras", "Cartógrafos de lo Profundo", "Entre todos, completad {n} mazmorras.", o("dungeon", "any", 60), 1),
    ("gr_jefes", "Cuernos en la Pared", "Entre todos, derrotad a {n} jefes.", o("boss", "any", 80), 1),
    ("gr_mundial", "Estandarte al Frente", "Entre todos, participad en {n} jefes mundiales.", o("world", "any", 25), 2),
    ("gr_pvp", "Honor del Gremio", "Entre todos, ganad {n} combates de honor.", o("pvp", "win", 30), 2),
    ("gr_abismo", "Sin Fondo", "Entre todos, superad {n} pisos de la Fosa Infinita.", o("abyss", None, 120), 2),
    ("gr_coop", "Uno para Todos", "Entre todos, completad {n} actividades en grupo.", o("coop", None, 70), 2),
    ("gr_forja", "Fragua Común", "Entre todos, mejorad {n} objetos.", o("forge", "mejorar", 150), 1),
    ("gr_sucesos", "Protectores", "Entre todos, completad {n} sucesos.", o("event", "any", 100), 1),
    ("gr_gremiojefe", "Asalto al Coloso", "Infligid daño {n} veces al jefe del gremio.", o("guildboss", None, 30), 1),
    ("gr_pesadilla", "Élite del Gremio", "Entre todos, completad {n} mazmorras en Pesadilla o superior.", o("dungeon", "any", 25, diff=2), 3),
]
GREMIO = [{"id": a, "name": b, "text": c, "obj": d, "tier": t} for a, b, c, d, t in GREMIO]
