#!/bin/bash
# Crea la firma con la que se publica el juego. Solo hace falta una vez en la vida del juego: sin este archivo y su
# contraseña no se pueden publicar versiones nuevas que se instalen encima de las anteriores. Nunca se sube al repositorio.
#   firma.sh <carpeta>
set -euo pipefail
D=${1:?Uso: firma.sh <carpeta>}
mkdir -p "$D"; umask 077
[ ! -e "$D/forja-firma.jks" ] || { echo "Ya hay una firma en $D: no se toca"; exit 0; }
C=$(openssl rand -base64 24 | tr '+/' 'xz' | tr -d '=')
keytool -genkeypair -keystore "$D/forja-firma.jks" -storetype PKCS12 -alias forja -keyalg RSA -keysize 4096 -sigalg SHA256withRSA \
	-validity 14000 -storepass "$C" -keypass "$C" -dname "CN=Forja del Eclipse" 2>/dev/null
cat > "$D/forja-firma.env" <<FIN
# Firma de «Forja del Eclipse». Guárdala en dos sitios seguros y no la compartas.
FIRMA_ARCHIVO=forja-firma.jks
FIRMA_ALIAS=forja
FIRMA_CLAVE=$C
FIN
echo "Firma creada en $D"
