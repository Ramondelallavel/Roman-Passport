"""Armas, objetos de mano secundaria y joyas: ocho estilos regionales y uno ancestral por tipo."""
import numpy as np
from esculpe import Modelo, mat, luz, rot, base_y, v3
from piezas import poli, curva, estrella, disco, luna, ala, EMBLEMAS, calavera, cristales, glifo

# metal, borde, empuñadura, asta, luz
PAL = [
    (('hierro', '#85827c'), ('oro', '#8a6a3c'), ('cuero', '#5a3a22'), ('madera', '#6a4a2e'), '#8cff5a'),
    (('acero', '#8f959e'), ('oro', '#b0763a'), ('cuero', '#4a2e20'), ('madera', '#57483a'), '#ff9a2e'),
    (('acero', '#c8b48a'), ('oro', '#dca83c'), ('cuero', '#8a4a2a'), ('madera', '#8f6e46'), '#4ae8d8'),
    (('hierro', '#66704e'), ('oro', '#87904a'), ('soga', '#4a4a2c'), ('corteza', '#463c28'), '#b6ff3c'),
    (('hielo', '#8fc8ec'), ('acero', '#c8dcec'), ('cuero', '#3a4a62'), ('hueso', '#9fb0c0'), '#7ae0ff'),
    (('acero', '#8a8c96'), ('hueso', '#cdbd98'), ('cuero', '#2a2426'), ('hueso', '#b8a888'), '#6affb0'),
    (('acero', '#4a383c'), ('oro', '#d0552a'), ('cuero', '#2a1616'), ('madera', '#33201e'), '#ff5a1e'),
    (('acero', '#34304e'), ('oro', '#c79cff'), ('cuero', '#14121e'), ('acero', '#26223a'), '#b46cff'),
    (('acero', '#f2e8d4'), ('oro', '#ffce5a'), ('cuero', '#2a2038'), ('acero', '#e0d2b4'), '#ffe9a0'),
]
FILO = [
    poli((.50, 0), (.50, .82), (0, 1), esp=True),
    poli((.40, 0), (.66, .07), (.52, .20), (.62, .84), (0, 1), esp=True),
    None,
    poli((.40, 0), (.54, .15), (.36, .21), (.54, .37), (.38, .43), (.50, .60), (.34, .66), (.38, .84), (0, 1), esp=True),
    poli((.30, 0), (.66, .12), (.50, .34), (.60, .40), (.42, .78), (.05, 1.0), (-.28, .80), (-.34, .55), (-.58, .45), (-.42, .20), (-.52, .10), (-.30, 0)),
    poli((.26, 0), (.30, .17), (.70, .08), (.36, .30), (.32, .47), (.56, .42), (.30, .60), (.25, .86), (0, 1), esp=True),
    poli(*[(.46 - .16 * k / 14 + (.09 if k % 2 else -.05), k / 15) for k in range(14)], (.16, .95), (0, 1), esp=True),
    poli((.22, 0), (.24, .06), (.64, .10), (.80, .20), (.56, .30), (.42, .34), (.40, .82), (0, 1), esp=True),
    poli((.44, 0), (.74, .06), (.60, .17), (.46, .26), (.54, .80), (0, 1), esp=True),
]
_c = curva([(-.42, 0), (-.36, .30), (-.06, .58), (.02, .84), (-.34, 1.02)], 5)
_d = curva([(-.34, 1.02), (.34, .92), (.70, .70), (.60, .38), (.42, 0)], 5)
FILO[2] = poli(*np.concatenate([_d[::-1], _c[::-1][1:-1]]))


class Paleta:
    def __init__(s, r):
        a, b, c, d, l = PAL[r]
        s.r = r
        s.me, s.bo, s.ma, s.as_ = mat(*a), mat(*b), mat(*c), mat(*d)
        s.luz, s.suave = luz(l, .95), luz(l, .55)
        s.gema = mat('cristal', l, emite=.45, cluz=l, frec=.8)
        s.cl = l


def nuevo(n, L, r):
    m = Modelo(n, L=L, semilla=r + 1)
    m.pal = Paleta(r)
    return m


def hoja_arma(m, y, l, w, gr=None, x=0., R=None, r=None, runas=True, k=1.):
    """Hoja con doble bisel; las regiones altas llevan grabados de luz."""
    q, r = m.pal, m.pal.r if r is None else r
    R = np.eye(3) if R is None else R
    gr = gr or w * .13
    p = m.parte(q.me, k=.002)
    f = FILO[r] * [w, l]
    o = v3(x, y, 0)
    p.prisma(f, o, gr, R, bisel=.42 if r != 4 else .6)
    if r in (0, 1, 8):  # acanaladura
        p.prisma(poli((w * .10, l * .03), (w * .08, l * .62), (0, l * .72), esp=True), o, gr * 3, R, op='p', off=0, rel=-gr * .45, mat=q.bo if r != 0 else None)
    if r == 2:
        p.prisma(FILO[2] * [w * .55, l * .82] + [-w * .02, l * .05], o, gr * 3, R, op='p', rel=-gr * .25)
    if r == 3:
        s = m.parte(mat('limo', '#7a9a3a', emite=.25, cluz='#b6ff3c'))
        for i in range(4):
            a = R @ v3(w * (.3 * (-1) ** i), l * (.12 + .2 * i), gr * .6)
            s.elipse(o + a, v3(.09, .05, .05) * w * 1.6)
    if r == 5 and runas:
        p.prisma(poli((w * .07, l * .05), (w * .05, l * .8), esp=True), o, gr * 3, R, op='p', rel=-gr * .4, mat=q.suave)
    if r == 6:
        p.prisma(poli((w * .10, l * .04), (w * .14, l * .2), (w * .05, l * .35), (w * .10, l * .5), (w * .03, l * .75), (0, l * .9), esp=True), o, gr * 3, R, op='p', rel=-gr * .5, mat=mat('lava', '#3a1c14', cluz='#ff7a1a', frec=3, emite=.35))
        s = m.parte(q.bo)
        for i in range(3):
            for g in (-1, 1):
                b = R @ v3(g * w * .40, l * (.10 + .13 * i), 0)
                s.tubo(o + b * .9, o + b + R @ v3(g * w * .30, l * .01, 0), o + b + R @ v3(g * w * .45, l * .09, 0), gr * .9, gr * .1)
    if r == 7:
        p.elipse(o + R @ v3(0, l * .20, 0), v3(w * .34, w * .34, 1), R, op='-', mat=q.luz)
        s = m.parte(q.luz)
        s.toro(o + R @ v3(0, l * .20, 0), w * .34, gr * .5, R=R @ rot(x=90))
        p.prisma(poli((w * .05, l * .36), (w * .035, l * .85), esp=True), o, gr * 3, R, op='p', rel=-gr * .5, mat=q.luz)
    if r == 8:
        p.prisma(poli((w * .10, l * .10), (w * .13, l * .22), (w * .09, l * .70), (0, l * .80), esp=True), o, gr * 6, R, op='-', mat=q.bo)
        s = m.parte(q.luz)
        s.prisma(poli((w * .055, l * .10), (w * .07, l * .22), (w * .05, l * .70), (0, l * .79), esp=True), o, gr * .55, R, bisel=.5)
    return p


def mango(m, y0, y1, r, anillos=2, asta=False, fz=1.):
    q = m.pal
    p = m.parte(q.as_ if asta else q.ma, k=.004)
    if asta and q.r in (3,):  # raíz retorcida
        n = 5
        for i in range(n):
            a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
            d = .35 * r * (-1) ** i
            p.tubo((0, a, 0), (d * 2, (a + b) / 2, d), (0, b, 0), r * (1.05 - .1 * (i % 2)), r * .95)
    else:
        p.cil((0, y0, 0), (0, y1, 0), r, r * .95, .002, fz)
        if not asta:
            for i in range(int((y1 - y0) / (r * 1.5))):
                p.plano((0, y0 + r * (1 + 1.5 * i), 0), (0, 1, .35), op='p', modo=2, off=r * .22, rel=-r * .16)
    b = m.parte(q.bo)
    for i in range(anillos):
        y = y0 + (y1 - y0) * (i + .5 if asta else i * 1.0) / max(1, anillos - (0 if asta else 1))
        b.cil((0, y - r * .5, 0), (0, y + r * .5, 0), r * 1.28, None, r * .2, fz)
    return p


