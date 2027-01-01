# Manual de instalación

El juego tiene dos partes: la **aplicación** (el APK que se instala en el teléfono) y el **servidor** (un ordenador
encendido siempre, al que se conectan todos los teléfonos). El servidor guarda las cuentas, los héroes y los objetos, y
decide el resultado de cada golpe: sin él no se puede jugar.

Todo lo que sigue se puede hacer **desde el móvil, sin programar y sin escribir órdenes**.

---

## 1. Lo que necesitas

| | Qué | Coste aproximado | ¿Obligatorio? |
|---|---|---|---|
| 1 | Un **servidor en Internet** (VPS) con **Ubuntu 24.04**, 2 procesadores, 4 GB de memoria, 40 GB de disco y dirección IPv4 pública | unos 5–8 € al mes | Sí |
| 2 | Teléfonos con **Android 7 o posterior** y unos 700 MB libres | — | Sí |
| 3 | Un **nombre de dominio** (por ejemplo `mireino.duckdns.org`, gratis en DuckDNS) | 0 € | No: funciona solo con la IP |
| 4 | Una **cuenta de correo para enviar** (SMTP), para la opción «He olvidado la clave» | 0 € | No: también hay códigos de recuperación |
| 5 | Una **cuenta de desarrollador de Google Play**, solo si quieres publicarlo en la tienda | 25 $ una vez | No |

No hace falta ninguna otra cosa: ni bases de datos contratadas, ni claves de otros servicios, ni licencias.

**Sobre el servidor.** Sirve cualquier proveedor que ofrezca máquinas con Ubuntu 24.04 y permita pegar un texto de
configuración al crearlas («Cloud config», «User data» o «Datos de usuario»): por ejemplo Hetzner Cloud, DigitalOcean,
Vultr, Akamai/Linode o Scaleway. Comprueba el precio antes de contratar: cambia a menudo. Con 2 procesadores y 4 GB hay de sobra
para un grupo grande de amigos; en las pruebas, un servidor de 4 procesadores mantuvo 200 jugadores a la vez.

> También existen servidores gratuitos con procesador ARM (Oracle Cloud «Always Free»). Todas las piezas del servidor
> están disponibles para ARM, pero **no se ha probado** en uno. Oracle, además, obliga a abrir los puertos 80 y 443 en
> su propia «Security List».

---

## 2. Instalar el servidor (sin terminal)

1. Crea una cuenta en el proveedor y elige **crear un servidor nuevo**.
2. Sistema: **Ubuntu 24.04**. Tamaño: **2 procesadores y 4 GB** o más. Con **IPv4 pública**.
3. Busca el apartado **«Cloud config» / «User data» / «Datos de usuario»** y pega este texto. Cambia la contraseña del
   panel (mínimo 12 caracteres; sin comillas `'`) y, si quieres, el nombre. Si dejas la del ejemplo, el instalador la
   sustituye por una al azar, que solo se puede ver por terminal:

   ```yaml
   #cloud-config
   write_files:
     - path: /root/forja.conf
       permissions: '0600'
       content: |
         NOMBRE='Reino de Ardehm'
         CLAVE_PANEL='cambia-esta-contraseña'
         CONTACTO=''
         DOMINIO=''
   runcmd:
     - [bash, -c, "curl -fsSL --retry 10 https://raw.githubusercontent.com/ramondelallavel/roman-passport/claude/fervent-lovelace-9dcnh4/forja-del-eclipse/despliegue/instalar.sh -o /root/instalar-forja.sh && bash /root/instalar-forja.sh > /var/log/forja-instalacion.log 2>&1"]
   ```

4. Si el proveedor tiene **cortafuegos propio**, deja abiertos los puertos **80 y 443** (TCP) y, si lo permite, el 443
   UDP. El 22 solo hace falta si quieres entrar por terminal.
5. Crea el servidor y apunta su **dirección IP** (cuatro números, como `203.0.113.25`).
6. Espera entre cinco y diez minutos: se instala Docker, se construye el servidor, se crean las contraseñas internas y se
   obtiene el certificado que cifra la conexión.
7. Abre en el navegador del móvil **`https://TU-IP/forja`**. Si ves la portada del juego, ya está.

El **panel de administración** está en `https://TU-IP/forja/panel`; entra con la contraseña del paso 3.

> **No borres la rama del proyecto en GitHub.** El instalador y las actualizaciones descargan el juego del repositorio
> público `ramondelallavel/roman-passport`, rama `claude/fervent-lovelace-9dcnh4`. Si la borras, la renombras o haces privado el
> repositorio, un servidor ya instalado sigue funcionando, pero no se podrán instalar otros ni actualizar este hasta indicar la
> dirección nueva (en el texto de arriba y en `FUENTE`, dentro de `.env`).

### La misma instalación con una orden

Si prefieres la terminal (SSH), entra como administrador en un Ubuntu 24.04 recién instalado y ejecuta:

```bash
curl -fsSL https://raw.githubusercontent.com/ramondelallavel/roman-passport/claude/fervent-lovelace-9dcnh4/forja-del-eclipse/despliegue/instalar.sh | sudo bash
```

Al terminar muestra la dirección, el enlace de descarga y la contraseña del panel, y los guarda en
`/opt/forja-del-eclipse/DATOS-DEL-SERVIDOR.txt`. Repetir la instalación no borra nada.

---

## 3. Instalar el juego en los teléfonos

