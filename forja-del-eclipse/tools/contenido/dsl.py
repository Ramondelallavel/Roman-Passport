"""Lenguaje declarativo del contenido de Forja del Eclipse.

Todas las acciones del juego (habilidades de jugador, ataques de enemigos y
patrones de jefe) se describen con los mismos "pasos". El motor del servidor
(server/internal/sim) los ejecuta y el cliente los usa para dibujar avisos y
efectos. Aquí solo hay ayudantes que devuelven diccionarios compactos.
"""

ELEMENTOS = ["fis", "fue", "hie", "ray", "som", "luz", "nat"]
NOMBRE_ELEM = {
    "fis": "físico", "fue": "de fuego", "hie": "de hielo", "ray": "de rayo",
    "som": "de sombra", "luz": "sagrado", "nat": "de naturaleza",
}


def _limpia(d):
    return {k: v for k, v in d.items() if v is not None and v is not False and v != [] and v != {}}


def st(id, dur=None, prob=None, pot=None, n=None):
    """Aplicación de un estado alterado: duración (s), probabilidad 0-1, potencia, cargas."""
    return _limpia({"id": id, "dur": dur, "p": prob, "pw": pot, "n": n})


def paso(k, **kw):
    kw["k"] = k
    s = kw.pop("st", None)
    if s is not None:
        kw["st"] = s if isinstance(s, list) else [s]
    return _limpia(kw)


# --- daño directo -----------------------------------------------------------
def arco(r, ang, c, **kw):
    return paso("hit", sh="arc", r=r, ang=ang, c=c, **kw)


def circulo(r, c, **kw):
    return paso("hit", sh="circle", r=r, c=c, **kw)


def linea(len, w, c, **kw):
    return paso("hit", sh="line", len=len, w=w, c=c, **kw)


def anillo(r2, r, c, **kw):
    return paso("hit", sh="ring", r2=r2, r=r, c=c, **kw)


def cruz(len, w, c, n=4, **kw):
    return paso("hit", sh="cross", len=len, w=w, c=c, n=n, **kw)


# --- proyectiles ------------------------------------------------------------
def proy(c, n=1, ang=0, spd=16, rng=14, w=0.45, **kw):
    return paso("proj", c=c, n=n, ang=ang or None, spd=spd, rng=rng, w=w, **kw)


# --- zonas, trampas, rayos --------------------------------------------------
def zona(r, dur, c=0, tick=0.5, **kw):
    return paso("zone", r=r, dur=dur, c=c or None, tick=tick, **kw)


def trampa(r, dur, do, **kw):
    return paso("trap", r=r, dur=dur, do=do, **kw)


def rayo(len, w, dur, c, tick=0.25, **kw):
    return paso("beam", len=len, w=w, dur=dur, c=c, tick=tick, **kw)


# --- movimiento -------------------------------------------------------------
def embestida(dist, spd=22, c=0, w=1.2, **kw):
    return paso("dash", dist=dist, spd=spd, c=c or None, w=w, **kw)


def salto(rng, dur=0.6, **kw):
    return paso("leap", rng=rng, dur=dur, **kw)


def parpadeo(rng, **kw):
    return paso("blink", rng=rng, **kw)


# --- apoyo ------------------------------------------------------------------
def buff(id, dur, to="self", mods=None, r=None, **kw):
    return paso("buff", id=id, dur=dur, to=to, mods=mods, r=r, **kw)


def cura(hp=0, c=0, to="self", r=None, **kw):
    return paso("heal", hp=hp or None, c=c or None, to=to, r=r, **kw)


def escudo(hp, dur, to="self", r=None, **kw):
    return paso("shield", hp=hp, dur=dur, to=to, r=r, **kw)


def invoca(u, n=1, dur=20, **kw):
    return paso("summon", u=u, n=n, dur=dur, **kw)


def provoca(r, dur, **kw):
    return paso("taunt", r=r, dur=dur, **kw)


def recurso(v, **kw):
    return paso("res", v=v, **kw)


def mecanica(m, **kw):
    p = {k: v for k, v in kw.items() if isinstance(v, (int, float)) and k not in ("at", "tele", "dmin", "dmax", "c")}
    resto = {k: v for k, v in kw.items() if k not in p}
    return paso("mech", m=m, pr=p or None, **resto)


def dice(txt, **kw):
    return paso("say", txt=txt, **kw)


# --- acciones ---------------------------------------------------------------
def accion(id, nombre, pasos, cd=0, cost=0, cast=0.0, rec=0.35, anim="atk1", aim="dir", rng=None,
           mv=None, ch=None, **kw):
    """Acción completa.

    cast: preparación antes del paso t=0;  rec: recuperación tras el último golpe
    ch: duración de canalización;  mv: multiplicador de velocidad durante la acción
    aim: dir | point | target | self
    """
    return _limpia({"id": id, "name": nombre, "cd": cd or None, "cost": cost or None, "cast": cast or None,
                    "rec": rec, "anim": anim, "aim": aim, "rng": rng, "mv": mv, "ch": ch, "steps": pasos, **kw})


# --- modificadores (talentos, aumentos, poderes) ----------------------------
def m(p, mul=None, add=None, **kw):
    return _limpia({"p": p, "mul": mul, "add": add, **kw})


ETIQ_MOD = {
    "c": "daño", "r": "área", "cd": "tiempo de reutilización", "cost": "coste", "dur": "duración",
    "n": "proyectiles", "rep": "impactos", "rng": "alcance", "pierce": "objetivos atravesados",
    "chain": "rebotes", "brk": "Quiebre", "charges": "cargas", "hp": "potencia", "cast": "preparación",
}


def texto_mod(md, estados):
    out = []
    p = md.get("p")
    if p:
        et = ETIQ_MOD.get(p, p)
        if "mul" in md:
            v = round((md["mul"] - 1) * 100)
            out.append(f"{'+' if v > 0 else '−'}{abs(v)}% de {et}")
        if "add" in md:
            v = md["add"]
            s = "s" if p == "cd" else ""
            out.append(f"{'+' if v > 0 else '−'}{abs(v)}{' ' + s if s else ''} {'de ' if p in ('cd', 'cost') else ''}{et}")
    if "st" in md:
        for s in md["st"]:
            e = estados[s["id"]]["name"]
            t = f"aplica {e}"
            if s.get("p", 1) < 1:
                t = f"{round(s['p'] * 100)}% de probabilidad de aplicar {e}"
            if s.get("dur"):
                t += f" ({s['dur']:g} s)"
            out.append(t)
    if "el" in md:
        out.append(f"el daño pasa a ser {NOMBRE_ELEM[md['el']]}")
    if "txt" in md:
        out.append(md["txt"])
    return "; ".join(out)
