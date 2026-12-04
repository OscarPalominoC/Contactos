import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { PaginaInformeAbonos } from "../features/abonos/PaginaInformeAbonos";
import { PaginaReciboAbono } from "../features/abonos/PaginaReciboAbono";
import { PaginaSaldoCliente } from "../features/abonos/PaginaSaldoCliente";
import { PaginaFichaContacto } from "../features/contactos/PaginaFichaContacto";
import { ApiError } from "../services/apiClient";
import { numeroALetras } from "../utils/letras";
import { hoyBogota } from "../utils/formatters";
import { CONTACTO, renderizar, YO_ADMIN } from "./utilidades";

const api = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() }));
vi.mock("../services/apiClient", async (original) => ({
  ...(await original<typeof import("../services/apiClient")>()),
  apiClient: api,
}));
/** Sesión de las pruebas: administrador por defecto; algunas pruebas usan el rol «usuario». */
const sesion = vi.hoisted(() => ({ permisos: null as string[] | null }));
vi.mock("../app/sesion", () => ({
  useSesion: () => {
    const permisos = sesion.permisos ?? YO_ADMIN.permisos;
    return { usuario: YO_ADMIN, estado: "autenticado", puede: (p: string) => permisos.includes(p) };
  },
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
const ABONO = {
  consecutivo: 15,
  fecha: "2026-11-28T10:30:00-05:00",
  tipo: "rtm",
  tipo_nombre: "Revisión técnico-mecánica",
  placa: "ABC12D",
  nip_contacto: CONTACTO.nip,
  nombre_cliente: CONTACTO.nombre,
  cedula: CONTACTO.nip,
  tipo_vehiculo: "Motocicleta",
  valor: 150000,
  valor_letras: "CIENTO CINCUENTA MIL PESOS M/CTE",
  saldo: 150000,
  valor_usado: 0,
  usos: [] as unknown[],
  estado: "activo",
  estado_nombre: "Activo",
  sede: "motoestetica",
  sede_nombre: "CDA Motoestética",
  usado_en: null,
  usado_por: "",
  observacion_uso: "",
  revision: null,
  soat: null,
  anulado_en: null,
  anulado_por: "",
  motivo_anulacion: "",
  ...AUD,
};
const ABONO_SOAT_USADO = { ...ABONO, consecutivo: 16, tipo: "soat", tipo_nombre: "SOAT", placa: "XYZ98E", estado: "usado", estado_nombre: "Usado", saldo: 0, valor_usado: 150000 };
const ABONO_XYZ = { ...ABONO, consecutivo: 18, placa: "XYZ98E", valor: 80000, saldo: 50000, valor_usado: 30000 };
const USO = {
  uso: 3,
  fecha: "2026-11-29T09:00:00-05:00",
  tipo: "soat",
  tipo_nombre: "SOAT",
  placa: "ABC12D",
  documento: "77-SURA",
  valor: 30000,
  saldo_despues: 50000,
  usado_por: "CAJERO",
};
const REVISION = {
  id: 1,
  certificado: "RTM-9",
  placa: "ABC12D",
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
const EMPRESA = {
  nombre: "CHECK LTDA.",
  nit: "900.225.272-8",
  direccion: "Carrera 4a No. 51-11/17 Sector Comercial",
  ciudad: "Barrancabermeja",
  telefonos: "607 6111581 - 607 6224466",
  celular: "320 802 2087",
};
const EMPRESA_MOTOESTETICA = {
  ...EMPRESA,
  direccion: "Cra. 28 #46-54 Barrio Palmira",
  telefonos: "",
  celular: "323 242 5951 - 320 802 0798",
};
const RECIBO = { empresa: EMPRESA, leyenda: "NO SE HACE DEVOLUCIÓN DE DINERO", abono: ABONO, valor_soat: null, valor_rtm: 150000, total: 150000 };

function ficha(abonos: unknown[] = []) {
  return {
    contacto: CONTACTO,
    motos: [MOTO, MOTO_2],
    revisiones: [REVISION],
    soats: [],
    abonos,
    usos_abonos: [],
    llamadas_cumpleanos: [],
    llamadas_rtm: [],
    llamadas_soat: [],
  };
}

function responderGet(mapa: Record<string, unknown>) {
  api.get.mockImplementation(async (ruta: string) => {
    const clave = Object.keys(mapa)
      .sort((a, b) => b.length - a.length)
      .find((k) => ruta.startsWith(k));
    if (clave === undefined) throw new ApiError({ type: "x", title: "No encontrado", status: 404, detail: `Sin mock para ${ruta}` });
    return { data: mapa[clave] };
  });
}

function rutas(inicial: string) {
  return renderizar(
    <Routes>
      <Route path="/contactos/:nip" element={<PaginaFichaContacto />} />
      <Route path="/abonos/:consecutivo/recibo" element={<PaginaReciboAbono />} />
      <Route path="/abonos/informe" element={<PaginaInformeAbonos />} />
      <Route path="/abonos/saldo/:nip" element={<PaginaSaldoCliente />} />
    </Routes>,
    { ruta: inicial },
  );
}

beforeEach(() => {
  for (const f of Object.values(api)) f.mockReset();
  sesion.permisos = null;
});

describe("Valor en letras", () => {
  it.each([
    [0, "CERO PESOS M/CTE"],
    [1, "UN PESO M/CTE"],
    [21, "VEINTIÚN PESOS M/CTE"],
    [100, "CIEN PESOS M/CTE"],
    [101, "CIENTO UN PESOS M/CTE"],
    [21000, "VEINTIÚN MIL PESOS M/CTE"],
    [150000, "CIENTO CINCUENTA MIL PESOS M/CTE"],
    [1000000, "UN MILLÓN DE PESOS M/CTE"],
    [2150000, "DOS MILLONES CIENTO CINCUENTA MIL PESOS M/CTE"],
  ])("%i → %s", (valor, letras) => {
    expect(numeroALetras(valor)).toBe(letras);
  });
});

describe("Abonos en la ficha del contacto", () => {
  it("crea el abono con fecha, consecutivo y letras automáticos y abre el recibo", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha(), "/abonos/17/recibo": { ...RECIBO, abono: { ...ABONO, consecutivo: 17 } } });
    api.post.mockResolvedValueOnce({ data: { ...ABONO, consecutivo: 17, tipo: "soat", placa: "XYZ98E" } });
    rutas(`/contactos/${CONTACTO.nip}`);
    await userEvent.click(await screen.findByRole("button", { name: "Crear abono" }));
    const dialogo = screen.getByRole("dialog", { name: "Crear abono" });
    const automaticos = within(dialogo).getByRole("group", { name: "Datos automáticos" });
    expect(automaticos).toHaveTextContent("Se asigna al guardar");
    expect(automaticos).toHaveTextContent(CONTACTO.nombre);

    await userEvent.selectOptions(within(dialogo).getByLabelText(/^Tipo/), "soat");
    await userEvent.selectOptions(within(dialogo).getByLabelText(/^Moto/), "XYZ98E");
    await userEvent.type(within(dialogo).getByLabelText(/^Valor/), "150000");
    expect(automaticos).toHaveTextContent("CIENTO CINCUENTA MIL PESOS M/CTE");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledOnce());
    expect(api.post.mock.calls[0]?.[0]).toBe("/abonos");
    expect(api.post.mock.calls[0]?.[1]).toEqual({ tipo: "soat", placa: "XYZ98E", valor: 150000 });
    expect(await screen.findByRole("heading", { name: /Recibo de abono No\. 17/ })).toBeInTheDocument();
  });

  it("el valor debe ser mayor que cero", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha() });
    rutas(`/contactos/${CONTACTO.nip}`);
    await userEvent.click(await screen.findByRole("button", { name: "Crear abono" }));
    const dialogo = screen.getByRole("dialog", { name: "Crear abono" });
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    expect(within(dialogo).getByText("Escriba un valor mayor que cero, sin puntos.")).toBeInTheDocument();
    expect(api.post).not.toHaveBeenCalled();
  });

  it("muestra el historial de abonos por moto", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha([ABONO, ABONO_SOAT_USADO]) });
    rutas(`/contactos/${CONTACTO.nip}`);
    const seccion = await screen.findByRole("region", { name: "Abonos de ABC12D" });
    expect(within(seccion).getAllByText("$150.000").length).toBeGreaterThan(0);
    expect(within(seccion).getByText("Activo")).toBeInTheDocument();
    expect(within(seccion).getByRole("link", { name: "Ver recibo 15" })).toHaveAttribute("href", "/abonos/15/recibo");
    const otra = screen.getByRole("region", { name: "Abonos de XYZ98E" });
    expect(within(otra).getByRole("cell", { name: "Usado" })).toBeInTheDocument();
    expect(within(otra).queryByRole("button", { name: /Anular abono/ })).toBeNull();
  });

  it("anular pide el motivo y lo envía", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha([ABONO]) });
    api.post.mockResolvedValueOnce({ data: { ...ABONO, estado: "anulado", estado_nombre: "Anulado" } });
    rutas(`/contactos/${CONTACTO.nip}`);
    await userEvent.click(await screen.findByRole("button", { name: "Anular abono 15" }));
    const dialogo = screen.getByRole("dialog", { name: "Anular abono 15" });
    await userEvent.click(within(dialogo).getByRole("button", { name: "Anular" }));
    expect(within(dialogo).getByText("Escriba el motivo de la anulación.")).toBeInTheDocument();
    await userEvent.type(within(dialogo).getByLabelText(/Motivo/), "Valor mal digitado");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Anular" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledOnce());
    expect(api.post.mock.calls[0]?.[0]).toBe("/abonos/15/anular");
    expect(api.post.mock.calls[0]?.[1]).toEqual({ motivo: "Valor mal digitado" });
  });

  it("muestra lo usado, el saldo y para qué se usó cada abono, con el saldo por moto y el total", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha([ABONO, { ...ABONO_XYZ, usos: [USO] }]) });
    rutas(`/contactos/${CONTACTO.nip}`);
    const tarjeta = await screen.findByRole("region", { name: /^Abonos \(/ });
    expect(within(tarjeta).getByText(/Saldo disponible del cliente/)).toHaveTextContent("$200.000");
    const otra = screen.getByRole("region", { name: "Abonos de XYZ98E" });
    expect(within(otra).getByRole("heading", { name: /XYZ98E/ })).toHaveTextContent("Saldo $50.000");
    const fila = within(otra).getByRole("link", { name: "Ver recibo 18" }).closest("tr") as HTMLElement;
    expect(fila).toHaveTextContent("$30.000");
    expect(fila).toHaveTextContent("$50.000");
    expect(fila).toHaveTextContent("SOAT de ABC12D (77-SURA): $30.000");
    expect(within(fila).queryByRole("button", { name: /Anular abono/ })).toBeNull();
  });

  it("hacer efectivo con un valor general del saldo del cliente", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha([ABONO, ABONO_XYZ]) });
    api.post.mockResolvedValueOnce({ data: { id: 1 } });
    rutas(`/contactos/${CONTACTO.nip}`);
    await userEvent.click(await screen.findByRole("button", { name: "Hacer efectivo" }));
    const dialogo = screen.getByRole("dialog", { name: "Hacer efectivo los abonos" });
    await userEvent.selectOptions(within(dialogo).getByLabelText(/^Usado para/), "soat");
    await userEvent.selectOptions(within(dialogo).getByLabelText(/^Moto que paga/), "XYZ98E");
    expect(within(dialogo).getByRole("radio", { name: /Valor general/ })).toBeChecked();
    expect(dialogo).toHaveTextContent("Disponible: $200.000");
    await userEvent.type(within(dialogo).getByLabelText(/^Valor a usar/), "250000");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Hacer efectivo" }));
    expect(within(dialogo).getByText("No puede pasar de $200.000.")).toBeInTheDocument();
    await userEvent.clear(within(dialogo).getByLabelText(/^Valor a usar/));
    await userEvent.type(within(dialogo).getByLabelText(/^Valor a usar/), "180.000");
    await userEvent.type(within(dialogo).getByLabelText("Observación"), "Pagó el SOAT");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Hacer efectivo" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledOnce());
    expect(api.post.mock.calls[0]?.[0]).toBe("/abonos/hacer-efectivo");
    expect(api.post.mock.calls[0]?.[1]).toEqual({
      contacto: CONTACTO.nip,
      tipo: "soat",
      placa: "XYZ98E",
      modo: "general",
      valor: 180000,
      observacion: "Pagó el SOAT",
    });
  });

  it("hacer efectivo con un valor por cada moto y el documento pagado", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha([ABONO, ABONO_XYZ]) });
    api.post.mockResolvedValueOnce({ data: { id: 1 } });
    rutas(`/contactos/${CONTACTO.nip}`);
    await userEvent.click(await screen.findByRole("button", { name: "Hacer efectivo" }));
    const dialogo = screen.getByRole("dialog", { name: "Hacer efectivo los abonos" });
    await userEvent.selectOptions(within(dialogo).getByLabelText(/^Documento pagado/), "RTM-9");
    await userEvent.click(within(dialogo).getByRole("radio", { name: /Valor por moto/ }));
    const abc = within(dialogo).getByLabelText(/^Valor a usar de ABC12D/);
    const xyz = within(dialogo).getByLabelText(/^Valor a usar de XYZ98E/);
    expect(within(dialogo).getByText("Disponible: $50.000")).toBeInTheDocument();
    await userEvent.type(xyz, "60000");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Hacer efectivo" }));
    expect(within(dialogo).getByText("No puede pasar de $50.000.")).toBeInTheDocument();
    await userEvent.clear(xyz);
    await userEvent.type(xyz, "50000");
    await userEvent.type(abc, "100000");
    expect(dialogo).toHaveTextContent("Total a usar: $150.000");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Hacer efectivo" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledOnce());
    expect(api.post.mock.calls[0]?.[1]).toEqual({
      contacto: CONTACTO.nip,
      tipo: "rtm",
      placa: "ABC12D",
      documento: "RTM-9",
      modo: "por_moto",
      por_moto: [
        { placa: "ABC12D", valor: 100000 },
        { placa: "XYZ98E", valor: 50000 },
      ],
    });
  });

  it("por moto exige al menos un valor", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha([ABONO]) });
    rutas(`/contactos/${CONTACTO.nip}`);
    await userEvent.click(await screen.findByRole("button", { name: "Hacer efectivo" }));
    const dialogo = screen.getByRole("dialog", { name: "Hacer efectivo los abonos" });
    await userEvent.click(within(dialogo).getByRole("radio", { name: /Valor por moto/ }));
    await userEvent.click(within(dialogo).getByRole("button", { name: "Hacer efectivo" }));
    expect(within(dialogo).getByText("Escriba el valor a usar de al menos una moto.")).toBeInTheDocument();
    expect(api.post).not.toHaveBeenCalled();
  });

  it("sin saldo no ofrece hacer efectivo", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha([ABONO_SOAT_USADO]) });
    rutas(`/contactos/${CONTACTO.nip}`);
    await screen.findByRole("region", { name: "Abonos de XYZ98E" });
    expect(screen.queryByRole("button", { name: "Hacer efectivo" })).toBeNull();
  });
});

