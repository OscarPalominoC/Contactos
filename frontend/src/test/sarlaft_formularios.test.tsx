import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { PaginaContactos } from "../features/contactos/PaginaContactos";
import { PaginaFichaContacto } from "../features/contactos/PaginaFichaContacto";
import { PaginaDetalleMoto } from "../features/motos/PaginaMotos";
import { ApiError } from "../services/apiClient";
import { CONTACTO, CONTACTO_LEGADO, llenarSarlaft, OPCIONES_SARLAFT, paginado, renderizar, YO_ADMIN } from "./utilidades";

const api = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() }));
vi.mock("../services/apiClient", async (original) => ({
  ...(await original<typeof import("../services/apiClient")>()),
  apiClient: api,
}));
vi.mock("../app/sesion", () => ({
  useSesion: () => ({ usuario: YO_ADMIN, estado: "autenticado", puede: (p: string) => YO_ADMIN.permisos.includes(p) }),
}));

const AUD = { creado_en: null, actualizado_en: null, creado_por: "", actualizado_por: "" };
const MOTO = {
  placa: "ABC12D",
  tipo_vehiculo: "motocicleta",
  marca: "HONDA",
  modelo: "2024",
  linea: "XR 190L",
  cilindraje: 190,
  nip_contacto: CONTACTO.nip,
  nro_soat: "",
  fecha_soat: null,
  fecha_venc_soat: null,
  nro_certificado: "",
  fecha_rtmg: null,
  fecha_venc_rtmg: null,
  ...AUD,
};
const MOTO_2 = { ...MOTO, placa: "XYZ98E", marca: "YAMAHA", linea: "NMAX" };
const REVISION = {
  id: 1,
  certificado: "RTM-1",
  placa: "XYZ98E",
  soat: "",
  fecha_soat: null,
  fecha_venc_soat: null,
  fecha_certificado: "2026-11-28",
  fecha_venc_certificado: "2027-11-28",
  nro_autodeclaracion_runt: "",
  nro_solicitud_runt: "",
  nro_certificado_runt: "",
  fecha_registro_runt: null,
  estado: "VIGENTE",
  estado_actual: "VIGENTE",
  usuario: "",
  fecha_registro: null,
  ...AUD,
};
const SOAT = {
  soat: "999-MUNDIAL",
  placa: "XYZ98E",
  aseguradora: "MUNDIAL",
  fecha_soat: "2026-11-28",
  fecha_venc_soat: "2027-11-28",
  estado: "VIGENTE",
  estado_actual: "VIGENTE",
  usuario: "",
  fecha_registro: null,
  ...AUD,
};

function ficha(contacto: typeof CONTACTO, motos: (typeof MOTO)[]) {
  return { contacto, motos, revisiones: [], soats: [], llamadas_cumpleanos: [], llamadas_rtm: [], llamadas_soat: [] };
}

/** Respuestas GET por prefijo de ruta (gana el prefijo más largo). */
function responderGet(mapa: Record<string, unknown>) {
  api.get.mockImplementation(async (ruta: string) => {
    const clave = Object.keys(mapa)
      .sort((a, b) => b.length - a.length)
      .find((k) => ruta.startsWith(k));
    if (clave === undefined) throw new ApiError({ type: "x", title: "No encontrado", status: 404, detail: `Sin mock para ${ruta}` });
    return { data: mapa[clave] };
  });
}

function cuerpo(metodo: typeof api.post): Record<string, unknown> {
  return metodo.mock.calls.at(-1)?.[1] as Record<string, unknown>;
}

function rutaFicha(nip: string) {
  return renderizar(
    <Routes>
      <Route path="/contactos/:nip" element={<PaginaFichaContacto />} />
    </Routes>,
    { ruta: `/contactos/${nip}` },
  );
}

beforeEach(() => {
  for (const f of Object.values(api)) f.mockReset();
});

