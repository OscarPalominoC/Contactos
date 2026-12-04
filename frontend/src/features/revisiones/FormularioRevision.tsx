import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Info } from "lucide-react";
import { useEffect, useState } from "react";
import { z } from "zod";

import { Boton } from "../../components/ui/Boton";
import { CampoSeleccion, CampoTexto } from "../../components/ui/Campos";
import { Detalles } from "../../components/ui/Pagina";
import { ApiError } from "../../services/apiClient";
import { contactoSchema, motoSchema, revisionSchema, type Contacto, type Moto, type Revision } from "../../services/esquemas";
import { obtener } from "../../services/recursos";
import { useGuardar } from "../../utils/consultas";
import { formatearDocumento, formatearTelefono, hoyBogota, normalizarPlaca } from "../../utils/formatters";
import { FormularioContactoDialogo } from "../contactos/FormularioContacto";
import {
  CamposSarlaft,
  cuerpoSarlaft,
  nombresFaltantes,
  sarlaftDesdeContacto,
  sarlaftSchema,
  VACIO_SARLAFT,
  type CampoSarlaft,
  type ValoresSarlaft,
} from "../contactos/sarlaft";
import { DialogoFormulario, erroresZod, fechaOpcional, nulo, useFormulario } from "../formulario";
import { CampoPlacaMoto } from "../motos/CampoPlacaMoto";

export const OPCIONES_ESTADO_EDITABLE = [
  { valor: "VIGENTE", texto: "Vigente (se calcula con el vencimiento)" },
  { valor: "DUPLICADO", texto: "Duplicado" },
];

const PATRON_PLACA = /^[A-Z0-9]{5,6}$/;

const formularioRevisionSchema = z.object({
  aprobada: z.enum(["si", "no"]),
  fecha_revision: fechaOpcional,
  certificado: z.string().trim(),
  placa: z
    .string()
    .transform(normalizarPlaca)
    .pipe(z.string().regex(PATRON_PLACA, "Escriba una placa válida, por ejemplo ABC12D.")),
  fecha_certificado: fechaOpcional,
  fecha_venc_certificado: fechaOpcional,
  nro_certificado_runt: z.string().trim(),
  nro_solicitud_runt: z.string().trim(),
  nro_autodeclaracion_runt: z.string().trim(),
  estado: z.enum(["VIGENTE", "DUPLICADO"]),
}).superRefine((v, ctx) => {
  if (v.aprobada === "si") {
    if (v.certificado === "") ctx.addIssue({ code: "custom", path: ["certificado"], message: "Escriba el número de certificado." });
    if (v.fecha_certificado === "") ctx.addIssue({ code: "custom", path: ["fecha_certificado"], message: "Indique la fecha del certificado." });
  } else if (v.fecha_revision === "") {
    ctx.addIssue({ code: "custom", path: ["fecha_revision"], message: "Indique la fecha de la revisión." });
  }
});
type Valores = z.input<typeof formularioRevisionSchema>;

/** Propietario de la placa elegida, con sus datos SARLAFT (para saber si están completos). */
function usePropietario(placa: string, habilitado: boolean) {
  const valida = PATRON_PLACA.test(placa);
  const moto = useQuery({
    queryKey: ["motos", placa],
    queryFn: ({ signal }) => obtener(`/motos/${placa}`, motoSchema, signal),
    enabled: habilitado && valida,
    retry: false,
  });
  const nip = moto.data?.nip_contacto;
  const contacto = useQuery({
    queryKey: ["contactos", "detalle", nip],
    queryFn: ({ signal }) => obtener(`/contactos/${encodeURIComponent(nip ?? "")}`, contactoSchema, signal),
    enabled: habilitado && Boolean(nip),
    retry: false,
  });
  return { nip, contacto: contacto.data };
}

type EstadoPresentante = { tipo: "nuevo" } | { tipo: "existente" } | { tipo: "propietario" } | null;

/**
 * `revision`: undefined = cerrado, null = nueva, objeto = edición.
 * `placaFija`: la RTM se registra para esa moto (detalle de la moto).
 * `motos`: se elige entre las motos del contacto (ficha del contacto).
 */
