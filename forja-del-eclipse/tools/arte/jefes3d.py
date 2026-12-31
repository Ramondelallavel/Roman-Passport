"""Los jefes de Ardehm, primera parte: figuras humanas, reyes, titanes y gólems."""
import monstruos
from monstruos import *
from monstruos import _m


def cadena_(m, pts, mt, hueso, r=.022, gr=.007, n=None, malla='cuerpo'):
    """Cadena de eslabones a lo largo de una curva."""
    P = curva(pts, 8)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = n or max(3, int(L[-1] / (r * 1.35)))
    p = m.parte(mt, malla=malla, hueso=hueso, k=.001, s=.02)
    for i in range(n):
        t = L[-1] * (i + .5) / n
        c = np.array([np.interp(t, L, P[:, k]) for k in range(3)])
        d = np.array([np.interp(min(L[-1], t + 1e-2), L, P[:, k]) for k in range(3)]) - np.array([np.interp(max(0, t - 1e-2), L, P[:, k]) for k in range(3)])
        d /= np.linalg.norm(d) + 1e-9
        u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        p.toro(c, r, gr, u if i % 2 else w)
    return p


def llamas(m, mt, c, r, alto, n, hueso, malla='cuerpo', semilla=1, sim=False, inclina=(0, 0, 0)):
    """Penacho de llamas."""
    al = np.random.default_rng(semilla)
    if mt.tipo in ('liso', 'lava'):
        mt = fuego(mt.f[25:28] if mt.tipo == 'lava' else mt.f[11:14])
    p = m.parte(mt, malla=malla, hueso=hueso, k=r * .25, s=.03, sim=sim)
    c, i0 = np.asarray(c, float), np.asarray(inclina, float)
    for i in range(n):
        f = i * 2.4
        q = np.sqrt((i + .5) / n)
        b = c + v3(np.cos(f) * r * q, 0, np.sin(f) * r * q)
        h = alto * (1.15 - .6 * q) * (.75 + .5 * al.random())
        p.tubo(b, b + v3(np.cos(f) * r * .5, h * .5, np.sin(f) * r * .5) + i0 * .4 * h, c + v3((al.random() - .5) * r, h, (al.random() - .5) * r) + i0 * h, r * .42 * (1.1 - .4 * q), .002)
    return p


def antorcha_hombro(m, a, metal, fuego, dy=.10, r=.065, alto=.24):
    """Brasero sobre cada hombro."""
    e = a.e
    o = a.hombro + v3(.02, dy, -.02) * e
    p = m.parte(metal, hueso='hombro_l', malla='cuerpo', sim=True, k=.004)
    p.cil(o, o + v3(0, .055, 0) * e, r * .55 * e, r * 1.15 * e, .006 * e).cil(o + v3(0, .025, 0) * e, o + v3(0, .09, 0) * e, r * .7 * e, r * 1.0 * e, op='-')
    for i in range(5):
        f = i * 1.257
        d = v3(np.cos(f), 0, np.sin(f))
        p.tubo(o + v3(0, .045, 0) * e + d * r * 1.05 * e, o + v3(0, .075, 0) * e + d * r * 1.5 * e, o + v3(0, .13, 0) * e + d * r * 1.15 * e, .010 * e, .001)
    llamas(m, fuego, o + v3(0, .05, 0) * e, r * .8 * e, alto * e, 7, 'hombro_l', sim=True)


def pergamino(m, c, ancho, largo, hueso, R=None, mt=None, sello='#a02020', n=5, malla='cuerpo'):
    """Hoja escrita que cuelga."""
    R = np.eye(3) if R is None else R
    c = np.asarray(c, float)
    p = m.parte(mt or mat('lino', '#d8c694', sombra='#8a7040'), hueso=hueso, malla=malla, s=.03)
    g = max(.0045, ancho * .05)
    p.prisma(poli((ancho / 2, 0), (ancho / 2, -largo * .9), (ancho * .28, -largo), esp=True), c, g, R, bisel=.2)
    p.caps(c - R @ v3(ancho * .55, 0, 0), c + R @ v3(ancho * .55, 0, 0), g * 2.2, g * 2.2)
    for i in range(n):
        y = -largo * (.14 + .62 * i / n)
        p.caja(c + R @ v3(0, y, g), (ancho * (.36 - .06 * (i % 2)), largo * .016, g), .001, R, op='p', mat=mat('liso', '#3a2a1a'), off=.004)
    if sello:
        m.parte(mat('liso', sello, rug=.3), hueso=hueso, malla=malla).elipse(c + R @ v3(0, -largo * .84, g), v3(ancho * .17, ancho * .17, g * 1.6), R)
    return p


# ───────────────────────── Bosque ─────────────────────────
def verdugo():
    m, a = humano('verdugo', sexo=1, musculo=1, peso=.78, talla=1.95, esc={'hand': 1.25, 'neck_01': (.55, 1.25), 'upperarm': (1.05, 1.12), 'lowerarm': (1.08, 1.12)})
    e = a.e
    cu, c2, hi = mat('cuero', '#2a1e19', luz='#5e4636'), mat('cuero', '#4a2a1e'), mat('hierro', '#5a5552', sucio=1)
    sa = mat('tela', '#6a1a18')
    p = piel(m, a, mat('piel', '#a88e80', sombra='#4e3a34', sucio=.8, rel=1.7), malla='cuerpo')
    for x, y, g in ((.07, .02, 24), (-.09, .06, -30), (.02, -.10, 12)):  # cicatrices
        p.caja(a.pecho + v3(x, y, .15) * e, v3(.060, .006, .2) * e, .002, rot(z=g), op='p', mat=mat('piel', '#6a3a34'), rel=-.003 * e)
    # capucha sin rostro
    h = m.parte(cu, hueso='head', malla='cuerpo', k=.02 * e)
    h.cuerpo(.013 * e, .012).cuerpo(.013 * e, 'cabeza').plano((0, a.menton - .05 * e, 0), (0, -1, .15), op='&')
    h.elipse(a.cc + v3(0, .02, .01) * e, v3(.093, .125, .108) * e).tubo(a.cc + v3(0, .09, -.01) * e, a.cc + v3(0, .20, -.02) * e, a.cc + v3(.02, .22, -.13) * e, .070 * e, .010 * e)
    for s in (-1, 1):  # hundimientos donde irían los ojos
        h.elipse(a.cc + v3(.040 * s, .012, .125) * e, v3(.026, .018, .022) * e, op='-', k=.02 * e, mat=mat('cuero', '#140e0c'))
    h.caja(a.cc + v3(0, -.03, .12) * e, v3(.0035, .10, .05) * e, .001, op='p', mat=mat('soga', '#8a7048'), off=.004, rel=.003 * e)
    for i in range(6):
        h.caja(a.cc + v3(0, .055 - .034 * i, .12) * e, v3(.015, .003, .05) * e, .001, rot(z=14 * (-1) ** i), op='p', mat=mat('soga', '#8a7048'), off=.004, rel=.003 * e)
    esclavina(m, a, cu, c2, 'cuerpo', .17, .22)
    cinturon(m, a, mat('cuero', '#1e1613'), hi, .085, malla='cuerpo', off=.018)
    calavera(m, (0, a.pelvis[1] + .075 * e, a.frente(a.pelvis[1] + .075 * e) + .035 * e), .052 * e, mat('hueso'), 'cuerpo', 'pelvis')
    delantal(m, a, c2, hi, 'cuerpo', .60, .17)
    faldar(m, a, cu, hi, 2, .20, 'cuerpo')
    pantalon(m, a, mat('tela', '#2c2826'), 1.95, malla='cuerpo')
    botas(m, a, cu, hi, 1.35, malla='cuerpo')
    brazales(m, a, hi, mat('hierro', '#3a3432'), 'placas', 'cuerpo', 'pinchos')
    guantes(m, a, cu, malla='cuerpo')
    hombreras(m, a, 'placas', hi, mat('hierro', '#3a3432'), 'pinchos', 1.15, 'cuerpo', lados=(1, 0))
    vendas(m, a, mat('venda', '#8a7258'), .7, 1.1, 'cuerpo')
    cadena_(m, [a.hombro * [-.8, 1, 0] + v3(0, .03, .10) * e, a.pecho + v3(0, .02, .19) * e, v3(.15 * e, a.pelvis[1] + .09 * e, .13 * e)], hi, 'spine_03', .026 * e, .009 * e)
    # patíbulo a la espalda, con su soga
    w = m.parte(mat('madera', '#4e3524'), hueso='spine_03', malla='cuerpo', k=.004)
    z = a.espalda(a.pecho[1]) - .075 * e
    w.caja((-.10 * e, a.pecho[1] + .26 * e, z), v3(.042, .56, .042) * e, .006 * e, rot(z=6))
    t = v3(-.10, 0, 0) * e + v3(-.055 * e, a.pecho[1] + .78 * e, z)
    w.caja(t + v3(.20, 0, 0) * e, v3(.30, .036, .036) * e, .006 * e).caps(t + v3(.02, -.18, 0) * e, t + v3(.20, -.02, 0) * e, .022 * e, .022 * e)
    s = m.parte(mat('soga', '#b89c66'), hueso='spine_03', malla='cuerpo', k=.003)
    q = t + v3(.42, 0, 0) * e
    s.caps(q, q - v3(0, .20, 0) * e, .011 * e, .011 * e).toro(q - v3(0, .275, 0) * e, .060 * e, .012 * e, (0, 0, 1), fy=1.25)
    for i in range(4):
        s.toro(q - v3(0, .165 + .017 * i, 0) * e, .015 * e, .009 * e)
    for x in (.0, .012):
        s.toro(t + v3(.42 - x, 0, 0) * e, .040 * e, .010 * e, (1, 0, 0))
    arma_en(m, 'gran_hacha', 5, esc=1.15)
    return _m(m, 'dosmanos')


def morvath():
    m, a = sin_cuerpo('morvath', sexo=1, musculo=.9, peso=.7, talla=1.85, esc={'upperarm': (1.35, 1), 'lowerarm': (1.45, 1), 'hand': 1.9, 'thigh': (.8, 1), 'calf': (.78, 1), 'clavicle': 1.35, 'neck_01': (.6, 1)})
    monstruos.ent(m, a, 1)
    e, al = a.e, np.random.default_rng(12)
    co, so, hu = mat('corteza', '#4a3826', esc=.55), mat('soga', '#b89c66'), mat('hueso', '#c8ba94')
    r = m.parte(co, k=.02 * e, s=.05, sim=True)
    ramas = []
    for (d, l, g) in (((.55, .85, -.10), .95, .060), ((.95, .42, -.05), .85, .048), ((.18, 1., -.30), .80, .050)):
        d = v3(*d) / np.linalg.norm(d)
        o = a.hombro + v3(-.02, .06, -.04) * e
        f = o + d * l * e
        c = o + d * l * .55 * e + v3(.05, .12, 0) * e
        r.tubo(o, c, f, g * e, .010 * e, hueso='hombro_l')
        B = lambda t: (1 - t) ** 2 * o + 2 * t * (1 - t) * c + t * t * f
        for t in (.38, .55, .72, .88):
            q = B(t)
            e_ = v3((al.random() - .3) * .5, .5 * al.random() + .1, (al.random() - .5) * .8) * .36 * e * (1.1 - t * .5)
            r.tubo(q, q + e_ * .6 + v3(0, .03, 0) * e, q + e_, g * .42 * e, .003 * e, hueso='hombro_l')
        ramas.append((B(.93), B(.62)))
    ho = mat('pluma', '#7a3a22', esc=.7, luz='#c8743a')
    for q, _ in ramas:
        hojas(m, a, ho, q, v3(.15, .11, .15) * e, 16, 'cuerpo', 'hombro_l', .13, hacia=(.3, -.9, 0))
    # los ahorcados
    for i, (s, q) in enumerate(((1, ramas[1][0]), (-1, ramas[1][0]), (1, ramas[0][1]), (-1, ramas[2][0]), (1, ramas[1][1]), (-1, ramas[0][1]))):
        q = q * [s, 1, 1]
        l = (.20 + .10 * ((i * 3) % 4) / 3) * e
        H = 'hombro_l' if s > 0 else 'hombro_r'
        p = m.parte(so, k=.002, hueso=H, s=.02)
        p.caps(q, q - v3(0, l, 0), .010 * e, .010 * e).toro(q, .030 * e, .010 * e, (1, .2, 0))
        z = q - v3(0, l + .045 * e, 0)
        if i % 3 == 2:  # farol de huesos
            calavera(m, z - v3(0, .02, 0) * e, .062 * e, hu, 'cuerpo', H, rot(y=30 * s), ojos_=luz('#ff7a2a'))
            continue
        p.toro(z + v3(0, .03, 0) * e, .030 * e, .009 * e, (0, 1, 0))
        calavera(m, z + v3(.004, .055, .012) * e, .045 * e, hu, 'cuerpo', H, rot(x=24, z=14 * s))
        b = m.parte(hu, k=.004 * e, hueso=H, s=.02)
        b.caps(z, z - v3(0, .15, 0) * e, .009 * e, .009 * e)
        for k in range(4):
            y = z - v3(0, .025 + .024 * k, 0) * e
            b.toro(y, (.040 - .004 * k) * e, .0055 * e, (0, 1, .25), fz=.7)
        for x in (-1, 1):
            b.caps(z + v3(.045 * x, -.015, 0) * e, z + v3(.060 * x, -.13, .01) * e, .008 * e, .006 * e).caps(z + v3(.025 * x, -.16, 0) * e, z + v3(.030 * x, -.32, .01) * e, .010 * e, .007 * e)
        b.elipse(z - v3(0, .155, 0) * e, v3(.042, .022, .028) * e)
        m.parte(mat('tela', '#5a4a34'), hueso=H, s=.03).falda(z - v3(0, .10, 0) * e, (.036 * e, .028 * e), (.055 * e, .045 * e), .13 * e, .006 * e, n=5, amp=.008 * e, rag=.35)
    # corona de estacas y corazón de brasas
    k = m.parte(co, k=.01 * e, hueso='head', s=.03)
    for i in range(7):
        f = np.radians(-90 + 30 * i)
        d = v3(np.sin(f), 0, np.cos(f))
        o = a.cc + v3(0, .13, 0) * e + d * .115 * e
        k.tubo(o, o + d * .06 * e + v3(0, .10, 0) * e, o + d * .04 * e + v3(0, .25 - .03 * abs(i - 3), 0) * e, .030 * e, .003 * e)
    m.parte(luz('#ff6a2a', .9), hueso='spine_03').elipse(a.pecho + v3(.02, .06, .165) * e, v3(.040, .062, .03) * e, rot(z=20))
    g = m.parte(co, k=.006 * e, hueso='spine_03', s=.02)
    for i in range(6):
        f = i * 1.047
        c = a.pecho + v3(.02 + .065 * np.cos(f), .06 + .09 * np.sin(f), .17) * e
        g.tubo(c, a.pecho + v3(.02 + .05 * np.cos(f + .5), .06 + .06 * np.sin(f + .5), .215) * e, a.pecho + v3(.02 - .01 * np.cos(f), .06 - .02 * np.sin(f), .20) * e, .020 * e, .006 * e)
    mechones(m, a, mat('limo', '#6a7a3a', rug=.9), [(a.cc + v3(0, -.10, .10) * e, v3(.07, .03, .05) * e)], 14, .16 * e, 'cuerpo', 'head', abajo=(0, -1, .1), r=.13)
    return _m(m, 'titan', 1.8, brillo='#ff6a2a')


# ───────────────────────── Montañas ─────────────────────────
def ignarok():
    m, a = sin_cuerpo('ignarok', sexo=1, musculo=1, peso=.6, talla=1.78, esc={'upperarm': (1.15, 1), 'lowerarm': (1.25, 1), 'hand': 1.3, 'thigh': (.72, 1), 'calf': (.72, 1), 'clavicle': 1.45, 'neck_01': (.4, 1)})
    e = a.e
    hi, h2, br = mat('hierro', '#4c4644', rug=.45), mat('hierro', '#6e6661'), mat('oro', '#a8662e')
    la, fu = mat('lava', '#2a1c18', cluz='#ff7a1a', brillo=1., esc=.5), luz('#ffb42a', 1.)
    golem(m, a, hi, la, fu, 'metal', 1.22, cabeza=False, puno=.6)
    c = a.pecho + v3(0, .08, .02) * e
    # vientre de horno
    t = m.parte(hi, k=.012 * e, hueso='spine_03', s=.03)
    t.cil(c - v3(0, .27, 0) * e, c + v3(0, .22, 0) * e, .285 * e, .235 * e, .05 * e, fz=.92)
    t.caja(c + v3(0, -.05, .27) * e, v3(.13, .115, .12) * e, .05 * e, op='-', k=.01 * e, mat=mat('lava', '#ff7a1a', emite=.6, cluz='#ffa02a'))
    t.caja(c + v3(0, -.05, .30) * e, v3(.162, .147, .10) * e, .05 * e, op='p', modo=2, off=.012 * e, mat=br, rel=.006 * e)
    for y in (-.24, .17):
        t.plano(c + v3(0, y, 0) * e, (0, 1, 0), op='p', modo=2, off=.022 * e, mat=br, rel=.007 * e)
    g = m.parte(h2, k=.002, hueso='spine_03', s=.02)
    for x in (-.09, -.045, 0, .045, .09):
        g.caps(c + v3(x, -.16, .265 - abs(x) * .3) * e, c + v3(x, .06, .262 - abs(x) * .3) * e, .011 * e, .011 * e)
    g.caps(c + v3(-.13, -.03, .235) * e, c + v3(.13, -.03, .235) * e, .010 * e, .010 * e)
    m.parte(fu, hueso='spine_03').elipse(c + v3(0, -.07, .15) * e, v3(.10, .07, .05) * e)
    v = m.parte(br, k=.001, hueso='spine_03', s=.02)
    for y in (-.24, .17):
        for i in range(14):
            f = i * .4488
            v.elipse(c + v3(np.sin(f) * (.275 if y < 0 else .238), y, np.cos(f) * (.253 if y < 0 else .22)) * e, .014 * e)
    # yelmo de caldera hundido entre los hombros
    h = m.parte(hi, k=.006 * e, hueso='head', s=.02)
    o = a.cc + v3(0, -.02, .04) * e
    h.cil(o - v3(0, .10, 0) * e, o + v3(0, .05, 0) * e, .135 * e, .125 * e, .02 * e).elipse(o + v3(0, .05, 0) * e, v3(.125, .095, .125) * e)
    h.caja(o + v3(0, .012, .12) * e, v3(.088, .015, .07) * e, .004 * e, op='-', mat=mat('lava', '#ff8a24', emite=.7, cluz='#ffb03a'))
    h.caja(o + v3(0, .012, .12) * e, v3(.105, .032, .07) * e, .010 * e, op='p', modo=2, off=.008 * e, mat=br, rel=.005 * e)
    for i in range(5):
        h.caja(o + v3((i - 2) * .034, -.060, .13) * e, v3(.007, .024, .05) * e, .002, op='-', mat=mat('lava', '#ff7a1a', emite=.6, cluz='#ffa02a'))
    m.parte(fu, hueso='head', sim=True).elipse(o + v3(.042, .012, .095) * e, v3(.026, .012, .012) * e)
    for s in (-1, 1):
        h.tubo(o + v3(.10 * s, .07, .0) * e, o + v3(.24 * s, .10, .02) * e, o + v3(.25 * s, .27, .06) * e, .040 * e, .004 * e, mat=br)
    # chimeneas
    for x, z, l, r in ((.13, -.17, .40, .060), (-.13, -.17, .34, .060), (0, -.22, .52, .070)):
        b = c + v3(x, .15, z) * e
        q = m.parte(hi, k=.004, hueso='spine_03')
        q.cil(b, b + v3(x * .25, l, -.05) * e, r * e, r * .85 * e, .008 * e)
        u = b + v3(x * .25, l, -.05) * e
        q.cil(u - v3(0, .035, 0) * e, u + v3(0, .02, 0) * e, r * 1.12 * e, None, .006 * e, mat=br).cil(u - v3(0, .05, 0) * e, u + v3(0, .1, 0) * e, r * .66 * e, None, op='-', mat=mat('lava', '#ff7a1a', emite=.8, cluz='#ffb03a'))
        llamas(m, mat('lava', '#e8641a', emite=.75, cluz='#ffc04a', esc=.4), u, r * .6 * e, .20 * e, 5, 'spine_03', semilla=int(l * 100))
    # puños de martillo pilón
    f = m.parte(h2, k=.008 * e, sim=True, hueso='hand_l', s=.02)
    w = a.muneca + v3(.15, 0, 0) * e
    f.cil(w - v3(.02, .19, 0) * e, w + v3(-.02, .16, 0) * e, .125 * e, None, .018 * e).caja(w, v3(.10, .085, .10) * e, .02 * e, mat=hi)
    for y in (-.155, .125):
        f.cil(w + v3(-.02, y - .018, 0) * e, w + v3(-.02, y + .018, 0) * e, .135 * e, None, .006 * e, mat=br)
    return _m(m, 'pesado', 1.8, brillo='#ff8a24')


def gemelo():
    m, a = humano('gemelo', sexo=1, musculo=.95, peso=.75, talla=1.55, esc={'thigh': (.68, 1.15), 'calf': (.68, 1.2), 'upperarm': (.92, 1.2), 'lowerarm': (.95, 1.25), 'hand': 1.45, 'head': 1.28, 'clavicle': 1.25, 'neck_01': (.5, 1.2), 'foot': 1.25})
    e = a.e
    hi, bo, cu = mat('acero', '#8a8e96'), mat('oro', '#b07a34'), mat('cuero', '#3a2a20')
    ru = luz('#ffb03a', .95)
    camisa(m, a, mat('malla', '#6a6c70'), 1.9, malla='cuerpo')
    piel(m, a, '#c08e70', malla='cuerpo')
    ojos_luz(m, a, '#ffc04a', .8)
    coraza(m, a, hi, bo, 'rica', 'martillo', ru, malla='cuerpo')
    gola(m, a, hi, bo, malla='cuerpo')
    cinturon(m, a, cu, bo, .08, forma='martillo', malla='cuerpo')
    hombreras(m, a, 'grande', hi, bo, 'remaches', 1.2, 'cuerpo', gema=ru)
    brazales(m, a, hi, bo, 'placas', 'cuerpo', gema=ru)
    guantes(m, a, cu, hi, bo, 'cuerpo')
    pantalon(m, a, mat('malla', '#6a6c70'), malla='cuerpo')
    escarcelas(m, a, hi, bo, .2, 'cuerpo')
    faldon(m, a, mat('tela', '#7a2a22'), bo, .12, .34, emblema='martillo', malla='cuerpo')
    rodilleras(m, a, hi, bo, 'cuerpo')
    grebas(m, a, hi, bo, 'cuerpo')
    casco_abierto(m, a, hi, bo, 'cuerpo', cuernos=mat('hueso', '#c8b48a'), tam_c=1.1, cresta=True)
    b = m.parte(mat('pelo', '#b05a24', luz='#f0a04a'), hueso='neck_01', malla='cuerpo', k=.012 * e, s=.03)
    c = v3(0, a.menton + .02 * e, a.cc[2] + a.cr[2] * .75)
    for x in (-.075, -.025, .025, .075):  # barba trenzada con anillas
        for i in range(5):
            y = c[1] - .055 * e * i
            b.elipse((x * e * (1 - .08 * i), y, c[2] + .035 * e - .004 * e * i), v3(.030, .036, .028) * e * (1 - .08 * i), rot(z=12 * (-1) ** i))
        m.parte(bo, hueso='neck_01', malla='cuerpo').toro((x * e * .7, c[1] - .245 * e, c[2] + .018 * e), .020 * e, .009 * e)
    barba(m, a, mat('pelo', '#b05a24'), .08, 'cuerpo')
    capa(m, a, mat('pelambre', '#6a5444', esc=.6), None, 1.3, 52, .2, malla='cuerpo')
    arma_en(m, 'gran_martillo', 1)
    return _m(m, 'dosmanos')


