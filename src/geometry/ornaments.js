/**
 * Biblioteca de motivos decorativos romanos, dibujados como geometría vectorial
 * limpia (polilíneas, arcos y círculos) apta para grabado:
 *
 *   cenefas: greca/meandro, dentículos, contario (cuentas y carretes),
 *            ovas y dardos, marco cóncavo (pergamino), marco biselado (tabula)
 *   corona de laurel con lazo, águila (aquila) sobre barra o rayo (fulmen),
 *   columnas jónica y dórica, rosetas, hederae, tabula ansata, sellos
 *   ficticios con texto circular, gladios cruzados, iconos de itinerario.
 *
 * Reglas de diseño para fabricación:
 *   - ningún motivo comparte segmentos colineales con otro (sin duplicados);
 *   - todos los contornos cerrados se emiten como polilíneas cerradas;
 *   - cada motivo se mantiene dentro de la caja que se le asigna.
 */

import { Drawing, IDENTITY, translation, scaling, multiply } from './drawing.js';
import { drawText, drawTextOnArc } from './strokeFont.js';
import { fitText, drawBlock } from './textLayout.js';

const D2R = Math.PI / 180;
const polar = (cx, cy, r, deg) => [cx + r * Math.cos(deg * D2R), cy + r * Math.sin(deg * D2R)];

export const rect = (x0, y0, x1, y1) => ({ x0, y0, x1, y1 });
export const inset = (R, d, dy = d) => ({ x0: R.x0 + d, y0: R.y0 + dy, x1: R.x1 - d, y1: R.y1 - dy });
export const rw = (R) => R.x1 - R.x0;
export const rh = (R) => R.y1 - R.y0;
export const rcx = (R) => (R.x0 + R.x1) / 2;
export const rcy = (R) => (R.y0 + R.y1) / 2;

// ---------------------------------------------------------------------------
// Pequeños motivos
// ---------------------------------------------------------------------------

/** Hoja tipo "vesica" (dos arcos) desde la base `b` en dirección `deg`. */
export function leaf(pen, b, deg, len, widthRatio = 0.36, vein = false) {
  const t = polar(b[0], b[1], len, deg);
  pen.poly([b, t], true, [widthRatio, widthRatio]);
  if (vein) pen.line(polar(b[0], b[1], len * 0.14, deg), polar(b[0], b[1], len * 0.78, deg));
}

/** Roseta de n pétalos con botón central. */
export function rosette(pen, cx, cy, R, petals = 8, level = 2) {
  const rc = R * 0.24;
  pen.circle([cx, cy], rc);
  for (let i = 0; i < petals; i++) {
    const a = 90 + (360 / petals) * i;
    leaf(pen, polar(cx, cy, rc + R * 0.08, a), a, R * 0.66, petals > 6 ? 0.42 : 0.5);
  }
  if (level >= 3) pen.circle([cx, cy], rc * 0.42);
}

/** Hoja de hiedra (hedera) orientada `deg` (0 = punta hacia abajo). */
export function hedera(pen, cx, cy, size, deg = 0) {
  const s = size / 6;
  const local = pen.with(pen.layer, multiply(translation(cx, cy), multiply(rotM(deg), scaling(s))));
  const pts = [];
  const N = 40;
  for (let i = 0; i < N; i++) {
    const t = (i / N) * Math.PI * 2;
    const x = 16 * Math.sin(t) ** 3;
    const y = 13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t);
    pts.push([x * 0.1875, y * 0.1875 + 0.4]);
  }
  local.poly(pts, true);
  // tallo curvado que sale de la escotadura superior
  local.smooth([[0, 1.3], [0.25, 2.6], [1.3, 3.15], [2.2, 2.75]]);
}

function rotM(deg) {
  const r = deg * D2R;
  return [Math.cos(r), Math.sin(r), -Math.sin(r), Math.cos(r), 0, 0];
}

/** Estrella de n puntas (contorno cerrado). */
export function star(pen, cx, cy, R, n = 8, inner = 0.45) {
  const pts = [];
  for (let i = 0; i < n * 2; i++) {
    const r = i % 2 === 0 ? R : R * inner;
    pts.push(polar(cx, cy, r, 90 + (180 / n) * i));
  }
  pen.poly(pts, true);
}

/** Rombo pequeño (separador). */
export function diamond(pen, cx, cy, w, h) {
  pen.poly([[cx - w / 2, cy], [cx, cy - h / 2], [cx + w / 2, cy], [cx, cy + h / 2]], true);
}

// ---------------------------------------------------------------------------
// Cenefas (marcos)
// ---------------------------------------------------------------------------

/**
 * Mapea un lado del anillo de la cenefa a coordenadas locales (u: a lo largo,
 * v: hacia el interior). Todas las caras usan la misma orientación, de modo que
 * el motivo "gira" alrededor del marco como en un mosaico.
 */
