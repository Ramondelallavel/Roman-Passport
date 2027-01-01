"""Motor de animación: recorta, mezcla, refleja y retoca clips, y crea movimientos por programa.

Cada biblioteca sirve a todos los modelos de un mismo esqueleto. Un clip guarda giros locales por hueso, el
desplazamiento de la cadera y dos marcas: `car` (fin del gesto de preparación) e `imp` (instante del golpe).
"""
import json, os
import numpy as np
from numba import njit
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as Ro
from gltf import Lector, mat_trs

AQUI = os.path.dirname(os.path.abspath(__file__))
RIGS = os.path.dirname(os.path.abspath(__file__)) + '/fuentes/rigs'
SAL = f'{AQUI}/salida/anim'
FPS = 30


# ───────────────────────── cuaterniones (x, y, z, w) ─────────────────────────
def qm(a, b):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    x1, y1, z1, w1 = np.moveaxis(a, -1, 0)
    x2, y2, z2, w2 = np.moveaxis(b, -1, 0)
    return np.stack([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2], -1)


def qi(q):
    return np.asarray(q) * [-1, -1, -1, 1]


def qn(q):
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def qv(q, v):
    q, v = np.broadcast_arrays(np.asarray(q, float), np.concatenate([np.asarray(v, float), np.zeros((*np.shape(v)[:-1], 1))], -1))
    return qm(qm(q, v), qi(q))[..., :3]


def qs(a, b, t):
    t = np.asarray(t, float)[..., None]
    a, b, t = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float), t)
    t = t[..., :1]
    d = (a * b).sum(-1, keepdims=True)
    b = np.where(d < 0, -b, b)
    o = np.arccos(np.clip(np.abs(d), 0, 1))
    s = np.sin(o)
    f = s < 1e-5
    s = np.where(f, 1, s)
    return qn(np.where(f, a * (1 - t) + b * t, (np.sin((1 - t) * o) * a + np.sin(t * o) * b) / s))


def qe(x, y, z):
    """Giro en grados sobre los ejes del modelo: X izquierda (+ = agachar), Y arriba (+ = hacia la izquierda), Z frente."""
    x, y, z = np.broadcast_arrays(*(np.radians(np.asarray(c, float)) / 2 for c in (x, y, z)))
    o = np.zeros_like(x)
    X, Y, Z = (np.stack(c, -1) for c in ((np.sin(x), o, o, np.cos(x)), (o, np.sin(y), o, np.cos(y)), (o, o, np.sin(z), np.cos(z))))
    return qm(Y, qm(X, Z))


def mq(M):
    return Ro.from_matrix(M).as_quat()


def qentre(a, b):
    """Giro mínimo que lleva el vector a sobre b."""
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    a, b = a / np.linalg.norm(a, axis=-1, keepdims=True), b / np.linalg.norm(b, axis=-1, keepdims=True)
    c = np.cross(a, b)
    return qn(np.concatenate([c, 1 + (a * b).sum(-1, keepdims=True) + 1e-9], -1))


# ───────────────────────── funciones de tiempo ─────────────────────────
def K(*p):
    """Curva suave por puntos (u, valor)."""
    u, v = np.array(p, float).T
    if len(u) == 1:
        return lambda t: np.full_like(np.asarray(t, float), v[0])
    f = PchipInterpolator(u, v)
    return lambda t: f(np.clip(t, u[0], u[-1]))


def S(amp=1., f=1, fase=0., base=0.):
    """Onda senoidal; con f entero el ciclo cierra."""
    return lambda t: base + amp * np.sin(2 * np.pi * (f * np.asarray(t, float) + fase))


