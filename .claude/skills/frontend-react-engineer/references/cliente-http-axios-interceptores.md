# Cliente HTTP Centralizado con Axios e Interceptores

Este documento detalla la arquitectura del cliente HTTP en React (`apiClient`) para garantizar trazabilidad, idempotencia, refresco silencioso de sesión y manejo uniforme de errores bajo el estándar RFC 7807.

---

## 1. Capacidades Obligatorias del Cliente

```mermaid
sequenceDiagram
    autonumber
    participant React as Componente React
    participant InterceptorReq as Interceptor Petición
    participant Backend as Backend SOPROTECO
    participant InterceptorResp as Interceptor Respuesta

    React->>InterceptorReq: apiClient.post('/api/v1/recursos')
    InterceptorReq->>InterceptorReq: Inyecta Authorization: Bearer, X-Request-ID e Idempotency-Key
    InterceptorReq->>Backend: Envía petición HTTP con withCredentials: true
    
    alt Respuesta Exitosa (200 / 201)
        Backend-->>InterceptorResp: 200 OK + Payload
        InterceptorResp-->>React: Retorna datos
    else Error 401 Unauthorized
        Backend-->>InterceptorResp: 401 (Token expirado)
        InterceptorResp->>Backend: POST /api/v1/auth/refresh (Cookie HttpOnly)
        Backend-->>InterceptorResp: 200 OK (Nuevo token de acceso)
        InterceptorResp->>Backend: Reintenta petición original con el nuevo token
        Backend-->>React: 200 OK
    else Error de Negocio (4xx / 5xx)
        Backend-->>InterceptorResp: application/problem+json (RFC 7807)
        InterceptorResp-->>React: Rechaza promesa con ProblemDetail parseado
    end
```

---

## 2. Inyección de Cabeceras en Interceptor de Petición

1. **`X-Request-ID`:** Se genera con `crypto.randomUUID()` en cada petición saliente si el llamador no especificó uno. Permite correlacionar peticiones en los logs del servidor.
2. **`Idempotency-Key`:** En peticiones mutantes (`POST`, `PUT`, `PATCH`), se inyecta automáticamente una clave UUID única para proteger al usuario contra dobles cargos o duplicación de registros por reintentos de red.
3. **`Authorization: Bearer <token>`:** Se lee del almacén en memoria en tiempo de ejecución.

---

## 3. Cola de Refresco Silencioso (*Silent Refresh Queue*)

Cuando un token de acceso expira y una vista dispara múltiples peticiones concurrentes (por ejemplo, al montar un dashboard con 4 widgets):
- **Problema:** Si cada petición intenta refrescar la sesión por separado, se satura el endpoint de autenticación y se invalidan las rotaciones de refresh tokens.
- **Solución:** Una bandera booleana `isRefreshing` y una cola `failedQueue`.
  - La primera petición 401 toma el candado (`isRefreshing = true`) y llama a `/api/v1/auth/refresh`.
  - Las peticiones 401 concurrentes posteriores se encolan retornando una promesa pendiente.
  - Al resolverse el refresco con éxito, se ejecutan todas las promesas de la cola con el nuevo token y se reintentan las peticiones originales.
  - Si el refresco falla, se limpia la sesión y se redirige a `/login`.

---

## 4. Normalización de Errores a RFC 7807

El interceptor de respuesta captura errores HTTP y los transforma a la interfaz tipada `Problem`:

```typescript
export interface Problem {
  type?: string;
  title: string;
  status: number;
  detail?: string;
  instance?: string;
  request_id?: string;
  errors?: Array<{ field?: string; message: string }>;
}
```
- **Sin fugas en consola:** En producción, se suprimen trazas crudas.
- **Mensaje al usuario:** El componente muestra `error.detail || error.title`. Si requiere soporte, indica `error.request_id`.

