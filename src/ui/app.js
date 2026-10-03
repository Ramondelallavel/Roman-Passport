/**
 * Interfaz de usuario. Lee el formulario, ejecuta el pipeline, muestra la
 * vista previa (acabado, capas DXF, plano de plegado), el informe de
 * validación y los datos generados, y gestiona las descargas.
 *
 * Descargas: dentro del visor de artefactos de Claude se usa la capacidad
 * `downloads` (que sólo admite ciertos formatos: los DXF se entregan dentro de
 * un .zip). Fuera del visor se descarga directamente con un enlace Blob.
 */

import { generateDocument } from '../core/pipeline.js';
import { DEFAULT_CONFIG, normalizeConfig } from '../config/defaults.js';
import { getStyle, ORNAMENT_LEVELS } from '../config/styles.js';
import { inferProvince } from '../content/provinces.js';
import { matchTypeName } from '../content/contentGenerator.js';
import { computeLayout } from '../geometry/layout.js';
import { renderSVG, ACI_RGB } from '../export/svgRenderer.js';
import { buildFileSet, baseName } from '../export/files.js';
import { createZip } from '../export/zip.js';

const $ = (id) => document.getElementById(id);
const STORAGE_KEY = 'officina-tesserarum:form:v1';
const NUMERIC = ['panelWidth', 'height', 'panels', 'foldCompensation', 'margin', 'cornerRadius', 'textSize', 'ornament', 'lineWidth'];
const SELECTS = ['style', 'foldType', 'language', 'textMode', 'units', 'dxfVersion', 'foldLineStyle'];
const ZOOMS = [1, 1.5, 2, 3, 4, 6, 8];

const state = {
  result: null,
  view: 'material',
  zoomIndex: 0,
  hiddenLayers: new Set(),
  generatedSnapshot: null,
  busy: false,
};

// ---------------------------------------------------------------------------
// Formulario
// ---------------------------------------------------------------------------

function readForm() {
  const input = { nombre: $('nombre').value, procedencia: $('procedencia').value };
  const config = {};
  for (const k of NUMERIC) config[k] = $(k).value === '' ? NaN : Number($(k).value);
  for (const k of SELECTS) config[k] = $(k).value;
  config.scale = $('scale').value === '' ? NaN : Number($('scale').value) / 100;
  config.foldNotches = $('foldNotches').checked;
  return { input, config };
}

function writeForm(values) {
  const { input = {}, config = {} } = values || {};
  if (typeof input.nombre === 'string') $('nombre').value = input.nombre;
  if (typeof input.procedencia === 'string') $('procedencia').value = input.procedencia;
  for (const k of NUMERIC) if (config[k] !== undefined && Number.isFinite(Number(config[k]))) $(k).value = config[k];
  for (const k of SELECTS) if (config[k] !== undefined && [...$(k).options].some((o) => o.value === config[k])) $(k).value = config[k];
  if (Number.isFinite(Number(config.scale))) $('scale').value = Math.round(Number(config.scale) * 100);
  if (typeof config.foldNotches === 'boolean') $('foldNotches').checked = config.foldNotches;
}

function snapshot() {
  return JSON.stringify(readForm());
}

function saveForm() {
  try {
    localStorage.setItem(STORAGE_KEY, snapshot());
  } catch {
    /* almacenamiento no disponible: no pasa nada */
  }
}

function restoreForm() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) writeForm(JSON.parse(raw));
  } catch {
    /* ignorar datos corruptos o almacenamiento bloqueado */
  }
}

function resetForm() {
  writeForm({
    input: { nombre: 'Marcus Valerius', procedencia: 'Hispania Tarraconensis' },
    config: { ...DEFAULT_CONFIG },
  });
  updateHints();
  markStale();
}

// ---------------------------------------------------------------------------
// Pistas en vivo
// ---------------------------------------------------------------------------

