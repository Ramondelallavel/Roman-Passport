"""Escenarios de Ardehm: conjuntos de piezas que comparten atlas (uno por región y uno por tipo de mazmorra)."""
from bestias import *
from jefes3d import cadena_, _torre


_mat = mat
ESC = {'roca': 2.8, 'corteza': 1.6, 'madera': 1.3, 'sillar': 1.8, 'pelambre': 1.4, 'lava': 1.5, 'hierro': 1.6, 'cristal': 2., 'hielo': 2., 'tela': 1.5, 'oro': 1.5}


def mat(t, c=None, **o):
    """El escenario se ve de lejos: motivos más grandes y con menos contraste que en los personajes."""
    if t in ESC:
        o['esc'] = o.get('esc', 1) * ESC[t]
    if t in ('roca', 'sillar'):
        o.setdefault('rel', .42)
        o.setdefault('sucio', .30)
    if 'emite' in o and t in ('cristal', 'piel', 'limo'):
        o['emite'] *= .5
    return _mat(t, c, **o)


def talla(c, **o):
    """Piedra labrada: lisa, con aristas claras y rincones oscuros."""
    return _mat('roca', c, **{'esc': 5., 'rel': .20, 'sucio': .55, 'desgaste': 1., 'var': .5, **o})


def uni(d):
    d = np.asarray(d, float)
    return d / np.linalg.norm(d)


class Kit:
    """Lista de piezas. uso: bloque (cubre celdas macizas), bajo (obstáculo a media altura), suelto (adorno transitable), muro, objeto."""

    def __init__(self, semilla=1):
        self.p, self.al = [], np.random.default_rng(semilla)

    def __call__(self, nombre, uso, tris, L=3., dens=1., r=.5, peso=1., esc=(.85, 1.2), **meta):
        m = Modelo(nombre, L=L, semilla=len(self.p) + 1)
        m.fino = 150
        self.p.append((nombre, m, tris, dens, dict(uso=uso, r=r, peso=peso, esc=esc, **meta)))
        return m


# ───────────────────────── piezas paramétricas ─────────────────────────
def roca(m, mt, r=.8, alto=1., n=5, semilla=1, musgo=None, base=True, afil=.0):
    al = np.random.default_rng(semilla)
    p, cs = m.parte(mt, k=r * .10), []
    for i in range(n):
        f = i * 2.4 + al.random()
        q = 0 if i == 0 else r * (.35 + .35 * al.random())
        t = r * (.75 if i == 0 else .34 + .24 * al.random())
        h = t * alto * (1 - afil * .3 * al.random())
        cs.append((v3(np.cos(f) * q, h * .55, np.sin(f) * q), v3(t * .72, h, t * .66), rot(x=al.uniform(-16, 16), y=al.uniform(0, 90), z=al.uniform(-16, 16))))
        p.caja(cs[-1][0], cs[-1][1], t * .22, cs[-1][2], tx=-afil, tz=-afil)
    if musgo is not None:  # lo mismo, un poco más alto y más estrecho: solo asoma por arriba
        c = m.parte(musgo, k=r * .10)
        for o, h, R in cs:
            c.caja(o + v3(0, .10 * r, 0), v3(h[0] * .95, h[1], h[2] * .95), min(h) * .3, R, tx=-afil, tz=-afil)
    if base:
        for q in m.partes:
            q.plano((0, -.06, 0), (0, -1, 0), op='&')
    return p


def tronco(m, mt, alto=4., r=.26, tuerce=.4, ramas=4, semilla=1, raices=5, punta=.35, rama_l=1.2, sube=.5):
    """Tronco retorcido con raíces y ramas; devuelve las puntas de rama."""
    al = np.random.default_rng(semilla)
    P = [v3(0, -.05, 0)]
    for i in range(1, 5):
        t = i / 4
        P.append(v3(al.uniform(-1, 1) * tuerce * t, alto * t, al.uniform(-1, 1) * tuerce * t))
    Q = curva(P, 2)
    p = m.parte(mt, k=r * .5)
    R = [r * (1 - (1 - punta) * i / (len(Q) - 1)) for i in range(len(Q))]
    for i in range(len(Q) - 1):
        p.caps(Q[i], Q[i + 1], R[i], R[i + 1])
    for i in range(raices):
        f = i * 2 * np.pi / raices + al.random()
        d = v3(np.cos(f), 0, np.sin(f))
        p.tubo(v3(0, r * 1.7, 0) + d * r * .4, d * r * 1.7 + v3(0, r * .4, 0), d * r * (2.6 + al.random()) - v3(0, .06, 0), r * .52, r * .16)
    T = []
    for i in range(ramas):
        t = .45 + .5 * (i + .5) / ramas
        o = Q[int(t * (len(Q) - 1))]
        f = i * 2.4 + al.random()
        d = v3(np.cos(f), 0, np.sin(f))
        l = rama_l * (.7 + .6 * al.random()) * (1.2 - .5 * t)
        e = o + d * l + v3(0, l * sube, 0)
        p.tubo(o, o + d * l * .5 + v3(al.uniform(-.1, .1), l * sube * .2, 0), e, r * .48 * (1.2 - t * .5), r * .10)
        T.append(e)
    return Q[-1], T


def copa(m, celda, puntos, r=.8, n=12, semilla=1, aplasta=.72, tam=.66, recta=False, fondo='#1e2a14'):
    """Copa de árbol: un corazón oscuro y tarjetas de hojas alrededor."""
    al = np.random.default_rng(semilla)
    p = m.parte(_mat('lino', fondo, esc=3., sucio=0), k=r * .3)
    m.hojas = getattr(m, 'hojas', [])
    for c in puntos:
        t = r * al.uniform(.85, 1.12)
        p.elipse(np.asarray(c, float), (t * .62, t * .62 * aplasta, t * .62))
        m.hojas.append((np.asarray(c, float), t, celda, n, tam, aplasta, recta))
    return p


def pino(m, mt, alto=5., r=1.3, pisos=5, nieve=None, semilla=1):
    """Abeto: tronco y ramas de aguja en pisos (con nieve si `nieve`)."""
    al = np.random.default_rng(semilla)
    m.parte(mt, k=.04).caps((0, -.05, 0), (0, alto * .80, 0), .17 * r / 1.3, .03).tubo((0, .25, 0), (.25, .1, .1), (.45, -.05, .2), .10, .03).tubo((0, .25, 0), (-.2, .1, .15), (-.4, -.05, .25), .10, .03).tubo((0, .25, 0), (0, .1, -.2), (.05, -.05, -.45), .10, .03)
    m.hojas = []
    n = pisos + 2
    u = np.linspace(0, 1, 4)[:, None]
    for i in range(n):
        t = i / (n - 1)
        y = alto * (.24 + .72 * t)
        q = r * (1 - t) ** .80 * 1.02 + .20
        k = 8 if t < .45 else 7 if t < .8 else 5
        for j in range(k):
            f = (j + .5 * (i % 2) + al.uniform(-.14, .14)) * 2 * np.pi / k
            d = v3(np.cos(f), 0, np.sin(f))
            l = q * al.uniform(.86, 1.14)
            A = v3(0, y, 0) + d * .03
            B = A + d * l * .55 + v3(0, l * (.02 + .30 * t), 0)
            D = A + d * l * (1 - .25 * t) + v3(0, l * (-.52 + .75 * t) + al.uniform(-.05, .05), 0)
            m.hojas.append(('tira', (1 - u) ** 2 * A + 2 * u * (1 - u) * B + u * u * D, l * .40 * np.array([.55, 1, .95, .62]), 'palma', 'nieve' if nieve is not None else 'pino'))
    for f in (.3, 1.87):  # la guía
        d = v3(np.cos(f), 0, np.sin(f)) * .02
        m.hojas.append(('tira', [v3(0, alto * .86, 0) - d, v3(0, alto * .95, 0), v3(0, alto * 1.06, 0) + d], [.16, .15, .08], 'palma', 'nieve' if nieve is not None else 'pino'))


def mata(m, mt, r=.45, alto=.6, n=9, semilla=1, gr=.05, cae=.3):
    """Arbusto de varas o juncos."""
    al = np.random.default_rng(semilla)
    p = m.parte(mt, k=.01)
    for i in range(n):
        f, q = i * 2.4, r * np.sqrt((i + .5) / n)
        d = v3(np.cos(f), 0, np.sin(f))
        l = alto * (.7 + .5 * al.random())
        b = d * q * .35
        p.tubo(b - v3(0, .04, 0), b + d * q * .3 + v3(0, l * .7, 0), b + d * (q * .6 + cae * l) + v3(0, l * (1 - cae * .4), 0), gr, gr * .12)
    return p


