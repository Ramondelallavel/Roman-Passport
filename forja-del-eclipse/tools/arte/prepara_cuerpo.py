"""Reúne en fuentes/cuerpo lo que el juego usa de MakeHuman (recursos CC0): malla base, pesos, articulaciones y rasgos.

Solo hace falta repetirlo para usar rasgos nuevos. Necesita los repositorios de MakeHuman y MPFB2:
    python3 prepara_cuerpo.py <makehuman/makehuman/data> <mpfb2/src/mpfb/data/rigs/standard>
"""
import glob, itertools, json, os, re, shutil, sys
import numpy as np

AQ = os.path.dirname(os.path.abspath(__file__))
SAL = AQ + '/fuentes/cuerpo'


def malla(mh, rig):
    v, g, caras, arts = [], '', {}, {}
    for l in open(f'{mh}/3dobjs/base.obj'):
        t = l.split()
        if not t:
            continue
        if t[0] == 'v':
            v.append([float(x) for x in t[1:4]])
        elif t[0] == 'g':
            g = t[1]
        elif t[0] == 'f':
            c = [int(x.split('/')[0]) - 1 for x in t[1:]]
            if g.startswith('joint'):
                arts.setdefault(g, set()).update(c)
            else:
                k = 'pestanas' if 'eyelash' in g else g
                for i in range(1, len(c) - 1):
                    caras.setdefault(k, []).append([c[0], c[i], c[i + 1]])
    w = json.load(open(f'{rig}/weights.game_engine.json'))['weights']
    hs = sorted(w)
    W = np.zeros((len(v), len(hs)), np.float32)
    for k, h in enumerate(hs):
        for i, x in w[h]:
            W[i, k] = x
    d = {'v': np.array(v), 'W': W, 'hs': np.array(hs), 'arts': np.array(sorted(arts))}
    for k in arts:
        d['a:' + k] = np.array(sorted(arts[k]))
    for k in caras:
        d['c:' + k] = np.array(caras[k])
    np.savez_compressed(f'{SAL}/base.npz', **d)


def rasgos(mh):
    """Los que se nombran en las herramientas y todas las combinaciones de sexo, edad, músculo, peso, altura y proporción."""
    n = set()
    for f in glob.glob(AQ + '/*.py'):
        for r in re.findall(r"'([a-z]+/[a-z0-9-]+)'", open(f).read()):
            if os.path.exists(f'{mh}/targets/{r}.target'):
                n.add(r)
    for s, e in itertools.product(('male', 'female'), ('young', 'old')):
        n |= {f'macrodetails/{r}-{s}-{e}' for r in ('african', 'asian', 'caucasian')}
        for m, p in itertools.product(('minmuscle', 'averagemuscle', 'maxmuscle'), ('minweight', 'averageweight', 'maxweight')):
            n.add(f'macrodetails/universal-{s}-{e}-{m}-{p}')
            n |= {f'macrodetails/height/{s}-{e}-{m}-{p}-{t}' for t in ('minheight', 'maxheight')}
            n |= {f'macrodetails/proportions/{s}-{e}-{m}-{p}-{t}' for t in ('uncommonproportions', 'idealproportions')}
    d = {}
    for r in sorted(n):
        f = f'{mh}/targets/{r}.target'
        if not os.path.exists(f):
            print('no existe', r)
            continue
        i, x = [], []
        for l in open(f):
            t = l.split()
            if len(t) == 4 and t[0][0] != '#':
                i.append(int(t[0]))
                x.append([float(a) for a in t[1:]])
        i, x = np.array(i, int), np.array(x, float).reshape(-1, 3)
        q = np.round(x * 1000).astype(np.int16)  # vienen con tres decimales: en milésimas enteras no se pierde nada
        assert np.abs(q / 1000 - x).max(initial=0) < 1e-9, r
        d['i:' + r] = np.diff(i, prepend=0).astype(np.int16)
        d['x:' + r] = q.T
    np.savez_compressed(f'{SAL}/rasgos.npz', **d)
    return len(d) // 2


if __name__ == '__main__':
    mh, rig = sys.argv[1:3]
    os.makedirs(SAL, exist_ok=True)
    malla(mh, rig)
    shutil.copy(f'{rig}/rig.game_engine.json', f'{SAL}/articulaciones.json')
    print('rasgos:', rasgos(mh))
