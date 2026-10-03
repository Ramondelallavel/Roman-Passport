/**
 * Constructor del diseño principal (archivo DXF de fabricación).
 *
 * Compone cada panel dentro de su zona segura: marco + cenefa, contenido
 * (emblemas, títulos, campos, lema, itinerario, sellos) y la banda inferior
 * obligatoria con la marca DOCUMENTO FICTICIO. Los bloques de cada panel se
 * apilan verticalmente; si no caben, se reduce progresivamente el tamaño y,
 * en último caso, se omiten elementos opcionales por orden de prioridad.
 */

import { Drawing } from './drawing.js';
import * as O from './ornaments.js';
import { fitText, drawBlock } from './textLayout.js';
import { getStyle } from '../config/styles.js';
import { UNIT_INFO } from '../config/defaults.js';

/** Capas del diseño principal (nombres exigidos por la especificación). */
export function designLayers(config) {
  const lw = config.lineWidth;
  const layers = [
    { name: 'CORTE', color: 1, linetype: 'CONTINUOUS', lineweight: 0.05, description: 'Contorno de corte (cerrado)' },
    { name: 'GRABADO', color: 5, linetype: 'CONTINUOUS', lineweight: lw, description: 'Marcos, filetes y cartelas' },
    { name: 'TEXTO', color: 7, linetype: 'CONTINUOUS', lineweight: lw, description: 'Textos (trazo único o entidades TEXT)' },
    { name: 'PLEGADO', color: 3, linetype: 'PLIEGUE_VALLE', lineweight: 0.25, description: 'Líneas de plegado (marcar a baja potencia)' },
    { name: 'DECORACION', color: 6, linetype: 'CONTINUOUS', lineweight: lw, description: 'Ornamentación' },
    { name: 'MARGEN', color: 8, linetype: 'MARGEN_PUNTOS', lineweight: 0.13, plot: false, description: 'Zona segura (referencia, no fabricar)' },
    { name: 'MARCA_FICCION', color: 30, linetype: 'CONTINUOUS', lineweight: lw, description: 'Marca obligatoria de documento ficticio' },
  ];
  if (config.textMode === 'both') {
    layers.push({ name: 'TEXTO_EDITABLE', color: 7, linetype: 'CONTINUOUS', lineweight: lw, plot: false, on: false, description: 'Copia editable de los textos (apagada)' });
  }
  return layers;
}

/** Tipos de línea (longitudes en mm; el escritor DXF las convierte de unidad). */
export const LINETYPES = [
  { name: 'PLIEGUE_VALLE', description: 'Pliegue en valle __ __ __', pattern: [3, -1.5] },
  { name: 'PLIEGUE_MONTE', description: 'Pliegue en monte __ . __ .', pattern: [5, -1.25, 0, -1.25] },
  { name: 'MARGEN_PUNTOS', description: 'Margen de seguridad . . . .', pattern: [0, -1.2] },
];

export function createDrawing(name, layers) {
  const d = new Drawing(name);
  for (const lt of LINETYPES) d.addLinetype(lt);
  for (const l of layers) d.addLayer(l);
  return d;
}

// ---------------------------------------------------------------------------
// Elementos apilables
// ---------------------------------------------------------------------------

function textItem(ctx, text, o) {
  const serif = o.serif ?? true;
  const fit = fitText(text, {
    width: o.width, height: o.maxHeight ?? Infinity, size: o.size, minSize: Math.min(o.size, o.minSize ?? ctx.minText),
    maxLines: o.maxLines ?? 2, serif, tracking: o.tracking, lineGap: o.lineGap ?? 0.45, oblique: o.oblique ?? 0,
    balance: o.balance ?? true,
  });
  return {
    id: o.id || text.slice(0, 12), h: fit.height, fits: fit.fits, optional: o.optional || 0, fit, minGap: o.minGap,
    texts: [{ text: fit.text, layer: o.layer === 'M' ? 'MARCA_FICCION' : 'TEXTO', fits: fit.fits, size: fit.size, compress: fit.compress }],
    draw(x0, x1, top) {
      const pen = o.layer === 'M' ? ctx.pens.M : ctx.pens.T;
      const align = o.align || 'center';
      const x = align === 'left' ? x0 : align === 'right' ? x1 : (x0 + x1) / 2;
      drawBlock(pen, fit, {
        x, top, align, serif, tracking: o.tracking, oblique: o.oblique ?? 0,
        mode: o.layer === 'M' ? 'geometry' : ctx.mode, textPen: ctx.pens.TE,
      });
    },
  };
}

