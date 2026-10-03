/**
 * Tipografía vectorial de trazo único ("single-line font") inspirada en la
 * capitalis monumentalis romana. Diseñada para grabado láser, fresado y
 * plóter: cada letra es un conjunto de polilíneas abiertas, sin rellenos.
 *
 * Unidades de diseño: altura de mayúscula = 10. La variante "serif" añade
 * pequeños remates horizontales/verticales en los extremos de los astiles.
 * Incluye A–Z, dígitos, puntuación habitual, interpunct romano triangular (·),
 * hedera (❦) y diacríticos del castellano y otras lenguas (Á É Í Ó Ú Ü Ñ Ç...).
 */

import { ellipsePoints, bezierPoints, simplify, translation, scaling, shearX, multiply } from './drawing.js';

const arc = (cx, cy, rx, ry, a0, a1) => ellipsePoints(cx, cy, rx, ry, a0, a1, Math.max(4, Math.ceil(Math.abs(a1 - a0) / 6)));

/** Concatena puntos y listas de puntos eliminando duplicados en las uniones. */
function seq(...parts) {
  const out = [];
  for (const part of parts) {
    const list = typeof part[0] === 'number' ? [part] : part;
    for (const p of list) {
      const last = out[out.length - 1];
      if (last && Math.abs(last[0] - p[0]) < 1e-9 && Math.abs(last[1] - p[1]) < 1e-9) continue;
      out.push([p[0], p[1]]);
    }
  }
  return out;
}

const dot = (cx, cy, r = 0.55) => {
  const pts = arc(cx, cy, r, r, 0, 360);
  pts[pts.length - 1] = pts[0].slice();
  return pts;
};
const closedEllipse = (cx, cy, rx, ry) => {
  const pts = arc(cx, cy, rx, ry, 90, 450);
  pts[pts.length - 1] = pts[0].slice();
  return pts;
};
const rot180 = (strokes, cx, cy) => strokes.map((s) => s.map(([x, y]) => [2 * cx - x, 2 * cy - y]));

// Remates: ['h', x, y, izquierda, derecha] o ['v', x, y, abajo, arriba]
const SL = 0.9; // longitud de remate estándar
const hs = (x, y, l = SL, r = SL) => ['h', x, y, l, r];
const vs = (x, y, d = SL, u = SL) => ['v', x, y, d, u];