function sidePens(pen, R, bw) {
  const L = [
    { o: [R.x0 + bw, R.y1], u: [1, 0], v: [0, -1], len: rw(R) - 2 * bw }, // superior
    { o: [R.x1, R.y1 - bw], u: [0, -1], v: [-1, 0], len: rh(R) - 2 * bw }, // derecho
    { o: [R.x1 - bw, R.y0], u: [-1, 0], v: [0, 1], len: rw(R) - 2 * bw }, // inferior
    { o: [R.x0, R.y0 + bw], u: [0, 1], v: [1, 0], len: rh(R) - 2 * bw }, // izquierdo
  ];
  return L.map((s) => ({ pen: pen.transform([s.u[0], s.u[1], s.v[0], s.v[1], s.o[0], s.o[1]]), len: s.len }));
}

function cornerSquares(pen, R, bw) {
  // Cuadrados de esquina: sólo los dos lados interiores (los exteriores ya
  // pertenecen a los rectángulos del marco).
  const C = [
    [R.x0, R.y1, 1, -1], [R.x1, R.y1, -1, -1], [R.x1, R.y0, -1, 1], [R.x0, R.y0, 1, 1],
  ];
  return C.map(([x, y, sx, sy]) => {
    const ix = x + sx * bw;
    const iy = y + sy * bw;
    pen.line([ix, y], [ix, iy]);
    pen.line([x, iy], [ix, iy]);
    return [x + (sx * bw) / 2, y + (sy * bw) / 2];
  });
}

function meanderSide(p, len, bw) {
  const g = bw * 0.2; // holgura respecto a las líneas del marco
  const h = bw - 2 * g;
  const cell = h / 3;
  const usable = len - 2 * g;
  const n = Math.max(1, Math.round(usable / (4 * cell)));
  const cx = usable / (4 * n);
  const pts = [];
  for (let k = 0; k < n; k++) {
    const ox = g + k * 4 * cx;
    const unit = [[0, 0], [0, 3], [3, 3], [3, 1], [2, 1], [2, 2], [1, 2], [1, 0]];
    for (const [ux, uy] of unit) pts.push([ox + ux * cx, g + uy * cell]);
  }
  pts.push([g + 4 * n * cx, g]);
  pts.push([g + 4 * n * cx, g + 3 * cell]);
  p.poly(pts, false);
}

function dentilSide(p, len, bw) {
  const g = bw * 0.2;
  const h = bw - 2 * g;
  const tw = h * 0.62;
  const gap = tw * 0.6;
  const usable = len - 2 * g;
  const n = Math.max(1, Math.floor((usable + gap) / (tw + gap)));
  const real = (usable - (n - 1) * gap) / n;
  for (let k = 0; k < n; k++) {
    const x = g + k * (real + gap);
    p.rect(x, g, x + real, g + h);
  }
}

function beadReelSide(p, len, bw) {
  const v = bw / 2;
  const rb = bw * 0.2;
  const rx = bw * 0.42;
  const ry = bw * 0.15;
  const gap = bw * 0.14;
  const period = 2 * rb + 2 * rx + 2 * gap;
  const usable = len - 2 * gap;
  const n = Math.max(1, Math.round(usable / period));
  const scale = usable / (n * period);
  for (let k = 0; k < n; k++) {
    const x0 = gap + k * period * scale;
    p.ellipse([x0 + (gap / 2 + rx) * scale, v], rx * scale, ry);
    p.circle([x0 + (gap + 2 * rx + gap / 2 + rb) * scale, v], rb);
  }
}

function eggDartSide(p, len, bw) {
  const rx = bw * 0.24;
  const ry = bw * 0.3;
  const gap = bw * 0.18;
  const period = 2 * (rx + bw * 0.1) + gap * 2;
  const n = Math.max(1, Math.round(len / period));
  const sc = len / (n * period);
  for (let k = 0; k < n; k++) {
    const cx = (k + 0.5) * period * sc;
    const cy = bw * 0.52;
    p.ellipse([cx, cy], rx, ry); // ovo
    // concha en U abierta hacia el borde exterior (v = 0)
    p.poly(p.ellPts(cx, cy - bw * 0.02, rx + bw * 0.1, ry + bw * 0.12, 180, 360).map(([x, y]) => [x, Math.max(y, bw * 0.12)]), false);
    // dardo entre ovos
    const dx = k * period * sc;
    if (k > 0) {
      p.line([dx, bw * 0.12], [dx, bw * 0.7]);
      p.poly([[dx - bw * 0.08, bw * 0.62], [dx, bw * 0.84], [dx + bw * 0.08, bw * 0.62]], true);
    }
  }
}

