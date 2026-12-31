"""Núcleo numérico: campos de distancia, patrones de superficie, mallado y horneado de texturas."""
import math
import numpy as np
from numba import njit, prange

J = dict(cache=True, fastmath=True, nogil=True)
# tipos de forma
ELIPSE, CAPS, CAJA, CIL, TORO, PRISMA, TUBO, FALDA, MALLA, PLANO, ORILLA = range(11)
# operaciones
UNE, RESTA, CORTA, PINTA = range(4)


# ───────────────────────── ruido ─────────────────────────
@njit(**J)
def azar(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 1274126177 + s * 974711) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 15)) * 2246822519) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / 16777215.0


@njit(**J)
def ruido(x, y, z, s=0):
    """Ruido de valor suave en [0, 1]."""
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    a, b, c = x - i, y - j, z - k
    a, b, c = a * a * a * (a * (a * 6 - 15) + 10), b * b * b * (b * (b * 6 - 15) + 10), c * c * c * (c * (c * 6 - 15) + 10)
    i, j, k = int(i), int(j), int(k)
    p = azar(i, j, k, s) * (1 - a) + azar(i + 1, j, k, s) * a
    q = azar(i, j + 1, k, s) * (1 - a) + azar(i + 1, j + 1, k, s) * a
    r = azar(i, j, k + 1, s) * (1 - a) + azar(i + 1, j, k + 1, s) * a
    t = azar(i, j + 1, k + 1, s) * (1 - a) + azar(i + 1, j + 1, k + 1, s) * a
    return (p * (1 - b) + q * b) * (1 - c) + (r * (1 - b) + t * b) * c


@njit(**J)
def fbm(x, y, z, n, s=0):
    v, a, t = 0.0, .5, 0.0
    for o in range(n):
        v += a * ruido(x, y, z, s + o * 7)
        t += a
        x, y, z, a = x * 2.03 + 11.7, y * 2.03 + 5.3, z * 2.03 + 3.1, a * .5
    return v / t


@njit(**J)
def cresta(x, y, z, n, s=0):
    v, a, t = 0.0, .5, 0.0
    for o in range(n):
        v += a * (1 - abs(2 * ruido(x, y, z, s + o * 7) - 1))
        t += a
        x, y, z, a = x * 2.03 + 11.7, y * 2.03 + 5.3, z * 2.03 + 3.1, a * .5
    return v / t


@njit(**J)
def celdas(x, y, z, s=0):
    """Voronoi: distancia a la celda más cercana, a la segunda y número de la celda."""
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    f1, f2, id_ = 9.0, 9.0, 0.0
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                u, v, w = int(i + a), int(j + b), int(k + c)
                dx = u + azar(u, v, w, s) - x
                dy = v + azar(u, v, w, s + 1) - y
                dz = w + azar(u, v, w, s + 2) - z
                d = dx * dx + dy * dy + dz * dz
                if d < f1:
                    f2, f1, id_ = f1, d, azar(u, v, w, s + 3)
                elif d < f2:
                    f2 = d
    return math.sqrt(f1), math.sqrt(f2), id_


@njit(**J)
def suave(a, b, x):
    t = (x - a) / (b - a)
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    return t * t * (3 - 2 * t)


# ───────────────────────── formas ─────────────────────────
@njit(**J)
def d_prisma(x, y, z, a, pol, i0, i1):
    T, b, rc, red = a[0], a[1], a[2], a[3]
    if rc != 0:  # curvado alrededor del eje Y (escudos, petos, máscaras)
        zz = z + rc
        x, z = math.atan2(x, zz) * rc, math.hypot(x, zz) - rc
    d, s = 1e18, 1.0
    j = i1 - 1
    for i in range(i0, i1):
        ex, ey = pol[j, 0] - pol[i, 0], pol[j, 1] - pol[i, 1]
        wx, wy = x - pol[i, 0], y - pol[i, 1]
        t = (wx * ex + wy * ey) / (ex * ex + ey * ey + 1e-18)
        t = 0.0 if t < 0 else (1.0 if t > 1 else t)
        qx, qy = wx - ex * t, wy - ey * t
        d = min(d, qx * qx + qy * qy)
        c1, c2, c3 = y >= pol[i, 1], y < pol[j, 1], ex * wy > ey * wx
        if (c1 and c2 and c3) or (not c1 and not c2 and not c3):
            s = -s
        j = i
    d = s * math.sqrt(d) + red
    if b > 0:
        t = min(T, max(0.0, -d) * b)
        c = 1 / math.sqrt(1 + b * b)
    else:
        t, c = T, 1.0
    q = abs(z) - max(t, red)
    if d > 0:
        r = math.hypot(d, max(q, 0.0))
    else:
        r = max(q * c, d) if q < 0 else q * c
    return r - red


