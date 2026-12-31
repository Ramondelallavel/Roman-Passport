#!/usr/bin/env python3
"""Texturas repetibles de suelos y paredes, con la luz pintada (la cámara y el sol tienen dirección fija).

  suelos.py [nombres…]      escribe salida/suelo/<nombre>.png  (RGB = color, A = altura para mezclar capas)
"""
import os, sys
import numpy as np
from numba import njit
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
SAL = os.path.join(os.environ.get('FORJA_SALIDA', os.path.join(AQUI, 'salida')), 'suelo')
N = 512
_v, _u = np.meshgrid((np.arange(N) + .5) / N, (np.arange(N) + .5) / N, indexing='ij')
U, V = _u, _v


def rgb(c):
    if not isinstance(c, str):
        return np.asarray(c, float)
    c = c.lstrip('#')
    return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _h(i, j, s):
    i, j = np.asarray(i, np.uint32), np.asarray(j, np.uint32)
    h = (i * np.uint32(374761393)) ^ (j * np.uint32(668265263)) ^ np.uint32((s * 2246822519) & 0xffffffff)
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
    h = (h ^ (h >> np.uint32(16))) * np.uint32(2654435761)
    return ((h ^ (h >> np.uint32(15))) & np.uint32(0xffffff)).astype(float) / 0x1000000


def ruido(u, v, P, s=0, Q=None):
    """Ruido de gradiente periódico, en 0–1."""
    Q = Q or P
    x, y = u * P, v * Q
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - i, y - j
    w = lambda t: t * t * t * (t * (t * 6 - 15) + 10)

    def g(a, b):
        f = _h((i + a) % P, (j + b) % Q, s) * 2 * np.pi
        return np.cos(f) * (fx - a) + np.sin(f) * (fy - b)
    a = g(0, 0) + (g(1, 0) - g(0, 0)) * w(fx)
    b = g(0, 1) + (g(1, 1) - g(0, 1)) * w(fx)
    return np.clip(.5 + (a + (b - a) * w(fy)) * .75, 0, 1)


def fbm(u, v, P, o=4, s=0, Q=None, g=.5):
    t, a, r = 0, 0, 1.
    for k in range(o):
        t = t + r * ruido(u, v, P * 2 ** k, s + k * 17, (Q or P) * 2 ** k)
        a += r
        r *= g
    return t / a


def celdas(u, v, P, s=0, Q=None, j=.9):
    """Voronoi periódico: (distancia al centro, distancia al borde, número al azar de la celda)."""
    Q = Q or P
    x, y = u * P, v * Q
    i, k = np.floor(x).astype(int), np.floor(y).astype(int)
    f1, f2, n = np.full(u.shape, 9.), np.full(u.shape, 9.), np.zeros(u.shape)
    px, py = np.zeros(u.shape), np.zeros(u.shape)
    C = []
    for a in range(-2, 3):
        for b in range(-2, 3):
            ci, ck = (i + a) % P, (k + b) % Q
            cx, cy = i + a + .5 + j * (_h(ci, ck, s) - .5), k + b + .5 + j * (_h(ci, ck, s + 1) - .5)
            d = np.hypot(x - cx, y - cy)
            C.append((cx, cy, d))
            m = d < f1
            n = np.where(m, _h(ci, ck, s + 2), n)
            px, py = np.where(m, cx, px), np.where(m, cy, py)
            f1 = np.minimum(f1, d)
    e = np.full(u.shape, 9.)
    for cx, cy, d in C:  # distancia exacta a la frontera
        dx, dy = cx - px, cy - py
        l = np.hypot(dx, dy)
        q = ((px + cx) / 2 - x) * dx / np.maximum(l, 1e-6) + ((py + cy) / 2 - y) * dy / np.maximum(l, 1e-6)
        e = np.where(l > 1e-3, np.minimum(e, q), e)
    return f1, e, n


def losas(u, v, nx, ny, desf=.5, var=0., s=0):
    """Sillares por hiladas: (distancia al borde en unidades de hilada, número)."""
    y = v * ny
    k = np.floor(y).astype(int)
    fy = y - k
    x = u * nx + (k % 2) * desf + (var * (_h(k % ny, 0 * k, s) - .5) if var else 0)
    i = np.floor(x).astype(int)
    fx = x - i
    n = _h(i % nx, k % ny, s + 5)
    r = ny / nx
    return np.minimum(np.minimum(fx, 1 - fx) * r, np.minimum(fy, 1 - fy)), n, fx, fy


def mez(a, b, t):
    t = np.asarray(t)
    return a + (b - a) * (t[..., None] if np.ndim(a) == 3 or np.ndim(b) == 3 or np.ndim(t) == 2 else t)


