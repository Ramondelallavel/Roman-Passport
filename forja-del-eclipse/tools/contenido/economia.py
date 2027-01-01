"""Monedas, materiales, forja, tiendas, cofres, temporadas, eventos, prestigio, títulos y logros."""
from regiones import REGIONES
from jefes2 import JEFES
from enemigos import ENEMIGOS
from esp import ART, con, cuenta

MONEDAS = [
    {"id": "oro", "name": "Oro", "desc": "La moneda corriente de los ocho reinos.", "cap": 2_000_000_000},
    {"id": "gemas", "name": "Gemas del Eclipse", "desc": "Cristalizaron el día que se apagó el sol. Solo se consiguen jugando.", "cap": 10_000_000},
    {"id": "fragmentos", "name": "Fragmentos Ancestrales", "desc": "Esquirlas de la Primera Forja. Necesarios para despertar armas ancestrales.", "cap": 1_000_000},
    {"id": "honor", "name": "Honor", "desc": "Se gana en combate contra otros héroes.", "cap": 1_000_000},
    {"id": "emblemas", "name": "Emblemas de Gremio", "desc": "Prueba de lo que has hecho por los tuyos.", "cap": 1_000_000},
    {"id": "sellos", "name": "Sellos de Temporada", "desc": "Se canjean en la tienda de la temporada en curso.", "cap": 1_000_000},
    {"id": "fichas", "name": "Fichas de Evento", "desc": "Válidas en la tienda del evento activo.", "cap": 1_000_000},
]

# --------------------------------------------------------------------------- materiales
MATERIALES = []


def Mt(id, name, tier, reg, desc, src):
    MATERIALES.append({"id": id, "name": name, "tier": tier, "reg": reg, "desc": desc, "src": src})


_reg = {
    "bosque": [("madera_maldita", "Madera Maldita", "Cruje incluso en silencio."), ("savia_negra", "Savia Negra", "Templa el acero y mancha el alma."), ("colmillo_alfa", "Colmillo de Alfa", "Todavía afilado, todavía enfadado."), ("corazon_ent", "Corazón de Ent", "Tiene trescientos anillos. Uno por nombre.")],
    "montanas": [("mena_hierro", "Mena de Hierro", "Pesada y honesta."), ("cristal_vena", "Cristal de Vena", "Brilla cuando hay peligro. Brilla mucho."), ("nucleo_golem", "Núcleo de Gólem", "Late una vez por minuto."), ("sello_gorrak", "Sello de Gorrak", "La corona, versión de bolsillo.")],
    "desierto": [("ceniza_fina", "Ceniza Fina", "De algo que fue muy importante."), ("quitina_brasa", "Quitina de Brasa", "Caliente al tacto, cálida al trato."), ("vidrio_solar", "Vidrio Solar", "Dentro sigue siendo aquel mediodía."), ("aguijon_real", "Aguijón Real", "La reina tenía repuestos.")],
    "pantanos": [("cieno_espeso", "Cieno Espeso", "Se mueve si lo dejas solo."), ("esporas_palidas", "Esporas Pálidas", "No soplar."), ("glandula_basilisco", "Glándula de Basilisco", "Manipular con pinzas. Largas."), ("lengua_hidra", "Lengua de Hidra", "Una de cinco. O de siete.")],
    "congelado": [("escarcha_pura", "Escarcha Pura", "No se derrite. Se aburre."), ("piel_yeti", "Piel de Yeti", "Abrigo, colchón y casa."), ("cristal_eterno", "Cristal Eterno", "Un copo que se negó a caer."), ("corazon_invierno", "Corazón del Invierno", "Frío. Por fuera.")],
    "muertos": [("polvo_hueso", "Polvo de Hueso", "De buena familia."), ("ectoplasma", "Ectoplasma", "Se te escurre y te pide perdón."), ("gema_animica", "Gema Anímica", "Hay alguien dentro. Saluda."), ("filacteria", "Esquirla de Filacteria", "Lo que quedó de la inmortalidad.")],
    "dragon": [("escama_draconica", "Escama Dracónica", "Más dura que tu cabeza."), ("sangre_ardiente", "Sangre Ardiente", "Se guarda en frascos de obsidiana."), ("obsidiana_viva", "Obsidiana Viva", "Se afila sola por las noches."), ("corazon_dragon", "Corazón de Dragón", "Arde. Siempre ardió.")],
    "eclipse": [("fragmento_umbrio", "Fragmento Umbrío", "Sombra sólida."), ("seda_vacio", "Seda del Vacío", "Pesa menos cuando no la miras."), ("lagrima_estelar", "Lágrima Estelar", "Lloró una estrella. Tenía motivos."), ("astilla_corona", "Astilla de la Corona", "Tararea.")],
}
for _i, _r in enumerate(REGIONES):
    for _t, (_id, _n, _d) in enumerate(_reg[_r["id"]], 1):
        Mt(_id, _n, _t, _r["id"], _d, ["Enemigos y recolección", "Enemigos, vetas y cofres", "Élites, jefes de mazmorra y cofres", "Jefe de región y jefe mundial"][_t - 1])

for _id, _n, _t, _d, _s in [
    ("piedra_forja", "Piedra de Forja", 1, "Imprescindible para mejorar equipo.", "Desguace, vetas, cofres"),
    ("piedra_forja_sup", "Piedra de Forja Superior", 2, "Para mejoras de +6 en adelante.", "Desguace de raras, jefes"),
    ("piedra_forja_maestra", "Piedra de Forja Maestra", 3, "Para mejoras de +11 en adelante.", "Desguace de legendarias, jefes en Pesadilla"),
    ("piedra_forja_estelar", "Piedra de Forja Estelar", 4, "Para mejoras de +16 en adelante.", "Infernal, Apocalipsis, jefes mundiales"),
    ("carbon_estelar", "Carbón Estelar", 3, "Añade un 10% de probabilidad a una mejora.", "Cofres del Eclipse, temporada, tiendas"),
    ("polvo_arcano", "Polvo Arcano", 1, "Base de todo encantamiento.", "Desguace de objetos mágicos"),
    ("esencia_arcana", "Esencia Arcana", 2, "Encantamientos superiores y refundir atributos.", "Desguace de épicas, jefes"),
    ("quintaesencia", "Quintaesencia", 3, "Encantamientos magistrales.", "Desguace de legendarias o superior, jefes mundiales"),
    ("punzon_vharn", "Punzón de Vharn", 2, "Abre un engarce en un objeto.", "Jefes, cofres secretos"),
    ("esquirla_fusion", "Esquirla de Fusión", 2, "Consuelo de una fusión fallida. Diez garantizan la siguiente.", "Fusiones fallidas"),
    ("alma_ancestral", "Alma Ancestral", 4, "Un arma que aún no existe, soñando con existir.", "Apocalipsis, Fosa Infinita (piso 50+), Vharn"),
    ("tomo_habilidad", "Tomo de Habilidad", 1, "Sube el rango de una habilidad.", "Jefes, misiones, cofres"),
    ("tomo_maestro", "Tomo Maestro", 3, "Sube el rango de una habilidad por encima de 5.", "Jefes de región, Pesadilla o superior"),
    ("pocion_vida", "Poción de Vida", 1, "Restaura un 40% de la vida. Llevas hasta 5 en cada expedición; se rellenan en las hogueras.", "Se rellenan gratis"),
    ("llave_eclipse", "Llave del Eclipse", 3, "Abre los cofres del Eclipse y la Fosa a partir del piso 30.", "Semanales, temporada"),
    ("marca_gremio", "Marca de Asalto", 2, "Permite un asalto adicional al jefe de gremio.", "Misiones de gremio"),
]:
    Mt(_id, _n, _t, None, _d, _s)