@njit(**J)
def d_forma(tipo, x, y, z, a, pol, i0, i1, rej, rdim, rori):
    if tipo == ELIPSE:
        u, v, w = x / a[0], y / a[1], z / a[2]
        k0 = math.sqrt(u * u + v * v + w * w)
        if k0 < 1e-6:
            return -min(a[0], a[1], a[2])
        u, v, w = u / a[0], v / a[1], w / a[2]
        k1 = math.sqrt(u * u + v * v + w * w)
        return k0 * (k0 - 1) / k1
    if tipo == CAPS:  # cono redondeado a lo largo de Y
        r1, r2, h, f = a[0], a[1], a[2], a[3]
        z /= f
        qx, qy = math.hypot(x, z), y
        b = (r1 - r2) / h
        c = math.sqrt(max(1e-9, 1 - b * b))
        k = -b * qx + c * qy
        if k < 0:
            d = math.hypot(qx, qy) - r1
        elif k > c * h:
            d = math.hypot(qx, qy - h) - r2
        else:
            d = qx * c + qy * b - r1
        return d * min(1.0, f)
    if tipo == CAJA:
        hx, hy, hz, r, tx, tz = a[0], a[1], a[2], a[3], a[4], a[5]
        t = max(-1.0, min(1.0, y / hy))
        hx, hz = hx * (1 + tx * t), hz * (1 + tz * t)
        qx, qy, qz = abs(x) - hx + r, abs(y) - hy + r, abs(z) - hz + r
        o = math.sqrt(max(qx, 0) ** 2 + max(qy, 0) ** 2 + max(qz, 0) ** 2)
        return o + min(max(qx, qy, qz), 0.0) - r
    if tipo == CIL:
        r1, r2, h, r, f = a[0], a[1], a[2], a[3], a[4]
        z /= f
        q = math.hypot(x, z)
        m = (r2 - r1) / (2 * h)
        dx = (q - (r1 + r2) / 2 - m * y) / math.sqrt(1 + m * m) + r
        dy = abs(y) - h + r
        return (math.hypot(max(dx, 0.0), max(dy, 0.0)) + min(max(dx, dy), 0.0) - r) * min(1.0, f)
    if tipo == TORO:
        R, r, fz, fy, arco = a[0], a[1], a[2], a[3], a[4]
        z /= fz
        q = math.hypot(x, z)
        ang = abs(math.atan2(x, z))
        if ang > arco:  # anillo abierto: extremos redondeados
            ex, ez = math.sin(arco) * R, math.cos(arco) * R
            dx = abs(x) - ex
            d = math.sqrt(dx * dx + (z - ez) ** 2 + (y / fy) ** 2) - r
        else:
            d = math.hypot(q - R, y / fy) - r
        return d * min(1.0, fz, fy)
    if tipo == PRISMA:
        return d_prisma(x, y, z, a, pol, i0, i1)
    if tipo == TUBO:  # curva cuadrática con grosor variable
        ax, ay, az, bx, by, bz, cx, cy, cz, r0, r1, ex = a[0], a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8], a[9], a[10], a[11]
        m, tm = 1e18, 0.0
        for i in range(9):
            t = i / 8
            u = 1 - t
            dx = u * u * ax + 2 * u * t * bx + t * t * cx - x
            dy = u * u * ay + 2 * u * t * by + t * t * cy - y
            dz = u * u * az + 2 * u * t * bz + t * t * cz - z
            d = dx * dx + dy * dy + dz * dz
            if d < m:
                m, tm = d, t
        t = tm
        for i in range(4):  # Newton sobre la derivada de la distancia
            u = 1 - t
            dx = u * u * ax + 2 * u * t * bx + t * t * cx - x
            dy = u * u * ay + 2 * u * t * by + t * t * cy - y
            dz = u * u * az + 2 * u * t * bz + t * t * cz - z
            vx = 2 * (u * (bx - ax) + t * (cx - bx))
            vy = 2 * (u * (by - ay) + t * (cy - by))
            vz = 2 * (u * (bz - az) + t * (cz - bz))
            sx, sy, sz = 2 * (cx - 2 * bx + ax), 2 * (cy - 2 * by + ay), 2 * (cz - 2 * bz + az)
            g = dx * vx + dy * vy + dz * vz
            h = vx * vx + vy * vy + vz * vz + dx * sx + dy * sy + dz * sz
            if h < 1e-12:
                break
            t = min(1.0, max(0.0, t - max(-.15, min(.15, g / h))))
        u = 1 - t
        dx = u * u * ax + 2 * u * t * bx + t * t * cx - x
        dy = u * u * ay + 2 * u * t * by + t * t * cy - y
        dz = u * u * az + 2 * u * t * bz + t * t * cz - z
        return math.sqrt(dx * dx + dy * dy + dz * dz) - (r0 + (r1 - r0) * t ** ex)
    if tipo == FALDA or tipo == ORILLA:  # tela en forma de cono: túnicas, faldones y capas
        rx0, rz0, rx1, rz1, h, gr, n, amp, arco, rag, ex, giro = a[0], a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8], a[9], a[10], a[11]
        t = -y / h
        tc = max(0.0, min(1.0, t))
        e = tc ** ex
        rx, rz = rx0 + (rx1 - rx0) * e, rz0 + (rz1 - rz0) * e
        ang = math.atan2(x / rx, z / rz)
        rm = min(rx, rz)
        q = math.hypot(x / rx, z / rz)
        on = amp * tc ** .7 * (math.cos(n * ang + giro) * .7 + math.cos(n * 1.73 * ang + 2.1 + giro * 2) * .3)
        d = abs((q - 1) * rm - on) * .8 - gr if tipo == FALDA else -1e3
        bajo = -h + rag * (ruido(ang * n * .9 + 7.3, 3.1, giro) - .3) * h if rag > 0 else -h
        dy = max(y, bajo - y)
        d = max(d, dy)
        if arco < 3.14:
            d = max(d, (abs(ang) - arco) * rm * max(q, .3))
        return d
    if tipo == MALLA:
        g, off = int(a[0]), a[1]
        h = rori[g, 3]
        nx, ny, nz, o = rdim[g, 0], rdim[g, 1], rdim[g, 2], rdim[g, 3]
        u, v, w = (x - rori[g, 0]) / h, (y - rori[g, 1]) / h, (z - rori[g, 2]) / h
        uc, vc, wc = max(0.0, min(nx - 1.001, u)), max(0.0, min(ny - 1.001, v)), max(0.0, min(nz - 1.001, w))
        ex = math.sqrt((u - uc) ** 2 + (v - vc) ** 2 + (w - wc) ** 2) * h
        i, j, k = int(uc), int(vc), int(wc)
        fa, fb, fc = uc - i, vc - j, wc - k
        b = o + (i * ny + j) * nz + k
        c00 = rej[b] * (1 - fa) + rej[b + ny * nz] * fa
        c10 = rej[b + nz] * (1 - fa) + rej[b + ny * nz + nz] * fa
        c01 = rej[b + 1] * (1 - fa) + rej[b + ny * nz + 1] * fa
        c11 = rej[b + nz + 1] * (1 - fa) + rej[b + ny * nz + nz + 1] * fa
        d = (c00 * (1 - fb) + c10 * fb) * (1 - fc) + (c01 * (1 - fb) + c11 * fb) * fc
        return d + ex * (1.0 if a[2] == 0 else 3.0) - off
    return y  # PLANO


