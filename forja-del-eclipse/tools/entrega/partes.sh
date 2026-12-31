#!/bin/bash
# Parte el APK en trozos de menos de 95 MB (GitHub no admite archivos de más de 100 MB) con su suma de comprobación.
# El servidor los une y graba en el resultado su propia dirección.
#   partes.sh <juego.apk> [carpeta, por defecto entrega/]
set -euo pipefail
A=$(readlink -f "${1:?Uso: partes.sh <juego.apk> [carpeta]}"); D=${2:-$(dirname "$0")/../../entrega}
mkdir -p "$D"; rm -f "$D"/forja-del-eclipse.apk*
split -b 94M -d -a 1 "$A" "$D/forja-del-eclipse.apk.parte"
sha256sum "$A" | cut -d' ' -f1 > "$D/forja-del-eclipse.apk.sha256"
cat "$D"/forja-del-eclipse.apk.parte* | sha256sum | grep -q "$(cat "$D/forja-del-eclipse.apk.sha256")"
ls -l "$D"/forja-del-eclipse.apk*
