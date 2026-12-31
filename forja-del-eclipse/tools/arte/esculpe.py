"""Escultura de modelos: piezas formadas por campos de distancia → malla, atlas, texturas y archivo GLB."""
import colorsys, os
import numpy as np
import nucleo as nu
from cuerpo import Rig, CACHE
from gltf import Escritor, cuat

FORMAS = {'elipse': 0, 'caps': 1, 'caja': 2, 'cil': 3, 'toro': 4, 'prisma': 5, 'tubo': 6, 'falda': 7, 'malla': 8, 'plano': 9, 'orilla': 10}
OPS = {'+': 0, '-': 1, '&': 2, 'p': 3}


# ───────────────────────── colores y materiales ─────────────────────────
def rgb(c):
    if isinstance(c, str):
        c = c.lstrip('#')
        return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.asarray(c, float)


def tono(c, k, giro=0.0, sat=1.0):
    """Aclara (k>1) u oscurece un color girando ligeramente el matiz."""
    h, l, s = colorsys.rgb_to_hls(*np.clip(rgb(c), 0, 1))
    l = l * k if k <= 1 else 1 - (1 - l) / k ** 1.15
    return np.array(colorsys.hls_to_rgb((h + giro) % 1, min(1, max(0, l)), min(1, s * sat)))


# patrón, frecuencia, relieve (m), propio, rugosidad, metal, variación, desgaste, suciedad, var. de rugosidad
BASE = {
    'piel': (1, 26, .0012, 0, .62, 0, .35, .1, .35, .1), 'tela': (2, 14, .006, 0, .92, 0, .35, .25, .5, .05), 'lino': (2, 18, .004, 0, .95, 0, .5, .2, .6, .05),
    'cuero': (3, 22, .0022, 0, .68, 0, .5, .55, .55, .2), 'hierro': (4, 11, .0035, 0, .52, .8, .5, .8, .7, .35), 'acero': (4, 9, .0018, 0, .36, .9, .35, .85, .6, .3),
    'oro': (4, 14, .0014, 0, .32, .95, .3, .7, .65, .25), 'pelo': (5, 11, .016, 1, .9, 0, .5, .3, .5, .05), 'escama': (6, 17, .0055, 0, .5, .05, .45, .35, .6, .25),
    'roca': (7, 7, .03, 0, .9, 0, .6, .6, .6, .05), 'corteza': (8, 10, .026, 1, .95, 0, .5, .35, .7, .05), 'hueso': (9, 15, .0045, 0, .7, 0, .45, .35, .85, .15),
    'hielo': (10, 6, .012, 0, .18, 0, .35, .8, .15, .1), 'lava': (11, 6, .028, 0, .9, 0, .5, .3, .4, .05), 'madera': (12, 9, .004, 1, .8, 0, .5, .5, .6, .1),
    'malla': (13, 26, .0035, 1, .45, .85, .3, .5, .8, .2), 'venda': (14, 17, .007, 1, .95, 0, .5, .25, .7, .05), 'pluma': (15, 12, .008, 1, .8, 0, .5, .3, .5, .1),
    'cristal': (16, 7, .010, 1, .12, .1, .2, .9, .0, .1), 'fuego': (23, 9, .01, 1, .9, 0, 1., 0, 0, 0), 'limo': (17, 9, .012, 0, .16, 0, .5, .2, .4, .1), 'espectro': (18, 9, .014, 1, .9, 0, .4, .0, .1, 0),
    'quitina': (19, 12, .005, 0, .3, .15, .5, .6, .6, .25), 'sillar': (20, 6, .02, 0, .9, 0, .6, .5, .6, .05), 'soga': (21, 45, .006, 1, .95, 0, .4, .3, .7, 0),
    'runas': (22, 12, .003, 0, .5, .7, .4, .7, .6, .2), 'liso': (0, 1, 0, 0, .55, 0, .3, .2, .3, 0), 'pelambre': (5, 7, .045, 1, .95, 0, .5, .3, .6, .05),
}
COLOR = {'fuego': '#ff8a1e', 'piel': '#c08a66', 'tela': '#4a5272', 'lino': '#8d7d63', 'cuero': '#5b3d26', 'hierro': '#5d6067', 'acero': '#9aa3b0', 'oro': '#c08c34', 'pelo': '#4a3a2c', 'escama': '#4d5a3a',
         'roca': '#6b6a68', 'corteza': '#4b3b2d', 'hueso': '#c9b995', 'hielo': '#8fc4e8', 'lava': '#2a2020', 'madera': '#6a4a2e', 'malla': '#7c828c', 'venda': '#b5a27e', 'pluma': '#3a3a48',
         'cristal': '#66c8ff', 'limo': '#5a7a3a', 'espectro': '#6fb8c8', 'quitina': '#33283a', 'sillar': '#6f6d6a', 'soga': '#8a7148', 'runas': '#4a4f5a', 'liso': '#808080', 'pelambre': '#cfd6dc'}