def columna(m, mt, r=.34, alto=3.2, rota=False, borde=None, estrias=8, semilla=1, base=True):
    al = np.random.default_rng(semilla)
    p = m.parte(mt, k=.0)
    h = alto * (.55 if rota else 1)
    if base:
        p.caja((0, .12, 0), (r * 1.5, .16, r * 1.5), .03).cil((0, .26, 0), (0, .42, 0), r * 1.32, r * 1.12, .04)
    p.cil((0, .1, 0), (0, h, 0), r, r * .9, .01)
    for i in range(estrias):
        f = i * 2 * np.pi / estrias
        p.caps(v3(np.cos(f) * r * 1.02, .5, np.sin(f) * r * 1.02), v3(np.cos(f) * r * .92, h, np.sin(f) * r * .92), r * .13, op='-', k=.01)
    if rota:
        p.plano((0, h * .92, 0), uni((.35, 1, .2)), op='&').elipse((r * .5, h * .95, 0), (r * .7, .22, r * .6), op='-')
        q = m.parte(mt, k=.0)
        q.cil((r * 2.0, r * .85, -.5), (r * 2.6, r * .82, .55), r * .88, r * .84, .03)
    else:
        p.cil((0, h - .16, 0), (0, h, 0), r * 1.0, r * 1.35, .03).caja((0, h + .10, 0), (r * 1.5, .11, r * 1.5), .02)
    if borde is not None:
        m.parte(borde).toro((0, .46, 0), r * 1.08, .035)
        if not rota:
            m.parte(borde).toro((0, h - .20, 0), r * .98, .035)
    return p


def tablas(m, mt, c, h, n, R=None, junta=.012, eje=0):
    """Panel de tablones: caja partida en n tablas."""
    p = m.parte(mt)
    R = np.eye(3) if R is None else R
    for i in range(n):
        s = -h[eje] + (2 * i + 1) * h[eje] / n
        o, g = np.zeros(3), np.array(h, float)
        o[eje], g[eje] = s, h[eje] / n - junta
        p.caja(np.asarray(c) + R @ o, g, .012, R)
    return p


def antorcha(m, o, ma, hi, fu, alto=.5):
    o = np.asarray(o, float)
    m.parte(ma).caps(o, o + v3(0, alto, 0), .035, .045)
    m.parte(hi, k=.003).cil(o + v3(0, alto * .86, 0), o + v3(0, alto * 1.1, 0), .060, .085).cil(o + v3(0, alto, 0), o + v3(0, alto * 1.3, 0), .065, .08, op='-')
    llama(m, fu, o + v3(0, alto * 1.05, 0), .075, .30)


def llama(m, fu, c, r, alto, n=5, semilla=1):
    al = np.random.default_rng(semilla)
    p = m.parte(fu, k=r * .25)
    c = np.asarray(c, float)
    for i in range(n):
        f, q = i * 2.4, np.sqrt((i + .3) / n)
        b = c + v3(np.cos(f) * r * q * .7, 0, np.sin(f) * r * q * .7)
        h = alto * (1.15 - .6 * q) * (.8 + .4 * al.random())
        p.tubo(b, b + v3(np.cos(f) * r * .5, h * .5, np.sin(f) * r * .5), c + v3(al.uniform(-.4, .4) * r, h, al.uniform(-.4, .4) * r), r * .5 * (1.1 - .4 * q), .004)
    return p


def farol(m, o, hi, lu, t=1.):
    o = np.asarray(o, float)
    p = m.parte(hi, k=.002)
    p.cil(o + v3(0, .11, 0) * t, o + v3(0, .17, 0) * t, .10 * t, .03 * t).cil(o - v3(0, .13, 0) * t, o - v3(0, .10, 0) * t, .085 * t).toro(o + v3(0, .20, 0) * t, .03 * t, .009 * t, (0, 0, 1))
    for i in range(4):
        d = v3(np.cos(i * 1.571 + .785), 0, np.sin(i * 1.571 + .785)) * .078 * t
        p.caps(o + d - v3(0, .11, 0) * t, o + d + v3(0, .12, 0) * t, .009 * t, .009 * t)
    m.parte(lu).elipse(o, v3(.055, .085, .055) * t)


def estatua(m, mt, alto=2.4, arma='espada', cabeza='capucha', base=True, semilla=1, brazos=True):
    """Figura encapuchada de piedra sobre un pedestal."""
    p = m.parte(mt, k=.05)
    b = .45 if base else 0
    if base:
        m.parte(mt).caja((0, .16, 0), (.52, .20, .52), .03).caja((0, .38, 0), (.42, .08, .42), .02)
    h = alto - b
    Y = lambda t: b + h * t
    q = m.parte(mt, k=.03)
    q.falda((0, Y(.62), 0), (.20 * h / 2, .15 * h / 2), (.36 * h / 2, .32 * h / 2), h * .62, .05, n=9, amp=.035, ex=.8)
    p.caps((0, Y(.05), 0), (0, Y(.62), 0), .24 * h / 2, .20 * h / 2).elipse((0, Y(.70), 0), v3(.27, .24, .19) * h / 2)
    if cabeza == 'capucha':
        p.elipse((0, Y(.90), .0), v3(.155, .19, .17) * h / 2).elipse((0, Y(.89), .11 * h / 2), v3(.10, .13, .10) * h / 2, op='-').tubo((0, Y(.98), 0), (0, Y(1.02), -.08), (0, Y(.98), -.16), .06, .01)
    elif cabeza == 'yelmo':
        p.elipse((0, Y(.90), 0), v3(.135, .17, .15) * h / 2).caja((0, Y(.905), .15 * h / 2), (.09, .012, .05), .002, op='-').caja((0, Y(.875), .15 * h / 2), (.010, .05, .05), .002, op='-').toro((0, Y(.90), 0), .16 * h / 2, .018, (1, 0, 0))
    else:
        p.elipse((0, Y(.90), 0), v3(.13, .17, .145) * h / 2)
    if brazos:
        for s in (-1, 1):
            p.caps((.25 * s * h / 2, Y(.76), 0), (.27 * s * h / 2, Y(.60), .10), .075 * h / 2, .06 * h / 2).caps((.27 * s * h / 2, Y(.60), .10), (.03 * s, Y(.56), .27 * h / 2), .062 * h / 2, .05 * h / 2)
    if arma == 'espada':
        a = m.parte(mt)
        z = .29 * h / 2
        a.prisma(poli((.045, 0), (.05, -h * .44), (0, -h * .52), esp=True), (0, Y(.54), z), .022, bisel=.6).caja((0, Y(.555), z), (.15, .022, .03), .006).caps((0, Y(.55), z), (0, Y(.65), z), .024)
    return p


def craneo(m, mt, c, t, R=None):
    return calavera(m, c, t, mt, 'cuerpo', None, R)


def base0(m, y=-.05):
    for q in m.partes:
        q.plano((0, y, 0), (0, -1, 0), op='&')


