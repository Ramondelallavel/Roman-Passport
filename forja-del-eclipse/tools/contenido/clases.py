"""Las diez clases: habilidades, aumentos y árboles de talentos."""
from dsl import *

CLASES = []


def H(id, lvl, nombre, desc, pasos, aug, ult=False, fx=None, **kw):
    a = accion(id, nombre, pasos, **kw)
    a.update({"lvl": lvl, "desc": desc, "aug": [
        {"name": aug[0][0], "mods": aug[0][1]}, {"name": aug[1][0], "mods": aug[1][1]}]})
    if ult:
        a["ult"] = True
    if fx:
        a["fx"] = fx
    return a


def T(nombre, mx, mods=None, sk=None, md=None, on=None, txt=None, icon=None):
    """Nodo de talento. mods: estadísticas por rango; sk+md: modificador de habilidad; on: activador."""
    d = {"name": nombre, "max": mx}
    if mods:
        d["mods"] = mods
    if sk:
        d["sk"] = sk
        d["md"] = md if isinstance(md, list) else [md]
    if on:
        d["on"] = on
    if txt:
        d["txt"] = txt
    if icon:
        d["icon"] = icon
    return d


def al(ev, do=None, prob=1.0, icd=0.0, sk=None, cond=None, **kw):
    """Activador: al ocurrir `ev` (golpe, critico, muerte, esquiva, bloqueo, herido, habilidad…)."""
    d = {"ev": ev, "p": prob, "do": do or []}
    if icd:
        d["icd"] = icd
    if sk:
        d["sk"] = sk
    if cond:
        d["cond"] = cond
    d.update(kw)
    return d


def clase(id, nombre, desc, rol, recurso_, base, crece, armadura, armas, secundaria, basico, habs, ramas, **kw):
    c = {"id": id, "name": nombre, "desc": desc, "role": rol, "res": recurso_, "base": base, "grow": crece,
         "armor": armadura, "weapons": armas, "off": secundaria, "basic": basico, "skills": habs, "tree": ramas}
    c.update(kw)
    CLASES.append(c)


# ============================================================================ BÁRBARO
clase("barbaro", "Bárbaro", "Gran fuerza, ataques devastadores y mucha resistencia.", "Daño cuerpo a cuerpo en área",
      {"id": "furia", "name": "Furia", "max": 100, "start": 0, "regen": -2.0, "hit": 5, "hurt": 4, "color": "#e2482d"},
      {"hp": 150, "atk": 13, "def": 9, "ms": 5.0, "crit": 5}, {"hp": 34, "atk": 2.3, "def": 1.6},
      "media", ["gran_hacha", "mandoble", "gran_martillo"], "trofeo",
      [accion("bar_b1", "Tajo", [arco(2.9, 120, 1.05, at=0.22, brk=3)], rec=0.5, anim="2h_a", mv=0.45),
       accion("bar_b2", "Revés", [arco(2.9, 130, 1.1, at=0.22, brk=3)], rec=0.5, anim="2h_b", mv=0.45),
       accion("bar_b3", "Partetierra", [arco(3.2, 100, 1.75, at=0.36, brk=7, kb=0.8)], rec=0.68, anim="2h_slam", mv=0.2)],
      [
          H("bar_sismo", 1, "Golpe Sísmico", "Golpea el suelo y lanza una onda de choque frontal que ralentiza.",
            [arco(5.2, 70, 2.3, at=0.32, brk=12, st=st("ralentizado", 2.5))], cost=20, cd=5, rec=0.55, anim="2h_slam", fx="onda_suelo",
            aug=[("Falla Abierta", [m("r", 1.35), m("brk", 1.5)]), ("Magma Profundo", [{"el": "fue"}, {"st": [st("quemadura", 5)]}, m("c", 1.1)])]),
          H("bar_carga", 4, "Carga del Toro", "Embiste hacia delante, arrolla a los enemigos y los aturde. Genera Furia.",
            [embestida(8.5, 20, 1.5, 1.6, brk=14, kb=1.5, st=st("aturdido", 1.0)), recurso(20)], cd=9, rec=0.25, anim="charge", fx="carga",
            aug=[("Estampida", [m("charges", add=1)]), ("Cuernos de Hierro", [m("c", 1.6), {"st": [st("armadura_rota", 8)]}])]),
          H("bar_torbellino", 8, "Torbellino", "Gira sin parar golpeando a todo lo que te rodea mientras te mueves.",
            [circulo(3.1, 0.62, rep=8, every=0.3, at=0.1, brk=3)], cost=35, cd=8, ch=2.5, rec=0.2, anim="spin", mv=0.85, fx="torbellino",
            aug=[("Ojo del Huracán", [m("r", 1.3), {"pull": 1.2, "txt": "atrae a los enemigos"}]), ("Filo Voraz", [m("rep", add=3), {"st": [st("sangrado", 5, 0.35)]}])]),
          H("bar_grito", 12, "Grito de Guerra", "Tú y tus aliados cercanos infligís más daño y recibís un escudo.",
            [buff("bar_grito", 8, to="allies", r=10, mods={"dmg": 15}, name="Grito de Guerra"), escudo(10, 8, to="allies", r=10), recurso(30)], cd=20, rec=0.45, anim="shout", aim="self", fx="grito",
            aug=[("Clamor de los Caídos", [m("dur", 1.5), m("hp", 1.6)]), ("Alarido Aterrador", [{"add": [circulo(6, 0.4, st=st("miedo", 1.8), brk=10)], "txt": "aterroriza a los enemigos cercanos"}])]),
          H("bar_salto", 18, "Salto Demoledor", "Salta sobre una zona y la aplasta al caer.",
            [salto(9, 0.62), circulo(3.6, 2.9, at=0.62, brk=18, st=st("aturdido", 1.0))], cost=25, cd=12, rec=0.4, anim="leap", aim="point", rng=9, fx="salto",
            aug=[("Meteoro Viviente", [m("r", 1.35), {"st": [st("quemadura", 5, n=2)]}]), ("Doble Impacto", [{"add": [anillo(3.0, 6.0, 1.4, at=1.0, brk=8)], "txt": "genera una segunda onda exterior"}])]),
          H("bar_sed", 25, "Sed de Sangre", "Sacrificas vida para atacar más rápido y robar vida con cada golpe.",
            [paso("cost_hp", v=10), buff("bar_sed", 8, mods={"as": 25, "ls": 10, "crit": 10}, name="Sed de Sangre")], cd=22, rec=0.3, anim="shout", aim="self", fx="aura_sangre",
            aug=[("Hambre Eterna", [m("dur", 1.5)]), ("Pacto Carmesí", [{"add": [buff("imparable", 5)], "txt": "te vuelve imparable 5 s"}])]),
          H("bar_cadenas", 32, "Cadenas del Norte", "Lanza cadenas en abanico que enganchan a los enemigos y los atraen hacia ti.",
            [proy(1.5, n=3, ang=40, spd=24, rng=11, w=0.7, pierce=9, pull=9, brk=10, st=st("ralentizado", 2))], cost=15, cd=14, rec=0.45, anim="throw", fx="cadena",
            aug=[("Eslabón de Escarcha", [{"el": "hie"}, {"st": [st("frio", 5, n=3)]}]), ("Arrastre Brutal", [m("c", 1.7), {"st": [st("vulnerable", 6)]}])]),
          H("bar_ejecucion", 40, "Ejecución", "Un golpe brutal que inflige el doble a enemigos con menos del 35% de vida. Matar reinicia la habilidad.",
            [arco(3.4, 80, 4.6, at=0.4, brk=16, exec=[35, 2.0], resetkill=True)], cost=40, cd=10, rec=0.6, anim="2h_slam", fx="ejecucion",
            aug=[("Verdugo", [m("exec", add=10), m("c", 1.15)]), ("Festín", [{"healkill": 15, "txt": "matar cura un 15% de tu vida"}])]),
          H("bar_ira", 20, "Ira del Eclipse", "Durante 12 s creces, infliges un 30% más de daño, eres imparable y tus golpes básicos liberan ondas de choque.",
            [buff("bar_ira", 12, mods={"dmg": 30, "red": 15}, name="Ira del Eclipse", unstop=True, scale=1.25, basicadd=[linea(6, 2.2, 0.7, brk=3, el="som")])], cd=90, rec=0.6, anim="shout", aim="self", ult=True, fx="ira",
            aug=[("Coloso", [{"modbuff": {"red": 15}, "txt": "+15% de reducción de daño adicional"}]), ("Berserk", [{"modbuff": {"as": 30}, "txt": "+30% de velocidad de ataque"}])]),
          H("bar_cataclismo", 50, "Cataclismo", "Golpea la tierra tres veces, cada impacto con un anillo mayor que el anterior.",
            [circulo(4, 3.2, at=0.4, brk=20, st=st("derribado", 1.2)), anillo(3.5, 7, 3.2, at=0.85, brk=20, st=st("derribado", 1.2)), anillo(6.5, 10, 3.6, at=1.3, brk=25, st=st("aturdido", 1.5))],
            cd=80, rec=0.6, anim="2h_slam", aim="self", mv=0.0, ult=True, fx="cataclismo",
            aug=[("Fin de la Era", [m("c", 1.3)]), ("Tierra Quemada", [{"add": [zona(7, 6, 0.5, at=1.4, el="fue", st=st("quemadura", 4))], "txt": "deja el suelo ardiendo 6 s"}])]),
      ],
      [
          {"name": "Furia Sangrienta", "nodes": [
              T("Filo Sediento", 5, {"crit": 1}), T("Brazo de Oso", 5, {"atk%": 2}),
              T("Heridas Abiertas", 3, on=al("critico", [paso("status", id="sangrado", dur=5)], prob=0.34), txt="Los críticos tienen un {34r}% de probabilidad de causar Sangrado"),
              T("Torbellino Voraz", 3, sk="bar_torbellino", md=m("c", 1.10)),
              T("Golpes Certeros", 5, {"critd": 5}), T("Sed Insaciable", 3, {"ls": 1}),
              T("Verdugo Implacable", 3, sk="bar_ejecucion", md=m("c", 1.10)),
              T("Embriaguez de Batalla", 3, on=al("muerte", [buff("frenesi", 6)], prob=0.34), txt="Matar tiene un {34r}% de probabilidad de otorgar Frenesí"),
              T("Sangre por Sangre", 5, {"dmg_elite": 3}), T("Instinto Asesino", 3, {"as": 3}),
              T("Corazón del Berserker", 1, on=al("pasivo", cond="vida<50", mods={"dmg": 25, "ls": 8}), txt="Con menos del 50% de vida: +25% de daño y +8% de robo de vida")]},
          {"name": "Piel de Hierro", "nodes": [
              T("Pellejo Curtido", 5, {"def%": 3}), T("Constitución", 5, {"hp%": 2}),
              T("Aguante", 3, {"red": 1.5}), T("Rugido Protector", 3, sk="bar_grito", md=m("hp", 1.20)),
              T("Cicatrices", 5, {"r_all": 3}), T("Regeneración Salvaje", 3, {"regen%": 0.3}),
              T("Represalia", 3, {"thorns": 12}), T("Toro Imparable", 3, sk="bar_carga", md=m("cd", 0.92)),
              T("Raíces de la Montaña", 5, {"hp%": 2}), T("Mole", 3, {"brk": 8}),
              T("Último Aliento", 1, on=al("letal", [cura(35), buff("invulnerable", 2)], icd=120), txt="Un golpe letal te deja con un 35% de vida e invulnerable 2 s (cada 120 s)")]},
          {"name": "Señor de la Guerra", "nodes": [
              T("Zancada Larga", 5, {"area": 2}), T("Voz de Trueno", 3, sk="bar_grito", md=m("cd", 0.92)),
              T("Tierra Temblorosa", 3, sk="bar_sismo", md=m("c", 1.12)), T("Réplica", 3, sk="bar_sismo", md=m("r", 1.08)),
              T("Furia Contenida", 3, {"res": 8}), T("Rompemurallas", 5, {"brk": 6}),
              T("Impacto Colosal", 3, sk="bar_salto", md=m("c", 1.12)), T("Jefe de Clan", 3, {"cdr": 2}),
              T("Cazador de Gigantes", 5, {"dmg_boss": 3}), T("Cadena Pesada", 3, sk="bar_cadenas", md=m("cd", 0.90)),
              T("Heraldo del Cataclismo", 1, on=al("habilidad", [circulo(4, 1.6, brk=10, el="fue")], prob=0.30, icd=2), txt="Tus habilidades tienen un 30% de probabilidad de provocar una explosión de fuego a tu alrededor")]},
      ], body="hombre_enorme")

