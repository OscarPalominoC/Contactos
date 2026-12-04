import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Loader2, Printer } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { archivoMarca } from "../../app/marca";
import { AvisoError } from "../../components/ui/Aviso";
import { Boton } from "../../components/ui/Boton";
import { EncabezadoPagina } from "../../components/ui/Pagina";
import type { ApiError } from "../../services/apiClient";
import { reciboAbonoSchema } from "../../services/esquemas";
import { obtener } from "../../services/recursos";
import { formatearDocumentoConPuntos, formatearFecha, formatearPesos } from "../../utils/formatters";
import { useTitulo } from "../../utils/hooks";

/** «ABC12D, XYZ98E»: valores sin repetir ni vacíos. */
function unicos(valores: string[]): string {
  return [...new Set(valores.filter(Boolean))].join(", ");
}

/** Recibo de abono igual al físico de CHECK LTDA. Se imprime con el navegador (solo se imprime el recibo). */
export function PaginaReciboAbono() {
  const { consecutivo = "" } = useParams();
  useTitulo(`Recibo de abono ${consecutivo}`);
  const consulta = useQuery({
    queryKey: ["abonos", "recibo", consecutivo],
    queryFn: ({ signal }) => obtener(`/abonos/${encodeURIComponent(consecutivo)}/recibo`, reciboAbonoSchema, signal),
  });

  if (consulta.isPending) {
    return (
      <div role="status" className="flex items-center gap-2 p-8">
        <Loader2 aria-hidden="true" className="giro" /> Cargando recibo…
      </div>
    );
  }
  if (consulta.error || !consulta.data) return <AvisoError error={consulta.error as ApiError} />;
  const { empresa, abono, leyenda } = consulta.data;
  const lineas = abono.lineas;
  const sello = abono.estado === "anulado" ? "ANULADO" : abono.estado === "usado" ? "USADO" : null;

  return (
    <>
      <Link to={`/contactos/${encodeURIComponent(abono.nip_contacto)}`} className="enlace no-imprimir mb-4 inline-flex items-center gap-1">
        <ArrowLeft aria-hidden="true" size={16} /> Volver a la ficha del cliente
      </Link>
      <EncabezadoPagina
        titulo={`Recibo de abono No. ${abono.consecutivo}`}
        descripcion={`${abono.lineas.length > 1 ? `${abono.lineas.length} líneas` : abono.tipo_nombre} · ${abono.estado_nombre}`}
        acciones={
          <Boton onClick={() => window.print()} icono={<Printer aria-hidden="true" size={18} />}>
            Imprimir
          </Boton>
        }
      />
      <article aria-label="Recibo de abono" className="recibo-imprimible relative isolate mx-auto max-w-2xl rounded-xl border bg-white p-6 text-black">
        {/* Marca de agua: logo de la sede (Check Motos o Motoestética), decorativo; también sale al imprimir. */}
        <img src={archivoMarca("logo.png")} alt="" aria-hidden="true" className="recibo-marca-agua" />
        {sello && (
          <p aria-label={`Recibo ${sello.toLowerCase()}`} className="recibo-sello">
            {sello}
          </p>
        )}
        <header className="flex flex-wrap items-start justify-between gap-4 border-b pb-3">
          <div>
            <p className="text-xl font-extrabold">{empresa.nombre}</p>
            <p className="text-sm">NIT {empresa.nit}</p>
            <p className="text-sm">{empresa.direccion}</p>
            <p className="text-sm">{empresa.ciudad}</p>
            {/* Motoestética no tiene teléfonos fijos: la línea no se imprime. */}
            {empresa.telefonos && <p className="text-sm">Tels {empresa.telefonos}</p>}
            <p className="text-sm">Cel {empresa.celular}</p>
          </div>
          <div className="text-right">
            <p className="text-sm font-semibold">RECIBO DE ABONO</p>
            <p className="text-2xl font-extrabold">No. {abono.consecutivo}</p>
            <p className="text-sm">Fecha: {formatearFecha(abono.fecha.slice(0, 10))}</p>
            <p className="text-sm">Sede: {abono.sede_nombre}</p>
          </div>
        </header>
        <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 py-3 text-sm">
          <dt className="font-semibold">Nombre:</dt>
          <dd>{abono.nombre_cliente}</dd>
          <dt className="font-semibold">Cédula:</dt>
          <dd>{formatearDocumentoConPuntos(abono.cedula)}</dd>
          <dt className="font-semibold">Placa:</dt>
          <dd>{unicos(lineas.map((l) => l.placa)) || abono.placa}</dd>
          <dt className="font-semibold">Tipo vehículo:</dt>
          <dd>{unicos(lineas.map((l) => l.tipo_vehiculo)) || abono.tipo_vehiculo || "—"}</dd>
        </dl>
        {lineas.length > 1 && (
          <table aria-label="Detalle del abono" className="mb-2 w-full border-t text-sm">
            <thead>
              <tr>
                <th scope="col" className="py-1 text-left">Concepto</th>
                <th scope="col" className="py-1 text-left">Placa</th>
                <th scope="col" className="py-1 text-right">Valor</th>
              </tr>
            </thead>
            <tbody>
              {lineas.map((l) => (
                <tr key={l.id}>
                  <td className="py-1">{l.tipo === "rtm" ? "R.T.M. y G." : "SOAT"}</td>
                  <td className="py-1">{l.placa}</td>
                  <td className="py-1 text-right">{formatearPesos(l.valor)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <table aria-label="Valores" className="w-full border-t text-sm">
          <tbody>
            <tr>
              <th scope="row" className="py-1 text-left">SOAT</th>
              <td className="py-1 text-right">{formatearPesos(consulta.data.valor_soat)}</td>
            </tr>
            <tr>
              <th scope="row" className="py-1 text-left">R.T.M. y G.</th>
              <td className="py-1 text-right">{formatearPesos(consulta.data.valor_rtm)}</td>
            </tr>
            <tr className="border-t font-bold">
              <th scope="row" className="py-1 text-left">Total</th>
              <td className="py-1 text-right">{formatearPesos(consulta.data.total)}</td>
            </tr>
          </tbody>
        </table>
        <p className="mt-3 text-sm">
          <span className="font-semibold">Valor en letras:</span> {abono.valor_letras}
        </p>
        {abono.estado === "anulado" && <p className="mt-2 text-sm">Motivo de anulación: {abono.motivo_anulacion}</p>}
        <p className="mt-4 border-t pt-3 text-center text-sm font-extrabold">{leyenda}</p>
      </article>
    </>
  );
}
