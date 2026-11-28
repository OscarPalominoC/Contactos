import { describe, expect, it } from "vitest";

// Vitest corre con `css: false` (los imports de CSS llegan vacíos): se lee el archivo con fs de Node.
// Vitest se ejecuta desde frontend/, así que la ruta es relativa a esa carpeta.
declare function require(modulo: "node:fs"): { readFileSync: (ruta: string, codificacion: "utf-8") => string };
const { readFileSync } = require("node:fs");
const css = readFileSync("src/styles/index.css", "utf-8");

describe("hoja de estilos glassmorphism", () => {
  it("declara -webkit-backdrop-filter ANTES de backdrop-filter (el minificador conserva la última y Chrome solo entiende la estándar)", () => {
    expect(css).not.toMatch(/\n\s*backdrop-filter:[^;]+;\s*\n\s*-webkit-backdrop-filter:/);
    expect(css.match(/-webkit-backdrop-filter:[^;]+;\s*\n\s*backdrop-filter:/g)?.length ?? 0).toBeGreaterThanOrEqual(5);
  });

  it("los títulos de primer nivel llevan 1px de separación entre letras", () => {
    expect(css).toMatch(/h1,\s*\n?\s*\.title-l1\s*\{[^}]*letter-spacing:\s*1px/);
  });
});

/** Cuerpo de la primera regla cuyo selector es exactamente `selector` (fuera de @media). */
function regla(selector: string): string {
  const escapado = selector.replace(/[.*+?^${}()|[\]\\:]/g, "\\$&");
  const coincidencia = css.match(new RegExp(`(?:^|\\n)${escapado}\\s*\\{([^}]*)\\}`));
  return coincidencia?.[1] ?? "";
}

/** Contenido de un bloque @media/@supports (hasta su llave de cierre). */
function bloque(inicio: string): string {
  const desde = css.indexOf(inicio);
  if (desde < 0) return "";
  let nivel = 0;
  for (let i = css.indexOf("{", desde); i < css.length; i++) {
    if (css[i] === "{") nivel++;
    if (css[i] === "}" && --nivel === 0) return css.slice(desde, i);
  }
  return "";
}

describe("vidrio transparente (.glass-card): las seis capas de la skill", () => {
  it("tinte con alfa bajo, desenfoque de 8px, borde, radio de 20px y sombra con brillo interior", () => {
    const tarjeta = regla(".glass-card");
    expect(tarjeta).toMatch(/background:\s*var\(--glass-clear-bg\)/);
    expect(tarjeta).toMatch(/-webkit-backdrop-filter:\s*var\(--glass-clear-blur\);\s*\n\s*backdrop-filter:\s*var\(--glass-clear-blur\)/);
    expect(tarjeta).toMatch(/border:\s*1px solid var\(--glass-clear-border\)/);
    expect(tarjeta).toMatch(/border-radius:\s*var\(--glass-clear-radius\)/);
    expect(tarjeta).toMatch(/box-shadow:\s*var\(--glass-clear-shadow\)/);
    expect(tarjeta).not.toMatch(/\b(width|height):/);
  });

  it("los tokens del modo claro y del oscuro reproducen el vidrio de referencia", () => {
    const comunes = regla(":root");
    expect(comunes).toMatch(/--glass-clear-blur:\s*blur\(8px\)/);
    expect(comunes).toMatch(/--glass-clear-radius:\s*20px/);
    const claro = regla("html:not(.dark)");
    expect(claro).toMatch(/--glass-clear-bg:\s*rgba\(255, 255, 255, 0\.10\)/);
    expect(claro).toMatch(/--glass-clear-rim:[^;]*inset 0 1px 0 rgba\(255, 255, 255, 0\.50\)[^;]*inset 0 -1px 0[^;]*inset 0 0 18px 9px rgba\(255, 255, 255, 0\.90\)/);
    const oscuro = regla(".dark");
    expect(oscuro).toMatch(/--glass-clear-bg:\s*rgba\(18, 20, 28, 0\.40\)/);
    expect(oscuro).toMatch(/--glass-clear-rim:[^;]*inset 0 0 18px 9px rgba\(255, 255, 255, 0\.05\)/);
  });

  it("dos reflejos: canto superior (::before) y canto izquierdo (::after), sin capturar clics", () => {
    expect(css).toMatch(/\.glass-card::before,\s*\n\.glass-card::after,[\s\S]*?pointer-events:\s*none/);
    // Los reflejos se comparten con el vidrio legible: selector agrupado .glass-card / .glass-panel
    const superior = css.match(/\.glass-card::before,\s*\n\.glass-panel::before\s*\{([^}]*)\}/)?.[1] ?? "";
    expect(superior).toMatch(/linear-gradient\(90deg, transparent, var\(--glass-clear-specular\), transparent\)/);
    const izquierdo = css.match(/\.glass-card::after,\s*\n\.glass-panel::after\s*\{([^}]*)\}/)?.[1] ?? "";
    expect(izquierdo).toMatch(/width:\s*1px/);
    expect(izquierdo).toMatch(/linear-gradient\(180deg, var\(--glass-clear-specular\), transparent, var\(--glass-clear-specular-low\)\)/);
  });

  it("dentro del vidrio transparente el texto secundario y los enlaces usan tonos medidos sobre las fotos de fondo", () => {
    expect(regla("html:not(.dark)")).toMatch(/--glass-clear-text-muted:\s*#334155/); // 5.68:1 en el peor punto de la foto clara
    expect(regla("html:not(.dark)")).toMatch(/--glass-clear-link:\s*#0d47a1/); // 4.73:1 (el azul de marca daría 3.15:1)
    expect(regla(".glass-card")).toMatch(/--text-secondary:\s*var\(--glass-clear-text-muted\)/);
    expect(regla(".glass-card .enlace")).toMatch(/color:\s*var\(--glass-clear-link\)/);
  });

  it("sin backdrop-filter o con transparencia reducida pasa a vidrio legible", () => {
    expect(bloque("@supports not ((backdrop-filter")).toMatch(/\.glass-card\s*\{\s*--glass-clear-bg:\s*var\(--glass-bg\)/);
    expect(bloque("@media (prefers-reduced-transparency: reduce)")).toMatch(/\.glass-card\s*\{\s*--glass-clear-bg:\s*var\(--glass-bg\)/);
  });

  it("en alto contraste se quitan sombras y reflejos de ambos vidrios", () => {
    const alto = bloque("@media (forced-colors: active)");
    expect(alto).toMatch(/\.glass-panel/);
    expect(alto).toMatch(/\.glass-card::after/);
    expect(alto).toMatch(/box-shadow:\s*none/);
  });
});

describe("vidrio legible (.glass-panel) para tablas, formularios y diálogos", () => {
  it("conserva la opacidad alta y gana los detalles de cristal (brillo interior, reflejos y radio)", () => {
    const panel = regla(".glass-panel");
    expect(panel).toMatch(/background:\s*var\(--glass-bg\)/);
    expect(panel).toMatch(/border-radius:\s*var\(--glass-clear-radius\)/);
    expect(panel).toMatch(/box-shadow:\s*var\(--glass-shadow\),\s*var\(--glass-clear-rim\)/);
    expect(css).toMatch(/\.glass-panel::before,\s*\n\.glass-panel::after/);
  });
});
