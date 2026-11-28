# Estrategia de Pruebas TDD con Vitest, Testing Library y MSW

Este documento establece la estrategia obligatoria de pruebas automatizadas para el frontend React en SOPROTECO, garantizando cobertura $\ge 85\%$, contratos de red simulados con MSW y ausencia de advertencias en consola.

---

## 1. Pirámide de Pruebas Frontend (*Testing Trophy*)

```mermaid
flowchart TD
    A["1. Pruebas de Integración con RTL + MSW"] -->|Mayor ROI: Simulan interacción del usuario y red real| B["80% del tiempo de test"]
    C["2. Pruebas Unitarias de Utilidades y Hooks"] -->|Formatters puros, reducers, cálculos| D["15% del tiempo de test"]
    E["3. Pruebas de Regla R6 y Contratos Zod"] -->|Verificación estática y sin exportación| F["5% del tiempo de test"]
```

---

## 2. Mock Service Worker (MSW) para Contratos de Red

En lugar de mockear `fetch` o `axios` directamente dentro de cada test unitario (lo cual acopla la prueba a la librería de HTTP):
- **MSW intercepta las peticiones en la capa de red del navegador/Node.**
- Las pruebas interactúan con el cliente real `apiClient`, garantizando que interceptores, cabeceras `X-Request-ID` y transformaciones RFC 7807 se ejecuten en el test.

### Configuración del Servidor MSW para Tests (`src/test/server.ts`)
```typescript
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

export const handlers = [
  http.get('*/api/v1/usuarios', ({ request }) => {
    const url = new URL(request.url);
    const page = url.searchParams.get('page[number]') || '1';
    return HttpResponse.json({
      data: [
        { id: '550e8400-e29b-41d4-a716-446655440000', name: 'Usuario Prueba', email: 'test@ejemplo.test' }
      ],
      meta: { page_number: Number(page), page_size: 20, total: 1 },
      links: { self: '/api/v1/usuarios?page[number]=1' }
    });
  }),
];

export const server = setupServer(...handlers);
```

---

## 3. Prevención de Advertencias `not wrapped in act(...)`

Las advertencias de `act()` surgen cuando un estado de React cambia después de que la aserción de la prueba ya concluyó. Para erradicarlas:
1. Usar siempre `userEvent` en lugar de `fireEvent`.
2. Emplear consultas asíncronas `findBy*` (que internamente esperan el re-renderizado):
   ```tsx
   // ❌ PROPENSO A ACT WARNING:
   fireEvent.click(button);
   expect(screen.getByText('Guardado con éxito')).toBeInTheDocument();

   // ✅ ROBUSTO Y SEGURO:
   const user = userEvent.setup();
   await user.click(button);
   expect(await screen.findByText('Guardado con éxito')).toBeInTheDocument();
   ```
3. Para operaciones basadas en temporizadores, usar `vi.useFakeTimers()` y avanzar el reloj explícitamente dentro de `act()`.

---

## 4. Prueba Obligatoria de Conformidad con la Regla R6

Toda aplicación debe incluir un test que inspeccione el router o la interfaz y verifique que ningún elemento ofrezca exportación masiva:

```typescript
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { App } from '@/App';

describe('Cumplimiento de la Regla R6 (SOPROTECO §7.1)', () => {
  it('garantiza que ninguna pantalla contiene opciones de exportación o descargas masivas', () => {
    render(<App />);
    const palabrasProhibidas = [/exportar/i, /descargar excel/i, /descargar csv/i, /export list/i];

    palabrasProhibidas.forEach((regex) => {
      expect(screen.queryByText(regex)).not.toBeInTheDocument();
      expect(screen.queryByRole('button', { name: regex })).not.toBeInTheDocument();
    });
  });
});
```

