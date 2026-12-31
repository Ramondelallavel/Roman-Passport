"""Motor de composición: armonía, melodías, acompañamientos, percusión, mezcla y máster.

Cada pieza es una Obra: se escribe la armonía por compases y encima las voces, en un lenguaje de texto
(«d4:1.5 a4:.5 r:1» = notas y negras). Los instrumentos salen de la fuente libre FluidR3 GM; los tambores grandes,
de sintesis.py. Una obra en bucle pliega su cola sobre el principio para repetirse sin costuras.
"""
import os
import subprocess
import tempfile
from itertools import combinations
import numpy as np
from sintesis import *
from sintesis import _var

AQUI = os.path.dirname(os.path.abspath(__file__))
SAL = os.path.join(AQUI, 'salida', 'mus')

# nombre: (banco, programa, papel, paneo, corte de graves, corte de agudos, reverberación, ligado, respira)
INS = {
    'violines': (0, 48, 'mel', -.30, 170, 9500, .40, 1, 1), 'violas': (0, 48, 'contra', .15, 120, 7500, .40, 1, 1), 'chelos': (0, 48, 'osti', .32, 55, 6000, .32, 0, 0),
    'lentas': (0, 49, 'colchon', -.1, 110, 7000, .5, 1, 1), 'tremolo': (0, 44, 'colchon', -.2, 150, 9000, .45, 1, 1), 'pizz': (0, 45, 'arp', .2, 90, 9000, .35, 0, 0),
    'violin': (0, 40, 'mel', -.22, 190, 9500, .45, 1, 1), 'violin_l': (8, 40, 'mel', -.22, 190, 9000, .5, 1, 1), 'viola': (0, 41, 'mel', .1, 130, 8000, .42, 1, 1),
    'chelo': (0, 42, 'mel', .22, 65, 7000, .42, 1, 1), 'contrabajo': (0, 43, 'bajo', .3, 35, 3500, .25, 1, 0), 'arpa': (0, 46, 'arp', .35, 60, 11000, .42, 0, 0),
    'timbal': (0, 47, 'perc', .1, 35, 5000, .42, 0, 0), 'coro': (0, 52, 'colchon', 0, 120, 8500, .6, 1, 1), 'oohs': (0, 53, 'colchon', 0, 120, 7000, .6, 1, 1),
    'trompeta': (0, 56, 'mel', .18, 170, 9000, .42, 0, 1), 'trombon': (0, 57, 'mel', .28, 60, 6500, .42, 0, 1), 'tuba': (0, 58, 'bajo', .22, 35, 3500, .35, 0, 0),
    'trompa': (0, 60, 'mel', -.15, 75, 6500, .55, 1, 1), 'metales': (0, 61, 'toque', .1, 80, 8000, .42, 0, 1), 'metales2': (8, 61, 'toque', .1, 80, 8000, .42, 0, 1),
    'oboe': (0, 68, 'mel', -.05, 200, 9000, .45, 1, 1), 'corno': (0, 69, 'mel', .06, 150, 8000, .48, 1, 1), 'fagot': (0, 70, 'mel', .15, 60, 6500, .4, 1, 1),
    'clarinete': (0, 71, 'mel', .1, 130, 8500, .45, 1, 1), 'flautin': (0, 72, 'mel', -.15, 450, 12000, .45, 1, 1), 'flauta': (0, 73, 'mel', -.12, 230, 10000, .48, 1, 1),
    'dulce': (0, 74, 'mel', -.08, 230, 10000, .5, 1, 1), 'zampona': (0, 75, 'mel', .05, 200, 9500, .5, 1, 1), 'shaku': (0, 77, 'mel', 0, 180, 9000, .55, 1, 1), 'ocarina': (0, 79, 'mel', 0, 230, 8000, .5, 1, 1),
    'celesta': (0, 8, 'arp', -.35, 200, 13000, .5, 0, 0), 'glock': (0, 9, 'toque', -.4, 400, 14000, .5, 0, 0), 'caja': (0, 10, 'mel', -.1, 220, 12000, .5, 0, 0),
    'vibrafono': (0, 11, 'arp', .3, 150, 10000, .5, 0, 0), 'marimba': (0, 12, 'arp', .3, 80, 9000, .35, 0, 0), 'xilofono': (0, 13, 'toque', .35, 250, 12000, .35, 0, 0),
    'campanas': (0, 14, 'toque', .15, 120, 9500, .6, 0, 0), 'campanon': (8, 14, 'toque', 0, 60, 7000, .7, 0, 0), 'dulcimer': (0, 15, 'arp', -.3, 120, 11000, .4, 0, 0),
    'organo': (0, 19, 'colchon', 0, 50, 7500, .55, 1, 0), 'organo2': (8, 19, 'colchon', 0, 50, 7500, .55, 1, 0), 'clave': (0, 6, 'arp', -.25, 90, 11000, .32, 0, 0), 'clave2': (8, 6, 'arp', -.25, 90, 11000, .32, 0, 0),
    'guitarra': (0, 24, 'arp', .22, 75, 9500, .3, 0, 0), 'mandolina': (16, 25, 'arp', -.3, 160, 10000, .3, 0, 0), 'doce': (8, 25, 'arp', -.25, 80, 10000, .3, 0, 0), 'piano': (0, 0, 'arp', .08, 40, 11000, .4, 0, 0),
    'sitar': (0, 104, 'arp', .28, 90, 9500, .35, 0, 0), 'shamisen': (0, 106, 'arp', -.3, 120, 9500, .32, 0, 0), 'koto': (0, 107, 'arp', -.3, 120, 10000, .38, 0, 0), 'kalimba': (0, 108, 'arp', .3, 130, 9500, .42, 0, 0),
    'gaita': (0, 109, 'mel', 0, 140, 7500, .42, 1, 0), 'fidula': (0, 110, 'mel', -.12, 190, 9000, .4, 1, 1), 'shanai': (0, 111, 'mel', .05, 200, 7500, .5, 1, 1),
    'calido': (0, 89, 'colchon', 0, 90, 5000, .5, 1, 0), 'halo': (0, 94, 'aire', 0, 150, 8000, .65, 1, 0), 'barrido': (0, 95, 'aire', 0, 150, 7000, .6, 1, 0), 'metalico': (0, 93, 'aire', 0, 130, 7500, .6, 1, 0),
    'cristal': (0, 98, 'arp', .3, 200, 11000, .55, 0, 0), 'coral': (0, 91, 'colchon', 0, 120, 7000, .6, 1, 0),
    'taiko': (0, 116, 'perc', 0, 38, 6500, .34, 0, 0), 'gran_bombo': (8, 116, 'perc', 0, 32, 4000, .4, 0, 0), 'tom': (0, 117, 'perc', .2, 50, 8000, .3, 0, 0), 'castanuelas': (8, 115, 'perc', .4, 300, 12000, .3, 0, 0),
    'orq': (128, 48, 'perc', 0, 40, 12000, .4, 0, 0), 'bateria': (128, 0, 'perc', .15, 60, 12000, .3, 0, 0),
}
# cuánto suena cada papel respecto a la melodía (dB)
PAPEL = {'mel': 0., 'contra': -4.5, 'colchon': -9.5, 'arp': -7.5, 'bajo': -6., 'osti': -6., 'perc': -4.5, 'toque': -5.5, 'aire': -13.}
KIT = {'bombo': 36, 'caja': 38, 'redoble': 40, 'plato': 49, 'choque': 59, 'platillo': 57, 'pandereta': 54, 'cascabel': 53, 'triangulo': 81, 'maraca': 70, 'cabasa': 69, 'clave': 75, 'bloque': 76, 'bloque2': 77, 'conga': 63, 'conga2': 64, 'bongo': 60, 'bongo2': 61, 'palmas': 39}

