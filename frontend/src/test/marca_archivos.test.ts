import { describe, expect, it } from "vitest";

import { MARCAS } from "../app/marca";

// Se leen los archivos con fs de Node (Vitest corre desde frontend/ con `css: false`).
declare function require(modulo: "node:fs"): {
  readFileSync: (ruta: string, codificacion: "utf-8") => string;
  existsSync: (ruta: string) => boolean;
};
const { readFileSync, existsSync } = require("node:fs");
const css = readFileSync("src/styles/index.css", "utf-8");
const html = readFileSync("index.html", "utf-8");

const ARCHIVOS = ["logo.png", "favicon.svg", "favicon.ico", "favicon.png", "fondo_app_claro.webp", "fondo_app_oscuro.webp"];

describe("archivos de cada marca", () => {
  it.each(Object.keys(MARCAS))("%s tiene logo, favicons y fondos en public/marcas", (empresa) => {
    for (const archivo of ARCHIVOS) expect(existsSync(`public/marcas/${empresa}/${archivo}`), archivo).toBe(true);
  });

  it("cada empresa define sus fondos claro y oscuro en el CSS", () => {
    expect(css).toMatch(/:root\s*\{[^}]*--fondo-claro:\s*url\("\/marcas\/check_motos\/fondo_app_claro\.webp"\)/);
    expect(css).toMatch(/:root\s*\{[^}]*--fondo-oscuro:\s*url\("\/marcas\/check_motos\/fondo_app_oscuro\.webp"\)/);
    const moto = css.match(/\[data-empresa="motoestetica"\]\s*\{([^}]*)\}/)?.[1] ?? "";
    expect(moto).toContain('--fondo-claro: url("/marcas/motoestetica/fondo_app_claro.webp")');
    expect(moto).toContain('--fondo-oscuro: url("/marcas/motoestetica/fondo_app_oscuro.webp")');
    expect(css).toMatch(/\.dark\s*\{[^}]*--fondo-app:\s*var\(--fondo-oscuro\)/);
  });

  it("index.html carga config.js antes de la aplicación y usa el favicon de Check Motos por defecto", () => {
    const config = html.indexOf('src="/contactos/config.js"');
    expect(config).toBeGreaterThan(-1);
    expect(config).toBeLessThan(html.indexOf('type="module"'));
    expect(html).toContain('href="/contactos/marcas/check_motos/favicon.svg"');
  });

  it("config.js por defecto es Check Motos (en Docker lo reescribe el contenedor)", () => {
    expect(readFileSync("public/config.js", "utf-8")).toMatch(/window\.__CHECK_CONFIG__\s*=\s*\{\s*empresa:\s*"check_motos"\s*\}/);
  });
});
