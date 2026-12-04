import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { PaginaDetalleMoto } from "../features/motos/PaginaMotos";
import { ApiError } from "../services/apiClient";
import { hoyBogota } from "../utils/formatters";
import { paginado, renderizar } from "./utilidades";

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
const MOTO = {
  placa: "ABC12D",
  tipo_vehiculo: "motocicleta",
  marca: "HONDA",
  modelo: "2024",
  linea: "XR 190L",
  cilindraje: 190,
  nip_contacto: "",
  nro_soat: "",
  fecha_soat: null,
  fecha_venc_soat: null,
  nro_certificado: "",
  fecha_rtmg: null,
  fecha_venc_rtmg: null,
  ...AUD,
};
const REVISION = {
  id: 1,
  certificado: "RTM-1",
  placa: "ABC12D",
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
};
const SOAT = {
  soat: "999-MUNDIAL",
  placa: "ABC12D",
  aseguradora: "MUNDIAL",
  fecha_soat: "2026-10-01",
  fecha_venc_soat: "2027-10-01",
  estado: "VIGENTE",
  estado_actual: "VIGENTE",
  usuario: "",
  fecha_registro: null,
  ...AUD,
};
const LLAMADA = { id: "ABC12D.2027-11-28", fecha: "2027-11-28", placa: "ABC12D", motivo_llamada: "RTM", estado: "realizada", estado_nombre: "Realizada", num_llamadas: 1, observacion: "", usuario: "", intentos: "", ...AUD };

const PERMISO_RTM = "llamadas.add_llamadartm";
const PERMISO_SOAT = "llamadas.add_llamadasoat";

function responder(datos: { revisiones?: unknown[]; soats?: unknown[] } = {}) {
  const mapa: Record<string, unknown> = {
    "/motos/ABC12D": MOTO,
    "/revisiones": paginado(datos.revisiones ?? [REVISION]),
    "/soats": paginado(datos.soats ?? [SOAT]),
  };
  api.get.mockImplementation(async (ruta: string) => {
    const clave = Object.keys(mapa)
      .sort((a, b) => b.length - a.length)
      .find((k) => ruta.startsWith(k));
    return { data: clave === undefined ? paginado([]) : mapa[clave] };
  });
}

function pintar() {
  return renderizar(
    <Routes>
      <Route path="/motos/:placa" element={<PaginaDetalleMoto />} />
    </Routes>,
    { ruta: "/motos/ABC12D" },
  );
}

async function abrirDialogo() {
  await userEvent.click(await screen.findByRole("button", { name: "Registrar llamada" }));
  return screen.getByRole("dialog", { name: "Registrar llamada" });
}

const opcionesMotivo = (dialogo: HTMLElement) =>
  within(within(dialogo).getByLabelText(/Motivo/)).getAllByRole("option").map((o) => o.textContent);

const clave = (llamada: number) => (api.post.mock.calls[llamada]?.[2] as { headers: Record<string, string> }).headers["Idempotency-Key"];

beforeEach(() => {
  for (const f of Object.values(api)) f.mockReset();
  sesion.permisos = [PERMISO_RTM, PERMISO_SOAT];
});

