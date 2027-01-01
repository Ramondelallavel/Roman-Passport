"""Efectos de sonido y ambientes del juego, sintetizados.

    python3 sonido.py [filtros…] [-j N] [--hoja lamina.png]

Deja un WAV por variante en salida/son/ (nombre, nombre_2, nombre_3…); herramientas/convierte.gd los lleva al cliente.
"""
import os
import sys
import tempfile
import numpy as np
from sintesis import *

AQUI = os.path.dirname(os.path.abspath(__file__))
SAL = os.path.join(AQUI, 'salida', 'son')

FX = {}                                   # nombre → (función, variantes, sonoridad en dB)


def fx(nivel, n=1, nombre=None):
    def pon(f):
        FX[(nombre or f.__name__).rstrip('_')] = (f, n, nivel)
        return f
    return pon


def u(a, b):
    return AZ.uniform(a, b)


# ───────────────────────── notas con instrumentos de verdad ─────────────────────────
def orquesta(bpm, *voces, cola=1.2, rt=1.6, mezcla=.25, gan=.6):
    """voces: (programa GM, 'd5:.5 f5+a5:1 r:.5', fuerza 0–1[, comienzo en negras]). Programa 128 = percusión."""
    p, fin = [], 0
    for i, v in enumerate(voces):
        prog, txt, f = v[:3]
        q = v[3] if len(v) > 3 else 0
        c = 9 if prog == 128 else (i if i < 9 else i + 1)
        ev = [] if prog == 128 else [(0, bytes([0xc0 | c, prog]))]
        for s in txt.split():
            n, d = s.split(':')
            d = float(d)
            if n != 'r':
                for h in n.split('+'):
                    vel = int(np.clip(127 * f * u(.94, 1.04) * (1.15 if h.endswith('!') else 1), 8, 127))
                    h = h.rstrip('!')
                    k = int(h) if h.isdigit() else alt(h)
                    ev.append((q + u(0, .012), bytes([0x90 | c, k, vel])))
                    ev.append((q + d * .97, bytes([0x80 | c, k, 0])))
            q += d
        fin = max(fin, q)
        p.append(ev)
    with tempfile.TemporaryDirectory() as t:
        midi(p, t + '/a.mid', bpm=bpm)
        x = toca_midi(t + '/a.mid', t + '/a.wav', gan)
    x = x[:, :n_(fin * 60 / bpm + cola)]
    k = min(n_(cola * .6 + .1), x.shape[1])
    x[:, -k:] *= np.linspace(1, 0, k) ** 1.5
    y = np.stack([eco(c, mezcla, rt, 6500, semilla=3 + i) for i, c in enumerate(x)])
    return y


def mono(x):
    return x.mean(0) if x.ndim == 2 else x


# ───────────────────────── interfaz ─────────────────────────
@fx(-27)
def clic(i):
    return capas((modal(.09, [1180, 2350, 3720, 5200], [.014, .010, .007, .004], [1, .5, .3, .15]), .6, 0),
                 (chasquido(.02, 1500, 9000, .003), .3, 0), (golpe(.07, 260, 170, .014), .5, 0))


@fx(-29)
def pestana(i):
    return capas((modal(.08, [1650, 3300, 5100], [.011, .008, .005], [1, .45, .25]), .6, 0),
                 (chasquido(.018, 2500, 10000, .003), .3, 0), (golpe(.05, 330, 230, .010), .35, 0))


@fx(-25)
def abre(i):
    d = .34
    s = movil(ruido(d, .5), curva(d, (0, 380), (.2, 1900), (d, 1300), exp=True), 1.3) * campana_(d, .42)
    return eco(capas((s, .55, 0), (golpe(.2, 150, 88, .05), .6, .015), (modal(.5, [587, 880, 1175, 1760], [.13, .11, .09, .06], [.5, .4, .3, .12]), .22, .07)), .12, .7)


@fx(-26)
def cierra(i):
    d = .28
    s = movil(ruido(d, .5), curva(d, (0, 1500), (d, 330), exp=True), 1.2) * campana_(d, .3)
    return eco(capas((s, .55, 0), (golpe(.18, 130, 76, .05), .7, .10), (modal(.12, 520 * MADERA, [.03, .02, .012, .008, .005]), .22, .10)), .1, .6)


@fx(-24)
def error(i):
    l = []
    for c, f in ((0, 196.), (.115, 174.6)):
        l.append((pasa(onda(np.full(n_(.16), f), 'tri') + .4 * onda(np.full(n_(.16), f * 1.06), 'tri'), None, 1100) * cae(.16, .05, .004), .8, c))
        l.append((golpe(.1, 170, 90, .02), .6, c))
    return eco(capas(*l), .08, .5)


@fx(-27)
def no(i):
    return capas((golpe(.12, 190, 118, .03), .9, 0), (pasa(onda(np.full(n_(.1), 148.), 'tri'), None, 700) * cae(.1, .03, .003), .5, 0))


@fx(-24)
def aviso(i):
    a = modal(1.0, 440 * CAMPANA, .34 / np.sqrt(CAMPANA * 2), [.15, 1, .1, .22, .35, .1, .08, .1, .06, .04])
    b = modal(1.1, 587.3 * CAMPANA, .38 / np.sqrt(CAMPANA * 2), [.15, 1, .1, .22, .35, .1, .08, .1, .06, .04])
    return eco(capas((a, .7, 0), (b, .8, .13)), .22, 1.2)


@fx(-20)
def entra(i):
    d = .9
    s = movil(ruido(d, .8), curva(d, (0, 180), (.6, 1700), (d, 420), exp=True), 1.1) * campana_(d, .64, 2.2, 1.3)
    return eco(capas((s, .8, 0), (golpe(.9, 110, 44, .22), 1, .55), (modal(1.2, [293.7, 440, 587.3, 880], [.4, .35, .3, .2], [.5, .5, .4, .2]), .3, .56)), .25, 1.5)


@fx(-23)
def marca(i):
    f = lambda h: modal(.5, h * CUENCO, [.16, .08, .04, .02], [1, .4, .15, .06])
    return eco(capas((f(1174.7), .7, 0), (f(1760), .7, .085)), .3, 1.1)


@fx(-21, 4)
def oro(i):
    l = []
    for k in range(5 + i):
        f = u(3100, 5200)
        l.append((modal(.3, f * np.array([1, 1.47, 2.09, 2.56, 3.4]), [u(.05, .12), .05, .035, .02, .012], [1, .7, .5, .3, .15], desafina=.01), u(.35, 1), u(0, .05 + .055 * k)))
    l.append((chasquido(.12, 2500, 9000, .03), .12, 0))
    return eco(capas(*l), .06, .5)


@fx(-23)
def cuenta(i):
    return eco(capas((modal(.22, 780 * MADERA, [.045, .03, .018, .01, .006]), 1, 0), (golpe(.12, 230, 150, .03), .6, 0)), .15, .9)


@fx(-22, 2)
def equipa(i):
    d = .3
    c = movil(ruido(d, .4), curva(d, (0, 700), (.5 * d, 1700), (d, 900)), .9) * campana_(d, .3) * (1 + .5 * np.interp(t_(d), np.linspace(0, d, 20), AZ.standard_normal(20)))
    return eco(capas((c, .5, 0), (golpe(.12, 160, 95, .03), .7, .07),
                     (modal(.35, u(1500, 1900) * PLACA, [.07, .05, .04, .03, .02, .015, .01, .01, .008], desafina=.02), .28, .10),
                     (modal(.3, u(2300, 2900) * PLACA[:6], [.05, .04, .03, .02, .015, .01], desafina=.02), .2, .19)), .08, .6)


@fx(-32)
def cerca(i):
    return modal(.14, [1568, 2349, 3136], [.03, .025, .015], [1, .5, .25], sube=.004)


# ───────────────────────── golpes al aire ─────────────────────────
@fx(-20, 4)
def tajo(i):
    d = u(.21, .27)
    f = curva(d, (0, u(600, 800)), (.36 * d, u(3000, 4200)), (d, u(1000, 1400)), exp=True)
    e = campana_(d, u(.30, .38), 2.4, 1.7)
    s = movil(ruido(d), f, 1.15) * e
    a = pasa(ruido(d), 5200, 12000) * e ** 1.6
    r = modal(.34, u(2700, 3100) * np.array([1, 1.41, 1.93, 2.52]), [.075, .06, .04, .03], [1, .7, .5, .3], sube=.01)
    return capas((s, 1, 0), (a, .22, 0), (r, .05, d * .3))