def rampa(t, *cs):
    cs = [rgb(c) for c in cs]
    t = np.clip(t, 0, 1) * (len(cs) - 1)
    i = np.clip(np.floor(t).astype(int), 0, len(cs) - 2)
    C = np.array(cs)
    return C[i] + (C[i + 1] - C[i]) * (t - i)[..., None]


def difumina(h, r):
    for _ in range(2):
        for e in (0, 1):
            h = sum(np.roll(h, k, e) for k in range(-r, r + 1)) / (2 * r + 1)
    return h


@njit(cache=True)
def _pinta(col, alt, D, C):
    """Estampa motas orientadas con profundidad: hoja 0, brizna 1, guijarro 2, rama 3."""
    n = col.shape[0]
    for q in range(len(D)):
        t, cx, cy, an, la, w, z, cur = D[q]
        co, si = np.cos(an), np.sin(an)
        R = int(max(la, w) * 1.15 + 2)
        for dj in range(-R, R + 1):
            for di in range(-R, R + 1):
                x, y = di * co + dj * si, -di * si + dj * co
                a = x / la
                if abs(a) >= 1:
                    continue
                y -= cur * la * (a * a - .4)
                if t == 0:
                    ww = w * (1 - abs(a) ** 1.8) * (1.0 - .25 * a)
                elif t == 1:
                    ww = w * (1 - (a * .5 + .5) ** 1.5)
                elif t == 2:
                    ww = w * np.sqrt(1 - a * a)
                else:
                    ww = w * (1 - .4 * (a * .5 + .5))
                if ww <= 0 or abs(y) > ww + .5:
                    continue
                b = y / max(ww, .3)
                if t == 0:
                    h = z + .10 * (1 - b * b) - .12 * np.exp(-(y / .9) ** 2)
                    k = .84 + .30 * (b * .5 + .5) - .26 * np.exp(-(y / .8) ** 2)
                elif t == 2:
                    h = z + .55 * np.sqrt(max(0., 1 - a * a - b * b * (1 - a * a)))
                    k = .92 + .16 * (1 - a * a)
                else:
                    h = z + .14 * (1 - b * b)
                    k = .80 + .34 * (a * .5 + .5) if t == 1 else .85 + .3 * (1 - b * b)
                i, j = int(cx + di) % n, int(cy + dj) % n
                if h > alt[j, i]:
                    c = min(1., max(0., ww + .5 - abs(y)))
                    alt[j, i] = alt[j, i] * (1 - c) + h * c
                    for e in range(3):
                        col[j, i, e] = col[j, i, e] * (1 - c) + C[q, e] * k * c


def estampa(col, alt, tipo, n, largo, ancho, cs, z=(.0, .5), s=0, ang=None, curva=.15, donde=None, tono=.18):
    al = np.random.default_rng(s)
    k = {'hoja': 0, 'brizna': 1, 'piedra': 2, 'rama': 3}[tipo]
    D = np.zeros((n, 8))
    D[:, 0], D[:, 1], D[:, 2] = k, al.random(n) * N, al.random(n) * N
    D[:, 3] = al.random(n) * 2 * np.pi if ang is None else ang + al.normal(0, .5, n)
    D[:, 4], D[:, 5] = al.uniform(*largo, n), al.uniform(*ancho, n)
    D[:, 6], D[:, 7] = al.uniform(*z, n), al.normal(0, curva, n)
    if donde is not None:
        D = D[donde[D[:, 2].astype(int) % N, D[:, 1].astype(int) % N] > al.random(n)]
    D = D[np.argsort(D[:, 6])]
    C = np.array([rgb(c) for c in cs])[al.integers(len(cs), size=len(D))] * (1 + al.uniform(-tono, tono, (len(D), 1)))
    _pinta(col, alt, D, C)


def ilumina(c, h, k=1., ao=1., luz=(-.62, -.28), calida=.06, r=7):
    """Luz fija pintada y sombra de contacto."""
    h = h * k
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * N / 64, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * N / 64
    n = 1 / np.sqrt(1 + dx * dx + dy * dy)
    l = (-dx * luz[0] - dy * luz[1] + .74) * n / .74
    l = np.clip(l, .35, 1.6)
    o = np.clip(1 - ao * 1.6 * np.clip(difumina(h, r) - h, 0, 1), .35, 1)
    f = (.30 + .70 * l) * o
    t = np.clip(f - 1, -1, 1)[..., None]
    return np.clip(c * f[..., None] * (1 + t * np.array([calida, 0, -calida])), 0, 1)


def guarda(n, c, h):
    os.makedirs(SAL, exist_ok=True)
    a = np.clip((h - np.percentile(h, 1)) / max(1e-6, np.percentile(h, 99) - np.percentile(h, 1)), 0, 1)
    Image.fromarray((np.dstack([np.clip(c, 0, 1), a]) * 255 + .5).astype(np.uint8)).save(f'{SAL}/{n}.png', optimize=True)


