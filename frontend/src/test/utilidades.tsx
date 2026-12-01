import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, within, type RenderOptions } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactElement, ReactNode } from "react";
import { MemoryRouter } from "react-router-dom";

import { ProveedorSesion } from "../app/sesion";

export function clientePruebas(): QueryClient {
  return new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 }, mutations: { retry: false } } });
}

/** Renderiza con QueryClient y router de memoria (sin proveedor de sesión). */
export function renderizar(ui: ReactElement, opciones: RenderOptions & { ruta?: string } = {}) {
  const { ruta = "/", ...resto } = opciones;
  const cliente = clientePruebas();
  const Envoltorio = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={cliente}>
      <MemoryRouter initialEntries={[ruta]}>{children}</MemoryRouter>
    </QueryClientProvider>
  );
  return { ...render(ui, { wrapper: Envoltorio, ...resto }), cliente };
}

/** Renderiza con proveedor de sesión (para pruebas de rutas protegidas y login). */
export function renderizarConSesion(ui: ReactElement, opciones: { ruta?: string } = {}) {
  const cliente = clientePruebas();
  const Envoltorio = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={cliente}>
      <MemoryRouter initialEntries={[opciones.ruta ?? "/"]}>
        <ProveedorSesion>{children}</ProveedorSesion>
      </MemoryRouter>
    </QueryClientProvider>
  );
  return { ...render(ui, { wrapper: Envoltorio }), cliente };
}

export const YO_ADMIN = {
  nip: "900001",
  nombre: "ADMINISTRADOR DE PRUEBA",
  rol: "administrador" as const,
  debe_cambiar_clave: false,
  permisos: [
    "contactos.view_contacto",
    "contactos.add_contacto",
    "contactos.change_contacto",
    "vehiculos.view_moto",
    "vehiculos.add_moto",
    "vehiculos.change_moto",
    "vehiculos.view_marca",
    "vehiculos.add_marca",
    "vehiculos.delete_marca",
    "vehiculos.view_linea",
    "vehiculos.add_linea",
    "vehiculos.delete_linea",
    "revisiones.view_revision",
    "revisiones.add_revision",
    "revisiones.change_revision",
    "revisiones.view_soat",
    "revisiones.add_soat",
    "revisiones.change_soat",
    "llamadas.view_llamadartm",
    "llamadas.add_llamadartm",
    "llamadas.change_llamadartm",
    "llamadas.view_llamadacumpleanos",
    "llamadas.add_llamadacumpleanos",
    "llamadas.change_llamadacumpleanos",
    "llamadas.view_llamadasoat",
    "llamadas.add_llamadasoat",
    "llamadas.change_llamadasoat",
    "cuentas.view_usuario",
    "contactos.exportar_sarlaft",
    "abonos.view_abono",
    "abonos.add_abono",
    "abonos.usar_abono",
    "abonos.anular_abono",
    "abonos.ver_informe_abonos",
    "abonos.change_abono",
    "abonos.ver_saldo_cliente",
  ],
};

export const CONTACTO = {
  nip: "1000000001",
  nombre: "CLIENTE DE PRUEBA",
  telefono: "",
  celular: "3000000000",
  dia_nac: 15,
  mes_nac: 5,
  mes_nac_nombre: "Mayo",
  direccion: "CRA 1 N 2-3",
  correo: "cliente@ejemplo.test",
  estado: "habilitado" as const,
  usuario: "OPERADOR",
  fecha_registro: "2026-11-06T13:56:15-05:00",
  cumple_confir: false,
  contactar_cumpleanos: true,
  contactar_soat: true,
  contactar_rtm: true,
  tipo_documento: "Cédula de ciudadanía",
  nombres: "CLIENTE",
  apellidos: "DE PRUEBA",
  fecha_nacimiento: null,
  lugar_nacimiento: "Colombia",
  pais: "Colombia",
  departamento: "Santander",
  ciudad: "Barrancabermeja",
  ciiu: "",
  moneda_extranjera: "No",
  cuenta1_tipo: "",
  cuenta1_numero: "",
  cuenta1_banco: "",
  cuenta2_tipo: "",
  cuenta2_numero: "",
  cuenta2_banco: "",
  cuenta3_tipo: "",
  cuenta3_numero: "",
  cuenta3_banco: "",
  declara_origen_fondos: "si",
  declara_info_incompleta: "si",
  sarlaft_faltantes: [] as string[],
  creado_en: null,
  actualizado_en: null,
  creado_por: "",
  actualizado_por: "",
};

