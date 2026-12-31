"""Bestiario: enemigos normales, élites y sus modificadores."""
from dsl import *
from clases import al

ENEMIGOS = []


def A(id, name, pasos, cast=0.45, rec=0.5, cd=2.0, rng=2.0, w=10, min=None, anim="atk1", tele=True, **kw):
    """Ataque de enemigo. cast = aviso previo (s), rng/min = distancia de uso, w = peso de elección."""
    a = accion(id, name, pasos, cd=cd, cast=cast, rec=rec, rng=rng, anim=anim, aim=kw.pop("aim", "target"), **kw)
    a["w"] = w
    if min:
        a["min"] = min
    if tele:
        a["tele"] = True
    return a


def M(id, name, reg, fam, model, ai, hp, atk, ms, r, attacks, lore, **kw):
    d = {"id": id, "name": name, "reg": reg, "fam": fam, "model": model, "ai": ai, "hp": hp, "atk": atk, "ms": ms, "r": r,
         "attacks": attacks, "lore": lore}
    d.update(kw)
    ENEMIGOS.append(d)


# =============================================================================== BOSQUE DE LOS CONDENADOS
M("m_lobo", "Lobo Maldito", "bosque", "bestia", "lobo", "swarm", 0.75, 0.9, 5.6, 0.55, [
    A("lobo_m", "Dentellada", [arco(1.9, 80, 1.0)], cast=0.32, cd=1.4, rng=1.8, anim="bite", tele=False),
    A("lobo_s", "Salto a la Yugular", [embestida(6, 18, 1.5, 1.2, st=st("sangrado", 4))], cast=0.6, cd=6, rng=7, min=3, w=14, anim="charge")],
  "La luna de cobre les quitó el sueño. Desde entonces solo saben correr y morder.", weak=["fue"], pack=[3, 5])
M("m_condenado", "Condenado Errante", "bosque", "no-muerto", "condenado", "melee", 1.1, 1.0, 2.7, 0.5, [
    A("cond_g", "Manotazo", [arco(2.1, 100, 1.0)], cast=0.5, cd=1.8, rng=1.9, anim="zombie_a", tele=False),
    A("cond_a", "Abrazo Desesperado", [arco(2.4, 70, 1.4, st=st("enraizado", 1.0))], cast=0.85, cd=8, rng=2.2, w=6, anim="zombie_b")],
  "Entraron buscando leña. El bosque se quedó con el nombre y dejó el resto.", weak=["fue", "luz"], pack=[3, 6])
M("m_ahorcado", "Arquero Ahorcado", "bosque", "no-muerto", "ahorcado", "ranged", 0.7, 1.0, 3.2, 0.45, [
    A("ahor_f", "Flecha Podrida", [proy(1.0, spd=15, rng=14, st=st("veneno", 4, 0.3))], cast=0.6, cd=2.1, rng=12, anim="bow_a", tele=False),
    A("ahor_l", "Lluvia de la Horca", [circulo(2.2, 1.5, o="target", at=0.9, el="nat")], cast=0.4, cd=8, rng=13, w=6, anim="bow_up")],
  "Siguen colgando incluso cuando caminan: mira cómo se balancean.", weak=["fue", "luz"], pref=9)
M("m_arana", "Araña Tejedora", "bosque", "bestia", "arana", "melee", 0.9, 0.95, 4.4, 0.7, [
    A("aran_m", "Mordedura", [arco(2.0, 80, 0.9, st=st("veneno", 5))], cast=0.35, cd=1.6, rng=1.9, anim="bite", tele=False),
    A("aran_r", "Red Pegajosa", [proy(0.3, spd=12, rng=11, w=0.7, st=st("enraizado", 1.6))], cast=0.6, cd=7, rng=10, min=3, w=12, anim="cast_a")],
  "Teje de noche. Al alba, el bosque entero cuelga de un solo hilo.", weak=["fue"], res={"nat": 40}, pack=[2, 4])
M("m_bruja_zarzal", "Bruja del Zarzal", "bosque", "humanoide", "bruja", "caster", 0.85, 1.15, 3.0, 0.45, [
    A("bruz_e", "Espinas Voraces", [linea(9, 1.6, 1.5, el="nat", st=st("sangrado", 4))], cast=0.8, cd=3.2, rng=9, anim="cast_a"),
    A("bruz_z", "Zarzal", [zona(2.6, 6, 0.45, tick=0.5, el="nat", o="target", st=st("ralentizado", 1))], cast=0.6, cd=9, rng=11, w=8, anim="cast_aoe"),
    A("bruz_h", "Savia Negra", [cura(18, to="allies", r=9)], cast=0.9, cd=12, rng=14, w=7, anim="channel", tele=False, use="ally_hurt")],
  "Firmó un pacto con las raíces. Las raíces no leyeron la letra pequeña.", weak=["fue"], pref=8)
M("m_ent", "Ent Corrompido", "bosque", "planta", "ent", "melee", 3.0, 1.35, 2.3, 1.1, [
    A("ent_b", "Barrido de Ramas", [arco(3.6, 140, 1.2, kb=1.5)], cast=0.75, cd=2.6, rng=3.2, anim="2h_a"),
    A("ent_r", "Raíces Estranguladoras", [circulo(2.4, 1.3, o="target", at=0.8, el="nat", st=st("enraizado", 1.8))], cast=0.6, cd=8, rng=10, w=10, anim="slam")],
  "Recuerda a cada leñador. Con nombre y con hacha.", weak=["fue"], res={"nat": 60, "fis": 15}, brk=1.6, big=True)
M("m_fatuo", "Fuego Fatuo", "bosque", "elemental", "fatuo", "bomber", 0.45, 1.3, 4.8, 0.4, [
    A("fat_x", "Estallido Espectral", [circulo(3.0, 2.2, el="som", kb=1.5), paso("die")], cast=0.9, cd=9, rng=1.8, anim="buff"),
    A("fat_c", "Chispa Errante", [proy(0.8, spd=9, rng=10, el="som", home=2.2)], cast=0.5, cd=3.0, rng=9, min=3, w=6, anim="cast_a", tele=False)],
  "Prometen el camino a casa. Técnicamente, no mienten.", weak=["luz"], res={"fis": 40}, fly=True, pack=[2, 4])

# =============================================================================== MONTAÑAS DE HIERRO
M("m_saqueador", "Saqueador de Hierro", "montanas", "humanoide", "saqueador", "melee", 1.05, 1.05, 4.0, 0.5, [
    A("saq_t", "Hachazo", [arco(2.2, 100, 1.0)], cast=0.42, cd=1.6, rng=2.0, anim="1h_a", tele=False),
    A("saq_g", "Golpe Rompeyelmos", [arco(2.5, 80, 1.9, st=st("armadura_rota", 6))], cast=0.8, cd=7, rng=2.3, w=9, anim="1h_slam")],
  "Gorrak paga en hierro. El hierro se paga en sangre. La cuenta cuadra.", pack=[3, 5])
