import { useEffect, useState } from "react";
import { z } from "zod";

import { CampoAreaTexto, CampoSeleccion, CampoTexto } from "../../components/ui/Campos";
import { abonoSchema, type Abono, type Moto, type Revision, type Soat } from "../../services/esquemas";
import { useAccion, useGuardar } from "../../utils/consultas";
import { formatearFecha, formatearPesos } from "../../utils/formatters";
import { DialogoFormulario } from "../formulario";
import { limpiarValor, TIPOS_ABONO } from "./FormularioAbono";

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

/** Una línea del recibo como se muestra: tipo, moto, valor, lo usado y el saldo. */
export type LineaVista = { id: number; tipo_nombre: string; placa: string; valor: number; usado: number; saldo: number };

/** Las líneas del recibo; un abono sin líneas (respuesta antigua) cuenta como una sola línea. */
export function lineasDe(abono: Abono): LineaVista[] {
  if (abono.lineas.length === 0) {
    return [{ id: 0, tipo_nombre: abono.tipo_nombre, placa: abono.placa, valor: abono.valor, usado: abono.valor_usado, saldo: abono.saldo }];
  }
  return abono.lineas.map((l) => ({ ...l, usado: abono.estado === "anulado" ? 0 : l.valor - l.saldo }));
}

/** Saldo disponible por placa (solo líneas de abonos activos con saldo). */
export function saldosPorPlaca(abonos: readonly Abono[]): Map<string, number> {
  const saldos = new Map<string, number>();
  for (const a of abonos) {
    if (a.estado !== "activo") continue;
    for (const l of lineasDe(a)) if (l.saldo > 0) saldos.set(l.placa, (saldos.get(l.placa) ?? 0) + l.saldo);
  }
  return saldos;
}

type Modo = "general" | "por_moto";
const respuestaUsoSchema = z.object({ id: z.number() });
const MODOS: readonly (readonly [Modo, string])[] = [
  ["general", "Valor general (de todos los abonos del cliente)"],
  ["por_moto", "Valor por moto"],
];

/** «150.000» → 150000; vacío → 0; texto inválido → NaN. */
function leerPesos(texto: string): number {
  const limpio = limpiarValor(texto);
  if (!limpio) return 0;
  return /^\d+$/.test(limpio) ? Number(limpio) : Number.NaN;
}

const ERROR_ESTILO = "text-xs font-semibold text-[#a3161d] dark:text-[#ff8a8f]";

/**
 * Hacer efectivo una RTM o un SOAT con los abonos del cliente. El dinero se toma con un valor general (de todos sus
 * abonos, del más antiguo al más nuevo) o con un valor por cada moto. Cualquier abono sirve para RTM o SOAT; queda
 * registrado para qué se usó y cada abono muestra lo usado y su saldo.
 */
