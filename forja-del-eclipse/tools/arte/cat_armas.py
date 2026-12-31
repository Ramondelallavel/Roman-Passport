"""Catálogo de armas, secundarias y joyas."""
import inspect
import numpy as np
import armas
from fabrica_base import guarda

USA = ('piezas', 'fabrica_base')


def fuente(fn, a):
    b = inspect.getsource(armas)
    i = b.index('# ───────────────────────── armas')
    f = {**armas.ARMAS, **armas.SECUND, **armas.JOYAS}[a[0]]
    return b[:i] + inspect.getsource(armas.anillo if a[0] == 'anillo_b' else f) + inspect.getsource(objeto) + (inspect.getsource(armas.cabeza_baston) if a[0] in ('baston', 'varita') else '') \
        + (inspect.getsource(armas.cabeza_hacha) if 'hacha' in a[0] else '') + (inspect.getsource(armas.cabeza_martillo) if 'martillo' in a[0] else '') + (repr([x.tolist() for x in armas.CONTORNO]) if a[0] == 'escudo' else '')


def objeto(d, tipo, r, rapido=False):
    from visor import dibuja
    f = {**armas.ARMAS, **armas.SECUND, **armas.JOYAS}[tipo]
    m = f(r)
    if not m.fi:
        raise ValueError('modelo vacío')
    fino = tipo in armas.ARMAS
    m.construye(tris=2200 if r == 8 else (1500 if fino else 1300), tex=256 if rapido else 512)
    # vista tipo icono: en diagonal
    for q in m.mallas:
        q['T0'] = None
    largo = tipo in armas.ARMAS or tipo in ('carcaj',)
    import copy
    v = copy.copy(m)
    R = np.array([[np.cos(a := np.radians(-42 if largo else 0)), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    v.mallas = [{**q, 'V': q['V'] @ R.T, 'N': q['N'] @ R.T, 'TG': np.concatenate([q['TG'][:, :3] @ R.T, q['TG'][:, 3:]], 1)} for q in m.mallas]
    return guarda(m, d, None, dibuja(v, 200, 18, 12, alto=200))


CATALOGO = {f'arma/{t}_{r}': (__name__, 'objeto', (t, r)) for t in armas.ARMAS for r in range(9)}
CATALOGO.update({f'sec/{t}_{r}': (__name__, 'objeto', (t, r)) for t in armas.SECUND for r in range(8)})
CATALOGO.update({f'joya/{t}_{r}': (__name__, 'objeto', (t, r)) for t in armas.JOYAS for r in range(8)})