function updateHints() {
  const origin = $('procedencia').value.trim();
  const hint = $('procedencia-hint');
  if (origin.length >= 2) {
    const inf = inferProvince(origin);
    const prov = inf.province;
    const name = prov.id === 'extra' ? `${prov.latin} · ${inf.regio}` : prov.latin;
    const civ = inf.civitas ? ` · civitas ${inf.civitas}` : '';
    hint.innerHTML = '';
    hint.append('→ ');
    const strong = document.createElement('strong');
    strong.textContent = name;
    hint.append(strong, `${civ} (${matchTypeName(inf.matchType)})`);
  } else hint.textContent = 'Ciudad, provincia o territorio: se infiere la provincia romana.';

  $('style-hint').textContent = getStyle($('style').value).description;
  $('ornament-out').textContent = `${$('ornament').value} · ${ORNAMENT_LEVELS[Number($('ornament').value)] || ''}`;
  $('foldCompensation').disabled = $('foldType').value !== 'roll';
  const ver = $('dxfVersion').value === 'R12'
    ? 'R12 (AC1009): máxima compatibilidad con software láser antiguo; sin unidades ni grosores en el archivo.'
    : 'R2000 (AC1015): guarda unidades ($INSUNITS) y grosor de línea por capa.';
  const txt = { geometry: 'Textos convertidos a trazos (listos para grabar).', text: 'Textos como entidades TEXT editables.', both: 'Trazos + copia TEXT editable en capa apagada.' }[$('textMode').value];
  const fold = $('foldLineStyle').value === 'dashed' ? 'Pliegues perforados con segmentos reales.' : 'Pliegues como línea continua para marcar a baja potencia.';
  $('export-hint').textContent = `${ver} ${txt} ${fold}`;

  const { config } = readForm();
  const { config: norm, errors } = normalizeConfig(config);
  const list = $('config-errors');
  list.innerHTML = '';
  for (const e of errors) {
    const li = document.createElement('li');
    li.textContent = e;
    list.append(li);
  }
  try {
    const lay = computeLayout(norm);
    const u = norm.units === 'mm' ? '' : ` (exporta en ${norm.units})`;
    const widths = [...new Set(lay.panels.map((p) => fmtNum(p.w)))].join(' / ');
    $('sheet-summary').textContent = `Hoja desplegada ${fmtNum(lay.width)} × ${fmtNum(lay.height)} mm · ${lay.panels.length} paneles de ${widths} mm${u}`;
  } catch {
    $('sheet-summary').textContent = '';
  }
}

function fmtNum(v, d = 1) {
  return Number(v.toFixed(d)).toLocaleString('es-ES', { maximumFractionDigits: d });
}

function markStale() {
  const stale = state.result && state.generatedSnapshot !== snapshot();
  $('stale').hidden = !stale;
}

// ---------------------------------------------------------------------------
// Generación
// ---------------------------------------------------------------------------

function clearFieldErrors() {
  for (const f of ['nombre', 'procedencia']) {
    $(f).removeAttribute('aria-invalid');
    $(`${f}-msg`).textContent = '';
  }
  $('form-status').textContent = '';
  $('form-status').className = 'form-status';
}

async function onGenerate(ev) {
  if (ev) ev.preventDefault();
  if (state.busy) return;
  clearFieldErrors();
  const { input, config } = readForm();
  state.busy = true;
  const btn = $('generate');
  btn.disabled = true;
  btn.textContent = 'GENERANDO…';
  await new Promise((r) => requestAnimationFrame(() => setTimeout(r, 0)));
  let result;
  try {
    result = generateDocument(input, config);
  } catch (err) {
    result = { ok: false, stage: 'excepcion', errors: [`Error inesperado: ${err.message}`] };
    console.error(err);
  }
  state.busy = false;
  btn.disabled = false;
  btn.textContent = 'GENERAR DOCUMENTO';

  if (result.stage === 'entrada' || result.stage === 'excepcion') {
    for (const e of result.inputErrors || []) {
      $(e.field).setAttribute('aria-invalid', 'true');
      $(`${e.field}-msg`).textContent = e.message;
    }
    const st = $('form-status');
    st.className = 'form-status err';
    st.textContent = result.inputErrors?.length
      ? 'Revisa los datos marcados en rojo para poder generar el documento.'
      : (result.configErrors || result.errors || []).join(' ');
    if (result.inputErrors?.length) $(result.inputErrors[0].field).focus();
    return;
  }
  state.result = result;
  state.generatedSnapshot = snapshot();
  saveForm();
  markStale();
  const st = $('form-status');
  st.className = 'form-status';
  st.textContent = result.ok
    ? `Documento generado y validado en ${result.timings.total} ms.`
    : 'Documento generado, pero la validación ha encontrado errores: las descargas quedan bloqueadas.';
  renderAll();
}

