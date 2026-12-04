"""Corregir la cédula de un contacto desde el admin de Django."""

from typing import Any

import pytest
from django.conf import settings
from django.db import connection
from django.utils import timezone

from apps.abonos.models import Abono, UsoAbonos
from apps.comun.excepciones import DatosInvalidos
from apps.comun.models import RegistroAuditoria
from apps.contactos.corregir_documento import corregir_documento
from apps.contactos.models import Contacto
from apps.llamadas.models import LlamadaCumpleanos
from apps.revisiones.models import Revision
from apps.vehiculos.models import Moto
from tests.conftest import crear_usuario

pytestmark = pytest.mark.django_db


def _ruta(nip: str) -> str:
    return f"/{settings.ADMIN_URL}contactos/contacto/{nip}/corregir-documento/"


def _relaciones(
    contacto: Contacto, moto: Moto, revision: Revision, llamada: LlamadaCumpleanos
) -> tuple[Abono, UsoAbonos]:
    revision.presentante = contacto
    revision.save(update_fields=["presentante"])
    abono = Abono.objects.create(
        consecutivo=1,
        fecha=timezone.now(),
        tipo="rtm",
        moto=moto,
        contacto=contacto,
        nombre_cliente=contacto.nombre,
        cedula=contacto.nip,
        placa=moto.placa,
        valor=1000,
        valor_letras="MIL PESOS",
        saldo=0,
        estado="usado",
    )
    uso = UsoAbonos.objects.create(
        fecha=timezone.now(),
        contacto=contacto,
        nombre_cliente=contacto.nombre,
        tipo="rtm",
        moto=moto,
        placa=moto.placa,
        modo="general",
        valor=1000,
    )
    return abono, uso


def test_cambia_nip_y_conserva_relaciones(
    contacto: Contacto, moto: Moto, revision: Revision, llamada_cumpleanos: LlamadaCumpleanos
) -> None:
    abono, uso = _relaciones(contacto, moto, revision, llamada_cumpleanos)
    resultado = corregir_documento(contacto, " 123-abc ", "900001")
    with connection.cursor() as cursor:
        cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
    assert resultado.nip == "123-ABC"
    assert not Contacto.objects.filter(nip="1000000001").exists()
    for objeto, campo in (
        (moto, "contacto_id"),
        (revision, "presentante_id"),
        (abono, "contacto_id"),
        (uso, "contacto_id"),
        (llamada_cumpleanos, "contacto_id"),
    ):
        objeto.refresh_from_db()
        assert getattr(objeto, campo) == "123-ABC", campo
    abono.refresh_from_db()
    assert abono.cedula == "1000000001"
    assert Contacto.objects.get(nip="123-ABC").nombre == "CLIENTE DE PRUEBA"


def test_nip_existente_rechaza_con_nombre(contacto: Contacto, moto: Moto) -> None:
    Contacto.objects.create(nip="555666", nombre="JUAN PÉREZ", fecha_registro=timezone.now())
    with pytest.raises(DatosInvalidos) as error:
        corregir_documento(contacto, "555666", "900001")
    assert error.value.detail == {"nip": ["Ya existe un cliente registrado con esta cédula (JUAN PÉREZ)."]}
    moto.refresh_from_db()
    assert moto.contacto_id == "1000000001"
    assert Contacto.objects.filter(nip="1000000001").exists()


def test_nip_con_formato_invalido_se_rechaza(contacto: Contacto) -> None:
    with pytest.raises(DatosInvalidos):
        corregir_documento(contacto, "12", "900001")
    with pytest.raises(DatosInvalidos):
        corregir_documento(contacto, "12 34 *", "900001")
    assert Contacto.objects.filter(nip="1000000001").exists()


def test_mismo_nip_se_rechaza(contacto: Contacto) -> None:
    with pytest.raises(DatosInvalidos):
        corregir_documento(contacto, "1000000001", "900001")


def test_admin_normal_no_edita_nip(client: Any, admin_usuario: Any, contacto: Contacto) -> None:
    client.force_login(admin_usuario)
    respuesta = client.get(f"/{settings.ADMIN_URL}contactos/contacto/{contacto.nip}/change/")
    assert respuesta.status_code == 200
    assert 'name="nip"' not in respuesta.content.decode()
    assert "corregir-documento" in respuesta.content.decode()


def test_vista_corregir_documento_cambia_y_queda_auditada(
    client: Any, admin_usuario: Any, contacto: Contacto, moto: Moto
) -> None:
    client.force_login(admin_usuario)
    assert client.get(_ruta(contacto.nip)).status_code == 200
    respuesta = client.post(_ruta(contacto.nip), {"nip_nuevo": "7788990"}, follow=True)
    assert respuesta.redirect_chain[-1][0].endswith("contactos/contacto/7788990/change/")
    assert "7788990" in respuesta.content.decode()
    moto.refresh_from_db()
    assert moto.contacto_id == "7788990"
    registro = RegistroAuditoria.objects.get(accion="corregir_documento")
    assert registro.usuario == admin_usuario.nip
    assert registro.modelo == "contactos.Contacto"
    assert registro.objeto_id == "7788990"
    assert registro.cambios == {"nip": ["1000000001", "7788990"]}


def test_vista_muestra_error_si_ya_existe(client: Any, admin_usuario: Any, contacto: Contacto) -> None:
    Contacto.objects.create(nip="555666", nombre="JUAN PÉREZ", fecha_registro=timezone.now())
    client.force_login(admin_usuario)
    respuesta = client.post(_ruta(contacto.nip), {"nip_nuevo": "555666"})
    assert respuesta.status_code == 200
    assert "Ya existe un cliente registrado con esta cédula (JUAN PÉREZ)." in respuesta.content.decode()
    assert Contacto.objects.filter(nip="1000000001").exists()
    assert not RegistroAuditoria.objects.filter(accion="corregir_documento").exists()


def test_solo_staff_entra(client: Any, usuario_operativo: Any, contacto: Contacto) -> None:
    anonimo = client.get(_ruta(contacto.nip))
    assert anonimo.status_code == 302
    assert "login" in anonimo["Location"]
    client.force_login(usuario_operativo)
    respuesta = client.post(_ruta(contacto.nip), {"nip_nuevo": "7788990"})
    assert respuesta.status_code == 302
    assert "login" in respuesta["Location"]
    assert Contacto.objects.filter(nip="1000000001").exists()


def test_staff_sin_permiso_de_cambio_no_entra(client: Any, grupos: None, contacto: Contacto) -> None:
    sin_permiso = crear_usuario("900009", "administrador")
    sin_permiso.groups.clear()
    sin_permiso.is_superuser = False
    sin_permiso.is_staff = True
    sin_permiso.save()
    client.force_login(sin_permiso)
    assert client.get(_ruta(contacto.nip)).status_code == 403