describe("Contacto con el formato de la planilla SARLAFT", () => {
  it("muestra los campos en el orden de la planilla y crea el contacto sin 'nombre' suelto", async () => {
    responderGet({ "/contactos/sarlaft/opciones": OPCIONES_SARLAFT, "/contactos": paginado([]) });
    api.post.mockResolvedValueOnce({ data: { ...CONTACTO, nip: "7654321" } });
    renderizar(<PaginaContactos />);
    await userEvent.click(screen.getByRole("button", { name: "Nuevo contacto" }));
    const dialogo = screen.getByRole("dialog", { name: "Nuevo contacto" });

    const etiquetas = Array.from(dialogo.querySelectorAll("label")).map((l) => l.textContent?.replace(/\s*\*.*$/, "").trim());
    const orden = ["Tipo de documento", "Número de documento", "Nombres", "Apellidos", "Fecha de nacimiento", "Lugar de nacimiento", "Dirección", "País", "Departamento", "Ciudad", "Teléfono principal", "Correo electrónico", "Actividad económica (CIIU)"];
    const posiciones = orden.map((e) => etiquetas.indexOf(e));
    expect(posiciones.every((p) => p >= 0)).toBe(true);
    expect([...posiciones].sort((a, b) => a - b)).toEqual(posiciones);

    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    expect(within(dialogo).getAllByText("Este dato es obligatorio para el SARLAFT.").length).toBeGreaterThanOrEqual(7);
    expect(api.post).not.toHaveBeenCalled();

    await userEvent.type(within(dialogo).getByLabelText(/Número de documento/), "7654321");
    await llenarSarlaft(dialogo);
    await userEvent.type(within(dialogo).getByLabelText("Fecha de nacimiento"), "1990-07-14");
    await userEvent.type(within(dialogo).getByLabelText("Teléfono principal"), "3001112233");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledOnce());
    const enviado = cuerpo(api.post);
    expect(enviado).toMatchObject({
      nip: "7654321",
      tipo_documento: "Cédula de ciudadanía",
      nombres: "nueva",
      apellidos: "persona",
      fecha_nacimiento: "1990-07-14",
      lugar_nacimiento: "Colombia",
      celular: "3001112233",
      moneda_extranjera: "No",
      declara_origen_fondos: "si",
      declara_info_incompleta: "si",
    });
    expect(enviado).not.toHaveProperty("nombre");
  });

  it("una cuenta bancaria a medias se marca antes de enviar", async () => {
    responderGet({ "/contactos/sarlaft/opciones": OPCIONES_SARLAFT, "/contactos": paginado([]) });
    renderizar(<PaginaContactos />);
    await userEvent.click(screen.getByRole("button", { name: "Nuevo contacto" }));
    const dialogo = screen.getByRole("dialog", { name: "Nuevo contacto" });
    await userEvent.type(within(dialogo).getByLabelText(/Número de documento/), "7654321");
    await llenarSarlaft(dialogo);
    await userEvent.selectOptions(within(dialogo).getByLabelText("Cuenta 1 - Tipo"), "Ahorros");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    expect(within(dialogo).getAllByText("Complete los tres datos de la cuenta.")).toHaveLength(2);
    expect(api.post).not.toHaveBeenCalled();
  });

  it("al abrir un cliente con el SARLAFT incompleto se avisa en un modal y se ofrece actualizarlo", async () => {
    responderGet({
      [`/contactos/${CONTACTO_LEGADO.nip}/ficha`]: ficha(CONTACTO_LEGADO, []),
      "/contactos/sarlaft/opciones": OPCIONES_SARLAFT,
    });
    rutaFicha(CONTACTO_LEGADO.nip);
    const aviso = await screen.findByRole("dialog", { name: "Actualización SARLAFT pendiente" });
    expect(aviso).toHaveTextContent("Debe actualizar la información del cliente debido al SARLAFT");
    expect(aviso).toHaveTextContent("Tipo de documento");
    expect(aviso).toHaveTextContent("Nombres");
    await userEvent.click(within(aviso).getByRole("button", { name: "Actualizar ahora" }));
    expect(screen.getByRole("dialog", { name: "Editar contacto" })).toBeInTheDocument();
  });

  it.each([
    ["JUAN CARLOS PEREZ GOMEZ", "JUAN CARLOS", "PEREZ GOMEZ"],
    ["ANA PEREZ GOMEZ", "ANA", "PEREZ GOMEZ"],
    ["LUIS PEREZ", "LUIS", "PEREZ"],
    ["CLIENTE", "CLIENTE", ""],
  ])("al editar el SARLAFT de %s ya aparece el nombre en Nombres y Apellidos", async (nombre, nombres, apellidos) => {
    const legado = { ...CONTACTO_LEGADO, nombre };
    responderGet({ [`/contactos/${legado.nip}/ficha`]: ficha(legado, []), "/contactos/sarlaft/opciones": OPCIONES_SARLAFT });
    rutaFicha(legado.nip);
    const aviso = await screen.findByRole("dialog", { name: "Actualización SARLAFT pendiente" });
    await userEvent.click(within(aviso).getByRole("button", { name: "Actualizar ahora" }));
    const dialogo = screen.getByRole("dialog", { name: "Editar contacto" });
    expect(within(dialogo).getByLabelText(/^Nombres/)).toHaveValue(nombres);
    expect(within(dialogo).getByLabelText(/^Apellidos/)).toHaveValue(apellidos);
  });

  it("un cliente completo no ve el aviso", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha(CONTACTO, [MOTO]) });
    rutaFicha(CONTACTO.nip);
    await screen.findByRole("heading", { level: 1, name: CONTACTO.nombre });
    expect(screen.queryByRole("dialog", { name: "Actualización SARLAFT pendiente" })).toBeNull();
  });
});