# ───────────────────────── patrones ─────────────────────────
@njit(**J)
def patron(t, x, y, z, s):
    """Relieve [0,1], variación de color [0,1] y luz propia [0,1]."""
    if t == 1:  # piel: poros y vetas suaves
        a = fbm(x * 3, y * 3, z * 3, 3, s)
        return .5 + (a - .5) * .8, fbm(x * .8, y * .8, z * .8, 3, s + 9), 0.0
    if t == 2:  # tela: trama fina y arrugas largas
        a = fbm(x * .9 + 2 * ruido(x * .5, y * .5, z * .5, s), y * .28, z * .9, 3, s)
        b = .5 + .25 * (math.sin(x * 60) * math.sin(y * 60) + math.sin(z * 60))
        return a * .88 + b * .12, fbm(x * .5, y * .5, z * .5, 2, s + 5), 0.0
    if t == 3:  # cuero: grano y pliegues
        f1, f2, c = celdas(x * 3.2, y * 3.2, z * 3.2, s)
        a = fbm(x * .9, y * .9, z * .9, 3, s + 3)
        return min(1.0, (f2 - f1) * 1.6) * .3 + a * .7, a * .7 + c * .3, 0.0
    if t == 4:  # metal: golpes, cepillado y arañazos
        a = fbm(x * .8, y * .8, z * .8, 3, s)
        b = ruido(x * 9, y * .7, z * 9, s + 2)
        r = cresta(x * 2.2 + y, y * .6, z * 2.2, 1, s + 4)
        ar = suave(.965, .995, r)
        return a * .75 + b * .1 + .15 - ar * .28, a * .5 + b * .5 - ar * .2, 0.0
    if t == 5:  # pelo: mechones a lo largo de Y
        w = ruido(x * .9, y * .9, z * .9, s) * 1.7
        a = cresta(x * 2.6 + w, y * .42, z * 2.6 + w, 3, s)
        b = cresta(x * 7 + w * 2, y * .8, z * 7 + w * 2, 2, s + 5)
        return a * .72 + b * .28, fbm(x * .5, y * .3, z * .5, 2, s + 8) * .55 + a * .45, 0.0
    if t == 6:  # escamas
        f1, f2, c = celdas(x * 1.5, y * 1.1, z * 1.5, s)
        e = min(1.0, (f2 - f1) * 2.3)
        return math.sqrt(e) * .85 + (1 - f1) * .15, c * .55 + .45 * fbm(x * .3, y * .3, z * .3, 2, s + 4), 0.0
    if t == 7:  # roca: facetas y grano
        w = fbm(x * .8, y * .8, z * .8, 2, s + 9)
        f1, f2, c = celdas(x * .8 + w, y * .8 + w, z * .8, s)
        g = suave(0, .09, f2 - f1)
        a = fbm(x * 3, y * 3, z * 3, 4, s + 2)
        return g * .3 + c * .38 + a * .32, c * .4 + a * .6, 0.0
    if t == 8:  # corteza
        w = fbm(x * .7, y * .25, z * .7, 2, s) * 2.2
        a = cresta(x * 1.7 + w, y * .3, z * 1.7 + w, 3, s + 3)
        return a, fbm(x * .6, y * .4, z * .6, 3, s + 6), 0.0
    if t == 9:  # hueso: poros y grietas finas
        a = fbm(x * 1.4, y * .8, z * 1.4, 4, s)
        g = suave(.93, .99, cresta(x * .9 + a, y * .7, z * .9, 2, s + 5))
        return .45 + a * .5 - g * .45, a - g * .35, 0.0
    if t == 10:  # hielo: planos y burbujas
        f1, f2, c = celdas(x * .75, y * .5, z * .75, s)
        g = suave(0, .05, f2 - f1)
        return c * .55 + g * .45, c * .55 + .45 * fbm(x, y, z, 3, s + 3), (1 - g) * .55
    if t == 11:  # brasa: costra con grietas encendidas
        w = fbm(x * 1.2, y * 1.2, z * 1.2, 3, s) * .9
        f1, f2, c = celdas(x * .85 + w, y * .85 + w, z * .85 + w, s + 2)
        g = 1 - suave(.02, .16, f2 - f1)
        g2 = g * suave(.32, .62, fbm(x * .45, y * .45, z * .45, 2, s + 11))
        return (1 - g) * (.55 + .45 * fbm(x * 3, y * 3, z * 3, 3, s + 6)), c * .5 + w * .5, g2
    if t == 12:  # madera
        w = fbm(x * .6, y * .12, z * .6, 2, s) * 5
        a = .5 + .5 * math.sin((x + z * .6) * 6 + w * 3)
        b = ruido(x * 11, y * .5, z * 11, s + 3)
        return a * .45 + b * .55, a * .5 + ruido(x * .4, y * .1, z * .4, s + 5) * .5, 0.0
    if t == 13:  # cota de malla
        r = math.floor(y * 3)
        u = math.atan2(x, z) * 9 * max(.7, math.hypot(x, z)) + (r % 2) * math.pi
        a = abs(math.sin(u * .5)) * abs(math.sin(y * 3 * math.pi))
        return math.sqrt(a), ruido(x, y, z, s), 0.0
    if t == 14:  # vendas
        k = y * 1.6 + .35 * math.sin(math.atan2(x, z) * 2 + s) + .5 * ruido(x * .5, y * .5, z * .5, s)
        f = k - math.floor(k)
        a = suave(0, .16, f) * (1 - .35 * f)
        return a, azar(int(math.floor(k)), 3, 5, s) * .6 + .4 * fbm(x * 2, y * 2, z * 2, 2, s), 0.0
    if t == 15:  # plumas
        r = math.floor(y * 1.3)
        u = math.atan2(x, z) * 2.4 * max(.8, math.hypot(x, z)) + (r % 2) * .5
        f, g = y * 1.3 - r, abs((u - math.floor(u)) - .5) * 2
        a = suave(0, .5, f + .35 * (1 - g * g))
        n = abs(math.sin((f * 9 + g * 5)))
        return a * .8 + n * .2 * (1 - g), azar(int(r), int(math.floor(u)), 2, s) * .7 + .3 * g, 0.0
    if t == 16:  # cristal
        f1, f2, c = celdas(x * .55, y * .22, z * .55, s)
        return c * .8 + .2 * suave(0, .1, f2 - f1), c, .35 + .65 * c
    if t == 17:  # limo
        f1, f2, c = celdas(x * .8, y * .8, z * .8, s)
        a = fbm(x * .7, y * .7, z * .7, 3, s)
        return a * .6 + max(0.0, 1 - f1 * 1.5) * .4, a, 0.0
    if t == 18:  # espectro: jirones
        w = fbm(x * .8, y * .3, z * .8, 3, s) * 2
        a = cresta(x * 1.2 + w, y * .35, z * 1.2 + w, 3, s + 3)
        return a, a, a * a * .8
    if t == 19:  # quitina: surcos finos y brillo
        a = fbm(x * 1.1, y * 1.1, z * 1.1, 3, s)
        b = cresta(x * 3 + a, y * .5, z * 3, 2, s + 3)
        return a * .55 + b * .45, a, 0.0
    if t == 20:  # sillares
        r = math.floor(y * 1.4)
        u, v = x * .8 + (r % 2) * .5, z * .8 + (r % 2) * .5
        fy = abs(y * 1.4 - r - .5) * 2
        fx, fz = abs(u - math.floor(u) - .5) * 2, abs(v - math.floor(v) - .5) * 2
        m = max(fy, min(fx, 1.0) if fx > fz else fz)
        a = fbm(x * 2, y * 2, z * 2, 3, s)
        c = azar(int(math.floor(u)), int(r), int(math.floor(v)), s)
        return (1 - suave(.86, .97, m)) * (.6 + .4 * a), c * .55 + a * .45, 0.0
    if t == 21:  # soga / trenza
        a = abs(math.sin(y * 3 + math.atan2(x, z)))
        return a, .4 + .6 * a * ruido(x * 8, y * 2, z * 8, s), 0.0
    if t == 22:  # runas: metal con surcos de luz
        a = fbm(x * .8, y * .8, z * .8, 3, s)
        u, v = x * .9 + z * .9, y * .9
        i, j = math.floor(u), math.floor(v)
        fu, fv = u - i, v - j
        c = azar(int(i), int(j), 0, s)
        l = 1.0
        if c > .35:
            l = min(abs(fu - .5), abs(fv - .3 - c * .4) + (0 if fu < .8 and fu > .2 else 1))
            l = min(l, abs(fu - fv) + (0 if c > .6 and fu > .25 and fu < .75 else 1))
        g = 1 - suave(.03, .08, l)
        return a * .6 + .4 - g * .4, a, g
    if t == 23:  # fuego: lenguas que suben
        w = fbm(x * .8, y * .3, z * .8, 2, s) * 1.8
        a = cresta(x * .9 + w, y * .26, z * .9 + w, 2, s + 3)
        return a, suave(.15, .95, a * .75 + .25 * fbm(x * 2, y * .8, z * 2, 2, s + 7)), 0.0
    return .5, fbm(x, y, z, 3, s), 0.0


