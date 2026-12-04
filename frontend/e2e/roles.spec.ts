import { readFileSync } from "node:fs";

import { expect, test, type Browser, type Page } from "@playwright/test";

declare const process: { env: Record<string, string | undefined> };

/**
 * Pruebas de punta a punta por rol contra el stack aislado check-e2e (scripts/e2e.sh).
 * Usuario normal: ve y registra revisiones (también con presentante) y exporta el SARLAFT (desde el 2026-11-30), pero no administra usuarios.
 * Administrador: ve todas las revisiones, registra una desde la moto y revisa y exporta el SARLAFT.
 */
const ADMIN = { nip: process.env.E2E_ADMIN_NIP ?? "", clave: process.env.E2E_ADMIN_CLAVE ?? "" };
const USUARIO = { nip: process.env.E2E_USUARIO_NIP ?? "", clave: process.env.E2E_USUARIO_CLAVE ?? "" };

async function ingresar(browser: Browser, cuenta: { nip: string; clave: string }): Promise<Page> {
  const page = await browser.newPage();
  await page.goto("login");
  await page.getByLabel(/Usuario \(documento\)/).fill(cuenta.nip);
  await page.getByLabel(/Contraseña/).fill(cuenta.clave);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Tablero" })).toBeVisible();
  return page;
}

function menu(page: Page) {
  return page.getByRole("navigation", { name: /principal/i }).first();
}

async function buscarRevisiones(page: Page, texto: string) {
  await menu(page).getByRole("link", { name: "Revisiones RTM" }).click();
  await expect(page.getByRole("heading", { level: 1, name: /Revisiones RTM/ })).toBeVisible();
  const caja = page.getByLabel("Buscar por placa o certificado");
  await caja.fill("");
  await caja.fill(texto);
}

/** Espera el resultado de la búsqueda (tiene retardo): filas de datos, sin contar el encabezado. */
async function esperarFilas(page: Page, cantidad: number) {
  await expect(page.getByRole("table").getByRole("row")).toHaveCount(1 + cantidad);
}

async function nuevaRevision(page: Page, placa: string, certificado: string) {
  await page.getByRole("button", { name: "Registrar revisión" }).click();
  const dialogo = page.getByRole("dialog", { name: "Registrar revisión RTM" });
  await dialogo.getByLabel(/^Placa/).fill(placa);
  await dialogo.getByLabel(/Número de certificado/).fill(certificado);
  return dialogo;
}

