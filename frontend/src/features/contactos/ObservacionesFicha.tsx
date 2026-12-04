import { Pencil, Save } from "lucide-react";
import { useState } from "react";

import { useSesion } from "../../app/sesion";
import { Boton } from "../../components/ui/Boton";
import { CampoAreaTexto } from "../../components/ui/Campos";
import { contactoSchema, type Contacto } from "../../services/esquemas";
import { useGuardar } from "../../utils/consultas";

const MAXIMO = 500;

/**
 * Observaciones libres del contacto en la ficha, aparte de «Editar contacto».
 * Solo se envía el campo `observaciones`, así que no exige tener el SARLAFT completo.
 */
export function ObservacionesFicha({ contacto }: { contacto: Contacto }) {
  const { puede } = useSesion();
  const editable = puede("contactos.change_contacto");
  const [editando, setEditando] = useState(false);
  const [texto, setTexto] = useState(contacto.observaciones);
  const guardar = useGuardar("contactos", contactoSchema, { id: contacto.nip, invalidar: ["ficha", "tablero"] });

  const abrir = () => {
    setTexto(contacto.observaciones);
    setEditando(true);
  };
  const enviar = () => guardar.mutate({ observaciones: texto.trim() }, { onSuccess: () => setEditando(false) });

  return (
    <section aria-label="Observaciones" className="mt-4">
      <h3 className="mb-1 font-bold">Observaciones</h3>
      {editando ? (
        <div className="flex flex-col gap-2">
          <CampoAreaTexto
            etiqueta="Observaciones"
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
            maxLength={MAXIMO}
            ayuda={`${texto.length}/${MAXIMO}`}
            error={guardar.error ? "No se pudieron guardar las observaciones." : undefined}
          />
          <div className="flex flex-wrap gap-2">
            <Boton onClick={enviar} disabled={guardar.isPending} icono={<Save aria-hidden="true" size={18} />}>
              Guardar
            </Boton>
            <Boton variante="secundario" onClick={() => setEditando(false)} disabled={guardar.isPending}>
              Cancelar
            </Boton>
          </div>
        </div>
      ) : (
        <div className="flex flex-wrap items-start gap-3">
          <p className="whitespace-pre-line break-words">{contacto.observaciones || "—"}</p>
          {editable && (
            <Boton variante="texto" onClick={abrir} icono={<Pencil aria-hidden="true" size={18} />}>
              Editar observaciones
            </Boton>
          )}
        </div>
      )}
    </section>
  );
}