@njit(**J)
def smin(a, b, k):
    if k <= 0:
        return min(a, b)
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * .25


# E = (prim_i, prim_f, inv, par, pol, rej, rdim, rori, parte_f, mat, cel_ini, cel_lis, cel_o, cel_n)
# prim_i: tipo, op, mat, sim, parte, pol0, pol1, modo
# prim_f: k, desfase, relieve, blando
# parte_f: k de unión con lo anterior
# mat: ver esculpe.MAT
@njit(**J)
def d_prim(i, x, y, z, E):
    pi, inv = E[0], E[2]
    m = inv[i]
    lx = m[0, 0] * x + m[0, 1] * y + m[0, 2] * z + m[0, 3]
    ly = m[1, 0] * x + m[1, 1] * y + m[1, 2] * z + m[1, 3]
    lz = m[2, 0] * x + m[2, 1] * y + m[2, 2] * z + m[2, 3]
    d = d_forma(pi[i, 0], lx, ly, lz, E[3][i], E[4], pi[i, 5], pi[i, 6], E[5], E[6], E[7])
    mo = pi[i, 7]
    if mo == 1:
        d = -d
    elif mo == 2:
        d = abs(d)
    return d - E[1][i, 1]


@njit(**J)
def relieve(m, pr, x, y, z, E):
    """Patrón del material en un punto."""
    mt = E[9]
    if mt[m, 0] <= 0:
        return .5, .5, 0.0
    f = mt[m, 1]
    if mt[m, 3] > 0:  # coordenadas propias de la pieza
        q = E[2][pr]
        x, y, z = q[0, 0] * x + q[0, 1] * y + q[0, 2] * z + q[0, 3], q[1, 0] * x + q[1, 1] * y + q[1, 2] * z + q[1, 3], q[2, 0] * x + q[2, 1] * y + q[2, 2] * z + q[2, 3]
    return patron(int(mt[m, 0]), x * f, y * f, z * f, int(mt[m, 4]))


@njit(**J)
def campo(x, y, z, E, fino):
    """Distancia, material, forma dueña y (si fino) relieve, color y luz del patrón."""
    pi, pf, par_f, mt, ci, cl, co, cn = E[0], E[1], E[8], E[9], E[10], E[11], E[12], E[13]
    u, v, w = int((x - co[0]) / co[3]), int((y - co[1]) / co[3]), int((z - co[2]) / co[3])
    u, v, w = max(0, min(cn[0] - 1, u)), max(0, min(cn[1] - 1, v)), max(0, min(cn[2] - 1, w))
    c = (u * cn[1] + v) * cn[2] + w
    a, b = ci[c], ci[c + 1]
    mejor, mm, mp = 1e9, 0, 0
    hh, hc, he = .5, .5, 0.0
    dp, m, p, emb, act = 1e9, 0, 0, 0.0, -1
    ax = abs(x)
    for q in range(a, b + 1):
        i = cl[q] if q < b else -1
        g = pi[i, 4] if i >= 0 else -2
        if g != act:
            if act >= 0 and dp < 1e8:
                dp -= emb
                r1, r2, r3 = .5, .5, 0.0
                am = mt[m, 2]
                if fino > 0 and dp < mejor + am * 2 + 1e-4 and (fino == 2 or mt[m, 5] > 0):
                    r1, r2, r3 = relieve(m, p, ax if pi[p, 3] > 0 else x, y, z, E)
                    dp -= am * (r1 - .5)
                if dp < mejor:
                    mm, mp, hh, hc, he = m, p, r1, r2, r3
                mejor = smin(mejor, dp, par_f[act])
            if i < 0:
                break
            act, dp, emb = g, 1e9, 0.0
        op = pi[i, 1]
        d = d_prim(i, ax if pi[i, 3] > 0 else x, y, z, E)
        if op == UNE:
            if d < dp:
                m, p = pi[i, 2], i
            dp = smin(dp, d, pf[i, 0])
        elif op == RESTA:
            if -d > dp and pi[i, 2] >= 0:
                m = pi[i, 2]
            dp = -smin(-dp, d, pf[i, 0])
        elif op == CORTA:
            dp = -smin(-dp, -d, pf[i, 0])
        else:
            t = 1 - suave(-pf[i, 3], pf[i, 3], d)
            if t > 0:
                emb += pf[i, 2] * t
                if t > .5 and pi[i, 2] >= 0:
                    m = pi[i, 2]
    return mejor, mm, mp, hh, hc, he


