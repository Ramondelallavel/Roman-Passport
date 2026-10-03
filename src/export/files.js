/**
 * Sistema de exportación: construye el conjunto de archivos entregables a
 * partir del resultado del pipeline (DXF de diseño, DXF del plano, vistas SVG,
 * ficha técnica y configuración reproducible). Lo usan la interfaz y la CLI.
 */

import { renderSVG } from './svgRenderer.js';
import { getStyle, ORNAMENT_LEVELS, LANGUAGE_NAMES } from '../config/styles.js';
import { describeContent, matchTypeName } from '../content/contentGenerator.js';
import { APP_NAME, APP_VERSION } from '../core/pipeline.js';

export function slugify(str) {
  return String(str).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()
    .replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40) || 'documento';
}

export function baseName(result) {
  return `tessera_${slugify(result.input.nombre)}_${result.config.style}`;
}

/** Guía de capas para corte/grabado (texto). */
export function layerGuide(result) {
  return [
    'CORTE           Rojo     Corte pasante (contorno cerrado). Lo último en cortarse.',
    'PLEGADO         Verde    Marcar/rayar a baja potencia o hendir. Monte: trazo-punto · Valle: discontinuo.',
    'GRABADO         Azul     Grabado vectorial de marcos, filetes y cartelas.',
    'TEXTO           Blanco   Textos (tipografía de trazo único: grabado vectorial o fresa en V).',
    'DECORACION      Magenta  Ornamentación (laureles, águila, columnas, cenefas, sellos).',
    'MARCA_FICCION   Naranja  Marca obligatoria «DOCUMENTO FICTICIO». Grabar siempre.',
    'MARGEN          Gris     Zona segura. Referencia: NO fabricar (no imprimible en R2000).',
    ...(result.config.textMode === 'both' ? ['TEXTO_EDITABLE  Blanco   Copia editable de los textos, capa apagada: NO fabricar.'] : []),
  ];
}

const pad = (s, n) => String(s).padEnd(n);

/** Ficha técnica en texto plano. */
export function technicalSheet(result) {
  const { content, config, layout, dxf, reports, units } = result;
  const style = getStyle(config.style);
  const u = (mm) => `${(mm * units.factor).toFixed(units.decimals).replace(/\.?0+$/, '')} ${units.label}`;
  const status = (c) => (c.status === 'ok' ? '[OK]  ' : c.status === 'warn' ? '[AVISO]' : '[ERROR]');
  const lines = [];
  lines.push(`${APP_NAME} ${APP_VERSION} — FICHA TÉCNICA`);
  lines.push('='.repeat(72));
  lines.push(content.fiction.es);
  lines.push(content.fiction.la);
  lines.push('Pieza de atrezo para recreación histórica, juego, evento, cosplay o decoración.');
  lines.push('No imita ni reproduce ningún pasaporte o documento oficial real.');
  lines.push('');
  lines.push('DATOS GENERADOS');
  lines.push('-'.repeat(72));
  lines.push(describeContent(content));
  lines.push(`Inferencia de provincia: ${matchTypeName(content.provincia.matchType)}${content.provincia.matchedKey ? ` («${content.provincia.matchedKey}»)` : ''}; confianza ${content.provincia.confidence}.`);
  lines.push('');
  lines.push('CONFIGURACIÓN');
  lines.push('-'.repeat(72));
  lines.push(`Estilo: ${style.name} · Ornamentación: ${config.ornament} (${ORNAMENT_LEVELS[config.ornament]}) · Idioma: ${LANGUAGE_NAMES[config.language]}`);
  lines.push(`Paneles: ${config.panels} · Plegado: ${config.foldType === 'roll' ? 'enrollado' : 'acordeón'} · Escala: ${Math.round(config.scale * 100)} %`);
  lines.push(`Texto base: ${config.textSize} mm · Grosor de línea: ${config.lineWidth} mm · Modo de texto: ${config.textMode}`);
  lines.push(`DXF: ${config.dxfVersion} · Unidades: ${units.label} · Línea de plegado: ${config.foldLineStyle} · Muescas: ${config.foldNotches ? 'sí' : 'no'}`);
  lines.push('');
  lines.push('MEDIDAS (calculadas automáticamente)');
  lines.push('-'.repeat(72));
  lines.push(`Hoja desplegada: ${u(layout.width)} × ${u(layout.height)}`);
  layout.panels.forEach((p) => lines.push(`  P${p.index} ${pad(p.name, 14)} x ${u(p.x0)} → ${u(p.x1)}  (ancho ${u(p.w)})`));
  layout.folds.forEach((f) => lines.push(`  F${f.index} ${pad(f.dir, 6)} en x = ${u(f.x)} · orden ${f.order}`));
  lines.push(`Margen de seguridad: ${u(layout.margin)} · Radio de esquinas: ${u(layout.radius)}`);
  lines.push('');
  lines.push('ARCHIVOS DXF');
  lines.push('-'.repeat(72));
  for (const [k, d] of Object.entries(dxf)) {
    lines.push(`${k === 'design' ? 'Diseño' : 'Plano '}: ${d.acadver} · ${d.bytes.length.toLocaleString('es-ES')} bytes · ${d.stats.entities} entidades (${d.stats.POLYLINE} polilíneas, ${d.stats.LINE} líneas, ${d.stats.CIRCLE} círculos, ${d.stats.ARC} arcos, ${d.stats.TEXT} textos)`);
  }
  lines.push(`Huella del diseño: ${result.fingerprint} · Huella del plano: ${result.planFingerprint}`);
  lines.push('');
  lines.push('CAPAS');
  lines.push('-'.repeat(72));
  lines.push(...layerGuide(result));
  lines.push('');
  lines.push('VALIDACIÓN (antes de la descarga)');
  lines.push('-'.repeat(72));
  for (const [name, rep] of [['Geometría', reports.geometry], ['Plano', reports.plan], ['DXF diseño', reports.designDxf], ['DXF plano', reports.planDxf]]) {
    lines.push(`${name}: ${rep.ok ? 'VÁLIDO' : 'CON ERRORES'}`);
    for (const c of rep.checks) lines.push(`  ${status(c)} ${c.label} — ${c.detail}`);
  }
  lines.push('');
  lines.push('REPRODUCIBILIDAD');
  lines.push('-'.repeat(72));
  lines.push('Los mismos datos y la misma configuración generan exactamente los mismos archivos.');
  lines.push(`Entrada: ${JSON.stringify(result.input)}`);
  lines.push(`Configuración: ${JSON.stringify(config)}`);
  return `${lines.join('\n')}\n`;
}