describe("Informe de abonos imprimible", () => {
  const INFORME = {
    empresa: EMPRESA,
    desde: "2026-11-01",
    hasta: "2026-11-30",
    resumen: {
      recibidos: { cantidad: 2, valor: 230000 },
      recibidos_por_tipo: { rtm: { cantidad: 2, valor: 230000 }, soat: { cantidad: 0, valor: 0 } },
      anulados: { cantidad: 1, valor: 30000 },
      usados: { cantidad: 1, valor: 30000 },
      usados_por_tipo: { rtm: { cantidad: 0, valor: 0 }, soat: { cantidad: 1, valor: 30000 } },
      saldo_pendiente: { cantidad: 2, valor: 200000 },
    },
    abonos: [ABONO, { ...ABONO_XYZ, usos: [USO] }],
    usos: [
      {
        id: 3,
        fecha: "2026-11-29T09:00:00-05:00",
        nip_contacto: CONTACTO.nip,
        nombre_cliente: CONTACTO.nombre,
        tipo: "soat",
        tipo_nombre: "SOAT",
        placa: "ABC12D",
        documento: "77-SURA",
        modo: "general",
        modo_nombre: "Valor general",
        valor: 30000,
        observacion: "",
        usado_por: "CAJERO",
        sede: "check_motos",
        detalles: [{ consecutivo: 18, placa: "XYZ98E", tipo_abono: "rtm", valor: 30000, saldo_despues: 50000 }],
      },
    ],
  };

  it("consulta el mes en curso, muestra el resumen y el detalle, y permite imprimir", async () => {
    const imprimir = vi.spyOn(window, "print").mockImplementation(() => undefined);
    responderGet({ "/abonos/informe": INFORME });
    rutas("/abonos/informe");
    const informe = await screen.findByRole("article", { name: "Informe de abonos" });
    const hoy = hoyBogota();
    expect(api.get).toHaveBeenCalledWith("/abonos/informe", expect.objectContaining({ params: { desde: `${hoy.slice(0, 7)}-01`, hasta: hoy } }));
    const resumen = within(informe).getByRole("table", { name: "Resumen" });
    expect(within(resumen).getByRole("row", { name: /Abonos recibidos 2 \$230\.000/ })).toBeInTheDocument();
    expect(within(resumen).getByRole("row", { name: /Usados para SOAT 1 \$30\.000/ })).toBeInTheDocument();
    expect(within(resumen).getByRole("row", { name: /Saldo pendiente por usar 2 \$200\.000/ })).toBeInTheDocument();
    const abonos = within(informe).getByRole("table", { name: "Abonos recibidos" });
    expect(within(abonos).getAllByRole("row")).toHaveLength(3);
    const usos = within(informe).getByRole("table", { name: "Abonos usados" });
    expect(within(usos).getByRole("row", { name: /SOAT de ABC12D/ })).toHaveTextContent("No. 18: $30.000");
    await userEvent.click(screen.getByRole("button", { name: "Imprimir" }));
    expect(imprimir).toHaveBeenCalledOnce();
  });
});

