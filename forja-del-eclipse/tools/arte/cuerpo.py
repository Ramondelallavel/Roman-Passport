"""Anatomía humana a partir de MakeHuman (recursos CC0), colocada en la postura del esqueleto común.

Los huesos se llaman igual que los de la biblioteca de animaciones y conservan su orientación de reposo;
solo cambian las longitudes, de modo que cualquier cuerpo reproduce todas las animaciones.
"""
import json, os
import numpy as np

MH = os.environ.get('FORJA_MH', '/opt/forja/src/mh/makehuman/data')
RIG = os.environ.get('FORJA_MPFB', '/opt/forja/src/mpfb2/src/mpfb/data/rigs/standard')
RIGS = os.environ.get('FORJA_RIGS', '/opt/forja/art/rigs')
CACHE = os.environ.get('FORJA_CACHE', '/opt/forja/art/cache')


class Rig:
    """Esqueleto en reposo: nombres, padres y matrices globales."""

    def __init__(self, nombre):
        d = np.load(f'{RIGS}/{nombre}.npz')
        self.nombre = nombre
        self.arts = {}
        self.h = [str(x) for x in d['huesos']]
        self.p = d['padre'].copy()
        self.G = d['G'].copy()
        self.i = {n: k for k, n in enumerate(self.h)}

    def copia(self):
        r = Rig.__new__(Rig)
        r.nombre, r.h, r.p, r.G = self.nombre, list(self.h), self.p.copy(), self.G.copy()
        r.i, r.arts = dict(self.i), dict(self.arts)
        return r

    def j(self, n):
        return self.G[self.i[n], :3, 3] if n in self.i else self.arts[n]

    def quita(self, fuera):
        """Elimina huesos (sus articulaciones siguen disponibles para modelar)."""
        q = [k for k, h in enumerate(self.h) if h not in fuera]
        nuevo = {k: n for n, k in enumerate(q)}
        for h in fuera:
            if h in self.i:
                self.arts[h] = self.G[self.i[h], :3, 3].copy()
        self.p = np.array([nuevo.get(self.p[k], -1) for k in q])
        self.G, self.h = self.G[q], [self.h[k] for k in q]
        self.i = {n: k for k, n in enumerate(self.h)}
        return q

    def anade(self, nombre, padre, pos, dir=(0, 1, 0)):
        """Añade un hueso propio cuyo eje Y apunta hacia dir."""
        y = np.asarray(dir, float)
        y /= np.linalg.norm(y)
        x = np.cross(y, [0, 0, 1] if abs(y[2]) < .9 else [1, 0, 0])
        x /= np.linalg.norm(x)
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, np.cross(x, y), pos
        self.i[nombre] = len(self.h)
        self.h.append(nombre)
        self.p = np.append(self.p, self.i[padre] if padre else -1)
        self.G = np.concatenate([self.G, m[None]])
        return nombre

    def locales(self):
        L = self.G.copy()
        for k, p in enumerate(self.p):
            if p >= 0:
                L[k] = np.linalg.inv(self.G[p]) @ self.G[k]
        return L


_b = None


def base():
    """Malla base, articulaciones y pesos (se guarda en caché)."""
    global _b
    if _b is not None:
        return _b
    f = f'{CACHE}/base.npz'
    if not os.path.exists(f):
        os.makedirs(CACHE, exist_ok=True)
        v, g, caras, arts = [], '', {}, {}
        for l in open(f'{MH}/3dobjs/base.obj'):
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
        w = json.load(open(f'{RIG}/weights.game_engine.json'))['weights']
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
        np.savez_compressed(f, **d)
    d = np.load(f)
    _b = {k: d[k] for k in d.files}
    return _b


_t = {}


def objetivo(ruta, k, v):
    """Suma k veces un «target» de MakeHuman a los vértices."""
    if abs(k) < 1e-4:
        return
    if ruta not in _t:
        i, x = [], []
        for l in open(f'{MH}/targets/{ruta}.target'):
            t = l.split()
            if len(t) == 4 and t[0][0] != '#':
                i.append(int(t[0]))
                x.append([float(a) for a in t[1:]])
        _t[ruta] = np.array(i, int), np.array(x, float).reshape(-1, 3)
    i, x = _t[ruta]
    v[i] += x * k


def _tres(x, a, b, c):
    return {a: max(0, 1 - 2 * x), b: 1 - abs(2 * x - 1), c: max(0, 2 * x - 1)}


