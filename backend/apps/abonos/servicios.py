"""Consecutivo de recibos sin huecos ni repetidos."""

from django.db import transaction

from apps.abonos.models import ContadorRecibo


def siguiente_consecutivo() -> int:
    """Toma el siguiente número bloqueando la fila del contador hasta que termine la transacción.

    Si la transacción falla, el número no se consume (no quedan huecos). Debe llamarse dentro de `atomic`.
    """
    if not transaction.get_connection().in_atomic_block:
        raise RuntimeError("siguiente_consecutivo() debe ejecutarse dentro de transaction.atomic().")
    contador, _ = ContadorRecibo.objects.select_for_update().get_or_create(pk=1)
    contador.ultimo += 1
    contador.save(update_fields=["ultimo"])
    return contador.ultimo
