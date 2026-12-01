import { Plus, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { Boton } from "../../components/ui/Boton";
import { CampoSeleccion, CampoTexto } from "../../components/ui/Campos";
import { Detalles } from "../../components/ui/Pagina";
import { abonoSchema, type Abono, type Moto } from "../../services/esquemas";
import { useGuardar } from "../../utils/consultas";
import { formatearDocumento, formatearFecha, formatearPesos, hoyBogota } from "../../utils/formatters";
import { MAXIMO_LETRAS, numeroALetras } from "../../utils/letras";
import { DialogoFormulario } from "../formulario";
import { CampoPlacaMoto } from "../motos/CampoPlacaMoto";

export const TIPOS_ABONO = [
  { valor: "rtm", texto: "Revisión técnico-mecánica" },
  { valor: "soat", texto: "SOAT" },
];
const MAXIMO_LINEAS = 10;
const ERROR_VALOR = "Escriba un valor mayor que cero, sin puntos.";

/** Acepta «150000», «150.000» o «$ 150.000». */
export function limpiarValor(texto: string): string {
  return texto.replace(/[$.\s]/g, "");
}

type Linea = { tipo: string; placa: string; valor: string };
type ErroresLinea = Partial<Record<keyof Linea, string>>;

function valorDe(texto: string): number | null {
  const limpio = limpiarValor(texto);
  return /^\d+$/.test(limpio) && Number(limpio) > 0 && Number(limpio) <= MAXIMO_LETRAS ? Number(limpio) : null;
}

function lineasIniciales(abono: Abono | null | undefined, motos: readonly Moto[]): Linea[] {
  if (abono?.lineas.length) return abono.lineas.map((l) => ({ tipo: l.tipo, placa: l.placa, valor: String(l.valor) }));
  if (abono) return [{ tipo: abono.tipo, placa: abono.placa, valor: String(abono.valor) }];
  return [{ tipo: "rtm", placa: motos[0]?.placa ?? "", valor: "" }];
}

/**
 * Crear un abono desde la ficha (un recibo con una o varias líneas: tipo, moto y valor) o, con `abono`,
 * corregir las líneas de uno sin usar (solo administrador). Fecha, consecutivo, letras y cliente se llenan solos.
 */
export function FormularioAbono({
  abierto,
  cliente,
  motos,
  abono,
  alCerrar,
}: {
  abierto: boolean;
  cliente: { nip: string; nombre: string };
  motos: readonly Moto[];
  abono?: Abono | null;
  alCerrar: () => void;
}) {
  const navegar = useNavigate();
  const edicion = Boolean(abono);
  const [lineas, setLineas] = useState<Linea[]>(() => lineasIniciales(abono, motos));
  const [errores, setErrores] = useState<ErroresLinea[]>([]);
  const guardar = useGuardar("abonos", abonoSchema, {
    id: abono ? String(abono.consecutivo) : undefined,
    invalidar: ["ficha"],
    alExito: (guardado) => {
      alCerrar();
      if (!edicion) navegar(`/abonos/${guardado.consecutivo}/recibo`);
    },
  });
  const { reset } = guardar;

  useEffect(() => {
    if (!abierto) return;
    reset();
    setErrores([]);
    setLineas(lineasIniciales(abono, motos));
  }, [abierto, abono, motos, reset]);

  const cambiar = (indice: number, campo: keyof Linea, valor: string) =>
    setLineas((actuales) => actuales.map((l, i) => (i === indice ? { ...l, [campo]: valor } : l)));
  const agregar = () => setLineas((actuales) => [...actuales, { tipo: "rtm", placa: motos[0]?.placa ?? "", valor: "" }]);
  const quitar = (indice: number) => {
    setLineas((actuales) => actuales.filter((_, i) => i !== indice));
    setErrores((actuales) => actuales.filter((_, i) => i !== indice));
  };

  const valores = lineas.map((l) => valorDe(l.valor));
  const total = valores.every((v) => v !== null) ? valores.reduce<number>((a, v) => a + (v ?? 0), 0) : null;

  const enviar = () => {
    const nuevos = lineas.map((l, i): ErroresLinea => ({
      ...(l.placa ? {} : { placa: "Elija la moto." }),
      ...(valores[i] === null ? { valor: ERROR_VALOR } : {}),
    }));
    setErrores(nuevos);
    if (nuevos.some((e) => Object.keys(e).length > 0)) return;
    const datos = lineas.map((l, i) => ({ tipo: l.tipo, placa: l.placa.trim().toUpperCase(), valor: valores[i] as number }));
    const cuerpo = !edicion && datos.length === 1 ? { ...datos[0] } : { lineas: datos };
    guardar.mutate(cuerpo);
  };

  const varias = lineas.length > 1;
  return (
    <DialogoFormulario
      abierto={abierto}
      titulo={edicion ? `Editar abono ${abono?.consecutivo ?? ""}` : "Crear abono"}
      alCerrar={alCerrar}
      alEnviar={enviar}
      enviando={guardar.isPending}
      error={guardar.error}
    >
      <div className="flex flex-col gap-4">
        {edicion && <p className="text-sm">El recibo conserva su número y su fecha. El cambio queda en la auditoría.</p>}
        {lineas.map((linea, i) => (
          <fieldset key={i} className="glass-subtle grid grid-cols-1 gap-4 rounded-xl p-3 sm:grid-cols-2" aria-label={`Línea ${i + 1}`}>
            {varias && <legend className="px-1 text-sm font-semibold">Línea {i + 1}</legend>}
            <CampoSeleccion
              etiqueta="Tipo de abono"
              value={linea.tipo}
              onChange={(e) => cambiar(i, "tipo", e.target.value)}
              opciones={TIPOS_ABONO}
              obligatorio
            />
            <CampoPlacaMoto valor={linea.placa} alCambiar={(p) => cambiar(i, "placa", p)} error={errores[i]?.placa} motos={motos} />
            <CampoTexto
              etiqueta="Valor (pesos)"
              inputMode="numeric"
              value={linea.valor}
              onChange={(e) => cambiar(i, "valor", e.target.value)}
              error={errores[i]?.valor}
              ayuda="Por ejemplo 150000."
              obligatorio
            />
            {varias && (
              <div className="flex items-end">
                <Boton variante="texto" onClick={() => quitar(i)} aria-label={`Quitar línea ${i + 1}`} icono={<Trash2 aria-hidden="true" size={18} />}>
                  Quitar
                </Boton>
              </div>
            )}
          </fieldset>
        ))}
        {lineas.length < MAXIMO_LINEAS && (
          <div>
            <Boton variante="secundario" onClick={agregar} icono={<Plus aria-hidden="true" size={18} />}>
              Agregar línea
            </Boton>
          </div>
        )}
        <fieldset className="glass-subtle rounded-xl p-3">
          <legend className="px-1 text-sm font-semibold">Datos automáticos</legend>
          <Detalles
            items={[
              { termino: "Fecha", valor: abono ? formatearFecha(abono.fecha.slice(0, 10)) : formatearFecha(hoyBogota()) },
              { termino: "Recibo No.", valor: abono ? String(abono.consecutivo) : "Se asigna al guardar" },
              { termino: "Cliente", valor: cliente.nombre },
              { termino: "Cédula", valor: formatearDocumento(cliente.nip) },
              { termino: "Total", valor: total === null ? "—" : formatearPesos(total) },
              { termino: "Valor en letras", valor: total === null || total > MAXIMO_LETRAS ? "—" : numeroALetras(total) },
            ]}
          />
        </fieldset>
      </div>
    </DialogoFormulario>
  );
}