class Material:
    """Material pintado: tres tonos (rincón, base, relieve) y su acabado."""

    def __init__(self, tipo, color=None, **o):
        b = BASE[tipo]
        c = rgb(COLOR[tipo] if color is None else color)
        self.tipo, self.o = tipo, o
        f = np.zeros(32)
        esc = o.get('esc', 1.0)
        f[0], f[1], f[2], f[3], f[4] = b[0], b[1] * o.get('frec', 1) / esc, b[2] * o.get('rel', 1) * esc, o.get('propio', b[3]), o.get('sem', 1)
        f[5] = 1 if o.get('grande', f[2] >= .012) else 0
        f[6], f[7] = o.get('rug', b[4]), o.get('metal', b[5])
        me = f[7] > .5
        f[8:11] = rgb(o['sombra']) if 'sombra' in o else tono(c, .42 if not me else .5, .03 if not me else .01, 1.05)
        f[11:14] = c
        f[14:17] = rgb(o['luz']) if 'luz' in o else tono(c, 1.32 if not me else 1.25, -.015, .92)
        f[17], f[18], f[19] = o.get('var', b[6]), o.get('desgaste', b[7]), o.get('sucio', b[8])
        f[20:23] = rgb(o['arista']) if 'arista' in o else tono(c, 1.75 if me else 1.5, -.02, .7)
        f[23], f[24] = o.get('brillo', 1.0 if b[0] in (10, 11, 16, 18, 22) else 0), o.get('emite', 0)
        f[25:28] = rgb(o.get('cluz', {'lava': '#ff7a1a', 'hielo': '#bff0ff', 'espectro': '#aef7ff', 'runas': '#56c8ff'}.get(tipo, tono(c, 1.7))))
        f[28] = b[9]
        self.f = f

    def de(self, **o):
        """Variante del material."""
        c = o.pop('color', None)
        return Material(self.tipo, c if c is not None else self.f[11:14], **{**self.o, **o})


def mat(t, c=None, **o):
    return t if isinstance(t, Material) else Material(t, c, **o)


def luz(c, k=1.0, **o):
    """Material que brilla por sí mismo (ojos, runas, gemas)."""
    return Material('liso', c, emite=k, cluz=c, sucio=0, desgaste=0, **o)


def fuego(c='#ff8a1e', k=.95, **o):
    """Llama: lenguas claras sobre un fondo más oscuro del mismo tono."""
    c = c if isinstance(c, str) else np.asarray(c, float)
    b = rgb(c)
    if b.min() > .55:  # casi blanco: se le devuelve algo de color
        b = b * .8 + tono(b, .8, 0, 1.6) * .2
    return Material('fuego', b, emite=k, sombra=o.pop('sombra', tono(b, .55, -.045, 1.25)), luz=o.pop('luz', tono(b, 1.5, .03, .55)), cluz=b, **o)


# ───────────────────────── geometría auxiliar ─────────────────────────
def v3(*a):
    return np.array(a, float)


def base_y(d, arriba=None):
    """Matriz cuyo eje Y sigue la dirección d; el eje Z queda lo más cerca posible de «arriba»."""
    y = np.asarray(d, float)
    y = y / np.linalg.norm(y)
    z = np.asarray(arriba if arriba is not None else ([0, 0, 1] if abs(y[2]) < .9 else [0, 1, 0]), float)
    z = z - y * (z @ y)
    if np.linalg.norm(z) < 1e-6:
        z = np.cross(y, [1, 0, 0])
    z = z / np.linalg.norm(z)
    return np.stack([np.cross(y, z), y, z], 1)


def rot(x=0, y=0, z=0):
    """Giro en grados (se aplica Z, luego X, luego Y)."""
    x, y, z = np.radians([x, y, z])
    X = np.array([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]])
    Y = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    Z = np.array([[np.cos(z), -np.sin(z), 0], [np.sin(z), np.cos(z), 0], [0, 0, 1]])
    return Y @ X @ Z


class Parte:
    """Conjunto de formas con sus propias uniones y recortes."""

    def __init__(self, m, n, mat_, k, piel, s, malla, une, hueso, sim):
        self.m, self.n, self.mat, self.k, self.piel, self.s, self.malla, self.une, self.hueso, self.sim = m, n, mat_, k, piel, s, malla, une, hueso, sim
        self.vaiven = None

    def _f(self, tipo, R, t, par, pol=None, op='+', mat=None, k=None, off=0., rel=0., bl=None, modo=0, sim=None, hueso=None, b=None):
        o = OPS[op]
        if mat is None:
            mt = -1 if o else self.mat
        else:
            mt = self.m._mat(mat)
        inv = np.zeros((3, 4))
        inv[:, :3] = R.T
        inv[:, 3] = -R.T @ np.asarray(t, float)
        p = np.zeros(12)
        p[:len(par)] = par
        i0 = i1 = 0
        if pol is not None:
            i0 = sum(len(x) for x in self.m.pol)
            self.m.pol.append(np.asarray(pol, float))
            i1 = i0 + len(pol)
        s = self.sim if sim is None else sim
        self.m.fi.append([FORMAS[tipo], o, mt, int(s), self.n, i0, i1, modo])
        self.m.ff.append([(self.k if o == 0 else .004) if k is None else k, off, rel, bl if bl is not None else .0012 * self.m.L])
        self.m.inv.append(inv)
        self.m.par.append(p)
        self.m.hue.append(hueso or self.hueso)
        return self

    # formas básicas: c = centro, R = giro; a→b = eje
    def elipse(self, c, r, R=None, **o):
        r = (r, r, r) if np.isscalar(r) else r
        return self._f('elipse', np.eye(3) if R is None else R, c, r, **o)

    def caps(self, a, b, r1, r2=None, fz=1., cara=None, **o):
        a, b = np.asarray(a, float), np.asarray(b, float)
        return self._f('caps', base_y(b - a, cara), a, (r1, r1 if r2 is None else r2, np.linalg.norm(b - a), fz), **o)

    def caja(self, c, h, r=.005, R=None, tx=0., tz=0., **o):
        return self._f('caja', np.eye(3) if R is None else R, c, (*h, r, tx, tz), **o)

    def cil(self, a, b, r1, r2=None, r=.003, fz=1., cara=None, **o):
        a, b = np.asarray(a, float), np.asarray(b, float)
        return self._f('cil', base_y(b - a, cara), (a + b) / 2, (r1, r1 if r2 is None else r2, np.linalg.norm(b - a) / 2, r, fz), **o)

    def toro(self, c, R0, r, eje=(0, 1, 0), fz=1., fy=1., arco=180, cara=None, R=None, **o):
        return self._f('toro', base_y(eje, cara) if R is None else R, c, (R0, r, fz, fy, np.radians(arco) if arco < 180 else 9), **o)

    def prisma(self, pol, c, T, R=None, bisel=0., curva=0., red=.001, **o):
        return self._f('prisma', np.eye(3) if R is None else R, c, (T, bisel, curva, red), pol=pol, **o)

    def tubo(self, a, b, c, r0, r1=0., ex=1., **o):
        return self._f('tubo', np.eye(3), (0, 0, 0), (*a, *b, *c, r0, r1, ex), **o)

    def falda(self, c, r0, r1, h, gr=.004, n=9, amp=.02, arco=180, rag=0., ex=.8, giro=0., R=None, **o):
        return self._f('falda', np.eye(3) if R is None else R, c, (*r0, *r1, h, gr, n, amp, np.radians(arco) if arco < 180 else 9, rag, ex, giro), **o)

    def orilla(self, c, r0, r1, h, ancho, mat, rel=.002, n=9, amp=.02, arco=180, rag=0., ex=.8, giro=0., R=None, **o):
        """Ribete pintado a lo largo de los bordes de una falda() con los mismos parámetros."""
        return self._f('orilla', np.eye(3) if R is None else R, c, (*r0, *r1, h, 0, n, amp, np.radians(arco) if arco < 180 else 9, rag, ex, giro), op='p', modo=1, off=ancho, mat=mat, rel=rel, **o)

    def cuerpo(self, off=0., liso=False, **o):
        return self._f('malla', np.eye(3), (0, 0, 0), (self.m.rejilla(liso), off), sim=liso == 'manos', **o)

    def plano(self, p, n, **o):
        """Semiespacio: conserva lo que queda por detrás de la normal."""
        return self._f('plano', base_y(n), p, (0,), **o)