M("m_ballestero", "Ballestero de la Mina", "montanas", "humanoide", "ballestero", "ranged", 0.75, 1.1, 3.4, 0.45, [
    A("bal_v", "Virote Pesado", [proy(1.25, spd=20, rng=15, pierce=1)], cast=0.75, cd=2.4, rng=13, anim="point"),
    A("bal_x", "Virote Explosivo", [proy(0.6, spd=14, rng=14, ex=[circulo(2.4, 1.4, el="fue")])], cast=0.9, cd=8, rng=13, min=4, w=7, anim="point")],
  "Un tiro, una paga. Nunca cuenta los tiros fallados porque no los hay.", pref=10)
M("m_trasgo", "Trasgo Zapador", "montanas", "humanoide", "trasgo", "swarm", 0.55, 0.95, 4.9, 0.4, [
    A("tras_p", "Picazo", [arco(1.7, 80, 0.9)], cast=0.3, cd=1.2, rng=1.6, anim="stab", tele=False),
    A("tras_b", "¡Bomba va!", [circulo(2.3, 1.7, o="target", at=1.2, el="fue", kb=1.0)], cast=0.35, cd=6, rng=9, min=2.5, w=14, anim="throw")],
  "Miden el éxito de una voladura por las cejas que les quedan.", weak=["hie"], pack=[4, 7])
M("m_golem_mena", "Gólem de Mena", "montanas", "constructo", "golem_piedra", "melee", 3.6, 1.4, 2.2, 1.15, [
    A("gmen_p", "Puñetazo de Mena", [arco(3.2, 100, 1.4, kb=1.2)], cast=0.8, cd=2.6, rng=2.9, anim="1h_slam"),
    A("gmen_s", "Pisotón", [circulo(4.2, 1.6, st=st("aturdido", 0.7))], cast=1.1, cd=8, rng=3.6, w=9, anim="slam"),
    A("gmen_r", "Pedrada", [proy(1.6, spd=13, rng=14, w=0.9, kb=1.5)], cast=0.9, cd=7, rng=13, min=5, w=9, anim="throw")],
  "La montaña aprendió a caminar para que dejaran de picarla.", weak=["ray"], res={"fis": 25, "nat": 50, "som": 20}, brk=1.8, big=True)
M("m_murcielago", "Murciélago de Caverna", "montanas", "bestia", "murcielago", "swarm", 0.4, 0.8, 5.8, 0.4, [
    A("mur_m", "Mordisco Sediento", [arco(1.7, 80, 0.8, leech=60)], cast=0.25, cd=1.3, rng=1.6, anim="bite", tele=False),
    A("mur_c", "Chillido", [arco(5, 50, 0.6, st=st("cegado", 2.5))], cast=0.7, cd=9, rng=4.5, w=7, anim="shout")],
  "Viven del eco. Si gritas, los estás invitando a cenar.", weak=["luz"], fly=True, pack=[4, 7])
M("m_capataz", "Capataz Esclavista", "montanas", "humanoide", "capataz", "support", 1.6, 1.2, 3.4, 0.6, [
    A("cap_l", "Latigazo", [linea(6, 1.0, 1.2, st=st("ralentizado", 2))], cast=0.55, cd=2.4, rng=5.5, anim="1h_a"),
    A("cap_o", "¡Más Rápido!", [buff("frenesi", 8, to="allies", r=10, n=3)], cast=0.8, cd=12, rng=14, w=12, anim="shout", tele=False, use="allies"),
    A("cap_g", "Gancho", [linea(8, 0.9, 1.0, pull=5)], cast=0.8, cd=9, rng=8, min=3.5, w=8, anim="throw")],
  "Tiene tres llaves. Ninguna abre los grilletes.", brk=1.3)
M("m_escarabajo", "Escarabajo Acorazado", "montanas", "bestia", "escarabajo", "charger", 1.7, 1.15, 3.2, 0.8, [
    A("esca_m", "Mandíbulas", [arco(2.2, 80, 1.1)], cast=0.45, cd=1.8, rng=2.0, anim="bite", tele=False),
    A("esca_c", "Carga Blindada", [embestida(9, 15, 1.8, 1.6, kb=2.0)], cast=0.9, cd=6, rng=9, min=3.5, w=14, anim="charge")],
  "Su caparazón vale más que tu armadura. Él lo sabe.", weak=["ray"], res={"fis": 20}, front=45, brk=1.3, pack=[1, 3])

# =============================================================================== DESIERTO DE LAS CENIZAS
M("m_escorpion", "Escorpión Brasa", "desierto", "bestia", "escorpion", "melee", 1.4, 1.1, 3.8, 0.8, [
    A("esco_p", "Pinza", [arco(2.2, 90, 1.0)], cast=0.38, cd=1.6, rng=2.0, anim="bite", tele=False),
    A("esco_a", "Aguijón Ardiente", [linea(4.5, 1.0, 1.7, el="fue", st=st("quemadura", 4, n=2))], cast=0.75, cd=6, rng=4.2, w=11, anim="stab")],
  "Duerme bajo la ceniza todavía caliente. Pisa donde pise la caravana.", weak=["hie"], res={"fue": 50}, pack=[2, 3])
M("m_nomada", "Nómada Ceniciento", "desierto", "humanoide", "nomada", "melee", 0.95, 1.1, 4.5, 0.45, [
    A("nom_c", "Cimitarra", [arco(2.2, 110, 0.75), arco(2.2, 110, 0.75, at=0.25)], cast=0.4, cd=1.8, rng=2.0, anim="dual_a", tele=False),
    A("nom_t", "Danza de Polvo", [parpadeo(5, tgt="behind"), arco(2.4, 120, 1.5, at=0.35)], cast=0.5, cd=7, rng=8, min=2.5, w=10, anim="vanish")],
  "Perdieron la sombra la tarde del eclipse y desde entonces la buscan en los demás.", pack=[3, 5])
M("m_cultista", "Cultista del Sol Negro", "desierto", "humanoide", "cultista", "caster", 0.8, 1.2, 3.1, 0.45, [
    A("cult_b", "Orbe Solar", [proy(1.2, spd=11, rng=14, w=0.6, el="fue")], cast=0.7, cd=2.4, rng=12, anim="cast_a", tele=False),
    A("cult_p", "Pilar de Llamas", [circulo(2.2, 2.0, o="target", at=1.0, el="fue", st=st("quemadura", 4))], cast=0.5, cd=6, rng=12, w=11, anim="cast_aoe"),
    A("cult_s", "Sacrificio", [buff("fortaleza", 8, to="allies", r=8), cura(10, to="allies", r=8)], cast=1.0, cd=14, rng=12, w=6, anim="channel", tele=False, use="allies")],
  "Miran al sol hasta que el sol les devuelve la mirada.", weak=["hie"], pref=9)