@fx(-17, 3)
def bruto(i):
    d = u(.38, .46)
    f = curva(d, (0, 120), (.42 * d, u(560, 720)), (d, 170), exp=True)
    e = campana_(d, .43, 2.2, 1.5)
    g = onda(curva(d, (0, 58), (.42 * d, 98), (d, 48))) * e
    return capas((movil(ruido(d, .4), f, .9) * e, 1, 0), (movil(ruido(d), f * 3.4, 1.2) * e ** 2, .3, 0), (g, .55, 0))


@fx(-20, 3)
def arco(i):
    f = u(128, 168)
    c = cuerda(.3, f, .35, .982) * cae(.3, .06, .0008)
    c2 = cuerda(.2, f * 2.02, .3, .975) * cae(.2, .035, .0008)
    d = .24
    s = movil(ruido(d), curva(d, (0, u(3800, 4600)), (d, 1700), exp=True), 2.4) * cae(d, .06, .012)
    return capas((c, .8, 0), (c2, .4, 0), (chasquido(.03, 1600, 7000, .004), .7, 0), (golpe(.08, 210, 120, .015), .6, 0), (s, .5, .012))


# ───────────────────────── impactos por elemento ─────────────────────────
@fx(-17, 4)
def da_fis(i):
    return satura(capas((golpe(.2, u(180, 220), u(52, 64), .05), 1, 0), (chasquido(.1, 650, 3200, .017), .55, 0),
                        (granos(.13, 16, 450, 2600, .003, lambda x: np.exp(-6 * x)), .4, 0), (chasquido(.012, 2500, 9000, .002), .35, 0)), 1.5)


@fx(-18, 2)
def da_fue(i):
    d = .42
    s = movil(ruido(d, .9), curva(d, (0, 1700), (d, 240), exp=True), .75, 'bajo') * cae(d, .09, .004)
    return satura(capas((s, 1, 0), (granos(d, 30, 1400, 7000, .0015, lambda x: np.exp(-3 * x)), .3, 0), (golpe(.22, 130, 48, .05), .8, 0)), 1.5)


@fx(-19, 3)
def da_hie(i):
    l = [(chasquido(.07, 2800, 12000, .010), .55, 0), (golpe(.12, 270, 110, .02), .5, 0)]
    for k in range(3):
        l.append((modal(.5, u(1400, 2900) * VIDRIO, [u(.08, .16), .08, .05, .035, .025, .02, .01], [1, .8, .6, .5, .35, .25, .15], desafina=.03), .28, u(0, .045)))
    return eco(capas(*l), .08, .7)


def chispazo(d, tau, f=120.):
    """Descarga: ruido troceado por pulsos irregulares y un zumbido que cae."""
    n = n_(d)
    p = np.interp(np.arange(n), np.arange(0, n + 200, 200), (AZ.random(len(np.arange(0, n + 200, 200))) > .42).astype(float))
    z = onda(curva(d, (0, f * 14), (.05, f * 2.2), (d, f), exp=True) * (1 + .03 * np.sin(2 * np.pi * 31 * t_(d))), 'sierra')
    return (pasa(ruido(d), 1300, 11500) * p + pasa(z, 180, 6500) * .8 * (.4 + .6 * p)) * cae(d, tau, .0005)


@fx(-18, 3)
def da_ray(i):
    return satura(capas((chispazo(.24, .045, u(95, 140)), 1, 0), (chasquido(.02, 1800, 14000, .002), 1, 0), (golpe(.12, 200, 70, .025), .7, 0)), 1.6)


@fx(-18, 2)
def da_som(i):
    d = .5
    s = movil(ruido(d, .9), curva(d, (0, 260), (.18, 950), (d, 170), exp=True), 3.) * campana_(d, .14, 1, 1.6)
    v = sum(onda(np.full(n_(d), f)) for f in (u(150, 160), u(162, 170), u(224, 236))) * cae(d, .13, .01) * (1 + .4 * np.sin(2 * np.pi * 9 * t_(d)))
    return eco(capas((golpe(.42, 95, 40, .12), 1, 0), (s, 1.1, 0), (v, .16, 0), (chasquido(.05, 400, 2400, .01), .4, 0)), .12, 1.0)


@fx(-19, 2)
def da_luz(i):
    f = [587.3, 880][i % 2]
    c = modal(.8, f * CAMPANA, .22 / np.sqrt(CAMPANA), [.1, 1, .2, .5, .6, .3, .25, .3, .2, .12])
    a = movil(ruido(.32), 6800, 1.1) * campana_(.32, .12, 1, 1.8)
    return eco(capas((c, .5, 0), (a, .3, 0), (golpe(.16, 220, 90, .03), .7, 0), (chasquido(.04, 1500, 8000, .006), .35, 0)), .16, 1.1)


@fx(-18, 2)
def da_nat(i):
    d = .4
    h = movil(ruido(d), u(3600, 4600), .8) * campana_(d, .12, 1, 1.7) * (1 + .7 * np.interp(t_(d), np.linspace(0, d, 28), AZ.standard_normal(28)))
    m = modal(.2, u(230, 300) * MADERA, [.045, .03, .018, .012, .008], desafina=.04)
    return capas((m, .8, 0), (granos(.12, 12, 280, 1700, .005, lambda x: np.exp(-4 * x)), .7, 0), (h, .3, .01), (golpe(.15, 170, 70, .03), .8, 0))


@fx(-14, 2)
def da_crit(i):
    b = da_fis(i)
    r = modal(.55, u(1150, 1400) * PLACA, [.16, .13, .10, .08, .06, .04, .03, .02, .015], [1, .8, .7, .55, .45, .3, .25, .2, .12], desafina=.015)
    return eco(satura(capas((b, 1, 0), (golpe(.35, 120, 38, .10), .9, 0), (r, .34, .002), (chasquido(.03, 3000, 14000, .004), .7, 0), (tajo(i), .35, 0)), 1.7), .1, .8)


@fx(-13, 2)
def ex_fis(i):
    return eco(satura(capas((golpe(.8, 135, 36, .17), 1.2, 0), (movil(ruido(.7, 1), curva(.7, (0, 1500), (.7, 130), exp=True), .7, 'bajo') * cae(.7, .13, .002), .9, 0),
                            (granos(.8, 60, 140, 1700, .008, lambda x: np.exp(-3.5 * x)), .55, .02), (chasquido(.04, 900, 5000, .008), .6, 0)), 1.7), .14, 1.2)


@fx(-13, 2)
def ex_fue(i):
    d = 1.25
    s = movil(ruido(d, 1), curva(d, (0, 2800), (.14, 1400), (d, 160), exp=True), .7, 'bajo') * cae(d, .27, .008)
    m = 1 + .35 * np.interp(t_(d), np.linspace(0, d, 40), AZ.standard_normal(40))
    return eco(satura(capas((s * m, 1.2, 0), (golpe(.95, 115, 32, .26), 1.1, 0), (granos(d, 85, 1100, 7500, .0014, lambda x: np.exp(-2.4 * x)), .32, .03), (chasquido(.05, 600, 5000, .012), .5, 0)), 1.9), .14, 1.3)


@fx(-14, 2)
def ex_hie(i):
    l = [(golpe(.55, 170, 46, .11), .9, 0), (chasquido(.16, 1800, 12000, .028), .8, 0), (granos(.9, 46, 2400, 9000, .003, lambda x: np.exp(-3 * x)), .34, .02)]
    for k in range(13):
        c = -np.log(1 - .93 * AZ.random()) * .16
        l.append((modal(.75, u(950, 4300) * VIDRIO, [u(.08, .24), .1, .07, .05, .03, .02, .015], [1, .8, .6, .45, .3, .2, .1], desafina=.05), .24 * np.exp(-c * 1.6), c))
    return eco(satura(capas(*l), 1.3), .16, 1.3)


