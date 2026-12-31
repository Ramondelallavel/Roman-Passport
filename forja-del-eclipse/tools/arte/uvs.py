"""Desplegado de mallas: recortes amplios por orientación, aplanado casi isométrico y empaquetado."""
import heapq
import numpy as np
from numba import njit


def _caras(V, T):
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    a = np.linalg.norm(c, axis=1)
    return c / np.maximum(a, 1e-20)[:, None], a / 2


def _vecinos(T, V):
    """Por cada cara, sus tres vecinas (−1 si el borde es abierto o no es variedad) y la longitud del borde."""
    n = len(T)
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    f, k = np.tile(np.arange(n), 3), np.repeat(np.arange(3), n)
    q = np.sort(e, 1)
    c = q[:, 0].astype(np.int64) * (T.max() + 1) + q[:, 1]
    o = np.argsort(c, kind='stable')
    c = c[o]
    ini = np.r_[0, np.nonzero(np.diff(c))[0] + 1, len(c)]
    dos = np.nonzero(np.diff(ini) == 2)[0]
    A = np.full((n, 3), -1, np.int64)
    a, b = o[ini[dos]], o[ini[dos] + 1]
    A[f[a], k[a]], A[f[b], k[b]] = f[b], f[a]
    L = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1).reshape(3, n).T
    return A, L


@njit(cache=True)
def _crece(A, N, S, orden, cosT):
    """Crecimiento por prioridad: cada recorte admite caras cercanas a su orientación media."""
    n = len(A)
    G = np.full(n, -1, np.int64)
    g = 0
    for s in orden:
        if G[s] >= 0:
            continue
        m = N[s] * S[s]
        G[s] = g
        h = [(0.0, s)]
        heapq.heappop(h)
        for k in range(3):
            if A[s, k] >= 0 and G[A[s, k]] < 0:
                heapq.heappush(h, (1 - (N[A[s, k]] * N[s]).sum(), A[s, k]))
        while len(h):
            _, f = heapq.heappop(h)
            if G[f] >= 0:
                continue
            u = m / (np.sqrt((m * m).sum()) + 1e-20)
            if (N[f] * u).sum() < cosT:
                continue
            G[f] = g
            m = m + N[f] * S[f]
            u = m / (np.sqrt((m * m).sum()) + 1e-20)
            for k in range(3):
                x = A[f, k]
                if x >= 0 and G[x] < 0:
                    heapq.heappush(h, (1 - (N[x] * u).sum(), x))
        g += 1
    return G, g


@njit(cache=True)
def _cabe(ini, sig, a, b, N, m, cosT):
    u = m / (np.sqrt((m * m).sum()) + 1e-20)
    for r in (a, b):
        f = ini[r]
        while f >= 0:
            if (N[f] * u).sum() < cosT:
                return False
            f = sig[f]
    return True


@njit(cache=True)
def _funde(A, L, N, S, G, g, cosT, cosP, minimo):
    """Une recortes vecinos mientras la orientación conjunta lo permita; los diminutos con más manga ancha."""
    n = len(A)
    M, nc = np.zeros((g, 3)), np.zeros(g, np.int64)
    ini, sig = np.full(g, -1, np.int64), np.full(n, -1, np.int64)
    fin = np.full(g, -1, np.int64)
    for f in range(n):
        c = G[f]
        M[c] += N[f] * S[f]
        nc[c] += 1
        sig[f] = ini[c]
        if ini[c] < 0:
            fin[c] = f
        ini[c] = f
    for vuelta in range(6):
        cambios = 0
        for a in np.argsort(nc):
            if nc[a] == 0:
                continue
            per, ve, lo = 0.0, [(-1)], [0.0]
            f = ini[a]
            while f >= 0:
                for k in range(3):
                    x = A[f, k]
                    if x < 0 or G[x] != a:
                        per += L[f, k]
                        if x >= 0:
                            c = G[x]
                            for q in range(len(ve)):
                                if ve[q] == c:
                                    lo[q] += L[f, k]
                                    break
                            else:
                                ve.append(c)
                                lo.append(L[f, k])
                f = sig[f]
            o = np.argsort(-np.array(lo))
            for q in o:
                b = ve[q]
                if b < 0 or (nc[a] > minimo and lo[q] < .16 * per):
                    continue
                m = M[a] + M[b]
                if _cabe(ini, sig, a, b, N, m, cosP if nc[a] <= minimo else cosT):
                    f = ini[a]
                    while f >= 0:
                        G[f] = b
                        f = sig[f]
                    sig[fin[a]] = ini[b]
                    ini[b] = ini[a]
                    ini[a] = -1
                    M[b] = m
                    nc[b] += nc[a]
                    nc[a] = 0
                    cambios += 1
                    break
        if cambios == 0:
            break
    return G


