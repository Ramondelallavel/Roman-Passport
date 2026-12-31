"""Piezas de la interfaz (marcos, botones, barras, ranuras, mandos) esculpidas con campos de distancia.
Salida: ui.png (atlas a doble resolución) y ui.json  nombre → [x, y, ancho, alto, m.izq, m.arr, m.der, m.aba]
Uso: python3 interfaz.py [hoja.png]"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

AQUI = os.path.dirname(os.path.abspath(__file__))
E = 2    # píxeles de textura por punto de diseño
SS = 3   # sobremuestreo
K = E * SS

BRONCE = (np.array([.10, .055, .03]), np.array([.52, .31, .13]), np.array([1.0, .80, .46]))
ORO = (np.array([.24, .12, .03]), np.array([.90, .58, .18]), np.array([1.0, .95, .70]))
ACERO = (np.array([.07, .08, .11]), np.array([.36, .41, .50]), np.array([.86, .92, 1.0]))
HIERRO = (np.array([.035, .04, .055]), np.array([.15, .17, .22]), np.array([.48, .54, .64]))
AZUL, NOCHE = np.array([.09, .22, .52]), np.array([.030, .040, .072])


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ruido(w, h, e, sem=3, n=4):
    g = np.random.default_rng(sem)
    o = np.zeros((h, w))
    for i in range(n):
        s = e / 2 ** i
        r = g.random((int(h / s) + 4, int(w / s) + 4))
        o += nd.zoom(r, s, order=1)[:h, :w] / 2 ** i
    return (o - o.min()) / (o.max() - o.min() + 1e-9)


class Lienzo:
    """Lienzo en puntos de diseño con origen en el centro."""

    def __init__(s, w, h):
        s.w, s.h = w, h
        W, H = int(w * K), int(h * K)
        s.X, s.Y = np.meshgrid((np.arange(W) + .5) / K - w / 2, (np.arange(H) + .5) / K - h / 2)
        s.rgb, s.a = np.zeros((H, W, 3)), np.zeros((H, W))

    def rect(s, w, h, r=0., x=0., y=0.):
        qx, qy = np.abs(s.X - x) - w / 2 + r, np.abs(s.Y - y) - h / 2 + r
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r

    def corte(s, w, h, c, x=0., y=0.):
        """Rectángulo de esquinas cortadas a bisel."""
        qx, qy = np.abs(s.X - x) - w / 2, np.abs(s.Y - y) - h / 2
        return np.maximum(np.maximum(qx, qy), (qx + qy + c) * .70710678)

    def muesca(s, w, h, c):
        """Rectángulo con las esquinas mordidas en arco (marco clásico)."""
        qx, qy = np.abs(s.X) - w / 2, np.abs(s.Y) - h / 2
        return np.maximum(np.maximum(qx, qy), c - np.hypot(qx, qy))

    def circ(s, r, x=0., y=0.):
        return np.hypot(s.X - x, s.Y - y) - r

    def rombo(s, rx, ry, x=0., y=0.):
        return (np.abs(s.X - x) / rx + np.abs(s.Y - y) / ry - 1) * min(rx, ry) * .8

    def poli(s, P):
        """Distancia con signo a un polígono."""
        P = np.asarray(P, float)
        d = np.full(s.X.shape, 1e9)
        g = np.ones(s.X.shape)
        for i in range(len(P)):
            a, b = P[i], P[i - 1]
            ex, ey = b[0] - a[0], b[1] - a[1]
            wx, wy = s.X - a[0], s.Y - a[1]
            t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
            d = np.minimum(d, np.hypot(wx - ex * t, wy - ey * t))
            c1, c2, c3 = s.Y >= a[1], s.Y < b[1], ex * wy > ey * wx
            g = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -g, g)
        return d * g

    def cob(s, d):
        return np.clip(.5 - d * K, 0, 1)

    def mete(s, rgb, a):
        a = np.clip(a, 0, 1)
        o = a + s.a * (1 - a)
        rgb = np.broadcast_to(rgb, s.rgb.shape)
        s.rgb = np.where(o[..., None] > 1e-6, (rgb * a[..., None] + s.rgb * (s.a * (1 - a))[..., None]) / np.maximum(o, 1e-6)[..., None], s.rgb)
        s.a = o
        return s

    def suma(s, rgb, k):
        s.rgb = np.clip(s.rgb + np.asarray(rgb)[None, None] * np.asarray(k)[..., None], 0, 1)
        return s

    def metal(s, d, alto, tono, fuerza=1.0, sem=1, sucio=.35):
        """Pinta metal labrado: `d` es el campo de distancia (dentro < 0) y `alto` el relieve en puntos."""
        g = nd.gaussian_filter(alto, K * .16)
        gy, gx = np.gradient(g, 1 / K)
        nz = 1 / np.sqrt(gx * gx + gy * gy + 1)
        nx, ny = -gx * nz, -gy * nz
        L = np.array([-.42, -.72, .55]); L /= np.linalg.norm(L)
        H = L + [0, 0, 1.]; H /= np.linalg.norm(H)
        dif = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
        esp = np.clip(nx * H[0] + ny * H[1] + nz * H[2], 0, 1) ** 26
        reb = np.clip(nx * .4 + ny * .75, 0, 1) ** 2 * .22
        n = ruido(g.shape[1], g.shape[0], 9 * K, sem)
        t = np.clip(dif * 1.05 * fuerza - .10 - sucio * .35 * (n - .3) + reb, 0, 1.15)
        o, m, c = tono
        rgb = np.where(t[..., None] < .55, o + (m - o) * suave(0, .55, t)[..., None], m + (c - m) * suave(.55, 1.12, t)[..., None])
        rgb = np.clip(rgb + c * (esp * .55 * fuerza)[..., None], 0, 1)
        return s.mete(rgb, s.cob(d))

    def sombra(s, d, k=.6, r=3., dy=1.):
        a = np.clip(1 - np.maximum(nd.shift(d, (dy * K, 0), order=1, mode='nearest'), 0) / r, 0, 1) ** 1.8 * k
        return s.mete(np.zeros(3), a * (1 - s.cob(d)))

    def fin(s):
        """Reduce al tamaño de textura con alfa premultiplicado."""
        W, H = int(s.w * E), int(s.h * E)
        q = np.dstack([s.rgb * s.a[..., None], s.a]).reshape(H, SS, W, SS, 4).mean((1, 3))
        al = q[..., 3:]
        rgb = np.where(al > 1e-4, q[..., :3] / np.maximum(al, 1e-4), 0)
        return (np.clip(np.dstack([rgb, al]), 0, 1) * 255 + .5).astype('uint8')


def lomo(t, c, w):
    """Cordón redondeado centrado en c de semiancho w."""
    return np.sqrt(np.clip(1 - ((t - c) / w) ** 2, 0, 1))


PIEZAS = {}


def pieza(*mar):
    def f(g):
        PIEZAS[g.__name__] = (g, mar)
        return g
    return f


def fondo(l, d, arriba, abajo, alfa=1., vin=0.):
    v = np.clip(l.Y / l.h + .5, 0, 1)[..., None]
    c = np.asarray(arriba) * (1 - v) + np.asarray(abajo) * v
    n = ruido(l.X.shape[1], l.X.shape[0], 14 * K, 8)
    c = c * (.90 + .2 * n)[..., None]
    if vin:
        c = c * (1 - vin * np.exp(np.minimum(d, 0) / 9))[..., None]
    l.mete(c, l.cob(d) * alfa)


def esquinas(l, w, h, tono, t=1.):
    """Remates de forja en las cuatro esquinas: púas, voluta y remache."""
    ax, ay = np.abs(l.X), np.abs(l.Y)
    ux, uy = w / 2 - ax, h / 2 - ay   # distancias a los bordes
    puaa = np.maximum(np.abs(uy - 2.2 * t) - 2.6 * t * np.clip(1 - ux / (30 * t), 0, 1) ** .8, np.maximum(ux - 30 * t, -ux - 2.5))
    puab = np.maximum(np.abs(ux - 2.2 * t) - 2.6 * t * np.clip(1 - uy / (30 * t), 0, 1) ** .8, np.maximum(uy - 30 * t, -uy - 2.5))
    voluta = np.abs(np.hypot(ux - 12 * t, uy - 12 * t) - 6.2 * t) - 1.05 * t
    voluta = np.maximum(voluta, -(ux + uy - 20.5 * t) * .7)
    voluta = np.where(ux + uy < 30 * t, voluta, 9)
    dia = (np.abs(ux - 5.2 * t) + np.abs(uy - 5.2 * t) - 6.6 * t) * .70710678
    d = np.minimum(np.minimum(puaa, puab), np.minimum(dia, voluta))
    l.sombra(d, .7, 2.5)
    l.metal(d, np.sqrt(np.clip(-d, 0, 2.4) * 2.6) * 1.15, tono, 1.12, 4)
    g = (np.abs(ux - 5.2 * t) + np.abs(uy - 5.2 * t) - 3.0 * t) * .70710678
    l.mete(np.array([.03, .02, .02]), l.cob(g - .7))
    b = np.clip(-g / 2, 0, 1)
    l.mete(np.array([.95, .45, .12]) * (.35 + .5 * b)[..., None] + np.array([1, .8, .4]) * (b ** 3 * .5)[..., None], l.cob(g))


# ── marcos y paneles ──────────────────────────────────────────────────────────

@pieza(44, 44, 44, 44)
def ventana():
    l = Lienzo(120, 120)
    d = l.muesca(108, 108, 5)
    l.sombra(d, .85, 6, 1.5)
    fondo(l, d + 2.5, [.052, .064, .108], [.022, .027, .050], .985, .35)
    t = -d
    al = lomo(t, 2.0, 2.0) * 1.7 + lomo(t, 6.3, .75) * .8
    l.metal(np.minimum(np.maximum(d, -d - 4.0), np.abs(d + 6.3) - .75), al, BRONCE, 1.05, 2)
    esquinas(l, 108, 108, ORO, .92)
    return l


@pieza(22, 22, 22, 22)
def panel():
    l = Lienzo(64, 64)
    d = l.corte(60, 60, 7)
    l.sombra(d, .5, 2, .5)
    fondo(l, d + 1, [.047, .058, .098], [.024, .030, .054], .93, .3)
    l.metal(np.maximum(d, -d - 1.7), lomo(-d, .85, .95) * 1.1, BRONCE, .9, 2)
    q = l.corte(54, 54, 5)
    l.mete(np.array([.62, .42, .2]), l.cob(np.abs(q) - .3) * .30)
    return l


@pieza(18, 18, 18, 18)
def panel_fino():
    l = Lienzo(52, 52)
    d = l.corte(50, 50, 5)
    fondo(l, d, [.036, .046, .080], [.020, .026, .048], .88, .2)
    l.metal(np.maximum(d, -d - 1.0), lomo(-d, .5, .6) * .8, HIERRO, 1.0, 2)
    return l


@pieza(16, 16, 16, 16)
def hundido():
    l = Lienzo(48, 48)
    d = l.rect(46, 46, 4)
    fondo(l, d, [.012, .015, .028], [.022, .028, .050], .92)
    l.mete(np.zeros(3), l.cob(d) * np.clip(1 + d / 4, 0, 1) ** 2 * .75 * np.clip(.6 - l.Y / 46, 0, 1))
    l.metal(np.maximum(d, -d - 1.0), -lomo(-d, .5, .6) * .8, HIERRO, .9, 2)
    return l


@pieza(14, 14, 14, 14)
def negro():
    """Placa translúcida para textos sobre el escenario."""
    l = Lienzo(40, 40)
    d = l.rect(38, 38, 6)
    l.mete(np.array([.012, .015, .028]), l.cob(d) * .62)
    l.mete(np.array([.55, .42, .26]), l.cob(np.abs(d + .5) - .35) * .35)
    return l


@pieza(20, 10, 20, 10)
def fila():
    l = Lienzo(60, 32)
    d = l.corte(58, 30, 4)
    fondo(l, d, [.072, .088, .142], [.044, .054, .090], .86)
    l.mete(np.array([.75, .82, 1.]), l.cob(np.abs(d + .5) - .3) * .16 * np.clip(.9 - l.Y / 30, 0, 1))
    return l


@pieza(20, 10, 20, 10)
def fila_on():
    l = Lienzo(60, 32)
    d = l.corte(58, 30, 4)
    fondo(l, d, [.26, .17, .06], [.12, .075, .03], .95)
    l.suma([.9, .55, .15], np.clip(1 + d / 7, 0, 1) ** 2 * .28 * l.cob(d))
    l.metal(np.maximum(d, -d - 1.2), lomo(-d, .6, .7) * 1., ORO, 1.05, 2)
    return l


@pieza(34, 14, 34, 14)
def placa():
    """Rótulo para nombres de lugar y cabeceras."""
    l = Lienzo(104, 40)
    w, h = 96, 30
    P = [(-w / 2, 0), (-w / 2 + 8, -h / 2), (w / 2 - 8, -h / 2), (w / 2, 0), (w / 2 - 8, h / 2), (-w / 2 + 8, h / 2)]
    d = l.poli(P)
    l.sombra(d, .8, 4)
    fondo(l, d, [.10, .082, .085], [.040, .032, .040], .96, .4)
    al = lomo(-d, 1.1, 1.1) * 1.3 + lomo(-d, 3.6, .45) * .6
    l.metal(np.maximum(d, -d - 2.2), al, BRONCE, 1.05, 3)
    l.metal(np.abs(d + 3.6) - .4, lomo(-d, 3.6, .45) * .6, BRONCE, .8, 3)
    for s in (-1, 1):
        r = l.rombo(6.5, 6.5, s * (w / 2 - .5), 0)
        l.sombra(r, .6, 2)
        l.metal(r, np.clip(-r, 0, 3) * 1.1, ORO, 1.1, 5)
    return l


@pieza(60, 18, 60, 18)
def titulo():
    """Cabecera ornamental de las ventanas."""
    l = Lienzo(180, 44)
    w, h = 150, 32
    P = [(-w / 2 - 10, 0), (-w / 2, -h / 2), (w / 2, -h / 2), (w / 2 + 10, 0), (w / 2, h / 2), (-w / 2, h / 2)]
    d = l.poli(P)
    l.sombra(d, .85, 5)
    fondo(l, d, [.17, .105, .07], [.055, .034, .032], 1., .45)
    l.metal(np.maximum(-d - 2.6, d), lomo(-d, 1.3, 1.3) * 1.6, ORO, 1.0, 3)
    l.metal(np.abs(d + 4.6) - .45, lomo(-d, 4.6, .5) * .6, BRONCE, .9, 3)
    for s in (-1, 1):
        x = s * (w / 2 + 3)
        r = l.rombo(9, 9, x, 0)
        l.sombra(r, .7, 2.5)
        l.metal(r, np.clip(-r, 0, 2.2) * 1.3, ORO, 1.1, 5)
        g = l.rombo(4.2, 4.2, x, 0)
        l.mete(np.array([.9, .32, .10]) * (.45 + np.clip(-g / 3, 0, 1) * .8)[..., None], l.cob(g))
    return l


@pieza(20, 20, 20, 20)
def sombra9():
    l = Lienzo(64, 64)
    d = l.rect(34, 34, 6)
    l.mete(np.zeros(3), np.clip(1 - np.maximum(d, 0) / 14, 0, 1) ** 2.2 * .8)
    return l


# ── botones ───────────────────────────────────────────────────────────────────

BOT = {'azul': ([.16, .33, .72], [.055, .125, .34], [.45, .68, 1.]), 'oro': ([.95, .64, .20], [.50, .27, .06], [1., .93, .62]), 'rojo': ([.72, .17, .13], [.32, .05, .05], [1., .55, .42]),
       'verde': ([.29, .60, .20], [.09, .27, .08], [.68, 1., .52]), 'gris': ([.21, .24, .32], [.095, .11, .16], [.6, .68, .82]), 'morado': ([.45, .22, .74], [.18, .07, .36], [.82, .62, 1.])}


def boton(nom, on=True, pul=False):
    c1, c2, br = (np.array(x) for x in BOT[nom])
    if not on:
        g = np.array([.3, .59, .11])
        c1, c2, br = (np.full(3, x @ g) * np.array([.62, .66, .78]) * .75 for x in (c1, c2, br))
    l = Lienzo(72, 48)
    w, h = 68, 42
    d = l.corte(w, h, 7, 0, 0)
    if not pul:
        l.sombra(d, .75, 3, 1.4)
    tono = ORO if nom == 'oro' and on else (BRONCE if on else HIERRO)
    v = np.clip(l.Y / (h - 6) + .5, 0, 1)
    if pul:
        v = 1 - v * .75
    c = c1 * (1 - v)[..., None] + c2 * v[..., None]
    di = d + 2.4
    n = ruido(l.X.shape[1], l.X.shape[0], 10 * K, 12)
    c = c * (.92 + .16 * n)[..., None] * (.82 if pul else 1.)
    l.mete(c, l.cob(d))
    if not pul:  # lustre superior y luz inferior
        l.suma(br, l.cob(di) * suave(-.02, -.42, l.Y / h) * .16)
        l.suma(br, l.cob(np.abs(di + .9) - .5) * np.clip(-l.Y / h * 2.2, 0, 1) * .55)
        l.suma(br, l.cob(di) * np.clip(1 + di / 6, 0, 1) ** 2 * np.clip(l.Y / h * 2, 0, 1) * .20)
    else:
        l.mete(np.zeros(3), l.cob(di) * np.clip(1 + di / 7, 0, 1) ** 2 * np.clip(.5 - l.Y / h, 0, 1) * .8)
        l.suma(br, l.cob(di) * np.exp(-(l.X ** 2 / 500 + l.Y ** 2 / 90)) * .18)
    l.metal(np.maximum(d, -di), lomo(-d, 1.2, 1.25) * 1.4, tono, 1.0 if on else .8, 3)
    l.mete(np.zeros(3), l.cob(np.abs(di) - .35) * .55)
    return l


for _n in BOT:
    for _s, _k in (('', {}), ('_p', {'pul': True})):
        PIEZAS[f'b_{_n}{_s}'] = ((lambda n=_n, k=_k: boton(n, **k)), (18, 16, 18, 16))
PIEZAS['b_off'] = (lambda: boton('gris', on=False), (18, 16, 18, 16))


@pieza(20, 16, 20, 10)
def pestana():
    l = Lienzo(64, 40)
    d = np.maximum(l.corte(62, 48, 8, 0, 5), l.Y - 19)
    fondo(l, d, [.075, .088, .135], [.040, .048, .080], .94)
    l.metal(np.maximum(np.maximum(l.corte(62, 48, 8, 0, 5), -l.corte(62, 48, 8, 0, 5) - 1.3), l.Y - 19), lomo(-l.corte(62, 48, 8, 0, 5), .65, .7) * .9, HIERRO, 1.1, 2)
    return l


@pieza(20, 16, 20, 10)
def pestana_on():
    l = Lienzo(64, 40)
    q = l.corte(62, 48, 8, 0, 5)
    d = np.maximum(q, l.Y - 19)
    fondo(l, d, [.80, .50, .15], [.33, .17, .05], 1.)
    l.suma([1, .85, .5], l.cob(d) * suave(-.05, -.5, l.Y / 40) * .22)
    l.metal(np.maximum(np.maximum(q, -q - 1.7), l.Y - 19), lomo(-q, .85, .9) * 1.1, ORO, 1.1, 2)
    return l


def redondo(c1, c2, tono, r=21, ancho=3.4, pul=False):
    l = Lienzo(r * 2 + 6, r * 2 + 6)
    d = l.circ(r)
    l.sombra(d, .75, 3, 1.)
    v = np.clip(l.Y / (r * 2) + .5, 0, 1)[..., None]
    c = np.array(c1) * (1 - v) + np.array(c2) * v
    if pul:
        c = c * .7
    l.mete(c, l.cob(d + 1))
    l.suma([1, .9, .7], l.cob(d + ancho) * np.clip(-l.Y / r - .1, 0, 1) * (.12 if not pul else 0))
    l.metal(np.maximum(d, -d - ancho), lomo(-d, ancho * .42, ancho * .45) * 1.8 + lomo(-d, ancho * .9, ancho * .13) * .6, tono, 1.05, 3)
    l.mete(np.zeros(3), l.cob(np.abs(d + ancho) - .4) * .6)
    return l


PIEZAS['volver'] = (lambda: redondo([.38, .24, .10], [.15, .08, .03], ORO), ())
PIEZAS['volver_p'] = (lambda: redondo([.38, .24, .10], [.15, .08, .03], ORO, pul=True), ())
PIEZAS['redondo'] = (lambda: redondo([.10, .12, .19], [.035, .045, .08], BRONCE), ())
PIEZAS['redondo_p'] = (lambda: redondo([.10, .12, .19], [.035, .045, .08], BRONCE, pul=True), ())


@pieza()
def volver_f():
    """Flecha dorada del botón de volver."""
    l = Lienzo(30, 30)
    p = [(-10.5, 0), (-1, -9.5), (2.2, -6.3), (-1.6, -2.4), (10.5, -2.4), (10.5, 2.4), (-1.6, 2.4), (2.2, 6.3), (-1, 9.5)]
    d = l.poli(p) - .5
    l.sombra(d, .8, 3, 1.4)
    l.metal(d, np.clip(-d, 0, 2.2) * .9, ORO, 1.15, 6, .1)
    return l


# ── ranuras de objeto ─────────────────────────────────────────────────────────

@pieza(16, 16, 16, 16)
def ranura():
    l = Lienzo(60, 60)
    d = l.rect(58, 58, 4)
    fondo(l, d, [.030, .036, .060], [.060, .070, .108], 1.)
    l.mete(np.zeros(3), l.cob(d) * np.clip(1 + d / 9, 0, 1) ** 2 * .8)
    l.metal(np.maximum(d, -d - 1.5), lomo(-d, .75, .8) * 1., HIERRO, 1., 2)
    return l


@pieza(16, 16, 16, 16)
def ranura_luz():
    """Fondo teñido por la rareza (blanco: se tiñe en el juego)."""
    l = Lienzo(60, 60)
    d = l.rect(58, 58, 4)
    v = np.clip(l.Y / 58 + .5, 0, 1)
    n = ruido(l.X.shape[1], l.X.shape[0], 16 * K, 21)
    a = (.16 + .55 * v ** 1.6 + .22 * n * v) * l.cob(d + 1.2)
    l.mete(np.ones(3), a)
    return l


@pieza(16, 16, 16, 16)
def ranura_borde():
    l = Lienzo(60, 60)
    d = l.rect(58, 58, 4)
    b = np.clip(1.25 - l.Y / 58 * .9, .5, 1.4)
    a = l.cob(np.maximum(d, -d - 2.1))
    c = np.clip(np.ones(3) * (.62 * b)[..., None] + (lomo(-d, .9, .9) * .3)[..., None], 0, 1)
    l.mete(np.ones(3), l.cob(d) * np.clip(1 + d / 6.5, 0, 1) ** 2 * .42)
    l.mete(c, a)
    return l


@pieza(20, 20, 20, 20)
def ranura_sel():
    l = Lienzo(76, 76)
    d = l.rect(58, 58, 5)
    l.mete(np.array([1., .86, .5]), np.exp(-np.maximum(d, 0) / 2.6) * .85 * (d > 0))
    l.mete(np.array([1., .95, .75]), l.cob(np.abs(d) - 1.1))
    return l


# ── barras ────────────────────────────────────────────────────────────────────

@pieza(30, 10, 30, 10)
def barra():
    """Marco de barra de vida: puntas de lanza a los lados y raíl metálico."""
    l = Lienzo(100, 28)
    w, h = 70, 15
    dint = l.rect(w, h - 5, 1.2)
    dext = l.rect(w + 5, h, 2.2)
    for s in (-1, 1):
        x = s * (w / 2 + 2)
        dext = np.minimum(dext, l.poli([(x, -h / 2 - 3.2), (x + s * 3, -h / 2 + .6), (x + s * 13, 0), (x + s * 3, h / 2 - .6), (x, h / 2 + 3.2), (x - s * 4, h / 2 - .5), (x - s * 4, -h / 2 + .5)]))
    l.sombra(dext, .7, 2.4)
    l.mete(np.array([.018, .016, .024]), l.cob(dext) * .92)
    m = np.maximum(dext, -dint)
    al = np.minimum(np.sqrt(np.clip(-dext, 0, 3) * 2.2), np.sqrt(np.clip(dint, 0, 3) * 2.2)) * 1.05
    l.metal(m, al, BRONCE, 1.12, 3)
    for s in (-1, 1):
        r = l.rombo(3.4, 4.2, s * (w / 2 + 6), 0)
        l.mete(np.array([.85, .24, .10]) * (.5 + np.clip(-r / 2.5, 0, 1) * .8)[..., None], l.cob(r))
    return l


@pieza(8, 8, 8, 8)
def barra_fina():
    l = Lienzo(32, 20)
    d = l.rect(30, 18, 3)
    l.mete(np.array([.015, .015, .025]), l.cob(d) * .85)
    l.metal(np.maximum(d, -d - 1.6), lomo(-d, .8, .85) * 1., BRONCE, .95, 3)
    return l


@pieza(3, 3, 3, 3)
def relleno():
    """Relleno de barra en blanco, con volumen: se tiñe en el juego."""
    l = Lienzo(16, 16)
    v = l.Y / 16 + .5
    k = .62 + .38 * np.exp(-((v - .26) / .16) ** 2) - .30 * suave(.45, 1., v) + .10 * suave(.86, 1., v)
    l.mete(np.ones(3) * np.clip(k, 0, 1)[..., None], np.ones(l.X.shape))
    return l


@pieza(10, 6, 10, 6)
def carril():
    l = Lienzo(36, 14)
    d = l.rect(34, 8, 4)
    l.mete(np.array([.02, .024, .04]), l.cob(d))
    l.metal(np.maximum(d, -d - 1.), -lomo(-d, .5, .6), HIERRO, 1., 3)
    return l


@pieza()
def pomo():
    l = Lienzo(30, 30)
    d = l.rombo(13.5, 13.5)
    l.sombra(d, .8, 2.5)
    l.metal(d, np.clip(-d, 0, 3.2) * 1.2, ORO, 1.1, 3)
    g = l.rombo(6, 6)
    l.mete(np.array([.12, .35, .85]) * (.6 + np.clip(-g / 4, 0, 1))[..., None], l.cob(g))
    return l


@pieza()
def casilla():
    l = Lienzo(30, 30)
    d = l.rect(24, 24, 3)
    l.mete(np.array([.02, .025, .045]), l.cob(d))
    l.metal(np.maximum(d, -d - 2.), lomo(-d, 1., 1.05) * 1.2, BRONCE, 1., 3)
    return l


@pieza()
def casilla_on():
    l = casilla()
    g = np.minimum(l.poli([(-7, -1), (-4.4, -3.4), (-1.6, .4), (6.4, -8.4), (8.6, -6.2), (-1.4, 6.4)]), 9)
    l.mete(np.array([1., .55, .12]), np.exp(-np.maximum(g, 0) / 2) * .5)
    l.metal(g, np.sqrt(np.clip(-g, 0, 2) * 2), ORO, 1.2, 3)
    return l


# ── mandos y círculos ─────────────────────────────────────────────────────────

@pieza()
def aro():
    """Anillo de bronce para retratos y botones de combate."""
    l = Lienzo(108, 108)
    d = np.abs(l.circ(47.5)) - 4.3
    l.sombra(l.circ(51.8), .8, 2.2)
    f = l.circ(47.5)
    al = lomo(f, 1.6, 2.6) * 2.1 + lomo(f, -2.9, 1.1) * .9
    l.metal(d, al, BRONCE, 1.1, 3)
    for i in range(8):
        a = i * np.pi / 4
        r = l.circ(1.5, np.cos(a) * 49.1, np.sin(a) * 49.1)
        l.metal(r, np.sqrt(np.clip(-r, 0, 2) * 2), ORO, 1.2, 3)
    l.mete(np.zeros(3), l.cob(np.abs(l.circ(43.)) - .5) * .6)
    return l


@pieza()
def aro_grande():
    """Aro ornamentado del mapa y del retrato propio, con cuatro remates."""
    l = Lienzo(208, 208)
    R = 88.
    f = l.circ(R)
    d = np.abs(f) - 5.6
    for i in range(4):
        a = i * np.pi / 2 + np.pi / 4
        c, s = np.cos(a), np.sin(a)
        u, v = l.X * c + l.Y * s, -l.X * s + l.Y * c
        p = np.maximum(np.abs(v) - 9 * np.clip(1 - (u - R + 1) / 13, 0, 1), -(u - R + 4))
        d = np.minimum(d, np.maximum(p, u - R - 12) * .8)
        d = np.minimum(d, np.maximum(np.abs(np.hypot(u - R, np.abs(v) - 12) - 4.6) - 1.2, -(u - R + 1)))
    l.sombra(d, .8, 3)
    al = np.where(np.abs(f) < 5.6, lomo(f, 2., 3.4) * 2.5 + lomo(f, -3.9, 1.5) * 1.1, np.sqrt(np.clip(-d, 0, 3) * 2.4) * 1.2)
    l.metal(d, al, BRONCE, 1.12, 3)
    for i in range(4):
        a = i * np.pi / 2 + np.pi / 4
        x, y = np.cos(a) * (R + 3), np.sin(a) * (R + 3)
        g = l.circ(3.6, x, y)
        l.metal(g - 1.2, np.sqrt(np.clip(1.2 - g, 0, 2) * 2), ORO, 1.1, 3)
        l.mete(np.array([.95, .40, .12]) * (.55 + np.clip(-g / 3, 0, 1) * .8)[..., None], l.cob(g))
    l.mete(np.zeros(3), l.cob(np.abs(l.circ(R - 6)) - .8) * .6)
    return l


@pieza()
def disco():
    l = Lienzo(100, 100)
    d = l.circ(48)
    r = np.hypot(l.X, l.Y) / 48
    c = np.array([.075, .088, .135]) * (1.25 - r * .7)[..., None]
    l.mete(c, l.cob(d) * .80)
    l.mete(np.zeros(3), l.cob(d) * np.clip(1 + d / 14, 0, 1) ** 2 * .6)
    return l


@pieza()
def mascara():
    l = Lienzo(100, 100)
    return l.mete(np.ones(3), l.cob(l.circ(48)))


@pieza()
def cristal():
    """Brillo de vidrio sobre los botones de habilidad."""
    l = Lienzo(100, 100)
    d = l.circ(46)
    luna = np.maximum(d, -np.hypot(l.X, l.Y - 26) + 58)
    l.mete(np.ones(3), l.cob(luna) * .20 * np.clip(-l.Y / 46 + .2, 0, 1))
    l.mete(np.ones(3), l.cob(d) * np.clip(1 + d / 5, 0, 1) ** 2 * np.clip(l.Y / 46, 0, 1) * .22)
    return l


@pieza()
def palanca():
    l = Lienzo(200, 200)
    d = l.circ(92)
    r = np.hypot(l.X, l.Y) / 92
    l.mete(np.array([.05, .06, .095]), l.cob(d) * (.30 + .22 * r ** 3))
    f = l.circ(92)
    l.metal(np.maximum(f, -f - 4.2), lomo(-f, 1.7, 1.8) * 1.8 + lomo(-f, 3.7, .5) * .5, HIERRO, 1.25, 3)
    l.mete(np.array([.75, .82, .95]), l.cob(np.abs(l.circ(62)) - .5) * .20)
    for i in range(4):
        a = i * np.pi / 2
        c, s = np.cos(a), np.sin(a)
        u, v = l.X * c + l.Y * s, -l.X * s + l.Y * c
        p = np.maximum(np.abs(v) - (83 - u) * .85, 74 - u)
        l.mete(np.array([.86, .90, 1.]), l.cob(p) * .55)
    l.a *= .92
    return l


@pieza()
def palanca_pomo():
    l = Lienzo(92, 92)
    d = l.circ(40)
    l.sombra(d, .7, 5, 2)
    r = np.hypot(l.X + 9, l.Y + 12) / 52
    l.mete(np.array([.42, .47, .56]) * np.clip(1.12 - r * .95, .10, 1)[..., None], l.cob(d))
    l.metal(np.maximum(d, -d - 5), lomo(-d, 2.2, 2.4) * 2.2, ACERO, .95, 3)
    l.mete(np.zeros(3), l.cob(np.abs(l.circ(35)) - .5) * .5)
    l.a *= .94
    return l


@pieza()
def apunta():
    """Círculo de puntería al arrastrar una habilidad."""
    l = Lienzo(120, 120)
    f = l.circ(54)
    l.mete(np.ones(3), l.cob(np.abs(f) - 1.1) * .85)
    l.mete(np.ones(3), np.clip(1 + f / 18, 0, 1) ** 2 * l.cob(f) * .22)
    return l


# ── adornos ───────────────────────────────────────────────────────────────────

@pieza(60, 0, 60, 0)
def divisor():
    l = Lienzo(200, 16)
    k = np.clip(1 - np.abs(l.X) / 98, 0, 1)
    l.mete(np.array([.86, .60, .28]), l.cob(np.abs(l.Y) - .6) * k ** .8 * .9)
    l.mete(np.zeros(3), l.cob(np.abs(l.Y - 1.4) - .5) * k * .5)
    return l


@pieza()
def nudo():
    l = Lienzo(48, 20)
    d = np.minimum(l.rombo(7, 7), np.minimum(l.rombo(9, 2.6, -13), l.rombo(9, 2.6, 13)))
    l.sombra(d, .6, 1.6)
    l.metal(d, np.clip(-d, 0, 2.4) * 1.2, ORO, 1.1, 3)
    g = l.rombo(3.1, 3.1)
    l.mete(np.array([.9, .3, .1]) * (.6 + np.clip(-g / 2, 0, 1) * .7)[..., None], l.cob(g))
    return l


@pieza()
def brillo():
    l = Lienzo(128, 128)
    r = np.hypot(l.X, l.Y) / 63
    return l.mete(np.ones(3), np.clip(1 - r, 0, 1) ** 2.1)


@pieza()
def rayos():
    l = Lienzo(256, 256)
    a, r = np.arctan2(l.Y, l.X), np.hypot(l.X, l.Y) / 126
    k = np.zeros(a.shape)
    g = np.random.default_rng(5)
    for i in range(26):
        c, w, f = i / 26 * 2 * np.pi + g.uniform(-.06, .06), g.uniform(.035, .085), g.uniform(.45, 1)
        q = np.abs((a - c + np.pi) % (2 * np.pi) - np.pi)
        k = np.maximum(k, np.clip(1 - q / w, 0, 1) * f)
    return l.mete(np.ones(3), k * np.clip(1 - r, 0, 1) ** 1.15 * suave(0, .12, r) * .9)


@pieza()
def estandarte():
    """Paño del gremio en blanco con pliegues; el color lo pone el gremio."""
    l = Lienzo(120, 168)
    w = 84
    P = [(-w / 2, -70), (w / 2, -70), (w / 2, 52), (w / 4, 40), (0, 72), (-w / 4, 40), (-w / 2, 52)]
    d = l.poli(P)
    l.sombra(d, .6, 4, 2)
    pl = .80 + .10 * np.sin(l.X * .26 + np.sin(l.Y * .04) * 1.2) + .07 * np.sin(l.X * .11 + 1 + l.Y * .02)
    n = ruido(l.X.shape[1], l.X.shape[0], 3 * K, 31, 3)
    pl = pl * (.93 + .12 * n) * (1.04 - .16 * (l.Y / 168 + .5))
    l.mete(np.ones(3) * np.clip(pl, 0, 1)[..., None], l.cob(d))
    return l


@pieza()
def estandarte_oro():
    """Galones, flecos y asta del estandarte."""
    l = Lienzo(120, 168)
    w = 84
    P = [(-w / 2, -70), (w / 2, -70), (w / 2, 52), (w / 4, 40), (0, 72), (-w / 4, 40), (-w / 2, 52)]
    d = l.poli(P)
    l.metal(np.maximum(d, -d - 3.6), lomo(-d, 1.8, 1.9) * 1.2, ORO, 1., 3, .6)
    l.metal(np.abs(d + 6.4) - .5, lomo(-d, 6.4, .6) * .6, ORO, .9, 3)
    a = np.maximum(np.abs(l.Y + 74) - 3.4, np.abs(l.X) - 50)
    l.sombra(a, .7, 2)
    l.metal(a, np.sqrt(np.clip(3.4 ** 2 - (l.Y + 74) ** 2, 0, 99)), BRONCE, 1.05, 3)
    for s in (-1, 1):
        r = l.rombo(8, 8, s * 51, -74)
        l.metal(r, np.clip(-r, 0, 3) * 1.2, ORO, 1.1, 3)
    return l


@pieza()
def marca_mision():
    """Rombo flotante de objetivo."""
    l = Lienzo(40, 48)
    d = l.poli([(0, -19), (12, -4), (0, 19), (-12, -4)])
    l.sombra(d, .7, 2.5)
    l.metal(d, np.clip(-d, 0, 3) * 1.3, ORO, 1.1, 3)
    g = l.poli([(0, -11), (6.4, -3.2), (0, 10), (-6.4, -3.2)])
    l.mete(np.array([1., .55, .15]) * (.6 + np.clip(-g / 3, 0, 1) * .7)[..., None], l.cob(g))
    return l


@pieza()
def punta():
    """Flecha del minimapa y de las direcciones."""
    l = Lienzo(32, 32)
    d = l.poli([(0, -12), (9, 10), (0, 5), (-9, 10)])
    l.mete(np.zeros(3), l.cob(d - 1.6) * .8)
    return l.mete(np.ones(3), l.cob(d))


@pieza()
def punto():
    l = Lienzo(16, 16)
    d = l.circ(5.4)
    l.mete(np.zeros(3), l.cob(d - 1.2) * .8)
    return l.mete(np.ones(3) * np.clip(1.05 - (l.Y + 5) / 26, 0, 1)[..., None], l.cob(d))


@pieza()
def estrella():
    l = Lienzo(28, 28)
    P = [(np.sin(i * np.pi / 5) * (12 if i % 2 == 0 else 5.2), -np.cos(i * np.pi / 5) * (12 if i % 2 == 0 else 5.2) + 1) for i in range(10)]
    d = l.poli(P)
    l.mete(np.zeros(3), l.cob(d - 1.) * .75)
    k = np.clip(-d / 4, 0, 1)
    return l.mete(np.ones(3) * np.clip(.70 + .3 * k - .012 * l.Y, 0, 1)[..., None], l.cob(d))


@pieza(10, 10, 10, 10)
def aviso_n():
    """Globo de contador de avisos."""
    l = Lienzo(28, 28)
    d = l.rect(24, 24, 12)
    l.sombra(d, .7, 2)
    v = np.clip(l.Y / 24 + .5, 0, 1)[..., None]
    l.mete(np.array([1., .30, .22]) * (1 - v) + np.array([.62, .05, .06]) * v, l.cob(d))
    return l.mete(np.array([1., .8, .6]), l.cob(np.abs(d + .7) - .5) * .6)


@pieza(24, 24, 24, 24)
def marco_retrato():
    """Marco de carta de clase / retrato grande."""
    l = Lienzo(84, 84)
    d = l.corte(78, 78, 8)
    l.sombra(d, .7, 2.5)
    al = lomo(-d, 1.5, 1.6) * 1.7 + lomo(-d, 4.6, .6) * .7
    l.metal(np.maximum(d, -d - 3.1), al, BRONCE, 1.08, 3)
    l.metal(np.abs(d + 4.6) - .5, lomo(-d, 4.6, .6) * .7, BRONCE, .9, 3)
    l.mete(np.zeros(3), l.cob(d + 5) * np.clip(1 + (d + 5) / 7, 0, 1) ** 2 * .7)
    return l


@pieza(24, 24, 24, 24)
def marco_luz():
    """Resplandor interior y exterior para teñir marcos seleccionados."""
    l = Lienzo(84, 84)
    d = l.corte(76, 76, 8)
    return l.mete(np.ones(3), np.exp(-np.abs(d) / 2.4) * .9 + np.clip(1 + d / 16, 0, 1) ** 2 * l.cob(d) * .30)


def empaqueta(ims, ancho=2048):
    ims = sorted(ims, key=lambda t: (-t[1].shape[0], -t[1].shape[1]))
    x = y = fila = 0
    pos = {}
    for k, a in ims:
        h, w = a.shape[:2]
        if x + w + 2 > ancho:
            x, y, fila = 0, y + fila + 2, 0
        pos[k] = (x + 1, y + 1, w, h)
        x += w + 2
        fila = max(fila, h)
    alto = (y + fila + 2 + 3) // 4 * 4
    o = np.zeros((alto, ancho, 4), 'uint8')
    for k, a in ims:
        x, y, w, h = pos[k]
        o[y:y + h, x:x + w] = a
        # un píxel de margen repetido para que el filtrado no sangre
        o[y - 1, x:x + w], o[y + h, x:x + w] = a[0], a[-1]
        o[y:y + h, x - 1], o[y:y + h, x + w] = a[:, 0], a[:, -1]
    return o, pos


def _hace(n):
    return n, PIEZAS[n][0]().fin()


def main():
    from multiprocessing import Pool
    with Pool(3) as p:
        ims = p.map(_hace, list(PIEZAS), chunksize=1)
    o, pos = empaqueta(ims)
    sal = AQUI + '/salida/ui'
    os.makedirs(sal, exist_ok=True)
    Image.fromarray(o).save(sal + '/ui.png')
    j = {k: [*pos[k], *(v * E for v in PIEZAS[k][1])] for k in pos}
    json.dump(j, open(sal + '/ui.json', 'w'), separators=(',', ':'))
    print(len(ims), 'piezas', o.shape)
    if len(sys.argv) > 1:
        b = Image.new('RGBA', (o.shape[1], o.shape[0]), (70, 78, 92, 255))
        b.alpha_composite(Image.fromarray(o))
        b.convert('RGB').save(sys.argv[1])


if __name__ == '__main__':
    main()
