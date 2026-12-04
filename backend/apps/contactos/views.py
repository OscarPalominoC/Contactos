"""Vistas de contactos y ficha 360."""

from datetime import date
from typing import Any

from django.db.models import F, Q
from django.http import HttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.request import Request
from rest_framework.response import Response

from apps.comun.middleware import request_id_actual
from apps.comun.models import RegistroAuditoria
from apps.comun.vistas import BaseViewSet
from apps.contactos.filtros import FiltroContactos
from apps.contactos.models import Contacto
from apps.contactos.sarlaft import LISTAS, OBLIGATORIOS, campos_faltantes, contactos_del_periodo, generar_planilla
from apps.contactos.serializers import ContactoEscrituraSerializer, ContactoSerializer

LIMITE_FICHA = 50
TIPO_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
MAXIMO_DIAS_SARLAFT = 366


class PeriodoSarlaftSerializer(serializers.Serializer):  # type: ignore[type-arg]
    desde = serializers.DateField(help_text="Primer día (AAAA-MM-DD).")
    hasta = serializers.DateField(help_text="Último día (AAAA-MM-DD).")

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        if datos["desde"] > datos["hasta"]:
            raise serializers.ValidationError({"desde": ["La fecha inicial no puede ser posterior a la final."]})
        if (datos["hasta"] - datos["desde"]).days >= MAXIMO_DIAS_SARLAFT:
            raise serializers.ValidationError({"hasta": ["El período no puede pasar de un año."]})
        return datos


