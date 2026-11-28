"""Valor en letras para recibos en pesos colombianos (sin centavos).

Ejemplos: 150000 → "CIENTO CINCUENTA MIL PESOS M/CTE"; 1000000 → "UN MILLÓN DE PESOS M/CTE".
"""

from decimal import Decimal

MAXIMO = 999_999_999_999

UNIDADES = ["", "UN", "DOS", "TRES", "CUATRO", "CINCO", "SEIS", "SIETE", "OCHO", "NUEVE"]
DIEZ_A_VEINTINUEVE = [
    "DIEZ", "ONCE", "DOCE", "TRECE", "CATORCE", "QUINCE", "DIECISÉIS", "DIECISIETE", "DIECIOCHO", "DIECINUEVE",
    "VEINTE", "VEINTIÚN", "VEINTIDÓS", "VEINTITRÉS", "VEINTICUATRO", "VEINTICINCO", "VEINTISÉIS", "VEINTISIETE",
    "VEINTIOCHO", "VEINTINUEVE",
]  # fmt: skip
DECENAS = ["", "", "", "TREINTA", "CUARENTA", "CINCUENTA", "SESENTA", "SETENTA", "OCHENTA", "NOVENTA"]
CENTENAS = [
    "", "CIENTO", "DOSCIENTOS", "TRESCIENTOS", "CUATROCIENTOS", "QUINIENTOS", "SEISCIENTOS", "SETECIENTOS",
    "OCHOCIENTOS", "NOVECIENTOS",
]  # fmt: skip


def _menor_que_cien(n: int) -> str:
    if n < 10:
        return UNIDADES[n]
    if n < 30:
        return DIEZ_A_VEINTINUEVE[n - 10]
    decena, unidad = divmod(n, 10)
    return DECENAS[decena] + (f" Y {UNIDADES[unidad]}" if unidad else "")


def _menor_que_mil(n: int) -> str:
    """Siempre con apócope ("UN", "VEINTIÚN"): delante de PESOS, MIL o MILLONES."""
    if n == 100:
        return "CIEN"
    centena, resto = divmod(n, 100)
    partes = [CENTENAS[centena], _menor_que_cien(resto)]
    return " ".join(p for p in partes if p)


def _menor_que_millon(n: int) -> str:
    miles, resto = divmod(n, 1000)
    partes = []
    if miles:
        partes.append("MIL" if miles == 1 else f"{_menor_que_mil(miles)} MIL")
    if resto:
        partes.append(_menor_que_mil(resto))
    return " ".join(partes)


def numero_a_letras(valor: int | Decimal) -> str:
    if isinstance(valor, Decimal):
        if valor != valor.to_integral_value():
            raise ValueError("El valor no puede tener centavos.")
        valor = int(valor)
    if not 0 <= valor <= MAXIMO:
        raise ValueError(f"El valor debe estar entre 0 y {MAXIMO:,}.")
    if valor == 0:
        return "CERO PESOS M/CTE"
    if valor == 1:
        return "UN PESO M/CTE"
    millones, resto = divmod(valor, 1_000_000)
    partes = []
    if millones:
        partes.append("UN MILLÓN" if millones == 1 else f"{_menor_que_millon(millones)} MILLONES")
    if resto:
        partes.append(_menor_que_millon(resto))
    # "DE PESOS" cuando el valor termina en millones exactos: "UN MILLÓN DE PESOS".
    moneda = "DE PESOS" if millones and not resto else "PESOS"
    return f"{' '.join(partes)} {moneda} M/CTE"
