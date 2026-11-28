import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { PaginaSarlaft, rangoDelMes } from "../features/sarlaft/PaginaSarlaft";
import { ApiError } from "../services/apiClient";
import { renderizar, YO_ADMIN } from "./utilidades";

const api = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() }));
vi.mock("../services/apiClient", async (original) => ({
  ...(await original<typeof import("../services/apiClient")>()),
  apiClient: api,
}));
vi.mock("../app/sesion", () => ({
  useSesion: () => ({ usuario: YO_ADMIN, estado: "autenticado", puede: (p: string) => YO_ADMIN.permisos.includes(p) }),
}));

const REVISION = {
  total: 3,
  completos: 2,
  incompletos: [{ nip: "444", nombre: "SIN SARLAFT", faltantes: ["tipo_documento", "nombres"] }],
};

const crearUrl = vi.fn(() => "blob:planilla");
const liberarUrl = vi.fn();

beforeEach(() => {
  for (const f of Object.values(api)) f.mockReset();
  Object.assign(URL, { createObjectURL: crearUrl, revokeObjectURL: liberarUrl });
  crearUrl.mockClear();
  liberarUrl.mockClear();
});
afterEach(() => vi.restoreAllMocks());

describe("rango del mes", () => {
  it.each([
    ["2026-11", { desde: "2026-11-01", hasta: "2026-11-30" }],
    ["2028-02", { desde: "2028-02-01", hasta: "2028-02-29" }],
    ["2026-12", { desde: "2026-12-01", hasta: "2026-12-31" }],
  ])("%s", (mes, rango) => {
    expect(rangoDelMes(mes)).toEqual(rango);
  });
});

describe("Exportar SARLAFT", () => {
  it("revisa el mes, lista los incompletos y exporta la planilla", async () => {
    api.get.mockImplementation(async (ruta: string) => {
      if (ruta === "/contactos/sarlaft/revision") return { data: REVISION };
      if (ruta === "/contactos/sarlaft/exportar") return { data: new Blob(["xlsx"]), headers: { "x-sarlaft-excluidos": "1" } };
      throw new Error(ruta);
    });
    const clic = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);
    renderizar(<PaginaSarlaft />);
    expect(screen.getByRole("heading", { level: 1, name: "Exportar SARLAFT" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Exportar SARLAFT" })).toBeDisabled();

    const mes = screen.getByLabelText("Mes");
    await userEvent.clear(mes);
    await userEvent.type(mes, "2026-11");
    await userEvent.click(screen.getByRole("button", { name: "Revisar" }));
    await waitFor(() =>
      expect(api.get).toHaveBeenCalledWith("/contactos/sarlaft/revision", expect.objectContaining({ params: { desde: "2026-11-01", hasta: "2026-11-30" } })),
    );
    const resumen = await screen.findByRole("status");
    expect(resumen).toHaveTextContent("3 personas con RTM en el período");
    expect(resumen).toHaveTextContent("2 con el SARLAFT completo");
    const tabla = screen.getByRole("table", { name: "Contactos con el SARLAFT incompleto" });
    expect(within(tabla).getByRole("link", { name: "SIN SARLAFT" })).toHaveAttribute("href", "/contactos/444");
    expect(within(tabla).getByText("Tipo de documento, Nombres")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Exportar SARLAFT" }));
    const confirmar = screen.getByRole("dialog", { name: "Exportar con contactos incompletos" });
    expect(confirmar).toHaveTextContent("1 contacto con el SARLAFT incompleto no se incluirá");
    await userEvent.click(within(confirmar).getByRole("button", { name: "Exportar de todos modos" }));
    await waitFor(() =>
      expect(api.get).toHaveBeenCalledWith(
        "/contactos/sarlaft/exportar",
        expect.objectContaining({ params: { desde: "2026-11-01", hasta: "2026-11-30" }, responseType: "blob" }),
      ),
    );
    await waitFor(() => expect(clic).toHaveBeenCalledOnce());
    const enlace = clic.mock.instances[0] as unknown as HTMLAnchorElement;
    expect(enlace.download).toBe("SARLAFT_2026-11-01_2026-11-30.xlsx");
    expect(enlace.href).toBe("blob:planilla");
    expect(liberarUrl).toHaveBeenCalledWith("blob:planilla");
  });

  it("por rango de fechas y sin incompletos exporta sin confirmar", async () => {
    api.get.mockImplementation(async (ruta: string) =>
      ruta === "/contactos/sarlaft/revision" ? { data: { total: 2, completos: 2, incompletos: [] } } : { data: new Blob(["x"]), headers: {} },
    );
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);
    renderizar(<PaginaSarlaft />);
    await userEvent.click(screen.getByRole("radio", { name: "Rango de fechas" }));
    await userEvent.type(screen.getByLabelText("Desde"), "2026-11-10");
    await userEvent.type(screen.getByLabelText("Hasta"), "2026-11-20");
    await userEvent.click(screen.getByRole("button", { name: "Revisar" }));
    expect(await screen.findByText("Todos los contactos del período tienen el SARLAFT completo.")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Exportar SARLAFT" }));
    await waitFor(() =>
      expect(api.get).toHaveBeenCalledWith("/contactos/sarlaft/exportar", expect.objectContaining({ params: { desde: "2026-11-10", hasta: "2026-11-20" } })),
    );
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("cambiar el período obliga a revisar de nuevo", async () => {
    api.get.mockResolvedValue({ data: { total: 0, completos: 0, incompletos: [] } });
    renderizar(<PaginaSarlaft />);
    await userEvent.click(screen.getByRole("button", { name: "Revisar" }));
    await screen.findByRole("status");
    expect(screen.getByRole("button", { name: "Exportar SARLAFT" })).toBeDisabled();
    expect(screen.getByRole("status")).toHaveTextContent("No hay RTM en el período");
    await userEvent.type(screen.getByLabelText("Mes"), "{backspace}");
    expect(screen.queryByRole("status")).toBeNull();
  });

  it("muestra el error del servidor", async () => {
    api.get.mockRejectedValue(
      new ApiError({ type: "x", title: "Datos inválidos", status: 422, detail: "Revise los campos marcados.", errors: { hasta: ["El período no puede pasar de un año."] } }),
    );
    renderizar(<PaginaSarlaft />);
    await userEvent.click(screen.getByRole("radio", { name: "Rango de fechas" }));
    await userEvent.type(screen.getByLabelText("Desde"), "2025-01-01");
    await userEvent.type(screen.getByLabelText("Hasta"), "2026-11-30");
    await userEvent.click(screen.getByRole("button", { name: "Revisar" }));
    expect(await screen.findByText("El período no puede pasar de un año.")).toBeInTheDocument();
  });
});
