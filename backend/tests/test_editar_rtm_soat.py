"""Editar y anular RTM y SOAT: todos los roles pueden, y se corrige el número del certificado o de la póliza."""

import pytest
from django.db import connection
from django.utils import timezone

from apps.abonos.models import Abono, UsoAbonos
from apps.comun.models import RegistroAuditoria
from apps.revisiones.models import Revision, Soat
from apps.vehiculos.models import Moto
from tests.conftest import ClienteApi, crear_usuario

pytestmark = pytest.mark.django_db

ROLES = ["administrador", "ingeniero", "tecnico", "usuario"]


def _abono(moto: Moto, consecutivo: int, **extra: object) -> Abono:
    return Abono.objects.create(
        consecutivo=consecutivo,
        fecha=timezone.now(),
        tipo="rtm",
        moto=moto,
        contacto=moto.contacto,
        nombre_cliente="CLIENTE",
        cedula=moto.contacto_id,
        placa=moto.placa,
        valor=1000,
        valor_letras="MIL PESOS",
        saldo=0,
        estado="usado",
        **extra,
    )


def _uso(moto: Moto, **extra: object) -> UsoAbonos:
    return UsoAbonos.objects.create(
        fecha=timezone.now(),
        contacto=moto.contacto,
        nombre_cliente="CLIENTE",
        tipo="rtm",
        moto=moto,
        placa=moto.placa,
        modo="general",
        valor=1000,
        **extra,
    )


def _verificar_llaves_foraneas() -> None:
    """Las llaves foráneas de PostgreSQL son diferidas: se fuerzan aquí porque la prueba nunca hace commit."""
    with connection.cursor() as cursor:
        cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")


@pytest.mark.parametrize("rol", ROLES)
def test_todos_los_roles_editan_y_anulan_rtm(api: ClienteApi, grupos: None, revision: Revision, rol: str) -> None:
    api.force_authenticate(crear_usuario("810001", rol))
    ruta = f"/api/v1/revisiones/{revision.pk}"
    editada = api.patch(ruta, {"nro_certificado_runt": "R-1"})
    assert editada.status_code == 200, editada.json()
    assert editada.json()["nro_certificado_runt"] == "R-1"
    assert api.post(f"{ruta}/anular").status_code == 200


@pytest.mark.parametrize("rol", ROLES)
def test_todos_los_roles_editan_y_anulan_soat(api: ClienteApi, grupos: None, soat: Soat, rol: str) -> None:
    api.force_authenticate(crear_usuario("810002", rol))
    ruta = f"/api/v1/soats/{soat.soat}"
    editado = api.patch(ruta, {"estado": "DUPLICADO"})
    assert editado.status_code == 200, editado.json()
    assert api.post(f"{ruta}/anular").status_code == 200


class TestCorregirCertificadoRtm:
    def test_cambia_el_numero_sin_mover_el_id_ni_los_vinculos(
        self, api_usuario: ClienteApi, revision: Revision, moto: Moto
    ) -> None:
        abono = _abono(moto, 1, revision=revision)
        uso = _uso(moto, revision=revision)
        respuesta = api_usuario.patch(f"/api/v1/revisiones/{revision.pk}", {"certificado": " cert-002 "})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["certificado"] == "CERT-002"
        _verificar_llaves_foraneas()
        assert respuesta.json()["id"] == revision.pk
        assert not Revision.objects.filter(certificado="CERT-001").exists()
        nueva = Revision.objects.get(certificado="CERT-002")
        assert nueva.pk == revision.pk
        assert nueva.moto_id == moto.placa
        abono.refresh_from_db()
        uso.refresh_from_db()
        assert abono.revision_id == revision.pk
        assert uso.revision_id == revision.pk
        registro = RegistroAuditoria.objects.filter(accion="actualizar").latest("id")
        assert registro.objeto_id == str(revision.pk)
        assert registro.cambios["certificado_anterior"] == "CERT-001"

    def test_no_choca_con_otro_certificado(self, api_usuario: ClienteApi, revision: Revision, moto: Moto) -> None:
        Revision.objects.create(certificado="CERT-009", moto=moto)
        respuesta = api_usuario.patch(f"/api/v1/revisiones/{revision.pk}", {"certificado": "cert-009"})
        assert respuesta.status_code == 409
        assert Revision.objects.filter(certificado="CERT-001").exists()

    def test_mismo_numero_no_cambia_nada(self, api_usuario: ClienteApi, revision: Revision) -> None:
        respuesta = api_usuario.patch(f"/api/v1/revisiones/{revision.pk}", {"certificado": "cert-001"})
        assert respuesta.status_code == 200
        assert respuesta.json()["certificado"] == "CERT-001"


class TestCorregirPolizaSoat:
    def test_cambia_numero_y_aseguradora_y_mueve_abonos(self, api_usuario: ClienteApi, soat: Soat, moto: Moto) -> None:
        abono = _abono(moto, 1, soat=soat)
        uso = _uso(moto, soat=soat)
        respuesta = api_usuario.patch(f"/api/v1/soats/{soat.soat}", {"numero": "555 1", "aseguradora": "sura"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["soat"] == "5551-SURA"
        _verificar_llaves_foraneas()
        assert not Soat.objects.filter(soat="12345-MUNDIAL").exists()
        abono.refresh_from_db()
        uso.refresh_from_db()
        assert abono.soat_id == "5551-SURA"
        assert uso.soat_id == "5551-SURA"

    def test_solo_el_numero_conserva_la_aseguradora(self, api_usuario: ClienteApi, soat: Soat) -> None:
        respuesta = api_usuario.patch(f"/api/v1/soats/{soat.soat}", {"numero": "678"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["soat"] == "678-MUNDIAL"

    def test_solo_la_aseguradora_conserva_el_numero(self, api_usuario: ClienteApi, soat: Soat) -> None:
        respuesta = api_usuario.patch(f"/api/v1/soats/{soat.soat}", {"aseguradora": "previsora"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["soat"] == "12345-PREVISORA"

    def test_no_choca_con_otra_poliza(self, api_usuario: ClienteApi, soat: Soat, moto: Moto) -> None:
        Soat.objects.create(soat="1-OTRA", moto=moto)
        respuesta = api_usuario.patch(f"/api/v1/soats/{soat.soat}", {"numero": "1", "aseguradora": "OTRA"})
        assert respuesta.status_code == 409
        assert Soat.objects.filter(soat="12345-MUNDIAL").exists()
