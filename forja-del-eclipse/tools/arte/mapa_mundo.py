"""Mapa del mundo: maqueta de las ocho regiones de Ardehm hecha con las piezas del juego y vista desde lo alto.
  python3 mapa_mundo.py [--ancho 2048] [--muestras 64] [--solo terreno|monta]"""
import argparse, math, os
import numpy as np
import lienzo as L
from lienzo import ss, ruido, hexa

ap = argparse.ArgumentParser()
ap.add_argument('--ancho', type=int, default=2048)
ap.add_argument('--muestras', type=int, default=64)
ap.add_argument('--solo', default='')
ap.add_argument('--tmp', default=L.SAL + '/mapa')
ap.add_argument('--sal', default=L.AQUI + '/fuentes/mapa.jpg')
A = ap.parse_args()
W, H = A.ancho, A.ancho * 9 // 16
os.makedirs(A.tmp, exist_ok=True)
INC = math.radians(46)                       # inclinación de la cámara sobre el suelo
AX, AY = 32., 18. / math.sin(INC)            # terreno que cabe en la imagen
REG = ['bosque', 'montanas', 'desierto', 'congelado', 'muertos', 'pantanos', 'dragon', 'eclipse']
SITIO = {'bosque': (.128, .30), 'montanas': (.385, .30), 'desierto': (.645, .28), 'congelado': (.885, .30), 'muertos': (.128, .735), 'pantanos': (.375, .765), 'dragon': (.645, .755), 'eclipse': (.885, .765)}
NX, NY = int(W * .9) + 240, int(W * .72) + 200
MX, MY = 2.2, 3.2                            # margen fuera de cuadro


def suelo(px, py):
    """Punto de la imagen (0–1) → suelo."""
    return (px - .5) * AX, (.5 - py) * AY


def cresta(h, w, esc, sem, oct_=7):
    s, f, peso, amp, t = np.zeros((h, w), np.float32), esc, np.ones((h, w), np.float32), 1., 0.
    wx, wy = ruido(h, w, esc * .8, sem + 300, 3) * .5, ruido(h, w, esc * .8, sem + 301, 3) * .5
    for k in range(oct_):
        n = np.clip(1 - np.abs(ruido(h, w, f, sem + k * 17, 1, wx=wx * f / esc * .5, wy=wy * f / esc * .5)) * 1.5, 0, 1) ** 2 * peso
        s += n * amp; t += amp
        peso = np.clip(n * 1.7, 0, 1); amp *= .5; f *= 2.05
    return s / t


def linea(X, Y, pts, n):
    """Distancia a una senda suavizada que pasa por pts."""
    from scipy.interpolate import splprep, splev
    p = np.array(pts, float)
    tck, _ = splprep(p.T, s=0, k=min(3, len(p) - 1))
    q = np.stack(splev(np.linspace(0, 1, 90), tck), 1)
    d = np.full(X.shape, 1e9, np.float32)
    for x, y in q:
        d = np.minimum(d, (X - x) ** 2 + (Y - y) ** 2)
    return np.sqrt(d) + n


