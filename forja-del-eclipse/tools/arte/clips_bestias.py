"""Animaciones de criaturas: las de esqueleto conocido parten de clips; hidras, kraken, gusano… se mueven por programa."""
import numpy as np
from anima import Biblioteca, Clip, Esq, K, S, SAL
import os

MOD = f'{os.path.dirname(SAL)}'
M = lambda t0, t1, n: [(t0 + (t1 - t0) * i / n) for i in range(n + 1)]


def golpe(c, q, *a):
    """Curva de un golpe: 0 → atrás (en car) → adelante (en imp) → sostiene → 0."""
    n = c.n - 1
    k, i = c.car / n, c.imp / n
    f = min(1., i + .16)
    return K((0, 0), (k, q[0]), (i, q[1]), (f, q[1] * .82), (1, 0))


def fuente(nombre, **o):
    E = Esq.fuente(nombre)
    return E, Biblioteca(nombre, E, **o), E.clip, E.pose


# ───────────────────────── arañas y escarabajos ─────────────────────────
PATAS = [f'leg_{k}_3_{s}' for k in 'abcd' for s in 'lr']


def _arana(E, B, extra=lambda c, t: c):
    c, p = E.clip, E.pose
    idle = c('idle').bucle()
    I = idle.tramo(0, 2)
    f = extra
    B('idle', f(idle, 'idle'))
    w = c('walk').bucle()
    v = B.pisada(w, PATAS)
    B('corre', f(w, 'corre'), v)
    B('charge', f(w.copia().gira('hips', x=9).gira('head', x=-8), 'charge'), v)
    B('bite', f(c('bite', 0, 30).gira('head', x=K((0, 0), (.1, -14), (.24, 20), (.5, 4), (1, 0))).marca(3, 7), 'bite'))
    B('cast_a', f(c('attack', 0, 34).marca(8, 12), 'cast_a'))
    th = c('threat-display', 4, 86)
    B('cast_aoe', f(th.copia().v(1.6).marca(6, 12), 'cast_aoe'))
    B('shout', f(th.copia().v(1.4).gira('head', x=lambda u: -10 + 5 * np.sin(u * 60)).marca(6, 13), 'shout'))
    B('breath', f(th.copia().v(1.2).gira('hips', x=K((0, 0), (.15, -8), (.24, 6), (.8, 5), (1, 0))).marca(11, 16), 'breath'))
    B('channel', f(c('threat-display', 24, 58).bucle(), 'channel'))
    B('leap', f(c('jump', 0, 40).marca(6, 28), 'leap'))
    B('dano', f(idle.tramo(0, 17).mezcla(c('hit', 4, 20), .42).v(1.4).desde(I, 2, 4), 'dano'))
    B('muere', f(c('death').v(1.1), 'muere'))
    B('muere_b', f(c('death-2'), 'muere'))
    B('burrow', f(idle.tramo(0, 26).mueve(y=K((0, 0), (.3, .05), (1, -1.6))).marca(6, 14), 'burrow'))
    B.igual(aturdido='channel', enter='shout', vanish='burrow', dash_slash='leap')
    return B


def arana():
    E, B, _, _ = fuente('spider')
    return _arana(E, B)


def escorpion():
    E = Esq.modelo(f'{MOD}/bicho/escorpion.glb', 'escorpion').hereda(Esq.fuente('spider'))
    B = Biblioteca('escorpion', E)
    cola = [f'aguijon_{i}' for i in range(1, 6)]

    def extra(c, t):
        q = 1 if c.ciclo else 0
        c.cadena(cola[:3], x=S(2.2, max(1, q)), y=S(3, 1, .2))
        for s, g in (('l', 1), ('r', -1)):
            c.gira(f'pinza_1_{s}', y=S(4 * g, 1, .1), x=S(3, 1, .3)).gira(f'pinza_3_{s}', y=S(7, 2, .1, 6))
            if t == 'bite':  # pinzas que se cierran al frente
                c.gira(f'pinza_1_{s}', y=golpe(c, (26 * g, -38 * g))).gira(f'pinza_2_{s}', y=golpe(c, (10 * g, -22 * g)))
        if t in ('shout', 'cast_aoe', 'channel'):
            c.cadena(cola[:4], x=K((0, 0), (.2, -9), (.8, -9), (1, 0)) if not c.ciclo else -8)
        return c
    _arana(E, B, extra)
    st = E.clip('idle', 0, 34).marca(12, 16)
    st.cadena(cola[:4], x=golpe(st, (-16, 25))).gira('hips', x=golpe(st, (-7, 11))).mueve(z=golpe(st, (-.06, .16)))
    B('stab', extra(st, 'stab'))
    return B


# ───────────────────────── aves ─────────────────────────
def ave():
    E, B, c, p = fuente('bird')
    fl, gl = c('flap').bucle().posa(), c('glide').bucle().posa()
    V = lambda k=1., n=1: _rep(fl, n).v(k)
    cuello = ['spine_1', 'spine_2', 'spine_3']
    pico = lambda c, f: c.gira('mouth_lower', x=f).gira('mouth_upper', x=lambda u: -.6 * f(u) if callable(f) else -.6 * f)
    F = fl.tramo(0, 2)
    B('idle', V(.62).mueve(y=S(.05, 1, .3)).gira('hips', x=-14))
    B('corre', V(1.05).gira('hips', x=12), 5.)
    B('posado', c('idle').bucle())
    B('camina', c('walk').bucle(), .8)
    B('salta', c('hop').bucle(), 2.4)
    b = V(.8, 2).marca(9, 14)
    b.gira('hips', x=golpe(b, (-24, 26))).cadena(cuello, x=golpe(b, (-9, 13))).mueve(z=golpe(b, (-.12, .22)), y=golpe(b, (.1, -.12)))
    B('bite', pico(b, golpe(b, (26, 2))))
    d = _rep(gl, 2).gira('hips', x=28).cadena(cuello, x=-8)
    for s in 'LR':
        d.gira(f'UpperLeg_{s}', x=-34)
    d.ciclo = True
    B('charge', d, 8.)
    t = V(.8, 2).marca(10, 15)
    t.gira('hips', x=golpe(t, (18, -34)))
    for s in 'LR':
        t.gira(f'UpperLeg_{s}', x=golpe(t, (24, -46)))
    B('throw', t)
    q = V(.75, 2).marca(8, 13)
    q.gira('hips', x=golpe(q, (10, -20))).cadena(cuello, x=golpe(q, (9, -11))).gira('head', y=lambda u: 5 * np.sin(u * 90) * np.sin(np.pi * u))
    B('shout', pico(q, golpe(q, (0, 34))))
    a = c('take-off', 6, 40)
    a = a.altura(K((0, 1), (1, 0))(a.u)).une(V(.7), 4).marca(11, 16)
    B('cast_aoe', a.gira('hips', x=golpe(a, (-22, 12))))
    g = _rep(gl, 2).marca(8, 14)
    B('dash_slash', g.gira('hips', z=K((0, 0), (.25, -30), (.75, 360), (1, 360)), x=golpe(g, (-16, 20))))
    h = V(1., 3).marca(6, 9)
    pk = lambda u: 22 * np.maximum(0, np.sin(u * 6 * np.pi)) - 6
    B('flurry', pico(h.gira('hips', x=pk).cadena(cuello, x=lambda u: .5 * pk(u)), lambda u: 10 + 10 * np.sin(u * 12 * np.pi)))
    B('leap', c('take-off', 0, 24).une(c('land', 12, 50), 4).altura(.6).marca(6, 36))
    w = V(1.2, 2).marca(8, 12)
    B('vanish', w.gira('hips', y=K((0, 0), (.2, -40), (.8, 680), (1, 720))).mueve(y=golpe(w, (-.1, .5))))
    n = V(1.1).copia()
    B('dano', n.gira('hips', x=K((0, 0), (.3, -26), (1, 0)), z=K((0, 0), (.4, 12), (1, 0))))
    B('muere', c('death'))
    B('aturdido', V(.5).gira('hips', x=S(8), z=S(7, 1, .25)))
    B.igual(enter='shout', cast_a='throw', breath='shout')
    return B


