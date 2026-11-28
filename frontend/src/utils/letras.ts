/**
 * Valor en letras en pesos colombianos, igual que el servidor (apps/comun/letras.py).
 * Solo se usa como vista previa en el formulario; el recibo muestra el texto que guardó el servidor.
 */
const UNIDADES = ["", "UN", "DOS", "TRES", "CUATRO", "CINCO", "SEIS", "SIETE", "OCHO", "NUEVE"];
const DIEZ_A_VEINTINUEVE = [
  "DIEZ", "ONCE", "DOCE", "TRECE", "CATORCE", "QUINCE", "DIECISÉIS", "DIECISIETE", "DIECIOCHO", "DIECINUEVE",
  "VEINTE", "VEINTIÚN", "VEINTIDÓS", "VEINTITRÉS", "VEINTICUATRO", "VEINTICINCO", "VEINTISÉIS", "VEINTISIETE",
  "VEINTIOCHO", "VEINTINUEVE",
];
const DECENAS = ["", "", "", "TREINTA", "CUARENTA", "CINCUENTA", "SESENTA", "SETENTA", "OCHENTA", "NOVENTA"];
const CENTENAS = ["", "CIENTO", "DOSCIENTOS", "TRESCIENTOS", "CUATROCIENTOS", "QUINIENTOS", "SEISCIENTOS", "SETECIENTOS", "OCHOCIENTOS", "NOVECIENTOS"];

export const MAXIMO_LETRAS = 999_999_999_999;

function menorQueCien(n: number): string {
  if (n < 10) return UNIDADES[n] ?? "";
  if (n < 30) return DIEZ_A_VEINTINUEVE[n - 10] ?? "";
  const unidad = n % 10;
  return (DECENAS[Math.floor(n / 10)] ?? "") + (unidad ? ` Y ${UNIDADES[unidad]}` : "");
}

function menorQueMil(n: number): string {
  if (n === 100) return "CIEN";
  return [CENTENAS[Math.floor(n / 100)] ?? "", menorQueCien(n % 100)].filter(Boolean).join(" ");
}

function menorQueMillon(n: number): string {
  const miles = Math.floor(n / 1000);
  const resto = n % 1000;
  const partes: string[] = [];
  if (miles) partes.push(miles === 1 ? "MIL" : `${menorQueMil(miles)} MIL`);
  if (resto) partes.push(menorQueMil(resto));
  return partes.join(" ");
}

export function numeroALetras(valor: number): string {
  if (!Number.isInteger(valor) || valor < 0 || valor > MAXIMO_LETRAS) throw new RangeError("Valor fuera de rango.");
  if (valor === 0) return "CERO PESOS M/CTE";
  if (valor === 1) return "UN PESO M/CTE";
  const millones = Math.floor(valor / 1_000_000);
  const resto = valor % 1_000_000;
  const partes: string[] = [];
  if (millones) partes.push(millones === 1 ? "UN MILLÓN" : `${menorQueMillon(millones)} MILLONES`);
  if (resto) partes.push(menorQueMillon(resto));
  return `${partes.join(" ")} ${millones && !resto ? "DE PESOS" : "PESOS"} M/CTE`;
}