// ---------------------------------------------------------------------------
// Vista previa
// ---------------------------------------------------------------------------

function currentSVG() {
  const r = state.result;
  const style = getStyle(r.config.style);
  if (state.view === 'material') {
    return renderSVG(r.design, { mode: 'material', material: style.material, lineWidth: Math.max(0.14, r.config.lineWidth), background: null, idPrefix: 'pm' });
  }
  if (state.view === 'layers') {
    const layers = {};
    for (const l of state.hiddenLayers) layers[l] = { visible: false };
    return renderSVG(r.design, { mode: 'technical', lineWidth: 0.2, background: '#ffffff', layers, idPrefix: 'pl' });
  }
  return renderSVG(r.plan, { mode: 'technical', lineWidth: 0.2, background: '#ffffff', idPrefix: 'pp' });
}

function renderPreview() {
  const box = $('preview');
  if (!state.result) return;
  box.innerHTML = currentSVG();
  box.classList.toggle('material', state.view === 'material');
  box.classList.toggle('paper', state.view !== 'material');
  const svg = box.querySelector('svg');
  if (svg) {
    svg.removeAttribute('width');
    svg.removeAttribute('height');
    svg.setAttribute('aria-label', state.view === 'plan' ? 'Plano de plegado' : 'Vista previa del documento');
  }
  applyZoom();
  renderLayerToggles();
}

function applyZoom() {
  const box = $('preview');
  const svg = box.querySelector('svg');
  if (!svg) return;
  const vb = svg.viewBox.baseVal;
  const aspect = vb && vb.height ? vb.width / vb.height : 2;
  const availW = Math.max(200, box.clientWidth - 34);
  const availH = Math.max(240, Math.min(window.innerHeight * 0.72, 900) - 34);
  const fitW = Math.min(availW, availH * aspect);
  const w = fitW * ZOOMS[state.zoomIndex];
  svg.style.width = `${Math.round(w)}px`;
  box.classList.toggle('zoomed', w > availW + 1);
  $('zoom-out').disabled = state.zoomIndex === 0;
  $('zoom-in').disabled = state.zoomIndex === ZOOMS.length - 1;
}

function renderLayerToggles() {
  const wrap = $('layer-toggles');
  wrap.hidden = state.view !== 'layers' || !state.result;
  if (wrap.hidden) return;
  wrap.innerHTML = '';
  const counts = state.result.design.countByLayer();
  for (const l of state.result.design.layers) {
    const lab = document.createElement('label');
    lab.className = 'layer-chip';
    const cb = document.createElement('input');
    cb.type = 'checkbox';
    cb.checked = !state.hiddenLayers.has(l.name);
    cb.addEventListener('change', () => {
      if (cb.checked) state.hiddenLayers.delete(l.name);
      else state.hiddenLayers.add(l.name);
      renderPreview();
    });
    const sw = document.createElement('span');
    sw.className = 'sw';
    sw.style.background = ACI_RGB[l.color] || '#888';
    const name = document.createElement('span');
    name.textContent = l.name;
    const count = document.createElement('span');
    count.className = 'count';
    count.textContent = counts[l.name] ?? 0;
    lab.title = l.description || l.name;
    lab.append(cb, sw, name, count);
    wrap.append(lab);
  }
}

