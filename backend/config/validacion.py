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


def proteccion_reintentos(entorno: str) -> tuple[bool, dict[str, str | None]]:
    """Bloqueo de django-axes y límites de peticiones según el entorno.

    En `local` (servidor de la empresa en la red interna) los reintentos nunca impiden entrar ni usar la app: sin
    bloqueo por intentos fallidos y sin 429. En el VPS se conservan: 5 fallos bloquean nip + IP una hora y el login
    admite 10 peticiones por minuto.
    """
    if entorno == "local":
        return False, {"autenticacion": None, "usuario": None}
    return True, {"autenticacion": "10/min", "usuario": "600/min"}
