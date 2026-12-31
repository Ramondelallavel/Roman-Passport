"""Construye las bibliotecas de animación: python3 animaciones.py [biblioteca…] → salida/anim/<biblioteca>.{json,bin}"""
import functools, importlib, json, os, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
_poses = {}


@functools.lru_cache(None)
def biblioteca(n):
    if n == 'human':
        import clips_humano
        B, _poses[n] = clips_humano.humano()
        return B
    import clips_bestias
    return clips_bestias.LIBS[n]()


def main():
    import clips_humano, clips_bestias
    fil = sys.argv[1:]
    for n in ['human', *clips_bestias.LIBS]:
        if fil and n not in fil:
            continue
        t = time.time()
        B = biblioteca(n)
        print(B.guarda(_poses.get(n)), f'· {time.time() - t:.1f} s', flush=True)
    from anima import SAL
    json.dump({'estilos': {**clips_humano.ESTILOS, **clips_bestias.ESTILOS}, 'modelos': clips_bestias.MODELOS}, open(f'{SAL}/estilos.json', 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