describe("Ficha del contacto: agregar moto, RTM y SOAT", () => {
  beforeEach(() => {
    responderGet({
      [`/contactos/${CONTACTO.nip}/ficha`]: ficha(CONTACTO, [MOTO, MOTO_2]),
      [`/contactos/${CONTACTO.nip}`]: CONTACTO,
      "/contactos/sarlaft/opciones": OPCIONES_SARLAFT,
      "/motos/ABC12D": MOTO,
      "/motos/XYZ98E": MOTO_2,
      "/marcas": paginado([{ codigo: "HO", nombre: "HONDA" }]),
      "/lineas": paginado([{ linea: "CB 125", marca: "HO", marca_nombre: "HONDA" }]),
    });
  });

  it("agregar moto llena los datos del cliente sin dejarlos editar", async () => {
    api.post.mockResolvedValueOnce({ data: { ...MOTO, placa: "NEW12A" } });
    rutaFicha(CONTACTO.nip);
    await userEvent.click(await screen.findByRole("button", { name: "Agregar moto" }));
    const dialogo = screen.getByRole("dialog", { name: "Nueva moto" });
    const cliente = within(dialogo).getByRole("group", { name: "Cliente" });
    expect(cliente).toHaveTextContent(CONTACTO.nombre);
    expect(cliente).toHaveTextContent("1000000001");
    expect(cliente).toHaveTextContent("3000000000");
    expect(within(within(dialogo).getByLabelText("Tipo de vehículo")).getByRole("option", { name: "Automóvil" })).toHaveValue("automovil");
    expect(within(dialogo).queryByLabelText(/Documento del propietario/)).toBeNull();

    await userEvent.type(within(dialogo).getByLabelText(/Placa/), "new12a");
    await userEvent.selectOptions(within(dialogo).getByLabelText("Tipo de vehículo"), "motocicleta");
    await userEvent.selectOptions(within(dialogo).getByLabelText(/Marca/), await within(dialogo).findByRole("option", { name: "HONDA" }));
    await userEvent.type(within(dialogo).getByLabelText("Cilindraje (c.c.)"), "150");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledOnce());
    expect(api.post.mock.calls[0]?.[0]).toBe("/motos");
    expect(cuerpo(api.post)).toMatchObject({ placa: "NEW12A", nip_contacto: CONTACTO.nip, tipo_vehiculo: "motocicleta", cilindraje: 150 });
  });

  it("ofrece vehículos grandes, acepta más de 2000 c.c. y envía la observación", async () => {
    api.post.mockResolvedValueOnce({ data: { ...MOTO, placa: "NEW12A" } });
    rutaFicha(CONTACTO.nip);
    await userEvent.click(await screen.findByRole("button", { name: "Agregar moto" }));
    const dialogo = screen.getByRole("dialog", { name: "Nueva moto" });
    const tipo = within(dialogo).getByLabelText("Tipo de vehículo");
    for (const nombre of ["Camioneta", "Bus", "Microbús", "Buseta", "Tractocamión", "Automóvil"]) {
      expect(within(tipo).getByRole("option", { name: nombre })).toBeInTheDocument();
    }
    const observacion = within(dialogo).getByLabelText("Observación");
    expect(observacion).toHaveAttribute("maxlength", "500");

    await userEvent.type(within(dialogo).getByLabelText(/Placa/), "new12a");
    await userEvent.selectOptions(tipo, "tractocamion");
    await userEvent.selectOptions(within(dialogo).getByLabelText(/Marca/), await within(dialogo).findByRole("option", { name: "HONDA" }));
    await userEvent.type(within(dialogo).getByLabelText("Cilindraje (c.c.)"), "12800");
    await userEvent.type(observacion, "Sin espejo");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledOnce());
    expect(cuerpo(api.post)).toMatchObject({ tipo_vehiculo: "tractocamion", cilindraje: 12800, observacion: "Sin espejo" });
  });

  it("agregar RTM desde la fila de la moto: la placa llega fija y se ven los datos del propietario", async () => {
    api.post.mockResolvedValueOnce({ data: REVISION });
    rutaFicha(CONTACTO.nip);
    await userEvent.click(await screen.findByRole("button", { name: "Agregar RTM a la moto XYZ98E" }));
    const dialogo = screen.getByRole("dialog", { name: "Registrar revisión RTM" });
    expect(within(dialogo).queryByRole("combobox", { name: /^Moto/ })).not.toBeInTheDocument();
    const propietario = await within(dialogo).findByRole("group", { name: "Propietario" });
    expect(propietario).toHaveTextContent(CONTACTO.nombre);
    expect(within(dialogo).getByRole("checkbox", { name: /persona diferente al propietario/ })).not.toBeChecked();

    await userEvent.type(within(dialogo).getByLabelText(/Número de certificado/), "rtm-1");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledOnce());
    expect(api.post.mock.calls[0]?.[0]).toBe("/revisiones");
    expect(cuerpo(api.post)).toMatchObject({ certificado: "rtm-1", placa: "XYZ98E", presentante_diferente: false });
    expect(cuerpo(api.post)).not.toHaveProperty("presentante");
  });

  it("si la moto la trae otra persona se piden sus datos SARLAFT y se envían como presentante", async () => {
    api.post.mockResolvedValueOnce({ data: REVISION });
    rutaFicha(CONTACTO.nip);
    await userEvent.click(await screen.findByRole("button", { name: "Agregar RTM a la moto ABC12D" }));
    const dialogo = screen.getByRole("dialog", { name: "Registrar revisión RTM" });
    await userEvent.type(within(dialogo).getByLabelText(/Número de certificado/), "RTM-2");
    await userEvent.click(within(dialogo).getByRole("checkbox", { name: /persona diferente al propietario/ }));
    const presentante = within(dialogo).getByRole("group", { name: "Datos SARLAFT de quien trae la moto" });
    await userEvent.type(within(presentante).getByLabelText(/Número de documento/), "5550001");
    await userEvent.tab();
    expect(await within(presentante).findByText(/Persona nueva/)).toBeInTheDocument();
    await llenarSarlaft(presentante, "favor", "vecino");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledOnce());
    expect(cuerpo(api.post)).toMatchObject({
      placa: "ABC12D",
      presentante_diferente: true,
      presentante: { nip: "5550001", nombres: "favor", apellidos: "vecino", tipo_documento: "Cédula de ciudadanía" },
    });
  });

  it("un presentante ya registrado se llena solo con sus datos", async () => {
    const vecino = { ...CONTACTO, nip: "5550002", nombre: "VECINO CONOCIDO", nombres: "VECINO", apellidos: "CONOCIDO" };
    responderGet({
      [`/contactos/${CONTACTO.nip}/ficha`]: ficha(CONTACTO, [MOTO]),
      [`/contactos/${CONTACTO.nip}`]: CONTACTO,
      "/contactos/5550002": vecino,
      "/contactos/sarlaft/opciones": OPCIONES_SARLAFT,
      "/motos/ABC12D": MOTO,
    });
    rutaFicha(CONTACTO.nip);
    await userEvent.click(await screen.findByRole("button", { name: "Agregar RTM a la moto ABC12D" }));
    const dialogo = screen.getByRole("dialog", { name: "Registrar revisión RTM" });
    await userEvent.click(within(dialogo).getByRole("checkbox", { name: /persona diferente al propietario/ }));
    const presentante = within(dialogo).getByRole("group", { name: "Datos SARLAFT de quien trae la moto" });
    await userEvent.type(within(presentante).getByLabelText(/Número de documento/), "5550002");
    await userEvent.tab();
    expect(await within(presentante).findByText(/ya está registrada/)).toBeInTheDocument();
    expect(within(presentante).getByLabelText(/^Nombres/)).toHaveValue("VECINO");
    expect(within(presentante).getByLabelText(/^Apellidos/)).toHaveValue("CONOCIDO");
  });

  it("los errores del servidor del presentante aparecen en su campo", async () => {
    api.post.mockRejectedValueOnce(
      new ApiError({
        type: "/problemas/datos-invalidos",
        title: "Datos inválidos",
        status: 422,
        detail: "Revise los campos marcados.",
        errors: { presentante: { nombres: ["Nombre rechazado por el servidor."] } },
      }),
    );
    rutaFicha(CONTACTO.nip);
    await userEvent.click(await screen.findByRole("button", { name: "Agregar RTM a la moto ABC12D" }));
    const dialogo = screen.getByRole("dialog", { name: "Registrar revisión RTM" });
    await userEvent.type(within(dialogo).getByLabelText(/Número de certificado/), "RTM-3");
    await userEvent.click(within(dialogo).getByRole("checkbox", { name: /persona diferente al propietario/ }));
    const presentante = within(dialogo).getByRole("group", { name: "Datos SARLAFT de quien trae la moto" });
    await userEvent.type(within(presentante).getByLabelText(/Número de documento/), "5550001");
    await llenarSarlaft(presentante);
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    expect(await within(presentante).findByText("Nombre rechazado por el servidor.")).toBeInTheDocument();
  });

  it("agregar SOAT desde la fila de la moto: se envía su placa", async () => {
    api.post.mockResolvedValueOnce({ data: SOAT });
    rutaFicha(CONTACTO.nip);
    await userEvent.click(await screen.findByRole("button", { name: "Agregar SOAT a la moto XYZ98E" }));
    const dialogo = screen.getByRole("dialog", { name: "Registrar SOAT" });
    await userEvent.type(within(dialogo).getByLabelText(/Número de póliza/), "999");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledOnce());
    expect(api.post.mock.calls[0]?.[0]).toBe("/soats");
    expect(cuerpo(api.post)).toMatchObject({ numero: "999", aseguradora: "MUNDIAL", placa: "XYZ98E" });
  });

  it("RTM y SOAT ya no están en el encabezado: se agregan desde cada moto", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha(CONTACTO, []) });
    rutaFicha(CONTACTO.nip);
    expect(await screen.findByRole("button", { name: "Agregar moto" })).toBeEnabled();
    expect(screen.queryByRole("button", { name: /^Agregar (RTM|SOAT)/ })).not.toBeInTheDocument();
  });
});

