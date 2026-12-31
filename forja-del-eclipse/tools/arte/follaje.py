#!/usr/bin/env python3
"""Follaje: atlas de hojas y matas pintadas, y las tarjetas que visten las copas de los árboles.

  follaje.py      escribe salida/suelo/follaje.png (4×4 celdas de 256 px, con transparencia)
"""
import os
import numpy as np
from numba import njit
from suelos import SAL, rgb

CELDAS = ['roble', 'otono', 'sauce', 'mangle', 'hierba', 'flores', 'helecho', 'hierba_seca', 'matojo', 'junco', 'hierba_nevada', 'hierba_muerta', 'brasas', 'hierba_eclipse', 'palma', 'trebol']


@njit(cache=True)
def _estampa(img, z, D, C, C2):
    """D: tipo, x, y, ángulo, largo, ancho, altura, curva. El color va de C (nacimiento) a C2 (punta)."""
    n = img.shape[0]
    for q in range(len(D)):
        t, x0, y0, an, la, w, al, cu = D[q]
        co, si = np.cos(an), np.sin(an)
        R = int(la * 1.3 + w + 3)
        for j in range(max(0, int(y0) - R), min(n, int(y0) + R)):
            for i in range(max(0, int(x0) - R), min(n, int(x0) + R)):
                dx, dy = i + .5 - x0, j + .5 - y0
                a, b = (dx * co + dy * si) / la, -dx * si + dy * co
                if a < 0 or a > 1:
                    continue
                b -= cu * la * a * a
                if t == 0:  # hoja
                    ww = w * np.sin(np.pi * min(1., a ** .8 * 1.02)) ** .8 + .4
                elif t == 1:  # brizna
                    ww = w * (1 - a) ** .75 + .3
                elif t == 2:  # tallo
                    ww = w * (1 - .5 * a)
                else:  # pétalo o mota redonda
                    ww = w * np.sqrt(max(0., 1 - (2 * a - 1) ** 2))
                if abs(b) > ww:
                    continue
                s = b / ww
                k = 1.
                if t == 0:
                    k = .82 + .22 * s - .30 * np.exp(-(b / (w * .10 + .5)) ** 2) + .10 * a
                elif t == 1:
                    k = .80 + .30 * a + .14 * s
                elif t == 3:
                    k = .9 + .2 * (1 - s * s)
                if al >= z[j, i]:
                    z[j, i] = al
                    for e in range(3):
                        img[j, i, e] = (C[q, e] * (1 - a) + C2[q, e] * a) * k
                    img[j, i, 3] = 1.


class Celda:
    def __init__(self, semilla, n=512):
        self.n, self.al = n, np.random.default_rng(semilla)
        self.im, self.z = np.zeros((n, n, 4)), np.full((n, n), -9.)

    def pon(self, tipo, x, y, an, la, w, al, cu, c, c2=None):
        x, y, an, la, w, al, cu = np.broadcast_arrays(*[np.asarray(v, float) for v in (x, y, an, la, w, al, cu)])
        D = np.stack([np.full(x.shape, float(tipo)), x * self.n, y * self.n, an, la * self.n, w * self.n, al, cu], 1)
        c = [rgb(k) for k in ([c] if isinstance(c, str) else c)]
        c2 = c if c2 is None else [rgb(k) for k in ([c2] if isinstance(c2, str) else c2)]
        q, t = self.al.integers(len(c), size=len(D)), 1 + self.al.uniform(-.12, .12, (len(D), 1))
        _estampa(self.im, self.z, D, np.array(c)[q] * t, np.array(c2)[q % len(c2)] * t)

    def fin(self):
        a = self.im.reshape(256, 2, 256, 2, 4)
        w = a[..., 3:].sum((1, 3))
        return np.dstack([a[..., :3].__mul__(a[..., 3:]).sum((1, 3)) / np.maximum(w, 1e-6), w[..., 0] / 4])


