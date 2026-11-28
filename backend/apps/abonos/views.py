"""Vistas de abonos: crear, consultar, recibo, usar y anular (sin editar ni borrar)."""

from typing import Any

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import action
from rest_framework.exceptions import MethodNotAllowed, PermissionDenied
from rest_framework.request import Request
from rest_framework.response import Response

from apps.abonos.filtros import FiltroAbonos
from apps.abonos.models import Abono
from apps.abonos.recibo import datos_recibo
from apps.abonos.serializers import (
    AbonoEscrituraSerializer,
    AbonoSerializer,
    AnularAbonoSerializer,
    UsarAbonoSerializer,
)
from apps.comun.excepciones import Conflicto
from apps.comun.vistas import BaseViewSet, _nombre_usuario, auditar


@extend_schema(tags=["Abonos"])
class AbonoViewSet(BaseViewSet):
    queryset = Abono.objects.all()
    serializer_class = AbonoSerializer
    serializer_escritura = AbonoEscrituraSerializer
    filterset_class = FiltroAbonos
    lookup_field = "consecutivo"
    lookup_value_regex = r"\d+"
    campos_orden = ("consecutivo", "fecha", "valor")
    http_method_names = ["get", "post", "head", "options"]  # un abono no se edita ni se borra

    def initial(self, request: Request, *args: Any, **kwargs: Any) -> None:
        # 405 antes que 403: editar o borrar un abono no está permitido para nadie.
        if (request.method or "").lower() not in self.http_method_names:
            raise MethodNotAllowed(request.method or "")
        super().initial(request, *args, **kwargs)

    def get_queryset(self) -> Any:
        return super().get_queryset().order_by("-consecutivo")

    def _exigir(self, permiso: str) -> None:
        if not self.request.user.has_perm(permiso):
            raise PermissionDenied("No tiene permiso para esta acción.")

    def _activo(self) -> Abono:
        abono: Abono = self.get_object()
        if abono.estado != "activo":
            raise Conflicto(f"El abono ya está {abono.get_estado_display().lower()}.")
        return abono

    def _cerrar(self, request: Request, abono: Abono, accion: str, cambios: dict[str, Any]) -> Response:
        ahora = timezone.now()
        abono.actualizado_en = ahora
        abono.actualizado_por = _nombre_usuario(request)
        abono.save()
        auditar(request, accion, abono, cambios)
        return Response(AbonoSerializer(abono).data)

    @extend_schema(summary="Anular un abono", request=AnularAbonoSerializer)
    @action(detail=True, methods=["post"])
    def anular(self, request: Request, consecutivo: str | None = None) -> Response:
        guardada = self._respuesta_guardada()
        if guardada is not None:
            return guardada
        self._exigir("abonos.anular_abono")
        abono = self._activo()
        datos = AnularAbonoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        abono.estado = "anulado"
        abono.anulado_en = timezone.now()
        abono.anulado_por = _nombre_usuario(request)
        abono.motivo_anulacion = datos.validated_data["motivo"]
        return self._cerrar(request, abono, "anular", {"motivo": abono.motivo_anulacion})

    @extend_schema(summary="Marcar el abono como usado (pagó la RTM o el SOAT)", request=UsarAbonoSerializer)
    @action(detail=True, methods=["post"])
    def usar(self, request: Request, consecutivo: str | None = None) -> Response:
        guardada = self._respuesta_guardada()
        if guardada is not None:
            return guardada
        self._exigir("abonos.usar_abono")
        abono = self._activo()
        datos = UsarAbonoSerializer(data=request.data, context={"abono": abono})
        datos.is_valid(raise_exception=True)
        abono.estado = "usado"
        abono.usado_en = timezone.now()
        abono.usado_por = _nombre_usuario(request)
        abono.observacion_uso = datos.validated_data.get("observacion", "")
        abono.revision = datos.validated_data.get("revision_obj")
        abono.soat = datos.validated_data.get("soat_obj")
        return self._cerrar(request, abono, "usar", {"revision": abono.revision_id, "soat": abono.soat_id})

    @extend_schema(summary="Datos del recibo imprimible", description="Queda registro en la auditoría (RN-12).")
    @action(detail=True, methods=["get"])
    def recibo(self, request: Request, consecutivo: str | None = None) -> Response:
        abono: Abono = self.get_object()
        auditar(request, "ver_recibo", abono)
        return Response(datos_recibo(abono))