function setView(view) {
  state.view = view;
  for (const [id, v] of [['tab-material', 'material'], ['tab-layers', 'layers'], ['tab-plan', 'plan']]) {
    $(id).setAttribute('aria-selected', String(v === view));
  }
  state.zoomIndex = 0;
  renderPreview();
}

// ---------------------------------------------------------------------------
// Informe, datos y lectura de medidas
// ---------------------------------------------------------------------------

function renderReadout() {
  const r = state.result;
  const L = r.layout;
  const folds = L.folds.map((f) => `F${f.index} ${f.dir.toLowerCase()} x=${fmtNum(f.x)}`).join(' · ');
  const kb = (r.dxf.design.bytes.length / 1024).toFixed(0);
  $('readout').textContent = `Hoja ${fmtNum(L.width)} × ${fmtNum(L.height)} mm · ${L.panels.length} paneles · ${folds} · DXF ${r.dxf.design.acadver} en ${r.config.units} · ${r.dxf.design.stats.entities} entidades · ${kb} KB · huella ${r.fingerprint}`;
}

function renderValidation() {
  const r = state.result;
  const groups = [
    ['Geometría del diseño', r.reports.geometry],
    ['Plano de plegado (coincidencia con el diseño)', r.reports.plan],
    ['Archivo DXF del diseño', r.reports.designDxf],
    ['Archivo DXF del plano', r.reports.planDxf],
  ];
  const total = groups.reduce((a, [, g]) => a + g.checks.length, 0);
  const errs = groups.reduce((a, [, g]) => a + g.errors.length, 0);
  const warns = groups.reduce((a, [, g]) => a + g.warnings.length, 0);
  const sum = $('val-summary');
  sum.innerHTML = '';
  const pill = document.createElement('span');
  pill.className = `pill ${errs ? 'err' : warns ? 'warn' : 'ok'}`;
  pill.textContent = errs ? 'No válido' : warns ? 'Válido con avisos' : 'Válido';
  const txt = document.createElement('span');
  txt.textContent = errs
    ? `${errs} de ${total} comprobaciones fallan: descargas bloqueadas.`
    : `${total} comprobaciones superadas${warns ? ` (${warns} avisos)` : ''}. Archivos listos para descargar.`;
  sum.append(pill, txt);

  const wrap = $('val-groups');
  wrap.innerHTML = '';
  for (const [name, rep] of groups) {
    const det = document.createElement('details');
    det.className = 'val-group';
    if (rep.errors.length) det.open = true;
    const s = document.createElement('summary');
    const n = document.createElement('span');
    n.className = 'name';
    n.textContent = name;
    const p = document.createElement('span');
    p.className = `pill ${rep.errors.length ? 'err' : rep.warnings.length ? 'warn' : 'ok'}`;
    p.textContent = `${rep.checks.filter((c) => c.status === 'ok').length}/${rep.checks.length}`;
    s.append(n, p);
    const ul = document.createElement('ul');
    ul.className = 'checks';
    for (const c of rep.checks) {
      const li = document.createElement('li');
      const ic = document.createElement('span');
      ic.className = `ic ${c.status}`;
      ic.textContent = c.status === 'ok' ? '✓' : c.status === 'warn' ? '!' : '✗';
      ic.setAttribute('aria-label', c.status === 'ok' ? 'correcto' : c.status === 'warn' ? 'aviso' : 'error');
      const body = document.createElement('span');
      body.textContent = c.label;
      const d = document.createElement('span');
      d.className = 'detail';
      d.textContent = c.detail;
      body.append(d);
      li.append(ic, body);
      ul.append(li);
    }
    det.append(s, ul);
    wrap.append(det);
  }
}

