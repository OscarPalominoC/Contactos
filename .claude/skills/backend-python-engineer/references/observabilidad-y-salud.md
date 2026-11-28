# Observabilidad, Probes de Salud y Registro Estructurado (Python)

Este documento especifica los contratos de monitoreo en tiempo de ejecución, sondas de orquestación (Kubernetes / Docker) y trazabilidad estructurada en logs.

---

## 1. Sondas de Salud (*Health Checks & Probes*)

Todo microservicio o backend en Python debe exponer endpoints estandarizados de salud que no requieran autenticación y respondan en menos de 50 ms.

| Endpoint | Propósito | Comportamiento | Código de Éxito | Código de Fallo |
|---|---|---|---|---|
| `GET /health/live` | **Liveness Probe**: Indica si el proceso de Python está vivo y respondiendo solicitudes HTTP. | Retorna inmediatamente sin consultar recursos externos. | `200 OK` | Si no responde, el orquestador reinicia el contenedor. |
| `GET /health/ready` | **Readiness Probe**: Indica si el servicio está listo para recibir tráfico de usuarios. | Verifica conectividad a PostgreSQL (ej. `SELECT 1`) y disponibilidad del endpoint JWKS. | `200 OK` | `503 Service Unavailable` (el balanceador retira el tráfico del nodo temporalmente). |
| `GET /health/startup` | **Startup Probe**: Para servicios con inicializaciones pesadas (carga de modelos o migraciones). | Monitorea si la inicialización concluyó. | `200 OK` | `503 Service Unavailable`. |

### Implementación en FastAPI
```python
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from app.db.session import async_session_factory

health_router = APIRouter(prefix="/health", tags=["Salud"])

@health_router.get("/live", status_code=status.HTTP_200_OK)
async def liveness():
    return {"status": "UP"}

@health_router.get("/ready")
async def readiness():
    try:
        async with async_session_factory() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "READY", "database": "CONNECTED"}
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "DOWN", "error": "Database unreachable"}
        )
```

---

## 2. Registro Estructurado en JSON y Trazabilidad

En producción, los logs deben emitirse como líneas JSON individuales (`stdout`), facilitando su ingestión por sistemas como Datadog, Grafana Loki, ELK o CloudWatch.

### Atributos Mandatorios por Registro de Log
1. `timestamp`: Fecha y hora en formato ISO 8601 UTC (`2026-11-18T23:50:00Z`).
2. `level`: Nivel del evento (`INFO`, `WARNING`, `ERROR`, `CRITICAL`).
3. `logger`: Nombre del módulo emisor (`__name__`).
4. `request_id`: Identificador de correlación extraído de la cabecera `X-Request-ID`.
5. `user_id`: Identificador UUID del usuario si está autenticado (o `anonymous`).
6. `message`: Mensaje descriptivo de la operación.
7. `duration_ms`: Duración de la petición o consulta en milisegundos.

### Filtro de Datos Personales y Secretos (PII Masking)
Está **TERMINANTEMENTE PROHIBIDO** registrar en logs:
- Contraseñas o credenciales en texto plano.
- Tokens JWT completos (registrar únicamente los primeros 8 caracteres si es indispensable).
- Números de tarjetas o códigos de seguridad.
- Documentos de identidad (cédulas) o datos sensibles de Habeas Data.

```python
# Ejemplo de log estructurado emitido a stdout
{
  "timestamp": "2026-11-18T23:51:02.124Z",
  "level": "INFO",
  "logger": "app.api.v1.usuarios",
  "request_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "method": "POST",
  "path": "/api/v1/usuarios",
  "status_code": 201,
  "duration_ms": 32.4,
  "message": "Usuario institucional creado exitosamente"
}
```