# --------------------------------------------------------------------------- forja
FORJA = {
    "chance": [1, 1, 1, 1, 1, 0.9, 0.8, 0.7, 0.6, 0.5, 0.42, 0.36, 0.30, 0.25, 0.20, 0.16, 0.13, 0.10, 0.08, 0.06],
    "pity": 0.25,              # cada fallo suma este tanto de la probabilidad base al siguiente intento
    "gain": [0.04] * 10 + [0.05] * 5 + [0.065] * 5,  # bonificación a estadísticas principales por nivel de mejora
    "stone": ["piedra_forja"] * 5 + ["piedra_forja_sup"] * 5 + ["piedra_forja_maestra"] * 5 + ["piedra_forja_estelar"] * 5,
    "stones": [2, 3, 4, 5, 6, 3, 4, 5, 6, 8, 4, 5, 6, 7, 9, 4, 5, 6, 7, 9],
    "gold": 28,                # oro = gold × nivel_objeto^1.25 × (mejora+1)^1.6 × factor_rareza
    "gold_rar": [0.6, 0.8, 1.0, 1.4, 2.0, 2.8, 3.6],
    "coal": 0.10,
    "milestones": {"5": "Brillo", "10": "Resonancia", "15": "Aura", "20": "Leyenda viva"},
    "fusion": {"n": 3, "chance": [1, 1, 1, 0.40, 0.22, 0, 0], "gold": [200, 600, 2500, 12000, 60000, 0, 0], "shards": 10},
    "salvage": [
        {"piedra_forja": [1, 2]},
        {"piedra_forja": [1, 3], "polvo_arcano": [1, 2]},
        {"piedra_forja": [2, 4], "polvo_arcano": [2, 4], "piedra_forja_sup": [0, 1]},
        {"piedra_forja_sup": [2, 4], "polvo_arcano": [4, 7], "esencia_arcana": [1, 2]},
        {"piedra_forja_sup": [3, 6], "piedra_forja_maestra": [2, 4], "esencia_arcana": [3, 5], "quintaesencia": [1, 1]},
        {"piedra_forja_maestra": [4, 7], "piedra_forja_estelar": [2, 3], "quintaesencia": [3, 5]},
        {"piedra_forja_estelar": [8, 12], "quintaesencia": [8, 12], "alma_ancestral": [1, 1]},
    ],
    "salvage_frag": [0, 0, 0, 0, 2, 12, 60],
    "reroll": {"gold": 900, "mat": {"esencia_arcana": 2}},
    "socket": {"mat": {"punzon_vharn": 1}, "gold": 5000, "max": [0, 0, 1, 1, 2, 2, 3]},
    "gem_fuse": 3,
    "enchant": {"tiers": [
        {"ilvl": 1, "gold": 400, "mat": {"polvo_arcano": 6}},
        {"ilvl": 20, "gold": 2000, "mat": {"polvo_arcano": 14, "esencia_arcana": 1}},
        {"ilvl": 40, "gold": 8000, "mat": {"polvo_arcano": 25, "esencia_arcana": 4}},
        {"ilvl": 60, "gold": 25000, "mat": {"esencia_arcana": 10, "quintaesencia": 1}},
        {"ilvl": 80, "gold": 80000, "mat": {"esencia_arcana": 18, "quintaesencia": 4}}]},
    "ritual": {"min_rar": 5, "min_plus": 12, "lvl": 90, "gold": 1500000, "fragmentos": 300, "mat": {"alma_ancestral": 3, "corazon_dragon": 3, "astilla_corona": 5, "corazon_invierno": 3, "quintaesencia": 40}},
    "transmute": {"up": 5, "down": 2, "gold": [500, 2500, 12000]},
}

# --------------------------------------------------------------------------- botín
# Probabilidad de que un enemigo suelte objeto, y qué rarezas favorece cada fuente (mf adicional en %)
BOTIN = {
    "mob": {"p": 0.085, "mf": 0, "gold": 1.0, "mat": 0.30, "gem": 0.004},
    "elite": {"p": 0.70, "mf": 60, "gold": 5.0, "mat": 0.9, "gem": 0.05, "n": 1},
    "champion": {"p": 1.0, "mf": 110, "gold": 9.0, "mat": 1.0, "gem": 0.10, "n": 2},
    "jefe": {"p": 1.0, "mf": 220, "gold": 32.0, "mat": 1.0, "gem": 0.5, "n": 3, "uniq": 0.10},
    "region": {"p": 1.0, "mf": 320, "gold": 55.0, "mat": 1.0, "gem": 1.0, "n": 4, "uniq": 0.14},
    "mundial": {"p": 1.0, "mf": 420, "gold": 80.0, "mat": 1.0, "gem": 1.0, "n": 4, "uniq": 0.18},
    "secreto": {"p": 1.0, "mf": 450, "gold": 90.0, "mat": 1.0, "gem": 1.0, "n": 4, "uniq": 0.30},
    "gremio": {"p": 1.0, "mf": 380, "gold": 70.0, "mat": 1.0, "gem": 1.0, "n": 3, "uniq": 0.16},
    "evento": {"p": 1.0, "mf": 320, "gold": 60.0, "mat": 1.0, "gem": 0.8, "n": 3, "uniq": 0.16},
    # intentos sin legendaria hasta que se garantiza (piedad): legendaria, mítica, ancestral (solo Infernal/Apocalipsis)
    "pity": {"legendaria": 60, "mitica": 260, "ancestral": 420},
    "min_lvl": [1, 1, 3, 10, 22, 50, 90],
    # Ancestral: solo jefes en Infernal/Apocalipsis, jefes secretos y Fosa ≥ 50
    "ancestral_p": {"infernal": 0.0015, "apocalipsis": 0.006, "secreto": 0.01, "fosa": 0.004},
}

COFRES = {
    "madera": {"name": "Cofre de Madera", "n": [1, 2], "mf": 10, "gold": 6, "mats": 2, "gem": 0.05},
    "hierro": {"name": "Cofre de Hierro", "n": [2, 2], "mf": 60, "gold": 12, "mats": 3, "gem": 0.15},
    "oro": {"name": "Cofre de Oro", "n": [2, 3], "mf": 140, "gold": 26, "mats": 4, "gem": 0.4, "gemas": [2, 5]},
    "eclipse": {"name": "Cofre del Eclipse", "n": [3, 4], "mf": 320, "gold": 40, "mats": 6, "gem": 0.8, "gemas": [6, 14], "minrar": 3, "key": "llave_eclipse"},
    "secreto": {"name": "Cofre Secreto", "n": [3, 3], "mf": 260, "gold": 40, "mats": 5, "gem": 0.8, "gemas": [5, 10], "minrar": 2, "uniq": 0.12},
    "semanal": {"name": "Arca Semanal", "n": [3, 3], "mf": 350, "gold": 60, "mats": 8, "gem": 1.0, "gemas": [15, 30], "minrar": 3, "uniq": 0.10},
    "temporada": {"name": "Arca de Temporada", "n": [2, 2], "mf": 280, "gold": 40, "mats": 6, "gem": 0.8, "gemas": [10, 20], "minrar": 3, "uniq": 0.10},
    "rango": {"name": "Arca de Honor", "n": [2, 3], "mf": 300, "gold": 50, "mats": 6, "gem": 1.0, "gemas": [20, 40], "minrar": 3, "uniq": 0.08},
}

