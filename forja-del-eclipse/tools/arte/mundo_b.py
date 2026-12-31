"""Interiores de mazmorra y objetos comunes del mundo: cofres, altares, puertas, trampas y piezas de los secretos."""
from mundo import *


def vela(m, c, r, h, ce, fu=True):
    c = np.asarray(c, float)
    m.parte(ce, k=.004).cil(c, c + v3(0, h, 0), r, r * .92, r * .2).tubo(c + v3(r * .8, h * .95, 0), c + v3(r * 1.1, h * .7, 0), c + v3(r * 1.0, h * .45, 0), r * .24, r * .16)
    if fu:
        m.parte(luz('#ffd27a', 1.), k=0).tubo(c + v3(0, h, 0), c + v3(r * .2, h + r * 1.2, 0), c + v3(0, h + r * 3.2, 0), r * .42, .001)


def libro(m, c, h, mt, R=None):
    R = np.eye(3) if R is None else R
    c = np.asarray(c, float)
    m.parte(mt, k=.0).caja(c, h, .004, R)
    m.parte(mat('lino', '#d8cba4', frec=1.4)).caja(c + R @ v3(h[0] * .12, 0, 0), (h[0] * .94, h[1] * .72, h[2] * .94), .001, R)


def yunque_(m, mt, y=0., t=1., tocon=None):
    p = m.parte(mt, k=.02 * t)
    o = v3(0, y, 0)
    p.caja(o + v3(0, .07, 0) * t, v3(.24, .07, .17) * t, .02 * t, tx=-.12, tz=-.1).caja(o + v3(0, .22, 0) * t, v3(.12, .13, .10) * t, .02 * t).caja(o + v3(-.02, .42, 0) * t, v3(.32, .09, .15) * t, .015 * t).caps(o + v3(.28, .44, 0) * t, o + v3(.66, .47, 0) * t, .095 * t, .012 * t)
    return p


def sarcofago(m, mt, bo, tapa=True, giro=0):
    p = m.parte(mt)
    p.caja((0, .06, 0), (.62, .10, 1.18), .02).caja((0, .42, 0), (.50, .36, 1.05), .02)
    for x in (-1, 1):
        for i in range(3):
            p.caja((.50 * x, .42, -.66 + .66 * i), (.03, .24, .22), .01, op='-')
    q = m.parte(mt, k=.02)
    R = rot(y=giro)
    c = v3(.12 if giro else 0, .84, 0)
    q.caja(c, (.56, .09, 1.12), .03, R)
    if tapa:
        q.caps(c + R @ v3(0, .10, -.55), c + R @ v3(0, .10, .35), .17, .20).elipse(c + R @ v3(0, .14, .66), (.13, .12, .16), R).caps(c + R @ v3(.20, .12, .3), c + R @ v3(.05, .22, .05), .06, .05).caps(c + R @ v3(-.20, .12, .3), c + R @ v3(-.05, .22, .05), .06, .05)
        m.parte(bo, k=.004).caja(c + R @ v3(0, .28, -.14), (.028, .02, .46), .004, R).caja(c + R @ v3(0, .28, .22), (.13, .02, .03), .004, R)


# ───────────────────────── mazmorras ─────────────────────────
def cueva():
    K = Kit(21)
    ro, r2 = mat('roca', '#77746e', esc=1.2, luz='#aba89e'), mat('roca', '#605e5a', luz='#93908a')
    ma, hu, sd = mat('madera', '#6a523a', sucio=1), mat('hueso', '#cfc3a4'), mat('venda', '#d8dcd8', luz='#ffffff')
    al = np.random.default_rng(1)
    m = K('estalagmita_a', 'bloque', 300, 4, .8, r=1., peso=3)
    p = m.parte(ro, k=.14)
    for x, z, h, r in ((0, 0, 3.0, .62), (.55, .25, 1.6, .38), (-.42, .40, 1.2, .34), (.1, -.52, 1.9, .40)):
        p.caps((x, -.1, z), (x + .06, h * .45, z), r, r * .55).caps((x + .06, h * .45, z), (x + .02, h, z + .04), r * .5, .04)
    m = K('estalagmita_b', 'bajo', 200, 2, .9, r=.6, peso=3)
    p = m.parte(ro, k=.08)
    for x, z, h, r in ((0, 0, 1.1, .32), (.35, .15, .6, .22), (-.28, .22, .75, .20)):
        p.caps((x, -.1, z), (x, h * .5, z), r, r * .5).caps((x, h * .5, z), (x, h, z), r * .45, .03)
    m = K('roca_a', 'bajo', 180, 2, .9, r=.6, peso=2)
    roca(m, r2, .6, .75, 4, 2)
    m = K('risco_a', 'bloque', 320, 3, .8, r=1.2, peso=3)
    roca(m, ro, 1.15, 1.35, 7, 3, None, afil=.3)
    m = K('huevos', 'bajo', 260, 1.6, 1.1, r=.5, peso=.8)
    m.parte(mat('piel', '#d8d2bc', frec=.4, luz='#ffffff'), k=.0).elipse((0, .30, 0), (.24, .32, .24)).elipse((.32, .22, .12), (.18, .24, .18)).elipse((-.26, .20, .20), (.17, .22, .17)).elipse((.05, .20, -.30), (.17, .22, .17))
    m.parte(sd, k=.03).elipse((0, 0, 0), (.62, .10, .55)).tubo((.5, .02, .1), (.3, .3, .3), (-.1, .45, .24), .03, .02).tubo((-.5, .02, .1), (-.2, .4, .3), (.1, .55, .15), .03, .02)
    m = K('huesos', 'suelto', 210, 1.4, 1.1, r=.4, peso=1.5)
    craneo(m, hu, (.0, .11, .1), .15, rot(x=-20, y=30))
    m.parte(hu).caps((-.4, .04, -.1), (.1, .05, -.3), .028).caps((.2, .04, -.2), (.5, .05, .2), .028).elipse((-.4, .04, -.1), .045).elipse((.5, .05, .2), .045)
    m = K('capullo', 'bajo', 240, 2.4, 1., r=.45, peso=.7)
    p = m.parte(sd, k=.05)
    p.elipse((0, .85, 0), (.34, .90, .32)).caps((0, 1.6, 0), (.05, 2.6, 0), .06, .02).tubo((.2, .3, 0), (.6, .2, .2), (.8, -.05, .3), .06, .02).tubo((-.2, .3, 0), (-.6, .2, .1), (-.8, -.05, -.2), .06, .02).elipse((0, 1.22, .24), (.12, .15, .10))
    m = K('antorcha', 'bajo', 240, 2, 1.1, r=.25, peso=.7, luz=[0, 1.65, 0, '#ffb45a', 5.])
    m.parte(ma, k=.01).caps((0, -.05, 0), (0, 1.0, 0), .05, .045).caps((.28, -.05, .16), (0, .75, 0), .035).caps((-.28, -.05, .16), (0, .75, 0), .035).caps((0, -.05, -.32), (0, .75, 0), .035)
    antorcha(m, (0, .95, 0), ma, mat('hierro', '#4a4440'), fuego())
    m = K('brillo', 'suelto', 180, 1.2, 1., r=.35, peso=1.2, luz=[0, .4, 0, '#7ad8ff', 2.6])
    cristales(m, mat('cristal', '#6ac8f0', emite=.35, cluz='#aef0ff'), (0, -.05, 0), .55, 7, 'cuerpo', None, semilla=3)
    return K


def cripta():
    K = Kit(22)
    pi, bo = talla('#6e6a72', luz='#a29eaa', sombra='#28262c'), mat('oro', '#a8843c', sucio=1)
    hu, ce, hi = mat('hueso', '#cfc5ae'), mat('piel', '#e8dcc0', frec=.3, luz='#fff8e4', rug=.5), mat('hierro', '#4a4650')
    m = K('sarcofago_a', 'bloque', 420, 2.4, .9, r=1.1, peso=1.5)
    sarcofago(m, pi, bo)
    m = K('sarcofago_b', 'bloque', 380, 2.4, .9, r=1.1, peso=1)
    sarcofago(m, pi, bo, True, 24)
    m = K('columna', 'bloque', 330, 3.4, r=.6, peso=2)
    columna(m, pi, .38, 3.2, False, None, 6)
    m = K('columna_rota', 'bajo', 280, 2.4, r=.8, peso=1.2)
    columna(m, pi, .38, 3.0, True, None, 6, 4)
    m = K('estatua', 'bloque', 520, 3.2, r=.7, peso=1)
    estatua(m, pi, 2.7, 'espada', 'capucha')
    m = K('urna', 'bajo', 220, 1.2, 1.1, r=.32, peso=1.5)
    p = m.parte(mat('piel', '#7a6a5e', frec=.6, rug=.7, luz='#b0a090'), k=.03)
    p.cil((0, -.02, 0), (0, .10, 0), .16, .12, .02).elipse((0, .42, 0), (.25, .32, .25)).cil((0, .66, 0), (0, .78, 0), .13, .18, .02).elipse((0, .84, 0), (.17, .08, .17)).elipse((0, .94, 0), .045)
    m.parte(bo).toro((0, .46, 0), .252, .016).toro((0, .30, 0), .222, .012)
    m = K('osario', 'bloque', 420, 2.2, 1., r=.9, peso=1.2)
    p = m.parte(hu, k=.0)
    al = np.random.default_rng(2)
    for i in range(9):
        f = i * 2.4
        q = .52 * np.sqrt(i / 9)
        craneo(m, hu, (np.cos(f) * q, .16 + (.42 - q * .55), np.sin(f) * q), .15, rot(x=-10, y=i * 77))
    m.parte(hu.de(color='#a89c84'), k=.03).elipse((0, .10, 0), (.78, .28, .72))
    m = K('candelabro', 'bajo', 300, 2, 1.1, r=.35, peso=1.2, luz=[0, 1.75, 0, '#ffd27a', 5.])
    p = m.parte(hi, k=.006)
    p.cil((0, -.02, 0), (0, .06, 0), .24, .14, .02).caps((0, .05, 0), (0, 1.35, 0), .035, .03).toro((0, .7, 0), .05, .016)
    for i in range(4):
        d = v3(np.cos(i * 1.571), 0, np.sin(i * 1.571))
        p.tubo((0, 1.05, 0), d * .30 + v3(0, 1.0, 0), d * .30 + v3(0, 1.32, 0), .024, .020)
        p.cil(d * .30 + v3(0, 1.31, 0), d * .30 + v3(0, 1.34, 0), .06)
        vela(m, d * .30 + v3(0, 1.34, 0), .034, .16 + .05 * (i % 2), ce)
    vela(m, (0, 1.36, 0), .040, .24, ce)
    m = K('velas', 'suelto', 220, 1.2, 1.1, r=.35, peso=1.5, luz=[0, .5, 0, '#ffd27a', 2.6])
    for x, z, r, h in ((0, 0, .07, .34), (.17, .06, .055, .20), (-.13, .12, .06, .26), (.05, -.17, .05, .15), (-.12, -.10, .045, .12)):
        vela(m, (x, -.02, z), r, h, ce)
    m.parte(ce, k=.03).elipse((0, -.01, 0), (.26, .035, .24))
    m = K('reja', 'bajo', 280, 2.2, r=1., peso=.7)
    p = m.parte(hi, k=.003)
    for i in range(7):
        x = -.9 + .3 * i
        p.caps((x, -.05, 0), (x, 1.5, 0), .026).prisma(poli((.05, 0), (0, .16), esp=True), (x, 1.49, 0), .018, bisel=.8)
    p.caps((-1.05, 1.2, 0), (1.05, 1.2, 0), .028).caps((-1.05, .25, 0), (1.05, .25, 0), .028)
    return K