# ───────────────────────── regiones ─────────────────────────
def bosque():
    K = Kit(1)
    co, c2 = mat('corteza', '#40332a', luz='#7a6450', sombra='#17110e'), mat('corteza', '#5a4636', luz='#94785a')
    ho, h2 = mat('pluma', '#37512e', esc=1.6, luz='#7a9a4a', sombra='#121e12', rel=1.6), mat('pluma', '#6a5a2a', esc=1.6, luz='#c0963e', sombra='#241c0c', rel=1.6)
    ro, mu = mat('roca', '#5a5c58', luz='#8d9088'), mat('limo', '#4e6a2e', rug=.95, rel=1.2, luz='#8fb04e', sombra='#1c2a10')
    hi, lu, hu = mat('hierro', '#4a4440', sucio=1), luz('#ffb45a', 1.), mat('hueso', '#c8b890')
    m = K('arbol_a', 'bloque', 620, 6, r=1., peso=4)
    a, T = tronco(m, co, 4.2, .34, .7, 5, 3, rama_l=1.5)
    copa(m, 'roble', [a + v3(0, .3, 0), *T], 1.0, 12, 2)
    m = K('arbol_b', 'bloque', 560, 6, r=1., peso=3)
    a, T = tronco(m, co, 4.8, .30, 1.0, 5, 7, rama_l=1.7, sube=.7)
    copa(m, 'otono', [a + v3(0, .2, 0), *T[1:]], .88, 11, 4, fondo='#3a220e')
    m = K('arbol_c', 'bloque', 520, 6, r=.9, peso=2)  # árbol de los ahorcados
    a, T = tronco(m, c2, 4.4, .30, 1.1, 8, 11, rama_l=1.9, sube=.45, punta=.2)
    s = m.parte(mat('soga'))
    for t in (T[1], T[4]):
        s.caps(t, t - v3(0, 1.1, 0), .022).toro(t - v3(0, 1.24, 0), .13, .024, (0, 0, 1))
    m = K('arbusto', 'suelto', 170, 1.6, .9, r=.5, peso=3)
    copa(m, 'trebol', [(0, .24, 0), (.32, .18, .12), (-.26, .20, -.16)], .36, 8, 5)
    m = K('zarza', 'bajo', 300, 2, .9, r=.7, peso=2)
    p = m.parte(c2, k=.02)
    al = np.random.default_rng(4)
    for i in range(9):
        f = i * .7
        d = v3(np.cos(f), 0, np.sin(f))
        A, B, C = d * .5 - v3(0, .05, 0), d * .45 + v3(al.uniform(-.4, .4), 1.0, 0), -d * .45 + v3(0, .05, al.uniform(-.5, .5))
        p.tubo(A, B, C, .06, .035)
        for t in (.25, .5, .75):
            q = (1 - t) ** 2 * A + 2 * t * (1 - t) * B + t * t * C
            p.tubo(q, q + d * .05 + v3(0, .06, 0), q + d * .07 + v3(0, .17, 0), .025, .002)
    for i, (r, h, n) in enumerate(((.95, 1.05, 6), (.6, .7, 4))):
        m = K('roca_' + 'ab'[i], ['bloque', 'bajo'][i], [260, 170][i], 2.4, .8, r=r, peso=[2, 3][i])
        roca(m, ro, r, h, n, i + 3, mu)
    m = K('tocon', 'bajo', 300, 1.8, r=.5, peso=1.5)
    p = m.parte(c2, k=.05)
    p.cil((0, -.05, 0), (0, .55, 0), .42, .36, .03).cil((0, .53, 0), (0, .7, 0), .30, op='p', mat=mat('madera', '#a8845a', frec=.6))
    for i in range(5):
        f = i * 1.257
        d = v3(np.cos(f), 0, np.sin(f))
        p.tubo(d * .3 + v3(0, .25, 0), d * .5 + v3(0, .05, 0), d * .8 - v3(0, .08, 0), .13, .04)
    for x, z, t in ((.40, .16, .13), (.36, .30, .09), (-.42, .10, .11)):
        m.parte(mat('piel', '#d8c8a8')).caps((x, .02, z), (x, t * 1.6, z), t * .28, t * .22)
        m.parte(mat('piel', '#c8642a', emite=.3, cluz='#ffb46a', luz='#ffd8a8')).elipse((x, t * 1.6, z), (t, t * .62, t)).plano((x, t * 1.5, z), (0, -1, 0), op='&')
    m = K('setas', 'suelto', 210, 1.2, 1.2, r=.35, peso=1.2)
    for x, z, t in ((0, 0, .20), (.22, .10, .13), (-.16, .18, .15), (.06, -.22, .11)):
        m.parte(mat('piel', '#cfd8c8')).caps((x, -.03, z), (x + .02, t * 1.9, z), t * .24, t * .18)
        m.parte(mat('piel', '#3a8a7a', emite=.45, cluz='#7affd8', luz='#b8ffe8')).elipse((x + .02, t * 1.85, z), (t, t * .75, t)).plano((x, t * 1.7, z), (0, -1, 0), op='&')
    m = K('tronco_caido', 'bajo', 280, 2.6, r=1.1, peso=1)
    p = m.parte(co, k=.05)
    p.caps((-1.2, .28, 0), (1.2, .34, .1), .32, .27).cil((1.2, .34, .1), (1.7, .35, .1), .2, op='-', mat=mat('madera', '#8a6a48')).tubo((.2, .5, 0), (.3, .9, .1), (.7, 1.2, .3), .09, .02)
    m.parte(mu, k=.05).elipse((-.5, .55, 0), (.5, .10, .22)).elipse((.4, .58, .05), (.4, .08, .2))
    m = K('valla', 'bajo', 200, 2, r=1., peso=.8)
    p = m.parte(c2, k=.01)
    for x in (-.8, 0, .8):
        p.caps((x, -.05, 0), (x + .05, 1.0, .03), .075, .06)
    p.caps((-1., .72, .06), (1., .80, .06), .05).caps((-1., .36, .06), (1., .30, .06), .05)
    m = K('lapida', 'bajo', 170, 1.6, r=.45, peso=.8)
    m.parte(ro).prisma(poli((.32, 0), (.32, .70), (.22, .92), (0, 1.0), esp=True), (0, -.05, 0), .09, rot(x=-6, z=5), bisel=.4).caja((0, .60, .09), (.18, .03, .03), .004, op='-').caja((0, .55, .09), (.03, .18, .03), .004, op='-')
    m.parte(mu, k=.04).elipse((.1, .92, 0), (.24, .07, .12)).elipse((0, .02, .12), (.4, .08, .14))
    m = K('farol', 'bajo', 240, 2.4, 1.1, r=.3, peso=.35, luz=[0, 2.05, .42, '#ffb45a', 5.])
    m.parte(c2, k=.02).caps((0, -.05, 0), (0, 2.4, 0), .075, .055).caps((0, 2.32, 0), (0, 2.38, .46), .045, .035).caps((0, 1.9, 0), (0, 2.32, .25), .03, .03)
    farol(m, (0, 2.05, .42), hi, lu, 1.2)
    m = K('huesos', 'suelto', 210, 1.4, 1.1, r=.4, peso=.6)
    craneo(m, hu, (.0, .11, .1), .15, rot(x=-20, y=30))
    p = m.parte(hu)
    for A, B in (((-.4, .04, -.1), (.1, .05, -.3)), ((.2, .04, -.2), (.5, .05, .2)), ((-.3, .04, .3), (-.5, .05, -.1))):
        p.caps(A, B, .028).elipse(A, .045).elipse(B, .045)
    return K


def montanas():
    K = Kit(2)
    co, ho = mat('corteza', '#5a4634', luz='#8f7352'), mat('pluma', '#3a5638', esc=1.3, luz='#7f9f58', sombra='#14211a', rel=1.3)
    ro, r2 = mat('roca', '#7a7268', esc=1.4, luz='#b0a694'), mat('roca', '#5e5a58', esc=1.1, luz='#8f8a86')
    ma, hi, or_ = mat('madera', '#7a5a3a', sucio=1), mat('hierro', '#5a5450', sucio=1), mat('cristal', '#ffb04a', emite=.35, cluz='#ffd88a')
    nv = mat('pelambre', '#e4eaf0', rel=.2, frec=.6, rug=.8)
    m = K('risco_a', 'bloque', 420, 5, .8, r=1.5, peso=3)
    roca(m, ro, 1.5, 1.5, 7, 2, None, afil=.35)
    m = K('risco_b', 'bloque', 380, 6, .8, r=1.3, peso=2)
    roca(m, r2, 1.25, 2.3, 6, 5, nv, afil=.5)
    m = K('roca_a', 'bajo', 180, 2, .9, r=.6, peso=3)
    roca(m, ro, .6, .75, 4, 9)
    m = K('pino_a', 'bloque', 640, 6, r=1., peso=3)
    pino(m, co, 5.6, 1.5, 6, None, 1)
    m = K('pino_b', 'bloque', 460, 4, r=.7, peso=2)
    pino(m, co, 3.6, 1.05, 5, None, 4)
    m = K('mena', 'bajo', 280, 1.8, r=.6, peso=.7)
    roca(m, r2, .6, .8, 4, 12)
    cristales(m, or_, (0, .55, .05), .55, 7, 'cuerpo', None, (.2, 1, .3), semilla=3)
    m = K('arbusto', 'suelto', 170, 1.2, .9, r=.4, peso=3)
    mata(m, mat('corteza', '#8a7448', luz='#c8ac70'), .45, .6, 12, 3, .035)
    m = K('puntal', 'bloque', 260, 3, r=.9, peso=.6)
    p = m.parte(ma, k=.0)
    for x in (-.8, .8):
        p.caja((x, 1.2, 0), (.13, 1.25, .13), .02, rot(z=-2 * np.sign(x)))
    p.caja((0, 2.5, 0), (1.15, .14, .15), .02, rot(z=2)).caja((-.5, 2.05, 0), (.07, .50, .07), .01, rot(z=-45)).caja((.5, 2.05, 0), (.07, .50, .07), .01, rot(z=45))
    m = K('vagoneta', 'bajo', 340, 1.8, r=.7, peso=.6)
    p = m.parte(hi, k=.0)
    p.caja((0, .62, 0), (.42, .32, .62), .03, tx=.18, tz=.12).caja((0, .78, 0), (.37, .34, .56), .02, op='-')
    for x in (-.40, .40):
        for z in (-.36, .36):
            p.cil((x - .04, .17, z), (x + .04, .17, z), .17, None, .01)
    m.parte(ro, k=.05).elipse((0, .74, 0), (.34, .20, .50)).caja((.1, .92, .1), (.14, .10, .14), .03, rot(y=30, z=20)).caja((-.12, .90, -.2), (.12, .10, .12), .03, rot(y=10, z=-20))
    cristales(m, or_, (.05, .90, -.05), .20, 4, 'cuerpo', None, semilla=2)
    m = K('caja', 'bajo', 170, 1.2, r=.45, peso=.8)
    tablas(m, ma, (0, .36, 0), (.38, .36, .38), 4)
    m.parte(ma).caja((0, .36, .39), (.38, .05, .02), .005, rot(z=40)).caja((0, .70, 0), (.41, .04, .41), .01).caja((0, .04, 0), (.41, .04, .41), .01)
    m = K('hito', 'bajo', 200, 1.6, r=.4, peso=.6)
    p = m.parte(r2, k=.01)
    for i, (y, t) in enumerate(((.12, .42), (.36, .33), (.56, .26), (.73, .19), (.86, .12))):
        p.elipse((.03 * (-1) ** i, y, .02 * i), (t, .14 - .012 * i, t * .9), rot(y=i * 40, z=4 * (-1) ** i))
    m = K('estandarte', 'bajo', 240, 3.2, r=.3, peso=.4, vaiven=1)
    m.parte(ma).caps((0, -.05, 0), (0, 3.1, 0), .055, .045).caps((-.45, 2.85, .04), (.45, 2.85, .04), .035)
    m.parte(mat('tela', '#8a3a2a')).prisma(poli((.40, 0), (.40, -1.35), (0, -1.05), esp=True), (0, 2.82, .06), .02)
    m.parte(mat('oro')).prisma(EMBLEMAS['martillo'](.24), (0, 2.30, .085), .012)
    m = K('farol', 'bajo', 240, 2.4, 1.1, r=.3, peso=.35, luz=[0, 1.75, .30, '#ffb45a', 5.])
    m.parte(ma).caps((0, -.05, 0), (0, 2.1, 0), .075, .06).caps((0, 2.0, 0), (0, 2.02, .34), .04, .035)
    farol(m, (0, 1.75, .30), hi, luz('#ffb45a', 1.), 1.2)
    return K