# ============================================================================ CABALLERO
clase("caballero", "Caballero", "Muralla viviente. Protege a los suyos y castiga a quien ose atacarlos.", "Tanque y control",
      {"id": "temple", "name": "Temple", "max": 100, "start": 100, "regen": 7, "hit": 3, "block": 6, "color": "#d8b04a"},
      {"hp": 160, "atk": 11, "def": 13, "ms": 4.8, "crit": 5, "blk": 10}, {"hp": 36, "atk": 2.05, "def": 2.2},
      "pesada", ["espada", "maza", "lanza"], "escudo",
      [accion("cab_b1", "Corte", [arco(2.6, 110, 0.95, at=0.18, brk=3)], rec=0.42, anim="1h_a", mv=0.5),
       accion("cab_b2", "Contracorte", [arco(2.6, 110, 0.95, at=0.18, brk=3)], rec=0.42, anim="1h_b", mv=0.5),
       accion("cab_b3", "Tajo de Acero", [arco(2.9, 130, 1.5, at=0.24, brk=6)], rec=0.55, anim="1h_c", mv=0.35)],
      [
          H("cab_golpe", 1, "Golpe de Escudo", "Aplasta con el escudo a los enemigos frente a ti y los aturde.",
            [arco(2.8, 110, 1.6, at=0.18, brk=18, kb=1.2, st=st("aturdido", 1.2))], cost=15, cd=6, rec=0.4, anim="shield_bash", fx="golpe_escudo",
            aug=[("Impacto Resonante", [m("r", 1.4), m("brk", 1.4)]), ("Bloque Reflejo", [{"add": [escudo(8, 5)], "txt": "te otorga un escudo del 8% de tu vida"}])]),
          H("cab_estocada", 4, "Estocada Firme", "Una estocada larga que atraviesa armaduras.",
            [linea(4.8, 1.3, 2.3, at=0.2, brk=8, st=st("armadura_rota", 8))], cost=18, cd=5, rec=0.42, anim="thrust", fx="estocada",
            aug=[("Punta de Tormenta", [{"el": "ray"}, {"st": [st("electrizado", 5, n=2)]}, m("rng", 1.4), m("r", 1.4)]), ("Triple Estocada", [m("rep", add=2), m("c", 0.55), {"every": 0.16}])]),
          H("cab_muro", 8, "Muro Inquebrantable", "Alza el escudo: recibes un 70% menos de daño y devuelves parte de él.",
            [buff("cab_muro", 3, mods={"red": 70, "thorns": 120}, name="Muro Inquebrantable", unstop=True)], cost=20, cd=14, rec=0.1, ch=3.0, anim="block", aim="self", mv=0.45, fx="muro",
            aug=[("Guardia Compartida", [{"add": [buff("fortaleza", 4, to="allies", r=7)], "txt": "los aliados cercanos ganan Fortaleza"}]), ("Espejo de Acero", [{"modbuff": {"thorns": 150}, "txt": "devuelve mucho más daño"}])]),
          H("cab_provocacion", 12, "Provocación", "Obliga a los enemigos cercanos a atacarte y refuerza tu defensa.",
            [provoca(7.5, 4), buff("cab_provocacion", 6, mods={"def%": 35}, name="Desafío"), circulo(7.5, 0.3, brk=6)], cd=15, rec=0.35, anim="shout", aim="self", fx="provocar",
            aug=[("Humillación", [{"st": [st("debilitado", 6)]}]), ("Desafío Eterno", [m("dur", 1.6)])]),
          H("cab_embestida", 18, "Embestida de Acero", "Carga con el escudo por delante, arrastrando a los enemigos.",
            [embestida(7.5, 18, 1.5, 1.8, brk=16, kb=3.0, st=st("ralentizado", 2))], cost=20, cd=10, rec=0.25, anim="shield_charge", fx="carga",
            aug=[("Ariete", [m("c", 1.5), m("brk", 1.5)]), ("Paso del Guardián", [m("charges", add=1)])]),
          H("cab_estandarte", 25, "Estandarte de Valor", "Clava un estandarte. Los aliados dentro de su área resisten más y regeneran vida.",
            [zona(6, 10, 0, tick=1.0, aura={"id": "cab_estandarte", "name": "Estandarte de Valor", "mods": {"def%": 25, "dmg": 8}}, heal=2.0)], cost=30, cd=25, rec=0.4, anim="plant", aim="self", fx="estandarte",
            aug=[("Bandera de Guerra", [{"modbuff": {"dmg": 10}, "txt": "+10% de daño adicional a los aliados"}]), ("Estandarte Sagrado", [m("hp", 2.0), m("r", 1.25)])]),
          H("cab_contra", 32, "Contraataque", "Durante un instante, si te golpean anulas el daño y respondes con un golpe devastador.",
            [paso("parry", dur=0.9, do=[arco(3.6, 160, 4.4, brk=24, st=st("aturdido", 1.4))])], cost=10, cd=9, rec=0.15, ch=0.9, anim="parry", aim="self", mv=0.2, fx="contra",
            aug=[("Reflejos del Veterano", [m("dur", 1.5)]), ("Respuesta Letal", [m("c", 1.5)])]),
          H("cab_juicio", 40, "Juicio de la Espada", "Cinco cortes encadenados de precisión perfecta.",
            [arco(3.1, 120, 1.15, rep=5, every=0.17, at=0.12, brk=5)], cost=35, cd=12, rec=0.35, anim="flurry", mv=0.3, fx="juicio",
            aug=[("Séptimo Corte", [m("rep", add=2)]), ("Sentencia de Luz", [{"el": "luz"}, {"st": [st("vulnerable", 6)]}])]),
          H("cab_bastion", 20, "Bastión Eterno", "Levanta una cúpula de acero espectral que hace invulnerables a los aliados en su interior.",
            [zona(5, 5, 0, tick=0.25, aura={"id": "invulnerable", "dur": 0.4}, block=True)], cd=110, rec=0.5, anim="plant", aim="self", ult=True, fx="cupula",
            aug=[("Ciudadela", [m("r", 1.4), m("dur", 1.3)]), ("Bastión Ardiente", [{"add": [zona(6, 5, 0.7, el="luz")], "txt": "abrasa a los enemigos con luz"}])]),
          H("cab_legion", 50, "Legión Espectral", "Cuatro caballeros espectrales cargan en paralelo arrollándolo todo.",
            [linea(14, 1.9, 3.4, at=0.35, off2=-3, brk=16, kb=2, el="luz"), linea(14, 1.9, 3.4, at=0.45, off2=-1, brk=16, kb=2, el="luz"),
             linea(14, 1.9, 3.4, at=0.45, off2=1, brk=16, kb=2, el="luz"), linea(14, 1.9, 3.4, at=0.35, off2=3, brk=16, kb=2, el="luz")],
            cd=90, rec=0.6, anim="command", ult=True, fx="legion",
            aug=[("Segunda Carga", [m("rep", add=1), m("c", 0.7), {"every": 0.9}]), ("Juramento de los Caídos", [{"add": [escudo(25, 10, to="allies", r=12)], "txt": "protege a los aliados con un escudo del 25%"}])]),
      ],
      [
          {"name": "Baluarte", "nodes": [
              T("Forja Interior", 5, {"def%": 3}), T("Corazón Firme", 5, {"hp%": 2}),
              T("Bloqueo Experto", 5, {"blk": 2}), T("Muro de Lanzas", 3, sk="cab_muro", md=m("cd", 0.92)),
              T("Escudo Reforzado", 3, {"blkp": 6}), T("Temple de Acero", 3, {"red": 1.5}),
              T("Guardia Vengativa", 3, on=al("bloqueo", [arco(3, 140, 0.8, brk=6)], prob=0.25, icd=1), txt="Bloquear tiene un {25r}% de probabilidad de responder con un golpe"),
              T("Provocador", 3, sk="cab_provocacion", md=m("cd", 0.90)),
              T("Resistencia Total", 5, {"r_all": 3}), T("Segunda Muralla", 3, {"shp": 6}),
              T("Inamovible", 1, on=al("pasivo", cond="quieto", mods={"red": 12, "blk": 15}), txt="Si llevas 0,7 s sin moverte: +12% de reducción de daño y +15% de bloqueo")]},
          {"name": "Espada Juramentada", "nodes": [
              T("Esgrima", 5, {"atk%": 2}), T("Filo Pulido", 5, {"crit": 1}),
              T("Estocada Profunda", 3, sk="cab_estocada", md=m("c", 1.12)), T("Penetración", 5, {"pen": 2}),
              T("Ritmo de Duelo", 3, {"as": 3}), T("Golpe Maestro", 5, {"critd": 5}),
              T("Contra Perfecta", 3, sk="cab_contra", md=m("cd", 0.90)), T("Cadena de Cortes", 3, sk="cab_juicio", md=m("c", 1.10)),
              T("Justa", 3, {"dmg_elite": 4}), T("Rompescudos", 3, {"brk": 8}),
              T("Duelista del Alba", 1, on=al("critico", [paso("cdr", v=0.6)], icd=0.3), txt="Cada crítico reduce 0,6 s la reutilización de tus habilidades")]},
          {"name": "Comandante", "nodes": [
              T("Voz de Mando", 5, {"cdr": 1.2}), T("Juramento", 5, {"healp": 3}),
              T("Bandera Alta", 3, sk="cab_estandarte", md=m("r", 1.10)), T("Marcha Forzada", 3, {"ms": 2}),
              T("Táctica", 3, {"res": 8}), T("Camaradería", 3, on=al("pasivo", cond="aliado<8", mods={"dmg": 3, "red": 2}), txt="+{3r}% de daño y +{2r}% de reducción con un aliado a menos de 8 m"),
              T("Escolta", 3, sk="cab_embestida", md=m("cd", 0.90)), T("Muro Humano", 3, {"hp%": 3}),
              T("Cazador de Bestias", 5, {"dmg_boss": 3}), T("Estandarte Eterno", 3, sk="cab_estandarte", md=m("dur", 1.12)),
              T("Señor de la Batalla", 1, on=al("habilidad", [escudo(6, 5, to="allies", r=8)], icd=6), txt="Usar una habilidad otorga un escudo del 6% a los aliados cercanos (cada 6 s)")]},
      ], body="hombre_fuerte")

