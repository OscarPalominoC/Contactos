"""Validación de la configuración al arrancar (fail-fast) y orígenes que no dependen del `.env`."""

from pathlib import Path
from typing import Any

import environ
import pytest
from django.conf import settings

from config.validacion import EMPRESAS, proteccion_reintentos, validar_admin_url, validar_empresa


@pytest.mark.parametrize("valor", ["gestion-c2447da1/", "panel_9/", "gestion/interna-1/"])
def test_admin_url_valida_se_acepta(valor: str) -> None:
    assert validar_admin_url(valor) == valor


@pytest.mark.parametrize("valor", ["admin/", "admin", "/admin/"])
def test_admin_url_no_puede_ser_la_predeterminada(valor: str) -> None:
    with pytest.raises(environ.ImproperlyConfigured, match="predeterminada"):
        validar_admin_url(valor)


@pytest.mark.parametrize("valor", ["gestion-<aleatorio>/", "gestion aleatoria/", "gestion?x=1/", "ñandú/", ""])
def test_admin_url_con_caracteres_no_validos_se_rechaza(valor: str) -> None:
    # `<...>` es sintaxis de parámetro en las rutas de Django: el admin quedaría inaccesible sin aviso.
    with pytest.raises(environ.ImproperlyConfigured, match="ADMIN_URL"):
        validar_admin_url(valor)


@pytest.mark.parametrize("valor", ["gestion-c2447da1", "/gestion-c2447da1/"])
def test_admin_url_debe_terminar_en_barra_y_no_empezar_con_ella(valor: str) -> None:
    with pytest.raises(environ.ImproperlyConfigured, match="ADMIN_URL"):
        validar_admin_url(valor)


def test_contenedor_frontend_siempre_esta_en_cors_y_csrf() -> None:
    for origen in ("http://frontend", "http://check_frontend", "http://check_frontend:5177"):
        assert origen in settings.CORS_ALLOWED_ORIGINS
        assert origen in settings.CSRF_TRUSTED_ORIGINS


@pytest.mark.parametrize(
    ("valor", "nombre"), [("check_motos", "CDA Check Motos"), ("motoestetica", "CDA Motoestética")]
)
def test_empresa_valida_da_su_nombre(valor: str, nombre: str) -> None:
    assert validar_empresa(valor) == valor
    assert EMPRESAS[valor] == nombre


@pytest.mark.parametrize("valor", ["", "check", "Motoestetica", "check_ltda"])
def test_empresa_desconocida_se_rechaza_al_arrancar(valor: str) -> None:
    with pytest.raises(environ.ImproperlyConfigured, match="EMPRESA"):
        validar_empresa(valor)


def test_admin_y_api_muestran_el_nombre_de_la_sede() -> None:
    from django.contrib import admin
    from django.urls import get_resolver

    assert get_resolver().url_patterns  # carga config.urls, donde se asigna el encabezado del admin
    assert EMPRESAS[settings.EMPRESA] == settings.NOMBRE_EMPRESA
    assert settings.NOMBRE_EMPRESA in admin.site.site_header
    assert settings.NOMBRE_EMPRESA in settings.SPECTACULAR_SETTINGS["DESCRIPTION"]


def test_estaticos_admin_se_sirven_sin_debug(tmp_path: Path, settings: Any) -> None:
    from django.test import Client

    css = tmp_path / "admin" / "css" / "base.css"
    css.parent.mkdir(parents=True)
    css.write_text("body { color: #000; }", encoding="utf-8")
    settings.DEBUG = False
    settings.STATIC_ROOT = tmp_path

    assert "whitenoise.middleware.WhiteNoiseMiddleware" in settings.MIDDLEWARE
    respuesta = Client().get("/static/admin/css/base.css")
    assert respuesta.status_code == 200
    assert b"color: #000" in b"".join(respuesta.streaming_content)  # type: ignore[attr-defined]


def test_en_local_no_hay_bloqueo_ni_limite_por_reintentos() -> None:
    """En el servidor de la empresa (red interna) los reintentos nunca impiden entrar ni usar la app."""
    bloqueo, limites = proteccion_reintentos("local")
    assert bloqueo is False
    assert limites == {"autenticacion": None, "usuario": None}


def test_fuera_de_local_se_conserva_el_bloqueo_y_el_limite() -> None:
    bloqueo, limites = proteccion_reintentos("production")
    assert bloqueo is True
    assert limites == {"autenticacion": "10/min", "usuario": "600/min"}


def test_en_local_el_login_no_se_limita_por_reintentos() -> None:
    """Con tasa None, DRF deja pasar todas las peticiones (sin 429)."""
    from rest_framework.test import APIRequestFactory

    from apps.comun.limites import LimiteAutenticacion

    original = LimiteAutenticacion.THROTTLE_RATES
    LimiteAutenticacion.THROTTLE_RATES = proteccion_reintentos("local")[1]
    try:
        limite = LimiteAutenticacion()
        peticion = APIRequestFactory().post("/api/v1/auth/login")
        assert all(limite.allow_request(peticion, None) for _ in range(50))  # type: ignore[arg-type]
    finally:
        LimiteAutenticacion.THROTTLE_RATES = original
