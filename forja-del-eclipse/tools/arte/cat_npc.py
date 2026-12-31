"""Catálogo de personajes no jugadores y máquinas invocadas."""
import inspect
import numpy as np
import npcs
from fabrica_base import guarda

USA = ('piezas', 'bestias', 'armas')


def fuente(fn, a):
    return inspect.getsource({**npcs.PNJ, **npcs.MAQUINAS}[a[0]]) + inspect.getsource(npcs._cara) + inspect.getsource(modelo)


def modelo(d, n, rapido=False):
    from visor import dibuja
    m = {**npcs.PNJ, **npcs.MAQUINAS}[n]()
    m.construye(tris=5200 if n in npcs.PNJ else 2600, tex=(256 if rapido else 512) if n in npcs.MAQUINAS else (512 if rapido else 1024))
    lo, hi = np.min([q['V'].min(0) for q in m.mallas], 0), np.max([q['V'].max(0) for q in m.mallas], 0)
    m.meta['caja'] = [round(float(x), 3) for x in (*lo, *hi)]
    return guarda(m, d, m.meta, dibuja(m, 300, 22, 10, clip='idle-a' if m.meta['rig'] == 'human' else None, f=.2, alto=420))


CATALOGO = {**{f'pnj/{n}': (__name__, 'modelo', (n,)) for n in npcs.PNJ}, **{f'bicho/{n}': (__name__, 'modelo', (n,)) for n in npcs.MAQUINAS}}