# ============================================================================ ASESINO
clase("asesino", "Asesino", "Letal y escurridizo. Golpea desde la sombra y desaparece.", "Daño a un objetivo y movilidad",
      {"id": "energia", "name": "Energía", "max": 100, "start": 100, "regen": 14, "hit": 1, "color": "#c9d14a"},
      {"hp": 115, "atk": 14, "def": 7, "ms": 5.6, "crit": 10, "eva": 5}, {"hp": 25, "atk": 2.5, "def": 1.2},
      "ligera", ["dagas", "garras"], "veneno",
      [accion("ase_b1", "Tajo Rápido", [arco(2.2, 90, 0.68, at=0.12, brk=2)], rec=0.28, anim="dual_a", mv=0.65),
       accion("ase_b2", "Revés Bajo", [arco(2.2, 90, 0.68, at=0.12, brk=2)], rec=0.28, anim="dual_b", mv=0.65),
       accion("ase_b3", "Doble Filo", [arco(2.3, 100, 0.5, at=0.1, rep=2, every=0.1, brk=2)], rec=0.32, anim="dual_c", mv=0.6),
       accion("ase_b4", "Cruz Sombría", [arco(2.5, 120, 1.25, at=0.16, brk=4)], rec=0.42, anim="dual_x", mv=0.4)],
      [
          H("ase_punalada", 1, "Puñalada Trapera", "Apuñala a un enemigo. Por la espalda inflige el doble de daño.",
            [arco(2.6, 50, 2.2, at=0.14, brk=4, cap=1, back=2.0)], cost=22, cd=4, rec=0.3, anim="stab", fx="punalada",
            aug=[("Hoja Envenenada", [{"st": [st("veneno", 6, n=3)]}]), ("Golpe Vital", [m("c", 1.35)])]),
          H("ase_paso", 4, "Paso Sombrío", "Te teletransportas a la espalda del enemigo. Tu siguiente golpe será crítico.",
            [parpadeo(9, tgt="behind"), buff("ase_acecho", 3, mods={"crit": 100}, name="Acecho", once=True)], cost=15, cd=9, rec=0.1, anim="blink", aim="target", rng=9, fx="sombra_paso",
            aug=[("Doble Paso", [m("charges", add=1)]), ("Estela Cortante", [{"add": [circulo(2.6, 1.4)], "txt": "corta a los enemigos al aparecer"}])]),
          H("ase_cuchillos", 8, "Abanico de Cuchillos", "Lanza una lluvia de cuchillos en todas direcciones que causan Sangrado.",
            [proy(0.95, n=14, ang=360, spd=18, rng=6.5, w=0.35, st=st("sangrado", 5, 0.5), at=0.12)], cost=30, cd=7, rec=0.32, anim="spin_throw", aim="self", fx="cuchillos",
            aug=[("Acero Bumerán", [{"ret": True, "txt": "los cuchillos regresan"}]), ("Granizo de Acero", [m("n", add=6), m("c", 1.1)])]),
          H("ase_humo", 12, "Velo de Humo", "Una nube de humo te oculta en sigilo y ciega a los enemigos dentro.",
            [buff("sigilo", 4), zona(4, 4, 0, st=st("cegado", 2))], cost=20, cd=18, rec=0.15, anim="vanish", aim="self", fx="humo",
            aug=[("Humo Tóxico", [{"st": [st("veneno", 6, n=2)]}]), ("Velo Compartido", [{"add": [buff("sigilo", 3, to="allies", r=4)], "txt": "también oculta a los aliados"}])]),
          H("ase_hoja", 18, "Hojas Envenenadas", "Impregnas tus armas: cada golpe básico aplica Veneno.",
            [buff("ase_hoja", 10, mods={"dmg": 8}, name="Hojas Envenenadas", onhit=[st("veneno", 6)])], cd=16, rec=0.2, anim="buff", aim="self", fx="aura_veneno",
            aug=[("Toxina Lenta", [m("dur", 1.6)]), ("Veneno Paralizante", [{"onhit": [st("ralentizado", 2, 0.4)], "txt": "puede ralentizar"}])]),
          H("ase_danza", 25, "Danza de Filos", "Saltas entre hasta 6 enemigos cercanos cortándolos. Eres intocable durante la danza.",
            [paso("chain_dash", r=8, n=6, c=1.25, brk=3, every=0.14)], cost=35, cd=14, rec=0.2, anim="flurry", aim="self", fx="filos",
            aug=[("Coreografía Final", [m("n", add=3)]), ("Danza Sangrienta", [{"st": [st("sangrado", 5)]}, m("c", 1.1)])]),
          H("ase_marca", 32, "Marca Mortal", "Marca a un enemigo. Al terminar, la marca estalla con el 30% del daño que le hayas hecho.",
            [paso("deathmark", dur=6, pw=30, st=st("marcado", 6))], cost=20, cd=20, rec=0.2, anim="point", aim="target", rng=11, fx="marca",
            aug=[("Sentencia", [m("pw", 1.4)]), ("Contagio", [{"explode": 4, "txt": "la explosión alcanza a los enemigos cercanos"}])]),
          H("ase_trampa", 40, "Trampa de Espinas", "Coloca una trampa oculta que enraíza y desgarra.",
            [trampa(1.8, 25, [circulo(2.8, 2.6, st=[st("enraizado", 2.2), st("sangrado", 6, n=2)], brk=8)])], cost=15, cd=12, rec=0.25, anim="plant", aim="point", rng=7, fx="espinas",
            aug=[("Campo de Trampas", [m("charges", add=2)]), ("Espinas Umbrías", [m("c", 1.5), {"el": "som"}])]),
          H("ase_eclipse", 20, "Eclipse Interior", "Te fundes con la sombra: 8 s con más velocidad y dos clones que repiten tus golpes.",
            [buff("ase_eclipse", 8, mods={"ms": 25, "as": 20, "eva": 20}, name="Eclipse Interior", echo=0.5)], cd=90, rec=0.2, anim="buff", aim="self", ult=True, fx="eclipse",
            aug=[("Noche Larga", [m("dur", 1.4)]), ("Tercera Sombra", [{"modbuff": {"dmg": 20}, "txt": "+20% de daño durante el efecto"}])]),
          H("ase_milcortes", 50, "Mil Cortes", "Desatas una tormenta de cortes sobre un solo enemigo. Eres intocable mientras dura.",
            [buff("invulnerable", 1.9), arco(3.0, 70, 0.82, rep=18, every=0.1, at=0.1, brk=2, cap=1)], cd=75, ch=1.9, rec=0.25, anim="flurry", mv=0.0, ult=True, fx="mil_cortes",
            aug=[("Dos Mil Cortes", [m("rep", add=7)]), ("Corte Final", [{"add": [arco(4, 180, 5.0, at=2.0, brk=20)], "txt": "termina con un corte devastador"}])]),
      ],
      [
          {"name": "Veneno", "nodes": [
              T("Alquimia", 5, {"dot": 4}), T("Toxinas", 5, {"d_nat": 3}),
              T("Filo Tóxico", 3, on=al("golpe", [paso("status", id="veneno", dur=6)], prob=0.10), txt="{10r}% de probabilidad de aplicar Veneno al golpear"),
              T("Hojas Duraderas", 3, sk="ase_hoja", md=m("dur", 1.15)),
              T("Corrosión", 3, {"pen": 3}), T("Agonía Lenta", 3, {"dur": 6}),
              T("Plaga", 3, on=al("muerte", [circulo(3.5, 0.8, el="nat", st=st("veneno", 6, n=2))], prob=0.33), txt="Los enemigos que matas tienen un {33r}% de probabilidad de estallar en veneno"),
              T("Humo Denso", 3, sk="ase_humo", md=m("cd", 0.90)),
              T("Sangre Envenenada", 5, {"dot": 4}), T("Antídoto", 3, {"r_all": 4}),
              T("Rey de las Víboras", 1, on=al("pasivo", mods={"dot": 35, "d_nat": 15}), txt="+35% de daño en el tiempo y +15% de daño de naturaleza")]},
          {"name": "Sombra", "nodes": [
              T("Pies Ligeros", 5, {"ms": 1.5}), T("Reflejos", 5, {"eva": 1.2}),
              T("Paso Veloz", 3, sk="ase_paso", md=m("cd", 0.90)), T("Manto Oscuro", 3, {"d_som": 5}),
              T("Emboscada", 3, on=al("sigilo_fin", [buff("ase_emboscada", 4, mods={"dmg": 10}, name="Emboscada")]), txt="Al salir del sigilo: +{10r}% de daño durante 4 s"),
              T("Escurridizo", 3, on=al("esquiva", [recurso(8)]), txt="Esquivar un ataque te da {8r} de Energía"),
              T("Trampero Sombrío", 3, sk="ase_trampa", md=m("c", 1.15)), T("Sin Rastro", 3, {"red": 1.5}),
              T("Danza Nocturna", 3, sk="ase_danza", md=m("n", add=1)), T("Vigor Oscuro", 5, {"res": 5}),
              T("Uno con la Noche", 1, on=al("esquiva", [buff("sigilo", 1.5), cura(6)], icd=8), txt="Esquivar te oculta 1,5 s y cura un 6% de tu vida (cada 8 s)")]},
          {"name": "Filo", "nodes": [
              T("Precisión", 5, {"crit": 1.2}), T("Hoja Mortal", 5, {"critd": 6}),
              T("Puñalada Experta", 3, sk="ase_punalada", md=m("c", 1.12)), T("Manos Veloces", 5, {"as": 2}),
              T("Lluvia Afilada", 3, sk="ase_cuchillos", md=m("c", 1.12)), T("Tajo Profundo", 3, {"d_fis": 4}),
              T("Oportunista", 3, on=al("critico", [recurso(4)]), txt="Los críticos devuelven {4r} de Energía"),
              T("Debilidad Expuesta", 3, sk="ase_marca", md=m("cd", 0.90)),
              T("Matagigantes", 5, {"dmg_boss": 3}), T("Remate", 3, {"dmg_elite": 4}),
              T("Muerte Perfecta", 1, on=al("critico", [arco(2.6, 80, 0.9)], prob=0.35, icd=0.4), txt="Tus críticos tienen un 35% de probabilidad de golpear otra vez")]},
      ], body="mujer_agil")

