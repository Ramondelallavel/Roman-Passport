"""Los enemigos comunes de Ardehm. Cada función devuelve un Modelo con sus datos en «meta»."""
from bestias import *
from armas import cabeza_martillo

HU = dict(sexo=1, musculo=.62, peso=.42, talla=1.80)


def _m(m, perfil, escala=1., **k):
    m.meta.update(perfil=perfil, escala=escala, **k)
    return m


# ───────────────────────── Bosque de los Condenados ─────────────────────────
def lobo(tono_='#3d3834', luz_='#8a7a66', ojo='#ffd23a', L=2.6, m=None, alfa=False):
    m = m or bestia('lobo', 'fox', L)
    j = m.j
    pe = mat('pelambre', tono_, esc=.8, luz=luz_, rel=.8)
    cl = mat('pelambre', luz_, esc=.8, rel=.7)
    p = m.parte(pe, k=.12, s=.10)
    cadena(p, [j('hips') + v3(0, .02, -.02), j('spine_1'), j('spine_2'), j('chest') + v3(0, 0, .1)], [.23, .21, .245, .27], ['hips', 'spine_1', 'spine_2'])
    p.elipse(j('chest') + v3(0, -.04, .06), v3(.235, .30, .27), hueso='chest')
    cadena(p, [j('spine_3') + v3(0, .02, 0), j('spine_4') + v3(0, .03, 0), j('spine_5'), j('head') + v3(0, 0, -.05)], [.25, .235, .20, .17], ['spine_3', 'spine_4', 'spine_5'])
    b = m.parte(cl, k=.05, s=.08)
    b.elipse(j('stomach') + v3(0, .03, .10), v3(.15, .12, .32), hueso='stomach')
    q = m.parte(pe, k=.05, s=.05, sim=True)
    J = lambda *h: [j(x + '_l') for x in h]
    cadena(q, [j('front_leg_upper_l') + v3(-.02, .16, -.02), *J('front_leg_upper', 'front_leg_lower', 'front_leg_ankle')], [.12, .115, .070, .052], ['front_leg_shoulder_l', 'front_leg_upper_l', 'front_leg_lower_l'])
    cadena(q, [j('back_leg_upper_l') + v3(-.02, .1, .06), *J('back_leg_upper', 'back_leg_lower', 'back_leg_ankle', 'back_leg_foot')], [.15, .155, .095, .052, .050], ['back_leg_upper_l', 'back_leg_upper_l', 'back_leg_lower_l', 'back_leg_ankle_l'])
    f = m.parte(pe, k=.03, s=.03, sim=True)
    g = m.parte(mat('hueso', '#2a2420'), s=.02, sim=True)
    for h, o in (('front_leg_foot_l', j('front_leg_foot_l')), ('back_leg_toe_l', j('back_leg_toe_l') + v3(0, .02, 0))):
        f.elipse(o + v3(0, .015, .03), v3(.075, .055, .10), hueso=h)
        for i in range(3):
            x = (i - 1) * .045
            f.elipse(o + v3(x, 0, .10 - abs(x) * .3), v3(.030, .034, .045), hueso=h)
            g.tubo(o + v3(x, .005, .13 - abs(x) * .3), o + v3(x, .01, .18), o + v3(x * 1.1, -.035, .20), .014, .001, hueso=h)
    p = m.parte(pe, k=.08, s=.08)
    cadena(p, [j('tail_1') + v3(0, .02, .05), j('tail_2'), j('tail_3'), j('tail_4'), j('tail_tip')], [.08, .115, .145, .105, .02], ['tail_1', 'tail_2', 'tail_3', 'tail_4'])
    # crin
    mechones(m, None, pe, [(j('spine_4') + v3(0, .02, -.02), v3(.25, .27, .30))], 46, .20, 'cuerpo', 'spine_4', abajo=(0, -.35, -1))
    mechones(m, None, pe, [(j('spine_2') + v3(0, .03, .0), v3(.23, .23, .42))], 26, .17, 'cuerpo', 'spine_2', abajo=(0, -.5, -1), semilla=5)
    mechones(m, None, pe, [(j('tail_3'), v3(.13, .13, .32))], 20, .18, 'cuerpo', 'tail_3', abajo=(0, -.2, -1), semilla=6)
    cabeza_lobo(m, j('head') + v3(0, .02, .02), .52, pe, ojo, marco(j('head_tip') - j('head') + v3(0, .02, 0)), 'head', 'mouth', claro=cl, oreja=1.15)
    c = m.parte(mat('hueso', '#6a5a4a') if not alfa else luz(ojo, .7), s=.05, k=.01)
    for i in range(6):  # púas de hueso en el lomo
        t = i / 5
        o = j('spine_1') * (1 - t) + j('spine_4') * t + v3(0, .22 + .04 * np.sin(t * 3.1), 0)
        c.tubo(o, o + v3(0, .09, -.03), o + v3(0, .17 + .10 * alfa, -.13), .028, .002, hueso=['spine_1', 'spine_1', 'spine_2', 'spine_2', 'spine_3', 'spine_4'][i])
    return _m(m, 'lobo', .70)


def condenado():
    m, a = humano('condenado', sexo=1, musculo=.35, peso=.18, talla=1.78, esc={'hand': 1.15, 'lowerarm': (1.08, 1)})
    e = a.e
    pi = mat('piel', '#7f8568', sombra='#3e4030', luz='#a5a888', frec=1.8, rel=2.2, sucio=.8, var=.5)
    piel(m, a, pi, malla='cuerpo')
    ojos_luz(m, a, '#c8ff6a')
    pantalon(m, a, mat('tela', '#4a4034'), 1.45, .008, malla='cuerpo')
    camisa(m, a, mat('lino', '#6a614c'), .75, .010, malla='cuerpo')
    p = m.partes[-1]
    p.elipse(a.pecho + v3(.10, -.02, .10) * e, v3(.09, .13, .12) * e, op='-').elipse(a.cintura + v3(-.08, -.03, .1) * e, v3(.07, .10, .1) * e, op='-')
    franja(m, a, mat('soga'), (0, a.pelvis[1] + .05 * e, 0), (.1, 1, 0), .03 * e, .014, malla='cuerpo')
    r = m.parte(mat('corteza', '#4a3a28', esc=.3), k=.01, s=.03)
    al = np.random.default_rng(3)
    for i in range(9):  # raíces que lo atraviesan
        f = i * 2.4
        o = a.hombro * [-1, 1, 1] + v3(.03 * np.cos(f), .02 + .03 * np.sin(f), -.02) * e
        d = v3(-.4 - .5 * al.random(), .6 + .5 * al.random(), (al.random() - .5) * 1.2)
        r.tubo(o, o + d * .10 * e, o + d * .22 * e + v3((al.random() - .5) * .12, .06 * al.random(), 0) * e, .017 * e, .003 * e, hueso='clavicle_r')
    for i in range(3):
        y = a.pecho[1] + (.13 - .11 * i) * e
        r.tubo((-.16 * e, y + .06 * e, a.frente(y, .1) * .7), (0, y, a.frente(y) + .055 * e), (.13 * e, y - .06 * e, a.frente(y, .1) * .7), .013 * e, .008 * e, hueso='spine_03')
    h = m.parte(mat('piel', '#c26a4a', luz='#f0c890'), s=.02, k=.004)
    for x, y, z, s in ((-.13, .17, -.05, 1), (-.09, .20, -.07, .7), (-.17, .14, -.02, .6)):
        o = a.pecho + v3(x, y, z) * e
        h.caps(o, o + v3(0, .04, 0) * s * e, .008 * e, .008 * e, hueso='spine_03').elipse(o + v3(0, .045, 0) * s * e, v3(.032, .018, .032) * s * e, hueso='spine_03')
    pelo(m, a, mat('pelo', '#4a4a38'), 'melena', 'cuerpo')
    garras(m, a, mat('hueso', '#5a5040'), .8)
    return _m(m, 'zombi')


def ahorcado():
    m, a = humano('ahorcado', sexo=1, musculo=.45, peso=.25, talla=1.82)
    e = a.e
    piel(m, a, mat('piel', '#8a8c80', sombra='#45463e', frec=1.6, rel=1.6, sucio=.7), malla='cuerpo')
    camisa(m, a, mat('lino', '#54503e'), 1.5, malla='cuerpo')
    peto_cuero(m, a, mat('cuero', '#4c3a28'), mat('cuero', '#2c2218'), malla='cuerpo')
    pantalon(m, a, mat('tela', '#3a382e'), malla='cuerpo')
    cinturon(m, a, mat('cuero', '#30241a'), mat('hierro'), .05, bolsas=2, malla='cuerpo')
    faldon(m, a, mat('tela', '#4a4a34'), None, .12, .35, rag=.3, malla='cuerpo')
    botas(m, a, mat('cuero', '#3a2c20'), mat('cuero', '#54422e'), 1.3, malla='cuerpo')
    brazales(m, a, mat('cuero', '#4a3826'), mat('cuero', '#2a2018'), 'cuero', malla='cuerpo')
    s = m.parte(mat('lino', '#8a7a58', frec=1.4, var=.8, sucio=.9), hueso='head', k=.03 * e)  # saco
    s.elipse(a.cc + v3(0, .01, 0) * e, v3(.105, .145, .115) * e).elipse(a.cc + v3(0, -.10, .01) * e, v3(.075, .06, .08) * e).elipse(a.cc + v3(.02, .15, -.02) * e, v3(.05, .05, .045) * e)
    for x in (-1, 1):
        s.elipse(a.cc + v3(.040 * x, .012, .115) * e, v3(.022, .020, .03) * e, op='-', mat=mat('liso', '#0c0a08'))
    s.caja(a.cc + v3(0, -.055, .11) * e, v3(.035, .004, .03) * e, op='-', mat=mat('liso', '#0c0a08'))
    m.parte(luz('#ff8a3a'), hueso='head', sim=True).elipse(a.cc + v3(.040, .012, .092) * e, v3(.012, .011, .010) * e)
    so = m.parte(mat('soga', '#b09a68'), k=.006, s=.02)  # soga
    o = v3(0, a.cuello[1] + .035 * e, a.cuello[2] + .01 * e)
    so.toro(o, .072 * e, .017 * e, (0, 1, .15), hueso='neck_01').toro(o - v3(0, .024, 0) * e, .078 * e, .015 * e, (.1, 1, .1), hueso='neck_01')
    for i in range(5):
        so.toro(o + v3(-.075, .02 - .024 * i, .02) * e, .012 * e, .009 * e, hueso='neck_01')
    so.tubo(o + v3(-.075, -.09, .02) * e, o + v3(-.10, -.22, .10) * e, o + v3(-.07, -.36, .10) * e, .012 * e, .012 * e, hueso='spine_03')
    arma_en(m, 'arco', 0, 'hand_l')
    return _m(m, 'arquero')


def arana(c='#2a2226', marca='#c8301e', ojo='#ff5a2a', pelos=True, corona=False, m=None, k=1.25):
    m = m or bestia('arana', 'spider', 1.5)
    j = m.j
    q = mat('quitina', c, frec=1.4, rel=.6)
    ma = mat('quitina', marca, frec=1.4, rel=.5)
    p = m.parte(q, k=.05, s=.05)
    p.elipse(j('spine_1') + v3(0, .07, .06), v3(.185, .13, .21), hueso='spine_1')
    p.elipse(j('head') + v3(0, .06, .02), v3(.135, .11, .135), hueso='head')
    b = m.parte(q, k=.05, s=.06)
    o = j('tail_3') + v3(0, .20, -.10)
    b.elipse(o, v3(.27, .245, .36) * k, rot(x=14), hueso='tail_3').elipse(j('tail_2') + v3(0, .07, 0), v3(.09, .07, .10), hueso='tail_2').elipse(o + v3(0, .02, -.33 * k), v3(.07, .07, .09), hueso='tail_3')
    for z, r in ((-.02, .085), (-.17, .065), (.10, .055)):  # reloj de arena
        for s in (-1, 1):
            b.prisma(poli((0, 0), (r, r * 1.1), (0, r * .75), (-r, r * 1.1)) * [1, s], o + v3(0, .22, z), .3, rot(x=90), op='p', mat=ma, rel=.004)
    q2 = m.parte(q, k=.02, s=.03, sim=True)
    for h, r in (('a', 1.1), ('b', 1), ('c', 1), ('d', 1.05)):
        P = [j(f'leg_{h}_1_l') + v3(-.03, .02, 0), j(f'leg_{h}_1_l'), j(f'leg_{h}_2_l'), j(f'leg_{h}_3_l'), j(f'leg_{h}_tip_l')]
        cadena(q2, P, [.05 * r, .048 * r, .036 * r, .024 * r, .006], [f'leg_{h}_1_l', f'leg_{h}_1_l', f'leg_{h}_2_l', f'leg_{h}_3_l'])
        q2.elipse(P[2], .046 * r, hueso=f'leg_{h}_2_l').elipse(P[3], .032 * r, hueso=f'leg_{h}_3_l')
        for i in (1, 2):
            A, B = P[i], P[i + 1]
            q2.elipse(A * .45 + B * .55, .040 * r / i ** .4, op='p', off=.004, mat=ma, hueso=f'leg_{h}_{i}_l')
        if pelos:
            t = m.parte(mat('pelo', '#15100f'), s=.02, sim=True)
            for i in range(7):
                f = i / 6
                A, B, hh = (P[1], P[2], f'leg_{h}_1_l') if i % 2 else (P[2], P[3], f'leg_{h}_2_l')
                c0 = A * (1 - f) + B * f
                t.tubo(c0, c0 + v3(.01, .045, .01), c0 + v3(.035, .075, -.02), .008, .001, hueso=hh)
    f = m.parte(mat('quitina', '#5a1a14'), sim=True, s=.02, k=.01)
    f.elipse(j('teeth_l') + v3(-.02, .02, -.02), v3(.045, .045, .055), hueso='teeth_l').tubo(j('teeth_l') + v3(0, 0, .02), j('teeth_tip_l') + v3(.03, .02, .06), j('teeth_tip_l') + v3(-.03, -.06, .06), .028, .002, hueso='teeth_l')
    y = m.parte(luz(ojo, .95), hueso='head', sim=True, s=.01)
    for x, yy, z, r in ((.036, .100, .132, .026), (.082, .098, .104, .020), (.044, .138, .102, .016), (.100, .066, .088, .014)):
        y.elipse(j('head') + v3(x, yy, z), r)
    if pelos:
        mechones(m, None, mat('pelo', c, luz='#5a4a4a'), [(o, v3(.27, .245, .36) * k)], 80, .11, 'cuerpo', 'tail_3', abajo=(0, .3, -1), r=.09)
    return _m(m, 'arana', 1.05)


def bruja(verde=True):
    m, a = humano('bruja', sexo=0, edad={'old': .9, 'young': .1}, musculo=.35, peso=.25, talla=1.66, esc={'hand': 1.25, 'lowerarm': (1.1, .9)},
                  det={'nose/nose-hump-incr': .9, 'nose/nose-point-down': .9, 'nose/nose-scale-vert-incr': .8, 'chin/chin-prominent-incr': 1., 'cheek/l-cheek-volume-decr': 1., 'cheek/r-cheek-volume-decr': 1.})
    e = a.e
    te = mat('tela', '#3a4030', sombra='#1c1e16')
    piel(m, a, mat('piel', '#93a070', sombra='#4c5434', frec=1.6, rel=1.8, sucio=.6), malla='cuerpo')
    ojos_luz(m, a, '#d8ff4a')
    tunica(m, a, te, None, 1.85, .17, 1.8, .07, rag=.22, n=10, malla='cuerpo')
    esclavina(m, a, mat('tela', '#5a4a2e'), None, 'cuerpo', .20, .25)
    franja(m, a, mat('soga'), (0, a.pelvis[1] + .09 * e, 0), (0, 1, 0), .03 * e, .02, malla='cuerpo')
    for i in range(3):
        calavera(m, (-.09 * e + .07 * e * i, a.pelvis[1] + .03 * e, a.frente(a.pelvis[1] + .05 * e) + .03 * e), .032 * e, mat('hueso'), 'cuerpo', 'pelvis')
    sombrero(m, a, te, mat('cuero', '#6a5030'), 'cuerpo', .40, .23)
    pelo(m, a, mat('pelo', '#a8a898'), 'largo', 'cuerpo')
    hojas(m, a, mat('pluma', '#5a7030'), a.hombro + v3(-.02, .03, 0) * e, v3(.10, .06, .10) * e, 12, 'cuerpo', 'hombro_l', .08, hacia=(.7, -.6, 0))
    garras(m, a, mat('hueso', '#4a4430'), 1.1)
    arma_en(m, 'baston', 3)
    return _m(m, 'mago')


def ent(m=None, a=None, jefe=0):
    if m is None:
        m, a = sin_cuerpo('ent', sexo=1, musculo=.7, peso=.5, talla=1.8, esc={'upperarm': (1.25, 1), 'lowerarm': (1.35, 1), 'hand': 1.6, 'thigh': (.85, 1), 'calf': (.85, 1), 'neck_01': (.7, 1)})
    e, j, al = a.e, m.rig.j, np.random.default_rng(4)
    co = mat('corteza', '#4e3d2b', esc=.55)
    ra = mat('corteza', '#5e4a33', esc=.35)
    li = luz('#ffb03a' if not jefe else '#ff6a2a', .95)
    t = m.parte(co, k=.05 * e, s=.05)
    t.caps(a.pelvis - v3(0, .06, 0) * e, a.cintura, .15 * e, .145 * e, hueso='pelvis').caps(a.cintura, a.pecho + v3(0, .10, 0) * e, .15 * e, .19 * e, hueso='spine_02').elipse(a.pecho + v3(0, .13, .0) * e, v3(.25, .15, .18) * e, hueso='spine_03')
    t.caps(a.pecho + v3(0, .15, .02) * e, a.cc + v3(0, .02, .02) * e, .15 * e, .125 * e, hueso='neck_01').cil(a.cc + v3(0, -.03, .01) * e, a.cc + v3(0, .17, -.01) * e, .125 * e, .14 * e, .02 * e, hueso='head')
    for i in range(9):  # astillas de la copa rota
        f = i * .7
        o = a.cc + v3(.11 * np.cos(f), .15, .11 * np.sin(f) - .01) * e
        t.tubo(o, o + v3(0, .06, 0) * e, o + v3(.02 * np.cos(f), .10 + .10 * al.random(), .02 * np.sin(f)) * e, .032 * e, .004 * e, hueso='head')
    f = lambda x, y, z: a.cc + v3(x, y, z) * e  # rostro
    for s in (-1, 1):
        t.elipse(f(.048 * s, .025, .125), v3(.036, .026, .055) * e, rot(z=-22 * s), op='-', mat=mat('liso', '#1a0e06'), hueso='head')
        t.tubo(f(.012 * s, .040, .135), f(.05 * s, .075, .150), f(.10 * s, .070, .105), .016 * e, .010 * e, hueso='head')
    t.tubo(f(-.075, -.075, .105), f(0, -.045, .165), f(.075, -.08, .105), .018 * e, .012 * e, op='-', mat=mat('liso', '#1a0e06'), hueso='head')
    t.tubo(f(0, .03, .135), f(0, .0, .175), f(0, -.03, .145), .015 * e, .022 * e, hueso='head')
    m.parte(li, hueso='head', sim=True).elipse(f(.048, .022, .098), v3(.022, .015, .02) * e, rot(z=-22))
    m.parte(li.de(emite=.7) if hasattr(li, 'de') else li, hueso='head').tubo(f(-.06, -.075, .085), f(0, -.05, .135), f(.06, -.08, .085), .012 * e, .010 * e)
    r = m.parte(ra, k=.012 * e, s=.03, sim=True)  # extremidades de raíces trenzadas
    for A, B, rr, h in ((a.hombro - v3(.05, 0, 0) * e, a.codo, .085, 'upperarm_l'), (a.codo, a.muneca, .080, 'lowerarm_l'), (a.cadera + v3(0, .06, 0) * e, a.rodilla, .105, 'thigh_l'), (a.rodilla, a.tobillo, .090, 'calf_l')):
        d = B - A
        R = base_y(d)
        r.caps(A, B, rr * .72 * e, rr * .62 * e, hueso=h)
        for i in range(5):
            f0, f1 = i * 1.257, i * 1.257 + 2.2
            u = lambda q, k: R @ v3(np.cos(q) * rr * k * e, 0, np.sin(q) * rr * k * e)
            r.tubo(A + u(f0, .8), (A + B) / 2 + u((f0 + f1) / 2, 1.25), B + u(f1, .75), .032 * e, .024 * e, hueso=h)
    for i in range(6):
        fi = i * 1.047
        o = a.hombro + v3(.02, .04, 0) * e
        r.tubo(o + v3(0, .02, 0), o + v3(.09, .11 + .05 * np.sin(fi), .10 * np.cos(fi)) * e, o + v3(.10 + .08 * al.random(), .20 + .16 * al.random(), .16 * np.cos(fi)) * e, .030 * e, .004 * e, hueso='hombro_l')
    for i in range(4):  # dedos
        o = a.muneca + v3(.03, 0, (i - 1.5) * .030) * e
        r.tubo(o, o + v3(.10, .035, (i - 1.5) * .02) * e, o + v3(.21, -.03, (i - 1.5) * .03) * e, .026 * e, .004 * e, hueso='middle_01_l' if i else 'thumb_01_l')
    for i in range(5):
        fi = -1.2 + i * .6
        o = v3(a.tobillo[0], .05 * e, a.tobillo[2])
        r.tubo(o + v3(0, .04, 0) * e, o + v3(.10 * np.sin(fi), .03, .10 * np.cos(fi)) * e, o + v3(.17 * np.sin(fi), -.045, .19 * np.cos(fi)) * e, .036 * e, .008 * e, hueso='foot_l')
    ho = mat('pluma', '#5a5a2a' if not jefe else '#6a4a2a', esc=.6)
    hojas(m, a, ho, a.hombro + v3(.02, .06, 0) * e, v3(.17, .13, .17) * e, 24, 'cuerpo', 'hombro_l', .12, hacia=(.6, -.7, 0))
    hojas(m, a, mat('pluma', '#6a7a34', esc=.6), a.pecho + v3(0, .12, -.10) * e, v3(.20, .16, .12) * e, 18, 'cuerpo', 'spine_03', .11, sim=False)
    mu = m.parte(mat('limo', '#6a7a3a', rug=.9), s=.04, k=.01)
    for i in range(7):
        q = al.random(3) - .5
        mu.elipse(a.pecho + v3(q[0] * .4, .02 + q[1] * .3, .15 + q[2] * .08) * e, v3(.06, .035, .04) * e, hueso='spine_03')
    return _m(m, 'pesado', 1.75)


