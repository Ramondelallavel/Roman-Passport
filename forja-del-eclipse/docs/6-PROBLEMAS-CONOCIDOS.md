# Problemas conocidos y límites

Nada de lo que sigue impide jugar ni hace perder progreso guardado. Está escrito para que no te lleves sorpresas.

## Lo que no se ha podido comprobar

El juego se ha desarrollado y probado en servidores sin tarjeta gráfica y sin teléfonos físicos. Por eso:

| Qué | Qué se ha hecho en su lugar | Qué falta |
|---|---|---|
| **Teléfonos reales** | La aplicación se ha instalado y arrancado en un Android 13 emulado; el mismo programa se ha jugado muchas horas en ordenador | Comprobar fluidez, calor y tacto de los mandos en tus teléfonos |
| **Batería** | Límite de 30/60 imágenes por segundo, modo ahorro y menos trabajo en los menús | Medir el consumo real |
| **Cuatro teléfonos por Internet** | Cuatro aplicaciones completas a la vez, cada una con su propia mala conexión simulada (retrasos de 45 a 160 ms, pausas, cortes y 14 s sin cobertura) | Repetirlo con vuestros teléfonos y vuestras operadoras |
| **Certificado público** | Se ha pedido, obtenido y renovado el certificado, para una IP y para un dominio, contra Pebble, el servidor de ensayo de Let's Encrypt, con la misma configuración que se instala | La primera emisión con Let's Encrypt de verdad ocurrirá en tu servidor |
| **Servidores ARM** (Oracle gratuito, Hetzner CAX) | Todas las piezas existen para ARM | No se ha probado |
| **El sonido** | Se ha comprobado midiendo volumen, frecuencias y saturación | Que lo oiga una persona |

Como no se ha podido medir la fluidez en teléfonos, el juego la mide solo mientras juegas y baja la nitidez del mundo si hace
falta (la interfaz no cambia). Esa vigilancia sí está probada, con teléfonos simulados y en la aplicación real. Si aun así va
lento, prueba *Ajustes → Gráficos → Calidad: Baja* y apunta el modelo y la versión de Android: hará falta para corregirlo.

## Límites de diseño

- **Hace falta conexión.** No hay modo sin Internet: el servidor decide el botín y los resultados.
- **No hay comercio entre jugadores.** Evita estafas, duplicaciones y venta de objetos con dinero.
- **Cuenta de invitado.** Está ligada al teléfono. Si se borra la aplicación o se pierde el teléfono sin haber enlazado un
  correo ni creado un código, solo la administración puede devolver la cuenta (*Panel → Jugadores → Código de recuperación
  nuevo*). El juego lo recuerda a los niveles 5, 15 y 30.
- **Una sola conexión por cuenta.** Si entras desde otro teléfono, el primero se desconecta.
- **Un solo servidor.** 200 jugadores simultáneos comprobados con 4 procesadores.

## Comportamientos que pueden sorprender

- **Un apagón brusco del servidor** (corte de luz, no un reinicio) puede hacer perder hasta los últimos 8 segundos de
  partida. Las compras, mejoras y fusiones no se pierden nunca.
- **Cambiar el fondo de pantalla o el tema del sistema con el juego abierto** hace que Android lo cierre. Al volver a abrirlo
  sigues en la misma partida.
- **Al reiniciar o actualizar el servidor** las mazmorras en curso terminan. Se conserva lo obtenido hasta ese momento, pero
  hay que empezarlas de nuevo.
- **Las zonas descubiertas del mapa** se guardan en el teléfono: en uno nuevo el mapa vuelve a estar cubierto. Las hogueras,
  los secretos y las misiones no se pierden.
- **El primer arranque** tarda algo más, porque el teléfono prepara los efectos gráficos.
- **Aviso de «origen desconocido»** al instalar el APK: es normal fuera de Google Play. Lo que Google exigirá a lo largo de
  2027 está en [5-GOOGLE-PLAY.md](5-GOOGLE-PLAY.md#6-verificación-de-desarrolladores-de-android).

## Equilibrio

El equilibrio de las diez clases, los 54 jefes y las cinco dificultades se ha ajustado con decenas de miles de combates
automáticos. Un jugador automático no siente lo mismo que una persona: es probable que haya que retocar alguna dificultad
cuando juguéis. Donde más se notará es en el **Coliseo**: los pilotos automáticos no usan el terreno ni engañan al rival como
una persona, y las clases a distancia (Mago, Cazador, Nigromante) pueden resultar más fuertes en manos expertas. Los números están
en `tools/contenido/` y se cambian **sin publicar una aplicación nueva**.
