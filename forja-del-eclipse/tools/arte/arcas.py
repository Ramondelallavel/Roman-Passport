"""Arcas: los cofres vistos de cerca, para la escena de la recompensa y la tienda.

Comparten medidas y pivote con los `cofre_*` del mundo, pero tienen el detalle de un arma: remaches, molduras, cerraduras y tesoro.
"""
from mundo import *
from mundo import _mat as fino
from piezas import EMBLEMAS, estrella, poli, luna, disco, curva

W, H, F = .50, .27, .34          # medio ancho, medio alto y medio fondo del arca
Y0 = .06                         # patas
Y1 = Y0 + 2 * H                  # labio

# clase: (cuerpo, color, herraje, color, brillo, emblema)
ARCAS = {
    'madera': ('madera', '#7d5430', 'hierro', '#5e5a58', None, 'aro'),
    'hierro': ('hierro', '#59606c', 'acero', '#a9b2bf', None, 'cruz'),
    'oro': ('madera', '#5a1f1c', 'oro', '#e2a83c', '#ffce5a', 'sol'),
    'eclipse': ('laca', '#1c1430', 'oro', '#d99b3a', '#b06bff', 'eclipse'),
    'secreto': ('madera', '#27433f', 'bronce', '#86a08c', '#4affd0', 'ojo'),
    'semanal': ('cuero', '#233f86', 'acero', '#c3cede', '#7cc4ff', 'luna'),
    'temporada': ('cuero', '#7c1f3c', 'oro', '#e6b052', '#ff86b4', 'estrella'),
    'rango': ('laca', '#2a2530', 'oro', '#cf9a34', '#ff4d38', 'corona'),
}


def _remaches(q, pts, r=.012):
    for p in pts:
        q.elipse(p, (r, r, r))


def _marco(q, x, y, z, hx, hy, g=.022, s=.014, cara=1):
    """Moldura rectangular sobre la cara delantera o trasera."""
    for a in (-1, 1):
        q.caja((x, y + a * (hy - g / 2), z), (hx, g / 2, s), .005)
        q.caja((x + a * (hx - g / 2), y, z), (g / 2, hy, s), .005)


def _emblema(t, he, g, n, c, r, base):
    """Emblema sobre una placa redonda, mirando a +Z."""
    x, y, z = c
    he.cil((x, y, z - .012), (x, y, z + .012), r, None, .004)
    he.toro((x, y, z + .012), r * .96, r * .11, (0, 0, 1))
    if n == 'eclipse':
        he.prisma(estrella(12, r * 1.72, r * 1.02), (x, y, z - .002), .012, bisel=.5)
        t.parte(base).cil((x, y, z + .006), (x, y, z + .022), r * .66, None, .004)
        t.parte(g).toro((x, y, z + .020), r * .70, r * .085, (0, 0, 1))
    elif n == 'sol':
        he.prisma(estrella(8, r * 1.34, r * .95), (x, y, z - .004), .010, bisel=.5).prisma(estrella(8, r * .72, r * .42), (x, y, z + .016), .010, bisel=.7)
        t.parte(g).elipse((x, y, z + .024), (r * .30, r * .30, r * .20))
    elif n == 'ojo':
        he.prisma(poli((r * .82, 0), (r * .4, r * .42), (0, r * .52), (-r * .4, r * .42), (-r * .82, 0), (-r * .4, -r * .42), (0, -r * .52), (r * .4, -r * .42)), (x, y, z + .014), .010, bisel=.6)
        t.parte(g).elipse((x, y, z + .024), (r * .28, r * .28, r * .16))
        t.parte(fino('liso', '#04100e', sucio=0, rug=.2)).elipse((x, y, z + .028), (r * .07, r * .24, r * .16))
    elif n in ('luna', 'estrella'):
        f = luna(r * .66) if n == 'luna' else estrella(5, r * .74, r * .32)
        he.prisma(f, (x, y + (r * .12 if n == 'luna' else 0), z + .016), .012, bisel=.6)
        t.parte(g).elipse((x, y + (r * .20 if n == 'luna' else 0), z + .024), (r * .17,) * 3)
    elif n == 'corona':
        he.prisma(poli((r * .66, -r * .42), (r * .74, r * .42), (r * .34, r * .02), (0, r * .62), esp=True), (x, y, z + .016), .012, bisel=.5)
        t.parte(g).elipse((x, y - r * .14, z + .026), (r * .19, r * .19, r * .14))
    elif n == 'cruz':
        he.prisma(EMBLEMAS['rombo'](r * .72), (x, y, z + .014), .010, bisel=.7)
    else:
        he.toro((x, y - r * .10, z + .034), r * .52, r * .13, (0, .25, 1))
        he.elipse((x, y + r * .46, z + .026), (r * .22, r * .2, r * .2))


