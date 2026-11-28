# Seguridad en Frontend y Blindaje OWASP (React & TypeScript)

> *El frontend se protege para cuidar al usuario* (previniendo robo de sesión, inyección de scripts, secuestro de enlaces y alteración visual).  
> *El backend se protege para cuidar la infraestructura* (previniendo accesos no autorizados y corrupción de datos).

---

## 1. Ocultar no es Autorizar

```tsx
// ❌ ESTO NO ES SEGURIDAD, ES SOLO EXPERIENCIA DE USUARIO:
{user.role === 'admin' && <AdminPanel />}
```

El estado en memoria del navegador y los componentes de React pueden ser alterados en cualquier momento mediante las **React Developer Tools** o la consola de JavaScript. **El backend siempre debe validar el token JWT y los permisos de autorización en cada petición HTTP.** La lógica condicional en frontend solo sirve para guiar al usuario.

---

## 2. Prevención de Cross-Site Scripting (XSS)

### 2.1. Inyección de HTML y `dangerouslySetInnerHTML`
React escapa automáticamente las variables renderizadas en JSX `{valor}`. Sin embargo, si es estrictamente indispensable inyectar HTML enriquecido, debe sanitizarse previamente con **DOMPurify**:

```tsx
import DOMPurify from 'dompurify';

// ❌ VULNERABLE: Inyección directa de script malicioso
<div dangerouslySetInnerHTML={{ __html: apiData.descripcion }} />

// ✅ SEGURO: Sanitización estricta antes de renderizar
const htmlLimpio = DOMPurify.sanitize(apiData.descripcion, {
  ALLOWED_TAGS: ['b', 'i', 'em', 'strong', 'a', 'p', 'ul', 'li'],
  ALLOWED_ATTR: ['href', 'target', 'rel'],
});
<div dangerouslySetInnerHTML={{ __html: htmlLimpio }} />
```

### 2.2. Enlaces Dinámicos y Esquemas `javascript:`
React no bloquea esquemas como `javascript:alert(1)` dentro del atributo `href`. No basta con verificar `startsWith('http')` porque puede ser eludido con mayúsculas (`HTTP://`) o caracteres de control. Debe validarse mediante el constructor nativo `new URL()`:

```typescript
const PROTOCOLOS_PERMITIDOS = new Set(['http:', 'https:']);

export const urlSegura = (valor: string | null | undefined): string => {
  if (!valor) return '#';
  try {
    const url = new URL(valor, window.location.origin);
    return PROTOCOLOS_PERMITIDOS.has(url.protocol) ? url.href : '#';
  } catch {
    return '#';
  }
};
```

Uso seguro en JSX:
```tsx
<a href={urlSegura(sitioExterno)} target="_blank" rel="noopener noreferrer">
  Visitar sitio
</a>
```

---

## 3. Almacenamiento Seguro de Sesiones y Tokens

1. **PROHIBIDO:** Guardar tokens de acceso o refresh tokens en `localStorage` o `sessionStorage`. Cualquier script malicioso inyectado vía XSS puede extraerlos con `localStorage.getItem('token')`.
2. **Estrategia Recomendada de SOPROTECO:**
   - **Refresh Token:** Se almacena exclusivamente en una cookie emitida por Django con los flags:
     - `HttpOnly = True` (JavaScript no puede leerla).
     - `Secure = True` (Solo viaja sobre HTTPS).
     - `SameSite = 'Lax'` o `'Strict'` (Mitiga CSRF).
     - `Path = '/api/v1/auth'` (Solo se envía al endpoint de refresco).
   - **Access Token:** Si se maneja en el cliente, vive **únicamente en la memoria volátil de un módulo privado** (closure de TypeScript), nunca en `window` ni en variables globales. Al recargar la página, se obtiene un nuevo token mediante refresco silencioso.

---

## 4. Higiene de Variables de Entorno (`.env`)

En proyectos construidos con **Vite**, todas las variables que comiencen por `VITE_` quedan compiladas en **texto plano** dentro del bundle público JavaScript:
- **PROHIBIDO:** Incluir en el archivo `.env` del frontend llaves privadas, secretos de firma JWT, contraseñas de bases de datos o API keys con permisos de administración.
- **PERMITIDO:** Únicamente URLs base públicas (`VITE_API_BASE_URL`), IDs de clientes OAuth públicos y flags de características (*feature flags*).

---

## 5. Seguridad en la Cadena de Suministro (*Supply Chain*)

1. **Instalación Segura en CI/CD:**
   ```bash
   npm ci --ignore-scripts
   ```
   Evita la ejecución de scripts maliciosos de ciclo de vida (`preinstall`, `postinstall`) embebidos en paquetes npm comprometidos.
2. **Generación de SBOM (Software Bill of Materials):**
   Generar el inventario de dependencias con CycloneDX fijando la versión de la herramienta:
   ```bash
   npx --yes @cyclonedx/cyclonedx-npm@1.12.0 --output-file sbom.json
   ```
3. **Auditoría de Vulnerabilidades:** Ejecutar `npm audit --audit-level=high` en cada Pull Request.