def _rep(c, n):
    """Repite un ciclo n veces."""
    if n == 1:
        return c.copia()
    r = Clip(c.e, np.concatenate([c.R[:-1]] * n + [c.R[-1:]]), np.concatenate([c.P[:-1]] * n + [c.P[-1:]]), c.ciclo)
    return r


# ───────────────────────── dragones ─────────────────────────
def dragon():
    E, B, c, p = fuente('dragon')
    idle, w = c('idle').bucle(), c('walk').bucle()
    I = idle.tramo(0, 2)
    cuello = ['spine_1', 'spine_2', 'spine_3', 'spine_4']
    cola = [f'tail_{i}' for i in range(1, 7)]
    pies = ('front_toes_l', 'front_toes_r', 'back_toes_l', 'back_toes_r')
    boca = lambda c, f: c.gira('mouth_lower', x=f)
    B('idle', idle)
    v = B.pisada(w, pies)
    B('corre', w, v)
    B('charge', w.copia().cadena(cuello[1:], x=5), v)
    ff = c('fly-flap').bucle()
    ff.posa()  # la altura de vuelo la pone el cliente
    B('vuela', ff.copia(), 5.)
    B('vuela_idle', ff.copia().v(.8).gira('hips', x=-20).cadena(cuello, x=4))
    fg = c('fly-glide').bucle()
    B('planea', fg.posa(), 8.)
    a = c('attack', 0, 46).marca(8, 15)
    a.cadena(cuello, x=golpe(a, (-9, 7))).gira('hips', x=golpe(a, (-5, 6))).mueve(z=golpe(a, (-.10, .24)))
    B('bite', boca(a, golpe(a, (30, 0))))
    for i, (n, g) in enumerate((('dual_a', 1), ('dual_b', -1))):  # zarpazo
        s, o = ('r', 'l') if g > 0 else ('l', 'r')
        z = idle.copia().tramo(0, 40).marca(13, 18)
        z.gira('hips', x=golpe(z, (-13, 5)), y=golpe(z, (-9 * g, 12 * g))).gira(f'front_leg_collar_{s}', x=golpe(z, (-58, 6)), y=golpe(z, (-22 * g, 34 * g))).gira(f'front_leg_{s}', x=golpe(z, (-24, -8))).cadena(cuello, y=golpe(z, (-5 * g, 7 * g)), x=golpe(z, (-4, 3)))
        B(n, boca(z, golpe(z, (14, 8))))
    f = c('fire-breath').v(1.1)
    B('breath', boca(f, K((0, 0), (.16, 6), (.24, 26), (.8, 26), (.9, 0), (1, 0))).marca(14, 21))
    h = c('fire-breath', 30, 60).bucle()
    B('channel', boca(h, 26).cadena(cuello, y=S(3)))
    r = c('roar').v(1.7)
    B('shout', boca(r, K((0, 0), (.14, 0), (.24, 34), (.72, 30), (.85, 0), (1, 0))).marca(10, 19))
    g = _rep(idle, 1).tramo(0, 44).marca(12, 20)
    g.gira('hips', y=K((0, 0), (.27, -34), (.7, 340), (.8, 360), (1, 360))).cadena(cola, y=K((0, 0), (.27, 9), (.45, -13), (.7, -8), (1, 0))).cadena(cuello, y=K((0, 0), (.27, -7), (.5, 9), (1, 0)))
    B('spin', g)
    t = c('take-off').v(1.5)
    B('ascend', t.altura(.5).marca(16, 26))
    B('fly', B.c['vuela'].copia())
    l = c('land', 0, 108).v(1.6)
    B('aterriza', l.altura(.5))
    s = c('attack', 0, 46).marca(9, 16)
    s.gira('hips', x=golpe(s, (-26, 8))).cadena(cuello, x=golpe(s, (8, -4)))
    for q in 'lr':
        s.gira(f'front_leg_collar_{q}', x=golpe(s, (-30, 4)))
    B('slam', s)
    B('dano', c('hurt', 2, 34).v(1.3))
    B('muere', c('death', 0, 100).v(1.15))
    B('aturdido', idle.copia().cadena(cuello, x=7, z=S(5)).gira('head', x=10))
    # en vuelo (cría de dragón)
    u = _rep(ff, 1).v(.9).gira('hips', x=-14).marca(12, 18)
    B('breath@vuelo', boca(u.cadena(cuello, x=golpe(u, (-8, 6))), golpe(u, (6, 30))))
    B('charge@vuelo', fg.copia().gira('hips', x=22), 9.)
    B('dano@vuelo', _rep(ff, 1).v(1.6).gira('hips', x=K((0, 0), (.3, -20), (1, 0))))
    B.igual(enter='shout', leap='slam', cast_aoe='slam', **{'2h_slam': 'slam'})
    return B


# ───────────────────────── lobos ─────────────────────────
def lobo():
    E, B, c, p = fuente('fox')
    idle = c('idle').bucle()
    I = idle.tramo(0, 2)
    pies = ('front_leg_foot_l', 'front_leg_foot_r', 'back_leg_toe_l', 'back_leg_toe_r')
    cuello = ['spine_4', 'spine_5']
    B('idle', idle)
    r, t, w = c('run').bucle(), c('trot').bucle(), c('walk').bucle()
    B('corre', r, B.pisada(r, pies))
    B('trota', t, B.pisada(t, pies))
    B('camina', w, B.pisada(w, pies))
    b = c('bite', 1, 25).marca(4, 9)
    B('bite', b.gira('mouth', x=golpe(b, (30, 0))).mueve(z=golpe(b, (-.05, .14))))
    j = c('jump', 6, 52).v(1.5).marca(4, 22)
    B('charge', j.gira('mouth', x=K((0, 0), (.2, 26), (.6, 26), (.75, 0), (1, 0))))
    f = _rep(c('bite', 2, 14).cierra(3), 3).v(1.5).marca(3, 6)
    f.ciclo = False
    B('flurry', f.gira('hips', y=lambda u: 9 * np.sin(u * 6 * np.pi)))
    h = c('howl', 4, 74).v(1.6).marca(8, 15)
    B('shout', h.gira('mouth', x=K((0, 0), (.25, 0), (.36, 24), (.75, 22), (.9, 0), (1, 0))))
    v = c('sneak', 0, 26).marca(8, 14)
    B('vanish', v)
    d = idle.tramo(0, 15)
    B('dano', d.gira('hips', y=K((0, 0), (.3, 13), (1, 0))).cadena(cuello, y=K((0, 0), (.3, -18), (1, 0)), x=K((0, 0), (.3, 12), (1, 0))).mueve(z=K((0, 0), (.3, -.07), (1, 0))))
    B('muere', c('death'))
    B('aturdido', c('shake-off', 30, 78).bucle())
    B('sienta', c('sit').bucle())
    B.igual(enter='shout', leap='charge', dash_slash='charge')
    return B


# ───────────────────────── Behemot ─────────────────────────
def behemot():
    E, B, c, p = fuente('horse')
    idle = c('idle').bucle()
    pies = ('front_leg_foot_l', 'front_leg_foot_r', 'back_leg_toe_l', 'back_leg_toe_r')
    cuello = ['spine_5', 'spine_6']
    B('idle', idle)
    w, r = c('walk').bucle(), c('run').bucle()
    B('corre', w, B.pisada(w, pies))
    B('charge', r.cadena(cuello, x=14), B.pisada(r, pies))
    a = c('headbut').marca(4, 10)
    a.cadena(cuello, x=golpe(a, (-12, 9)), y=golpe(a, (-14, 16))).mueve(z=golpe(a, (-.08, .2)))
    B('2h_a', a)
    rr = c('rear', 4, 74).v(1.25)
    B('2h_slam', rr.copia().gira('hips', x=K((0, 0), (.4, -6), (.72, 6), (1, 0))).marca(34, 44))
    B('slam', c('rear', 8, 74).v(1.7).marca(24, 32))
    B('shout', c('rear', 4, 74).v(1.1).marca(12, 20).gira('mouth', x=K((0, 0), (.2, 0), (.34, 26), (.6, 24), (.8, 0), (1, 0))))
    B('ascend', c('rear', 0, 87).marca(14, 26))
    h = idle.tramo(0, 40).cadena(cuello, x=10)
    B('channel', h.cierra(6).gira('spine_2', y=lambda u: .8 * np.sin(u * 16 * np.pi)))
    B('kick', c('kick').marca(14, 20))
    B('dano', c('headbut').espejo().v(1.6))
    B('muere', c('death'))
    B.igual(enter='shout', aturdido='channel', leap='slam', bite='2h_a')
    return B


