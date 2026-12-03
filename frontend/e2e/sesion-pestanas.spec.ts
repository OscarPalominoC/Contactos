import { networkInterfaces } from "node:os";

import { expect, test, type BrowserContext, type Page } from "@playwright/test";

declare const process: { env: Record<string, string | undefined> };

/**
 * La sesión debe sobrevivir al abrir otras pestañas. En el servidor de la empresa se entra por
 * http://<IP>:5177, que no es un contexto seguro (no es https ni localhost): ahí el navegador no
 * ofrece navigator.locks. Por eso estas pruebas entran por la IP del contenedor, no por localhost.
 */
function ipDeRed(): string {
  for (const direcciones of Object.values(networkInterfaces())) {
    const ipv4 = direcciones?.find((d) => !d.internal && (d.family === "IPv4" || d.family === 4));
    if (ipv4) return ipv4.address;
  }
  throw new Error("No hay una IP de red para entrar como lo hace un equipo de la oficina.");
}

/**
 * Igual que en la oficina: http://<IP>:<puerto>/ (el contenedor de pruebas comparte la red del frontend).
 * La ruta base sale de E2E_URL: «/» en la rama local y «/contactos/» en main.
 */
const BASE = new URL(process.env.E2E_URL ?? "http://localhost:5173/").pathname;
const RED = process.env.E2E_URL_RED ?? `http://${ipDeRed()}:5173${BASE}`;
const ADMIN = { nip: process.env.E2E_ADMIN_NIP ?? "", clave: process.env.E2E_ADMIN_CLAVE ?? "" };

async function ingresar(contexto: BrowserContext): Promise<Page> {
  const page = await contexto.newPage();
  await page.goto(new URL("login", RED).href);
  await page.getByLabel(/Usuario \(documento\)/).fill(ADMIN.nip);
  await page.getByLabel(/Contraseña/).fill(ADMIN.clave);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Tablero" })).toBeVisible();
  return page;
}

/** Con sesión: se ve el menú principal y no se cayó a la pantalla de ingreso (sin importar la página). */
async function conSesion(page: Page): Promise<void> {
  await expect(page.getByRole("navigation", { name: /principal/i }).first()).toBeVisible();
  await expect(page).not.toHaveURL(/\/login$/);
}

async function abrirPestana(contexto: BrowserContext, ruta: string): Promise<Page> {
  const page = await contexto.newPage();
  await page.goto(new URL(ruta, RED).href);
  return page;
}

test.describe.serial("Sesión entre pestañas por HTTP en la red", () => {
  test("el origen de la red no es un contexto seguro (como el servidor de la empresa)", async ({ browser }) => {
    const contexto = await browser.newContext();
    const page = await contexto.newPage();
    await page.goto(new URL("login", RED).href);
    expect(await page.evaluate(() => window.isSecureContext)).toBe(false);
    await contexto.close();
  });

  test("abrir una pestaña nueva conserva la sesión en ambas", async ({ browser }) => {
    const contexto = await browser.newContext();
    const primera = await ingresar(contexto);
    const segunda = await abrirPestana(contexto, "contactos");
    await expect(segunda.getByRole("heading", { level: 1, name: /Contactos/ })).toBeVisible();
    await primera.bringToFront();
    await primera.reload();
    await conSesion(primera);
    // Recargar el tablero lo deja en el tablero (en main vive en /contactos, sin barra final).
    await expect(primera.getByRole("heading", { level: 1, name: "Tablero" })).toBeVisible();
    await contexto.close();
  });

  test("varias pestañas abiertas a la vez conservan la sesión", async ({ browser }) => {
    const contexto = await browser.newContext();
    await ingresar(contexto);
    const pestanas = await Promise.all(["", "contactos", "motos"].map((ruta) => abrirPestana(contexto, ruta)));
    for (const page of pestanas) await conSesion(page);
    // Y la sesión sigue viva después: una pestaña nueva más tarde también entra.
    await conSesion(await abrirPestana(contexto, ""));
    await contexto.close();
  });
});