describe("Recibo de abono imprimible", () => {
  it("muestra los datos del recibo físico y permite imprimir", async () => {
    const imprimir = vi.spyOn(window, "print").mockImplementation(() => undefined);
    responderGet({ "/abonos/15/recibo": RECIBO });
    rutas("/abonos/15/recibo");
    const recibo = await screen.findByRole("article", { name: "Recibo de abono" });
    for (const texto of [
      "CHECK LTDA.",
      "NIT 900.225.272-8",
      "Carrera 4a No. 51-11/17 Sector Comercial",
      "Barrancabermeja",
      "Tels 607 6111581 - 607 6224466",
      "Cel 320 802 2087",
      "Sede: CDA Motoestética",
      CONTACTO.nombre,
      "1.000.000.001",
      "ABC12D",
      "Motocicleta",
      "CIENTO CINCUENTA MIL PESOS M/CTE",
      "NO SE HACE DEVOLUCIÓN DE DINERO",
    ]) {
      expect(recibo).toHaveTextContent(texto);
    }
    const filas = within(recibo).getByRole("table", { name: "Valores" });
    expect(within(filas).getByRole("row", { name: /R\.T\.M\. y G\. \$150\.000/ })).toBeInTheDocument();
    expect(within(filas).getByRole("row", { name: /SOAT —/ })).toBeInTheDocument();
    expect(within(filas).getByRole("row", { name: /Total \$150\.000/ })).toBeInTheDocument();
    expect(within(recibo).queryByText("ANULADO")).toBeNull();
    await userEvent.click(screen.getByRole("button", { name: "Imprimir" }));
    expect(imprimir).toHaveBeenCalledOnce();
  });


  it.each([
    ["check_motos", "/marcas/check_motos/logo.png"],
    ["motoestetica", "/marcas/motoestetica/logo.png"],
  ])("lleva de fondo el logo de la sede (%s) como marca de agua, también al imprimir", async (empresa, logo) => {
    window.__CHECK_CONFIG__ = { empresa };
    try {
      responderGet({ "/abonos/15/recibo": RECIBO });
      rutas("/abonos/15/recibo");
      const recibo = await screen.findByRole("article", { name: "Recibo de abono" });
      const marca = recibo.querySelector("img.recibo-marca-agua");
      expect(marca).not.toBeNull();
      expect(marca?.getAttribute("src")).toMatch(new RegExp(`${logo}$`));
      // Decorativa: los lectores de pantalla no la anuncian.
      expect(marca).toHaveAttribute("alt", "");
      expect(marca).toHaveAttribute("aria-hidden", "true");
    } finally {
      window.__CHECK_CONFIG__ = undefined;
    }
  });
  it("el recibo de Motoestética lleva su dirección y celulares, sin línea de teléfonos fijos", async () => {
    responderGet({ "/abonos/15/recibo": { ...RECIBO, empresa: EMPRESA_MOTOESTETICA } });
    rutas("/abonos/15/recibo");
    const recibo = await screen.findByRole("article", { name: "Recibo de abono" });
    expect(recibo).toHaveTextContent("Cra. 28 #46-54 Barrio Palmira");
    expect(recibo).toHaveTextContent("Cel 323 242 5951 - 320 802 0798");
    expect(recibo).not.toHaveTextContent("Tels");
  });

  it("un recibo anulado lleva el sello", async () => {
    responderGet({ "/abonos/15/recibo": { ...RECIBO, abono: { ...ABONO, estado: "anulado", estado_nombre: "Anulado" } } });
    rutas("/abonos/15/recibo");
    const recibo = await screen.findByRole("article", { name: "Recibo de abono" });
    expect(within(recibo).getByText("ANULADO")).toBeInTheDocument();
  });
});

