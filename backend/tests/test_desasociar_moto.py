"""El cliente vendió la moto: se desasocia y queda con «propietario por definir» (sin contacto), sin perder la historia."""

from typing import Any

import pytest
from django.utils import timezone

from apps.comun.models import RegistroAuditoria
from apps.contactos.models import Contacto
from apps.contactos.sarlaft import contactos_del_periodo
from apps.revisiones.models import Revision
from apps.vehiculos.models import Moto
from tests.conftest import ClienteApi, crear_usuario

pytestmark = pytest.mark.django_db

RUTA = "/api/v1/motos/QWE45R/desasociar"


@pytest.fixture
def otro_contacto(db: Any) -> Contacto:
    return Contacto.objects.create(nip="55555", nombre="QUIEN LA TRAJO", estado="habilitado")


@pytest.fixture
def con_historia(moto_completa: Moto, otro_contacto: Contacto) -> Moto:
    hoy = timezone.localdate()
    Revision.objects.create(certificado="RTM-PROPIA", moto=moto_completa, fecha_certificado=hoy)
    Revision.objects.create(
        certificado="RTM-AJENA", moto=moto_completa, fecha_certificado=hoy, presentante=otro_contacto
    )
    return moto_completa


class TestDesasociar:
    def test_queda_sin_propietario_y_audita_el_anterior(self, api_usuario: ClienteApi, con_historia: Moto) -> None:
        respuesta = api_usuario.post(RUTA)
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["nip_contacto"] is None
        assert respuesta.json()["nombre_contacto"] is None
        assert Moto.objects.get(placa="QWE45R").contacto_id is None
        registro = RegistroAuditoria.objects.get(accion="desasociar")
        assert registro.objeto_id == "QWE45R"
        assert registro.cambios == {"propietario_anterior": "1098765432", "nombre_anterior": "ANA MARIA ROJAS DIAZ"}

    def test_las_rtm_anteriores_quedan_a_nombre_de_quien_la_trajo(
        self, api_usuario: ClienteApi, con_historia: Moto
    ) -> None:
        api_usuario.post(RUTA)
        assert Revision.objects.get(certificado="RTM-PROPIA").presentante_id == "1098765432"
        assert Revision.objects.get(certificado="RTM-AJENA").presentante_id == "55555"
        hoy = timezone.localdate()
        assert {c.nip for c in contactos_del_periodo(hoy, hoy)} == {"1098765432", "55555"}

    def test_la_ficha_del_vendedor_ya_no_tiene_la_moto_pero_si_sus_rtm(
        self, api_usuario: ClienteApi, con_historia: Moto
    ) -> None:
        api_usuario.post(RUTA)
        ficha = api_usuario.get("/api/v1/contactos/1098765432/ficha").json()
        assert ficha["motos"] == []
        assert [r["certificado"] for r in ficha["revisiones"]] == ["RTM-PROPIA"]

    def test_el_detalle_muestra_propietario_por_definir(self, api_usuario: ClienteApi, con_historia: Moto) -> None:
        api_usuario.post(RUTA)
        detalle = api_usuario.get("/api/v1/motos/QWE45R").json()
        assert detalle["propietario"] is None
        assert detalle["nip_contacto"] is None

    def test_dos_veces_es_conflicto(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        assert api_usuario.post(RUTA).status_code == 200
        assert api_usuario.post(RUTA).status_code == 409

    def test_sin_permiso_de_editar_motos(self, api: ClienteApi, grupos: None, moto_completa: Moto) -> None:
        api.force_authenticate(crear_usuario("840001", "tecnico"))
        assert api.post(RUTA).status_code == 403
        assert Moto.objects.get(placa="QWE45R").contacto_id == "1098765432"


class TestDespuesDeVendida:
    def test_se_asigna_el_nuevo_propietario_al_editar(
        self, api_usuario: ClienteApi, moto_completa: Moto, otro_contacto: Contacto
    ) -> None:
        api_usuario.post(RUTA)
        respuesta = api_usuario.patch("/api/v1/motos/QWE45R", {"nip_contacto": "55555"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["nip_contacto"] == "55555"

    def test_no_se_crea_abono_de_una_moto_sin_propietario(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        api_usuario.post(RUTA)
        respuesta = api_usuario.post("/api/v1/abonos", {"tipo": "rtm", "placa": "QWE45R", "valor": 1000})
        assert respuesta.status_code == 422
        assert "Propietario por definir" in str(respuesta.json()["errors"])

    def test_rtm_sin_propietario_exige_quien_la_trae(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        api_usuario.post(RUTA)
        respuesta = api_usuario.post("/api/v1/revisiones", {"certificado": "NUEVA", "placa": "QWE45R"})
        assert respuesta.status_code == 422
        assert "propietario por definir" in str(respuesta.json()["errors"]["propietario"]).lower()

    def test_el_listado_de_motos_no_falla(self, api_usuario: ClienteApi, moto_completa: Moto) -> None:
        api_usuario.post(RUTA)
        datos = api_usuario.get("/api/v1/motos", {"filter[q]": "QWE"}).json()["data"]
        assert datos[0]["nip_contacto"] is None
