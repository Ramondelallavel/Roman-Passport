/**
 * Configuración por defecto, límites y validación de la configuración y de
 * los datos de entrada. Todas las medidas están en milímetros (antes de aplicar
 * la escala y la conversión de unidades de exportación).
 */

export const STYLE_IDS = ['marmol', 'pergamino', 'militar', 'senado', 'tabula'];
export const LANGUAGE_IDS = ['la-es', 'la', 'es', 'en-la'];
export const UNIT_IDS = ['mm', 'cm', 'in'];
export const FOLD_TYPES = ['zigzag', 'roll'];
export const TEXT_MODES = ['geometry', 'text', 'both'];
export const DXF_VERSIONS = ['R2000', 'R12'];
export const FOLD_LINE_STYLES = ['continuous', 'dashed'];

export const DEFAULT_CONFIG = Object.freeze({
  style: 'marmol',
  panelWidth: 90, // ancho de cada panel (mm)
  height: 130, // alto del documento (mm)
  panels: 3, // número de paneles/páginas
  foldType: 'zigzag', // 'zigzag' (acordeón) | 'roll' (enrollado, cara grabada hacia dentro)
  foldCompensation: 1.5, // reducción por panel interior en plegado enrollado (mm)
  scale: 1, // escala global (1 = 100 %)
  textSize: 3.2, // altura de mayúscula del texto principal (mm)
  ornament: 2, // 0 sobrio · 1 clásico · 2 ornamentado · 3 imperial
  language: 'la-es', // 'la-es' | 'la' | 'es' | 'en-la'
  lineWidth: 0.2, // grosor de línea de grabado (mm) → vista previa y lineweight DXF R2000
  units: 'mm', // unidades de exportación: 'mm' | 'cm' | 'in'
  margin: 5, // margen de seguridad respecto a corte y pliegues (mm)
  cornerRadius: 3, // radio de las esquinas del contorno de corte (mm)
  foldNotches: false, // muescas en V en los extremos de cada pliegue
  foldLineStyle: 'continuous', // 'continuous' (una línea, tipo de línea discontinuo) | 'dashed' (segmentos reales)
  textMode: 'geometry', // 'geometry' (trazos) | 'text' (entidades TEXT) | 'both'
  dxfVersion: 'R2000', // 'R2000' (AC1015, unidades y grosores) | 'R12' (AC1009, máxima compatibilidad)
});

export const LIMITS = Object.freeze({
  panelWidth: [40, 300],
  height: [50, 400],
  panels: [2, 6],
  foldCompensation: [0, 5],
  scale: [0.25, 4],
  textSize: [1.5, 8],
  ornament: [0, 3],
  lineWidth: [0.05, 1],
  margin: [2, 20],
  cornerRadius: [0, 15],
});

const NUMERIC_LABELS = {
  panelWidth: 'Ancho de panel',
  height: 'Alto',
  panels: 'Número de paneles',
  foldCompensation: 'Compensación de plegado',
  scale: 'Escala',
  textSize: 'Tamaño de texto',
  ornament: 'Nivel de ornamentación',
  lineWidth: 'Grosor de línea',
  margin: 'Margen de seguridad',
  cornerRadius: 'Radio de esquinas',
};

const ENUMS = {
  style: [STYLE_IDS, 'Estilo'],
  language: [LANGUAGE_IDS, 'Idioma'],
  units: [UNIT_IDS, 'Unidades'],
  foldType: [FOLD_TYPES, 'Tipo de plegado'],
  textMode: [TEXT_MODES, 'Modo de texto'],
  dxfVersion: [DXF_VERSIONS, 'Versión DXF'],
  foldLineStyle: [FOLD_LINE_STYLES, 'Estilo de línea de plegado'],
};

/**
 * Combina la configuración del usuario con los valores por defecto y la valida.
 * Devuelve { config, errors } — `errors` es una lista de mensajes en castellano.
 */
