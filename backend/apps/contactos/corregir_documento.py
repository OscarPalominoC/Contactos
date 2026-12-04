"""Corregir la cédula (llave) de un contacto digitada mal. No se borra nada: el contacto conserva todo su historial."""

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.comun.excepciones import DatosInvalidos
from apps.comun.llaves import cambiar_llave
from apps.comun.middleware import request_id_actual
from apps.comun.models import RegistroAuditoria
from apps.contactos.models import Contacto
from apps.contactos.serializers import MENSAJE_NIP, nip_valido, normalizar_nip


def _corregir_documento(contacto: Contacto, nip_nuevo: str, quien: str) -> Contacto:
    """Cambia el nip del contacto y lleva a él motos, RTM, abonos, usos y llamadas. Audita el cambio.

    Las copias de texto del documento (por ejemplo `Abono.cedula`, el recibo impreso) no se tocan.
    """
    nuevo = normalizar_nip(nip_nuevo)
    anterior = contacto.nip
    if not nip_valido(nuevo):
        raise DatosInvalidos({"nip": [MENSAJE_NIP]})
    if nuevo == anterior:
        raise DatosInvalidos({"nip": ["La cédula nueva es igual a la actual."]})
    with transaction.atomic():
        existente = Contacto.objects.filter(nip=nuevo).first()
        if existente is not None:
            raise DatosInvalidos({"nip": [f"Ya existe un cliente registrado con esta cédula ({existente.nombre})."]})
        corregido = cambiar_llave(contacto, nuevo)
        corregido.actualizado_en = timezone.now()
        corregido.actualizado_por = quien
        corregido.save(update_fields=["actualizado_en", "actualizado_por"])
        RegistroAuditoria.objects.create(
            usuario=quien,
            accion="corregir_documento",
            modelo=Contacto._meta.label,
            objeto_id=nuevo,
            cambios={"nip": [anterior, nuevo]},
            request_id=request_id_actual.get(),
        )
    return corregido  # type: ignore[no-any-return]


def corregir_documento(contacto: Contacto, nip_nuevo: str, quien: str) -> Contacto:
    """Igual que `_corregir_documento`; si otra corrección tomó la cédula a la vez, responde 422 y no un error 500."""
    try:
        return _corregir_documento(contacto, nip_nuevo, quien)
    except IntegrityError as error:
        raise DatosInvalidos({"nip": ["Ya existe un cliente registrado con esta cédula."]}) from error