def fatuo(c='#7affd0', nucleo_='#eafff8'):
    r = rig_nuevo('fatuo', [('raiz', None, (0, 0, 0)), ('cuerpo', 'raiz', (0, 1.0, 0)), ('cola_1', 'cuerpo', (0, .80, -.05)), ('cola_2', 'cola_1', (0, .55, -.12)), ('mano_l', 'cuerpo', (.22, .95, .08))])
    m = Modelo('fatuo', rig=r, L=1.0)
    m.meta = {'rig': 'fatuo', 'marcha': 1}
    p = m.parte(mat('espectro', c, emite=.28, cluz=c, sombra='#0e5a58'), k=.08, s=.08)
    o = v3(0, 1.0, 0)
    p.elipse(o, v3(.20, .22, .19), hueso='cuerpo').caps(o + v3(0, -.05, -.02), (0, .72, -.07), .17, .10, hueso='cola_1').tubo((0, .74, -.06), (0, .55, -.16), (.03, .30, -.12), .10, .01, hueso='cola_2')
    for i in range(6):
        f = i * 1.047
        p.tubo(o + v3(.12 * np.cos(f), .10, .10 * np.sin(f)), o + v3(.17 * np.cos(f), .28, .15 * np.sin(f)), o + v3(.05 * np.cos(f + .8), .44 + .08 * (i % 2), .05 * np.sin(f + .8) - .05), .07, .004, hueso='cuerpo')
    n = m.parte(luz(nucleo_, 1.), hueso='cuerpo')
    n.elipse(o + v3(0, .0, .10), v3(.12, .13, .10))
    k = m.parte(mat('liso', '#06302a', sucio=0), hueso='cuerpo', sim=True)
    k.elipse(o + v3(.055, .03, .185), v3(.026, .042, .02), rot(z=-10)).elipse(o + v3(0, -.065, .185), v3(.030, .020, .02))
    q = m.parte(mat('espectro', c, emite=.3, cluz=c, sombra='#0e5a58'), k=.02, sim=True, hueso='mano_l')
    q.tubo(v3(.18, .93, .06), v3(.28, .92, .12), v3(.30, 1.02, .20), .035, .012)
    m.vuelo = True
    return _m(m, 'fatuo', 1.0, vuela=.2, brillo=c)


# ───────────────────────── Montañas de Hierro ─────────────────────────
def saqueador():
    m, a = humano('saqueador', sexo=1, musculo=.85, peso=.6, talla=1.86, esc={'hand': 1.1})
    e = a.e
    hi, bo, cu = mat('hierro', '#66625e'), mat('hierro', '#4a3a30'), mat('cuero', '#4a3222')
    pe = mat('pelambre', '#5a4a3c', esc=.55)
    piel(m, a, '#b88a6c', malla='cuerpo')
    ojos(m, a, '#6a5a3a', malla='cuerpo')
    camisa(m, a, mat('malla', '#5a5854'), 1.0, malla='cuerpo')
    peto_cuero(m, a, cu, hi, malla='cuerpo')
    franja(m, a, mat('cuero', '#2e2018'), (0, a.pecho[1] + .08 * e, 0), (.72, .69, 0), .06 * e, .020, 'cuerpo', borde=hi, corta=((0, a.pecho[1], 0), (a.hombro[0] * .92, .25 * e, .5)))
    cinturon(m, a, mat('cuero', '#2e2018'), hi, .07, malla='cuerpo', bolsas=2)
    hombreras(m, a, 'piel', pe, hi, None, 1.0, 'cuerpo')
    hombreras(m, a, 'placas', hi, bo, 'pinchos', 1.05, 'cuerpo', lados=(1, 0))
    pantalon(m, a, mat('cuero', '#4a3a2c'), malla='cuerpo', suelto=.06)
    faldar_piel(m, a, pe, .17, 'cuerpo', 1)
    botas(m, a, cu, hi, 1.35, malla='cuerpo', pelo=pe)
    brazales(m, a, hi, bo, 'placas', 'cuerpo')
    casco_abierto(m, a, hi, bo, 'cuerpo', cuernos=mat('hueso', '#8a7a62'), tam_c=.8)
    barba(m, a, mat('pelo', '#5a3420'), .15, 'cuerpo')
    arma_en(m, 'espada', 1)
    arma_en(m, 'escudo', 0, 'lowerarm_l')
    return _m(m, 'guerrero')


def ballestero():
    m, a = humano('ballestero', sexo=1, musculo=.6, peso=.55, talla=1.70, esc={'hand': 1.1})
    e = a.e
    cu, hi, la = mat('cuero', '#6a4a2c'), mat('hierro', '#6a6660'), mat('oro', '#a8763a')
    piel(m, a, '#c09070', malla='cuerpo')
    ojos(m, a, '#5a4a3a', malla='cuerpo')
    camisa(m, a, mat('lino', '#7a6a4c'), 1.8, malla='cuerpo')
    peto_cuero(m, a, cu, mat('cuero', '#3a281a'), malla='cuerpo')
    delantal(m, a, mat('cuero', '#4e3624'), la, 'cuerpo', .45, .15)
    cinturon(m, a, mat('cuero', '#2e2018'), la, .06, malla='cuerpo', bolsas=4)
    hombreras(m, a, 'cuero', cu, la, None, .95, 'cuerpo')
    pantalon(m, a, mat('tela', '#4a463c'), malla='cuerpo')
    botas(m, a, mat('cuero', '#3a2a1c'), hi, 1.3, malla='cuerpo')
    guantes(m, a, mat('cuero', '#3a2a1c'), malla='cuerpo')
    c = m.parte(la, hueso='head', k=.01)  # casco de minero con lámpara
    c.elipse(a.cc + v3(0, .045, -.005) * e, v3(a.cr[0] + .024 * e, .115 * e, a.cr[2] + .022 * e)).elipse(a.cc + v3(0, .040, -.005) * e, v3(a.cr[0] + .014 * e, .107 * e, a.cr[2] + .012 * e), op='-')
    c.plano(a.cc + v3(0, .03, 0) * e, (0, -1, .1), op='&')
    c.cil(a.cc + v3(0, .028, -.005) * e, a.cc + v3(0, .040, -.005) * e, .135 * e, None, .004)
    c.cil(a.cc + v3(0, .085, .105) * e, a.cc + v3(0, .085, .150) * e, .030 * e, .036 * e, .004)
    m.parte(luz('#ffd27a', 1.), hueso='head').elipse(a.cc + v3(0, .085, .148) * e, v3(.028, .028, .008) * e)
    barba(m, a, mat('pelo', '#8a8078'), .07, 'cuerpo')
    arma_en(m, 'ballesta', 1)
    return _m(m, 'ballestero')


def trasgo():
    m, a = humano('trasgo', sexo=1, musculo=.55, peso=.3, talla=1.30, esc={'head': 1.45, 'hand': 1.55, 'foot': 1.35, 'thigh': (.8, 1), 'calf': (.85, 1), 'lowerarm': (1.2, .95), 'neck_01': (.7, 1.1)},
                  det={'nose/nose-scale-vert-incr': 1., 'nose/nose-hump-incr': 1., 'chin/chin-prominent-incr': 1., 'nose/nose-point-down': .8})
    e = a.e
    pi = mat('piel', '#6f8a42', sombra='#38481e', luz='#9ab45e', frec=2, rel=1.4)
    piel(m, a, pi, malla='cuerpo')
    b = ojos_luz(m, a, '#ffe03a', 1.35)
    g = m.parte(pi, malla='cuerpo', hueso='head', sim=True, k=.015 * e)  # orejas y nariz
    c, cr = a.cc, a.cr / e
    g.prisma(poli((-.02, -.035), (.10, -.03), (.26, .06), (.12, .05), (-.02, .045)) * e, c + v3(cr[0] - .01, .01, -.01) * e, .010 * e, rot(y=20, z=12), bisel=.5)
    n = m.parte(pi, malla='cuerpo', hueso='head', k=.02 * e)
    n.tubo(c + v3(0, -.01, cr[2] - .01) * e, c + v3(0, -.02, cr[2] + .07) * e, c + v3(0, -.065, cr[2] + .10) * e, .026 * e, .012 * e)
    d = m.parte(mat('hueso', '#d8cc9a'), hueso='head', sim=True)
    for x in (.02, .045):
        d.tubo(c + v3(x, -.095, cr[2] - .015) * e, c + v3(x, -.08, cr[2] + .01) * e, c + v3(x * 1.1, -.05, cr[2]) * e, .009 * e, .001)
    peto_cuero(m, a, mat('cuero', '#6a4a2a'), mat('cuero', '#3a281a'), malla='cuerpo')
    faldon(m, a, mat('tela', '#7a5a34'), None, .13, .26, rag=.3, malla='cuerpo')
    cinturon(m, a, mat('cuero', '#33241a'), mat('hierro'), .06, malla='cuerpo', bolsas=4)
    vendas(m, a, mat('venda', '#8a7a5a'), 1.2, 1.9, 'cuerpo')
    gafas(m, a, mat('oro', '#a87a3a'), luz('#ffb05a', .3), 'cuerpo')
    # mochila de barriles
    k = m.parte(mat('madera', '#7a5634'), hueso='spine_03', k=.004)
    y, z = a.pecho[1] + .08 * e, a.espalda(a.pecho[1] + .08 * e) - .09 * e
    k.cil((0, y - .12 * e, z), (0, y + .12 * e, z), .085 * e, None, .012 * e)
    h = m.parte(mat('hierro'), hueso='spine_03')
    for q in (-.08, .08):
        h.cil((0, y + (q - .012) * e, z), (0, y + (q + .012) * e, z), .091 * e, None, .004)
    h.tubo((0, y + .11 * e, z), (.02 * e, y + .18 * e, z), (.05 * e, y + .20 * e, z), .008 * e, .006 * e)
    m.parte(luz('#ffb03a', 1.), hueso='spine_03').elipse((.055 * e, y + .205 * e, z), .018 * e)
    garras(m, a, mat('hueso', '#4a4430'), .8, .8)
    arma_en(m, 'dagas', 1)
    return _m(m, 'trasgo')


def golem_piedra(magma=False):
    m, a = sin_cuerpo('golem', sexo=1, musculo=1, peso=.6, talla=1.75, esc={'upperarm': (1.2, 1), 'lowerarm': (1.35, 1), 'hand': 1.4, 'thigh': (.78, 1), 'calf': (.72, 1), 'clavicle': 1.35, 'neck_01': (.5, 1)})
    e = a.e
    if not magma:
        mt = mat('roca', '#77716a', esc=.45, rel=.7, frec=.8)
        go = golem(m, a, mt, mat('roca', '#4a4038', esc=.4), luz('#ffb03a', 1.), 'roca', 1.12, puno=1.25)
        for o, h, s, n in ((a.hombro + v3(.02, .16, -.04) * e, 'hombro_l', True, 5), (a.pecho + v3(0, .26, -.14) * e, 'spine_03', False, 7), (a.codo + v3(.16, .10, 0) * e, 'lowerarm_l', True, 4)):
            cristales(m, mat('cristal', '#ffa83a', emite=.45, cluz='#ffb84a', frec=1.5), o, .20 * e, n, 'cuerpo', h, (.2 if s else 0, 1, -.35), sim=s)
        v = m.parte(mat('oro', '#c08a3c', rug=.35), s=.02, k=.01)
        for i in range(5):
            v.elipse(a.pecho + v3(.20 * np.cos(i * 2.2), .06 + .10 * np.sin(i * 1.7), .20) * e, v3(.045, .03, .025) * e, hueso='spine_03')
    else:
        mt = mat('lava', '#3a2e2c', esc=.6, rel=.7, cluz='#ff6a14', brillo=1.)
        golem(m, a, mt, mat('lava', '#ff7a1a', emite=.75, cluz='#ff8a24', esc=.4), luz('#ffd04a', 1.), 'roca', 1.18, puno=1.35)
        c = m.parte(luz('#ffb02a', 1.), hueso='spine_03')
        c.elipse(a.pecho + v3(0, .10, .19) * e, v3(.075, .085, .05) * e)
        t = m.parte(mat('roca', '#2c2422', esc=.4), k=.01, s=.02)
        for i in range(6):
            f = i * 1.047
            t.tubo(a.pecho + v3(.10 * np.cos(f), .10 + .11 * np.sin(f), .17) * e, a.pecho + v3(.12 * np.cos(f), .10 + .13 * np.sin(f), .26) * e, a.pecho + v3(.055 * np.cos(f), .10 + .06 * np.sin(f), .27) * e, .035 * e, .006 * e, hueso='spine_03')
        for x, z, l in ((.10, -.12, .30), (-.10, -.12, .26), (0, -.16, .36)):
            o = a.pecho + v3(x, .24, z) * e
            t.cil(o, o + v3(x * .3, l, -.06) * e, .055 * e, .035 * e, .01, hueso='spine_03')
            m.parte(luz('#ff8a24', 1.), hueso='spine_03').elipse(o + v3(x * .3, l, -.06) * e, v3(.028, .02, .028) * e)
    return _m(m, 'pesado', 1.75)


def _ave(n, cuerpo_, alas_c, punta, pico, ojo, L=1.8, gordo=1., cuello=1., cresta=None, cola_=1., calvo=None, garra='#5a5040', bat=False):
    m = bestia(n, 'bird', L)
    m.fino = 360
    j = m.j
    p = m.parte(cuerpo_, k=.06, s=.06)
    g = gordo
    cadena(p, [j('hips') + v3(0, .03, 0), j('spine_0') + v3(0, .0, 0), j('spine_1') + v3(0, .01, 0), j('spine_2') + v3(0, .02, 0)], [.13 * g, .165 * g, .165 * g, .11 * g], ['hips', 'spine_0', 'spine_1'])
    ca = calvo or cuerpo_
    c = m.parte(ca, k=.04, s=.05)
    cadena(c, [j('spine_2'), j('spine_3'), j('head')], [.095 * g * cuello, .075 * cuello, .085], ['spine_2', 'spine_3'])
    c.elipse(j('head') + v3(0, .02, .03), v3(.085, .085, .11), hueso='head')
    if not bat:
        b = m.parte(mat('hueso', pico, frec=2), k=.01, s=.01)
        b.tubo(j('head') + v3(0, .02, .11), j('mouth_upper') + v3(0, .035, .08), j('mouth_upper_tip') + v3(0, -.03, 0), .045, .006, hueso='mouth_upper')
        b.tubo(j('head') + v3(0, -.03, .10), j('mouth_lower') + v3(0, .02, .02), j('mouth_lower_tip') + v3(0, .035, -.02), .028, .005, hueso='mouth_lower')
    o = m.parte(luz(ojo, .9), hueso='head', sim=True)
    o.elipse(j('head') + v3(.062, .045, .085), v3(.018, .020, .022))
    # alas
    W = ['wing_1_L', 'wing_2_L', 'wing_3_L', 'wing_4_L', 'wing_5_L', 'wing_tip_L']
    P = [j(w) for w in W]

    def piel_(V, idx):
        w = np.zeros((len(V), len(idx)))
        x = np.abs(V[:, 0])
        X = [q[0] for q in P]
        for l, q in (('L', V[:, 0] >= 0), ('R', V[:, 0] < 0)):
            pr = np.ones(len(V))
            for i in range(4, 0, -1):
                t = np.clip((x - X[i] + .07) / .14, 0, 1)
                w[q, idx[f'wing_{i + 1}_{l}']] = (pr * t)[q]
                pr = pr * (1 - t)
            w[q, idx[f'wing_1_{l}']] = pr[q]
        return w
    h = m.parte(cuerpo_, k=.03, piel=piel_, sim=True)
    cadena(h, [P[0] - v3(.03, 0, 0), *P[1:5], P[5]], [.06, .050, .042, .034, .026, .008])
    y = .665
    if bat:
        F = [(P[1][0] - .30, P[1][2] - .10)] + [(q[0], q[2] + .02) for q in P[1:]] + [(1.30, -.42), (1.22, -.62), (1.02, -.46), (.86, -.70), (.70, -.50), (.46, -.66), (.34, -.44), (.10, -.40)]
        mm = m.parte(alas_c, piel=piel_, sim=True)
        mm.prisma(poli(*[(x, z) for x, z in F]), (0, y - .005, 0), .010, rot(x=90))
        for a_, b_ in ((P[3], (1.22, y, -.62)), (P[3], (.86, y, -.70)), (P[2], (.46, y, -.66))):
            h.tubo(a_, (np.asarray(a_) + b_) / 2 + v3(.05, .01, 0), b_, .020, .006)
    else:
        al = m.parte(alas_c, piel=piel_, sim=True, k=.002)
        fp = m.parte(punta, piel=piel_, sim=True, k=.002)
        n1 = 13
        for i in range(n1):  # rémiges
            t = i / (n1 - 1)
            x = .16 + (P[4][0] + .05 - .16) * t
            z = np.interp(x, [q[0] for q in P], [q[2] for q in P])
            an = np.radians(-4 + 62 * t ** 2.2)
            l = .40 + .12 * t + (.10 if t > .7 else 0)
            d = v3(np.sin(an), 0, -np.cos(an))
            (fp if t > .45 else al).prisma(poli((.02, 0), (.052, l * .25), (.050, l * .85), (0, l), esp=True), (x, y - .004 * (i % 2), z), .005, base_y(d, (0, 1, 0)), bisel=.1)
        for i in range(11):  # coberteras
            t = i / 10
            x = .14 + 1.02 * t
            z = np.interp(x, [q[0] for q in P], [q[2] for q in P])
            an = np.radians(-2 + 40 * t ** 2)
            d = v3(np.sin(an), 0, -np.cos(an))
            al.prisma(poli((.03, 0), (.06, .10), (.05, .19), (0, .24), esp=True), (x, y + .012, z + .02), .006, base_y(d, (0, 1, 0)), bisel=.15)
        co = m.parte(punta, k=.002, s=.05)
        for i in range(7):
            an = np.radians((i - 3) * 11)
            d = v3(np.sin(an), .06, -np.cos(an))
            co.prisma(poli((.02, 0), (.045, .12), (.05, .36 * cola_), (0, .43 * cola_), esp=True), j('tail_1') + v3((i - 3) * .014, .01 - .003 * abs(i - 3), -.06), .006, base_y(d, (0, 1, 0)), hueso='tail_2', bisel=.12)
    l = m.parte(mat('escama', garra, frec=2, rel=.4), sim=True, k=.01, s=.02)
    t = m.parte(cuerpo_, sim=True, k=.02, s=.03)
    t.caps(j('LowerLeg_L') + v3(0, .02, 0), j('AnkleLeg_L'), .062, .030, hueso='LowerLeg_L')
    l.caps(j('AnkleLeg_L'), j('Foot_L'), .020, .018, hueso='AnkleLeg_L')
    F0 = j('Foot_L')
    for x, z in ((0, .16), (.06, .13), (-.06, .13), (0, -.09)):
        l.tubo(F0, F0 + v3(x * .5, .03, z * .5), F0 + v3(x, -.015, z), .017, .004, hueso='Toes_L' if z > 0 else 'Foot_L')
    return m


def murcielago():
    pe = mat('pelambre', '#3a2e34', esc=.45, luz='#6a5560')
    m = _ave('murcielago', pe, mat('piel', '#5a3a44', sombra='#2a161e', frec=1.5, rel=2), None, None, '#ff5a3a', gordo=.95, bat=True, garra='#2a2024')
    j = m.j
    h = j('head')
    q = m.parte(pe, hueso='head', sim=True, k=.02)
    q.prisma(poli((.055, 0), (.07, .12), (0, .27), (-.04, .10), (-.03, 0)), h + v3(.055, .06, .0), .012, rot(z=-16, y=20), bisel=.4)
    n = m.parte(mat('piel', '#7a4a50'), hueso='head', k=.01)
    n.elipse(h + v3(0, .0, .13), v3(.045, .038, .035)).prisma(poli((.03, 0), (0, .07), esp=True), h + v3(0, .02, .155), .008, bisel=.5)
    d = m.parte(mat('hueso', '#efe6cc'), hueso='head', sim=True)
    d.tubo(h + v3(.022, -.035, .135), h + v3(.022, -.06, .145), h + v3(.018, -.095, .13), .011, .001)
    mechones(m, None, pe, [(j('spine_1') + v3(0, .0, .05), v3(.15, .15, .22))], 26, .10, 'cuerpo', 'spine_1', abajo=(0, -.6, -1))
    return _m(m, 'volador', .72, vuela=1.1)


def capataz():
    m, a = humano('capataz', sexo=1, musculo=.75, peso=1., talla=1.98, esc={'hand': 1.2, 'neck_01': (.7, 1.2)}, det={'stomach/stomach-pregnant-incr': .7})
    e = a.e
    cu, hi = mat('cuero', '#4a3020'), mat('hierro', '#5e5a56')
    piel(m, a, '#b5805f', malla='cuerpo')
    franja(m, a, mat('cuero', '#2c1e16'), (0, a.pecho[1] + .10 * e, 0), (.7, .7, 0), .075 * e, .012, 'cuerpo', borde=hi, corta=((0, a.pecho[1], 0), (a.hombro[0] * .92, .27 * e, .5)))
    franja(m, a, mat('cuero', '#2c1e16'), (0, a.pecho[1] + .10 * e, 0), (-.7, .7, 0), .075 * e, .014, 'cuerpo', borde=hi, corta=((0, a.pecho[1], 0), (a.hombro[0] * .92, .27 * e, .5)))
    delantal(m, a, cu, hi, 'cuerpo', .55, .2)
    cinturon(m, a, mat('cuero', '#2c1e16'), hi, .10, malla='cuerpo', off=.024)
    pantalon(m, a, mat('tela', '#3a3630'), malla='cuerpo')
    botas(m, a, mat('cuero', '#2e221a'), hi, 1.3, malla='cuerpo')
    brazales(m, a, hi, mat('hierro', '#3a3430'), 'placas', 'cuerpo', 'pinchos')
    guantes(m, a, mat('cuero', '#2e221a'), malla='cuerpo')
    hombreras(m, a, 'placas', hi, mat('hierro', '#3a3430'), 'pinchos', 1.15, 'cuerpo', lados=(1, 0))
    capucha(m, a, mat('cuero', '#2a1e18'), hi, 'cuerpo', punta=.2, cuello=False)
    media_mascara(m, a, hi, mat('hierro', '#3a3430'), 'cuerpo')
    ojos_luz(m, a, '#ff7a2a', .9)
    k = m.parte(mat('oro', '#b08a44'), hueso='pelvis', s=.02, k=.003)  # llaves
    o = v3(a.torso(a.pelvis[1])[1] * .8, a.pelvis[1] - .02 * e, a.frente(a.pelvis[1], .1) + .02 * e)
    k.toro(o, .045 * e, .007 * e, (0, 0, 1))
    for i in range(3):
        q = o + v3((i - 1) * .035, -.045, 0) * e
        k.caps(q, q - v3(0, .09, 0) * e, .007 * e, .007 * e).toro(q, .016 * e, .006 * e, (0, 0, 1)).caja(q - v3(-.012, .08, 0) * e, v3(.014, .010, .005) * e, .002)
    ca = m.parte(hi, k=.002)
    for i in range(7):  # cadena cruzada
        t = i / 6
        ca.toro(a.hombro * [-.7, 1, 0] * (1 - t) + v3(.12 * e, a.pelvis[1] + .06 * e, 0) * t + v3(0, .02, a.frente(a.pecho[1] + .1 * e - .3 * e * t, .05) + .045 * e), .022 * e, .008 * e, (1, .3, 0) if i % 2 else (0, .4, 1), hueso='spine_03' if t < .5 else 'spine_01')
    arma_en(m, 'maza', 1)
    return _m(m, 'bruto')