def _giro(a, b):
    """Giro mínimo que lleva a hasta b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    c, x = a @ b, np.cross(a, b)
    if c < -.9999:
        x = np.cross(a, [0, 0, 1])
        x /= np.linalg.norm(x)
        return 2 * np.outer(x, x) - np.eye(3)
    k = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def _marco(a, b):
    a = a / np.linalg.norm(a)
    b = b - a * (a @ b)
    b /= np.linalg.norm(b)
    return np.stack([a, b, np.cross(a, b)], 1)


def _eje(e, ang):
    e = np.asarray(e, float) / np.linalg.norm(e)
    k = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]])
    return np.eye(3) + np.sin(ang) * k + (1 - np.cos(ang)) * k @ k


class Cuerpo:
    """Un cuerpo humano concreto."""

    def __init__(self, sexo=1.0, edad='young', musculo=.6, peso=.5, alto=.5, prop=.7, raza=(.1, .1, .8), det=None, esc=None, talla=None):
        B = base()
        v = B['v'].copy()
        sx = {'male': sexo, 'female': 1 - sexo}
        ed = {edad: 1.0} if isinstance(edad, str) else edad
        mu, pe = _tres(musculo, 'minmuscle', 'averagemuscle', 'maxmuscle'), _tres(peso, 'minweight', 'averageweight', 'maxweight')
        al, pr = _tres(alto, 'minheight', '', 'maxheight'), _tres(prop, 'uncommonproportions', '', 'idealproportions')
        for s, a in sx.items():
            for e, b in ed.items():
                for r, c in zip(('african', 'asian', 'caucasian'), raza):
                    objetivo(f'macrodetails/{r}-{s}-{e}', a * b * c, v)
                for m, c in mu.items():
                    for p, d in pe.items():
                        k = a * b * c * d
                        if k > 1e-4:
                            objetivo(f'macrodetails/universal-{s}-{e}-{m}-{p}', k, v)
                            for t, x in al.items():
                                if t:
                                    objetivo(f'macrodetails/height/{s}-{e}-{m}-{p}-{t}', k * x, v)
                            for t, x in pr.items():
                                if t:
                                    objetivo(f'macrodetails/proportions/{s}-{e}-{m}-{p}-{t}', k * x, v)
        for t, x in (det or {}).items():
            objetivo(t, x, v)
        v *= .1
        self.rig = Rig('human')
        self._coloca(B, v)
        if esc:
            self._escala(esc)
        y = self.v[self.vc, 1].min()
        self.v[:, 1] -= y
        self.rig.G[1:, 1, 3] -= y
        self.ojos = {k: (c - [0, y, 0], q) for k, (c, q) in self.ojos.items()}
        if talla:
            k = talla / self.v[self.vc, 1].max()
            self.v *= k
            self.rig.G[:, :3, 3] *= k
            self.ojos = {x: (c * k, q * k) for x, (c, q) in self.ojos.items()}
        self.C = B['c:body']
        self._compacta()
        self.marcha = self.rig.j('pelvis')[1] / Rig('human').j('pelvis')[1]

    def _compacta(self):
        """Esqueleto de juego: tres dedos por mano y huesos auxiliares de hombro y capa."""
        r = self.rig
        for s in 'lr':
            for k in (1, 2, 3):
                m = r.i[f'middle_0{k}_{s}']
                for d in ('ring', 'pinky'):
                    self.W[:, m] += self.W[:, r.i[f'{d}_0{k}_{s}']]
        q = r.quita([h for h in r.h if 'leaf' in h or h[:4] in ('ring', 'pink')])
        self.W = self.W[:, q]
        for s in 'lr':
            r.anade(f'hombro_{s}', f'clavicle_{s}', r.j(f'upperarm_{s}'))
        y, z = r.j('upperarm_l')[1] + .03, float(self.v[self.vc][np.abs(self.v[self.vc, 1] - r.j('spine_03')[1] - .1) < .03, 2].min()) - .03
        for k in (0, 1, 2):
            r.anade(f'capa_{k + 1}', f'capa_{k}' if k else 'spine_03', (0, y - (y - .08) * k / 3, z))
        self.W = np.concatenate([self.W, np.zeros((len(self.W), 5), np.float32)], 1)

    def _coloca(self, B, v):
        """Pasa de la postura en A de MakeHuman a la postura en T del esqueleto."""
        R0, r = Rig('human'), self.rig
        a = lambda n: v[B['a:' + n]].mean(0)
        defs = json.load(open(f'{RIG}/rig.game_engine.json'))
        J = {}
        for h in r.h:
            if h in defs:
                J[h] = a(defs[h]['head']['cube_name'])
        J['root'] = np.zeros(3)
        for h in r.h:
            if h not in J:  # puntas
                p = r.h[r.p[r.i[h]]]
                J[h] = a(defs[p]['tail']['cube_name']) if p in defs else J[p]
        D = {h: R0.j(h) for h in r.h}
        giro = {}
        for s in 'lr':
            u, l, m = f'upperarm_{s}', f'lowerarm_{s}', f'hand_{s}'
            giro[u] = _giro(J[l] - J[u], D[l] - D[u])
            giro[l] = _giro(J[m] - J[l], D[m] - D[l])
            mano = lambda P: _marco(P[f'middle_01_{s}'] - P[m], P[f'index_01_{s}'] - P[f'pinky_01_{s}'])
            giro[m] = mano(D) @ mano(J).T
            # la torsión de la muñeca se reparte con el antebrazo
            q = giro[m] @ giro[l].T
            e = D[m] - D[l]
            e = e / np.linalg.norm(e)
            x = giro[l] @ (J[f'index_01_{s}'] - J[f'pinky_01_{s}'])
            y = q @ x
            x, y = x - e * (e @ x), y - e * (e @ y)
            t = np.arctan2(e @ np.cross(x, y), x @ y)
            giro[l] = _eje(e, t * .55) @ giro[l]
            giro[u] = _eje(e, t * .1) @ giro[u]
            for d in ('index', 'middle', 'pinky', 'ring', 'thumb'):
                for k in (1, 2, 3):
                    h, n = f'{d}_0{k}_{s}', f'{d}_0{k + 1}_{s}' if k < 3 else f'{d}_04_leaf_{s}'
                    b = giro[m] if k == 1 else giro[f'{d}_0{k - 1}_{s}']
                    giro[h] = _giro(b @ (J[n] - J[h]), D[n] - D[h]) @ b
            u, l, m, b = f'thigh_{s}', f'calf_{s}', f'foot_{s}', f'ball_{s}'
            giro[u] = _giro(J[l] - J[u], D[l] - D[u])
            giro[l] = _giro(J[m] - J[l], D[m] - D[l])
            pie = lambda P: _marco(np.array([1, 0, 1]) * (P[b] - P[m]), np.array([0, 1., 0]))
            giro[m] = pie(D) @ pie(J).T
            giro[b] = giro[m]
        N, gir = {}, {}
        for k, h in enumerate(r.h):
            p = r.h[r.p[k]] if r.p[k] >= 0 else None
            gir[h] = giro.get(h) if h in giro else (gir[p] if p and p in giro else np.eye(3))
            N[h] = N[p] + gir[p] @ (J[h] - J[p]) if p else J[h]
        W, hs = B['W'], [str(x) for x in B['hs']]
        sin = W.sum(1) < .01
        o = np.zeros_like(v)
        for k, h in enumerate(hs):
            n = 'root' if h == 'Root' else h
            w = W[:, k:k + 1]
            o += w * ((v - J[n]) @ gir[n].T + N[n])
        o /= np.maximum(W.sum(1, keepdims=True), 1e-6)
        o[sin] = v[sin]
        # los ojos y dientes no tienen pesos propios: siguen a la cabeza
        for g in ('helper-l-eye', 'helper-r-eye', 'helper-upper-teeth', 'helper-lower-teeth', 'helper-tongue', 'pestanas'):
            i = np.unique(B['c:' + g])
            o[i] = (v[i] - J['head']) + N['head']
        self.vc = np.unique(B['c:body'])
        self.v = o
        self.W = np.zeros((len(v), len(r.h)), np.float32)
        for k, h in enumerate(hs):
            self.W[:, r.i['pelvis' if h == 'Root' else h]] += W[:, k]
        i = np.unique(np.concatenate([B['c:helper-l-eye'].ravel(), B['c:helper-r-eye'].ravel(), B['c:helper-upper-teeth'].ravel(), B['c:helper-lower-teeth'].ravel()]))
        self.W[i] = 0
        self.W[i, r.i['head']] = 1
        self.W /= np.maximum(self.W.sum(1, keepdims=True), 1e-6)
        for h in r.h:
            r.G[r.i[h], :3, 3] = N[h]
        self.ojos = {}
        for s in 'lr':
            q = o[np.unique(B[f'c:helper-{s}-eye'])]
            c = (q.min(0) + q.max(0)) / 2
            self.ojos[s] = (c, float((q.max(0) - q.min(0)).max() / 2))

    def _escala(self, esc):
        """Cambia largo y grosor por hueso: {'upperarm': (largo, grosor)} (vale para ambos lados)."""
        r = self.rig
        hijo = {'pelvis': 'spine_01', 'spine_01': 'spine_02', 'spine_02': 'spine_03', 'spine_03': 'neck_01', 'neck_01': 'head', 'head': 'head_leaf', 'hand': 'middle_01', 'clavicle': 'upperarm', 'upperarm': 'lowerarm', 'lowerarm': 'hand', 'thigh': 'calf', 'calf': 'foot', 'foot': 'ball', 'ball': 'ball_leaf'}
        S, N = [], []
        ant = [r.G[k, :3, 3].copy() for k in range(len(r.h))]
        for k, h in enumerate(r.h):
            b, s = (h[:-2], h[-2:]) if h[-2:] in ('_l', '_r') else (h, '')
            dedo = b.split('_')[0] in ('index', 'middle', 'ring', 'pinky', 'thumb')
            e = esc.get(b) or (esc.get('dedos') if dedo else None) or (esc.get('hand') if dedo else None) or 1.0
            e = (e, e) if np.isscalar(e) else e
            if b in hijo:
                d = r.j(hijo[b] + s) - r.j(h)
            else:
                d = ant[k] - ant[r.p[k]] if r.p[k] >= 0 else np.array([0, 1., 0])
            n = np.linalg.norm(d)
            d = d / n if n > 1e-6 else np.array([0, 1., 0])
            M = np.eye(3) * e[1] + np.outer(d, d) * (e[0] - e[1])
            if len(e) > 2:  # grosor distinto en profundidad
                M = np.diag([e[1], e[0], e[2]])
            S.append(M)
            p = r.p[k]
            N.append(N[p] + S[p] @ (ant[k] - ant[p]) if p >= 0 else ant[k])
        o = np.zeros_like(self.v)
        for k in range(len(r.h)):
            w = self.W[:, k:k + 1]
            if w.max() > 0:
                o += w * ((self.v - ant[k]) @ S[k].T + N[k])
        z = self.W.sum(1) < .01
        o[z] = self.v[z]
        for s in 'lr':
            c, q = self.ojos[s]
            k = r.i['head']
            self.ojos[s] = (S[k] @ (c - ant[k]) + N[k], q * float(np.cbrt(np.linalg.det(S[k]))))
        self.v = o
        for k in range(len(r.h)):
            r.G[k, :3, 3] = N[k]


def adapta(V, A, B, k=20):
    """Lleva puntos modelados sobre el cuerpo A al cuerpo B (misma malla base)."""
    from scipy.spatial import cKDTree
    o = np.empty_like(V)
    x = A.v[A.vc, 0]
    for lado in (V[:, 0] >= 0, V[:, 0] < 0):
        if not lado.any():
            continue
        i = A.vc[x >= -.01] if V[lado][0, 0] >= 0 else A.vc[x <= .01]
        d, n = cKDTree(A.v[i]).query(V[lado], k)
        w = np.exp(-((d - d[:, :1]) / (d[:, :1] * .5 + .025)) ** 2)
        w /= w.sum(1, keepdims=True)
        D = (B.v[i] - A.v[i])[n]
        o[lado] = V[lado] + (D * w[..., None]).sum(1)
    return o


if __name__ == '__main__':
    import sys
    c = Cuerpo()
    print('alto', c.v[c.vc, 1].max(), {h: np.round(c.rig.j(h), 3).tolist() for h in ('pelvis', 'spine_03', 'neck_01', 'head', 'upperarm_l', 'lowerarm_l', 'hand_l', 'thigh_l', 'calf_l', 'foot_l')}, c.ojos)
    # ¿se mueve algo más que la cadera en las animaciones?
    for g in ('human', 'fox', 'spider', 'dragon', 'kaiju', 'bird', 'snake', 'horse', 'shark'):
        d = np.load(f'{RIGS}/{g}.npz')
        m = {}
        for a in d['clips']:
            x = np.abs(d['t:' + str(a)] - d['T'][None]).max(0).max(1)
            for k in np.nonzero(x > .01)[0]:
                m[str(d['huesos'][k])] = max(m.get(str(d['huesos'][k]), 0), float(x[k]))
        print(g, {k: round(x, 2) for k, x in sorted(m.items(), key=lambda q: -q[1])[:9]})
