#!/usr/bin/env python3
"""Genera data/*.json a partir de los módulos de contenido y valida todas las referencias.

Uso: python3 tools/contenido/build.py [--check]
"""
import hashlib
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))

import clases, clases2, objetos, unicos, enemigos, jefes, jefes2, regiones, misiones, economia, codice, estados  # noqa: E401,E402
from dsl import texto_mod  # noqa: E402
from esp import ART, FEM  # noqa: E402

for _x in regiones.REGIONES + jefes2.JEFES:
    if _x["id"] in ART:
        _x["art"] = ART[_x["id"]]
for _x in enemigos.ENEMIGOS:
    if _x["id"] in FEM:
        _x["fem"] = True

errores = []


def err(*a):
    errores.append(" ".join(str(x) for x in a))


ESTADOS = {e["id"]: e for e in estados.ESTADOS}
MASCOTAS = list(clases2.MASCOTAS) + list(unicos.MASCOTAS_OBJ)
PET = {p["id"]: p for p in MASCOTAS}
ENE = {e["id"]: e for e in enemigos.ENEMIGOS}
JEF = {j["id"]: j for j in jefes2.JEFES}
MAT = {m["id"]: m for m in economia.MATERIALES}
STATS = objetos.STATS
MODS_EXTRA = {"red", "healin", "hit", "xp", "pierce+", "dash+", "pot", "pot+", "cdr_ult", "summ_dur", "summ_max", "forge+", "chest_gold", "ms_ooc", "notrap", "dodge+", "aggro-", "reveal",
              "dodge_cd", "coop", "revive", "honor", "res_max", "dot_spd"}

PASOS = {
    "hit": {"sh", "r", "r2", "ang", "len", "w", "n", "c", "full"}, "proj": {"c", "n", "ang", "spd", "rng", "w", "home", "ret", "pierce", "chain", "ex"},
    "zone": {"r", "dur", "c", "tick", "fol", "sh", "len", "w", "aura", "heal", "mvspd", "pull", "block", "burst"}, "trap": {"r", "dur", "do", "n", "max", "arm"},
    "beam": {"len", "w", "dur", "c", "tick", "turn"}, "dash": {"dist", "spd", "c", "w", "inv", "re", "dir"}, "leap": {"rng", "dur", "hide", "re", "dir"}, "blink": {"rng", "tgt", "re"},
    "buff": {"id", "dur", "to", "mods", "r", "name", "unstop", "scale", "basicadd", "once", "onhit", "echo", "free", "split", "form", "el", "n", "max", "stealth", "imm"},
    "heal": {"hp", "c", "to", "r", "miss"}, "shield": {"hp", "dur", "to", "r", "burst", "c", "dmg"}, "summon": {"u", "n", "dur", "max", "cap"}, "taunt": {"r", "dur"},
    "res": {"v"}, "status": {"id", "dur", "n", "r", "to"}, "cdr": {"v", "other", "noult", "sk"}, "cost_hp": {"v"}, "parry": {"dur", "do", "proj"}, "chain": {"c", "n", "r"},
    "chain_dash": {"n", "c", "r", "every"}, "deathmark": {"dur", "pw"}, "cleanse": {"to", "r", "n"}, "revive": {"r", "hp", "n"}, "mech": {"m", "pr", "c", "u", "buff", "pat", "burn", "rev"}, "say": {"txt"},
    "die": set(), "half": set(), "steal": {"v"}, "recast": {"v"}, "tri": {"c", "r"}, "status_rand": {"ids", "dur"}, "extend": {"id", "v"}, "detonate": {"id", "c", "r"}, "swap": {"r"},
}
COMUN = {"k", "at", "rep", "every", "jit", "el", "brk", "kb", "pull", "cap", "back", "exec", "resetkill", "healkill", "healhit", "corpse", "vs", "spend", "leech", "mark", "off", "off2", "o", "st", "crit",
         "dmin", "dmax", "tele", "anim", "rot", "rnd", "all", "txt", "sty", "grow", "fx", "ang", "first", "front", "empower", "explode", "resetcd", "alt", "add", "onhit", "sil"}
MECS = {"runes", "stack", "spread", "tether", "prison", "pillars", "orbs", "polarity", "safe", "interrupt", "chase", "bomb", "rotate", "wall", "gaze", "hide", "adds", "arena", "bullets", "floor", "drag", "mirror", "grab", "dark", "multidash", "focus", "link"}
usados = {}


def ve_estado(s, donde):
    for x in (s if isinstance(s, list) else [s]):
        if x["id"] not in ESTADOS:
            err(donde, "estado desconocido", x["id"])


def ve_mods(m, donde):
    for k in m or {}:
        if k not in STATS and k not in MODS_EXTRA:
            err(donde, "estadística desconocida", k)


FAMILIAS = {m["fam"] for m in enemigos.ENEMIGOS}


