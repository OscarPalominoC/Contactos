import { useEffect, useState, type FormEvent } from "react";
import { z } from "zod";

import { AvisoError } from "../../components/ui/Aviso";
import { Boton } from "../../components/ui/Boton";
import { Dialogo } from "../../components/ui/Dialogo";
import { revisionPlacaCorregidaSchema, soatPlacaCorregidaSchema } from "../../services/esquemas";
import { useAccion } from "../../utils/consultas";
import { normalizarPlaca } from "../../utils/formatters";
import { useFormulario } from "../formulario";
import { CampoPlacaMoto } from "../motos/CampoPlacaMoto";

const formularioSchema = z.object({
  placa: z
    .string()
    .transform(normalizarPlaca)
    .pipe(z.string().regex(/^[A-Z0-9]{5,6}$/, "Escriba una placa válida, por ejemplo ABC12D.")),
});

export interface DocumentoPlaca {
  recurso: "revisiones" | "soats";
  /** Llave del documento en la API: `id` de la RTM o número de la póliza. */
  id: string | number;
  /** Texto para mostrar: certificado de la RTM (o «sin certificado») o número de la póliza. */
  etiqueta: string;
  placa: string;
}

const INVALIDAR = ["revisiones", "soats", "motos", "tablero", "ficha"];

/**
 * Corrige la placa de una RTM o un SOAT digitada mal. Al terminar muestra la placa nueva y, si la moto anterior
 * quedó sin registros, lo avisa (la moto no se borra).
 */
export function DialogoCorregirPlaca({ documento, alCerrar }: { documento: DocumentoPlaca | null; alCerrar: () => void }) {
  const esRtm = documento?.recurso !== "soats";
  const { valores, setValores, errores, validar, erroresServidor } = useFormulario({ placa: "" });
  const [resultado, setResultado] = useState<{ placa: string; sinRegistros: boolean } | null>(null);
  const accion = useAccion(documento?.recurso ?? "revisiones", "cambiar-placa", esRtm ? revisionPlacaCorregidaSchema : soatPlacaCorregidaSchema, {
    invalidar: INVALIDAR,
    alExito: (dato) => setResultado({ placa: dato.placa ?? "", sinRegistros: dato.moto_anterior_sin_registros }),
  });
  const { reset } = accion;

  useEffect(() => {
    if (documento === null) return;
    reset();
    setResultado(null);
    setValores({ placa: "" });
  }, [documento, setValores, reset]);

  const enviar = (evento: FormEvent) => {
    evento.preventDefault();
    if (accion.isPending || !documento) return;
    const datos = validar(formularioSchema);
    if (!datos) return;
    accion.mutate({ id: documento.id, cuerpo: { placa: datos.placa } }, { onError: erroresServidor });
  };

  const nombre = documento ? `${esRtm ? "de la RTM" : "del SOAT"} ${documento.etiqueta}` : "";
  return (
    <Dialogo
      abierto={documento !== null}
      titulo={`Corregir placa ${nombre}`}
      alCerrar={alCerrar}
      pie={
        resultado ? (
          <Boton onClick={alCerrar}>Cerrar</Boton>
        ) : (
          <>
            <Boton variante="secundario" onClick={alCerrar} disabled={accion.isPending}>
              Cancelar
            </Boton>
            <Boton type="submit" form="form-corregir-placa" cargando={accion.isPending} textoCargando="Guardando…">
              Corregir placa
            </Boton>
          </>
        )
      }
    >
      {resultado ? (
        <div className="flex flex-col gap-2 text-sm" role="status">
          <p>
            Listo: la placa {nombre} ahora es <strong>{resultado.placa}</strong>.
          </p>
          {resultado.sinRegistros && documento && <p>La moto {documento.placa} quedó sin registros.</p>}
        </div>
      ) : (
        <form id="form-corregir-placa" onSubmit={enviar} noValidate className="flex flex-col gap-4">
          <AvisoError error={accion.error && accion.error.status !== 422 ? accion.error : null} />
          <p className="text-sm">
            Placa actual: <strong>{documento?.placa || "sin placa"}</strong>. Escriba la placa correcta; si la moto aún no existe se crea con
            los mismos datos.
          </p>
          <CampoPlacaMoto valor={valores.placa} alCambiar={(placa) => setValores({ placa })} error={errores.placa} />
        </form>
      )}
    </Dialogo>
  );
}
