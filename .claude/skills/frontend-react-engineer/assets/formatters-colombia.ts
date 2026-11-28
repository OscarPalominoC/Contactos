/**
 * formatters-colombia.ts
 * Módulo de funciones puras e inmutables para presentación de datos
 * según las convenciones de SOPROTECO para Colombia (Bogotá).
 */

/**
 * Formatea un número de documento de identidad con separación de miles (es-CO).
 * Entrada: "1018459201" o 1018459201 -> Salida: "1.018.459.201"
 */
export function formatCedula(value: string | number | null | undefined): string {
  if (value === null || value === undefined) return '-';
  const digits = String(value).replace(/\D/g, '');
  if (!digits) return '-';
  return new Intl.NumberFormat('es-CO').format(Number(digits));
}

/**
 * Formatea montos en pesos colombianos (COP) sin decimales.
 * Entrada: 1423500 -> Salida: "$ 1.423.500"
 */
export function formatCOP(amount: number | null | undefined): string {
  if (amount === null || amount === undefined || isNaN(amount)) return '$ 0';
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    maximumFractionDigits: 0,
  }).format(amount);
}

/**
 * Limpia espacios redundantes y normaliza nombres propios a MAYÚSCULAS
 * preservando acentos, eñes y caracteres especiales en español.
 * Entrada: "  juan   carlos pérez  " -> Salida: "JUAN CARLOS PÉREZ"
 */
export function formatNombre(name: string | null | undefined): string {
  if (!name) return '-';
  return name.trim().replace(/\s+/g, ' ').toUpperCase();
}

/**
 * Convierte un timestamp ISO o Date a formato de fecha corta colombiano (dd/mm/aaaa).
 * Entrada: "2026-11-18T23:00:00Z" -> Salida: "18/11/2026"
 */
export function formatDateCO(isoDate: string | Date | null | undefined): string {
  if (!isoDate) return '-';
  const date = new Date(isoDate);
  if (isNaN(date.getTime())) return '-';
  return date.toLocaleDateString('es-CO', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    timeZone: 'America/Bogota',
  });
}

/**
 * Normaliza teléfonos celulares colombianos al formato E.164 legible.
 * Entrada: "3001234567" -> Salida: "+57 300 123 4567"
 */
export function formatTelefonoCO(phone: string | null | undefined): string {
  if (!phone) return '-';
  const clean = phone.replace(/\D/g, '');
  if (clean.length === 10) {
    return `+57 ${clean.slice(0, 3)} ${clean.slice(3, 6)} ${clean.slice(6)}`;
  }
  if (clean.length === 12 && clean.startsWith('57')) {
    return `+${clean.slice(0, 2)} ${clean.slice(2, 5)} ${clean.slice(5, 8)} ${clean.slice(8)}`;
  }
  return phone;
}

