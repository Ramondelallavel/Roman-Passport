"""Catálogo de jefes: modelos grandes con más triángulos y textura de 1024."""
import importlib, inspect, os
import numpy as np
from fabrica_base import guarda

USA = ('piezas', 'fabrica_base', 'bestias')
AQUI = os.path.dirname(os.path.abspath(__file__))
MODULOS = [m for m in ('jefes3d', 'jefes3d_b') if os.path.exists(f'{AQUI}/{m}.py')]
TRIS = {}


def _busca(n):
    for m in MODULOS:
        M = importlib.import_module(m)
        for d in ('HUMANOS', 'CRIATURAS'):
            if n in getattr(M, d, {}):
                return M, getattr(M, d)[n]
    raise KeyError(n)


def fuente(fn, a):
    M, f = _busca(a[0])
    s = inspect.getsource(f) + inspect.getsource(modelo)
    vistos, cola = set(), [s]
    import monstruos
    while cola:  # funciones auxiliares propias que usa, a cualquier profundidad
        t = cola.pop()
        for X in (M, monstruos, importlib.import_module('jefes3d')):
            for k, v in vars(X).items():
                if inspect.isfunction(v) and v.__module__ in ('jefes3d', 'jefes3d_b', 'monstruos') and k not in vistos and v is not f and k + '(' in t:
                    vistos.add(k)
                    q = inspect.getsource(v)
                    s += q
                    cola.append(q)
    return s


def vista(m, tam=420, alto=420, giro=28, cab=12, f=.3):
    from visor import dibuja
    cl = {'human': 'fighting-idle', 'fox': 'howl', 'spider': 'threat-display', 'snake': 'idle', 'bird': 'idle', 'dragon': 'idle', 'kaiju': 'idle', 'horse': 'walk', 'shark': 'idle'}.get(m.meta['rig'])
    if m.meta.get('vuela') and m.meta['rig'] == 'human':
        cl = 'levitate-idle'
    return dibuja(m, tam, giro, cab, clip=cl, f=f, alto=alto)


def modelo(d, n, rapido=False):
    m = _busca(n)[1]()
    m.construye(tris=TRIS.get(n, 9000), tex=512 if rapido else 1024)
    lo, hi = np.min([q['V'].min(0) for q in m.mallas], 0), np.max([q['V'].max(0) for q in m.mallas], 0)
    m.meta['caja'] = [round(float(x), 3) for x in (*lo, *hi)]
    return guarda(m, d, m.meta, vista(m))


CATALOGO = {f'jefe/{n}': (__name__, 'modelo', (n,)) for m in MODULOS for d in ('HUMANOS', 'CRIATURAS') for n in getattr(importlib.import_module(m), d, {})}
