"""Peinados y barbas por mechones: cada uno nace en el cuero cabelludo, sigue el cráneo, cae y termina en punta.

Todos comparten la textura de hebras «pelo/comun». El color de vértice lleva: R oclusión · G cuánto asoma la piel
(nacimiento del pelo) · B soltura (se mece) · A 1 en las piezas con color propio (cintas y anillas)."""
import math
import numpy as np
from numba import njit, prange
import nucleo as nu
from cabezas import Piel, curvada, nacimiento, ruido2, ss
from esculpe import Modelo, mat, rgb
from personas import PEINADOS, con_rostro
from piezas import Anat, piel, v3

LADO, COLS, ANCHO = 1024, 6, 128        # atlas: seis columnas de hebras; a la derecha, cuero y oro
_cab = {}


# ───────────────────────── textura de hebras ─────────────────────────
def textura(n=LADO):
    """Color (gris: el tono lo pone el juego) y relieve de los mechones; raíz arriba y punta abajo."""
    al = np.random.default_rng(11)
    c, h = np.full((n, n, 3), .5), np.zeros((n, n))
    v = (np.arange(n) + .5) / n
    for k in range(COLS):
        u = (np.arange(ANCHO) + .5) / ANCHO
        H, L = np.zeros((n, ANCHO)), np.full((n, ANCHO), .30)
        for capa, (N, an, al_) in enumerate(((7, .22, .50), (9, .145, .78), (10, .085, 1.))):
            for i in range(N):
                x0 = (i + .5 + .7 * (al.random() - .5)) / N
                on = .026 * np.sin(v * (4 + 4 * al.random()) + al.random() * 7) + .010 * np.sin(v * (11 + 7 * al.random()) + al.random() * 7)
                a_ = an * (.7 + .6 * al.random())
                v0, v1 = (-1, 2) if capa < 2 else (al.random() * .5 - .1, .5 + al.random() * .7)
                d = (u[None] - x0 - on[:, None]) / (a_ * .5)
                per = np.sqrt(np.clip(1 - d * d, 0, 1)) * al_
                per *= (ss(v0, v0 + .15, v) * ss(v1, v1 - .15, v))[:, None]
                br = (.80 + .34 * al.random()) * (1 + .10 * np.sin(v * (9 + 6 * al.random()) + al.random() * 6))[:, None]
                g = per > H
                H = np.where(g, per, H)
                L = np.where(g, (.34 + .62 * (per / al_) ** .75) * al_ ** .5 * br, L)
        bo = ss(0, .10, u) * ss(1, .90, u)
        L *= (.50 + .50 * bo)[None] * (.80 + .20 * ss(0, .16, v))[:, None] * (1 + .10 * ss(.55, 1, v))[:, None]
        q = slice(k * ANCHO, (k + 1) * ANCHO)
        c[:, q] = L[..., None] * np.array([1.0, .985, .965])
        h[:, q] = H * (.35 + .65 * bo[None])
    # cuero y metal de las cintas
    x0 = COLS * ANCHO
    y, x = np.mgrid[0:n, 0:n - x0] / 128.
    w = ruido2(x.ravel() * 9, y.ravel() * 9, 3, 4).reshape(x.shape)
    tr = np.abs(((x * 5 + y * 5) % 1) - .5) * 2
    me = y >= 4
    cue, oro = np.array(rgb('#6b4427')), np.array(rgb('#c9973f'))
    c[:, x0:] = np.where(me[..., None], oro * (.62 + .55 * w)[..., None], cue * (.55 + .5 * w + .25 * ss(.1, .5, tr))[..., None])
    h[:, x0:] = np.where(me, w * .15, w * .3 + .5 * ss(.1, .5, tr))
    from scipy.ndimage import gaussian_filter
    hs = gaussian_filter(h, .8)
    gx, gy = np.gradient(hs, axis=1) * 3.4, np.gradient(hs, axis=0) * 1.2
    p = np.zeros((n, n, 4))
    l = np.sqrt(gx ** 2 + gy ** 2 + 1)
    p[..., 0], p[..., 1] = -gx / l * .5 + .5, -gy / l * .5 + .5
    p[..., 2] = .55 - .18 * h
    p[..., 3] = .5
    p[int(4 * 128):, x0:, 2:] = [.3, 0]
    return (np.clip(c, 0, 1) * 255 + .5).astype(np.uint8), (np.clip(p, 0, 1) * 255 + .5).astype(np.uint8)


# ───────────────────────── cabeza de referencia ─────────────────────────
class Cabeza:
    """Superficie de cabeza, cuello y hombros sobre la que se peina."""

    def __init__(self, sexo):
        from skimage.measure import marching_cubes
        from scipy.spatial import cKDTree
        self.sexo = sexo
        c = con_rostro('hombre_fuerte' if sexo else 'mujer_atletica', 0)
        self.a = a = Anat(c)
        m = Piel('cabeza', cuerpo=c)
        m.oculta_en_cuerpo = False
        piel(m, a, mat('piel', '#dcb094'), malla='todo')
        m._mide(a)
        E = m.campo()
        m.grupos = {'todo': [0]}
        F, lo, h = m._lienzo(E, 'todo')
        V, T, _, _ = marching_cubes(F, 0, spacing=(h,) * 3)
        V = m._amplia(V + lo, True)
        q = (V[:, 1] > a.pecho[1] - .12 * a.e) & (np.abs(V[:, 0]) < .30)
        V = V[q]
        N = nu.normales(V, E, .006, 0)
        self.rig, self.e, self.yo = c.rig, a.e, float(a.c.ojos['l'][0][1])
        self.S, self.N, self.kd = V, N, cKDTree(V)
        self.k = v3(0, self.yo + .040 * a.e, a.cc[2] - .008 * a.e)      # centro del cráneo
        r = a.cr
        self.R = v3(r[0] * 1.0, a.cmax[1] - self.k[1], r[2] * 1.02)
        self.oreja = v3(.079, -.006, -.008) * a.e + v3(0, self.yo, a.cc[2])

    def cerca(self, P, n=10):
        """Distancia con signo y normal suavizada."""
        P = np.atleast_2d(P)
        d, i = self.kd.query(P, n)
        w = 1 / (d + .002) ** 2
        w /= w.sum(1, keepdims=True)
        N = (self.N[i] * w[..., None]).sum(1)
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        s = ((P[:, None] - self.S[i]) * self.N[i]).sum(2)
        x = (s * w).sum(1)
        return np.where(np.abs(x) > .012, np.sign(x) * d[:, 0], x), N

    def pon(self, P, h=0., n=5):
        """Lleva puntos a una altura h sobre la piel."""
        P = np.atleast_2d(P).astype(float).copy()
        for _ in range(n):
            d, N = self.cerca(P)
            P -= N * (d - h)[:, None]
        return P

    def ang(self, P):
        """Ángulo alrededor del cráneo: 0 frente, 90 oreja, 180 nuca."""
        return np.degrees(np.arctan2(np.abs(P[:, 0]), P[:, 2] - self.k[2]))

    def linea(self, an):
        """Altura (respecto a los ojos) del nacimiento del pelo según el ángulo."""
        return nacimiento(an, self.sexo) * .001 * self.e

    def dentro(self, P):
        """Margen (m) hacia dentro de la zona con pelo."""
        return P[:, 1] - self.yo - self.linea(self.ang(P))


def cabeza(sexo):
    if sexo not in _cab:
        _cab[sexo] = Cabeza(sexo)
    return _cab[sexo]


def reparte(P, n, semilla=0):
    """n puntos bien repartidos (el más lejano cada vez)."""
    if len(P) <= n:
        return P
    i = [int(np.random.default_rng(semilla).integers(len(P)))]
    d = np.linalg.norm(P - P[i[0]], axis=1)
    while len(i) < n:
        k = int(d.argmax())
        i.append(k)
        d = np.minimum(d, np.linalg.norm(P - P[k], axis=1))
    return P[i]