/** Esquinas cóncavas: rectángulo con cuartos de círculo hacia dentro. */
export function concaveRect(pen, R, rc) {
  const k = -Math.tan(Math.PI / 8); // cuarto de círculo cóncavo
  pen.poly(
    [
      [R.x0 + rc, R.y0], [R.x1 - rc, R.y0], [R.x1, R.y0 + rc], [R.x1, R.y1 - rc], [R.x1 - rc, R.y1], [R.x0 + rc, R.y1],
      [R.x0, R.y1 - rc], [R.x0, R.y0 + rc],
    ],
    true,
    [0, k, 0, k, 0, k, 0, k],
  );
}

/**
 * Dibuja el marco de un panel y devuelve el rectángulo útil interior.
 *   penG → capa GRABADO (líneas del marco)   penD → capa DECORACION (cenefa)
 */
export function drawFrame(penG, penD, R, { band, level, corner }) {
  const unit = Math.min(rw(R), rh(R)) / 80;
  if (level <= 0) {
    penG.rect(R.x0, R.y0, R.x1, R.y1);
    return { inner: inset(R, 2.2), bandWidth: 0 };
  }
  if (band === 'concave') {
    const gap = Math.max(1.3, 1.6 * unit);
    const rc = Math.max(2.4, 3.4 * unit);
    penG.rect(R.x0, R.y0, R.x1, R.y1);
    const Ri = inset(R, gap);
    concaveRect(penG, Ri, rc);
    if (level >= 2) {
      // Hedera dentro de cada recorte cóncavo, con la punta hacia la esquina
      for (const [x, y] of [[Ri.x0, Ri.y1], [Ri.x1, Ri.y1], [Ri.x1, Ri.y0], [Ri.x0, Ri.y0]]) {
        const dirx = x === Ri.x0 ? 1 : -1;
        const diry = y === Ri.y0 ? 1 : -1;
        const tipDeg = (Math.atan2(-diry, -dirx) * 180) / Math.PI;
        hedera(penD, x + dirx * rc * 0.36, y + diry * rc * 0.36, rc * 0.62, tipDeg + 90);
      }
    }
    let inner = inset(Ri, rc + 0.6);
    if (level >= 3) {
      const R3 = inset(Ri, 1.1);
      concaveRect(penG, R3, rc - 1.1 > 0.6 ? rc - 1.1 : 0.6);
      inner = inset(Ri, rc + 0.9);
    }
    return { inner, bandWidth: gap };
  }

  if (level === 1) {
    penG.rect(R.x0, R.y0, R.x1, R.y1);
    const Ri = inset(R, Math.max(1.1, 1.3 * unit));
    penG.rect(Ri.x0, Ri.y0, Ri.x1, Ri.y1);
    return { inner: inset(Ri, 1.6), bandWidth: rw(R) - rw(Ri) };
  }

  // level >= 2: cenefa completa
  const bw = Math.min(7, Math.max(3.4, 4.4 * unit));
  penG.rect(R.x0, R.y0, R.x1, R.y1);
  const Ri = inset(R, bw);
  penG.rect(Ri.x0, Ri.y0, Ri.x1, Ri.y1);

  if (band === 'bevel') {
    const Rm = inset(R, bw * 0.5);
    penG.rect(Rm.x0, Rm.y0, Rm.x1, Rm.y1);
    // ingletes: diagonales de esquina (efecto de moldura biselada)
    for (const [ax, ay, bx, by] of [[R.x0, R.y0, Ri.x0, Ri.y0], [R.x1, R.y0, Ri.x1, Ri.y0], [R.x1, R.y1, Ri.x1, Ri.y1], [R.x0, R.y1, Ri.x0, Ri.y1]]) {
      penD.line([ax, ay], [bx, by]);
    }
    if (level >= 3) {
      // remaches en el centro de cada lado de la moldura
      const rr = bw * 0.14;
      for (const [x, y] of [[rcx(R), R.y1 - bw * 0.25], [rcx(R), R.y0 + bw * 0.25], [R.x0 + bw * 0.25, rcy(R)], [R.x1 - bw * 0.25, rcy(R)]]) {
        penD.circle([x, y], rr);
      }
    }
  } else {
    const sides = sidePens(penD, R, bw);
    if (band === 'meander') {
      const centers = cornerSquares(penD, R, bw);
      for (const s of sides) meanderSide(s.pen, s.len, bw);
      for (const [x, y] of centers) {
        if (corner === 'rosette' && level >= 3) rosette(penD, x, y, bw * 0.36, 4, 2);
        else penD.circle([x, y], bw * 0.22);
      }
    } else if (band === 'dentil') {
      const centers = cornerSquares(penD, R, bw);
      for (const s of sides) dentilSide(s.pen, s.len, bw);
      for (const [x, y] of centers) {
        const q = bw * 0.26;
        penD.rect(x - q, y - q, x + q, y + q);
        if (level >= 3) penD.circle([x, y], q * 0.55);
      }
    } else if (band === 'beadReel') {
      for (const s of sides) beadReelSide(s.pen, s.len, bw);
      const centers = [[R.x0 + bw / 2, R.y1 - bw / 2], [R.x1 - bw / 2, R.y1 - bw / 2], [R.x1 - bw / 2, R.y0 + bw / 2], [R.x0 + bw / 2, R.y0 + bw / 2]];
      for (const [x, y] of centers) {
        if (level >= 3) rosette(penD, x, y, bw * 0.4, 6, 2);
        else penD.circle([x, y], bw * 0.3);
      }
    } else if (band === 'eggDart') {
      for (const s of sides) eggDartSide(s.pen, s.len, bw);
    }
  }
  let inner = inset(Ri, 1.8);
  if (level >= 3) {
    const R3 = inset(Ri, 1.0);
    penG.rect(R3.x0, R3.y0, R3.x1, R3.y1);
    inner = inset(Ri, 2.6);
  }
  return { inner, bandWidth: bw };
}