/** Conjunto completo de archivos entregables. */
export function buildFileSet(result, { svg = true } = {}) {
  const base = baseName(result);
  const style = getStyle(result.config.style);
  const files = [
    { name: `${base}.dxf`, data: result.dxf.design.bytes, mime: 'application/dxf', kind: 'dxf', description: 'Diseño para fabricación (corte, plegado y grabado)' },
    { name: `${base}_plano-plegado.dxf`, data: result.dxf.plan.bytes, mime: 'application/dxf', kind: 'plan', description: 'Plano de plegado con cotas' },
  ];
  if (svg) {
    files.push(
      { name: `${base}_vista-material.svg`, data: renderSVG(result.design, { mode: 'material', material: style.material, lineWidth: Math.max(0.18, result.config.lineWidth), background: '#ffffff', idPrefix: 'm' }), mime: 'image/svg+xml', kind: 'svg', description: 'Vista previa simulando el material' },
      { name: `${base}_vista-capas.svg`, data: renderSVG(result.design, { mode: 'technical', lineWidth: 0.2, background: '#ffffff', idPrefix: 't' }), mime: 'image/svg+xml', kind: 'svg', description: 'Vista técnica por capas' },
      { name: `${base}_plano-plegado.svg`, data: renderSVG(result.plan, { mode: 'technical', lineWidth: 0.2, background: '#ffffff', idPrefix: 'p' }), mime: 'image/svg+xml', kind: 'svg', description: 'Plano de plegado (imagen)' },
    );
  }
  files.push(
    { name: `${base}_ficha.txt`, data: technicalSheet(result), mime: 'text/plain', kind: 'txt', description: 'Ficha técnica y validación' },
    { name: `${base}_configuracion.json`, data: `${JSON.stringify({ app: APP_NAME, version: APP_VERSION, input: result.input, config: result.config, fingerprint: result.fingerprint }, null, 2)}\n`, mime: 'application/json', kind: 'json', description: 'Datos y configuración para reproducir el resultado' },
  );
  return files;
}