# ───────────────────────── suelos ─────────────────────────
def tierra(a, b, c, s=1, piedras=60, cs=('#6a645a',), P=6):
    f = fbm(U, V, P, 5, s)
    g = fbm(U, V, P * 5, 3, s + 9)
    col = rampa(suave(.28, .72, f) * .75 + .25 * g, a, b, c)
    h = f * .55 + g * .14
    if piedras:
        estampa(col, h, 'piedra', piedras, (4, 13), (3, 10), cs, (.10, .38), s + 3)
        estampa(col, h, 'piedra', piedras * 6, (1.5, 4), (1.2, 3.5), cs, (.20, .45), s + 4)
    return col, h


def hojarasca(cs, base, s=1, n=2600, briznas=0, cb=('#5f7a3a',)):
    col, h = tierra(*base, s, 14)
    m = fbm(U, V, 3, 3, s + 40)
    if briznas:
        estampa(col, h, 'brizna', briznas, (8, 17), (1.3, 2.3), cb, (.25, .70), s + 7, donde=suave(.42, .60, m))
    estampa(col, h, 'hoja', n, (5, 11), (2.6, 5.2), cs, (.22, .80), s + 6, donde=1.15 - .8 * suave(.40, .62, m))
    estampa(col, h, 'rama', 12, (14, 34), (1.3, 2.2), ('#4a3a2a', '#5e4a36'), (.75, .9), s + 8, curva=.1)
    return col, h


def hierba(cs, base, s=1, n=5200, l=(8, 19), flores=(), nf=0, claro=.35):
    col, h = tierra(*base, s, 24)
    m = suave(claro - .1, claro + .12, fbm(U, V, 3, 3, s + 40))
    estampa(col, h, 'brizna', n, l, (1.2, 2.4), cs, (.25, .95), s + 7, donde=m)
    if nf:
        estampa(col, h, 'piedra', nf, (1.6, 2.8), (1.6, 2.8), flores, (.95, 1.0), s + 12, donde=m)
    return col, h


def adoquin(P, cs, junta, s=1, gr=.10, dom=.35, musgo=None, wob=.018, rugoso=.25, Q=None):
    w = (fbm(U, V, 7, 3, s + 21) - .5) * wob * 2, (fbm(U, V, 7, 3, s + 22) - .5) * wob * 2
    f1, e, n = celdas(U + w[0], V + w[1], P, s, Q)
    t = suave(gr * .35, gr * 1.6, e)
    d = suave(0, dom, e)
    g = fbm(U, V, 16, 4, s + 3)
    h = t * (.45 + .30 * d + .16 * n) + g * rugoso * .5
    col = rampa(np.clip(n * .8 + (g - .5) * .9 + .1, 0, 1), *cs)
    jc = rampa(fbm(U, V, 24, 2, s + 5), *junta)
    col = mez(jc, col, t)
    if musgo:
        m = suave(.50, .66, fbm(U, V, 5, 4, s + 31)) * (1 - .75 * d * t)
        col = mez(col, rampa(fbm(U, V, 40, 2, s + 32), *musgo), m)
        h = h + m * .10
    return col, h


