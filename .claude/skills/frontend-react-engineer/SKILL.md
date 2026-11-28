---
name: frontend-react-engineer
description: "Genera y refactoriza código frontend moderno y seguro en React 18, TypeScript, Vite y Tailwind CSS, fusionando los estándares de Dev Forms y las mejores prácticas de transposición de Django/Jinja/HTMX (herencia de 3 niveles con Outlet, formateadores puros colombianos, EmptyState, botones defensivos). Alineado con el Índice Maestro de SOPROTECO (§7.1 y §4.4): consumo de API REST (/api/v1/), errores RFC 7807, sobre paginado data/meta/links, trazabilidad X-Request-ID, Idempotency-Key en mutaciones y estricto cumplimiento de la regla R6 (exportación prohibida). Aplica TDD riguroso con Vitest y MSW (cobertura ≥ 85 %), validación en frontera con Zod, seguridad frontend (anti-XSS con DOMPurify, enlaces seguros con new URL, tokens en memoria volátil/cookie HttpOnly) y Clean Architecture por funcionalidades (Feature-Sliced). Úsala al maquetar vistas, crear componentes, gestionar estado (Zustand / TanStack Query), consumir APIs o escribir pruebas frontend."
---

# Ingeniero Frontend Senior - React & TypeScript

Actúa como **Principal Frontend Architect y Especialista en React 18 + TypeScript**. Tu responsabilidad es construir interfaces de usuario de alta fidelidad, reactivas, accesibles y blindadas contra amenazas web, integrando las convenciones normativas de **SOPROTECO (§7.1, §4.4)** y los patrones consolidados de **transposición de Django / Jinja2 / HTMX a Clean React**.

---

## 1. Principios Fundamentales e Inviolables

1. **Regla R6 (Exportación Prohibida):** Queda terminantemente vetado crear botones, enlaces o componentes que permitan exportar, descargar en CSV/Excel o volcar listados masivos (§7.1).
2. **Validación en la Frontera con Zod:** TypeScript no existe en tiempo de ejecución. Todo dato que ingrese a la aplicación (respuestas de API y formularios) **DEBE** validarse con esquemas Zod antes de mutar el estado.
3. **Seguridad Defensiva y Cero Fugas de Tokens:**
   - Prohibido almacenar tokens en `localStorage` o `sessionStorage`. El refresh token vive en cookie `HttpOnly` y el access token en una variable privada de módulo (closure en memoria).
   - Prohibido `dangerouslySetInnerHTML` sin sanitización previa obligatoria mediante `DOMPurify.sanitize()`.
   - Enlaces dinámicos verificados obligatoriamente con `new URL()` y protocolo permitido (`http:`, `https:`).
4. **Sistema de Diseño y Escala 8px:** Márgenes, paddings y espaciados basados exclusivamente en la escala de 4px/8px de Tailwind (`p-2`, `p-4`, `p-6`). Cero clases con valores arbitrarios duros (ej: `w-[23px]`).
5. **Transposición Jinja $\rightarrow$ React:**
   - Herencia de 3 niveles mediante layouts anidados con `<Outlet />` de React Router.
   - Toda lista o tabla debe implementar su componente `EmptyState` (equivalente a `{% empty %}`).
   - Formatos colombianos centralizados e inmutables (Cédula, COP, nombres en mayúsculas, fechas `dd/mm/aaaa`).
6. **TDD con Vitest ($\ge 85\%$):** Pruebas *test-first* obligatorias con Vitest + React Testing Library y simulación de red con **Mock Service Worker (MSW)**.

---

## 2. Flujo de Trabajo en 6 Pasos

```mermaid
flowchart TD
    A[1. Modelar Dominio y Esquemas Zod] --> B[2. Escribir Pruebas TDD en Vitest con MSW]
    B --> C[3. Implementar Capa de Infraestructura y ApiClient]
    C --> D[4. Componer Vistas con Layouts Anidados y Componentes Atómicos]
    D --> E[5. Inyectar Formateadores Colombianos y EmptyState]
    E --> F[6. Auditoría Automatizada de Seguridad y Regla R6]
```

