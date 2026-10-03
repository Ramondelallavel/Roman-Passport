/**
 * Validador de geometría. Se ejecuta antes de ofrecer cualquier descarga.
 *
 * Comprueba, entre otras cosas, que el contorno de corte es cerrado y simple
 * (sin autointersecciones), que no hay líneas duplicadas ni superpuestas, que
 * toda la decoración y el texto quedan dentro de las zonas seguras (y por tanto
 * no tocan cortes ni pliegues), que los textos caben, que la marca de ficción
 * está presente en todos los paneles y que el plano de plegado coincide con el
 * diseño.
 */

import { entityBox, emptyBox, bulgePoints } from '../geometry/drawing.js';

export const REQUIRED_LAYERS = ['CORTE', 'GRABADO', 'TEXTO', 'PLEGADO', 'DECORACION', 'MARGEN', 'MARCA_FICCION'];
const ENGRAVE_LAYERS = new Set(['GRABADO', 'TEXTO', 'DECORACION', 'MARCA_FICCION', 'TEXTO_EDITABLE']);
const TOL = 1e-3;

const r3 = (v) => Math.round(v * 1000) / 1000;

function check(list, id, label, status, detail) {
  list.push({ id, label, status, detail });
}

// ---------------------------------------------------------------------------
// Limpieza previa
// ---------------------------------------------------------------------------

function entityKey(e) {
  const p = (pt) => `${r3(pt[0])},${r3(pt[1])}`;
  switch (e.type) {
    case 'LINE': {
      const a = p(e.a);
      const b = p(e.b);
      return `L|${e.layer}|${a < b ? `${a}|${b}` : `${b}|${a}`}`;
    }
    case 'CIRCLE':
      return `C|${e.layer}|${p(e.c)}|${r3(e.r)}`;
    case 'ARC':
      return `A|${e.layer}|${p(e.c)}|${r3(e.r)}|${r3(e.a0)}|${r3(e.a1)}`;
    case 'POLYLINE': {
      const fwd = e.pts.map(p).join(';');
      const bl = (e.bulges || []).map((b) => r3(b)).join(';');
      return `P|${e.layer}|${e.closed ? 1 : 0}|${fwd}|${bl}`;
    }
    case 'TEXT':
      return `T|${e.layer}|${e.text}|${p(e.p)}|${r3(e.h)}|${r3(e.rot || 0)}`;
    default:
      return JSON.stringify(e);
  }
}

/** Elimina entidades duplicadas y degeneradas. Devuelve el nº de eliminadas. */
export function cleanupDrawing(d) {
  const seen = new Set();
  const out = [];
  let duplicates = 0;
  let degenerate = 0;
  for (const e of d.entities) {
    if (e.type === 'LINE' && Math.hypot(e.a[0] - e.b[0], e.a[1] - e.b[1]) < 1e-6) {
      degenerate++;
      continue;
    }
    if (e.type === 'POLYLINE' && e.pts.length < 2) {
      degenerate++;
      continue;
    }
    if ((e.type === 'CIRCLE' || e.type === 'ARC') && !(e.r > 1e-6)) {
      degenerate++;
      continue;
    }
    const k = entityKey(e);
    if (seen.has(k)) {
      duplicates++;
      continue;
    }
    seen.add(k);
    out.push(e);
  }
  d.entities = out;
  return { duplicates, degenerate };
}

// ---------------------------------------------------------------------------
// Utilidades geométricas
// ---------------------------------------------------------------------------

/** Segmentos rectos de una entidad (los arcos se discretizan). */
function segmentsOf(e, tol = 0.02) {
  const segs = [];
  if (e.type === 'LINE') segs.push([e.a, e.b, true]);
  else if (e.type === 'POLYLINE') {
    const n = e.pts.length;
    const count = e.closed ? n : n - 1;
    for (let i = 0; i < count; i++) {
      const a = e.pts[i];
      const b = e.pts[(i + 1) % n];
      const bl = e.bulges ? e.bulges[i] : 0;
      if (bl) {
        const pts = bulgePoints(a, b, bl, tol);
        for (let k = 0; k < pts.length - 1; k++) segs.push([pts[k], pts[k + 1], false]);
      } else segs.push([a, b, true]);
    }
  }
  return segs;
}

