import { useEffect } from "react";
import { z } from "zod";

import { CampoSeleccion, CampoTexto } from "../../components/ui/Campos";
import { soatSchema, type Moto, type Soat } from "../../services/esquemas";
import { useGuardar } from "../../utils/consultas";
import { hoyBogota, normalizarPlaca } from "../../utils/formatters";
import { DialogoFormulario, fechaOpcional, nulo, useFormulario } from "../formulario";
import { CampoPlacaMoto } from "../motos/CampoPlacaMoto";
import { OPCIONES_ESTADO_EDITABLE } from "../revisiones/FormularioRevision";

const ASEGURADORAS = ["MUNDIAL", "SURA", "PREVISORA", "SEGUROS BOLIVAR", "SEGUROS DEL ESTADO", "AXA COLPATRIA", "MAPFRE", "LIBERTY", "HDI", "SOLIDARIA"];

const formularioSoatSchema = z.object({
  numero: z.string().trim().min(1, "Escriba el número de la póliza."),
  aseguradora: z.string().trim().min(2, "Escriba la aseguradora."),
  placa: z
    .string()
    .transform(normalizarPlaca)
    .pipe(z.string().regex(/^[A-Z0-9]{5,6}$/, "Escriba una placa válida, por ejemplo ABC12D.")),
  fecha_soat: fechaOpcional.refine((v) => v !== "", "Indique la fecha de expedición."),
  fecha_venc_soat: fechaOpcional,
  estado: z.enum(["VIGENTE", "DUPLICADO"]),
});
type Valores = z.input<typeof formularioSoatSchema>;

/**
 * `soat`: undefined = cerrado, null = nuevo, objeto = edición.
 * `placaFija`: el SOAT se registra para esa moto; `motos`: se elige entre las motos del contacto.
 */
export function FormularioSoat({
  soat,
  placaFija,
  motos,
  alCerrar,
}: {
  soat: Soat | null | undefined;
  placaFija?: string;
  motos?: readonly Moto[];
  alCerrar: () => void;
}) {
  const placaInicial = placaFija ?? motos?.[0]?.placa ?? "";
  const edicion = Boolean(soat);
  const { valores, setValores, errores, cambiar, validar, erroresServidor } = useFormulario<Valores>({
    numero: "",
    aseguradora: "MUNDIAL",
    placa: placaInicial,
    fecha_soat: hoyBogota(),
    fecha_venc_soat: "",
    estado: "VIGENTE",
  });
  const guardar = useGuardar("soats", soatSchema, { id: soat?.soat, invalidar: ["tablero", "ficha"], alExito: alCerrar });
  const { reset } = guardar;

  useEffect(() => {
    if (soat === undefined) return;
    reset();
    const [numero = "", aseguradora = ""] = soat ? [soat.soat.includes("-") ? soat.soat.slice(0, soat.soat.lastIndexOf("-")) : soat.soat, soat.aseguradora] : [];
    setValores({
      numero: soat ? numero : "",
      aseguradora: soat ? aseguradora : "MUNDIAL",
      placa: soat ? (soat.placa ?? "") : placaInicial,
      fecha_soat: soat ? (soat.fecha_soat ?? "") : hoyBogota(),
      fecha_venc_soat: soat?.fecha_venc_soat ?? "",
      estado: soat?.estado === "DUPLICADO" ? "DUPLICADO" : "VIGENTE",
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [soat, setValores, reset]);

  const enviar = () => {
    const datos = validar(formularioSoatSchema);
    if (!datos) return;
    const cuerpo: Record<string, unknown> = {
      fecha_soat: datos.fecha_soat,
      fecha_venc_soat: nulo(datos.fecha_venc_soat),
      estado: datos.estado,
      // Al editar se puede corregir el número o la aseguradora: el servidor mueve los abonos a la póliza nueva.
      numero: datos.numero,
      aseguradora: datos.aseguradora,
    };
    if (!edicion) cuerpo.placa = datos.placa;
    guardar.mutate(cuerpo, { onError: erroresServidor });
  };

  return (
    <DialogoFormulario
      abierto={soat !== undefined}
      titulo={edicion ? `Editar SOAT ${soat?.soat}` : "Registrar SOAT"}
      alCerrar={alCerrar}
      alEnviar={enviar}
      enviando={guardar.isPending}
      error={guardar.error}
    >
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <CampoTexto etiqueta="Número de póliza" value={valores.numero} onChange={cambiar("numero")} error={errores.numero} obligatorio />
        <CampoTexto
          etiqueta="Aseguradora"
          value={valores.aseguradora}
          onChange={cambiar("aseguradora")}
          error={errores.aseguradora}
          list="aseguradoras"
          obligatorio
        />
        <datalist id="aseguradoras">
          {ASEGURADORAS.map((a) => (
            <option key={a} value={a} />
          ))}
        </datalist>
        <CampoPlacaMoto
          valor={valores.placa}
          alCambiar={(p) => setValores((v) => ({ ...v, placa: p }))}
          error={errores.placa}
          motos={edicion ? undefined : motos}
          fija={edicion || Boolean(placaFija)}
        />
        <CampoTexto etiqueta="Fecha de expedición" type="date" value={valores.fecha_soat} onChange={cambiar("fecha_soat")} error={errores.fecha_soat} obligatorio />
        <CampoTexto
          etiqueta="Fecha de vencimiento"
          type="date"
          value={valores.fecha_venc_soat}
          onChange={cambiar("fecha_venc_soat")}
          error={errores.fecha_venc_soat}
          ayuda="Si la deja vacía se calcula a un año."
        />
        <CampoSeleccion etiqueta="Estado" value={valores.estado} onChange={cambiar("estado")} error={errores.estado} opciones={OPCIONES_ESTADO_EDITABLE} />
      </div>
    </DialogoFormulario>
  );
}
