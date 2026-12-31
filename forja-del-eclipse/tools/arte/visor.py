"""Visor rápido por programa: dibuja los modelos con su textura, en reposo o en un fotograma de animación."""
import math
import numpy as np
from numba import njit, prange
from gltf import mat_trs
from cuerpo import RIGS

_an = {}


def medio(a, b, t=.5):
    """Giro intermedio entre dos transformaciones."""
    from scipy.spatial.transform import Rotation as Ro
    q = Ro.from_matrix(a[:3, :3].T @ b[:3, :3])
    return a[:3, :3] @ Ro.from_rotvec(q.as_rotvec() * t).as_matrix()


def pose(rig, clip, f):
    """Matrices de piel de un rig (con las proporciones del modelo) en el fotograma f∈[0,1] de un clip."""
    if callable(clip):  # postura de una biblioteca propia
        return clip(rig, f)
    nombre = getattr(rig, 'nombre', 'human')
    if nombre not in _an:
        _an[nombre] = np.load(f'{RIGS}/{nombre}.npz')
    d = _an[nombre]
    hs = [str(x) for x in d['huesos']]
    R = d['r:' + clip]
    k = int(round(f * (len(R) - 1)))
    L = rig.locales()
    G = np.zeros_like(L)
    for i, h in enumerate(rig.h):
        l = L[i].copy()
        if h in hs:
            q = hs.index(h)
            l[:3, :3] = mat_trs(np.zeros(3), R[k, q], np.ones(3))[:3, :3]
            if h in ('pelvis', 'hips', 'root'):
                e = rig.G[rig.i[h], 1, 3] / max(1e-6, d['G'][q, 1, 3]) if h != 'root' else 1
                l[:3, 3] = d['t:' + clip][k, q] * e
        p = rig.p[i]
        if h[:7] == 'hombro_':  # hueso auxiliar: media rotación del brazo
            b = rig.i['upperarm_' + h[-1]]
            D = medio(G[p] @ np.linalg.inv(rig.G[p]), G[b] @ np.linalg.inv(rig.G[b]))
            G[i, :3, :3], G[i, :3, 3], G[i, 3, 3] = D @ rig.G[i, :3, :3], G[b, :3, 3], 1
            continue
        G[i] = G[p] @ l if p >= 0 else l
    return G @ np.linalg.inv(rig.G)


