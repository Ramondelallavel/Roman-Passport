"""Portada del juego: la Forja bajo el eclipse y los seis héroes iniciales. Todo sale de modelos y código propios.
  python3 portada.py [--ancho 2048] [--muestras 96] [--solo cielo|fondo|heroes|monta] [--poses carpeta]
Antes: posa.sh (client/herramientas/posa.tscn) con fuentes/poses_portada.json."""
import argparse, math, os
import numpy as np
import lienzo as L
from lienzo import ss, ruido, hexa

ap = argparse.ArgumentParser()
ap.add_argument('--ancho', type=int, default=2048)
ap.add_argument('--muestras', type=int, default=96)
ap.add_argument('--solo', default='')
ap.add_argument('--poses', default=L.SAL + '/portada/poses')
ap.add_argument('--tmp', default=L.SAL + '/portada')
ap.add_argument('--sal', default=L.AQUI + '/fuentes/portada.jpg')
A = ap.parse_args()
W, H = A.ancho, A.ancho * 9 // 16
os.makedirs(A.tmp, exist_ok=True)
FOV, CAB = 34., 6.                      # campo horizontal y cabeceo de la cámara (grados)
TX = math.tan(math.radians(FOV / 2)); TY = TX * 9 / 16
EX, EY, ER = .172, .125, .0375          # eclipse: centro y radio (partes del ancho para el radio)
HOR = .5 + math.tan(math.radians(CAB)) / (2 * TY)


