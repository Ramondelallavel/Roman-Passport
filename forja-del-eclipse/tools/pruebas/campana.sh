#!/bin/bash
# El cliente real juega solo una lista de destinos y apunta cómo acaba cada uno.
#   campana.sh mazmorras|arenas|regiones|<archivo> <cuenta> [cuenta…]
# Cada cuenta es un obrero: tiene que existir y tener un héroe con nivel suficiente (se crean con server/cmd/veterano).
# Un archivo propio lleva una línea por destino: «modo referencia dificultad segundos», p. ej. «mazmorra d_nidal 0 420».
# Variables: las de robot.sh. Resultado: tools/pruebas/salida/campana.txt
set -u
AQUI=$(cd "$(dirname "$0")" && pwd); L=$1; shift; mkdir -p "$AQUI/salida"; COLA=$(mktemp); FIN="$AQUI/salida/campana.txt"; : > "$FIN"
case $L in
mazmorras|arenas|regiones)
	python3 - "$L" "$AQUI/../../client/datos/regiones.json" > "$COLA" <<'P'
import json, sys
for r in json.load(open(sys.argv[2]))["regions"]:
    if sys.argv[1] == "mazmorras":
        for d in r["dungeons"]:
            print("mazmorra", d["id"], 0, 520)
    elif sys.argv[1] == "arenas":
        print("arena", r["arena"]["id"], 0, 130)
    else:
        print("region", r["id"], 0, 120)
P
	;;
*) cp "$L" "$COLA" ;;
esac
obrero() {
	while x=$( (flock 9; head -1 "$COLA"; sed -i 1d "$COLA") 9> "$COLA.llave" ) && [ -n "$x" ]; do
		read -r modo ref dif seg <<< "$x"
		p=""; [ "$modo" = fosa ] && p=',"piso":1'
		r=$(H=1 T=$((seg + 90)) "$AQUI/robot.sh" "$1" "e,3;lib;w,AVENTURA,40;en,{\"modo\":\"$modo\",\"ref\":\"$ref\",\"dif\":$dif$p};auto,$seg;lib;fin" | grep -E "final de|juega|errores de guion|SCRIPT|✘" | cut -c1-260)
		{ echo "## $x ($1)"; echo "$r"; } >> "$FIN"
	done
}
for c in "$@"; do obrero "$c" & done
wait; rm -f "$COLA" "$COLA.llave"; cat "$FIN"
