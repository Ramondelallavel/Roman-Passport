"""Piezas comunes del bestiario: cabezas, alas, colas, pelajes, garras, gólems y esqueletos propios."""
import numpy as np
from cuerpo import Cuerpo, Rig
from esculpe import Modelo, mat, luz, fuego, rot, base_y, v3, Material
from piezas import *

_cu = {}


def humano(n, semilla=1, **k):
    """Modelo sobre un cuerpo humano (se comparte entre criaturas iguales)."""
    q = repr(sorted(k.items(), key=str))
    if q not in _cu:
        _cu[q] = Cuerpo(**k)
    c = _cu[q]
    m = Modelo(n, cuerpo=c, semilla=semilla)
    m.rig = c.rig.copia()
    m.meta = {'rig': 'human', 'marcha': c.marcha}
    a = Anat(c)
    a.m = m
    return m, a


def sin_cuerpo(n, semilla=1, **k):
    """Solo el esqueleto humano con otras proporciones: gólems, elementales, espíritus."""
    m, a = humano(n, semilla, **k)
    m.c0, m.c = m.c, None
    return m, a


def bestia(n, rig, L, semilla=1):
    m = Modelo(n, rig=rig, L=L, semilla=semilla)
    m.meta = {'rig': rig, 'marcha': 1.0}
    return m


def rig_nuevo(nombre, huesos):
    """Esqueleto propio: [(nombre, padre, (x, y, z)[, dirección])…]; los terminados en _l se duplican en espejo."""
    r = Rig.__new__(Rig)
    r.nombre, r.arts, r.h, r.p, r.G, r.i = nombre, {}, [], np.zeros(0, np.int64), np.zeros((0, 4, 4)), {}
    for h in huesos:
        n, p, pos = h[:3]
        d = h[3] if len(h) > 3 else (0, 1, 0)
        r.anade(n, p, pos, d)
        r.G[-1, :3, :3] = np.eye(3)
        if n.endswith('_l'):
            r.anade(n[:-2] + '_r', p[:-2] + '_r' if p and p.endswith('_l') else p, v3(*pos) * [-1, 1, 1])
            r.G[-1, :3, :3] = np.eye(3)
    return r


def cadena(p, pts, rad, huesos=None, fz=1., cara=None, **o):
    """Cápsulas encadenadas entre puntos; cada tramo pertenece a su hueso."""
    pts = [np.asarray(q, float) for q in pts]
    for i in range(len(pts) - 1):
        if np.linalg.norm(pts[i + 1] - pts[i]) < 1e-4:
            continue
        kw = dict(o)
        if huesos:
            kw['hueso'] = huesos[i]
        p.caps(pts[i], pts[i + 1], rad[i], rad[i + 1], fz, cara, **kw)
    return p


def marco(d, arriba=(0, 1, 0)):
    """Giro cuyo eje Z mira hacia d."""
    z = np.asarray(d, float)
    z = z / np.linalg.norm(z)
    x = np.cross(np.asarray(arriba, float), z)
    x = x / np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], 1)


# ───────────────────────── rasgos ─────────────────────────
def ojos_luz(m, a, c='#ff5a2a', r=1., malla='cuerpo', sube=0., k=1.):
    """Ojos encendidos en un rostro humano."""
    o, q = a.c.ojos['l']
    p = m.parte(luz(c, k), malla=malla, hueso='head', s=.01, sim=True)
    p.elipse(o + v3(.001, sube, q * .72), v3(q * 1.05, q * .62, q * .6) * r, rot(z=10))
    return p


