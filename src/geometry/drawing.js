/**
 * Motor geométrico: modelo de dibujo independiente del formato de salida.
 *
 * Todas las coordenadas están en milímetros, con el eje Y hacia arriba (como en
 * CAD). Las entidades soportadas son exactamente las que se exportan a DXF:
 *
 *   LINE      { a:[x,y], b:[x,y] }
 *   POLYLINE  { pts:[[x,y],...], closed, bulges?:[...] }   (bulge = tan(θ/4), arco CCW si > 0)
 *   CIRCLE    { c:[x,y], r }
 *   ARC       { c:[x,y], r, a0, a1 }  (grados, sentido antihorario)
 *   TEXT      { text, p:[x,y], h, rot, halign, valign, p2?, oblique, wf }
 *
 * La clase Pen aplica una transformación afín (traslación, rotación, escala,
 * simetría) y conserva arcos y bulges cuando la transformación es una
 * semejanza; en otro caso discretiza las curvas.
 */

export const EPS = 1e-9;

// ---------------------------------------------------------------------------
// Matrices afines [a, b, c, d, e, f]:  x' = a·x + c·y + e ;  y' = b·x + d·y + f
// ---------------------------------------------------------------------------

export const IDENTITY = Object.freeze([1, 0, 0, 1, 0, 0]);

export function multiply(m, n) {
  // Resultado = m ∘ n (primero n, luego m)
  return [
    m[0] * n[0] + m[2] * n[1],
    m[1] * n[0] + m[3] * n[1],
    m[0] * n[2] + m[2] * n[3],
    m[1] * n[2] + m[3] * n[3],
    m[0] * n[4] + m[2] * n[5] + m[4],
    m[1] * n[4] + m[3] * n[5] + m[5],
  ];
}

export const translation = (x, y) => [1, 0, 0, 1, x, y];
export const scaling = (sx, sy = sx) => [sx, 0, 0, sy, 0, 0];
export function rotation(deg) {
  const r = (deg * Math.PI) / 180;
  const c = Math.cos(r);
  const s = Math.sin(r);
  return [c, s, -s, c, 0, 0];
}
export const shearX = (deg) => [1, 0, Math.tan((deg * Math.PI) / 180), 1, 0, 0];

export function apply(m, p) {
  return [m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5]];
}

function det(m) {
  return m[0] * m[3] - m[1] * m[2];
}

/** ¿Es una semejanza (escala uniforme + rotación, con o sin simetría)? */
function similarityScale(m) {
  const sx = Math.hypot(m[0], m[1]);
  const sy = Math.hypot(m[2], m[3]);
  const dot = m[0] * m[2] + m[1] * m[3];
  if (Math.abs(sx - sy) < 1e-9 * Math.max(1, sx) && Math.abs(dot) < 1e-9 * Math.max(1, sx * sy)) return sx;
  return 0;
}

// ---------------------------------------------------------------------------
// Utilidades de curvas
// ---------------------------------------------------------------------------

const TAU = Math.PI * 2;

/** Nº de segmentos para aproximar un arco con un error de cuerda ≤ tol. */
export function arcSegments(r, sweepRad, tol = 0.01) {
  if (r <= tol) return Math.max(2, Math.ceil(Math.abs(sweepRad) / (Math.PI / 4)));
  const step = 2 * Math.acos(Math.max(-1, 1 - tol / r));
  return Math.min(720, Math.max(2, Math.ceil(Math.abs(sweepRad) / step)));
}

/** Puntos de un arco elíptico (grados, del ángulo a0 al a1; a1 < a0 = horario). */
export function ellipsePoints(cx, cy, rx, ry, a0, a1, n) {
  const pts = [];
  const t0 = (a0 * Math.PI) / 180;
  const t1 = (a1 * Math.PI) / 180;
  for (let i = 0; i <= n; i++) {
    const t = t0 + ((t1 - t0) * i) / n;
    pts.push([cx + rx * Math.cos(t), cy + ry * Math.sin(t)]);
  }
  return pts;
}

/** Bézier cuadrática o cúbica discretizada. */
export function bezierPoints(ctrl, n = 16) {
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const u = 1 - t;
    if (ctrl.length === 3) {
      pts.push([
        u * u * ctrl[0][0] + 2 * u * t * ctrl[1][0] + t * t * ctrl[2][0],
        u * u * ctrl[0][1] + 2 * u * t * ctrl[1][1] + t * t * ctrl[2][1],
      ]);
    } else {
      pts.push([
        u * u * u * ctrl[0][0] + 3 * u * u * t * ctrl[1][0] + 3 * u * t * t * ctrl[2][0] + t * t * t * ctrl[3][0],
        u * u * u * ctrl[0][1] + 3 * u * u * t * ctrl[1][1] + 3 * u * t * t * ctrl[2][1] + t * t * t * ctrl[3][1],
      ]);
    }
  }
  return pts;
}

