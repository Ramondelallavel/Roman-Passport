#!/bin/bash
# Maneja la aplicación completa con un guion, como lo haría una persona, y guarda capturas.
#   robot.sh <cuenta> "<guion>" [args…]        p. ej.  robot.sh ana "e,5;f,inicio;a,inventario;e,1;f,bolsa;fin"
# <cuenta> es un nombre cualquiera: cada uno es un «teléfono» distinto, con su identidad guardada en salida/<cuenta>/datos.
# Las órdenes del guion están explicadas al principio de client/pruebas/robot.gd.
# Variables: SRV (servidor, por defecto http://127.0.0.1:7350) · T (segundos, 120) · R (resolución, 1280x720) · Q (calidad 0–2)
#            H=1 sin dibujar (mucho más ligero; no hay capturas) · SAL (carpeta de salida)
set -u
C=$1; G=$2; shift 2
RAIZ=$(cd "$(dirname "$0")/../.." && pwd); D=${SAL:-$RAIZ/tools/pruebas/salida/$C}
mkdir -p "$D/datos"; rm -f "$D"/*.png
if [ -n "${H:-}" ]; then
	L=(godot --headless --path "$RAIZ/client" --max-fps 60)
elif [ -n "${DISPLAY:-}" ]; then
	L=(godot --path "$RAIZ/client" --resolution "${R:-1280x720}")
else
	L=(xvfb-run -a -s "-screen 0 2400x1200x24" godot --path "$RAIZ/client" --resolution "${R:-1280x720}" --rendering-driver opengl3)
fi
XDG_DATA_HOME="$D/datos" timeout "${T:-120}" "${L[@]}" --audio-driver Dummy res://pruebas/robot.tscn -- \
	"servidor=${SRV:-http://127.0.0.1:7350}" "perfil=$C" "sal=$D" "calidad=${Q:-2}" "guion=$G" "$@" > "$D/registro.txt" 2>&1
grep "^ROBOT" "$D/registro.txt"
n=$(grep -c "SCRIPT ERROR" "$D/registro.txt")
echo "errores de guion: $n"
[ "$n" = 0 ] || { grep -A1 "SCRIPT ERROR" "$D/registro.txt" | head -20; exit 1; }