@fx(-13, 3)
def ex_ray(i):
    l = [(chasquido(.03, 900, 15000, .004), 1.3, 0), (chispazo(.8, .11, u(75, 105)), 1, 0), (golpe(.7, 150, 34, .15), 1, 0)]
    for c in sorted(AZ.uniform(.04, .24, 4)):
        l.append((chispazo(.16, .024, u(110, 170)), u(.35, .75), c))
    r = movil(ruido(1.1, 1.4), 240, .7, 'bajo') * campana_(1.1, .12, 1, 2)
    return eco(satura(capas(*l, (r, .5, .04)), 1.9), .2, 1.6)


@fx(-14, 2)
def ex_som(i):
    s = movil(ruido(.32, .6), curva(.32, (0, 2400), (.32, 180), exp=True), 1.6)[::-1] * campana_(.32, .9, 2.2, 1)
    d = 1.15
    a = voz(d, curva(d, (0, 120), (d, 62)), [(curva(d, (0, 700), (d, 380)), 5, 1), (curva(d, (0, 1700), (d, 900)), 6, .5)], .9, 1.4, .3) * cae(d, .28, .02)
    c = sum(onda(np.full(n_(d), 98 * k)) for k in (1, 1.06, 1.5, 1.587)) * cae(d, .3, .01)
    return eco(satura(capas((s, .45, 0), (golpe(1.0, 88, 29, .28), 1.2, .28), (a, .55, .28), (c, .13, .28), (chasquido(.08, 300, 2600, .016), .5, .28)), 1.6), .24, 1.9)


@fx(-14, 2)
def ex_luz(i):
    l = [(golpe(.5, 150, 58, .12), .8, 0), (movil(ruido(.9), curva(.9, (0, 9000), (.9, 3200), exp=True), .9) * cae(.9, .19, .006), .42, 0), (chasquido(.05, 1500, 9000, .01), .4, 0)]
    for k, f in enumerate((293.7, 440, 587.3, 740, 1174.7)):
        l.append((modal(1.5, f * CAMPANA, .5 / np.sqrt(CAMPANA * f / 300), [.12, 1, .2, .5, .5, .25, .2, .25, .15, .08]), .2, k * .012))
    return eco(satura(capas(*l), 1.2), .3, 2.0)


@fx(-14, 2)
def ex_nat(i):
    d = 1.0
    h = movil(ruido(d), 4000, .7) * campana_(d, .12, 1, 2) * (1 + .7 * np.interp(t_(d), np.linspace(0, d, 60), AZ.standard_normal(60)))
    l = [(golpe(.6, 125, 40, .13), 1.1, 0), (granos(d, 80, 110, 900, .010, lambda x: np.exp(-3 * x)), .7, 0), (h, .3, .04)]
    for k in range(6):
        l.append((modal(.24, u(170, 420) * MADERA, [.06, .035, .02, .012, .008], desafina=.06), u(.3, .7), u(0, .35)))
    return eco(satura(capas(*l), 1.5), .1, .9)


# ───────────────────────── conjuros ─────────────────────────
def soplo(d, f0, f1, f2, q=1.1, color=.4, pico=.5):
    return movil(ruido(d, color), curva(d, (0, f0), (d * pico, f1), (d, f2), exp=True), q) * campana_(d, pico, 1.8, 1.6)


@fx(-20, 2)
def conj_fis(i):
    return capas((soplo(.34, 260, 1700, 500), 1, 0), (modal(.4, u(2100, 2500) * METAL[:7], [.10, .08, .06, .05, .04, .03, .02], sube=.03), .10, .08), (golpe(.2, 130, 70, .05), .4, .1))


@fx(-19, 2)
def conj_fue(i):
    d = .5
    return capas((soplo(d, 200, 1300, 420, .8, .9, .4), 1.1, 0), (granos(d, 36, 1500, 7000, .0014), .28, 0), (golpe(.3, 80, 60, .1), .5, .08))


@fx(-21, 2)
def conj_hie(i):
    l = [(soplo(.5, 3200, 7600, 5200, 1.3, 0, .55), .5, 0), (soplo(.45, 500, 1200, 700, 1.2), .3, 0)]
    for k in range(6):
        l.append((modal(.5, u(1700, 3600) * VIDRIO[:5], [.1, .06, .04, .03, .02], sube=.004), .16, .05 + k * .05))
    return eco(capas(*l), .14, 1.0)


@fx(-20, 2)
def conj_ray(i):
    d = .42
    e = campana_(d, .7, 1.6, 1)
    p = (np.interp(np.arange(n_(d)), np.arange(0, n_(d) + 260, 260), AZ.random(len(np.arange(0, n_(d) + 260, 260)))) > .45).astype(float)
    z = pasa(onda(curva(d, (0, 90), (d, 210), exp=True), 'sierra'), 200, 5200) * (.5 + .5 * np.sin(2 * np.pi * 47 * t_(d)))
    return capas((z * e, .5, 0), (pasa(ruido(d), 2600, 12000) * p * e, .4, 0), (chispazo(.12, .02), .5, d * .72))


@fx(-20, 2)
def conj_som(i):
    d = .55
    v = voz(d, curva(d, (0, 78), (d, 118)), [(curva(d, (0, 420), (d, 760)), 5, 1), (1500, 6, .35)], .8, 1.6, .2) * campana_(d, .6, 1.6, 1.4)
    return eco(capas((soplo(d, 160, 620, 210, 2.2, .8, .6), 1, 0), (v, .5, 0), (golpe(.3, 74, 46, .12), .5, .2)), .2, 1.4)


@fx(-21, 2)
def conj_luz(i):
    l = [(soplo(.5, 2600, 6800, 4200, 1.1, 0, .5), .35, 0)]
    for k, f in enumerate((587.3, 740, 880, 1174.7)):
        l.append((modal(.9, f * CAMPANA, .26 / np.sqrt(CAMPANA), [.05, 1, .1, .3, .35, .1, .1, .12, .06, .04], sube=.006), .3, k * .05))
    return eco(capas(*l), .28, 1.5)


@fx(-20, 2)
def conj_nat(i):
    d = .5
    h = movil(ruido(d), 3900, .8) * campana_(d, .5) * (1 + .8 * np.interp(t_(d), np.linspace(0, d, 34), AZ.standard_normal(34)))
    f = onda(curva(d, (0, 392), (.2, 587), (d, 587)) * (1 + .006 * np.sin(2 * np.pi * 6 * t_(d)))) * campana_(d, .4) * .8 + soplo(d, 500, 700, 600, 4) * .3
    return eco(capas((h, .55, 0), (f, .22, 0), (granos(.3, 10, 300, 1200, .006), .35, 0)), .15, 1.0)


# ───────────────────────── combate: momentos ─────────────────────────
@fx(-13, 2)
def quiebre(i):
    l = [(golpe(.7, 165, 42, .14), 1.1, 0), (modal(.8, u(600, 760) * PLACA, [.2, .16, .12, .1, .07, .05, .03, .02, .015], desafina=.03), .5, 0),
         (chasquido(.12, 900, 9000, .022), .9, 0), (granos(.8, 40, 900, 6000, .004, lambda x: np.exp(-3.5 * x)), .45, .03)]
    for k in range(6):
        l.append((modal(.5, u(1100, 3600) * VIDRIO, [.12, .08, .05, .04, .03, .02, .01], desafina=.05), .22, u(.02, .22)))
    return eco(satura(capas(*l), 1.6), .18, 1.4)


@fx(-16, 3)
def parada(i):
    f = u(460, 640)
    return eco(capas((modal(.75, f * PLACA, [.2, .17, .15, .13, .10, .08, .06, .04, .03], [.7, 1, .8, .75, .6, .5, .35, .25, .15], desafina=.02), .5, 0),
                     (modal(.4, f * 2.31 * METAL[:7], [.09, .08, .06, .05, .04, .03, .02], desafina=.02), .25, .001),
                     (chasquido(.025, 2200, 13000, .003), .8, 0), (golpe(.14, 220, 85, .03), .6, 0)), .12, .9)


@fx(-18)
def perfecta(i):
    d = .55
    s = movil(ruido(d, .4), curva(d, (0, 3600), (.2, 900), (d, 260), exp=True), 1.6) * campana_(d, .16, 1, 1.6)
    c = lambda f: modal(.9, f * CUENCO, [.32, .14, .06, .03], [1, .35, .15, .06])
    return eco(capas((s, .55, 0), (c(1318.5), .5, .03), (c(1975.5), .42, .10), (golpe(.4, 90, 52, .12), .6, 0)), .35, 1.6)


