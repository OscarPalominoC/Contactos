import { Confirmacion } from "../../components/ui/Dialogo";
import { motoSchema } from "../../services/esquemas";
import { useAccion } from "../../utils/consultas";

export const SIN_PROPIETARIO = "Propietario por definir";

/**
 * El cliente vendió la moto: se desasocia y queda con «propietario por definir».
 * Sus RTM anteriores siguen a nombre del vendedor (quien las trajo) y la auditoría guarda el propietario anterior.
 */
export function DialogoDesasociar({
  moto,
  alCerrar,
}: {
  moto: { placa: string; propietario: string } | null;
  alCerrar: () => void;
}) {
  const desasociar = useAccion("motos", "desasociar", motoSchema, { invalidar: ["ficha", "tablero"], alExito: alCerrar });
  return (
    <Confirmacion
      abierto={moto !== null}
      titulo={`Desasociar moto ${moto?.placa ?? ""}`}
      mensaje={
        <p>
          ¿El cliente <strong>{moto?.propietario}</strong> vendió la moto <strong>{moto?.placa}</strong>? La moto quedará con{" "}
          <strong>{SIN_PROPIETARIO}</strong> hasta que se asigne el nuevo propietario editando la moto. Sus revisiones anteriores
          siguen en la ficha del cliente.
        </p>
      }
      textoConfirmar="Desasociar"
      cargando={desasociar.isPending}
      alConfirmar={() => moto && desasociar.mutate({ id: moto.placa })}
      alCerrar={alCerrar}
    />
  );
}
