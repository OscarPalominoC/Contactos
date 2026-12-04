import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { DialogoReingreso } from "../features/revisiones/DialogoReingreso";
import { ApiError } from "../services/apiClient";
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
});

describe("Diálogo de reingreso", () => {
  it("dice hasta qué día puede volver", () => {
    renderizar(<DialogoReingreso revision={RECHAZADA} alCerrar={() => undefined} />);
    expect(screen.getByText(/hasta el 15\/12\/2026/)).toBeInTheDocument();
  });

  it("aprobó: exige certificado y envía fecha, vencimiento y RUNT", async () => {
    api.post.mockResolvedValueOnce({ data: { ...RECHAZADA, resultado: "APROBADA", certificado: "C-9" } });
    renderizar(<DialogoReingreso revision={RECHAZADA} alCerrar={() => undefined} />);
    const dialogo = screen.getByRole("dialog");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Registrar reingreso" }));
    expect(await within(dialogo).findByText("Escriba el número de certificado.")).toBeInTheDocument();
    expect(api.post).not.toHaveBeenCalled();

    await userEvent.type(within(dialogo).getByLabelText(/Número de certificado/), "c-9");
    await userEvent.type(within(dialogo).getByLabelText(/Certificado RUNT/), "R1");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Registrar reingreso" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
    expect(api.post.mock.calls[0]?.[0]).toBe("/revisiones/7/reingreso");
    const cuerpo = api.post.mock.calls[0]?.[1] as Record<string, unknown>;
    expect(cuerpo.resultado).toBe("APROBADA");
    expect(cuerpo.certificado).toBe("c-9");
    expect(cuerpo.nro_certificado_runt).toBe("R1");
    expect(cuerpo.fecha_reingreso).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  });

  it("no aprobó: solo pide la fecha y no envía certificado", async () => {
    api.post.mockResolvedValueOnce({ data: RECHAZADA });
    renderizar(<DialogoReingreso revision={RECHAZADA} alCerrar={() => undefined} />);
    const dialogo = screen.getByRole("dialog");
    await userEvent.click(within(dialogo).getByRole("radio", { name: "No" }));
    expect(within(dialogo).queryByLabelText(/Número de certificado/)).not.toBeInTheDocument();
    await userEvent.click(within(dialogo).getByRole("button", { name: "Registrar reingreso" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
    const cuerpo = api.post.mock.calls[0]?.[1] as Record<string, unknown>;
    expect(cuerpo.resultado).toBe("RECHAZADA");
    expect(cuerpo).not.toHaveProperty("certificado");
  });

  it("un 409 se muestra como alerta con el detalle del servidor", async () => {
    api.post.mockRejectedValueOnce(
      new ApiError({ type: "x", title: "Conflicto", status: 409, detail: "Pasaron más de 15 días desde el rechazo: registre una RTM nueva." }),
    );
    renderizar(<DialogoReingreso revision={RECHAZADA} alCerrar={() => undefined} />);
    const dialogo = screen.getByRole("dialog");
    await userEvent.click(within(dialogo).getByRole("radio", { name: "No" }));
    await userEvent.click(within(dialogo).getByRole("button", { name: "Registrar reingreso" }));
    expect(await within(dialogo).findByRole("alert")).toHaveTextContent("Pasaron más de 15 días desde el rechazo");
  });
});