# ───────────────────────── Kragh (kaiju) ─────────────────────────
def kaiju():
    E, B, c, p = fuente('kaiju')
    idle = c('idle').bucle()
    tr = ['spine_2', 'spine_3', 'spine_4', 'spine_5']
    B('idle', idle)
    w = c('walk').bucle()
    B('corre', w, B.pisada(w, ('back_leg_toe_1_l', 'back_leg_toe_1_r')))
    B('2h_a', c('attack').marca(10, 16))
    b = idle.tramo(0, 38).marca(12, 17)
    b.gira('hips', x=golpe(b, (-9, 12))).cadena(tr, x=golpe(b, (-8, 10))).gira('mouth', x=golpe(b, (32, 0))).mueve(z=golpe(b, (-.08, .2)))
    B('bite', b)
    r = c('roar', 16, 164).v(1.9)
    B('shout', r.gira('mouth', x=K((0, 0), (.3, 0), (.42, 26), (.8, 24), (.95, 0), (1, 0))).marca(22, 34))
    q = c('roar', 40, 150).v(1.5)
    B('breath', q.gira('mouth', x=K((0, 0), (.2, 8), (.36, 28), (.8, 26), (.95, 0), (1, 0))).marca(14, 26))
    h = c('roar', 88, 124).bucle()
    B('channel', h.gira('mouth', x=22))
    B('spin', c('tail-attack', 6, 60).marca(13, 24))
    s = c('roar', 28, 104).v(2.6).marca(8, 17)
    for l in 'lr':
        s.gira(f'front_leg_shoulder_{l}', x=golpe(s, (-55, 24)))
    B('slam', s.gira('hips', x=golpe(s, (-14, 12))))
    u = c('roar', 40, 100).v(1.7)
    B('burrow', u.mueve(y=K((0, 0), (.4, 0), (1, -1.9))).marca(12, 24))
    B('dano', c('hit').v(1.3))
    B('muere', c('death', 20, 136).v(1.5))
    B.igual(enter='shout', aturdido='channel', leap='slam', charge='corre')
    return B


# ───────────────────────── serpientes ─────────────────────────
def serpiente():
    E, B, c, p = fuente('snake')
    idle = c('idle').bucle()
    I = idle.tramo(0, 2)
    cu = ['neck', 'tail01', 'tail02']
    B('idle', idle)
    s = c('sidewinding').v(1.6).bucle()
    B('repta', s, 2.2)
    d = c('dance').bucle()
    d2 = d.copia().v(1.7)
    B('corre', d2.onda([f'tail{i:02d}' for i in range(4, 20)], 'y', 15, 1, .13), 3.)
    b = c('bite', 4, 36).marca(8, 14)
    B('bite', b.gira('mouth', x=golpe(b, (38, 4))))
    v = c('bite', 4, 36).marca(9, 14)
    B('cast_a', v.gira('mouth', x=golpe(v, (12, 36))))
    q = c('dance', 0, 59).marca(13, 20)
    B('breath', q.gira('head', x=golpe(q, (-20, 16))).gira('mouth', x=K((0, 0), (.22, 8), (.34, 34), (.8, 32), (1, 0))))
    r = c('hit', 0, 30).une(c('idle', 0, 16), 4).marca(8, 15)
    B('shout', r.gira('mouth', x=golpe(r, (4, 38))).gira('head', y=lambda u: 4 * np.sin(u * 70) * np.sin(np.pi * u)))
    B('ascend', c('dance', 0, 59).mueve(y=K((0, 0), (.3, .35), (.7, .35), (1, 0))).marca(14, 22))
    f = B.c['corre'].copia().gira('head', x=16).gira('mouth', x=22)
    B('charge', f, 6.)
    t = c('dance', 0, 50).marca(12, 20)
    raiz = E.i['head']
    B('spin', t.gira('head', y=K((0, 0), (.24, -30), (.72, 340), (.8, 360), (1, 360))))
    B('dano', c('hit', 4, 28).v(1.5))
    B('muere', c('death'))
    B('aturdido', c('dance').bucle().v(.7))
    B.igual(enter='shout', leap='charge', cast_aoe='shout', channel='idle')
    return B


# ───────────────────────── criaturas de esqueleto propio ─────────────────────────
def propio(lib, modelo, huesos=None):
    E = Esq.modelo(f'{MOD}/{modelo}.glb', lib)
    B = Biblioteca(lib, E, [h for h in E.h if h != 'raiz'])
    return E, B, lambda d, ciclo=False, car=None, imp=None: E.nuevo(d, ciclo).marca(car, imp)


def muere_abajo(c, h='cuerpo'):
    return c.gira(h, x=K((0, 0), (.2, -14), (.6, 34), (1, 40)), z=K((0, 0), (.5, 24), (1, 38)))


def fijo():
    """Objetos animados: cristal, tótem, huevo, barril, pira."""
    E, B, n = propio('fijo', 'bicho/totem')
    h = E.h[1] if len(E.h) > 1 else E.h[0]
    e = 'raiz'
    B('idle', n(2.4, True).gira(e, z=S(.8)).mueve(y=S(.015, base=.015)))
    a = n(1.2, car=9, imp=15)
    B('buff', a.gira(e, y=golpe(a, (-12, 14)), x=golpe(a, (-4, 5))).mueve(y=golpe(a, (-.04, .12))))
    B('dano', n(.35).gira(e, z=K((0, 0), (.25, 7), (.6, -4), (1, 0))))
    B('muere', n(.6).gira(e, x=K((0, 0), (1, 70))).mueve(y=K((0, 0), (1, -.2))))
    B.igual(corre='idle', cast_a='buff', shout='buff', enter='buff', channel='idle')
    return B


def fatuo():
    E, B, n = propio('fatuo', 'bicho/fatuo')

    def base(c, k=1.):
        c.onda(['cola_1', 'cola_2'], 'z', 12 * k, 1, .2).onda(['cola_1', 'cola_2'], 'x', 9 * k, 1, .2, .3)
        for s, g in (('l', 1), ('r', -1)):
            c.gira(f'mano_{s}', z=S(9 * g, 1, .2))
        return c.mueve(y=S(.07 * k, 1, .1))
    B('idle', base(n(1.8, True)))
    B('corre', base(n(.9, True), 1.6).gira('cuerpo', x=22), 3.)
    a = n(1., car=9, imp=14)
    B('cast_a', base(a, .5).gira('cuerpo', x=golpe(a, (-24, 26))).gira('mano_l', x=golpe(a, (-60, 50))).gira('mano_r', x=golpe(a, (-60, 50))))
    b = n(1.3, car=16, imp=27)
    B('buff', base(b, .4).gira('cuerpo', y=lambda u: 900 * u * u).mueve(y=K((0, 0), (.5, -.12), (.7, .25), (1, .1))))
    B('dano', base(n(.35), .3).gira('cuerpo', x=K((0, 0), (.3, -26), (1, 0))))
    B('muere', base(n(.7), .5).gira('cuerpo', y=K((0, 0), (1, 540))).mueve(y=K((0, 0), (.3, .15), (1, -.8))))
    B.igual(aturdido='idle', shout='buff', enter='buff', channel='buff')
    return B


