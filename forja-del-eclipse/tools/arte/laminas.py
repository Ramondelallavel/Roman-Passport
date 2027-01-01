#!/usr/bin/env python3
"""Reúne las fotos del estudio (client/herramientas/estudio.tscn) en láminas para la interfaz y
prepara la portada, el fondo, el mapa del mundo, las láminas de carga y los iconos de la aplicación. Las
ilustraciones (portada.py, mapa_mundo.py y client/herramientas/lugar.gd) están en fuentes/.
    python3 laminas.py [pintura de portada]
Escribe en salida/ui/ (láminas) y en client/ (iconos de la aplicación)."""
import glob, json, math, os, sys
import numpy as np
from PIL import Image, ImageFilter

AQ = os.path.dirname(os.path.abspath(__file__))
ES, UI, CL = AQ + "/salida/estudio/", AQ + "/salida/ui/", os.path.join(AQ, "..", "..", "client")


def lee(f, w, h=None):
    """Foto con alfa: deshace la mezcla con negro del borde y la reduce."""
    a = np.asarray(Image.open(f).convert("RGBA"), np.float32) / 255
    al = a[..., 3:]
    rgb = np.where(al > .004, a[..., :3] / np.maximum(al, .004), 0)
    pre = np.concatenate([np.clip(rgb, 0, 1) * al, al], -1)
    im = [Image.fromarray(pre[..., k], "F").resize((w, h or w), Image.LANCZOS) for k in range(4)]
    p = np.stack([np.asarray(i) for i in im], -1).clip(0, 1)
    al = p[..., 3:]
    rgb = np.where(al > .004, p[..., :3] / np.maximum(al, .004), 0).clip(0, 1)
    return np.concatenate([rgb, al], -1)


def sangra(a, n=3):
    """Extiende el color bajo lo transparente para que el filtrado no oscurezca los bordes."""
    rgb, al = a[..., :3].copy(), a[..., 3]
    lleno = al > .02
    for _ in range(n):
        s, c = np.zeros_like(rgb), np.zeros(al.shape, np.float32)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            m = np.roll(lleno, (dy, dx), (0, 1))
            s += np.roll(rgb, (dy, dx), (0, 1)) * m[..., None]
            c += m
        nuevo = (~lleno) & (c > 0)
        rgb[nuevo] = s[nuevo] / c[nuevo][:, None]
        lleno |= nuevo
    return np.concatenate([rgb, a[..., 3:]], -1)


