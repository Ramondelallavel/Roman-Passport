"""Extrae esqueletos y animaciones (CC0, proyecto Mesh2Motion) a un formato propio compacto.

Uso: extrae_rigs.py <carpeta static/assets de mesh2motion> <carpeta de salida>
Cada archivo .npz contiene los huesos, su pose de reposo y las animaciones muestreadas a 30 fotogramas por segundo.
"""
import os, sys
import numpy as np
from gltf import Lector, mat_trs

FPS = 30


def slerp(a, b, t):
    d = (a * b).sum(-1, keepdims=True)
    b = np.where(d < 0, -b, b)
    d = np.clip(np.abs(d), 0, 1)
    o = np.arccos(d)
    s = np.sin(o)
    k = np.where(s < 1e-5, 1 - t, np.sin((1 - t) * o) / np.maximum(s, 1e-9))
    m = np.where(s < 1e-5, t, np.sin(t * o) / np.maximum(s, 1e-9))
    r = k * a + m * b
    return r / np.linalg.norm(r, axis=-1, keepdims=True)


def muestrea(t, v, modo, ts, giro):
    if modo == 'CUBICSPLINE':
        v = v.reshape(len(t), 3, -1)[:, 1]
    i = np.clip(np.searchsorted(t, ts, 'right') - 1, 0, max(0, len(t) - 2))
    if len(t) == 1:
        return np.repeat(v[:1], len(ts), 0)
    f = np.clip((ts - t[i]) / np.maximum(t[i + 1] - t[i], 1e-9), 0, 1)[:, None]
    if modo == 'STEP':
        return v[i]
    return slerp(v[i], v[i + 1], f) if giro else v[i] * (1 - f) + v[i + 1] * f


def rig(carpeta, salida):
    g = Lector(f'{carpeta}/skeleton.glb') if 'skins' in Lector(f'{carpeta}/skeleton.glb').j else Lector(f'{carpeta}/model.glb')
    n = g.j['nodes']
    js = g.j['skins'][0]['joints']
    padre = {h: i for i, x in enumerate(n) for h in x.get('children', [])}
    nom = [n[i]['name'] for i in js]
    orden = []  # padres antes que hijos

    def baja(i):
        if i in js:
            orden.append(i)
        for h in n[i].get('children', []):
            baja(h)
    for i in range(len(n)):
        if i not in padre:
            baja(i)
    idx = {k: i for i, k in enumerate(orden)}
    par = np.array([idx.get(padre.get(k), -1) for k in orden])
    T = np.array([n[k].get('translation', [0, 0, 0]) for k in orden], np.float64)
    R = np.array([n[k].get('rotation', [0, 0, 0, 1]) for k in orden], np.float64)
    # si el esqueleto cuelga de un nodo con transformación propia, se incorpora a la raíz
    raices = [k for k in orden if idx.get(padre.get(k), -1) < 0]
    M = {}
    for k in raices:
        m, p = np.eye(4), padre.get(k)
        while p is not None:
            m = mat_trs(n[p].get('translation', [0, 0, 0]), n[p].get('rotation', [0, 0, 0, 1]), n[p].get('scale', [1, 1, 1])) @ m
            p = padre.get(p)
        M[idx[k]] = m
    nombres = [n[k]['name'] for k in orden]
    G = np.zeros((len(orden), 4, 4))
    L = mat_trs(T, R, np.ones_like(T))
    for i, p in enumerate(par):
        G[i] = (G[p] if p >= 0 else M[i]) @ L[i]
    d = {'huesos': np.array(nombres), 'padre': par, 'T': T, 'R': R, 'G': G, 'raiz': np.array([M.get(i, np.eye(4)) for i in range(len(orden)) if i in M])}
    clips = []
    for f in sorted(os.listdir(f'{carpeta}/animations')):
        if not f.endswith('.glb') or f == 'rest-pose.glb':
            continue
        a = Lector(f'{carpeta}/animations/{f}')
        por = {x.get('name'): i for i, x in enumerate(a.j['nodes'])}
        an = a.j['animations'][0]
        dur = max(a.acceso(s['input']).max() for s in an['samplers'])
        nf = max(2, int(round(dur * FPS)) + 1)
        ts = np.linspace(0, dur, nf)
        at, ar = np.repeat(T[None], nf, 0), np.repeat(R[None], nf, 0)
        inv = {v: k for k, v in por.items()}
        for c in an['channels']:
            b = inv.get(c['target']['node'])
            if b not in nombres or c['target']['path'] == 'scale':
                continue
            s = an['samplers'][c['sampler']]
            v = muestrea(a.acceso(s['input']).astype(np.float64), a.acceso(s['output']).astype(np.float64), s.get('interpolation', 'LINEAR'), ts, c['target']['path'] == 'rotation')
            k = nombres.index(b)
            if c['target']['path'] == 'rotation':
                ar[:, k] = v
            else:
                at[:, k] = v
        c = f[:-4]
        clips.append(c)
        d['t:' + c], d['r:' + c] = at.astype(np.float32), ar.astype(np.float32)
    d['clips'] = np.array(clips)
    np.savez_compressed(salida, **d)
    alto = G[:, 1, 3].max() - G[:, 1, 3].min()
    print(f'{os.path.basename(carpeta)}: {len(orden)} huesos, {len(clips)} animaciones, alto {alto:.2f}, {os.path.getsize(salida) >> 10} KB')


if __name__ == '__main__':
    os.makedirs(sys.argv[2], exist_ok=True)
    for x in sorted(os.listdir(sys.argv[1])):
        if os.path.isdir(f'{sys.argv[1]}/{x}/animations'):
            rig(f'{sys.argv[1]}/{x}', f'{sys.argv[2]}/{x}.npz')
