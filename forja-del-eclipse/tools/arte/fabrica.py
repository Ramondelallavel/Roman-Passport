#!/usr/bin/env python3
"""Fábrica de modelos: construye el catálogo en paralelo y solo rehace lo que ha cambiado.

  fabrica.py [filtros…] [-j N] [--rapido] [--forzar]     construye (filtro: prefijo «grupo/nombre»)
  fabrica.py --hoja salida.png [filtros…] [--col N]      hoja de revisión con las vistas previas
  fabrica.py --sella [filtros…]                          da por buenos los modelos ya hechos tras un cambio que no les afecta
"""
import hashlib, json, os, sys, time, traceback
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
SAL = os.environ.get('FORJA_SALIDA', os.path.join(AQUI, 'salida'))


def catalogo():
    """nombre → (módulo, función, argumentos)."""
    import importlib
    c = {}
    for m in ('cat_heroes', 'cat_armas', 'cat_enemigos', 'cat_jefes', 'cat_mundo', 'cat_npc'):
        if os.path.exists(f'{AQUI}/{m}.py'):
            c.update(importlib.import_module(m).CATALOGO)
    return c


def huella(mod, fn, args, rapido):
    """Depende del código que interviene en el modelo."""
    import importlib
    M = importlib.import_module(mod)
    h = hashlib.md5()
    for f in ('nucleo', 'esculpe', 'uvs', 'cuerpo', 'fabrica_base', *getattr(M, 'USA', ())):
        p = f'{AQUI}/{f}.py'
        if os.path.exists(p):
            h.update(open(p, 'rb').read())
    h.update(M.fuente(fn, args).encode() if hasattr(M, 'fuente') else open(M.__file__, 'rb').read())
    h.update(repr((fn, args, rapido)).encode())
    return h.hexdigest()[:20]


def uno(t):
    nombre, (mod, fn, args), rapido, forzar = t
    import importlib
    t0 = time.time()
    try:
        d = f'{SAL}/{nombre}'
        os.makedirs(os.path.dirname(d), exist_ok=True)
        h = huella(mod, fn, args, rapido)
        if not forzar and os.path.exists(d + '.ok') and open(d + '.ok').read() == h:
            return nombre, 0, None
        r = getattr(importlib.import_module(mod), fn)(d, *args, rapido=rapido)
        open(d + '.ok', 'w').write(h)
        return nombre, time.time() - t0, r
    except Exception:
        return nombre, -1, traceback.format_exc(limit=-4)


def main():
    a = sys.argv[1:]
    op = lambda n, d=None: (a.pop(a.index(n) + 1), a.remove(n))[0] if n in a else d
    J, hoja, col = int(op('-j', 4)), op('--hoja'), int(op('--col', 8))
    rap, forz = '--rapido' in a, '--forzar' in a
    os.environ.setdefault('NUMBA_NUM_THREADS', '1' if J > 1 else '4')  # antes de que ningún catálogo cargue numba
    fil = [x for x in a if not x.startswith('--')]
    c = catalogo()
    q = [(n, x) for n, x in c.items() if not fil or any(n.startswith(f) for f in fil)]
    if '--sella' in a:
        n = 0
        for nombre, (mod, fn, args) in q:
            if os.path.exists(f'{SAL}/{nombre}.ok'):
                open(f'{SAL}/{nombre}.ok', 'w').write(huella(mod, fn, args, rap))
                n += 1
        print(n, 'modelos sellados')
        return
    if hoja:
        import numpy as np
        from PIL import Image, ImageDraw
        im = []
        for n, _ in q:
            p = f'{SAL}/{n}.jpg'
            if os.path.exists(p):
                i = Image.open(p)
                ImageDraw.Draw(i).text((4, 3), n.split('/')[-1], fill=(255, 220, 140))
                im.append(i)
        if not im:
            sys.exit('no hay vistas previas')
        w, h = max(i.width for i in im), max(i.height for i in im)
        H = Image.new('RGB', (w * min(col, len(im)), h * ((len(im) + col - 1) // col)))
        for k, i in enumerate(im):
            H.paste(i, (k % col * w, k // col * h))
        H.save(hoja)
        print(hoja, H.size)
        return
    from concurrent.futures import ProcessPoolExecutor, as_completed
    t0, mal, hechos = time.time(), 0, 0
    with ProcessPoolExecutor(J) as ex:
        fs = [ex.submit(uno, (n, x, rap, forz)) for n, x in q]
        for f in as_completed(fs):
            n, t, r = f.result()
            if t < 0:
                mal += 1
                print('ERROR', n, r, flush=True)
            elif t:
                hechos += 1
                print(f'{n:28s} {t:5.1f} s  {r or ""}', flush=True)
    print(f'{len(q)} modelos: {hechos} construidos, {len(q) - hechos - mal} sin cambios, {mal} con error · {time.time() - t0:.0f} s', flush=True)
    sys.exit(1 if mal else 0)


if __name__ == '__main__':
    main()