def ve_pasos(ps, donde):
    for p in ps:
        if isinstance(p.get("vs"), dict):
            for f in p["vs"]:
                if f not in FAMILIAS: err(donde, "familia desconocida", f)
        k = p.get("k")
        if k not in PASOS:
            err(donde, "paso desconocido", k)
            continue
        for c in p:
            usados.setdefault(k, set()).add(c)
            if c not in PASOS[k] and c not in COMUN:
                err(donde, f"campo «{c}» no válido en paso {k}")
        if "st" in p:
            ve_estado(p["st"], donde)
        if k == "status" and p["id"] not in ESTADOS:
            err(donde, "estado", p["id"])
        if k == "status_rand":
            for i in p["ids"]:
                if i not in ESTADOS: err(donde, "estado", i)
        if k == "buff":
            ve_mods(p.get("mods"), donde)
        if k == "summon" and p["u"] not in PET and p["u"] not in ENE and p["u"] != "same":
            err(donde, "invocación desconocida", p["u"])
        if k == "mech":
            if p["m"] not in MECS: err(donde, "mecánica", p["m"])
            if p.get("u") and p["u"] not in ENE: err(donde, "unidad", p["u"])
            if p.get("buff") and p["buff"] not in ESTADOS: err(donde, "buff", p["buff"])
        for sub in ("do", "ex", "burst"):
            if isinstance(p.get(sub), list):
                ve_pasos(p[sub], donde + "/" + sub)


def ve_trig(on, donde):
    for t in on if isinstance(on, list) else [on]:
        ve_pasos(t.get("do", []), donde + "/on")
        ve_mods(t.get("mods"), donde + "/on")
        usados.setdefault("trigger", set()).add(t["ev"])
        if t.get("cond"):
            usados.setdefault("cond", set()).add(t["cond"])


# Ajuste fino de daño por clase, medido con cmd/simlab (los tanques pegan algo menos que los frágiles, pero no la mitad).
AJUSTE = {"caballero": 1.42, "barbaro": 1.22, "paladin": 1.14, "druida": 1.14, "forjarrunas": 1.10, "asesino": 0.94}


def ajusta(x, f):
    if isinstance(x, dict):
        if "k" in x and isinstance(x.get("c"), (int, float)):
            x["c"] = round(x["c"] * f, 3)
        for v in x.values(): ajusta(v, f)
    elif isinstance(x, (list, tuple)):
        for v in x: ajusta(v, f)


HAB = {}
for c in clases.CLASES:
    if c["id"] in AJUSTE:
        ajusta(c["basic"], AJUSTE[c["id"]]); ajusta(c["skills"], AJUSTE[c["id"]])
    for a in c["basic"]:
        ve_pasos(a["steps"], a["id"])
    for h in c["skills"]:
        HAB[h["id"]] = h
        ve_pasos(h["steps"], h["id"])
MODK = set()


def ve_md(md, donde):
    for x in md:
        MODK.update(x.keys())
        if "st" in x: ve_estado(x["st"], donde)
        if "add" in x and isinstance(x["add"], list): ve_pasos(x["add"], donde)
        if "onhit" in x: ve_estado([s for s in x["onhit"] if "id" in s and "k" not in s], donde)


for c in clases.CLASES:
    for h in c["skills"]:
        for a in h["aug"]:
            ve_md(a["mods"], h["id"])
            a["txt"] = "; ".join(t for t in (texto_mod(m, ESTADOS) for m in a["mods"]) if t).capitalize() + "."
    for b in c["tree"]:
        for t in b["nodes"]:
            ve_mods(t.get("mods"), t["name"])
            for s in (t.get("sk") or "").split(","):
                if s and s not in HAB: err(t["name"], "habilidad", s)
            if t.get("md"): ve_md(t["md"], t["name"])
            if t.get("on"): ve_trig(t["on"], t["name"])
for p in MASCOTAS:
    for a in p["attacks"]: ve_pasos(a["steps"], a["id"])
for e in enemigos.ENEMIGOS:
    for a in e["attacks"]: ve_pasos(a["steps"], a["id"])
    if e.get("on"): ve_trig(e["on"], e["id"])
for e in enemigos.ELITES:
    ve_mods(e["mods"], e["id"])
    if e.get("on"): ve_trig(e["on"], e["id"])
for j in jefes2.JEFES:
    for a in j["attacks"]: ve_pasos(a["steps"], a["id"])
    for f in j["phases"]: ve_pasos(f.get("enter", []), j["id"])
CON = {c["id"]: c for c in unicos.CONJUNTOS}


def ve_poder(p, donde):
    if not p: return
    ve_mods(p.get("mods"), donde)
    if p.get("on"): ve_trig(p["on"], donde)
    for s in (p.get("sk") or "").split(","):
        if s and s not in HAB: err(donde, "habilidad", s)
    if p.get("md"): ve_md(p["md"], donde)


for u in unicos.UNICOS:
    ve_mods(u["fix"], u["id"]); ve_poder(u["pow"], u["id"])
for c in unicos.CONJUNTOS:
    for k, p in c["b"].items():
        if p: ve_poder(p, c["id"])
MATS_USO = [(f"receta {r['id']}", r["mat"]) for r in economia.RECETAS] + [("ritual", economia.FORJA["ritual"]["mat"])] + [(t["id"], t["give"].get("mat", {})) for s in economia.TIENDAS.values() for t in s["items"]]
for d, ms in MATS_USO:
    for k in ms:
        if k not in MAT: err(d, "material", k)
