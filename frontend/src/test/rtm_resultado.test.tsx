import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { InsigniaDocumento } from "../components/ui/Insignias";
import { revisionSchema } from "../services/esquemas";
import { renderizar } from "./utilidades";

const BASE = {
  id: 1,
  certificado: "CERT-001",
  placa: "ABC12D",
  soat: "",
  fecha_soat: null,
  fecha_venc_soat: null,
  fecha_certificado: "2026-11-05",
  fecha_venc_certificado: "2027-11-05",
  nro_autodeclaracion_runt: "",
  nro_solicitud_runt: "",
  nro_certificado_runt: "",
  fecha_registro_runt: null,
  estado: "VIGENTE",
  estado_actual: "VIGENTE",
  usuario: "",
  fecha_registro: null,
  creado_en: null,
  actualizado_en: null,
  creado_por: "",
  actualizado_por: "",
};

describe("RTM aprobada o rechazada", () => {
  it("una RTM sin los campos nuevos queda aprobada, con los valores por defecto", () => {
    const rtm = revisionSchema.parse(BASE);
    expect(rtm.resultado).toBe("APROBADA");
    expect(rtm.fecha_revision).toBeNull();
    expect(rtm.fecha_reingreso).toBeNull();
    expect(rtm.reingreso_disponible).toBe(false);
    expect(rtm.reingreso_hasta).toBeNull();
  });

  it("acepta una RTM rechazada con estado actual RECHAZADA", () => {
    const rtm = revisionSchema.parse({
      ...BASE,
      certificado: null,
      fecha_certificado: null,
      fecha_venc_certificado: null,
      resultado: "RECHAZADA",
      fecha_revision: "2026-11-05",
      estado_actual: "RECHAZADA",
      reingreso_disponible: true,
      reingreso_hasta: "2026-11-20",
    });
    expect(rtm.estado_actual).toBe("RECHAZADA");
    expect(rtm.reingreso_hasta).toBe("2026-11-20");
  });

  it("la insignia muestra Rechazada con texto", () => {
    renderizar(<InsigniaDocumento estado="RECHAZADA" />);
    expect(screen.getByText("Rechazada")).toBeInTheDocument();
  });
});