def cielo():
    """Cielo pintado: nubes deformadas por ruido, iluminadas desde el eclipse."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = (xx / W - EX), (yy / W - EY * 9 / 16)
    d = np.hypot(u, v)
    y = yy / H
    # fondo: añil arriba, violeta y rescoldo hacia el horizonte
    c = hexa('#0d0b20') + (hexa('#2b2350') - hexa('#0d0b20')) * ss(0, .75, y)[..., None]
    c = c + (hexa('#743f5c') - c) * (ss(.45, .86, y) * .70)[..., None]
    c = c + hexa('#ff6a2e') * (.55 * np.exp(-d / .085) + .22 * np.exp(-d / .26))[..., None]
    c = c + hexa('#ff9ab0') * (.10 * np.exp(-((y - .74) / .10) ** 2) * ss(.35, .95, xx / W))[..., None]
    # nubes en tres pisos, estiradas hacia el horizonte
    for k, (esc, sem, cub, al, luz) in enumerate(((3.2, 11, .02, .75, 1.0), (5.5, 47, .05, .8, 1.2), (10., 83, .10, .6, 1.0))):
        est = (1., 2.1 + k * .5)
        a = ruido(H, W, esc * .6, sem + 5, 4, .5, estira=est); b = ruido(H, W, esc * .6, sem + 9, 4, .5, 7.3, 2.1, estira=est)
        # la pincelada gira alrededor del eclipse
        t = np.arctan2(v, u); giro = .9 * np.exp(-d / .22)
        n = ruido(H, W, esc, sem, 7, .54, wx=1.5 * a + giro * np.cos(t * 2 + d * 20), wy=1.5 * b + giro * np.sin(t * 2 + d * 20), estira=est)
        den = ss(cub - .16, cub + .34, n)
        # luz: lo que hay entre la nube y el sol, mirando un poco hacia él
        s = np.zeros_like(n)
        for q in (6, 14, 30):
            dx, dy = -u / (d + 1e-3) * q * W / 2048, -v / (d + 1e-3) * q * W / 2048
            ix, iy = np.clip(xx + dx, 0, W - 1).astype(int), np.clip(yy + dy, 0, H - 1).astype(int)
            s += np.clip(den - den[iy, ix], -1, 1) / 3
        cerca = .16 + 2.2 * np.exp(-d / .12) + .80 * np.exp(-d / .32)
        calor = ss(.75, .05, d)[..., None]
        borde = hexa('#a77fd6') * (1 - calor) + hexa('#ff8a4a') * calor
        som = hexa('#151128') * (1 - .5 * ss(.3, .9, y))[..., None] + hexa('#5a3350') * (.45 * ss(.4, .9, y))[..., None]
        nube = som * (.75 + .5 * ruido(H, W, esc * 2.5, sem + 21, 4)[..., None]) + borde * (np.clip(s, 0, 1) * 2.1 * cerca * luz)[..., None] + borde * (.055 * cerca)[..., None]
        o = (den * al * (1 - .55 * np.exp(-(d / .055) ** 2)) * (1 - .45 * ss(.45, .80, xx / W) * ss(.75, .45, y)))[..., None]
        c = c * (1 - o) + nube * o
    # estrellas en los claros de arriba
    al = np.random.default_rng(4)
    e = np.zeros((H, W), np.float32)
    for _ in range(420):
        x, yq = al.random() * W, al.random() ** 1.5 * H * .6
        e[int(yq), int(x)] += .4 + 2.5 * al.random() ** 5
    e = L.borra(e, .55 * W / 2048 + .2) * 2.2
    c = c + (e * np.clip(1 - (c @ np.array([.3, .59, .11])) * 14, 0, 1))[..., None] * hexa('#cfd6ff')
    # corona y disco
    t = np.arctan2(v, u)
    r = d / ER
    pel = .55 + .45 * np.interp(t, np.linspace(-np.pi, np.pi, 721), np.convolve(np.r_[np.random.default_rng(8).random(720), 0], np.ones(9) / 9, 'same') * 2 - .5)
    hilo = ruido(H, W, 1., 77, 5, .6, wx=t * 5.5, wy=np.log(r + .2) * .55) * .5 + .5
    cor = np.where(r > .97, np.exp(-(r - 1) * 1.55) * (.35 + 1.25 * hilo ** 2 * pel) + np.exp(-(r - 1) * 9) * 1.6, 0)
    c = c + hexa('#ff7d3c') * (cor * 2.1)[..., None] + hexa('#ffe0b0') * (np.where(r > .97, np.exp(-np.abs(r - 1) * 34), 0) * 5)[..., None]
    di = ss(1.012, .985, r)[..., None]
    c = c * (1 - di) + (hexa('#05040a') + hexa('#3a1420') * (.35 * ss(.55, 1., r))[..., None]) * di
    # anillo de diamante
    b = np.hypot(u - ER * math.cos(-2.3 + np.pi), v - ER * math.sin(-2.3 + np.pi)) / ER
    c = c + hexa('#fff0d0') * (np.exp(-(b / .07) ** 2) * 9 + .35 / (1 + (b / .10) ** 2))[..., None]
    return c.astype(np.float32)


def cresta(h, w, esc, sem, oct_=7, x0=0., y0=0.):
    """Ruido de crestas con erosión: montañas."""
    s, f, peso, amp, t = np.zeros((h, w), np.float32), esc, np.ones((h, w), np.float32), 1., 0.
    wx, wy = ruido(h, w, esc * .8, sem + 300, 3) * .6, ruido(h, w, esc * .8, sem + 301, 3) * .6
    for k in range(oct_):
        n = 1 - np.abs(ruido(h, w, f, sem + k * 17, 1, x0=x0 * f / esc, y0=y0 * f / esc, wx=wx * f / esc * .5, wy=wy * f / esc * .5)) * 1.5
        n = np.clip(n, 0, 1) ** 2 * peso
        s += n * amp; t += amp
        peso = np.clip(n * 1.7, 0, 1); amp *= .5; f *= 2.05
    return s / t


CAS = np.array([-84., 420.]); ZC = 55.   # fortaleza
SOL = np.array([(EX - .5) * 2 * TX, 1., (HOR - EY) * 2 * TY])


def suelo_medio(X, Y):
    h, w = X.shape
    n1, n2 = ruido(h, w, 9, 501, 6, .55), ruido(h, w, 26, 502, 5, .6)
    cr = cresta(h, w, 5, 503)
    # costillas y fisuras: en un mapa de alturas, lo que mueve el borde sale vertical en la pared
    c1, c2, c3 = cresta(h, w, 17, 504, 4), cresta(h, w, 44, 505, 4), ruido(h, w, 120, 506, 3)
    z = -26 + 30 * cr + 10 * n1 + 2.5 * c2
    for cx, cy, top, r0, r1 in ((CAS[0], CAS[1], ZC, 31, 50), (-22, 398, 33, 13, 26), (-137, 392, 36, 17, 32), (-52, 366, 12, 12, 30), (142, 520, 34, 24, 46), (60, 560, 10, 20, 60)):
        k = min(1., r0 / 24)
        d = np.hypot(X - cx, (Y - cy) * 1.0) + (n1 * 15 + n2 * 6 - c1 * 15 - c2 * 7.5 + c3 * 2.2 + 9) * k
        g = ss(r1, r0, d)
        # cornisas: la caída va a escalones desiguales
        e = g * 4 + n2 * .6 + c2 * .5; e = (np.floor(e) + ss(.45, .70, e - np.floor(e))) / 4
        g = np.clip(.45 * g + .55 * e, 0, 1)
        z = np.maximum(z, z * (1 - g) + (top + n1 * 2.2 * (g > .97) + (c2 - .35) * 7 * ss(r0 * .72, r0 * 1.0, np.hypot(X - cx, Y - cy))) * g)
    return z


def fortaleza(mp, mv):
    o = L.Obra(3)
    x, y = CAS
    t = lambda dx, dy, r, h, **k: o.torre((x + dx, y + dy, ZC - 2.5), r, h, **k)
    # las dos torres gemelas partidas: entre ellas arde la forja
    t(-5.4, 0, 3.5, 34, rota=.30, ventanas=4); t(6.2, .5, 3.7, 29, rota=.42, ventanas=4)
    o.caja((x - 5.4, y - 3.4, ZC), (2.2, 2.2, 22), 8, .4); o.caja((x + 6.2, y - 3.6, ZC), (2.2, 2.2, 18), -6, .4)
    o.caja((x - 9.6, y, ZC), (2.0, 2.4, 20), 0, .35); o.caja((x + 10.6, y, ZC), (2.0, 2.4, 16), 0, .35)
    t(-15.5, 3, 2.3, 21, aguja=11); t(16.5, 2, 2.4, 19, aguja=12); t(-22, -2, 1.9, 14, aguja=9); t(23.5, -1, 1.8, 12, aguja=9)
    t(-11, 7, 1.5, 27, aguja=10, ventanas=2); t(12.5, 7, 1.4, 25, aguja=9, ventanas=2); t(0.3, 10, 2.0, 25, aguja=13, ventanas=2)
    t(-28, 3, 1.4, 9, aguja=7, ventanas=1); t(29.5, 3, 1.5, 8, aguja=6, ventanas=1); t(-19, 9, 1.2, 17, aguja=8, ventanas=1); t(20, 9, 1.2, 16, aguja=8, ventanas=1)
    o.muro((x - 29, y - 7), (x - 9, y - 11), ZC - 4, 9, 1.8); o.muro((x + 9, y - 11), (x + 30, y - 6), ZC - 4, 8.5, 1.8); o.muro((x - 9, y - 11), (x + 9, y - 11), ZC - 4, 7, 1.8)
    for k in (-9, 9):
        o.torre((x + k, y - 11, ZC - 5), 1.7, 13, aguja=6, ventanas=2)
    o.torre((x - 30, y - 7, ZC - 5), 1.8, 12, aguja=6, ventanas=1); o.torre((x + 31, y - 6, ZC - 6), 1.8, 12, aguja=7, ventanas=1)
    o.caja((x, y + 4, ZC - 2), (24, 12, 11)); o.caja((x, y + 4, ZC + 9), (20, 9, 6), 0, .25)
    # puente al espolón de la derecha, con su torre, y ruinas del otro lado
    o.puente((x + 36, y - 9), (-30, 398), ZC - 15, 40, 3.2, 6)
    o.torre((-23, 398, 31), 2.5, 15, aguja=8, ventanas=3); o.torre((-15, 400, 30), 1.5, 9, rota=.5, ventanas=1); o.muro((-30, 393), (-16, 393), 30, 6, 1.4)
    o.torre((-139, 392, 34), 2.4, 14, aguja=9, ventanas=3); o.torre((-131, 390, 33), 1.6, 9, rota=.5, ventanas=1); o.torre((-147, 395, 33), 1.5, 11, aguja=6, ventanas=1); o.muro((-146, 388), (-130, 387), 32, 6, 1.4)
    o.torre((-54, 366, 9), 1.8, 10, rota=.45, ventanas=2); o.muro((-62, 364), (-47, 363), 8, 5, 1.2); o.torre((-46, 365, 9), 1.3, 7, aguja=5, ventanas=1)
    # fortaleza lejana de la derecha
    for dx, r, h, a in ((-9, 2.6, 17, 10), (0, 3.2, 26, 13), (9, 2.4, 15, 0), (16, 1.9, 11, 8), (-16, 1.7, 9, 0)):
        o.torre((142 + dx, 520 + abs(dx) * .3, 32), r, h, aguja=a, rota=0 if a else .5, ventanas=3)
    o.muro((124, 512), (161, 512), 31, 8, 2)
    return o.levanta(mp, mv)


def fondo():
    import bpy
    s = L.nueva(W, H, A.muestras, True, 4)
    bg = s.world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (*hexa('#4b4590'), 1); bg.inputs[1].default_value = .30
    L.camara(s, (0, 0, 0), (0, 100, 100 * math.tan(math.radians(CAB))), FOV).data.clip_end = 9000
    roca = L.material_roca(hexa('#655c6b') * .85, hexa('#1b1823'), .16, 1., estira=.35, marca='lava', fuerza=6.5)
    X, Y = np.meshgrid(np.linspace(-235, 235, int(W * .55) + 200), np.linspace(300, 640, int(W * .42) + 150))
    Z = suelo_medio(X.astype(np.float32), Y.astype(np.float32))
    # coladas: caen por la pared siguiendo un cauce que serpentea
    M = np.zeros_like(Z); hh, ww = Z.shape
    se = ruido(hh, ww, 30, 611, 4); sf = ruido(hh, ww, 70, 612, 4)
    for x0, an, y0, hondo in ((CAS[0] + .5, 2.0, CAS[1] - 8, 62), (CAS[0] - 19, .8, CAS[1] - 4, 62), (CAS[0] + 21, 1.1, CAS[1] - 4, 60), (-20, .9, 396, 46), (-140, .8, 390, 46)):
        xc = x0 + se * 9 + 2.2 * np.sin(Y * .09 + x0)
        a = an * (1 + .9 * sf) * (1 + .7 * ss(y0, y0 - 45, Y))
        m = np.clip(1.15 - np.abs(X - xc) / np.maximum(a, .2) * .62, 0, 1) * (Y < y0) * ss(y0 - hondo - 18, y0 - hondo, Y)
        M = np.maximum(M, m)
    M = np.maximum(M, ss(-17, -24, Z) * (.55 + .5 * sf))     # el fondo del valle arde
    L.rejilla(X, Y, Z - .35 * M, roca, marca=M)
    # sierras lejanas
    lej = L.material_roca(hexa('#6a6280'), hexa('#262236'), .02, 1., nieve=.42, col_nieve=hexa('#c9c4f0'))
    X2, Y2 = np.meshgrid(np.linspace(-1500, 1500, int(W * .5) + 200), np.linspace(700, 2900, int(W * .3) + 150))
    c = cresta(*X2.shape, 9, 611, 8)
    f = (Y2 - 700) / 2200
    alto = 70 + 330 * ss(.05, .9, f) * (.50 + .50 * ss(.25, -.25, X2 / 1500))
    L.rejilla(X2, Y2, -40 + c * alto * (1 + .5 * ruido(*X2.shape, 5, 640, 3)), lej, 'sierra')
    fortaleza(L.material_roca(hexa('#6a6070') * .75, hexa('#2b2632'), .35, .7), L.material_luz((1, .42, .12), 13))
    # la forja: resplandor entre las torres y coladas por el cortado
    lava = L.material_luz((1, .30, .06), 22)
    x, y = CAS
    for px, py, pz, e, r in ((x + .4, y - 2, ZC + 16, 2.2e5, 2.), (x + .4, y - 9, ZC + 6, 1.2e5, 2.), (x + .4, y - 46, 10, .7e5, 5), (-50, 356, -6, .8e5, 8), (-124, 366, -6, .7e5, 8), (20, 420, -8, 1.2e5, 10), (-5, 350, -14, 1.0e5, 10)):
        L.foco('POINT', (px, py, pz), (px, py, 0), (1, .30, .07), e, r)
    o = L.Obra(9)
    o.torno((x + .4, y + .5, ZC + 1), [(1.5, 0), (1.25, 12), (1.0, 24), (.55, 31)], 9)
    o.levanta(lava)
    if os.path.exists(A.poses + '/dragon.json'):
        L.figura(A.poses + '/dragon', ((.425 - .5) * 2 * TX * 300, 300, (HOR - .245) * 2 * TY * 300), -58, 2.3, brillo=6.).rotation_euler.x = math.radians(-14)
    L.foco('SUN', tuple(SOL * 100), (0, 0, 0), hexa('#ff8a4c'), 5.5, .06)
    L.foco('SUN', (160, -60, 110), (0, 0, 0), hexa('#8d8cff'), 1.3, .3)
    a = L.pinta(s, A.tmp + '/fondo.exr')
    d = L.distancia(s, A.tmp + '/fondo_d.exr')
    np.savez(A.tmp + '/fondo.npz', a=a.astype(np.float16), d=np.minimum(d, 6e4).astype(np.float32))


def niebla(c, a, d):
    """Funde el fondo con niebla por distancia y altura."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vx, vz = (xx / W - .5) * 2 * TX, (HOR - yy / H) * 2 * TY
    z = vz * d
    e = np.hypot(xx / W - EX, yy / W - EY * 9 / 16)
    calor = np.exp(-e / .24)[..., None]
    col = hexa('#3d3468') * .95 * (1 - calor) + hexa('#c4593a') * .9 * calor
    col = col + hexa('#8d4d62') * (.35 * ss(.5, .85, yy / H))[..., None]
    n1 = ruido(H, W, 5, 901, 6, .55, estira=(1, 2.4), wx=ruido(H, W, 3, 905, 3), wy=ruido(H, W, 3, 906, 3))
    n2 = ruido(H, W, 11, 902, 6, .55, estira=(1, 2.2), wx=ruido(H, W, 5, 907, 3))
    den = np.where(np.isfinite(d) & (d < 5e4), 1, 0)
    f = 1 - np.exp(-(np.maximum(d - 330, 0) / 1500) * (1 + .5 * n1) - .42 * ss(660, 760, d))
    bajo = np.exp(-np.maximum(z + 12 + 26 * n1, 0) / 13) * (1.15 + .8 * n2)
    f = np.clip(1 - (1 - f) * np.exp(-np.clip(bajo, 0, 4) * .95), 0, 1)[..., None] * den[..., None]
    r = a[..., :3] * (1 - f) + col * f * a[..., 3:4] * .55
    return r + c * (1 - a[..., 3:4])


