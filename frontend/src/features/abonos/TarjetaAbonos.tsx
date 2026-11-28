import { Ban, CheckCircle2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { useSesion } from "../../app/sesion";
import { Boton } from "../../components/ui/Boton";
import { EstadoVacio } from "../../components/ui/EstadoVacio";
import { Tarjeta } from "../../components/ui/Pagina";
import type { Abono, Revision, Soat } from "../../services/esquemas";
import { formatearFechaHora, formatearPesos } from "../../utils/formatters";
import { DialogoAnularAbono, DialogoUsarAbono } from "./DialogosAbono";

/** Historial de abonos del contacto, agrupado por moto. */
export function TarjetaAbonos({ abonos, revisiones, soats }: { abonos: readonly Abono[]; revisiones: readonly Revision[]; soats: readonly Soat[] }) {
  const { puede } = useSesion();
  const [usando, setUsando] = useState<Abono | undefined>();
  const [anulando, setAnulando] = useState<Abono | undefined>();
  const porPlaca = new Map<string, Abono[]>();
  for (const abono of abonos) porPlaca.set(abono.placa, [...(porPlaca.get(abono.placa) ?? []), abono]);

  return (
    <Tarjeta titulo={`Abonos (${abonos.length})`}>
      {abonos.length === 0 && <EstadoVacio titulo="Sin abonos registrados" />}
      <div className="flex flex-col gap-6">
        {[...porPlaca].map(([placa, lista]) => (
          <section key={placa} aria-label={`Abonos de ${placa}`}>
            <h3 className="mb-2 font-bold">{placa}</h3>
            <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={`Tabla de abonos de ${placa}`}>
              <table className="tabla">
                <thead>
                  <tr>
                    {["Recibo", "Fecha", "Tipo", "Valor", "Estado", "Acciones"].map((e) => (
                      <th key={e} scope="col">
                        {e}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {lista.map((a) => (
                    <tr key={a.consecutivo}>
                      <td>
                        <Link className="enlace" to={`/abonos/${a.consecutivo}/recibo`} aria-label={`Ver recibo ${a.consecutivo}`}>
                          No. {a.consecutivo}
                        </Link>
                      </td>
                      <td>{formatearFechaHora(a.fecha)}</td>
                      <td>{a.tipo_nombre}</td>
                      <td>{formatearPesos(a.valor)}</td>
                      <td>{a.estado_nombre}</td>
                      <td>
                        {a.estado === "activo" && (
                          <div className="flex flex-wrap gap-1">
                            {puede("abonos.usar_abono") && (
                              <Boton
                                variante="texto"
                                onClick={() => setUsando(a)}
                                aria-label={`Marcar abono ${a.consecutivo} como usado`}
                                icono={<CheckCircle2 aria-hidden="true" size={18} />}
                              >
                                Usar
                              </Boton>
                            )}
                            {puede("abonos.anular_abono") && (
                              <Boton variante="texto" onClick={() => setAnulando(a)} aria-label={`Anular abono ${a.consecutivo}`} icono={<Ban aria-hidden="true" size={18} />}>
                                Anular
                              </Boton>
                            )}
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        ))}
      </div>
      <DialogoUsarAbono abono={usando} revisiones={revisiones} soats={soats} alCerrar={() => setUsando(undefined)} />
      <DialogoAnularAbono abono={anulando} alCerrar={() => setAnulando(undefined)} />
    </Tarjeta>
  );
}
