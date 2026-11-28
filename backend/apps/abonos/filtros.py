"""Filtros de abonos."""

import django_filters
from django.db.models import QuerySet

from apps.abonos.models import ESTADOS_ABONO, TIPOS_ABONO, Abono
from apps.vehiculos.serializers import normalizar_placa


class FiltroAbonos(django_filters.FilterSet):  # type: ignore[misc]
    placa = django_filters.CharFilter(method="por_placa")
    contacto = django_filters.CharFilter(field_name="contacto_id")
    estado = django_filters.ChoiceFilter(choices=ESTADOS_ABONO)
    tipo = django_filters.ChoiceFilter(choices=TIPOS_ABONO)

    class Meta:
        model = Abono
        fields = ["placa", "contacto", "estado", "tipo"]

    def por_placa(self, queryset: QuerySet[Abono], nombre: str, valor: str) -> QuerySet[Abono]:
        return queryset.filter(placa=normalizar_placa(valor))
