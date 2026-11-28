"""Importación inicial de los clientes de la planilla SARLAFT diligenciada (hoja «Contrapartes», desde la fila 3).

Sin `--aplicar` solo simula y escribe el informe. Con `--aplicar`:
- un contacto que ya existe (mismo documento) solo se completa: nunca se sobrescribe un dato que ya tenga;
- uno nuevo se crea con el nombre armado de nombres y apellidos;
- una fila sin documento o con un valor fuera de las listas de la planilla se rechaza (queda en `ImportacionRechazo`).
Repetirla no cambia el resultado.
"""

import warnings
from datetime import date, datetime
from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction
from django.utils import timezone

from apps.comun.models import ImportacionRechazo
from apps.contactos.models import Contacto
from apps.contactos.sarlaft import COLUMNAS, FILA_INICIAL, fuera_de_lista

QUIEN = "importación SARLAFT"


def _texto(valor: Any) -> str:
    if valor is None:
        return ""
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    return " ".join(str(valor).split())


def normalizar(fila: tuple[Any, ...]) -> dict[str, Any]:
    datos: dict[str, Any] = {campo: _texto(valor) for campo, valor in zip(COLUMNAS, fila, strict=False)}
    nacimiento = fila[COLUMNAS.index("fecha_nacimiento")] if len(fila) > COLUMNAS.index("fecha_nacimiento") else None
    datos["fecha_nacimiento"] = nacimiento.date() if isinstance(nacimiento, datetime) else nacimiento
    if not isinstance(datos["fecha_nacimiento"], date):
        datos["fecha_nacimiento"] = None
    datos["nip"] = datos["nip"].replace(" ", "").upper()
    datos["nombres"] = datos["nombres"].upper()
    datos["apellidos"] = datos["apellidos"].upper()
    datos["ciudad"] = datos["ciudad"].title()
    datos["correo"] = datos["correo"].lower()
    return datos


def motivo_rechazo(datos: dict[str, Any]) -> str | None:
    if not datos["nip"]:
        return "Sin número de documento."
    invalidos = [f"{campo}: {valor!r}" for campo, valor in datos.items() if fuera_de_lista(campo, valor)]
    return f"Valor fuera de las listas de la planilla ({'; '.join(invalidos)})." if invalidos else None


def informe(conteo: dict[str, int], rechazos: list[tuple[int, str]], origen: Path, aplicada: bool) -> str:
    lineas = [
        f"# Importación SARLAFT — {'Aplicada' if aplicada else 'Simulación (sin cambios)'}",
        "",
        f"- Archivo: `{origen.name}`",
        f"- Fecha: {timezone.localtime():%Y-%m-%d %H:%M}",
        "",
        "| Resultado | Filas |",
        "|---|---|",
        f"| Contactos nuevos | {conteo['nuevos']} |",
        f"| Contactos completados | {conteo['completados']} |",
        f"| Sin cambios | {conteo['sin_cambios']} |",
        f"| Filas rechazadas | {len(rechazos)} |",
    ]
    if rechazos:
        lineas += ["", "## Filas rechazadas", "", "| Fila | Motivo |", "|---|---|"]
        lineas += [f"| {numero} | {motivo} |" for numero, motivo in rechazos]
    return "\n".join(lineas) + "\n"


class Command(BaseCommand):
    help = "Importa los clientes de la planilla SARLAFT (simula salvo que se indique --aplicar)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("planilla", type=Path, help="Ruta al .xlsx diligenciado.")
        parser.add_argument("--aplicar", action="store_true", help="Guarda los cambios (sin esto solo simula).")
        parser.add_argument("--informe", type=Path, default=None, help="Ruta del informe Markdown.")

    def handle(self, *args: Any, **opciones: Any) -> None:
        origen: Path = opciones["planilla"]
        if not origen.is_file():
            raise CommandError(f"No existe el archivo {origen}.")
        import openpyxl  # type: ignore[import-untyped]

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # openpyxl avisa (al leer) que no carga las validaciones extendidas
            libro = openpyxl.load_workbook(origen, read_only=True, data_only=True)
            if "Contrapartes" not in libro.sheetnames:
                libro.close()
                raise CommandError("La planilla no tiene la hoja «Contrapartes».")
            filas = [
                (numero, fila)
                for numero, fila in enumerate(
                    libro["Contrapartes"].iter_rows(min_row=FILA_INICIAL, max_col=len(COLUMNAS), values_only=True),
                    start=FILA_INICIAL,
                )
                if any(v not in (None, "") for v in fila)
            ]
            libro.close()

        conteo = {"nuevos": 0, "completados": 0, "sin_cambios": 0}
        rechazos: list[tuple[int, str]] = []
        aplicar: bool = opciones["aplicar"]
        with transaction.atomic():
            for numero, fila in filas:
                datos = normalizar(fila)
                motivo = motivo_rechazo(datos)
                if motivo:
                    rechazos.append((numero, motivo))
                    if aplicar:
                        ImportacionRechazo.objects.create(tabla="sarlaft", fila_origen=f"fila {numero}", motivo=motivo)
                    continue
                self._importar(datos, conteo, aplicar)
            if not aplicar:
                transaction.set_rollback(True)

        destino = opciones["informe"] or Path(__file__).resolve().parents[5] / "logs" / (
            f"importacion-sarlaft-{timezone.localtime():%Y-%m-%d-%H%M}.md"
        )
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(informe(conteo, rechazos, origen, aplicar), encoding="utf-8")
        self.stdout.write(
            f"{'Importación aplicada' if aplicar else 'Simulación'}: {conteo['nuevos']} nuevos, "
            f"{conteo['completados']} completados, {conteo['sin_cambios']} sin cambios, {len(rechazos)} rechazados. "
            f"Informe: {destino}"
        )

    def _importar(self, datos: dict[str, Any], conteo: dict[str, int], aplicar: bool) -> None:
        ahora = timezone.now()
        existente = Contacto.objects.filter(nip=datos["nip"]).first()
        if existente is None:
            conteo["nuevos"] += 1
            if aplicar:
                nombre = f"{datos['nombres']} {datos['apellidos']}".strip() or datos["nip"]
                extra = {"dia_nac": None, "mes_nac": None}
                if datos["fecha_nacimiento"]:
                    extra = {"dia_nac": datos["fecha_nacimiento"].day, "mes_nac": datos["fecha_nacimiento"].month}
                Contacto.objects.create(
                    **datos,
                    **extra,
                    nombre=nombre,
                    usuario=QUIEN,
                    fecha_registro=ahora,
                    creado_en=ahora,
                    actualizado_en=ahora,
                    creado_por=QUIEN,
                    actualizado_por=QUIEN,
                )
            return
        cambios = [
            c for c, v in datos.items() if c != "nip" and v not in (None, "") and getattr(existente, c) in (None, "")
        ]
        if not cambios:
            conteo["sin_cambios"] += 1
            return
        conteo["completados"] += 1
        if aplicar:
            for campo in cambios:
                setattr(existente, campo, datos[campo])
            existente.actualizado_en = ahora
            existente.actualizado_por = QUIEN
            existente.save(update_fields=[*cambios, "actualizado_en", "actualizado_por"])