def gorrak():
    m, a = humano('gorrak', sexo=1, musculo=1, peso=.92, talla=1.88, esc={'upperarm': (1.18, 1.25), 'lowerarm': (1.25, 1.3), 'hand': 1.5, 'thigh': (.76, 1.15), 'calf': (.75, 1.15), 'clavicle': 1.35, 'neck_01': (.4, 1.35), 'head': 1.05},
                  det={'chin/chin-prominent-incr': 1., 'chin/chin-width-incr': 1.})
    e = a.e
    hi, h2, bo, cu = mat('hierro', '#55504e'), mat('hierro', '#77716c'), mat('oro', '#c8923c'), mat('cuero', '#3c2a20')
    pe = mat('pelambre', '#4e4038', esc=.6)
    piel(m, a, mat('piel', '#a07868', sombra='#50362e', rel=1.8, sucio=.7), malla='cuerpo')
    ojos_luz(m, a, '#ff8a2a', 1.1)
    # yunques por puños
    q = m.parte(h2, k=.010 * e, sim=True, hueso='hand_l', s=.02)
    w = a.muneca + v3(.14, 0, 0) * e
    q.caja(w + v3(.0, .085, .03) * e, v3(.115, .060, .20) * e, .012 * e).tubo(w + v3(0, .095, .20) * e, w + v3(0, .10, .30) * e, w + v3(0, .13, .40) * e, .055 * e, .006 * e)
    q.caja(w + v3(0, .0, .02) * e, v3(.075, .055, .10) * e, .02 * e).caja(w + v3(.0, -.085, .02) * e, v3(.115, .040, .15) * e, .012 * e)
    q.cil(w - v3(.16, 0, 0) * e, w - v3(.07, 0, 0) * e, .080 * e, .075 * e, .01 * e, mat=bo)
    r = m.parte(luz('#ff9a2a', .95), sim=True, hueso='hand_l')
    r.prisma(EMBLEMAS['martillo'](.045 * e), w + v3(.112, .085, .03) * e, .008 * e, rot(y=90), bisel=.4)
    for z in (-.10, .13):
        q.elipse(w + v3(.112, .085, z + .03) * e, .016 * e, mat=bo)
    brazales(m, a, hi, bo, 'placas', 'cuerpo', 'pinchos')
    hombreras(m, a, 'grande', hi, bo, 'pinchos', 1.25, 'cuerpo')
    franja(m, a, cu, (0, a.pecho[1] + .10 * e, 0), (.7, .7, 0), .09 * e, .012, 'cuerpo', borde=bo, corta=((0, a.pecho[1], 0), (a.hombro[0] * .9, .28 * e, .5)))
    franja(m, a, cu, (0, a.pecho[1] + .10 * e, 0), (-.7, .7, 0), .09 * e, .015, 'cuerpo', borde=bo, corta=((0, a.pecho[1], 0), (a.hombro[0] * .9, .28 * e, .5)))
    z = m.parte(bo, hueso='spine_03', malla='cuerpo')
    z.prisma(EMBLEMAS['martillo'](.085 * e), (0, a.pecho[1] + .10 * e, a.frente(a.pecho[1] + .10 * e) + .030 * e), .016 * e, bisel=.5)
    cinturon(m, a, cu, bo, .11, forma='martillo', malla='cuerpo', off=.024)
    faldar(m, a, hi, bo, 3, .26, 'cuerpo')
    faldar_piel(m, a, pe, .26, 'cuerpo', 2)
    pantalon(m, a, mat('cuero', '#4a382c'), malla='cuerpo')
    botas(m, a, cu, hi, 1.35, malla='cuerpo', pelo=pe)
    k = m.parte(bo, hueso='head', malla='cuerpo', k=.004)  # la corona del rey anterior, abollada
    o = a.cc + v3(0, .075, -.005) * e
    k.cil(o, o + v3(.004, .060, 0) * e, .112 * e, .124 * e, .004 * e).cil(o - v3(0, .1, 0) * e, o + v3(0, .2, 0) * e, .100 * e, .106 * e, op='-')
    for i in range(7):
        f = i * .8976
        k.prisma(poli((.030, 0), (.020, .05), (0, .115 - .035 * (i == 2)), esp=True) * e, o + v3(.120 * np.sin(f), .045, .120 * np.cos(f)) * e, .008 * e, rot(y=np.degrees(f), x=8), bisel=.5)
        m.parte(luz(['#ff4a3a', '#ffb03a'][i % 2], .8), hueso='head', malla='cuerpo').elipse(o + v3(.126 * np.sin(f), .034, .126 * np.cos(f)) * e, .013 * e)
    d = m.parte(mat('hueso', '#e0d2ac'), hueso='head', malla='cuerpo', sim=True)
    c = v3(0, a.c.ojos['l'][0][1] - .085 * e, a.cmax[2] - .010 * e)
    d.tubo(c + v3(.030, -.005, -.012) * e, c + v3(.040, .015, .02) * e, c + v3(.036, .055, .012) * e, .013 * e, .001)
    b = m.parte(mat('pelo', '#6a6058', luz='#b8aa98'), hueso='neck_01', malla='cuerpo', k=.014 * e, s=.03)
    for x in (-.07, 0, .07):
        for i in range(6):
            b.elipse(v3(x * (1 - .06 * i), a.menton / e - .005 - .058 * i, a.cc[2] / e + .115 + .006 * i) * e, v3(.036, .040, .033) * e * (1 - .07 * i), rot(z=14 * (-1) ** i))
        m.parte(bo, hueso='neck_01', malla='cuerpo').toro(v3(x * .68, a.menton / e - .315, a.cc[2] / e + .150) * e, .021 * e, .010 * e)
    barba(m, a, mat('pelo', '#6a6058'), .09, 'cuerpo')
    capa(m, a, pe, None, 1.55, 62, .25, malla='cuerpo')
    return _m(m, 'pesado')


# ───────────────────────── Desierto ─────────────────────────
def akhem():
    m, a = humano('akhem', sexo=1, musculo=.7, peso=.22, talla=1.98, esc={'neck_01': (1.1, 1.)})
    e = a.e
    ve, bo, az = mat('venda', '#a89c88', sucio=1, var=.7), mat('oro', '#d09c3e'), mat('tela', '#1e3a6a')
    fu = luz('#ff9a3a', 1.)
    cen = mat('lava', '#5a5048', cluz='#ff8a2a', brillo=.8, esc=.5)
    p = m.parte(cen, malla='cuerpo', piel='cuerpo')
    p.cuerpo(.002 * e, .004).cuerpo(.002 * e, 'manos')
    v = m.parte(ve, piel='cuerpo', malla='cuerpo')
    v.cuerpo(.009 * e, .004).cuerpo(.006 * e, 'manos')
    v.elipse(a.pecho + v3(-.08, .0, .12) * e, v3(.09, .10, .1) * e, op='-').elipse(a.codo + v3(.05, 0, .06) * e, v3(.10, .05, .05) * e, op='-').elipse(a.rodilla + v3(0, .12, .06) * e, v3(.06, .12, .05) * e, op='-')
    al = np.random.default_rng(2)
    for i in range(22):
        y = .08 * e + (a.cmax[1] - .12 * e) * i / 22
        v.plano((0, y, 0), v3((al.random() - .5) * .9, 1, (al.random() - .5) * .6), op='p', modo=2, off=.002 * e, rel=-.004 * e)
    # máscara funeraria y tocado
    c = a.cc
    q = m.parte(bo, hueso='head', malla='cuerpo', k=.012 * e)
    q.cuerpo(.012 * e, 'cabeza').plano(c + v3(0, .0, .0) * e, (0, 0, -1), op='&')
    for s in (-1, 1):
        q.elipse(c + v3(.034 * s, .012, .115) * e, v3(.024, .011, .04) * e, rot(z=-6 * s), op='-', k=.002, mat=mat('liso', '#120a08'))
        q.elipse(c + v3(.036 * s, .012, .11) * e, v3(.034, .018, .05) * e, rot(z=-6 * s), op='p', modo=2, off=.003 * e, mat=mat('liso', '#1e3a6a'))
    q.caps(c + v3(0, -.115, .085) * e, c + v3(0, -.24, .115) * e, .017 * e, .022 * e, mat=mat('tela', '#1e3a6a'))
    m.parte(fu, hueso='head', malla='cuerpo', sim=True).elipse(c + v3(.034, .012, .090) * e, v3(.019, .009, .010) * e)
    n = m.parte(bo, hueso='head', malla='cuerpo', k=.02 * e)
    n.elipse(c + v3(0, .045, -.015) * e, v3(.118, .115, .130) * e).elipse(c + v3(0, -.03, .085) * e, v3(.082, .115, .10) * e, op='-', k=.01)
    n.prisma(poli((.09, .10), (.135, .02), (.150, -.12), (.105, -.17), esp=True) * e, c - v3(0, 0, .03) * e, .050 * e, bisel=.6, k=.02 * e)
    n.prisma(poli((.085, -.02), (.140, -.02), (.125, -.30), (.070, -.30)) * e, c + v3(0, .0, .045) * e, .016 * e, sim=True, bisel=.5, k=.01 * e, hueso='neck_01')
    for i in range(12):
        n.plano(c + v3(0, .13 - .036 * i, 0) * e, (0, 1, .25), op='p', modo=2, off=.009 * e, mat=az, rel=-.002 * e)
    u = m.parte(bo, hueso='head', malla='cuerpo')  # cobra real
    u.tubo(c + v3(0, .085, .115) * e, c + v3(0, .13, .19) * e, c + v3(0, .20, .145) * e, .016 * e, .012 * e).elipse(c + v3(0, .185, .150) * e, v3(.030, .038, .012) * e).elipse(c + v3(0, .212, .160) * e, v3(.012, .012, .020) * e)
    m.parte(luz('#ff4a2a'), hueso='head', malla='cuerpo', sim=True).elipse(c + v3(.008, .216, .172) * e, .004 * e)
    # collar ancho
    k = m.parte(bo, piel='cuerpo', malla='cuerpo')
    yc = a.cuello[1]
    k.cuerpo(.020 * e, .012).cil((0, yc - .24 * e, 0), (0, yc + .01 * e, 0), .23 * e, .19 * e, op='&').plano((0, yc - .15 * e, 0), (0, -1, 0), op='&').cil((0, yc - .4 * e, a.cuello[2]), (0, yc + .3 * e, a.cuello[2]), .075 * e, op='-')
    for i in range(4):
        k.toro((0, yc - .10 * e, a.cuello[2]), (.10 + .028 * i) * e, .009 * e, fy=40, op='p', mat=[az, luz('#36d8c8', .25), mat('tela', '#8a2a1e')][i % 3], rel=.002 * e)
    m.parte(luz('#ffb03a', .9), hueso='spine_03', malla='cuerpo').elipse((0, yc - .165 * e, a.frente(yc - .165 * e) + .020 * e), v3(.028, .020, .012) * e)
    # faldellín plisado
    f = m.parte(mat('lino', '#c8bca0'), piel='falda', malla='cuerpo')
    y = a.pelvis[1] + .06 * e
    cz, rx, rz = a.torso(y)
    f.falda((0, y, cz), (rx + .018 * e, rz + .018 * e), (rx + .09 * e, rz + .10 * e), .42 * e, .007 * e, n=26, amp=.006 * e, rag=.10, ex=.9)
    faldon(m, a, bo, mat('tela', '#1e3a6a'), .085, .50, atras=False, emblema='sol', malla='cuerpo', off=.075)
    cinturon(m, a, bo, bo, .06, forma='sol', gema=luz('#36d8c8', .7), malla='cuerpo', off=.024)
    brazales(m, a, bo, mat('tela', '#1e3a6a'), 'placas', 'cuerpo')
    b = m.parte(bo, piel='cuerpo', malla='cuerpo', sim=True)
    b.cuerpo(.014 * e, .008)
    c1, r1 = a.brazo(.45)
    b.caja(c1, v3(.032, .2, .2) * e, .004, op='&')
    # disco solar alado a la espalda
    o = a.pecho + v3(0, .34, -.24) * e
    d = m.parte(bo, hueso='spine_03', malla='cuerpo', k=.004)
    d.toro(o, .235 * e, .020 * e, R=rot(x=90))
    for i in range(16):
        g = i * np.pi / 8
        w = v3(np.sin(g), np.cos(g), 0)
        d.prisma(poli((.024, 0), (0, .13 if i % 2 == 0 else .08), esp=True) * e, o + w * .245 * e, .010 * e, base_y(w), bisel=.6)
    m.parte(mat('lava', '#3a2a22', cluz='#ffa02a', brillo=1.2, esc=.8), hueso='spine_03', malla='cuerpo').cil(o - v3(0, 0, .010) * e, o + v3(0, 0, .010) * e, .215 * e, None, .004)
    capa(m, a, mat('tela', '#1e3a6a'), bo, 1.6, 56, .28, malla='cuerpo', sep=.05)
    arma_en(m, 'baston', 2, esc=1.1)
    return _m(m, 'mago')


def zahir():
    m, a = humano('zahir', sexo=1, musculo=.5, peso=.25, talla=1.90, esc={'hand': 1.15})
    e = a.e
    te, t2, bo = mat('tela', '#1e1416'), mat('tela', '#b8401a'), mat('oro', '#d8983a')
    fu = luz('#ff9a2a', 1.)
    lla = mat('lava', '#d84e12', emite=.6, cluz='#ffc04a', esc=.45, sombra='#7a1a06')
    piel(m, a, mat('piel', '#5e4034', sombra='#2a1812'), malla='cuerpo')
    tunica(m, a, te, bo, 1.88, .19, 1.85, .09, malla='cuerpo')
    faldon(m, a, t2, bo, .09, .70, emblema='sol', malla='cuerpo', off=.05)
    faldon(m, a, te, bo, .05, .78, atras=False, malla='cuerpo', off=.062)
    esclavina(m, a, t2, bo, 'cuerpo', .25)
    esclavina(m, a, te, bo, 'cuerpo', .16)
    cinturon(m, a, mat('cuero', '#2a1612'), bo, .06, forma='sol', gema=fu, malla='cuerpo', off=.032)
    collar_alto(m, a, t2, bo, .20, 7, 'cuerpo', 1.75)
    c = a.cc
    q = m.parte(bo, hueso='head', malla='cuerpo', k=.008 * e)  # máscara con la boca abierta en llamas
    q.cuerpo(.014 * e, 'cabeza').plano(c, (0, 0, -1), op='&')
    for s in (-1, 1):
        q.elipse(c + v3(.034 * s, .014, .12) * e, v3(.024, .013, .05) * e, rot(z=-22 * s), op='-', k=.002, mat=mat('liso', '#140806'))
        q.tubo(c + v3(.012 * s, .034, .112) * e, c + v3(.045 * s, .058, .11) * e, c + v3(.085 * s, .075, .07) * e, .011 * e, .003 * e)
    q.elipse(c + v3(0, -.068, .115) * e, v3(.032, .036, .05) * e, op='-', k=.003, mat=mat('lava', '#ff8a24', emite=.8, cluz='#ffc04a'))
    q.elipse(c + v3(0, -.068, .115) * e, v3(.042, .046, .06) * e, op='p', modo=2, off=.004 * e, rel=.004 * e)
    m.parte(fu, hueso='head', malla='cuerpo', sim=True).elipse(c + v3(.034, .014, .096) * e, v3(.018, .009, .008) * e)
    llamas(m, lla, c + v3(0, .075, -.01) * e, .085 * e, .34 * e, 13, 'head')
    antorcha_hombro(m, a, bo, lla, .085, .060, .24)
    # sol negro
    o = a.pecho + v3(0, .40, -.22) * e
    d = m.parte(bo, hueso='spine_03', malla='cuerpo', k=.003)
    d.toro(o, .26 * e, .017 * e, R=rot(x=90)).toro(o, .20 * e, .008 * e, R=rot(x=90))
    for i in range(20):
        g = i * np.pi / 10
        w = v3(np.sin(g), np.cos(g), 0)
        l = [.17, .075, .11, .075][i % 4] * e
        d.tubo(o + w * .265 * e, o + w * (.265 * e + l * .5) + v3(np.cos(g), -np.sin(g), 0) * .022 * e, o + w * (.265 * e + l), .016 * e, .001)
    m.parte(mat('liso', '#080506', rug=.15), hueso='spine_03', malla='cuerpo').cil(o - v3(0, 0, .012) * e, o + v3(0, 0, .006) * e, .195 * e, None, .004)
    m.parte(fu, hueso='spine_03', malla='cuerpo').toro(o, .225 * e, .009 * e, R=rot(x=90))
    guantes(m, a, mat('piel', '#3a1c14'), malla='cuerpo', garras=bo)
    zapato(m, a, mat('cuero', '#1e1210'), bo, malla='cuerpo', punta=.05)
    arma_en(m, 'baston', 6)
    return _m(m, 'mago', brillo='#ff8a24')


# ───────────────────────── Pantanos ─────────────────────────
def comadre():
    m, a = humano('comadre', sexo=0, edad={'old': 1., 'young': 0.}, musculo=.3, peso=.45, talla=1.62, esc={'hand': 1.45, 'lowerarm': (1.15, .9), 'head': 1.15, 'neck_01': (1.1, .9)},
                  det={'nose/nose-hump-incr': 1., 'nose/nose-point-down': 1., 'nose/nose-scale-vert-incr': 1., 'chin/chin-prominent-incr': 1., 'cheek/l-cheek-volume-decr': 1., 'cheek/r-cheek-volume-decr': 1.})
    e, al = a.e, np.random.default_rng(5)
    te, t2, hu = mat('tela', '#4a3a4e'), mat('lino', '#8a7a62'), mat('hueso')
    ro = mat('soga', '#b8303a')
    piel(m, a, mat('piel', '#a8a888', sombra='#54543c', rel=2.4, sucio=.6), malla='cuerpo')
    ojos_luz(m, a, '#e8ff7a', 1.2)
    tunica(m, a, te, t2, 1.86, .20, 1.8, .08, rag=.22, malla='cuerpo')
    delantal(m, a, t2, te, 'cuerpo', .58, .19)
    esclavina(m, a, mat('lino', '#6a5a5e'), None, 'cuerpo', .24, .3)
    capucha(m, a, mat('lino', '#7a6a6e'), t2, 'cuerpo', punta=.15, honda=.85)
    pelo(m, a, mat('pelo', '#c8c4b8'), 'largo', 'cuerpo')
    franja(m, a, ro, (0, a.pelvis[1] + .09 * e, 0), (.05, 1, 0), .035 * e, .034, malla='cuerpo')
    for i in range(5):  # carretes al cinto
        f = np.radians(-60 + 30 * i)
        y = a.pelvis[1] + .02 * e
        cz, rx, rz = a.torso(y)
        o = v3(np.sin(f) * (rx + .055 * e), y, cz + np.cos(f) * (rz + .055 * e))
        w = m.parte(mat('madera'), hueso='pelvis', malla='cuerpo')
        w.cil(o - v3(0, .036, 0) * e, o - v3(0, .026, 0) * e, .026 * e, None, .002).cil(o + v3(0, .026, 0) * e, o + v3(0, .036, 0) * e, .026 * e, None, .002)
        m.parte(mat('soga', ['#b8303a', '#d8c8a0', '#3a7a6a', '#7a4a9a', '#c88a2a'][i], esc=.4), hueso='pelvis', malla='cuerpo').cil(o - v3(0, .026, 0) * e, o + v3(0, .026, 0) * e, .021 * e, None, .004)
    for i in range(9):  # agujas clavadas en el manto
        f = al.random() * 5
        o = a.hombro * [(-1) ** i, 1, 1] + v3((al.random() - .6) * .08 * (-1) ** i, .035, (al.random() - .5) * .10) * e
        d = v3((al.random() - .5), 1.1, (al.random() - .5)) * .13 * e
        m.parte(mat('acero', '#c8ccd4'), hueso='spine_03', malla='cuerpo').caps(o, o + d, .0045 * e, .003 * e).toro(o + d, .008 * e, .003 * e, (0, 0, 1))
    y = m.parte(ro, hueso='hand_l', malla='cuerpo', k=.002)  # hilo entre los dedos
    q = a.muneca + v3(.10, 0, 0) * e
    for i in range(4):
        y.toro(q + v3(.02 * i, 0, 0) * e, (.050 - .004 * i) * e, .0045 * e, (1, .15 * i, 0))
    y.tubo(q + v3(.02, -.04, .02) * e, q + v3(.0, -.22, .06) * e, q + v3(-.05, -.40, .02) * e, .005 * e, .004 * e)
    # tijeras enormes
    w = a.muneca * [-1, 1, 1] + v3(-.085, 0, 0) * e
    t = m.parte(mat('hierro', '#8a8a90'), hueso='hand_r', malla='cuerpo', k=.002)
    P = w + v3(0, 0, .30) * e
    for s in (-1, 1):
        d = v3(0, .16 * s, 1)
        d = d / np.linalg.norm(d)
        t.prisma(poli((-.030, 0), (.022, 0), (.012, .30), (-.004, .44)) * [s * e, e], P, .0065 * e, base_y(d, (1, 0, 0)), bisel=.7)
        b = P - d * .20 * e * [1, 1, 1]
        t.caps(P, P + v3(0, -.055 * s, -.20) * e, .012 * e, .012 * e).toro(P + v3(0, -.095 * s, -.245) * e, .045 * e, .011 * e, (1, 0, 0), fz=1.25)
    t.cil(P - v3(.016, 0, 0) * e, P + v3(.016, 0, 0) * e, .017 * e, None, .003, mat=mat('oro'))
    garras(m, a, mat('hueso', '#4a4030'), 1.0)
    zapato(m, a, mat('cuero', '#2e2420'), hu, malla='cuerpo', punta=.05)
    return _m(m, 'mago')


# ───────────────────────── Reino Congelado ─────────────────────────
def isolde():
    m, a = humano('isolde', sexo=0, musculo=.5, peso=.28, talla=1.88)
    e = a.e
    te, t2, pl = mat('tela', '#2c4f86'), mat('tela', '#cfe2f0', sombra='#7a9ab8'), mat('acero', '#dce9f4')
    hi = mat('hielo', '#9adcfa', esc=.4)
    br = luz('#a8f0ff', 1.)
    p = piel(m, a, mat('piel', '#c4d8e6', sombra='#7090b0', luz='#eef6fc'), malla='cuerpo')
    ojos_luz(m, a, '#b0f4ff', 1.05)
    labios(m, p, a, '#5878a8')
    tunica(m, a, te, pl, 1.95, .30, 1.92, .11, malla='cuerpo', n=12)
    faldon(m, a, t2, pl, .11, .80, emblema='rombo', malla='cuerpo', off=.06)
    coraza(m, a, pl, mat('oro', '#b8c8d8'), 'pectoral', 'rombo', br, malla='cuerpo', lamas=0, off=.018)
    cinturon(m, a, pl, pl, .045, gema=br, malla='cuerpo', off=.026)
    esclavina(m, a, mat('pelambre', '#eef4fa', esc=.5), None, 'cuerpo', .15, .25)
    collar_alto(m, a, hi, pl, .24, 9, 'cuerpo', 1.85)
    pelo(m, a, mat('pelo', '#f2f7fc', sombra='#a8c0d8'), 'largo', 'cuerpo')
    # corona alta de hielo
    k = m.parte(hi, hueso='head', malla='cuerpo', s=.01)
    y = a.c.ojos['l'][0][1] + .05 * e
    for i in range(9):
        f = np.radians(-96 + 24 * i)
        l = [.09, .13, .17, .23, .31, .23, .17, .13, .09][i] * e
        o = v3(np.sin(f) * (a.cr[0] + .012 * e), y, a.cc[2] + np.cos(f) * (a.cr[2] + .008 * e))
        d = v3(np.sin(f) * .30, 1, np.cos(f) * .18 - .05)
        k.prisma(poli((.017 * e, 0), (.020 * e, l * .55), (0, l), esp=True), o, .013 * e, base_y(d, (np.sin(f), 0, np.cos(f))), bisel=1.)
    diadema(m, a, pl, br, 'cuerpo', 0, .014)
    for s, h, n in ((.24, 'hombro_l', 6),):
        cristales(m, hi, a.hombro + v3(.035, .055, -.01) * e, s * e, n, 'cuerpo', h, (.75, 1, -.1), sim=True)
    cristales(m, hi, a.codo + v3(.13, .04, 0) * e, .13 * e, 4, 'cuerpo', 'lowerarm_l', (.5, 1, 0), sim=True)
    # orla de carámbanos en el bajo
    y1 = a.pierna(1.95)[0][1]
    cz, rx, rz = a.torso(a.pelvis[1] + .055 * e)
    for i in range(16):
        f = i * .3927
        o = v3(np.sin(f) * (rx + .29 * e), y1 + .03 * e, cz + np.cos(f) * (rz + .32 * e))
        m.parte(hi, piel='falda', malla='cuerpo').tubo(o - v3(0, .03, 0) * e, o + v3(np.sin(f) * .03, .05, np.cos(f) * .03) * e, o + v3(np.sin(f) * .045, .16 + .06 * (i % 3), np.cos(f) * .045) * e, .020 * e, .001)
    halo(m, a, hi, .26, 'cuerpo', 12, z=-.17, y=.06, gr=.009)
    capa(m, a, t2, pl, 1.99, 66, .05, malla='cuerpo', sep=.07)
    garras(m, a, hi, .8, r=.007)
    arma_en(m, 'varita', 4)
    return _m(m, 'mago', vuela=.12)