// --- Definición de glifos -----------------------------------------------------
const DEF = {
  A: { s: [[[0, 0], [4, 10], [8, 0]], [[1.36, 3.4], [6.64, 3.4]]], f: [hs(0, 0), hs(8, 0)] },
  B: {
    s: [
      // la barra central se dibuja una sola vez (sin tramos duplicados)
      seq([0, 0], [0, 10], [3.0, 10], arc(3.0, 7.65, 2.35, 2.35, 90, -90), [0, 5.3]),
      seq([3.0, 5.3], [3.3, 5.3], arc(3.3, 2.65, 2.65, 2.65, 90, -90), [0, 0]),
    ],
    f: [hs(0, 10, SL, 0), hs(0, 0, SL, 0)],
  },
  C: { s: [arc(4.75, 5, 4.75, 5, 42, 318)], f: [vs(4.75 + 4.75 * Math.cos((42 * Math.PI) / 180), 5 + 5 * Math.sin((42 * Math.PI) / 180), 0.8, 0.8), vs(4.75 + 4.75 * Math.cos((42 * Math.PI) / 180), 5 - 5 * Math.sin((42 * Math.PI) / 180), 0.8, 0.8)] },
  D: { s: [seq([0, 0], [0, 10], [3.6, 10], arc(3.6, 5, 4.6, 5, 90, -90), [0, 0])], f: [hs(0, 10, SL, 0), hs(0, 0, SL, 0)] },
  E: { s: [[[5.6, 10], [0, 10], [0, 0], [5.8, 0]], [[0, 5.2], [4.6, 5.2]]], f: [hs(0, 10, SL, 0), hs(0, 0, SL, 0), vs(5.6, 10, 1.1, 0), vs(5.8, 0, 0, 1.1), vs(4.6, 5.2, 0.7, 0.7)] },
  F: { s: [[[5.4, 10], [0, 10], [0, 0]], [[0, 5.2], [4.4, 5.2]]], f: [hs(0, 10, SL, 0), hs(0, 0), vs(5.4, 10, 1.1, 0), vs(4.4, 5.2, 0.7, 0.7)] },
  G: {
    s: [seq(arc(4.7, 5, 4.7, 5, 42, 350), [4.7 + 4.7 * Math.cos((10 * Math.PI) / 180), 5.3], [6.9, 5.3])],
    f: [vs(4.7 + 4.7 * Math.cos((42 * Math.PI) / 180), 5 + 5 * Math.sin((42 * Math.PI) / 180), 0.8, 0.8)],
  },
  H: { s: [[[0, 0], [0, 10]], [[7.4, 0], [7.4, 10]], [[0, 5.2], [7.4, 5.2]]], f: [hs(0, 10), hs(0, 0), hs(7.4, 10), hs(7.4, 0)] },
  I: { s: [[[0, 0], [0, 10]]], f: [hs(0, 10), hs(0, 0)] },
  J: { s: [seq([3.6, 10], [3.6, 2.4], arc(1.8, 2.4, 1.8, 2.4, 0, -180))], f: [hs(3.6, 10)] },
  K: { s: [[[0, 0], [0, 10]], [[6.4, 10], [0, 4.1]], [[2.0, 5.944], [6.8, 0]]], f: [hs(0, 10), hs(0, 0), hs(6.4, 10), hs(6.8, 0)] },
  L: { s: [[[0, 10], [0, 0], [5.4, 0]]], f: [hs(0, 10), hs(0, 0, SL, 0), vs(5.4, 0, 0, 1.1)] },
  M: { s: [[[0, 0], [0.9, 10], [4.8, 0], [8.7, 10], [9.6, 0]]], f: [hs(0, 0), hs(9.6, 0)] },
  N: { s: [[[0, 0], [0, 10], [7.6, 0], [7.6, 10]]], f: [hs(0, 0), hs(0, 10, SL, 0), hs(7.6, 10)] },
  O: { s: [closedEllipse(4.75, 5, 4.75, 5)], f: [] },
  P: { s: [seq([0, 0], [0, 10], [3.3, 10], arc(3.3, 7.45, 2.55, 2.55, 90, -90), [0, 4.9])], f: [hs(0, 10, SL, 0), hs(0, 0)] },
  Q: { s: [closedEllipse(4.75, 5, 4.75, 5), bezierPoints([[4.6, 0.5], [6.6, -0.6], [8.4, -1.2], [10.6, -2.0]], 10)], f: [] },
  R: { s: [seq([0, 0], [0, 10], [3.3, 10], arc(3.3, 7.45, 2.55, 2.55, 90, -90), [0, 4.9]), [[2.9, 4.9], [6.9, 0]]], f: [hs(0, 10, SL, 0), hs(0, 0), hs(6.9, 0, 0.5, SL)] },
  S: {
    s: [seq(arc(2.9, 7.45, 2.6, 2.55, 25, 270), arc(2.9, 2.45, 2.9, 2.45, 90, -150))],
    f: [vs(2.9 + 2.6 * Math.cos((25 * Math.PI) / 180), 7.45 + 2.55 * Math.sin((25 * Math.PI) / 180), 0.7, 0.8), vs(2.9 + 2.9 * Math.cos((-150 * Math.PI) / 180), 2.45 + 2.45 * Math.sin((-150 * Math.PI) / 180), 0.8, 0.7)],
  },
  T: { s: [[[0, 10], [7.2, 10]], [[3.6, 10], [3.6, 0]]], f: [vs(0, 10, 1.1, 0), vs(7.2, 10, 1.1, 0), hs(3.6, 0)] },
  U: { s: [seq([0, 10], [0, 3.6], arc(3.7, 3.6, 3.7, 3.6, 180, 360), [7.4, 10])], f: [hs(0, 10), hs(7.4, 10)] },
  V: { s: [[[0, 10], [3.9, 0], [7.8, 10]]], f: [hs(0, 10), hs(7.8, 10)] },
  W: { s: [[[0, 10], [2.7, 0], [5.4, 10], [8.1, 0], [10.8, 10]]], f: [hs(0, 10, 0.8, 0.8), hs(10.8, 10, 0.8, 0.8)] },
  X: { s: [[[0, 10], [7.2, 0]], [[0, 0], [7.2, 10]]], f: [hs(0, 10), hs(0, 0), hs(7.2, 10), hs(7.2, 0)] },
  Y: { s: [[[0, 10], [3.7, 5.1], [7.4, 10]], [[3.7, 5.1], [3.7, 0]]], f: [hs(0, 10), hs(7.4, 10), hs(3.7, 0)] },
  Z: { s: [[[0.3, 10], [6.8, 10], [0, 0], [6.9, 0]]], f: [vs(0.3, 10, 1.0, 0), vs(6.9, 0, 0, 1.0)] },

  0: { s: [closedEllipse(3, 5, 3, 5)], f: [] },
  1: { s: [[[1.0, 8.0], [3, 10], [3, 0]], [[1.4, 0], [4.6, 0]]], f: [] },
  2: { s: [seq(arc(3, 7, 3, 3, 160, -38), [0, 0], [6, 0])], f: [] },
  3: { s: [seq(arc(3, 7.6, 2.6, 2.4, 150, -90), arc(3, 2.6, 2.9, 2.6, 90, -150))], f: [] },
  4: { s: [[[4.4, 0], [4.4, 10], [0, 3], [6.2, 3]]], f: [] },
  5: { s: [seq([5.6, 10], [1.0, 10], [0.75, 5.75], arc(3.0, 3.1, 3.0, 3.1, 125, -140))], f: [] },
  6: { s: [seq(bezierPoints([[5.2, 9.7], [2.0, 9.2], [0, 6.8], [0, 3]], 12), arc(3, 3, 3, 3, 180, 540))], f: [] },
  7: { s: [[[0, 10], [6, 10], [2.2, 0]]], f: [] },
  8: { s: [closedEllipse(3, 7.55, 2.5, 2.45), closedEllipse(3, 2.55, 2.9, 2.55)], f: [] },

  '.': { s: [dot(0.6, 0.6)], f: [] },
  ',': { s: [dot(0.6, 0.6), [[1.15, 0.7], [1.15, -0.2], [0.3, -1.6]]], f: [] },
  ':': { s: [dot(0.6, 0.6), dot(0.6, 6.0)], f: [] },
  ';': { s: [dot(0.6, 6.0), dot(0.6, 0.6), [[1.15, 0.7], [1.15, -0.2], [0.3, -1.6]]], f: [] },
  '·': { s: [[[0, 5.6], [1.6, 5.6], [0.8, 4.2], [0, 5.6]]], f: [] },
  '-': { s: [[[0, 4.6], [3.6, 4.6]]], f: [] },
  '–': { s: [[[0, 4.6], [6, 4.6]]], f: [] },
  '—': { s: [[[0, 4.6], [9, 4.6]]], f: [] },
  '/': { s: [[[0, -0.5], [4.6, 10.5]]], f: [] },
  '(': { s: [arc(5.6, 5, 5.6, 6.2, 125, 235)], f: [] },
  ')': { s: [arc(-3.2, 5, 5.6, 6.2, 55, -55)], f: [] },
  "'": { s: [[[0.4, 10], [0.2, 7.6]]], f: [] },
  '"': { s: [[[0.4, 10], [0.2, 7.6]], [[1.8, 10], [1.6, 7.6]]], f: [] },
  '!': { s: [[[0.6, 10], [0.6, 2.8]], dot(0.6, 0.6)], f: [] },
  '?': { s: [seq(arc(3, 7.2, 3, 2.8, 160, -50), [3.0, 3.9], [3.0, 2.8]), dot(3, 0.6)], f: [] },
  '+': { s: [[[0, 4.6], [5.4, 4.6]], [[2.7, 1.9], [2.7, 7.3]]], f: [] },
  '=': { s: [[[0, 3.6], [5, 3.6]], [[0, 5.6], [5, 5.6]]], f: [] },
  '*': { s: [[[2, 10], [2, 6]], [[0.27, 9], [3.73, 7]], [[0.27, 7], [3.73, 9]]], f: [] },
  '%': { s: [closedEllipse(1.5, 8, 1.5, 2), closedEllipse(6.5, 2, 1.5, 2), [[0.4, 0], [7.6, 10]]], f: [] },
  '#': { s: [[[2, 0], [3, 10]], [[5, 0], [6, 10]], [[0.5, 3.3], [7, 3.3]], [[1, 6.7], [7.5, 6.7]]], f: [] },
  '_': { s: [[[0, -1], [6, -1]]], f: [] },
  '°': { s: [closedEllipse(1.1, 8.8, 1.1, 1.2)], f: [] },
  '❦': {
    s: [heartPoints(), bezierPoints([[3, 6.35], [3.1, 8.4], [4.6, 9.4], [5.8, 8.6]], 10)],
    f: [],
  },
};
DEF['9'] = { s: rot180(DEF['6'].s, 3, 5), f: [] };
DEF['¡'] = { s: [[[0.6, 0], [0.6, 7.2]], dot(0.6, 9.4)], f: [] };
DEF['¿'] = { s: rot180(DEF['?'].s, 3, 5), f: [] };
DEF['•'] = DEF['·'];
DEF['’'] = DEF["'"];
DEF['‘'] = DEF["'"];
DEF['«'] = { s: [[[2.2, 7], [0, 4.6], [2.2, 2.2]], [[4.4, 7], [2.2, 4.6], [4.4, 2.2]]], f: [] };
DEF['»'] = { s: [[[0, 7], [2.2, 4.6], [0, 2.2]], [[2.2, 7], [4.4, 4.6], [2.2, 2.2]]], f: [] };
DEF['“'] = DEF['"'];
DEF['”'] = DEF['"'];
DEF['❧'] = DEF['❦'];
DEF['ª'] = { s: [closedEllipse(1.1, 8.8, 1.1, 1.2), [[0, 7], [2.2, 7]]], f: [] };
DEF['º'] = DEF['ª'];