def desierto():
    K = Kit(3)
    ar, a2 = mat('roca', '#b08a5c', esc=1.2, luz='#e4c490', sombra='#5a3a22'), talla('#c0a274', luz='#ecd6a8', sombra='#6a4c2e')
    pa, ho = mat('corteza', '#8a6a44', luz='#c09a68'), mat('pluma', '#7a7a3a', esc=1.2, luz='#c8bc68', sombra='#3a3416')
    ca, hu = mat('quitina', '#6a7a44', luz='#b0c070'), mat('hueso', '#e4d4ac', luz='#fff4d8')
    bo, la = mat('oro', '#d0a040', sucio=.8), mat('lava', '#4a2a1c', cluz='#ff8a2a', brillo=1.1)
    m = K('risco_a', 'bloque', 380, 5, .8, r=1.6, peso=3)
    p = m.parte(ar, k=.12)
    for i, (y, t) in enumerate(((.5, 1.45), (1.35, 1.15), (2.1, 1.25), (2.75, .80))):
        p.elipse((.12 * (-1) ** i, y, .1 * i - .1), (t, .56, t * .88), rot(y=i * 50, z=3 * (-1) ** i))
    m = K('risco_b', 'bloque', 340, 4, .8, r=1.2, peso=2)
    p = m.parte(ar, k=.08)
    p.tubo((-.9, -.1, 0), (-.8, 2.6, 0), (.3, 2.5, .1), .55, .42).tubo((.3, 2.5, .1), (1.0, 2.2, .1), (1.0, -.1, .1), .42, .50)
    m = K('roca_a', 'bajo', 170, 2, .9, r=.6, peso=2.5)
    roca(m, ar, .6, .7, 4, 4)
    m = K('palmera', 'bloque', 520, 5, r=.7, peso=1.5)
    p = m.parte(pa, k=.03)
    C = curva([v3(0, -.05, 0), v3(.25, 1.4, 0), v3(.35, 2.8, .1), v3(.20, 4.0, .15)], 3)
    for i in range(len(C) - 1):
        p.caps(C[i], C[i + 1], .22 - .009 * i, .19 - .009 * i)
    m.parte(ho, k=.05).elipse(C[-1] + v3(0, .02, 0), (.26, .20, .26))
    c = m.parte(mat('madera', '#5a3a22', esc=2.), k=.01)
    for i in range(4):
        f = i * 1.7 + .4
        c.elipse(C[-1] + v3(np.cos(f) * .24, -.17, np.sin(f) * .24), .115)
    m.hojas = []
    for i in range(19):  # tres coronas: abierta, media y cogollo
        g = 0 if i < 9 else 1 if i < 15 else 2
        f = (i % [9, 6, 4][g] if g == 0 else i) * [.698, 1.047, 1.571][g] + [0, .3, .8][g] + .13 * np.sin(i * 5.1)
        d = v3(np.cos(f), 0, np.sin(f))
        l = [2.15, 1.75, 1.05][g] * (.92 + .16 * ((i * 7) % 5) / 4)
        A = C[-1] + d * .08
        B = A + d * l * [.55, .48, .35][g] + v3(0, [.62, 1.05, 1.15][g], 0)
        D = A + d * l * [1.0, 1.05, .80][g] + v3(0, [-.95, -.05, 1.10][g] - .16 * (i % 3), 0)
        u = np.linspace(0, 1, 7)[:, None]
        P = (1 - u) ** 2 * A + 2 * u * (1 - u) * B + u * u * D
        m.hojas.append(('tira', P, .50 * [1, .92, .7][g] * np.array([.55, .85, 1, 1, .95, .85, .7]), 'palma'))
    m = K('cactus', 'bajo', 340, 2.6, r=.5, peso=2)
    p = m.parte(ca, k=.06)
    p.caps((0, -.05, 0), (0, 1.9, 0), .24, .20).tubo((0, .8, 0), (.62, .72, 0), (.60, 1.45, 0), .14, .13).tubo((0, 1.1, 0), (-.58, 1.05, .1), (-.55, 1.70, .1), .13, .11)
    for i in range(8):
        f = i * .785
        p.caps((np.cos(f) * .24, .1, np.sin(f) * .24), (np.cos(f) * .20, 1.9, np.sin(f) * .20), .035, op='-', k=.02)
    m.parte(mat('piel', '#e04a5a', luz='#ffb0a0')).elipse((0, 2.12, 0), (.10, .07, .10)).elipse((.60, 1.60, 0), (.07, .05, .07))
    m = K('costillar', 'bloque', 420, 5, r=1.6, peso=.7)
    p = m.parte(hu, k=.02)
    p.tubo((-.2, .15, -1.9), (0, .7, 0), (.1, .15, 1.9), .17, .10)
    for i in range(5):
        z = -1.3 + .62 * i
        for s in (-1, 1):
            p.tubo((0, .42, z), (1.35 * s, 1.0 + .3 * (i % 2), z), (.55 * s, 2.35 - .14 * abs(i - 2), z + .15), .12, .02)
    m = K('columna', 'bloque', 330, 3.4, r=.6, peso=1)
    columna(m, a2, .36, 3.2, False, bo, 8)
    m = K('columna_rota', 'bajo', 280, 2.4, r=.8, peso=1.2)
    columna(m, a2, .36, 3.0, True, None, 8, 3)
    m = K('coloso', 'bloque', 520, 4, r=1.2, peso=.4)  # cabeza de un rey enterrado hasta la nariz
    p = m.parte(a2, k=.05)
    p.elipse((0, .75, 0), (.85, 1.35, .90)).prisma(poli((.95, -.2), (1.30, .2), (1.10, 1.9), (.65, 2.35), (0, 2.45), esp=True), (0, -.1, -.35), .30, bisel=.6)
    for s in (-1, 1):
        p.elipse((.33 * s, 1.05, .78), (.20, .11, .12), op='-', k=.02).caja((.33 * s, 1.28, .80), (.24, .045, .12), .03, rot(z=-6 * s))
    p.caja((0, .80, .92), (.11, .32, .14), .04, rot(x=-8)).tubo((0, 2.2, .1), (0, 2.6, .5), (0, 2.2, .72), .11, .04)
    m = K('vasija', 'bajo', 220, 1.2, 1.1, r=.35, peso=1)
    p = m.parte(mat('piel', '#a8643a', frec=.6, rug=.8, luz='#dca070'), k=.03)
    p.elipse((0, .36, 0), (.30, .36, .30)).cil((0, .62, 0), (0, .82, 0), .13, .17, .02).cil((0, .66, 0), (0, .9, 0), .09, .13, op='-')
    for s in (-1, 1):
        p.toro((.24 * s, .60, 0), .11, .028, (0, 0, 1))
    m.parte(bo).toro((0, .40, 0), .305, .018)
    m = K('grieta_fuego', 'suelto', 160, 1.8, r=.7, peso=.7, luz=[0, .35, 0, '#ff8a2a', 2.6])
    p = m.parte(la, k=.05)
    for i in range(6):
        f = i * 1.047
        p.elipse((np.cos(f) * .45, -.03, np.sin(f) * .38), (.32, .14, .28))
    p.elipse((0, .10, 0), (.32, .13, .24), op='-', k=.05, mat=fuego('#ff8a1e'))
    m = K('arbusto', 'suelto', 150, 1.2, .9, r=.4, peso=2)
    mata(m, mat('corteza', '#a08050', luz='#e0c088'), .45, .5, 12, 5, .030)
    m = K('huesos', 'suelto', 210, 1.4, 1.1, r=.4, peso=.8)
    craneo(m, hu, (.0, .12, .05), .17, rot(x=-15, y=-35))
    m.parte(hu).caps((-.4, .04, -.2), (.1, .05, -.35), .03).elipse((-.4, .04, -.2), .05).elipse((.1, .05, -.35), .05).tubo((.15, .25, .0), (.4, .4, -.1), (.42, .55, .1), .05, .006)
    m = K('estandarte', 'bajo', 240, 3.2, r=.3, peso=.4, vaiven=1)
    m.parte(mat('madera', '#8a6a44')).caps((0, -.05, 0), (0, 3.1, 0), .05, .04).caps((-.42, 2.85, .04), (.42, 2.85, .04), .03)
    m.parte(mat('tela', '#2a6a7a')).prisma(poli((.36, 0), (.36, -1.0), (.22, -1.5), (.10, -1.1), (0, -1.6), esp=True), (0, 2.82, .06), .02)
    m.parte(bo).prisma(EMBLEMAS['sol'](.24), (0, 2.34, .085), .012)
    m = K('farol', 'bajo', 260, 2.4, 1.1, r=.35, peso=.35, luz=[0, 1.35, 0, '#ffa040', 5.])
    p = m.parte(a2)
    p.cil((0, -.05, 0), (0, .16, 0), .34, .26, .02).cil((0, .1, 0), (0, 1.0, 0), .14, .10, .01)
    m.parte(bo, k=.004).cil((0, .95, 0), (0, 1.22, 0), .16, .34, .02).cil((0, 1.10, 0), (0, 1.4, 0), .24, .34, op='-')
    llama(m, fuego(), (0, 1.12, 0), .20, .50, 7)
    return K


