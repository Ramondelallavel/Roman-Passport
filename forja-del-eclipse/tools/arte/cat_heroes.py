"""Catálogo de héroes: pieles, peinados, barbas y equipos de las diez clases."""
import inspect, os
import numpy as np
import clases, personas
from clases import CLASES, CUERPOS, PAR, cuerpo
from cuerpo import adapta
from esculpe import tangentes
from fabrica_base import guarda, archiva, recupera
from fabrica import SAL
from piezas import Anat

USA = ('piezas', 'personas', 'fabrica_base')


def _texto(*n):
    return ''.join(open(f'{os.path.dirname(os.path.abspath(__file__))}/{x}.py').read() for x in n)


def fuente(fn, args):
    g = ''
    if fn == 'equipo':
        g = inspect.getsource(CLASES[args[0]]) + repr([CUERPOS[x] for x in PAR[args[0]]])
    elif fn == 'piel_de':
        g = repr(CUERPOS[args[0]]) + repr(personas.ROSTROS) + _texto('cabezas')
    elif fn in ('pelo_de', 'hebras'):
        g = _texto('cabezas', 'peinados')
    return inspect.getsource(globals()[fn]) + g


def piel_de(d, nombre, f, rapido=False):
    import cabezas
    from visor import dibuja
    m, a = cabezas.piel_cuerpo(nombre, f)
    visto, m.color = m.color, cabezas.tenida(m)
    v = np.concatenate([dibuja(m, 200, 20, 8, alto=300), dibuja(m, 200, 24, 4, alto=300, zoom=5, centro=a.cc)], 1)
    m.color = visto
    archiva(m, d + '.npz')
    return guarda(m, d, {'marcha': a.c.marcha, 'cabeza': [*a.cc.round(4).tolist(), *a.cr.round(4).tolist()], 'alto': round(float(a.V[:, 1].max()), 3)}, v)


def hebras(d, rapido=False):
    """Atlas de mechones que comparten todos los peinados y barbas."""
    import peinados
    from PIL import Image
    c, k = peinados.textura()
    Image.fromarray(c).save(d + '_c.png')
    Image.fromarray(k).save(d + '_n.png')
    return 'mechones'


def pelo_de(d, sexo, h, rapido=False):
    import peinados
    from visor import dibuja
    m, a = peinados.genera(sexo, h)
    m.mallas[0]['VC'] = np.repeat(m.mallas[0]['C'][:, :1], 3, 1)
    m.color, m.pack = np.full((8, 8, 3), 128, np.uint8), np.full((8, 8, 4), 128, np.uint8)
    r = guarda(m, d, {'cabeza': [*a.cc.round(4).tolist(), *a.cr.round(4).tolist()], 'tex': 'pelo/hebras'}, dibuja(m, 200, 30, 8, alto=200))
    for x in ('_c.png', '_n.png'):
        os.remove(d + x)
    return r


def tapadas(m, a):
    """Regiones de piel que cada pieza cubre por completo; «pelo» y «barba» si el yelmo los esconde."""
    import nucleo as nu
    E, V = m.campo(), a.V
    r = personas.region(a, V)
    yo = a.c.ojos['l'][0][1]
    zonas = {n: V[r == i] for i, n in enumerate(personas.REGIONES)}
    ca = zonas['cabeza']
    zonas['pelo'] = ca[ca[:, 1] > yo + .045 * a.e]
    zonas['barba'] = ca[(ca[:, 1] < yo - .07 * a.e) & (ca[:, 2] > a.cc[2])]
    o, gr = {}, {}
    for p in m.partes:
        gr.setdefault(p.malla, []).append(p.n)
    for g, ps in gr.items():
        Eg = m._sub(E, ps)
        l = []
        for n, P in zonas.items():
            if len(P) and ((nu.duenos(P.astype(np.float64), Eg)[1] < .0015).mean() > (.97 if n not in ('pelo', 'barba') else .8)):
                l.append(n)
        o[g] = l
    return o


