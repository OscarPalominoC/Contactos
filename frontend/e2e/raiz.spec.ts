import { expect, test } from "@playwright/test";

/**
 * La app solo vive bajo /contactos/: entrar por la raíz o por una ruta sin el prefijo
 * debe llevar al formulario de ingreso, no a una página en blanco.
 */
for (const ruta of ["/", "/login"]) {
  test(`${ruta} lleva a /contactos/login con el formulario`, async ({ page }) => {
    await page.goto(ruta);
    await expect(page).toHaveURL(/\/contactos\/login$/);
    await expect(page.getByRole("button", { name: "Ingresar" })).toBeVisible();
  });
}