/** Spline de Catmull-Rom (centrípeta simplificada) que pasa por los puntos dados. */
export function catmullRom(points, closed = false, perSpan = 8) {
  const n = points.length;
  if (n < 3) return points.slice();
  const out = [];
  const get = (i) => {
    if (closed) return points[((i % n) + n) % n];
    return points[Math.max(0, Math.min(n - 1, i))];
  };
  const spans = closed ? n : n - 1;
  for (let i = 0; i < spans; i++) {
    const p0 = get(i - 1);
    const p1 = get(i);
    const p2 = get(i + 1);
    const p3 = get(i + 2);
    for (let k = 0; k < perSpan; k++) {
      const t = k / perSpan;
      const t2 = t * t;
      const t3 = t2 * t;
      out.push([
        0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
        0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
      ]);
    }
  }
  if (!closed) out.push(points[n - 1].slice());
  return out;
}

/** Simplificación Douglas-Peucker. */
export function simplify(points, tol) {
  if (points.length < 3 || tol <= 0) return points.slice();
  const keep = new Uint8Array(points.length);
  keep[0] = 1;
  keep[points.length - 1] = 1;
  const stack = [[0, points.length - 1]];
  while (stack.length) {
    const [i0, i1] = stack.pop();
    const [ax, ay] = points[i0];
    const [bx, by] = points[i1];
    const dx = bx - ax;
    const dy = by - ay;
    const len2 = dx * dx + dy * dy;
    let maxD = -1;
    let idx = -1;
    for (let i = i0 + 1; i < i1; i++) {
      const [px, py] = points[i];
      let d;
      if (len2 < EPS) d = Math.hypot(px - ax, py - ay);
      else {
        const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / len2));
        d = Math.hypot(px - (ax + t * dx), py - (ay + t * dy));
      }
      if (d > maxD) {
        maxD = d;
        idx = i;
      }
    }
    if (maxD > tol && idx > 0) {
      keep[idx] = 1;
      stack.push([i0, idx], [idx, i1]);
    }
  }
  return points.filter((_, i) => keep[i]);
}

/** Centro, radio y ángulos de un segmento con bulge (para extensiones y SVG). */
export function bulgeArc(p1, p2, bulge) {
  const theta = 4 * Math.atan(bulge);
  const dx = p2[0] - p1[0];
  const dy = p2[1] - p1[1];
  const chord = Math.hypot(dx, dy);
  const r = chord / (2 * Math.sin(Math.abs(theta) / 2));
  // Distancia del punto medio al centro (con signo según el sentido)
  const mx = (p1[0] + p2[0]) / 2;
  const my = (p1[1] + p2[1]) / 2;
  const h = (chord / 2) / Math.tan(theta / 2);
  // Normal a la izquierda de la cuerda
  const nx = -dy / chord;
  const ny = dx / chord;
  const cx = mx + nx * h;
  const cy = my + ny * h;
  const a0 = Math.atan2(p1[1] - cy, p1[0] - cx);
  return { cx, cy, r, a0, sweep: theta };
}

/** Discretiza un segmento con bulge (incluye ambos extremos). */
export function bulgePoints(p1, p2, bulge, tol = 0.01) {
  if (Math.abs(bulge) < 1e-12) return [p1, p2];
  const { cx, cy, r, a0, sweep } = bulgeArc(p1, p2, bulge);
  const n = arcSegments(r, sweep, tol);
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const t = a0 + (sweep * i) / n;
    pts.push([cx + r * Math.cos(t), cy + r * Math.sin(t)]);
  }
  pts[0] = p1;
  pts[n] = p2;
  return pts;
}

/** Extensión (bbox) exacta de un arco circular. */
function arcExtents(cx, cy, r, startRad, sweepRad, box) {
  const s = sweepRad >= 0 ? startRad : startRad + sweepRad;
  const sw = Math.abs(sweepRad);
  const addPt = (a) => extend(box, cx + r * Math.cos(a), cy + r * Math.sin(a));
  addPt(s);
  addPt(s + sw);
  for (let k = Math.ceil(s / (Math.PI / 2)); k * (Math.PI / 2) <= s + sw + 1e-12; k++) addPt(k * (Math.PI / 2));
}