test.describe.serial("Usuario normal", () => {
  let page: Page;
  test.beforeAll(async ({ browser }) => {
    page = await ingresar(browser, USUARIO);
  });
  test.afterAll(async () => page.close());

  test("el menú muestra revisiones y SARLAFT, pero no usuarios", async () => {
    await expect(menu(page).getByRole("link", { name: "Revisiones RTM" })).toBeVisible();
    await expect(menu(page).getByRole("link", { name: "SARLAFT" })).toBeVisible();
    await expect(menu(page).getByRole("link", { name: "Usuarios" })).toHaveCount(0);
  });

  test("ve las revisiones existentes", async () => {
    await buscarRevisiones(page, "QWE");
    await esperarFilas(page, 1);
    const tabla = page.getByRole("table");
    await expect(tabla.getByRole("link", { name: "QWE45R" })).toBeVisible();
    await expect(tabla.getByRole("link", { name: "ANA MARIA ROJAS DIAZ" })).toBeVisible();
  });

  test("registra una revisión de un propietario con el SARLAFT completo", async () => {
    await buscarRevisiones(page, "QWE");
    const dialogo = await nuevaRevision(page, "qwe45r", "RTM-E2E-U");
    await expect(dialogo.getByRole("group", { name: "Propietario" })).toContainText("ANA MARIA ROJAS DIAZ");
    await dialogo.getByRole("button", { name: "Guardar" }).click();
    await expect(dialogo).toBeHidden();
    await buscarRevisiones(page, "RTM-E2E-U");
    await esperarFilas(page, 1); // la búsqueda por certificado trae solo esa revisión
    await expect(page.getByRole("table").getByRole("link", { name: "QWE45R" })).toBeVisible();
  });

  test("con el propietario sin SARLAFT se avisa, y se registra tomando el SARLAFT a quien trae la moto", async () => {
    await buscarRevisiones(page, "LEG");
    const dialogo = await nuevaRevision(page, "LEG12A", "RTM-E2E-P");
    await expect(dialogo.getByText(/El propietario tiene el SARLAFT incompleto/)).toBeVisible();

    await dialogo.getByRole("checkbox", { name: /persona diferente al propietario/ }).check();
    const presentante = dialogo.getByRole("group", { name: "Datos SARLAFT de quien trae la moto" });
    await presentante.getByLabel(/Tipo de documento/).selectOption("Cédula de ciudadanía");
    await presentante.getByLabel(/Número de documento/).fill("5550001");
    await presentante.getByLabel(/^Nombres/).click(); // sale del documento: busca si ya existe
    await expect(presentante.getByText(/Persona nueva/)).toBeVisible();
    await presentante.getByLabel(/^Nombres/).fill("Pedro");
    await presentante.getByLabel(/^Apellidos/).fill("Vecino Favor");
    await presentante.getByLabel(/Lugar de nacimiento/).selectOption("Colombia");
    await presentante.getByLabel(/moneda extranjera/).selectOption("No");
    await presentante.getByLabel(/origen de fondos/).selectOption("si");
    await presentante.getByLabel(/información incompleta/).selectOption("si");
    await dialogo.getByRole("button", { name: "Guardar" }).click();
    await expect(dialogo).toBeHidden();

    await buscarRevisiones(page, "RTM-E2E-P");
    await esperarFilas(page, 1);
    await expect(page.getByRole("table").getByRole("link", { name: "LEG12A" })).toBeVisible();
  });

  test("no puede entrar a Usuarios aunque escriba la dirección", async () => {
    await page.goto("usuarios");
    await expect(page.getByRole("heading", { level: 1, name: "Tablero" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Usuarios" })).toHaveCount(0);
  });
});

test.describe.serial("Administrador", () => {
  let page: Page;
  test.beforeAll(async ({ browser }) => {
    page = await ingresar(browser, ADMIN);
  });
  test.afterAll(async () => page.close());

  test("el menú muestra revisiones, SARLAFT y usuarios", async () => {
    for (const enlace of ["Revisiones RTM", "SARLAFT", "Usuarios"]) {
      await expect(menu(page).getByRole("link", { name: enlace })).toBeVisible();
    }
  });

  test("ve todas las revisiones, incluidas las que registró el usuario normal", async () => {
    await buscarRevisiones(page, "RTM-E2E");
    await esperarFilas(page, 4); // RTM-E2E-1 y -2 (sembradas), -U y -P (del usuario normal)
    const tabla = page.getByRole("table");
    await expect(tabla.getByRole("link", { name: "QWE45R" })).toHaveCount(2);
    await expect(tabla.getByRole("link", { name: "LEG12A" })).toHaveCount(2);
  });

  test("registra una revisión desde la página de la moto, con la placa fija", async () => {
    await page.goto("motos/QWE45R");
    await page.getByRole("button", { name: "Agregar RTM" }).click();
    const dialogo = page.getByRole("dialog", { name: "Registrar revisión RTM" });
    await expect(dialogo.getByLabel(/^Placa/)).toHaveValue("QWE45R");
    await expect(dialogo.getByLabel(/^Placa/)).toBeDisabled();
    await dialogo.getByLabel(/Número de certificado/).fill("RTM-E2E-A");
    await dialogo.getByRole("button", { name: "Guardar" }).click();
    await expect(dialogo).toBeHidden();
    await expect(page.getByRole("region", { name: "Revisiones RTM" }).getByText("RTM-E2E-A")).toBeVisible();
  });

  test("revisa el SARLAFT del mes: personas de las RTM, presentante incluido, e incompletos", async () => {
    await menu(page).getByRole("link", { name: "SARLAFT" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Exportar SARLAFT" })).toBeVisible();
    await page.getByRole("button", { name: "Revisar" }).click();
    // Ana (3 RTM, una sola vez), el presentante de LEG12A y el cliente antiguo (incompleto)
    await expect(page.getByRole("status")).toContainText("3 personas con RTM en el período: 2 con el SARLAFT completo y 1 incompletas");
    const incompletos = page.getByRole("table", { name: "Contactos con el SARLAFT incompleto" });
    await expect(incompletos.getByRole("link", { name: "CLIENTE ANTIGUO" })).toBeVisible();
  });

  test("exporta la planilla oficial", async () => {
    const descarga = page.waitForEvent("download");
    await page.getByRole("button", { name: "Exportar SARLAFT" }).click();
    await page.getByRole("dialog", { name: "Exportar con contactos incompletos" }).getByRole("button", { name: "Exportar de todos modos" }).click();
    const archivo = await descarga;
    expect(archivo.suggestedFilename()).toMatch(/^SARLAFT_\d{4}-\d{2}-01_\d{4}-\d{2}-\d{2}\.xlsx$/);
    const contenido = new TextDecoder("latin1").decode(readFileSync((await archivo.path()) ?? ""));
    expect(contenido.slice(0, 2)).toBe("PK"); // un .xlsx es un zip
    expect(contenido).toContain("xl/worksheets/sheet1.xml");
  });
});
