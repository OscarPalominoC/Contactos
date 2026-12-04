import { useState } from "react";
import { z } from "zod";

import { useSesion } from "../../app/sesion";
import { CampoFecha } from "../../components/ui/CampoFecha";
import { CampoAreaTexto, CampoSeleccion } from "../../components/ui/Campos";
import type { ApiError } from "../../services/apiClient";
import { llamadaPlacaSchema } from "../../services/esquemas";
import { useGuardar } from "../../utils/consultas";
import { hoyBogota, normalizarPlaca } from "../../utils/formatters";
import { DialogoFormulario, erroresZod } from "../formulario";
import { camposLlamadaSchema, consultasAInvalidar, OPCIONES_ESTADO } from "../llamadas/compartido";

type Canal = "rtm" | "soat";
type Motivo = Canal | "ambos";

const CANALES: Record<Canal, { texto: string; articulo: string; recurso: string; permiso: string }> = {
  rtm: { texto: "RTM", articulo: "de la", recurso: "llamadas-rtm", permiso: "llamadas.add_llamadartm" },
  soat: { texto: "SOAT", articulo: "del", recurso: "llamadas-soat", permiso: "llamadas.add_llamadasoat" },
};

const esquema = z.object(camposLlamadaSchema);

interface Props {
  placa: string;
  /** Vencimiento de la RTM vigente de la moto (fecha objetivo por defecto); sin ella, hoy. */
  vencRtm: string | null;
  /** Vencimiento del SOAT vigente de la moto; sin él, hoy. */
  vencSoat: string | null;
  alCerrar: () => void;
}

/** Registrar una llamada de RTM, de SOAT o de ambas desde la página de una moto. */
export function DialogoLlamadaMoto({ placa, vencRtm, vencSoat, alCerrar }: Props) {
  const { puede } = useSesion();
  const permitidos = (Object.keys(CANALES) as Canal[]).filter((c) => puede(CANALES[c].permiso));
  const opciones = [
    ...permitidos.map((c) => ({ valor: c, texto: CANALES[c].texto })),
    ...(permitidos.length === 2 ? [{ valor: "ambos", texto: "Ambos" }] : []),
  ];
  const [motivo, setMotivo] = useState<Motivo>(permitidos[0] ?? "rtm");
  const [fechas, setFechas] = useState<Record<Canal, string>>({ rtm: vencRtm ?? hoyBogota(), soat: vencSoat ?? hoyBogota() });
  const [estado, setEstado] = useState("realizada");
  const [observacion, setObservacion] = useState("");
  const [errores, setErrores] = useState<Record<string, string>>({});
  const [guardadas, setGuardadas] = useState<Canal[]>([]);
  const [yaExistian, setYaExistian] = useState<Canal[]>([]);
  const [fallidas, setFallidas] = useState<Canal[]>([]);
  const [ultimoError, setUltimoError] = useState<ApiError | null>(null);

  const guardarRtm = useGuardar(CANALES.rtm.recurso, llamadaPlacaSchema, { invalidar: consultasAInvalidar(CANALES.rtm.recurso) });
  const guardarSoat = useGuardar(CANALES.soat.recurso, llamadaPlacaSchema, { invalidar: consultasAInvalidar(CANALES.soat.recurso) });
  const guardadores = { rtm: guardarRtm, soat: guardarSoat };

  const canales: Canal[] = motivo === "ambos" ? ["rtm", "soat"] : [motivo];
  const enviando = guardarRtm.isPending || guardarSoat.isPending;

  const cambiarMotivo = (nuevo: Motivo) => {
    setMotivo(nuevo);
    setErrores({});
    setFallidas([]);
    setUltimoError(null);
  };

  const enviar = async () => {
    const pendientes = canales.filter((c) => !guardadas.includes(c));
    const nuevosErrores: Record<string, string> = {};
    const cuerpos = pendientes.map((c) => {
      const resultado = esquema.safeParse({ fecha: fechas[c], estado, observacion });
      if (!resultado.success) {
        for (const [campo, mensaje] of Object.entries(erroresZod(resultado.error))) {
          nuevosErrores[campo === "fecha" ? `fecha_${c}` : campo] ??= mensaje;
        }
        return null;
      }
      return { canal: c, cuerpo: { placa: normalizarPlaca(placa), ...resultado.data } };
    });
    setErrores(nuevosErrores);
    if (Object.keys(nuevosErrores).length > 0) return;

    const logradas: Canal[] = [];
    const existentes: Canal[] = [];
    const falladas: Canal[] = [];
    let error: ApiError | null = null;
    for (const envio of cuerpos) {
      if (!envio) continue;
      try {
        await guardadores[envio.canal].mutateAsync(envio.cuerpo);
        logradas.push(envio.canal);
      } catch (e) {
        // 409: la llamada ya existe (p. ej. el servidor la copió al otro canal al registrar la primera): cuenta como guardada.
        if ((e as ApiError).status === 409) {
          logradas.push(envio.canal);
          existentes.push(envio.canal);
        } else {
          falladas.push(envio.canal);
          error = e as ApiError;
        }
      }
    }
    setGuardadas((previas) => [...previas, ...logradas]);
    setYaExistian((previas) => [...previas, ...existentes]);
    setFallidas(falladas);
    setUltimoError(error);
    if (falladas.length === 0) alCerrar();
  };

  const mostrarEstado = guardadas.length > 0 || fallidas.length > 0;

  return (
    <DialogoFormulario abierto titulo="Registrar llamada" alCerrar={alCerrar} alEnviar={() => void enviar()} enviando={enviando} error={ultimoError}>
      <CampoSeleccion
        etiqueta="Motivo"
        value={motivo}
        onChange={(e) => cambiarMotivo(e.target.value as Motivo)}
        opciones={opciones}
        disabled={guardadas.length > 0}
        ayuda={`Llamada de la moto ${placa}.`}
      />
      {canales.map((c) => (
        <CampoFecha
          key={c}
          etiqueta={motivo === "ambos" ? `Fecha objetivo ${CANALES[c].articulo} ${CANALES[c].texto} (vencimiento)` : "Fecha objetivo (vencimiento)"}
          valor={fechas[c]}
          alCambiar={(fecha) => setFechas((previas) => ({ ...previas, [c]: fecha }))}
          error={errores[`fecha_${c}`]}
          ayuda="Una llamada por placa y fecha; los intentos siguientes se agregan a la misma."
          obligatorio
        />
      ))}
      <CampoSeleccion etiqueta="Resultado" value={estado} onChange={(e) => setEstado(e.target.value)} error={errores.estado} opciones={OPCIONES_ESTADO} />
      <CampoAreaTexto
        etiqueta="Observación"
        value={observacion}
        onChange={(e) => setObservacion(e.target.value)}
        error={errores.observacion}
        maxLength={2000}
      />
      {mostrarEstado && (
        <ul role="status" className="texto-secundario text-sm">
          {canales.map((c) => (
            <li key={c}>
              {CANALES[c].texto}: {guardadas.includes(c) ? (yaExistian.includes(c) ? "ya estaba registrada." : "guardada.") : fallidas.includes(c) ? "no se guardó; pulse Guardar para reintentar." : "pendiente."}
            </li>
          ))}
        </ul>
      )}
    </DialogoFormulario>
  );
}
