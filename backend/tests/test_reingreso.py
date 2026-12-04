"""Reingreso: una RTM rechazada se completa (misma fila) dentro de los 15 días siguientes a la revisión."""

from datetime import date, timedelta
from typing import Any

from apps.comun.models import RegistroAuditoria
from apps.contactos.sarlaft import contactos_del_periodo
from apps.revisiones.models import Revision
from apps.revisiones.serializers import sugerir_vencimiento
from apps.vehiculos.models import Moto
from tests.conftest import ClienteApi, crear_usuario


def rechazada(moto: Moto, dias_atras: int, hoy: date, **extra: Any) -> Revision:
    return Revision.objects.create(
        moto=moto, resultado="RECHAZADA", fecha_revision=hoy - timedelta(days=dias_atras), **extra
    )


def url(rtm: Revision) -> str:
    return f"/api/v1/revisiones/{rtm.pk}/reingreso"


def aprobar(hoy: date, **extra: Any) -> dict[str, Any]:
    return {"resultado": "APROBADA", "fecha_reingreso": hoy.isoformat(), "certificado": "rtm-77", **extra}


def rechazar(hoy: date, **extra: Any) -> dict[str, Any]:
    return {"resultado": "RECHAZADA", "fecha_reingreso": hoy.isoformat(), **extra}


