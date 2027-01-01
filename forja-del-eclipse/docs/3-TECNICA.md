# Documentación técnica

Para quien vaya a modificar el juego. No hace falta leerla para jugar ni para administrar el servidor.

---

## 1. Visión de conjunto

```
  Teléfono (Godot 4.8)                          Servidor (Docker)
 ┌───────────────────────┐   HTTPS / WSS   ┌──────────────────────────────────────────────┐
 │ interfaz · 3D · sonido │ ──────────────▶ │ puerta   Caddy: certificados, descargas       │
 │ predice su movimiento  │ ◀────────────── │ juego    Nakama 3.43 + módulo propio en Go    │
 │ nunca decide nada      │   10 veces/s    │ bd       PostgreSQL 16                        │
 └───────────────────────┘                 │ copias   copia diaria comprobada              │
                                           └──────────────────────────────────────────────┘
```

- **El servidor manda.** Simula el combate a 20 pasos por segundo, decide daño, botín, precios y recompensas, y guarda. El
  teléfono envía controles («me muevo hacia allí», «uso la habilidad 2») y dibuja lo que le cuentan.
- **El cliente adelanta** solo el movimiento propio y la animación de sus acciones, con una réplica exacta de la colisión del
  servidor. Si difieren, se corrige sin saltos. Lo hostil se dibuja adelantado al momento en que llegarán los controles:
  lo que se ve es lo que hay que esquivar.
- **Nakama** pone las cuentas, las sesiones, el canal en tiempo real, los amigos, el chat y las tablas. Todo lo demás
  (héroes, objetos, economía, gremios, partidas) es código propio con tablas propias `fe_*`.

| Carpeta | Qué hay | Tamaño |
|---|---|---|
| `client/` | Proyecto de Godot, editable | 31.000 líneas de GDScript, 211 MB de arte |
| `server/` | Módulo del servidor y sus pruebas | 42.000 líneas de Go |
| `tools/` | Generadores de contenido, arte y sonido; entrega y pruebas | 27.000 líneas de Python |
| `despliegue/` | Instalador, contenedores, copias, orden `forja` | |
| `docs/` | Manuales | |

---

## 2. Servidor

### Paquetes (`server/internal/`)

| Paquete | Responsabilidad |
|---|---|
| `content` | Lee los JSON de contenido, los valida y los ofrece con tipos |
| `mapa` | Genera regiones y mazmorras a partir de una semilla; colisión, rutas, visión |
| `rpg` | Reglas de personaje: estadísticas, afijos, botín, experiencia, rarezas |
| `sim` | Simulación de una partida: unidades, acciones, daño, mecánicas de jefes, modos de juego. Determinista |
| `red` | Protocolo binario entre servidor y teléfono |
| `partida` | Une simulación, jugadores conectados y guardado: entradas, cortes, regresos, salas, cola del Coliseo |
| `juego` | La cuenta: bolsa, forja, tiendas, misiones, gremios, correo, temporada, prestigio. Habla con la base de datos |
| `nakama` | El pegamento con Nakama: operaciones, avisos, tablas, web, panel |
| `seguro` | Ejecuta cualquier código sin que un fallo tire el servidor entero |
| `marca` | Graba la dirección del servidor en el APK sin romper su firma |
| `piloto`, `cliente`, `copia`, `prueba` | Solo para pruebas: un jugador automático, un cliente de red, una réplica del cliente |

`sim`, `rpg`, `mapa` y `partida` **no dependen de Nakama ni de la base de datos**: las pruebas ejecutan el mismo código que
producción.

### Guardado: nada se pierde ni se duplica

- Cada cuenta tiene una **cola** y cada envío lleva **número de secuencia**. Un envío fallido se repite con el mismo número
  hasta confirmarse; la base rechaza los repetidos (`fe_vuelco`). Un corte de la base no pierde ni duplica botín.
- Las operaciones del menú (comprar, forjar, vender…) son **una transacción** que bloquea la cuenta, comprueba saldo y
  objetos y anota el resultado junto a la **clave de idempotencia** que envía el teléfono (`fe_idem`): si se reintenta tras
  un corte, se devuelve el mismo resultado sin repetir el gasto.
- Cada moneda y objeto queda en un **libro** (`fe_ledger`, `fe_item_log`) con su origen.
- En partida se guarda cada 8 s, y enseguida lo importante. Al apagar se guarda a todo el mundo.
- Los objetos ancestrales llevan número de serie único por servidor (`fe_serial`).

### Conexión y reconexión

- El teléfono detecta la caída (cierre o 16 s de silencio) y reintenta con espera creciente, sin rendirse.
- El sitio en la partida se reserva **180 s** (90 en regiones). Al volver recibe el mapa y el estado completos.
- Tras reiniciar el servidor, las cuentas y el progreso siguen; las partidas en curso se cierran y se entra de nuevo.