describe("RTM de una moto cuyo propietario no tiene el SARLAFT completo", () => {
  it("avisa que falta el SARLAFT y ofrece actualizar al propietario", async () => {
    const motoLegado = { ...MOTO, nip_contacto: CONTACTO_LEGADO.nip };
    responderGet({
      [`/contactos/${CONTACTO_LEGADO.nip}/ficha`]: ficha(CONTACTO_LEGADO, [motoLegado]),
      [`/contactos/${CONTACTO_LEGADO.nip}`]: CONTACTO_LEGADO,
      "/contactos/sarlaft/opciones": OPCIONES_SARLAFT,
      "/motos/ABC12D": motoLegado,
    });
    rutaFicha(CONTACTO_LEGADO.nip);
    await userEvent.click(within(await screen.findByRole("dialog", { name: "Actualización SARLAFT pendiente" })).getByRole("button", { name: "Más tarde" }));
    await userEvent.click(screen.getByRole("button", { name: "Agregar RTM a la moto ABC12D" }));
    const dialogo = screen.getByRole("dialog", { name: "Registrar revisión RTM" });
    expect(await within(dialogo).findByText(/El propietario tiene el SARLAFT incompleto/)).toBeInTheDocument();
    await userEvent.click(within(dialogo).getByRole("button", { name: "Actualizar datos del propietario" }));
    expect(screen.getByRole("dialog", { name: "Editar contacto" })).toBeInTheDocument();
  });

  it("con el propietario completo el formulario no muestra el aviso de SARLAFT incompleto", async () => {
    responderGet({
      [`/contactos/${CONTACTO.nip}/ficha`]: ficha(CONTACTO, [MOTO]),
      [`/contactos/${CONTACTO.nip}`]: CONTACTO,
      "/contactos/sarlaft/opciones": OPCIONES_SARLAFT,
      "/motos/ABC12D": MOTO,
    });
    rutaFicha(CONTACTO.nip);
    await userEvent.click(await screen.findByRole("button", { name: "Agregar RTM a la moto ABC12D" }));
    const dialogo = screen.getByRole("dialog", { name: "Registrar revisión RTM" });
    expect(await within(dialogo).findByRole("group", { name: "Propietario" })).toHaveTextContent(CONTACTO.nombre);
    expect(within(dialogo).queryByText(/El propietario tiene el SARLAFT incompleto/)).not.toBeInTheDocument();
    expect(within(dialogo).queryByRole("button", { name: "Actualizar datos del propietario" })).not.toBeInTheDocument();
  });
});