export function emptyBox() {
  return { x0: Infinity, y0: Infinity, x1: -Infinity, y1: -Infinity };
}
function extend(box, x, y) {
  if (x < box.x0) box.x0 = x;
  if (y < box.y0) box.y0 = y;
  if (x > box.x1) box.x1 = x;
  if (y > box.y1) box.y1 = y;
}

/** Bbox exacta de una entidad (los TEXT se aproximan con su caja Fit/estimada). */
export function entityBox(e, box = emptyBox()) {
  switch (e.type) {
    case 'LINE':
      extend(box, e.a[0], e.a[1]);
      extend(box, e.b[0], e.b[1]);
      break;
    case 'POLYLINE': {
      const n = e.pts.length;
      for (let i = 0; i < n; i++) {
        extend(box, e.pts[i][0], e.pts[i][1]);
        const b = e.bulges ? e.bulges[i] : 0;
        if (b && (i < n - 1 || e.closed)) {
          const p2 = e.pts[(i + 1) % n];
          const arc = bulgeArc(e.pts[i], p2, b);
          arcExtents(arc.cx, arc.cy, arc.r, arc.a0, arc.sweep, box);
        }
      }
      break;
    }
    case 'CIRCLE':
      extend(box, e.c[0] - e.r, e.c[1] - e.r);
      extend(box, e.c[0] + e.r, e.c[1] + e.r);
      break;
    case 'ARC': {
      let sweep = e.a1 - e.a0;
      while (sweep <= 0) sweep += 360;
      arcExtents(e.c[0], e.c[1], e.r, (e.a0 * Math.PI) / 180, (sweep * Math.PI) / 180, box);
      break;
    }
    case 'TEXT': {
      const w = e.p2 ? Math.hypot(e.p2[0] - e.p[0], e.p2[1] - e.p[1]) : e.estWidth || e.text.length * e.h * 0.8;
      const rot = ((e.rot || 0) * Math.PI) / 180;
      let ox = 0;
      if (!e.p2 && (e.halign === 1 || e.halign === 4)) ox = -w / 2;
      if (!e.p2 && e.halign === 2) ox = -w;
      let oy = 0;
      if (e.valign === 2) oy = -e.h / 2;
      if (e.valign === 3) oy = -e.h;
      const corners = [[ox, oy - e.h * 0.25], [ox + w, oy - e.h * 0.25], [ox + w, oy + e.h * 1.25], [ox, oy + e.h * 1.25]];
      for (const [x, y] of corners) {
        extend(box, e.p[0] + x * Math.cos(rot) - y * Math.sin(rot), e.p[1] + x * Math.sin(rot) + y * Math.cos(rot));
      }
      break;
    }
    default:
      break;
  }
  return box;
}

// ---------------------------------------------------------------------------
// Dibujo
// ---------------------------------------------------------------------------

export class Drawing {
  constructor(name = 'drawing') {
    this.name = name;
    this.layers = [];
    this.linetypes = [];
    this.entities = [];
    this.meta = {};
  }

  addLayer(def) {
    if (this.layers.some((l) => l.name === def.name)) return this;
    this.layers.push({
      color: 7, linetype: 'CONTINUOUS', lineweight: 0.25, plot: true, on: true, description: '', ...def,
    });
    return this;
  }

  addLinetype(def) {
    if (!this.linetypes.some((l) => l.name === def.name)) this.linetypes.push(def);
    return this;
  }

  hasLayer(name) {
    return this.layers.some((l) => l.name === name);
  }

  add(entity) {
    if (!this.hasLayer(entity.layer)) throw new Error(`Capa inexistente: ${entity.layer}`);
    this.entities.push(entity);
    return entity;
  }

  pen(layer) {
    return new Pen(this, layer, IDENTITY);
  }

  bbox(filter = () => true) {
    const box = emptyBox();
    for (const e of this.entities) if (filter(e)) entityBox(e, box);
    return box;
  }

  countByLayer() {
    const out = {};
    for (const l of this.layers) out[l.name] = 0;
    for (const e of this.entities) out[e.layer] = (out[e.layer] || 0) + 1;
    return out;
  }

  /** Aplica una transformación (semejanza) a todo el dibujo. */
  transformAll(m) {
    const s = similarityScale(m);
    if (!s) throw new Error('transformAll sólo admite semejanzas');
    const mirrored = det(m) < 0;
    for (const e of this.entities) transformEntityInPlace(e, m, s, mirrored);
    return this;
  }
}

function transformAngle(m, deg) {
  const r = (deg * Math.PI) / 180;
  const v = [m[0] * Math.cos(r) + m[2] * Math.sin(r), m[1] * Math.cos(r) + m[3] * Math.sin(r)];
  return (Math.atan2(v[1], v[0]) * 180) / Math.PI;
}