def sapo():
    E, B, n = propio('sapo', 'bicho/sapo')
    pat = lambda c, a, b, d: [c.gira(f'pata_1_{s}', x=a).gira(f'pata_2_{s}', x=b).gira(f'pata_3_{s}', x=d) for s in 'lr'] and c
    bra = lambda c, a, b: [c.gira(f'brazo_1_{s}', x=a).gira(f'brazo_2_{s}', x=b) for s in 'lr'] and c

    def gar(c, f=2):
        return c.gira('garganta', x=S(7, f, 0, 5)).gira('cuerpo', x=S(-1.4, 1))

    def salto(d, alto, car=None, imp=None, ciclo=False, a=.18, z=.8):
        c = n(d, ciclo, car, imp)
        m = (a + z) / 2
        c.mueve(y=K((0, 0), (a * .7, -.13), (m, alto), (z, -.10), (1, 0)))
        c.gira('cuerpo', x=K((0, 0), (a * .7, 6), (a + .1, -26), (m, -4), (z - .05, 16), (z, 8), (1, 0)))
        pat(c, K((0, 0), (a * .7, -8), (a + .12, 58), (z - .12, 6), (z, -8), (1, 0)), K((0, 0), (a + .12, -64), (z - .1, -8), (1, 0)), K((0, 0), (a + .12, 62), (z - .1, 4), (1, 0)))
        bra(c, K((0, 0), (a, 16), (m, -46), (z - .05, -30), (z, 6), (1, 0)), K((0, 0), (m, 26), (z, 0), (1, 0)))
        return c
    B('idle', gar(n(2.4, True)))
    B('corre', salto(.72, .32, ciclo=True), 2.8)
    b = n(1.15, car=11, imp=15)
    B('bite', gar(b, 1).gira('cuerpo', x=golpe(b, (-9, 9))).gira('cabeza', x=golpe(b, (-26, 12))).gira('mandibula', x=golpe(b, (44, 6))).mueve(z=golpe(b, (-.07, .24)), y=golpe(b, (-.05, .04))))
    B('leap', salto(1.5, 1.7, 8, 32, z=.71))
    v = n(1.7, car=12, imp=18)
    B('breath', v.gira('cabeza', x=golpe(v, (-24, 4)), y=K((0, 0), (.35, 0), (.5, 16), (.7, -16), (1, 0))).gira('mandibula', x=K((0, 0), (.23, 6), (.35, 40), (.85, 38), (1, 0))).gira('garganta', x=golpe(v, (34, -8))).gira('cuerpo', x=golpe(v, (-9, 5))))
    s = n(1.4, car=9, imp=14)
    B('shout', s.gira('garganta', x=golpe(s, (30, 38))).gira('cabeza', x=golpe(s, (12, -26))).gira('mandibula', x=golpe(s, (0, 26))).gira('cuerpo', x=golpe(s, (5, -10)), y=lambda u: 1.4 * np.sin(u * 90) * np.sin(np.pi * u)))
    B('channel', n(1.2, True).gira('mandibula', x=36).gira('garganta', x=S(8, 2, 0, 16)).gira('cabeza', x=-10, y=S(6)))
    m = n(1.4, car=13, imp=19)
    B('slam', bra(m, golpe(m, (-60, 10)), golpe(m, (-14, 4))).gira('cuerpo', x=golpe(m, (-28, 9))).mueve(y=golpe(m, (.16, -.10))))
    B('dano', n(.4).gira('cuerpo', x=K((0, 0), (.3, -9), (1, 0)), z=K((0, 0), (.3, 7), (1, 0))).gira('garganta', x=K((0, 0), (.3, 24), (1, 0))))
    d = n(1.1)
    d.gira('raiz', z=K((0, 0), (.2, -10), (.7, 172), (1, 180))).mueve(y=K((0, 0), (.35, .7), (.75, .92), (1, .88)))
    B('muere', pat(bra(d, K((0, 0), (1, -30)), 0), K((0, 0), (1, 24)), K((0, 0), (1, -30)), K((0, 0), (1, 20))))
    B.igual(aturdido='channel', enter='shout', throw='breath', cast_a='breath', charge='corre')
    return B


def mosquito():
    E, B, n = propio('mosquito', 'bicho/mosquito')

    def ala(c, hz=15):
        f = max(1, round(hz * (c.n - 1) / 30))
        for s, g in (('l', 1), ('r', -1)):
            c.gira(f'ala_1_{s}', z=S(34 * g, f, 0, 12 * g)).gira(f'patas_{s}', x=S(5, 1, .2, 8))
        return c.onda(['abdomen_1', 'abdomen_2'], 'x', 6, 1, .2)
    B('idle', ala(n(1.2, True)).mueve(y=S(.09), x=S(.05, 1, .25)))
    B('corre', ala(n(.8, True)).gira('cuerpo', x=20).mueve(y=S(.05)), 5.)
    a = n(.8, car=8, imp=12)
    B('stab', ala(a).gira('cuerpo', x=golpe(a, (-30, 38))).gira('cabeza', x=golpe(a, (14, -12))).mueve(z=golpe(a, (-.15, .36)), y=golpe(a, (.12, -.1))))
    B('dano', ala(n(.3)).gira('cuerpo', z=K((0, 0), (.3, 30), (1, 0))))
    B('muere', n(.7).gira('cuerpo', z=K((0, 0), (1, 165)), x=K((0, 0), (1, 40))).mueve(y=K((0, 0), (.25, .05), (.8, -.85), (1, -.82))))
    B.igual(aturdido='idle', bite='stab', enter='idle')
    return B


def ojo():
    E, B, n = propio('ojo', 'bicho/ojo')

    def tent(c, amp=9, f=1, abre=None):
        for i in range(6):
            a = np.pi / 6 + i * np.pi / 3
            ca, sa = np.cos(a), np.sin(a)
            for k in range(3):
                q = S(amp * (1 + .5 * k), f, i / 6 - k * .16)
                e = abre if abre is not None else (lambda u: 0 * u)
                c.gira(f'tent_{i}_{k}', x=lambda u, q=q, sa=sa, e=e: (q(u) - e(u)) * sa, z=lambda u, q=q, ca=ca, e=e: (q(u) + e(u)) * ca)
        return c
    parp = lambda c, f: c.gira('parpado', x=f)
    B('idle', tent(parp(n(3., True), K((0, 0), (.46, 0), (.5, 60), (.54, 0), (1, 0)))).mueve(y=S(.08)).gira('iris', y=K((0, 0), (.15, 14), (.4, 14), (.55, -12), (.85, -12), (1, 0)), x=S(5)))
    B('corre', tent(n(1.4, True), 12).gira('cuerpo', x=14).mueve(y=S(.06)), 3.)
    B('channel', tent(n(1., True), 6, 2, lambda u: 0 * u + 24).gira('cuerpo', y=lambda u: .9 * np.sin(u * 14 * np.pi)))
    a = n(1.2, car=9, imp=15)
    B('cast_aoe', tent(parp(a, golpe(a, (62, -6))), 6, 1, golpe(a, (-16, 42))).mueve(y=golpe(a, (-.16, .14))))
    b = n(1.3, car=11, imp=17)
    B('buff', tent(b, 5, 1, golpe(b, (-18, 34))).gira('cuerpo', y=K((0, 0), (.3, -30), (.8, 360), (1, 360))))
    B('dano', tent(parp(n(.4), K((0, 0), (.3, 64), (.7, 60), (1, 0))), 4).gira('cuerpo', x=K((0, 0), (.3, -18), (1, 0))))
    B('muere', tent(parp(n(1.1), K((0, 0), (.4, 70), (1, 70))), 8, 1, K((0, 0), (1, -20))).gira('cuerpo', z=K((0, 0), (1, 80))).mueve(y=K((0, 0), (.2, .1), (.85, -.86), (1, -.84))))
    B.igual(aturdido='idle', cast_a='cast_aoe', shout='buff', enter='buff', vanish='buff')
    return B