def forja():
    K = Kit(23)
    hi, br, pi = mat('hierro', '#5a524c', sucio=1), mat('oro', '#a07038', sucio=1), mat('sillar', '#5e5450', frec=.9, luz='#92837a', sombra='#221c1a')
    ma, la, fu = mat('madera', '#6a4e34', sucio=1), mat('lava', '#3a1c10', cluz='#ff8a2a', brillo=1.2), fuego()
    m = K('horno', 'bloque', 560, 3.4, r=1.3, peso=1, luz=[0, .8, 1.1, '#ff9a3a', 6.])
    p = m.parte(pi, k=.03)
    p.cil((0, -.05, 0), (0, 1.9, 0), 1.15, .95, .04).cil((0, 1.8, 0), (0, 3.0, 0), .55, .42, .03).caja((0, .75, 1.0), (.42, .45, .5), .20, op='-', mat=la)
    llama(m, fu, (0, .38, .82), .30, .70, 8, 2)
    m.parte(hi, k=.004).toro((0, 1.0, 0), 1.10, .05).toro((0, 1.75, 0), 1.0, .05).caja((0, .30, 1.10), (.55, .05, .16), .01)
    for x in (-.25, 0, .25):
        m.parte(hi).caps((x, .30, 1.02), (x, 1.12, .98), .025)
    m = K('yunque', 'bajo', 320, 1.6, 1.1, r=.5, peso=1.2)
    m.parte(ma, k=.01).cil((0, -.05, 0), (0, .50, 0), .34, .31, .03)
    m.parte(hi).toro((0, .36, 0), .33, .025)
    yunque_(m, hi, .50, 1.)
    m = K('crisol', 'bajo', 340, 2, 1., r=.7, peso=1, luz=[0, 1.1, 0, '#ff9a3a', 4.5])
    p = m.parte(hi, k=.01)
    p.cil((0, .30, 0), (0, 1.1, 0), .42, .62, .04).cil((0, .95, 0), (0, 1.3, 0), .54, .60, op='-')
    m.parte(la.de(emite=.7), k=0).cil((0, .90, 0), (0, 1.0, 0), .54)
    for x in (-1, 1):
        p.caja((.72 * x, .60, 0), (.07, .66, .12), .02).cil((.58 * x, .92, 0), (.84 * x, .92, 0), .08)
    p.caja((0, .04, 0), (.86, .07, .22), .02)
    m = K('engranaje', 'bloque', 460, 3, .9, r=1., peso=1)
    p = m.parte(br, k=.0)
    R = rot(x=0, z=0)
    p.cil((0, 1.15, -.12), (0, 1.15, .12), .92, None, .02).cil((0, 1.15, -.3), (0, 1.15, .3), .30, op='-')
    for i in range(5):
        f = i * 1.257 + .3
        p.elipse((np.cos(f) * .58, 1.15 + np.sin(f) * .58, 0), (.17, .17, .4), op='-')
    for i in range(12):
        f = i * .5236
        p.caja((np.cos(f) * 1.0, 1.15 + np.sin(f) * 1.0, 0), (.13, .11, .11), .015, rot(z=np.degrees(f)))
    m.parte(hi).cil((0, 1.15, -.42), (0, 1.15, .42), .15).caja((0, .5, -.36), (.18, .62, .07), .02).caja((0, .5, .36), (.18, .62, .07), .02)
    m = K('tuberia', 'bajo', 320, 2.4, .9, r=.8, peso=1)
    p = m.parte(br, k=.02)
    p.cil((-.9, .30, 0), (.4, .30, 0), .17).tubo((.4, .30, 0), (.78, .30, 0), (.78, .75, 0), .17, .17).cil((.78, .7, 0), (.78, 1.5, 0), .17)
    q = m.parte(hi)
    for A, B in (((-.92, .3, 0), (-.80, .3, 0)), ((-.2, .3, 0), (-.08, .3, 0)), ((.78, .80, 0), (.78, .90, 0)), ((.78, 1.44, 0), (.78, 1.54, 0))):
        q.cil(A, B, .23)
    q.toro((-.14, .62, 0), .16, .03).caps((-.14, .45, 0), (-.14, .62, 0), .03).caps((-.30, .62, 0), (.02, .62, 0), .02).caps((-.14, .62, -.16), (-.14, .62, .16), .02)
    m = K('barril', 'bajo', 240, 1.4, 1., r=.4, peso=1.4)
    p = m.parte(ma, k=.03)
    p.cil((0, 0, 0), (0, .48, 0), .30, .37, .01).cil((0, .46, 0), (0, .94, 0), .37, .30, .01)
    m.parte(hi).toro((0, .16, 0), .335, .022).toro((0, .78, 0), .335, .022).toro((0, .47, 0), .375, .018)
    m = K('caja', 'bajo', 170, 1.2, r=.45, peso=1.2)
    tablas(m, ma, (0, .36, 0), (.38, .36, .38), 4)
    m.parte(hi).caja((0, .70, 0), (.41, .04, .41), .01).caja((0, .04, 0), (.41, .04, .41), .01)
    m = K('lingotes', 'suelto', 220, 1.2, 1., r=.45, peso=1)
    p = m.parte(mat('oro', '#c8782e'))
    for x, y, z in ((-.22, .06, 0), (0, .06, 0), (.22, .06, 0), (-.11, .19, 0), (.11, .19, 0), (0, .32, 0)):
        p.caja((x, y, z), (.095, .058, .26), .01, tx=-.25, tz=-.1)
    m = K('armero', 'bajo', 380, 2, 1., r=.8, peso=.8)
    p = m.parte(ma)
    for x in (-.75, .75):
        p.caja((x, .62, 0), (.05, .66, .06), .01).caja((x, .02, 0), (.06, .05, .28), .01)
    p.caja((0, 1.05, 0), (.80, .045, .06), .01).caja((0, .34, 0), (.80, .045, .06), .01)
    for i, x in enumerate((-.45, -.15, .15, .45)):
        z = .07
        m.parte(mat('acero')).prisma(poli((.045, 0), (.04, .85), (0, 1.0), esp=True), (x, .42, z), .014, bisel=.6)
        m.parte(br, k=.004).caja((x, .42, z), (.11, .018, .02), .004).caps((x, .40, z), (x, .22, z), .018).elipse((x, .20, z), .028)
    m = K('brasero', 'bajo', 280, 1.8, 1.1, r=.4, peso=1, luz=[0, 1.2, 0, '#ff9a3a', 5.5])
    p = m.parte(hi, k=.004)
    for i in range(3):
        d = v3(np.cos(i * 2.094), 0, np.sin(i * 2.094))
        p.tubo(d * .40 - v3(0, .03, 0), d * .16 + v3(0, .45, 0), d * .32 + v3(0, .90, 0), .045, .035)
    p.cil((0, .72, 0), (0, 1.0, 0), .20, .40, .02).cil((0, .86, 0), (0, 1.2, 0), .30, .40, op='-')
    llama(m, fu, (0, .88, 0), .25, .70, 8, 4)
    return K


