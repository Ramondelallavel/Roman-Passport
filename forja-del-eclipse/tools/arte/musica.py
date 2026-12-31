"""Banda sonora original de Forja del Eclipse.

    python3 musica.py [piezas…] [-j N]      → salida/mus/<pieza>.ogg

El tema de la Forja (re–la–si♭–la) aparece en la portada, en los jefes de región, en los mundiales y en el combate final.
Las regiones tienen su propia melodía, y sus jefes la tocan en son de guerra.
"""
import sys
import time
from orquesta import *

PIEZAS = {}


def pieza(f):
    PIEZAS[f.__name__] = f
    return f


# ───────────────────────── recursos comunes ─────────────────────────
def sube(o, *cs, f=.6, nv=-3):
    """Plato que crece y rompe justo en el compás indicado."""
    k = 2.2 * o.bpm / 60
    o.partes.append(('onda', [((c * o.compas - k) % (o.n * o.compas), 1, None, f) for c in cs], dict(nv=nv, pan=None, papel='perc', larga=None, sala=None)))


def redobla(o, *cs, nota='d2', negras=4., f=(.25, .85), nv=0.):
    """Redoble de timbal que desemboca en cada compás."""
    l = []
    for c in cs:
        for i in range(int(negras * 6)):
            x = i / (negras * 6)
            l.append((c * o.compas - negras + i / 6, .16, alt(nota), f[0] + (f[1] - f[0]) * x ** 1.5))
    o._parte('timbal', l, 1., nv=nv)


def cae(o, que, *cs, f=.9, nv=0., tono=None, d=2.):
    """Golpes sueltos en los compases indicados."""
    l = [(c * o.compas, d, alt(tono) if tono else KIT.get(que), f) for c in cs]
    ins = que if que in TAMBORES or que in INS else 'orq' if que in ('bombo', 'plato', 'choque', 'platillo', 'redoble') else 'bateria'
    if ins in TAMBORES:
        o.partes.append((ins, l, dict(nv=nv, pan=None, papel='perc', larga=None, sala=None)))
    else:
        o._parte(ins, l, 1., nv=nv)


CUERDA = {'llano': '1!:.5 1:.25 1:.25 5:.5 1:.5 3:.5 1:.5 5:.5 3:.5', 'corre': '1!:.25 1_:.25 5:.25 1_:.25 8:.25 1_:.25 5:.25 1_:.25', 'quiebra': '1!:.75 1:.75 1:.5 5:.75 3:.75 1:.5',
          'galopa': '1!:1/3 1_:1/3 1:1/3 5!:1/3 1_:1/3 1:1/3', 'vals': '1!:.5 5:.5 3:.5 5:.5 1:.5 5:.5', 'cinco': '1!:.5 1:.5 1:.5 5:.5 3:.5 1!:.5 1:.5 5:.5 3:.5 5:.5', 'siete': '1!:.5 5:.5 1!:.5 3:.5 1!:.5 5:.5 3:.5'}
TROPA = {'marcha': (.25, 'X..x..x.X..x.xx.', 'X.x.X.xxX.xxXxxx', 'X.......x.......', '....x.......x.xx'), 'carga': (.25, 'X.xxX.xxX.xxX.xx', 'XxxxXxxxXxXxXxXx', 'X.....X.X.......', '....X.......X...'),
         'hacha': (.25, 'X..X..X.X..X..X.', 'X..X..X.XxxxXxXx', 'X.......X...X...', '......x.......xx'), 'galopa': (1 / 3, 'X.xx.xX.xx.x', 'X.xX.xXxxXxx', 'X.....x.....', '...X.....X..'),
         'vals': (.25, 'X..xx.x.x.x.', 'X.xxX.xxXxxx', 'X...........', '....x...x...'), 'cinco': (.25, 'X..x..X.x...X.x.x.x.', 'X..X..X.X...X.xxXxxx', 'X...........X.......', '....x...x.......x.xx'),
         'siete': (.25, 'X.x.X.x.X.xxx.', 'X.xxX.xxX.xxXx', 'X.......X.....', '..x...x.....xx')}


def tropa(o, estilo, de, a, f=.8, bombo=True, caja=True, nv=0., cada=4):
    p, t, r, b, c = TROPA[estilo]
    o.ritmo('taiko', t, p, de, a, f, nv - .5, 'g2', r, cada, pan=-.15)
    o.ritmo('tambor', t.replace('X', 'x').replace('x', 'o', 1) if False else t, p, de, a, f * .85, nv - 4, relleno=r, cada=cada)
    if bombo:
        o.ritmo('bum', b, p, de, a, f, nv + .5)
    if caja:
        o.ritmo('caja', c, p, de, a, f * .72, nv - 7)


def cuerdas(o, dibujo, de, a, base='d2', f=.75, alto_='d4', agudo='0 2 1 2', paso=.25, nv=0.):
    """Motor de la batalla: chelos y bajos marcando, violas corriendo por encima."""
    o.motivo('chelos', CUERDA.get(dibujo, dibujo), base, de, a, .82, f=f, nv=nv)
    o.motivo('contrabajo', CUERDA.get(dibujo, dibujo), base[:-1] + str(int(base[-1]) - 0), de, a, .8, f=f * .9, nv=nv - 2, oct_=-12 if alt(base) > 42 else 0)
    if agudo:
        o.arpegio('violines', agudo, paso, alto_, de, a, f=f * .72, papel='osti', nv=nv - 4.5, larga=.8, pan=.05)


# ───────────────────────── portada ─────────────────────────
@pieza
def portada():
    o = Obra('portada', 76, 4, True, 2.8)
    o.armonia('Dm | Dm | Bb/D | Asus4 A | Dm | Bb | Gm | A | Dm | F | Gm A | Dm | Dm | Bb | Gm | A | Dm | F | Gm A | Dm')
    o.armonia('F | C/E | Dm | Bb | F/A | C | Gm7 | A | Dm | Bb | Gm A | Dm')
    A = 'd4:1.5 a4:.5 bb4:1.5 a4:.5 | f4:1 g4:.5 a4:.5 bb4:1 d5:1 | g4:1.5 bb4:.5 d5:1.5 c5:.5 | c#5:1.5 d5:.5 e5:1 a4:1 | d4:1.5 a4:.5 bb4:1.5 a4:.5 | c5:1 a4:1 f5:1.5 e5:.5 | d5:1 bb4:1 c#5:1 e5:1 | d5:3 r:1'
    B = 'a4:1 c5:1 f5:1.5 g5:.5 | e5:1.5 d5:.5 c5:2 | f5:1 e5:.5 d5:.5 a5:1.5 g5:.5 | f5:1 d5:1 bb4:2 | a4:.5 bb4:.5 c5:1 f5:1 a5:1 | g5:1.5 f5:.5 e5:1 c5:1 | d5:1 bb4:1 g5:1 f5:1 | e5:2 c#5:2'
    o.voz('trompa', 'r:4 | r:2 d4:1.5 a4:.5 | bb4:2 a4:2 | r:4', 0, f=.5, nv=-4)
    o.voz('trompa', A, 4, f=.72)
    o.voz(['violines', ('trompa', 0, -1), ('coro', 0, -4)], A.replace('4', 'X').replace('5', '6').replace('X', '5') if False else A, 12, f=.86, oct_=12)
    o.voz('trompa', A, 12, f=.85, nv=-3)
    o.voz(['trompeta', ('violines', 0), ('trompa', -12, -3)], B, 20, f=.86)
    o.voz('corno', 'd4:1.5 a4:.5 bb4:1.5 a4:.5 | f4:1 g4:.5 a4:.5 bb4:1 d5:1 | bb4:1 g4:1 c#5:1 e4:1 | d4:4', 28, f=.6)
    o.voz('chelo', 'a3:2 g3:1 f3:1 | d3:2 f3:2 | bb3:2 g3:2 | a3:3 g3:1 | f3:2 a3:2 | c4:2 a3:2 | bb3:2 a3:2 | a3:2 f3:2', 12, papel='contra', f=.7)
    o.colchon('lentas', 4, 'd3', 'a4', f=[(0, .4), (4, .5), (12, .75), (20, .8), (28, .5)])
    o.colchon('oohs', 3, 'a3', 'a4', 0, 4, f=.5, nv=-1)
    o.colchon('coro', 4, 'a3', 'f5', 12, 28, f=[(12, .65), (20, .85), (28, .7)], nv=1.5)
    o.colchon('metales', 3, 'd3', 'd4', 20, 28, f=.6, papel='colchon', nv=1)
    o.arpegio('arpa', '0 2 3 4 5 4 3 2', .5, 'd3', 0, 12, f=.6)
    o.arpegio('arpa', '0 2 4 5 7 5 4 2', .5, 'd3', 12, 32, f=.7)
    o.arpegio('celesta', '. . . 7 . . 9 8', .5, 'd3', 4, 12, f=.45, nv=-6)
    o.motivo('contrabajo', 'b:4', 'd2', 0, 12, f=.6)
    o.motivo('contrabajo', 'b:2 b:2', 'd2', 12, 32, f=[(12, .8), (28, .8), (32, .5)])
    o.motivo('tuba', 'b:2 b:2', 'd2', 12, 28, f=.6, nv=-3)
    o.ritmo('timbal', 'X.....x.x.......', de=12, a=28, f=.7, tono='d2', relleno='X.....x.x.x.xxxx', nv=-2)
    o.ritmo('bum', 'X.......x.......', de=12, a=28, f=.75)
    o.ritmo('taiko', 'X..x..x.X..x.xx.', de=20, a=28, f=.6, tono='g2', nv=-3)
    cae(o, 'bum', 0, 4, 8, 28, 30, f=.6, nv=-4)
    cae(o, 'plato', 12, 20, f=.8, nv=-6)
    cae(o, 'campanon', 0, 28, f=.6, tono='d3', d=6, nv=-4)
    sube(o, 12, 20)
    redobla(o, 12, 20, nv=-3)
    return o


# ───────────────────────── campamento ─────────────────────────
@pieza
def campamento():
    o = Obra('campamento', 92, 3, False, 1.7, rit=.5)
    o.armonia('G | D/F# | Em | C | G | D | C | D | G | D/F# | Em | C | Am | D7 | G | G | Em | Bm | C | G | Am | Em | Am7 | D | G | D/F# | Em | C | Am | D7 | G | G')
    A = 'b4:2 a4:1 | a4:1.5 g4:.5 f#4:1 | g4:2 e4:1 | e4:1.5 d4:.5 e4:1 | g4:1 b4:1 d5:1 | a4:2 d5:1 | c5:1.5 b4:.5 g4:1 | a4:3'
    A2 = 'b4:2 a4:1 | a4:1.5 g4:.5 f#4:1 | g4:1 b4:1 e5:1 | e5:1.5 d5:.5 c5:1 | c5:1.5 b4:.5 a4:1 | f#4:1 a4:1 c5:1 | b4:2 a4:1 | g4:3'
    o.voz('dulce', A, 0, f=.6)
    o.voz('dulce', A2, 8, f=.66)
    o.voz('fidula', 'g5:2 e5:1 | f#5:1.5 e5:.5 d5:1 | e5:1 c5:1 g4:1 | b4:2 d5:1 | c5:1.5 d5:.5 e5:1 | b4:1 g4:1 e4:1 | a4:1 c5:1 e5:1 | d5:2 a4:1', 16, f=.6, nv=-1)
    o.voz('dulce', A2, 24, f=.62)
    o.voz('chelo', 'd4:2 c4:1 | c4:1.5 b3:.5 a3:1 | b3:2 g3:1 | g3:2 g3:1 | e3:2 e3:1 | f#3:2 d3:1 | g3:2 f#3:1 | g3:3', 24, f=.5, papel='contra')
    o.arpegio('guitarra', '0 2 3 4 3 2', .5, 'g2', f=.62, nv=1.5, larga_=1.4)
    o.arpegio('arpa', '0 2 4 5 4 2', .5, 'g3', 16, 24, f=.5)
    o.arpegio('mandolina', '4 . 5 . 6 5', .5, 'g3', 8, 16, f=.42, nv=-4)
    o.colchon('lentas', 3, 'd3', 'g4', 0, 32, f=[(0, .3), (8, .5), (32, .45)], nv=-2)
    o.motivo('contrabajo', 'b:3', 'e2', f=.5, nv=-1)
    o.ritmo('mano', 'x.....o.o...', de=8, a=30, f=.5, nv=-6)
    o.ritmo('cascabel', '....o...o...', de=16, a=24, f=.4, nv=-14)
    return o


