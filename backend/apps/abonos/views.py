"""Vistas de abonos: crear, consultar, recibo, hacer efectivo, anular e informe (sin editar ni borrar)."""

from typing import Any

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import action
from rest_framework.exceptions import MethodNotAllowed, PermissionDenied
from rest_framework.request import Request
from rest_framework.response import Response

from apps.abonos.filtros import FiltroAbonos
from apps.abonos.informe import datos_informe
from apps.abonos.models import Abono
from apps.abonos.recibo import datos_recibo
from apps.abonos.serializers import (
    AbonoEscrituraSerializer,
    AbonoSerializer,
    AnularAbonoSerializer,
    HacerEfectivoSerializer,
    PeriodoInformeSerializer,
    UsoAbonosSerializer,
)
from apps.abonos.servicios import hacer_efectivo
from apps.comun.excepciones import Conflicto
from apps.comun.middleware import request_id_actual
from apps.comun.models import RegistroAuditoria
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
        return super().get_queryset().prefetch_related("detalles_uso__uso").order_by("-consecutivo")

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
        if abono.saldo != abono.valor:
            raise Conflicto("El abono ya se usó en parte; no se puede anular.")
        abono.saldo = 0
        datos = AnularAbonoSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        abono.estado = "anulado"
        abono.anulado_en = timezone.now()
        abono.anulado_por = _nombre_usuario(request)
        abono.motivo_anulacion = datos.validated_data["motivo"]
        return self._cerrar(request, abono, "anular", {"motivo": abono.motivo_anulacion})

    @extend_schema(
        summary="Hacer efectivo una RTM o un SOAT con los abonos del cliente",
        description="Valor general (de todos sus abonos, del más antiguo al más nuevo) o valor por moto.",
        request=HacerEfectivoSerializer,
        responses={201: UsoAbonosSerializer},
    )
    @action(detail=False, methods=["post"], url_path="hacer-efectivo")
    def hacer_efectivo(self, request: Request) -> Response:
        guardada = self._respuesta_guardada()
        if guardada is not None:
            return guardada
        self._exigir("abonos.usar_abono")
        entrada = HacerEfectivoSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        uso = hacer_efectivo(**datos, usuario=_nombre_usuario(request))
        auditar(request, "hacer_efectivo", uso, {"tipo": uso.tipo, "placa": uso.placa, "valor": uso.valor})
        respuesta = dict(UsoAbonosSerializer(uso).data)
        respuesta["saldo_cliente"] = sum(
            Abono.objects.filter(contacto_id=uso.contacto_id, estado="activo").values_list("saldo", flat=True)
        )
        return Response(respuesta, status=201)

    @extend_schema(summary="Datos del recibo imprimible", description="Queda registro en la auditoría (RN-12).")
    @action(detail=True, methods=["get"])
    def recibo(self, request: Request, consecutivo: str | None = None) -> Response:
        abono: Abono = self.get_object()
        auditar(request, "ver_recibo", abono)
        return Response(datos_recibo(abono))

    @extend_schema(
        summary="Informe de abonos del período (excepción a RN-12)",
        description="Resumen y detalle de abonos recibidos y usados, para imprimir. Solo administrador; auditado.",
        parameters=[PeriodoInformeSerializer],
    )
    @action(detail=False, methods=["get"])
    def informe(self, request: Request) -> Response:
        self._exigir("abonos.ver_informe_abonos")
        periodo = PeriodoInformeSerializer(data=request.query_params)
        periodo.is_valid(raise_exception=True)
        desde, hasta = periodo.validated_data["desde"], periodo.validated_data["hasta"]
        informe = datos_informe(desde, hasta)
        RegistroAuditoria.objects.create(
            usuario=getattr(request.user, "nip", ""),
            accion="ver_informe",
            modelo="abonos.Abono",
            objeto_id=f"{informe['desde']}_{informe['hasta']}",
            cambios={
                "desde": informe["desde"],
                "hasta": informe["hasta"],
                "abonos": len(informe["abonos"]),
                "usos": len(informe["usos"]),
            },
            request_id=request_id_actual.get(),
        )
        return Response(informe)
