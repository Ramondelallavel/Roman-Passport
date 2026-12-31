"""Los jefes de Ardehm, segunda parte: fieras, dragones, hidras y abominaciones con esqueleto propio."""
import monstruos
from monstruos import *
from monstruos import _m, _serpiente, _dragon, _ave
from jefes3d import cadena_, llamas, pergamino


def _u(d):
    d = np.asarray(d, float)
    return d / np.linalg.norm(d)


# ───────────────────────── Bosque ─────────────────────────
def tejedora():
    m = arana('#251b36', '#b48af0', '#e6ff6a', k=1.42)
    j, al = m.j, np.random.default_rng(3)
    se = mat('tela', '#dcd4e6', sombra='#8478a0', luz='#fcfaff', frec=1.6)
    hu, se2 = mat('hueso', '#d2c6aa'), mat('venda', '#d0c8da', sombra='#7a7094', frec=1.2)
    o = j('tail_3') + v3(0, .20, -.10)
    b = m.partes[1]
    for i in range(5):  # telaraña bordada en el abdomen
        f = i * np.pi / 5
        b.plano(o, v3(np.cos(f), np.sin(f), 0), op='p', modo=2, off=.0065, mat=se, rel=.003)
    for r in (.62, .80, .94, 1.06):
        b.elipse(o + v3(0, 0, -.30), v3(.27, .245, .36) * r * 1.0, op='p', modo=2, off=.0065, mat=se, rel=.003)
    # capullos con sus víctimas
    for i, (x, y, z, g, t) in enumerate(((.17, .30, .02, 24, 1.), (-.19, .29, -.12, -28, 1.1), (.05, .37, -.22, 6, .9), (.24, .14, -.24, 62, .85), (-.25, .13, .06, -58, .9))):
        c = o + v3(x, y, z)
        R = rot(z=-g, x=70)
        q = m.parte(se2, hueso='tail_3', k=.02, s=.02)
        q.elipse(c, v3(.062, .150, .058) * t, R).elipse(c + R @ v3(0, .105, 0) * t, v3(.045, .050, .045) * t, R)
        for k in (-.09, -.03, .04, .09):
            q.toro(c + R @ v3(0, k, 0) * t, .058 * t * (1 - abs(k) * 2.4), .009, R @ v3(.2 * (-1) ** i, 1, 0))
        if i in (0, 2):
            calavera(m, c + R @ v3(0, .150, .022) * t, .040 * t, hu, 'cuerpo', 'tail_3', rot(x=-10, y=30 * (-1) ** i))
        for k in range(3):  # hilos que lo sujetan
            d = v3(np.cos(k * 2.1 + i), -.8, np.sin(k * 2.1 + i)) * .12
            m.parte(se, hueso='tail_3').caps(c, c + d, .006, .004)
    # huevos luminosos bajo el vientre
    h = m.parte(mat('limo', '#b8d86a', emite=.35, cluz='#d8ff7a', rug=.15), hueso='tail_3', k=.01, s=.02)
    for i in range(11):
        f = i * 2.4
        r = .13 * np.sqrt((i + .5) / 11)
        h.elipse(o + v3(np.cos(f) * r, -.335 + r * .3, .02 + np.sin(f) * r * 1.3), .038 + .012 * al.random())
    # corona de espinas y gemas de rocío
    c = j('head') + v3(0, .165, .0)
    k = m.parte(hu, hueso='head', k=.006, s=.02)
    k.toro(c, .085, .014, (0, 1, .15))
    for i in range(9):
        f = np.radians(-120 + 30 * i)
        d = v3(np.sin(f), 0, np.cos(f))
        l = .26 - .035 * abs(i - 4)
        k.tubo(c + d * .080, c + d * .150 + v3(0, l * .5, 0), c + d * .115 + v3(0, l, .02), .020, .002)
        m.parte(luz('#d8b0ff', .9), hueso='head').elipse(c + d * .094 + v3(0, .004, 0), .013)
    # velo de seda desde la corona
    v = m.parte(se, hueso='head', s=.03)
    v.falda(c + v3(0, .02, -.03), (.07, .06), (.24, .20), .34, .008, n=9, amp=.02, arco=112, rag=.35, ex=.55, R=rot(y=180, x=-38))
    w = m.parte(se, s=.02, k=.002)
    for i in range(7):
        x = (i - 3) / 3
        w.tubo(c + v3(x * .08, .03, -.06), c + v3(x * .20, .16, -.30), o + v3(x * .20, .30 - .06 * abs(x), .18), .0065, .0055, hueso='spine_1')
    # guadañas en las patas delanteras y espinas
    g = m.parte(mat('hueso', '#4a3a5a', luz='#a890d0'), sim=True, s=.01, k=.006)
    A, T = j('leg_a_3_l'), j('leg_a_tip_l')
    d = _u(T - A)
    g.prisma(poli((-.035, 0), (.05, .02), (.07, .20), (.02, .40), (-.02, .20)), A + d * .10, .014, base_y(d, (1, 0, 0)), hueso='leg_a_3_l', bisel=.8)
    for h_ in 'abcd':
        for i in (1, 2):
            P, Q = j(f'leg_{h_}_{i}_l'), j(f'leg_{h_}_{i + 1}_l')
            for f in (.35, .6, .85):
                q = P + (Q - P) * f
                g.tubo(q, q + v3(.01, .05, 0), q + v3(.04, .12 - .02 * i, -.02), .016, .001, hueso=f'leg_{h_}_{i}_l')
    return _m(m, 'arana', 1.05, brillo='#e6ff6a')


def lobo_alfa():
    m = bestia('lobo_alfa', 'fox', 2.6)
    lobo('#201c1f', '#5c4a48', '#ff8a2a', m=m, alfa=True)
    j, al = m.j, np.random.default_rng(2)
    co, hi, cu = luz('#ff8a2a', .95), mat('hierro', '#5a5250', sucio=1), mat('oro', '#b86a34', sombra='#4a200c', luz='#f0a468')
    pe = mat('pelambre', '#2a2426', esc=.8, luz='#7a645e', rel=.8)
    mechones(m, None, pe, [(j('spine_4') + v3(0, .03, -.05), v3(.30, .31, .32))], 52, .34, 'cuerpo', 'spine_4', abajo=(0, .05, -1), semilla=9)
    mechones(m, None, pe, [(j('spine_5') + v3(0, -.08, .02), v3(.20, .20, .18))], 24, .24, 'cuerpo', 'spine_5', abajo=(0, -1, -.3), semilla=10)
    # runas de cobre grabadas en los flancos
    p = m.partes[0]
    for z, y, e, h, t in ((.42, 1.02, 'luna', 'chest', .13), (.02, 1.06, 'garra', 'spine_2', .10), (-.36, 1.08, 'luna', 'spine_1', .085), (-.66, 1.03, 'rombo', 'hips', .075)):
        p.prisma(EMBLEMAS[e](t), (0, y, z), .5, rot(y=90), op='p', mat=co, rel=-.004)
    # collar roto con la cadena arrastrando
    c = j('spine_5') + v3(0, .0, .02)
    d = _u(j('head') - j('spine_4'))
    k = m.parte(hi, hueso='spine_5', k=.004, s=.02)
    k.toro(c, .235, .036, d, fz=1.05)
    for i in range(8):
        f = i * .785
        R = base_y(d)
        w = R @ v3(np.cos(f), 0, np.sin(f))
        k.tubo(c + w * .25, c + w * .31, c + w * .37, .024, .002)
    cadena_(m, [c + v3(.06, -.24, .03), c + v3(.09, -.40, .04), c + v3(.07, -.56, .0)], hi, 'spine_5', .040, .013)
    q = m.parte(cu, hueso='spine_5', k=.003)  # disco de la luna de cobre
    o = c + v3(-.04, -.33, .10)
    q.cil(o - v3(0, 0, .012), o + v3(0, 0, .012), .085, None, .006).prisma(EMBLEMAS['luna'](.06), o + v3(0, 0, .012), .010, op='p', mat=co, off=.006)
    # lanzas y flechas clavadas
    for x, y, z, dx, dz, l in ((.13, 1.24, .18, .35, -.5, .46), (-.15, 1.22, -.10, -.5, -.3, .40), (.10, 1.22, -.42, .3, -.7, .34), (-.10, 1.27, .34, -.25, -.6, .30)):
        a_, b_ = v3(x, y, z), v3(x, y, z) + _u((dx, 1., dz)) * l
        h = 'chest' if z > .1 else 'spine_2' if z > -.3 else 'spine_1'
        m.parte(mat('madera'), hueso=h).caps(a_, b_, .013, .012)
        m.parte(mat('pluma', '#9a2a22'), hueso=h).prisma(poli((.03, 0), (.034, .09), (0, .12), esp=True), b_ - _u((dx, 1., dz)) * .10, .006, base_y((dx, 1., dz)))
    # colmillos de sable
    R = marco(j('head_tip') - j('head') + v3(0, .02, 0))
    g = lambda *x: j('head') + v3(0, .02, .02) + R @ (v3(*x) * .52)
    t = m.parte(mat('hueso', '#e8dcc0'), hueso='head', s=.01)
    for s in (-1, 1):
        t.tubo(g(.10 * s, -.07, .74), g(.115 * s, -.22, .80), g(.10 * s, -.40, .70), .034, .002)
        m.parte(mat('piel', '#7a4a44'), hueso='head').caps(g(.15 * s, .24, .34), g(.20 * s, .0, .52), .010, .006)
    return _m(m, 'lobo', .74, brillo='#ff8a2a')


# ───────────────────────── Montañas ─────────────────────────
def kragh():
    m = bestia('kragh', 'kaiju', 2.4)
    m.fino = 300
    j, al = m.j, np.random.default_rng(6)
    pi = mat('escama', '#5c4e42', esc=1.1, rel=1.2, sombra='#261e18', luz='#9a8468')
    ro = mat('roca', '#6a625a', esc=.5, luz='#a89c8c')
    ve = mat('lava', '#5a4630', cluz='#ffc23a', brillo=1.1, esc=.7, rel=.6)
    or_ = mat('cristal', '#f0b83a', emite=.30, cluz='#ffdc7a', rug=.15, metal=.4)
    ga = mat('hueso', '#3a322c', luz='#8a7a68')
    # tronco
    p = m.parte(pi, k=.10, s=.09)
    H = ['hips', 'spine_1', 'spine_2', 'spine_3', 'spine_4', 'spine_5']
    P = [j('hips') + v3(0, .02, .02), j('spine_1'), j('spine_2'), j('spine_3') - v3(0, .02, 0), j('spine_4') + v3(0, -.02, .02), j('spine_5') + v3(0, -.02, .04), j('head') + v3(0, -.03, .04)]
    cadena(p, P, [.33, .39, .43, .42, .34, .27, .25], H)
    p.elipse(j('stomach') + v3(0, .05, .22), v3(.37, .38, .36), hueso='spine_1')
    p.elipse(j('stomach') + v3(0, .02, .42), v3(.30, .42, .26), op='p', mat=ve, rel=-.004, bl=.02, hueso='spine_1').elipse(j('spine_3') + v3(0, -.05, .34), v3(.26, .32, .2), op='p', mat=ve, rel=-.004, bl=.02)
    # extremidades
    q = m.parte(pi, k=.06, s=.06, sim=True)
    J = lambda *h: [j(x + '_l') for x in h]
    cadena(q, [j('back_leg_upper_l') + v3(-.05, .04, .0), *J('back_leg_lower', 'back_leg_ankle', 'back_leg_foot', 'back_leg_toe_1')], [.27, .195, .135, .125, .115], ['back_leg_upper_l', 'back_leg_lower_l', 'back_leg_ankle_l', 'back_leg_foot_l'])
    cadena(q, [j('front_leg_shoulder_l') + v3(.05, .0, -.05), *J('front_leg_upper', 'front_leg_lower', 'hand')], [.24, .205, .165, .165], ['front_leg_shoulder_l', 'front_leg_upper_l', 'front_leg_lower_l'])
    q.elipse(j('hand_l') + v3(.05, .0, .01), v3(.13, .10, .15), hueso='hand_l')
    g = m.parte(ga, sim=True, s=.01, k=.01)
    for h, o, d in (('index_1_l', j('index_1_l'), v3(.9, -.05, .35)), ('index_1_l', (j('index_1_l') + j('pinky_1_l')) / 2, v3(1., 0, .02)), ('pinky_1_l', j('pinky_1_l'), v3(.9, -.05, -.35)), ('thumb_2_l', j('thumb_1_l') + v3(.02, -.02, .05), v3(.55, -.5, .7))):  # picos de excavar
        d = _u(d)
        q.caps(j('hand_l') + v3(.06, 0, 0), o + d * .05, .075, .066, hueso=h)
        g.tubo(o + d * .02, o + d * .19 + v3(0, .05, 0), o + d * .36 - v3(0, .07, 0), .062, .004, hueso=h)
    F = j('back_leg_toe_1_l')
    for i in range(3):
        d = v3((i - 1) * .55, 0, 1.)
        d = _u(d)
        q.caps(F, F + d * .13 - v3(0, .02, 0), .095, .060, hueso='back_leg_toe_1_l')
        g.tubo(F + d * .13, F + d * .24 + v3(0, .02, 0), F + d * .32 - v3(0, .055, 0), .050, .003, hueso='back_leg_toe_1_l')
    # cola
    T = ['tail_1', 'tail_2', 'tail_3', 'tail_4', 'tail_5']
    Q = [j('hips') - v3(0, .06, .04)] + [j(f'tail_{i}') for i in range(2, 6)] + [j('tail_tip')]
    cadena(p, Q, [.31, .245, .185, .135, .090, .030], T)
    # placas de roca del lomo y vetas de oro cristalizado
    r = m.parte(ro, k=.02, s=.03)
    L = [(P[i], P[i + 1], H[i], [.33, .39, .43, .42, .34, .27][i]) for i in range(6)] + [(Q[i], Q[i + 1], T[i], [.31, .245, .185, .135, .09][i]) for i in range(5)]
    for n, (a_, b_, h, R_) in enumerate(L):
        d = _u(b_ - a_) * (1 if n < 6 else -1)
        at = np.cross(np.cross(d, v3(0, .55, -1) if n < 6 else v3(0, 1, 0)), d)
        at = _u(at)
        B = base_y(d, at)
        for f in (.25, .75):
            c = a_ + (b_ - a_) * f
            r.caja(c + at * R_ * .92, (R_ * .42, .080 + .02 * al.random(), R_ * .26), R_ * .10, B @ rot(z=(al.random() - .5) * 24), hueso=h)
            for s in (-1, 1):
                w = B @ rot(y=52 * s)
                r.caja(c + w @ v3(0, 0, 1) * R_ * .93, (R_ * .30, .070 + .03 * al.random(), R_ * .20), R_ * .08, w @ rot(z=(al.random() - .5) * 40), hueso=h)
        if n in (1, 2, 3, 4, 6, 7):
            c = a_ + (b_ - a_) * .5
            cristales(m, or_, c + at * R_ * 1.02 + v3((-1) ** n * .06, 0, 0), .20 + .42 * R_ * (1 if n < 6 else .6), 6, 'cuerpo', h, at + v3((-1) ** n * .2, 0, 0), semilla=n + 3)
    rs = m.parte(ro, k=.02, s=.03, sim=True)
    for h, c, t in (('front_leg_upper_l', j('front_leg_upper_l') + v3(.02, .19, 0), .15), ('front_leg_lower_l', j('front_leg_lower_l') + v3(.06, .16, 0), .11), ('back_leg_upper_l', j('back_leg_upper_l') + v3(.20, -.02, .02), .16), ('back_leg_lower_l', j('back_leg_lower_l') + v3(.10, .02, .13), .10)):
        rs.caja(c, v3(1, .55, .95) * t, t * .3, rot(y=30, z=-20 if 'back' in h else 6), hueso=h)
    cristales(m, or_, j('front_leg_upper_l') + v3(.02, .27, -.02), .30, 5, 'cuerpo', 'front_leg_upper_l', (.2, 1, -.3), sim=True)
    # cabeza: una boca con patas
    o = j('head') + v3(0, .0, .02)
    R = marco((0, -.16, 1))
    G = lambda *x: o + R @ v3(*x)
    h = m.parte(pi, k=.05, hueso='head', s=.04)
    h.elipse(G(0, .10, .02), v3(.30, .20, .30), R).caps(G(0, .06, .10), G(0, .04, .46), .245, .185, .72, R @ v3(0, 1, 0))
    h.elipse(G(0, -.075, .30), v3(.215, .10, .34), R, op='-', k=.03, mat=mat('lava', '#5a1c10', cluz='#ffb03a', brillo=1.3, esc=.4, emite=.25))
    for s in (-1, 1):
        h.tubo(G(.08 * s, .185, .36), G(.17 * s, .235, .22), G(.27 * s, .19, .0), .052, .040)
        h.elipse(G(.155 * s, .125, .33), v3(.050, .034, .05), R, op='-', k=.01, mat=mat('liso', '#120a06'))
        h.elipse(G(.05 * s, .10, .60), v3(.022, .018, .04), R, op='-', k=.01, mat=mat('liso', '#120a06'))
        r.tubo(G(.20 * s, .20, .02), G(.42 * s, .34, -.08), G(.40 * s, .60, .12), .090, .008, hueso='head').tubo(G(.24 * s, .10, -.02), G(.46 * s, .12, -.10), G(.50 * s, .20, .10), .055, .006, hueso='head')
    m.parte(luz('#ffd23a', 1.), hueso='head', sim=True).elipse(G(.158, .128, .315), v3(.032, .020, .03), R)
    k = m.parte(pi, k=.05, hueso='mouth', s=.04)
    k.caps(G(0, -.20, .02), G(0, -.225, .47), .235, .165, .55, R @ v3(0, 1, 0)).caps(G(0, -.13, .10), G(0, -.15, .45), .175, .125, .5, R @ v3(0, 1, 0), op='-', k=.03, mat=mat('lava', '#5a1c10', cluz='#ffb03a', brillo=1.3, esc=.4, emite=.3))
    t = m.parte(mat('cristal', '#ffe0a0', emite=.12, cluz='#fff0c0', luz='#fff4d8'), s=.01)
    for i in range(7):
        f = np.radians(-78 + 26 * i)
        c, dz = v3(np.sin(f) * .185, 0, .28 + np.cos(f) * .27), .065 + .05 * ((i * 5) % 3) / 2
        t.tubo(G(*(c + v3(0, .02, 0))), G(*(c + v3(0, -.03, .012))), G(*(c + v3(0, -.03 - dz, 0))), .030, .002, hueso='head')
        c = v3(np.sin(f * .93) * .165, -.17, .26 + np.cos(f) * .25)
        t.tubo(G(*c), G(*(c + v3(0, .04, .015))), G(*(c + v3(0, .06 + dz, .0))), .028, .002, hueso='mouth')
    m.parte(luz('#ffb02a', .9), hueso='mouth').elipse(G(0, -.13, .10), v3(.12, .06, .13), R)
    # restos de sus comidas: raíles, un farol y una vagoneta aplastada
    z = m.parte(mat('hierro', '#7a5a44', sucio=1), k=.004, s=.02)
    c = j('spine_2') + v3(-.26, .20, -.30)
    B = rot(z=28, x=-34, y=20)
    z.caja(c, v3(.11, .07, .15), .012, B, hueso='spine_2').caja(c + B @ v3(0, .05, 0), v3(.092, .07, .13), .01, B, op='-').toro(c + B @ v3(-.11, -.07, .08), .045, .014, B @ v3(1, 0, 0), hueso='spine_2').toro(c + B @ v3(-.11, -.07, -.08), .045, .014, B @ v3(1, 0, 0), hueso='spine_2')
    z.caps(j('tail_2') + v3(.1, .22, .12), j('tail_2') + v3(.30, .46, -.06), .016, .016, hueso='tail_2')
    return _m(m, 'titan_fiera', 1.0, brillo='#ffc23a')


