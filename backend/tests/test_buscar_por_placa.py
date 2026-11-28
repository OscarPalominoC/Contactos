"""Búsqueda de contactos por placa: el cliente puede identificarse solo con la placa."""

from apps.contactos.models import Contacto
from apps.vehiculos.models import Moto
from tests.conftest import ClienteApi


def nips(api: ClienteApi, q: str) -> list[str]:
    return [c["nip"] for c in api.get("/api/v1/contactos", {"filter[q]": q}).json()["data"]]


def test_busca_por_placa_completa(api_usuario: ClienteApi, contacto: Contacto, moto: Moto) -> None:
    assert nips(api_usuario, "ABC12D") == [contacto.nip]


def test_placa_con_guion_espacios_y_minusculas(api_usuario: ClienteApi, contacto: Contacto, moto: Moto) -> None:
    assert nips(api_usuario, " abc-12d ") == [contacto.nip]


def test_inicio_de_placa(api_usuario: ClienteApi, contacto: Contacto, moto: Moto) -> None:
    assert nips(api_usuario, "ABC1") == [contacto.nip]


def test_varias_motos_un_solo_resultado(api_usuario: ClienteApi, contacto: Contacto, moto: Moto) -> None:
    Moto.objects.create(placa="ABC99Z", marca="HONDA", contacto=contacto)
    assert nips(api_usuario, "ABC") == [contacto.nip]


def test_sigue_buscando_por_nombre_y_documento(api_usuario: ClienteApi, contacto: Contacto, moto: Moto) -> None:
    assert nips(api_usuario, "cliente de") == [contacto.nip]
    assert nips(api_usuario, "100000") == [contacto.nip]
