import { Ban, Pencil, Plus, Search } from "lucide-react";
import { useEffect, useState } from "react";

import { useSesion } from "../../app/sesion";
import { Boton } from "../../components/ui/Boton";
import { CampoSeleccion, CampoTexto } from "../../components/ui/Campos";
import { Confirmacion } from "../../components/ui/Dialogo";
import { EnlaceContacto, EnlacePlaca } from "../../components/ui/Enlaces";
import { EstadoVacio } from "../../components/ui/EstadoVacio";
import { InsigniaDocumento } from "../../components/ui/Insignias";
import { EncabezadoPagina, Tarjeta } from "../../components/ui/Pagina";
import { TablaPaginada, type Columna } from "../../components/ui/TablaPaginada";
import { soatSchema, type Soat } from "../../services/esquemas";
import { useAccion, useLista } from "../../utils/consultas";
import { formatearFecha } from "../../utils/formatters";
import { MINIMO_BUSQUEDA, useRetardo, useTitulo } from "../../utils/hooks";
import { FormularioSoat } from "./FormularioSoat";
import { OPCIONES_ESTADO_FILTRO, useFiltrosUrl } from "../revisiones/PaginaRevisiones";

export function PaginaSoat() {
  useTitulo("SOAT");
  const { puede } = useSesion();
  const inicial = useFiltrosUrl();
  const [busqueda, setBusqueda] = useState("");
  const [estado, setEstado] = useState(inicial.estado);
  const [desde, setDesde] = useState(inicial.desde);
  const [hasta, setHasta] = useState(inicial.hasta);
  const [editando, setEditando] = useState<Soat | null | undefined>(undefined);
  const [anulando, setAnulando] = useState<Soat | null>(null);
  const q = useRetardo(busqueda).trim();
  // Solo búsqueda: placa o póliza, o un rango de vencimiento (como el que llega desde el tablero).
  const buscando = q.length >= MINIMO_BUSQUEDA || Boolean(desde || hasta);
  const lista = useLista("soats", soatSchema, { q, estado, vence_desde: desde, vence_hasta: hasta }, 25, { habilitada: buscando });
  const { reiniciarPagina } = lista;
  useEffect(() => reiniciarPagina(), [q, estado, desde, hasta, reiniciarPagina]);
  const anular = useAccion("soats", "anular", soatSchema, { invalidar: ["tablero", "ficha"], alExito: () => setAnulando(null) });

  const columnas: Columna<Soat>[] = [
    { clave: "placa", titulo: "Placa", celda: (s) => <EnlacePlaca placa={s.placa} /> },
    { clave: "fecha", titulo: "Vigencia", celda: (s) => formatearFecha(s.fecha_soat), ordenable: "fecha_soat" },
    { clave: "vence", titulo: "Vencimiento", celda: (s) => formatearFecha(s.fecha_venc_soat), ordenable: "fecha_venc_soat" },
    { clave: "estado", titulo: "Estado", celda: (s) => <InsigniaDocumento estado={s.estado_actual} /> },
    { clave: "propietario", titulo: "Propietario", celda: (s) => <EnlaceContacto nip={s.propietario_nip} nombre={s.propietario_nombre} /> },
    {
      clave: "acciones",
      titulo: "Acciones",
      celda: (s) =>
        puede("revisiones.change_soat") && s.estado !== "ANULADO" ? (
          <div className="flex flex-wrap gap-1">
            <Boton
              variante="texto"
              onClick={() => setEditando(s)}
              aria-label={`Editar SOAT de ${s.placa ?? "placa sin registrar"} que vence el ${formatearFecha(s.fecha_venc_soat)}`}
              icono={<Pencil aria-hidden="true" size={18} />}
            >
              Editar
            </Boton>
            <Boton
              variante="texto"
              onClick={() => setAnulando(s)}
              aria-label={`Anular SOAT de ${s.placa ?? "placa sin registrar"} que vence el ${formatearFecha(s.fecha_venc_soat)}`}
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
        titulo="SOAT"
        descripcion="Pólizas del seguro obligatorio."
        acciones={
          puede("revisiones.add_soat") && (
            <Boton onClick={() => setEditando(null)} icono={<Plus aria-hidden="true" size={18} />}>
              Registrar SOAT
            </Boton>
          )
        }
      />
      <Tarjeta>
        <div role="search" className="mb-4 grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          <CampoTexto
            etiqueta="Buscar por placa o póliza"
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
            titulo="Busque un SOAT"
            descripcion="Escriba la placa o el número de póliza, o elija un rango de vencimiento. Para ver el vehículo, haga clic en la placa."
            accion={<Search aria-hidden="true" className="texto-secundario" />}
          />
        ) : (
          <TablaPaginada
            titulo="Pólizas SOAT"
            columnas={columnas}
            datos={lista.data}
            cargando={lista.isFetching}
            error={lista.error}
            claveFila={(s) => s.soat}
            pagina={lista.pagina}
            alCambiarPagina={lista.setPagina}
            orden={lista.orden}
            alOrdenar={lista.setOrden}
          />
        )}
      </Tarjeta>
      <FormularioSoat soat={editando} alCerrar={() => setEditando(undefined)} />
      <Confirmacion
        abierto={anulando !== null}
        titulo="Anular SOAT"
        mensaje={
          <p>
            ¿Anular la póliza <strong>{anulando?.soat}</strong>? El registro se conserva marcado como anulado.
          </p>
        }
        textoConfirmar="Anular"
        cargando={anular.isPending}
        alConfirmar={() => anulando && anular.mutate({ id: anulando.soat })}
        alCerrar={() => setAnulando(null)}
      />
    </>
  );
}