M("m_elem_ascuas", "Elemental de Ascuas", "desierto", "elemental", "elemental_fuego", "melee", 1.3, 1.15, 3.6, 0.7, [
    A("elea_g", "Zarpazo Ígneo", [arco(2.4, 110, 1.1, el="fue", st=st("quemadura", 3, 0.5))], cast=0.45, cd=1.8, rng=2.2, anim="1h_a", tele=False),
    A("elea_n", "Nova de Ascuas", [circulo(4.0, 1.7, el="fue", kb=1.0)], cast=1.0, cd=7, rng=3.4, w=9, anim="ascend")],
  "Lo que queda de una hoguera cuando nadie se despide de ella.", weak=["hie"], res={"fue": 80, "nat": 30}, on=[al("muerte_propia", [zona(2.4, 4, 0.5, el="fue")])])
M("m_vibora", "Víbora de Arena", "desierto", "bestia", "vibora", "ambush", 0.8, 1.05, 4.2, 0.5, [
    A("vib_m", "Mordedura Tóxica", [arco(2.2, 70, 1.0, st=st("veneno", 6, n=2))], cast=0.35, cd=1.6, rng=2.0, anim="bite", tele=False),
    A("vib_e", "Escupitajo", [proy(0.9, spd=13, rng=11, el="nat", ex=[zona(1.6, 4, 0.3, el="nat")])], cast=0.6, cd=5, rng=10, min=3, w=10, anim="cast_a")],
  "No se esconde de ti. Se esconde del calor. Tú solo pasabas.", weak=["hie"], res={"nat": 50}, hid=5.5, pack=[2, 4])
M("m_momia", "Momia de Ceniza", "desierto", "no-muerto", "momia", "melee", 1.9, 1.2, 2.6, 0.55, [
    A("mom_g", "Mazazo Vendado", [arco(2.3, 100, 1.2, st=st("maldicion", 5, 0.4))], cast=0.6, cd=2.0, rng=2.1, anim="zombie_a", tele=False),
    A("mom_v", "Vendas Vivientes", [linea(8, 1.0, 0.9, pull=6, st=st("enraizado", 0.8))], cast=0.8, cd=8, rng=8, min=3, w=9, anim="throw"),
    A("mom_p", "Aliento de Tumba", [arco(5, 55, 1.6, el="som")], cast=0.95, cd=9, rng=4.5, w=7, anim="breath")],
  "Sirvió al faraón en vida. El contrato no especificaba cuál.", weak=["fue"], res={"som": 40, "nat": 40}, brk=1.3)
M("m_buitre", "Buitre Carroñero", "desierto", "bestia", "buitre", "flyer", 0.6, 1.0, 5.4, 0.5, [
    A("bui_p", "Picado", [embestida(9, 20, 1.4, 1.2)], cast=0.6, cd=3.4, rng=9, min=2, w=14, anim="charge"),
    A("bui_g", "Garras", [arco(1.9, 90, 0.9)], cast=0.35, cd=1.5, rng=1.8, anim="bite", tele=False)],
  "Llegan antes que la muerte y se van después que los herederos.", weak=["ray"], fly=True, pack=[3, 4])

# =============================================================================== PANTANOS OSCUROS
M("m_hombre_lagarto", "Hombre-Lagarto", "pantanos", "humanoide", "hombre_lagarto", "melee", 1.15, 1.1, 4.0, 0.5, [
    A("hlag_l", "Lanzazo", [linea(3.4, 0.9, 1.1)], cast=0.42, cd=1.7, rng=3.0, anim="thrust", tele=False),
    A("hlag_c", "Coletazo", [circulo(2.6, 1.3, kb=1.6)], cast=0.65, cd=6, rng=2.3, w=9, anim="spin"),
    A("hlag_j", "Jabalina", [proy(1.2, spd=18, rng=13)], cast=0.6, cd=6, rng=12, min=5, w=9, anim="throw")],
  "Cuentan los años por mudas de piel. El jefe lleva cuarenta.", weak=["hie"], res={"nat": 30}, pack=[3, 5])
M("m_sapo", "Sapo Hinchado", "pantanos", "bestia", "sapo", "melee", 1.6, 1.0, 2.8, 0.8, [
    A("sap_l", "Lengüetazo", [linea(6, 0.8, 0.9, pull=4)], cast=0.5, cd=3.2, rng=5.5, anim="bite"),
    A("sap_s", "Salto Aplastante", [salto(7, 0.7), circulo(2.6, 1.6, at=0.7, kb=1.0)], cast=0.6, cd=6, rng=7, min=2.5, w=12, anim="leap", aim="point")],
  "Se hincha cuando tiene miedo. También cuando tiene hambre. Casi siempre es lo segundo.", weak=["ray"], on=[al("muerte_propia", [circulo(3.0, 1.5, el="nat", at=0.7, st=st("veneno", 6, n=2))])])
M("m_chaman", "Chamán del Cieno", "pantanos", "humanoide", "chaman", "support", 0.9, 1.15, 3.1, 0.5, [
    A("cha_r", "Rayo Verde", [proy(1.1, spd=13, rng=13, el="nat")], cast=0.6, cd=2.2, rng=12, anim="cast_a", tele=False),
    A("cha_c", "Cántico de Marea", [cura(20, to="lowest", r=12)], cast=1.2, cd=8, rng=14, w=16, anim="channel", tele=False, use="ally_hurt"),
    A("cha_t", "Tótem de Cieno", [invoca("m_totem_cieno", 1, 20, max=1)], cast=1.0, cd=16, rng=14, w=8, anim="plant", tele=False)],
  "Habla con el pantano. Lo inquietante es que el pantano contesta.", weak=["fue"], res={"nat": 50}, pref=9)
M("m_totem_cieno", "Tótem de Cieno", "pantanos", "constructo", "totem", "turret", 0.7, 0.7, 0, 0.5, [
    A("tcie_p", "Pulso Tóxico", [circulo(4.5, 0.7, el="nat", st=st("veneno", 4))], cast=0.8, cd=2.6, rng=4.2, anim="buff")],
  "Tres caras talladas. Solo dos miran hacia ti.", weak=["fue"], res={"nat": 90}, xp=0.2, noloot=True, sub=True)
M("m_sanguijuela", "Sanguijuela Gigante", "pantanos", "bestia", "sanguijuela", "ambush", 1.2, 1.1, 3.4, 0.6, [
    A("san_m", "Succión", [arco(2.0, 70, 1.1, leech=120)], cast=0.45, cd=1.8, rng=1.9, anim="bite", tele=False),
    A("san_e", "Tragar", [linea(4, 1.4, 1.8, st=st("sangrado", 6, n=2))], cast=0.85, cd=7, rng=3.6, w=9, anim="charge")],
  "Bajo el agua, todas las ramas parecen ramas.", weak=["fue"], res={"nat": 30}, hid=5.0, pack=[2, 3])
