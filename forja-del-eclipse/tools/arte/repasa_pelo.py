"""Recalcula qué yelmos esconden el pelo en los equipos ya construidos, sin rehacer las mallas."""
import json, os, sys
os.environ.setdefault('NUMBA_NUM_THREADS', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cat_heroes as H
from fabrica_base import recupera
from fabrica import SAL


def uno(t):
    c, k = t
    a = H.Anat(H.cuerpo(H.PAR[c][0]))
    f = H.bajo_yelmo(recupera(f'{SAL}/heroe/{c}_{k}.npz'), a)
    p = f'{SAL}/heroe/{c}_{k}.json'
    j = json.load(open(p))
    l = [x for x in j['cubre'].get('yelmo', []) if x != 'pelo'] + (['pelo'] if f > .5 else [])
    j['cubre']['yelmo'] = l
    json.dump(j, open(p, 'w'))
    return f'{c}_{k} {f:.2f} {l}'


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(uno, [(c, t) for c in H.CLASES for t in range(1, 6)]):
            print(r)
