import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Dialogo } from "../components/ui/Dialogo";
import { Tarjeta } from "../components/ui/Pagina";
import { renderizar } from "./utilidades";

/** Qué vidrio usa cada superficie: legible si lleva tablas, formularios o texto largo; transparente si es texto corto. */
describe("familias de vidrio en los componentes", () => {
  it("la tarjeta de contenido (tablas y detalles) usa vidrio legible", () => {
    renderizar(<Tarjeta titulo="Motos">contenido</Tarjeta>);
    const tarjeta = screen.getByRole("region", { name: "Motos" });
    expect(tarjeta).toHaveClass("glass-panel");
    expect(tarjeta).not.toHaveClass("glass-card");
  });

  it("los diálogos (formularios) usan vidrio legible", () => {
    renderizar(
      <Dialogo abierto titulo="Editar contacto" alCerrar={() => undefined}>
        campos
      </Dialogo>,
    );
    const dialogo = screen.getByRole("dialog", { name: "Editar contacto" });
    expect(dialogo).toHaveClass("glass-panel");
    expect(dialogo).not.toHaveClass("glass-card");
  });
});