const LINEA_RTM = { id: 1, tipo: "rtm", tipo_nombre: "Revisión técnico-mecánica", placa: "ABC12D", tipo_vehiculo: "Motocicleta", valor: 100000, saldo: 100000 };
const LINEA_SOAT = { id: 2, tipo: "soat", tipo_nombre: "SOAT", placa: "XYZ98E", tipo_vehiculo: "Motocicleta", valor: 200000, saldo: 150000 };
const MULTIABONO = {
  ...ABONO,
  consecutivo: 20,
  valor: 300000,
  saldo: 250000,
  valor_usado: 50000,
  valor_letras: "TRESCIENTOS MIL PESOS M/CTE",
  lineas: [LINEA_RTM, LINEA_SOAT],
};

describe("Multiabono y edición de abonos", () => {
  it("crea un recibo con varias líneas y muestra el total", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha(), "/abonos/21/recibo": { ...RECIBO, abono: { ...MULTIABONO, consecutivo: 21 } } });
    api.post.mockResolvedValueOnce({ data: { ...MULTIABONO, consecutivo: 21 } });
    rutas(`/contactos/${CONTACTO.nip}`);
    await userEvent.click(await screen.findByRole("button", { name: "Crear abono" }));
    const dialogo = screen.getByRole("dialog", { name: "Crear abono" });
    await userEvent.type(within(dialogo).getByLabelText(/^Valor/), "100000");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Agregar línea" }));
    const segunda = within(dialogo).getByRole("group", { name: "Línea 2" });
    await userEvent.selectOptions(within(segunda).getByLabelText(/^Tipo/), "soat");
    await userEvent.selectOptions(within(segunda).getByLabelText(/^Moto/), "XYZ98E");
    await userEvent.type(within(segunda).getByLabelText(/^Valor/), "200.000");
    const automaticos = within(dialogo).getByRole("group", { name: "Datos automáticos" });
    expect(automaticos).toHaveTextContent("$300.000");
    expect(automaticos).toHaveTextContent("TRESCIENTOS MIL PESOS M/CTE");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.post).toHaveBeenCalledOnce());
    expect(api.post.mock.calls[0]?.[1]).toEqual({
      lineas: [
        { tipo: "rtm", placa: "ABC12D", valor: 100000 },
        { tipo: "soat", placa: "XYZ98E", valor: 200000 },
      ],
    });
  });

  it("quita una línea y valida el valor de cada línea", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha() });
    rutas(`/contactos/${CONTACTO.nip}`);
    await userEvent.click(await screen.findByRole("button", { name: "Crear abono" }));
    const dialogo = screen.getByRole("dialog", { name: "Crear abono" });
    await userEvent.type(within(dialogo).getByLabelText(/^Valor/), "100000");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Agregar línea" }));
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    const segunda = within(dialogo).getByRole("group", { name: "Línea 2" });
    expect(within(segunda).getByText("Escriba un valor mayor que cero, sin puntos.")).toBeInTheDocument();
    expect(api.post).not.toHaveBeenCalled();
    await userEvent.click(within(dialogo).getByRole("button", { name: "Quitar línea 2" }));
    expect(within(dialogo).queryByRole("group", { name: "Línea 2" })).toBeNull();
  });

  it("muestra cada línea del multiabono en la sección de su moto", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha([MULTIABONO]) });
    rutas(`/contactos/${CONTACTO.nip}`);
    const abc = await screen.findByRole("region", { name: "Abonos de ABC12D" });
    expect(within(abc).getByRole("heading", { name: /ABC12D/ })).toHaveTextContent("Saldo $100.000");
    const xyz = screen.getByRole("region", { name: "Abonos de XYZ98E" });
    expect(within(xyz).getByRole("heading", { name: /XYZ98E/ })).toHaveTextContent("Saldo $150.000");
    const fila = within(xyz).getByRole("link", { name: "Ver recibo 20" }).closest("tr") as HTMLElement;
    expect(fila).toHaveTextContent("SOAT");
    expect(fila).toHaveTextContent("$200.000");
    expect(fila).toHaveTextContent("$50.000");
    expect(screen.getByText(/Saldo disponible del cliente/)).toHaveTextContent("$250.000");
  });

  it("el administrador edita un abono sin usar", async () => {
    const editado = { ...ABONO, lineas: [{ ...LINEA_RTM, valor: 150000, saldo: 150000 }] };
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha([editado, ABONO_XYZ]) });
    api.patch.mockResolvedValueOnce({ data: editado });
    rutas(`/contactos/${CONTACTO.nip}`);
    expect(await screen.findByRole("button", { name: "Editar abono 15" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Editar abono 18" })).toBeNull();
    await userEvent.click(screen.getByRole("button", { name: "Editar abono 15" }));
    const dialogo = screen.getByRole("dialog", { name: "Editar abono 15" });
    const valor = within(dialogo).getByLabelText(/^Valor/);
    expect(valor).toHaveValue("150000");
    await userEvent.clear(valor);
    await userEvent.type(valor, "90000");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Guardar" }));
    await waitFor(() => expect(api.patch).toHaveBeenCalledOnce());
    expect(api.patch.mock.calls[0]?.[0]).toBe("/abonos/15");
    expect(api.patch.mock.calls[0]?.[1]).toEqual({ lineas: [{ tipo: "rtm", placa: "ABC12D", valor: 90000 }] });
  });

  it("el recibo de un multiabono lista sus líneas", async () => {
    responderGet({ "/abonos/20/recibo": { ...RECIBO, abono: MULTIABONO, valor_rtm: 100000, valor_soat: 200000, total: 300000 } });
    rutas("/abonos/20/recibo");
    const recibo = await screen.findByRole("article", { name: "Recibo de abono" });
    expect(recibo).toHaveTextContent("ABC12D, XYZ98E");
    const detalle = within(recibo).getByRole("table", { name: "Detalle del abono" });
    expect(within(detalle).getByRole("row", { name: /SOAT XYZ98E \$200\.000/ })).toBeInTheDocument();
    expect(within(recibo).getByRole("row", { name: /Total \$300\.000/ })).toBeInTheDocument();
  });
});

