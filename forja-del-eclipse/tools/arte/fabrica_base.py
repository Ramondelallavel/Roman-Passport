"""Utilidades comunes de la fábrica: guardado, vistas previas y recarga de modelos construidos."""
import inspect, json, types
import numpy as np


def guarda(m, d, meta=None, vista=None, escala=1.0):
    """Guarda GLB y texturas, los datos auxiliares y una vista previa."""
    import os
    carpeta, n = os.path.split(d)
    m.nombre = n
    tr = m.guarda(carpeta, escala)
    if meta:
        json.dump(meta, open(d + '.json', 'w'), ensure_ascii=False)
    if vista is not None:
        from PIL import Image
        Image.fromarray(vista).save(d + '.jpg', quality=90)
    return f'{tr} tri · uso {m.uso:.2f}'


CAMPOS = ('V', 'N', 'TG', 'UV', 'T', 'J', 'W', 'C')


def archiva(m, ruta):
    """Copia compacta para reutilizar el modelo en vistas previas y combinaciones."""
    d = {'color': m.color, 'pack': m.pack, 'nombres': [q['nombre'] for q in m.mallas]}
    if m.rig:
        d.update(huesos=m.rig.h, padres=m.rig.p, G=m.rig.G)
    for i, q in enumerate(m.mallas):
        for k in CAMPOS:
            d[f'{i}{k}'] = q[k]
    np.savez_compressed(ruta, **d)


def recupera(ruta):
    d = np.load(ruta, allow_pickle=False)
    from cuerpo import Rig
    r = None
    if 'G' in d:
        r = Rig.__new__(Rig)
        r.h, r.p, r.G, r.arts = [str(x) for x in d['huesos']], d['padres'], d['G'], {}
        r.i = {n: k for k, n in enumerate(r.h)}
    return types.SimpleNamespace(rig=r, color=d['color'], pack=d['pack'], uso=0, mallas=[dict(nombre=str(n), **{k: d[f'{i}{k}'] for k in CAMPOS}) for i, n in enumerate(d['nombres'])])