def _arca(K, k):
    tc, cc, th, ch, br, em = ARCAS[k]
    cu = fino(tc, cc, sucio=.5) if tc != 'laca' else fino('liso', cc, rug=.28, sucio=.35, desgaste=.7, var=.7, luz=tono(rgb(cc), 2.1, 0, .9))
    he = fino(th if th != 'bronce' else 'oro', ch, sucio=.45, desgaste=.9)
    ne = fino('liso', '#0c0a0e', sucio=0, rug=.6)
    fo = fino('tela', '#4a1420')
    g = luz(br, .8) if br else fino('oro', '#e8b84a')
    rico = k in ('oro', 'eclipse', 'temporada', 'rango')
    lados = (-1, 1)

    # ── cuerpo ──
    m = K(f'arca_{k}', 'objeto', 3000 if rico else 2600, 1.4, 1., r=.6)
    p = m.parte(cu)
    if tc == 'madera':
        for i in range(4):  # tablas horizontales con juntas
            y, h = Y0 + H / 4 + i * H / 2, H / 4 - .004
            p.caja((0, y, 0), (W - .012 - .003 * (i % 2), h, F - .012 - .003 * ((i + 1) % 2)), .008)
        p.caja((0, Y0 + H, 0), (W - .03, H - .01, F - .03), .01)
    else:
        p.caja((0, Y0 + H, 0), (W - .012, H, F - .012), .012)
        if tc == 'cuero':  # capitoné: hoyuelos con botón
            for s in lados:
                for ix in range(-3, 4):
                    for iy in range(3):
                        x, y = ix * .115 + (.0575 if iy % 2 else 0), Y0 + .13 + iy * .14
                        if abs(x) < .40 and abs(abs(x) - .30) > .05 and not (s > 0 and abs(x) < .13):
                            p.elipse((x, y, s * (F - .004)), (.026, .026, .020), op='-')
    p.caja((0, Y1 - .13, 0), (W - .06, .20, F - .06), .01, op='-', mat=fo)
    q = m.parte(he)
    for y, a, t in ((Y0 + .022, .030, .012), (Y1 - .024, .026, .010)):  # zócalo y labio
        q.caja((0, y, F - .004), (W + .012, a, t), .005).caja((0, y, -F + .004), (W + .012, a, t), .005)
        q.caja((W - .004, y, 0), (t, a, F + .012), .005).caja((-W + .004, y, 0), (t, a, F + .012), .005)
    for sx in lados:  # cantoneras
        for sz in lados:
            q.caja((sx * (W - .03), Y0 + H, sz * (F - .003)), (.036, H, .012), .004).caja((sx * (W - .003), Y0 + H, sz * (F - .03)), (.012, H, .036), .004)
            q.elipse((sx * (W - .02), Y0 - .018, sz * (F - .02)), (.062, .045, .062))
            if rico:
                q.elipse((sx * (W + .01), .012, sz * (F + .01)), (.030, .018, .036))
    for sx in lados:  # flejes con remaches
        for sz in lados:
            q.caja((sx * .30, Y0 + H, sz * (F - .001)), (.034, H, .013), .004)
            _remaches(q, [(sx * .30, Y0 + .10 + i * .115, sz * (F + .012)) for i in range(4)])
        _remaches(q, [(sx * (W - .03), Y0 + .10 + i * .115, F + .010) for i in range(4)], .009)
        _remaches(q, [(sx * (W + .010), Y0 + .10 + i * .17, z) for i in range(3) for z in (-F + .03, F - .03)], .010)
        # asa lateral
        q.caja((sx * (W + .004), Y0 + .34, 0), (.012, .032, .085), .004)
        q.toro((sx * (W + .034), Y0 + .29, 0), .062, .0115, (1, 0, 0), fy=1.)
    if rico:  # paneles hundidos con moldura
        for sz in lados:
            _marco(q, 0, Y0 + H, sz * (F - .004), .245, .19)
    if k == 'secreto':  # raíces que lo abrazan
        ra = m.parte(fino('corteza', '#3c3226'), k=.012)
        for a, b, c, r in (((-.52, .0, .30), (-.36, .34, .40), (-.10, .10, .37), .022), ((.52, .02, .28), (.40, .22, .40), (.46, .56, .30), .020), ((-.50, .5, .05), (-.56, .2, .22), (-.44, .0, .36), .020), ((.2, .02, .38), (.30, .10, .40), (.48, .05, .34), .016)):
            ra.tubo(a, b, c, r, r * .4)
        m.parte(luz(br, .7)).elipse((-.18, .16, F + .008), (.016, .05, .006)).elipse((.18, .16, F + .008), (.016, .05, .006))
    if k == 'eclipse':  # cristales en las esquinas
        cr = m.parte(fino('cristal', '#7a3df0', emite=.35, cluz='#b06bff'))
        for sx in lados:
            for i, (dx, dz, h, r, z_) in enumerate(((.0, .0, .16, .030, 14), (.045, -.02, .10, .022, 34), (-.02, .035, .11, .020, -6))):
                b = v3(sx * (W - .02 + dx * .6), Y0 - .01, F - .01 + dz)
                d = v3(sx * np.sin(np.radians(z_)), np.cos(np.radians(z_)), .28 + .1 * i)
                cr.cil(b, b + d * h, r, .002, .001)
    if rico:  # gemas del labio
        z = m.parte(g)
        for x in (-.40, -.20, .20, .40):
            z.elipse((x, Y1 - .024, F + .008), (.013, .013, .010))
    # cerradura
    q.prisma(poli((.075, .07), (.085, -.02), (.05, -.10), (0, -.135), esp=True), (0, Y1 - .075, F + .004), .016, bisel=.35)
    m.parte(ne).cil((0, Y1 - .065, F + .0), (0, Y1 - .065, F + .026), .013, None, .001).caja((0, Y1 - .09, F + .012), (.006, .022, .014), .001)
    _remaches(q, [(s * .055, Y1 - .035, F + .020) for s in lados] + [(0, Y1 - .175, F + .018)], .008)
    # tesoro
    mo = m.parte(fino('oro', '#f0b63c', luz='#fff2b8', emite=.10, cluz='#ffcf60', rug=.22), k=.004)
    mo.elipse((0, Y1 - .17, 0), (W - .09, .13, F - .09))
    al = np.random.default_rng(5)
    for i in range(46):
        a, r = al.uniform(0, 2 * np.pi), np.sqrt(al.random())
        x, z = np.cos(a) * r * (W - .12), np.sin(a) * r * (F - .11)
        y = Y1 - .17 + .13 * np.sqrt(max(0, 1 - (x / (W - .09)) ** 2 - (z / (F - .09)) ** 2)) + .004
        d = uni((al.normal() * .5, 1, al.normal() * .5))
        mo.cil(v3(x, y, z) - d * .005, v3(x, y, z) + d * .005, .036, None, .002)
    for (x, z), c in zip(((-.16, .08), (.18, .02), (.02, -.10), (.27, .12)), ('#ff4a4a', '#4aa0ff', '#5aff9a', '#d07aff')):
        m.parte(luz(c, .35)).elipse((x, Y1 - .035, z), (.030, .024, .030))

    # ── tapa: el pivote es la bisagra ──
    t = K(f'arca_{k}_tapa', 'objeto', 2400 if rico else 2000, 1.4, 1., r=.6, pivote=[0, Y1, -F])
    p = t.parte(cu)
    R = F - .004
    eje = ((-W + .012, 0, F), (W - .012, 0, F))
    if tc == 'madera':  # duelas
        for i in range(7):
            a = np.pi * (i + .5) / 7
            c = v3(0, np.sin(a) * (R - .030), F - np.cos(a) * (R - .030))
            p.caja(c, (W - .012 - .003 * (i % 2), .026, R * .222), .006, rot(x=-np.degrees(a) + 90))
        p.cil(*eje, R - .036, None, .002).plano((0, 0, 0), (0, -1, 0), op='&')
    else:
        p.cil(*eje, R - .006, None, .004).plano((0, 0, 0), (0, -1, 0), op='&')
        if tc == 'cuero':
            for i in range(1, 6):
                a = np.pi * i / 6
                for ix in range(-3, 4):
                    x = ix * .115 + (.0575 if i % 2 else 0)
                    if abs(x) < .40 and abs(abs(x) - .30) > .05:
                        p.elipse((x, np.sin(a) * R, F - np.cos(a) * R), (.024, .024, .024), op='-')
    p.cil((-W + .05, -.01, F), (W - .05, -.01, F), R - .06, None, .002, op='-', mat=fo)
    q = t.parte(he)
    for x, a in ((-W + .022, .024), (-.30, .034), (.30, .034), (W - .022, .024)):  # aros
        q.cil((x - a, 0, F), (x + a, 0, F), R + .010, None, .004)
    q.cil((-W - .1, 0, F), (W + .1, 0, F), R - .012, None, .001, op='-')
    q.plano((0, 0, 0), (0, -1, 0), op='&')
    q2 = t.parte(he)
    for s, z in ((1, 2 * F - .002), (-1, .002)):
        q2.caja((0, .024, z), (W + .010, .024, .012), .004)
    for sx in lados:
        q2.caja((sx * (W - .004), .024, F), (.012, .024, F), .004)
        for i in range(1, 6):
            a = np.pi * i / 6
            y, z = np.sin(a) * (R + .012), F - np.cos(a) * (R + .012)
            _remaches(q2, [(sx * .30, y, z)], .012)
            _remaches(q2, [(sx * (W - .022), y, z)], .008)
        # testero
        q2.toro((sx * (W - .010), .11, F), .075 if rico else .06, .011, (1, 0, 0))
    # pestillo y emblema
    q2.caja((0, .0, 2 * F + .012), (.040, .060, .014), .006).cil((0, -.028, 2 * F + .012), (0, -.028, 2 * F + .034), .018, None, .003)
    a = np.radians(38)
    d = v3(0, np.sin(a), np.cos(a))
    E = Giro(t, d, v3(0, 0, F) + d * (R + .004))
    _emblema(E, E.parte(he), g, em, (0, 0, 0), .105 if rico else .078, ne if k != 'eclipse' else fino('liso', '#07040c', sucio=0, rug=.15))
    if k == 'secreto':
        ra = t.parte(fino('corteza', '#3c3226'), k=.012)
        ra.tubo((-.44, .0, .66), (-.40, .30, .60), (-.12, .36, .36), .020, .010).tubo((.46, .02, .60), (.44, .30, .42), (.16, .37, .30), .018, .008)
        t.parte(fino('pelambre', '#4c6a2e')).elipse((.30, .30, .22), (.12, .03, .09)).elipse((-.33, .27, .16), (.10, .03, .07))
    if k == 'eclipse':
        cr = t.parte(fino('cristal', '#7a3df0', emite=.35, cluz='#b06bff'))
        for x, h, gx in ((-.10, .10, -16), (0, .15, 0), (.10, .10, 16), (-.18, .06, -28), (.18, .06, 28)):
            b = v3(x, R - .03, F - .03)
            d = v3(np.sin(np.radians(gx)), np.cos(np.radians(gx)), -.12)
            cr.cil(b, b + d * (h + .03), .026 if h > .08 else .018, .002, .001)
    if k == 'rango':  # alas de los laureles
        for s in lados:
            for i in range(5):
                a = np.radians(20 + i * 24)
                q2.elipse((s * (.05 + .16 * np.cos(a)) , R + .02 + .11 * np.sin(a), F), (.034, .013, .010), rot(z=s * (np.degrees(a) + 70)))