# ───────────────────────── esqueletos ─────────────────────────
class Esq:
    def __init__(s, nombre, h, p, G, clips=None):
        s.nombre, s.h, s.p, s.G, s.d = nombre, list(h), np.asarray(p), G, clips
        s.i = {n: k for k, n in enumerate(s.h)}
        s.n = len(s.h)
        s.q = mq(G[:, :3, :3])
        L = np.array([np.linalg.inv(G[q]) @ G[k] if q >= 0 else G[k] for k, q in enumerate(s.p)])
        s.ql, s.tl = mq(L[:, :3, :3]), L[:, :3, 3]
        s.mov = 'head' if nombre == 'snake' else next(x for x in ('pelvis', 'hips', 'raiz', 'root') if x in s.i)
        q = s.p[s.i[s.mov]]
        s.qp = s.q[q] if q >= 0 else np.array([0, 0, 0, 1.])  # ejes del padre del hueso que se desplaza
        s.de = None

    @classmethod
    def fuente(c, nombre):
        d = np.load(f'{RIGS}/{nombre}.npz')
        return c(nombre, [str(x) for x in d['huesos']], d['padre'], d['G'], d)

    @classmethod
    def modelo(c, ruta, nombre):
        g = Lector(ruta)
        n, js = g.j['nodes'], g.j['skins'][0]['joints']
        pa = {h: i for i, x in enumerate(n) for h in x.get('children', [])}
        h, p, G = [], [], []
        for j in js:
            q = js.index(pa[j]) if pa.get(j) in js else -1
            l = mat_trs(n[j].get('translation', [0, 0, 0]), n[j].get('rotation', [0, 0, 0, 1]), [1, 1, 1])
            h.append(n[j]['name'])
            p.append(q)
            G.append(G[q] @ l if q >= 0 else l)
        return c(nombre, h, p, np.array(G))

    def hereda(s, f):
        """Usa los clips de otro esqueleto en los huesos que comparten nombre; el resto queda en reposo."""
        s.d, s.de = f.d, f
        return s

    def _trae(s, R, P):
        if s.de is None:
            return R, P
        o = np.repeat(s.ql[None], len(R), 0)
        for h, k in s.i.items():
            if h in s.de.i:
                o[:, k] = R[:, s.de.i[h]]
        return o, P * (s.G[s.i[s.mov], 1, 3] / s.de.G[s.de.i[s.mov], 1, 3])

    def globales(s, R, P):
        """Giros y posiciones globales de cada hueso en cada fotograma."""
        Q, X = np.zeros((len(R), s.n, 4)), np.zeros((len(R), s.n, 3))
        for k, p in enumerate(s.p):
            t = P if s.h[k] == s.mov else np.broadcast_to(s.tl[k], (len(R), 3))
            if p < 0:
                Q[:, k], X[:, k] = R[:, k], t
            else:
                Q[:, k], X[:, k] = qm(Q[:, p], R[:, k]), X[:, p] + qv(Q[:, p], t)
        return Q, X

    # ── orígenes ──
    def clip(s, nombre, a=0, b=None, v=1.):
        """Tramo [a, b] (fotogramas) de un clip de origen, a velocidad v."""
        R, T = s.d['r:' + nombre].astype(float), s.d['t:' + nombre].astype(float)
        b = len(R) - 1 if b is None else min(b, len(R) - 1)
        R, P = s._trae(R, T[:, (s.de or s).i[s.mov]])
        n = max(2, int(round((b - a) / v)) + 1)
        f = np.linspace(a, b, n)
        i = np.minimum(f.astype(int), len(R) - 2)
        t = f - i
        return Clip(s, qs(R[i], R[i + 1], t[:, None]), P[i] * (1 - t[:, None]) + P[i + 1] * t[:, None])

    def pose(s, nombre=None, f=0, n=2):
        if nombre is None:
            return Clip(s, np.tile(s.ql, (n, 1, 1)), np.tile(s.tl[s.i[s.mov]], (n, 1)))
        c = s.clip(nombre)
        f = min(max(f, 0), c.n - 1)
        return Clip(s, np.repeat(c.R[f:f + 1], n, 0), np.repeat(c.P[f:f + 1], n, 0))

    def claves(s, *p, suave=True):
        """Animación por posturas: (fotograma, postura)…; cada postura es un Clip del que se toma su primer fotograma."""
        n = p[-1][0] + 1
        R, P = np.zeros((n, s.n, 4)), np.zeros((n, 3))
        for (a, A), (b, B) in zip(p[:-1], p[1:]):
            u = np.linspace(0, 1, b - a + 1)
            u = u * u * (3 - 2 * u) if suave else u
            R[a:b + 1] = qs(A.R[:1], B.R[:1], u[:, None])
            P[a:b + 1] = A.P[:1] * (1 - u[:, None]) + B.P[:1] * u[:, None]
        return Clip(s, R, P)

    def nuevo(s, dur, ciclo=False):
        """Clip en reposo de `dur` segundos para animar por programa."""
        c = s.pose(None, n=max(2, int(round(dur * FPS)) + 1))
        c.ciclo = ciclo
        return c


