import { z } from "zod";

/** Esquemas de las respuestas de la API: se validan en la frontera. */

export function sobrePaginado<T extends z.ZodTypeAny>(item: T) {
  return z.object({
    data: z.array(item),
    meta: z.object({
      page: z.object({ number: z.number(), size: z.number(), total: z.number(), total_pages: z.number() }),
    }),
    links: z.record(z.string(), z.string().nullable()),
  });
}

export type Paginado<T> = {
  data: T[];
  meta: { page: { number: number; size: number; total: number; total_pages: number } };
  links: Record<string, string | null>;
};

const texto = z.string();
const textoNulo = z.string().nullable();

export const auditoria = {
  creado_en: textoNulo,
  actualizado_en: textoNulo,
  creado_por: texto,
  actualizado_por: texto,
};

export const ROLES = ["administrador", "ingeniero", "tecnico", "usuario"] as const;
export type Rol = (typeof ROLES)[number];

export const yoSchema = z.object({
  nip: texto,
  nombre: texto,
  rol: z.enum(ROLES),
  debe_cambiar_clave: z.boolean(),
  permisos: z.array(texto),
});
export type Yo = z.infer<typeof yoSchema>;

export const accesoSchema = z.object({ access: texto, expira_en: z.number() });

/** Campos de la planilla SARLAFT del contacto (con valor por defecto para respuestas anteriores). */
const textoSarlaft = z.string().default("");
export const camposSarlaftContacto = {
  tipo_documento: textoSarlaft,
  nombres: textoSarlaft,
  apellidos: textoSarlaft,
  fecha_nacimiento: z.string().nullable().default(null),
  lugar_nacimiento: textoSarlaft,
  pais: textoSarlaft,
  departamento: textoSarlaft,
  ciudad: textoSarlaft,
  ciiu: textoSarlaft,
  moneda_extranjera: textoSarlaft,
  cuenta1_tipo: textoSarlaft,
  cuenta1_numero: textoSarlaft,
  cuenta1_banco: textoSarlaft,
  cuenta2_tipo: textoSarlaft,
  cuenta2_numero: textoSarlaft,
  cuenta2_banco: textoSarlaft,
  cuenta3_tipo: textoSarlaft,
  cuenta3_numero: textoSarlaft,
  cuenta3_banco: textoSarlaft,
  declara_origen_fondos: textoSarlaft,
  declara_info_incompleta: textoSarlaft,
  sarlaft_faltantes: z.array(texto).default([]),
};

export const contactoSchema = z.object({
  nip: texto,
  nombre: texto,
  ...camposSarlaftContacto,
  telefono: texto,
  celular: texto,
  dia_nac: z.number().nullable(),
  mes_nac: z.number().nullable(),
  mes_nac_nombre: textoNulo,
  direccion: texto,
  correo: texto,
  estado: z.enum(["habilitado", "inhabilitado"]),
  usuario: texto,
  fecha_registro: textoNulo,
  cumple_confir: z.boolean(),
  contactar_cumpleanos: z.boolean(),
  contactar_soat: z.boolean(),
  contactar_rtm: z.boolean(),
  observaciones: z.string().default(""),
  ...auditoria,
});
export type Contacto = z.infer<typeof contactoSchema>;

export const motoSchema = z.object({
  placa: texto,
  tipo_vehiculo: z.string().default(""),
  marca: texto,
  modelo: texto,
  linea: texto,
  cilindraje: z.number().nullable().default(null),
  observacion: z.string().default(""),
  nip_contacto: z.string().nullable(),
  nombre_contacto: z.string().nullable().optional(),
  nro_soat: texto,
  fecha_soat: textoNulo,
  fecha_venc_soat: textoNulo,
  nro_certificado: texto,
  fecha_rtmg: textoNulo,
  fecha_venc_rtmg: textoNulo,
  propietario: z.object({ nip: texto, nombre: texto, celular: texto }).nullable().optional(),
  ...auditoria,
});
export type Moto = z.infer<typeof motoSchema>;