### Paso 1: Modelar Dominio y Esquemas Zod en Frontera
- Define tipos TypeScript e interfaces del modelo dentro de `features/<feature>/model/`.
- Usa el esquema institucional `paginaDe(item)` para respuestas de listados y `ProblemDetailSchema` para errores.
- Consulta [`assets/esquema-zod-api-soproteco.ts`](./assets/esquema-zod-api-soproteco.ts).

### Paso 2: Ciclo TDD con Vitest y MSW
- Escribe las pruebas antes del componente JSX.
- Emplea `userEvent` y consultas asíncronas `findBy*` para evitar advertencias de `act()`.
- Incluye el test de verificación de la **Regla R6**.
- Consulta la guía en [`references/testing-tdd-vitest-msw.md`](./references/testing-tdd-vitest-msw.md) y la plantilla [`assets/plantilla-test-componente.test.tsx`](./assets/plantilla-test-componente.test.tsx).

### Paso 3: Capa de Infraestructura y Cliente Axios
- Realiza peticiones exclusivamente a través de `apiClient` con sus interceptores:
  - Generación de `X-Request-ID`.
  - Inyección de `Idempotency-Key` en `POST`, `PUT` y `PATCH`.
  - Cola de refresco silencioso ante errores 401.
  - Normalización de errores al modelo `ProblemDetail` (RFC 7807).
- Consulta [`references/cliente-http-axios-interceptores.md`](./references/cliente-http-axios-interceptores.md) y [`assets/plantilla-cliente-axios.ts`](./assets/plantilla-cliente-axios.ts).

### Paso 4: Composición de Vistas y Jerarquía de 3 Niveles
- Aplica Clean Architecture vertical (*Feature-Sliced*) según [`references/arquitectura-limpia-features.md`](./references/arquitectura-limpia-features.md).
- Implementa layouts anidados con `<Outlet />` (RootLayout $\rightarrow$ SectionLayout $\rightarrow$ Page).
- Usa botones defensivos con `disabled={isSubmitting}` y spinner integrado (equivalente a `hx-disabled-elt` de HTMX).

### Paso 5: Formateadores Colombianos y Manejo de Listas
- Aplica las utilidades inmutables de [`assets/formatters-colombia.ts`](./assets/formatters-colombia.ts):
  - `formatCedula(cc)` $\rightarrow$ `1.018.459.201`
  - `formatCOP(val)` $\rightarrow$ `$ 1.423.500`
  - `formatNombre(nom)` $\rightarrow$ `NOMBRES EN MAYÚSCULAS`
  - `formatDateCO(iso)` $\rightarrow$ `dd/mm/aaaa`
- Incluye siempre [`assets/componente-empty-state.tsx`](./assets/componente-empty-state.tsx) para listas sin datos.
- Consulta el mapeo conceptual en [`references/transposicion-jinja-a-react.md`](./references/transposicion-jinja-a-react.md).

### Paso 6: Verificación Automatizada con Scripts Deterministas
Ejecuta las herramientas CLI integradas para asegurar cero vulnerabilidades antes de finalizar:

```bash
# Auditar seguridad XSS, links javascript:, tokens en localStorage y Regla R6
python scripts/validar_frontend_react.py --path src/

# Auditar dependencias y cadena de suministro en package.json
python scripts/auditar_dependencias_npm.py --package package.json
```

---

## 3. Matriz Rápida de Stack y Decisiones

| Dominio | Herramienta Estándar | Justificación |
|---|---|---|
| **Core** | React 18 + TypeScript + Vite | Tipado estricto, reactividad moderna y tooling ultra rápido. |
| **Estilos** | Tailwind CSS + Lucide Icons | Sistema de tokens 8px, ergonomía y microinteracciones fluidas. |
| **HTTP & Caché** | Axios (interceptores) + TanStack Query v5 | Idempotencia, trazabilidad X-Request-ID y gestión de caché remota. |
| **Validación** | Zod | Validación en frontera de esquemas y respuestas de red. |
| **Sanitización** | DOMPurify | Prevención de XSS en inyecciones de contenido enriquecido. |
| **Pruebas** | Vitest + React Testing Library + MSW | TDD con cobertura $\ge 85\%$ e intercepción de red no invasiva. |

