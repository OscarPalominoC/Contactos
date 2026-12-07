import { expect, test } from "@playwright/test";

declare const process: { env: Record<string, string | undefined> };

/** El calendario de «Vence desde» en Llamadas no debe quedar cortado por el panel de vidrio que lo contiene. */
test("el calendario de Llamadas queda entero y nada lo tapa", async ({
  page,
}) => {
  await page.goto("login");
  await page
    .getByLabel(/Usuario \(documento\)/)
    .fill(process.env.E2E_ADMIN_NIP ?? "");
  await page.getByLabel(/Contraseña/).fill(process.env.E2E_ADMIN_CLAVE ?? "");
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(
    page.getByRole("heading", { level: 1, name: "Tablero" }),
  ).toBeVisible();

  await page.goto("llamadas");
  await page.getByRole("tab", { name: "RTM" }).click();
  await page.getByRole("button", { name: /Vence desde/ }).click();

  const dialogo = page.getByRole("dialog", { name: "Calendario: Vence desde" });
  await expect(dialogo).toBeVisible();

  const resultado = await dialogo.evaluate((nodo) => {
    const r = nodo.getBoundingClientRect();
    const dentroDeVentana =
      r.left >= 0 &&
      r.top >= 0 &&
      r.right <= window.innerWidth &&
      r.bottom <= window.innerHeight;
    const esquinas = [
      [r.left + 12, r.top + 12],
      [r.right - 12, r.top + 12],
      [r.left + 12, r.bottom - 12],
      [r.right - 12, r.bottom - 12],
    ];
    const libres = esquinas.map(([x, y]) => {
      const encima = document.elementFromPoint(x, y);
      return encima !== null && nodo.contains(encima);
    });
    return { dentroDeVentana, libres };
  });

  expect(resultado.dentroDeVentana).toBe(true);
  expect(resultado.libres).toEqual([true, true, true, true]);
});

/** Dentro del diálogo modal «Registrar llamada» el calendario de «Fecha objetivo» debe poder usarse. */
test("el calendario dentro del diálogo modal se ve entero y permite elegir un día", async ({ page }) => {
  await page.goto("login");
  await page.getByLabel(/Usuario \(documento\)/).fill(process.env.E2E_ADMIN_NIP ?? "");
  await page.getByLabel(/Contraseña/).fill(process.env.E2E_ADMIN_CLAVE ?? "");
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Tablero" })).toBeVisible();

  await page.goto("llamadas");
  await page.getByRole("tab", { name: "RTM" }).click();
  await page.getByRole("button", { name: "Registrar llamada", exact: true }).first().click();
  const formulario = page.getByRole("dialog", { name: /Registrar llamada de RTM/ });
  await formulario.getByRole("button", { name: /Fecha objetivo/ }).click();

  const calendario = page.getByRole("dialog", { name: /Calendario: Fecha objetivo/ });
  await expect(calendario).toBeVisible();

  const resultado = await calendario.evaluate((nodo) => {
    const r = nodo.getBoundingClientRect();
    const dentroDeVentana = r.left >= 0 && r.top >= 0 && r.right <= window.innerWidth && r.bottom <= window.innerHeight;
    const libres = [
      [r.left + 12, r.top + 12],
      [r.right - 12, r.top + 12],
      [r.left + 12, r.bottom - 12],
      [r.right - 12, r.bottom - 12],
    ].map(([x, y]) => {
      const encima = document.elementFromPoint(x, y);
      return encima !== null && nodo.contains(encima);
    });
    return { dentroDeVentana, libres };
  });
  expect(resultado.dentroDeVentana).toBe(true);
  expect(resultado.libres).toEqual([true, true, true, true]);

  const campo = formulario.getByRole("button", { name: /Fecha objetivo/ });
  const cajaCampo = await campo.boundingBox();
  const cajaCal = await calendario.boundingBox();
  expect(Math.abs((cajaCal?.x ?? 0) - (cajaCampo?.x ?? 0))).toBeLessThan(2);
  const separacion = (cajaCal?.y ?? 0) - ((cajaCampo?.y ?? 0) + (cajaCampo?.height ?? 0));
  const separacionArriba = (cajaCampo?.y ?? 0) - ((cajaCal?.y ?? 0) + (cajaCal?.height ?? 0));
  expect(Math.min(Math.abs(separacion - 8), Math.abs(separacionArriba - 8))).toBeLessThan(3);

  await calendario.getByRole("button", { name: "Hoy" }).click();
  await expect(calendario).toBeHidden();
  await expect(campo).not.toContainText("Seleccione una fecha");
});

/** En ventanas bajas el calendario no cabe ni debajo ni encima del campo: aun así debe verse dentro de la ventana. */
for (const alto of [620, 360]) {
  test(`el calendario no se sale de una ventana de ${alto} px de alto`, async ({ page }) => {
    await page.goto("login");
    await page.getByLabel(/Usuario \(documento\)/).fill(process.env.E2E_ADMIN_NIP ?? "");
    await page.getByLabel(/Contraseña/).fill(process.env.E2E_ADMIN_CLAVE ?? "");
    await page.getByRole("button", { name: "Ingresar" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Tablero" })).toBeVisible();

    await page.setViewportSize({ width: 1280, height: alto });
    await page.goto("llamadas");
    await page.getByRole("tab", { name: "RTM" }).click();
    await page.getByRole("button", { name: /Vence desde/ }).click();
    const calendario = page.getByRole("dialog", { name: "Calendario: Vence desde" });
    await expect(calendario).toBeVisible();

    await expect
      .poll(() =>
        calendario.evaluate((nodo) => {
          const r = nodo.getBoundingClientRect();
          return r.top >= 0 && r.left >= 0 && r.bottom <= window.innerHeight && r.right <= window.innerWidth;
        }),
      )
      .toBe(true);
    // El último botón se alcanza (con desplazamiento dentro del calendario si hace falta)
    await calendario.getByRole("button", { name: "Hoy" }).click();
    await expect(calendario).toBeHidden();
  });
}