def urgamok():
    m, a = humano('urgamok', sexo=1, musculo=1, peso=.95, talla=1.80, esc={'upperarm': (1.25, 1.2), 'lowerarm': (1.38, 1.3), 'hand': 1.8, 'thigh': (.72, 1.15), 'calf': (.70, 1.15), 'clavicle': 1.4, 'neck_01': (.45, 1.35), 'foot': 1.5})
    monstruos.yeti(m, a, True)
    e = a.e
    pe, hi, hu = mat('pelambre', '#e4eaf0', esc=.7, sombra='#8a9cb0'), mat('hielo', '#8ccdf0', esc=.4), mat('hueso', '#b8ac90')
    c = a.cc + v3(0, .0, .03) * e
    # barba y cejas de anciano
    mechones(m, a, pe, [(c + v3(0, -.085, .07) * e, v3(.080, .035, .06) * e)], 44, .30 * e, 'cuerpo', 'head', abajo=(0, -1, .25), r=.10)
    mechones(m, a, pe, [(c + v3(.045, .055, .115) * e, v3(.040, .012, .015) * e)], 10, .10 * e, 'cuerpo', 'head', True, abajo=(.8, -.5, .3), r=.13)
    cristales(m, hi, a.pecho + v3(0, .20, -.17) * e, .30 * e, 8, 'cuerpo', 'spine_03', (0, 1, -.7))
    cristales(m, hi, a.hombro + v3(.05, .12, -.04) * e, .24 * e, 5, 'cuerpo', 'hombro_l', (.5, 1, -.2), sim=True)
    # collar de botas izquierdas
    so = m.parte(mat('soga'), hueso='spine_03', malla='cuerpo', k=.003)
    P = [a.hombro * [-.75, 1, 0] + v3(0, .06, .10) * e, a.pecho + v3(-.14, -.02, .235) * e, a.pecho + v3(0, -.08, .255) * e, a.pecho + v3(.14, -.02, .235) * e, a.hombro * [.75, 1, 0] + v3(0, .06, .10) * e]
    Q = curva(P, 6)
    for i in range(len(Q) - 1):
        so.caps(Q[i], Q[i + 1], .011 * e, .011 * e)
    for i in range(6):
        q = Q[3 + int(i * (len(Q) - 7) / 5)]
        t = m.parte(mat('cuero', ['#6a4428', '#3a2c26', '#7a2e22', '#4a4a52', '#5a5a2e', '#8a6a3a'][i]), hueso='spine_03', malla='cuerpo', k=.010 * e)
        o = q + v3(0, -.035, .015) * e
        R = rot(y=[-25, 10, -8, 20, -14, 30][i], z=[8, -6, 10, -9, 5, -12][i])
        t.cil(o, o + R @ v3(0, -.105, 0) * e, .032 * e, .026 * e, .006 * e).elipse(o + R @ v3(0, -.112, .034) * e, v3(.027, .022, .052) * e, R).cil(o + v3(0, .02, 0), o - R @ v3(0, .03, 0) * e, .024 * e, None, op='-', mat=mat('liso', '#1a1210'))
        t.plano(o + R @ v3(0, -.128, 0) * e, R @ v3(0, 1, 0), op='p', modo=2, off=.007 * e, mat=mat('madera', '#2a1c14'))
    # lanzas rotas clavadas en el lomo
    for x, z, g in ((.10, -.20, 24), (-.13, -.17, -30)):
        o = a.pecho + v3(x, .12, z) * e
        d = v3(x * 2.4, .8, -1.) * .34 * e
        m.parte(mat('madera'), hueso='spine_03', malla='cuerpo').caps(o, o + d, .014 * e, .012 * e)
        m.parte(mat('tela', '#7a2a2a'), hueso='spine_03', malla='cuerpo').prisma(poli((.0, 0), (.09, -.02), (.06, -.05), (.08, -.10), (0, -.08)) * e, o + d * .9, .006 * e, rot(y=g))
    k = m.parte(hu, hueso='pelvis', malla='cuerpo', k=.004)
    for i in range(7):
        f = np.radians(-60 + 20 * i)
        y = a.pelvis[1] + .02 * e
        cz, rx, rz = a.torso(y)
        o = v3(np.sin(f) * (rx + .055 * e), y, cz + np.cos(f) * (rz + .055 * e))
        k.tubo(o, o + v3(0, -.05, .02) * e, o + v3(0, -.11, .0) * e, .018 * e, .002)
    return _m(m, 'titan', 1.72)


def skoll():
    m, a = humano('skoll', sexo=1, edad={'old': .7, 'young': .3}, musculo=.95, peso=.35, talla=2.05, esc={'hand': 1.2, 'upperarm': (1.02, 1.08)})
    e = a.e
    monstruos.draugr(m, a)
    hi, bo = mat('acero', '#6e7a86', sucio=.8), mat('oro', '#a08a52', sucio=.8)
    az = luz('#7af0ff', 1.)
    pe = mat('pelambre', '#8a8f98', esc=.6, luz='#c8d0d8')
    # el hueco del corazón
    y = a.pecho[1] + .07 * e
    o = v3(.045 * e, y, a.frente(y, .045 * e))
    for p in list(m.partes):
        if p.piel == 'cuerpo' and m.mats[p.mat].tipo in ('piel', 'cuero', 'lino', 'tela'):
            p.elipse(o + v3(0, 0, .01) * e, v3(.050, .056, .06) * e, op='-', k=.006, mat=mat('hielo', '#4aa8d8', emite=.35, cluz='#8af0ff'))
    cristales(m, mat('hielo', '#8ce0ff', emite=.4, cluz='#c0f8ff'), o - v3(0, 0, .035) * e, .075 * e, 6, 'cuerpo', 'spine_03', (0, .1, 1), ab=.9)
    # cabeza de lobo sobre el hombro izquierdo y manto
    q = a.hombro + v3(.015, .085, .035) * e
    cabeza_lobo(m, q, .145 * e, pe, '#5a5a5a', rot(y=28, x=18), 'hombro_l', malla='cuerpo')
    capa(m, a, pe, None, 1.75, 66, .28, malla='cuerpo', sep=.06)
    esclavina(m, a, pe, None, 'cuerpo', .22, .35)
    # corona de hierro sobre el yelmo
    k = m.parte(bo, hueso='head', malla='cuerpo', k=.003)
    c = a.cc + v3(0, .065, -.005) * e
    k.cil(c, c + v3(0, .028, 0) * e, .118 * e, .122 * e, .003).cil(c - v3(0, .1, 0) * e, c + v3(0, .1, 0) * e, .108 * e, op='-')
    for i in range(9):
        f = i * .698
        k.prisma(poli((.014, 0), (0, .075 if i % 2 == 0 else .05), esp=True) * e, c + v3(.119 * np.sin(f), .02, .119 * np.cos(f)) * e, .006 * e, rot(y=np.degrees(f), x=10), bisel=.5)
    grebas(m, a, hi, bo, 'cuerpo')
    faldon(m, a, mat('tela', '#2a4a6a'), bo, .10, .55, rag=.25, emblema='rombo', malla='cuerpo', off=.045)
    cristales(m, mat('hielo', '#8cd0f2', esc=.4), a.hombro * [-1, 1, 1] + v3(-.04, .10, 0) * e, .22 * e, 6, 'cuerpo', 'hombro_r', (-.5, 1, 0))
    m.meta['armas'] = []
    arma_en(m, 'gran_hacha', 4, esc=1.1)
    return _m(m, 'dosmanos')


def golem_invierno():
    m, a = sin_cuerpo('golem_invierno', sexo=1, musculo=1, peso=.6, talla=1.78, esc={'upperarm': (1.22, 1), 'lowerarm': (1.40, 1), 'hand': 1.5, 'thigh': (.74, 1), 'calf': (.70, 1), 'clavicle': 1.5, 'neck_01': (.4, 1)})
    e = a.e
    ro, hi = mat('roca', '#5a6a7e', esc=.4, sombra='#27303e', luz='#9ab0c6'), mat('hielo', '#6ab8e8', esc=.4, sombra='#1e5a94')
    h2 = mat('hielo', '#9ae0ff', emite=.18, cluz='#c0f4ff', esc=.4)
    nu_ = luz('#a8f4ff', 1.)
    ni = mat('pelambre', '#eef4fa', esc=1.2, sombra='#a8bcd0', rel=.6)
    golem(m, a, ro, hi, nu_, 'roca', 1.25, puno=1.45)
    # coraza de hielo sobre el pecho y corazón
    c = a.pecho + v3(0, .10, .19) * e
    m.parte(nu_, hueso='spine_03').elipse(c, v3(.070, .080, .045) * e)
    k = m.parte(hi, hueso='spine_03', s=.02, k=.004)
    for i in range(8):
        f = i * .785 + .2
        d = v3(np.cos(f), np.sin(f), .15)
        k.prisma(poli((.040, -.02), (.052, .06), (0, .17), (-.052, .06), (-.040, -.02)) * e, c + d * .075 * e, .030 * e, base_y(d, (0, 0, 1)), bisel=1.)
    cristales(m, h2, a.hombro + v3(.06, .16, -.02) * e, .44 * e, 8, 'cuerpo', 'hombro_l', (.55, 1, -.1), sim=True)
    cristales(m, hi, a.pecho + v3(0, .24, -.17) * e, .52 * e, 11, 'cuerpo', 'spine_03', (0, 1, -.6), ab=.8)
    cristales(m, h2, a.codo + v3(.18, .12, 0) * e, .26 * e, 5, 'cuerpo', 'lowerarm_l', (-.2, 1, 0), sim=True)
    cristales(m, hi, a.rodilla + v3(0, .0, .09) * e, .15 * e, 4, 'cuerpo', 'calf_l', (0, .7, 1), sim=True)
    # nieve posada
    n = m.parte(ni, k=.05 * e, s=.06)
    for x, y, z, r in ((.0, .28, -.03, .16), (.14, .27, .03, .13), (-.14, .27, .03, .13)):
        n.elipse(a.pecho + v3(x, y, z) * e, v3(r, .055, r * .9) * e, hueso='spine_03')
    ns = m.parte(ni, k=.04 * e, s=.05, sim=True)
    ns.elipse(a.hombro + v3(.03, .19, 0) * e, v3(.15, .050, .15) * e, hueso='hombro_l').elipse(a.codo + v3(.26, .145, 0) * e, v3(.12, .035, .11) * e, hueso='lowerarm_l')
    # rostro: ceño y barba de carámbanos
    o = a.cc + v3(0, -.01, .02) * e
    b = m.parte(h2, hueso='head', k=.004, s=.02)
    for i in range(9):
        x = (i - 4) * .026
        b.tubo(o + v3(x, -.095, .13 - abs(x) * .4) * e, o + v3(x * 1.05, -.16, .15 - abs(x) * .4) * e, o + v3(x * .9, -.24 - .07 * (1 - abs(i - 4) / 4), .12 - abs(x) * .3) * e, .022 * e, .001)
    for s in (-1, 1):
        b.prisma(poli((-.03, 0), (.03, 0), (.012, .20), (-.004, .28)) * [s * e, e], o + v3(.10 * s, .05, -.01) * e, .022 * e, rot(z=-22 * s), bisel=1.)
    cristales(m, h2, o + v3(0, .115, -.02) * e, .20 * e, 6, 'cuerpo', 'head', (0, 1, -.2))
    # carámbanos bajo los brazos
    g = m.parte(hi, k=.004, sim=True, s=.03)
    al = np.random.default_rng(4)
    for i in range(7):
        t = .1 + .12 * i
        q = a.codo + (a.muneca - a.codo) * t - v3(0, .115, 0) * e
        g.tubo(q + v3(0, .03, 0) * e, q - v3(0, .05, 0) * e, q - v3(0, .10 + .12 * al.random(), 0) * e, .024 * e, .001, hueso='lowerarm_l')
    return _m(m, 'titan', 1.8, brillo='#a8f4ff')


# ───────────────────────── Ciudad de los Muertos ─────────────────────────
def osario():
    m, a = sin_cuerpo('osario', sexo=1, musculo=1, peso=.7, talla=1.78, esc={'upperarm': (1.25, 1), 'lowerarm': (1.42, 1), 'hand': 1.7, 'thigh': (.74, 1), 'calf': (.72, 1), 'clavicle': 1.45, 'neck_01': (.8, 1)})
    e, al = a.e, np.random.default_rng(8)
    hu, h2 = mat('hueso', '#c8bb98', sucio=.9), mat('hueso', '#9a8c6e', sucio=1)
    ve = luz('#7affb8', 1.)
    n = m.parte(mat('hueso', '#4e4636', sucio=1, sombra='#1e1a14'), k=.05 * e, s=.05)
    n.elipse(a.pecho + v3(0, .10, 0) * e, v3(.23, .20, .16) * e, hueso='spine_03').caps(a.pecho, a.pelvis, .12 * e, .12 * e, hueso='spine_01').caps(a.pecho + v3(0, .15, 0) * e, a.cc - v3(0, .05, 0) * e, .10 * e, .07 * e, hueso='neck_01')
    s = m.parte(mat('hueso', '#4e4636', sucio=1, sombra='#1e1a14'), k=.03 * e, s=.04, sim=True)
    cadena(s, [a.hombro, a.codo, a.muneca], [.080 * e, .050 * e, .050 * e], ['upperarm_l', 'lowerarm_l'])
    cadena(s, [a.cadera, a.rodilla, a.tobillo], [.09 * e, .055 * e, .05 * e], ['thigh_l', 'calf_l'])
    # haces de huesos largos
    b = m.parte(hu, k=.004 * e, s=.02, sim=True)

    def haz(A, B, r, n_, h, g):
        d = (B - A) / np.linalg.norm(B - A)
        R = base_y(d)
        for i in range(n_):
            f, f2 = i * 6.283 / n_ + .3, i * 6.283 / n_ + .9
            p, q = A + R @ v3(np.cos(f), 0, np.sin(f)) * r * e, B + R @ v3(np.cos(f2), 0, np.sin(f2)) * r * .85 * e
            b.caps(p, q, g * .55 * e, g * .5 * e, hueso=h).elipse(p, g * e, hueso=h).elipse(q, g * .95 * e, hueso=h)
    haz(a.hombro + v3(.03, 0, 0) * e, a.codo, .085, 6, 'upperarm_l', .036)
    haz(a.codo, a.muneca, .085, 7, 'lowerarm_l', .034)
    haz(a.cadera, a.rodilla, .090, 6, 'thigh_l', .038)
    haz(a.rodilla, a.tobillo, .080, 6, 'calf_l', .036)
    for i in range(4):  # garras de fémur
        o = a.muneca + v3(.05, 0, (i - 1.5) * .062) * e
        k = o + v3(.15, .04, (i - 1.5) * .03) * e
        t = o + v3(.30, -.06, (i - 1.5) * .035) * e
        H = 'middle_01_l' if i else 'thumb_01_l'
        b.caps(o, k, .024 * e, .020 * e, hueso='hand_l').elipse(k, .034 * e, hueso=H).tubo(k, (k + t) / 2 + v3(0, .02, 0) * e, t, .024 * e, .002, hueso=H)
    f = v3(a.tobillo[0], .035 * e, a.tobillo[2])
    for i in range(4):
        x = (i - 1.5) * .045
        b.caps(f + v3(x * .6, .02, -.05) * e, f + v3(x * 1.5, .0, .20) * e, .024 * e, .016 * e, hueso='foot_l').tubo(f + v3(x * 1.5, .0, .20) * e, f + v3(x * 1.7, .02, .26) * e, f + v3(x * 1.8, -.03, .30) * e, .018 * e, .002, hueso='foot_l')
    # costillar gigante
    c = m.parte(hu, k=.006 * e, s=.02, sim=True, hueso='spine_03')
    for i in range(6):
        y = a.pecho[1] + (.25 - .085 * i) * e
        w = [.24, .29, .30, .27, .22, .16][i]
        c.tubo((.02 * e, y + .03 * e, -.17 * e), (w * 1.75 * e, y + .03 * e, -.02 * e), (.055 * e, y - .06 * e, (.235 - .012 * i) * e), .024 * e, .014 * e, hueso='spine_03' if i < 4 else 'spine_01')
    # calaveras amontonadas
    pos = [(a.pecho + v3(x, y, z) * e, t, 'spine_03', rx, ry) for x, y, z, t, rx, ry in (
        (.0, .10, .155, .085, 6, 0), (.115, .15, .13, .070, 0, 24), (-.115, .15, .13, .070, 0, -24), (.075, .0, .15, .066, 12, 12), (-.080, -.005, .15, .068, 10, -14), (.17, .06, .08, .062, 0, 50), (-.17, .06, .08, .062, 0, -50),
        (.0, .24, .12, .066, -14, 0), (.12, .26, .02, .072, -24, 40), (-.12, .26, .02, .072, -24, -40), (.09, .22, -.15, .075, -10, 160), (-.09, .20, -.16, .075, -10, 200), (.0, .06, -.19, .080, 0, 180), (.15, .04, -.13, .066, 0, 130), (-.15, .04, -.13, .066, 0, 230))]
    pos += [(a.pelvis + v3(x, y, z) * e, t, 'pelvis', rx, ry) for x, y, z, t, rx, ry in ((.0, .03, .13, .072, 8, 0), (.12, .02, .09, .062, 4, 40), (-.12, .02, .09, .062, 4, -40), (.10, .02, -.12, .062, 0, 150), (-.10, .02, -.12, .062, 0, 210))]
    for i, (o, t, h, rx, ry) in enumerate(pos):
        calavera(m, o, t * e, hu if i % 3 else h2, 'cuerpo', h, rot(x=rx, y=ry, z=(al.random() - .5) * 40), ojos_=ve if i % 2 == 0 else None, mandibula=i % 3 == 0)
    for o, t, h, rx, ry in ((a.hombro + v3(.04, .10, .06) * e, .095, 'hombro_l', -10, 30), (a.hombro + v3(.10, .02, .05) * e, .080, 'hombro_l', 0, 60), (a.hombro + v3(.03, .10, -.08) * e, .085, 'hombro_l', -10, 150), (a.hombro + v3(-.05, .15, .0) * e, .080, 'hombro_l', -40, 10),
                            (a.codo + v3(0, .02, .075) * e, .068, 'lowerarm_l', 0, 10), (a.rodilla + v3(0, 0, .085) * e, .072, 'calf_l', 0, 4)):
        calavera(m, o, t * e, hu, 'cuerpo', h, rot(x=rx, y=ry), sim=True, ojos_=ve if t > .09 else None, mandibula=False)
    # cabeza: la mayor de las calaveras, coronada de costillas
    o = a.cc + v3(0, .01, .05) * e
    calavera(m, o, .185 * e, hu, 'cuerpo', 'head', ojos_=ve)
    k = m.parte(h2, hueso='head', k=.004 * e, s=.02)
    for i in range(9):
        g = np.radians(-100 + 25 * i)
        d = v3(np.sin(g), 0, np.cos(g) * .8 - .1)
        q = o + v3(0, .11, -.02) * e + d * .125 * e
        k.tubo(q, q + d * .10 * e + v3(0, .10, 0) * e, q + d * .05 * e + v3(0, .26 - .02 * abs(i - 4), 0) * e, .020 * e, .002)
    llamas(m, mat('espectro', '#3ad890', emite=.6, cluz='#9affd0'), a.pecho + v3(0, .02, 0) * e, .10 * e, .24 * e, 8, 'spine_03')
    return _m(m, 'titan', 1.75, brillo='#7affb8')


def malachar():
    m, a = humano('malachar', sexo=1, edad={'old': 1., 'young': 0.}, musculo=.4, peso=.15, talla=1.95, esc={'hand': 1.25, 'neck_01': (1.15, .9)})
    e = a.e
    te, t2, bo, hu = mat('tela', '#4a2358'), mat('lino', '#d8cfb8', sombra='#7a6e56'), mat('oro', '#c8a040', sucio=.6), mat('hueso', '#d0c4a2')
    ve = luz('#8affb0', 1.)
    piel(m, a, mat('piel', '#9a9a88', sombra='#4a4a3c', rel=2.4), malla='cuerpo')
    tunica(m, a, t2, bo, 1.92, .20, 1.88, .10, rag=.05, malla='cuerpo')
    faldon(m, a, te, bo, .10, .72, emblema='cruz', malla='cuerpo', off=.05)
    esclavina(m, a, te, bo, 'cuerpo', .30)
    esclavina(m, a, te, bo, 'cuerpo', .19)
    for s in (-1, 1):  # estola
        p = m.parte(bo, piel='falda', malla='cuerpo')
        o = v3(.075 * s * e, a.pelvis[1] + .06 * e, a.frente(a.pelvis[1]) + .080 * e)
        p.prisma(poli((.026, .02), (.032, -.46), (0, -.50), esp=True) * e, o, .006 * e, rot(x=-8), bisel=.4)
        p.prisma(EMBLEMAS['cruz'](.030 * e), o + v3(0, -.40, .066) * e, .010 * e, rot(x=-8), mat=te, op='p', off=.006)
    cinturon(m, a, bo, bo, .05, forma='cruz', gema=ve, malla='cuerpo', off=.034)
    collar_alto(m, a, te, bo, .20, 5, 'cuerpo', 1.7)
    calavera(m, a.cc + v3(0, .0, .012) * e, .118 * e, hu, 'cuerpo', 'head', ojos_=ve)
    # mitra
    q = m.parte(t2, hueso='head', malla='cuerpo', k=.006 * e)
    c = a.cc + v3(0, .065, -.010) * e
    q.cil(c, c + v3(0, .12, 0) * e, .112 * e, .124 * e, .006 * e, fz=1.05)
    for z in (1, -1):
        q.prisma(poli((.122, .08), (.120, .16), (.06, .27), (0, .36), esp=True) * e, c + v3(0, 0, .050 * z) * e, .014 * e, rot(x=9 * z), bisel=.5, curva=.16 * e * z)
    q.plano(c + v3(0, .022, 0) * e, (0, 1, 0), op='p', modo=2, off=.022 * e, mat=bo, rel=.004 * e)
    q.plano(c, (1, 0, 0), op='p', modo=2, off=.016 * e, mat=bo, rel=.004 * e)
    m.parte(ve, hueso='head', malla='cuerpo').prisma(EMBLEMAS['cruz'](.050 * e), c + v3(0, .19, .108) * e, .010 * e, rot(x=9), bisel=.5)
    for s in (-1, 1):
        q.prisma(poli((.018, 0), (.024, -.34), esp=True) * e, c + v3(.05 * s, .02, -.125) * e, .005 * e, rot(x=6), mat=te)
    halo(m, a, bo, .24, 'cuerpo', 16, z=-.17, y=.06, gr=.007)
    # incensario
    w = v3(-(a.torso(a.pelvis[1])[1] + .05 * e), a.pelvis[1] + .04 * e, .04 * e)
    cadena_(m, [w, w - v3(.01, .13, 0) * e, w - v3(.015, .24, -.01) * e], bo, 'pelvis', .013 * e, .004 * e)
    i = m.parte(bo, hueso='pelvis', malla='cuerpo', k=.003)
    o = w - v3(.015, .30, -.01) * e
    i.elipse(o, v3(.044, .036, .044) * e).elipse(o, v3(.036, .028, .036) * e, op='-').cil(o + v3(0, .02, 0) * e, o + v3(0, .065, 0) * e, .036 * e, .008 * e, .003).cil(o - v3(0, .045, 0) * e, o - v3(0, .03, 0) * e, .026 * e, None, .003)
    m.parte(ve, hueso='pelvis', malla='cuerpo').elipse(o, v3(.037, .015, .037) * e)
    capa(m, a, te, bo, 1.98, 64, .08, malla='cuerpo', sep=.06)
    zapato(m, a, te, bo, malla='cuerpo')
    arma_en(m, 'baston', 5, esc=1.12)
    return _m(m, 'mago')