class Clip:
    def __init__(s, e, R, P, ciclo=False, car=None, imp=None):
        s.e, s.R, s.P, s.ciclo, s.car, s.imp, s.vel, s.extra = e, R, P, ciclo, car, imp, 0., {}

    n = property(lambda s: len(s.R))
    u = property(lambda s: np.linspace(0, 1, len(s.R)))

    def copia(s):
        c = Clip(s.e, s.R.copy(), s.P.copy(), s.ciclo, s.car, s.imp)
        c.extra = dict(s.extra)
        return c

    def marca(s, car, imp):
        s.car, s.imp = car, imp
        return s

    def _val(s, x):
        return np.broadcast_to(np.asarray(x(s.u) if callable(x) else x, float), (s.n,))

    def gira(s, hueso, x=0, y=0, z=0):
        """Giro añadido, en los ejes del modelo, alrededor de la articulación (arrastra a sus hijos)."""
        k = s.e.i[hueso]
        q = qe(s._val(x), s._val(y), s._val(z))
        p = s.e.p[k]
        if p < 0:
            s.R[:, k] = qm(q, s.R[:, k])
        else:
            Q = s._padre(p)
            s.R[:, k] = qm(qm(qm(qi(Q), q), Q), s.R[:, k])
        return s

    def _padre(s, p):
        """Giro global de un hueso (solo recorre su cadena)."""
        c = []
        while p >= 0:
            c.append(p)
            p = s.e.p[p]
        Q = s.R[:, c[-1]]
        for k in c[-2::-1]:
            Q = qm(Q, s.R[:, k])
        return Q

    def cadena(s, huesos, x=0, y=0, z=0):
        for h in huesos:
            s.gira(h, x, y, z)
        return s

    def onda(s, huesos, eje, amp, f=1, retraso=.12, fase=0., crece=1.):
        """Ondulación que recorre una cadena de huesos."""
        for i, h in enumerate(huesos):
            a = amp * crece ** i
            s.gira(h, **{eje: S(a, f, fase - i * retraso) if not callable(amp) else (lambda t, i=i: amp(t) * crece ** i * np.sin(2 * np.pi * (f * t + fase - i * retraso)))})
        return s

    @property
    def M(s):
        """Posición del hueso que se desplaza, en los ejes del modelo."""
        return qv(s.e.qp, s.P)

    @M.setter
    def M(s, v):
        s.P = qv(qi(s.e.qp), v)

    def mueve(s, x=0, y=0, z=0):
        s.M = s.M + np.stack([s._val(x), s._val(y), s._val(z)], -1)
        return s

    def quieto(s):
        """Quita el avance del propio clip (el desplazamiento lo decide el servidor)."""
        m = s.M
        m[:, 0], m[:, 2] = m[0, 0], m[0, 2]
        s.M = m
        return s

    def altura(s, k=1., quita=None):
        """Escala la elevación sobre la postura de reposo, tras quitar la altura de vuelo (la pone el juego)."""
        m, y = s.M, qv(s.e.qp, s.e.tl[s.e.i[s.e.mov]])[1]
        m[:, 1] = y + (m[:, 1] - (y if quita is None else quita)) * k
        s.M = m
        return s

    def posa(s):
        return s.altura(1., float(np.median(s.M[:, 1])))

    def v(s, k):
        """Cambia la velocidad."""
        n = max(2, int(round((s.n - 1) / k)) + 1)
        f = np.linspace(0, s.n - 1, n)
        i = np.minimum(f.astype(int), s.n - 2)
        t = f - i
        c = Clip(s.e, qs(s.R[i], s.R[i + 1], t[:, None]), s.P[i] * (1 - t[:, None]) + s.P[i + 1] * t[:, None], s.ciclo)
        if s.imp is not None:
            c.car, c.imp = s.car / k, s.imp / k
        return c

    def tramo(s, a, b=None):
        c = s.copia()
        c.R, c.P = c.R[a:b], c.P[a:b]
        return c

    def espejo(s):
        """Refleja izquierda y derecha."""
        e = s.e
        Q, X = e.globales(s.R, s.P)
        D = qm(Q, qi(e.q)) * [1, -1, -1, 1]  # reflejo en X del giro respecto al reposo
        par = np.array([e.i.get(h[:-2] + {'_l': '_r', '_r': '_l', '_L': '_R', '_R': '_L'}.get(h[-2:], h[-2:]), k) for k, h in enumerate(e.h)])
        G = qm(D[:, par], e.q)
        R = G.copy()
        for k, p in enumerate(e.p):
            if p >= 0:
                R[:, k] = qm(qi(G[:, p]), G[:, k])
        return Clip(e, qn(R), s.P * [-1, 1, 1], s.ciclo, s.car, s.imp)

    def con(s, otro, huesos, t=1.):
        """Toma de otro clip (ajustado a la misma duración) los huesos indicados."""
        o = otro if otro.n == s.n else otro.v((otro.n - 1) / (s.n - 1))
        c = s.copia()
        for h in huesos:
            k = s.e.i[h]
            c.R[:, k] = qs(s.R[:, k], o.R[:, k], t)
        return c

    def mezcla(s, otro, t):
        o = otro if otro.n == s.n else otro.v((otro.n - 1) / (s.n - 1))
        t = s._val(t)
        c = s.copia()
        c.R, c.P = qs(s.R, o.R, t[:, None]), s.P * (1 - t[:, None]) + o.P * t[:, None]
        return c

    def cierra(s, m=8):
        """Convierte en ciclo fundiendo el final con el principio."""
        c = s.copia()
        n = s.n - m
        t = (np.arange(m) + 1) / (m + 1)
        t = (t * t * (3 - 2 * t))[:, None]
        c.R[:m] = qs(s.R[n:n + m], s.R[:m], t)
        c.P[:m] = s.P[n:n + m] * (1 - t) + s.P[:m] * t
        c.R, c.P = np.concatenate([c.R[:n], c.R[:1]]), np.concatenate([c.P[:n], c.P[:1]])
        c.ciclo = True
        return c

    def bucle(s, m=8):
        """Marca como ciclo; si no cerraba, lo funde."""
        d = np.degrees(2 * np.arccos(np.clip(np.abs((s.R[0] * s.R[-1]).sum(-1)), 0, 1))).max()
        s.ciclo = True
        return s if d < 4 and np.abs(s.P[0] - s.P[-1]).max() < .02 else s.cierra(m)

    def une(s, otro, m=4):
        """Encadena otro clip fundiendo m fotogramas."""
        if m == 0:
            c = Clip(s.e, np.concatenate([s.R, otro.R]), np.concatenate([s.P, otro.P]))
        else:
            t = ((np.arange(m) + 1) / (m + 1))[:, None]
            c = Clip(s.e, np.concatenate([s.R[:-m], qs(s.R[-m:], otro.R[:m], t), otro.R[m:]]), np.concatenate([s.P[:-m], s.P[-m:] * (1 - t) + otro.P[:m] * t, otro.P[m:]]))
        c.car, c.imp = s.car, s.imp
        return c

    def desde(s, base, a=5, b=8):
        """Entra y sale fundiendo con la postura base."""
        t = np.ones(s.n)
        if a:
            t[:a] = np.linspace(0, 1, a + 1)[:-1]
        if b:
            t[-b:] = np.minimum(t[-b:], np.linspace(1, 0, b + 1)[1:])
        t = t * t * (3 - 2 * t)
        z = base.R[:1], base.P[:1]
        s.R, s.P = qs(z[0], s.R, t[:, None]), z[1] * (1 - t[:, None]) + s.P * t[:, None]
        return s