class Mundo:
    def __init__(self):
        self.x, self.y = np.linspace(-AX / 2 - MX, AX / 2 + MX, NX), np.linspace(-AY / 2 - MY, AY / 2 + MY, NY)
        X, Y = [a.astype(np.float32) for a in np.meshgrid(self.x, self.y)]
        self.X, self.Y = X, Y
        R = lambda e, s, o=6, g=.55, **k: ruido(NY, NX, e, s, o, g, estira=(1, 1), **k)
        n1, n2, n3 = R(9, 11), R(28, 12), R(90, 13, 4)
        self.n1, self.n2, self.n3 = n1, n2, n3
        # pertenencia a cada región con fronteras irregulares
        bx, by = X + 3.4 * n1 + 1.1 * n2 + 2.8 * R(15, 16), Y + 3.2 * R(8, 14) + 1.0 * R(26, 15) + 1.6 * R(16, 17)
        f = lambda v, a: ss(a - .55, a + .55, v)
        cx = [f(bx, suelo(q, 0)[0]) for q in (.257, .515, .765)]
        co = [1 - cx[0], cx[0] * (1 - cx[1]), cx[1] * (1 - cx[2]), cx[2]]
        ar = f(by, suelo(0, .525)[1])
        self.P = {r: (co[k % 4] * (ar if k < 4 else 1 - ar)).astype(np.float32) for k, r in enumerate(REG)}
        P = self.P
        C = {r: suelo(*SITIO[r]) for r in REG}
        self.C = C
        D = {r: np.hypot((X - C[r][0]) / 4.1, (Y - C[r][1]) / 6.0) for r in REG}   # 0 centro, 1 borde
        c1, c2, c3 = cresta(NY, NX, 9, 21), cresta(NY, NX, 20, 22), cresta(NY, NX, 46, 23, 5)
        Z = {}
        Z['bosque'] = .22 + .42 * n1 + .10 * n2 + .9 * c1 * ss(.75, 1.15, D['bosque'])
        q = np.hypot((X - C['montanas'][0]) / 4.3, (Y - C['montanas'][1] - 1.2) / 5.0)
        m = ss(1.08, .20, q + .25 * n1)
        Z['montanas'] = .2 + .25 * n1 + (4.6 * c1 ** 1.15 + 1.5 * c2 + .75 * c3) * m + .35 * c3 * ss(1.15, .6, q)
        du = np.sin((X * .75 + Y * .45 + 1.7 * n1 + .5 * n2) * 2.6)
        Z['desierto'] = .25 + .20 * (du * .5 + .5) ** 2.2 + .25 * n1 + (1.5 * c2 + .5 * c3) * ss(.72, 1.1, D['desierto'])
        e = ss(1.05, .72, np.hypot((X - C['congelado'][0] - .3) / 3.9, (Y - C['congelado'][1] - 1.6) / 4.9) + .28 * n1 + .10 * n2)
        Z['congelado'] = .05 + 1.15 * e + .12 * n2 + (2.6 * c1 + 1.1 * c2 + .5 * c3) * ss(2.6, 5.2, Y - C['congelado'][1]) + (.7 * c2 + .4 * c3) * ss(.8, 1.1, D['congelado'])
        Z['muertos'] = .15 + .28 * n1 + .05 * n2 + .75 * ss(2.6, 1.3, np.hypot(X - C['muertos'][0], (Y - C['muertos'][1] - 1.1)) + .5 * n1)
        Z['pantanos'] = -.10 + .55 * n2 + .30 * n1 + .05 * n3
        vx, vy = C['dragon'][0], C['dragon'][1] + 1.7
        dv = np.hypot(X - vx, (Y - vy) * .95) * (1 + .25 * n1)
        cono = 3.9 * np.exp(-dv / 1.75) + 1.1 * ss(4.4, .8, dv)
        Z['dragon'] = .12 + cono * (1 + .30 * (c2 - .4) + .22 * (c3 - .4)) + .15 * n2 + (1.6 * c1 + .7 * c3) * ss(.55, 1.05, D['dragon']) + .22 * c3
        cra = ss(.78, .48, dv); Z['dragon'] = Z['dragon'] * (1 - cra) + 2.9 * cra
        Z['eclipse'] = .3 + .3 * n1 - 7.5 * ss(1.28, 1.02, np.hypot((X - C['eclipse'][0] - .9) / 4.5, (Y - C['eclipse'][1] + .6) / 6.6) + .22 * n1 + .1 * n2) + 1.1 * c2 * ss(.9, 1.3, D['eclipse'])
        z = sum(P[r] * Z[r] for r in REG)
        # río de las montañas al pantano, y su valle
        rio = linea(X, Y, [(C['montanas'][0] - .2, C['montanas'][1] - 1.5), (C['montanas'][0] + .9, C['montanas'][1] - 3.6), (C['montanas'][0] - .3, C['montanas'][1] - 5.4), (C['pantanos'][0] + .4, C['pantanos'][1] + 4.3), (C['pantanos'][0], C['pantanos'][1] + 2.2)], .14 * n2)
        z = z - (z + .06) * ss(.62, .20, rio) * ss(5.5, 2.2, z)
        self.rio = ss(.26, .20, rio)
        frio = linea(X, Y, [(C['congelado'][0] + .8, C['congelado'][1] + 3.0), (C['congelado'][0] - .2, C['congelado'][1] + 1.0), (C['congelado'][0] - .5, C['congelado'][1] - 1.6), (C['congelado'][0] - 1.6, C['congelado'][1] - 3.9)], .14 * n2)
        z = z - .30 * ss(.55, .2, frio) * P['congelado']
        self.hielo = ss(.34, .22, frio) * P['congelado']
        # coladas del volcán
        la = np.full(X.shape, 9., np.float32)
        for a, l in ((-1.55, 5.6), (-.55, 4.2), (-2.6, 4.6), (.35, 2.6), (3.5, 2.8)):
            p = [(vx + math.cos(a + .25 * math.sin(k * 2.1 + a)) * (.5 + l * k / 4), vy + math.sin(a + .25 * math.sin(k * 2.1 + a)) * (.5 + l * k / 4)) for k in range(5)]
            la = np.minimum(la, linea(X, Y, p, .10 * n2 + .05 * n3) + .0)
        z = z - .16 * ss(.34, .12, la) * P['dragon']
        self.lava = np.clip(np.maximum(ss(.24, .05, la), ss(.70, .46, dv)) + .9 * ss(.10, .02, Z['dragon'] - .12 - 1.2 * n1 * 0) * 0, 0, 1) * P['dragon']
        self.Z = z.astype(np.float32)
        gy, gx = np.gradient(self.Z, self.y, self.x)
        self.pen = np.hypot(gx, gy)
        self.c1, self.c2 = c1, c2

    def alto(self, x, y):
        from scipy.ndimage import map_coordinates
        return map_coordinates(self.Z, [np.atleast_1d((np.asarray(y) - self.y[0]) / (self.y[1] - self.y[0])), np.atleast_1d((np.asarray(x) - self.x[0]) / (self.x[1] - self.x[0]))], order=1, mode='nearest')

    def lee(self, M, x, y):
        i = np.clip(((np.asarray(y) - self.y[0]) / (self.y[1] - self.y[0])).astype(int), 0, NY - 1)
        j = np.clip(((np.asarray(x) - self.x[0]) / (self.x[1] - self.x[0])).astype(int), 0, NX - 1)
        return M[i, j]

    def colores(self):
        X, Y, Z, P, n1, n2, n3, pen = self.X, self.Y, self.Z, self.P, self.n1, self.n2, self.n3, self.pen
        m = lambda a, b, k: hexa(a) + (hexa(b) - hexa(a)) * np.clip(k, 0, 1)[..., None]
        t = .5 + .9 * n2 + .35 * n3
        K = {'bosque': m('#22361a', '#45602a', t), 'montanas': m('#4a5138', '#767a5a', t), 'desierto': m('#b96f35', '#e6ab62', t + .25 * n1), 'congelado': m('#c9dcee', '#f4f9ff', t),
             'muertos': m('#3a3342', '#625a68', t), 'pantanos': m('#2f3a1c', '#5f6a31', t), 'dragon': m('#241a1b', '#4c3430', t), 'eclipse': m('#2f2348', '#5b4584', t)}
        RO = {'bosque': ('#2c2a24', '#565044'), 'montanas': ('#35343a', '#7d7b80'), 'desierto': ('#7a4022', '#b87343'), 'congelado': ('#56688a', '#9db8d6'), 'muertos': ('#2a2530', '#524a58'), 'pantanos': ('#26261a', '#4a4a30'), 'dragon': ('#171011', '#3f2b29'), 'eclipse': ('#1f1734', '#4a3a70')}
        c = np.zeros((*Z.shape, 3), np.float32)
        for r in REG:
            u = {'desierto': .75, 'congelado': .8, 'pantanos': .9}.get(r, .62)
            k = ss(u, u + .5, pen + .25 * n2)[..., None]
            c += P[r][..., None] * (K[r] * (1 - k) + m(*RO[r], .5 + .8 * n2 + .5 * n3) * k)
        # nieve de las cumbres
        ni = ss(1.45, 2.1, Z + .5 * n2) * ss(2.3, 1.1, pen + .6 * n3) * np.clip(P['montanas'] + .6 * P['congelado'], 0, 1)
        c = c * (1 - ni[..., None]) + hexa('#eef3fb') * ni[..., None]
        # caminos que unen las regiones
        s = 9.
        C = self.C
        for a, b, des in (('bosque', 'montanas', -2.6), ('montanas', 'desierto', -2.8), ('desierto', 'congelado', -2.4), ('montanas', 'pantanos', 0), ('bosque', 'muertos', 0), ('muertos', 'pantanos', .4), ('pantanos', 'dragon', .5), ('desierto', 'dragon', 0), ('dragon', 'eclipse', -1.5)):
            p, q = np.array(C[a]), np.array(C[b])
            if a == 'dragon':
                q = q + np.array([-3.2, 1.4])
            med = (p + q) / 2 + np.array([0 if des else 1.1, des])
            d = linea(self.X, self.Y, [p + [0, -1.2 * bool(des)], (p + med) / 2 + [.3, .2 * des], med, (med + q) / 2 + [-.2, .2 * des], q + [0, -1.2 * bool(des)]], .10 * n2)
            k = ss(.17, .09, d) * ss(1.3, .5, pen) * .75
            c = c * (1 - k[..., None]) + (c * .35 + hexa('#a58a62') * .62) * k[..., None]
        # orillas húmedas
        o = ss(.16, .0, np.abs(Z - .02)) * P['pantanos']
        c = c * (1 - .55 * o[..., None])
        h = self.hielo[..., None]
        c = c * (1 - h) + hexa('#79c3ea') * h
        rug = np.clip(.88 - .55 * self.hielo - .2 * ni, .1, 1)
        return np.clip(c, 0, 1), rug