def _desvio(V, T, v, t, n=3000):
    """Cuánto se aparta la malla simplificada de la original, en fracción de su tamaño."""
    from scipy.spatial import cKDTree
    al, a = np.random.default_rng(1), v[t].astype(float)
    ar = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) + 1e-12
    i, r = al.choice(len(t), 4 * n, p=ar / ar.sum()), al.random((4 * n, 2))
    r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
    P = a[i, 0] + (a[i, 1] - a[i, 0]) * r[:, :1] + (a[i, 2] - a[i, 0]) * r[:, 1:]
    return np.quantile(cKDTree(P).query(V[al.integers(0, len(V), n)])[0], .995) / np.linalg.norm(np.ptp(V, axis=0))


def _dos_pies(m, h):
    """Quita los triángulos que unen una bota con la otra (al andar se estirarían como una banda)."""
    f = np.array([1 if x.endswith('_l') else 2 if x.endswith('_r') else 0 for x in h])[m['J'][np.arange(len(m['J'])), m['W'].argmax(1)]][m['T']]
    return m['T'][~((f == 1).any(1) & (f == 2).any(1))]


def simplifica(V, T, q, u=1.):
    """Simplifica a q triángulos; si la forma se estropea (una caja que pierde una esquina), concede algunos más."""
    for _ in range(4):
        r = []
        for previa in (True, False):  # en superficies perfectamente planas la primera pasada puede equivocarse
            v, t = _simplifica(V, T, int(q), u, previa)
            e = 0. if len(t) >= len(T) else _desvio(V, T, v, t)
            r.append((e, v, t))
            if e < .028:
                return v, t
        q *= 1.28
    return min(r, key=lambda x: x[0])[1:]


def _simplifica(V, T, q, u, previa=True):
    """Dos pasadas: la primera recoloca los vértices en las aristas; la segunda reparte los triángulos por error."""
    import fast_simplification as fs
    import meshoptimizer as mo
    n = max(6 * q, 9000)
    if previa and len(T) > n:  # el umbral de esta librería es absoluto: se trabaja a tamaño humano
        V, T = fs.simplify((V * u).astype(np.float32), T.astype(np.int32), target_count=n, agg=5)
        V = V / np.float32(u)
    V, T = V.astype(np.float32), T.astype(np.uint32)
    if len(T) > q:
        d = np.zeros(T.size, np.uint32)
        k = mo.simplify(d, T.ravel(), V, T.size, len(V), 12, q * 3, 1e9, 16)
        T = d[:k].reshape(-1, 3)
    return V, T