def garras(m, a, mt, manos=1., pies=0., malla='cuerpo', r=.0095):
    e, j = a.e, m.rig.j
    if manos:
        p = m.parte(mt, malla=malla, sim=True, s=.01)
        for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            t, q = j(f'{f}_04_leaf_l'), j(f'{f}_03_l')
            d = (t - q) / np.linalg.norm(t - q)
            h = f if f in ('index', 'middle', 'thumb') else 'middle'
            p.tubo(q + d * .010 * e, t + v3(0, .004, 0) * e, t + d * .045 * manos * e - v3(0, .022, 0) * manos * e, r * e, .0008, hueso=f'{h}_03_l')
    if pies:
        p = m.parte(mt, malla=malla, sim=True, s=.01)
        b = j('ball_l')
        for i in range(3):
            x = (i - 1) * .030 * e
            o = v3(b[0] + x, .022 * e, b[2] + .045 * e)
            p.tubo(o, o + v3(x * .4, .016, .035 * pies) * e, o + v3(x * .7, -.018, .070 * pies) * e, .013 * e, .001, hueso='ball_l')
    return p


def pelaje(m, a, mt, off=.026, liso=.02, malla='cuerpo', y0=None, y1=None, k=.02):
    """Pelo corto por todo el cuerpo."""
    e = a.e
    p = m.parte(mt, malla=malla, piel='cuerpo', k=k)
    p.cuerpo(off * e, liso)
    if y1 is not None:
        p.plano((0, y1, 0), (0, 1, 0), op='&')
    if y0 is not None:
        p.plano((0, y0, 0), (0, -1, 0), op='&')
    return p


def dientes(m, g, n, r0, r1, ancho, mt=None, hueso='head', malla='cuerpo', abajo=True, t=1., curva_=.0):
    """Dos hileras de colmillos a los lados del hocico: g(x,y,z) pasa de coordenadas locales a globales."""
    p = m.parte(mt or mat('hueso', '#e0d4b4', sucio=.5), malla=malla, hueso=hueso, s=.01)
    s = -1 if abajo else 1
    for i in range(n):
        f = i / max(1, n - 1)
        z = r0[2] + (r1[2] - r0[2]) * f
        x, y = r0[0] + (r1[0] - r0[0]) * f, r0[1] + (r1[1] - r0[1]) * f
        l = ancho * (1.25 if i in (0, n - 1) else .8 + .3 * ((i * 7) % 3) / 2)
        for q in (-1, 1):
            p.tubo(g(q * x, y, z), g(q * x * 1.04, y + s * l * 1.2, z + .02), g(q * x * .96, y + s * l * 2.6, z - .03), l * .42 * t, l * .02 * t)
    return p


