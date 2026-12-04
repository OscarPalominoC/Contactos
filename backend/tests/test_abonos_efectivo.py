"""Hacer efectivo los abonos del cliente: valor general o por moto, uso parcial con saldo y destino (RTM o SOAT)."""

from typing import Any

import pytest

from apps.abonos.models import Abono, UsoAbonos
from apps.comun.models import RegistroAuditoria
from apps.contactos.models import Contacto
from apps.revisiones.models import Revision, Soat
from apps.vehiculos.models import Moto
from tests.conftest import ClienteApi

RUTA = "/api/v1/abonos/hacer-efectivo"


def abonar(api: ClienteApi, placa: str, valor: int, tipo: str = "rtm") -> int:
    respuesta = api.post("/api/v1/abonos", {"tipo": tipo, "placa": placa, "valor": valor})
    assert respuesta.status_code == 201, respuesta.json()
    consecutivo: int = respuesta.json()["consecutivo"]
    return consecutivo


@pytest.fixture
def segunda_moto(moto_completa: Moto) -> Moto:
    return Moto.objects.create(
        placa="XYZ34E", marca="YAMAHA", linea=moto_completa.linea, contacto=moto_completa.contacto
    )


@pytest.fixture
def con_abonos(api_usuario: ClienteApi, moto_completa: Moto, segunda_moto: Moto) -> ClienteApi:
    """QWE45R: recibos 1 (RTM 100.000) y 2 (SOAT 200.000); XYZ34E: recibo 3 (RTM 100.000). Disponible 400.000."""
    abonar(api_usuario, moto_completa.placa, 100000)
    abonar(api_usuario, moto_completa.placa, 200000, "soat")
    abonar(api_usuario, segunda_moto.placa, 100000)
    return api_usuario


def efectivo(api: ClienteApi, **datos: Any) -> Any:
    base = {"contacto": "1098765432", "tipo": "soat", "placa": "QWE45R", "modo": "general"}
    return api.post(RUTA, {**base, **datos})


class TestGeneral:
    def test_descuenta_del_saldo_del_cliente_empezando_por_el_mas_antiguo(self, con_abonos: ClienteApi) -> None:
        respuesta = efectivo(con_abonos, valor=250000, observacion="Pagó el SOAT")
        assert respuesta.status_code == 201, respuesta.json()
        uso = respuesta.json()
        assert uso["tipo"] == "soat"
        assert uso["tipo_nombre"] == "SOAT"
        assert uso["placa"] == "QWE45R"
        assert uso["modo"] == "general"
        assert uso["valor"] == 250000
        assert uso["observacion"] == "Pagó el SOAT"
        assert uso["usado_por"] == "USUARIO DE PRUEBA 900002"
        assert uso["saldo_cliente"] == 150000
        assert [(d["consecutivo"], d["valor"], d["saldo_despues"]) for d in uso["detalles"]] == [
            (1, 100000, 0),
            (2, 150000, 50000),
        ]
        assert Abono.objects.get(pk=1).estado == "usado"
        assert Abono.objects.get(pk=2).estado == "activo"
        assert Abono.objects.get(pk=2).saldo == 50000
        assert Abono.objects.get(pk=3).saldo == 100000
        assert RegistroAuditoria.objects.filter(accion="hacer_efectivo", modelo="abonos.UsoAbonos").exists()

    def test_un_abono_de_rtm_sirve_para_soat_y_al_reves(self, con_abonos: ClienteApi) -> None:
        assert efectivo(con_abonos, tipo="rtm", valor=300000).status_code == 201
        assert Abono.objects.get(pk=2).saldo == 0

    def test_el_abono_muestra_lo_usado_el_saldo_y_para_que_se_uso(self, con_abonos: ClienteApi) -> None:
        efectivo(con_abonos, valor=150000)
        abono = con_abonos.get("/api/v1/abonos/2").json()
        assert abono["saldo"] == 150000
        assert abono["valor_usado"] == 50000
        assert [(u["tipo_nombre"], u["placa"], u["valor"]) for u in abono["usos"]] == [("SOAT", "QWE45R", 50000)]
        usado = con_abonos.get("/api/v1/abonos/1").json()
        assert (usado["estado"], usado["saldo"], usado["valor_usado"]) == ("usado", 0, 100000)
        assert usado["usado_por"] == "USUARIO DE PRUEBA 900002"

    def test_no_pasa_del_saldo_disponible(self, con_abonos: ClienteApi) -> None:
        respuesta = efectivo(con_abonos, valor=400001)
        assert respuesta.status_code == 422
        assert "400.000" in respuesta.json()["errors"]["valor"][0]
        assert Abono.objects.filter(saldo=0).count() == 0

    @pytest.mark.parametrize("valor", [0, -1, None])
    def test_valor_obligatorio_y_positivo(self, con_abonos: ClienteApi, valor: Any) -> None:
        datos = {} if valor is None else {"valor": valor}
        respuesta = efectivo(con_abonos, **datos)
        assert respuesta.status_code == 422
        assert "valor" in respuesta.json()["errors"]


