"""Listas permitidas del SARLAFT para los selectores del frontend."""

import pytest

from apps.contactos import sarlaft_listas as listas
from tests.conftest import ClienteApi

pytestmark = pytest.mark.django_db


def test_opciones_sarlaft(api_usuario: ClienteApi) -> None:
    respuesta = api_usuario.get("/api/v1/contactos/sarlaft/opciones")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["tipo_documento"] == list(listas.TIPOS_DOCUMENTO)
    assert cuerpo["pais"] == list(listas.PAISES)
    assert cuerpo["lugar_nacimiento"] == list(listas.PAISES)
    assert cuerpo["departamento"] == list(listas.DEPARTAMENTOS)
    assert len(cuerpo["ciiu"]) == 507
    assert cuerpo["moneda_extranjera"] == ["Sí", "No"]
    assert cuerpo["declara_origen_fondos"] == ["si", "no"]
    assert cuerpo["cuenta1_tipo"] == ["Ahorros", "Corriente", "AFC"]
    assert cuerpo["obligatorios"] == [
        "tipo_documento",
        "nombres",
        "apellidos",
        "lugar_nacimiento",
        "moneda_extranjera",
        "declara_origen_fondos",
        "declara_info_incompleta",
    ]


def test_opciones_exigen_sesion(api: ClienteApi) -> None:
    assert api.get("/api/v1/contactos/sarlaft/opciones").status_code == 401