function spacer(h, optional = 0) {
  return { id: 'spacer', h, fits: true, optional, texts: [], draw() {} };
}

/** Cartela (tabula ansata) con texto centrado, o texto con filetes si nivel 0. */
function cartoucheItem(ctx, text, width, k, opts = {}) {
  const { level, base } = ctx;
  const size = (opts.size ?? base * 0.72) * k;
  if (level <= 0) {
    const t = textItem(ctx, text, { width, size, minSize: ctx.minText, maxLines: 1, tracking: 2.2 });
    const h = t.h + size * 0.9;
    return {
      ...t, id: 'cartouche', h,
      draw(x0, x1, top) {
        t.draw(x0, x1, top);
        const y = top - t.h - size * 0.55;
        ctx.pens.G.line([(x0 + x1) / 2 - width * 0.3, y], [(x0 + x1) / 2 + width * 0.3, y]);
      },
    };
  }
  // Ancho interior aproximado de la tabula ansata
  let fit;
  let h;
  let innerW = width * 0.68;
  for (let it = 0; it < 3; it++) {
    fit = fitText(text, { width: innerW, size, minSize: ctx.minText, maxLines: opts.maxLines ?? 1, serif: true, tracking: opts.tracking ?? 2.0 });
    h = Math.max(fit.height + 3.6 * ctx.s, fit.height / (1 - 0.28));
    const a = Math.min(0.55 * h, 0.12 * width);
    const gap = Math.max(0.9, h * 0.08);
    const ins = Math.max(0.8, h * 0.06);
    const real = width - 2 * a - 2 * gap - 2 * ins;
    if (real + 1e-6 >= (fit.widest ?? 0) && Math.abs(real - innerW) < 0.5) break;
    innerW = real;
  }
  const f = fit;
  return {
    id: 'cartouche', h, fits: f.fits, optional: opts.optional || 0,
    texts: [{ text: f.text, layer: 'TEXTO', fits: f.fits, size: f.size, compress: f.compress }],
    draw(x0, x1, top) {
      const cx = (x0 + x1) / 2;
      const box = O.rect(cx - width / 2, top - h, cx + width / 2, top);
      const inner = O.tabulaAnsata(ctx.pens.G, box, { level: ctx.level });
      drawBlock(ctx.pens.T, f, { x: cx, top: (inner.y0 + inner.y1) / 2 + f.height / 2, align: 'center', serif: true, tracking: opts.tracking ?? 2.0, mode: ctx.mode, textPen: ctx.pens.TE });
    },
  };
}

function dividerItem(ctx, width, kind, optional = 3) {
  const s = Math.min(3.2, width * 0.09);
  const h = s * 1.4;
  return {
    id: 'divider', h, fits: true, optional, texts: [],
    draw(x0, x1, top) {
      O.divider(ctx.pens.D, (x0 + x1) / 2, top - h / 2, width, kind, ctx.level);
    },
  };
}

/** Emblema flexible: ocupa el espacio vertical sobrante entre minH y maxH. */
function emblemItem(ctx, kind, width, k, areaH) {
  const aspect = kind === 'wreathSPQR' || kind === 'eagleWreath' ? 1.04 : kind === 'eagleSmallWreath' ? 1.0 : O.eagleAspect(ctx.level, 'fulmen');
  const maxH = Math.min(width / aspect, areaH * 0.5);
  const minH = Math.min(maxH, Math.max(width * 0.42 * k, 10 * ctx.s));
  return {
    id: 'emblem', h: minH, grow: 1, max: maxH, fits: true, optional: 0, texts: [],
    draw(x0, x1, top, h) {
      const cx = (x0 + x1) / 2;
      const ew = Math.min(width, h * aspect);
      const box = O.rect(cx - ew / 2, top - h, cx + ew / 2, top);
      drawEmblem(ctx, kind, box);
    },
  };
}