# ───────────────────────── huesos auxiliares de los humanoides ─────────────────────────
DEDOS = [f'{d}_0{k}_{s}' for d in ('index', 'middle', 'thumb') for k in (1, 2, 3) for s in 'lr']


def hombros(c):
    """Media torsión del brazo para que el hombro no se estrangule."""
    e, o = c.e, {}
    Q, _ = e.globales(c.R, c.P)
    for s in 'lr':
        p, b = e.i[f'clavicle_{s}'], e.i[f'upperarm_{s}']
        Dp, Db = qm(Q[:, p], qi(e.q[p])), qm(Q[:, b], qi(e.q[b]))
        G = qs(Dp, Db, .5)  # el hueso auxiliar está sin girar en reposo
        o[f'hombro_{s}'] = qm(qi(Q[:, p]), G)
    return o


@njit(cache=True)
def _tela(A, atras, TA, TB, r, L, v, ciclo, previo):
    """Cuatro puntos en cadena: gravedad, aire de cara y choque con cápsulas (tronco y piernas)."""
    n, sub, dt = len(A), 4, 1 / 30 / 4
    p, vel, fuera = np.zeros((4, 3)), np.zeros((4, 3)), np.zeros((n, 4, 3))
    for k in range(4):
        p[k] = A[0] + np.array([0, -L * k, -.05 * k])
    m = n - 1 if ciclo else n
    total = 4 * m if ciclo else previo + n
    prev = 0
    for w in range(total):
        i = w % m if ciclo else max(0, w - previo)
        for q in range(sub):
            t = (q + 1) / sub
            at = atras[prev] * (1 - t) + atras[i] * t
            ant = p.copy()
            p[0] = A[prev] * (1 - t) + A[i] * t
            for k in range(1, 4):
                f = 1.9 + .5 * k
                ac = np.array([-vel[k, 0] * f, -11 - vel[k, 1] * f, (-v - vel[k, 2]) * f])
                p[k] += vel[k] * dt + ac * dt * dt
            for _ in range(3):
                for k in range(1, 4):
                    d = p[k] - p[k - 1]
                    p[k] = p[k - 1] + d * (L / (np.sqrt((d ** 2).sum()) + 1e-9))
                for j in range(len(r)):
                    a, b = TA[j, prev] * (1 - t) + TA[j, i] * t, TB[j, prev] * (1 - t) + TB[j, i] * t
                    u = b - a
                    for k in range(1, 4):
                        for medio in (.5, 1.):  # también el punto medio del tramo
                            x = p[k - 1] * (1 - medio) + p[k] * medio
                            h = min(1., max(0., ((x - a) * u).sum() / (u ** 2).sum()))
                            z = x - (a + u * h)
                            ds = np.sqrt((z ** 2).sum())
                            if ds < r[j]:
                                nz = z / (ds + 1e-9)
                                c = (nz * at).sum()
                                if c < .2:
                                    nz = nz + at * (.6 - c)
                                    nz = nz / np.sqrt((nz ** 2).sum())
                                p[k] += nz * (r[j] - ds) * (1. if medio == 1 else .8)
                for k in range(1, 4):
                    p[k, 1] = max(p[k, 1], .05)
            for k in range(1, 4):
                for x in range(3):
                    vel[k, x] = max(-9., min(9., (p[k, x] - ant[k, x]) / dt))
        prev = i
        fuera[i] = p
    if ciclo:
        fuera[-1] = fuera[0]
    return fuera