describe("Detalle de la moto: agregar RTM y SOAT", () => {
  beforeEach(() => {
    responderGet({
      "/motos/ABC12D": { ...MOTO, propietario: { nip: CONTACTO.nip, nombre: CONTACTO.nombre, celular: CONTACTO.celular } },
      [`/contactos/${CONTACTO.nip}`]: CONTACTO,
      "/contactos/sarlaft/opciones": OPCIONES_SARLAFT,
      "/revisiones": paginado([]),
      "/soats": paginado([]),
      "/llamadas-rtm": paginado([]),
    });
  });

  function rutaMoto() {
    return renderizar(
      <Routes>
        <Route path="/motos/:placa" element={<PaginaDetalleMoto />} />
      </Routes>,
      { ruta: "/motos/ABC12D" },
    );
  }

  it("muestra la observación del vehículo", async () => {
    responderGet({
      "/motos/ABC12D": { ...MOTO, observacion: "Sin espejo derecho" },
      "/revisiones": paginado([]),
      "/soats": paginado([]),
      "/llamadas-rtm": paginado([]),
    });
    rutaMoto();
    expect(await screen.findByText("Sin espejo derecho")).toBeInTheDocument();
  });

  it("agregar RTM deja la placa fija", async () => {
    rutaMoto();
    await userEvent.click(await screen.findByRole("button", { name: "Agregar RTM" }));
    const dialogo = screen.getByRole("dialog", { name: "Registrar revisión RTM" });
    expect(within(dialogo).getByLabelText(/^Placa/)).toHaveValue("ABC12D");
    expect(within(dialogo).getByLabelText(/^Placa/)).toBeDisabled();
    expect(await within(dialogo).findByRole("group", { name: "Propietario" })).toHaveTextContent(CONTACTO.nombre);
  });

  it("agregar SOAT deja la placa fija", async () => {
    rutaMoto();
    await userEvent.click(await screen.findByRole("button", { name: "Agregar SOAT" }));
    const dialogo = screen.getByRole("dialog", { name: "Registrar SOAT" });
    expect(within(dialogo).getByLabelText(/^Placa/)).toHaveValue("ABC12D");
    expect(within(dialogo).getByLabelText(/^Placa/)).toBeDisabled();
  });
});

describe("Búsqueda de contactos por placa", () => {
  it("la caja de búsqueda acepta placa y la envía en filter[q]", async () => {
    responderGet({ "/contactos": paginado([CONTACTO]) });
    renderizar(<PaginaContactos />);
    await userEvent.type(screen.getByLabelText("Buscar por documento, nombre o placa"), "abc12d");
    await waitFor(() =>
      expect(api.get).toHaveBeenLastCalledWith("/contactos", expect.objectContaining({ params: expect.objectContaining({ "filter[q]": "abc12d" }) })),
    );
  });
});
