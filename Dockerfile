# Multi-stage Dockerfile para Check Contactos
# Permite construir tanto el backend como el frontend desde la raíz del proyecto.

# -------------------------------------------------------------
# Stage 1: Build de la aplicación frontend (React + Vite + TS)
# -------------------------------------------------------------
FROM node:22-alpine AS frontend-builder
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# -------------------------------------------------------------
# Stage: Pruebas del frontend (Target: frontend-pruebas)
# Uso: docker compose --profile pruebas run --rm pruebas-frontend [comando npm]
# -------------------------------------------------------------
FROM node:22-alpine AS frontend-pruebas
WORKDIR /app
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
CMD ["npm", "test"]

# -------------------------------------------------------------
# Stage: Frontend servidor Nginx (Target: frontend)
# -------------------------------------------------------------
FROM nginx:1.27-alpine AS frontend
# Rama «local»: la app se sirve en la raíz (en main, bajo /contactos/).
COPY --from=frontend-builder /app/dist /usr/share/nginx/html
COPY docker/frontend/nginx.conf /etc/nginx/conf.d/default.conf
# La imagen oficial de nginx ejecuta /docker-entrypoint.d/*.sh al arrancar: escribe config.js según EMPRESA.
COPY docker/frontend/marca.sh /docker-entrypoint.d/40-marca.sh
RUN sed -i 's/$//' /docker-entrypoint.d/40-marca.sh && chmod +x /docker-entrypoint.d/40-marca.sh
EXPOSE 5173
CMD ["nginx", "-g", "daemon off;"]

# -------------------------------------------------------------
# Stage: Backend Django DRF (Target: backend / Default)
# -------------------------------------------------------------
FROM python:3.13-slim AS backend

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive

WORKDIR /app

# Instalar dependencias del sistema mínimas requeridas
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    openssl \
    curl \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Instalar requerimientos de Python
COPY backend/requirements.txt /app/backend/
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /app/backend/requirements.txt

# Copiar código del backend, scripts y utilidades
COPY backend/ /app/backend/
COPY scripts/ /app/scripts/
COPY docker/backend/entrypoint.sh /app/docker/backend/entrypoint.sh
RUN sed -i '1s/^\xef\xbb\xbf//' /app/docker/backend/entrypoint.sh && \
    sed -i 's/\r$//' /app/docker/backend/entrypoint.sh && \
    chmod +x /app/docker/backend/entrypoint.sh

# Crear directorios para estáticos, logs y llaves RSA
RUN mkdir -p /app/backend/staticfiles /app/backend/keys /app/logs

EXPOSE 8000

ENTRYPOINT ["/bin/sh", "/app/docker/backend/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120"]

# -------------------------------------------------------------
# Stage: Pruebas del backend (Target: backend-pruebas)
# Uso: docker compose --profile pruebas run --rm pruebas-backend [args de pytest]
# -------------------------------------------------------------
FROM backend AS backend-pruebas
COPY backend/requirements-dev.txt /app/backend/
RUN pip install --no-cache-dir -r /app/backend/requirements-dev.txt
COPY docker/backend/pruebas.sh /app/docker/backend/pruebas.sh
RUN sed -i 's/$//' /app/docker/backend/pruebas.sh && chmod +x /app/docker/backend/pruebas.sh
WORKDIR /app/backend
ENTRYPOINT ["/bin/sh", "/app/docker/backend/pruebas.sh"]
CMD ["pytest"]