# --------------------------------------------------------------------------- tiendas
def T(id, cost, give, limit=0, period=None, req=None, name=None):
    d = {"id": id, "cost": cost, "give": give}
    if limit:
        d["limit"] = limit
        d["period"] = period or "semana"
    if req:
        d["req"] = req
    if name:
        d["name"] = name
    return d


TIENDAS = {
    "general": {"name": "Buhonero", "cur": "oro", "rot": 8, "items": [  # rot: objetos rotatorios diarios generados para tu nivel
        T("g_piedra", {"oro": 400}, {"mat": {"piedra_forja": 5}}, 20, "dia"),
        T("g_piedra2", {"oro": 6000}, {"mat": {"piedra_forja_sup": 3}}, 10, "dia", {"lvl": 25}),
        T("g_polvo", {"oro": 900}, {"mat": {"polvo_arcano": 5}}, 10, "dia", {"lvl": 10}),
        T("g_tomo", {"oro": 5000}, {"mat": {"tomo_habilidad": 1}}, 3, "dia", {"lvl": 8}),
        T("g_punzon", {"oro": 40000}, {"mat": {"punzon_vharn": 1}}, 2, "semana", {"lvl": 20}),
    ]},
    "gemas": {"name": "Joyero del Eclipse", "cur": "gemas", "items": [
        T("j_llave", {"gemas": 60}, {"mat": {"llave_eclipse": 1}}, 3),
        T("j_carbon", {"gemas": 40}, {"mat": {"carbon_estelar": 1}}, 10),
        T("j_tomo", {"gemas": 80}, {"mat": {"tomo_maestro": 1}}, 5),
        T("j_bolsa", {"gemas": 150}, {"slots": 20}, name="Ampliar inventario (+20)"),
        T("j_personaje", {"gemas": 300}, {"charslot": 1}, name="Ranura de personaje"),
        T("j_talentos", {"gemas": 50}, {"respec": 1}, name="Reiniciar talentos"),
        T("j_cofre", {"gemas": 120}, {"chest": "oro"}, 5),
        T("j_tinte_1", {"gemas": 250}, {"cos": "aura_plata"}), T("j_tinte_2", {"gemas": 400}, {"cos": "aura_brasas"}), T("j_tinte_3", {"gemas": 400}, {"cos": "aura_escarcha"}),
    ]},
    "honor": {"name": "Intendente de Honor", "cur": "honor", "items": [
        T("h_cofre", {"honor": 900}, {"chest": "rango"}, 2),
        T("h_piedra3", {"honor": 250}, {"mat": {"piedra_forja_maestra": 2}}, 10),
        T("h_frag", {"honor": 600}, {"cur": {"fragmentos": 10}}, 3, req={"rating": 1400}),
        T("h_punzon", {"honor": 400}, {"mat": {"punzon_vharn": 1}}, 3),
        T("h_aura", {"honor": 5000}, {"cos": "aura_gladiador"}, req={"rating": 1600}),
        T("h_titulo", {"honor": 3000}, {"title": "t_duelista"}),
    ]},
    "gremio": {"name": "Tesorero del Gremio", "cur": "emblemas", "items": [
        T("r_cofre", {"emblemas": 500}, {"chest": "hierro"}, 5),
        T("r_cofre2", {"emblemas": 1500}, {"chest": "eclipse"}, 1, req={"guild": 5}),
        T("r_marca", {"emblemas": 300}, {"mat": {"marca_gremio": 1}}, 2),
        T("r_carbon", {"emblemas": 400}, {"mat": {"carbon_estelar": 2}}, 3, req={"guild": 3}),
        T("r_tomo", {"emblemas": 450}, {"mat": {"tomo_maestro": 1}}, 3, req={"guild": 4}),
        T("r_frag", {"emblemas": 900}, {"cur": {"fragmentos": 12}}, 2, req={"guild": 8}),
        T("r_aura", {"emblemas": 6000}, {"cos": "aura_estandarte"}, req={"guild": 10}),
    ]},
    "temporada": {"name": "Archivo de la Temporada", "cur": "sellos", "items": [
        T("t_arca", {"sellos": 300}, {"chest": "temporada"}, 3),
        T("t_llave", {"sellos": 200}, {"mat": {"llave_eclipse": 1}}, 2),
        T("t_frag", {"sellos": 500}, {"cur": {"fragmentos": 15}}, 2),
        T("t_quinta", {"sellos": 250}, {"mat": {"quintaesencia": 3}}, 4),
        T("t_aura", {"sellos": 2500}, {"cos": "aura_temporada"}),
    ]},
    "fragmentos": {"name": "Eco de la Primera Forja", "cur": "fragmentos", "items": [
        T("f_alma", {"fragmentos": 220}, {"mat": {"alma_ancestral": 1}}, 1, req={"lvl": 90}),
        T("f_mitica", {"fragmentos": 150}, {"item": {"rar": 5}}, 1, req={"lvl": 60}, name="Objeto mítico para tu clase"),
        T("f_legend", {"fragmentos": 35}, {"item": {"rar": 4}}, 2, req={"lvl": 30}, name="Objeto legendario para tu clase"),
        T("f_estelar", {"fragmentos": 20}, {"mat": {"piedra_forja_estelar": 3}}, 5),
    ]},
    "evento": {"name": "Puesto del Evento", "cur": "fichas", "items": [
        T("e_cofre", {"fichas": 120}, {"chest": "oro"}, 5), T("e_llave", {"fichas": 160}, {"mat": {"llave_eclipse": 1}}, 2),
        T("e_carbon", {"fichas": 100}, {"mat": {"carbon_estelar": 1}}, 6), T("e_tomo", {"fichas": 140}, {"mat": {"tomo_maestro": 1}}, 3),
        T("e_frag", {"fichas": 250}, {"cur": {"fragmentos": 10}}, 2), T("e_aura", {"fichas": 900}, {"cos": "aura_evento"}, 1),
    ]},
}

# --------------------------------------------------------------------------- cosméticos
COSMETICOS = [{"id": i, "name": n, "kind": "aura", "color": c, "desc": d} for i, n, c, d in [
    ("aura_plata", "Halo de Plata", "#dfe8f4", "Un resplandor tenue y elegante."), ("aura_brasas", "Brasas Errantes", "#ff7a2a", "Chispas que nunca terminan de caer."),
    ("aura_escarcha", "Aliento de Escarcha", "#8fd8ff", "El suelo cruje al verte llegar."), ("aura_gladiador", "Ovación", "#ffcc33", "Solo para quien se la ha ganado en la arena."),
    ("aura_estandarte", "Estandarte Vivo", "#4fc84f", "Los colores de tu gremio te siguen."), ("aura_temporada", "Eclipse de Temporada", "#b04dff", "Edición de la temporada."),
    ("aura_evento", "Recuerdo de Fiesta", "#ff8ac0", "Confeti espectral."), ("aura_prestigio_1", "Primera Corona", "#ffe9a8", "Has renunciado a todo una vez."),
    ("aura_prestigio_3", "Triple Corona", "#ffb347", "Tres veces has vuelto a empezar."), ("aura_prestigio_5", "Corona Solar", "#ff6a3d", "Cinco soles giran a tu espalda."),
    ("aura_prestigio_10", "Totalidad", "#59f0ff", "Eres el eclipse."), ("aura_ancestral", "Latido Ancestral", "#59f0ff", "Late al ritmo del arma que despertaste."),
    ("aura_vharn", "Bendición de Vharn", "#ffd86b", "El Primer Herrero te da el visto bueno."), ("aura_heraldo", "Doble Heraldo", "#c9a0ff", "Mitad día, mitad noche."),
]]