describe("Registrar llamada desde la moto", () => {
  it("el botón exige permiso de llamadas de RTM o de SOAT", async () => {
    sesion.permisos = [];
    responder();
    pintar();
    await screen.findByRole("heading", { name: "Moto ABC12D" });
    expect(screen.queryByRole("button", { name: "Registrar llamada" })).not.toBeInTheDocument();
  });

  it("el motivo ofrece solo lo permitido", async () => {
    sesion.permisos = [PERMISO_SOAT];
    responder();
    pintar();
    expect(opcionesMotivo(await abrirDialogo())).toEqual(["SOAT"]);
  });

  it("con los dos permisos ofrece RTM, SOAT y Ambos", async () => {
    responder();
    pintar();
    expect(opcionesMotivo(await abrirDialogo())).toEqual(["RTM", "SOAT", "Ambos"]);
  });

  it("motivo RTM: un solo POST a llamadas-rtm con el vencimiento de la RTM vigente", async () => {
    responder();
    api.post.mockResolvedValueOnce({ data: LLAMADA });
    pintar();
    const dialogo = await abrirDialogo();
    await userEvent.selectOptions(within(dialogo).getByLabelText(/Motivo/), "RTM");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
    expect(api.post.mock.calls[0]?.[0]).toBe("/llamadas-rtm");
    expect(api.post.mock.calls[0]?.[1]).toMatchObject({ placa: "ABC12D", fecha: "2027-11-28", estado: "realizada" });
    expect(clave(0)).toBeTruthy();
    await waitFor(() => expect(screen.queryByRole("dialog", { name: "Registrar llamada" })).not.toBeInTheDocument());
  });

  it("sin RTM vigente usa la fecha de hoy", async () => {
    responder({ revisiones: [{ ...REVISION, estado_actual: "VENCIDO" }] });
    api.post.mockResolvedValueOnce({ data: LLAMADA });
    pintar();
    const dialogo = await abrirDialogo();
    await userEvent.selectOptions(within(dialogo).getByLabelText(/Motivo/), "RTM");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
    expect(api.post.mock.calls[0]?.[1]).toMatchObject({ fecha: hoyBogota() });
  });

  it("motivo Ambos: dos POST con claves distintas; si el segundo falla, reintenta solo ese", async () => {
    responder();
    api.post
      .mockResolvedValueOnce({ data: LLAMADA })
      .mockRejectedValueOnce(new ApiError({ type: "x", title: "Error", status: 500, detail: "Falla del servidor" }))
      .mockResolvedValueOnce({ data: { ...LLAMADA, id: "ABC12D.2027-10-01", fecha: "2027-10-01" } });
    pintar();
    const dialogo = await abrirDialogo();
    await userEvent.selectOptions(within(dialogo).getByLabelText(/Motivo/), "Ambos");
    expect(within(dialogo).getByText(/Fecha objetivo de la RTM/)).toBeInTheDocument();
    expect(within(dialogo).getByText(/Fecha objetivo del SOAT/)).toBeInTheDocument();
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));

    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(2));
    expect(api.post.mock.calls[0]?.[0]).toBe("/llamadas-rtm");
    expect(api.post.mock.calls[1]?.[0]).toBe("/llamadas-soat");
    expect(api.post.mock.calls[1]?.[1]).toMatchObject({ placa: "ABC12D", fecha: "2027-10-01" });
    expect(clave(0)).not.toBe(clave(1));
    expect(await within(dialogo).findByText(/RTM: guardada/)).toBeInTheDocument();
    expect(within(dialogo).getByText(/SOAT: no se guardó/)).toBeInTheDocument();

    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(3));
    expect(api.post.mock.calls[2]?.[0]).toBe("/llamadas-soat");
    expect(clave(2)).toBe(clave(1));
    await waitFor(() => expect(screen.queryByRole("dialog", { name: "Registrar llamada" })).not.toBeInTheDocument());
  });

  it("Ambos con vencimientos del mismo día: el 409 del segundo canal cuenta como ya registrada y el diálogo se cierra", async () => {
    responder({ soats: [{ ...SOAT, fecha_venc_soat: "2027-11-28" }] });
    api.post
      .mockResolvedValueOnce({ data: LLAMADA })
      .mockRejectedValueOnce(new ApiError({ type: "x", title: "Conflicto", status: 409, detail: "Ya existe la llamada de esa placa y fecha objetivo." }));
    pintar();
    const dialogo = await abrirDialogo();
    await userEvent.selectOptions(within(dialogo).getByLabelText(/Motivo/), "Ambos");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(2));
    expect(api.post.mock.calls[1]?.[0]).toBe("/llamadas-soat");
    await waitFor(() => expect(screen.queryByRole("dialog", { name: "Registrar llamada" })).not.toBeInTheDocument());
    expect(api.post).toHaveBeenCalledTimes(2);
  });

  it("un 409 con el otro canal fallido deja «ya estaba registrada» y solo reintenta el fallido", async () => {
    responder({ soats: [{ ...SOAT, fecha_venc_soat: "2027-11-28" }] });
    api.post
      .mockRejectedValueOnce(new ApiError({ type: "x", title: "Error", status: 500, detail: "Falla" }))
      .mockRejectedValueOnce(new ApiError({ type: "x", title: "Conflicto", status: 409, detail: "Ya existe" }))
      .mockResolvedValueOnce({ data: LLAMADA });
    pintar();
    const dialogo = await abrirDialogo();
    await userEvent.selectOptions(within(dialogo).getByLabelText(/Motivo/), "Ambos");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    expect(await within(dialogo).findByText("SOAT: ya estaba registrada.")).toBeInTheDocument();
    expect(within(dialogo).getByText(/RTM: no se guardó/)).toBeInTheDocument();
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(3));
    expect(api.post.mock.calls[2]?.[0]).toBe("/llamadas-rtm");
  });
});