def racimo(s, cs, cs2, n=150, la=.13, w=.034, r=.40, tallos='#4a3826', luz_=.35):
    """Cúmulo de hojas para copas: denso en el centro y con hojas sueltas en el borde."""
    c = Celda(s)
    al = c.al
    for i in range(7):
        f = i * .9 + al.random()
        c.pon(2, [.5], [.5], [f], [r * .8], [.008], [0], [al.normal(0, .15)], tallos)
    f = al.random(n) * 2 * np.pi
    d = r * np.sqrt(al.random(n)) * .98
    x, y = .5 + np.cos(f) * d, .5 + np.sin(f) * d
    an = f + al.normal(0, .75, n)
    k = (.5 - y) * 1.2 + (.5 - x) * .5 + al.uniform(-.25, .25, n)  # la luz entra por arriba a la izquierda
    o = np.argsort(d * -.6 + al.random(n) * .3)
    al_ = np.empty(n)
    al_[o] = np.arange(n) / n + .1
    for t in range(3):
        m = np.digitize(k, [-.18, .16]) == t
        if m.any():
            g = [.62, .92, 1.18 + luz_ * .3][t]
            q = lambda cc: ['#%02x%02x%02x' % tuple(int(np.clip(v * g, 0, 1) * 255) for v in rgb(z)) for z in cc]
            c.pon(0, x[m] - np.cos(an[m]) * la * .4, y[m] - np.sin(an[m]) * la * .4, an[m], al.uniform(.75, 1.2, m.sum()) * la, al.uniform(.8, 1.2, m.sum()) * w, al_[m], al.normal(0, .15, m.sum()), q(cs), q(cs2))
    return c


def colgante(s, cs, cs2, n=15, hoja=.075):
    """Ramas que cuelgan."""
    c = Celda(s)
    al = c.al
    for i in range(n):
        x, l, cu = .10 + .80 * (i + al.random()) / n, al.uniform(.55, .95), al.normal(0, .05)
        c.pon(2, [x], [.02], [np.pi / 2], [l], [.006], [i * .1], [cu], cs[0])
        k = int(l * 34)
        t = np.linspace(.04, 1, k)
        px, py = x - cu * l * t * t, .02 + l * t
        la = np.where(np.arange(k) % 2, 1, -1)
        g = [cs[0], cs[1]] if i % 3 else [cs2[0], cs2[-1]]
        c.pon(0, px, np.minimum(py, .97), np.pi / 2 - la * al.uniform(.35, .9, k), hoja * al.uniform(.7, 1.15, k), .013, i * .1 + .05, 0, g, cs2)
    return c


def mata(s, cs, cs2, n=46, alto=(.45, .92), w=.013, abre=.55, curva=.20, base=.34, extra=None):
    """Mata de hierba que nace abajo."""
    c = Celda(s)
    al = c.al
    x = .5 + al.uniform(-base, base, n)
    an = -np.pi / 2 + (x - .5) * 2 * abre + al.normal(0, .16, n)
    l = al.uniform(*alto, n) * (1 - .5 * (np.abs(x - .5) / base) ** 2)
    z = al.random(n)
    m = z < .5
    osc = lambda cc, g: ['#%02x%02x%02x' % tuple(int(np.clip(v * g, 0, 1) * 255) for v in rgb(q)) for q in cc]
    for q, g in ((m, .72), (~m, 1.)):
        c.pon(1, x[q], np.full(q.sum(), .985), an[q], l[q], w * al.uniform(.7, 1.2, q.sum()), z[q], np.sign(x[q] - .5) * al.uniform(0, curva, q.sum()), osc(cs, g), osc(cs2, g))
    if extra:
        extra(c, x, an, l)
    return c