def lajas(cs, grava, s=1, P=3, niveles=6, oxido=None, liquen=None, veta=None, cg=('#7c766c', '#948c80', '#68625a')):
    """Roca viva: repisas de pizarra gastada, grava en los huecos, óxido, liquen y vetas."""
    w = (fbm(U, V, 4, 4, s + 21) - .5) * .16, (fbm(U, V, 4, 4, s + 22) - .5) * .16
    x, y = U + w[0], V + w[1]
    f = np.clip((fbm(x, y, P, 4, s, g=.46) - .24) / .52, 0, .999)
    g, d = fbm(U, V, 14, 4, s + 3), fbm(U, V, 48, 2, s + 4)
    _, e, n = celdas(x + (g - .5) * .03, y, P * 2, s + 7)
    _, e2, n2 = celdas(U + w[1] * .6, V + w[0] * .6, P * 6, s + 9)
    t = f * niveles + (n - .5) * .9 + (n2 - .5) * .22   # cada bloque queda algo más alto o más bajo
    k = np.floor(t)
    q = t - k
    h = (k + suave(.0, .22, q) + .30 * q) / (niveles + 1) * .95 + g * .10 + d * .025
    r = suave(.30, .72, fbm(U, V, 5, 3, s + 60))      # las juntas solo se abren a trechos
    ju, ju2 = (1 - suave(.004, .050, e)) * r, (1 - suave(.0, .055, e2)) * (1 - r) * .55
    h = h - ju * .16 - ju2 * .05
    tono = _h(k.astype(int) + 40, np.floor(n * 61).astype(int), s + 5)
    col = rampa(np.clip(.16 + .34 * tono + .24 * f + (g - .5) * .85 + (d - .5) * .25, 0, 1), *cs)
    col = col * (1 - .42 * ju - .22 * ju2 - .10 * (1 - suave(.0, .3, q)))[..., None]
    if oxido:
        m = suave(.50, .70, fbm(U + (g - .5) * .06, V * 1, 4, 4, s + 41)) * (.35 + .65 * suave(.35, .7, d))
        col = mez(col, rampa(g, *oxido), m * .62)
    if liquen:
        m = suave(.56, .68, fbm(U, V, 7, 4, s + 31)) * suave(.40, .55, d) * (1 - ju)
        col, h = mez(col, rampa(fbm(U, V, 40, 2, s + 32), *liquen), m * .85), h + m * .02
    hu = 1 - suave(1.0, 1.9, t)                          # huecos: grava
    if hu.max() > 0:
        gc, gh = tierra(*grava, s + 50, 40, cg, 9)
        col, h = mez(col, gc, hu), h * (1 - hu) + hu * (gh * .25 + .10)
    estampa(col, h, 'piedra', 240, (1.5, 5), (1.2, 4), cg, (-.42, -.16), s + 13, donde=suave(.45, .75, fbm(U, V, 5, 3, s + 14)))
    if veta:
        _, e3, _ = celdas(x + w[1], y + w[0], P + 1, s + 77)
        v = np.exp(-(e3 / .013) ** 2) * suave(.52, .66, fbm(U, V, 3, 3, s + 78))
        col, h = mez(col, rampa(g, *veta), np.clip(v, 0, 1)), h + v * .03
    return col, h


def losado(nx, ny, cs, junta, s=1, gr=.035, bisel=.09, desf=.5, var=0., musgo=None, roto=.35, orn=None, wob=.006, rugoso=.22):
    w = (fbm(U, V, 9, 3, s + 21) - .5) * wob * 2, (fbm(U, V, 9, 3, s + 22) - .5) * wob * 2
    e, n, fx, fy = losas(U + w[0], V + w[1], nx, ny, desf, var, s)
    g = fbm(U, V, 14, 4, s + 3)
    e = e - roto * .12 * suave(.60, .80, fbm(U, V, 11, 3, s + 8))
    t, d = suave(gr * .5, gr * 1.5, e), suave(gr, gr + bisel, e)
    h = t * (.40 + .20 * d + .14 * n) + g * rugoso * .5
    col = rampa(np.clip(n * .75 + (g - .5) * .9 + .12, 0, 1), *cs)
    f1, c, _ = celdas(U + (g - .5) * .05, V, 4, s + 50)
    gt = (1 - suave(.004, .022, c)) * (_h(np.floor(n * 997).astype(int), 0 * U.astype(int), 7) < roto) * t
    h, col = h - gt * .22, col * (1 - .45 * gt[..., None])
    if orn is not None:
        o, oc, prof = orn(fx, fy, n)
        o = o * t
        col, h = mez(col, rgb(oc) * (.85 + .3 * g)[..., None], o), h + o * prof
    col = mez(rampa(fbm(U, V, 24, 2, s + 5), *junta), col, t)
    if musgo:
        m = suave(.52, .68, fbm(U, V, 5, 4, s + 31)) * (1 - .7 * d)
        col, h = mez(col, rampa(fbm(U, V, 40, 2, s + 32), *musgo), m), h + m * .08
    return col, h


def arena(a, b, c, s=1, ond=9, piedras=20, cs=('#8a7050',)):
    w = fbm(U, V, 3, 3, s) * 1.6 + fbm(U, V, 9, 2, s + 2) * .22
    r = .5 + .5 * np.sin((V * ond + U * 2 + w * 1.4) * 2 * np.pi)
    r = r ** 1.4
    f, g = fbm(U, V, 3, 4, s + 5), fbm(U, V, 60, 2, s + 6)
    k = suave(.35, .60, fbm(U, V, 2, 3, s + 14))
    h = r * .20 * (.35 + .65 * k) + f * .35 + g * .05
    col = rampa(r * .30 * k + f * .55 + g * .20, a, b, c)
    if piedras:
        estampa(col, h, 'piedra', piedras, (2, 7), (2, 5.5), cs, (.18, .34), s + 3)
    return col, h