# --------------------------------------------------------------------------- temporadas (8 semanas, sin pagos)
TEMPORADAS = {
    "weeks": 8, "epoch": "2026-01-05", "xp": 1000,
    "names": ["Brasas del Origen", "Marea de Sombras", "El Último Mediodía", "Invierno sin Fin", "Decreto de Valdrak", "Alas y Ceniza", "Corona Partida"],
    "xpsrc": {"diaria": 250, "semanal": 900, "mazmorra": 120, "jefe": 80, "mundial": 300, "arena": 12, "pvp": 90, "fosa": 40, "suceso": 40},
    "tiers": [],
}
_pat = [
    {"cur": {"oro": 4000}}, {"mat": {"piedra_forja_sup": 6}}, {"cur": {"gemas": 15}}, {"mat": {"tomo_habilidad": 2}}, {"chest": "hierro"},
    {"cur": {"sellos": 60}}, {"mat": {"polvo_arcano": 15}}, {"cur": {"gemas": 20}}, {"mat": {"carbon_estelar": 1}}, {"chest": "temporada"},
]
for _t in range(1, 61):
    r = {k: (dict(v) if isinstance(v, dict) else v) for k, v in _pat[(_t - 1) % 10].items()}
    f = 1 + (_t - 1) // 10 * 0.5
    for k in ("cur", "mat"):
        if k in r:
            r[k] = {a: int(b * f) if b > 1 else b for a, b in r[k].items()}
    if _t == 20: r = {"title": "t_temporada_1"}
    if _t == 30: r = {"cur": {"fragmentos": 15}}
    if _t == 40: r = {"cos": "aura_temporada"}
    if _t == 50: r = {"cur": {"fragmentos": 30}}
    if _t == 60: r = {"title": "t_temporada_2", "chest": "eclipse", "cur": {"fragmentos": 40}}
    TEMPORADAS["tiers"].append(r)

# --------------------------------------------------------------------------- eventos
# fechas "MM-DD" anuales, o reglas: dom = días del mes, week = semana rotatoria (módulo)
EVENTOS = [
    {"id": "ev_espantajos", "name": "Noche de los Espantajos", "from": "10-20", "to": "11-05", "boss": "e_espantajo", "reg": "bosque", "color": "#ff8a2a", "mods": {"mf": 15}, "drop": 0.12, "desc": "Las calabazas tienen dientes. El Rey Calabaza Sombrío ha montado su corte en el bosque."},
    {"id": "ev_solsticio", "name": "Solsticio de Escarcha", "from": "12-15", "to": "01-08", "boss": "e_nevastra", "reg": "congelado", "color": "#8fd8ff", "mods": {"xp": 15}, "drop": 0.12, "desc": "La noche más larga del año. Nevastra reparte regalos. Ninguno es bueno."},
    {"id": "ev_luna", "name": "Luna de Sangre", "dom": [13, 14, 15, 16], "boss": "e_luna_sangre", "reg": "muertos", "color": "#d23b3b", "mods": {"gold": 20}, "drop": 0.12, "desc": "Cada mes la luna enrojece cuatro noches. Él sale a cenar."},
    {"id": "ev_mercado", "name": "Mercado Dorado", "dom": [1, 2, 3], "boss": "e_mercader", "reg": "desierto", "color": "#ffcc33", "mods": {"gold": 50}, "drop": 0.12, "desc": "Abre los tres primeros días del mes. Todo está en venta, incluido tú."},
    {"id": "ev_forja", "name": "Semana de la Forja", "week": [0, 4], "color": "#ff7a2a", "mods": {"forge+": 5}, "desc": "Las fraguas arden mejor: +5% de probabilidad de mejora."},
    {"id": "ev_saber", "name": "Semana del Saber", "week": [1, 4], "color": "#9bb8ff", "mods": {"xp": 30}, "desc": "+30% de experiencia en todas las actividades."},
    {"id": "ev_botin", "name": "Semana del Botín", "week": [2, 4], "color": "#ffd24a", "mods": {"mf": 30}, "desc": "+30% de fortuna: aparecen más objetos raros."},
    {"id": "ev_honor", "name": "Semana del Honor", "week": [3, 4], "color": "#ff5a5a", "mods": {"honor": 50}, "desc": "+50% de Honor en combates entre héroes."},
]

# --------------------------------------------------------------------------- prestigio
PRESTIGIO = {
    "lvl": 100, "max": 10, "points": 6, "xp": 8,   # +8% de experiencia por prestigio
    "resets": ["Nivel del personaje vuelve a 1", "Puntos de talento y rangos de habilidad por encima de 5", "Acceso a regiones a partir de Montañas de Hierro (se recupera el doble de rápido)", "Historia principal (con recompensas de prestigio)"],
    "keeps": ["Todos tus objetos, materiales y monedas", "Mejoras, encantamientos y gemas", "Códice, logros, títulos, gremio y amigos", "Clases desbloqueadas"],
    "rewards": {"1": {"cos": "aura_prestigio_1", "title": "t_prestigio_1", "cur": {"fragmentos": 100, "gemas": 200}}, "2": {"cur": {"fragmentos": 120, "gemas": 200}, "mat": {"alma_ancestral": 1}},
                "3": {"cos": "aura_prestigio_3", "title": "t_prestigio_3", "cur": {"fragmentos": 140, "gemas": 250}}, "4": {"cur": {"fragmentos": 160, "gemas": 250}, "mat": {"alma_ancestral": 1}},
                "5": {"cos": "aura_prestigio_5", "title": "t_prestigio_5", "cur": {"fragmentos": 200, "gemas": 300}}, "6": {"cur": {"fragmentos": 200, "gemas": 300}, "mat": {"alma_ancestral": 1}},
                "7": {"cur": {"fragmentos": 220, "gemas": 300}, "mat": {"alma_ancestral": 1}}, "8": {"cur": {"fragmentos": 240, "gemas": 350}, "mat": {"alma_ancestral": 2}},
                "9": {"cur": {"fragmentos": 260, "gemas": 350}, "mat": {"alma_ancestral": 2}}, "10": {"cos": "aura_prestigio_10", "title": "t_prestigio_10", "cur": {"fragmentos": 500, "gemas": 1000}, "mat": {"alma_ancestral": 3}}},
}


def Cn(id, name, x, y, mx, mods, desc, req=None, cost=1):
    return {"id": id, "name": name, "x": x, "y": y, "max": mx, "mods": mods, "desc": desc, "req": req or [], "cost": cost}