@fx(-15)
def milagro(i):
    y = orquesta(96, (52, 'd4+f#4+a4+d5:2.6', .8), (46, 'd4:.12 f#4:.12 a4:.12 d5:.12 f#5:.12 a5:.12 d6:1.6', .8), (14, 'd5:2.4', .5, .7), (9, 'a5:.5 d6:1.5', .5, .7), cola=1.4, rt=2.2, mezcla=.4)
    return y


@fx(-14)
def emboscada(i):
    return orquesta(120, (61, 'd3+eb3+a3:.3 r:.2 d3+eb3+g#3:1.2', .95), (44, 'd4+eb4+a4+bb4:2', .85), (47, 'd2:.25 d2:.25 d2:.25 a1:.25 d2:1', .95), (58, 'd2:.4 r:.1 c#2:1.4', .9), cola=.9, rt=1.4, mezcla=.25)


@fx(-18, 4)
def muerte(i):
    d = u(.5, .68)
    f = [190, 145, 240, 110][i % 4]
    v = voz(d, curva(d, (0, f * 1.15), (.12, f * 1.3), (d, f * .5), exp=True), [(curva(d, (0, f * 3.4), (d, f * 2.2)), 4, 1), (curva(d, (0, f * 8), (d, f * 5)), 5, .6), (f * 14, 6, .25)], .9, .7, .6)
    v = v * cae(d, d * .38, .02)
    return eco(capas((v, .9, 0), (golpe(.25, 120, 50, .06), .8, d * .62), (chasquido(.12, 250, 1500, .03), .35, d * .62)), .1, .8)


def bramido(d, f, abre_=.18):
    """Rugido de criatura enorme: tres gargantas desafinadas, soplo y graves."""
    c = curva(d, (0, f * .8), (d * abre_, f * 1.55), (d * .55, f * 1.2), (d, f * .62), exp=True)
    F = [(curva(d, (0, 260), (d * abre_, 620), (d, 300)), 3.2, 1), (curva(d, (0, 800), (d * abre_, 1350), (d, 700)), 4, .7), (2600, 4, .26)]
    y = voz(d, c, F, 1., 1.1, .8) + .8 * voz(d, c * 1.27, F, 1., .9, .7) + .7 * voz(d, c * .62, F, 1., .5, .9)
    e = np.minimum(1, t_(d) / (d * abre_ * .7)) ** 1.4 * np.clip((d - t_(d)) / (d * .5), 0, 1) ** 1.3
    s = movil(ruido(d, 1.3), 170, .8, 'bajo')
    return satura((y / np.abs(y).max() + s * .32) * e, 2.2)


@fx(-13, 3)
def rugido(i):
    return eco(bramido([1.9, 2.3, 1.7][i], [92, 74, 112][i]), .3, 2.0, 3800)


@fx(-15, 2)
def muerte_g(i):
    d = 1.2
    return eco(capas((bramido(d, [104, 84][i], .12), .9, 0), (golpe(.6, 95, 32, .16), 1.2, .8), (granos(.6, 40, 100, 900, .010, lambda x: np.exp(-3 * x)), .5, .82)), .18, 1.3)


@fx(-11)
def jefe_muere(i):
    r = movil(ruido(3.2, 1.3), curva(3.2, (0, 120), (1.6, 420), (3.2, 90), exp=True), .8, 'bajo') * campana_(3.2, .5)
    l = [(bramido(2.5, 66, .1), 1, 0), (r, .7, .2), (golpe(1.6, 90, 26, .4), 1.6, 1.75), (granos(1.8, 120, 90, 1300, .012, lambda x: np.exp(-2.6 * x)), .6, 1.75), (ex_fis(0), .8, 1.74), (golpe(.7, 75, 30, .2), 1, .9)]
    return eco(satura(capas(*l), 1.4), .34, 2.8)


@fx(-15)
def caida(i):
    l = [(golpe(.6, 105, 36, .15), 1.1, .16), (chasquido(.2, 250, 1800, .05), .5, .16), (voz(.42, curva(.42, (0, 165), (.42, 88)), [(620, 4, 1), (1150, 5, .5), (2500, 6, .2)], .5, .9, .1) * cae(.42, .14, .02), .4, 0)]
    for k in range(6):
        l.append((modal(.4, u(700, 1900) * PLACA, [.08, .06, .05, .035, .025, .018, .012, .01, .008], desafina=.04), .22, u(.12, .5)))
    l.append((modal(2.6, 73.4 * CAMPANA * 2, 1.2 / np.sqrt(CAMPANA * 2), [.4, 1, .3, .5, .4, .25, .2, .15, .1, .05]), .3, .3))
    return eco(capas(*l), .24, 2.0)


@fx(-18)
def aliado_cae(i):
    return orquesta(120, (60, 'a4:.5 eb4:1.4', .85), (44, 'a3+eb4:2', .7), (47, 'd2:.5 d2:1', .8), cola=.8, rt=1.3, mezcla=.25)


@fx(-16)
def revive(i):
    y = orquesta(100, (46, 'd3:.1 a3:.1 d4:.1 f#4:.1 a4:.1 d5:.1 f#5:.1 a5:.1 d6:1.2', .85), (52, 'd4+a4+d5:2.4', .7, .3), (48, 'd3+a3+f#4:2.4', .6, .3), cola=1.2, rt=2., mezcla=.35)
    c = capas((golpe(.3, 80, 48, .07), 1, 0), (golpe(.3, 80, 48, .07), .7, .24))
    y[:, :len(c)] += c[:y.shape[1]] * .25
    return y


@fx(-20)
def pocion(i):
    l = [(onda(curva(.05, (0, 330), (.05, 1100), exp=True)) * cae(.05, .012, .001), 1, 0), (chasquido(.02, 700, 5000, .004), .5, 0)]
    for k in range(3):
        d = .11
        g = onda(curva(d, (0, 210), (.04, 430 + 40 * k), (d, 170), exp=True)) * campana_(d, .35) + movil(ruido(d, .5), curva(d, (0, 420), (.05, 900), (d, 380)), 4) * campana_(d, .4) * .5
        l.append((g, .8, .14 + k * .15))
    for k, f in enumerate((880, 1174.7, 1760)):
        l.append((modal(.6, f * CUENCO, [.18, .08, .04, .02], [1, .3, .12, .05]), .17, .5 + .06 * k))
    return eco(capas(*l), .14, .9)


@fx(-22)
def cepo(i):
    f = 820
    return capas((modal(.45, f * PLACA, [.12, .1, .08, .06, .05, .035, .025, .02, .01], desafina=.02), .6, 0), (modal(.4, f * 1.18 * PLACA, [.1, .08, .06, .05, .04, .03, .02, .015, .01], desafina=.02), .5, .011),
                 (chasquido(.03, 1500, 11000, .004), .9, 0), (golpe(.16, 190, 75, .035), .9, .006))


@fx(-19)
def alerta(i):
    d = .42
    b = pasa(onda(curva(d, (0, 233), (.06, 220), (d, 207)), 'sierra') + onda(curva(d, (0, 236), (d, 209)), 'sierra'), 120, 1500) * campana_(d, .12, 1, 1.5)
    return eco(capas((golpe(.3, 130, 62, .08), 1, 0), (golpe(.3, 130, 62, .08), .8, .12), (b, .5, 0)), .15, .9)


# ───────────────────────── mundo ─────────────────────────
@fx(-19, 2)
def cofre(i):
    d = .62
    p, l = 0., [(modal(.3, u(820, 960) * PLACA, [.08, .06, .05, .04, .03, .02, .015, .01, .008], desafina=.02), .5, 0), (modal(.16, 260 * MADERA, [.04, .025, .015, .01, .006]), .9, .01), (chasquido(.03, 1200, 8000, .005), .5, 0)]
    c, f = .14, u(34, 44)
    while c < .14 + d:                               # chirrido de bisagra: tirones muy seguidos
        x = (c - .14) / d
        l.append((modal(.06, (300 + 160 * np.sin(np.pi * x)) * np.array([1, 2.31, 3.9, 6.2]), [.012, .010, .007, .004], [.6, 1, .8, .4], desafina=.02), .15 * np.sin(np.pi * x) + .02, c))
        c += u(.8, 1.2) / (f * (1 + 1.1 * np.sin(np.pi * x)))
    l.append((golpe(.25, 120, 62, .06), .8, .14 + d))
    for k in range(7):
        l.append((modal(.6, u(1400, 3600) * CUENCO, [.2, .08, .04, .02], [1, .3, .1, .05]), .06, .3 + k * .075))
    return eco(capas(*l), .16, 1.1)