def templo():
    K = Kit(24)
    pi, bo = talla('#a8a08a', luz='#dcd4ba', sombra='#4a4436'), mat('oro', '#cfa040', sucio=.7)
    ag, fu = mat('hielo', '#4ab8c8', rug=.05, brillo=.35), fuego()
    m = K('columna', 'bloque', 360, 3.6, r=.6, peso=2.5)
    columna(m, pi, .38, 3.4, False, bo, 10)
    m = K('columna_rota', 'bajo', 280, 2.4, r=.8, peso=1.2)
    columna(m, pi, .38, 3.0, True, None, 10, 4)
    m = K('guardian', 'bloque', 560, 3.6, r=.8, peso=1.2)
    estatua(m, pi, 3.0, 'espada', 'yelmo')
    m.parte(bo).toro((0, 2.66, 0), .20, .025, (0, 1, .2))
    m = K('esfinge', 'bloque', 560, 3, r=1.2, peso=.7)
    p = m.parte(pi, k=.08)
    m.parte(pi).caja((0, .16, 0), (.62, .18, 1.25), .02)
    p.elipse((0, .72, -.35), (.42, .42, .85)).elipse((0, 1.0, .35), (.34, .50, .38)).elipse((0, 1.62, .48), (.21, .26, .22))
    for x in (-1, 1):
        p.caps((.28 * x, .45, .3), (.26 * x, .42, 1.05), .13, .12).elipse((.40 * x, .55, -.75), (.17, .28, .38))
    m.parte(bo, k=.01).prisma(poli((.34, -.62), (.38, -.1), (.22, .30), (0, .36), esp=True), (0, 1.62, .34), .06, bisel=.4)
    m = K('pila', 'bajo', 320, 2, 1., r=.7, peso=1, luz=[0, 1.1, 0, '#6ae8ff', 3.])
    p = m.parte(pi, k=.02)
    p.cil((0, -.05, 0), (0, .12, 0), .40, .34, .02).cil((0, .1, 0), (0, .62, 0), .16, .20, .02).cil((0, .58, 0), (0, .92, 0), .32, .68, .03).cil((0, .80, 0), (0, 1.1, 0), .58, .62, op='-')
    m.parte(ag.de(emite=.3, cluz='#8af0ff'), k=0).cil((0, .74, 0), (0, .84, 0), .60)
    m.parte(bo).toro((0, .91, 0), .66, .028)
    m = K('obelisco', 'bloque', 280, 3.8, r=.6, peso=1, luz=[0, 2.6, .3, '#ffd27a', 3.5])
    m.parte(pi).caja((0, .14, 0), (.52, .18, .52), .02).caja((0, 1.75, 0), (.30, 1.55, .30), .01, tx=-.35, tz=-.35).cil((0, 3.28, 0), (0, 3.62, 0), .27, .01)
    m.parte(luz('#ffd27a', .9)).prisma(EMBLEMAS['sol'](.17), (0, 2.6, .235), .02).prisma(EMBLEMAS['rombo'](.12), (0, 2.1, .255), .02).prisma(EMBLEMAS['luna'](.13), (0, 1.6, .275), .02)
    m = K('astrolabio', 'bajo', 420, 2.4, 1., r=.7, peso=.8, luz=[0, 1.4, 0, '#ffd27a', 3.])
    m.parte(pi).cil((0, -.05, 0), (0, .4, 0), .42, .28, .03)
    b = m.parte(bo, k=.0)
    b.cil((0, .35, 0), (0, .85, 0), .05).toro((0, 1.45, 0), .62, .030, (0, 0, 1)).toro((0, 1.45, 0), .56, .026, (1, .2, .4)).toro((0, 1.45, 0), .50, .026, (.2, 1, -.3)).caps((-.5, .95, 0), (.5, 1.95, 0), .018)
    m.parte(luz('#ffcf6a', .9)).elipse((0, 1.45, 0), .15)
    m = K('losa', 'suelto', 130, 1.8, .9, r=.8, peso=1.5)
    m.parte(pi).caja((0, .05, 0), (.55, .08, .42), .02, rot(y=12, z=3)).caja((.62, .04, .35), (.26, .07, .22), .02, rot(y=-30)).caja((-.55, .04, -.42), (.22, .07, .26), .02, rot(y=40))
    m = K('brasero', 'bajo', 300, 1.8, 1.1, r=.45, peso=1.1, luz=[0, 1.35, 0, '#ffb04a', 5.5])
    m.parte(pi).caja((0, .10, 0), (.30, .14, .30), .02).cil((0, .2, 0), (0, .85, 0), .15, .12, .01)
    m.parte(bo, k=.004).cil((0, .82, 0), (0, 1.12, 0), .16, .42, .02).cil((0, 1.0, 0), (0, 1.3, 0), .32, .42, op='-')
    llama(m, fu, (0, 1.02, 0), .27, .72, 8, 5)
    return K


def castillo():
    K = Kit(25)
    pi, ma = talla('#7a7480', luz='#b2acba', sombra='#2c2832'), mat('madera', '#5e3e28', frec=.8, luz='#9a7048')
    te, bo, ac = mat('tela', '#7a1f28'), mat('oro', '#c4963e'), mat('acero', '#8f97a4')
    ce, hi = mat('piel', '#e8dcc0', frec=.3, luz='#fff8e4', rug=.5), mat('hierro', '#4e4a50')
    m = K('columna', 'bloque', 400, 3.8, r=.6, peso=2.5)
    p = m.parte(pi, k=.01)
    p.caja((0, .14, 0), (.52, .18, .52), .02).cil((0, .3, 0), (0, .5, 0), .46, .34, .03)
    for i in range(4):
        f = i * 1.571 + .785
        p.cil((np.cos(f) * .19, .3, np.sin(f) * .19), (np.cos(f) * .19, 3.4, np.sin(f) * .19), .17)
    p.cil((0, 3.15, 0), (0, 3.45, 0), .34, .52, .03).caja((0, 3.55, 0), (.54, .10, .54), .02)
    m = K('armadura', 'bloque', 620, 2.4, 1., r=.5, peso=1.2)
    p = m.parte(ac, k=.015)
    m.parte(ma).caja((0, .08, 0), (.36, .10, .32), .02)
    for x in (-1, 1):
        p.caps((.12 * x, .20, 0), (.13 * x, .60, .01), .075, .085).caps((.13 * x, .62, .01), (.10 * x, 1.0, 0), .09, .115).caja((.13 * x, .17, .06), (.065, .05, .13), .02)
        p.elipse((.30 * x, 1.48, 0), (.14, .12, .13)).caps((.33 * x, 1.42, 0), (.34 * x, 1.12, .06), .065, .06).caps((.34 * x, 1.10, .06), (.10 * x, 1.02, .24), .058, .05)
    p.elipse((0, 1.32, 0), (.24, .28, .17)).elipse((0, 1.02, 0), (.19, .12, .15)).elipse((0, 1.76, 0), (.12, .15, .135)).caja((0, 1.78, .13), (.085, .010, .05), .001, op='-', mat=mat('liso', '#101014'))
    m.parte(bo, k=.003).toro((0, 1.60, 0), .11, .022).toro((0, 1.10, 0), .185, .018, (0, 1, 0), fz=.8)
    m.parte(ac).prisma(poli((.05, 0), (.045, -.72), (0, -.84), esp=True), (0, 1.02, .28), .014, bisel=.6).caja((0, 1.04, .28), (.14, .018, .022), .004).caps((0, 1.04, .28), (0, 1.22, .28), .018)
    m.parte(mat('pluma', '#a8242e', luz='#ff6a5a')).tubo((0, 1.90, 0), (0, 2.16, -.05), (0, 1.86, -.26), .035, .02)
    m = K('estandarte', 'bajo', 260, 3.4, r=.35, peso=1.2, vaiven=1)
    m.parte(hi, k=.004).cil((0, -.02, 0), (0, .08, 0), .24, .16, .02).caps((0, .05, 0), (0, 3.0, 0), .035, .03).caps((-.46, 2.82, .04), (.46, 2.82, .04), .025)
    m.parte(te).prisma(poli((.42, 0), (.42, -1.7), (0, -2.05), esp=True), (0, 2.80, .06), .02)
    m.parte(bo).prisma(EMBLEMAS['sol'](.30), (0, 2.05, .085), .012)
    m = K('banco', 'bajo', 220, 1.8, .9, r=.9, peso=1)
    p = m.parte(ma)
    p.caja((0, .42, 0), (.90, .035, .20), .01).caja((0, .78, -.20), (.90, .20, .03), .01, rot(x=-6))
    for x in (-.86, .86):
        p.caja((x, .42, -.05), (.035, .46, .23), .01)
    m = K('mesa', 'bajo', 420, 2, 1., r=.95, peso=1)
    p = m.parte(ma)
    p.caja((0, .76, 0), (.95, .045, .48), .01)
    for x in (-.75, .75):
        p.caja((x, .38, 0), (.06, .38, .10), .01).caja((x, .04, 0), (.07, .05, .36), .01)
    m.parte(te).caja((0, .81, 0), (.98, .012, .20), .004).caja((.98, .62, 0), (.012, .20, .20), .004).caja((-.98, .62, 0), (.012, .20, .20), .004)
    q = m.parte(bo, k=.004)
    q.cil((.35, .82, .05), (.35, .84, .05), .06).caps((.35, .84, .05), (.35, .93, .05), .012).cil((.35, .93, .05), (.35, 1.04, .05), .04, .055)
    q.cil((-.1, .82, 0), (-.1, .85, 0), .19, .22)
    m.parte(mat('piel', '#a86a3a', luz='#e0b078')).elipse((-.1, .91, 0), (.14, .07, .10))
    vela(m, (-.55, .82, .02), .035, .20, ce)
    m = K('candelabro', 'bajo', 300, 2, 1.1, r=.35, peso=1.2, luz=[0, 1.75, 0, '#ffd27a', 5.])
    p = m.parte(bo, k=.006)
    p.cil((0, -.02, 0), (0, .06, 0), .24, .14, .02).caps((0, .05, 0), (0, 1.35, 0), .035, .03).elipse((0, .7, 0), .07)
    for i in range(4):
        d = v3(np.cos(i * 1.571), 0, np.sin(i * 1.571))
        p.tubo((0, 1.05, 0), d * .30 + v3(0, 1.0, 0), d * .30 + v3(0, 1.32, 0), .024, .020).cil(d * .30 + v3(0, 1.31, 0), d * .30 + v3(0, 1.34, 0), .06)
        vela(m, d * .30 + v3(0, 1.34, 0), .034, .16 + .05 * (i % 2), ce)
    vela(m, (0, 1.36, 0), .040, .24, ce)
    m = K('trono', 'bloque', 460, 3, 1., r=.9, peso=.35)
    p = m.parte(pi)
    p.caja((0, .10, 0), (.80, .14, .72), .02).caja((0, .48, .05), (.46, .28, .42), .02)
    q = m.parte(bo, k=.01)
    q.prisma(poli((.50, 0), (.50, 1.5), (.62, 1.8), (.30, 1.75), (0, 2.2), esp=True), (0, .5, -.36), .08, bisel=.4)
    for x in (-1, 1):
        q.caja((.48 * x, .86, .05), (.07, .05, .42), .02).caja((.48 * x, .62, .42), (.06, .24, .05), .02).elipse((.48 * x, .92, .46), .08)
    m.parte(te).caja((0, .79, .06), (.40, .05, .38), .03).caja((0, 1.5, -.27), (.36, .60, .05), .03)
    m.parte(luz('#ff5a5a', .7)).prisma(EMBLEMAS['rombo'](.16), (0, 2.28, -.27), .05)
    m = K('vitral', 'bloque', 420, 3.6, 1.2, r=1., peso=.7, luz=[0, 1.6, .8, '#c8a0ff', 4.])
    p = m.parte(pi)
    F = poli((.75, 0), (.75, 1.9), (.52, 2.6), (0, 3.2), esp=True)
    p.prisma(F * [1.22, 1.06], (0, 0, 0), .16, bisel=.15).prisma(F * [.92, .90], (0, .25, 0), .4, op='-')
    for i, (x, y, c) in enumerate(((-.34, .75, '#4a7ae0'), (.34, .75, '#d04a4a'), (-.34, 1.55, '#e0a83a'), (.34, 1.55, '#5ac07a'), (0, 2.35, '#a060e0'))):
        m.parte(mat('cristal', c, emite=.55, cluz=c)).caja((x, y, 0), (.31 if i < 4 else .34, .36, .03), .02)
    m.parte(hi).caps((0, .25, 0), (0, 3.0, 0), .035).caps((-.7, 1.15, 0), (.7, 1.15, 0), .03).caps((-.7, 1.95, 0), (.7, 1.95, 0), .03)
    m = K('espejo', 'bajo', 280, 2.4, 1., r=.5, peso=.6)
    m.parte(bo, k=.01).toro((0, 1.25, 0), .52, .06, (0, 0, 1), fy=1.5).cil((0, -.02, 0), (0, .08, 0), .34, .20, .02).caps((0, .05, 0), (0, .50, 0), .05)
    m.parte(mat('acero', '#b8c8dc', rug=.05, luz='#ffffff')).elipse((0, 1.25, 0), (.50, .76, .025))
    return K


