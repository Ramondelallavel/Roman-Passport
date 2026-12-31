"""Lectura y escritura mínima de archivos GLB con numpy."""
import json, struct
import numpy as np

TIPOS = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NUM = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class Lector:
    def __init__(self, ruta):
        b = open(ruta, 'rb').read()
        assert b[:4] == b'glTF', ruta
        i, self.bin, self.vistas = 12, b'', {}
        while i < len(b):
            n, t = struct.unpack_from('<II', b, i)
            if t == 0x4E4F534A:
                self.j = json.loads(b[i + 8:i + 8 + n])
            elif t == 0x004E4942:
                self.bin = b[i + 8:i + 8 + n]
            i += 8 + n

    def _vista(self, i):
        """Bytes de una vista, descomprimidos si usan EXT_meshopt_compression."""
        v = self.j['bufferViews'][i]
        e = v.get('extensions', {}).get('EXT_meshopt_compression')
        if not e:
            return self.bin, v.get('byteOffset', 0)
        if i not in self.vistas:
            import meshoptimizer as mo
            o = e.get('byteOffset', 0)
            dat, n, p = self.bin[o:o + e['byteLength']], e['count'], e['byteStride']
            if e['mode'] == 'ATTRIBUTES':
                d = np.ascontiguousarray(mo.decode_vertex_buffer(n, p, dat)).view(np.uint8).reshape(n, p).copy()
                f = e.get('filter', 'NONE')
                if f == 'EXPONENTIAL':
                    x = d.reshape(-1).view(np.int32)
                    d = np.ldexp((x << 8 >> 8).astype(np.float64), x >> 24).astype(np.float32)
                elif f == 'QUATERNION':  # tres componentes de 16 bits y, en la cuarta, cuál falta y la escala
                    x = d.reshape(-1).view(np.int16).reshape(n, 4).astype(np.float64)
                    w = x[:, 3].astype(np.int64)
                    q3 = x[:, :3] / ((w | 3) * np.sqrt(2))[:, None]
                    r = np.sqrt(np.maximum(0, 1 - (q3 ** 2).sum(1)))
                    q, k = np.zeros((n, 4)), w & 3
                    for c in range(3):
                        q[np.arange(n), (k + 1 + c) & 3] = q3[:, c]
                    q[np.arange(n), k] = r
                    d = np.round(q * 32767).astype(np.int16)
                elif f != 'NONE':
                    raise ValueError(f)
                self.vistas[i] = d.tobytes()
            else:
                raise ValueError(e['mode'])
        return self.vistas[i], 0

    def acceso(self, k):
        a = self.j['accessors'][k]
        v = self.j['bufferViews'][a['bufferView']]
        datos, base = self._vista(a['bufferView'])
        t, c = np.dtype(TIPOS[a['componentType']]), NUM[a['type']]
        o = base + a.get('byteOffset', 0)
        paso = v.get('byteStride', 0) or t.itemsize * c
        if paso == t.itemsize * c:
            r = np.frombuffer(datos, t, a['count'] * c, o)
        else:
            f = np.frombuffer(datos, np.uint8, paso * (a['count'] - 1) + t.itemsize * c, o)
            r = np.lib.stride_tricks.as_strided(f, (a['count'], t.itemsize * c), (paso, 1)).copy().view(t).reshape(-1)
        r = r.reshape(a['count'], c)
        if a.get('normalized'):
            r = r.astype(np.float32) / np.iinfo(t).max
        return r[:, 0] if c == 1 else r


def mat_trs(t, q, s):
    """Matrices 4×4 a partir de traslación, giro (x, y, z, w) y escala (admite lotes)."""
    t, q, s = (np.asarray(a, np.float64) for a in (t, q, s))
    x, y, z, w = np.moveaxis(q / np.linalg.norm(q, axis=-1, keepdims=True), -1, 0)
    m = np.zeros(q.shape[:-1] + (4, 4))
    m[..., 0, 0], m[..., 0, 1], m[..., 0, 2] = 1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)
    m[..., 1, 0], m[..., 1, 1], m[..., 1, 2] = 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)
    m[..., 2, 0], m[..., 2, 1], m[..., 2, 2] = 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)
    m[..., :3, :3] *= s[..., None, :]
    m[..., :3, 3] = t
    m[..., 3, 3] = 1
    return m