def lamina(nombre, fotos, w, h=None, realce=1.0):
    h = h or w
    n = len(fotos)
    col = max(1, round(math.sqrt(n * (h + 4) / (w + 4))))
    fil = -(-n // col)
    W, H = -(-(col * (w + 4)) // 4) * 4, -(-(fil * (h + 4)) // 4) * 4
    o = np.zeros((H, W, 4), np.float32)
    j = {}
    for i, (k, f) in enumerate(fotos):
        a = lee(f, w, h) if isinstance(f, str) else f
        a = a.copy()
        a[..., :3] = np.clip(a[..., :3] * realce, 0, 1)
        x, y = i % col * (w + 4) + 2, i // col * (h + 4) + 2
        o[y:y + h, x:x + w] = sangra(a)
        j[k] = [x, y, w, h]
    Image.fromarray((o * 255 + .5).astype(np.uint8)).save(UI + nombre + ".png")
    json.dump(j, open(UI + nombre + ".json", "w"), separators=(",", ":"))
    print(nombre, n, (W, H))


def tono(a, m):
    a = a.copy()
    g = a[..., :3] @ np.array([.3, .59, .11], np.float32)
    a[..., :3] = np.clip(g[..., None] * np.array(m, np.float32), 0, 1)
    return a


# ─────────────────────────── iconos de la aplicación ───────────────────────────
def ruido(n, esc, sem):
    r = np.random.default_rng(sem)
    o = np.zeros((n, n), np.float32)
    amp = 1.0
    for k in range(5):
        q = max(2, int(esc * 2 ** k))
        g = Image.fromarray(r.random((q + 1, q + 1), np.float32), "F").resize((n, n), Image.BICUBIC)
        o += np.asarray(g) * amp
        amp *= .5
    return o / 1.94


def emblema(n, r=.30, fondo=True, cy=.5):
    """Eclipse con corona de fuego; `r` = radio del disco en partes del lado."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    dx, dy = x - .5, y - cy
    d = np.hypot(dx, dy)
    a = np.arctan2(dy, dx)
    nb = ruido(n, 5, 7)
    rayos = .5 + .5 * np.sin(a * 9 + nb * 5) * .5 + .25 * np.sin(a * 23 + nb * 9)
    halo = np.exp(-np.clip(d - r, 0, 1) / (.055 + .05 * rayos)) * (d > r * .9)
    anillo = np.exp(-((d - r) / .011) ** 2)
    c = np.zeros((n, n, 3), np.float32)
    if fondo:
        g = np.clip(1.15 - d * 1.35, 0, 1)
        c += np.array([.085, .045, .15]) * g[..., None] + np.array([.02, .012, .05])
        c += np.array([.16, .05, .22]) * (np.clip(nb - .42, 0, 1) * g * 1.6)[..., None]
    fuego = np.array([1.0, .47, .13]) * halo[..., None] * 1.15 + np.array([1.0, .78, .42]) * (halo ** 2.6)[..., None] * .7
    c = 1 - (1 - np.clip(c, 0, 1)) * (1 - np.clip(fuego, 0, 1))
    disco = np.clip((r - d) * n / 2, 0, 1)[..., None]
    c = c * (1 - disco) + np.array([.028, .016, .045]) * disco
    c = 1 - (1 - c) * (1 - np.clip(np.array([1.0, .86, .62]) * anillo[..., None], 0, 1))
    al = np.clip(np.maximum(halo * 1.4, np.maximum(disco[..., 0], anillo)), 0, 1)
    return c, al


def pega(c, al, f, lado, cx, cy, giro=0.0, luz=(1.0, .62, .25), sombra=True):
    n = c.shape[0]
    im = Image.fromarray((lee(f, lado) * 255).astype(np.uint8))
    if giro:
        im = im.rotate(giro, Image.BICUBIC, expand=True)
    cap = Image.new("RGBA", (n, n))
    cap.paste(im, (int(cx * n - im.width / 2), int(cy * n - im.height / 2)))
    a = np.asarray(cap, np.float32) / 255
    m = Image.fromarray((a[..., 3] * 255).astype(np.uint8))
    if sombra:
        s = np.asarray(m.filter(ImageFilter.GaussianBlur(n * .030)), np.float32) / 255
        c = c * (1 - .72 * s[..., None])
        hl = np.asarray(m.filter(ImageFilter.GaussianBlur(n * .012)), np.float32) / 255
        c = 1 - (1 - c) * (1 - np.clip(np.array(luz) * (hl * .55)[..., None], 0, 1))
        al = np.maximum(al, hl * .55)
    c = c * (1 - a[..., 3:]) + a[..., :3] * a[..., 3:]
    return c, np.maximum(al, a[..., 3])


def guarda(c, al, ruta, lado):
    x = np.concatenate([c, al[..., None]], -1) if al is not None else c
    Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)).resize((lado, lado), Image.LANCZOS).save(ruta)


# dónde está la cabeza en la carta de cada clase: centro (partes del ancho y del alto) y lado del recorte (partes del ancho)
BUSTO = {"barbaro": (.43, .215, .60), "caballero": (.43, .265, .60), "asesino": (.47, .265, .60), "mago": (.49, .235, .66), "cazador": (.46, .285, .58), "paladin": (.44, .31, .60),
         "nigromante": (.50, .255, .66), "druida": (.535, .295, .56), "forjarrunas": (.44, .255, .58), "segador": (.44, .225, .62)}


def iconos_app():
    N = 1024
    esp, mar = ES + "grandes/a_espada_8.png", ES + "grandes/a_gran_martillo_8.png"
    os.makedirs(CL + "/arte/app", exist_ok=True)
    # icono completo (ficha de la tienda, lanzadores antiguos)
    c, al = emblema(N, .315)
    c, al = pega(c, al, mar, int(N * .78), .50, .53, 90)
    c, al = pega(c, al, esp, int(N * .86), .50, .50)
    guarda(c, None, CL + "/icono.png", 512)
    guarda(c, None, UI + "../icono_1024.png", 1024)
    # icono adaptable: la zona visible es el círculo central de 66/108
    c, _ = emblema(N, .185)
    guarda(c, None, CL + "/arte/app/fondo.png", 432)
    c, al = np.zeros((N, N, 3), np.float32), np.zeros((N, N), np.float32)
    c, al = pega(c, al, mar, int(N * .43), .50, .515, 90, sombra=False)
    c, al = pega(c, al, esp, int(N * .48), .50, .50, sombra=False)
    guarda(c, al, CL + "/arte/app/frente.png", 432)
    guarda(np.ones_like(c), np.clip(al * 1.2, 0, 1), CL + "/arte/app/mono.png", 432)


def arranque(im):
    """Lo primero que se ve al abrir la aplicación, mientras carga: la portada con el mismo encuadre que le da portada.gd."""
    w, h = round(1280 * 1.035), round(720 * 1.035)
    a = im.resize((w, h), Image.LANCZOS)
    x, y = (w - 1280) // 2, round((h - 720) * .42)
    a = np.asarray(a.crop((x, y, x + 1280, y + 720)), np.float32) / 255
    v = (np.arange(720, dtype=np.float32) + .5) / 720
    o = np.where(v < .8, np.clip((v - .58) / .22, 0, 1) * .26, .26 + np.clip((v - .8) / .2, 0, 1) * .54)[:, None, None]
    a = a * (1 - o) + np.array([.01, .005, .02], np.float32) * o
    Image.fromarray((a.clip(0, 1) * 255 + .5).astype(np.uint8)).save(CL + "/arranque.png", optimize=True)   # el motor solo admite PNG aquí


def pinturas(f):
    im = Image.open(f).convert("RGB")
    arranque(im)
    im.resize((2048, 1152), Image.LANCZOS).save(UI + "portada.jpg", quality=95)
    # fondo de las pantallas: castillo y cielo, desenfocado y oscuro
    a = im.crop((0, 0, 2048, 1000)).resize((960, 540), Image.LANCZOS).filter(ImageFilter.GaussianBlur(9))
    x = np.asarray(a, np.float32) / 255
    y, u = np.mgrid[0:540, 0:960].astype(np.float32)
    v = 1 - .55 * np.clip(np.hypot((u / 960 - .5) * 1.25, (y / 540 - .45) * 1.35), 0, 1) ** 1.6
    x = (x * .34 + np.array([.018, .016, .038])) * v[..., None]
    x += (np.random.default_rng(3).random(x.shape[:2], np.float32)[..., None] - .5) / 180
    Image.fromarray((x.clip(0, 1) * 255 + .5).astype(np.uint8)).save(UI + "fondo.jpg", quality=95)


if __name__ == "__main__":
    O = sorted(glob.glob(ES + "objetos/*.png"))
    lamina("objetos", [(os.path.basename(f)[:-4], f) for f in O], 112)
    R = [(os.path.basename(f)[:-4], f) for f in sorted(glob.glob(ES + "retratos/*.png"))]
    C = sorted(glob.glob(ES + "clases/*.png"))
    for f in C:   # busto de cada clase, recortado de su carta
        a = Image.open(f)
        w = a.width
        x, y, l = BUSTO.get(os.path.basename(f)[2:-4], (.5, .28, .60))
        q = a.crop((int((x - l / 2) * w), int(y * a.height - l / 2 * w), int((x + l / 2) * w), int(y * a.height + l / 2 * w)))
        q.save("/tmp/_busto.png")
        R.append(("r_" + os.path.basename(f)[:-4], lee("/tmp/_busto.png", 160)))
    os.remove("/tmp/_busto.png")
    R.append(("r_x_reflejo", tono([a for k, a in R if k == "r_c_caballero"][0], (.62, .52, 1.25))))
    lamina("retratos", R, 160)
    lamina("clases", [(os.path.basename(f)[:-4], f) for f in C], 340, 510)
    iconos_app()
    F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fuentes")
    pinturas(sys.argv[1] if len(sys.argv) > 1 else F + "/portada.jpg")
    Image.open(F + "/mapa.jpg").convert("RGB").save(UI + "mundo.jpg", quality=95)
    for f in sorted(glob.glob(F + "/lugar_*.jpg")):   # láminas de carga (client/herramientas/lugar.tscn)
        Image.open(f).convert("RGB").save(UI + os.path.basename(f), quality=95)