def viuda():
    m, a = humano('viuda', sexo=0, musculo=.4, peso=.12, talla=1.92, esc={'hand': 1.2, 'neck_01': (1.25, .9)})
    e = a.e
    te, t2, pl = mat('tela', '#14121a', luz='#3e3a4c'), mat('tela', '#3a2a4a'), mat('acero', '#b8b4c4')
    vi = luz('#c8a0ff', 1.)
    p = piel(m, a, mat('piel', '#d8d0d8', sombra='#8a7c94', luz='#f8f4f8'), malla='cuerpo')
    ojos_luz(m, a, '#d8b0ff', 1.1)
    labios(m, p, a, '#5a1a3a')
    tunica(m, a, te, pl, 1.99, .34, 1.93, .05, rag=.10, malla='cuerpo', n=14)
    q = m.parte(t2, piel='falda', malla='cuerpo')  # sobrefalda con polisón
    y = a.pelvis[1] + .07 * e
    cz, rx, rz = a.torso(y)
    q.falda((0, y, cz - .03 * e), (rx + .022 * e, rz + .025 * e), (rx + .25 * e, rz + .32 * e), .48 * e, .007 * e, n=9, amp=.030 * e, arco=130, rag=.18, ex=.6, R=rot(y=180))
    cinturon(m, a, te, pl, .055, gema=vi, malla='cuerpo', off=.026)
    peto_cuero(m, a, te, pl, .016, 'cuerpo')
    collar_alto(m, a, te, pl, .20, 9, 'cuerpo', 1.7)
    hombreras(m, a, 'tela', te, pl, None, 1.0, 'cuerpo') if False else hojas(m, a, mat('pluma', '#1a1722', luz='#4a4258'), a.hombro + v3(.0, .035, 0) * e, v3(.10, .06, .095) * e, 22, 'cuerpo', 'hombro_l', .10, hacia=(.8, -.4, -.1))
    pelo(m, a, mat('pelo', '#1c1a24', luz='#5a5470'), 'mono', 'cuerpo')
    # velo
    v = m.parte(mat('tela', '#2a2636', sombra='#0c0a12'), hueso='head', malla='cuerpo', s=.04)
    v.falda(a.cc + v3(0, .125, -.02) * e, (.050 * e, .055 * e), (.24 * e, .20 * e), .62 * e, .006 * e, n=11, amp=.018 * e, arco=122, rag=.18, ex=.5, R=rot(y=180))
    diadema(m, a, pl, vi, 'cuerpo', 5, .010)
    # reloj de medianoche: doce anillos de boda
    o = a.pecho + v3(0, .34, -.23) * e
    d = m.parte(pl, hueso='spine_03', malla='cuerpo', k=.003)
    d.toro(o, .30 * e, .014 * e, R=rot(x=90)).toro(o, .225 * e, .006 * e, R=rot(x=90))
    for i in range(12):
        g = i * np.pi / 6
        w = v3(np.sin(g), np.cos(g), 0)
        c = o + w * .345 * e
        d.toro(c, .026 * e, .006 * e, R=rot(x=90), mat=mat('oro', '#d8b04a'))
        m.parte(vi, hueso='spine_03', malla='cuerpo').elipse(c + w * .033 * e, .010 * e)
        d.caps(o + w * .235 * e, o + w * .285 * e, .006 * e, .006 * e)
    k = m.parte(vi, hueso='spine_03', malla='cuerpo')
    k.prisma(poli((.012, -.03), (.014, .08), (0, .20), esp=True) * e, o + v3(0, 0, .010) * e, .006 * e, bisel=.6).prisma(poli((.014, -.03), (.016, .07), (0, .145), esp=True) * e, o + v3(0, 0, .014) * e, .006 * e, rot(z=4), bisel=.6)
    al = np.random.default_rng(3)
    for i in range(7):  # rosas negras
        g = np.radians(-70 + 140 * i / 6)
        c = v3(np.sin(g) * (rx + .035 * e), y + .0 * e, cz + np.cos(g) * (rz + .035 * e))
        r = m.parte(mat('tela', '#4a1428', luz='#a83a5a'), hueso='pelvis', malla='cuerpo', k=.002)
        for j in range(5):
            f = j * 1.257
            r.elipse(c + v3(np.cos(f) * .012, np.sin(f) * .012, .008) * e, v3(.014, .014, .009) * e, rot(z=np.degrees(f), x=20))
        r.elipse(c + v3(0, 0, .014) * e, .009 * e)
    garras(m, a, pl, 1.1, r=.007)
    return _m(m, 'espectro', vuela=.25)


def valdrak():
    m, a = sin_cuerpo('valdrak', sexo=1, musculo=.8, peso=.3, talla=2.0, esc={'hand': 1.3, 'clavicle': 1.2, 'neck_01': (1.05, 1.)})
    m.c = m.c0
    m.oculta_en_cuerpo = False
    e = a.e
    hu = mat('hueso', '#d0c4a0', sucio=.7)
    ac, bo, te = mat('acero', '#33383c', sombra='#0c0e10', luz='#7e8c8c'), mat('oro', '#b89440', sucio=.5), mat('tela', '#16302a', luz='#3f7a64')
    ve = luz('#7affa8', 1.)
    al_ = mat('espectro', '#2ec88a', emite=.6, cluz='#9affc8')
    esqueleto(m, a, hu, ojo=ve, k=1.15, cabeza=False)
    calavera(m, a.cc + v3(0, .008, .0) * e, .130 * e, hu, 'cuerpo', 'head', ojos_=ve)
    # corona real de puñales
    k = m.parte(bo, hueso='head', malla='cuerpo', k=.003)
    c = a.cc + v3(0, .070, -.005) * e
    k.cil(c, c + v3(0, .040, 0) * e, .116 * e, .126 * e, .003).cil(c - v3(0, .1, 0) * e, c + v3(0, .12, 0) * e, .106 * e, .112 * e, op='-')
    for i in range(10):
        f = i * .6283
        l = [.24, .11, .16, .11][i % 4] if i not in (0,) else .30
        k.prisma(poli((.020, 0), (.024, .03), (0, l), esp=True) * e, c + v3(.121 * np.sin(f), .025, .121 * np.cos(f)) * e, .008 * e, rot(y=np.degrees(f), x=8), bisel=.6)
        m.parte(ve, hueso='head', malla='cuerpo').elipse(c + v3(.127 * np.sin(f), .020, .127 * np.cos(f)) * e, .011 * e)
    hombreras(m, a, 'grande', ac, bo, 'calavera', 1.25, 'cuerpo', gema=ve)
    for z, x in ((.0, .06), (-.06, .02), (.06, .02)):
        m.parte(hu, hueso='hombro_l', malla='cuerpo', sim=True).tubo(a.hombro + v3(x, .12, z) * e, a.hombro + v3(x + .08, .24, z * 1.4) * e, a.hombro + v3(x + .03, .40, z * 1.8) * e, .026 * e, .002)
    gola(m, a, ac, bo, .06, malla='cuerpo')
    brazales(m, a, ac, bo, 'placas', 'cuerpo', 'aleta', ve)
    p = m.parte(ac, piel='cuerpo', malla='cuerpo', k=.004)  # peto partido que deja ver las llamas del costillar
    p.cuerpo(.022 * e, .014)
    y = a.pecho[1] + .10 * e
    p.prisma(poli((.03, .13), (.19, .13), (.20, .02), (.13, -.10), (.055, -.16), (.075, -.02)) * e, (0, y, 0), .6, op='&', sim=True)
    p.prisma(poli((.03, .13), (.19, .13), (.20, .02), (.13, -.10), (.055, -.16), (.075, -.02)) * e, (0, y, 0), .6, op='p', modo=2, off=.010 * e, mat=bo, rel=.004 * e, sim=True)
    llamas(m, al_, a.pecho + v3(0, -.02, .02) * e, .085 * e, .26 * e, 9, 'spine_03')
    cinturon(m, a, ac, bo, .07, malla='cuerpo', off=.010)
    calavera(m, (0, a.pelvis[1] + .065 * e, a.frente(a.pelvis[1] + .065 * e) + .025 * e), .060 * e, hu, 'cuerpo', 'pelvis', ojos_=ve)
    tunica(m, a, te, bo, 1.85, .22, 0, rag=.25, abierta=26, malla='cuerpo')
    m.partes[-2].plano((0, a.pelvis[1] + .07 * e, 0), (0, 1, 0), op='&')
    faldon(m, a, mat('tela', '#0f1f1c'), bo, .10, .70, emblema='cruz', rag=.2, malla='cuerpo', off=.05)
    escarcelas(m, a, ac, bo, .24, 'cuerpo')
    grebas(m, a, ac, bo, 'cuerpo')
    collar_alto(m, a, te, bo, .24, 7, 'cuerpo', 1.9)
    capa(m, a, te, bo, 1.98, 68, .22, malla='cuerpo', sep=.06)
    arma_en(m, 'mandoble', 5, esc=1.1)
    return _m(m, 'liche', brillo='#7affa8')


# ───────────────────────── Fortaleza del Dragón ─────────────────────────
def thuzgar():
    m, a = humano('thuzgar', sexo=1, musculo=1, peso=.85, talla=2.0, esc={'hand': 1.45, 'neck_01': (.95, 1.5), 'foot': 1.3, 'upperarm': (1.08, 1.2), 'lowerarm': (1.15, 1.25), 'clavicle': 1.25, 'thigh': (.88, 1.1), 'calf': (.88, 1.1)})
    e = a.e
    es, ve = mat('escama', '#6a3a24', rel=.9), mat('escama', '#c8965a', frec=.8, rel=.6)
    hu, hi, bo, cu = mat('hueso', '#4e3c30'), mat('hierro', '#575250'), mat('oro', '#b8803a'), mat('cuero', '#3e2818')
    fu = luz('#ff9a2a', 1.)
    p = m.parte(es, piel='cuerpo', malla='cuerpo', k=.01)
    p.cuerpo(.006 * e, .010).cuerpo(.004 * e, 'manos').plano((0, a.menton - .02 * e, 0), (0, 1, 0), op='&')
    p.elipse(a.pecho + v3(0, -.06, a.torso(a.pecho[1])[2] / e + .02) * e, v3(.13, .34, .12) * e, op='p', mat=ve, rel=.003)
    m.parte(es, k=.03 * e, hueso='neck_01', malla='cuerpo').caps(a.cuello - v3(0, .03, 0) * e, a.cc - v3(0, .02, .03) * e, .10 * e, .085 * e)
    cabeza_dragon(m, a.cc + v3(0, .02, .0) * e, .250 * e, es.de(frec=1.6), ve.de(frec=1.6), '#ffb02a', cuernos='carnero', cuerno=hu, brasa=luz('#ff8a24', .85), hocico=.85)
    cola(m, a, es, .9, .105, hu)
    garras(m, a, mat('hueso', '#2a201a'), .8, 1.1, r=.012)
    delantal(m, a, cu, bo, 'cuerpo', .62, .20)
    q = m.parte(cu, piel='cuerpo', malla='cuerpo')  # peto del delantal
    y = a.pecho[1]
    q.cuerpo(.018 * e, .012).prisma(poli((.10, .17), (.15, .02), (.17, -.26), esp=True) * e, (0, y, .3), .3, op='&').prisma(poli((.10, .17), (.15, .02), (.17, -.26), esp=True) * e, (0, y, .3), .3, op='p', modo=2, off=.008 * e, mat=bo, rel=.003 * e)
    m.parte(fu, hueso='spine_03', malla='cuerpo').prisma(EMBLEMAS['martillo'](.07 * e), (0, y + .04 * e, a.frente(y + .04 * e) + .026 * e), .009 * e, bisel=.4)
    cinturon(m, a, mat('cuero', '#2a1a10'), bo, .09, malla='cuerpo', forma='llama', bolsas=2, off=.028)
    brazales(m, a, hi, bo, 'placas', 'cuerpo', 'pinchos')
    for s, h in ((1, 'l'), (-1, 'r')):  # grilletes con cadenas rotas
        w = a.codo * [s, 1, 1] + v3(.045 * s, 0, 0) * e
        t = m.parte(hi, hueso=f'lowerarm_{h}', malla='cuerpo')
        t.cil(w - v3(.026, 0, 0) * e, w + v3(.026, 0, 0) * e, .083 * e, None, .008 * e)
        cadena_(m, [w - v3(0, .08, 0) * e, w - v3(.01 * s, .17, -.01) * e, w - v3(.0, .27, .0) * e], hi, f'lowerarm_{h}', .024 * e, .008 * e)
    cadena_(m, [a.hombro * [-.85, 1, 0] + v3(0, .05, .10) * e, a.pecho + v3(-.02, .16, .20) * e, a.hombro * [.85, 1, 0] + v3(0, .05, .10) * e], hi, 'spine_03', .034 * e, .012 * e)
    hombreras(m, a, 'placas', hi, bo, 'pinchos', 1.25, 'cuerpo', lados=(1, 0))
    # fragua a la espalda
    o = a.pecho + v3(0, .10, 0) * e
    o[2] = a.espalda(o[1]) - .10 * e
    f = m.parte(hi, hueso='spine_03', malla='cuerpo', k=.006 * e)
    f.cil(o - v3(0, .19, 0) * e, o + v3(0, .14, 0) * e, .125 * e, .115 * e, .02 * e).cil(o + v3(0, .12, 0) * e, o + v3(0, .20, 0) * e, .115 * e, .055 * e, .01 * e).cil(o + v3(.02, .18, 0) * e, o + v3(.05, .46, -.02) * e, .042 * e, .038 * e, .005 * e)
    f.caja(o + v3(0, -.05, -.12) * e, v3(.062, .052, .05) * e, .02 * e, op='-', mat=mat('lava', '#ff8a24', emite=.7, cluz='#ffb03a'))
    for yy in (-.17, -.02, .11):
        f.plano(o + v3(0, yy, 0) * e, (0, 1, 0), op='p', modo=2, off=.012 * e, mat=bo, rel=.006 * e)
    llamas(m, mat('lava', '#e8641a', emite=.75, cluz='#ffc04a', esc=.4), o + v3(.05, .46, -.02) * e, .030 * e, .15 * e, 5, 'spine_03')
    pantalon(m, a, mat('cuero', '#4a3424'), 1.3, malla='cuerpo')
    arma_en(m, 'gran_martillo', 6, esc=1.15)
    return _m(m, 'dosmanos')


def caedmon():
    m, a = humano('caedmon', sexo=1, musculo=.92, peso=.45, talla=2.02, esc={'hand': 1.12})
    e = a.e
    ac, bo, te = mat('acero', '#aab2be', sombra='#3e4654'), mat('oro', '#d0a048'), mat('tela', '#7a1a1e')
    fu = luz('#ff6a2a', .95)
    camisa(m, a, mat('malla', '#4a4c54'), 1.95, malla='cuerpo')
    coraza(m, a, ac, bo, 'rica', 'sol', fu, malla='cuerpo')
    gola(m, a, ac, bo, .070, malla='cuerpo')
    cinturon(m, a, mat('cuero', '#2a1a16'), bo, malla='cuerpo', forma='sol', gema=fu)
    hombreras(m, a, 'grande', ac, bo, 'alas', 1.18, 'cuerpo', gema=fu)
    brazales(m, a, ac, bo, 'placas', 'cuerpo', 'aleta')
    codales(m, a, ac, bo, 'cuerpo')
    guantes(m, a, mat('cuero', '#2a1a16'), ac, bo, 'cuerpo')
    pantalon(m, a, mat('malla', '#4a4c54'), malla='cuerpo')
    escarcelas(m, a, ac, bo, .24, 'cuerpo')
    quijotes(m, a, ac, bo, 'cuerpo')
    faldon(m, a, te, bo, .12, .56, emblema='sol', rag=.06, malla='cuerpo')
    rodilleras(m, a, ac, bo, 'cuerpo')
    grebas(m, a, ac, bo, 'cuerpo')
    yelmo_cerrado(m, a, ac, bo, 'cuerpo', visera='te', brillo='#ff7a2a', alas=True, cresta=mat('pluma', '#8a1a1e', luz='#e05a4a'))
    capa(m, a, te, bo, 1.94, 64, .14, malla='cuerpo', broche=bo, sep=.05)
    # estandarte del rey
    z = a.espalda(a.pecho[1]) - .06 * e
    o = v3(-.06 * e, a.pecho[1] - .05 * e, z)
    w = m.parte(mat('madera', '#4a3020'), hueso='spine_03', malla='cuerpo')
    w.caps(o, o + v3(-.05, 1.05, -.03) * e, .014 * e, .013 * e).caps(o + v3(-.05, .98, -.03) * e, o + v3(-.36, .98, -.03) * e, .010 * e, .009 * e)
    b = m.parte(te, hueso='spine_03', malla='cuerpo')
    t = o + v3(-.205, .97, -.03) * e
    b.prisma(poli((.145, 0), (.145, -.50), (.07, -.44), (0, -.56), esp=True) * e, t, .0075 * e, bisel=.2, curva=.9 * e)
    b.prisma(poli((.145, 0), (.145, -.50), (.07, -.44), (0, -.56), esp=True) * e, t, .05 * e, op='p', modo=2, off=.010 * e, mat=bo)
    b.prisma(EMBLEMAS['sol'](.095 * e), t - v3(0, .23, 0) * e, .05 * e, op='p', mat=bo, rel=.003 * e)
    m.parte(bo, hueso='spine_03', malla='cuerpo').prisma(EMBLEMAS['llama'](.05 * e), o + v3(-.05, 1.09, -.03) * e, .012 * e, bisel=.6)
    arma_en(m, 'mandoble', 8, esc=1.08)
    return _m(m, 'dosmanos')


# ───────────────────────── Reino del Eclipse ─────────────────────────
def bibliotecario():
    m, a = humano('bibliotecario', sexo=1, edad={'old': 1., 'young': 0.}, musculo=.3, peso=.05, talla=2.10, esc={'hand': 1.5, 'lowerarm': (1.2, .9), 'neck_01': (1.5, .9), 'upperarm': (1.08, .95)})
    e, al = a.e, np.random.default_rng(6)
    te, t2, bo = mat('tela', '#221c38'), mat('tela', '#4a3470'), mat('oro', '#c09a50')
    pa = mat('lino', '#e0d4b0', sombra='#9a8658', luz='#f8f0d8')
    vi = luz('#ffd890', 1.)
    piel(m, a, mat('piel', '#b8a898', sombra='#6a5a54', rel=2.2), malla='cuerpo')
    tunica(m, a, te, bo, 1.95, .18, 1.9, .10, malla='cuerpo')
    # manto de páginas
    pagina = poli((.5, 0), (.5, -1.3), esp=True)
    for f, (y0, n, l) in enumerate(((.02, 15, .15), (.05, 13, .13), (.075, 11, .11))):
        for i in range(n):
            g = np.radians(-165 + 330 * i / (n - 1))
            d = v3(np.sin(g), 0, -np.cos(g))
            o = v3(d[0] * (a.hombro[0] * (1.02 - .16 * f)), a.hombro[1] + y0 * e, a.hombro[2] + d[2] * (.115 - .015 * f) * e)
            q = m.parte(pa, hueso='spine_03', malla='cuerpo', s=.03)
            R = rot(y=np.degrees(np.arctan2(d[0], d[2])), x=-24 - 8 * f, z=(al.random() - .5) * 16)
            q.prisma(pagina * [l * .62 * e, l * e], o, .0048 * e, R, bisel=.1)
            for k in range(4):
                q.caja(o + R @ v3(0, -(.25 + .26 * k) * l, .004) * e, v3(l * .20, .003, .004) * e, .0006, R, op='p', mat=mat('liso', '#4a3826'), off=.004)
    faldon(m, a, t2, bo, .085, .78, atras=False, emblema='luna', malla='cuerpo', off=.045)
    cinturon(m, a, mat('cuero', '#3a2a1e'), bo, .055, malla='cuerpo', off=.03, forma='luna')
    for s in (-1, 1):  # libros encadenados
        x = s * (a.torso(a.pelvis[1])[1] + .070 * e)
        cadena_(m, [v3(x * .9, a.pelvis[1] + .07 * e, .03 * e), v3(x, a.pelvis[1] - .02 * e, .035 * e), v3(x, a.pelvis[1] - .10 * e, .035 * e)], bo, 'pelvis', .012 * e, .004 * e)
        o, R = v3(x, a.pelvis[1] - .17 * e, .035 * e), rot(y=90 + 10 * s, z=6)
        b = m.parte(mat('cuero', ['#6a2420', '#2a4a4a'][s > 0]), hueso='pelvis', malla='cuerpo')
        b.caja(o, v3(.055, .072, .022) * e, .004 * e, R).caja(o + R @ v3(.008, 0, 0) * e, v3(.055, .066, .016) * e, .001, R, op='p', mat=pa, off=.0).prisma(EMBLEMAS['luna'](.026 * e), o + R @ v3(0, 0, .022) * e, .004 * e, R, op='p', mat=bo, off=.004)
    # venda en los ojos
    v = m.parte(mat('venda', '#d8cba8'), hueso='head', malla='cuerpo')
    y = a.c.ojos['l'][0][1]
    v.cuerpo(.007 * e, .006).cuerpo(.007 * e, 'cabeza').plano((0, y + .024 * e, 0), (0, 1, .05), op='&').plano((0, y - .022 * e, 0), (0, -1, -.05), op='&')
    v.elipse((0, y, a.cc[2] - a.cr[2] - .006 * e), v3(.020, .018, .016) * e)
    for s in (-1, 1):
        v.prisma(poli((.012, 0), (.020, -.22), (.004, -.25), (-.012, -.20), (-.010, 0)) * e, (0, y, a.cc[2] - a.cr[2] - .012 * e), .004 * e, rot(z=14 * s, x=10))
    m.parte(vi, hueso='head', malla='cuerpo').prisma(poli((.034, 0), (0, .014), esp=True) * e, (0, y + .002 * e, a.cmax[2] + .010 * e), .006 * e) if False else None
    m.parte(vi, hueso='head', malla='cuerpo').elipse((0, a.cc[1] + .062 * e, a.cc[2] + a.cr[2] * .92), v3(.013, .020, .010) * e)
    barba(m, a, mat('pelo', '#d0c8c0'), .34, 'cuerpo')
    pelo(m, a, mat('pelo', '#d0c8c0'), 'largo', 'cuerpo')
    # corona de velas
    k = m.parte(bo, hueso='head', malla='cuerpo', k=.003)
    c = a.cc + v3(0, .085, -.005) * e
    k.toro(c, .112 * e, .009 * e)
    for i in range(7):
        f = i * .8976
        o = c + v3(.112 * np.sin(f), .004, .112 * np.cos(f)) * e
        l = (.07 + .04 * ((i * 3) % 4) / 3) * e
        w = m.parte(mat('piel', '#e8dcc0', rug=.4), hueso='head', malla='cuerpo', k=.004 * e)
        w.cil(o, o + v3(0, l, 0), .016 * e, .014 * e, .004 * e)
        for j in range(3):
            w.caps(o + v3(.014 * np.cos(j * 2.1), l / e - .005, .014 * np.sin(j * 2.1)) * e, o + v3(.016 * np.cos(j * 2.1), l / e * .4 * (j + 1) / 2 - .02, .016 * np.sin(j * 2.1)) * e, .005 * e, .004 * e)
        m.parte(luz('#ffc860', 1.), hueso='head', malla='cuerpo').tubo(o + v3(0, l, 0), o + v3(0, l + .022 * e, 0), o + v3(.002 * e, l + .050 * e, 0), .010 * e, .001)
    for i in range(6):  # plumas de escribir
        f = np.radians(-50 + 20 * i)
        d = v3(np.sin(f), np.cos(f) + .3, -.6)
        o = a.pecho + v3(np.sin(f) * .12, .10, -.16) * e
        m.parte(mat('pluma', ['#d8d0e0', '#5a4a80'][i % 2]), hueso='spine_03', malla='cuerpo').prisma(EMBLEMAS['hoja'](.13 * e), o + d * .20 * e, .005 * e, base_y(d), bisel=.3)
    capa(m, a, t2, bo, 1.98, 60, .15, malla='cuerpo', sep=.05)
    garras(m, a, mat('hueso', '#2a2436'), .9)
    arma_en(m, 'grimorio', 7, 'hand_l', esc=1.6)
    arma_en(m, 'baston', 7, esc=1.1)
    return _m(m, 'mago')