class Modelo:
    def __init__(self, nombre, rig=None, cuerpo=None, L=1.8, semilla=1):
        self.nombre, self.L, self.c = nombre, L, cuerpo
        self.rig = cuerpo.rig if cuerpo else (Rig(rig) if isinstance(rig, str) else rig)
        self.fi, self.ff, self.inv, self.par, self.hue, self.pol = [], [], [], [], [], []
        self.partes, self.mats, self.rejs = [], [], []
        self.oculta_en_cuerpo = True
        self.al = np.random.default_rng(semilla)
        self._rl = {}

    def j(self, n):
        return self.rig.j(n)

    def _mat(self, x):
        if not isinstance(x, Material):
            x = Material(*x) if isinstance(x, tuple) else Material(x)
        for i, y in enumerate(self.mats):
            if y is x or np.array_equal(x.f, y.f):
                return i
        self.mats.append(x)
        return len(self.mats) - 1

    def parte(self, mat, k=.0, piel=None, s=.03, malla='cuerpo', une=0., hueso=None, sim=False):
        p = Parte(self, len(self.partes), self._mat(mat), k, piel, s, malla, une, hueso, sim)
        self.partes.append(p)
        return p

    def rejilla(self, liso=False):
        """Rejilla de distancias del cuerpo: False = detalle, 'cabeza'/'manos' = detalle fino, número = suavizado (m)."""
        if liso is True:
            liso = .022
        if liso in self._rl:
            return self._rl[liso]
        import hashlib
        c = self.c
        clave = f'{CACHE}/rej_' + hashlib.md5(c.v[c.vc].round(4).tobytes() + repr((liso, 5)).encode()).hexdigest()[:16] + '.npz'
        if os.path.exists(clave):
            d = np.load(clave)
            r = (d['F'], d['lo'], float(d['h']), d['n'])
        else:
            V, T = c.v, c.C
            e = (V[c.vc].max(0) - V[c.vc].min(0)).max() / 1.95
            if liso == 'cabeza':
                q = V[c.vc][c.W[c.vc, self.rig.i['head']] > .5]
                lo, hi, h = q.min(0) - [.02, .07, .02], q.max(0) + .02, .0022 * e
            elif liso == 'manos':  # solo la izquierda: la derecha es su reflejo
                q = V[c.vc][c.W[c.vc][:, [i for i, x in enumerate(self.rig.h) if x.endswith('_l') and x[:4] in ('hand', 'inde', 'midd', 'ring', 'pink', 'thum')]].sum(1) > .5]
                lo, hi, h = q.min(0) - [.05, .02, .02], q.max(0) + .02, .0022 * e
            else:
                lo, hi, h = V[c.vc].min(0) - .09, V[c.vc].max(0) + .09, (.0055 if not liso else .008) * e
            n = np.ceil((hi - lo) / h).astype(np.int64)
            T = T[((V[T].min(1) < hi) & (V[T].max(1) > lo)).all(1)]
            N = np.zeros_like(V)
            f = np.cross(V[c.C[:, 1]] - V[c.C[:, 0]], V[c.C[:, 2]] - V[c.C[:, 0]])
            for q in range(3):
                np.add.at(N, c.C[:, q], f)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
            F = nu.rejilla(V, N, T, lo, h, n, 3.0)
            from scipy.ndimage import gaussian_filter
            F = gaussian_filter(F, liso / h if isinstance(liso, float) else .75)
            if liso in ('cabeza', 'manos'):
                from scipy.ndimage import map_coordinates
                g = self.rejs[self.rejilla(False)]
                P = np.stack(np.meshgrid(*[lo[q] + np.arange(n[q]) * h for q in range(3)], indexing='ij'))
                G = map_coordinates(g[0], (P - g[1][:, None, None, None]) / g[2], order=1, mode='nearest')
                F = np.where(np.abs(F) > 2.4 * h, np.where(G < 0, -np.abs(F), np.abs(F)), F).astype(np.float32)
            r = (F, lo, h, n)
            np.savez(clave, F=F, lo=lo, h=h, n=n)
        self.rejs.append(r)
        self._rl[liso] = len(self.rejs) - 1
        return self._rl[liso]

    # ───────── preparación ─────────
    def campo(self):
        n = len(self.fi)
        fi, ff = np.array(self.fi, np.int64), np.array(self.ff, float)
        inv, par = np.array(self.inv), np.array(self.par)
        pol = np.concatenate(self.pol) if self.pol else np.zeros((1, 2))
        rej = np.concatenate([r[0].ravel() for r in self.rejs]).astype(np.float32) if self.rejs else np.zeros(1, np.float32)
        rd, ro, o = np.zeros((max(1, len(self.rejs)), 4), np.int64), np.zeros((max(1, len(self.rejs)), 4)), 0
        for i, (F, lo, h, d) in enumerate(self.rejs):
            rd[i], ro[i] = (*d, o), (*lo, h)
            o += F.size
        pf = np.array([p.une for p in self.partes], float)
        mt = np.array([m.f for m in self.mats])
        # caja contenedora con una rejilla gruesa inicial
        lo, hi = self.caja()
        lado = max((hi - lo).max() / 104, 1e-3)
        cn = np.ceil((hi - lo) / lado).astype(np.int64) + 1
        co = np.array([*lo, lado])
        E = (fi, ff, inv, par, pol, rej, rd, ro, pf, mt, np.zeros(1, np.int64), np.zeros(1, np.int32), co, cn)
        c, _ = nu.acelera(E, n, len(self.partes), np.zeros(1, np.int64), .004 * self.L)
        ci = np.concatenate([[0], np.cumsum(c)])
        _, cl = nu.acelera(E, n, len(self.partes), ci, .004 * self.L)
        self.lo, self.hi = lo, hi
        return E[:10] + (ci, cl, co, cn)

    def caja(self):
        """Límites aproximados del modelo."""
        lo, hi = v3(1e9, 1e9, 1e9), v3(-1e9, -1e9, -1e9)
        for i, f in enumerate(self.fi):
            if f[1]:
                continue
            a, t = self.par[i], f[0]
            if t == 8:
                _, l, h, d = self.rejs[int(a[0])]
                P = np.array([l + .06, l + h * d - .06]) if (h * d).max() > 1 else np.array([l, l + h * d])
                if f[3]:
                    P = np.concatenate([P, P * [-1, 1, 1]])
            else:
                if t == 0:
                    e = a[:3]; q = [-e, e]
                elif t == 1:
                    r = max(a[0], a[1]); q = [v3(-r, -r, -r * a[3]), v3(r, a[2] + r, r * a[3])]
                elif t == 2:
                    e = a[:3] * [1 + abs(a[4]), 1, 1 + abs(a[5])]; q = [-e, e]
                elif t == 3:
                    r = max(a[0], a[1]); q = [v3(-r, -a[2], -r * a[4]), v3(r, a[2], r * a[4])]
                elif t == 4:
                    r = a[0] + a[1]; q = [v3(-r, -a[1] * a[3], -r * a[2]), v3(r, a[1] * a[3], r * a[2])]
                elif t == 5:
                    p = np.concatenate(self.pol)[f[5]:f[6]]; q = [v3(*p.min(0), -a[0] - (.5 * p[:, 0].max() if a[2] else 0)), v3(*p.max(0), a[0])]
                elif t == 6:
                    r = max(a[9], a[10]); p = a[:9].reshape(3, 3); q = [p.min(0) - r, p.max(0) + r]
                elif t in (7, 10):
                    x, z = max(a[0], a[2]) + a[7] + a[5], max(a[1], a[3]) + a[7] + a[5]; q = [v3(-x, -a[4] * 1.15, -z), v3(x, 0, z)]
                else:
                    continue
                q = np.array(q)
                e = np.array([[q[x][0], q[y][1], q[z][2]] for x in (0, 1) for y in (0, 1) for z in (0, 1)])
                R, tr = self.inv[i][:, :3].T, -self.inv[i][:, :3].T @ self.inv[i][:, 3]
                P = e @ R.T + tr
                if f[3]:
                    P = np.concatenate([P, P * [-1, 1, 1]])
            lo, hi = np.minimum(lo, P.min(0)), np.maximum(hi, P.max(0))
        m = .035 * self.L
        return lo - m, hi + m

    # ───────── construcción ─────────
    def construye(self, tris=4000, tex=512, paso=None, mallas=None, detalle=1.0, densidad=None):
        """Genera las mallas, el atlas y las texturas."""
        from uvs import empaqueta
        E, res = self.geometria(tris, paso, mallas, detalle, densidad)
        atlas, _ = empaqueta([(r[4], r[3]) for r in res], tex, 3 if tex >= 1024 else 2)
        self.monta(E, res, atlas)
        self.acaba(*self.hornea(E, tex))
        return self

    def geometria(self, tris, paso=None, mallas=None, detalle=1.0, densidad=None):
        """Mallas simplificadas y sus recortes de textura, aún sin colocar en el atlas."""
        from skimage.measure import marching_cubes
        from uvs import cartas
        E = self.campo()
        self.grupos = grupos = {}
        for p in self.partes:
            grupos.setdefault(p.malla, []).append(p.n)
        base = lambda g: g.split('+')[0]  # «pecho+capa» se esculpe aparte y se entrega dentro de «pecho»
        nombres = [g for g in grupos if not g.startswith('_') and (mallas is None or base(g) in mallas)]
        piezas, areas = [], []
        for g in nombres:
            Eg = E if len(grupos) == 1 else self._sub(E, grupos[g])
            lo, hi = self._limites(Eg, grupos[g])
            h = paso or max((hi - lo).max() / getattr(self, 'fino', 210), .0036 * self.L * detalle ** -1 * .75)
            lo = lo - h * np.array([.31831, .36788, .41421])  # ninguna cara plana debe caer justo sobre un plano de la rejilla
            n = np.ceil((hi - lo) / h).astype(np.int64) + 1
            F = nu.llena(Eg, lo, h, n)
            V, T, _, _ = marching_cubes(F, 0, spacing=(h,) * 3)
            V, T = (V + lo).astype(np.float32), T[:, ::-1].astype(np.int64) if self._invertida(V + lo, T, Eg) else T.astype(np.int64)
            a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1).sum()
            piezas.append((g, V, T, Eg))
            areas.append(a)
        tot, res = sum(areas), []
        for (g, V, T, Eg), a in zip(piezas, areas):
            t = tot if isinstance(tris, int) else sum(x for (q, *_), x in zip(piezas, areas) if base(q) == base(g))
            q = int((tris if isinstance(tris, int) else tris.get(base(g), 1000)) * a / t)
            if len(T) > q:
                V, T = simplifica(V, T, max(60, q), 1.8 / self.L)
            V, T = self._limpia(V, T.astype(np.int64))
            if self.c is not None and self.oculta_en_cuerpo:
                V, T = self._sin_interior(V, T)
            N = nu.normales(V.astype(np.float64), Eg, .0035 * self.L, 0)
            vm, t2, uv, _ = cartas(V, T)
            res.append((g, V[vm], N[vm], t2, uv * (densidad or {}).get(base(g), 1.0), Eg))
        return E, res

    def monta(self, E, res, atlas):
        """Reúne las mallas con su sitio en el atlas, tangentes y pesos."""
        base = lambda g: g.split('+')[0]
        juntas = {}
        for (g, V, N, _, _, Eg), (vm, ix, uv) in zip(res, atlas):
            m = dict(nombre=g, V=V[vm].astype(np.float64), N=N[vm], T=ix, UV=uv, E=Eg)
            m['TG'] = tangentes(m['V'], m['N'], m['UV'], m['T'])
            m['J'], m['W'], m['C'] = self._piel(m, self.grupos[g])
            juntas.setdefault(base(g), []).append(m)
        self.mallas = []
        for g, ms in juntas.items():
            o = np.cumsum([0] + [len(m['V']) for m in ms])
            j = {k: np.concatenate([m[k] for m in ms]) for k in ('V', 'N', 'UV', 'TG', 'J', 'W', 'C')}
            self.mallas.append(dict(nombre=g, T=np.concatenate([m['T'] + o[i] for i, m in enumerate(ms)]), E=E, **j))

    def hornea(self, E, tex):
        """Texturas sin rellenar los huecos: (cobertura, color, empaquetada)."""
        V = np.concatenate([m['V'] for m in self.mallas])
        N, TG, UV = (np.concatenate([m[k] for m in self.mallas]) for k in ('N', 'TG', 'UV'))
        o, T = 0, []
        for m in self.mallas:
            T.append(m['T'] + o)
            o += len(m['V'])
        T = np.concatenate(T)
        A, B = nu.rasteriza(UV, T, tex)
        A2, B2 = nu.rasteriza(UV, T, tex // 2)
        O = nu.amplia(A2, B2, V, N, T, E, self.L)
        nu.dilata(O, A2, 4)
        return A, *nu.hornea(A, B, V, N, TG, T, E, self.L, O)

    def acaba(self, A, col, pak):
        """Rellena los márgenes de los recortes y pasa las texturas a 8 bits."""
        nu.dilata(col, A, 6)
        pak[A < 0] = [0, 0, .8, .5]
        nu.dilata(pak, A, 6)
        col = np.where(col.sum(2, keepdims=True) == 0, col[A >= 0].mean(0), col)
        self.color = (np.clip(col, 0, 1) * 255 + .5).astype(np.uint8)
        pak[..., :2] = pak[..., :2] * .5 + .5
        self.pack = (np.clip(pak, 0, 1) * 255 + .5).astype(np.uint8)
        self.uso = float((A >= 0).mean())

    def _sub(self, E, partes):
        """Campo reducido a unas partes."""
        ok = np.isin(E[0][:, 4], partes)
        ci, cl = E[10], E[11]
        q = ok[cl]
        c = np.add.reduceat(np.append(q, False).astype(np.int64), ci[:-1]) if len(cl) else np.zeros(len(ci) - 1, np.int64)
        c[ci[1:] == ci[:-1]] = 0
        return E[:10] + (np.concatenate([[0], np.cumsum(c)]), cl[q], E[12], E[13])

    def _limites(self, E, partes):
        g = [i for i, f in enumerate(self.fi) if f[4] in partes]
        s = Modelo.__new__(Modelo)
        s.fi, s.par, s.inv, s.pol, s.rejs, s.L = [self.fi[i] for i in g], [self.par[i] for i in g], [self.inv[i] for i in g], self.pol, self.rejs, self.L
        lo, hi = s.caja()
        # se ajusta con un muestreo grueso
        n = np.maximum(2, np.ceil((hi - lo) / ((hi - lo).max() / 48))).astype(np.int64)
        h = (hi - lo).max() / 48
        F = nu.llena(E, lo, h, n + 1)
        q = np.argwhere(F < h * 1.3)
        if len(q) == 0:
            return lo, hi
        return np.maximum(lo, lo + (q.min(0) - 1.5) * h), np.minimum(hi, lo + (q.max(0) + 1.5) * h)

    def _invertida(self, V, T, E):
        i = np.arange(0, len(T), max(1, len(T) // 300))
        c = V[T[i]].mean(1)
        n = np.cross(V[T[i, 1]] - V[T[i, 0]], V[T[i, 2]] - V[T[i, 0]])
        g = nu.normales(c.astype(np.float64), E, .003 * self.L, 0)
        return (n * g).sum(1).mean() < 0

    def en_cuerpo(self, P):
        """Distancia de unos puntos a la piel."""
        from scipy.ndimage import map_coordinates
        F, lo, h, n = self.rejs[self.rejilla(False)]
        return map_coordinates(F, ((np.asarray(P) - lo) / h).T, order=1, mode='nearest')

    def _sin_interior(self, V, T):
        d = self.en_cuerpo(V) < -.004 * self.L / 1.8
        T = T[~d[T].all(1)]
        u, i = np.unique(T, return_inverse=True)
        return V[u], i.reshape(-1, 3)

    def _limpia(self, V, T):
        """Quita triángulos degenerados y trozos sueltos diminutos."""
        a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
        T = T[(a > 1e-10) & (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        n = len(V)
        g = coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (n, n))
        _, c = connected_components(g, False)
        a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
        s = np.bincount(c[T[:, 0]], a, minlength=c.max() + 1)
        T = T[s[c[T[:, 0]]] > (.012 * self.L) ** 2]
        u, i = np.unique(T, return_inverse=True)
        return V[u], i.reshape(-1, 3)

    # ───────── pesos ─────────
    def _piel(self, m, partes):
        V, E = m['V'], m['E']
        if not self.rig:
            return np.zeros((len(V), 4), np.int64), np.tile([1., 0, 0, 0], (len(V), 1)), np.zeros((len(V), 4))
        n, hs = len(V), self.rig.h
        W = np.zeros((n, len(hs)))
        C = np.zeros((n, 4))
        dq, _ = nu.duenos(V, E)
        due = np.array([f[4] for f in self.fi])[dq[:, 1]]
        idx = {h: i for i, h in enumerate(hs)}
        for g in np.unique(due):
            p, q = self.partes[g], np.nonzero(due == g)[0]
            P = V[q]
            if p.vaiven:
                C[q, 0] = p.vaiven(P)
            if p.piel == 'cuerpo':
                w = self._piel_cuerpo(P)
            elif p.piel == 'falda':
                w = self._piel_falda(P)
            elif callable(p.piel):
                w = p.piel(P, idx)
            elif isinstance(p.piel, str):
                w = np.zeros((len(q), len(hs)))
                self._lado(w, P, p.piel, 1.0, idx)
            else:
                ids = np.array([i for i, f in enumerate(self.fi) if f[4] == g and f[1] == 0])
                D = nu.distancias(P, ids, E)
                D -= D.min(1, keepdims=True)
                k = np.exp(-D / p.s)
                w = np.zeros((len(q), len(hs)))
                for c, i in enumerate(ids):
                    b = self.hue[i]
                    if b is None:
                        raise ValueError(f'{self.nombre}: forma sin hueso en la parte {g}')
                    if isinstance(b, tuple):  # reparto a lo largo de la forma: (hueso a, hueso b)
                        t = self._largo(i, P)
                        self._lado(w, P, b[0], k[:, c] * (1 - t), idx)
                        self._lado(w, P, b[1], k[:, c] * t, idx)
                    else:
                        self._lado(w, P, b, k[:, c], idx)
            W[q] = w
        W[W < .02 * W.max(1, keepdims=True)] = 0
        o = np.argsort(-W, 1)[:, :4]
        w = np.take_along_axis(W, o, 1)
        w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
        return o, w, C

    def _lado(self, w, P, b, k, idx):
        """Suma peso a un hueso; los terminados en _l (o _L) pasan a su pareja en el lado derecho."""
        o = b[:-1] + {'l': 'r', 'L': 'R'}.get(b[-1], ' ')
        if b[-2:-1] == '_' and o in idx:
            d = P[:, 0] < 0
            k = np.broadcast_to(k, len(P))
            w[~d, idx[b]] += k[~d]
            w[d, idx[o]] += k[d]
        else:
            w[:, idx[b]] += k

    def _largo(self, i, P):
        q = P.copy()
        if self.fi[i][3]:
            q[:, 0] = np.abs(q[:, 0])
        y = q @ self.inv[i][1, :3] + self.inv[i][1, 3]
        t, a = self.fi[i][0], self.par[i]
        if t == 1:
            return np.clip(y / a[2], 0, 1)
        if t == 6:
            p0, p2 = a[:3], a[6:9]
            d = p2 - p0
            return np.clip((q - p0) @ d / (d @ d), 0, 1)
        h = a[1] if t in (0, 2) else a[2]
        return np.clip(y / (2 * h) + .5, 0, 1)

    def _piel_cuerpo(self, P):
        from scipy.spatial import cKDTree
        c = self.c
        if not hasattr(self, '_kd'):
            self._kd = {s: cKDTree(c.v[i]) for s, i in self._mitades().items()}
        w = np.zeros((len(P), len(self.rig.h)))
        for s, i in self._mitades().items():
            q = np.nonzero(P[:, 0] >= 0 if s == 'l' else P[:, 0] < 0)[0]
            if len(q) == 0:
                continue
            d, k = self._kd[s].query(P[q], 10)
            f = 1 / (d ** 2 + .008 ** 2)
            f /= f.sum(1, keepdims=True)
            x = (self.c.W[i[k]] * f[..., None]).sum(1)
            w[q[:, None], np.arange(x.shape[1])[None]] = x
        return w

    def _mitades(self):
        x = self.c.v[self.c.vc, 0]
        return {'l': self.c.vc[x >= -.004], 'r': self.c.vc[x <= .004]}

    def _piel_falda(self, P):
        """Túnicas: cadera arriba, muslos y pantorrillas hacia abajo, con transición suave en el centro."""
        i = {h: k for k, h in enumerate(self.rig.h)}
        w = np.zeros((len(P), len(i)))
        ys = [self.j('spine_02')[1], self.j('pelvis')[1], self.j('calf_l')[1], self.j('foot_l')[1]]
        x = self.j('thigh_l')[0]
        l = np.clip(.5 + P[:, 0] / (2.2 * x), 0, 1)
        l = l * l * (3 - 2 * l)
        y = P[:, 1]
        s = lambda a, b: np.clip((y - a) / (b - a), 0, 1)
        tr = s(ys[1] + .02, ys[0])
        w[:, i['spine_01']] = tr
        pe = (1 - tr) * (.12 + .88 * s(ys[1] - .24, ys[1] + .03))
        w[:, i['pelvis']] = pe
        r = 1 - tr - pe
        pa = np.clip((ys[2] + .1 - y) / .25, 0, 1) * .8
        for h, k in (('_l', l), ('_r', 1 - l)):
            w[:, i['thigh' + h]] = r * k * (1 - pa)
            w[:, i['calf' + h]] = r * k * pa
        return w

    # ───────── archivos ─────────
    def guarda(self, carpeta, escala=1.0, calidad=92):
        from PIL import Image
        os.makedirs(carpeta, exist_ok=True)
        g = Escritor()
        nh, sk = 0, None
        if self.rig:
            L = self.rig.locales()
            for i, h in enumerate(self.rig.h):
                n = {'name': h, 'translation': (L[i, :3, 3] * escala).tolist(), 'rotation': cuat(L[i, :3, :3]).tolist()}
                g.pon('nodes', n)
            for i, p in enumerate(self.rig.p):
                if p >= 0:
                    g.j['nodes'][p].setdefault('children', []).append(i)
            nh = len(self.rig.h)
            B = self.rig.G.copy()
            B[:, :3, 3] *= escala
            ib = np.linalg.inv(B).transpose(0, 2, 1).astype(np.float32).reshape(-1, 16)
            sk = g.pon('skins', {'joints': list(range(nh)), 'inverseBindMatrices': g.acceso(ib, 'MAT4'), 'name': 'piel'})
        mt = g.pon('materials', {'name': self.nombre, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1]}})
        hijos = [i for i in range(nh) if self.rig.p[i] < 0] if self.rig else []
        for m in self.mallas:
            at = {'POSITION': g.acceso((m['V'] * escala).astype(np.float32), 'VEC3', 34962, True), 'NORMAL': g.acceso(m['N'].astype(np.float32), 'VEC3', 34962),
                  'TANGENT': g.acceso(m['TG'].astype(np.float32), 'VEC4', 34962), 'TEXCOORD_0': g.acceso(m['UV'].astype(np.float32), 'VEC2', 34962)}
            if self.rig:
                cuatro = lambda x: np.pad(x, ((0, 0), (0, max(0, 4 - x.shape[1]))))  # esqueletos de menos de cuatro huesos
                at['JOINTS_0'] = g.acceso(cuatro(m['J']).astype(np.uint8), 'VEC4', 34962)
                at['WEIGHTS_0'] = g.acceso(cuatro(m['W']).astype(np.float32), 'VEC4', 34962)
            if m['C'].any():
                at['COLOR_0'] = g.acceso(m['C'].astype(np.float32), 'VEC4', 34962)
            T = _dos_pies(m, self.rig.h) if self.rig and m['nombre'] == 'botas' else m['T']
            ix = T.astype(np.uint16 if len(m['V']) < 65535 else np.uint32).reshape(-1)
            me = g.pon('meshes', {'name': m['nombre'], 'primitives': [{'attributes': at, 'indices': g.acceso(ix, 'SCALAR', 34963), 'material': mt}]})
            n = {'name': m['nombre'], 'mesh': me}
            if sk is not None:
                n['skin'] = sk
            hijos.append(g.pon('nodes', n))
        ho = g.pon('materials', {'name': 'follaje', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1]}}) if getattr(self, 'extra', None) else 0
        for m in getattr(self, 'extra', None) or []:  # tarjetas de follaje: UV2 lleva el desplazamiento de cada esquina
            at = {k: g.acceso(m[q].astype(np.float32), t, 34962, k == 'POSITION') for k, q, t in (('POSITION', 'V', 'VEC3'), ('NORMAL', 'N', 'VEC3'), ('TEXCOORD_0', 'UV', 'VEC2'), ('TEXCOORD_1', 'UV2', 'VEC2'), ('COLOR_0', 'C', 'VEC4'))}
            me = g.pon('meshes', {'name': m['nombre'], 'primitives': [{'attributes': at, 'indices': g.acceso(m['T'].astype(np.uint16).reshape(-1), 'SCALAR', 34963), 'material': ho}]})
            hijos.append(g.pon('nodes', {'name': m['nombre'], 'mesh': me}))
        raiz = g.pon('nodes', {'name': 'Modelo', 'children': hijos})
        g.j['scenes'][0]['nodes'] = [raiz]
        g.guarda(f'{carpeta}/{self.nombre}.glb')
        Image.fromarray(self.color).save(f'{carpeta}/{self.nombre}_c.png')
        Image.fromarray(self.pack, 'RGBA').save(f'{carpeta}/{self.nombre}_n.png')
        return sum(len(m['T']) for m in self.mallas)


