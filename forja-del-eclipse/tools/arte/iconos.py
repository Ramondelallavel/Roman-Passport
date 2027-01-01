"""Iconos del juego: glifos con relieve, color, luz y fondo propio de cada elemento, reunidos en atlas.
Uso: npm install && python3 iconos.py [carpeta con node_modules]"""
import json, os, subprocess, sys, zlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import cat_iconos as C

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = AQUI + '/../../client/datos/'
CACHE = AQUI + '/salida/glifos'
N = 256
ELEM = {'fis': '#cdbba2', 'fue': '#ff7a2a', 'hie': '#6fcaff', 'ray': '#8296ff', 'som': '#a050ff', 'luz': '#ffd45a', 'nat': '#7ade4a'}


def hexa(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def lee(n, lado):
    im = Image.open(f'{CACHE}/{n}.png').getchannel('A')
    b = im.getbbox()
    im = im.crop(b)
    k = lado / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    o = Image.new('L', (N, N))
    o.paste(im, ((N - im.width) // 2, (N - im.height) // 2))
    return np.asarray(o, float) / 255


def fbm(sem, e, n=5):
    g = np.random.default_rng(sem)
    o = np.zeros((N, N))
    a = 1.0
    t = 0
    for i in range(n):
        s = max(2, int(e * 2 ** i))
        r = g.random((s + 3, s + 3))
        o += a * nd.zoom(r, N / s, order=3)[:N, :N]
        t += a
        a *= .55
    o /= t
    return (o - o.min()) / (o.max() - o.min())


Y, X = np.mgrid[0:N, 0:N] / (N - 1) * 2 - 1
R = np.hypot(X, Y)


def fondo(el, c, sem):
    """Textura de fondo: cada elemento tiene su propio movimiento."""
    f1, f2 = fbm(sem, 3), fbm(sem + 1, 5)
    if el == 'fue':
        q = nd.map_coordinates(f2, [(np.clip((Y + 1) / 2 * .5 + f1 * .25, 0, 1)) * (N - 1), np.clip((X + 1) / 2 + (f1 - .5) * .25, 0, 1) * (N - 1)], order=1)
        k = np.clip(q * 1.4 - .35, 0, 1) * (.35 + .65 * (Y + 1) / 2)
    elif el == 'hie':
        g = np.random.default_rng(sem)
        p = g.uniform(-1.2, 1.2, (26, 2))
        d = np.sort(np.stack([np.hypot(X - a, Y - b) for a, b in p]), 0)
        k = np.clip(1 - (d[1] - d[0]) * 9, 0, 1) ** 2 * .8 + d[0] * .55
    elif el == 'ray':
        k = np.clip(1 - np.abs(f1 - .5) * 16, 0, 1) ** 2 * .9 + np.clip(1 - np.abs(f2 - .5) * 20, 0, 1) ** 2 * .5 + .10
    elif el == 'som':
        a = np.arctan2(Y, X)
        k = .5 + .5 * np.sin(a * 3 + R * 7 + f1 * 7)
        k = k * .5 * f2 * 1.5
    elif el == 'luz':
        a = np.arctan2(Y, X)
        k = (np.clip(np.sin(a * 11 + f1 * 1.2) * .5 + .4, 0, 1) * np.clip(1.25 - R, 0, 1)) * .75 + .1
    elif el == 'nat':
        k = np.clip(np.sin((X * .8 + Y) * 8 + f1 * 9) * .5 + .2, 0, 1) * .55 * f2 * 1.6
    else:
        k = np.clip(1 - np.abs(np.sin((X * .9 - Y) * 5 + f1 * 2.4)) * 3, 0, 1) * .45 + f2 * .3
    luz = np.clip(1.15 - R * .85, 0, 1)
    base = c * .10 + np.array([.010, .012, .022])
    o = base[None, None] * (.6 + .8 * luz[..., None]) + c[None, None] * (k * luz * .62)[..., None] + c[None, None] * (np.clip(1 - R * 1.1, 0, 1) ** 2 * .30)[..., None]
    return o * (1 - np.clip(R - .75, 0, 1) * .9)[..., None]


def relieve(m, c, ancho=13.0, contraste=1.0):
    """Glifo con bisel redondeado, metal o esmalte del color dado. Devuelve rgb, alfa y distancia exterior."""
    dentro = nd.distance_transform_edt(m > .5)
    fuera = nd.distance_transform_edt(m <= .5)
    t = np.clip(dentro / ancho, 0, 1)
    h = np.sqrt(1 - (1 - t) ** 2) * ancho * .9
    h = nd.gaussian_filter(h, 1.6) + nd.gaussian_filter(np.clip(dentro, 0, 40), 8) * .25
    gy, gx = np.gradient(h)
    nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1)
    nx, ny = -gx * nz, -gy * nz
    L = np.array([-.48, -.68, .55]); L = L / np.linalg.norm(L)
    H = L + [0, 0, 1]; H = H / np.linalg.norm(H)
    dif = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    esp = np.clip(nx * H[0] + ny * H[1] + nz * H[2], 0, 1) ** 34
    contra = np.clip(nx * .55 + ny * .7, 0, 1) ** 1.6
    v = (Y + 1) / 2
    claro = np.clip(c * .55 + .50, 0, 1)
    oscuro = c * np.array([.62, .50, .55])
    base = claro[None, None] * (1 - v)[..., None] + oscuro[None, None] * v[..., None]
    o = base * (.26 + .95 * dif * contraste)[..., None] + esp[..., None] * .75 + c[None, None] * (contra * .55)[..., None]
    return np.clip(o, 0, 1.4), m, fuera


def icono(glifo, col, el=None, con_fondo=True, sem=0):
    c = hexa(col)
    m = lee(glifo, N * (.74 if con_fondo else .84))
    rgb, a, fuera = relieve(m, c)
    borde = np.clip(1 - (fuera - 3.0) / 2.5, 0, 1)
    if con_fondo:
        b = fondo(el, c, sem)
        som = nd.gaussian_filter(np.roll(np.roll(m, 7, 0), 5, 1), 6)
        b = b * (1 - som * .75)[..., None]
        halo = np.exp(-fuera / 20) * .55 + np.exp(-fuera / 7) * .35
        b = b + c[None, None] * (halo * (1 - m))[..., None] * .8
        b = b * (1 - borde * (1 - a) * .82)[..., None]
        o = b * (1 - a)[..., None] + rgb * a[..., None]
        o = o / (1 + np.clip(o - .85, 0, 9) * .8)
        return np.dstack([np.clip(o, 0, 1), np.ones((N, N))])
    al = np.maximum(a, borde * .92)
    o = rgb * a[..., None] + np.array([.02, .018, .03]) * (1 - a)[..., None]
    halo = np.exp(-fuera / 9) * .35 * (1 - al)
    at = al + halo
    o = (o * al[..., None] + c[None, None] * halo[..., None]) / np.maximum(at, 1e-4)[..., None]
    return np.dstack([np.clip(o, 0, 1), np.clip(at, 0, 1)])


def a_img(a, lado):
    q = a.copy()
    q[..., :3] *= q[..., 3:]
    im = np.stack([np.asarray(Image.fromarray(q[..., i].astype('float32')).resize((lado, lado), Image.LANCZOS)) for i in range(4)], -1)
    al = np.clip(im[..., 3:], 0, 1)
    rgb = np.where(al > 1e-3, im[..., :3] / np.maximum(al, 1e-3), 0)
    return (np.clip(np.dstack([rgb, al]), 0, 1) * 255 + .5).astype('uint8')


def _uno(t):
    k, g, col, el, fb, lado = t
    return k, a_img(icono(g, col, el, fb, zlib.crc32(k.encode()) & 0xffff), lado)


def lista():
    d = json.load(open(DATOS + 'clases.json'))
    e = json.load(open(DATOS + 'estados.json'))
    o = json.load(open(DATOS + 'objetos.json'))
    L = []
    for c in d['classes']:
        cc = c['res']['color']
        cc = {'barbaro': '#e2482d', 'caballero': '#d8b04a', 'asesino': '#c9d14a', 'mago': '#4f8dff', 'cazador': '#5fc36a', 'paladin': '#ffd76a', 'nigromante': '#6fe0b0', 'druida': '#86d94f', 'forjarrunas': '#ff9a2e', 'segador': '#c06bff'}.get(c['id'], cc)
        for s in c['skills']:
            g, el = C.HAB[s['id']]
            L.append((s['id'], g, ELEM[el] if el else cc, el or 'fis', True, 128))
        L.append(('bas_' + c['id'], C.BAS[c['id']], cc, 'fis', True, 128))
        L.append(('cla_' + c['id'], C.EMB[c['id']], cc, 'fis', True, 128))
    for k, (g, c) in C.OTRAS.items():
        L.append((k, g, c, 'fis', True, 128))
    for k in o['stats']:
        L.append(('st_' + k, C.STAT[k], C.STAT_C.get(k, '#d8c49a'), 'fis', True, 128))
    for k, g in C.EV.items():
        L.append(('ev_' + k, g, '#ffb45a', 'fue', True, 128))
    for s in e:
        L.append(('es_' + s['id'], C.EST[s['id']], s['color'] if s['id'] != 'cegado' else '#8a8ab0', 'fis', False, 96))
    for k, (g, c) in C.MON.items():
        L.append(('mo_' + k, g, c, '', False, 96))
    for k, (g, c) in C.MAT.items():
        L.append(('ma_' + k, g, c, '', False, 96))
    for g in o['gems']:
        L.append(('ge_' + g['id'], C.GEMA[g['id']], g['color'], '', False, 96))
    for k, (g, c) in C.MENU.items():
        L.append(('me_' + k, g, c, '', False, 96))
    return L


def atlas(ims, ancho):
    """Empaqueta en filas por tamaño. Devuelve imagen e índice nombre → [x, y, lado]."""
    ims = sorted(ims, key=lambda t: -t[1].shape[0])
    x = y = fila = 0
    pos = {}
    for k, a in ims:
        l = a.shape[0]
        if x + l > ancho:
            x, y = 0, y + fila
            fila = 0
        pos[k] = [x, y, l]
        fila = max(fila, l)
        x += l
    alto = (y + fila + 3) // 4 * 4
    o = np.zeros((alto, ancho, ims[0][1].shape[2]), 'uint8')
    for k, a in ims:
        px, py, l = pos[k]
        o[py:py + l, px:px + l] = a
    return o, pos


def main():
    npm = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else AQUI)
    L = lista()
    planos = dict(C.PLANO)
    for k, g in C.STAT.items():
        planos['st_' + k] = g
    for k, g in C.EST.items():
        planos['es_' + k] = g
    for k, g in C.EMB.items():
        planos['cla_' + k] = g
    for k, g in C.BAS.items():
        planos['bas_' + k] = g
    usa = sorted({t[1] for t in L} | set(planos.values()))
    os.makedirs(CACHE, exist_ok=True)
    json.dump(usa, open(CACHE + '/lista.json', 'w'))
    subprocess.run(['node', AQUI + '/glifos.mjs', npm, CACHE + '/lista.json', CACHE], check=True)
    falta = [g for g in usa if not os.path.exists(f'{CACHE}/{g}.png')]
    if falta:
        sys.exit('Faltan glifos: ' + ' '.join(falta))
    from multiprocessing import Pool
    with Pool(3) as p:
        ims = p.map(_uno, L, chunksize=6)
    sal = AQUI + '/salida/ui'
    os.makedirs(sal, exist_ok=True)
    o, pos = atlas(ims, 2048)
    Image.fromarray(o).save(sal + '/iconos.png')
    json.dump(pos, open(sal + '/iconos.json', 'w'), separators=(',', ':'))
    pl = []
    global N
    for k, g in planos.items():
        im = Image.open(f'{CACHE}/{g}.png').getchannel('A')
        im = im.crop(im.getbbox())
        e = 58 / max(im.size)
        im = im.resize((max(1, round(im.width * e)), max(1, round(im.height * e))), Image.LANCZOS)
        q = Image.new('L', (64, 64))
        q.paste(im, ((64 - im.width) // 2, (64 - im.height) // 2))
        a = np.asarray(q)
        pl.append((k, np.dstack([np.full((64, 64, 3), 255, 'uint8'), a])))
    o2, pos2 = atlas(pl, 1024)
    Image.fromarray(o2).save(sal + '/glifos.png')
    json.dump(pos2, open(sal + '/glifos.json', 'w'), separators=(',', ':'))
    print(len(L), 'iconos', o.shape, '·', len(pl), 'glifos', o2.shape)


if __name__ == '__main__':
    main()