def mimico():
    E, B, n = propio('mimico', 'bicho/mimico')
    leng = lambda c, a=8, f=1: c.onda(['lengua_1', 'lengua_2'], 'y', a, f, .2).onda(['lengua_1', 'lengua_2'], 'x', a * .6, f, .2, .25)

    def bra(c, f1, f2):
        for s, g in (('l', 1), ('r', -1)):
            c.gira(f'brazo_1_{s}', **{k: (lambda u, v=v, k=k: v(u) * (g if k != 'x' else 1)) for k, v in f1.items()}).gira(f'brazo_2_{s}', **{k: (lambda u, v=v, k=k: v(u) * (g if k != 'x' else 1)) for k, v in f2.items()})
        return c
    B('idle', bra(leng(n(1.8, True)).gira('tapa', x=S(6, 1, 0, -14)), {'z': S(5)}, {'x': S(7, 1, .2)}))
    c = n(.6, True)
    c.mueve(y=lambda u: .20 * np.abs(np.sin(2 * np.pi * u)))
    B('corre', bra(leng(c, 12).gira('cuerpo', x=S(9, 1, .1), z=S(6)).gira('tapa', x=S(16, 2, 0, -18)), {'x': S(42)}, {'x': S(20, 1, .2)}), 3.6)
    a = n(1., car=9, imp=13)
    B('bite', leng(a, 4).gira('tapa', x=golpe(a, (-52, 6))).gira('cuerpo', x=golpe(a, (-18, 24))).mueve(z=golpe(a, (-.1, .3)), y=golpe(a, (.1, .06))))
    t = n(1.2, car=11, imp=16)
    B('throw', leng(t, 4).gira('tapa', x=golpe(t, (-18, -46))).gira('cuerpo', x=golpe(t, (-14, 14))).gira('lengua_1', x=golpe(t, (-30, 24))).gira('lengua_2', x=golpe(t, (-30, 10))))
    v = n(1.7, car=12, imp=18)
    B('breath', leng(v, 14, 3).gira('tapa', x=K((0, 0), (.23, 4), (.35, -50), (.85, -46), (1, 0))).gira('cuerpo', y=K((0, 0), (.35, 0), (.5, 16), (.72, -16), (1, 0)), x=golpe(v, (-10, 8))))
    B('dano', leng(n(.4)).gira('tapa', x=K((0, 0), (.3, -34), (1, 0))).gira('cuerpo', z=K((0, 0), (.3, 12), (1, 0))))
    B('muere', leng(n(1.)).gira('cuerpo', x=K((0, 0), (.4, -70), (.7, -92), (1, -90))).gira('tapa', x=K((0, 0), (.5, -60), (1, -74))).mueve(y=K((0, 0), (.4, .3), (.7, .1), (1, .12))))
    B('dormido', n(1., True).gira('tapa', x=6))
    B.igual(aturdido='idle', enter='bite', leap='bite', shout='breath')
    return B


def caravana():
    E, B, n = propio('caravana', 'bicho/caravana')
    B('idle', n(2., True).gira('cuerpo', z=S(.4)))
    c = n(1.6, True)
    for h in ('rueda_a_l', 'rueda_a_r', 'rueda_b_l', 'rueda_b_r'):
        c.gira(h, x=lambda u: 360 * u)
    B('corre', c.gira('cuerpo', z=S(1.6, 2), x=S(1., 3)).mueve(y=S(.012, 4)), 1.65)
    B('dano', n(.3).gira('cuerpo', z=K((0, 0), (.3, 3), (1, 0))))
    B('muere', n(.9).gira('cuerpo', z=K((0, 0), (.6, 26), (1, 24)), x=K((0, 0), (1, 6))).mueve(y=K((0, 0), (1, -.2))))
    return B


def torreta():
    E, B, n = propio('torreta', 'bicho/torreta')
    B('idle', n(2.4, True).gira('torre', y=S(12)).gira('canon', x=S(3, 1, .2)))
    a = n(.7, car=4, imp=7)
    B('cast_a', a.gira('canon', x=K((0, 0), (.33, 0), (.42, -16), (1, 0))).mueve(z=K((0, 0), (.33, 0), (.42, -.07), (1, 0))))
    B('dano', n(.3).gira('torre', z=K((0, 0), (.3, 8), (1, 0))))
    B('muere', n(.7).gira('torre', x=K((0, 0), (1, 48)), z=K((0, 0), (1, 22))).mueve(y=K((0, 0), (1, -.18))))
    B.igual(corre='idle', bow_a='cast_a', throw='cast_a', point='cast_a', enter='idle', buff='cast_a', aturdido='idle')
    return B


def leviatan():
    E, B, n = propio('leviatan', 'jefe/leviatan')
    cu, co = [f'cuello_{i}' for i in range(1, 6)], [f'cola_{i}' for i in range(2, 6)]
    se = ['senuelo_1', 'senuelo_2', 'senuelo_3']

    def base(c, k=1.):
        c.onda(cu, 'x', 3.2 * k, 1, .1).onda(cu, 'z', 3 * k, 1, .13, .25).onda(co, 'y', 3 * k, 1, .16).onda(se, 'z', 7 * k, 1, .15).onda(se, 'x', 6 * k, 1, .15, .4)
        for s, g in (('l', 1), ('r', -1)):
            c.gira(f'aleta_{s}', z=S(9 * g * k, 1, .1), y=S(6 * g * k, 1, .35))
        return c
    boca = lambda c, f: c.gira('mandibula', x=f)
    B('idle', base(n(3.4, True)))
    B('corre', base(n(1.8, True), 1.5).cadena(cu[:2], x=6).onda(['cola_1'] + co, 'y', 9, 1, .15), 2.)
    a = n(1.5, car=16, imp=22)
    B('bite', boca(base(a, .5).cadena(cu[:3], x=golpe(a, (-13, 24))).cadena(cu[3:], x=golpe(a, (12, -14))).gira('cabeza', x=golpe(a, (-14, -10))), golpe(a, (40, 2))))
    v = n(2.4, car=17, imp=24)
    B('breath', boca(base(v, .4).cadena(cu, x=golpe(v, (-6, 7)), y=K((0, 0), (.33, 0), (.5, 9), (.75, -9), (1, 0))).gira('cabeza', x=golpe(v, (-16, 10))), K((0, 0), (.24, 8), (.33, 40), (.86, 38), (1, 0))))
    B('channel', boca(base(n(1.6, True), 1.2), 34).cadena(cu, x=3))
    s = n(1.6, car=19, imp=26)
    B('slam', base(s, .4).cadena(cu, x=golpe(s, (-11, 21))).gira('cabeza', x=golpe(s, (-8, -26))))
    g = n(1.6, car=12, imp=21)
    B('spin', base(g, .5).gira('raiz', y=K((0, 0), (.25, -40), (.68, 330), (.8, 360), (1, 360))).cadena(cu, x=golpe(g, (4, 9))).cadena(['cola_1'] + co, y=golpe(g, (9, -14))))
    w = n(2.2, car=13, imp=24)
    B('ascend', boca(base(w, .7).cadena(cu, x=golpe(w, (7, -7))).mueve(y=K((0, 0), (.2, -.25), (.38, .55), (.72, .5), (1, 0))), golpe(w, (0, 30))))
    b = n(1.4, car=10, imp=20)
    B('burrow', base(b, .5).cadena(cu, x=K((0, 0), (.3, -7), (.7, 20), (1, 24))).mueve(y=K((0, 0), (.3, .1), (1, -2.9))))
    B('emerge', boca(base(n(1.2), .5).mueve(y=K((0, -2.9), (.45, .3), (.7, -.08), (1, 0))).cadena(cu, x=K((0, 18), (.45, -9), (1, 0))), K((0, 0), (.4, 38), (1, 0))))
    h = n(1.8, car=11, imp=18)
    B('shout', boca(base(h, .5).cadena(cu, x=golpe(h, (8, -9))).gira('cabeza', x=golpe(h, (10, -20)), y=lambda u: 3 * np.sin(u * 80) * np.sin(np.pi * u)), golpe(h, (0, 40))))
    B('dano', base(n(.45), .3).cadena(cu, x=K((0, 0), (.3, -8), (1, 0)), z=K((0, 0), (.3, 5), (1, 0))))
    B('muere', boca(base(n(2.2), .5).cadena(cu, x=K((0, 0), (.25, -9), (.7, 21), (1, 23)), z=K((0, 0), (.7, 9), (1, 11))).gira('cabeza', x=K((0, 0), (.7, -26), (1, -24))), K((0, 0), (.2, 36), (.8, 10), (1, 14))))
    B.igual(enter='shout', aturdido='channel', throw='breath', cast_a='breath', cast_aoe='slam')
    return B