def costra(a, b, c, grieta, s=1, P=5, brasa=None, ancho=.05):
    """Suelo cuarteado; con «brasa», las grietas brillan."""
    w = (fbm(U, V, 6, 3, s + 21) - .5) * .09, (fbm(U, V, 6, 3, s + 22) - .5) * .09
    _, e, n = celdas(U + w[0], V + w[1], P, s)
    _, e2, _ = celdas(U + w[0] * .5, V + w[1] * .5, P * 3, s + 7)
    g = fbm(U, V, 12, 4, s + 3)
    q = suave(ancho * .3, ancho * 1.5, e)
    q2 = suave(.01, .10, e2)
    h = q * (.42 + .12 * n) + q2 * .08 + g * .26
    col = rampa(np.clip(g * .9 + n * .35 - .1, 0, 1), a, b, c) * (.86 + .14 * q2)[..., None]
    col = mez(rgb(grieta) * np.ones((N, N, 3)), col, q)
    if brasa:
        v = suave(.42, .62, fbm(U, V, 3, 3, s + 60))
        f = (1 - suave(0, ancho * 1.4, e)) * v
        col = mez(col, rampa(1 - e / ancho, *brasa), np.clip(f, 0, 1))
        h = np.where(f > .4, h * .6 + .10, h)
    return col, h


def nieve(a, b, c, s=1, pisadas=0, piedras=0, cs=('#6a7886',), viento=0.):
    f, g = fbm(U, V, 3, 4, s, g=.42), fbm(U, V, 50, 2, s + 4)
    h = f * .62 + g * .035
    k = suave(.25, .75, f) * .85 + g * .15
    if viento:  # ondas que el viento talla en la nieve
        w = fbm(U, V, 3, 3, s + 11) * 1.5 + fbm(U, V, 8, 2, s + 12) * .25
        r = (.5 + .5 * np.sin((V * 7 + U * 3 + w * 1.5) * 2 * np.pi)) ** 1.6 * suave(.38, .62, fbm(U, V, 2, 3, s + 15))
        h, k = h + r * .13 * viento * 2, k * .85 + r * .20
    col = rampa(k, a, b, c)
    if piedras:
        estampa(col, h, 'piedra', piedras, (6, 15), (5, 12), cs, (-.22, .02), s + 3)
    if pisadas:
        al = np.random.default_rng(s)
        for _ in range(pisadas):
            x, y, r = al.random(), al.random(), al.uniform(.012, .022)
            dx, dy = (U - x + .5) % 1 - .5, (V - y + .5) % 1 - .5
            m = np.exp(-(dx ** 2 / r ** 2 + dy ** 2 / (r * 1.7) ** 2))
            h, col = h - m * .13, col * (1 - .10 * m[..., None])
    return col, h


def hielo(a, b, c, s=1):
    f = fbm(U, V, 3, 4, s)
    w = (fbm(U, V, 5, 3, s + 21) - .5) * .10, (fbm(U, V, 5, 3, s + 22) - .5) * .10
    _, e, n = celdas(U + w[0], V + w[1], 4, s)
    _, e2, _ = celdas(U + w[0], V + w[1], 9, s + 3)
    g = np.maximum(np.exp(-(e / .020) ** 2), .55 * np.exp(-(e2 / .018) ** 2) * suave(.45, .6, fbm(U, V, 4, 2, s + 9)))
    col = rampa(f * .7 + n * .3, a, b, c)
    col = mez(col, np.ones(3) * [.93, .98, 1.], np.clip(g * .75 + .5 * suave(.60, .74, fbm(U, V, 5, 4, s + 33)), 0, 1))
    return col, f * .10 + g * .05 + .16 * suave(.60, .74, fbm(U, V, 5, 4, s + 33))


def barro(a, b, c, agua, s=1, charco=.40):
    f, g = fbm(U, V, 4, 5, s), fbm(U, V, 20, 3, s + 3)
    h = f * .8 + g * .12
    col = rampa(suave(.25, .75, f) * .8 + g * .2, a, b, c)
    estampa(col, h, 'piedra', 40, (3, 10), (3, 8), ('#5a5646', '#6e6a56'), (.30, .55), s + 5)
    estampa(col, h, 'rama', 14, (8, 26), (1, 2), ('#4a3e2a',), (.55, .7), s + 6)
    m = 1 - suave(charco - .035, charco + .035, f)
    col = mez(col, rampa(fbm(U, V, 5, 3, s + 8), *agua), m)
    b_ = np.exp(-((f - charco - .03) / .018) ** 2)
    col = mez(col, rgb(c) * 1.15, b_ * .35)
    return col, np.where(m > .5, charco * .8 + .03, h)