function normDeg(a) {
  let x = a % 360;
  if (x < 0) x += 360;
  return Math.abs(x - 360) < 1e-9 ? 0 : x;
}

function transformEntityInPlace(e, m, s, mirrored) {
  switch (e.type) {
    case 'LINE':
      e.a = apply(m, e.a);
      e.b = apply(m, e.b);
      break;
    case 'POLYLINE':
      e.pts = e.pts.map((p) => apply(m, p));
      if (e.bulges && mirrored) e.bulges = e.bulges.map((b) => -b);
      break;
    case 'CIRCLE':
      e.c = apply(m, e.c);
      e.r *= s;
      break;
    case 'ARC': {
      e.c = apply(m, e.c);
      e.r *= s;
      const a0 = normDeg(transformAngle(m, e.a0));
      const a1 = normDeg(transformAngle(m, e.a1));
      if (mirrored) {
        e.a0 = a1;
        e.a1 = a0;
      } else {
        e.a0 = a0;
        e.a1 = a1;
      }
      break;
    }
    case 'TEXT':
      e.p = apply(m, e.p);
      if (e.p2) e.p2 = apply(m, e.p2);
      e.h *= s;
      if (e.estWidth) e.estWidth *= s;
      e.rot = normDeg(transformAngle(m, e.rot || 0));
      break;
    default:
      break;
  }
}

/**
 * Lápiz con transformación. Todos los métodos reciben coordenadas locales.
 * `tol` es la tolerancia de discretización en mm finales.
 */
export class Pen {
  constructor(drawing, layer, m = IDENTITY, tol = 0.01) {
    this.drawing = drawing;
    this.layer = layer;
    this.m = m;
    this.tol = tol;
    this.scale = Math.sqrt(Math.abs(det(m)));
    this.sim = similarityScale(m);
    this.mirrored = det(m) < 0;
  }

  /** Nuevo lápiz con otra capa y/o transformación local adicional. */
  with(layer = this.layer, local = IDENTITY) {
    return new Pen(this.drawing, layer, multiply(this.m, local), this.tol);
  }
  layerPen(layer) {
    return new Pen(this.drawing, layer, this.m, this.tol);
  }
  translate(x, y) {
    return this.with(this.layer, translation(x, y));
  }
  rotate(deg) {
    return this.with(this.layer, rotation(deg));
  }
  scaled(sx, sy = sx) {
    return this.with(this.layer, scaling(sx, sy));
  }
  mirrorX(cx = 0) {
    // Simetría respecto a la vertical x = cx
    return this.with(this.layer, [-1, 0, 0, 1, 2 * cx, 0]);
  }
  transform(local) {
    return this.with(this.layer, local);
  }

  /** Tolerancia en unidades locales. */
  localTol() {
    return this.tol / (this.scale || 1);
  }

  /** Nº de segmentos para un arco local de radio r. */
  segs(r, sweepDeg) {
    return arcSegments(r * (this.scale || 1), (Math.abs(sweepDeg) * Math.PI) / 180, this.tol);
  }

  pt(p) {
    return apply(this.m, p);
  }

  line(a, b) {
    const A = this.pt(a);
    const B = this.pt(b);
    if (Math.hypot(A[0] - B[0], A[1] - B[1]) < 1e-6) return null;
    return this.drawing.add({ type: 'LINE', layer: this.layer, a: A, b: B });
  }

  /** Polilínea. `bulges[i]` se aplica al tramo i → i+1. */
  poly(points, closed = false, bulges = null) {
    if (!points || points.length < 2) return null;
    let pts = points.map((p) => this.pt(p));
    let bl = bulges ? bulges.slice(0, pts.length) : null;
    if (bl && bl.every((b) => !b)) bl = null;
    if (bl && !this.sim) {
      // Transformación no conforme: discretizar los arcos en coordenadas locales.
      const dense = [];
      const n = points.length;
      const segCount = closed ? n : n - 1;
      for (let i = 0; i < segCount; i++) {
        const seg = bulgePoints(points[i], points[(i + 1) % n], bulges[i] || 0, this.localTol());
        if (i > 0) seg.shift();
        dense.push(...seg);
      }
      if (closed) dense.pop();
      pts = dense.map((p) => this.pt(p));
      bl = null;
    } else if (bl && this.mirrored) {
      bl = bl.map((b) => -b);
    }
    // Eliminar vértices repetidos consecutivos (tramos de longitud cero)
    const cleanPts = [pts[0]];
    const cleanBl = bl ? [bl[0] || 0] : null;
    for (let i = 1; i < pts.length; i++) {
      const prev = cleanPts[cleanPts.length - 1];
      if (Math.hypot(pts[i][0] - prev[0], pts[i][1] - prev[1]) < 1e-6) {
        if (cleanBl) cleanBl[cleanBl.length - 1] = bl[i] || 0;
        continue;
      }
      cleanPts.push(pts[i]);
      if (cleanBl) cleanBl.push(bl[i] || 0);
    }
    if (closed && cleanPts.length > 2) {
      const f = cleanPts[0];
      const l = cleanPts[cleanPts.length - 1];
      if (Math.hypot(f[0] - l[0], f[1] - l[1]) < 1e-6) {
        cleanPts.pop();
        if (cleanBl) cleanBl.pop();
      }
    }
    if (cleanPts.length < 2) return null;
    if (closed && cleanPts.length === 2 && !(cleanBl && cleanBl.some((b) => b))) closed = false;
    const ent = { type: 'POLYLINE', layer: this.layer, pts: cleanPts, closed };
    if (cleanBl && cleanBl.some((b) => b)) ent.bulges = cleanBl;
    return this.drawing.add(ent);
  }

