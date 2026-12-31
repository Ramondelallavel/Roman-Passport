#!/bin/sh
# Copias de seguridad. Sin argumentos: una al día (04:40 UTC) para siempre. «ahora [nombre]»: una inmediata.
# Cada copia se comprueba restaurándola en una base de datos aparte antes de darla por buena.
set -eu
D=/copias

di() { echo "$(date -u '+%F %T') $*"; }

copia() {
	N="$1"; T="$D/.en-curso-$$"
	trap 'rm -f "$T"' EXIT
	pg_dump -Fc -Z 6 -f "$T" || { di "ERROR: no se ha podido hacer la copia"; return 1; }
	P="prueba_copia_$$"
	createdb -T template0 "$P"
	MAL=0
	pg_restore --exit-on-error --no-owner -d "$P" "$T" >/dev/null 2>/tmp/fallo || MAL=1
	Q="SELECT (SELECT count(*) FROM fe_account) || ' cuentas, ' || (SELECT count(*) FROM fe_char) || ' héroes y ' || (SELECT count(*) FROM fe_item) || ' objetos'"
	R=$(psql -d "$P" -Atc "$Q" 2>/dev/null) || MAL=1
	dropdb --force "$P"
	if [ $MAL != 0 ]; then di "ERROR: la copia no se puede restaurar"; cat /tmp/fallo; return 1; fi
	chmod 600 "$T"; mv "$T" "$D/$N.dump"
	di "Copia $N.dump comprobada: $R, $(du -h "$D/$N.dump" | cut -f1)"
}

limpia() { # 7 diarias, 5 semanales, 6 mensuales y 10 manuales
	for p in diaria:7 semanal:5 mensual:6 manual:10; do
		ls -1t "$D/${p%:*}-"*.dump 2>/dev/null | tail -n "+$((${p#*:} + 1))" | while read -r f; do rm -f "$f"; di "Se retira ${f##*/}"; done
	done
}

mkdir -p "$D"; chmod 755 "$D"
if [ "${1:-}" = ahora ]; then copia "${2:-manual-$(date -u +%Y%m%d-%H%M%S)}"; limpia; exit; fi
di "Copias diarias a las 04:40 UTC"
rm -f "$D"/.en-curso-*
while :; do
	H=$(date -u +%H%M); F=$(date -u +%Y%m%d)
	# también recupera la del día si a esa hora el servidor estaba apagado
	if [ "$H" -ge 0440 ] && [ ! -e "$D/diaria-$F.dump" ]; then
		if copia "diaria-$F"; then
			[ "$(date -u +%u)" != 1 ] || cp -p "$D/diaria-$F.dump" "$D/semanal-$F.dump"
			[ "$(date -u +%d)" != 01 ] || cp -p "$D/diaria-$F.dump" "$D/mensual-$F.dump"
			limpia
		else
			sleep 600
		fi
	fi
	sleep 60
done
