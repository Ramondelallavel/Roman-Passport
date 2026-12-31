"""Catálogo de escenarios: un GLB con todas las piezas de cada conjunto."""
import importlib, inspect, os
import numpy as np
from fabrica_base import guarda

USA = ('piezas', 'bestias', 'follaje')
AQUI = os.path.dirname(os.path.abspath(__file__))
MODULOS = [m for m in ('mundo', 'mundo_b', 'arcas') if os.path.exists(f'{AQUI}/{m}.py')]
TEX = {'comun': 2048, 'arcas': 2048}


def _busca(n):
    for x in MODULOS:
        M = importlib.import_module(x)
        for d in ('REGIONES', 'MAZMORRAS', 'COMUNES'):
            if n in getattr(M, d, {}):
                return getattr(M, d)[n]
    raise KeyError(n)


def fuente(fn, a):
    M = importlib.import_module('mundo')
    s = inspect.getsource(_busca(a[0])) + inspect.getsource(modelo)
    return s + ''.join(inspect.getsource(f) for k, f in sorted(vars(M).items()) if inspect.isfunction(f) and f.__module__ == 'mundo' and k not in M.REGIONES)


def modelo(d, n, rapido=False):
    from esculpe import conjunto
    from visor import dibuja, hoja
    K = _busca(n)()
    tex = TEX.get(n, 1024)
    s = conjunto(n, [x[:4] for x in K.p], tex // 2 if rapido else tex)
    meta, ims = {}, []
    for (nom, _, _, _, k), q in zip(K.p, s.mallas):
        lo, hi = q['V'].min(0), q['V'].max(0)
        meta[nom] = {**{a: b for a, b in k.items() if b is not None}, 'caja': [round(float(x), 3) for x in (*lo, *hi)], 'tris': len(q['T'])}
        ims.append(dibuja(s, 200, 30, 24, mallas=(nom,)))
    from PIL import Image
    c = 7
    f = (len(ims) + c - 1) // c
    o = np.zeros((f * 200, c * 200, 3), np.uint8)
    for i, x in enumerate(ims):
        o[i // c * 200:i // c * 200 + 200, i % c * 200:i % c * 200 + 200] = x
    return guarda(s, d, meta, o)


CATALOGO = {f'mundo/{n}': (__name__, 'modelo', (n,)) for x in MODULOS for d in ('REGIONES', 'MAZMORRAS', 'COMUNES') for n in getattr(importlib.import_module(x), d, {})}