def serafel():
    m, a = humano('serafel', sexo=1, musculo=.9, peso=.35, talla=2.02)
    e = a.e
    pl, bo, te = mat('acero', '#dcdfe8', sombra='#7a7e94'), mat('oro', '#e0b45a'), mat('tela', '#e8e2d8', sombra='#8a80a0')
    os_ = mat('lava', '#2a2238', cluz='#ffd890', brillo=1.1, esc=.5)
    fu = luz('#ffe0a0', 1.)
    p = piel(m, a, mat('piel', '#dcc8c0', sombra='#8a7088', luz='#fbf0ea'), malla='cuerpo')
    ojos_luz(m, a, '#ffe6b0', 1.1)
    p.elipse(a.hombro * [-1, 1, 1], v3(.34, .22, .30) * e, op='p', mat=os_, k=.03, bl=.02).elipse(a.cc + v3(-.08, 0, .06) * e, v3(.055, .12, .10) * e, op='p', mat=os_)  # mitad corrupta
    p.caja(a.codo * [-1, 1, 1] - v3(.10, 0, 0) * e, v3(.30, .2, .2) * e, .02, op='p', mat=os_)
    q = m.parte(pl, piel='cuerpo', malla='cuerpo')
    y = a.pecho[1] + .08 * e
    F = poli((-.20, .16), (-.03, .13), (.14, .15), (.19, .05), (.15, -.12), (.02, -.24), (-.09, -.15), (-.13, .0)) * e
    q.cuerpo(.020 * e, .014).prisma(F, (0, y, 0), .6, op='&').prisma(F, (0, y, 0), .6, op='p', modo=2, off=.010 * e, mat=bo, rel=.004 * e)
    m.parte(fu, hueso='spine_03', malla='cuerpo').prisma(EMBLEMAS['sol'](.055 * e), (.02 * e, y - .01 * e, a.frente(y, .02 * e) + .026 * e), .010 * e, bisel=.5)
    hombreras(m, a, 'grande', pl, bo, 'alas', 1.1, 'cuerpo', lados=(1, 0), gema=fu)
    brazales(m, a, pl, bo, 'placas', 'cuerpo', 'aleta')
    cinturon(m, a, mat('cuero', '#8a6a3a'), bo, .06, malla='cuerpo', forma='sol', gema=fu)
    pantalon(m, a, te, malla='cuerpo')
    tunica(m, a, te, bo, 1.75, .18, 0, rag=.12, abierta=34, malla='cuerpo')
    m.partes[-2].plano((0, a.pelvis[1] + .06 * e, 0), (0, 1, 0), op='&')
    faldon(m, a, mat('tela', '#b88a3a'), bo, .09, .60, emblema='sol', rag=.1, malla='cuerpo', off=.05)
    grebas(m, a, pl, bo, 'cuerpo')
    pelo(m, a, mat('pelo', '#f0dca8'), 'melena', 'cuerpo')
    h = m.parte(bo, hueso='head', malla='cuerpo', k=.003)  # halo quebrado
    o = a.cc + v3(0, .05, -.15) * e
    for g0, l, dz in ((20, 66, 0), (110, 52, .012), (190, 40, -.016), (268, 34, .02)):
        g = np.radians(g0)
        h.toro(o + v3(.02 * np.sin(g), .02 * np.cos(g), dz) * e, .215 * e, .012 * e, R=rot(x=90, z=0) if False else np.stack([v3(np.cos(g), -np.sin(g), 0), v3(0, 0, 1), v3(np.sin(g), np.cos(g), 0)], 1), arco=l)
    alas(m, a, mat('pluma', '#ece6de', esc=.8, sombra='#a89ab0'), mat('pluma', '#fff8ea', esc=.8), 1.85, 'pluma')
    E = 1.85 * e
    for r in m.partes[-2:]:  # ala derecha partida
        r.prisma(poli((-.42, 1.), (-.50, .30), (-.40, .16), (-.52, .0), (-.38, -.16), (-.46, -.34), (-.40, -1.), (-2., -1.), (-2., 1.)) * E, (0, a.hombro[1], 0), 2., op='-')
    n = m.parte(mat('hueso', '#d8ccb8'), hueso='ala_2_r', malla='cuerpo')
    w = v3(-.42, .27, -.10) * E + v3(0, a.hombro[1], a.espalda(a.pecho[1]))
    n.tubo(w, w + v3(-.05, .02, 0) * E, w + v3(-.11, -.01, .01) * E, .020 * e, .003)
    arma_en(m, 'lanza', 8, esc=1.1)
    return _m(m, 'lancero', vuela=.35)


def heraldo():
    m, a = humano('heraldo', sexo=1, musculo=.6, peso=.3, talla=2.0, esc={'neck_01': (1.15, 1.)})
    e = a.e
    te, t2, bo = mat('tela', '#d8d2e0', sombra='#6e6488'), mat('tela', '#2c2540'), mat('oro', '#e8c878')
    pl, fu = mat('acero', '#e4e4ee'), luz('#fff0c0', 1.)
    tunica(m, a, te, bo, 1.95, .24, 1.9, .10, malla='cuerpo')
    guantes(m, a, t2, malla='cuerpo')
    faldon(m, a, t2, bo, .11, .76, emblema='sol', malla='cuerpo', off=.055)
    coraza(m, a, pl, bo, 'pectoral', 'luna', fu, malla='cuerpo', lamas=1, off=.022)
    cinturon(m, a, t2, bo, .055, forma='estrella', gema=fu, malla='cuerpo', off=.03)
    hombreras(m, a, 'grande', pl, bo, 'alas', 1.1, 'cuerpo', gema=fu)
    esclavina(m, a, t2, bo, 'cuerpo', .20)
    collar_alto(m, a, te, bo, .20, 7, 'cuerpo', 1.7)
    c = a.cc
    q = m.parte(pl, hueso='head', malla='cuerpo', k=.008 * e)  # máscara serena
    q.cuerpo(.012 * e, 'cabeza')
    for s in (-1, 1):
        q.elipse(c + v3(.034 * s, .013, .12) * e, v3(.022, .006, .05) * e, rot(z=5 * s), op='-', k=.002, mat=mat('liso', '#1a1420'))
        q.tubo(c + v3(.034 * s, -.005, .112) * e, c + v3(.036 * s, -.05, .105) * e, c + v3(.030 * s, -.095, .092) * e, .0045 * e, .002 * e, op='p', mat=bo, off=.004)
    q.caps(c + v3(-.012, -.062, .11) * e, c + v3(.012, -.062, .11) * e, .003 * e, .003 * e, op='p', mat=mat('liso', '#5a4060'), off=.006)
    m.parte(fu, hueso='head', malla='cuerpo', sim=True).elipse(c + v3(.034, .013, .100) * e, v3(.017, .0045, .006) * e)
    m.parte(fu, hueso='head', malla='cuerpo').prisma(EMBLEMAS['estrella'](.024 * e), c + v3(0, .068, a.cr[2] / e + .008) * e, .006 * e, rot(x=-14), bisel=.5)
    # disco de sol y luna
    o = c + v3(0, .06, -.17) * e
    d = m.parte(bo, hueso='head', malla='cuerpo', k=.003)
    d.toro(o, .25 * e, .012 * e, R=rot(x=90))
    for i in range(24):
        g = i * np.pi / 12
        w = v3(np.sin(g), np.cos(g), 0)
        d.prisma(poli((.014, 0), (0, [.14, .05, .09, .05][i % 4]), esp=True) * e, o + w * .255 * e, .007 * e, base_y(w), bisel=.6)
    m.parte(fu, hueso='head', malla='cuerpo').prisma(luna(.185 * e), o, .008 * e, bisel=.5)
    for i in range(6):
        g = np.radians(60 * i + 30)
        d.prisma(EMBLEMAS['estrella'](.022 * e), o + v3(np.sin(g), np.cos(g), 0) * .205 * e + v3(0, 0, .008) * e, .006 * e, bisel=.4)
    # trompeta larga a la espalda
    t = m.parte(bo, hueso='spine_03', malla='cuerpo', k=.006 * e)
    A = a.pecho + v3(.24, -.42, -.21) * e
    B = a.pecho + v3(-.26, .52, -.25) * e
    u = (B - A) / np.linalg.norm(B - A)
    t.caps(A, B, .013 * e, .016 * e).cil(B - u * .02 * e, B + u * .16 * e, .020 * e, .085 * e, .004 * e).cil(B + u * .05 * e, B + u * .20 * e, .016 * e, .084 * e, op='-', mat=mat('oro', '#7a5a24'))
    for f in (.3, .5, .7):
        t.elipse(A + (B - A) * f, .022 * e)
    b = m.parte(t2, hueso='spine_03', malla='cuerpo')
    b.prisma(poli((0, 0), (.24, 0), (.24, -.26), (.12, -.20), (0, -.26)) * e, A + (B - A) * .52, .0065 * e, rot(z=np.degrees(np.arctan2(u[1], u[0]))), bisel=.2)
    capa(m, a, te, bo, 1.99, 66, .04, malla='cuerpo', sep=.06)
    arma_en(m, 'baston', 8, esc=1.05)
    return _m(m, 'mago', vuela=.15)


def nyxar():
    m, a = humano('nyxar', sexo=0, musculo=.7, peso=.25, talla=1.98, esc={'hand': 1.25, 'lowerarm': (1.10, .95), 'neck_01': (1.2, .95)})
    e, al = a.e, np.random.default_rng(11)
    va = mat('espectro', '#14101f', brillo=.25, cluz='#a06aff', sombra='#040308', luz='#3a2a62')
    te, bo = mat('tela', '#120e1c', sombra='#040306', luz='#3e2f66'), mat('oro', '#e8b860')
    ob = mat('cristal', '#15101f', frec=.9, luz='#3a2c60', arista='#a884ff', rug=.08, metal=.4)
    co, vi = luz('#ffd890', 1.), luz('#c890ff', 1.)
    p = m.parte(va, piel='cuerpo', malla='cuerpo')
    p.cuerpo(.001 * e, .003).cuerpo(.001 * e, 'cabeza').cuerpo(.001 * e, 'manos')
    p.cil(a.codo + v3(.02, 0, 0) * e, a.muneca + v3(.2, 0, 0) * e, .2, op='p', sim=True, mat=mat('lava', '#1a1226', cluz='#c890ff', brillo=.9, esc=.4))
    # rostro pálido bajo la corona
    f = m.parte(mat('piel', '#c0b0d0', sombra='#5a4a78', luz='#efe6fa'), hueso='head', malla='cuerpo')
    f.cuerpo(.002 * e, 'cabeza').elipse(a.cc + v3(0, -.02, .09) * e, v3(.066, .100, .075) * e, op='&', k=.01)
    ojos_luz(m, a, '#ffe0a0', 1.2)
    labios(m, f, a, '#2a1038')
    m.parte(vi, hueso='head', malla='cuerpo').prisma(EMBLEMAS['rombo'](.018 * e), (0, a.cc[1] + .055 * e, a.cmax[2] - .012 * e), .012 * e, bisel=.7)
    # vestido de sombra
    tunica(m, a, te, bo, 1.99, .40, 1.45, .03, rag=.30, malla='cuerpo', n=13)
    q = m.parte(mat('tela', '#2a1c4a', sombra='#0a0614'), piel='falda', malla='cuerpo')
    y = a.pelvis[1] + .065 * e
    cz, rx, rz = a.torso(y)
    q.falda((0, y, cz), (rx + .022 * e, rz + .022 * e), (rx + .30 * e, rz + .36 * e), .62 * e, .007 * e, n=11, amp=.032 * e, arco=140, rag=.35, ex=.7, R=rot(y=180))
    q.orilla((0, y, cz), (rx + .022 * e, rz + .022 * e), (rx + .30 * e, rz + .36 * e), .62 * e, .020 * e, bo, .003 * e, n=11, amp=.032 * e, arco=140, rag=.35, ex=.7, R=rot(y=180))
    # coraza de obsidiana y oro
    k = m.parte(ob, piel='cuerpo', malla='cuerpo')
    yp = a.pecho[1] + .08 * e
    F = poli((0, .06), (.08, .13), (.17, .10), (.16, -.02), (.09, -.13), (0, -.24), esp=True) * e
    k.cuerpo(.018 * e, .012).prisma(F, (0, yp, .3), .3, op='&').prisma(F, (0, yp, .3), .3, op='p', modo=2, off=.009 * e, mat=bo, rel=.004 * e)
    z = a.frente(yp - .02 * e) + .024 * e
    m.parte(mat('liso', '#050308', rug=.1), hueso='spine_03', malla='cuerpo').cil((0, yp - .02 * e, z - .01 * e), (0, yp - .02 * e, z + .006 * e), .040 * e, None, .003)
    m.parte(co, hueso='spine_03', malla='cuerpo').toro((0, yp - .02 * e, z + .004 * e), .043 * e, .006 * e, (0, 0, 1))
    cinturon(m, a, ob, bo, .05, forma='luna', gema=vi, malla='cuerpo', off=.028)
    # hombros: racimos de cuchillas
    h = m.parte(ob, sim=True, hueso='hombro_l', malla='cuerpo', k=.003)
    for i in range(5):
        d = v3(.75 - .12 * i, .35 + .24 * i, -.12 * i)
        d = d / np.linalg.norm(d)
        o = a.hombro + v3(.015 - .012 * i, .035 + .010 * i, -.015 * i) * e
        h.prisma(poli((-.030, -.02), (.034, 0), (.022, .15), (0, .30 - .025 * i), (-.018, .13)) * e, o, .012 * e, base_y(d, (0, 0, 1)), bisel=.8)
    m.parte(bo, sim=True, hueso='hombro_l', malla='cuerpo').elipse(a.hombro + v3(.0, .035, .055) * e, v3(.040, .040, .02) * e)
    m.parte(vi, sim=True, hueso='hombro_l', malla='cuerpo').elipse(a.hombro + v3(.0, .035, .072) * e, v3(.022, .022, .012) * e)
    brazales(m, a, ob, bo, 'placas', 'cuerpo', 'aleta', vi)
    garras(m, a, bo, 1.5, r=.008)
    # la Corona Negra
    c = a.cc + v3(0, .080, -.005) * e
    w = m.parte(ob, hueso='head', malla='cuerpo', k=.003)
    w.cil(c, c + v3(0, .034, 0) * e, .108 * e, .114 * e, .003).cil(c - v3(0, .1, 0) * e, c + v3(0, .1, 0) * e, .098 * e, op='-')
    w.plano(c + v3(0, .004, 0) * e, (0, 1, 0), op='p', modo=2, off=.005 * e, mat=bo)
    for i in range(11):
        g = np.radians(i * 360 / 11)
        l = (.34 if i == 0 else [.13, .22][i % 2]) * e
        d = v3(np.sin(g) * .32, 1, np.cos(g) * .28)
        w.prisma(poli((.017 * e, 0), (.022 * e, l * .25), (0, l), esp=True), c + v3(.110 * np.sin(g), .025, .110 * np.cos(g)) * e, .009 * e, base_y(d, (np.sin(g), 0, np.cos(g))), bisel=.9)
    m.parte(co, hueso='head', malla='cuerpo').elipse(c + v3(0, .055, .122) * e, v3(.013, .024, .010) * e)
    # cabellera de sombra
    s = m.parte(va, hueso='head', malla='cuerpo', k=.016 * e, s=.04)
    for i in range(15):
        g = np.radians(-128 + 256 * i / 14)
        d = v3(np.sin(g), 0, -np.cos(g))
        o = a.cc + v3(0, .06, -.01) * e + d * v3(a.cr[0] * .9, 1, a.cr[2] * .85)
        l = .75 + .35 * al.random()
        s.tubo(o, o + (d * .10 + v3(0, -.22, -.05)) * e, o + (d * (.24 + .16 * al.random()) + v3(0, -l, -.16)) * e, .034 * e, .003 * e)
    # el eclipse
    o = a.pecho + v3(0, .46, -.30) * e
    m.parte(mat('liso', '#030205', rug=.2), hueso='spine_03', malla='cuerpo').cil(o - v3(0, 0, .015) * e, o + v3(0, 0, .010) * e, .33 * e, None, .010 * e)
    r = m.parte(co, hueso='spine_03', malla='cuerpo', k=.01 * e)
    r.toro(o, .345 * e, .015 * e, R=rot(x=90))
    for i in range(26):
        g = i * 2 * np.pi / 26 + .05
        d = v3(np.sin(g), np.cos(g), 0)
        l = (.08 + .20 * al.random() ** 1.5) * e
        t = v3(np.cos(g), -np.sin(g), 0) * .03 * e * (-1) ** i
        r.tubo(o + d * .345 * e, o + d * (.345 * e + l * .55) + t, o + d * (.345 * e + l) - t, .016 * e, .001)
    # seis cuchillas a modo de alas
    for i in range(3):
        g = np.radians([28, 62, 100][i])
        d = v3(np.sin(g), np.cos(g), -.16)
        b = m.parte(ob, hueso='spine_03', malla='cuerpo', sim=True)
        L = [1.05, .95, .78][i]
        F = poli((-.035, 0), (.045, .02), (.075, .40 * L), (.02, .80 * L), (-.03, L), (-.045, .55 * L)) * e
        b.prisma(F, o + d * .36 * e, .016 * e, base_y(d, (0, 0, 1)), bisel=.9)
        b.prisma(F, o + d * .36 * e, .05 * e, base_y(d, (0, 0, 1)), op='p', modo=2, off=.008 * e, mat=bo, rel=.003 * e)
    return _m(m, 'emperatriz', vuela=.3, brillo='#ffd890')


# ───────────────────────── Jefes mundiales con forma humana ─────────────────────────
def ymirion():
    m, a = humano('ymirion', sexo=1, musculo=1, peso=.72, talla=1.90, edad={'old': .4, 'young': .6}, esc={'hand': 1.45, 'upperarm': (1.05, 1.15), 'lowerarm': (1.12, 1.2), 'clavicle': 1.25, 'neck_01': (.6, 1.3), 'thigh': (.92, 1.05), 'calf': (.92, 1.1), 'foot': 1.25})
    e, al = a.e, np.random.default_rng(5)
    pi = mat('hielo', '#5a92c0', esc=.55, sombra='#1c3e6a', luz='#c0e6fb', rel=.8)
    hi, ro = mat('hielo', '#a4e2ff', esc=.45, emite=.10, cluz='#d0f6ff'), mat('roca', '#4a586c', esc=.45, luz='#90a6bc')
    ni, bo = mat('pelambre', '#eef4fa', esc=.9, sombra='#9ab0c8'), mat('acero', '#8a9cae')
    br = luz('#c0f8ff', 1.)
    p = m.parte(pi, piel='cuerpo', malla='cuerpo')
    p.cuerpo(.004 * e, .006).cuerpo(.004 * e, 'cabeza').cuerpo(.004 * e, 'manos')
    ojos_luz(m, a, '#d8fcff', 1.4)
    gr = m.parte(br, piel='cuerpo', malla='cuerpo')  # grietas de luz
    for P in ([(.0, .22), (.05, .12), (-.02, .04), (.04, -.06), (.0, -.16)], [(.05, .12), (.13, .15), (.18, .10)], [(-.02, .04), (-.10, .06), (-.16, .0)], [(.04, -.06), (.10, -.10), (.12, -.18)]):
        Q = [a.pecho + v3(x, y, 0) * e for x, y in P]
        Q = [v3(q[0], q[1], a.frente(q[1], q[0]) + .001 * e) for q in Q]
        for i in range(len(Q) - 1):
            gr.caps(Q[i], Q[i + 1], .009 * e, .007 * e)
    # placas de montaña sobre los hombros con glaciares
    h = m.parte(ro, sim=True, hueso='hombro_l', malla='cuerpo', k=.015 * e)
    h.caja(a.hombro + v3(.04, .07, 0) * e, v3(.15, .095, .15) * e, .045 * e, rot(z=-18, y=10), tx=.2).caja(a.hombro + v3(-.03, .13, -.03) * e, v3(.11, .07, .12) * e, .035 * e, rot(z=-6, y=-12), tx=.2)
    cristales(m, hi, a.hombro + v3(.04, .16, -.01) * e, .46 * e, 9, 'cuerpo', 'hombro_l', (.35, 1, -.1), sim=True)
    m.parte(ni, sim=True, hueso='hombro_l', malla='cuerpo', k=.03 * e).elipse(a.hombro + v3(.02, .175, .0) * e, v3(.13, .035, .13) * e)
    cristales(m, hi, a.pecho + v3(0, .22, -.18) * e, .40 * e, 9, 'cuerpo', 'spine_03', (0, 1, -.8), ab=.8)
    g = m.parte(ro, sim=True, hueso='lowerarm_l', malla='cuerpo', k=.012 * e)
    L = np.linalg.norm(a.muneca - a.codo)
    for i, t in enumerate((.25, .55, .85)):
        g.caja(a.codo + v3(L * t, .0, 0), v3(L * .15, (.085 + .012 * i) * e, (.085 + .012 * i) * e), .03 * e, rot(x=20 * i))
    cristales(m, hi, a.codo + v3(.12, .09, 0) * e, .20 * e, 5, 'cuerpo', 'lowerarm_l', (-.3, 1, 0), sim=True)
    g = m.parte(ro, sim=True, hueso='calf_l', malla='cuerpo', k=.012 * e)
    for t in (.15, .55, .9):
        c = a.rodilla + (a.tobillo - a.rodilla) * t
        g.caja(c + v3(0, 0, .02) * e, v3(.085, .075, .085) * e, .03 * e, rot(y=30 * t))
    faldar_piel(m, a, ni, .30, 'cuerpo', 2)
    cinturon(m, a, mat('cuero', '#33404e'), bo, .10, malla='cuerpo', off=.024, gema=br)
    faldon(m, a, mat('tela', '#2a4a72'), bo, .13, .55, rag=.2, emblema='rombo', malla='cuerpo', off=.06)
    # barba glaciar y corona de icebergs
    b = m.parte(hi, hueso='neck_01', malla='cuerpo', k=.008 * e, s=.02)
    c = v3(0, a.menton + .035 * e, a.cc[2] + a.cr[2] * .62)
    for f in range(3):
        for i in range(9 - f * 2):
            x = (i - (8 - f * 2) / 2) * .022
            l = (.34 - abs(x) * 1.6 - .06 * f) * (.85 + .3 * al.random())
            q = c + v3(x, -.005 - .02 * f, .020 + .014 * f - abs(x) * .5) * e
            b.tubo(q, q + v3(x * .2, -l * .5, .045) * e, q + v3(x * .1, -l, .025) * e, .018 * e, .001, hueso='head' if f == 0 else 'neck_01')
    k = m.parte(hi, hueso='head', malla='cuerpo', s=.01)
    y = a.c.ojos['l'][0][1] + .055 * e
    for i in range(11):
        f = np.radians(-125 + 25 * i)
        l = (.12 + .20 * (1 - abs(i - 5) / 5) + .05 * al.random()) * e
        o = v3(np.sin(f) * (a.cr[0] + .010 * e), y, a.cc[2] + np.cos(f) * (a.cr[2] + .006 * e))
        k.prisma(poli((.026 * e, -.02 * e), (.030 * e, l * .5), (0, l), esp=True), o, .020 * e, base_y(v3(np.sin(f) * .35, 1, np.cos(f) * .25), (np.sin(f), 0, np.cos(f))), bisel=1.)
    ce = m.parte(ni, hueso='head', malla='cuerpo', sim=True, k=.008 * e)
    q = a.c.ojos['l'][0]
    ce.tubo(q + v3(-.018, .024, .022) * e, q + v3(.012, .042, .018) * e, q + v3(.048, .022, -.012) * e, .012 * e, .005 * e)
    capa(m, a, ni, None, 1.6, 66, .30, malla='cuerpo', sep=.07)
    return _m(m, 'titan', brillo='#c0f8ff')


