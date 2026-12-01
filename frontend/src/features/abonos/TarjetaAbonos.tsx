import { Ban, Pencil, Printer, Wallet } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { useSesion } from "../../app/sesion";
import { Boton } from "../../components/ui/Boton";
import { EstadoVacio } from "../../components/ui/EstadoVacio";
import { Tarjeta } from "../../components/ui/Pagina";
import type { Abono, Moto, Revision, Soat, UsoDeAbono } from "../../services/esquemas";
import { formatearFechaHora, formatearPesos } from "../../utils/formatters";
import { DialogoAnularAbono, DialogoHacerEfectivo, lineasDe, saldosPorPlaca, type LineaVista } from "./DialogosAbono";
import { FormularioAbono } from "./FormularioAbono";

/** «SOAT de ABC12D (77-SURA): $30.000»: para qué se usó y cuánto se tomó de este recibo. */
export function textoUso(uso: UsoDeAbono): string {
  return `${uso.tipo === "rtm" ? "RTM" : "SOAT"} de ${uso.placa}${uso.documento ? ` (${uso.documento})` : ""}: ${formatearPesos(uso.valor)}`;
}

type Fila = { abono: Abono; linea: LineaVista; primera: boolean };

/** Historial de abonos del contacto, agrupado por moto (cada línea del recibo en su moto), con lo usado y el saldo. */
export function TarjetaAbonos({
  nip,
  motos,
  abonos,
  revisiones,
  soats,
}: {
  nip: string;
  motos: readonly Moto[];
  abonos: readonly Abono[];
  revisiones: readonly Revision[];
  soats: readonly Soat[];
}) {
  const { puede } = useSesion();
  const [efectivo, setEfectivo] = useState(false);
  const [anulando, setAnulando] = useState<Abono | undefined>();
  const [editando, setEditando] = useState<Abono | undefined>();
  const porPlaca = new Map<string, Fila[]>();
  for (const abono of abonos) {
    lineasDe(abono).forEach((linea, i) => porPlaca.set(linea.placa, [...(porPlaca.get(linea.placa) ?? []), { abono, linea, primera: i === 0 }]));
  }
  const saldos = saldosPorPlaca(abonos);
  const disponible = [...saldos.values()].reduce((a, b) => a + b, 0);
  const sinUsar = (a: Abono) => a.estado === "activo" && a.valor_usado === 0;

  return (
    <Tarjeta titulo={`Abonos (${abonos.length})`}>
      {abonos.length === 0 && <EstadoVacio titulo="Sin abonos registrados" />}
      {abonos.length > 0 && (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm">
            Saldo disponible del cliente: <strong>{formatearPesos(disponible)}</strong>
          </p>
          <div className="flex flex-wrap gap-2">
            {puede("abonos.ver_saldo_cliente") && (
              <Link to={`/abonos/saldo/${encodeURIComponent(nip)}`} className="btn btn-secundario">
                <Printer aria-hidden="true" size={18} /> Imprimir saldo
              </Link>
            )}
            {disponible > 0 && puede("abonos.usar_abono") && (
              <Boton onClick={() => setEfectivo(true)} icono={<Wallet aria-hidden="true" size={18} />}>
                Hacer efectivo
              </Boton>
            )}
          </div>
        </div>
      )}
      <div className="flex flex-col gap-6">
        {[...porPlaca].map(([placa, filas]) => (
          <section key={placa} aria-label={`Abonos de ${placa}`}>
            <h3 className="mb-2 font-bold">
              {placa} <span className="texto-secundario text-sm font-semibold">· Saldo {formatearPesos(saldos.get(placa) ?? 0)}</span>
            </h3>
            <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={`Tabla de abonos de ${placa}`}>
              <table className="tabla">
                <thead>
                  <tr>
                    {["Recibo", "Fecha", "Tipo", "Valor", "Usado", "Saldo", "Estado", "Para qué se usó", "Acciones"].map((e) => (
                      <th key={e} scope="col">
                        {e}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {filas.map(({ abono: a, linea, primera }) => (
                    <tr key={`${a.consecutivo}-${linea.id}`}>
                      <td>
                        <Link className="enlace" to={`/abonos/${a.consecutivo}/recibo`} aria-label={`Ver recibo ${a.consecutivo}`}>
                          No. {a.consecutivo}
                        </Link>
                        {a.lineas.length > 1 && <span className="texto-secundario block text-xs">{a.lineas.length} líneas · total {formatearPesos(a.valor)}</span>}
                      </td>
                      <td>{formatearFechaHora(a.fecha)}</td>
                      <td>{linea.tipo_nombre}</td>
                      <td>{formatearPesos(linea.valor)}</td>
                      <td>{formatearPesos(linea.usado)}</td>
                      <td>{formatearPesos(linea.saldo)}</td>
                      <td>{a.estado_nombre}</td>
                      <td>
                        {primera && a.usos.length ? (
                          <ul className="flex flex-col gap-1">
                            {a.usos.map((u, i) => (
                              <li key={`${u.uso}-${i}`}>{textoUso(u)}</li>
                            ))}
                          </ul>
                        ) : (
                          "—"
                        )}
                      </td>
                      <td>
                        <div className="flex flex-wrap gap-1">
                          {primera && sinUsar(a) && puede("abonos.change_abono") && (
                            <Boton variante="texto" onClick={() => setEditando(a)} aria-label={`Editar abono ${a.consecutivo}`} icono={<Pencil aria-hidden="true" size={18} />}>
                              Editar
                            </Boton>
                          )}
                          {primera && sinUsar(a) && puede("abonos.anular_abono") && (
                            <Boton variante="texto" onClick={() => setAnulando(a)} aria-label={`Anular abono ${a.consecutivo}`} icono={<Ban aria-hidden="true" size={18} />}>
                              Anular
                            </Boton>
                          )}
                          {!(primera && sinUsar(a) && (puede("abonos.change_abono") || puede("abonos.anular_abono"))) && "—"}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        ))}
      </div>
      <DialogoHacerEfectivo
        abierto={efectivo}
        nip={nip}
        motos={motos}
        abonos={abonos}
        revisiones={revisiones}
        soats={soats}
        alCerrar={() => setEfectivo(false)}
      />
      <DialogoAnularAbono abono={anulando} alCerrar={() => setAnulando(undefined)} />
      <FormularioAbono
        abierto={Boolean(editando)}
        cliente={{ nip: editando?.cedula ?? nip, nombre: editando?.nombre_cliente ?? "" }}
        motos={motos}
        abono={editando}
        alCerrar={() => setEditando(undefined)}
      />
    </Tarjeta>
  );
}