# ============================================================================ MAGO
clase("mago", "Mago", "Domina el fuego, el hielo y el rayo para arrasar a distancia.", "Daño a distancia en área",
      {"id": "mana", "name": "Maná", "max": 120, "start": 120, "regen": 7, "hit": 3, "color": "#3f7dff"},
      {"hp": 100, "atk": 15, "def": 5, "ms": 4.9, "crit": 6}, {"hp": 22, "atk": 2.7, "def": 0.9},
      "tela", ["baston", "varita"], "orbe",
      [accion("mag_b1", "Descarga Arcana", [proy(0.95, spd=19, rng=12, w=0.45, el="ray", at=0.16, brk=2)], rec=0.42, anim="cast_a", mv=0.55),
       accion("mag_b2", "Descarga Arcana", [proy(0.95, spd=19, rng=12, w=0.45, el="ray", at=0.16, brk=2)], rec=0.42, anim="cast_b", mv=0.55),
       accion("mag_b3", "Descarga Doble", [proy(0.8, n=2, ang=14, spd=19, rng=12, w=0.45, el="ray", at=0.2, brk=2)], rec=0.5, anim="cast_c", mv=0.45)],
      [
          H("mag_bola", 1, "Bola de Fuego", "Lanza una bola de fuego que explota y prende a los enemigos.",
            [proy(2.3, spd=17, rng=13, w=0.55, ex=2.6, el="fue", at=0.2, brk=6, st=st("quemadura", 4))], cost=18, cd=3, rec=0.45, anim="cast_a", aim="dir", rng=13, fx="bola_fuego",
            aug=[("Trío Ígneo", [m("n", add=2), {"ang": 30}, m("c", 0.6)]), ("Corazón de Magma", [m("r", 1.4), {"add": [zona(2.4, 4, 0.4, o="impact", el="fue")], "txt": "deja un charco ardiente"}])]),
          H("mag_nova", 4, "Nova de Hielo", "Una explosión de hielo a tu alrededor que congela a los enemigos.",
            [circulo(5, 1.4, el="hie", at=0.15, brk=8, st=[st("congelado", 1.6), st("frio", 5, n=2)])], cost=25, cd=10, rec=0.35, anim="cast_aoe", aim="self", fx="nova_hielo",
            aug=[("Era Glacial", [m("r", 1.35)]), ("Doble Nova", [m("rep", add=1), {"every": 1.2}])]),
          H("mag_cadena", 8, "Cadena de Relámpagos", "Un relámpago que salta entre los enemigos.",
            [paso("chain", c=1.6, n=5, r=6, el="ray", at=0.15, brk=4, st=st("electrizado", 5))], cost=22, cd=6, rec=0.4, anim="cast_b", aim="target", rng=12, fx="cadena_rayo",
            aug=[("Tormenta Viva", [m("n", add=4)]), ("Sobrecarga", [m("c", 1.35), {"st": [st("aturdido", 0.6, 0.4)]}])]),
          H("mag_parpadeo", 12, "Parpadeo", "Te teletransportas una corta distancia.",
            [parpadeo(7.5)], cost=12, cd=8, rec=0.05, anim="blink", aim="dir", fx="parpadeo",
            aug=[("Doble Parpadeo", [m("charges", add=1)]), ("Rastro Glacial", [{"add": [circulo(3, 1.0, o="origin", el="hie", st=st("congelado", 1.2))], "txt": "congela el punto de partida"}])]),
          H("mag_muro", 18, "Muro de Llamas", "Levanta un muro de fuego que quema a quien lo cruce.",
            [zona(1.0, 6, 0.75, sh="wall", len=9, w=1.6, el="fue", st=st("quemadura", 4))], cost=28, cd=14, rec=0.45, anim="cast_aoe", aim="point", rng=9, fx="muro_fuego",
            aug=[("Muralla Infernal", [m("r", 1.4), m("dur", 1.25)]), ("Fuego Voraz", [m("c", 1.5)])]),
          H("mag_barrera", 25, "Barrera Arcana", "Te envuelve un escudo que estalla al romperse o agotarse.",
            [escudo(26, 7, burst=circulo(4, 2.0, el="ray", brk=8))], cost=25, cd=18, rec=0.2, anim="buff", aim="self", fx="barrera",
            aug=[("Barrera Compartida", [{"add": [escudo(14, 7, to="allies", r=8)], "txt": "también protege a los aliados"}]), ("Reacción Violenta", [m("c", 1.8)])]),
          H("mag_ventisca", 32, "Ventisca", "Una tormenta de hielo castiga una zona, ralentiza y termina congelando.",
            [zona(4.6, 6, 0.48, tick=0.5, el="hie", st=st("frio", 4))], cost=35, cd=15, rec=0.5, anim="cast_aoe", aim="point", rng=11, fx="ventisca",
            aug=[("Ojo Polar", [m("r", 1.35)]), ("Granizo Perforante", [m("c", 1.35), {"st": [st("armadura_rota", 6)]}])]),
          H("mag_rayo", 40, "Rayo Desintegrador", "Canaliza un rayo de energía pura que atraviesa todo.",
            [rayo(12, 1.2, 2.4, 0.72, tick=0.2, el="ray", brk=2)], cost=35, cd=14, ch=2.4, rec=0.15, anim="channel", mv=0.35, fx="rayo",
            aug=[("Prisma", [m("r", 1.6)]), ("Desintegración Total", [m("c", 1.35)])]),
          H("mag_meteoro", 20, "Meteoro", "Invoca un meteoro que arrasa una gran zona y deja el suelo en llamas.",
            [circulo(6, 9.0, o="aim", at=1.2, el="fue", brk=35, st=[st("quemadura", 6, n=3), st("derribado", 1.2)], mark=True), zona(5, 5, 0.6, o="aim", at=1.2, el="fue")],
            cd=70, rec=0.6, anim="cast_aoe", aim="point", rng=12, ult=True, fx="meteoro",
            aug=[("Lluvia de Meteoros", [m("rep", add=2), m("c", 0.5), {"every": 0.5, "jit": 4}]), ("Cometa de Hielo", [{"el": "hie"}, {"st": [st("congelado", 2)]}])]),
          H("mag_singularidad", 50, "Singularidad", "Abre un vórtice que absorbe a los enemigos y colapsa con una explosión colosal.",
            [zona(7, 3, 0.35, o="aim", tick=0.25, el="som", pull=3.2), circulo(7, 10, o="aim", at=3.0, el="ray", brk=35, st=st("aturdido", 1.5))],
            cd=85, rec=0.6, anim="cast_aoe", aim="point", rng=11, ult=True, fx="singularidad",
            aug=[("Horizonte de Sucesos", [m("r", 1.25), m("dur", 1.3)]), ("Colapso Estelar", [m("c", 1.3)])]),
      ],
      [
          {"name": "Piromancia", "nodes": [
              T("Ascuas", 5, {"d_fue": 3}), T("Combustión", 5, {"crit": 1}),
              T("Bola Mayor", 3, sk="mag_bola", md=m("c", 1.10)), T("Llama Persistente", 3, {"dot": 6}),
              T("Muro Voraz", 3, sk="mag_muro", md=m("c", 1.12)), T("Corazón Ardiente", 5, {"atk%": 2}),
              T("Ignición", 3, on=al("critico", [paso("status", id="quemadura", dur=5)], prob=0.34), txt="Los críticos tienen un {34r}% de probabilidad de causar Quemadura"),
              T("Lluvia de Fuego", 3, sk="mag_meteoro", md=m("cd", 0.92)),
              T("Calor Abrasador", 5, {"critd": 5}), T("Cenizas", 3, {"d_fue": 4}),
              T("Señor del Incendio", 1, on=al("muerte", [circulo(3.5, 1.6, el="fue", o="victim", st=st("quemadura", 4))], prob=0.5), txt="Los enemigos que matas tienen un 50% de probabilidad de explotar en llamas")]},
          {"name": "Criomancia", "nodes": [
              T("Escarcha", 5, {"d_hie": 3}), T("Piel de Hielo", 5, {"def%": 3}),
              T("Nova Veloz", 3, sk="mag_nova", md=m("cd", 0.90)), T("Frío Persistente", 3, {"dur": 6}),
              T("Barrera Gélida", 3, sk="mag_barrera", md=m("hp", 1.12)), T("Vitalidad Glacial", 5, {"hp%": 2}),
              T("Toque Helado", 3, on=al("golpe", [paso("status", id="frio", dur=4)], prob=0.12), txt="{12r}% de probabilidad de aplicar Frío al golpear"),
              T("Ventisca Eterna", 3, sk="mag_ventisca", md=m("dur", 1.12)),
              T("Hielo Quebradizo", 5, {"dmg_elite": 3}), T("Escudo de Escarcha", 3, {"shp": 8}),
              T("Cero Absoluto", 1, on=al("golpe", cond="objetivo:congelado", mods={"critd": 60, "crit": 20}), txt="Contra enemigos congelados: +20% de crítico y +60% de daño crítico")]},
          {"name": "Tempestad", "nodes": [
              T("Chispa", 5, {"d_ray": 3}), T("Mente Veloz", 5, {"cdr": 1.2}),
              T("Conductor", 3, sk="mag_cadena", md=m("n", add=1)), T("Flujo de Maná", 3, {"res": 8}),
              T("Dedos Rápidos", 3, {"as": 3}), T("Paso del Rayo", 3, sk="mag_parpadeo", md=m("cd", 0.90)),
              T("Electricidad Estática", 3, on=al("golpe", [paso("chain", c=0.5, n=3, r=6, el="ray")], prob=0.08, icd=0.3), txt="{8r}% de probabilidad de liberar un relámpago en cadena"),
              T("Haz Concentrado", 3, sk="mag_rayo", md=m("c", 1.10)),
              T("Azote de Titanes", 5, {"dmg_boss": 3}), T("Voltaje", 3, {"d_ray": 4}),
              T("Ojo de la Tormenta", 1, on=al("habilidad", [paso("cdr", v=1.0, other=True)], prob=0.4), txt="Tus habilidades tienen un 40% de probabilidad de reducir 1 s las demás")]},
      ], body="hombre_delgado")

