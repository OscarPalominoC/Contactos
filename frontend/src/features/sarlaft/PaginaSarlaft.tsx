import { useMutation } from "@tanstack/react-query";
import { CheckCircle2, Download, FileSearch } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { z } from "zod";

import { AvisoError } from "../../components/ui/Aviso";
import { Boton } from "../../components/ui/Boton";
import { CampoTexto } from "../../components/ui/Campos";
import { Confirmacion } from "../../components/ui/Dialogo";
import { EncabezadoPagina, Tarjeta } from "../../components/ui/Pagina";
import { ApiError, apiClient, normalizarError } from "../../services/apiClient";
import { formatearDocumento, hoyBogota } from "../../utils/formatters";
import { useTitulo } from "../../utils/hooks";
import { nombresFaltantes } from "../contactos/sarlaft";

const revisionSarlaftSchema = z.object({
  total: z.number(),
  completos: z.number(),
  incompletos: z.array(z.object({ nip: z.string(), nombre: z.string(), faltantes: z.array(z.string()) })),
});
type RevisionSarlaft = z.infer<typeof revisionSarlaftSchema>;
type Periodo = { desde: string; hasta: string };

/** «2026-11» → del 1 al último día de ese mes. */
export function rangoDelMes(mes: string): Periodo {
  const [ano, numero] = mes.split("-").map(Number) as [number, number];
  const ultimo = new Date(Date.UTC(ano, numero, 0)).getUTCDate();
  return { desde: `${mes}-01`, hasta: `${mes}-${String(ultimo).padStart(2, "0")}` };
}

async function descargar(periodo: Periodo): Promise<boolean> {
  try {
    const { data } = await apiClient.get("/contactos/sarlaft/exportar", { params: periodo, responseType: "blob" });
    const url = URL.createObjectURL(data as Blob);
    const enlace = document.createElement("a");
    enlace.href = url;
    enlace.download = `SARLAFT_${periodo.desde}_${periodo.hasta}.xlsx`;
    enlace.click();
    URL.revokeObjectURL(url);
    return true;
  } catch (error) {
    throw error instanceof ApiError ? error : normalizarError(error);
  }
}