M("m_cosa", "Cosa del Pantano", "pantanos", "planta", "cosa_pantano", "melee", 3.2, 1.35, 2.4, 1.1, [
    A("cosa_b", "Brazada de Lodo", [arco(3.4, 130, 1.3, st=st("ralentizado", 2))], cast=0.75, cd=2.4, rng=3.0, anim="2h_a"),
    A("cosa_l", "Lodazal", [zona(3.4, 7, 0.4, tick=0.5, el="nat", o="target", st=st("ralentizado", 1))], cast=0.7, cd=9, rng=9, w=8, anim="slam"),
    A("cosa_r", "Regenerarse", [cura(14)], cast=1.6, cd=16, rng=14, w=8, anim="channel", tele=False, use="self_hurt")],
  "Nadie sabe qué fue. Él tampoco, y le duele.", weak=["fue"], res={"nat": 60, "fis": 20}, brk=1.6, big=True)
M("m_mosquito", "Mosquito Colosal", "pantanos", "bestia", "mosquito", "swarm", 0.4, 0.8, 5.8, 0.4, [
    A("mos_p", "Aguijonazo", [linea(2.4, 0.7, 0.8, leech=80, st=st("sangrado", 3, 0.4))], cast=0.3, cd=1.4, rng=2.0, anim="stab", tele=False)],
  "El zumbido es lo peor. Hasta que cesa.", weak=["fue"], fly=True, pack=[4, 7])
M("m_bruja_cienaga", "Bruja de la Ciénaga", "pantanos", "humanoide", "bruja", "caster", 0.95, 1.2, 3.1, 0.45, [
    A("bruc_c", "Caldero Volcado", [circulo(2.6, 1.6, o="target", at=0.9, el="nat"), zona(2.6, 5, 0.35, el="nat", o="target", at=0.9)], cast=0.5, cd=4.5, rng=11, anim="throw"),
    A("bruc_m", "Mal de Ojo", [proy(0.9, spd=8, rng=13, home=2.5, el="som", st=st("maldicion", 6))], cast=0.6, cd=2.6, rng=12, anim="cast_a", tele=False),
    A("bruc_s", "Convertir en Sapo", [proy(0.4, spd=10, rng=12, w=0.6, el="nat", st=st("silenciado", 2.5))], cast=0.9, cd=12, rng=10, w=7, anim="point")],
  "Cobra poco por el veneno. Lo caro es el antídoto.", weak=["fue"], res={"nat": 40}, pref=8.5, tint="#8fae5a")

# =============================================================================== REINO CONGELADO
M("m_lobo_glacial", "Lobo Glacial", "congelado", "bestia", "lobo", "swarm", 0.85, 1.0, 5.9, 0.55, [
    A("lobg_m", "Colmillo Helado", [arco(1.9, 80, 1.0, el="hie", st=st("frio", 4))], cast=0.32, cd=1.4, rng=1.8, anim="bite", tele=False),
    A("lobg_s", "Salto Blanco", [embestida(7, 19, 1.5, 1.2, el="hie", st=st("frio", 4, n=2))], cast=0.6, cd=6, rng=8, min=3, w=14, anim="charge")],
  "No dejan huellas. La nieve no se atreve.", weak=["fue"], res={"hie": 60}, tint="#bfe4ff", pack=[3, 5])
M("m_escarchado", "Guerrero Escarchado", "congelado", "humanoide", "escarchado", "guard", 1.35, 1.1, 3.4, 0.55, [
    A("esc_e", "Espadazo", [arco(2.2, 100, 1.1, el="hie")], cast=0.45, cd=1.7, rng=2.0, anim="1h_a", tele=False),
    A("esc_b", "Embate de Escudo", [embestida(4, 14, 1.2, 1.4, kb=2.2, st=st("aturdido", 0.6))], cast=0.6, cd=7, rng=4, w=9, anim="shield_bash")],
  "Cayó en la primera nevada. Se levantó en la segunda.", weak=["fue"], res={"hie": 50}, front=55, brk=1.4, pack=[2, 4])
M("m_arpia", "Arpía de Hielo", "congelado", "bestia", "arpia", "flyer", 0.75, 1.1, 5.0, 0.5, [
    A("arp_p", "Plumas de Hielo", [proy(0.7, n=3, ang=30, spd=16, rng=13, el="hie", st=st("frio", 3))], cast=0.55, cd=2.6, rng=11, anim="throw", tele=False),
    A("arp_c", "Canto Hiriente", [circulo(3.6, 1.2, el="hie", o="target", at=0.9, st=st("ralentizado", 2))], cast=0.5, cd=8, rng=11, w=8, anim="shout")],
  "Canta la nana que su madre cantaba a los náufragos.", weak=["fue", "ray"], res={"hie": 50}, fly=True, pref=7, pack=[2, 4])
M("m_yeti", "Yeti", "congelado", "bestia", "yeti", "melee", 3.3, 1.45, 3.2, 1.15, [
    A("yet_z", "Zarpazo Doble", [arco(3.0, 120, 0.9), arco(3.0, 120, 0.9, at=0.35, kb=1.0)], cast=0.6, cd=2.4, rng=2.7, anim="dual_a"),
    A("yet_b", "Bola de Nieve", [proy(1.5, spd=12, rng=14, w=1.0, el="hie", kb=2.0, st=st("frio", 5, n=3))], cast=0.9, cd=7, rng=13, min=4, w=10, anim="throw"),
    A("yet_r", "Golpe de Pecho", [buff("frenesi", 8, n=4)], cast=1.0, cd=14, rng=14, w=6, anim="shout", tele=False)],
  "Tiene cueva, tiene fuego y tiene colección de botas izquierdas.", weak=["fue"], res={"hie": 70}, brk=1.5, big=True)
M("m_hechicera", "Hechicera de la Escarcha", "congelado", "humanoide", "hechicera", "caster", 0.85, 1.25, 3.1, 0.45, [
    A("hec_l", "Lanza Gélida", [proy(1.2, spd=17, rng=14, el="hie", pierce=1, st=st("frio", 4, n=2))], cast=0.65, cd=2.4, rng=12, anim="cast_a", tele=False),
    A("hec_v", "Ventisca", [zona(3.2, 5, 0.45, tick=0.5, el="hie", o="target", st=st("frio", 3))], cast=0.8, cd=9, rng=12, w=9, anim="cast_aoe"),
    A("hec_n", "Destello Blanco", [circulo(3.5, 0.8, el="hie", st=st("congelado", 1.0)), parpadeo(7, tgt="away", at=0.15)], cast=0.7, cd=11, rng=3.2, w=16, anim="cast_b")],
  "Isolde le prometió que el frío dejaría de doler. Cumplió. También se llevó lo demás.", weak=["fue"], res={"hie": 70}, pref=9)
