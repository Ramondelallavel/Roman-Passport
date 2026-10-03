/**
 * Generador del plano de plegado (segundo DXF).
 *
 * Se construye a partir del MISMO objeto `layout` que el diseño principal,
 * por lo que contorno, paneles, márgenes y pliegues coinciden exactamente
 * (el validador lo comprueba cruzando ambos dibujos). Incluye:
 *   - contorno desplegado, líneas de plegado (monte / valle) y zonas seguras
 *   - cotas totales, de cada panel, de posición de pliegues y de márgenes
 *   - rótulos «PLEGAR», flechas de sentido, orden de plegado numerado
 *   - perfil esquemático del plegado, leyenda y cajetín
 */

import { createDrawing, LINETYPES } from '../geometry/designBuilder.js';
import { drawText, measureText, normalizeForFont } from '../geometry/strokeFont.js';
import { UNIT_INFO } from '../config/defaults.js';
import { getStyle } from '../config/styles.js';

export const PLAN_LAYERS = [
  { name: 'CONTORNO', color: 1, linetype: 'CONTINUOUS', lineweight: 0.35, description: 'Contorno desplegado (= capa CORTE del diseño)' },
  { name: 'PLEGADO_MONTE', color: 6, linetype: 'PLIEGUE_MONTE', lineweight: 0.35, description: 'Pliegue en monte' },
  { name: 'PLEGADO_VALLE', color: 3, linetype: 'PLIEGUE_VALLE', lineweight: 0.35, description: 'Pliegue en valle' },
  { name: 'MARGEN', color: 8, linetype: 'MARGEN_PUNTOS', lineweight: 0.18, description: 'Zonas seguras' },
  { name: 'PANELES', color: 5, linetype: 'CONTINUOUS', lineweight: 0.25, description: 'Identificación de paneles' },
  { name: 'COTAS', color: 4, linetype: 'CONTINUOUS', lineweight: 0.18, description: 'Cotas' },
  { name: 'INDICACIONES', color: 30, linetype: 'CONTINUOUS', lineweight: 0.25, description: 'Indicaciones de plegado, flechas y perfil' },
  { name: 'LEYENDA', color: 7, linetype: 'CONTINUOUS', lineweight: 0.25, description: 'Leyenda y orden de plegado' },
  { name: 'CAJETIN', color: 7, linetype: 'CONTINUOUS', lineweight: 0.25, description: 'Cajetín' },
  { name: 'MARCA_FICCION', color: 30, linetype: 'CONTINUOUS', lineweight: 0.25, description: 'Marca de documento ficticio' },
];

const TXT = { title: 4.2, h: 2.6, small: 2.1, tiny: 1.8 };

