import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { CampoCumpleanos } from "../components/ui/CampoCumpleanos";
import { CampoFecha } from "../components/ui/CampoFecha";
import { renderizar } from "./utilidades";

/** jsdom no calcula el diseño: se simula la ventana, el campo y el tamaño del calendario. */
function simular({ alto, campoArriba }: { alto: number; campoArriba: number }) {
  vi.spyOn(window, "innerHeight", "get").mockReturnValue(600);
  vi.spyOn(HTMLElement.prototype, "offsetHeight", "get").mockReturnValue(alto);
  vi.spyOn(HTMLElement.prototype, "offsetWidth", "get").mockReturnValue(344);
  vi.spyOn(HTMLButtonElement.prototype, "getBoundingClientRect").mockReturnValue(
    DOMRect.fromRect({ x: 20, y: campoArriba, width: 200, height: 44 }),
  );
}

const campos = [
  { nombre: "CampoFecha", elemento: <CampoFecha etiqueta="Fecha" valor="2026-11-14" alCambiar={() => {}} /> },
  { nombre: "CampoCumpleanos", elemento: <CampoCumpleanos etiqueta="Fecha" dia={14} mes={11} alCambiar={() => {}} /> },
];

describe.each(campos)("$nombre: el calendario siempre queda visible", ({ elemento }) => {
  beforeEach(() => vi.restoreAllMocks());
  afterEach(() => vi.restoreAllMocks());

  async function abrir() {
    const { container } = renderizar(<div data-testid="panel">{elemento}</div>);
    await userEvent.click(screen.getByRole("button", { name: /Fecha/ }));
    return { container, calendario: screen.getByRole("dialog", { name: "Calendario: Fecha" }) };
  }

  it("sale del panel que lo contiene, para que no lo recorte", async () => {
    const { calendario } = await abrir();
    expect(screen.getByTestId("panel")).not.toContainElement(calendario);
    expect(calendario.style.position).toBe("fixed");
  });

  it("se abre debajo del campo cuando cabe", async () => {
    simular({ alto: 300, campoArriba: 100 });
    const { calendario } = await abrir();
    expect(calendario.style.top).toBe("152px");
  });

  it("se abre encima cuando abajo no cabe", async () => {
    simular({ alto: 300, campoArriba: 500 });
    const { calendario } = await abrir();
    expect(calendario.style.top).toBe("192px");
  });

  it("si no cabe ni abajo ni encima, se corre hasta quedar dentro de la ventana", async () => {
    simular({ alto: 420, campoArriba: 300 });
    const { calendario } = await abrir();
    expect(calendario.style.top).toBe("172px");
  });

  it("si es más alto que la ventana, se pega arriba", async () => {
    simular({ alto: 700, campoArriba: 300 });
    const { calendario } = await abrir();
    expect(calendario.style.top).toBe("8px");
  });
});
