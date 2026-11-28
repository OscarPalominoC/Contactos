"""Validaciones de configuración que se aplican al arrancar (fail-fast)."""

import re

import environ

# Sedes de Check Ltda. que usan la aplicación; se elige con EMPRESA en el .env de docker compose.
EMPRESAS = {"check_motos": "CDA Check Motos", "motoestetica": "CDA Motoestética"}

# Segmentos de letras ASCII, dígitos, guion o guion bajo, separados por «/» y terminados en «/».
_ADMIN_URL = re.compile(r"(?:[A-Za-z0-9_-]+/)+")


def validar_admin_url(valor: str) -> str:
    """ADMIN_URL no puede ser /admin/ ni llevar caracteres que Django interprete en la ruta (p. ej. `<aleatorio>`)."""
    if valor.strip("/") == "admin":
        raise environ.ImproperlyConfigured("ADMIN_URL no puede ser la ruta predeterminada /admin/.")
    if not _ADMIN_URL.fullmatch(valor):
        raise environ.ImproperlyConfigured(
            "ADMIN_URL debe ser una ruta como «gestion-1a2b3c4d/»: solo letras, números, guion o guion bajo, "
            "terminada en «/» y sin «/» inicial. Reemplace el marcador de .env.example por un valor aleatorio."
        )
    return valor


def validar_empresa(valor: str) -> str:
    """EMPRESA debe ser una de las sedes conocidas: un error de escritura no debe mostrar la marca equivocada."""
    if valor not in EMPRESAS:
        opciones = ", ".join(EMPRESAS)
        raise environ.ImproperlyConfigured(f"EMPRESA no válida: «{valor}». Use una de: {opciones}.")
    return valor