def escarabajo(c='#3a4a52', br='#ffb03a', cuerno=True):
    m = bestia('escarabajo', 'spider', 1.6)
    j = m.j
    q = mat('quitina', c, frec=1.1, metal=.55, rug=.25, luz='#8aa8b4')
    d = mat('quitina', '#221e24', frec=1.6, luz='#5a5058')
    bo = mat('oro', '#c08a44')
    b = m.parte(q, k=.02, s=.06, hueso='tail_1')
    o, r = v3(0, .26, -.36), v3(.47, .37, .60)
    b.elipse(o, r)
    b.plano((0, .14, 0), (0, -1, 0), op='&')
    b.prisma(poli((.010, .8), (.010, -.8), esp=True), o, .6, rot(x=90), op='-', off=.004, mat=d)
    for i in range(4):
        b.elipse(o, r * (.46 + .14 * i), op='p', modo=2, off=.007, rel=-.008, mat=d)
    b.elipse(o + v3(.24, .22, -.05), v3(.08, .4, .14), rot(z=-30), op='p', sim=True, mat=bo, rel=.008)
    b.elipse(o + v3(.26, .10, -.34), v3(.07, .3, .09), rot(z=-40), op='p', sim=True, mat=bo, rel=.008)
    v = m.parte(d, k=.05, s=.06)
    v.elipse(v3(0, .14, -.34), v3(.39, .12, .52), hueso='tail_1').elipse(j('spine_1') + v3(0, .06, .05), v3(.25, .12, .22), hueso='spine_1')
    t = m.parte(q, k=.03, s=.04)
    t.elipse(v3(0, .29, .15), v3(.40, .25, .24), hueso='spine_2').plano((0, .14, 0), (0, -1, 0), op='&')
    t.elipse(v3(0, .29, .15), v3(.40, .25, .24) * .72, op='p', modo=2, off=.008, rel=.007, mat=bo, hueso='spine_2')
    h = m.parte(d, k=.03, s=.03, hueso='head')
    h.elipse(j('head') + v3(0, .09, .18), v3(.20, .14, .17))
    if cuerno:
        k = m.parte(q, k=.02, hueso='head')
        k.tubo(j('head') + v3(0, .16, .24), j('head') + v3(0, .20, .64), j('head') + v3(0, .60, .80), .085, .036)
        for s in (-1, 1):
            k.tubo(j('head') + v3(0, .56, .78), j('head') + v3(.09 * s, .66, .84), j('head') + v3(.20 * s, .66, .94), .036, .004)
        t.tubo(v3(0, .48, .20), v3(0, .72, .34), v3(0, .68, .60), .065, .006, hueso='spine_2')
    f = m.parte(d, sim=True, k=.01, s=.02)
    f.tubo(j('teeth_l') + v3(0, .02, .10), j('teeth_l') + v3(.14, .02, .25), j('teeth_l') + v3(-.02, .02, .36), .040, .003, hueso='teeth_l')
    m.parte(luz(br, 1.), hueso='head', sim=True).elipse(j('head') + v3(.140, .115, .27), .036)
    l = m.parte(d, k=.02, s=.03, sim=True)
    for g, z in (('a', 1.35), ('b', 1.3), ('d', 1.4)):
        P = [j(f'leg_{g}_1_l') + v3(-.04, .02, 0), j(f'leg_{g}_1_l'), j(f'leg_{g}_2_l'), j(f'leg_{g}_3_l'), j(f'leg_{g}_tip_l')]
        cadena(l, P, [.07 * z, .065 * z, .055 * z, .040 * z, .012], [f'leg_{g}_1_l', f'leg_{g}_1_l', f'leg_{g}_2_l', f'leg_{g}_3_l'])
        for i in range(3):
            c0 = P[2] + (P[3] - P[2]) * (.2 + .3 * i)
            l.tubo(c0, c0 + v3(.03, -.05, 0), c0 + v3(.06, -.10, .01), .018, .001, hueso=f'leg_{g}_2_l')
    return _m(m, 'arana', 1.0)


# ───────────────────────── Desierto de las Cenizas ─────────────────────────
def escorpion(c='#6a2e1e', br='#ff7a2a', m=None, tam=1., torso_=False):
    m = m or bestia('escorpion', 'spider', 1.7)
    j, r = m.j, m.rig
    if 'aguijon_1' not in r.i:
        A = [v3(0, .20, -.62), v3(0, .42, -.84), v3(0, .72, -.90), v3(0, 1.02, -.78), v3(0, 1.20, -.50), v3(0, 1.16, -.20)]
        for i in range(5):
            r.anade(f'aguijon_{i + 1}', f'aguijon_{i}' if i else 'tail_2', A[i], A[i + 1] - A[i])
        for s, l in ((1, 'l'), (-1, 'r')):
            r.anade(f'pinza_1_{l}', 'spine_2', v3(.16 * s, .16, .20), (1, 0, 0))
            r.anade(f'pinza_2_{l}', f'pinza_1_{l}', v3(.52 * s, .30, .48), (0, 0, 1))
            r.anade(f'pinza_3_{l}', f'pinza_2_{l}', v3(.46 * s, .26, .90), (0, 0, 1))
        m.A = A
    A = m.A
    m.meta['extra'] = 'escorpion'
    q = mat('quitina', c, frec=1.2, rel=.8)
    d = mat('quitina', '#2a1814', frec=1.6)
    lv = mat('lava', '#4a1c10', frec=3, cluz=br, emite=.35)
    b = m.parte(q, k=.02, s=.05)
    b.elipse(j('spine_1') + v3(0, .11, .10), v3(.29, .15, .27), hueso='spine_1')
    for i in range(5):
        z = -.06 - .125 * i
        b.elipse(v3(0, .20 + .01 * i, z), v3(.315 - .034 * i, .155 - .012 * i, .100), rot(x=-10), hueso=['hips', 'tail_1', 'tail_1', 'tail_2', 'tail_2'][i])
    e = m.parte(lv, k=.03, s=.05)
    e.caps(v3(0, .17, -.02), v3(0, .19, -.56), .165, .095, hueso='tail_1')
    t = m.parte(q, k=.012, s=.04)
    for i in range(5):  # cola segmentada
        for f in (.25, .75):
            c0 = A[i] + (A[i + 1] - A[i]) * f
            t.elipse(c0, v3(.125, .112, .098) * (1 - .07 * i), base_y(A[i + 1] - A[i]), hueso=f'aguijon_{i + 1}')
        e.caps(A[i], A[i + 1], .075, .066, hueso=f'aguijon_{i + 1}')
    t.elipse(A[5] + v3(0, .02, .04), v3(.115, .115, .145), hueso='aguijon_5')
    m.parte(mat('lava', '#ff7a2a', emite=.8, cluz=br, frec=2), hueso='aguijon_5').tubo(A[5] + v3(0, .03, .10), A[5] + v3(0, .02, .32), A[5] + v3(0, -.26, .33), .060, .002)
    p = m.parte(q, k=.02, s=.04, sim=True)  # pinzas
    P1, P2, P3 = j('pinza_1_l'), j('pinza_2_l'), j('pinza_3_l')
    cadena(p, [P1, (P1 + P2) / 2 + v3(.02, .06, 0), P2], [.080, .085, .078], ['pinza_1_l', 'pinza_1_l'])
    p.caps(P2, P3 - v3(0, 0, .22), .080, .11, hueso='pinza_2_l').elipse(P3 - v3(0, 0, .13), v3(.17, .13, .20), hueso='pinza_2_l')
    p.tubo(P3 + v3(.08, 0, -.06), P3 + v3(.17, .0, .18), P3 + v3(.0, 0, .40), .085, .006, hueso='pinza_2_l').tubo(P3 + v3(-.09, 0, -.04), P3 + v3(-.17, .0, .16), P3 + v3(-.04, 0, .36), .064, .005, hueso='pinza_3_l')
    l = m.parte(d, k=.02, s=.03, sim=True)
    for g in ('b', 'c', 'd', 'a'):
        P = [j(f'leg_{g}_1_l') + v3(-.03, .03, 0), j(f'leg_{g}_1_l'), j(f'leg_{g}_2_l'), j(f'leg_{g}_3_l'), j(f'leg_{g}_tip_l')]
        cadena(l, P, [.062, .058, .048, .035, .008], [f'leg_{g}_1_l', f'leg_{g}_1_l', f'leg_{g}_2_l', f'leg_{g}_3_l'])
        l.elipse(P[2], .046, hueso=f'leg_{g}_2_l')
    if not torso_:
        h = m.parte(d, k=.02, hueso='head')
        h.elipse(j('head') + v3(0, .08, .07), v3(.165, .11, .125))
        h.tubo(j('teeth_l') + v3(0, .02, -.03), j('teeth_l') + v3(.05, .0, .05), j('teeth_l') + v3(-.04, -.03, .10), .028, .004, sim=True, hueso='teeth_l')
        o = m.parte(luz(br, 1.), hueso='head', sim=True)
        o.elipse(j('head') + v3(.055, .155, .140), .028).elipse(j('head') + v3(.115, .115, .135), .019)
    return _m(m, 'escorpion', 1.0)


def nomada():
    m, a = humano('nomada', sexo=1, musculo=.6, peso=.32, talla=1.80)
    e = a.e
    te, t2, bo = mat('lino', '#b5a27c'), mat('tela', '#7a3a2a'), mat('oro', '#b88a3c')
    piel(m, a, '#8a5a3c', malla='cuerpo')
    ojos_luz(m, a, '#ffb04a', .8, k=.8)
    tunica(m, a, te, None, 1.6, .12, 1.7, .05, rag=.12, malla='cuerpo')
    pantalon(m, a, mat('lino', '#8a7a5c'), 1.9, malla='cuerpo')
    faldon(m, a, t2, bo, .09, .55, malla='cuerpo', off=.045)
    cinturon(m, a, mat('cuero', '#4a2c1c'), bo, .07, malla='cuerpo', bolsas=2, off=.03)
    franja(m, a, mat('cuero', '#4a2c1c'), (0, a.pecho[1] + .05 * e, 0), (.72, .69, 0), .045 * e, .024, 'cuerpo', borde=bo, corta=((0, a.pecho[1], 0), (a.hombro[0] * .9, .26 * e, .5)))
    hombreras(m, a, 'cuero', mat('cuero', '#5a3622'), bo, None, .95, 'cuerpo', lados=(1, 0))
    q = m.parte(te, hueso='head', k=.012 * e)  # turbante
    c = a.cc
    for i in range(6):
        q.toro(c + v3(0, .055 + .018 * i, -.01) * e, (.098 - .010 * i) * e, .024 * e, (.22 * (-1) ** i, 1, .16 - .05 * i), fz=1.16)
    q.elipse(c + v3(0, .07, -.01) * e, v3(.095, .09, .11) * e)
    m.parte(luz('#4ae8d8', .8), hueso='head').elipse(c + v3(0, .075, .128) * e, v3(.016, .020, .010) * e)
    media_mascara(m, a, t2, None, 'cuerpo')
    bufanda(m, a, t2, colas=2, malla='cuerpo', largo=.55)
    vendas(m, a, mat('venda', '#a8956e'), 1.3, 1.95, 'cuerpo')
    botas(m, a, mat('cuero', '#5a3a24'), mat('cuero', '#7a5434'), 1.4, malla='cuerpo', punta=.03)
    capa(m, a, mat('tela', '#8a6a48'), None, 1.6, 56, .25, malla='cuerpo')
    arma_en(m, 'espada', 2)
    return _m(m, 'espadachin')


def cultista(jefe=False):
    m, a = humano('cultista', sexo=1, musculo=.45, peso=.3, talla=1.82)
    e = a.e
    te, t2, bo = mat('tela', '#2a1c1e'), mat('tela', '#b0481e'), mat('oro', '#d09a3c')
    fu = luz('#ff8a2a', 1.)
    tunica(m, a, te, t2, 1.82, .16, 1.8, .065, rag=.06, malla='cuerpo')
    guantes(m, a, mat('piel', '#6a4a3a'), malla='cuerpo')
    zapato(m, a, mat('cuero', '#2a1a14'), bo, malla='cuerpo')
    esclavina(m, a, t2, bo, 'cuerpo', .22)
    faldon(m, a, t2, bo, .075, .62, atras=False, emblema='sol', malla='cuerpo', off=.05)
    cinturon(m, a, mat('cuero', '#3a2018'), bo, .05, forma='sol', gema=fu, malla='cuerpo', off=.03)
    capucha(m, a, te, bo, 'cuerpo', punta=.6)
    q = m.parte(bo, hueso='head', k=.004)  # máscara solar
    o = a.cc + v3(0, -.005, a.cr[2] / e + .022) * e
    q.prisma(disco(.082 * e, 22, .92), o, .010 * e, curva=.13 * e, bisel=.6)
    for i in range(12):
        f = i * np.pi / 6
        d = v3(np.sin(f), np.cos(f), 0)
        q.prisma(poli((.014, 0), (0, .055 if i % 2 else .085), esp=True) * e, o + d * .078 * e - v3(0, 0, .012 * e), .006 * e, base_y(d), bisel=.5)
    for s in (-1, 1):
        q.elipse(o + v3(.031 * s, .016, .01) * e, v3(.017, .011, .04) * e, rot(z=-12 * s), op='-', mat=mat('liso', '#140806'))
    m.parte(fu, hueso='head', sim=True).elipse(o + v3(.031, .016, -.008) * e, v3(.012, .008, .008) * e)
    m.parte(fu, hueso='head').elipse(o + v3(0, .058, .012) * e, v3(.012, .012, .006) * e)
    arma_en(m, 'baston', 2)
    return _m(m, 'mago')


def elemental_fuego(hielo=False):
    m, a = sin_cuerpo('elemental', sexo=1, musculo=.8, peso=.4, talla=1.85, esc={'upperarm': (1.1, 1), 'lowerarm': (1.2, 1), 'hand': 1.4, 'neck_01': (.7, 1)})
    e, al = a.e, np.random.default_rng(6)
    if hielo:
        ro, fu, ll = mat('hielo', '#4a8ec4', esc=.5), mat('hielo', '#6ab4e0', emite=.12, cluz='#c8f4ff', esc=.4, sombra='#1e4a78'), None
    else:
        ro, fu = mat('lava', '#4a2a20', esc=.45, cluz='#ff7a1a'), mat('lava', '#c8400e', emite=.38, cluz='#ffb42a', esc=.45, sombra='#6a1606', luz='#ffd05a')
    n = m.parte(fu, k=.05 * e, s=.05)
    n.elipse(a.pecho + v3(0, .09, 0) * e, v3(.17, .16, .13) * e, hueso='spine_03').caps(a.pecho, a.pelvis, .12 * e, .085 * e, hueso='spine_01').elipse(a.cc, v3(.085, .115, .095) * e, hueso='head').caps(a.pecho + v3(0, .15, 0) * e, a.cc, .08 * e, .06 * e, hueso='neck_01')
    s = m.parte(fu, k=.03 * e, s=.04, sim=True)
    cadena(s, [a.hombro, a.codo, a.muneca, a.muneca + v3(.12, 0, 0) * e], [.075 * e, .055 * e, .06 * e, .05 * e], ['upperarm_l', 'lowerarm_l', 'hand_l'])
    # cola de llamas o carámbanos en lugar de piernas
    f = m.parte(fu, k=.03 * e, piel='falda')
    y0 = a.pelvis[1]
    if not hielo:
        for i in range(9):
            q = i * .698
            b = v3(.06 * np.cos(q), 0, .055 * np.sin(q)) * e
            f.tubo(v3(0, y0 + .02 * e, 0) + b, v3(0, y0 * .5, 0) + b * 2.6, v3(0, y0 * (.10 + .2 * al.random()), 0) + b * 1.1, .075 * e, .006 * e)
    else:
        for i in range(8):
            q = i * .785
            b = v3(.065 * np.cos(q), 0, .06 * np.sin(q)) * e
            l = y0 * (.55 + .4 * al.random())
            m.parte(ro, piel='falda').prisma(poli((.055 * e, 0), (.045 * e, l * .5), (0, l), esp=True), v3(0, y0 + .04 * e, 0) + b, .045 * e, base_y(v3(b[0] * 2.2 / e, -1, b[2] * 2.2 / e)), bisel=.9)
    P = lambda h, **o: m.parte(ro, k=.012 * e, hueso=h, s=.02, **o)
    g = lambda k=20: rot(*(al.random(3) - .5) * 2 * k)

    def losa(p, c, r):
        if hielo:
            p.prisma(poli((r[0], -r[1] * .4), (r[0] * .6, r[1]), (-r[0] * .5, r[1] * .8), (-r[0], -.1 * r[1]), (-r[0] * .3, -r[1])), c, r[2], g(), bisel=1.1)
        else:
            p.caja(c, r, min(r) * .4, g(), tx=.15)
    for x, y, z, r in ((.10, .13, .09, .085), (-.10, .13, .09, .085), (0, .03, .11, .07), (.13, .10, -.08, .09), (-.13, .10, -.08, .09), (0, .16, -.10, .08)):
        losa(P('spine_03'), a.pecho + v3(x, y, z) * e, v3(r, r * .85, .045) * e)
    losa(P('spine_01'), a.cintura + v3(0, -.02, .09) * e, v3(.07, .05, .035) * e)
    losa(P('hombro_l', sim=True), a.hombro + v3(.03, .06, 0) * e, v3(.115, .085, .11) * e)
    losa(P('upperarm_l', sim=True), (a.hombro + a.codo) / 2 + v3(.03, .01, 0) * e, v3(.08, .055, .06) * e)
    for t in (.35, .75):
        losa(P('lowerarm_l', sim=True), a.codo + (a.muneca - a.codo) * t, v3(.085, .075, .08) * e)
    for i in range(4):
        P('middle_01_l' if i else 'thumb_01_l', sim=True).tubo(a.muneca + v3(.05, 0, (i - 1.5) * .032) * e, a.muneca + v3(.14, .02, (i - 1.5) * .045) * e, a.muneca + v3(.23, -.03, (i - 1.5) * .04) * e, .026 * e, .003 * e)
    h = P('head')
    losa(h, a.cc + v3(0, .05, .07) * e, v3(.085, .035, .04) * e)
    losa(h, a.cc + v3(0, -.08, .06) * e, v3(.06, .035, .045) * e)
    for sg in (-1, 1):
        for i in range(2):
            o = a.cc + v3(.055 * sg, .07 + .02 * i, -.02 - .05 * i) * e
            h.tubo(o, o + v3(.05 * sg, .06, -.02) * e, o + v3(.035 * sg, .17 - .04 * i, .01) * e, .030 * e, .003 * e)
    m.parte(luz('#fff2b0' if not hielo else '#f0fdff', 1.), hueso='head', sim=True).elipse(a.cc + v3(.034, .008, .086) * e, v3(.022, .012, .014) * e, rot(z=-16))
    if not hielo:
        k = m.parte(fu, k=.02 * e, hueso='head')
        for i in range(6):
            q = i * 1.047
            k.tubo(a.cc + v3(.05 * np.cos(q), .06, .05 * np.sin(q) - .01) * e, a.cc + v3(.07 * np.cos(q), .17, .06 * np.sin(q) - .03) * e, a.cc + v3(.02 * np.cos(q), .27 + .04 * (i % 2), -.05) * e, .035 * e, .003 * e)
    else:
        cristales(m, ro, a.pecho + v3(0, .22, -.10) * e, .24 * e, 7, 'cuerpo', 'spine_03', (0, 1, -.5))
        cristales(m, ro, a.hombro + v3(.03, .11, 0) * e, .17 * e, 4, 'cuerpo', 'hombro_l', (.4, 1, 0), sim=True)
    return _m(m, 'elemental', 1.15, vuela=.12)


def _serpiente(n, c, vi, ojo, capucha_=True, gr=1., L=1.7, m=None, patron_=None):
    m = m or bestia(n, 'snake', L)
    j = m.j
    es, ve = mat('escama', c, frec=1.3, rel=.6), mat('escama', vi, frec=1.0, rel=.4)
    T = [f'tail{i:02d}' for i in range(1, 21)]
    P = [j('neck') + v3(0, 0, .02)] + [j(t) for t in T] + [j('tail_tip')]
    R = [.075, .085] + [(.095 + .025 * np.sin(np.pi * min(1, i / 9))) * (1 if i < 9 else max(.10, 1 - ((i - 9) / 11.5) ** 1.3)) for i in range(20)]
    R = [r * gr for r in R]
    p = m.parte(es, k=.02, s=.07)
    cadena(p, P, R[:len(P)], ['neck'] + T)
    for i in range(21):
        a_, b_ = P[i], P[i + 1]
        p.caps(a_ - v3(0, R[i] * .55, 0), b_ - v3(0, R[i + 1] * .55, 0), R[i] * .75, R[i + 1] * .75, op='p', off=.006, mat=ve, rel=.001, hueso=(['neck'] + T)[i])
        if patron_ and i % 2 == 0 and i < 19:
            p.prisma(EMBLEMAS['rombo'](R[i] * 1.15), a_ * .5 + b_ * .5, .3, rot(x=90), op='p', mat=patron_, rel=.003, hueso=(['neck'] + T)[i])
    if capucha_:
        q = m.parte(es, k=.03, s=.05)
        q.elipse(j('neck') + v3(0, .02, -.09), v3(.20, .035, .20) * gr, hueso='neck')
        q.elipse(j('neck') + v3(0, .055, -.09), v3(.13, .02, .13) * gr, op='p', mat=patron_ or ve, off=.004, hueso='neck')
    return m


