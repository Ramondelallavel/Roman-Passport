"""Catálogo de enemigos comunes."""
import inspect
import numpy as np
import monstruos
from fabrica_base import guarda

USA = ('piezas', 'fabrica_base', 'bestias')
TRIS = {'barril': 900, 'huevo': 1300, 'cristal': 1400, 'fatuo': 1100, 'caravana': 3000, 'totem': 2400, 'pira': 2400}


def fuente(fn, a):
    f, k = monstruos.MONSTRUOS[a[0]]
    s = inspect.getsource(f) + repr(k) + inspect.getsource(modelo)
    for x in ('_ave', '_dragon', '_serpiente', 'rig_sapo', 'rig_ojo'):
        if x + '(' in s:
            s += inspect.getsource(getattr(monstruos, x))
    return s


def vista(m, tam=240, alto=240):
    from visor import dibuja
    cl = {'human': 'fighting-idle', 'fox': 'run', 'spider': 'walk', 'snake': 'idle', 'bird': 'glide', 'dragon': 'idle', 'kaiju': 'idle', 'horse': 'walk', 'shark': 'idle'}.get(m.meta['rig'])
    if m.meta.get('perfil') in ('pesado', 'zombi', 'espectro', 'elemental', 'necrofago') and cl == 'fighting-idle':
        cl = 'idle-a' if False else 'fighting-idle'
    return dibuja(m, tam, 28, 14, clip=cl, f=.3, alto=alto)


def modelo(d, n, rapido=False):
    f, k = monstruos.MONSTRUOS[n]
    m = f(*k)
    m.construye(tris=TRIS.get(n, 3600), tex=256 if rapido else 512)
    lo, hi = np.min([q['V'].min(0) for q in m.mallas], 0), np.max([q['V'].max(0) for q in m.mallas], 0)
    m.meta['caja'] = [round(float(x), 3) for x in (*lo, *hi)]
    return guarda(m, d, m.meta, vista(m))


CATALOGO = {f'bicho/{n}': (__name__, 'modelo', (n,)) for n in monstruos.MONSTRUOS}