/** Contacto del sistema anterior: sin datos SARLAFT. */
export const CONTACTO_LEGADO = {
  ...CONTACTO,
  nip: "1000000009",
  nombre: "CLIENTE ANTIGUO",
  tipo_documento: "",
  nombres: "",
  apellidos: "",
  lugar_nacimiento: "",
  moneda_extranjera: "",
  declara_origen_fondos: "",
  declara_info_incompleta: "",
  sarlaft_faltantes: [
    "tipo_documento",
    "nombres",
    "apellidos",
    "lugar_nacimiento",
    "moneda_extranjera",
    "declara_origen_fondos",
    "declara_info_incompleta",
  ],
};

/** Llena los campos obligatorios del SARLAFT dentro de un contenedor (diálogo o grupo). */
export async function llenarSarlaft(contenedor: HTMLElement, nombres = "nueva", apellidos = "persona") {
  const en = within(contenedor);
  await userEvent.selectOptions(await en.findByLabelText(/Tipo de documento/), "Cédula de ciudadanía");
  // Pegar (y no teclear letra por letra) mantiene los eventos de cambio y evita que la prueba pase de 5 s con cobertura.
  await userEvent.click(en.getByLabelText(/^Nombres/));
  await userEvent.paste(nombres);
  await userEvent.click(en.getByLabelText(/^Apellidos/));
  await userEvent.paste(apellidos);
  await userEvent.selectOptions(en.getByLabelText(/Lugar de nacimiento/), "Colombia");
  await userEvent.selectOptions(en.getByLabelText(/moneda extranjera/), "No");
  await userEvent.selectOptions(en.getByLabelText(/origen de fondos/), "si");
  await userEvent.selectOptions(en.getByLabelText(/información incompleta/), "si");
}

/** Listas permitidas (recortadas) de GET /contactos/sarlaft/opciones. */
export const OPCIONES_SARLAFT = {
  tipo_documento: ["Cédula de ciudadanía", "Cédula de extranjería", "Pasaporte"],
  lugar_nacimiento: ["Colombia", "Venezuela", "Otro"],
  pais: ["Colombia", "Venezuela", "Otro"],
  departamento: ["Antioquia", "Santander"],
  ciiu: ["4520 - Mantenimiento y reparación de vehículos automotores", "4923 - Transporte de carga por carretera"],
  moneda_extranjera: ["Sí", "No"],
  declara_origen_fondos: ["si", "no"],
  declara_info_incompleta: ["si", "no"],
  cuenta1_tipo: ["Ahorros", "Corriente", "AFC"],
  cuenta2_tipo: ["Ahorros", "Corriente", "AFC"],
  cuenta3_tipo: ["Ahorros", "Corriente", "AFC"],
  obligatorios: [
    "tipo_documento",
    "nombres",
    "apellidos",
    "lugar_nacimiento",
    "moneda_extranjera",
    "declara_origen_fondos",
    "declara_info_incompleta",
  ],
};

export function paginado<T>(datos: T[], total = datos.length) {
  return {
    data: datos,
    meta: { page: { number: 1, size: 25, total, total_pages: Math.max(1, Math.ceil(total / 25)) } },
    links: { self: null, next: null, prev: null, first: null, last: null },
  };
}