def tablones(n, cs, s=1, junta='#1c120c', largo=2, desg=.4):
    x = V * n
    k = np.floor(x).astype(int)
    f = x - k
    y = U * largo + _h(k % n, 0 * k, s) * largo
    j = np.floor(y).astype(int)
    fy = y - j
    q = _h(k % n, j % largo, s + 3)
    ve = fbm((U + q * 3.7) % 1, V, 2, 5, s + 5, Q=n * 5)
    an = .5 + .5 * np.sin((ve * 9 + f * 1.5) * 2 * np.pi)
    e = np.minimum(np.minimum(f, 1 - f), np.minimum(fy, 1 - fy) * n / largo * .9)
    t = suave(.02, .09, e)
    h = t * (.40 + .12 * q) + an * .06 + ve * .10
    col = rampa(np.clip(q * .5 + an * .28 + (ve - .5) * 1.1 + .12, 0, 1), *cs)
    for a in (.06, .94):
        c = np.exp(-(((fy - a) * n / largo * 1.0) ** 2 + (f - .5) ** 2) / .0016)
        col, h = mez(col, rgb('#2a2624'), c * .9), h + c * .06
    return mez(rgb(junta) * np.ones((N, N, 3)), col, t), h


def placas(n, cs, s=1, orin='#8a4a26'):
    e, q, fx, fy = losas(U, V, n, n, 0, 0, s)
    g = fbm(U, V, 10, 4, s + 3)
    t = suave(.012, .035, e)
    r = sum(np.exp(-(((fx - a) ** 2 + (fy - b) ** 2) / .0009)) for a in (.1, .9) for b in (.1, .9))
    ro = suave(.50, .70, fbm(U, V, 5, 4, s + 7))
    x = np.abs((fx * 6 + fy * 6) % 1 - .5) + 0
    y = np.abs((fx * 6 - fy * 6) % 1 - .5)
    di = suave(.38, .46, np.maximum(x, y)) * suave(.13, .18, e)
    h = t * .30 + r * .22 + di * .07 + g * .05
    col = rampa(np.clip(q * .35 + g * .8 - .1 + di * .12 + r * .2, 0, 1), *cs)
    col = mez(col, rgb(orin) * (.7 + .6 * g)[..., None], ro * .55)
    return mez(rgb('#0e0b0a') * np.ones((N, N, 3)), col, t), h


# ───────────────────────── paredes (V hacia abajo) ─────────────────────────
def estratos(cs, s=1, P=3, Q=9, grieta=.6, bruto=1.):
    """Roca viva en capas quebradas."""
    w = (fbm(U, V, 4, 4, s + 21) - .5) * .16, (fbm(U, V, 4, 4, s + 22) - .5) * .11
    _, e, n = celdas(U + w[0], V + w[1], P, s, Q, .95)
    _, e2, n2 = celdas(U + w[0] * .6, V + w[1] * .6, P * 2, s + 9, Q * 2, .95)
    g = fbm(U, V, 9, 5, s + 3)
    h = suave(0, .28, e) * .50 * bruto + n * .55 * bruto + suave(0, .20, e2) * .14 + n2 * .10 + g * .30
    col = rampa(np.clip(n * .35 + n2 * .18 + g * .75 - .14, 0, 1), *cs)
    return col * (1 - grieta * .55 * (1 - suave(0, .12, e)))[..., None], h


def raices(cs, tierra_, s=1, n=70):
    col, h = tierra(*tierra_, s, 26, ('#5a564e', '#6e6a60'))
    estampa(col, h, 'rama', n, (30, 95), (2.2, 6.0), cs, (.35, .95), s + 5, ang=np.pi / 2, curva=.16)
    estampa(col, h, 'rama', n * 2, (14, 40), (1., 2.4), cs, (.35, .85), s + 6, ang=np.pi / 2, curva=.25)
    return col, h


def cenefa(c, prof=.12):
    def f(fx, fy, n):
        a = np.maximum(np.abs(fx - .5), np.abs(fy - .5))
        r = np.hypot(fx - .5, fy - .5)
        o = np.maximum(np.exp(-((a - .36) / .018) ** 2), np.where(n > .72, np.maximum(np.exp(-((r - .20) / .020) ** 2), np.exp(-((r - .10) / .018) ** 2)), 0))
        return np.clip(o * 1.3, 0, 1), c, prof
    return f


def runas_(c, prof=.0, corte=.60):
    def f(fx, fy, n):
        r, a = np.hypot(fx - .5, fy - .5), np.arctan2(fy - .5, fx - .5)
        o = np.maximum(np.exp(-((r - .33) / .014) ** 2), np.exp(-((r - .22) / .012) ** 2) * (np.sin(a * 8) > -.3))
        o = np.maximum(o, np.exp(-((np.abs(np.sin(a * 4)) * r) / .016) ** 2) * (r > .22) * (r < .33))
        return np.clip(o * 1.3, 0, 1) * (n > corte), c, prof
    return f


