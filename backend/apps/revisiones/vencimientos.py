"""La ficha de la moto muestra el vencimiento del último documento vigente de cada tipo.

Al registrar una RTM o un SOAT, la moto pasa a mostrar su vencimiento; al anularlo (o marcarlo duplicado), vuelve
el del documento inmediatamente anterior. Si no queda ningún documento, la ficha conserva la fecha que tenía.
"""

from typing import Any

from django.db.models import QuerySet
from django.db.models.signals import post_save

from apps.revisiones.models import ESTADOS_MANUALES, Revision, Soat
from apps.vehiculos.models import Moto


def sincronizar_moto(sender: Any, instance: Revision | Soat, **kwargs: Any) -> None:
    if not instance.moto_id:
        return
    if isinstance(instance, Revision):
        destino = {"fecha_venc_certificado": "fecha_venc_rtmg", "fecha_certificado": "fecha_rtmg"}
        documentos: QuerySet[Any] = Revision.objects.filter(resultado="APROBADA", fecha_venc_certificado__isnull=False)
        orden = ("-fecha_venc_certificado", "-id")
    else:
        destino = {"fecha_venc_soat": "fecha_venc_soat", "fecha_soat": "fecha_soat"}
        documentos = Soat.objects.filter(fecha_venc_soat__isnull=False)
        orden = ("-fecha_venc_soat", "-soat")
    vigente = documentos.filter(moto_id=instance.moto_id).exclude(estado__in=ESTADOS_MANUALES).order_by(*orden).first()
    if vigente is None:
        return
    Moto.objects.filter(pk=instance.moto_id).update(**{moto: getattr(vigente, doc) for doc, moto in destino.items()})


def conectar() -> None:
    post_save.connect(sincronizar_moto, sender=Revision, dispatch_uid="sync_moto_rtm")
    post_save.connect(sincronizar_moto, sender=Soat, dispatch_uid="sync_moto_soat")
