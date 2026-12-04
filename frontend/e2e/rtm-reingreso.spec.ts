import { expect, test } from "@playwright/test";

declare const process: { env: Record<string, string | undefined> };

/** Corre después de roles.spec.ts (orden alfabético): sus conteos suponen una sola RTM por moto sembrada.
 * RTM rechazada → cuenta en el SARLAFT del período → reingreso aprobado → la persona sigue saliendo una sola vez. */
test("RTM rechazada, reingreso aprobado y SARLAFT contado una sola vez", async ({ page }) => {
  await page.goto("login");
  await page.getByLabel(/Usuario \(documento\)/).fill(process.env.E2E_ADMIN_NIP ?? "");
  await page.getByLabel(/Contraseña/).fill(process.env.E2E_ADMIN_CLAVE ?? "");
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Tablero" })).toBeVisible();

  await page.goto("motos/QWE45R");
  await page.getByRole("button", { name: "Agregar RTM" }).click();
  const registro = page.getByRole("dialog", { name: "Registrar revisión RTM" });
  await registro.getByRole("radio", { name: "No" }).check();
  await expect(registro.getByLabel(/Número de certificado/)).toHaveCount(0);
  await registro.getByRole("button", { name: "Guardar" }).click();
  await expect(registro).toBeHidden();

  const fila = page.getByRole("row", { name: /Rechazada/ });
  await expect(fila).toBeVisible();

  const revisarSarlaft = async () => {
    await page.goto("sarlaft");
    await page.getByRole("button", { name: "Revisar" }).click();
    const estado = page.getByRole("status").filter({ hasText: "personas con RTM en el período" });
    await expect(estado).toBeVisible();
    return (await estado.textContent()) ?? "";
  };
  const antes = await revisarSarlaft();

  await page.goto("motos/QWE45R");
  await page.getByRole("button", { name: /Reingreso de revisión rechazada/ }).click();
  const reingreso = page.getByRole("dialog", { name: /Reingreso de la RTM/ });
  await reingreso.getByLabel(/Número de certificado/).fill("REING-9");
  await reingreso.getByRole("button", { name: "Registrar reingreso" }).click();
  await expect(reingreso).toBeHidden();

  await expect(page.getByRole("row", { name: /REING-9/ })).toContainText("Aprobada");
  await expect(page.getByRole("button", { name: /Reingreso de revisión/ })).toHaveCount(0);

  expect(await revisarSarlaft()).toBe(antes);
});