/** Solo administrador: personas de las RTM del período en la planilla oficial SARLAFT (excepción a RN-12). */
export function PaginaSarlaft() {
  useTitulo("Exportar SARLAFT");
  const [modo, setModo] = useState<"mes" | "rango">("mes");
  const [mes, setMes] = useState(hoyBogota().slice(0, 7));
  const [rango, setRango] = useState<Periodo>({ desde: "", hasta: "" });
  const [confirmando, setConfirmando] = useState(false);
  const periodo: Periodo | null = modo === "mes" ? (/^\d{4}-\d{2}$/.test(mes) ? rangoDelMes(mes) : null) : rango.desde && rango.hasta ? rango : null;

  const revision = useMutation<RevisionSarlaft, ApiError, Periodo>({
    mutationFn: async (p) => {
      const { data } = await apiClient.get("/contactos/sarlaft/revision", { params: p }).catch((e: unknown) => {
        throw e instanceof ApiError ? e : normalizarError(e);
      });
      return revisionSarlaftSchema.parse(data);
    },
  });
  const exportar = useMutation<boolean, ApiError, Periodo>({ mutationFn: descargar });
  const cambiarPeriodo = () => {
    revision.reset();
    exportar.reset();
  };
  const resultado = revision.data;
  const errores = revision.error?.erroresDeCampo() ?? {};

  const pedirExportacion = () => {
    if (!periodo || !resultado) return;
    if (resultado.incompletos.length > 0) setConfirmando(true);
    else exportar.mutate(periodo);
  };

  return (
    <>
      <EncabezadoPagina
        titulo="Exportar SARLAFT"
        descripcion="Planilla de contrapartes con las personas que trajeron una moto a RTM en el período (formato oficial con sus listas)."
      />
      <div className="flex flex-col gap-6">
        <Tarjeta titulo="Período">
          <fieldset className="mb-4 flex flex-wrap gap-4">
            <legend className="sr-only">Tipo de período</legend>
            <label className="casilla">
              <input
                type="radio"
                name="modo"
                checked={modo === "mes"}
                onChange={() => {
                  setModo("mes");
                  cambiarPeriodo();
                }}
              />
              Por mes
            </label>
            <label className="casilla">
              <input
                type="radio"
                name="modo"
                checked={modo === "rango"}
                onChange={() => {
                  setModo("rango");
                  cambiarPeriodo();
                }}
              />
              Rango de fechas
            </label>
          </fieldset>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            {modo === "mes" ? (
              <CampoTexto
                etiqueta="Mes"
                type="month"
                value={mes}
                onChange={(e) => {
                  setMes(e.target.value);
                  cambiarPeriodo();
                }}
                error={errores.desde ?? errores.hasta}
              />
            ) : (
              <>
                <CampoTexto
                  etiqueta="Desde"
                  type="date"
                  value={rango.desde}
                  onChange={(e) => {
                    setRango((r) => ({ ...r, desde: e.target.value }));
                    cambiarPeriodo();
                  }}
                  error={errores.desde}
                />
                <CampoTexto
                  etiqueta="Hasta"
                  type="date"
                  value={rango.hasta}
                  onChange={(e) => {
                    setRango((r) => ({ ...r, hasta: e.target.value }));
                    cambiarPeriodo();
                  }}
                  error={errores.hasta}
                />
              </>
            )}
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            <Boton
              variante="secundario"
              onClick={() => periodo && revision.mutate(periodo)}
              disabled={!periodo}
              cargando={revision.isPending}
              textoCargando="Revisando…"
              icono={<FileSearch aria-hidden="true" size={18} />}
            >
              Revisar
            </Boton>
            <Boton
              onClick={pedirExportacion}
              disabled={!resultado || resultado.total === 0}
              cargando={exportar.isPending}
              textoCargando="Generando…"
              icono={<Download aria-hidden="true" size={18} />}
            >
              Exportar SARLAFT
            </Boton>
          </div>
          {revision.error && revision.error.status !== 422 && <AvisoError error={revision.error} />}
          {exportar.error && <AvisoError error={exportar.error} />}
        </Tarjeta>
        {resultado && (
          <Tarjeta titulo="Revisión">
            <p role="status" className="mb-4">
              {resultado.total === 0
                ? "No hay RTM en el período."
                : `${resultado.total} personas con RTM en el período: ${resultado.completos} con el SARLAFT completo y ${resultado.incompletos.length} incompletas (no se exportan).`}
            </p>
            {resultado.total > 0 && resultado.incompletos.length === 0 && (
              <p className="flex items-center gap-2">
                <CheckCircle2 aria-hidden="true" size={18} /> Todos los contactos del período tienen el SARLAFT completo.
              </p>
            )}
            {resultado.incompletos.length > 0 && (
              <div className="overflow-x-auto" tabIndex={0} role="region" aria-label="Incompletos">
                <table className="tabla">
                  <caption className="mb-2 text-left font-semibold">Contactos con el SARLAFT incompleto</caption>
                  <thead>
                    <tr>
                      <th scope="col">Contacto</th>
                      <th scope="col">Documento</th>
                      <th scope="col">Faltan</th>
                    </tr>
                  </thead>
                  <tbody>
                    {resultado.incompletos.map((c) => (
                      <tr key={c.nip}>
                        <td>
                          <Link className="enlace" to={`/contactos/${encodeURIComponent(c.nip)}`}>
                            {c.nombre}
                          </Link>
                        </td>
                        <td>{formatearDocumento(c.nip)}</td>
                        <td>{nombresFaltantes(c.faltantes)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Tarjeta>
        )}
      </div>
      <Confirmacion
        abierto={confirmando}
        titulo="Exportar con contactos incompletos"
        mensaje={`${resultado?.incompletos.length ?? 0} contacto${resultado?.incompletos.length === 1 ? "" : "s"} con el SARLAFT incompleto no se incluirá${resultado?.incompletos.length === 1 ? "" : "n"} en la planilla. Puede completarlos y revisar de nuevo.`}
        textoConfirmar="Exportar de todos modos"
        cargando={exportar.isPending}
        alConfirmar={() => {
          setConfirmando(false);
          if (periodo) exportar.mutate(periodo);
        }}
        alCerrar={() => setConfirmando(false)}
      />
    </>
  );
}