@fx(-18, 2)
def palanca(i):
    l = []
    for k in range(4):
        l.append((modal(.12, u(1050, 1200) * PLACA[:6], [.022, .018, .014, .01, .008, .006], desafina=.03), .4, k * .075))
        l.append((golpe(.06, 210, 130, .012), .4, k * .075))
    l += [(modal(.6, 390 * PLACA, [.18, .14, .1, .08, .06, .04, .03, .02, .01], desafina=.02), .6, .36), (golpe(.3, 130, 52, .07), 1, .36), (chasquido(.05, 700, 6000, .01), .5, .36)]
    return eco(capas(*l), .2, 1.3)


@fx(-24)
def apaga(i):
    """Soplo sobre una llama y siseo de la mecha."""
    d = .9
    t = t_(d)
    soplo = movil(ruido(d, .6), curva(d, (0, 420), (.10, 1500), (.34, 520), (d, 260)), 1.1) * cae(d, .15, .035)
    siseo = pasa(ruido(d), alto=3800) * cae(d, .22, .09) * .20 * (.7 + .3 * np.sin(2 * np.pi * 31 * t))
    return eco(capas((soplo, 1, 0), (siseo, 1, 0)), .18, .8)


@fx(-18)
def fuego(i):
    d = 1.1
    s = movil(ruido(d, .9), curva(d, (0, 180), (.16, 1500), (d, 420), exp=True), .75, 'bajo') * campana_(d, .16, 1.4, 1.8)
    return capas((s, 1.1, 0), (granos(d, 60, 1300, 7500, .0015, lambda x: np.exp(-1.6 * x)), .35, .05), (golpe(.4, 85, 45, .12), .6, .06))


@fx(-18, 3)
def pica(i):
    f = [1520, 1390, 1660][i]
    return eco(capas((modal(.9, f * np.array([1, 1.36, 2.11, 2.9, 3.7, 5.1]), [.26, .2, .13, .09, .06, .03], [1, .8, .6, .45, .3, .15], desafina=.006), .5, 0),
                     (chasquido(.02, 2500, 12000, .0025), .9, 0), (golpe(.1, 260, 120, .02), .6, 0), (granos(.25, 9, 900, 3800, .003, lambda x: np.exp(-4 * x)), .25, .02)), .14, 1.1)


@fx(-18)
def bendicion(i):
    return orquesta(92, (46, 'd4:.12 a4:.12 d5:.12 e5:.12 f#5:.12 a5:.12 d6:1.6', .8), (8, 'd6:.24 f#6:.24 a6:1.4', .6, .4), (52, 'd4+f#4+a4:2.6', .6), cola=1.3, rt=2.2, mezcla=.4)


@fx(-16)
def puerta(i):
    d = 1.15
    a = .55 + .45 * np.interp(t_(d), np.linspace(0, d, 46), AZ.random(46))
    g = movil(ruido(d, 1.2), curva(d, (0, 150), (d * .5, 210), (d, 160)), 1.6) * a * campana_(d, .3, .8, .5)
    h = movil(ruido(d, .5), 900, 1.2) * a ** 2 * campana_(d, .3, .8, .5)
    return eco(satura(capas((g, 1, 0), (h, .3, 0), (granos(d, 60, 160, 1500, .006), .4, 0), (golpe(.7, 110, 34, .17), 1.5, d - .06), (chasquido(.12, 200, 1800, .03), .6, d - .06)), 1.4), .24, 1.8)


@fx(-14)
def muro_cae(i):
    d = 1.5
    l = [(golpe(.7, 130, 36, .16), 1.2, 0), (granos(d, 150, 90, 1500, .012, lambda x: np.exp(-2.4 * x)), .9, 0), (movil(ruido(d, 1.1), curva(d, (0, 900), (d, 140), exp=True), .7, 'bajo') * cae(d, .4, .01), .7, 0)]
    for k in range(5):
        l.append((golpe(.3, u(90, 150), u(40, 60), .06), u(.4, .8), u(.12, .8)))
    return eco(satura(capas(*l), 1.5), .2, 1.5)


@fx(-17)
def reja(i):
    l, c = [], 0.
    while c < .75:
        l.append((modal(.14, u(900, 1500) * PLACA[:7], [.03, .025, .018, .014, .01, .008, .006], desafina=.05), u(.2, .4), c))
        c += u(.045, .075)
    l += [(modal(1.1, 310 * PLACA, [.32, .25, .2, .15, .1, .08, .05, .03, .02], desafina=.02), .6, .8), (golpe(.4, 120, 46, .1), 1.1, .8), (chasquido(.06, 900, 8000, .012), .6, .8)]
    return eco(capas(*l), .2, 1.5)


@fx(-17)
def portal(i):
    d = 1.3
    t = t_(d)
    f = 620 * 2 ** (np.sin(2 * np.pi * (2.2 * t + 1.6 * t * t)) * .8 + t * .6)
    s = movil(ruido(d, .4), f, 2.6) * campana_(d, .6, 1.3, 1.4)
    c = sum(onda(np.full(n_(d), h) * (1 + .008 * np.sin(2 * np.pi * (4 + k) * t))) for k, h in enumerate((146.8, 220, 293.7, 329.6))) * campana_(d, .6, 1.6, 1.4)
    return eco(capas((s, .9, 0), (c, .14, 0), (golpe(.7, 78, 40, .2), .9, .72)), .34, 2.)


# ───────────────────────── llamadas y fanfarrias ─────────────────────────
@fx(-14)
def gong(i):
    f = 87 * np.array([1, 1.42, 1.93, 2.21, 2.87, 3.4, 4.05, 5.1, 6.3, 7.7, 9.6, 12.1])
    a = modal(4., f, 1.9 / np.sqrt(np.arange(1, 13)), [1, .8, .8, .7, .6, .55, .45, .4, .3, .25, .2, .15], sube=.004, desafina=.005)
    s = movil(ruido(1.8, .3), 2600, .8) * campana_(1.8, .16, 1.2, 2.4)
    return eco(capas((a, .5, 0), (s, .12, .02), (golpe(.5, 95, 60, .16), .8, 0)), .25, 2.6)


@fx(-13)
def cuerno(i):
    d = 1.9
    t = t_(d)

    def toca(f, g):
        h = curva(d, (0, f * .93), (.12, f), (d - .3, f), (d, f * .96)) * (1 + .004 * np.sin(2 * np.pi * 5.2 * t) * np.clip(t - .4, 0, 1))
        x = onda(h, 'sierra') + .35 * onda(h * 1.004, 'sierra')
        return movil(x, curva(d, (0, 260), (.22, 1050), (1.2, 1300), (d, 420), exp=True), .9, 'bajo') * campana_(d, .2, .8, .55) * g
    s = pasa(ruido(d, .6), 300, 2600) * campana_(d, .1, .8, 1) * .05
    return eco(satura(toca(146.8, 1.) + toca(220.2, .42) + s, 1.5), .42, 2.8, 3600)


@fx(-13)
def fanfarria(i):
    return orquesta(126, (56, 'a4:.33 a4:.33 a4:.34 d5:1 a4:.5 d5:.5 f#5!:2.2', .9), (60, 'd4+f#4:1 d4+f#4:1 e4+g4:1 d4+f#4+a4:2.4', .85), (57, 'd3+a3:1 d3+a3:1 a2+e3:1 d3+a3:2.4', .85), (47, 'd2:.33 d2:.33 d2:.34 d2:1 a1:1 d2:2', .9), (128, 'r:3 49:2', .7), (48, 'a4+d5+f#5:2.6', .6, 2.8), cola=1.4, rt=1.9, mezcla=.3)