def conjunto(nombre, piezas, tex=1024, borde=2):
    """Varios modelos sin esqueleto en un solo atlas. piezas: [(nombre, modelo, triángulos, densidad)]."""
    from uvs import empaqueta
    E, R, G = [], [], []
    for n, m, tris, de in piezas:
        for p in m.partes:
            p.malla = 'cuerpo'
        e, r = m.geometria(tris, densidad={'cuerpo': de})
        E.append(e)
        R.append(r)
        G += [(x[4], x[3]) for x in r]
    atlas, _ = empaqueta(G, tex, borde)
    s = Modelo(nombre)
    s.mallas, i, C = [], 0, None
    for (n, m, *_), e, r in zip(piezas, E, R):
        m.monta(e, r, atlas[i:i + len(r)])
        i += len(r)
        A, c, p = m.hornea(e, tex)
        if C is None:
            C = [np.full_like(A, -1), np.zeros_like(c), np.zeros_like(p)]
        q = A >= 0
        for x, y in zip(C, (A, c, p)):
            x[q] = y[q]
        for q in m.mallas:
            s.mallas.append({**q, 'nombre': n})
    s.extra = []
    for n, m, *_ in piezas:
        if getattr(m, 'hojas', None):
            from follaje import tarjetas
            s.extra.append({**tarjetas(m.hojas, len(s.extra) + 1), 'nombre': n + '_hojas'})
    s.acaba(*C)
    return s