### Identidad del teléfono y cambios de dirección

- Al instalarse, el juego crea un identificador al azar; con él entra sin pedir nada. Se guarda cifrado y por dirección de
  servidor, con una copia de seguridad del archivo.
- La dirección sale, por este orden, de lo que haya escrito el jugador, de la grabada en el APK y del archivo público `servidor.txt`
  (`Config.DIRECTORIO`). Un APK nuevo con otra dirección grabada manda sobre la anterior.
- Si la dirección es nueva para el teléfono pero ya tiene cuentas en otras, pregunta a `/forja/conozco` enviando solo un **resumen**
  del identificador. El servidor responde con otro resumen que incluye un número al azar y su propia dirección pública: no se puede
  calcular sin conocer el identificador, ni un servidor ajeno puede pedírselo al auténtico para hacerse pasar por él. Si cuadra, el
  teléfono sigue con la misma cuenta.

### Protocolo

- **Operaciones de cuenta**: RPC de Nakama `fe_<operación>` con `{"k": clave, "d": datos}` → `{"r": resultado, "s": cambios}`
  o `{"e": mensaje, "c": clase}`. Los cambios (`Sinc`) actualizan la copia local del teléfono.
- **Partida** (datos de *match*): 1 controles · 2 órdenes · 3 instantánea · 4 mapa · 5 sala · 6 cambios de cuenta · 7 final ·
  8 aviso. Los controles y las instantáneas son binarios (`internal/red/red.go`); los sucesos van en JSON detrás.
- Consumo medido: **8,8 KB/s de bajada y 2,2 de subida** por jugador en combate.

### Lo que se comprueba para evitar trampas

Velocidad y atajos (el servidor mueve al héroe), cadencia, costes, esperas y alcance; línea de visión; botín solo con
participación real; precios y límites de compra; nivel y acceso a cada destino; una sola conexión y una sola partida por
cuenta; límites de peticiones por cuenta y dirección; mensajes mal formados, gigantes o repetidos.

---

## 3. Cliente

Godot **4.8**, renderizador *Compatibility* (OpenGL ES 3.0), GDScript con tipos.

| Carpeta (`client/guiones/`) | Qué hay |
|---|---|
| `nucleo/` | Autocargas: `Config` (ajustes e identidad), `Datos` (contenido), `Red`, `Sesion` (copia del estado de la cuenta), `Grupo` (sala), `Charla`, `Sonido` |
| `app/` | Arranque, campamento 3D, viajes, notificaciones |
| `partida/` | La partida: predicción, unidades, cámara, mando táctil, HUD, efectos, mecánicas, minimapa |
| `mundo/` | Terreno, clima, figuras 3D, aspecto de héroes |
| `pantallas/` | Una por pantalla: inventario, forja, mapa, gremio, multijugador, coliseo… |
| `ui/` | Piezas de interfaz reutilizables |
| `arte/` | Carga asíncrona de modelos y texturas |

Autocargas útiles para tocar cosas: `Ui.abre("inventario")`, `Ui.opera("vender", {"its": [12]})`, `Sesion.heroe()`.

**Calidad**: tres niveles (baja, media, alta) más uno automático según el teléfono; 30, 45 o 60 imágenes por segundo; modo de
ahorro de batería; escala de resolución.

**Apertura**: mientras el motor carga se ve `client/arranque.png` (la portada con el mismo encuadre que le da `ui/portada.gd`; la
crea `tools/arte/laminas.py`), así que no hay pantalla negra ni salto al aparecer el título.

**Fluidez automática** (`nucleo/ritmo.gd`): durante la partida se cuentan las imágenes que salen de verdad. Si faltan, baja la
nitidez del mundo 3D (nunca la de la interfaz); si eso no ayuda, lo que falta es procesador y limita las imágenes por segundo para
que salgan regulares. Cuando sobra fuerza vuelve a subir, y lo aprendido se recuerda. Solo toca lo que esté en «Automática».