// ---------------------------------------------------------------------------
// Corona de laurel
// ---------------------------------------------------------------------------

/**
 * Corona de laurel centrada en (cx, cy) de radio R (radio del tallo).
 * La caja ocupada es aprox. [cx ± 1.22R] × [cy − 1.38R, cy + 1.2R].
 */
export function laurelWreath(pen, cx, cy, R, { level = 2, openDeg = 56, ribbon = true } = {}) {
  const leafLen = R * 0.34;
  const branch = (sign) => {
    // sign = +1 rama izquierda (ángulo decreciente desde abajo hasta arriba),
    // sign = −1 rama derecha (ángulo creciente, pasando por 360°).
    const a0 = sign > 0 ? 258 : 282;
    const a1 = sign > 0 ? 90 + openDeg / 2 : 450 - openDeg / 2;
    const stemPts = pen.arcPts(cx, cy, R, Math.min(a0, a1), Math.max(a0, a1));
    pen.poly(stemPts, false);
    const span = Math.abs(a1 - a0);
    const n = Math.max(6, Math.round((span * D2R * R) / (leafLen * 0.58)));
    for (let k = 0; k < n; k++) {
      const t = k / n;
      const a = a0 + (a1 - a0) * t;
      const sf = 1 - 0.32 * t;
      const base = polar(cx, cy, R, a);
      const tang = sign > 0 ? a - 90 : a + 90; // dirección de avance de la rama
      const dir = k % 2 === 0 ? tang + sign * 34 : tang - sign * 34; // hoja exterior / interior
      leaf(pen, base, dir, leafLen * sf, 0.36, level >= 3);
    }
    // hoja terminal en la punta de la rama
    leaf(pen, polar(cx, cy, R, a1), sign > 0 ? a1 - 90 : a1 + 90, leafLen * 0.7, 0.36, level >= 3);
  };
  branch(1);
  branch(-1);
  if (ribbon) {
    const ky = cy - R;
    const kw = R * 0.075;
    pen.ellipse([cx, ky], kw, kw * 0.8);
    // lazadas
    for (const s of [-1, 1]) {
      const lp = [[cx + s * kw, ky + kw * 0.2], [cx + s * R * 0.16, ky + R * 0.1], [cx + s * R * 0.24, ky + R * 0.02], [cx + s * R * 0.2, ky - R * 0.07], [cx + s * kw, ky - kw * 0.3]];
      pen.smooth(lp, false);
      // cintas colgantes con extremo en cola de golondrina
      const tl = [
        [cx + s * kw * 0.5, ky - kw * 0.75], [cx + s * R * 0.1, ky - R * 0.2], [cx + s * R * 0.2, ky - R * 0.34],
      ];
      pen.smooth(tl, false);
      const tr = [
        [cx + s * kw * 0.1, ky - kw * 0.8], [cx + s * R * 0.03, ky - R * 0.22], [cx + s * R * 0.1, ky - R * 0.37],
      ];
      pen.smooth(tr, false);
      pen.poly([tl[2], [cx + s * R * 0.13, ky - R * 0.31], tr[2]], false);
    }
  }
}

// ---------------------------------------------------------------------------
// Águila
// ---------------------------------------------------------------------------