@njit(cache=True)
def _aplana(P, T, u, it):
    """Aplanado lo más rígido posible partiendo de la proyección plana."""
    nv, nt = len(P), len(T)
    # triángulos en su propio plano y pesos de borde
    X = np.zeros((nt, 3, 2))
    W = np.zeros((nt, 3))
    for t in range(nt):
        a, b, c = P[T[t, 0]], P[T[t, 1]], P[T[t, 2]]
        e1 = b - a
        l = np.sqrt((e1 * e1).sum()) + 1e-20
        e1 = e1 / l
        d = c - a
        x = (d * e1).sum()
        y = np.sqrt(max((d * d).sum() - x * x, 1e-24))
        X[t, 1, 0], X[t, 2, 0], X[t, 2, 1] = l, x, y
        for k in range(3):
            p, q, r = X[t, k], X[t, (k + 1) % 3], X[t, (k + 2) % 3]
            v, w = p - r, q - r
            W[t, k] = min(max((v * w).sum() / (abs(v[0] * w[1] - v[1] * w[0]) + 1e-20), .05), 8.0)  # cotangente del ángulo opuesto
    for vuelta in range(it):
        N, D = np.zeros((nv, 2)), np.zeros(nv)
        for t in range(nt):
            s00 = s01 = s10 = s11 = 0.0
            for k in range(3):
                i, j = T[t, k], T[t, (k + 1) % 3]
                du, dx, w = u[j] - u[i], X[t, (k + 1) % 3] - X[t, k], W[t, k]
                s00 += w * du[0] * dx[0]
                s01 += w * du[0] * dx[1]
                s10 += w * du[1] * dx[0]
                s11 += w * du[1] * dx[1]
            c, s = s00 + s11, s10 - s01  # giro óptimo en 2D
            h = np.sqrt(c * c + s * s) + 1e-20
            c, s = c / h, s / h
            for k in range(3):
                i, j = T[t, k], T[t, (k + 1) % 3]
                dx, w = X[t, (k + 1) % 3] - X[t, k], W[t, k]
                rx, ry = c * dx[0] - s * dx[1], s * dx[0] + c * dx[1]
                N[j, 0] += w * (u[i, 0] + rx)
                N[j, 1] += w * (u[i, 1] + ry)
                N[i, 0] += w * (u[j, 0] - rx)
                N[i, 1] += w * (u[j, 1] - ry)
                D[i] += w
                D[j] += w
        for i in range(nv):
            u[i, 0] += 1.0 * (N[i, 0] / D[i] - u[i, 0])
            u[i, 1] += 1.0 * (N[i, 1] / D[i] - u[i, 1])
    return u


@njit(cache=True)
def _malo(u, T, n):
    """Fracción de triángulos volteados y de superficie solapada."""
    v, tot, neg = 0, 0.0, 0.0
    x0, y0 = u[:, 0].min(), u[:, 1].min()
    s = max(u[:, 0].max() - x0, u[:, 1].max() - y0) + 1e-20
    C = np.zeros((n, n), np.int32)
    for t in range(len(T)):
        a, b, c = u[T[t, 0]], u[T[t, 1]], u[T[t, 2]]
        ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        tot += abs(ar)
        if ar <= 0:
            neg += abs(ar) + 1e-12 * s * s
            v += 1
            continue
        A0, A1 = (a[0] - x0) / s * n, (a[1] - y0) / s * n
        B0, B1 = (b[0] - x0) / s * n, (b[1] - y0) / s * n
        C0, C1 = (c[0] - x0) / s * n, (c[1] - y0) / s * n
        ar2 = (B0 - A0) * (C1 - A1) - (B1 - A1) * (C0 - A0)
        for j in range(max(0, int(min(A1, B1, C1) - .5)), min(n, int(max(A1, B1, C1) + 1))):
            for i in range(max(0, int(min(A0, B0, C0) - .5)), min(n, int(max(A0, B0, C0) + 1))):
                px, py = i + .5, j + .5
                w0 = ((B0 - px) * (C1 - py) - (B1 - py) * (C0 - px)) / ar2
                w1 = ((C0 - px) * (A1 - py) - (C1 - py) * (A0 - px)) / ar2
                if w0 > 1e-6 and w1 > 1e-6 and 1 - w0 - w1 > 1e-6:
                    C[j, i] += 1
    mas = lle = 0
    for j in range(n):
        for i in range(n):
            if C[j, i]:
                lle += 1
                if C[j, i] > 1:
                    mas += 1
    return neg / (tot + 1e-20), mas / max(1, lle)