# ───────────────────────── Desierto ─────────────────────────
def nahasha():
    bo = mat('oro', '#d8a63c')
    m = _serpiente('nahasha', '#1d3f74', '#e6cc86', '#ff4a3a', capucha_=False, gr=1.28, L=1.8, patron_=bo)
    m.fino = 260
    j = m.j
    es, ve = mat('escama', '#1d3f74', frec=1.3, rel=.6), mat('escama', '#e6cc86', frec=1., rel=.4)
    ro, tu = luz('#ff3a4a', .9), luz('#3affd8', .75)
    # capucha inmensa con ojos falsos
    q = m.parte(es, k=.04, s=.05, hueso='neck')
    c = j('neck') + v3(0, .015, -.14)
    q.elipse(c, v3(.36, .045, .30)).elipse(c + v3(0, .0, -.20), v3(.24, .06, .24))
    q.elipse(c + v3(0, -.05, -.02), v3(.27, .05, .26), op='p', mat=ve, rel=.002)
    for s in (-1, 1):
        o = c + v3(.17 * s, .03, .0)
        q.cil(o - v3(0, .1, 0), o + v3(0, .1, 0), .085, op='p', mat=bo, rel=.004).cil(o - v3(0, .1, 0), o + v3(0, .1, 0), .062, op='p', mat=mat('liso', '#120c18'), rel=.002)
        m.parte(ro, hueso='neck').elipse(o + v3(0, .018, 0), v3(.030, .016, .045))
        for i in range(5):  # joyas del borde
            f = np.radians(-30 + 34 * i)
            w = c + v3(np.cos(f) * .345 * s, .0, np.sin(f) * .285)
            m.parte([tu, bo][i % 2], hueso='neck').elipse(w, .024)
    # joyería sobre el cuerpo
    T = [f'tail{i:02d}' for i in range(1, 21)]
    for i in (1, 3, 5, 8, 11, 14, 17):
        a_, b_ = j(T[i - 1]), j(T[i])
        d = _u(b_ - a_)
        r = (.095 + .025 * np.sin(np.pi * min(1, i / 9))) * (1 if i < 9 else max(.10, 1 - ((i - 9) / 11.5) ** 1.3)) * 1.28
        k = m.parte(bo, hueso=T[i - 1], k=.003)
        k.cil(a_ - d * .022, a_ + d * .022, r * 1.10, None, .008)
        for s in (-1, 1):
            k.toro(a_ + d * .026 * s, r * 1.12, .010, d)
        for f in range(-1, 2):
            g = np.radians(45 * f)
            m.parte([ro, tu][(i + f) % 2], hueso=T[i - 1]).elipse(a_ + v3(np.sin(g), np.cos(g), 0) * r * 1.12, v3(.020, .012, .018))
        if i < 6:  # colgantes
            for s in (-1, 1):
                w = a_ + v3(s * r * .98, -r * .5, 0)
                k.tubo(w, w - v3(0, .03, 0), w - v3(0, .06, 0), .006, .006).elipse(w - v3(0, .080, 0), v3(.016, .026, .016))
    R = base_y((0, .30, -1))
    e = j('tail_tip')
    z = m.parte(bo, hueso='tail20', k=.004)  # cascabel de oro
    for i in range(5):
        z.elipse(e + v3(0, .012 * i, -.055 * i), v3(.062 - .007 * i, .036 - .003 * i, .062 - .007 * i), R)
    # cabeza y corona
    g = cabeza_dragon(m, j('head') + v3(0, .02, .0), .34, es.de(frec=2.4, rel=.3), ve.de(frec=2.4, rel=.2), '#ff4a2a', cuernos='ninguno', hueso='head', boca='mouth', puas=False, hocico=.85, cuerno=bo)
    k = m.parte(bo, hueso='head', k=.004)
    for i in range(7):
        f = np.radians(-72 + 24 * i)
        o = g(np.sin(f) * .34, .32 + .06 * np.cos(f), -.10 + .10 * np.cos(f))
        l = .22 - .035 * abs(i - 3)
        k.prisma(poli((.024, 0), (.030, l * .4), (0, l), esp=True), o - v3(0, .02, 0), .010, base_y(v3(np.sin(f) * .5, 1, -.25)), bisel=.7)
    k.toro(g(0, .34, -.05), .115, .014, (0, 1, .15), fz=.9)
    m.parte(tu, hueso='head').elipse(g(0, .42, .20), v3(.022, .034, .018))
    d = m.parte(mat('hueso', '#f0e6cc'), hueso='head', s=.01)
    for s in (-1, 1):
        d.tubo(g(.085 * s, -.05, .74), g(.095 * s, -.26, .80), g(.075 * s, -.48, .66), .016, .001)
    n = m.parte(mat('piel', '#8a1a2a', rug=.3), hueso='mouth', s=.01)
    n.tubo(g(0, -.12, .5), g(0, -.10, 1.0), g(0, -.16, 1.25), .012, .008)
    for s in (-1, 1):
        n.tubo(g(0, -.16, 1.25), g(.03 * s, -.17, 1.36), g(.09 * s, -.13, 1.45), .007, .001)
    return _m(m, 'serpiente', .95, brillo='#3affd8')