# ───────────────────────── regiones ─────────────────────────
@pieza
def bosque():
    o = Obra('bosque', 70, 4, False, 2.9, rit=.6)
    o.armonia('Dmadd9 | Dmadd9 | Dm | Dm/C | Bbmaj7 | Bbmaj7 | Gm | Em7b5 | A7 | A7 | F | C/E | Eb | Dm | Gm | Dm/F | Em7b5 | A7 | Dm | Dm/C | Bbmaj7 | Gm A7 | Dmadd9 | Dmadd9')
    A = 'a4:2.5 g4:.5 f4:1 | e4:1 f4:1 d4:2 | d5:2 c5:1 a4:1 | bb4:1 a4:.5 g4:.5 f4:2 | g4:1 bb4:1 d5:1.5 c5:.5 | bb4:1 a4:1 g4:2 | a4:1 c#5:1 e5:1 g4:1 | g4:2 e4:2'
    o.voz('clarinete', A, 2, f=.62)
    o.voz('oboe', 'c5:1.5 a4:.5 f4:1 c5:1 | g4:1.5 c5:.5 e5:2 | eb5:1 d5:.5 c5:.5 bb4:1 g4:1 | a4:2 f4:2 | d5:1 bb4:1 g4:1 bb4:1 | a4:1.5 f4:.5 d4:2 | e4:1 g4:1 bb4:1 d5:1 | c#5:4', 10, f=.62)
    o.voz(['violin_l', ('oohs', 0, -3)], 'a5:2.5 g5:.5 f5:1 | e5:1 f5:1 d5:2 | d5:2 c5:1 a4:1 | bb4:2 a4:1 c#5:1 | d5:4', 18, f=.6)
    o.voz('chelo', 'r:4 | r:2 g3:1 e3:1 | eb3:2 g3:2 | a3:2 f3:2 | bb3:2 g3:2 | f3:2 a3:2 | g3:2 bb3:2 | a3:2 e3:2', 10, papel='contra', f=.55)
    o.colchon('tremolo', 3, 'd3', 'd5', 0, 24, f=[(0, .28), (10, .42), (18, .48), (24, .25)], nv=-1)
    o.colchon('oohs', 3, 'a3', 'a4', 10, 24, f=[(10, .35), (18, .5), (24, .3)])
    o.arpegio('arpa', '0 2 4 5 7 5 4 2', .5, 'd3', 0, 23, f=[(0, .4), (10, .58), (22, .4)] and .5, nv=1)
    o.arpegio('celesta', '. 8 . . 7 . 9 .', .5, 'd3', 6, 18, f=.38, nv=-6)
    o.motivo('pizz', '1:1 r:1 5:1 r:1', 'd2', 2, 22, f=.5, nv=-1)
    o.motivo('contrabajo', 'b:4', 'd2', f=.5)
    cae(o, 'bum', 0, 10, 18, 22, f=.55, nv=-5)
    cae(o, 'campanas', 0, 10, 18, f=.42, tono='d4', d=4, nv=-5)
    return o


@pieza
def montanas():
    o = Obra('montanas', 92, 4, False, 2.8, rit=.5)
    o.armonia('Em | Em | D | Em | Em | D | C | D | Em | G | A | B | Em | D | C | D | Em | G | A | B | C | D | Em | Em/D | C | G/B | Am7 | Bsus4 B | Em | Em')
    A = 'e4:1.5 b4:.5 b4:1 a4:.5 g4:.5 | a4:1 f#4:1 d4:2 | e4:1 g4:1 c5:1.5 b4:.5 | a4:2 f#4:1 a4:1 | b4:1.5 e5:.5 e5:1 d5:.5 b4:.5 | d5:1 b4:1 g4:2 | a4:1 c#5:1 e5:1 c#5:1 | b4:4'
    o.voz('trompa', A, 4, f=.72)
    o.voz(['fidula', ('flauta', 0, -2)], 'e5:.5 f#5:.5 g5:.5 b5:.5 b5:1 a5:.5 g5:.5 | a5:1 f#5:.5 e5:.5 d5:2 | e5:.5 g5:.5 c6:1 b5:.5 a5:.5 g5:1 | a5:2 f#5:1 a5:1 | b5:1 g5:.5 b5:.5 e6:1 d6:.5 b5:.5 | d6:1 b5:1 g5:2 | a5:1 c#6:1 e6:1 c#6:1 | b5:4', 12, f=.6, oct_=-12, nv=-1)
    o.voz('trompa', 'e4:2 g4:2 | f#4:2 a4:2 | g4:2 e4:2 | d4:2 f#4:2 | g4:2 b4:2 | b4:2 d5:2 | c#5:2 a4:2 | f#4:2 b4:2', 12, papel='contra', f=.6)
    o.voz(['violines', ('trompa', -12, -3)], 'c5:1 e5:1 g5:1.5 f#5:.5 | f#5:1 d5:1 a4:2 | b4:1 e5:1 g5:1 f#5:.5 e5:.5 | e5:3 b4:1 | e5:1 c5:1 g4:1 c5:1 | d5:1 b4:1 g4:2 | a4:1 c5:1 e5:1 a5:1 | e5:2 d#5:2 | e5:4', 20, f=.74)
    o.motivo('chelos', '1!:.5 1_:.25 1_:.25 5:.5 1_:.5 8:.5 1_:.5 5:.5 1_:.5', 'e2', 2, 28, .8, f=[(2, .45), (12, .62), (20, .7), (28, .5)])
    o.motivo('contrabajo', 'b:2 b:2', 'e2', 0, 30, f=.55)
    o.colchon('lentas', 4, 'e3', 'b4', 0, 30, f=[(0, .35), (4, .45), (20, .7), (30, .35)])
    o.colchon('coro', 3, 'b3', 'e5', 20, 28, f=.55)
    o.ritmo('tambor', 'X..x..x.x..x..x.', de=4, a=28, f=.6, nv=-3, relleno='X..x..x.x.xxx.x.')
    o.ritmo('mano', '..o.x.o...o.x.oo', de=12, a=28, f=.55, nv=-7)
    o.ritmo('yunque', '........x.......' + '.' * 16, de=4, a=28, f=.5, nv=-9)
    cae(o, 'bum', 0, 4, 12, 20, 24, 28, f=.6, nv=-3)
    return o


@pieza
def desierto():
    o = Obra('desierto', 96, 4, False, 2.2, rit=.4)
    o.armonia('D5 | D5 | D | D | D | D | Eb | D | Gm | Gm | Cm | D | Gm | F | Eb | D | Gm | Cm | Eb | D | D | D | Eb | D | Gm | Cm | Eb | D5 | D5')
    A = 'd5:1.5 eb5:.25 d5:.25 c5:.5 bb4:.5 a4:1 | bb4:.5 a4:.25 g4:.25 f#4:.5 g4:.5 a4:2 | g4:.5 bb4:.5 eb5:1.5 d5:.25 c5:.25 bb4:1 | a4:1 f#4:.5 eb4:.5 d4:2'
    o.voz('shanai', A + ' | bb4:1 d5:.5 g5:.5 f5:.5 eb5:.5 d5:1 | d5:1 c5:.25 bb4:.25 a4:.5 g4:2 | eb5:.5 d5:.5 c5:1 g4:1 c5:.5 eb5:.5 | d5:2.5 r:1.5', 4, f=.6)
    o.voz(['violines', ('corno', 0, -1)], 'g5:1.5 f5:.25 eb5:.25 d5:1 bb4:1 | c5:1.5 d5:.25 c5:.25 a4:1 f4:1 | g4:1 bb4:1 eb5:1 f5:.5 eb5:.5 | d5:3 a4:1 | d5:1 g5:1 bb5:1 a5:.5 g5:.5 | g5:1 eb5:1 c5:2 | bb4:1 g4:1 eb5:1 d5:.5 c5:.5 | d5:4', 12, f=.68)
    o.voz(['shanai', ('zampona', 0, -4)], A + ' | bb4:1 d5:.5 g5:.5 f5:.5 eb5:.5 d5:1 | eb5:.5 d5:.5 c5:1 g4:1 c5:1 | bb4:1 g4:1 eb4:1 g4:1 | a4:1 f#4:.5 eb4:.5 d4:2', 20, f=.6)
    o.arpegio('guitarra', '0 2 3 2 4 3 2 3', .5, 'd3', 2, 27, f=.6, nv=1.5)
    o.arpegio('shamisen', '. 3 . 3 . . 4 3', .5, 'd3', 4, 27, f=.45, nv=-5)
    o.arpegio('sitar', '0 . . . . . . .', .5, 'd3', 0, 28, larga_=3.5, f=.5, nv=-1)
    o.colchon('violas', 2, 'd3', 'a3', 0, 29, papel='colchon', f=.4)
    o.colchon('tremolo', 3, 'g3', 'd5', 12, 20, f=.45)
    o.motivo('contrabajo', 'b:1.5 b:.5 5:1 b:1', 'd2', 2, 28, f=.55)
    o.ritmo('tambor', 'X.......X.....o.', de=2, a=28, f=.62, nv=-2)
    o.ritmo('mano', '..x...x.....x.oo', de=2, a=28, f=.62, nv=-4, relleno='..x...x...x.xxxx')
    o.ritmo('pandereta', 'x.o.x.o.x.o.x.o.', de=4, a=28, f=.4, nv=-13)
    cae(o, 'bum', 0, 4, 12, 20, 28, f=.5, nv=-5)
    return o


@pieza
def pantanos():
    o = Obra('pantanos', 74, 3, False, 2.4, rit=.5)
    o.armonia('Fm | Fm | Fm | Fm | Fm | Fm | Gb/F | Fm | Db | Bbm | C7 | C7 | Ab | Eb/G | Gb | Db/F | Bbm | Fm/Ab | Gm7b5 | C7 | Fm | Abm | Fm | Db | Bbm | Gb | C7 | C7 | Fm | Gb/F | Fm | Fm')
    A = 'f3:1 ab3:.5 c4:.5 b3:1 | c4:2 ab3:1 | bb3:1 gb3:1 db4:1 | c4:1.5 b3:.5 c4:1 | f4:1.5 eb4:.5 db4:1 | db4:1 bb3:1 f3:1 | e3:1 g3:1 bb3:1 | c4:3'
    o.voz('fagot', A, 4, f=.68)
    o.voz('clarinete', 'eb4:1 c4:1 ab4:1 | g4:1.5 f4:.5 eb4:1 | db4:1 gb4:1 bb4:1 | ab4:2 f4:1 | f4:1 db4:1 bb3:1 | c4:1 ab3:1 f4:1 | f4:1 db4:1 g4:1 | e4:3', 12, f=.62)
    o.voz(['violin_l', ('oohs', 0, -3)], 'ab4:1 c5:1 f5:1 | eb5:1 b4:1 ab4:1 | c5:1 ab4:1 f4:1 | ab4:2 db5:1 | f5:1 db5:1 bb4:1 | bb4:1 db5:1 gb5:1 | e5:1.5 f5:.5 g5:1 | bb4:1 g4:1 e4:1 | f4:3', 20, f=.58)
    o.voz('fagot', 'f3:1 ab3:.5 c4:.5 b3:1 | bb3:1 gb3:1 db4:1 | c4:1 ab3:1 f3:1 | f3:3', 28, f=.5)
    o.arpegio('marimba', '0 . 2 3 . 2', .5, 'f2', 0, 31, f=.6, nv=1.5)
    o.arpegio('kalimba', '. 4 5 . 6 5', .5, 'f3', 4, 30, f=.42, nv=-3)
    o.motivo('pizz', '1:1 5_:1 5_:1', 'f2', 4, 30, f=.52, nv=-1)
    o.motivo('contrabajo', 'b:3', 'e2', f=.5)
    o.colchon('oohs', 3, 'c4', 'c5', 12, 30, f=[(12, .35), (20, .5), (30, .3)])
    o.colchon('tremolo', 3, 'f3', 'f4', 0, 28, f=.32, nv=-3)
    o.ritmo('maraca', 'o...x.o.....', de=4, a=30, f=.4, nv=-13)
    o.ritmo('mano', 'x.....o...o.', de=8, a=28, f=.5, nv=-7)
    cae(o, 'bum', 0, 4, 12, 20, 28, f=.5, nv=-5)
    cae(o, 'campanon', 0, 20, f=.4, tono='f3', d=5, nv=-7)
    return o


@pieza
def congelado():
    o = Obra('congelado', 62, 4, False, 3.6, 6000, rit=.6)
    o.armonia('Bmadd9 | Bmadd9 | Bm | G | D/F# | A | Bm | G | Em7 | F#sus4 F# | G | A | F#m | Bm | Em | Bm/D | Cmaj7 | F# | Bmadd9 | Bmadd9')
    o.voz(['flauta', ('violin_l', 0, -2)], 'f#5:3 e5:1 | d5:2 b4:2 | a4:1.5 d5:.5 f#5:2 | e5:3 c#5:1 | d5:1.5 e5:.5 f#5:2 | g5:1.5 f#5:.5 d5:2 | e5:1 g5:1 b5:1.5 a5:.5 | b4:2 a#4:2', 2, f=.55)
    o.voz('chelo', 'b3:1 d4:1 g4:1.5 f#4:.5 | e4:1 c#4:1 a4:2 | a4:1.5 g#4:.5 f#4:1 c#4:1 | d4:2 b3:2 | e4:1 g4:1 b4:1.5 a4:.5 | f#4:1 d4:1 b3:2 | c4:1 e4:1 g4:1 b4:1 | a#4:2 c#5:2', 10, f=.62)
    o.voz(['violin_l', ('coro', 0, -4)], 'r:4 | r:4 | c#6:2 a5:2 | f#5:4 | g5:4 | f#5:4 | e5:2 g5:2 | f#5:4 | d5:2 c#5:2 | b4:4', 10, f=.5, papel='contra')
    o.arpegio('celesta', '4 6 7 8 7 6 5 6', .5, 'b3', 0, 19, f=.42, oct_=0)
    o.arpegio('arpa', '0 2 4 . 5 . 4 .', .5, 'b2', 0, 19, larga_=1.5, f=.5)
    o.arpegio('cristal', '. . 6 . . . 7 .', .5, 'b3', 10, 18, f=.4, nv=-5)
    o.colchon('lentas', 4, 'b2', 'f#4', f=[(0, .3), (10, .55), (18, .3)])
    o.colchon('coro', 4, 'b3', 'f#5', 6, 20, f=[(6, .3), (14, .55), (20, .25)], nv=1)
    o.colchon('halo', 2, 'f#4', 'f#5', f=.4)
    o.motivo('contrabajo', 'b:4', 'b1', f=.5)
    cae(o, 'glock', 2, 6, 10, 14, 18, f=.4, tono='f#6', nv=-7)
    cae(o, 'bum', 0, 10, 14, 18, f=.5, nv=-5)
    sube(o, 10, f=.4, nv=-9)
    return o