function renderData() {
  const c = state.result.content;
  const rows = [
    ['Nombre', c.nombre, null, true],
    ['Origo / procedencia', c.origo, null, true],
    ['Civitas', c.civitas, c.provincia.civitasIsCapital ? 'Capital provincial (la procedencia nombra la provincia)' : null, true],
    ['Provincia', c.provincia.display, `${c.provincia.es} · inferida por ${matchTypeName(c.provincia.matchType)} · ambientación histórica c. 120 d.C.`, true],
    ['Identificador ficticio', c.idFicticio, 'Numeración romana decorativa, sin formato de documento real', true],
    ['Fecha de emisión ficticia', c.fecha.latin, c.fecha.es, true],
    ['Texto decorativo en latín', c.motto.la, c.motto.es, true],
    ['Itinerario', c.route.map((s) => s.name).join(' → '), 'Distancias ficticias en millas romanas', false],
  ];
  const dl = $('fields');
  dl.innerHTML = '';
  for (const [k, v, note, latin] of rows) {
    const div = document.createElement('div');
    const dt = document.createElement('dt');
    dt.textContent = k;
    const dd = document.createElement('dd');
    const span = document.createElement('span');
    if (latin) span.className = 'latin';
    span.textContent = v;
    dd.append(span);
    if (note) {
      const sm = document.createElement('small');
      sm.textContent = note;
      dd.append(sm);
    }
    div.append(dt, dd);
    dl.append(div);
  }
  $('data-note').textContent = `${c.fiction.es} · ${c.fiction.la}`;
}

function renderAll() {
  renderPreview();
  renderReadout();
  renderValidation();
  renderData();
  const ok = !!state.result?.ok;
  for (const id of ['dl-dxf', 'dl-plan', 'dl-all', 'copy-dxf', 'dl-svg']) $(id).disabled = !ok;
  $('dl-status').textContent = '';
}

// ---------------------------------------------------------------------------
// Descargas
// ---------------------------------------------------------------------------

let downloadsPromise = null;
const inViewer = () => typeof window.claude === 'object' && window.claude && typeof window.claude.use === 'function';

function getDownloads() {
  if (!inViewer()) return Promise.resolve(null);
  if (!downloadsPromise) {
    downloadsPromise = Promise.resolve()
      .then(() => window.claude.use('downloads'))
      .catch(() => null);
  }
  return downloadsPromise;
}

