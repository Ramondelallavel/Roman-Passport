"""Herramientas de síntesis de sonido: ruido, filtros móviles, cuerpos que resuenan, voces de criatura y reverberación.

Todo el sonido del juego sale de aquí y de musica.py; no se usa ninguna grabación ajena salvo la fuente de instrumentos
FluidR3 GM (licencia MIT) para las notas musicales.
"""
import subprocess
import numpy as np
from numba import njit
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, sosfilt, fftconvolve

SR = 44100
AZ = np.random.default_rng(7)


def siembra(n):
    global AZ
    AZ = np.random.default_rng(n)


def n_(d):
    return max(1, round(d * SR))


def t_(d):
    return np.arange(n_(d)) / SR


def db(x):
    return 10 ** (x / 20)


# ───────────────────────── fuentes ─────────────────────────
def ruido(d, color=0.):
    """Ruido de potencia ∝ 1/f^color (0 blanco, 1 rosa, 2 marrón), con valor eficaz 1."""
    n = n_(d)
    x = AZ.standard_normal(n)
    if color:
        X = np.fft.rfft(x)
        f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 20)
        x = np.fft.irfft(X * f ** (-color / 2), n)
    return x / (np.sqrt((x ** 2).mean()) + 1e-9)


def curva(d, *p, exp=False):
    """Curva por tramos: pares (tiempo, valor)."""
    x, y = zip(*p)
    t = t_(d)
    return np.exp(np.interp(t, x, np.log(np.maximum(y, 1e-6)))) if exp else np.interp(t, x, y)


def onda(f, tipo='sen', fase=0.):
    """Oscilador de frecuencia variable (f es un vector en Hz)."""
    p = np.cumsum(f) / SR + fase
    if tipo == 'sen':
        return np.sin(2 * np.pi * p)
    q = p % 1
    if tipo == 'tri':
        return 4 * np.abs(q - .5) - 1
    s = 2 * q - 1                                   # sierra suavizada (polyBLEP)
    dt = f / SR
    a = q < dt
    b = q > 1 - dt
    u = np.where(a, q / dt, 0)
    v = np.where(b, (q - 1) / dt, 0)
    s = s - np.where(a, 2 * u - u * u - 1, 0) - np.where(b, v * v + 2 * v + 1, 0)
    return s


def cae(d, tau, sube=.002, curva_=1.):
    """Envolvente: subida corta y caída exponencial."""
    t = t_(d)
    e = np.exp(-np.maximum(0, t - sube) / tau) * np.clip(t / max(sube, 1e-5), 0, 1) ** curva_
    k = min(len(e), n_(.012))
    e[-k:] *= np.linspace(1, 0, k)
    return e


def campana_(d, pico, sub=1.5, baj=1.5):
    """Envolvente en forma de colina con el máximo en `pico` (0–1)."""
    x = np.linspace(0, 1, n_(d))
    return np.where(x < pico, np.clip(x / pico, 0, 1) ** sub, np.clip((1 - x) / (1 - pico), 0, 1) ** baj)


# ───────────────────────── filtros ─────────────────────────
def pasa(x, bajo=None, alto=None, orden=2):
    """Deja pasar entre `bajo` y `alto` Hz."""
    if bajo:
        x = sosfilt(butter(orden, bajo, 'high', fs=SR, output='sos'), x)
    if alto:
        x = sosfilt(butter(orden, min(alto, SR * .49), 'low', fs=SR, output='sos'), x)
    return x


@njit(cache=True, fastmath=True)
def _svf(x, g, k, modo):
    y = np.empty_like(x)
    a = b = 0.0
    for i in range(len(x)):
        gi, ki = g[i], k[i]
        a1 = 1 / (1 + gi * (gi + ki))
        a2 = gi * a1
        v3 = x[i] - b
        v1 = a1 * a + a2 * v3
        v2 = b + a2 * a + gi * a2 * v3
        a, b = 2 * v1 - a, 2 * v2 - b
        y[i] = v2 if modo == 0 else (v1 * ki if modo == 1 else x[i] - ki * v1 - v2)
    return y


def movil(x, f, q=1., modo='banda'):
    """Filtro de estado variable con frecuencia y resonancia que cambian muestra a muestra."""
    n = len(x)
    f = np.broadcast_to(np.asarray(f, float), n)
    q = np.broadcast_to(np.asarray(q, float), n)
    g = np.tan(np.pi * np.clip(f, 15, SR * .45) / SR)
    return _svf(x.astype(np.float64), g, 1 / q, {'bajo': 0, 'banda': 1, 'alto': 2}[modo])