def vibora():
    m = _serpiente('vibora', '#a8824c', '#e0cc98', '#ffb02a', patron_=mat('escama', '#5a3320', frec=1.3, rel=.6))
    j = m.j
    cabeza_dragon(m, j('head') + v3(0, .02, .0), .24, mat('escama', '#a8824c', frec=2.4, rel=.3), mat('escama', '#e0cc98', frec=2.4, rel=.2), '#ffd23a', cuernos='arriba', hueso='head', boca='mouth', puas=False, hocico=.8, cuerno=mat('hueso', '#5a3320'))
    return _m(m, 'serpiente', .85)


def momia(rey=False):
    m, a = humano('momia', sexo=1, musculo=.45, peso=.2, talla=1.86, esc={'hand': 1.1})
    e = a.e
    ve = mat('venda', '#b8a888', sucio=.95, var=.7)
    piel(m, a, mat('piel', '#4a3a30', sombra='#241a16', frec=1.6, rel=2), malla='cuerpo')
    p = m.parte(ve, piel='cuerpo', malla='cuerpo')
    p.cuerpo(.010 * e, .004).cuerpo(.009 * e, 'cabeza').cuerpo(.006 * e, 'manos')
    f = a.cc
    p.elipse(f + v3(.03, .015, .10) * e, v3(.055, .026, .06) * e, rot(z=-8), op='-').elipse(a.pecho + v3(-.10, .02, .12) * e, v3(.07, .09, .1) * e, op='-').elipse(a.codo + v3(.08, 0, .06) * e, v3(.09, .05, .05) * e, op='-')
    al = np.random.default_rng(2)
    for i in range(26):  # vueltas de venda
        y = .08 * e + (a.cmax[1] - .10 * e) * i / 26
        p.plano((0, y, 0), v3((al.random() - .5) * .9, 1, (al.random() - .5) * .6), op='p', modo=2, off=.002 * e, rel=-.004 * e)
    ojos_luz(m, a, '#ff9a3a', 1.2)
    t = m.parte(ve, s=.03, k=.004, piel=None)
    for o, d, h in ((a.muneca - v3(.05, .04, 0) * e, v3(-.03, -.34, .03), 'lowerarm_l'), (a.cintura + v3(.10, 0, .10) * e, v3(.05, -.40, .06), 'pelvis'), (a.cc + v3(-.07, .0, -.08) * e, v3(-.06, -.35, -.10), 'head'), (a.codo * [-1, 1, 1] - v3(0, .05, 0) * e, v3(0, -.28, 0), 'upperarm_r')):
        t.prisma(poli((.02, 0), (.022, .5), (.012, 1.), esp=True) * [e, np.linalg.norm(d) * e], o, .003 * e, base_y(d), hueso=h)
    bo = mat('oro', '#b88a3a', sucio=.9)
    q = m.parte(bo, piel='cuerpo', malla='cuerpo')  # pectoral
    q.cuerpo(.022 * e, .012)
    q.cil((0, a.cuello[1] - .20 * e, 0), (0, a.cuello[1] + .015 * e, 0), .19 * e, .19 * e, op='&').cil((0, a.cuello[1] - .4 * e, a.cuello[2]), (0, a.cuello[1] + .3 * e, a.cuello[2]), .105 * e, op='-').plano((0, a.cuello[1] - .13 * e, 0), (0, -1, 0), op='&')
    for i in range(3):
        q.toro((0, a.cuello[1] - .08 * e, a.cuello[2]), (.12 + .025 * i) * e, .010 * e, fy=30, op='p', mat=luz('#4ae8d8', .3) if i % 2 else mat('tela', '#2a4a7a'), rel=.002)
    faldon(m, a, mat('tela', '#6a5a3a'), bo, .10, .42, atras=False, rag=.3, malla='cuerpo')
    return _m(m, 'zombi')


def buitre():
    pl = mat('pluma', '#3a302a', esc=.7, luz='#6a5a4a')
    m = _ave('buitre', pl, pl, mat('pluma', '#1e1816', esc=.7, luz='#4a3c32'), '#c8a860', '#ffb02a', gordo=1.1, cuello=.72, calvo=mat('piel', '#c07a6a', sombra='#7a3a34', frec=2, rel=2), garra='#8a7a5a')
    mechones(m, None, mat('pluma', '#c8bca4', esc=.6), [(m.j('spine_2') + v3(0, 0, -.02), v3(.13, .13, .08))], 30, .10, 'cuerpo', 'spine_2', abajo=(0, -.8, -.5), r=.22)
    mechones(m, None, pl, [(m.j('spine_0') + v3(0, .0, .02), v3(.17, .17, .26))], 34, .13, 'cuerpo', 'spine_0', abajo=(0, -.4, -1), r=.22)
    return _m(m, 'volador', .95, vuela=1.2)


# ───────────────────────── Pantanos Oscuros ─────────────────────────
def hombre_lagarto(c='#4e6a3a', vi='#b8b078', n='hombre_lagarto', chaman_=False):
    m, a = humano(n, sexo=1, musculo=.8, peso=.42, talla=1.84, esc={'hand': 1.25, 'neck_01': (1.25, 1.35), 'foot': 1.2})
    e = a.e
    es, ve = mat('escama', c, rel=.7), mat('escama', vi, frec=.8, rel=.6)
    p = m.parte(es, piel='cuerpo', k=.01)
    p.cuerpo(.006 * e, .010).cuerpo(.004 * e, 'manos').plano((0, a.menton - .02 * e, 0), (0, 1, 0), op='&')
    p.elipse(a.cintura + v3(0, .02, a.torso(a.cintura[1])[2]) * v3(1, 1, 1) + v3(0, 0, .02) * e, v3(.11, .32, .10) * e, op='p', mat=ve, rel=.003)
    c0 = a.cc + v3(0, .0, .0) * e
    q = m.parte(es, k=.03 * e, hueso='neck_01')
    q.caps(a.cuello - v3(0, .02, 0) * e, c0 - v3(0, .02, .03) * e, .075 * e, .07 * e)
    cabeza_dragon(m, c0 + v3(0, .02, .0) * e, .215 * e, es.de(frec=1.6), ve.de(frec=1.6), '#ffd02a', cuernos='ninguno', cuerno=mat('hueso', '#6a5a40'), hocico=1.05)
    cr = m.parte(mat('piel', '#b84a2a' if not chaman_ else '#3a8a7a', frec=2, rel=2), s=.03)  # cresta
    for i in range(6):
        t = i / 5
        o = c0 * (1 - t) + (a.pecho + v3(0, .12, a.espalda(a.pecho[1] + .12 * e) - a.pecho[2])) * t + v3(0, .055 * (1 - t), -.03) * e
        cr.prisma(poli((-.03, 0), (.03, 0), (.015, .10 - .008 * i), (-.05, .085 - .008 * i)) * e, o, .006 * e, rot(y=90, x=0) @ rot(z=30 + 60 * t), hueso='head' if i < 2 else 'neck_01' if i < 4 else 'spine_03', bisel=.4)
    cola(m, a, es, .85, .085, mat('hueso', '#6a5a40'))
    garras(m, a, mat('hueso', '#3a3428'), .9, 1.1)
    cinturon(m, a, mat('cuero', '#4a3822'), mat('hueso'), .06, malla='cuerpo', forma='garra')
    faldon(m, a, mat('cuero', '#5a4a2c'), None, .11, .34, rag=.2, malla='cuerpo')
    if not chaman_:
        ca = mat('quitina', '#6a5a3a', frec=.8)
        hombreras(m, a, 'placas', ca, mat('hueso', '#b0a078'), 'pinchos', 1.05, 'cuerpo')
        brazales(m, a, ca, mat('hueso', '#b0a078'), 'placas', 'cuerpo')
        franja(m, a, mat('cuero', '#3a2c1c'), (0, a.pecho[1] + .08 * e, 0), (.72, .69, 0), .05 * e, .014, 'cuerpo', corta=((0, a.pecho[1], 0), (a.hombro[0] * .92, .25 * e, .5)))
        arma_en(m, 'lanza', 3)
        return _m(m, 'lancero')
    hu = mat('hueso')
    faldar_piel(m, a, mat('pluma', '#4a5a2a', esc=.6), .24, 'cuerpo')
    esclavina(m, a, mat('pluma', '#7a5a2a', esc=.8), None, 'cuerpo', .2, .3)
    for i in range(7):  # collar de dientes
        f = np.radians(-60 + 20 * i)
        o = v3(np.sin(f) * .12, a.pecho[1] / e + .165 - .06 * np.cos(f), np.cos(f) * .115 + .03) * e
        m.parte(hu, hueso='spine_03').tubo(o, o + v3(0, -.03, .012) * e, o + v3(0, -.065, .0) * e, .011 * e, .001)
    for i in range(7):  # penacho
        f = np.radians(-66 + 22 * i)
        d = v3(np.sin(f), np.cos(f), -.35)
        m.parte(mat('pluma', ['#c84a2a', '#d8a83a', '#2a9a8a'][i % 3]), hueso='head').prisma(EMBLEMAS['hoja'](.115 * e), c0 + v3(0, .07, -.05) * e + d * .10 * e, .004 * e, base_y(d), bisel=.3)
    calavera(m, a.hombro + v3(.03, .07, .02) * e, .07 * e, hu, 'cuerpo', 'hombro_l', rot(y=30, x=-10), sim=True, ojos_=luz('#b6ff3c'))
    arma_en(m, 'baston', 3)
    return _m(m, 'mago')


def rig_sapo(k=1.):
    return rig_nuevo('sapo', [('raiz', None, (0, 0, 0)), ('cuerpo', 'raiz', (0, .55, -.10)), ('cabeza', 'cuerpo', (0, .72, .35)), ('mandibula', 'cabeza', (0, .52, .30)), ('garganta', 'cabeza', (0, .42, .45)),
                              ('brazo_1_l', 'cuerpo', (.42, .50, .32)), ('brazo_2_l', 'brazo_1_l', (.58, .24, .42)), ('pata_1_l', 'cuerpo', (.40, .42, -.38)), ('pata_2_l', 'pata_1_l', (.78, .46, -.10)), ('pata_3_l', 'pata_2_l', (.66, .06, -.52))])


def sapo(rey=False):
    m = Modelo('sapo', rig=rig_sapo(), L=1.7)
    m.meta = {'rig': 'sapo', 'marcha': 1}
    al = np.random.default_rng(5)
    c = '#5f7038' if not rey else '#6a7a3a'
    pi, vi = mat('limo', c, frec=.7, rel=.8, rug=.35, sombra='#2c3618'), mat('piel', '#c0b478', frec=.9, rel=2, rug=.4)
    p = m.parte(pi, k=.14, s=.12)
    p.elipse((0, .56, -.12), (.52, .44, .56), hueso='cuerpo').elipse((0, .66, .34), (.44, .30, .34), hueso='cabeza')
    p.caja((0, .565, .62), (.40, .014, .40), .01, op='-', k=.03, mat=mat('piel', '#7a2a30', rug=.3))
    v = m.parte(vi, k=.10, s=.08)
    v.elipse((0, .40, .36), (.38, .20, .30), hueso='mandibula').elipse((0, .30, .28), (.34, .22, .28), hueso='garganta').elipse((0, .36, -.05), (.44, .30, .42), hueso='cuerpo')
    v.plano((0, .552, 0), (0, 1, 0), op='&', k=.02)
    o = m.parte(pi, k=.05, sim=True, hueso='cabeza')
    o.elipse((.24, .92, .32), (.13, .12, .13))
    y = m.parte(luz('#ffc42a' if not rey else '#ffe03a', .85), sim=True, hueso='cabeza')
    y.elipse((.27, .945, .36), (.105, .095, .105))
    y.elipse((.305, .955, .445), (.050, .016, .03), op='p', off=.012, mat=mat('liso', '#120c04'))
    l = m.parte(pi, k=.05, s=.06, sim=True)
    cadena(l, [(.36, .54, .30), (.58, .24, .42), (.60, .06, .52)], [.15, .095, .085], ['brazo_1_l', 'brazo_2_l'])
    cadena(l, [(.32, .44, -.36), (.80, .46, -.08), (.66, .08, -.52), (.72, .05, -.18)], [.22, .15, .09, .07], ['pata_1_l', 'pata_2_l', 'pata_3_l'])
    for b, h, z in ((v3(.60, .045, .52), 'brazo_2_l', 1), (v3(.74, .045, -.16), 'pata_3_l', 1.25)):
        for i in range(4):
            f = np.radians(-40 + 27 * i)
            t = b + v3(np.sin(f) * .20, -.01, np.cos(f) * .24) * z
            l.tubo(b, (b + t) / 2 + v3(0, .03, 0), t, .042, .018, hueso=h).elipse(t, (.036, .022, .036), hueso=h)
    w = m.parte(mat('limo', '#8a9a4a' if not rey else '#a8a040', frec=1, rug=.3), k=.03, s=.06)  # verrugas
    for i in range(30):
        z, f = .1 + .85 * al.random(), al.random() * 6.283
        d = v3(np.sqrt(1 - z * z) * np.cos(f), z, np.sqrt(1 - z * z) * np.sin(f))
        w.elipse(v3(0, .56, -.12) + d * v3(.52, .44, .56), .030 + .045 * al.random(), hueso='cuerpo')
    if rey:
        b = m.parte(mat('oro', '#d8a83a', sucio=.7), hueso='cabeza', k=.006)
        b.cil((0, .93, .08), (0, 1.03, .06), .27, .30, .012).cil((0, .90, .08), (0, 1.2, .06), .24, .28, op='-')
        for i in range(9):
            f = i * .698
            q = v3(.285 * np.sin(f), 1.02, .06 + .285 * np.cos(f))
            b.prisma(poli((.07, 0), (.05, .10), (0, .20), esp=True), q, .014, rot(y=np.degrees(f)), bisel=.5)
            m.parte(luz(['#ff4a4a', '#4affa0', '#5ab0ff'][i % 3], .7), hueso='cabeza').elipse(q + v3(.012 * np.sin(f), -.04, .012 * np.cos(f)), .028)
        cp = m.parte(mat('tela', '#6a2a4a'), hueso='cuerpo', k=.02)
        cp.falda((0, .98, -.18), (.30, .28), (.70, .78), .72, .018, n=9, amp=.05, arco=110, rag=.15, ex=.6, R=rot(y=180))
        mechones(m, None, mat('pelambre', '#e8e0d0', esc=.8), [((0, .92, -.16), v3(.40, .09, .34))], 34, .12, 'cuerpo', 'cuerpo', abajo=(0, -1, 0), r=.3)
        co = m.parte(mat('oro', '#d8a83a'), hueso='garganta')
        for i in range(9):
            f = np.radians(-64 + 16 * i)
            co.toro((.40 * np.sin(f), .34 - .10 * np.cos(f), .28 + .36 * np.cos(f)), .045, .014, (np.cos(f), .3 * (-1) ** i, -np.sin(f)))
        m.parte(luz('#ff3a5a', .9), hueso='garganta').elipse((0, .14, .63), (.06, .075, .04))
    return _m(m, 'sapo', .95 if not rey else 1.)


def totem():
    r = rig_nuevo('fijo', [('raiz', None, (0, 0, 0)), ('cuerpo', 'raiz', (0, .2, 0))])
    m = Modelo('totem', rig=r, L=2.0)
    m.meta = {'rig': 'fijo', 'marcha': 1}
    ma, hu = mat('corteza', '#5a4a30', esc=.5), mat('hueso')
    p = m.parte(ma, k=.03, hueso='cuerpo', s=.05)
    p.cil((0, .02, 0), (0, 1.75, 0), .24, .20, .03)
    li = luz('#b6ff3c', 1.)
    for i, y in enumerate((.36, .90, 1.44)):
        g = [0, 9, -8][i]
        R = rot(y=g)
        w = [.30, .27, .25][i]
        f = lambda *x: v3(0, y, 0) + R @ v3(*x)
        p.elipse(f(0, 0, .03), (w, .25, .24), R)
        for s in (-1, 1):
            p.elipse(f(.10 * s, .07, .25), (.062, .050, .08), R @ rot(z=-14 * s), op='-', mat=mat('liso', '#120e06'))
            p.tubo(f(.02 * s, .10, .26), f(.11 * s, .17, .27), f(.21 * s, .12, .17), .030, .018)
            m.parte(li, hueso='cuerpo').elipse(f(.10 * s, .07, .205), (.040, .032, .03), R)
        p.tubo(f(0, .08, .25), f(0, .02, .33), f(0, -.03, .28), .032, .045)
        p.caja(f(0, -.125, .24), (.13, .045 + .012 * i, .10), .02, R, op='-', mat=mat('liso', '#1a1408'))
        for k in range(5):
            q = f((k - 2) * .052, -.09, .235)
            m.parte(hu, hueso='cuerpo').tubo(q, q - v3(0, .03, 0), q - v3(0, .065, 0), .018, .002)
    for s in (-1, 1):  # brazos tallados y plumas
        p.tubo((s * .18, 1.05, 0), (s * .50, 1.10, 0), (s * .56, 1.42, .02), .07, .03)
        for k in range(3):
            m.parte(mat('pluma', ['#c84a2a', '#d8a83a', '#2a9a8a'][k]), hueso='cuerpo').prisma(EMBLEMAS['hoja'](.17), (s * (.50 - .07 * k), 1.0 - .05 * k, 0), .008, rot(z=s * (10 + 14 * k)), bisel=.3)
    calavera(m, (0, 1.88, .02), .20, hu, 'cuerpo', 'cuerpo', ojos_=li)
    for s in (-1, 1):
        m.parte(hu, hueso='cuerpo').tubo((s * .10, 1.98, 0), (s * .34, 2.04, 0), (s * .26, 2.32, .03), .045, .004)
    l = m.parte(mat('limo', '#6a7a34', rug=.25), k=.08, hueso='raiz')
    for i in range(8):
        f = i * .785
        l.elipse((.24 * np.cos(f), .06, .24 * np.sin(f)), (.17, .10, .17))
    so = m.parte(mat('soga'), hueso='cuerpo')
    for y in (.64, 1.17):
        so.toro((0, y, 0), .245, .022).toro((0, y + .04, 0), .240, .020, (.05, 1, 0))
    return _m(m, 'fijo', .95)


def sanguijuela():
    m = bestia('sanguijuela', 'snake', 1.6)
    j = m.j
    li = mat('limo', '#3e2e30', frec=1, rel=.6, rug=.12, luz='#7a4a48')
    ve = mat('piel', '#a86a5a', rug=.2, frec=1.5)
    T = [f'tail{i:02d}' for i in range(1, 21)]
    P = [j('head') + v3(0, .06, .06), j('neck') + v3(0, .04, 0)] + [j(t) for t in T] + [j('tail_tip')]
    R = [.13, .15] + [.17 + .06 * np.sin(np.pi * min(1, i / 12)) if i < 14 else .19 * (1 - (i - 14) / 7.5) for i in range(20)] + [.02]
    p = m.parte(li, k=.05, s=.08)
    cadena(p, P, R, ['head', 'neck'] + T)
    for i in range(1, 21):  # anillos
        o = (P[i] + P[i + 1]) / 2
        p.toro(o, R[i] * .98, .012, P[i + 1] - P[i] + 1e-6, op='-', k=.02, hueso=(['head', 'neck'] + T)[i])
    p.elipse(P[0] + v3(0, .0, .10), v3(.10, .10, .09), op='-', k=.03, mat=mat('piel', '#8a2a30', rug=.15), hueso='head')
    d = m.parte(mat('hueso', '#efe2c0'), hueso='head', s=.01)
    for a_, n, r in ((0, 12, .105), (.26, 9, .072)):
        for i in range(n):
            f = i * 2 * np.pi / n + a_
            q = P[0] + v3(np.cos(f) * r, np.sin(f) * r, .13 - a_ * .16)
            d.tubo(q, q + v3(-np.cos(f) * .02, -np.sin(f) * .02, .02), q + v3(-np.cos(f) * .050, -np.sin(f) * .050, .015), .014, .001)
    b = m.parte(ve, k=.03, s=.08)
    for i in range(1, 17):
        b.elipse(P[i] - v3(0, R[i] * .55, 0), v3(R[i] * .7, R[i] * .5, .12), hueso=(['head', 'neck'] + T)[i])
    e = m.parte(luz('#ff6a3a', .9), hueso='head', sim=True)
    for x, y in ((.055, .115), (.10, .075)):
        e.elipse(P[0] + v3(x, y, .045), .015)
    return _m(m, 'serpiente', .72)