def coloca(M):
    al = np.random.default_rng(7)
    alt = {}

    def pon(c, n, x, y, alto, giro=None, hunde=.02, **k):
        if (c, n) not in alt:
            V = L.conjunto(c)[n][0]; mx = V[:, 1].max()
            if n + '_hojas' in L.conjunto(c):
                mx = max(mx, L.conjunto(c)[n + '_hojas'][0][:, 1].max())
            elif not n.startswith(('arbol', 'mangle', 'coloso', 'drakkar', 'barca')):   # lo que es más ancho que alto cuenta por su ancho
                mx = max(mx, .8 * np.ptp(V[:, 0]), .8 * np.ptp(V[:, 2]))
            alt[c, n] = float(mx)
        z = float(M.alto(x, y)[0]) if 'z' not in k else k.pop('z')
        return L.pieza(c, n, (x, y, z - hunde * alto), al.random() * 360 if giro is None else giro, alto / alt[c, n], **k)

    def esparce(r, n, piezas, h, sep=.25, pen=.8, zmin=-9., zmax=9., radio=None, evita=(), semilla=0, **k):
        """Siembra n piezas en la región, evitando pendientes, agua y los sitios de evita [(x, y, r)]."""
        q = np.random.default_rng(100 + semilla + REG.index(r)); cx, cy = M.C[r]
        pu, hechos, int_ = [], 0, 0
        while hechos < n and int_ < n * 40:
            int_ += 1
            if radio:
                a, d = q.random() * 2 * np.pi, radio[0] + (radio[1] - radio[0]) * math.sqrt(q.random())
                x, y = cx + math.cos(a) * d, cy + math.sin(a) * d * 1.45
            else:
                x, y = cx + (q.random() - .5) * 9.4, cy + (q.random() - .5) * 13.4
            if M.lee(M.P[r], x, y) < .5 + .4 * q.random():
                continue
            z = float(M.alto(x, y)[0])
            if not zmin < z < zmax or M.lee(M.pen, x, y) > pen or M.lee(M.rio, x, y) > .1 or M.lee(M.hielo, x, y) > .1 or M.lee(M.lava, x, y) > .05:
                continue
            if any((x - a) ** 2 + (y - b) ** 2 < rr * rr for a, b, rr in evita) or any((x - a) ** 2 + (y - b) ** 2 < sep * sep for a, b in pu[-400:]):
                continue
            pu.append((x, y)); hechos += 1
            c, nn = piezas[int(q.integers(len(piezas)))]
            pon(c, nn, x, y, h * (.72 + .6 * q.random()), **k)
        return pu

    piedra = lambda a, b, e=3.: L.material_roca(hexa(a), hexa(b), e, .6)
    ven = L.material_luz((1, .50, .16), 11)
    C = M.C

    # ── Bosque de los Condenados: árboles cerrados, tres gigantes y una torre en ruinas
    x, y = C['bosque']
    GIG = ((-1.9, 1.4, 3.1), (1.7, 2.3, 2.7), (-.6, -1.2, 2.6), (-2.7, -2.6, 2.3), (2.3, -1.3, 2.2), (.6, -3.1, 2.0), (-3.0, 3.9, 2.4), (.2, 4.0, 2.3))
    for k, (dx, dy, h) in enumerate(GIG):
        pon('bosque', ('arbol_c', 'arbol_a', 'arbol_b')[k % 3], x + dx, y + dy, h, tono=.5, tono_hojas=.42, tinte_hojas=(.07, .24, .07, .8))
    gig = [(x + dx, y + dy, .62) for dx, dy, _ in GIG]
    for dx, dy, f in ((-1.5, .9, 60), (1.3, 1.7, 60), (-.2, -1.8, 60), (2.0, -2.0, 45), (-2.3, -3.1, 45), (.5, .6, 70), (-2.6, 3.3, 45), (.6, 3.4, 45)):
        L.foco('POINT', (x + dx, y + dy, float(M.alto(x + dx, y + dy)[0]) + .35), (x, y, 0), (.22, 1, .28), f, .15)
    esparce('bosque', 330, [('bosque', 'arbol_a'), ('bosque', 'arbol_b'), ('bosque', 'arbol_b'), ('bosque', 'arbol_c')], .92, .30, 1.3, evita=gig + [(x + .4, y + 1.2, .8)], tono=.6, tono_hojas=.62, tinte_hojas=(.11, .25, .07, .7))
    esparce('bosque', 90, [('bosque', 'arbusto'), ('bosque', 'zarza'), ('bosque', 'roca_a')], .26, .25, 1.2, semilla=3, tono=.7, tono_hojas=.6)
    o = L.Obra(5); z = float(M.alto(x + .4, y + 1.2)[0]); cc = (x + .4, y + 1.2, z)
    o.torre((x + .4, y + 1.2, z - .1), .26, 1.7, rota=.25, ventanas=3); o.torre((x + .95, y + 1.0, z - .1), .16, .9, aguja=.5, ventanas=2); o.muro((x - .1, y + .9), (x + 1.1, y + .7), z - .1, .32, .10)
    o.agranda(cc, 1.5); o.levanta(piedra('#6a6a5c', '#2f3029'), L.material_luz((.45, 1, .35), 9))

    # ── Montañas de Hierro: bastión con chimeneas, puente y pinos
    x, y = C['montanas']
    esparce('montanas', 210, [('montanas', 'pino_a'), ('montanas', 'pino_b')], .50, .22, 1.1, zmax=1.6, tono=.7, tono_hojas=.55)
    esparce('montanas', 46, [('montanas', 'roca_a'), ('montanas', 'risco_a')], .24, .4, 1.6, semilla=5, tono=.6)
    o = L.Obra(6); bx, by = x - .1, y - 1.7; z = float(M.alto(bx, by)[0]) - .15
    o.caja((bx, by, z - .5), (2.1, 1.1, 1.0), 4, .95); o.muro((bx - 1.1, by - .6), (bx + 1.1, by - .6), z + .4, .42, .14)
    for dx, dy, r, h, a in ((-1.1, -.6, .17, 1.15, .45), (1.1, -.6, .17, 1.1, .45), (-.5, .1, .20, 1.7, .6), (.5, .15, .24, 2.0, .7), (0, .4, .16, 1.5, .5), (-1.0, .4, .13, 1.2, .4)):
        o.torre((bx + dx, by + dy, z + .3), r, h, aguja=a, ventanas=4)
    o.caja((bx, by, z + .4), (1.2, .7, .7)); o.puente((bx + 1.1, by - .4), (bx + 2.9, by - 1.1), z + .55, 1.2, .16, 5)
    o.agranda((bx, by, z + .2), 1.45); o.levanta(piedra('#8a868c', '#3a383f'), ven)
    for dx, dy in ((0, -1.15), (.85, -1.1), (-.85, -1.1)):
        L.foco('POINT', (bx + dx, by + dy, z + 1.0), (bx, by, 0), (1, .42, .12), 30, .1)

    # ── Desierto de las Cenizas: pirámides, templo, columnas
    x, y = C['desierto']
    o = L.Obra(7)
    for dx, dy, t in ((-.9, 1.2, 2.9), (1.5, 2.3, 2.0), (.75, -.1, 1.3)):
        px, py = x + dx, y + dy; z = float(M.alto(px, py)[0]) - .15
        n = 13
        for k in range(n):
            o.caja((px, py, z + t * .68 * k / n), (t * (1 - k / n), t * (1 - k / n), t * .68 / n * 1.02), 8)
    z = float(M.alto(x - 1.7, y - 1.5)[0]) - .05
    o.caja((x - 1.7, y - 1.3, z), (1.5, .8, .12)); o.caja((x - 1.7, y - 1.1, z + .1), (1.2, .5, .55), 0, .9)
    for k in range(7):
        o.torno((x - 2.35 + k * .22, y - 1.66, z + .1), [(.055, 0), (.045, .05), (.045, .5), (.065, .56)], 8)
    o.caja((x - 1.7, y - 1.66, z + .65), (1.5, .16, .09))
    o.levanta(piedra('#d7a368', '#8a5230', 2.2), ven)
    for dx, dy in ((-2.5, -2.2), (-.9, -2.2), (2.3, .6), (1.9, -.9)):
        pon('desierto', 'coloso' if dx < 0 else 'columna', x + dx, y + dy, .80 if dx < 0 else .5, 0 if dx < 0 else None, tono=.95)
    esparce('desierto', 30, [('desierto', 'risco_a'), ('desierto', 'risco_b'), ('desierto', 'roca_a')], .34, .6, 2., radio=(2.9, 4.6), tono=.6)
    esparce('desierto', 60, [('desierto', 'palmera'), ('desierto', 'cactus'), ('desierto', 'cactus'), ('desierto', 'columna_rota'), ('desierto', 'arbusto')], .33, .45, .7, semilla=4, tono=.9, tono_hojas=.9, evita=[(x - .9, y + 1.3, 1.6), (x + 1.35, y + 2.35, 1.2), (x + .55, y + .2, .8), (x - 1.7, y - 1.3, 1.0)])

    # ── Reino Congelado: palacio de hielo, pinos nevados, agujas de hielo
    x, y = C['congelado']
    o = L.Obra(8); bx, by = x + .35, y + 1.0; z = float(M.alto(bx, by)[0]) - .1
    o.caja((bx, by, z), (1.5, .9, .7), 0, .92); o.muro((bx - 1.3, by - .75), (bx + 1.3, by - .75), z, .38, .12)
    for dx, dy, r, h, a in ((0, .1, .25, 1.9, 1.5), (-.55, 0, .18, 1.4, 1.1), (.55, 0, .18, 1.45, 1.1), (-.3, .45, .13, 1.7, .9), (.3, .45, .13, 1.75, .9), (-1.3, -.75, .15, .85, .7), (1.3, -.75, .15, .85, .7), (-.95, .3, .12, 1.0, .8), (.95, .3, .12, 1.0, .8)):
        o.torre((bx + dx, by + dy, z), r, h, aguja=a, ventanas=4)
    o.agranda((bx, by, z), 1.35); o.levanta(L.material_roca(hexa('#a9cdec'), hexa('#3f6a9c'), 2.5, .4, rug=.35), L.material_luz((.35, .75, 1), 13))
    esparce('congelado', 190, [('congelado', 'pino_a'), ('congelado', 'pino_b')], .52, .26, 1.0, evita=[(bx, by, 2.1)], tono=.9, tono_hojas=.95)
    esparce('congelado', 46, [('congelado', 'hielo_a'), ('congelado', 'hielo_b'), ('congelado', 'roca_a')], .30, .45, 1.8, semilla=6, evita=[(bx, by, 2.1)], tono=.8)
    pon('congelado', 'drakkar', x - 1.3, y - 3.3, .55, 40)

    # ── Ciudad de los Muertos: catedral, barrios y camposanto
    x, y = C['muertos']
    o = L.Obra(9); bx, by = x, y + .7; z = float(M.alto(bx, by)[0]) - .08
    o.caja((bx, by + .25, z), (.75, 1.7, .95)); o.caja((bx, by + .25, z + .95), (.75, 1.7, .55), 0, .15); o.caja((bx, by + .5, z), (1.6, .55, .8)); o.caja((bx, by + .5, z + .8), (1.6, .55, .4), 0, .2)
    for dx, dy, r, h, a in ((-.42, -.65, .20, 1.75, 1.2), (.42, -.65, .20, 1.75, 1.2), (0, .5, .17, 1.9, 1.3), (-.85, .5, .10, .9, .6), (.85, .5, .10, .9, .6), (-.42, 1.1, .09, 1.0, .5), (.42, 1.1, .09, 1.0, .5)):
        o.torre((bx + dx, by + dy, z), r, h, aguja=a, ventanas=4)
    for k in range(7):
        for s in (-1, 1):
            o.ventana((bx + s * .385, by - .4 + k * .22, z + .35), (s, 0), .08, .32)
    o.agranda((bx, by, z), 1.55)
    q = np.random.default_rng(5); ca = []
    for k in range(210):
        a, d = q.random() * 2 * np.pi, 1.75 + 2.1 * math.sqrt(q.random())
        px, py = bx + math.cos(a) * d, by - .4 + math.sin(a) * d * 1.25
        if M.lee(M.P['muertos'], px, py) < .85 or any((px - u) ** 2 + (py - v) ** 2 < .13 for u, v in ca) or abs(px - bx) < .22 and py < by:
            continue
        ca.append((px, py)); zz = float(M.alto(px, py)[0]) - .03; g = q.integers(4) * 22.5 + 8 * q.random(); w, f, h = .22 + .12 * q.random(), .20 + .1 * q.random(), .22 + .25 * q.random()
        if q.random() < .12:
            o.torre((px, py, zz), .10, .6 + .4 * q.random(), aguja=.4, ventanas=2, pinaculos=False)
        else:
            o.caja((px, py, zz), (w, f, h), g); o.caja((px, py, zz + h), (w * 1.08, f * 1.08, h * .75), g, .12)
            o.ventana((px, py - f * .56, zz + h * .35), (0, -1), .05, .11)
    o.levanta(piedra('#655c70', '#2b2534'), L.material_luz((1, .36, .22), 10))
    esparce('muertos', 120, [('muertos', 'lapida_a'), ('muertos', 'lapida_b'), ('muertos', 'lapida_c'), ('muertos', 'angel')], .22, .18, .6, semilla=8, radio=(3.0, 4.6), tono=.55)
    esparce('muertos', 60, [('muertos', 'arbol_a'), ('muertos', 'arbol_b')], .62, .45, .9, semilla=9, radio=(2.6, 4.8), tono=.7)
    esparce('muertos', 12, [('muertos', 'mausoleo'), ('muertos', 'ruina')], .30, .8, .6, semilla=10, radio=(3.0, 4.4), tono=.5)

    # ── Pantanos Oscuros: palafitos, mangles, pasarelas
    x, y = C['pantanos']
    esparce('pantanos', 84, [('pantanos', 'mangle'), ('pantanos', 'arbol_a'), ('pantanos', 'mangle')], .85, .50, 1.4, evita=[(x + dx, y + dy, .55) for dx, dy in ((-.9, .6), (.7, 1.3), (1.5, -.5), (-.2, -1.3), (-1.9, -.9), (.4, .1))], zmin=-.06, zmax=.5, tono=.6, tono_hojas=.62, tinte_hojas=(.16, .22, .06, .55))
    esparce('pantanos', 90, [('pantanos', 'juncos'), ('pantanos', 'nenufares')], .20, .22, 1.2, zmin=-.35, zmax=.05, semilla=11, tono_hojas=.7, hunde=-.3)
    esparce('pantanos', 26, [('pantanos', 'seta_gigante'), ('pantanos', 'risco_a'), ('pantanos', 'roca_a')], .42, .6, 1., zmin=0., semilla=12, tono=.8)
    for dx, dy, h, g in ((-.9, .6, .78, 20), (.7, 1.3, .70, -30), (1.5, -.5, .66, 60), (-.2, -1.3, .78, 0), (-1.9, -.9, .62, 90), (.4, .1, .62, 200)):
        px, py = x + dx, y + dy
        pon('pantanos', 'choza', px, py, h, g, z=max(float(M.alto(px, py)[0]), .02), tono=.35); L.foco('POINT', (px, py - .32, .35), (px, py, 0), (1, .55, .2), 26, .06)
    o = L.Obra(11)
    for a, b in (((-.9, .6), (.4, .1)), ((.4, .1), (.7, 1.3)), ((.4, .1), (1.5, -.5)), ((.4, .1), (-.2, -1.3)), ((-.2, -1.3), (-1.9, -.9))):
        a, b = np.array(a) + (x, y), np.array(b) + (x, y); d = b - a; n = int(np.hypot(*d) / .07)
        for k in range(n):
            p = a + d * (k + .5) / n; o.caja((p[0], p[1], .16 + .01 * al.random()), (.05, .15, .018), math.degrees(math.atan2(d[1], d[0])) + al.normal() * 4)
            if k % 5 == 0:
                o.caja((p[0], p[1], -.2), (.03, .17, .42), math.degrees(math.atan2(d[1], d[0])))
    o.levanta(L.material_roca(hexa('#6b4a2c'), hexa('#33220f'), 6, .5))
    for dx, dy, g in ((-.3, -.5, 30), (1.0, .5, 100)):
        pon('pantanos', 'barca', x + dx, y + dy, .16, g, z=.03)

    # ── Fortaleza del Dragón: castillo negro en la falda del volcán, huesos
    x, y = C['dragon']
    o = L.Obra(12); bx, by = x + .1, y - .75; z = float(M.alto(bx, by)[0]) - .2
    o.caja((bx, by, z - .5), (2.3, 1.2, 1.0), 0, .94); o.muro((bx - 1.2, by - .62), (bx + 1.2, by - .62), z + .4, .45, .14); o.caja((bx, by + .1, z + .4), (1.1, .7, .9), 0, .85)
    for dx, dy, r, h, a in ((-1.2, -.62, .19, 1.2, .7), (1.2, -.62, .19, 1.2, .7), (-.5, .1, .20, 1.8, 1.0), (.5, .1, .20, 1.8, 1.0), (0, .35, .26, 2.3, 1.3), (-.95, .35, .14, 1.3, .8), (.95, .35, .14, 1.3, .8), (-.25, -.62, .11, 1.0, .5), (.25, -.62, .11, 1.0, .5)):
        o.torre((bx + dx, by + dy, z + .3), r, h, aguja=a, ventanas=4)
    o.agranda((bx, by, z + .2), 1.4); o.levanta(piedra('#5d4846', '#211819'), L.material_luz((1, .30, .06), 14))
    for dx, dy, e in ((-1.6, -1.2, 60), (1.6, -1.2, 60), (0, -1.5, 70)):
        L.foco('POINT', (bx + dx, by + dy, z + .5), (bx, by, 0), (1, .28, .06), e, .2)
    pon('dragon', 'craneo', x - 2.1, y - 2.0, .75, 25); pon('dragon', 'costillar', x - 1.3, y - 2.9, .6, 100); pon('dragon', 'torre_rota', x + 2.3, y - 1.9, .9)
    esparce('dragon', 60, [('dragon', 'risco_b'), ('dragon', 'risco_b'), ('dragon', 'risco_a'), ('dragon', 'arbol_a')], .40, .5, 2., radio=(2.2, 4.6), tono=.5)

    # ── Reino del Eclipse: islas que flotan sobre el vacío
    x, y = C['eclipse']
    ma = L.material_roca(hexa('#6a5590'), hexa('#241a3c'), 1.6, .8)
    def isla(px, py, pz, r, sem):
        q = np.random.default_rng(sem); n, m = 44, 16
        a = np.linspace(0, 2 * np.pi, n, endpoint=False); fo = 1 + .22 * np.sin(a * 2 + sem) + .14 * np.sin(a * 5 + sem * 2) + .07 * q.normal(size=n)
        V, T = [(px, py, pz + .03)], []
        ru = np.array([np.convolve(np.r_[z_, z_, z_], np.ones(5) / 5, 'same')[n:2 * n] for z_ in q.normal(size=(m + 1, n))]) * 1.6
        for j in range(1, m + 1):
            t = j / m
            rr, zz = (t / .35, .04 * math.sin(j)) if t <= .35 else ((1 - (t - .35) / .65) ** .62, -((t - .35) / .65) ** 1.25 * 1.75)
            for i in range(n):
                e = 1 + .16 * (ru[j, i] * .5 + ru[m // 2, i]) if t > .35 else 1
                V.append((px + math.cos(a[i]) * r * rr * fo[i] * e, py + math.sin(a[i]) * r * rr * fo[i] * .85 * e, pz + zz * r * (.8 + .35 * fo[i])))
        for i in range(n):
            T.append((0, 1 + i, 1 + (i + 1) % n, 1 + (i + 1) % n))
            for j in range(m - 1):
                b = 1 + j * n; T.append((b + i, b + n + i, b + n + (i + 1) % n, b + (i + 1) % n))
        L.malla('isla', np.array(V), np.array(T), mat=ma, ejes=False, suave=False)
    isla(x + .1, y - .1, .9, 2.35, 3)
    islas = ((-2.6, 2.5, .5, .62), (2.5, 2.7, .9, .6), (-1.9, -2.6, .2, .8), (1.9, -2.5, .6, .75), (2.7, .3, 1.5, .5), (-2.9, .2, .1, .5), (.2, -3.9, .0, .7), (.3, 4.1, .6, .55), (3.1, -4.4, .2, .5), (-3.0, 4.2, .2, .4), (-3.1, -4.5, -.2, .5))
    for k, (dx, dy, dz, r) in enumerate(islas):
        isla(x + dx, y + dy, dz, r, 20 + k)
        for s in range(3):
            a = al.random() * 6.28; n = ['cristal_a', 'cristal_b', 'columna', 'arbol_a', 'monolito'][int(al.integers(5))]
            pon('eclipse', n, x + dx + math.cos(a) * r * .5, y + dy + math.sin(a) * r * .4, .30 + .3 * al.random(), z=dz)
    o = L.Obra(13); bx, by, z = x + .1, y + .4, .88
    o.caja((bx, by, z), (1.2, .8, .22)); o.caja((bx, by, z + .2), (.85, .6, .7), 0, .9)
    for dx, dy, r, h, a in ((0, .1, .21, 1.6, 1.7), (-.42, 0, .14, 1.2, 1.1), (.42, 0, .14, 1.2, 1.1), (-.75, -.2, .10, .7, .7), (.75, -.2, .10, .7, .7), (-.2, .35, .10, 1.4, .9), (.2, .35, .10, 1.4, .9)):
        o.torre((bx + dx, by + dy, z), r, h, aguja=a, ventanas=3)
    o.agranda((bx, by, z), 1.65); o.levanta(piedra('#43345f', '#130c22'), L.material_luz((.85, .45, 1), 16))
    for dx, dy, n, h in ((-1.7, -.6, 'cristal_a', .6), (1.75, -.7, 'cristal_b', .5), (-1.5, .9, 'monolito', .6), (1.6, .8, 'arco_roto', .6), (-.45, -1.35, 'estatua', .5), (.65, -1.35, 'estatua', .5)):
        pon('eclipse', n, x + dx, y + dy, h, z=.9)


def terreno():
    import bpy
    M = Mundo()
    s = L.nueva(W, H, A.muestras, True, 4)
    bg = s.world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (*hexa('#8f9ac8'), 1); bg.inputs[1].default_value = .42
    cam = L.camara(s, (0, -40 * math.cos(INC), 40 * math.sin(INC)), (0, 0, 0), 30)
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = AX
    c, rug = M.colores()
    T = L.Mat('suelo')
    b = T.n('BsdfPrincipled')
    at = T.n('Attribute', attribute_name='C'); T.une(at.outputs['Color'], b.inputs['Base Color'])
    ar = T.n('Attribute', attribute_name='rug'); T.une(ar.outputs['Fac'], b.inputs['Roughness'])
    co = T.n('TexCoord'); no = T.n('TexNoise'); no.inputs['Scale'].default_value = 9; no.inputs['Detail'].default_value = 8; no.inputs['Roughness'].default_value = .68
    bu = T.n('Bump'); bu.inputs['Strength'].default_value = .55; bu.inputs['Distance'].default_value = .06
    T.une(co.outputs['Object'], no.inputs['Vector']); T.une(no.outputs[0], bu.inputs['Height']); T.une(bu.outputs[0], b.inputs['Normal'])
    la = T.n('Attribute', attribute_name='lava'); rl = T.n('ValToRGB'); e = rl.color_ramp.elements
    e[0].position = .30; e[0].color = (0, 0, 0, 1); e[1].position = 1; e[1].color = (1, .48, .10, 1)
    q = e.new(.45); q.color = (.45, .03, .004, 1); q = e.new(.72); q.color = (1, .16, .02, 1)
    fl = T.n('TexNoise'); fl.inputs['Scale'].default_value = 5; T.une(co.outputs['Object'], fl.inputs['Vector'])
    mu = T.n('MapRange'); mu.inputs[1].default_value = .3; mu.inputs[2].default_value = .7; mu.inputs[3].default_value = .65; mu.inputs[4].default_value = 1.1
    T.une(fl.outputs[0], mu.inputs[0]); mm = T.n('Math', operation='MULTIPLY'); T.une(la.outputs['Fac'], mm.inputs[0]); T.une(mu.outputs[0], mm.inputs[1])
    T.une(mm.outputs[0], rl.inputs[0]); T.une(rl.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 7
    mt = T.fin(b)
    o = L.rejilla(M.X, M.Y, M.Z, mt, marca=M.lava)
    me = o.data
    me.color_attributes.new('C', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([c, np.ones((*c.shape[:2], 1), np.float32)], 2).astype(np.float32).ravel())
    me.attributes.new('rug', 'FLOAT', 'POINT').data.foreach_set('value', rug.astype(np.float32).ravel())
    # agua del pantano y del río
    ag = L.Mat('agua'); b = ag.n('BsdfPrincipled'); b.inputs['Base Color'].default_value = (*hexa('#3a5a48'), 1); b.inputs['Roughness'].default_value = .14
    co = ag.n('TexCoord'); no = ag.n('TexNoise'); no.inputs['Scale'].default_value = 7; bu = ag.n('Bump'); bu.inputs['Strength'].default_value = .12
    ag.une(co.outputs['Object'], no.inputs['Vector']); ag.une(no.outputs[0], bu.inputs['Height']); ag.une(bu.outputs[0], b.inputs['Normal'])
    L.malla('agua', np.array([(-10, -13, 0), (1.6, -13, 0), (1.6, 8, 0), (-10, 8, 0)], float), np.array([(0, 1, 2, 3)]), mat=ag.fin(b), ejes=False, suave=False)
    coloca(M)
    L.foco('SUN', (-9, 5, 9), (0, 0, 0), hexa('#ffe0b8'), 4.6, .03)
    L.foco('SUN', (9, -6, 8), (0, 0, 0), hexa('#8ea2ff'), .9, .4)
    cx, cy = M.C['dragon']
    L.foco('POINT', (cx, cy + 1.7, 4.3), (cx, cy, 0), (1, .25, .05), 420, .4)
    cx, cy = M.C['eclipse']
    L.foco('POINT', (cx, cy - 1, -3.2), (cx, cy, 0), (.55, .25, 1), 900, 1.5)
    for dx, dy, f in ((-1.5, -1.6, 90), (1.6, -1.5, 90), (.1, -2.2, 110)):
        L.foco('POINT', (cx + dx, cy + dy, 2.6), (cx, cy, 0), (.72, .50, 1), f, .3)
    a = L.pinta(s, A.tmp + '/terreno.exr')
    d = L.distancia(s, A.tmp + '/terreno_d.exr')
    np.savez(A.tmp + '/terreno.npz', a=a.astype(np.float16), d=np.minimum(d, 6e4).astype(np.float32))


def monta():
    q = np.load(A.tmp + '/terreno.npz'); a, d = q['a'].astype(np.float32), q['d']
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    px, py = xx / W, yy / H
    # altura de cada píxel: la cámara es ortográfica
    z = (40 - d) * math.sin(INC) + (.5 - py) * 18. * math.cos(INC)
    R = lambda e, s, o=6, **k: ruido(H, W, e, s, o, .55, **k)
    n1, n2 = R(6, 51, wx=R(4, 52, 3), wy=R(4, 53, 3)), R(13, 54, wx=R(6, 55, 3) * 1.5)
    # cercanía al centro de cada región, para el tinte y la bruma de las fronteras
    w = {}
    for r in REG:
        cx, cy = SITIO[r]
        w[r] = np.exp(-(((px - cx + .05 * n1 + .025 * n2) / .125) ** 2 + ((py - cy + .09 * n2 + .05 * n1) / .235) ** 2) ** 1.25)
    t = sum(w.values()) + 1e-3
    v = {r: L.borra(w[r] ** .45, .018 * W) for r in REG}; tv = sum(v.values()) + 1e-4     # mezcla suave para tintes y brumas
    TIN = {'bosque': ('#8fb37a', '#3d7a4a'), 'montanas': ('#c9cad6', '#5b6480'), 'desierto': ('#ffc78a', '#c0703a'), 'congelado': ('#b9d8ff', '#6f9fd8'), 'muertos': ('#b39bcc', '#6a4f8c'), 'pantanos': ('#b3bf7c', '#5c7148'), 'dragon': ('#ff9a78', '#9c3526'), 'eclipse': ('#c0a0ff', '#6a3fc0')}
    c = a[..., :3].copy()
    vac = hexa('#1a0f36') + hexa('#8a4bff') * (.55 * np.clip(.5 + n1 + .6 * n2, 0, 1) ** 3)[..., None] + hexa('#ff7ad0') * (.16 * np.clip(.4 + n2, 0, 1) ** 4)[..., None]
    k = ss(-1.2, -5.5, z)[..., None] * (px > .66)[..., None]
    c = c * (1 - k) + vac * k
    c = c + vac * (1 - a[..., 3:4])
    tin = sum(v[r][..., None] * (hexa(TIN[r][0]) / hexa(TIN[r][0]).mean()) for r in REG) / tv[..., None]
    c = c * (.55 + .45 * tin)
    bru = sum(v[r][..., None] * hexa(TIN[r][1]) for r in REG) / tv[..., None]
    # bruma: en las fronteras y pegada al suelo
    fr = np.clip(1 - t, 0, 1)
    nie = np.clip(ss(.50, 1.0, fr + .55 * n1 + .25 * n2), 0, 1) * .80
    ba = np.exp(-np.maximum(z - .1, 0) / .55) * np.clip(.12 + .55 * n2 + .25 * n1, 0, 1) * (1 - w['desierto'] * .9) * .75
    ob = ss(.45, .95, z) * ss(.70, .76, px) * ss(.44, .52, py)                            # islas y ciudadela: por delante de la bruma y del halo
    f = (np.clip(1 - (1 - nie) * (1 - ba), 0, .93) * (1 - .9 * ob))[..., None]
    c = c * (1 - f) + (bru * .42 * (1 + .9 * n2)[..., None] + hexa('#0d0b18') * .35) * f
    # el sol negro sobre el Reino del Eclipse
    ex, ey, er = .925, .575, .0235
    e = np.hypot(px - ex, (py - ey) * 9 / 16) / er
    an = np.arctan2((py - ey) * 9 / 16, px - ex)
    hi = ruido(H, W, 1., 77, 5, .6, wx=an * 4.5, wy=np.log(e + .2) * .55) * .5 + .5
    c = c + hexa('#a56bff') * (np.where(e > .97, np.exp(-(e - 1) * .85) * (.3 + 1.2 * hi ** 2), 0) * 1.5 * (1 - .88 * ob))[..., None] + hexa('#f0dcff') * (np.where(e > .97, np.exp(-np.abs(e - 1) * 16), 0) * 3.2)[..., None]
    di = ss(1.02, .98, e)[..., None]
    c = c * (1 - di) + hexa('#07050e') * di
    c = c + L.pavesas(H, W, 130, 3, hexa('#ff7a2e'), 2.2, (.53, .55, .77, 1), (.4, 1.3), 1.)
    c = c + L.pavesas(H, W, 120, 4, hexa('#b98aff'), 2.0, (.78, .5, 1, 1), (.4, 1.2), .2)
    c = c + L.pavesas(H, W, 90, 6, hexa('#8dff7a'), 1.4, (.02, .05, .25, .5), (.4, 1.1), 0)
    c = c + L.pavesas(H, W, 160, 8, hexa('#e6f2ff'), 1.0, (.77, 0, 1, .5), (.4, 1.2), .1)
    c = L.resplandor(c, .9, .7)
    nb = ss(.40, .56, np.maximum(np.abs(px - .5), np.abs(py - .5) * .98) + .10 * n1 + .05 * n2)[..., None] * .6     # nubes que enmarcan
    c = c * (1 - nb) + (bru * .22 + hexa('#14101f') * .5) * (1 + .8 * n2)[..., None] * nb
    vi = 1 - .45 * ss(.43, .74, np.hypot((px - .5) * 1.0, (py - .5) * .80))
    g = np.clip(L.srgb(L.pelicula(np.maximum(c, 0) * 1.9 * vi[..., None])), 0, 1).astype(np.float32)
    k = W / 2048
    p = L.kuwahara(g, max(2, round(3 * k)), 5.)
    g = p * .6 + g * .4
    g = np.clip(g + (g - L.borra(g, 1.4 * k)) * .6 + (g - L.borra(g, 16 * k)) * .22, 0, 1)
    g = g * .68 + g * g * (3 - 2 * g) * .32                                               # contraste
    lu = (g @ np.array([.3, .59, .11], np.float32))[..., None]; g = np.clip(lu + (g - lu) * 1.12, 0, 1)
    from PIL import Image
    Image.fromarray((g * 255 + .5).astype(np.uint8)).save(A.sal, quality=94, subsampling=0)


if __name__ == '__main__':
    import time
    t = time.time()
    if A.solo in ('', 'terreno'):
        terreno(); print('terreno', round(time.time() - t, 1), flush=True)
    monta(); print('montaje', round(time.time() - t, 1), flush=True)
