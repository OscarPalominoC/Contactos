"""Clientes fieles en cumpleaños: `fiel_anos` (1 a 5) deja solo a quienes compraron RTM o SOAT en la empresa
para alguna de sus motos dentro de los últimos N años."""

from datetime import date
from typing import Any

import pytest
from django.utils import timezone

from apps.contactos.models import Contacto
from apps.revisiones.models import Revision, Soat
from apps.vehiculos.models import Moto
from tests.conftest import ClienteApi

HOY = date(2026, 11, 15)


@pytest.fixture(autouse=True)
def _hoy_fijo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(timezone, "localdate", lambda *a, **k: HOY)


def cliente(nip: str, *placas: str) -> Contacto:
    contacto = Contacto.objects.create(nip=nip, nombre=f"CLIENTE {nip}", dia_nac=15, mes_nac=11)
    for placa in placas:
        Moto.objects.create(placa=placa, marca="HONDA", contacto=contacto)
    return contacto


def rtm(placa: str, fecha: date, estado: str = "VIGENTE") -> None:
    Revision.objects.create(
        certificado=f"C-{placa}-{fecha:%Y%m%d}", moto_id=placa, fecha_certificado=fecha, estado=estado
    )


def soat(placa: str, fecha: date, estado: str = "VIGENTE") -> None:
    Soat.objects.create(soat=f"{placa}{fecha:%Y%m%d}-MUNDIAL", moto_id=placa, fecha_soat=fecha, estado=estado)


def consultar(api: ClienteApi, **filtros: Any) -> set[str]:
    parametros = {f"filter[{k}]": v for k, v in filtros.items()} | {"page[size]": 100}
    respuesta = api.get("/api/v1/contactos", parametros)
    assert respuesta.status_code == 200, respuesta.json()
    return {c["nip"] for c in respuesta.json()["data"]}


@pytest.mark.django_db
class TestClientesFieles:
    def test_rtm_dentro_de_la_ventana_cuenta(self, api_usuario: ClienteApi) -> None:
        cliente("RECIENTE", "AAA11A")
        rtm("AAA11A", date(2026, 3, 1))
        cliente("ANTIGUO", "BBB22B")
        rtm("BBB22B", date(2024, 3, 1))
        assert consultar(api_usuario, fiel_anos=1) == {"RECIENTE"}
        assert consultar(api_usuario, fiel_anos=3) == {"RECIENTE", "ANTIGUO"}

    def test_soat_comprado_tambien_cuenta(self, api_usuario: ClienteApi) -> None:
        cliente("SOLO_SOAT", "AAA11A")
        soat("AAA11A", date(2026, 1, 10))
        assert consultar(api_usuario, fiel_anos=1) == {"SOLO_SOAT"}

    def test_cualquiera_de_sus_motos_lo_hace_fiel(self, api_usuario: ClienteApi) -> None:
        cliente("VARIAS", "AAA11A", "BBB22B")
        rtm("AAA11A", date(2018, 5, 5))
        soat("BBB22B", date(2025, 6, 1))
        assert consultar(api_usuario, fiel_anos=2) == {"VARIAS"}

    def test_limite_de_la_ventana_es_inclusivo(self, api_usuario: ClienteApi) -> None:
        cliente("JUSTO", "AAA11A")
        rtm("AAA11A", date(2021, 11, 15))
        cliente("UN_DIA_ANTES", "BBB22B")
        rtm("BBB22B", date(2021, 11, 14))
        assert consultar(api_usuario, fiel_anos=5) == {"JUSTO"}

    def test_sin_motos_o_sin_compras_no_es_fiel(self, api_usuario: ClienteApi) -> None:
        cliente("SIN_MOTO")
        cliente("SIN_COMPRAS", "AAA11A")
        assert consultar(api_usuario, fiel_anos=5) == set()

    def test_documentos_anulados_o_duplicados_no_cuentan(self, api_usuario: ClienteApi) -> None:
        cliente("ANULADO", "AAA11A")
        rtm("AAA11A", date(2026, 1, 1), estado="ANULADO")
        cliente("DUPLICADO", "BBB22B")
        soat("BBB22B", date(2026, 1, 1), estado="DUPLICADO")
        assert consultar(api_usuario, fiel_anos=5) == set()

    def test_sin_filtro_trae_a_todos(self, api_usuario: ClienteApi) -> None:
        cliente("SIN_COMPRAS", "AAA11A")
        cliente("FIEL", "BBB22B")
        rtm("BBB22B", date(2026, 1, 1))
        assert consultar(api_usuario) == {"SIN_COMPRAS", "FIEL"}

    def test_un_cliente_con_muchas_compras_aparece_una_vez(self, api_usuario: ClienteApi) -> None:
        cliente("FIEL", "AAA11A", "BBB22B")
        rtm("AAA11A", date(2026, 1, 1))
        rtm("BBB22B", date(2025, 1, 1))
        soat("AAA11A", date(2026, 2, 1))
        respuesta = api_usuario.get("/api/v1/contactos", {"filter[fiel_anos]": 5})
        assert [c["nip"] for c in respuesta.json()["data"]] == ["FIEL"]

    def test_se_combina_con_el_rango_de_cumpleanos(self, api_usuario: ClienteApi) -> None:
        cliente("FIEL_HOY", "AAA11A")
        rtm("AAA11A", date(2026, 1, 1))
        otro = cliente("FIEL_OTRO_DIA", "BBB22B")
        otro.dia_nac = 1
        otro.save()
        rtm("BBB22B", date(2026, 1, 1))
        cliente("NO_FIEL_HOY")
        filtros = {"cumple_desde": "2026-11-15", "cumple_hasta": "2026-11-15", "fiel_anos": 1}
        assert consultar(api_usuario, **filtros) == {"FIEL_HOY"}

    @pytest.mark.parametrize("valor", ["0", "6", "-1", "abc"])
    def test_valores_fuera_de_1_a_5_son_error(self, api_usuario: ClienteApi, valor: str) -> None:
        respuesta = api_usuario.get("/api/v1/contactos", {"filter[fiel_anos]": valor})
        assert respuesta.status_code == 422


def test_hace_anos_desde_29_de_febrero_cae_en_28() -> None:
    from apps.contactos.filtros import hace_anos

    assert hace_anos(date(2028, 2, 29), 1) == date(2027, 2, 28)
    assert hace_anos(date(2028, 2, 29), 4) == date(2024, 2, 29)
