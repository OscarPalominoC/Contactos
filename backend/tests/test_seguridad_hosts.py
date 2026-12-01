from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from django.db import OperationalError
from django.test import RequestFactory

from apps.comun.vistas import vista_salud


@pytest.mark.django_db
def test_vista_salud_responde_ok() -> None:
    response = vista_salud(RequestFactory().get("/salud"))
    assert response.status_code == 200
    assert b"ok" in response.content


@pytest.mark.unit
def test_vista_salud_responde_error_si_falla_bd() -> None:
    request = RequestFactory().get("/salud")
    with patch("django.db.connection.ensure_connection", side_effect=Exception("Fallo DB")):
        response = vista_salud(request)
        assert response.status_code == 503
        assert b"error" in response.content


@pytest.mark.unit
def test_salud_detecta_conexion_muerta_y_la_cierra() -> None:
    """Si la base se reinició, la conexión guardada «existe» pero ya no sirve: la salud consulta de verdad,
    responde 503 (para que el observador reinicie) y cierra la conexión para que la siguiente sea nueva."""
    cerrar = MagicMock()
    with (
        patch("django.db.connection.ensure_connection", return_value=None),
        patch("django.db.connection.cursor", side_effect=OperationalError("the connection is lost")),
        patch("django.db.connection.close", cerrar),
    ):
        response = vista_salud(RequestFactory().get("/salud"))
    assert response.status_code == 503
    cerrar.assert_called_once()


def test_conexiones_persistentes_se_verifican_antes_de_reusarlas(settings: Any) -> None:
    """Tras un reinicio de la base, Django descarta la conexión muerta en vez de responder 500."""
    assert settings.DATABASES["default"]["CONN_HEALTH_CHECKS"] is True