function drawEmblem(ctx, kind, box) {
  const { pens, level } = ctx;
  const cx = O.rcx(box);
  if (kind === 'eagleWreath' || kind === 'wreathSPQR') {
    const R = Math.min(O.rw(box) / 2.72, O.rh(box) / 2.62);
    const cy = box.y0 + 1.4 * R;
    O.laurelWreath(pens.D, cx, cy, R, { level });
    if (kind === 'eagleWreath') {
      O.eagle(pens.D, O.rect(cx - 0.66 * R, cy - 0.54 * R, cx + 0.66 * R, cy + 0.6 * R), { level, perch: 'bar' });
    } else {
      const fit = fitText('S·P·Q·R', { width: 1.2 * R, size: 0.42 * R, minSize: 0.2 * R, maxLines: 1, serif: true, tracking: 1.2 });
      drawBlock(pens.T, fit, { x: cx, top: cy + fit.height / 2 + 0.04 * R, align: 'center', serif: true, tracking: 1.2, mode: ctx.mode, textPen: pens.TE });
      if (level >= 2) O.star(pens.D, cx, cy - 0.46 * R, 0.09 * R, 8, 0.45);
      if (level >= 2) O.star(pens.D, cx, cy + 0.5 * R, 0.09 * R, 8, 0.45);
    }
  } else if (kind === 'eagleGladii') {
    O.eagle(pens.D, box, { level, perch: 'fulmen' });
  } else {
    const eb = O.rect(box.x0, box.y0 + O.rh(box) * 0.2, box.x1, box.y1);
    O.eagle(pens.D, eb, { level, perch: 'bar' });
    O.divider(pens.D, cx, box.y0 + O.rh(box) * 0.08, O.rw(box) * 0.8, 'sprig', level);
  }
}

// ---------------------------------------------------------------------------
// Pila vertical con reintentos
// ---------------------------------------------------------------------------

function layoutStack(items, area) {
  const H = area.y1 - area.y0;
  const gapMin = items.length > 1 ? Math.min(2.2, H * 0.012) : 0;
  let total = items.reduce((a, it) => a + it.h, 0) + gapMin * (items.length - 1);
  if (total > H + 1e-6 || items.some((it) => !it.fits)) return null;
  let extra = H - total;
  // primero crecen los elementos flexibles
  const growers = items.filter((it) => it.grow);
  for (const it of growers) {
    const take = Math.min(extra * 0.7, (it.max ?? it.h) - it.h);
    if (take > 0) {
      it.h += take;
      extra -= take;
    }
  }
  total = H - extra;
  // el resto se reparte entre huecos (justificado vertical)
  const gap = items.length > 1 ? gapMin + extra / (items.length + 1) : 0;
  let top = area.y1 - (items.length > 1 ? extra / (items.length + 1) : extra / 2);
  const placed = [];
  for (const it of items) {
    placed.push({ it, top, bottom: top - it.h });
    top -= it.h + gap;
  }
  return placed;
}

/**
 * Ejecuta un constructor de panel con reducción progresiva (factor k) y
 * omisión de elementos opcionales. Devuelve el informe del panel.
 */
function runPanel(ctx, area, builder) {
  let lastItems = null;
  for (let drop = 0; drop <= 4; drop++) {
    for (let k = 1; k >= 0.3; k *= 0.93) {
      const items = builder(k).filter((it) => !(it.optional && it.optional <= drop));
      lastItems = items;
      const placed = layoutStack(items, area);
      if (placed) {
        const positions = {};
        for (const p of placed) {
          p.it.draw(area.x0, area.x1, p.top, p.top - p.bottom);
          positions[p.it.id] = { top: p.top, bottom: p.bottom };
        }
        return { ok: true, k: Math.round(k * 1000) / 1000, dropped: drop, positions, texts: items.flatMap((i) => i.texts) };
      }
    }
  }
  // No cabe: se dibuja igualmente para poder inspeccionarlo y se marca el fallo.
  const items = lastItems || [];
  let top = area.y1;
  for (const it of items) {
    it.draw(area.x0, area.x1, top, it.h);
    top -= it.h;
  }
  return { ok: false, k: 0.3, dropped: 4, positions: {}, texts: items.flatMap((i) => i.texts), overflow: true };
}

// ---------------------------------------------------------------------------
// Paneles
// ---------------------------------------------------------------------------

