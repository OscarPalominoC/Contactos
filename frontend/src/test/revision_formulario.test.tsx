import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { FormularioRevision } from "../features/revisiones/FormularioRevision";
import type { Revision } from "../services/esquemas";
import { renderizar } from "./utilidades";

const api = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() }));
vi.mock("../services/apiClient", async (original) => ({
  ...(await original<typeof import("../services/apiClient")>()),
  apiClient: api,
}));

const RECHAZADA = {
  id: 7,
  certificado: null,
  placa: "ABC12D",
  soat: "",
  fecha_soat: null,
  fecha_venc_soat: null,
  fecha_certificado: null,
  fecha_venc_certificado: null,
  nro_autodeclaracion_runt: "",
  nro_solicitud_runt: "",
  nro_certificado_runt: "",
  fecha_registro_runt: null,
  resultado: "RECHAZADA",
  fecha_revision: "2026-11-30",
  fecha_reingreso: null,
  reingreso_disponible: true,
  reingreso_hasta: "2026-12-15",
  estado: "VIGENTE",
  estado_actual: "RECHAZADA",
  usuario: "",
  fecha_registro: null,
  creado_en: null,
  actualizado_en: null,
  creado_por: "",
  actualizado_por: "",
} as unknown as Revision;

beforeEach(() => {
  for (const f of Object.values(api)) f.mockReset();
  api.get.mockRejectedValue(new Error("sin red"));
});

describe("Formulario de RTM: ¿fue aprobada?", () => {
  it("por defecto es Sí y pide el certificado", () => {
    renderizar(<FormularioRevision revision={null} placaFija="ABC12D" alCerrar={() => undefined} />);
    expect(screen.getByRole("radio", { name: "Sí" })).toBeChecked();
    expect(screen.getByLabelText(/Número de certificado/)).toBeInTheDocument();
  });

  it("con No oculta certificado, fechas del certificado y RUNT, y pide la fecha de la revisión", async () => {
    renderizar(<FormularioRevision revision={null} placaFija="ABC12D" alCerrar={() => undefined} />);
    await userEvent.click(screen.getByRole("radio", { name: "No" }));
    expect(screen.queryByLabelText(/Número de certificado/)).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/Certificado RUNT/)).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/Fecha de vencimiento/)).not.toBeInTheDocument();
    expect(screen.getByLabelText(/Fecha de la revisión/)).toBeInTheDocument();
  });

  it("envía resultado RECHAZADA sin certificado", async () => {
    api.post.mockResolvedValueOnce({ data: RECHAZADA });
    renderizar(<FormularioRevision revision={null} placaFija="ABC12D" alCerrar={() => undefined} />);
    await userEvent.click(screen.getByRole("radio", { name: "No" }));
    await userEvent.click(screen.getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
    const cuerpo = api.post.mock.calls[0]?.[1] as Record<string, unknown>;
    expect(cuerpo.resultado).toBe("RECHAZADA");
    expect(cuerpo.fecha_revision).toMatch(/^\d{4}-\d{2}-\d{2}$/);
    expect(cuerpo).not.toHaveProperty("certificado");
    expect(cuerpo).not.toHaveProperty("fecha_certificado");
  });

  it("editar una RTM rechazada no pide certificado", async () => {
    api.patch.mockResolvedValueOnce({ data: RECHAZADA });
    renderizar(<FormularioRevision revision={RECHAZADA} alCerrar={() => undefined} />);
    const dialogo = screen.getByRole("dialog");
    expect(within(dialogo).getByRole("radio", { name: "No" })).toBeChecked();
    // Aprobarla es un reingreso: editar no es el atajo.
    expect(within(dialogo).getByRole("radio", { name: "Sí" })).toBeDisabled();
    expect(within(dialogo).queryByLabelText(/Número de certificado/)).not.toBeInTheDocument();
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.patch).toHaveBeenCalledTimes(1));
    expect(api.patch.mock.calls[0]?.[0]).toBe("/revisiones/7");
    expect((api.patch.mock.calls[0]?.[1] as Record<string, unknown>).resultado).toBe("RECHAZADA");
  });

  it("una aprobada sigue exigiendo el certificado", async () => {
    renderizar(<FormularioRevision revision={null} placaFija="ABC12D" alCerrar={() => undefined} />);
    await userEvent.click(screen.getByRole("button", { name: "Guardar" }));
    expect(await screen.findByText("Escriba el número de certificado.")).toBeInTheDocument();
    expect(api.post).not.toHaveBeenCalled();
  });
});
