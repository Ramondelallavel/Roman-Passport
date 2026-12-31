#!/usr/bin/env python3
"""Logotipo del juego: letras de metal forjado sobre la corona de un eclipse.
    python3 logo.py <carpeta de letras de npm> [salida.png]
Usa Cinzel Decorative y Cinzel (licencia OFL). Escribe salida/ui/logo.png con transparencia."""
import io, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as nd
from fontTools.ttLib import TTFont

AQ = os.path.dirname(os.path.abspath(__file__))
E = 2                      # se dibuja al doble y se reduce
W, H = 1024 * E, 560 * E


def letra(raiz, familia, peso, tam):
    f = TTFont(f"{raiz}/node_modules/@fontsource/{familia}/files/{familia}-latin-{peso}-normal.woff2")
    f.flavor = None
    b = io.BytesIO()
    f.save(b)
    b.seek(0)
    return ImageFont.truetype(b, tam)


def texto(s, f, cx, base, sep=0.0):
    """Máscara de un texto centrado en cx con la línea base en `base` y separación extra entre letras."""
    an = [f.getlength(c) for c in s]
    t = sum(an) + sep * (len(s) - 1)
    im = Image.new("L", (W, H))
    d = ImageDraw.Draw(im)
    x = cx - t / 2
    for c, a in zip(s, an):
        d.text((x, base), c, 255, f, anchor="ls")
        x += a + sep
    return np.asarray(im, np.float32) / 255, t


def borroso(m, s):
    return nd.gaussian_filter(m, s)