function coverPanel(ctx, area) {
  const { content, style, level, base } = ctx;
  const w = area.x1 - area.x0;
  const hasCols = !!style.columns && level >= 2 && w >= 46;
  const cw = hasCols ? Math.min(11 * ctx.s, Math.max(4.5 * ctx.s, w * 0.1)) : 0;
  const colGap = hasCols ? Math.max(1.5, w * 0.035) : 0;
  const innerW = w - 2 * (cw + colGap);
  const lang = content.language;
  return (k) => {
    const items = [];
    items.push(textItem(ctx, content.header, { id: 'header', width: w * 0.94, size: base * 0.66 * k, maxLines: 1, tracking: 2.4 }));
    if (level >= 2) items.push(dividerItem(ctx, w * 0.6, style.divider, 3));
    const emblem = emblemItem(ctx, style.emblem, innerW, k, area.y1 - area.y0);
    emblem.id = 'emblem';
    items.push(emblem);
    const titleText = content.title.la.join(' ');
    items.push({
      ...cartoucheItem(ctx, titleText, innerW, k, { size: base * 1.25, maxLines: 2, tracking: 2.0 }),
      id: 'title',
    });
    if (style.emblem === 'eagleGladii' && level >= 1) {
      const gh = Math.min(innerW * 0.34, 22 * ctx.s) * k;
      items.push({
        id: 'gladii', h: gh, fits: true, optional: 2, texts: [],
        draw(x0, x1, top) {
          const cx = (x0 + x1) / 2;
          O.crossedGladii(ctx.pens.D, O.rect(cx - gh * 0.45, top - gh, cx + gh * 0.45, top));
        },
      });
    }
    items.push(textItem(ctx, content.fiction.la, { id: 'fictLa', layer: 'M', width: innerW, size: base * 0.5 * k, maxLines: 2, serif: false, tracking: 1.5 }));
    if (lang !== 'la') {
      const sub = lang === 'en-la' ? content.title.en : content.title.es;
      items.push(textItem(ctx, sub, { id: 'subtitle', width: innerW, size: base * 0.48 * k, maxLines: 2, serif: false, tracking: 1.4, optional: 2 }));
    }
    items.push(textItem(ctx, content.nombre, { id: 'holder', width: w * 0.9, size: base * 0.82 * k, maxLines: 2, tracking: 1.8, optional: 1 }));
    // Columnas flanqueando emblema y título (se dibujan tras la colocación)
    if (hasCols) items.columns = { cw, colGap };
    return items;
  };
}

function dataPanel(ctx, area) {
  const { content, base } = ctx;
  const w = area.x1 - area.x0;
  return (k) => {
    const items = [];
    items.push(cartoucheItem(ctx, content.labels.dataHeader, w, k, { size: base * 0.62 }));
    content.fields.forEach((f, i) => {
      const label = fitText(f.label, { width: w, size: base * 0.46 * k, minSize: ctx.minText, maxLines: 1, serif: false, tracking: 1.6 });
      const value = fitText(f.value, {
        width: w, size: base * (f.emphasis ? 1.12 : 0.92) * k, minSize: Math.max(ctx.minText, base * 0.5 * k), maxLines: f.max, serif: true, tracking: 1.3,
      });
      const sec = f.secondary
        ? fitText(f.secondary, { width: w, size: base * 0.44 * k, minSize: ctx.minText, maxLines: 2, serif: false, tracking: 1.2, oblique: 10 })
        : null;
      const g1 = base * 0.32 * k;
      const ruleGap = base * 0.38 * k;
      const isLast = i === content.fields.length - 1;
      const h = label.height + g1 + value.height + (sec ? g1 * 0.8 + sec.height : 0) + (isLast ? 0 : ruleGap);
      items.push({
        id: `field-${f.key}`, h, fits: label.fits && value.fits && (!sec || sec.fits), optional: 0,
        texts: [label, value, sec].filter(Boolean).map((t) => ({ text: t.text, layer: 'TEXTO', fits: t.fits, size: t.size, compress: t.compress })),
        draw(x0, x1, top) {
          drawBlock(ctx.pens.T, label, { x: x0, top, align: 'left', serif: false, tracking: 1.6, mode: ctx.mode, textPen: ctx.pens.TE });
          let y = top - label.height - g1;
          drawBlock(ctx.pens.T, value, { x: x0, top: y, align: 'left', serif: true, tracking: 1.3, mode: ctx.mode, textPen: ctx.pens.TE });
          y -= value.height;
          if (sec) {
            y -= g1 * 0.8;
            drawBlock(ctx.pens.T, sec, { x: x0, top: y, align: 'left', serif: false, tracking: 1.2, oblique: 10, mode: ctx.mode, textPen: ctx.pens.TE });
            y -= sec.height;
          }
          if (!isLast) {
            const yr = top - h + ruleGap * 0.35;
            ctx.pens.G.line([x0, yr], [x1, yr]);
          }
        },
      });
    });
    items.push(textItem(ctx, content.labels.provNote, { id: 'provNote', width: w, size: base * 0.4 * k, maxLines: 3, serif: false, tracking: 1.2, align: 'left' }));
    const sealR = Math.min(w * 0.2, 16 * ctx.s);
    if (sealR > 7 * ctx.s) {
      const seal = content.seals[0];
      items.push({
        id: 'seal', h: sealR * 2, fits: true, optional: 1, texts: [{ text: seal.ring, layer: 'TEXTO', fits: true }],
        draw(x0, x1, top) {
          O.seal(ctx.pens.D, ctx.pens.T, x1 - sealR, top - sealR, sealR, seal.ring, seal.center, { level: ctx.level, mode: ctx.mode, textPen: ctx.pens.TE });
        },
      });
    }
    return items;
  };
}

