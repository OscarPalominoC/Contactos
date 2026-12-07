"""Motos: tipo de vehículo, cilindraje y varias motos por contacto."""

from typing import Any

import pytest

from apps.contactos.models import Contacto
from apps.vehiculos.models import Linea, Moto
from tests.conftest import ClienteApi


def datos_moto(contacto: Contacto, **extra: Any) -> dict[str, Any]:
    return {
        "placa": "xyz-98a",
        "tipo_vehiculo": "motocicleta",
        "marca": "HONDA",
        "linea": "XR 190L",
        "modelo": "2025",
        "cilindraje": 190,
        "nip_contacto": contacto.nip,
        "fecha_venc_soat": "2027-01-31",
        "fecha_venc_rtmg": "2027-02-28",
        **extra,
    }


def test_crear_moto_con_tipo_y_cilindraje(api_usuario: ClienteApi, contacto: Contacto, linea: Linea) -> None:
    respuesta = api_usuario.post("/api/v1/motos", datos_moto(contacto))
    assert respuesta.status_code == 201, respuesta.json()
    cuerpo = respuesta.json()
    assert cuerpo["placa"] == "XYZ98A"
    assert cuerpo["tipo_vehiculo"] == "motocicleta"
    assert cuerpo["cilindraje"] == 190
    assert cuerpo["nip_contacto"] == contacto.nip


def test_placa_repetida_es_conflicto(api_usuario: ClienteApi, contacto: Contacto, moto: Moto) -> None:
    respuesta = api_usuario.post("/api/v1/motos", datos_moto(contacto, placa=moto.placa))
    assert respuesta.status_code == 409


def test_tipo_desconocido_rechazado(api_usuario: ClienteApi, contacto: Contacto, linea: Linea) -> None:
    respuesta = api_usuario.post("/api/v1/motos", datos_moto(contacto, tipo_vehiculo="camion"))
    assert respuesta.status_code == 422
    assert "tipo_vehiculo" in respuesta.json()["errors"]


def test_cilindraje_fuera_de_rango(api_usuario: ClienteApi, contacto: Contacto, linea: Linea) -> None:
    for valor in (0, 20001):
        respuesta = api_usuario.post("/api/v1/motos", datos_moto(contacto, cilindraje=valor))
        assert respuesta.status_code == 422
        assert "cilindraje" in respuesta.json()["errors"]


def test_contacto_con_varias_motos(api_usuario: ClienteApi, contacto: Contacto, moto: Moto, linea: Linea) -> None:
    assert api_usuario.post("/api/v1/motos", datos_moto(contacto)).status_code == 201
    ficha = api_usuario.get(f"/api/v1/contactos/{contacto.nip}/ficha").json()
    assert sorted(m["placa"] for m in ficha["motos"]) == ["ABC12D", "XYZ98A"]
    assert {m["tipo_vehiculo"] for m in ficha["motos"]} == {"", "motocicleta"}


def test_tipo_automovil(api_usuario: ClienteApi, contacto: Contacto, linea: Linea) -> None:
    respuesta = api_usuario.post("/api/v1/motos", datos_moto(contacto, tipo_vehiculo="automovil"))
    assert respuesta.status_code == 201, respuesta.json()
    assert respuesta.json()["tipo_vehiculo"] == "automovil"
    assert Moto.objects.get(placa="XYZ98A").get_tipo_vehiculo_display() == "Automóvil"


@pytest.mark.parametrize(
    ("tipo", "nombre"),
    [
        ("camioneta", "Camioneta"),
        ("bus", "Bus"),
        ("microbus", "Microbús"),
        ("buseta", "Buseta"),
        ("tractocamion", "Tractocamión"),
    ],
)
def test_tipos_de_vehiculo_grandes(
    api_usuario: ClienteApi, contacto: Contacto, linea: Linea, tipo: str, nombre: str
) -> None:
    respuesta = api_usuario.post("/api/v1/motos", datos_moto(contacto, tipo_vehiculo=tipo))
    assert respuesta.status_code == 201, respuesta.json()
    assert Moto.objects.get(placa="XYZ98A").get_tipo_vehiculo_display() == nombre


@pytest.mark.parametrize("valor", [2001, 20000])
def test_cilindraje_mayor_a_2000(api_usuario: ClienteApi, contacto: Contacto, linea: Linea, valor: int) -> None:
    respuesta = api_usuario.post("/api/v1/motos", datos_moto(contacto, cilindraje=valor))
    assert respuesta.status_code == 201, respuesta.json()
    assert respuesta.json()["cilindraje"] == valor


def test_observacion_se_guarda_y_se_puede_editar(api_usuario: ClienteApi, contacto: Contacto, linea: Linea) -> None:
    texto = "a" * 500
    respuesta = api_usuario.post("/api/v1/motos", datos_moto(contacto, observacion=texto))
    assert respuesta.status_code == 201, respuesta.json()
    assert respuesta.json()["observacion"] == texto
    respuesta = api_usuario.patch("/api/v1/motos/XYZ98A", {"observacion": "Vidrio roto"})
    assert respuesta.status_code == 200, respuesta.json()
    assert Moto.objects.get(placa="XYZ98A").observacion == "Vidrio roto"


def test_observacion_de_mas_de_500_caracteres(api_usuario: ClienteApi, contacto: Contacto, linea: Linea) -> None:
    respuesta = api_usuario.post("/api/v1/motos", datos_moto(contacto, observacion="a" * 501))
    assert respuesta.status_code == 422
    assert "observacion" in respuesta.json()["errors"]
