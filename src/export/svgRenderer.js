/**
 * Renderizado SVG del modelo geométrico. Se usa para la vista previa en la
 * interfaz y para exportar imágenes. El SVG dibuja EXACTAMENTE las mismas
 * entidades que se escriben en el DXF (mismas coordenadas), de modo que la
 * vista previa es fiel al archivo de fabricación.
 *
 * Modos:
 *   'technical' → colores de capa CAD sobre fondo neutro (vista de capas)
 *   'material'  → simulación del material según el estilo (vista "acabado")
 */

import { bulgeArc } from '../geometry/drawing.js';

/** Colores ACI básicos → RGB. */
export const ACI_RGB = {
  1: '#e0201b', 2: '#d9c400', 3: '#1f9d3a', 4: '#00a3b4', 5: '#1f4fd8', 6: '#c2259c', 7: '#1b1b1b', 8: '#8a8f96', 9: '#b5b9bf',
  30: '#e07b00', 140: '#3a7bd5', 150: '#2864c8', 210: '#a0309a', 250: '#545454', 252: '#9a9a9a',
};

const f = (n) => {
  const v = Math.round(n * 1000) / 1000;
  return Object.is(v, -0) ? '0' : String(v);
};

function polylinePath(e, Y) {
  const pts = e.pts;
  const n = pts.length;
  let d = `M${f(pts[0][0])} ${f(Y(pts[0][1]))}`;
  const segs = e.closed ? n : n - 1;
  for (let i = 0; i < segs; i++) {
    const p2 = pts[(i + 1) % n];
    const b = e.bulges ? e.bulges[i] : 0;
    if (b) {
      const { r, sweep } = bulgeArc(pts[i], p2, b);
      const large = Math.abs(sweep) > Math.PI ? 1 : 0;
      const sweepFlag = b > 0 ? 0 : 1; // el eje Y se invierte
      d += `A${f(r)} ${f(r)} 0 ${large} ${sweepFlag} ${f(p2[0])} ${f(Y(p2[1]))}`;
    } else if (i === segs - 1 && e.closed) {
      d += 'Z';
    } else {
      d += `L${f(p2[0])} ${f(Y(p2[1]))}`;
    }
  }
  if (e.closed && e.bulges && e.bulges[n - 1]) d += 'Z';
  return d;
}

function arcPath(e, Y) {
  let sweep = e.a1 - e.a0;
  while (sweep <= 0) sweep += 360;
  const a0 = (e.a0 * Math.PI) / 180;
  const a1 = (e.a1 * Math.PI) / 180;
  const x0 = e.c[0] + e.r * Math.cos(a0);
  const y0 = e.c[1] + e.r * Math.sin(a0);
  const x1 = e.c[0] + e.r * Math.cos(a1);
  const y1 = e.c[1] + e.r * Math.sin(a1);
  return `M${f(x0)} ${f(Y(y0))}A${f(e.r)} ${f(e.r)} 0 ${sweep > 180 ? 1 : 0} 0 ${f(x1)} ${f(Y(y1))}`;
}

function escapeXml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' }[c]));
}

/** Path SVG de todas las entidades no-texto de una capa. */
function layerPathData(entities, Y) {
  const parts = [];
  for (const e of entities) {
    if (e.type === 'LINE') parts.push(`M${f(e.a[0])} ${f(Y(e.a[1]))}L${f(e.b[0])} ${f(Y(e.b[1]))}`);
    else if (e.type === 'POLYLINE') parts.push(polylinePath(e, Y));
    else if (e.type === 'ARC') parts.push(arcPath(e, Y));
    else if (e.type === 'CIRCLE') {
      const [cx, cy] = e.c;
      parts.push(`M${f(cx - e.r)} ${f(Y(cy))}A${f(e.r)} ${f(e.r)} 0 1 0 ${f(cx + e.r)} ${f(Y(cy))}A${f(e.r)} ${f(e.r)} 0 1 0 ${f(cx - e.r)} ${f(Y(cy))}Z`);
    }
  }
  return parts.join('');
}