# ───────────────────────── los héroes ─────────────────────────
# nombre, x, fondo, suelo, giro (grados, + = mira a la derecha), escala
GRUPO = (('asesino', -1.98, -.95, -.10, 26, 1.0), ('barbaro', -1.22, -.05, .0, -14, 1.06), ('cazadora', -.16, .80, .22, -34, 1.02),
         ('maga', .74, .85, .36, 4, 1.05), ('caballero', 1.62, -.35, .0, -4, 1.05), ('paladina', 2.52, .30, .12, -22, 1.04))


def repisa(X, Y):
    """Peñasco volcánico donde posan: plano bajo los pies y roto hacia la cámara."""
    h, w = X.shape
    n1, n2, c1 = ruido(h, w, 6, 701, 5, .55), ruido(h, w, 22, 702, 5, .6), cresta(h, w, 9, 703, 5)
    z = -.05 + .10 * n1 + .05 * n2
    borde = -1.35 + .55 * n1 + .25 * n2 + .5 * ss(1.2, 3.2, np.abs(X - .2)) * 0
    cae = ss(borde, borde - 1.7, Y)
    z = z - cae * (1.55 + .9 * c1) + .55 * c1 * cae * (1 - cae) * 3
    # dientes de roca a los lados y entre los pies
    z = z + ss(2.9, 4.2, np.abs(X - .15)) * (.25 + .75 * c1) * ss(1.5, -.5, Y)
    z = z + .22 * np.clip(c1 - .38, 0, 1) * 2
    for _, px, py, pz, _, _ in GRUPO:
        k = np.exp(-(((X - px) / .46) ** 2 + ((Y - py) / .40) ** 2) ** 2)
        z = z * (1 - k) + (pz + .02 * n2) * k
    return z