def cosa_pantano():
    m, a = sin_cuerpo('cosa', sexo=1, musculo=1, peso=.7, talla=1.75, esc={'upperarm': (1.2, 1), 'lowerarm': (1.4, 1), 'hand': 1.5, 'thigh': (.75, 1), 'calf': (.7, 1), 'clavicle': 1.3, 'neck_01': (.4, 1)})
    e, al, j = a.e, np.random.default_rng(9), m.rig.j
    li = mat('limo', '#4e5230', frec=1.6, rel=2.6, rug=.5, sombra='#1a1e0e', luz='#8a9450', sucio=1., var=1.)
    co, ra = mat('corteza', '#57432c', esc=.32, luz='#9a7a50'), mat('corteza', '#3c3a20', esc=.3, luz='#7a7a44')
    p = m.parte(li, k=.06 * e, s=.07)
    p.elipse(a.pecho + v3(0, .06, .02) * e, v3(.30, .24, .24) * e, hueso='spine_03').elipse(a.cintura, v3(.25, .18, .21) * e, hueso='spine_01').elipse(a.pelvis, v3(.22, .15, .19) * e, hueso='pelvis').elipse(a.pecho + v3(0, .20, -.10) * e, v3(.24, .17, .17) * e, hueso='spine_03')
    # cabeza hundida: frente de barro, cuencas y boca de raíces
    c = a.cc + v3(0, -.03, .07) * e
    h = m.parte(li, k=.035 * e, s=.04, hueso='head')
    h.elipse(c, v3(.135, .125, .13) * e).elipse(c + v3(0, -.075, .045) * e, v3(.105, .070, .095) * e)
    h.tubo(c + v3(-.12, .035, .07) * e, c + v3(0, .065, .15) * e, c + v3(.12, .035, .07) * e, .034 * e, .034 * e)
    for s in (-1, 1):
        h.elipse(c + v3(.055 * s, .012, .125) * e, v3(.038, .028, .05) * e, rot(z=-14 * s), op='-', k=.01, mat=mat('liso', '#0c0c06'))
    h.elipse(c + v3(0, -.085, .14) * e, v3(.080, .030, .06) * e, op='-', k=.01, mat=mat('liso', '#0c0c06'))
    m.parte(luz('#d8ff4a', 1.), hueso='head', sim=True).elipse(c + v3(.055, .012, .100) * e, v3(.021, .018, .018) * e)
    d = m.parte(co, hueso='head', k=.004)
    for i in range(6):
        x = (i - 2.5) * .026
        d.tubo(c + v3(x, -.050, .135) * e, c + v3(x * 1.1, -.085, .15) * e, c + v3(x, -.120, .125) * e, .011 * e, .008 * e)
    q = m.parte(li, k=.04 * e, s=.05, sim=True)
    cadena(q, [a.hombro, a.codo, a.muneca], [.145 * e, .10 * e, .125 * e], ['upperarm_l', 'lowerarm_l'])
    q.elipse(a.muneca + v3(.09, 0, 0) * e, v3(.13, .10, .12) * e, hueso='hand_l')
    cadena(q, [a.cadera, a.rodilla, a.tobillo - v3(0, .03, 0) * e], [.15 * e, .12 * e, .135 * e], ['thigh_l', 'calf_l'])
    q.elipse(v3(a.tobillo[0], .05 * e, a.tobillo[2] + .05 * e), v3(.13, .06, .17) * e, hueso='foot_l')
    for i in range(4):
        o = a.muneca + v3(.14, .0, (i - 1.5) * .05) * e
        q.tubo(o, o + v3(.08, .03, (i - 1.5) * .02) * e, o + v3(.17, -.07, (i - 1.5) * .025) * e, .036 * e, .008 * e, hueso='middle_01_l' if i else 'thumb_01_l')
    v = m.parte(ra, k=.012 * e, s=.03, sim=True)  # lianas alrededor de brazos y piernas
    for A, B, rr, hh in ((a.hombro, a.codo, .135, 'upperarm_l'), (a.codo, a.muneca, .125, 'lowerarm_l'), (a.cadera, a.rodilla, .145, 'thigh_l'), (a.rodilla, a.tobillo, .135, 'calf_l')):
        R = base_y(B - A)
        for i in range(3):
            f0 = i * 2.1 + rr * 30
            u = lambda f, k: R @ v3(np.cos(f) * rr * k * e, 0, np.sin(f) * rr * k * e)
            v.tubo(A + u(f0, .95), (A + B) / 2 + u(f0 + 1.5, 1.35), B + u(f0 + 3., .9), .024 * e, .016 * e, hueso=hh)
    w = m.parte(ra, k=.012 * e, s=.04)
    for i in range(5):  # raíces cruzadas en el pecho
        y0, y1 = a.pecho[1] + (.20 - .09 * i) * e, a.pecho[1] + (.05 - .10 * i) * e
        s = (-1) ** i
        z = lambda y: (.235 if y > a.cintura[1] else .20) * e
        w.tubo((-.24 * s * e, y0, .08 * e), (0, (y0 + y1) / 2, z((y0 + y1) / 2) * 1.32), (.24 * s * e, y1, .08 * e), .026 * e, .018 * e, hueso='spine_03' if i < 2 else 'spine_01')
    g = m.parte(li, k=.02, s=.05)  # goterones de fango y musgo
    for i in range(26):
        x = al.random(3)
        s = 1 if i % 2 else -1
        A, hh = [(a.hombro + (a.codo - a.hombro) * x[0], 'upperarm'), (a.codo + (a.muneca - a.codo) * x[0], 'lowerarm'), (a.pecho + v3(.22 * x[0], -.05, .12) * e, 'spine_03')][i % 3]
        b = A * [s, 1, 1] - v3(0, .07, 0) * e
        g.tubo(b, b - v3(0, .06, 0) * e, b - v3(0, .10 + .14 * x[1], 0) * e, .026 * e, .006 * e, hueso=hh if hh == 'spine_03' else f'{hh}_{"l" if s > 0 else "r"}')
    r = m.parte(co, k=.01, s=.04)  # ramas del lomo
    for i in range(12):
        f = i * .55
        o = a.pecho + v3(.20 * np.cos(f), .18, -.05 + .14 * np.sin(f)) * e
        d = v3(np.cos(f) * .6, .8, np.sin(f) * .5 - .3) * (.20 + .20 * al.random()) * e
        r.tubo(o, o + d * .6 + v3(0, .04, 0) * e, o + d + v3(.05 * np.sin(f * 3), .05, 0) * e, .032 * e, .004 * e, hueso='spine_03')
    mu = mat('pluma', '#6a7a2e', esc=.7, luz='#b0c050')
    hojas(m, a, mu, a.hombro + v3(.02, .04, 0) * e, v3(.17, .14, .17) * e, 22, 'cuerpo', 'hombro_l', .11, hacia=(.5, -.8, 0))
    hojas(m, a, mu, a.pecho + v3(0, .18, -.08) * e, v3(.25, .20, .18) * e, 26, 'cuerpo', 'spine_03', .12, sim=False)
    hojas(m, a, mat('pluma', '#4e5a26', esc=.7), c + v3(0, .05, -.03) * e, v3(.13, .10, .12) * e, 16, 'cuerpo', 'head', .09, sim=False)
    ho = m.parte(mat('piel', '#c0683a', luz='#f4c880'), s=.03, k=.004)
    for i in range(8):
        x = al.random(3)
        o = a.pecho + v3((x[0] - .5) * .46, .20 + .06 * x[1], -.10 + .10 * x[2]) * e
        s = .8 + .9 * x[1]
        ho.caps(o, o + v3(0, .08 * s, 0) * e, .014 * s * e, .012 * s * e, hueso='spine_03').elipse(o + v3(0, .085 * s, 0) * e, v3(.058, .028, .058) * s * e, hueso='spine_03')
    calavera(m, a.pecho + v3(-.12, .02, .24) * e, .060 * e, mat('hueso', '#b8b088'), 'cuerpo', 'spine_03', rot(z=30, y=-20))
    calavera(m, a.cintura + v3(.12, .0, .20) * e, .050 * e, mat('hueso', '#b8b088'), 'cuerpo', 'spine_01', rot(z=-40, y=24))
    return _m(m, 'pesado', 1.65)


def mosquito():
    r = rig_nuevo('mosquito', [('raiz', None, (0, 0, 0)), ('cuerpo', 'raiz', (0, 1.0, 0)), ('cabeza', 'cuerpo', (0, 1.06, .22)), ('abdomen_1', 'cuerpo', (0, .98, -.16)), ('abdomen_2', 'abdomen_1', (0, .86, -.42)), ('ala_1_l', 'cuerpo', (.06, 1.10, .02)), ('patas_l', 'cuerpo', (.08, .92, .05))])
    m = Modelo('mosquito', rig=r, L=1.5)
    m.meta = {'rig': 'mosquito', 'marcha': 1}
    q, d = mat('quitina', '#4a3a3a', frec=1.6), mat('quitina', '#2a2024', frec=1.8)
    p = m.parte(q, k=.04, s=.05)
    p.elipse((0, 1.02, .0), (.14, .15, .20), hueso='cuerpo').elipse((0, 1.05, .26), (.09, .09, .09), hueso='cabeza')
    a = m.parte(mat('limo', '#8a2420', rug=.15, frec=1.4, emite=.12, cluz='#ff4a30'), k=.03, s=.06)
    a.elipse((0, .94, -.25), (.10, .10, .15), hueso='abdomen_1').elipse((0, .84, -.44), (.125, .13, .19), rot(x=28), hueso='abdomen_2')
    b = m.parte(d, s=.03, k=.01)
    for i in range(3):
        b.toro((0, .93 - .05 * i, -.24 - .11 * i), .108 + .012 * i, .012, (0, .4, 1), hueso='abdomen_1' if i < 1 else 'abdomen_2')
    b.tubo((0, 1.02, .33), (0, .92, .52), (0, .68, .64), .020, .003, hueso='cabeza')
    b.tubo((.03, 1.10, .32), (.10, 1.24, .42), (.18, 1.22, .54), .010, .002, sim=True, hueso='cabeza')
    m.parte(luz('#ff5a3a', .85), hueso='cabeza', sim=True).elipse((.062, 1.08, .28), (.045, .055, .050))
    w = m.parte(mat('piel', '#8a9080', frec=1.5, rel=2, rug=.25, sombra='#3a4038'), hueso='ala_1_l', sim=True)
    w.prisma(poli((0, .0), (.25, .11), (.72, .14), (.82, .05), (.60, -.09), (.20, -.07)), (.05, 1.13, .0), .005, rot(y=22, x=70))
    w.prisma(poli((0, .0), (.22, .08), (.52, .06), (.50, -.03), (.18, -.07)), (.05, 1.11, -.08), .005, rot(y=44, x=70))
    l = m.parte(d, s=.02, sim=True, hueso='patas_l')
    for z, k in ((.10, .5), (.0, .1), (-.08, -.5)):
        A = v3(.08, .93, z)
        l.tubo(A, A + v3(.22, .16, k * .2), A + v3(.36, -.04, k * .5), .016, .012).tubo(A + v3(.36, -.04, k * .5), A + v3(.42, -.28, k * .55), A + v3(.36, -.55, k * .7), .012, .003)
    mechones(m, None, mat('pelo', '#2a2024'), [((0, 1.04, .0), v3(.14, .15, .18))], 26, .07, 'cuerpo', 'cuerpo', abajo=(0, .4, -1), r=.10)
    return _m(m, 'mosquito', .85, vuela=.35)


# ───────────────────────── Reino Congelado ─────────────────────────
def escarchado():
    m, a = humano('escarchado', sexo=1, musculo=.8, peso=.5, talla=1.92)
    e = a.e
    ac, bo, te = mat('acero', '#7e94aa'), mat('acero', '#c0d4e4'), mat('tela', '#32506e')
    hi = mat('hielo', '#8cd0f2', esc=.4)
    piel(m, a, mat('piel', '#8aa4b8', sombra='#465a70'), malla='cuerpo')
    camisa(m, a, mat('malla', '#5a6a7a'), 1.6, malla='cuerpo')
    coraza(m, a, ac, bo, 'lisa', 'rombo', luz('#8ae4ff', .9), malla='cuerpo')
    gola(m, a, ac, bo, malla='cuerpo')
    cinturon(m, a, mat('cuero', '#2a3440'), bo, malla='cuerpo')
    hombreras(m, a, 'placas', ac, bo, None, 1.05, 'cuerpo')
    brazales(m, a, ac, bo, 'placas', 'cuerpo')
    guantes(m, a, mat('cuero', '#2a3440'), malla='cuerpo')
    pantalon(m, a, mat('malla', '#5a6a7a'), malla='cuerpo')
    escarcelas(m, a, ac, bo, .2, 'cuerpo')
    faldon(m, a, te, bo, .11, .45, rag=.2, malla='cuerpo')
    rodilleras(m, a, ac, bo, 'cuerpo')
    grebas(m, a, ac, bo, 'cuerpo')
    yelmo_cerrado(m, a, ac, bo, 'cuerpo', visera='te', brillo='#8ae4ff')
    capa(m, a, te, None, 1.4, 58, .3, malla='cuerpo')
    cristales(m, hi, a.hombro + v3(.04, .09, 0) * e, .20 * e, 6, 'cuerpo', 'hombro_l', (.4, 1, 0), sim=True)
    cristales(m, hi, a.cc + v3(0, .12, -.03) * e, .14 * e, 5, 'cuerpo', 'head', (0, 1, -.3))
    cristales(m, hi, a.codo + v3(.10, .05, 0) * e, .11 * e, 3, 'cuerpo', 'lowerarm_l', (.2, 1, 0), sim=True)
    arma_en(m, 'espada', 4)
    arma_en(m, 'escudo', 4, 'lowerarm_l')
    return _m(m, 'guerrero')


def arpia():
    m, a = humano('arpia', sexo=0, musculo=.6, peso=.3, talla=1.72, esc={'hand': 1.35, 'foot': 1.3})
    e = a.e
    pi, pl, p2 = mat('piel', '#a8c0d2', sombra='#5a7690', luz='#d8e8f2'), mat('pluma', '#8cb0cc', esc=.7, luz='#dff0fa'), mat('pluma', '#3a5a7e', esc=.7)
    piel(m, a, pi, malla='cuerpo')
    ojos_luz(m, a, '#8af0ff', 1.1)
    labios(m, m.partes[0], a, '#4a6a8a')
    pp = a.pecho[1] + .10 * e
    hojas(m, a, pl, (0, pp, a.torso(pp)[0]), v3(a.torso(pp)[1] + .008 * e, .11 * e, a.torso(pp)[2] + .012 * e), 60, 'cuerpo', 'spine_03', .085, sim=False)
    p0 = a.pelvis[1]
    hojas(m, a, pl, (0, p0, a.torso(p0)[0]), v3(a.torso(p0)[1] + .015 * e, .12 * e, a.torso(p0)[2] + .015 * e), 54, 'cuerpo', 'pelvis', .11, sim=False)
    for t in (.12, .35, .6, .85):
        c, r = a.pierna(t)
        hojas(m, a, pl, c, v3(r + .01 * e, .08 * e, r + .01 * e), 16, 'cuerpo', 'thigh_l', .10)
    l = m.parte(mat('escama', '#d8b45a', frec=2, rel=.4), piel='cuerpo')
    l.cuerpo(.004 * e, .006).plano((0, a.rodilla[1] - .06 * e, 0), (0, 1, 0), op='&')
    garras(m, a, mat('hueso', '#2a3440'), 1.2, 1.6)
    for t in (.3, .7, 1.2, 1.6):
        c, r = a.brazo(t)
        hojas(m, a, pl, c, v3(.08 * e, r + .008 * e, r + .008 * e), 12, 'cuerpo', 'upperarm_l' if t < 1 else 'lowerarm_l', .08, hacia=(.8, -.4, -.3))
    alas(m, a, p2, pl, 1.35, 'pluma')
    h = m.parte(pl, hueso='head', k=.004)
    for i in range(20):
        f = i / 19
        t = np.radians(-70 + 140 * f)
        d = v3(np.sin(t), np.cos(t) * .9 + .15, -.55)
        d /= np.linalg.norm(d)
        o = a.cc + v3(0, .02, -.01) * e + d * a.cr * .95
        h.prisma(EMBLEMAS['hoja']((.075 + .05 * (i % 2)) * e), o + d * .05 * e, .004 * e, base_y(d + v3(0, .1, -.5)), bisel=.3)
    pelo(m, a, mat('pelo', '#dcecf6'), 'melena', 'cuerpo')
    return _m(m, 'arpia', 1.0, vuela=.8)


def yeti(m=None, a=None, viejo=False):
    if m is None:
        m, a = humano('yeti', sexo=1, musculo=1, peso=.8, talla=1.75, esc={'upperarm': (1.2, 1.15), 'lowerarm': (1.3, 1.2), 'hand': 1.6, 'thigh': (.75, 1.1), 'calf': (.72, 1.1), 'clavicle': 1.3, 'neck_01': (.5, 1.3), 'foot': 1.4})
    e = a.e
    pe, pi = mat('pelambre', '#cfdae2' if not viejo else '#b8c0c8', esc=.6, sombra='#6a7f94', luz='#f6fbff'), mat('piel', '#5a6e84', sombra='#2e3c4e')
    p = pelaje(m, a, pe, .030, .02, k=.03)
    p.elipse(a.pecho + v3(0, .12, -.06) * e, v3(.26, .20, .20) * e, hueso='spine_03')
    q = m.parte(pi, piel='cuerpo')
    q.cuerpo(.012 * e, 'manos').cuerpo(.004 * e, 'cabeza')
    m.partes[-1].elipse(a.cc, .001)
    zonas = [(a.pecho + v3(0, .12, -.04) * e, v3(.29, .20, .21) * e, 'spine_03', 60, .15, False), (a.cintura, v3(.21, .16, .18) * e, 'spine_01', 40, .13, False), (a.pelvis, v3(.21, .12, .18) * e, 'pelvis', 40, .15, False)]
    for c, r, h, n, l, s in zonas:
        mechones(m, a, pe, [(c, r)], n, l * e, 'cuerpo', h, s, r=.17)
    for (A, B, h, r) in ((a.hombro, a.codo, 'upperarm_l', .10), (a.codo, a.muneca, 'lowerarm_l', .105), (a.cadera, a.rodilla, 'thigh_l', .12), (a.rodilla, a.tobillo, 'calf_l', .11)):
        for t in (.25, .7):
            c = A + (B - A) * t
            mechones(m, a, pe, [(c, v3(r, r, r) * e)], 20, .13 * e, 'cuerpo', h, True, abajo=(0, -1, 0) if 'arm' not in h else (.6, -.8, 0), r=.18, semilla=int(t * 10))
    c = a.cc + v3(0, .0, .03) * e
    f = m.parte(pi, hueso='head', k=.025 * e)
    f.elipse(c + v3(0, -.01, .05) * e, v3(.085, .10, .08) * e).elipse(c + v3(0, -.055, .09) * e, v3(.070, .045, .06) * e)
    for s in (-1, 1):
        f.tubo(c + v3(.008 * s, .030, .125) * e, c + v3(.045 * s, .055, .125) * e, c + v3(.085 * s, .035, .08) * e, .018 * e, .014 * e)
    f.elipse(c + v3(0, .0, .138) * e, v3(.022, .016, .018) * e)
    f.elipse(c + v3(0, -.065, .15) * e, v3(.050, .014, .04) * e, op='-', mat=mat('piel', '#5a1a20'))
    d = m.parte(mat('hueso', '#e8dcc0'), hueso='head', sim=True)
    d.tubo(c + v3(.036, -.075, .125) * e, c + v3(.042, -.05, .155) * e, c + v3(.040, -.012, .145) * e, .013 * e, .001)
    m.parte(luz('#6ae4ff', 1.), hueso='head', sim=True).elipse(c + v3(.036, .018, .118) * e, v3(.017, .011, .012) * e)
    mechones(m, a, pe, [(c + v3(0, .02, -.04) * e, v3(.12, .13, .12) * e)], 50, .13 * e, 'cuerpo', 'head', False, abajo=(0, -.8, -.5), r=.18)
    cornamenta(m, a, mat('hueso', '#5a6474'), 'cuerpo', 'carnero' if viejo else 'toro', 1.1 if viejo else .9)
    garras(m, a, mat('hueso', '#2a323c'), 1.2, 1.5, r=.013)
    return _m(m, 'pesado', 1.70)


def hechicera():
    m, a = humano('hechicera', sexo=0, musculo=.5, peso=.3, talla=1.74)
    e = a.e
    te, t2, bo = mat('tela', '#3a6a9e'), mat('tela', '#d4e6f2'), mat('acero', '#cfe2f0')
    hi = mat('hielo', '#a4e0fa', esc=.4)
    piel(m, a, mat('piel', '#b8d0e0', sombra='#6a88a4', luz='#e6f2fa'), malla='cuerpo')
    ojos_luz(m, a, '#9af0ff', 1.)
    labios(m, m.partes[0], a, '#5a86b0')
    tunica(m, a, te, bo, 1.85, .20, 1.9, .09, malla='cuerpo')
    faldon(m, a, t2, bo, .075, .72, atras=False, emblema='rombo', malla='cuerpo', off=.045)
    cinturon(m, a, bo, bo, .045, gema=luz('#8ae8ff', .9), malla='cuerpo', off=.024)
    esclavina(m, a, mat('pelambre', '#e4eef6', esc=.5), None, 'cuerpo', .14, .3)
    collar_alto(m, a, t2, bo, .17, 5, 'cuerpo')
    cristales(m, hi, a.hombro + v3(.03, .06, 0) * e, .17 * e, 5, 'cuerpo', 'hombro_l', (.5, 1, 0), sim=True)
    pelo(m, a, mat('pelo', '#eaf4fb'), 'largo', 'cuerpo')
    diadema(m, a, bo, luz('#8ae8ff', 1.), 'cuerpo', 5)
    zapato(m, a, mat('cuero', '#4a6a8a'), bo, malla='cuerpo')
    capa(m, a, te, bo, 1.9, 62, .10, malla='cuerpo', sep=.05)
    arma_en(m, 'baston', 4)
    return _m(m, 'mago')


def draugr(m=None, a=None):
    if m is None:
        m, a = humano('draugr', sexo=1, edad={'old': .7, 'young': .3}, musculo=.7, peso=.2, talla=1.95, esc={'hand': 1.15})
    e = a.e
    pi = mat('piel', '#6a7f86', sombra='#2e3e46', frec=1.8, rel=2.6, sucio=.8)
    piel(m, a, pi, malla='cuerpo')
    ojos_luz(m, a, '#7af0ff', 1.2)
    hi, bo, cu = mat('hierro', '#5e6468', sucio=.95), mat('oro', '#7e6c48', sucio=.9), mat('cuero', '#3a2e28')
    pe = mat('pelambre', '#5a5a5e', esc=.55)
    peto_cuero(m, a, cu, hi, malla='cuerpo')
    costillas(m, a, mat('hueso', '#a8a898'), 'cuerpo', 4, .022)
    cinturon(m, a, mat('cuero', '#2a201c'), bo, .07, malla='cuerpo', forma='sol')
    hombreras(m, a, 'piel', pe, hi, None, 1.0, 'cuerpo')
    hombreras(m, a, 'placas', hi, bo, None, .98, 'cuerpo', lados=(0, 1))
    pantalon(m, a, mat('tela', '#3a3c40'), 1.5, malla='cuerpo')
    faldon(m, a, mat('tela', '#3e4a5a'), None, .13, .45, rag=.32, malla='cuerpo')
    faldar_piel(m, a, pe, .16, 'cuerpo', 1)
    botas(m, a, cu, hi, 1.35, malla='cuerpo', pelo=pe)
    brazales(m, a, hi, bo, 'placas', 'cuerpo')
    casco_abierto(m, a, hi, bo, 'cuerpo', cuernos=mat('hueso', '#8a8474'), tam_c=1.15)
    barba(m, a, mat('pelo', '#a8b4ba'), .20, 'cuerpo')
    pelo(m, a, mat('pelo', '#a8b4ba'), 'melena', 'cuerpo')
    capa(m, a, mat('tela', '#2e3a48'), None, 1.3, 54, .35, malla='cuerpo')
    arma_en(m, 'gran_hacha', 4)
    return _m(m, 'dosmanos')