M("m_elem_hielo", "Elemental de Hielo", "congelado", "elemental", "elemental_hielo", "melee", 1.6, 1.15, 3.0, 0.75, [
    A("eleh_g", "Esquirla", [arco(2.4, 100, 1.1, el="hie", st=st("frio", 4))], cast=0.5, cd=1.9, rng=2.2, anim="1h_a", tele=False),
    A("eleh_c", "Carámbanos", [cruz(6, 1.2, 1.5, el="hie", st=st("frio", 4, n=2))], cast=0.95, cd=7, rng=5, w=10, anim="slam")],
  "El invierno, cuando se cansa de caer, se pone en pie.", weak=["fue"], res={"hie": 90, "fis": 15}, on=[al("muerte_propia", [circulo(3.0, 1.2, el="hie", at=0.6, st=st("frio", 4, n=3))])])
M("m_draugr", "Draugr", "congelado", "no-muerto", "draugr", "melee", 1.8, 1.3, 2.9, 0.6, [
    A("dra_h", "Hacha de Túmulo", [arco(2.8, 110, 1.3)], cast=0.6, cd=2.0, rng=2.5, anim="2h_a", tele=False),
    A("dra_g", "Grito del Túmulo", [arco(6, 60, 1.3, el="hie", st=st("miedo", 1.0))], cast=1.0, cd=9, rng=5.5, w=8, anim="shout"),
    A("dra_s", "Partir en Dos", [linea(4.5, 1.3, 2.2)], cast=0.95, cd=7, rng=4, w=9, anim="2h_slam")],
  "Guarda un tesoro que ya no recuerda. No por eso lo comparte.", weak=["fue", "luz"], res={"hie": 50, "som": 30}, brk=1.4, pack=[1, 3])

# =============================================================================== CIUDAD DE LOS MUERTOS
M("m_esqueleto", "Esqueleto Soldado", "muertos", "no-muerto", "esqueleto", "guard", 0.95, 1.1, 3.8, 0.45, [
    A("esq_e", "Estocada Ósea", [linea(2.6, 0.9, 1.0)], cast=0.4, cd=1.5, rng=2.3, anim="stab", tele=False),
    A("esq_g", "Molinete", [circulo(2.5, 1.2)], cast=0.6, cd=6, rng=2.2, w=8, anim="spin_slash")],
  "Desfilan a medianoche. Uno siempre va a destiempo.", weak=["luz"], res={"som": 40, "nat": 60}, front=35, pack=[4, 6], revive=0.25)
M("m_esq_arquero", "Esqueleto Arquero", "muertos", "no-muerto", "esqueleto_arquero", "ranged", 0.7, 1.15, 3.4, 0.45, [
    A("esqa_f", "Flecha de Hueso", [proy(1.1, spd=18, rng=15)], cast=0.55, cd=1.9, rng=13, anim="bow_a", tele=False),
    A("esqa_v", "Descarga", [proy(0.7, n=5, ang=50, spd=15, rng=13)], cast=0.9, cd=8, rng=11, w=8, anim="bow_b")],
  "Ya no tiene ojos. Curiosamente, ha mejorado.", weak=["luz"], res={"som": 40, "nat": 60}, pref=10)
M("m_nigro_menor", "Nigromante Menor", "muertos", "humanoide", "nigromante", "caster", 0.95, 1.2, 3.0, 0.45, [
    A("nigm_o", "Orbe de Sombras", [proy(1.1, spd=10, rng=13, el="som", w=0.6, home=1.5)], cast=0.65, cd=2.4, rng=12, anim="cast_a", tele=False),
    A("nigm_a", "Alzar", [invoca("m_esqueleto", 2, 30, max=4)], cast=1.4, cd=14, rng=14, w=14, anim="ascend", tele=False),
    A("nigm_f", "Fosa", [zona(2.8, 5, 0.45, el="som", o="target", st=st("maldicion", 4))], cast=0.7, cd=8, rng=11, w=9, anim="cast_aoe")],
  "Aprobó por los pelos. Los de otro.", weak=["luz"], res={"som": 50}, pref=9.5)
M("m_espectro", "Espectro", "muertos", "no-muerto", "espectro", "swarm", 0.7, 1.2, 4.6, 0.45, [
    A("espe_t", "Toque Helado", [arco(2.0, 90, 1.1, el="som", st=st("debilitado", 3, 0.4))], cast=0.4, cd=1.6, rng=1.8, anim="1h_a", tele=False),
    A("espe_a", "Atravesar", [embestida(8, 16, 1.6, 1.3, el="som", st=st("miedo", 0.8))], cast=0.7, cd=7, rng=8, min=2.5, w=12, anim="charge")],
  "Llama a la puerta aunque pueda atravesarla. Vieja educación.", weak=["luz"], res={"fis": 45, "som": 50}, fly=True, pack=[2, 4])
M("m_gargola", "Gárgola", "muertos", "constructo", "gargola", "ambush", 2.0, 1.3, 4.0, 0.7, [
    A("gar_g", "Garras de Piedra", [arco(2.5, 110, 1.2)], cast=0.5, cd=1.8, rng=2.3, anim="1h_a", tele=False),
    A("gar_p", "Caída de Campanario", [salto(9, 0.8), circulo(3.2, 2.0, at=0.8, st=st("aturdido", 0.8), kb=1.5)], cast=0.7, cd=8, rng=9, min=2.5, w=13, anim="leap", aim="point")],
  "Lleva tres siglos en la cornisa esperando a que mires hacia otro lado.", weak=["ray"], res={"fis": 25, "som": 30, "nat": 60}, hid=6.5, brk=1.5)
M("m_carronero", "Carroñero", "muertos", "no-muerto", "carronero", "swarm", 0.75, 1.05, 5.2, 0.5, [
    A("car_a", "Arañazo Frenético", [arco(1.9, 90, 0.5, rep=3, every=0.14)], cast=0.3, cd=1.7, rng=1.7, anim="flurry", tele=False),
    A("car_c", "Festín", [cura(20)], cast=1.2, cd=10, rng=14, w=6, anim="bite", tele=False, use="self_hurt")],
  "Buen olfato, mal gusto.", weak=["luz", "fue"], res={"som": 30}, pack=[3, 6])
M("m_abominacion", "Abominación", "muertos", "no-muerto", "abominacion", "melee", 3.8, 1.5, 2.6, 1.2, [
    A("abo_g", "Gancho Carnicero", [linea(9, 1.2, 1.0, pull=7)], cast=0.9, cd=8, rng=9, min=3.5, w=14, anim="throw"),
    A("abo_c", "Cuchillada", [arco(3.2, 120, 1.5, st=st("sangrado", 5, n=2))], cast=0.75, cd=2.4, rng=2.9, anim="2h_a"),
    A("abo_v", "Vómito Pútrido", [arco(6, 60, 1.2, el="nat"), zona(3, 5, 0.4, el="nat", off=3)], cast=1.0, cd=9, rng=5, w=8, anim="breath")],
  "Hecha de once voluntarios. Diez se han arrepentido.", weak=["fue", "luz"], res={"nat": 50, "som": 30}, brk=1.6, big=True, on=[al("muerte_propia", [circulo(4.0, 1.8, el="nat", at=1.0, st=st("veneno", 6, n=3))])])