# ============================================================================ CAZADOR
clase("cazador", "Cazador", "Maestro del arco, las trampas y las bestias. Nunca pierde un rastro.", "Daño a distancia y trampas",
      {"id": "foco", "name": "Concentración", "max": 100, "start": 100, "regen": 8, "hit": 4, "color": "#5fc36a"},
      {"hp": 110, "atk": 14, "def": 6, "ms": 5.3, "crit": 8, "eva": 3}, {"hp": 24, "atk": 2.5, "def": 1.1},
      "ligera", ["arco", "ballesta"], "carcaj",
      [accion("caz_b1", "Disparo", [proy(0.98, spd=26, rng=13, w=0.35, at=0.18, brk=2)], rec=0.42, anim="bow_a", mv=0.6),
       accion("caz_b2", "Disparo", [proy(0.98, spd=26, rng=13, w=0.35, at=0.18, brk=2)], rec=0.42, anim="bow_a", mv=0.6),
       accion("caz_b3", "Disparo Certero", [proy(1.45, spd=30, rng=14, w=0.4, at=0.24, pierce=2, brk=4)], rec=0.52, anim="bow_b", mv=0.45)],
      [
          H("caz_perforante", 1, "Disparo Perforante", "Una flecha tensada al máximo que atraviesa a todos los enemigos en línea.",
            [proy(2.4, spd=34, rng=15, w=0.6, pierce=99, at=0.28, brk=8)], cost=20, cd=5, rec=0.45, anim="bow_b", fx="flecha_perforante",
            aug=[("Punta de Hielo", [{"el": "hie"}, {"st": [st("frio", 5, n=3)]}]), ("Cuerda Tensa", [m("c", 1.35)])]),
          H("caz_salto", 4, "Salto Evasivo", "Saltas hacia atrás y dejas abrojos que ralentizan.",
            [embestida(6, 18, 0, 1, dir="back", inv=True), zona(2.6, 5, 0.25, o="origin", st=st("ralentizado", 1.5))], cost=12, cd=9, rec=0.1, anim="dodge_back", fx="salto_atras",
            aug=[("Abrojos Venenosos", [{"st": [st("veneno", 5)]}, m("r", 1.3)]), ("Disparo en Vuelo", [{"add": [proy(1.2, n=3, ang=24, spd=28, rng=12, at=0.15)], "txt": "disparas tres flechas al saltar"}])]),
          H("caz_lluvia", 8, "Lluvia de Flechas", "Una lluvia de flechas cae sobre la zona elegida.",
            [zona(4.2, 3, 0.62, tick=0.3, st=st("ralentizado", 1))], cost=28, cd=10, rec=0.5, anim="bow_up", aim="point", rng=13, fx="lluvia_flechas",
            aug=[("Diluvio", [m("dur", 1.5)]), ("Flechas Ígneas", [{"el": "fue"}, {"st": [st("quemadura", 4, 0.5)]}])]),
          H("caz_trampa", 12, "Trampa de Lobo", "Coloca un cepo que atrapa y hiere al primer enemigo que lo pise.",
            [trampa(1.6, 30, [circulo(2.0, 2.2, brk=8, st=st("enraizado", 2.6))])], cost=12, cd=12, rec=0.25, anim="plant", aim="point", rng=6, fx="cepo",
            aug=[("Red de Cepos", [m("charges", add=2)]), ("Cepo Explosivo", [m("c", 1.6), {"el": "fue"}, m("r", 1.5)])]),
          H("caz_explosiva", 18, "Flecha Explosiva", "Se clava en el objetivo y estalla causando gran daño en área.",
            [proy(2.9, spd=24, rng=13, w=0.5, ex=3.2, el="fue", at=0.22, brk=14, st=st("quemadura", 4))], cost=25, cd=9, rec=0.45, anim="bow_b", fx="flecha_explosiva",
            aug=[("Carga Hueca", [m("r", 1.3), m("brk", 1.5)]), ("Racimo", [{"add": [proy(0.7, n=6, ang=360, spd=14, rng=4, ex=1.6, el="fue", o="impact")], "txt": "lanza fragmentos explosivos"}])]),
          H("caz_companero", 25, "Compañero Salvaje", "Llama a un lobo fiel que lucha a tu lado.",
            [invoca("pet_lobo", 1, 28)], cost=30, cd=30, rec=0.4, anim="call", aim="self", fx="invocar_bestia",
            aug=[("Manada", [m("n", add=1)]), ("Alfa", [{"empower": 1.6, "txt": "el lobo es un 60% más poderoso"}])]),
          H("caz_marca", 32, "Marca del Cazador", "Marca a la presa: recibe más daño y tú golpeas más rápido.",
            [paso("status", id="marcado", dur=10), buff("caz_marca", 10, mods={"as": 15}, name="Instinto de Caza")], cost=10, cd=16, rec=0.15, anim="point", aim="target", rng=14, fx="marca",
            aug=[("Presa Fácil", [{"st": [st("armadura_rota", 10, n=2)]}]), ("Caza Mayor", [{"modbuff": {"dmg_boss": 15}, "txt": "+15% de daño a jefes"}])]),
          H("caz_rafaga", 40, "Ráfaga Múltiple", "Tres salvas de cinco flechas en abanico.",
            [proy(0.78, n=5, ang=42, spd=27, rng=12, at=0.18, rep=3, every=0.22, brk=2)], cost=35, cd=11, rec=0.35, anim="bow_rapid", mv=0.35, fx="rafaga",
            aug=[("Abanico Mortal", [m("n", add=2)]), ("Cuarta Salva", [m("rep", add=1)])]),
          H("caz_halcon", 20, "Halcón del Eclipse", "Un halcón espectral gigante arrasa todo a su paso.",
            [linea(16, 3.6, 8.5, at=0.55, el="som", brk=32, kb=2, st=st("vulnerable", 6), mark=True)], cd=75, rec=0.6, anim="bow_b", ult=True, fx="halcon",
            aug=[("Vuelo de Regreso", [m("rep", add=1), m("c", 0.65), {"every": 0.9}]), ("Garras del Alba", [{"el": "luz"}, m("c", 1.2)])]),
          H("caz_temporada", 50, "Temporada de Caza", "10 s sin coste de Concentración, más velocidad de ataque y flechas que se dividen.",
            [buff("caz_temporada", 10, mods={"as": 40, "crit": 15}, name="Temporada de Caza", free=True, split=2)], cd=95, rec=0.25, anim="buff", aim="self", ult=True, fx="temporada",
            aug=[("Veda Abierta", [m("dur", 1.35)]), ("Ojo de Águila", [{"modbuff": {"critd": 50}, "txt": "+50% de daño crítico"}])]),
      ],
      [
          {"name": "Puntería", "nodes": [
              T("Ojo Agudo", 5, {"crit": 1.2}), T("Cuerda Reforzada", 5, {"atk%": 2}),
              T("Perforación", 3, sk="caz_perforante", md=m("c", 1.12)), T("Puntas de Acero", 5, {"pen": 2}),
              T("Tiro Vital", 5, {"critd": 5}), T("Viento a Favor", 3, sk="caz_rafaga", md=m("c", 1.10)),
              T("Disparo Rápido", 3, {"as": 3}), T("Pólvora Refinada", 3, sk="caz_explosiva", md=m("r", 1.08)),
              T("Caza Mayor", 5, {"dmg_boss": 3}), T("Paciencia", 3, {"dmg_elite": 4}),
              T("Francotirador", 1, on=al("golpe", cond="lejos>8", mods={"dmg": 22}), txt="+22% de daño a enemigos a más de 8 m")]},
          {"name": "Trampero", "nodes": [
              T("Ingenio", 5, {"cdr": 1.2}), T("Mecanismos", 5, {"area": 2}),
              T("Cepo Reforzado", 3, sk="caz_trampa", md=m("c", 1.15)), T("Abrojos Largos", 3, sk="caz_salto", md=m("dur", 1.15)),
              T("Terreno Propicio", 3, {"dur": 6}), T("Lluvia Densa", 3, sk="caz_lluvia", md=m("c", 1.10)),
              T("Reciclaje", 3, {"res": 8}), T("Agilidad", 5, {"eva": 1.2}),
              T("Suelo Minado", 3, on=al("habilidad", [trampa(1.6, 12, [circulo(2.2, 1.2, el="fue")])], prob=0.10, icd=2), txt="Tus habilidades tienen un {10r}% de probabilidad de dejar una mina"),
              T("Superviviente", 3, {"hp%": 3}),
              T("Maestro Trampero", 1, on=al("golpe", cond="objetivo:control", mods={"dmg": 28}), txt="+28% de daño a enemigos enraizados, ralentizados o aturdidos")]},
          {"name": "Bestias", "nodes": [
              T("Vínculo", 5, {"summ": 5}), T("Vigor Animal", 5, {"hp%": 2}),
              T("Colmillos Afilados", 3, sk="caz_companero", md=m("cd", 0.90)), T("Instinto", 3, {"ms": 2}),
              T("Olfato", 3, {"mf": 4}), T("Llamada Salvaje", 3, sk="caz_companero", md=m("dur", 1.15)),
              T("Alas del Eclipse", 3, sk="caz_halcon", md=m("c", 1.10)), T("Comunión", 3, {"regen%": 0.3}),
              T("Dominio Bestial", 5, {"summ": 5}), T("Piel de Bestia", 3, {"def%": 4}),
              T("Señor de la Manada", 1, on=al("pasivo", cond="invocacion", mods={"dmg": 15, "as": 10}), txt="Con una bestia activa: +15% de daño y +10% de velocidad de ataque")]},
      ], body="mujer_atletica")