def _flores(colores, n=9, r=.034):
    def f(c, x, an, l):
        al = c.al
        for i in range(n):
            fx, fy = al.uniform(.16, .84), al.uniform(.10, .50)
            c.pon(2, [.5 + (fx - .5) * .5], [.98], [np.arctan2(fy - .98, (fx - .5) * .5)], [np.hypot(fy - .98, (fx - .5) * .5)], [.006], [1.5], [0], '#4a6a2a')
            k, col = 6, colores[i % len(colores)]
            a = np.arange(k) * 2 * np.pi / k + al.random()
            c.pon(3, np.full(k, fx), np.full(k, fy), a, r * 1.3, r * .42, 2 + i * .1, 0, col, '#ffffff')
            c.pon(3, [fx - r * .4], [fy], [0], [r * .8], [r * .4], [3 + i * .1], [0], '#ffd24a')
    return f


def _espigas(c1, c2, n=8):
    def f(c, x, an, l):
        al = c.al
        for i in range(n):
            fx, fy = al.uniform(.16, .84), al.uniform(.05, .30)
            bx = .5 + (fx - .5) * .4
            t = np.arctan2(fy - .98, fx - bx)
            c.pon(2, [bx], [.98], [t], [np.hypot(fy - .98, fx - bx)], [.007], [1.4], [0], c1)
            c.pon(3, [fx - .010], [fy + .14], [t], [.17], [.020], [2 + i * .1], [0], c2)
    return f


def _puntas(col, n=22, r=.018, y=(.08, .75)):
    def f(c, x, an, l):
        al = c.al
        c.pon(3, al.uniform(.12, .88, n), al.uniform(*y, n), al.random(n) * 6, r, r * .5, 2, 0, col)
    return f


def helecho(s, cs, cs2, n=11):
    c = Celda(s)
    al = c.al
    for i in range(n):
        t = (i + .5) / n
        an = -np.pi / 2 + (t - .5) * 2.7 + al.normal(0, .08)
        l, cu = al.uniform(.42, .58) * (1.25 - .35 * abs(t - .5)), np.sign(t - .5) * al.uniform(.18, .36)
        z = al.random() * 5
        c.pon(2, [.5], [.90], [an], [l], [.008], [z], [cu], cs[0])
        k = 17
        u = np.linspace(.12, .98, k)
        px = .5 + np.cos(an) * l * u - np.sin(an) * cu * l * u * u
        py = .90 + np.sin(an) * l * u + np.cos(an) * cu * l * u * u
        d = an + np.arctan(2 * cu * u)
        h = .115 * np.sin(np.pi * (u * .85 + .12))
        for sg in (-1, 1):
            c.pon(0, px, py, d + sg * 1.05, h, h * .20, z + .02, sg * .1, cs, cs2)
    return c


def fronda(s, cs, cs2, n=34):
    """Hoja de palma entera: el nervio sube del pie a la punta y los foliolos se abren a los lados."""
    c = Celda(s)
    al = c.al
    c.pon(2, [.5], [.995], [-np.pi / 2], [.88], [.017], [5], [0], '#a89a52', '#7e8a3a')
    for sg in (-1, 1):
        u = np.linspace(.07, .985, n) + al.uniform(-.008, .008, n)
        la = .47 * np.sin(np.pi * np.clip(u * .80 + .16, 0, 1)) ** .7 * al.uniform(.86, 1.05, n)
        an = -np.pi / 2 + sg * (1.12 - .62 * u + al.normal(0, .05, n))
        z = u + al.uniform(0, .05, n)
        m = al.random(n) < .30
        for q, a, b in ((m, cs2, cs2), (~m, cs, cs2)):
            c.pon(1, np.full(q.sum(), .5), .995 - .855 * u[q], an[q], la[q], .021, z[q], sg * .10, a, b)
    return c


