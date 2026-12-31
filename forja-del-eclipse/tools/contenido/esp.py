"""Gramática para los textos que se componen solos: artículos, contracciones y singulares."""
import re

# Artículo de los nombres que no lo llevan escrito («el Bosque de los Condenados», «al Gólem del Invierno»)
ART = {
    "bosque": "el", "montanas": "las", "desierto": "el", "pantanos": "los", "congelado": "el", "muertos": "la", "dragon": "la", "eclipse": "el",
    "b_leviatan": "el", "b_skoll": "el", "b_golem_invierno": "el", "b_malachar": "el", "b_dragon_infernal": "el", "w_behemot": "el", "w_kraken": "el",
    "g_baluarte": "el", "g_belzaroth": "el", "g_hidra": "la", "g_coloso": "el", "e_espantajo": "el", "e_luna_sangre": "el",
}
# Criaturas con nombre femenino («a manos de una Araña Tejedora»)
FEM = {"m_arana", "m_bruja_zarzal", "m_vibora", "m_momia", "m_sanguijuela", "m_cosa", "m_bruja_cienaga", "m_arpia", "m_hechicera", "m_gargola", "m_abominacion",
       "m_cria", "m_salamandra", "m_sombra", "m_hoja_vacio", "m_urraca", "m_caravana", "m_pira", "m_cria_arana", "m_brasa"}


def con(prep, nombre, art=""):
    """con("de", "Bosque de los Condenados", "el") → «del Bosque de los Condenados»."""
    m = re.match(r"(El|La|Los|Las) (.+)", nombre)
    if m:
        art, nombre = m[1].lower(), m[2]
    if prep in ("a", "de") and art == "el":
        return {"a": "al", "de": "del"}[prep] + " " + nombre
    return " ".join(x for x in (prep, art, nombre) if x)


# Frases con número: cómo se dicen cuando el número es uno
UNO = {
    "Derrota a {n} jefes.": "Derrota a un jefe.",
    "Completa {n} mazmorras.": "Completa una mazmorra.",
    "Completa {n} mazmorras en menos de seis minutos.": "Completa una mazmorra en menos de seis minutos.",
    "Participa en la derrota de {n} jefes mundiales.": "Participa en la derrota de un jefe mundial.",
    "Atrapa a {n} Urracas Ladronas.": "Atrapa a una Urraca Ladrona.",
    "Derrota a {n} Cofres Mímicos.": "Derrota a un Cofre Mímico.",
    "Derrota a {n} jefes secretos distintos.": "Derrota a un jefe secreto.",
    "Gana {n} combates de honor.": "Gana un combate de honor.",
    "Completa {n} actividades en grupo.": "Completa una actividad en grupo.",
    "Reanima a {n} aliados.": "Reanima a un aliado.",
    "Ten {n} amigos en tu lista.": "Haz tu primer amigo.",
    "Gana {n} guerras de gremio.": "Gana una guerra de gremio.",
    "Asciende {n} veces de prestigio.": "Asciende de prestigio por primera vez.",
    "Completa {n} capítulos de la historia.": "Completa un capítulo de la historia.",
    "Fusiona con éxito {n} veces.": "Fusiona objetos con éxito una vez.",
    "Encanta objetos {n} veces.": "Encanta un objeto.",
    "Engarza {n} gemas.": "Engarza una gema.",
    "Consigue {n} objetos legendarios.": "Consigue un objeto legendario.",
    "Consigue {n} objetos míticos.": "Consigue un objeto mítico.",
    "Consigue {n} objetos ancestrales.": "Consigue un objeto ancestral.",
}


def cuenta(frase, n):
    """Pone el número en la frase, en singular si hace falta."""
    if n == 1 and frase in UNO:
        return UNO[frase]
    if n == 1 and frase.startswith("Descubre {n} secretos"):
        return frase.replace("{n} secretos", "un secreto")
    if n == 1 and "{n} " in frase and "({n} de" not in frase:
        raise SystemExit(f"falta el singular de «{frase}»")
    return frase.replace("{n}", f"{n:,}".replace(",", "."))
