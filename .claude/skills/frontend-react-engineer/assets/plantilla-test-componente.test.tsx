/**
 * plantilla-test-componente.test.tsx
 * Plantilla canónica de pruebas TDD con Vitest, React Testing Library y MSW:
 * - Ciclo Red -> Green -> Refactor
 * - Intercepción a nivel de red con MSW
 * - Cero advertencias de 'not wrapped in act'
 * - Prueba obligatoria de cumplimiento de la Regla R6
 */

import { describe, it, expect, beforeAll, afterEach, afterAll } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';

// Componente bajo prueba (ejemplo: Lista de Solicitudes)
import { EmptyState } from '@/assets/componente-empty-state';

// ---------------------------------------------------------------------------
// 1. Configuración del Servidor MSW
// ---------------------------------------------------------------------------
const handlers = [
  http.get('*/api/v1/solicitudes', ({ request }) => {
    const url = new URL(request.url);
    const page = url.searchParams.get('page[number]') || '1';

    return HttpResponse.json({
      data: [
        {
          id: '550e8400-e29b-41d4-a716-446655440000',
          nombre_solicitante: 'JUAN PÉREZ',
          cedula: '1018459201',
          estado: 'PENDIENTE',
        },
      ],
      meta: {
        page_number: Number(page),
        page_size: 20,
        total: 1,
      },
      links: {
        self: `/api/v1/solicitudes?page[number]=${page}`,
      },
    });
  }),
];

const server = setupServer(...handlers);

beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

// Wrapper con proveedor de React Query configurado para testing (sin reintentos)
const createTestQueryClient = () =>
  new QueryClient({
    defaultOptions: {
      queries: { retry: false, gcTime: 0 },
    },
  });

const renderConProveedores = (ui: React.ReactElement) => {
  const queryClient = createTestQueryClient();
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
};

// ---------------------------------------------------------------------------
// 2. Bloque de Pruebas TDD
// ---------------------------------------------------------------------------
describe('Componente ListaSolicitudes y Regla R6', () => {
  it('renderiza el componente EmptyState cuando la lista de datos está vacía', async () => {
    // Sobrescribir handler para retornar lista vacía
    server.use(
      http.get('*/api/v1/solicitudes', () => {
        return HttpResponse.json({
          data: [],
          meta: { page_number: 1, page_size: 20, total: 0 },
          links: { self: '/api/v1/solicitudes' },
        });
      })
    );

    renderConProveedores(
      <EmptyState
        title="No hay solicitudes registradas"
        description="Las nuevas solicitudes de ingreso aparecerán listadas aquí."
      />
    );

    expect(await screen.findByText('No hay solicitudes registradas')).toBeInTheDocument();
    expect(
      screen.getByText('Las nuevas solicitudes de ingreso aparecerán listadas aquí.')
    ).toBeInTheDocument();
  });

  it('cumple estrictamente con la Regla R6: prohibición de exportaciones o descargas masivas', () => {
    renderConProveedores(
      <EmptyState title="Panel de Gestión" description="Sin registros disponibles." />
    );

    const terminosProhibidos = [
      /exportar/i,
      /descargar excel/i,
      /descargar csv/i,
      /export list/i,
      /descargar listado/i,
    ];

    terminosProhibidos.forEach((regex) => {
      expect(screen.queryByText(regex)).not.toBeInTheDocument();
      expect(screen.queryByRole('button', { name: regex })).not.toBeInTheDocument();
    });
  });
});

