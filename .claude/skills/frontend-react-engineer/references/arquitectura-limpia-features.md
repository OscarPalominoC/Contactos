# Arquitectura Limpia y Estructura por Funcionalidades (*Feature-Based*) en React 18

Este documento establece el estándar arquitectónico para aplicaciones frontend modernas en React 18 + TypeScript, desacoplando la lógica de negocio, la capa de presentación y la infraestructura.

---

## 1. Organización Vertical por Funcionalidades (*Feature-Sliced*)

En lugar de agrupar archivos por tipo técnico (`components/`, `hooks/`, `services/`), el código se organiza en rebanadas verticales (*vertical slices*) centradas en el dominio del negocio:

```text
src/
├── app/                          # Configuración y cableado global de la aplicación
│   ├── providers/                # QueryClientProvider, AuthProvider, ThemeProvider
│   ├── router/                   # Configuración de rutas (React Router DOM v6)
│   └── store/                    # Store global del cliente (Zustand)
│
├── common/                       # Componentes y utilidades transversales compartidas
│   ├── components/               # Primitivas UI del sistema de diseño (Button, Modal, Input)
│   ├── formatters/               # Formateadores puros inmutables (Cédula, COP, Fechas)
│   ├── hooks/                    # Hooks transversales (useDebounce, useMediaQuery)
│   └── types/                    # Tipos globales y definiciones utilitarias
│
├── features/                     # Funcionalidades del negocio (Vertical Slices)
│   ├── auth/                     # Módulo de Autenticación y Sesión
│   └── solicitudes/              # Módulo de Solicitudes (CRUD de negocio)
│       ├── api/                  # Infraestructura: llamadas HTTP y handlers de MSW
│       │   ├── solicitudesApi.ts
│       │   └── solicitudesHandlers.ts
│       ├── model/                # Dominio: entidades TypeScript y esquemas Zod
│       │   ├── solicitud.types.ts
│       │   └── solicitud.schema.ts
│       ├── service/              # Aplicación: casos de uso y hooks de TanStack Query
│       │   ├── useCrearSolicitud.ts
│       │   └── useSolicitudesList.ts
│       ├── components/           # Presentación: componentes específicos de la feature
│       │   ├── SolicitudCard.tsx
│       │   ├── SolicitudForm.tsx
│       │   └── SolicitudTable.tsx
│       └── index.ts              # API pública de la feature (exports controlados)
│
├── test/                         # Utilidades globales de testing y servidor MSW
│   ├── setup.ts
│   └── server.ts
├── App.tsx
└── main.tsx
```

---

## 2. Las 4 Capas de Clean Architecture en React

```mermaid
flowchart TD
    UI[1. Capa de Presentación: Componentes React y JSX] --> App[2. Capa de Aplicación: Hooks y Casos de Uso]
    App --> Domain[3. Capa de Dominio: Tipos e Invariantes Zod]
    App --> Infra[4. Capa de Infraestructura: Cliente Axios y API REST]
    Infra -.-> Domain
```

1. **Capa de Dominio (`model/`):**
   - Tipos TypeScript puros y esquemas de validación con **Zod**.
   - Cero dependencias de React, hooks o librerías de UI.
2. **Capa de Aplicación (`service/`):**
   - Orquesta la interacción entre el dominio y la infraestructura.
   - Encapsula consultas y mutaciones con **TanStack Query** (`useQuery`, `useMutation`).
   - Centraliza el estado del servidor y la lógica de reintento o invalidación de caché.
3. **Capa de Infraestructura (`api/`):**
   - Gestiona la comunicación externa (cliente Axios, WebSockets, LocalStorage).
   - Define interceptores, cabeceras (`Idempotency-Key`, `X-Request-ID`) y conversión de errores RFC 7807.
4. **Capa de Presentación (`components/`):**
   - Componentes React declarativos y limpios.
   - Prohibido realizar llamadas `fetch` o `axios` directamente dentro de los componentes JSX; se consumen a través de los hooks de la capa de aplicación.

---

## 3. Estrategia de Gestión de Estado

| Tipo de Estado | Herramienta | Ejemplo |
|---|---|---|
| **Estado Remoto / Servidor** | **TanStack Query v5** | Listados paginados, detalles de entidad, mutaciones con caché e invalidación. |
| **Estado Global del Cliente** | **Zustand** | Tema activo, preferencias de usuario, panel lateral colapsado, token en memoria. |
| **Estado Local de UI** | **React `useState` / `useReducer`** | Modal abierto/cerrado, campo con foco, pestaña seleccionada. |
| **Estado de Formulario** | **React Hook Form + Zod** | Valores de campos, errores de validación sintáctica, estado `isDirty`. |

