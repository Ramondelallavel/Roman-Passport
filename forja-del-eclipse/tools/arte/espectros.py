"""Lámina de espectrogramas para revisar sonidos: python3 espectros.py lamina.png a.wav b.ogg…"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from sintesis import lee, SR, fuerza


def espectro(x, w, h):
    n = 1024
    x = np.pad(x, (0, n))
    p = np.linspace(0, len(x) - n, w).astype(int)
    M = np.abs(np.fft.rfft(np.stack([x[i:i + n] for i in p]) * np.hanning(n), axis=1)).T
    fr = np.fft.rfftfreq(n, 1 / SR)
    D = np.clip((20 * np.log10(M[np.clip(np.searchsorted(fr, np.geomspace(40, 18000, h)), 1, len(fr) - 1)] + 1e-5) + 60) / 100, 0, 1)[::-1]
    return Image.fromarray(np.stack([np.clip(D * 2 - .6, 0, 1), np.clip(D * 1.8 - 1, 0, 1), np.clip(np.where(D < .5, D * 1.6, 1.6 - D * 1.6), 0, 1)], -1).__mul__(255).astype(np.uint8))


def main(sal, fs, col=6, W=330, H=150):
    im = Image.new('RGB', (W * col, H * -(-len(fs) // col)), (20, 20, 24))
    d = ImageDraw.Draw(im)
    for i, f in enumerate(fs):
        s = lee(f)
        x = s.mean(0)
        o = (i % col * W + 3, i // col * H)
        im.paste(espectro(x, W - 8, H - 22), (o[0], o[1] + 18))
        e = np.abs(x)[:len(x) // (W - 8) * (W - 8)].reshape(W - 8, -1).max(1) if len(x) > W else np.zeros(W - 8)
        d.line([(o[0] + k, o[1] + H - 6 - v * 44) for k, v in enumerate(e)], fill=(255, 255, 255))
        d.text((o[0] + 2, o[1] + 3), f'{f.split("/")[-1][:-4]} {len(x) / SR:.2f}s p{np.abs(s).max():.2f} {fuerza(x):.0f}dB', fill=(255, 230, 150))
    im.save(sal)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