function anchorDownload(filename, data, mime) {
  const blob = data instanceof Blob ? data : new Blob([data], { type: mime || 'application/octet-stream' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

function status(msg, kind = '') {
  const el = $('dl-status');
  el.className = `dl-status ${kind}`;
  el.textContent = msg;
}

/**
 * Entrega un archivo. En el visor de Claude, los formatos no admitidos (DXF)
 * se empaquetan en un ZIP con el mismo nombre base.
 */
async function deliver(file) {
  const dl = await getDownloads();
  if (dl) {
    let filename = file.name;
    let data = file.data;
    const ext = filename.split('.').pop().toLowerCase();
    if (!['zip', 'svg', 'txt', 'json'].includes(ext)) {
      data = await createZip([{ name: file.name, data: file.data }]);
      filename = `${file.name.replace(/\.[^.]+$/, '')}_${ext}.zip`;
    }
    const blob = data instanceof Uint8Array ? new Blob([data]) : new Blob([data]);
    try {
      await dl.save({ filename, data: blob });
      return { ok: true, filename };
    } catch (e) {
      const code = e && e.code;
      if (code === 'declined') return { ok: false, msg: 'Descarga cancelada.' };
      if (code === 'rate_limited') return { ok: false, msg: 'Ya hay una descarga pendiente de confirmar: acéptala o espera unos segundos.' };
      if (code === 'extension_not_enabled' || code === 'rejected_extension') return { ok: false, msg: 'Este visor no permite guardar ese formato. Usa «Copiar DXF al portapapeles».' };
      return { ok: false, msg: 'El visor no permite descargas ahora mismo. Usa «Copiar DXF al portapapeles» o abre la versión local de la aplicación.' };
    }
  }
  if (inViewer()) {
    return { ok: false, msg: 'Las descargas no están disponibles en esta vista. Usa «Copiar DXF al portapapeles».' };
  }
  anchorDownload(file.name, file.data, file.mime);
  return { ok: true, filename: file.name };
}

function fileSet() {
  return buildFileSet(state.result);
}

async function onDownload(kind) {
  if (!state.result?.ok) return;
  status('Preparando archivo…');
  const files = fileSet();
  let res;
  if (kind === 'dxf') res = await deliver(files.find((f) => f.kind === 'dxf'));
  else if (kind === 'plan') res = await deliver(files.find((f) => f.kind === 'plan'));
  else if (kind === 'svg') res = await deliver(files.find((f) => f.name.endsWith('_vista-material.svg')));
  else {
    const zip = await createZip(files);
    res = await deliver({ name: `${baseName(state.result)}.zip`, data: zip, mime: 'application/zip' });
  }
  if (res.ok) status(`Archivo entregado: ${res.filename}`, 'ok');
  else status(res.msg, 'err');
}

async function onCopy() {
  if (!state.result?.ok) return;
  const text = state.result.dxf.design.text;
  try {
    await navigator.clipboard.writeText(text);
    status(`DXF copiado (${(text.length / 1024).toFixed(0)} KB). Pégalo en un archivo de texto y guárdalo con extensión .dxf.`, 'ok');
  } catch {
    status('El navegador no ha permitido copiar al portapapeles.', 'err');
  }
}

async function updateDownloadNote() {
  const note = $('dl-note');
  if (!inViewer()) {
    note.textContent = 'Los DXF se descargan directamente; «Descargar todo» entrega un ZIP con los dos DXF, las vistas SVG, la ficha técnica y la configuración.';
    return;
  }
  note.textContent = 'Comprobando la descarga de archivos en este visor…';
  const dl = await getDownloads();
  note.textContent = dl
    ? 'En el visor de Claude cada DXF se entrega dentro de un .zip (el visor no guarda .dxf sueltos). «Descargar todo» incluye ambos DXF, las vistas SVG, la ficha técnica y la configuración.'
    : 'Este visor no permite guardar archivos: usa «Copiar DXF al portapapeles» o la versión local de la aplicación (dist/officina-tesserarum.html).';
}

// ---------------------------------------------------------------------------
// Arranque
// ---------------------------------------------------------------------------

function init() {
  // En pantallas estrechas la personalización empieza plegada para ver antes la vista previa
  if (window.matchMedia && window.matchMedia('(max-width: 920px)').matches) $('custom').open = false;
  restoreForm();
  updateHints();
  $('form').addEventListener('submit', onGenerate);
  $('form').addEventListener('input', () => {
    updateHints();
    markStale();
  });
  $('form').addEventListener('change', () => {
    updateHints();
    markStale();
  });
  $('reset').addEventListener('click', resetForm);
  $('tab-material').addEventListener('click', () => setView('material'));
  $('tab-layers').addEventListener('click', () => setView('layers'));
  $('tab-plan').addEventListener('click', () => setView('plan'));
  $('zoom-in').addEventListener('click', () => {
    state.zoomIndex = Math.min(ZOOMS.length - 1, state.zoomIndex + 1);
    applyZoom();
  });
  $('zoom-out').addEventListener('click', () => {
    state.zoomIndex = Math.max(0, state.zoomIndex - 1);
    applyZoom();
  });
  $('zoom-fit').addEventListener('click', () => {
    state.zoomIndex = 0;
    applyZoom();
  });
  $('dl-dxf').addEventListener('click', () => onDownload('dxf'));
  $('dl-plan').addEventListener('click', () => onDownload('plan'));
  $('dl-all').addEventListener('click', () => onDownload('all'));
  $('dl-svg').addEventListener('click', () => onDownload('svg'));
  $('copy-dxf').addEventListener('click', onCopy);
  let rt = null;
  window.addEventListener('resize', () => {
    clearTimeout(rt);
    rt = setTimeout(applyZoom, 120);
  });
  updateDownloadNote();
  onGenerate();
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
else init();
