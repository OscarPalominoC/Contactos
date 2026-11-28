# Convenciones de API REST de SOPROTECO (Índice Maestro §7.1 y §4.4)

Este documento contiene la especificación normativa que rige todas las APIs desarrolladas en Python (FastAPI y Django REST Framework) dentro del ecosistema de SOPROTECO. Si existe discrepancia con documentos locales, prevalecen el **Índice Maestro §7.1** y **AGENTS §7**.

---

## 1. Tabla de Convenciones Normativas

| Concepto | Convención Oficial | Ejemplo / Detalle |
|---|---|---|
| **Estructura de Rutas** | `/api/v1/<recursos>` | Recursos en **plural y kebab-case**: `/api/v1/solicitudes-ingreso`. |
| **Identificadores** | UUID v4 / v7 | `/api/v1/usuarios/550e8400-e29b-41d4-a716-446655440000`. Prohibido exponer autoincrementales enteros en URLs públicas. |
| **Formato de Error** | **RFC 7807** (`application/problem+json`) | Objeto JSON con `type`, `title`, `status`, `detail`, `instance` y `request_id`. |
| **Paginación** | `page[number]` y `page[size]` | Máximo permitido para `page[size]`: **100**. Respuesta estructurada con `data`, `meta` y `links`. |
| **Filtros** | `filter[<campo>]` | `/api/v1/pedidos?filter[estado]=aprobado&filter[fecha_gte]=2026-01-01`. |
| **Ordenamiento** | `sort` con prefijo `-` para descendente | `/api/v1/usuarios?sort=-created_at,nombre`. |
| **Trazabilidad** | Cabecera `X-Request-ID` | Se acepta del cliente o se genera en middleware (`uuid4`). Se propaga en la respuesta, en logs y en errores RFC 7807. |
| **Idempotencia** | Cabecera `Idempotency-Key` | **Obligatoria** en todas las peticiones `POST`, `PUT` y `PATCH`. |
| **Autenticación** | `401 Unauthorized` | Requiere cabecera `WWW-Authenticate: Bearer`. Token ausente, vencido o con firma no coincidente. |
| **Autorización** | `403 Forbidden` | Token válido pero el usuario o servicio carece de permisos de rol o alcance sobre el objeto. |
| **Límites de Tráfico** | `429 Too Many Requests` | Obligatorio retornar cabecera `Retry-After: <segundos>`. |
| **Regla R6** | **Exportación Prohibida** | Queda estrictamente vetado crear endpoints que generen archivos CSV, Excel (`.xlsx`), dumps masivos o listados completos sin paginar. |
| **Cobertura de Pruebas** | $\ge 85\%$ | Cobertura en `pytest` obligatoria. Prohibido bajar el umbral o excluir módulos en CI. |

---

## 2. Especificación de Errores RFC 7807 (`application/problem+json`)

Toda respuesta de error (4xx o 5xx) **DEBE** enviarse con el tipo de medio `application/problem+json`.

### Esquema Oficial de `ProblemDetail`

```json
{
  "type": "https://api.soproteco.test/errores/recurso-no-encontrado",
  "title": "Recurso no encontrado",
  "status": 404,
  "detail": "El usuario con ID '550e8400-e29b-41d4-a716-446655440000' no existe o fue deshabilitado.",
  "instance": "/api/v1/usuarios/550e8400-e29b-41d4-a716-446655440000",
  "request_id": "c1f7b7e0-639a-4f51-b939-50280eb4c759"
}
```

### Reglas de Seguridad en Errores
1. **Sin fugas internas:** Prohibido retornar trazas de excepción (*stack traces*), sentencias SQL con parámetros, rutas internas del servidor o fragmentos de código.
2. **Validaciones de Pydantic / Serializers:** En errores 422, omitir las claves `input` y `ctx` para no devolver cargas útiles que contengan datos no autorizados.

---

## 3. Paginación Estandarizada

Toda colección de recursos retorna una estructura fija con las claves `data`, `meta` y `links`:

```json
{
  "data": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "email": "usuario@ejemplo.test",
      "nombre_completo": "Funcionario Ejemplo",
      "rol": "OPERADOR",
      "is_active": true
    }
  ],
  "meta": {
    "page_number": 1,
    "page_size": 20,
    "total_records": 145,
    "total_pages": 8
  },
  "links": {
    "self": "/api/v1/usuarios?page[number]=1&page[size]=20",
    "first": "/api/v1/usuarios?page[number]=1&page[size]=20",
    "prev": null,
    "next": "/api/v1/usuarios?page[number]=2&page[size]=20",
    "last": "/api/v1/usuarios?page[number]=8&page[size]=20"
  }
}
```

---

## 4. Arquitectura de Identidad: JWT RS256 y JWKS (§4.4)

```mermaid
sequenceDiagram
    autonumber
    actor Cliente as Cliente (Frontend / App)
    participant Django as Django Identity Server
    participant FastAPI as Microservicio FastAPI
    participant Postgres as PostgreSQL con RLS

    Cliente->>Django: POST /api/v1/auth/token (Credenciales)
    Django-->>Django: Valida hash Argon2id
    Django-->>Cliente: Access Token JWT (RS256, 15 min) + Refresh Cookie HttpOnly
    
    Note over FastAPI,Django: Descarga asíncrona periódica de JWKS (/api/v1/auth/.well-known/jwks.json)
    
    Cliente->>FastAPI: GET /api/v1/recursos (Authorization: Bearer <JWT>)
    FastAPI->>FastAPI: Valida firma RS256 con clave pública (kid), iss, aud, exp
    FastAPI->>Postgres: Consulta con Session Context (SET LOCAL app.current_user_id)
    Postgres-->>FastAPI: Registros filtrados por RLS
    FastAPI-->>Cliente: 200 OK + Payload JSON + X-Request-ID
```

### Reglas Críticas de JWT
1. **Emisión Exclusiva en Django:** Únicamente el servidor de identidad en Django genera y firma los tokens con su llave privada RSA.
2. **Validación en FastAPI:** Los microservicios solo poseen la clave pública o la consultan mediante el endpoint **JWKS**. Prohibido configurar la clave privada de firma en microservicios clientes.
3. **Algoritmos Prohibidos:** Se prohíbe aceptar `alg: none` o alternar dinámicamente a algoritmos simétricos (`HS256`).
4. **Expiración de Acceso:** Máximo **15 minutos**.
5. **Cookie de Refresco (Solo Django):** `HttpOnly=True`, `Secure=True`, `SameSite="Lax"`, con rotación automática en cada uso.

---

## 5. Regla R6: Prohibición de Exportación Masiva

La política institucional **R6** protege la información contra la fuga o extracción masiva no autorizada de datos:
- **No se implementarán endpoints que devuelvan:**
  - Archivos CSV o Excel (`.xlsx`, `.xls`).
  - Descargas de bases de datos completas.
  - Endpoints que ignoren la paginación para retornar "todos los registros".
- **Prueba Automatizada Obligatoria:** Todo servicio debe incluir una prueba unitaria que inspeccione el router o mapa de URLs y falle si detecta rutas con palabras como `export`, `descarga`, `csv` o `excel`.