function segIntersect(p1, p2, p3, p4) {
  const d = (p2[0] - p1[0]) * (p4[1] - p3[1]) - (p2[1] - p1[1]) * (p4[0] - p3[0]);
  if (Math.abs(d) < 1e-12) return false;
  const t = ((p3[0] - p1[0]) * (p4[1] - p3[1]) - (p3[1] - p1[1]) * (p4[0] - p3[0])) / d;
  const u = ((p3[0] - p1[0]) * (p2[1] - p1[1]) - (p3[1] - p1[1]) * (p2[0] - p1[0])) / d;
  return t > 1e-9 && t < 1 - 1e-9 && u > 1e-9 && u < 1 - 1e-9;
}

/** ¿Tiene la polilínea cerrada autointersecciones? */
function selfIntersections(e) {
  const segs = segmentsOf(e, 0.01);
  const n = segs.length;
  let count = 0;
  for (let i = 0; i < n; i++) {
    for (let j = i + 2; j < n; j++) {
      if (i === 0 && j === n - 1) continue; // tramos adyacentes por el cierre
      if (segIntersect(segs[i][0], segs[i][1], segs[j][0], segs[j][1])) count++;
    }
  }
  return count;
}

function pointOnSegment(p, a, b, tol = TOL) {
  const dx = b[0] - a[0];
  const dy = b[1] - a[1];
  const len2 = dx * dx + dy * dy;
  const t = len2 < 1e-12 ? 0 : Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / len2));
  return Math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy)) <= tol;
}

function pointOnPolyline(p, e) {
  return segmentsOf(e, 0.001).some(([a, b]) => pointOnSegment(p, a, b, 0.01));
}

/** Detecta tramos rectos colineales que se solapan (líneas superpuestas). */
function findOverlaps(entities) {
  const groups = new Map();
  for (const e of entities) {
    if (e.type !== 'LINE' && e.type !== 'POLYLINE') continue;
    for (const [a, b, straight] of segmentsOf(e)) {
      if (!straight) continue;
      const dx = b[0] - a[0];
      const dy = b[1] - a[1];
      const len = Math.hypot(dx, dy);
      if (len < 1e-6) continue;
      let ux = dx / len;
      let uy = dy / len;
      if (ux < -1e-12 || (Math.abs(ux) <= 1e-12 && uy < 0)) {
        ux = -ux;
        uy = -uy;
      }
      const ang = Math.round(Math.atan2(uy, ux) * 1e5);
      const off = Math.round((-uy * a[0] + ux * a[1]) * 500);
      const t0 = ux * a[0] + uy * a[1];
      const t1 = ux * b[0] + uy * b[1];
      const key = `${ang}|${off}`;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push([Math.min(t0, t1), Math.max(t0, t1), e.layer]);
    }
  }
  const overlaps = [];
  for (const [key, list] of groups) {
    if (list.length < 2) continue;
    list.sort((p, q) => p[0] - q[0]);
    let maxEnd = list[0][1];
    for (let i = 1; i < list.length; i++) {
      if (list[i][0] < maxEnd - 0.01) overlaps.push({ key, layers: [list[i][2]], length: Math.min(maxEnd, list[i][1]) - list[i][0] });
      maxEnd = Math.max(maxEnd, list[i][1]);
    }
  }
  return overlaps;
}

const inside = (b, z, tol = TOL) => b.x0 >= z.x0 - tol && b.y0 >= z.y0 - tol && b.x1 <= z.x1 + tol && b.y1 <= z.y1 + tol;

// ---------------------------------------------------------------------------
// Validación del diseño
// ---------------------------------------------------------------------------

