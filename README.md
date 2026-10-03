# Officina Tesserarum

**Generador de pasaportes romanos ficticios** —piezas de atrezo para recreación histórica, juegos, eventos, cosplay y decoración— con exportación **DXF lista para corte láser, CNC y CAD**, plano de plegado acotado y vista previa.

> **DOCUMENTO FICTICIO — RECREACIÓN HISTÓRICA — SIN VALIDEZ OFICIAL**
> *DOCVMENTVM FICTVM — SINE VALORE OFFICIALI*
>
> Los documentos generados no imitan ni reproducen pasaportes modernos: no usan sus formatos, tamaños, numeraciones, logotipos, elementos de seguridad, códigos ni zonas legibles por máquina. La marca de ficción se graba siempre, en todos los paneles.

![Mármol romano — Marcus Valerius](docs/img/estilo-marmol.png)

El usuario sólo introduce **Nombre** y **Procedencia** y elige un **estilo**. La aplicación genera:

1. **DXF de fabricación** separado por capas (`CORTE`, `GRABADO`, `TEXTO`, `PLEGADO`, `DECORACION`, `MARGEN`, `MARCA_FICCION`).
2. **DXF del plano de plegado** (cotas en mm, zonas de panel, márgenes, orden y sentido de plegado, rótulos «PLEGAR», perfil esquemático y cajetín).
3. **Vista previa** (acabado simulado del material, capas DXF y plano).
4. **Descarga de todo** en un ZIP (los dos DXF, tres SVG, ficha técnica con la validación y la configuración para reproducir el resultado).

Antes de ofrecer cualquier descarga se ejecutan **36 comprobaciones** de geometría y de estructura DXF; si alguna falla, las descargas quedan bloqueadas.

---

## Índice

