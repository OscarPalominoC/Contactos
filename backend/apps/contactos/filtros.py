"""Filtros de contactos.

`cumple_desde`/`cumple_hasta` buscan cumpleaños (día y mes, sin año) dentro de un rango de fechas,
incluso si el rango cruza el fin de año. Un rango de 365 días o más trae a todos los que tienen fecha.

`fiel_anos` (1 a 5) deja solo a los clientes fieles: los que, para alguna de sus motos, compraron en la
empresa una RTM o un SOAT en los últimos N años (sin contar documentos anulados ni duplicados).
"""

import re
from datetime import date
from typing import Any

import django_filters
from django.db.models import Exists, F, OuterRef, Q, QuerySet
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.contactos.models import ESTADOS_CONTACTO, MESES, Contacto
from apps.revisiones.models import ESTADOS_MANUALES, Revision, Soat
from apps.vehiculos.models import Moto
from apps.vehiculos.serializers import normalizar_placa

# Inicio de placa: al menos 3 caracteres, con letras (una búsqueda solo con números es por documento).
PATRON_PLACA = re.compile(r"(?=.*[A-Z])[A-Z0-9]{3,6}")

ANOS_FIDELIDAD = range(1, 6)


def hace_anos(hoy: date, anos: int) -> date:
    """La misma fecha N años atrás; el 29 de febrero pasa al 28 si ese año no es bisiesto."""
    try:
        return hoy.replace(year=hoy.year - anos)
    except ValueError:
        return hoy.replace(year=hoy.year - anos, day=28)


class FiltroContactos(django_filters.FilterSet):  # type: ignore[misc]
    estado = django_filters.ChoiceFilter(choices=ESTADOS_CONTACTO)
    mes_nac = django_filters.ChoiceFilter(choices=MESES)
    dia_nac = django_filters.NumberFilter()
    q = django_filters.CharFilter(method="buscar", help_text="Busca por documento, nombre o placa.")
    contactar_cumpleanos = django_filters.BooleanFilter()
    contactar_soat = django_filters.BooleanFilter()
    contactar_rtm = django_filters.BooleanFilter()
    cumple_desde = django_filters.DateFilter(
        method="sin_filtrar", help_text="Cumpleaños desde esta fecha (AAAA-MM-DD)."
    )
    cumple_hasta = django_filters.DateFilter(
        method="sin_filtrar", help_text="Cumpleaños hasta esta fecha (AAAA-MM-DD)."
    )
    fiel_anos = django_filters.TypedChoiceFilter(
        choices=[(n, str(n)) for n in ANOS_FIDELIDAD],
        coerce=int,
        method="filtrar_fieles",
        help_text="Solo clientes con RTM o SOAT comprado en la empresa en los últimos N años (1 a 5).",
    )

    class Meta:
        model = Contacto
        fields = [
            "estado",
            "mes_nac",
            "dia_nac",
            "q",
            "contactar_cumpleanos",
            "contactar_soat",
            "contactar_rtm",
            "cumple_desde",
            "cumple_hasta",
            "fiel_anos",
        ]

    def filtrar_fieles(self, queryset: QuerySet[Contacto], nombre: str, anos: int) -> QuerySet[Contacto]:
        if not anos:
            return queryset
        desde = hace_anos(timezone.localdate(), anos)
        rtm = Revision.objects.exclude(estado__in=ESTADOS_MANUALES).filter(
            moto__contacto_id=OuterRef("pk"), fecha_certificado__gte=desde
        )
        soat = Soat.objects.exclude(estado__in=ESTADOS_MANUALES).filter(
            moto__contacto_id=OuterRef("pk"), fecha_soat__gte=desde
        )
        # Exists y no JOIN: un cliente con muchas motos o compras aparece una sola vez.
        return queryset.filter(Exists(rtm) | Exists(soat))

    def sin_filtrar(self, queryset: QuerySet[Contacto], nombre: str, valor: Any) -> QuerySet[Contacto]:
        return queryset  # el rango se aplica completo en filter_queryset

    def filter_queryset(self, queryset: QuerySet[Contacto]) -> QuerySet[Contacto]:
        queryset = super().filter_queryset(queryset)
        desde: date | None = self.form.cleaned_data.get("cumple_desde")
        hasta: date | None = self.form.cleaned_data.get("cumple_hasta")
        if desde is None and hasta is None:
            return queryset
        inicio_rango: date = desde or hasta  # type: ignore[assignment]
        fin_rango: date = hasta or desde  # type: ignore[assignment]
        if inicio_rango > fin_rango:
            raise ValidationError({"cumple_desde": ["La fecha inicial no puede ser posterior a la final."]})
        con_fecha = queryset.filter(dia_nac__gte=1, mes_nac__gte=1)
        if (fin_rango - inicio_rango).days >= 365:
            return con_fecha
        # Clave MMDD: el 29 de febrero (229) cae entre el 28 (228) y el 1 de marzo (301) en años no bisiestos.
        clave = con_fecha.annotate(_mmdd=F("mes_nac") * 100 + F("dia_nac"))
        inicio = inicio_rango.month * 100 + inicio_rango.day
        fin = fin_rango.month * 100 + fin_rango.day
        if inicio <= fin:
            return clave.filter(_mmdd__gte=inicio, _mmdd__lte=fin)
        return clave.filter(Q(_mmdd__gte=inicio) | Q(_mmdd__lte=fin))

    def buscar(self, queryset: QuerySet[Contacto], nombre: str, valor: str) -> QuerySet[Contacto]:
        valor = valor.strip()
        if not valor:
            return queryset
        if valor.isdigit():
            return queryset.filter(nip__startswith=valor)
        coincide = Q(nombre__icontains=valor) | Q(nip__istartswith=valor)
        placa = normalizar_placa(valor)
        if PATRON_PLACA.fullmatch(placa):
            # Exists y no JOIN: un cliente con varias motos que coinciden aparece una sola vez.
            coincide |= Q(Exists(Moto.objects.filter(contacto_id=OuterRef("pk"), placa__startswith=placa)))
        return queryset.filter(coincide)
