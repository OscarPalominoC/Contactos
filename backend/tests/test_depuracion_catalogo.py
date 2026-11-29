"""Depuración del catálogo al restaurar el legado: marcas duplicadas unidas y marcas y líneas sin uso eliminadas."""

from typing import Any

import pytest

from apps.contactos.models import Contacto
from apps.revisiones.models import Revision, Soat
from apps.vehiculos.depuracion import depurar_catalogo
from apps.vehiculos.models import Linea, Marca, Moto


@pytest.fixture
def catalogo(db: Any) -> None:
    for codigo, nombre in [
        ("HD", "HONDA"),
        ("DIO DLX", " honda "),  # duplicada (código que en realidad es una línea)
        ("YA", "YAMAHA"),
        ("SU", "SUZUKI"),
        ("KY", "KYMCO"),
        ("AK", "AKT"),
    ]:
        Marca.objects.create(codigo=codigo, nombre=nombre)
    for linea, marca in [
        ("CB 110", "HD"),
        ("SIN USO", "HD"),
        ("DIO", "DIO DLX"),
        ("XR 150", "DIO DLX"),
        ("FZ", "YA"),
        ("GN 125", "SU"),
        ("AGILITY", "KY"),
        ("NKD", "AK"),
    ]:
        Linea.objects.create(linea=linea, marca_id=marca)
    Contacto.objects.create(nip="C1", nombre="CLIENTE")
    con_rtm = Moto.objects.create(placa="AAA11A", marca="HONDA", linea="DIO", contacto_id="C1")
    Revision.objects.create(certificado="R1", moto=con_rtm)
    # Guarda el código de la marca duplicada; sin cliente, pero con SOAT.
    con_soat = Moto.objects.create(placa="BBB22B", marca="DIO DLX", linea="XR 150", contacto_id="999")
    Soat.objects.create(soat="1-SURA", moto=con_soat)
    Moto.objects.create(placa="CCC33C", marca="YAMAHA", linea="FZ", contacto_id="C1")  # solo cliente
    Moto.objects.create(placa="DDD44D", marca="SUZUKI", linea="GN 125", contacto_id="999")  # nada
    kymco = Moto.objects.create(placa="EEE55E", marca="KYMCO", linea="", contacto_id="C1")
    Revision.objects.create(certificado="R2", moto=kymco)


def test_une_duplicadas_y_elimina_lo_que_no_se_usa(catalogo: None) -> None:
    conteo = depurar_catalogo()

    assert dict(Marca.objects.values_list("codigo", "nombre")) == {"HD": "HONDA", "YA": "YAMAHA", "KY": "KYMCO"}
    # Las líneas de la marca duplicada pasan a la que queda; sobreviven las de motos con RTM, SOAT o cliente.
    assert dict(Linea.objects.values_list("linea", "marca_id")) == {"DIO": "HD", "XR 150": "HD", "FZ": "YA"}
    assert Moto.objects.get(placa="BBB22B").marca == "HONDA"
    assert Moto.objects.count() == 5  # las motos nunca se borran
    assert conteo == {
        "motos con el código de la marca en vez del nombre": 1,
        "marcas duplicadas unidas": 1,
        "líneas pasadas a la marca que queda": 2,
        "líneas sin uso eliminadas": 5,
        "marcas sin uso eliminadas": 2,
    }


def test_una_marca_con_lineas_en_uso_se_conserva(catalogo: None) -> None:
    """YAMAHA no tiene RTM ni SOAT, pero su línea FZ es de una moto con cliente: la línea no puede quedar huérfana."""
    depurar_catalogo()
    assert Linea.objects.get(linea="FZ").marca.nombre == "YAMAHA"


def test_es_idempotente(catalogo: None) -> None:
    depurar_catalogo()
    assert set(depurar_catalogo().values()) == {0}