const EAGLE_BODY = [
  [50, 27.5], [56.5, 29.5], [59.2, 36], [59.6, 44], [58.6, 52], [56.6, 58.5], [55.6, 63.5], [56.8, 68.5], [57.2, 73],
  [56.0, 77.2], [53.6, 79.6], [50.0, 80.5], [46.5, 79.9], [44.0, 78.5], [42.2, 77.7], [40.0, 77.5], [37.7, 76.5],
  [36.1, 74.5], [35.7, 72.6], [36.5, 71.5], [37.2, 72.9], [38.7, 73.4], [40.6, 72.9], [42.6, 72.3], [43.5, 70.4],
  [43.9, 66.5], [43.3, 61.5], [41.6, 57.5], [40.6, 52], [40.4, 44], [40.8, 36], [43.5, 29.5],
];

function eagleLocal(pen, level, perch) {
  // Cuerpo, cuello y cabeza (contorno cerrado suave) con pico ganchudo
  pen.smooth(EAGLE_BODY, true);
  pen.circle([47.2, 76.0], 0.95); // ojo
  pen.poly([[49.8, 77.4], [47.6, 77.6], [45.0, 77.0]], false); // arco superciliar
  if (level >= 2) pen.poly([[42.4, 74.6], [39.2, 74.5]], false); // comisura del pico
  if (level >= 2) {
    // plumaje del pecho: escamas
    for (let row = 0; row < 3; row++) {
      const y = 50 - row * 6;
      const xs = row === 1 ? [46.2, 50, 53.8] : [48.1, 51.9];
      for (const x of xs) pen.arc([x, y + 1.6], 1.9, 200, 340);
    }
  }
  const wing = (p) => {
    const S = [34, 56];
    const ALPHA = [100, 116, 132, 148, 164, 180, 196];
    const LEN = [40, 39, 37, 34, 31, 27.5, 23.5];
    const hw = 6.6;
    const r0 = 14.8;
    ALPHA.forEach((a, i) => {
      const L = LEN[i];
      // pluma remera apuntada: raíz → flancos → punta
      const A = polar(S[0], S[1], r0, a - hw);
      const B = polar(S[0], S[1], L * 0.74, a - hw);
      const T = polar(S[0], S[1], L, a + 1.5);
      const C = polar(S[0], S[1], L * 0.74, a + hw);
      const Dd = polar(S[0], S[1], r0, a + hw);
      p.poly([A, B, T, C, Dd], true, [0, 0.14, 0.14, 0, 0]);
      if (level >= 3) p.line(polar(S[0], S[1], r0 + 1.6, a), polar(S[0], S[1], L * 0.8, a + 0.6));
    });
    // borde de ataque del ala y coberteras en escamas
    const rc = 12.6;
    const first = ALPHA[0] - 8;
    const last = ALPHA[ALPHA.length - 1] + 8;
    const step = (last - first) / ALPHA.length;
    const pts = [[41.7, 57.6]];
    const bl = [0];
    for (let k = 0; k <= ALPHA.length; k++) {
      pts.push(polar(S[0], S[1], rc, first + k * step));
      bl.push(k < ALPHA.length ? 0.42 : 0);
    }
    pts.push([40.55, 47.5]);
    bl.push(0);
    p.poly(pts, false, bl);
    if (level >= 2) {
      const rc2 = 7.4;
      const pts2 = [];
      const bl2 = [];
      const n2 = ALPHA.length - 1;
      for (let k = 0; k <= n2; k++) {
        pts2.push(polar(S[0], S[1], rc2, first + step / 2 + k * step));
        bl2.push(k < n2 ? 0.5 : 0);
      }
      p.poly(pts2, false, bl2);
    }
  };
  wing(pen);
  wing(pen.mirrorX(50));

  // Cola en abanico (plumas apuntadas)
  const T0 = [50, 38.5];
  const TA = [246, 258, 270, 282, 294];
  const TL = [17, 18.5, 19.5, 18.5, 17];
  TA.forEach((a, i) => {
    const hw = 5;
    const L = TL[i];
    const A = polar(T0[0], T0[1], 11.5, a - hw);
    const B = polar(T0[0], T0[1], L * 0.82, a - hw);
    const T = polar(T0[0], T0[1], L, a);
    const C = polar(T0[0], T0[1], L * 0.82, a + hw);
    const Dd = polar(T0[0], T0[1], 11.5, a + hw);
    pen.poly([A, B, T, C, Dd], true, [0, 0.12, 0.12, 0, 0]);
  });

  // Patas y garras
  for (const s of [-1, 1]) {
    const hip = [50 + s * 7.5, 33];
    const foot = [50 + s * 13.5, 22];
    pen.poly([hip, [50 + s * 9.3, 28.8], foot], false);
    pen.line(foot, [foot[0] + s * 2.2, 19.4]);
    pen.line(foot, [foot[0] + s * 0.1, 19.2]);
    pen.line(foot, [foot[0] - s * 2.0, 19.6]);
  }

  // Percha: barra o rayo de Júpiter (fulmen)
  if (perch === 'fulmen') {
    pen.poly([[32, 16.8], [68, 16.8]], true, [0.09, 0.09]);
    pen.circle([50, 16.8], 1.1);
    if (level >= 2) {
      for (const s of [-1, 1]) {
        pen.poly([[50 + s * 6, 15.2], [50 + s * 9, 12.2], [50 + s * 7.2, 12.0], [50 + s * 11.5, 8.6]], false);
        pen.poly([[50 + s * 6, 18.4], [50 + s * 9.5, 20.4]], false);
      }
    }
  } else if (perch === 'bar') {
    pen.roundRect(35.5, 15.6, 64.5, 18.4, 1.4);
  }
}