def tangentes(V, N, UV, T):
    a, b, c = (V[T[:, i]] for i in range(3))
    u, v, w = (UV[T[:, i]] for i in range(3))
    e1, e2, d1, d2 = b - a, c - a, v - u, w - u
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    r = np.where(np.abs(r) < 1e-14, 1e-14, r)
    ar = np.abs(r)[:, None]
    s = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]
    t = (e2 * d1[:, :1] - e1 * d2[:, :1]) / r[:, None]
    f = np.linalg.norm(np.cross(e1, e2), axis=1, keepdims=True)
    s = s / np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-12) * f
    t = t / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12) * f
    S, B = np.zeros_like(V), np.zeros_like(V)
    for i in range(3):
        np.add.at(S, T[:, i], s)
        np.add.at(B, T[:, i], t)
    S -= N * (S * N).sum(1, keepdims=True)
    l = np.linalg.norm(S, axis=1, keepdims=True)
    m = l[:, 0] < 1e-10
    S[m] = np.cross(N[m], [0, 1, 0]) + 1e-6
    S /= np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-12)
    # la V de las texturas crece hacia abajo en glTF: la bitangente sigue esa convención
    h = np.where((np.cross(N, S) * B).sum(1) < 0, -1.0, 1.0)
    return np.concatenate([S, h[:, None]], 1)