export function validateDesign(design, layout, config) {
  const checks = [];
  const ents = design.entities;
  const byLayer = design.countByLayer();

  // 1. Capas
  const missing = REQUIRED_LAYERS.filter((l) => !design.hasLayer(l));
  const orphan = ents.filter((e) => !design.hasLayer(e.layer)).length;
  check(checks, 'layers', 'Capas obligatorias presentes', missing.length || orphan ? 'error' : 'ok',
    missing.length ? `Faltan: ${missing.join(', ')}` : `${REQUIRED_LAYERS.length} capas: ${REQUIRED_LAYERS.join(', ')}`);

  // 2. Coordenadas finitas
  let bad = 0;
  for (const e of ents) {
    const b = entityBox(e);
    if (![b.x0, b.y0, b.x1, b.y1].every(Number.isFinite)) bad++;
  }
  check(checks, 'finite', 'Coordenadas numéricas válidas', bad ? 'error' : 'ok', bad ? `${bad} entidades con valores no finitos` : `${ents.length} entidades revisadas`);

  // 3. Contorno de corte cerrado
  const cut = ents.filter((e) => e.layer === 'CORTE');
  const openCut = cut.filter((e) => !((e.type === 'POLYLINE' && e.closed) || e.type === 'CIRCLE'));
  check(checks, 'cut_closed', 'Contorno de corte cerrado', cut.length && !openCut.length ? 'ok' : 'error',
    cut.length ? (openCut.length ? `${openCut.length} entidades abiertas en CORTE` : `${cut.length} contorno(s) cerrado(s)`) : 'No hay contorno de corte');

  // 4. Sin autointersecciones
  const selfX = cut.filter((e) => e.type === 'POLYLINE').reduce((a, e) => a + selfIntersections(e), 0);
  check(checks, 'cut_simple', 'Contorno de corte sin autointersecciones', selfX ? 'error' : 'ok', selfX ? `${selfX} cruces detectados` : 'Polígono simple');

  // 5. Dimensiones del contorno
  const cb = emptyBox();
  for (const e of cut) entityBox(e, cb);
  const dimOk = Math.abs(cb.x0) < TOL && Math.abs(cb.y0) < TOL && Math.abs(cb.x1 - layout.width) < TOL && Math.abs(cb.y1 - layout.height) < TOL;
  // Ancho esperado calculado de forma independiente a partir de la configuración
  const comp = config.foldType === 'roll' ? config.foldCompensation : 0;
  let expectedW = 0;
  for (let k = 1; k <= config.panels; k++) expectedW += (config.panelWidth - Math.max(0, k - 2) * comp) * config.scale;
  const expectedH = config.height * config.scale;
  const sumOk = Math.abs(layout.width - expectedW) < TOL && Math.abs(layout.height - expectedH) < TOL;
  check(checks, 'cut_dims', 'Medidas exactas del contorno', dimOk && sumOk ? 'ok' : 'error',
    `${r3(cb.x1 - cb.x0)} × ${r3(cb.y1 - cb.y0)} mm (esperado ${layout.width} × ${layout.height} mm)`);

  // 6. Líneas de plegado
  const foldEnts = ents.filter((e) => e.layer === 'PLEGADO');
  let foldProblems = 0;
  const outline = cut[0];
  for (const [i, f] of layout.folds.entries()) {
    const mine = foldEnts.filter((e) => e.type === 'LINE' && Math.abs(e.a[0] - f.x) < TOL && Math.abs(e.b[0] - f.x) < TOL);
    if (!mine.length) foldProblems++;
    if (config.foldLineStyle !== 'dashed') {
      if (mine.length !== 1) foldProblems++;
      else {
        const anc = layout.outline.anchors[i];
        const e = mine[0];
        const ends = [e.a, e.b];
        if (!ends.every((p) => outline && pointOnPolyline(p, outline))) foldProblems++;
        if (!(pointOnSegment(anc.bottom, e.a, e.b) && pointOnSegment(anc.top, e.a, e.b))) foldProblems++;
      }
    } else if (!mine.every((e) => e.a[1] >= -TOL && e.b[1] <= layout.height + TOL)) foldProblems++;
  }
  if (foldEnts.length && foldEnts.some((e) => e.type !== 'LINE')) foldProblems++;
  check(checks, 'folds', 'Líneas de plegado correctas', foldProblems ? 'error' : 'ok',
    foldProblems ? `${foldProblems} problemas en ${layout.folds.length} pliegues`
      : `${layout.folds.length} pliegue(s): ${layout.folds.map((f) => `F${f.index} ${f.dir.toLowerCase()} x=${r3(f.x)}`).join(', ')}`);

  // 7. Zonas seguras: decoración y texto no tocan cortes ni pliegues
  let outside = 0;
  let minClear = Infinity;
  const safe = layout.safe;
  for (const e of ents) {
    if (!ENGRAVE_LAYERS.has(e.layer)) continue;
    const b = entityBox(e);
    const zone = safe.find((z) => inside(b, z));
    if (!zone) {
      outside++;
      continue;
    }
    const panel = layout.panels[zone.index - 1];
    const clear = Math.min(b.x0 - panel.x0, panel.x1 - b.x1, b.y0, layout.height - b.y1);
    minClear = Math.min(minClear, clear);
  }
  check(checks, 'safe_zone', 'Grabado y decoración dentro de la zona segura', outside ? 'error' : 'ok',
    outside ? `${outside} entidades fuera de su panel o tocando cortes/pliegues` : `Holgura mínima a cortes y pliegues: ${r3(minClear)} mm`);

  // 8. Duplicados y solapes
  const keys = new Set();
  let dups = 0;
  for (const e of ents) {
    const k = entityKey(e);
    if (keys.has(k)) dups++;
    keys.add(k);
  }
  const overlaps = findOverlaps(ents.filter((e) => e.layer !== 'MARGEN' && e.layer !== 'TEXTO_EDITABLE'));
  check(checks, 'duplicates', 'Sin líneas duplicadas ni superpuestas', dups || overlaps.length ? 'error' : 'ok',
    dups || overlaps.length ? `${dups} duplicadas, ${overlaps.length} tramos superpuestos` : 'Ningún tramo repetido');

  // 9. Ajuste de textos
  const panels = design.meta.panels || [];
  const texts = panels.flatMap((p) => p.texts);
  const notFit = texts.filter((t) => t.fits === false);
  const overflow = panels.filter((p) => !p.ok);
  const sizes = texts.map((t) => t.size).filter(Boolean);
  const minSize = sizes.length ? Math.min(...sizes) : 0;
  const compressed = texts.filter((t) => t.compress && t.compress < 0.999).length;
  const fitStatus = notFit.length || overflow.length ? 'error' : minSize && minSize < 1.2 ? 'warn' : 'ok';
  check(checks, 'text_fit', 'Textos ajustados a sus paneles', fitStatus,
    notFit.length || overflow.length
      ? `${notFit.length} textos no caben; paneles desbordados: ${overflow.map((p) => `P${p.index}`).join(', ') || 'ninguno'}`
      : `${texts.length} bloques; altura mínima ${r3(minSize)} mm${compressed ? `; ${compressed} con compresión horizontal` : ''}`
      + (panels.some((p) => p.dropped) ? `; elementos opcionales omitidos en ${panels.filter((p) => p.dropped).map((p) => `P${p.index}`).join(', ')}` : ''));

  // 10. Marca de ficción en todos los paneles
  const markPanels = layout.safe.filter((z) => ents.some((e) => e.layer === 'MARCA_FICCION' && inside(entityBox(e), z)));
  const markTexts = texts.filter((t) => t.layer === 'MARCA_FICCION').map((t) => t.text).join(' ');
  const hasPhrase = /DOCUMENTO FICTICIO/.test(markTexts) && /SIN VALIDEZ OFICIAL/.test(markTexts);
  check(checks, 'fiction_mark', 'Marca «DOCUMENTO FICTICIO — SIN VALIDEZ OFICIAL» visible', markPanels.length === layout.panels.length && hasPhrase ? 'ok' : 'error',
    `Presente en ${markPanels.length} de ${layout.panels.length} paneles${hasPhrase ? '' : ' (texto incompleto)'}`);

  // 11. Tamaño mínimo de detalle (aviso)
  let tiny = 0;
  for (const e of ents) {
    if (!ENGRAVE_LAYERS.has(e.layer)) continue;
    if (e.type === 'CIRCLE' && e.r < 0.15) tiny++;
  }
  check(checks, 'min_feature', 'Detalles grabables (≥ 0,3 mm)', tiny ? 'warn' : 'ok', tiny ? `${tiny} círculos menores de 0,3 mm de diámetro` : 'Sin detalles por debajo del umbral');

  const summary = Object.entries(byLayer).map(([k, v]) => `${k}: ${v}`).join(' · ');
  return finalize(checks, { summary });
}