class Giro:
    """Coloca piezas dibujadas mirando a +Z sobre una superficie inclinada."""

    def __init__(self, m, n, o):
        z = uni(n)
        x = v3(1, 0, 0)
        self.m, self.R, self.o = m, np.stack([x, np.cross(z, x), z], 1), np.asarray(o, float)

    def parte(self, *a, **k):
        return _Girada(self.m.parte(*a, **k), self.R, self.o)


class _Girada:
    def __init__(self, p, R, o):
        self.p, self.R, self.o = p, R, o

    def _q(self, c):
        return self.o + self.R @ np.asarray(c, float)

    def elipse(self, c, r, R=None, **o):
        self.p.elipse(self._q(c), r, self.R if R is None else self.R @ R, **o)
        return self

    def prisma(self, f, c, T, R=None, **o):
        self.p.prisma(f, self._q(c), T, self.R if R is None else self.R @ R, **o)
        return self

    def cil(self, a, b, *r, **o):
        self.p.cil(self._q(a), self._q(b), *r, **o)
        return self

    def toro(self, c, R0, r, eje=(0, 1, 0), **o):
        self.p.toro(self._q(c), R0, r, tuple(self.R @ np.asarray(eje, float)), **o)
        return self


def arcas():
    K = Kit(77)
    for k in ARCAS:
        _arca(K, k)
    return K


REGIONES, MAZMORRAS, COMUNES = {}, {}, {'arcas': arcas}