@pieza
def muertos():
    o = Obra('muertos', 104, 3, False, 3.2, rit=.5)
    o.armonia('Cm | Cm | Cm | Cm | Cm | Cm | Ab | Ab | Fm | Fm | G7 | G7 | Cm | Eb | Ab | Fm | Cm/G | G7 | Cm | Cm | Ab | Eb/G | Fm | Cm | Db | Ab/C | D7 | G7 | Cm | Cm/Bb | Ab | Fm | Cm/G | G7 | Cm | Cm | Cm | Fm/C | Cm | Cm')
    A = 'g4:1 c5:1 eb5:1 | d5:1.5 eb5:.5 c5:1 | c5:1 eb5:1 ab5:1 | g5:1.5 f5:.5 eb5:1 | f5:1 ab5:1 c6:1 | ab5:1.5 g5:.5 f5:1 | g5:1 d5:1 b4:1 | d5:2 g4:1 | g4:1 c5:1 eb5:1 | g5:1.5 f5:.5 eb5:1 | c5:1 eb5:1 ab5:1 | f5:1.5 eb5:.5 c5:1 | eb5:1 g5:1 eb5:1 | d5:1 b4:1 g4:1 | c5:3 | r:3'
    o.voz('caja', A, 4, f=.62)
    o.voz(['violin', ('oboe', 0, -3)], 'c5:1 eb5:1 ab5:1 | g5:2 bb4:1 | ab4:1 c5:1 f5:1 | eb5:2 c5:1 | db5:1 f5:1 ab5:1 | ab5:1.5 g5:.5 eb5:1 | f#5:1 a5:1 c6:1 | b5:2 g5:1 | eb5:1 g5:1 c6:1 | c6:1.5 bb5:.5 g5:1 | ab5:1 eb5:1 c5:1 | ab4:1 c5:1 f5:1 | eb5:1.5 d5:.5 c5:1 | b4:1 d5:1 g5:1 | c5:3 | r:3', 20, f=.66)
    o.voz('caja', 'g4:1 c5:1 eb5:1 | f5:1.5 eb5:.5 c5:1 | g4:1 c5:1 eb5:1 | c5:3', 36, f=.45)
    o.voz('chelo', 'c4:3 | bb3:3 | ab3:3 | g3:3 | f3:3 | eb3:3 | d3:2 f#3:1 | g3:3 | c4:2 g3:1 | bb3:3 | ab3:3 | f3:3 | g3:3 | g3:3 | c3:3 | c3:3', 20, papel='contra', f=.58)
    o.motivo('pizz', 'b!:3', 'c2', 0, 38, f=.62, papel='bajo', larga=.4)
    o.colchon('pizz', 3, 'g3', 'g4', 0, 38, corte='1-.6 2-.6', f=.42, papel='arp', nv=-1)
    o.colchon('organo', 3, 'c3', 'c4', 4, 40, bajo=True, f=.45, nv=-1)
    o.colchon('oohs', 3, 'g3', 'g4', 20, 40, f=[(20, .4), (30, .55), (40, .3)])
    o.colchon('coro', 3, 'c4', 'c5', 28, 36, f=.5)
    o.arpegio('celesta', '4 . 5 . 6 .', .5, 'c4', 20, 34, f=.35, nv=-6)
    o.ritmo('mano', 'x...o...o...', de=12, a=36, f=.45, nv=-9)
    cae(o, 'campanon', 0, 4, 20, 36, f=.6, tono='c3', d=6, nv=-2)
    cae(o, 'bum', 0, 20, 28, 36, f=.5, nv=-5)
    return o


@pieza
def dragon():
    o = Obra('dragon', 104, 4, False, 2.5, rit=.4)
    o.armonia('Cm | Cm | Db/C | Cm | Cm | Cm | Db | Cm | Ab | Fm | Db | G | Cm | Cm | Db | Cm | Ab | Fm | Db | G | Fm | Cm/Eb | Db | Ab/C | Bbm | Fm/Ab | Db | G | Cm | Db/C | Cm | Cm')
    A = 'c4:1.5 g3:.5 ab3:1 g3:1 | c4:1 eb4:1 db4:.5 c4:.5 g3:1 | f4:1.5 eb4:.5 db4:1 ab3:1 | c4:3 r:1 | eb4:1.5 c4:.5 ab3:1 c4:1 | f4:1 ab4:1 g4:.5 f4:.5 c4:1 | db4:1 f4:1 ab4:1 f4:1 | g4:2 b3:2'
    o.voz('trombon', A, 4, f=.68)
    o.voz(['trompa', ('trombon', 0, -2)], A, 12, f=.8)
    o.voz('violines', 'g4:2 c5:2 | eb5:2 db5:1 c5:1 | ab4:2 db5:2 | c5:3 g4:1 | c5:2 eb5:2 | ab5:2 g5:1 f5:1 | f5:2 db5:2 | d5:2 g5:2', 12, papel='contra', f=.68)
    o.voz(['violines', ('trompa', -12, -3)], 'c5:1 f5:1 ab5:1.5 g5:.5 | g5:1 eb5:1 c5:2 | f5:1 db5:1 ab4:1 db5:1 | c5:1 eb5:1 ab5:2 | f5:1 db5:1 bb4:1 db5:1 | c5:1 ab4:1 f4:2 | db5:1 f5:1 ab5:1 f5:1 | d5:2 b4:2', 20, f=.76)
    o.motivo('chelos', '1!:.5 1_:.25 1_:.25 1:.5 1+1:.5 1:.5 5:.5 1:.5 1+1_:.5', 'c2', 2, 30, .8, f=[(2, .5), (12, .68), (28, .5)])
    o.motivo('contrabajo', 'b:4', 'c2', 0, 32, f=.6)
    o.motivo('tuba', 'b:2 b:2', 'c2', 12, 28, f=.6, nv=-3)
    o.colchon('lentas', 4, 'c3', 'g4', 0, 32, f=[(0, .35), (12, .55), (20, .7), (32, .3)])
    o.colchon('coro', 4, 'g3', 'eb5', 12, 30, corte='0-3.6', f=.62, nv=1)
    o.ritmo('taiko', 'X..x..x.X..x.xx.', de=4, a=28, f=[(4, .5), (12, .7), (28, .75)], tono='c2', relleno='X.x.X.xxX.xxXxxx', nv=-1)
    o.ritmo('bum', 'X.......x.......', de=4, a=28, f=.68)
    o.ritmo('cadena', '........x.......', de=2, a=28, f=.5, nv=-10)
    cae(o, 'bum', 0, 2, 28, 30, f=.65, nv=-2)
    cae(o, 'plato', 12, 20, f=.6, nv=-8)
    sube(o, 12, 20, f=.5, nv=-6)
    return o


@pieza
def eclipse():
    o = Obra('eclipse', 57, 4, False, 4., 5600, rit=.6)
    o.armonia('Amadd9 | Amadd9 | Am | Am | Fm | Fm | C#m | C#m | E | E | Am | C | Fm | Ab | C#m | A | F | E | Amadd9 | Amadd9')
    o.voz('violin_l', 'e5:3 c5:1 | b4:1 c5:1 a4:2 | c5:3 ab4:1 | g4:1 ab4:1 f4:2 | g#4:3 e4:1 | d#4:1 e4:1 c#4:2 | e4:1 g#4:1 b4:2 | b4:4', 2, f=.55)
    o.voz(['oohs', ('violines', 0, -2)], 'a4:1 c5:1 e5:2 | g5:2 e5:1 c5:1 | c5:1 f5:1 ab5:2 | eb5:2 c5:1 ab4:1 | g#4:1 c#5:1 e5:2 | c#5:1.5 b4:.5 a4:2 | a4:1 c5:1 f5:2 | e5:2 g#4:2 | a4:4', 10, f=.62, papel='mel')
    o.voz('chelo', 'c4:2 a3:2 | g3:2 e3:2 | f3:2 ab3:2 | c4:2 ab3:2 | c#4:2 g#3:2 | e3:2 a3:2 | f3:2 a3:2 | g#3:2 e3:2 | a3:4', 10, f=.52, papel='contra')
    o.arpegio('celesta', '4 6 5 7 8', .5, 'a3', 0, 19, f=.4)
    o.arpegio('arpa', '0 2 4 . . 5 . .', .5, 'a2', 0, 19, larga_=2, f=.48)
    o.arpegio('cristal', '. 7 . . 6 . .', .5, 'a3', 8, 18, f=.35, nv=-6)
    o.colchon('lentas', 4, 'a2', 'g4', f=[(0, .3), (10, .58), (18, .3)])
    o.colchon('coro', 4, 'g3', 'e5', 4, 20, f=[(4, .3), (12, .58), (20, .25)], nv=1.5)
    o.colchon('metalico', 2, 'e4', 'e5', f=.35)
    o.motivo('contrabajo', 'b:4', 'e1' if False else 'a1', f=.52)
    o.ritmo('corazon', 'x...o...........', de=2, a=19, f=.5, nv=-6)
    cae(o, 'campanon', 0, 10, 18, f=.42, tono='a3', d=6, nv=-6)
    cae(o, 'bum', 0, 4, 6, 10, 14, 18, f=.5, nv=-5)
    sube(o, 4, 10, 14, f=.4, nv=-9)
    return o


# ───────────────────────── interiores y esperas ─────────────────────────
@pieza
def mazmorra():
    o = Obra('mazmorra', 82, 4, True, 3.0)
    o.armonia('Gm | Gm | Eb/G | Gm | Gm | Cm/G | D/F# | D | Gm | Gm/F | Eb | Cm | Gm/D | Am7b5 | D7 | D7 | Eb | Eb | Cm | Cm | Am7b5 | Am7b5 | D | D')
    o.voz('clarinete', 'd4:1.5 eb4:.5 d4:2 | c4:1 eb4:1 g4:2 | f#4:1.5 g4:.5 a4:1 f#4:1 | d4:4', 4, f=.58)
    o.voz('chelo', 'g3:1 bb3:1 d4:1.5 c4:.5 | bb3:1 a3:1 g3:2 | g3:1 bb3:1 eb4:2 | eb4:1 d4:.5 c4:.5 g3:2 | bb3:1.5 a3:.5 g3:1 d3:1 | c4:1 eb4:1 g4:1 eb4:1 | f#4:2 a4:1 c5:1 | a4:2 f#4:2', 8, f=.66)
    o.voz(['violin_l', ('oohs', 0, -2)], 'g5:3 f5:1 | eb5:2 bb4:2 | c5:3 d5:1 | eb5:2 g4:2 | eb5:2 c5:2 | a4:2 g4:2 | f#4:4 | a4:4', 16, f=.52)
    o.motivo('pizz', '1!:1 r:.5 5:.5 8:1 5_:1', 'g2', 0, 24, f=.55, papel='osti', nv=1)
    o.motivo('chelos', '1:.5 1_:.5 1_:.5 1_:.5 1:.5 1_:.5 1+1_:.5 1_:.5', 'g2', 8, 24, .55, f=.48, nv=-4, oct_=0)
    o.motivo('contrabajo', 'b:4', 'd2', f=.5)
    o.colchon('tremolo', 3, 'g3', 'd5', 0, 24, f=[(0, .3), (8, .38), (16, .5), (24, .3)])
    o.colchon('coro', 3, 'g3', 'd5', 12, 24, f=[(12, .3), (20, .55), (24, .35)])
    o.colchon('metalico', 2, 'd4', 'd5', f=.3)
    o.ritmo('corazon', 'X..o............', de=0, a=24, f=.55, nv=-4)
    o.ritmo('tambor', '........x.....oo', de=8, a=24, f=.5, nv=-6)
    o.ritmo('cadena', '.' * 22 + 'o' + '.' * 25, de=0, a=24, f=.5, nv=-13)
    cae(o, 'campanon', 0, 16, f=.42, tono='g3', d=6, nv=-6)
    cae(o, 'bum', 0, 4, 8, 12, 16, 20, f=.6, nv=-3)
    return o


