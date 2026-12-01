import { useQuery } from "@tanstack/react-query";
import { Loader2, Printer } from "lucide-react";
import { useState } from "react";

import { AvisoError } from "../../components/ui/Aviso";
import { Boton } from "../../components/ui/Boton";
import { EncabezadoPagina, Tarjeta } from "../../components/ui/Pagina";
import { SelectorRangoFechas, type RangoFechas } from "../../components/ui/SelectorRangoFechas";
import type { ApiError } from "../../services/apiClient";
import { apiClient, normalizarError } from "../../services/apiClient";
import { informeAbonosSchema, type InformeAbonos } from "../../services/esquemas";
import { formatearDocumento, formatearFecha, formatearFechaHora, formatearPesos, hoyBogota } from "../../utils/formatters";
import { useTitulo } from "../../utils/hooks";
import { lineasDe } from "./DialogosAbono";

async function consultarInforme(rango: RangoFechas, signal: AbortSignal): Promise<InformeAbonos> {
  try {
    const { data } = await apiClient.get("/abonos/informe", { params: { desde: rango.desde, hasta: rango.hasta }, signal });
    return informeAbonosSchema.parse(data);
  } catch (error) {
    throw normalizarError(error);
  }
}

function FilaResumen({ texto, total }: { texto: string; total: { cantidad: number; valor: number } }) {
  return (
    <tr>
      <th scope="row" className="py-1 text-left font-normal">
        {texto}
      </th>
      <td className="py-1 text-right">{total.cantidad}</td>
      <td className="py-1 text-right">{formatearPesos(total.valor)}</td>
    </tr>
  );
}