**Certificados**: la aplicación confía en las autoridades del teléfono. Si con ellas no puede comprobar el servidor, repite el
intento sumando las de `client/datos/raices.crt` (Let's Encrypt, ZeroSSL y Sectigo), porque Android 7.0 no conoce a Let's Encrypt.
Si usas un certificado de otra autoridad poco común, añádela a ese archivo.

**Carga**: las texturas van en ASTC (con alternativa ETC2), los modelos en formato propio de Godot ya convertido.

---

## 4. Contenido

Todo el contenido se escribe en Python (`tools/contenido/*.py`), se valida y se exporta a JSON para servidor y cliente:

```bash
python3 tools/contenido/build.py          # escribe client/datos y server/internal/content/data
python3 tools/contenido/build.py --check  # solo comprueba
```

El teléfono compara su huella con la del servidor al entrar y, si difieren, **descarga los datos nuevos**. Cambiar un precio,
un texto o el daño de un jefe no obliga a publicar otra aplicación.

Hay 10 clases, 100 habilidades, 649 objetos, 68 enemigos, 54 jefes, 24 mazmorras, 8 regiones, 8 arenas, 144 misiones,
56 encargos y 245 logros.

---

## 5. Arte y sonido

Todo sale de código reproducible, sin recursos de terceros salvo los indicados en [7-LICENCIAS.md](7-LICENCIAS.md).

| Qué | Cómo se regenera (en `tools/arte`) |
|---|---|
| Modelos 3D | `python3 fabrica.py [filtro] -j 4`: escultura por campos de distancia → malla → UV → texturas → GLB |
| Animaciones | `python3 anima.py` (esqueletos de Mesh2Motion, CC0) |
| Portada | `python3 portada.py` (Blender; poses con `client/herramientas/posa.tscn`) |
| Mapa del mundo | `python3 mapa_mundo.py` (Blender) |
| Iconos | `python3 iconos.py` |
| Retratos y tarjetas | `client/herramientas/estudio.tscn` y después `python3 laminas.py` |
| Logotipo | `python3 logo.py` |
| Marcos y botones | `python3 interfaz.py` |
| Música y sonidos | `python3 musica.py`, `python3 sonido.py` |
| Convertir a formato de juego | `godot --headless --path client --script res://herramientas/convierte.gd -- ../tools/arte/salida` |

Preparación, una sola vez: `pip install -r requirements.txt` (Python 3.13), `npm install` (dibujos base de los iconos) y, para el
sonido, `ffmpeg`, `fluidsynth` y el banco FluidR3 GM (`apt install ffmpeg fluidsynth fluid-soundfont-gm`).

Los esqueletos, el cuerpo base y las ilustraciones de partida están en `tools/arte/fuentes`. El resultado intermedio va a
`tools/arte/salida`, que no se guarda en el repositorio: ocupa 1,1 GB y rehacerlo entero lleva horas de cálculo. Se ha
comprobado con un personaje, los iconos y el logotipo que lo regenerado es idéntico, byte a byte.

---

## 6. Compilar

### Servidor

```bash
cd despliegue && docker compose build juego
```

El módulo se compila con la imagen oficial `heroiclabs/nakama-pluginbuilder:3.43.1`. Las versiones de Go, `nakama-common` y
`protobuf` **deben coincidir exactamente** con las de Nakama: no actualices ninguna por separado.

### APK y AAB

Con Godot 4.8 y sus plantillas de exportación instaladas:

```bash
tools/entrega/firma.sh ~/firma                                    # una sola vez: crea la clave de firma
tools/entrega/apk.sh ~/firma juego.apk                            # APK firmado (arm64 y armv7)
BUNDLETOOL=bundletool.jar tools/entrega/aab.sh ~/firma juego.apk juego.aab   # para Google Play
tools/entrega/partes.sh juego.apk                                 # lo deja en entrega/, de donde lo toma el servidor
```

La versión se cambia en tres sitios: `client/export_presets.cfg` (`version/code` y `version/name`),
`client/guiones/nucleo/config.gd` (`VERSION`) y `server/internal/nakama/modulo.go` (`Version`).

El APK es el mismo para todos los servidores. Al arrancar, el servidor **graba su dirección** en el bloque de firmas del
archivo, sin alterar la firma: por eso quien descarga el juego de tu página no tiene que escribir nada.

---

## 7. Base de datos

Migraciones en `internal/juego/esquema.go`; se aplican solas al arrancar y nunca borran datos.

| Tablas | Contenido |
|---|---|
| `fe_account`, `fe_char`, `fe_active` | Cuenta, héroes, partida en la que está cada cuenta |
| `fe_item`, `fe_currency`, `fe_material`, `fe_serial` | Objetos, monedas, materiales, números de serie |
| `fe_ledger`, `fe_item_log`, `fe_idem`, `fe_vuelco` | Libro de movimientos y protección contra repeticiones |
| `fe_guild*` | Gremios: miembros, solicitudes, jefes, guerras, semana, diario |
| `fe_mail`, `fe_recovery`, `fe_intento`, `fe_reporte`, `fe_audit`, `fe_run`, `fe_ajuste`, `fe_meta` | Correo, recuperación, intentos, denuncias, auditoría, partidas, ajustes |

Las tablas de Nakama (usuarios, amigos, mensajes, clasificaciones) están en la misma base y entran en las mismas copias.

---

## 8. Ampliar el servidor

Un servidor de 4 procesadores mantuvo **200 jugadores simultáneos** con margen. Para más, lo primero es una máquina mayor: la
simulación reparte las partidas entre todos los procesadores. El diseño es de **un solo nodo**; repartirlo entre varios
requeriría la edición comercial de Nakama y cambios en `partida`.
