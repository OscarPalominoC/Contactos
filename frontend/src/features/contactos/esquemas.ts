import { z } from "zod";

import { esCumpleanosValido } from "../../utils/formatters";
import { cuerpoSarlaft, formaSarlaft, validarSarlaft, type ValoresSarlaft } from "./sarlaft";

/** Validación del formulario de contacto: bloque SARLAFT más los datos propios de la empresa. */
export const formularioContactoSchema = z
  .object({
    ...formaSarlaft,
    telefono: z.string().trim().max(100),
    dia_nac: z.string().refine((v) => v === "" || (Number(v) >= 1 && Number(v) <= 31), "El día debe estar entre 1 y 31."),
    mes_nac: z.string(),
    estado: z.enum(["habilitado", "inhabilitado"]),
    contactar_cumpleanos: z.boolean(),
    contactar_soat: z.boolean(),
    contactar_rtm: z.boolean(),
  })
  .superRefine((datos, ctx) => {
    validarSarlaft(datos, ctx);
    if (datos.dia_nac !== "" && datos.mes_nac !== "" && !esCumpleanosValido(Number(datos.dia_nac), Number(datos.mes_nac))) {
      ctx.addIssue({ code: "custom", path: ["dia_nac"], message: "Ese día no existe en el mes elegido." });
    }
  });

export type FormularioContacto = z.input<typeof formularioContactoSchema>;

/**
 * Cuerpo para la API. El nombre completo lo arma el servidor con nombres y apellidos.
 * Con fecha de nacimiento, el servidor deriva día y mes; sin ella se envía el cumpleaños (día y mes) elegido aparte.
 * Las preferencias de contacto van solo al crear: al editar se cambian aparte, en la ficha.
 */
export function cuerpoContacto(datos: z.output<typeof formularioContactoSchema>, edicion: boolean): Record<string, unknown> {
  const cuerpo: Record<string, unknown> = {
    ...cuerpoSarlaft(datos as ValoresSarlaft, { conNip: !edicion }),
    telefono: datos.telefono,
    estado: datos.estado,
  };
  if (!edicion) {
    cuerpo.contactar_cumpleanos = datos.contactar_cumpleanos;
    cuerpo.contactar_soat = datos.contactar_soat;
    cuerpo.contactar_rtm = datos.contactar_rtm;
  }
  if (!datos.fecha_nacimiento) {
    cuerpo.dia_nac = datos.dia_nac === "" ? null : Number(datos.dia_nac);
    cuerpo.mes_nac = datos.mes_nac === "" ? null : Number(datos.mes_nac);
  }
  return cuerpo;
}
