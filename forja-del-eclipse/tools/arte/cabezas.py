"""Piel de los héroes con el rostro pintado: ojos, pestañas, cejas, labios, rubor, barba incipiente y rasgos propios de cada cara.

La textura guarda además qué manda en cada punto (canal alfa del «pack», que en la piel no lleva metal ni luz):
  .5 = tono de piel · 0 = color propio (ojos, pestañas) · 1 = color del cabello (cejas, barba incipiente)."""
import numpy as np
import nucleo as nu
from clases import CUERPOS
from esculpe import Modelo, mat, rgb, simplifica
from piezas import Anat, piel, v3
from personas import con_rostro, parte_regiones, franja_ropa

IRIS = ['#4f86b4', '#5f8f4a', '#8a5a30']


def ss(a, b, x):
    """Paso suave de a (0) a b (1)."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mez(a, b, k):
    k = k[:, None] if np.ndim(k) else k
    return a + (b - a) * k


def quebrada(P, pts, an=None):
    """Distancia de cada punto 2D a una línea quebrada, avance [0,1] a lo largo de ella y lado."""
    pts = np.asarray(pts, float)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    d, s, w = np.full(len(P), 1e9), np.zeros(len(P)), np.zeros(len(P))
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        u = b - a
        t = np.clip(((P - a) @ u) / (u @ u), 0, 1)
        q = P - a - t[:, None] * u
        x = np.linalg.norm(q, axis=1)
        k = x < d
        d[k], s[k] = x[k], ((L[i] + t * (L[i + 1] - L[i])) / L[-1])[k]
        w[k] = (u[0] * q[:, 1] - u[1] * q[:, 0])[k] / np.linalg.norm(u)
    return d, s, w


def curvada(p, n=9):
    """Curva suave (Catmull-Rom) que pasa por los puntos."""
    p = np.asarray(p, float)
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    r = []
    for i in range(len(p) - 1):
        a, b, c, d = q[i:i + 4]
        for t in np.arange(n) / n:
            r.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(r + [p[-1]])


def ruido2(x, y, s=0, n=2):
    """Ruido suave en 2D, [0,1]."""
    r = np.zeros(len(x))
    k, tot = 1., 0.
    for o in range(n):
        ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
        fx, fy = x - ix, y - iy
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        h = lambda i, j: ((np.sin(i * 127.1 + j * 311.7 + (s + o) * 74.7) * 43758.5453) % 1)
        r += k * ((h(ix, iy) * (1 - fx) + h(ix + 1, iy) * fx) * (1 - fy) + (h(ix, iy + 1) * (1 - fx) + h(ix + 1, iy + 1) * fx) * fy)
        tot += k
        k *= .5
        x, y = x * 2.03 + 5.2, y * 2.03 + 1.3
    return r / tot


class Piel(Modelo):
    """Cuerpo cuya cabeza recibe más triángulos y más textura que el resto."""
    lupa, zoom = 2.9, 3.3

    def _mide(self, a):
        self.a = a
        self.y0 = a.cuello[1] + .02 * a.e
        y = np.linspace(-.2, 2.6, 6000)
        k = 1 + (self.lupa - 1) * ss(self.y0, self.y0 + .06 * a.e, y)
        self._y, self._Y = y, np.r_[y[0], y[0] + np.cumsum((k[1:] + k[:-1]) / 2 * np.diff(y))]

    def _amplia(self, V, inv=False):
        y = np.interp(V[:, 1], self._Y, self._y) if inv else V[:, 1]
        k = 1 + (self.lupa - 1) * ss(self.y0, self.y0 + .06 * self.a.e, y)
        z = self.a.cc[2]
        if inv:
            return np.stack([V[:, 0] / k, y, z + (V[:, 2] - z) / k], 1)
        return np.stack([V[:, 0] * k, np.interp(y, self._y, self._Y), z + (V[:, 2] - z) * k], 1)

    def _lienzo(self, E, g):
        """Campo de distancias sobre una rejilla uniforme en el espacio ampliado: la cabeza sale con mucho más detalle que el cuerpo."""
        lo, hi = self._limites(E, self.grupos[g])
        P = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], self.y0, hi[1]) for z in (lo[2], hi[2])])
        Q = P.copy()
        ca = P[:, 1] >= self.y0  # sobre el cuello solo interesa la cabeza
        Q[ca, 0] = np.clip(Q[ca, 0], -.16, .16)
        Q[ca, 2] = np.clip(Q[ca, 2], self.a.cc[2] - .17, self.a.cc[2] + .17)
        Q = np.concatenate([P[~ca], self._amplia(Q[ca])])
        h, B = .0076 * self.a.e, 2
        lo = Q.min(0) - h * np.array([1.31831, 1.36788, 1.41421])
        nb = np.ceil((Q.max(0) + h - lo) / (h * B)).astype(np.int64)
        c = np.stack(np.meshgrid(*[np.arange(k) for k in nb], indexing='ij'), -1).reshape(-1, 3)
        Q = self._amplia(lo + (c + .5) * h * B, True)
        D = nu.duenos(Q, E)[1]
        F = np.repeat(np.repeat(np.repeat(D.reshape(nb), B, 0), B, 1), B, 2).astype(np.float32)
        k = 1 + (self.lupa - 1) * ss(self.y0, self.y0 + .06 * self.a.e, Q[:, 1])
        # el campo del cuerpo solo es exacto a menos de 1,6 cm de la piel (más adentro da vacío): se afina junto a cada cambio de signo
        from scipy.ndimage import binary_dilation, binary_erosion, label
        v, y3 = (D > 0).reshape(nb), np.ones((3, 3, 3), bool)
        cerca = c[(np.abs(D) * k < h * (1.9 + np.minimum(1, k - 1))) | (binary_dilation(v, y3) & ~binary_erosion(v, y3, border_value=1)).ravel()]
        o = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing='ij'), -1).reshape(-1, 3)
        i = (cerca[:, None] * B + o[None]).reshape(-1, 3)
        F[i[:, 0], i[:, 1], i[:, 2]] = nu.duenos(self._amplia(lo + i * h, True), E)[1]
        # huecos interiores: solo cuenta el vacío que comunica con el exterior
        l, _ = label(F > 0)
        F[(F > 0) & (l != l[0, 0, 0])] = -h
        return F, lo, h

    def geometria(self, tris, paso=None, mallas=None, detalle=1.0, densidad=None):
        from skimage.measure import marching_cubes
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        from uvs import cartas
        E = self.campo()
        g = self.partes[0].malla
        self.grupos = {g: [p.n for p in self.partes]}
        F, lo, h = self._lienzo(E, g)
        V, T, _, _ = marching_cubes(F, 0, spacing=(h,) * 3)
        V = V + lo
        R = self._amplia(V, True)
        T = T[:, ::-1].astype(np.int64) if self._invertida(R, T, E) else T.astype(np.int64)
        W, T = simplifica(V.astype(np.float32), T, tris, 1.8 / self.L)
        V = self._amplia(np.asarray(W, float), True)
        for _ in range(3):  # cada vértice, exactamente sobre la piel
            N = nu.normales(V, E, .002, 0)
            V -= N * np.clip(nu.duenos(V, E)[1], -.01, .01)[:, None]
        V, T = self._limpia(V.astype(np.float32), T.astype(np.int64))
        N = nu.normales(V.astype(np.float64), E, .0035 * self.L, 0)
        ca = V[:, 1] > self.y0 + .03
        N[ca] = nu.normales(V[ca].astype(np.float64), E, .0025, 0)
        vm, t2, uv, _ = cartas(V, T)
        k = len(vm)
        _, c = connected_components(coo_matrix((np.ones(len(t2) * 2), (np.r_[t2[:, 0], t2[:, 1]], np.r_[t2[:, 1], t2[:, 2]])), (k, k)), False)
        P, a = V[vm], self.a
        for i in range(c.max() + 1):
            q = c == i
            m = P[q].mean(0)
            if m[1] > a.menton - .02 * a.e and abs(m[0]) < .15 * a.e:
                uv[q] *= self.zoom if m[2] > a.cc[2] - .02 * a.e else 1.5
        return E, [(g, V[vm], N[vm], t2, uv, E)]


def nacimiento(an, sexo):
    """Línea del pelo: milímetros sobre los ojos según el ángulo alrededor del cráneo (0 frente, 90 oreja, 180 nuca)."""
    x = [0, 14, 28, 40, 50, 60, 70, 78, 86, 100, 112, 128, 150, 180]
    y = [62, 62.5, 64, 60, 44, 22, 2, -20, 12, 12, -16, -46, -62, -64] if sexo else [57, 57, 56, 50, 38, 20, 4, -10, 12, 12, -16, -48, -66, -70]
    return np.interp(an, x, y)


def marcas(a):
    """Referencias del rostro en milímetros respecto al punto medio entre los ojos (x lateral, y vertical)."""
    v, e = a.c.v, a.e
    o, r = a.c.ojos['l']
    k = 1000 / e
    y = lambda *i: float(np.mean([v[q, 1] for q in i]) - o[1]) * k
    x = lambda *i: float(np.mean([v[q, 0] for q in i])) * k
    m = {'ojo': (o[0] * k, 0.), 'r': r * k, 'k': k, 'o': o}
    m['com'] = (x(7191, 7195), y(7191, 7195))                       # comisura
    m['boca'] = curvada([(0, y(510, 493)), (x(7268, 7242), y(7268, 7242)), (x(7262, 7236), y(7262, 7236)), (x(7263, 7230), y(7263, 7230)), m['com']])
    m['sup'], m['inf'] = y(466) - m['boca'][0][1], m['boca'][0][1] - y(496)
    q = v[a.c.vc]
    f = (np.abs(q[:, 0]) < .006 * e) & (q[:, 1] < o[1] - .015 * e) & (q[:, 1] > o[1] - .06 * e)
    m['nariz'] = float(q[f][q[f][:, 2].argmax()][1] - o[1]) * k     # punta
    m['base'] = m['nariz'] - 8.
    m['barbilla'] = float(a.menton - o[1]) * k
    return m


def pinta(m, a, E, A, col, pak, sexo, f, viejo, pmat, omat):
    """Rostro pintado sobre la textura ya horneada."""
    tex, e = A.shape[0], a.e
    V, N, UV = (np.concatenate([q[k] for q in m.mallas]) for k in ('V', 'N', 'UV'))
    T = m.mallas[0]['T']
    A2, B = nu.rasteriza(UV, T, tex)
    c3 = V[T].mean(1)
    j, i = np.nonzero((A2 >= 0) & (c3[A2][..., 1] > a.menton - .10 * e) & (np.abs(c3[A2][..., 0]) < .16 * e))
    t, b = T[A2[j, i]], B[j, i][..., None]
    P, G = (V[t] * b).sum(1).astype(np.float64), (N[t] * b).sum(1).astype(np.float64)
    G /= np.linalg.norm(G, axis=1, keepdims=True) + 1e-12
    for _ in range(3):
        M, D = nu.duenos(P, E)
        P -= G * np.clip(D, -.006, .006)[:, None]
    M, _ = nu.duenos(P, E)
    ojo = M[:, 0] == omat
    K = marcas(a)
    k = K['k']
    X, Y, Z = P[:, 0] * k, (P[:, 1] - K['o'][1]) * k, P[:, 2]
    ax, lado = np.abs(X), np.sign(X) + (X == 0)
    C, R, Al = col[j, i].astype(np.float64), pak[j, i, 2].astype(np.float64), np.full(len(P), .5)
    fr = ss(-.05, .45, G[:, 2]) * ss(a.cc[2] - .02, a.cc[2] + .02, Z)     # mira hacia delante
    ga = lambda x0, y0, sx, sy=None: np.exp(-((ax - x0) / sx) ** 2 - ((Y - y0) / (sy or sx)) ** 2) * fr
    nb, bar, yb = K['nariz'], K['barbilla'], K['boca'][0][1]
    ho = sexo == 1
    os_ = lambda q, tono, kk: mez(q, q * np.array(tono), np.clip(kk, 0, 1))     # oscurece tiñendo
    cl = lambda q, kk: mez(q, 1 - (1 - q) * np.array([.42, .50, .58]), np.clip(kk, 0, 1))   # aclara
    sk = C.copy()
    baja = ss(bar - 92, bar - 45, Y)       # se desvanece antes de acabar la zona pintada
    # planos de luz y sombra
    sk = os_(sk, (.72, .55, .52), .42 * ga(K['ojo'][0] * .52, 4, 7, 8) + .25 * ga(K['ojo'][0], 11, 15, 5))          # cuenca del ojo
    sk = os_(sk, (.74, .56, .52), (.26 if ho else .16) * ga(12.5, (nb - 4) * .55, 3.6, 15) + .30 * ga(10, nb - 7, 6, 3.5))   # costados y base de la nariz
    sk = os_(sk, (.74, .58, .54), (.24 if ho else .13) * ga(50, -46, 15, 17) + .30 * ga(0, yb - 17, 13, 3.6))       # bajo el pómulo y bajo el labio
    sk = os_(sk, (.74, .58, .54), .18 * ss(58, 72, ax) * ss(-30, 30, Y) * ss(75, 40, Y))                            # sienes
    sk = os_(sk, (.62, .47, .46), .45 * ss(bar + 14, bar - 6, Y) * ss(.3, -.45, G[:, 1]) * baja)                           # sombra bajo la mandíbula
    sk = cl(sk, .30 * ga(0, nb * .45, 3.0, 17) + .34 * ga(0, nb + 1, 3.4, 3.2) + .20 * ga(0, 38, 22, 13) + .26 * ga(41, -19, 11, 6) + .16 * ga(0, bar + 14, 9, 7) + .14 * ga(24, 17.5, 11, 3))
    # sangre bajo la piel
    ru = (.20 if ho else .40) * ga(43, -30, 17, 13) + .36 * ga(0, nb, 9, 7) + .20 * ga(0, bar + 10, 14, 9)
    oreja = ss(a.cr[0] * k * .84, a.cr[0] * k * .93, ax) * ss(-42, -30, Y) * ss(30, 16, Y)
    sk = os_(sk, (1.02, .74, .70), ru + .5 * oreja)
    sk = os_(sk, (.90, .72, .76), (.30 if not viejo else .6) * ga(K['ojo'][0], -11.5, 13, 4))                       # ojeras
    # líneas de expresión
    q2 = np.stack([ax, Y], 1)
    cx, cy = K['com']
    d, s, _ = quebrada(q2, curvada([(15.5, nb - 1), (22, nb - 12), (cx + 5, cy + 5), (cx + 6, cy - 4)]))
    sk = os_(sk, (.70, .50, .46), (.22 + .30 * viejo + .12 * (f == 1) - .10 * (not ho)) * ss(2.6, .2, d) * ss(0, .15, s) * ss(1, .55, s) * fr)
    for y0, w in ((31, 1.), (39, .8), (47, .6)):
        sk = os_(sk, (.70, .52, .48), (.06 + .30 * viejo + .10 * (f == 1 and ho)) * w * ss(1.5, .2, np.abs(Y - y0 - 2.2 * np.sin(ax * .09) - 1.2 * ruido2(ax * .12, Y * 0 + y0, 5))) * ss(36, 18, ax) * fr)
    # poros y manchas suaves
    gr = ruido2(X * .55, Y * .55 + Z * 300, 3, 3) - .5
    sk *= 1 + (.045 * gr * baja)[:, None]
    if f == 2:  # pecas
        w = ss(.80, .93, ruido2(X * .62 + 40, Y * .62, 21, 1)) * (ga(30, -22, 24, 11) + ga(0, nb * .6, 12, 9))
        sk = os_(sk, (.76, .56, .45), .62 * w)
    # ── barba incipiente ──
    if ho:
        an = np.degrees(np.arctan2(ax, (Z - a.cc[2] + .02) * k))
        alto = np.interp(an, [0, 14, 22, 34, 60, 78, 92], [nb - 9, nb - 9, cy + 1, cy - 3, cy + 14, -6, 4])
        bz = ss(alto + 3, alto - 4, Y) * ss(bar - 34, bar - 16, Y) * ss(100, 84, an)
        ng = ss(.35, .75, ruido2(X * 1.5, Y * 1.5 + Z * 700, 11, 2))
        kb = bz * ([.20, .42, .10][f] if not viejo else .30)
        sk = mez(sk, sk * np.array([.62, .62, .66]), kb * (.55 + .6 * ng))
        Al = np.maximum(Al, .5 + .5 * .38 * kb * (.4 + ng))
    # ── cuero cabelludo: pelo al ras (los peinados van encima) ──
    an = np.degrees(np.arctan2(ax, (Z - a.cc[2] + .008 * e) * k))
    kp = ss(-3, 9, Y - nacimiento(an, sexo) + 7 * (ruido2(X * .45 + 60, Y * .45 + Z * 450, 17, 2) - .5)) * (1 - ss(a.cr[0] * k * .86, a.cr[0] * k * .92, ax) * ss(-44, -34, Y) * ss(34, 24, Y))
    ng = ss(.28, .74, ruido2(X * 1.3 + 30, Y * 1.3 + Z * 900, 23, 2))
    sk = mez(sk, sk * np.array([.60, .60, .64]), kp * (.45 + .40 * ng))
    Al = np.maximum(Al, .5 + .5 * kp * (.62 + .30 * ng))
    # ── labios ──
    bx = K['boca']
    u = ax / cx
    yc = np.interp(ax, bx[:, 0], bx[:, 1])
    hs, hi = K['sup'] * (.74 if ho else .98), K['inf'] * (.78 if ho else .95)
    uu = np.clip(u, 0, 1)
    ts = hs * (1 - uu ** 2.1) ** .9 * (1 + .10 * np.exp(-((uu - .2) / .11) ** 2) - .15 * np.exp(-(uu / .08) ** 2))
    ti = hi * (1 - uu ** 2.6) ** .8
    dy = Y - yc
    el = np.where(dy >= 0, ts - dy, ti + dy)
    la = ss(-.45, .55, el) * ss(1.02, .97, u) * fr
    tl = np.where(dy >= 0, .84, 1.0) + .22 * np.exp(-((dy + hi * .42) / (hi * .30)) ** 2 - (u / .55) ** 2)
    est = 1 - .10 * ss(.55, .8, ruido2(X * 1.1 + 9, Y * .16, 31, 2))
    base = np.array(rgb('#c07b68' if ho else ['#c8605c', '#b9504e', '#cc7468'][f])) ** 1.0
    lab = base * (tl * est)[:, None] * (.55 + .45 * np.clip(C.mean(1) / .60, .4, 1.15))[:, None]
    sk = mez(sk, lab, la * (.62 if ho else .86))
    sk = cl(sk, (.32 if ho else .55) * np.exp(-((dy + hi * .40) / (hi * .15)) ** 2 - (u / .28) ** 2) * fr)
    sk = os_(sk, (.70, .52, .5), .30 * np.exp(-((el + .9) / .9) ** 2) * ss(1.05, .9, u) * (dy < 0) * fr)
    lin = ss(1.05, .15, np.abs(dy)) * ss(1.06, .96, u) * fr
    sk = mez(sk, np.array([.20, .075, .07]), .86 * lin)
    sk = os_(sk, (.55, .38, .36), .55 * np.exp(-((ax - cx - .6) / 2.2) ** 2 - ((Y - cy) / 1.8) ** 2) * fr)
    R = R + (np.where(dy < 0, .30, .40) - R) * la
    # orificios de la nariz
    na = np.exp(-((ax - 6.6) / 3.0) ** 2 - ((Y - nb + 7.6) / 2.4) ** 2) * ss(.25, -.35, G[:, 1]) * ss(a.cc[2], a.cc[2] + .05, Z)
    sk = os_(sk, (.28, .16, .15), .92 * na)
    # ── ojos ──
    from scipy.spatial import cKDTree
    pi = ~ojo & (np.abs(Y) < 32) & (ax < 62) & (Z > a.cc[2])
    oe = np.nonzero(ojo)[0]
    if len(oe) and pi.any():
        Pe = P[oe]
        xe, ye = ax[oe], Y[oe]
        x0, x1 = np.percentile(xe, .5), np.percentile(xe, 99.5)
        y0, y1 = ye[xe < x0 + 1.2].mean(), ye[xe > x1 - 1.2].mean()
        canto = lambda x: y0 + (y1 - y0) * (x - x0) / (x1 - x0)
        ip = np.nonzero(pi)[0]
        dp, kp = cKDTree(Pe).query(P[ip])
        dp *= k
        ds, kd = cKDTree(P[ip]).query(Pe)
        ds *= k
        # párpados y pestañas
        x, y = ax[ip], Y[ip]
        tt = (x - x0) / (x1 - x0)
        arr = ss(-.4, .8, y - canto(x))
        gro = (1.15 if ho else 1.75) * (.65 + .75 * np.clip(tt, 0, 1.1))
        raya = ss(gro + .5, gro * .35, dp) * arr * ss(-.10, .06, tt)
        ala = np.zeros(len(ip))
        if not ho:  # rabillo
            dq, sq, _ = quebrada(np.stack([x, y], 1), [(x1 - 1.5, y1 + 1.0), (x1 + 2.2, y1 + 2.4), (x1 + 5.4, y1 + 4.9)])
            ala = ss(1.0 * (1.15 - sq) + .35, .15, dq)
        abj = ss(.95, .15, dp) * (1 - arr) * (.34 if ho else .46) * ss(-.02, .5, tt)
        pes = np.clip(np.maximum(np.maximum(raya, ala), abj), 0, 1) * (.86 if ho else .96)
        par = ss(7.2, 3.6, dp) * arr * ss(-.05, .2, tt) * ss(1.25, .9, tt)
        q = sk[ip]
        q = os_(q, (.80, .62, .60) if ho else [(.72, .50, .50), (.62, .47, .52), (.80, .56, .46)][f], par * (.34 if ho else .58))
        q = os_(q, (.58, .40, .38), .60 * np.exp(-((dp - 6.0) / .85) ** 2) * arr * ss(-.02, .25, tt) * ss(1.2, .85, tt))     # pliegue
        q = cl(q, .22 * np.exp(-((dp - 3.4) / 1.3) ** 2) * arr * np.exp(-((tt - .5) / .3) ** 2))
        q = mez(q, np.array([.86, .60, .56]), .5 * ss(.8, .1, dp) * (1 - arr))                                             # borde húmedo
        q = mez(q, np.array([.085, .05, .045]), pes)
        sk[ip] = q
        Al[ip] = Al[ip] * (1 - pes)
        # globo ocular
        lad = lado[oe]
        o = np.stack([lad * K['o'][0], np.full(len(oe), K['o'][1]), np.full(len(oe), K['o'][2])], 1)
        dr = Pe - o
        dr /= np.linalg.norm(dr, axis=1, keepdims=True)
        ri = np.sin(np.radians(27.5 if ho else 29.5))
        gx, gy = (dr[:, 0] + lad * .035) / ri, (dr[:, 1] + (.08 if ho else .03)) / ri      # centro del iris, apenas bajo y convergente
        rr, th = np.hypot(gx, gy), np.arctan2(gy, gx)
        arb = P[ip][kd][:, 1] * k > 0
        up = (P[ip][kd][:, 1] - K['o'][1]) * k > canto(xe) + .3
        som = 1 - .62 * ss(3.6, .3, np.where(up, ds, 9)) - .22 * ss(1.6, .1, np.where(up, 9, ds))
        esc = mez(np.tile(np.array([.93, .905, .885]), (len(oe), 1)), np.array([.80, .56, .52]), .75 * ss(5.5, 0, np.minimum(xe - x0, (x1 - xe) * 1.3)))
        ci = np.array(rgb(IRIS[f]))
        fib = .82 + .36 * ruido2(th * 9 + 20, rr * 1.6, 41, 2)
        iris = ci * (fib * (.78 + .75 * ss(.35, -.9, gy) * ss(.25, .8, rr)))[:, None]
        iris = mez(iris, ci * .25 + np.array([.30, .22, .08]), .45 * ss(.62, .40, rr))
        iris = mez(iris, ci * .10, .92 * ss(.80, .99, rr))
        iris = mez(iris, np.array([.012, .010, .012]), ss(.44, .37, rr))
        glo = mez(esc, iris, ss(1.06, .97, rr)) * som[:, None]
        glo = mez(glo, np.array([1., 1., 1.]), .95 * ss(.25, .15, np.hypot(gx + .33, gy - .38)) + .38 * ss(.17, .06, np.hypot(gx - .36, gy + .40)))
        sk[oe], Al[oe], R[oe] = glo, 0., .06
        # ── cejas ──
        ex = K['ojo'][0]
        if ho:
            pt, gz = [(ex - 20, 12.2), (ex - 8, 15.4), (ex + 6, 18.0), (ex + 18, 17.4), (ex + 28, 12.0)], [4.3, 5.5, 5.0, 3.5, 1.0]
        else:
            pt, gz = [(ex - 18, 14.6), (ex - 7, 18.2), (ex + 6, 22.0), (ex + 17, 20.8), (ex + 26.5, 15.0)], [2.8, 3.4, 3.1, 2.2, .7]
        en = [-1.2, -2.6, 0.][f] if ho else [0., -1.2, .8][f]
        pt = [(px, py + en * (1 - n_ / 2.4)) for n_, (px, py) in enumerate(pt)]
        d, s, w = quebrada(q2, curvada(pt))
        g_ = np.interp(s, np.linspace(0, 1, 5), gz) * (1.12 if f == 1 else 1.)
        pel = ruido2(s * 34 + w * .85, w * .33 - s * 5, 51, 2)
        ce = ss(g_ + .7, g_ * .45, d + (pel - .5) * 1.5) * (.60 + .55 * pel) * ss(-.01, .10, s + .05 * pel) * fr * ~ojo
        if f == 1 and ho:  # cicatriz que parte la ceja
            dc, sc, _ = quebrada(np.stack([X, Y], 1), curvada([(-ex - 5, 40), (-ex + 1.5, 24), (-ex + 1, 13), (-ex - 5, -17), (-ex - 4, -34)]))
            ci_ = ss(1.5, .5, dc) * ss(0, .1, sc) * ss(1, .85, sc) * fr * ~ojo
            ce *= 1 - .95 * ss(2.4, 1.2, dc)
            bo = ss(3.0, 1.4, dc) * (1 - ci_) * fr * ~ojo * ss(0, .1, sc) * ss(1, .85, sc)
            sk = os_(sk, (.80, .55, .52), .45 * bo)
            sk = mez(sk, np.array([.93, .72, .63]), .62 * ci_)
        ce = np.clip(ce, 0, 1)
        sk = mez(sk, np.full(3, .42) * (.72 + .5 * pel)[:, None], ce)
        Al = np.where(ojo, Al, Al + (1 - Al) * np.minimum(1, ce * 1.05))
    col[j, i] = np.clip(sk, 0, 1)
    pak[j, i, 2] = np.clip(R, .04, 1)
    pak[..., 3] = np.where(A >= 0, .5, pak[..., 3])
    pak[j, i, 3] = np.clip(Al, 0, 1)


def piel_cuerpo(nombre, f=0, tex=1024, tris=6800):
    """Piel completa dividida en regiones (para esconder las que tapa la armadura), con el rostro pintado."""
    from uvs import empaqueta
    c = con_rostro(nombre, f)
    a = Anat(c)
    m = Piel(f'piel_{nombre}_{f}', cuerpo=c)
    m.oculta_en_cuerpo = False
    sx = CUERPOS[nombre]['sexo']
    viejo = 1. if 'edad' in CUERPOS[nombre] else 0.
    p = piel(m, a, mat('piel', '#dcb094', frec=1.7, rel=.45, var=.04, sucio=.09, sombra='#c08a70', luz='#ecc8aa', desgaste=.03), malla='todo')
    # la rejilla fina de la cabeza se retira poco a poco antes de acabarse: sin escalón en el pecho
    i = m._rl['cabeza']
    F, lo, h, n = m.rejs[i]
    X, Y, Z = np.meshgrid(*[lo[q] + np.arange(n[q]) * h for q in range(3)], indexing='ij')
    hi = lo + (np.asarray(n) - 1) * h
    b = np.minimum.reduce([Y - lo[1], X - lo[0], hi[0] - X, Z - lo[2], hi[2] - Z])
    m.rejs[i] = ((F + .0052 * (1 - ss(.004, .042, b)) * ss(a.menton + .004, a.menton - .028, Y)).astype(np.float32), lo, h, n)
    co, r = c.ojos['l']
    b = m.parte(mat('liso', '#ffffff', sucio=0, desgaste=0, rug=.1, var=0), piel='head', malla='todo', sim=True)
    b.elipse(co, r)
    franja_ropa(m, p, a, mat('lino', '#8d8478'), sx)
    m._mide(a)
    E, res = m.geometria(tris)
    atlas, _ = empaqueta([(q[4], q[3]) for q in res], tex, 3)
    m.monta(E, res, atlas)
    A, col, pak = m.hornea(E, tex)
    pinta(m, a, E, A, col, pak, sx, f, viejo, p.mat, b.mat)
    m.acaba(A, col, pak)
    for q in m.mallas:
        q['C'][:] = 0
    parte_regiones(m, a)
    return m, a


def tenida(m, tono=(.98, .84, .74), cab=(.24, .15, .09)):
    """Copia de la textura con el tono de piel y el color de cabello aplicados, como la verá el juego."""
    c, k = m.color / 255., m.pack[..., 3:] / 255.
    pr, ve = np.clip(1 - 2 * k, 0, 1), np.clip(2 * k - 1, 0, 1)
    g = c.mean(2, keepdims=True)
    r = c * (np.array(tono) * (1 - pr) + pr)
    r = r * (1 - ve) + ve * np.array(cab) * (.35 + 1.5 * g)
    return (np.clip(r, 0, 1) * 255).astype(np.uint8)