def satura(x, k=2.):
    return np.tanh(x * k) / np.tanh(k)


# ───────────────────────── cuerpos que resuenan ─────────────────────────
def modal(d, fr, tau, amp=None, sube=.0008, desafina=.0, golpe=.0):
    """Suma de modos amortiguados: metal, vidrio, madera o piedra según las proporciones y lo que duran."""
    t = t_(d)
    fr = np.asarray(fr, float)
    tau = np.broadcast_to(np.asarray(tau, float), fr.shape)
    amp = np.ones(len(fr)) if amp is None else np.asarray(amp, float)
    y = np.zeros(len(t))
    for f, a, u in zip(fr, amp, tau):
        f = f * (1 + AZ.uniform(-desafina, desafina))
        if f > SR * .47:
            continue
        w = 2 * np.pi * f * t
        if golpe:
            w = w + 2 * np.pi * f * golpe * .01 * (1 - np.exp(-t / .01))
        y += a * np.sin(w + AZ.uniform(0, 2 * np.pi) * .2) * np.exp(-t / u)
    y *= np.clip(t / sube, 0, 1)
    k = min(len(y), n_(.01))
    y[-k:] *= np.linspace(1, 0, k)
    return y


METAL = np.array([1, 1.51, 2.07, 2.76, 3.42, 4.38, 5.21, 6.48, 7.93, 9.4])
PLACA = np.array([1, 1.73, 2.33, 2.91, 3.89, 4.62, 5.77, 6.9, 8.1])
VIDRIO = np.array([1, 2.32, 3.41, 4.25, 5.63, 6.98, 8.7])
MADERA = np.array([1, 2.57, 4.1, 5.9, 8.2])
CAMPANA = np.array([.5, 1, 1.19, 1.5, 2, 2.51, 2.66, 3.01, 4.17, 5.43])
CUENCO = np.array([1, 2.71, 5.15, 8.1])


def golpe(d, f0, f1, tau, cae_f=.03):
    """Golpe grave: un seno que baja de f0 a f1."""
    t = t_(d)
    return onda(f1 + (f0 - f1) * np.exp(-t / cae_f)) * cae(d, tau, .0015)


def chasquido(d, bajo, alto, tau):
    return pasa(ruido(d), bajo, alto) * cae(d, tau, .0006)


def granos(d, n, bajo, alto, tau=.004, perfil=None, dispersa=1.5):
    """Crujidos: muchos golpecitos repartidos al azar (chispas, grava, ramas)."""
    y = np.zeros(n_(d))
    p = AZ.random(n)
    if perfil is not None:
        x = np.linspace(0, 1, 400)
        c = np.cumsum(np.maximum(perfil(x), 1e-6))
        p = np.interp(p, c / c[-1], x)
    for u in p:
        f = np.exp(AZ.uniform(np.log(bajo), np.log(alto)))
        q = n_(tau * 6)
        g = np.sin(2 * np.pi * f * np.arange(q) / SR + AZ.random() * 6) * np.exp(-np.arange(q) / (tau * SR * AZ.uniform(.5, 1.6)))
        g = g + AZ.standard_normal(q) * np.exp(-np.arange(q) / (tau * SR * .5)) * .6
        i = int(u * (len(y) - q)) if len(y) > q else 0
        m = min(q, len(y) - i)
        y[i:i + m] += g[:m] * AZ.random() ** dispersa
    return y


def cuerda(d, f, brillo=.5, apaga=.996):
    """Cuerda pulsada (Karplus-Strong)."""
    return _ks(n_(d), SR / f, AZ.uniform(-1, 1, int(SR / f) + 2), brillo, apaga)


@njit(cache=True)
def _ks(n, P, b, brillo, apaga):
    L = int(P)
    b = b[:L].copy()
    y = np.empty(n)
    a = 0.0
    for i in range(n):
        k = i % L
        v = b[k]
        y[i] = v
        w = b[(k + 1) % L]
        a = (brillo * v + (1 - brillo) * .5 * (v + w)) * apaga
        b[k] = a
    return y