const eagleBoxCache = new Map();
function eagleBox(level, perch) {
  const key = `${level}|${perch}`;
  if (!eagleBoxCache.has(key)) {
    const d = new Drawing('tmp');
    d.addLayer({ name: 'T' });
    eagleLocal(d.pen('T'), level, perch);
    eagleBoxCache.set(key, d.bbox());
  }
  return eagleBoxCache.get(key);
}

/** Águila ajustada a la caja dada (mantiene proporción, centrada). */
export function eagle(pen, box, { level = 2, perch = 'bar' } = {}) {
  const b = eagleBox(level, perch);
  const s = Math.min(rw(box) / (b.x1 - b.x0), rh(box) / (b.y1 - b.y0));
  const ox = rcx(box) - ((b.x0 + b.x1) / 2) * s;
  const oy = rcy(box) - ((b.y0 + b.y1) / 2) * s;
  eagleLocal(pen.transform(multiply(translation(ox, oy), scaling(s))), level, perch);
  return s;
}

export function eagleAspect(level, perch) {
  const b = eagleBox(level, perch);
  return (b.x1 - b.x0) / (b.y1 - b.y0);
}

// ---------------------------------------------------------------------------
// Columnas
// ---------------------------------------------------------------------------

/**
 * Columna (jónica o dórica) dentro de la caja: base en R.y0, capitel en R.y1.
 * El ancho de la caja es el del capitel/plinto.
 */
export function column(pen, R, { order = 'ionic', level = 2 } = {}) {
  const w = rw(R);
  const h = rh(R);
  const cx = rcx(R);
  const plinthH = Math.min(0.05 * h, 0.3 * w);
  const torusH = Math.min(0.04 * h, 0.22 * w);
  const capH = order === 'ionic' ? 0.46 * w : 0.34 * w;
  const astrH = Math.max(0.35, 0.06 * w);
  let y = R.y0;
  pen.rect(cx - 0.47 * w, y, cx + 0.47 * w, y + plinthH);
  y += plinthH;
  // toro: perfil abierto apoyado en el plinto
  const a = 0.4 * w;
  const r = torusH / 2;
  pen.poly([[cx - a + r, y], [cx - a + r, y + 2 * r], [cx + a - r, y + 2 * r], [cx + a - r, y]], false, [-1, 0, -1]);
  y += torusH;
  const top = R.y1;
  const capBottom = top - capH;
  const shaftTop = capBottom - astrH;
  const hb = 0.31 * w;
  const ht = 0.265 * w;
  const shaftH = shaftTop - y;
  for (const s of [-1, 1]) {
    // fuste con éntasis
    pen.smooth([[cx + s * hb, y], [cx + s * (hb + 0.006 * w), y + shaftH * 0.33], [cx + s * ((hb + ht) / 2), y + shaftH * 0.66], [cx + s * ht, shaftTop]], false);
  }
  const flutes = level >= 3 ? 5 : level >= 2 ? 3 : 0;
  for (let i = 1; i <= flutes; i++) {
    const f = -1 + (2 * i) / (flutes + 1);
    pen.line([cx + f * (hb - 0.07 * w), y + 0.4], [cx + f * (ht - 0.06 * w), shaftTop - 0.4]);
  }
  // collarino (astrágalo)
  pen.rect(cx - 0.31 * w, shaftTop, cx + 0.31 * w, capBottom);
  if (order === 'ionic') {
    const abH = 0.08 * w;
    pen.rect(cx - 0.47 * w, top - abH, cx + 0.47 * w, top);
    const rV = 0.15 * w;
    const yv = top - abH - rV;
    for (const s of [-1, 1]) {
      const vx = cx + s * (0.44 * w - rV);
      const turns = 2.1;
      const pts = [];
      const N = Math.ceil(turns * 36);
      for (let k = 0; k <= N; k++) {
        const t = k / N;
        const ang = 90 + s * 360 * turns * t;
        const rr = rV * (1 - 0.8 * t);
        pts.push(polar(vx, yv, rr, ang));
      }
      pen.poly(pts, false);
      if (level >= 2 && rV * 0.16 * (pen.scale || 1) >= 0.2) pen.circle([vx, yv], rV * 0.16); // ojo de la voluta (sólo si es grabable)
    }
    // equino entre volutas
    const xr = 0.44 * w - rV + rV * 0.62;
    pen.poly([[cx - xr, yv], [cx + xr, yv]], false, [0.32]);
  } else {
    const abH = 0.12 * w;
    pen.rect(cx - 0.46 * w, top - abH, cx + 0.46 * w, top);
    const yb = capBottom;
    const ye = top - abH;
    for (const s of [-1, 1]) {
      pen.smooth([[cx + s * 0.31 * w, yb], [cx + s * 0.36 * w, yb + (ye - yb) * 0.45], [cx + s * 0.43 * w, ye]], false);
    }
    if (level >= 2) pen.line([cx - 0.33 * w, yb + (ye - yb) * 0.3], [cx + 0.33 * w, yb + (ye - yb) * 0.3]);
  }
}

