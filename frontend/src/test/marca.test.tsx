import { screen } from "@testing-library/react";
import { Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { aplicarMarca, empresaConfigurada, marcaActual } from "../app/marca";
import { PaginaLogin } from "../features/auth/PaginaLogin";
import { AppLayout } from "../layouts/Layouts";
import { renderizar, YO_ADMIN } from "./utilidades";

vi.mock("../app/sesion", () => ({
  useSesion: () => ({
    usuario: YO_ADMIN,
    estado: "anonimo",
    iniciar: vi.fn(),
    cerrar: vi.fn(),
    recargar: vi.fn(),
    cambiarClave: vi.fn(),
    puede: () => false,
  }),
}));

function configurar(empresa?: string) {
  window.__CHECK_CONFIG__ = empresa === undefined ? undefined : { empresa };
}

afterEach(() => {
  configurar(undefined);
  document.documentElement.removeAttribute("data-empresa");
  document.head.innerHTML = "";
});

describe("empresa configurada", () => {
  it("sin configuración es Check Motos", () => {
    expect(empresaConfigurada()).toBe("check_motos");
    expect(marcaActual().nombre).toBe("CDA Check Motos");
  });

  it("lee la empresa de config.js (la escribe el contenedor según EMPRESA)", () => {
    configurar("motoestetica");
    expect(empresaConfigurada()).toBe("motoestetica");
    expect(marcaActual()).toMatchObject({ nombre: "CDA Motoestética", nombreCorto: "MOTOESTÉTICA" });
  });

  it("un valor desconocido vuelve a Check Motos", () => {
    configurar("otra");
    expect(empresaConfigurada()).toBe("check_motos");
  });
});

describe("aplicarMarca", () => {
  it("marca el documento, cambia el favicon y la descripción", () => {
    document.head.innerHTML =
      '<link rel="icon" href="/contactos/marcas/check_motos/favicon.svg" /><meta name="description" content="x" />';
    configurar("motoestetica");
    aplicarMarca();
    expect(document.documentElement.dataset.empresa).toBe("motoestetica");
    expect(document.querySelector('link[rel="icon"]')?.getAttribute("href")).toMatch(/marcas\/motoestetica\/favicon\.svg$/);
    expect(document.querySelector('meta[name="description"]')?.getAttribute("content")).toContain("CDA Motoestética");
  });

  it("sin favicon ni descripción en el documento no falla", () => {
    aplicarMarca();
    expect(document.documentElement.dataset.empresa).toBe("check_motos");
  });
});

function conLayout() {
  return renderizar(
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<p>Contenido</p>} />
      </Route>
    </Routes>,
  );
}

describe("nombre y logo según la empresa", () => {
  it.each([
    ["check_motos", "CHECK MOTOS"],
    ["motoestetica", "MOTOESTÉTICA"],
  ])("la barra de %s muestra su nombre y su logo", (empresa, nombre) => {
    configurar(empresa);
    const { container } = conLayout();
    const banner = screen.getByRole("banner");
    expect(banner).toHaveTextContent(nombre);
    const logo = container.querySelector("header img") as HTMLImageElement;
    expect(logo.getAttribute("src")).toMatch(new RegExp(`marcas/${empresa}/logo\\.png$`));
  });

  it.each([
    ["check_motos", "CDA Check Motos"],
    ["motoestetica", "CDA Motoestética"],
  ])("el inicio de sesión de %s muestra su nombre, logo y aviso de privacidad", (empresa, nombre) => {
    configurar(empresa);
    const { container } = renderizar(<PaginaLogin />, { ruta: "/login" });
    expect(screen.getByRole("heading", { name: "Check Contactos" })).toBeInTheDocument();
    expect(screen.getByText(nombre)).toBeInTheDocument();
    expect(screen.getByText(new RegExp(`clientes de ${nombre} únicamente`))).toBeInTheDocument();
    expect(container.querySelector("img")?.getAttribute("src")).toMatch(new RegExp(`marcas/${empresa}/favicon\\.svg$`));
  });
});
