"""RTM aprobada o rechazada: la rechazada no lleva certificado ni vencimiento, cuenta en el SARLAFT y no genera llamada."""

from datetime import date, timedelta
from typing import Any

import pytest
from django.utils import timezone

from apps.abonos.models import Abono
from apps.comun.models import RegistroAuditoria
from apps.contactos.sarlaft import contactos_del_periodo
from apps.llamadas.models import LlamadaRtm
from apps.revisiones.models import Revision
from apps.vehiculos.models import Moto
from tests.conftest import ClienteApi

NOVIEMBRE = {"desde": "2026-11-01", "hasta": "2026-11-30"}


def aprobada(placa: str, **extra: Any) -> dict[str, Any]:
    return {"certificado": "RTM-100", "placa": placa, "fecha_certificado": "2026-11-20", **extra}


def rechazada(placa: str, **extra: Any) -> dict[str, Any]:
    return {"resultado": "RECHAZADA", "placa": placa, "fecha_revision": "2026-11-20", **extra}


def crear_rechazada(moto: Moto, dia: date = date(2026, 11, 20)) -> Revision:
    return Revision.objects.create(moto=moto, resultado="RECHAZADA", fecha_revision=dia)


class TestRechazada:
    def test_rechazada_sin_certificado_201(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        respuesta = api_usuario.post("/api/v1/revisiones", rechazada(moto_completa.placa))
        assert respuesta.status_code == 201, respuesta.json()
        cuerpo = respuesta.json()
        assert cuerpo["resultado"] == "RECHAZADA"
        assert cuerpo["fecha_revision"] == "2026-11-20"
        assert cuerpo["certificado"] is None
        assert cuerpo["fecha_certificado"] is None
        assert cuerpo["fecha_venc_certificado"] is None
        assert cuerpo["estado_actual"] == "RECHAZADA"
        assert cuerpo["estado"] == "VIGENTE"

    @pytest.mark.parametrize(
        "campo, valor",
        [
            ("certificado", "RTM-1"),
            ("fecha_certificado", "2026-11-20"),
            ("fecha_venc_certificado", "2027-11-20"),
            ("nro_certificado_runt", "99"),
        ],
    )
    def test_rechazada_con_certificado_422(
        self, api_usuario: ClienteApi, moto_completa: Moto, campo: str, valor: str
    ) -> None:
        respuesta = api_usuario.post("/api/v1/revisiones", rechazada(moto_completa.placa, **{campo: valor}))
        assert respuesta.status_code == 422
        assert respuesta.json()["errors"][campo] == ["Una revisión rechazada no lleva este dato."]
        assert not Revision.objects.exists()

    def test_rechazada_sin_fecha_revision_422(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        datos = rechazada(moto_completa.placa)
        datos.pop("fecha_revision")
        respuesta = api_usuario.post("/api/v1/revisiones", datos)
        assert respuesta.status_code == 422
        assert respuesta.json()["errors"]["fecha_revision"] == ["Escriba la fecha de la revisión."]

    def test_rechazada_exige_sarlaft(self, api_usuario: ClienteApi, moto: Moto) -> None:
        respuesta = api_usuario.post("/api/v1/revisiones", rechazada(moto.placa))
        assert respuesta.status_code == 422
        assert "propietario" in respuesta.json()["errors"]

    def test_editar_rechazada_no_pide_certificado(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        rtm = crear_rechazada(moto_completa)
        respuesta = api_usuario.patch(f"/api/v1/revisiones/{rtm.pk}", {"soat": "POLIZA-1"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["resultado"] == "RECHAZADA"
        assert respuesta.json()["certificado"] is None

    def test_pasar_aprobada_con_abonos_a_rechazada_409(self, api_usuario: ClienteApi, revision: Revision) -> None:
        Abono.objects.create(
            consecutivo=1,
            fecha=timezone.now(),
            tipo="rtm",
            moto=revision.moto,
            contacto=revision.moto.contacto,
            nombre_cliente="CLIENTE",
            cedula="1",
            placa=revision.moto_id,
            valor=1000,
            valor_letras="MIL",
            saldo=1000,
            revision=revision,
        )
        respuesta = api_usuario.patch(
            f"/api/v1/revisiones/{revision.pk}", {"resultado": "RECHAZADA", "fecha_revision": "2026-11-20"}
        )
        assert respuesta.status_code == 409
        assert respuesta.json()["detail"] == "La revisión tiene abonos asociados: no puede quedar rechazada."
        revision.refresh_from_db()
        assert revision.resultado == "APROBADA"

    def test_pasar_aprobada_a_rechazada_limpia_certificado(self, api_usuario: ClienteApi, revision: Revision) -> None:
        revision.nro_certificado_runt = "55"
        revision.save()
        respuesta = api_usuario.patch(
            f"/api/v1/revisiones/{revision.pk}", {"resultado": "RECHAZADA", "fecha_revision": "2026-11-20"}
        )
        assert respuesta.status_code == 200, respuesta.json()
        revision.refresh_from_db()
        assert revision.resultado == "RECHAZADA"
        assert revision.certificado is None
        assert revision.fecha_certificado is None
        assert revision.fecha_venc_certificado is None
        assert revision.nro_certificado_runt == ""
        assert revision.fecha_revision == date(2026, 11, 20)
        assert RegistroAuditoria.objects.filter(accion="actualizar", objeto_id=str(revision.pk)).exists()


class TestAprobada:
    @pytest.mark.parametrize("certificado", [None, ""])
    def test_aprobada_sin_certificado_422(
        self, api_usuario: ClienteApi, moto_completa: Moto, certificado: str | None
    ) -> None:
        datos = aprobada(moto_completa.placa)
        if certificado is None:
            datos.pop("certificado")
        else:
            datos["certificado"] = certificado
        respuesta = api_usuario.post("/api/v1/revisiones", datos)
        assert respuesta.status_code == 422
        assert respuesta.json()["errors"]["certificado"] == ["El número de certificado es obligatorio."]

    def test_aprobada_sin_fecha_certificado_422(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        datos = aprobada(moto_completa.placa)
        datos.pop("fecha_certificado")
        respuesta = api_usuario.post("/api/v1/revisiones", datos)
        assert respuesta.status_code == 422
        assert respuesta.json()["errors"]["fecha_certificado"] == ["Escriba la fecha del certificado."]

    @pytest.mark.parametrize("inicio, vence", [("2027-03-10", "2028-03-10"), ("2028-02-29", "2029-02-28")])
    def test_aprobada_sugiere_vencimiento_un_ano(
        self, api_usuario: ClienteApi, moto_completa: Moto, inicio: str, vence: str
    ) -> None:
        respuesta = api_usuario.post("/api/v1/revisiones", aprobada(moto_completa.placa, fecha_certificado=inicio))
        assert respuesta.status_code == 201, respuesta.json()
        cuerpo = respuesta.json()
        assert cuerpo["fecha_venc_certificado"] == vence
        assert cuerpo["fecha_revision"] == inicio
        assert cuerpo["resultado"] == "APROBADA"

    def test_aprobada_fecha_revision_distinta_422(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        respuesta = api_usuario.post("/api/v1/revisiones", aprobada(moto_completa.placa, fecha_revision="2026-11-10"))
        assert respuesta.status_code == 422
        assert respuesta.json()["errors"]["fecha_revision"] == ["En una revisión aprobada es la fecha del certificado."]

    def test_crear_sin_resultado_queda_aprobada(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        respuesta = api_usuario.post("/api/v1/revisiones", aprobada(moto_completa.placa))
        assert respuesta.status_code == 201, respuesta.json()
        assert respuesta.json()["resultado"] == "APROBADA"
        assert Revision.objects.get().resultado == "APROBADA"

    def test_certificado_repetido_sigue_409(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        assert api_usuario.post("/api/v1/revisiones", aprobada(moto_completa.placa)).status_code == 201
        respuesta = api_usuario.post("/api/v1/revisiones", aprobada(moto_completa.placa))
        assert respuesta.status_code == 409

    def test_pasar_rechazada_a_aprobada_editando_es_422(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        """Aprobar una rechazada es un reingreso (una vez, 15 días): editar no es un atajo."""
        rtm = crear_rechazada(moto_completa)
        respuesta = api_usuario.patch(
            f"/api/v1/revisiones/{rtm.pk}",
            {"resultado": "APROBADA", "certificado": "rtm-9", "fecha_certificado": "2026-12-28"},
        )
        assert respuesta.status_code == 422
        assert "resultado" in respuesta.json()["errors"]
        rtm.refresh_from_db()
        assert (rtm.resultado, rtm.fecha_revision) == ("RECHAZADA", date(2026, 11, 20))

    def test_editar_rechazada_conservando_el_resultado_sigue_siendo_posible(
        self, api_usuario: ClienteApi, moto_completa: Moto
    ) -> None:
        rtm = crear_rechazada(moto_completa)
        respuesta = api_usuario.patch(
            f"/api/v1/revisiones/{rtm.pk}", {"resultado": "RECHAZADA", "fecha_revision": "2026-11-21"}
        )
        assert respuesta.status_code == 200, respuesta.json()


class TestFiltroYListado:
    def test_filtro_resultado(self, api_usuario: ClienteApi, revision: Revision) -> None:
        pendiente = crear_rechazada(revision.moto)
        respuesta = api_usuario.get("/api/v1/revisiones", {"filter[resultado]": "RECHAZADA"})
        assert [fila["id"] for fila in respuesta.json()["data"]] == [pendiente.pk]
        respuesta = api_usuario.get("/api/v1/revisiones", {"filter[resultado]": "APROBADA"})
        assert [fila["id"] for fila in respuesta.json()["data"]] == [revision.pk]
        assert api_usuario.get("/api/v1/revisiones", {"filter[resultado]": "OTRA"}).status_code == 422

    def test_rechazadas_van_despues_de_las_aprobadas(self, api_usuario: ClienteApi, revision: Revision) -> None:
        crear_rechazada(revision.moto)
        ids = [fila["id"] for fila in api_usuario.get("/api/v1/revisiones").json()["data"]]
        assert ids[0] == revision.pk
        ficha = api_usuario.get(f"/api/v1/contactos/{revision.moto.contacto_id}/ficha").json()
        assert ficha["revisiones"][0]["id"] == revision.pk

    def test_ordena_por_fecha_revision(self, api_usuario: ClienteApi, revision: Revision) -> None:
        crear_rechazada(revision.moto, date(2020, 1, 1))
        respuesta = api_usuario.get("/api/v1/revisiones", {"sort": "fecha_revision"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["data"][0]["fecha_revision"] == "2020-01-01"

    def test_save_llena_fecha_revision_de_una_aprobada(self, revision: Revision) -> None:
        assert revision.fecha_revision == revision.fecha_certificado


class TestSarlaft:
    def test_rechazada_aparece_en_sarlaft_del_periodo(self, api_admin: ClienteApi, moto_completa: Moto) -> None:
        crear_rechazada(moto_completa, date(2026, 11, 20))
        assert [c.nip for c in contactos_del_periodo(date(2026, 11, 1), date(2026, 11, 30))] == [
            moto_completa.contacto_id
        ]
        assert contactos_del_periodo(date(2026, 12, 1), date(2026, 12, 31)) == []
        cuerpo = api_admin.get("/api/v1/contactos/sarlaft/revision", NOVIEMBRE).json()
        assert cuerpo["total"] == 1


@pytest.fixture
def _hoy_fijo(monkeypatch: pytest.MonkeyPatch) -> date:
    hoy = date(2026, 11, 15)
    monkeypatch.setattr(timezone, "localdate", lambda *a, **k: hoy)
    return hoy


class TestSinLlamadaNiTablero:
    def test_rechazada_no_genera_llamada(self, api_usuario: ClienteApi, moto_completa: Moto, _hoy_fijo: date) -> None:
        vence = _hoy_fijo + timedelta(days=5)
        Revision.objects.create(
            certificado="APROB-1",
            moto=moto_completa,
            fecha_certificado=vence - timedelta(days=365),
            fecha_venc_certificado=vence,
        )
        crear_rechazada(moto_completa, _hoy_fijo)
        filas = api_usuario.get("/api/v1/llamadas-rtm/por-llamar", {"page[size]": 100}).json()["data"]
        assert [(f["placa"], f["fecha"]) for f in filas] == [(moto_completa.placa, vence.isoformat())]

    def test_moto_solo_con_rechazada_no_sale(
        self, api_usuario: ClienteApi, moto_completa: Moto, _hoy_fijo: date
    ) -> None:
        crear_rechazada(moto_completa, _hoy_fijo)
        filas = api_usuario.get("/api/v1/llamadas-rtm/por-llamar", {"page[size]": 100}).json()["data"]
        assert filas == []
        assert not LlamadaRtm.objects.exists()

    def test_rechazada_no_cuenta_en_tablero(
        self, api_usuario: ClienteApi, moto_completa: Moto, _hoy_fijo: date
    ) -> None:
        Revision.objects.create(
            certificado="APROB-1",
            moto=moto_completa,
            fecha_certificado=_hoy_fijo - timedelta(days=355),
            fecha_venc_certificado=_hoy_fijo + timedelta(days=10),
        )
        crear_rechazada(moto_completa, _hoy_fijo)
        assert api_usuario.get("/api/v1/tablero").json()["rtm_por_vencer"] == 1