def pomo(m, y, r):
    q, R = m.pal, m.pal.r
    p = m.parte(q.bo, k=.003)
    if R in (0, 1):
        p.elipse((0, y - r * .5, 0), (r, r * .8, r)) if R == 0 else p.caja((0, y - r * .5, 0), (r, r * .75, r * .8), r * .2, tx=-.25)
    elif R in (2, 7, 8):
        p.toro((0, y - r * 1.1, 0), r * .9, r * .28, (0, 0, 1))
        m.parte(q.luz).elipse((0, y - r * 1.1, 0), r * .5)
    elif R == 5:
        calavera(m, (0, y - r * 1.0, 0), r * 1.25, mat('hueso'), 'cuerpo', None, ojos_=q.luz)
    elif R == 6:
        for i in range(3):
            a = i * 2.094
            d = v3(np.cos(a), 0, np.sin(a)) * r
            p.tubo((0, y, 0), d * 1.3 + v3(0, y - r * .8, 0), d * .3 + v3(0, y - r * 2.2, 0), r * .45, r * .05)
        m.parte(q.luz).elipse((0, y - r * 1.1, 0), r * .55)
    else:
        m.parte(q.gema).elipse((0, y - r * .8, 0), (r * .8, r * 1.2, r * .8))
        p.cil((0, y - r * .3, 0), (0, y + r * .2, 0), r * .9, r * .7, r * .1)


def guarda_(m, y, w, gr):
    q, R = m.pal, m.pal.r
    p = m.parte(q.bo, k=.003)
    if R == 0:
        p.caja((0, y, 0), (w, gr * .8, gr), gr * .4)
        for s in (-1, 1):
            p.elipse((s * w, y, 0), gr * 1.15)
    elif R == 1:
        p.prisma(poli((w * .5, -gr * 1.6), (w, -gr * .4), (w, gr * 1.8), (w * .4, gr * 1.2), esp=True), (0, y, 0), gr * 1.2, bisel=1.2)
        glifo(p, (0, y, gr), gr * 1.4, q.suave, tipo=1, e=.5, prof=gr)
    elif R == 2:
        p.tubo((-w, y + w * .55, 0), (0, y - w * .55, 0), (w, y + w * .55, 0), gr * 1.0, gr * .55)
        p.cil((0, y, -gr * 1.6), (0, y, gr * 1.6), gr * 2.2, None, gr * .4)
        m.parte(q.luz).elipse((0, y, 0), (gr * 1.3, gr * 1.3, gr * 2.0))
    elif R == 3:
        for i, s in ((0, -1), (1, 1), (2, -1), (3, 1)):
            p.tubo((0, y, 0), (s * w * .6, y - gr * (1 + i), gr * (i - 1.5) * .4), (s * w * (1.05 - .1 * i), y + gr * (3 - i), 0), gr * .9, gr * .2)
    elif R == 4:
        for i in range(5):
            a = np.radians(-80 + 40 * i)
            d = v3(np.sin(a), np.cos(a) * .55, 0)
            m.parte(q.gema).prisma(poli((gr * .9, 0), (gr * .6, w * .7), (0, w * (1.0 if i in (0, 4) else .6)), esp=True), (0, y, 0), gr * .9, base_y(d), bisel=.7)
        p.elipse((0, y, 0), gr * 1.8)
    elif R == 5:
        calavera(m, (0, y + gr * .6, gr * .9), gr * 2.6, mat('hueso'), 'cuerpo', None, ojos_=q.luz, mandibula=False)
        for s in (-1, 1):
            p.tubo((0, y, 0), (s * w * .6, y + gr, 0), (s * w, y + w * .55, 0), gr * 1.0, gr * .15)
    elif R == 6:
        for s in (-1, 1):
            f = ala(w * 1.25, 4)
            p.prisma(f if s > 0 else poli(*(f * [-1, 1])), (0, y - gr, 0), gr * .6, bisel=.4)
        p.elipse((0, y, 0), (gr * 1.8, gr * 2.2, gr * 1.6))
        m.parte(q.luz).elipse((0, y, 0), (gr * 1.0, gr * 1.6, gr * 1.75))
    elif R == 7:
        p.prisma(luna(w * .95), (0, y + w * .40, 0), gr * .7, bisel=.5)
        m.parte(q.luz).elipse((0, y + gr * .2, 0), (gr * 1.2, gr * 1.6, gr * 1.6))
    else:
        for s in (-1, 1):
            f = ala(w * 1.35, 5)
            p.prisma(f if s > 0 else poli(*(f * [-1, 1])), (0, y - gr * 1.2, 0), gr * .6, bisel=.35)
        p.prisma(estrella(8, gr * 3.6, gr * 2.2), (0, y, 0), gr * 1.3, bisel=.8)
        m.parte(q.luz).elipse((0, y, 0), (gr * 1.5, gr * 1.5, gr * 1.8))


# ───────────────────────── armas ─────────────────────────
def espada(r):
    m = nuevo('espada', 1.2, r)
    mango(m, -.10, .10, .017)
    pomo(m, -.10, .028)
    guarda_(m, .115, .12, .017)
    hoja_arma(m, .13, .84 + .03 * (r == 8), .115 + .012 * (r in (1, 6, 7, 8)))
    return m


def mandoble(r):
    m = nuevo('mandoble', 1.8, r)
    mango(m, -.26, .16, .020, 3)
    pomo(m, -.26, .038)
    guarda_(m, .18, .20, .025)
    hoja_arma(m, .20, 1.28, .185 + .03 * (r in (1, 6, 7, 8)))
    return m


def dagas(r):
    m = nuevo('daga', .62, r)
    mango(m, -.065, .065, .0145)
    pomo(m, -.065, .021)
    guarda_(m, .075, .066, .0115)
    hoja_arma(m, .085, .40, .075)
    return m


def garras(r):
    m = nuevo('garra', .6, r)
    q = m.pal
    p = m.parte(q.ma)
    p.caja((0, .035, .030), (.052, .050, .016), .012)
    b = m.parte(q.bo)
    b.prisma(poli((.058, -.03), (.066, .04), (.035, .085), (0, .07), esp=True), (0, .02, .050), .010, bisel=.7)
    b.toro((0, -.02, 0), .046, .010, fz=1.15)
    if r > 3:
        m.parte(q.luz).elipse((0, .035, .060), (.016, .022, .010))
    c = m.parte(q.me)
    n = 3 if r < 7 else 4
    for i in range(n):
        x = (i - (n - 1) / 2) * (.040 if n == 3 else .030)
        l = .34 + .03 * (1 - abs(i - (n - 1) / 2)) + .02 * r / 8
        f = curva([(-.020, 0), (-.026, l * .4), (.012, l * .8), (.05, l)], 4)
        g = curva([(.05, l), (.034, l * .66), (.022, l * .3), (.024, 0)], 4)
        pol = poli(*np.concatenate([f, g[1:]])[::-1])
        c.prisma(pol, (x, .055, .050), .0065, rot(y=-90), bisel=.5)
        if r >= 5:
            c.prisma(pol * [.35, .8], (x, .06, .050), .02, rot(y=-90), op='p', mat=q.suave, rel=-.001)
    return m