def cartas(V, T, angulo=58, manga=74, minimo=5):
    """Recortes de una malla: (vértice original de cada vértice nuevo, triángulos nuevos, UV en unidades reales)."""
    V, T = np.asarray(V, np.float64), np.asarray(T, np.int64)
    N, S = _caras(V, T)
    A, L = _vecinos(T, V)
    c = lambda g: float(np.cos(np.radians(g)))
    G, g = _crece(A, N, S, np.argsort(-S), c(angulo))
    G = _funde(A, L, N, S, G, g, c(angulo + 8), c(manga), minimo)
    pend = [np.nonzero(G == k)[0] for k in np.unique(G)]
    vm, tt, uu, o, nc = [], [], [], 0, 0
    while pend:
        f = pend.pop()
        q, i = np.unique(T[f], return_inverse=True)
        t, P = i.reshape(-1, 3), V[q]
        z = (N[f] * S[f, None]).sum(0)
        z = z / (np.linalg.norm(z) + 1e-20)
        x = np.cross(z, [0, 1, 0] if abs(z[1]) < .9 else [1, 0, 0])
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
        u0 = np.stack([P @ x, P @ y], 1)
        u = u0
        if len(f) > 1:
            u = _aplana(P, t, u0.copy(), 24 + min(60, len(q)))
            vo, so = _malo(u, t, 72)
            if not np.isfinite(u).all() or vo > .002 or so > .02:
                u = u0
                vo, so = _malo(u, t, 72)
                if (vo > .02 or so > .03) and len(f) > 3:  # se parte en dos por su eje mayor
                    C = P[t].mean(1) @ np.stack([x, y], 1)
                    w = np.linalg.eigh(np.cov((C - C.mean(0)).T) + np.eye(2) * 1e-12)[1][:, 1]
                    d = (C - C.mean(0)) @ w
                    m = d > np.median(d)
                    if 0 < m.sum() < len(f):
                        for h in (f[m], f[~m]):
                            pend.extend(_trozos(h, A))
                        continue
        a = u[t]
        ar = np.abs((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])).sum() / 2
        u = (u - u.min(0)) * np.sqrt(max(S[f].sum(), 1e-14) / max(ar, 1e-14))
        vm.append(q)
        tt.append(t + o)
        uu.append(u)
        o += len(q)
        nc += 1
    return np.concatenate(vm), np.concatenate(tt), np.concatenate(uu), nc


def _trozos(f, A):
    """Componentes conexas de un conjunto de caras."""
    en, r = set(f.tolist()), []
    while en:
        p, c = [en.pop()], []
        while p:
            x = p.pop()
            c.append(x)
            for y in A[x]:
                if y in en:
                    en.remove(int(y))
                    p.append(int(y))
        r.append(np.array(c))
    return r


def empaqueta(grupos, tex, borde=2, intentos=9):
    """Coloca los recortes de varias mallas [(uv, T)…] en un cuadrado de tex píxeles con la mayor densidad que quepa."""
    import xatlas
    A = 0
    for u, t in grupos:
        a = u[t]
        A += np.abs((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])).sum() / 2
    d1 = tex / np.sqrt(A)
    lo, hi, mejor = 0., .93, None
    s = .74
    for i in range(intentos):
        at = xatlas.Atlas()
        for u, t in grupos:
            at.add_uv_mesh((u * 100).astype(np.float32), t.astype(np.uint32))
        po = xatlas.PackOptions()
        po.padding, po.bilinear, po.rotate_charts, po.resolution, po.texels_per_unit = borde, False, True, tex, s * d1 / 100
        at.generate(xatlas.ChartOptions(), po, False)
        if at.atlas_count == 1 and max(at.width, at.height) <= tex:
            mejor, lo = (at, s), s
        else:
            hi = s
        if hi - lo < .012 and mejor:
            break
        s = (lo + hi) / 2 if mejor or i > 3 else s * .86
    if mejor is None:
        raise ValueError('los recortes no caben en la textura')
    at, s = mejor
    r = []
    for i in range(len(grupos)):
        vm, ix, uv = at.get_mesh(i)
        r.append((vm.astype(np.int64), ix.astype(np.int64), uv.astype(np.float64) * [at.width / tex, at.height / tex]))
    return r, s * s