function textPanel(ctx, area) {
  const { content, base, style } = ctx;
  const w = area.x1 - area.x0;
  const lang = content.language;
  const tr = (obj) => (lang === 'la' ? null : lang === 'en-la' ? obj.en : obj.es);
  return (k) => {
    const items = [];
    items.push(cartoucheItem(ctx, content.labels.textHeader, w, k, { size: base * 0.62 }));
    items.push(textItem(ctx, content.motto.la, { id: 'motto', width: w * 0.96, size: base * 1.1 * k, maxLines: 4, tracking: 1.8 }));
    const mt = tr(content.motto);
    if (mt) items.push(textItem(ctx, mt, { id: 'mottoTr', width: w * 0.94, size: base * 0.52 * k, maxLines: 3, serif: false, oblique: 10, optional: 3 }));
    items.push(dividerItem(ctx, w * 0.7, style.divider, 3));
    content.paragraphs.forEach((p, i) => {
      items.push(textItem(ctx, p.la, { id: `par${i}`, width: w * 0.96, size: base * 0.6 * k, maxLines: 7, tracking: 1.3, optional: 2, lineGap: 0.5 }));
      const t = tr(p);
      if (t) items.push(textItem(ctx, t, { id: `par${i}tr`, width: w * 0.96, size: base * 0.46 * k, maxLines: 7, serif: false, oblique: 10, optional: 1, lineGap: 0.5 }));
    });
    const sealR = Math.min(w * 0.19, 15 * ctx.s);
    if (sealR > 7 * ctx.s) {
      const seal = content.seals[Math.min(1, content.seals.length - 1)];
      items.push({
        id: 'seal', h: sealR * 2, fits: true, optional: 1, texts: [{ text: seal.ring, layer: 'TEXTO', fits: true }],
        draw(x0, x1, top) {
          O.seal(ctx.pens.D, ctx.pens.T, (x0 + x1) / 2, top - sealR, sealR, seal.ring, seal.center, { level: ctx.level, mode: ctx.mode, textPen: ctx.pens.TE });
        },
      });
    }
    items.push(textItem(ctx, content.colophon.la, { id: 'colophon', width: w, size: base * 0.42 * k, maxLines: 2, serif: false, tracking: 1.8, optional: 2 }));
    return items;
  };
}