def cabeza_hacha(m, y, w, h, doble):
    """Hojas de hacha a un lado o a los dos."""
    q, r = m.pal, m.pal.r
    b = curva([(.02, -.22), (.34, -.34), (.62, -.62)], 4)
    c = curva([(.62, -.62), (.95, -.25), (1.0, .10), (.86, .45), (.60, .74)], 5)
    d = curva([(.60, .74), (.36, .34), (.02, .24)], 4)
    F = np.concatenate([b, c[1:], d[1:]])
    if r == 1:
        F = np.array([(.02, -.26), (.30, -.30), (.42, -.62), (.86, -.70), (1., -.40), (1., .42), (.86, .72), (.42, .64), (.30, .32), (.02, .28)])
    elif r == 2:
        F = np.concatenate([curva([(.02, -.16), (.5, -.12), (.62, -.80)], 5), curva([(.62, -.80), (1.02, -.30), (1.02, .34), (.62, .84)], 6)[1:], curva([(.62, .84), (.5, .16), (.02, .20)], 5)[1:]])
    elif r == 3:
        F = np.array([(.02, -.24), (.28, -.26), (.38, -.60), (.52, -.50), (.60, -.80), (.80, -.50), (.92, -.52), (.90, -.2), (1.04, -.05), (.92, .12), (1., .36), (.80, .38), (.78, .66), (.52, .50), (.36, .28), (.02, .22)])
    elif r == 4:
        F = np.array([(.02, -.26), (.4, -.36), (.70, -.86), (.80, -.44), (1.06, -.30), (.96, .06), (1.10, .34), (.80, .46), (.66, .90), (.42, .36), (.02, .26)])
    elif r == 5:
        F = np.concatenate([curva([(.02, -.20), (.30, -.36), (.38, -.92)], 5), curva([(.38, -.92), (.90, -.5), (1.04, .0), (.86, .42), (.62, .60)], 5)[1:], np.array([(.52, .40), (.58, .24), (.40, .26), (.34, .10), (.02, .22)])])
    elif r == 6:
        F = np.array([(.02, -.26), (.30, -.24), (.30, -.62), (.52, -.46), (.72, -.86), (.88, -.44), (1.06, -.30), (.98, 0), (1.10, .26), (.88, .40), (.80, .84), (.54, .46), (.36, .66), (.30, .24), (.02, .26)])
    elif r >= 7:
        F = np.concatenate([curva([(.02, -.16), (.34, -.20), (.44, -.90)], 5), curva([(.44, -.90), (.98, -.52), (1.08, .06), (.90, .56), (.40, .98)], 7)[1:], curva([(.40, .98), (.70, .40), (.60, .10), (.36, .22), (.02, .20)], 5)[1:]])
    F = poli(*(F * [w, h]))
    p = m.parte(q.me, k=.004)
    for s in ((1, -1) if doble else (1,)):
        G = F if s > 0 else poli(*(F * [-1, 1]))
        p.prisma(G, (0, y, 0), .024, bisel=.22)
        c = G.mean(0)
        p.prisma((G - c) * .84 + c, (0, y, 0), .1, op='p', modo=2, off=.006, rel=.002, mat=q.bo)
        if r in (5, 6, 7, 8):
            glifo(p, (s * w * .62, y + .02, .0), h * .20, q.luz, tipo=r, e=.8, prof=.1)
    b = m.parte(q.bo, k=.006)
    b.cil((0, y - h * .32, 0), (0, y + h * .34, 0), .034, .030, .006)
    if not doble:
        if r in (0, 1, 2):
            b.caja((-.05, y, 0), (.045, h * .14, .026), .008, tx=0)
        else:
            b.tubo((0, y, 0), (-w * .5, y + h * .1, 0), (-w * .72, y - h * .25, 0), .030, .003)
    if r > 2:
        t = m.parte(q.me if r != 5 else q.bo)
        t.prisma(poli((.028, 0), (.034, .05), (0, .20 + .01 * r), esp=True), (0, y + h * .30, 0), .012, bisel=.45)
    if r > 5:
        m.parte(q.luz).elipse((0, y, 0), (.026, .034, .042))
    return p


def gran_hacha(r):
    m = nuevo('hacha', 1.7, r)
    mango(m, -.55, .92, .021, 3, asta=True)
    mango(m, -.42, .10, .024, 2)
    pomo(m, -.55, .034)
    cabeza_hacha(m, .74, .34 + .03 * (r > 4), .27 + .02 * (r > 4), r in (1, 4, 6, 7, 8))
    return m


def cabeza_martillo(m, y, w, h):
    """Cabeza a lo largo de X; w = semilargo, h = semialto."""
    q, r = m.pal, m.pal.r
    b = m.parte(q.bo, k=.006)
    if r == 0:
        p = m.parte(mat('madera', '#7a5636'), k=.004)
        p.cil((-w, y, 0), (w, y, 0), h, None, .012)
        b = m.parte(q.me)
        for x in (-.72, 0, .72):
            b.cil((x * w - .018, y, 0), (x * w + .018, y, 0), h * 1.07, None, .004)
        for s in (-1, 1):
            for i in range(6):
                b.elipse((s * w, y + h * .6 * np.sin(i * 1.047), h * .6 * np.cos(i * 1.047)), .012)
    elif r == 1:
        p = m.parte(q.me, k=.006)
        p.caja((0, y, 0), (w * .62, h * .72, h * .72), .012)
        for s in (-1, 1):
            p.caja((s * w * .76, y, 0), (w * .24, h, h), .02, tx=0)
            b.caja((s * w * .55, y, 0), (.018, h * 1.02, h * 1.02), .008)
        for z in (-1, 1):
            glifo(p, (0, y, z * h * .72), h * .45, q.luz, tipo=1, e=1., prof=.03)
    elif r == 2:
        p = m.parte(mat('sillar', '#c8a468', frec=1.6), k=.004)
        p.caja((0, y, 0), (w * .9, h * .84, h * .8), .018)
        for s in (-1, 1):
            b.caja((s * w * .84, y, 0), (.03, h * .95, h * .92), .012)
            b.prisma(EMBLEMAS['sol'](h * .55), (0, y, s * h * .8), .012, bisel=.6)
        m.parte(q.luz).elipse((0, y, 0), (h * .24, h * .24, h * .90))
    elif r == 3:
        p = m.parte(mat('roca', '#66684a', frec=1.6, rel=.6), k=.04)
        p.elipse((-.35 * w, y, 0), (w * .72, h * 1.0, h * .9)).elipse((.4 * w, y + .01, 0), (w * .64, h * .92, h * .95))
        t = m.parte(q.as_, k=.006)
        for i in range(5):
            a = i * 1.257
            t.tubo((0, y - h * 1.2, 0), (w * .8 * np.cos(a), y, h * 1.25 * np.sin(a)), (w * .3 * np.cos(a + .6), y + h * 1.1, h * .3 * np.sin(a)), .022, .008)
        m.parte(mat('limo', '#8aa83a', emite=.3, cluz=q.cl)).elipse((w * .3, y + h * .6, h * .35), (w * .3, h * .3, h * .4))
    elif r == 4:
        p = m.parte(mat('hielo', '#7ec0ea', frec=1.5), k=.003)
        p.prisma(poli((w, h * .55), (w * .86, h * 1.05), (w * .3, h * .8), esp=True).tolist() + poli((w, -h * .55), (w * .8, -h), (w * .3, -h * .8), esp=True).tolist(), (0, y, 0), .01) if False else p.caja((0, y, 0), (w * .95, h * .86, h * .82), .01, tx=0)
        for i in range(8):
            s = 1 if i % 2 else -1
            a = i * .8
            p.prisma(poli((.04, 0), (.03, .09), (0, .15), esp=True), (s * w * .8, y + h * .5 * np.cos(a), h * .5 * np.sin(a)), .035, base_y((s, .5 * np.cos(a), .5 * np.sin(a))), bisel=.7)
        b.cil((-.05, y, 0), (.05, y, 0), h * 1.1, None, .01)
        m.parte(q.luz).elipse((0, y, 0), (.05, h * .5, h * 1.12))
    elif r == 5:
        calavera(m, (0, y + .01, .02), h * 1.45, mat('hueso'), 'cuerpo', None, ojos_=q.luz)
        p = m.parte(mat('hueso', '#b8a888'), k=.02)
        for s in (-1, 1):
            p.caps((s * w * .35, y, -.01), (s * w * .85, y, -.01), h * .42, h * .5).elipse((s * w * .92, y + h * .3, 0), h * .42).elipse((s * w * .92, y - h * .3, 0), h * .42)
        b.toro((0, y - h * .9, 0), .05, .015)
    elif r == 6:
        p = m.parte(mat('lava', '#3a2422', frec=1.3, cluz='#ff7a1a'), k=.02)
        p.caja((0, y, 0), (w * .82, h * .86, h * .86), .04)
        for s in (-1, 1):
            for i in range(4):
                a = i * 1.571 + .785
                d = v3(0, np.cos(a), np.sin(a))
                b.tubo(v3(0, y, 0) + d * h * .5, v3(s * w * .55, y, 0) + d * h * 1.45, v3(s * w * 1.08, y, 0) + d * h * .62, .030, .004)
        b.cil((-.05, y, 0), (.05, y, 0), h * 1.12, None, .012)
    elif r == 7:
        p = m.parte(q.me, k=.004)
        p.elipse((0, y, 0), h * 1.05)
        m.parte(q.luz).toro((0, y, 0), h * 1.24, .012, (0, 0, 1))
        for i in range(8):
            a = i * np.pi / 4
            d = v3(np.cos(a), np.sin(a), 0)
            p.prisma(poli((.05, 0), (.03, .10), (0, .20 if i % 4 == 0 else .13), esp=True), v3(0, y, 0) + d * h * 1.0, .035, base_y(d), bisel=.5)
        glifo(p, (0, y, 0), h * .5, q.luz, tipo=4, e=1.2, prof=.3)
    else:
        p = m.parte(q.me, k=.006)
        p.caja((0, y, 0), (w * .55, h * .8, h * .74), .02)
        for s in (-1, 1):
            p.caja((s * w * .78, y, 0), (w * .24, h * 1.05, h * .95), .03, tx=0)
            b.caja((s * w * .55, y, 0), (.02, h * 1.0, h * .92), .008)
            b.prisma(poli(*(ala(h * 1.5, 4) * [s, 1])), (s * w * .1, y + h * .55, 0), .012, bisel=.4)
            b.prisma(EMBLEMAS['sol'](h * .62), (0, y, s * h * .74), .016, bisel=.6)
        m.parte(q.luz).elipse((0, y, 0), (h * .30, h * .30, h * .92)).elipse((w, y, 0), (.02, h * .5, h * .45)).elipse((-w, y, 0), (.02, h * .5, h * .45))
    return p


