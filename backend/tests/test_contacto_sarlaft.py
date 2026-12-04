"""Contacto en el formato de la planilla SARLAFT: campos, listas permitidas y obligatorios."""

from typing import Any

import pytest

from apps.contactos.models import Contacto
from apps.contactos.sarlaft import campos_faltantes
from tests.conftest import ClienteApi, datos_sarlaft

OBLIGATORIOS = (
    "tipo_documento",
    "nombres",
    "apellidos",
    "lugar_nacimiento",
    "moneda_extranjera",
    "declara_origen_fondos",
    "declara_info_incompleta",
)


def crear(api: ClienteApi, **extra: Any) -> Any:
    return api.post("/api/v1/contactos", datos_sarlaft(**extra))


class TestCrear:
    def test_crea_con_formato_sarlaft(self, api_usuario: ClienteApi) -> None:
        respuesta = crear(api_usuario)
        assert respuesta.status_code == 201, respuesta.json()
        cuerpo = respuesta.json()
        assert cuerpo["nombres"] == "HAROLD"
        assert cuerpo["apellidos"] == "GIL PACHECO"
        assert cuerpo["nombre"] == "HAROLD GIL PACHECO"
        assert cuerpo["fecha_nacimiento"] == "1990-07-14"
        assert (cuerpo["dia_nac"], cuerpo["mes_nac"]) == (14, 7)
        assert cuerpo["ciudad"] == "Barrancabermeja"
        assert cuerpo["correo"] == "gilharold036@gmail.com"
        assert cuerpo["sarlaft_faltantes"] == []

    @pytest.mark.parametrize("campo", OBLIGATORIOS)
    def test_obligatorio_al_crear(self, api_usuario: ClienteApi, campo: str) -> None:
        respuesta = crear(api_usuario, **{campo: ""})
        assert respuesta.status_code == 422
        assert campo in respuesta.json()["errors"]

    @pytest.mark.parametrize(
        ("campo", "valor"),
        [
            ("tipo_documento", "Cedula"),
            ("lugar_nacimiento", "Narnia"),
            ("pais", "Narnia"),
            ("departamento", "Santandercito"),
            ("ciiu", "9999 - Inventado"),
            ("moneda_extranjera", "Si"),
            ("declara_origen_fondos", "Si"),
            ("declara_info_incompleta", "SI"),
            ("cuenta1_tipo", "Nómina"),
        ],
    )
    def test_valor_fuera_de_lista(self, api_usuario: ClienteApi, campo: str, valor: str) -> None:
        respuesta = crear(api_usuario, **{campo: valor})
        assert respuesta.status_code == 422
        assert campo in respuesta.json()["errors"]

    def test_valores_de_lista_validos(self, api_usuario: ClienteApi) -> None:
        respuesta = crear(
            api_usuario,
            moneda_extranjera="Sí",
            ciiu="4520 - Mantenimiento y reparación de vehículos automotores",
            cuenta1_tipo="Ahorros",
            cuenta1_numero="123-456",
            cuenta1_banco="Bancolombia",
        )
        assert respuesta.status_code == 201, respuesta.json()
        assert respuesta.json()["moneda_extranjera"] == "Sí"

    def test_cuenta_incompleta(self, api_usuario: ClienteApi) -> None:
        respuesta = crear(api_usuario, cuenta2_tipo="Corriente")
        assert respuesta.status_code == 422
        assert "cuenta2_numero" in respuesta.json()["errors"]
        assert "cuenta2_banco" in respuesta.json()["errors"]

    def test_nombre_ya_no_se_escribe_directo(self, api_usuario: ClienteApi) -> None:
        respuesta = crear(api_usuario, nombre="OTRO NOMBRE")
        assert respuesta.status_code == 422
        assert "nombre" in respuesta.json()["errors"]


