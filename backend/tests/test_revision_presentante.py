"""RTM con presentante: quien trae la moto puede no ser el propietario; a esa persona se le toma el SARLAFT."""

from typing import Any

from apps.contactos.models import Contacto
from apps.revisiones.models import Revision
from apps.vehiculos.models import Moto
from tests.conftest import ClienteApi, datos_sarlaft


def rtm(placa: str, certificado: str = "RTM-100", **extra: Any) -> dict[str, Any]:
    return {"certificado": certificado, "placa": placa, "fecha_certificado": "2026-11-20", **extra}


def presentante(**extra: Any) -> dict[str, Any]:
    return datos_sarlaft(**{"nip": "5550001", "nombres": "favor", "apellidos": "vecino", **extra})


class TestSinPresentante:
    def test_propietario_completo(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        respuesta = api_usuario.post("/api/v1/revisiones", rtm(moto_completa.placa))
        assert respuesta.status_code == 201, respuesta.json()
        cuerpo = respuesta.json()
        assert cuerpo["presentante_nip"] is None
        assert cuerpo["persona_sarlaft_nip"] == moto_completa.contacto_id

    def test_propietario_incompleto_rechazado(self, api_usuario: ClienteApi, moto: Moto) -> None:
        respuesta = api_usuario.post("/api/v1/revisiones", rtm(moto.placa))
        assert respuesta.status_code == 422
        errores = respuesta.json()["errors"]
        assert "propietario" in errores
        assert "nombres" in errores["propietario"][0]

    def test_propietario_actualizado_no_se_pide_otra_vez(self, api_usuario: ClienteApi, moto: Moto) -> None:
        rechazo = api_usuario.post("/api/v1/revisiones", rtm(moto.placa))
        assert rechazo.status_code == 422
        assert "Actualice el SARLAFT" in rechazo.json()["errors"]["propietario"][0]

        datos = datos_sarlaft()
        datos.pop("nip")
        edicion = api_usuario.patch(f"/api/v1/contactos/{moto.contacto_id}", datos)
        assert edicion.status_code == 200, edicion.json()
        assert edicion.json()["sarlaft_faltantes"] == []

        respuesta = api_usuario.post("/api/v1/revisiones", rtm(moto.placa))
        assert respuesta.status_code == 201, respuesta.json()

    def test_editar_revision_legado_no_exige_sarlaft(self, api_usuario: ClienteApi, revision: Revision) -> None:
        respuesta = api_usuario.patch(f"/api/v1/revisiones/{revision.pk}", {"nro_solicitud_runt": "77"})
        assert respuesta.status_code == 200, respuesta.json()


class TestConPresentante:
    def test_crea_contacto_presentante(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        datos = rtm(moto_completa.placa, presentante_diferente=True, presentante=presentante())
        respuesta = api_usuario.post("/api/v1/revisiones", datos)
        assert respuesta.status_code == 201, respuesta.json()
        assert respuesta.json()["presentante_nip"] == "5550001"
        assert respuesta.json()["persona_sarlaft_nip"] == "5550001"
        nuevo = Contacto.objects.get(nip="5550001")
        assert nuevo.nombre == "FAVOR VECINO"
        assert (nuevo.contactar_cumpleanos, nuevo.contactar_soat, nuevo.contactar_rtm) == (False, False, False)
        assert Revision.objects.get(certificado="RTM-100").presentante_id == "5550001"

    def test_propietario_incompleto_no_importa(self, api_usuario: ClienteApi, moto: Moto) -> None:
        datos = rtm(moto.placa, presentante_diferente=True, presentante=presentante())
        assert api_usuario.post("/api/v1/revisiones", datos).status_code == 201

    def test_presentante_existente_se_actualiza(
        self, api_usuario: ClienteApi, moto_completa: Moto, contacto: Contacto
    ) -> None:
        datos = rtm(
            moto_completa.placa,
            presentante_diferente=True,
            presentante=datos_sarlaft(nip=contacto.nip, nombres="cliente", apellidos="actualizado"),
        )
        respuesta = api_usuario.post("/api/v1/revisiones", datos)
        assert respuesta.status_code == 201, respuesta.json()
        contacto.refresh_from_db()
        assert contacto.nombre == "CLIENTE ACTUALIZADO"
        assert contacto.contactar_rtm is True  # las preferencias de un contacto existente no se tocan

    def test_presentante_incompleto(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        datos = rtm(moto_completa.placa, presentante_diferente=True, presentante=presentante(nombres=""))
        respuesta = api_usuario.post("/api/v1/revisiones", datos)
        assert respuesta.status_code == 422
        assert "nombres" in respuesta.json()["errors"]["presentante"]
        assert not Contacto.objects.filter(nip="5550001").exists()

    def test_marcado_sin_datos(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        respuesta = api_usuario.post("/api/v1/revisiones", rtm(moto_completa.placa, presentante_diferente=True))
        assert respuesta.status_code == 422
        assert "presentante" in respuesta.json()["errors"]

    def test_presentante_es_el_propietario(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        datos = rtm(
            moto_completa.placa,
            presentante_diferente=True,
            presentante=datos_sarlaft(nip=moto_completa.contacto_id),
        )
        respuesta = api_usuario.post("/api/v1/revisiones", datos)
        assert respuesta.status_code == 422
        assert "presentante" in respuesta.json()["errors"]

    def test_revision_invalida_no_crea_presentante(
        self, api_usuario: ClienteApi, moto_completa: Moto, revision: Revision
    ) -> None:
        datos = rtm(
            moto_completa.placa, certificado=revision.certificado, presentante_diferente=True, presentante=presentante()
        )
        assert api_usuario.post("/api/v1/revisiones", datos).status_code == 409
        assert not Contacto.objects.filter(nip="5550001").exists()

    def test_ficha_del_presentante_muestra_la_rtm(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        api_usuario.post(
            "/api/v1/revisiones", rtm(moto_completa.placa, presentante_diferente=True, presentante=presentante())
        )
        detalle = api_usuario.get(f"/api/v1/revisiones/{Revision.objects.get(certificado='RTM-100').pk}").json()
        assert detalle["presentante_nombre"] == "FAVOR VECINO"
