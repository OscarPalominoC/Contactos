import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Bike, ClipboardCheck, Loader2, Pencil, PiggyBank, ShieldCheck, Unlink } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Link, useParams } from "react-router-dom";

import { useSesion } from "../../app/sesion";
import { AvisoError } from "../../components/ui/Aviso";
import { Boton } from "../../components/ui/Boton";
import { Dialogo } from "../../components/ui/Dialogo";
import { EnlaceWhatsApp } from "../../components/ui/EnlaceWhatsApp";
import { EstadoVacio } from "../../components/ui/EstadoVacio";
import { InsigniaContacto, InsigniaDocumento, InsigniaLlamada } from "../../components/ui/Insignias";
import { Detalles, EncabezadoPagina, Tarjeta } from "../../components/ui/Pagina";
import type { ApiError } from "../../services/apiClient";
import { fichaSchema, type Moto } from "../../services/esquemas";
import { obtener } from "../../services/recursos";
import { cumpleanos, formatearDocumento, formatearFecha, formatearFechaHora, formatearTelefono } from "../../utils/formatters";
import { useTitulo } from "../../utils/hooks";
import { FormularioAbono } from "../abonos/FormularioAbono";
import { TarjetaAbonos } from "../abonos/TarjetaAbonos";
import { DialogoDesasociar } from "../motos/DialogoDesasociar";
import { FormularioMotoDialogo } from "../motos/FormularioMoto";
import { useAccionesDocumentos } from "../revisiones/AccionesDocumentos";
import { FormularioRevision } from "../revisiones/FormularioRevision";
import { FormularioSoat } from "../soat/FormularioSoat";
import { FormularioContactoDialogo } from "./FormularioContacto";
import { ObservacionesFicha } from "./ObservacionesFicha";
import { PreferenciasFicha } from "./PreferenciasFicha";
import { nombresFaltantes } from "./sarlaft";