function heartPoints() {
  // Hoja de hiedra (hedera) estilizada: corazón paramétrico.
  const pts = [];
  const N = 48;
  for (let i = 0; i <= N; i++) {
    const t = (i / N) * Math.PI * 2;
    const x = 16 * Math.sin(t) ** 3;
    const y = 13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t);
    pts.push([3 + x * 0.1875, 4.6 + y * 0.1875]);
  }
  pts[N] = pts[0].slice();
  return pts;
}

// --- Sustituciones y diacríticos ----------------------------------------------

const EXPANSIONS = { '&': 'ET', 'Æ': 'AE', 'Œ': 'OE', 'ß': 'SS', 'Ø': 'O', 'Ð': 'D', 'Þ': 'TH', 'Ł': 'L', 'Đ': 'D', '…': '...', '×': 'X' };

const ACCENTS = {
  '́': (cx) => [[[cx - 0.4, 11.0], [cx + 0.9, 12.7]]],
  '̀': (cx) => [[[cx - 0.9, 12.7], [cx + 0.4, 11.0]]],
  '̂': (cx) => [[[cx - 1.2, 11.1], [cx, 12.6], [cx + 1.2, 11.1]]],
  '̌': (cx) => [[[cx - 1.2, 12.6], [cx, 11.1], [cx + 1.2, 12.6]]],
  '̈': (cx) => [dot(cx - 1.1, 11.8, 0.45), dot(cx + 1.1, 11.8, 0.45)],
  '̃': (cx) => [bezierPoints([[cx - 1.7, 11.3], [cx - 0.8, 12.6], [cx + 0.8, 11.2], [cx + 1.7, 12.5]], 10)],
  '̊': (cx) => [closedEllipse(cx, 12.0, 0.8, 0.8)],
  '̧': (cx) => [[[cx, 0], [cx, -0.8], [cx + 0.9, -1.2], [cx + 0.4, -2.1], [cx - 0.6, -2.2]]],
  '̄': (cx) => [[[cx - 1.4, 11.8], [cx + 1.4, 11.8]]],
  '̆': (cx) => [arc(cx, 12.6, 1.2, 1.1, 200, 340)],
  '̨': (cx) => [[[cx + 1, 0], [cx + 0.4, -0.9], [cx + 1.1, -1.9], [cx + 1.8, -1.7]]],
  '̇': (cx) => [dot(cx, 11.8, 0.45)],
  '̋': (cx) => [[[cx - 1.2, 11.0], [cx - 0.3, 12.7]], [[cx + 0.3, 11.0], [cx + 1.2, 12.7]]],
};