ESPECIES = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'maj7': (0, 4, 7, 11), 'mmaj7': (0, 3, 7, 11), 'm7b5': (0, 3, 6, 10), 'dim': (0, 3, 6), 'dim7': (0, 3, 6, 9),
            'aug': (0, 4, 8), 'sus4': (0, 5, 7), 'sus2': (0, 2, 7), '5': (0, 7), 'add9': (0, 4, 7, 14), 'madd9': (0, 3, 7, 14), '6': (0, 4, 7, 9), 'm6': (0, 3, 7, 9), '7sus4': (0, 5, 7, 10), 'm9': (0, 3, 7, 10, 14), 'maj7#11': (0, 4, 7, 11, 18), '7b9': (0, 4, 7, 10, 13), 'b5': (0, 4, 6)}


class Acorde:
    def __init__(s, t):
        b = None
        if '/' in t:
            t, b = t.split('/')
        n = 2 if len(t) > 1 and t[1] in '#b' else 1
        s.t = t
        s.raiz = alt(t[:n].lower() + '4') % 12
        s.iv = ESPECIES[t[n:]]
        s.bajo = alt(b.lower() + '4') % 12 if b else s.raiz
        s.pcs = {(s.raiz + i) % 12 for i in s.iv}

    def escala(s, base, n=40):
        """Notas del acorde de abajo arriba desde «base»."""
        p, k = [], base
        while len(p) < n and k < 128:
            if k % 12 in s.pcs:
                p.append(k)
            k += 1
        return p

    def grado(s, g, base):
        """«1» fundamental, «3» tercera, «5» quinta, «7» séptima (u octava), «8» octava…; «1+1» un semitono por encima."""
        m = 0
        for c in '+-':
            if c in g[1:]:
                g, x = g.split(c)
                m = int(x) if c == '+' else -int(x)
        r = base + (s.raiz - base) % 12
        g = int(g)
        o, g = divmod(g - 1, 7)
        i = {0: 0, 1: 2, 2: s.iv[1] if len(s.iv) > 2 else 7, 3: 5, 4: s.iv[2] if len(s.iv) > 2 else 7, 5: 9, 6: s.iv[3] if len(s.iv) > 3 else 12}[g]
        return r + i + 12 * o + m


