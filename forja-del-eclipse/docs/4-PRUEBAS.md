# Qué se ha probado y con qué resultado

Aquí está lo que se ha comprobado, cómo, y qué salió. Lo que **no** se ha podido comprobar está dicho en cada apartado y
reunido en [6-PROBLEMAS-CONOCIDOS.md](6-PROBLEMAS-CONOCIDOS.md).

## Cómo se ha probado

No había teléfonos físicos ni tarjeta gráfica. Se ha trabajado con cuatro clases de jugador automático, de más barato a más
parecido a una persona:

| Herramienta | Qué es | Para qué |
|---|---|---|
| **Piloto** (`server/internal/piloto`) | Juega dentro del propio simulador, sin red | Miles de combates: equilibrio, jefes, mazmorras |
| **Cliente de referencia** (`server/internal/cliente`) | Habla con un servidor de verdad por la red | Cuentas, grupo, chat, trampas, cortes, carga |
| **Robot** (`client/pruebas/robot.gd`) | **La aplicación real**, tocando sus botones y mandos de pantalla | Todo lo que ve un jugador |
| **Repetidor** (`client/pruebas/repite.gd`) | Reproduce combates grabados en la aplicación | Revisar a ojo jefes, efectos y escenarios; medir rendimiento |

El servidor de pruebas es el mismo que se entrega: Nakama 3.43.1 con el módulo del juego y PostgreSQL 16.

---

## Las veinte áreas