def hidra(cab):
    def f():
        lib = f'hidra{cab}'
        E, B, n = propio(lib, 'jefe/ulgoth' if cab == 5 else 'jefe/hidra7')
        cu = lambda i: [f'cuello_{i}_{k}' for k in range(1, 5)]
        co = [f'cola_{i}' for i in range(1, 6)]
        med = (cab - 1) / 2

        def base(c, k=1.):
            for i in range(cab):
                fa = i * .37
                c.onda(cu(i), 'x', 3.4 * k, 1, .12, fa).onda(cu(i), 'z', 3. * k, 1, .14, fa + .3).gira(f'cabeza_{i}', y=S(6 * k, 1, fa + .1), x=S(4 * k, 1, fa + .5))
            return c.onda(co, 'y', 5 * k, 1, .15).gira('cuerpo', x=S(.8 * k)).mueve(y=S(.012 * k))

        def paso(c, a=17):
            for q, s, fa in (('a', 'l', 0), ('a', 'r', .5), ('b', 'l', .5), ('b', 'r', 0)):
                c.gira(f'pata_{q}_1_{s}', x=S(a, 1, fa)).gira(f'pata_{q}_2_{s}', x=lambda u, fa=fa: -a * 1.2 * np.maximum(0, np.cos(2 * np.pi * (u + fa)))).gira(f'pata_{q}_3_{s}', x=lambda u, fa=fa: a * .8 * np.maximum(0, np.cos(2 * np.pi * (u + fa))))
            return c

        def ataca(c, atras, delante, boca=(38, 0), cual=None, desfase=0):
            m = c.n - 1
            for i in (range(cab) if cual is None else cual):
                d = desfase * abs(i - med) / m
                t = lambda u, d=d: np.clip(u - d, 0, 1)
                g1, g2, g3 = golpe(c, (atras, delante)), golpe(c, (-atras * .7, -delante * .55)), golpe(c, boca)
                c.cadena(cu(i)[:2], x=lambda u, t=t, g=g1: g(t(u))).cadena(cu(i)[2:], x=lambda u, t=t, g=g2: g(t(u))).gira(f'cabeza_{i}', x=lambda u, t=t, g=g2: .6 * g(t(u))).gira(f'mandibula_{i}', x=lambda u, t=t, g=g3: g(t(u)))
            return c
        B('idle', base(n(3.6, True)))
        B('corre', paso(base(n(1.7, True), 1.3)).gira('cuerpo', z=S(2)), 1.7)
        a = n(1.5, car=15, imp=21)
        B('bite', ataca(base(a, .5), -15, 25, desfase=5).gira('pecho', x=golpe(a, (-6, 9))))
        v = n(2.5, car=17, imp=24)
        for i in range(cab):
            v.gira(f'mandibula_{i}', x=K((0, 0), (.23, 6), (.32, 38), (.86, 36), (1, 0))).cadena(cu(i), y=K((0, 0), (.32, 0), (.5, 6), (.75, -6), (1, 0)))
        B('breath', ataca(base(v, .4), -8, 9, (0, 0)))
        c = base(n(1.5, True), 1.2)
        for i in range(cab):
            c.gira(f'mandibula_{i}', x=34).cadena(cu(i)[:2], x=4)
        B('channel', c)
        s = n(1.7, car=17, imp=24)
        s.gira('cuerpo', x=golpe(s, (-15, 6))).mueve(y=golpe(s, (.16, -.10)))
        for l in 'lr':
            s.gira(f'pata_a_1_{l}', x=golpe(s, (-46, 6))).gira(f'pata_a_2_{l}', x=golpe(s, (20, 0)))
        B('slam', ataca(base(s, .5), -8, 10, (20, 24)))
        g = n(1.7, car=12, imp=21)
        B('spin', ataca(base(g, .6), 4, 9, (0, 26)).gira('raiz', y=K((0, 0), (.24, -36), (.68, 335), (.8, 360), (1, 360))).cadena(co, y=golpe(g, (9, -15))))
        h = n(2., car=12, imp=19)
        B('shout', ataca(base(h, .5), 9, -9, (0, 40), desfase=4).gira('pecho', x=golpe(h, (5, -10))))
        w = n(2.2, car=13, imp=24)
        B('ascend', ataca(base(w, .6), 8, -8, (0, 34)).gira('cuerpo', x=golpe(w, (4, -18))).mueve(y=golpe(w, (-.1, .28))))
        B('dano', base(n(.45), .4).gira('pecho', x=K((0, 0), (.3, -8), (1, 0)), z=K((0, 0), (.3, 5), (1, 0))))
        d = base(n(2.4), .5)
        for i in range(cab):
            z = .08 * abs(i - med)
            d.cadena(cu(i), x=K((0, 0), (.16 + z, -9), (.6 + z, 23), (1, 24)), z=K((0, 0), (.6, (i - med) * -5), (1, (i - med) * -6))).gira(f'mandibula_{i}', x=K((0, 0), (.2 + z, 36), (1, 16)))
        for q in 'ab':
            for l, k in (('l', 1), ('r', -1)):
                d.gira(f'pata_{q}_1_{l}', z=K((0, 0), (.4, 0), (1, 24 * k)))
        B('muere', d.mueve(y=K((0, 0), (.4, 0), (.75, -.5), (1, -.46))))
        B.igual(enter='shout', aturdido='channel', throw='breath', cast_a='breath', cast_aoe='slam', leap='slam')
        return B
    return f


def gusano():
    E, B, n = propio('gusano', 'jefe/kharzul')
    sg = [f'seg_{i}' for i in range(1, 7)]
    ang = [(-1, 1), (1, 1), (1, -1), (-1, -1)]

    def pet(c, f):
        """Abre (+) o cierra (−) los pétalos de la boca."""
        for i, (sx, sy) in enumerate(ang):
            for k, w in ((1, 1.), (2, .7)):
                c.gira(f'petalo_{i}_{k}', x=(lambda u, w=w, sy=sy: -sy * w * f(u)), y=(lambda u, w=w, sx=sx: sx * w * f(u)))
        return c

    def base(c, k=1.):
        return pet(c.onda(sg, 'x', 2.6 * k, 1, .1).onda(sg, 'z', 2.6 * k, 1, .13, .25), S(5 * k, 2))
    B('idle', base(n(3.4, True)))
    B('corre', base(n(1.6, True), 1.6).onda(sg, 'y', 4, 1, .12), 1.5)
    a = n(1.6, car=17, imp=23)
    B('bite', pet(base(a, .4).cadena(sg[:3], x=golpe(a, (-11, 23))).cadena(sg[3:], x=golpe(a, (6, -7))), golpe(a, (34, -22))))
    v = n(2.5, car=17, imp=24)
    B('breath', pet(base(v, .4).cadena(sg, x=golpe(v, (-6, 5)), y=K((0, 0), (.32, 0), (.5, 7), (.75, -7), (1, 0))), K((0, 0), (.23, -12), (.32, 38), (.86, 36), (1, 0))))
    B('channel', pet(base(n(1.4, True), 1.2), lambda u: 34 + 5 * np.sin(4 * np.pi * u)))
    h = n(1.9, car=12, imp=19)
    B('shout', pet(base(h, .5).cadena(sg, x=golpe(h, (7, -7))).gira('seg_5', y=lambda u: 3 * np.sin(u * 75) * np.sin(np.pi * u)), golpe(h, (-14, 44))))
    b = n(1.4, car=10, imp=20)
    B('burrow', pet(base(b, .5).cadena(sg, x=K((0, 0), (.3, -8), (.65, 19), (1, 20))).mueve(y=K((0, 0), (.3, .12), (1, -3.2))), K((0, 0), (.4, 26), (1, -18))))
    B('emerge', pet(base(n(1.2), .5).mueve(y=K((0, -3.2), (.45, .3), (.7, -.08), (1, 0))).cadena(sg, x=K((0, 12), (.45, -7), (1, 0))), K((0, -18), (.4, 42), (1, 0))))
    s = n(1.7, car=18, imp=25)
    B('slam', pet(base(s, .4).cadena(sg[:4], x=golpe(s, (-12, 24))), golpe(s, (10, 10))))
    B('dano', base(n(.45), .3).cadena(sg, x=K((0, 0), (.3, -5), (1, 0)), z=K((0, 0), (.3, 4), (1, 0))))
    B('muere', pet(base(n(2.4), .5).cadena(sg, x=K((0, 0), (.22, -8), (.7, 19), (1, 20)), z=K((0, 0), (.7, 6), (1, 7))), K((0, 0), (.25, 44), (.8, 6), (1, 10))))
    B.igual(enter='shout', aturdido='channel', throw='breath', cast_a='breath', cast_aoe='slam', leap='burrow')
    return B