def voz(d, tono, formantes, aspereza=.35, aire=.25, rasga=.0, temblor=(6, .02)):
    """Garganta: pulsos irregulares por unas resonancias. tono y formantes son curvas o números."""
    n = n_(d)
    t = t_(d)
    f = np.broadcast_to(np.asarray(tono, float), n).copy()
    j = np.interp(t, np.arange(0, d + .02, .012), AZ.standard_normal(len(np.arange(0, d + .02, .012))))
    f *= 1 + aspereza * .16 * j + temblor[1] * np.sin(2 * np.pi * temblor[0] * t)
    s = onda(f, 'sierra') + .7 * onda(f * .5, 'sierra') * aspereza + .5 * onda(f * 1.503, 'sierra') * aspereza
    am = 1 - rasga * .5 * (1 + np.sin(2 * np.pi * np.cumsum(28 + 9 * j) / SR))      # gruñido
    s = s * am + ruido(d, .6) * aire * (1 + s * .4)
    y = np.zeros(n)
    for F, q, a in formantes:
        y += movil(s, F, q) * a
    return satura(y / (np.abs(y).max() + 1e-9), 1.6)


# ───────────────────────── espacio y mezcla ─────────────────────────
_IR = {}


def sala(rt=1.2, brillo=5000, pre=.012, est=False, semilla=1):
    """Respuesta de una sala: eco difuso que pierde agudos al apagarse."""
    k = (rt, brillo, pre, est, semilla)
    if k not in _IR:
        r = np.random.default_rng(semilla)
        n = n_(rt * 1.25)
        t = np.arange(n) / SR
        c = []
        for _ in range(2 if est else 1):
            y = np.zeros(n)
            for a, b, m in ((60, 400, 1.15), (400, 1600, 1.), (1600, 4500, .72), (4500, 12000, .4)):
                w = sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), r.standard_normal(n))
                y += w * np.exp(-6.9 * t / (rt * m)) * min(1., brillo / (a * 1.6 + 800))
            y *= np.clip(t / .006, 0, 1)
            for _ in range(9):                      # primeros rebotes
                i = int(r.uniform(.004, .05) * SR)
                y[i] += r.choice([-1, 1]) * r.uniform(.6, 1.6) * np.exp(-i / SR / .04)
            y = np.concatenate([np.zeros(n_(pre)), y])
            c.append(y / np.sqrt((y ** 2).sum()))
        _IR[k] = c if est else c[0]
    return _IR[k]


def eco(x, mezcla=.2, rt=1.2, brillo=5000, cola=None, **k):
    """Mezcla el sonido con su reverberación."""
    c = n_(rt * .7 if cola is None else cola)
    y = np.concatenate([x, np.zeros(c)])
    h = fftconvolve(x, sala(rt, brillo, **k))[:len(y)]
    y[:len(h)] += h * mezcla
    m = n_(.03)
    y[-m:] *= np.linspace(1, 0, m)
    return y


def capas(*l):
    """Suma capas (sonido, ganancia, comienzo en segundos)."""
    n = max(len(x) + n_(c) - 1 for x, _, c in l)
    y = np.zeros(n + 1)
    for x, g, c in l:
        i = int(c * SR)
        y[i:i + len(x)] += x * g
    return y


def tono_(x, k):
    """Cambia tono y duración a la vez."""
    n = int(len(x) / k)
    return np.interp(np.arange(n) * k, np.arange(len(x)), x)


def recorta(x, umbral=.004):
    """Quita el silencio del principio y del final."""
    e = np.abs(x) > umbral * np.abs(x).max()
    i = np.argmax(e)
    j = len(x) - np.argmax(e[::-1])
    y = x[max(0, i - 20):j].copy()
    m = min(len(y), n_(.008))
    y[-m:] *= np.linspace(1, 0, m)
    return y


