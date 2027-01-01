# Licencias

## El juego

El mundo, la historia, los personajes, las reglas, la interfaz, los modelos 3D, las texturas, las ilustraciones, la música y
los efectos se han creado para este proyecto con ayuda de inteligencia artificial, mediante el código que está en `tools/`.
No contienen material de otros videojuegos.

La portada y el mapa del mundo son imágenes generadas con los propios modelos del juego en Blender. **En el juego no se
incluye ninguna imagen ni sonido de ElevenLabs** ni de otros servicios de generación: durante el desarrollo se hicieron
pruebas con ese servicio, pero su plan gratuito no concede licencia comercial clara y todo se sustituyó por material propio.

## Componentes de terceros que van dentro de la aplicación

| Componente | Para qué | Licencia | Obligación |
|---|---|---|---|
| [Godot Engine 4.8](https://godotengine.org/license) y sus bibliotecas | Motor | MIT y otras permisivas | Incluir el aviso: está en *Menú → Créditos → Licencias completas* |
| [Game-icons.net](https://game-icons.net) (Lorc, Delapouite y colaboradores) | Dibujo base de los iconos | **CC BY 3.0** | **Nombrar a los autores**: hecho en los créditos. No lo quites |
| [Alegreya Sans](https://github.com/huertatipografica/Alegreya-Sans), [Cinzel](https://github.com/NDISCOVER/Cinzel), Cinzel Decorative | Letra | SIL OFL 1.1 | Conservar la licencia: en `client/arte/letra/` |
| Banco de sonidos FluidR3 GM (Frank Wen) | Instrumentos con los que se ha tocado la música | MIT | Nombrarlo: hecho en los créditos |
| [MakeHuman](http://www.makehumancommunity.org/) | Proporciones del cuerpo humano | CC0 | Ninguna |
| [Mesh2Motion](https://github.com/Mesh2Motion/mesh2motion-app) | Esqueletos y animaciones de base | CC0 | Ninguna |
| Certificados raíz de la [lista de Mozilla](https://wiki.mozilla.org/CA) | Comprobar la identidad del servidor | MPL 2.0 | Mantener el archivo `raices.crt` disponible: está en el repositorio |

## Componentes del servidor

| Componente | Licencia |
|---|---|
| [Nakama 3.43.1](https://github.com/heroiclabs/nakama) y `nakama-common` | Apache 2.0 |
| [PostgreSQL 16](https://www.postgresql.org/about/licence/) | PostgreSQL License |
| [Caddy 2.11](https://github.com/caddyserver/caddy) | Apache 2.0 |
| [Protobuf para Go](https://github.com/protocolbuffers/protobuf-go) | BSD de 3 cláusulas |
| Solo en las pruebas: `gorilla/websocket` (BSD), `pgx` (MIT) | — |

Se usan sin modificar, en sus imágenes oficiales.

## Herramientas (no forman parte del juego)

Blender (GPL; no afecta a las imágenes creadas con él), Python y sus bibliotecas, FFmpeg, FluidSynth, Gradle, bundletool.

## Marcas

Android y Google Play son marcas de Google LLC. «Forja del Eclipse: Reinos de Guerra» es el nombre elegido para este
proyecto: antes de una explotación comercial conviene comprobar en el registro de marcas de tu país que está libre.