def kraken():
    E, B, n = propio('kraken', 'jefe/kraken')
    T = [[f'tent_{i}_{k}' for k in range(4)] for i in range(8)]
    dirs = []
    for i in range(8):
        d = E.G[E.i[T[i][3]], :3, 3] - E.G[E.i[T[i][0]], :3, 3]
        d[1] = 0
        dirs.append(d / np.linalg.norm(d))

    def sube(c, i, f, ks=(0, 1, 2, 3), peso=(1, 1, 1, 1)):
        """Levanta (+) o baja (−) el tentáculo i dentro de su plano vertical."""
        dx, dz = dirs[i][0], dirs[i][2]
        for k in ks:
            w = peso[k]
            c.gira(T[i][k], x=lambda u, w=w: -dz * w * f(u), z=lambda u, w=w: dx * w * f(u))
        return c

    def base(c, k=1.):
        for i in range(8):
            for q in range(4):
                fa = i * .23 - q * .14
                c.gira(T[i][q], y=S(4.5 * k * (1 + .35 * q), 1, fa))
                sube(c, i, S(3.4 * k * (1 + .3 * q), 1, fa + .3), (q,))
        return c.gira('manto_1', x=S(1.8 * k), z=S(1.4 * k, 1, .3)).gira('manto_2', x=S(3 * k, 1, -.12)).mueve(y=S(.03 * k, 1, .2))
    pico = lambda c, f: c.gira('pico_a', x=lambda u: -.6 * f(u)).gira('pico_b', x=f)
    B('idle', base(n(4., True)))
    B('corre', base(n(2., True), 1.9), 1.4)
    fr = (0, 7)
    s = n(1.8, car=20, imp=27)
    for i in fr:
        sube(s, i, golpe(s, (24, -12)), peso=(1, .8, .5, .4))
    B('slam', base(s, .4).gira('manto_1', x=golpe(s, (-9, 12))))
    b = n(1.6, car=16, imp=22)
    for i in fr:
        sube(b, i, golpe(b, (12, -16)), peso=(.6, .8, 1, 1))
    B('bite', pico(base(b, .4).gira('manto_1', x=golpe(b, (-14, 24))).mueve(z=golpe(b, (-.1, .3))), golpe(b, (36, 0))))
    v = n(2.5, car=17, imp=24)
    B('breath', pico(base(v, .5).gira('manto_1', x=golpe(v, (-16, 10)), y=K((0, 0), (.32, 0), (.5, 14), (.75, -14), (1, 0))).gira('manto_2', x=golpe(v, (12, -10))), K((0, 0), (.23, 4), (.32, 36), (.86, 34), (1, 0))))
    B('channel', pico(base(n(1.6, True), 1.5).gira('manto_2', x=S(7, 2)), lambda u: 0 * u + 30))
    h = n(2., car=12, imp=19)
    for i in range(8):
        sube(h, i, golpe(h, (-6, 17)), peso=(.8, .9, 1, .6))
    B('shout', pico(base(h, .5).gira('manto_1', x=golpe(h, (7, -13))), golpe(h, (0, 38))))
    a = n(2.3, car=14, imp=25)
    for i in range(8):
        sube(a, i, golpe(a, (-8, 20)), peso=(1, 1, .8, .5))
    B('ascend', base(a, .7).mueve(y=golpe(a, (-.25, .5))))
    t = n(1.6, car=15, imp=21)
    sube(t, 0, golpe(t, (30, -10)), peso=(1, .9, .7, .6))
    B('throw', base(t, .5).gira('manto_1', y=golpe(t, (-12, 14))))
    B('dano', base(n(.45), .3).gira('manto_1', x=K((0, 0), (.3, -9), (1, 0)), z=K((0, 0), (.3, 6), (1, 0))))
    d = n(2.6)
    for i in range(8):
        sube(d, i, K((0, 0), (.25, 16), (.7, -10), (1, -11)), peso=(.6, .8, 1.3, 1.2))
    B('muere', pico(base(d, .5).gira('manto_1', x=K((0, 0), (.25, -14), (.75, 34), (1, 36)), z=K((0, 0), (.75, 14), (1, 15))).mueve(y=K((0, 0), (.4, 0), (.85, -.7), (1, -.68))), K((0, 0), (.3, 34), (1, 16))))
    B.igual(enter='shout', aturdido='channel', cast_a='throw', cast_aoe='slam', spin='shout', leap='slam')
    return B


def devorador():
    E, B, n = propio('devorador', 'jefe/devorador')

    def tent(c, amp=8, f=1, abre=None):
        for i in range(8):
            b = E.G[E.i[f'tent_{i}_0'], :3, 3] - E.G[E.i['cuerpo'], :3, 3]
            a = np.arctan2(b[0], b[2] + .28)
            sa, ca = np.sin(a), np.cos(a)
            for k in range(3):
                q = S(amp * (1 + .5 * k), f, i / 8 - k * .17)
                e = abre or (lambda u: 0 * u)
                c.gira(f'tent_{i}_{k}', x=lambda u, q=q, e=e, ca=ca: -(q(u) + e(u)) * ca, z=lambda u, q=q, e=e, sa=sa: (q(u) + e(u)) * sa)
        return c

    def base(c, k=1., vuel=1):
        c.gira('anillo_1', z=lambda u: 360 * vuel * u).gira('anillo_2', y=lambda u: -360 * vuel * u).gira('corona', z=S(5))
        return tent(c.mueve(y=S(.10 * k)), 8 * k)
    fau = lambda c, f: c.gira('sup', x=lambda u: -f(u)).gira('inf', x=lambda u: 1.15 * f(u))
    B('idle', fau(base(n(4., True)), S(3, 1, .2, 4)))
    B('corre', fau(base(n(2.2, True), 1.3), S(4, 2, 0, 6)).gira('cuerpo', x=9), 2.2)
    a = n(1.6, car=17, imp=22)
    B('bite', fau(base(a, .5).gira('cuerpo', x=golpe(a, (-15, 20))).mueve(z=golpe(a, (-.2, .55)), y=golpe(a, (.15, -.35))), golpe(a, (36, -2))))
    B('channel', fau(base(n(1.6, True), 1.4), lambda u: 30 + 3 * np.sin(6 * np.pi * u)).gira('cuerpo', y=lambda u: 1. * np.sin(10 * np.pi * u)))
    h = n(2., car=12, imp=19)
    B('shout', fau(tent(base(h, .3).gira('cuerpo', x=golpe(h, (10, -17)), y=lambda u: 2 * np.sin(u * 80) * np.sin(np.pi * u)), 0, 1, golpe(h, (-14, 26))), golpe(h, (-2, 40))))
    s = n(1.8, car=19, imp=26)
    B('slam', fau(tent(base(s, .3).mueve(y=golpe(s, (.8, -.95))).gira('cuerpo', x=golpe(s, (-14, 12))), 0, 1, golpe(s, (20, 46))), golpe(s, (10, 20))))
    g = n(1.7, car=12, imp=20)
    B('spin', fau(tent(base(g, .3).gira('cuerpo', y=K((0, 0), (.24, -40), (.7, 690), (.82, 720), (1, 720))), 0, 1, golpe(g, (-8, 48))), golpe(g, (0, 14))))
    w = n(2.4, car=14, imp=26)
    B('ascend', fau(tent(base(w, .5).mueve(y=golpe(w, (-.3, 1.))), 0, 1, golpe(w, (12, -12))), golpe(w, (0, 26))))
    B('dano', base(n(.45), .3, 0).gira('cuerpo', x=K((0, 0), (.3, -13), (1, 0)), z=K((0, 0), (.3, 8), (1, 0))))
    B('muere', fau(tent(base(n(2.6), .4).gira('cuerpo', z=K((0, 0), (.3, -14), (.8, 40), (1, 42)), x=K((0, 0), (1, 16))).mueve(y=K((0, 0), (.3, .4), (.85, -1.5), (1, -1.45))), 0, 1, K((0, 0), (.3, 40), (1, -8))), K((0, 0), (.25, 42), (1, 12))))
    B.igual(enter='shout', fly='ascend', breath='channel', aturdido='channel', cast_aoe='slam', cast_a='shout', leap='slam')
    return B