@njit(parallel=True, **J)
def acelera(E, orden, partes, ci, margen):
    """Para cada celda, qué formas pueden influir en ella (devuelve la cuenta y, en la 2.ª pasada, la lista)."""
    pi, pf, co, cn = E[0], E[1], E[12], E[13]
    n = pi.shape[0]
    N = cn[0] * cn[1] * cn[2]
    R = co[3] * .8661
    cuenta = np.zeros(N, np.int64)
    escribe = ci.shape[0] > 1
    lis = np.empty(ci[-1] if escribe else 1, np.int32)
    for c in prange(N):
        u, v, w = c // (cn[1] * cn[2]), (c // cn[2]) % cn[1], c % cn[2]
        x, y, z = co[0] + (u + .5) * co[3], co[1] + (v + .5) * co[3], co[2] + (w + .5) * co[3]
        ds = np.empty(n)
        dpa = np.full(partes, 1e9)
        kma = np.zeros(partes)
        for i in range(n):
            ds[i] = d_prim(i, abs(x) if pi[i, 3] > 0 else x, y, z, E)
            g, op = pi[i, 4], pi[i, 1]
            if op == UNE:
                dpa[g] = min(dpa[g], ds[i])
            elif op == RESTA:
                dpa[g] = max(dpa[g], -ds[i])
            elif op == CORTA:
                dpa[g] = max(dpa[g], ds[i])
            if op != PINTA:
                kma[g] = max(kma[g], pf[i, 0])
        tope = 1e9
        for g in range(partes):
            tope = min(tope, dpa[g])
        q = ci[c] if escribe else 0
        k = 0
        L = 1.35  # las formas deforman un poco la distancia
        for i in range(n):
            g, op = pi[i, 4], pi[i, 1]
            if dpa[g] > tope + 2 * R * L + margen + E[8][g]:
                continue
            if op == UNE:
                ok = ds[i] < max(dpa[g], tope) + 2 * R * L + margen + kma[g]
            elif op == RESTA:
                ok = ds[i] < 2 * R * L + pf[i, 0] + margen or -ds[i] > dpa[g] - 2 * R * L - margen
            elif op == CORTA:
                ok = ds[i] > -2 * R * L - pf[i, 0] - margen
            else:
                ok = ds[i] < R * L + pf[i, 3] + margen and dpa[g] < R * L + margen * 2 + .04
            if ok:
                if escribe:
                    lis[q + k] = i
                k += 1
        cuenta[c] = k
    return cuenta, lis


@njit(parallel=True, **J)
def llena(E, o, h, n):
    """Muestrea el campo en una rejilla, saltando los bloques alejados de la superficie."""
    F = np.empty((n[0], n[1], n[2]), np.float32)
    B = 8
    bx, by, bz = (n[0] + B - 1) // B, (n[1] + B - 1) // B, (n[2] + B - 1) // B
    lim = h * B * .8661 * 1.5 + h
    for b in prange(bx * by * bz):
        i0, j0, k0 = b // (by * bz) * B, (b // bz) % by * B, b % bz * B
        x, y, z = o[0] + (i0 + B / 2 - .5) * h, o[1] + (j0 + B / 2 - .5) * h, o[2] + (k0 + B / 2 - .5) * h
        d = campo(x, y, z, E, 0)[0]
        lejos = abs(d) > lim + .03
        for i in range(i0, min(i0 + B, n[0])):
            for j in range(j0, min(j0 + B, n[1])):
                for k in range(k0, min(k0 + B, n[2])):
                    F[i, j, k] = d if lejos else campo(o[0] + i * h, o[1] + j * h, o[2] + k * h, E, 1)[0]
    return F


@njit(parallel=True, **J)
def normales(P, E, e, fino):
    N = np.empty(P.shape)
    for i in prange(P.shape[0]):
        x, y, z = P[i]
        a = campo(x + e, y - e, z - e, E, fino)[0]
        b = campo(x - e, y - e, z + e, E, fino)[0]
        c = campo(x - e, y + e, z - e, E, fino)[0]
        d = campo(x + e, y + e, z + e, E, fino)[0]
        gx, gy, gz = a - b - c + d, -a - b + c + d, -a + b - c + d
        l = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-12
        N[i, 0], N[i, 1], N[i, 2] = gx / l, gy / l, gz / l
    return N


@njit(parallel=True, **J)
def duenos(P, E):
    M = np.empty((P.shape[0], 2), np.int64)
    D = np.empty(P.shape[0])
    for i in prange(P.shape[0]):
        r = campo(P[i, 0], P[i, 1], P[i, 2], E, 0)
        D[i], M[i, 0], M[i, 1] = r[0], r[1], r[2]
    return M, D


@njit(parallel=True, **J)
def distancias(P, ids, E):
    """Distancia de cada punto a cada forma indicada."""
    D = np.empty((P.shape[0], ids.shape[0]))
    for i in prange(P.shape[0]):
        for k in range(ids.shape[0]):
            j = ids[k]
            D[i, k] = d_prim(j, abs(P[i, 0]) if E[0][j, 3] > 0 else P[i, 0], P[i, 1], P[i, 2], E)
    return D


@njit(**J)
def rasteriza(UV, T, n):
    """Triángulo y coordenadas baricéntricas de cada téxel."""
    A = np.full((n, n), -1, np.int32)
    B = np.zeros((n, n, 3), np.float32)
    for t in range(T.shape[0]):
        x0, y0 = UV[T[t, 0], 0] * n - .5, UV[T[t, 0], 1] * n - .5
        x1, y1 = UV[T[t, 1], 0] * n - .5, UV[T[t, 1], 1] * n - .5
        x2, y2 = UV[T[t, 2], 0] * n - .5, UV[T[t, 2], 1] * n - .5
        ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-12:
            continue
        for j in range(max(0, int(min(y0, y1, y2)) - 1), min(n, int(max(y0, y1, y2)) + 2)):
            for i in range(max(0, int(min(x0, x1, x2)) - 1), min(n, int(max(x0, x1, x2)) + 2)):
                b1 = ((i - x0) * (y2 - y0) - (x2 - x0) * (j - y0)) / ar
                b2 = ((x1 - x0) * (j - y0) - (i - x0) * (y1 - y0)) / ar
                b0 = 1 - b1 - b2
                m = min(b0, b1, b2)
                if m >= -1e-6 or (A[j, i] < 0 and m > -.35):
                    if m < 0:  # borde: se recorta al triángulo
                        b0, b1, b2 = max(b0, 0), max(b1, 0), max(b2, 0)
                        s = b0 + b1 + b2
                        b0, b1, b2 = b0 / s, b1 / s, b2 / s
                    A[j, i] = t
                    B[j, i, 0], B[j, i, 1], B[j, i, 2] = b0, b1, b2
    return A, B


