/**
 * Marca de la sede. Check Ltda. tiene dos CDA (Check Motos y Motoestética) y la misma aplicación
 * se instala en ambas: la empresa se elige con `EMPRESA` en el `.env` de docker compose, y el
 * contenedor del frontend la escribe al arrancar en `config.js` (window.__CHECK_CONFIG__).
 * Sin configuración, o con un valor desconocido, se usa Check Motos.
 */
import { rutaPublica } from "./base";

export type Empresa = "check_motos" | "motoestetica";

export interface Marca {
  empresa: Empresa;
  /** Nombre completo, p. ej. en el inicio de sesión y el aviso de privacidad. */
  nombre: string;
  /** Nombre en la barra superior. */
  nombreCorto: string;
}

export const MARCAS: Record<Empresa, Marca> = {
  check_motos: { empresa: "check_motos", nombre: "CDA Check Motos", nombreCorto: "CHECK MOTOS" },
  motoestetica: { empresa: "motoestetica", nombre: "CDA Motoestética", nombreCorto: "MOTOESTÉTICA" },
};

const POR_DEFECTO: Empresa = "check_motos";

export function empresaConfigurada(): Empresa {
  const valor = typeof window === "undefined" ? undefined : window.__CHECK_CONFIG__?.empresa;
  return valor && valor in MARCAS ? (valor as Empresa) : POR_DEFECTO;
}

export function marcaActual(): Marca {
  return MARCAS[empresaConfigurada()];
}

/** Ruta pública de un archivo de la marca (logo.png, favicon.svg…). */
export function archivoMarca(archivo: string, marca: Marca = marcaActual()): string {
  return rutaPublica(`marcas/${marca.empresa}/${archivo}`);
}

/** Aplica la marca al documento: `data-empresa` (fondos en CSS), favicon y descripción. */
export function aplicarMarca(documento: Document = document): void {
  const marca = marcaActual();
  documento.documentElement.dataset.empresa = marca.empresa;
  documento.querySelector('link[rel="icon"]')?.setAttribute("href", archivoMarca("favicon.svg", marca));
  documento
    .querySelector('meta[name="description"]')
    ?.setAttribute("content", `Gestión de contactos, motos, RTM, SOAT y llamadas de ${marca.nombre}.`);
}
