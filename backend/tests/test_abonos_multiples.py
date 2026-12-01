"""Multiabono (un recibo con varias líneas), edición de abonos sin usar y saldo imprimible por cliente."""

from typing import Any

import pytest

from apps.abonos.models import Abono, LineaAbono
from apps.comun.models import RegistroAuditoria
from apps.vehiculos.models import Moto
from tests.conftest import ClienteApi, crear_usuario

pytestmark = pytest.mark.django_db

NIP = "1098765432"


@pytest.fixture
def segunda_moto(moto_completa: Moto) -> Moto:
    return Moto.objects.create(
        placa="XYZ34E", marca="YAMAHA", linea=moto_completa.linea, contacto=moto_completa.contacto
    )


def multiabono(api: ClienteApi, *lineas: tuple[str, str, int]) -> Any:
    return api.post("/api/v1/abonos", {"lineas": [{"tipo": t, "placa": p, "valor": v} for t, p, v in lineas]})


@pytest.fixture
def recibo_doble(grupos: None, segunda_moto: Moto) -> int:
    """Recibo 1: RTM de QWE45R por 100.000 y SOAT de XYZ34E por 200.000 (con un cliente propio de la API)."""
    cliente = ClienteApi()
    cliente.force_authenticate(crear_usuario("830009", "usuario"))
    respuesta = multiabono(cliente, ("rtm", "QWE45R", 100000), ("soat", "xyz34e", 200000))
    assert respuesta.status_code == 201, respuesta.json()
    consecutivo: int = respuesta.json()["consecutivo"]
    return consecutivo


