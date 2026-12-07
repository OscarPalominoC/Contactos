"""Corregir la placa de una RTM o un SOAT: reasigna, renombra la moto o crea la moto nueva."""

import pytest
from django.db import connection
from django.utils import timezone

from apps.abonos.models import Abono, LineaAbono, UsoAbonos
from apps.comun.models import RegistroAuditoria
from apps.llamadas.models import LlamadaRtm
from apps.revisiones.models import Revision, Soat
from apps.vehiculos.models import Moto
from tests.conftest import ClienteApi, crear_usuario

pytestmark = pytest.mark.django_db


def _rutas(revision: Revision) -> str:
    return f"/api/v1/revisiones/{revision.pk}/cambiar-placa"


def _verificar_llaves_foraneas() -> None:
    with connection.cursor() as cursor:
        cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")


def _otra_revision(moto: Moto, certificado: str = "CERT-999") -> Revision:
    return Revision.objects.create(certificado=certificado, moto=moto, estado="VIGENTE")


def _abono_con_linea_y_uso(moto: Moto, **destino: object) -> tuple[Abono, LineaAbono, UsoAbonos]:
    abono = Abono.objects.create(
        consecutivo=1,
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
        **destino,
    )
    linea = LineaAbono.objects.create(abono=abono, tipo="rtm", moto=moto, placa=moto.placa, valor=1000, saldo=0)
    uso = UsoAbonos.objects.create(
        fecha=timezone.now(),
        contacto=moto.contacto,
        nombre_cliente="CLIENTE",
        tipo="rtm",
        moto=moto,
        placa=moto.placa,
        modo="general",
        valor=1000,
        **destino,
    )
    return abono, linea, uso


