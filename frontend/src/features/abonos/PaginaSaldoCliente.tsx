import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Loader2, Printer } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { AvisoError } from "../../components/ui/Aviso";
import { Boton } from "../../components/ui/Boton";
import { EncabezadoPagina } from "../../components/ui/Pagina";
import type { ApiError } from "../../services/apiClient";
import { saldoClienteSchema } from "../../services/esquemas";
import { obtener } from "../../services/recursos";
import { formatearDocumento, formatearFechaHora, formatearPesos, formatearTelefono } from "../../utils/formatters";
import { useTitulo } from "../../utils/hooks";
import { lineasDe } from "./DialogosAbono";
import { textoUso } from "./TarjetaAbonos";

/**
 * Saldo de abonos de un cliente para imprimir y entregarle (excepción a RN-12 aprobada el 2026-11-30).
 * Muestra el saldo de hoy (total y por moto) y el historial de recibos con sus líneas y usos. Cada consulta queda
 * en la auditoría.
 */
export function PaginaSaldoCliente() {
  const { nip = "" } = useParams();
  useTitulo("Saldo de abonos del cliente");
  const consulta = useQuery({
    queryKey: ["abonos", "saldo-cliente", nip],
    queryFn: ({ signal }) => obtener(`/abonos/saldo-cliente/${encodeURIComponent(nip)}`, saldoClienteSchema, signal),
  });

  if (consulta.isPending) {
    return (
      <div role="status" className="flex items-center gap-2 p-8">
        <Loader2 aria-hidden="true" className="giro" /> Cargando saldo…
      </div>
    );
  }
  if (consulta.error || !consulta.data) return <AvisoError error={consulta.error as ApiError} />;
  const datos = consulta.data;
  const { empresa, contacto } = datos;

  return (
    <>
      <Link to={`/contactos/${encodeURIComponent(contacto.nip)}`} className="enlace no-imprimir mb-4 inline-flex items-center gap-1">
        <ArrowLeft aria-hidden="true" size={16} /> Volver a la ficha del cliente
      </Link>
      <EncabezadoPagina
        titulo={`Saldo de abonos de ${contacto.nombre}`}
        descripcion="Para entregar al cliente o compartir dentro de la empresa."
        acciones={
          <Boton onClick={() => window.print()} icono={<Printer aria-hidden="true" size={18} />}>
            Imprimir
          </Boton>
        }
      />
      <article aria-label="Saldo de abonos" className="recibo-imprimible mx-auto max-w-3xl rounded-xl border bg-white p-6 text-black">
        <header className="flex flex-wrap items-start justify-between gap-4 border-b pb-3">
          <div>
            <p className="text-xl font-extrabold">{empresa.nombre}</p>
            <p className="text-sm">NIT {empresa.nit}</p>
            <p className="text-sm">
              {empresa.direccion} · {empresa.ciudad}
            </p>
            <p className="text-sm">
              {empresa.telefonos && `Tels ${empresa.telefonos} · `}Cel {empresa.celular}
            </p>
          </div>
          <div className="text-right">
            <p className="text-lg font-extrabold">SALDO DE ABONOS</p>
            <p className="text-sm">{formatearFechaHora(datos.generado_en)}</p>
            <p className="text-sm">Generado por {datos.generado_por}</p>
          </div>
        </header>

        <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 py-3 text-sm">
          <dt className="font-semibold">Cliente:</dt>
          <dd>{contacto.nombre}</dd>
          <dt className="font-semibold">Cédula:</dt>
          <dd>{formatearDocumento(contacto.nip)}</dd>
          <dt className="font-semibold">Celular:</dt>
          <dd>{formatearTelefono(contacto.celular)}</dd>
        </dl>

        <h2 className="mt-2 mb-2 font-bold">Saldo disponible</h2>
        {datos.saldo_por_moto.length === 0 ? (
          <p className="text-sm">El cliente no tiene saldo disponible en abonos.</p>
        ) : (
          <table aria-label="Saldo por moto" className="w-full max-w-md text-sm">
            <thead>
              <tr className="border-b">
                <th scope="col" className="py-1 text-left">Placa</th>
                <th scope="col" className="py-1 text-right">Saldo</th>
              </tr>
            </thead>
            <tbody>
              {datos.saldo_por_moto.map((fila) => (
                <tr key={fila.placa}>
                  <th scope="row" className="py-1 text-left font-normal">{fila.placa}</th>
                  <td className="py-1 text-right">{formatearPesos(fila.saldo)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <p className="mt-2 text-base font-extrabold">Saldo total: {formatearPesos(datos.saldo_total)}</p>

        <h2 className="mt-6 mb-2 font-bold">Recibos de abono</h2>
        {datos.abonos.length === 0 ? (
          <p className="text-sm">Sin recibos de abono.</p>
        ) : (
          <table aria-label="Recibos de abono" className="w-full text-sm">
            <thead>
              <tr className="border-b">
                <th scope="col" className="py-1 text-left">Recibo</th>
                <th scope="col" className="py-1 text-left">Fecha</th>
                <th scope="col" className="py-1 text-left">Detalle</th>
                <th scope="col" className="py-1 text-right">Valor</th>
                <th scope="col" className="py-1 text-right">Saldo</th>
                <th scope="col" className="py-1 text-left">Estado</th>
                <th scope="col" className="py-1 text-left">Para qué se usó</th>
              </tr>
            </thead>
            <tbody>
              {datos.abonos.map((a) => (
                <tr key={a.consecutivo} className="border-b align-top">
                  <td className="py-1">No. {a.consecutivo}</td>
                  <td className="py-1">{formatearFechaHora(a.fecha)}</td>
                  <td className="py-1">
                    <ul>
                      {lineasDe(a).map((l) => (
                        <li key={l.id}>
                          {l.tipo_nombre === "SOAT" ? "SOAT" : "RTM"} {l.placa}: {formatearPesos(l.valor)}
                        </li>
                      ))}
                    </ul>
                  </td>
                  <td className="py-1 text-right">{formatearPesos(a.valor)}</td>
                  <td className="py-1 text-right">{formatearPesos(a.saldo)}</td>
                  <td className="py-1">{a.estado_nombre}</td>
                  <td className="py-1">
                    {a.usos.length ? (
                      <ul>
                        {a.usos.map((u, i) => (
                          <li key={`${u.uso}-${i}`}>{textoUso(u)}</li>
                        ))}
                      </ul>
                    ) : (
                      "—"
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </article>
    </>
  );
}
