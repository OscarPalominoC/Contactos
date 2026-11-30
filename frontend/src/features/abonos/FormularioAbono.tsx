import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { z } from "zod";

import { CampoSeleccion, CampoTexto } from "../../components/ui/Campos";
import { Detalles } from "../../components/ui/Pagina";
import { abonoSchema, type Contacto, type Moto } from "../../services/esquemas";
import { useGuardar } from "../../utils/consultas";
import { formatearDocumento, formatearFecha, hoyBogota } from "../../utils/formatters";
import { MAXIMO_LETRAS, numeroALetras } from "../../utils/letras";
import { DialogoFormulario, useFormulario } from "../formulario";
import { CampoPlacaMoto } from "../motos/CampoPlacaMoto";

export const TIPOS_ABONO = [
  { valor: "rtm", texto: "Revisión técnico-mecánica" },
  { valor: "soat", texto: "SOAT" },
];

/** Acepta «150000», «150.000» o «$ 150.000». */
export function limpiarValor(texto: string): string {
  return texto.replace(/[$.\s]/g, "");
}

const formularioAbonoSchema = z.object({
  tipo: z.enum(["rtm", "soat"]),
  placa: z.string().min(1, "Elija la moto."),
  valor: z
    .string()
    .transform(limpiarValor)
    .refine((v) => /^\d+$/.test(v) && Number(v) > 0 && Number(v) <= MAXIMO_LETRAS, "Escriba un valor mayor que cero, sin puntos.")
    .transform(Number),
});
type Valores = z.input<typeof formularioAbonoSchema>;

function letrasDe(valor: string): string {
  const limpio = limpiarValor(valor);
  return /^\d+$/.test(limpio) && Number(limpio) <= MAXIMO_LETRAS ? numeroALetras(Number(limpio)) : "—";
}

/** Abono desde la ficha: se elige tipo, moto y valor; fecha, consecutivo, letras y cliente se llenan solos. */
export function FormularioAbono({
  abierto,
  contacto,
  motos,
  alCerrar,
}: {
  abierto: boolean;
  contacto: Contacto;
  motos: readonly Moto[];
  alCerrar: () => void;
}) {
  const navegar = useNavigate();
  const { valores, setValores, errores, cambiar, validar, erroresServidor } = useFormulario<Valores>({
    tipo: "rtm",
    placa: motos[0]?.placa ?? "",
    valor: "",
  });
  const guardar = useGuardar("abonos", abonoSchema, {
    invalidar: ["ficha"],
    alExito: (abono) => {
      alCerrar();
      navegar(`/abonos/${abono.consecutivo}/recibo`);
    },
  });
  const { reset } = guardar;

  useEffect(() => {
    if (!abierto) return;
    reset();
    setValores({ tipo: "rtm", placa: motos[0]?.placa ?? "", valor: "" });
  }, [abierto, motos, setValores, reset]);

  const enviar = () => {
    const datos = validar(formularioAbonoSchema);
    if (datos) guardar.mutate({ tipo: datos.tipo, placa: datos.placa, valor: datos.valor }, { onError: erroresServidor });
  };

  return (
    <DialogoFormulario
      abierto={abierto}
      titulo="Crear abono"
      alCerrar={alCerrar}
      alEnviar={enviar}
      enviando={guardar.isPending}
      error={guardar.error}
    >
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <CampoSeleccion etiqueta="Tipo de abono" value={valores.tipo} onChange={cambiar("tipo")} error={errores.tipo} opciones={TIPOS_ABONO} obligatorio />
        <CampoPlacaMoto valor={valores.placa} alCambiar={(p) => setValores((v) => ({ ...v, placa: p }))} error={errores.placa} motos={motos} />
        <CampoTexto
          etiqueta="Valor (pesos)"
          inputMode="numeric"
          value={valores.valor}
          onChange={cambiar("valor")}
          error={errores.valor}
          ayuda="Por ejemplo 150000."
          obligatorio
        />
        <fieldset className="glass-subtle col-span-full rounded-xl p-3">
          <legend className="px-1 text-sm font-semibold">Datos automáticos</legend>
          <Detalles
            items={[
              { termino: "Fecha", valor: formatearFecha(hoyBogota()) },
              { termino: "Recibo No.", valor: "Se asigna al guardar" },
              { termino: "Cliente", valor: contacto.nombre },
              { termino: "Cédula", valor: formatearDocumento(contacto.nip) },
              { termino: "Valor en letras", valor: letrasDe(valores.valor) },
            ]}
          />
        </fieldset>
      </div>
    </DialogoFormulario>
  );
}