def biblioteca():
    K = Kit(26)
    ma, bo = mat('madera', '#5a3c28', frec=.8, luz='#96704a'), mat('oro', '#b88a3c')
    ce, hi = mat('piel', '#e8dcc0', frec=.3, luz='#fff8e4', rug=.5), mat('hierro', '#46424a')
    CO = [mat('cuero', c, luz=tono(rgb(c), 1.7, 0, .8)) for c in ('#7a2a2a', '#2a4a6a', '#3a5a34', '#6a4a2a', '#5a2a5a')]
    al = np.random.default_rng(3)

    def estante(m, x0, x1, y, z, h=.34):
        x = x0
        while x < x1 - .05:
            w = al.uniform(.055, .10)
            a = h * al.uniform(.72, 1.)
            m.parte(CO[al.integers(5)]).caja((x + w / 2, y + a / 2, z), (w / 2 * .92, a / 2, .13), .006, rot(z=al.uniform(-3, 3)))
            x += w * al.choice([1, 1, 1, 1.9])
    m = K('estanteria_a', 'bloque', 1100, 3, .8, r=1., peso=3)
    p = m.parte(ma)
    for x in (-.95, .95):
        p.caja((x, 1.35, 0), (.05, 1.38, .22), .01)
    for i in range(5):
        p.caja((0, .10 + .60 * i, 0), (.95, .035, .22), .008)
    p.caja((0, 1.35, -.20), (.95, 1.35, .02), .004).caja((0, 2.74, 0), (1.05, .06, .26), .02)
    for i in range(4):
        estante(m, -.88, .88, .14 + .60 * i, .02, .42)
    m = K('estanteria_b', 'bloque', 900, 3, .8, r=1., peso=1.5)
    p = m.parte(ma)
    R = rot(x=-9)
    for x in (-.95, .95):
        p.caja((x, 1.15, 0), (.05, 1.2, .22), .01, R)
    for i in range(4):
        p.caja(R @ v3(0, .10 + .60 * i, 0) + v3(0, 0, .15), (.95, .035, .22), .008, R)
    estante(m, -.88, .2, .14, .02, .42)
    estante(m, -.3, .88, .74, -.05, .42)
    for x, z, a in ((-.5, .55, 20), (.3, .62, -40), (.7, .45, 75)):
        libro(m, (x, .04, z), v3(.13, .035, .17), CO[al.integers(5)], rot(y=a))
    m = K('mesa', 'bajo', 460, 2, 1.1, r=.95, peso=1.2, luz=[-.6, 1.2, 0, '#ffd27a', 3.])
    p = m.parte(ma)
    p.caja((0, .76, 0), (.95, .045, .48), .01)
    for x in (-.75, .75):
        p.caja((x, .38, 0), (.06, .38, .36), .01)
    libro(m, (.35, .84, .05), v3(.15, .03, .20), CO[0], rot(y=14))
    libro(m, (.33, .90, .04), v3(.14, .03, .18), CO[1], rot(y=-8))
    m.parte(mat('lino', '#dccfa8')).caja((-.15, .815, .08), (.20, .008, .15), .002, rot(y=-6)).cil((-.38, .83, -.22), (.05, .83, -.26), .022)
    vela(m, (-.62, .81, -.02), .042, .22, ce)
    vela(m, (-.72, .81, .10), .036, .13, ce)
    m = K('atril', 'bajo', 340, 1.8, 1.1, r=.4, peso=.8, luz=[0, 1.5, .1, '#c8a8ff', 2.6])
    p = m.parte(ma, k=.01)
    p.cil((0, -.02, 0), (0, .08, 0), .26, .18, .02).caps((0, .05, 0), (0, 1.05, 0), .05, .04).caja((0, 1.14, .0), (.30, .025, .22), .006, rot(x=32))
    R = rot(x=32)
    m.parte(CO[4]).caja((0, 1.17, .02), (.28, .015, .19), .004, R)
    m.parte(mat('runas', '#e4d8b4', cluz='#8a5aff', frec=1.6), k=.01).elipse((-.13, 1.19, .02), (.13, .03, .17), R).elipse((.13, 1.19, .02), (.13, .03, .17), R)
    m = K('caldero', 'bajo', 460, 2, 1., r=.7, peso=.9, luz=[0, 1.1, 0, '#8aff6a', 4.5])
    p = m.parte(hi, k=.02)
    p.elipse((0, .58, 0), (.58, .46, .58)).plano((0, .88, 0), (0, 1, 0), op='&').elipse((0, .66, 0), (.50, .42, .50), op='-').toro((0, .88, 0), .50, .05)
    for i in range(3):
        d = v3(np.cos(i * 2.094), 0, np.sin(i * 2.094))
        p.caps(d * .40 + v3(0, .30, 0), d * .52 - v3(0, .03, 0), .06, .04)
    q = m.parte(mat('limo', '#5ac83a', emite=.65, cluz='#a8ff6a', luz='#e0ffa8'), k=.03)
    q.cil((0, .70, 0), (0, .80, 0), .48).elipse((.15, .82, .1), .09).elipse((-.18, .82, .15), .06).elipse((.0, .83, -.2), .075)
    m.parte(ma).caps((.2, .75, -.1), (.55, 1.45, -.25), .025)
    m = K('frascos', 'suelto', 300, 1.2, 1.2, r=.4, peso=1.2)
    for x, z, r, h, c in ((0, 0, .11, .30, '#5ac8ff'), (.22, .08, .085, .24, '#c85aff'), (-.18, .12, .09, .20, '#7aff6a'), (.08, -.2, .075, .26, '#ffb04a')):
        m.parte(mat('cristal', c, emite=.45, cluz=c, frec=.3), k=.02).elipse((x, r * .9, z), (r, r * .95, r)).caps((x, r, z), (x, h, z), r * .34, r * .3)
        m.parte(mat('madera', '#a07a50')).caps((x, h, z), (x, h + .03, z), r * .34)
    m = K('globo', 'bajo', 340, 1.8, 1., r=.45, peso=.7)
    p = m.parte(ma, k=.01)
    for i in range(3):
        d = v3(np.cos(i * 2.094), 0, np.sin(i * 2.094))
        p.tubo(d * .36 - v3(0, .02, 0), d * .12 + v3(0, .3, 0), d * .26 + v3(0, .72, 0), .035, .03)
    m.parte(bo).toro((0, 1.05, 0), .46, .03, (.35, 0, 1)).toro((0, .74, 0), .27, .03)
    m.parte(mat('runas', '#3a5a7a', cluz='#8ad8ff', frec=.5, luz='#c8b078')).elipse((0, 1.05, 0), .40)
    m = K('libros', 'suelto', 260, 1.2, 1.1, r=.4, peso=2)
    for i, (x, y, z, a) in enumerate(((0, .04, 0, 10), (.02, .11, .01, -14), (-.01, .18, 0, 30), (.32, .04, .12, 60), (-.30, .04, .16, -35))):
        libro(m, (x, y, z), v3(.14, .033, .19), CO[i], rot(y=a))
    m = K('velas', 'suelto', 220, 1.2, 1.1, r=.35, peso=1.5, luz=[0, .5, 0, '#ffd27a', 2.6])
    for x, z, r, h in ((0, 0, .07, .34), (.17, .06, .055, .20), (-.13, .12, .06, .26), (.05, -.17, .05, .15), (-.12, -.10, .045, .12)):
        vela(m, (x, -.02, z), r, h, ce)
    m.parte(ce, k=.03).elipse((0, -.01, 0), (.26, .035, .24))
    return K