@pieza
def tension():
    o = Obra('tension', 62, 4, True, 3.2)
    o.armonia('D5 | D5 | Eb/D | D5 | D5 | Bb/D | Eb/D | Ddim')
    o.colchon('tremolo', 4, 'd3', 'eb5', papel='mel', f=[(0, .3), (3, .55), (4, .35), (8, .75)], nv=-3)
    o.colchon('metalico', 2, 'd4', 'd5', f=.4)
    o.voz('oohs', 'a4:4 | a4:2 g#4:2 | g4:4 | a4:4 | a4:4 | bb4:4 | bb4:2 g4:2 | ab4:4', 0, f=.45, papel='contra', lint=False)
    o.motivo('contrabajo', '1:4', 'd2', f=.6)
    o.voz('violin_l', 'r:4 | d6:4 | eb6:4 | d6:4 | r:4 | r:4 | eb6:4 | d6:4', 0, f=.35, papel='aire', nv=2, lint=False)
    o.ritmo('corazon', 'X..o....X..o....', f=[(0, .5), (8, .85)], nv=1)
    cae(o, 'bum', 0, 4, f=.6, nv=-2)
    cae(o, 'campanon', 0, f=.4, tono='d3', d=6, nv=-6)
    sube(o, 0, f=.45, nv=-6)
    return o


@pieza
def coliseo():
    o = Obra('coliseo', 138, 4, True, 1.9)
    o.armonia('Am | Am | F | G | Am | Am | F | E | Am | Am | F | G | Am | Am | F | E | Dm | Am | F | C | Dm | Am | B7 | E | Am | G | F | E | Am | G | F E | Am')
    A = 'a4:.75 a4:.25 b4:.5 c5:.5 e5:1 c5:1 | d5:.75 c5:.25 b4:.5 c5:.5 a4:2 | a4:.75 a4:.25 b4:.5 c5:.5 f5:1 c5:1 | d5:1 b4:.5 c5:.5 d5:2 | e5:.75 e5:.25 d5:.5 c5:.5 e5:1 a5:1 | g5:.75 f5:.25 e5:.5 d5:.5 c5:2 | a4:.5 c5:.5 f5:1 e5:.5 d5:.5 c5:1 | b4:2 g#4:2'
    o.voz(['metales', ('trompa', -12, -3)], A, 0, f=.76, papel='mel')
    o.voz(['trompeta', ('trompa', 0, -1), ('trombon', -12, -3)], A, 8, f=.86)
    o.voz(['violines', ('trompeta', 0, -3)], 'f5:1.5 e5:.5 d5:1 a4:1 | c5:1.5 b4:.5 a4:2 | a4:1 c5:1 f5:1.5 g5:.5 | e5:3 g5:1 | a5:1.5 g5:.5 f5:1 d5:1 | e5:1.5 c5:.5 a4:2 | b4:1 d#5:1 f#5:1 a5:1 | g#5:2 e5:2', 16, f=.8)
    o.voz(['trompeta', ('trombon', -12, -2), ('violines', 0, -2)], 'a5:1.5 e5:.5 e5:1 c5:1 | d5:1.5 b4:.5 g4:2 | f5:1.5 c5:.5 a4:1 c5:1 | b4:1 e5:1 g#5:2 | a5:1.5 e5:.5 e5:1 c5:1 | d5:1.5 g5:.5 b5:2 | a5:1 f5:1 g#5:1 e5:1 | a5:3 r:1', 24, f=.86)
    cuerdas(o, 'llano', 0, 16, 'a2', .72, 'a3')
    cuerdas(o, 'corre', 16, 32, 'a2', .75, 'a3')
    o.colchon('metales', 3, 'a3', 'e4', 8, 32, corte='0-.4 1.5-.4 2-.4', f=.6, nv=-3)
    o.colchon('coro', 4, 'a3', 'e5', 16, 32, f=.62)
    tropa(o, 'carga', 0, 32, .78)
    cae(o, 'plato', 0, 8, 16, 24, f=.8, nv=-6)
    redobla(o, 8, 16, 24, 32, nota='a2', negras=2, nv=-3)
    sube(o, 0, 16, f=.5, nv=-5)
    return o


# ───────────────────────── jefes ─────────────────────────
@pieza
def jefe_region():
    o = Obra('jefe_region', 150, 4, True, 2.0)
    o.armonia('Dm | Dm | Bb | Bb | Gm | Gm | A | A | Dm | C | Bb | A | Dm | F | Gm | A | Bb | C | Am | Dm | Gm | Dm/F | Em7b5 | A | Dm | Eb/D | Dm | Eb/D | Bb | Gm | A | A | Dm | Bb | F | C | Gm | Dm | A | A')
    A = 'd4:1.5 a4:.5 bb4:1.5 a4:.5 | f4:1 d4:1 a4:2 | bb4:1.5 f4:.5 d5:1.5 c5:.5 | bb4:1 a4:1 f4:2 | g4:1.5 d5:.5 d5:1 c5:.5 bb4:.5 | bb4:1 g4:1 d4:2 | e4:1 a4:1 c#5:1 e5:1 | c#5:2 a4:2'
    o.voz(['trompa', ('trombon', -12, -2)], A, 0, f=.8)
    o.voz(['trompeta', ('trompa', 0, -1), ('violines', 0, -2)], 'd5:1.5 a5:.5 bb5:1 a5:1 | g5:1.5 e5:.5 c5:1 e5:1 | f5:1.5 d5:.5 bb4:1 d5:1 | c#5:1 e5:1 a4:2 | d5:1.5 a5:.5 bb5:1 a5:1 | c6:1.5 a5:.5 f5:1 a5:1 | bb5:1 g5:1 d5:1 g5:1 | a5:2 e5:2', 8, f=.86)
    o.voz(['violines', ('oboe', 0, -4)], 'f5:2 d5:2 | e5:2 g5:2 | e5:1 c5:1 a4:2 | f5:1.5 e5:.5 d5:2 | bb4:1 d5:1 g5:2 | f5:1 a5:1 d5:2 | e5:1 g5:1 bb5:1 g5:1 | a5:2 c#5:2', 16, f=.78)
    o.voz(['trombon', ('tuba', -12, -3)], 'd3:1 r:.5 d3:.5 a3:1 d3:1 | eb3:1 r:.5 eb3:.5 bb3:1 g3:1 | d3:1 r:.5 d3:.5 a3:1 d3:1 | eb3:1 r:.5 eb3:.5 g3:1 bb3:1 | bb3:1.5 f3:.5 d3:2 | g3:1.5 d3:.5 bb3:2 | a3:1 c#4:1 e4:1 c#4:1 | a3:4', 24, f=.86)
    o.voz(['trompeta', ('trompa', 0, -1), ('coro', 0, -3), ('violines', 12, -4)], 'd4:1.5 a4:.5 bb4:1.5 a4:.5 | d5:1.5 c5:.5 bb4:2 | c5:1.5 a4:.5 f5:1.5 e5:.5 | e5:1 c5:1 g4:2 | g4:1.5 d5:.5 bb4:1 g4:1 | f4:1 a4:1 d5:2 | c#5:1 e5:1 a4:1 e5:1 | a4:4', 32, f=.88)
    cuerdas(o, 'llano', 0, 8, 'd2', .75, 'd4')
    cuerdas(o, 'corre', 8, 24, 'd2', .78, 'd4')
    cuerdas(o, 'quiebra', 24, 32, 'd2', .82, 'd4', None)
    cuerdas(o, 'corre', 32, 40, 'd2', .82, 'd4')
    o.colchon('tremolo', 3, 'a4', 'a5', 24, 32, f=[(24, .4), (32, .8)], nv=2)
    o.colchon('coro', 4, 'a3', 'f5', 8, 24, f=.66)
    o.colchon('coro', 4, 'a3', 'f5', 32, 40, f=.8, nv=1)
    o.colchon('metales', 3, 'd3', 'd4', 8, 40, corte='0-.4 1.5-.4 3-.4', f=.6, nv=-3)
    tropa(o, 'marcha', 0, 8, .76)
    tropa(o, 'carga', 8, 24, .82)
    tropa(o, 'hacha', 24, 32, .84)
    tropa(o, 'carga', 32, 40, .86)
    cae(o, 'plato', 0, 8, 16, 32, f=.85, nv=-5)
    redobla(o, 8, 32, 40, negras=4, nv=-2)
    sube(o, 0, 8, 32, f=.55, nv=-4)
    return o


@pieza
def jefe_bosque():
    o = Obra('jefe_bosque', 126, 4, True, 2.2)
    o.armonia('Dm | Dm | Gm | A | Dm | F | Bb | A | F | C | Gm | Dm | Eb | Bb | Em7b5 | A | Dm | Eb/D | Dm | Eb/D | Gm | Bb | A | A')
    o.voz(['trompa', ('clarinete', 0, -2)], 'a4:4/3 g4:2/3 f4:2 | e4:2/3 f4:1/3 d4:3 | d5:4/3 c5:2/3 bb4:1 g4:1 | a4:3 c#5:1 | a4:4/3 g4:2/3 f4:1 a4:1 | c5:4/3 a4:2/3 f4:2 | d5:4/3 c5:2/3 bb4:1 d5:1 | c#5:2 e4:2', 0, f=.8)
    o.voz(['violines', ('trompeta', 0, -3), ('trompa', -12, -2)], 'c5:4/3 f5:2/3 a5:2 | g5:4/3 e5:2/3 c5:2 | bb4:4/3 d5:2/3 g5:1 bb5:1 | a5:3 f5:1 | g5:4/3 eb5:2/3 bb4:2 | f5:4/3 d5:2/3 bb4:2 | e5:2/3 g5:1/3 bb5:1 a5:2/3 g5:1/3 e5:1 | a5:2 c#5:2', 8, f=.84)
    o.voz(['trombon', ('fagot', 0, -2)], 'd3:2/3 d3:1/3 a3:1 f3:2/3 d3:1/3 a3:1 | eb3:2/3 eb3:1/3 bb3:1 g3:2/3 eb3:1/3 bb3:1 | d3:2/3 d3:1/3 a3:1 f3:2/3 d3:1/3 a3:1 | eb3:2/3 eb3:1/3 bb3:1 g3:2 | g3:4/3 bb3:2/3 d4:2 | bb3:4/3 d4:2/3 f4:2 | e4:1 c#4:1 a3:1 c#4:1 | a3:4', 16, f=.84)
    cuerdas(o, 'galopa', 0, 24, 'd2', .76, 'd4', '0 2 1 2 1 0', 1 / 3)
    o.colchon('coro', 4, 'a3', 'f5', 8, 24, f=[(8, .6), (24, .8)])
    o.colchon('tremolo', 3, 'a4', 'a5', 16, 24, f=[(16, .4), (24, .8)], nv=1)
    o.arpegio('pizz', '2 . 3 4 . 3', 1 / 3, 'd4', 0, 8, f=.5, nv=-1)
    tropa(o, 'galopa', 0, 24, .8)
    cae(o, 'plato', 0, 8, 16, f=.8, nv=-6)
    redobla(o, 8, 24, negras=2, nv=-3)
    sube(o, 0, 8, f=.5, nv=-5)
    return o


@pieza
def jefe_montanas():
    o = Obra('jefe_montanas', 138, 4, True, 2.2)
    o.armonia('Em | D | C | D | Em | G | A | B | Em | D | C | D | Em | G | A | B | C | D | Em | Em/D | C | G/B | Am | B | Em | F/E | Em | F/E | C | Am | B | B')
    A = 'e4:1.5 b4:.5 b4:1 a4:.5 g4:.5 | a4:1 f#4:1 d4:2 | e4:1 g4:1 c5:1.5 b4:.5 | a4:2 f#4:1 a4:1 | b4:1.5 e5:.5 e5:1 d5:.5 b4:.5 | d5:1 b4:1 g4:2 | a4:1 c#5:1 e5:1 c#5:1 | b4:2 d#5:2'
    o.voz(['trompa', ('trombon', -12, -2)], A, 0, f=.82)
    o.voz(['trompeta', ('trompa', 0, 0), ('violines', 12, -4)], A, 8, f=.86)
    o.voz(['violines', ('trompa', -12, -2)], 'g5:1.5 e5:.5 c5:2 | f#5:1.5 d5:.5 a4:2 | g5:1 b5:1 e5:2 | g5:1 f#5:.5 e5:.5 b4:2 | e5:1.5 g5:.5 c5:2 | d5:1.5 b4:.5 g4:2 | c5:1 e5:1 a5:2 | f#5:2 d#5:2', 16, f=.82)
    o.voz(['trombon', ('tuba', -12, -3)], 'e3:.75 e3:.75 e3:.5 b3:1 e3:1 | f3:.75 f3:.75 f3:.5 c4:1 a3:1 | e3:.75 e3:.75 e3:.5 b3:1 e3:1 | f3:.75 f3:.75 f3:.5 a3:1 c4:1 | c4:1.5 g3:.5 e3:2 | a3:1.5 e3:.5 c4:2 | b3:1 d#4:1 f#4:1 d#4:1 | b3:4', 24, f=.88)
    cuerdas(o, 'llano', 0, 16, 'e2', .78, 'e4')
    cuerdas(o, 'corre', 16, 24, 'e2', .78, 'e4')
    cuerdas(o, 'quiebra', 24, 32, 'e2', .84, 'e4', None)
    o.colchon('coro', 4, 'b3', 'g5', 8, 32, f=[(8, .6), (32, .82)])
    o.colchon('metales', 3, 'e3', 'e4', 8, 24, corte='0-.4 1.5-.4 3-.4', f=.6, nv=-3)
    tropa(o, 'marcha', 0, 8, .78)
    tropa(o, 'hacha', 8, 32, .84)
    o.ritmo('yunque', 'X.......x.......', de=0, a=32, f=.75, nv=-3, relleno='X.......x...x.x.')
    cae(o, 'plato', 0, 8, 16, f=.8, nv=-6)
    redobla(o, 16, 32, nota='e2', negras=4, nv=-3)
    sube(o, 0, 16, f=.5, nv=-5)
    return o


