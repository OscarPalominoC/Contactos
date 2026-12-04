import { Ban, Pencil, Plus, Search } from "lucide-react";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { useSesion } from "../../app/sesion";
import { Boton } from "../../components/ui/Boton";
import { CampoSeleccion, CampoTexto } from "../../components/ui/Campos";
import { Confirmacion } from "../../components/ui/Dialogo";
import { EnlaceContacto, EnlacePlaca } from "../../components/ui/Enlaces";
import { EstadoVacio } from "../../components/ui/EstadoVacio";
import { InsigniaDocumento } from "../../components/ui/Insignias";
import { EncabezadoPagina, Tarjeta } from "../../components/ui/Pagina";
import { TablaPaginada, type Columna } from "../../components/ui/TablaPaginada";
import { revisionSchema, type Revision } from "../../services/esquemas";
import { useAccion, useLista } from "../../utils/consultas";
import { formatearFecha } from "../../utils/formatters";
import { MINIMO_BUSQUEDA, useRetardo, useTitulo } from "../../utils/hooks";
import { FormularioRevision } from "./FormularioRevision";

export const OPCIONES_ESTADO_FILTRO = [
  { valor: "VIGENTE", texto: "Vigente" },
  { valor: "VENCIDO", texto: "Vencido" },
  { valor: "DUPLICADO", texto: "Duplicado" },
  { valor: "ANULADO", texto: "Anulado" },
];

export { OPCIONES_ESTADO_EDITABLE } from "./FormularioRevision";

/** Filtros iniciales tomados de la URL (enlaces del tablero). */
export function useFiltrosUrl() {
  const [params] = useSearchParams();
  return {
    estado: params.get("estado") ?? "",
    desde: params.get("vence_desde") ?? "",
    hasta: params.get("vence_hasta") ?? "",
  };
}

export function PaginaRevisiones() {
  useTitulo("Revisiones RTM");
  const { puede } = useSesion();
  const inicial = useFiltrosUrl();
  const [busqueda, setBusqueda] = useState("");
  const [estado, setEstado] = useState(inicial.estado);
  const [desde, setDesde] = useState(inicial.desde);
  const [hasta, setHasta] = useState(inicial.hasta);
  const [editando, setEditando] = useState<Revision | null | undefined>(undefined);
  const [anulando, setAnulando] = useState<Revision | null>(null);
  const q = useRetardo(busqueda).trim();
  // Solo búsqueda: placa o certificado, o un rango de vencimiento (como el que llega desde el tablero).
  const buscando = q.length >= MINIMO_BUSQUEDA || Boolean(desde || hasta);
  const lista = useLista("revisiones", revisionSchema, { q, estado, vence_desde: desde, vence_hasta: hasta }, 25, { habilitada: buscando });
  const { reiniciarPagina } = lista;
  useEffect(() => reiniciarPagina(), [q, estado, desde, hasta, reiniciarPagina]);
  const anular = useAccion("revisiones", "anular", revisionSchema, { invalidar: ["tablero", "ficha"], alExito: () => setAnulando(null) });

  const columnas: Columna<Revision>[] = [
    { clave: "placa", titulo: "Placa", celda: (r) => <EnlacePlaca placa={r.placa} /> },
    { clave: "fecha", titulo: "Vigencia", celda: (r) => formatearFecha(r.fecha_certificado ?? r.fecha_revision), ordenable: "fecha_certificado" },
    { clave: "vence", titulo: "Vencimiento", celda: (r) => formatearFecha(r.fecha_venc_certificado), ordenable: "fecha_venc_certificado" },
    { clave: "resultado", titulo: "Resultado", celda: (r) => (r.resultado === "RECHAZADA" ? "Rechazada" : "Aprobada") },
    { clave: "estado", titulo: "Estado", celda: (r) => <InsigniaDocumento estado={r.estado_actual} /> },
    { clave: "propietario", titulo: "Propietario", celda: (r) => <EnlaceContacto nip={r.propietario_nip} nombre={r.propietario_nombre} /> },
    {
      clave: "acciones",
      titulo: "Acciones",
      celda: (r) =>
        puede("revisiones.change_revision") && r.estado !== "ANULADO" ? (
          <div className="flex flex-wrap gap-1">
            <Boton
              variante="texto"
              onClick={() => setEditando(r)}
              aria-label={`Editar revisión de ${r.placa} que vence el ${formatearFecha(r.fecha_venc_certificado)}`}
              icono={<Pencil aria-hidden="true" size={18} />}
            >
              Editar
            </Boton>
            <Boton
              variante="texto"
              onClick={() => setAnulando(r)}
              aria-label={`Anular revisión de ${r.placa} que vence el ${formatearFecha(r.fecha_venc_certificado)}`}
              icono={<Ban aria-hidden="true" size={18} />}
            >
              Anular
            </Boton>
          </div>
        ) : (
          "—"
        ),
    },
  ];

  return (
    <>
      <EncabezadoPagina
        titulo="Revisiones RTM"
        descripcion="Revisiones técnico-mecánicas y de gases."
        acciones={
          puede("revisiones.add_revision") && (
            <Boton onClick={() => setEditando(null)} icono={<Plus aria-hidden="true" size={18} />}>
              Registrar revisión
            </Boton>
          )
        }
      />
      <Tarjeta>
        <div role="search" className="mb-4 grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          <CampoTexto
            etiqueta="Buscar por placa o certificado"
            type="search"
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
            ayuda={`Al menos ${MINIMO_BUSQUEDA} caracteres.`}
          />
          <CampoSeleccion etiqueta="Estado" value={estado} onChange={(e) => setEstado(e.target.value)} vacio="Todos" opciones={OPCIONES_ESTADO_FILTRO} />
          <CampoTexto etiqueta="Vence desde" type="date" value={desde} onChange={(e) => setDesde(e.target.value)} />
          <CampoTexto etiqueta="Vence hasta" type="date" value={hasta} onChange={(e) => setHasta(e.target.value)} />
        </div>
        {!buscando ? (
          <EstadoVacio
            titulo="Busque una revisión"
            descripcion="Escriba la placa o el número de certificado, o elija un rango de vencimiento. Para ver el vehículo, haga clic en la placa."
            accion={<Search aria-hidden="true" className="texto-secundario" />}
          />
        ) : (
          <TablaPaginada
            titulo="Revisiones"
            columnas={columnas}
            datos={lista.data}
            cargando={lista.isFetching}
            error={lista.error}
            claveFila={(r) => String(r.id)}
            pagina={lista.pagina}
            alCambiarPagina={lista.setPagina}
            orden={lista.orden}
            alOrdenar={lista.setOrden}
          />
        )}
      </Tarjeta>
      <FormularioRevision revision={editando} alCerrar={() => setEditando(undefined)} />
      <Confirmacion
        abierto={anulando !== null}
        titulo="Anular revisión"
        mensaje={
          <p>
            ¿Anular la revisión <strong>{anulando?.certificado ?? "sin certificado"}</strong> de la placa <strong>{anulando?.placa}</strong>? El registro
            se conserva marcado como anulado.
          </p>
        }
        textoConfirmar="Anular"
        cargando={anular.isPending}
        alConfirmar={() => anulando && anular.mutate({ id: anulando.id })}
        alCerrar={() => setAnulando(null)}
      />
    </>
  );
}