@fx(-13)
def victoria(i):
    return orquesta(112, (56, 'd5:.5 d5:.25 d5:.25 a5:1.5 g5:.5 f#5:.5 e5:.5 d5!:3', .85), (60, 'f#4+a4:1 f#4+d5:1.5 e4+g4+c5:1.5 f#4+a4+d5:3', .85), (57, 'd3+a3:1 d3+a3:1.5 c3+g3:1.5 d3+a3:3', .85), (48, 'd4+f#4+a4:2.5 c4+e4+g4:1.5 d4+f#4+a4+d5:3.4', .75), (52, 'd4+a4+d5:3.4', .8, 4), (47, 'd2:.5 d2:.25 d2:.25 d2:1.5 c2:.75 c2:.75 d2:2', .95), (128, '49:4 57:3', .75), (14, 'd5:1 a5:2', .5, 4), cola=1.6, rt=2.3, mezcla=.32)


@fx(-15)
def derrota(i):
    return orquesta(66, (42, 'd3:1 c3:.5 bb2:.5 a2:1 d2:2.4', .85), (48, 'd4+f4+a4:1 c4+f4+a4:.5 bb3+d4+g4:.5 a3+c#4+e4:1 a3+d4+f4:2.4', .7), (60, 'a4:1 a4:.5 g4:.5 e4:1 d4:2.4', .7), (14, 'd4:2 r:1 d4:2', .5), (47, 'd2:3 d2:2', .6), cola=1.8, rt=2.6, mezcla=.38)


@fx(-13)
def nivel(i):
    return orquesta(120, (46, 'd3:.125 f#3:.125 a3:.125 d4:.125 f#4:.125 a4:.125 d5:.125 f#5:.125 a5:.125 d6:1.6', .9), (56, 'd5:.5 a5!:2', .75, 1), (60, 'd4+f#4+a4:.5 d4+a4+d5:2', .85, 1), (48, 'd4+f#4+a4+d5:3', .7, .6), (14, 'd5:2', .6, 1.5), (9, 'a5:.25 d6:.25 f#6:1.5', .55, 1.4), (47, 'd2:.12 d2:.12 d2:.12 d2:.14 d2:1.6', .85, .98), (128, '49:2', .6, 1.5), cola=1.3, rt=1.9, mezcla=.32)


@fx(-17)
def hallazgo(i):
    return orquesta(104, (46, 'a3:.14 c#4:.14 e4:.14 a4:.14 c#5:.14 e5:.14 a5:1.3', .85), (8, 'e6:.28 a6:1.2', .6, .55), (48, 'a3+e4+a4+c#5:1.9', .5, .3), cola=1.1, rt=1.8, mezcla=.34)


@fx(-17)
def secreto(i):
    return orquesta(76, (8, 'd5:.25 g#5:.25 a5:.25 c#6:.25 e6:.25 g#6:1.6', .7), (14, 'd4:2.6', .5), (49, 'd3+a3+e4+g#4:3', .55), (52, 'e4+a4:2.4', .45, .6), (11, 'a4:.5 d5:.5 g#4:1.5', .5, .5), cola=1.7, rt=2.8, mezcla=.45)


@fx(-21)
def lugar(i):
    return orquesta(92, (46, 'a3:.14 d4:.14 a4:.14 d5:.14 f5:1.6', .7), (73, 'd5:.5 a5:1.7', .5, .28), (49, 'd3+a3+f4:2.4', .5), cola=1.2, rt=2.4, mezcla=.42)


@fx(-19)
def mision(i):
    return orquesta(112, (46, 'd4:.17 a4:.17 d5:.17 f5:.17 a5:1.1', .85), (9, 'd6:.34 a6:1', .5, .34), (60, 'd4+a4:1.7', .6), (45, 'd3+a3:.34 d3+a3:.34 d3:.6', .7), cola=.9, rt=1.5, mezcla=.28)


@fx(-20)
def don(i):
    return orquesta(96, (11, 'd5:.2 a5:.2 e6:1.1', .75), (46, 'd4:.1 a4:.1 d5:.1 e5:.1 a5:1', .7), (88, 'd4+a4+e5:1.9', .5), cola=.9, rt=1.7, mezcla=.35)


@fx(-20)
def don_ok(i):
    return orquesta(120, (46, 'd4+a4+d5+f#5:1', .85), (9, 'a5:.12 d6:.9', .6), (14, 'd5:1.1', .45), cola=.7, rt=1.3, mezcla=.28)


# ───────────────────────── botín ─────────────────────────
@fx(-22, 2)
def cae_(i):
    return capas((golpe(.12, 150, 80, .03), .8, 0), (chasquido(.08, 300, 2200, .016), .4, 0), (modal(.3, u(1700, 2300) * PLACA[:7], [.06, .05, .035, .025, .018, .012, .008], desafina=.02), .28, .015))


@fx(-20)
def cae_rara(i):
    c = lambda f: modal(.9, f * CUENCO, [.28, .12, .05, .03], [1, .35, .15, .06])
    return eco(capas((cae_(0), .6, 0), (c(1174.7), .4, .05), (c(1760), .4, .15)), .24, 1.3)


@fx(-18)
def cae_epica(i):
    y = orquesta(120, (9, 'd6:.2 a6:.2 d7:1', .7), (46, 'd4:.1 a4:.1 d5:.1 f5:.1 a5:1', .85), (52, 'd4+f4+a4:1.6', .55), cola=1., rt=1.8, mezcla=.34)
    g = golpe(.6, 100, 44, .15) * .5
    y[:, :len(g)] += g
    return y


@fx(-14)
def cae_legen(i):
    y = orquesta(112, (46, 'd3:.09 a3:.09 d4:.09 f#4:.09 a4:.09 d5:.09 f#5:.09 a5:1.6', .95), (60, 'd4+a4:.75 f#4+d5!:2', .9, .2), (56, 'a4:.75 d5:2', .6, .2), (52, 'd4+f#4+a4+d5:2.6', .8, .4), (9, 'd6:.25 f#6:.25 a6:1.5', .6, .8), (47, 'd2:.75 d2:2', .95, .2), (128, '49:2', .6, .95), cola=1.4, rt=2.2, mezcla=.36)
    g = golpe(1.2, 105, 34, .3)
    y[:, :len(g)] += g * .7
    return y


@fx(-13)
def cae_mitica(i):
    y = orquesta(96, (52, 'd4+f4+a4:1 bb3+d4+f4+bb4:1 d4+f#4+a4+d5:2.6', .9), (61, 'd3+a3:1 bb2+f3+bb3:1 d3+a3+d4!:2.6', .9), (46, 'd4:.12 f4:.12 a4:.12 d5:.12 f5:.12 a5:.12 d6:1 r:.28 a5:.12 d6:.12 f#6:.12 a6:1.4', .85), (47, 'd2:1 bb1:1 d2:2.4', 1.), (14, 'd4:1 bb4:1 d5:2.4', .7), (128, '49:2 57:2.4', .7), (48, 'd4+f4+a4:1 d4+f4+bb4:1 d4+f#4+a4+d5:2.6', .7), cola=1.6, rt=2.6, mezcla=.4)
    g = golpe(1.6, 95, 28, .42)
    y[:, :len(g)] += g * .8
    return y


@fx(-11)
def cae_ancestral(i):
    y = orquesta(72, (52, 'd4+f4+a4+d5:1.5 bb3+d4+f4+bb4:1.5 c4+e4+g4+c5:1 d4+f#4+a4+d5:4', 1.), (61, 'd3+a3+d4:1.5 bb2+f3+bb3:1.5 c3+g3+c4:1 d3+a3+d4+f#4:4', .95), (56, 'a4:1.5 bb4:1.5 c5:1 d5!:3.5', .7), (48, 'd4+f4+a4+d5:1.5 d4+f4+bb4+d5:1.5 e4+g4+c5+e5:1 f#4+a4+d5+f#5:4', .85), (14, 'd4:1.5 bb4:1.5 c5:1 d5:3', .8), (47, 'd2:1.5 bb1:1.5 c2:.5 c2:.5 d2:3', 1.), (128, '49:3 57:1 49:3', .85), (46, 'r:4 d4:.1 a4:.1 d5:.1 f#5:.1 a5:.1 d6:.1 f#6:.1 a6:2.4', .9), (19, 'd2+d3+a3:1.5 bb1+bb2+f3:1.5 c2+c3+g3:1 d2+d3+a3:4', .6), cola=2.6, rt=3.4, mezcla=.42)
    for c, k in ((0, 1.), (1.25, .6), (3.33, 1.)):
        g = golpe(2.2, 90, 24, .6) * k
        q = int(c * SR)
        y[:, q:q + len(g)] += g * .8
    return y