export function normalizeConfig(user = {}) {
  const config = { ...DEFAULT_CONFIG };
  const errors = [];
  for (const [key, value] of Object.entries(user || {})) {
    if (!(key in DEFAULT_CONFIG) || value === undefined || value === null || value === '') continue;
    config[key] = value;
  }
  for (const [key, [min, max]] of Object.entries(LIMITS)) {
    const n = Number(config[key]);
    if (!Number.isFinite(n)) {
      errors.push(`${NUMERIC_LABELS[key]}: introduce un número válido.`);
      config[key] = DEFAULT_CONFIG[key];
      continue;
    }
    if (n < min || n > max) {
      errors.push(`${NUMERIC_LABELS[key]}: debe estar entre ${min} y ${max} (has puesto ${n}).`);
    }
    config[key] = Math.min(max, Math.max(min, n));
  }
  config.panels = Math.round(config.panels);
  config.ornament = Math.round(config.ornament);
  for (const [key, [allowed, label]] of Object.entries(ENUMS)) {
    if (!allowed.includes(config[key])) {
      errors.push(`${label}: valor no válido «${config[key]}». Opciones: ${allowed.join(', ')}.`);
      config[key] = DEFAULT_CONFIG[key];
    }
  }
  config.foldNotches = config.foldNotches === true || config.foldNotches === 'true';

  // Coherencia geométrica: el margen y las esquinas deben caber en el panel.
  const minSide = Math.min(config.panelWidth - config.foldCompensation * Math.max(0, config.panels - 2), config.height);
  if (config.margin * 2 + 20 > minSide) {
    errors.push(`Margen de seguridad: con ${config.margin} mm no queda zona útil en un panel de ${minSide.toFixed(1)} mm.`);
  }
  if (config.cornerRadius > config.margin + 2) {
    errors.push(`Radio de esquinas: no puede superar el margen de seguridad + 2 mm (${config.margin + 2} mm).`);
  }
  if (config.foldType === 'roll') {
    const narrowest = config.panelWidth - config.foldCompensation * Math.max(0, config.panels - 2);
    if (narrowest < LIMITS.panelWidth[0]) {
      errors.push(`Compensación de plegado: el panel más interior quedaría de ${narrowest.toFixed(1)} mm (mínimo ${LIMITS.panelWidth[0]} mm).`);
    }
  }
  return { config, errors };
}

const CONTROL_CHARS = /[\u0000-\u001f\u007f]/;

/** Valida los datos introducidos por el usuario. */
export function validateInput(input = {}) {
  const errors = [];
  const nombre = String(input.nombre ?? '').trim().replace(/\s+/g, ' ');
  const procedencia = String(input.procedencia ?? '').trim().replace(/\s+/g, ' ');
  if (!nombre) errors.push({ field: 'nombre', message: 'Falta el nombre: escribe el nombre de la persona (por ejemplo, «Marcus Valerius»).' });
  else if (nombre.length < 2) errors.push({ field: 'nombre', message: 'El nombre es demasiado corto: usa al menos 2 caracteres.' });
  else if (nombre.length > 60) errors.push({ field: 'nombre', message: `El nombre es demasiado largo (${nombre.length} caracteres): el máximo es 60.` });
  else if (!/\p{L}/u.test(nombre)) errors.push({ field: 'nombre', message: 'El nombre debe contener letras.' });
  else if (CONTROL_CHARS.test(nombre)) errors.push({ field: 'nombre', message: 'El nombre contiene caracteres de control no válidos.' });

  if (!procedencia) errors.push({ field: 'procedencia', message: 'Falta la procedencia: escribe una ciudad, provincia o territorio (por ejemplo, «Hispania Tarraconensis» o «Sevilla»).' });
  else if (procedencia.length < 2) errors.push({ field: 'procedencia', message: 'La procedencia es demasiado corta: usa al menos 2 caracteres.' });
  else if (procedencia.length > 60) errors.push({ field: 'procedencia', message: `La procedencia es demasiado larga (${procedencia.length} caracteres): el máximo es 60.` });
  else if (!/\p{L}/u.test(procedencia)) errors.push({ field: 'procedencia', message: 'La procedencia debe contener letras.' });
  else if (CONTROL_CHARS.test(procedencia)) errors.push({ field: 'procedencia', message: 'La procedencia contiene caracteres de control no válidos.' });
  return { input: { nombre, procedencia }, errors };
}

/** Factor mm → unidad de exportación y código $INSUNITS. */
export const UNIT_INFO = Object.freeze({
  mm: { factor: 1, insunits: 4, measurement: 1, label: 'mm', decimals: 1 },
  cm: { factor: 0.1, insunits: 5, measurement: 1, label: 'cm', decimals: 2 },
  in: { factor: 1 / 25.4, insunits: 1, measurement: 0, label: 'in', decimals: 3 },
});
