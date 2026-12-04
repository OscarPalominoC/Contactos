import { Ban, Pencil, Replace, RotateCcw } from "lucide-react";
import { useState, type ReactNode } from "react";

import { useSesion } from "../../app/sesion";
import { Boton } from "../../components/ui/Boton";
import { Confirmacion } from "../../components/ui/Dialogo";
import { revisionSchema, soatSchema, type Revision, type Soat } from "../../services/esquemas";
import { useAccion } from "../../utils/consultas";
import { FormularioSoat } from "../soat/FormularioSoat";
import { DialogoReingreso } from "./DialogoReingreso";
import { DialogoCorregirPlaca, type DocumentoPlaca } from "./DialogoCorregirPlaca";
import { FormularioRevision } from "./FormularioRevision";

function Botones({
  nombre,
  alEditar,
  alCorregirPlaca,
  alAnular,
  alReingresar,
}: {
  nombre: string;
  alReingresar?: () => void;
  alEditar: () => void;
  alCorregirPlaca: () => void;
  alAnular: () => void;
}) {
  return (
    <div className="flex flex-wrap gap-1">
      <Boton variante="texto" onClick={alEditar} aria-label={`Editar ${nombre}`} icono={<Pencil aria-hidden="true" size={18} />}>
        Editar
      </Boton>
      <Boton
        variante="texto"
        onClick={alCorregirPlaca}
        aria-label={`Corregir placa de ${nombre}`}
        icono={<Replace aria-hidden="true" size={18} />}
      >
        Corregir placa
      </Boton>
      {alReingresar && (
        <Boton variante="texto" onClick={alReingresar} aria-label={`Reingreso de ${nombre}`} icono={<RotateCcw aria-hidden="true" size={18} />}>
          Reingreso
        </Boton>
      )}
      <Boton variante="texto" onClick={alAnular} aria-label={`Anular ${nombre}`} icono={<Ban aria-hidden="true" size={18} />}>
        Anular
      </Boton>
    </div>
  );
}

/**
 * Editar, corregir la placa y anular RTM y SOAT desde otras vistas (ficha del contacto, detalle de la moto).
 * Devuelve los botones de cada fila y los diálogos, que se ponen una vez en la página.
 */
export function useAccionesDocumentos(): {
  accionesRtm: (r: Revision) => ReactNode;
  accionesSoat: (s: Soat) => ReactNode;
  dialogos: ReactNode;
} {
  const { puede } = useSesion();
  const [editandoRtm, setEditandoRtm] = useState<Revision | undefined>();
  const [editandoSoat, setEditandoSoat] = useState<Soat | undefined>();
  const [corrigiendoPlaca, setCorrigiendoPlaca] = useState<DocumentoPlaca | null>(null);
  const [reingresando, setReingresando] = useState<Revision | null>(null);
  const [anulandoRtm, setAnulandoRtm] = useState<Revision | null>(null);
  const [anulandoSoat, setAnulandoSoat] = useState<Soat | null>(null);
  const invalidar = ["tablero", "ficha"];
  const anularRtm = useAccion("revisiones", "anular", revisionSchema, { invalidar, alExito: () => setAnulandoRtm(null) });
  const anularSoat = useAccion("soats", "anular", soatSchema, { invalidar, alExito: () => setAnulandoSoat(null) });

  const accionesRtm = (r: Revision) =>
    puede("revisiones.change_revision") && r.estado !== "ANULADO" ? (
      <Botones
        nombre={r.resultado === "RECHAZADA" ? `revisión rechazada de ${r.placa}` : `revisión ${r.certificado ?? "sin certificado"}`}
        alEditar={() => setEditandoRtm(r)}
        alReingresar={r.reingreso_disponible ? () => setReingresando(r) : undefined}
        alCorregirPlaca={() => setCorrigiendoPlaca({ recurso: "revisiones", id: r.id, etiqueta: r.certificado ?? "sin certificado", placa: r.placa })}
        alAnular={() => setAnulandoRtm(r)}
      />
    ) : (
      "—"
    );
  const accionesSoat = (s: Soat) =>
    puede("revisiones.change_soat") && s.estado !== "ANULADO" ? (
      <Botones
        nombre={`SOAT ${s.soat}`}
        alEditar={() => setEditandoSoat(s)}
        alCorregirPlaca={() => setCorrigiendoPlaca({ recurso: "soats", id: s.soat, etiqueta: s.soat, placa: s.placa ?? "" })}
        alAnular={() => setAnulandoSoat(s)}
      />
    ) : (
      "—"
    );

  const dialogos = (
    <>
      <FormularioRevision revision={editandoRtm} alCerrar={() => setEditandoRtm(undefined)} />
      <FormularioSoat soat={editandoSoat} alCerrar={() => setEditandoSoat(undefined)} />
      <DialogoReingreso revision={reingresando} alCerrar={() => setReingresando(null)} />
      <DialogoCorregirPlaca documento={corrigiendoPlaca} alCerrar={() => setCorrigiendoPlaca(null)} />
      <Confirmacion
        abierto={anulandoRtm !== null}
        titulo="Anular revisión"
        mensaje={
          <p>
            ¿Anular la revisión <strong>{anulandoRtm?.certificado ?? "sin certificado"}</strong> de la placa <strong>{anulandoRtm?.placa}</strong>? El
            registro se conserva marcado como anulado.
          </p>
        }
        textoConfirmar="Anular"
        cargando={anularRtm.isPending}
        alConfirmar={() => anulandoRtm && anularRtm.mutate({ id: anulandoRtm.id })}
        alCerrar={() => setAnulandoRtm(null)}
      />
      <Confirmacion
        abierto={anulandoSoat !== null}
        titulo="Anular SOAT"
        mensaje={
          <p>
            ¿Anular la póliza <strong>{anulandoSoat?.soat}</strong>? El registro se conserva marcado como anulado.
          </p>
        }
        textoConfirmar="Anular"
        cargando={anularSoat.isPending}
        alConfirmar={() => anulandoSoat && anularSoat.mutate({ id: anulandoSoat.soat })}
        alCerrar={() => setAnulandoSoat(null)}
      />
    </>
  );
  return { accionesRtm, accionesSoat, dialogos };
}