@njit(**J)
def _mez(a, b, t):
    return a + (b - a) * t


@njit(parallel=True, **J)
def amplia(A, B, V, N, T, E, L):
    """Oclusión amplia y luz del cielo (se calcula a media resolución porque varía despacio)."""
    n = A.shape[0]
    O = np.zeros((n, n, 2), np.float32)
    dirs = np.empty((14, 3))
    for i in range(14):
        z = .12 + .86 * (i + .5) / 14
        r, a = math.sqrt(1 - z * z), i * 2.399963
        dirs[i, 0], dirs[i, 1], dirs[i, 2] = r * math.cos(a), r * math.sin(a), z
    for j in prange(n):
        for i in range(n):
            t = A[j, i]
            if t < 0:
                continue
            b = B[j, i]
            ia, ib, ic = T[t, 0], T[t, 1], T[t, 2]
            g = np.empty(3)
            p = np.empty(3)
            for q in range(3):
                p[q] = b[0] * V[ia, q] + b[1] * V[ib, q] + b[2] * V[ic, q]
                g[q] = b[0] * N[ia, q] + b[1] * N[ib, q] + b[2] * N[ic, q]
            l = math.sqrt(g[0] ** 2 + g[1] ** 2 + g[2] ** 2) + 1e-12
            g /= l
            x, y, z = p[0], p[1], p[2]
            ux, uy, uz = -g[2], 0.0, g[0]
            l = math.sqrt(ux * ux + uz * uz)
            if l < .05:
                ux, uy, uz, l = 1.0, 0.0, 0.0, 1.0
            ux, uy, uz = ux / l, uy / l, uz / l
            vx, vy, vz = g[1] * uz - g[2] * uy, g[2] * ux - g[0] * uz, g[0] * uy - g[1] * ux
            am, cielo = 0.0, 0.0
            giro = azar(i, j, 0, 5) * 6.283
            cg, sg = math.cos(giro), math.sin(giro)
            for q in range(14):
                a, c = dirs[q, 0] * cg - dirs[q, 1] * sg, dirs[q, 0] * sg + dirs[q, 1] * cg
                w = dirs[q, 2]
                dx, dy, dz = ux * a + vx * c + g[0] * w, uy * a + vy * c + g[1] * w, uz * a + vz * c + g[2] * w
                li, s = 1.0, .035 * L
                for r in range(3):
                    d = campo(x + g[0] * .01 * L + dx * s, y + g[1] * .01 * L + dy * s, z + g[2] * .01 * L + dz * s, E, 0)[0]
                    li = min(li, max(0.0, d / (s * .55)))
                    if li <= 0:
                        break
                    s *= 2.6
                am += li * w
                cielo += li * w * max(0.0, .55 + .45 * dy)
            O[j, i, 0], O[j, i, 1] = am / 7.0, cielo / 7.0
    return O


