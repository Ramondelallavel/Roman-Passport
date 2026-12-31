#!/bin/bash
# Construye el APK firmado del juego.
#   apk.sh <carpeta de la firma> <salida.apk> [servidor=https://…] [arqs=arm64-v8a,armeabi-v7a]
# Necesita Godot 4.8 con sus plantillas de exportación y las herramientas de Android configuradas en el editor.
set -euo pipefail
F=$(readlink -f "${1:?Uso: apk.sh <carpeta de la firma> <salida.apk> [servidor=…] [arqs=…]}"); SAL=$(readlink -f -m "${2:?falta la salida}"); shift 2
SRV=; ARQS=arm64-v8a,armeabi-v7a
for x in "$@"; do case $x in servidor=*) SRV=${x#*=};; arqs=*) ARQS=${x#*=};; *) echo "No entiendo $x" >&2; exit 1;; esac; done
R=$(cd "$(dirname "$0")/../.." && pwd); G=${GODOT:-godot}
. "$F/forja-firma.env"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
# se exporta desde una copia: el proyecto queda como estaba y no viajan las pruebas ni las herramientas
cp -a "$R/client" "$T/client"; rm -rf "$T/client/pruebas" "$T/client/herramientas" "$T/client/fuentes" "$T/client/audio"
[ -z "$SRV" ] || printf '%s\n' "$SRV" > "$T/client/servidor.txt"
python3 - "$T/client/export_presets.cfg" "$ARQS" <<'P'
import re,sys
p,a=sys.argv[1],sys.argv[2].split(',')
s=open(p).read()
s=re.sub(r'architectures/([\w-]+)=\w+',lambda m:'architectures/%s=%s'%(m[1],str(m[1] in a).lower()),s)
s=s.replace('include_filter="','include_filter="servidor.txt, ')
open(p,'w').write(s)
P
export GODOT_ANDROID_KEYSTORE_RELEASE_PATH="$F/$FIRMA_ARCHIVO" GODOT_ANDROID_KEYSTORE_RELEASE_USER="$FIRMA_ALIAS" GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD="$FIRMA_CLAVE"
"$G" --headless --path "$T/client" --import > "$T/importa.log" 2>&1 || { cat "$T/importa.log"; exit 1; }
"$G" --headless --path "$T/client" --export-release Android "$T/juego.apk" > "$T/exporta.log" 2>&1 || { tail -40 "$T/exporta.log"; exit 1; }
[ -s "$T/juego.apk" ] || { tail -40 "$T/exporta.log"; echo "No se ha creado el APK" >&2; exit 1; }
if grep -E "^(ERROR|SCRIPT ERROR)" "$T/exporta.log"; then echo "La exportación avisa de errores (arriba)" >&2; fi
mkdir -p "$(dirname "$SAL")"; mv "$T/juego.apk" "$SAL"
echo "$SAL · $(du -h "$SAL" | cut -f1) · $ARQS${SRV:+ · servidor $SRV}"