export function buildFoldPlan(layout, content, config, opts = {}) {
  const layers = PLAN_LAYERS.slice();
  if (config.textMode === 'both') layers.push({ name: 'TEXTO_EDITABLE', color: 7, linetype: 'CONTINUOUS', lineweight: 0.18, plot: false, on: false, description: 'Copia editable de los textos' });
  const d = createDrawing('plano-plegado', layers);
  const unit = UNIT_INFO[config.units];
  const W = layout.width;
  const Hs = layout.height;
  const mode = config.textMode;
  const TE = mode === 'both' ? d.pen('TEXTO_EDITABLE') : null;
  const P = (layer) => d.pen(layer);
  const fmt = (mm) => {
    const v = mm * unit.factor;
    const s = v.toFixed(unit.decimals);
    return s.includes('.') ? s.replace(/0+$/, '').replace(/\.$/, '') : s;
  };
  const text = (layer, str, x, y, size, o = {}) => drawText(P(layer), str, {
    x, y, size, align: o.align || 'left', serif: o.serif ?? false, tracking: o.tracking ?? 1.3, mode, textPen: TE, oblique: o.oblique || 0,
  });
  const vtext = (layer, str, x, y, size, o = {}) => {
    // texto vertical (rotado 90°), x,y = punto central de la línea base
    const pen = P(layer).transform([0, 1, -1, 0, x, y]);
    drawText(pen, str, { x: 0, y: 0, size, align: o.align || 'center', serif: false, tracking: 1.3, mode, textPen: TE ? TE.transform([0, 1, -1, 0, x, y]) : null });
  };
  const tw = (str, size, serif = false) => measureText(normalizeForFont(str), size, { serif, tracking: 1.3 });

  // --- Contorno, pliegues y zonas seguras (idénticos al diseño) -------------
  P('CONTORNO').poly(layout.outline.pts, true, layout.outline.bulges);
  layout.folds.forEach((f, i) => {
    const a = layout.outline.anchors[i].bottom;
    const b = layout.outline.anchors[i].top;
    P(f.dir === 'MONTE' ? 'PLEGADO_MONTE' : 'PLEGADO_VALLE').line(a, b);
  });
  for (const z of layout.safe) P('MARGEN').rect(z.x0, z.y0, z.x1, z.y1);

  // --- Paneles: número y función --------------------------------------------
  layout.panels.forEach((p) => {
    const cx = (p.x0 + p.x1) / 2;
    const cy = Hs * 0.42;
    const r = Math.min(7, p.w * 0.1);
    P('PANELES').circle([cx, cy + r * 0.2], r);
    text('PANELES', `P${p.index}`, cx, cy + r * 0.2 - TXT.title / 2, TXT.title, { align: 'center', serif: true });
    text('PANELES', p.name, cx, cy - r - 5, TXT.h, { align: 'center' });
    text('PANELES', `${fmt(p.w)} × ${fmt(Hs)} ${unit.label}`, cx, cy - r - 9.5, TXT.small, { align: 'center' });
  });

  // --- Rótulos PLEGAR y flechas de sentido ----------------------------------
  layout.folds.forEach((f) => {
    const label = `PLEGAR · ${f.dir}`;
    vtext('INDICACIONES', label, f.x - 1.6, Hs * 0.7, TXT.small, { align: 'center' });
    // flecha curva: el panel de la derecha gira sobre el pliegue
    const ra = Math.min(11, layout.panels[f.index].w * 0.3, layout.panels[f.index - 1].w * 0.3);
    const yA = Hs * 0.86 - ra * 0.4;
    const pen = P('INDICACIONES');
    const pts = [];
    for (let a = 15; a <= 165; a += 5) pts.push([f.x + ra * Math.cos((a * Math.PI) / 180), yA + ra * 0.55 * Math.sin((a * Math.PI) / 180)]);
    if (f.dir === 'MONTE') {
      // trazo discontinuo real (la flecha pasa "por detrás")
      for (let i = 0; i < pts.length - 1; i += 2) pen.line(pts[i], pts[i + 1]);
    } else pen.poly(pts, false);
    const end = pts[pts.length - 1];
    const prev = pts[pts.length - 2];
    const ang = Math.atan2(end[1] - prev[1], end[0] - prev[0]);
    const al = 2.4;
    const aw = 0.9;
    const tip = [end[0] + Math.cos(ang) * al * 0.6, end[1] + Math.sin(ang) * al * 0.6];
    const back = [tip[0] - Math.cos(ang) * al, tip[1] - Math.sin(ang) * al];
    const left = [back[0] - Math.sin(ang) * aw, back[1] + Math.cos(ang) * aw];
    const right = [back[0] + Math.sin(ang) * aw, back[1] - Math.cos(ang) * aw];
    if (f.dir === 'MONTE') pen.poly([left, tip, right], false);
    else pen.poly([left, tip, right], true);
    text('INDICACIONES', f.dir === 'MONTE' ? 'HACIA ATRÁS' : 'HACIA DELANTE', f.x - 1.4, yA + ra * 0.55 + 1.6, TXT.tiny, { align: 'right' });
  });

  // --- Cotas ----------------------------------------------------------------
  const C = P('COTAS');
  const AL = 2.2;
  const AW = 0.75;
  const arrow = (tip, dir) => {
    const [dx, dy] = dir;
    const b = [tip[0] - dx * AL, tip[1] - dy * AL];
    C.poly([tip, [b[0] - dy * AW, b[1] + dx * AW], [b[0] + dy * AW, b[1] - dx * AW]], true);
  };
  const hdim = (x1, x2, y, label, { extFrom = null, extTo = null, textAbove = true } = {}) => {
    if (extFrom !== null) {
      for (const x of [x1, x2]) C.line([x, extFrom], [x, extTo]);
    }
    const span = x2 - x1;
    const lw = tw(label, TXT.small);
    if (span >= 2 * AL + 1.5) {
      C.line([x1, y], [x2, y]);
      arrow([x1, y], [-1, 0]);
      arrow([x2, y], [1, 0]);
      text('COTAS', label, (x1 + x2) / 2, textAbove ? y + 1.0 : y - 1.0 - TXT.small, TXT.small, { align: 'center' });
    } else {
      C.line([x1 - AL - 2, y], [x2 + AL + 2, y]);
      arrow([x1, y], [1, 0]);
      arrow([x2, y], [-1, 0]);
      text('COTAS', label, x2 + AL + 3, y - TXT.small / 2, TXT.small, { align: 'left' });
    }
    return lw;
  };
  const vdim = (y1, y2, x, label, { extFrom = null, extTo = null } = {}) => {
    if (extFrom !== null) {
      for (const y of [y1, y2]) C.line([extFrom, y], [extTo, y]);
    }
    const span = y2 - y1;
    if (span >= 2 * AL + 1.5) {
      C.line([x, y1], [x, y2]);
      arrow([x, y1], [0, -1]);
      arrow([x, y2], [0, 1]);
      vtext('COTAS', label, x - 1.0, (y1 + y2) / 2, TXT.small, { align: 'center' });
    } else {
      C.line([x, y1 - AL - 2], [x, y2 + AL + 2]);
      arrow([x, y1], [0, 1]);
      arrow([x, y2], [0, -1]);
      text('COTAS', label, x + 1.2, y2 + AL + 1.2, TXT.small, { align: 'left' });
    }
  };
  // cadena de paneles (líneas de referencia compartidas, sin duplicados)
  const xs = [0, ...layout.folds.map((f) => f.x), W];
  const yChain = Hs + 7;
  const yTotal = Hs + 15;
  for (const x of xs) C.line([x, Hs + 1.5], [x, yChain + 1.5]);
  layout.panels.forEach((p) => hdim(p.x0, p.x1, yChain, fmt(p.w)));
  C.line([0, yChain + 2.0], [0, yTotal + 1.5]);
  C.line([W, yChain + 2.0], [W, yTotal + 1.5]);
  hdim(0, W, yTotal, `${fmt(W)} ${unit.label}`);
  // altura total
  vdim(0, Hs, -8, `${fmt(Hs)} ${unit.label}`, { extFrom: -1.5, extTo: -9.5 });
  // márgenes de seguridad (en el último panel)
  const last = layout.panels[layout.panels.length - 1];
  const safeLast = layout.safe[layout.safe.length - 1];
  hdim(safeLast.x1, W, Hs * 0.5, fmt(layout.margin));
  vdim(safeLast.y1, Hs, (last.x0 + last.x1) / 2 + 4, fmt(layout.margin));
  text('COTAS', 'MARGEN', safeLast.x1 - 1.5, Hs * 0.5 + 2.2, TXT.tiny, { align: 'right' });

  // --- Orden de plegado bajo cada pliegue -----------------------------------
  const yBadge = -9;
  layout.folds.forEach((f) => {
    const L = P('INDICACIONES');
    L.circle([f.x, yBadge], 3.2);
    text('INDICACIONES', String(f.order), f.x, yBadge - TXT.h / 2, TXT.h, { align: 'center', serif: true });
    text('INDICACIONES', `F${f.index} · ${f.dir}`, f.x, yBadge - 7.5, TXT.small, { align: 'center' });
    text('COTAS', `X = ${fmt(f.x)}`, f.x, yBadge - 11.2, TXT.tiny, { align: 'center' });
  });

  // --- Bloques inferiores: perfil, leyenda/pasos, cajetín --------------------
  let y = yBadge - 18;
  const blockW = Math.max(W, 150);
  // Perfil esquemático
  y = drawProfile(d, layout, { x: 0, top: y, width: Math.min(blockW, 160), text, mode });
  // Leyenda + orden de plegado
  y = drawLegendAndSteps(d, layout, content, config, { x: 0, top: y - 4, width: blockW, text, tw, fmt, unit });
  // Cajetín
  drawTitleBlock(d, layout, content, config, { right: Math.max(W, blockW), top: y - 5, text, tw, fmt, unit, fingerprint: opts.fingerprint });

  d.meta = { kind: 'foldplan', units: unit, sheet: { width: W, height: Hs } };
  return d;
}