  rect(x0, y0, x1, y1) {
    return this.poly([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], true);
  }

  /** Rectángulo con esquinas redondeadas (arcos exactos mediante bulges). */
  roundRect(x0, y0, x1, y1, r) {
    if (r <= 1e-6) return this.rect(x0, y0, x1, y1);
    const k = Math.tan(Math.PI / 8); // bulge de un cuarto de círculo
    return this.poly(
      [
        [x0 + r, y0], [x1 - r, y0], [x1, y0 + r], [x1, y1 - r], [x1 - r, y1], [x0 + r, y1], [x0, y1 - r], [x0, y0 + r],
      ],
      true,
      [0, k, 0, k, 0, k, 0, k],
    );
  }

  circle(c, r) {
    if (this.sim) {
      return this.drawing.add({ type: 'CIRCLE', layer: this.layer, c: this.pt(c), r: r * this.sim });
    }
    const n = this.segs(r, 360);
    return this.poly(ellipsePoints(c[0], c[1], r, r, 0, 360, n).slice(0, -1), true);
  }

  /** Arco CCW de a0 a a1 (grados). */
  arc(c, r, a0, a1) {
    let sweep = a1 - a0;
    while (sweep <= 0) sweep += 360;
    if (this.sim) {
      let A0 = normDeg(transformAngle(this.m, a0));
      let A1 = normDeg(transformAngle(this.m, a0 + sweep));
      if (this.mirrored) [A0, A1] = [A1, A0];
      return this.drawing.add({ type: 'ARC', layer: this.layer, c: this.pt(c), r: r * this.sim, a0: A0, a1: A1 });
    }
    return this.poly(ellipsePoints(c[0], c[1], r, r, a0, a0 + sweep, this.segs(r, sweep)));
  }

  ellipse(c, rx, ry, closed = true) {
    const n = this.segs(Math.max(rx, ry), 360);
    return this.poly(ellipsePoints(c[0], c[1], rx, ry, 0, 360, n).slice(0, -1), closed);
  }

  /** Puntos de arco en coordenadas locales con densidad adecuada a la escala. */
  arcPts(cx, cy, r, a0, a1) {
    return ellipsePoints(cx, cy, r, r, a0, a1, this.segs(r, a1 - a0));
  }

  ellPts(cx, cy, rx, ry, a0, a1) {
    return ellipsePoints(cx, cy, rx, ry, a0, a1, this.segs(Math.max(rx, ry), a1 - a0));
  }

  /** Curva suave que pasa por los puntos (Catmull-Rom simplificada). */
  smooth(points, closed = false) {
    const dense = catmullRom(points, closed, 12);
    const simp = simplify(closed ? [...dense, dense[0]] : dense, this.localTol());
    if (closed) simp.pop();
    return this.poly(simp, closed);
  }

  /** Entidad TEXT (texto editable en CAD). Coordenadas locales. */
  text(str, p, h, opts = {}) {
    const P = this.pt(p);
    const ent = {
      type: 'TEXT', layer: this.layer, text: str, p: P, h: h * (this.scale || 1),
      rot: normDeg(transformAngle(this.m, opts.rot || 0)),
      halign: opts.halign || 0, valign: opts.valign || 0,
      oblique: opts.oblique || 0, wf: opts.wf || 1,
      font: opts.font || 'sans',
    };
    if (opts.p2) ent.p2 = this.pt(opts.p2);
    if (opts.estWidth) ent.estWidth = opts.estWidth * (this.scale || 1);
    return this.drawing.add(ent);
  }
}
