import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { z } from "zod";

import { CampoSeleccion, CampoTexto } from "../../components/ui/Campos";
import { opcionesSarlaftSchema, type Contacto, type OpcionesSarlaft } from "../../services/esquemas";
import { obtener } from "../../services/recursos";

/** Datos del contacto en el formato (y el orden) de la planilla SARLAFT de contrapartes. */
export const CAMPOS_SARLAFT = [
  "tipo_documento",
  "nip",
  "nombres",
  "apellidos",
  "fecha_nacimiento",
  "lugar_nacimiento",
  "direccion",
  "pais",
  "departamento",
  "ciudad",
  "celular",
  "correo",
  "ciiu",
  "moneda_extranjera",
  "cuenta1_tipo",
  "cuenta1_numero",
  "cuenta1_banco",
  "cuenta2_tipo",
  "cuenta2_numero",
  "cuenta2_banco",
  "cuenta3_tipo",
  "cuenta3_numero",
  "cuenta3_banco",
  "declara_origen_fondos",
  "declara_info_incompleta",
] as const;
export type CampoSarlaft = (typeof CAMPOS_SARLAFT)[number];
export type ValoresSarlaft = Record<CampoSarlaft, string>;

export const OBLIGATORIOS_SARLAFT: readonly CampoSarlaft[] = [
  "tipo_documento",
  "nombres",
  "apellidos",
  "lugar_nacimiento",
  "moneda_extranjera",
  "declara_origen_fondos",
  "declara_info_incompleta",
];

const CUENTAS = [
  ["cuenta1_tipo", "cuenta1_numero", "cuenta1_banco"],
  ["cuenta2_tipo", "cuenta2_numero", "cuenta2_banco"],
  ["cuenta3_tipo", "cuenta3_numero", "cuenta3_banco"],
] as const satisfies readonly (readonly [CampoSarlaft, CampoSarlaft, CampoSarlaft])[];

/** Títulos de la planilla (se usan como etiquetas y para nombrar los datos faltantes). */
export const ETIQUETAS_SARLAFT: Record<CampoSarlaft, string> = {
  tipo_documento: "Tipo de documento",
  nip: "Número de documento",
  nombres: "Nombres",
  apellidos: "Apellidos",
  fecha_nacimiento: "Fecha de nacimiento",
  lugar_nacimiento: "Lugar de nacimiento",
  direccion: "Dirección",
  pais: "País",
  departamento: "Departamento",
  ciudad: "Ciudad",
  celular: "Teléfono principal",
  correo: "Correo electrónico",
  ciiu: "Actividad económica (CIIU)",
  moneda_extranjera: "¿Realiza operaciones en moneda extranjera o activos virtuales?",
  cuenta1_tipo: "Cuenta 1 - Tipo",
  cuenta1_numero: "Cuenta 1 - Número",
  cuenta1_banco: "Cuenta 1 - Banco",
  cuenta2_tipo: "Cuenta 2 - Tipo",
  cuenta2_numero: "Cuenta 2 - Número",
  cuenta2_banco: "Cuenta 2 - Banco",
  cuenta3_tipo: "Cuenta 3 - Tipo",
  cuenta3_numero: "Cuenta 3 - Número",
  cuenta3_banco: "Cuenta 3 - Banco",
  declara_origen_fondos: "Declaración de origen de fondos",
  declara_info_incompleta: "Declaración de información incompleta",
};

const TEXTO_ORIGEN_FONDOS =
  "El suscrito declara, bajo la gravedad de juramento, que los bienes, recursos, ingresos y demás fondos utilizados en el desarrollo de la relación comercial tienen un origen lícito y no provienen de actividades ilícitas relacionadas con lavado de activos (LA), financiación del terrorismo (FT), financiamiento de la proliferación de armas de destrucción masiva (FPADM), corrupción, fraude u otras conductas ilícitas.";
const TEXTO_INFO_INCOMPLETA =
  "Si ha dejado sin diligenciar uno o más campos del formulario: al aceptar esta declaración, usted manifiesta que fue informado(a) sobre la importancia de suministrar información completa y veraz para el conocimiento de contrapartes y la gestión del riesgo LA/FT/FP, y que la omisión obedece a su decisión voluntaria o a la imposibilidad de aportarlos.";

export const VACIO_SARLAFT: ValoresSarlaft = Object.fromEntries(CAMPOS_SARLAFT.map((c) => [c, ""])) as ValoresSarlaft;

