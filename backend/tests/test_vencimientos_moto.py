"""Vencimientos de la moto: entran a las llamadas por hacer y siguen al último documento vigente."""

from datetime import date, timedelta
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


def moto(placa: str, **campos: Any) -> Moto:
    dueno = Contacto.objects.create(nip=f"D{placa}", nombre="DUEÑO", celular="3001234567")
    return Moto.objects.create(placa=placa, marca="HONDA", contacto=dueno, **campos)


def rtm(placa: str, vence: date, estado: str = "VIGENTE") -> Revision:
    return Revision.objects.create(
        certificado=f"C-{placa}-{vence:%Y%m%d}",
        moto_id=placa,
        fecha_certificado=vence - timedelta(days=365),
        fecha_venc_certificado=vence,
        estado=estado,
    )


def soat(placa: str, vence: date, estado: str = "VIGENTE") -> Soat:
    return Soat.objects.create(
        soat=f"{placa}{vence:%Y%m%d}-X",
        moto_id=placa,
        fecha_soat=vence - timedelta(days=365),
        fecha_venc_soat=vence,
        estado=estado,
    )


def pendientes(api: ClienteApi, recurso: str) -> list[dict[str, Any]]:
    r = api.get(f"/api/v1/{recurso}/por-llamar", {"page[size]": 100})
    assert r.status_code == 200, r.json()
    filas: list[dict[str, Any]] = r.json()["data"]
    return filas


@pytest.mark.django_db
class TestLlamadasDesdeLaMoto:
    def test_vencimiento_de_rtm_de_la_moto_sin_documentos_aparece(self, api_admin: ClienteApi) -> None:
        moto("ABC12D", fecha_venc_rtmg=HOY + timedelta(days=5))
        filas = pendientes(api_admin, "llamadas-rtm")
        assert [f["placa"] for f in filas] == ["ABC12D"]
        assert filas[0]["fecha"] == (HOY + timedelta(days=5)).isoformat()

    def test_vencimiento_de_soat_de_la_moto_sin_documentos_aparece(self, api_admin: ClienteApi) -> None:
        moto("ABC12D", fecha_venc_soat=HOY + timedelta(days=5))
        assert [f["placa"] for f in pendientes(api_admin, "llamadas-soat")] == ["ABC12D"]

    def test_fuera_del_rango_no_aparece(self, api_admin: ClienteApi) -> None:
        moto("ABC12D", fecha_venc_rtmg=HOY + timedelta(days=90))
        assert pendientes(api_admin, "llamadas-rtm") == []

    def test_no_se_crea_ninguna_rtm_ni_sarlaft(self, api_admin: ClienteApi) -> None:
        moto("ABC12D", fecha_venc_rtmg=HOY + timedelta(days=5))
        pendientes(api_admin, "llamadas-rtm")
        assert Revision.objects.count() == 0

    def test_con_documento_manda_el_documento_y_no_se_duplica(self, api_admin: ClienteApi) -> None:
        m = moto("ABC12D", fecha_venc_rtmg=HOY + timedelta(days=5))
        rtm("ABC12D", HOY + timedelta(days=10))
        Moto.objects.filter(pk=m.pk).update(fecha_venc_rtmg=HOY + timedelta(days=5))
        filas = pendientes(api_admin, "llamadas-rtm")
        assert [f["fecha"] for f in filas] == [(HOY + timedelta(days=10)).isoformat()]

    def test_misma_fecha_de_rtm_y_soat_de_la_moto_es_una_sola_llamada(self, api_admin: ClienteApi) -> None:
        dia = HOY + timedelta(days=5)
        moto("ABC12D", fecha_venc_rtmg=dia, fecha_venc_soat=dia)
        assert pendientes(api_admin, "llamadas-rtm")[0]["rtm_y_soat_mismo_dia"] is True
        assert pendientes(api_admin, "llamadas-soat")[0]["rtm_y_soat_mismo_dia"] is True

    def test_realizada_en_rtm_la_copia_al_soat_si_vencen_el_mismo_dia(self, api_admin: ClienteApi) -> None:
        dia = HOY + timedelta(days=5)
        moto("ABC12D", fecha_venc_rtmg=dia, fecha_venc_soat=dia)
        r = api_admin.post(
            "/api/v1/llamadas-rtm",
            {"placa": "ABC12D", "fecha": dia.isoformat(), "estado": "realizada", "observacion": ""},
        )
        assert r.status_code == 201, r.json()
        assert pendientes(api_admin, "llamadas-rtm") == []
        assert pendientes(api_admin, "llamadas-soat") == []


@pytest.mark.django_db
class TestMotoSigueAlDocumento:
    def test_al_registrar_un_soat_la_moto_muestra_su_vencimiento(self) -> None:
        moto("ABC12D", fecha_venc_soat=date(2026, 1, 1))
        soat("ABC12D", date(2027, 3, 1))
        assert Moto.objects.get(pk="ABC12D").fecha_venc_soat == date(2027, 3, 1)

    def test_al_anular_el_soat_vuelve_el_inmediatamente_anterior(self) -> None:
        moto("ABC12D")
        soat("ABC12D", date(2026, 3, 1))
        nuevo = soat("ABC12D", date(2027, 3, 1))
        nuevo.estado = "ANULADO"
        nuevo.save()
        assert Moto.objects.get(pk="ABC12D").fecha_venc_soat == date(2026, 3, 1)

    def test_al_registrar_una_rtm_la_moto_muestra_su_vencimiento_y_al_anular_el_anterior(self) -> None:
        moto("ABC12D")
        rtm("ABC12D", date(2026, 3, 1))
        nueva = rtm("ABC12D", date(2027, 3, 1))
        assert Moto.objects.get(pk="ABC12D").fecha_venc_rtmg == date(2027, 3, 1)
        nueva.estado = "ANULADO"
        nueva.save()
        assert Moto.objects.get(pk="ABC12D").fecha_venc_rtmg == date(2026, 3, 1)

    def test_al_anular_el_unico_documento_la_moto_conserva_su_fecha(self) -> None:
        moto("ABC12D")
        unico = soat("ABC12D", date(2026, 3, 1))
        unico.estado = "ANULADO"
        unico.save()
        assert Moto.objects.get(pk="ABC12D").fecha_venc_soat == date(2026, 3, 1)