/** GET /contactos/sarlaft/opciones: valores permitidos por campo y campos obligatorios. */
export const opcionesSarlaftSchema = z
  .object({ obligatorios: z.array(texto) })
  .catchall(z.array(texto));
export type OpcionesSarlaft = z.infer<typeof opcionesSarlaftSchema>;

export const marcaSchema = z.object({ codigo: texto, nombre: texto });
export type Marca = z.infer<typeof marcaSchema>;

export const lineaSchema = z.object({ linea: texto, marca: texto, marca_nombre: z.string().nullable() });
export type Linea = z.infer<typeof lineaSchema>;

/** Titular de la moto (null si la moto o el contacto no existen en el legado). */
const propietario = { propietario_nip: z.string().nullable().optional(), propietario_nombre: z.string().nullable().optional() };

export const ESTADOS_DOCUMENTO = ["VIGENTE", "VENCIDO", "DUPLICADO", "ANULADO", "NO"] as const;
export type EstadoDocumento = (typeof ESTADOS_DOCUMENTO)[number];

export const RESULTADOS_RTM = ["APROBADA", "RECHAZADA"] as const;
export type ResultadoRtm = (typeof RESULTADOS_RTM)[number];
/** El estado de una RTM rechazada es «RECHAZADA»: no tiene vencimiento que calcular. */
export const ESTADOS_ACTUAL_RTM = [...ESTADOS_DOCUMENTO, "RECHAZADA"] as const;

export const revisionSchema = z.object({
  id: z.number(),
  certificado: z.string().nullable(),
  placa: texto,
  ...propietario,
  presentante_nip: z.string().nullable().optional(),
  presentante_nombre: z.string().nullable().optional(),
  persona_sarlaft_nip: z.string().nullable().optional(),
  resultado: z.enum(RESULTADOS_RTM).default("APROBADA"),
  fecha_revision: textoNulo.default(null),
  fecha_reingreso: textoNulo.default(null),
  reingreso_disponible: z.boolean().default(false),
  reingreso_hasta: textoNulo.default(null),
  soat: texto,
  fecha_soat: textoNulo,
  fecha_venc_soat: textoNulo,
  fecha_certificado: textoNulo,
  fecha_venc_certificado: textoNulo,
  nro_autodeclaracion_runt: texto,
  nro_solicitud_runt: texto,
  nro_certificado_runt: texto,
  fecha_registro_runt: textoNulo,
  estado: z.enum(ESTADOS_DOCUMENTO),
  estado_actual: z.enum(ESTADOS_ACTUAL_RTM),
  usuario: texto,
  fecha_registro: textoNulo,
  ...auditoria,
});
export type Revision = z.infer<typeof revisionSchema>;

export const soatSchema = z.object({
  soat: texto,
  placa: z.string().nullable(),
  ...propietario,
  aseguradora: texto,
  fecha_soat: textoNulo,
  fecha_venc_soat: textoNulo,
  estado: z.enum(ESTADOS_DOCUMENTO),
  estado_actual: z.enum(ESTADOS_DOCUMENTO),
  usuario: texto,
  fecha_registro: textoNulo,
  ...auditoria,
});
export type Soat = z.infer<typeof soatSchema>;

/** Respuesta de corregir la placa: el documento y si la moto anterior quedó sin registros. */
export const revisionPlacaCorregidaSchema = revisionSchema.extend({ moto_anterior_sin_registros: z.boolean() });
export const soatPlacaCorregidaSchema = soatSchema.extend({ moto_anterior_sin_registros: z.boolean() });

export const ESTADOS_LLAMADA = ["realizada", "no_realizada", "realizada_sin_exito", "ocupada", "sin_estado"] as const;
export type EstadoLlamada = (typeof ESTADOS_LLAMADA)[number];

const llamadaBase = {
  motivo_llamada: texto,
  estado: z.enum(ESTADOS_LLAMADA),
  estado_nombre: texto,
  observacion: texto,
  usuario: texto,
  num_llamadas: z.number(),
  intentos: texto,
  ...auditoria,
};