def sekhara():
    """Reina escorpión: torso humano sobre cuerpo de escorpión."""
    import clips_humano as H
    from anima import capa, hombros
    F = Esq.fuente('human')
    E = Esq.modelo(f'{MOD}/jefe/sekhara.glb', 'sekhara').hereda(F)
    B0 = Biblioteca('human', F, H.JUEGO)
    H.clips(F, B0)
    B = Biblioteca('sekhara', E, [h for h in E.h if h not in ('root',) and h not in H.DEDOS])
    cola = [f'aguijon_{i}' for i in range(1, 6)]
    quiere = ('idle guardia corre camina 1h_a dual_a dual_b cast_aoe cast_a point shout slam spin stab summon buff burrow dano muere aturdido enter leap thrust flurry').split()
    kp, y = E.i['pelvis'], E.G[E.i['pelvis'], 1, 3]
    for n in quiere:
        n0 = B0.alias.get(n, n)
        c = B0.c[n0]
        R = np.repeat(E.ql[None], c.n, 0)
        for h, k in E.i.items():
            if h in F.i and not h.startswith(('thigh', 'calf', 'foot', 'ball', 'root')):
                R[:, k] = c.R[:, F.i[h]]
        d = Clip(E, R, np.tile(E.tl[kp], (c.n, 1)), c.ciclo, c.car, c.imp)
        d.R[:, kp] = _hacia(E.ql[kp], d.R[:, kp], .22)  # el cuerpo de escorpión no sigue los bandazos de la cadera
        d.mueve(y=.25 * (c.M[:, 1] - c.M[0, 1]))
        t = d.n - 1
        f = max(1, round(t / 30 * (2.2 if n in ('corre', 'camina') else .5)))
        an = 15 if n in ('corre', 'camina') else 2.
        for i, q in enumerate('abcd'):
            for s, g in (('l', 1), ('r', -1)):
                fa = (i % 2) * .5 + (0 if s == 'l' else .5)
                d.gira(f'leg_{q}_1_{s}', y=S(an * g, f, fa), z=lambda u, fa=fa, g=g: an * .9 * g * np.maximum(0, np.cos(2 * np.pi * (f * u + fa))))
        d.onda(cola, 'x', 2., max(1, f // 3 or 1), .1).gira('esc_abd_1', x=S(1.5, 1))
        for s, g in (('l', 1), ('r', -1)):
            d.gira(f'pinza_1_{s}', y=S(4 * g, 1, .1)).gira(f'pinza_3_{s}', y=S(6, 2, .1, 6))
            if n in ('slam', 'dual_b', 'thrust'):
                d.gira(f'pinza_1_{s}', y=golpe(d, (24 * g, -34 * g)))
        if n == 'stab':
            d.cadena(cola[:4], x=golpe(d, (-15, 26)))
        if n == 'spin':
            d.gira('pelvis', y=lambda u: 360 * u)
            d.ciclo = True
        if n in ('shout', 'cast_aoe', 'summon', 'enter'):
            d.cadena(cola[:4], x=golpe(d, (6, -10)))
        if n == 'burrow':
            d.altura(0).mueve(y=K((0, 0), (.3, .06), (1, -2.6)))
        if n == 'muere':
            for i, q in enumerate('abcd'):
                for s, g in (('l', 1), ('r', -1)):
                    d.gira(f'leg_{q}_1_{s}', z=K((0, 0), (.6, 34 * g), (1, 38 * g)))
            d.mueve(y=K((0, 0), (.6, -.45), (1, -.42)))
        if n not in B.c:
            B(n, d, 3.2 if n in ('corre', 'camina') else 0.)
    for c in B.c.values():
        c.extra.update(hombros(c))
    B.igual(channel='point', breath='shout', charge='corre', throw='cast_a')
    return B


def _hacia(a, b, t):
    from anima import qs
    return qs(np.broadcast_to(a, b.shape), b, t)


CICLOS = 'idle guardia corre camina trota posado salta vuela vuela_idle planea repta channel aturdido sienta dormido fly'.split()


def _fin(f):
    def g():
        B = f()
        for n, c in B.c.items():
            b = n.split('@')[0]
            c.ciclo = b in CICLOS or (b == 'charge' and c.imp is None) or (b == 'spin' and c.imp is None)
        return B
    return g


LIBS = {'spider': arana, 'escorpion': escorpion, 'bird': ave, 'dragon': dragon, 'fox': lobo, 'horse': behemot, 'kaiju': kaiju, 'snake': serpiente, 'fijo': fijo, 'fatuo': fatuo, 'sapo': sapo, 'mosquito': mosquito, 'ojo': ojo, 'mimico': mimico, 'caravana': caravana,
        'torreta': torreta, 'leviatan': leviatan, 'hidra5': hidra(5), 'hidra7': hidra(7), 'gusano': gusano, 'kraken': kraken, 'devorador': devorador, 'sekhara': sekhara}
LIBS = {k: _fin(f) for k, f in LIBS.items()}

ESTILOS = {'bestia': dict(idle='idle', corre='corre'), 'vuelo': dict(idle='vuela_idle', corre='vuela', muere='muere'), 'serpiente': dict(idle='idle', corre='corre')}

PERFILES = {'zombi': 'zombi', 'arquero': 'arco', 'mago': 'mago', 'pesado': 'bruto', 'guerrero': 'escudo', 'ballestero': 'ballesta', 'trasgo': 'sigilo', 'bruto': 'guerrero', 'espadachin': 'sigilo', 'elemental': 'flota', 'lancero': 'baston', 'arpia': 'flota', 'dosmanos': '2m', 'espectro': 'flota',
            'necrofago': 'zombi', 'duelista': 'dual', 'titan': 'bruto', 'liche': '2m', 'emperatriz': 'flota_mago', 'reina_escorpion': 'guerrero', 'pnj': 'pnj'}
MODELOS = {'bicho/momia': 'momia', 'bicho/cria_dragon': 'vuelo', 'bicho/sombra': 'sigilo', 'jefe/farero': 'bruto', 'jefe/mercader': 'bruto', 'jefe/luna_sangre': 'sigilo', 'jefe/comadre': 'mago', 'bicho/capataz': 'guerrero', 'jefe/gorrak': 'bruto', 'jefe/segador': '2m', 'jefe/serafel': 'flota', 'bicho/angel_caido': 'flota'}