# =============================================================================== FORTALEZA DEL DRAGÓN
M("m_draconiano", "Draconiano Guerrero", "dragon", "dragon", "draconiano", "melee", 1.3, 1.2, 4.0, 0.55, [
    A("drg_t", "Tajo Escamado", [arco(2.4, 110, 1.1)], cast=0.42, cd=1.6, rng=2.2, anim="1h_a", tele=False),
    A("drg_a", "Aliento Corto", [arco(4.5, 50, 1.6, el="fue", st=st("quemadura", 4))], cast=0.8, cd=7, rng=4, w=10, anim="breath")],
  "Juran por la escama y por la llama. Lo de la paciencia no lo juran.", weak=["hie"], res={"fue": 50}, pack=[3, 4])
M("m_draconiano_l", "Draconiano Lancero", "dragon", "dragon", "draconiano_lancero", "charger", 1.15, 1.25, 4.1, 0.55, [
    A("drl_e", "Estocada", [linea(3.6, 0.9, 1.1)], cast=0.42, cd=1.7, rng=3.2, anim="thrust", tele=False),
    A("drl_c", "Carga de Alabarda", [embestida(10, 20, 1.9, 1.5, kb=1.5, st=st("sangrado", 4))], cast=0.8, cd=6, rng=10, min=4, w=14, anim="charge")],
  "El primero en entrar por la brecha. El último en salir de la taberna.", weak=["hie"], res={"fue": 40}, tint="#8a5a3a", pack=[2, 4])
M("m_cria", "Cría de Dragón", "dragon", "dragon", "cria_dragon", "flyer", 1.2, 1.2, 4.6, 0.7, [
    A("cri_f", "Escupefuego", [proy(1.1, spd=13, rng=13, w=0.6, el="fue", ex=[zona(1.6, 3, 0.35, el="fue")])], cast=0.6, cd=2.6, rng=11, anim="breath", tele=False),
    A("cri_p", "Pasada Ardiente", [embestida(10, 17, 1.3, 1.6, el="fue", st=st("quemadura", 4))], cast=0.8, cd=8, rng=10, min=3, w=10, anim="charge")],
  "Dice «mamá» en llamas. La madre está dos plantas más abajo.", weak=["hie"], res={"fue": 80}, fly=True, pref=6.5, pack=[1, 3])
M("m_sacerdote_dragon", "Sacerdote del Dragón", "dragon", "dragon", "sacerdote_dragon", "support", 1.0, 1.25, 3.2, 0.5, [
    A("sad_o", "Plegaria Ígnea", [circulo(2.4, 1.7, o="target", at=0.9, el="fue")], cast=0.5, cd=3.2, rng=12, anim="cast_aoe"),
    A("sad_e", "Escudo de Escamas", [escudo(18, 8, to="allies", r=10)], cast=0.9, cd=12, rng=14, w=12, anim="channel", tele=False, use="allies"),
    A("sad_l", "Letanía", [buff("frenesi", 8, to="allies", r=10, n=3)], cast=0.9, cd=14, rng=14, w=8, anim="shout", tele=False, use="allies")],
  "Predica con el ejemplo y con el lanzallamas.", weak=["hie"], res={"fue": 60}, pref=9)
M("m_salamandra", "Salamandra", "dragon", "bestia", "salamandra", "melee", 1.5, 1.15, 4.2, 0.8, [
    A("sal_m", "Mordisco", [arco(2.2, 80, 1.1, el="fue")], cast=0.4, cd=1.6, rng=2.0, anim="bite", tele=False),
    A("sal_l", "Lengua de Lava", [linea(7, 1.4, 1.5, el="fue"), zona(1.4, 4, 0.4, el="fue", off=3), zona(1.4, 4, 0.4, el="fue", off=5.5)], cast=0.8, cd=7, rng=6.5, w=11, anim="breath")],
  "Nada en magma. Se queja de que está tibio.", weak=["hie"], res={"fue": 90}, pack=[2, 3])
M("m_guardian_magma", "Guardián de Magma", "dragon", "constructo", "golem_magma", "melee", 3.6, 1.5, 2.4, 1.2, [
    A("gma_p", "Puño Volcánico", [arco(3.2, 110, 1.4, el="fue", kb=1.2)], cast=0.75, cd=2.5, rng=2.9, anim="1h_slam"),
    A("gma_e", "Erupción", [circulo(2.0, 1.6, o="random", rep=4, every=0.35, jit=4, el="fue", at=0.9)], cast=0.8, cd=9, rng=10, w=11, anim="slam"),
    A("gma_c", "Rodar", [embestida(11, 13, 1.8, 2.0, el="fue", kb=2.0)], cast=1.0, cd=10, rng=10, min=4, w=8, anim="charge")],
  "Tiene el corazón caliente y nada más que decir en su defensa.", weak=["hie"], res={"fue": 90, "fis": 20}, brk=1.8, big=True)
M("m_caballero_carmesi", "Caballero Carmesí", "dragon", "humanoide", "caballero_carmesi", "guard", 1.9, 1.4, 3.7, 0.6, [
    A("ccar_c", "Combinación Real", [arco(2.6, 110, 0.9), arco(2.6, 110, 0.9, at=0.3), linea(3.8, 1.2, 1.5, at=0.7)], cast=0.45, cd=2.6, rng=2.4, anim="1h_a"),
    A("ccar_g", "Guardia Perfecta", [buff("fortaleza", 4), paso("parry", dur=1.2, do=[arco(3, 120, 1.8, kb=1.5)])], cast=0.2, cd=9, rng=5, w=9, anim="block", tele=False),
    A("ccar_e", "Embestida Carmesí", [embestida(8, 20, 1.7, 1.4, st=st("sangrado", 5, n=2))], cast=0.7, cd=7, rng=8, min=3, w=10, anim="dash_slash")],
  "Murió por su rey. Luego el rey le pidió horas extra.", res={"fue": 30}, front=40, brk=1.7, pack=[1, 2])

# =============================================================================== REINO DEL ECLIPSE
M("m_acolito", "Acólito del Eclipse", "eclipse", "humanoide", "acolito", "caster", 0.95, 1.25, 3.3, 0.45, [
    A("aco_o", "Orbe Umbrío", [proy(1.2, spd=12, rng=14, el="som", w=0.6)], cast=0.6, cd=2.2, rng=12, anim="cast_a", tele=False),
    A("aco_c", "Corona Menor", [anillo(2.2, 5.0, 1.8, el="som")], cast=1.0, cd=7, rng=5, w=10, anim="cast_aoe"),
    A("aco_s", "Sombras Gemelas", [invoca("m_sombra", 1, 20, max=2)], cast=1.2, cd=15, rng=14, w=8, anim="summon", tele=False)],
  "Esperó al eclipse toda su vida. Le pareció corto.", weak=["luz"], res={"som": 50}, pref=9)
