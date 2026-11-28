"""Valor en letras para los recibos de abono (pesos colombianos)."""

from decimal import Decimal

import pytest

from apps.comun.letras import numero_a_letras


@pytest.mark.parametrize(
    ("valor", "letras"),
    [
        (0, "CERO PESOS M/CTE"),
        (1, "UN PESO M/CTE"),
        (15, "QUINCE PESOS M/CTE"),
        (21, "VEINTIÚN PESOS M/CTE"),
        (22, "VEINTIDÓS PESOS M/CTE"),
        (30, "TREINTA PESOS M/CTE"),
        (31, "TREINTA Y UN PESOS M/CTE"),
        (100, "CIEN PESOS M/CTE"),
        (101, "CIENTO UN PESOS M/CTE"),
        (500, "QUINIENTOS PESOS M/CTE"),
        (777, "SETECIENTOS SETENTA Y SIETE PESOS M/CTE"),
        (1000, "MIL PESOS M/CTE"),
        (1001, "MIL UN PESOS M/CTE"),
        (21000, "VEINTIÚN MIL PESOS M/CTE"),
        (50000, "CINCUENTA MIL PESOS M/CTE"),
        (150000, "CIENTO CINCUENTA MIL PESOS M/CTE"),
        (251000, "DOSCIENTOS CINCUENTA Y UN MIL PESOS M/CTE"),
        (1000000, "UN MILLÓN DE PESOS M/CTE"),
        (2000000, "DOS MILLONES DE PESOS M/CTE"),
        (2150000, "DOS MILLONES CIENTO CINCUENTA MIL PESOS M/CTE"),
        (21000000, "VEINTIÚN MILLONES DE PESOS M/CTE"),
        (
            999999999,
            "NOVECIENTOS NOVENTA Y NUEVE MILLONES NOVECIENTOS NOVENTA Y NUEVE MIL NOVECIENTOS NOVENTA Y NUEVE PESOS M/CTE",
        ),
    ],
)
def test_numero_a_letras(valor: int, letras: str) -> None:
    assert numero_a_letras(valor) == letras


def test_acepta_decimal_sin_centavos() -> None:
    assert numero_a_letras(Decimal("150000")) == "CIENTO CINCUENTA MIL PESOS M/CTE"


@pytest.mark.parametrize("valor", [-1, Decimal("10.50"), 1_000_000_000_000])
def test_valores_no_soportados(valor: int | Decimal) -> None:
    with pytest.raises(ValueError):
        numero_a_letras(valor)