export const MENSAJE_OBLIGATORIO = "Este dato es obligatorio para el SARLAFT.";
const MENSAJE_CUENTA = "Complete los tres datos de la cuenta.";

/** Documento: sin espacios, en mayúsculas, solo números, letras y guiones. */
export const nipSchema = z
  .string()
  .trim()
  .transform((v) => v.replace(/\s+/g, "").toUpperCase())
  .pipe(z.string().regex(/^[0-9A-Z-]{3,30}$/, "Use solo números, letras y guiones (3 a 30)."));

/** Forma del bloque SARLAFT (cada esquema que lo usa agrega sus propios campos). */
export const formaSarlaft = {
  ...(Object.fromEntries(CAMPOS_SARLAFT.map((c) => [c, z.string().trim()])) as Record<CampoSarlaft, z.ZodString>),
  nip: nipSchema,
};

/** Reglas del bloque SARLAFT; el servidor vuelve a validar contra las listas permitidas. */
export function validarSarlaft(datos: Record<CampoSarlaft, string>, ctx: z.RefinementCtx): void {
  for (const campo of OBLIGATORIOS_SARLAFT) {
    if (!datos[campo]) ctx.addIssue({ code: "custom", path: [campo], message: MENSAJE_OBLIGATORIO });
  }
  for (const cuenta of CUENTAS) {
    if (cuenta.some((c) => datos[c])) {
      for (const c of cuenta) if (!datos[c]) ctx.addIssue({ code: "custom", path: [c], message: MENSAJE_CUENTA });
    }
  }
  if (datos.correo && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(datos.correo)) {
    ctx.addIssue({ code: "custom", path: ["correo"], message: "Escriba un correo válido, por ejemplo nombre@dominio.com." });
  }
  if (datos.celular && !/^[\d\s+()-]{7,20}$/.test(datos.celular)) {
    ctx.addIssue({ code: "custom", path: ["celular"], message: "Escriba un teléfono válido, por ejemplo 300 123 4567." });
  }
  if (datos.fecha_nacimiento && !/^\d{4}-\d{2}-\d{2}$/.test(datos.fecha_nacimiento)) {
    ctx.addIssue({ code: "custom", path: ["fecha_nacimiento"], message: "Use el formato AAAA-MM-DD." });
  }
}

/** Bloque SARLAFT completo con documento (presentante de la RTM). */
export const sarlaftSchema = z.object(formaSarlaft).superRefine(validarSarlaft);

/**
 * Separa el nombre completo del software antiguo en nombres y apellidos, con el orden colombiano «nombres apellidos»:
 * las dos últimas palabras son los apellidos (una sola si el nombre tiene dos palabras). Es solo una propuesta que la
 * persona revisa en el formulario antes de guardar.
 */
export function separarNombre(nombre: string): { nombres: string; apellidos: string } {
  const palabras = nombre.trim().split(/\s+/).filter(Boolean);
  if (palabras.length <= 1) return { nombres: palabras.join(""), apellidos: "" };
  const corte = palabras.length === 2 ? 1 : palabras.length - 2;
  return { nombres: palabras.slice(0, corte).join(" "), apellidos: palabras.slice(corte).join(" ") };
}

export function sarlaftDesdeContacto(c: Contacto): ValoresSarlaft {
  const valores = { ...VACIO_SARLAFT };
  for (const campo of CAMPOS_SARLAFT) {
    const valor = (c as Record<string, unknown>)[campo];
    valores[campo] = typeof valor === "string" ? valor : "";
  }
  // Contacto del legado sin nombres ni apellidos: se proponen desde su nombre para no tener que escribirlo otra vez.
  if (!valores.nombres && !valores.apellidos && c.nombre) Object.assign(valores, separarNombre(c.nombre));
  return valores;
}

/** Cuerpo para la API: fecha vacía → null; `nip` solo cuando se pide (no se cambia al editar). */
export function cuerpoSarlaft(datos: ValoresSarlaft, { conNip }: { conNip: boolean }): Record<string, unknown> {
  const cuerpo: Record<string, unknown> = {};
  for (const campo of CAMPOS_SARLAFT) {
    if (campo === "nip" && !conNip) continue;
    cuerpo[campo] = campo === "fecha_nacimiento" ? datos[campo] || null : datos[campo];
  }
  return cuerpo;
}

export function useOpcionesSarlaft() {
  return useQuery({
    queryKey: ["sarlaft-opciones"],
    queryFn: ({ signal }) => obtener("/contactos/sarlaft/opciones", opcionesSarlaftSchema, signal),
    staleTime: Infinity,
  });
}

