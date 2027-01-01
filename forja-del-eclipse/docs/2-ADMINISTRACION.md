# Manual de administración

Todo lo habitual se hace desde el **panel**, en el navegador del móvil: **`https://TU-SERVIDOR/forja/panel`**. Lo mismo, y
algo más, se puede hacer por terminal con la orden **`forja`**.

---

## 1. El panel

Se entra con la contraseña elegida al instalar. Tras diez intentos fallidos, el panel deja de atender a esa conexión
durante quince minutos. Cada orden queda anotada y se puede consultar en *Vigilancia*.

| Pestaña | Para qué sirve |
|---|---|
| **Estado** | Jugadores conectados, partidas, salas, cuentas, ritmo del servidor. Modo mantenimiento. Versión mínima del juego |
| **Jugadores** | Ver una cuenta, sus movimientos de monedas y objetos y sus partidas; suspender, silenciar, desconectar; crear un código para quien ha perdido el acceso |
| **Regalos** | Enviar monedas, materiales, cofres o un mensaje al buzón de una persona, o a todas escribiendo `*` |
| **Avisos** | Mensaje inmediato en la pantalla de quienes juegan, y noticia que se muestra al entrar |
| **Denuncias** | Lo que los jugadores han denunciado, para revisarlo y darlo por atendido |
| **Vigilancia** | Quién ha ganado más en las últimas 24 horas y qué ha hecho la administración |
| **Servidor** | Instalar la última versión, volver a la anterior, reiniciar, hacer, descargar y restaurar copias; cambiar la dirección; configurar el correo de recuperación |

### Situaciones frecuentes

- **Alguien ha perdido el móvil y no tenía correo ni código.** Comprueba que es quien dice ser (pregúntale su clase, su
  nivel, sus amigos…). En *Jugadores*, escribe su nombre y toca **Código de recuperación nuevo**. Con ese código y su nombre recupera la
  cuenta en el teléfono nuevo: *Ya tengo una cuenta → Código de recuperación*. Los demás teléfonos quedan fuera.
- **Alguien molesta en el chat.** *Jugadores → Silenciar en el chat*, con horas y motivo. Para impedir que entre,
  *Suspender cuenta*. Cero horas levanta la sanción.
- **Quieres compensar una caída.** *Regalos*, con `*` como destinatario.
- **Alguien tiene demasiado oro.** *Vigilancia → Ganancias del día* y después *Jugadores → Movimientos*: cada moneda y
  cada objeto lleva apuntado de dónde salió.

---

## 2. Copias de seguridad

- Se hace una **cada día a las 04:40 UTC**. Cada copia **se restaura en una base de datos aparte para comprobar que
  sirve**; si no sirve, no se da por buena y se reintenta.
- Se conservan **7 diarias, 5 semanales, 6 mensuales y 10 manuales**. Además se hace una antes de cada actualización y de
  cada restauración.
- Están en *Panel → Servidor*, en `https://TU-SERVIDOR/copias/` (usuario `forja`, contraseña del panel) y en la carpeta
  `/opt/forja-del-eclipse/despliegue/copias`.

**Descarga una de vez en cuando y guárdala fuera del servidor** (en tu Drive, por ejemplo): si el proveedor perdiese la
máquina, las copias que solo están en ella se perderían también.

**Guarda también el archivo `.env`** (`/opt/forja-del-eclipse/despliegue/.env`). Contiene las contraseñas internas. Sin él
se puede restaurar el progreso, pero todo el mundo tendrá que volver a iniciar sesión.

### Restaurar

*Panel → Servidor → Restaurar* en la copia que quieras y escribe `SI`. Se sustituye **todo** el progreso por el de esa
copia. Antes se guarda lo actual, y además la base sustituida se conserva entera hasta la siguiente restauración.

Por terminal: `forja copias` para ver la lista y `forja restaurar diaria-20270101.dump`.

### Mudarse a otro servidor