function TablaSimple({ titulo, encabezados, filas }: { titulo: string; encabezados: string[]; filas: ReactNode[][] }) {
  if (filas.length === 0) return <EstadoVacio titulo={`Sin ${titulo.toLowerCase()} registradas`} />;
  return (
    <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={titulo}>
      <table className="tabla">
        <caption className="sr-only">{titulo}</caption>
        <thead>
          <tr>
            {encabezados.map((e) => (
              <th key={e} scope="col">
                {e}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {filas.map((fila, i) => (
            <tr key={i}>
              {fila.map((celda, j) => (
                <td key={j}>{celda}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function PaginaFichaContacto() {
  const { nip = "" } = useParams();
  const { puede } = useSesion();
  const [editando, setEditando] = useState(false);
  const [nuevaMoto, setNuevaMoto] = useState(false);
  const [rtmDe, setRtmDe] = useState<string | null>(null);
  const [soatDe, setSoatDe] = useState<string | null>(null);
  const [nuevoAbono, setNuevoAbono] = useState(false);
  const [editandoMoto, setEditandoMoto] = useState<Moto | undefined>();
  const [desasociando, setDesasociando] = useState<{ placa: string; propietario: string } | null>(null);
  const [avisoCerrado, setAvisoCerrado] = useState(false);
  const { accionesRtm, accionesSoat, dialogos } = useAccionesDocumentos();
  const consulta = useQuery({
    queryKey: ["ficha", nip],
    queryFn: ({ signal }) => obtener(`/contactos/${encodeURIComponent(nip)}/ficha`, fichaSchema, signal),
  });
  const ficha = consulta.data;
  useTitulo(ficha ? `Ficha de ${ficha.contacto.nombre}` : "Ficha del contacto");

  if (consulta.isPending) {
    return (
      <div role="status" className="flex items-center gap-2 p-8">
        <Loader2 aria-hidden="true" className="giro" /> Cargando ficha…
      </div>
    );
  }
  if (consulta.error || !ficha) return <AvisoError error={consulta.error as ApiError} />;
  const { contacto } = ficha;
  const sinMotos = ficha.motos.length === 0;
  const avisoSarlaft = contacto.sarlaft_faltantes.length > 0 && !avisoCerrado && !editando;
  const textoObs = (texto: string) => <span className="whitespace-pre-line">{texto || "—"}</span>;

  return (
    <>
      <Link to="/contactos" className="enlace mb-4 inline-flex items-center gap-1">
        <ArrowLeft aria-hidden="true" size={16} /> Volver a contactos
      </Link>
      <EncabezadoPagina
        titulo={contacto.nombre}
        descripcion={`Documento ${formatearDocumento(contacto.nip)}`}
        acciones={
          <div className="flex flex-wrap gap-2">
            {puede("vehiculos.add_moto") && (
              <Boton variante="secundario" onClick={() => setNuevaMoto(true)} icono={<Bike aria-hidden="true" size={18} />}>
                Agregar moto
              </Boton>
            )}
            {puede("abonos.add_abono") && (
              <Boton
                variante="secundario"
                onClick={() => setNuevoAbono(true)}
                disabled={sinMotos}
                title={sinMotos ? "Primero agregue una moto." : undefined}
                icono={<PiggyBank aria-hidden="true" size={18} />}
              >
                Crear abono
              </Boton>
            )}
            {puede("contactos.change_contacto") && (
              <Boton onClick={() => setEditando(true)} icono={<Pencil aria-hidden="true" size={18} />}>
                Editar contacto
              </Boton>
            )}
          </div>
        }
      />
      <div className="flex flex-col gap-6">
        <Tarjeta titulo="Datos del contacto">
          <Detalles
            items={[
              { termino: "Estado", valor: <InsigniaContacto estado={contacto.estado} /> },
              {
                termino: "Celular",
                valor: (
                  <span className="inline-flex items-center gap-2">
                    {formatearTelefono(contacto.celular)}
                    <EnlaceWhatsApp celular={contacto.celular} />
                  </span>
                ),
              },
              {
                termino: "Teléfono",
                valor: (
                  <span className="inline-flex items-center gap-2">
                    {formatearTelefono(contacto.telefono)}
                    <EnlaceWhatsApp celular={contacto.telefono} />
                  </span>
                ),
              },
              { termino: "Correo", valor: contacto.correo || "—" },
              { termino: "Dirección", valor: contacto.direccion || "—" },
              { termino: "Cumpleaños", valor: cumpleanos(contacto.dia_nac, contacto.mes_nac) },
              { termino: "Registrado", valor: formatearFechaHora(contacto.fecha_registro) },
              { termino: "Registrado por", valor: contacto.usuario || "—" },
            ]}
          />
          <ObservacionesFicha contacto={contacto} />
          <PreferenciasFicha contacto={contacto} />
        </Tarjeta>
        <Tarjeta titulo={`Motos (${ficha.motos.length})`}>
          <TablaSimple
            titulo="Motos"
            encabezados={["Placa", "Marca", "Línea", "Modelo", "Acciones"]}
            filas={ficha.motos.map((m) => [
              <Link key="p" to={`/motos/${m.placa}`} className="enlace">
                {m.placa}
              </Link>,
              m.marca,
              m.linea || "—",
              m.modelo || "—",
              puede("vehiculos.change_moto") ? (
                <div key="a" className="flex flex-wrap gap-1">
                  {puede("revisiones.add_revision") && (
                    <Boton
                      variante="texto"
                      onClick={() => setRtmDe(m.placa)}
                      aria-label={`Agregar RTM a la moto ${m.placa}`}
                      icono={<ClipboardCheck aria-hidden="true" size={18} />}
                    >
                      RTM
                    </Boton>
                  )}
                  {puede("revisiones.add_soat") && (
                    <Boton
                      variante="texto"
                      onClick={() => setSoatDe(m.placa)}
                      aria-label={`Agregar SOAT a la moto ${m.placa}`}
                      icono={<ShieldCheck aria-hidden="true" size={18} />}
                    >
                      SOAT
                    </Boton>
                  )}
                  <Boton variante="texto" onClick={() => setEditandoMoto(m)} aria-label={`Editar moto ${m.placa}`} icono={<Pencil aria-hidden="true" size={18} />}>
                    Editar
                  </Boton>
                  <Boton
                    variante="texto"
                    onClick={() => setDesasociando({ placa: m.placa, propietario: contacto.nombre })}
                    aria-label={`Desasociar moto ${m.placa}`}
                    icono={<Unlink aria-hidden="true" size={18} />}
                  >
                    Desasociar
                  </Boton>
                </div>
              ) : (
                "—"
              ),
            ])}
          />
        </Tarjeta>
        <Tarjeta titulo="Revisiones técnico-mecánicas">
          <TablaSimple
            titulo="Revisiones"
            encabezados={["Certificado", "Placa", "Fecha", "Vence", "Estado", "Acciones"]}
            filas={ficha.revisiones.map((r) => [
              r.certificado ?? "—",
              r.placa,
              formatearFecha(r.fecha_certificado),
              formatearFecha(r.fecha_venc_certificado),
              <InsigniaDocumento key="e" estado={r.estado_actual} />,
              accionesRtm(r),
            ])}
          />
        </Tarjeta>
        <Tarjeta titulo="SOAT">
          <TablaSimple
            titulo="Pólizas SOAT"
            encabezados={["Póliza", "Placa", "Fecha", "Vence", "Estado", "Acciones"]}
            filas={ficha.soats.map((s) => [
              s.soat,
              s.placa ?? "—",
              formatearFecha(s.fecha_soat),
              formatearFecha(s.fecha_venc_soat),
              <InsigniaDocumento key="e" estado={s.estado_actual} />,
              accionesSoat(s),
            ])}
          />
        </Tarjeta>
        {puede("abonos.view_abono") && <TarjetaAbonos nip={contacto.nip} motos={ficha.motos} abonos={ficha.abonos} revisiones={ficha.revisiones} soats={ficha.soats} />}
        <Tarjeta titulo="Llamadas">
          <div className="flex flex-col gap-6">
            <section aria-label="Llamadas de cumpleaños">
              <h3 className="mb-2 font-bold">Cumpleaños</h3>
              <TablaSimple
                titulo="Llamadas de cumpleaños"
                encabezados={["Fecha", "Estado", "Intentos", "Observación", "Usuario"]}
                filas={ficha.llamadas_cumpleanos.map((l) => [
                  formatearFechaHora(l.fecha),
                  <InsigniaLlamada key="e" estado={l.estado} />,
                  l.num_llamadas,
                  textoObs(l.observacion),
                  l.usuario || "—",
                ])}
              />
            </section>
            <section aria-label="Llamadas de RTM">
              <h3 className="mb-2 font-bold">RTM</h3>
              <TablaSimple
                titulo="Llamadas de RTM"
                encabezados={["Fecha objetivo", "Placa", "Estado", "Intentos", "Observación"]}
                filas={ficha.llamadas_rtm.map((l) => [
                  formatearFecha(l.fecha),
                  l.placa,
                  <InsigniaLlamada key="e" estado={l.estado} />,
                  l.num_llamadas,
                  textoObs(l.observacion),
                ])}
              />
            </section>
            <section aria-label="Llamadas de SOAT">
              <h3 className="mb-2 font-bold">SOAT</h3>
              <TablaSimple
                titulo="Llamadas de SOAT"
                encabezados={["Fecha objetivo", "Placa", "Estado", "Intentos", "Observación"]}
                filas={ficha.llamadas_soat.map((l) => [
                  formatearFecha(l.fecha),
                  l.placa,
                  <InsigniaLlamada key="e" estado={l.estado} />,
                  l.num_llamadas,
                  textoObs(l.observacion),
                ])}
              />
            </section>
          </div>
        </Tarjeta>
      </div>
      <Dialogo
        abierto={avisoSarlaft}
        titulo="Actualización SARLAFT pendiente"
        alCerrar={() => setAvisoCerrado(true)}
        pie={
          <>
            <Boton variante="secundario" onClick={() => setAvisoCerrado(true)}>
              Más tarde
            </Boton>
            {puede("contactos.change_contacto") && (
              <Boton
                onClick={() => {
                  setAvisoCerrado(true);
                  setEditando(true);
                }}
              >
                Actualizar ahora
              </Boton>
            )}
          </>
        }
      >
        <p>
          Debe actualizar la información del cliente debido al SARLAFT. Mientras tanto no se le puede registrar una RTM a su nombre.
        </p>
        <p className="mt-2 text-sm">
          <strong>Faltan:</strong> {nombresFaltantes(contacto.sarlaft_faltantes)}.
        </p>
      </Dialogo>
      <FormularioContactoDialogo contacto={editando ? contacto : undefined} alCerrar={() => setEditando(false)} />
      <FormularioMotoDialogo
        moto={nuevaMoto ? null : undefined}
        cliente={{ nip: contacto.nip, nombre: contacto.nombre, celular: contacto.celular }}
        alCerrar={() => setNuevaMoto(false)}
      />
      <FormularioRevision revision={rtmDe ? null : undefined} placaFija={rtmDe ?? undefined} alCerrar={() => setRtmDe(null)} />
      <FormularioSoat soat={soatDe ? null : undefined} placaFija={soatDe ?? undefined} alCerrar={() => setSoatDe(null)} />
      <FormularioAbono abierto={nuevoAbono} cliente={contacto} motos={ficha.motos} alCerrar={() => setNuevoAbono(false)} />
      <FormularioMotoDialogo moto={editandoMoto} alCerrar={() => setEditandoMoto(undefined)} />
      <DialogoDesasociar moto={desasociando} alCerrar={() => setDesasociando(null)} />
      {dialogos}
    </>
  );
}
