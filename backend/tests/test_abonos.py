"""Abonos (ahorros sueltos para RTM o SOAT): consecutivo, recibo, uso y anulación. No se editan ni se borran."""

from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from django.db import connection, transaction

from apps.abonos.models import Abono
from apps.abonos.servicios import siguiente_consecutivo
from apps.comun.models import RegistroAuditoria
from apps.contactos.models import Contacto
from apps.revisiones.models import Revision, Soat
from apps.vehiculos.models import Moto
from tests.conftest import ClienteApi, crear_usuario


def abono(api: ClienteApi, placa_moto: str, **extra: Any) -> Any:
    return api.post("/api/v1/abonos", {**{"tipo": "rtm", "placa": placa_moto, "valor": 150000}, **extra})


@pytest.fixture
def api_tecnico(api: ClienteApi, tecnico: Any) -> ClienteApi:
    api.force_authenticate(tecnico)
    return api


class TestCrear:
    def test_crea_con_datos_automaticos(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        moto_completa.tipo_vehiculo = "motocicleta"
        moto_completa.save()
        respuesta = abono(api_usuario, "qwe-45r")
        assert respuesta.status_code == 201, respuesta.json()
        cuerpo = respuesta.json()
        assert cuerpo["consecutivo"] == 1
        assert cuerpo["tipo"] == "rtm"
        assert cuerpo["tipo_nombre"] == "Revisión técnico-mecánica"
        assert cuerpo["placa"] == "QWE45R"
        assert cuerpo["nombre_cliente"] == "ANA MARIA ROJAS DIAZ"
        assert cuerpo["cedula"] == "1098765432"
        assert cuerpo["tipo_vehiculo"] == "Motocicleta"
        assert cuerpo["valor"] == 150000
        assert cuerpo["valor_letras"] == "CIENTO CINCUENTA MIL PESOS M/CTE"
        assert cuerpo["estado"] == "activo"
        assert cuerpo["fecha"]
        assert cuerpo["creado_por"] == "USUARIO DE PRUEBA 900002"
        assert cuerpo["sede"] == "check_motos"
        assert cuerpo["sede_nombre"] == "CDA Check Motos"
        assert RegistroAuditoria.objects.filter(accion="crear", modelo="abonos.Abono").exists()

    def test_guarda_la_sede_donde_se_creo(self, api_usuario: ClienteApi, moto_completa: Moto, settings: Any) -> None:
        settings.EMPRESA = "motoestetica"
        respuesta = abono(api_usuario, moto_completa.placa)
        assert respuesta.status_code == 201, respuesta.json()
        assert respuesta.json()["sede_nombre"] == "CDA Motoestética"
        assert Abono.objects.get(pk=1).sede == "motoestetica"

    def test_la_sede_no_se_elige(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        respuesta = abono(api_usuario, moto_completa.placa, sede="motoestetica")
        assert respuesta.status_code == 422
        assert "sede" in respuesta.json()["errors"]

    def test_consecutivo_correlativo_y_anulado_conserva_numero(
        self, api_usuario: ClienteApi, api_admin: ClienteApi, moto_completa: Moto
    ) -> None:
        assert abono(api_usuario, moto_completa.placa).json()["consecutivo"] == 1
        assert abono(api_usuario, moto_completa.placa, tipo="soat").json()["consecutivo"] == 2
        api_usuario.force_authenticate(crear_usuario("900009", "administrador"))
        assert api_usuario.post("/api/v1/abonos/2/anular", {"motivo": "Valor mal digitado"}).status_code == 200
        assert abono(api_usuario, moto_completa.placa).json()["consecutivo"] == 3
        assert list(Abono.objects.order_by("consecutivo").values_list("consecutivo", flat=True)) == [1, 2, 3]

    def test_datos_del_cliente_quedan_fijos(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        abono(api_usuario, moto_completa.placa)
        Contacto.objects.filter(nip=moto_completa.contacto_id).update(nombre="OTRO NOMBRE")
        assert api_usuario.get("/api/v1/abonos/1").json()["nombre_cliente"] == "ANA MARIA ROJAS DIAZ"

    @pytest.mark.parametrize(
        ("extra", "campo"),
        [
            ({"valor": 0}, "valor"),
            ({"valor": -5}, "valor"),
            ({"tipo": "otro"}, "tipo"),
            ({"placa": "NOPE1"}, "placa"),
            ({"consecutivo": 99}, "consecutivo"),
            ({"valor_letras": "MUCHO"}, "valor_letras"),
        ],
    )
    def test_validaciones(
        self, api_usuario: ClienteApi, moto_completa: Moto, extra: dict[str, Any], campo: str
    ) -> None:
        respuesta = abono(api_usuario, moto_completa.placa, **extra)
        assert respuesta.status_code == 422
        assert campo in respuesta.json()["errors"]

    def test_tecnico_no_crea(self, api_tecnico: ClienteApi, moto_completa: Moto) -> None:
        assert abono(api_tecnico, moto_completa.placa).status_code == 403
        assert api_tecnico.get("/api/v1/abonos").status_code == 200


class TestInmutable:
    def test_no_se_edita_ni_se_borra(self, api_admin: ClienteApi, moto_completa: Moto) -> None:
        abono(api_admin, moto_completa.placa)
        assert api_admin.patch("/api/v1/abonos/1", {"valor": 1}).status_code == 405
        assert api_admin.put("/api/v1/abonos/1", {"valor": 1}).status_code == 405
        assert api_admin.delete("/api/v1/abonos/1").status_code == 405
        assert Abono.objects.get(consecutivo=1).valor == 150000


class TestAnular:
    def test_anula_con_motivo(self, api_admin: ClienteApi, moto_completa: Moto) -> None:
        abono(api_admin, moto_completa.placa)
        respuesta = api_admin.post("/api/v1/abonos/1/anular", {"motivo": "Valor mal digitado"})
        assert respuesta.status_code == 200, respuesta.json()
        cuerpo = respuesta.json()
        assert cuerpo["estado"] == "anulado"
        assert cuerpo["motivo_anulacion"] == "Valor mal digitado"
        assert cuerpo["anulado_por"] == "USUARIO DE PRUEBA 900001"
        assert cuerpo["anulado_en"]
        assert RegistroAuditoria.objects.filter(accion="anular", modelo="abonos.Abono", objeto_id="1").exists()

    def test_motivo_obligatorio(self, api_admin: ClienteApi, moto_completa: Moto) -> None:
        abono(api_admin, moto_completa.placa)
        respuesta = api_admin.post("/api/v1/abonos/1/anular", {"motivo": "  "})
        assert respuesta.status_code == 422
        assert "motivo" in respuesta.json()["errors"]

    def test_no_se_anula_dos_veces(self, api_admin: ClienteApi, moto_completa: Moto) -> None:
        abono(api_admin, moto_completa.placa)
        api_admin.post("/api/v1/abonos/1/anular", {"motivo": "Error"})
        assert api_admin.post("/api/v1/abonos/1/anular", {"motivo": "Error"}).status_code == 409

    def test_usuario_operativo_no_anula(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        abono(api_usuario, moto_completa.placa)
        assert api_usuario.post("/api/v1/abonos/1/anular", {"motivo": "Error"}).status_code == 403


class TestUsar:
    def test_marca_uso_con_observacion(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        abono(api_usuario, moto_completa.placa)
        respuesta = api_usuario.post("/api/v1/abonos/1/usar", {"observacion": "Pagó la RTM"})
        assert respuesta.status_code == 200, respuesta.json()
        cuerpo = respuesta.json()
        assert cuerpo["estado"] == "usado"
        assert cuerpo["usado_en"]
        assert cuerpo["usado_por"] == "USUARIO DE PRUEBA 900002"
        assert cuerpo["observacion_uso"] == "Pagó la RTM"
        assert RegistroAuditoria.objects.filter(accion="usar", modelo="abonos.Abono").exists()

    def test_enlaza_la_revision_de_la_misma_moto(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        Revision.objects.create(certificado="RTM-9", moto=moto_completa)
        abono(api_usuario, moto_completa.placa)
        respuesta = api_usuario.post("/api/v1/abonos/1/usar", {"revision": "rtm-9"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["revision"] == "RTM-9"

    def test_enlaza_el_soat_de_la_misma_moto(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        Soat.objects.create(soat="77-SURA", moto=moto_completa)
        abono(api_usuario, moto_completa.placa, tipo="soat")
        respuesta = api_usuario.post("/api/v1/abonos/1/usar", {"soat": "77-SURA"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["soat"] == "77-SURA"

    def test_documento_de_otra_moto_o_tipo(
        self, api_usuario: ClienteApi, moto_completa: Moto, revision: Revision
    ) -> None:
        Soat.objects.create(soat="77-SURA", moto=moto_completa)
        abono(api_usuario, moto_completa.placa)
        otra = api_usuario.post("/api/v1/abonos/1/usar", {"revision": revision.certificado})
        assert otra.status_code == 422
        assert "revision" in otra.json()["errors"]
        tipo = api_usuario.post("/api/v1/abonos/1/usar", {"soat": "77-SURA"})
        assert tipo.status_code == 422
        assert "soat" in tipo.json()["errors"]

    def test_no_se_usa_anulado_ni_dos_veces(self, api_admin: ClienteApi, moto_completa: Moto) -> None:
        abono(api_admin, moto_completa.placa)
        abono(api_admin, moto_completa.placa)
        api_admin.post("/api/v1/abonos/1/anular", {"motivo": "Error"})
        assert api_admin.post("/api/v1/abonos/1/usar", {}).status_code == 409
        assert api_admin.post("/api/v1/abonos/2/usar", {}).status_code == 200
        assert api_admin.post("/api/v1/abonos/2/usar", {}).status_code == 409
        assert api_admin.post("/api/v1/abonos/2/anular", {"motivo": "Error"}).status_code == 409

    def test_tecnico_no_usa(self, api_admin: ClienteApi, moto_completa: Moto, tecnico: Any) -> None:
        abono(api_admin, moto_completa.placa)
        api_admin.force_authenticate(tecnico)
        assert api_admin.post("/api/v1/abonos/1/usar", {}).status_code == 403


class TestReciboYConsultas:
    def test_recibo_con_datos_fijos_de_la_empresa(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        abono(api_usuario, moto_completa.placa, tipo="soat", valor=50000)
        respuesta = api_usuario.get("/api/v1/abonos/1/recibo")
        assert respuesta.status_code == 200
        recibo = respuesta.json()
        assert recibo["empresa"] == {
            "nombre": "CHECK LTDA.",
            "nit": "900.225.272-8",
            "direccion": "Carrera 4a No. 51-11/17 Sector Comercial",
            "ciudad": "Barrancabermeja",
            "telefonos": "607 6111581 - 607 6224466",
            "celular": "320 802 2087",
        }
        assert recibo["leyenda"] == "NO SE HACE DEVOLUCIÓN DE DINERO"
        assert recibo["abono"]["consecutivo"] == 1
        assert recibo["abono"]["sede_nombre"] == "CDA Check Motos"
        assert recibo["valor_soat"] == 50000
        assert recibo["valor_rtm"] is None
        assert recibo["total"] == 50000
        assert RegistroAuditoria.objects.filter(accion="ver_recibo", objeto_id="1").exists()

    def test_listado_por_placa_y_contacto(self, api_usuario: ClienteApi, moto_completa: Moto, moto: Moto) -> None:
        abono(api_usuario, moto_completa.placa)
        abono(api_usuario, moto.placa)
        por_placa = api_usuario.get("/api/v1/abonos", {"filter[placa]": moto_completa.placa}).json()
        assert [a["placa"] for a in por_placa["data"]] == ["QWE45R"]
        por_contacto = api_usuario.get("/api/v1/abonos", {"filter[contacto]": moto.contacto_id}).json()
        assert [a["placa"] for a in por_contacto["data"]] == ["ABC12D"]

    def test_ficha_incluye_abonos(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        abono(api_usuario, moto_completa.placa)
        ficha = api_usuario.get(f"/api/v1/contactos/{moto_completa.contacto_id}/ficha").json()
        assert [a["consecutivo"] for a in ficha["abonos"]] == [1]


@pytest.mark.django_db(transaction=True)
def test_consecutivo_sin_repetidos_con_concurrencia() -> None:
    def tomar() -> int:
        try:
            with transaction.atomic():
                return siguiente_consecutivo()
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=5) as hilos:
        numeros = list(hilos.map(lambda _: tomar(), range(10)))
    assert sorted(numeros) == list(range(1, 11))