export function DialogoHacerEfectivo({
  abierto,
  nip,
  motos,
  abonos,
  revisiones,
  soats,
  alCerrar,
}: {
  abierto: boolean;
  nip: string;
  motos: readonly Moto[];
  abonos: readonly Abono[];
  revisiones: readonly Revision[];
  soats: readonly Soat[];
  alCerrar: () => void;
}) {
  const saldos = saldosPorPlaca(abonos);
  const disponible = [...saldos.values()].reduce((a, b) => a + b, 0);
  const [tipo, setTipo] = useState("rtm");
  const [placa, setPlaca] = useState("");
  const [documento, setDocumento] = useState("");
  const [modo, setModo] = useState<Modo>("general");
  const [valor, setValor] = useState("");
  const [porMoto, setPorMoto] = useState<Record<string, string>>({});
  const [observacion, setObservacion] = useState("");
  const [errores, setErrores] = useState<Record<string, string | undefined>>({});
  const guardar = useGuardar("abonos/hacer-efectivo", respuestaUsoSchema, { invalidar: ["ficha", "abonos"], alExito: alCerrar });
  const { reset } = guardar;

  useEffect(() => {
    if (!abierto) return;
    reset();
    setTipo("rtm");
    setPlaca(motos[0]?.placa ?? "");
    setDocumento("");
    setModo("general");
    setValor("");
    setPorMoto({});
    setObservacion("");
    setErrores({});
  }, [abierto, motos, reset]);

  const documentos =
    tipo === "rtm"
      ? revisiones.filter((r) => r.placa === placa && r.certificado !== null).map((r) => ({ valor: r.certificado ?? "", texto: `${r.certificado} · ${formatearFecha(r.fecha_certificado)}` }))
      : soats.filter((s) => s.placa === placa).map((s) => ({ valor: s.soat, texto: `${s.soat} · ${formatearFecha(s.fecha_soat)}` }));
  const totalPorMoto = [...saldos.keys()].reduce((suma, p) => suma + (leerPesos(porMoto[p] ?? "") || 0), 0);
  const servidor = guardar.error?.erroresDeCampo() ?? {};
  const errorPorMoto = errores.por_moto ?? servidor.por_moto;

  const validar = (): Record<string, unknown> | null => {
    const nuevos: Record<string, string> = {};
    const cuerpo: Record<string, unknown> = { contacto: nip, tipo, placa };
    if (documento) cuerpo.documento = documento;
    cuerpo.modo = modo;
    if (!placa) nuevos.placa = "Elija la moto.";
    if (modo === "general") {
      const pesos = leerPesos(valor);
      if (!pesos || Number.isNaN(pesos)) nuevos.valor = "Escriba un valor mayor que cero, sin puntos.";
      else if (pesos > disponible) nuevos.valor = `No puede pasar de ${formatearPesos(disponible)}.`;
      cuerpo.valor = pesos;
    } else {
      const filas: { placa: string; valor: number }[] = [];
      for (const [p, saldo] of saldos) {
        const pesos = leerPesos(porMoto[p] ?? "");
        // Un valor negativo o con letras no es válido: solo pesos enteros mayores que cero y hasta el saldo de la moto.
        if (Number.isNaN(pesos)) nuevos[`moto-${p}`] = "Escriba un valor mayor que cero, sin puntos.";
        else if (pesos > saldo) nuevos[`moto-${p}`] = `No puede pasar de ${formatearPesos(saldo)}.`;
        else if (pesos > 0) filas.push({ placa: p, valor: pesos });
      }
      if (!filas.length && !Object.keys(nuevos).length) nuevos.por_moto = "Escriba el valor a usar de al menos una moto.";
      cuerpo.por_moto = filas;
    }
    if (observacion.trim()) cuerpo.observacion = observacion.trim();
    setErrores(nuevos);
    return Object.keys(nuevos).length ? null : cuerpo;
  };

  const enviar = () => {
    const cuerpo = validar();
    if (cuerpo) guardar.mutate(cuerpo);
  };

  return (
    <DialogoFormulario
      abierto={abierto}
      titulo="Hacer efectivo los abonos"
      alCerrar={alCerrar}
      alEnviar={enviar}
      enviando={guardar.isPending}
      error={guardar.error}
      textoEnviar="Hacer efectivo"
    >
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <CampoSeleccion
          etiqueta="Usado para"
          value={tipo}
          onChange={(e) => {
            setTipo(e.target.value);
            setDocumento("");
          }}
          opciones={TIPOS_ABONO}
          obligatorio
        />
        <CampoSeleccion
          etiqueta="Moto que paga"
          value={placa}
          onChange={(e) => {
            setPlaca(e.target.value);
            setDocumento("");
          }}
          error={errores.placa ?? servidor.placa}
          opciones={motos.map((m) => ({ valor: m.placa, texto: m.placa }))}
          obligatorio
        />
        <CampoSeleccion
          etiqueta="Documento pagado"
          value={documento}
          onChange={(e) => setDocumento(e.target.value)}
          error={servidor.documento}
          vacio="Sin especificar"
          opciones={documentos}
        />
      </div>
      <fieldset className="glass-subtle flex flex-col gap-3 rounded-xl p-3">
        <legend className="px-1 text-sm font-semibold">De dónde se toma el dinero</legend>
        <div className="flex flex-wrap gap-4">
          {MODOS.map(([id, texto]) => (
            <label key={id} className="flex min-h-[44px] items-center gap-2 text-sm">
              <input type="radio" name="modo-efectivo" value={id} checked={modo === id} onChange={() => setModo(id)} />
              {texto}
            </label>
          ))}
        </div>
        {modo === "general" ? (
          <CampoTexto
            etiqueta="Valor a usar"
            inputMode="numeric"
            value={valor}
            onChange={(e) => setValor(e.target.value)}
            error={errores.valor ?? servidor.valor}
            ayuda={`Disponible: ${formatearPesos(disponible)}`}
            obligatorio
          />
        ) : (
          <>
            {[...saldos].map(([p, saldo]) => (
              <CampoTexto
                key={p}
                etiqueta={`Valor a usar de ${p}`}
                inputMode="numeric"
                value={porMoto[p] ?? ""}
                onChange={(e) => setPorMoto((v) => ({ ...v, [p]: e.target.value }))}
                error={errores[`moto-${p}`]}
                ayuda={`Disponible: ${formatearPesos(saldo)}`}
              />
            ))}
            <p className="text-sm font-semibold" aria-live="polite">
              Total a usar: {formatearPesos(totalPorMoto)}
            </p>
            {errorPorMoto && (
              <p role="alert" className={ERROR_ESTILO}>
                {errorPorMoto}
              </p>
            )}
          </>
        )}
      </fieldset>
      <CampoAreaTexto etiqueta="Observación" value={observacion} onChange={(e) => setObservacion(e.target.value)} error={servidor.observacion} />
    </DialogoFormulario>
  );
}