function Informe({ informe }: { informe: InformeAbonos }) {
  const { empresa, resumen } = informe;
  return (
    <article aria-label="Informe de abonos" className="recibo-imprimible rounded-xl border bg-white p-6 text-black">
      <header className="flex flex-wrap items-start justify-between gap-4 border-b pb-3">
        <div>
          <p className="text-xl font-extrabold">{empresa.nombre}</p>
          <p className="text-sm">NIT {empresa.nit}</p>
          <p className="text-sm">
            {empresa.direccion} · {empresa.ciudad}
          </p>
        </div>
        <div className="text-right">
          <p className="text-lg font-extrabold">INFORME DE ABONOS</p>
          <p className="text-sm">
            Del {formatearFecha(informe.desde)} al {formatearFecha(informe.hasta)}
          </p>
        </div>
      </header>

      <h2 className="mt-4 mb-2 font-bold">Resumen</h2>
      <table aria-label="Resumen" className="w-full max-w-xl text-sm">
        <thead>
          <tr className="border-b">
            <th scope="col" className="py-1 text-left">
              Concepto
            </th>
            <th scope="col" className="py-1 text-right">
              Cantidad
            </th>
            <th scope="col" className="py-1 text-right">
              Valor
            </th>
          </tr>
        </thead>
        <tbody>
          <FilaResumen texto="Abonos recibidos" total={resumen.recibidos} />
          <FilaResumen texto="Recibidos para RTM" total={resumen.recibidos_por_tipo.rtm} />
          <FilaResumen texto="Recibidos para SOAT" total={resumen.recibidos_por_tipo.soat} />
          <FilaResumen texto="Abonos anulados" total={resumen.anulados} />
          <FilaResumen texto="Abonos usados" total={resumen.usados} />
          <FilaResumen texto="Usados para RTM" total={resumen.usados_por_tipo.rtm} />
          <FilaResumen texto="Usados para SOAT" total={resumen.usados_por_tipo.soat} />
          <FilaResumen texto="Saldo pendiente por usar" total={resumen.saldo_pendiente} />
        </tbody>
      </table>
      <p className="mt-1 text-xs">El saldo pendiente es el de hoy, de todos los abonos activos; lo demás es del período.</p>

      <h2 className="mt-6 mb-2 font-bold">Abonos recibidos en el período</h2>
      <div className="overflow-x-auto">
        <table aria-label="Abonos recibidos" className="tabla w-full text-sm">
          <thead>
            <tr>
              {["Recibo", "Fecha", "Cliente", "Cédula", "Placa", "Tipo", "Valor", "Usado", "Saldo", "Estado"].map((e) => (
                <th key={e} scope="col">
                  {e}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {informe.abonos.map((a) => (
              <tr key={a.consecutivo}>
                <td>No. {a.consecutivo}</td>
                <td>{formatearFechaHora(a.fecha)}</td>
                <td>{a.nombre_cliente}</td>
                <td>{formatearDocumento(a.cedula)}</td>
                <td>{[...new Set(lineasDe(a).map((l) => l.placa))].join(", ")}</td>
                <td>{[...new Set(lineasDe(a).map((l) => (l.tipo_nombre === "SOAT" ? "SOAT" : "RTM")))].join(" y ")}</td>
                <td>{formatearPesos(a.valor)}</td>
                <td>{formatearPesos(a.valor_usado)}</td>
                <td>{formatearPesos(a.saldo)}</td>
                <td>{a.estado_nombre}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {informe.abonos.length === 0 && <p className="mt-2 text-sm">Sin abonos en el período.</p>}

      <h2 className="mt-6 mb-2 font-bold">Abonos usados en el período</h2>
      <div className="overflow-x-auto">
        <table aria-label="Abonos usados" className="tabla w-full text-sm">
          <thead>
            <tr>
              {["Fecha", "Cliente", "Usado para", "Documento", "Recibos tomados", "Valor", "Usuario"].map((e) => (
                <th key={e} scope="col">
                  {e}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {informe.usos.map((u) => (
              <tr key={u.id}>
                <td>{formatearFechaHora(u.fecha)}</td>
                <td>{u.nombre_cliente}</td>
                <td>
                  {u.tipo === "rtm" ? "RTM" : "SOAT"} de {u.placa}
                </td>
                <td>{u.documento || "—"}</td>
                <td>{u.detalles.map((d) => `No. ${d.consecutivo}: ${formatearPesos(d.valor)}`).join(" · ")}</td>
                <td>{formatearPesos(u.valor)}</td>
                <td>{u.usado_por || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {informe.usos.length === 0 && <p className="mt-2 text-sm">Sin usos en el período.</p>}
    </article>
  );
}

/** Solo administrador: abonos recibidos y usados del período, para imprimir (excepción a RN-12, auditada). */
export function PaginaInformeAbonos() {
  useTitulo("Informe de abonos");
  const hoy = hoyBogota();
  const porDefecto = { desde: `${hoy.slice(0, 7)}-01`, hasta: hoy };
  const [rango, setRango] = useState<RangoFechas>(porDefecto);
  const completo = Boolean(rango.desde && rango.hasta);
  const consulta = useQuery<InformeAbonos, ApiError>({
    queryKey: ["abonos", "informe", rango.desde, rango.hasta],
    queryFn: ({ signal }) => consultarInforme(rango, signal),
    enabled: completo,
  });

  return (
    <>
      <EncabezadoPagina
        titulo="Informe de abonos"
        descripcion="Resumen y detalle de los abonos recibidos y usados en el período. Queda registro en la auditoría."
        acciones={
          <Boton onClick={() => window.print()} disabled={!consulta.data} icono={<Printer aria-hidden="true" size={18} />}>
            Imprimir
          </Boton>
        }
      />
      <Tarjeta titulo="Período" className="no-imprimir mb-4">
        <div role="search" aria-label="Período del informe" className="grid grid-cols-1 items-end gap-4 md:grid-cols-3">
          <SelectorRangoFechas desde={rango.desde} hasta={rango.hasta} alCambiar={(r) => setRango(r.desde || r.hasta ? r : porDefecto)} leyenda="Período del informe" />
        </div>
      </Tarjeta>
      {!completo && <p className="text-sm">Elija la fecha inicial y la final.</p>}
      {completo && consulta.isPending && (
        <div role="status" className="flex items-center gap-2 p-8">
          <Loader2 aria-hidden="true" className="giro" /> Cargando informe…
        </div>
      )}
      {consulta.error && <AvisoError error={consulta.error} />}
      {consulta.data && <Informe informe={consulta.data} />}
    </>
  );
}
