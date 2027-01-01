# Publicar en Google Play

No hace falta para jugar: el APK se instala directamente desde la página de tu servidor. Este documento es para cuando
quieras publicarlo en la tienda.

---

## 1. Lo que necesitas

| Qué | Detalle |
|---|---|
| Cuenta de desarrollador de Google Play | 25 $ una sola vez, en <https://play.google.com/console/signup>, con verificación de identidad |
| El archivo **`.aab`** | `forja-del-eclipse.aab`, que se te entrega hecho y firmado |
| Tu servidor funcionando, **con dominio** | La tienda no es la página de tu servidor: hay que decirle al juego a dónde conectarse (ver punto 2) |
| La política de privacidad | Ya la publica tu servidor en `https://TU-DOMINIO/forja/privacidad` |
| La página para borrar la cuenta | Ya la publica tu servidor en `https://TU-DOMINIO/forja/borrar` |

---

## 2. Poner tu dirección en la versión de la tienda

El APK que descarga la gente de tu página lleva la dirección grabada por el propio servidor. La versión de Google Play la
entrega Google y no la lleva: al abrirse, consulta el archivo público **`servidor.txt`** del proyecto. Escribe ahí tu dirección
y listo, sin ordenador ni programas:

1. Abre en el navegador del móvil
   <https://github.com/ramondelallavel/roman-passport/blob/claude/fervent-lovelace-9dcnh4/forja-del-eclipse/servidor.txt> e inicia
   sesión en GitHub.
2. Toca el **lápiz**, escribe en la última línea `https://TU-DOMINIO` (sin `#`) y guarda con **Commit changes**.
3. En unos cinco minutos la reciben todos los teléfonos que la necesiten.

Si prefieres que vaya dentro de la aplicación, hay que generarla en un ordenador preparado para compilar
([cómo](3-TECNICA.md)):

```bash
tools/entrega/apk.sh ~/firma tienda.apk servidor=https://TU-DOMINIO
BUNDLETOOL=bundletool.jar tools/entrega/aab.sh ~/firma tienda.apk tienda.aab
```

> Hazlo con **dominio**, no con IP: una dirección IP puede cambiar, y publicar una versión nueva lleva días.

---

## 3. Pasos en la consola

1. **Crear aplicación**: nombre *Forja del Eclipse*, idioma español, tipo *Juego*, gratuita.
2. **Firma de aplicaciones de Play**: acepta la opción recomendada. Google custodia la clave con la que llega a los
   teléfonos; la tuya pasa a ser la «clave de subida». Guarda igualmente tu archivo de firma.