M("m_sombra", "Sombra Devoradora", "eclipse", "demonio", "sombra", "swarm", 0.8, 1.2, 5.4, 0.5, [
    A("som_g", "Desgarro", [arco(2.0, 100, 1.1, el="som")], cast=0.35, cd=1.4, rng=1.8, anim="1h_a", tele=False),
    A("som_s", "Emerger", [parpadeo(7, tgt="behind"), arco(2.5, 130, 1.6, at=0.4, el="som")], cast=0.4, cd=7, rng=8, min=2.5, w=11, anim="vanish")],
  "Cuenta tus sombras. Si te sobra una, corre.", weak=["luz"], res={"som": 70, "fis": 20}, pack=[3, 6])
M("m_angel_caido", "Ángel Caído", "eclipse", "demonio", "angel_caido", "flyer", 1.8, 1.4, 4.6, 0.6, [
    A("ang_l", "Lanza de Luz Rota", [linea(8, 1.3, 1.7, el="luz")], cast=0.75, cd=2.8, rng=7.5, anim="thrust"),
    A("ang_p", "Plumas Ardientes", [proy(0.7, n=7, ang=90, spd=14, rng=12, el="luz")], cast=0.8, cd=7, rng=10, w=10, anim="throw"),
    A("ang_c", "Caída", [salto(10, 0.8), circulo(3.4, 2.1, at=0.8, el="luz", kb=2.0)], cast=0.8, cd=10, rng=10, min=3, w=9, anim="leap", aim="point")],
  "No cayó. Se tiró para ver quién lo recogía.", weak=["som"], res={"luz": 60}, fly=True, brk=1.4)
M("m_centinela", "Centinela Obsidiana", "eclipse", "constructo", "centinela", "guard", 3.6, 1.5, 2.8, 1.0, [
    A("cen_h", "Alabardazo", [arco(3.6, 130, 1.4)], cast=0.7, cd=2.3, rng=3.2, anim="2h_a"),
    A("cen_r", "Rayo de Vidrio", [rayo(11, 1.2, 1.6, 0.5, tick=0.2, el="som", turn=35)], cast=1.0, cd=9, rng=10, w=11, anim="channel"),
    A("cen_m", "Muro de Obsidiana", [cruz(7, 1.4, 1.8, el="som", n=4)], cast=1.1, cd=9, rng=6, w=8, anim="slam")],
  "Pulido hasta que la noche pudo verse la cara.", weak=["ray"], res={"som": 60, "fis": 25, "fue": 30}, front=45, brk=2.0, big=True)
M("m_hoja_vacio", "Hoja del Vacío", "eclipse", "demonio", "hoja_vacio", "melee", 1.3, 1.4, 5.0, 0.5, [
    A("hoj_t", "Triple Corte", [arco(2.4, 100, 0.7), arco(2.4, 100, 0.7, at=0.2), arco(2.6, 120, 1.0, at=0.45)], cast=0.4, cd=2.0, rng=2.2, anim="dual_b", tele=False),
    A("hoj_l", "Línea del Vacío", [embestida(9, 28, 1.9, 1.3, el="som")], cast=0.65, cd=6, rng=9, min=3, w=13, anim="dash_slash"),
    A("hoj_e", "Eclipse de Cuchillas", [proy(0.7, n=8, ang=360, spd=13, rng=9, el="som")], cast=0.9, cd=9, rng=6, w=8, anim="spin")],
  "Su espada ya ha golpeado. Todavía no se ha decidido cuándo.", weak=["luz"], res={"som": 40}, brk=1.3, pack=[1, 3])
M("m_ojo", "Ojo del Vacío", "eclipse", "demonio", "ojo", "caster", 1.0, 1.35, 3.0, 0.7, [
    A("ojo_r", "Mirada Fija", [rayo(12, 0.9, 1.4, 0.45, tick=0.2, el="som", turn=45)], cast=0.9, cd=5, rng=11, anim="channel"),
    A("ojo_l", "Lágrimas Negras", [circulo(1.8, 1.4, o="target", rep=3, every=0.5, jit=1.5, el="som", at=0.8)], cast=0.5, cd=6, rng=12, w=9, anim="cast_aoe"),
    A("ojo_t", "Vértigo", [circulo(5, 0.6, pull=3, el="som", st=st("ralentizado", 2))], cast=0.8, cd=9, rng=5, w=8, anim="buff")],
  "Lo ha visto todo. Le ha gustado poco.", weak=["luz", "ray"], res={"som": 60}, fly=True, pref=8)
M("m_heraldo_menor", "Heraldo Menor", "eclipse", "demonio", "heraldo", "support", 2.2, 1.45, 3.6, 0.6, [
    A("hem_g", "Guadaña Astral", [arco(3.2, 160, 1.4, el="som")], cast=0.65, cd=2.2, rng=2.9, anim="spin_slash"),
    A("hem_p", "Proclama", [buff("enfurecido", 8, to="allies", r=10)], cast=1.2, cd=18, rng=14, w=9, anim="shout", tele=False, use="allies"),
    A("hem_c", "Convergencia", [anillo(3.0, 6.5, 1.8, el="luz"), circulo(3.0, 1.8, at=0.9, el="som")], cast=1.0, cd=9, rng=6, w=10, anim="cast_aoe")],
  "Anuncia el fin del mundo con tono de quien vende pescado.", weak=["luz"], res={"som": 50, "luz": 30}, brk=1.6, pref=2.2)

# =============================================================================== ESPECIALES
M("m_urraca", "Urraca Ladrona", "todas", "humanoide", "urraca", "flee", 2.4, 0.5, 6.4, 0.45, [
    A("urr_h", "Polvo a los Ojos", [arco(3.6, 110, 0.4, st=st("cegado", 2))], cast=0.3, cd=5, rng=3.2, anim="throw", tele=False)],
  "Deja caer lo que robó a otros. Lo que te roba a ti, jamás.", treasure=True, life=25, xp=2.0)
M("m_mimico", "Cofre Mímico", "todas", "demonio", "mimico", "ambush", 3.0, 1.4, 4.4, 0.7, [
    A("mim_m", "Tapa Voraz", [arco(2.2, 90, 1.3, st=st("sangrado", 4))], cast=0.4, cd=1.6, rng=2.0, anim="bite", tele=False),
    A("mim_l", "Lengua Ávida", [linea(7, 1.0, 1.0, pull=6)], cast=0.7, cd=6, rng=7, min=3, w=10, anim="throw"),
    A("mim_o", "Escupir Monedas", [proy(0.5, n=9, ang=100, spd=14, rng=10)], cast=0.7, cd=7, rng=8, w=9, anim="breath")],
  "El cofre más honrado de Ardehm: siempre está abierto a negociar.", treasure=True, hid=2.5, xp=2.0, brk=1.3)