# ───────────────────────── objetos comunes ─────────────────────────
COFRES = {'madera': ('madera', '#7a5636', 'hierro', '#6a645c', None), 'hierro': ('hierro', '#6e727a', 'acero', '#a4acb8', None), 'oro': ('oro', '#c8923a', 'oro', '#ffd98a', '#ffe08a'), 'eclipse': ('cristal', '#2a1f3e', 'oro', '#e0aa48', '#c08aff'), 'secreto': ('madera', '#2e4a4a', 'oro', '#a8b8a0', '#6affd8'), 'semanal': ('tela', '#2a4a8a', 'acero', '#c0ccdc', '#8ac8ff'), 'temporada': ('tela', '#8a2a4a', 'oro', '#e8b85a', '#ff9ac0'), 'rango': ('acero', '#4a4652', 'oro', '#d8a83e', '#ff5a4a')}


def _cofre(K, n):
    a, ca, b, cb, lu = COFRES[n]
    ma, hi = mat(a, ca), mat(b, cb)
    g = luz(lu, 1.) if lu else None
    m = K(f'cofre_{n}', 'objeto', 300, 1.4, 1.1, r=.6)
    p = m.parte(ma)
    p.caja((0, .27, 0), (.48, .25, .32), .02, tx=.04, tz=.04).caja((0, .42, 0), (.41, .30, .25), .01, op='-', mat=mat('tela', '#3a1a1e'))
    q = m.parte(hi)
    for x in (-.36, .36):
        q.caja((x, .27, 0), (.05, .26, .335), .01).caja((x, .55, 0), (.06, .2, .25), .001, op='-')
    q.caja((0, .03, 0), (.50, .035, .34), .01)
    for x in (-.45, .45):
        for z in (-.29, .29):
            q.caja((x, .04, z), (.06, .06, .06), .02)
    if n in ('oro', 'eclipse', 'temporada', 'rango'):
        for s in (-1, 1):
            q.elipse((.49 * s, .32, 0), (.05, .09, .09))
    m.parte(mat('oro', '#e8b84a', luz='#fff0b0', emite=.12, cluz='#ffd870'), k=.02).elipse((0, .36, 0), (.38, .12, .22)).elipse((.12, .42, .06), .06).elipse((-.14, .41, -.05), .07).elipse((.02, .44, -.08), .05)
    t = K(f'cofre_{n}_tapa', 'objeto', 260, 1.4, 1.1, r=.6, pivote=[0, .52, -.32])
    p = t.parte(ma)
    p.cil((-.49, .0, .32), (.49, .0, .32), .33, None, .02).plano((0, -.005, 0), (0, -1, 0), op='&').cil((-.42, -.02, .32), (.42, -.02, .32), .27, op='-', mat=mat('tela', '#3a1a1e'))
    q = t.parte(hi)
    for x in (-.36, .36):
        q.toro((x, .0, .32), .325, .035, (1, 0, 0)).plano((0, -.005, 0), (0, -1, 0), op='&')
    q = t.parte(hi)
    q.caja((0, .02, .66), (.09, .10, .035), .015)
    if g:
        t.parte(g).prisma(EMBLEMAS['rombo'](.075), (0, .02, .69), .02)
        if n in ('eclipse', 'rango', 'temporada'):
            q.prisma(EMBLEMAS['sol' if n == 'eclipse' else 'estrella'](.17), (0, .33, .32), .02, rot(x=-90))
            for x in (-.2, .2):
                t.parte(g).elipse((x, .33, .32), .035)
    else:
        q.caja((0, .0, .70), (.02, .035, .01), .002, op='-')


