import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { useAccionesDocumentos } from "../features/revisiones/AccionesDocumentos";
import { ApiError } from "../services/apiClient";
import type { Revision, Soat } from "../services/esquemas";
import { renderizar } from "./utilidades";

const api = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() }));
vi.mock("../services/apiClient", async (original) => ({
  ...(await original<typeof import("../services/apiClient")>()),
  apiClient: api,
}));
const sesion = vi.hoisted(() => ({ permisos: [] as string[] }));
vi.mock("../app/sesion", () => ({
  useSesion: () => ({ usuario: { nip: "1" }, estado: "autenticado", puede: (p: string) => sesion.permisos.includes(p) }),
}));

const AUD = { creado_en: null, actualizado_en: null, creado_por: "", actualizado_por: "" };
const REVISION = {
  id: 1,
  certificado: "RTM-1",
  placa: "ABC12D",
  propietario_nip: null,
  propietario_nombre: null,
  presentante_nip: null,
  presentante_nombre: null,
  persona_sarlaft_nip: null,
  soat: "",
  fecha_soat: null,
  fecha_venc_soat: null,
  fecha_certificado: "2026-11-28",
  fecha_venc_certificado: "2027-11-28",
  nro_autodeclaracion_runt: "",
  nro_solicitud_runt: "",
  nro_certificado_runt: "",
  fecha_registro_runt: null,
  estado: "VIGENTE",
  estado_actual: "VIGENTE",
  usuario: "",
  fecha_registro: null,
  ...AUD,
} as Revision;
const SOAT = {
  soat: "999-MUNDIAL",
  placa: "ABC12D",
  propietario_nip: null,
  propietario_nombre: null,
  aseguradora: "MUNDIAL",
  fecha_soat: "2026-10-01",
  fecha_venc_soat: "2027-10-01",
  estado: "VIGENTE",
  estado_actual: "VIGENTE",
  usuario: "",
  fecha_registro: null,
  ...AUD,
} as Soat;

function Pantalla() {
  const { accionesRtm, accionesSoat, dialogos } = useAccionesDocumentos();
  return (
    <>
      {accionesRtm(REVISION)}
      {accionesSoat(SOAT)}
      {dialogos}
    </>
  );
}

beforeEach(() => {
  for (const f of Object.values(api)) f.mockReset();
  sesion.permisos = ["revisiones.change_revision", "revisiones.change_soat"];
});

describe("Corregir placa de una RTM o un SOAT", () => {
  it("sin permiso de editar no aparece la acción", () => {
    sesion.permisos = [];
    renderizar(<Pantalla />);
    expect(screen.queryByRole("button", { name: /Corregir placa/ })).not.toBeInTheDocument();
  });

  it("RTM: envía la placa a cambiar-placa y avisa si la moto anterior quedó sin registros", async () => {
    api.post.mockResolvedValueOnce({ data: { ...REVISION, placa: "XYZ98A", moto_anterior_sin_registros: true } });
    renderizar(<Pantalla />);
    await userEvent.click(screen.getByRole("button", { name: "Corregir placa de revisión RTM-1" }));
    const dialogo = screen.getByRole("dialog", { name: "Corregir placa de la RTM RTM-1" });
    await userEvent.type(within(dialogo).getByLabelText(/Placa/), "xyz98a");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Corregir placa" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
    expect(api.post.mock.calls[0]?.[0]).toBe("/revisiones/1/cambiar-placa");
    expect(api.post.mock.calls[0]?.[1]).toEqual({ placa: "XYZ98A" });
    expect(await within(dialogo).findByText("La moto ABC12D quedó sin registros.")).toBeInTheDocument();
    expect(within(dialogo).getByText("XYZ98A")).toBeInTheDocument();
  });

  it("SOAT: usa la ruta de soats y no avisa si la moto anterior conserva registros", async () => {
    api.post.mockResolvedValueOnce({ data: { ...SOAT, placa: "XYZ98A", moto_anterior_sin_registros: false } });
    renderizar(<Pantalla />);
    await userEvent.click(screen.getByRole("button", { name: "Corregir placa de SOAT 999-MUNDIAL" }));
    const dialogo = screen.getByRole("dialog", { name: "Corregir placa del SOAT 999-MUNDIAL" });
    await userEvent.type(within(dialogo).getByLabelText(/Placa/), "XYZ98A");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Corregir placa" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
    expect(api.post.mock.calls[0]?.[0]).toBe("/soats/999-MUNDIAL/cambiar-placa");
    expect(await within(dialogo).findByText("XYZ98A")).toBeInTheDocument();
    expect(within(dialogo).queryByText(/quedó sin registros/)).not.toBeInTheDocument();
  });

  it("valida la placa antes de enviar", async () => {
    renderizar(<Pantalla />);
    await userEvent.click(screen.getByRole("button", { name: "Corregir placa de revisión RTM-1" }));
    const dialogo = screen.getByRole("dialog");
    await userEvent.type(within(dialogo).getByLabelText(/Placa/), "A");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Corregir placa" }));
    expect(await within(dialogo).findByText(/placa válida/)).toBeInTheDocument();
    expect(api.post).not.toHaveBeenCalled();
  });

  it("muestra el error del servidor en el campo", async () => {
    api.post.mockRejectedValueOnce(
      new ApiError({ type: "x", title: "Error", status: 422, detail: "Datos inválidos", errors: { placa: ["La placa nueva es igual a la actual."] } }),
    );
    renderizar(<Pantalla />);
    await userEvent.click(screen.getByRole("button", { name: "Corregir placa de revisión RTM-1" }));
    const dialogo = screen.getByRole("dialog");
    await userEvent.type(within(dialogo).getByLabelText(/Placa/), "ABC12D");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Corregir placa" }));
    expect(await within(dialogo).findByText("La placa nueva es igual a la actual.")).toBeInTheDocument();
  });
});