M("m_cristal", "Cristal del Vacío", "todas", "constructo", "cristal", "turret", 1.2, 1.0, 0, 0.7, [
    A("cri_o", "Pulso", [proy(0.7, n=6, ang=360, spd=9, rng=11, el="som")], cast=0.7, cd=3.2, rng=11, anim="buff", tele=False)],
  "Canta una nota que solo oyen los que van a morir.", res={"som": 90}, xp=0.4, noloot=True, sub=True, brk=0.8)
M("m_barril", "Barril Explosivo", "todas", "constructo", "barril", "inert", 0.15, 1.0, 0, 0.45, [], "Etiqueta: «No agitar». Muy agitada.", xp=0, noloot=True, sub=True,
  on=[al("muerte_propia", [circulo(3.6, 3.0, el="fue", at=0.35, kb=2.0, all=True)])])
M("m_caravana", "Caravana", "todas", "constructo", "caravana", "inert", 14.0, 0, 0, 1.3, [], "La rueda se rompe siempre en el peor sitio. Esta vez, en el peor de los peores.", xp=0, noloot=True, sub=True)
M("m_pira", "Pira de Almas", "todas", "constructo", "pira", "inert", 4.5, 0, 0, 0.8, [], "Mientras arda, nadie en esta sala termina de morirse.", weak=["luz"], xp=0.3, noloot=True, sub=True, brk=0.8)
M("m_huevo", "Huevo de Araña", "todas", "bestia", "huevo", "inert", 0.35, 0, 0, 0.55, [], "Late. Por favor, que deje de latir.", xp=0.1, noloot=True, sub=True, hatch={"u": "m_cria_arana", "n": 2, "t": 12})
M("m_cria_arana", "Cría de Araña", "bosque", "bestia", "arana", "swarm", 0.3, 0.6, 5.2, 0.35, [
    A("cara_m", "Mordisquito", [arco(1.5, 80, 0.7, st=st("veneno", 3, 0.3))], cast=0.28, cd=1.3, rng=1.4, anim="bite", tele=False)],
  "Cien hermanas. Noventa y nueve hambrientas.", weak=["fue"], scale=0.5, xp=0.25, pack=[4, 8], noloot=True, sub=True)
M("m_esbirro_hueso", "Esbirro Óseo", "muertos", "no-muerto", "esqueleto", "swarm", 0.35, 0.7, 4.6, 0.4, [
    A("esbh_g", "Golpe", [arco(1.8, 90, 0.8)], cast=0.32, cd=1.4, rng=1.6, anim="1h_a", tele=False)],
  "Mano de obra.", weak=["luz"], scale=0.85, xp=0.2, noloot=True, sub=True)
M("m_brasa", "Ascua Viva", "dragon", "elemental", "elemental_fuego", "bomber", 0.35, 1.1, 4.6, 0.4, [
    A("bra_x", "Detonar", [circulo(2.8, 2.0, el="fue"), paso("die")], cast=0.8, cd=9, rng=1.6, anim="ascend")],
  "Quiere un abrazo.", weak=["hie"], res={"fue": 100}, scale=0.55, xp=0.2, noloot=True, sub=True)
M("m_eco", "Eco de la Corona", "eclipse", "demonio", "sombra", "melee", 0.9, 1.1, 4.6, 0.5, [
    A("eco_g", "Corte del Eco", [arco(2.3, 110, 1.1, el="som")], cast=0.4, cd=1.6, rng=2.0, anim="1h_a", tele=False)],
  "Lo que Nyxar piensa cuando no piensa.", weak=["luz"], res={"som": 60}, tint="#ffcf6b", xp=0.3, noloot=True, sub=True)

# --------------------------------------------------------------------------- modificadores de élite
ELITES = [
    {"id": "veloz", "name": "Veloz", "mods": {"ms": 35, "as": 30}, "color": "#9ff0e0"},
    {"id": "igneo", "name": "Ígneo", "mods": {"dmg": 10}, "color": "#ff7a2a", "el": "fue", "on": [al("golpe", [paso("status", id="quemadura", dur=4)], prob=0.5), al("intervalo", [zona(1.8, 4, 0.35, el="fue")], icd=2.5)]},
    {"id": "gelido", "name": "Gélido", "mods": {}, "color": "#8fd8ff", "el": "hie", "on": [al("golpe", [paso("status", id="frio", dur=5, n=2)], prob=0.6), al("intervalo", [circulo(2.4, 1.2, o="target", at=1.2, el="hie", st=st("congelado", 1.0))], icd=7)]},
    {"id": "tormentoso", "name": "Tormentoso", "mods": {}, "color": "#7ab8ff", "el": "ray", "on": [al("intervalo", [cruz(8, 1.0, 1.1, el="ray", at=0.9)], icd=5)]},
    {"id": "vampirico", "name": "Vampírico", "mods": {"ls": 60}, "color": "#d23b3b"},
    {"id": "blindado", "name": "Blindado", "mods": {"def%": 60, "red": 15}, "color": "#c8d2e0"},
    {"id": "explosivo", "name": "Explosivo", "mods": {}, "color": "#ffb347", "on": [al("muerte_propia", [circulo(4.5, 2.2, el="fue", at=1.2, kb=2.5)])]},
    {"id": "invocador", "name": "Invocador", "mods": {}, "color": "#b04dff", "on": [al("intervalo", [invoca("same", 2, 25, max=4)], icd=12)]},
    {"id": "fugaz", "name": "Fugaz", "mods": {}, "color": "#c39bff", "on": [al("herido", [parpadeo(7, tgt="behind")], icd=5, prob=0.5)]},
    {"id": "reflectante", "name": "Reflectante", "mods": {"thorns": 25}, "color": "#e8f0ff"},
    {"id": "berserker", "name": "Berserker", "mods": {}, "color": "#ff3b1f", "on": [al("vida_baja", [buff("enfurecido", 9999)], icd=9999)]},
    {"id": "maldito", "name": "Maldito", "mods": {}, "color": "#9b5cff", "el": "som", "on": [al("golpe", [paso("status", id="maldicion", dur=6), paso("status", id="herida_grave", dur=4)], prob=0.5)]},
    {"id": "regenerador", "name": "Regenerador", "mods": {"regen%": 1.6}, "color": "#8bff9a"},
    {"id": "guardian", "name": "Guardián", "mods": {"red": 10}, "color": "#ffe9a8", "on": [al("intervalo", [escudo(14, 6, to="allies", r=8)], icd=9)]},
    {"id": "colosal", "name": "Colosal", "mods": {"hp%": 70, "dmg": 25, "ms": -15}, "color": "#b9b2a4", "scale": 1.35},
    {"id": "ponzonoso", "name": "Ponzoñoso", "mods": {}, "color": "#7ddc3c", "el": "nat", "on": [al("golpe", [paso("status", id="veneno", dur=6, n=2)]), al("intervalo", [zona(2.4, 5, 0.3, el="nat", o="target")], icd=6)]},
]