// --- Construcción y caché de glifos -------------------------------------------

const SPACE_WIDTH = 4.2;
const cache = new Map();
const missing = new Set();

function serifStrokes(f) {
  return f.map(([kind, x, y, a, b]) => (kind === 'h' ? [[x - a, y], [x + b, y]] : [[x, y - a], [x, y + b]]));
}

/** Construye un glifo normalizado (minX = 0). Devuelve null si no existe. */
function buildGlyph(ch, serif) {
  const key = `${ch}|${serif ? 1 : 0}`;
  if (cache.has(key)) return cache.get(key);
  let glyph = null;
  if (ch === ' ') {
    glyph = { strokes: [], width: SPACE_WIDTH, space: true };
  } else {
    const nfd = ch.normalize('NFD');
    const base = nfd[0];
    const marks = nfd.slice(1);
    const def = DEF[base];
    if (def) {
      let strokes = def.s.map((s) => s.map((p) => [p[0], p[1]]));
      // Los remates siempre cuentan para el espaciado (ritmo uniforme en ambas variantes)
      const serifS = serifStrokes(def.f);
      if (serif && serifS.length) strokes = strokes.concat(serifS);
      // Centro de la letra base (sin remates) para colocar acentos
      let bx0 = Infinity;
      let bx1 = -Infinity;
      for (const s of def.s) for (const [x] of s) {
        bx0 = Math.min(bx0, x);
        bx1 = Math.max(bx1, x);
      }
      const cx = (bx0 + bx1) / 2;
      for (const m of marks) {
        const acc = ACCENTS[m];
        if (acc) strokes = strokes.concat(acc(cx));
      }
      let minX = Infinity;
      let maxX = -Infinity;
      let minY = Infinity;
      let maxY = -Infinity;
      for (const s of strokes.concat(serifS)) for (const [x, y] of s) {
        minX = Math.min(minX, x);
        maxX = Math.max(maxX, x);
        minY = Math.min(minY, y);
        maxY = Math.max(maxY, y);
      }
      strokes = strokes.map((s) => s.map(([x, y]) => [x - minX, y]));
      glyph = { strokes, width: maxX - minX, minY, maxY };
    }
  }
  cache.set(key, glyph);
  return glyph;
}