def heroes():
    s = L.nueva(W, H, A.muestras, True, 4)
    bg = s.world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (*hexa('#5a53a0'), 1); bg.inputs[1].default_value = .30
    D = 10.1
    cam = L.camara(s, (.34, -D, .80), (.34, 0, .80 + D * math.tan(math.radians(CAB))), FOV)
    cam.data.shift_y = -.020
    roca = L.material_roca(hexa('#4a4150') * .7, hexa('#14111a'), 1.15, 1., grietas=.55, fuerza=10, lava=(1, .22, .03))
    X, Y = np.meshgrid(np.linspace(-5.2, 5.6, int(W * .55) + 100), np.linspace(-5.2, 3.2, int(W * .38) + 80))
    L.rejilla(X, Y, repisa(X.astype(np.float32), Y.astype(np.float32)), roca)
    for c, n, px, py, pz, g, e in (('dragon', 'risco_b', -3.5, -.3, -.5, 20, .42), ('dragon', 'risco_b', 3.75, -.6, -.5, 140, .40), ('dragon', 'roca_a', -2.9, -1.75, -.75, 60, .5), ('dragon', 'roca_a', 3.1, -1.5, -.7, 200, .48), ('dragon', 'roca_a', .1, -1.75, -.85, 120, .42)):
        L.pieza(c, n, (px, py, pz), g, e, tono=.35)
    for n, x, y, z, g, e in GRUPO:
        L.figura(f'{A.poses}/{n}', (x, y, z), g, e, brillo=5., viento=(.16, -.02) if n in ('maga', 'paladina') else None)
    # contraluz del eclipse, relleno frío de frente y reflejo de la lava
    L.foco('SUN', (-7, 8, 6.5), (0, 0, 1), hexa('#ff7f3a'), 9., .035)
    L.foco('SUN', (8, 7, 5), (0, 0, 1), hexa('#a78cff'), 3.2, .06)
    L.foco('AREA', (-3.2, -6.5, 4.6), (.2, 0, 1.3), hexa('#ffe2c8'), 520, 2.2)
    L.foco('AREA', (5.5, -6, 3.2), (.6, 0, 1.2), hexa('#8fa4ff'), 210, 3.)
    L.foco('AREA', (.3, -3.4, -1.6), (.3, .2, 1.1), hexa('#ff5a1e'), 70, 2.5)
    a = L.pinta(s, A.tmp + '/heroes.exr')
    d = L.distancia(s, A.tmp + '/heroes_d.exr')
    np.savez(A.tmp + '/heroes.npz', a=a.astype(np.float16), d=np.minimum(d, 6e4).astype(np.float32))


