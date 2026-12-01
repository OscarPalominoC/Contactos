"""Vistas de vehículos."""

from typing import Any

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import mixins
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from apps.comun.excepciones import Conflicto
from apps.comun.vistas import BaseViewSet, _nombre_usuario, auditar
from apps.contactos.models import Contacto
from apps.revisiones.models import Revision
from apps.vehiculos.filtros import FiltroLineas, FiltroMarcas, FiltroMotos
from apps.vehiculos.models import Linea, Marca, Moto
from apps.vehiculos.serializers import (
    LineaEscrituraSerializer,
    LineaSerializer,
    MarcaEscrituraSerializer,
    MarcaSerializer,
    MotoDetalleSerializer,
    MotoEscrituraSerializer,
    MotoSerializer,
)


@extend_schema(tags=["Motos"])
class MotoViewSet(BaseViewSet):
    queryset = Moto.objects.all()
    serializer_class = MotoSerializer
    serializer_escritura = MotoEscrituraSerializer
    filterset_class = FiltroMotos
    lookup_field = "placa"
    campos_orden = ("placa", "marca", "modelo", "fecha_venc_rtmg", "fecha_venc_soat")

    def get_queryset(self) -> Any:
        return super().get_queryset().prefetch_related("contacto").order_by("placa")

    def get_serializer_class(self) -> Any:
        if self.action == "retrieve":
            return MotoDetalleSerializer
        return super().get_serializer_class()

    acciones_de_edicion = ("desasociar",)

    @extend_schema(
        summary="Desasociar la moto de su propietario (la vendió)",
        description=(
            "La moto queda con «propietario por definir». Sus RTM anteriores quedan a nombre del vendedor como quien "
            "las trajo (el SARLAFT de esos períodos no cambia) y la auditoría guarda el propietario anterior."
        ),
        request=None,
        responses={200: MotoSerializer},
    )
    @action(detail=True, methods=["post"])
    def desasociar(self, request: Request, placa: str | None = None) -> Response:
        guardada = self._respuesta_guardada()
        if guardada is not None:
            return guardada
        with transaction.atomic():
            moto: Moto = Moto.objects.select_for_update().get(pk=self.get_object().pk)
            if moto.contacto_id is None:
                raise Conflicto("La moto ya tiene propietario por definir.")
            anterior = moto.contacto_id
            nombre = Contacto.objects.filter(nip=anterior).values_list("nombre", flat=True).first() or ""
            Revision.objects.filter(moto_id=moto.placa, presentante__isnull=True).update(presentante_id=anterior)
            moto.contacto = None
            moto.actualizado_en = timezone.now()
            moto.actualizado_por = _nombre_usuario(request)
            moto.save(update_fields=["contacto", "actualizado_en", "actualizado_por"])
            auditar(request, "desasociar", moto, {"propietario_anterior": anterior, "nombre_anterior": nombre})
        return Response(MotoSerializer(moto).data)


class CatalogoViewSet(mixins.DestroyModelMixin, BaseViewSet):
    """Catálogos: único recurso que admite DELETE (con confirmación en la interfaz)."""

    def perform_destroy(self, instance: Any) -> None:
        auditar(self.request, "eliminar", instance)
        instance.delete()

    def destroy(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().destroy(request, *args, **kwargs)


@extend_schema(tags=["Catálogos"])
class MarcaViewSet(CatalogoViewSet):
    queryset = Marca.objects.all().order_by("nombre")
    serializer_class = MarcaSerializer
    serializer_escritura = MarcaEscrituraSerializer
    filterset_class = FiltroMarcas
    lookup_value_regex = "[^/]+"
    campos_orden = ("nombre", "codigo")

    def perform_destroy(self, instance: Marca) -> None:
        from apps.comun.excepciones import Conflicto

        if instance.lineas.exists() or Moto.objects.filter(marca=instance.nombre).exists():
            raise Conflicto("La marca tiene líneas o motos asociadas; no se puede eliminar.")
        super().perform_destroy(instance)


@extend_schema(tags=["Catálogos"])
class LineaViewSet(CatalogoViewSet):
    queryset = Linea.objects.select_related("marca").order_by("linea")
    serializer_class = LineaSerializer
    serializer_escritura = LineaEscrituraSerializer
    filterset_class = FiltroLineas
    lookup_value_regex = "[^/]+"
    campos_orden = ("linea",)

    def perform_destroy(self, instance: Linea) -> None:
        from apps.comun.excepciones import Conflicto

        if Moto.objects.filter(linea=instance.linea).exists():
            raise Conflicto("La línea tiene motos asociadas; no se puede eliminar.")
        super().perform_destroy(instance)
