#!/bin/bash
# Crea una cuenta de pruebas desde la aplicación real (como cualquier jugador) y deja a su héroe con nivel y equipo.
#   cuenta.sh <cuenta> <Nombre> [nivel=100] [clase=paladin]      p. ej.  cuenta.sh ana Ana 100 mago
# Después se maneja con robot.sh o campana.sh usando el mismo nombre de cuenta.
# Necesita un servidor encendido (SRV) y su base de datos a mano (BD=postgres://…). Nunca en el servidor de verdad: regala equipo.
set -eu
C=$1; N=$2; NIV=${3:-100}; CL=${4:-paladin}; AQUI=$(cd "$(dirname "$0")" && pwd)
declare -A X=([barbaro]=130 [caballero]=335 [asesino]=545 [mago]=755 [cazador]=975 [paladin]=1185)
[ -n "${X[$CL]:-}" ] || { echo "clase desconocida: $CL (${!X[*]})"; exit 1; }
: "${BD:?indica la base de datos del servidor de pruebas: BD=postgres://usuario@host/base}"
H=1 "$AQUI/robot.sh" "$C" "w,Empezar a jugar,25;e,1;T,Empezar a jugar;w,Continuar,15;e,.5;c,0,$N;T,Continuar;w,Seleccionar,20;e,1;t,${X[$CL]},300;e,.8;T,Seleccionar;w,Crear héroe,15;e,1;c,0,$N;T,Crear héroe;e,9;x,Sesion.E.nick;fin"
cd "$AQUI/../../server" && go run ./cmd/veterano -bd "$BD" -nick "$N" -lvl "$NIV"
