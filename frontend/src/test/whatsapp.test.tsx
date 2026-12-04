import { screen, within } from "@testing-library/react";
import { Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { EnlaceWhatsApp } from "../components/ui/EnlaceWhatsApp";
import { PaginaFichaContacto } from "../features/contactos/PaginaFichaContacto";
import { PaginaLlamadas } from "../features/llamadas/PaginaLlamadas";
import { CONTACTO, paginado, renderizar, YO_ADMIN } from "./utilidades";

const api = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() }));
vi.mock("../services/apiClient", async (original) => ({
  ...(await original<typeof import("../services/apiClient")>()),
  apiClient: api,
}));
vi.mock("../app/sesion", () => ({
  useSesion: () => ({ usuario: YO_ADMIN, estado: "autenticado", puede: (p: string) => YO_ADMIN.permisos.includes(p) }),
}));

const ENLACE = "https://wa.me/573001234567";
const CON_TELEFONOS = { ...CONTACTO, celular: "300 123 4567", telefono: "6076543210" };
const CELULAR_EN_TELEFONO = { ...CONTACTO, celular: "300 123 4567", telefono: "310 765 4321" };
const CUMPLE_PENDIENTE = {
  nip: CONTACTO.nip,
  nombre: CONTACTO.nombre,
  celular: "3001234567",
  telefono: "6076543210",
  dia_nac: 15,
  mes_nac: 5,
  llamada_id: null,
  estado: "sin_llamar",
  num_llamadas: 0,
  observacion: "",
};
const POR_LLAMAR = {
  placa: "ABC12D",
  fecha: "2026-11-20",
  propietario_nip: CONTACTO.nip,
  propietario_nombre: "CLIENTE DE PRUEBA",
  celular: "3001234567",
  telefono: "6076543210",
  llamada_id: null,
  rtm_y_soat_mismo_dia: false,
  estado: "sin_llamar",
  num_llamadas: 0,
  observacion: "",
};

beforeEach(() => {
  for (const f of Object.values(api)) f.mockReset();
});

function fichaDe(contacto: typeof CONTACTO) {
  api.get.mockImplementation(async () => ({
    data: { contacto, motos: [], revisiones: [], soats: [], llamadas_cumpleanos: [], llamadas_rtm: [], llamadas_soat: [] },
  }));
  renderizar(
    <Routes>
      <Route path="/contactos/:nip" element={<PaginaFichaContacto />} />
    </Routes>,
    { ruta: `/contactos/${contacto.nip}` },
  );
}

describe("EnlaceWhatsApp", () => {
  it("abre WhatsApp en otra pestaña con nombre accesible", () => {
    renderizar(<EnlaceWhatsApp celular="300 123 4567" />);
    const enlace = screen.getByRole("link", { name: "Escribir por WhatsApp al 3001234567" });
    expect(enlace).toHaveAttribute("href", ENLACE);
    expect(enlace).toHaveAttribute("target", "_blank");
    expect(enlace).toHaveAttribute("rel", "noopener noreferrer");
    expect(enlace.querySelector("svg")).toHaveAttribute("aria-hidden", "true");
  });

  it.each([["6076543210"], [""], [null]])("no muestra nada con %s", (celular) => {
    renderizar(<EnlaceWhatsApp celular={celular} />);
    expect(screen.queryByRole("link")).toBeNull();
  });
});

describe("Ficha del contacto: WhatsApp", () => {
  it("muestra el enlace junto al celular y no junto a un teléfono fijo", async () => {
    fichaDe(CON_TELEFONOS);
    await screen.findByText("3001234567");
    const celular = screen.getByText("Celular").nextElementSibling as HTMLElement;
    const telefono = screen.getByText("Teléfono").nextElementSibling as HTMLElement;
    expect(within(celular).getByRole("link", { name: "Escribir por WhatsApp al 3001234567" })).toHaveAttribute("href", ENLACE);
    expect(within(telefono).queryByRole("link")).toBeNull();
  });

  it("muestra el enlace junto al teléfono cuando es un celular válido", async () => {
    fichaDe(CELULAR_EN_TELEFONO);
    await screen.findByText("3107654321");
    const telefono = screen.getByText("Teléfono").nextElementSibling as HTMLElement;
    expect(within(telefono).getByRole("link", { name: "Escribir por WhatsApp al 3107654321" })).toHaveAttribute(
      "href",
      "https://wa.me/573107654321",
    );
  });
});

describe("Llamadas: teléfono y WhatsApp", () => {
  beforeEach(() => {
    api.get.mockImplementation(async (ruta: string) => {
      if (ruta === "/llamadas-cumpleanos/por-llamar") return { data: paginado([CUMPLE_PENDIENTE]) };
      if (ruta.endsWith("/por-llamar")) return { data: paginado([POR_LLAMAR]) };
      return { data: paginado([]) };
    });
  });

  it.each(["cumpleanos", "rtm", "soat"])("la pestaña %s tiene la columna Teléfono y WhatsApp en el celular", async (pestana) => {
    renderizar(<PaginaLlamadas />, { ruta: `/llamadas?pestana=${pestana}` });
    const tabla = await screen.findByRole("table");
    const fila = (await within(tabla).findByText("CLIENTE DE PRUEBA")).closest("tr") as HTMLElement;
    const encabezados = within(tabla).getAllByRole("columnheader").map((e) => e.textContent);
    expect(encabezados).toContain("Teléfono");
    const celdas = within(fila).getAllByRole("cell");
    const columna = encabezados.indexOf("Teléfono");
    expect(celdas[columna]).toHaveTextContent("6076543210");
    const celular = celdas[encabezados.indexOf("Celular")] as HTMLElement;
    expect(within(celular).getByRole("link", { name: "Escribir por WhatsApp al 3001234567" })).toHaveAttribute("href", ENLACE);
  });
});