def gran_martillo(r):
    m = nuevo('martillo', 1.65, r)
    mango(m, -.55, .86, .022, 3, asta=True)
    mango(m, -.42, .08, .025, 2)
    pomo(m, -.55, .036)
    cabeza_martillo(m, .80, .25 + .02 * (r > 4), .125 + .01 * (r > 4))
    if r > 0:
        m.parte(m.pal.bo).cil((0, .94, 0), (0, .98, 0), .03, .012, .004)
    return m


def maza(r):
    m = nuevo('maza', 1.0, r)
    q = m.pal
    mango(m, -.10, .10, .017)
    pomo(m, -.10, .026)
    a = m.parte(q.as_ if r in (0, 3, 5) else q.bo, k=.003)
    a.cil((0, .10, 0), (0, .50, 0), .015, .018, .003)
    y = .58
    p = m.parte(q.me if r != 4 else q.gema, k=.006)
    b = m.parte(q.bo, k=.004)
    if r == 0:
        p = m.parte(mat('madera', '#74502f'), k=.02)
        p.caps((0, .38, 0), (0, .66, 0), .03, .078)
        for i in range(14):
            z, f = -.5 + 1.35 * i / 14, i * 2.4
            d = v3(np.sqrt(1 - z * z) * np.cos(f), z, np.sqrt(1 - z * z) * np.sin(f))
            m.parte(q.me).tubo(v3(0, .64, 0) + d * .06, v3(0, .64, 0) + d * .1, v3(0, .64, 0) + d * .125, .012, .001)
    elif r in (1, 2, 7):
        n = {1: 6, 2: 8, 7: 6}[r]
        f = {1: poli((.02, -.10), (.09, -.07), (.115, .0), (.09, .08), (.02, .11)), 2: poli((.02, -.09), (.06, -.10), (.12, .02), (.05, .10), (.02, .13)), 7: poli((.02, -.11), (.13, -.10), (.08, 0), (.14, .12), (.02, .12))}[r]
        for i in range(n):
            p.prisma(f, (0, y, 0), .012, rot(y=360 * i / n), bisel=.6)
        b.cil((0, y - .11, 0), (0, y - .08, 0), .05, None, .005).cil((0, y + .09, 0), (0, y + .12, 0), .045, .02, .005)
        m.parte(q.luz).elipse((0, y, 0), (.045, .075, .045))
        if r == 7:
            m.parte(q.luz).toro((0, y, 0), .15, .006)
    elif r == 3:
        p = m.parte(mat('roca', '#5f6444', frec=2.4, rel=.5), k=.02)
        p.elipse((0, y, 0), (.085, .11, .085))
        for i in range(5):
            f = i * 1.257
            m.parte(q.as_).tubo((0, y - .16, 0), (.15 * np.cos(f), y, .15 * np.sin(f)), (.03 * np.cos(f + 1), y + .13, .03 * np.sin(f + 1)), .016, .005)
    elif r == 4:
        cristales(m, q.gema, v3(0, y - .06, 0), .24, 9, 'cuerpo', None, (0, 1, 0), ab=.9)
        b.cil((0, y - .11, 0), (0, y - .05, 0), .03, .055, .005)
    elif r == 5:
        calavera(m, (0, y, .01), .105, mat('hueso'), 'cuerpo', None, ojos_=q.luz)
        for s in (-1, 1):
            b.tubo((s * .06, y + .06, 0), (s * .16, y + .08, 0), (s * .13, y + .20, .02), .022, .002)
    elif r == 6:
        p = m.parte(mat('lava', '#3a2422', frec=2.2, cluz='#ff7a1a'), k=.02)
        p.elipse((0, y, 0), (.085, .095, .085))
        for i in range(4):
            f = i * 1.571
            b.tubo((0, y - .13, 0), (.17 * np.cos(f), y - .03, .17 * np.sin(f)), (.05 * np.cos(f), y + .14, .05 * np.sin(f)), .022, .002)
    else:
        p.elipse((0, y, 0), (.07, .07, .07))
        for i in range(8):
            f = i * np.pi / 4
            d = v3(np.cos(f), .0, np.sin(f))
            b.prisma(poli((.035, 0), (.02, .06), (0, .11), esp=True), v3(0, y, 0) + d * .055, .012, base_y(d, (0, 1, 0)), bisel=.5)
        b.prisma(poli((.03, 0), (0, .15), esp=True), (0, y + .05, 0), .018, bisel=.5)
        m.parte(q.luz).toro((0, y, 0), .125, .008).elipse((0, y, 0), (.05, .085, .05))
    return m


def lanza(r):
    m = nuevo('lanza', 2.2, r)
    q = m.pal
    mango(m, -1.0, .84, .017, 4, asta=True)
    mango(m, -.22, .22, .020, 2)
    m.parte(q.bo).cil((0, -1.10, 0), (0, -.98, 0), .004, .022, .003)
    guarda_(m, .84, .10 if r not in (6, 8) else .13, .017)
    hoja_arma(m, .86, .46, .125)
    if r in (0, 1, 2, 8):  # cinta
        t = m.parte(mat('tela', ['#5a7a34', '#8a3a22', '#2a8a86', '', '', '', '', '', '#6a3ad8'][r]))
        for s in (-1, 1):
            t.tubo((0, .78, 0), (s * .09, .74, .02), (s * .07, .46, 0), .012, .020)
    return m


def arco(r):
    m = nuevo('arco', 1.6, r)
    q = m.pal
    p = m.parte(q.as_ if r not in (4, 8) else q.me, k=.008)
    b = m.parte(q.bo, k=.004)
    L, c = .72 + .05 * (r > 5), .24
    for s in (-1, 1):
        if r in (2, 7, 8):  # recurvo
            p.tubo((0, 0, 0), (-.02, s * L * .45, 0), (-c * .9, s * L * .80, 0), .021, .015).tubo((-c * .9, s * L * .80, 0), (-c * 1.25, s * L * .98, 0), (-c * .70, s * L * 1.1, 0), .015, .006)
        else:
            p.tubo((0, 0, 0), (.0, s * L * .60, 0), (-c, s * L, 0), .022, .008)
        b.caja((-.004, s * .085, 0), (.026, .014, .022), .005)
        y = s * L * .55
        if r in (1, 6, 8):
            f = ala(.24 if r != 1 else .15, 4)
            b.prisma(poli(*(f * [1, s])), (.0, y * .55, 0), .008, rot(z=s * 18), bisel=.4)
        if r == 3:
            for i in range(3):
                b.tubo((-.02 * i, s * (.18 + .15 * i), 0), (.05, s * (.24 + .15 * i), .02), (.03, s * (.32 + .15 * i), 0), .008, .001)
        if r == 4:
            for i in range(4):
                m.parte(q.gema).prisma(poli((.018, 0), (0, .12 - .015 * i), esp=True), (-.012 * i * i * .8, s * (.12 + .14 * i), 0), .014, base_y((1, s * .8, 0)), bisel=.7)
        if r == 5:
            for i in range(5):
                b.elipse((-.010 * i * i, s * (.12 + .115 * i), 0), (.028, .022, .026))
        if r == 7:
            m.parte(q.luz).toro((-.06, s * L * .55, 0), .055, .006, (0, 0, 1))
        x1 = -c if r not in (2, 7, 8) else -c * .70
        y1 = s * (L if r not in (2, 7, 8) else L * 1.1)
        m.parte(q.suave if r > 3 else mat('soga', '#d8cba8')).caps((x1, y1, 0), (-c * 1.02, 0, 0), .0032, .0032)
    m.parte(q.ma).cil((0, -.075, 0), (0, .075, 0), .026, None, .006)
    if r > 3:
        m.parte(q.luz).elipse((.026, 0, 0), (.010, .022, .014))
    return m