export const llamadaCumpleanosSchema = z.object({ id: z.number(), fecha: texto, nip: texto, nombre: z.string().nullable().optional(), ...llamadaBase });
export type LlamadaCumpleanos = z.infer<typeof llamadaCumpleanosSchema>;

export const llamadaPlacaSchema = z.object({ id: texto, fecha: textoNulo, placa: texto, ...llamadaBase });
export type LlamadaPlaca = z.infer<typeof llamadaPlacaSchema>;

export const ESTADOS_ABONO = ["activo", "usado", "anulado"] as const;
const tipoAbono = z.enum(["rtm", "soat"]);

/** Cuánto se tomó de un recibo en un uso y para qué (tipo, moto y documento pagado). */
export const usoDeAbonoSchema = z.object({
  uso: z.number(),
  fecha: texto,
  tipo: tipoAbono,
  tipo_nombre: texto,
  placa: texto,
  documento: texto,
  valor: z.number(),
  saldo_despues: z.number(),
  usado_por: texto,
});
export type UsoDeAbono = z.infer<typeof usoDeAbonoSchema>;

/** Una línea del recibo (multiabono): tipo, moto, valor y lo que le queda. */
export const lineaAbonoSchema = z.object({
  id: z.number(),
  tipo: tipoAbono,
  tipo_nombre: texto,
  placa: texto,
  tipo_vehiculo: texto,
  valor: z.number(),
  saldo: z.number(),
});
export type LineaAbono = z.infer<typeof lineaAbonoSchema>;

export const abonoSchema = z.object({
  lineas: z.array(lineaAbonoSchema).default([]),
  consecutivo: z.number(),
  fecha: texto,
  tipo: z.enum(["rtm", "soat"]),
  tipo_nombre: texto,
  placa: texto,
  nip_contacto: texto,
  nombre_cliente: texto,
  cedula: texto,
  tipo_vehiculo: texto,
  valor: z.number(),
  valor_letras: texto,
  saldo: z.number().default(0),
  valor_usado: z.number().default(0),
  usos: z.array(usoDeAbonoSchema).default([]),
  estado: z.enum(ESTADOS_ABONO),
  estado_nombre: texto,
  sede: z.enum(["check_motos", "motoestetica"]),
  sede_nombre: texto,
  usado_en: textoNulo,
  usado_por: texto,
  observacion_uso: texto,
  revision: z.number().nullable(),
  revision_certificado: z.string().nullable().default(null),
  soat: textoNulo,
  anulado_en: textoNulo,
  anulado_por: texto,
  motivo_anulacion: texto,
  ...auditoria,
});
export type Abono = z.infer<typeof abonoSchema>;

/** Una vez que el cliente hizo efectivo una RTM o un SOAT con sus abonos. */
export const usoAbonosSchema = z.object({
  id: z.number(),
  fecha: texto,
  nip_contacto: texto,
  nombre_cliente: texto,
  tipo: tipoAbono,
  tipo_nombre: texto,
  placa: texto,
  documento: texto,
  modo: z.enum(["general", "por_moto"]),
  modo_nombre: texto,
  valor: z.number(),
  observacion: texto,
  usado_por: texto,
  sede: texto,
  detalles: z.array(z.object({ consecutivo: z.number(), placa: texto, tipo_abono: tipoAbono, valor: z.number(), saldo_despues: z.number() })),
});
export type UsoAbonos = z.infer<typeof usoAbonosSchema>;

const totalSchema = z.object({ cantidad: z.number(), valor: z.number() });
const porTipoSchema = z.object({ rtm: totalSchema, soat: totalSchema });
export const informeAbonosSchema = z.object({
  empresa: z.object({ nombre: texto, nit: texto, direccion: texto, ciudad: texto, telefonos: texto, celular: texto }),
  desde: texto,
  hasta: texto,
  resumen: z.object({
    recibidos: totalSchema,
    recibidos_por_tipo: porTipoSchema,
    anulados: totalSchema,
    usados: totalSchema,
    usados_por_tipo: porTipoSchema,
    saldo_pendiente: totalSchema,
  }),
  abonos: z.array(abonoSchema),
  usos: z.array(usoAbonosSchema),
});
export type InformeAbonos = z.infer<typeof informeAbonosSchema>;

