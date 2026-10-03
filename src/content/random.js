/**
 * Aleatoriedad determinista.
 *
 * Todo lo "aleatorio" del documento (lema, identificador, fecha, distancias...)
 * se deriva de un hash de los datos de entrada y de la configuración. Así, los
 * mismos datos producen siempre exactamente el mismo resultado (requisito de
 * reproducibilidad) y no se usa nunca Math.random() ni la fecha del sistema.
 */

/** Hash cyrb53 (53 bits, rápido y con buena dispersión). */
export function hashString(str, seed = 0) {
  let h1 = 0xdeadbeef ^ seed;
  let h2 = 0x41c6ce57 ^ seed;
  for (let i = 0; i < str.length; i++) {
    const ch = str.charCodeAt(i);
    h1 = Math.imul(h1 ^ ch, 2654435761);
    h2 = Math.imul(h2 ^ ch, 1597334677);
  }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507);
  h1 ^= Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507);
  h2 ^= Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  return 4294967296 * (2097151 & h2) + (h1 >>> 0);
}

/** Huella hexadecimal corta de un texto o de un array de bytes. */
export function fingerprint(data) {
  if (typeof data === 'string') return hashString(data).toString(16).padStart(14, '0').toUpperCase();
  // Uint8Array: se trocea para no construir cadenas enormes.
  let h = 0;
  const CHUNK = 65536;
  for (let i = 0; i < data.length; i += CHUNK) {
    const part = String.fromCharCode.apply(null, data.subarray(i, Math.min(i + CHUNK, data.length)));
    h = hashString(part, h % 4294967296);
  }
  return h.toString(16).padStart(14, '0').toUpperCase();
}

/** Generador mulberry32 sembrado: devuelve un objeto con utilidades. */
export function createRng(seed) {
  let a = (seed >>> 0) ^ 0x9e3779b9;
  const next = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  return {
    next,
    /** Entero en [min, max] (ambos incluidos). */
    int(min, max) {
      return min + Math.floor(next() * (max - min + 1));
    },
    pick(list) {
      return list[Math.floor(next() * list.length)];
    },
    /** Elige `n` elementos distintos conservando el orden original. */
    sample(list, n) {
      const idx = list.map((_, i) => i);
      for (let i = idx.length - 1; i > 0; i--) {
        const j = Math.floor(next() * (i + 1));
        [idx[i], idx[j]] = [idx[j], idx[i]];
      }
      return idx.slice(0, Math.min(n, list.length)).sort((x, y) => x - y).map((i) => list[i]);
    },
  };
}

/** Crea un generador derivado (sub-semilla) para un propósito concreto. */
export function deriveRng(baseSeed, purpose) {
  return createRng(hashString(purpose, baseSeed % 4294967296));
}
