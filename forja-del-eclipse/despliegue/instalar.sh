#!/bin/bash
# Instala el servidor de Forja del Eclipse en una máquina nueva con Ubuntu o Debian. Se puede repetir sin peligro:
# conserva las contraseñas, el progreso y las copias que ya existan.
#   curl -fsSL <dirección de este archivo> | sudo bash
# Opciones (variables o archivo /root/forja.conf): NOMBRE, CLAVE_PANEL, DOMINIO, CONTACTO, SMTP_*, IP_PUBLICA, FUENTE
set -euo pipefail
umask 022
di() { printf '\033[1;33m▸ %s\033[0m\n' "$*"; }
mal() { printf '\033[1;31m✘ %s\033[0m\n' "$*" >&2; exit 1; }
[ "$(id -u)" = 0 ] || mal "Ejecútalo como administrador (sudo)"
[ -f /root/forja.conf ] && . /root/forja.conf
D=${CARPETA:-/opt/forja-del-eclipse}
FUENTE=${FUENTE:-https://codeload.github.com/ramondelallavel/roman-passport/tar.gz/refs/heads/claude/fervent-lovelace-9dcnh4}
export DEBIAN_FRONTEND=noninteractive

di "Preparando el sistema"
command -v apt-get >/dev/null || mal "Hace falta Ubuntu o Debian"
apt-get update -qq; apt-get install -y -qq curl ca-certificates tar openssl >/dev/null
if ! docker compose version >/dev/null 2>&1; then
	di "Instalando Docker"
	apt-get install -y -qq docker.io docker-compose-v2 docker-buildx >/dev/null 2>&1 || { curl -fsSL https://get.docker.com -o /tmp/docker.sh; sh /tmp/docker.sh >/dev/null; }
	systemctl enable --now docker >/dev/null 2>&1 || true
fi
docker compose version >/dev/null 2>&1 || mal "No se ha podido instalar Docker"
# con menos de 3 GB en total, construir el servidor necesita memoria de intercambio
if [ "$(free -m | awk '/Mem|Swap|Inter/ {s+=$2} END {print s}')" -lt 3000 ] && [ ! -e /intercambio ]; then
	di "Creando 3 GB de memoria de intercambio"
	fallocate -l 3G /intercambio && chmod 600 /intercambio && mkswap /intercambio >/dev/null && swapon /intercambio && echo '/intercambio none swap sw 0 0' >> /etc/fstab || true
fi

if [ ! -f "$D/despliegue/compose.yml" ]; then
	di "Descargando el juego"
	T=$(mktemp -d); curl -fsSL --retry 5 "$FUENTE" | tar xz -C "$T"
	N=$(find "$T" -maxdepth 3 -type d -name forja-del-eclipse | head -1); [ -n "$N" ] || mal "La descarga no contiene el juego"
	mkdir -p "$D"; cp -a "$N/server" "$N/despliegue" "$D/"; mkdir -p "$D"/despliegue/{descargas/partes,copias,ordenes,hecho}
	cp "$N"/entrega/forja-del-eclipse.apk* "$D/despliegue/descargas/partes/" 2>/dev/null || true
	rm -rf "$T"
fi
cd "$D/despliegue"; chmod +x forja *.sh; ln -sf "$D/despliegue/forja" /usr/local/bin/forja

IP=${IP_PUBLICA:-$(curl -4fsS -m 10 https://api.ipify.org || curl -4fsS -m 10 https://ifconfig.me || true)}
if [ ! -f .env ]; then
	di "Generando contraseñas"
	q() { printf "%s='%s'\n" "$1" "${2//\'/}"; }
	a() { openssl rand -hex "${1:-24}"; }
	CLAVE_PANEL=${CLAVE_PANEL:-}; case $CLAVE_PANEL in ''|*cambia*) CLAVE_PANEL=$(openssl rand -base64 15 | tr '+/' 'xz');; esac
	(umask 077; {
		q FORJA_NOMBRE "${NOMBRE:-Ardehm}"; q FORJA_CONTACTO "${CONTACTO:-}"; q FORJA_URL "https://${DOMINIO:-$IP}"; q FORJA_APK /descargas/forja-del-eclipse.apk
		q DOMINIO "${DOMINIO:-}"; q IP_PUBLICA "$IP"; q CERTIFICADO "${CERTIFICADO:-publico}"; q FORJA_ADMIN_CLAVE "$CLAVE_PANEL"
		q FORJA_SMTP_HOST "${SMTP_HOST:-}"; q FORJA_SMTP_PUERTO "${SMTP_PUERTO:-587}"; q FORJA_SMTP_USUARIO "${SMTP_USUARIO:-}"; q FORJA_SMTP_CLAVE "${SMTP_CLAVE:-}"; q FORJA_SMTP_DE "${SMTP_DE:-}"
		q CLAVE_BD "$(a)"; q CLAVE_SESION "$(a 32)"; q CLAVE_RENOVACION "$(a 32)"; q CLAVE_HTTP "$(a)"; q CLAVE_CONSOLA "$(a 16)"; q CLAVE_FIRMA "$(a 32)"
		q BD_MEMORIA "$(free -m | awk '/Mem/ {m=int($2/5); if (m<96) m=96; if (m>2048) m=2048; print m "MB"}')"
		q FUENTE "$FUENTE"
	} > .env)
fi
if command -v ufw >/dev/null && grep -q active <<< "$(ufw status)"; then ufw allow 80/tcp >/dev/null; ufw allow 443 >/dev/null; fi

./forja arrancar
S=$(./forja direccion)
di "Comprobando la dirección pública (el certificado puede tardar un par de minutos)"
OK=; for _ in $(seq 40); do curl -fsS -m 8 "$S/forja/estado" >/dev/null 2>&1 && { OK=1; break; }; sleep 5; done
F="$D/DATOS-DEL-SERVIDOR.txt"; (umask 077; cat > "$F" <<FIN
FORJA DEL ECLIPSE · datos de tu servidor

Dirección para escribir en el juego:  $S
Página de descarga para tus amigos:   $S/forja
Panel de administración:              $S/forja/panel
Contraseña del panel:                 $(./forja clave | sed -n 's/^Contraseña: //p')
Copias de seguridad:                  $S/copias/  (usuario «forja», misma contraseña)
FIN
)
echo; cat "$F"; echo
if [ -n "$OK" ]; then di "¡Listo! El servidor ya es accesible desde Internet"; else
	printf '\033[1;31m%s\033[0m\n' "El servidor funciona, pero todavía no se llega a $S desde fuera." "Abre los puertos 80 y 443 en el cortafuegos de tu proveedor y ejecuta: forja estado"; fi