def sekhara():
    m, a = humano('sekhara', sexo=0, musculo=.65, peso=.3, talla=1.92, esc={'hand': 1.2, 'neck_01': (1.15, .95), 'lowerarm': (1.06, 1.)})
    m.oculta_en_cuerpo = False
    m.fino = 300
    e, r, P = a.e * .74, m.rig, a.pelvis  # el escorpión, algo menor que su reina
    q, d = mat('quitina', '#8a5a24', frec=.7, rel=1.2, sombra='#3a1e0c', luz='#e0b060'), mat('quitina', '#3c2418', frec=.9, rel=1.)
    bo, ro = mat('oro', '#e0ae44'), luz('#ff4a2a', .95)
    lv = mat('lava', '#4a1c10', frec=1.2, cluz='#ff8a2a', emite=.30)
    X = lambda *x: P + v3(0, -.03, 0) + v3(*x) * e
    # huesos del cuerpo de escorpión, colgados de la pelvis
    r.anade('esc_torax', 'pelvis', X(0, -.26, -.12), (0, 0, 1))
    r.anade('esc_abd_1', 'esc_torax', X(0, -.24, -.50), (0, 0, -1))
    r.anade('esc_abd_2', 'esc_abd_1', X(0, -.20, -.88), (0, 0, -1))
    A = [X(0, -.12, -1.18), X(0, .22, -1.48), X(0, .74, -1.60), X(0, 1.26, -1.42), X(0, 1.58, -1.02), X(0, 1.54, -.56)]
    for i in range(5):
        r.anade(f'aguijon_{i + 1}', f'aguijon_{i}' if i else 'esc_abd_2', A[i], A[i + 1] - A[i])
    PZ = [X(.24, -.24, .14), X(.74, -.02, .46), X(.66, -.10, 1.04)]
    LG = {}
    y0 = -(P[1] - .03) / e + .02
    for k, (z, an, l) in enumerate(((.10, 34, 1.), (-.12, 8, 1.06), (-.36, -20, 1.08), (-.60, -46, 1.10))):
        f = np.radians(an)
        w = v3(np.cos(f), 0, np.sin(f))
        LG['abcd'[k]] = [X(*(v3(.22, -.28, z)))] + [X(*(v3(.22, 0, z) + w * u * l + v3(0, y, 0))) for u, y in ((.62, .16), (1.00, -.40), (1.18, y0))]
    for s, l in ((1, 'l'), (-1, 'r')):
        S = v3(s, 1, 1)
        for i in range(3):
            r.anade(f'pinza_{i + 1}_{l}', f'pinza_{i}_{l}' if i else 'esc_torax', PZ[i] * S, (s, 0, .3) if i == 0 else (0, 0, 1))
        for k, Q in LG.items():
            for i in range(3):
                r.anade(f'leg_{k}_{i + 1}_{l}', f'leg_{k}_{i}_{l}' if i else 'esc_torax', Q[i] * S, (Q[i + 1] - Q[i]) * S)
    m.meta['extra'] = 'escorpion'
    # cuerpo blindado
    b = m.parte(q, k=.025 * e, s=.05 * e)
    b.elipse(X(0, -.27, -.04), v3(.33, .19, .34) * e, hueso='esc_torax')
    for i in range(6):
        z = -.28 - .16 * i
        b.elipse(X(0, -.25 + .012 * i, z), v3(.36 - .030 * i, .19 - .012 * i, .125) * e, rot(x=-10), hueso=['esc_torax', 'esc_abd_1', 'esc_abd_1', 'esc_abd_2', 'esc_abd_2', 'esc_abd_2'][i])
    for i in range(6):  # cantos dorados
        z = -.28 - .16 * i
        b.elipse(X(0, -.25 + .012 * i, z - .05), v3(.36 - .030 * i, .19 - .012 * i, .125) * e, rot(x=-10), op='p', modo=2, off=.010 * e, mat=bo, rel=.003)
    v = m.parte(lv, k=.03 * e, s=.05 * e)
    v.caps(X(0, -.32, .10), X(0, -.27, -1.12), .21 * e, .10 * e, hueso='esc_abd_1')
    t = m.parte(q, k=.012 * e, s=.04 * e)
    for i in range(5):
        for f in (.25, .75):
            t.elipse(A[i] + (A[i + 1] - A[i]) * f, v3(.150, .135, .118) * (1 - .07 * i) * e, base_y(A[i + 1] - A[i]), hueso=f'aguijon_{i + 1}')
        v.caps(A[i], A[i + 1], .092 * e, .080 * e, hueso=f'aguijon_{i + 1}')
        m.parte(bo, hueso=f'aguijon_{i + 1}').toro(A[i] + (A[i + 1] - A[i]) * .5, .115 * (1 - .07 * i) * e, .014 * e, A[i + 1] - A[i])
    t.elipse(A[5] + v3(0, .02, .04) * e, v3(.14, .14, .175) * e, hueso='aguijon_5')
    m.parte(mat('lava', '#ff7a2a', emite=.8, cluz='#ffb04a', frec=1.5), hueso='aguijon_5').tubo(A[5] + v3(0, .04, .13) * e, A[5] + v3(0, .02, .42) * e, A[5] + v3(0, -.36, .42) * e, .075 * e, .002)
    p = m.parte(q, k=.02 * e, s=.04 * e, sim=True)  # pinzas
    cadena(p, [PZ[0], (PZ[0] + PZ[1]) / 2 + v3(.02, .07, 0) * e, PZ[1]], [.10 * e, .105 * e, .095 * e], ['pinza_1_l', 'pinza_1_l'])
    W = PZ[2]
    p.caps(PZ[1], W - v3(0, 0, .26) * e, .10 * e, .13 * e, hueso='pinza_2_l').elipse(W - v3(0, 0, .15) * e, v3(.21, .155, .24) * e, hueso='pinza_2_l')
    p.tubo(W + v3(.10, 0, -.06) * e, W + v3(.22, .0, .22) * e, W + v3(.0, 0, .50) * e, .105 * e, .006 * e, hueso='pinza_2_l').tubo(W + v3(-.11, 0, -.04) * e, W + v3(-.21, .0, .20) * e, W + v3(-.05, 0, .45) * e, .080 * e, .005 * e, hueso='pinza_3_l')
    p.elipse(W - v3(0, 0, .15) * e, v3(.21, .155, .24) * e, op='p', modo=2, off=.002 * e, mat=bo)
    m.parte(bo, sim=True, hueso='pinza_2_l').toro(W - v3(0, 0, .33) * e, .125 * e, .022 * e, (0, 0, 1)).prisma(EMBLEMAS['sol'](.085 * e), W + v3(0, .150, -.13) * e, .012 * e, rot(x=-90), bisel=.5)
    l = m.parte(d, k=.02 * e, s=.03 * e, sim=True)
    for k, Q in LG.items():
        cadena(l, Q, [.082 * e, .072 * e, .050 * e, .010 * e], [f'leg_{k}_{i}_l' for i in (1, 2, 3)])
        l.elipse(Q[1], .078 * e, hueso=f'leg_{k}_2_l').elipse(Q[2], .054 * e, hueso=f'leg_{k}_3_l')
        m.parte(bo, sim=True, hueso=f'leg_{k}_2_l').toro(Q[1] + (Q[2] - Q[1]) * .25, .072 * e, .012 * e, Q[2] - Q[1])
    # torso de reina
    e = a.e
    corte = (0, P[1] - .035 * e, 0)
    s = piel(m, a, mat('piel', '#a86c44', sombra='#4e2a18', luz='#e0a878'), malla='cuerpo')
    s.plano(corte, (0, -1, 0), op='&')
    ojos_luz(m, a, '#ffb03a', 1.1)
    labios(m, s, a, '#8a2a22')
    k = m.parte(q, piel='cuerpo', malla='cuerpo', k=.03 * e)  # caderas que se vuelven caparazón
    k.cuerpo(.022 * e, .02).plano((0, P[1] + .05 * e, 0), (0, 1, 0), op='&').plano((0, P[1] - .16 * e, 0), (0, -1, 0), op='&')
    b.elipse(P + v3(0, -.10, -.02) * e, v3(.19, .16, .16) * e, hueso='pelvis', k=.08 * e)
    coraza(m, a, bo, mat('oro', '#f0cc7a'), 'pectoral', 'sol', ro, malla='cuerpo', lamas=0, off=.016)
    c1 = m.parte(bo, piel='cuerpo', malla='cuerpo')  # collar de varias vueltas
    yc = a.cuello[1]
    c1.cuerpo(.022 * e, .012).cil((0, yc - .20 * e, 0), (0, yc + .01 * e, 0), .20 * e, .17 * e, op='&').cil((0, yc - .4 * e, a.cuello[2]), (0, yc + .3 * e, a.cuello[2]), .070 * e, op='-')
    for i in range(3):
        c1.toro((0, yc - .10 * e, a.cuello[2]), (.095 + .028 * i) * e, .008 * e, fy=40, op='p', mat=[mat('tela', '#7a1e1a'), luz('#36d8c8', .3)][i % 2], rel=.002 * e)
    cinturon(m, a, bo, bo, .06, forma='sol', gema=ro, malla='cuerpo', off=.03)
    faldon(m, a, mat('tela', '#7a1e1a'), bo, .10, .34, atras=False, emblema='sol', malla='cuerpo', off=.06)
    for t0 in (.45, .95):  # brazaletes
        c2, r2 = a.brazo(t0)
        z = m.parte(bo, piel='cuerpo', malla='cuerpo', sim=True)
        z.cuerpo(.013 * e, .008).caja(c2, v3(.022, .2, .2) * e, .004, op='&')
    brazales(m, a, bo, mat('oro', '#f0cc7a'), 'placas', 'cuerpo', 'aleta', ro)
    hombreras(m, a, 'placas', q, bo, 'pinchos', 1.1, 'cuerpo', gema=ro)
    pelo(m, a, mat('pelo', '#17100e', luz='#4a342a'), 'largo', 'cuerpo')
    # corona con el escorpión real
    o = a.cc + v3(0, .070, -.005) * e
    k = m.parte(bo, hueso='head', malla='cuerpo', k=.003)
    k.cil(o, o + v3(0, .045, 0) * e, .108 * e, .120 * e, .003).cil(o - v3(0, .1, 0) * e, o + v3(0, .12, 0) * e, .098 * e, .106 * e, op='-')
    for i in range(9):
        f = np.radians(-100 + 25 * i)
        l_ = (.20 - .025 * abs(i - 4)) * e
        k.prisma(poli((.014 * e, 0), (.018 * e, l_ * .4), (0, l_), esp=True), o + v3(.114 * np.sin(f), .035, .114 * np.cos(f)) * e, .007 * e, base_y((np.sin(f) * .35, 1, np.cos(f) * .25), (np.sin(f), 0, np.cos(f))), bisel=.7)
    k.toro(o + v3(0, .19, .085) * e, .042 * e, .011 * e, (0, 0, 1), arco=140)
    m.parte(ro, hueso='head', malla='cuerpo').elipse(o + v3(0, .19, .088) * e, .024 * e)
    capa(m, a, mat('tela', '#7a1e1a'), bo, 1.15, 52, .10, malla='cuerpo', sep=.04)
    arma_en(m, 'espada', 2, esc=1.15)
    arma_en(m, 'espada', 2, 'hand_l', esc=1.15)
    return _m(m, 'reina_escorpion', 1., brillo='#ff8a2a')


# ───────────────────────── Pantanos ─────────────────────────
def gorbag():
    m = sapo(True)
    al = np.random.default_rng(8)
    m.nombre = 'gorbag'
    li, ho = mat('limo', '#4e6a34', rug=.3), mat('pluma', '#4e7a3a', esc=.8)
    w = m.parte(li, k=.01, s=.03, hueso='cabeza')  # algas en la corona y las comisuras
    for i in range(9):
        f = np.radians(-150 + 37 * i)
        o = v3(.30 * np.sin(f), .98, .06 + .30 * np.cos(f))
        w.tubo(o, o + v3(.05 * np.sin(f), -.08, .05 * np.cos(f)), o + v3(.07 * np.sin(f), -.20 - .10 * al.random(), .07 * np.cos(f)), .020, .005)
    n = m.parte(ho, hueso='cuerpo', s=.02, k=.004)  # nenúfares en el lomo
    for x, z, t in ((.24, -.50, .15), (-.20, -.62, .13), (.02, -.72, .11)):
        y = .56 + .42 * np.sqrt(max(.05, 1 - (x / .52) ** 2 - ((z + .12) / .62) ** 2))
        d = _u(v3(x / .27, (y - .56) / .19, (z + .12) / .31))
        B = base_y(d)
        n.cil(v3(x, y, z) + d * .035, v3(x, y, z) + d * .050, t, None, .006)
        fl = m.parte(mat('pluma', '#e8a8c8', luz='#fff0f6', esc=.7), hueso='cuerpo', k=.002)
        for i in range(7):
            f = i * .8976
            fl.prisma(EMBLEMAS['hoja'](t * .62), v3(x, y, z) + d * .055 + B @ v3(np.cos(f), .55, np.sin(f)) * t * .28, .006, base_y(B @ v3(np.cos(f), .8, np.sin(f))), bisel=.4)
        m.parte(luz('#ffe07a', .8), hueso='cuerpo').elipse(v3(x, y, z) + d * .075, t * .17)
    # cetro: un farol de pantano, y la corona de un rival a medio tragar
    b = m.parte(mat('oro', '#c8983a', sucio=.8), hueso='mandibula', k=.003)
    o = v3(.27, .545, .60)
    b.cil(o, o + v3(.01, .05, .005), .075, .085, .006, op='+').cil(o - v3(0, .1, 0), o + v3(.01, .1, .0), .062, .070, op='-')
    for i in range(6):
        f = i * 1.047
        b.prisma(poli((.022, 0), (0, .06), esp=True), o + v3(.080 * np.sin(f), .045, .080 * np.cos(f)), .006, rot(y=np.degrees(f)), bisel=.5)
    return _m(m, 'sapo', 1., brillo='#ffe03a')


def rig_leviatan():
    h = [('raiz', None, (0, 0, 0)), ('cola_1', 'raiz', (0, .34, -.30)), ('cola_2', 'cola_1', (.62, .30, -.82)), ('cola_3', 'cola_2', (.30, .24, -1.52)), ('cola_4', 'cola_3', (-.58, .19, -1.60)), ('cola_5', 'cola_4', (-1.10, .14, -.92)),
         ('cuello_1', 'raiz', (0, .36, -.05)), ('cuello_2', 'cuello_1', (0, .95, -.34)), ('cuello_3', 'cuello_2', (0, 1.52, -.38)), ('cuello_4', 'cuello_3', (0, 2.02, -.12)), ('cuello_5', 'cuello_4', (0, 2.32, .26)),
         ('cabeza', 'cuello_5', (0, 2.40, .60)), ('mandibula', 'cabeza', (0, 2.18, .62)), ('senuelo_1', 'cabeza', (0, 2.84, .72)), ('senuelo_2', 'senuelo_1', (0, 3.18, 1.02)), ('senuelo_3', 'senuelo_2', (0, 3.14, 1.46)), ('aleta_l', 'cuello_3', (.36, 1.48, -.22))]
    return rig_nuevo('leviatan', h)


def leviatan():
    m = Modelo('leviatan', rig=rig_leviatan(), L=2.6)
    m.meta = {'rig': 'leviatan', 'marcha': 1}
    m.fino = 340
    j, al = m.j, np.random.default_rng(4)
    pi = mat('limo', '#2e4644', frec=.6, sombra='#0c1818', luz='#7aa898', rug=.25)
    vi = mat('piel', '#9a9a74', frec=.8, rel=2, rug=.35, sombra='#4a4a34')
    me = mat('piel', '#7a2f4a', frec=.9, rel=3, sombra='#2a0c1a', luz='#c86a7a', rug=.5)
    hu, lu = mat('hueso', '#e0d8b8'), luz('#7affe0', 1.)
    N = [j(f'cuello_{i}') for i in range(1, 6)] + [j('cabeza')]
    R = [.46, .44, .41, .38, .37, .40]
    p = m.parte(pi, k=.10, s=.10)
    cadena(p, N, R, [f'cuello_{i}' for i in range(1, 6)])
    C = [j('cuello_1') - v3(0, .05, .05), j('cola_1')] + [j(f'cola_{i}') for i in range(2, 6)] + [v3(-1.18, .08, -.10)]
    q = m.parte(pi, k=.05, s=.09)
    P = curva(C, 3)
    H = [f'cola_{max(1, min(5, int(i / 3)))}' for i in range(len(P) - 1)]
    rr = [.45 * (1 - (i / (len(P) - 1)) ** 1.6 * .84) for i in range(len(P))]
    cadena(q, P, rr, H)
    for i in range(5):  # vientre claro
        a_, b_ = N[i], N[i + 1]
        d = _u(b_ - a_)
        w = _u(np.cross(v3(1, 0, 0), d))
        w = w if w[2] > 0 else -w
        p.caps(a_ + w * R[i] * .62, b_ + w * R[i + 1] * .62, R[i] * .78, R[i + 1] * .78, op='p', off=.01, mat=vi, rel=.004)
        for f in (.2, .5, .8):  # anillos del vientre
            p.plano(a_ + (b_ - a_) * f, d, op='p', modo=2, off=.012, rel=-.008)
    # cresta dorsal
    c = m.parte(me, k=.004, s=.05)
    es = m.parte(hu.de(color='#6a5a44'), k=.004, s=.03)
    L = [(N[i], N[i + 1], f'cuello_{i + 1}', R[i]) for i in range(5)] + [(P[i], P[i + 1], H[i], rr[i]) for i in range(2, len(P) - 1)]
    for n, (a_, b_, h, r) in enumerate(L):
        d = _u(b_ - a_)
        up = np.cross(np.cross(d, v3(0, .35, -1) if n < 5 else v3(0, 1, 0)), d)
        up = _u(up)
        l = np.linalg.norm(b_ - a_)
        t = (.34 + .55 * r) * (1.1 if n < 5 else .75)
        c.prisma(poli((-l * .06, r * .7), (l * 1.04, r * .7), (l * .95, r + t * .72), (l * .62, r + t * .60), (l * .46, r + t), (l * .14, r + t * .62), (-l * .02, r + t * .80)), a_, .014, np.stack([d, up, np.cross(d, up)], 1), hueso=h)
        for f, k in ((.46, 1.), (.95, .72), (0., .80)):
            o = a_ + d * l * f
            es.tubo(o + up * r * .8, o + up * (r + t * k * .5) + d * .01, o + up * (r + t * k * 1.06) - d * .03, .024, .004, hueso=h)
    al_ = m.parte(me, k=.004, sim=True, s=.04, hueso='aleta_l')  # aletas pectorales
    o = j('aleta_l')
    B = np.stack([_u((.8, .25, -.55)), _u((-.2, .95, .1)), _u((.5, .05, .8))], 1)
    al_.prisma(poli((0, .12), (.40, .46), (.52, .22), (.72, .20), (.66, -.04), (.78, -.18), (.52, -.26), (.44, -.48), (.0, -.14)), o, .016, B)
    for x, y in ((.40, .46), (.72, .20), (.78, -.18), (.44, -.48)):
        es.tubo(o, o + B @ v3(x * .5, y * .4, 0), o + B @ v3(x * 1.03, y * 1.03, 0), .032, .005, hueso='aleta_l', sim=True)
    # cabeza abisal: casi todo boca
    o = j('cabeza')
    Rk = marco((0, -.10, 1))
    G = lambda *x: o + Rk @ v3(*x)
    bo = mat('lava', '#3a1424', cluz='#7affe0', brillo=.9, esc=.5, rel=.5, sombra='#14060e')
    k = m.parte(pi, k=.08, hueso='cabeza', s=.05)
    k.elipse(G(0, .12, .10), v3(.47, .36, .52), Rk).caps(G(0, .15, .25), G(0, .02, .74), .34, .20, .72, Rk @ v3(0, 1, 0))
    k.elipse(G(0, -.20, .46), v3(.36, .20, .56), Rk, op='-', k=.05, mat=bo)
    b = m.parte(pi, k=.08, hueso='mandibula', s=.05)
    b.caps(G(0, -.36, .02), G(0, -.40, .74), .42, .28, .62, Rk @ v3(0, 1, 0)).elipse(G(0, -.24, .46), v3(.35, .16, .50), Rk, op='-', k=.05, mat=bo)
    b.caps(G(0, -.50, .10), G(0, -.52, .66), .33, .22, .6, Rk @ v3(0, 1, 0), op='p', off=.01, mat=vi)
    for s in (-1, 1):
        k.tubo(G(.14 * s, .34, .55), G(.30 * s, .42, .30), G(.42 * s, .28, -.05), .070, .05)
        k.elipse(G(.300 * s, .235, .43), v3(.085, .075, .08), Rk, op='-', k=.02, mat=mat('liso', '#060c0c'))
        for i in range(4):  # branquias
            f = i * .10
            k.caps(G((.44 - .02 * i) * s, .10, -.10 - f), G((.42 - .02 * i) * s, -.18, -.02 - f), .022, .018, op='-', k=.02, mat=luz('#3ad8b8', .6))
    m.parte(luz('#e8ffd0', 1.), hueso='cabeza', sim=True).elipse(G(.302, .235, .415), v3(.058, .052, .05), Rk)
    t = m.parte(hu, s=.01, k=.002)
    for i in range(15):
        f = np.radians(-100 + 200 * i / 14)
        l = .12 + .20 * al.random() + .10 * (abs(i - 7) in (3, 4))
        x, z = np.sin(f) * .315, .34 + np.cos(f) * .47
        t.tubo(G(x, -.03 - .06 * max(0, np.cos(f)), z), G(x * 1.10, -.03 - l * .55, z + .05 * np.cos(f)), G(x * .98, -.05 - l, z + .02), .024, .001, hueso='cabeza')
        l = .12 + .22 * al.random()
        x, z = np.sin(f * .96) * .325, .32 + np.cos(f) * .47
        t.tubo(G(x, -.36, z), G(x * 1.14, -.36 + l * .55, z + .06 * np.cos(f)), G(x * 1.02, -.34 + l, z + .02), .026, .001, hueso='mandibula')
    m.parte(luz('#3ad8b8', .8), hueso='mandibula').elipse(G(0, -.26, .12), v3(.18, .08, .18), Rk)
    # señuelo
    S = [G(0, .42, .22), j('senuelo_1'), j('senuelo_2'), j('senuelo_3')]
    s_ = m.parte(pi, k=.01, s=.05)
    Q = curva(S, 4)
    for i in range(len(Q) - 1):
        s_.caps(Q[i], Q[i + 1], .040 - .0018 * i, .038 - .0018 * i, hueso=f'senuelo_{max(1, min(3, 1 + i // 4))}')
    z = S[-1]
    m.parte(luz('#c8fff0', 1.), hueso='senuelo_3').elipse(z + v3(0, -.06, .06), .095)
    for i in range(6):
        f = i * 1.047
        s_.tubo(z, z + v3(np.cos(f) * .13, .02, .06 + np.sin(f) * .13), z + v3(np.cos(f) * .10, -.17, .06 + np.sin(f) * .10), .016, .003, hueso='senuelo_3')
    # fotóforos y restos
    y = m.parte(lu, s=.01, sim=True)
    for i in range(5):
        for f in (.25, .75):
            c_ = N[i] + (N[i + 1] - N[i]) * f
            y.elipse(c_ + v3(R[i] * .93, 0, .13), .030, hueso=f'cuello_{i + 1}')
    y2 = m.parte(lu, s=.01)
    for i in range(4, len(P) - 2):
        d = _u(P[i + 1] - P[i])
        w = _u(np.cross(d, v3(0, 1, 0)))
        for s in (-1, 1):
            y2.elipse(P[i] + w * s * rr[i] * .90 + v3(0, rr[i] * .40, 0), .024, hueso=H[i])
    al2 = m.parte(mat('limo', '#5a7034', rug=.35), k=.004, s=.03)
    for i in range(16):  # algas colgando
        f = al.random() * 6.283
        k_ = int(al.random() * 4)
        c_ = N[k_ + 1] + v3(np.cos(f) * R[k_ + 1], .0, np.sin(f) * R[k_ + 1])
        al2.tubo(c_ * .97, c_ + v3(np.cos(f) * .10, -.14, np.sin(f) * .10), c_ + v3(np.cos(f) * .05, -.34 - .2 * al.random(), np.sin(f) * .05), .022, .004, hueso=f'cuello_{k_ + 1}')
    an = m.parte(mat('hierro', '#6a5a4a', sucio=1), hueso='cuello_2', k=.006)  # ancla clavada
    w = N[1] + v3(-.40, .10, .10)
    D = _u((-.8, .45, .15))
    an.caps(w, w + D * .56, .028, .028).toro(w + D * .62, .055, .018, (0, 0, 1)).caps(w + D * .46 + v3(.08, .15, 0), w + D * .46 - v3(.08, .15, 0), .022, .022)
    cadena_(m, [w + D * .66, w + D * .62 + v3(-.06, -.30, .04), w + D * .40 + v3(-.10, -.62, .06)], mat('hierro', '#6a5a4a', sucio=1), 'cuello_2', .050, .016)
    return _m(m, 'leviatan', 1., brillo='#7affe0')