class TestEditar:
    def test_legado_incompleto_debe_completarse_al_editar(self, api_usuario: ClienteApi, contacto: Contacto) -> None:
        respuesta = api_usuario.patch(f"/api/v1/contactos/{contacto.nip}", {"celular": "3110000000"})
        assert respuesta.status_code == 422
        errores = respuesta.json()["errors"]
        for campo in OBLIGATORIOS:
            assert campo in errores

    def test_legado_se_completa(self, api_usuario: ClienteApi, contacto: Contacto) -> None:
        datos = datos_sarlaft()
        datos.pop("nip")
        respuesta = api_usuario.patch(f"/api/v1/contactos/{contacto.nip}", datos)
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["sarlaft_faltantes"] == []

    def test_completo_se_edita_parcial(self, api_usuario: ClienteApi, contacto_completo: Contacto) -> None:
        respuesta = api_usuario.patch(f"/api/v1/contactos/{contacto_completo.nip}", {"apellidos": "rojas"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["nombre"] == "ANA MARIA ROJAS"

    def test_vaciar_obligatorio_rechazado(self, api_usuario: ClienteApi, contacto_completo: Contacto) -> None:
        respuesta = api_usuario.patch(f"/api/v1/contactos/{contacto_completo.nip}", {"nombres": ""})
        assert respuesta.status_code == 422
        assert "nombres" in respuesta.json()["errors"]

    def test_preferencias_sin_completar_sarlaft(self, api_usuario: ClienteApi, contacto: Contacto) -> None:
        respuesta = api_usuario.patch(f"/api/v1/contactos/{contacto.nip}", {"contactar_soat": False})
        assert respuesta.status_code == 200, respuesta.json()


class TestObservaciones:
    def test_patch_solo_observaciones_no_exige_sarlaft(self, api_usuario: ClienteApi, contacto: Contacto) -> None:
        respuesta = api_usuario.patch(f"/api/v1/contactos/{contacto.nip}", {"observaciones": "Prefiere WhatsApp"})
        assert respuesta.status_code == 200, respuesta.json()
        assert respuesta.json()["observaciones"] == "Prefiere WhatsApp"
        contacto.refresh_from_db()
        assert contacto.observaciones == "Prefiere WhatsApp"

    def test_observaciones_con_preferencias_no_exige_sarlaft(self, api_usuario: ClienteApi, contacto: Contacto) -> None:
        respuesta = api_usuario.patch(
            f"/api/v1/contactos/{contacto.nip}", {"observaciones": "Nota", "contactar_soat": False}
        )
        assert respuesta.status_code == 200, respuesta.json()

    def test_observaciones_mas_de_500_es_422(self, api_usuario: ClienteApi, contacto: Contacto) -> None:
        respuesta = api_usuario.patch(f"/api/v1/contactos/{contacto.nip}", {"observaciones": "a" * 501})
        assert respuesta.status_code == 422
        assert "observaciones" in respuesta.json()["errors"]

    def test_ficha_expone_observaciones(self, api_usuario: ClienteApi, contacto: Contacto) -> None:
        detalle = api_usuario.get(f"/api/v1/contactos/{contacto.nip}").json()
        assert detalle["observaciones"] == ""


class TestFaltantes:
    def test_legado_lista_faltantes(self, contacto: Contacto) -> None:
        assert set(OBLIGATORIOS) <= set(campos_faltantes(contacto))

    def test_completo_sin_faltantes(self, contacto_completo: Contacto) -> None:
        assert campos_faltantes(contacto_completo) == []

    def test_valor_invalido_guardado_cuenta_como_faltante(self, contacto_completo: Contacto) -> None:
        contacto_completo.moneda_extranjera = "Si"
        assert campos_faltantes(contacto_completo) == ["moneda_extranjera"]

    def test_ficha_expone_faltantes(self, api_usuario: ClienteApi, contacto: Contacto) -> None:
        ficha = api_usuario.get(f"/api/v1/contactos/{contacto.nip}/ficha").json()
        assert "nombres" in ficha["contacto"]["sarlaft_faltantes"]
        detalle = api_usuario.get(f"/api/v1/contactos/{contacto.nip}").json()
        assert "nombres" in detalle["sarlaft_faltantes"]