def fuerza(x):
    """Sonoridad aproximada (dB) del tramo más fuerte, con el oído menos sensible a los graves."""
    y = _cadena_sos(np.ascontiguousarray(x)[None, :], butter(1, 90, 'high', fs=SR, output='sos'))[0]
    e = uniform_filter1d(y ** 2, n_(.05), mode='constant')
    if len(e) > 40000:
        e = e[::16]
    return 10 * np.log10(np.sort(e)[-max(1, len(e) // 5):].mean() + 1e-12)


def en_telefono(x):
    """Cuántos dB pierde un sonido al salir por el altavoz de un teléfono, que apenas da graves."""
    return fuerza(pasa(x, 420, None, 4)) - fuerza(x)


def presencia(x, k):
    """Añade armónicos de los graves: el oído reconstruye el golpe aunque el altavoz no llegue a él."""
    g = pasa(x, 45, 260, 2)
    h = np.tanh(4.5 * g / (np.abs(g).max() + 1e-9) + .5) - np.tanh(.5)
    return x + k * np.abs(x).max() * pasa(h, 340, 2000, 2)


def nivela(x, objetivo=-15., pico=.94):
    """Iguala la sonoridad y sujeta los picos con un limitador suave."""
    x = x - x.mean()
    y = x * db(objetivo - fuerza(x))
    m = np.abs(y).max()
    if m > pico:
        w = n_(.003)
        e = uniform_filter1d(np.abs(y), w, mode='constant')
        g = np.minimum(1, pico * .62 / (e + 1e-9))
        g = uniform_filter1d(g, w, mode='constant')
        y = y * g
        y = np.tanh(y / pico) * pico if np.abs(y).max() > pico else y
    return y


# ───────────────────────── instrumentos (FluidR3 GM) ─────────────────────────
FUENTE = '/usr/share/sounds/sf2/FluidR3_GM.sf2'


def _var(n):
    b = [n & 127]
    n >>= 7
    while n:
        b.insert(0, (n & 127) | 128)
        n >>= 7
    return bytes(b)


def midi(pistas, ruta, negra=480, bpm=120.):
    """pistas: listas de (tiempo en negras, bytes)."""
    u = int(60e6 / bpm)
    tr = [b'\x00\xff\x51\x03' + u.to_bytes(3, 'big') + b'\x00\xff\x2f\x00']
    for ev in pistas:
        s, a = b'', 0
        for q, e in sorted(ev, key=lambda z: (z[0], z[1][0] & 0xf0 != 0x80)):
            k = max(a, int(round(q * negra)))
            s += _var(k - a) + e
            a = k
        tr.append(s + b'\x00\xff\x2f\x00')
    with open(ruta, 'wb') as f:
        f.write(b'MThd' + (6).to_bytes(4, 'big') + (1).to_bytes(2, 'big') + len(tr).to_bytes(2, 'big') + negra.to_bytes(2, 'big'))
        for s in tr:
            f.write(b'MTrk' + len(s).to_bytes(4, 'big') + s)


def toca_midi(ruta_mid, ruta_wav, gan=.5):
    subprocess.run(['fluidsynth', '-ni', '-q', '-g', str(gan), '-r', str(SR), '-R', '0', '-C', '0', '-O', 'float', '-T', 'wav', '-F', ruta_wav, FUENTE, ruta_mid], check=True, capture_output=True)
    with open(ruta_wav, 'rb') as f:
        b = f.read()
    i = 12
    while b[i:i + 4] != b'data':
        i += 8 + int.from_bytes(b[i + 4:i + 8], 'little')
    n = min(int.from_bytes(b[i + 4:i + 8], 'little'), len(b) - i - 8) // 8 * 8
    return np.frombuffer(b, np.float32, n // 4, i + 8).reshape(-1, 2).T.astype(np.float64)


@njit(cache=True, fastmath=True)
def _cadena_sos(x, s):
    y = np.empty_like(x)
    for c in range(x.shape[0]):
        z = np.zeros((s.shape[0], 2))
        for i in range(x.shape[1]):
            v = x[c, i]
            for k in range(s.shape[0]):
                w = s[k, 0] * v + z[k, 0]
                z[k, 0] = s[k, 1] * v - s[k, 4] * w + z[k, 1] + 1e-25
                z[k, 1] = s[k, 2] * v - s[k, 5] * w
                v = w
            y[c, i] = v
    return y


def pasa2(x, bajo, alto, orden=2):
    """Como pasa(), para dos canales a la vez y mucho más rápido."""
    l = [butter(orden, bajo, 'high', fs=SR, output='sos')] if bajo else []
    if alto:
        l.append(butter(orden, min(alto, SR * .49), 'low', fs=SR, output='sos'))
    return _cadena_sos(np.ascontiguousarray(x), np.vstack(l))


def lee(ruta):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', ruta, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).reshape(-1, 2).T.astype(np.float64)


NOTA = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}


def alt(s):
    """«eb4» → número MIDI."""
    n = NOTA[s[0]]
    i = 1
    while i < len(s) and s[i] in '#b':
        n += 1 if s[i] == '#' else -1
        i += 1
    return n + 12 * (int(s[i:]) + 1)


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def escribe(x, ruta, pcm='s16'):
    """Guarda en WAV de 16 bits, mono o estéreo."""
    import wave
    x = np.atleast_2d(x)
    y = (np.clip(x, -1, 1) * 32767 + AZ.random(x.shape) - .5).astype('<i2').T
    with wave.open(ruta, 'wb') as w:
        w.setnchannels(x.shape[0])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(y.tobytes())