# ============================================================================ PALADÍN
clase("paladin", "Paladín", "Guerrero sagrado: cura, protege y quema a la oscuridad con luz.", "Apoyo, curación y daño sagrado",
      {"id": "fe", "name": "Fe", "max": 100, "start": 60, "regen": 4, "hit": 6, "color": "#ffd76a"},
      {"hp": 145, "atk": 12, "def": 11, "ms": 4.8, "crit": 5, "blk": 5}, {"hp": 33, "atk": 2.15, "def": 1.9},
      "pesada", ["maza", "espada", "gran_martillo"], "escudo",
      [accion("pal_b1", "Golpe Bendito", [arco(2.6, 105, 0.95, at=0.2, el="luz", brk=3)], rec=0.45, anim="1h_a", mv=0.5),
       accion("pal_b2", "Golpe Bendito", [arco(2.6, 105, 0.95, at=0.2, el="luz", brk=3)], rec=0.45, anim="1h_b", mv=0.5),
       accion("pal_b3", "Martillo del Alba", [circulo(2.6, 1.55, off=1.6, at=0.32, el="luz", brk=7)], rec=0.6, anim="1h_slam", mv=0.3)],
      [
          H("pal_martillo", 1, "Martillo Sagrado", "Lanza un martillo de luz que golpea a la ida y a la vuelta.",
            [proy(1.6, spd=17, rng=9, w=0.8, pierce=99, ret=True, el="luz", at=0.2, brk=6)], cost=16, cd=5, rec=0.4, anim="throw", fx="martillo_luz",
            aug=[("Martillo Orbital", [m("n", add=2), {"ang": 40}, m("c", 0.65)]), ("Peso de la Fe", [m("c", 1.3), m("brk", 1.6)])]),
          H("pal_sanar", 4, "Luz Sanadora", "Cura al aliado más herido (o a ti) y le otorga Regeneración.",
            [cura(22, to="lowest", r=12), buff("regeneracion", 6, to="lowest", r=12)], cost=25, cd=9, rec=0.4, anim="cast_a", aim="self", fx="curar",
            aug=[("Luz Compartida", [{"add": [cura(12, to="allies", r=10)], "txt": "cura también a los demás aliados"}]), ("Gracia", [m("hp", 1.45)])]),
          H("pal_consagrar", 8, "Consagración", "Santifica el suelo: daña a los enemigos y cura a los aliados.",
            [zona(4.3, 6, 0.55, tick=0.5, el="luz", heal=1.2)], cost=28, cd=12, rec=0.4, anim="plant", aim="self", fx="consagracion",
            aug=[("Tierra Santa", [m("r", 1.35)]), ("Fuego Purificador", [m("c", 1.4), {"st": [st("quemadura", 3, 0.4)]}])]),
          H("pal_escudo", 12, "Escudo Divino", "Protege a todos los aliados cercanos con un escudo de luz.",
            [escudo(18, 8, to="allies", r=10)], cost=30, cd=18, rec=0.35, anim="cast_aoe", aim="self", fx="escudo_luz",
            aug=[("Égida", [m("hp", 1.4)]), ("Purificación", [{"add": [paso("cleanse", to="allies", r=10)], "txt": "elimina los estados negativos"}])]),
          H("pal_carga", 18, "Carga Celestial", "Embistes envuelto en luz, derribando a los enemigos.",
            [embestida(8, 20, 1.8, 1.6, el="luz", brk=14, st=st("derribado", 0.9))], cost=18, cd=11, rec=0.25, anim="shield_charge", fx="carga_luz",
            aug=[("Estela Sagrada", [{"add": [zona(1.6, 4, 0.5, o="path", el="luz")], "txt": "deja un rastro de luz"}]), ("Rescate", [{"add": [cura(12, to="allies", r=5)], "txt": "cura a los aliados al llegar"}])]),
          H("pal_castigo", 25, "Castigo", "Un pilar de luz cae sobre el objetivo. Inflige más daño a no muertos y demonios.",
            [circulo(2.4, 3.3, o="aim", at=0.35, el="luz", brk=12, vs={"no-muerto": 1.5, "demonio": 1.5})], cost=24, cd=8, rec=0.45, anim="cast_b", aim="point", rng=11, fx="pilar_luz",
            aug=[("Tres Pilares", [m("rep", add=2), m("c", 0.55), {"every": 0.3, "jit": 2}]), ("Condena", [{"st": [st("vulnerable", 6)]}, m("c", 1.15)])]),
          H("pal_aura", 32, "Aura de Fervor", "Durante 15 s, los aliados infligen más daño y recuperan vida.",
            [buff("pal_aura", 15, to="allies", r=12, mods={"dmg": 12, "regen%": 1.0}, name="Aura de Fervor")], cost=30, cd=25, rec=0.35, anim="shout", aim="self", fx="aura_luz",
            aug=[("Fervor Marcial", [{"modbuff": {"as": 12}, "txt": "+12% de velocidad de ataque"}]), ("Aura Perpetua", [m("dur", 1.5)])]),
          H("pal_cadenas", 40, "Cadenas de Luz", "Encadena hasta a cinco enemigos cercanos al suelo.",
            [circulo(7, 1.9, el="luz", cap=5, brk=14, at=0.25, st=st("enraizado", 3))], cost=25, cd=14, rec=0.4, anim="cast_aoe", aim="self", fx="cadenas_luz",
            aug=[("Grilletes Eternos", [m("dur", 1.4), m("c", 1.2)]), ("Silencio Sagrado", [{"st": [st("silenciado", 3)]}])]),
          H("pal_alas", 20, "Alas del Alba", "Despliegas alas de luz: cada segundo curas a los aliados y quemas a los enemigos.",
            [buff("pal_alas", 10, mods={"red": 20, "ms": 15}, name="Alas del Alba", unstop=True), zona(7, 10, 0.75, tick=1.0, fol="self", el="luz", heal=3.0)], cd=100, rec=0.5, anim="ascend", aim="self", ult=True, fx="alas",
            aug=[("Alba Eterna", [m("dur", 1.35)]), ("Resurrección", [{"add": [paso("revive", r=12, hp=50)], "txt": "levanta a los aliados caídos"}])]),
          H("pal_juicio", 50, "Juicio Final", "Espadas de luz caen sobre todos los enemigos cercanos.",
            [circulo(9, 8.0, at=0.9, el="luz", brk=35, st=st("aturdido", 2.0), mark=True)], cd=90, rec=0.6, anim="cast_aoe", aim="self", ult=True, fx="juicio_final",
            aug=[("Segundo Veredicto", [m("rep", add=1), m("c", 0.65), {"every": 0.8}]), ("Absolución", [{"add": [cura(35, to="allies", r=14, at=0.9)], "txt": "cura un 35% a los aliados"}])]),
      ],
      [
          {"name": "Luz", "nodes": [
              T("Devoción", 5, {"healp": 4}), T("Plegaria", 5, {"res": 4}),
              T("Manos Sanadoras", 3, sk="pal_sanar", md=m("hp", 1.10)), T("Suelo Bendito", 3, sk="pal_consagrar", md=m("dur", 1.12)),
              T("Luz Interior", 3, {"regen%": 0.3}), T("Gracia Divina", 5, {"cdr": 1.2}),
              T("Milagro", 3, on=al("curar", [escudo(4, 5, to="lowest", r=12)], icd=3), txt="Tus curaciones otorgan un escudo del {4r}% (cada 3 s)"),
              T("Aura Radiante", 3, sk="pal_aura", md=m("cd", 0.90)),
              T("Santidad", 5, {"healp": 4}), T("Bendición", 3, {"shp": 8}),
              T("Faro de Esperanza", 1, on=al("aliado_bajo", [cura(25, to="lowest", r=15)], icd=30), txt="Cuando un aliado baja del 30% de vida, lo curas un 25% (cada 30 s)")]},
          {"name": "Castigo", "nodes": [
              T("Fervor", 5, {"d_luz": 3}), T("Fuerza Justa", 5, {"atk%": 2}),
              T("Martillo Pesado", 3, sk="pal_martillo", md=m("c", 1.12)), T("Mirada Severa", 5, {"crit": 1}),
              T("Condenación", 3, sk="pal_castigo", md=m("c", 1.12)), T("Ira Santa", 5, {"critd": 5}),
              T("Fulgor", 3, on=al("golpe", [circulo(2.4, 0.5, el="luz", o="victim")], prob=0.12, icd=0.3), txt="{12r}% de probabilidad de liberar un destello de luz"),
              T("Cruzada", 3, {"as": 3}),
              T("Azote de Sombras", 5, {"dmg_boss": 3}), T("Sin Piedad", 3, {"dmg_elite": 4}),
              T("Vengador del Alba", 1, on=al("pasivo", cond="recurso>70", mods={"dmg": 20, "d_luz": 10}), txt="Con más de 70 de Fe: +20% de daño y +10% de daño sagrado")]},
          {"name": "Protección", "nodes": [
              T("Armadura Bendita", 5, {"def%": 3}), T("Voluntad", 5, {"hp%": 2}),
              T("Égida Mayor", 3, sk="pal_escudo", md=m("hp", 1.12)), T("Guardián", 5, {"blk": 2}),
              T("Carga Veloz", 3, sk="pal_carga", md=m("cd", 0.90)), T("Escudo de Fe", 3, {"shp": 8}),
              T("Fe Inquebrantable", 3, {"red": 1.5}), T("Cadenas Firmes", 3, sk="pal_cadenas", md=m("cd", 0.90)),
              T("Resistencia Sagrada", 5, {"r_all": 3}), T("Mártir", 3, {"blkp": 6}),
              T("Intervención", 1, on=al("letal", [buff("invulnerable", 3), cura(30, to="allies", r=10)], icd=150), txt="Un golpe letal te vuelve invulnerable 3 s y cura un 30% a todos los aliados (cada 150 s)")]},
      ], body="mujer_fuerte")
