"""Corrección de llaves primarias (póliza SOAT, placa de la moto, documento del contacto)."""

from typing import Any

from django.db.models import ForeignObjectRel, Model


def cambiar_llave(instancia: Model, nueva: str) -> Any:
    """Corrige la llave primaria y lleva a la nueva llave las filas que apuntaban a la vieja.

    Las llaves foráneas de PostgreSQL son diferidas: se verifican al confirmar la transacción.
    Debe llamarse dentro de `transaction.atomic()`.
    """
    modelo = type(instancia)
    anterior = instancia.pk
    modelo._default_manager.select_for_update().filter(pk=anterior).first()
    for relacion in modelo._meta.get_fields():
        # Relaciones inversas (abonos, usos, llamadas, RTM y SOAT que apuntan a este registro).
        if isinstance(relacion, ForeignObjectRel) and not relacion.many_to_many:
            campo = relacion.field
            campo.model._default_manager.filter(**{campo.attname: anterior}).update(**{campo.attname: nueva})
    modelo._default_manager.filter(pk=anterior).update(**{modelo._meta.pk.attname: nueva})
    return modelo._default_manager.get(pk=nueva)
