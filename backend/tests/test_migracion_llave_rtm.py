"""revisiones.0003: la RTM gana el `id` como llave; abonos y usos quedan apuntando a la misma RTM."""

from datetime import timedelta
from typing import Any

import pytest
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

FIJAS = [
    ("abonos", "0006_una_linea_por_abono"),
    ("contactos", "0006_contacto_observaciones"),
    ("vehiculos", "0005_moto_observacion_y_tipos"),
]
ANTES = [("revisiones", "0002_revision_presentante"), *FIJAS]
DESPUES = [("revisiones", "0003_rtm_llave_id"), *FIJAS]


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
    ahora = timezone.now()
    Revision = apps.get_model("revisiones", "Revision")
    Revision.objects.create(certificado="RTM-B", moto=moto, fecha_registro=ahora)
    rtm_a = Revision.objects.create(certificado="RTM-A", moto=moto, fecha_registro=ahora - timedelta(days=1))
    Abono = apps.get_model("abonos", "Abono")
    comunes = {"fecha": ahora, "moto": moto, "contacto": contacto, "nombre_cliente": "CLIENTE", "cedula": "77"}
    Abono.objects.create(
        consecutivo=1, tipo="rtm", placa="ABC12D", valor=1000, valor_letras="MIL", revision_id="RTM-B", **comunes
    )
    Abono.objects.create(consecutivo=2, tipo="rtm", placa="ABC12D", valor=500, valor_letras="QUINIENTOS", **comunes)
    apps.get_model("abonos", "UsoAbonos").objects.create(
        fecha=ahora,
        contacto=contacto,
        nombre_cliente="CLIENTE",
        tipo="rtm",
        moto=moto,
        placa="ABC12D",
        modo="general",
        valor=600,
        revision=rtm_a,
    )


@pytest.mark.django_db(transaction=True)
def test_abonos_y_usos_quedan_con_el_id_de_su_rtm() -> None:
    _sembrar_antes()
    apps = _migrar(DESPUES)
    Revision = apps.get_model("revisiones", "Revision")
    id_a = Revision.objects.get(certificado="RTM-A").id
    id_b = Revision.objects.get(certificado="RTM-B").id
    assert isinstance(id_a, int) and id_a < id_b
    Abono = apps.get_model("abonos", "Abono")
    assert Abono.objects.get(pk=1).revision_id == id_b
    assert Abono.objects.get(pk=2).revision_id is None
    assert apps.get_model("abonos", "UsoAbonos").objects.get().revision_id == id_a

    moto = apps.get_model("vehiculos", "Moto").objects.get(placa="ABC12D")
    with pytest.raises(IntegrityError), transaction.atomic():
        Revision.objects.create(certificado="RTM-A", moto=moto)
    primera = Revision.objects.create(certificado=None, moto=moto)
    segunda = Revision.objects.create(certificado=None, moto=moto)
    assert primera.id > id_b and segunda.id > primera.id
    with pytest.raises(IntegrityError), transaction.atomic():
        Revision.objects.create(certificado="", moto=moto)
    with pytest.raises(IntegrityError), transaction.atomic():
        Abono.objects.filter(pk=2).update(revision_id=999999)
        connection.check_constraints()
    _volver_a_las_hojas()


@pytest.mark.django_db(transaction=True)
def test_revertir_devuelve_los_vinculos_al_certificado() -> None:
    _sembrar_antes()
    _migrar(DESPUES)
    apps = _migrar(ANTES)
    assert apps.get_model("abonos", "Abono").objects.get(pk=1).revision_id == "RTM-B"
    assert apps.get_model("abonos", "UsoAbonos").objects.get().revision_id == "RTM-A"
    assert apps.get_model("revisiones", "Revision").objects.get(pk="RTM-B").certificado == "RTM-B"
    _volver_a_las_hojas()