def pantanos():
    K = Kit(4)
    co, ho = mat('corteza', '#3e3a2c', luz='#6e6a4a', sombra='#14140c'), mat('pluma', '#4a5e2e', esc=1.4, luz='#8fa850', sombra='#1a2410', rel=1.4)
    mu, li = mat('limo', '#4c5f2a', rug=.9, luz='#7d9148', sombra='#1e270e'), mat('limo', '#3a5030', rug=.3, luz='#7aa05a')
    ro, ma, hi = mat('roca', '#4e5248', luz='#7e8672'), mat('madera', '#5a4c38', sucio=1), mat('hierro', '#5a4a3c', sucio=1)
    m = K('arbol_a', 'bloque', 700, 6, r=1.1, peso=4)  # sauce de lamentos
    a, T = tronco(m, co, 4.0, .40, .8, 6, 5, raices=7, rama_l=1.7, sube=.35)
    copa(m, 'mangle', [a + v3(0, .2, 0), *T], .92, 10, 3, .6)
    m.hojas += [(np.asarray(t) - v3(0, .75, 0), .72, 'sauce', 4, .95, .5, True) for t in [a, *T]]
    m = K('mangle', 'bloque', 520, 4, r=1., peso=3)
    p = m.parte(co, k=.10)
    p.caps((0, 1.3, 0), (.3, 3.4, .1), .30, .16)
    for i in range(8):
        f = i * .785
        d = v3(np.cos(f), 0, np.sin(f))
        p.tubo((0, 1.5, 0), d * .75 + v3(0, 1.25, 0), d * (1.0 + .2 * (i % 2)) - v3(0, .1, 0), .13, .06)
    p.tubo((.25, 2.9, .1), (.9, 3.3, .3), (1.3, 3.9, .3), .10, .03).tubo((.2, 2.6, .1), (-.5, 3.1, 0), (-.9, 3.6, -.3), .11, .03)
    copa(m, 'mangle', [(1.2, 3.9, .3), (-.9, 3.7, -.3), (.3, 3.9, .1)], .80, 11, 6, .6)
    m = K('juncos', 'suelto', 240, 1.8, .9, r=.45, peso=4, vaiven=1)
    p = mata(m, mat('pluma', '#6a7a3a', luz='#b0c060', esc=.8), .5, 1.25, 13, 2, .030, .12)
    q = m.parte(mat('corteza', '#6a4426'))
    for i in range(4):
        f = i * 1.7
        q.caps((np.cos(f) * .2, 1.0, np.sin(f) * .2), (np.cos(f) * .23, 1.35, np.sin(f) * .23), .045)
    m = K('nenufares', 'agua', 190, 2, 1., r=.8, peso=3)
    for x, z, t in ((0, 0, .42), (.62, .25, .30), (-.45, .42, .34), (.1, -.58, .26)):
        m.parte(mat('pluma', '#4e7a3a', luz='#8fbe5a', esc=1.)).cil((x, .02, z), (x, .05, z), t, None, .008).prisma(poli((0, 0), (.3, .8), (-.3, .8)), (x, 0, z), .3, rot(x=90, y=x * 200), op='-')
    fl = m.parte(mat('pluma', '#e0a8d0', luz='#fff0fa', esc=.8), k=.003)
    for i in range(7):
        f = i * .8976
        fl.prisma(EMBLEMAS['hoja'](.20), (np.cos(f) * .10, .12, np.sin(f) * .10), .010, base_y((np.cos(f), .9, np.sin(f))), bisel=.4)
    m.parte(luz('#ffe08a', .8)).elipse((0, .14, 0), .05)
    m = K('roca_a', 'bajo', 180, 2, .9, r=.65, peso=2)
    roca(m, ro, .65, .7, 4, 3, mu)
    m = K('risco_a', 'bloque', 300, 3, .8, r=1.1, peso=1.5)
    roca(m, ro, 1.1, 1.2, 6, 8, mu)
    m = K('seta_gigante', 'bloque', 360, 3.4, r=.7, peso=1, luz=[0, 1.7, 0, '#a8ff7a', 3.2])
    m.parte(mat('piel', '#c8c8a0', frec=.5)).tubo((0, -.05, 0), (.15, 1.2, 0), (0, 2.2, .1), .20, .16)
    p = m.parte(mat('piel', '#6a8a3a', emite=.14, cluz='#b8ff7a', frec=.35, luz='#d8f0a0'), k=.03)
    p.elipse((0, 2.15, .1), (1.0, .62, 1.0)).elipse((0, 1.75, .1), (.92, .46, .92), op='-', mat=mat('piel', '#d8e8a8', emite=.45, cluz='#c8ff8a'))
    m.parte(luz('#d8ff9a', .7)).elipse((.4, 2.58, .4), .10).elipse((-.35, 2.64, .2), .08).elipse((.05, 2.70, -.35), .09).elipse((-.6, 2.42, .45), .06).elipse((.72, 2.40, -.1), .07)
    m = K('choza', 'bloque', 620, 5, r=1.8, peso=.25, luz=[0, 1.9, 1.3, '#ffb45a', 5.])
    p = m.parte(ma)
    for x in (-1., 1.):
        for z in (-1., 1.):
            p.caps((x, -.1, z), (x * .96, 2.9, z * .96), .10, .09)
    p.caja((0, .95, 0), (1.25, .07, 1.25), .02)
    tablas(m, ma, (0, 1.75, -1.0), (1.0, .75, .05), 6)
    tablas(m, ma, (-1.0, 1.75, 0), (.05, .75, 1.0), 6, eje=2)
    tablas(m, ma, (1.0, 1.75, 0), (.05, .75, 1.0), 6, eje=2)
    # paja vieja y empapada: más clara parece una lona iluminada en mitad del pantano
    m.parte(mat('pelambre', '#4a452c', esc=1.2, luz='#746c42', sombra='#17150c')).caja((0, 3.0, 0), (1.55, .75, 1.55), .05, tx=-.85, tz=-.85)
    m.parte(mu, k=.07).elipse((-.80, 2.98, .78), (.50, .13, .40)).elipse((.62, 3.20, -.52), (.44, .13, .38)).elipse((1.02, 2.70, .80), (.36, .11, .34)).elipse((-.35, 3.42, -.20), (.34, .11, .30))
    farol(m, (.6, 2.0, 1.15), hi, luz('#ffb45a', 1.), 1.3)
    m = K('barca', 'bajo', 300, 2.6, r=1., peso=.6)
    p = m.parte(ma)
    p.elipse((0, .35, 0), (.55, .45, 1.35)).elipse((0, .55, 0), (.46, .45, 1.22), op='-').plano((0, .50, 0), (.1, 1, 0), op='&')
    p.caja((0, .36, .3), (.46, .025, .10), .01).caja((0, .36, -.4), (.46, .025, .10), .01)
    p.caps((.5, .3, .8), (-.75, .75, -.2), .035).elipse((.6, .26, .9), (.12, .03, .24))
    base0(m)
    m = K('farol', 'bajo', 260, 2.6, 1.1, r=.3, peso=.4, luz=[.40, 1.9, 0, '#c8ff8a', 5.])
    m.parte(ma, k=.02).tubo((0, -.05, 0), (-.15, 1.4, 0), (.05, 2.2, 0), .075, .05).tubo((.05, 2.2, 0), (.15, 2.45, 0), (.40, 2.20, 0), .05, .03)
    farol(m, (.40, 1.9, 0), hi, luz('#c8ff8a', 1.), 1.25)
    m = K('estaca', 'bajo', 260, 2.2, r=.3, peso=.7)
    m.parte(ma).caps((0, -.05, 0), (.06, 1.7, 0), .06, .045)
    craneo(m, mat('hueso', '#c8c0a0'), (.06, 1.80, .02), .17)
    m.parte(mu, k=.01).tubo((.06, 1.66, 0), (.16, 1.4, .1), (.10, 1.05, .1), .05, .01).tubo((.02, 1.66, 0), (-.14, 1.35, 0), (-.08, 1.10, .06), .05, .01)
    return K