class TestPorMoto:
    def test_toma_de_cada_moto_lo_indicado(self, con_abonos: ClienteApi) -> None:
        respuesta = efectivo(
            con_abonos,
            modo="por_moto",
            tipo="rtm",
            placa="XYZ34E",
            por_moto=[{"placa": "qwe45r", "valor": 150000}, {"placa": "XYZ34E", "valor": 100000}],
        )
        assert respuesta.status_code == 201, respuesta.json()
        uso = respuesta.json()
        assert uso["valor"] == 250000
        assert uso["placa"] == "XYZ34E"
        assert [(d["consecutivo"], d["placa"], d["valor"]) for d in uso["detalles"]] == [
            (1, "QWE45R", 100000),
            (2, "QWE45R", 50000),
            (3, "XYZ34E", 100000),
        ]
        assert uso["saldo_cliente"] == 150000

    def test_no_pasa_del_saldo_de_la_moto(self, con_abonos: ClienteApi) -> None:
        respuesta = efectivo(con_abonos, modo="por_moto", por_moto=[{"placa": "XYZ34E", "valor": 100001}])
        assert respuesta.status_code == 422
        assert "XYZ34E" in respuesta.json()["errors"]["por_moto"][0]

    @pytest.mark.parametrize(
        "por_moto",
        [
            [],
            [{"placa": "QWE45R", "valor": 0}],
            [{"placa": "QWE45R", "valor": -5000}],
            [{"placa": "QWE45R", "valor": 1}, {"placa": "QWE45R", "valor": 1}],
            [{"placa": "ABC12D", "valor": 1}],
            [{"placa": "QWE45R", "valor": 1, "extra": 1}],
        ],
    )
    def test_validaciones(self, con_abonos: ClienteApi, moto: Moto, por_moto: list[dict[str, Any]]) -> None:
        respuesta = efectivo(con_abonos, modo="por_moto", por_moto=por_moto)
        assert respuesta.status_code == 422
        assert "por_moto" in respuesta.json()["errors"]


class TestDestino:
    def test_enlaza_el_documento_pagado_de_la_moto(self, con_abonos: ClienteApi, moto_completa: Moto) -> None:
        Soat.objects.create(soat="77-SURA", moto=moto_completa)
        Revision.objects.create(certificado="RTM-9", moto=moto_completa)
        soat = efectivo(con_abonos, valor=1000, documento="77-sura")
        assert soat.status_code == 201, soat.json()
        assert soat.json()["documento"] == "77-SURA"
        rtm = efectivo(con_abonos, tipo="rtm", valor=1000, documento="RTM-9")
        assert rtm.json()["documento"] == "RTM-9"
        assert UsoAbonos.objects.filter(revision__certificado="RTM-9").count() == 1

    def test_documento_de_otra_moto_o_de_otro_tipo(
        self, con_abonos: ClienteApi, moto_completa: Moto, revision: Revision
    ) -> None:
        Soat.objects.create(soat="77-SURA", moto=moto_completa)
        otra = efectivo(con_abonos, tipo="rtm", valor=1000, documento=revision.certificado)
        assert otra.status_code == 422
        assert "documento" in otra.json()["errors"]
        tipo = efectivo(con_abonos, tipo="rtm", valor=1000, documento="77-SURA")
        assert tipo.status_code == 422

    def test_la_moto_destino_debe_ser_del_cliente(self, con_abonos: ClienteApi, moto: Moto) -> None:
        respuesta = efectivo(con_abonos, placa=moto.placa, valor=1000)
        assert respuesta.status_code == 422
        assert "placa" in respuesta.json()["errors"]

    def test_contacto_inexistente_o_sin_saldo(self, con_abonos: ClienteApi, contacto: Contacto) -> None:
        assert "contacto" in efectivo(con_abonos, contacto="999", valor=1).json()["errors"]
        assert "placa" in efectivo(con_abonos, contacto=contacto.nip, valor=1).json()["errors"]


class TestReglas:
    def test_anulados_y_usados_no_cuentan(self, con_abonos: ClienteApi, admin_usuario: Any) -> None:
        con_abonos.force_authenticate(admin_usuario)
        assert con_abonos.post("/api/v1/abonos/2/anular", {"motivo": "Error"}).status_code == 200
        assert efectivo(con_abonos, valor=200001).status_code == 422
        assert efectivo(con_abonos, valor=200000).status_code == 201
        assert efectivo(con_abonos, valor=1).status_code == 422

    def test_un_abono_con_usos_no_se_anula(self, con_abonos: ClienteApi, admin_usuario: Any) -> None:
        efectivo(con_abonos, valor=50000)
        con_abonos.force_authenticate(admin_usuario)
        assert con_abonos.post("/api/v1/abonos/1/anular", {"motivo": "Error"}).status_code == 409

    def test_tecnico_no_hace_efectivo(self, con_abonos: ClienteApi, tecnico: Any) -> None:
        con_abonos.force_authenticate(tecnico)
        assert efectivo(con_abonos, valor=1000).status_code == 403

    def test_ya_no_existe_usar_un_abono_suelto(self, con_abonos: ClienteApi) -> None:
        assert con_abonos.post("/api/v1/abonos/1/usar", {}).status_code == 404

    def test_ficha_trae_saldo_y_usos(self, con_abonos: ClienteApi) -> None:
        efectivo(con_abonos, valor=150000)
        ficha = con_abonos.get("/api/v1/contactos/1098765432/ficha").json()
        assert {a["consecutivo"]: a["saldo"] for a in ficha["abonos"]} == {1: 0, 2: 150000, 3: 100000}
        assert [u["valor"] for u in ficha["usos_abonos"]] == [150000]

    def test_ficha_sin_n_mas_1(self, con_abonos: ClienteApi, django_assert_max_num_queries: Any) -> None:
        for _ in range(5):
            efectivo(con_abonos, valor=1000)
        with django_assert_max_num_queries(16):
            assert con_abonos.get("/api/v1/contactos/1098765432/ficha").status_code == 200