def cabeza_dragon(m, o, t, mt, vientre, ojo='#ffb02a', R=None, cuernos='atras', hueso='head', boca=None, malla='cuerpo', hocico=1., cuerno=None, brasa=None, puas=True, u=None):
    """Cabeza de dragón o lagarto mirando hacia +Z local."""
    R = np.eye(3) if R is None else R
    o = np.asarray(o, float)
    boca = boca or hueso
    g = lambda *x: o + R @ (v3(*x) * t)
    h = hocico
    p = m.parte(mt, k=.09 * t, hueso=hueso, s=.03 * t, malla=malla)
    p.elipse(g(0, .10, -.08), v3(.38, .34, .46) * t, R)
    p.caps(g(0, .10, .15), g(0, .015, .92 * h), .27 * t, .155 * t, .80, R @ v3(0, 1, 0))
    p.elipse(g(0, .085, .93 * h), v3(.175, .10, .13) * t, R, k=.06 * t)
    for s in (-1, 1):
        p.tubo(g(.10 * s, .22, .62 * h), g(.30 * s, .40, .26), g(.42 * s, .34, -.28), .055 * t, .045 * t, k=.05 * t)
        p.elipse(g(.28 * s, -.05, -.02), v3(.15, .17, .27) * t, R)
        p.elipse(g(.085 * s, .135, 1.01 * h), v3(.040, .032, .060) * t, R @ rot(y=20 * s), op='-', k=.02 * t, mat=mat('liso', '#120a08'))
        p.elipse(g(.27 * s, .165, .30), v3(.09, .075, .13) * t, R @ rot(y=24 * s), op='-', k=.03 * t, mat=mat('liso', '#1a0e0a'))
    p.caps(g(0, -.09, .1), g(0, -.115, 1.1 * h), .13 * t, .11 * t, .5, R @ v3(0, 1, 0), op='-', k=.02 * t, mat=mat('liso', '#3a100c'))
    q = m.parte(luz(ojo, .95), hueso=hueso, malla=malla, s=.01)
    for s in (-1, 1):
        q.elipse(g(.255 * s, .165, .30), v3(.055, .050, .085) * t, R @ rot(y=24 * s))
    dientes(m, g, 5, (.135, -.055, .92 * h), (.21, -.05, .22), .048, hueso=hueso, malla=malla, t=t)
    j = m.parte(vientre, k=.07 * t, hueso=boca, s=.03 * t, malla=malla)
    j.caps(g(0, -.19, .02), g(0, -.225, .84 * h), .20 * t, .105 * t, .62, R @ v3(0, 1, 0))
    j.caps(g(0, -.12, .15), g(0, -.15, .84 * h), .125 * t, .07 * t, .5, R @ v3(0, 1, 0), op='-', k=.03 * t, mat=brasa or mat('piel', '#8a2a24', sucio=.2))
    dientes(m, g, 4, (.085, -.17, .84 * h), (.155, -.15, .28), .040, hueso=boca, malla=malla, abajo=False, t=t)
    if brasa is not None:
        m.parte(brasa, hueso=hueso, malla=malla, s=.01).elipse(g(0, -.09, .22), v3(.12, .05, .30) * t, R)
    c = m.parte(cuerno or mat('hueso', '#8a7a62'), hueso=hueso, malla=malla, k=.02 * t, s=.02)
    for s in (-1, 1):
        if cuernos in ('atras', 'corona'):
            c.tubo(g(.22 * s, .34, -.22), g(.46 * s, .66, -.60), g(.36 * s, .56, -1.20), .095 * t, .006 * t, .9)
            c.tubo(g(.31 * s, .20, -.30), g(.52 * s, .34, -.58), g(.52 * s, .20, -.90), .06 * t, .004 * t)
        if cuernos == 'corona':
            c.tubo(g(.10 * s, .42, -.15), g(.18 * s, .74, -.36), g(.12 * s, .92, -.72), .06 * t, .004 * t)
            c.tubo(g(.34 * s, .04, -.26), g(.60 * s, .04, -.46), g(.66 * s, -.12, -.72), .055 * t, .004 * t)
        if cuernos == 'arriba':
            c.tubo(g(.20 * s, .36, -.12), g(.50 * s, .66, -.22), g(.34 * s, 1.10, -.10), .09 * t, .005 * t)
        if cuernos == 'carnero':
            c.tubo(g(.26 * s, .30, -.18), g(.80 * s, .60, -.55), g(.72 * s, -.02, -.45), .11 * t, .03 * t).tubo(g(.72 * s, -.02, -.45), g(.66 * s, -.30, -.15), g(.74 * s, -.05, .16), .055 * t, .005 * t)
        if puas:
            for i in range(3):
                c.tubo(g(.30 * s, -.12 + .02 * i, -.05 - .13 * i), g(.40 * s, -.15, -.16 - .14 * i), g(.45 * s, -.17 + .05 * i, -.32 - .15 * i), .035 * t, .003 * t)
    if puas:
        for i in range(4):
            c.tubo(g(0, .30 - .02 * i, .42 - .17 * i), g(0, .40, .36 - .18 * i), g(0, .42 + .02 * i, .22 - .19 * i), .03 * t, .003 * t)
    return g