export const reciboAbonoSchema = z.object({
  empresa: z.object({ nombre: texto, nit: texto, direccion: texto, ciudad: texto, telefonos: texto, celular: texto }),
  leyenda: texto,
  abono: abonoSchema,
  valor_soat: z.number().nullable(),
  valor_rtm: z.number().nullable(),
  total: z.number(),
});
export type ReciboAbono = z.infer<typeof reciboAbonoSchema>;

/** Saldo de abonos de un cliente, para imprimir y entregar (excepción a RN-12 aprobada el 2026-11-30). */
export const saldoClienteSchema = z.object({
  empresa: z.object({ nombre: texto, nit: texto, direccion: texto, ciudad: texto, telefonos: texto, celular: texto }),
  contacto: z.object({ nip: texto, nombre: texto, celular: texto, correo: texto }),
  generado_en: texto,
  generado_por: texto,
  saldo_total: z.number(),
  saldo_por_moto: z.array(z.object({ placa: texto, saldo: z.number() })),
  abonos: z.array(abonoSchema),
  usos: z.array(usoAbonosSchema),
});
export type SaldoCliente = z.infer<typeof saldoClienteSchema>;

export const fichaSchema = z.object({
  contacto: contactoSchema,
  motos: z.array(motoSchema),
  revisiones: z.array(revisionSchema),
  soats: z.array(soatSchema),
  abonos: z.array(abonoSchema).default([]),
  usos_abonos: z.array(usoAbonosSchema).default([]),
  llamadas_cumpleanos: z.array(llamadaCumpleanosSchema),
  llamadas_rtm: z.array(llamadaPlacaSchema),
  llamadas_soat: z.array(llamadaPlacaSchema),
});
export type Ficha = z.infer<typeof fichaSchema>;

export const tableroSchema = z.object({
  dias_horizonte: z.number(),
  rtm_por_vencer: z.number(),
  soat_por_vencer: z.number(),
  llamadas_hoy: z.object({ cumpleanos: z.number(), rtm: z.number(), soat: z.number() }),
  cumpleanos_hoy: z.number(),
  contactos_nuevos_mes: z.number(),
});
export type Tablero = z.infer<typeof tableroSchema>;

export const usuarioSchema = z.object({
  nip: texto,
  nombre: texto,
  rol: z.enum(ROLES),
  is_active: z.boolean(),
  debe_cambiar_clave: z.boolean(),
  last_login: textoNulo,
  clave_cambiada_en: textoNulo,
  clave_temporal: z.string().optional(),
});
export type Usuario = z.infer<typeof usuarioSchema>;

/** Vencimiento de RTM o SOAT por llamar (calculado en el servidor desde los documentos). */
export const porLlamarSchema = z.object({
  placa: texto,
  fecha: texto,
  propietario_nip: texto,
  propietario_nombre: texto,
  celular: texto,
  telefono: texto,
  llamada_id: z.string().nullable(),
  /** La RTM y el SOAT de la placa vencen el mismo día: una sola llamada; la realizada sale de las dos listas. */
  rtm_y_soat_mismo_dia: z.boolean(),
  estado: z.enum([...ESTADOS_LLAMADA, "sin_llamar"]),
  num_llamadas: z.number(),
  observacion: texto,
});
export type PorLlamar = z.infer<typeof porLlamarSchema>;

/** Cumpleaños del periodo sin llamada realizada; los intentos sin éxito siguen, con su llamada. */
export const cumpleanosPorLlamarSchema = z.object({
  nip: texto,
  nombre: texto,
  celular: texto,
  telefono: texto,
  dia_nac: z.number(),
  mes_nac: z.number(),
  llamada_id: z.number().nullable(),
  estado: z.enum([...ESTADOS_LLAMADA, "sin_llamar"]),
  num_llamadas: z.number(),
  observacion: texto,
});
export type CumpleanosPorLlamar = z.infer<typeof cumpleanosPorLlamarSchema>;