1. En el teléfono, abre **`https://TU-IP/forja`** y toca **«Descargar para Android»** (unos 250 MB: mejor con wifi).
2. Abre el archivo descargado. Android preguntará si permites a tu navegador **instalar aplicaciones desconocidas**:
   acéptalo y continúa. Si aparece un aviso de Play Protect, elige **«Más detalles» → «Instalar de todas formas»**.
3. Abre **Forja del Eclipse**. El APK descargado de tu servidor **ya lleva grabada su dirección**: no hay que escribir
   nada.

Envía el mismo enlace a tus amigos: WhatsApp y Telegram mostrarán la portada.

> **Si instalas el APK por otra vía** (por ejemplo, el que se entrega junto al proyecto), en la pantalla de inicio toca
> el botón del servidor, abajo a la derecha, y escribe `https://TU-IP`.

---

## 4. Jugar con amigos

1. Cada persona abre el juego, toca **«Empezar a jugar»**, elige un nombre y crea su héroe.
2. Una persona entra en **Multijugador → Crear partida**. Aparece un **código de cinco letras y números**.
3. Las demás entran en **Multijugador → Unirse por código** y lo escriben. El botón de compartir manda el código por
   WhatsApp con un enlace.
4. Quien dirige la sala elige mazmorra, jefe, arena o región, y la dificultad. Cuando todos tocan **«Estoy listo»**,
   se pulsa **«Iniciar partida»**.

Cada uno puede estar en su casa, con wifi o con datos. Si a alguien se le corta la conexión, el juego vuelve solo a la
misma partida; su sitio se guarda tres minutos (minuto y medio en las regiones abiertas).

**Importante:** en **Ajustes → Cuenta**, cada persona debería enlazar un correo o crear un **código de recuperación**.
Sin eso, si pierde el teléfono pierde la cuenta.

---

## 5. Mejoras opcionales

### Un nombre en vez de números

1. En [duckdns.org](https://www.duckdns.org) entra con tu cuenta de Google o GitHub, crea un nombre (por ejemplo
   `mireino`) y escribe la IP de tu servidor.
2. En el panel, *Servidor → Dirección del servidor*, escribe `mireino.duckdns.org` y toca **Cambiar la dirección**. (Por
   terminal: `forja direccion mireino.duckdns.org`.) Antes comprueba que el nombre ya apunta a tu servidor.

El certificado del dominio se obtiene solo. Al hacerlo, el APK de la página de descarga se vuelve a preparar con la
dirección nueva; **los teléfonos que ya tenían el juego siguen funcionando** mientras no cambie la IP, y cuando se actualicen
pasarán a la dirección nueva **con su misma cuenta**.

Si sabes el nombre desde el principio, ponlo en `DOMINIO='…'` al instalar y te ahorras este paso.

### Correo para recuperar contraseñas

En el panel, *Servidor → Correo para recuperar contraseñas*, rellena los datos de tu proveedor de correo, toca **Guardar**
y después **Enviar la prueba** para comprobar que llega. Con Gmail:

| Campo | Valor |
|---|---|
| Servidor SMTP | `smtp.gmail.com` |
| Puerto | `587` |
| Usuario | tu dirección de Gmail |
| Contraseña | una **contraseña de aplicación** (cuenta de Google → Seguridad; exige la verificación en dos pasos) |

Conviene usar una dirección creada para el juego y no la tuya personal. Sin correo, el juego lo dice y ofrece el código de
recuperación en su lugar.

---

## 6. Jugar sin contratar nada (misma wifi)

Con un ordenador con Linux encendido en casa se puede montar un servidor **solo para la red local**:

```bash
curl -fsSL https://raw.githubusercontent.com/ramondelallavel/roman-passport/claude/fervent-lovelace-9dcnh4/forja-del-eclipse/despliegue/instalar.sh | sudo bash
echo "PUERTO_LOCAL='0.0.0.0:7350'" | sudo tee -a /opt/forja-del-eclipse/despliegue/.env
sudo forja arrancar
```

En los teléfonos, conectados a la misma wifi, toca el botón del servidor en la pantalla de inicio y escribe la dirección
local del ordenador, por ejemplo `192.168.1.40`. Desde fuera de casa no se podrá entrar, salvo que abras los puertos 80
y 443 del router hacia ese ordenador y tu operadora te dé una IP pública.

---

## 7. Si algo no va

| Qué pasa | Qué hacer |
|---|---|
| `https://TU-IP/forja` no abre pasados 15 minutos | Casi siempre es el cortafuegos del proveedor: abre los puertos **80 y 443**. Si puedes entrar por terminal, mira `/var/log/forja-instalacion.log` y ejecuta `forja estado` |
| El navegador dice que el certificado no es válido | Espera dos minutos y recarga: aún se está obteniendo. Si sigue igual, comprueba el puerto **80** |
| El juego dice «No se puede entrar» o «No se puede conectar con el servidor» | Comprueba la dirección en el botón del servidor; abre `https://TU-IP/forja/estado` en el navegador |
| «Aplicación no instalada» | Falta espacio, o hay otra versión firmada con otra clave: desinstálala primero (tu cuenta está en el servidor; antes, enlaza un correo) |
| «Hay una versión nueva» | Toca **Descargar** y ábrela; se instala encima sin perder nada |
| Me he quedado sin contraseña del panel | En la terminal: `forja clave` la muestra y `forja clave NUEVA` la cambia |
| Cambié de teléfono y no tengo correo ni código | No se puede recuperar solo. Quien administra puede generar un código desde el panel, en **Jugadores** |

Más detalles en el [manual de administración](2-ADMINISTRACION.md) y en [problemas conocidos](6-PROBLEMAS-CONOCIDOS.md).