def cabeza_lobo(m, o, t, mt, ojo='#ffd23a', R=None, hueso='head', boca=None, malla='cuerpo', oreja=1., claro=None):
    R = np.eye(3) if R is None else R
    o = np.asarray(o, float)
    boca = boca or hueso
    g = lambda *x: o + R @ (v3(*x) * t)
    p = m.parte(mt, k=.10 * t, hueso=hueso, s=.03 * t, malla=malla)
    p.elipse(g(0, .10, -.05), v3(.36, .34, .42) * t, R)
    p.caps(g(0, .06, .22), g(0, -.02, .82), .22 * t, .125 * t)
    for s in (-1, 1):
        p.elipse(g(.24 * s, -.06, .02), v3(.20, .22, .30) * t, R)
        p.tubo(g(.10 * s, .20, .45), g(.20 * s, .30, .26), g(.32 * s, .26, .02), .055 * t, .04 * t, k=.05 * t)
        p.elipse(g(.185 * s, .13, .33), v3(.055, .045, .07) * t, R, op='-', k=.03 * t, mat=mat('liso', '#0e0a0a'))
        e = m.parte(mt, hueso=hueso, malla=malla, k=.01 * t)
        e.prisma(poli((.13, 0), (.10, .22), (0, .46 * oreja), esp=True) * t, g(.22 * s, .30, -.10), .035 * t, R @ rot(z=-18 * s, x=-8, y=20 * s), bisel=.5, curva=.3 * t)
    p.elipse(g(0, .04, .90), v3(.075, .06, .06) * t, R, op='p', off=.03 * t, mat=mat('liso', '#141010', rug=.3))
    p.caps(g(0, -.10, .1), g(0, -.13, .95), .10 * t, .09 * t, .5, R @ v3(0, 1, 0), op='-', k=.02 * t, mat=mat('liso', '#3a100e'))
    q = m.parte(luz(ojo, .95), hueso=hueso, malla=malla, s=.01)
    for s in (-1, 1):
        q.elipse(g(.18 * s, .13, .325), v3(.040, .030, .055) * t, R)
    dientes(m, g, 5, (.095, -.075, .80), (.17, -.07, .24), .038, hueso=hueso, malla=malla, t=t)
    j = m.parte(claro or mt, k=.05 * t, hueso=boca, s=.03 * t, malla=malla)
    j.caps(g(0, -.19, .02), g(0, -.21, .74), .15 * t, .075 * t, .7, R @ v3(0, 1, 0))
    dientes(m, g, 4, (.060, -.17, .74), (.12, -.16, .28), .030, hueso=boca, malla=malla, abajo=False, t=t)
    return g