def metal(m, y0, y1, claro, medio, hondo, bisel):
    """Relieve biselado con degradado de metal pulido."""
    y = np.mgrid[0:H, 0:W][0].astype(np.float32)
    t = np.clip((y - y0) / (y1 - y0), 0, 1)[..., None]
    claro, medio, hondo = (np.array(c, np.float32) for c in (claro, medio, hondo))
    # cielo claro arriba, horizonte oscuro a media altura y rebote cálido abajo
    g = np.where(t < .52, claro + (medio - claro) * (t / .52) ** 1.25, hondo + (medio * 1.08 - hondo) * (np.clip(t - .52, 0, 1) / .48) ** .8)
    d = nd.distance_transform_edt(m > .5)
    h = np.minimum(d / bisel, 1.0)
    h = borroso(np.sqrt(np.clip(1 - (1 - h) ** 2, 0, 1)), 1.6 * E)
    gy, gx = np.gradient(h * bisel)
    n = np.stack([-gx, -gy, np.ones_like(gx) * .62], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    l = np.array([-.48, -.74, .47], np.float32)
    dif = np.clip((n * l).sum(-1), 0, 1)
    esp = np.clip(2 * dif * n[..., 2] - l[2], 0, 1) ** 9
    r = np.random.default_rng(4)
    veta = borroso(r.random((H, W), np.float32), (1.0 * E, 7 * E))
    veta = (veta - veta.mean()) / veta.std() * .035
    c = g * (.42 + .92 * dif[..., None]) * (1 + veta[..., None]) + np.array([1.0, .93, .74]) * esp[..., None] * .75
    return np.clip(c, 0, 1.25)


def encima(o, al, c, m):
    """Mezcla c (sin premultiplicar) con cobertura m sobre la imagen premultiplicada."""
    m = m[..., None] if m.ndim == 2 else m
    return o * (1 - m) + c * m, al * (1 - m[..., 0]) + m[..., 0]


def principal(raiz, sal):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    o, al = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)
    # corona del eclipse tras las letras
    cx, cy, R = W / 2, 232 * E, 196 * E
    dx, dy = x - cx, y - cy
    d, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    r = np.random.default_rng(11)
    ang = nd.gaussian_filter1d(r.random(720, np.float32), 5, mode="wrap")
    ang = (ang - ang.min()) / (ang.max() - ang.min())
    ray = np.interp((a + np.pi) / (2 * np.pi) * 720, np.arange(721), np.append(ang, ang[0]))
    fuera = np.clip(d - R, 0, None)
    halo = np.exp(-fuera / ((16 + 46 * ray ** 2) * E)) * np.clip((d - R) / (1.5 * E) + .5, 0, 1)
    aro = np.exp(-((d - R) / (2.6 * E)) ** 2)
    fuego = np.array([1.0, .42, .10]) * halo[..., None] + np.array([1.0, .80, .45]) * (halo ** 3)[..., None] * .6 + np.array([1.0, .9, .7]) * aro[..., None]
    disco = np.clip((R - d) / (2 * E) + .5, 0, 1)
    o, al = encima(o, al, np.array([.022, .014, .040]), disco * .86)
    kh = np.clip(np.maximum(halo * .95, aro), 0, 1)
    o = o * (1 - kh[..., None]) + np.clip(fuego, 0, 1) * np.clip(kh, .0, 1)[..., None]
    al = al * (1 - kh) + kh

    dec = "cinzel-decorative"
    l1, a1 = texto("FORJA DEL", letra(raiz, dec, 900, 66 * E), cx, 128 * E, 7 * E)
    l2, a2 = texto("ECLIPSE", letra(raiz, dec, 900, 218 * E), cx, 316 * E, -3 * E)
    l3, a3 = texto("REINOS DE GUERRA", letra(raiz, "cinzel", 900, 48 * E), cx, 415 * E, 7 * E)
    # filetes a los lados de la primera línea
    im = Image.new("L", (W, H))
    p = ImageDraw.Draw(im)
    for s in (-1, 1):
        x0 = cx + s * (a1 / 2 + 24 * E)
        for q, w in ((0, 118), (9, 70)):
            p.polygon([(x0, (102 + q) * E), (x0 + s * w * E, (103.2 + q) * E), (x0, (105.4 + q) * E)], fill=255)
        p.regular_polygon((x0 - s * 8 * E, 106 * E, 7 * E), 4, 0, fill=255)
    l1 = np.maximum(l1, np.asarray(im, np.float32) / 255)
    # cinta oscura bajo el subtítulo
    q = np.clip(1 - np.abs(dx) / (a3 / 2 + 96 * E), 0, 1)
    cin = np.clip(q * 5, 0, 1) * np.clip((29 * E - np.abs(y - 398 * E)) / (2 * E), 0, 1)
    o, al = encima(o, al, np.array([.20, .035, .045]), cin * .94)
    fil = np.clip(q * 5, 0, 1) * (np.exp(-((np.abs(y - 398 * E) - 25 * E) / (1.3 * E)) ** 2))
    o, al = encima(o, al, np.array([.95, .66, .28]), np.clip(fil, 0, 1))

    todo = np.maximum(np.maximum(l1, l2), l3 * .9)
    som = np.clip(borroso(np.roll(todo, 7 * E, 0), 9 * E) * 1.7, 0, 1)
    o, al = encima(o, al, np.array([.01, .005, .015]), som * .85)
    luz = np.clip(borroso(l2, 13 * E) * 1.25, 0, 1)
    o = 1 - (1 - o) * (1 - np.array([1.0, .40, .10]) * luz[..., None] * .42)
    al = np.maximum(al, luz * .55)
    for m, y0, y1, gros, pal, bis in (
            (l1, 80, 130, 4.5, ((1.0, .96, .86), (.86, .74, .58), (.42, .30, .22)), 5),
            (l2, 158, 322, 7.0, ((1.0, .93, .62), (.98, .66, .20), (.46, .15, .04)), 13),
            (l3, 380, 417, 3.0, ((1.0, .95, .80), (.96, .76, .42), (.62, .38, .16)), 4)):
        ext = nd.distance_transform_edt(m < .5)
        bor = np.clip((gros * E - ext) / E + .5, 0, 1)
        o, al = encima(o, al, np.array([.055, .018, .012]), bor)
        fino = np.clip((1.6 * E - ext) / E + .5, 0, 1)
        o, al = encima(o, al, np.array([.98, .80, .46]) * .55, fino * .9)
        o, al = encima(o, al, np.clip(metal(m, y0 * E, y1 * E, *pal, bis * E), 0, 1), m)
    # destello en la «C»
    for px, py, t in ((W * .335, 188 * E, 30 * E), (W * .742, 180 * E, 20 * E)):
        k = np.exp(-np.abs(x - px) / (t * .10)) * np.exp(-np.abs(y - py) / t) + np.exp(-np.abs(y - py) / (t * .10)) * np.exp(-np.abs(x - px) / t)
        k = np.clip(k * .9, 0, 1)
        o = 1 - (1 - o) * (1 - np.array([1.0, .95, .82]) * k[..., None])
        al = np.maximum(al, k)
    pre = np.concatenate([np.clip(o, 0, 1), np.clip(al, 0, 1)[..., None]], -1)
    pre = np.stack([np.asarray(Image.fromarray(pre[..., k].astype(np.float32), "F").resize((W // E, H // E), Image.LANCZOS)) for k in range(4)], -1).clip(0, 1)
    A = pre[..., 3:]
    rgb = np.where(A > .003, pre[..., :3] / np.maximum(A, .003), 0).clip(0, 1)
    f = Image.fromarray((np.concatenate([rgb, A], -1) * 255 + .5).astype(np.uint8))
    caja = f.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox()
    x0, y0, x1, y1 = caja
    x0, y0 = x0 // 4 * 4, y0 // 4 * 4
    x1, y1 = min(W // E, -(-x1 // 4) * 4), min(H // E, -(-y1 // 4) * 4)
    f.crop((x0, y0, x1, y1)).save(sal)
    print("logotipo", f.crop((x0, y0, x1, y1)).size)


if __name__ == "__main__":
    principal(sys.argv[1] if len(sys.argv) > 1 else "/opt/forja/fonts", sys.argv[2] if len(sys.argv) > 2 else AQ + "/salida/ui/logo.png")