def congelado():
    K = Kit(5)
    co, ho = mat('corteza', '#5a4c42', luz='#8f8070'), mat('pluma', '#3a5a5a', esc=1.3, luz='#8ab0a8', sombra='#14262a', rel=1.2)
    nv, ro = mat('pelambre', '#eef4fa', rel=.15, frec=.6, rug=.75, sombra='#9ab4d0', luz='#ffffff'), mat('roca', '#6a7886', esc=1.3, luz='#a4b4c4')
    ic, ma = mat('hielo', '#8fd0f4', brillo=.7), mat('madera', '#6a5444')
    hi, te = mat('hierro', '#5a5e66'), mat('pelambre', '#8a7662', esc=.8)
    m = K('pino_a', 'bloque', 760, 6, r=1., peso=4)
    pino(m, co, 5.4, 1.45, 5, nv, 2)
    m = K('pino_b', 'bloque', 560, 4, r=.7, peso=2.5)
    pino(m, co, 3.4, 1.0, 4, nv, 6)
    m = K('risco_a', 'bloque', 420, 5, .8, r=1.5, peso=3)
    roca(m, ro, 1.4, 1.5, 7, 4, nv, afil=.35)
    m = K('roca_a', 'bajo', 200, 2, .9, r=.6, peso=2.5)
    roca(m, ro, .6, .75, 4, 6, nv)
    for i, (h, r, u, n) in enumerate(((3.4, 1.1, 'bloque', 9), (1.3, .55, 'bajo', 6))):
        m = K('hielo_' + 'ab'[i], u, [360, 220][i], [4, 2][i], r=r, peso=[2, 1.6][i], luz=[0, h * .4, 0, '#8ad8ff', 3.5] if i == 0 else None)
        p = m.parte(ic, k=.02)
        al = np.random.default_rng(i + 3)
        for q in range(n):
            f = q * 2.4
            d = v3(np.cos(f), 0, np.sin(f)) * r * .62 * np.sqrt((q + .2) / n)
            l = h * (1 - .55 * q / n) * (.8 + .3 * al.random())
            p.prisma(np.array([(.17, 0), (.14, l * .72), (0, l), (-.14, l * .72), (-.17, 0)]) * [r, 1], d - v3(0, .08, 0), .12 * r, base_y(uni(d * .9 + v3(0, 1.6, 0))) @ rot(y=q * 40), bisel=.7)
        m.parte(nv, k=.10).elipse((0, -.02, 0), (r * .95, .22, r * .85))
    m = K('monticulo', 'suelto', 110, 2.2, .7, r=.8, peso=3)
    m.parte(nv, k=.15).elipse((0, -.05, 0), (.85, .30, .62)).elipse((.5, -.05, .25), (.5, .20, .45))
    m = K('totem', 'bajo', 420, 3, r=.45, peso=.7)
    p = m.parte(ma, k=.02)
    p.cil((0, -.05, 0), (0, 2.5, 0), .26, .22, .03)
    for y, s in ((.55, 1), (1.25, 1), (1.95, 1)):
        p.caja((0, y + .16, .20), (.20, .05, .10), .02).caja((0, y - .02, .26), (.05, .12, .06), .02)
        for q in (-1, 1):
            p.elipse((.10 * q, y + .06, .22), (.05, .045, .05), op='-', mat=luz('#8ae0ff', .8))
        p.caja((0, y - .22, .20), (.13, .03, .08), .01, op='-')
    p.tubo((.15, 2.2, 0), (.7, 2.2, 0), (.85, 2.75, 0), .10, .02).tubo((-.15, 2.2, 0), (-.7, 2.2, 0), (-.85, 2.75, 0), .10, .02)
    m.parte(nv, k=.05).elipse((0, 2.52, 0), (.27, .12, .27)).elipse((0, 0, 0), (.6, .12, .6))
    m = K('tienda', 'bloque', 420, 3.4, r=1.4, peso=.3)
    p = m.parte(te, k=.02)
    p.cil((0, -.05, 0), (0, 2.5, 0), 1.45, .10, .03).prisma(poli((.55, -.1), (0, 1.6), esp=True), (0, 0, 1.0), .8, op='-').cil((0, -.2, 0), (0, 2.3, 0), 1.36, .04, op='-')
    for i in range(6):
        f = i * 1.047
        m.parte(ma).caps((np.cos(f) * 1.40, 0, np.sin(f) * 1.40), (-np.cos(f) * .18, 2.9, -np.sin(f) * .18), .035)
    m.parte(nv, k=.06).elipse((-.5, 1.75, -.3), (.42, .12, .40), rot(z=55)).elipse((0, .02, -1.2), (1.3, .2, .5))
    m = K('arbusto', 'suelto', 170, 1.2, .9, r=.4, peso=2)
    mata(m, co, .4, .55, 10, 3, .030)
    m.parte(nv, k=.05).elipse((0, .02, 0), (.42, .12, .38))
    m = K('drakkar', 'bloque', 520, 4, r=1.6, peso=.25)
    p = m.parte(ma, k=.02)
    p.elipse((0, .55, 0), (.75, .75, 1.9)).elipse((0, .85, 0), (.64, .75, 1.72), op='-').plano((0, .75, 0), (.15, 1, 0), op='&').tubo((0, .55, 1.6), (0, 1.5, 2.2), (0, 2.3, 1.7), .16, .10).tubo((0, 2.3, 1.7), (0, 2.45, 2.0), (0, 2.15, 2.15), .13, .05)
    p.caps((.2, .3, -.2), (.6, 2.6, -.5), .07, .05)
    for i in range(4):
        m.parte(mat('madera', ['#8a3a2a', '#3a5a8a'][i % 2])).cil((.62, .80, -1.0 + .55 * i), (.70, .82, -1.0 + .55 * i), .24, None, .01)
    m.parte(nv, k=.08).elipse((0, .60, -.2), (.55, .16, 1.3)).elipse((0, 0, 0), (1.2, .18, 1.9))
    base0(m)
    m = K('farol', 'bajo', 260, 2.4, 1.1, r=.35, peso=.4, luz=[0, 1.30, 0, '#ffb46a', 5.])
    p = m.parte(hi, k=.004)
    for i in range(3):
        f = i * 2.094
        p.caps((np.cos(f) * .32, -.03, np.sin(f) * .32), (np.cos(f) * .10, .95, np.sin(f) * .10), .035)
    p.cil((0, .90, 0), (0, 1.14, 0), .16, .30, .02).cil((0, 1.02, 0), (0, 1.3, 0), .22, .30, op='-')
    llama(m, fuego(), (0, 1.02, 0), .18, .52, 7, 2)
    m.parte(nv, k=.04).elipse((0, -.02, 0), (.5, .10, .5))
    return K