- [Uso inmediato](#uso-inmediato)
- [Instalación y ejecución](#instalación-y-ejecución)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Arquitectura](#arquitectura)
- [Ejemplo: Marcus Valerius, Hispania Tarraconensis](#ejemplo-marcus-valerius-hispania-tarraconensis)
- [El DXF de fabricación](#el-dxf-de-fabricación)
- [El plano de plegado](#el-plano-de-plegado)
- [Validación](#validación)
- [Personalización](#personalización)
- [Cómo modificar dimensiones y diseño](#cómo-modificar-dimensiones-y-diseño)
- [Compatibilidad comprobada](#compatibilidad-comprobada)
- [Limitaciones conocidas](#limitaciones-conocidas)

---

## Uso inmediato

- **Versión publicada en Claude** (artefacto): ábrela desde la conversación en la que se creó. Dentro del visor de Claude, cada DXF se entrega dentro de un `.zip` porque el visor no guarda archivos `.dxf` sueltos; también puedes usar «Copiar DXF al portapapeles».
- **Sin instalar nada**: abre `dist/officina-tesserarum.html` con doble clic en cualquier navegador moderno. Funciona sin conexión (las fuentes de Google se sustituyen por fuentes del sistema si no hay red) y descarga los `.dxf` directamente.

## Instalación y ejecución

Requisitos: **Node.js 18 o superior**. El proyecto **no tiene dependencias** de npm (no hace falta `npm install`).

```bash
git clone <este repositorio>
cd Roman-Passport

npm start                 # servidor de desarrollo → http://localhost:5173
npm test                  # 26 pruebas automáticas (node --test)
npm run build             # genera dist/officina-tesserarum.html y dist/artifact.html
npm run example           # regenera examples/… (Marcus Valerius)
```

### Línea de comandos

El mismo motor está disponible por consola (útil para lotes o integración):

```bash
node scripts/generate.mjs --nombre "Marcus Valerius" --procedencia "Hispania Tarraconensis" \
     --estilo marmol --paneles 3 --ancho 90 --alto 130 --escala 1 --texto 3.2 \
     --ornamentacion 2 --idioma la-es --grosor 0.2 --unidades mm --margen 5 \
     --plegado zigzag --dxf R2000 --modo-texto geometry --linea-plegado continuous \
     [--muescas] [--zip] --out carpeta/de/salida
```

Si faltan datos, la CLI explica qué falta y termina con código 2; si la validación falla, no escribe ningún archivo y termina con código 1.

### Validación externa opcional (Python)

```bash
pip install ezdxf matplotlib
python tools/validate_dxf.py examples/marcus-valerius/*.dxf --png
```

Lee cada DXF con [ezdxf](https://ezdxf.mozman.at/), ejecuta su auditoría, comprueba capas, unidades y cierre del contorno de corte, y (con `--png`) renderiza una imagen.

## Estructura del proyecto

```
Roman-Passport/
├── index.html                    Página de la aplicación (desarrollo)
├── package.json                  Scripts npm (sin dependencias)
├── src/
│   ├── ui/                       1. INTERFAZ DE USUARIO
│   │   ├── app.js                   formulario, vistas, informe, descargas
│   │   └── styles.css               estilos (modo claro y oscuro)
│   ├── content/                  2. GENERADOR DE CONTENIDO
│   │   ├── contentGenerator.js      campos, títulos, lema, itinerario, sellos
│   │   ├── provinces.js             43 provincias (c. 120 d.C.), 672 ciudades, territorios exteriores
│   │   ├── latin.js                 números romanos, calendario romano, lemas
│   │   └── random.js                azar determinista (hash + PRNG sembrado)
│   ├── geometry/                 3. MOTOR GEOMÉTRICO
│   │   ├── drawing.js               modelo de entidades, transformaciones, bulges
│   │   ├── strokeFont.js            tipografía de trazo único (capitales romanas)
│   │   ├── textLayout.js            ajuste automático de textos
│   │   ├── ornaments.js             cenefas, laurel, águila, columnas, sellos…
│   │   ├── layout.js                paneles, pliegues, márgenes y contorno
│   │   └── designBuilder.js         composición de cada panel
│   ├── dxf/dxfWriter.js          4. GENERADOR DXF (R12 y R2000, propio)
│   ├── foldplan/foldPlanBuilder.js 5. GENERADOR DEL PLANO DE PLEGADO
│   ├── validation/               6. VALIDADOR DE GEOMETRÍA Y DE DXF
│   │   ├── geometryValidator.js
│   │   └── dxfValidator.js          lector DXF independiente + relectura
│   ├── export/                   7. SISTEMA DE EXPORTACIÓN
│   │   ├── files.js                 conjunto de archivos y ficha técnica
│   │   ├── svgRenderer.js           vistas previas SVG fieles al DXF
│   │   └── zip.js                   ZIP determinista (DEFLATE si está disponible)
│   ├── config/
│   │   ├── defaults.js              valores por defecto, límites y validación
│   │   └── styles.js                los cinco estilos
│   └── core/pipeline.js          orquestación completa
├── scripts/
│   ├── build.mjs                 empaquetador sin dependencias → dist/
│   ├── generate.mjs              línea de comandos
│   └── serve.mjs                 servidor estático de desarrollo
├── tools/validate_dxf.py         validación externa con ezdxf
├── tests/                        pruebas automáticas (node --test)
├── examples/                     ejemplos generados (DXF, plano, SVG, PNG)
├── docs/img/                     galería de estilos
└── dist/                         aplicación empaquetada (un solo HTML)
```

## Arquitectura

```
Nombre + Procedencia + Configuración
        │
        ▼
 config/defaults ── valida datos y parámetros (mensajes en castellano)
        │
        ▼
 content/ ─────────── provincia inferida, civitas, ID y fecha ficticios, lema…
        │
        ▼
 geometry/layout ──── hoja, paneles, pliegues (monte/valle), márgenes, contorno
        │
        ├──► geometry/designBuilder ──► Drawing «diseño» (mm)
        │          (ornaments + strokeFont + textLayout)
        └──► foldplan/foldPlanBuilder ► Drawing «plano» (mismo layout)
                    │
                    ▼
 dxf/dxfWriter ────── DXF R2000 o R12 (unidades, capas, tipos de línea)
                    │
                    ▼
 validation/ ──────── geometría + coincidencia plano/diseño + relectura del DXF
                    │
                    ▼
 export/ ──────────── DXF, SVG, ficha, configuración, ZIP  →  ui/ o CLI
```

Todo el motor es JavaScript puro (módulos ES) sin acceso al DOM, por lo que se ejecuta igual en el navegador y en Node.

## Ejemplo: Marcus Valerius, Hispania Tarraconensis

Archivos en [`examples/marcus-valerius/`](examples/marcus-valerius/) (configuración por defecto: estilo Mármol romano, 3 paneles de 90 × 130 mm, acordeón, DXF R2000 en mm):

| Archivo | Contenido |
|---|---|
| `tessera_marcus-valerius_marmol.dxf` | **DXF de fabricación** (2 352 entidades, 7 capas) |
| `tessera_marcus-valerius_marmol_plano-plegado.dxf` | **DXF del plano de plegado** |
| `…_vista-material.svg`, `…_vista-capas.svg`, `…_plano-plegado.svg` | vistas previas |
| `…_ficha.txt` | ficha técnica con datos, medidas, capas y resultado de la validación |
| `…_configuracion.json` | entrada + configuración para reproducir el resultado |
| `…marmol.zip` | todo lo anterior («DESCARGAR TODO») |
| `img/` | renders: vista previa, capas, plano, **LibreCAD** y **ezdxf** |

Datos generados:

```
NOMBRE: MARCVS VALERIVS
ORIGO / PROCEDENCIA: HISPANIA TARRACONENSIS
CIVITAS: TARRACO (capital provincial)
PROVINCIA: HISPANIA TARRACONENSIS — Hispania Tarraconense [inferida por nombre de provincia; ambientación histórica c. 120 d.C.]
IDENTIFICADOR FICTICIO: FICT·IV·MCCCXI
FECHA DE EMISIÓN FICTICIA: A.D. VIII KAL. OCT. DCCCLXXIV A.V.C. (= 24 DE SEPTIEMBRE DEL AÑO 121 D.C.)
TEXTO DECORATIVO EN LATÍN: «OMNES VIAE ROMAM DVCVNT» — TODOS LOS CAMINOS LLEVAN A ROMA
ITINERARIO: TARRACO → NARBO MARTIVS → ARELATE → GENVA → PISAE → ROMA
```

Vista de acabado (simulación del material) y vista técnica por capas:

![Vista de acabado](examples/marcus-valerius/img/vista-acabado.png)
![Vista por capas](examples/marcus-valerius/img/vista-capas.png)

El mismo DXF abierto en **LibreCAD 2.2** (exportado a PDF desde la línea de comandos) y renderizado por **ezdxf**:

![LibreCAD](examples/marcus-valerius/img/librecad-diseno.png)

Un segundo ejemplo, [`examples/livia-drusilla-senado-6-paneles-r12/`](examples/livia-drusilla-senado-6-paneles-r12/), muestra el estilo Senado con 6 paneles (portada, datos, inscripción, itinerario, sellos y contraportada), DXF **R12**, línea de plegado perforada y muescas.

## El DXF de fabricación

| Capa | Color ACI | Uso en láser / CNC |
|---|---|---|
| `CORTE` | 1 rojo | Corte pasante. Un único contorno **cerrado** (LWPOLYLINE/POLYLINE con esquinas en arco exacto). Cortar al final. |
| `PLEGADO` | 3 verde | Marcar a baja potencia o hendir. Monte: `PLIEGUE_MONTE` (trazo-punto); valle: `PLIEGUE_VALLE` (discontinuo). Opción «perforada»: segmentos reales. |
| `GRABADO` | 5 azul | Marcos, filetes, cartelas (tabula ansata). |
| `TEXTO` | 7 | Textos en **tipografía de trazo único** (o entidades TEXT si se elige). |
| `DECORACION` | 6 magenta | Cenefas, laurel, águila, columnas, sellos, iconos. |
| `MARCA_FICCION` | 30 naranja | Marca obligatoria «DOCUMENTO FICTICIO…». Grabar siempre. |
| `MARGEN` | 8 gris | Zona segura de referencia. **No fabricar** (no imprimible en R2000). |

Características:

- **Unidades**: milímetros por defecto (`$INSUNITS = 4` en R2000); también centímetros o pulgadas, con todas las coordenadas convertidas.
- **Versiones**: R2000/AC1015 (unidades, grosor de línea por capa, handles y diccionarios completos) o R12/AC1009 (máxima compatibilidad con software de láser antiguo; R12 no admite `$INSUNITS`).
- **Geometría limpia**: sin líneas duplicadas ni tramos superpuestos (se verifica), sin tramos de longitud cero, contornos cerrados donde hace falta, arcos exactos mediante *bulges*.
- **Textos convertibles a geometría**: por defecto los textos ya son polilíneas de trazo único (ideales para grabado vectorial, plóter o fresa en V). Opcionalmente se exportan como entidades TEXT editables con alineación *Fit* (ocupan exactamente el ancho calculado en cualquier programa) o ambas cosas (copia TEXT en una capa apagada `TEXTO_EDITABLE`).
- **Reproducible**: sin marcas de tiempo; los mismos datos producen el mismo archivo byte a byte (la ficha incluye su huella).
- **Vista inicial**: la tabla VPORT abre el dibujo encuadrado.

Extracto literal del DXF del ejemplo. Contorno de corte (polilínea cerrada, `70 = 1`; cada `42 0.414214` es un cuarto de círculo de esquina, R = 3 mm):

```
  0
LWPOLYLINE
  5
2B
330
1A
100
AcDbEntity
  8
CORTE
100
AcDbPolyline
 90
8
 70
1
 43
0.0
 10
3.0
 20
0.0
 10
267.0
 20
0.0
 42
0.414214
 10
270.0
 20
3.0
 10
270.0
 20
127.0
 42
0.414214
 10
267.0
 20
130.0
 10
3.0
…
```

Primer pliegue (monte, x = 90 mm, de borde a borde del contorno):

```
  0
LINE
  5
2C
330
1A
100
AcDbEntity
  8
PLEGADO
  6
PLIEGUE_MONTE
100
AcDbLine
 10
90.0
 20
0.0
 30
0.0
 11
90.0
 21
130.0
 31
0.0
```

## El plano de plegado

![Plano de plegado](examples/marcus-valerius/img/plano-plegado.png)

Se genera a partir del **mismo objeto de maquetación** que el diseño, y el validador comprueba que el contorno, los pliegues (posición y sentido) y las zonas seguras son idénticos. Incluye:

- contorno desplegado, líneas de plegado `PLEGADO_MONTE` / `PLEGADO_VALLE` y zonas seguras;
- **cotas en milímetros**: ancho total, cadena de paneles, alto, márgenes y posición de cada pliegue;
- identificación de cada panel (P1 PORTADA, P2 DATOS…);
- rótulos **«PLEGAR · MONTE/VALLE»** junto a cada línea y flechas de sentido («HACIA ATRÁS» / «HACIA DELANTE»);
- **orden de plegado** numerado bajo cada pliegue y pasos detallados;
- perfil esquemático del plegado con la cara grabada marcada;
- leyenda de tipos de línea y cajetín con dimensiones, escala 1:1, plegado, márgenes y huella del DXF.

Tipos de plegado:

- **Acordeón (zigzag)**: pliegues alternos monte/valle, paneles iguales. P1 (portada) queda encima con la cara grabada visible.
- **Enrollado**: todos los pliegues en valle (la cara grabada queda dentro, como un díptico romano). Los paneles interiores se estrechan automáticamente según la *compensación* para que encajen al cerrar.

## Validación

Se ejecuta automáticamente en cada generación (y también en la CLI). Resultado del ejemplo:

- **Geometría (11)**: capas obligatorias, coordenadas válidas, contorno cerrado, sin autointersecciones, medidas exactas (calculadas de forma independiente), pliegues anclados al contorno, todo el grabado dentro de la zona segura (holgura mínima a cortes y pliegues), sin duplicados ni solapes, textos ajustados, marca de ficción en todos los paneles, tamaño mínimo de detalle.
- **Plano (5)**: contorno idéntico al de corte, pliegues en la misma posición y sentido, márgenes idénticos, contorno cerrado, sin duplicados.
- **DXF (10 + 10)**: el archivo se vuelve a leer con un lector propio independiente del escritor: pares código/valor bien formados y tipados, secciones en orden y `EOF`, versión y unidades, tablas con recuentos exactos, capas y tipos de línea declarados, estructuras POLYLINE/LWPOLYLINE correctas, cierre de CORTE, handles únicos y propietarios válidos (R2000), mismo número de entidades por capa que el modelo y mismas coordenadas.

Además, el proyecto se ha probado con 400 combinaciones de estilo × paneles × ornamentación × idioma × unidades × versión DXF × modo de texto × plegado (todas válidas) y con `ezdxf` (0 errores y 0 reparaciones de auditoría).

## Personalización

| Parámetro | Interfaz | CLI | Por defecto | Rango |
|---|---|---|---|---|
| Ancho de cada panel | Ancho de panel | `--ancho` | 90 mm | 40–300 |
| Alto | Alto | `--alto` | 130 mm | 50–400 |
| Páginas / paneles | Páginas / paneles | `--paneles` | 3 | 2–6 |
| Escala global | Escala (%) | `--escala` | 100 % | 25–400 % |
| Tamaño de texto (altura de mayúscula) | Tamaño de texto | `--texto` | 3,2 mm | 1,5–8 |
| Nivel de ornamentación | Ornamentación | `--ornamentacion` | 2 | 0 sobrio · 1 clásico · 2 ornamentado · 3 imperial |
| Idioma | Idioma | `--idioma` | latín + español | `la-es`, `la`, `es`, `en-la` |
| Grosor de línea de grabado | Grosor de línea | `--grosor` | 0,2 mm | 0,05–1 |
| Unidades de exportación | Unidades | `--unidades` | mm | `mm`, `cm`, `in` |
| Margen de seguridad | Margen seguro | `--margen` | 5 mm | 2–20 |
| Radio de esquinas | Radio esquinas | `--radio` | 3 mm | 0–15 |
| Tipo de plegado | Plegado | `--plegado` | acordeón | `zigzag`, `roll` |
| Compensación (enrollado) | Compensación | `--compensacion` | 1,5 mm | 0–5 |
| Textos como | Textos como | `--modo-texto` | geometría | `geometry`, `text`, `both` |
| Versión DXF | Versión DXF | `--dxf` | R2000 | `R2000`, `R12` |
| Línea de plegado | Línea de plegado | `--linea-plegado` | continua | `continuous`, `dashed` |
| Muescas en V en los pliegues | casilla | `--muescas` | no | — |

Los textos largos se ajustan solos: primero se reparten en varias líneas (respetando los separadores «—»), después se reduce el tamaño y, si hace falta, se comprime horizontalmente dentro de un límite; si aun así un panel no cabe, se omiten elementos opcionales por orden de prioridad (nunca la marca de ficción ni los datos). Si algo no cabe, la validación lo indica y bloquea la descarga.

### Estilos

| | |
|---|---|
| **Mármol romano** — greca (meandro), columnas jónicas, águila en corona de laurel ![](docs/img/estilo-marmol.png) | **Pergamino** — marco de esquinas cóncavas con hederae ![](docs/img/estilo-pergamino.png) |
| **Militar romano** — dentículos, águila sobre rayo, gladios cruzados ![](docs/img/estilo-militar.png) | **Senado romano** — contario, corona con S·P·Q·R ![](docs/img/estilo-senado.png) |
| **Tabula histórica** — marco biselado de tablilla, tabula ansata ![](docs/img/estilo-tabula.png) | |

## Cómo modificar dimensiones y diseño

**Cambiar las medidas por defecto** — `src/config/defaults.js`, objeto `DEFAULT_CONFIG` (ancho de panel, alto, paneles, margen, radio, tamaño de texto…). Los límites admitidos están en `LIMITS`. Todas las demás medidas (cenefas, emblemas, cotas, posiciones) se calculan a partir de éstas.

**Cambiar los textos fijos** — `src/content/latin.js` (lemas `MOTTOS`, párrafos, colofón, marca de ficción) y `LABELS` en `src/content/contentGenerator.js` (etiquetas de los campos por idioma).

**Añadir o corregir ciudades y provincias** — `src/content/provinces.js`. Cada ciudad se escribe como `'NOMBRE LATINO|clave moderna|otra clave'`; las claves se comparan sin acentos ni mayúsculas.

**Crear un estilo nuevo** — añade una entrada en `src/config/styles.js` eligiendo:
`band` (`meander`, `dentil`, `beadReel`, `eggDart`, `concave`, `bevel`), `emblem` (`eagleWreath`, `eagleGladii`, `wreathSPQR`, `eagleSmallWreath`), `columns` (`ionic`, `doric` o `null`), `divider` (`hedera`, `sprig`, `line`), los títulos latinos y la paleta `material` de la vista previa. Añade su id a `STYLE_IDS` (`src/config/defaults.js`) y una opción al selector de `index.html`.

**Crear o retocar motivos** — `src/geometry/ornaments.js`. Cada motivo dibuja con un `Pen` (lápiz con transformación) en coordenadas locales: `pen.line`, `pen.poly(pts, cerrado, bulges)`, `pen.circle`, `pen.arc`, `pen.smooth`. Reglas para que siga validando: no compartir tramos colineales entre figuras (usa polilíneas abiertas cuando un lado ya lo dibuja otra figura) y no salir de la caja asignada.

**Cambiar qué va en cada panel** — `src/geometry/designBuilder.js` (`coverPanel`, `dataPanel`, `textPanel`, `routePanel`, `sealsPanel`, `backPanel`). Cada panel es una lista de elementos apilables `{ h, draw, optional, grow }`; el motor los reparte en vertical, reduce el tamaño si no caben y descarta los opcionales por prioridad.

**Ajustar la tipografía** — `src/geometry/strokeFont.js`: cada letra es un conjunto de trazos sobre una altura de mayúscula de 10 unidades, con remates (`hs`/`vs`) opcionales.

**Capas, colores y tipos de línea** — `designLayers()` y `LINETYPES` en `src/geometry/designBuilder.js`; las capas del plano en `PLAN_LAYERS` (`src/foldplan/foldPlanBuilder.js`).

Tras cualquier cambio: `npm test` y `npm run build`.

## Compatibilidad comprobada

- **ezdxf 1.4** (Python): lectura y auditoría sin errores ni reparaciones en R12 y R2000, en mm, cm y pulgadas, con textos como geometría o como TEXT.
- **LibreCAD 2.2**: apertura y exportación a PDF por línea de comandos (`librecad dxf2pdf`) de ambos DXF, R12 y R2000.
- La estructura R2000 (tablas, `BLOCK_RECORD`, diccionarios de objetos, presentaciones, `CLASSES`, handles y propietarios) sigue la que AutoCAD escribe y espera; R12 es el formato de intercambio más extendido en software de corte láser (LightBurn, RDWorks, LaserGRBL…).

## Limitaciones conocidas

- En **R12** no existe `$INSUNITS`: el archivo está en la unidad elegida, pero algunos programas preguntan la unidad al importar.
- Con «Textos como: entidades TEXT» el aspecto final depende de la fuente CAD (`txt`/Standard); la alineación *Fit* garantiza que cada línea ocupa exactamente su ancho, pero para fabricar se recomienda la geometría de trazo único.
- La inferencia de provincia es **ambientación**: las correspondencias ciudad moderna ↔ nombre latino son aproximadas y se marcan como tal en el propio documento.
- El visor de artefactos de Claude no permite guardar `.dxf` sueltos: allí se entregan dentro de un `.zip`.