@njit(cache=True, fastmath=True)
def _pinta(P, N, TG, UV, T, C, K, img, zb, cam, ox, oy, W, H, t, pers, VC):
    th, tw = C.shape[0], C.shape[1]
    kl = np.array([-.45, .72, .53])
    kl /= np.sqrt((kl ** 2).sum())
    rl = np.array([.62, .35, -.70])
    rl /= np.sqrt((rl ** 2).sum())
    for a in range(T.shape[0]):
        i0, i1, i2 = T[a]
        x0, y0, x1, y1, x2, y2 = P[i0, 0], P[i0, 1], P[i1, 0], P[i1, 1], P[i2, 0], P[i2, 1]
        ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if ar >= -1e-9:
            continue
        for j in range(max(0, int(min(y0, y1, y2))), min(H, int(max(y0, y1, y2)) + 2)):
            for i in range(max(0, int(min(x0, x1, x2))), min(W, int(max(x0, x1, x2)) + 2)):
                b1 = ((i - x0) * (y2 - y0) - (x2 - x0) * (j - y0)) / ar
                b2 = ((x1 - x0) * (j - y0) - (i - x0) * (y1 - y0)) / ar
                b0 = 1 - b1 - b2
                if b0 < 0 or b1 < 0 or b2 < 0:
                    continue
                z = b0 * P[i0, 2] + b1 * P[i1, 2] + b2 * P[i2, 2]
                if z <= zb[oy + j, ox + i]:
                    continue
                zb[oy + j, ox + i] = z
                u = (b0 * UV[i0, 0] + b1 * UV[i1, 0] + b2 * UV[i2, 0]) * tw - .5
                v = (b0 * UV[i0, 1] + b1 * UV[i1, 1] + b2 * UV[i2, 1]) * th - .5
                ui, vi = int(max(0, min(tw - 2, math.floor(u)))), int(max(0, min(th - 2, math.floor(v))))
                fu, fv = max(0., min(1., u - ui)), max(0., min(1., v - vi))
                s = np.empty(7)
                for q in range(3):
                    s[q] = ((C[vi, ui, q] * (1 - fu) + C[vi, ui + 1, q] * fu) * (1 - fv) + (C[vi + 1, ui, q] * (1 - fu) + C[vi + 1, ui + 1, q] * fu) * fv) / 255
                for q in range(4):
                    s[3 + q] = ((K[vi, ui, q] * (1 - fu) + K[vi, ui + 1, q] * fu) * (1 - fv) + (K[vi + 1, ui, q] * (1 - fu) + K[vi + 1, ui + 1, q] * fu) * fv) / 255
                n = b0 * N[i0] + b1 * N[i1] + b2 * N[i2]
                n = n / np.sqrt((n ** 2).sum())
                g = b0 * TG[i0, :3] + b1 * TG[i1, :3] + b2 * TG[i2, :3]
                g = g - n * (g * n).sum()
                g = g / (np.sqrt((g ** 2).sum()) + 1e-9)
                sg = 1. if TG[i0, 3] >= 0 else -1.
                b = np.array([n[1] * g[2] - n[2] * g[1], n[2] * g[0] - n[0] * g[2], n[0] * g[1] - n[1] * g[0]]) * sg
                nx, ny = s[3] * 2 - 1, s[4] * 2 - 1
                nz = math.sqrt(max(.02, 1 - nx * nx - ny * ny))
                m = g * nx + b * ny + n * nz
                m = m / np.sqrt((m ** 2).sum())
                ru, me, em = s[5], max(0., (.5 - s[6]) * 2), max(0., (s[6] - .5) * 2)
                lin = (s[:3] ** 2.2) * (b0 * VC[i0] + b1 * VC[i1] + b2 * VC[i2])
                dif = np.zeros(3)
                esp = np.zeros(3)
                f0 = .04 * (1 - me) + lin * me
                for k in range(2):
                    l = kl if k == 0 else rl
                    c = np.array([3.0, 2.75, 2.45]) if k == 0 else np.array([.9, 1.2, 2.0])
                    nl = max(0., (m * l).sum())
                    if nl <= 0:
                        continue
                    h = l + np.array([0., 0., 1.])
                    h = h / np.sqrt((h ** 2).sum())
                    nh, nv, vh = max(0., (m * h).sum()), max(.05, m[2]), max(0., h[2])
                    a2 = max(.0025, ru ** 4)
                    d = a2 / (math.pi * (nh * nh * (a2 - 1) + 1) ** 2)
                    k2 = (ru + 1) ** 2 / 8
                    G = 1 / ((nv * (1 - k2) + k2) * (nl * (1 - k2) + k2) * 4)
                    fr = f0 + (1 - f0) * (1 - vh) ** 5
                    esp += fr * d * G * nl * c
                    dif += c * nl / math.pi
                am = np.array([.20, .23, .31]) * (.5 + .5 * m[1]) + np.array([.13, .10, .08]) * (.5 - .5 * m[1])
                amb = am * 1.35
                rfl = am * (1.2 + 2.2 * max(0., m[1] * m[2])) * f0 * (1 - .5 * ru)
                r = lin * (1 - me) * (dif + amb) + esp + rfl * 1.6 + lin * me * amb * .75 + lin * em * 1.5
                r = r * (2.51 * r + .03) / (r * (2.43 * r + .59) + .14)
                for q in range(3):
                    img[oy + j, ox + i, q] = max(0., min(1., r[q])) ** (1 / 2.2)