class TestAprobado:
    def test_reingreso_aprobado_completa_la_rtm(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        rtm = rechazada(moto_completa, 5, hoy)
        respuesta = api_usuario.post(url(rtm), aprobar(hoy, nro_certificado_runt="R-1"))
        assert respuesta.status_code == 200, respuesta.json()
        cuerpo = respuesta.json()
        assert cuerpo["id"] == rtm.pk
        assert cuerpo["resultado"] == "APROBADA"
        assert cuerpo["certificado"] == "RTM-77"
        assert cuerpo["fecha_certificado"] == hoy.isoformat()
        assert cuerpo["fecha_venc_certificado"] == sugerir_vencimiento(hoy).isoformat()
        assert cuerpo["fecha_revision"] == (hoy - timedelta(days=5)).isoformat()
        assert cuerpo["fecha_reingreso"] == hoy.isoformat()
        assert cuerpo["nro_certificado_runt"] == "R-1"
        assert cuerpo["reingreso_disponible"] is False
        assert Revision.objects.count() == 1
        auditoria = RegistroAuditoria.objects.get(accion="reingreso")
        assert auditoria.objeto_id == str(rtm.pk)
        assert auditoria.cambios["certificado"] == "RTM-77"

    def test_certificado_repetido_409(
        self, api_usuario: ClienteApi, moto_completa: Moto, revision: Revision, hoy: date
    ) -> None:
        rtm = rechazada(moto_completa, 2, hoy)
        respuesta = api_usuario.post(url(rtm), aprobar(hoy, certificado=revision.certificado))
        assert respuesta.status_code == 409
        assert respuesta.json()["detail"] == "Ya existe una revisión con ese certificado."
        rtm.refresh_from_db()
        assert rtm.fecha_reingreso is None

    def test_reingreso_aprobado_exige_certificado(
        self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date
    ) -> None:
        rtm = rechazada(moto_completa, 2, hoy)
        datos = aprobar(hoy)
        datos.pop("certificado")
        respuesta = api_usuario.post(url(rtm), datos)
        assert respuesta.status_code == 422
        assert respuesta.json()["errors"]["certificado"] == ["El número de certificado es obligatorio."]

    def test_reingreso_aprobado_vencimiento_invalido_422(
        self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date
    ) -> None:
        rtm = rechazada(moto_completa, 2, hoy)
        respuesta = api_usuario.post(url(rtm), aprobar(hoy, fecha_venc_certificado=hoy.isoformat()))
        assert respuesta.status_code == 422
        assert "fecha_venc_certificado" in respuesta.json()["errors"]


class TestPlazo:
    def test_reingreso_dia_15_permitido(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        rtm = rechazada(moto_completa, 15, hoy)
        assert api_usuario.post(url(rtm), aprobar(hoy)).status_code == 200

    def test_reingreso_dia_16_409(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        rtm = rechazada(moto_completa, 16, hoy)
        respuesta = api_usuario.post(url(rtm), aprobar(hoy))
        assert respuesta.status_code == 409
        assert respuesta.json()["detail"] == "Pasaron más de 15 días desde el rechazo: registre una RTM nueva."

    def test_reingreso_fecha_anterior_422(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        rtm = rechazada(moto_completa, 3, hoy)
        anterior = (hoy - timedelta(days=4)).isoformat()
        respuesta = api_usuario.post(url(rtm), aprobar(hoy, fecha_reingreso=anterior))
        assert respuesta.status_code == 422
        assert respuesta.json()["errors"]["fecha_reingreso"] == [
            "La fecha del reingreso no puede ser anterior a la de la revisión."
        ]

    def test_reingreso_futuro_422(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        rtm = rechazada(moto_completa, 1, hoy)
        manana = (hoy + timedelta(days=1)).isoformat()
        respuesta = api_usuario.post(url(rtm), aprobar(hoy, fecha_reingreso=manana))
        assert respuesta.status_code == 422
        assert respuesta.json()["errors"]["fecha_reingreso"] == ["La fecha del reingreso no puede ser futura."]


class TestCierre:
    def test_reingreso_rechazado_cierra(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        rtm = rechazada(moto_completa, 4, hoy)
        respuesta = api_usuario.post(url(rtm), rechazar(hoy))
        assert respuesta.status_code == 200, respuesta.json()
        cuerpo = respuesta.json()
        assert cuerpo["resultado"] == "RECHAZADA"
        assert cuerpo["estado_actual"] == "RECHAZADA"
        assert cuerpo["fecha_reingreso"] == hoy.isoformat()
        assert cuerpo["reingreso_disponible"] is False
        assert api_usuario.post(url(rtm), rechazar(hoy)).status_code == 409

    def test_segundo_reingreso_409(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        rtm = rechazada(moto_completa, 4, hoy)
        assert api_usuario.post(url(rtm), aprobar(hoy)).status_code == 200
        respuesta = api_usuario.post(url(rtm), aprobar(hoy, certificado="OTRO"))
        assert respuesta.status_code == 409
        assert respuesta.json()["detail"] == "Esta revisión no admite reingreso."

    def test_reingreso_sobre_aprobada_409(self, api_usuario: ClienteApi, revision: Revision, hoy: date) -> None:
        respuesta = api_usuario.post(url(revision), aprobar(hoy, certificado="NUEVO"))
        assert respuesta.status_code == 409
        assert respuesta.json()["detail"] == "Esta revisión no admite reingreso."

    def test_reingreso_sobre_anulada_409(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        rtm = rechazada(moto_completa, 4, hoy, estado="ANULADO")
        assert api_usuario.post(url(rtm), aprobar(hoy)).status_code == 409

    def test_reingreso_rechazado_con_certificado_422(
        self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date
    ) -> None:
        rtm = rechazada(moto_completa, 4, hoy)
        respuesta = api_usuario.post(url(rtm), rechazar(hoy, certificado="X1", nro_solicitud_runt="9"))
        assert respuesta.status_code == 422
        errores = respuesta.json()["errors"]
        assert errores["certificado"] == ["Un reingreso rechazado no lleva este dato."]
        assert "nro_solicitud_runt" in errores

    def test_reingreso_campo_desconocido_422(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        rtm = rechazada(moto_completa, 4, hoy)
        respuesta = api_usuario.post(url(rtm), aprobar(hoy, fecha_revision="2026-01-01"))
        assert respuesta.status_code == 422
        assert respuesta.json()["errors"]["fecha_revision"] == ["Campo no permitido."]

    def test_reingreso_id_inexistente_404(self, api_usuario: ClienteApi, hoy: date) -> None:
        assert api_usuario.post("/api/v1/revisiones/999999/reingreso", aprobar(hoy)).status_code == 404


class TestLectura:
    def test_reingreso_disponible_en_lectura(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        vigente = rechazada(moto_completa, 5, hoy)
        vencida = rechazada(moto_completa, 16, hoy)
        anulada = rechazada(moto_completa, 2, hoy, estado="ANULADO")
        leer = lambda rtm: api_usuario.get(f"/api/v1/revisiones/{rtm.pk}").json()  # noqa: E731
        cuerpo = leer(vigente)
        assert cuerpo["reingreso_disponible"] is True
        assert cuerpo["reingreso_hasta"] == (hoy + timedelta(days=10)).isoformat()
        assert leer(vencida)["reingreso_disponible"] is False
        assert leer(anulada)["reingreso_disponible"] is False
        assert leer(anulada)["reingreso_hasta"] is not None

    def test_aprobada_no_tiene_reingreso(self, api_usuario: ClienteApi, revision: Revision) -> None:
        cuerpo = api_usuario.get(f"/api/v1/revisiones/{revision.pk}").json()
        assert cuerpo["reingreso_disponible"] is False
        assert cuerpo["reingreso_hasta"] is None
        assert cuerpo["fecha_reingreso"] is None


class TestEdicionDespuesDelReingreso:
    def test_no_cambia_resultado_ni_fechas(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        rtm = rechazada(moto_completa, 4, hoy)
        assert api_usuario.post(url(rtm), aprobar(hoy)).status_code == 200
        for campo, valor in [
            ("resultado", "RECHAZADA"),
            ("fecha_revision", "2020-01-01"),
            ("fecha_certificado", "2020-01-01"),
        ]:
            respuesta = api_usuario.patch(f"/api/v1/revisiones/{rtm.pk}", {campo: valor})
            assert respuesta.status_code == 422, campo
            assert respuesta.json()["errors"][campo] == ["Después del reingreso este dato no se cambia."]

    def test_si_deja_cambiar_otros_datos(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        rtm = rechazada(moto_completa, 4, hoy)
        assert api_usuario.post(url(rtm), aprobar(hoy)).status_code == 200
        respuesta = api_usuario.patch(
            f"/api/v1/revisiones/{rtm.pk}",
            {"resultado": "APROBADA", "fecha_certificado": hoy.isoformat(), "nro_solicitud_runt": "5"},
        )
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["fecha_revision"] == (hoy - timedelta(days=4)).isoformat()

    def test_fecha_reingreso_no_es_escribible(self, api_usuario: ClienteApi, revision: Revision, hoy: date) -> None:
        respuesta = api_usuario.patch(f"/api/v1/revisiones/{revision.pk}", {"fecha_reingreso": hoy.isoformat()})
        assert respuesta.status_code == 422
        assert respuesta.json()["errors"]["fecha_reingreso"] == ["Campo no permitido."]


class TestOtros:
    def test_reingreso_no_duplica_sarlaft(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        rtm = rechazada(moto_completa, 4, hoy)
        periodo = (hoy - timedelta(days=30), hoy + timedelta(days=30))
        assert [c.nip for c in contactos_del_periodo(*periodo)] == [moto_completa.contacto_id]
        assert api_usuario.post(url(rtm), aprobar(hoy)).status_code == 200
        assert [c.nip for c in contactos_del_periodo(*periodo)] == [moto_completa.contacto_id]
        revisado = (hoy - timedelta(days=4), hoy - timedelta(days=4))
        assert len(contactos_del_periodo(*revisado)) == 1
        assert contactos_del_periodo(hoy, hoy) == []

    def test_reingreso_misma_clave_repite(self, api_usuario: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        rtm = rechazada(moto_completa, 4, hoy)
        primera = api_usuario.post(url(rtm), aprobar(hoy), HTTP_IDEMPOTENCY_KEY="clave-reingreso")
        segunda = api_usuario.post(url(rtm), aprobar(hoy), HTTP_IDEMPOTENCY_KEY="clave-reingreso")
        assert primera.status_code == 200
        assert segunda.status_code == 200
        assert segunda["Idempotent-Replayed"] == "true"
        assert RegistroAuditoria.objects.filter(accion="reingreso").count() == 1

    def test_reingreso_tecnico_puede(self, api: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        api.force_authenticate(crear_usuario("900003", "tecnico"))
        rtm = rechazada(moto_completa, 4, hoy)
        assert api.post(url(rtm), aprobar(hoy)).status_code == 200

    def test_reingreso_sin_permiso_403(self, api: ClienteApi, moto_completa: Moto, hoy: date) -> None:
        sin_permiso = crear_usuario("900009", "usuario")
        sin_permiso.groups.clear()
        api.force_authenticate(sin_permiso)
        rtm = rechazada(moto_completa, 4, hoy)
        assert api.post(url(rtm), aprobar(hoy)).status_code == 403