/** Comprueba que el plano de plegado coincide con el diseño principal. */
export function validatePlan(plan, design, layout) {
  const checks = [];
  const outD = design.entities.find((e) => e.layer === 'CORTE');
  const outP = plan.entities.find((e) => e.layer === 'CONTORNO');
  const same = outD && outP && outD.pts.length === outP.pts.length
    && outD.pts.every((p, i) => Math.abs(p[0] - outP.pts[i][0]) < 1e-6 && Math.abs(p[1] - outP.pts[i][1]) < 1e-6)
    && (outD.bulges || []).every((b, i) => Math.abs(b - (outP.bulges || [])[i]) < 1e-9);
  check(checks, 'plan_outline', 'Contorno del plano = contorno de corte del diseño', same ? 'ok' : 'error',
    same ? `${outP.pts.length} vértices idénticos` : 'El contorno no coincide');
  let foldOk = true;
  layout.folds.forEach((f) => {
    const layer = f.dir === 'MONTE' ? 'PLEGADO_MONTE' : 'PLEGADO_VALLE';
    const l = plan.entities.find((e) => e.layer === layer && e.type === 'LINE' && Math.abs(e.a[0] - f.x) < 1e-6 && Math.abs(e.b[0] - f.x) < 1e-6);
    if (!l) foldOk = false;
  });
  check(checks, 'plan_folds', 'Pliegues del plano en las mismas posiciones y sentido', foldOk ? 'ok' : 'error',
    layout.folds.map((f) => `F${f.index}: ${r3(f.x)} mm ${f.dir}`).join(' · ') || 'Sin pliegues');
  const mD = design.entities.filter((e) => e.layer === 'MARGEN').map((e) => entityBox(e));
  const mP = plan.entities.filter((e) => e.layer === 'MARGEN').map((e) => entityBox(e));
  const mOk = mD.length === mP.length && mD.every((b, i) => ['x0', 'y0', 'x1', 'y1'].every((k) => Math.abs(b[k] - mP[i][k]) < 1e-6));
  check(checks, 'plan_margins', 'Márgenes del plano = zonas seguras del diseño', mOk ? 'ok' : 'error', `${mP.length} zonas`);
  const planOutline = plan.entities.filter((e) => e.layer === 'CONTORNO');
  check(checks, 'plan_closed', 'Contorno del plano cerrado', planOutline.length === 1 && planOutline[0].closed ? 'ok' : 'error', `${planOutline.length} contorno(s)`);
  const keys = new Set();
  let dups = 0;
  for (const e of plan.entities) {
    const k = entityKey(e);
    if (keys.has(k)) dups++;
    keys.add(k);
  }
  check(checks, 'plan_duplicates', 'Plano sin entidades duplicadas', dups ? 'error' : 'ok', `${plan.entities.length} entidades`);
  return finalize(checks);
}

function finalize(checks, extra = {}) {
  const errors = checks.filter((c) => c.status === 'error');
  const warnings = checks.filter((c) => c.status === 'warn');
  return { ok: errors.length === 0, checks, errors, warnings, ...extra };
}