describe("Saldo de abonos por cliente imprimible", () => {
  const SALDO = {
    empresa: EMPRESA,
    contacto: { nip: CONTACTO.nip, nombre: CONTACTO.nombre, celular: "3001234567", correo: "" },
    generado_en: "2026-11-30T10:00:00-05:00",
    generado_por: "CAJERO",
    saldo_total: 250000,
    saldo_por_moto: [
      { placa: "ABC12D", saldo: 100000 },
      { placa: "XYZ98E", saldo: 150000 },
    ],
    abonos: [{ ...MULTIABONO, usos: [USO] }],
    usos: [],
  };

  it("se abre desde la ficha", async () => {
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha([ABONO]) });
    rutas(`/contactos/${CONTACTO.nip}`);
    expect(await screen.findByRole("link", { name: "Imprimir saldo" })).toHaveAttribute("href", `/abonos/saldo/${CONTACTO.nip}`);
  });

  it("muestra el saldo total, por moto y el detalle, y permite imprimir", async () => {
    const imprimir = vi.spyOn(window, "print").mockImplementation(() => undefined);
    responderGet({ [`/abonos/saldo-cliente/${CONTACTO.nip}`]: SALDO });
    rutas(`/abonos/saldo/${CONTACTO.nip}`);
    const hoja = await screen.findByRole("article", { name: "Saldo de abonos" });
    for (const texto of ["CHECK LTDA.", CONTACTO.nombre, "1000000001", "Generado por CAJERO", "No. 20", "SOAT de ABC12D (77-SURA): $30.000"]) {
      expect(hoja).toHaveTextContent(texto);
    }
    expect(within(hoja).getByRole("row", { name: /XYZ98E \$150\.000/ })).toBeInTheDocument();
    expect(within(hoja).getByText(/Saldo total/)).toHaveTextContent("$250.000");
    await userEvent.click(screen.getByRole("button", { name: "Imprimir" }));
    expect(imprimir).toHaveBeenCalledOnce();
  });

  it("en Motoestética, sin teléfonos fijos, solo lleva los celulares", async () => {
    responderGet({ [`/abonos/saldo-cliente/${CONTACTO.nip}`]: { ...SALDO, empresa: EMPRESA_MOTOESTETICA } });
    rutas(`/abonos/saldo/${CONTACTO.nip}`);
    const hoja = await screen.findByRole("article", { name: "Saldo de abonos" });
    expect(hoja).toHaveTextContent("Cra. 28 #46-54 Barrio Palmira");
    expect(hoja).toHaveTextContent("Cel 323 242 5951 - 320 802 0798");
    expect(hoja).not.toHaveTextContent("Tels");
  });
});