@pieza
def jefe_desierto():
    o = Obra('jefe_desierto', 144, 4, True, 1.9)
    o.armonia('D | D | Eb | D | Gm | Cm | Eb | D | Gm | F | Eb | D | Gm | Cm | Eb | D | D5 | Eb/D | D5 | Eb/D | Cm | Gm | Eb | D | D | D | Eb | D | Gm | Cm | Eb | D')
    A = 'd5:1.5 eb5:.25 d5:.25 c5:.5 bb4:.5 a4:1 | bb4:.5 a4:.25 g4:.25 f#4:.5 g4:.5 a4:2 | g4:.5 bb4:.5 eb5:1.5 d5:.25 c5:.25 bb4:1 | a4:1 f#4:.5 eb4:.5 d4:2 | bb4:1 d5:.5 g5:.5 f5:.5 eb5:.5 d5:1 | eb5:.5 d5:.5 c5:1 g4:1 c5:1 | bb4:1 g4:1 eb5:1 g5:1 | f#5:2 d5:2'
    o.voz(['shanai', ('violines', 0, 0)], A, 0, f=.8)
    o.voz(['trompeta', ('violines', 0, -1), ('trompa', -12, -2)], 'g5:1.5 f5:.25 eb5:.25 d5:1 bb4:1 | c5:1.5 d5:.25 c5:.25 a4:1 f4:1 | g4:1 bb4:1 eb5:1 f5:.5 eb5:.5 | d5:2 f#5:1 a5:1 | bb5:1 a5:.5 g5:.5 d5:2 | g5:1 eb5:1 c5:2 | bb4:1 g4:1 eb5:1 d5:.5 c5:.5 | d5:2 a4:2', 8, f=.84)
    o.voz(['trombon', ('tuba', -12, -3)], 'd3:.75 d3:.75 d3:.5 a3:1 d3:1 | eb3:.75 eb3:.75 eb3:.5 bb3:1 g3:1 | d3:.75 d3:.75 d3:.5 a3:1 d3:1 | eb3:.75 eb3:.75 eb3:.5 g3:1 bb3:1 | c4:1.5 g3:.5 eb3:2 | bb3:1.5 g3:.5 d3:2 | g3:1 bb3:1 eb4:1 g4:1 | f#4:2 d4:2', 16, f=.86)
    o.voz(['shanai', ('violines', 0, 0), ('trompeta', 0, -2)], A, 24, f=.86)
    cuerdas(o, 'corre', 0, 16, 'd2', .76, 'd4', None)
    cuerdas(o, 'quiebra', 16, 24, 'd2', .84, 'd4', None)
    cuerdas(o, 'corre', 24, 32, 'd2', .82, 'd4')
    o.arpegio('guitarra', '0 3 2 3 4 3 2 3', .25, 'd3', 0, 32, f=.66, nv=1)
    o.colchon('coro', 3, 'a3', 'd5', 8, 32, f=[(8, .55), (32, .8)])
    tropa(o, 'hacha', 0, 32, .78, caja=False)
    o.ritmo('mano', 'x.xxx.x.xx.xx.xx', de=0, a=32, f=.72, nv=-3, relleno='xxxxx.xxxxxxxxxx')
    o.ritmo('pandereta', 'x.o.X.o.x.o.X.oo', de=0, a=32, f=.5, nv=-10)
    cae(o, 'plato', 0, 8, 16, 24, f=.8, nv=-6)
    redobla(o, 24, 32, negras=2, nv=-3)
    sube(o, 0, 24, f=.5, nv=-5)
    return o


@pieza
def jefe_pantanos():
    o = Obra('jefe_pantanos', 156, 3, True, 2.3)
    o.armonia('Fm | Fm | Gb/F | Fm | Db | Bbm | C7 | C7 | Fm | Fm | Gb/F | Fm | Db | Bbm | C7 | C7 | Ab | Eb/G | Gb | Db/F | Bbm | Fm/Ab | Gm7b5 | C7 | Fm | Abm | Fm | Abm | Db | Gb | C7 | C7 | Fm | Gb/F | Fm | Gb/F | Bbm | Gm7b5 | C7 | C7')
    A = 'f3:1 ab3:.5 c4:.5 b3:1 | c4:2 ab3:1 | bb3:1 gb3:1 db4:1 | c4:1.5 b3:.5 c4:1 | f4:1.5 eb4:.5 db4:1 | db4:1 bb3:1 f3:1 | e3:1 g3:1 bb3:1 | c4:3'
    o.voz(['trombon', ('fagot', 0, 0)], A, 0, f=.84)
    o.voz(['trompa', ('trombon', -12, -1), ('violines', 12, -4)], A, 8, f=.86, oct_=12)
    o.voz(['violines', ('trompa', -12, -2)], 'eb5:1 c5:1 ab5:1 | g5:1.5 f5:.5 eb5:1 | db5:1 gb5:1 bb5:1 | ab5:2 f5:1 | f5:1 db5:1 bb4:1 | c5:1 ab4:1 f5:1 | f5:1 db5:1 g5:1 | e5:3', 16, f=.8)
    o.voz(['violines', ('trompeta', 0, -2)], 'ab4:1 c5:1 f5:1 | eb5:1 b4:1 ab4:1 | c5:1 f5:1 ab5:1 | ab5:1 eb5:1 b4:1 | ab4:2 db5:1 | bb4:1 db5:1 gb5:1 | e5:1.5 f5:.5 g5:1 | bb5:1 g5:1 e5:1', 24, f=.84)
    o.voz(['trombon', ('tuba', -12, -2)], 'f3:1 f3:.5 f3:.5 c4:1 | gb3:1 gb3:.5 gb3:.5 db4:1 | f3:1 f3:.5 f3:.5 c4:1 | gb3:1 gb3:.5 gb3:.5 bb3:1 | bb3:1 db4:1 f4:1 | g3:1 bb3:1 db4:1 | c4:1 e4:1 g4:1 | e4:3', 32, f=.88)
    cuerdas(o, 'vals', 0, 40, 'f2', .78, 'f4', '0 2 1 2', .5)
    o.arpegio('marimba', '0 3 2 4 3 2', .5, 'f3', 0, 40, f=.66, nv=1)
    o.colchon('coro', 4, 'ab3', 'f5', 8, 40, f=[(8, .55), (24, .75), (40, .8)])
    tropa(o, 'vals', 0, 40, .8)
    cae(o, 'plato', 0, 8, 16, 24, 32, f=.75, nv=-7)
    redobla(o, 8, 24, 40, nota='f2', negras=3, nv=-3)
    sube(o, 0, 24, f=.5, nv=-5)
    return o


@pieza
def jefe_congelado():
    o = Obra('jefe_congelado', 134, 4, True, 2.8, 6000)
    o.armonia('Bm | G | D | A | Bm | G | Em | F# | Bm | G | D | A | Bm | G | Em | F# | G | A | F#m | Bm | Em | Bm/D | Cmaj7 | F# | Bm | C/B | Bm | C/B | G | Em | F# | F#')
    o.voz(['violines', ('flauta', 0, -2)], 'f#5:3 e5:1 | d5:2 b4:2 | a4:1.5 d5:.5 f#5:2 | e5:3 c#5:1 | d5:1.5 e5:.5 f#5:2 | g5:1.5 f#5:.5 d5:2 | e5:1 g5:1 b5:1.5 g5:.5 | f#5:2 a#4:2', 0, f=.78)
    o.voz(['trompa', ('trompeta', 0, -2), ('coro', 0, -3)], 'f#4:1.5 b4:.5 b4:1 c#5:1 | d5:1.5 b4:.5 g4:2 | f#4:1 a4:1 d5:1.5 e5:.5 | c#5:3 a4:1 | b4:1.5 c#5:.5 d5:2 | d5:1 b4:1 g4:1 b4:1 | b4:1 g4:1 e4:1 g4:1 | f#4:2 a#4:2', 8, f=.86)
    o.voz(['violines', ('trompa', -12, -2)], 'b4:1 d5:1 g5:1.5 f#5:.5 | e5:1 c#5:1 a5:2 | a5:1.5 g#5:.5 f#5:1 c#5:1 | d5:2 b4:2 | e5:1 g5:1 b5:1.5 a5:.5 | f#5:1 d5:1 b4:2 | c5:1 e5:1 g5:1 b5:1 | a#5:2 c#5:2', 16, f=.82)
    o.voz(['trombon', ('tuba', -12, -2)], 'b2:.75 b2:.75 b2:.5 f#3:1 b2:1 | c3:.75 c3:.75 c3:.5 g3:1 e3:1 | b2:.75 b2:.75 b2:.5 f#3:1 b2:1 | c3:.75 c3:.75 c3:.5 e3:1 g3:1 | g3:1.5 d3:.5 b2:2 | e3:1.5 b2:.5 g3:2 | f#3:1 a#3:1 c#4:1 a#3:1 | f#3:4', 24, f=.88)
    cuerdas(o, 'llano', 0, 8, 'b1', .74, 'b3')
    cuerdas(o, 'corre', 8, 24, 'b1', .78, 'b3')
    cuerdas(o, 'quiebra', 24, 32, 'b1', .84, 'b3', None)
    o.arpegio('celesta', '4 6 7 8 7 6 5 6', .25, 'b3', 0, 32, f=.5, nv=-1)
    o.arpegio('glock', '. . . . 7 . . .', .5, 'b3', 8, 32, f=.42, nv=-7)
    o.colchon('coro', 4, 'b3', 'f#5', 0, 32, f=[(0, .5), (16, .72), (32, .85)], nv=1.5)
    o.colchon('tremolo', 3, 'b4', 'b5', 24, 32, f=[(24, .4), (32, .8)], nv=1)
    tropa(o, 'marcha', 0, 16, .78)
    tropa(o, 'hacha', 16, 32, .84)
    cae(o, 'plato', 0, 8, 16, 24, f=.8, nv=-6)
    redobla(o, 8, 32, nota='b2', negras=4, nv=-3)
    sube(o, 0, 8, 16, f=.55, nv=-4)
    return o


@pieza
def jefe_muertos():
    o = Obra('jefe_muertos', 176, 3, True, 2.8)
    o.armonia('Cm | Cm | Ab | Ab | Fm | Fm | G7 | G7 | Cm | Eb | Ab | Fm | Cm/G | G7 | Cm | Cm | Ab | Eb/G | Fm | Cm | Db | Ab/C | D7 | G7 | Cm | Cm/Bb | Ab | Fm | Cm/G | G7 | Cm | Cm | Cm | Db/C | Cm | Db/C | Fm | Fm | G | G | Cm | Ab | Fm | G7 | Cm | Ab | Fm | G7')
    A = 'g4:1 c5:1 eb5:1 | d5:1.5 eb5:.5 c5:1 | c5:1 eb5:1 ab5:1 | g5:1.5 f5:.5 eb5:1 | f5:1 ab5:1 c6:1 | ab5:1.5 g5:.5 f5:1 | g5:1 d5:1 b4:1 | d5:2 g4:1 | g4:1 c5:1 eb5:1 | g5:1.5 f5:.5 eb5:1 | c5:1 eb5:1 ab5:1 | f5:1.5 eb5:.5 c5:1 | eb5:1 g5:1 eb5:1 | d5:1 b4:1 g4:1 | c5:3 | c5:1 g4:1 c5:1'
    o.voz(['violines', ('xilofono', 0, -2), ('trompa', -12, -2)], A, 0, f=.82)
    o.voz(['trompeta', ('violines', 0, 0), ('trombon', -12, -2)], 'c5:1 eb5:1 ab5:1 | g5:2 bb4:1 | ab4:1 c5:1 f5:1 | eb5:2 c5:1 | db5:1 f5:1 ab5:1 | ab5:1.5 g5:.5 eb5:1 | f#5:1 a5:1 c6:1 | b5:2 g5:1 | eb5:1 g5:1 c6:1 | c6:1.5 bb5:.5 g5:1 | ab5:1 eb5:1 c5:1 | ab4:1 c5:1 f5:1 | eb5:1.5 d5:.5 c5:1 | b4:1 d5:1 g5:1 | c5:3 | r:3', 16, f=.84)
    o.voz(['trombon', ('tuba', -12, -2)], 'c3:1 c3:.5 c3:.5 g3:1 | db3:1 db3:.5 db3:.5 ab3:1 | c3:1 c3:.5 c3:.5 g3:1 | db3:1 db3:.5 db3:.5 f3:1 | f3:1 ab3:1 c4:1 | ab3:1.5 g3:.5 f3:1 | g3:1 b3:1 d4:1 | b3:3', 32, f=.88)
    o.voz(['coro', ('trompa', 0, 0), ('violines', 12, -3)], 'eb5:3 | c5:3 | ab4:2 c5:1 | b4:3 | g4:2 c5:1 | eb5:3 | f5:2 c5:1 | d5:3', 40, f=.86, papel='mel')
    cuerdas(o, 'vals', 0, 48, 'c2', .78, 'c4', '0 2 1 2', .5)
    o.colchon('organo', 4, 'c3', 'eb4', 0, 48, bajo=True, f=.7, nv=3.5)
    o.colchon('coro', 4, 'g3', 'eb5', 8, 40, f=[(8, .55), (40, .82)])
    tropa(o, 'vals', 0, 48, .8)
    cae(o, 'campanon', 0, 16, 32, 40, f=.75, tono='c3', d=6, nv=0)
    cae(o, 'plato', 0, 16, 32, 40, f=.8, nv=-6)
    redobla(o, 16, 40, 48, nota='g2', negras=3, nv=-3)
    sube(o, 0, 16, 40, f=.5, nv=-5)
    return o