3. **Prueba cerrada**: sube el `.aab` y crea una lista con los correos de tus probadores.
   - Las cuentas **personales creadas después del 13 de noviembre de 2023** deben tener **al menos 12 probadores apuntados
     durante 14 días seguidos** antes de poder pedir la publicación
     ([norma de Google](https://support.google.com/googleplay/android-developer/answer/14151465)).
4. **Contenido de la aplicación**: rellena los formularios con las respuestas del punto 4.
5. **Ficha de la tienda**: textos del punto 5 e imágenes de la carpeta `docs/tienda/`: el icono (`icono-512.png`), el gráfico
   destacado (`grafico-destacado.png`) y ocho capturas de la partida (`captura-1-jefe.jpg` … `captura-8-mapa.jpg`).
6. **Solicitar acceso a producción** y publicar.

El `.aab` ya cumple los requisitos técnicos que comprueba la consola: versión de 64 bits, nivel de API 36 y páginas de memoria de
16 KB (obligatorias en los juegos para Android 15 o posterior).

---

## 4. Respuestas a los formularios

**Acceso a la aplicación** — Se puede entrar como invitado sin registrarse: «Toda la funcionalidad está disponible sin acceso
especial».

**Anuncios** — No contiene anuncios.

**Compras** — No contiene compras.

**Clasificación de contenido** (cuestionario IARC)

| Pregunta | Respuesta |
|---|---|
| Violencia | Sí: combate fantástico contra monstruos y entre personajes, sin sangre realista |
| Sexualidad, drogas, lenguaje soez, apuestas con dinero | No |
| Objetos aleatorios de pago | No (hay cofres, pero nada se compra con dinero) |
| Los usuarios se comunican entre sí | Sí: chat de texto moderado, con bloqueo y denuncia |
| Comparte la ubicación | No |

**Público objetivo** — 13 años en adelante. No marques edades inferiores: obligaría a cumplir la política de Familias, que no
es compatible con un chat abierto.

**Seguridad de los datos**

| Dato | ¿Se recoge? | Para qué | ¿Obligatorio? |
|---|---|---|---|
| Correo electrónico | Sí | Gestión de la cuenta | No: solo si se enlaza |
| Identificadores de usuario (nombre de jugador) | Sí | Funcionamiento de la aplicación | Sí |
| Identificador del dispositivo | Sí: uno aleatorio que crea el juego | Gestión de la cuenta, prevención del fraude | Sí |
| Otros mensajes en la aplicación (chat) | Sí | Funcionamiento de la aplicación | No |
| Otras acciones (progreso) | Sí | Funcionamiento de la aplicación | Sí |

- ¿Se comparten con terceros? **No.**
- ¿Van cifrados en tránsito? **Sí.**
- ¿Se puede pedir el borrado? **Sí**, desde el juego y en `https://TU-DOMINIO/forja/borrar`.

---

## 5. Textos de la ficha

**Nombre** (máx. 30): `Forja del Eclipse: Reinos` · **Descripción breve** (máx. 80):

> RPG de acción medieval: explora 8 reinos y lucha contra jefes con tus amigos.

**Descripción completa**:

> Despiertas sobre un yunque frío, en un bosque que no recuerdas. En el cielo, el sol es solo un anillo. Eres un Forjado, y
> las piezas de la Corona Negra están en manos de quienes no piensan soltarlas.
>
> **Combate de acción.** Esquiva, rompe guardias y encadena habilidades. Cada jefe enseña sus golpes: ganarás por aprender,
> no por pegar más fuerte.
>
> **Seis clases, y cuatro más por descubrir.** Bárbaro, Caballero, Asesino, Mago, Cazador y Paladín, cada una con diez
> habilidades, talentos y armas propias. Las otras cuatro hay que merecerlas.
>
> **Ocho reinos.** Del Bosque de los Condenados al Reino del Eclipse: mazmorras, arenas, secretos, sucesos y más de
> cincuenta jefes, algunos del tamaño de una torre.
>
> **Juega con tus amigos.** Crea una sala, comparte el código y entrad hasta cuatro en la misma mazmorra. Jefes mundiales,
> gremios con misiones, guerras y jefes propios, y Coliseo de jugador contra jugador.
>
> **Una forja de verdad.** Siete rarezas, conjuntos, gemas, encantamientos, fusión y objetos ancestrales numerados, tan raros
> que todo el servidor se entera cuando aparece uno.
>
> Sin anuncios. Sin compras. Necesita conexión a Internet.

---

## 6. Verificación de desarrolladores de Android

Google está exigiendo que quien distribuye aplicaciones **fuera** de la tienda también esté identificado. Según su
[documentación](https://developer.android.com/developer-verification), empezó el 30 de septiembre de 2026 en Brasil,
Indonesia, Singapur y Tailandia para las tiendas participantes, no afecta todavía a los APK descargados directamente y se
extenderá al resto del mundo **durante 2027**, sin mes anunciado.

Qué significa para ti:

| Situación | Qué hacer |
|---|---|
| Hoy, fuera de esos países | Nada |
| Cuando llegue a tu país y seáis un grupo de amigos | Registrarte con una cuenta de **distribución limitada**: gratis, hasta 50 dispositivos autorizados con un enlace o un QR |
| Más de 50 personas | La cuenta de 25 $ con identidad verificada. Si publicas en Google Play, ya está hecho |
| No quieres registrarte | Cada persona puede activar en su teléfono el modo avanzado de Google: se hace una vez y tarda un día |

Para registrar la aplicación hace falta **el archivo de firma que se te entrega**: no lo pierdas.