/** Normaliza un texto a los caracteres que la fuente puede dibujar. */
export function normalizeForFont(text) {
  let out = '';
  for (const raw of String(text).toLocaleUpperCase('es-ES')) {
    const ch = EXPANSIONS[raw] ?? raw;
    for (const c of ch) {
      if (c === ' ' || c === ' ') {
        out += ' ';
        continue;
      }
      const base = c.normalize('NFD')[0];
      if (DEF[base]) out += c.normalize('NFC');
      else {
        // Intento: quitar diacríticos desconocidos
        const stripped = c.normalize('NFD').replace(/[̀-ͯ]/g, '');
        if (stripped && DEF[stripped]) out += stripped;
        else {
          missing.add(c);
          out += ' ';
        }
      }
    }
  }
  return out.replace(/ {2,}/g, ' ');
}

export function missingGlyphs() {
  return [...missing];
}

/** ¿Contiene acentos (sobresalen por encima de la mayúscula)? */
export function hasAscenders(text) {
  return /[̀-̏]/.test(String(text).normalize('NFD'));
}
/** ¿Contiene trazos por debajo de la línea base? */
export function hasDescenders(text) {
  return /[Q,;Ç_¡¿]/.test(String(text).toLocaleUpperCase('es-ES')) || /̧|̨/.test(String(text).normalize('NFD'));
}