def rig_hidra(n, alto):
    h = [('raiz', None, (0, 0, 0)), ('cuerpo', 'raiz', (0, .88, -.40)), ('pecho', 'cuerpo', (0, 1.02, .22)),
         ('pata_a_1_l', 'pecho', (.42, .92, .34)), ('pata_a_2_l', 'pata_a_1_l', (.80, .56, .52)), ('pata_a_3_l', 'pata_a_2_l', (.82, .14, .44)),
         ('pata_b_1_l', 'cuerpo', (.44, .86, -.72)), ('pata_b_2_l', 'pata_b_1_l', (.92, .62, -.50)), ('pata_b_3_l', 'pata_b_2_l', (.88, .14, -.88))]
    C = [(0, .78, -.98), (.06, .58, -1.48), (.16, .42, -1.96), (.10, .30, -2.42), (-.12, .22, -2.80)]
    for i, c in enumerate(C):
        h.append((f'cola_{i + 1}', f'cola_{i}' if i else 'cuerpo', c))
    K = []
    for i in range(n):
        f = -1 + 2 * i / (n - 1)
        a = np.radians(66 * f)
        s, c = np.sin(a), np.cos(a)
        hh = alto * (1 - .30 * f * f) * (1 if i % 2 == (n // 2) % 2 else .76)
        p0 = v3(.34 * s, 1.18 - .10 * f * f, .20 + .16 * c)
        p1 = p0 + v3(.28 * s, .34 * hh, -.12 * c + .02)
        p2 = p0 + v3(.66 * s, .76 * hh, -.10 * c)
        p3 = p0 + v3(.94 * s, 1.08 * hh, .16 * c)
        p4 = p0 + v3(1.10 * s, 1.14 * hh, .52 * c + .06)
        for q, b in enumerate((p0, p1, p2, p3)):
            h.append((f'cuello_{i}_{q + 1}', f'cuello_{i}_{q}' if q else 'pecho', b))
        h.append((f'cabeza_{i}', f'cuello_{i}_4', p4))
        h.append((f'mandibula_{i}', f'cabeza_{i}', p4 - v3(0, .05, 0)))
        K.append((p0, p1, p2, p3, p4, _u((s * .62, -.18, 1.))))
    r = rig_nuevo(f'hidra{n}', h)
    r.K, r.Q = K, C
    return r


def _hidra(nombre, n, c, vi, cabezas, alto=1., t=.32, puas='#5a4a34'):
    r = rig_hidra(n, alto)
    m = Modelo(nombre, rig=r, L=2.6)
    m.meta = {'rig': r.nombre, 'marcha': 1, 'cabezas': n}
    m.fino = 360
    al = np.random.default_rng(7)
    es, ve, cu = mat('escama', c, frec=.75, rel=1.2), mat('escama', vi, frec=.5, rel=1.), mat('hueso', puas)
    p = m.parte(es, k=.14, s=.12)
    p.elipse((0, .90, -.42), (.50, .43, .66), hueso='cuerpo').elipse((0, 1.00, .16), (.50, .42, .46), hueso='pecho')
    p.elipse((0, .74, -.10), (.44, .34, .80), op='p', mat=ve, rel=.004)
    C = [v3(0, .84, -.75)] + [v3(*x) for x in r.Q] + [v3(-.42, .16, -3.10)]
    cadena(p, C, [.42, .34, .26, .19, .135, .085, .02], ['cuerpo'] + [f'cola_{i}' for i in range(1, 6)])
    q = m.parte(es, k=.06, s=.06, sim=True)
    g = m.parte(cu, sim=True, s=.02)
    for x, b in (('a', (.42, .92, .34)), ('b', (.44, .86, -.72))):
        J = [m.j(f'pata_{x}_{i}_l') for i in (1, 2, 3)]
        cadena(q, [J[0] + v3(-.04, .02, 0), J[1], J[2], J[2] + v3(.0, -.06, .12)], [.24, .17, .125, .11], [f'pata_{x}_{i}_l' for i in (1, 2, 3)])
        for i in range(4):
            f = np.radians(-42 + 28 * i)
            d = v3(np.sin(f), 0, np.cos(f))
            o = J[2] + v3(0, -.06, .08)
            q.tubo(o, o + d * .14 + v3(0, .02, 0), o + d * .25 - v3(0, .03, 0), .075, .042, hueso=f'pata_{x}_3_l')
            g.tubo(o + d * .23 - v3(0, .02, 0), o + d * .32 + v3(0, .01, 0), o + d * .38 - v3(0, .055, 0), .036, .002, hueso=f'pata_{x}_3_l')
    # placas del lomo y púas de la cola
    s = m.parte(cu, k=.006, s=.03)
    for i in range(8):
        z = .20 - .20 * i
        y = .88 + .44 * np.sqrt(max(.04, 1 - ((z + .22) / .98) ** 2))
        for x in (-.16, 0, .16):
            o = v3(x, y - .03 - abs(x) * .25, z)
            l = (.22 if x == 0 else .14)
            s.tubo(o, o + v3(x * .3, l * .6, -.02), o + v3(x * .7, l, -l * .8), .050 if x == 0 else .036, .003, hueso='cuerpo' if z < 0 else 'pecho')
    for i in range(1, 6):
        a_, b_ = C[i], C[i + 1]
        for f in (.2, .7):
            o = a_ + (b_ - a_) * f + v3(0, [.34, .26, .19, .135, .085][i - 1] * .88, 0)
            s.tubo(o, o + v3(0, .09, -.02), o + v3(0, .15, -.13), .034 - .003 * i, .002, hueso=f'cola_{i}')
    # cuellos y cabezas
    for i, (K, d) in enumerate(zip(r.K, cabezas)):
        col, ojo, cuer, extra = d
        ec, w = es.de(color=col), 1. if i != n // 2 else 1.18
        k = m.parte(ec, k=.05, s=.06)
        hs = [f'cuello_{i}_{q}' for q in (1, 2, 3, 4)]
        P = curva(list(K[:5]), 2)
        rr = np.interp(np.linspace(0, 1, len(P)), [0, .3, .7, 1], [.225, .165, .135, .135]) * w
        cadena(k, P, rr, [hs[min(3, q // 2)] for q in range(len(P) - 1)])
        for q in range(len(P) - 1):  # garganta clara y crestas
            a_, b_ = P[q], P[q + 1]
            t_ = _u(b_ - a_)
            fr = _u(np.cross(np.cross(t_, K[5]), t_))
            k.caps(a_ + fr * rr[q] * .6, b_ + fr * rr[q + 1] * .6, rr[q] * .72, rr[q + 1] * .72, op='p', off=.008, mat=ve, rel=.003)
            o = a_ + (b_ - a_) * .5 - fr * rr[q] * .92
            s.tubo(o, o - fr * .06 + t_ * .02, o - fr * .13 - t_ * .05, .030, .002, hueso=hs[min(3, q // 2)])
        R = marco(K[5])
        G = cabeza_dragon(m, K[4] + R @ v3(0, .0, .04), t * w, ec.de(frec=1.5, rel=.8), ve.de(frec=1.6), ojo, R, cuer, f'cabeza_{i}', f'mandibula_{i}', cuerno=cu, brasa=luz(extra, .9) if extra else None)
        K = (*K, G)
        r.K[i] = K
    return m


def ulgoth():
    v = '#4a5e34'
    m = _hidra('ulgoth', 5, v, '#a8a068', [('#4e6a3a', '#ffe04a', 'atras', '#b8ff5a'), ('#5a5a34', '#ff9a2a', 'carnero', '#b8ff5a'), ('#3a5a3e', '#ff4a2a', 'corona', '#c8ff6a'), ('#4a6a4e', '#8affc0', 'arriba', '#b8ff5a'), ('#66603a', '#ffe04a', 'atras', '#b8ff5a')], 1.)
    al = np.random.default_rng(3)
    li = mat('limo', '#5a7a34', rug=.25, luz='#a8c86a')
    w = m.parte(li, k=.03, s=.05)
    for i in range(20):  # cieno sobre el lomo y goteando
        f, z = al.random() * 6.283, -.9 + 1.3 * al.random()
        x = np.cos(f) * .30
        w.elipse((x, .92 + .36 * np.sqrt(max(.05, 1 - (x / .5) ** 2 - ((z + .2) / .95) ** 2)), z), (.09 + .06 * al.random(), .035, .10), hueso='cuerpo' if z < 0 else 'pecho')
    for i in range(14):
        s, z = (-1) ** i, -.85 + .095 * i
        o = v3(s * .44, .82, z)
        w.tubo(o, o + v3(s * .05, -.12, 0), o + v3(s * .03, -.26 - .14 * al.random(), .01), .030, .006, hueso='cuerpo' if z < 0 else 'pecho')
    e = m.parte(mat('hierro', '#7a6a58', sucio=1), k=.004, s=.02)  # armas de los héroes que lo intentaron
    for x, z, dx, dz, l in ((.22, -.30, .5, -.4, .55), (-.26, -.10, -.6, .1, .50), (.10, -.72, .1, -.8, .48)):
        o = v3(x, 1.22, z)
        d = _u((dx, 1., dz))
        e.prisma(poli((.034, -.1), (.034, l * .7), (.0, l * .7), esp=True), o, .010, base_y(d), hueso='cuerpo', bisel=.5).caps(o + d * l * .7 - v3(.10, 0, 0), o + d * l * .7 + v3(.10, 0, 0), .016, .016, hueso='cuerpo').caps(o + d * l * .7, o + d * l, .015, .015, hueso='cuerpo')
    K = m.rig.K[1]  # cuello cortado y vuelto a crecer: costura de cicatrices
    for f, i in ((.35, 1), (.5, 3)):
        K = m.rig.K[i]
        c, d = K[1] * .5 + K[2] * .5, _u(K[2] - K[1])
        m.parte(mat('piel', '#a85a5a', rel=2.4), hueso=f'cuello_{i}_2').toro(c, .150, .022, d)
    return _m(m, 'hidra', 1., brillo='#b8ff5a')


def hidra7():
    A = ['#8a2a22', '#2a5a7a', '#6a4a8a', '#a8842a', '#2e6a4a', '#8a8a92', '#3a2a34']
    O = ['#ffb03a', '#8af0ff', '#e0a0ff', '#fff0a0', '#a8ff7a', '#ffffff', '#ff4a3a']
    B = ['#ff8a2a', '#7ae0ff', '#c87aff', '#ffe06a', '#9aff6a', '#e8f4ff', '#ff3a3a']
    H = ['atras', 'arriba', 'carnero', 'corona', 'atras', 'arriba', 'carnero']
    m = _hidra('hidra7', 7, '#4a4a56', '#c0a878', list(zip(A, O, H, B)), 1.12, .29, '#2e2830')
    al = np.random.default_rng(5)
    bo = mat('oro', '#c89a40')
    for i, K in enumerate(m.rig.K):  # un juramento grabado en el collar de cada cabeza
        a_, b_ = K[2], K[3]
        d = _u(b_ - a_)
        c = a_ * .35 + b_ * .65
        k = m.parte(bo, hueso=f'cuello_{i}_3', k=.003)
        k.cil(c - d * .030, c + d * .030, .165 * (1.18 if i == 3 else 1), None, .008)
        fr = _u(np.cross(np.cross(d, K[5]), d))
        m.parte(luz(B[i], .95), hueso=f'cuello_{i}_3').prisma(EMBLEMAS[['llama', 'rombo', 'luna', 'sol', 'hoja', 'estrella', 'garra'][i]](.050), c + fr * .168 * (1.18 if i == 3 else 1), .010, np.stack([np.cross(d, fr), d, fr], 1), bisel=.5)
        cadena_(m, [c + fr * .15 - d * .03, c + fr * .20 - d * .16, c + fr * .15 - d * .28], bo, f'cuello_{i}_2', .026, .009)
    # escudos de los gremios vencidos sobre el lomo
    for i, (x, z, e) in enumerate(((.26, -.05, 'cruz'), (-.27, -.16, 'sol'), (.27, -.50, 'martillo'), (-.25, -.62, 'luna'), (.0, -.86, 'estrella'))):
        y = .90 + .42 * np.sqrt(max(.05, 1 - (x / .5) ** 2 - ((z + .42) / .75) ** 2))
        d = _u((x * 1.6, 1., (z + .3) * .4))
        s = m.parte(mat('acero', ['#8a2a2a', '#2a4a8a', '#3a6a3a', '#6a3a7a', '#8a7a2a'][i], metal=.5), hueso='cuerpo', k=.003)
        B_ = base_y(d) @ rot(x=-90, z=0)
        R = np.stack([_u(np.cross(v3(0, 0, -1), d)), _u(np.cross(d, np.cross(v3(0, 0, -1), d))), d], 1)
        F = poli((.115, .10), (.115, -.03), (.07, -.12), (0, -.17), esp=True)
        o = v3(x, y, z) + d * .03
        s.prisma(F, o, .018, R, bisel=.4).prisma(F * .8, o, .05, R, op='p', modo=2, off=.008, mat=bo).prisma(EMBLEMAS[e](.055), o, .05, R, op='p', mat=bo, rel=.004)
    return _m(m, 'hidra', 1., brillo='#ffe06a')


# ───────────────────────── Dragones ─────────────────────────
def vyrmathra():
    bo = mat('oro', '#dcab4a')
    m = _dragon('vyrmathra', '#93301e', '#f0c67a', '#ffd84a', 2.6, 1.16, membrana='#cc6a2c', cuernos='corona', cuerno=mat('hueso', '#d8b070', luz='#fff0c8'), puas=1.15, brasa=luz('#ff9a2a'), patas=1.12, cab=1.12)
    j, al = m.j, np.random.default_rng(4)
    ca, me = mat('hueso', '#e8d8c0', frec=.6, luz='#fff8ea'), mat('piel', '#d8762e', frec=.9, rel=3, sombra='#6a1e10', luz='#ffc070')
    # collar de cáscaras
    a_, b_ = j('spine_3'), j('spine_4')
    c, d = a_ * .5 + b_ * .5, _u(b_ - a_)
    R = base_y(d, (0, 1, 0))
    k = m.parte(bo, hueso='spine_3', k=.003, s=.02)
    k.toro(c, .185, .020, d)
    for i in range(7):
        f = np.radians(-78 + 26 * i)
        w = R @ v3(np.sin(f), 0, -np.cos(f))
        o = c + w * .24
        q = m.parte(ca, hueso='spine_3', k=.002, s=.02)
        r = .062 + .018 * (i % 2)
        q.elipse(o, v3(r * .85, r * 1.2, r * .85), base_y(w)).elipse(o, v3(r * .70, r * 1.05, r * .70), base_y(w), op='-', mat=mat('piel', '#a85a3a')).plano(o + w * r * .2, _u(w + v3(.4 * (-1) ** i, .2, .3)), op='&')
    # velas en mejillas y cola
    F = m.parte(me, sim=True, k=.004, s=.03)
    h = j('head') + v3(0, .01, 0)
    B = marco(j('mouth_upper_tip') - j('head') + v3(0, .06, 0))
    g = lambda *x: h + B @ (v3(*x) * .45)
    for y, l, an in ((.10, .95, 10), (-.10, .80, -14), (.30, .85, 34)):
        A = g(.30, y, -.22)
        D = B @ _u((np.cos(np.radians(an)) * .75, np.sin(np.radians(an)), -.75))
        F.prisma(poli((0, -.05), (l * .30, -.09), (l * .42, .0), (l * .30, .06), (0, .05)), A, .008, np.stack([D, _u(np.cross(B @ v3(1, 0, .4), D)), _u(np.cross(D, _u(np.cross(B @ v3(1, 0, .4), D))))], 1), hueso='head')
    t = j('tail_tip')
    z = m.parte(me, hueso='tail_6', k=.004)
    for i in range(5):
        f = np.radians(-60 + 30 * i)
        D = v3(np.sin(f), .15, -np.cos(f))
        z.prisma(poli((-.03, 0), (.055, .16), (0, .34), (-.055, .16)), t + v3(0, 0, .10), .008, base_y(D, (0, 1, 0)))
    # joyas en las alas y brazaletes
    for h_, r in (('front_ankle_l', .105), ('back_ankle_l', .125)):
        o, q = j(h_), j(h_.replace('ankle', 'foot'))
        o = o * .45 + q * .55
        m.parte(bo, hueso=h_, sim=True).cil(o - _u(q - j(h_)) * .035, o + _u(q - j(h_)) * .035, r * .92, None, .01)
        m.parte(luz('#ff5a2a', .9), hueso=h_, sim=True).elipse(o + v3(0, 0, r * .92), .026)
    for i, w in enumerate(('wing_2_l', 'wing_3_l', 'wing_4_l')):
        o = j(w)
        m.parte(bo, hueso=w, sim=True).toro(o, .078 - .008 * i, .014, (1, .1, 0))
        cadena_(m, [o + v3(.02, -.06, .0), o + v3(.05, -.13, .02), o + v3(.10, -.17, .0)], bo, w, .018, .006)
    m.parte(luz('#ffb03a', .9), hueso='head').elipse(g(0, .42, .18), v3(.030, .042, .022))
    return _m(m, 'dragon', 1., brillo='#ff9a2a')


def dragon_infernal():
    ne = mat('hueso', '#2a2020', luz='#8a6a58', sombra='#0c0808')
    m = _dragon('dragon_infernal', '#3a1412', '#7a2414', '#ffe03a', 2.6, 1.14, membrana='#6a1a10', cuernos='corona', cuerno=ne, puas=1.75, brasa=luz('#ffb02a'), patas=1.2, cab=1.22)
    j, al = m.j, np.random.default_rng(9)
    la = mat('lava', '#e85a10', emite=.65, cluz='#ffc84a', esc=.45)
    # la piel se resquebraja y deja ver el fuego
    for i, x in enumerate(m.mats):
        if x.tipo == 'escama':
            m.mats[i] = Material('lava', x.f[11:14], cluz='#ff7a1a', brillo=.85, esc=.62, rel=.75, luz=x.f[14:17], sombra=x.f[8:11], rug=.55) if x.f[11] < .3 else x.de(brillo=.5, cluz='#ff8a2a')
        elif x.tipo == 'piel' and x.f[2] > .003:
            m.mats[i] = Material('piel', '#5e160e', frec=.9, rel=3, sombra='#1c0606', luz='#e0501a', rug=.6)
    # horno del pecho
    p = m.parte(la, k=.03, s=.05)
    H = [('spine_4', .10), ('spine_3', .115), ('spine_2', .15), ('spine_1', .165)]
    for h, r in H:
        o = j(h) - v3(0, {'spine_4': .115, 'spine_3': .125, 'spine_2': .21, 'spine_1': .245}[h], 0)
        p.elipse(o, v3(r * .9, .05, r * .7), hueso=h)
    pl = m.parte(ne, k=.006, s=.04)
    for i in range(9):  # costillas de basalto sobre el horno
        t = i / 8
        o = j('spine_4') * (1 - t) + j('spine_1') * t - v3(0, .13 + .14 * t, -.02)
        for s in (-1, 1):
            pl.tubo(o + v3(.17 * s * (.7 + .5 * t), .07, 0), o + v3(.12 * s, -.05, .01), o + v3(.02 * s, -.055, .03), .026, .008, hueso='spine_4' if t < .3 else 'spine_3' if t < .55 else 'spine_2' if t < .8 else 'spine_1')
    # cornamenta de tirano
    h = j('head') + v3(0, .01, 0)
    B = marco(j('mouth_upper_tip') - j('head') + v3(0, .06, 0))
    g = lambda *x: h + B @ (v3(*x) * .49)
    c = m.parte(ne, hueso='head', k=.008, s=.02, sim=False)
    for s in (-1, 1):
        c.tubo(g(.25 * s, .36, -.10), g(.78 * s, .70, -.30), g(.66 * s, 1.16, .20), .056, .003)
        c.tubo(g(.34 * s, .10, -.12), g(.74 * s, .18, -.10), g(.80 * s, .10, .30), .036, .002)
        c.tubo(g(.20 * s, -.22, .55), g(.27 * s, -.34, .58), g(.25 * s, -.46, .72), .020, .002, hueso='mouth_lower')
    for i in range(5):
        c.tubo(g(0, .40 - .02 * i, .30 - .16 * i), g(0, .56, .20 - .17 * i), g(0, .62 + .06 * i, .02 - .18 * i), .026, .002)
    # maza ardiente en la cola y espolones
    t = j('tail_tip')
    z = m.parte(ne, hueso='tail_6', k=.02)
    z.elipse(t + v3(0, .01, .08), v3(.095, .085, .13))
    for i in range(9):
        f = i * 2.4
        y = 1 - 2 * (i + .5) / 9
        d = v3(np.sqrt(1 - y * y) * np.cos(f), np.sqrt(1 - y * y) * np.sin(f), y)
        z.tubo(t + v3(0, .01, .08) + d * .07, t + v3(0, .01, .08) + d * .15, t + v3(0, .01, .08) + d * .23, .034, .002)
    m.parte(la, hueso='tail_6').elipse(t + v3(0, .02, .08), v3(.080, .090, .115))
    for w in ('wing_2_l', 'wing_3_l', 'wing_4_l', 'wing_5_l'):
        o = j(w)
        c.tubo(o, o + v3(.02, .10, .10), o + v3(.03, .13, .25), .036, .002, hueso=w, sim=True)
    # cadenas de la fortaleza que no lo sujetaron
    hi = mat('hierro', '#5a4a44', sucio=1)
    a_, b_ = j('spine_3'), j('spine_4')
    q, d = a_ * .35 + b_ * .65, _u(b_ - a_)
    k = m.parte(hi, hueso='spine_3', k=.004)
    k.cil(q - d * .055, q + d * .055, .200, None, .012)
    for i in range(8):
        f = i * .785
        w = base_y(d) @ v3(np.cos(f), 0, np.sin(f))
        k.tubo(q + w * .19, q + w * .25, q + w * .31, .024, .002)
    cadena_(m, [q + v3(.06, -.21, 0), q + v3(.09, -.40, .03), q + v3(.06, -.58, .0)], hi, 'spine_3', .046, .015)
    o = j('front_foot_l')
    m.parte(hi, hueso='front_foot_l', sim=True).cil(o - v3(0, .035, 0), o + v3(0, .035, 0), .095, None, .01)
    cadena_(m, [o + v3(.09, 0, -.02), o + v3(.18, -.04, -.14), o + v3(.22, -.06, -.30)], hi, 'front_foot_l', .038, .013)
    llamas(m, la, h + B @ v3(0, .17, -.16), .055, .20, 7, 'head', inclina=(0, 0, -.8))
    return _m(m, 'dragon', 1., brillo='#ff8a1a')


def tiamorr():
    m = _dragon('tiamorr', '#3d5c92', '#e0e8f2', '#e8fbff', 2.6, 1.10, membrana='#6a8ac8', cuernos='corona', cuerno=mat('cristal', '#a8e4ff', emite=.45, cluz='#d8f6ff', luz='#f0fcff'), puas=1.35, brasa=luz('#a8ecff'), patas=1.08, cab=1.10)
    j, al = m.j, np.random.default_rng(5)
    nu_ = mat('pelambre', '#d8e2ee', esc=.9, sombra='#6a7e9e', luz='#ffffff', rel=.9)
    ra = luz('#c0f4ff', 1.)
    # melena de nubes
    n = m.parte(nu_, k=.05, s=.06)
    for h, r, k_ in (('spine_4', .16, 9), ('spine_3', .19, 9), ('spine_2', .20, 7)):
        o = j(h)
        for i in range(k_):
            f = i * 2 * np.pi / k_ + (.3 if h == 'spine_3' else 0)
            if np.sin(f) < -.75:
                continue
            n.elipse(o + v3(np.cos(f) * r, np.sin(f) * r, -.03 + .08 * (al.random() - .5)), .080 + .030 * al.random(), hueso=h)
    for q in ((j('spine_4'), .17, 22, 'spine_4'), (j('spine_3'), .20, 26, 'spine_3')):
        mechones(m, None, nu_, [(q[0], v3(q[1], q[1], .12))], q[2], .24, 'cuerpo', q[3], abajo=(0, .1, -1), semilla=q[2], r=.12)
    mechones(m, None, nu_, [(j('tail_6') + v3(0, 0, -.12), v3(.06, .06, .16))], 22, .26, 'cuerpo', 'tail_6', abajo=(0, .1, -1), r=.12)
    # rayos que recorren el cuerpo
    z = m.parte(ra, k=.0, s=.03, sim=True)

    def rayo(pts, r, h):
        P = [np.asarray(p, float) for p in pts]
        for i in range(len(P) - 1):
            z.caps(P[i], P[i + 1], r * (1 - .7 * i / len(P)), r * (1 - .7 * (i + 1) / len(P)), hueso=h[min(i, len(h) - 1)])
    rayo([j('spine_2') + v3(.20, .13, .05), j('spine_1') + v3(.27, .02, .15), j('spine_1') + v3(.265, .08, .02), j('spine_0') + v3(.245, -.06, .05), j('hips') + v3(.21, .05, .10)], .020, ['spine_2', 'spine_1', 'spine_1', 'spine_0'])
    rayo([j('back_leg_l') + v3(.15, .05, .05), j('back_leg_l') + v3(.12, -.10, .02), j('back_ankle_l') + v3(.10, .06, .0)], .016, ['back_leg_l'])
    W = [j(f'wing_{i}_l') + v3(0, .075 - .006 * i, .0) for i in range(1, 6)] + [j('wing_tip_l')]
    Z = []
    for i in range(5):
        Z += [W[i], (W[i] + W[i + 1]) / 2 + v3(0, .02, .035 * (-1) ** i)]
    rayo(Z + [W[5]], .017, [f'wing_{1 + i // 2}_l' for i in range(10)])
    for i in range(1, 6):  # descargas en las puntas de las alas
        o = j(f'wing_feather_{i}_tip_l')
        z.elipse(o, .030, hueso=f'wing_feather_{i}_1_l')
        d = v3((al.random() - .3) * .16, .02, -.16)
        z.caps(o, o + d, .013, .008, hueso=f'wing_feather_{i}_1_l').caps(o + d, o + d * 1.4 + v3(.07, .02, -.04), .008, .002, hueso=f'wing_feather_{i}_1_l')
    cr = mat('cristal', '#8ad8ff', emite=.35, cluz='#d0f4ff', luz='#e8faff')
    for h, r, t in (('spine_1', .25, .30), ('spine_0', .23, .26), ('hips', .19, .22), ('tail_2', .15, .18), ('tail_3', .11, .14)):
        cristales(m, cr, j(h) + v3(0, r, 0), t, 5, 'cuerpo', h, (0, 1, -.7), semilla=int(t * 100))
    # pararrayos clavados
    for x, h, zz in ((.10, 'spine_0', .02), (-.12, 'spine_1', -.06)):
        o = j(h) + v3(x, .20, zz)
        d = _u((x * 3, 1., -.3))
        m.parte(mat('hierro', '#6a5a50', sucio=1), hueso=h).caps(o, o + d * .42, .014, .010).elipse(o + d * .43, .026)
    return _m(m, 'dragon', 1., brillo='#c0f4ff')


# ───────────────────────── Jefes mundiales ─────────────────────────
def behemot():
    m = bestia('behemot', 'horse', 2.4)
    m.fino = 300
    j, al = m.j, np.random.default_rng(6)
    co, c2 = mat('corteza', '#4e3b28', esc=.7, luz='#8a6e4c'), mat('corteza', '#6a5236', esc=.45)
    mu, ho = mat('limo', '#54702c', rug=.95, rel=1.4, frec=.8, luz='#9aba54', sombra='#22300f'), mat('pluma', '#3f6a2c', esc=1.1, luz='#8abf4e', sombra='#16280e', rel=1.5)
    h2, pi = mat('pluma', '#6a8a2e', esc=1.1, luz='#c0d86a', sombra='#26350e', rel=1.5), mat('sillar', '#8a8578', frec=1.4)
    hu, lu = mat('hueso', '#d8caa4'), luz('#b8ff6a', 1.)
    p = m.parte(co, k=.12, s=.10)
    H = ['hips', 'spine_1', 'spine_2', 'spine_3', 'spine_4', 'spine_5', 'spine_6']
    P = [j('hips') + v3(0, .00, -.08), j('spine_1') + v3(0, .02, 0), j('spine_2') + v3(0, .06, 0), j('spine_3') + v3(0, .08, 0), j('spine_4') + v3(0, .06, .02), j('spine_5') + v3(0, -.05, .05), j('spine_6') + v3(0, -.14, .10), j('head') + v3(0, -.26, .10)]
    cadena(p, P, [.34, .37, .41, .47, .42, .33, .29, .27], H)
    p.elipse(j('ribcage_middle') + v3(0, .06, -.05), v3(.40, .38, .58), hueso='ribcage_middle')
    for i in range(16):  # raíces que envuelven el costado
        f, z = al.random(), -.55 + 1.15 * i / 15
        s = (-1) ** i
        y = 1.38
        p.tubo(v3(.18 * s, y + .30, z), v3(.62 * s, y - .02, z + .12 * (al.random() - .5)), v3(.26 * s, y - .60, z + .30 * (al.random() - .5)), .050, .028, hueso='spine_3' if z > .1 else 'spine_1', k=.03)
    q = m.parte(co, k=.05, s=.06, sim=True)
    J = lambda *h: [j(x + '_l') for x in h]
    cadena(q, [j('back_leg_pelvis_l') + v3(.10, .0, .05), *J('back_leg_upper', 'back_leg_lower', 'back_leg_ankle', 'back_leg_foot')], [.27, .245, .195, .155, .165], ['back_leg_pelvis_l', 'back_leg_upper_l', 'back_leg_lower_l', 'back_leg_ankle_l'])
    cadena(q, [j('front_scapula_l') + v3(.10, -.08, 0), *J('front_humerus', 'front_leg_upper', 'front_leg_lower', 'front_leg_foot')], [.26, .24, .21, .165, .175], ['front_scapula_l', 'front_humerus_l', 'front_leg_upper_l', 'front_leg_lower_l'])
    for h, o in (('back_leg_foot_l', j('back_leg_foot_l')), ('front_leg_foot_l', j('front_leg_foot_l'))):  # pies de raíz
        for i in range(6):
            f = np.radians(-100 + 40 * i)
            d = v3(np.sin(f), 0, np.cos(f))
            q.tubo(o + v3(0, .06, 0), o + d * .17 + v3(0, .03, 0), o + d * .28 - v3(0, o[1] - .02, 0), .080, .022, hueso=h)
    for h, a_, b_, r in (('back_leg_lower_l', 'back_leg_lower_l', 'back_leg_ankle_l', .20), ('front_leg_upper_l', 'front_leg_upper_l', 'front_leg_lower_l', .21)):
        for i in range(5):
            f = i * 1.257
            A, B = j(a_), j(b_)
            q.tubo(A + v3(np.cos(f), 0, np.sin(f)) * r, (A + B) / 2 + v3(np.cos(f + .7), 0, np.sin(f + .7)) * r * 1.05, B + v3(np.cos(f + 1.4), 0, np.sin(f + 1.4)) * r * .85, .035, .025, hueso=h)
    # cabeza de colmillos
    o = j('head') + v3(0, -.27, .12)
    R = marco((0, -.55, 1))
    G = lambda *x: o + R @ v3(*x)
    h = m.parte(co, k=.05, hueso='head', s=.05)
    h.elipse(G(0, .05, .02), v3(.27, .26, .30), R).caps(G(0, .02, .12), G(0, -.03, .52), .225, .165, .85, R @ v3(0, 1, 0))
    for s in (-1, 1):
        h.tubo(G(.05 * s, .22, .36), G(.18 * s, .28, .20), G(.29 * s, .18, -.08), .060, .045)
        h.elipse(G(.170 * s, .115, .28), v3(.055, .040, .055), R, op='-', k=.01, mat=mat('liso', '#0c1006'))
        t = m.parte(hu, hueso='head', s=.02)
        t.tubo(G(.15 * s, -.10, .40), G(.44 * s, -.30, .74), G(.30 * s, .16, 1.16), .080, .006).tubo(G(.20 * s, -.12, .22), G(.46 * s, -.26, .40), G(.46 * s, .02, .66), .050, .004)
        for i, (x, y, z, l) in enumerate(((.16, .22, -.05, .62), (.20, .16, -.14, .52))):  # astas de rama
            A = G(x * s, y, z)
            B = A + v3(s * (.32 + .1 * i), .22, -.08) * 1.
            C = A + v3(s * (.42 + .22 * i), l + .05, .04 - .1 * i)
            c = m.parte(c2, hueso='head', k=.01, s=.03)
            c.tubo(A, B, C, .062, .012)
            F = lambda u: (1 - u) ** 2 * A + 2 * u * (1 - u) * B + u * u * C
            for u in (.45, .65, .85):
                w = F(u)
                D = v3(s * (al.random() - .2) * .2, .20, (al.random() - .5) * .3)
                c.tubo(w, w + D * .5 + v3(0, .02, 0), w + D, .024, .004)
            for u in (.7, 1.):
                m.parte(ho, hueso='head', k=.02, s=.02).elipse(F(u) + v3(0, .03, 0), v3(.13, .09, .12))
    m.parte(lu, hueso='head', sim=True).elipse(G(.172, .115, .265), v3(.036, .028, .03), R)
    h.caps(G(0, -.17, .12), G(0, -.19, .46), .13, .10, .6, R @ v3(0, 1, 0), op='-', k=.02, mat=mat('liso', '#140e06'))
    k = m.parte(co, k=.04, hueso='mouth', s=.04)
    k.caps(G(0, -.24, .05), G(0, -.25, .44), .17, .115, .6, R @ v3(0, 1, 0))
    w = m.parte(mu, k=.01, s=.03, hueso='mouth')  # barba de musgo
    for i in range(15):
        f = np.radians(-85 + 170 * i / 14)
        a_ = G(np.sin(f) * .17, -.27, .20 + np.cos(f) * .24)
        w.tubo(a_, a_ + v3(0, -.14, .02), a_ + v3(0, -.26 - .20 * al.random(), .0), .034, .005)
    # manto de musgo
    v = m.parte(mu, k=.08, s=.06)
    for i in range(6):
        v.caps(P[i] + v3(0, .20, 0), P[i + 1] + v3(0, .20, 0), [.24, .26, .29, .34, .30, .22][i], [.26, .29, .34, .30, .22, .18][i], hueso=H[i])
    for i in range(18):
        s, z = (-1) ** i, -.72 + 1.45 * i / 17
        a_ = v3(s * (.34 + .06 * np.sin(z * 2 + 1)), 1.55 + .06 * z, z)
        v.tubo(a_, a_ + v3(s * .10, -.12, 0), a_ + v3(s * .09, -.30 - .18 * al.random(), 0), .045, .008, hueso='spine_3' if z > .1 else 'spine_1')
    # el bosque que lleva encima
    ar = m.parte(c2, k=.012, s=.03)
    for i, (x, z, l, t, hh) in enumerate(((.10, .30, .62, .27, 'spine_3'), (-.20, .06, .50, .24, 'spine_2'), (.22, -.18, .44, .22, 'spine_2'), (-.08, -.42, .56, .25, 'spine_1'), (.10, -.72, .34, .18, 'hips'), (-.26, .42, .32, .17, 'spine_4'))):
        b = v3(x, 1.76 + .05 * z - abs(x) * .28, z)
        e = b + v3(x * .5, l, (al.random() - .5) * .12)
        ar.tubo(b - v3(0, .10, 0), (b + e) / 2 + v3(.04, 0, .03), e, .055 * t / .22, .022, hueso=hh)
        f_ = m.parte([ho, h2][i % 2], k=.05, s=.03, hueso=hh)
        for q_ in range(6):
            g = q_ * 2.4 + i
            r = t * (.62 if q_ else .8)
            f_.elipse(e + (v3(np.cos(g) * t * .62, -.10 * t + .10 * (q_ % 3), np.sin(g) * t * .62) if q_ else v3(0, t * .35, 0)), v3(r, r * .74, r))
        for q_ in range(3):
            g = q_ * 2.1 + i
            ar.tubo(b + (e - b) * .6, b + (e - b) * .75 + v3(np.cos(g), .2, np.sin(g)) * t * .3, e + v3(np.cos(g) * t * .6, 0, np.sin(g) * t * .6), .020, .006, hueso=hh)
    # ruina de un santuario y setas luminosas
    b = v3(.02, 1.80, -.08)
    r = m.parte(pi, k=.002, hueso='spine_2', s=.02)
    for x in (-.11, .11):
        r.caja(b + v3(x, .10, 0), v3(.030, .16, .032), .006, rot(z=-3 * np.sign(x)))
    r.caja(b + v3(0, .28, 0), v3(.17, .030, .042), .006, rot(z=4)).caja(b + v3(.02, .335, 0), v3(.10, .024, .034), .005, rot(z=2))
    m.parte(luz('#ffd88a', .9), hueso='spine_2').elipse(b + v3(0, .08, 0), v3(.030, .045, .03))
    for i in range(12):
        s, z = (-1) ** i, -.62 + 1.1 * i / 11
        a_ = v3(s * .45, 1.42 - .20 * al.random(), z)
        d = _u((s, .55, 0))
        t = .055 + .035 * al.random()
        m.parte(mat('piel', '#e0d4b0'), hueso='spine_3' if z > .1 else 'spine_1').caps(a_ - d * .06, a_ + d * .06, .018, .015)
        m.parte(mat('piel', '#c85a2a', emite=.22, cluz='#ffb06a', luz='#ffd0a0', frec=.6), hueso='spine_3' if z > .1 else 'spine_1').elipse(a_ + d * .07, v3(t, t * .55, t), base_y(v3(s * .4, 1, 0))).plano(a_ + d * .06, base_y(v3(s * .4, -1, 0)) @ v3(0, 1, 0), op='&')
    T = [j('tail_1') + v3(0, .02, .05)] + [j(f'tail_{i}') + v3(0, -.10 * i, 0) for i in range(2, 5)]
    cadena(p, T, [.14, .10, .075, .05], ['tail_1', 'tail_2', 'tail_3'])
    m.parte(ho, k=.03, hueso='tail_4', s=.02).elipse(T[-1] - v3(0, .08, .02), v3(.12, .19, .12))
    m.parte(luz('#b8ff6a', .8), hueso='ribcage_middle').elipse(j('ribcage_middle') + v3(0, -.05, .46), v3(.10, .13, .06))
    return _m(m, 'titan_bestia', 1., brillo='#b8ff6a')


def rig_gusano():
    S = [(0, .02, -.20), (0, .62, -.40), (0, 1.22, -.46), (0, 1.80, -.34), (0, 2.30, .0), (0, 2.62, .44)]
    h = [('raiz', None, (0, 0, 0))] + [(f'seg_{i + 1}', f'seg_{i}' if i else 'raiz', s) for i, s in enumerate(S)]
    b, d = v3(0, 2.78, .86), _u((0, .22, 1))
    R = base_y(d, (0, 1, 0))
    for i in range(4):
        f = np.radians(45 + 90 * i)
        w = R @ v3(np.cos(f), 0, np.sin(f))
        h += [(f'petalo_{i}_1', 'seg_6', b + w * .50), (f'petalo_{i}_2', f'petalo_{i}_1', b + w * .78 + d * .48)]
    r = rig_nuevo('gusano', h)
    r.S, r.b, r.d, r.R = [v3(*s) for s in S], b, d, R
    return r


def kharzul():
    r = rig_gusano()
    m = Modelo('kharzul', rig=r, L=2.8)
    m.meta = {'rig': 'gusano', 'marcha': 1}
    m.fino = 340
    al = np.random.default_rng(8)
    q, ca = mat('quitina', '#8a683e', frec=.55, rel=2., sombra='#3a2410', luz='#dcb878', rug=.6), mat('piel', '#8a3426', frec=.5, rel=3., rug=.4, sombra='#3a0e0a')
    hu, ar = mat('hueso', '#e6d6b0'), mat('roca', '#b8935a', esc=.35, sombra='#6a4a24', luz='#e8c88e')
    P = r.S + [r.b]
    rad = [.66, .64, .62, .60, .58, .56, .54]
    n = m.parte(ca, k=.06, s=.10)
    H = [f'seg_{i}' for i in range(1, 7)]
    cadena(n, [P[0] - v3(0, .15, -.05)] + P[1:], [x * .90 for x in rad], H)
    # anillos acorazados solapados
    a = m.parte(q, k=.012, s=.05)
    pu = m.parte(hu.de(color='#5a4228', luz='#c0a070'), k=.004, s=.03)
    for i in range(6):
        A, B = P[i], P[i + 1]
        d = _u(B - A)
        R = base_y(d, (0, 1, 0) if i > 3 else (0, 0, 1))
        for f in (.18, .52, .86):
            c = A + (B - A) * f
            w = rad[i] + (rad[i + 1] - rad[i]) * f
            a.cil(c - d * .115, c + d * .085, w * .93, w * 1.07, .030, hueso=H[i])
            a.cil(c - d * .125, c + d * .075, w * 1.075, op='p', modo=2, off=.016, mat=mat('quitina', '#4a3018', frec=.8), hueso=H[i])
            for g in range(10):
                u = g * .6283 + f * 2
                e = R @ v3(np.cos(u), 0, np.sin(u))
                l = .13 + .12 * al.random()
                if (e @ v3(0, 0, 1) > .75 and i < 4) or (e[1] < -.7 and i > 3):  # el vientre no lleva púas
                    continue
                pu.tubo(c + e * w * 1.00 + d * .05, c + e * (w * 1.04 + l * .5) + d * .02, c + e * (w * 1.04 + l) - d * l * .8, .048, .003, hueso=H[i])
    # garganta
    b, d, R = r.b, r.d, r.R
    g = m.parte(ca, k=.03, hueso='seg_6', s=.05)
    fo = mat('lava', '#6a1c10', cluz='#ffb03a', brillo=1.2, esc=.6, rel=.6)
    g.cil(b - d * .30, b + d * .05, .55, .585, .05).elipse(b + d * .12, v3(.455, .66, .455), R, op='-', k=.03, mat=fo)
    n.elipse(b + d * .12, v3(.455, .66, .455), R, op='-', k=.03, mat=fo)
    m.parte(fuego('#ffb03a'), hueso='seg_6').elipse(b - d * .48, v3(.30, .10, .30), R)
    t = m.parte(hu, s=.01)
    for k, (dd, w, c, l) in enumerate(((.02, .475, 20, .20), (-.13, .440, 17, .20), (-.28, .370, 13, .18))):
        for i in range(c):
            f = i * 2 * np.pi / c + k * .2
            e = R @ v3(np.cos(f), 0, np.sin(f))
            o = b + d * dd + e * w
            t.tubo(o, o - e * l * .5 + d * .05, o - e * l - d * .03, .034, .002, hueso='seg_6')
    # cuatro mandíbulas
    for i in range(4):
        f = np.radians(45 + 90 * i)
        e = R @ v3(np.cos(f), 0, np.sin(f))
        x = _u(np.cross(e, d))
        J1, J2 = r.j(f'petalo_{i}_1'), r.j(f'petalo_{i}_2')
        J3 = J2 + d * .52 - e * .10
        p = m.parte(q, k=.03, s=.04)
        B1, B2 = np.stack([x, _u(J2 - J1), _u(np.cross(x, _u(J2 - J1)))], 1), np.stack([x, _u(J3 - J2), _u(np.cross(x, _u(J3 - J2)))], 1)
        out = 1 if B1[:, 2] @ e > 0 else -1
        p.elipse(J1 + (J2 - J1) * .45, v3(.36, .38, .125), B1, hueso=f'petalo_{i}_1').elipse(J2 + (J3 - J2) * .40, v3(.255, .37, .095), B2, hueso=f'petalo_{i}_2')
        p.elipse(J1 + (J2 - J1) * .5 - e * .13, v3(.29, .36, .10), B1, op='p', off=.02, mat=ca).elipse(J2 + (J3 - J2) * .4 - e * .10, v3(.19, .34, .09), B2, op='p', off=.02, mat=ca)
        t.tubo(J2 + (J3 - J2) * .66, J3 + d * .06, J3 + d * .28 - e * .16, .085, .004, hueso=f'petalo_{i}_2')
        for u in (.25, .55, .85):
            for s in (-1, 1):
                o = J1 + (J2 - J1) * u + x * s * .30 * (1 - .10 * u)
                t.tubo(o, o + x * s * .09 - e * .02, o + x * s * .13 - e * .16 + d * .04, .036, .002, hueso=f'petalo_{i}_1')
                o = J2 + (J3 - J2) * u * .8 + x * s * .235 * (1 - .45 * u)
                t.tubo(o, o + x * s * .07 - e * .02, o + x * s * .10 - e * .14 + d * .04, .030, .002, hueso=f'petalo_{i}_2')
        for u in (.2, .6, 1.):
            o = J1 + (J2 - J1) * u + e * .10
            pu.tubo(o, o + e * .10, o + e * .20 - d * .06, .040, .003, hueso=f'petalo_{i}_1')
        y = m.parte(luz('#ffd84a', 1.), hueso='seg_6')
        y.elipse(b - d * .16 + (R @ v3(np.cos(f + .785), 0, np.sin(f + .785))) * .60, v3(.050, .050, .050))
    # boca del túnel: arena y rocas
    s = m.parte(ar, k=.10, s=.06, hueso='raiz')
    for i in range(14):
        f = i * .4488
        w = .86 + .12 * al.random()
        s.elipse((np.cos(f) * w, -.02, np.sin(f) * w - .16), (.27, .17 + .10 * al.random(), .27), rot(y=al.random() * 90))
    s2 = m.parte(ar.de(esc=.25), k=.004, s=.03, hueso='raiz')
    for i in range(11):
        f = i * .571 + .3
        w = 1.02 + .22 * al.random()
        l = .07 + .11 * al.random()
        s2.caja((np.cos(f) * w, l * .6, np.sin(f) * w - .16), (l, l * .8, l * .9), l * .25, rot(x=al.random() * 60, y=al.random() * 90, z=al.random() * 60))
    # ruina atrapada entre las placas
    o = P[2] + v3(-.62, .10, .10)
    D = _u((-.75, .62, .25))
    k = m.parte(mat('sillar', '#c8b488', frec=1.2), hueso='seg_3', k=.004)
    k.cil(o - D * .1, o + D * .62, .095, .085, .010).cil(o + D * .58, o + D * .68, .125, None, .010)
    for i in range(8):
        f = i * .785
        e = base_y(D) @ v3(np.cos(f), 0, np.sin(f))
        k.caps(o + e * .095, o + D * .56 + e * .086, .012, .012, op='-')
    w = m.parte(mat('madera', '#8a6a44'), hueso='seg_5', k=.003)  # rueda de caravana ensartada
    c = P[4] + v3(.54, .22, .0)
    N = _u((.8, .5, -.2))
    w.toro(c, .185, .022, N)
    for i in range(6):
        e = base_y(N) @ v3(np.cos(i * 1.047), 0, np.sin(i * 1.047))
        w.caps(c, c + e * .18, .013, .013)
    return _m(m, 'gusano', 1., brillo='#ffb03a')


def rig_kraken():
    h = [('raiz', None, (0, 0, 0)), ('manto_1', 'raiz', (0, 1.25, -.20)), ('manto_2', 'manto_1', (0, 2.05, -.62)), ('cabeza', 'manto_1', (0, 1.10, .22)), ('pico_a', 'cabeza', (0, .80, .52)), ('pico_b', 'cabeza', (0, .66, .50))]
    K = []
    for i in range(8):
        f = np.radians(22.5 + 45 * i)
        d = v3(np.sin(f), 0, np.cos(f))
        b = v3(0, .55, -.05) + d * .42
        if i in (0, 7):  # brazos delanteros alzados
            P = [b, b + d * .62 + v3(0, .22, 0), b + d * 1.10 + v3(d[0] * .3, .95, 0), b + d * 1.05 + v3(d[0] * .6, 1.70, .05), b + d * 1.45 + v3(d[0] * .5, 2.10, .25)]
        elif i % 2:
            P = [b, b + d * .72 - v3(0, .22, 0), b + d * 1.42 - v3(0, .40, 0), b + d * 2.00 - v3(0, .16, 0), b + d * 2.10 + v3(0, .42, 0)]
        else:
            P = [b, b + d * .62 + v3(0, .18, 0), b + d * 1.22 + v3(0, .42, 0), b + d * 1.75 + v3(0, .05, 0), b + d * 2.25 - v3(0, .32, 0)]
        P[1:4] = [p * [1, 1, 1] for p in P[1:4]]
        for q in range(4):
            h.append((f'tent_{i}_{q}', f'tent_{i}_{q - 1}' if q else 'raiz', P[q]))
        K.append((P, d))
    r = rig_nuevo('kraken', h)
    r.K = K
    return r


def kraken():
    r = rig_kraken()
    m = Modelo('kraken', rig=r, L=2.8)
    m.meta = {'rig': 'kraken', 'marcha': 1}
    m.fino = 380
    al = np.random.default_rng(12)
    pi = mat('limo', '#6a2c3e', frec=.6, rug=.28, sombra='#240c18', luz='#d07a80')
    cl, mu = mat('piel', '#d8a890', frec=.8, rel=1.6, rug=.35, sombra='#7a4040'), mat('limo', '#5a7034', rug=.8)
    hu, ma, hi = mat('hueso', '#2a201c', luz='#8a7060'), mat('madera', '#6a5038'), mat('hierro', '#6a5a4c', sucio=1)
    p = m.parte(pi, k=.16, s=.10)
    p.caps((0, 1.20, -.16), (0, 2.02, -.58), .56, .52, hueso='manto_1').caps((0, 2.02, -.58), (0, 2.75, -1.05), .50, .13, hueso='manto_2')
    p.elipse((0, 1.02, .16), (.56, .46, .50), hueso='cabeza').elipse((0, .62, .0), (.52, .30, .48), hueso='raiz')
    for i in range(5):  # surcos del manto
        f = np.radians(-60 + 30 * i)
        d = v3(np.sin(f), np.cos(f) * .5, np.cos(f) * .85)
        p.tubo(v3(0, 1.45, -.24) + d * .57, v3(0, 2.0, -.55) + d * .55, v3(0, 2.62, -.98) + d * .20, .030, .015, op='-', k=.05, mat=mat('limo', '#3a1424', rug=.3))
    a = m.parte(pi, k=.02, sim=True, hueso='manto_2', s=.06)  # aletas del manto
    a.prisma(poli((.30, -.55), (.85, -.10), (1.02, .30), (.70, .58), (.12, .62)), (0, 2.15, -.70), .045, rot(x=-32), bisel=.9)
    # ojos inmensos
    for s in (-1, 1):
        o = v3(.44 * s, 1.16, .40)
        p.elipse(o, (.19, .19, .17), hueso='cabeza').elipse(o + v3(.06 * s, .0, .09), (.135, .120, .12), op='-', k=.03, mat=mat('liso', '#14060c'))
        p.tubo(o + v3(-.14 * s, .13, .10), o + v3(.03 * s, .22, .14), o + v3(.19 * s, .07, .06), .050, .035, hueso='cabeza')
        e = m.parte(luz('#ffd23a', .95), hueso='cabeza')
        e.elipse(o + v3(.05 * s, .0, .055), (.130, .118, .115)).elipse(o + v3(.075 * s, .0, .155), (.075, .022, .05), op='p', off=.012, mat=mat('liso', '#0a0604'))
    # pico
    q = m.parte(cl, k=.05, hueso='cabeza', s=.05)
    q.toro((0, .73, .48), .195, .070, (0, -.30, 1)).elipse((0, .73, .50), (.165, .165, .16), op='-', k=.02, mat=mat('liso', '#1a060a'))
    b = m.parte(hu, s=.02, k=.01)
    b.tubo((0, .86, .46), (0, .90, .76), (0, .66, .84), .125, .008, hueso='pico_a').tubo((0, .62, .46), (0, .55, .68), (0, .68, .76), .100, .008, hueso='pico_b')
    # tentáculos con ventosas
    t = m.parte(pi, k=.04, s=.08)
    v = m.parte(cl, k=.003, s=.02)
    for i, (P, d) in enumerate(r.K):
        Q = curva(P, 4)
        n = len(Q)
        R = [.215 * (1 - (u / (n - 1)) ** 1.15 * .86) for u in range(n)]
        hs = [f'tent_{i}_{min(3, u // 4)}' for u in range(n - 1)]
        cadena(t, [v3(0, .60, -.05) + d * .12, *Q], [.26, *R], [hs[0], *hs])
        for u in range(1, n - 1):
            a_, b_ = Q[u], Q[u + 1]
            T = _u(b_ - a_)
            ab = v3(0, -1, 0) if i not in (0, 7) else -d * .9 + v3(0, 0, .8)
            ab = _u(ab - T * (ab @ T))
            t.caps(a_ + ab * R[u] * .62, b_ + ab * R[u + 1] * .62, R[u] * .78, R[u + 1] * .78, op='p', off=.006, mat=cl, rel=.002)
            x = np.cross(T, ab)
            for s in (-1, 1):
                w = R[u]
                o = (a_ + b_) / 2 + (ab * .86 + x * s * .46) * w
                nn = _u(ab * .9 + x * s * .35)
                v.toro(o, w * .24, w * .085, nn, hueso=hs[u])
        for k in range(5):  # percebes
            u = 1 + int(al.random() * (n - 4))
            o = Q[u] + v3(np.cos(k * 2.), 1.1, np.sin(k * 2.)) * R[u] * .7
            z = m.parte(mat('roca', '#b0a690', esc=.2), hueso=hs[u])
            z.cil(o, o + v3(0, .055, 0), .042, .022, .004).cil(o + v3(0, .03, 0), o + v3(0, .08, 0), .013, op='-', mat=mat('liso', '#1a1614'))
    # campanario de la primera aldea ahogada
    B = rot(x=-26, z=9)
    o = v3(.05, 2.42, -.36)
    G = lambda *x: o + B @ v3(*x)
    c = m.parte(mat('sillar', '#8a8478', frec=1.6, sucio=1), hueso='manto_2', k=.003, s=.02)
    c.caja(G(0, .26, 0), (.155, .32, .155), .010, B)
    for f in range(4):
        w = rot(y=90 * f)
        c.prisma(poli((.065, -.10), (.065, .05), (0, .13), esp=True), G(0, .40, 0) + B @ w @ v3(0, 0, .15), .06, B @ w, op='-', mat=mat('liso', '#120e0e'))
    c.caja(G(0, .575, 0), (.180, .022, .180), .006, B)
    te = m.parte(mat('escama', '#5a3a34', frec=1.2, rel=.6), hueso='manto_2')
    te.caja(G(0, .78, 0), (.175, .20, .175), .004, B, tx=-.98, tz=-.98)
    m.parte(mat('oro', '#c8983a', sucio=.8), hueso='manto_2').cil(G(0, .47, 0), G(0, .36, 0), .032, .070, .010).elipse(G(0, .345, 0), .020)
    k = m.parte(hi, hueso='manto_2')
    k.caps(G(0, .96, 0), G(0, 1.14, 0), .010, .009).caps(G(-.05, 1.08, 0), G(.05, 1.08, 0), .009, .009)
    # barca destrozada en un brazo y ancla
    P, d = r.K[0]
    w = P[3] + v3(.02, .02, .06)
    C = rot(z=-34, y=20)
    n_ = m.parte(ma, hueso='tent_0_3', k=.006, s=.02)
    n_.elipse(w, v3(.20, .17, .52), C).elipse(w + C @ v3(0, .09, 0), v3(.17, .17, .47), C, op='-', k=.01).plano(w + C @ v3(0, .02, 0), C @ v3(0, 1, 0), op='&').plano(w - C @ v3(0, 0, .14), C @ v3(.3, 0, -1), op='&')
    for z in (.02, .22):
        n_.caja(w + C @ v3(0, -.02, z), (.16, .012, .030), .004, C)
    n_.caps(w + C @ v3(0, -.10, .10), w + C @ v3(.03, .52, .10), .020, .015)
    m.parte(mat('tela', '#b8a888', sucio=1), hueso='tent_0_3').prisma(poli((.02, .46), (.26, .30), (.22, .06), (.12, .13), (.02, .04)), w + C @ v3(0, 0, .10), .008, C)
    P, d = r.K[7]
    cadena_(m, [P[2] + v3(-.16, .05, .10), P[2] + v3(.02, -.16, .19), P[2] + v3(.16, .05, .06), P[2] + v3(.18, -.25, .10), P[2] + v3(.16, -.55, .12)], hi, 'tent_7_2', .052, .017)
    u = P[2] + v3(.16, -.86, .12)
    k = m.parte(hi, hueso='tent_7_2', k=.01)
    k.caps(u + v3(0, .30, 0), u - v3(0, .12, 0), .026, .030).caps(u + v3(-.11, .20, 0), u + v3(.11, .20, 0), .020, .020).tubo(u + v3(-.24, .06, 0), u + v3(0, -.32, 0), u + v3(.24, .06, 0), .030, .024)
    y = m.parte(mu, k=.01, s=.03)
    for i in range(18):  # algas en el manto
        f = al.random() * 6.283
        h = .15 + .85 * al.random()
        c_ = v3(0, 1.20 + .95 * h, -.16 - .55 * h) + v3(np.cos(f) * .55, 0, np.sin(f) * .50)
        y.tubo(c_, c_ + v3(np.cos(f) * .08, -.14, np.sin(f) * .08), c_ + v3(np.cos(f) * .05, -.32 - .2 * al.random(), np.sin(f) * .05), .026, .004, hueso='manto_1')
    return _m(m, 'kraken', 1., brillo='#ffd23a')


def rig_devorador():
    h = [('raiz', None, (0, 0, 0)), ('cuerpo', 'raiz', (0, 2.05, 0)), ('sup', 'cuerpo', (0, 2.05, -.35)), ('inf', 'cuerpo', (0, 2.05, -.35)), ('anillo_1', 'cuerpo', (0, 2.05, 0)), ('anillo_2', 'cuerpo', (0, 2.05, 0)), ('corona', 'cuerpo', (0, 2.05, -.2))]
    K = []
    for i in range(8):
        f = np.radians(i * 45 + 22.5)
        d = v3(np.cos(f), 0, np.sin(f))
        b = v3(0, 1.32, -.28) + d * v3(.46, 0, .36)
        P = [b, b + d * .24 - v3(0, .38, .02), b + d * .28 - v3(0, .80, .06), b + d * (.10 + .3 * (i % 2)) - v3(0, 1.22, .10)]
        for q in range(3):
            h.append((f'tent_{i}_{q}', f'tent_{i}_{q - 1}' if q else 'cuerpo', P[q]))
        K.append(P)
    r = rig_nuevo('devorador', h)
    r.K = K
    return r


def devorador():
    r = rig_devorador()
    m = Modelo('devorador', rig=r, L=2.8)
    m.meta = {'rig': 'devorador', 'marcha': 1}
    m.fino = 340
    al = np.random.default_rng(3)
    ne = mat('lava', '#1a1424', cluz='#ffb04a', brillo=.95, esc=1.1, rel=.9, sombra='#060409', luz='#5a4478')
    ob, bo = mat('cristal', '#17111f', frec=.9, luz='#3e2e5e', arista='#b090ff', rug=.08, metal=.4, brillo=.12, cluz='#8a5aff'), mat('oro', '#dca850')
    sol, hu = luz('#ffcf5a', 1.), mat('hueso', '#e8dcc4', luz='#fffaf0', sombra='#6a5a6a')
    bo_ = mat('lava', '#6a1c22', cluz='#ffb84a', brillo=1.3, esc=.8, rel=.7, sombra='#2a0810')
    o = v3(0, 2.05, 0)
    ab = np.radians(27)  # media apertura
    for h, s in (('sup', 1), ('inf', -1)):
        N = v3(0, np.cos(ab) * s, -np.sin(ab) * 1.)
        N = _u((0, s * np.cos(ab), np.sin(ab) * -1.))
        c = o + v3(0, 0, -.18)
        p = m.parte(ne, k=.05, hueso=h, s=.06)
        p.elipse(o, (.98, .95, .98)).plano(c, -N, op='&', k=.03)
        p.elipse(o + v3(0, 0, .02), (.76, .74, .80), op='-', k=.04, mat=bo_)
        x = v3(1, 0, 0)
        f_ = _u(np.cross(x, N) * s)
        f_ = f_ if f_[2] > 0 else -f_
        t = m.parte(hu, hueso=h, s=.01)
        for k, (rr, n, l, g) in enumerate(((.865, 25, .34, .058), (.700, 19, .24, .044), (.52, 13, .17, .034))):
            for i in range(n):
                a = np.radians(-112 + 224 * i / (n - 1))
                w = x * np.sin(a) + f_ * np.cos(a)
                z = c + f_ * .16 + w * rr * v3(1, 1, 1)
                q = z - o
                if k == 0:
                    z = o + q / np.linalg.norm(q) * .86
                L = l * (.75 + .5 * al.random()) * (.65 + .35 * np.cos(a * .8))
                t.tubo(z + N * .03, z - N * L * .5 + w * .05, z - N * L - w * .03, g, .003)
        # labios de obsidiana con filo dorado
        e = m.parte(ob, hueso=h, k=.01, s=.03)
        for i in range(15):
            a = np.radians(-118 + 236 * i / 14)
            w = x * np.sin(a) + f_ * np.cos(a)
            z = c + f_ * .16 + w * .93
            q = z - o
            z = o + q / np.linalg.norm(q) * .97
            e.prisma(poli((.060, -.07), (.075, .05), (0, .24 + .10 * (i % 2)), esp=True), z, .038, base_y(_u(N * .85 + w * .55), w), bisel=.8)
        for i in range(9):  # ojos menores a lo largo de la frente
            a = np.radians(-80 + 20 * i)
            w = _u(x * np.sin(a) + f_ * np.cos(a) * .75 + N * .85)
            z = o + w * .955
            p.elipse(z, .105 if i == 4 else .078).elipse(z + w * .04, .080 if i == 4 else .058, op='-', k=.01, mat=mat('liso', '#0a0610'))
            y = m.parte(luz('#ffcf5a' if s > 0 else '#c890ff', 1.), hueso=h)
            y.elipse(z + w * .015, .070 if i == 4 else .050).elipse(z + w * .075, v3(.016, .040, .04) * (1.4 if i == 4 else 1), marco(w), op='p', off=.012, mat=mat('liso', '#08040c'))
    # el sol que se tragó
    q = m.parte(fuego('#ffab2a'), hueso='cuerpo', s=.04)
    q.elipse(o + v3(0, 0, -.12), .47)
    f = m.parte(fuego('#ffb83a'), hueso='cuerpo', k=.01)
    for i in range(22):
        y = 1 - 2 * (i + .5) / 22
        a = i * 2.39996
        d = v3(np.sqrt(1 - y * y) * np.cos(a), y, np.sqrt(1 - y * y) * np.sin(a))
        if d[2] < -.5:
            continue
        b = o + v3(0, 0, -.12)
        t_ = _u(np.cross(d, v3(.3, 1, .2))) * .08
        f.tubo(b + d * .44, b + d * .55 + t_, b + d * (.62 + .10 * al.random()) - t_, .045, .003)
    # anillos rotos que giran alrededor
    for k, (h, R0, E) in enumerate((('anillo_1', 1.34, _u((.30, 1., .12))), ('anillo_2', 1.62, _u((-.48, 1., -.22))))):
        B = base_y(E)
        for g0, g1 in (((0, 78), (120, 58), (228, 66), (318, 24)), ((30, 60), (150, 82), (262, 44)))[k]:
            W = B @ rot(y=g0)
            n = m.parte([bo, ob][k], hueso=h, k=.004, s=.05)
            n.toro(o, R0, .058, R=W, arco=g1 * .5, fy=1.5)
        n = m.parte([ob, bo][k], hueso=h, k=.003, s=.03)
        for i in range(16):
            a = i * .3927
            w = B @ v3(np.cos(a), 0, np.sin(a))
            n.prisma(poli((.050, 0), (0, .24 if i % 2 == 0 else .13), esp=True), o + w * (R0 + .035), .030, base_y(w, E), bisel=.7)
        for i in range(8):
            a = i * .785 + .2
            w = B @ v3(np.cos(a), 0, np.sin(a))
            m.parte(sol if k == 0 else luz('#c890ff', 1.), hueso=h).prisma(EMBLEMAS[['sol', 'rombo', 'estrella', 'luna'][i % 4]](.050), o + w * (R0 + .060), .014, marco(w), bisel=.5)
    # corona solar a la espalda
    c = m.parte(fuego('#ffb42a'), hueso='corona', k=.02, s=.04)
    z = o + v3(0, 0, -.55)
    c.toro(z, 1.10, .034, R=rot(x=90))
    for i in range(34):
        a = i * 2 * np.pi / 34
        d = v3(np.cos(a), np.sin(a), 0)
        l = .16 + .52 * al.random() ** 1.8
        t_ = v3(-np.sin(a), np.cos(a), 0) * .08 * (-1) ** i
        c.tubo(z + d * 1.10, z + d * (1.10 + l * .55) + t_, z + d * (1.10 + l) - t_, .050, .002)
    # tentáculos de sombra
    t = m.parte(mat('limo', '#1e1630', frec=.7, rug=.2, luz='#7a58b0', sombra='#07050c'), k=.03, s=.07)
    for i, P in enumerate(r.K):
        Q = curva([o + (P[0] - o) * .75, *P], 3)
        n = len(Q)
        cadena(t, Q, [.150 * (1 - (u / (n - 1)) ** 1.1 * .93) for u in range(n)], [f'tent_{i}_{max(0, min(2, (u - 3) // 3 + (u >= 3) * 0))}' for u in range(n - 1)])
        for u in range(3, n - 1, 2):
            m.parte(luz('#ffb84a', .85), hueso=f'tent_{i}_{min(2, (u - 3) // 3)}').elipse(Q[u] + v3(0, 0, .8 * .150 * (1 - (u / (n - 1)) ** 1.1 * .93)), .022)
    return _m(m, 'devorador', 1., vuela=.2, brillo='#ffcf5a')


# ───────────────────────── Secretos ─────────────────────────
def urraca_reina():
    ne = mat('pluma', '#14161e', esc=.75, luz='#3e6a9a', rel=1.2)
    m = _ave('urraca_reina', ne, ne, mat('pluma', '#1a4456', esc=.7, luz='#5ae0d8'), '#26262e', '#ffe04a', gordo=1.22, cuello=1.25, cola_=1.75, garra='#c8983a')
    j, al = m.j, np.random.default_rng(6)
    bo, bl = mat('oro', '#e4b648'), mat('pluma', '#eceef4', esc=.7)
    ru, za, es = luz('#ff3a5a', .85), luz('#4a9aff', .85), luz('#4affa0', .85)
    G = [ru, za, es, luz('#ffd84a', .85), luz('#c87aff', .85)]
    b = m.parte(bl, k=.04, s=.05)
    b.elipse(j('spine_0') + v3(0, -.07, .06), v3(.175, .15, .24), hueso='spine_0').elipse(j('spine_1') + v3(0, -.05, .08), v3(.13, .13, .13), hueso='spine_1')
    mechones(m, None, bl, [(j('spine_2') + v3(0, -.05, .02), v3(.11, .11, .09))], 22, .12, 'cuerpo', 'spine_2', abajo=(0, -.7, -.7), r=.18)
    h = j('head')
    # corona de plata y cresta
    c = h + v3(0, .105, .0)
    k = m.parte(bo, hueso='head', k=.003, s=.01)
    k.cil(c - v3(0, .015, 0), c + v3(0, .025, 0), .070, .080, .003).cil(c - v3(0, .05, 0), c + v3(0, .06, 0), .060, .068, op='-')
    for i in range(8):
        f = i * .785
        d = v3(np.sin(f), 0, np.cos(f))
        l = .13 if i % 2 == 0 else .08
        k.prisma(poli((.020, 0), (.024, l * .35), (0, l), esp=True), c + d * .075 + v3(0, .015, 0), .006, rot(y=np.degrees(f), x=12), bisel=.7)
        m.parte(G[i % 5], hueso='head').elipse(c + d * .082 + v3(0, .006, 0), .011)
        if i % 2 == 0:
            k.elipse(c + d * .097 + v3(0, .145, 0), .012)
    # collares robados
    for hs, r, n in (('spine_3', .115, 9), ('spine_2', .150, 11), ('spine_1', .205, 12)):
        a_, b_ = j(hs), j({'spine_3': 'head', 'spine_2': 'spine_3', 'spine_1': 'spine_2'}[hs])
        d = _u(b_ - a_)
        o = a_ + (b_ - a_) * .35
        B = base_y(d, (0, 1, 0))
        k = m.parte(bo, hueso=hs, k=.002, s=.01)
        k.toro(o, r, .010, d)
        for i in range(n):
            f = np.radians(-100 + 200 * i / (n - 1))
            w = B @ v3(np.sin(f), 0, -np.cos(f))
            q = o + w * (r + .020)
            m.parte(G[i % 5], hueso=hs).elipse(q, .020 if i % 2 else .014)
            k.toro(q, .021 if i % 2 else .015, .004, w)
    # monedas y llaves colgando de las alas
    for i, w in enumerate(('wing_2_L', 'wing_3_L', 'wing_4_L')):
        o = j(w)
        k = m.parte(bo, hueso=w, sim=True, k=.002, s=.01)
        k.toro(o + v3(.03, 0, 0), .062 - .007 * i, .010, (1, 0, 0))
        for q in range(3):
            c = o + v3(.0 + .035 * q, -.075 - .02 * (q % 2), .01)
            k.caps(o + v3(.0 + .035 * q, -.05, .01), c, .004, .004).cil(c - v3(0, .022, .003), c - v3(0, .022, -.003), .022, None, .002)
    # espejo en la cola: la luna que devolvió
    t = j('tail_1') + v3(0, .055, -.16)
    k = m.parte(bo, hueso='tail_2', k=.003, s=.01)
    k.toro(t, .070, .012, (0, 1, .1))
    m.parte(luz('#f4f8ff', .8), hueso='tail_2').cil(t - v3(0, .006, 0), t + v3(0, .008, 0), .066, None, .003)
    # espuelas doradas
    f = j('Foot_L')
    m.parte(bo, hueso='AnkleLeg_L', sim=True).toro((j('AnkleLeg_L') + f) / 2, .032, .010, f - j('AnkleLeg_L'))
    m.parte(ru, hueso='AnkleLeg_L', sim=True).elipse((j('AnkleLeg_L') + f) / 2 + v3(0, 0, .036), .014)
    return _m(m, 'urraca_reina', .9, vuela=.3)


CRIATURAS = {f.__name__: f for f in (tejedora, lobo_alfa, kragh, nahasha, sekhara, gorbag, leviatan, ulgoth, vyrmathra, dragon_infernal, behemot, tiamorr, kharzul, kraken, devorador, hidra7, urraca_reina)}
