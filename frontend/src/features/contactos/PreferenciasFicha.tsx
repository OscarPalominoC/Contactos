import { Save } from "lucide-react";
import { useEffect, useState } from "react";

import { useSesion } from "../../app/sesion";
import { Boton } from "../../components/ui/Boton";
import { contactoSchema, type Contacto } from "../../services/esquemas";
import { useGuardar } from "../../utils/consultas";
import { esCumpleanosValido } from "../../utils/formatters";
import { PreferenciasContacto } from "./FormularioContacto";

type Preferencias = Pick<Contacto, "contactar_cumpleanos" | "contactar_soat" | "contactar_rtm">;

function desde(c: Contacto): Preferencias {
  return { contactar_cumpleanos: c.contactar_cumpleanos, contactar_soat: c.contactar_soat, contactar_rtm: c.contactar_rtm };
}

/**
 * Preferencias de contacto en la información del contacto (ficha), aparte de «Editar contacto».
 * Solo se envían los tres canales, así que no exige tener el SARLAFT completo.
 */
export function PreferenciasFicha({ contacto }: { contacto: Contacto }) {
  const { puede } = useSesion();
  const editable = puede("contactos.change_contacto");
  const [valores, setValores] = useState<Preferencias>(() => desde(contacto));
  const guardar = useGuardar("contactos", contactoSchema, { id: contacto.nip, invalidar: ["ficha", "tablero"] });

  useEffect(() => setValores(desde(contacto)), [contacto]);

  const cumpleInvalido = contacto.dia_nac != null && contacto.mes_nac != null && !esCumpleanosValido(contacto.dia_nac, contacto.mes_nac);
  const bloqueoCumple = cumpleInvalido ? "Corrija primero la fecha de cumpleaños en «Editar contacto»." : undefined;
  const original = desde(contacto);
  const cambiado = (Object.keys(original) as (keyof Preferencias)[]).some((k) => original[k] !== valores[k]);

  return (
    <div className="mt-4">
      <PreferenciasContacto
        valores={valores}
        bloqueados={{ contactar_cumpleanos: bloqueoCumple }}
        alCambiar={(cambios) => setValores((v) => ({ ...v, ...cambios }))}
        soloLectura={!editable}
      >
        {editable && (
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <Boton
              variante="secundario"
              onClick={() => guardar.mutate({ ...valores })}
              disabled={!cambiado || guardar.isPending}
              icono={<Save aria-hidden="true" size={18} />}
            >
              Guardar preferencias
            </Boton>
            <span role="status" className="text-sm">
              {guardar.isSuccess && !cambiado ? "Preferencias guardadas." : ""}
              {guardar.error ? "No se pudieron guardar las preferencias." : ""}
            </span>
          </div>
        )}
      </PreferenciasContacto>
    </div>
  );
}