@pieza
def jefe_dragon():
    o = Obra('jefe_dragon', 150, 4, True, 2.0)
    o.armonia('Cm | Cm | Db | Cm | Ab | Fm | Db | G | Cm | Cm | Db | Cm | Ab | Fm | Db | G | Fm | Cm/Eb | Db | Ab/C | Bbm | Fm/Ab | Db | G | Cm | Db/C | Cm | Db/C | Ab | Db | G | G')
    A = 'c4:1.5 g3:.5 ab3:1 g3:1 | c4:1 eb4:1 db4:.5 c4:.5 g3:1 | f4:1.5 eb4:.5 db4:1 ab3:1 | c4:3 g3:1 | eb4:1.5 c4:.5 ab3:1 c4:1 | f4:1 ab4:1 g4:.5 f4:.5 c4:1 | db4:1 f4:1 ab4:1 f4:1 | g4:2 b3:2'
    o.voz(['trombon', ('trompa', 0, 0)], A, 0, f=.84)
    o.voz(['trompeta', ('trompa', 0, 0), ('violines', 0, -2)], A, 8, f=.86, oct_=12)
    o.voz(['violines', ('trompeta', 0, -2), ('trompa', -12, -2)], 'c5:1 f5:1 ab5:1.5 g5:.5 | g5:1 eb5:1 c5:2 | f5:1 db5:1 ab4:1 db5:1 | c5:1 eb5:1 ab5:2 | f5:1 db5:1 bb4:1 db5:1 | c5:1 ab4:1 f4:2 | db5:1 f5:1 ab5:1 f5:1 | d5:2 g5:2', 16, f=.84)
    o.voz(['trombon', ('tuba', -12, -2)], 'c3:.5 c3:.25 c3:.25 g3:1 c3:.5 eb3:.5 c3:1 | db3:.5 db3:.25 db3:.25 ab3:1 db3:.5 f3:.5 db3:1 | c3:.5 c3:.25 c3:.25 g3:1 c3:.5 eb3:.5 c3:1 | db3:.5 db3:.25 db3:.25 ab3:1 f3:1 ab3:1 | ab3:1.5 eb3:.5 c4:2 | db4:1.5 ab3:.5 f3:2 | g3:1 b3:1 d4:1 b3:1 | g3:4', 24, f=.88)
    cuerdas(o, '1!:.5 1_:.25 1_:.25 1:.5 1+1:.5 1:.5 5:.5 1:.5 1+1_:.5', 0, 8, 'c2', .78, 'c4')
    cuerdas(o, 'corre', 8, 24, 'c2', .8, 'c4')
    cuerdas(o, 'quiebra', 24, 32, 'c2', .86, 'c4', None)
    o.colchon('coro', 4, 'g3', 'eb5', 0, 32, corte='0-.7 1-.7 2-1.7', f=[(0, .55), (32, .85)], nv=1)
    o.colchon('metales', 3, 'c3', 'c4', 8, 24, corte='0-.4 1.5-.4 3-.4', f=.62, nv=-3)
    tropa(o, 'carga', 0, 24, .84)
    tropa(o, 'hacha', 24, 32, .88)
    cae(o, 'plato', 0, 8, 16, 24, f=.85, nv=-5)
    redobla(o, 8, 24, 32, nota='c3', negras=4, nv=-2)
    sube(o, 0, 8, 16, f=.55, nv=-4)
    return o


@pieza
def jefe_eclipse():
    o = Obra('jefe_eclipse', 148, 3.5, True, 3.0)
    o.armonia('Am | Am | Fm | Fm | C#m | C#m | E | E | Am | Am | Fm | Fm | C#m | C#m | E | E | Am | C | Fm | Ab | C#m | A | F | E | Am | Bb/A | Am | Bb/A | Fm | C#m | E | E | Am | Am | Fm | Fm | C#m | C#m | E | E')
    M = 'e5:2 c5:1.5 | b4:1 c5:.5 a4:2 | c5:2 ab4:1.5 | g4:1 ab4:.5 f4:2 | g#4:2 e4:1.5 | d#4:1 e4:.5 c#4:2 | e4:1 g#4:.5 b4:2 | b4:1.5 g#4:2'
    o.voz(['violines', ('oohs', 0, 0)], M, 0, f=.76)
    o.voz(['trompa', ('trompeta', 0, -1), ('trombon', -12, -2)], M, 8, f=.86)
    o.voz(['violines', ('trompeta', 0, -2), ('coro', 0, -2)], 'a4:1 c5:.5 e5:2 | g5:1.5 e5:1 c5:1 | c5:1 f5:.5 ab5:2 | eb5:1.5 c5:1 ab4:1 | g#4:1 c#5:.5 e5:2 | c#5:1.5 b4:.5 a4:1.5 | a4:1 c5:.5 f5:2 | e5:1.5 g#4:2', 16, f=.84)
    o.voz(['trombon', ('tuba', -12, -2)], 'a2:.5 a2:.5 e3:1 a2:.5 c3:1 | bb2:.5 bb2:.5 f3:1 bb2:.5 d3:1 | a2:.5 a2:.5 e3:1 a2:.5 c3:1 | bb2:.5 bb2:.5 f3:1 d3:1.5 | f3:1.5 ab3:2 | c#3:1.5 g#3:2 | e3:1 g#3:1 b3:1.5 | e3:3.5', 24, f=.88)
    o.voz(['trompeta', ('violines', 12, -4), ('coro', 0, -1), ('trompa', 0, 0)], M, 32, f=.88)
    cuerdas(o, 'siete', 0, 40, 'a1', .8, 'a3', '0 2 1 2 3 2 1', .25)
    o.arpegio('celesta', '4 6 5 7 8', .5, 'a3', 0, 40, f=.42, nv=-3)
    o.colchon('coro', 4, 'g#3', 'e5', 0, 40, f=[(0, .5), (24, .75), (40, .85)], nv=1.5)
    o.colchon('metalico', 2, 'e4', 'e5', f=.4)
    tropa(o, 'siete', 0, 40, .82)
    cae(o, 'plato', 0, 8, 16, 24, 32, f=.8, nv=-6)
    redobla(o, 8, 32, 40, nota='a2', negras=3, nv=-3)
    sube(o, 0, 8, 16, 32, f=.5, nv=-5)
    return o


@pieza
def jefe_dragon_infernal():
    o = Obra('jefe_dragon_infernal', 164, 4, True, 2.2)
    o.armonia('Cm | Cm | Db/C | Cm | Cm | Eb | Db | G | Cm | Ab | Fm | G | Cm | Eb | Db | G | Ab | Bb | Gm | Cm | Fm | Cm/Eb | Db | G | Cm | Db/C | Cm | Db/C | Fm | Ab | Db | G | C#m | A | F#m | G# | C#m | E | D | G# | Cm | Ab | Fm | G | Cm | Eb | Db | G')
    A = 'c4:1.5 g4:.5 ab4:1.5 g4:.5 | eb4:1 f4:.5 eb4:.5 c4:2 | f4:1.5 ab4:.5 db5:1.5 c5:.5 | c5:1 g4:1 eb4:2 | c5:1.5 bb4:.5 ab4:1 g4:1 | bb4:1.5 g4:.5 eb4:2 | ab4:1 f4:1 db4:1 f4:1 | g4:2 b4:2'
    o.voz(['trombon', ('trompa', 0, 0), ('tuba', -12, -3)], A, 0, f=.86)
    o.voz(['trompeta', ('violines', 0, 0), ('trompa', -12, -1)], 'c5:1.5 g5:.5 ab5:1 g5:1 | eb5:1.5 c5:.5 ab4:2 | f5:1.5 ab5:.5 c6:1 ab5:1 | g5:2 b4:2 | c5:1.5 g5:.5 ab5:1 g5:1 | bb5:1.5 g5:.5 eb5:2 | ab5:1 f5:1 db5:1 f5:1 | d5:2 g5:2', 8, f=.86)
    o.voz(['violines', ('coro', 0, -1), ('trompa', -12, -1)], 'eb5:2 c5:2 | f5:2 d5:2 | d5:1 bb4:1 g4:2 | c5:1.5 d5:.5 eb5:2 | f5:1.5 g5:.5 ab5:2 | g5:1 eb5:1 c5:2 | db5:1 f5:1 ab5:1 f5:1 | d5:2 b4:2', 16, f=.84)
    o.voz(['trombon', ('tuba', -12, -2)], 'c3:.75 c3:.75 c3:.5 g3:1 c3:1 | db3:.75 db3:.75 db3:.5 ab3:1 f3:1 | c3:.75 c3:.75 c3:.5 g3:1 c3:1 | db3:.75 db3:.75 db3:.5 f3:1 ab3:1 | f3:1.5 c4:.5 ab3:2 | ab3:1.5 eb4:.5 c4:2 | db4:1 ab3:1 f3:1 ab3:1 | g3:4', 24, f=.9)
    o.voz(['trompeta', ('trompa', 0, 0), ('violines', 12, -4)], 'c#4:1.5 g#4:.5 a4:1.5 g#4:.5 | e4:1 c#4:1 a4:2 | f#4:1.5 a4:.5 c#5:1.5 a4:.5 | g#4:2 c5:2 | c#5:1.5 g#5:.5 a5:1 g#5:1 | b5:1.5 g#5:.5 e5:2 | a5:1 f#5:1 d5:1 f#5:1 | g#5:2 d#5:2', 32, f=.88)
    o.voz(['trompeta', ('coro', 0, 0), ('violines', 0, 0), ('trombon', -12, -1)], 'c5:1.5 g5:.5 ab5:1 g5:1 | eb5:1.5 c5:.5 ab4:2 | f5:1.5 ab5:.5 c6:1 ab5:1 | g5:2 b4:2 | c5:1.5 g5:.5 ab5:1 g5:1 | bb5:1.5 g5:.5 eb5:2 | ab5:1 f5:1 db5:1 f5:1 | d5:2 g5:2', 40, f=.9)
    cuerdas(o, 'llano', 0, 8, 'c2', .8, 'c4')
    cuerdas(o, 'corre', 8, 24, 'c2', .82, 'c4')
    cuerdas(o, 'quiebra', 24, 32, 'c2', .88, 'c4', None)
    cuerdas(o, 'corre', 32, 48, 'c2', .85, 'c4')
    o.colchon('coro', 4, 'g3', 'f5', 0, 48, corte='0-.8 1-.8 2-1.8', f=[(0, .6), (24, .8), (48, .88)], nv=1.5)
    o.colchon('metales', 3, 'c3', 'c4', 8, 48, corte='0-.4 1.5-.4 3-.4', f=.65, nv=-2.5)
    tropa(o, 'carga', 0, 24, .86)
    tropa(o, 'hacha', 24, 32, .9)
    tropa(o, 'carga', 32, 48, .9)
    cae(o, 'plato', 0, 8, 16, 24, 32, 40, f=.88, nv=-5)
    redobla(o, 8, 24, 32, 40, 48, nota='c3', negras=4, nv=-2)
    sube(o, 0, 8, 32, 40, f=.6, nv=-4)
    return o