CONSTELACION = [
    Cn("cs_nucleo", "Primer Rescoldo", 0, 0, 1, {"xp": 5, "gold": 5}, "+5% de experiencia y oro."),
    Cn("cs_fuerza", "Brazo del Herrero", -1, -1, 5, {"atk%": 2}, "+2% de ataque por rango.", ["cs_nucleo"]),
    Cn("cs_vida", "Corazón de Ascua", 1, -1, 5, {"hp%": 2}, "+2% de vida por rango.", ["cs_nucleo"]),
    Cn("cs_defensa", "Piel de Escoria", 0, 1, 5, {"def%": 2}, "+2% de defensa por rango.", ["cs_nucleo"]),
    Cn("cs_critico", "Chispa Certera", -2, -2, 5, {"crit": 0.8}, "+0,8% de crítico por rango.", ["cs_fuerza"]),
    Cn("cs_critd", "Filo de Obsidiana", -3, -1, 5, {"critd": 4}, "+4% de daño crítico por rango.", ["cs_critico"]),
    Cn("cs_quiebre", "Martillo Pesado", -2, 0, 5, {"brk": 4}, "+4% de Quiebre por rango.", ["cs_fuerza"]),
    Cn("cs_jefes", "Matagigantes", -4, -2, 3, {"dmg_boss": 4}, "+4% de daño a jefes por rango.", ["cs_critd"], 2),
    Cn("cs_regen", "Agua Viva", 2, -2, 5, {"regen%": 0.1}, "+0,1% de vida por segundo por rango.", ["cs_vida"]),
    Cn("cs_curacion", "Manos Tibias", 3, -1, 5, {"healp": 3}, "+3% de curación por rango.", ["cs_regen"]),
    Cn("cs_pocion", "Segundo Trago", 4, -2, 1, {"pot+": 1}, "Una poción adicional por expedición.", ["cs_curacion"], 3),
    Cn("cs_resist", "Temple de los Ocho Reinos", 2, 0, 5, {"r_all": 2}, "+2% a todas las resistencias por rango.", ["cs_vida"]),
    Cn("cs_fortuna", "Ojo de Urraca", 0, 2, 5, {"mf": 4}, "+4% de fortuna por rango.", ["cs_defensa"]),
    Cn("cs_oro", "Bolsillo sin Fondo", 1, 3, 5, {"gold": 5}, "+5% de oro por rango.", ["cs_fortuna"]),
    Cn("cs_saber", "Memoria del Metal", -1, 3, 5, {"xp": 4}, "+4% de experiencia por rango.", ["cs_fortuna"]),
    Cn("cs_forja", "Temple Perfecto", 0, 4, 5, {"forge+": 1}, "+1% de probabilidad de mejora por rango.", ["cs_oro", "cs_saber"]),
    Cn("cs_veloz", "Pies de Mercurio", 2, 2, 3, {"ms": 1.5}, "+1,5% de velocidad por rango.", ["cs_fortuna"]),
    Cn("cs_esquiva", "Paso de Sombra", 3, 3, 1, {"dodge_cd": -15}, "La esquiva se recarga un 15% más rápido.", ["cs_veloz"], 3),
    Cn("cs_cdr", "Tiempo Prestado", -2, 2, 5, {"cdr": 1}, "+1% de reducción de reutilización por rango.", ["cs_fortuna"]),
    Cn("cs_recurso", "Pozo Profundo", -3, 3, 5, {"res": 3}, "+3% de generación de recurso por rango.", ["cs_cdr"]),
    Cn("cs_aliado", "Hermandad", 4, 1, 3, {"coop": 3}, "+3% de daño y defensa por rango cuando juegas en grupo.", ["cs_resist"], 2),
    Cn("cs_revivir", "Mano Firme", 5, 0, 1, {"revive": 40}, "Reanimas a tus aliados un 40% más rápido.", ["cs_aliado"], 2),
    Cn("cs_ancestral", "Latido Ancestral", -5, -3, 3, {"dmg": 3}, "+3% de daño total por rango.", ["cs_jefes"], 3),
    Cn("cs_eclipse", "Hijo del Eclipse", 0, 6, 1, {"dmg": 5, "red": 5, "mf": 15}, "+5% de daño, +5% de reducción de daño y +15% de fortuna.", ["cs_forja"], 6),
]

# --------------------------------------------------------------------------- títulos
TITULOS = [{"id": i, "name": n, "desc": d, "color": c} for i, n, d, c in [
    ("t_forjado", "Forjado", "Completa el prólogo.", "#b8b8b8"), ("t_lenador", "Hijo del Bosque", "Encuentra el diario del leñador.", "#4fc84f"),
    ("t_h_lenador", "Lector de Cortezas", "Completa el Diario del Leñador.", "#4fc84f"), ("t_duelista", "Duelista", "Tienda de honor.", "#ff5a5a"),
    ("t_temporada_1", "Veterano de Temporada", "Alcanza el nivel 20 de una temporada.", "#3f8cff"), ("t_temporada_2", "Leyenda de Temporada", "Completa una temporada.", "#ff9a1f"),
    ("t_prestigio_1", "el Renacido", "Asciende al primer prestigio.", "#ffe9a8"), ("t_prestigio_3", "Tres Veces Forjado", "Tercer prestigio.", "#ffb347"),
    ("t_prestigio_5", "Corona Solar", "Quinto prestigio.", "#ff6a3d"), ("t_prestigio_10", "Encarnación del Eclipse", "Décimo prestigio.", "#59f0ff"),
    ("t_ancestral", "Portador Ancestral", "Consigue un arma ancestral.", "#59f0ff"), ("t_ancestral_5", "Guardián de la Primera Forja", "Consigue cinco objetos ancestrales.", "#59f0ff"),
    ("t_vharn", "Orgullo del Herrero", "Derrota a Vharn.", "#ffd86b"), ("t_nyxar", "Quien Encendió el Cielo", "Derrota a Nyxar.", "#ffb84a"),
    ("t_apoc", "Fin del Mundo", "Derrota a Nyxar en Apocalipsis.", "#ff3b4e"), ("t_fosa_50", "Mirada al Abismo", "Piso 50 de la Fosa Infinita.", "#9b5cff"),
    ("t_fosa_100", "El Abismo te Mira", "Piso 100 de la Fosa Infinita.", "#c39bff"), ("t_rico", "Dragón de Bolsillo", "Acumula 10 millones de oro.", "#ffcc33"),
    ("t_social", "Alma de la Hoguera", "Completa 100 actividades en grupo.", "#ff9b5a"), ("t_mundial", "Azote de Titanes", "Derrota a los ocho jefes mundiales.", "#ff9a1f"),
    ("t_secretos", "Buscador de lo Oculto", "Derrota a todos los jefes secretos.", "#c39bff"), ("t_bestiario", "Naturalista Temerario", "Completa el bestiario.", "#8fae5a"),
    ("t_gladiador", "Gladiador", "Alcanza 1.800 de valoración.", "#ff5a5a"), ("t_campeon", "Campeón de Ardehm", "Acaba una temporada entre los diez primeros.", "#ff3b4e"),
    ("t_herrero", "Maestro de la Forja", "Consigue un objeto +15.", "#ff7a2a"), ("t_herrero_20", "Mano de Vharn", "Consigue un objeto +20.", "#59f0ff"),
    ("t_gremio", "Pilar del Gremio", "Aporta 5.000 puntos a tu gremio.", "#4fc84f"), ("t_guerra", "Señor de la Guerra", "Gana 10 guerras de gremio.", "#d23b3b"),
    ("t_todas_clases", "Diez Vidas", "Nivel 50 con diez clases.", "#ffe9a8"), ("t_perfecto", "Intocable", "Derrota a un jefe de región en Pesadilla sin recibir daño.", "#ffffff"),
    ("t_urraca", "Pico Largo", "Derrota a la Urraca Reina.", "#ffd24a"), ("t_faro", "Guardián del Faro", "Apaga la última luz.", "#cfe08a"),
    ("t_astado", "Amigo del Bosque", "Derrota al Rey Astado.", "#4fc84f"), ("t_olvidado", "Quien lo Recordó", "Derrota al Olvidado.", "#8a8a8a"), ("t_reflejo", "El Auténtico", "Derrota a tu reflejo.", "#c39bff"),
]]

