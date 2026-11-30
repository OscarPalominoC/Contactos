#!/usr/bin/env bash
# Prueba de humo del nginx del frontend (docker/frontend/nginx.conf) con la imagen real.
# En lugar del backend levanta un stub que responde con el X-Forwarded-Proto que recibe. Comprueba:
#   1. que nginx reenvía el esquema que manda el proxy de afuera (https en el VPS) y, sin él, usa el suyo;
#   2. que la app se sirve en la raíz (rama local) y las direcciones viejas con /contactos/ llevan al ingreso.
# Uso: bash scripts/humo-nginx.sh   (scripts/e2e.sh también la corre antes de Playwright)
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1

RED=check-humo
COMPOSE=(docker compose -p check-e2e -f docker-compose.yml -f docker-compose.e2e.yml)

limpiar() {
  docker rm -f check_humo_frontend check_humo_backend >/dev/null 2>&1 || true
  docker network rm "$RED" >/dev/null 2>&1 || true
}
trap limpiar EXIT
limpiar

echo "==> Construyendo la imagen del frontend..."
"${COMPOSE[@]}" build -q frontend
IMAGEN=check-e2e-frontend  # nombre que compose da a la imagen del proyecto check-e2e

docker network create "$RED" >/dev/null
STUB='server { listen 8000; location / { default_type text/plain; return 200 "proto=$http_x_forwarded_proto"; } }'
docker run -d --name check_humo_backend --network "$RED" --network-alias backend -e STUB="$STUB" \
  nginx:1.27-alpine sh -c 'echo "$STUB" > /etc/nginx/conf.d/default.conf && exec nginx -g "daemon off;"' >/dev/null
docker run -d --name check_humo_frontend --network "$RED" -e EMPRESA=check_motos "$IMAGEN" >/dev/null

pedir() { docker exec check_humo_frontend wget -qO- "$@" 2>/dev/null || true; }
for _ in $(seq 1 30); do
  [ -n "$(pedir http://127.0.0.1:5173/)" ] && break
  sleep 1
done

FALLAS=0
comprobar() {  # comprobar <descripción> <esperado> <obtenido>
  if [ "$2" = "$3" ]; then echo "  ok    $1"; else echo "  FALLA $1: se esperaba «$2» y llegó «$3»"; FALLAS=$((FALLAS + 1)); fi
}
ubicacion() {  # Location de la primera respuesta, sin seguir la redirección
  docker exec check_humo_frontend sh -c "wget -S --spider '$1' 2>&1 | grep -i -m1 '^ *Location:' | sed 's/^ *[Ll]ocation: *//' | tr -d '\r'" || true
}

echo "==> Esquema reenviado al backend"
for ruta in /api/v1/auth/csrf; do
  comprobar "$ruta con X-Forwarded-Proto: https" "proto=https" "$(pedir --header 'X-Forwarded-Proto: https' "http://127.0.0.1:5173$ruta")"
  comprobar "$ruta sin proxy de afuera" "proto=http" "$(pedir "http://127.0.0.1:5173$ruta")"
done

echo "==> La app se sirve en la raíz (rama local)"
comprobar "/ sirve la app" "" "$(ubicacion http://127.0.0.1:5173/)"
comprobar "/login sirve la app" "" "$(ubicacion http://127.0.0.1:5173/login)"
comprobar "/contactos (lista de contactos) sirve la app" "" "$(ubicacion http://127.0.0.1:5173/contactos)"
comprobar "/contactos/123 (ficha) sirve la app" "" "$(ubicacion http://127.0.0.1:5173/contactos/123)"
comprobar "index.html en la raíz" "1" "$(pedir http://127.0.0.1:5173/ | grep -c '<div id="root">')"
# Direcciones guardadas de antes (con /contactos/): la de la raíz y la del ingreso llevan al ingreso.
comprobar "/contactos/ viejo va a la raíz" "/" "$(ubicacion http://127.0.0.1:5173/contactos/)"
comprobar "/contactos/login viejo va a /login" "/login" "$(ubicacion http://127.0.0.1:5173/contactos/login)"
comprobar "config.js de la sede" 'window.__CHECK_CONFIG__ = { empresa: "check_motos" };' "$(pedir http://127.0.0.1:5173/config.js)"

if [ "$FALLAS" -gt 0 ]; then echo "==> $FALLAS comprobaciones fallaron"; exit 1; fi
echo "==> Humo de nginx en verde"
