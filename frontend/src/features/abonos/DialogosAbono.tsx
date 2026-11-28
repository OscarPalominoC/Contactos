import { useEffect, useState } from "react";

import { CampoAreaTexto, CampoSeleccion } from "../../components/ui/Campos";
import { abonoSchema, type Abono, type Revision, type Soat } from "../../services/esquemas";
import { useAccion } from "../../utils/consultas";
import { formatearFecha } from "../../utils/formatters";
import { DialogoFormulario } from "../formulario";

/** Anulación con motivo obligatorio (el abono no se borra). */
export function DialogoAnularAbono({ abono, alCerrar }: { abono: Abono | undefined; alCerrar: () => void }) {
  const [motivo, setMotivo] = useState("");
  const [error, setError] = useState<string | undefined>();
  const anular = useAccion("abonos", "anular", abonoSchema, { invalidar: ["ficha"], alExito: alCerrar });
  const { reset } = anular;

  useEffect(() => {
    if (!abono) return;
    setMotivo("");
    setError(undefined);
    reset();
  }, [abono, reset]);

  const enviar = () => {
    if (!abono) return;
    if (!motivo.trim()) return setError("Escriba el motivo de la anulación.");
    anular.mutate({ id: String(abono.consecutivo), cuerpo: { motivo: motivo.trim() } }, { onError: (e) => setError(e.erroresDeCampo().motivo) });
  };

  return (
    <DialogoFormulario
      abierto={Boolean(abono)}
      titulo={`Anular abono ${abono?.consecutivo ?? ""}`}
      alCerrar={alCerrar}
      alEnviar={enviar}
      enviando={anular.isPending}
      error={anular.error}
      textoEnviar="Anular"
    >
      <p className="text-sm">El recibo queda anulado con su número; no se borra ni se devuelve dinero.</p>
      <CampoAreaTexto etiqueta="Motivo" value={motivo} onChange={(e) => setMotivo(e.target.value)} error={error} obligatorio />
    </DialogoFormulario>
  );
}

/** El cliente usó el abono para pagar la RTM o el SOAT de esa moto (el documento pagado es opcional). */
export function DialogoUsarAbono({
  abono,
  revisiones,
  soats,
  alCerrar,
}: {
  abono: Abono | undefined;
  revisiones: readonly Revision[];
  soats: readonly Soat[];
  alCerrar: () => void;
}) {
  const [documento, setDocumento] = useState("");
  const [observacion, setObservacion] = useState("");
  const usar = useAccion("abonos", "usar", abonoSchema, { invalidar: ["ficha"], alExito: alCerrar });
  const { reset } = usar;

  useEffect(() => {
    if (!abono) return;
    setDocumento("");
    setObservacion("");
    reset();
  }, [abono, reset]);

  const esRtm = abono?.tipo === "rtm";
  const opciones = esRtm
    ? revisiones.filter((r) => r.placa === abono?.placa).map((r) => ({ valor: r.certificado, texto: `${r.certificado} · ${formatearFecha(r.fecha_certificado)}` }))
    : soats.filter((s) => s.placa === abono?.placa).map((s) => ({ valor: s.soat, texto: `${s.soat} · ${formatearFecha(s.fecha_soat)}` }));
  const errores = usar.error?.erroresDeCampo() ?? {};

  const enviar = () => {
    if (!abono) return;
    const cuerpo: Record<string, unknown> = {};
    if (documento) cuerpo[esRtm ? "revision" : "soat"] = documento;
    if (observacion.trim()) cuerpo.observacion = observacion.trim();
    usar.mutate({ id: String(abono.consecutivo), cuerpo });
  };

  return (
    <DialogoFormulario
      abierto={Boolean(abono)}
      titulo={`Usar abono ${abono?.consecutivo ?? ""}`}
      alCerrar={alCerrar}
      alEnviar={enviar}
      enviando={usar.isPending}
      error={usar.error}
      textoEnviar="Marcar como usado"
    >
      <CampoSeleccion
        etiqueta={esRtm ? "RTM pagada" : "SOAT pagado"}
        value={documento}
        onChange={(e) => setDocumento(e.target.value)}
        error={errores.revision ?? errores.soat}
        vacio="Sin especificar"
        opciones={opciones}
      />
      <CampoAreaTexto etiqueta="Observación" value={observacion} onChange={(e) => setObservacion(e.target.value)} error={errores.observacion} />
    </DialogoFormulario>
  );
}