/** Nombres legibles de los datos faltantes, en el orden de la planilla. */
export function nombresFaltantes(faltantes: readonly string[]): string {
  return faltantes.map((c) => ETIQUETAS_SARLAFT[c as CampoSarlaft] ?? c).join(", ");
}

function opcionesDe(opciones: OpcionesSarlaft | undefined, campo: string, actual: string) {
  const lista = opciones?.[campo] ?? [];
  const salida = lista.map((v) => ({ valor: v, texto: v }));
  if (actual && !lista.includes(actual)) salida.unshift({ valor: actual, texto: `${actual} (no está en la lista)` });
  return salida;
}

/** Bloque de campos SARLAFT controlado. Lo usan el contacto y el presentante de la RTM. */
export function CamposSarlaft({
  valores,
  errores,
  alCambiar,
  nipBloqueado = false,
  nipAyuda,
  alSalirNip,
  avisoNip,
}: {
  valores: ValoresSarlaft;
  errores: Record<string, string>;
  alCambiar: (campo: CampoSarlaft, valor: string) => void;
  nipBloqueado?: boolean;
  nipAyuda?: string;
  alSalirNip?: () => void;
  avisoNip?: ReactNode;
}) {
  const { data: opciones } = useOpcionesSarlaft();
  const obligatorio = (c: CampoSarlaft) => c === "nip" || OBLIGATORIOS_SARLAFT.includes(c);
  const texto = (campo: CampoSarlaft, extra: Partial<Parameters<typeof CampoTexto>[0]> = {}) => (
    <CampoTexto
      key={campo}
      etiqueta={ETIQUETAS_SARLAFT[campo]}
      value={valores[campo]}
      onChange={(e) => alCambiar(campo, e.target.value)}
      error={errores[campo]}
      obligatorio={obligatorio(campo)}
      {...extra}
    />
  );
  const seleccion = (campo: CampoSarlaft, extra: { ayuda?: string; vacio?: string } = {}) => (
    <CampoSeleccion
      key={campo}
      etiqueta={ETIQUETAS_SARLAFT[campo]}
      value={valores[campo]}
      onChange={(e) => alCambiar(campo, e.target.value)}
      error={errores[campo]}
      obligatorio={obligatorio(campo)}
      vacio={extra.vacio ?? "Elija una opción"}
      opciones={opcionesDe(opciones, campo, valores[campo])}
      ayuda={extra.ayuda}
    />
  );

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
      {seleccion("tipo_documento")}
      <div className="flex flex-col gap-1">
        {texto("nip", { disabled: nipBloqueado, ayuda: nipAyuda, onBlur: alSalirNip, autoComplete: "off" })}
        {avisoNip}
      </div>
      {texto("nombres", { autoComplete: "given-name" })}
      {texto("apellidos", { autoComplete: "family-name" })}
      {texto("fecha_nacimiento", { type: "date", autoComplete: "bday" })}
      {seleccion("lugar_nacimiento")}
      {texto("direccion", { autoComplete: "street-address" })}
      {seleccion("pais", { vacio: "Sin país" })}
      {seleccion("departamento", { vacio: "Sin departamento" })}
      {texto("ciudad", { autoComplete: "address-level2" })}
      {texto("celular", { type: "tel", autoComplete: "tel" })}
      {texto("correo", { type: "email", autoComplete: "email" })}
      {texto("ciiu", { list: "sarlaft-ciiu", ayuda: "Escriba el código o la actividad y elija de la lista." })}
      <datalist id="sarlaft-ciiu">
        {(opciones?.ciiu ?? []).map((v) => (
          <option key={v} value={v} />
        ))}
      </datalist>
      {seleccion("moneda_extranjera")}
      <fieldset className="glass-subtle col-span-full grid grid-cols-1 gap-4 rounded-xl p-3 sm:grid-cols-3">
        <legend className="px-1 text-sm font-semibold">Cuentas bancarias (opcional)</legend>
        {CUENTAS.flatMap(([tipo, numero, banco]) => [
          seleccion(tipo, { vacio: "Sin cuenta" }),
          texto(numero, { inputMode: "numeric" }),
          texto(banco),
        ])}
      </fieldset>
      <div className="col-span-full grid grid-cols-1 gap-4">
        {seleccion("declara_origen_fondos", { ayuda: TEXTO_ORIGEN_FONDOS })}
        {seleccion("declara_info_incompleta", { ayuda: TEXTO_INFO_INCOMPLETA })}
      </div>
    </div>
  );
}