for r in regiones.REGIONES:
    for s in r["secrets"]:
        for k in s.get("cost", {}):
            if k not in MAT: err(s["id"], "material", k)
        if s["rew"].get("codex") and s["rew"]["codex"] not in codice.PAGINAS: err(s["id"], "códice", s["rew"]["codex"])
        if s["rew"].get("codex") and len(codice.PAGINAS[s["rew"]["codex"]][2]) != s["n"]: err(s["id"], "páginas", s["n"], len(codice.PAGINAS[s["rew"]["codex"]][2]))
for n in economia.CONSTELACION:
    ve_mods(n["mods"], n["id"])
    for q in n["req"]:
        if q not in {x["id"] for x in economia.CONSTELACION}: err(n["id"], "requisito", q)

bases = objetos.bases()
ids = [b["id"] for b in bases] + [u["id"] for u in unicos.UNICOS] + [p["id"] for p in unicos.piezas_conjunto()]
if len(ids) != len(set(ids)): err("ids de objeto repetidos")

salida = {
    "clases": {"classes": clases.CLASES, "pets": MASCOTAS},
    "estados": estados.ESTADOS,
    "objetos": {"stats": STATS, "rarities": objetos.RAREZAS, "slots": objetos.RANURAS, "main": objetos.PRINCIPAL, "armor_w": objetos.PESO_ARM, "weapons": objetos.TIPOS_ARMA, "offs": objetos.TIPOS_SEC,
                "bases": bases, "uniques": unicos.UNICOS, "sets": unicos.CONJUNTOS, "set_items": unicos.piezas_conjunto(), "affixes": objetos.AFIJOS, "enchants": objetos.ENCANTOS, "gems": objetos.GEMAS, "gem_q": objetos.CALIDAD_GEMA},
    "enemigos": {"mobs": enemigos.ENEMIGOS, "elites": enemigos.ELITES},
    "jefes": jefes2.JEFES,
    "regiones": {"regions": regiones.REGIONES, "diffs": regiones.DIFICULTADES, "eclipse_affixes": regiones.AFIJOS_ECLIPSE, "events": regiones.SUCESOS},
    "misiones": {"chapters": misiones.CAPITULOS, "quests": misiones.MISIONES, "daily": misiones.DIARIAS, "weekly": misiones.SEMANALES, "guild": misiones.GREMIO},
    "economia": {"currencies": economia.MONEDAS, "materials": economia.MATERIALES, "forge": economia.FORJA, "loot": economia.BOTIN, "chests": economia.COFRES, "shops": economia.TIENDAS, "cosmetics": economia.COSMETICOS,
                 "season": economia.TEMPORADAS, "events": economia.EVENTOS, "prestige": economia.PRESTIGIO, "constellation": economia.CONSTELACION, "titles": economia.TITULOS, "achievements": economia.LOGROS,
                 "guilds": economia.GREMIOS, "pvp": economia.PVP, "abyss": economia.FOSA, "progress": economia.PROGRESO, "recipes": economia.RECETAS},
    "codice": {"pages": {k: {"name": v[0], "reg": v[1], "pages": v[2]} for k, v in codice.PAGINAS.items()}, "tips": codice.CONSEJOS},
}

def norm(x):
    if isinstance(x, dict): return {k: (v.replace("ñ", "n") if k == "id" and isinstance(v, str) else norm(v)) for k, v in x.items()}
    if isinstance(x, list): return [norm(v) for v in x]
    return x


salida = norm(salida)

if "--campos" in sys.argv:
    for k, v in sorted(usados.items()): print(k, sorted(v))
    print("MODS de habilidad", sorted(MODK))
if errores:
    print(f"{len(errores)} ERRORES")
    for e in errores[:80]: print(" -", e)
    sys.exit(1)

DESTINOS = [os.path.join(RAIZ, "server", "internal", "content", "data"), os.path.join(RAIZ, "client", "datos")]
for d in DESTINOS: os.makedirs(d, exist_ok=True)
h = hashlib.sha256()
tot = 0
for n in sorted(salida):
    s = json.dumps(salida[n], ensure_ascii=False, separators=(",", ":"), sort_keys=False)
    h.update(n.encode()); h.update(s.encode())
    tot += len(s.encode())
    if "--check" not in sys.argv:
        for d in DESTINOS:
            with open(os.path.join(d, n + ".json"), "w", encoding="utf-8") as f: f.write(s)
ver = {"version": 1, "hash": h.hexdigest()[:16], "files": sorted(salida)}
if "--check" not in sys.argv:
    for d in DESTINOS:
        with open(os.path.join(d, "version.json"), "w") as f: json.dump(ver, f, indent=0)
print("OK", ver["hash"], f"{tot/1024:.0f} KiB |", len(clases.CLASES), "clases,", len(HAB), "habilidades,", len(ids), "objetos,", len(ENE), "enemigos,", len(JEF), "jefes,", len(misiones.MISIONES), "misiones,", len(economia.LOGROS), "logros")