function drawProfile(d, layout, { x, top, width, text }) {
  const L = d.pen('INDICACIONES');
  text('LEYENDA', 'PERFIL DE PLEGADO (ESQUEMA SIN ESCALA)', x, top - TXT.h, TXT.h, { serif: false });
  const n = layout.panels.length;
  const phi = 55; // apertura entre paneles (esquema)
  const zig = layout.foldType !== 'roll';
  const seg = Math.min(34, (width * 0.8) / Math.max(2, n * 0.6));
  // Trayectoria con la cara grabada a la izquierda del sentido de avance
  const pts = [[0, 0]];
  let dir = 0;
  const dirs = [];
  for (let i = 0; i < n; i++) {
    const lenK = seg * (layout.panels[i].w / layout.panels[0].w);
    dirs.push(dir);
    const p = pts[pts.length - 1];
    pts.push([p[0] + lenK * Math.cos((dir * Math.PI) / 180), p[1] + lenK * Math.sin((dir * Math.PI) / 180)]);
    if (i < n - 1) {
      const f = layout.folds[i];
      dir += f.dir === 'MONTE' ? -(180 - phi) : 180 - phi;
      if (!zig) dir = dir % 360;
    }
  }
  let bx0 = Infinity;
  let bx1 = -Infinity;
  let by0 = Infinity;
  let by1 = -Infinity;
  for (const [px, py] of pts) {
    bx0 = Math.min(bx0, px);
    bx1 = Math.max(bx1, px);
    by0 = Math.min(by0, py);
    by1 = Math.max(by1, py);
  }
  const ox = x + 8 - bx0;
  const oy = top - TXT.h - 8 - by1;
  const T = pts.map(([px, py]) => [px + ox, py + oy]);
  L.poly(T, false);
  // cara grabada: trazo paralelo a la izquierda de cada panel
  for (let i = 0; i < n; i++) {
    const [ax, ay] = T[i];
    const [bx, by] = T[i + 1];
    const len = Math.hypot(bx - ax, by - ay);
    const ux = (bx - ax) / len;
    const uy = (by - ay) / len;
    const nx = -uy * 1.2;
    const ny = ux * 1.2;
    const s = 0.18;
    L.line([ax + ux * len * s + nx, ay + uy * len * s + ny], [ax + ux * len * (1 - s) + nx, ay + uy * len * (1 - s) + ny]);
    // etiqueta Pk al otro lado
    const mx = (ax + bx) / 2 - nx * 2.8;
    const my = (ay + by) / 2 - ny * 2.8;
    text('INDICACIONES', `P${i + 1}`, mx, my - TXT.tiny / 2, TXT.tiny, { align: 'center' });
  }
  // nodos de pliegue
  for (let i = 1; i < n; i++) L.circle(T[i], 0.9);
  const legendX = x + 8 + (bx1 - bx0) + 12;
  text('LEYENDA', '—— CARA GRABADA (TRAZO PARALELO)', legendX, oy + by1 - TXT.small, TXT.small);
  text('LEYENDA', layout.foldType === 'roll'
    ? 'ENROLLADO: CARA GRABADA HACIA DENTRO'
    : 'ACORDEÓN: P1 QUEDA ENCIMA, CARA GRABADA VISIBLE', legendX, oy + by1 - TXT.small - 4, TXT.small);
  return oy + by0 - 6;
}