| Área | Comprobado | Resultado |
|---|---|---|
| **Instalación** | APK firmado instalado en Android 13 emulado. Servidor instalado desde cero, con una sola orden, en un Ubuntu 24.04 limpio | Correcto: menos de dos minutos en el servidor; la aplicación instalada abre y se conecta sola |
| **Inicio de sesión** | Cuenta de invitado, correo y clave, clave equivocada, cuenta suspendida, dos teléfonos con la misma cuenta | Correcto |
| **Creación de personajes** | Las diez clases, nombres prohibidos y repetidos, límite de héroes, borrado con confirmación | Correcto |
| **Guardado** | Comparación continua entre lo que ve el teléfono y la base de datos; apagado brusco de la base; reinicio del servidor en plena partida | Sin pérdidas; un apagón brusco puede costar hasta 8 s de partida |
| **Inventario** | Bolsa llena, alijo, bloquear, vender, desguazar, objetos que llegan con la bolsa llena (van al correo) | Correcto |
| **Equipamiento** | Requisitos de nivel y clase, cambio de equipo en plena partida, las doce ranuras | Correcto |
| **Forja** | Mejora, refundido, engarce, encantamiento, fusión, ritual ancestral, recetas | Correcto; ninguna operación se puede repetir para duplicar |
| **Combates** | Las 100 habilidades con sus modificaciones, estados, esquiva, guardia, recursos de cada clase | Correcto |
| **Jefes** | Los 54, en todas sus fases y dificultades con el piloto; revisados uno a uno a la vista en la aplicación | Correcto |
| **Mazmorras** | Las 24 con el piloto en cinco dificultades y con **la aplicación real** en Normal | @MAZ@ |
| **Recompensas** | Botín, cofres, encargos, logros, temporada, correo; los saldos se cotejan con el libro de movimientos | Cuadran siempre |
| **Gremios** | Fundar, invitar, solicitar, rangos, expulsar, chat, encargos, jefes, guerra; aforo con peticiones simultáneas | Correcto |
| **Invitaciones** | Por código de sala, a un amigo, al gremio, enlace para compartir | Correcto |
| **Multijugador** | Ver [el apartado siguiente](#multijugador) | Correcto |
| **Desconexiones** | Cortes de red a propósito en mitad de jefes y mazmorras | El héroe espera 180 s; se vuelve al mismo sitio |
| **Reconexiones** | Seis cortes seguidos por jugador; 14 s sin cobertura; reinicio del servidor | La aplicación vuelve sola, en 0,5 s si hay red |
| **Clasificaciones** | Nivel, poder, logros, Fosa, arenas, tiempos de mazmorra, Coliseo, gremios | Correcto |
| **Rendimiento** | Coste de procesador por cuadro; carga del servidor | Ver [Rendimiento](#rendimiento) |
| **Batería** | Límite de imágenes por segundo, modo ahorro, menús que no redibujan | **Sin medir**: hace falta un teléfono |
| **Compatibilidad Android** | Android 7 o posterior, 32 y 64 bits; instalación en Android 13 emulado. Las pantallas, en tres formatos: tableta (4:3), normal (16:9) y muy alargada (21:9) | @ANDR@ |
| **Seguridad** | Ver [Seguridad](#seguridad) | Sin fallos abiertos |

---

## Multijugador

Siempre con varias copias de la **aplicación completa** a la vez, cada una con su cuenta, contra el servidor real.

| Prueba | Resultado |
|---|---|
| Cuatro en una sala privada por código, mazmorra completa, red limpia | Las 8 salas y el jefe, juntos; los cuatro ven lo mismo |
| Cuatro, **cada uno con su mala conexión**: 45, 60, 90 y 160 ms de retraso con variación, pausas de 700 ms, dos cortes, 300 kbps y 14 s sin cobertura | 290 s sin caídas de la aplicación; todos volvieron solos a la partida |
| Cuatro contra el Dragón Infernal, el Gólem del Invierno y un jefe de gremio | Combate, mecánicas y reparto correctos |
| Cinco contra un jefe mundial | Correcto |
| Amigos, mensajes, gremio y avisos entre tres aplicaciones | Correcto |
| Coliseo: duelo, parejas (dos contra dos) y todos contra todos con cuatro aplicaciones, hasta la pantalla de resultado | Correcto; puntuación y honor guardados |
| Buscar rival y perder la conexión, o cerrar la aplicación y volver a abrirla | La búsqueda sigue donde estaba |
| Un jugador se va, otro entra a mitad, el líder se desconecta | La sala elige otro líder; nadie pierde su sitio |

**No se ha probado con cuatro teléfonos por Internet**, porque todavía no hay un servidor público ni teléfonos. Las malas
conexiones se han imitado con `tools/pruebas/red_mala.py`, que retrasa, atasca y corta de verdad el tráfico.

Consumo de datos medido: entre 1,3 y 1,6 MB de bajada y unos 0,7 MB de subida por jugador en cinco minutos de mazmorra a
cuatro, es decir, **unos 25 MB por hora**.

---

## Mazmorras, arenas y regiones con la aplicación real

@CAMPANA@

---

## Carga y resistencia del servidor

| Prueba | Resultado |
|---|---|
| **200 jugadores** combatiendo a la vez durante un minuto, servidor de 4 procesadores | Cada uno recibe su imagen del mundo cada 99 ms (el 99 %, antes de 102). Las operaciones responden en 4 ms. 8,8 KB/s de bajada y 2,2 de subida por jugador |
| **Un cuarto de hora de uso normal**: 60 jugadores que juegan mazmorras, regiones, arenas, Fosa y duelos, y entre medias compran, forjan, venden y cobran, con **302 cortes de red** al azar | Los 302 volvieron a su partida. Al final, lo que veía cada jugador era idéntico a lo guardado y los saldos cuadraban con el libro, en las 60 cuentas. 6.789 operaciones: la mitad en 3 ms, el 99 % en menos de 72 |
| Memoria del servidor durante esa prueba | Estable entre 100 y 106 MB, sin crecer; un 30 % de un procesador |
| Base de datos que se cae y vuelve en mitad de una partida | Nada se pierde ni se duplica: lo pendiente se guarda al volver |
| Reinicio del servidor con gente jugando | Las aplicaciones vuelven solas; las cuentas, intactas. Las partidas en curso se cierran |

No se ha mantenido encendido durante días: la prueba más larga seguida es la de quince minutos.

---

## Rendimiento

Coste de **procesador** por cuadro en la aplicación, sin contar el dibujo (un solo núcleo de servidor a unos 3 GHz):

| Escena | Medio | 95 % de los cuadros | 99 % |
|---|---|---|---|
| Arena del Eclipse, hasta 85 criaturas | 1,7 ms | 3,7 ms | 6,2 ms |
| Mazmorra con cuatro héroes | 1,6 ms | 2,3 ms | 2,8 ms |
| Jefe mundial | 1,5 ms | 3,0 ms | 4,8 ms |
| Jefe final | 1,2 ms | 2,1 ms | 4,7 ms |

Un teléfono de gama media es entre 3 y 5 veces más lento: queda dentro de los 16,7 ms que exigen 60 imágenes por segundo.

El tiempo que tarda la **tarjeta gráfica** de un teléfono **no se ha podido medir**: aquí no hay ninguna. Sí se ha medido cuánto
trabajo se le pide, que es lo que cambia entre calidades (a 1280×720):

| | Calidad baja | Calidad alta |
|---|---|---|
| Llamadas de dibujo por imagen | 164–310 | 252–457 |
| Triángulos | 29.000–133.000 | 79.000–362.000 |
| Memoria de texturas | 68–78 MB | 79–117 MB |
| Memoria de mallas | 13–19 MB | 13–19 MB |

Son cifras al alcance de un teléfono de gama media. El juego elige la calidad solo, y se puede cambiar o limitar a 30 imágenes.

Por si un teléfono va más justo de lo que parece, la aplicación **mide su propia fluidez durante la partida y se adapta**: baja la
nitidez del mundo o limita las imágenes por segundo. Probado con 16 teléfonos simulados y 600 partidas con escenas desiguales
(acierta qué es lo que falta en el 97 % o más), y en la aplicación real dibujando sin tarjeta gráfica: de 9 a unas 13 imágenes por
segundo.

**Tirones al empezar.** Cada efecto nuevo obliga al teléfono a preparar un programa gráfico, y si ocurre en pleno combate se nota.
Ahora se preparan todos detrás de la pantalla de carga: en un jefe quedaban 19 por preparar al abrirse el telón, y ahora queda
uno.

---

## Seguridad

| Intento | Qué ocurre |
|---|---|
| Mensajes de partida inventados, recortados o gigantes | Se descartan; la partida sigue |
| Moverse más deprisa, atravesar muros, usar habilidades sin recurso o sin esperar | El servidor no lo acepta |
| Comprar o forjar sin saldo, con cantidades negativas o enormes | Rechazado |
| Repetir una petición para cobrar dos veces; dos peticiones a la vez | Se ejecuta una sola vez |
| Operar con objetos, héroes o gremios ajenos | Rechazado |
| Adivinar códigos de recuperación o la clave del panel | Bloqueo por intentos |
| Seguir usando una sesión robada después de recuperar la cuenta | Las sesiones antiguas quedan anuladas |
| Chat: mensajes en ráfaga, insultos, suplantar avisos | Límite, filtro y denuncias |

Las operaciones sobre dinero y objetos dejan rastro en un libro que se suma y se compara con los saldos en todas las pruebas.

---

## Equilibrio

Medido con el piloto, que juega bien pero no es una persona:

- **Ritmo**: unas 41 horas de juego del piloto hasta el nivel 100; estimamos entre 50 y 65 para una persona. El nivel 20 se alcanza
  antes de la primera hora y el 50 hacia la octava.
- **Mazmorras**, las 24 a solas y a cuatro, con equipo del nivel de cada una:

  | | Normal | Difícil | Pesadilla | Infernal | Apocalipsis |
  |---|---|---|---|---|---|
  | A solas | 24 de 24 | 22 | 13 | 6 | 1 |
  | A cuatro | 24 de 24 | 24 | 24 | 23 | 18 |
  | Duración media a cuatro | 3:18 | 4:13 | 5:13 | 7:38 | 8:54 |

  Así debe ser: Normal está al alcance de cualquiera y las dos últimas piden grupo, buen equipo y saber qué hace cada jefe.
- **Coliseo**: entre pilotos, cada clase gana entre el 35 % y el 65 % de sus duelos contra las otras nueve. Cada clase lleva una
  corrección propia que solo actúa entre jugadores (`tools/contenido/economia.py`, apartado `pvp`): es lo primero que convendrá
  retocar cuando haya duelos entre personas, y no exige publicar una aplicación nueva.
- **Jefes**: 138 combates por dificultad, con equipo del nivel de cada jefe, a solas y en grupo. El piloto gana 136 en Normal, 121
  en Difícil, 92 en Pesadilla, 70 en Infernal y 43 en Apocalipsis. Los dos de Normal son jefes mundiales que no cayeron en los siete
  minutos que dura la prueba; en el juego hay media hora.
- **Nadie se queda atascado por su clase**: las diez, en solitario, contra los ocho jefes que abren cada región. Con reflejos normales
  ganan 393 de 400 combates; con reflejos lentos (seis décimas de segundo), 355. Contra los 24 jefes de mazmorra, 960 de 960 y 948 de
  960.

---

## Errores graves encontrados y corregidos

Para que se vea que las pruebas han servido. Todos tienen ahora una prueba que los vigila.

| Error | Efecto |
|---|---|
| El botón de usar desaparecía tras una interrupción | No se podían abrir cofres ni reanimar en el resto de la partida |
| Crear un héroe fallaba en la aplicación | Nadie nuevo podía empezar |
| Habilidades con varias cargas | El botón parecía listo y no hacía nada |
| Toques perdidos cuando la pantalla se repintaba bajo el dedo | Pulsar «Estoy listo» no siempre funcionaba |
| Sesión antigua válida después de recuperar la cuenta | Quien la robó podía seguir dentro |
| Hoguera en una región | La aplicación daba un error al descansar |
| La velocidad de cada clase y los porcentajes del equipo se sumaban mal | Un héroe con +6 % de velocidad corría al doble |
| Salir de una arena o de la Fosa a medias | Se perdía la marca conseguida |
| Cargas pendientes de pantallas ya cerradas | Podían cerrar la aplicación |
| Una cuenta en dos teléfonos | Se expulsaban una a otra sin fin |
| Cambiar la dirección del servidor | Cada teléfono habría creado una cuenta nueva, como si se hubiera perdido todo |

---

## Cómo repetirlas

```bash
# Reglas, simulación, contenido y equilibrio (sin red). Algunas necesitan una base vacía en FORJA_DB
cd server && go test ./internal/...

# Contra un servidor encendido
FORJA_SRV=http://127.0.0.1:7350 FORJA_SRV_CLAVE=forja-del-eclipse FORJA_SRV_DB=postgres://… go test ./internal/cliente
CARGA=200 SEGUNDOS=60 …  go test ./internal/cliente -run TestCarga -v           # cuántos jugadores aguanta
RESISTE=60 SEGUNDOS=1800 … go test ./internal/cliente -run TestResistencia -v   # mucho rato, con cortes al azar

# La aplicación real, tocando sus botones
tools/pruebas/cuenta.sh ana Ana 100 mago                         # crea la cuenta desde la aplicación y prepara un héroe
tools/pruebas/robot.sh ana "e,5;f,inicio;a,inventario;e,1;f,bolsa;fin"
tools/pruebas/campana.sh mazmorras ana luis                      # juega solo las 24 mazmorras
tools/pruebas/red_mala.py --help                                 # imita una mala conexión

# Guiones y datos del cliente
godot --headless --path client res://pruebas/compila.tscn
godot --headless --path client res://pruebas/tipos.tscn
XDG_DATA_HOME=$(mktemp -d) godot --headless --path client res://pruebas/direcciones.tscn   # direcciones e identidades
```