# ───────────────────────── Ciudad de los Muertos ─────────────────────────
def esqueleto_m(arquero=False):
    m, a = sin_cuerpo('esqueleto', sexo=1, musculo=.5, peso=.35, talla=1.80)
    a.m = m
    m.c = m.c0
    m.oculta_en_cuerpo = False
    e = a.e
    esqueleto(m, a, mat('hueso', '#cabd9c', sucio=.95), ojo=luz('#6affb0', 1.), k=1.12)
    hi, bo, te = mat('hierro', '#5a5a5e', sucio=.95), mat('oro', '#6e5e40', sucio=.95), mat('tela', '#3c3a44')
    if not arquero:
        hombreras(m, a, 'placas', hi, bo, None, .92, 'cuerpo')
        yelmo = casco_abierto(m, a, hi, bo, 'cuerpo', cresta=False)
        faldon(m, a, te, bo, .10, .36, rag=.35, malla='cuerpo')
        cinturon(m, a, mat('cuero', '#2c221c'), bo, .055, malla='cuerpo', off=.004)
        brazales(m, a, hi, bo, 'placas', 'cuerpo')
        q = m.parte(hi, piel='cuerpo')
        yp = a.pecho[1] + .115 * e
        q.cuerpo(.010 * e, .014).caja((-.10 * e, yp, .3), v3(.11, .10, .3) * e, .02, op='&')
        q.caja((-.10 * e, yp, .3), v3(.11, .10, .3) * e, .02, op='p', modo=2, off=.008 * e, mat=bo, rel=.003)
        arma_en(m, 'espada', 5)
        arma_en(m, 'escudo', 5, 'lowerarm_l')
        return _m(m, 'guerrero')
    capucha(m, a, te, None, 'cuerpo', punta=.6)
    calavera(m, a.cc + v3(0, .005, .020) * e, .112 * e, mat('hueso', '#cabd9c', sucio=.95), 'cuerpo', 'head', ojos_=luz('#6affb0', 1.))
    franja(m, a, mat('cuero', '#3a2c22'), (0, a.pecho[1] + .05 * e, 0), (-.72, .69, 0), .05 * e, .004, 'cuerpo', corta=((0, a.pecho[1], 0), (a.hombro[0] * .8, .24 * e, .5)))
    faldon(m, a, te, None, .12, .42, rag=.35, malla='cuerpo')
    capa(m, a, te, None, 1.2, 54, .38, malla='cuerpo')
    brazales(m, a, mat('cuero', '#4a3a2c'), hi, 'cuero', 'cuerpo')
    arma_en(m, 'arco', 5, 'hand_l')
    return _m(m, 'arquero')


def nigromante_m():
    m, a = humano('nigromante_menor', sexo=1, edad={'old': .5, 'young': .5}, musculo=.35, peso=.2, talla=1.80, esc={'hand': 1.2})
    e = a.e
    te, t2, hu = mat('tela', '#26282e'), mat('tela', '#3e5a44'), mat('hueso')
    ve = luz('#6affa8', 1.)
    piel(m, a, mat('piel', '#a0a894', sombra='#555c4e'), malla='cuerpo')
    tunica(m, a, te, t2, 1.84, .16, 1.85, .075, rag=.18, malla='cuerpo')
    faldon(m, a, t2, None, .07, .6, atras=False, rag=.25, malla='cuerpo', off=.045)
    esclavina(m, a, t2, None, 'cuerpo', .2, .3)
    cinturon(m, a, mat('cuero', '#241c18'), None, .05, malla='cuerpo', bolsas=2, off=.03)
    calavera(m, (0, a.pelvis[1] + .075 * e, a.frente(a.pelvis[1] + .07 * e) + .035 * e), .045 * e, hu, 'cuerpo', 'pelvis', ojos_=ve)
    capucha(m, a, te, t2, 'cuerpo', punta=.7)
    calavera(m, a.cc + v3(0, -.005, .035) * e, .096 * e, hu, 'cuerpo', 'head', ojos_=ve, mandibula=False)
    garras(m, a, mat('hueso', '#6a6a58'), .8)
    zapato(m, a, mat('cuero', '#241c18'), hu, malla='cuerpo')
    arma_en(m, 'baston', 5)
    return _m(m, 'mago')


def espectro(c='#6fc4b4', jefe=False):
    m, a = sin_cuerpo('espectro', sexo=1, musculo=.4, peso=.2, talla=1.85, esc={'hand': 1.4, 'lowerarm': (1.2, .9)})
    m.c = m.c0
    m.oculta_en_cuerpo = False
    e, al = a.e, np.random.default_rng(4)
    es = mat('espectro', c, emite=.10, cluz='#b8fff0', sombra='#143a3e')
    os_ = mat('tela', '#1c3438', sombra='#081416', luz='#4a8a88')
    ve = luz('#c8fff4', 1.)
    tunica(m, a, os_, es, 1.7, .10, 1.95, .10, rag=.38, n=8, malla='cuerpo')
    esclavina(m, a, os_, es, 'cuerpo', .24, .4)
    capucha(m, a, os_, es, 'cuerpo', punta=.8, honda=1.1)
    calavera(m, a.cc + v3(0, -.01, .03) * e, .098 * e, es.de(emite=.25), 'cuerpo', 'head', ojos_=ve)
    h = m.parte(es.de(emite=.25), sim=True, s=.01, k=.004)
    for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
        J = [a.muneca] + [m.rig.j(f'{f}_0{i}_l') for i in (1, 2, 3)] + [m.rig.j(f'{f}_04_leaf_l')]
        g = f if f in ('index', 'middle', 'thumb') else 'middle'
        for i in range(4):
            h.caps(J[i], J[i + 1], .010 * e, .008 * e, hueso='hand_l' if i == 0 else f'{g}_0{i}_l')
        d = J[4] - J[3]
        h.tubo(J[4], J[4] + d * 1.3, J[4] + d * 2.4 - v3(0, .03, 0) * e, .009 * e, .001, hueso=f'{g}_03_l')
    ca = m.parte(mat('hierro', '#4a6a6c'), k=.002, s=.02)
    for i in range(8):
        t = i / 7
        ca.toro(v3(-.20 + .40 * t, a.pecho[1] / e + .12 - .30 * t, a.torso(a.pecho[1])[2] / e + .055) * e, .024 * e, .009 * e, (1, .4, 0) if i % 2 else (0, .4, 1), hueso='spine_03' if t < .55 else 'spine_01')
    return _m(m, 'espectro', 1.0, vuela=.25)


def gargola():
    m, a = humano('gargola', sexo=1, musculo=1, peso=.45, talla=1.72, esc={'hand': 1.45, 'foot': 1.35, 'lowerarm': (1.1, 1.1), 'neck_01': (.7, 1.2)})
    e = a.e
    pi = mat('roca', '#6c6e74', esc=.28, rel=.55)
    p = m.parte(pi, piel='cuerpo', k=.01)
    p.cuerpo(.006 * e, .008).cuerpo(.004 * e, 'manos').plano((0, a.menton + .02 * e, 0), (0, 1, 0), op='&')
    cabeza_dragon(m, a.cc + v3(0, .0, .0) * e, .195 * e, pi, pi, '#ff6a2a', cuernos='arriba', cuerno=mat('roca', '#4a4c52', esc=.25), hocico=.55)
    m.parte(pi, hueso='head', sim=True, k=.01).prisma(poli((0, -.03), (.12, .02), (.17, .10), (.06, .05), (0, .035)) * e, a.cc + v3(.075, .02, -.01) * e, .010 * e, rot(y=22), bisel=.5)
    alas(m, a, mat('roca', '#5a5c62', esc=.3, rel=.4), pi, 1.35, 'membrana', roto=1)
    cola(m, a, pi, .8, .060, mat('roca', '#4a4c52', esc=.25), sube=.3)
    garras(m, a, mat('roca', '#3a3c42', esc=.2), 1.3, 1.6, r=.013)
    faldon(m, a, mat('roca', '#5e6066', esc=.2, rel=.3), None, .10, .30, rag=.3, malla='cuerpo')
    mu = m.parte(mat('limo', '#5a6a3a', rug=.9), k=.01, s=.03)
    for x, y, z, h in ((.18, .20, -.02, 'spine_03'), (-.15, .22, .02, 'spine_03'), (.05, .10, -.13, 'spine_03'), (-.10, -.10, .10, 'spine_01')):
        mu.elipse(a.pecho + v3(x, y, z) * e, v3(.06, .025, .05) * e, hueso=h)
    return _m(m, 'arpia', 1.25, vuela=.5)


def carronero():
    m, a = humano('carronero', sexo=1, musculo=.55, peso=.08, talla=1.70, esc={'hand': 1.5, 'lowerarm': (1.25, .9), 'upperarm': (1.12, .9), 'foot': 1.25, 'head': 1.1},
                  det={'chin/chin-prominent-incr': .8, 'cheek/l-cheek-volume-decr': 1., 'cheek/r-cheek-volume-decr': 1.})
    e = a.e
    pi = mat('piel', '#a89a90', sombra='#5a4640', luz='#d0c4b8', frec=1.7, rel=2.8, sucio=.9)
    piel(m, a, pi, malla='cuerpo')
    ojos_luz(m, a, '#ffd04a', 1.25)
    c, z = a.cc, a.cmax[2]
    b = m.parte(mat('piel', '#6a1a1a', rug=.2), hueso='head')
    y = a.c.ojos['l'][0][1] - .075 * e
    b.elipse((0, y, z - .02 * e), v3(.046, .034, .025) * e)
    d = m.parte(mat('hueso', '#e0d2a0'), hueso='head')
    for i in range(7):
        x = (i - 3) * .0125 * e
        d.tubo((x, y + .026 * e, z - .006 * e - abs(x) * .3), (x, y + .012 * e, z + .004 * e), (x, y - .004 * e, z - .004 * e), .0062 * e, .0006).tubo((x, y - .030 * e, z - .010 * e - abs(x) * .3), (x, y - .016 * e, z), (x, y + .000 * e, z - .006 * e), .0062 * e, .0006)
    m.parte(pi, hueso='head', sim=True, k=.006).prisma(poli((0, -.025), (.07, .0), (.12, .06), (.04, .04), (0, .03)) * e, c + v3(.066, .0, -.02) * e, .007 * e, rot(y=24), bisel=.5)
    p = m.parte(mat('hueso', '#b8a88a'), s=.02, k=.004)  # vértebras marcadas
    for i in range(9):
        t = i / 8
        yy = a.cuello[1] * (1 - t) + a.pelvis[1] * t
        o = v3(0, yy, a.espalda(yy) - .004 * e)
        p.tubo(o, o + v3(0, .02, -.03) * e, o + v3(0, .035, -.055 + .02 * t) * e, .016 * e, .002, hueso='spine_03' if t < .35 else 'spine_02' if t < .6 else 'spine_01' if t < .85 else 'pelvis')
    faldon(m, a, mat('tela', '#4a3a34'), None, .13, .32, rag=.4, malla='cuerpo')
    franja(m, a, mat('soga'), (0, a.pelvis[1] + .05 * e, 0), (.1, 1, 0), .03 * e, .012, malla='cuerpo')
    garras(m, a, mat('hueso', '#3a2e26'), 1.7, 1.4, r=.011)
    return _m(m, 'necrofago')


def abominacion():
    m, a = humano('abominacion', sexo=1, musculo=.8, peso=1., talla=1.80, esc={'upperarm': (1.1, 1.3), 'lowerarm': (1.15, 1.3), 'hand': 1.4, 'thigh': (.8, 1.1), 'calf': (.75, 1.2), 'clavicle': 1.25, 'neck_01': (.4, 1.3), 'head': .9}, det={'stomach/stomach-pregnant-incr': 1.})
    e, al = a.e, np.random.default_rng(3)
    p1, p2 = mat('piel', '#9a9480', sombra='#54503e', frec=1.4, rel=2, sucio=.8), mat('piel', '#8a6a6a', sombra='#4a3034', frec=1.6, rel=2)
    p = piel(m, a, p1, malla='cuerpo')
    p.elipse(a.pecho + v3(.15, .12, .05) * e, v3(.13, .15, .2) * e, op='p', mat=p2).elipse(a.codo + v3(.12, 0, 0) * e, v3(.13, .2, .2) * e, op='p', mat=p2).elipse(a.cintura + v3(-.12, -.05, .08) * e, v3(.10, .12, .2) * e, op='p', mat=mat('piel', '#7a8a6a', frec=1.4)).elipse(a.cadera * [-1, 1, 1] - v3(0, .15, 0) * e, v3(.2, .14, .2) * e, op='p', mat=p2)
    ojos_luz(m, a, '#b8ff5a', 1.1)
    h = m.parte(mat('soga', '#2a2018'), s=.02, k=.002)  # costuras
    def costura(P, hu, n=8):
        P = curva(P, 6)
        q = P[np.linspace(0, len(P) - 1, n).astype(int)]
        for i in range(n - 1):
            h.caps(q[i], q[i + 1], .006 * e, .006 * e, hueso=hu)
            d = q[i + 1] - q[i]
            t = np.cross(d, (0, 0, 1))
            t = t / (np.linalg.norm(t) + 1e-9) * .022 * e
            h.caps(q[i] - t, q[i] + t, .005 * e, .005 * e, hueso=hu)
    F = lambda x, y: v3(x * e, y, a.frente(y, x * e) + .004 * e)
    costura([F(.0, a.pecho[1] + .20 * e), F(.02, a.pecho[1] + .05 * e), F(-.02, a.cintura[1]), F(.0, a.pelvis[1] + .02 * e)], 'spine_02', 14)
    costura([F(-.16, a.cintura[1] + .04 * e), F(0, a.cintura[1] - .02 * e), F(.16, a.cintura[1] + .02 * e)], 'spine_01', 9)
    # tercer brazo a la espalda y garfio
    b = m.parte(p2, k=.02 * e, s=.04)
    o = a.pecho + v3(-.12, .17, -.12) * e
    b.tubo(o, o + v3(-.10, .30, -.06) * e, o + v3(.02, .42, .16) * e, .075 * e, .045 * e, hueso='spine_03').elipse(o + v3(.03, .42, .19) * e, v3(.05, .04, .055) * e, hueso='spine_03')
    for i in range(4):
        q = o + v3(.0 + .022 * i, .42, .23) * e
        b.tubo(q, q + v3(0, .03, .05) * e, q + v3(0, -.02, .09) * e, .015 * e, .008 * e, hueso='spine_03')
    k = m.parte(mat('hierro', '#5a5654', sucio=.95), s=.02, k=.004)
    w = a.muneca * [-1, 1, 1]
    k.cil(w + v3(-.02, 0, 0) * e, w - v3(.12, 0, 0) * e, .075 * e, .068 * e, .01)
    k.tubo(w - v3(.12, 0, 0) * e, w - v3(.34, .02, 0) * e, w - v3(.30, .20, 0) * e, .026 * e, .003 * e)
    m.hue[-2:] = ['lowerarm_r', 'hand_r']
    for x, y, z in ((.16, .22, -.06), (-.18, .24, -.02), (.08, .24, -.12)):
        q = a.pecho + v3(x, y, z) * e
        k.tubo(q, q + v3(0, .06, 0) * e, q + v3(x * .2, .13, -.02) * e, .018 * e, .002, hueso='spine_03')
    faldon(m, a, mat('cuero', '#4a3428'), mat('hierro'), .20, .42, rag=.2, malla='cuerpo')
    cinturon(m, a, mat('cuero', '#2a1e18'), mat('hierro'), .09, malla='cuerpo', off=.02)
    franja(m, a, mat('cuero', '#2a1e18'), (0, a.pecho[1] + .08 * e, 0), (.72, .69, 0), .07 * e, .010, 'cuerpo', borde=mat('hierro'), corta=((0, a.pecho[1], 0), (a.hombro[0] * .92, .28 * e, .5)))
    pantalon(m, a, mat('tela', '#3a3632'), 1.5, malla='cuerpo')
    g = m.parte(mat('limo', '#8aa03a', emite=.35, cluz='#b8ff5a', rug=.2), k=.01, s=.03)
    for i in range(6):
        x = al.random(3)
        g.elipse(a.cintura + v3((x[0] - .5) * .3, (x[1] - .5) * .24, a.torso(a.cintura[1])[2] / e * .92) * e, (.018 + .02 * x[2]) * e, hueso='spine_01')
    m.partes[0].plano(w + v3(-.03, 0, 0) * e, (-1, 0, 0), op='&')
    return _m(m, 'pesado', 1.75)


# ───────────────────────── Fortaleza del Dragón ─────────────────────────
def draconiano(tipo=0):
    c = ['#8a2e22', '#33404e', '#7a2430'][tipo]
    m, a = humano(['draconiano', 'draconiano_lancero', 'sacerdote_dragon'][tipo], sexo=1, musculo=.92 if tipo < 2 else .6, peso=.48, talla=1.94 if tipo < 2 else 1.88, esc={'hand': 1.25, 'neck_01': (1.15, 1.35), 'foot': 1.25})
    e = a.e
    es, ve = mat('escama', c, rel=.8), mat('escama', '#c89a5a' if tipo != 1 else '#8a94a0', frec=.8, rel=.6)
    p = m.parte(es, piel='cuerpo', k=.01)
    p.cuerpo(.006 * e, .010).cuerpo(.004 * e, 'manos').plano((0, a.menton - .02 * e, 0), (0, 1, 0), op='&')
    p.elipse(a.cintura + v3(0, .02, a.torso(a.cintura[1])[2]) + v3(0, 0, .02) * e, v3(.10, .30, .10) * e, op='p', mat=ve, rel=.003)
    m.parte(es, k=.03 * e, hueso='neck_01').caps(a.cuello - v3(0, .02, 0) * e, a.cc - v3(0, .02, .03) * e, .08 * e, .075 * e)
    hu = mat('hueso', '#4a3a34' if tipo != 1 else '#b8a888')
    cabeza_dragon(m, a.cc + v3(0, .02, .0) * e, .225 * e, es.de(frec=1.6), ve.de(frec=1.6), '#ffc02a', cuernos=['atras', 'corona', 'arriba'][tipo], cuerno=hu, brasa=luz('#ff7a1a', .8))
    cola(m, a, es, .85, .085, hu)
    ac = mat('acero', ['#5a4a48', '#7a2a22', '#5a4a48'][tipo])
    bo = mat('oro', '#c8923a')
    fu = luz('#ff7a1e', .9)
    if tipo < 2:
        garras(m, a, mat('hueso', '#2a2020'), .9, 1.1)
        coraza(m, a, ac, bo, 'lisa' if tipo == 0 else 'surcos', 'llama', fu if tipo else None, malla='cuerpo', lamas=2)
        hombreras(m, a, 'grande' if tipo else 'placas', ac, bo, 'pinchos', 1.05, 'cuerpo')
        brazales(m, a, ac, bo, 'placas', 'cuerpo', 'pinchos' if tipo else None)
        cinturon(m, a, mat('cuero', '#2c1a16'), bo, .06, malla='cuerpo', forma='llama')
        escarcelas(m, a, ac, bo, .2, 'cuerpo')
        faldon(m, a, mat('tela', '#6a1a1a' if tipo == 0 else '#2a3444'), bo, .11, .45, malla='cuerpo')
        grebas(m, a, ac, bo, 'cuerpo')
        if tipo:
            capa(m, a, mat('tela', '#7a1e1e'), bo, 1.35, 54, .1, malla='cuerpo')
            arma_en(m, 'lanza', 6)
            return _m(m, 'lancero')
        arma_en(m, 'espada', 6)
        arma_en(m, 'escudo', 6, 'lowerarm_l')
        return _m(m, 'guerrero')
    garras(m, a, mat('hueso', '#2a2020'), .9)
    te, t2 = mat('tela', '#7a1c1c'), mat('tela', '#2c1a1e')
    tunica(m, a, te, bo, 1.75, .16, 1.75, .07, malla='cuerpo')
    faldon(m, a, t2, bo, .08, .66, atras=False, emblema='llama', malla='cuerpo', off=.045)
    cinturon(m, a, bo, bo, .05, forma='llama', gema=fu, malla='cuerpo', off=.025)
    esclavina(m, a, t2, bo, 'cuerpo', .24)
    esclavina(m, a, te, bo, 'cuerpo', .16)
    collar_alto(m, a, te, bo, .16, 5, 'cuerpo', 1.7)
    arma_en(m, 'baston', 6)
    return _m(m, 'mago')


