#!/bin/bash
# Construye el AAB que pide Google Play a partir del APK ya exportado: el código en el módulo principal y todo el arte
# en un paquete de recursos que se instala a la vez que el juego (así se respeta el límite de tamaño de Google Play).
#   aab.sh <carpeta de la firma> <juego.apk> <salida.aab>
# Necesita Java y bundletool (variable BUNDLETOOL con la ruta del .jar); aapt2 viene dentro de bundletool.
set -euo pipefail
F=$(readlink -f "${1:?Uso: aab.sh <carpeta de la firma> <juego.apk> <salida.aab>}"); APK=$(readlink -f "${2:?falta el APK}"); SAL=$(readlink -f -m "${3:?falta la salida}")
BT=$(readlink -f "${BUNDLETOOL:?indica en BUNDLETOOL dónde está bundletool.jar (https://github.com/google/bundletool/releases)}")
. "$F/forja-firma.env"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; cd "$T"
case $(uname -s) in Darwin) SO=macos;; *) SO=linux;; esac
unzip -qj "$BT" "$SO/aapt2" -d . && chmod +x aapt2 && PATH=$T:$PATH
# Godot retira del APK un icono al que la tabla de recursos aún apunta: se repone con el icono adaptable
python3 - "$APK" entero.apk <<'P'
import shutil, sys, zipfile
shutil.copy(sys.argv[1], sys.argv[2])
with zipfile.ZipFile(sys.argv[2], 'a') as z:
    n, t = set(z.namelist()), 'res/mipmap-anydpi-v26/%s.xml'
    if t % 'themed_icon' not in n and t % 'icon' in n:
        z.writestr(t % 'themed_icon', z.read(t % 'icon'))
P
aapt2 convert --output-format proto -o base.apk entero.apk >/dev/null
ID=$(aapt2 dump packagename "$APK")
mkdir -p pak/manifest
cat > AndroidManifest.xml <<FIN
<manifest xmlns:android="http://schemas.android.com/apk/res/android" xmlns:dist="http://schemas.android.com/apk/distribution" package="$ID" split="recursos">
	<dist:module dist:type="asset-pack">
		<dist:delivery><dist:install-time/></dist:delivery>
		<dist:fusing dist:include="true"/>
	</dist:module>
</manifest>
FIN
aapt2 link --proto-format --manifest AndroidManifest.xml -o pak.apk
python3 - base.apk pak.apk <<'P'
# reparte el contenido como lo quiere bundletool: manifest/ dex/ res/ lib/ root/ en el módulo principal y assets/ en el paquete
import sys, zipfile
base, pak = map(zipfile.ZipFile, sys.argv[1:3])
def sale(z, n, d): z.writestr(zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0)), d, zipfile.ZIP_DEFLATED, 1)
with zipfile.ZipFile('base.zip', 'w') as b, zipfile.ZipFile('recursos.zip', 'w') as r:
    sale(r, 'manifest/AndroidManifest.xml', pak.read('AndroidManifest.xml'))
    for i in base.infolist():
        n = i.filename
        if n.endswith('/') or (n.startswith('META-INF/') and n.rsplit('.', 1)[-1] in ('MF', 'SF', 'RSA')):
            continue
        d = base.read(i)
        if n.startswith('assets/'): sale(r, n, d)
        elif n == 'AndroidManifest.xml': sale(b, 'manifest/' + n, d)
        elif n == 'resources.pb' or n.startswith(('res/', 'lib/')): sale(b, n, d)
        elif n.endswith('.dex') and '/' not in n: sale(b, 'dex/' + n, d)
        else: sale(b, 'root/' + n, d)
P
cat > conf.json <<'FIN'
{"optimizations": {"uncompressNativeLibraries": {"enabled": true, "alignment": "PAGE_ALIGNMENT_16K"}}, "compression": {"uncompressedGlob": ["assets/**"]}}
FIN
java -jar "$BT" build-bundle --modules=base.zip,recursos.zip --config=conf.json --output=juego.aab
jarsigner -keystore "$F/$FIRMA_ARCHIVO" -storepass "$FIRMA_CLAVE" -sigalg SHA256withRSA -digestalg SHA-256 juego.aab "$FIRMA_ALIAS" >/dev/null
java -jar "$BT" validate --bundle=juego.aab >/dev/null
mkdir -p "$(dirname "$SAL")"; mv juego.aab "$SAL"
echo "$SAL · $(du -h "$SAL" | cut -f1)"