def monta():
    """Une cielo, paisaje y héroes, y le da el acabado de pintura."""
    c = np.load(A.tmp + '/paisaje.npy').astype(np.float32)
    q = np.load(A.tmp + '/heroes.npz'); a = q['a'].astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = EX, EY
    u, v = xx / W - EX, yy / W - EY * 9 / 16
    d = np.hypot(u, v)
    # haz de la forja hacia el eclipse
    bx = (CAS[0] + .4) / CAS[1] / (2 * TX) + .5
    haz = np.exp(-np.abs(xx / W - bx) / (.0035 + .004 * ss(.35, .05, yy / H))) * ss(EY + .02, EY + .09, yy / H) * ss(.42, .30, yy / H)
    c = c + hexa('#ff9a4a') * (haz * .9)[..., None]
    # rayos entre las nubes
    br = np.clip(c - .28, 0, 2.5) * np.exp(-d / .16)[..., None]
    c = c + L.rayos(br, cx, cy, .86, 56, .975) * .85
    # bruma detrás de los héroes
    n = ruido(H, W, 4, 931, 6, .55, estira=(1, 2.2), wx=ruido(H, W, 3, 935, 3)) * .5 + .5
    b = ss(.55, .95, yy / H) * (.25 + .9 * n)
    c = c * (1 - .55 * np.clip(b, 0, 1))[..., None] + (hexa('#7d4a63') * .32 + hexa('#ff6a2a') * (.16 * ss(.7, 1., yy / H))[..., None]) * np.clip(b, 0, 1)[..., None]
    c = c + L.pavesas(H, W, 240, 5, hexa('#ff7a2e'), 2.0, (0, .25, 1, 1), (.4, 1.3), 1.)
    a = a.copy(); a[..., :3] *= 1.22                                                     # un punto más de luz en las figuras
    c = L.sobre(c, a)
    # brasas y humo por delante
    n2 = ruido(H, W, 5, 941, 6, .55, estira=(1, 2.), wx=ruido(H, W, 4, 945, 3)) * .5 + .5
    b2 = ss(.86, 1.02, yy / H + .05 * (n2 - .5)) * n2
    c = c * (1 - .5 * b2)[..., None] + hexa('#3b2036') * (.28 * b2)[..., None]
    c = c + L.pavesas(H, W, 90, 15, hexa('#ff6a22'), 4., (0, .40, 1, 1.), (.6, 2.3), 1.3)
    c = L.resplandor(c, .85, .75)
    di = ss(1.0, .965, d / ER)[..., None] * (1 - a[..., 3:4])
    c = c * (1 - di) + hexa('#07050c') * di
    # viñeta y zona tranquila para el rótulo
    vi = 1 - .42 * ss(.42, .78, np.hypot((xx / W - .48) * 1.0, (yy / H - .52) * .78))
    vi *= 1 - .30 * np.exp(-(((xx / W - .76) / .24) ** 2 + ((yy / H - .20) / .20) ** 2))
    c = tono(c * vi[..., None]).astype(np.float32)
    g = np.clip(L.srgb(c), 0, 1).astype(np.float32)
    k = W / 2048
    p = L.kuwahara(g, max(2, round(4 * k)), 6.)
    # las figuras conservan más detalle que el fondo
    m = (L.borra(a[..., 3], 2 * k) * .95)[..., None]
    p2 = L.kuwahara(g, max(2, round(2 * k)), 5.)
    g = p * (1 - m) + (p2 * .45 + g * .55) * m
    g = g + (g - L.borra(g, 1.6 * k)) * (.45 + .30 * m) + (g - L.borra(g, 14 * k)) * .16
    g = np.clip(g, 0, 1); g = g * .72 + g * g * (3 - 2 * g) * .28                      # contraste
    lu = (g @ np.array([.3, .59, .11], np.float32))[..., None]; g = lu + (g - lu) * 1.10
    g = g + np.random.default_rng(1).normal(0, .006, (H, W, 1)).astype(np.float32)
    from PIL import Image
    Image.fromarray((np.clip(g, 0, 1) * 255 + .5).astype(np.uint8)).save(A.sal, quality=94, subsampling=0)