# --------------------------------------------------------------------------- logros
LOGROS = []


def Lg(id, cat, name, desc, stat, pasos, rew=None, titles=None, hidden=False):
    """Serie de logros: pasos = [(objetivo, gemas)]"""
    for i, (n, g) in enumerate(pasos):
        suf = ["I", "II", "III", "IV", "V", "VI", "VII"][i] if len(pasos) > 1 else ""
        r = {"cur": {"gemas": g}}
        if rew and i == len(pasos) - 1:
            r.update(rew)
        if titles and titles[i]:
            r["title"] = titles[i]
        d = {"id": f"{id}_{i+1}", "cat": cat, "name": (name + " " + suf).strip(), "desc": cuenta(desc, n), "stat": stat, "n": n, "rew": r}
        if hidden:
            d["hidden"] = True
        LOGROS.append(d)


Lg("l_kill", "Combate", "Segador", "Derrota a {n} enemigos.", "kills", [(100, 5), (1000, 10), (5000, 20), (20000, 40), (75000, 80), (250000, 200)])
Lg("l_elite", "Combate", "Cazador de Élites", "Derrota a {n} enemigos de élite.", "elites", [(10, 5), (100, 15), (500, 30), (2500, 80)])
Lg("l_boss", "Combate", "Matagigantes", "Derrota a {n} jefes.", "bosses", [(1, 5), (25, 15), (100, 30), (500, 80), (2000, 200)])
Lg("l_crit", "Combate", "Punto Débil", "Asesta {n} golpes críticos.", "criticos", [(1000, 5), (20000, 20), (200000, 60)])
Lg("l_break", "Combate", "Rompeguardias", "Rompe {n} guardias.", "quiebres", [(25, 5), (250, 20), (2500, 60)])
Lg("l_dodge", "Combate", "Bailarín", "Esquiva {n} ataques en el último instante.", "esquivas_perfectas", [(25, 5), (500, 20), (5000, 60)])
Lg("l_maxhit", "Combate", "Un Golpe Memorable", "Inflige {n} de daño en un solo golpe.", "max:golpe", [(1000, 5), (10000, 15), (100000, 40), (1000000, 100)])
for _f, _n in [("bestia", "Montero Mayor"), ("no-muerto", "Sepulturero"), ("humanoide", "Alguacil"), ("elemental", "Domador de Elementos"), ("demonio", "Exorcista"), ("dragon", "Matadragones"), ("constructo", "Desmontador"), ("planta", "Jardinero de Hierro")]:
    Lg(f"l_fam_{_f.replace('-', '')}", "Bestiario", _n, f"Derrota a {{n}} enemigos de tipo {_f}.", f"fam:{_f}", [(100, 5), (1000, 20), (10000, 60)])
for _r in REGIONES:
    _b = next(j for j in JEFES if j["id"] == _r["boss"])
    Lg(f"l_reg_{_r['id']}", "Exploración", f"Señor {con('de', _r['name'], ART[_r['id']])}", f"Derrota {con('a', _b['name'], ART.get(_b['id'], ''))}{',' if ', ' in _b['name'] else ''} en cada dificultad ({{n}} de 5).", f"bossdiff:{_r['boss']}", [(1, 10), (3, 30), (5, 100)])
    Lg(f"l_sec_{_r['id']}", "Exploración", f"Secretos {con('de', _r['name'], ART[_r['id']])}", f"Descubre {{n}} secretos {con('en', _r['name'], ART[_r['id']])}.", f"secretreg:{_r['id']}", [(1, 10), (4, 40)])
    Lg(f"l_dun_{_r['id']}", "Mazmorras", f"Profundidades: {_r['name']}", f"Completa {{n}} mazmorras {con('de', _r['name'], ART[_r['id']])}.", f"dunreg:{_r['id']}", [(3, 10), (50, 40)])