# ───────────────────────── alas y colas ─────────────────────────
def alas(m, a, mt, borde, env=1.5, estilo='membrana', y=None, z=None, malla='cuerpo', caida=1., roto=0):
    """Alas a la espalda de un humanoide (huesos ala_1…3)."""
    e, j = a.e, m.rig
    y = a.hombro[1] - .02 * e if y is None else y
    z = a.torso(a.pecho[1] + .1 * e)[0] - a.torso(a.pecho[1] + .1 * e)[2] - .03 * e if z is None else z
    E = env * e
    o = v3(.06 * e, y, z)
    P = [o, o + v3(.36, .32, -.06) * E, o + v3(.72, .24, -.09) * E]
    for s, l in ((1, 'l'), (-1, 'r')):
        for i in range(3):
            j.anade(f'ala_{i + 1}_{l}', f'ala_{i}_{l}' if i else 'spine_03', P[i] * [s, 1, 1], (s, .3, 0))
    m.meta['alas'] = True
    x1, x2 = P[1][0], P[2][0]

    def piel(V, idx):
        x = np.abs(V[:, 0])
        s2, s3 = np.clip((x - x1 + .10 * E) / (.20 * E), 0, 1), np.clip((x - x2 + .08 * E) / (.16 * E), 0, 1)
        w = np.zeros((len(V), len(idx)))
        for l, q in (('l', V[:, 0] >= 0), ('r', V[:, 0] < 0)):
            w[q, idx['ala_1_' + l]] = (1 - s2)[q]
            w[q, idx['ala_2_' + l]] = (s2 * (1 - s3))[q]
            w[q, idx['ala_3_' + l]] = (s2 * s3)[q]
        return w
    R = rot(y=11)
    m.fino = 400
    if estilo == 'membrana':
        F = np.array([(0, .03), (.36, .32), (1.0, .14), (.77, -.04), (.80, -.38 * caida), (.56, -.24), (.48, -.62 * caida), (.28, -.38), (.10, -.55 * caida), (0, -.28)])
        if roto:
            F = np.insert(F, 6, [(.60, -.42), (.575, -.30), (.52, -.44)], 0)
        p = m.parte(mt, piel=piel, sim=True, k=.004, malla=malla)
        p.prisma(poli(*F) * E, o, .0085 * e, R)
        q = m.parte(borde, piel=piel, sim=True, k=.012 * e, malla=malla)
        W = lambda x, y_: o + R @ (v3(x, y_, 0) * E)
        q.caps(W(0, .02), W(.36, .32), .032 * e, .026 * e).tubo(W(.36, .32), W(.70, .36), W(1.0, .14), .022 * e, .005 * e)
        for x, y_ in ((.80, -.38 * caida), (.48, -.62 * caida), (.10, -.55 * caida)):
            q.tubo(W(.36, .32), W((.36 + x) / 2 + .05, (.32 + y_) / 2 + .05), W(x, y_), .017 * e, .004 * e)
        q.tubo(W(.36, .32), W(.35, .40), W(.41, .46), .022 * e, .002 * e)
    else:
        p = m.parte(mt, piel=piel, sim=True, k=.002, malla=malla)
        q = m.parte(borde, piel=piel, sim=True, k=.02 * e, malla=malla)
        W = lambda x, y_, zz=0.: o + R @ (v3(x, y_, zz) * E)
        q.caps(W(0, 0), W(.36, .32), .036 * e, .030 * e).tubo(W(.36, .32), W(.60, .37), W(.78, .27), .028 * e, .012 * e)
        filas = [(11, .52, .135, 0.), (10, .33, .115, .020), (9, .20, .100, .036)]
        for f, (n, l, an, dz) in enumerate(filas):
            for i in range(n):
                t = i / (n - 1)
                if roto and f == 0 and i in (3, 4, 7):
                    continue
                b = W(.05 + .31 * t / .5, .02 + .30 * t / .5, dz) if t < .5 else W(.36 + .42 * (t - .5) * 2, .32 - .05 * (t - .5) * 2, dz)
                g = np.radians(-100 + 82 * t ** 1.4)
                d = v3(np.cos(g), np.sin(g), 0)
                L = l * E * (.72 + .42 * t) * caida
                p.prisma(poli((.0, 0), (an * .5 * E, .18 * L), (an * .52 * E, .80 * L), (0, L), esp=True) * [.78, 1], b + v3(0, 0, -.007 * (i % 2)) * e, .0075 * e, R @ base_y(d, (0, 0, 1)), bisel=.12, mat=None if f == 0 else borde if f == 2 else None)
    return P


def cola(m, a, mt, largo=.9, r=.085, puas=None, malla='cuerpo', sube=0., punta=.012):
    """Cola de cuatro huesos."""
    e, j = a.e, m.rig
    y, z = a.pelvis[1] + .02 * e, a.torso(a.pelvis[1])[0] - a.torso(a.pelvis[1])[2] * .55
    P = [v3(0, y, z)]
    for i in range(1, 6):
        t = i / 5
        P.append(v3(0, y - (y - .12 * e) * min(1, t * 1.05) ** .8 * (1 - sube) + sube * .25 * e * t, z - largo * e * t))
    for i in range(4):
        j.anade(f'cola_{i + 1}', f'cola_{i}' if i else 'pelvis', P[i], P[i + 1] - P[i])
    m.meta['cola'] = True
    hs = ['cola_1', 'cola_2', 'cola_3', 'cola_4', 'cola_4']
    R = [r * e * (1 - i / 5) ** .8 + punta * e for i in range(6)]
    p = m.parte(mt, k=.03 * e, s=.04 * e, malla=malla)
    cadena(p, P, R, hs)
    if puas is not None:
        q = m.parte(puas, s=.02, malla=malla, k=.005)
        for i in range(5):
            for f in (.2, .7):
                b = P[i] + (P[i + 1] - P[i]) * f
                h = R[i] * 1.5
                q.tubo(b + v3(0, R[i] * .7, 0), b + v3(0, R[i] + h * .5, -.01), b + v3(0, R[i] + h, -h * .5), h * .30, h * .02, hueso=hs[i])
    return P