def comun():
    K = Kit(31)
    pi, p2 = talla('#8a8684', luz='#c0bcb8', sombra='#34302e'), mat('roca', '#6e6a68', luz='#a29e98')
    ma, hi, bo, ac = mat('madera', '#6e4e34', sucio=1), mat('hierro', '#565050', sucio=1), mat('oro', '#c4923c'), mat('acero', '#98a2b0')
    ce, hu = mat('piel', '#e8dcc0', frec=.3, luz='#fff8e4', rug=.5), mat('hueso', '#d0c4a4')
    fu, ec = fuego(), luz('#ffc85a', 1.)
    for n in COFRES:
        _cofre(K, n)

    m = K('hoguera', 'objeto', 560, 2, 1.1, r=.8, luz=[0, 1.0, 0, '#ffb45a', 7.])  # la llama de Vharn: descanso y viaje
    for i in range(9):
        f = i * .698
        m.parte(p2).caja((np.cos(f) * .66, .08, np.sin(f) * .66), (.16, .12, .13), .04, rot(y=-np.degrees(f) + 8 * (i % 3), z=6 * (i % 2)))
    p = m.parte(ma, k=.01)
    for i in range(5):
        f = i * 1.257 + .3
        p.caps((np.cos(f) * .46, .05, np.sin(f) * .46), (-np.cos(f) * .05, .55, -np.sin(f) * .05), .065, .045)
    a = m.parte(ac)
    a.prisma(poli((.06, .15), (.055, 1.15), (.03, 1.22), esp=True), (0, .1, 0), .018, rot(z=4, y=30), bisel=.5)
    b = m.parte(bo, k=.004)
    R = rot(z=4, y=30)
    b.caja(R @ v3(0, 1.36, 0), (.17, .026, .035), .006, R).caps(R @ v3(0, 1.36, 0), R @ v3(0, 1.62, 0), .026).elipse(R @ v3(0, 1.66, 0), .045)
    llama(m, fu, (0, .12, 0), .30, .95, 9, 6)

    m = K('altar', 'objeto', 520, 2.6, r=1.1, luz=[0, 1.6, 0, '#ff6a5a', 5.])  # altar del jefe de región
    m.parte(pi).cil((0, -.05, 0), (0, .16, 0), 1.15, 1.08, .02).cil((0, .1, 0), (0, .32, 0), .85, .78, .02).caja((0, .74, 0), (.52, .44, .38), .02, tx=.06, tz=.06).caja((0, 1.20, 0), (.66, .07, .48), .02)
    m.parte(luz('#ff5a4a', .9)).prisma(EMBLEMAS['luna'](.24), (0, .78, .385), .02)
    craneo(m, hu, (0, 1.42, .05), .19)
    for x in (-.44, .44):
        vela(m, (x, 1.27, .08), .05, .20, ce)
    m = K('mundial', 'objeto', 640, 5, r=1.6, luz=[0, 3.2, 0, '#c08aff', 8.])  # obelisco del jefe mundial
    m.parte(pi).cil((0, -.05, 0), (0, .22, 0), 1.7, 1.55, .03).cil((0, .2, 0), (0, .46, 0), 1.2, 1.08, .03)
    o = mat('runas', '#3a3048', cluz='#c89aff', frec=.5)
    m.parte(o).prisma(poli((.50, 0), (.42, 3.0), (.0, 4.1), esp=True), (0, .4, 0), .34, bisel=.4)
    m.parte(bo).toro((0, 3.2, 0), .82, .06, (.15, 1, .1)).toro((0, 3.2, 0), .98, .045, (-.3, 1, .2))
    m.parte(ec).prisma(EMBLEMAS['sol'](.30), (0, 2.5, .33), .05).prisma(EMBLEMAS['sol'](.30), (0, 2.5, -.33), .05)
    for i in range(4):
        f = i * 1.571 + .785
        cristales(m, mat('cristal', '#8a5ae0', emite=.35, cluz='#c8a0ff'), (np.cos(f) * 1.3, .15, np.sin(f) * 1.3), .55, 4, 'cuerpo', None, semilla=i)
    m = K('mazmorra', 'objeto', 620, 4, r=1.5, luz=[0, 1.5, .4, '#8ab8ff', 5.])  # entrada
    p = m.parte(pi)
    for x in (-1, 1):
        p.caja((1.15 * x, 1.2, 0), (.34, 1.3, .42), .03).caja((1.15 * x, 2.6, 0), (.42, .12, .50), .02).caja((1.15 * x, .08, 0), (.44, .16, .54), .02)
    for i in range(7):
        f = np.radians(18 + 24 * i)
        p.caja((np.cos(f) * 1.18, 2.62 + np.sin(f) * .92, 0), (.27, .26, .38), .02, rot(z=np.degrees(f)))
    m.parte(p2, k=.1).elipse((0, 1.0, -.55), (1.6, 2.1, .55)).caja((0, 1.2, .1), (.82, 2.0, 1.0), .3, op='-')
    m.parte(mat('espectro', '#1e2a4a', cluz='#7ab0ff', brillo=.7), k=0).caja((0, 1.45, -.12), (.86, 1.5, .03), .01)
    craneo(m, hu, (0, 3.62, .38), .24)
    m = K('arena', 'objeto', 620, 4, r=1.5, luz=[0, 2.9, .3, '#ff8a4a', 6.])
    p = m.parte(pi)
    for x in (-1, 1):
        p.cil((1.2 * x, -.05, 0), (1.2 * x, 2.7, 0), .34, .30, .02).caja((1.2 * x, 2.8, 0), (.44, .12, .44), .02).caja((1.2 * x, .1, 0), (.46, .16, .46), .02)
    p.caja((0, 3.1, 0), (1.75, .22, .36), .03)
    m.parte(bo).prisma(EMBLEMAS['estrella'](.55), (0, 3.55, .1), .07)
    for x in (-1, 1):
        a = m.parte(ac)
        R = rot(z=42 * x)
        a.prisma(poli((.07, 0), (.065, 1.3), (0, 1.5), esp=True), (.62 * x, 2.35, .30), .02, R, bisel=.6)
        m.parte(bo, k=.004).caja(v3(.62 * x, 2.35, .30), (.20, .03, .035), .006, R).caps(v3(.62 * x, 2.35, .30), v3(.62 * x, 2.35, .30) + R @ v3(0, -.30, 0), .028)
        m.parte(mat('tela', '#9a2a2a')).prisma(poli((.24, 0), (.24, -1.2), (0, -1.45), esp=True), (1.2 * x, 2.55, .36), .02)
    m = K('santuario', 'objeto', 420, 2.6, 1.1, r=.7, luz=[0, 1.9, 0, '#ffe08a', 5.])
    m.parte(pi).cil((0, -.05, 0), (0, .14, 0), .70, .62, .02).cil((0, .1, 0), (0, 1.05, 0), .24, .20, .02).cil((0, 1.0, 0), (0, 1.2, 0), .20, .42, .03)
    m.parte(bo).toro((0, 1.20, 0), .40, .03).toro((0, 1.85, 0), .46, .025, (0, 0, 1)).toro((0, 1.85, 0), .40, .022, (1, 0, .3))
    m.parte(luz('#ffe08a', 1.)).prisma(np.array([(0, .32), (.17, 0), (0, -.32), (-.17, 0)]), (0, 1.85, 0), .15, bisel=.9)
    m = K('nodo_mena', 'objeto', 340, 1.8, 1., r=.7)
    roca(m, p2, .60, .85, 4, 12)
    cristales(m, mat('cristal', '#ffffff', emite=.35, cluz='#ffffff', luz='#ffffff', sombra='#7a7a7a'), (0, .5, .05), .60, 8, 'cuerpo', None, (.2, 1, .3), semilla=3)
    m = K('nodo_planta', 'objeto', 340, 1.4, 1., r=.5)
    mata(m, mat('pluma', '#4a7a3a', luz='#a0d060'), .5, .55, 11, 2, .045)
    q = m.parte(mat('pluma', '#ffffff', luz='#ffffff', sombra='#b0b0b0', emite=.25, cluz='#ffffff', esc=.7), k=.003)
    for j, (x, z, h) in enumerate(((0, 0, .78), (.22, .12, .60), (-.2, .14, .64))):
        m.parte(mat('pluma', '#4a7a3a')).caps((x * .5, 0, z * .5), (x, h, z), .018, .012)
        for i in range(6):
            f = i * 1.047
            q.prisma(EMBLEMAS['hoja'](.17), v3(x + np.cos(f) * .07, h + .04, z + np.sin(f) * .07), .010, base_y((np.cos(f), .7, np.sin(f))), bisel=.4)
    m = K('suceso', 'objeto', 360, 3, r=.5, vaiven=1)
    m.parte(ma).caps((0, -.05, 0), (0, 2.9, 0), .05, .04).caps((-.40, 2.65, .04), (.40, 2.65, .04), .03)
    m.parte(mat('tela', '#a83a2a')).prisma(poli((.36, 0), (.36, -1.1), (.18, -.95), (0, -1.25), esp=True), (0, 2.62, .06), .02)
    m.parte(ec).prisma(EMBLEMAS['estrella'](.24), (0, 2.12, .085), .015)
    m.parte(hi, k=.01).toro((.42, .55, .1), .20, .05, (.3, 0, 1)).elipse((.42, .55, .1), (.18, .18, .05))
    m = K('portal', 'objeto', 620, 4, r=1.5, luz=[0, 1.9, .3, '#9a8aff', 6.])
    p = m.parte(pi)
    m.parte(pi).cil((0, -.05, 0), (0, .18, 0), 1.6, 1.5, .02)
    for i in range(14):
        f = np.radians(-60 + 300 / 13 * i)
        p.caja((np.cos(f) * 1.30, 1.95 + np.sin(f) * 1.45, 0), (.23, .29, .26), .03, rot(z=np.degrees(f)))
    for i in range(5):
        f = np.radians(30 + 30 * i)
        m.parte(luz('#a89aff', 1.)).prisma(EMBLEMAS['rombo'](.13), (np.cos(f) * 1.30, 1.95 + np.sin(f) * 1.45, .26), .02)
    m = K('portal_velo', 'objeto', 90, 4, .8, r=1.5, velo=1)
    m.parte(mat('espectro', '#5a4ac8', cluz='#c8b8ff', brillo=1., emite=.5)).elipse((0, 1.95, 0), (1.10, 1.24, .03))
    m = K('grieta', 'objeto', 300, 3, 1., r=1., luz=[0, 1.6, 0, '#c86aff', 6.])
    g = mat('espectro', '#8a3ae0', cluz='#f0b8ff', brillo=1., emite=.6)
    m.parte(g).prisma(np.array([(0, 3.1), (.20, 2.4), (.12, 2.0), (.42, 1.5), (.22, 1.1), (.30, .6), (0, .05), (-.18, .7), (-.10, 1.15), (-.40, 1.6), (-.16, 2.1), (-.22, 2.5)]), (0, 0, 0), .06, bisel=.8)
    cristales(m, mat('cristal', '#3a2450', emite=.25, cluz='#c86aff'), (0, -.05, 0), .75, 9, 'cuerpo', None, semilla=6)
    m = K('jaula', 'objeto', 420, 2.6, r=.8)
    p = m.parte(hi, k=.002)
    p.cil((0, -.03, 0), (0, .08, 0), .82, None, .01).cil((0, 1.95, 0), (0, 2.04, 0), .78, .70, .01).toro((0, 1.05, 0), .74, .03)
    for i in range(12):
        f = i * .5236
        p.caps((np.cos(f) * .74, .05, np.sin(f) * .74), (np.cos(f) * .74, 1.98, np.sin(f) * .74), .026)
    p.tubo((.5, 2.0, 0), (0, 2.7, 0), (-.5, 2.0, 0), .035, .035).toro((0, 2.44, 0), .11, .028, (0, 0, 1)).caja((.0, 1.05, .77), (.10, .13, .04), .015)
    m = K('oro', 'objeto', 260, 1, 1.2, r=.4)
    q = m.parte(mat('oro', '#e8b84a', luz='#fff4c0', emite=.12, cluz='#ffd870'), k=.0)
    m.parte(mat('oro', '#c8923a', luz='#ffe09a'), k=.05).elipse((0, .02, 0), (.40, .17, .36)).elipse((.08, .12, .02), (.22, .13, .2))
    al = np.random.default_rng(5)
    for i in range(16):
        f = i * 2.4
        z = .40 * np.sqrt(i / 16)
        q.cil(*(lambda c, d: (c - d * .010, c + d * .010))(v3(np.cos(f) * z, .19 - .42 * z ** 1.3 + .02, np.sin(f) * z), uni(v3(al.uniform(-.6, .6), 1, al.uniform(-.6, .6)))), .062)
    m = K('saco', 'objeto', 240, .8, 1.2, r=.3)
    m.parte(mat('cuero', '#8a6238', luz='#c89a60'), k=.03).elipse((0, .17, 0), (.20, .18, .19)).cil((0, .30, 0), (0, .42, 0), .07, .13, .03)
    m.parte(bo).toro((0, .32, 0), .075, .018)
    m = K('llave', 'objeto', 240, .8, 1.2, r=.3, luz=[0, .4, 0, '#ffe08a', 2.6])
    p = m.parte(mat('oro', '#ffc85a', emite=.3, cluz='#ffe8a0'), k=.004)
    p.toro((0, .62, 0), .11, .030, (0, 0, 1)).caps((0, .50, 0), (0, .10, 0), .026).caja((.07, .14, 0), (.055, .03, .02), .005).caja((.055, .24, 0), (.04, .025, .02), .005).prisma(EMBLEMAS['sol'](.055), (0, .62, 0), .02).toro((0, .46, 0), .035, .014)
    m = K('valvula', 'objeto', 380, 1.8, 1., r=.5)
    p = m.parte(hi, k=.015)
    p.cil((0, -.05, 0), (0, .95, 0), .17, .15, .01).cil((0, .05, 0), (0, .15, 0), .27, None, .01).cil((0, .82, -.05), (0, .82, .22), .11)
    m.parte(bo).cil((0, .60, -.20), (0, .60, -.10), .16).cil((0, .60, -.23), (0, .60, -.19), .13, mat=mat('lino', '#e8e0c8'))
    m = K('valvula_rueda', 'objeto', 260, 1.2, 1., r=.5, pivote=[0, .82, .26])
    q = m.parte(mat('oro', '#b8502e', sucio=.8), k=.004)
    q.toro((0, 0, 0), .30, .040, (0, 0, 1)).cil((0, 0, -.05), (0, 0, .05), .07)
    for i in range(3):
        d = v3(np.cos(i * 1.047), np.sin(i * 1.047), 0) * .29
        q.caps(d, -d, .026)
    m = K('trampa', 'objeto', 200, 1.8, .9, r=.9)
    m.parte(hi).caja((0, .02, 0), (.85, .04, .85), .01)
    for i in range(16):
        x, z = -.6 + .4 * (i % 4), -.6 + .4 * (i // 4)
        m.parte(hi).cil((x, -.1, z), (x, .2, z), .075, op='-', mat=mat('liso', '#0c0a0a'))
    m = K('trampa_puas', 'objeto', 260, 1.8, .7, r=.9, pivote=[0, 0, 0])
    p = m.parte(ac)
    for i in range(16):
        x, z = -.6 + .4 * (i % 4), -.6 + .4 * (i // 4)
        p.cil((x, -.1, z), (x, .78, z), .065, .004)
    m = K('palanca', 'objeto', 220, 1.2, 1., r=.4)
    m.parte(pi).caja((0, .16, 0), (.30, .20, .24), .03, tx=-.1, tz=-.1)
    m.parte(hi).cil((-.14, .36, 0), (.14, .36, 0), .11, None, .01).caja((0, .42, 0), (.035, .12, .16), .005, op='-')
    m = K('palanca_brazo', 'objeto', 150, 1.2, 1., r=.4, pivote=[0, .36, 0])
    m.parte(hi).caps((0, 0, 0), (0, .58, 0), .032, .026)
    m.parte(mat('oro', '#c83a2a')).elipse((0, .64, 0), .075)
    m = K('respiradero', 'objeto', 280, 1.8, .9, r=.8, luz=[0, .3, 0, '#8aff6a', 2.5])
    p = m.parte(p2, k=.06)
    for i in range(8):
        f = i * .785
        p.elipse((np.cos(f) * .58, .02, np.sin(f) * .54), (.26, .22, .24))
    m.parte(mat('limo', '#4aa83a', emite=.5, cluz='#a0ff6a')).cil((0, -.05, 0), (0, .07, 0), .45)
    m.parte(hi).caps((-.45, .16, 0), (.45, .16, 0), .03).caps((-.40, .16, .2), (.40, .16, .2), .03).caps((-.40, .16, -.2), (.40, .16, -.2), .03)
    m = K('cirio', 'objeto', 300, 2, 1., r=.45)
    m.parte(pi).cil((0, -.05, 0), (0, .14, 0), .42, .34, .02)
    p = m.parte(ce, k=.02)
    p.cil((0, .1, 0), (0, 1.35, 0), .19, .16, .04)
    for i in range(6):
        f = i * 1.1
        d = v3(np.cos(f) * .18, 0, np.sin(f) * .18)
        p.tubo(d + v3(0, 1.32, 0), d * 1.12 + v3(0, 1.0, 0), d * 1.1 + v3(0, .85 - .15 * (i % 3), 0), .045, .03)
    m.parte(bo).toro((0, .30, 0), .20, .025).prisma(EMBLEMAS['luna'](.10), (0, .60, .18), .02)
    m = K('brasero', 'objeto', 340, 2, 1., r=.55)
    m.parte(pi).caja((0, .10, 0), (.36, .14, .36), .02).cil((0, .2, 0), (0, .72, 0), .18, .14, .01)
    m.parte(hi, k=.004).cil((0, .70, 0), (0, 1.02, 0), .20, .50, .02).cil((0, .90, 0), (0, 1.2, 0), .40, .50, op='-')
    m.parte(mat('roca', '#2a2422', luz='#5a4a42'), k=.02).elipse((0, .90, 0), (.36, .08, .36)).elipse((.12, .96, .08), .09).elipse((-.12, .96, -.06), .10).elipse((.02, .97, -.16), .08)
    m = K('llama', 'objeto', 260, 1.2, .9, r=.4, flama=1)  # se coloca sobre braseros, cirios y lámparas encendidos
    llama(m, fu, (0, 0, 0), .26, .85, 10, 8)
    m = K('lampara', 'objeto', 340, 2.6, 1.1, r=.4)
    m.parte(hi, k=.006).cil((0, -.02, 0), (0, .08, 0), .24, .16, .02).caps((0, .05, 0), (0, 1.9, 0), .04, .035).tubo((0, 1.85, 0), (0, 2.25, 0), (.36, 2.1, 0), .035, .025)
    m.parte(hi, k=.002).cil((.36, 1.92, 0), (.36, 1.99, 0), .12, .04).cil((.36, 1.55, 0), (.36, 1.59, 0), .10).toro((.36, 2.03, 0), .035, .010, (0, 0, 1))
    for i in range(4):
        d = v3(np.cos(i * 1.571 + .785), 0, np.sin(i * 1.571 + .785)) * .092
        m.parte(hi).caps(d + v3(.36, 1.57, 0), d + v3(.36, 1.94, 0), .010)
    m.parte(mat('cristal', '#c8d8d8', frec=.3)).cil((.36, 1.59, 0), (.36, 1.92, 0), .075)
    m = K('astro', 'objeto', 380, 2, 1.1, r=.6)
    m.parte(pi).cil((0, -.05, 0), (0, .16, 0), .52, .46, .02).cil((0, .1, 0), (0, .80, 0), .20, .16, .02).cil((0, .76, 0), (0, .92, 0), .18, .40, .02)
    m.parte(bo).toro((0, .92, 0), .39, .03)
    for i in range(8):
        f = i * .785
        m.parte(bo).prisma(poli((.045, 0), (0, .17), esp=True), (np.cos(f) * .40, .92, np.sin(f) * .40), .015, base_y((np.cos(f), .3, np.sin(f))), bisel=.6)
    for n, (em, c) in {'sol': ('sol', '#ffcf4a'), 'luna': ('luna', '#a8d0ff'), 'estrella': ('estrella', '#ff9ad8'), 'eclipse': ('estrella', '#b88aff')}.items():
        m = K(f'astro_{n}', 'objeto', 160, 1, 1., r=.3, pivote=[0, 1.45, 0])
        if n == 'eclipse':
            m.parte(luz('#ffcf6a', 1.)).toro((0, 0, 0), .24, .05, (0, 0, 1))
            m.parte(mat('cristal', '#120c1c', rug=.1)).elipse((0, 0, 0), (.22, .22, .07))
        else:
            m.parte(luz(c, 1.)).prisma(EMBLEMAS[em](.30), (0, 0, 0), .055, bisel=.7)
    m = K('escalera', 'objeto', 260, 3, .9, r=1.3)
    p = m.parte(pi)
    for i in range(6):
        p.caja((0, -.18 - .24 * i, -.9 + .36 * i), (1.0, .20, .20), .01)
    p.caja((-1.12, .10, 0), (.14, .20, 1.15), .02).caja((1.12, .10, 0), (.14, .20, 1.15), .02).caja((0, .10, -1.22), (1.26, .20, .14), .02)
    m = K('reja', 'objeto', 380, 3, 1., r=1.5, puerta=1)
    p = m.parte(hi, k=.002)
    for i in range(8):
        x = -1.33 + .38 * i
        p.caps((x, -.02, 0), (x, 2.75, 0), .045).prisma(poli((.075, 0), (0, -.24), esp=True), (x, .02, 0), .03, bisel=.7)
    for y in (.45, 1.25, 2.05, 2.72):
        p.caja((0, y, 0), (1.5, .055, .035), .01)
    m = K('sello', 'objeto', 620, 4, 1., r=1.5, puerta=1, luz=[0, 1.5, .4, '#c08aff', 5.])  # puerta del jefe
    p = m.parte(talla('#4a4450', luz='#80788c', sombra='#1a161e'))
    p.caja((0, 1.5, 0), (1.5, 1.52, .20), .02).caja((0, 1.5, .22), (.02, 1.6, .06), .001, op='-')
    q = m.parte(bo, k=.004)
    q.toro((0, 1.6, .20), .85, .07, (0, 0, 1)).toro((0, 1.6, .20), .60, .045, (0, 0, 1))
    for i in range(8):
        f = i * .785
        q.caja((np.cos(f) * .73, 1.6 + np.sin(f) * .73, .21), (.13, .035, .04), .01, rot(z=np.degrees(f)))
    m.parte(luz('#c08aff', 1.)).prisma(EMBLEMAS['luna'](.40), (0, 1.6, .22), .04)
    for x in (-1.25, 1.25):
        for y in (.3, 2.75):
            q.elipse((x, y, .20), (.10, .10, .06))
    M = {'piedra': ('sillar', '#8a8680', '#4a4640'), 'arena': ('sillar', '#c0a274', '#6a4c2e'), 'hielo': ('hielo', '#8fd0f4', '#3a6a9a'), 'mena': ('roca', '#8a6a4a', '#4a3020'), 'obsidiana': ('cristal', '#2e2430', '#100a14'), 'raices': ('corteza', '#5e4a34', '#241a10'), 'vacio': ('roca', '#4a3c6a', '#16102a')}
    for i, (n, (t, c, s)) in enumerate(M.items()):  # muros agrietados de los secretos
        mt = mat(t, c, sombra=s, brillo=0) if t in ('hielo', 'cristal') else mat(t, c, sombra=s)
        m = K(f'muro_{n}', 'objeto', 300, 3, .9, r=1.4, puerta=1)
        al = np.random.default_rng(i + 40)
        p = m.parte(mt, k=.03 if t != 'sillar' else 0)
        if n == 'raices':
            for j in range(13):
                x = -1.35 + .225 * j
                p.tubo((x, -.1, al.uniform(-.1, .1)), (x + al.uniform(-.9, .9), 1.3, al.uniform(-.15, .2)), (x + al.uniform(-.5, .5), 2.8, al.uniform(-.1, .1)), .16, .10)
        else:
            for a in range(4):
                for b in range(5):
                    x = -1.5 + (b + .5 - .5 * (a % 2)) * .68
                    if x > 1.52:
                        continue
                    p.caja((max(-1.3, min(1.3, x)), .35 + .68 * a, al.uniform(-.05, .05)), (.33, .33, .30), .04, rot(z=al.uniform(-2.5, 2.5), y=al.uniform(-3, 3)))
        g = {'mena': '#ffb04a', 'obsidiana': '#ff6a2a', 'vacio': '#c08aff', 'hielo': '#c8f0ff'}.get(n)
        A = [v3(-.5, 2.6, .3), v3(-.15, 1.9, .3), v3(-.4, 1.4, .3), v3(.1, .9, .3), v3(-.1, .2, .3)]
        z = m.parte(mt)
        for j in range(4):
            z.caps(A[j], A[j + 1], .055, .05, op='-', mat=luz(g, .8) if g else mat('liso', '#17120e')).caps(A[j], A[j] + v3(.55 * (-1) ** j, -.3, 0), .035, .01, op='-', mat=luz(g, .8) if g else mat('liso', '#17120e'))
    # piezas de los secretos
    m = K('campana', 'objeto', 460, 3, 1., r=.9)
    p = m.parte(ma)
    for x in (-.85, .85):
        p.caja((x, 1.3, 0), (.09, 1.35, .10), .01).caja((x, .05, 0), (.10, .07, .45), .01)
    p.caja((0, 2.6, 0), (1.05, .10, .12), .01)
    m.parte(mat('oro', '#a87a3a', sucio=1), k=.01).cil((0, 1.30, 0), (0, 1.42, 0), .52, .44, .03).cil((0, 1.4, 0), (0, 2.05, 0), .44, .26, .03).elipse((0, 2.05, 0), (.26, .16, .26)).cil((0, 1.2, 0), (0, 1.95, 0), .42, .20, op='-').toro((0, 2.32, 0), .10, .035, (0, 0, 1))
    m.parte(hi).caps((0, 1.9, 0), (0, 1.35, 0), .025).elipse((0, 1.28, 0), .085)
    m = K('pendon', 'objeto', 260, 3.4, r=.35, vaiven=1)
    m.parte(hi, k=.004).cil((0, -.02, 0), (0, .08, 0), .24, .16, .02).caps((0, .05, 0), (0, 3.0, 0), .035, .03).caps((-.46, 2.82, .04), (.46, 2.82, .04), .025)
    m.parte(mat('tela', '#3a3a4a')).prisma(poli((.42, 0), (.42, -1.6), (.28, -1.35), (.12, -1.75), (0, -1.45), esp=True), (0, 2.80, .06), .02)
    m.parte(luz('#8ae8ff', .8)).prisma(EMBLEMAS['luna'](.30), (0, 2.05, .085), .012)
    m = K('estatua', 'objeto', 520, 3, r=.7)
    estatua(m, pi, 2.5, 'espada', 'capucha')
    m = K('obelisco', 'objeto', 260, 3.6, r=.6)
    m.parte(p2).caja((0, .12, 0), (.50, .16, .50), .02).caja((0, 1.6, 0), (.28, 1.45, .28), .01, tx=-.35, tz=-.35).cil((0, 3.0, 0), (0, 3.35, 0), .25, .01)
    m.parte(luz('#8ae8ff', .9)).prisma(EMBLEMAS['sol'](.16), (0, 2.4, .225), .02).prisma(EMBLEMAS['luna'](.14), (0, 1.8, .245), .02).prisma(EMBLEMAS['estrella'](.13), (0, 1.25, .265), .02)
    m = K('yunque', 'objeto', 360, 1.6, 1.1, r=.6)
    m.parte(p2, k=.02).cil((0, -.05, 0), (0, .46, 0), .42, .36, .04)
    yunque_(m, mat('hierro', '#3e3a40', luz='#8a8690'), .46, 1.1)
    m.parte(luz('#ffb04a', .9)).prisma(EMBLEMAS['martillo'](.10), (0, .93, .165), .012)
    m = K('espejo_negro', 'objeto', 380, 3, 1., r=.9, luz=[0, 1.6, .3, '#b88aff', 4.])
    m.parte(mat('cristal', '#1c1428', frec=.8), k=.01).toro((0, 1.65, 0), .78, .11, (0, 0, 1), fy=1.45).cil((0, -.05, 0), (0, .16, 0), .60, .40, .03).caps((0, .1, 0), (0, .6, 0), .13, .09)
    m.parte(mat('acero', '#0c0814', rug=.03, luz='#3a2a5a', metal=1.)).elipse((0, 1.65, 0), (.74, 1.10, .04))
    for i in range(7):
        f = i * .898 + .2
        m.parte(luz('#c89aff', .9)).elipse((np.cos(f) * .78, 1.65 + np.sin(f) * 1.13, .10), .05)
    m = K('lapida', 'objeto', 220, 1.6, r=.5)
    m.parte(p2).prisma(poli((.34, 0), (.34, .85), (.20, 1.08), (0, 1.15), esp=True), (0, -.05, 0), .10, bisel=.4).caja((0, .03, .08), (.46, .10, .32), .02)
    m.parte(luz('#7affd0', .8)).prisma(EMBLEMAS['luna'](.15), (0, .72, .10), .014)
    m = K('pagina', 'objeto', 160, .8, 1.2, r=.35, luz=[0, .5, 0, '#ffe8a8', 2.4])
    m.parte(mat('runas', '#e8dab0', cluz='#ff9a3a', frec=2.4), k=.01).caja((0, .5, 0), (.17, .24, .008), .003, rot(x=-12, z=8)).elipse((.02, .74, .02), (.16, .03, .035)).elipse((-.02, .26, .03), (.16, .03, .035))
    m = K('tablilla', 'objeto', 200, 1, 1.1, r=.4)
    m.parte(mat('runas', '#a08a64', cluz='#ffb04a', frec=1.2)).prisma(poli((.26, 0), (.28, .5), (.10, .72), (-.18, .66), (-.27, .3), (-.24, 0)), (0, .02, 0), .06, rot(x=-16), bisel=.3)
    m.parte(p2).caja((0, .05, -.05), (.34, .08, .24), .03)
    A = {'cieno': (mat('limo', '#4a6a34'), 'hoja', '#a8ff6a'), 'hielo': (mat('hielo', '#7ac0ec', brillo=.4), 'estrella', '#a8ecff'), 'luna': (pi.de(color='#7a80a0'), 'luna', '#b8d8ff'), 'sol': (pi.de(color='#c0a274'), 'sol', '#ffd05a')}
    for n, (mt, em, c) in A.items():
        m = K(f'altar_{n}', 'objeto', 340, 1.8, 1., r=.8)
        m.parte(mt).cil((0, -.05, 0), (0, .14, 0), .78, .70, .02).cil((0, .1, 0), (0, .80, 0), .34, .26, .03).cil((0, .74, 0), (0, .98, 0), .30, .58, .03).cil((0, .88, 0), (0, 1.1, 0), .46, .50, op='-')
        m.parte(luz(c, .9)).prisma(EMBLEMAS[em](.26), (0, .885, 0), .02, rot(x=-90)).prisma(EMBLEMAS[em](.14), (0, .46, .30), .02)
    m = K('fragua_primera', 'objeto', 900, 5, 1.1, r=2., luz=[0, 1.6, .8, '#ffb04a', 9.])
    p = m.parte(mat('runas', '#5a4a42', cluz='#ffb04a', frec=.4, luz='#94806e'), k=.03)
    p.cil((0, -.05, 0), (0, .22, 0), 2.0, 1.85, .03).cil((0, .2, 0), (0, .95, 0), 1.15, .95, .04).cil((0, .75, 0), (0, 1.2, 0), .78, .82, op='-')
    llama(m, fuego('#ffa02a'), (0, .72, 0), .66, 1.9, 13, 9)
    for i in range(5):
        f = np.radians(-90 + 72 * i + 36)
        d = v3(np.cos(f), 0, np.sin(f))
        p.tubo(d * 1.7 + v3(0, .1, 0), d * 1.95 + v3(0, 1.8, 0), d * 1.0 + v3(0, 2.9, 0), .20, .07)
        m.parte(bo).toro(d * 1.80 + v3(0, 1.1, 0), .20, .04, (0, 1, 0))
    m.parte(bo).toro((0, .98, 0), .92, .07)
    m = K('luciernaga', 'objeto', 120, .5, 1., r=.3, luz=[0, 0, 0, '#d8ff7a', 2.4])
    m.parte(luz('#e8ff8a', 1.)).elipse((0, 0, 0), (.07, .07, .10))
    m.parte(mat('espectro', '#c8e8b0', emite=.5, cluz='#f0ffd0')).elipse((.10, .06, 0), (.10, .012, .05), rot(z=25)).elipse((-.10, .06, 0), (.10, .012, .05), rot(z=-25))
    m = K('perla', 'objeto', 260, 1, 1.1, r=.4, luz=[0, .3, 0, '#c8e8ff', 2.4])
    p = m.parte(mat('escama', '#8a7a9a', luz='#e0d0f0'), k=.01)
    p.elipse((0, .10, 0), (.34, .12, .28)).elipse((0, .20, .02), (.30, .12, .24), op='-').elipse((0, .30, -.22), (.33, .26, .10), rot(x=-22))
    m.parte(mat('piel', '#f4ecf8', rug=.08, emite=.3, cluz='#ffffff', luz='#ffffff', frec=.2)).elipse((0, .22, .02), .11)
    m = K('bandera_a', 'objeto', 150, 2, .8, r=.3, vaiven=1)  # marcas de los jugadores en el mapa
    m.parte(ma).caps((0, -.05, 0), (0, 1.7, 0), .035, .03)
    m.parte(mat('tela', '#d8d8d8', sombra='#8a8a8a', luz='#ffffff')).prisma(np.array([(0, 0), (.62, -.20), (0, -.42)]), (.02, 1.66, 0), .02)
    return K


MAZMORRAS = {f.__name__: f for f in (cueva, cripta, forja, templo, castillo, biblioteca)}
COMUNES = {'comun': comun}
