"""Informe imprimible de abonos (excepción a RN-12 aprobada el 2026-11-30): solo administrador y auditado."""

from datetime import datetime, timedelta
from typing import Any

import pytest
from django.utils import timezone

from apps.abonos.models import Abono, UsoAbonos
from apps.comun.models import RegistroAuditoria
from apps.vehiculos.models import Moto
from tests.conftest import ClienteApi

RUTA = "/api/v1/abonos/informe"


def en_fecha(texto: str) -> datetime:
    return timezone.make_aware(datetime.fromisoformat(f"{texto}T10:00:00"))


@pytest.fixture
def datos(api_admin: ClienteApi, moto_completa: Moto, moto: Moto) -> ClienteApi:
    """Recibos 1-3 en noviembre de 2026 (el 3 anulado), recibo 4 en octubre. Un uso de 120.000 en noviembre."""
    for placa, tipo, valor in [
        (moto_completa.placa, "rtm", 100000),
        (moto_completa.placa, "soat", 50000),
        (moto.placa, "rtm", 30000),
        (moto.placa, "soat", 70000),
    ]:
        assert api_admin.post("/api/v1/abonos", {"tipo": tipo, "placa": placa, "valor": valor}).status_code == 201
    api_admin.post("/api/v1/abonos/3/anular", {"motivo": "Error"})
    respuesta = api_admin.post(
        "/api/v1/abonos/hacer-efectivo",
        {
            "contacto": moto_completa.contacto_id,
            "tipo": "soat",
            "placa": moto_completa.placa,
            "modo": "general",
            "valor": 120000,
        },
    )
    assert respuesta.status_code == 201, respuesta.json()
    Abono.objects.filter(pk__in=[1, 2, 3]).update(fecha=en_fecha("2026-11-10"))
    Abono.objects.filter(pk=4).update(fecha=en_fecha("2026-10-05"))
    UsoAbonos.objects.update(fecha=en_fecha("2026-11-20"))
    return api_admin


def test_resumen_y_detalle_del_periodo(datos: ClienteApi) -> None:
    respuesta = datos.get(RUTA, {"desde": "2026-11-01", "hasta": "2026-11-30"})
    assert respuesta.status_code == 200, respuesta.json()
    informe = respuesta.json()
    assert informe["desde"] == "2026-11-01"
    assert informe["hasta"] == "2026-11-30"
    resumen = informe["resumen"]
    assert resumen["recibidos"] == {"cantidad": 2, "valor": 150000}
    assert resumen["recibidos_por_tipo"] == {
        "rtm": {"cantidad": 1, "valor": 100000},
        "soat": {"cantidad": 1, "valor": 50000},
    }
    assert resumen["anulados"] == {"cantidad": 1, "valor": 30000}
    assert resumen["usados"] == {"cantidad": 1, "valor": 120000}
    assert resumen["usados_por_tipo"] == {"rtm": {"cantidad": 0, "valor": 0}, "soat": {"cantidad": 1, "valor": 120000}}
    # El saldo pendiente es el de hoy, de todos los abonos activos (no solo los del período).
    assert resumen["saldo_pendiente"] == {"cantidad": 2, "valor": 100000}
    assert [(a["consecutivo"], a["saldo"], a["valor_usado"]) for a in informe["abonos"]] == [
        (1, 0, 100000),
        (2, 30000, 20000),
        (3, 0, 0),
    ]
    assert informe["usos"][0]["valor"] == 120000
    assert [d["consecutivo"] for d in informe["usos"][0]["detalles"]] == [1, 2]
    assert informe["empresa"]["nombre"] == "CHECK LTDA."
    auditoria = RegistroAuditoria.objects.get(accion="ver_informe", modelo="abonos.Abono")
    assert auditoria.cambios == {"desde": "2026-11-01", "hasta": "2026-11-30", "abonos": 3, "usos": 1}


def test_fuera_del_periodo_no_aparece(datos: ClienteApi) -> None:
    informe = datos.get(RUTA, {"desde": "2026-10-01", "hasta": "2026-10-31"}).json()
    assert [a["consecutivo"] for a in informe["abonos"]] == [4]
    assert informe["usos"] == []
    assert informe["resumen"]["usados"] == {"cantidad": 0, "valor": 0}


@pytest.mark.parametrize(
    ("parametros", "campo"),
    [
        ({}, "desde"),
        ({"desde": "2026-11-30", "hasta": "2026-11-01"}, "desde"),
        ({"desde": "2025-01-01", "hasta": "2026-11-30"}, "hasta"),
        ({"desde": "x", "hasta": "2026-11-30"}, "desde"),
    ],
)
def test_periodo_valido(api_admin: ClienteApi, parametros: dict[str, str], campo: str) -> None:
    respuesta = api_admin.get(RUTA, parametros)
    assert respuesta.status_code == 422
    assert campo in respuesta.json()["errors"]


@pytest.mark.parametrize("fixture", ["usuario_operativo", "tecnico"])
def test_solo_el_administrador(api: ClienteApi, fixture: str, request: Any) -> None:
    api.force_authenticate(request.getfixturevalue(fixture))
    hoy = timezone.localdate()
    assert api.get(RUTA, {"desde": (hoy - timedelta(days=1)).isoformat(), "hasta": hoy.isoformat()}).status_code == 403