Lg("l_dun", "Mazmorras", "Espeleólogo", "Completa {n} mazmorras.", "dungeons", [(1, 5), (25, 15), (150, 40), (600, 100)])
Lg("l_speed", "Mazmorras", "Contrarreloj", "Completa {n} mazmorras en menos de seis minutos.", "dun_rapidas", [(1, 10), (25, 40)])
Lg("l_nodeath", "Mazmorras", "Sin un Rasguño", "Completa {n} mazmorras sin que caiga nadie.", "dun_sin_muertes", [(5, 10), (100, 60)])
Lg("l_world", "Mundo", "Alianza de Ardehm", "Participa en la derrota de {n} jefes mundiales.", "worldbosses", [(1, 10), (20, 40), (100, 120)])
Lg("l_worldall", "Mundo", "Azote de Titanes", "Derrota a {n} jefes mundiales distintos.", "uniq:mundial", [(8, 150)], {"title": "t_mundial"})
Lg("l_event", "Mundo", "Protector", "Completa {n} sucesos del mundo.", "events", [(5, 5), (100, 25), (500, 80)])
Lg("l_chest", "Exploración", "Manos Largas", "Abre {n} cofres.", "chests", [(10, 5), (200, 20), (1500, 80)])
Lg("l_node", "Exploración", "Recolector", "Recolecta {n} vetas y plantas.", "nodes", [(25, 5), (500, 20), (3000, 60)])
Lg("l_dist", "Exploración", "Caminante", "Recorre {n} metros.", "distancia", [(10000, 5), (200000, 25), (1000000, 100)])
Lg("l_treasure", "Exploración", "¡Al Ladrón!", "Atrapa a {n} Urracas Ladronas.", "mob:m_urraca", [(1, 10), (25, 40)])
Lg("l_mimic", "Exploración", "Desconfiado", "Derrota a {n} Cofres Mímicos.", "mob:m_mimico", [(1, 10), (25, 40)])
Lg("l_secretbosses", "Exploración", "Buscador de lo Oculto", "Derrota a {n} jefes secretos distintos.", "uniq:secreto", [(1, 30), (3, 60), (6, 200)], {"title": "t_secretos"})
Lg("l_arena", "Arenas", "Favorito del Público", "Supera {n} oleadas.", "waves", [(10, 5), (250, 30), (2000, 100)])
Lg("l_arenamax", "Arenas", "Última Oleada", "Llega a la oleada {n} en una arena.", "max:oleada", [(10, 10), (20, 30), (35, 80), (50, 200)])
Lg("l_abyss", "Fosa Infinita", "Descenso", "Llega al piso {n} de la Fosa Infinita.", "max:fosa", [(10, 10), (25, 30), (50, 80), (75, 150), (100, 300)], None, [None, None, "t_fosa_50", None, "t_fosa_100"])
Lg("l_pvp", "Honor", "Gladiador", "Gana {n} combates de honor.", "pvp_wins", [(1, 5), (50, 25), (500, 120)])
Lg("l_rating", "Honor", "Escalada", "Alcanza {n} de valoración.", "max:rating", [(1200, 10), (1500, 40), (1800, 120), (2100, 300)], None, [None, None, "t_gladiador", None])
Lg("l_coop", "Comunidad", "Compañía de Armas", "Completa {n} actividades en grupo.", "coops", [(1, 10), (25, 20), (100, 60), (500, 150)], None, [None, None, "t_social", None])
Lg("l_revive", "Comunidad", "Mano Amiga", "Reanima a {n} aliados.", "reanimar", [(1, 5), (50, 25), (500, 100)])
Lg("l_friends", "Comunidad", "Lista Larga", "Ten {n} amigos en tu lista.", "max:amigos", [(1, 10), (10, 25)])
Lg("l_guildpts", "Comunidad", "Pilar del Gremio", "Aporta {n} puntos a tu gremio.", "guild_puntos", [(100, 10), (1000, 30), (5000, 100)], {"title": "t_gremio"})
Lg("l_guildwar", "Comunidad", "Señor de la Guerra", "Gana {n} guerras de gremio.", "guild_guerras", [(1, 20), (10, 100)], {"title": "t_guerra"})
Lg("l_level", "Progreso", "Ascenso", "Alcanza el nivel {n}.", "max:nivel", [(10, 10), (25, 20), (50, 50), (75, 80), (100, 200)])
Lg("l_prestige", "Progreso", "Renacer", "Asciende {n} veces de prestigio.", "max:prestigio", [(1, 100), (3, 150), (5, 250), (10, 1000)])
Lg("l_classes", "Progreso", "Muchas Vidas", "Alcanza el nivel 50 con {n} clases.", "clases50", [(2, 30), (5, 100), (10, 400)], {"title": "t_todas_clases"})
Lg("l_story", "Progreso", "Crónica de Ardehm", "Completa {n} capítulos de la historia.", "capitulos", [(1, 10), (4, 40), (8, 150)])
Lg("l_quests", "Progreso", "Recadero de Élite", "Completa {n} misiones secundarias.", "secundarias", [(10, 10), (40, 30), (80, 100)])
Lg("l_daily", "Progreso", "Constancia", "Completa {n} misiones diarias.", "diarias", [(10, 5), (100, 25), (1000, 150)])
Lg("l_gold", "Progreso", "Dragón de Bolsillo", "Consigue {n} de oro en total.", "oro", [(10000, 5), (500000, 25), (10000000, 100)], {"title": "t_rico"})
Lg("l_up", "Forja", "Aprendiz de Herrero", "Mejora objetos {n} veces.", "forja:mejorar", [(10, 5), (200, 25), (1500, 100)])
Lg("l_plus", "Forja", "Al Rojo Vivo", "Consigue un objeto +{n}.", "max:mejora", [(5, 5), (10, 20), (15, 80), (20, 400)], None, [None, None, "t_herrero", "t_herrero_20"])
Lg("l_fuse", "Forja", "Tres en Uno", "Fusiona con éxito {n} veces.", "forja:fusionar", [(1, 5), (25, 25), (200, 100)])
Lg("l_ench", "Forja", "Encantador", "Encanta objetos {n} veces.", "forja:encantar", [(1, 5), (50, 25), (400, 100)])
Lg("l_gem", "Forja", "Engarzador", "Engarza {n} gemas.", "forja:engarzar", [(1, 5), (50, 40)])
Lg("l_salv", "Forja", "Chatarrero", "Desguaza {n} objetos.", "forja:desguazar", [(50, 5), (1000, 25), (10000, 100)])
Lg("l_leg", "Colección", "Leyendas", "Consigue {n} objetos legendarios.", "rar:4", [(1, 10), (25, 40), (150, 120)])
Lg("l_myth", "Colección", "Mitos", "Consigue {n} objetos míticos.", "rar:5", [(1, 30), (10, 100), (50, 300)])
Lg("l_anc", "Colección", "Primera Forja", "Consigue {n} objetos ancestrales.", "rar:6", [(1, 150), (5, 500)], None, ["t_ancestral", "t_ancestral_5"])
Lg("l_uniq", "Colección", "Museo Andante", "Descubre {n} objetos únicos.", "uniq:unicos", [(5, 10), (25, 40), (60, 100), (110, 500)])
Lg("l_set", "Colección", "De la Cabeza a los Pies", "Equipa {n} piezas del mismo conjunto.", "max:conjunto", [(2, 5), (4, 25), (6, 80)])
Lg("l_best", "Bestiario", "Naturalista Temerario", "Registra {n} criaturas en el bestiario.", "uniq:criaturas", [(10, 5), (40, 25), (60, 60), (110, 300)], {"title": "t_bestiario"})
Lg("l_codex", "Colección", "Bibliófilo", "Encuentra {n} páginas perdidas.", "uniq:paginas", [(5, 5), (25, 30), (50, 120)])
for _id, _b, _t in [("urr", "x_urraca", "t_urraca"), ("far", "x_farero", "t_faro"), ("ast", "x_astado", "t_astado"), ("olv", "x_olvidado", "t_olvidado"), ("ref", "x_reflejo", "t_reflejo"), ("vha", "x_vharn", "t_vharn")]:
    _j = next(j for j in JEFES if j["id"] == _b)
    Lg(f"l_x_{_id}", "Secretos", _j["name"], f"Derrota {con('a', _j['name'], ART.get(_b, ''))}.", f"mob:{_b}", [(1, 60)], {"title": _t}, hidden=True)
Lg("l_nyxar", "Secretos", "Quien Encendió el Cielo", "Derrota a Nyxar, la Corona Negra.", "mob:b_nyxar", [(1, 100)], {"title": "t_nyxar"})
Lg("l_apoc", "Secretos", "Fin del Mundo", "Derrota a Nyxar en Apocalipsis.", "apoc_nyxar", [(1, 500)], {"title": "t_apoc"})
Lg("l_perfect", "Secretos", "Intocable", "Derrota a un jefe de región en Pesadilla o superior sin recibir daño.", "perfectos", [(1, 200)], {"title": "t_perfecto"}, hidden=True)

# --------------------------------------------------------------------------- gremios
GREMIOS = {
    "cost": 5000, "lvl": 10, "base_members": 20, "per_level": 2, "max_members": 50, "max_level": 25,
    "xp": [0] + [int(800 * (n ** 1.55)) for n in range(1, 26)],
    "ranks": [{"id": 0, "name": "Maestro"}, {"id": 1, "name": "Oficial"}, {"id": 2, "name": "Veterano"}, {"id": 3, "name": "Recluta"}],
    "perks": [{"lvl": 2, "mods": {"xp": 2}, "txt": "+2% de experiencia"}, {"lvl": 4, "mods": {"gold": 4}, "txt": "+4% de oro"}, {"lvl": 6, "mods": {"mf": 4}, "txt": "+4% de fortuna"}, {"lvl": 8, "mods": {"hp%": 2}, "txt": "+2% de vida"},
              {"lvl": 10, "mods": {"atk%": 2}, "txt": "+2% de ataque"}, {"lvl": 12, "mods": {"xp": 3}, "txt": "+3% de experiencia"}, {"lvl": 14, "mods": {"dmg_boss": 3}, "txt": "+3% de daño a jefes"}, {"lvl": 16, "mods": {"forge+": 1}, "txt": "+1% de probabilidad de mejora"},
              {"lvl": 18, "mods": {"def%": 3}, "txt": "+3% de defensa"}, {"lvl": 20, "mods": {"mf": 6}, "txt": "+6% de fortuna"}, {"lvl": 22, "mods": {"atk%": 2}, "txt": "+2% de ataque"}, {"lvl": 25, "mods": {"dmg": 3}, "txt": "+3% de daño total"}],
    "points": {"kill": 0.05, "elite": 1, "jefe": 4, "mazmorra": 8, "mundial": 20, "pvp": 5, "fosa": 2, "suceso": 3, "oleada": 0.5, "diaria": 5},
    "bosses": [{"id": "g_baluarte", "lvl": 1}, {"id": "g_belzaroth", "lvl": 5}, {"id": "g_hidra", "lvl": 10}, {"id": "g_coloso", "lvl": 15}],
    "tries": 3, "milestones": [{"p": 25, "emblemas": 100, "gemas": 5}, {"p": 50, "emblemas": 150, "gemas": 10}, {"p": 75, "emblemas": 200, "gemas": 15}, {"p": 100, "emblemas": 400, "gemas": 30, "chest": "eclipse"}],
    "crests": 24, "colors": ["#b0342a", "#2a62b0", "#2f8a48", "#8a4ab0", "#c98a1f", "#3f9aa0", "#5a5a66", "#a83a78"],
}

