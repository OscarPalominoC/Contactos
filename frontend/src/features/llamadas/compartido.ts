import { z } from "zod";

import { NOMBRES_ESTADO_LLAMADA } from "../../components/ui/Insignias";
import { ESTADOS_LLAMADA } from "../../services/esquemas";

/**
 * Consultas a refrescar tras registrar una llamada. En RTM y SOAT también las del otro canal: si vencen el mismo
 * día, la llamada realizada queda registrada en los dos (el servidor la copia) y sale de ambas listas de pendientes.
 */
export function consultasAInvalidar(recurso: string): string[] {
  const base = ["tablero", "ficha", "contactos", `${recurso}/por-llamar`];
  const otro = recurso === "llamadas-rtm" ? "llamadas-soat" : recurso === "llamadas-soat" ? "llamadas-rtm" : null;
  return otro ? [...base, otro, `${otro}/por-llamar`] : base;
}

export const OPCIONES_ESTADO = ESTADOS_LLAMADA.filter((e) => e !== "sin_estado").map((e) => ({ valor: e, texto: NOMBRES_ESTADO_LLAMADA[e] }));

/** Reglas de los campos de una llamada de RTM o SOAT, compartidas por todos los formularios que la registran. */
export const camposLlamadaSchema = {
  fecha: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, "Elija la fecha objetivo."),
  estado: z.enum(["realizada", "no_realizada", "realizada_sin_exito", "ocupada"]),
  observacion: z.string().trim().max(2000, "Máximo 2000 caracteres."),
};