function drawLegendAndSteps(d, layout, content, config, { x, top, width, text, fmt, unit }) {
  const Lg = d.pen('LEYENDA');
  // Leyenda de líneas (muestras con tipo de línea y color de entidad)
  text('LEYENDA', 'LEYENDA', x, top - TXT.h, TXT.h, { serif: false });
  const samples = [
    ['CONTINUOUS', 1, 'CONTORNO DE CORTE (CAPA CORTE)'],
    ['PLIEGUE_MONTE', 6, 'PLIEGUE EN MONTE (CRESTA HACIA EL OBSERVADOR)'],
    ['PLIEGUE_VALLE', 3, 'PLIEGUE EN VALLE (HUNDIDO, HACIA DELANTE)'],
    ['MARGEN_PUNTOS', 8, `ZONA SEGURA: ${fmt(layout.margin)} ${unit.label} DESDE CORTE Y PLIEGUES`],
  ];
  let y = top - TXT.h - 5;
  for (const [lt, color, label] of samples) {
    const e = Lg.line([x, y + TXT.small / 2], [x + 16, y + TXT.small / 2]);
    if (e) {
      e.linetype = lt;
      e.color = color;
    }
    text('LEYENDA', label, x + 19, y, TXT.small);
    y -= 4.4;
  }
  // Pasos
  const steps = [];
  steps.push('0. MARCAR TODAS LAS LÍNEAS DE PLEGADO (CAPA PLEGADO A BAJA POTENCIA O CON HENDIDOR) ANTES DE CORTAR EL CONTORNO.');
  const ordered = layout.folds.slice().sort((a, b) => a.order - b.order);
  for (const f of ordered) {
    const right = `P${f.index + 1}`;
    const left = `P${f.index}`;
    const what = f.dir === 'MONTE'
      ? `${right} PASA POR DETRÁS DE ${left}`
      : layout.foldType === 'roll' ? `${right} SE PLIEGA HACIA DELANTE SOBRE ${left} (CARA GRABADA HACIA DENTRO)` : `${right} VUELVE HACIA DELANTE`;
    steps.push(`${f.order}. F${f.index} (X = ${fmt(f.x)} ${unit.label}) — ${f.dir}: ${what}.`);
  }
  steps.push(layout.foldType === 'roll'
    ? `${ordered.length + 1}. CERRAR: LOS PANELES INTERIORES SON ${fmt(layout.compensation)} ${unit.label} MÁS ESTRECHOS POR NIVEL PARA ENCAJAR.`
    : `${ordered.length + 1}. CERRAR EN ACORDEÓN: P1 (PORTADA) QUEDA ENCIMA CON LA CARA GRABADA VISIBLE.`);
  y -= 3;
  text('LEYENDA', 'ORDEN DE PLEGADO', x, y - TXT.h, TXT.h);
  y -= TXT.h + 5;
  const maxW = width;
  for (const s of steps) {
    // reparto manual en líneas que no superen el ancho del bloque
    const words = s.split(' ');
    let line = '';
    for (const wd of words) {
      const cand = line ? `${line} ${wd}` : wd;
      if (measureText(normalizeForFont(cand), TXT.small, { serif: false, tracking: 1.3 }) > maxW && line) {
        text('LEYENDA', line, x, y, TXT.small);
        y -= 3.6;
        line = `   ${wd}`;
      } else line = cand;
    }
    if (line) {
      text('LEYENDA', line, x, y, TXT.small);
      y -= 4.2;
    }
  }
  return y;
}

