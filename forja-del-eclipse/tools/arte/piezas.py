"""Biblioteca de piezas: ropa, armaduras, yelmos, capas y rasgos que se ajustan a cualquier cuerpo."""
import numpy as np
from esculpe import mat, luz, fuego, rot, base_y, v3, rgb, tono, Material


class Anat:
    """Medidas del cuerpo en reposo (brazos en cruz a lo largo de X, mira hacia +Z)."""

    def __init__(self, c):
        self.c = c
        V = c.v[c.vc]
        W = c.W[c.vc]
        i = c.rig.i
        self.V, self.e = V, V[:, 1].max() / 1.82
        j = c.rig.j
        self.hombro, self.codo, self.muneca = j('upperarm_l'), j('lowerarm_l'), j('hand_l')
        self.cadera, self.rodilla, self.tobillo = j('thigh_l'), j('calf_l'), j('foot_l')
        self.cuello, self.cab = j('neck_01'), j('head')
        self.pelvis, self.cintura, self.pecho = j('pelvis'), j('spine_02'), j('spine_03')
        q = V[W[:, i['head']] > .85]
        self.cmin, self.cmax = q.min(0), q.max(0)
        self.menton = float(q[:, 1].min())
        self.cc = v3(0, (self.cmin[1] + self.cmax[1]) / 2, (self.cmin[2] + self.cmax[2]) / 2)
        self.cr = (self.cmax - self.cmin) / 2
        self._tor = V[W[:, [i[h] for h in ('pelvis', 'spine_01', 'spine_02', 'spine_03')]].sum(1) > .45]
        self.dedos = float(V[:, 0].max())

    def torso(self, y):
        """Centro en Z y semiejes (x, z) del tronco a una altura."""
        d = np.abs(self._tor[:, 1] - y)
        q = self._tor[d < max(.02 * self.e, np.sort(d)[11] + 1e-6)]
        x = q[np.abs(q[:, 0]) < self.hombro[0] * .98]
        x = x if len(x) > 6 else q
        return (x[:, 2].min() + x[:, 2].max()) / 2, np.abs(x[:, 0]).max(), (x[:, 2].max() - x[:, 2].min()) / 2

    def j(self, n):
        return self.c.rig.j(n)

    def frente(self, y, x=0.):
        q = self._tor[(np.abs(self._tor[:, 1] - y) < .025 * self.e) & (np.abs(np.abs(self._tor[:, 0]) - abs(x)) < .03 * self.e)]
        return float(q[:, 2].max()) if len(q) else self.torso(y)[0] + self.torso(y)[2]

    def espalda(self, y, x=0.):
        q = self._tor[(np.abs(self._tor[:, 1] - y) < .025 * self.e) & (np.abs(np.abs(self._tor[:, 0]) - abs(x)) < .03 * self.e)]
        return float(q[:, 2].min()) if len(q) else self.torso(y)[0] - self.torso(y)[2]

    def _corte(self, eje, valor, zona):
        """Vértices cercanos a un plano, ampliando el margen si la malla es dispersa."""
        d = np.abs(self.V[:, eje] - valor)
        for k in (.012, .02, .032, .05, .08):
            q = self.V[zona & (d < k * self.e)]
            if len(q) >= 8:
                return q
        return self.V[zona][np.argsort(d[zona])[:8]]

    def brazo(self, t):
        """t: 0 hombro, 1 codo, 2 muñeca → centro, radio."""
        a, b = (self.hombro, self.codo) if t < 1 else (self.codo, self.muneca)
        p = a + (b - a) * (t if t < 1 else t - 1)
        q = self._corte(0, p[0], np.abs(self.V[:, 1] - p[1]) < .13 * self.e)
        c = (q.min(0) + q.max(0)) / 2
        r = (q.max(0) - q.min(0)) / 2
        return v3(p[0], c[1], c[2]), float((r[1] + r[2]) / 2)

    def pierna(self, t):
        """t: 0 cadera, 1 rodilla, 2 tobillo → centro, radio."""
        a, b = (self.cadera, self.rodilla) if t < 1 else (self.rodilla, self.tobillo)
        p = a + (b - a) * (t if t < 1 else t - 1)
        q = self._corte(1, p[1], (self.V[:, 0] > .004) & (np.abs(self.V[:, 0] - p[0]) < .14 * self.e))
        c = (q.min(0) + q.max(0)) / 2
        r = (q.max(0) - q.min(0)) / 2
        return v3(c[0], p[1], c[2]), float((r[0] + r[2]) / 2)


# ───────────────────────── contornos 2D ─────────────────────────
def poli(*p, esp=False):
    """Polígono; con esp=True se completa por simetría en X."""
    p = [tuple(q) for q in p]
    if esp:
        p = p + [(-x, y) for x, y in reversed(p) if abs(x) > 1e-9]
    a = sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
    return np.array(p if a > 0 else p[::-1], float)