class TestCorregirPlacaRtm:
    def test_reasigna_a_placa_existente(self, api_usuario: ClienteApi, revision: Revision, moto: Moto) -> None:
        destino = Moto.objects.create(placa="XYZ98A", marca="YAMAHA", contacto=moto.contacto)
        _otra_revision(moto)
        respuesta = api_usuario.post(_rutas(revision), {"placa": " xyz-98a "})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["placa"] == "XYZ98A"
        assert respuesta.json()["moto_anterior_sin_registros"] is False
        revision.refresh_from_db()
        assert revision.moto_id == destino.placa
        assert Moto.objects.filter(placa="ABC12D").exists()

    def test_renombra_moto_sin_otros_registros(self, api_usuario: ClienteApi, revision: Revision, moto: Moto) -> None:
        abono, linea, uso = _abono_con_linea_y_uso(moto, revision=revision)
        respuesta = api_usuario.post(_rutas(revision), {"placa": "QWE45F"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["moto_anterior_sin_registros"] is False
        _verificar_llaves_foraneas()
        assert not Moto.objects.filter(placa="ABC12D").exists()
        nueva = Moto.objects.get(placa="QWE45F")
        assert nueva.marca == "HONDA"
        revision.refresh_from_db()
        abono.refresh_from_db()
        linea.refresh_from_db()
        uso.refresh_from_db()
        assert (revision.moto_id, abono.moto_id, linea.moto_id, uso.moto_id) == ("QWE45F",) * 4

    def test_renombrar_actualiza_la_placa_copiada_en_los_usos(
        self, api_usuario: ClienteApi, revision: Revision, moto: Moto
    ) -> None:
        _, _, uso = _abono_con_linea_y_uso(moto, revision=revision)
        assert api_usuario.post(_rutas(revision), {"placa": "QWE45F"}).status_code == 200
        uso.refresh_from_db()
        assert (uso.moto_id, uso.placa) == ("QWE45F", "QWE45F")

    def test_una_llamada_cuenta_como_otro_registro(
        self, api_usuario: ClienteApi, revision: Revision, llamada_rtm: LlamadaRtm
    ) -> None:
        respuesta = api_usuario.post(_rutas(revision), {"placa": "QWE45F"})
        assert respuesta.status_code == 200, respuesta.json()
        assert Moto.objects.filter(placa="ABC12D").exists()
        llamada_rtm.refresh_from_db()
        assert llamada_rtm.moto_id == "ABC12D"

    def test_crea_moto_si_la_vieja_tiene_otros_registros(
        self, api_usuario: ClienteApi, revision: Revision, moto: Moto
    ) -> None:
        moto.cilindraje = 190
        moto.tipo_vehiculo = "motocicleta"
        moto.observacion = "Sin espejo"
        moto.save()
        otra = _otra_revision(moto)
        respuesta = api_usuario.post(_rutas(revision), {"placa": "QWE45F"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["moto_anterior_sin_registros"] is False
        nueva = Moto.objects.get(placa="QWE45F")
        assert (nueva.contacto_id, nueva.marca, nueva.linea, nueva.tipo_vehiculo, nueva.cilindraje) == (
            moto.contacto_id,
            "HONDA",
            moto.linea,
            "motocicleta",
            190,
        )
        assert nueva.observacion == "Sin espejo"
        revision.refresh_from_db()
        otra.refresh_from_db()
        assert revision.moto_id == "QWE45F"
        assert otra.moto_id == "ABC12D"
        assert Moto.objects.filter(placa="ABC12D").exists()

    def test_aviso_si_la_moto_vieja_queda_sin_registros(
        self, api_usuario: ClienteApi, revision: Revision, moto: Moto
    ) -> None:
        Moto.objects.create(placa="XYZ98A", marca="YAMAHA", contacto=moto.contacto)
        respuesta = api_usuario.post(_rutas(revision), {"placa": "XYZ98A"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["moto_anterior_sin_registros"] is True
        assert Moto.objects.filter(placa="ABC12D").exists()

    def test_misma_placa_es_422(self, api_usuario: ClienteApi, revision: Revision) -> None:
        respuesta = api_usuario.post(_rutas(revision), {"placa": "abc-12d"})
        assert respuesta.status_code == 422
        assert "placa" in respuesta.json()["errors"]

    @pytest.mark.parametrize("basura", ["A.B", "X", "AB CD*"])
    def test_placa_con_formato_invalido_es_422(self, api_usuario: ClienteApi, revision: Revision, basura: str) -> None:
        respuesta = api_usuario.post(_rutas(revision), {"placa": basura})
        assert respuesta.status_code == 422
        assert "placa" in respuesta.json()["errors"]
        assert Moto.objects.filter(placa="ABC12D").exists()

    def test_campo_desconocido_es_422(self, api_usuario: ClienteApi, revision: Revision) -> None:
        assert api_usuario.post(_rutas(revision), {"placa": "QWE45F", "otro": 1}).status_code == 422

    def test_sin_permiso_es_403(self, api: ClienteApi, grupos: None, revision: Revision) -> None:
        usuario = crear_usuario("810010", "usuario")
        usuario.groups.clear()
        api.force_authenticate(usuario)
        assert api.post(_rutas(revision), {"placa": "QWE45F"}).status_code == 403

    def test_queda_auditado(self, api_usuario: ClienteApi, revision: Revision) -> None:
        api_usuario.post(_rutas(revision), {"placa": "QWE45F"})
        registro = RegistroAuditoria.objects.get(accion="corregir_placa")
        assert registro.objeto_id == str(revision.pk)
        assert registro.cambios == {"placa": ["ABC12D", "QWE45F"]}

    def test_abono_del_documento_sigue_al_documento(
        self, api_usuario: ClienteApi, revision: Revision, moto: Moto
    ) -> None:
        destino = Moto.objects.create(placa="XYZ98A", marca="YAMAHA", contacto=moto.contacto)
        abono, linea, uso = _abono_con_linea_y_uso(moto, revision=revision)
        respuesta = api_usuario.post(_rutas(revision), {"placa": "XYZ98A"})
        assert respuesta.status_code == 200, respuesta.json()
        abono.refresh_from_db()
        linea.refresh_from_db()
        uso.refresh_from_db()
        assert (abono.moto_id, linea.moto_id, uso.moto_id) == (destino.placa,) * 3
        assert uso.placa == "XYZ98A"

    def test_abono_de_otro_documento_no_se_mueve(self, api_usuario: ClienteApi, revision: Revision, moto: Moto) -> None:
        Moto.objects.create(placa="XYZ98A", marca="YAMAHA", contacto=moto.contacto)
        _otra_revision(moto)
        abono, linea, uso = _abono_con_linea_y_uso(moto)
        api_usuario.post(_rutas(revision), {"placa": "XYZ98A"})
        abono.refresh_from_db()
        linea.refresh_from_db()
        uso.refresh_from_db()
        assert (abono.moto_id, linea.moto_id, uso.moto_id) == ("ABC12D",) * 3


class TestCorregirPlacaSoat:
    def test_reasigna_a_placa_existente(self, api_usuario: ClienteApi, soat: Soat, moto: Moto) -> None:
        Moto.objects.create(placa="XYZ98A", marca="YAMAHA", contacto=moto.contacto)
        respuesta = api_usuario.post(f"/api/v1/soats/{soat.soat}/cambiar-placa", {"placa": "xyz98a"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["placa"] == "XYZ98A"
        assert respuesta.json()["moto_anterior_sin_registros"] is True
        soat.refresh_from_db()
        assert soat.moto_id == "XYZ98A"

    def test_renombra_moto_sin_otros_registros(self, api_usuario: ClienteApi, soat: Soat) -> None:
        respuesta = api_usuario.post(f"/api/v1/soats/{soat.soat}/cambiar-placa", {"placa": "QWE45F"})
        assert respuesta.status_code == 200, respuesta.json()
        _verificar_llaves_foraneas()
        soat.refresh_from_db()
        assert soat.moto_id == "QWE45F"
        assert not Moto.objects.filter(placa="ABC12D").exists()

    def test_crea_moto_si_la_vieja_tiene_otros_registros(
        self, api_usuario: ClienteApi, soat: Soat, revision: Revision
    ) -> None:
        respuesta = api_usuario.post(f"/api/v1/soats/{soat.soat}/cambiar-placa", {"placa": "QWE45F"})
        assert respuesta.status_code == 200, respuesta.json()
        soat.refresh_from_db()
        revision.refresh_from_db()
        assert soat.moto_id == "QWE45F"
        assert revision.moto_id == "ABC12D"

    def test_misma_placa_es_422(self, api_usuario: ClienteApi, soat: Soat) -> None:
        assert api_usuario.post(f"/api/v1/soats/{soat.soat}/cambiar-placa", {"placa": "ABC12D"}).status_code == 422

    def test_abono_del_documento_sigue_al_documento(self, api_usuario: ClienteApi, soat: Soat, moto: Moto) -> None:
        Moto.objects.create(placa="XYZ98A", marca="YAMAHA", contacto=moto.contacto)
        abono, _, uso = _abono_con_linea_y_uso(moto, soat=soat)
        api_usuario.post(f"/api/v1/soats/{soat.soat}/cambiar-placa", {"placa": "XYZ98A"})
        abono.refresh_from_db()
        uso.refresh_from_db()
        assert (abono.moto_id, uso.moto_id) == ("XYZ98A", "XYZ98A")


def test_moto_sin_propietario_se_copia(api_usuario: ClienteApi, revision: Revision, moto: Moto) -> None:
    moto.contacto = None
    moto.save()
    _otra_revision(moto)
    respuesta = api_usuario.post(_rutas(revision), {"placa": "QWE45F"})
    assert respuesta.status_code == 200, respuesta.json()
    assert Moto.objects.get(placa="QWE45F").contacto_id is None