function textElements(entities, Y, color, fonts) {
  const out = [];
  for (const e of entities) {
    if (e.type !== 'TEXT') continue;
    const fam = e.font === 'serif' ? fonts.serif : fonts.sans;
    // En SVG la altura de mayúscula ≈ 0.7 × font-size
    const fs = e.h / 0.7;
    const [x, y] = e.p;
    const rot = -(e.rot || 0);
    let attrs = `x="${f(x)}" y="${f(Y(y))}" font-size="${f(fs)}" font-family="${fam}" fill="${color}"`;
    if (e.p2) {
      const len = Math.hypot(e.p2[0] - x, e.p2[1] - y);
      attrs += ` textLength="${f(len)}" lengthAdjust="spacingAndGlyphs"`;
    } else {
      const anchor = e.halign === 1 || e.halign === 4 ? 'middle' : e.halign === 2 ? 'end' : 'start';
      attrs += ` text-anchor="${anchor}"`;
      if (e.valign === 2) attrs += ' dominant-baseline="central"';
      if (e.valign === 3) attrs += ' dominant-baseline="hanging"';
    }
    let transform = '';
    if (rot) transform += `rotate(${f(rot)} ${f(x)} ${f(Y(y))})`;
    if (e.oblique) transform += ` translate(${f(x)} ${f(Y(y))}) skewX(${f(-e.oblique)}) translate(${f(-x)} ${f(-Y(y))})`;
    if (transform) attrs += ` transform="${transform.trim()}"`;
    out.push(`<text ${attrs}>${escapeXml(e.text)}</text>`);
  }
  return out.join('');
}

/**
 * Genera el SVG.
 * opts: {
 *   mode: 'technical' | 'material',
 *   material: { base, vein, ink, edge, accent },   (modo material)
 *   layers: { NOMBRE: { color, width, dash, visible } }  (sobrescrituras)
 *   lineWidth, padding, background, fonts, title, idPrefix
 * }
 */
