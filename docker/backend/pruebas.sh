#!/bin/sh
# Entorno de pruebas del backend: llaves JWT temporales (no toca backend/keys) y luego el comando pedido.
set -e
LLAVES=/tmp/llaves-pruebas
if [ ! -f "$LLAVES/jwt_private.pem" ]; then
    mkdir -p "$LLAVES"
    openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out "$LLAVES/jwt_private.pem" 2>/dev/null
    openssl rsa -in "$LLAVES/jwt_private.pem" -pubout -out "$LLAVES/jwt_public.pem" 2>/dev/null
fi
export JWT_PRIVATE_KEY_PATH="$LLAVES/jwt_private.pem"
export JWT_PUBLIC_KEY_PATH="$LLAVES/jwt_public.pem"
exec "$@"