@njit(parallel=True, **J)
def hornea(A, B, V, N, TG, T, E, L, O):
    """Texturas: color (RGB) y empaquetada (normal XY, rugosidad, metal/luz). L es el tamaño característico; O, la oclusión amplia."""
    n, no = A.shape[0], O.shape[0]
    col = np.zeros((n, n, 3), np.float32)
    pak = np.zeros((n, n, 4), np.float32)
    mt = E[9]
    for j in prange(n):
        for i in range(n):
            t = A[j, i]
            if t < 0:
                continue
            b = B[j, i]
            ia, ib, ic = T[t, 0], T[t, 1], T[t, 2]
            p = np.empty(3)
            g = np.empty(3)
            tg = np.empty(3)
            for q in range(3):
                p[q] = b[0] * V[ia, q] + b[1] * V[ib, q] + b[2] * V[ic, q]
                g[q] = b[0] * N[ia, q] + b[1] * N[ib, q] + b[2] * N[ic, q]
                tg[q] = b[0] * TG[ia, q] + b[1] * TG[ib, q] + b[2] * TG[ic, q]
            l = math.sqrt(g[0] ** 2 + g[1] ** 2 + g[2] ** 2) + 1e-12
            g /= l
            # se proyecta sobre la superficie detallada
            x, y, z = p[0], p[1], p[2]
            tot = 0.0
            for q in range(5):
                d = campo(x, y, z, E, 2)[0]
                d = max(-.012 * L, min(.012 * L, d))
                if abs(tot - d) > .03 * L:
                    break
                tot -= d
                x, y, z = x - g[0] * d, y - g[1] * d, z - g[2] * d
                if abs(d) < 2e-4 * L:
                    break
            r0 = campo(x, y, z, E, 2)
            m, pr, hh, hc, he = r0[1], r0[2], r0[3], r0[4], r0[5]
            e = .0011 * L
            a1 = campo(x + e, y - e, z - e, E, 2)[0]
            a2 = campo(x - e, y - e, z + e, E, 2)[0]
            a3 = campo(x - e, y + e, z - e, E, 2)[0]
            a4 = campo(x + e, y + e, z + e, E, 2)[0]
            nx, ny, nz = a1 - a2 - a3 + a4, -a1 - a2 + a3 + a4, -a1 + a2 - a3 + a4
            l = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
            nx, ny, nz = nx / l, ny / l, nz / l
            if nx * g[0] + ny * g[1] + nz * g[2] < .05:
                nx, ny, nz = g[0], g[1], g[2]
            # oclusión: contacto (a lo largo de la normal) y amplia (semiesfera)
            ao, w = 0.0, 1.0
            for q in range(1, 6):
                s = .007 * L * q * q * .6
                ao += w * max(0.0, s - campo(x + g[0] * s, y + g[1] * s, z + g[2] * s, E, 0)[0]) / s
                w *= .75
            ao = 1 - min(1.0, ao / 3.05 * 1.25)
            ux, uy, uz = -g[2], 0.0, g[0]
            l = math.sqrt(ux * ux + uz * uz)
            if l < .05:
                ux, uy, uz, l = 1.0, 0.0, 0.0, 1.0
            ux, uy, uz = ux / l, uy / l, uz / l
            vx, vy, vz = g[1] * uz - g[2] * uy, g[2] * ux - g[0] * uz, g[0] * uy - g[1] * ux
            fu, fv = (i + .5) * no / n - .5, (j + .5) * no / n - .5
            iu, iv = max(0, min(no - 2, int(math.floor(fu)))), max(0, min(no - 2, int(math.floor(fv))))
            fu, fv = max(0.0, min(1.0, fu - iu)), max(0.0, min(1.0, fv - iv))
            am = (O[iv, iu, 0] * (1 - fu) + O[iv, iu + 1, 0] * fu) * (1 - fv) + (O[iv + 1, iu, 0] * (1 - fu) + O[iv + 1, iu + 1, 0] * fu) * fv
            cielo = (O[iv, iu, 1] * (1 - fu) + O[iv, iu + 1, 1] * fu) * (1 - fv) + (O[iv + 1, iu, 1] * (1 - fu) + O[iv + 1, iu + 1, 1] * fu) * fv
            # curvatura a dos escalas: aristas y rincones
            e1, e2 = .006 * L, .018 * L
            d0 = r0[0]
            k1 = (campo(x + ux * e1, y + uy * e1, z + uz * e1, E, 2)[0] + campo(x - ux * e1, y - uy * e1, z - uz * e1, E, 2)[0]
                  + campo(x + vx * e1, y + vy * e1, z + vz * e1, E, 2)[0] + campo(x - vx * e1, y - vy * e1, z - vz * e1, E, 2)[0] - 4 * d0) / e1
            k2 = (campo(x + ux * e2, y + uy * e2, z + uz * e2, E, 0)[0] + campo(x - ux * e2, y - uy * e2, z - uz * e2, E, 0)[0]
                  + campo(x + vx * e2, y + vy * e2, z + vz * e2, E, 0)[0] + campo(x - vx * e2, y - vy * e2, z - vz * e2, E, 0)[0] - 4 * campo(x, y, z, E, 0)[0]) / e2
            M = mt[m]
            me, ru = M[7], M[6]
            arista = suave(.12, 1.1, k1 * .55 + k2 * .75)
            rincon = suave(.1, 1.0, -(k1 * .55 + k2 * .75))
            # color: sombra, base y luz según el relieve, con variación a gran escala
            v = max(0.0, min(1.0, hh * .55 + hc * .45 + (fbm(x * 3 / L, y * 3 / L, z * 3 / L, 3, 91) - .5) * M[17]))
            ro, gr, bl = 0.0, 0.0, 0.0
            if v < .5:
                q = v * 2
                ro, gr, bl = _mez(M[8], M[11], q), _mez(M[9], M[12], q), _mez(M[10], M[13], q)
            else:
                q = v * 2 - 1
                ro, gr, bl = _mez(M[11], M[14], q), _mez(M[12], M[15], q), _mez(M[13], M[16], q)
            des = M[18]  # desgaste de aristas
            sucio = M[19]
            nd = fbm(x * 7 / L, y * 7 / L, z * 7 / L, 3, 33)
            q = min(1.0, arista * des * (.55 + .9 * nd))
            ro, gr, bl = _mez(ro, M[20], q), _mez(gr, M[21], q), _mez(bl, M[22], q)
            q = min(1.0, (rincon * .8 + (1 - am) * .65) * sucio * (.6 + .8 * nd))
            ro, gr, bl = _mez(ro, M[8] * .55, q), _mez(gr, M[9] * .55, q), _mez(bl, M[10] * .55, q)
            # luz pintada: cielo desde arriba y sombra de contacto teñida
            luz = (.42 + .58 * ao) * (.5 + .5 * am) * (.74 + .42 * cielo + .07 * ny)
            em = he * M[23]
            if M[24] > 0:
                em = max(em, M[24])
            luz = _mez(luz, 1.0, min(1.0, em))
            tr = _mez(.93, 1.0, luz)
            col[j, i, 0] = ro * luz * tr
            col[j, i, 1] = gr * luz * _mez(.95, 1.0, luz)
            col[j, i, 2] = bl * _mez(luz, 1.0, .06)
            if M[0] == 23:  # la llama conserva su degradado y late con él
                em *= .55 + .45 * v
            elif em > 0:
                q = min(1.0, em)
                col[j, i, 0], col[j, i, 1], col[j, i, 2] = _mez(col[j, i, 0], M[25], q), _mez(col[j, i, 1], M[26], q), _mez(col[j, i, 2], M[27], q)
            # normal en espacio tangente, con la misma interpolación que hará la tarjeta gráfica
            sg = b[0] * TG[ia, 3] + b[1] * TG[ib, 3] + b[2] * TG[ic, 3]
            q = tg[0] * g[0] + tg[1] * g[1] + tg[2] * g[2]
            tg[0], tg[1], tg[2] = tg[0] - g[0] * q, tg[1] - g[1] * q, tg[2] - g[2] * q
            l = math.sqrt(tg[0] ** 2 + tg[1] ** 2 + tg[2] ** 2) + 1e-12
            tg /= l
            s = 1.0 if sg >= 0 else -1.0
            bx, by, bz = (g[1] * tg[2] - g[2] * tg[1]) * s, (g[2] * tg[0] - g[0] * tg[2]) * s, (g[0] * tg[1] - g[1] * tg[0]) * s
            pak[j, i, 0] = nx * tg[0] + ny * tg[1] + nz * tg[2]
            pak[j, i, 1] = nx * bx + ny * by + nz * bz
            pak[j, i, 2] = max(.04, min(1.0, ru + (.5 - hh) * M[28] - arista * des * .15 + (1 - ao) * .12))
            pak[j, i, 3] = .5 + .5 * min(1.0, em) if em > .02 else .5 - .5 * me * (1 - .6 * min(1.0, (1 - am) * sucio))
    return col, pak


@njit(**J)
def dilata(C, A, n):
    """Extiende los bordes de las islas para que no aparezcan costuras."""
    h, w, c = C.shape
    ok = A >= 0
    for r in range(n):
        nv = ok.copy()
        for j in range(h):
            for i in range(w):
                if ok[j, i]:
                    continue
                k = 0
                for q in range(c):
                    C[j, i, q] = 0
                for dj in range(-1, 2):
                    for di in range(-1, 2):
                        a, b = j + dj, i + di
                        if 0 <= a < h and 0 <= b < w and ok[a, b]:
                            k += 1
                            for q in range(c):
                                C[j, i, q] += C[a, b, q]
                if k:
                    for q in range(c):
                        C[j, i, q] /= k
                    nv[j, i] = True
        ok = nv
    return ok