def muertos():
    K = Kit(6)
    co = mat('corteza', '#3a363c', luz='#6e6874', sombra='#121016')
    pi, p2 = mat('sillar', '#6a6874', frec=.9, luz='#9a98a8', sombra='#26242e'), mat('roca', '#62606c', esc=.7, luz='#9492a2')
    hi, hu, an = mat('hierro', '#3e3c44', luz='#7a7884'), mat('hueso', '#ccc4b0'), luz('#7affd0', 1.)
    m = K('arbol_a', 'bloque', 560, 6, r=.9, peso=3)
    tronco(m, co, 4.6, .30, 1.2, 9, 4, rama_l=1.7, sube=.75, punta=.2)
    m = K('arbol_b', 'bloque', 460, 5, r=.8, peso=2)
    tronco(m, co, 3.2, .34, 1.3, 7, 13, rama_l=1.5, sube=.3, punta=.25)
    m = K('mausoleo', 'bloque', 640, 4, r=1.7, peso=.6)
    p = m.parte(pi)
    p.caja((0, .12, 0), (1.55, .16, 1.55), .03).caja((0, 1.25, 0), (1.25, 1.1, 1.25), .02).caja((0, 1.0, 1.2), (.42, .82, .30), .02, op='-', mat=mat('liso', '#0e0c12'))
    p.prisma(poli((1.5, 0), (0, .75), esp=True), (0, 2.35, 0), 1.45, bisel=.05).caja((0, 2.33, 0), (1.5, .09, 1.5), .02)
    for x in (-.85, .85):
        p.cil((x, .25, 1.42), (x, 2.25, 1.42), .15, .13, .01)
    m.parte(hi, k=.002).caps((0, .2, 1.22), (0, 1.8, 1.22), .02).caps((-.2, .2, 1.22), (-.2, 1.8, 1.22), .02).caps((.2, .2, 1.22), (.2, 1.8, 1.22), .02).caps((-.4, 1.3, 1.22), (.4, 1.3, 1.22), .02).caps((-.4, .5, 1.22), (.4, .5, 1.22), .02)
    craneo(m, p2, (0, 2.62, 1.45), .26)
    m = K('lapida_a', 'bajo', 160, 1.6, r=.45, peso=3)
    m.parte(p2).prisma(poli((.34, 0), (.34, .75), (.20, .98), (0, 1.05), esp=True), (0, -.05, 0), .10, rot(x=-5, z=4), bisel=.4).caja((0, .68, .1), (.15, .025, .03), .004, op='-').caja((0, .62, .1), (.025, .17, .03), .004, op='-').caja((0, .03, .1), (.44, .10, .30), .02)
    m = K('lapida_b', 'bajo', 170, 1.8, r=.4, peso=2.5)
    m.parte(p2).caja((0, .10, 0), (.32, .12, .24), .02).prisma(EMBLEMAS['cruz'](1.0), (0, .70, 0), .085, rot(z=-6), bisel=.3)
    m = K('lapida_c', 'bajo', 200, 2, r=.8, peso=1.5)
    p = m.parte(p2)
    p.caja((0, .16, 0), (.48, .20, .95), .02).caja((0, .42, .05), (.54, .07, 1.02), .02, rot(y=9))
    m = K('verja', 'bajo', 300, 2.2, r=1., peso=1.5)
    p = m.parte(hi, k=.003)
    for i in range(7):
        x = -.9 + .3 * i
        p.caps((x, -.05, 0), (x, 1.35, 0), .024).prisma(poli((.05, 0), (0, .16), esp=True), (x, 1.34, 0), .018, bisel=.8)
    p.caps((-1.05, 1.15, 0), (1.05, 1.15, 0), .026).caps((-1.05, .25, 0), (1.05, .25, 0), .026)
    m = K('angel', 'bloque', 560, 3.4, r=.7, peso=.8)
    p3 = talla('#7a7888', luz='#b0aec0', sombra='#2c2a34')
    estatua(m, p3, 2.6, 'espada', 'cabeza')
    w = m.parte(p3, k=.01)
    for s in (-1, 1):
        for i in range(5):
            w.tubo((.12 * s, 1.95, -.18), ((.55 + .08 * i) * s, 2.6 - .22 * i, -.32), ((.70 - .02 * i) * s, 1.95 - .30 * i, -.30), .085, .02)
    m = K('ruina', 'bloque', 380, 3.4, r=1.3, peso=1.2)
    p = m.parte(pi)
    p.caja((0, 1.3, 0), (1.35, 1.4, .24), .02).caja((.15, 1.55, 0), (.38, .55, .5), .02, op='-').cil((.15, 2.1, -.5), (.15, 2.1, .5), .38, op='-').elipse((1.15, 2.7, 0), (.85, 1.0, .6), op='-').elipse((-1.1, 2.9, 0), (.5, .6, .6), op='-')
    p.caja((1.0, .15, .55), (.28, .18, .22), .02, rot(y=30, z=12)).caja((-.7, .12, .6), (.22, .15, .2), .02, rot(y=-20))
    m = K('ataud', 'bajo', 420, 2, r=.8, peso=.8)
    p = m.parte(mat('madera', '#4e3c34', sucio=1))
    F = poli((.22, -.95), (.40, .45), (.24, .95), esp=True)
    p.prisma(F, (0, .22, 0), .22, rot(x=90), bisel=.1).prisma(F * .74, (0, .36, 0), .22, rot(x=90), op='-', mat=mat('liso', '#120e12')).prisma(F * 1.05, (.46, .30, .1), .055, rot(x=90, y=14) @ rot(y=-28), bisel=.2)
    craneo(m, hu, (0, .26, -.62), .13, rot(x=-70))
    m = K('farola', 'bajo', 280, 3, 1.1, r=.3, peso=.6, luz=[0, 2.55, 0, '#7affd0', 5.5])
    p = m.parte(hi, k=.004)
    p.cil((0, -.05, 0), (0, .3, 0), .16, .08, .02).caps((0, .2, 0), (0, 2.3, 0), .045, .04).toro((0, 1.2, 0), .07, .02)
    farol(m, (0, 2.55, 0), hi, an, 1.9)
    m = K('huesos', 'suelto', 250, 1.4, 1.1, r=.45, peso=1.6)
    for c, y in (((0, .12, 0), 20), ((.26, .10, .12), -50), ((-.16, .10, .24), 80)):
        craneo(m, hu, c, .14, rot(x=-14, y=y))
    m.parte(hu).caps((-.45, .04, -.1), (.05, .05, -.35), .028).elipse((-.45, .04, -.1), .045).elipse((.05, .05, -.35), .045)
    m = K('arbusto', 'suelto', 140, 1.2, .9, r=.4, peso=1.6)
    mata(m, co, .45, .65, 9, 7, .030)
    return K


def dragon():
    K = Kit(7)
    ob, ro = mat('cristal', '#241a1e', frec=1.2, rug=.2, metal=.2, brillo=.05, cluz='#ff5a2a', luz='#6a4a50'), mat('roca', '#4a3a38', esc=1.4, luz='#80665e', sombra='#1a1010')
    la, co = mat('lava', '#2e2020', cluz='#ff7a1a', brillo=1.1, esc=1.2), mat('corteza', '#2a2020', luz='#5a4844', sombra='#0c0808')
    hu, pi = mat('hueso', '#d0bca0', luz='#f4e4cc'), mat('sillar', '#5a4440', frec=.9, luz='#8a6c62', sombra='#1e1414')
    hi, te, bo = mat('hierro', '#4a3e3c', sucio=1), mat('tela', '#8a1f1c'), mat('oro', '#b8842e')
    m = K('risco_a', 'bloque', 420, 5, .8, r=1.5, peso=3, luz=[0, .8, .9, '#ff7a1a', 3.])
    roca(m, ro, 1.4, 1.6, 7, 6, None, afil=.4)
    p = m.parte(la, k=.05)
    p.tubo((.5, 1.9, .7), (.6, 1.0, 1.1), (.35, 0, 1.35), .20, .30).tubo((-.6, 1.5, .5), (-.9, .8, .8), (-.95, 0, 1.0), .14, .22)
    m = K('risco_b', 'bloque', 360, 5, .8, r=1.1, peso=2.5)
    al = np.random.default_rng(2)
    p = m.parte(ob, k=.01)
    for i in range(9):
        f = i * 2.4
        d = v3(np.cos(f), 0, np.sin(f)) * .72 * np.sqrt(i / 9)
        l = 3.6 * (1 - .6 * i / 9) * (.85 + .3 * al.random())
        p.prisma(np.array([(.26, 0), (.22, l * .65), (.03, l), (-.12, l * .8), (-.26, 0)]), d - v3(0, .1, 0), .18, base_y(uni(d + v3(0, 1.7, 0))) @ rot(y=i * 47), bisel=.6)
    m = K('roca_a', 'bajo', 180, 2, .9, r=.6, peso=3)
    roca(m, ro, .6, .75, 4, 8)
    m = K('arbol_a', 'bloque', 480, 5, r=.8, peso=2)
    a, T = tronco(m, co, 3.8, .32, 1.0, 8, 9, rama_l=1.4, sube=.7, punta=.25)
    m.parte(la).tubo((.1, .4, .26), (.1, 1.0, .30), (.0, 1.6, .22), .06, .02)
    m = K('craneo', 'bloque', 560, 4, r=1.5, peso=.6)
    g = cabeza_dragon(m, (0, .75, -.2), 1.35, hu, hu, '#140a08', rot(x=6), cuernos='atras', hueso=None, boca=None, hocico=1.0, cuerno=hu.de(color='#8a7058'), puas=False)
    m = K('costillar', 'bloque', 420, 5, r=1.6, peso=.7)
    p = m.parte(hu, k=.02)
    p.tubo((-.2, .2, -2.), (0, .85, 0), (.1, .2, 2.), .19, .12)
    for i in range(6):
        z = -1.5 + .58 * i
        for s in (-1, 1):
            p.tubo((0, .52, z), (1.5 * s, 1.1 + .3 * (i % 2), z), (.62 * s, 2.7 - .16 * abs(i - 2.5), z + .2), .13, .02)
    m = K('torre_rota', 'bloque', 460, 4, r=1.5, peso=.6)
    p = m.parte(pi)
    p.cil((0, -.1, 0), (0, 2.9, 0), 1.35, 1.2, .02).cil((0, .8, 0), (0, 3.2, 0), .95, op='-').elipse((.9, 3.0, .6), (1.3, 1.3, 1.3), op='-')
    for i in range(8):
        f = i * .785
        p.caja((np.cos(f) * 1.1, 3.0, np.sin(f) * 1.1), (.20, .24, .16), .02, rot(y=-np.degrees(f) + 90)) if np.cos(f) * .9 + np.sin(f) * .6 < .5 else None
    p.caja((1.5, .2, .8), (.32, .24, .26), .03, rot(y=40, z=16))
    m = K('estandarte', 'bajo', 260, 3.4, r=.3, peso=.8, vaiven=1)
    m.parte(hi).caps((0, -.05, 0), (0, 3.2, 0), .05, .04).caps((-.46, 2.95, .04), (.46, 2.95, .04), .03).prisma(poli((.07, 0), (0, .3), esp=True), (0, 3.2, 0), .03, bisel=.8)
    m.parte(te).prisma(poli((.42, 0), (.42, -1.5), (.28, -1.25), (.14, -1.62), (0, -1.3), esp=True), (0, 2.92, .06), .02)
    m.parte(bo).prisma(EMBLEMAS['llama'](.28), (0, 2.36, .085), .012)
    m = K('brasero', 'bajo', 280, 1.8, 1.1, r=.4, peso=.7, luz=[0, 1.2, 0, '#ff8a2a', 5.5])
    p = m.parte(hi, k=.004)
    for i in range(3):
        f = i * 2.094
        d = v3(np.cos(f), 0, np.sin(f))
        p.tubo(d * .42 - v3(0, .03, 0), d * .16 + v3(0, .45, 0), d * .34 + v3(0, .92, 0), .045, .035)
    p.cil((0, .74, 0), (0, 1.02, 0), .22, .42, .02).cil((0, .88, 0), (0, 1.2, 0), .32, .42, op='-')
    llama(m, fuego(), (0, .90, 0), .27, .75, 8, 3)
    m = K('cadena', 'bajo', 240, 2.4, r=.5, peso=.5)
    m.parte(hi).cil((0, -.05, 0), (0, .25, 0), .32, .26, .03).toro((0, .36, 0), .15, .05, (0, 0, 1))
    cadena_(m, [v3(0, .30, 0), v3(.35, .10, .15), v3(.75, .09, .0), v3(1.1, .09, .25)], hi, None, .12, .036)
    m = K('grieta_fuego', 'suelto', 170, 1.8, r=.7, peso=1.4, luz=[0, .35, 0, '#ff7a1a', 2.8])
    p = m.parte(la, k=.05)
    for i in range(6):
        f = i * 1.047
        p.elipse((np.cos(f) * .45, -.03, np.sin(f) * .38), (.32, .15, .28))
    p.elipse((0, .10, 0), (.32, .13, .24), op='-', k=.05, mat=fuego('#ff7a1a'))
    m = K('huesos', 'suelto', 210, 1.4, 1.1, r=.4, peso=1)
    craneo(m, hu, (.0, .12, .05), .16, rot(x=-15, y=-35))
    m.parte(hu).caps((-.4, .04, -.2), (.1, .05, -.35), .03).elipse((-.4, .04, -.2), .05).elipse((.1, .05, -.35), .05)
    m.parte(hi).caps((.2, .04, .3), (.65, .05, -.1), .018).prisma(poli((.05, 0), (.05, .4), (0, .5), esp=True), (.2, .04, .3), .01, base_y((-.75, 0, .66)), bisel=.5)
    return K


