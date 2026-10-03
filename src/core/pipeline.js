/**
 * Orquestación completa: datos → contenido → geometría → DXF → validación.
 * Es la única función que necesitan la interfaz y la línea de comandos.
 */

import { normalizeConfig, validateInput, UNIT_INFO } from '../config/defaults.js';
import { generateContent } from '../content/contentGenerator.js';
import { computeLayout } from '../geometry/layout.js';
import { buildDesign } from '../geometry/designBuilder.js';
import { buildFoldPlan } from '../foldplan/foldPlanBuilder.js';
import { writeDXF } from '../dxf/dxfWriter.js';
import { cleanupDrawing, validateDesign, validatePlan } from '../validation/geometryValidator.js';
import { validateDXF } from '../validation/dxfValidator.js';
import { fingerprint } from '../content/random.js';
import { missingGlyphs } from '../geometry/strokeFont.js';

export const APP_NAME = 'Officina Tesserarum';
export const APP_VERSION = '1.0.0';

/**
 * Genera el documento completo.
 * Devuelve { ok, errors, input, config, content, layout, design, plan, dxf, reports, fingerprint, timings }.
 * Si faltan datos o la configuración no es válida, devuelve ok=false con
 * mensajes claros y no genera ningún archivo.
 */
export function generateDocument(rawInput, rawConfig = {}) {
  const t0 = nowMs();
  const { input, errors: inputErrors } = validateInput(rawInput);
  const { config, errors: configErrors } = normalizeConfig(rawConfig);
  if (inputErrors.length || configErrors.length) {
    return { ok: false, stage: 'entrada', inputErrors, configErrors, errors: [...inputErrors.map((e) => e.message), ...configErrors] };
  }
  const content = generateContent(input, config);
  const layout = computeLayout(config);

  const design = buildDesign(content, layout, config);
  const cleanDesign = cleanupDrawing(design);
  const t1 = nowMs();
  const designDxf = writeDXF(design, { version: config.dxfVersion, units: config.units });
  const fp = fingerprint(designDxf.bytes);

  const plan = buildFoldPlan(layout, content, config, { fingerprint: fp });
  const cleanPlan = cleanupDrawing(plan);
  const planDxf = writeDXF(plan, { version: config.dxfVersion, units: config.units });
  const t2 = nowMs();

  const reports = {
    geometry: validateDesign(design, layout, config),
    plan: validatePlan(plan, design, layout),
    designDxf: validateDXF(designDxf, design, { version: config.dxfVersion, units: config.units }),
    planDxf: validateDXF(planDxf, plan, { version: config.dxfVersion, units: config.units }),
  };
  const missing = missingGlyphs();
  const ok = Object.values(reports).every((r) => r.ok);
  return {
    ok,
    stage: ok ? 'completo' : 'validacion',
    errors: Object.values(reports).flatMap((r) => r.errors.map((c) => `${c.label}: ${c.detail}`)),
    warnings: [
      ...Object.values(reports).flatMap((r) => r.warnings.map((c) => `${c.label}: ${c.detail}`)),
      ...(missing.length ? [`Caracteres sin glifo sustituidos por espacio: ${missing.join(' ')}`] : []),
    ],
    input, config, content, layout, design, plan,
    dxf: { design: designDxf, plan: planDxf },
    cleanup: { design: cleanDesign, plan: cleanPlan },
    reports,
    fingerprint: fp,
    planFingerprint: fingerprint(planDxf.bytes),
    units: UNIT_INFO[config.units],
    timings: { geometry: Math.round(t1 - t0), dxf: Math.round(t2 - t1), total: Math.round(nowMs() - t0) },
  };
}

function nowMs() {
  return typeof performance !== 'undefined' ? performance.now() : Date.now();
}