# ───────────────────────── gólems ─────────────────────────
def golem(m, a, mt, junta, brillo, forma='roca', ancho=1., cabeza=True, puno=1., malla='cuerpo'):
    """Cuerpo de bloques sobre el esqueleto humano: roca, hielo, metal o sillares."""
    e, j, al = a.e, m.rig.j, np.random.default_rng(7)
    w = ancho * e
    P = lambda h, k=.03, **o: m.parte(mt, k=k * e, hueso=h, s=.02, malla=malla, **o)
    giro = lambda k=14: rot(*(al.random(3) - .5) * 2 * k)

    def bulto(p, c, r, R=None, **o):
        r = np.asarray(r, float)
        R = giro() if R is None else R
        if forma == 'roca':
            p.caja(c, r * .92, min(r) * .55, R, tx=.12, **o)
        elif forma == 'sillar':
            p.caja(c, r * .92, min(r) * .14, R, **o)
        elif forma == 'metal':
            p.caja(c, r * .92, min(r) * .38, R, tx=.1, tz=.05, **o)
        else:  # cristal
            f = poli((r[0], -r[1] * .35), (r[0] * .82, r[1] * .45), (r[0] * .3, r[1] * 1.05), (-r[0] * .45, r[1] * .85), (-r[0], r[1] * .2), (-r[0] * .75, -r[1] * .7), (r[0] * .1, -r[1] * 1.05))
            p.prisma(f, c, r[2], R, bisel=1.15, **o)

    pc, ci, pe = a.pecho, a.cintura, a.pelvis
    # tronco
    t = P('spine_03')
    bulto(t, pc + v3(0, .10, .03) * e, v3(.27, .20, .20) * w, rot(x=8))
    for s in (-1, 1):
        bulto(t, pc + v3(.14 * s, .16, .10) * e, v3(.14, .12, .10) * w)
        bulto(t, pc + v3(.15 * s, .16, -.10) * e, v3(.15, .13, .10) * w)
    bulto(P('spine_02'), ci + v3(0, .02, .01) * e, v3(.19, .11, .15) * w)
    bulto(P('pelvis'), pe + v3(0, .02, 0) * e, v3(.20, .11, .15) * w)
    n = m.parte(junta, k=.05 * e, s=.05, malla=malla)
    n.caps(pe, ci, .13 * w, .12 * w, hueso='spine_01').caps(ci, pc + v3(0, .1, 0) * e, .13 * w, .19 * w, hueso='spine_02').caps(pc + v3(0, .12, 0) * e, a.cab, .13 * w, .08 * w, hueso='neck_01')
    n2 = m.parte(junta, k=.03 * e, s=.04, malla=malla, sim=True)
    cadena(n2, [a.hombro, a.codo, a.muneca, a.muneca + v3(.09, 0, 0) * e], [.095 * w, .075 * w, .075 * w, .06 * w], ['upperarm_l', 'lowerarm_l', 'hand_l'])
    cadena(n2, [a.cadera, a.rodilla, a.tobillo], [.11 * w, .085 * w, .075 * w], ['thigh_l', 'calf_l'])
    # extremidades
    q = P('hombro_l', sim=True)
    bulto(q, a.hombro + v3(.05, .05, 0) * e, v3(.17, .15, .165) * w)
    bulto(q, a.hombro + v3(.0, .13, -.02) * e, v3(.10, .07, .11) * w)
    q = P('upperarm_l', sim=True)
    bulto(q, a.hombro + (a.codo - a.hombro) * .62, v3(.12, .105, .105) * w)
    q = P('lowerarm_l', sim=True)
    L = np.linalg.norm(a.muneca - a.codo)
    bulto(q, a.codo + v3(L * .32, 0, 0), v3(L * .36, .125 * w, .125 * w))
    bulto(q, a.codo + v3(L * .78, .0, 0), v3(L * .30, .15 * w, .145 * w))
    q = P('hand_l', sim=True)
    bulto(q, a.muneca + v3(.09, 0, 0) * w, v3(.10, .10, .115) * w * puno)
    for i in range(3):
        bulto(q, a.muneca + v3(.19 * w / e * (puno * .5 + .5), -.01, (i - 1) * .072 * puno) * e, v3(.055, .055, .036) * w * puno, hueso='middle_01_l')
    bulto(q, a.muneca + v3(.10, -.02, .13 * puno) * e, v3(.050, .040, .045) * w * puno, hueso='thumb_01_l')
    q = P('thigh_l', sim=True)
    bulto(q, a.cadera + (a.rodilla - a.cadera) * .48 + v3(.01, 0, .01), v3(.125 * w, .17 * e, .13 * w))
    q = P('calf_l', sim=True)
    bulto(q, a.rodilla + v3(0, .0, .05) * e, v3(.085, .08, .07) * w)
    bulto(q, a.rodilla + (a.tobillo - a.rodilla) * .62, v3(.125 * w, .15 * e, .13 * w))
    q = P('foot_l', sim=True)
    bulto(q, v3(a.tobillo[0], .055 * e, a.tobillo[2] + .05 * e), v3(.115 * w, .055 * e, .16 * w), rot(y=6))
    if cabeza:
        c = a.cc + v3(0, -.01, .02) * e
        q = P('head')
        bulto(q, c, v3(.115, .125, .12) * w, rot(x=6))
        bulto(q, c + v3(0, -.085, .05) * e, v3(.085, .045, .075) * w, rot(x=4))
        bulto(q, c + v3(0, .045, .075) * e, v3(.105, .032, .06) * w, rot(x=10))
        for s in (-1, 1):
            q.elipse(c + v3(.045 * s, .002, .125) * w, v3(.034, .022, .05) * w, rot(z=-14 * s), op='-', mat=mat('liso', '#120c0a'))
        o = m.parte(brillo, hueso='head', s=.01, malla=malla)
        for s in (-1, 1):
            o.elipse(c + v3(.045 * s, .002, .092) * w, v3(.026, .016, .03) * w, rot(z=-14 * s))
    return bulto