// ---------------------------------------------------------------------------
// Tabula ansata
// ---------------------------------------------------------------------------

/**
 * Cartela "tabula ansata" (placa con asas triangulares) ocupando la caja B.
 * Devuelve el rectángulo interior disponible para el texto.
 */
export function tabulaAnsata(pen, B, { level = 2 } = {}) {
  const h = rh(B);
  const a = Math.min(0.55 * h, 0.12 * rw(B));
  const x0 = B.x0 + a;
  const x1 = B.x1 - a;
  const yt = B.y1;
  const yb = B.y0;
  const m = h * 0.3;
  pen.poly([
    [x0, yb], [x1, yb], [x1, yb + m], [B.x1, yb + h * 0.06], [B.x1, yt - h * 0.06], [x1, yt - m], [x1, yt], [x0, yt],
    [x0, yt - m], [B.x0, yt - h * 0.06], [B.x0, yb + h * 0.06], [x0, yb + m],
  ], true);
  const gap = Math.max(0.9, h * 0.08);
  const inner = { x0: x0 + gap, y0: yb + gap, x1: x1 - gap, y1: yt - gap };
  if (level >= 2) pen.rect(inner.x0, inner.y0, inner.x1, inner.y1);
  if (level >= 2) {
    const rr = Math.min(a * 0.16, h * 0.06);
    pen.circle([B.x0 + a * 0.4, rcy(B)], rr);
    pen.circle([B.x1 - a * 0.4, rcy(B)], rr);
  }
  return inset(inner, Math.max(0.8, h * 0.06));
}

// ---------------------------------------------------------------------------
// Sellos ficticios
// ---------------------------------------------------------------------------

export function seal(penD, penT, cx, cy, R, ring, center, { level = 2, mode = 'geometry', textPen = null } = {}) {
  penD.circle([cx, cy], R);
  const ringIn = R * 0.74;
  penD.circle([cx, cy], ringIn);
  if (level >= 3) penD.circle([cx, cy], R * 0.94);
  const outerText = level >= 3 ? R * 0.94 : R;
  const size = (outerText - ringIn) * 0.52;
  const rText = ringIn + ((outerText - ringIn) - size) / 2;
  drawTextOnArc(penT, ring, { cx, cy, r: rText, size, centerDeg: 90, spreadDeg: 340, serif: false, mode, textPen });
  // centro: palabra ficticia entre dos pequeñas estrellas/rosetas
  const fit = fitText(center, { width: ringIn * 1.5, height: ringIn * 0.6, size: ringIn * 0.32, minSize: ringIn * 0.16, maxLines: 1, serif: true });
  drawBlock(penT, fit, { x: cx, top: cy + fit.height / 2, align: 'center', serif: true, mode, textPen });
  const sy = ringIn * 0.56;
  if (level >= 2) {
    star(penD, cx, cy + sy, ringIn * 0.14, 6, 0.45);
    star(penD, cx, cy - sy, ringIn * 0.14, 6, 0.45);
  } else {
    penD.circle([cx, cy + sy], ringIn * 0.06);
    penD.circle([cx, cy - sy], ringIn * 0.06);
  }
}

// ---------------------------------------------------------------------------
// Gladios cruzados
// ---------------------------------------------------------------------------