def dibuja(ms, tam=420, giro=30, cabeceo=18, clip=None, f=0., zoom=1., centro=None, fondo=(.17, .18, .21), alto=None, mallas=None, escala=None):
    """Imagen de uno o varios modelos ya construidos (mallas: filtro por nombre)."""
    ms = ms if isinstance(ms, (list, tuple)) else [ms]
    H, W = alto or tam, tam
    img = np.zeros((H, W, 3), np.float32) + np.array(fondo, np.float32) * np.linspace(1.25, .6, H)[:, None, None]
    zb = np.full((H, W), -1e9, np.float32)
    a, c = np.radians(giro), np.radians(cabeceo)
    R = np.array([[1, 0, 0], [0, np.cos(c), -np.sin(c)], [0, np.sin(c), np.cos(c)]]) @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    ls = []
    for m in ms:
        S = pose(m.rig, clip, f) if clip and m.rig else None
        for q in m.mallas:
            if q.get('oculta') or (mallas and q['nombre'] not in mallas):
                continue
            V, N, TG = q['V'], q['N'], q['TG']
            if S is not None:
                M = (S[q['J']] * q['W'][..., None, None]).sum(1)
                V = np.einsum('nij,nj->ni', M[:, :3, :3], V) + M[:, :3, 3]
                N = np.einsum('nij,nj->ni', M[:, :3, :3], N)
                TG = np.concatenate([np.einsum('nij,nj->ni', M[:, :3, :3], TG[:, :3]), TG[:, 3:]], 1)
            ls.append((V @ R.T, N @ R.T, np.concatenate([TG[:, :3] @ R.T, TG[:, 3:]], 1), q, m))
    A = np.concatenate([x[0] for x in ls])
    lo, hi = A.min(0), A.max(0)
    ce = (lo + hi) / 2 if centro is None else R @ np.asarray(centro, float)
    k = escala or .92 * min(W / (hi[0] - lo[0]), H / (hi[1] - lo[1])) * zoom
    for V, N, TG, q, m in ls:
        P = np.stack([(V[:, 0] - ce[0]) * k + W / 2, H / 2 - (V[:, 1] - ce[1]) * k, V[:, 2]], 1)
        col = m.color
        t = getattr(m, 'tinte', None)
        if t is not None:
            col = (col * np.asarray(t)).clip(0, 255).astype(np.uint8)
        vc = q['VC'] if 'VC' in q else np.ones((len(V), 3))
        _pinta(P, N, TG, q['UV'], q['T'], col, m.pack, img, zb, 0, 0, 0, W, H, 0, 0, np.asarray(vc, float))
    return (img * 255).astype(np.uint8)


def hoja(ims, ruta, col=4):
    from PIL import Image
    h, w = max(i.shape[0] for i in ims), max(i.shape[1] for i in ims)
    f = (len(ims) + col - 1) // col
    o = np.full((f * h, min(col, len(ims)) * w, 3), 20, np.uint8)
    for i, x in enumerate(ims):
        o[i // col * h:i // col * h + x.shape[0], i % col * w:i % col * w + x.shape[1]] = x
    Image.fromarray(o).save(ruta)


def abre(ruta):
    """Modelo ya construido (GLB y texturas) listo para dibuja()."""
    import json, os, types
    from PIL import Image
    from gltf import Lector
    from cuerpo import Rig
    g = Lector(ruta + '.glb')
    r = None
    if g.j.get('skins'):
        nod = g.j['nodes']
        jt = g.j['skins'][0]['joints']
        ib = g.acceso(g.j['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
        r = Rig.__new__(Rig)
        r.h = [nod[i]['name'] for i in jt]
        r.i = {h: k for k, h in enumerate(r.h)}
        r.p = np.full(len(jt), -1)
        for k, i in enumerate(jt):
            for h in nod[i].get('children', []):
                if h in jt:
                    r.p[jt.index(h)] = k
        r.G, r.arts, r.nombre = np.linalg.inv(ib), {}, 'human'
        if os.path.exists(ruta + '.json'):
            r.nombre = json.load(open(ruta + '.json')).get('rig', 'human')
    ms = []
    for m in g.j['meshes']:
        p = m['primitives'][0]
        a = p['attributes']
        q = dict(nombre=m['name'], V=g.acceso(a['POSITION']).astype(np.float32), N=g.acceso(a['NORMAL']).astype(np.float32), TG=g.acceso(a['TANGENT']).astype(np.float32), UV=g.acceso(a['TEXCOORD_0']).astype(np.float32),
                 T=g.acceso(p['indices']).astype(np.int64).reshape(-1, 3))
        if r:
            q['J'], q['W'] = g.acceso(a['JOINTS_0']).astype(np.int64), g.acceso(a['WEIGHTS_0']).astype(float)
        ms.append(q)
    return types.SimpleNamespace(rig=r, color=np.array(Image.open(ruta + '_c.png').convert('RGB')), pack=np.array(Image.open(ruta + '_n.png')), mallas=ms, uso=0)
