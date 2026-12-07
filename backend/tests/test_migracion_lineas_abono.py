"""abonos.0006: cada abono existente queda con una línea igual a él y sus usos apuntan a esa línea."""

from typing import Any

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

VEHICULOS = ("vehiculos", "0005_moto_observacion_y_tipos")
ANTES = [("abonos", "0005_lineas_y_saldo_cliente"), ("contactos", "0005_permiso_exportar_sarlaft"), VEHICULOS]
DESPUES = [("abonos", "0006_una_linea_por_abono"), ("contactos", "0006_contacto_observaciones"), VEHICULOS]


@pytest.mark.django_db(transaction=True)
def test_crea_una_linea_por_abono_y_enlaza_los_usos() -> None:
    ejecutor = MigrationExecutor(connection)
    ejecutor.migrate(ANTES)
    apps: Any = ejecutor.loader.project_state(ANTES).apps
    contacto = apps.get_model("contactos", "Contacto").objects.create(nip="77", nombre="CLIENTE")
    marca = apps.get_model("vehiculos", "Marca").objects.create(codigo="HO", nombre="HONDA")
    linea_moto = apps.get_model("vehiculos", "Linea").objects.create(linea="CB", marca=marca)
    moto = apps.get_model("vehiculos", "Moto").objects.create(
        placa="ABC12D", marca="HONDA", linea=linea_moto.linea, contacto=contacto
    )
    ahora = timezone.now()
    comunes = {"fecha": ahora, "moto": moto, "contacto": contacto, "nombre_cliente": "CLIENTE", "cedula": "77"}
    usado = apps.get_model("abonos", "Abono").objects.create(
        consecutivo=1, tipo="soat", placa="ABC12D", valor=1000, valor_letras="MIL", saldo=400, **comunes
    )
    apps.get_model("abonos", "Abono").objects.create(
        consecutivo=2,
        tipo="rtm",
        placa="ABC12D",
        valor=500,
        valor_letras="QUINIENTOS",
        saldo=0,
        estado="anulado",
        **comunes,
    )
    uso = apps.get_model("abonos", "UsoAbonos").objects.create(
        fecha=ahora,
        contacto=contacto,
        nombre_cliente="CLIENTE",
        tipo="soat",
        moto=moto,
        placa="ABC12D",
        modo="general",
        valor=600,
    )
    apps.get_model("abonos", "DetalleUsoAbono").objects.create(uso=uso, abono=usado, valor=600, saldo_despues=400)

    ejecutor = MigrationExecutor(connection)
    ejecutor.loader.build_graph()
    ejecutor.migrate(DESPUES)
    apps = ejecutor.loader.project_state(DESPUES).apps
    LineaAbono = apps.get_model("abonos", "LineaAbono")
    assert list(LineaAbono.objects.order_by("abono_id").values_list("abono_id", "tipo", "placa", "valor", "saldo")) == [
        (1, "soat", "ABC12D", 1000, 400),
        (2, "rtm", "ABC12D", 500, 0),
    ]
    detalle = apps.get_model("abonos", "DetalleUsoAbono").objects.get()
    assert detalle.linea_id == LineaAbono.objects.get(abono_id=1).pk

    ejecutor = MigrationExecutor(connection)
    ejecutor.loader.build_graph()
    ejecutor.migrate(ejecutor.loader.graph.leaf_nodes())