def atlas():
    F = {
        'roble': lambda: racimo(1, ('#3e5a22', '#4c6e2a', '#5c7e30'), ('#6e9238', '#82a644', '#97b34c')),
        'otono': lambda: racimo(2, ('#8a4a1a', '#a4601e', '#7a5a1e'), ('#d08a2a', '#e0a236', '#c0701e')),
        'sauce': lambda: colgante(3, ('#3a4a20', '#4e6028'), ('#72843a', '#8a9a46')),
        'mangle': lambda: racimo(4, ('#33481e', '#43582a', '#4e6426'), ('#637a32', '#76903e', '#8a9a48'), la=.105, w=.045),
        'hierba': lambda: mata(5, ('#2e4218', '#3a5220', '#485f26'), ('#6e9234', '#86a840', '#9cb84e')),
        'flores': lambda: mata(6, ('#2e4218', '#3a5220'), ('#6e9234', '#86a840'), 34, (.35, .72), extra=_flores(('#e8e4f4', '#d86a9a', '#e8c04a', '#8a8ae0'))),
        'helecho': lambda: helecho(7, ('#2e4a22', '#3a5a28'), ('#6a8e3a', '#80a448')),
        'hierba_seca': lambda: mata(8, ('#5a4c28', '#6a5a30'), ('#a8964e', '#c0ac5e', '#8e8a4a'), 40, (.40, .85), .011, .7, extra=_espigas('#8a7a44', ('#c8a85a', '#b8944a'), 6)),
        'matojo': lambda: mata(9, ('#6a4a2a', '#7a5a34'), ('#b08a52', '#c8a468', '#9a7a48'), 38, (.28, .62), .009, 1.15, .1, .16),
        'junco': lambda: mata(10, ('#33401e', '#445226'), ('#7a8e3e', '#94a44c'), 30, (.60, .97), .013, .35, .12, .26, _espigas('#5a5a2a', ('#6a3e20', '#7e4c28'), 6)),
        'hierba_nevada': lambda: mata(11, ('#4a5a5a', '#5a6a68'), ('#dce8f2', '#f4faff', '#b8ccd8'), 36, (.28, .62), .013, .7, .22),
        'hierba_muerta': lambda: mata(12, ('#2c302c', '#3a3e38'), ('#6e7668', '#868e7e', '#5e645a'), 40, (.35, .82), .011, .75, .28),
        'brasas': lambda: mata(13, ('#1a1010', '#2a1814'), ('#4a2a22', '#8a3418', '#e06a1e'), 30, (.30, .75), .014, .8, .06, .24, _puntas(('#ff9a2a', '#ffd06a'), 14, .014)),
        'hierba_eclipse': lambda: mata(14, ('#221a3a', '#2e2250'), ('#6a4ab0', '#9a6ae0', '#4a3a8a'), 38, (.40, .88), .012, .6, .26, extra=_puntas(('#ffd88a', '#e0b8ff', '#ffffff'), 18, .015)),
        'palma': lambda: fronda(15, ('#3c5222', '#4a622a', '#566e2e'), ('#8a9a44', '#a2a850', '#74883a')),
        'trebol': lambda: racimo(16, ('#36501e', '#425e24'), ('#5e7e30', '#74963a'), 120, .085, .040, .36, '#36501e'),
    }
    A = np.zeros((1024, 1024, 4))
    for i, n in enumerate(CELDAS):
        c = F[n]().fin()
        m = 3  # margen limpio para que no se mezclen celdas al reducir
        for k in range(m):
            c[k, :, 3] = c[:, k, 3] = c[:, -1 - k, 3] = 0
        A[i // 4 * 256:i // 4 * 256 + 256, i % 4 * 256:i % 4 * 256 + 256] = c
    # el color se extiende bajo lo transparente: así no hay cercos oscuros
    from scipy.ndimage import distance_transform_edt
    for i in range(16):
        q = np.s_[i // 4 * 256:i // 4 * 256 + 256, i % 4 * 256:i % 4 * 256 + 256]
        s = A[q][..., 3] > .35
        ix = distance_transform_edt(~s, return_distances=False, return_indices=True)
        A[q][..., :3] = A[q][..., :3][ix[0], ix[1]]
    A[..., 3] = np.clip(A[..., 3] * 1.25, 0, 1)
    return A


def uv_celda(n):
    i = CELDAS.index(n)
    return i % 4 / 4, i // 4 / 4


def tarjetas(copas, semilla=1):
    """Malla de tarjetas que miran siempre a la cámara. copas: [(centro, radio, celda, n, tamaño relativo, achatado, recta)]."""
    al = np.random.default_rng(semilla)
    V, N, UV, O, C, T = [], [], [], [], [], []
    tiras = [c for c in copas if isinstance(c[0], str)]  # ('tira', puntos, anchos, celda): hojas largas con forma propia
    copas = [c for c in copas if not isinstance(c[0], str)]
    top = max([c[0][1] + c[1] for c in copas] + [max(p[1] for p in t[1]) for t in tiras])
    for _, P, W, cel, *tinte in tiras:
        tono = {'pino': .5, 'nieve': 0.}.get(tinte[0] if tinte else '', 1.)  # el sombreador vira a aguja, con o sin nieve
        P = np.asarray(P, float)
        u0, v0 = uv_celda(cel)
        az, k = al.random(), len(P)
        for i in range(k):
            t = P[min(i + 1, k - 1)] - P[max(i - 1, 0)]
            t /= np.linalg.norm(t)
            la = np.cross([0, 1., 0] if abs(t[1]) < .9 else [1., 0, 0], t)
            la /= max(1e-6, np.linalg.norm(la))
            no = np.cross(t, la)
            u = i / (k - 1)
            b = len(V)
            for x in (-1, 0, 1):
                V.append(P[i] + la * x * W[i] - no * abs(x) * W[i] * .34)
                N.append(no * .7 + la * x * .45 + [0, .4, 0])
                UV.append((u0 + (.5 + .5 * x) / 4 * .985 + .002, v0 + (1 - u) / 4 * .985 + .002))
                O.append((0, 0))
                C.append((min(1, .25 + .75 * u), az, .55 + .45 * min(1, u * 1.6), tono))
            if i:
                for x in (0, 1):
                    T += [(b - 3 + x, b + x, b + x + 1), (b - 3 + x, b + x + 1, b - 2 + x)]
    for c, r, cel, n, t, ach, recta in copas:
        c = np.asarray(c, float)
        u0, v0 = uv_celda(cel)
        for i in range(n):
            y = 1 - 1.55 * (i + .5) / n
            f = i * 2.39996 + al.random() * .5
            q = np.sqrt(max(0, 1 - y * y))
            d = np.array([np.cos(f) * q, y, np.sin(f) * q])
            p = c + d * r * [.74, .74 * ach, .74] * al.uniform(.85, 1.1)
            s = r * t * al.uniform(.82, 1.18) * (.92 if y > .5 else 1)
            a = 0 if recta else al.uniform(0, 2 * np.pi)
            co, si = np.cos(a), np.sin(a)
            sg = al.choice([-1, 1])
            b = len(V)
            for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                V.append(p)
                N.append(d * .8 + [0, .35, 0])
                UV.append((u0 + (.5 + .5 * x * sg) / 4 * .992 + .001, v0 + (.5 - .5 * z) / 4 * .992 + .001))
                O.append(((x * co - z * si) * s, (x * si + z * co) * s))
                C.append((min(1, p[1] / top), al.random() if x == -1 and z == -1 else C[-1][1], .50 + .50 * np.clip((d[1] * .5 + .5) * .7 + p[1] / top * .3, 0, 1), 1))
            T += [(b, b + 2, b + 1), (b, b + 3, b + 2)]
    N = np.array(N)
    return dict(V=np.array(V), N=N / np.linalg.norm(N, axis=1, keepdims=True), UV=np.array(UV), UV2=np.array(O), C=np.array(C), T=np.array(T))


if __name__ == '__main__':
    from PIL import Image
    os.makedirs(SAL, exist_ok=True)
    A = atlas()
    Image.fromarray((np.clip(A, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{SAL}/follaje.png', optimize=True)
    y, x = np.mgrid[0:1024, 0:1024]
    f = np.where(((x // 32 + y // 32) % 2)[..., None], .30, .36) * np.array([.9, 1, 1.1])
    Image.fromarray((np.clip(A[..., :3] * A[..., 3:] + f * (1 - A[..., 3:]), 0, 1) * 255).astype(np.uint8)).save(f'{SAL}/_follaje.jpg')