def bajo_yelmo(m, a):
    """Parte del cuero cabelludo que queda bajo el yelmo: rayos desde la cabeza hacia fuera contra la malla.
    Un casco hueco no «toca» la piel, pero el pelo lo atravesaría igual."""
    y = [q for q in m.mallas if q['nombre'] == 'yelmo']
    if not y:
        return 0.
    V, T = y[0]['V'], y[0]['T']
    ca = a.V[personas.region(a, a.V) == personas.REGIONES.index('cabeza')]
    P = ca[ca[:, 1] > a.c.ojos['l'][0][1] + .045 * a.e][::3]
    D = P - np.array([a.cc[0], a.cc[1], a.cc[2]])
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    A, e1, e2 = V[T[:, 0]], V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]
    n = 0
    for p, r in zip(P - D * .01, D):
        h = np.cross(r, e2)
        k = (e1 * h).sum(1)
        ok = np.abs(k) > 1e-12
        f = np.where(ok, 1 / np.where(ok, k, 1), 0)
        s_ = p - A
        u = f * (s_ * h).sum(1)
        q = np.cross(s_, e1)
        v = f * (q @ r)
        l = f * (e2 * q).sum(1)
        n += bool((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (l > 0) & (l < .12)).any())
    return n / len(P)


def equipo(d, cls, t, rapido=False):
    from esculpe import Modelo
    from visor import dibuja
    c = cuerpo(PAR[cls][0])
    a = Anat(c)
    m = Modelo(f'{cls}_{t}', cuerpo=c, semilla=t)
    CLASES[cls](m, a, t)
    m.construye(tris=7600 + 500 * t, tex=512 if rapido else 1024, densidad={'yelmo': 1.5, 'hombreras': 1.15})
    ta = tapadas(m, a)
    if 'pelo' not in ta.get('yelmo', ()) and bajo_yelmo(m, a) > .5:
        ta['yelmo'].append('pelo')
    meta = {'cubre': ta, 'cuerpo': PAR[cls][0], 'otro': PAR[cls][1]}
    # segunda complexión: misma malla adaptada al otro cuerpo
    B = cuerpo(PAR[cls][1])
    G = [q['V'].copy() for q in m.mallas]
    rg = m.rig
    vis = None
    for lado, (nom, cu) in enumerate((('', c), ('_b', B))):
        if lado:
            for q, V in zip(m.mallas, G):
                q['V'] = adapta(V, c, B)
                f = np.cross(q['V'][q['T'][:, 1]] - q['V'][q['T'][:, 0]], q['V'][q['T'][:, 2]] - q['V'][q['T'][:, 0]])
                q['TG'] = tangentes(q['V'], q['N'], q['UV'], q['T'])
            m.rig = B.rig
        p = f'{SAL}/piel/{PAR[cls][lado]}_{t % 3}.npz'
        capas = [m]
        if os.path.exists(p):
            s = recupera(p)
            fuera = {x for l in ta.values() for x in l}
            s.mallas = [q for q in s.mallas if q['nombre'] not in fuera]
            s.tinte = (.95, .86, .78)
            capas.append(s)
        v = dibuja(capas, 230, 26 if not lado else 206, 10, clip='fighting-idle', f=.3, alto=330)
        vis = v if vis is None else np.concatenate([vis, v], 1)
        if lado:
            import json
            m2 = d + '_b'
            guarda(m, m2)
            for x in ('_c.png', '_n.png'):
                os.remove(m2 + x)
        else:
            r = guarda(m, d, meta)
            archiva(m, d + '.npz')
    from PIL import Image
    Image.fromarray(vis).save(d + '.jpg', quality=90)
    return r


CATALOGO = {f'piel/{n}_{f}': (__name__, 'piel_de', (n, f)) for n in CUERPOS for f in range(3)}
CATALOGO['pelo/hebras'] = (__name__, 'hebras', ())
CATALOGO.update({f'pelo/{"mh"[s]}{h}': (__name__, 'pelo_de', (s, h)) for s in (0, 1) for h in range(1, 9)})     # el 0, al ras, va pintado en la piel
CATALOGO.update({f'pelo/b{h}': (__name__, 'pelo_de', (1, 20 + h)) for h in range(3)})
CATALOGO.update({f'heroe/{c}_{t}': (__name__, 'equipo', (c, t)) for c in CLASES for t in range(1, 6)})