def capa(c, v=0., y0=1.47, z0=-.17, tubos=(('spine_03', 'pelvis', .15), ('thigh_l', 'calf_l', .115), ('thigh_r', 'calf_r', .115), ('calf_l', 'foot_l', .085), ('calf_r', 'foot_r', .085))):
    """Capa de tres tramos con gravedad, aire (v = velocidad de avance, m/s) y choque con el cuerpo."""
    e = c.e
    Q, X = e.globales(c.R, c.P)
    s3 = e.i['spine_03']
    D = qm(Q[:, s3], qi(e.q[s3]))
    A = X[:, s3] + qv(D, np.array([0, y0, z0]) - e.G[s3, :3, 3])
    TA, TB = (np.stack([X[:, e.i[t[k]]] for t in tubos]) for k in (0, 1))
    F = _tela(A, qv(D, np.array([0, 0, -1.])), TA, TB, np.array([t[2] + .015 for t in tubos]), (y0 - .08) / 3, float(v), bool(c.ciclo), FPS)
    r, Gp, B = {}, Q[:, s3], D
    for k in (1, 2, 3):
        B = qm(qentre(qv(B, np.array([0, 1., 0])), F[:, k - 1] - F[:, k]), B)
        r[f'capa_{k}'] = qn(qm(qi(Gp), B))
        Gp = B
    return r


