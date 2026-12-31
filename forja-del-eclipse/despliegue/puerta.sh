#!/bin/sh
# Escribe la configuración de Caddy según lo que haya en .env y lo arranca. Caddy obtiene y renueva solo los
# certificados: para un dominio propio y también para la dirección IP del servidor.
set -eu
F=/tmp/Caddyfile
CLAVE=$(caddy hash-password --plaintext "${FORJA_ADMIN_CLAVE:-$(head -c 32 /dev/urandom | base64)}")
{
	echo '{'
	[ -n "$IP_PUBLICA" ] && echo "	default_sni $IP_PUBLICA"
	[ "$CERTIFICADO" = local ] && echo '	skip_install_trust' && echo '	local_certs'
	echo '	servers {'
	echo '		timeouts {'
	echo '			read_header 15s'
	echo '		}'
	echo '	}'
	echo '}'
	cat <<FIN
(sitio) {
	header {
		-Server
		Strict-Transport-Security "max-age=2592000"
	}
	encode zstd gzip
	handle_path /descargas/* {
		root * /srv/descargas
		header *.apk Content-Type application/vnd.android.package-archive
		file_server
	}
	handle_path /copias/* {
		basic_auth {
			forja $CLAVE
		}
		header Cache-Control no-store
		root * /srv/copias
		file_server browse
	}
	handle /forja/datos/* {
		reverse_proxy juego:7350 {
			response_buffers 8MiB
		}
	}
	handle {
		redir / /forja
		reverse_proxy juego:7350 {
			stream_close_delay 1m
			lb_try_duration 5s
		}
	}
}
FIN
	[ -n "$DOMINIO" ] && printf '%s {\n\timport sitio\n}\n' "$DOMINIO"
	if [ -n "$IP_PUBLICA" ]; then
		echo "https://$IP_PUBLICA {"
		[ "$CERTIFICADO" = local ] || printf '\ttls {\n\t\tissuer acme {\n\t\t\tprofile shortlived\n\t\t}\n\t}\n'
		printf '\timport sitio\n}\n'
	fi
	[ -n "$DOMINIO$IP_PUBLICA" ] || printf ':80 {\n\timport sitio\n}\n'
} > $F
caddy fmt --overwrite $F >/dev/null
caddy validate --config $F --adapter caddyfile >/dev/null 2>/tmp/fallo || { cat /tmp/fallo >&2; exit 1; }
exec caddy run --config $F --adapter caddyfile