def ballesta(r):
    m = nuevo('ballesta', 1.1, r)
    q = m.pal
    p = m.parte(q.as_ if r not in (4,) else q.bo, k=.01)
    p.caja((0, .12, 0), (.024, .33, .030), .008).caja((0, -.24, -.02), (.022, .10, .045), .012, tz=-.25)
    b = m.parte(q.bo, k=.004)
    b.caja((0, .43, 0), (.045, .035, .038), .01)
    b.tubo((0, -.03, -.03), (0, -.05, -.09), (0, .06, -.06), .008, .006)
    a = m.parte(q.me, k=.006)
    w = .34 + .02 * (r > 4)
    for s in (-1, 1):
        a.tubo((0, .43, 0), (s * w * .6, .52 if r != 2 else .44, 0), (s * w, .30, 0), .024, .010)
        if r in (1, 6, 8):
            b.prisma(poli(*(ala(.26, 4) * [s, 1])), (s * .05, .42, .0), .008, rot(z=-s * 14), bisel=.4)
        if r in (3, 5):
            for i in range(3):
                b.tubo((s * (.10 + .08 * i), .47 - .03 * i, 0), (s * (.12 + .08 * i), .54 - .03 * i, 0), (s * (.16 + .08 * i), .58 - .04 * i, 0), .010, .001)
        if r == 4:
            for i in range(3):
                m.parte(q.gema).prisma(poli((.020, 0), (0, .12), esp=True), (s * (.08 + .09 * i), .46 - .035 * i, 0), .016, base_y((s * .4, 1, 0)), bisel=.7)
        if r == 7:
            m.parte(q.luz).toro((s * w * .55, .42, 0), .045, .006, (0, 0, 1))
        m.parte(q.suave if r > 3 else mat('soga', '#d8cba8')).caps((s * w, .30, .012), (0, .14, .036), .0035, .0035)
    f = m.parte(q.me)  # virote
    f.caps((0, .14, .042), (0, .52, .042), .007, .007).prisma(poli((.022, 0), (0, .07), esp=True), (0, .52, .042), .008, bisel=.5)
    if r > 2:
        m.parte(q.luz).elipse((0, .30, .034), (.012, .03, .012))
    if r == 5:
        calavera(m, (0, .48, .02), .06, mat('hueso'), 'cuerpo', None, ojos_=q.luz, mandibula=False)
    return m


def cabeza_baston(m, y, s):
    """Remate de bastones y varitas; s = escala."""
    q, r = m.pal, m.pal.r
    b = m.parte(q.bo if r != 0 else q.as_, k=.006 * s)
    if r in (0, 3):  # raíces que abrazan un cristal
        for i in range(5 if r else 4):
            a = i * 2 * np.pi / (5 if r else 4)
            d = v3(np.cos(a), 0, np.sin(a))
            m.parte(q.as_).tubo((0, y - .06 * s, 0), v3(0, y + .10 * s, 0) + d * .20 * s, v3(0, y + .28 * s, 0) + d * (.05 if r else .09) * s, .024 * s, .007 * s)
        if r == 0:
            m.parte(q.gema).prisma(poli((.05, 0), (.03, .10), (0, .14), (-.03, .10), (-.05, 0), (0, -.12)) * s, (0, y + .11 * s, 0), .05 * s, bisel=.9)
        else:
            calavera(m, (0, y + .11 * s, .0), .085 * s, mat('hueso', '#a8a47a'), 'cuerpo', None, ojos_=q.luz)
    elif r == 1:
        for i in range(4):
            a = i * np.pi / 2 + .785
            d = v3(np.cos(a), 0, np.sin(a)) * .062 * s
            b.caps(v3(0, y, 0) + d, v3(0, y + .20 * s, 0) + d, .011 * s)
        b.cil((0, y - .02 * s, 0), (0, y + .01 * s, 0), .06 * s, .085 * s, .006 * s).cil((0, y + .19 * s, 0), (0, y + .28 * s, 0), .088 * s, .015 * s, .006 * s)
        m.parte(q.luz).elipse((0, y + .10 * s, 0), (.042 * s, .07 * s, .042 * s))
    elif r == 2:
        b.prisma(EMBLEMAS['sol'](.15 * s), (0, y + .13 * s, 0), .016 * s, bisel=.5)
        b.toro((0, y + .13 * s, 0), .10 * s, .012 * s, (0, 0, 1))
        m.parte(q.luz).elipse((0, y + .13 * s, 0), (.055 * s, .055 * s, .030 * s))
        for g in (-1, 1):
            b.tubo((0, y - .05 * s, 0), (g * .22 * s, y - .02 * s, 0), (g * .19 * s, y + .16 * s, 0), .018 * s, .003 * s)
    elif r == 4:
        cristales(m, q.gema, v3(0, y + .01 * s, 0), .30 * s, 7, 'cuerpo', None, (0, 1, 0), ab=.55)
        b.cil((0, y - .05 * s, 0), (0, y + .02 * s, 0), .022 * s, .06 * s, .006 * s)
        b.toro((0, y + .13 * s, 0), .13 * s, .009 * s, (.25, 1, 0))
    elif r == 5:
        calavera(m, (0, y + .08 * s, .01 * s), .115 * s, mat('hueso'), 'cuerpo', None, ojos_=q.luz)
        for g in (-1, 1):
            b.tubo((g * .06 * s, y + .13 * s, 0), (g * .23 * s, y + .14 * s, -.02 * s), (g * .17 * s, y + .34 * s, .02 * s), .028 * s, .003 * s)
        m.parte(luz(q.cl, .8)).prisma(EMBLEMAS['llama'](.10 * s), (0, y + .28 * s, -.01 * s), .03 * s, bisel=.7)
    elif r == 6:
        for i in range(4):
            a = i * np.pi / 2 + .785
            d = v3(np.cos(a), 0, np.sin(a))
            b.tubo((0, y - .08 * s, 0), v3(0, y + .08 * s, 0) + d * .24 * s, v3(0, y + .27 * s, 0) + d * .05 * s, .034 * s, .003 * s)
        m.parte(mat('lava', '#5a1c10', emite=.55, cluz='#ff8a2a', frec=2)).elipse((0, y + .11 * s, 0), .085 * s)
    elif r == 7:
        b.prisma(luna(.18 * s), (0, y + .20 * s, 0), .020 * s, bisel=.5)
        m.parte(mat('liso', '#0a0812', rug=.2)).elipse((0, y + .19 * s, 0), .072 * s)
        m.parte(q.luz).toro((0, y + .19 * s, 0), .092 * s, .009 * s, (0, 0, 1))
        b.cil((0, y - .04 * s, 0), (0, y + .02 * s, 0), .024 * s, .034 * s, .004 * s)
    else:
        for g in (-1, 1):
            b.prisma(poli(*(ala(.30 * s, 5) * [g, 1])), (0, y + .02 * s, 0), .012 * s, bisel=.35)
        b.toro((0, y + .20 * s, 0), .17 * s, .010 * s, (0, 0, 1))
        for i in range(8):
            a = i * np.pi / 4
            d = v3(np.cos(a), np.sin(a), 0)
            b.prisma(poli((.02 * s, 0), (0, (.09 if i % 2 == 0 else .05) * s), esp=True), v3(0, y + .20 * s, 0) + d * .17 * s, .010 * s, base_y(d), bisel=.5)
        m.parte(q.luz).prisma(poli((.05, 0), (0, .13), (-.05, 0), (0, -.13)) * s, (0, y + .20 * s, 0), .05 * s, bisel=.9)


def baston(r):
    m = nuevo('baston', 1.9, r)
    mango(m, -.85, .62, .018, 4, asta=True)
    mango(m, -.14, .14, .021, 2)
    m.parte(m.pal.bo).cil((0, -.90, 0), (0, -.82, 0), .010, .024, .004)
    cabeza_baston(m, .64, 1.05)
    return m


def varita(r):
    m = nuevo('varita', .8, r)
    mango(m, -.07, .07, .013)
    pomo(m, -.07, .018)
    a = m.parte(m.pal.as_ if m.pal.r != 4 else m.pal.bo, k=.004)
    a.tubo((0, .06, 0), (.008, .16, 0), (0, .27, 0), .012, .009)
    cabeza_baston(m, .28, .52)
    return m