function drawTitleBlock(d, layout, content, config, { right, top, text, tw, fmt, unit, fingerprint }) {
  const pen = d.pen('CAJETIN');
  const style = getStyle(config.style);
  const rows = [
    ['DOCUMENTO', `${content.title.la.join(' ')} — ${content.nombre}`],
    ['ESTILO', style.name.toUpperCase()],
    ['DIMENSIONES', `${fmt(layout.width)} × ${fmt(layout.height)} ${unit.label} (DESPLEGADO)`],
    ['PANELES', layout.panels.map((p) => fmt(p.w)).join(' + ') + ` ${unit.label}`],
    ['PLEGADO', layout.foldType === 'roll' ? 'ENROLLADO (TODOS VALLE)' : 'ACORDEÓN (MONTE / VALLE ALTERNOS)'],
    ['MARGEN', `${fmt(layout.margin)} ${unit.label} · ESQUINAS R ${fmt(layout.radius)} ${unit.label}`],
    ['ESCALA', `1:1 · COTAS EN ${unit.label.toUpperCase()} · ESCALA GLOBAL ${Math.round(layout.scale * 100)} %`],
    ['VISTA', 'ANVERSO (CARA GRABADA)'],
  ];
  if (fingerprint) rows.push(['HUELLA DXF', fingerprint]);
  const labelW = 26;
  const valueW = Math.max(...rows.map(([, v]) => tw(v, TXT.small))) + 6;
  const W = Math.max(110, labelW + valueW);
  const rowH = 5;
  const titleH = 8;
  const fictH = 9;
  const H = titleH + rows.length * rowH + fictH;
  const x0 = right - W;
  const y1 = top;
  const y0 = top - H;
  pen.rect(x0, y0, right, y1);
  text('CAJETIN', 'PLANO DE PLEGADO', x0 + 3, y1 - titleH + 2.2, TXT.title, { serif: true, tracking: 1.8 });
  let y = y1 - titleH;
  pen.line([x0, y], [right, y]);
  rows.forEach(([k, v], i) => {
    text('CAJETIN', k, x0 + 2, y - rowH + 1.5, TXT.tiny);
    text('CAJETIN', v, x0 + labelW + 2, y - rowH + 1.4, TXT.small);
    y -= rowH;
    if (i < rows.length - 1) pen.line([x0, y], [right, y]);
  });
  pen.line([x0 + labelW, y1 - titleH], [x0 + labelW, y]);
  pen.line([x0, y], [right, y]);
  const msg = content.fiction.es;
  const fs = Math.min(TXT.small, (W - 6) / Math.max(1, tw(msg, 1)));
  text('MARCA_FICCION', msg, (x0 + right) / 2, y0 + (fictH - fs) / 2, fs, { align: 'center' });
  return y0;
}

export { LINETYPES };
