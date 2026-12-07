"""revisiones.0004: la RTM gana `resultado` y `fecha_revision`; las existentes quedan aprobadas con la fecha de su certificado."""

from datetime import UTC, date, datetime
from typing import Any

import pytest
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor

FIJAS = [
    ("abonos", "0006_una_linea_por_abono"),
    ("contactos", "0006_contacto_observaciones"),
    ("vehiculos", "0005_moto_observacion_y_tipos"),
]
ANTES = [("revisiones", "0003_rtm_llave_id"), *FIJAS]
DESPUES = [("revisiones", "0004_rtm_resultado"), *FIJAS]
REINGRESO = [("revisiones", "0005_revision_fecha_reingreso"), *FIJAS]


def _migrar(objetivo: list[tuple[str, str]]) -> Any:
    ejecutor = MigrationExecutor(connection)
    ejecutor.loader.build_graph()
    ejecutor.migrate(objetivo)
    return ejecutor.loader.project_state(objetivo).apps


def _volver_a_las_hojas() -> None:
    ejecutor = MigrationExecutor(connection)
    ejecutor.loader.build_graph()
    ejecutor.migrate(ejecutor.loader.graph.leaf_nodes())


def _sembrar_antes() -> None:
    apps = _migrar(ANTES)
    contacto = apps.get_model("contactos", "Contacto").objects.create(nip="77", nombre="CLIENTE")
    marca = apps.get_model("vehiculos", "Marca").objects.create(codigo="HO", nombre="HONDA")
    linea = apps.get_model("vehiculos", "Linea").objects.create(linea="CB", marca=marca)
    moto = apps.get_model("vehiculos", "Moto").objects.create(
        placa="ABC12D", marca="HONDA", linea=linea.linea, contacto=contacto
    )
    Revision = apps.get_model("revisiones", "Revision")
    Revision.objects.create(certificado="C1", moto=moto, fecha_certificado=date(2026, 11, 5))
    Revision.objects.create(certificado="C2", moto=moto, fecha_registro=datetime(2026, 11, 6, 3, 0, tzinfo=UTC))
    Revision.objects.create(certificado="C3", moto=moto)


@pytest.mark.django_db(transaction=True)
def test_migracion_llena_fecha_revision() -> None:
    _sembrar_antes()
    apps = _migrar(DESPUES)
    Revision = apps.get_model("revisiones", "Revision")
    filas = {r.certificado: r for r in Revision.objects.all()}
    assert filas["C1"].fecha_revision == date(2026, 11, 5)
    assert filas["C2"].fecha_revision == date(2026, 11, 5)  # 03:00 UTC es la noche anterior en Bogotá
    assert filas["C3"].fecha_revision is None
    assert {r.resultado for r in filas.values()} == {"APROBADA"}

    moto = apps.get_model("vehiculos", "Moto").objects.get(placa="ABC12D")
    with pytest.raises(IntegrityError), transaction.atomic():
        Revision.objects.create(certificado="R1", moto=moto, resultado="RECHAZADA", fecha_revision=date(2026, 11, 7))
    with pytest.raises(IntegrityError), transaction.atomic():
        Revision.objects.create(moto=moto, resultado="RECHAZADA")
    Revision.objects.create(moto=moto, resultado="RECHAZADA", fecha_revision=date(2026, 11, 7))
    _volver_a_las_hojas()


@pytest.mark.django_db(transaction=True)
def test_revertir_quita_las_columnas() -> None:
    _sembrar_antes()
    _migrar(DESPUES)
    apps = _migrar(ANTES)
    Revision = apps.get_model("revisiones", "Revision")
    assert Revision.objects.count() == 3
    assert not hasattr(Revision.objects.first(), "fecha_revision")
    _volver_a_las_hojas()


@pytest.mark.django_db(transaction=True)
def test_reingreso_va_y_vuelve() -> None:
    _sembrar_antes()
    _migrar(DESPUES)
    apps = _migrar(REINGRESO)
    Revision = apps.get_model("revisiones", "Revision")
    moto = apps.get_model("vehiculos", "Moto").objects.get(placa="ABC12D")
    rechazada = Revision.objects.create(moto=moto, resultado="RECHAZADA", fecha_revision=date(2026, 11, 7))
    Revision.objects.filter(pk=rechazada.pk).update(fecha_reingreso=date(2026, 11, 20))
    with pytest.raises(IntegrityError), transaction.atomic():
        Revision.objects.filter(pk=rechazada.pk).update(fecha_reingreso=date(2026, 11, 6))
    with pytest.raises(IntegrityError), transaction.atomic():
        Revision.objects.filter(certificado="C3").update(fecha_reingreso=date(2026, 11, 6))
    apps = _migrar(DESPUES)
    assert not hasattr(apps.get_model("revisiones", "Revision").objects.first(), "fecha_reingreso")
    _volver_a_las_hojas()