/** Opciones tipográficas por defecto. */
export const FONT_DEFAULTS = { serif: true, tracking: 1.4 };

/** Avance (en unidades de diseño) de cada carácter. */
function advances(text, serif, tracking) {
  const out = [];
  for (const ch of text) {
    const g = buildGlyph(ch, serif);
    if (!g) {
      out.push({ ch, g: null, adv: SPACE_WIDTH + tracking });
      continue;
    }
    out.push({ ch, g, adv: g.width + tracking });
  }
  return out;
}

/**
 * Anchura en mm de una línea de texto (ya normalizada) a una altura de
 * mayúscula `size` (mm). No cuenta el espaciado tras el último carácter.
 */
export function measureText(text, size, opts = {}) {
  const serif = opts.serif ?? FONT_DEFAULTS.serif;
  const tracking = opts.tracking ?? FONT_DEFAULTS.tracking;
  const list = advances(text, serif, tracking);
  if (!list.length) return 0;
  let w = 0;
  for (const it of list) w += it.adv;
  w -= tracking;
  return (w * size) / 10;
}

const simplifyCache = new Map();
function simplifiedStrokes(g, ch, serif, tolUnits) {
  const bucket = Math.max(0.002, Math.round(tolUnits * 1000) / 1000);
  const key = `${ch}|${serif ? 1 : 0}|${bucket}`;
  let s = simplifyCache.get(key);
  if (!s) {
    s = g.strokes.map((st) => {
      const closed = st.length > 3 && Math.abs(st[0][0] - st[st.length - 1][0]) < 1e-9 && Math.abs(st[0][1] - st[st.length - 1][1]) < 1e-9;
      const simp = simplify(st, bucket);
      return { pts: closed ? simp.slice(0, -1) : simp, closed };
    });
    simplifyCache.set(key, s);
  }
  return s;
}

/**
 * Dibuja una línea de texto con el lápiz dado.
 *   x, y     → punto de referencia (línea base) en coordenadas del lápiz
 *   size     → altura de mayúscula (mm)
 *   align    → 'left' | 'center' | 'right'
 *   compress → factor de compresión horizontal (≤ 1)
 *   oblique  → inclinación en grados (cursiva simulada)
 *   mode     → 'geometry' (polilíneas) | 'text' (entidad TEXT) | 'both'
 *   textPen  → lápiz para las entidades TEXT en modo 'both'
 * Devuelve la anchura dibujada (mm).
 */