def guadana(r):
    m = nuevo('guadana', 2.1, r)
    q = m.pal
    mango(m, -.80, .92, .018, 4, asta=True)
    mango(m, -.20, .16, .021, 2)
    m.parte(q.bo).cil((0, -.88, 0), (0, -.78, 0), .004, .023, .003)
    y = .90
    l, h = .74 + .05 * (r > 5), .30 + .03 * (r > 4)
    a = curva([(-.03, .10), (.30, .20), (.68, .02), (1.0, -.62)], 7)
    b = curva([(1.0, -.62), (.62, -.24), (.28, -.10), (-.03, -.12)], 7)
    F = np.concatenate([a, b[1:]])
    if r in (3, 5):
        F = np.concatenate([a, [(.80, -.40), (.84, -.18), (.66, -.26), (.64, -.06), (.44, -.18), (.40, .0), (.22, -.12), (-.03, -.12)]])
    if r == 4:
        F = np.array([(-.03, .12), (.22, .32), (.34, .16), (.56, .22), (.70, -.02), (.86, -.12), (1.0, -.66), (.70, -.28), (.40, -.10), (-.03, -.14)])
    if r == 6:
        F = np.concatenate([[(-.03, .12), (.10, .34), (.22, .18), (.36, .36), (.46, .14), (.64, .24), (.70, .0)], a[-6:], b[1:]])
    F = poli(*(F * [l, h * 1.5])[::-1])
    p = m.parte(q.me, k=.004)
    p.prisma(F, (0, y, 0), .016, bisel=.22)
    c = F.mean(0)
    p.prisma(F, (0, y, 0), .1, op='p', modo=2, off=.010, rel=-.0015, mat=q.suave if r > 4 else None)
    b_ = m.parte(q.bo, k=.006)
    b_.cil((0, y - .10, 0), (0, y + .10, 0), .032, .026, .005)
    if r == 5 or r == 0 and False:
        calavera(m, (0, y, .012), .085, mat('hueso'), 'cuerpo', None, ojos_=q.luz)
    elif r in (6, 8):
        b_.prisma(poli(*(ala(.28, 4) * [-1, 1])), (0, y - .02, 0), .010, bisel=.4)
        m.parte(q.luz).elipse((0, y, 0), (.026, .040, .040))
    elif r == 7:
        b_.prisma(luna(.15), (-.02, y + .02, 0), .012, rot(z=90), bisel=.5)
        m.parte(q.luz).elipse((0, y, 0), .042)
        m.parte(q.luz).toro((l * .32, y + .02, 0), .05, .005, (0, 0, 1))
    else:
        b_.tubo((0, y, 0), (-.10, y + .04, 0), (-.16, y - .06, 0), .022, .003)
    b_.prisma(poli((.02, 0), (0, .12 + .01 * r), esp=True), (0, y + .09, 0), .012, bisel=.5)
    return m


# ───────────────────────── mano secundaria ─────────────────────────
CONTORNO = [
    disco(.30, 28), poli((.24, .26), (.29, .10), (.27, -.18), (.15, -.30), esp=True), disco(.29, 26, .86), poli((.10, .34), (.26, .26), (.30, .04), (.20, -.22), (0, -.36), esp=True),
    poli((.12, .30), (.30, .34), (.27, .06), (.31, -.04), (.16, -.30), (0, -.42), esp=True), poli((0, .30), (.14, .36), (.27, .24), (.26, -.06), (.13, -.34), (0, -.44), esp=True),
    poli((0, .28), (.12, .36), (.32, .40), (.25, .16), (.31, .02), (.19, -.22), (0, -.46), esp=True), poli((0, .34), (.10, .30), (.30, .38), (.28, .02), (.17, -.26), (0, -.46), esp=True),
]


def escudo(r):
    m = nuevo('escudo', 1.1, r)
    q = m.pal
    F = CONTORNO[r]
    p = m.parte(mat('madera', '#7a5533') if r in (0,) else (q.me if r != 3 else mat('quitina', '#4a5a34')), k=.004)
    p.prisma(F, (0, 0, 0), .016, curva=.62, bisel=.6)
    p.prisma(F, (0, 0, 0), .2, curva=.62, op='p', modo=2, off=.030, rel=.007, mat=q.bo)
    b = m.parte(q.bo, k=.006)
    em = ['', 'martillo', 'sol', 'hoja', 'rombo', '', 'llama', 'luna'][r]
    if r == 0:
        b.elipse((0, 0, .01), (.075, .075, .05))
        for i in range(8):
            a = i * np.pi / 4
            b.elipse((.265 * np.cos(a), .265 * np.sin(a), -.035), .013)
        p.prisma(poli((.02, -.3), (.02, .3), (-.02, .3), (-.02, -.3)), (0, 0, 0), .2, op='p', mat=q.bo, rel=.003)
    elif r == 5:
        calavera(m, (0, .02, .02), .15, mat('hueso'), 'cuerpo', None, ojos_=q.luz)
    else:
        b.prisma(EMBLEMAS[em](.145 if em != 'luna' else .13), (0, .02, .012), .018, bisel=.7)
        if r > 1:
            m.parte(q.luz).elipse((0, .02 if em != 'luna' else .05, .024), (.030, .036, .022))
    if r in (1, 2, 7):
        for i in range(6 if r != 1 else 4):
            a = i * 2 * np.pi / (6 if r != 1 else 4) + .52
            b.elipse((.21 * np.cos(a), .22 * np.sin(a) - .02 * (r == 7), -.015), .014)
    if r in (4, 6):
        for s in (-1, 1):
            for i in range(3):
                o = v3(s * (.27 - .03 * i), .28 - .20 * i, -.05)
                (m.parte(q.gema) if r == 4 else b).tubo(o, o + v3(s * .05, .02, .02), o + v3(s * .09, .09, .01), .024, .002)
    if r == 3:
        for i in range(4):
            s = (-1) ** i
            m.parte(q.as_).tubo((s * .05, -.30, .02), (s * .24, -.1 + .1 * i, .03), (-s * .1, .20 + .03 * i, .01), .014, .004)
    m.parte(q.ma).toro((0, 0, -.05), .055, .012, (1, 0, 0))
    return m


def trofeo(r):
    m = nuevo('trofeo', .6, r)
    q = m.pal
    hu = mat('hueso', ['#cdbb94', '#c4b28e', '#dcc48e', '#a8a878', '#dfe6ea', '#d8ceb0', '#8a4a3a', '#6a5a8a'][r])
    calavera(m, (0, 0, 0), .16, hu, 'cuerpo', None, ojos_=q.luz if r > 2 else None)
    b = m.parte(q.bo, k=.004)
    h = m.parte(hu.de(color='#8a7452') if r < 4 else q.bo, k=.006)
    for s in (-1, 1):
        if r in (0, 4):
            h.tubo((s * .07, .10, -.02), (s * .16, .22, -.04), (s * .10, .34, 0), .026, .003).tubo((s * .125, .22, -.03), (s * .19, .25, 0), (s * .22, .32, .02), .015, .002)
        elif r in (1, 3):
            h.tubo((s * .08, .08, 0), (s * .26, .10, .0), (s * .24, .28, .05), .036, .003)
        elif r in (2, 6):
            h.tubo((s * .08, .09, -.02), (s * .25, .20, -.10), (s * .22, -.02, .05), .038, .004)
        else:
            h.tubo((s * .07, .10, 0), (s * .20, .20, -.02), (s * .09, .40, .02), .032, .002)
        t = m.parte(mat('pluma', ['#7a8a4a', '#a8522a', '#2a9a94', '#5a6a2a', '#a8c8dc', '#3a3a40', '#a82a1a', '#5a3aa8'][r]))
        t.prisma(EMBLEMAS['hoja'](.10), (s * .13, -.12, -.02), .006, rot(z=s * 24), bisel=.3).prisma(EMBLEMAS['hoja'](.08), (s * .18, -.05, -.03), .006, rot(z=s * 48), bisel=.3)
    b.toro((0, .16, -.03), .045, .010, (0, 0, 1))
    for i in range(3):
        b.elipse(((i - 1) * .055, -.20 - .015 * (i == 1), .02), (.016, .026, .016))
    if r > 4:
        m.parte(q.luz).prisma(EMBLEMAS['rombo'](.04), (0, .085, .125), .012, bisel=.7)
    return m


def veneno(r):
    m = nuevo('frasco', .4, r)
    q = m.pal
    c = ['#7ae04a', '#ffb03a', '#f0d040', '#a8e020', '#5ad0ff', '#5affa8', '#ff5a2a', '#b45aff'][r]
    v = m.parte(mat('limo', c, emite=.6, cluz=c, frec=2), k=.012)
    if r in (0, 3, 5):
        v.elipse((0, -.03, 0), (.085, .08, .085)).cil((0, .02, 0), (0, .09, 0), .032, .028, .006)
    elif r in (1, 6):
        v.caja((0, -.03, 0), (.065, .075, .065), .022, tx=-.2, tz=-.2).cil((0, .03, 0), (0, .09, 0), .030, .026, .006)
    else:
        v.prisma(poli((.085, -.02), (.03, .05), (.026, .09), (-.026, .09), (-.03, .05), (-.085, -.02), (0, -.115)), (0, 0, 0), .06, bisel=.9)
    b = m.parte(q.bo, k=.003)
    b.cil((0, .085, 0), (0, .105, 0), .036, None, .005).toro((0, -.03, 0), .087, .008).toro((0, .035, 0), .036, .007)
    m.parte(mat('madera', '#7a5a3a')).cil((0, .10, 0), (0, .135, 0), .022, .026, .005)
    if r in (3, 5):
        calavera(m, (0, -.03, .075), .045, mat('hueso'), 'cuerpo', None, mandibula=False)
    if r > 5:
        for i in range(4):
            a = i * np.pi / 2
            b.tubo((.03 * np.cos(a), .04, .03 * np.sin(a)), (.13 * np.cos(a), -.02, .13 * np.sin(a)), (.02 * np.cos(a), -.13, .02 * np.sin(a)), .010, .004)
    return m