F = {
    # bosque
    'bosque_a': lambda: (*hojarasca(('#6a4a24', '#8a5c26', '#5a3a1e', '#7a6a30', '#4e4a24', '#94682e'), ('#1e1a14', '#332a1e', '#463a28'), 1, 3600), .85),
    'bosque_b': lambda: (*hierba(('#36501f', '#4a6a2a', '#5e7c34', '#2c4420', '#77873c'), ('#1e2014', '#2f3220', '#42422a'), 2, 6200), .85),
    'bosque_c': lambda: (*tierra('#3a2e20', '#574632', '#766248', 3, 70, ('#6e675a', '#827a6a', '#5a544a')), 1.),
    # montañas
    'montanas_a': lambda: (*lajas(('#3e4146', '#5a5d61', '#787a7a', '#949390'), ('#4a4238', '#665c4e', '#83786a'), 4, 3, 6, ('#6e4a32', '#8a5e3c'), ('#5e6446', '#787c58')), 1.),
    'montanas_b': lambda: (*hierba(('#6a6a3a', '#7f7a44', '#918a52', '#585a34'), ('#4a443c', '#645c50', '#7c7364'), 5, 3000, (6, 14), claro=.48), .9),
    'montanas_c': lambda: (*tierra('#5a4c3a', '#7a6850', '#968268', 6, 130, ('#7c766c', '#948c80', '#68625a')), 1.),
    # desierto
    'desierto_a': lambda: (*arena('#8e6438', '#b88a56', '#dcb47c', 7, 9, 22, ('#8a6a48', '#a4835c')), 1.),
    'desierto_b': lambda: (*costra('#5a4030', '#7a5a42', '#957256', '#24160f', 8, 5, ('#2a120a', '#a83a10', '#ff8a2a'), .045), 1.),
    'desierto_c': lambda: (*losado(4, 5, ('#97754c', '#b89262', '#d2ae7c'), ('#6e5030', '#8a683f'), 9, .03, .08, .5, .5, None, .5), .9),
    # pantanos
    'pantanos_a': lambda: (*barro('#262616', '#3b3a24', '#575436', ('#141c14', '#24322a'), 10, .43), .9),
    'pantanos_b': lambda: (*hierba(('#3e5220', '#566a2a', '#6f8036', '#2e4020', '#8a8a40'), ('#1c2012', '#2c301c', '#3e3e26'), 11, 5400, (9, 22), claro=.40), .85),
    'pantanos_c': lambda: (*tablones(7, ('#3a3020', '#54452e', '#6e5c40'), 12, '#12120c', 2), 1.),
    # reino congelado
    'congelado_a': lambda: (*nieve('#7d9abc', '#a9c0d9', '#d6e3f0', 13, viento=.5), 1.),
    'congelado_b': lambda: (*hielo('#2f6a98', '#5aa0cc', '#9ad0ec', 14), .8),
    'congelado_c': lambda: (*nieve('#7f97b0', '#a3b6ca', '#c9d6e4', 15, 60, 46, ('#66727e', '#7a8692')), 1.),
    # ciudad de los muertos
    'muertos_a': lambda: (*tierra('#2c2c34', '#43434d', '#5e5c66', 16, 60, ('#6a6874', '#7c7a86', '#565460')), 1.),
    'muertos_b': lambda: (*hierba(('#4c5248', '#62675a', '#3a4038', '#77786a'), ('#26262c', '#36363e', '#48484e'), 17, 4400, (7, 17), claro=.42), .85),
    'muertos_c': lambda: (*adoquin(9, ('#4e4c58', '#686674', '#827f8e'), ('#25252c', '#383842'), 18, .055, .32, ('#3a463c', '#566452')), 1.),
    # fortaleza del dragón
    'dragon_a': lambda: (*costra('#221a1a', '#382a28', '#523e38', '#0c0606', 19, 4, ('#2a0a06', '#b8320c', '#ffa030'), .040), 1.),
    'dragon_b': lambda: (*tierra('#241a18', '#3a2c28', '#54423c', 20, 110, ('#4a3a36', '#5e4a44', '#2e2422')), 1.),
    'dragon_c': lambda: (*losado(5, 7, ('#4a302a', '#6a463c', '#866052'), ('#1a0e0c', '#2c1a16'), 21, .04, .09, .5, .6, None, .5), 1.),
    # reino del eclipse
    'eclipse_a': lambda: (*lajas(('#221b30', '#382e4c', '#51446a', '#6c5c88'), ('#1a1428', '#2a2140', '#3c3056'), 22, 3, 6, ('#3a1f5a', '#5a3488'), None, ('#c89a4a', '#ffdf9a'), ('#5a4c72', '#6e5e88', '#43385a')), 1.),
    'eclipse_b': lambda: (*costra('#221a34', '#33284a', '#4a3c66', '#0e0818', 23, 5, ('#1e0a3a', '#7a3ae0', '#d8a8ff'), .040), 1.),
    'eclipse_c': lambda: (*losado(4, 4, ('#40364f', '#584b6c', '#74658a'), ('#120c1c', '#20182e'), 24, .03, .06, 0, 0, None, .25, runas_('#d8a24a', -.05)), .9),
    # interiores
    'cueva': lambda: (*lajas(('#3f3b36', '#5a554e', '#767068', '#8f887e'), ('#3a342c', '#524a3f', '#6c6355'), 25, 4, 5, None, ('#4a5840', '#5e6c4e')), 1.),
    'cripta': lambda: (*losado(4, 5, ('#55525c', '#6f6c78', '#8a8694'), ('#1e1c22', '#302e36'), 26, .035, .08, .5, .5, ('#3c4438', '#56604e'), .5), 1.),
    'mina': lambda: (*tierra('#33291f', '#4c3e30', '#665542', 27, 150, ('#6c655a', '#837b6e', '#544e46')), 1.),
    'forja': lambda: (*placas(4, ('#38343a', '#514a4c', '#6e6664'), 28), 1.),
    'templo': lambda: (*losado(4, 4, ('#8a7c5e', '#a69678', '#c2b292'), ('#3e3424', '#564a34'), 29, .03, .06, 0, 0, None, .35, cenefa('#6a5836', -.10)), .9),
    'castillo': lambda: (*losado(4, 4, ('#4a4550', '#645e6c', '#807988'), ('#18151c', '#2a2630'), 30, .022, .05, 0, 0, None, .2, cenefa('#8a7040', .04)), .8),
    'madera': lambda: (*tablones(8, ('#3a2416', '#5a3a24', '#7a5436'), 31), 1.),
    # paredes
    'p_tierra': lambda: (*raices(('#4e3a28', '#665038', '#3a2c20'), ('#211a13', '#382c20', '#50402e'), 32), 1.),
    'p_roca': lambda: (*estratos(('#4a4640', '#6e6860', '#968e82'), 33), 1.),
    'p_arenisca': lambda: (*estratos(('#7a5836', '#a47c50', '#d0a874'), 34, 2, 12, .5, .8), 1.),
    'p_hielo': lambda: (*estratos(('#4a7ea8', '#86b8dc', '#d4ecfa'), 35, 4, 4, .35, .9), .9),
    'p_basalto': lambda: (*estratos(('#1e1616', '#3a2c2a', '#5c4842'), 36, 7, 3, .8, .9), 1.),
    'p_vacio': lambda: (*estratos(('#1e172c', '#3a2f52', '#64548a'), 37, 3, 7, .7), 1.),
    'p_ladrillo': lambda: (*losado(4, 10, ('#4c4852', '#676370', '#83808e'), ('#1a181e', '#2a282e'), 38, .07, .16, .5, .3, ('#38402f', '#525c46'), .5, None, .010, .35), 1.),
    'p_sillar': lambda: (*losado(3, 6, ('#5c5662', '#787182', '#968f9e'), ('#221e26', '#332e38'), 39, .045, .12, .5, .5, None, .5, None, .008, .30), 1.),
    'p_templo': lambda: (*losado(3, 6, ('#8c7a58', '#ac9a76', '#ccbc98'), ('#3e3222', '#5a4a32'), 40, .04, .10, .5, .4, None, .45, None, .008, .30), 1.),
    'p_madera': lambda: (*tuple(np.swapaxes(x, 0, 1) for x in tablones(8, ('#33211a', '#4e3426', '#6c4c36'), 41, '#120a08', 1)), 1.),
    'p_estrellas': lambda: (*losado(3, 5, ('#2e2744', '#453b62', '#625684'), ('#0e0a18', '#1c152c'), 42, .035, .09, .5, .4, None, .3, runas_('#d8a24a', -.04, .84), .006, .25), 1.),
}


def _uno(n):
    c, h, k = F[n]()
    c = ilumina(c, h, k, luz=(-.5, -.55) if n.startswith('p_') else (-.62, -.28))
    guarda(n, c, h)
    return c


def main():
    fil = sys.argv[1:] or list(F)
    from concurrent.futures import ProcessPoolExecutor
    ns = [n for n in F if n in fil]
    _uno(ns[0])  # deja compilado el estampador
    with ProcessPoolExecutor(4) as ex:
        ims = list(zip(ns, ex.map(_uno, ns)))
    from PIL import ImageDraw
    col = 8
    H = Image.new('RGB', (col * 256, (len(ims) + col - 1) // col * 256))
    for i, (n, c) in enumerate(ims):
        x = Image.fromarray((np.clip(np.tile(c, (2, 2, 1)), 0, 1) * 255).astype(np.uint8)).crop((256, 256, 768, 768)).resize((256, 256), 1)
        ImageDraw.Draw(x).text((4, 3), n, fill=(255, 230, 150))
        H.paste(x, (i % col * 256, i // col * 256))
    H.save(os.path.join(SAL, '_hoja.png'))


if __name__ == '__main__':
    main()