1. En el viejo: *Hacer una copia ahora* y descárgala. Apunta el contenido de `.env`.
2. Instala el juego en el nuevo.
3. Sube la copia a `/opt/forja-del-eclipse/despliegue/copias/` y ejecuta `forja restaurar NOMBRE.dump`.
4. Si usas dominio, apunta el dominio a la IP nueva: nadie tendrá que cambiar nada. **Por eso conviene usar uno desde el
   principio.** Si usabas la IP, tienes dos maneras de avisar a los teléfonos, y en ambas cada uno **conserva su cuenta**:
   - escribe la dirección nueva en `servidor.txt`, el archivo público del proyecto
     ([cómo se hace desde el móvil](5-GOOGLE-PLAY.md#2-poner-tu-dirección-en-la-versión-de-la-tienda)): cuando la antigua deje de
     responder, el juego ofrecerá la nueva;
   - o que descarguen el juego desde la página nueva.

El servidor nuevo debe llevar la copia de la base de datos: es lo que permite a cada teléfono comprobar que es el mismo.

---

## 3. Actualizar

*Panel → Servidor → Instalar la última versión*, o `forja actualizar`. El proceso:

1. descarga la versión publicada en el repositorio (la rama indicada en `FUENTE`, [más abajo](#4-la-orden-forja));
2. hace una copia de seguridad;
3. construye la versión nueva **mientras se sigue jugando**;
4. avisa a los jugadores y espera un minuto;
5. cambia de versión: guarda a todo el mundo, reinicia y los teléfonos vuelven a conectarse solos;
6. si la versión nueva no se puede construir o no arranca, **regresa sola a la anterior**.

Si la actualización trae también una aplicación nueva, la página de descarga la ofrece con tu dirección ya grabada. Para
obligar a actualizar, escribe la versión en *Estado → Versión mínima*: quien tenga una anterior verá un botón para
descargarla. Se instala encima sin perder nada.

*Volver a la versión anterior* deshace la última actualización del servidor (no toca el progreso).

**El sistema operativo.** Ubuntu instala solo los parches de seguridad. Una vez al mes conviene reiniciar la máquina
desde el panel del proveedor: el juego se guarda al apagarse y arranca solo.

---

## 4. La orden `forja`

Por SSH, como administrador:

| Orden | Qué hace |
|---|---|
| `forja estado` | Comprueba los servicios, el acceso desde fuera, las últimas copias, el disco y la memoria |
| `forja registro [servicio]` | Mensajes en directo (`juego`, `bd`, `puerta`, `copias`) |
| `forja clave [nueva]` | Muestra o cambia la contraseña del panel |
| `forja direccion [dominio]` | Muestra o cambia la dirección pública |
| `forja copia` · `forja copias` · `forja restaurar ARCHIVO` | Copias de seguridad |
| `forja actualizar` · `forja volver` | Versiones |
| `forja reiniciar` · `forja parar` · `forja arrancar` | Encender y apagar |

### Ajustes (`/opt/forja-del-eclipse/despliegue/.env`)

| Variable | Qué es |
|---|---|
| `FORJA_NOMBRE` | Nombre del servidor, visible en el juego y en la web |
| `FORJA_CONTACTO` | Correo o enlace de contacto que aparece en la política de privacidad |
| `DOMINIO`, `IP_PUBLICA`, `FORJA_URL` | Dirección. Mejor cambiarla con `forja direccion` |
| `FORJA_ADMIN_CLAVE` | Contraseña del panel. Mejor cambiarla con `forja clave` |
| `FORJA_SMTP_*` | Correo para recuperar contraseñas (lo que se guarde en el panel manda sobre esto) |
| `FORJA_ALTAS_HORA` | Cuentas nuevas por hora y dirección IP (20) |
| `BD_MEMORIA` | Memoria para la base de datos |
| `PUERTO_LOCAL` | `0.0.0.0:7350` para jugar en la red local sin cifrar |
| `FUENTE` | De dónde se descargan las actualizaciones: el archivo `.tar.gz` de la rama del proyecto en GitHub. También se puede actualizar con un archivo propio: `forja actualizar /ruta/juego.tgz` |

Tras cambiar algo a mano: `forja arrancar`.

---

## 5. Seguridad

Lo que ya está hecho:

- Todo el tráfico va cifrado (HTTPS/WSS) con certificados que se renuevan solos.
- Solo están abiertos los puertos 80 y 443. La base de datos y la consola técnica no son accesibles desde fuera.
- Cada instalación genera sus propias contraseñas internas.
- El servidor decide todo: daño, botín, precios, mejoras y recompensas. Un teléfono modificado solo puede pedir; no
  puede inventarse objetos, monedas ni golpes.
- Hay límites de peticiones, de altas por dirección y de intentos de contraseña.

Lo que depende de ti:

- Una contraseña de panel larga y que no uses en otro sitio. Quien la tenga puede regalar objetos y descargar las copias,
  que contienen las cuentas y los datos del correo de recuperación.
- Entrar por SSH con clave pública en lugar de contraseña, si tu proveedor lo permite.
- Guardar fuera del servidor una copia reciente, el `.env` y la **firma de la aplicación** (ver abajo).

### La firma de la aplicación

El APK va firmado con una clave que se te entrega aparte (`forja-firma.jks` y `forja-firma.env`). **No está en el
repositorio, y no debe estarlo.** Guárdala en dos sitios seguros: sin ella no se pueden publicar actualizaciones que se
instalen encima de la aplicación actual.

---

## 6. Datos personales

El servidor guarda lo imprescindible: el nombre de jugador, el correo si se enlaza, el progreso, los mensajes de chat y un
identificador aleatorio de la instalación. La política está en `/forja/privacidad`; cualquiera puede borrar su cuenta en
*Ajustes → Cuenta → Borrar cuenta* o desde `/forja/borrar`. Rellena `FORJA_CONTACTO` para que sepan a quién dirigirse: como
responsable del servidor, te corresponde atender esas peticiones.

Las copias de seguridad conservan los datos de una cuenta borrada hasta que caducan (seis meses como máximo).
