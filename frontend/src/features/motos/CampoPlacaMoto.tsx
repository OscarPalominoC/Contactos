import { CampoSeleccion, CampoTexto } from "../../components/ui/Campos";
import type { Moto } from "../../services/esquemas";

/**
 * Placa de un documento (RTM o SOAT):
 * - con `motos` (ficha del contacto) se elige entre sus motos en un desplegable;
 * - con `fija` (detalle de la moto o edición) se muestra sin poder cambiarla;
 * - si no, se escribe.
 */
export function CampoPlacaMoto({
  valor,
  alCambiar,
  error,
  motos,
  fija = false,
}: {
  valor: string;
  alCambiar: (placa: string) => void;
  error?: string;
  motos?: readonly Moto[];
  fija?: boolean;
}) {
  if (motos && motos.length > 0 && !fija) {
    return (
      <CampoSeleccion
        etiqueta="Moto"
        value={valor}
        onChange={(e) => alCambiar(e.target.value)}
        error={error}
        opciones={motos.map((m) => ({ valor: m.placa, texto: `${m.placa} · ${`${m.marca} ${m.linea}`.trim()}` }))}
        obligatorio
      />
    );
  }
  return (
    <CampoTexto
      etiqueta="Placa"
      value={valor}
      onChange={(e) => alCambiar(e.target.value)}
      error={error}
      disabled={fija}
      autoCapitalize="characters"
      obligatorio
    />
  );
}