def _dragon(n, c, vi, ojo, L=2.6, gordo=1., alas_=True, membrana='#8a3a2a', cab=1., cuernos='atras', cuerno=None, puas=1., m=None, brasa=None, patas=1., frec=1., rel=1.):
    """Dragón completo sobre el esqueleto cuadrúpedo alado."""
    m = m or bestia(n, 'dragon', L)
    if alas_:
        m.fino = 420
    j = m.j
    es, ve = mat('escama', c, frec=.7 * frec, rel=1.2 * rel), mat('escama', vi, frec=.5 * frec, rel=1.1 * rel)
    cu = cuerno or mat('hueso', '#5a4a40')
    g = gordo
    p = m.parte(es, k=.09, s=.10)
    H = ['hips', 'spine_0', 'spine_1', 'spine_2', 'spine_3', 'spine_4']
    P = [j('hips') - v3(0, .02, .05), j('spine_0') - v3(0, .03, 0), j('spine_1') - v3(0, .03, 0), j('spine_2') - v3(0, .0, 0), j('spine_3'), j('spine_4'), j('head')]
    cadena(p, P, [.21 * g, .245 * g, .27 * g, .23 * g, .155 * g, .135 * g, .125 * g], H)
    for i in range(6):
        p.caps(P[i] - v3(0, .17 * g, 0), P[i + 1] - v3(0, .15 * g if i < 3 else .10, 0), .16 * g if i < 3 else .09, .15 * g if i < 2 else .085, op='p', off=.015, mat=ve, rel=.004, hueso=H[i])
    T = ['tail_1', 'tail_2', 'tail_3', 'tail_4', 'tail_5', 'tail_6']
    Q = [j('hips') + v3(0, .0, -.05)] + [j(t) for t in T[1:]] + [j('tail_tip')]
    cadena(p, Q, [.20 * g, .165 * g, .125 * g, .092 * g, .064 * g, .042 * g, .012], T)
    q = m.parte(es, k=.05, s=.05, sim=True)
    w = patas
    J = lambda *h: [j(x + '_l') for x in h]
    cadena(q, [j('back_leg_hip_l') + v3(.03, .10, .05), *J('back_leg', 'back_ankle', 'back_foot', 'back_toes')], [.19 * w, .15 * w, .095 * w, .070 * w, .065 * w], ['back_leg_hip_l', 'back_leg_l', 'back_ankle_l', 'back_foot_l'])
    cadena(q, [j('front_leg_collar_l') + v3(.03, .20, 0), *J('front_leg', 'front_ankle', 'front_foot', 'front_toes')], [.14 * w, .115 * w, .078 * w, .060 * w, .055 * w], ['front_leg_collar_l', 'front_leg_l', 'front_ankle_l', 'front_foot_l'])
    k = m.parte(cu, sim=True, s=.02)
    for h, t in (('back_toes_l', j('back_toes_l')), ('front_toes_l', j('front_toes_l'))):
        for i in range(3):
            f = np.radians(-24 + 24 * i)
            d = v3(np.sin(f), 0, np.cos(f))
            q.tubo(t + v3(0, .02, 0), t + d * .09 + v3(0, .045, 0), t + d * .17 + v3(0, -.005, 0), .045 * w, .026 * w, hueso=h)
            k.tubo(t + d * .16, t + d * .23 + v3(0, .02, 0), t + d * .27 - v3(0, .035, 0), .024 * w, .002, hueso=h)
        k.tubo(t - v3(0, 0, .02), t + v3(.02, .02, -.09), t + v3(.02, -.03, -.13), .022 * w, .002, hueso=h)
    s = m.parte(cu, s=.05, k=.004)  # púas del lomo
    linea = [(P[i], P[i + 1], H[i], [.21, .245, .27, .23, .155, .135, .125][i] * g) for i in range(6)] + [(Q[i], Q[i + 1], T[i], [.20, .165, .125, .092, .064, .042][i] * g) for i in range(5)]
    for a_, b_, h, r in linea:
        for f in (.15, .65):
            o = a_ + (b_ - a_) * f + v3(0, r * .90, 0)
            t = (.10 + .22 * r) * puas
            s.tubo(o, o + v3(0, t * .6, -.02), o + v3(0, t, -t * .7), t * .24, .003, hueso=h)
    if alas_:
        W = ['wing_1_l', 'wing_2_l', 'wing_3_l', 'wing_4_l', 'wing_5_l', 'wing_tip_l']
        X = [j(x) for x in W]
        D = [(j(f'wing_feather_{i}_0_l'), j(f'wing_feather_{i}_1_l'), j(f'wing_feather_{i}_tip_l'), i) for i in (5, 4, 3, 2, 1)]
        hu = m.parte(es, k=.03, s=.04, sim=True)
        cadena(hu, [j('shoulder_l') + v3(.10, .10, .10), *X], [.115, .095, .068, .060, .050, .036, .008], ['shoulder_l', 'wing_1_l', 'wing_2_l', 'wing_3_l', 'wing_4_l', 'wing_5_l'])
        for a_, b_, c_, i in D:
            hu.tubo(a_, 2 * b_ - (a_ + c_) / 2, c_, .030, .008, hueso=f'wing_feather_{i}_1_l' if i > 0 else None)
        for x in (X[2], X[3]):
            k.tubo(x, x + v3(.02, .06, .10), x + v3(.05, .02, .19), .030, .002, hueso='wing_3_l')
        me = m.parte(mat('piel', membrana, frec=.9, rel=3, sombra=None or '#2a0e0c', rug=.7), sim=True, k=.004, piel=None, s=.10)
        # tramos: punta-5, 5-4, 4-3, 3-2, 2-1, 1-cuerpo
        seg = [([X[4], X[5], v3(3.25, .60, .52), D[0][2]], 'wing_5_l'), ([X[4], D[0][2], (D[0][2] + D[1][2]) / 2 + v3(-.05, 0, .16), D[1][2], X[3]], 'wing_feather_5_1_l'), ([X[3], D[1][2], (D[1][2] + D[2][2]) / 2 + v3(-.02, 0, .18), D[2][2], X[2]], 'wing_feather_4_1_l'),
               ([X[2], D[2][2], (D[2][2] + D[3][2]) / 2 + v3(0, 0, .16), D[3][2], X[1]], 'wing_feather_3_1_l'), ([X[1], D[3][2], (D[3][2] + D[4][2]) / 2 + v3(0, 0, .10), D[4][2], X[0]], 'wing_feather_2_1_l'), ([X[0], D[4][2], v3(.22, .72, .02), v3(.12, .74, .30)], 'wing_feather_1_1_l')]
        for pts, h in seg:
            pl = np.array(pts)
            c0 = pl.mean(0)
            u, _, vt = np.linalg.svd(pl - c0)
            n_ = vt[2] if vt[2][1] > 0 else -vt[2]
            ex = vt[0]
            ez = n_
            ey = np.cross(ez, ex)
            R = np.stack([ex, ey, ez], 1)
            f = (pl - c0) @ R[:, :2]
            c1 = f.mean(0)
            f = c1 + (f - c1) * 1.03
            me.prisma(poli(*f), c0, .011, R, hueso=h)
    d = j('mouth_upper_tip') - j('head')
    cabeza_dragon(m, j('head') + v3(0, .01, .0), .40 * cab, es.de(frec=.7 * frec * 1.5, rel=.8 * rel), ve.de(frec=1.2 * frec), ojo, marco(d + v3(0, .06, 0)), cuernos, 'head', 'mouth_lower', cuerno=cu, brasa=brasa)
    return m


def cria_dragon():
    m = _dragon('cria_dragon', '#9a4a26', '#e0b46a', '#ffe04a', 2.4, 1.05, cab=1.45, cuernos='arriba', puas=.8, membrana='#c86a30', patas=1.05)
    return _m(m, 'dragon', .52, vuela=.5)


def salamandra():
    m = _dragon('salamandra', '#2c2226', '#ff8a2a', '#ffe04a', 2.4, 1.0, alas_=False, cab=1.05, cuernos='ninguno', puas=0.01, patas=1.1)
    j = m.j
    fu = mat('lava', '#ff7a1a', emite=.85, cluz='#ffa02a', frec=1.5)
    p = m.parte(fu, s=.06, k=.03)
    P = [j(h) for h in ('head', 'spine_4', 'spine_3', 'spine_2', 'spine_1', 'spine_0', 'hips', 'tail_2', 'tail_3', 'tail_4', 'tail_5', 'tail_6')]
    H = ['spine_4', 'spine_3', 'spine_2', 'spine_1', 'spine_0', 'hips', 'tail_1', 'tail_2', 'tail_3', 'tail_4', 'tail_5']
    R = [.12, .13, .15, .22, .26, .24, .20, .16, .12, .09, .06, .04]
    for i in range(11):
        for f in (.2, .7):
            o = P[i] + (P[i + 1] - P[i]) * f + v3(0, R[i] * .85, 0)
            h = .13 + .35 * R[i]
            p.tubo(o, o + v3(.02 * (-1) ** i, h * .7, 0), o + v3(0, h * 1.25, -h * .7), h * .30, .004, hueso=H[i])
    q = m.parte(fu, s=.05, sim=True)
    for i, h in enumerate(('spine_0', 'spine_1', 'hips', 'tail_1')):
        o = j(h if h != 'tail_1' else 'tail_2') + v3(.18 - .02 * i, .08, .04)
        q.elipse(o, v3(.05, .035, .07), hueso=h)
    return _m(m, 'salamandra', .62)


def caballero_carmesi():
    m, a = humano('caballero_carmesi', sexo=1, musculo=.9, peso=.52, talla=1.98, esc={'hand': 1.1})
    e = a.e
    ac, bo, te = mat('acero', '#7a1f22', sombra='#2a080a'), mat('oro', '#c08a3a'), mat('tela', '#1e1618')
    fu = luz('#ff5a2a', .95)
    camisa(m, a, mat('malla', '#3a3034'), 1.6, malla='cuerpo')
    coraza(m, a, ac, bo, 'rica', 'llama', fu, malla='cuerpo')
    gola(m, a, ac, bo, .065, malla='cuerpo')
    cinturon(m, a, mat('cuero', '#1e1412'), bo, malla='cuerpo', forma='llama')
    hombreras(m, a, 'grande', ac, bo, 'pinchos', 1.12, 'cuerpo', gema=fu)
    brazales(m, a, ac, bo, 'placas', 'cuerpo', 'aleta')
    codales(m, a, ac, bo, 'cuerpo')
    guantes(m, a, mat('cuero', '#1e1412'), ac, bo, 'cuerpo')
    pantalon(m, a, mat('malla', '#3a3034'), malla='cuerpo')
    escarcelas(m, a, ac, bo, .22, 'cuerpo')
    quijotes(m, a, ac, bo, 'cuerpo')
    faldon(m, a, te, bo, .12, .5, emblema='llama', rag=.12, malla='cuerpo')
    rodilleras(m, a, ac, bo, 'cuerpo', pincho=True)
    grebas(m, a, ac, bo, 'cuerpo')
    yelmo_cerrado(m, a, ac, bo, 'cuerpo', visera='ranura', brillo='#ff6a2a', cresta=mat('pluma', '#1a1214'))
    cornamenta(m, a, mat('hueso', '#3a2a28'), 'cuerpo', 'demonio', .95)
    capa(m, a, te, bo, 1.8, 58, .2, malla='cuerpo')
    arma_en(m, 'mandoble', 6)
    return _m(m, 'dosmanos')


# ───────────────────────── Reino del Eclipse ─────────────────────────
def acolito():
    m, a = humano('acolito', sexo=1, musculo=.45, peso=.3, talla=1.82)
    e = a.e
    te, t2, bo = mat('tela', '#1c182e'), mat('tela', '#5a3aa0'), mat('oro', '#b89af0')
    vi = luz('#c07aff', 1.)
    tunica(m, a, te, bo, 1.84, .16, 1.85, .075, malla='cuerpo')
    guantes(m, a, mat('piel', '#6a5a80'), malla='cuerpo')
    zapato(m, a, mat('cuero', '#14101c'), bo, malla='cuerpo')
    esclavina(m, a, t2, bo, 'cuerpo', .22)
    faldon(m, a, t2, bo, .075, .66, atras=False, emblema='luna', malla='cuerpo', off=.05)
    cinturon(m, a, mat('cuero', '#1a1424'), bo, .05, forma='luna', gema=vi, malla='cuerpo', off=.03)
    capucha(m, a, te, bo, 'cuerpo', punta=.8)
    q = m.parte(mat('liso', '#0a0812', rug=.2, metal=.4), hueso='head', k=.004)  # máscara lisa de luna
    o = a.cc + v3(0, -.005, a.cr[2] / e + .018) * e
    q.prisma(disco(.088 * e, 22, .85), o, .010 * e, curva=.12 * e, bisel=.6)
    m.parte(bo, hueso='head').prisma(luna(.066 * e), o + v3(0, .02, .010) * e, .006 * e, curva=.12 * e, bisel=.5)
    m.parte(vi, hueso='head').elipse(o + v3(0, .022, .016) * e, v3(.014, .018, .008) * e)
    halo(m, a, bo, .16, 'cuerpo', z=-.12, y=.04, gr=.006)
    arma_en(m, 'baston', 7)
    return _m(m, 'mago')


def sombra():
    m, a = sin_cuerpo('sombra', sexo=1, musculo=.6, peso=.1, talla=1.85, esc={'hand': 1.6, 'lowerarm': (1.3, .8), 'upperarm': (1.1, .8), 'neck_01': (1.1, .9)})
    m.c = m.c0
    m.oculta_en_cuerpo = False
    e, al = a.e, np.random.default_rng(8)
    so = mat('espectro', '#17121f', emite=.0, brillo=.16, cluz='#8a4aff', luz='#3a2c56', sombra='#050309')
    p = m.parte(so, piel='cuerpo', k=.02 * e)
    p.cuerpo(.004 * e, .012).cuerpo(.002 * e, 'manos').plano((0, a.pelvis[1] - .12 * e, 0), (0, -1, 0), op='&', k=.02 * e)
    q = m.parte(so, k=.03 * e, piel='falda')
    for i in range(11):
        f = i * .571
        b = v3(.095 * np.cos(f), 0, .075 * np.sin(f)) * e
        q.tubo(v3(0, a.pelvis[1] - .02 * e, 0) + b, v3(0, a.pelvis[1] * .5, 0) + b * 1.8, v3(0, a.pelvis[1] * (.05 + .28 * al.random()), 0) + b * (1.2 + .8 * al.random()), .062 * e, .005 * e)
    c = a.cc
    h = m.parte(so, hueso='head', k=.03 * e)
    h.elipse(c, v3(.088, .125, .10) * e)
    for i in range(9):
        f = i / 8
        d = v3(np.sin(np.radians(-60 + 120 * f)), np.cos(np.radians(-60 + 120 * f)), -.6)
        h.tubo(c + d * .07 * e, c + d * .15 * e, c + d * .24 * e + v3(0, .05, -.05) * e, .035 * e, .003 * e)
    vi = m.parte(luz('#c89aff', 1.), hueso='head')
    for s in (-1, 1):
        vi.elipse(c + v3(.036 * s, .018, .092) * e, v3(.026, .010, .012) * e, rot(z=-20 * s))
    vi.tubo(c + v3(-.045, -.055, .082) * e, c + v3(0, -.085, .11) * e, c + v3(.045, -.055, .082) * e, .007 * e, .005 * e)
    garras(m, a, mat('liso', '#c89aff', emite=.5, cluz='#a86aff'), 2.4, r=.010)
    s = m.parte(so, k=.02 * e, s=.03, sim=True)
    for i in range(5):
        o = a.hombro + v3(.02 * i, .05 - .01 * i, -.02 * (i % 2)) * e
        s.tubo(o, o + v3(.04, .09, -.04) * e, o + v3(.03, .20 - .02 * i, -.10) * e, .040 * e, .003 * e, hueso='hombro_l')
    return _m(m, 'espectro', 1.0, vuela=.05)


def angel_caido(m=None, a=None):
    if m is None:
        m, a = humano('angel_caido', sexo=1, musculo=.8, peso=.35, talla=1.95)
    e = a.e
    pi, bo, te = mat('piel', '#b4a8bc', sombra='#6a5a7a', luz='#ded4e4'), mat('oro', '#8a7aa8'), mat('tela', '#2a2440')
    ne, ne2 = mat('pluma', '#1c1828', esc=.8, luz='#4a4068'), mat('pluma', '#3a3254', esc=.8, luz='#6a5a94')
    vi = luz('#c89aff', 1.)
    piel(m, a, pi, malla='cuerpo')
    ojos_luz(m, a, '#d8b0ff', 1.05)
    media = m.parte(bo, piel='cuerpo')
    yp = a.pecho[1] + .10 * e
    media.cuerpo(.016 * e, .012).prisma(poli((0, .10), (.12, .13), (.17, .02), (.10, -.08), (0, -.16), esp=True) * e, (0, yp, .3), .3, op='&')
    media.prisma(poli((0, .10), (.12, .13), (.17, .02), (.10, -.08), (0, -.16), esp=True) * e, (0, yp, .3), .3, op='p', modo=2, off=.008 * e, mat=mat('acero', '#4a4460'), rel=.003)
    m.parte(vi, hueso='spine_03').prisma(EMBLEMAS['rombo'](.04 * e), (0, yp - .02 * e, a.frente(yp) + .012 * e), .012 * e, bisel=.7)
    hombreras(m, a, 'placas', mat('acero', '#4a4460'), bo, 'cresta', 1.0, 'cuerpo')
    brazales(m, a, mat('acero', '#4a4460'), bo, 'placas', 'cuerpo', 'aleta')
    cinturon(m, a, mat('cuero', '#1c1626'), bo, .06, malla='cuerpo', forma='luna', gema=vi)
    faldar(m, a, te, bo, 1, .5, 'cuerpo') if False else tunica(m, a, te, bo, 1.55, .12, 0, rag=.2, abierta=30, malla='cuerpo')
    m.partes[-1].plano((0, a.pelvis[1] + .06 * e, 0), (0, 1, 0), op='&')
    pantalon(m, a, mat('tela', '#1e1a2c'), malla='cuerpo')
    grebas(m, a, mat('acero', '#4a4460'), bo, 'cuerpo')
    pelo(m, a, mat('pelo', '#d8d0e4'), 'melena', 'cuerpo')
    h = m.parte(bo, hueso='head', k=.003)  # halo roto
    o = a.cc + v3(0, .19, -.02) * e
    h.toro(o, .13 * e, .010 * e, (0, 1, -.2), arco=118)
    h.toro(o + v3(.03, .02, -.05) * e, .13 * e, .009 * e, (.2, 1, .1), arco=26, cara=(0, 0, -1))
    alas(m, a, ne, ne2, 1.65, 'pluma', roto=1)
    arma_en(m, 'lanza', 7)
    return _m(m, 'lancero', 1.05, vuela=.35)


def centinela():
    m, a = sin_cuerpo('centinela', sexo=1, musculo=1, peso=.55, talla=1.85, esc={'upperarm': (1.1, 1), 'lowerarm': (1.15, 1), 'hand': 1.3, 'clavicle': 1.3, 'thigh': (.9, 1), 'neck_01': (.6, 1)})
    e = a.e
    ob = mat('cristal', '#15131f', frec=.8, rel=.5, sombra='#05040a', luz='#2c2744', arista='#5d4f96', rug=.12, metal=.35)
    vi = luz('#b06aff', 1.)
    golem(m, a, ob, mat('lava', '#1a1030', emite=.0, cluz='#a45aff', brillo=.9, esc=.5), vi, 'cristal', 1.18, cabeza=False, puno=1.25)
    c = a.cc
    h = m.parte(ob, hueso='head', k=.004)
    h.prisma(poli((.075, -.13), (.105, .0), (.075, .13), (0, .20), esp=True) * e, c, .095 * e, bisel=1.1)
    h.caja(c + v3(0, .015, .10) * e, v3(.075, .011, .06) * e, .003, op='-', mat=mat('liso', '#0a0612'))
    m.parte(vi, hueso='head').caja(c + v3(0, .015, .070) * e, v3(.062, .010, .02) * e, .003)
    for s in (-1, 1):
        h.prisma(poli((-.02, 0), (.035, .02), (.02, .20), (0, .26)) * [s * e, e], c + v3(.085 * s, .03, -.02) * e, .014 * e, bisel=.8)
    k = m.parte(vi, hueso='spine_03')
    k.prisma(EMBLEMAS['rombo'](.075 * e), a.pecho + v3(0, .10, .215) * e, .02 * e, bisel=.8)
    cristales(m, ob, a.pecho + v3(0, .24, -.16) * e, .26 * e, 7, 'cuerpo', 'spine_03', (0, 1, -.5))
    cristales(m, ob, a.hombro + v3(.05, .17, 0) * e, .22 * e, 5, 'cuerpo', 'hombro_l', (.5, 1, 0), sim=True)
    arma_en(m, 'gran_martillo', 7, esc=1.1)
    return _m(m, 'dosmanos', 1.45)


def hoja_vacio():
    m, a = humano('hoja_vacio', sexo=0, musculo=.75, peso=.32, talla=1.84, esc={'hand': 1.1})
    e = a.e
    ac, bo, te = mat('acero', '#262238'), mat('oro', '#a48ae8'), mat('tela', '#17132a')
    vi = luz('#c06aff', 1.)
    camisa(m, a, mat('escama', '#1e1a30', frec=1.6, rel=.4), 1.95, malla='cuerpo')
    coraza(m, a, ac, bo, 'lisa', 'rombo', vi, malla='cuerpo', lamas=1, off=.016)
    cinturon(m, a, mat('cuero', '#120e1c'), bo, .05, malla='cuerpo')
    hombreras(m, a, 'placas', ac, bo, 'pinchos', .95, 'cuerpo')
    brazales(m, a, ac, bo, 'placas', 'cuerpo', 'aleta', vi)
    guantes(m, a, mat('cuero', '#120e1c'), malla='cuerpo', garras=bo)
    pantalon(m, a, mat('escama', '#1e1a30', frec=1.6, rel=.4), malla='cuerpo')
    faldon(m, a, te, bo, .08, .6, rag=.2, malla='cuerpo')
    escarcelas(m, a, ac, bo, .18, 'cuerpo')
    rodilleras(m, a, ac, bo, 'cuerpo', pincho=True)
    grebas(m, a, ac, bo, 'cuerpo')
    yelmo_cerrado(m, a, ac, bo, 'cuerpo', visera='ranura', brillo='#d08aff')
    q = m.parte(ac, hueso='head', k=.004)
    for i in range(5):  # cresta de cuchillas
        t = np.radians(30 + 26 * i)
        d = v3(0, np.sin(t), np.cos(t) * -1 if i > 2 else np.cos(t))
        d = v3(0, np.sin(np.radians(70 + 28 * i)), np.cos(np.radians(70 + 28 * i)))
        q.prisma(poli((-.02, 0), (.022, 0), (.004, .16 - .012 * i)) * e, a.cc + d * a.cr * .98, .007 * e, rot(y=90) @ rot(z=-(70 + 28 * i) + 90), bisel=.5)
    capa(m, a, te, vi, 1.5, 40, .35, malla='cuerpo')
    arma_en(m, 'espada', 7)
    arma_en(m, 'espada', 7, 'hand_l')
    return _m(m, 'duelista')


def rig_ojo(n=6):
    h = [('raiz', None, (0, 0, 0)), ('cuerpo', 'raiz', (0, 1.35, 0)), ('iris', 'cuerpo', (0, 1.35, .0)), ('parpado', 'cuerpo', (0, 1.35, 0))]
    for i in range(n):
        f = i * 2 * np.pi / n + np.pi / n
        b = v3(np.cos(f) * .30, 1.08, np.sin(f) * .30)
        for q in range(3):
            h.append((f'tent_{i}_{q}', f'tent_{i}_{q - 1}' if q else 'cuerpo', b + v3(np.cos(f) * .10 * q, -.30 * q, np.sin(f) * .10 * q)))
    return rig_nuevo('ojo', h)


def ojo():
    r = rig_ojo()
    m = Modelo('ojo', rig=r, L=1.7)
    m.meta = {'rig': 'ojo', 'marcha': 1}
    al = np.random.default_rng(3)
    ca, vi = mat('limo', '#3a2450', frec=.9, rug=.25, luz='#7a4aa8', sombra='#140a20'), luz('#c87aff', 1.)
    o = v3(0, 1.35, 0)
    p = m.parte(ca, k=.06, s=.06, hueso='cuerpo')
    p.elipse(o, (.47, .45, .46)).elipse(o + v3(0, .0, .32), (.33, .30, .35), op='-', k=.05)
    g = m.parte(mat('piel', '#d8c8d8', rug=.12, frec=1.2, rel=.6, sucio=.2, sombra='#8a4a7a'), hueso='iris')
    g.elipse(o + v3(0, 0, .08), .355)
    g.elipse(o + v3(0, 0, .44), .215, op='p', mat=mat('cristal', '#9a4aff', emite=.55, cluz='#b46aff', frec=2), bl=.004)
    g.elipse(o + v3(0, 0, .44), (.055, .16, .1), op='p', mat=mat('liso', '#050308', rug=.05), bl=.003)
    for i in range(12):  # venas
        f = i * .5236
        d = v3(np.cos(f), np.sin(f), 0)
        g.tubo(o + d * .34 + v3(0, 0, .12), o + d * .30 + v3(.02, .02, .27), o + d * .22 + v3(0, 0, .37), .012, .003, op='p', mat=mat('liso', '#8a2a5a'), off=.004)
    k = m.parte(ca, k=.03, hueso='parpado', s=.05)
    k.tubo(o + v3(-.36, .05, .30), o + v3(0, .42, .50), o + v3(.36, .05, .30), .065, .065)
    k.tubo(o + v3(-.36, -.02, .30), o + v3(0, -.40, .48), o + v3(.36, -.02, .30), .055, .055, hueso='cuerpo')
    h = m.parte(mat('hueso', '#2a1a3a'), k=.01, hueso='cuerpo')
    for i in range(14):
        z, f = -.25 + 1.2 * al.random(), al.random() * 6.283
        d = v3(np.sqrt(max(0, 1 - z * z)) * np.cos(f), z, -abs(np.sqrt(max(0, 1 - z * z)) * np.sin(f)) * .9 + .1)
        d /= np.linalg.norm(d)
        q = o + d * .43
        h.tubo(q, q + d * .10, q + d * .20 + v3(0, .05, -.04), .036, .003)
    e = m.parte(luz('#ffcf6a', .9), hueso='cuerpo')
    for i in range(5):  # ojos menores
        f = np.radians(-60 + 30 * i)
        d = v3(np.sin(f) * .9, .80, -.05 - .2 * np.cos(f * 2))
        e.elipse(o + d / np.linalg.norm(d) * .44, .040)
    t = m.parte(ca, k=.02, s=.05)
    for i in range(6):
        J = [r.j(f'tent_{i}_{q}') for q in range(3)]
        J.append(J[2] + (J[2] - J[1]) * 1.1)
        cadena(t, J, [.085, .062, .042, .008], [f'tent_{i}_{q}' for q in range(3)])
    return _m(m, 'ojo', 1.0, vuela=.15)