def tono(c):
    """Mismo revelado para todo."""
    return L.pelicula(np.maximum(c, 0) * 1.18)


if __name__ == '__main__':
    import time
    t = time.time()
    if A.solo in ('', 'cielo', 'fondo'):
        c = cielo(); np.save(A.tmp + '/cielo.npy', c.astype(np.float16))
        L.guarda(tono(c), A.tmp + '/cielo.jpg'); print('cielo', round(time.time() - t, 1), flush=True)
    if A.solo in ('', 'fondo'):
        fondo(); print('fondo', round(time.time() - t, 1), flush=True)
    if A.solo in ('', 'fondo', 'niebla'):
        q = np.load(A.tmp + '/fondo.npz'); c = np.load(A.tmp + '/cielo.npy').astype(np.float32)
        b = niebla(c, q['a'].astype(np.float32), q['d'])
        np.save(A.tmp + '/paisaje.npy', b.astype(np.float16))
        L.guarda(tono(L.resplandor(b)), A.tmp + '/paisaje.jpg'); print('paisaje', round(time.time() - t, 1), flush=True)
    if A.solo in ('', 'heroes'):
        heroes(); print('heroes', round(time.time() - t, 1), flush=True)
    if A.solo in ('', 'heroes', 'niebla', 'monta', 'fondo', 'cielo'):
        if os.path.exists(A.tmp + '/heroes.npz'):
            monta(); print('montaje', round(time.time() - t, 1), flush=True)
