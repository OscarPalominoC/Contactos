"""Reglas SARLAFT del contacto: listas permitidas por campo y campos obligatorios de la planilla."""

import io
import re
import zipfile
from datetime import date
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from apps.contactos import sarlaft_listas as listas

# Columnas con asterisco en la planilla (además del número de documento, que es la clave del contacto).
OBLIGATORIOS: tuple[str, ...] = (
    "tipo_documento",
    "nombres",
    "apellidos",
    "lugar_nacimiento",
    "moneda_extranjera",
    "declara_origen_fondos",
    "declara_info_incompleta",
)

LISTAS: dict[str, tuple[str, ...]] = {
    "tipo_documento": listas.TIPOS_DOCUMENTO,
    "lugar_nacimiento": listas.PAISES,
    "pais": listas.PAISES,
    "departamento": listas.DEPARTAMENTOS,
    "ciiu": listas.CIIU,
    "moneda_extranjera": listas.MONEDA_EXTRANJERA,
    "declara_origen_fondos": listas.SI_NO,
    "declara_info_incompleta": listas.SI_NO,
    "cuenta1_tipo": listas.TIPOS_CUENTA,
    "cuenta2_tipo": listas.TIPOS_CUENTA,
    "cuenta3_tipo": listas.TIPOS_CUENTA,
}

CUENTAS: tuple[tuple[str, str, str], ...] = tuple(
    (f"cuenta{n}_tipo", f"cuenta{n}_numero", f"cuenta{n}_banco") for n in (1, 2, 3)
)

CAMPOS_SARLAFT: tuple[str, ...] = (
    "tipo_documento",
    "nombres",
    "apellidos",
    "fecha_nacimiento",
    "lugar_nacimiento",
    "pais",
    "departamento",
    "ciudad",
    "ciiu",
    "moneda_extranjera",
    *(campo for cuenta in CUENTAS for campo in cuenta),
    "declara_origen_fondos",
    "declara_info_incompleta",
)


def fuera_de_lista(campo: str, valor: Any) -> bool:
    return bool(valor) and campo in LISTAS and valor not in LISTAS[campo]


def errores_sarlaft(datos: dict[str, Any]) -> dict[str, list[str]]:
    """Errores por campo de un contacto completo (lo guardado más lo enviado)."""
    errores: dict[str, list[str]] = {}
    for campo in OBLIGATORIOS:
        if not datos.get(campo):
            errores[campo] = ["Este dato es obligatorio para el SARLAFT."]
    for campo, valor in datos.items():
        if campo not in errores and fuera_de_lista(campo, valor):
            errores[campo] = ["Elija un valor de la lista."]
    for cuenta in CUENTAS:
        if any(datos.get(c) for c in cuenta):
            for campo in cuenta:
                if not datos.get(campo):
                    errores.setdefault(campo, ["Complete los tres datos de la cuenta."])
    return errores


def campos_faltantes(contacto: Any) -> list[str]:
    """Campos obligatorios vacíos o con valores fuera de las listas, en el orden de la planilla."""
    datos = {campo: getattr(contacto, campo) for campo in CAMPOS_SARLAFT}
    errores = errores_sarlaft(datos)
    return [campo for campo in CAMPOS_SARLAFT if campo in errores]


# --- Exportación a la planilla oficial -------------------------------------------------------------

PLANTILLA = Path(__file__).resolve().parent / "plantillas" / "sarlaft.xlsx"
HOJA_CONTRAPARTES = "xl/worksheets/sheet1.xml"
FILA_INICIAL = 3  # filas 1 y 2: claves técnicas y títulos de la plantilla

# Columnas A–Y de la planilla, en orden.
COLUMNAS: tuple[str, ...] = (
    "tipo_documento",
    "nip",
    "nombres",
    "apellidos",
    "fecha_nacimiento",
    "lugar_nacimiento",
    "direccion",
    "pais",
    "departamento",
    "ciudad",
    "celular",
    "correo",
    "ciiu",
    "moneda_extranjera",
    *(campo for cuenta in CUENTAS for campo in cuenta),
    "declara_origen_fondos",
    "declara_info_incompleta",
)
NUMERICAS = {"nip", "celular"}  # la planilla original los trae como número
CARACTERES_INVALIDOS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def contactos_del_periodo(desde: date, hasta: date) -> list[Any]:
    """Personas a las que se les tomó el SARLAFT en las RTM del período: el presentante o, si no hubo, el dueño."""
    from apps.contactos.models import Contacto
    from apps.revisiones.models import ESTADOS_MANUALES, Revision

    revisiones = (
        Revision.objects.filter(fecha_certificado__range=(desde, hasta))
        .exclude(estado__in=ESTADOS_MANUALES)
        .values_list("presentante_id", "moto__contacto_id")
    )
    nips = {presentante or propietario for presentante, propietario in revisiones if presentante or propietario}
    return list(Contacto.objects.filter(nip__in=nips).order_by("nip"))


def _letra(columna: int) -> str:
    return chr(ord("A") + columna)  # 25 columnas: A–Y


def _celda(referencia: str, campo: str, valor: Any) -> str:
    if valor in (None, ""):
        return ""
    texto = valor.isoformat() if isinstance(valor, date) else str(valor)
    if campo in NUMERICAS and texto.isdigit() and not texto.startswith("0") and len(texto) <= 15:
        return f'<c r="{referencia}"><v>{texto}</v></c>'
    limpio = escape(CARACTERES_INVALIDOS.sub("", texto))
    return f'<c r="{referencia}" t="inlineStr"><is><t xml:space="preserve">{limpio}</t></is></c>'


def _filas(contactos: list[Any]) -> str:
    salida = []
    for numero, contacto in enumerate(contactos, start=FILA_INICIAL):
        celdas = "".join(
            _celda(f"{_letra(i)}{numero}", campo, getattr(contacto, campo)) for i, campo in enumerate(COLUMNAS)
        )
        salida.append(f'<row r="{numero}" spans="1:25">{celdas}</row>')
    return "".join(salida)


def generar_planilla(contactos: list[Any]) -> bytes:
    """Copia la plantilla tal cual (hojas, estilos, listas y validaciones, también las x14) y escribe desde la fila 3."""
    salida = io.BytesIO()
    with zipfile.ZipFile(PLANTILLA) as plantilla, zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as libro:
        for parte in plantilla.infolist():
            contenido = plantilla.read(parte.filename)
            if parte.filename == HOJA_CONTRAPARTES:
                hoja = contenido.decode("utf-8").replace("</sheetData>", _filas(contactos) + "</sheetData>", 1)
                ultima = FILA_INICIAL + len(contactos) - 1 if contactos else 2
                hoja = re.sub(r'<dimension ref="[^"]*"/>', f'<dimension ref="A1:Y{ultima}"/>', hoja, count=1)
                contenido = hoja.encode("utf-8")
            libro.writestr(parte, contenido)
    return salida.getvalue()