# --------------------------------------------------------------------------- PvP
PVP = {
    "modes": [{"id": "duelo", "name": "Duelo 1 contra 1", "team": 1, "teams": 2, "rounds": 3, "time": 120}, {"id": "parejas", "name": "Parejas 2 contra 2", "team": 2, "teams": 2, "rounds": 3, "time": 150},
              {"id": "caos", "name": "Todos contra todos", "team": 1, "teams": 4, "rounds": 1, "time": 240, "kills": 10}],
    "start": 1000, "k": 32,
    "ranks": [{"r": 0, "name": "Bronce", "color": "#a9713f"}, {"r": 1100, "name": "Plata", "color": "#b8c4d0"}, {"r": 1300, "name": "Oro", "color": "#ffcc33"}, {"r": 1500, "name": "Platino", "color": "#7ae0d0"},
              {"r": 1700, "name": "Diamante", "color": "#7ab8ff"}, {"r": 1900, "name": "Eclipse", "color": "#b04dff"}, {"r": 2100, "name": "Corona Negra", "color": "#ff9a1f"}],
    "honor": {"win": 60, "loss": 20}, "norm": {"lvl": 100, "dmg": 0.13, "heal": 0.3, "cc": 0.6},
    # Ajuste por clase solo en combates entre jugadores: [daño causado, daño recibido]
    "clase": {"barbaro": [0.98, 1.03], "caballero": [0.94, 1.06], "asesino": [0.84, 1.20], "mago": [1.43, 0.69], "cazador": [1.37, 0.73], "paladin": [0.73, 1.35], "nigromante": [1.39, 0.72], "druida": [0.74, 1.34], "forjarrunas": [1.21, 0.83], "segador": [0.76, 1.29]},
}

FOSA = {"start": 1, "per": {"hp": 1.055, "dmg": 1.040}, "boss_every": 5, "chest_every": 5, "time": 180, "keyfloor": 30, "lvl": 20,
        "rewards": {"gemas": 1, "fragmentos_every": 10, "fragmentos": 4, "alma_every": 50}}

# --------------------------------------------------------------------------- progresión
PROGRESO = {
    "max_level": 100, "xp_a": 60, "xp_b": 40, "xp_pow": 1.9, "xp_k": 38, "xp_q": 1.1, "kill_a": 8, "kill_b": 2.2,
    "talent_from": 5, "skill_ranks": 10, "skill_gain": 0.09,
    "ranks_cost": [1, 1, 2, 2, 3, 1, 1, 2, 3], "ranks_gold": [300, 800, 2000, 5000, 9000, 18000, 32000, 60000, 110000], "aug_rank": 5,
    "ult_slots": 1, "skill_slots": 4, "potions": 5, "potion_heal": 0.40, "potion_cd": 12, "revive_time": 4.0, "down_time": 30, "free_revives": 3,
    "char_slots": 4, "bag": 120, "stash": 240,
}

RECETAS = [
    {"id": "rc_carbon", "name": "Carbón Estelar", "out": {"mat": {"carbon_estelar": 1}}, "mat": {"piedra_forja_maestra": 2, "esencia_arcana": 3}, "gold": 8000, "lvl": 30},
    {"id": "rc_sup", "name": "Piedra de Forja Superior", "out": {"mat": {"piedra_forja_sup": 1}}, "mat": {"piedra_forja": 6}, "gold": 500, "lvl": 15},
    {"id": "rc_mae", "name": "Piedra de Forja Maestra", "out": {"mat": {"piedra_forja_maestra": 1}}, "mat": {"piedra_forja_sup": 6}, "gold": 4000, "lvl": 40},
    {"id": "rc_est", "name": "Piedra de Forja Estelar", "out": {"mat": {"piedra_forja_estelar": 1}}, "mat": {"piedra_forja_maestra": 6, "quintaesencia": 1}, "gold": 25000, "lvl": 70},
    {"id": "rc_ese", "name": "Esencia Arcana", "out": {"mat": {"esencia_arcana": 1}}, "mat": {"polvo_arcano": 10}, "gold": 1500, "lvl": 25},
    {"id": "rc_qui", "name": "Quintaesencia", "out": {"mat": {"quintaesencia": 1}}, "mat": {"esencia_arcana": 10}, "gold": 15000, "lvl": 55},
    {"id": "rc_tomo", "name": "Tomo Maestro", "out": {"mat": {"tomo_maestro": 1}}, "mat": {"tomo_habilidad": 6}, "gold": 12000, "lvl": 40},
    {"id": "rc_llave", "name": "Llave del Eclipse", "out": {"mat": {"llave_eclipse": 1}}, "mat": {"quintaesencia": 2, "lagrima_estelar": 1}, "gold": 30000, "lvl": 86},
]
# Armas y armaduras de región: cada región permite fabricar equipo épico garantizado de su nivel con sus materiales
for _r in REGIONES:
    a, b, c, d = [x[0] for x in _reg[_r["id"]]]
    lv = _r["lvl"][0]
    RECETAS.append({"id": f"rc_arma_{_r['id']}", "name": f"Arma épica · {_r['name']}", "out": {"item": {"rar": 3, "slot": "arma", "ilvl": _r['lvl'][1]}}, "mat": {a: 30, b: 14, c: 3}, "gold": int(400 * lv ** 1.4 + 1500), "lvl": lv + 6})
    RECETAS.append({"id": f"rc_arm_{_r['id']}", "name": f"Armadura épica · {_r['name']}", "out": {"item": {"rar": 3, "slot": "armadura", "ilvl": _r['lvl'][1]}}, "mat": {a: 24, b: 10, c: 2}, "gold": int(320 * lv ** 1.4 + 1200), "lvl": lv + 5})
    RECETAS.append({"id": f"rc_leg_{_r['id']}", "name": f"Reliquia legendaria · {_r['name']}", "out": {"item": {"rar": 4, "slot": "cualquiera", "ilvl": _r['lvl'][1]}}, "mat": {b: 40, c: 15, d: 4, "quintaesencia": 2}, "gold": int(2500 * lv ** 1.4 + 20000), "lvl": min(100, _r['lvl'][1])})
