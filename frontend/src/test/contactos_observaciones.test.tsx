import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { Route, Routes } from "react-router-dom";

import { PaginaFichaContacto } from "../features/contactos/PaginaFichaContacto";
import { CONTACTO, OPCIONES_SARLAFT, renderizar, YO_ADMIN } from "./utilidades";

const api = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() }));
vi.mock("../services/apiClient", async (original) => ({
  ...(await original<typeof import("../services/apiClient")>()),
  apiClient: api,
}));
vi.mock("../app/sesion", () => ({
  useSesion: () => ({ usuario: YO_ADMIN, estado: "autenticado", puede: (p: string) => YO_ADMIN.permisos.includes(p) }),
}));

let contactoActual: Record<string, unknown>;

beforeEach(() => {
  for (const f of Object.values(api)) f.mockReset();
  contactoActual = { ...CONTACTO, observaciones: "Prefiere llamadas en la tarde" };
  api.get.mockImplementation(async (ruta: string) => {
    if (ruta === "/contactos/sarlaft/opciones") return { data: OPCIONES_SARLAFT };
    return { data: { contacto: contactoActual, motos: [], revisiones: [], soats: [], llamadas_cumpleanos: [], llamadas_rtm: [], llamadas_soat: [] } };
  });
  api.patch.mockImplementation(async (_ruta: string, cuerpo: Record<string, unknown>) => {
    contactoActual = { ...contactoActual, ...cuerpo };
    return { data: contactoActual };
  });
});

function renderizarFicha() {
  renderizar(
    <Routes>
      <Route path="/contactos/:nip" element={<PaginaFichaContacto />} />
    </Routes>,
    { ruta: `/contactos/${CONTACTO.nip}` },
  );
}

describe("Ficha del contacto: observaciones", () => {
  it("muestra la sección entre los datos y las preferencias", async () => {
    renderizarFicha();
    const seccion = await screen.findByRole("region", { name: "Observaciones" });
    expect(seccion).toHaveTextContent("Prefiere llamadas en la tarde");
    const datos = screen.getByRole("region", { name: "Datos del contacto" });
    const preferencias = screen.getByRole("group", { name: "Preferencias de contacto" });
    expect(datos.compareDocumentPosition(seccion) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(seccion.compareDocumentPosition(preferencias) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it("edita con contador n/500 y guarda solo las observaciones", async () => {
    renderizarFicha();
    const seccion = await screen.findByRole("region", { name: "Observaciones" });
    await userEvent.click(within(seccion).getByRole("button", { name: "Editar observaciones" }));
    const area = within(seccion).getByRole("textbox", { name: "Observaciones" });
    expect(seccion).toHaveTextContent("29/500");
    await userEvent.clear(area);
    await userEvent.type(area, "Prefiere WhatsApp");
    expect(seccion).toHaveTextContent("17/500");
    await userEvent.click(within(seccion).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.patch).toHaveBeenCalled());
    expect(api.patch.mock.calls.at(-1)?.[1]).toEqual({ observaciones: "Prefiere WhatsApp" });
    await waitFor(() => expect(within(screen.getByRole("region", { name: "Observaciones" })).getByText("Prefiere WhatsApp")).toBeInTheDocument());
    expect(within(screen.getByRole("region", { name: "Observaciones" })).queryByRole("textbox")).toBeNull();
  });
});