class TestCrearMultiabono:
    def test_un_recibo_con_varias_lineas(self, api_usuario: ClienteApi, recibo_doble: int) -> None:
        cuerpo = api_usuario.get(f"/api/v1/abonos/{recibo_doble}").json()
        assert cuerpo["consecutivo"] == 1
        assert cuerpo["valor"] == 300000
        assert cuerpo["saldo"] == 300000
        assert cuerpo["valor_letras"] == "TRESCIENTOS MIL PESOS M/CTE"
        assert [(lin["tipo"], lin["placa"], lin["valor"], lin["saldo"]) for lin in cuerpo["lineas"]] == [
            ("rtm", "QWE45R", 100000, 100000),
            ("soat", "XYZ34E", 200000, 200000),
        ]
        assert Abono.objects.count() == 1

    def test_el_abono_sencillo_sigue_funcionando_con_una_linea(
        self, api_usuario: ClienteApi, moto_completa: Moto
    ) -> None:
        respuesta = api_usuario.post("/api/v1/abonos", {"tipo": "soat", "placa": "QWE45R", "valor": 50000})
        assert respuesta.status_code == 201, respuesta.json()
        assert [(lin["tipo"], lin["valor"]) for lin in respuesta.json()["lineas"]] == [("soat", 50000)]

    def test_las_motos_deben_ser_del_mismo_cliente(
        self, api_usuario: ClienteApi, moto_completa: Moto, moto: Moto
    ) -> None:
        respuesta = multiabono(api_usuario, ("rtm", "QWE45R", 1000), ("rtm", moto.placa, 1000))
        assert respuesta.status_code == 422
        assert "lineas" in respuesta.json()["errors"]

    def test_sin_lineas_o_mezclando_formatos(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        assert api_usuario.post("/api/v1/abonos", {"lineas": []}).status_code == 422
        mezcla = {
            "tipo": "rtm",
            "placa": "QWE45R",
            "valor": 1,
            "lineas": [{"tipo": "rtm", "placa": "QWE45R", "valor": 1}],
        }
        assert api_usuario.post("/api/v1/abonos", mezcla).status_code == 422
        assert api_usuario.post("/api/v1/abonos", {"tipo": "rtm"}).status_code == 422
        malo = multiabono(api_usuario, ("rtm", "NOPE1", 1000))
        assert malo.status_code == 422


class TestUsarMultiabono:
    def test_por_moto_toma_solo_la_linea_de_esa_moto(self, api_usuario: ClienteApi, recibo_doble: int) -> None:
        respuesta = api_usuario.post(
            "/api/v1/abonos/hacer-efectivo",
            {
                "contacto": NIP,
                "tipo": "soat",
                "placa": "XYZ34E",
                "modo": "por_moto",
                "por_moto": [{"placa": "XYZ34E", "valor": 150000}],
            },
        )
        assert respuesta.status_code == 201, respuesta.json()
        abono = api_usuario.get(f"/api/v1/abonos/{recibo_doble}").json()
        assert abono["saldo"] == 150000
        assert abono["estado"] == "activo"
        assert [lin["saldo"] for lin in abono["lineas"]] == [100000, 50000]
        assert abono["usos"][0]["placa"] == "XYZ34E"

    def test_por_moto_no_pasa_del_saldo_de_la_linea(self, api_usuario: ClienteApi, recibo_doble: int) -> None:
        respuesta = api_usuario.post(
            "/api/v1/abonos/hacer-efectivo",
            {
                "contacto": NIP,
                "tipo": "rtm",
                "placa": "QWE45R",
                "modo": "por_moto",
                "por_moto": [{"placa": "QWE45R", "valor": 100001}],
            },
        )
        assert respuesta.status_code == 422

    def test_general_gasta_todas_las_lineas(self, api_usuario: ClienteApi, recibo_doble: int) -> None:
        respuesta = api_usuario.post(
            "/api/v1/abonos/hacer-efectivo",
            {"contacto": NIP, "tipo": "rtm", "placa": "QWE45R", "modo": "general", "valor": 300000},
        )
        assert respuesta.status_code == 201, respuesta.json()
        assert respuesta.json()["saldo_cliente"] == 0
        abono = Abono.objects.get(pk=recibo_doble)
        assert (abono.saldo, abono.estado) == (0, "usado")
        assert set(LineaAbono.objects.values_list("saldo", flat=True)) == {0}

    def test_anular_deja_las_lineas_en_cero(self, api_admin: ClienteApi, recibo_doble: int) -> None:
        respuesta = api_admin.post(f"/api/v1/abonos/{recibo_doble}/anular", {"motivo": "ERROR"})
        assert respuesta.status_code == 200, respuesta.json()
        assert set(LineaAbono.objects.values_list("saldo", flat=True)) == {0}


class TestEditarAbono:
    def test_el_administrador_edita_un_abono_sin_usar(self, api_admin: ClienteApi, recibo_doble: int) -> None:
        nuevas = {"lineas": [{"tipo": "soat", "placa": "QWE45R", "valor": 120000}]}
        respuesta = api_admin.patch(f"/api/v1/abonos/{recibo_doble}", nuevas)
        assert respuesta.status_code == 200, respuesta.json()
        cuerpo = respuesta.json()
        assert cuerpo["consecutivo"] == recibo_doble
        assert (cuerpo["valor"], cuerpo["saldo"], cuerpo["tipo"], cuerpo["placa"]) == (120000, 120000, "soat", "QWE45R")
        assert cuerpo["valor_letras"] == "CIENTO VEINTE MIL PESOS M/CTE"
        assert len(cuerpo["lineas"]) == 1
        registro = RegistroAuditoria.objects.filter(accion="actualizar", modelo="abonos.Abono").latest("id")
        assert registro.cambios["lineas_anteriores"][1]["placa"] == "XYZ34E"
        assert registro.cambios["valor_anterior"] == 300000

    def test_el_usuario_no_edita(self, api_usuario: ClienteApi, recibo_doble: int) -> None:
        nuevas = {"lineas": [{"tipo": "soat", "placa": "QWE45R", "valor": 1}]}
        assert api_usuario.patch(f"/api/v1/abonos/{recibo_doble}", nuevas).status_code == 403

    def test_no_se_edita_si_ya_se_uso_o_se_anulo(self, api_admin: ClienteApi, recibo_doble: int) -> None:
        api_admin.post(
            "/api/v1/abonos/hacer-efectivo",
            {"contacto": NIP, "tipo": "rtm", "placa": "QWE45R", "modo": "general", "valor": 1000},
        )
        nuevas = {"lineas": [{"tipo": "soat", "placa": "QWE45R", "valor": 1}]}
        assert api_admin.patch(f"/api/v1/abonos/{recibo_doble}", nuevas).status_code == 409

    def test_no_se_edita_un_anulado_ni_se_borra(self, api_admin: ClienteApi, recibo_doble: int) -> None:
        api_admin.post(f"/api/v1/abonos/{recibo_doble}/anular", {"motivo": "ERROR"})
        nuevas = {"lineas": [{"tipo": "soat", "placa": "QWE45R", "valor": 1}]}
        assert api_admin.patch(f"/api/v1/abonos/{recibo_doble}", nuevas).status_code == 409
        assert api_admin.delete(f"/api/v1/abonos/{recibo_doble}").status_code == 405

    def test_la_moto_nueva_debe_ser_del_mismo_cliente(
        self, api_admin: ClienteApi, recibo_doble: int, moto: Moto
    ) -> None:
        nuevas = {"lineas": [{"tipo": "soat", "placa": moto.placa, "valor": 1}]}
        assert api_admin.patch(f"/api/v1/abonos/{recibo_doble}", nuevas).status_code == 422


class TestReciboEInforme:
    def test_recibo_con_valores_por_tipo_y_lineas(self, api_usuario: ClienteApi, recibo_doble: int) -> None:
        datos = api_usuario.get(f"/api/v1/abonos/{recibo_doble}/recibo").json()
        assert (datos["valor_rtm"], datos["valor_soat"], datos["total"]) == (100000, 200000, 300000)
        assert len(datos["abono"]["lineas"]) == 2

    def test_informe_suma_por_tipo_desde_las_lineas(self, api_admin: ClienteApi, recibo_doble: int) -> None:
        from django.utils import timezone

        hoy = timezone.localdate().isoformat()
        resumen = api_admin.get("/api/v1/abonos/informe", {"desde": hoy, "hasta": hoy}).json()["resumen"]
        assert resumen["recibidos"] == {"cantidad": 1, "valor": 300000}
        assert resumen["recibidos_por_tipo"]["rtm"] == {"cantidad": 1, "valor": 100000}
        assert resumen["recibidos_por_tipo"]["soat"] == {"cantidad": 1, "valor": 200000}


class TestSaldoPorCliente:
    @pytest.mark.parametrize("rol", ["administrador", "usuario"])
    def test_usuario_y_administrador_ven_el_saldo(
        self, api: ClienteApi, grupos: None, recibo_doble: int, rol: str
    ) -> None:
        api.force_authenticate(crear_usuario("830001", rol))
        respuesta = api.get(f"/api/v1/abonos/saldo-cliente/{NIP}")
        assert respuesta.status_code == 200, respuesta.json()
        datos = respuesta.json()
        assert datos["contacto"]["nip"] == NIP
        assert datos["contacto"]["nombre"] == "ANA MARIA ROJAS DIAZ"
        assert datos["empresa"]["nombre"] == "CHECK LTDA."
        assert datos["saldo_total"] == 300000
        assert datos["saldo_por_moto"] == [
            {"placa": "QWE45R", "saldo": 100000},
            {"placa": "XYZ34E", "saldo": 200000},
        ]
        assert [a["consecutivo"] for a in datos["abonos"]] == [recibo_doble]
        assert datos["generado_por"]
        assert RegistroAuditoria.objects.filter(accion="ver_saldo", objeto_id=NIP).exists()

    @pytest.mark.parametrize("rol", ["ingeniero", "tecnico"])
    def test_los_demas_roles_no(self, api: ClienteApi, grupos: None, contacto_completo: Any, rol: str) -> None:
        api.force_authenticate(crear_usuario("830002", rol))
        assert api.get(f"/api/v1/abonos/saldo-cliente/{NIP}").status_code == 403

    def test_contacto_inexistente(self, api_usuario: ClienteApi) -> None:
        assert api_usuario.get("/api/v1/abonos/saldo-cliente/000").status_code == 404