@extend_schema(tags=["Contactos"])
class ContactoViewSet(BaseViewSet):
    """Clientes. No se borran: se inhabilitan."""

    queryset = Contacto.objects.all()
    serializer_class = ContactoSerializer
    serializer_escritura = ContactoEscrituraSerializer
    filterset_class = FiltroContactos
    lookup_field = "nip"
    lookup_value_regex = "[^/]+"
    campos_orden = ("nombre", "nip", "fecha_registro", "mes_nac", "dia_nac", "celular", "cumpleanos")
    alias_orden = {"cumpleanos": ("mes_nac", "dia_nac")}

    def get_queryset(self) -> Any:
        return super().get_queryset().order_by("nombre", "nip")

    def _periodo_sarlaft(self, request: Request) -> tuple[date, date]:
        if not request.user.has_perm("contactos.exportar_sarlaft"):
            raise PermissionDenied("Solo el administrador exporta el SARLAFT.")
        periodo = PeriodoSarlaftSerializer(data=request.query_params)
        periodo.is_valid(raise_exception=True)
        return periodo.validated_data["desde"], periodo.validated_data["hasta"]

    @extend_schema(
        summary="Revisión previa del SARLAFT",
        description="Personas de las RTM del período y las que tienen el SARLAFT incompleto (no se exportan).",
        parameters=[PeriodoSarlaftSerializer],
    )
    @action(detail=False, methods=["get"], url_path="sarlaft/revision")
    def sarlaft_revision(self, request: Request) -> Response:
        desde, hasta = self._periodo_sarlaft(request)
        personas = contactos_del_periodo(desde, hasta)
        incompletos = [
            {"nip": c.nip, "nombre": c.nombre, "faltantes": faltantes}
            for c in personas
            if (faltantes := campos_faltantes(c))
        ]
        return Response(
            {"total": len(personas), "completos": len(personas) - len(incompletos), "incompletos": incompletos}
        )

    @extend_schema(
        summary="Exportar la planilla SARLAFT (excepción a RN-12)",
        description=(
            "Plantilla oficial con las personas de las RTM del período y el SARLAFT completo. Queda en la auditoría."
        ),
        parameters=[PeriodoSarlaftSerializer],
    )
    @action(detail=False, methods=["get"], url_path="sarlaft/exportar")
    def sarlaft_exportar(self, request: Request) -> HttpResponse:
        desde, hasta = self._periodo_sarlaft(request)
        personas = contactos_del_periodo(desde, hasta)
        completos = [c for c in personas if not campos_faltantes(c)]
        excluidos = len(personas) - len(completos)
        RegistroAuditoria.objects.create(
            usuario=getattr(request.user, "nip", ""),
            accion="exportar",
            modelo="contactos.Sarlaft",
            objeto_id=f"{desde.isoformat()}_{hasta.isoformat()}",
            cambios={
                "desde": desde.isoformat(),
                "hasta": hasta.isoformat(),
                "filas": len(completos),
                "excluidos": excluidos,
            },
            request_id=request_id_actual.get(),
        )
        respuesta = HttpResponse(generar_planilla(completos), content_type=TIPO_XLSX)
        respuesta["Content-Disposition"] = (
            f'attachment; filename="SARLAFT_{desde.isoformat()}_{hasta.isoformat()}.xlsx"'
        )
        respuesta["X-Sarlaft-Excluidos"] = str(excluidos)
        respuesta["Cache-Control"] = "no-store"
        return respuesta

    @extend_schema(
        summary="Listas permitidas del SARLAFT", description="Valores de los selectores y campos obligatorios."
    )
    @action(detail=False, methods=["get"], url_path="sarlaft/opciones")
    def sarlaft_opciones(self, request: Request) -> Response:
        return Response(
            {**{campo: list(valores) for campo, valores in LISTAS.items()}, "obligatorios": list(OBLIGATORIOS)}
        )

    @extend_schema(
        summary="Ficha 360 del contacto", description="Datos del contacto con sus motos, RTM, SOAT y llamadas."
    )
    @action(detail=True, methods=["get"])
    def ficha(self, request: Request, nip: str | None = None) -> Response:
        from apps.abonos.models import Abono, UsoAbonos
        from apps.abonos.serializers import AbonoSerializer, UsoAbonosSerializer
        from apps.llamadas.models import LlamadaCumpleanos, LlamadaRtm, LlamadaSoat
        from apps.llamadas.serializers import LlamadaCumpleanosSerializer, LlamadaRtmSerializer, LlamadaSoatSerializer
        from apps.revisiones.models import Revision, Soat
        from apps.revisiones.serializers import RevisionSerializer, SoatSerializer
        from apps.vehiculos.models import Moto
        from apps.vehiculos.serializers import MotoSerializer

        contacto = self.get_object()
        # Todo en la ficha pertenece a este contacto: las relaciones se asignan en memoria (sin consultas extra).
        motos = list(Moto.objects.filter(contacto_id=contacto.nip).order_by("placa"))
        for moto in motos:
            moto.contacto = contacto
        por_placa = {m.placa: m for m in motos}
        placas = list(por_placa)

        def con_moto(filas: Any) -> list[Any]:
            lista = list(filas)
            for fila in lista:
                if fila.moto_id in por_placa:
                    fila.moto = por_placa[fila.moto_id]
            return lista

        llamadas_cumple = list(
            LlamadaCumpleanos.objects.filter(contacto_id=contacto.nip).order_by("-fecha")[:LIMITE_FICHA]
        )
        for llamada in llamadas_cumple:
            llamada.contacto = contacto
        return Response(
            {
                "contacto": ContactoSerializer(contacto).data,
                "motos": MotoSerializer(motos, many=True).data,
                "revisiones": RevisionSerializer(
                    # También las RTM de motos que ya vendió: quedaron a su nombre como quien las trajo.
                    con_moto(
                        Revision.objects.filter(Q(moto_id__in=placas) | Q(presentante_id=contacto.nip))
                        .select_related("moto__contacto")
                        .order_by(F("fecha_certificado").desc(nulls_last=True), "-fecha_revision")[:LIMITE_FICHA]
                    ),
                    many=True,
                ).data,
                "soats": SoatSerializer(
                    con_moto(Soat.objects.filter(moto_id__in=placas).order_by("-fecha_soat")[:LIMITE_FICHA]), many=True
                ).data,
                "llamadas_cumpleanos": LlamadaCumpleanosSerializer(llamadas_cumple, many=True).data,
                "llamadas_rtm": LlamadaRtmSerializer(
                    LlamadaRtm.objects.filter(moto_id__in=placas).order_by("-fecha")[:LIMITE_FICHA], many=True
                ).data,
                "abonos": AbonoSerializer(
                    Abono.objects.filter(contacto_id=contacto.nip)
                    .prefetch_related("lineas", "detalles_uso__uso")
                    .order_by("-consecutivo")[:LIMITE_FICHA],
                    many=True,
                ).data,
                "usos_abonos": UsoAbonosSerializer(
                    UsoAbonos.objects.filter(contacto_id=contacto.nip)
                    .prefetch_related("detalles__abono")
                    .order_by("-fecha", "-id")[:LIMITE_FICHA],
                    many=True,
                ).data,
                "llamadas_soat": LlamadaSoatSerializer(
                    LlamadaSoat.objects.filter(moto_id__in=placas).order_by("-fecha")[:LIMITE_FICHA], many=True
                ).data,
            }
        )
