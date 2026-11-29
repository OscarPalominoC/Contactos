#!/usr/bin/env bash
# Pruebas de punta a punta en un stack aislado: humo de nginx, roles, raíz y auditoría de accesibilidad (axe).
# Levanta el proyecto "check-e2e" con base vacía, siembra datos y cuentas, corre Playwright en Docker
# y al final lo borra todo (contenedores y volúmenes). No toca el stack ni los datos de trabajo.
# Uso (Git Bash, Linux o macOS):
#   bash scripts/e2e.sh                                       # todas las E2E
#   bash scripts/e2e.sh npx playwright test e2e/roles.spec.ts # solo un archivo
set -euo pipefail
cd "$(dirname "$0")/.."

export MSYS_NO_PATHCONV=1  # Git Bash en Windows: no reescribir rutas de los contenedores
COMPOSE=(docker compose -p check-e2e -f docker-compose.yml -f docker-compose.e2e.yml)

clave() { printf 'E2e-%s' "$(head -c 18 /dev/urandom | base64 | tr '/+=' 'xyz')"; }
export E2E_ADMIN_NIP="e2eadmin" E2E_ADMIN_CLAVE="$(clave)"
export E2E_USUARIO_NIP="e2eusuario" E2E_USUARIO_CLAVE="$(clave)"

REGISTRO="logs/e2e-backend-$(date +%Y%m%d-%H%M%S).log"
limpiar() {
  # Guarda lo que registró el backend durante las pruebas (errores 4xx/5xx) antes de borrar el stack.
  if "${COMPOSE[@]}" ps -q backend 2>/dev/null | grep -q .; then
    mkdir -p logs && "${COMPOSE[@]}" logs --no-color backend > "$REGISTRO" 2>&1 || true
    echo "==> Registro del backend: $REGISTRO"
  fi
  "${COMPOSE[@]}" --profile e2e down -v --remove-orphans >/dev/null 2>&1 || true
}
trap limpiar EXIT
"${COMPOSE[@]}" --profile e2e down -v --remove-orphans >/dev/null 2>&1 || true

echo "==> Humo del nginx del frontend..."
bash scripts/humo-nginx.sh

echo "==> Levantando el stack aislado (check-e2e)..."
"${COMPOSE[@]}" up -d --build --wait db backend frontend

echo "==> Sembrando datos y cuentas de prueba..."
"${COMPOSE[@]}" exec -T -w /app/backend -e E2E_ADMIN_NIP -e E2E_ADMIN_CLAVE -e E2E_USUARIO_NIP -e E2E_USUARIO_CLAVE \
  backend python manage.py shell < frontend/e2e/semilla.py

echo "==> Corriendo Playwright..."
"${COMPOSE[@]}" --profile e2e run --rm e2e "$@"