function gladiusLocal(p, L) {
  // espada vertical con la punta en (0, 0) y el pomo en (0, L)
  const bw = L * 0.085;
  const bladeL = L * 0.62;
  // hoja abierta por arriba: su borde superior lo aporta la guarda
  p.poly([[bw * 0.56, bladeL], [bw * 0.5, bladeL * 0.55], [bw * 0.55, bladeL * 0.18], [0, 0], [-bw * 0.55, bladeL * 0.18], [-bw * 0.5, bladeL * 0.55], [-bw * 0.56, bladeL]], false);
  p.line([0, bladeL * 0.12], [0, bladeL * 0.92]);
  const gy = bladeL;
  p.roundRect(-bw * 1.25, gy, bw * 1.25, gy + L * 0.06, L * 0.02);
  const gripY = gy + L * 0.06;
  const gripL = L * 0.2;
  // empuñadura: tres lados (la base es la guarda)
  p.poly([[-bw * 0.42, gripY], [-bw * 0.42, gripY + gripL], [bw * 0.42, gripY + gripL], [bw * 0.42, gripY]], false);
  for (let i = 1; i <= 3; i++) p.line([-bw * 0.42, gripY + (gripL * i) / 4], [bw * 0.42, gripY + (gripL * i) / 4]);
  p.ellipse([0, gripY + gripL + L * 0.055], bw * 0.95, L * 0.055);
}

export function crossedGladii(pen, box) {
  const L = Math.min(rh(box) / 0.86, rw(box) / 0.62);
  const cx = rcx(box);
  const cy = rcy(box);
  for (const s of [-1, 1]) {
    const m = multiply(translation(cx, cy), multiply(rotM(s * 34), translation(0, -L * 0.47)));
    gladiusLocal(pen.transform(m), L);
  }
}

// ---------------------------------------------------------------------------
// Separadores e iconos de itinerario
// ---------------------------------------------------------------------------

export function divider(pen, cx, cy, width, kind = 'hedera', level = 2) {
  const half = width / 2;
  const s = Math.min(3.2, width * 0.09);
  if (kind === 'hedera') {
    pen.line([cx - half, cy], [cx - s * 0.9, cy]);
    pen.line([cx + s * 0.9, cy], [cx + half, cy]);
    hedera(pen, cx, cy - s * 0.15, s * 1.2, 90);
  } else if (kind === 'sprig') {
    // dos ramitas de laurel que nacen de un botón central
    pen.circle([cx, cy], s * 0.3);
    for (const sg of [-1, 1]) {
      const x0 = cx + sg * s * 0.5;
      const x1 = cx + sg * half;
      pen.line([x0, cy], [x1 - sg * s * 0.9, cy]);
      const step = s * 1.05;
      const n = Math.max(2, Math.floor((half - s * 1.6) / step));
      for (let i = 0; i < n; i++) {
        const x = x0 + sg * (s * 0.35 + i * step);
        const up = i % 2 === 0 ? 1 : -1;
        const dir = (sg > 0 ? 0 : 180) + sg * up * 42;
        leaf(pen, [x, cy], dir, s * 0.95, 0.4);
      }
      leaf(pen, [x1 - sg * s * 0.9, cy], sg > 0 ? 0 : 180, s * 0.9, 0.4);
    }
  } else {
    const g = s * 0.35;
    pen.line([cx - half, cy + g], [cx - s * 0.6, cy + g]);
    pen.line([cx - half, cy - g], [cx - s * 0.6, cy - g]);
    pen.line([cx + s * 0.6, cy + g], [cx + half, cy + g]);
    pen.line([cx + s * 0.6, cy - g], [cx + half, cy - g]);
    diamond(pen, cx, cy, s * 0.9, s * 0.9);
  }
}

/** Icono de mansio (casa de posta) centrado en (cx, cy) con altura s. */
export function mansio(pen, cx, cy, s) {
  const w = s * 0.9;
  const hb = s * 0.55;
  const y0 = cy - s / 2;
  pen.poly([[cx - w / 2, y0], [cx + w / 2, y0], [cx + w / 2, y0 + hb], [cx, y0 + s], [cx - w / 2, y0 + hb]], true);
  // puerta: sólo tres lados (la base ya es el lado inferior de la casa)
  pen.poly([[cx - w * 0.14, y0], [cx - w * 0.14, y0 + hb * 0.62], [cx + w * 0.14, y0 + hb * 0.62], [cx + w * 0.14, y0]], false);
}

/** Pequeño templo (frontón + columnas) para ROMA. */
export function temple(pen, cx, cy, s) {
  const w = s * 1.2;
  const y0 = cy - s / 2;
  pen.rect(cx - w / 2, y0, cx + w / 2, y0 + s * 0.12);
  const ct = y0 + s * 0.62;
  for (let i = 0; i < 4; i++) {
    const x = cx - w * 0.36 + (i * w * 0.72) / 3;
    pen.line([x, y0 + s * 0.12], [x, ct]);
  }
  pen.rect(cx - w / 2, ct, cx + w / 2, ct + s * 0.1);
  // frontón: sólo los faldones (la base es el lado superior del entablamento)
  pen.poly([[cx - w / 2, ct + s * 0.1], [cx, y0 + s], [cx + w / 2, ct + s * 0.1]], false);
}

export { drawText, IDENTITY };
