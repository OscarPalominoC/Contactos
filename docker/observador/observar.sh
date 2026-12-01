#!/bin/sh
# Observador de Check Contactos.
# Cada INTERVALO segundos revisa los contenedores con la etiqueta check.observador=reiniciar y reinicia los que
# Docker marque como «unhealthy» (no responden a su chequeo de salud: base caída, backend sin conexión, etc.).
# Los que se caen del todo ya los levanta Docker solo (restart: unless-stopped); uno detenido a mano no se toca.
set -u
INTERVALO="${INTERVALO:-30}"
FILTRO="label=check.observador=reiniciar"

registrar() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*"; }

registrar "Observador iniciado: revisa cada ${INTERVALO} s."
while true; do
  for nombre in $(docker ps --filter "$FILTRO" --filter health=unhealthy --format '{{.Names}}'); do
    registrar "${nombre} no responde (unhealthy): reiniciando."
    if docker restart "$nombre" >/dev/null; then
      registrar "${nombre} reiniciado."
    else
      registrar "No se pudo reiniciar ${nombre}."
    fi
  done
  sleep "$INTERVALO"
done