function routePanel(ctx, area) {
  const { content, base, level } = ctx;
  const w = area.x1 - area.x0;
  const lang = content.language;
  return (k) => {
    const items = [];
    items.push(cartoucheItem(ctx, content.labels.routeHeader, w, k, { size: base * 0.62 }));
    const stops = content.route;
    const nameSize = base * 0.78 * k;
    const minH = stops.length * (nameSize * 2.6);
    items.push({
      id: 'route', h: minH, grow: 1, max: Math.max(minH, (area.y1 - area.y0) * 0.82), fits: true, optional: 0,
      texts: stops.map((s) => ({ text: s.name, layer: 'TEXTO', fits: true })),
      draw(x0, x1, top, h) {
        const icon = Math.min(nameSize * 1.9, w * 0.13);
        const xi = x0 + icon * 0.75;
        const xt = xi + icon * 1.05;
        const step = h / stops.length;
        const ys = stops.map((_, i) => top - step * (i + 0.5));
        // calzada: doble línea entre iconos (y miliarios a nivel 3)
        for (let i = 0; i < stops.length - 1; i++) {
          const ya = ys[i] - icon * 0.62;
          const yb = ys[i + 1] + icon * 0.62;
          if (ya - yb < 0.8) continue;
          const off = Math.max(0.45, icon * 0.12);
          ctx.pens.G.line([xi - off, ya], [xi - off, yb]);
          ctx.pens.G.line([xi + off, ya], [xi + off, yb]);
          if (level >= 3) {
            const nT = Math.floor((ya - yb) / (icon * 0.5));
            for (let t = 1; t < nT; t++) {
              const yy = ya - ((ya - yb) * t) / nT;
              ctx.pens.D.line([xi - off * 0.55, yy], [xi + off * 0.55, yy]);
            }
          }
        }
        stops.forEach((s, i) => {
          const y = ys[i];
          const last = i === stops.length - 1;
          if (i === 0) {
            ctx.pens.D.circle([xi, y], icon * 0.42);
            ctx.pens.D.circle([xi, y], icon * 0.2);
          } else if (last && s.name === 'ROMA') O.temple(ctx.pens.D, xi, y, icon * 1.0);
          else if (last) ctx.pens.D.circle([xi, y], icon * 0.42);
          else O.mansio(ctx.pens.D, xi, y, icon * 0.95);
          const name = fitText(s.name, { width: x1 - xt, size: nameSize, minSize: ctx.minText, maxLines: 1, serif: true, tracking: 1.4 });
          const dist = i === 0
            ? (lang === 'es' ? 'ORIGEN' : 'ORIGO')
            : lang === 'es' ? `${s.mp} MILLAS ROMANAS` : `${content.labels.mp} ${s.mpRoman}`;
          const df = fitText(dist, { width: x1 - xt, size: base * 0.44 * k, minSize: ctx.minText, maxLines: 1, serif: false, tracking: 1.4 });
          const blockH = name.height + df.height + nameSize * 0.35;
          const ttop = y + blockH / 2;
          drawBlock(ctx.pens.T, name, { x: xt, top: ttop, align: 'left', serif: true, tracking: 1.4, mode: ctx.mode, textPen: ctx.pens.TE });
          drawBlock(ctx.pens.T, df, { x: xt, top: ttop - name.height - nameSize * 0.35, align: 'left', serif: false, tracking: 1.4, mode: ctx.mode, textPen: ctx.pens.TE });
        });
      },
    });
    const note = lang === 'es' ? 'DISTANCIAS FICTICIAS EN MILLAS ROMANAS' : lang === 'en-la' ? 'FICTIONAL DISTANCES IN ROMAN MILES' : 'DISTANTIAE FICTAE · MILIA PASSVVM';
    items.push(textItem(ctx, note, { id: 'routeNote', width: w, size: base * 0.4 * k, maxLines: 2, serif: false, tracking: 1.4, optional: 2 }));
    return items;
  };
}

function sealsPanel(ctx, area) {
  const { content, base } = ctx;
  const w = area.x1 - area.x0;
  const lang = content.language;
  return (k) => {
    const items = [];
    items.push(cartoucheItem(ctx, content.labels.sealsHeader, w, k, { size: base * 0.62 }));
    const seals = content.seals;
    const R = Math.min(w * 0.235, 20 * ctx.s);
    items.push({
      id: 'sealsGrid', h: R * 4.2 * k, grow: 1, max: R * 5.2, fits: true, optional: 0,
      texts: seals.map((s) => ({ text: s.ring, layer: 'TEXTO', fits: true })),
      draw(x0, x1, top, h) {
        const r = Math.min(R, h / 4.3, w / 4.3);
        const cx = (x0 + x1) / 2;
        const pos = [[cx - r * 1.08, top - r * 1.05], [cx + r * 1.08, top - r * 1.05 - r * 0.9], [cx - r * 0.2, top - h + r * 1.02]];
        seals.slice(0, 3).forEach((s, i) => {
          O.seal(ctx.pens.D, ctx.pens.T, pos[i][0], pos[i][1], r, s.ring, s.center, { level: ctx.level, mode: ctx.mode, textPen: ctx.pens.TE });
        });
      },
    });
    const cap = lang === 'es' ? 'SELLOS FICTICIOS PARA JUEGO Y RECREACIÓN' : lang === 'en-la' ? 'FICTIONAL SEALS FOR GAMES AND REENACTMENT' : 'SIGILLA FICTA AD LVDVM ET MEMORIAM';
    items.push(textItem(ctx, cap, { id: 'sealsCap', width: w, size: base * 0.42 * k, maxLines: 2, serif: false, tracking: 1.4 }));
    return items;
  };
}