export function renderSVG(drawing, opts = {}) {
  const {
    mode = 'technical', padding = 6, lineWidth = 0.2, background = null, title = drawing.name,
    fonts = { serif: "'Cinzel', 'Trajan Pro', 'Times New Roman', serif", sans: "'IBM Plex Mono', 'Consolas', monospace" },
    idPrefix = 'v',
  } = opts;
  const box = opts.box || drawing.bbox();
  const x0 = box.x0 - padding;
  const w = box.x1 - box.x0 + 2 * padding;
  const h = box.y1 - box.y0 + 2 * padding;
  // Se invierte el eje Y respecto al borde superior de la caja: ySvg = (y1 + pad) − y
  const top = box.y1 + padding;
  const Ys = (y) => top - y;

  const byLayer = new Map();
  for (const l of drawing.layers) byLayer.set(l.name, []);
  for (const e of drawing.entities) byLayer.get(e.layer)?.push(e);

  const parts = [];
  parts.push(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${f(x0)} 0 ${f(w)} ${f(h)}" width="${f(w)}mm" height="${f(h)}mm" role="img" aria-label="${escapeXml(title)}">`);
  parts.push(`<title>${escapeXml(title)}</title>`);

  const over = opts.layers || {};
  const mat = opts.material;

  if (mode === 'material' && mat) {
    const cut = (byLayer.get('CORTE') || []).filter((e) => e.type === 'POLYLINE' && e.closed);
    const outline = cut.map((e) => polylinePath(e, Ys)).join('');
    parts.push(`<defs>
<filter id="${idPrefix}-tex" x="0" y="0" width="100%" height="100%">
<feTurbulence type="fractalNoise" baseFrequency="0.012 0.03" numOctaves="4" seed="7" result="n"/>
<feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.6 1.15" result="a"/>
<feFlood flood-color="${mat.vein}" result="c"/>
<feComposite in="c" in2="a" operator="in" result="v"/>
<feMerge><feMergeNode in="v"/></feMerge>
</filter>
<clipPath id="${idPrefix}-clip"><path d="${outline}"/></clipPath>
</defs>`);
    if (background) parts.push(`<rect x="${f(x0)}" y="0" width="${f(w)}" height="${f(h)}" fill="${background}"/>`);
    parts.push(`<g clip-path="url(#${idPrefix}-clip)"><rect x="${f(x0)}" y="0" width="${f(w)}" height="${f(h)}" fill="${mat.base}"/><rect x="${f(x0)}" y="0" width="${f(w)}" height="${f(h)}" filter="url(#${idPrefix}-tex)" opacity="0.55"/></g>`);
  } else if (background) {
    parts.push(`<rect x="${f(x0)}" y="0" width="${f(w)}" height="${f(h)}" fill="${background}"/>`);
  }

  for (const layer of drawing.layers) {
    const ents = byLayer.get(layer.name) || [];
    if (!ents.length) continue;
    const o = over[layer.name] || {};
    if (o.visible === false) continue;
    let color = o.color || ACI_RGB[layer.color] || '#333';
    let width = o.width ?? (layer.lineweight > 0 ? Math.max(0.08, layer.lineweight) : lineWidth);
    let dash = o.dash ?? null;
    if (mode === 'material' && mat && !o.color) {
      if (layer.name === 'CORTE') { color = mat.edge; width = 0.35; }
      else if (layer.name === 'PLEGADO') { color = mat.edge; width = 0.25; dash = dash || '2.2 1.6'; }
      else if (layer.name === 'MARGEN' || layer.name === 'TEXTO_EDITABLE') continue;
      else { color = mat.ink; width = lineWidth; }
    }
    if (mode === 'technical' && dash === null) {
      if (layer.linetype === 'DASHED' || layer.linetype === 'PLIEGUE_VALLE') dash = '3 1.6';
      if (layer.linetype === 'PLIEGUE_MONTE') dash = '5 1.2 0.6 1.2';
      if (layer.linetype === 'DOT' || layer.linetype === 'MARGEN_PUNTOS') dash = '0.6 1.2';
    }
    const geo = ents.filter((e) => e.type !== 'TEXT');
    if (geo.length) {
      // Las entidades con tipo de línea propio (pliegues) se dibujan aparte
      const plain = geo.filter((e) => !e.linetype && !e.color);
      const typed = geo.filter((e) => e.linetype || e.color);
      const common = `fill="none" stroke="${color}" stroke-width="${f(width)}" stroke-linecap="round" stroke-linejoin="round"`;
      if (plain.length) {
        parts.push(`<path data-layer="${layer.name}" ${common}${dash ? ` stroke-dasharray="${dash}"` : ''} d="${layerPathData(plain, Ys)}"/>`);
      }
      const keyOf = (e) => `${e.linetype || ''}|${e.color || ''}`;
      for (const key of [...new Set(typed.map(keyOf))]) {
        const sel = typed.filter((e) => keyOf(e) === key);
        const [lt, col] = key.split('|');
        const ltDash = lt === 'PLIEGUE_MONTE' ? '5 1.2 0.6 1.2' : lt === 'PLIEGUE_VALLE' || lt === 'DASHED' ? '3 1.6' : lt === 'MARGEN_PUNTOS' ? '0.6 1.2' : null;
        const c = col && !(mode === 'material' && mat) ? ACI_RGB[col] || color : color;
        const attrs = `fill="none" stroke="${c}" stroke-width="${f(width)}" stroke-linecap="round" stroke-linejoin="round"`;
        parts.push(`<path data-layer="${layer.name}" data-linetype="${lt || 'BYLAYER'}" ${attrs}${ltDash ? ` stroke-dasharray="${ltDash}"` : dash && !lt ? ` stroke-dasharray="${dash}"` : ''} d="${layerPathData(sel, Ys)}"/>`);
      }
    }
    const txt = ents.filter((e) => e.type === 'TEXT');
    if (txt.length) parts.push(`<g data-layer="${layer.name}">${textElements(txt, Ys, mode === 'material' && mat ? mat.ink : color, fonts)}</g>`);
  }
  parts.push('</svg>');
  return parts.join('\n');
}
