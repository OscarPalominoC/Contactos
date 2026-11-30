import { expect, test } from "@playwright/test";

/**
 * Rama «local»: la app vive en la raíz (http://<servidor>:5177/). Entrar por la raíz o por /login
 * debe mostrar el formulario de ingreso, no una página en blanco; las direcciones viejas con
 * /contactos/ también llevan al ingreso.
 */
for (const ruta of ["/", "/login", "/contactos/", "/contactos/login"]) {
  test(`${ruta} lleva a /login con el formulario`, async ({ page }) => {
    await page.goto(ruta);
    await expect(page).toHaveURL(/:\d+\/login$|localhost\/login$/);
    await expect(page.getByRole("button", { name: "Ingresar" })).toBeVisible();
  });
}