def orbe(r):
    m = nuevo('orbe', .5, r)
    q = m.pal
    t = ['cristal', 'cristal', 'cristal', 'limo', 'hielo', 'espectro', 'lava', 'cristal'][r]
    m.parte(mat(t, q.cl if t != 'lava' else '#5a1c10', emite=.55, cluz=q.cl, frec=1.4)).elipse((0, 0, 0), .10)
    b = m.parte(q.bo, k=.004)
    if r in (0, 3):
        for i in range(5):
            a = i * 1.257
            m.parte(q.as_).tubo((0, -.15, 0), (.17 * np.cos(a), -.03, .17 * np.sin(a)), (.05 * np.cos(a + .7), .12, .05 * np.sin(a + .7)), .014, .004)
    elif r in (1, 2):
        b.toro((0, 0, 0), .118, .010).toro((0, 0, 0), .118, .010, (0, 0, 1))
        b.elipse((0, .125, 0), .018).elipse((0, -.125, 0), .018)
    elif r == 4:
        for i in range(6):
            a = i * 1.047
            m.parte(q.gema).prisma(poli((.02, 0), (0, .08), esp=True), (.09 * np.cos(a), .09 * np.sin(a), 0), .016, base_y((np.cos(a), np.sin(a), 0)), bisel=.8)
    elif r == 5:
        for i in range(4):
            a = i * 1.571 + .785
            b.tubo((0, -.16, 0), (.2 * np.cos(a), -.05, .2 * np.sin(a)), (.07 * np.cos(a), .12, .07 * np.sin(a)), .016, .003)
    elif r == 6:
        for i in range(3):
            a = i * 2.094
            b.tubo((0, -.17, 0), (.23 * np.cos(a), -.04, .23 * np.sin(a)), (.05 * np.cos(a), .15, .05 * np.sin(a)), .022, .002)
    else:
        b.toro((0, 0, 0), .15, .009, (.4, 1, 0)).toro((0, 0, 0), .175, .007, (-.5, 1, .3))
        m.parte(q.luz).toro((0, 0, 0), .115, .005, (0, 0, 1))
    return m


def carcaj(r):
    m = nuevo('carcaj', .9, r)
    q = m.pal
    p = m.parte(q.ma if r not in (4, 7) else q.me, k=.01)
    p.cil((0, -.28, 0), (0, .20, 0), .052, .078, .012, .82)
    p.cil((0, .10, 0), (0, .4, 0), .058, .070, .004, .82, op='-')
    b = m.parte(q.bo, k=.004)
    for y, k in ((-.26, .056), (-.06, .068), (.19, .082)):
        b.cil((0, y - .014, 0), (0, y + .014, 0), k, k + .003, .005, .84)
    b.cil((0, .12, 0), (0, .4, 0), .060, .070, .004, .82, op='-')
    b.prisma(EMBLEMAS[['hoja', 'martillo', 'sol', 'garra', 'rombo', 'cruz', 'llama', 'luna'][r]](.045), (0, .06, .060), .010, bisel=.7)
    if r > 3:
        m.parte(q.luz).elipse((0, .06, .068), (.012, .016, .01))
    a = m.parte(mat('madera', '#a8855a'))
    f = m.parte(mat('pluma', ['#8aa84a', '#c8702a', '#38b0a8', '#8a9a3a', '#c8e4f4', '#d8d0bc', '#d83a1a', '#9a6aff'][r]))
    for i in range(6):
        an = i * 1.047
        o = v3(.036 * np.cos(an), 0, .026 * np.sin(an))
        h = .33 + .035 * (i % 3)
        a.caps(o + v3(0, 0, 0), o * 1.5 + v3(0, h, 0), .0045, .0045)
        for k in range(3):
            f.prisma(poli((.0, -.05), (.022, -.035), (.020, .035), (0, .05)), o * 1.5 + v3(0, h - .05, 0), .0022, rot(y=120 * k + 30 * i))
    p2 = m.parte(q.ma)
    p2.toro((-.085, .0, -.01), .20, .010, (0, .2, 1), fy=1.4)
    return m


def grimorio(r):
    m = nuevo('libro', .55, r)
    q = m.pal
    t = m.parte([mat('cuero', '#6a4a2a'), mat('cuero', '#5a2a1a'), mat('cuero', '#a87a3a'), mat('cuero', '#3a4a2a'), mat('cuero', '#2a4a6a'), mat('cuero', '#2a2a2e'), mat('escama', '#5a1a14', frec=1.6), mat('cuero', '#241a3c')][r], k=.004)
    t.caja((0, 0, .030), (.105, .145, .007), .005).caja((0, 0, -.030), (.105, .145, .007), .005).cil((-.105, -.145, 0), (-.105, .145, 0), .036, None, .006)
    m.parte(mat('lino', '#d8c9a0', frec=5)).caja((.0, 0, 0), (.098, .136, .026), .003)
    b = m.parte(q.bo, k=.003)
    for x in (.095, -.085):
        for y in (-.135, .135):
            for z in (.034, -.034):
                b.caja((x, y, z), (.022, .022, .006), .004)
    if r == 5:
        calavera(m, (0, .01, .045), .075, mat('hueso'), 'cuerpo', None, ojos_=q.luz)
    else:
        b.prisma(EMBLEMAS[['hoja', 'martillo', 'sol', 'garra', 'rombo', '', 'llama', 'luna'][r]](.062), (0, .005, .038), .008, bisel=.7)
        if r > 1:
            m.parte(q.luz).elipse((0, .005 if r != 7 else .025, .045), (.015, .018, .010))
    b.caja((.108, 0, 0), (.010, .020, .038), .004)
    return m


def totem(r):
    m = nuevo('totem', .8, r)
    q = m.pal
    p = m.parte(mat('madera', '#7a5535') if r in (0, 2, 6) else (q.as_ if r != 7 else q.me), k=.012)
    p.cil((0, -.26, 0), (0, .20, 0), .058, .072, .012)
    for y in (-.13, .08):  # caras talladas
        p.elipse((0, y, .062), (.052, .062, .032))
        p.elipse((.024, y + .022, .092), (.015, .011, .014), sim=True, op='-', mat=q.luz)
        p.caja((0, y - .034, .09), (.030, .010, .02), .004, op='-', mat=mat('tela', '#14100c'))
        p.tubo((0, y + .028, .088), (0, y, .108), (0, y - .012, .098), .010, .012)
    b = m.parte(q.bo, k=.004)
    for y in (-.25, -.025, .19):
        b.cil((0, y - .010, 0), (0, y + .010, 0), .075, None, .004)
    f = m.parte(mat('pluma', ['#6a9a3a', '#b86a2a', '#30a8a0', '#7a8a2a', '#bfe0f2', '#cfc6ae', '#d0381a', '#8a5af0'][r]))
    for s in (-1, 1):
        for i in range(3):
            f.prisma(EMBLEMAS['hoja'](.105 - .012 * i), (s * (.085 + .018 * i), .16 - .065 * i, -.01), .005, rot(z=-s * (52 + 18 * i)), bisel=.3)
    if r in (0, 4, 5, 6):
        h = m.parte(mat('hueso'))
        for s in (-1, 1):
            h.tubo((s * .03, .20, 0), (s * .14, .26, 0), (s * .09, .38, 0), .020, .002)
    else:
        m.parte(q.gema).prisma(poli((.035, 0), (0, .10), (-.035, 0), (0, -.04)), (0, .24, 0), .035, bisel=.9)
    return m


def runa(r):
    m = nuevo('runa', .5, r)
    q = m.pal
    t = [mat('roca', '#7a8068', frec=1.6, rel=.3), mat('roca', '#7a7066', frec=1.6, rel=.3), mat('sillar', '#c8a468', frec=2, rel=.3), mat('roca', '#5a6444', frec=1.6, rel=.3), mat('hielo', '#8ac8ee', frec=2), mat('hueso', '#c8bb98'), mat('lava', '#3a2422', frec=2), mat('acero', '#322c4c')][r]
    F = [poli((.10, .13), (.13, -.02), (.08, -.15), (-.09, -.14), (-.13, .01), (-.08, .14)), EMBLEMAS['rombo'](.17), disco(.135, 8), poli((.07, .16), (.13, .04), (.10, -.13), (-.06, -.16), (-.13, -.04), (-.10, .12)), poli((.09, .13), (.13, 0), (0, -.17), (-.13, 0), (-.09, .13)), poli((.10, .15), (.10, -.15), (-.10, -.15), (-.10, .15)), poli((0, .18), (.13, .06), (.10, -.12), (-.10, -.12), (-.13, .06)), estrella(6, .16, .125)][r]
    p = m.parte(t, k=.003)
    p.prisma(F, (0, 0, 0), .034, bisel=.9)
    glifo(p, (0, 0, .0), .085, q.luz, tipo=r, e=2.2, prof=.3)
    if r > 0:
        p.prisma(F * .84, (0, 0, 0), .3, op='p', modo=2, off=.005, rel=-.003, mat=q.bo)
    return m