# ───────────────────────── exportación ─────────────────────────
class Biblioteca:
    """Clips con nombre de un esqueleto y sus sinónimos."""

    def __init__(s, nombre, esq, huesos=None, vista=None):
        s.nombre, s.e, s.c, s.alias = nombre, esq, {}, {}
        s.huesos = huesos or [h for h in esq.h if h not in ('root', 'raiz') and 'tip' not in h and 'leaf' not in h]
        s.vista = vista

    def __call__(s, nombre, clip, vel=0., **extra):
        assert nombre not in s.c, nombre
        clip.vel = vel
        clip.extra.update(extra)
        s.c[nombre] = clip
        return clip

    def igual(s, **k):
        for a, b in k.items():
            assert b in s.c, b
            s.alias[a] = b

    def pisada(s, clip, pies):
        """Velocidad (m/s) a la que el suelo pasa bajo el pie apoyado."""
        _, X = s.e.globales(clip.R, clip.P)
        P = np.stack([X[:, s.e.i[p]] for p in pies], 1)
        V = -(np.roll(P[:-1], -1, 0) - np.roll(P[:-1], 1, 0))[..., 2] * FPS / 2
        y = P[:-1, :, 1]
        ok = y < y.min(0) + .22 * np.ptp(y, axis=0) + 1e-4
        x = V[ok & (V > 0)]
        return round(float(np.median(x)), 3) if len(x) else 0.

    def guarda(s, poses=None):
        os.makedirs(SAL, exist_ok=True)
        extra = sorted({h for c in s.c.values() for h in c.extra if isinstance(c.extra[h], np.ndarray)})
        hs = s.huesos + [h for h in extra if h not in s.huesos]
        J = {'rig': s.e.nombre, 'fps': FPS, 'mov': s.e.mov, 'huesos': hs, 'clips': {}, 'alias': s.alias, 'poses': poses or {}}
        buf, pos = [], 0
        for n, c in s.c.items():
            R = np.zeros((c.n, len(hs), 4))
            pres = []
            for k, h in enumerate(hs):
                if h in c.extra:
                    R[:, k] = c.extra[h]
                elif h in s.e.i:
                    R[:, k] = c.R[:, s.e.i[h]]
                else:
                    R[:, k, 3] = 1
                pres.append(1 if h in c.extra or h in s.e.i else 0)
            for i in range(1, c.n):  # continuidad de signo
                R[i] = np.where((R[i] * R[i - 1]).sum(-1, keepdims=True) < 0, -R[i], R[i])
            assert np.isfinite(R).all() and np.isfinite(c.P).all(), n
            fijo = [int(np.degrees(2 * np.arccos(np.clip(np.abs((R[:, k] * R[:1, k]).sum(-1)), 0, 1))).max() < .25) for k in range(len(hs))]
            b = R.astype('<f4').tobytes() + c.P.astype('<f4').tobytes()
            J['clips'][n] = {'n': c.n, 'pos': pos, 'ciclo': bool(c.ciclo), 'car': None if c.car is None else round(float(c.car) / FPS, 4), 'imp': None if c.imp is None else round(float(c.imp) / FPS, 4),
                             'vel': c.vel, 'pres': ''.join(map(str, pres)), 'fijo': ''.join(map(str, fijo)), **{a: x for a, x in c.extra.items() if not isinstance(x, np.ndarray)}}
            buf.append(b)
            pos += len(b)
        open(f'{SAL}/{s.nombre}.bin', 'wb').write(b''.join(buf))
        json.dump(J, open(f'{SAL}/{s.nombre}.json', 'w'), separators=(',', ':'))
        return f'{s.nombre:10s} {len(s.c):3d} clips · {len(hs)} huesos · {sum(c.n for c in s.c.values()) / FPS:.0f} s · {pos / 1e6:.1f} MB'

    def poseador(s, nombre):
        """Función de postura para el visor: aplica el clip a cualquier modelo del mismo esqueleto."""
        c = s.c[s.alias.get(nombre, nombre)]

        def f(rig, u):
            k = int(round(np.clip(u, 0, 1) * (c.n - 1)))
            L = rig.locales()
            G = np.zeros_like(L)
            for i, h in enumerate(rig.h):
                l = L[i].copy()
                q = c.extra.get(h)
                if q is not None and isinstance(q, np.ndarray):
                    l[:3, :3] = Ro.from_quat(q[k]).as_matrix()
                elif h in s.e.i:
                    l[:3, :3] = Ro.from_quat(c.R[k, s.e.i[h]]).as_matrix()
                if h == s.e.mov:
                    y = s.e.G[s.e.i[h], 1, 3]
                    l[:3, 3] = c.P[k] * (rig.G[rig.i[h], 1, 3] / y if y > .05 else 1)
                p = rig.p[i]
                G[i] = G[p] @ l if p >= 0 else l
            return G @ np.linalg.inv(rig.G)
        return f