@fx(-14)
def ancestral(i):
    d = 1.75
    t = t_(d)
    s = movil(ruido(d, .6), curva(d, (0, 110), (d, 3200), exp=True), 1.2) * (t / d) ** 2.2
    v = voz(d, curva(d, (0, 55), (d, 82)), [(curva(d, (0, 320), (d, 900)), 5, 1), (1900, 6, .4)], .4, .6, .1, (5, .01)) * (t / d) ** 1.6
    c = sum(onda(curva(d, (0, h * .5), (d, h))) for h in (293.7, 295.4, 440, 587.3)) * (t / d) ** 2
    l = [(s, 1, 0), (v, .5, 0), (c, .14, 0)] + [(golpe(.3, 85, 42, .08), .9, x) for x in (0, .22, .62, .84, 1.12, 1.30, 1.45, 1.58)]
    return np.concatenate([capas(*l)[:n_(d)] * np.clip((d - t) / .02, 0, 1), np.zeros(10)])


# ───────────────────────── pasos ─────────────────────────
@fx(-31, 4)
def paso_hierba(i):
    d = .13
    return capas((movil(ruido(d), u(2100, 2900), .8) * campana_(d, .3, 1.2, 1.5) * (1 + .6 * np.interp(t_(d), np.linspace(0, d, 12), AZ.standard_normal(12))), .7, 0), (golpe(.07, 120, 72, .016), .9, .01))


@fx(-30, 4)
def paso_piedra(i):
    return capas((chasquido(.035, 900, 5000, .006), .6, 0), (golpe(.07, 180, 92, .015), 1, 0), (granos(.09, 5, 1200, 4200, .002), .3, .01), (chasquido(.03, 700, 3500, .006), .25, .055))


@fx(-32, 4)
def paso_arena(i):
    d = .17
    return capas((movil(ruido(d), u(2800, 3800), .6) * campana_(d, .34, 1.2, 1.4), .8, 0), (golpe(.07, 105, 66, .018), .7, .01))


@fx(-30, 4)
def paso_nieve(i):
    d = .19
    return capas((granos(d, 44, 1300, 5200, .002, lambda x: np.sin(np.pi * x) + .1), .9, 0), (movil(ruido(d), 2200, .8) * campana_(d, .35), .35, 0), (golpe(.08, 115, 64, .02), .7, .01))


@fx(-29, 4)
def paso_agua(i):
    d = .24
    l = [(movil(ruido(d, .3), curva(d, (0, 700), (.08, 2300), (d, 1100), exp=True), .9) * campana_(d, .24, 1, 1.7), .7, 0), (golpe(.08, 130, 70, .02), .6, 0)]
    for k in range(4):
        f = u(600, 1300)
        l.append((onda(curva(.05, (0, f), (.05, f * 1.9), exp=True)) * campana_(.05, .2), .22, u(.03, .15)))
    return capas(*l)


@fx(-29, 4)
def paso_madera(i):
    return capas((modal(.14, u(170, 230) * MADERA, [.035, .022, .012, .008, .005], desafina=.04), .9, 0), (chasquido(.03, 600, 3500, .005), .4, 0), (golpe(.07, 140, 82, .015), .7, 0))


# ───────────────────────── ambientes (estéreo, en bucle) ─────────────────────────
AMB = {}


def amb(nivel, d=16.):
    def pon(f):
        AMB['amb_' + f.__name__[2:]] = (f, d, nivel)
        return f
    return pon


def lento(d, paso, a=0., b=1.):
    """Curva aleatoria suave entre a y b."""
    k = int(d / paso) + 3
    p = AZ.random(k)
    x = t_(d) / paso
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return a + (b - a) * (p[i] * (1 - f) + p[i + 1] * f)


def par(f):
    """Dos canales distintos de lo mismo."""
    return np.stack([f(), f()])


def viento(d, f0, f1, q=.9, color=.6, paso=1.7, silba=0.):
    def uno():
        m = lento(d, paso) ** 1.4
        y = movil(ruido(d, color), f0 + (f1 - f0) * m, q) * (.25 + .75 * m)
        if silba:
            y += movil(ruido(d, .3), (f1 * 1.6) * (1 + .25 * lento(d, 1.1, -1, 1)), 14) * m ** 2 * silba
        return y
    return par(uno)


def salpica(d, n, f, amp=(.2, 1.), rt=1.2, mezcla=.4):
    """Reparte n sonidos cortos por el tiempo y el espacio."""
    y = np.zeros((2, n_(d)))
    for k in range(n):
        x = eco(f(), mezcla, rt)
        i = int(u(0, max(.01, d - len(x) / SR)) * SR)
        x = x[:y.shape[1] - i]
        p, g = u(.12, .88), u(*amp)
        y[0, i:i + len(x)] += x * g * np.sqrt(1 - p)
        y[1, i:i + len(x)] += x * g * np.sqrt(p)
    return y


def pio():
    d, f = u(.08, .2), u(2300, 4300)
    n = AZ.integers(2, 6)
    l = [(onda(curva(d, (0, f * u(.8, 1.2)), (d * .4, f * u(1., 1.35)), (d, f * u(.75, 1.1)))) * campana_(d, .35), .5, k * d * 1.35) for k in range(n)]
    return capas(*l)


def buho():
    l = [(onda(curva(e, (0, 330), (e * .3, 372), (e, 325)) * 1.) * campana_(e, .3, 1, 1) + .1 * soplo(e, 330, 370, 330, 9), 1, c) for c, e in ((0, .28), (.52, .16), (.74, .5))]
    return pasa(capas(*l), None, 1200)


def grillos(d, f=4300, paso=.42):
    t = t_(d)
    y = np.zeros(len(t))
    for k in range(4):
        h, r, q = f * u(.9, 1.12), u(.8, 1.25), u(0, 1)
        y += onda(np.full(len(t), h)) * (np.sin(2 * np.pi * u(26, 34) * t) > .1) * ((t * r / paso + q) % 1 < .42) * lento(d, 2.2) * .3
    return pasa(y, 2500, 9000)


def gota():
    f = u(700, 1600)
    return capas((onda(curva(.07, (0, f), (.07, f * 1.7), exp=True)) * cae(.07, .018, .001), 1, 0), (chasquido(.01, 2000, 8000, .001), .15, 0))


def rana():
    d, f, r = u(.25, .5), u(240, 520), u(26, 44)
    t = t_(d)
    return movil(onda(np.full(n_(d), r), 'sierra') + .2 * ruido(d), f, 9) * campana_(d, .3, .6, .8) + movil(onda(np.full(n_(d), r), 'sierra'), f * 2.7, 9) * campana_(d, .3, .6, .8) * .4


def burbuja():
    f = u(120, 300)
    return onda(curva(.12, (0, f), (.12, f * 2.2), exp=True)) * campana_(.12, .5)


def susurro():
    d = u(.5, 1.2)
    a = lento(d, .07) ** 2
    return (movil(ruido(d), curva(d, (0, u(900, 1600)), (d * .5, u(1500, 2600)), (d, u(800, 1500))), 5) + movil(ruido(d), 4800, 3) * .5) * a * campana_(d, .4)


@amb(-36)
def a_bosque(d):
    return viento(d, 260, 620, .7, .7) * .8 + par(lambda: movil(ruido(d), 3400, .6) * lento(d, .5) * lento(d, 2.3) * .16) + salpica(d, 7, pio, (.04, .14), 1.6, .8) + salpica(d, 1, buho, (.12, .2), 2.6, 1.2)


@amb(-35)
def a_montanas(d):
    return viento(d, 220, 760, 1.1, .5, 2.1, .5) + salpica(d, 2, lambda: tono_(pica(0), .7), (.02, .05), 3., 2.)


@amb(-36)
def a_desierto(d):
    return viento(d, 300, 900, .8, .4, 2.6, .25) + par(lambda: pasa(ruido(d), 4500, 11000) * lento(d, 1.6) ** 2 * .10)


@amb(-35)
def a_pantanos(d):
    return viento(d, 160, 330, .7, .9) * .5 + np.stack([grillos(d, 4700), grillos(d, 5200, .3)]) * .10 + salpica(d, 22, rana, (.05, .22), 1.2, .5) + salpica(d, 12, burbuja, (.1, .4), .8, .3) + salpica(d, 6, gota, (.05, .15))