def eclipse():
    K = Kit(8)
    ro, cr = mat('roca', '#3a3250', esc=1.3, luz='#7a6aa0', sombra='#120e20'), mat('cristal', '#7a4ae0', emite=.30, cluz='#b88aff', luz='#d8c0ff')
    or_, pi = mat('cristal', '#e0a030', emite=.35, cluz='#ffd070', luz='#fff0c0'), talla('#5a5078', luz='#9a8cc0', sombra='#1c1630')
    bo, ru = mat('oro', '#d0a04a'), mat('runas', '#4a4064', cluz='#c89aff', frec=.6)
    m = K('risco_a', 'bloque', 400, 5, .8, r=1.5, peso=3)
    roca(m, ro, 1.4, 1.5, 7, 9, None, afil=.45)
    m = K('islote', 'bloque', 420, 4, .8, r=1.2, peso=1.6, flota=1)
    p = m.parte(ro, k=.12)
    p.elipse((0, 1.6, 0), (1.15, .34, 1.0))
    al = np.random.default_rng(4)
    for i in range(7):
        f = i * 2.4
        q = .7 * np.sqrt(i / 7)
        p.tubo((np.cos(f) * q, 1.5, np.sin(f) * q), (np.cos(f) * q * .9, 1.0, np.sin(f) * q * .9), (np.cos(f) * q * .6, .55 - .4 * (1 - q) * al.random(), np.sin(f) * q * .6), .36, .03)
    cristales(m, cr, (.1, 1.75, 0), .8, 6, 'cuerpo', None, semilla=4)
    m = K('cristal_a', 'bloque', 340, 4, r=1., peso=2.5, luz=[0, 1.2, 0, '#a87aff', 4.])
    cristales(m, cr, (0, -.05, 0), 2.7, 9, 'cuerpo', None, semilla=2)
    m.parte(ro, k=.1).elipse((0, -.05, 0), (.8, .25, .7))
    m = K('cristal_b', 'bajo', 240, 2, r=.5, peso=1.8, luz=[0, .5, 0, '#ffc85a', 2.6])
    cristales(m, or_, (0, -.05, 0), 1.15, 7, 'cuerpo', None, semilla=5)
    m.parte(ro, k=.1).elipse((0, -.05, 0), (.5, .16, .45))
    m = K('roca_a', 'bajo', 180, 2, .9, r=.6, peso=2.5)
    roca(m, ro, .6, .75, 4, 5)
    m = K('arco_roto', 'bloque', 460, 4, r=1.5, peso=.8)
    p = m.parte(pi)
    p.caja((-1.15, 1.2, 0), (.30, 1.3, .30), .02).caja((1.15, .75, 0), (.30, .85, .30), .02)
    for i in range(7):
        f = np.radians(180 - 22 * i)
        if i < 5:
            p.caja((np.cos(f) * 1.15, 2.45 + np.sin(f) * 1.15, 0), (.30, .235, .28), .02, rot(z=np.degrees(f)))
    p.caja((.85, 3.35, .1), (.26, .2, .26), .02, rot(z=30, y=20)).caja((1.15, 2.35, 0), (.27, .26, .26), .02, rot(z=-14, y=12))
    m.parte(bo).toro((-1.15, 2.42, 0), .34, .05).toro((1.15, 1.55, 0), .34, .05)
    m = K('columna', 'bloque', 340, 3.4, r=.6, peso=1)
    columna(m, pi, .36, 3.2, False, bo, 8)
    m = K('monolito', 'bloque', 260, 4, r=.7, peso=1, luz=[0, 1.6, .4, '#c89aff', 4.])
    m.parte(ru).prisma(poli((.55, -.1), (.62, 2.6), (.30, 3.4), (-.45, 3.1), (-.60, 1.2), (-.52, -.1)), (0, 0, 0), .26, bisel=.35)
    m.parte(luz('#ffcf6a', 1.)).prisma(EMBLEMAS['sol'](.34), (0, 2.2, .26), .05)
    m = K('arbol_a', 'bloque', 520, 5, r=.9, peso=1.8, luz=[0, 3.2, 0, '#b88aff', 4.])
    a, T = tronco(m, mat('corteza', '#2e2840', luz='#6a5e90', sombra='#0e0a18'), 3.8, .30, .9, 6, 6, rama_l=1.4, sube=.6)
    for i, t in enumerate([a, *T]):
        cristales(m, [cr, or_][i % 3 == 0], np.asarray(t) - v3(0, .2, 0), .75, 5, 'cuerpo', None, semilla=i)
    m = K('estatua', 'bloque', 520, 3.4, r=.7, peso=.8)
    estatua(m, pi, 2.8, 'espada', 'capucha')
    m.parte(luz('#ffcf6a', 1.)).elipse((0, 2.62, .12), (.05, .08, .03))
    m = K('esfera', 'bajo', 320, 2, r=.6, peso=.5, luz=[0, 1.3, 0, '#ffc85a', 3.5])
    m.parte(pi).cil((0, -.05, 0), (0, .5, 0), .42, .26, .03)
    m.parte(mat('cristal', '#15101f', rug=.05, metal=.5, brillo=.1)).elipse((0, 1.25, 0), .34)
    b = m.parte(bo)
    b.toro((0, 1.25, 0), .52, .030, (.2, 1, .1)).toro((0, 1.25, 0), .60, .026, (.9, .5, .1)).toro((0, 1.25, 0), .46, .026, (-.4, .4, 1))
    m = K('esquirlas', 'suelto', 170, 1.2, 1., r=.4, peso=2.2)
    cristales(m, cr, (0, -.05, 0), .42, 7, 'cuerpo', None, semilla=8)
    m = K('farol', 'bajo', 260, 2.6, 1.1, r=.3, peso=.4, luz=[0, 2.0, 0, '#ffc85a', 5.])
    m.parte(pi).cil((0, -.05, 0), (0, .3, 0), .22, .12, .02)
    m.parte(bo, k=.01).caps((0, .2, 0), (0, 1.6, 0), .045, .035).tubo((0, 1.55, 0), (.38, 1.75, 0), (.12, 2.35, 0), .035, .012).tubo((0, 1.55, 0), (-.38, 1.75, 0), (-.12, 2.35, 0), .035, .012)
    m.parte(luz('#ffcf6a', 1.)).prisma(EMBLEMAS['estrella'](.40), (0, 2.0, 0), .05, bisel=.8)
    return K


REGIONES = {f.__name__: f for f in (bosque, montanas, desierto, pantanos, congelado, muertos, dragon, eclipse)}
