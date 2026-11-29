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
        "líneas de relleno: motos que quedan sin línea": 0,
        "líneas pasadas a la marca de sus motos": 0,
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


def _moto_con_rtm(placa: str, marca: str, linea: str) -> Moto:
    moto = Moto.objects.create(placa=placa, marca=marca, linea=linea, contacto_id="999")
    Revision.objects.create(certificado=f"R-{placa}", moto=moto)
    return moto


def test_las_lineas_de_relleno_se_quitan_y_sus_motos_quedan_sin_linea(db: Any) -> None:
    """«SIN LINEA» colgaba de AGRALE (sin motos) y la usaban motos de todas las marcas: equivale a no tener línea."""
    Marca.objects.create(codigo="AG", nombre="AGRALE")
    Marca.objects.create(codigo="HD", nombre="HONDA")
    Linea.objects.create(linea="SIN LINEA", marca_id="AG")
    Linea.objects.create(linea="LINEA NO IDENTIFICADA", marca_id="AG")
    _moto_con_rtm("AAA11A", "HONDA", "SIN LINEA")
    _moto_con_rtm("BBB22B", "HONDA", "LINEA NO IDENTIFICADA")

    conteo = depurar_catalogo()

    assert not Linea.objects.exists()
    assert set(Moto.objects.values_list("linea", flat=True)) == {""}
    assert list(Marca.objects.values_list("nombre", flat=True)) == ["HONDA"]
    assert conteo["líneas de relleno: motos que quedan sin línea"] == 2


def test_la_linea_pasa_a_la_marca_de_sus_motos(db: Any) -> None:
    """GMC600 estaba en GMC, pero solo la usa una moto SUZUKI: pasa a SUZUKI y GMC, sin motos, se elimina."""
    Marca.objects.create(codigo="GM", nombre="GMC")
    Marca.objects.create(codigo="SZ", nombre="SUZUKI")
    Marca.objects.create(codigo="YA", nombre="YAMAHA")
    Linea.objects.create(linea="GMC600", marca_id="GM")
    Linea.objects.create(linea="RV 90", marca_id="SZ")
    _moto_con_rtm("AAA11A", "SUZUKI", "GMC600")
    _moto_con_rtm("BBB22B", "YAMAHA", "RV 90")
    _moto_con_rtm("CCC33C", "YAMAHA", "RV 90")
    _moto_con_rtm("DDD44D", "SUZUKI", "RV 90")  # SUZUKI también la usa: se queda en SUZUKI
    _moto_con_rtm("EEE55E", "PEUGEO", "XX")  # marca que no está en el catálogo: no se toca

    conteo = depurar_catalogo()

    assert dict(Linea.objects.values_list("linea", "marca_id")) == {"GMC600": "SZ", "RV 90": "SZ"}
    assert set(Marca.objects.values_list("nombre", flat=True)) == {"SUZUKI", "YAMAHA"}
    assert conteo["líneas pasadas a la marca de sus motos"] == 1