export function FormularioRevision({
  revision,
  placaFija,
  motos,
  alCerrar,
}: {
  revision: Revision | null | undefined;
  placaFija?: string;
  motos?: readonly Moto[];
  alCerrar: () => void;
}) {
  const edicion = Boolean(revision);
  const abierto = revision !== undefined;
  const placaInicial = placaFija ?? motos?.[0]?.placa ?? "";
  const vacio: Valores = {
    aprobada: "si",
    fecha_revision: hoyBogota(),
    certificado: "",
    placa: placaInicial,
    fecha_certificado: hoyBogota(),
    fecha_venc_certificado: "",
    nro_certificado_runt: "",
    nro_solicitud_runt: "",
    nro_autodeclaracion_runt: "",
    estado: "VIGENTE",
  };
  const { valores, setValores, errores, cambiar, validar, erroresServidor } = useFormulario<Valores>(vacio);
  const [diferente, setDiferente] = useState(false);
  const [presentante, setPresentante] = useState<ValoresSarlaft>(VACIO_SARLAFT);
  const [erroresPresentante, setErroresPresentante] = useState<Record<string, string>>({});
  const [estadoPresentante, setEstadoPresentante] = useState<EstadoPresentante>(null);
  const [editandoPropietario, setEditandoPropietario] = useState<Contacto | undefined>(undefined);
  const guardar = useGuardar("revisiones", revisionSchema, {
    id: revision?.id,
    invalidar: ["tablero", "ficha", "contactos"],
    alExito: alCerrar,
  });
  const { reset } = guardar;
  const placa = normalizarPlaca(valores.placa);
  const { nip: nipPropietario, contacto: propietario } = usePropietario(placa, abierto && !edicion);

  useEffect(() => {
    if (revision === undefined) return;
    reset();
    setDiferente(false);
    setPresentante(VACIO_SARLAFT);
    setErroresPresentante({});
    setEstadoPresentante(null);
    setValores(
      revision
        ? {
            aprobada: revision.resultado === "RECHAZADA" ? "no" : "si",
            fecha_revision: revision.fecha_revision ?? hoyBogota(),
            certificado: revision.certificado ?? "",
            placa: revision.placa,
            fecha_certificado: revision.fecha_certificado ?? "",
            fecha_venc_certificado: revision.fecha_venc_certificado ?? "",
            nro_certificado_runt: revision.nro_certificado_runt,
            nro_solicitud_runt: revision.nro_solicitud_runt,
            nro_autodeclaracion_runt: revision.nro_autodeclaracion_runt,
            estado: revision.estado === "DUPLICADO" ? "DUPLICADO" : "VIGENTE",
          }
        : { ...vacio, fecha_certificado: hoyBogota(), fecha_revision: hoyBogota() },
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [revision, setValores, reset]);

  /** Al salir del documento del presentante: si ya es contacto se llenan sus datos. */
  const buscarPresentante = async () => {
    const nip = presentante.nip.replace(/\s+/g, "").toUpperCase();
    if (nip.length < 3) return setEstadoPresentante(null);
    if (nip === nipPropietario) return setEstadoPresentante({ tipo: "propietario" });
    try {
      const encontrado = await obtener(`/contactos/${encodeURIComponent(nip)}`, contactoSchema);
      setPresentante({ ...sarlaftDesdeContacto(encontrado), fecha_nacimiento: encontrado.fecha_nacimiento ?? "" });
      setEstadoPresentante({ tipo: "existente" });
    } catch (error) {
      setEstadoPresentante(error instanceof ApiError && error.status === 404 ? { tipo: "nuevo" } : null);
    }
  };

  const rechazada = valores.aprobada === "no";
  // Después del reingreso el resultado ya no se cambia, y una rechazada solo se aprueba con «Reingreso».
  const resultadoFijo = Boolean(revision?.fecha_reingreso) || revision?.resultado === "RECHAZADA";

  const enviar = () => {
    const datos = validar(formularioRevisionSchema);
    let datosPresentante: z.output<typeof sarlaftSchema> | null = null;
    if (!edicion && diferente) {
      const resultado = sarlaftSchema.safeParse(presentante);
      setErroresPresentante(resultado.success ? {} : erroresZod(resultado.error));
      if (!resultado.success) return;
      datosPresentante = resultado.data;
    }
    if (!datos) return;
    // Rechazada: sin certificado, fechas del certificado ni RUNT (el servidor los rechaza si llegan).
    const cuerpo: Record<string, unknown> = rechazada
      ? { resultado: "RECHAZADA", fecha_revision: datos.fecha_revision, estado: datos.estado }
      : {
          resultado: "APROBADA",
          fecha_certificado: datos.fecha_certificado,
          fecha_venc_certificado: nulo(datos.fecha_venc_certificado),
          nro_certificado_runt: datos.nro_certificado_runt,
          nro_solicitud_runt: datos.nro_solicitud_runt,
          nro_autodeclaracion_runt: datos.nro_autodeclaracion_runt,
          estado: datos.estado,
          certificado: datos.certificado,
        };
    if (!edicion) {
      Object.assign(cuerpo, { placa: datos.placa, presentante_diferente: diferente });
      if (datosPresentante) cuerpo.presentante = cuerpoSarlaft(datosPresentante, { conNip: true });
    }
    guardar.mutate(cuerpo, {
      onError: (error) => {
        erroresServidor(error);
        setErroresPresentante(error.erroresAnidados("presentante"));
      },
    });
  };

  const faltantesPropietario = propietario?.sarlaft_faltantes ?? [];

  return (
    <>
      <DialogoFormulario
        abierto={abierto}
        titulo={edicion ? `Editar revisión ${revision?.certificado ?? "rechazada"}` : "Registrar revisión RTM"}
        alCerrar={alCerrar}
        alEnviar={enviar}
        enviando={guardar.isPending}
        error={guardar.error}
      >
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <CampoPlacaMoto
            valor={valores.placa}
            alCambiar={(p) => setValores((v) => ({ ...v, placa: p }))}
            error={errores.placa}
            motos={edicion ? undefined : motos}
            fija={edicion || Boolean(placaFija)}
          />
          <fieldset className="col-span-full flex flex-wrap items-center gap-4" disabled={resultadoFijo}>
            <legend className="mb-1 text-sm font-semibold">¿Fue aprobada?</legend>
            <label className="casilla">
              <input type="radio" name="aprobada" checked={!rechazada} onChange={() => setValores((v) => ({ ...v, aprobada: "si" }))} />
              Sí
            </label>
            <label className="casilla">
              <input type="radio" name="aprobada" checked={rechazada} onChange={() => setValores((v) => ({ ...v, aprobada: "no" }))} />
              No
            </label>
          </fieldset>
          {!rechazada && (
            <CampoTexto
              etiqueta="Número de certificado"
              value={valores.certificado}
              onChange={cambiar("certificado")}
              error={errores.certificado}
              obligatorio
            />
          )}
          {!edicion && propietario && (
            <fieldset className="glass-subtle col-span-full rounded-xl p-3">
              <legend className="px-1 text-sm font-semibold">Propietario</legend>
              <Detalles
                items={[
                  { termino: "Nombre", valor: propietario.nombre },
                  { termino: "Documento", valor: `${propietario.tipo_documento || "Documento"} ${formatearDocumento(propietario.nip)}` },
                  { termino: "Teléfono", valor: formatearTelefono(propietario.celular) },
                  { termino: "Ciudad", valor: propietario.ciudad || "—" },
                ]}
              />
              {faltantesPropietario.length > 0 && !diferente && (
                <div role="alert" className="insignia-aviso mt-3 flex flex-col gap-2 rounded-lg border p-3 text-sm">
                  <p className="flex items-start gap-2">
                    <AlertTriangle aria-hidden="true" size={18} className="mt-0.5 shrink-0" />
                    <span>
                      El propietario tiene el SARLAFT incompleto (faltan: {nombresFaltantes(faltantesPropietario)}). Actualícelo o marque
                      que quien trae la moto es otra persona.
                    </span>
                  </p>
                  <Boton variante="secundario" onClick={() => setEditandoPropietario(propietario)}>
                    Actualizar datos del propietario
                  </Boton>
                </div>
              )}
              {errores.propietario && <p className="mt-2 text-sm font-semibold text-[#a3161d] dark:text-[#ff8a8f]">{errores.propietario}</p>}
            </fieldset>
          )}
          {!edicion && (
            <label className="casilla col-span-full">
              <input
                type="checkbox"
                checked={diferente}
                onChange={(e) => {
                  setDiferente(e.target.checked);
                  setErroresPresentante({});
                }}
              />
              ¿Quien trae la moto es una persona diferente al propietario?
            </label>
          )}
          {!edicion && diferente && (
            <fieldset className="glass-subtle col-span-full rounded-xl p-3">
              <legend className="px-1 text-sm font-semibold">Datos SARLAFT de quien trae la moto</legend>
              {erroresPresentante.general && (
                <p role="alert" className="mb-2 text-sm font-semibold text-[#a3161d] dark:text-[#ff8a8f]">
                  {erroresPresentante.general}
                </p>
              )}
              <CamposSarlaft
                valores={presentante}
                errores={erroresPresentante}
                alCambiar={(campo: CampoSarlaft, valor: string) => {
                  setPresentante((v) => ({ ...v, [campo]: valor }));
                  if (campo === "nip") setEstadoPresentante(null);
                }}
                alSalirNip={() => void buscarPresentante()}
                avisoNip={
                  estadoPresentante && (
                    <p role="status" className="texto-secundario flex items-center gap-1 text-xs">
                      <Info aria-hidden="true" size={14} />
                      {estadoPresentante.tipo === "nuevo" && "Persona nueva: se registrará como contacto con estos datos."}
                      {estadoPresentante.tipo === "existente" && "Esta persona ya está registrada: revise sus datos; se actualizarán."}
                      {estadoPresentante.tipo === "propietario" && "Es el propietario: desmarque la casilla."}
                    </p>
                  )
                }
              />
            </fieldset>
          )}
          {rechazada ? (
            <CampoTexto
              etiqueta="Fecha de la revisión"
              type="date"
              value={valores.fecha_revision}
              onChange={cambiar("fecha_revision")}
              error={errores.fecha_revision}
              obligatorio
              ayuda="Día en que se hizo la revisión. Puede volver a ingresar hasta 15 días después."
              disabled={resultadoFijo}
            />
          ) : (
            <>
          <CampoTexto
            etiqueta="Fecha del certificado"
            type="date"
            value={valores.fecha_certificado}
            onChange={cambiar("fecha_certificado")}
            error={errores.fecha_certificado}
            obligatorio
          />
          <CampoTexto
            etiqueta="Fecha de vencimiento"
            type="date"
            value={valores.fecha_venc_certificado}
            onChange={cambiar("fecha_venc_certificado")}
            error={errores.fecha_venc_certificado}
            ayuda="Si la deja vacía se calcula a un año."
          />
          <CampoTexto etiqueta="Certificado RUNT" value={valores.nro_certificado_runt} onChange={cambiar("nro_certificado_runt")} error={errores.nro_certificado_runt} />
          <CampoTexto etiqueta="Solicitud RUNT" value={valores.nro_solicitud_runt} onChange={cambiar("nro_solicitud_runt")} error={errores.nro_solicitud_runt} />
          <CampoTexto
            etiqueta="Autodeclaración RUNT"
            value={valores.nro_autodeclaracion_runt}
            onChange={cambiar("nro_autodeclaracion_runt")}
            error={errores.nro_autodeclaracion_runt}
          />
            </>
          )}
          <CampoSeleccion etiqueta="Estado" value={valores.estado} onChange={cambiar("estado")} error={errores.estado} opciones={OPCIONES_ESTADO_EDITABLE} />
        </div>
      </DialogoFormulario>
      <FormularioContactoDialogo contacto={editandoPropietario} alCerrar={() => setEditandoPropietario(undefined)} />
    </>
  );
}
