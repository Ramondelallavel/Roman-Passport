#!/bin/bash
# Prepara la base de datos y arranca Nakama. Las contraseñas se escriben en un archivo que solo existe dentro del
# contenedor, para que no aparezcan en la lista de procesos.
set -euo pipefail
for v in CLAVE_BD CLAVE_SESION CLAVE_RENOVACION CLAVE_HTTP CLAVE_CONSOLA CLAVE_FIRMA; do
	[ -n "${!v:-}" ] || { echo "Falta $v en el archivo .env" >&2; exit 1; }
done
# texto → cadena entre comillas válida en YAML
c() { local s=${1//\\/\\\\}; s=${s//\"/\\\"}; s=${s//$'\n'/ }; s=${s//$'\t'/ }; printf '"%s"' "$s"; }
BD="forja:${CLAVE_BD}@${BD_HOST:-bd}:${BD_PUERTO:-5432}/${BD_NOMBRE:-forja}?sslmode=disable"
umask 077
{
	echo "database:"; echo "  address: [$(c "$BD")]"
	echo "session:"; echo "  encryption_key: $(c "$CLAVE_SESION")"; echo "  refresh_encryption_key: $(c "$CLAVE_RENOVACION")"
	echo "console:"; echo "  username: forja"; echo "  password: $(c "$CLAVE_CONSOLA")"; echo "  signing_key: $(c "$CLAVE_FIRMA")"
	echo "runtime:"; echo "  http_key: $(c "$CLAVE_HTTP")"; echo "  env:"
	while IFS= read -r v; do echo "    - $(c "$v=${!v}")"; done < <(compgen -v FORJA_)
} > /nakama/secreto.yml
# el juego que se descargan los jugadores lleva grabada la dirección de este servidor
if compgen -G "/descargas/partes/forja-del-eclipse.apk*" >/dev/null; then
	/nakama/marca -url "${FORJA_URL:-}" -sal /descargas/forja-del-eclipse.apk /descargas/partes/forja-del-eclipse.apk* || echo "No se ha podido preparar la descarga del juego" >&2
fi
echo "Preparando la base de datos…"
n=0
until /nakama/nakama migrate up --config /nakama/forja.yml --config /nakama/secreto.yml; do
	n=$((n + 1)); [ $n -lt 30 ] || { echo "No se puede preparar la base de datos" >&2; exit 1; }
	sleep 2
done
exec /nakama/nakama --config /nakama/forja.yml --config /nakama/secreto.yml