def curva(p, n=6):
    """Suaviza una línea de puntos con una curva Catmull-Rom."""
    p = np.asarray(p, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    o = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
            o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    o.append(p[-1])
    return np.array(o)


def estrella(n, r1, r2, giro=0.):
    a = np.arange(2 * n) * np.pi / n + np.radians(giro) + np.pi / 2
    r = np.where(np.arange(2 * n) % 2 == 0, r1, r2)
    return np.stack([np.cos(a) * r, np.sin(a) * r], 1)


def disco(r, n=24, rx=1.):
    a = np.arange(n) * 2 * np.pi / n
    return np.stack([np.cos(a) * r * rx, np.sin(a) * r], 1)


def luna(r, g=.45, n=18):
    """Media luna abierta hacia arriba."""
    a = np.linspace(np.radians(200), np.radians(-20), n)
    e = np.stack([np.cos(a) * r, np.sin(a) * r * -1], 1)
    i = np.stack([np.cos(a[::-1]) * r * (1 - .12), np.sin(a[::-1]) * r * -(1 - g) + r * g * .35], 1)
    return poli(*np.concatenate([e, i[1:-1]]))


def ala(l=1., n=5, caida=.55):
    """Ala estilizada con plumas escalonadas, hacia +X."""
    p = [(0, .10), (.18, .30), (.45, .42), (1.0, .55)]
    for i in range(n):
        t = i / n
        x, y = 1.0 - t * .82, .55 - t * .30
        p += [(x - .02, y - caida * (.42 + .3 * t)), (x - .105, y - .16 - .12 * t)]
    p += [(0, -.12)]
    return poli(*(np.array(p) * l))


EMBLEMAS = {
    'sol': lambda r: estrella(8, r, r * .62), 'estrella': lambda r: estrella(4, r, r * .36), 'luna': lambda r: luna(r), 'rombo': lambda r: poli((0, r), (r * .62, 0), (0, -r), esp=True),
    'cruz': lambda r: poli((.16 * r, r), (.16 * r, .36 * r), (.62 * r, .36 * r), (.62 * r, .04 * r), (.16 * r, .04 * r), (.1 * r, -r), esp=True),
    'martillo': lambda r: poli((.62 * r, .85 * r), (.62 * r, .28 * r), (.14 * r, .28 * r), (.12 * r, -r), esp=True),
    'hoja': lambda r: poli((0, r), (.34 * r, .45 * r), (.44 * r, 0), (.22 * r, -.55 * r), (0, -r), esp=True),
    'garra': lambda r: poli((.5 * r, .8 * r), (.62 * r, .1 * r), (.25 * r, -.2 * r), (.12 * r, -r), (0, -.35 * r), esp=True),
    'llama': lambda r: poli((0, r), (.16 * r, .5 * r), (.42 * r, .62 * r), (.5 * r, 0), (.34 * r, -.6 * r), (0, -r), esp=True),
}


# ───────────────────────── cuerpo ─────────────────────────
def piel(m, a, tono_='#d9a98a', malla='piel', off=0.):
    """Piel con cabeza y manos en detalle fino."""
    p = m.parte(tono_ if isinstance(tono_, Material) else mat('piel', tono_), piel='cuerpo', malla=malla, k=.004)
    p.cuerpo(off).cuerpo(off, 'cabeza').cuerpo(off, 'manos')
    return p


def ojos(m, a, iris='#4a7ab0', blanco='#e9e6df', brillo=0., malla='piel', piel_='head'):
    c, r = a.c.ojos['l']
    b = m.parte(mat('liso', blanco, sucio=.1, desgaste=0, rug=.18, var=.05), piel=piel_, malla=malla, sim=True)
    b.elipse(c, r * 1.0)
    d = v3(.0, .0, 1.)
    b.elipse(c + d * r, r * .46, op='p', mat=luz(iris, brillo) if brillo else mat('liso', iris, sucio=0, rug=.12, var=.3), bl=.0004)
    if not brillo:
        b.elipse(c + d * r, r * .2, op='p', mat=mat('liso', '#050505', rug=.1, var=0), bl=.0003)
    return b


def cejas(m, p, a, color='#3a2618', grosor=1., enfado=0.):
    """Cejas y labios pintados sobre la piel."""
    c, r = a.c.ojos['l']
    e = a.e
    y, z = c[1] + r * 1.35, c[2] + r * 1.1
    p.tubo((c[0] - .018 * e, y - .002 * e - enfado * .006 * e, z), (c[0] + .004 * e, y + .012 * e, z), (c[0] + .024 * e, y + (enfado - .3) * .006 * e, z - .008 * e), .0046 * e * grosor, .0018 * e, op='p', mat=mat('pelo', color, frec=4, rel=.1), rel=.0012 * e, bl=.0012 * e, sim=True)
    return p


def labios(m, p, a, color='#b06a5a'):
    q = a.c.rig.j('head')
    c, r = a.c.ojos['l']
    y = c[1] - .071 * a.e
    z = a.cmax[2] - .02 * a.e
    p.elipse((0, y, z), (.026 * a.e, .0085 * a.e, .03 * a.e), op='p', mat=mat('piel', color, frec=2, rug=.4), bl=.002 * a.e)
    return p


# ───────────────────────── ropa ajustada ─────────────────────────
def camisa(m, a, mt, mangas=1.9, off=.006, malla='pecho', cuello=True, y0=None):
    """Prenda ceñida del torso; mangas: 0 sin manga, 1 codo, 2 muñeca."""
    e = a.e
    p = m.parte(mt, piel='cuerpo', malla=malla)
    p.cuerpo(off * e)
    x = a.brazo(min(1.99, mangas))[0][0] if mangas > 0 else a.hombro[0] - .012 * e
    yb = y0 if y0 is not None else a.pelvis[1] - .02 * e
    yt = a.cuello[1] + (.005 if cuello else -.035) * e
    p.caja((0, (yb + yt) / 2, 0), (x, (yt - yb) / 2, .5), op='&')
    p.cil((0, yt - .06 * e, a.cuello[2] + .012 * e), (0, yt + .1, a.cuello[2] + .02 * e), .062 * e, op='-')
    if mangas > 0:  # remate de la manga
        p.plano((x - .012 * e, 0, 0), (-1, 0, 0), op='p', mat=None, rel=.003 * e, sim=True)
    return p


def pantalon(m, a, mt, hasta=1.95, off=.007, malla='pantalones', suelto=0.):
    e = a.e
    p = m.parte(mt, piel='cuerpo', malla=malla, k=.02 * e)
    p.cuerpo(off * e)
    if suelto:
        for t in (.35, .8, 1.35):
            c, r = a.pierna(t)
            p.elipse(c, (r * (1.02 + suelto), .16 * e, r * (1.05 + suelto)), sim=True, hueso='thigh_l' if t < 1 else 'calf_l')
    y0, y1 = a.pierna(min(1.99, hasta))[0][1], a.pelvis[1] + .085 * e
    p.caja((0, (y0 + y1) / 2, 0), (.5, (y1 - y0) / 2, .5), op='&')
    return p


def franja(m, a, mt, p0, n, ancho, off=.012, malla='pecho', piel_='cuerpo', borde=None, liso=False, corta=None, rel=0.):
    """Correa o cinta que rodea el cuerpo siguiendo un plano (punto y normal)."""
    e = a.e
    n = np.asarray(n, float) / np.linalg.norm(n)
    p0 = np.asarray(p0, float)
    p = m.parte(mt, piel=piel_, malla=malla)
    p.cuerpo(off * e, liso)
    p.plano(p0 + n * ancho / 2, n, op='&').plano(p0 - n * ancho / 2, -n, op='&')
    if corta:
        p.caja(corta[0], corta[1], .004, op='&')
    if borde is not None:
        p.plano(p0 + n * (ancho / 2 - .006 * e), -n, op='p', mat=borde, rel=.002 * e)
        p.plano(p0 - n * (ancho / 2 - .006 * e), n, op='p', mat=borde, rel=.002 * e)
    return p


def hebilla(m, a, mt, c, r=.035, forma='rombo', gema=None, malla='pecho', hueso='pelvis', R=None):
    e = a.e
    p = m.parte(mt, hueso=hueso, malla=malla, s=.004)
    R = np.eye(3) if R is None else R
    p.prisma(EMBLEMAS[forma](r * e) if isinstance(forma, str) else forma, c, .009 * e, R, bisel=.8)
    if gema:
        g = m.parte(gema, hueso=hueso, malla=malla, s=.004)
        g.elipse(np.asarray(c) + R @ v3(0, 0, .009 * e), v3(.42, .42, .3) * r * e, R)
    return p


def cinturon(m, a, mt, metal=None, ancho=.055, y=None, off=.016, forma='rombo', gema=None, bolsas=0, malla='pecho', borde=None):
    e = a.e
    y = a.pelvis[1] + .075 * e if y is None else y
    franja(m, a, mt, (0, y, 0), (0, 1, 0), ancho * e, off, malla, borde=borde, liso=.012)
    z = a.frente(y) + (off + .004) * e
    if metal is not None:
        hebilla(m, a, metal, (0, y, z), .043, forma, gema, malla)
    for i in range(bolsas):
        x, s = (.09 + .055 * (i // 2)) * e, 1 if i % 2 else -1
        cz, rx, rz = a.torso(y)
        an = np.arcsin(min(.98, x / (rx + .02 * e)))
        c = v3(s * x, y - .03 * e, cz + np.cos(an) * (rz + .035 * e))
        b = m.parte(mat('cuero', '#4a3220'), hueso='pelvis', malla=malla, s=.004)
        b.caja(c, (.022 * e, .028 * e, .016 * e), .009 * e, rot(y=np.degrees(an) * s))
        b.caja(c + v3(0, .016 * e, 0), (.024 * e, .012 * e, .019 * e), .006 * e, rot(y=np.degrees(an) * s))
    return y


# ───────────────────────── torso ─────────────────────────
def coraza(m, a, placa, borde, estilo='lisa', emblema=None, gema=None, malla='pecho', bajo=.015, lamas=3, off=.021, nervio=True):
    """Peto y espaldar de metal con ribetes, nervio central y lamas en el abdomen."""
    e = a.e
    yb, yt = a.cintura[1] - .02 * e, a.cuello[1] - .012 * e
    yp = a.pecho[1] + .12 * e
    zf = a.frente(yp)
    p = m.parte(placa, malla=malla, hueso='spine_03', s=.012, k=.03 * e)
    p.cuerpo(off * e, .016)
    p.elipse((.072 * e, yp, zf - .045 * e), v3(.088, .085, .072) * e, sim=True)
    p.elipse((0, a.pecho[1] - .02 * e, a.frente(a.pecho[1]) - .055 * e), v3(.125, .13, .08) * e)
    if nervio:
        p.caps((0, yb + .02 * e, a.frente(yb) + .012 * e), (0, yp + .04 * e, zf + .022 * e), .009 * e, .012 * e, k=.035 * e)
    p.caja((0, (yb + yt) / 2, 0), (a.hombro[0] + .03 * e, .5, .5), .001, op='&')
    p.plano((0, yb, 0), (0, -1, 0), op='&').plano((0, yt, 0), (0, 1, 0), op='&')
    sx = a.hombro[0] - .03 * e
    ho = lambda o, **k: p.cil((sx, a.hombro[1] - .015 * e, a.hombro[2]), (sx + .4, a.hombro[1] - .015 * e, a.hombro[2]), .083 * e, .10 * e, fz=1.12, cara=(0, 0, 1), sim=True, off=o, **k)
    cu = lambda o, **k: p.cil((0, a.cuello[1] - .085 * e, a.cuello[2] + .038 * e), (0, a.cuello[1] + .2, a.cuello[2] + .01 * e), .062 * e, .085 * e, off=o, **k)
    ho(0, op='-', k=.006 * e)
    cu(0, op='-', k=.006 * e)
    ho(.013 * e, op='p', mat=borde, rel=.0045 * e)
    cu(.013 * e, op='p', mat=borde, rel=.0045 * e)
    p.plano((0, yb + .016 * e, 0), (0, 1, 0), op='p', mat=borde, rel=.0045 * e)
    if estilo in ('surcos', 'rica'):  # acanaladuras en abanico
        for g in (18, 40, 62):
            q = np.radians(g)
            p.plano((0, yb - .02 * e, 0), (np.cos(q), -np.sin(q), 0), op='p', mat=None, rel=-.0035 * e, off=.0022 * e, modo=2, sim=True, bl=.003 * e)
    if estilo in ('pectoral', 'rica'):  # segunda placa sobre el pecho
        q = m.parte(placa, malla=malla, hueso='spine_03', s=.012, k=.02 * e, )
        q.cuerpo((off + .011) * e, .016).elipse((.07 * e, yp + .012 * e, zf - .035 * e), v3(.082, .075, .072) * e, sim=True)
        q.prisma(poli((0, .11), (.10, .13), (.155, .06), (.11, -.035), (0, -.085), esp=True) * e, (0, yp, zf), .2, op='&')
        q.prisma(poli((0, .11), (.10, .13), (.155, .06), (.11, -.035), (0, -.085), esp=True) * e, (0, yp, zf), .2, op='p', mat=borde, modo=2, off=.009 * e, rel=.004 * e)
        ho(0, op='-')
    if emblema:
        z = zf + (off + (.026 if estilo in ('pectoral', 'rica') else .016)) * e
        hebilla(m, a, borde, (0, yp + .012 * e, z), .05, emblema, gema, malla, 'spine_03', rot(x=-6))
    # abdomen articulado
    for i in range(lamas):
        y = yb + (.012 - .037 * i) * e
        q = m.parte(placa, malla=malla, hueso='spine_01' if i else 'spine_02', s=.012)
        q.cuerpo((off + .003 - .001 * i) * e, .016).plano((0, y + .006 * e, 0), (0, 1, 0), op='&').plano((0, y - .034 * e, 0), (0, -1, 0), op='&')
        q.plano((0, y - .028 * e, 0), (0, 1, 0), op='p', mat=borde if i == lamas - 1 else None, rel=.003 * e)
    return yp, zf


def gola(m, a, mt, borde=None, alto=.05, abre=1.2, malla='pecho'):
    """Cuello rígido."""
    e = a.e
    c = v3(0, a.cuello[1] - .02 * e, a.cuello[2] + .012 * e)
    p = m.parte(mt, malla=malla, hueso='spine_03', s=.01)
    p.cil(c, c + v3(0, alto, -.004) * e, .078 * e, .078 * abre * e, .004 * e, fz=1.05)
    p.cil(c + v3(0, .012, 0) * e, c + v3(0, alto + .05, -.004) * e, .069 * e, .072 * abre * e, .002, fz=1.05, op='-')
    if borde is not None:
        p.plano(c + v3(0, alto - .010, 0) * e, (0, -1, 0), op='p', mat=borde, rel=.003 * e)
    return p


def peto_cuero(m, a, mt, borde, off=.013, malla='pecho', bajo=None, puntadas=True, cuello=True):
    """Coleto de cuero entallado, con costuras y cierre delantero."""
    e = a.e
    yb = a.pelvis[1] - .01 * e if bajo is None else bajo
    p = m.parte(mt, malla=malla, piel='cuerpo')
    p.cuerpo(off * e, .010)
    x = a.hombro[0] - .02 * e
    p.caja((0, (yb + a.cuello[1]) / 2, 0), (x, (a.cuello[1] - yb) / 2 - .008 * e, .5), op='&')
    ho = lambda o, **k: p.cil((x - .012 * e, a.hombro[1] - .02 * e, a.hombro[2]), (x + .4, a.hombro[1] - .02 * e, a.hombro[2]), .078 * e, fz=1.1, cara=(0, 0, 1), sim=True, off=o, **k)
    es = lambda o, **k: p.prisma(poli((.075, .3), (0, -.10), esp=True) * e, (0, a.cuello[1] - .06 * e, a.frente(a.cuello[1] - .06 * e)), .09 * e, off=o, **k)
    ho(0, op='-', k=.004)
    if cuello:
        es(0, op='-', k=.004)
        es(.011 * e, op='p', mat=borde, rel=.003 * e)
    ho(.010 * e, op='p', mat=borde, rel=.003 * e)
    p.plano((0, yb + .014 * e, 0), (0, 1, 0), op='p', mat=borde, rel=.003 * e)
    if puntadas:
        for x in (.0, .085):
            p.plano((x * e, 0, 0), (1, 0, .0), op='p', mat=None, rel=-.0035 * e, modo=2, off=.0018 * e, sim=True, bl=.002 * e)
    return p


def faldar(m, a, placa, borde, n=3, largo=.2, malla='pantalones', arco=180, off=.03, abre=.05):
    """Lamas que cuelgan de la cintura."""
    e = a.e
    y = a.pelvis[1] + .06 * e
    cz, rx, rz = a.torso(y - .06 * e)
    for i in range(n):
        h = largo * e / n
        r = lambda k: (rx + (off + abre * k / n) * e, rz + (off + abre * k / n) * e)
        q = m.parte(placa, malla=malla, piel='falda')
        q.falda((0, y - h * i * .92, cz), r(i), r(i + 1.15), h * 1.2, .006 * e, amp=0, arco=arco, ex=1)
        q.plano((0, y - h * (i * .92 + 1.2) + .010 * e, 0), (0, 1, 0), op='p', mat=borde, rel=.003 * e)
        if i == n - 1:
            for x in (-.06, .06):
                q.caja((x * e, y - .3, .2), (.004 * e, .4, .3), op='-')


def faldar_piel(m, a, mt, largo=.22, malla='pantalones', capas=2, vuelo=.09, semilla=1):
    """Faldellín de pieles por capas con bajo irregular."""
    e = a.e
    y = a.pelvis[1] + .055 * e
    cz, rx, rz = a.torso(y - .05 * e)
    for k in range(capas):
        q = m.parte(mt.de(sem=semilla + k), malla=malla, piel='falda')
        h = largo * e * (.62 + .38 * k)
        o = (.050 - .014 * k) * e
        q.falda((0, y - .01 * e * k, cz), (rx + o, rz + o), (rx + o + vuelo * e, rz + o + vuelo * .8 * e), h, .013 * e, n=13 + 4 * k, amp=.018 * e, rag=.62, ex=.8, giro=1.7 * k + semilla)


def escarcelas(m, a, placa, borde, largo=.2, malla='pantalones', forma=None):
    """Placas sueltas sobre los muslos."""
    e = a.e
    f = forma if forma is not None else poli((.075, 0), (.082, -.10), (.05, -.19), (0, -.22), esp=True)
    c, r = a.pierna(.05)
    p = m.parte(placa, malla=malla, hueso='thigh_l', s=.01, sim=True)
    R = rot(y=32, x=-7)
    o = c + v3(.045, .035, r + .012) * e
    k = largo / .2 * e
    p.prisma(f * k, o, .006 * e, R, curva=.11 * e)
    p.prisma(f * k, o, .07 * e, R, curva=.11 * e, op='p', modo=2, off=.010 * e, mat=borde, rel=.0035 * e)
    p.prisma(f * k * .5 + [0, -.05 * k], o, .07 * e, R, curva=.11 * e, op='p', modo=2, off=.002 * e, mat=None, rel=-.0025 * e)
    return p


def faldon(m, a, mt, borde=None, ancho=.115, largo=.45, atras=True, delante=True, rag=0., malla='pantalones', emblema=None, y=None, off=.03, n=7):
    """Paño colgante delantero y trasero."""
    e = a.e
    y = a.pelvis[1] + .07 * e if y is None else y
    cz, rx, rz = a.torso(y - .07 * e)
    for s in ([1] if delante else []) + ([-1] if atras else []):
        p = m.parte(mt, malla=malla, piel='falda')
        an = np.degrees(np.arcsin(min(.9, ancho * e / (rx + off * e))))
        R = rot(y=0 if s > 0 else 180)
        r0, r1 = (rx + off * e, rz + off * e), (rx + (off + .09) * e, rz + (off + .06) * e)
        p.falda((0, y, cz), r0, r1, largo * e, .0065 * e, n=n, amp=.010 * e, arco=an, rag=rag, ex=.9, R=R, giro=1.3 * s)
        if borde is not None:
            p.orilla((0, y, cz), r0, r1, largo * e, .016 * e, borde, .002 * e, n=n, amp=.010 * e, arco=an, rag=rag, ex=.9, R=R, giro=1.3 * s)
        if emblema and s > 0:
            z = cz + rz + (off + .035) * e
            p.prisma(EMBLEMAS[emblema](.055 * e), (0, y - largo * .42 * e, z), .08, op='p', mat=borde, rel=.0015 * e)


def tunica(m, a, mt, borde=None, largo=1.75, vuelo=.17, mangas=1.85, amplia=.055, rag=0., n=9, abierta=0., malla='pecho', forro=None, off=.012):
    """Túnica larga con falda de pliegues y mangas acampanadas. abierta: grados de abertura delantera."""
    e = a.e
    p = m.parte(mt, malla=malla, piel='cuerpo', k=.015 * e)
    p.cuerpo(off * e, .010)
    yb, yt = a.pelvis[1] - .0 * e, a.cuello[1] - .004 * e
    x = a.hombro[0] + .05 * e
    p.caja((0, (yb + yt) / 2, 0), (x, (yt - yb) / 2, .5), op='&')
    cu = lambda o, **k: p.cil((0, yt - .06 * e, a.cuello[2] + .03 * e), (0, yt + .1, a.cuello[2] + .02 * e), .058 * e, .07 * e, off=o, **k)
    cu(0, op='-')
    if borde is not None:
        cu(.012 * e, op='p', mat=borde, rel=.003 * e)
        p.plano((.016 * e, 0, 0), (1, 0, 0), op='p', mat=borde, rel=.0025 * e, sim=True) if abierta == 0 else None
    # falda
    y = a.pelvis[1] + .055 * e
    cz, rx, rz = a.torso(y)
    y1 = a.pierna(min(1.99, largo))[0][1]
    f = m.parte(mt, malla=malla, piel='falda')
    r0, r1 = (rx + (off + .004) * e, rz + (off + .004) * e), (rx + vuelo * e, rz + (vuelo + .03) * e)
    R = rot(y=180)
    ar = 180 - abierta
    f.falda((0, y, cz), r0, r1, y - y1, .007 * e, n=n, amp=.017 * e, arco=ar, rag=rag, ex=.75, R=R)
    if borde is not None:
        f.orilla((0, y, cz), r0, r1, y - y1, .024 * e, borde, .002 * e, n=n, amp=.017 * e, arco=ar, rag=rag, ex=.75, R=R)
    # mangas
    if mangas > 0:
        c0, c1 = a.brazo(.12)[0], a.brazo(min(1.99, mangas))[0]
        l = np.linalg.norm(c1 - c0)
        g = m.parte(mt, malla=malla, sim=True, k=.02 * e, s=.03, piel='cuerpo')
        r = a.brazo(.4)[1]
        g.cil(c0, c1, r + .012 * e, r + (.006 + amplia) * e, .004 * e, fz=.92, cara=(0, 0, 1))
        g.cil(c0 + (c1 - c0) * .55, c1 + (c1 - c0) * .2, r * .8, r + (.0 + amplia * 1.15) * e, .003 * e, fz=.92, cara=(0, 0, 1), op='-', mat=forro)
        if borde is not None:
            g.plano(c1 - v3(.022 * e, 0, 0), (-1, 0, 0), op='p', mat=borde, rel=.003 * e)
    return p


def capa(m, a, mt, borde=None, largo=1.8, ancho=62, rag=0., cuello=None, malla='pecho', n=7, sep=.035, broche=None, giro=.4):
    """Capa sobre los hombros; cuelga de los huesos de capa."""
    e = a.e
    malla = malla + '+capa'  # aparte: si se fundiera con la túnica, al andar se estirarían juntas
    y = a.hombro[1] + .055 * e
    y1 = a.pierna(min(1.99, largo))[0][1]
    zb = a.espalda(a.pecho[1])
    p = m.parte(mt, malla=malla, piel=piel_capa(m, a, y))
    r0, r1 = (a.hombro[0] * .98, abs(zb) + sep * e), (a.hombro[0] * 1.45, abs(zb) + (sep + .16) * e)
    R = rot(y=180)
    p.falda((0, y, .0), r0, r1, y - y1, .0075 * e, n=n, amp=.024 * e, arco=ancho + 14, rag=rag, ex=.8, R=R, giro=giro)
    if borde is not None:
        p.orilla((0, y, .0), r0, r1, y - y1, .026 * e, borde, .002 * e, n=n, amp=.024 * e, arco=ancho + 14, rag=rag, ex=.8, R=R, giro=giro)
    # vuelta sobre los hombros
    q = m.parte(cuello or mt, malla=malla, hueso='spine_03', s=.01, k=.03 * e)
    q.toro((0, a.cuello[1] - .022 * e, a.cuello[2] - .012 * e), .118 * e, .026 * e, (0, 1, -.12), fz=.92, fy=.9)
    q.elipse((.115 * e, a.hombro[1] + .042 * e, a.hombro[2] - .02 * e), v3(.085, .034, .075) * e, rot(z=-14), sim=True)
    if broche is not None:
        b = m.parte(broche, malla=malla, hueso='spine_03', s=.004, sim=True)
        zf = a.frente(a.cuello[1] - .07 * e, .09 * e)
        b.elipse((.095 * e, a.cuello[1] - .055 * e, zf + .022 * e), v3(.021, .021, .011) * e)
    return p


def piel_capa(m, a, y0):
    def f(P, idx):
        w = np.zeros((len(P), len(idx)))
        t = np.clip((y0 - P[:, 1]) / (y0 - .08), 0, 1) * 3.0
        cs = [idx.get(f'capa_{i}', idx['spine_03']) for i in (1, 2, 3)]
        for i in range(3):
            w[:, cs[i]] += np.clip(1 - np.abs(t - i - .35), 0, 1) + (t > i + .35) * (i == 2)
        w[:, idx['spine_03']] += np.clip(.35 - t, 0, 1) * 2.5
        return w
    return f


# ───────────────────────── hombreras ─────────────────────────
def hombreras(m, a, estilo, mt, borde, extra=None, tam=1., malla='hombreras', lados=(1, 1), gema=None):
    """Hombreras en varios estilos; siguen al hueso auxiliar «hombro»."""
    e, h = a.e * tam, a.hombro
    c = v3(h[0] + .012 * a.e, h[1] + .012 * a.e, h[2] + .002)
    asim = lados != (1, 1)
    P = lambda mt_, **o: m.parte(mt_, malla=malla, hueso='hombro_l', s=.01, sim=not asim, **o)
    if estilo == 'placas':
        for i in range(3):
            q = P(mt)
            o, r = c + v3(.030 + .040 * i, .004 - .012 * i, 0) * e, v3(.098 - .008 * i, .092 - .010 * i, .104 - .008 * i) * e
            q.elipse(o, r, rot(z=-16))
            q.elipse(o - v3(0, .004, 0) * e, r - .0075 * e, rot(z=-16), op='-')
            q.plano(o + v3(.0, -.022, 0) * e, (-.25, -1, 0), op='&', k=.004)
            q.plano(o + v3(.046 - .004 * i, 0, 0) * e, (1, .15, 0), op='&')
            q.plano(o + v3(.046 - .004 * i - .010, 0, 0) * e, (-1, -.15, 0), op='p', mat=borde, rel=.0035 * e)
            q.plano(o + v3(0, -.012, 0) * e, (.25, 1, 0), op='p', mat=borde if i == 0 else None, rel=.0025 * e)
        if extra == 'cresta':
            q = P(mt)
            q.prisma(poli((-.075, 0), (-.05, .06), (.02, .095), (.055, .10), (.075, 0)) * e, c + v3(-.03, .062, 0) * e, .007 * e, rot(y=0, z=-14), bisel=.35)
    elif estilo == 'grande':
        q = P(mt, k=.02 * e)
        q.elipse(c + v3(.028, .012, 0) * e, v3(.125, .105, .125) * e, rot(z=-20))
        q.elipse(c + v3(.028, .002, 0) * e, v3(.114, .094, .114) * e, rot(z=-20), op='-', k=.002)
        q.plano(c + v3(0, -.028, 0) * e, (-.35, -1, 0), op='&', k=.004)
        for k in (0, 1):
            q.elipse(c + v3(.028, .012, 0) * e, v3(.125, .2, .125) * e * (.62 + .25 * k), rot(z=-20), op='p', modo=2, off=.0035 * e, mat=borde if k else None, rel=.004 * e if k else -.003 * e)
        q.plano(c + v3(0, -.014, 0) * e, (.35, 1, 0), op='p', mat=borde, rel=.004 * e)
        q = P(mt)
        for i in range(2):
            o = c + v3(.10 + .035 * i, -.040 - .022 * i, 0) * e
            q.elipse(o, v3(.075, .072, .092) * e, rot(z=-34)).elipse(o, v3(.067, .064, .084) * e, rot(z=-34), op='-').plano(o + v3(.03, 0, 0) * e, (1, -.5, 0), op='&')
    elif estilo == 'piel':  # pelliza
        q = m.parte(mt, malla=malla, k=.05 * e, sim=not asim, s=.03, hueso='hombro_l')
        q.elipse(c + v3(.0, .025, -.01) * e, v3(.118, .068, .115) * e, rot(z=-16))
        q.elipse(c + v3(-.075, .035, -.02) * e, v3(.085, .055, .10) * e, hueso='clavicle_l')
        q.elipse(c + v3(.075, -.005, 0) * e, v3(.075, .06, .095) * e, rot(z=-28))
        mechones(m, a, mt, [(c + v3(.02, .02, -.01) * e, v3(.125, .075, .12) * e)], 34, .06 * e, malla, 'hombro_l', sim=not asim, abajo=v3(.55, -.75, 0))
    elif estilo == 'cuero':
        for i in range(3):
            q = P(mt)
            o, r = c + v3(.02 + .038 * i, .004 - .013 * i, 0) * e, v3(.088 - .006 * i, .078 - .008 * i, .092 - .006 * i) * e
            q.elipse(o, r, rot(z=-16)).elipse(o - v3(0, .003, 0) * e, r - .006 * e, rot(z=-16), op='-')
            q.plano(o + v3(0, -.018, 0) * e, (-.25, -1, 0), op='&').plano(o + v3(.04, 0, 0) * e, (1, .1, 0), op='&')
            q.plano(o + v3(.032, 0, 0) * e, (-1, -.1, 0), op='p', mat=borde, rel=.002 * e)
        t = P(borde)
        for i in range(3):
            for k in (-1, 0, 1):
                an = np.radians(38 * k)
                o = c + v3(.045 + .038 * i, .062 * np.cos(an) - .013 * i, .085 * np.sin(an)) * e
                t.elipse(o, .0065 * e)
    if estilo in ('calavera',) or extra == 'calavera':
        calavera(m, c + v3(.055, .045, .03) * e, .088 * e, mat('hueso') if estilo != 'calavera' else mt, malla, 'hombro_l', rot(y=38, x=-18, z=-24), sim=not asim)
        if estilo == 'calavera':
            hombreras(m, a, 'cuero', borde, mat('hierro'), None, tam * .95, malla, lados)
    if extra in ('pinchos', 'cuernos') or estilo == 'pinchos':
        q = P(mat('hueso') if extra == 'cuernos' else borde, k=.008 * e)
        for i, (x, z, l) in enumerate([(.04, .05, .10), (.055, -.005, .135), (.04, -.06, .10)] if extra != 'cuernos' else [(.05, .02, .19), (.035, -.045, .14)]):
            b = c + v3(x, .075 - abs(z) * .4, z) * e
            d = v3(.45, .85, z * 4) * l * e
            q.tubo(b, b + d * .55 + v3(.035, 0, 0) * e, b + d + v3(-.012 if extra != 'cuernos' else -.05, .012, 0) * e, .019 * e, .001 * e, .9)
    if extra == 'alas':
        q = P(borde)
        for i in range(2):
            q.prisma(ala(.235 - .05 * i, 5), c + v3(.0, .05 + .028 * i, -.025 - .035 * i) * e, .0055 * e, rot(y=28 + 16 * i, z=34 - 6 * i, x=-14), bisel=.3)
    if extra == 'llama' or gema is not None:
        q = P(gema)
        q.elipse(c + v3(.052, .074, .06) * e, v3(.024, .024, .016) * e, rot(y=30, x=-40))
    if asim:  # se conserva un solo lado
        s = 1 if lados[0] else -1
        for q in m.partes:
            if q.malla == malla and not getattr(q, '_lado', 0):
                q._lado = s
                if s < 0:
                    refleja(m, q)
    return c


def refleja(m, parte):
    """Pasa una parte del lado izquierdo al derecho."""
    F = np.diag([-1., 1, 1])
    for i, f in enumerate(m.fi):
        if f[4] == parte.n:
            m.inv[i][:, :3] = m.inv[i][:, :3] @ F
            if isinstance(m.hue[i], str) and m.hue[i].endswith('_l'):
                m.hue[i] = m.hue[i][:-2] + '_r'


def mechones(m, a, mt, zonas, n, largo, malla, hueso, sim=False, abajo=(0, -1, 0), r=.16, semilla=3, alto=None):
    """Mechones de pelo o plumas repartidos por la superficie de unos elipsoides."""
    al = np.random.default_rng(semilla)
    p = m.parte(mt, malla=malla, hueso=hueso, sim=sim, k=.012, s=.02)
    ab = np.asarray(abajo, float)
    ab = ab / np.linalg.norm(ab)
    for c, rr in zonas:
        for i in range(n // len(zonas)):
            u = (i + .5) / (n // len(zonas))
            z, f = 1 - 2 * u, i * 2.39996 + al.random() * .5
            d = v3(np.sqrt(1 - z * z) * np.cos(f), z, np.sqrt(1 - z * z) * np.sin(f))
            if alto is not None and d[1] > alto:
                continue
            o = np.asarray(c) + d * rr * .93
            nn = d / rr
            nn = nn / np.linalg.norm(nn)
            t = ab - nn * (ab @ nn)
            l = largo * (.7 + .6 * al.random())
            if np.linalg.norm(t) < .2:
                t = np.cross(nn, [0, 0, 1])
            t = t / np.linalg.norm(t) + nn * .22 + (al.random(3) - .5) * .42
            t /= np.linalg.norm(t)
            p.tubo(o - nn * l * .05, o + t * l * .5 + nn * l * .10, o + t * l - nn * l * .04, l * r, l * .012, 1.1)
    return p


def calavera(m, c, t, mt, malla, hueso, R=None, sim=False, ojos_=None, mandibula=True):
    """Cráneo de tamaño t mirando hacia +Z local."""
    R = np.eye(3) if R is None else R
    c = np.asarray(c, float)
    g = lambda *x: c + R @ (v3(*x) * t)
    p = m.parte(mt, malla=malla, hueso=hueso, sim=sim, k=.22 * t, s=.01)
    p.elipse(g(0, .18, -.12), v3(.56, .55, .66) * t, R)
    p.elipse(g(0, -.18, .22), v3(.36, .38, .36) * t, R)
    for s in (-1, 1):
        p.elipse(g(.34 * s, -.08, .28), v3(.16, .10, .16) * t, R, k=.12 * t)
        p.elipse(g(.22 * s, .13, .42), v3(.2, .07, .12) * t, R @ rot(z=-12 * s), k=.1 * t)
    if mandibula:
        p.elipse(g(0, -.62, .22), v3(.3, .15, .28) * t, R, k=.1 * t)
    for s in (-1, 1):
        p.elipse(g(.2 * s, -.03, .52), v3(.145, .135, .22) * t, R @ rot(z=-14 * s), op='-', k=.05 * t, mat=mat('hueso', '#2a221a'))
        p.elipse(g(.28 * s, -.35, .1), v3(.09, .16, .2) * t, R, op='-', k=.08 * t)
    p.prisma(poli((0, .13), (.075, -.07), (.03, -.04), (0, -.07), esp=True) * t, g(0, -.24, .55), .16 * t, R, op='-', k=.03 * t, mat=mat('hueso', '#2a221a'))
    for i in range(-3, 4):  # dientes
        p.caja(g(.062 * i, -.47, .44 - .012 * i * i), v3(.026, .055, .03) * t, .01 * t, R, k=.01 * t)
    p.caja(g(0, -.485, .52), v3(.26, .006, .1) * t, .002 * t, R, op='-', k=.02 * t)
    if ojos_ is not None:
        q = m.parte(ojos_, malla=malla, hueso=hueso, sim=sim, s=.01)
        for s in (-1, 1):
            q.elipse(g(.2 * s, -.03, .36), .085 * t)
    return p


# ───────────────────────── brazos y manos ─────────────────────────
def brazales(m, a, mt, borde, estilo='placas', malla='guantes', extra=None, gema=None, t0=1.12, t1=1.93):
    e = a.e
    c0, r0 = a.brazo(t0)
    c1, r1 = a.brazo(t1)
    p = m.parte(mt, malla=malla, hueso='lowerarm_l', s=.008, sim=True, k=.012 * e)
    g = .010 if estilo != 'cuero' else .006
    p.cil(c0, c1, r0 + (g + .012) * e, r1 + (g + .004) * e, .005 * e, fz=1.05, cara=(0, 0, 1))
    p.cil(c0 - v3(.01, 0, 0), c0 + (c1 - c0) * .25, r0 + (g + .006) * e, r0 + (g - .006) * e, .001, fz=1.05, cara=(0, 0, 1), op='-')
    for x, s in ((c0[0] + .012 * e, -1), (c1[0] - .012 * e, 1)):
        p.plano((x, 0, 0), (-s, 0, 0), op='p', mat=borde, rel=.0035 * e)
    if estilo == 'placas':
        p.caps(c0 + v3(.02, r0 + .016 * e, 0), c1 + v3(-.01, r1 + .010 * e, 0), .014 * e, .009 * e, fz=1.6, k=.02 * e)
    if estilo == 'cuero':
        for i in range(3):
            x = c0[0] + (c1[0] - c0[0]) * (.25 + .25 * i)
            p.plano((x, 0, 0), (1, 0, 0), op='p', mat=borde, modo=2, off=.006 * e, rel=.003 * e)
    if estilo == 'piel':
        mechones(m, a, mat('pelambre', '#8a7a66') if not isinstance(borde, Material) else borde, [(c0 + v3(.01, 0, 0), v3(.03 * e, r0 + .018 * e, r0 + .018 * e))], 22, .055 * e, malla, 'lowerarm_l', True, (1, 0, 0))
    if extra == 'pinchos':
        q = m.parte(borde, malla=malla, hueso='lowerarm_l', s=.008, sim=True)
        for i in range(3):
            t = .2 + .28 * i
            o = c0 + (c1 - c0) * t + v3(0, r0 + .012 * e, -.01)
            q.tubo(o, o + v3(-.012, .035, 0) * e, o + v3(-.035, .062 - .01 * i, 0) * e, .011 * e, .001)
    if extra == 'aleta':
        q = m.parte(borde, malla=malla, hueso='lowerarm_l', s=.008, sim=True)
        q.prisma(poli((.06, 0), (-.06, .0), (-.115, .085), (-.04, .058), (-.02, .085), (.015, .045), (.03, .055)) * e, (c0 + c1) / 2 + v3(0, r0 + .004 * e, -.005), .005 * e, bisel=.35)
    if gema is not None:
        q = m.parte(gema, malla=malla, hueso='lowerarm_l', s=.004, sim=True)
        q.elipse((c0 + c1) / 2 + v3(-.01, (r0 + r1) / 2 + .018 * e, .0), v3(.022, .012, .016) * e)
    return p


def codales(m, a, mt, borde, malla='guantes', aleta=True):
    e = a.e
    c, r = a.brazo(.99)
    p = m.parte(mt, malla=malla, hueso='lowerarm_l', s=.02, sim=True, k=.01 * e)
    p.elipse(c + v3(0, .0, -.012 * e), v3(.052, r / e + .016, r / e + .016) * e)
    p.plano(c + v3(0, 0, .012 * e), (0, 0, 1), op='&')
    if aleta:
        p.prisma(disco(.062 * e, 14), c + v3(0, .0, -.02 * e), .0045 * e, rot(x=90), bisel=.25)
        p.prisma(disco(.062 * e, 14), c + v3(0, .0, -.02 * e), .05 * e, rot(x=90), op='p', modo=2, off=.008 * e, mat=borde, rel=.002 * e)
    return p


def guantes(m, a, mt, placa=None, borde=None, malla='guantes', garras=None):
    """Guante ceñido y, si hay placa, dorso y nudillos de metal."""
    e, w = a.e, a.muneca
    p = m.parte(mt, malla=malla, piel='cuerpo')
    p.cuerpo(.0035 * e, 'manos').cuerpo(.0045 * e, k=.004)
    p.plano((a.brazo(1.82)[0][0], 0, 0), (-1, 0, 0), op='&', sim=True)
    if placa is not None:
        k = a.c.rig.j('middle_01_l')
        d = m.parte(placa, malla=malla, hueso='hand_l', s=.006, sim=True)
        q = (w + k) / 2 + v3(.004, .0155, .002) * e
        d.caja(q, v3(.044, .011, .046) * e, .010 * e, rot(z=-4), tz=0)
        d.plano(k + v3(-.014 * e, 0, 0), (-1, 0, 0), op='p', mat=borde or placa, rel=.002 * e)
        for f in ('index', 'middle', 'ring', 'pinky'):
            for n in (1, 2):
                u, v = a.c.rig.j(f'{f}_0{n}_l'), a.c.rig.j(f'{f}_0{n + 1}_l')
                b = 'index' if f == 'index' else 'middle'
                d.caps(u + v3(.004, .007, 0) * e, v + v3(-.004, .006, 0) * e, .0095 * e, .0085 * e, hueso=f'{b}_0{n}_l')
    if garras is not None:
        g = m.parte(garras, malla=malla, s=.004, sim=True)
        for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
            b = f if f in ('index', 'thumb') else 'middle'
            u, v = a.c.rig.j(f'{f}_03_l'), a.c.rig.j(f'{f}_04_leaf_l')
            d_ = (v - u) / np.linalg.norm(v - u)
            g.tubo(v - d_ * .012 * e, v + d_ * .018 * e + v3(0, .006, 0) * e, v + d_ * .045 * e - v3(0, .012, 0) * e, .0085 * e, .0008, hueso=f'{b}_03_l')
    return p


# ───────────────────────── piernas y pies ─────────────────────────
def quijotes(m, a, mt, borde, malla='pantalones'):
    e = a.e
    for t0, t1 in ((.28, .86),):
        c0, r0 = a.pierna(t0)
        c1, r1 = a.pierna(t1)
        p = m.parte(mt, malla=malla, hueso='thigh_l', s=.01, sim=True, k=.02 * e)
        p.cuerpo(.014 * e, .010).plano(c0, (0, 1, 0), op='&').plano(c1, (0, -1, 0), op='&').plano((.012 * e, 0, 0), (-1, 0, 0), op='&')
        p.plano(c0 - v3(0, .012 * e, 0), (0, -1, 0), op='p', mat=borde, rel=.003 * e).plano(c1 + v3(0, .012 * e, 0), (0, 1, 0), op='p', mat=borde, rel=.003 * e)
        p.plano((c0[0], 0, 0), (1, 0, 0), op='p', mat=None, modo=2, off=.002 * e, rel=-.002 * e)


def rodilleras(m, a, mt, borde, malla='botas', pincho=False, aleta=True):
    e = a.e
    c, r = a.pierna(1.0)
    p = m.parte(mt, malla=malla, hueso='calf_l', s=.02, sim=True, k=.012 * e)
    p.elipse(c + v3(0, .012 * e, .014 * e), v3(r / e + .017, .066, r / e + .02) * e)
    p.plano(c + v3(0, 0, -.004 * e), (0, 0, -1), op='&')
    p.plano(c + v3(0, .010 * e, 0), (0, 1, 0), op='p', mat=borde, modo=2, off=.005 * e, rel=.003 * e)
    if aleta:
        p.prisma(poli((.0, .05), (.055, .038), (.045, 0), (.055, -.038), (0, -.05), (-.012, 0)) * e, c + v3(r + .006 * e, .008 * e, 0), .0045 * e, rot(y=-78), bisel=.3)
    if pincho:
        p.tubo(c + v3(0, .015, r / e + .025) * e, c + v3(0, .03, r / e + .05) * e, c + v3(0, .055, r / e + .07) * e, .016 * e, .001, mat=borde, k=.01 * e)


def grebas(m, a, mt, borde, malla='botas', suela=None, estilo='placas', extra=None):
    """Grebas y escarpes de metal."""
    e = a.e
    c0, r0 = a.pierna(1.1)
    c1, r1 = a.pierna(1.93)
    p = m.parte(mt, malla=malla, hueso='calf_l', s=.012, sim=True, k=.02 * e)
    p.cuerpo(.013 * e, .008).plano(c0, (0, 1, 0), op='&').plano(c1 - v3(0, .0, 0), (0, -1, 0), op='&')
    p.caps(c0 + v3(0, -.01, r0 + .008 * e), c1 + v3(0, .02, r1 + .016 * e), .008 * e, .006 * e, k=.025 * e)
    p.plano(c0 - v3(0, .014 * e, 0), (0, -1, 0), op='p', mat=borde, rel=.0035 * e).plano(c1 + v3(0, .016 * e, 0), (0, 1, 0), op='p', mat=borde, rel=.0035 * e)
    zapato(m, a, mt, borde, malla, suela, lamas=True)
    if extra == 'alas':
        q = m.parte(borde, malla=malla, hueso='calf_l', s=.01, sim=True)
        q.prisma(ala(.13 * e, 4), a.pierna(1.45)[0] + v3(.05, .0, -.03) * e, .004 * e, rot(y=70, z=52), bisel=.3)


def zapato(m, a, mt, borde, malla='botas', suela=None, lamas=False, punta=0.):
    """Zapato con puntera, suela y tacón."""
    e = a.e
    t, b = a.tobillo, a.c.rig.j('ball_l')
    p = m.parte(mt, malla=malla, piel='cuerpo', sim=True, k=.02 * e)
    x, z = b[0], b[2]
    p.caps((t[0], .062 * e, t[2] - .020 * e), (x, .054 * e, z), .054 * e, .048 * e)
    p.caps((x, .052 * e, z - .01 * e), (x + .004 * e, .046 * e, z + (.060 + punta) * e), .049 * e, (.038 - punta * .3) * e)
    p.caps((t[0], .05 * e, t[2] - .02 * e), (t[0], .15 * e, t[2] - .002 * e), .051 * e, .047 * e)
    p.plano((0, .016 * e, 0), (0, -1, 0), op='&')
    su = suela or mat('cuero', '#2b2018')
    q = m.parte(su, malla=malla, piel='cuerpo', sim=True, k=.008 * e)
    q.caps((t[0], .018 * e, t[2] - .022 * e), (x, .018 * e, z), .060 * e, .056 * e, .24, (0, 1, 0))
    q.caps((x, .018 * e, z - .01 * e), (x + .004 * e, .019 * e, z + (.064 + punta) * e), .057 * e, (.046 - punta * .35) * e, .24, (0, 1, 0))
    q.cil((t[0], .0, t[2] - .026 * e), (t[0], .024 * e, t[2] - .024 * e), .052 * e, .055 * e, .004 * e)
    q.cil((t[0] - .1 * e, .0, t[2] + .052 * e), (x + .1 * e, .0, t[2] + .052 * e), .017 * e, op='-')
    q.plano((0, .001, 0), (0, -1, 0), op='&')
    if lamas:
        for i in range(4):
            p.plano((0, .03, z + (.02 - .032 * i) * e), (0, .35, -1), op='p', mat=None, modo=2, off=.0018 * e, rel=-.004 * e)
        p.plano((0, .02 * e, z + .045 * e), (0, .3, -1), op='p', mat=borde, modo=2, off=.005 * e, rel=.003 * e)
    return p


def botas(m, a, mt, borde, alto=1.35, estilo='cuero', malla='botas', vuelta=True, correas=2, pelo=None, punta=0.):
    """Botas de caña alta."""
    e = a.e
    c0, r0 = a.pierna(alto)
    p = m.parte(mt, malla=malla, piel='cuerpo', sim=True)
    p.cuerpo(.010 * e, .008).plano(c0, (0, 1, 0), op='&').plano((0, .07 * e, 0), (0, -1, 0), op='&')
    zapato(m, a, mt, borde, malla, punta=punta)
    if vuelta:
        q = m.parte(borde, malla=malla, piel='cuerpo', sim=True)
        q.cil(c0 + v3(0, .012, 0) * e, c0 - v3(0, .032, 0) * e, r0 + .024 * e, r0 + .014 * e, .005 * e)
        q.cil(c0 + v3(0, .03, 0) * e, c0 + v3(0, .0, 0) * e, r0 + .016 * e, r0 + .010 * e, .001, op='-')
    for i in range(correas):
        y = .10 * e + (c0[1] - .16 * e) * (i + .6) / max(1, correas)
        q = m.parte(borde, malla=malla, piel='cuerpo', sim=True)
        q.cuerpo(.0145 * e, .008).plano((0, y + .011 * e, 0), (.1, 1, 0), op='&').plano((0, y - .011 * e, 0), (-.1, -1, 0), op='&')
    if pelo is not None:
        mechones(m, a, pelo, [(c0 - v3(0, .01, 0) * e, v3(r0 + .022 * e, .035 * e, r0 + .022 * e))], 26, .075 * e, malla, 'calf_l', True, (0, -1, 0)).plano((.006 * e, 0, 0), (-1, 0, 0), op='&')  # que no se funda con la otra pierna
    return p


# ───────────────────────── cabeza ─────────────────────────
def capucha(m, a, mt, borde=None, malla='yelmo', honda=1., punta=.5, sombra=True, cuello=True):
    """Capucha con el rostro en sombra."""
    e, c, r = a.e, a.cc, a.cr
    p = m.parte(mt, malla=malla, hueso='head', s=.03, k=.03 * e)
    p.elipse(c + v3(0, .022, -.018) * e, v3(r[0] + .030 * e, r[1] + .022 * e, r[2] + .026 * e))
    p.elipse(c + v3(0, .055, -.055) * e, v3(.085, .085, .10 + .03 * punta) * e, rot(x=24))
    p.caps(c + v3(0, .10, -.05) * e, c + v3(0, .10 - .04 * punta, -.14 - .05 * punta) * e, .055 * e, .018 * e)
    if cuello:
        p.caps(c + v3(0, -.10, -.03) * e, v3(0, a.cuello[1] - .01 * e, a.cuello[2] - .02 * e), .085 * e, .11 * e, hueso='neck_01')
        p.toro((0, a.cuello[1] - .012 * e, a.cuello[2] + .004 * e), .105 * e, .034 * e, (0, 1, -.1), fz=.95, fy=.75, hueso='spine_03')
    f = lambda o, **k: p.elipse(c + v3(0, -.014, .115) * e, v3(r[0] * .90, r[1] * .90, .13 * honda * e), rot(x=6), off=o, **k)
    os_ = mat('tela', '#0d0c12', sucio=.9)
    f(0, op='-', k=.012 * e, mat=os_ if sombra else None)
    if borde is not None:
        f(.014 * e, op='p', mat=borde, rel=.004 * e)
    if sombra:
        f(.0012 * e, op='p', mat=os_)
    return p


def yelmo_cerrado(m, a, mt, borde, malla='yelmo', cresta=None, visera='cruz', alas=False, cuernos=None, brillo=None, corona=None):
    """Yelmo completo con visera."""
    e, c, r = a.e, a.cc, a.cr
    p = m.parte(mt, malla=malla, hueso='head', s=.02, k=.025 * e)
    p.elipse(c + v3(0, .018, -.004) * e, v3(r[0] + .024 * e, r[1] + .012 * e, r[2] + .018 * e))
    p.cil(c + v3(0, -.135, .008) * e, c + v3(0, .01, .004) * e, r[0] + .010 * e, r[0] + .022 * e, .02 * e, fz=1.24)
    p.caps(c + v3(0, .04, r[2] / e + .008) * e, c + v3(0, -.105, r[2] / e + .012) * e, .012 * e, .018 * e, k=.05 * e)  # arista frontal
    p.elipse(c + v3(0, -.105, .035) * e, v3(.066, .045, .078) * e)
    ng = mat('liso', '#050507', sucio=0, rug=.9)
    ne = ng if brillo is None else luz(brillo)
    z = c[2] + r[2]
    if visera in ('cruz', 'ranura'):
        for s in (1, -1):
            p.caja(c + v3(.036 * s, .006, r[2] / e) * e, v3(.032, .0075, .06) * e, .003 * e, rot(z=-9 * s, y=16 * s), op='-', mat=ne, k=.002)
    if visera == 'cruz':
        p.caja(c + v3(0, -.045, r[2] / e + .01) * e, v3(.005, .05, .035) * e, .002 * e, op='-', mat=ng, k=.002)
    if visera == 'te':
        p.caja(c + v3(0, .004, r[2] / e) * e, v3(.066, .011, .06) * e, .005 * e, op='-', mat=ne, k=.002)
        p.caja(c + v3(0, -.055, r[2] / e) * e, v3(.013, .062, .05) * e, .004 * e, op='-', mat=ne, k=.002)
    for s in (1, -1):  # respiraderos
        for i in range(3):
            p.caja(c + v3((.034 + .013 * i) * s, -.055 - .004 * i, r[2] / e) * e, v3(.0036, .017, .05) * e, .002 * e, rot(z=10 * s), op='-', mat=ng, k=.001)
    p.caja(c + v3(0, .006, .05) * e, v3(.14, .024, .2) * e, .004 * e, op='p', modo=2, off=.0055 * e, mat=borde, rel=.0035 * e)
    p.plano(c + v3(0, -.128, 0) * e, (0, 1, 0), op='p', mat=borde, rel=.004 * e)
    if cresta is not None:
        q = m.parte(borde, malla=malla, hueso='head', s=.02)
        q.toro(c + v3(0, .002, -.004) * e, (r[1] + .020 * e), .0095 * e, R=np.array([[0, 1., 0], [0, 0, 1.], [1., 0, 0]]), arco=105)
        if cresta is not True:
            k = m.parte(cresta, malla=malla, hueso='head', s=.02, k=.014 * e)
            for i in range(9):
                t = np.radians(58 + 15 * i)
                o = c + v3(0, np.sin(t) * (r[1] + .03 * e) / e, np.cos(t) * (r[1] + .03 * e) / e) * e
                d = v3(0, np.sin(t) * .8 + .15, np.cos(t) * .6 - .45)
                k.tubo(o, o + d * .07 * e, o + (d * .10 + v3(0, -.03 - .012 * i, -.07)) * e, .021 * e, .007 * e, .8)
    if alas:
        q = m.parte(borde, malla=malla, hueso='head', s=.02, sim=True)
        q.prisma(ala(.17 * e, 5), c + v3(r[0] / e + .016, .02, -.005) * e, .0055 * e, rot(y=72, z=48), bisel=.35)
    if cuernos is not None:
        cornamenta(m, a, cuernos, malla)
    if corona is not None:
        q = m.parte(corona, malla=malla, hueso='head', s=.02)
        for i in range(9):
            an = np.radians(-100 + 25 * i)
            o = c + v3(np.sin(an) * (r[0] / e + .024), .068, np.cos(an) * (r[2] / e + .016)) * e
            q.prisma(poli((.011, -.02), (.013, .012), (0, .062 + .02 * (i % 2 == 0)), esp=True) * e, o, .004 * e, rot(y=np.degrees(an), x=8), bisel=.5)
    return p


def cornamenta(m, a, mt, malla='yelmo', estilo='toro', tam=1., hueso='head', c=None):
    e, r = a.e, a.cr
    c = a.cc if c is None else c
    p = m.parte(mt, malla=malla, hueso=hueso, s=.02, sim=True, k=.004)
    x = r[0] / e + .010
    q = lambda *v: c + v3(*v) * e
    if estilo == 'toro':
        p.tubo(q(x, .055, .0), q(x + .11 * tam, .045, .015), q(x + .13 * tam, .16 * tam + .04, .045), .030 * e * tam, .002, .85)
        p.toro(q(x + .012, .055, .002), .024 * e * tam, .008 * e, (1, -.1, 0), mat=mat('hierro'))
    elif estilo == 'carnero':
        p.tubo(q(x - .01, .06, -.01), q(x + .10 * tam, .13, -.09), q(x + .07 * tam, -.03, -.10), .034 * e * tam, .02 * e * tam)
        p.tubo(q(x + .07 * tam, -.03, -.10), q(x + .05 * tam, -.12, -.06), q(x + .10 * tam, -.07, .05), .02 * e * tam, .002, 1)
    elif estilo == 'demonio':
        p.tubo(q(.042, .075, .055), q(.10 * tam, .16 * tam, .06), q(.075 * tam, .27 * tam, -.05), .024 * e * tam, .001, .9)
    elif estilo == 'astas':
        A, B, C = q(.05, .085, .0), q(.13 * tam, .16 * tam, -.05), q(.17 * tam, .34 * tam, .0)
        p.tubo(A, B, C, .017 * e, .004 * e)
        P = lambda t: (1 - t) ** 2 * A + 2 * t * (1 - t) * B + t * t * C
        for t, d in ((.28, (.05, .10, .09)), (.5, (.11, .06, -.02)), (.68, (-.03, .10, .07)), (.82, (.09, .09, -.03))):
            o = P(t)
            p.tubo(o, o + v3(*d) * e * .55 + v3(0, -.01, .01) * e, o + v3(*d) * e * tam, .012 * e, .002 * e)
    return p


def media_mascara(m, a, mt, borde=None, malla='yelmo'):
    """Máscara que cubre nariz y boca."""
    e, c, r = a.e, a.cc, a.cr
    p = m.parte(mt, malla=malla, hueso='head', s=.02)
    p.cuerpo(.0065 * e, 'cabeza').cuerpo(.0065 * e, .008)
    y = a.c.ojos['l'][0][1] - .022 * e
    p.plano((0, y, 0), (0, 1, .28), op='&').plano((0, a.menton - .05 * e, 0), (0, -1, 0), op='&').plano((0, 0, c[2] - .03 * e), (0, 0, -1), op='&')
    if borde is not None:
        p.plano((0, y - .007 * e, 0), (0, -1, -.28), op='p', mat=borde, rel=.002 * e)
    return p


def casco_abierto(m, a, mt, borde, malla='yelmo', nasal=True, carrillera=True, cresta=False, cuernos=None, estilo_c='toro', gafas=None, tam_c=1.):
    e, c, r = a.e, a.cc, a.cr
    p = m.parte(mt, malla=malla, hueso='head', s=.02, k=.012 * e)
    p.elipse(c + v3(0, .026, -.010) * e, v3(r[0] + .020 * e, r[1] + .012 * e, r[2] + .014 * e))
    y = a.c.ojos['l'][0][1] + .026 * e
    if malla != 'cuerpo':  # en los modelos de una sola malla la chapa sería más fina que la rejilla
        p.elipse(c + v3(0, .022, -.010) * e, v3(r[0] + .012 * e, r[1] + .004 * e, r[2] + .006 * e), op='-')
    p.plano((0, y - .055 * e, 0), (0, -1, 0), op='&') if carrillera else p.plano((0, y, 0), (0, -1, .0), op='&')
    if carrillera:
        p.caja((0, y - .08 * e, c[2] + r[2]), (r[0] * .80, .08 * e, r[2] * .95), .012 * e, op='-')
    p.plano((0, y + .013 * e, 0), (0, 1, 0), op='p', mat=borde, modo=2, off=.011 * e, rel=.004 * e)
    if nasal:
        p.caja((0, y - .016 * e, c[2] + r[2] + .012 * e), v3(.008, .034, .005) * e, .003 * e, mat=borde)
    if cresta:
        p.toro(c + v3(0, .012, -.010) * e, r[1] + .020 * e, .010 * e, R=np.array([[0, 1., 0], [0, 0, 1.], [1., 0, 0]]), arco=105, mat=borde, k=.01 * e)
    if cuernos is not None:
        cornamenta(m, a, cuernos, malla, estilo_c, tam_c)
    return p


def sombrero(m, a, mt, borde, malla='yelmo', alto=.34, ala_=.2):
    """Sombrero de mago de ala ancha y punta caída."""
    e, c, r = a.e, a.cc, a.cr
    p = m.parte(mt, malla=malla, hueso='head', s=.03, k=.03 * e)
    y = a.cmax[1] - .055 * e
    o = v3(0, y, c[2] - .008 * e)
    p.cil(o, o + v3(0, .012, 0) * e, ala_ * e, ala_ * .92 * e, .005 * e)
    p.tubo(o, o + v3(0, alto * .62, -.02) * e, o + v3(.03, alto, -.15) * e, r[2] + .012 * e, .012 * e, .75)
    p.elipse(o - v3(0, .075, 0) * e, v3(r[0] + .006 * e, .08 * e, r[2] + .004 * e), op='-')
    b = m.parte(borde, malla=malla, hueso='head', s=.03)
    b.toro(o + v3(0, .028, -.002) * e, r[2] + .012 * e, .011 * e, fy=1.4)
    return p


def pelo(m, a, mt, estilo='corto', malla='pelo'):
    """Peinados construidos con mechones que siguen la curva del cráneo y luego caen."""
    e, c, r = a.e, a.cc, a.cr
    p = m.parte(mt, malla=malla, hueso='head', s=.03, k=.012 * e)
    al = np.random.default_rng(5)
    yo = a.c.ojos['l'][0][1]
    base = c + v3(0, .022, -.012) * e
    R = v3(r[0] + .008 * e, r[1] - .014 * e, r[2] + .003 * e)
    p.elipse(base, R)
    p.elipse((0, yo - .028 * e, c[2] + r[2] * 1.02), v3(r[0] * .90, .082 * e, r[2] * .94), op='-', k=.012 * e)  # cara
    p.plano((0, yo - .045 * e, c[2]), (0, -1, .62), op='&', k=.01 * e)
    if estilo == 'rapado':
        return p
    nuca = v3(0, .30, -.95)
    F = {  # número, largo (vueltas al cráneo + caída), alza, grosor, desorden
        'corto': (46, .075, .05, .017, .16), 'melena': (52, .23, .13, .023, .12), 'largo': (56, .40, .12, .023, .08), 'coleta': (46, .19, .05, .018, .05),
        'mono': (46, .19, .05, .018, .05), 'trenzas': (44, .20, .06, .018, .06), 'salvaje': (60, .20, .34, .024, .5), 'cresta': (0, 0, 0, 0, 0)}[estilo]
    n, largo, alza, gr, lio = F
    recoge = estilo in ('coleta', 'mono', 'trenzas')
    for i in range(n):
        u = (i + .5) / n
        fi, th = np.arccos(1 - u * 1.22), i * 2.39996
        q = v3(np.sin(fi) * np.sin(th), np.cos(fi), np.sin(fi) * np.cos(th))
        if q[2] > .30 and q[1] < .42:
            continue
        l, P, x = largo * (.8 + .4 * al.random()) * e, [], 0.
        if q[2] > .45 and not recoge:
            l = min(l, .10 * e)
        rnd = (al.random(3) - .5) * 2 * lio
        lado = 1. if q[0] >= 0 else -1.
        o = base + q * R
        N = 14
        for k in range(N + 1):
            t = k / N
            P.append(o + q * alza * e * .16 * np.sin(np.pi * min(1, t * .8 + .1)) * (1 if q[1] > -.4 else .6))
            if recoge:
                d = nuca - q
                if np.linalg.norm(d) < .12:
                    break
            else:  # raya al medio: hacia los lados y hacia atrás, después cae
                d = v3(lado * (.9 if q[2] > .1 else .35), -.55, -.55 if q[2] < .45 else .15) + rnd
            d = d - q * (d @ q) if (o[1] > yo - .02 * e or recoge) else v3(q[0] * .10, -1, q[2] * .10 - (.06 if q[2] < 0 else 0)) + rnd * .5
            d = d / np.linalg.norm(d)
            o = o + d * l / N
            if o[1] > yo - .02 * e or recoge:
                z = (o - base) / R
                q = z / np.linalg.norm(z)
                o = base + q * R
        A, B, C = P[0], P[len(P) // 2], P[-1]
        p.tubo(A, 2 * B - (A + C) / 2, C, gr * e, (.005 if not recoge else .012) * e, 1.3)
    k = base + nuca / np.linalg.norm(nuca) * R
    if estilo == 'coleta':
        p.elipse(k, .030 * e)
        for i in range(7):
            f = i * .9
            s = v3(np.cos(f) * .016, 0, np.sin(f) * .012) * (i > 0)
            p.tubo(k + s * e, k + (s + v3(0, .035, -.105)) * e, k + (s * 1.6 + v3(0, -.27 - .02 * (i % 3), -.085)) * e, .021 * e, .005 * e, 1.4)
        g = m.parte(mat('cuero', '#5a3a24'), malla=malla, hueso='head', s=.03)
        g.toro(k + v3(0, .004, -.018) * e, .020 * e, .007 * e, (0, .3, -1))
    if estilo == 'mono':
        o = k + v3(0, .025, -.012) * e
        p.elipse(o, v3(.043, .040, .040) * e)
        for i in range(4):
            p.toro(o, (.030 - .004 * i) * e, .012 * e, rot(x=50 + 24 * i, z=30 * i) @ v3(0, 1, 0))
    if estilo == 'cresta':
        for i in range(13):
            t = np.radians(158 - 17.5 * i)
            o = base + v3(0, np.sin(t), np.cos(t)) * R * .97
            h = (.085 + .05 * np.sin(np.pi * i / 12)) * e
            d = v3(0, np.sin(t), np.cos(t))
            p.tubo(o, o + d * h * .6, o + d * h + v3(0, 0, -.045) * e, .024 * e, .005 * e, 1.2)
    if estilo == 'trenzas':
        q = m.parte(mt.de(frec=2, rel=1.2), malla=malla, hueso='head', sim=True, s=.05)
        o = base + v3(.80, -.28, -.50) * R
        for i in range(9):
            w = .0065 * (-1) ** i
            q.elipse(o + v3(.012 + w - .001 * i, -.026 * i, -.012 + .004 * i) * e, v3(.0165 - .0006 * i, .022, .0155 - .0006 * i) * e, rot(z=24 * (-1) ** i), k=.004 * e, hueso='head' if i < 3 else 'spine_03')
        q.tubo(o + v3(.004, -.235, .022) * e, o + v3(.004, -.26, .022) * e, o + v3(.002, -.29, .024) * e, .011 * e, .003 * e, hueso='spine_03')
        g = m.parte(mat('oro', '#a9803c'), malla=malla, hueso='spine_03', s=.03, sim=True)
        g.toro(o + v3(.004, -.236, .022) * e, .011 * e, .005 * e)
    return p


def barba(m, a, mt, largo=.10, malla='pelo'):
    e, c, r = a.e, a.cc, a.cr
    p = m.parte(mt, malla=malla, hueso='head', s=.03, k=.018 * e)
    al = np.random.default_rng(8)
    y = a.c.ojos['l'][0][1] - .072 * e
    for i in range(22):
        an = np.radians(-78 + 156 * (i % 11) / 10)
        f = i // 11
        o = v3(np.sin(an) * r[0] * .88, y - (.012 + .022 * f) * e - .012 * e * np.cos(an), c[2] + .01 * e + np.cos(an) * (r[2] - .024 * e) * (1 - .06 * f))
        l = largo * e * (.55 + .6 * np.cos(an) ** 2) * (.8 + .4 * al.random())
        p.tubo(o, o + v3(np.sin(an) * .012, -.45 * l / e, .018) * e, o + v3(-np.sin(an) * .02, -l / e, .012 - .02 * f) * e, .017 * e, .003 * e, 1.1)
    for s in (-1, 1):  # bigote
        p.tubo((0, y + .013 * e, a.cmax[2] - .012 * e), (.022 * s * e, y + .016 * e, a.cmax[2] - .016 * e), (.043 * s * e, y - .022 * e, a.cmax[2] - .036 * e), .0085 * e, .003 * e)
    return p


def cristales(m, mt, c, r, n, malla, hueso, dir=(0, 1, 0), semilla=2, sim=False, ab=.6):
    """Racimo de cristales."""
    al = np.random.default_rng(semilla)
    p = m.parte(mt, malla=malla, hueso=hueso, s=.01, sim=sim)
    d0 = np.asarray(dir, float) / np.linalg.norm(dir)
    for i in range(n):
        d = d0 + (al.random(3) - .5) * ab * (2 if i else 0)
        d /= np.linalg.norm(d)
        l = r * (1. if i == 0 else .4 + .5 * al.random())
        o = np.asarray(c, float) + (al.random(3) - .5) * r * .35 * (i > 0)
        B = base_y(d) @ rot(y=al.random() * 90)
        w = l * (.15 + .06 * al.random())
        hexa = disco(w, 6)
        # prisma hexagonal con punta: tronco y pirámide mediante caja afilada
        p.caja(o + d * l * .38, (w, l * .42, w * .9), w * .12, B, tx=-.12, tz=-.12)
        p.caja(o + d * l * .88, (w * .52, l * .14, w * .46), w * .05, B, tx=-.85, tz=-.85)
    return p


# ───────────────────────── añadidos ─────────────────────────
def esclavina(m, a, mt, borde, malla='hombreras', largo=.2, rag=0., n=11, capas=1):
    """Manto corto sobre los hombros."""
    e = a.e
    y = a.cuello[1] + .012 * e
    for k in range(capas):
        p = m.parte(mt if k == 0 or not isinstance(mt, (list, tuple)) else mt, malla=malla, k=.03 * e, s=.05)
        b = {'c': ('spine_03', None)}
        r0, r1 = (.085 * e, .078 * e), ((a.hombro[0] + .075 * e) * (1 - .12 * k), (.155 - .012 * k) * e)
        o = (0, y + .012 * e * k, a.cuello[2] - .006 * e)
        h = (largo - .055 * k) * e
        kw = dict(n=n, amp=.012 * e, rag=rag, ex=.62, giro=.7 * k)
        p.falda(o, r0, r1, h, .0075 * e, hueso='spine_03', **kw)
        p.elipse((a.hombro[0] + .02 * e, a.hombro[1] - .10 * e, a.hombro[2]), .004 * e, sim=True, hueso='hombro_l')
        if borde is not None:
            p.orilla(o, r0, r1, h, .014 * e, borde, .002 * e, **kw)
    return p


def collar_alto(m, a, mt, borde=None, alto=.16, puntas=0, malla='hombreras', abre=1.55, arco=128):
    """Cuello alto abierto por delante."""
    e = a.e
    p = m.parte(mt, malla=malla, hueso='spine_03', s=.01)
    o = v3(0, a.cuello[1] - .035 * e, a.cuello[2] - .0 * e)
    R = rot(y=180) @ rot(z=180)  # la falda se da la vuelta: crece hacia arriba
    r0, r1 = (.095 * e, .09 * e), (.095 * abre * e, .09 * abre * 1.05 * e)
    kw = dict(n=3, amp=.004 * e, arco=arco, ex=.8, R=R)
    p.falda(o, r0, r1, alto * e, .006 * e, **kw)
    if borde is not None:
        p.orilla(o, r0, r1, alto * e, .012 * e, borde, .003 * e, **kw)
    for i in range(puntas):
        an = np.radians(180 + (i - (puntas - 1) / 2) * 2 * (arco - 24) / max(1, puntas - 1))
        d = v3(np.sin(an), 0, np.cos(an))
        b = o + d * r1[0] * .97 + v3(0, alto * .9, 0) * e
        p.tubo(b, b + (d * .02 + v3(0, .055, 0)) * e, b + (d * .015 + v3(0, .12, 0)) * e, .013 * e, .001, mat=borde)
    return p


def halo(m, a, mt, r=.2, malla='yelmo', puntas=0, z=-.13, y=.05, gr=.008, disco_=None):
    """Aro luminoso tras la cabeza."""
    e = a.e
    o = a.cc + v3(0, y, z) * e
    p = m.parte(mt, malla=malla, hueso='head', s=.02)
    R = rot(x=90)
    p.toro(o, r * e, gr * e, R=R)
    for i in range(puntas):
        an = 2 * np.pi * i / puntas
        d = v3(np.sin(an), np.cos(an), 0)
        l = (.075 if i % 2 == 0 else .042) * e
        p.caps(o + d * r * e, o + d * (r * e + l), gr * e, .001)
    if disco_ is not None:
        q = m.parte(disco_, malla=malla, hueso='head', s=.02)
        q.cil(o - v3(0, 0, .003), o + v3(0, 0, .003), r * .93 * e, None, .002)
    return p


def costillas(m, a, mt, malla='pecho', n=5, off=.012):
    """Costillar de hueso sobre el pecho."""
    e = a.e
    p = m.parte(mt, malla=malla, hueso='spine_03', s=.01, k=.006 * e)
    y1 = a.pecho[1] + .20 * e
    zf = lambda y, x: a.frente(y, x) + off * e
    p.caps((0, y1 + .01 * e, zf(y1, 0) + .004 * e), (0, y1 - .17 * e, zf(y1 - .17 * e, 0) + .004 * e), .014 * e, .009 * e, fz=.8)
    for i in range(n):
        y = y1 - .036 * i * e
        cz, rx, rz = a.torso(y - .03 * e)
        x = rx + off * e
        p.tubo((.008 * e, y, zf(y, 0)), (x * .82, y + .012 * e, zf(y, x * .6) + .02 * e), (x * 1.02, y - .045 * e, cz - .01 * e), (.0115 - .0008 * i) * e, .006 * e, sim=True)
    return p


def bufanda(m, a, mt, borde=None, colas=2, malla='yelmo', largo=.5):
    e = a.e
    p = m.parte(mt, malla=malla, hueso='spine_03', s=.02, k=.02 * e)
    o = v3(0, a.cuello[1] + .004 * e, a.cuello[2] + .012 * e)
    p.toro(o, .083 * e, .030 * e, (0, 1, .14), fz=1.02, fy=.85).toro(o - v3(0, .036, -.004) * e, .100 * e, .028 * e, (.08, 1, .2), fz=.98, fy=.8)
    for i in range(colas):
        q = m.parte(mt, malla=malla, piel=piel_capa(m, a, a.hombro[1] + .05 * e))
        s = 1 if i == 0 else -1
        q.falda(o + v3(.05 * s, -.01, -.085) * e, (.05 * e, .05 * e), (.075 * e, .16 * e), (largo - .09 * i) * e, .007 * e, n=3, amp=.02 * e, arco=62, rag=.18, ex=1, R=rot(y=180 + 14 * s), giro=i * 2.)
    return p


def vendas(m, a, mt, t0=1.05, t1=1.98, malla='guantes', pierna=False):
    e = a.e
    p = m.parte(mt, malla=malla, piel='cuerpo', sim=True)
    f = a.pierna if pierna else a.brazo
    c0, r0 = f(t0)
    c1, r1 = f(t1)
    p.cuerpo(.0065 * e, .004)
    d = (c1 - c0) / np.linalg.norm(c1 - c0)
    p.plano(c0, -d, op='&').plano(c1, d, op='&')
    if pierna:
        p.caja((.3, .5, 0), (.29, .6, .4), op='&')
    # vueltas de tela en relieve
    n = 7
    for i in range(n):
        o = c0 + (c1 - c0) * (i + .5) / n
        p.plano(o, d + v3(0, 0, .35 * (-1) ** i) * (.6 if not pierna else .4), op='p', mat=None, modo=2, off=.0015 * e, rel=-.004 * e)
    return p


def hojas(m, a, mt, c, r, n, malla, hueso, tam=.07, sim=True, semilla=4, hacia=(0, -1, 0), forma='hoja', gr=.0035):
    """Hojas o plumas superpuestas sobre un elipsoide."""
    e = a.e
    al = np.random.default_rng(semilla)
    p = m.parte(mt, malla=malla, hueso=hueso, sim=sim, s=.02)
    h = np.asarray(hacia, float)
    for i in range(n):
        u = (i + .5) / n
        z, f = .95 - 1.15 * u, i * 2.39996
        d = v3(np.sqrt(max(0, 1 - z * z)) * np.cos(f), z, np.sqrt(max(0, 1 - z * z)) * np.sin(f))
        o = np.asarray(c, float) + d * r
        nn = d / r
        nn /= np.linalg.norm(nn)
        t = h - nn * (h @ nn) + (al.random(3) - .5) * .5
        t = t - nn * (t @ nn) * .75
        t /= np.linalg.norm(t)
        l = tam * e * (.75 + .5 * al.random())
        # el eje -Y de la hoja sigue la caída; Z mira hacia fuera
        R = base_y(-t, nn)
        p.prisma(EMBLEMAS[forma](l * .5), o + t * l * .32 + nn * .006 * e, gr * e, R, curva=l * .9, bisel=.4)
    return p


def glifo(p, c, r, mt, R=None, tipo=0, e=1., gr=.0032, sim=False, prof=.05):
    """Runa de luz pintada sobre una pieza."""
    R = np.eye(3) if R is None else R
    L = lambda a, b: p.prisma(poli((a[0] * r - 1e-4, a[1] * r), (b[0] * r, b[1] * r), (a[0] * r + 1e-4, a[1] * r + 1e-4)), c, prof * e, R, op='p', mat=mt, off=gr * e, sim=sim, rel=-.0015 * e)
    T = [[((0, -1), (0, 1)), ((0, 1), (.6, .35)), ((.6, .35), (0, -.1))], [((-.5, -1), (0, 1)), ((0, 1), (.5, -1)), ((-.28, -.1), (.28, -.1))], [((0, -1), (0, 1)), ((-.55, .45), (.55, -.45)), ((-.55, -.45), (.55, .45))],
         [((-.5, 1), (.5, .3)), ((.5, .3), (-.5, -.3)), ((-.5, -.3), (.5, -1))], [((0, 1), (.6, 0)), ((.6, 0), (0, -1)), ((0, -1), (-.6, 0)), ((-.6, 0), (0, 1)), ((0, .35), (0, -.35))], [((-.5, 1), (-.5, -1)), ((.5, 1), (.5, -1)), ((-.5, .2), (.5, -.2))]]
    for x, y in T[tipo % len(T)]:
        L(x, y)
    return p


def delantal(m, a, mt, borde, malla='pantalones', largo=.62, ancho=.17):
    faldon(m, a, mt, borde, ancho, largo, atras=False, malla=malla, n=5, off=.034)
    e = a.e
    p = m.parte(mt, malla='pecho', piel='cuerpo')
    p.cuerpo(.02 * e, .012)
    y0, y1 = a.pelvis[1] + .03 * e, a.pecho[1] + .16 * e
    f = poli((.16, 0), (.15, .16), (.10, y1 / e - y0 / e), esp=True) * e
    p.prisma(f, (0, y0, .3), .3, op='&')
    p.prisma(f, (0, y0, .3), .3, op='p', modo=2, off=.010 * e, mat=borde, rel=.003 * e)
    return p


def diadema(m, a, mt, gema=None, malla='yelmo', puntas=0, ancho=.018):
    e = a.e
    y = a.c.ojos['l'][0][1] + .045 * e
    p = m.parte(mt, malla=malla, hueso='head', s=.02)
    p.cuerpo(.009 * e, .008).cuerpo(.009 * e, 'cabeza')
    p.plano((0, y + ancho * e, 0), (0, 1, .12), op='&').plano((0, y - ancho * e, 0), (0, -1, -.12), op='&')
    z = a.cmax[2] - .012 * e
    for i in range(puntas):
        an = np.radians((i - (puntas - 1) / 2) * 34)
        o = a.cc * v3(0, 0, 1) + v3(np.sin(an) * (a.cr[0] + .006 * e), y + .008 * e, np.cos(an) * (a.cr[2] + .002 * e))
        l = (.075 if i == puntas // 2 else .05) * e
        p.prisma(poli((.014 * e, -.012 * e), (.010 * e, l * .4), (0, l), esp=True), o, .004 * e, rot(y=np.degrees(an), x=6), bisel=.5)
    if gema is not None:
        q = m.parte(gema, malla=malla, hueso='head', s=.02)
        q.elipse((0, y + .004 * e, z + .002 * e), v3(.013, .017, .010) * e)
    return p


def gafas(m, a, mt, cristal, malla='yelmo', frente=True):
    """Lentes de herrero (sobre la frente o los ojos)."""
    e = a.e
    c, r = a.c.ojos['l']
    y = c[1] + (.052 if frente else 0) * e
    p = m.parte(mt, malla=malla, hueso='head', s=.02, sim=True)
    z = c[2] + r + (.004 if frente else .006) * e
    p.cil((c[0], y, z - .012 * e), (c[0], y + .004 * e, z + .016 * e), .025 * e, .023 * e)
    p.cil((c[0], y, z + .006 * e), (c[0], y + .006 * e, z + .03 * e), .018 * e, op='-')
    p.cuerpo(.007 * e, .008).cuerpo(.007 * e, 'cabeza') if False else None
    q = m.parte(cristal, malla=malla, hueso='head', s=.02, sim=True)
    q.elipse((c[0], y + .002 * e, z + .006 * e), v3(.018, .018, .007) * e)
    b = m.parte(mat('cuero', '#3a281c'), malla=malla, hueso='head', s=.02)
    b.cuerpo(.006 * e, .008).cuerpo(.006 * e, 'cabeza').plano((0, y + .011 * e, 0), (0, 1, 0), op='&').plano((0, y - .011 * e, 0), (0, -1, 0), op='&')
    return p