/** Permisos reales del rol «usuario» sobre abonos y contactos (cuentas.0003 y 0007). */
const PERMISOS_USUARIO = [
  "contactos.view_contacto",
  "contactos.change_contacto",
  "vehiculos.view_moto",
  "revisiones.view_revision",
  "revisiones.view_soat",
  "abonos.view_abono",
  "abonos.add_abono",
  "abonos.usar_abono",
  "abonos.ver_saldo_cliente",
];

describe("Abonos con el rol usuario", () => {
  it("no ve editar ni anular abonos, pero sí hacer efectivo", async () => {
    sesion.permisos = PERMISOS_USUARIO;
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha([ABONO, ABONO_XYZ]) });
    rutas(`/contactos/${CONTACTO.nip}`);
    expect(await screen.findByRole("button", { name: "Hacer efectivo" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Editar abono/ })).toBeNull();
    expect(screen.queryByRole("button", { name: /Anular abono/ })).toBeNull();
  });

  it("por moto no deja valores negativos ni pasar del saldo de la moto", async () => {
    sesion.permisos = PERMISOS_USUARIO;
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha([ABONO, ABONO_XYZ]) });
    rutas(`/contactos/${CONTACTO.nip}`);
    await userEvent.click(await screen.findByRole("button", { name: "Hacer efectivo" }));
    const dialogo = screen.getByRole("dialog", { name: "Hacer efectivo los abonos" });
    await userEvent.click(within(dialogo).getByRole("radio", { name: /Valor por moto/ }));
    const abc = within(dialogo).getByLabelText(/^Valor a usar de ABC12D/);
    const xyz = within(dialogo).getByLabelText(/^Valor a usar de XYZ98E/);
    await userEvent.type(abc, "-5000");
    await userEvent.type(xyz, "50001");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Hacer efectivo" }));
    expect(within(dialogo).getByText("Escriba un valor mayor que cero, sin puntos.")).toBeInTheDocument();
    expect(within(dialogo).getByText("No puede pasar de $50.000.")).toBeInTheDocument();
    expect(api.post).not.toHaveBeenCalled();
  });

  it("en general tampoco deja valores negativos", async () => {
    sesion.permisos = PERMISOS_USUARIO;
    responderGet({ [`/contactos/${CONTACTO.nip}/ficha`]: ficha([ABONO]) });
    rutas(`/contactos/${CONTACTO.nip}`);
    await userEvent.click(await screen.findByRole("button", { name: "Hacer efectivo" }));
    const dialogo = screen.getByRole("dialog", { name: "Hacer efectivo los abonos" });
    await userEvent.type(within(dialogo).getByLabelText(/^Valor a usar/), "-100");
    await userEvent.click(within(dialogo).getByRole("button", { name: "Hacer efectivo" }));
    expect(within(dialogo).getByText("Escriba un valor mayor que cero, sin puntos.")).toBeInTheDocument();
    expect(api.post).not.toHaveBeenCalled();
  });
});