def segador():
    m, a = sin_cuerpo('segador', sexo=1, musculo=.6, peso=.2, talla=2.0, esc={'hand': 1.5, 'lowerarm': (1.2, 1), 'upperarm': (1.12, 1), 'clavicle': 1.25, 'neck_01': (1.25, 1)})
    m.c = m.c0
    m.oculta_en_cuerpo = False
    e, al = a.e, np.random.default_rng(3)
    te, t2 = mat('tela', '#17161c', sombra='#050507', luz='#3e3c4a'), mat('tela', '#2c2234')
    hu, hi, bo = mat('hueso', '#cabd9a', sucio=.8), mat('hierro', '#4e4c50', sucio=1), mat('oro', '#8a7444', sucio=.8)
    ve = luz('#9affc8', 1.)
    esqueleto(m, a, hu, k=1.2, cabeza=False)
    tunica(m, a, te, None, 1.99, .30, 1.9, .13, rag=.42, malla='cuerpo', n=12, abierta=16)
    esclavina(m, a, te, None, 'cuerpo', .36, .42)
    esclavina(m, a, t2, None, 'cuerpo', .24, .4)
    capucha(m, a, te, t2, 'cuerpo', punta=1.0, honda=1.25)
    calavera(m, a.cc + v3(0, -.005, .035) * e, .122 * e, hu, 'cuerpo', 'head', ojos_=ve)
    cornamenta(m, a, hu, 'cuerpo', 'demonio', 1.5)
    costillas(m, a, hu, 'cuerpo', 5, .035)
    cinturon(m, a, mat('cuero', '#241c1a'), hi, .07, malla='cuerpo', off=.03)
    # campanas de las ciudades segadas
    for i, x in enumerate((-.24, -.13, .13, .24)):
        o = v3(x * e, a.pelvis[1] - (.06 + .07 * (i % 2)) * e, (.17 - abs(x) * .35) * e)
        cadena_(m, [v3(x * e * .9, a.pelvis[1] + .07 * e, (.14 - abs(x) * .3) * e), o + v3(0, .05, 0) * e], hi, 'pelvis', .013 * e, .0045 * e)
        b = m.parte(bo, hueso='pelvis', malla='cuerpo', k=.006 * e)
        s = 1 + .35 * (i % 2)
        b.cil(o + v3(0, .035, 0) * e * s, o - v3(0, .045, 0) * e * s, .022 * e * s, .042 * e * s, .010 * e).cil(o, o - v3(0, .06, 0) * e * s, .012 * e * s, .036 * e * s, op='-', mat=mat('liso', '#120e0a')).elipse(o - v3(0, .045, 0) * e * s, .012 * e * s, mat=hi)
    # farol de almas
    w = a.hombro + v3(.05, .05, .06) * e
    cadena_(m, [w, w + v3(.03, -.10, .04) * e, w + v3(.02, -.20, .03) * e], hi, 'hombro_l', .016 * e, .005 * e)
    f = w + v3(.02, -.30, .03) * e
    l = m.parte(hi, hueso='hombro_l', malla='cuerpo', k=.003)
    l.cil(f + v3(0, .06, 0) * e, f + v3(0, .10, 0) * e, .055 * e, .012 * e, .003).cil(f - v3(0, .075, 0) * e, f - v3(0, .06, 0) * e, .052 * e, None, .003)
    for i in range(5):
        g = i * 1.257
        l.caps(f + v3(.045 * np.cos(g), -.065, .045 * np.sin(g)) * e, f + v3(.045 * np.cos(g), .065, .045 * np.sin(g)) * e, .005 * e, .005 * e)
    m.parte(mat('espectro', '#4ae8a0', emite=.8, cluz='#b0ffd8'), hueso='hombro_l', malla='cuerpo').tubo(f - v3(0, .05, 0) * e, f, f + v3(.004, .05, 0) * e, .030 * e, .004 * e)
    hombreras(m, a, 'placas', hi, bo, 'pinchos', 1.15, 'cuerpo', lados=(0, 1))
    calavera(m, a.hombro * [-1, 1, 1] + v3(-.045, .06, .05) * e, .085 * e, hu, 'cuerpo', 'hombro_r', rot(y=-30, x=-8), ojos_=ve)
    capa(m, a, te, None, 1.99, 72, .45, malla='cuerpo', sep=.08)
    arma_en(m, 'guadana', 5, esc=1.35)
    return _m(m, 'liche', vuela=.2, brillo='#9affc8')


def vulkanor():
    m, a = sin_cuerpo('vulkanor', sexo=1, musculo=1, peso=.7, talla=1.78, esc={'upperarm': (1.25, 1), 'lowerarm': (1.42, 1), 'hand': 1.6, 'thigh': (.70, 1), 'calf': (.68, 1), 'clavicle': 1.6, 'neck_01': (.35, 1)})
    e, al = a.e, np.random.default_rng(7)
    ro, la = mat('lava', '#2e2524', esc=.7, rel=.9, cluz='#ff6a14', brillo=.9), mat('lava', '#c8440e', emite=.55, cluz='#ffb42a', esc=.5, sombra='#6a1606')
    ne, fu = mat('roca', '#2a2322', esc=.45, luz='#6a5850'), luz('#ffc83a', 1.)
    golem(m, a, ro, la, fu, 'roca', 1.32, puno=1.5)
    # cráter en la espalda
    o = a.pecho + v3(0, .20, -.13) * e
    c = m.parte(ne, hueso='spine_03', k=.03 * e, s=.04)
    c.cil(o, o + v3(0, .38, -.12) * e, .26 * e, .135 * e, .03 * e)
    for i in range(10):
        f = i * .6283
        d = v3(np.cos(f), 0, np.sin(f))
        c.tubo(o + d * .25 * e, o + d * .21 * e + v3(0, .22, -.05) * e, o + d * .15 * e + v3(0, .42 + .06 * al.random(), -.12) * e, .060 * e, .030 * e)
    t = o + v3(0, .40, -.125) * e
    c.elipse(t, v3(.105, .10, .105) * e, op='-', k=.01, mat=mat('lava', '#ff8a24', emite=.8, cluz='#ffc04a'))
    llamas(m, la, t - v3(0, .05, 0) * e, .085 * e, .34 * e, 11, 'spine_03')
    r = m.parte(la, hueso='spine_03', k=.012 * e, s=.02)  # coladas
    for i in range(6):
        f = np.radians(-80 + 32 * i)
        d = v3(np.sin(f), 0, np.cos(f))
        r.tubo(t + d * .10 * e, o + d * .19 * e + v3(0, .22, -.05) * e, o + d * .275 * e + v3(0, .02, 0) * e, .022 * e, .030 * e)
    for s, x, z, l in ((1, .10, -.02, .26), (1, .02, .06, .18), (1, .14, .07, .15)):  # conos menores en los hombros
        q = a.hombro + v3(x, .14, z) * e
        p = m.parte(ne, hueso='hombro_l', sim=True, k=.01 * e)
        p.cil(q, q + v3(.03, l, 0) * e, .085 * e, .045 * e, .012 * e).elipse(q + v3(.03, l, 0) * e, v3(.032, .035, .032) * e, op='-', mat=mat('lava', '#ff8a24', emite=.8, cluz='#ffc04a'))
        llamas(m, la, q + v3(.03, l - .02, 0) * e, .026 * e, .13 * e, 4, 'hombro_l', sim=True, semilla=int(l * 90))
    # corazón
    k = a.pecho + v3(0, .09, .21) * e
    m.parte(fu, hueso='spine_03').elipse(k, v3(.095, .105, .05) * e)
    g = m.parte(ne, hueso='spine_03', k=.01, s=.02)
    for i in range(8):
        f = i * .785
        g.tubo(k + v3(.125 * np.cos(f), .135 * np.sin(f), -.03) * e, k + v3(.13 * np.cos(f), .14 * np.sin(f), .06) * e, k + v3(.05 * np.cos(f + .3), .055 * np.sin(f + .3), .062) * e, .038 * e, .005 * e)
    # quijada y cuernos de basalto
    h = a.cc + v3(0, -.01, .02) * e
    b = m.parte(ne, hueso='head', k=.01 * e, s=.03)
    for s in (-1, 1):
        b.tubo(h + v3(.09 * s, .05, .02) * e, h + v3(.23 * s, .08, .06) * e, h + v3(.25 * s, .27, .12) * e, .055 * e, .006 * e)
        for i in range(3):
            b.tubo(h + v3((.02 + .035 * i) * s, -.115, .135 - .02 * i) * e, h + v3((.025 + .04 * i) * s, -.085, .17 - .02 * i) * e, h + v3((.025 + .04 * i) * s, -.03, .155 - .02 * i) * e, .018 * e, .002)
    b.elipse(h + v3(0, -.055, .145) * e, v3(.070, .022, .04) * e, op='-', mat=mat('lava', '#ff8a24', emite=.8, cluz='#ffc04a'))
    return _m(m, 'titan', 1.75, brillo='#ff8a24')


# ───────────────────────── Jefes de gremio ─────────────────────────
def _torre(m, c, r, alto, mt, te, hueso, luz_, sim=False, tejado=True, n=8, malla='cuerpo'):
    """Torreón con almenas y ventanas encendidas."""
    c = np.asarray(c, float)
    p = m.parte(mt, hueso=hueso, malla=malla, sim=sim, k=.002)
    p.cil(c, c + v3(0, alto, 0), r * 1.05, r, r * .05).cil(c + v3(0, alto * .92, 0), c + v3(0, alto * 1.10, 0), r * 1.02, r * 1.28, r * .05).cil(c + v3(0, alto * 1.02, 0), c + v3(0, alto * 1.3, 0), r * 1.0, r * 1.08, op='-')
    for i in range(n):
        f = i * 2 * np.pi / n
        p.caja(c + v3(np.sin(f) * r * 1.18, alto * 1.13, np.cos(f) * r * 1.18), (r * .24, alto * .07, r * .11), r * .03, rot(y=np.degrees(f)))
    for i in range(4):
        f = i * np.pi / 2 + .4
        d = v3(np.sin(f), 0, np.cos(f))
        p.caja(c + d * r + v3(0, alto * .58, 0), (r * .13, alto * .11, r * .16), r * .05, rot(y=np.degrees(f)), op='-', mat=luz_)
    if tejado:
        q = m.parte(te, hueso=hueso, malla=malla, sim=sim)
        q.cil(c + v3(0, alto * 1.06, 0), c + v3(0, alto * 1.62, 0), r * .98, r * .02, r * .02)
        q.caps(c + v3(0, alto * 1.6, 0), c + v3(0, alto * 1.86, 0), r * .05, r * .04, mat=mat('hierro'))
        q.prisma(poli((0, 0), (r * 1.0, -r * .22), (0, -r * .48)), c + v3(0, alto * 1.85, 0), r * .045)
    return p


def baluarte():
    m, a = sin_cuerpo('baluarte', sexo=1, musculo=1, peso=.6, talla=1.78, esc={'upperarm': (1.15, 1), 'lowerarm': (1.35, 1), 'hand': 1.5, 'thigh': (.72, 1), 'calf': (.72, 1), 'clavicle': 1.55, 'neck_01': (.4, 1)})
    e = a.e
    pi, p2, hi = mat('sillar', '#7a746c', frec=1.5), mat('sillar', '#5e5a56', frec=1.5), mat('hierro', '#4a4644')
    te, ma, bo = mat('escama', '#7a2e2a', frec=1.2, rel=.6), mat('madera', '#5a3c26'), mat('oro', '#c09040')
    ve = luz('#ffc05a', 1.)
    golem(m, a, pi, mat('roca', '#3a3632', esc=.4), ve, 'sillar', 1.25, cabeza=False, puno=1.4)
    c = a.pecho + v3(0, .09, .02) * e
    t = m.parte(pi, hueso='spine_03', k=.004)  # muralla del torso
    t.caja(c + v3(0, .02, 0) * e, v3(.30, .24, .20) * e, .02 * e).plano(c + v3(0, .20, 0) * e, (0, 1, 0), op='p', modo=2, off=.018 * e, mat=p2, rel=.012 * e)
    for i in range(7):
        for z in (-1, 1):
            t.caja(c + v3((i - 3) * .088, .285, .185 * z) * e, v3(.026, .042, .022) * e, .004 * e)
    for i in (-1, 0, 1):
        for x in (-1, 1):
            t.caja(c + v3(.295 * x, .285, .10 * i) * e, v3(.020, .042, .026) * e, .004 * e)
    # portón con rastrillo
    q = c + v3(0, -.05, .205) * e
    F = poli((.095, -.17), (.095, .03), (.068, .085), (0, .125), esp=True) * e
    t.prisma(F, q, .05 * e, op='-', mat=luz('#ff9a3a', .7))
    t.prisma(F * 1.22, q, .03 * e, op='p', modo=2, off=.012 * e, mat=p2, rel=.010 * e)
    r = m.parte(hi, hueso='spine_03', k=.001)
    for i in range(5):
        x = (i - 2) * .036
        r.caps(q + v3(x, -.16, .004) * e, q + v3(x, .10 - abs(x) * .9, .004) * e, .0075 * e, .0075 * e)
    for y in (-.13, -.07, -.01, .05):
        r.caps(q + v3(-.09, y, .004) * e, q + v3(.09, y, .004) * e, .0065 * e, .0065 * e)
    _torre(m, a.hombro + v3(.04, .10, -.01) * e, .125 * e, .36 * e, pi, te, 'hombro_l', ve, sim=True)
    _torre(m, c + v3(.12, .22, -.12) * e, .070 * e, .40 * e, p2, te, 'spine_03', ve, sim=True)
    # torre del homenaje por cabeza
    h = a.cc + v3(0, -.10, .02) * e
    k = m.parte(p2, hueso='head', k=.003)
    k.caja(h + v3(0, .10, 0) * e, v3(.115, .15, .11) * e, .012 * e).caja(h + v3(0, .255, 0) * e, v3(.135, .030, .13) * e, .008 * e)
    for i in range(4):
        for z in (-1, 1):
            k.caja(h + v3((i - 1.5) * .072, .305, .115 * z) * e, v3(.021, .030, .018) * e, .003 * e)
    for s in (-1, 1):
        k.prisma(poli((.022, -.026), (.022, .008), (0, .030), esp=True) * e, h + v3(.048 * s, .135, .11) * e, .04 * e, op='-', mat=ve)
    k.caja(h + v3(0, .035, .11) * e, v3(.060, .018, .04) * e, .004, op='-', mat=ve)
    for i in range(3):
        k.caja(h + v3((i - 1) * .030, .035, .112) * e, v3(.005, .020, .010) * e, .001, mat=hi)
    m.parte(te, hueso='head').cil(h + v3(0, .27, 0) * e, h + v3(0, .50, 0) * e, .125 * e, .004 * e, .004)
    # estandartes y catapulta
    for s in (-1, 1):
        o = c + v3(.215 * s, .155, .215) * e
        b = m.parte(mat('tela', '#8a2a26'), hueso='spine_03')
        b.prisma(poli((.045, 0), (.045, -.24), (0, -.29), esp=True) * e, o, .008 * e, bisel=.2)
        b.prisma(EMBLEMAS['martillo'](.032 * e), o - v3(0, .12, 0) * e, .03 * e, op='p', mat=bo, off=.0)
        m.parte(ma, hueso='spine_03').caps(o + v3(-.055, .004, 0) * e, o + v3(.055, .004, 0) * e, .009 * e, .009 * e)
    for t_ in (.30, .85):
        g = m.parte(hi, hueso='lowerarm_l', sim=True)
        w = a.codo + (a.muneca - a.codo) * t_
        g.cil(w - v3(.022, 0, 0) * e, w + v3(.022, 0, 0) * e, .195 * e, None, .01 * e)
        for i in range(8):
            f = i * .785
            g.elipse(w + v3(0, np.sin(f) * .195, np.cos(f) * .195) * e, .016 * e, mat=bo)
    m.meta['almena'] = True
    return _m(m, 'titan', 1.8, brillo='#ffc05a')


def belzaroth():
    m, a = humano('belzaroth', sexo=1, musculo=1, peso=.5, talla=2.02, esc={'hand': 1.35, 'upperarm': (1.05, 1.15), 'lowerarm': (1.1, 1.15), 'clavicle': 1.2, 'neck_01': (.8, 1.25), 'foot': 1.2},
                  det={'chin/chin-prominent-incr': .8, 'nose/nose-hump-incr': .6})
    e = a.e
    pi = mat('piel', '#8a2a22', sombra='#33100e', luz='#d05a3a', rel=1.8)
    ne, bo, te = mat('acero', '#2c282c', sombra='#0a0808', luz='#6a5a58'), mat('oro', '#c89038'), mat('tela', '#3a0e14')
    hu, fu = mat('hueso', '#2c2224', luz='#7a6258'), luz('#ffa02a', 1.)
    la = mat('lava', '#c8440e', emite=.55, cluz='#ffb42a', esc=.5)
    p = piel(m, a, pi, malla='cuerpo')
    p.caja(a.muneca + v3(-.02, 0, 0) * e, v3(.24, .2, .2) * e, .02, op='p', sim=True, mat=mat('lava', '#3a1210', cluz='#ff7a1a', brillo=1., esc=.4), k=.02)
    ojos_luz(m, a, '#ffc83a', 1.3)
    cornamenta(m, a, hu, 'cuerpo', 'demonio', 1.9)
    cornamenta(m, a, hu, 'cuerpo', 'carnero', 1.15)
    m.parte(pi, hueso='head', malla='cuerpo', sim=True, k=.006).prisma(poli((0, -.02), (.10, .015), (.15, .07), (.05, .035), (0, .025)) * e, a.cc + v3(.070, .0, -.015) * e, .008 * e, rot(y=22), bisel=.5)
    llamas(m, la, a.cc + v3(0, .10, -.02) * e, .060 * e, .22 * e, 9, 'head')
    barba(m, a, mat('pelo', '#1c1416'), .16, 'cuerpo')
    alas(m, a, mat('piel', '#5a1a1c', sombra='#1e080a', luz='#a83a2a', rel=2.4), pi, 1.75, 'membrana', roto=1)
    cola(m, a, pi, .95, .070, hu, sube=.25)
    q = m.parte(hu, hueso='cola_4', malla='cuerpo')
    t, d = m.rig.j('cola_4'), m.rig.j('cola_4') - m.rig.j('cola_3')
    d = d / np.linalg.norm(d)
    q.prisma(poli((.02, -.02), (.075, .05), (.045, .10), (0, .24), esp=True) * e, t + d * .36 * e, .013 * e, base_y(d, (0, 1, 0)), bisel=.8)
    hombreras(m, a, 'grande', ne, bo, 'pinchos', 1.25, 'cuerpo', gema=fu)
    brazales(m, a, ne, bo, 'placas', 'cuerpo', 'pinchos')
    garras(m, a, hu, 1.4, 1.4, r=.011)
    cinturon(m, a, ne, bo, .09, malla='cuerpo', off=.02)
    calavera(m, (0, a.pelvis[1] + .075 * e, a.frente(a.pelvis[1] + .075 * e) + .035 * e), .065 * e, bo, 'cuerpo', 'pelvis', ojos_=fu)
    faldar(m, a, ne, bo, 3, .24, 'cuerpo')
    faldon(m, a, te, bo, .13, .62, rag=.2, malla='cuerpo', off=.05)
    cu = m.parte(ne, piel='cuerpo', malla='cuerpo')  # arnés
    F = poli((0, -.02), (.06, .08), (.17, .16), (.20, .09), (.09, -.03), (.035, -.20), (0, -.25), esp=True) * e
    y = a.pecho[1] + .06 * e
    cu.cuerpo(.018 * e, .012).prisma(F, (0, y, 0), .6, op='&').prisma(F, (0, y, 0), .6, op='p', modo=2, off=.008 * e, mat=bo, rel=.004 * e)
    m.parte(fu, hueso='spine_03', malla='cuerpo').prisma(EMBLEMAS['llama'](.050 * e), (0, y - .06 * e, a.frente(y - .06 * e) + .022 * e), .012 * e, bisel=.6)
    # contratos firmados
    for i, (x, l, g) in enumerate(((-.19, .34, 8), (.19, .28, -10), (-.27, .24, 26), (.27, .30, -24))):
        y0 = a.pelvis[1] + .05 * e
        pergamino(m, v3(x * e, y0, (.155 - abs(x) * .42) * e), .085 * e, l * e, 'pelvis', rot(y=np.degrees(np.arctan2(x, .20)) * .8, x=-9, z=g * .25), n=6)
    for s in (-1, 1):
        pergamino(m, a.hombro * [s, 1, 1] + v3(.075 * s, .015, .085) * e, .065 * e, .26 * e, 'hombro_l' if s > 0 else 'hombro_r', rot(y=20 * s, x=-6), n=5)
    grebas(m, a, ne, bo, 'cuerpo')
    arma_en(m, 'mandoble', 6, esc=1.12)
    return _m(m, 'liche', 1.0, brillo='#ffa02a')


def coloso():
    m, a = sin_cuerpo('coloso', sexo=1, musculo=1, peso=.45, talla=1.90, esc={'upperarm': (1.06, 1), 'lowerarm': (1.15, 1), 'hand': 1.35, 'clavicle': 1.25, 'neck_01': (.65, 1), 'thigh': (.94, 1), 'calf': (.94, 1)})
    e = a.e
    br, b2, hi = mat('oro', '#a8692e', sombra='#3e1f0c', luz='#e8b06a', rug=.38), mat('oro', '#d8a24a'), mat('hierro', '#4c4643')
    la, fu = mat('lava', '#d8540e', emite=.6, cluz='#ffc03a', esc=.45), luz('#ffd05a', 1.)
    golem(m, a, br, la, fu, 'metal', 1.10, cabeza=False, puno=1.15)
    c = a.pecho + v3(0, .09, .03) * e
    t = m.parte(br, hueso='spine_03', k=.012 * e, s=.03)  # torso clásico inacabado
    for s in (-1, 1):
        t.elipse(c + v3(.105 * s, .045, .09) * e, v3(.125, .098, .10) * e, rot(z=-8 * s, y=14 * s))
    t.elipse(c, v3(.25, .20, .165) * e).elipse(c + v3(0, .05, .0) * e, v3(.21, .15, .15) * e)
    o = c + v3(.085, -.045, .165) * e
    t.elipse(o, v3(.098, .10, .09) * e, op='-', k=.012 * e, mat=la)  # hueco del núcleo
    t.elipse(o, v3(.114, .116, .11) * e, op='p', modo=2, off=.012 * e, mat=b2, rel=.008 * e)
    m.parte(fu, hueso='spine_03').elipse(o - v3(0, 0, .035) * e, v3(.052, .056, .045) * e)
    g = m.parte(b2, hueso='spine_03', k=.001)  # engranajes a la vista
    for x, y, r, n in ((-.035, -.115, .050, 10), (.165, -.12, .040, 9), (.17, .055, .034, 8)):
        q = c + v3(x, y, .155 - abs(x) * .25) * e
        R = rot(y=np.degrees(np.arctan2(x, .35)))
        g.prisma(estrella(n, r * 1.22 * e, r * .92 * e), q, .012 * e, R, bisel=.2).cil(q - R @ v3(0, 0, .02) * e, q + R @ v3(0, 0, .02) * e, r * .32 * e, op='-').toro(q, r * .55 * e, .008 * e, R @ v3(0, 0, 1))
    for y in (-.20, .20):
        for i in range(12):
            f = i * .5236
            g.elipse(c + v3(np.sin(f) * (.20 if y < 0 else .19), y * .95, np.cos(f) * (.145 if y < 0 else .13)) * e, .012 * e)
    # rostro: media máscara perfecta y media fundición
    h = a.cc + v3(0, -.01, .0) * e
    q = m.parte(br, hueso='head', k=.010 * e, s=.02)
    q.elipse(h, v3(.100, .135, .115) * e).elipse(h + v3(0, -.065, .04) * e, v3(.072, .070, .080) * e).tubo(h + v3(0, .045, .110) * e, h + v3(0, .0, .148) * e, h + v3(0, -.030, .118) * e, .012 * e, .017 * e)
    for s in (-1, 1):
        q.tubo(h + v3(.012 * s, .040, .112) * e, h + v3(.045 * s, .055, .112) * e, h + v3(.082 * s, .035, .075) * e, .013 * e, .008 * e)
        q.elipse(h + v3(.040 * s, .018, .122) * e, v3(.024, .012, .04) * e, op='-', k=.003, mat=mat('liso', '#1c0e06'))
    q.caps(h + v3(-.026, -.068, .118) * e, h + v3(.026, -.068, .118) * e, .006 * e, .006 * e, op='-', k=.003, mat=mat('liso', '#1c0e06'))
    q.elipse(h + v3(-.085, .03, .075) * e, v3(.070, .115, .10) * e, op='-', k=.008 * e, mat=la)
    m.parte(fu, hueso='head', sim=True).elipse(h + v3(.040, .018, .094) * e, v3(.020, .010, .012) * e)
    k = m.parte(b2, hueso='head', k=.003)  # corona de rayos fundida
    for i in range(9):
        f = np.radians(-88 + 22 * i)
        d = v3(np.sin(f), np.cos(f) * .92, -.12)
        l = (.17 if i not in (1, 2) else .07) * e
        k.prisma(poli((.017 * e, 0), (0, l), esp=True), h + v3(0, .035, -.005) * e + d * .115 * e, .010 * e, base_y(d, (0, 0, 1)), bisel=.6)
    k.toro(h + v3(0, .035, -.01) * e, .118 * e, .013 * e, R=rot(x=78))
    # gotas de metal y brazo sin terminar
    w = m.parte(la, sim=False, k=.006 * e, s=.02)
    for i in range(6):
        t_ = .15 + .14 * i
        b = (a.codo + (a.muneca - a.codo) * t_) * [-1, 1, 1] - v3(0, .10, 0) * e
        w.tubo(b + v3(0, .04, 0) * e, b - v3(0, .03, 0) * e, b - v3(0, .06 + .05 * (i % 3), 0) * e, .020 * e, .010 * e, hueso='lowerarm_r').elipse(b - v3(0, .06 + .05 * (i % 3), 0) * e, .013 * e, hueso='lowerarm_r')
    hombreras(m, a, 'grande', b2, br, 'remaches', 1.35, 'cuerpo')
    f = m.parte(hi, piel='falda', malla='cuerpo')
    y = a.pelvis[1] + .07 * e
    for i in range(12):  # faldar de lingotes
        u = i * .5236
        d = v3(np.sin(u), 0, np.cos(u))
        f.caja(v3(d[0] * .20, 0, d[2] * .165) * e + v3(0, y - .13 * e, 0), v3(.042, .125, .014) * e, .008 * e, rot(y=np.degrees(u), x=-8), mat=[b2, br][i % 2])
    arma_en(m, 'gran_martillo', 8, esc=1.25)
    return _m(m, 'dosmanos', brillo='#ffc03a')