# ───────────────────────── geometría ─────────────────────────
class Pelo:
    def __init__(self, sexo, semilla=5):
        self.c = cabeza(sexo)
        self.al = np.random.default_rng(semilla + 100 * sexo)
        self.V, self.T, self.UV, self.C, self.NN, self.n = [], [], [], [], [], 0

    def _suma(self, V, T, UV, C, N):
        self.V.append(V)
        self.T.append(T + self.n)
        self.UV.append(UV)
        self.C.append(C)
        self.NN.append(N)
        self.n += len(V)

    def cinta(self, P, N, w, g, col=None, abierta=False, suelta=None, u=None, v=(0., 1.), propio=0., red=.45, piel_=None):
        """Mechón a lo largo de P: sección de lente con lomo, anchura w y grosor g en cada punto."""
        P, N = np.asarray(P, float), np.asarray(N, float)
        n = len(P)
        w, g = np.broadcast_to(w, n), np.broadcast_to(g, n)
        t = np.gradient(P, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
        N = N - t * (N * t).sum(1, keepdims=True)
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        B = np.cross(t, N)
        k = int(self.al.integers(COLS)) if col is None else col
        u0, u1 = (np.array([k + .03, k + .97]) * ANCHO / LADO) if u is None else u
        if u is None and self.al.random() < .5:
            u0, u1 = u1, u0
        s = np.linspace(v[0], v[1], n)
        # sección: borde, lomo izquierdo, lomo derecho, borde (y vuelta por debajo si cuelga)
        sec = [(-.5, -.28, 0.), (-.22, .42, .28), (.22, .42, .72), (.5, -.28, 1.)]
        nor = [(-.92, .40), (-.38, .92), (.38, .92), (.92, .40)]
        if abierta == 'plana':
            sec += [(.5, -.28, 1.), (-.5, -.28, 0.)]
            nor += [(.5, -.87), (-.5, -.87)]
        elif not abierta:
            sec += [(.5, -.28, 1.), (0, -.62, .5), (-.5, -.28, 0.)]
            nor += [(.75, -.66), (0, -1.), (-.75, -.66)]
        m = len(sec)
        V = np.stack([P + B * (x * w)[:, None] + N * (y * g)[:, None] for x, y, _ in sec], 1)
        Q = np.stack([B * x + N * y for x, y in nor], 1)
        U = np.stack([np.stack([np.full(n, u0 + (u1 - u0) * q), s], 1) for _, _, q in sec], 1)
        C = np.zeros((n, m, 4))
        C[..., 0] = 1
        C[..., 1] = 0 if piel_ is None else np.asarray(piel_)[:, None]
        C[..., 2] = 0 if suelta is None else np.asarray(suelta)[:, None]
        C[..., 3] = propio
        i = np.arange(n - 1)[:, None] * m + np.array([q for q in range(m - 1) if q != 3])[None]
        i = i.ravel()
        T = np.concatenate([np.stack([i, i + 1, i + m + 1], 1), np.stack([i, i + m + 1, i + m], 1)])
        f = np.cross(V.reshape(-1, 3)[T[:, 1]] - V.reshape(-1, 3)[T[:, 0]], V.reshape(-1, 3)[T[:, 2]] - V.reshape(-1, 3)[T[:, 0]])
        if (f * Q.reshape(-1, 3)[T].mean(1)).sum() < 0:
            T = T[:, ::-1]
        T = T[np.linalg.norm(f, axis=1) > 1e-10]
        self._suma(V.reshape(-1, 3), T, U.reshape(-1, 2), C.reshape(-1, 4), Q.reshape(-1, 3))

    def camino(self, o, campo, largo, alza=.004, sube=0., g=0., n=18, inercia=.55, v0=None, aire=.0, onda=0., pega=.05):
        """Trayectoria de un mechón. campo(p, nor, s) → dirección deseada; g: peso de la caída; alza: altura sobre la piel."""
        c = self.c
        p = c.pon(o, .001)[0]
        d, N = c.cerca(p)
        nor = N[0]
        v = campo(p, nor, 0.) if v0 is None else np.asarray(v0, float)
        v = v / (np.linalg.norm(v) + 1e-9)
        paso = largo / n
        fase = self.al.random() * 6.28
        P, M = [p], [nor]
        for k in range(1, n + 1):
            s = k / n
            q = campo(p, nor, s)
            q = q / (np.linalg.norm(q) + 1e-9)
            d, N = c.cerca(p)
            libre = ss(.006, .022, d[0])
            q = q * (1 - g * libre) + v3(0, -1, 0) * (g * (.35 + .9 * libre))
            v = v * inercia + q * (1 - inercia)
            v /= np.linalg.norm(v) + 1e-9
            p = p + v * paso
            h = (alza(s) if callable(alza) else alza) + sube * math.sin(math.pi * min(1., s * 1.15 + .05))
            d, N = c.cerca(p)
            if d[0] < h:
                p = p + N[0] * (h - d[0]) * (.55 if k < 3 else .9)
                nor = N[0]
            elif p[1] > c.yo - pega:                   # pegado al cráneo a la altura pedida
                p = p - N[0] * (d[0] - h) * .75
                nor = N[0]
            else:
                w = p - v3(0, p[1], c.k[2] - .01)
                w = w / (np.linalg.norm(w) + 1e-9)
                nor = nor * .6 + w * .4
                nor /= np.linalg.norm(nor)
            if onda:
                la = np.cross(v, nor)
                p = p + la * onda * math.cos(fase + s * 9.5) * paso * 9.5 * .10 * min(1., s * 2)
            P.append(p)
            M.append(nor)
        return np.array(P), np.array(M)

    def mechon(self, o, campo, largo, ancho=.022, grosor=.009, n=7, abierta=True, punta=.0, raiz=.62, suave=2.2, **k):
        P, M = self.camino(o, campo, largo, **k)
        i = np.linspace(0, len(P) - 1, n + 1)
        f = np.floor(i).astype(int).clip(0, len(P) - 2)
        t = (i - f)[:, None]
        P, M = P[f] * (1 - t) + P[f + 1] * t, M[f] * (1 - t) + M[f + 1] * t
        s = np.linspace(0, 1, n + 1)
        pe = (raiz + (1 - raiz) * ss(0, .3, s)) * (1 - ss(.45, 1.0, s) ** (1 / suave * 1.6) * (1 - punta))
        sl = np.clip(np.linalg.norm(P - P[0], axis=1) - .05, 0, 1) * 2.2
        self.cinta(P, M, ancho * pe, grosor * np.maximum(pe, .12), abierta=abierta, suelta=np.clip(sl, 0, 1))
        return P

    def casco(self, h=.0022, na=36, nt=6, mete=.007, osc=.42):
        """Capa oscura bajo los mechones: que nunca se vea piel entre ellos."""
        c = self.c
        an = np.linspace(-180, 180, na + 1)
        y0 = c.linea(np.abs(an)) + mete
        t = np.linspace(0, 1, nt + 1) ** .9
        P = np.zeros((na + 1, nt + 1, 3))
        for i, q in enumerate(np.radians(an)):
            d0 = v3(np.sin(q) * c.R[0], 0, np.cos(q) * c.R[2])
            b = c.k + d0 + v3(0, c.yo + y0[i] - c.k[1], 0)
            for _ in range(6):   # el borde, exactamente en la línea del pelo
                b = c.pon(b, 0, 2)[0]
                b[1] = c.yo + y0[i]
                r = math.hypot(b[0], b[2] - c.k[2])
                b[0], b[2] = np.sin(q) * r, c.k[2] + np.cos(q) * r
            u = (b - c.k) / c.R
            u /= np.linalg.norm(u)
            pol = v3(0, 1, -.12) / np.linalg.norm([0, 1, .12])
            w = math.acos(np.clip(u @ pol, -1, 1))
            for j, s in enumerate(t):
                x = (np.sin((1 - s) * w) * u + np.sin(s * w) * pol) / max(1e-6, np.sin(w))
                P[i, j] = c.k + x * c.R * 1.02 if j else b
        Q = c.pon(P.reshape(-1, 3), h, 5)
        d = np.repeat(t[None], na + 1, 0)
        Q = Q.reshape(na + 1, nt + 1, 3)
        Q[:, 0] = c.pon(Q[:, 0], -.0008, 2)
        _, N = c.cerca(Q.reshape(-1, 3), 14)
        U = np.zeros((na + 1, nt + 1, 2))
        U[..., 1] = .12 + .55 * d
        C = np.zeros((na + 1, nt + 1, 4))
        C[..., 0] = osc
        # una columna de textura cada dos gajos: el segundo la recorre de vuelta (sin costuras)
        m = nt + 1
        i, j = np.meshgrid(np.arange(na), np.arange(nt), indexing='ij')
        i = (i * m + j).ravel()
        T = np.concatenate([np.stack([i, i + m, i + m + 1], 1), np.stack([i, i + m + 1, i + 1], 1)])
        V = Q.reshape(-1, 3)
        U = U.reshape(-1, 2)
        kk = (np.arange(na + 1) % (2 * COLS))
        kk = np.where(kk > COLS, 2 * COLS - kk, kk)     # ida y vuelta por el atlas
        U[:, 0] = np.repeat((.02 + kk * .96) * ANCHO / LADO * 1., m)
        f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        if (f * N[T].mean(1)).sum() < 0:
            T = T[:, ::-1]
        self._suma(V, T[np.linalg.norm(f, axis=1) > 1e-10], U, C.reshape(-1, 4), N)

    def trenza(self, P, M, r0, r1, vueltas, col=2, suelta0=0.):
        """Trenza de tres cabos que sigue la línea P (normales M)."""
        P, M = curvada(P, 10), curvada(M, 10)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        n = int(vueltas * 4.6) + 1
        s = np.linspace(0, 1, n)
        q = np.stack([np.interp(s * L[-1], L, P[:, k]) for k in range(3)], 1)
        m = np.stack([np.interp(s * L[-1], L, M[:, k]) for k in range(3)], 1)
        t = np.gradient(q, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        m -= t * (m * t).sum(1, keepdims=True)
        m /= np.linalg.norm(m, axis=1, keepdims=True)
        b = np.cross(t, m)
        r = r0 + (r1 - r0) * s ** 1.3
        r = r * (.65 + .35 * ss(0, .06, s))
        for k in range(3):
            f = s * vueltas * 2 * np.pi / 1.5 + k * 2 * np.pi / 3
            c = q + b * (r * .78 * np.sin(f))[:, None] + m * (r * .46 * np.sin(2 * f))[:, None]
            # cada cabo se inclina al cruzar
            nn = m + b * (.55 * np.sin(f))[:, None]
            self.cinta(c, nn, r * 1.30, r * 1.10, abierta='plana', suelta=np.clip(suelta0 + s * L[-1] * 2.2, 0, 1) * .8, v=(.05, .05 + min(.95, vueltas * .16)))
        return q[-1], t[-1], m[-1]

    def anilla(self, o, eje, r, alto, oro=False, n=9):
        """Cinta de cuero o anilla de oro alrededor de un eje."""
        eje = np.asarray(eje, float) / np.linalg.norm(eje)
        a = np.cross(eje, [0.31, .2, .93])
        a /= np.linalg.norm(a)
        b = np.cross(eje, a)
        f = np.linspace(0, 2 * np.pi, n + 1)
        ci = np.cos(f)[:, None] * a + np.sin(f)[:, None] * b
        V, N, U = [], [], []
        for y, k, no in ((-.5, .90, -.5), (-.32, 1.10, 0.), (.32, 1.10, 0.), (.5, .90, .5)):
            V.append(o + ci * r * k + eje * y * alto)
            N.append(ci + eje * no)
            U.append(np.stack([.76 + .23 * f / (2 * np.pi), np.full(n + 1, (.60 if oro else .06) + (y + .5) * .06)], 1))
        V, N, U = np.stack(V, 1), np.stack(N, 1), np.stack(U, 1)
        i, j = np.meshgrid(np.arange(n), np.arange(3), indexing='ij')
        i = (i * 4 + j).ravel()
        T = np.concatenate([np.stack([i, i + 4, i + 5], 1), np.stack([i, i + 5, i + 1], 1)])
        V, N = V.reshape(-1, 3), N.reshape(-1, 3)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        x = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        if (x * N[T].mean(1)).sum() < 0:
            T = T[:, ::-1]
        C = np.zeros((len(V), 4))
        C[:, 0], C[:, 3] = 1, 1
        self._suma(V, T, U.reshape(-1, 2), C, N)

    def raices(self, n, zona=None, margen=.004, semilla=0):
        S = self.c.S
        q = (S[:, 1] > self.c.yo - .09 * self.c.e) & (self.c.dentro(S) > margen)
        q &= ~((np.abs(S[:, 0]) > self.c.a.cr[0] * .97) & (S[:, 1] < self.c.yo + .02))  # orejas
        if zona is not None:
            q &= zona(S)
        return reparte(S[q], n, semilla)

    # ───────── acabado ─────────
    def modelo(self, nombre):
        from esculpe import tangentes
        V, UV, C, N = (np.concatenate(x) for x in (self.V, self.UV, self.C, self.NN))
        T = np.concatenate(self.T)
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        c = self.c
        # la normal se suaviza hacia la de la melena entera: menos ruido y brillo continuo
        g = (V - v3(0, 0, c.k[2] - .012)) * [1, 0, 1]
        g[:, 1] = np.clip((V[:, 1] - c.k[1]) * 1.15, 0, 1)
        g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9
        pro = C[:, 3:4]
        M = N * (.62 + .38 * pro) + g * .38 * (1 - pro)
        M /= np.linalg.norm(M, axis=1, keepdims=True) + 1e-9
        E = np.array([v3(c.k[0], c.k[1] - .01, c.k[2])])
        R = np.array([c.R * .93])
        ao = _ocluye(V + N * .0025, M, V[T].astype(np.float64), E, R)
        C[:, 0] *= .30 + .70 * np.clip(ao * 1.25, 0, 1) ** .9
        m = Modelo(nombre)
        m.rig, m.uso = None, 1.
        m.mallas = [dict(nombre='pelo', V=V, N=M, UV=UV, T=T, C=C, TG=tangentes(V, M, UV, T), J=np.zeros((len(V), 4), int), W=np.tile([1., 0, 0, 0], (len(V), 1)))]
        return m


@njit(parallel=True, fastmath=True, cache=True)
def _ocluye(P, N, F, E, R):
    """Fracción de cielo visible (0–1) desde cada punto, contra los mechones y el cráneo."""
    n, nr = len(P), 40
    D = np.empty((nr, 3))
    for i in range(nr):
        y = 1 - 2 * (i + .5) / nr
        r = math.sqrt(1 - y * y)
        D[i, 0], D[i, 1], D[i, 2] = r * math.cos(i * 2.39996), y, r * math.sin(i * 2.39996)
    A, U, W = F[:, 0], F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]
    sal = np.empty(n)
    for i in prange(n):
        v = t = 0.
        for k in range(nr):
            dx, dy, dz = D[k, 0], D[k, 1], D[k, 2]
            c = dx * N[i, 0] + dy * N[i, 1] + dz * N[i, 2]
            if c < .05:
                continue
            c *= .75 + .25 * dy
            t += c
            # cráneo
            ox, oy, oz = (P[i, 0] - E[0, 0]) / R[0, 0], (P[i, 1] - E[0, 1]) / R[0, 1], (P[i, 2] - E[0, 2]) / R[0, 2]
            ex, ey, ez = dx / R[0, 0], dy / R[0, 1], dz / R[0, 2]
            a, b, q = ex * ex + ey * ey + ez * ez, ox * ex + oy * ey + oz * ez, ox * ox + oy * oy + oz * oz - 1
            if b * b - a * q > 0 and b < 0 and q > 0:
                continue
            luz = 1.
            for j in range(len(F)):
                hx, hy, hz = dy * W[j, 2] - dz * W[j, 1], dz * W[j, 0] - dx * W[j, 2], dx * W[j, 1] - dy * W[j, 0]
                de = U[j, 0] * hx + U[j, 1] * hy + U[j, 2] * hz
                if abs(de) < 1e-12:
                    continue
                f = 1 / de
                sx, sy, sz = P[i, 0] - A[j, 0], P[i, 1] - A[j, 1], P[i, 2] - A[j, 2]
                u = f * (sx * hx + sy * hy + sz * hz)
                if u < 0 or u > 1:
                    continue
                qx, qy, qz = sy * U[j, 2] - sz * U[j, 1], sz * U[j, 0] - sx * U[j, 2], sx * U[j, 1] - sy * U[j, 0]
                w = f * (dx * qx + dy * qy + dz * qz)
                if w < 0 or u + w > 1:
                    continue
                l = f * (W[j, 0] * qx + W[j, 1] * qy + W[j, 2] * qz)
                if .001 < l < .09:
                    x = l / .09
                    luz = min(luz, x * x)
                    if luz < .02:
                        break
            v += c * luz
        sal[i] = v / max(t, 1e-6)
    return sal


# ───────────────────────── campos de peinado ─────────────────────────
def _tan(d, n):
    return d - n * (d @ n)


def remolino(c, adelante=0., arriba=0., lado=0.):
    """El pelo crece desde la coronilla hacia fuera; se puede llevar hacia delante, al lado y levantar."""
    W = c.k + v3(0, c.R[1], -.030)

    def f(p, n, s):
        d = _tan(p - W, n)
        d /= np.linalg.norm(d) + 1e-6
        top = ss(.35, .85, n[1])
        return d + v3(lado * top, 0, adelante * top) + n * arriba * (1 - .5 * s)
    return f


def atras(c, arriba=.0, caida=.5, lado=0.):
    """Peinado hacia atrás: por arriba y los lados va hacia la nuca y allí baja."""
    def f(p, n, s):
        tr = ss(.1, -.75, n[2])
        d = _tan(v3(0, 0, -1), n) * (1 - tr) + v3(0, -1, 0) * (tr + caida * ss(.8, .2, n[1]))
        return d + v3(lado * ss(.4, .9, n[1]), 0, 0) + n * arriba
    return f


def raya(c, lado, atr=.30, cara=54, abre=1.):
    """Desde la raya hacia el lado que toca, bordeando la cara."""
    def f(p, n, s):
        top = ss(.30, .85, n[1])
        d = top * v3(lado, -.05, -atr) + (1 - top) * v3(0, -1, -.16)
        an = math.degrees(math.atan2(abs(p[0]), p[2] - c.k[2]))
        k = ss(c.yo + .060, c.yo + .030, p[1]) * ss(cara, cara - 16, an)
        return d + v3(lado * 1.5, 0, -.5) * k * abre
    return f


def _alza(c, o, a0=.0035, a1=.009):
    """Las filas altas cubren a las bajas."""
    t = np.clip((o[1] - (c.yo - .06)) / (c.k[1] + c.R[1] - c.yo + .06), 0, 1)
    return a0 + (a1 - a0) * float(t)


def _tirante(q, o, D, a0=.003, a1=.006, n=12, comba=0.):
    """Pelo tenso sobre el cráneo, de la raíz al punto donde se recoge."""
    c = q.c
    u, w = (o - c.k) / c.R, (D - c.k) / c.R
    ru, rw = np.linalg.norm(u), np.linalg.norm(w)
    u, w = u / ru, w / rw
    an = math.acos(np.clip(u @ w, -.999, .999))
    P = []
    for s in np.linspace(0, 1, n + 1):
        x = (math.sin((1 - s) * an) * u + math.sin(s * an) * w) / math.sin(an)
        P.append(c.k + x * c.R * (ru + (rw - ru) * s) + v3(0, -comba * math.sin(math.pi * s), 0))
    P = np.array(P)
    s = np.linspace(0, 1, n + 1)
    d, N = c.cerca(P)
    h = a0 + (a1 - a0) * s
    k = ss(1.0, .80, s)                        # al final se despega hacia el punto de recogida
    P = P - N * ((d - h) * k)[:, None]
    P += N * (np.maximum(0, h - (d - (d - h) * k)))[:, None]
    return P, N


# ───────────────────────── peinados ─────────────────────────
def rapado(q, ho):
    """Sin malla: el pelo al ras va pintado en la piel."""


def _en(c, A, y=None, fi=None):
    """Punto del cráneo por azimut (grados, con signo) y altura sobre los ojos (m) o ángulo desde lo alto."""
    r = math.radians(A)
    f = math.acos(np.clip((c.yo + y - c.k[1]) / c.R[1], -.95, 1)) if fi is None else math.radians(fi)
    return c.k + c.R * v3(math.sin(f) * math.sin(r), math.cos(f), math.sin(f) * math.cos(r))


def _borde(c, A, mete=0.):
    return _en(c, A, float(c.linea(np.array([abs(A)]))[0]) + mete)


def _arco(c, o, D, h0, h1, hp=0., n=16, pico=.62, sale=2.2):
    """De un punto a otro sobre el cráneo: sale de la piel, hace panza (h1) y despega la punta (hp)."""
    u, w = (o - c.k) / c.R, (D - c.k) / c.R
    ru, rw = np.linalg.norm(u), np.linalg.norm(w)
    u, w = u / ru, w / rw
    an = math.acos(np.clip(u @ w, -.999, .999))
    s = np.linspace(0, 1, n + 1)
    P = np.array([c.k + (math.sin((1 - x) * an) * u + math.sin(x * an) * w) / math.sin(an) * c.R * (ru + (rw - ru) * x) for x in s])
    h = h0 + (h1 - h0) * np.sin(np.pi * np.clip(s ** pico, 0, 1)) + hp * s ** sale
    h[0] = -.0025
    for _ in range(5):
        d, N = c.cerca(P)
        P = P + N * (h - d)[:, None]
    return P, N


def corto(q, ho):
    c, al = q.c, q.al
    q.casco(.0030)
    ji = lambda k: (al.random() - .5) * k
    if not ho:   # muy corto por la nuca, con flequillo largo barrido desde una raya baja
        def puntas(A, l):
            y = np.interp(A, [60, 74, 90, 110, 140, 180], [.022, -.012, -.030, -.036, -.066, -.078])
            r = math.radians(A)
            return v3(l * math.sin(r) * .094, c.yo + y, c.k[2] + math.cos(r) * .100)
        _suelto(q, ho, -.036, puntas, .040, .35, 7, 5)
        return
    # hombre: echado hacia atrás, con volumen en la frente
    for k, (n, sal, L, w) in enumerate(((17, 0., .082, .036), (15, 26., .088, .038), (13, 58., .090, .040), (12, 92., .084, .040), (11, 124., .078, .040))):
        for i in range(n):
            x = -.95 + 1.90 * (i + .5 * (k % 2)) / (n - .5)
            ce = 1 - x * x
            t0 = _nace(c, x)
            if t0 is None:
                continue
            h = np.array([-.0025, .0060 + .012 * ce * (k == 0), .0100 + .008 * ce * (k < 2), .0098 + .004 * ce * (k < 2), .0100 + .003 * al.random()])
            P, M = _peina(c, x + ji(.04), t0 - sal + ji(20) * (k > 0), L * (.78 + .44 * al.random()) * (.72 + .28 * ce), h, ladea=.10 * ce)
            _mecha(q, P, M, w, .0110, 6, suave=2.0, raiz=.35, giro=ji(.4))
    for l in (-1, 1):     # costados y nuca, hacia atrás y abajo
        for y0, n, w, h, gi in ((.030, 10, .036, .0050, 10), (.070, 11, .038, .0068, 14)):
            for i in range(n):
                A0 = 62 if y0 > .05 else 84
                A = A0 + (178 - A0) * (i + .5 * (y0 > .05)) / (n - .5) + ji(4)
                o = _en(c, A * l, max(y0, float(c.linea(np.array([A]))[0]) + .010) + ji(.010))
                D = _borde(c, min(178, A + gi) * l, -.003 + ji(.008)) if y0 < .05 else _en(c, min(178, A + gi) * l, max(.006 - .034 * ss(110, 150, A), float(c.linea(np.array([min(178, A + gi)]))[0])) + ji(.016))
                P, M = _arco(c, o, D, .0015, h, .002)
                _mecha(q, P, M, w, .0080, 5, suave=2.2)


def _nace(c, x):
    """Ángulo (90 frente, 0 arriba, −90 nuca) en que empieza el pelo sobre la línea que cruza el cráneo a la distancia lateral x."""
    y = math.sqrt(1 - x * x)
    for t in np.arange(88., -40., -1.):
        r = math.radians(t)
        p = c.k + c.R * v3(x, y * math.cos(r), y * math.sin(r))
        if c.dentro(p[None])[0] > .002 and not (abs(x) > .86 and p[1] < c.yo + .020):
            return t
    return None


def _peina(c, x, t0, L, h, n=16, ladea=0., libre=0., sube=.5, cae=.2):
    """Mechón echado hacia atrás desde el ángulo t0, a lo largo de L metros y con alturas h repartidas; «libre» metros más vuelan."""
    x = float(np.clip(x, -.97, .97))
    y = math.sqrt(1 - x * x)
    P, t, d = [], math.radians(t0), 0.
    r = lambda t, x: c.k + c.R * v3(x, math.sqrt(1 - x * x) * math.cos(t), math.sqrt(1 - x * x) * math.sin(t))
    paso = L / n
    for k in range(n + 1):
        P.append(r(t, float(np.clip(x + ladea * k / n, -.97, .97))))
        t -= paso / max(.02, np.linalg.norm(c.R * v3(0, y * math.sin(t), y * math.cos(t))))
    P = np.array(P)
    s = np.linspace(0, 1, n + 1)
    H = np.interp(s, np.linspace(0, 1, len(h)), h)
    for _ in range(5):
        d, N = c.cerca(P)
        P = P + N * (H - d)[:, None]
    if libre:
        v = P[-1] - P[-3]
        v /= np.linalg.norm(v)
        v = v + N[-1] * sube
        p, nn, m = P[-1], N[-1], 9
        for k in range(m):
            v = v / np.linalg.norm(v) + v3(0, -1, 0) * cae
            p = p + v / np.linalg.norm(v) * libre / m
            d, e = c.cerca(p)
            if d[0] < .010:
                p = p + e[0] * (.010 - d[0])
            nn = nn * .8 + e[0] * .2
            P, N = np.r_[P, p[None]], np.r_[N, nn[None]]
    return P, N / np.linalg.norm(N, axis=1, keepdims=True)


def _guia(c, o, A, tip, h=(.006, .012), cuello=.0, n=26):
    """Trayectoria de un mechón: de la raíz al ecuador del cráneo por el azimut A y, desde ahí, cae hasta la punta «tip»."""
    r = math.radians(A)
    u = (o - c.k) / c.R
    ru = np.linalg.norm(u)
    u = u / ru
    w = v3(math.sin(r), -.10, math.cos(r))
    w /= np.linalg.norm(w)
    an = math.acos(np.clip(u @ w, -.999, .999))
    m = max(4, int(n * .45))
    P = [c.k + (math.sin((1 - s) * an) * u + math.sin(s * an) * w) / max(1e-3, math.sin(an)) * c.R * (ru + (1.03 - ru) * s) for s in np.linspace(0, 1, m)]
    tip = np.asarray(tip, float)
    e = P[-1]
    y1 = c.yo - .125                                                   # altura del cuello
    if tip[1] < y1 - .04:
        k = .55 + .42 * ss(78, 92, abs(A))
        me = v3(e[0] * (1 - k) + tip[0] * k * .9, y1, e[2] * (1 - k) + tip[2] * k) * [1 - cuello, 1, 1]
        cp = curvada([e, (e + me) / 2 + v3(e[0] * .10, .01, (e[2] - c.k[2]) * .10), me, me * .45 + tip * .55 + v3(0, 0, 0), tip], 6)
    else:
        cp = curvada([e, e * .5 + tip * .5 + v3(e[0] * .10, 0, (e[2] - c.k[2]) * .10), tip], 7)
    P = np.array(P + list(cp[1:]))
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = L / L[-1]
    hh = h[0] + (h[1] - h[0]) * ss(0, .35, s) + .006 * np.exp(-((L - .055) / .035) ** 2)      # algo de volumen junto a la raya
    if len(P) > 12:                                                    # sin quiebros: mucho suavizado de la sien hacia abajo
        w_ = np.minimum(1, np.arange(len(P)) / 6)[1:-1, None] * .5
        for _ in range(9):
            P[1:-1] = P[1:-1] * (1 - w_) + (P[:-2] + P[2:]) * .5 * w_
    for it in range(4):
        d, N = c.cerca(P)
        craneo = ss(c.yo + .005, c.yo + .055, P[:, 1])                 # sobre el cráneo, a la altura justa; por debajo solo se aparta
        dd = np.where(d < hh, hh - d, -(d - hh) * craneo)
        dd[0] = -.002 - d[0]
        P = P + N * dd[:, None]
        if it < 3:                                                     # suaviza sin mover raíz ni punta
            P[1:-1] = P[1:-1] * .6 + (P[:-2] + P[2:]) * .2
    ej = P - np.stack([np.zeros(len(P)), P[:, 1], np.full(len(P), c.k[2] - .01)], 1)
    ej /= np.linalg.norm(ej, axis=1, keepdims=True) + 1e-9
    k = ss(c.yo + .01, c.yo - .05, P[:, 1])[:, None]
    M = N * (1 - k) + ej * k
    return P, M / np.linalg.norm(M, axis=1, keepdims=True)


def _mecha(q, P, M, ancho, grosor, n, onda=0., suave=2.6, raiz=.40, cerrada=False, giro=0., punta=0.):
    """Mechón sobre una guía ya trazada."""
    al = q.al
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    # más puntos donde más se curva
    t = np.diff(P, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    g = np.r_[0, np.arccos(np.clip((t[1:] * t[:-1]).sum(1), -1, 1)), 0]
    W = np.r_[0, np.cumsum(np.diff(L) + .055 * (g[1:] + g[:-1]) / 2)]
    s = np.interp(np.linspace(0, 1, n + 1) * W[-1], W, L) / L[-1]
    Q = np.stack([np.interp(s * L[-1], L, P[:, k]) for k in range(3)], 1)
    N = np.stack([np.interp(s * L[-1], L, M[:, k]) for k in range(3)], 1)
    if onda:
        t = np.gradient(Q, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
        b = np.cross(t, N)
        f = al.random() * 6.28
        x = s * L[-1]
        k = ss(.03, .14, x)
        Q = Q + b * (onda * .0075 * k * np.sin(f + x * 34))[:, None] + N * (onda * .0035 * k * np.cos(f * 1.7 + x * 34))[:, None]
        N = N + b * (giro + .30 * onda * k * np.cos(f + x * 34))[:, None]
    pe = (raiz + (1 - raiz) * ss(0, .25, s)) * (1 - (1 - punta) * ss(.55, 1.0, s) ** (1.6 / suave))
    pe = np.maximum(pe, .02)
    su = np.clip((s * L[-1] - .10) * 3.2, 0, 1) * ss(c_y(q) + .02, c_y(q) - .06, Q[:, 1])
    q.cinta(Q, N, ancho * pe, grosor * np.maximum(pe, .15), abierta=not cerrada, suelta=su)


def c_y(q):
    return q.c.yo


def _suelto(q, ho, xr, puntas, pelo_ancho, onda, nseg, cap2, rizo=0.):
    """Pelo suelto con raya: capa interior, capa principal y mechones de encima. puntas(A, lado) → extremo."""
    c, al = q.c, q.al
    ra = [c.pon(v3(xr, c.k[1] + math.cos(math.radians(g)) * c.R[1], c.k[2] + math.sin(math.radians(g)) * c.R[2]), 0, 8)[0] for g in np.linspace(68, -80, 24)]
    ra = np.array(ra)
    for l in (-1, 1):
        # interior: tapa el cuello y da cuerpo
        for i, A in enumerate(np.linspace(80, 172, cap2)):
            r = math.radians(A * l)
            o = c.pon(c.k + v3(math.sin(r) * .1, -.004, math.cos(r) * .1), 0, 6)[0]
            t = puntas(A, l)
            t = v3(t[0] * .86, t[1] + .030 + .02 * al.random(), t[2] * .90 + c.k[2] * .10)
            P, M = _guia(c, o, A * l, t, (.003, .006), .12)
            _mecha(q, P, M, pelo_ancho * 1.15, .010, max(5, nseg - 3), onda * .6, 3.4)
        # principal: de la raya hacia abajo
        N = 12
        for i in np.argsort([-(abs(k - 8)) for k in range(N)], kind='stable'):
            t_ = i / (N - 1)
            A = 61 + 117 * t_ + (al.random() - .5) * 4
            j = min(23, max(0, t_ ** .8 * 21 + (al.random() - .5)))
            o = ra[int(j)] * (1 - j % 1) + ra[min(23, int(j) + 1)] * (j % 1) + v3(l * .003, 0, 0)
            o = c.pon(o)[0]
            t = puntas(A, l) + v3((al.random() - .5) * .012, (al.random() - .5) * .035, (al.random() - .5) * .010)
            fr = ss(.22, 0, t_)
            P, M = _guia(c, o, A * l, t, (.0100 + .008 * fr, .0135 + .003 * al.random()))
            _mecha(q, P, M, pelo_ancho * (1.10 - .16 * fr), .0140, nseg, onda, 3.6)
        # encima: mechones finos que rompen la silueta
        for i in range(6):
            A = 64 + 112 * (i + .2 + .6 * al.random()) / 6
            j = ((A - 61) / 117) ** .8 * 21
            o = c.pon(ra[int(min(23, j))] + v3(l * .006, 0, 0))[0]
            t = puntas(A, l) * [1.06, 1, 1] + v3(0, .03 - .07 * al.random(), 0)
            P, M = _guia(c, o, A * l, t, (.012, .0165))
            _mecha(q, P, M, pelo_ancho * .55, .010, nseg, onda * 1.3, 2.4, .4)


def melena(q, ho):
    """A la altura de la mandíbula o los hombros, con raya al lado."""
    c = q.c
    q.casco(.0040)
    y = c.yo - (.120 if ho else .135)

    def puntas(A, l):
        r = math.radians(A)
        s_ = ss(60, 100, A)
        return v3(l * math.sin(r) * (.084 + .004 * s_), y + .018 * ss(120, 175, A) + .012 * ss(75, 60, A), c.k[2] + math.cos(r) * .094 - .010 * s_)
    _suelto(q, ho, .024, puntas, .040, .55, 8, 7)


def largo(q, ho):
    """Hasta media espalda, con ondas; parte cae por delante de los hombros."""
    c = q.c
    q.casco(.0040)
    y = c.yo - (.330 if ho else .390)

    def puntas(A, l):
        de = float(A < 85)                       # estos caen por delante del hombro
        x = np.interp(A, [60, 84, 86, 100, 120, 150, 180], [.074, .088, .100, .096, .084, .048, .010])
        z = np.interp(A, [60, 84, 86, 100, 120, 150, 180], [.092, .080, -.128, -.140, -.146, -.150, -.152])
        return v3(l * x, y + .060 * de, c.k[2] + z)
    _suelto(q, ho, -.004 if ho else .016, puntas, .042, 1.0, 11, 7)


def _cola(q, D, v0, n, largo_, ancho, grosor, radio=.010, onda=.9):
    al = q.al
    for i in range(n):
        f = i * 2.39996
        r = radio * math.sqrt((i + .5) / n)
        o = D + v3(math.cos(f) * r, math.sin(f) * r, 0)
        v = np.asarray(v0) + v3(math.cos(f) * .45, math.sin(f) * .40, 0)
        P, M = [o], [np.array([math.cos(f) * .6, math.sin(f) * .6 + .5, -.7])]
        v = v / np.linalg.norm(v)
        p, L, fase, m = o.copy(), largo_ * (.86 + .2 * al.random()), al.random() * 6.3, 20
        for k in range(m):
            s = (k + 1) / m
            v = v * .80 + v3(0, -1, 0) * .24
            v /= np.linalg.norm(v)
            p = p + v * L / m
            d, N = q.c.cerca(p)
            if d[0] < .022:
                p = p + N[0] * (.022 - d[0]) * .8
            p = p + v3(1, 0, 0) * onda * math.cos(fase + s * 8) * L / m * .32 * min(1, s * 2)
            w = M[-1] * .8 + v3(math.cos(f) * .5, .1, -.6) * .2
            P.append(p)
            M.append(w / np.linalg.norm(w))
        i_ = np.linspace(0, m, 10)
        P, M = np.array(P), np.array(M)
        P = np.stack([np.interp(i_, np.arange(m + 1), P[:, k]) for k in range(3)], 1)
        M = np.stack([np.interp(i_, np.arange(m + 1), M[:, k]) for k in range(3)], 1)
        s = np.linspace(0, 1, 10)
        pe = (.55 + .45 * ss(0, .25, s)) * (1 - ss(.45, 1, s) ** .8)
        q.cinta(P, M, ancho * pe, grosor * np.maximum(pe, .12), suelta=np.clip(s * 1.1, 0, 1))


def _recogido(q, D, zona=None, n1=34, n2=26, ancho=.036, h=.0075):
    """Todo el pelo tenso hacia el punto D."""
    c, al = q.c, q.al

    def tira(o, a0, a1, g):
        an = c.ang(o[None])[0]
        # desde la frente no cruza la sien: sube antes de ir hacia atrás
        P, N = _tirante(q, o, D, a0, a1, 14, comba=-.050 * ss(88, 20, an) * ss(c.k[1] + .02, c.k[1] - .10, D[1]))
        P[0] -= N[0] * (a0 + .0022)
        _mecha(q, P, N, ancho * (.92 + .2 * al.random()), g, 6, suave=6., raiz=.52, punta=.42)
    for an in np.linspace(-178, 178, n1):
        an += (al.random() - .5) * 4
        y = float(c.linea(np.array([abs(an)]))[0])
        if 64 < abs(an) < 108:                     # patilla y oreja: arranca por encima
            y = max(y, .020 * c.e)
        o = c.pon(_en(c, an, y + .001), 0, 6)[0]
        if zona is None or zona(o):
            tira(o, .0020, h, .0085)
    for o in q.raices(n2, (lambda S: np.array([zona(p) for p in S])) if zona is not None else None, .020, 6):
        if np.linalg.norm(o - D) > .040:
            tira(o, .0040, h + .0025, .0095)


def coleta(q, ho):
    c = q.c
    q.casco(.0026)
    D = c.k + v3(0, .040 if ho else .058, -c.R[2] - .006)
    _recogido(q, D)
    _cola(q, D + v3(0, .002, -.010), v3(0, .45, -1), 13, .27 if ho else .36, .036, .016)
    q.anilla(D + v3(0, .003, -.010), v3(0, .35, -1), .0155, .020)
    if not ho:
        _sueltos(q)


def _sueltos(q, y=-.070):
    """Dos mechones finos escapan del recogido y enmarcan la cara."""
    c, al = q.c, q.al
    for l in (-1, 1):
        for a0, A, dy, w in ((47, 64, 0., .014), (53, 69, .022, .010)):
            r = math.radians(A)
            t = v3(l * math.sin(r) * .072, c.yo + y + dy, c.k[2] + math.cos(r) * .088)
            P, M = _guia(c, _borde(c, a0 * l, .002), A * l, t, (.0035, .0045))
            _mecha(q, P, M, w, .006, 8, 1.1, 2.4)


def salvaje(q, ho):
    """Melena de guerrero: echada atrás, revuelta y en punta."""
    c, al = q.c, q.al
    q.casco(.0040)
    e = 1. if ho else 1.15
    ji = lambda x: (al.random() - .5) * x
    #        n  desde   sobre el cráneo  libre  altura  sube  cae  ancho
    filas = ((8, 118., .050, .120, .010, .10, .55, .042),
             (9, 88., .085, .135, .012, .20, .42, .044),
             (12, 58., .100, .105, .014, .45, .26, .044),
             (13, 28., .100, .090, .017, .60, .14, .042),
             (15, 0., .105, .070, .019, .75, .06, .040))
    for k, (n, sal, L, lib, h, su, ca, w) in enumerate(filas):
        for i in range(n):
            x = (-.93 + 1.86 * (i + .5 * (k % 2)) / (n - .5)) * (1. if k > 1 else .86)
            ce = 1 - x * x
            t0 = _nace(c, x)
            if t0 is None:
                continue
            a = np.array([-.0025, .55 * h, h, h, h * 1.1]) * (.55 + .45 * ce)
            P, M = _peina(c, x + ji(.05), t0 - sal + ji(9) * (sal > 0), L * (.85 + .3 * al.random()) * (.70 + .30 * ce), a, ladea=ji(.22),
                          libre=lib * e * (.65 + .7 * al.random()), sube=su * (.5 + al.random()), cae=ca * (.7 + .6 * al.random()) + .22 * (1 - ce))
            _mecha(q, P, M, w, .0140, 8 if k > 1 else 7, .4, 1.9, giro=ji(.6))


def cresta(q, ho):
    """Cresta: costados rapados y una franja erizada de la frente a la nuca."""
    c, al = q.c, q.al
    # recorrido sobre el cráneo por el plano medio
    an = np.radians(np.linspace(62, -112, 18))   # 90 = cara, 0 = arriba, −90 = nuca
    M = c.pon(np.stack([np.zeros(18), c.k[1] + np.cos(an) * c.R[1], c.k[2] + np.sin(an) * c.R[2]], 1), .0, 8)
    for j, (x, ka) in enumerate(((-.017, .80), (.017, .80), (0., 1.))):
        for i, o0 in enumerate(M):
            t = i / 17
            o = c.pon(o0 + v3(x, 0, (j == 2) * -.004), -.002, 5)[0]
            d, N = c.cerca(o)
            n = N[0]
            L = np.interp(t, [0, .12, .4, .7, 1], [.070, .100, .112, .090, .052]) * ka * (.90 + .22 * al.random()) * (1. if ho else 1.12)
            tg = _tan(v3(0, -.4 * t, -1), n)
            tg /= np.linalg.norm(tg) + 1e-9
            v = n + tg * (.30 + .25 * t) + v3(x * 9, 0, 0) + v3((al.random() - .5) * .16, 0, 0)
            p, Q = o.copy(), [o]
            for k in range(6):
                v = v / np.linalg.norm(v)
                p = p + v * L / 6
                v = v + tg * .15 + v3(-x * 2.0, 0, 0)
                Q.append(p)
            Q = np.array(Q)
            s = np.linspace(0, 1, 7)
            la = v3(math.copysign(1, x), 0, 0) if x else (_tan(v3(0, .3, 1), n) if i < 9 else -tg)   # los de los lados, planos; el central, de frente
            pe = (.80 + .20 * ss(0, .3, s)) * (1 - ss(.40, 1, s) ** .95)
            q.cinta(Q, np.tile(la, (7, 1)), (.044 if x else .050) * pe, .020 * np.maximum(pe, .1), suelta=s * .25)


def trenzas(q, ho):
    c, al = q.c, q.al
    if ho:   # vikingo: costados rapados, trenza gruesa atrás y dos finas en las sienes
        D = c.k + v3(0, .046, -c.R[2] - .004)
        ar = lambda o: abs(o[0]) < .056 and o[1] > c.yo + .035
        _recogido(q, D, ar, 44, 22, .034)
        T = D + v3(0, 0, -.006)
        P = [T, T + v3(0, -.030, -.020), T + v3(0, -.090, -.022), T + v3(0, -.150, -.010), T + v3(0, -.22, -.018), T + v3(0, -.29, -.024)]
        M = [v3(0, .6, -1), v3(0, .2, -1), v3(0, 0, -1), v3(0, 0, -1), v3(0, 0, -1), v3(0, 0, -1)]
        f, t, m = q.trenza(P, M, .024, .013, 6.5)
        q.anilla(D + v3(0, .0, -.006), v3(0, .1, -1), .018, .018, oro=True)
        q.anilla(f, t, .0125, .018, oro=True)
        _punta(q, f, t, m, .045, .020)
        for l in (-1, 1):
            o = c.pon(v3(l * .078, c.yo + .040, c.k[2] + .036), .004)[0]
            oj = c.oreja * [l, 1, 1]
            P = [o, c.pon(v3(l * .1, c.yo + .012, c.k[2] - .032), .008)[0], oj + v3(l * .008, -.045, -.026), oj + v3(l * .006, -.095, -.018), oj + v3(l * .012, -.150, -.004)]
            f, t, m = q.trenza(P, [v3(l, .2, 0)] * 5, .0095, .0065, 9, col=3)
            q.anilla(f, t, .0075, .014, oro=True)
            _punta(q, f, t, m, .028, .011)
        return
    q.casco(.0030)
    # raya al medio; cada mitad se recoge tras la oreja y baja trenzada por delante del hombro
    for l in (-1, 1):
        D = c.oreja * [l, 1, 1] + v3(l * .004, -.034, -.034)
        mia = lambda o: o[0] * l > .0015
        _recogido(q, D, mia, 34, 26, .036)
        # la raya
        for z in np.linspace(.086, -.085, 11):
            o = c.pon(v3(l * .0025, c.k[1] + .14, c.k[2] + z), 0, 6)[0]
            P, N = _tirante(q, o, D, .0030, .0110, 14, comba=-.030 * ss(-.02, .06, z))
            P[0] -= N[0] * .005
            _mecha(q, P, N, .034, .0100, 6, suave=6., raiz=.40, punta=.42)
        P = [D, D + v3(l * .008, -.035, .004), D + v3(l * .012, -.080, .030), D + v3(l * .006, -.140, .078), D + v3(-l * .004, -.215, .100), D + v3(-l * .008, -.300, .104)]
        P = np.array(P)
        P[2:] = c.pon(P[2:], .030, 3) * .5 + P[2:] * .5
        M = [v3(l, .1, -.2), v3(l, 0, 0), v3(l * .9, 0, .4), v3(l * .5, .1, .9), v3(l * .3, 0, 1), v3(l * .2, 0, 1)]
        f, t, m = q.trenza(P, M, .0205, .0125, 7.5)
        q.anilla(D + v3(l * .001, -.004, 0), v3(l * .1, -1, .05), .0165, .012)
        q.anilla(f, t, .0125, .016, oro=True)
        _punta(q, f, t, m, .045, .020)
    _sueltos(q, -.050)


def _punta(q, p, t, m, L, w):
    """Pincel suelto al final de una trenza."""
    b = np.cross(t, m)
    for k in range(4):
        f = k * np.pi / 2 + .4
        d = b * math.cos(f) + m * math.sin(f)
        s = np.linspace(0, 1, 5)
        P = p + t * (s * L)[:, None] + d * (w * .32 * np.sin(s * 2.6))[:, None]
        pe = (.65 + .35 * ss(0, .3, s)) * (1 - ss(.35, 1, s))
        q.cinta(P, np.tile(d, (5, 1)), w * pe * 1.25, w * .7 * np.maximum(pe, .1), suelta=np.full(5, .8), v=(.45, 1))


def mono(q, ho):
    c, al = q.c, q.al
    q.casco(.0026)
    B = c.k + (v3(0, .056, -c.R[2] - .010) if ho else v3(0, .076, -c.R[2] * .86 - .012))
    w = v3(0, .42, -1) if ho else v3(0, .85, -1)
    w /= np.linalg.norm(w)
    r = .0300 if ho else .0370
    _recogido(q, B - w * r * .55)
    u = np.cross(w, v3(1, 0, 0))
    u /= np.linalg.norm(u)
    v = np.cross(w, u)
    # ovillo: mechones que suben en espiral hasta el centro
    for k in range(5):
        s = np.linspace(0, 1, 12)
        th = k * 2 * np.pi / 5 + s * 3.9
        ph = -.55 + s * 1.75
        R = r * (1 + .06 * np.sin(s * 7 + k))
        n = np.cos(ph)[:, None] * (np.cos(th)[:, None] * u + np.sin(th)[:, None] * v) + np.sin(ph)[:, None] * w
        an = .031 * (r / .034) * (.55 + .45 * ss(0, .2, s)) * (1 - .62 * ss(.55, 1, s))
        q.cinta(B + n * R[:, None], n, an, .013 * (r / .034))
    q.anilla(B - w * r * .62, w, r * .66, .010)
    if not ho:
        _sueltos(q)
        for x, L in ((-.03, .05), (.012, .06), (.036, .045)):
            o = c.pon(v3(x, c.yo - .055, c.k[2] - .10))[0]
            q.mechon(o, lambda p, n, s: v3(x * 4, -1, -.1), L, .013, .006, 5, alza=.004, g=.5, onda=1.)


ESTILOS = [rapado, corto, melena, coleta, salvaje, cresta, trenzas, mono, largo]


# ───────────────────────── barbas ─────────────────────────
def _zona_barba(c, an):
    """Altura superior de la barba (m) según el ángulo, como la barba incipiente pintada."""
    from cabezas import marcas
    K = marcas(c.a)
    nb, bar, (cx, cy) = K['nariz'], K['barbilla'], K['com']
    return np.interp(an, [0, 14, 22, 34, 60, 78, 92], [nb - 9, nb - 9, cy + 1, cy - 3, cy + 14, -6, 4]) * .001 * c.e, K


def _frente(c, x, y):
    """Punto de la piel de la cara a la altura y, saliendo desde dentro (no se engancha en la punta de la nariz)."""
    z = np.arange(.04, .17, .0005)
    P = np.stack([np.full(len(z), x), np.full(len(z), y), c.a.cc[2] - .02 + z], 1)
    d = c.cerca(P)[0]
    return P[int(np.argmax(d > 0))]


def _baja_piel(c, p, L, n):
    """Recorrido de longitud L por la piel, hacia abajo y bajo la mandíbula."""
    P = [p]
    for _ in range(n):
        d, N = c.cerca(p)
        t = _tan(v3(0, -1, -.35), N[0])
        p = c.pon(p + t / (np.linalg.norm(t) + 1e-9) * L / n, 0, 3)[0]
        P.append(p)
    return np.array(P)


def barba(q, h):
    c, al = q.c, q.al
    _, K = _zona_barba(c, 0)
    k = .001 * c.e
    nb, bar, (cx, cy), yb = K['nariz'] * k, K['barbilla'] * k, K['com'], K['boca'][0][1] * k
    cx, cy = cx * k, cy * k
    zc = c.a.cc[2] - .02
    ji = lambda x: (al.random() - .5) * x
    # volumen continuo de la patilla a la barbilla, con un borde superior irregular
    na, nt = 34, 7
    TOPE = 71.
    an = np.linspace(-TOPE, TOPE, na + 1)
    G = np.zeros((na + 1, nt + 1, 3))
    grueso = [.0065, .0125, .0125][h]
    for i, A in enumerate(an):
        a = abs(A)
        y = np.interp(a, [0, 7, 13, 19, 25, 34, 46, 56, 64, 71], [yb - .0165 * c.e, yb - .0160 * c.e, yb - .0125 * c.e, cy - .0035, cy + .001, cy - .002, cy + .006, cy + .020, cy + .046, -.006]) + ji(.0025)
        r = math.radians(A)
        o = v3(math.sin(r) * .12, c.yo + y, zc + math.cos(r) * .14)
        for _ in range(6):
            o = c.pon(o, 0, 2)[0]
            rr = math.hypot(o[0], o[2] - zc)
            o = v3(math.sin(r) * rr, c.yo + y, zc + math.cos(r) * rr)
        fo = np.interp(a, [0, 25, 40, 52, 62, 71], [bar - .014, bar - .012, bar - .002, bar + .018, bar + .040, bar + .056])   # sigue la mandíbula
        L = max(.012, y - fo) * 1.08 + ji(.005)
        P = _baja_piel(c, o, L, nt)
        t = np.linspace(0, 1, nt + 1)
        hh = grueso * (.42 + .58 * ss(66, 20, a)) * ss(0, .42, t) * (1 - .55 * ss(.80, 1, t)) - .0016 * (t == 0)
        d, N = c.cerca(P)
        G[i] = P + N * hh[:, None]
    m = nt + 1
    kk = np.arange(na + 1) % (2 * COLS)
    kk = np.where(kk > COLS, 2 * COLS - kk, kk)
    U = np.stack([np.repeat((.02 + kk * .96) * ANCHO / LADO, m), np.tile(.08 + .62 * np.linspace(0, 1, m), na + 1)], 1)
    n_ = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))
    n_ /= np.linalg.norm(n_, axis=2, keepdims=True) + 1e-9
    fu = G - v3(0, 0, zc)
    fu[..., 1] = 0
    n_ *= np.sign((n_ * fu).sum(2, keepdims=True).mean())
    i, j = np.meshgrid(np.arange(na), np.arange(nt), indexing='ij')
    i = (i * m + j).ravel()
    T = np.concatenate([np.stack([i, i + m, i + m + 1], 1), np.stack([i, i + m + 1, i + 1], 1)])
    V, N = G.reshape(-1, 3), n_.reshape(-1, 3)
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if (f * N[T].mean(1)).sum() < 0:
        T = T[:, ::-1]
    C = np.zeros((len(V), 4))
    C[:, 0] = 1
    q._suma(V, T, U, C, N)
    col = lambda A: G[int(round((np.clip(A, -TOPE, TOPE) + TOPE) / (2 * TOPE) * na))]

    def cuelga(A, s0, L, w, g, n, h0, sale, junta=.55):
        """Mechón que nace en el volumen de la barba (columna A, altura s0) y cae hacia el centro."""
        cc = col(A)
        o = cc[int(round(s0 * nt))]
        d, N = c.cerca(o)
        p, v, P, M = o - N[0] * .004, N[0] * .5 + v3(0, -.8, .15), [], []
        for z in range(13):
            P.append(p)
            fr = v3(p[0], 0, p[2] - zc)
            M.append(fr / np.linalg.norm(fr) * .8 + v3(0, .25, .2))
            s = z / 12
            v = v / np.linalg.norm(v) * .62 + v3(-p[0] * junta * 14 * s, -1, sale * (1 - s)) * .38
            p = p + v / np.linalg.norm(v) * L / 12
            d, N = c.cerca(p)
            if d[0] < h0:
                p = p + N[0] * (h0 - d[0]) * .8
        M = np.array(M)
        _mecha(q, np.array(P), M / np.linalg.norm(M, axis=1, keepdims=True), w, g, n, .4, 2.0, raiz=.55, giro=ji(.4))
    if h == 0:       # corta: mechoncitos pegados en tres filas
        for s0, n, L, h0 in ((.60, 17, .028, .0050), (.36, 18, .031, .0078), (.14, 17, .030, .0080)):
            for A in np.linspace(-64, 64, n):
                a = abs(A)
                cuelga(A + ji(5), s0 + ji(.10), L * (.62 + .38 * ss(64, 25, a)) * (.80 + .4 * al.random()), .0165 * (.75 + .25 * ss(64, 30, a)), .0046, 4, h0 * (.45 + .55 * ss(66, 20, a)), .08, .12)
    else:
        for s0, n, ab, L0, L1, w, g, h0, sale in ((.60, 15, 62, .026, .046, .029, .0105, .0095, .18), (.36, 13, 56, .032, .056, .029, .0115, .0130, .26), (.12, 9, 36, .050, .046, .026, .0105, .0150, .34)):
            for A in np.linspace(-ab, ab, n):
                a = abs(A)
                cuelga(A + ji(4), s0, (L0 + L1 * ss(ab + 2, 5, a)) * (.88 + .24 * al.random()), w * (.72 + .28 * ss(62, 35, a)), g, 6, h0 * (.45 + .55 * ss(66, 20, a)), sale * ss(75, 30, a), .55 + .6 * ss(35, 62, a))
    # bigote, pegado al labio
    for l in (-1, 1):
        for i, (x, L, w) in enumerate(((.0030, .034 + .020 * (h > 0), .0125), (.0095, .031 + .020 * (h > 0), .0125), (.0165, .026 + .016 * (h > 0), .0110))):
            o = _frente(c, l * x, c.yo + nb - (.0075 + .0012 * i) * c.e)
            bi = lambda p, n, s: v3(l * (1.25 - .9 * s), -.34 - 1.1 * s * (1 if h else .8), -.10)
            q.mechon(o, bi, L, w, .0075, 5, alza=lambda s: .0030 + .0045 * s, sube=.0008, g=0, inercia=.45, suave=1.8, v0=v3(l, -.35, .1), raiz=.45)
    # mosca bajo el labio
    for x in (-.0045, .0045, 0):
        o = _frente(c, x, c.yo + yb - .0130 * c.e)
        q.mechon(o, lambda p, n, s: v3(0, -1, .1), .020, .011, .005, 4, alza=.0040, g=0, raiz=.6)
    if h == 2:       # trenza en la barbilla con anillas
        o = c.pon(v3(0, c.yo + bar + .010, c.a.cc[2] + .12), .017, 6)[0]
        P = [o, o + v3(0, -.030, .008), o + v3(0, -.070, .008), o + v3(0, -.120, .000), o + v3(0, -.165, -.006)]
        f, t, m = q.trenza(P, [v3(0, .3, 1), v3(0, .1, 1), v3(0, 0, 1), v3(0, 0, 1), v3(0, 0, 1)], .0150, .0095, 5.5, col=1)
        q.anilla(o + v3(0, -.060, .008), v3(0, -1, -.05), .0150, .012, oro=True)
        q.anilla(f, t, .0100, .013, oro=True)
        _punta(q, f, t, m, .032, .016)


def genera(sexo, h):
    """Peinado h (0–8) del sexo dado, o barba (20–22)."""
    q = Pelo(1 if h >= 20 else sexo, 7 + h)
    if h >= 20:
        barba(q, h - 20)
        m = q.modelo(f'barba{h - 20}')
    else:
        ESTILOS[h](q, sexo == 1)
        if not q.V:
            return None, q.c.a
        m = q.modelo(f'pelo{sexo}{h}')
    return m, q.c.a