@amb(-33)
def a_congelado(d):
    return viento(d, 420, 1150, 2.6, .3, 1.9, 1.1) + par(lambda: pasa(ruido(d), 5000, 12000) * lento(d, 1.2) ** 2 * .06) + salpica(d, 3, lambda: tono_(modal(.5, u(300, 600) * VIDRIO, .07, desafina=.05), .8), (.03, .1), 2.4, 1.2)


@amb(-35)
def a_muertos(d):
    return viento(d, 140, 420, 1.4, .8, 2.2, .3) + salpica(d, 7, susurro, (.03, .12), 3., 1.6) + salpica(d, 1, lambda: modal(5., 98 * CAMPANA * 2, 2.2 / np.sqrt(CAMPANA * 2), [.4, 1, .3, .5, .4, .25, .2, .15, .1, .05]), (.03, .05), 3.4, 1.4)


@amb(-34)
def a_dragon(d):
    hervor = lambda: movil(ruido(d, .8), 420 + 260 * lento(d, .8), .9) * (.3 + .7 * lento(d, .5)) * .8
    return par(lambda: movil(ruido(d, 1.6), 90 + 60 * lento(d, .9), .8, 'bajo') * (.6 + .4 * lento(d, .6))) * .6 + par(hervor) + par(lambda: granos(d, 420, 900, 6000, .0018) * .5) + viento(d, 380, 900, .9, .5, 2.2) * .35 + salpica(d, 10, lambda: tono_(burbuja(), .5), (.2, .5), 1., .3) + salpica(d, 1, lambda: pasa(bramido(1.8, 80), None, 900), (.05, .08), 3.4, 2.5)


@amb(-34)
def a_eclipse(d):
    t = t_(d)
    g = lambda: sum(onda(np.full(n_(d), round(h * d) / d)) * (.5 + .5 * np.sin(2 * np.pi * (k + 1) / d * t + u(0, 6))) for k, h in enumerate((55, 55.4, 82.4, 77.8, 110.3, 116.5)))
    a = lambda: sum(onda(np.full(n_(d), round(h * d) / d)) * lento(d, 2.6) ** 2 for h in (440, 466.2, 659.3, 698.5, 880.6))
    return par(g) * .14 + par(a) * .05 + viento(d, 320, 900, 2., .5, 2.8, .4) * .8 + salpica(d, 9, susurro, (.03, .10), 3.4, 2.) + salpica(d, 4, lambda: modal(2.4, u(500, 1300) * CUENCO, [.9, .4, .2, .1], sube=.6), (.02, .05), 3.4, 1.4)


@amb(-36)
def a_mazmorra(d):
    return par(lambda: movil(ruido(d, 1.4), 130 + 60 * lento(d, 2), .8, 'bajo') * (.6 + .4 * lento(d, 1.4))) * .3 + viento(d, 340, 760, 2.2, .5, 2.4, .25) * .7 + salpica(d, 13, gota, (.12, .4), 2.6, 1.2) + salpica(d, 2, lambda: tono_(modal(.5, u(900, 1500) * PLACA, .05, desafina=.04), .8), (.02, .05), 2.8, 1.6)


@amb(-34)
def a_campamento(d):
    f = par(lambda: movil(ruido(d, 1.1), 260 + 180 * lento(d, .18), .7, 'bajo') * (.4 + .6 * lento(d, .22)) * .7 + granos(d, 150, 1200, 7000, .0016) * .4)
    return f + par(lambda: granos(d, 260, 1500, 8000, .0014)) * .5 + viento(d, 340, 900, .8, .5) * .45 + np.stack([grillos(d, 4200), grillos(d, 4500)]) * .05 + salpica(d, 1, buho, (.08, .12), 2.8, 1.3)


@amb(-31)
def a_coliseo(d):
    def uno():
        y = np.zeros(n_(d))
        for f, q, g in ((420, 1.6, 1.), (820, 2., .8), (1350, 2.4, .5), (2500, 2., .25)):
            y += movil(ruido(d, .3), f * (1 + .1 * lento(d, .4, -1, 1)), q) * (.45 + .55 * lento(d, .16)) * (.5 + .5 * lento(d, 2.2)) * g
        return y
    grito = lambda: voz(u(.4, .9), u(180, 330), [(700, 4, 1), (1200, 5, .7), (2600, 6, .3)], .3, .6, .0) * .5
    return par(uno) + salpica(d, 16, lambda: (lambda x: x * campana_(len(x) / SR, .3))(grito()), (.04, .14), 2., 1.4)


def bucle(f, d, cruce=2.):
    """Genera d+cruce segundos y funde el final con el principio para que no se note el corte."""
    x = f(d + cruce)
    n, c = n_(d), n_(cruce)
    y = x[:, :n].copy()
    k = np.sin(np.linspace(0, np.pi / 2, c))
    c = min(c, x.shape[1] - n)
    y[:, :c] = x[:, :c] * k[:c] + x[:, n:n + c] * k[:c][::-1]
    return y


# ───────────────────────── fábrica ─────────────────────────
def guarda(x, n, largo):
    """Los cortos quedan en WAV (el juego los pasa a QOA); ambientes y fanfarrias, en Ogg Vorbis."""
    w, o = f'{SAL}/{n}.wav', f'{SAL}/{n}.ogg'
    for r in (w, o):
        if os.path.exists(r):
            os.remove(r)
    escribe(x, w)
    if largo:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w, '-c:a', 'libvorbis', '-q:a', '2.5', '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact', o], check=True)
        os.remove(w)


def ruta(n):
    return next(f'{SAL}/{n}.{e}' for e in ('wav', 'ogg') if os.path.exists(f'{SAL}/{n}.{e}'))


def hazlo(n):
    s = sum(ord(c) * (k + 3) for k, c in enumerate(n))
    if n in AMB:
        f, d, nv = AMB[n]
        siembra(s)
        x = bucle(f, d)
        x *= db(nv) / np.sqrt((x ** 2).mean())
        m = np.abs(x).max()
        if m > .9:
            x = np.tanh(x / .9) * .9
        guarda(x, n, True)
        return [n]
    f, v, nv = FX[n]
    l = []
    for i in range(v):
        siembra(s * 31 + i)
        x = f(i)
        o = x
        for k in (.12, .25, .45, .7, 1., 1.5):    # hasta que se oiga bien en el altavoz de un teléfono
            if en_telefono(mono(x)) > -4:
                break
            x = presencia(o, k) if o.ndim == 1 else np.stack([presencia(c, k) for c in o])
        if x.ndim == 2:
            g = nivela(mono(x), nv)
            k = np.abs(g).max() / (np.abs(mono(x)).max() + 1e-9)
            y = x * k
            m = np.abs(y).max()
            y = np.tanh(y / .95) * .95 if m > .95 else y
            q = len(recorta(mono(y), .003))
            y = y[:, :q]
            y[:, -n_(.05):] *= np.linspace(1, 0, n_(.05))
        else:
            y = nivela(recorta(x), nv)
        r = n if i == 0 else f'{n}_{i + 1}'
        guarda(y, r, y.shape[-1] > 2.4 * SR)
        l.append(r)
    return l


if __name__ == '__main__':
    import time
    a = sys.argv[1:]
    j = int(a[a.index('-j') + 1]) if '-j' in a else 3
    hoja = a[a.index('--hoja') + 1] if '--hoja' in a else None
    fil = [x for k, x in enumerate(a) if not x.startswith('-') and (k == 0 or a[k - 1] not in ('-j', '--hoja'))]
    os.makedirs(SAL, exist_ok=True)
    l = [n for n in list(FX) + list(AMB) if not fil or any(n.startswith(f) for f in fil)]
    t0 = time.time()
    if j > 1 and len(l) > 2:
        from multiprocessing import Pool
        with Pool(j) as p:
            r = p.map(hazlo, l, chunksize=1)
    else:
        r = [hazlo(n) for n in l]
    r = sum(r, [])
    print(f'{len(r)} sonidos · {time.time() - t0:.0f} s · {sum(os.path.getsize(ruta(x)) for x in r) / 1e6:.1f} MB')
    if hoja:
        subprocess.run([sys.executable, os.path.join(AQUI, 'espectros.py'), hoja] + [ruta(x) for x in r])