@pieza
def jefe_mundial():
    o = Obra('jefe_mundial', 112, 4, True, 3.0)
    o.armonia('Dm | Dm | Bb/D | A | Dm | F | Gm | A | Dm | Bb | Gm | A | Dm | F | Gm A | Dm | Bb | F/A | Gm | Dm | Eb | Bb/D | Em7b5 | A | Dm | Eb/D | Dm | Eb/D | Bb | Gm | A | A')
    A = 'd4:1.5 a4:.5 bb4:1.5 a4:.5 | f4:1 e4:.5 f4:.5 d4:2 | d4:1.5 f4:.5 bb4:1.5 a4:.5 | c#5:2 a4:2 | d4:1.5 a4:.5 bb4:1 a4:1 | c5:1.5 a4:.5 f5:2 | d5:1 bb4:1 g4:1 bb4:1 | a4:4'
    o.voz(['trombon', ('trompa', 0, 1), ('tuba', -12, -3)], A, 0, f=.84)
    o.voz(['coro', ('violines', 12, -1), ('trompeta', 0, -1), ('trompa', 0, 0)], 'd4:1.5 a4:.5 bb4:1.5 a4:.5 | f4:1 g4:.5 a4:.5 bb4:1 d5:1 | g4:1.5 bb4:.5 d5:1.5 c5:.5 | c#5:1.5 d5:.5 e5:1 a4:1 | d4:1.5 a4:.5 bb4:1.5 a4:.5 | c5:1 a4:1 f5:1.5 e5:.5 | d5:1 bb4:1 c#5:1 e5:1 | d5:4', 8, f=.88, papel='mel')
    o.voz(['violines', ('trompa', -12, -1)], 'f5:2 d5:2 | c5:1.5 f5:.5 a5:2 | bb5:1.5 a5:.5 g5:1 d5:1 | f5:2 a4:2 | g5:1.5 f5:.5 eb5:2 | d5:1 f5:1 bb5:2 | g5:1 e5:1 bb4:1 d5:1 | c#5:2 e5:2', 16, f=.82)
    o.voz(['trombon', ('tuba', -12, -2), ('metales', 0, -2)], 'd3:1 d3:.5 a3:.5 d3:1 f3:1 | eb3:1 eb3:.5 bb3:.5 eb3:1 g3:1 | d3:1 d3:.5 a3:.5 d3:1 f3:1 | eb3:1 eb3:.5 bb3:.5 g3:1 bb3:1 | bb3:1.5 f3:.5 d4:2 | g3:1.5 bb3:.5 d4:2 | c#4:1 e4:1 a3:1 c#4:1 | a3:4', 24, f=.9)
    cuerdas(o, 'corre', 0, 24, 'd2', .8, 'd4')
    cuerdas(o, 'quiebra', 24, 32, 'd2', .88, 'd4', None)
    o.colchon('coro', 4, 'a3', 'f5', 0, 8, f=.6)
    o.colchon('coro', 4, 'a3', 'f5', 16, 32, f=[(16, .7), (32, .9)], nv=2)
    o.colchon('organo', 4, 'd3', 'f4', 8, 32, bajo=True, f=.6, nv=1)
    o.colchon('metales', 3, 'd3', 'd4', 0, 24, corte='0-.6 2-.6', f=.62, nv=-3)
    tropa(o, 'hacha', 0, 32, .88)
    o.ritmo('bum', 'X...X.......X...', de=0, a=32, f=.9, nv=1)
    cae(o, 'plato', 0, 8, 16, 24, f=.9, nv=-5)
    cae(o, 'campanon', 0, 8, 24, f=.7, tono='d3', d=6, nv=-2)
    redobla(o, 8, 16, 32, negras=4, nv=-2)
    sube(o, 0, 8, 16, f=.6, nv=-4)
    return o


@pieza
def jefe_gremio():
    o = Obra('jefe_gremio', 128, 4, True, 2.2)
    o.armonia('Em | C | G | D | Em | C | Am | B | Em | C | G | D | Em | C | Am | B | C | D | G | Em | Am | Em/G | F#m7b5 | B | Em | D | C | B | Em | D | C B | Em')
    A = 'e4:1 e4:.5 f#4:.5 g4:1 b4:1 | c5:1.5 b4:.5 g4:2 | b4:1 b4:.5 c5:.5 d5:1 b4:1 | a4:1.5 f#4:.5 d4:2 | e4:1 e4:.5 f#4:.5 g4:1 b4:1 | e5:1.5 d5:.5 c5:2 | c5:1 a4:1 e5:1 c5:1 | b4:2 d#5:2'
    o.voz(['trompa', ('trombon', -12, -2)], A, 0, f=.82)
    o.voz(['trompeta', ('trompa', 0, 0), ('violines', 0, -1), ('coro', 0, -3)], A, 8, f=.86)
    o.voz(['violines', ('trompa', -12, -1)], 'g5:1.5 e5:.5 c5:2 | f#5:1.5 a5:.5 d5:2 | b4:1 d5:1 g5:2 | g5:1 f#5:.5 e5:.5 b4:2 | c5:1.5 e5:.5 a5:2 | g5:1 b4:1 e5:2 | e5:1 c5:1 a5:1 c5:1 | b4:2 f#5:2', 16, f=.82)
    o.voz(['trompeta', ('trombon', -12, -1), ('coro', 0, -1), ('violines', 0, -2)], 'e5:1.5 b4:.5 g4:1 b4:1 | f#5:1.5 d5:.5 a4:2 | g5:1.5 e5:.5 c5:1 e5:1 | d#5:1 f#5:1 b4:2 | e5:1.5 b4:.5 g5:2 | a5:1.5 f#5:.5 d5:2 | g5:1 e5:1 f#5:1 d#5:1 | e5:4', 24, f=.88)
    cuerdas(o, 'llano', 0, 16, 'e2', .78, 'e4')
    cuerdas(o, 'corre', 16, 32, 'e2', .8, 'e4')
    o.colchon('coro', 4, 'b3', 'g5', 16, 32, f=.75, nv=1)
    o.colchon('metales', 3, 'e3', 'e4', 8, 32, corte='0-.4 .75-.4 1.5-.4 2-.8', f=.62, nv=-2.5)
    tropa(o, 'marcha', 0, 16, .84)
    tropa(o, 'carga', 16, 32, .86)
    o.ritmo('caja', 'x.xxx.x.x.xxx.xx', de=0, a=32, f=.55, nv=-8)
    cae(o, 'plato', 0, 8, 16, 24, f=.85, nv=-6)
    redobla(o, 8, 16, 32, nota='e2', negras=4, nv=-2)
    sube(o, 0, 16, f=.55, nv=-4)
    return o


@pieza
def jefe_evento():
    o = Obra('jefe_evento', 146, 4, True, 1.9)
    o.armonia('Gm | Gm | D | Gm | Eb | Cm | Am7b5 | D | Gm | F | Eb | D | Gm | Bb | Cm | D | Eb | F | Dm | Gm | Cm | Gm/Bb | A7 | D | Gm | Ab/G | Gm | Ab/G | Eb | Cm | D | D')
    A = 'g4:.5 a4:.5 bb4:.5 c5:.5 d5:1 g4:1 | eb5:.5 d5:.5 c5:.5 bb4:.5 d5:2 | f#4:.5 a4:.5 d5:.5 c5:.5 a4:1 f#4:1 | g4:2 r:2 | g4:.5 bb4:.5 eb5:.5 g5:.5 f5:1 eb5:1 | eb5:.5 d5:.5 c5:.5 g4:.5 c5:2 | c5:.5 eb5:.5 a4:.5 c5:.5 g5:1 eb5:1 | d5:2 f#4:2'
    o.voz(['pizz', ('xilofono', 0, 0), ('clarinete', 0, -1)], A, 0, f=.84, papel='mel')
    o.voz(['violines', ('trompa', -12, -1), ('trompeta', 0, -3)], 'bb4:1.5 d5:.5 g5:1 bb5:1 | a5:1.5 g5:.5 f5:2 | g5:1.5 f5:.5 eb5:1 bb4:1 | d5:1 f#5:1 a5:2 | g5:1.5 a5:.5 bb5:1 g5:1 | f5:1.5 d5:.5 bb4:2 | c5:1 eb5:1 g5:1 eb5:1 | d5:2 a5:2', 8, f=.84)
    o.voz(['oboe', ('violines', 0, 0)], 'eb5:1.5 g5:.5 bb5:2 | a5:1 f5:1 c5:2 | d5:1.5 f5:.5 a5:2 | bb5:1 a5:.5 g5:.5 d5:2 | eb5:1 c5:1 g5:2 | g5:1 d5:1 bb4:2 | c#5:1 e5:1 g5:1 a5:1 | f#5:2 d5:2', 16, f=.8)
    o.voz(['trombon', ('fagot', 0, 0), ('tuba', -12, -3)], 'g3:.5 r:.5 g3:.5 bb3:.5 d4:1 g3:1 | ab3:.5 r:.5 ab3:.5 c4:.5 eb4:1 ab3:1 | g3:.5 r:.5 g3:.5 bb3:.5 d4:1 g3:1 | ab3:.5 r:.5 c4:.5 ab3:.5 eb3:2 | eb3:1.5 bb3:.5 g3:2 | c4:1.5 g3:.5 eb3:2 | d3:1 f#3:1 a3:1 c4:1 | d4:4', 24, f=.86)
    cuerdas(o, 'llano', 0, 24, 'g2', .74, 'g3')
    cuerdas(o, 'quiebra', 24, 32, 'g2', .82, 'g3', None)
    o.arpegio('clave', '0 2 3 4 5 4 3 2', .25, 'g3', 0, 32, f=.6, nv=1)
    o.colchon('coro', 4, 'g3', 'eb5', 8, 32, f=[(8, .5), (32, .8)])
    tropa(o, 'marcha', 0, 32, .8)
    o.ritmo('bloque', 'x..x..x.x..x..x.', de=0, a=16, f=.5, nv=-11)
    cae(o, 'plato', 0, 8, 16, 24, f=.8, nv=-6)
    redobla(o, 8, 32, nota='g2', negras=2, nv=-3)
    sube(o, 0, 8, f=.5, nv=-5)
    return o


@pieza
def jefe_secreto():
    o = Obra('jefe_secreto', 136, 5, True, 2.6)
    o.armonia('Bm | C/B | Bm | C/B | Em | Bm | C | F# | Bm | C/B | Bm | C/B | Em | Bm | C | F# | G | D/F# | Em | Bm/D | C | G/B | C#m7b5 | F# | Bm | C/B | Bm | F#')
    A = 'b3:1.5 f#4:1.5 e4:1 d4:1 | c4:1.5 g4:1.5 f#4:1 e4:1 | d4:1.5 f#4:1.5 b4:1 a4:1 | g4:3 e4:2 | e4:1.5 g4:1.5 b4:1 e5:1 | d5:1.5 b4:1.5 f#4:2 | g4:1.5 e4:1.5 c5:1 b4:1 | a#4:3 c#5:2'
    o.voz(['corno', ('viola', 0, 0), ('trompa', 0, -2)], A, 0, f=.8)
    o.voz(['violines', ('trompa', 0, -1), ('trombon', -12, -2)], A, 8, f=.86, oct_=12)
    o.voz(['violin', ('flauta', 0, -1), ('oohs', 0, -2)], 'b5:1.5 g5:1.5 d5:2 | a5:1.5 f#5:1.5 d5:2 | g5:1.5 e5:1.5 b4:2 | f#5:3 d5:2 | e5:1.5 g5:1.5 c6:1 b5:1 | b5:1.5 g5:1.5 d5:2 | b5:1.5 g5:1.5 e5:1 c#5:1 | a#4:2 c#5:1 f#5:2', 16, f=.78)
    o.voz(['trombon', ('tuba', -12, -2), ('trompa', 0, 0)], 'b2:1.5 f#3:1.5 d3:1 b2:1 | c3:1.5 g3:1.5 e3:1 c3:1 | b2:1.5 f#3:1.5 b3:1 d4:1 | c#4:3 a#3:2', 24, f=.88)
    cuerdas(o, 'cinco', 0, 28, 'b1', .78, 'b3', '0 2 1 3 2', .25)
    o.arpegio('celesta', '4 6 7 5 8', .5, 'b3', 0, 28, f=.45, nv=-2)
    o.arpegio('dulcimer', '0 3 2 4 3', .5, 'b3', 8, 28, f=.45, nv=-3)
    o.colchon('coro', 4, 'b3', 'g5', 8, 28, f=[(8, .55), (28, .82)], nv=1)
    o.colchon('halo', 2, 'f#4', 'f#5', 0, 28, f=.4)
    tropa(o, 'cinco', 0, 28, .8)
    cae(o, 'plato', 0, 8, 16, 24, f=.8, nv=-6)
    cae(o, 'campanas', 0, 8, 16, f=.5, tono='b3', d=4, nv=-3)
    redobla(o, 8, 24, 28, nota='b2', negras=3, nv=-3)
    sube(o, 0, 8, 16, f=.5, nv=-5)
    return o


@pieza
def jefe_secreto_triste():
    o = Obra('jefe_secreto_triste', 112, 3, True, 3.2)
    o.armonia('Fm | Fm/Eb | Db | Ab/C | Bbm | Fm/Ab | Gm7b5 | C | Fm | Fm/Eb | Db | Ab/C | Bbm | C7 | Fm | Fm | Ab | Eb/G | Fm | Db | Ab/C | Bbm | Gm7b5 | C | Fm | Cm/Eb | Db | Ab | Bbm | Fm/C | C7 | Fm | Db | Eb | Cm | Fm | Bbm | Ab/C | Gm7b5 | C')
    A = 'c5:2 ab4:1 | c5:1.5 db5:.5 c5:1 | f5:2 eb5:1 | eb5:1 c5:1 ab4:1 | db5:1.5 c5:.5 bb4:1 | c5:1 ab4:1 f4:1 | g4:1 bb4:1 db5:1 | c5:3'
    o.voz('violin', A, 0, f=.68)
    o.voz(['violin', ('oboe', 0, -2)], 'c5:2 ab4:1 | c5:1.5 db5:.5 c5:1 | f5:2 ab5:1 | ab5:1 eb5:1 c5:1 | db5:1 f5:1 bb5:1 | bb5:1 g5:1 e5:1 | f5:3 | r:1 c5:1 f5:1', 8, f=.72)
    o.voz(['violines', ('trompa', -12, 0)], 'ab5:2 eb5:1 | g5:1.5 f5:.5 eb5:1 | f5:1 c5:1 ab4:1 | db5:2 f5:1 | eb5:1 ab5:1 c6:1 | bb5:1.5 ab5:.5 f5:1 | g5:1 db5:1 bb4:1 | e5:2 c5:1', 16, f=.82)
    o.voz(['violines', ('trompeta', 0, -2), ('coro', 0, -1), ('trompa', -12, 0)], 'ab5:2 f5:1 | g5:1.5 eb5:.5 c5:1 | f5:2 ab5:1 | c6:1.5 ab5:.5 eb5:1 | db5:1 f5:1 bb5:1 | ab5:1.5 g5:.5 f5:1 | e5:1 g5:1 bb4:1 | ab4:2 c5:1', 24, f=.86)
    o.voz(['chelo', ('trompa', 0, -2)], 'ab3:2 f3:1 | bb3:2 g3:1 | g3:1 c4:1 eb4:1 | c4:2 ab3:1 | db4:1.5 c4:.5 bb3:1 | c4:1 eb4:1 ab4:1 | g4:1 db4:1 bb3:1 | c4:3', 32, f=.74)
    o.arpegio('piano', '0 2 3 4 3 2', .5, 'f2', 0, 40, f=.62, nv=3, larga_=1.2)
    o.motivo('contrabajo', 'b:3', 'c2', f=.6)
    o.motivo('chelos', '1!:.5 5:.5 3:.5 5:.5 1:.5 5:.5', 'f2', 16, 32, .8, f=.7)
    o.colchon('lentas', 4, 'f3', 'c5', 0, 40, f=[(0, .4), (16, .7), (32, .6), (40, .4)])
    o.colchon('coro', 4, 'ab3', 'f5', 16, 40, f=[(16, .5), (28, .8), (40, .4)], nv=1)
    o.ritmo('tambor', 'X.....x.x.x.', de=16, a=40, f=.66, nv=-2, relleno='X..x..x.x.xx')
    o.ritmo('bum', 'X...........', de=8, a=40, f=.7)
    o.ritmo('taiko', 'X..xx.x.x.x.', de=24, a=32, f=.7, tono='f2', nv=-2)
    cae(o, 'plato', 16, 24, f=.7, nv=-8)
    cae(o, 'campanas', 0, 32, f=.45, tono='f4', d=3, nv=-4)
    redobla(o, 16, 24, nota='c3', negras=3, nv=-4)
    sube(o, 16, 24, f=.5, nv=-6)
    return o