def cuat(m):
    """Giro (x, y, z, w) de matrices 3×3 ortonormales (admite lotes)."""
    m = np.asarray(m, np.float64)
    q = np.empty(m.shape[:-2] + (4,))
    t = np.stack([m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2], m[..., 1, 1] - m[..., 0, 0] - m[..., 2, 2], m[..., 2, 2] - m[..., 0, 0] - m[..., 1, 1], m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2]], -1)
    k = t.argmax(-1)
    for c in range(4):
        i = k == c
        if not np.any(i):
            continue
        a = m[i]
        r = np.sqrt(np.maximum(1 + t[i][..., c], 1e-12)) / 2
        f = 1 / (4 * r)
        if c == 3:
            v = [(a[..., 2, 1] - a[..., 1, 2]) * f, (a[..., 0, 2] - a[..., 2, 0]) * f, (a[..., 1, 0] - a[..., 0, 1]) * f, r]
        else:
            u, w = (c + 1) % 3, (c + 2) % 3
            v = [None] * 4
            v[c] = r
            v[u] = (a[..., u, c] + a[..., c, u]) * f
            v[w] = (a[..., w, c] + a[..., c, w]) * f
            v[3] = (a[..., w, u] - a[..., u, w]) * f
        q[i] = np.stack(v, -1)
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


class Escritor:
    """Acumula datos y escribe un GLB."""

    def __init__(self):
        self.b = bytearray()
        self.j = {'asset': {'version': '2.0', 'generator': 'forja'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'accessors': [], 'bufferViews': []}

    def vista(self, datos, destino=None):
        while len(self.b) % 4:
            self.b.append(0)
        v = {'buffer': 0, 'byteOffset': len(self.b), 'byteLength': len(datos)}
        if destino:
            v['target'] = destino
        self.b += datos
        self.j['bufferViews'].append(v)
        return len(self.j['bufferViews']) - 1

    def acceso(self, a, tipo, destino=None, limites=False, normal=False):
        a = np.ascontiguousarray(a)
        c = {v: k for k, v in TIPOS.items()}[a.dtype.type]
        n = a.shape[0]
        d = a
        if a.dtype.itemsize * NUM[tipo] % 4 and destino == 34962:  # los atributos van alineados a 4 bytes
            hueco = 4 - a.dtype.itemsize * NUM[tipo] % 4
            d = np.zeros((n, a.dtype.itemsize * NUM[tipo] + hueco), np.uint8)
            d[:, :-hueco] = a.reshape(n, -1).view(np.uint8).reshape(n, -1)
        x = {'bufferView': self.vista(d.tobytes(), destino), 'componentType': c, 'count': n, 'type': tipo}
        if d is not a:
            self.j['bufferViews'][x['bufferView']]['byteStride'] = d.shape[1]
        if normal:
            x['normalized'] = True
        if limites:
            f = a.reshape(n, -1)
            x['min'], x['max'] = f.min(0).tolist(), f.max(0).tolist()
        self.j['accessors'].append(x)
        return len(self.j['accessors']) - 1

    def pon(self, donde, x):
        self.j.setdefault(donde, []).append(x)
        return len(self.j[donde]) - 1

    def guarda(self, ruta):
        while len(self.b) % 4:
            self.b.append(0)
        self.j['buffers'] = [{'byteLength': len(self.b)}]
        t = json.dumps(self.j, separators=(',', ':')).encode()
        t += b' ' * (-len(t) % 4)
        with open(ruta, 'wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(self.b)))
            f.write(struct.pack('<II', len(t), 0x4E4F534A) + t)
            f.write(struct.pack('<II', len(self.b), 0x004E4942) + self.b)
