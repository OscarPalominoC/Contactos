# Transposición de Patrones Django / Jinja / HTMX a React + TypeScript

Este documento recopila las equivalencias arquitectónicas y la guía de implementación para trasladar los patrones de diseño consolidados en **Django / Jinja2 / HTMX** al ecosistema **React 18 + TypeScript + Vite** de SOPROTECO.

---

## 1. Matriz de Equivalencias Arquitectónicas

| Concepto en Django / Jinja / HTMX | Equivalente Directo en React + TypeScript | Propósito y Ventaja Arquitectónica |
|---|---|---|
| **Herencia de Plantillas (3 niveles)**<br>`base.html` $\rightarrow$ `section.html` $\rightarrow$ `page.html` | **Layouts Anidados con React Router (`<Outlet />`)**<br>`RootLayout` $\rightarrow$ `DashboardLayout` $\rightarrow$ `ViewPage` | Mantiene el esqueleto HTML, barras de navegación y pie de página compartidos sin re-renderizar todo el árbol. |
| **Bloques de Plantilla**<br>`{% block content %}`, `{% block title %}` | **Children Props & Portals / Document Title Hooks**<br>`props.children`, `useDocumentTitle()`, React Portal | Inyección de contenido dinámico en ranuras específicas del contenedor padre. |
| **Inclusión aislada de componentes**<br>`{% include "comp/_button.html" with ... only %}` | **Componentes Funcionales Fuertemente Tipados**<br>`<Button variant="primary" text="..." />` | Props aisladas con interfaces TypeScript (`interface ButtonProps`), evitando herencia accidental de contexto. |
| **Parciales dinámicos**<br>`_list.html`, `_card.html` (prefijo `_`) | **Subcomponentes Atómicos / Memoizados**<br>`QuestionCard.tsx`, `ResponseListItem.tsx` | Fragmentos modulares enfocados en una sola responsabilidad visual. |
| **Custom Filters de Jinja**<br>`{{ user.nombre \| formato_nombre }}`<br>`{{ valor \| moneda_cop }}` | **Módulo de Utilidades Puras de Formato**<br>`src/common/formatters/`<br>`formatCOP(val)`, `formatCedula(cc)` | Funciones puras e inmutables que formatean valores para la vista sin alterar el dato crudo subyacente. |
| **HTMX `hx-indicator`**<br>Spinner visual durante peticiones | **Estados de Carga Reactivos**<br>`isLoading`, `isPending` (TanStack Query / Axios) + Skeletons | Los usuarios nunca deben dudar de si una acción está en progreso. |
| **HTMX `hx-disabled-elt="this"`**<br>Bloqueo de botón mientras envía | **`disabled={isSubmitting}` en Botones de Envío** | Previene doble clic, duplicidad de envíos y desincronizaciones de red. |
| **HTMX Eventos `HX-Trigger`**<br>Disparar eventos personalizados tras respuesta | **Invalidación de Caché en TanStack Query / CustomEvents**<br>`queryClient.invalidateQueries(['solicitudes'])` | Actualiza partes no adyacentes de la interfaz cuando un recurso cambia. |
| **Cláusula `{% empty %}` en bucles** | **Renderizado Condicional de `EmptyState`**<br>`items.length === 0 ? <EmptyState /> : ...` | Manejo explícito y amigable de listas vacías o sin resultados de búsqueda. |
| **Validaciones `clean_<field>` y `clean()`** | **Validación de Esquemas con Zod / React Hook Form** | Validar a nivel de campo (formato) y cross-field (coherencia entre múltiples campos) antes del submit. |
| **Módulo Central de Formatos (`formatos/`)** | **`src/common/formatters/formatters-colombia.ts`** | Centralización de formatos para Bogotá/Colombia: Cédula, Teléfono E.164, Fecha `dd/mm/aaaa`. |

---

## 2. Implementación de la Herencia de 3 Niveles en React Router

```tsx
// 1. Root Layout (Equivale a base.html)
export const RootLayout: React.FC = () => {
  return (
    <div className="min-h-screen bg-neutral-50 flex flex-col font-sans">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 p-6">
          <Outlet /> {/* Inyección del nivel 2 */}
        </main>
      </div>
    </div>
  );
};

// 2. Section Layout (Equivale a section.html)
export const SolicitudesSectionLayout: React.FC = () => {
  return (
    <div className="space-y-6">
      <SectionTabsHeader />
      <div className="bg-white p-6 rounded-xl shadow-sm border border-neutral-100">
        <Outlet /> {/* Inyección del nivel 3 (Page) */}
      </div>
    </div>
  );
};
```

---

## 3. Desacoplamiento de Validaciones Estilo Django (`clean()`) con Zod

En Django, las validaciones de campo se diferencian de las validaciones cruzadas. Con Zod, se logra la misma separación limpia:

```typescript
import { z } from 'zod';

export const SolicitudFormSchema = z
  .object({
    // Validaciones a nivel de campo (clean_<field>)
    nombres: z.string().min(3, 'Los nombres deben tener al menos 3 caracteres.'),
    cedula: z.string().regex(/^\d{6,12}$/, 'La cédula debe contener entre 6 y 12 dígitos.'),
    recibio_induccion: z.boolean(),
    fecha_induccion: z.string().optional(),
  })
  .refine(
    // Validación cruzada multi-campo (clean())
    (data) => !data.recibio_induccion || Boolean(data.fecha_induccion),
    {
      message: 'Si indicó que recibió inducción, debe especificar la fecha.',
      path: ['fecha_induccion'], // Asocia el error al campo específico en la UI
    }
  );
```

---

## 4. Resumen de Reglas de Oro

1. **JSX Declarativo:** Cero lógica pesada dentro del JSX. Cálculos, transformaciones y llamadas HTTP viven en utilidades o hooks.
2. **Componentes Atómicos:** Nombres descriptivos y reutilizables (`EmptyState`, `DefensiveButton`, `SolicitudCard`).
3. **Formatos Colombianos Centralizados:** Usar siempre las funciones puras de `formatters-colombia.ts`.
4. **Listas con Estado Vacío Obligatorio:** Toda tabla o lista debe contemplar su componente `EmptyState`.