export const esServidorSchema = z.object({
  es_servidor: z.boolean(),
});
export type EsServidor = z.infer<typeof esServidorSchema>;

export const respaldoUltimoSchema = z.object({
  archivo: z.string(),
  tamano_bytes: z.number(),
  tamano_formateado: z.string(),
  creado_en: z.string(),
});
export type RespaldoUltimo = z.infer<typeof respaldoUltimoSchema>;

export const progresoSchema = z.object({
  etapa: z.string(),
  tabla_actual: z.string().nullable().optional(),
  // Las etapas sin tablas (análisis, respaldo previo, psql, final) publican avance y total en null.
  avance: z.number().nullable().optional(),
  total: z.number().nullable().optional(),
});
export type Progreso = z.infer<typeof progresoSchema>;

export const analisisDumpSchema = z.object({
  tipo: z.enum(["mysql_legado", "postgres_check", "desconocido"]),
  valido: z.boolean(),
  completo: z.boolean(),
  errores: z.array(z.string()),
  advertencias: z.array(z.string()),
  usuarios: z.number(),
  usuarios_admin: z.number(),
  tablas_importables: z.array(z.object({ nombre: z.string(), filas_aprox: z.number() })),
});
export type AnalisisDump = z.infer<typeof analisisDumpSchema>;

export const respaldoEstadoSchema = z.object({
  es_servidor_local: z.boolean(),
  ruta_configurada: z.string(),
  ejecutando: z.boolean(),
  ultimo_respaldo: respaldoUltimoSchema.nullable().optional(),
  total_respaldos: z.number(),
  ultimo_resultado: z.string().nullable().optional(),
  progreso: progresoSchema.nullable().optional(),
});
export type RespaldoEstado = z.infer<typeof respaldoEstadoSchema>;

export const rutaValidacionResponseSchema = z.object({
  valida: z.boolean(),
  ruta: z.string(),
  mensaje: z.string(),
});
export type RutaValidacionResponse = z.infer<typeof rutaValidacionResponseSchema>;

export const rutaConfigResponseSchema = z.object({
  ruta_configurada: z.string(),
  mensaje: z.string(),
});
export type RutaConfigResponse = z.infer<typeof rutaConfigResponseSchema>;

export const respaldoEjecucionResponseSchema = z.object({
  mensaje: z.string(),
  ruta_destino: z.string(),
  iniciado_en: z.string(),
});
export type RespaldoEjecucionResponse = z.infer<typeof respaldoEjecucionResponseSchema>;

export const archivoSqlItemSchema = z.object({
  nombre: z.string(),
  ruta_completa: z.string(),
  tamano_bytes: z.number(),
  tamano_formateado: z.string(),
  modificado_en: z.string(),
});
export type ArchivoSqlItem = z.infer<typeof archivoSqlItemSchema>;

export const exploracionRutaResponseSchema = z.object({
  ruta_actual: z.string(),
  ruta_padre: z.string().nullable().optional(),
  carpetas: z.array(z.string()),
  archivos_sql: z.array(archivoSqlItemSchema),
  unidades_disponibles: z.array(z.string()),
});
export type ExploracionRutaResponse = z.infer<typeof exploracionRutaResponseSchema>;

export const restaurarRespaldoResponseSchema = z.object({
  mensaje: z.string(),
  archivo: z.string(),
  iniciado_en: z.string(),
});
export type RestaurarRespaldoResponse = z.infer<typeof restaurarRespaldoResponseSchema>;

export const subirRespaldoResponseSchema = z.object({
  mensaje: z.string(),
  archivo: z.string(),
  ruta_completa: z.string(),
  tamano_formateado: z.string(),
});
export type SubirRespaldoResponse = z.infer<typeof subirRespaldoResponseSchema>;