def heraldo_menor():
    m, a = humano('heraldo_menor', sexo=1, musculo=.75, peso=.45, talla=1.95)
    e = a.e
    ac, bo, te, t2 = mat('acero', '#3a3454'), mat('oro', '#e0b458'), mat('tela', '#17132a'), mat('tela', '#4a2a8a')
    vi = luz('#ffd27a', 1.)
    camisa(m, a, te, 1.9, malla='cuerpo')
    tunica(m, a, te, bo, 1.7, .13, 0, malla='cuerpo')
    coraza(m, a, ac, bo, 'pectoral', 'sol', vi, malla='cuerpo')
    gola(m, a, ac, bo, malla='cuerpo')
    cinturon(m, a, mat('cuero', '#17121e'), bo, .06, forma='sol', gema=vi, malla='cuerpo', off=.028)
    faldon(m, a, t2, bo, .10, .62, emblema='sol', malla='cuerpo', off=.05)
    hombreras(m, a, 'grande', ac, bo, 'alas', 1.0, 'cuerpo', gema=vi)
    brazales(m, a, ac, bo, 'placas', 'cuerpo')
    guantes(m, a, mat('cuero', '#17121e'), malla='cuerpo')
    grebas(m, a, ac, bo, 'cuerpo')
    yelmo_cerrado(m, a, ac, bo, 'cuerpo', visera='te', brillo='#ffd27a', corona=bo)
    halo(m, a, bo, .21, 'cuerpo', 12, z=-.15, y=.05)
    capa(m, a, t2, bo, 1.8, 60, .08, malla='cuerpo')
    arma_en(m, 'baston', 7)
    return _m(m, 'mago')


# ───────────────────────── de todas partes ─────────────────────────
def urraca():
    ne = mat('pluma', '#16181f', esc=.6, luz='#3a5a7a')
    m = _ave('urraca', ne, ne, mat('pluma', '#1c3a4a', esc=.6, luz='#4aa0a8'), '#2a2a30', '#ffe04a', gordo=1.0, cola_=1.5, garra='#2a2a30')
    j = m.j
    b = m.parte(mat('pluma', '#e6e8ec', esc=.6), k=.03, s=.05)
    b.elipse(j('spine_0') + v3(0, -.06, .05), v3(.14, .12, .20), hueso='spine_0')
    k = m.parte(mat('oro', '#e0b040'), hueso='mouth_upper', k=.003)
    k.toro(j('mouth_upper_tip') + v3(0, -.09, -.05), .045, .010, (1, 0, 0))
    m.parte(luz('#ff4a5a', .9), hueso='mouth_upper').elipse(j('mouth_upper_tip') + v3(0, -.145, -.05), .024)
    s = m.parte(mat('tela', '#7a5a34'), hueso='spine_0', k=.03)
    s.elipse(j('spine_0') + v3(.15, .05, -.10), v3(.09, .11, .10)).elipse(j('spine_0') + v3(.13, .15, -.08), v3(.03, .04, .03))
    g = m.parte(mat('oro', '#e0b040'), hueso='spine_0')
    for i in range(6):
        g.cil(j('spine_0') + v3(.13 + .02 * np.cos(i), .17 + .008 * i, -.08 + .03 * np.sin(i)), j('spine_0') + v3(.13 + .02 * np.cos(i), .18 + .008 * i, -.08 + .03 * np.sin(i)), .024, None, .003)
    return _m(m, 'volador', .80, vuela=.4)


def mimico():
    r = rig_nuevo('mimico', [('raiz', None, (0, 0, 0)), ('cuerpo', 'raiz', (0, .20, 0)), ('tapa', 'cuerpo', (0, .62, -.34)), ('lengua_1', 'cuerpo', (0, .55, .15)), ('lengua_2', 'lengua_1', (0, .52, .52)), ('brazo_1_l', 'cuerpo', (.52, .42, .05)), ('brazo_2_l', 'brazo_1_l', (.86, .52, .20))])
    m = Modelo('mimico', rig=r, L=1.6)
    m.meta = {'rig': 'mimico', 'marcha': 1}
    ma, hi = mat('madera', '#7a4e2c', frec=.9), mat('oro', '#c8963c')
    p = m.parte(ma, hueso='cuerpo', k=.004)
    p.caja((0, .34, 0), (.52, .28, .35), .02).caja((0, .50, 0), (.45, .28, .28), .02, op='-', mat=mat('piel', '#7a1f2c', rug=.2))
    t = m.parte(ma, hueso='tapa', k=.004)
    R = rot(x=-28)
    q = lambda *x: v3(0, .62, -.34) + R @ v3(*x)
    t.cil(q(-.52, .0, .35), q(.52, .0, .35), .35, None, .02, cara=(0, 1, 0)).cil(q(-.45, -.01, .35), q(.45, -.01, .35), .28, None, .02, op='-', mat=mat('piel', '#7a1f2c', rug=.2)).plano(q(0, 0, .35), R @ v3(0, -1, 0), op='&')
    b, bt = m.parte(hi, hueso='cuerpo', k=.004), m.parte(hi, hueso='tapa', k=.004)
    for x in (-.40, .40):
        b.caja((x, .34, 0), (.045, .295, .365), .01).caja((x, .50, 0), (.06, .28, .28), .02, op='-')
        bt.cil(q(x - .045, 0, .35), q(x + .045, 0, .35), .366, None, .008, cara=(0, 1, 0)).cil(q(x - .06, 0, .35), q(x + .06, 0, .35), .29, None, .01, op='-').plano(q(0, 0, .35), R @ v3(0, -1, 0), op='&')
    b.caja((0, .10, 0), (.53, .035, .36), .01).caja((0, .56, .35), (.52, .03, .02), .01)
    b.prisma(poli((.08, .10), (.09, -.06), (0, -.13), esp=True), (0, .40, .36), .02, bisel=.6)
    d, dt = m.parte(mat('hueso', '#efe4c8'), hueso='cuerpo', s=.01), m.parte(mat('hueso', '#efe4c8'), hueso='tapa', s=.01)
    for i in range(9):
        x = (i - 4) * .108
        l = .13 + .05 * ((i * 5) % 3) / 2
        d.tubo((x, .60, .32), (x, .60 + l * .6, .345), (x * .98, .60 + l, .30), .036, .002)
        a_ = q(x + .02, 0.0, .68)
        dt.tubo(a_, a_ + R @ v3(0, -l * .6, .02), a_ + R @ v3(0, -l, -.03), .034, .002)
    for z in (-.15, .05):
        for s in (-1, 1):
            d.tubo((s * .48, .60, z), (s * .485, .68, z), (s * .45, .74, z), .032, .002)
    o = m.parte(luz('#ffd23a', 1.), hueso='tapa')
    for s in (-1, 1):
        o.elipse(q(.20 * s, .05, .40) + v3(0, -.01, .0), (.075, .055, .06))
    l = m.parte(mat('limo', '#c84a6a', rug=.15, frec=1.2), k=.03, s=.06)
    l.tubo((0, .50, -.10), (0, .56, .20), (0, .56, .46), .13, .115, hueso='lengua_1').tubo((0, .56, .46), (.04, .54, .80), (.08, .24, .92), .115, .04, hueso='lengua_2')
    br = m.parte(mat('piel', '#5a2a4a', rug=.4, frec=1.2, rel=2), k=.02, s=.05, sim=True)
    br.tubo((.48, .42, .05), (.72, .66, .02), (.88, .50, .20), .075, .055, hueso='brazo_1_l').caps((.88, .50, .20), (.92, .20, .40), .058, .055, hueso='brazo_2_l')
    g = m.parte(mat('hueso', '#2a1a20'), sim=True, hueso='brazo_2_l')
    for i in range(3):
        g.tubo((.92, .19, .42), (.86 + .06 * i, .16, .52), (.84 + .08 * i, .03, .56), .030, .002)
    c = m.parte(hi, hueso='cuerpo', s=.02)
    al = np.random.default_rng(2)
    for i in range(14):
        x = al.random(3)
        o_ = v3((x[0] - .5) * .75, .42 + .05 * x[1], (x[2] - .5) * .4)
        c.cil(o_, o_ + v3((x[1] - .5) * .02, .014, 0), .042, None, .004)
    return _m(m, 'mimico', .95)


def cristal():
    r = rig_nuevo('fijo', [('raiz', None, (0, 0, 0)), ('cuerpo', 'raiz', (0, .2, 0))])
    m = Modelo('cristal', rig=r, L=1.9)
    m.meta = {'rig': 'fijo', 'marcha': 1}
    ne, vi = mat('cristal', '#241a40', frec=.9, luz='#4a3a84', arista='#9a7ae0', rug=.1), mat('cristal', '#7a3ad0', emite=.35, cluz='#b87aff', frec=1.2, sombra='#3a1470')
    cristales(m, vi, v3(0, .35, 0), 1.35, 1, 'cuerpo', 'cuerpo', (0, 1, 0), ab=.0)
    cristales(m, ne, v3(0, .10, 0), .95, 9, 'cuerpo', 'cuerpo', (0, 1, 0), semilla=4, ab=1.)
    cristales(m, vi, v3(0, .08, 0), .55, 8, 'cuerpo', 'cuerpo', (0, .8, .1), semilla=8, ab=1.4)
    p = m.parte(mat('roca', '#3a3644', esc=.5), hueso='raiz', k=.08)
    for i in range(8):
        f = i * .785
        p.elipse((.36 * np.cos(f), .04, .36 * np.sin(f)), (.22, .13, .20))
    p.elipse((0, .05, 0), (.4, .16, .4))
    return _m(m, 'fijo', .95, brillo='#b06aff')


def barril():
    r = rig_nuevo('fijo', [('raiz', None, (0, 0, 0)), ('cuerpo', 'raiz', (0, .2, 0))])
    m = Modelo('barril', rig=r, L=1.2)
    m.meta = {'rig': 'fijo', 'marcha': 1}
    p = m.parte(mat('madera', '#8a3a22', frec=.9), hueso='cuerpo', k=.004)
    p.elipse((0, .46, 0), (.40, .92, .40)).plano((0, .90, 0), (0, 1, 0), op='&').plano((0, .02, 0), (0, -1, 0), op='&').cil((0, .86, 0), (0, 1, 0), .30, None, op='-')
    for i in range(14):
        a = i * .4488
        p.plano((0, .5, 0), (np.cos(a), 0, np.sin(a)), op='p', modo=2, off=.003, rel=-.010)
    h = m.parte(mat('hierro'), hueso='cuerpo')
    for y, k in ((.12, .375), (.32, .398), (.62, .398), (.80, .372)):
        h.cil((0, y - .028, 0), (0, y + .028, 0), k + .012, None, .006)
    for s in (0, 90, 180, 270):
        Q = rot(y=s)
        f = m.parte(mat('oro', '#e8c050'), hueso='cuerpo')
        f.prisma(EMBLEMAS['llama'](.11), Q @ v3(0, .46, .395), .012, Q, curva=.4, bisel=.5)
    w = m.parte(mat('soga', '#c8b080'), hueso='cuerpo')
    w.tubo((0, .85, 0), (.05, 1.0, 0), (.14, 1.04, .05), .022, .016)
    m.parte(luz('#ffc04a', 1.), hueso='cuerpo').elipse((.15, 1.045, .055), .045)
    p2 = m.parte(mat('roca', '#2a2420', esc=.3), hueso='cuerpo')
    p2.elipse((0, .85, 0), (.29, .04, .29))
    return _m(m, 'fijo', 1.0)


def caravana():
    r = rig_nuevo('caravana', [('raiz', None, (0, 0, 0)), ('cuerpo', 'raiz', (0, .6, 0)), ('rueda_a_l', 'raiz', (.72, .42, .72)), ('rueda_b_l', 'raiz', (.72, .42, -.72))])
    m = Modelo('caravana', rig=r, L=3.0)
    m.meta = {'rig': 'caravana', 'marcha': 1}
    ma, hi, lo = mat('madera', '#7a5230', frec=.7), mat('hierro'), mat('tela', '#c8b48a', frec=.6, sombra='#6a5636')
    p = m.parte(ma, hueso='cuerpo', k=.006)
    p.caja((0, .74, 0), (.58, .06, 1.25), .01)
    for s in (-1, 1):
        p.caja((s * .56, .96, 0), (.035, .20, 1.25), .01)
        for i in range(5):
            p.caja((s * .60, .96, -1.05 + .525 * i), (.03, .25, .045), .008)
    p.caja((0, .96, -1.23), (.56, .20, .035), .01).caja((0, .90, 1.23), (.56, .12, .035), .01)
    p.caja((0, .50, .72), (.70, .045, .05), .01).caja((0, .50, -.72), (.70, .045, .05), .01).caps((0, .60, 1.2), (0, .50, 2.0), .045, .035)
    p.caja((0, 1.12, .98), (.50, .03, .16), .01)
    t = m.parte(lo, hueso='cuerpo', k=.02)
    t.cil((0, 1.16, -1.22), (0, 1.16, .80), .62, None, .02, cara=(0, 1, 0)).cil((0, 1.14, -1.4), (0, 1.14, 1.), .585, None, .01, cara=(0, 1, 0), op='-').plano((0, 1.10, 0), (0, -1, 0), op='&')
    for z in (-1.12, -.52, .10, .70):
        t.plano((0, 0, z), (0, 0, 1), op='p', modo=2, off=.035, rel=.018, mat=mat('tela', '#a8522e', frec=.6))
    c = m.parte(ma.de(color='#8a6238'), hueso='cuerpo', k=.004)
    c.caja((-.22, .96, -.7), (.24, .17, .24), .015).caja((.26, .92, -.2), (.22, .14, .20), .015, rot(y=14))
    s_ = m.parte(mat('lino', '#a8946a'), hueso='cuerpo', k=.03)
    for x, z in ((-.25, .1), (.12, .45), (-.2, .55)):
        s_.elipse((x, .92, z), (.19, .16, .15))
    w = m.parte(ma.de(color='#5a3a22'), sim=True, k=.004)
    h = m.parte(hi, sim=True)
    for n, z in (('a', .72), ('b', -.72)):
        o = v3(.74, .42, z)
        w.toro(o, .36, .040, (1, 0, 0), hueso=f'rueda_{n}_l')
        h.toro(o, .395, .014, (1, 0, 0), fy=2.4, hueso=f'rueda_{n}_l').cil(o - v3(.07, 0, 0), o + v3(.08, 0, 0), .075, None, .01, hueso=f'rueda_{n}_l')
        for i in range(8):
            f = i * .785
            w.caps(o, o + v3(0, np.sin(f), np.cos(f)) * .36, .022, .020, hueso=f'rueda_{n}_l')
    f = m.parte(hi, hueso='cuerpo')
    f.caps((.62, 1.2, 1.2), (.62, 1.5, 1.2), .018, .018).caps((.62, 1.5, 1.2), (.62, 1.5, 1.38), .014, .014)
    m.parte(luz('#ffcf7a', 1.), hueso='cuerpo').elipse((.62, 1.38, 1.38), (.055, .08, .055))
    return _m(m, 'caravana', 1.0)


def pira():
    r = rig_nuevo('fijo', [('raiz', None, (0, 0, 0)), ('cuerpo', 'raiz', (0, .2, 0))])
    m = Modelo('pira', rig=r, L=1.9)
    m.meta = {'rig': 'fijo', 'marcha': 1}
    p = m.parte(mat('sillar', '#5e5c60', frec=1.4), hueso='raiz', k=.01)
    p.cil((0, .0, 0), (0, .16, 0), .68, .62, .03).cil((0, .16, 0), (0, .55, 0), .42, .36, .03).cil((0, .55, 0), (0, .80, 0), .40, .62, .03).cil((0, .70, 0), (0, .95, 0), .44, .54, .02, op='-')
    for i in range(6):
        f = i * 1.047
        d = v3(np.sin(f), 0, np.cos(f))
        calavera(m, d * .47 + v3(0, .40, 0), .12, mat('hueso'), 'cuerpo', 'raiz', rot(y=np.degrees(f)), ojos_=luz('#6affb0', 1.))
        h = m.parte(mat('hierro'), hueso='raiz')
        h.tubo(d * .58 + v3(0, .74, 0), d * .76 + v3(0, .82, 0), d * .66 + v3(0, 1.06, 0), .035, .004)
    a = m.parte(mat('espectro', '#4affb0', emite=.85, cluz='#8affd0', frec=1.2), hueso='cuerpo', k=.06, s=.1)
    a.elipse((0, .82, 0), (.42, .12, .42))
    for i in range(9):
        f = i * .698
        l = .55 + .35 * ((i * 7) % 4) / 3
        b = v3(.24 * np.cos(f), .80, .24 * np.sin(f))
        a.tubo(b, b + v3(.10 * np.cos(f), l * .55, .10 * np.sin(f)), b * [.35, 1, .35] + v3(0, l, 0), .12, .006)
    a.tubo((0, .8, 0), (.05, 1.3, 0), (0, 1.75, 0), .17, .006)
    return _m(m, 'fijo', 1.0, brillo='#6affb0')


def huevo():
    r = rig_nuevo('fijo', [('raiz', None, (0, 0, 0)), ('cuerpo', 'raiz', (0, .2, 0))])
    m = Modelo('huevo', rig=r, L=1.1)
    m.meta = {'rig': 'fijo', 'marcha': 1}
    se = mat('venda', '#d8d2c4', frec=.8, sombra='#7a7468')
    h = m.parte(mat('limo', '#8a9458', emite=.10, cluz='#d8ff8a', rug=.3, frec=1, sombra='#3a4420'), hueso='cuerpo', k=.05)
    for x, z, s in ((0, 0, 1.), (.26, .16, .62), (-.24, .20, .55), (.05, -.30, .60)):
        h.elipse((x, .34 * s + .04, z), v3(.27, .36, .27) * s)
    d = m.parte(mat('quitina', '#2a2226'), hueso='cuerpo')
    d.elipse((0, .38, .20), (.09, .08, .08))
    for s in (-1, 1):
        for i in range(3):
            d.tubo((s * .05, .38, .22), (s * .15, .46 - .06 * i, .25), (s * .19, .30 - .07 * i, .20), .014, .004)
    t = m.parte(se, hueso='raiz', k=.02, s=.08)
    al = np.random.default_rng(3)
    for i in range(16):
        f = i * .3927 + .2 * al.random()
        R = .50 + .22 * al.random()
        t.tubo((.16 * np.cos(f), .40 + .25 * al.random(), .16 * np.sin(f)), (.34 * np.cos(f), .20, .34 * np.sin(f)), (R * np.cos(f), .01, R * np.sin(f)), .016, .022)
    t.elipse((0, .0, 0), (.50, .05, .50))
    return _m(m, 'fijo', .95)


MONSTRUOS = {
    'lobo': (lobo, ()), 'lobo_glacial': (lobo, ('#9ab4c8', '#e6f2fa', '#6ae4ff')), 'condenado': (condenado, ()), 'ahorcado': (ahorcado, ()), 'arana': (arana, ()), 'bruja': (bruja, ()), 'ent': (ent, ()), 'fatuo': (fatuo, ()),
    'saqueador': (saqueador, ()), 'ballestero': (ballestero, ()), 'trasgo': (trasgo, ()), 'golem_piedra': (golem_piedra, ()), 'murcielago': (murcielago, ()), 'capataz': (capataz, ()), 'escarabajo': (escarabajo, ()),
    'escorpion': (escorpion, ()), 'nomada': (nomada, ()), 'cultista': (cultista, ()), 'elemental_fuego': (elemental_fuego, ()), 'vibora': (vibora, ()), 'momia': (momia, ()), 'buitre': (buitre, ()),
    'hombre_lagarto': (hombre_lagarto, ()), 'sapo': (sapo, ()), 'chaman': (hombre_lagarto, ('#3f6a5a', '#c8b880', 'chaman', True)), 'totem': (totem, ()), 'sanguijuela': (sanguijuela, ()), 'cosa_pantano': (cosa_pantano, ()), 'mosquito': (mosquito, ()),
    'escarchado': (escarchado, ()), 'arpia': (arpia, ()), 'yeti': (yeti, ()), 'hechicera': (hechicera, ()), 'elemental_hielo': (elemental_fuego, (True,)), 'draugr': (draugr, ()),
    'esqueleto': (esqueleto_m, ()), 'esqueleto_arquero': (esqueleto_m, (True,)), 'nigromante': (nigromante_m, ()), 'espectro': (espectro, ()), 'gargola': (gargola, ()), 'carronero': (carronero, ()), 'abominacion': (abominacion, ()),
    'draconiano': (draconiano, (0,)), 'draconiano_lancero': (draconiano, (1,)), 'cria_dragon': (cria_dragon, ()), 'sacerdote_dragon': (draconiano, (2,)), 'salamandra': (salamandra, ()), 'golem_magma': (golem_piedra, (True,)), 'caballero_carmesi': (caballero_carmesi, ()),
    'acolito': (acolito, ()), 'sombra': (sombra, ()), 'angel_caido': (angel_caido, ()), 'centinela': (centinela, ()), 'hoja_vacio': (hoja_vacio, ()), 'ojo': (ojo, ()), 'heraldo': (heraldo_menor, ()),
    'urraca': (urraca, ()), 'mimico': (mimico, ()), 'cristal': (cristal, ()), 'barril': (barril, ()), 'caravana': (caravana, ()), 'pira': (pira, ()), 'huevo': (huevo, ()),
}
