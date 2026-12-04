import { useEffect } from "react";
import { z } from "zod";

import { CampoTexto } from "../../components/ui/Campos";
import { revisionSchema, type Revision } from "../../services/esquemas";
import { useAccion } from "../../utils/consultas";
import { formatearFecha, hoyBogota } from "../../utils/formatters";
import { DialogoFormulario, fechaOpcional, nulo, useFormulario } from "../formulario";

const reingresoSchema = z
  .object({
    aprobada: z.enum(["si", "no"]),
    fecha_reingreso: fechaOpcional.refine((v) => v !== "", "Indique la fecha del reingreso."),
    certificado: z.string().trim(),
    fecha_venc_certificado: fechaOpcional,
    nro_certificado_runt: z.string().trim(),
    nro_solicitud_runt: z.string().trim(),
    nro_autodeclaracion_runt: z.string().trim(),
  })
  .superRefine((v, ctx) => {
    if (v.aprobada === "si" && v.certificado === "") {
      ctx.addIssue({ code: "custom", path: ["certificado"], message: "Escriba el número de certificado." });
    }
  });
type Valores = z.input<typeof reingresoSchema>;

const vacio = (): Valores => ({
  aprobada: "si",
  fecha_reingreso: hoyBogota(),
  certificado: "",
  fecha_venc_certificado: "",
  nro_certificado_runt: "",
  nro_solicitud_runt: "",
  nro_autodeclaracion_runt: "",
});

/** Reingreso de una RTM rechazada (una sola vez, dentro de los 15 días siguientes a la revisión). */
export function DialogoReingreso({ revision, alCerrar }: { revision: Revision | null; alCerrar: () => void }) {
  const { valores, setValores, errores, cambiar, validar, erroresServidor } = useFormulario<Valores>(vacio());
  const accion = useAccion("revisiones", "reingreso", revisionSchema, {
    invalidar: ["tablero", "ficha", "contactos", "motos"],
    alExito: alCerrar,
  });
  const { reset } = accion;

  useEffect(() => {
    if (revision === null) return;
    reset();
    setValores(vacio());
  }, [revision, setValores, reset]);

  const aprobada = valores.aprobada === "si";

  const enviar = () => {
    if (!revision) return;
    const datos = validar(reingresoSchema);
    if (!datos) return;
    const cuerpo: Record<string, unknown> = aprobada
      ? {
          resultado: "APROBADA",
          fecha_reingreso: datos.fecha_reingreso,
          certificado: datos.certificado,
          fecha_venc_certificado: nulo(datos.fecha_venc_certificado),
          nro_certificado_runt: datos.nro_certificado_runt,
          nro_solicitud_runt: datos.nro_solicitud_runt,
          nro_autodeclaracion_runt: datos.nro_autodeclaracion_runt,
        }
      : { resultado: "RECHAZADA", fecha_reingreso: datos.fecha_reingreso };
    accion.mutate({ id: revision.id, cuerpo }, { onError: erroresServidor });
  };

  return (
    <DialogoFormulario
      abierto={revision !== null}
      titulo={`Reingreso de la RTM de ${revision?.placa ?? ""}`}
      alCerrar={alCerrar}
      alEnviar={enviar}
      enviando={accion.isPending}
      error={accion.error}
      textoEnviar="Registrar reingreso"
    >
      <p className="text-sm">
        Revisión rechazada el {formatearFecha(revision?.fecha_revision)}. El reingreso se puede registrar una sola vez
        {revision?.reingreso_hasta ? `, hasta el ${formatearFecha(revision.reingreso_hasta)}` : ""}.
      </p>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <fieldset className="col-span-full flex flex-wrap items-center gap-4">
          <legend className="mb-1 text-sm font-semibold">¿Aprobó en el reingreso?</legend>
          <label className="casilla">
            <input type="radio" name="aprobo" checked={aprobada} onChange={() => setValores((v) => ({ ...v, aprobada: "si" }))} />
            Sí
          </label>
          <label className="casilla">
            <input type="radio" name="aprobo" checked={!aprobada} onChange={() => setValores((v) => ({ ...v, aprobada: "no" }))} />
            No
          </label>
        </fieldset>
        <CampoTexto
          etiqueta={aprobada ? "Fecha de aprobación" : "Fecha del reingreso"}
          type="date"
          value={valores.fecha_reingreso}
          onChange={cambiar("fecha_reingreso")}
          error={errores.fecha_reingreso}
          obligatorio
        />
        {aprobada && (
          <>
            <CampoTexto etiqueta="Número de certificado" value={valores.certificado} onChange={cambiar("certificado")} error={errores.certificado} obligatorio />
            <CampoTexto
              etiqueta="Fecha de vencimiento"
              type="date"
              value={valores.fecha_venc_certificado}
              onChange={cambiar("fecha_venc_certificado")}
              error={errores.fecha_venc_certificado}
              ayuda="Si la deja vacía se calcula a un año."
            />
            <CampoTexto etiqueta="Certificado RUNT" value={valores.nro_certificado_runt} onChange={cambiar("nro_certificado_runt")} error={errores.nro_certificado_runt} />
            <CampoTexto etiqueta="Solicitud RUNT" value={valores.nro_solicitud_runt} onChange={cambiar("nro_solicitud_runt")} error={errores.nro_solicitud_runt} />
            <CampoTexto
              etiqueta="Autodeclaración RUNT"
              value={valores.nro_autodeclaracion_runt}
              onChange={cambiar("nro_autodeclaracion_runt")}
              error={errores.nro_autodeclaracion_runt}
            />
          </>
        )}
      </div>
    </DialogoFormulario>
  );
}