function backPanel(ctx, area) {
  const { content, base, style, level } = ctx;
  const w = area.x1 - area.x0;
  const lang = content.language;
  return (k) => {
    const items = [];
    const eh = Math.min(w * 0.42, (area.y1 - area.y0) * 0.26) * k;
    items.push({
      id: 'backEmblem', h: eh, fits: true, optional: 2, texts: [],
      draw(x0, x1, top) {
        const cx = (x0 + x1) / 2;
        const R = eh / 2.62;
        O.laurelWreath(ctx.pens.D, cx, top - eh + 1.4 * R, R, { level });
        O.rosette(ctx.pens.D, cx, top - eh + 1.4 * R, R * 0.45, 8, level);
      },
    });
    items.push(cartoucheItem(ctx, content.labels.backHeader, w, k, { size: base * 0.62 }));
    items.push(textItem(ctx, content.fiction.es, { id: 'backEs', layer: 'M', width: w * 0.94, size: base * 0.86 * k, maxLines: 4, tracking: 1.6 }));
    items.push(dividerItem(ctx, w * 0.5, style.divider, 3));
    items.push(textItem(ctx, content.fiction.la, { id: 'backLa', layer: 'M', width: w * 0.94, size: base * 0.66 * k, maxLines: 3, tracking: 1.6 }));
    if (lang === 'en-la') items.push(textItem(ctx, content.fiction.en, { id: 'backEn', layer: 'M', width: w * 0.94, size: base * 0.58 * k, maxLines: 3, serif: false, tracking: 1.4 }));
    items.push(textItem(ctx, content.colophon.la, { id: 'backCol', width: w, size: base * 0.48 * k, maxLines: 2, tracking: 1.6, optional: 1 }));
    if (lang !== 'la') {
      const t = lang === 'en-la' ? content.colophon.en : content.colophon.es;
      items.push(textItem(ctx, t, { id: 'backColTr', width: w, size: base * 0.4 * k, maxLines: 2, serif: false, oblique: 10, optional: 1 }));
    }
    return items;
  };
}

const PANEL_BUILDERS = { cover: coverPanel, data: dataPanel, text: textPanel, route: routePanel, seals: sealsPanel, back: backPanel };

/** Banda inferior con la marca obligatoria de ficción. Devuelve su borde superior. */
function fictionBand(ctx, inner) {
  const { content, base, s } = ctx;
  const pad = Math.max(0.9, 1.0 * s);
  const w = inner.x1 - inner.x0 - 2 * pad;
  const size = Math.min(2.6 * s, Math.max(1.6 * s, base * 0.5));
  const texts = [content.fiction.es];
  if (content.language === 'en-la') texts.push(content.fiction.en);
  const fits = texts.map((t) => fitText(t, { width: w, size, minSize: Math.max(1.4 * s, ctx.minText), maxLines: 3, serif: false, tracking: 1.4, lineGap: 0.42 }));
  const gap = size * 0.5;
  const textH = fits.reduce((a, f) => a + f.height, 0) + gap * (fits.length - 1);
  const boxH = textH + 2 * pad;
  ctx.pens.M.rect(inner.x0, inner.y0, inner.x1, inner.y0 + boxH);
  let top = inner.y0 + boxH - pad;
  for (const f of fits) {
    drawBlock(ctx.pens.M, f, { x: (inner.x0 + inner.x1) / 2, top, align: 'center', serif: false, tracking: 1.4, mode: 'geometry' });
    top -= f.height + gap;
  }
  return { top: inner.y0 + boxH, texts: fits.map((f) => ({ text: f.text, layer: 'MARCA_FICCION', fits: f.fits, size: f.size, compress: f.compress })) };
}