def esqueleto(m, a, mt, malla='cuerpo', ojo=None, cabeza=True, manos=True, costillas_=True, k=1.):
    """Huesos completos de un esqueleto humano."""
    e, j = a.e, m.rig.j
    p = m.parte(mt, k=.008 * e, s=.01, malla=malla)
    col = [a.pelvis, a.j('spine_01'), a.cintura, a.pecho, a.cuello, a.cab]
    hs = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01']
    for i in range(5):  # vértebras
        A, B = col[i], col[i + 1]
        n = max(2, int(np.linalg.norm(B - A) / (.034 * e)))
        for q in range(n):
            c = A + (B - A) * (q + .5) / n - v3(0, 0, .025 * e if i < 4 else 0)
            p.cil(c - v3(0, .010, 0) * e, c + v3(0, .010, 0) * e, .024 * e * k, None, .006 * e, hueso=hs[i])
            p.tubo(c, c - v3(0, .0, .035) * e, c - v3(0, .015, .055) * e, .010 * e, .005 * e, hueso=hs[i])
    y = a.pelvis[1]
    q = m.parte(mt, k=.02 * e, sim=True, hueso='pelvis', s=.01, malla=malla)  # pelvis
    q.elipse((.075 * e, y + .035 * e, -.015 * e), v3(.075, .075, .045) * e, rot(z=-24, y=30)).elipse((.06 * e, y - .035 * e, .02 * e), v3(.045, .045, .035) * e).elipse((.06 * e, y - .035 * e, .02 * e), v3(.022, .022, .2) * e, op='-')
    q.elipse((0, y + .02 * e, -.045 * e), v3(.05, .06, .03) * e)
    if costillas_:
        q = m.parte(mt, k=.006 * e, sim=True, hueso='spine_03', s=.01, malla=malla)
        yt = a.cuello[1] - .05 * e
        for i in range(7):
            y0 = yt - .036 * e * i
            cz, rx, rz = a.torso(y0 - .02 * e)
            rx = min(rx, .145 * e) * (.80 + .24 * np.sin((i + 1) / 8 * np.pi)) * k
            rz = rz * .86 * k
            q.tubo((.012 * e, y0, cz - rz * .55), (rx * 1.9, y0 + .01 * e, cz - rz * .3), (rx * .35 + .004 * e * i, y0 - .055 * e, cz + rz), .0085 * e, .007 * e, hueso='spine_03' if i < 5 else 'spine_02')
        q.caps((0, yt - .02 * e, a.torso(yt)[0] + a.torso(yt)[2] * .86), (0, yt - .19 * e, a.torso(yt - .15 * e)[0] + a.torso(yt - .15 * e)[2] * .86), .015 * e, .009 * e)
        q.tubo((.01 * e, yt + .015 * e, .05 * e), (.08 * e, yt + .05 * e, .06 * e), (a.hombro[0], a.hombro[1] + .02 * e, a.hombro[2]), .009 * e, .010 * e, hueso='clavicle_l')
        q.prisma(poli((-.045, .06), (.05, .07), (.01, -.075)) * e, (a.hombro[0] * .62, a.hombro[1] - .05 * e, -.085 * e), .007 * e, hueso='clavicle_l', bisel=.5)
    h = m.parte(mt, k=.010 * e, sim=True, s=.01, malla=malla)

    def largo(A, B, r, hu):
        d = (B - A) / np.linalg.norm(B - A)
        h.caps(A + d * r, B - d * r, r * .62, r * .55, hueso=hu).elipse(A + d * r * .4, r * 1.12, hueso=hu).elipse(B - d * r * .7, r * 1.0, hueso=hu)
    largo(a.hombro, a.codo, .026 * e * k, 'upperarm_l')
    for z in (-1, 1):
        largo(a.codo + v3(0, 0, .013 * z) * e, a.muneca + v3(0, 0, .013 * z) * e, .017 * e * k, 'lowerarm_l')
    largo(a.cadera, a.rodilla, .034 * e * k, 'thigh_l')
    largo(a.rodilla, a.tobillo, .030 * e * k, 'calf_l')
    h.elipse(a.rodilla + v3(0, 0, .03) * e, v3(.022, .025, .014) * e, hueso='calf_l')
    b, t = j('ball_l'), a.tobillo
    for i in range(4):
        x = (i - 1.5) * .017 * e
        h.caps(v3(t[0] + x * .5, .035 * e, t[2]), v3(b[0] + x * 1.2, .016 * e, b[2] + .02 * e), .012 * e, .009 * e, hueso='foot_l').caps(v3(b[0] + x * 1.2, .014 * e, b[2] + .02 * e), v3(b[0] + x * 1.4, .010 * e, b[2] + .075 * e), .009 * e, .006 * e, hueso='ball_l')
    h.elipse(v3(t[0], .028 * e, t[2] - .035 * e), v3(.024, .026, .035) * e, hueso='foot_l')
    if manos:
        for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            J = [a.muneca + v3(.012, 0, 0) * e] + [j(f'{f}_0{i}_l') for i in (1, 2, 3)] + [j(f'{f}_04_leaf_l')]
            g = f if f in ('index', 'middle', 'thumb') else 'middle'
            for i in range(4):
                h.caps(J[i], J[i + 1], .0085 * e, .0065 * e, hueso='hand_l' if i == 0 else f'{g}_0{i}_l')
    if cabeza:
        calavera(m, a.cc + v3(0, .008, .0) * e, .118 * e, mt, malla, 'head', ojos_=ojo)
    return p


def harapos(m, a, mt, largo=.5, malla='cuerpo', ancho=.12, semilla=2, borde=None):
    """Faldón y capucha rota de los muertos."""
    faldon(m, a, mt, borde, ancho, largo, rag=.32, malla=malla)


def arma_en(m, tipo, r, mano='hand_r', **o):
    """Arma del catálogo que sostiene la criatura (la coloca el cliente)."""
    m.meta.setdefault('armas', []).append([f'{tipo}_{r}', mano, o.get('esc', 1.0)])