def dur(s):
    if '/' in s:
        a, b = s.split('/')
        return float(a) / float(b)
    return float(s)


class Obra:
    def __init__(s, nombre, bpm, compas=4., bucle=True, rt=2.2, brillo=5200, semilla=None, rit=0.):
        s.nombre, s.bpm, s.compas, s.bucle, s.rt, s.brillo, s.rit = nombre, bpm, float(compas), bucle, rt, brillo, rit
        s.ac, s.partes, s.avisos = [], [], []
        s.az = np.random.default_rng(sum(ord(c) * (i + 5) for i, c in enumerate(nombre)) if semilla is None else semilla)
        s._previa = {}

    # ───────────── armonía ─────────────
    def armonia(s, t):
        """«Dm | Bb Gm | A:3 E:1»: un compás entre barras. Se puede llamar varias veces: se añade al final."""
        for c in t.split('|'):
            l = c.split()
            if not l:
                continue
            q = len(s.ac) * s.compas
            d = [x.split(':') for x in l]
            z = [dur(x[1]) if len(x) > 1 else s.compas / len(l) for x in d]
            assert abs(sum(z) - s.compas) < 1e-6, (s.nombre, c, z)
            r = []
            for x, k in zip(d, z):
                r.append((q, k, Acorde(x[0])))
                q += k
            s.ac.append(r)
        return s

    @property
    def n(s):
        return len(s.ac)

    def en(s, q):
        c = s.ac[min(int(q // s.compas + 1e-6), s.n - 1)]
        for a in reversed(c):
            if q >= a[0] - 1e-6:
                return a[2]
        return c[0][2]

    def tramos(s, de, a):
        return [x for c in s.ac[de:a] for x in c]

    # ───────────── partes ─────────────
    def _parte(s, ins, notas, f=.7, nv=0., pan=None, oct_=0, papel=None, larga=None, sala_=None, trem=0):
        if isinstance(ins, (list, tuple)):
            for i, x in enumerate(ins):
                x = x if isinstance(x, tuple) else (x, 0)
                s._parte(x[0], notas, f, nv - (1.5 if i else 0) + (x[2] if len(x) > 2 else 0), pan, oct_ + x[1], papel, larga, sala_)
            return s
        g = f if callable(f) else (lambda q, k=f: k) if not isinstance(f, (list, tuple)) else (lambda q, p=[(c * s.compas, v) for c, v in f]: float(np.interp(q, [x[0] for x in p], [x[1] for x in p])))
        s.partes.append((ins, [(q, d, h + oct_, v * g(q)) for q, d, h, v in notas], dict(nv=nv, pan=pan, papel=papel, larga=larga, sala=sala_)))
        return s

    def voz(s, ins, txt, de=0, repite=1, lint=True, **k):
        """Línea escrita nota a nota a partir del compás «de»."""
        q, notas = de * s.compas, []
        for _ in range(repite):
            for t in txt.replace('|', ' ').split():
                n, d = t.split(':')
                d = dur(d)
                if n != 'r':
                    ac = 1.12 if n.endswith('!') else .8 if n.endswith('_') else 1.
                    for h in n.rstrip('!_').split('+'):
                        m = alt(h)
                        notas.append((q, d, m, ac * (1.04 if abs(q / 2 % 1) < 1e-6 else 1)))
                        if lint and d >= 1 and '+' not in n:
                            c = s.en(q)
                            if m % 12 not in c.pcs and any((m - p) % 12 in (1, 11) for p in c.pcs) and abs(q % (s.compas / 2 if s.compas in (4, 6) else s.compas)) < 1e-6:
                                s.avisos.append(f'compás {q / s.compas:.2f}: {n} sobre {c.t}')
                q += d
        fin = q / s.compas
        if fin > s.n + 1e-6 or abs(fin - round(fin * 4) / 4) > 1e-6:
            s.avisos.append(f'la voz de {ins} acaba en el compás {fin:.2f} de {s.n}')
        s.fin_voz = fin
        return s._parte(ins, notas, **k)

    def arpegio(s, ins, patron, paso=.5, base='d3', de=0, a=None, larga_=None, **k):
        """Índices sobre las notas del acorde («0 2 4 3 .»), repetidos por compases."""
        b, notas, p = alt(base), [], patron.split()
        a = a or s.n
        n = int(round(s.compas / paso))
        for c in range(de, a):
            for i in range(n):
                x = p[i % len(p)] if len(p) <= n else p[(i + (c - de) * n) % len(p)]
                if x == '.':
                    continue
                q = c * s.compas + i * paso
                v = 1. if i == 0 else .86 if i % 2 == 0 else .74
                notas.append((q, larga_ or paso * 1.0, s.en(q).escala(b)[int(x)], v))
        return s._parte(ins, notas, **k)

    def motivo(s, ins, patron, base='d2', de=0, a=None, corto=1., **k):
        """Dibujo por grados del acorde («1:.5 1:.25 5:.25 8:1»), repetido hasta el final."""
        b, notas, p = alt(base), [], [t.split(':') for t in patron.split()]
        a = a or s.n
        q, fin, i = de * s.compas, a * s.compas, 0
        while q < fin - 1e-6:
            g, d = p[i % len(p)]
            d = dur(d)
            if g != 'r':
                ac = 1.15 if g.endswith('!') else .78 if g.endswith('_') else 1.
                c = s.en(q)
                g = g.rstrip('!_')
                m = b + (c.bajo - b) % 12 if g == 'b' else c.grado(g, b)
                notas.append((q, min(d, fin - q) * corto, m, ac))
            q += d
            i += 1
        return s._parte(ins, notas, **k)

    def colchon(s, ins, voces=4, lo='d3', hi='f5', de=0, a=None, bajo=False, corte=None, **k):
        """Acordes tendidos con las voces moviéndose lo menos posible."""
        lo_, hi_, notas, ant = alt(lo), alt(hi), [], None
        for q, d, c in s.tramos(de, a or s.n):
            L = [x for x in c.escala(lo_) if x <= hi_]
            m, mej = None, 1e9
            for co in combinations(L, min(voces, len(L))):
                p = {x % 12 for x in co}
                falta = len(set((c.raiz + i) % 12 for i in c.iv[:3]) - p)
                hueco = max([b_ - a_ for a_, b_ in zip(co, co[1:])] + [0])
                e = falta * 30 + max(0, hueco - 9) * 4 + (abs(np.mean(co) - (lo_ + hi_) / 2) * .6 if ant is None else sum(min(abs(x - y) for y in ant) for x in co) + abs(np.mean(co) - (lo_ + hi_) / 2) * .25)
                if (co[0] % 12) == c.raiz:
                    e -= 1.5
                if e < mej:
                    m, mej = co, e
            ant = m
            if bajo:
                m = (lo_ - 12 + (c.bajo - lo_) % 12,) + tuple(m)
            for h in m:
                if corte:
                    for x in corte.split():
                        u_, w = x.split('-')
                        notas.append((q + dur(u_), dur(w), h, 1.)) if dur(u_) < d - 1e-6 else None
                else:
                    notas.append((q, d, h, .92))
        return s._parte(ins, notas, **k)

    def ritmo(s, que, patron, paso=.25, de=0, a=None, f=.75, nv=0., tono=None, relleno=None, cada=4, pan=None):
        """Secuenciador: X fuerte, x normal, o suave. «que»: pieza de KIT, tambor de TAMBORES o instrumento con «tono»."""
        a = a or s.n
        notas = []
        g = f if not isinstance(f, (list, tuple)) else None
        p, rr = patron.replace(' ', ''), relleno.replace(' ', '') if relleno else None
        n = int(round(s.compas / paso))
        for c in range(de, a):
            pp = rr if rr and (c - de) % cada == cada - 1 else p
            for i in range(n):
                x = pp[i % len(pp)] if len(pp) <= n else pp[(i + (c - de) * n) % len(pp)]
                if x in '.-':
                    continue
                q = c * s.compas + i * paso
                v = {'X': 1.12, 'x': .82, 'o': .52}[x]
                k = g if g is not None else float(np.interp(c + i / n, [z[0] for z in f], [z[1] for z in f]))
                notas.append((q, paso, tono, v * k))
        if que in TAMBORES:
            s.partes.append((que, notas, dict(nv=nv, pan=pan, papel='perc', larga=None, sala=None)))
        elif que in KIT:
            s.partes.append(('orq' if que in ('bombo', 'caja', 'redoble', 'plato', 'choque', 'platillo') else 'bateria', [(q, max(d, .5), KIT[que], v) for q, d, _, v in notas], dict(nv=nv, pan=pan, papel='perc', larga=None, sala=None)))
        else:
            s.partes.append((que, [(q, max(d, .5), alt(tono), v) for q, d, _, v in notas], dict(nv=nv, pan=pan, papel='perc', larga=None, sala=None)))
        return s

    # ───────────── sonido ─────────────
    def _seg(s, q):
        """Negras → segundos, con el posible ritardando final."""
        q = np.asarray(q, float)
        t = q * 60 / s.bpm
        if s.rit:
            q0 = (s.n - 2) * s.compas
            z = np.maximum(0, q - q0)
            t = t + z ** 2 / (4 * s.compas) * s.rit * 60 / s.bpm
        return t

    def _toca(s, i, tmp, total):
        ins, notas, o = s.partes[i]
        az = np.random.default_rng(1000 + i)
        if ins in TAMBORES:
            y = np.zeros((2, n_(total)))
            T = TAMBORES[ins]
            for q, d, _, v in notas:
                x = T[az.integers(len(T))]
                k = int((float(s._seg(q)) + (abs(az.normal(0, .004)) if q else 0)) * SR)
                x = x[:, :max(0, y.shape[1] - k)]
                y[:, k:k + x.shape[1]] += x * v ** 1.5 * az.uniform(.92, 1.05)
            return y
        b, p, _, _, _, _, _, liga, resp = INS[ins]
        canal = 9 if b == 128 else 0
        ev = [(0, bytes([0xb0 | canal, 0, 0 if b == 128 else b])), (0, bytes([0xc0 | canal, p])), (0, bytes([0xb0 | canal, 7, 110])), (0, bytes([0xb0 | canal, 11, 118]))]
        ult = {}
        for q, d, h, v in sorted(notas):
            t0 = float(s._seg(q)) + (abs(az.normal(0, .007)) if q else 0)
            t1 = float(s._seg(q + d * (o['larga'] or (1.03 if liga else .96))))
            if h in ult and ult[h] > t0 - .012:            # la misma nota otra vez: suelta antes
                ev = [e for e in ev if not (e[1][0] & 0xf0 == 0x80 and e[1][1] == h and e[0] == ult[h])]
                ev.append((max(0, t0 - .014), bytes([0x80 | canal, h, 0])))
            vel = int(np.clip(127 * v * az.uniform(.94, 1.05), 6, 127))
            ev.append((t0, bytes([0x90 | canal, h, vel])))
            ev.append((t1, bytes([0x80 | canal, h, 40])))
            ult[h] = t1
            if resp and d >= 1.4:
                for k in np.linspace(0, 1, 9):
                    e = .74 + .26 * np.sin(np.pi * min(1, k * .95 + .12)) ** .8
                    ev.append((t0 + (t1 - t0) * k * .98, bytes([0xb0, 11, int(118 * e)])))
                    ev.append((t0 + (t1 - t0) * k * .98, bytes([0xb0, 1, int(np.clip((k - .3) * 60, 0, 34))])))
        m, w = f'{tmp}/{i}.mid', f'{tmp}/{i}.wav'
        midi([[(t * 2, e) for t, e in ev]], m, bpm=120)       # 120 ppm: una negra, medio segundo
        x = toca_midi(m, w, .5)
        os.remove(w)
        y = np.zeros((2, n_(total)))
        k = min(y.shape[1], x.shape[1])
        y[:, :k] = x[:, :k]
        return y

    def suena(s, informe=False):
        L = float(s._seg(s.n * s.compas))
        cola = s.rt * 1.3 + 1.2
        total = L + cola
        seco, bus = np.zeros((2, n_(total))), np.zeros((2, n_(total)))
        res = []
        with tempfile.TemporaryDirectory() as tmp:
            for i, (ins, _, o) in enumerate(s.partes):
                x = s._toca(i, tmp, total)
                if ins in TAMBORES:
                    papel, pan, hp, lp, env = 'perc', 0., 30, 11000, SALA_T.get(ins, .3)
                else:
                    _, _, papel, pan, hp, lp, env, _, _ = INS[ins]
                papel, pan, env = o['papel'] or papel, pan if o['pan'] is None else o['pan'], env if o['sala'] is None else o['sala']
                x = pasa2(x, hp, lp)
                f0 = fuerza(x.mean(0))
                if f0 < -80:
                    s.avisos.append(f'{ins} no suena')
                    continue
                x *= db(PAPEL[papel] + o['nv'] - f0)
                m, d = (x[0] + x[1]) / 2, (x[0] - x[1]) / 2 * .55
                a = (pan + 1) * np.pi / 4
                x = np.stack([(m + d) * np.cos(a), (m - d) * np.sin(a)]) * 1.35
                seco += x
                bus += x * env
                res.append((ins, papel, PAPEL[papel] + o['nv']))
        h = sala(s.rt, s.brillo, .022, True, 11)
        k = np.stack([fftconvolve(bus[0] * .8 + bus[1] * .2, h[0]), fftconvolve(bus[1] * .8 + bus[0] * .2, h[1])])[:, :seco.shape[1]]
        y = seco + k * 1.15
        y = pasa2(y, 34, None)
        N = n_(L)
        if s.bucle:
            c = y.shape[1] - N
            y[:, :c] += y[:, N:]
            y = y[:, :N]
        else:
            m = n_(cola * .6)
            y[:, -m:] *= np.linspace(1, 0, m) ** 1.5
        y = maestro(y, s.bucle)
        if informe:
            print(f'{s.nombre:22s} {y.shape[1] / SR:5.1f} s · {len(s.partes)} partes · {fuerza(y.mean(0)):.1f} dB · teléfono {en_telefono(y.mean(0)):.1f} · pico {np.abs(y).max():.2f}' + ''.join(f'\n    ! {a}' for a in s.avisos))
        return y


def maestro(y, bucle, objetivo=-15.5):
    """Compresor lento, un poco de color y limitador."""
    y = y * db(objetivo - fuerza(y.mean(0)))
    p = (y ** 2).mean(0)
    w = n_(.18)
    v = np.hanning(w * 2 + 1)
    v /= v.sum()
    e = fftconvolve(np.concatenate([p[-w:], p, p[:w]]) if bucle else np.pad(p, w), v, 'same')[w:-w]
    e = 10 * np.log10(np.maximum(e, 1e-9))
    g = np.minimum(0, -(e - (objetivo - 2)) * .42)
    y = y * db(g)
    y = np.tanh(y * 1.12) / 1.12
    y *= db(objetivo - fuerza(y.mean(0)))
    a = np.abs(y).max(0)
    w = n_(.004)
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    m = maximum_filter1d(a, w * 2 + 1, mode='wrap' if bucle else 'nearest')
    g = uniform_filter1d(np.minimum(1, .93 / np.maximum(m, 1e-9)), w, mode='wrap' if bucle else 'nearest')
    return np.clip(y * g, -.97, .97)


# ───────────── tambores propios ─────────────
def _est(x, ancho=.004):
    """De mono a estéreo con un retraso mínimo y algo de sala."""
    k = n_(ancho)
    return np.stack([np.pad(x, (0, k)), np.pad(x, (k, 0))])


def _hazlos(n, f, sem):
    siembra(sem)
    r = []
    for i in range(n):
        x = f(i)
        r.append(_est(x / np.abs(x).max() * .8))
    return r


def _bum(i):
    return satura(capas((golpe(1.7, 92 - 4 * i, 33, .36), 1, 0), (chasquido(.09, 90, 900, .022), .8, 0), (chasquido(.02, 700, 3500, .004), .25, 0), (modal(.9, 58 * np.array([1, 1.59, 2.14, 2.65]), [.3, .2, .14, .1], [1, .6, .4, .25]), .5, 0)), 1.8)


def _tambor(i):
    return satura(capas((golpe(.55, 178 - 6 * i, 88, .10), 1, 0), (chasquido(.06, 250, 2200, .012), .7, 0), (modal(.5, 104 * np.array([1, 1.59, 2.14, 2.3, 2.65]), [.14, .1, .07, .06, .04], [1, .7, .5, .4, .3]), .5, 0)), 1.5)


def _mano(i):
    return capas((modal(.3, (190 + 12 * i) * np.array([1, 1.6, 2.2, 2.9]), [.05, .04, .025, .02], [1, .8, .6, .4]), 1, 0), (chasquido(.03, 900, 5000, .005), .8, 0))


def _yunque(i):
    f = [1180, 1240, 1120][i % 3]
    return capas((modal(1.1, f * np.array([1, 1.36, 2.11, 2.9, 3.7, 5.1]), [.34, .25, .16, .1, .07, .03], [1, .8, .6, .45, .3, .15], desafina=.006), .6, 0), (chasquido(.02, 2500, 12000, .0025), .8, 0), (golpe(.16, 230, 100, .03), .9, 0))


def _corazon(i):
    return capas((golpe(.45, 74, 42, .09), 1, 0), (chasquido(.05, 70, 500, .012), .6, 0), (golpe(.2, 150, 90, .03), .3, 0))


def _onda(i):
    """Plato que crece hacia el golpe."""
    d = 2.2
    e = (t_(d) / d) ** 2.6
    return capas((pasa(ruido(d, .2), 2200, 12000) * e, 1, 0), (movil(ruido(d, .3), curva(d, (0, 900), (d, 5200), exp=True), 1.2) * e, .8, 0), (pasa(ruido(1.2, .2), 3000, 12000) * cae(1.2, .3), .7, d))


def _cadena(i):
    l = [(modal(.25, AZ.uniform(1400, 3600) * PLACA[:6], [.05, .04, .03, .02, .015, .01], desafina=.05), AZ.uniform(.2, .6), AZ.uniform(0, .22)) for _ in range(9)]
    return capas(*l)


def _arena(i):
    d = .14
    return pasa(ruido(d), 3800, 12000) * campana_(d, .3 + .1 * i, 1.4, 1.6)


TAMBORES = {'bum': _hazlos(3, _bum, 1), 'tambor': _hazlos(4, _tambor, 2), 'mano': _hazlos(4, _mano, 3), 'yunque': _hazlos(3, _yunque, 4), 'corazon': _hazlos(2, _corazon, 5), 'onda': _hazlos(1, _onda, 6), 'cadena': _hazlos(3, _cadena, 7), 'arena': _hazlos(3, _arena, 8)}
SALA_T = {'bum': .35, 'tambor': .35, 'mano': .25, 'yunque': .55, 'corazon': .3, 'onda': .4, 'cadena': .5, 'arena': .2}


def guarda(o, calidad=1):
    y = o.suena(True)
    os.makedirs(SAL, exist_ok=True)
    w = f'{SAL}/{o.nombre}.wav'
    escribe(y, w)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w, '-c:a', 'libvorbis', '-q:a', str(calidad), f'{SAL}/{o.nombre}.ogg'], check=True)
    os.remove(w)
    with open(f'{SAL}/{o.nombre}.bucle', 'w') as f:
        f.write('1' if o.bucle else '0')
    return os.path.getsize(f'{SAL}/{o.nombre}.ogg')