function buildPanel(ctx, panel, safe) {
  const frameR = O.inset(safe, 0.5 * ctx.s);
  const { inner } = O.drawFrame(ctx.pens.G, ctx.pens.D, frameR, { band: ctx.style.band, level: ctx.level, corner: ctx.style.cornerOrnament });
  const band = fictionBand(ctx, inner);
  const padX = Math.max(1.2, (inner.x1 - inner.x0) * 0.035);
  const area = { x0: inner.x0 + padX, y0: band.top + Math.max(1.5, ctx.base * 0.5), x1: inner.x1 - padX, y1: inner.y1 - Math.max(1.0, ctx.base * 0.3) };
  const builder = PANEL_BUILDERS[panel.kind](ctx, area);
  let colsSpec = null;
  const res = runPanel(ctx, area, (k) => {
    const items = builder(k);
    colsSpec = items.columns || null;
    return items;
  });
  // Columnas de la portada, entre la parte superior del emblema y el título
  if (colsSpec && res.ok && res.positions.emblem && res.positions.title) {
    const yTop = res.positions.emblem.top;
    const yBot = Math.min(res.positions.title.bottom, res.positions.gladii ? res.positions.gladii.bottom : Infinity);
    for (const x of [area.x0, area.x1 - colsSpec.cw]) {
      O.column(ctx.pens.D, O.rect(x, yBot, x + colsSpec.cw, yTop), { order: ctx.style.columns, level: ctx.level });
    }
  }
  return {
    index: panel.index, kind: panel.kind, name: panel.name, ok: res.ok, k: res.k, dropped: res.dropped,
    texts: [...band.texts, ...res.texts], area, inner,
  };
}

/**
 * Construye el diseño completo. Devuelve el Drawing con `meta.panels`
 * (informe de ajuste por panel) para el validador.
 */
export function buildDesign(content, layout, config) {
  const d = createDrawing('tessera', designLayers(config));
  const style = getStyle(config.style);
  const s = config.scale;
  const ctx = {
    d, content, config, style, s,
    level: config.ornament,
    base: config.textSize * s,
    minText: 1.3 * s,
    mode: config.textMode,
    pens: {
      G: d.pen('GRABADO'), D: d.pen('DECORACION'), T: d.pen('TEXTO'), M: d.pen('MARCA_FICCION'),
      TE: config.textMode === 'both' ? d.pen('TEXTO_EDITABLE') : null,
    },
  };

  // Contorno de corte
  d.pen('CORTE').poly(layout.outline.pts, true, layout.outline.bulges);

  // Líneas de plegado
  const fp = d.pen('PLEGADO');
  layout.folds.forEach((f, i) => {
    const a = layout.outline.anchors[i].bottom;
    const b = layout.outline.anchors[i].top;
    const lt = f.dir === 'MONTE' ? 'PLIEGUE_MONTE' : 'PLIEGUE_VALLE';
    if (config.foldLineStyle === 'dashed') {
      // Perforado real: valle = trazo-hueco; monte = trazo-hueco-punto-hueco.
      // Se deja un tramo sin cortar en cada extremo para no debilitar el borde.
      const pattern = f.dir === 'MONTE' ? [3, 1.2, 0.6, 1.2] : [3, 2];
      const period = pattern.reduce((x, y) => x + y, 0) * s;
      const edge = 2 * s;
      const L = b[1] - a[1] - 2 * edge;
      const n = Math.max(1, Math.floor((L + pattern[pattern.length - 1] * s) / period));
      const used = n * period - pattern[pattern.length - 1] * s;
      let y = a[1] + edge + (L - used) / 2;
      for (let k = 0; k < n; k++) {
        for (let j = 0; j < pattern.length; j += 2) {
          const len = pattern[j] * s;
          if (!(k === n - 1 && j > 0 && y + len > b[1] - edge + 1e-9)) {
            const e = fp.line([f.x, y], [f.x, y + len]);
            if (e) e.linetype = 'CONTINUOUS';
          }
          y += len + pattern[j + 1] * s;
        }
      }
    } else {
      const e = fp.line(a, b);
      if (e) e.linetype = lt;
    }
  });

  // Zonas seguras (referencia)
  for (const z of layout.safe) d.pen('MARGEN').rect(z.x0, z.y0, z.x1, z.y1);

  const panels = layout.panels.map((p) => buildPanel(ctx, p, layout.safe[p.index - 1]));
  d.meta = {
    kind: 'design', style: style.id, panels, units: UNIT_INFO[config.units],
    sheet: { width: layout.width, height: layout.height },
  };
  return d;
}
