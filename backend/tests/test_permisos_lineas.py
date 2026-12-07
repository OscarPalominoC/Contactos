"""Todos los roles agregan líneas; eliminar líneas y crear marcas no cambia."""

import pytest

from apps.vehiculos.models import Linea, Marca
from tests.conftest import ClienteApi, crear_usuario


@pytest.mark.parametrize("rol", ["administrador", "ingeniero", "tecnico", "usuario"])
def test_todos_los_roles_agregan_lineas(api: ClienteApi, grupos: None, linea: Linea, rol: str) -> None:
    api.force_authenticate(crear_usuario("900010", rol))
    respuesta = api.post("/api/v1/lineas", {"linea": "CB 125", "marca": "HO"})
    assert respuesta.status_code == 201, respuesta.json()


@pytest.mark.parametrize("rol", ["tecnico", "usuario"])
def test_agregar_lineas_no_permite_eliminarlas_ni_crear_marcas(
    api: ClienteApi, grupos: None, linea: Linea, rol: str
) -> None:
    api.force_authenticate(crear_usuario("900011", rol))
    assert api.delete(f"/api/v1/lineas/{linea.linea}").status_code == 403
    assert api.post("/api/v1/marcas", {"codigo": "KT", "nombre": "KTM"}).status_code == 403
    assert not Marca.objects.filter(codigo="KT").exists()