def farol(r):
    m = nuevo('farol', .6, r)
    q = m.pal
    b = m.parte(q.bo, k=.004)
    n = [4, 4, 6, 5, 6, 4, 4, 6][r]
    for i in range(n):
        a = i * 2 * np.pi / n + .4
        d = v3(np.cos(a), 0, np.sin(a))
        if r in (3, 5, 6):
            b.tubo(v3(0, -.13, 0) + d * .055, d * .13, v3(0, .11, 0) + d * .04, .010, .006)
        else:
            b.caps(v3(0, -.12, 0) + d * .070, v3(0, .09, 0) + d * .062, .008)
    b.cil((0, -.155, 0), (0, -.115, 0), .075, .085, .006).cil((0, .085, 0), (0, .155, 0), .085, .020, .006)
    b.toro((0, .19, 0), .030, .007, (0, 0, 1))
    if r == 5:
        calavera(m, (0, .13, .02), .07, mat('hueso'), 'cuerpo', None, ojos_=q.luz, mandibula=False)
    if r == 7:
        b.prisma(luna(.07), (0, .25, 0), .010, bisel=.5)
    c = q.cl
    m.parte(mat('espectro' if r > 3 else 'cristal', c, emite=.85, cluz=c, frec=2)).prisma(EMBLEMAS['llama'](.085), (0, -.015, 0), .045, bisel=.9)
    return m


# ───────────────────────── joyas ─────────────────────────
GEM = ['#6ae04a', '#ff8a2a', '#30d8c8', '#b0e030', '#6ad0ff', '#5affa8', '#ff4a2a', '#b05aff']


def amuleto(r):
    m = nuevo('amuleto', .3, r)
    q = m.pal
    g = mat('cristal', GEM[r], emite=.4, cluz=GEM[r], frec=2)
    b = m.parte(q.bo, k=.003)
    b.toro((0, .075, 0), .085, .0055, (0, 0, 1), fz=1.15, arco=162, cara=(0, 1, 0))
    f = [EMBLEMAS['hoja'], EMBLEMAS['martillo'], EMBLEMAS['sol'], EMBLEMAS['garra'], lambda k: estrella(6, k, k * .55), EMBLEMAS['cruz'], EMBLEMAS['llama'], lambda k: luna(k)][r]
    b.prisma(f(.055), (0, -.055, 0), .010, bisel=.8)
    b.toro((0, -.012 + .012 * (r == 7), 0), .010, .004, (0, 0, 1))
    m.parte(g).elipse((0, -.055 + .02 * (r == 7), .008), (.017, .021, .012))
    return m


def anillo(r, b2=False):
    m = nuevo('anillo', .25, r)
    q = m.pal
    c = GEM[(r + 4 * b2) % 8]
    g = mat('cristal', c, emite=.4, cluz=c, frec=3)
    b = m.parte(q.bo, k=.006)
    b.toro((0, 0, 0), .060, .010, (0, 0, 1), fy=1.25)
    if b2:
        b.prisma(poli((.032, -.012), (.032, .012), (-.032, .012), (-.032, -.012)), (0, .062, 0), .022, bisel=1.)
        for i in range(3):
            m.parte(g).elipse(((i - 1) * .026, .074 - .003 * abs(i - 1), 0), (.012, .012, .014) if i != 1 else (.016, .016, .018))
    else:
        for i in range(4):
            a = i * 1.571 + .785
            b.tubo((0, .055, 0), (.034 * np.cos(a), .068, .034 * np.sin(a)), (.018 * np.cos(a), .098, .018 * np.sin(a)), .007, .003)
        m.parte(g).prisma(poli((.026, .0), (.018, .016), (-.018, .016), (-.026, 0), (0, -.024)), (0, .084, 0), .024, bisel=1.)
    if r in (5, 6, 7):
        for s in (-1, 1):
            b.tubo((s * .045, .040, 0), (s * .062, .062, 0), (s * .046, .092, 0), .008, .001)
    return m


def reliquia(r):
    m = nuevo('reliquia', .5, r)
    q = m.pal
    b = m.parte(q.bo, k=.004)
    l = m.parte(q.luz)
    if r == 0:  # bellota de luz
        m.parte(mat('madera', '#8a5e34')).elipse((0, -.02, 0), (.075, .105, .075))
        m.parte(mat('corteza', '#5a4028', esc=.3)).elipse((0, .055, 0), (.088, .050, .088))
        b.tubo((0, .09, 0), (.01, .13, 0), (.04, .15, 0), .012, .008)
        l.toro((0, .02, 0), .080, .006)
    elif r == 1:  # yunque pequeño
        p = m.parte(q.me, k=.012)
        p.caja((0, .06, 0), (.11, .030, .045), .008).caja((0, 0, 0), (.040, .05, .032), .008).caja((0, -.075, 0), (.075, .025, .05), .008).tubo((.09, .065, 0), (.15, .065, 0), (.19, .080, 0), .028, .004)
        glifo(p, (0, .06, .045), .022, q.luz, tipo=1, e=.8, prof=.02)
    elif r == 2:  # escarabajo dorado
        b.elipse((0, -.02, 0), (.075, .10, .035)).elipse((0, .095, 0), (.045, .035, .028))
        for s in (-1, 1):
            for i in range(3):
                b.tubo((s * .06, .04 - .06 * i, 0), (s * .13, .06 - .07 * i, 0), (s * .12, .11 - .11 * i, 0), .011, .004)
        l.elipse((0, .0, .025), (.030, .040, .018))
    elif r == 3:  # ojo en ámbar
        m.parte(mat('limo', '#c8a020', emite=.35, cluz='#ffd040')).elipse((0, 0, 0), (.095, .115, .08))
        l.elipse((0, 0, .055), .042)
        m.parte(mat('liso', '#101004')).elipse((0, 0, .092), (.010, .030, .010))
        b.toro((0, 0, 0), .10, .009, (0, 0, 1), fz=1.2)
    elif r == 4:  # copo
        for i in range(6):
            d = v3(np.sin(i * 1.047), np.cos(i * 1.047), 0)
            p = m.parte(q.gema)
            p.prisma(poli((.016, 0), (.012, .11), (0, .145), esp=True), (0, 0, 0), .014, base_y(d), bisel=.7)
            for s in (-1, 1):
                p.prisma(poli((.008, 0), (0, .055), esp=True), d * .07, .010, base_y(d + s * .9 * v3(d[1], -d[0], 0)), bisel=.7)
        l.elipse((0, 0, 0), (.028, .028, .022))
    elif r == 5:  # relicario con calavera
        calavera(m, (0, .0, 0), .105, mat('hueso'), 'cuerpo', None, ojos_=q.luz)
        b.toro((0, .075, 0), .078, .010).prisma(estrella(5, .05, .03), (0, .10, .07), .010, bisel=.6)
    elif r == 6:  # corazón de dragón
        m.parte(mat('lava', '#4a1810', frec=2.6, emite=.35, cluz='#ff7a1a'), k=.03).elipse((.035, .03, 0), (.062, .065, .055)).elipse((-.035, .03, 0), (.062, .065, .055)).caps((0, .02, 0), (0, -.10, 0), .06, .012)
        for s in (-1, 1):
            b.tubo((s * .02, .08, 0), (s * .07, .13, 0), (s * .05, .17, 0), .016, .008)
    else:  # fragmento de sol
        l.prisma(poli((.05, .06), (.03, .13), (-.05, .06), (-.03, -.12), (.03, -.08)), (0, 0, 0), .045, bisel=.9)
        b.toro((0, 0, 0), .13, .007, (.4, 1, .2)).toro((0, 0, 0), .15, .006, (-.6, 1, .2))
    return m


ARMAS = dict(espada=espada, maza=maza, lanza=lanza, dagas=dagas, garras=garras, gran_hacha=gran_hacha, mandoble=mandoble, gran_martillo=gran_martillo, arco=arco, ballesta=ballesta, baston=baston, varita=varita, guadana=guadana)
SECUND = dict(escudo=escudo, trofeo=trofeo, veneno=veneno, orbe=orbe, carcaj=carcaj, grimorio=grimorio, totem=totem, runa=runa, farol=farol)
JOYAS = dict(amuleto=amuleto, anillo=anillo, anillo_b=lambda r: anillo(r, True), reliquia=reliquia)
