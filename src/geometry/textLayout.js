/**
 * Ajuste automático de textos: reparte un texto en líneas y busca el mayor
 * tamaño que cabe en una caja (ancho × alto, nº máximo de líneas). Si ni con el
 * tamaño mínimo cabe, comprime horizontalmente (hasta un límite) y, en último
 * caso, informa de que no cabe (el validador lo trata como error).
 */

import { measureText, normalizeForFont, hasAscenders, hasDescenders, drawText } from './strokeFont.js';

const SEP = ' — ';

/** Métricas verticales de un bloque de n líneas (en mm). */
export function blockMetrics(lines, size, lineGap) {
  const joined = lines.join(' ');
  const ascent = size * (hasAscenders(joined) ? 1.32 : 1.0);
  const descent = size * (hasDescenders(joined) ? 0.24 : 0.02);
  const lineHeight = size * (1 + lineGap);
  const height = ascent + descent + (lines.length - 1) * lineHeight;
  return { ascent, descent, lineHeight, height };
}

/** Reparto voraz por palabras (respetando separadores « — » preferentes). */
function greedyWrap(text, width, size, font) {
  const segments = text.split(SEP);
  const lines = [];
  let current = '';
  const fits = (s) => measureText(s, size, font) <= width + 1e-6;
  for (const seg of segments) {
    const candidate = current ? current + SEP + seg : seg;
    if (fits(candidate)) {
      current = candidate;
      continue;
    }
    if (current) lines.push(current);
    current = '';
    // El segmento solo no cabe: partir por palabras
    if (fits(seg)) {
      current = seg;
      continue;
    }
    for (const word of seg.split(' ')) {
      const cand = current ? `${current} ${word}` : word;
      if (fits(cand) || !current) current = cand;
      else {
        lines.push(current);
        current = word;
      }
    }
  }
  if (current) lines.push(current);
  return lines;
}

/**
 * Reparto equilibrado: minimiza la línea más larga con el mismo nº de líneas.
 * Si el texto contiene separadores « — », sólo se corta en ellos (y el
 * separador desaparece en el salto de línea).
 */
function balancedWrap(text, nLines, size, font) {
  const bySegments = text.includes(SEP);
  const tokens = bySegments ? text.split(SEP) : text.split(' ');
  const joiner = bySegments ? SEP : ' ';
  const n = tokens.length;
  if (nLines <= 1 || n < nLines || n > 18) return null;
  const widthOf = (i, j) => measureText(tokens.slice(i, j).join(joiner), size, font);
  const memo = new Map();
  const best = (k, i) => {
    const key = `${k}|${i}`;
    if (memo.has(key)) return memo.get(key);
    let res;
    if (k === 1) res = { max: widthOf(i, n), cuts: [] };
    else {
      res = { max: Infinity, cuts: null };
      for (let j = i + 1; j <= n - (k - 1); j++) {
        const w = widthOf(i, j);
        if (w >= res.max) break;
        const rest = best(k - 1, j);
        const m = Math.max(w, rest.max);
        if (m < res.max) res = { max: m, cuts: [j, ...rest.cuts] };
      }
    }
    memo.set(key, res);
    return res;
  };
  const r = best(nLines, 0);
  if (!r.cuts) return null;
  const lines = [];
  let start = 0;
  for (const c of [...r.cuts, n]) {
    lines.push(tokens.slice(start, c).join(joiner).trim());
    start = c;
  }
  return lines.filter(Boolean);
}

/**
 * Ajusta un texto a una caja.
 * opts: { width, height, size, minSize, maxLines, lineGap, serif, tracking, balance, minCompress }
 * Devuelve { lines, size, compress, lineHeight, height, ascent, descent, fits }.
 */
export function fitText(rawText, opts) {
  const {
    width, height = Infinity, size, minSize = Math.min(size, 1.5), maxLines = 3, lineGap = 0.5,
    serif = true, tracking, balance = true, minCompress = 0.72, oblique = 0,
  } = opts;
  // La inclinación (cursiva simulada) ensancha el texto en size·tan(θ).
  const slant = Math.tan((Math.abs(oblique) * Math.PI) / 180);
  const widthAt = (s) => width - s * slant;
  const font = { serif, tracking };
  const text = normalizeForFont(rawText).trim();
  if (!text) return { lines: [], size, compress: 1, lineHeight: 0, height: 0, ascent: 0, descent: 0, fits: true, text };
  const sizes = [];
  for (let s = size; s > minSize + 1e-9; s *= 0.95) sizes.push(s);
  sizes.push(minSize);
  for (const s of sizes) {
    const width = widthAt(s);
    let lines = greedyWrap(text, width, s, font);
    if (lines.length > maxLines) continue;
    if (balance && lines.length > 1) {
      const b = balancedWrap(text, lines.length, s, font);
      if (b && b.length === lines.length && b.every((l) => measureText(l, s, font) <= width + 1e-6)) lines = b;
    }
    const widest = Math.max(...lines.map((l) => measureText(l, s, font)));
    if (widest > width + 1e-6) continue;
    const m = blockMetrics(lines, s, lineGap);
    if (m.height > height + 1e-6) continue;
    return { lines, size: s, compress: 1, ...m, fits: true, text, widest };
  }
  // Último recurso: tamaño mínimo, nº máximo de líneas y compresión horizontal.
  const s = minSize;
  const wMin = widthAt(s);
  let lines = greedyWrap(text, wMin / minCompress, s, font);
  if (lines.length > maxLines) {
    const head = lines.slice(0, maxLines - 1);
    head.push(lines.slice(maxLines - 1).join(' '));
    lines = head;
  }
  const widest = Math.max(...lines.map((l) => measureText(l, s, font)));
  const compress = Math.min(1, wMin / widest);
  const m = blockMetrics(lines, s, lineGap);
  const fits = compress >= minCompress - 1e-9 && m.height <= height + 1e-6;
  return { lines, size: s, compress, ...m, fits, text, widest: widest * compress };
}

/**
 * Dibuja un bloque ya ajustado. `top` es el borde superior de la caja.
 * align: 'left' | 'center' | 'right'; x es el borde izquierdo, el centro o el
 * borde derecho según la alineación.
 */
export function drawBlock(pen, fit, { x, top, align = 'center', serif = true, tracking, oblique = 0, mode = 'geometry', textPen = null }) {
  let baseline = top - fit.ascent;
  for (const line of fit.lines) {
    drawText(pen, line, {
      x, y: baseline, size: fit.size, align, compress: fit.compress, serif, tracking, oblique, mode, textPen,
    });
    baseline -= fit.lineHeight;
  }
  return fit.height;
}