export function drawText(pen, rawText, opts) {
  const {
    x = 0, y = 0, size, align = 'left', compress = 1, oblique = 0, mode = 'geometry', textPen = null,
  } = opts;
  const serif = opts.serif ?? FONT_DEFAULTS.serif;
  const tracking = opts.tracking ?? FONT_DEFAULTS.tracking;
  const text = normalizeForFont(rawText).trim();
  if (!text) return 0;
  const width = measureText(text, size, { serif, tracking }) * compress;
  let x0 = x;
  if (align === 'center') x0 = x - width / 2;
  else if (align === 'right') x0 = x - width;

  if (mode === 'geometry' || mode === 'both') {
    const s = size / 10;
    const tolUnits = (pen.tol || 0.01) / (s * (pen.scale || 1));
    let cursor = 0;
    for (const { ch, g, adv } of advances(text, serif, tracking)) {
      if (g && !g.space) {
        const m = multiply(
          translation(x0 + cursor * s * compress, y),
          multiply(scaling(s * compress, s), oblique ? shearX(oblique) : [1, 0, 0, 1, 0, 0]),
        );
        const gp = pen.transform(m);
        for (const st of simplifiedStrokes(g, ch, serif, tolUnits)) gp.poly(st.pts, st.closed);
      }
      cursor += adv;
    }
  }
  if (mode === 'text' || mode === 'both') {
    const tp = mode === 'both' && textPen ? textPen : pen;
    const p = [x0, y];
    const p2 = [x0 + width, y];
    tp.text(text, p, size, {
      halign: text.length > 1 ? 5 : 0, p2: text.length > 1 ? p2 : null, oblique, font: serif ? 'serif' : 'sans',
      estWidth: width,
    });
  }
  return width;
}

/**
 * Dibuja texto a lo largo de un arco (para sellos). El texto se centra en el
 * ángulo `centerDeg` y se lee en sentido horario (arriba) o antihorario
 * (abajo, `inside: true` gira las letras para leerse desde fuera).
 */
export function drawTextOnArc(pen, rawText, opts) {
  const { cx, cy, r, size, centerDeg = 90, spreadDeg = null, bottom = false, mode = 'geometry', textPen = null } = opts;
  const serif = opts.serif ?? false;
  const tracking = opts.tracking ?? 1.6;
  const text = normalizeForFont(rawText);
  const s = size / 10;
  const list = advances(text, serif, tracking);
  const totalUnits = list.reduce((a, it) => a + it.adv, 0);
  const natural = ((totalUnits * s) / r) * (180 / Math.PI);
  const total = spreadDeg ? Math.max(spreadDeg, natural) : natural;
  const extra = spreadDeg && list.length > 1 ? ((spreadDeg - natural) * Math.PI) / 180 / list.length : 0;
  // Texto superior: horario desde centerDeg + total/2. Inferior: antihorario.
  let ang = bottom ? centerDeg - total / 2 : centerDeg + total / 2;
  const tolUnits = (pen.tol || 0.01) / (s * (pen.scale || 1));
  for (const { ch, g, adv } of list) {
    const da = (adv * s) / r + extra;
    if (g && !g.space) {
      const gw = g.width * s;
      // ángulo del centro del glifo
      const mid = bottom ? ang + ((gw / 2 / r) * 180) / Math.PI : ang - ((gw / 2 / r) * 180) / Math.PI;
      const rad = (mid * Math.PI) / 180;
      const rr = bottom ? r + size : r; // en el arco inferior la línea base queda por fuera
      const px = cx + rr * Math.cos(rad);
      const py = cy + rr * Math.sin(rad);
      const rotDeg = bottom ? mid + 90 : mid - 90;
      const m = multiply(translation(px, py), multiply(rotationM(rotDeg), translation(-gw / 2, 0)));
      if (mode === 'geometry' || mode === 'both') {
        const gp = pen.transform(multiply(m, scaling(s, s)));
        for (const st of simplifiedStrokes(g, ch, serif, tolUnits)) gp.poly(st.pts, st.closed);
      }
      if (mode === 'text' || mode === 'both') {
        const tp = (mode === 'both' && textPen ? textPen : pen).transform(m);
        tp.text(ch, [0, 0], size, { font: serif ? 'serif' : 'sans', estWidth: gw });
      }
    }
    ang = bottom ? ang + (da * 180) / Math.PI : ang - (da * 180) / Math.PI;
  }
  return total;
}

function rotationM(deg) {
  const r = (deg * Math.PI) / 180;
  return [Math.cos(r), Math.sin(r), -Math.sin(r), Math.cos(r), 0, 0];
}

/** Lista de caracteres soportados (para documentación y pruebas). */
export function supportedCharacters() {
  return Object.keys(DEF).join('');
}
