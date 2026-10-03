/**
 * Cálculo automático de la hoja desplegada: paneles, líneas de plegado,
 * márgenes de seguridad y contorno de corte. Todas las medidas se calculan a
 * partir de la configuración y ya incluyen la escala global.
 *
 * Sistema de coordenadas: origen en la esquina inferior izquierda de la hoja
 * desplegada, X hacia la derecha, Y hacia arriba, en milímetros.
 */

import { panelKinds, PANEL_NAMES } from '../content/contentGenerator.js';

const r4 = (v) => Math.round(v * 10000) / 10000;

/**
 * Plegado en acordeón (zigzag): pliegues alternos MONTE/VALLE, paneles iguales.
 *   P1 queda encima con la cara grabada a la vista (portada).
 * Plegado enrollado (roll): todos VALLE (cara grabada hacia dentro, como un
 *   díptico romano); los paneles interiores se estrechan `foldCompensation`
 *   por nivel para que encajen al cerrar.
 */
export function computeLayout(config) {
  const s = config.scale;
  const n = config.panels;
  const H = r4(config.height * s);
  const comp = config.foldType === 'roll' ? config.foldCompensation : 0;
  const widths = [];
  for (let k = 1; k <= n; k++) widths.push(r4((config.panelWidth - Math.max(0, k - 2) * comp) * s));
  const kinds = panelKinds(n);
  const panels = [];
  let x = 0;
  widths.forEach((w, i) => {
    panels.push({ index: i + 1, x0: r4(x), x1: r4(x + w), w, kind: kinds[i], name: PANEL_NAMES[kinds[i]] });
    x += w;
  });
  const W = r4(x);
  const margin = r4(config.margin * s);
  const folds = [];
  for (let i = 1; i < n; i++) {
    const dir = config.foldType === 'roll' ? 'VALLE' : i % 2 === 1 ? 'MONTE' : 'VALLE';
    folds.push({ index: i, x: panels[i - 1].x1, dir, between: [i, i + 1] });
  }
  // Orden de plegado
  if (config.foldType === 'roll') {
    folds.slice().reverse().forEach((f, k) => { f.order = k + 1; });
  } else {
    folds.forEach((f, k) => { f.order = k + 1; });
  }
  const safe = panels.map((p) => ({ index: p.index, x0: r4(p.x0 + margin), y0: margin, x1: r4(p.x1 - margin), y1: r4(H - margin) }));
  const radius = r4(Math.min(config.cornerRadius * s, H / 4, widths[0] / 4, widths[n - 1] / 4));
  const notch = config.foldNotches ? { depth: r4(Math.min(1.4 * s, margin * 0.5)), halfWidth: r4(Math.min(1.1 * s, margin * 0.4)) } : null;
  const outline = buildOutline(W, H, radius, folds, notch);
  return {
    width: W, height: H, panels, folds, margin, safe, radius, notch, outline,
    foldType: config.foldType, compensation: r4(comp * s), scale: s,
  };
}

/**
 * Contorno de corte como polilínea cerrada en sentido antihorario, con
 * esquinas redondeadas (bulges exactos) y, opcionalmente, muescas en V en los
 * extremos de cada pliegue. Devuelve { pts, bulges } y los puntos de anclaje
 * de cada pliegue (extremos inferior/superior).
 */
function buildOutline(W, H, r, folds, notch) {
  const k = Math.tan(Math.PI / 8);
  const pts = [];
  const bulges = [];
  const push = (p, b = 0) => {
    pts.push([r4(p[0]), r4(p[1])]);
    bulges.push(b);
  };
  const anchors = folds.map(() => ({ bottom: null, top: null }));
  // Borde inferior (izquierda → derecha)
  push([r, 0]);
  folds.forEach((f, i) => {
    if (notch) {
      push([f.x - notch.halfWidth, 0]);
      push([f.x, notch.depth]);
      push([f.x + notch.halfWidth, 0]);
      anchors[i].bottom = [f.x, notch.depth];
    } else anchors[i].bottom = [f.x, 0];
  });
  if (r > 0) {
    push([W - r, 0], k);
    push([W, r]);
    push([W, H - r], k);
    push([W - r, H]);
  } else {
    push([W, 0]);
    push([W, H]);
  }
  // Borde superior (derecha → izquierda)
  folds.slice().reverse().forEach((f) => {
    const i = folds.indexOf(f);
    if (notch) {
      push([f.x + notch.halfWidth, H]);
      push([f.x, H - notch.depth]);
      push([f.x - notch.halfWidth, H]);
      anchors[i].top = [f.x, H - notch.depth];
    } else anchors[i].top = [f.x, H];
  });
  if (r > 0) {
    push([r, H], k);
    push([0, H - r]);
    push([0, r], k);
    // el último tramo (0,r) → (r,0) es el arco inferior izquierdo
  } else {
    push([0, H]);
    push([0, 0]);
    // quitar el primer punto duplicado de esquina
  }
  if (r <= 0) {
    // con r = 0 el primer punto es (0,0) repetido: reordenar
    pts.shift();
    bulges.shift();
  }
  return { pts, bulges, anchors };
}

/** Resumen legible de la hoja (para la ficha y el plano). */
export function describeLayout(layout, unitInfo) {
  const u = (v) => (v * unitInfo.factor).toFixed(unitInfo.decimals).replace(/\.0+$/, '').replace(/(\.\d*?)0+$/, '$1');
  return {
    total: `${u(layout.width)} × ${u(layout.height)} ${unitInfo.label}`,
    panels: layout.panels.map((p) => `P${p.index} ${u(p.w)} ${unitInfo.label}`).join(' · '),
    folds: layout.folds.map((f) => `F${f.index} x=${u(f.x)} ${f.dir}`).join(' · '),
  };
}