@pieza
def jefe_vharn():
    o = Obra('jefe_vharn', 120, 4, True, 3.0)
    o.armonia('Dm | Dm | C/D | Dm | Bb | C | Am | Dm | Dm | Dm | C/D | Dm | Bb | C | Gm | A | F | C/E | Dm | Bb | F | C | Gm | A | Dm | Eb/D | Dm | Eb/D | Bb | Gm | A | A | D | A/C# | Bm | G | D/F# | G | Asus4 | A')
    A = 'd3:1 a3:1 d4:1.5 c4:.5 | a3:1.5 f3:.5 d3:2 | e3:1 g3:1 c4:1.5 bb3:.5 | a3:3 d3:1 | bb3:1.5 c4:.5 d4:1 f4:1 | e4:1.5 c4:.5 g3:2 | c4:1 a3:1 e4:1 c4:1 | d4:4'
    o.voz(['trombon', ('trompa', 0, 0), ('tuba', -12, -3)], A, 0, f=.84)
    o.voz(['coro', ('trompa', 0, 0), ('trombon', -12, -1)], 'd4:1 a4:1 d5:1.5 c5:.5 | a4:1.5 f4:.5 d4:2 | e4:1 g4:1 c5:1.5 bb4:.5 | a4:3 d4:1 | bb4:1.5 c5:.5 d5:1 f5:1 | e5:1.5 c5:.5 g4:2 | bb4:1 d5:1 g5:1 bb4:1 | a4:2 c#5:2', 8, f=.86, papel='mel')
    o.voz(['violines', ('trompeta', 0, -2), ('trompa', -12, -1)], 'a4:1 c5:1 f5:1.5 g5:.5 | e5:1.5 d5:.5 c5:2 | f5:1 e5:.5 d5:.5 a5:1.5 g5:.5 | f5:1 d5:1 bb4:2 | a4:.5 bb4:.5 c5:1 f5:1 a5:1 | g5:1.5 f5:.5 e5:1 c5:1 | d5:1 bb4:1 g5:1 d5:1 | e5:2 c#5:2', 16, f=.84)
    o.voz(['trombon', ('tuba', -12, -2)], 'd3:1.5 d3:.5 a3:1 d3:1 | eb3:1.5 eb3:.5 bb3:1 g3:1 | d3:1.5 d3:.5 a3:1 d3:1 | eb3:1.5 eb3:.5 g3:1 bb3:1 | bb3:1.5 f3:.5 d4:2 | g3:1.5 bb3:.5 d4:2 | c#4:1 e4:1 a3:1 c#4:1 | a3:4', 24, f=.9)
    o.voz(['coro', ('trompeta', 0, -1), ('violines', 12, -2), ('trompa', 0, 0)], 'd4:1 a4:1 d5:1.5 e5:.5 | c#5:1.5 a4:.5 e4:2 | f#4:1 b4:1 d5:1.5 c#5:.5 | b4:3 d5:1 | f#5:1.5 e5:.5 d5:1 a4:1 | b4:1 d5:1 g5:2 | e5:2 d5:2 | c#5:4', 32, f=.88, papel='mel')
    cuerdas(o, 'quiebra', 0, 16, 'd2', .8, 'd4', None)
    cuerdas(o, 'corre', 16, 24, 'd2', .8, 'd4')
    cuerdas(o, 'quiebra', 24, 32, 'd2', .86, 'd4', None)
    cuerdas(o, 'corre', 32, 40, 'd2', .84, 'd4')
    o.colchon('organo', 4, 'd3', 'f4', 8, 40, bajo=True, f=.62, nv=1)
    o.colchon('coro', 4, 'a3', 'f5', 16, 32, f=.75, nv=1)
    o.ritmo('yunque', 'X...x...X...x.x.', de=0, a=40, f=.85, nv=1, relleno='X...x...X.x.x.x.')
    tropa(o, 'hacha', 0, 40, .86)
    cae(o, 'plato', 0, 8, 16, 24, 32, f=.85, nv=-6)
    cae(o, 'campanon', 0, 8, 24, 32, f=.7, tono='d3', d=6, nv=-2)
    redobla(o, 8, 16, 32, 40, negras=4, nv=-2)
    sube(o, 0, 8, 16, 32, f=.55, nv=-4)
    return o


@pieza
def jefe_final():
    o = Obra('jefe_final', 156, 4, True, 3.0)
    o.armonia('Dm | Dm | Bb/D | A | Dm | Fm | Bbm | A | Dm | C | Bb | A | Dm | F | Gm | A | Bb | C | Am | Dm | Gm | Dm/F | Em7b5 | A')
    o.armonia('Dm | Bbm | F#m | Bbm | Dm | Bbm | Gm | A | Dm | Eb/D | Dm | Eb/D | Bb | Gm | A | A | Dm | Bb | F | C | Gm | Dm/F | Bb C | Dm | D | Bb | Gm | D | Eb | Cm | Asus4 | A')
    A = 'd4:1.5 a4:.5 bb4:1.5 a4:.5 | f4:1 e4:.5 f4:.5 d4:2 | d5:1.5 c5:.5 bb4:1 f4:1 | e4:1 a4:1 c#5:2 | d5:1.5 a4:.5 f4:1 d4:1 | f4:1 ab4:1 c5:2 | db5:1.5 c5:.5 bb4:1 f4:1 | a4:2 c#5:2'
    o.voz(['trombon', ('trompa', 0, 0), ('tuba', -12, -3)], A, 0, f=.86)
    B = 'd5:1.5 a5:.5 bb5:1 a5:1 | g5:1.5 e5:.5 c5:1 e5:1 | f5:1.5 d5:.5 bb4:1 d5:1 | c#5:1 e5:1 a4:2 | d5:1.5 a5:.5 bb5:1 a5:1 | c6:1.5 a5:.5 f5:1 a5:1 | bb5:1 g5:1 d5:1 g5:1 | a5:2 e5:2'
    o.voz(['trompeta', ('violines', 0, 0), ('trompa', -12, 0)], B, 8, f=.88)
    o.voz(['violines', ('coro', 0, 0), ('trompa', -12, 0)], 'f5:2 d5:2 | e5:2 g5:2 | e5:1 c5:1 a4:2 | f5:1.5 e5:.5 d5:2 | bb4:1 d5:1 g5:2 | f5:1 a5:1 d5:2 | e5:1 g5:1 bb5:1 g5:1 | a5:2 c#5:2', 16, f=.84)
    o.voz(['oohs', ('violin_l', 12, 0), ('celesta', 12, -2)], 'a4:3 f4:1 | f4:1 bb4:1 db5:2 | c#5:3 a4:1 | bb4:1 db5:1 f5:2 | f5:3 d5:1 | db5:1 bb4:1 f4:2 | g4:1 bb4:1 d5:2 | c#5:4', 24, f=.72, papel='mel')
    o.voz(['trombon', ('tuba', -12, -2), ('metales', 0, -2)], 'd3:1 r:.5 d3:.5 a3:1 d3:1 | eb3:1 r:.5 eb3:.5 bb3:1 g3:1 | d3:1 r:.5 d3:.5 a3:1 d3:1 | eb3:1 r:.5 eb3:.5 g3:1 bb3:1 | bb3:1.5 f3:.5 d3:2 | g3:1.5 d3:.5 bb3:2 | a3:1 c#4:1 e4:1 c#4:1 | a3:4', 32, f=.9)
    o.voz(['trompeta', ('coro', 0, 1), ('violines', 12, -3), ('trompa', 0, 0)], 'd4:1.5 a4:.5 bb4:1.5 a4:.5 | d5:1.5 c5:.5 bb4:2 | c5:1.5 a4:.5 f5:1.5 e5:.5 | e5:1 c5:1 g4:2 | g4:1.5 d5:.5 bb4:1 g4:1 | f4:1 a4:1 d5:2 | d5:1 f5:1 e5:1 g5:1 | f5:2 d5:2', 40, f=.9)
    o.voz(['coro', ('trompeta', 0, 0), ('violines', 12, -2), ('trombon', -12, -1)], 'd4:1.5 a4:.5 b4:1.5 a4:.5 | bb4:1.5 d5:.5 f5:2 | g5:1.5 d5:.5 bb4:1 g4:1 | f#4:1 a4:1 d5:2 | eb5:1.5 bb4:.5 g4:2 | g5:1.5 eb5:.5 c5:2 | e5:2 d5:2 | c#5:4', 48, f=.92, papel='mel')
    cuerdas(o, 'llano', 0, 8, 'd2', .82, 'd4')
    cuerdas(o, 'corre', 8, 24, 'd2', .82, 'd4')
    cuerdas(o, 'quiebra', 32, 40, 'd2', .88, 'd4', None)
    cuerdas(o, 'corre', 40, 56, 'd2', .86, 'd4')
    o.motivo('contrabajo', 'b:4', 'd2', 24, 32, f=.6)
    o.arpegio('arpa', '0 2 4 5 7 5 4 2', .5, 'd3', 24, 32, f=.6)
    o.arpegio('celesta', '4 6 5 7 8', .5, 'd4', 24, 32, f=.45, nv=-3)
    o.colchon('organo', 4, 'd3', 'f4', 0, 24, bajo=True, f=.66, nv=2)
    o.colchon('organo', 4, 'd3', 'f4', 32, 56, bajo=True, f=.74, nv=2.5)
    o.colchon('coro', 4, 'a3', 'f5', 0, 24, f=[(0, .6), (24, .8)], nv=1.5)
    o.colchon('lentas', 4, 'd3', 'a4', 24, 32, f=.6)
    o.colchon('coro', 4, 'a3', 'f5', 32, 48, f=.85, nv=1.5)
    o.colchon('metales', 3, 'd3', 'd4', 8, 24, corte='0-.4 1.5-.4 3-.4', f=.65, nv=-2.5)
    o.colchon('metales', 3, 'd3', 'd4', 40, 56, corte='0-.4 1.5-.4 3-.4', f=.7, nv=-2)
    tropa(o, 'carga', 0, 24, .86)
    o.ritmo('corazon', 'X..o....X..o....', de=24, a=32, f=.7, nv=-1)
    tropa(o, 'hacha', 32, 40, .9)
    tropa(o, 'carga', 40, 56, .92)
    cae(o, 'plato', 0, 8, 16, 32, 40, 48, f=.9, nv=-5)
    cae(o, 'campanon', 0, 24, 32, 48, f=.75, tono='d3', d=6, nv=-1)
    redobla(o, 8, 32, 40, 48, 56, negras=4, nv=-2)
    sube(o, 0, 8, 32, 40, 48, f=.6, nv=-4)
    return o


def hazla(n):
    return n, guarda(PIEZAS[n]())


if __name__ == '__main__':
    a = sys.argv[1:]
    j = int(a[a.index('-j') + 1]) if '-j' in a else 3
    l = [x for i, x in enumerate(a) if x != '-j' and (i == 0 or a[i - 1] != '-j')] or list(PIEZAS)
    l = [n for n in PIEZAS if any(n == x or (x.endswith('*') and n.startswith(x[:-1])) for x in l)]
    t = time.time()
    if j > 1 and len(l) > 1:
        from multiprocessing import Pool
        with Pool(j) as p:
            r = p.map(hazla, l, chunksize=1)
    else:
        r = [hazla(n) for n in l]
    print(f'{len(r)} piezas · {sum(x[1] for x in r) / 1e6:.1f} MB · {time.time() - t:.0f} s')