# ───────────────────────── Jefes de evento ─────────────────────────
def espantajo():
    m, a = humano('espantajo', sexo=1, musculo=.3, peso=.05, talla=2.05, esc={'hand': 1.6, 'lowerarm': (1.25, .9), 'upperarm': (1.1, .9), 'thigh': (1.08, .95), 'neck_01': (.9, .9)})
    e, al = a.e, np.random.default_rng(4)
    te, t2, pa = mat('tela', '#2c2a34'), mat('tela', '#7a4a22'), mat('pelo', '#d8b45a', sombra='#7a5a1e', luz='#f8e098')
    ca, ma, so = mat('piel', '#d86a1a', sombra='#6a2606', luz='#ffae4a', rug=.4, rel=.8, frec=1.5), mat('corteza', '#4e3c28', esc=.3), mat('soga')
    fu = luz('#ffb42a', 1.)
    p = m.parte(mat('lino', '#8a744a', sucio=.9), piel='cuerpo', malla='cuerpo')
    p.cuerpo(.004 * e, .008).cuerpo(.003 * e, 'manos').plano((0, a.menton - .02 * e, 0), (0, 1, 0), op='&')
    tunica(m, a, te, t2, 1.7, .20, 1.85, .09, rag=.36, malla='cuerpo', abierta=22)
    camisa(m, a, mat('lino', '#9a8456'), 0, .012, malla='cuerpo')
    for x, y, c in ((.09, .06, '#8a3a22'), (-.10, -.02, '#4a5a34'), (.04, -.16, '#6a5a7a')):  # remiendos
        m.partes[-1].caja(a.pecho + v3(x, y, .1) * e, v3(.036, .040, .2) * e, .004, rot(z=x * 90), op='p', mat=mat('lino', c), rel=.004 * e)
    pantalon(m, a, mat('tela', '#4a3c2a'), 1.8, malla='cuerpo')
    franja(m, a, so, (0, a.pelvis[1] + .08 * e, 0), (.08, 1, 0), .035 * e, .022, malla='cuerpo')
    esclavina(m, a, t2, None, 'cuerpo', .24, .45)
    # paja
    for c, r, h, s, d, l, n in ((a.cuello + v3(0, .0, .0) * e, v3(.085, .03, .085) * e, 'spine_03', False, (0, -.5, .2), .15, 34), (a.muneca - v3(.01, 0, 0) * e, v3(.03, .040, .040) * e, 'lowerarm_l', True, (1., -.2, 0), .15, 22), (a.tobillo + v3(0, .05, 0) * e, v3(.05, .03, .05) * e, 'calf_l', True, (0, -1, .1), .13, 18),
                                (a.pelvis + v3(0, .09, .10) * e, v3(.10, .02, .04) * e, 'pelvis', False, (0, -1, .5), .14, 16)):
        mechones(m, a, pa, [(c, r)], n, l * e, 'cuerpo', h, s, abajo=d, r=.075)
    # calabaza
    c = a.cc + v3(0, .02, .01) * e
    q = m.parte(ca, hueso='head', malla='cuerpo', k=.008 * e, s=.02)
    for i in range(9):
        f = i * .698
        q.elipse(c + v3(np.sin(f) * .078, 0, np.cos(f) * .078) * e, v3(.066, .118, .080) * e, rot(y=np.degrees(f)))
    q.elipse(c, v3(.115, .095, .115) * e, op='-', mat=mat('lava', '#ff9a24', emite=.7, cluz='#ffc84a'))
    ne = mat('piel', '#a84a10', rug=.6)
    for s in (-1, 1):
        q.prisma(poli((-.036, -.022), (.030, -.012), (.016, .038)) * [s * e, e], c + v3(.058 * s, .024, .13) * e, .10 * e, rot(y=16 * s), op='-', k=.002, mat=ne)
    q.prisma(poli((.012, 0), (0, .024), esp=True) * e, c + v3(0, -.012, .14) * e, .08 * e, op='-', k=.002, mat=ne)
    M = [(-.098, -.030), (-.070, -.044), (-.058, -.030), (-.036, -.052), (-.020, -.038), (0, -.056), (.020, -.038), (.036, -.052), (.058, -.030), (.070, -.044), (.098, -.030), (.074, -.074), (.052, -.066), (.034, -.090), (.014, -.074), (-.006, -.092), (-.030, -.074), (-.050, -.086), (-.074, -.070)]
    q.prisma(poli(*M) * e, c + v3(0, .002, .13) * e, .12 * e, op='-', k=.001, mat=ne)
    m.parte(fu, hueso='head', malla='cuerpo').elipse(c - v3(0, .02, 0) * e, v3(.060, .055, .060) * e)
    t = m.parte(ma, hueso='head', malla='cuerpo', k=.008 * e)
    t.tubo(c + v3(0, .095, 0) * e, c + v3(0, .17, -.01) * e, c + v3(.045, .215, -.04) * e, .030 * e, .016 * e)
    for i in range(9):  # corona de ramas
        f = i * .698
        o = c + v3(np.sin(f) * .095, .085, np.cos(f) * .095) * e
        d = v3(np.sin(f) * .6, 1, np.cos(f) * .6)
        l = (.20 + .10 * al.random()) * e
        t.tubo(o, o + d * l * .5 + v3(.02 * np.cos(f * 3), 0, 0) * e, o + d * l * v3(.8, 1, .8), .014 * e, .002 * e)
        t.tubo(o + d * l * .5, o + d * l * .65 + v3(np.cos(f) * .03, .01, -np.sin(f) * .03) * e, o + d * l * .75 + v3(np.cos(f) * .07, .02, -np.sin(f) * .07) * e, .008 * e, .001)
    # cuervo en el hombro
    k = m.parte(mat('pluma', '#16161c', luz='#4a4a5e'), hueso='hombro_l', malla='cuerpo', k=.012 * e)
    o = a.hombro + v3(.01, .105, .0) * e
    k.elipse(o, v3(.034, .038, .062) * e, rot(x=-28)).elipse(o + v3(0, .052, .046) * e, v3(.024, .024, .028) * e).tubo(o + v3(0, -.01, -.045) * e, o + v3(0, -.03, -.09) * e, o + v3(0, -.05, -.15) * e, .022 * e, .006 * e)
    k.tubo(o + v3(0, .052, .068) * e, o + v3(0, .054, .095) * e, o + v3(0, .042, .115) * e, .011 * e, .001, mat=mat('hueso', '#3a342e'))
    m.parte(luz('#ff5a2a'), hueso='hombro_l', malla='cuerpo').elipse(o + v3(.020, .058, .058) * e, .005 * e).elipse(o + v3(-.020, .058, .058) * e, .005 * e)
    r = m.parte(ma, sim=True, k=.004, malla='cuerpo')  # dedos de rama
    for i, f in enumerate(('index', 'middle', 'thumb')):
        J = m.rig.j(f'{f}_03_l')
        t_ = m.rig.j(f'{f}_04_leaf_l')
        d = (t_ - J) / np.linalg.norm(t_ - J)
        r.tubo(J, t_ + d * .03 * e, t_ + d * .10 * e - v3(0, .03, 0) * e, .012 * e, .001, hueso=f'{f}_03_l')
    capa(m, a, te, None, 1.8, 58, .5, malla='cuerpo')
    botas(m, a, mat('cuero', '#3a2a1c'), so, 1.3, malla='cuerpo')
    arma_en(m, 'guadana', 0, esc=1.12)
    return _m(m, 'liche', brillo='#ffb42a')


def nevastra():
    m, a = humano('nevastra', sexo=0, musculo=.45, peso=.35, talla=1.92)
    e, al = a.e, np.random.default_rng(6)
    te, t2, bo = mat('tela', '#1e4a44', luz='#4a9a88'), mat('tela', '#8a1e2e'), mat('oro', '#d8c890')
    pe, hi = mat('pelambre', '#f4f6fa', esc=.6, sombra='#a8b4c8'), mat('hielo', '#b0e4fa', esc=.4)
    fu, br = luz('#ffd890', 1.), luz('#c0f0ff', 1.)
    p = piel(m, a, mat('piel', '#e6d2ce', sombra='#9a8090', luz='#fff4f0'), malla='cuerpo')
    ojos_luz(m, a, '#c8f4ff', 1.)
    labios(m, p, a, '#a83a4a')
    tunica(m, a, te, bo, 1.95, .28, 1.92, .10, malla='cuerpo', n=12)
    y = a.pelvis[1] + .055 * e
    cz, rx, rz = a.torso(y)
    y1 = a.pierna(1.95)[0][1]
    f = m.parte(pe, piel='falda', malla='cuerpo', k=.03 * e)  # orla de piel
    for i in range(22):
        g = i * .2856
        f.elipse((np.sin(g) * (rx + .285 * e), y1 + .03 * e, cz + np.cos(g) * (rz + .315 * e)), v3(.060, .045, .050) * e, rot(y=np.degrees(g)))
    faldon(m, a, t2, bo, .10, .78, emblema='estrella', malla='cuerpo', off=.06)
    cinturon(m, a, bo, bo, .050, gema=br, forma='estrella', malla='cuerpo', off=.028)
    esclavina(m, a, t2, None, 'cuerpo', .26)
    q = m.parte(pe, hueso='spine_03', malla='cuerpo', k=.03 * e)
    for i in range(14):
        g = np.radians(-150 + 300 * i / 13)
        q.elipse((np.sin(g) * .125 * e, a.cuello[1] - .035 * e, a.cuello[2] + np.cos(g) * .115 * e), v3(.045, .040, .045) * e)
    pelo(m, a, mat('pelo', '#f0e2c0'), 'largo', 'cuerpo')
    # corona de solsticio: acebo y velas
    c = a.cc + v3(0, .070, -.005) * e
    k = m.parte(mat('pluma', '#2e6a3a', luz='#6ab86a'), hueso='head', malla='cuerpo', k=.003)
    for i in range(20):
        g = i * .3142
        d = v3(np.sin(g), 0, np.cos(g))
        k.prisma(EMBLEMAS['hoja'](.040 * e), c + d * .112 * e + v3(0, .010 * (-1) ** i, 0) * e, .004 * e, base_y(d + v3(np.cos(g) * .8, .5 * (-1) ** i, -np.sin(g) * .8)), bisel=.3)
        if i % 3 == 0:
            m.parte(luz('#ff4a4a', .35), hueso='head', malla='cuerpo').elipse(c + d * .125 * e + v3(0, .012, 0) * e, .010 * e)
    for i in range(7):
        g = np.radians(-90 + 30 * i)
        o = c + v3(np.sin(g) * .105, .015, np.cos(g) * .105) * e
        l = (.075 + .035 * (1 - abs(i - 3) / 3)) * e
        m.parte(mat('piel', '#f0e8d8', rug=.4), hueso='head', malla='cuerpo').cil(o, o + v3(0, l, 0), .011 * e, .010 * e, .003 * e)
        m.parte(fu, hueso='head', malla='cuerpo').tubo(o + v3(0, l, 0), o + v3(0, l + .020 * e, 0), o + v3(0, l + .045 * e, 0), .009 * e, .001)
    # estrella de la noche más larga
    o = a.pecho + v3(0, .44, -.22) * e
    s = m.parte(hi, hueso='spine_03', malla='cuerpo', k=.003)
    s.toro(o, .25 * e, .010 * e, R=rot(x=90))
    for i in range(8):
        g = i * np.pi / 4
        w = v3(np.sin(g), np.cos(g), 0)
        s.prisma(poli((.026, 0), (0, .24 if i % 2 == 0 else .13), esp=True) * e, o + w * .20 * e, .013 * e, base_y(w, (0, 0, 1)), bisel=.9)
        s.caps(o, o + w * .25 * e, .007 * e, .007 * e)
        for t in (.12, .18):
            for z in (-1, 1):
                b = o + w * t * e
                d = v3(np.sin(g + .7 * z), np.cos(g + .7 * z), 0)
                s.caps(b, b + d * .045 * e, .005 * e, .003 * e)
    m.parte(br, hueso='spine_03', malla='cuerpo').prisma(estrella(8, .050 * e, .022 * e), o + v3(0, 0, .012) * e, .010 * e, bisel=.6)
    capa(m, a, te, bo, 1.99, 68, .04, malla='cuerpo', sep=.07)
    zapato(m, a, mat('cuero', '#5a2a2a'), bo, malla='cuerpo')
    arma_en(m, 'baston', 4, esc=1.05)
    return _m(m, 'mago', vuela=.1)


def luna_sangre():
    m, a = humano('luna_sangre', sexo=1, musculo=.6, peso=.2, talla=2.02, esc={'hand': 1.25, 'neck_01': (1.1, .95)}, det={'chin/chin-prominent-incr': .6, 'cheek/l-cheek-volume-decr': .8, 'cheek/r-cheek-volume-decr': .8})
    e = a.e
    te, ro, bo = mat('tela', '#17131a', luz='#453a48'), mat('tela', '#8a121c', sombra='#33040a', luz='#d83a3a'), mat('oro', '#c8a050')
    pl, sa = mat('acero', '#4a4450'), luz('#ff3a3a', 1.)
    p = piel(m, a, mat('piel', '#d0c4c8', sombra='#7a6878', luz='#f4eef0'), malla='cuerpo')
    ojos_luz(m, a, '#ff3030', 1.15)
    labios(m, p, a, '#8a1a26')
    c = v3(0, a.c.ojos['l'][0][1] - .073 * e, a.cmax[2] - .004 * e)
    m.parte(mat('hueso', '#f4ecdc'), hueso='head', malla='cuerpo', sim=True).tubo(c + v3(.012, .002, -.008) * e, c + v3(.013, -.006, .0) * e, c + v3(.012, -.020, -.006) * e, .0045 * e, .0006)
    camisa(m, a, mat('lino', '#d8d0c8'), 1.9, .008, malla='cuerpo')
    peto_cuero(m, a, ro, bo, .014, 'cuerpo')
    tunica(m, a, te, bo, 1.72, .20, 1.85, .045, malla='cuerpo', abierta=40)
    cinturon(m, a, te, bo, .055, malla='cuerpo', gema=sa, off=.026, forma='luna')
    hombreras(m, a, 'placas', pl, bo, 'pinchos', 1.05, 'cuerpo', gema=sa)
    collar_alto(m, a, ro, bo, .27, 7, 'cuerpo', 2.0)
    q = m.parte(mat('lino', '#e8e2da'), hueso='spine_03', malla='cuerpo', k=.006 * e)  # chorrera
    for i in range(4):
        q.elipse((0, a.cuello[1] - (.02 + .034 * i) * e, a.frente(a.cuello[1] - (.03 + .034 * i) * e) + .022 * e), v3(.036 - .004 * i, .022, .014) * e, rot(z=10 * (-1) ** i))
    m.parte(sa, hueso='spine_03', malla='cuerpo').elipse((0, a.cuello[1] - .005 * e, a.frente(a.cuello[1] - .02 * e) + .030 * e), v3(.014, .018, .010) * e)
    pelo(m, a, mat('pelo', '#d8d4dc', sombra='#6a6478'), 'melena', 'cuerpo')
    guantes(m, a, te, malla='cuerpo')
    garras(m, a, pl, 1.3, r=.007)
    pantalon(m, a, te, malla='cuerpo')
    botas(m, a, mat('cuero', '#1c1618'), bo, 1.45, malla='cuerpo', punta=.03)
    # luna de sangre
    o = a.pecho + v3(0, .44, -.24) * e
    m.parte(mat('roca', '#a82020', esc=.8, emite=.45, cluz='#ff4a3a', sombra='#4a0808', luz='#ff7a5a'), hueso='spine_03', malla='cuerpo').cil(o - v3(0, 0, .014) * e, o + v3(0, 0, .010) * e, .29 * e, None, .008 * e)
    m.parte(bo, hueso='spine_03', malla='cuerpo').toro(o, .30 * e, .012 * e, R=rot(x=90)).prisma(luna(.34 * e, .38), o - v3(0, .03, 0) * e, .012 * e, bisel=.6)
    alas(m, a, mat('piel', '#4a1018', sombra='#16040a', luz='#9a2a2e', rel=2.2), mat('piel', '#2a1a22'), 1.25, 'membrana')
    capa(m, a, te, ro, 1.96, 62, .16, malla='cuerpo', sep=.07)
    arma_en(m, 'espada', 6, esc=1.1)
    return _m(m, 'espadachin', brillo='#ff3a3a')


def mercader():
    m, a = humano('mercader', sexo=1, musculo=.5, peso=1., talla=1.86, esc={'hand': 1.25, 'neck_01': (.7, 1.2)}, det={'stomach/stomach-pregnant-incr': 1.})
    e, al = a.e, np.random.default_rng(9)
    od, o2 = mat('oro', '#d8a434', rug=.26, desgaste=.4), mat('oro', '#f0cc6a', rug=.22)
    te, t2, ma = mat('tela', '#4a1e5e', luz='#9a5ab8'), mat('tela', '#1e6a62'), mat('madera', '#6a4628')
    ru, es = luz('#ff3a5a', .8), luz('#4affb0', .8)
    piel(m, a, od.de(desgaste=.2), malla='cuerpo')
    ojos_luz(m, a, '#fff0b0', 1.1)
    tunica(m, a, te, o2, 1.7, .20, 1.7, .09, malla='cuerpo', abierta=30)
    franja(m, a, t2, (0, a.pelvis[1] + .07 * e, 0), (0, 1, 0), .12 * e, .026, malla='cuerpo', borde=o2)
    faldon(m, a, t2, o2, .09, .45, atras=False, malla='cuerpo', off=.055, emblema='sol')
    pantalon(m, a, mat('lino', '#d8c8a0'), 1.9, malla='cuerpo', suelto=.05)
    zapato(m, a, te, o2, malla='cuerpo', punta=.09)
    esclavina(m, a, te, o2, 'cuerpo', .18)
    # turbante
    q = m.parte(mat('tela', '#e8dcc0'), hueso='head', malla='cuerpo', k=.012 * e)
    c = a.cc
    for i in range(6):
        q.toro(c + v3(0, .060 + .022 * i, -.01) * e, (.108 - .012 * i) * e, .030 * e, (.24 * (-1) ** i, 1, .16 - .05 * i), fz=1.12)
    q.elipse(c + v3(0, .08, -.01) * e, v3(.10, .10, .11) * e)
    m.parte(ru, hueso='head', malla='cuerpo').elipse(c + v3(0, .090, .136) * e, v3(.022, .028, .014) * e)
    m.parte(o2, hueso='head', malla='cuerpo').toro(c + v3(0, .090, .132) * e, .026 * e, .006 * e, (0, 0, 1), fy=1.2)
    m.parte(mat('pluma', '#1e8a7a'), hueso='head', malla='cuerpo').prisma(EMBLEMAS['hoja'](.11 * e), c + v3(0, .20, .11) * e, .005 * e, rot(x=-14), bisel=.3)
    barba(m, a, mat('pelo', '#2a1c14'), .12, 'cuerpo')
    # collares de monedas y anillos
    k = m.parte(o2, hueso='spine_03', malla='cuerpo', k=.001)
    for f, (n, r, y) in enumerate(((11, .105, .02), (15, .145, -.05))):
        for i in range(n):
            g = np.radians(-72 + 144 * i / (n - 1))
            y0 = a.cuello[1] + (y - .10 * np.cos(g)) * e
            x = np.sin(g) * r * e
            z = a.frente(y0, x) + .030 * e
            R = rot(y=np.degrees(g) * .5, x=-12)
            k.cil(v3(x, y0, z) - R @ v3(0, 0, .004) * e, v3(x, y0, z) + R @ v3(0, 0, .004) * e, .020 * e, None, .002)
    # mochila-bazar
    z = a.espalda(a.pecho[1]) - .17 * e
    b = m.parte(ma, hueso='spine_03', malla='cuerpo', k=.003)
    o = v3(0, a.pecho[1] + .02 * e, z)
    b.caja(o, v3(.21, .20, .13) * e, .012 * e).caja(o + v3(0, .24, 0) * e, v3(.17, .040, .11) * e, .012 * e)
    for y in (-.14, 0, .14):
        b.plano(o + v3(0, y, 0) * e, (0, 1, 0), op='p', modo=2, off=.012 * e, mat=od, rel=.005 * e)
    t = m.parte(mat('tela', '#a83a2a'), hueso='spine_03', malla='cuerpo')
    t.cil(o + v3(-.25, .33, 0) * e, o + v3(.25, .33, 0) * e, .058 * e, None, .01).cil(o + v3(-.22, .43, -.01) * e, o + v3(.22, .43, -.01) * e, .052 * e, None, .01, mat=mat('tela', '#2a5a7a'))
    for x in (-.14, .14):
        t.plano(o + v3(x, 0, 0) * e, (1, 0, 0), op='p', modo=2, off=.014 * e, mat=od, rel=.004 * e)
    j = m.parte(mat('oro', '#c88a3a'), hueso='spine_03', malla='cuerpo', k=.01 * e)
    j.elipse(o + v3(.0, .555, 0) * e, v3(.070, .075, .070) * e).cil(o + v3(0, .61, 0) * e, o + v3(0, .68, 0) * e, .028 * e, .042 * e, .004)
    co = m.parte(o2, hueso='spine_03', malla='cuerpo', k=.002)
    for i in range(16):
        x = al.random(3)
        w = o + v3((x[0] - .5) * .26, .285 + .012 * x[1], .10 + .03 * x[2]) * e
        co.cil(w, w + v3((x[1] - .5) * .01, .007, (x[2] - .5) * .01) * e, .022 * e, None, .002)
    for s, g in ((1, es), (-1, ru)):  # faroles y frascos colgando
        w = o + v3(.235 * s, .10, .02) * e
        cadena_(m, [w + v3(-.02 * s, .10, 0) * e, w], od, 'spine_03', .012 * e, .004 * e)
        m.parte(g, hueso='spine_03', malla='cuerpo').elipse(w - v3(0, .050, 0) * e, v3(.032, .042, .032) * e)
        m.parte(od, hueso='spine_03', malla='cuerpo').cil(w - v3(0, .015, 0) * e, w, .026 * e, .010 * e, .002).cil(w - v3(0, .10, 0) * e, w - v3(0, .088, 0) * e, .026 * e, None, .002)
    # balanza en la mano izquierda
    w = a.muneca + v3(.09, 0, 0) * e
    q = m.parte(o2, hueso='hand_l', malla='cuerpo', k=.002)
    q.caps(w, w + v3(0, 0, .30) * e, .010 * e, .010 * e).caps(w + v3(0, -.17, .28) * e, w + v3(0, .17, .28) * e, .009 * e, .009 * e)
    for s in (-1, 1):
        d = w + v3(0, .17 * s, .28) * e
        for i in range(3):
            f = i * 2.094
            q.caps(d, d + v3(np.cos(f) * .055, np.sin(f) * .055, -.14 - .03 * s) * e, .003 * e, .003 * e)
        q.cil(d + v3(0, 0, -.15 - .03 * s) * e, d + v3(0, 0, -.14 - .03 * s) * e, .062 * e, .068 * e, .003)
    capa(m, a, te, o2, 1.5, 54, .05, malla='cuerpo', sep=.03)
    return _m(m, 'bruto', brillo='#f0cc6a')