# ───────────────────────── malla → rejilla de distancias ─────────────────────────
@njit(**J)
def _cerca(px, py, pz, a, b, c):
    """Punto más cercano de un triángulo (coordenadas baricéntricas)."""
    abx, aby, abz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    acx, acy, acz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    apx, apy, apz = px - a[0], py - a[1], pz - a[2]
    d1, d2 = abx * apx + aby * apy + abz * apz, acx * apx + acy * apy + acz * apz
    if d1 <= 0 and d2 <= 0:
        return 1.0, 0.0, 0.0
    bpx, bpy, bpz = px - b[0], py - b[1], pz - b[2]
    d3, d4 = abx * bpx + aby * bpy + abz * bpz, acx * bpx + acy * bpy + acz * bpz
    if d3 >= 0 and d4 <= d3:
        return 0.0, 1.0, 0.0
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        v = d1 / (d1 - d3 + 1e-18)
        return 1 - v, v, 0.0
    cpx, cpy, cpz = px - c[0], py - c[1], pz - c[2]
    d5, d6 = abx * cpx + aby * cpy + abz * cpz, acx * cpx + acy * cpy + acz * cpz
    if d6 >= 0 and d5 <= d6:
        return 0.0, 0.0, 1.0
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        w = d2 / (d2 - d6 + 1e-18)
        return 1 - w, 0.0, w
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6) + 1e-18)
        return 0.0, 1 - w, w
    s = 1 / (va + vb + vc + 1e-18)
    return 1 - vb * s - vc * s, vb * s, vc * s


@njit(**J)
def rejilla(V, N, T, o, h, n, banda):
    """Distancia con signo a una malla (banda exacta y relleno por barrido)."""
    F = np.full((n[0], n[1], n[2]), 1e9, np.float32)
    for t in range(T.shape[0]):
        a, b, c = V[T[t, 0]], V[T[t, 1]], V[T[t, 2]]
        lo = [int(max(0, math.floor((min(a[q], b[q], c[q]) - o[q]) / h - banda))) for q in range(3)]
        hi = [int(min(n[q], math.ceil((max(a[q], b[q], c[q]) - o[q]) / h + banda) + 1)) for q in range(3)]
        for i in range(lo[0], hi[0]):
            for j in range(lo[1], hi[1]):
                for k in range(lo[2], hi[2]):
                    x, y, z = o[0] + i * h, o[1] + j * h, o[2] + k * h
                    u, v, w = _cerca(x, y, z, a, b, c)
                    dx = x - (u * a[0] + v * b[0] + w * c[0])
                    dy = y - (u * a[1] + v * b[1] + w * c[1])
                    dz = z - (u * a[2] + v * b[2] + w * c[2])
                    d = math.sqrt(dx * dx + dy * dy + dz * dz)
                    if d < abs(F[i, j, k]) - 1e-7:
                        A, B, C = N[T[t, 0]], N[T[t, 1]], N[T[t, 2]]
                        s = dx * (u * A[0] + v * B[0] + w * C[0]) + dy * (u * A[1] + v * B[1] + w * C[1]) + dz * (u * A[2] + v * B[2] + w * C[2])
                        F[i, j, k] = d if s >= 0 else -d
    # signo lejano por contagio desde el exterior y distancia por barridos
    lim = banda * h * .9
    fijo = np.abs(F) < lim
    ext = np.zeros((n[0], n[1], n[2]), np.bool_)
    pila = [(n[0] - 1, n[1] - 1, n[2] - 1)]  # esquina siempre libre: por encima del hombro o más allá de los dedos
    ext[n[0] - 1, n[1] - 1, n[2] - 1] = True
    while pila:
        i, j, k = pila.pop()
        for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            x, y, z = i + a, j + b, k + c
            if 0 <= x < n[0] and 0 <= y < n[1] and 0 <= z < n[2] and not ext[x, y, z] and not (fijo[x, y, z] and F[x, y, z] < h * .3):
                ext[x, y, z] = True
                pila.append((x, y, z))
    G = np.empty((n[0], n[1], n[2]), np.float32)
    for i in range(n[0]):
        for j in range(n[1]):
            for k in range(n[2]):
                G[i, j, k] = abs(F[i, j, k]) if fijo[i, j, k] else 1e6
    for s in range(8):
        ri = range(n[0]) if s & 1 else range(n[0] - 1, -1, -1)
        rj = range(n[1]) if s & 2 else range(n[1] - 1, -1, -1)
        rk = range(n[2]) if s & 4 else range(n[2] - 1, -1, -1)
        for i in ri:
            for j in rj:
                for k in rk:
                    if fijo[i, j, k]:
                        continue
                    a = min(G[i - 1, j, k] if i > 0 else 1e6, G[i + 1, j, k] if i + 1 < n[0] else 1e6)
                    b = min(G[i, j - 1, k] if j > 0 else 1e6, G[i, j + 1, k] if j + 1 < n[1] else 1e6)
                    c = min(G[i, j, k - 1] if k > 0 else 1e6, G[i, j, k + 1] if k + 1 < n[2] else 1e6)
                    if a > b:
                        a, b = b, a
                    if b > c:
                        b, c = c, b
                    if a > b:
                        a, b = b, a
                    d = a + h
                    if d > b:
                        d = (a + b + math.sqrt(max(0.0, 2 * h * h - (a - b) ** 2))) / 2
                        if d > c:
                            q = a + b + c
                            d = (q + math.sqrt(max(0.0, q * q - 3 * (a * a + b * b + c * c - h * h)))) / 3
                    if d < G[i, j, k]:
                        G[i, j, k] = d
    for i in range(n[0]):
        for j in range(n[1]):
            for k in range(n[2]):
                if fijo[i, j, k]:
                    if not ext[i, j, k] and F[i, j, k] > 0 and F[i, j, k] > h * .3:
                        G[i, j, k] = -G[i, j, k]
                    else:
                        G[i, j, k] = F[i, j, k]
                elif not ext[i, j, k]:
                    G[i, j, k] = -G[i, j, k]
    return G
