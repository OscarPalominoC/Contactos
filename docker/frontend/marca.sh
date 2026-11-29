#!/bin/sh
# Escribe config.js con la sede activa (EMPRESA del .env de docker compose) antes de iniciar nginx.
# La misma imagen sirve a Check Motos y a Motoestética: cambiar de sede solo requiere reiniciar.
set -eu

EMPRESA="${EMPRESA:-check_motos}"
case "$EMPRESA" in
  check_motos | motoestetica) ;;
  *)
    echo "EMPRESA no válida: «$EMPRESA». Use check_motos o motoestetica." >&2
    exit 1
    ;;
esac

printf 'window.__CHECK_CONFIG__ = { empresa: "%s" };\n' "$EMPRESA" > /usr/share/nginx/html/contactos/config.js
echo "Sede activa: $EMPRESA"