# ───────────────────────── Jefes secretos ─────────────────────────
def astado():
    m, a = humano('astado', sexo=1, musculo=1, peso=.45, talla=2.05, esc={'hand': 1.3, 'neck_01': (1.2, 1.5), 'clavicle': 1.2, 'upperarm': (1.05, 1.1), 'foot': 1.1})
    e, al = a.e, np.random.default_rng(10)
    pe, p2 = mat('pelambre', '#5a4a38', esc=.6, luz='#a08a68'), mat('pelambre', '#8a7a5e', esc=.7)
    hu, as_ = mat('hueso', '#d8ccaa'), mat('hueso', '#a8936a', frec=.7)
    br = luz('#a8ff9a', 1.)
    pelaje(m, a, pe, .014, .012)
    m.partes[-1].plano((0, a.menton - .02 * e, 0), (0, 1, 0), op='&')
    q = m.parte(mat('piel', '#3a2e24'), piel='cuerpo', malla='cuerpo')
    q.cuerpo(.008 * e, 'manos')
    for c, r, h, n, l in ((a.pecho + v3(0, .14, .0) * e, v3(.22, .13, .17) * e, 'spine_03', 60, .17), (a.pelvis + v3(0, .0, 0) * e, v3(.17, .10, .14) * e, 'pelvis', 34, .15)):
        mechones(m, a, p2, [(c, r)], n, l * e, 'cuerpo', h, r=.15)
    # cabeza de ciervo
    c = a.cc + v3(0, .02, .02) * e
    n = m.parte(pe, k=.03 * e, hueso='neck_01', malla='cuerpo', s=.04)
    n.caps(a.cuello - v3(0, .02, .01) * e, c - v3(0, .02, .03) * e, .10 * e, .085 * e)
    mechones(m, a, p2, [(a.cuello + v3(0, .04, .02) * e, v3(.105, .09, .10) * e)], 46, .19 * e, 'cuerpo', 'neck_01', r=.14)
    k = m.parte(hu, k=.022 * e, hueso='head', malla='cuerpo', s=.02)
    R = rot(x=28)
    g = lambda *x: c + R @ (v3(*x) * e)
    k.elipse(g(0, .035, -.01), v3(.084, .080, .095) * e, R).caps(g(0, .015, .05), g(0, -.015, .245), .068 * e, .036 * e, .85).elipse(g(0, -.012, .25), v3(.040, .030, .035) * e, R)
    for s in (-1, 1):
        k.elipse(g(.062 * s, .030, .070), v3(.030, .026, .038) * e, R @ rot(y=30 * s), op='-', k=.006, mat=mat('liso', '#0e0a06'))
        k.elipse(g(.016 * s, .018, .262), v3(.009, .010, .030) * e, R, op='-', k=.004, mat=mat('liso', '#1a120a'))
        k.tubo(g(.05 * s, .07, .03), g(.085 * s, .066, .07), g(.075 * s, .035, .12), .014 * e, .009 * e)
        m.parte(pe, hueso='head', malla='cuerpo').prisma(poli((-.02, 0), (.022, 0), (.026, .09), (0, .16), (-.022, .08)) * e, g(.075 * s, .055, -.045), .012 * e, rot(z=-72 * s, y=18 * s), bisel=.5)
    m.parte(br, hueso='head', malla='cuerpo').elipse(g(.062, .030, .060), v3(.017, .015, .02) * e).elipse(g(-.062, .030, .060), v3(.017, .015, .02) * e)
    j = m.parte(hu, k=.012 * e, hueso='head', malla='cuerpo')
    j.caps(g(0, -.055, .02), g(0, -.058, .21), .034 * e, .020 * e, .7)
    # cornamenta inmensa con luciérnagas
    s_ = m.parte(as_, hueso='head', malla='cuerpo', sim=True, k=.010 * e, s=.02)
    A, B, C = g(.035, .10, -.015), c + v3(.34, .20, -.14) * e, c + v3(.44, .66, .03) * e
    P = lambda t: (1 - t) ** 2 * A + 2 * t * (1 - t) * B + t * t * C
    s_.tubo(A, B, C, .028 * e, .008 * e)
    for t, d in ((.14, (.03, .13, .20)), (.30, (.20, .10, .12)), (.44, (-.06, .24, .05)), (.58, (.22, .12, -.02)), (.70, (-.12, .20, .06)), (.82, (.18, .16, .04)), (.92, (-.08, .16, .0))):
        o = P(t)
        d = v3(*d) * e
        s_.tubo(o, o + d * .55 + v3(0, -.02, .015) * e, o + d, .017 * e, .002 * e)
        if t in (.30, .44, .70, .82):
            m.parte(br, hueso='head', malla='cuerpo', sim=True).elipse(o + d * .86 - v3(0, .022, 0) * e, .011 * e)
    w = m.parte(mat('limo', '#6a7a3a', rug=.9), hueso='head', malla='cuerpo', sim=True, k=.004)
    for t in (.35, .5, .65, .78):  # musgo colgante
        o = P(t)
        w.tubo(o, o - v3(.004, .05, 0) * e, o - v3(0, .10 + .06 * al.random(), 0) * e, .011 * e, .002 * e)
    # manto de hojas y corona de ramas
    ho = [mat('pluma', x, esc=.7) for x in ('#4e6a2e', '#7a8a3a', '#8a5a2a')]
    for i, (dy, r, n_) in enumerate(((.02, .15, 26), (.055, .12, 22))):
        hojas(m, a, ho[i], (0, a.hombro[1] + dy * e, a.hombro[2]), v3(a.hombro[0] * 1.12, .07 * e, r * e), n_, 'cuerpo', 'spine_03', .13, sim=False, hacia=(0, -1, 0))
    capa(m, a, mat('pluma', '#3e5628', esc=.9), None, 1.85, 62, .35, malla='cuerpo', sep=.05)
    faldar_piel(m, a, mat('pluma', '#6a6a2e', esc=.7), .34, 'cuerpo', 2)
    cinturon(m, a, mat('cuero', '#4a3420'), hu, .07, malla='cuerpo', off=.024, forma='hoja', gema=br)
    # pezuñas
    z = m.parte(mat('hueso', '#2a221c'), sim=True, malla='cuerpo', k=.006 * e)
    b = m.rig.j('ball_l')
    for x in (-.022, .022):
        z.tubo(v3(b[0] + x * e, .055 * e, a.tobillo[2] + .02 * e), v3(b[0] + x * 1.3 * e, .050 * e, b[2] + .01 * e), v3(b[0] + x * 1.1 * e, .014 * e, b[2] + .10 * e), .038 * e, .016 * e, hueso='foot_l')
    for t in (.35, .8):
        c1, r1 = a.pierna(1 + t)
        mechones(m, a, pe, [(c1, v3(r1 + .012 * e, .05 * e, r1 + .012 * e))], 16, .11 * e, 'cuerpo', 'calf_l', True, r=.15)
    vendas(m, a, mat('corteza', '#5e4a30', esc=.3), 1.2, 1.9, 'cuerpo')
    garras(m, a, mat('hueso', '#2a221c'), .9)
    arma_en(m, 'baston', 3, esc=1.2)
    return _m(m, 'mago', brillo='#a8ff9a')


def farero():
    m, a = humano('farero', sexo=1, musculo=.4, peso=.35, talla=1.70, esc={'thigh': (.62, 1), 'calf': (.62, 1.05), 'upperarm': (.82, 1), 'lowerarm': (.85, 1), 'hand': 1.2, 'neck_01': (.4, 1), 'head': 1.0, 'foot': 1.25})
    e = a.e
    im, i2 = mat('cuero', '#a88a34', sombra='#4e3c12', luz='#e8d07a', rug=.4, frec=.8), mat('cuero', '#5a4a24')
    hi, bo, vi = mat('hierro', '#3e4a4e', sucio=1), mat('oro', '#8a8250', sucio=1), mat('liso', '#c8e8e0', rug=.08)
    fu = luz('#fff2b8', 1.)
    al_ = mat('espectro', '#3a7a78', sombra='#0e2e34', emite=.08, cluz='#9af0e0')
    p = m.parte(al_, piel='cuerpo', malla='cuerpo')
    p.cuerpo(.002 * e, .006).cuerpo(.002 * e, 'manos').plano((0, a.menton - .01 * e, 0), (0, 1, 0), op='&')
    # impermeable enorme
    tunica(m, a, im, i2, 1.72, .26, 1.92, .12, rag=.12, malla='cuerpo', n=8)
    esclavina(m, a, im, i2, 'cuerpo', .24, .1)
    for i in range(4):
        y = a.pecho[1] + (.10 - .085 * i) * e
        m.parte(bo, hueso='spine_03' if i < 2 else 'spine_01', malla='cuerpo').cil((.03 * e, y, a.frente(y, .03 * e) + .020 * e), (.03 * e, y, a.frente(y, .03 * e) + .034 * e), .016 * e, None, .003)
    botas(m, a, mat('cuero', '#2c3a3a'), i2, 1.5, malla='cuerpo')
    franja(m, a, mat('soga'), (0, a.pelvis[1] + .09 * e, 0), (.06, 1, 0), .035 * e, .036, malla='cuerpo')
    # la linterna del faro por cabeza
    c = a.cc + v3(0, .06, .01) * e
    h = m.parte(hi, hueso='head', malla='cuerpo', k=.003)
    h.cil(c - v3(0, .20, 0) * e, c - v3(0, .15, 0) * e, .125 * e, .150 * e, .006 * e).cil(c + v3(0, .13, 0) * e, c + v3(0, .16, 0) * e, .165 * e, None, .006 * e).cil(c + v3(0, .16, 0) * e, c + v3(0, .26, 0) * e, .150 * e, .035 * e, .010 * e)
    h.elipse(c + v3(0, .28, 0) * e, .032 * e).caps(c + v3(0, .28, 0) * e, c + v3(0, .42, 0) * e, .008 * e, .003 * e)
    for i in range(8):
        f = i * .785 + .39
        d = v3(np.sin(f), 0, np.cos(f)) * .138 * e
        h.caps(c - v3(0, .16, 0) * e + d, c + v3(0, .14, 0) * e + d, .009 * e, .009 * e)
    for y in (-.05, .04):
        h.toro(c + v3(0, y, 0) * e, .138 * e, .006 * e)
    l = m.parte(fu, hueso='head', malla='cuerpo')
    l.elipse(c - v3(0, .01, 0) * e, v3(.075, .105, .075) * e)
    for s in (-1, 1):  # dos ojos dentro de la luz
        m.parte(mat('liso', '#2a4a4a'), hueso='head', malla='cuerpo').elipse(c + v3(.030 * s, .0, .068) * e, v3(.013, .020, .010) * e)
    ba = m.parte(bo, hueso='head', malla='cuerpo', k=.002)  # barandilla
    ba.toro(c - v3(0, .115, 0) * e, .168 * e, .006 * e)
    for i in range(12):
        f = i * .5236
        d = v3(np.sin(f), 0, np.cos(f)) * .166 * e
        ba.caps(c - v3(0, .165, 0) * e + d * .95, c - v3(0, .115, 0) * e + d, .004 * e, .004 * e)
    # restos de mar
    for x, z, n in ((.09, -.02, 5), (-.10, .02, 4)):
        q = m.parte(mat('roca', '#a8a498', esc=.2), hueso='spine_03', malla='cuerpo')
        for i in range(n):
            o = a.hombro * [np.sign(x), 1, 1] + v3(-.05 * np.sign(x) + .028 * i * np.sign(x), .040 + .006 * (i % 2), z) * e
            q.cil(o, o + v3(0, .026, 0) * e, .020 * e, .010 * e, .003 * e).cil(o + v3(0, .015, 0) * e, o + v3(0, .04, 0) * e, .006 * e, op='-', mat=mat('liso', '#1a1a18'))
    w = m.parte(mat('limo', '#4a6a3a', rug=.3), hueso='spine_03', malla='cuerpo', k=.004)
    for i in range(7):
        o = v3((-.17 + .055 * i) * e, a.hombro[1] + .02 * e, a.frente(a.pecho[1] + .1 * e) * .7 + .03 * e)
        w.tubo(o, o + v3(.01, -.08, .04) * e, o + v3(.0, -.17 - .05 * (i % 3), .035) * e, .013 * e, .003 * e)
    # remo-farola
    o = a.muneca * [-1, 1, 1] + v3(-.085, 0, 0) * e
    r = m.parte(mat('madera', '#6a5a44'), hueso='hand_r', malla='cuerpo')
    r.caps(o - v3(0, 0, .55) * e, o + v3(0, 0, .62) * e, .016 * e, .015 * e).prisma(poli((.030, 0), (.065, .10), (.060, .34), (0, .38), esp=True) * e, o + v3(0, 0, .55) * e, .013 * e, base_y((0, 0, 1), (1, 0, 0)), bisel=.6)
    return _m(m, 'bruto', brillo='#fff2b8')


def vharn():
    m, a = humano('vharn', sexo=1, edad={'old': .55, 'young': .45}, musculo=1, peso=.75, talla=2.05, esc={'hand': 1.4, 'upperarm': (1.05, 1.22), 'lowerarm': (1.1, 1.28), 'clavicle': 1.28, 'neck_01': (.6, 1.35), 'thigh': (.94, 1.08), 'calf': (.94, 1.1)})
    e, al = a.e, np.random.default_rng(2)
    pi = mat('lava', '#8a4e30', cluz='#ffa02a', brillo=.55, esc=.75, rel=.5, sombra='#3a1a0e', luz='#d8946a')
    hi, bo, cu = mat('hierro', '#3c3836', luz='#8a817a'), mat('oro', '#e0ac48'), mat('cuero', '#3e2618')
    la, fu = mat('lava', '#d8540e', emite=.6, cluz='#ffd05a', esc=.45), luz('#ffd878', 1.)
    p = m.parte(pi, piel='cuerpo', malla='cuerpo')
    p.cuerpo(.002 * e, .004).cuerpo(.002 * e, 'cabeza').cuerpo(.002 * e, 'manos')
    p.cil(a.codo + v3(.10, 0, 0) * e, a.muneca + v3(.3, 0, 0) * e, .25, op='p', sim=True, mat=mat('lava', '#4a2214', cluz='#ffa02a', brillo=1.1, esc=.4), k=.03, bl=.03)
    ojos_luz(m, a, '#fff0b8', 1.35)
    # delantal divino
    q = m.parte(cu, piel='cuerpo', malla='cuerpo')
    y = a.pecho[1]
    F = poli((.10, .19), (.15, .04), (.19, -.28), esp=True) * e
    q.cuerpo(.018 * e, .012).prisma(F, (0, y, .3), .3, op='&').prisma(F, (0, y, .3), .3, op='p', modo=2, off=.009 * e, mat=bo, rel=.004 * e)
    delantal(m, a, cu, bo, 'cuerpo', .74, .22)
    g = m.parte(fu, hueso='spine_03', malla='cuerpo')
    g.prisma(EMBLEMAS['martillo'](.085 * e), (0, y + .05 * e, a.frente(y + .05 * e) + .026 * e), .010 * e, bisel=.4)
    g.toro((0, y + .05 * e, a.frente(y + .05 * e) + .022 * e), .110 * e, .007 * e, (0, 0, 1))
    cinturon(m, a, hi, bo, .11, malla='cuerpo', forma='martillo', gema=fu, off=.030)
    for i, x in enumerate((-.20, -.145, .145, .20)):  # herramientas
        w = v3(x * e, a.pelvis[1] - .01 * e, (.16 - abs(x) * .35) * e)
        t = m.parte([hi, bo][i % 2], hueso='pelvis', malla='cuerpo')
        t.caps(w + v3(0, .05, 0) * e, w - v3(0, .13, 0) * e, .010 * e, .010 * e)
        if i % 2:
            t.caja(w - v3(0, .15, 0) * e, v3(.032, .020, .020) * e, .004 * e)
        else:
            t.toro(w - v3(0, .15, 0) * e, .022 * e, .008 * e, (0, 0, 1), arco=140)
    hombreras(m, a, 'grande', hi, bo, 'pinchos', 1.3, 'cuerpo', gema=fu)
    brazales(m, a, hi, bo, 'placas', 'cuerpo', gema=fu, t0=1.05, t1=1.75)
    faldar(m, a, hi, bo, 3, .28, 'cuerpo')
    grebas(m, a, hi, bo, 'cuerpo')
    pantalon(m, a, mat('cuero', '#2c1c14'), malla='cuerpo')
    # barba de fuego trenzada
    ll = fuego('#ff9a2a')
    b = m.parte(ll, hueso='neck_01', malla='cuerpo', k=.012 * e, s=.03)
    c = v3(0, a.menton + .03 * e, a.cc[2] + a.cr[2] * .62)
    for i in range(13):
        x = (i - 6) * .0155
        l = .52 - abs(x) * 2.6 + .05 * (i % 2)
        o = c + v3(x * 1.05, .0, .022 - abs(x) * .55) * e
        b.tubo(o, o + v3(x * .8 + .02 * (-1) ** i, -l * .5, .075) * e, o + v3(x * .3 - .015 * (-1) ** i, -l, .045) * e, .024 * e, .002, hueso='head' if abs(i - 6) > 4 else 'neck_01')
    for x in (-.030, .030):
        m.parte(bo, hueso='neck_01', malla='cuerpo').toro(c + v3(x, -.26, .075) * e, .026 * e, .011 * e, (0, 1, .1))
    s = m.parte(ll, hueso='head', malla='cuerpo', k=.010 * e, s=.03)  # melena y cejas de brasa
    for i in range(17):
        f = np.radians(-140 + 280 * i / 16)
        d = v3(np.sin(f), 0, -np.cos(f))
        o = a.cc + v3(0, .055, -.005) * e + d * v3(a.cr[0] * .96, 1, a.cr[2] * .94)
        s.tubo(o, o + (d * .07 + v3(0, .04, -.02)) * e, o + (d * .10 + v3(0, -.20 - .08 * al.random(), -.06)) * e, .028 * e, .003 * e)
    q = a.c.ojos['l'][0]
    for x in (-1, 1):
        s.tubo(q * [x, 1, 1] + v3(-.018 * x, .022, .020) * e, q * [x, 1, 1] + v3(.012 * x, .040, .016) * e, q * [x, 1, 1] + v3(.050 * x, .038, -.012) * e, .011 * e, .002 * e)
    # corona-yunque
    k = m.parte(bo, hueso='head', malla='cuerpo', k=.003)
    c = a.cc + v3(0, .075, -.005) * e
    k.cil(c, c + v3(0, .036, 0) * e, .108 * e, .114 * e, .003).cil(c - v3(0, .1, 0) * e, c + v3(0, .1, 0) * e, .098 * e, op='-')
    for i in range(8):
        f = i * .785
        k.prisma(EMBLEMAS['martillo'](.050 * e), c + v3(.114 * np.sin(f), .078, .114 * np.cos(f)) * e, .010 * e, rot(y=np.degrees(f)), bisel=.4)
    # rueda de la creación
    o = a.pecho + v3(0, .46, -.27) * e
    r = m.parte(bo, hueso='spine_03', malla='cuerpo', k=.003)
    r.toro(o, .40 * e, .018 * e, R=rot(x=90)).toro(o, .31 * e, .010 * e, R=rot(x=90))
    for i in range(12):
        f = i * np.pi / 6
        w = v3(np.sin(f), np.cos(f), 0)
        R = base_y(w, (0, 0, 1))
        r.caja(o + w * .435 * e, v3(.036, .040, .017) * e, .005 * e, R)
        m.parte(fu, hueso='spine_03', malla='cuerpo').prisma(EMBLEMAS['rombo' if i % 2 else 'llama'](.030 * e), o + w * .355 * e, .009 * e, R, bisel=.5)
        if i % 2 == 0:
            r.caps(o + w * .31 * e, o + w * .39 * e, .010 * e, .010 * e)
    antorcha_hombro(m, a, bo, la, .15, .055, .22)
    arma_en(m, 'gran_martillo', 8, esc=1.3)
    return _m(m, 'dosmanos', brillo='#ffd878')


def olvidado():
    m, a = humano('olvidado', sexo=1, musculo=.5, peso=.12, talla=2.05, esc={'hand': 1.5, 'lowerarm': (1.2, .9), 'neck_01': (1.4, .85), 'upperarm': (1.06, .95)})
    e, al = a.e, np.random.default_rng(13)
    gr, g2 = mat('lino', '#7e7a78', sombra='#2c2a2c', luz='#c0bab4'), mat('tela', '#3a383c')
    ne = mat('liso', '#08070a', rug=.35, sucio=0)
    pa = mat('lino', '#d8cfb4', sombra='#8a7e60')
    p = m.parte(mat('piel', '#a8a2a0', sombra='#5a5658', luz='#d8d2ce'), piel='cuerpo', malla='cuerpo')
    p.cuerpo(.002 * e, .008).cuerpo(.002 * e, 'manos')
    tunica(m, a, gr, None, 1.96, .20, 1.92, .11, rag=.30, malla='cuerpo')
    esclavina(m, a, g2, None, 'cuerpo', .28, .4)
    esclavina(m, a, gr, None, 'cuerpo', .18, .35)
    # rostro borrado
    h = m.parte(mat('piel', '#c8c0ba', sombra='#8a827e', luz='#ece6e0', rel=.2), hueso='head', malla='cuerpo', k=.03 * e)
    c = a.cc
    h.elipse(c, v3(.090, .128, .102) * e).elipse(c + v3(0, -.065, .02) * e, v3(.066, .070, .075) * e)
    t = m.parte(ne, hueso='head', malla='cuerpo', k=.002)
    for i in range(9):  # garabato donde hubo una cara
        A = v3(-.064 + .012 * al.random(), .060 - .018 * i + .010 * al.random(), 0)
        B = v3(.064 - .012 * al.random(), .052 - .016 * i - .012 * al.random(), 0)
        P = [A, (A + B) / 2 + v3(0, .012 * (-1) ** i, 0), B]
        Q = curva(P, 5)
        for j in range(len(Q) - 1):
            z = lambda q: .1035 * np.sqrt(max(.05, 1 - (q[0] / .092) ** 2 - ((q[1] + .01) / .135) ** 2))
            u, v = Q[j], Q[j + 1]
            t.caps(c + v3(u[0], u[1], z(u)) * e, c + v3(v[0], v[1], z(v)) * e, .0055 * e, .0055 * e)
    capucha(m, a, g2, gr, 'cuerpo', punta=.6, honda=1.0)
    # tachones negros por todo el cuerpo
    for y, g in ((a.pecho[1] + .06 * e, 7), (a.cintura[1], -9), (a.pelvis[1] - .10 * e, 5)):
        for q in m.partes[1:3]:
            q.caja((0, y, 0), v3(.6, .020, .6) * e, .002, rot(z=g), op='p', mat=ne, rel=.002 * e)
    # hojas con nombres tachados
    for i in range(12):
        f = i * .5236 + .2
        r = .24 + .05 * al.random()
        o = v3(np.sin(f) * r * e, a.pelvis[1] + (-.05 + .10 * al.random()) * e, np.cos(f) * r * .8 * e)
        R = rot(y=np.degrees(f), x=-14, z=(al.random() - .5) * 30)
        q = m.parte(pa, piel='falda', malla='cuerpo')
        w, l = .045 * e, .16 * e
        q.prisma(poli((w, 0), (w, -l), (0, -l * 1.12), (-w, -l * .92), (-w, 0)), o, .0055 * e, R, bisel=.1)
        q.caja(o + R @ v3(0, -l * .4, .004 * e), (w * .8, l * .07, .006 * e), .001, R @ rot(z=4), op='p', mat=ne, off=.004)
        q.caja(o + R @ v3(0, -l * .68, .004 * e), (w * .7, l * .05, .006 * e), .001, R @ rot(z=-3), op='p', mat=ne, off=.004)
    franja(m, a, mat('soga', '#4a4644'), (0, a.pelvis[1] + .09 * e, 0), (0, 1, 0), .03 * e, .030, malla='cuerpo')
    cadena_(m, [a.hombro * [-.9, 1, 0] + v3(0, .02, .13) * e, a.pecho + v3(-.02, -.02, .19) * e, a.hombro * [.9, 1, 0] + v3(0, .02, .13) * e], mat('hierro', '#5a585c', sucio=1), 'spine_03', .024 * e, .008 * e)
    # lápida sin nombre a la espalda
    o = a.pecho + v3(0, .06, 0) * e
    o[2] = a.espalda(o[1]) - .10 * e
    s = m.parte(mat('sillar', '#6e6c6c', frec=.4, sucio=1), hueso='spine_03', malla='cuerpo', k=.004)
    F = poli((.19, -.32), (.19, .26), (.13, .37), (0, .42), esp=True) * e
    s.prisma(F, o, .050 * e, bisel=.2)
    s.prisma(F * .82, o - v3(0, 0, .05) * e, .012 * e, op='-')
    for i in range(3):
        s.caja(o + v3(0, .18 - .10 * i, -.05) * e, v3(.11, .022, .03) * e, .004, rot(z=3 * (-1) ** i), op='p', mat=ne)
    garras(m, a, ne, 1.2, r=.008)
    capa(m, a, g2, None, 1.9, 60, .4, malla='cuerpo', sep=.03) if False else None
    arma_en(m, 'espada', 5, esc=1.25)
    return _m(m, 'espadachin', vuela=.1)


HUMANOS = {f.__name__: f for f in (verdugo, morvath, ignarok, gemelo, gorrak, akhem, zahir, comadre, isolde, urgamok, skoll, golem_invierno, osario, malachar, viuda, valdrak, thuzgar, caedmon,
                                   bibliotecario, serafel, heraldo, nyxar, ymirion, segador, vulkanor, baluarte, belzaroth, coloso, espantajo, nevastra, luna_sangre, mercader, astado, farero, vharn, olvidado)}
