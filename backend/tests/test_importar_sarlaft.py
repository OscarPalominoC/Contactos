"""Importación inicial de los clientes de la planilla SARLAFT diligenciada."""

import warnings
from pathlib import Path
from typing import Any

import openpyxl
import pytest
from django.core.management import CommandError, call_command

from apps.comun.models import ImportacionRechazo
from apps.contactos.models import Contacto
from apps.contactos.sarlaft import PLANTILLA

pytestmark = pytest.mark.django_db

FILA_BASE: dict[str, Any] = {
    "A": "Cédula de ciudadanía",
    "B": 1003080539,
    "C": "HAROLD",
    "D": "GIL PACHECO",
    "F": "Colombia",
    "G": "VEREDA TERMO GALA ",
    "H": "Colombia",
    "I": "Santander",
    "J": "barrancabermeja",
    "K": 3007598247,
    "L": "GILHAROLD036@GMAIL.COM",
    "N": "No",
    "X": "si",
    "Y": "si",
}


def planilla(tmp_path: Path, filas: list[dict[str, Any]]) -> Path:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        libro = openpyxl.load_workbook(PLANTILLA)
    hoja = libro["Contrapartes"]
    for numero, fila in enumerate(filas, start=3):
        for columna, valor in fila.items():
            hoja[f"{columna}{numero}"] = valor
    ruta = tmp_path / "planilla.xlsx"
    libro.save(ruta)
    return ruta


def importar(ruta: Path, tmp_path: Path, *extra: str) -> str:
    informe = tmp_path / "informe.md"
    call_command("importar_sarlaft", str(ruta), "--informe", str(informe), *extra)
    return informe.read_text(encoding="utf-8")


def test_simulacion_no_cambia_nada(tmp_path: Path) -> None:
    informe = importar(planilla(tmp_path, [FILA_BASE]), tmp_path)
    assert not Contacto.objects.exists()
    assert "Simulación" in informe
    assert "| Contactos nuevos | 1 |" in informe


def test_crea_contacto_normalizado(tmp_path: Path) -> None:
    informe = importar(planilla(tmp_path, [FILA_BASE]), tmp_path, "--aplicar")
    contacto = Contacto.objects.get(nip="1003080539")
    assert contacto.nombre == "HAROLD GIL PACHECO"
    assert (contacto.nombres, contacto.apellidos) == ("HAROLD", "GIL PACHECO")
    assert contacto.tipo_documento == "Cédula de ciudadanía"
    assert contacto.celular == "3007598247"
    assert contacto.ciudad == "Barrancabermeja"
    assert contacto.correo == "gilharold036@gmail.com"
    assert contacto.direccion == "VEREDA TERMO GALA"
    assert contacto.moneda_extranjera == "No"
    assert (contacto.declara_origen_fondos, contacto.declara_info_incompleta) == ("si", "si")
    assert contacto.creado_por == "importación SARLAFT"
    assert "| Contactos nuevos | 1 |" in informe


def test_completa_sin_sobrescribir(tmp_path: Path) -> None:
    Contacto.objects.create(nip="1003080539", nombre="HAROLD GIL", celular="3110000000", direccion="CRA 1")
    importar(planilla(tmp_path, [FILA_BASE]), tmp_path, "--aplicar")
    contacto = Contacto.objects.get(nip="1003080539")
    assert contacto.nombre == "HAROLD GIL"
    assert contacto.celular == "3110000000"
    assert contacto.direccion == "CRA 1"
    assert contacto.nombres == "HAROLD"
    assert contacto.tipo_documento == "Cédula de ciudadanía"
    assert contacto.ciudad == "Barrancabermeja"


def test_repetir_no_cambia_el_resultado(tmp_path: Path) -> None:
    ruta = planilla(tmp_path, [FILA_BASE])
    importar(ruta, tmp_path, "--aplicar")
    informe = importar(ruta, tmp_path, "--aplicar")
    assert Contacto.objects.count() == 1
    assert "| Contactos nuevos | 0 |" in informe
    assert "| Contactos completados | 0 |" in informe
    assert "| Sin cambios | 1 |" in informe


def test_fila_con_valor_fuera_de_lista_se_rechaza(tmp_path: Path) -> None:
    filas = [{**FILA_BASE, "B": 111, "N": "Si"}, {**FILA_BASE, "B": 222}, {**FILA_BASE, "B": None}]
    informe = importar(planilla(tmp_path, filas), tmp_path, "--aplicar")
    assert list(Contacto.objects.values_list("nip", flat=True)) == ["222"]
    motivos = list(ImportacionRechazo.objects.filter(tabla="sarlaft").values_list("motivo", flat=True))
    assert len(motivos) == 2
    assert any("moneda_extranjera" in m for m in motivos)
    assert any("documento" in m for m in motivos)
    assert "| Filas rechazadas | 2 |" in informe


def test_archivo_inexistente_o_sin_hoja(tmp_path: Path) -> None:
    with pytest.raises(CommandError):
        call_command("importar_sarlaft", str(tmp_path / "no.xlsx"))
    otro = openpyxl.Workbook()
    otro.save(tmp_path / "otro.xlsx")
    with pytest.raises(CommandError):
        call_command("importar_sarlaft", str(tmp_path / "otro.xlsx"))
