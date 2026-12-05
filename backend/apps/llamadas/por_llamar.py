"""Llamadas por hacer, calculadas desde los vencimientos.

Las tablas de llamadas son una bitácora de lo ya llamado (casi todo «realizada»), así que la lista de
a quién llamar no puede salir de ellas: sale de las RTM y SOAT que vencen en el rango. Por cada placa
se toma su documento más reciente (sin anulados/duplicados, y de la RTM solo las aprobadas: una rechazada
no tiene vencimiento ni genera llamada); si la moto ya renovó, su vencimiento
nuevo queda fuera del rango y no se le llama. Se excluye lo que ya tiene una llamada «realizada» para
esa placa y fecha, y solo se incluyen titulares habilitados que autorizan el canal. Los intentos sin
éxito se muestran con su llamada, al final de la lista.

Si la RTM y el SOAT de una placa vencen el mismo día, la fila lo indica (`rtm_y_soat_mismo_dia`): es una
sola llamada al cliente, y al registrarla «realizada» en un canal queda también realizada en el otro
(ver `apps.llamadas.conjuntas`).
"""

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from django.db.models import (
    BooleanField,
    Case,
    Exists,
    ExpressionWrapper,
    F,
    IntegerField,
    OuterRef,
    Q,
    QuerySet,
    Subquery,
    Value,
    When,
)
from django.utils import timezone
from rest_framework import serializers

from apps.comun.excepciones import DatosInvalidos
from apps.llamadas.models import LlamadaRtm, LlamadaSoat
from apps.revisiones.models import ESTADOS_MANUALES, Revision, Soat
from apps.vehiculos.models import Moto

DIAS_POR_DEFECTO = 30


@dataclass(frozen=True)
class Canal:
    documento: type[Revision] | type[Soat]
    clave: str
    vencimiento: str
    llamada: type[LlamadaRtm] | type[LlamadaSoat]
    consentimiento: str
    nombre: str
    motivo: str
    condicion: Q = field(default_factory=Q)  # qué documentos cuentan para llamar (la RTM rechazada no)
    campo_moto: str = ""  # vencimiento escrito en la ficha de la moto (vale mientras no haya documentos)

    def documentos(self) -> QuerySet[Any]:
        """Documentos del canal que cuentan para llamar: sin anulados ni duplicados y que cumplan la condición."""
        documentos: QuerySet[Any] = self.documento.objects.exclude(estado__in=ESTADOS_MANUALES)
        return documentos.filter(self.condicion)


RTM = Canal(
    Revision,
    "id",
    "fecha_venc_certificado",
    LlamadaRtm,
    "contactar_rtm",
    "RTM",
    "rtmyg",
    Q(resultado="APROBADA"),
    "fecha_venc_rtmg",
)
SOAT = Canal(
    Soat, "soat", "fecha_venc_soat", LlamadaSoat, "contactar_soat", "SOAT", "soat", campo_moto="fecha_venc_soat"
)


def otro_canal(canal: Canal) -> Canal:
    return SOAT if canal == RTM else RTM


def vence_el_mismo_dia(canal: Canal, moto: Any, fecha: Any) -> QuerySet[Any]:
    """Documentos vigentes (sin anulados ni duplicados) del canal para esa placa que vencen en esa fecha."""
    return canal.documentos().filter(moto_id=moto, **{canal.vencimiento: fecha})


def hay_vencimiento(canal: Canal, placa: Any, fecha: Any) -> bool:
    """¿La placa tiene un vencimiento del canal ese día? Del documento vigente o, sin documentos, el de la moto."""
    if vence_el_mismo_dia(canal, placa, fecha).exists():
        return True
    return bool(
        Moto.objects.filter(pk=placa, **{canal.campo_moto: fecha})
        .exclude(Exists(canal.documentos().filter(moto_id=OuterRef("pk"))))
        .exists()
    )


def _mismo_dia_en_el_otro_canal(canal: Canal, placa: Any, fecha: Any) -> Any:
    """Expresión booleana: el otro canal vence ese día (documento vigente o fecha de la moto sin documentos)."""
    otro = otro_canal(canal)
    de_moto = Moto.objects.filter(pk=placa, **{otro.campo_moto: fecha}).exclude(
        Exists(otro.documentos().filter(moto_id=OuterRef("pk")))
    )
    return ExpressionWrapper(
        Exists(vence_el_mismo_dia(otro, placa, fecha)) | Exists(de_moto), output_field=BooleanField()
    )


def rango(parametros: Any) -> tuple[date, date]:
    """filter[desde]/filter[hasta] (AAAA-MM-DD); por defecto hoy a hoy + 30 días."""

    def leer(clave: str) -> date | None:
        texto = parametros.get(f"filter[{clave}]")
        if not texto:
            return None
        try:
            return date.fromisoformat(texto)
        except ValueError as error:
            raise DatosInvalidos(f"Fecha no válida en {clave}: use AAAA-MM-DD.") from error

    hoy = timezone.localdate()
    desde = leer("desde") or hoy
    hasta = leer("hasta") or max(desde, hoy) + timedelta(days=DIAS_POR_DEFECTO)
    if desde > hasta:
        raise DatosInvalidos("La fecha inicial no puede ser posterior a la final.")
    return desde, hasta


def por_llamar(canal: Canal, desde: date, hasta: date) -> list[Any]:
    """Pendientes del canal: los de sus documentos y los de motos sin documentos (fecha escrita en la ficha)."""
    filas = [*_pendientes_de_documentos(canal, desde, hasta), *_pendientes_de_motos(canal, desde, hasta)]
    filas.sort(key=lambda f: (f._intentada, f.fecha_objetivo, f.moto_id))
    return filas


def _pendientes_de_motos(canal: Canal, desde: date, hasta: date) -> QuerySet[Any]:
    """Motos sin documentos vigentes del canal cuya ficha trae un vencimiento en el rango (no crea RTM ni SOAT)."""
    campo = canal.campo_moto
    llamadas = canal.llamada.objects.filter(moto_id=OuterRef("placa"), fecha=OuterRef(campo))
    pendientes: QuerySet[Any] = (
        Moto.objects.filter(**{f"{campo}__range": (desde, hasta), "contacto__estado": "habilitado"})
        .filter(**{f"contacto__{canal.consentimiento}": True})
        .exclude(Exists(canal.documentos().filter(moto_id=OuterRef("placa"))))
        .exclude(Exists(llamadas.filter(estado="realizada")))
        .annotate(
            moto_id=F("placa"),
            fecha_objetivo=F(campo),
            propietario_nip=F("contacto_id"),
            propietario_nombre=F("contacto__nombre"),
            celular=F("contacto__celular"),
            telefono=F("contacto__telefono"),
            llamada_id=Subquery(llamadas.values("id")[:1]),
            llamada_estado=Subquery(llamadas.values("estado")[:1]),
            llamada_intentos=Subquery(llamadas.values("num_llamadas")[:1]),
            llamada_observacion=Subquery(llamadas.values("observacion")[:1]),
            rtm_y_soat_mismo_dia=_mismo_dia_en_el_otro_canal(canal, OuterRef("placa"), OuterRef(campo)),
            _intentada=Case(
                When(llamada_id__isnull=True, then=Value(0)), default=Value(1), output_field=IntegerField()
            ),
        )
    )
    return pendientes


def _pendientes_de_documentos(canal: Canal, desde: date, hasta: date) -> QuerySet[Any]:
    venc, clave = canal.vencimiento, canal.clave
    vigentes: Any = canal.documentos()
    posterior = vigentes.filter(moto_id=OuterRef("moto_id")).filter(
        Q(**{f"{venc}__gt": OuterRef(venc)}) | Q(**{venc: OuterRef(venc), f"{clave}__gt": OuterRef(clave)})
    )
    llamadas = canal.llamada.objects.filter(moto_id=OuterRef("moto_id"), fecha=OuterRef(venc))
    pendientes: QuerySet[Any] = (
        vigentes.filter(
            **{f"{venc}__range": (desde, hasta), "moto__contacto__estado": "habilitado"},
            **{f"moto__contacto__{canal.consentimiento}": True},
        )
        .exclude(Exists(posterior))
        .exclude(Exists(llamadas.filter(estado="realizada")))
        .annotate(
            fecha_objetivo=F(venc),
            propietario_nip=F("moto__contacto_id"),
            propietario_nombre=F("moto__contacto__nombre"),
            celular=F("moto__contacto__celular"),
            telefono=F("moto__contacto__telefono"),
            llamada_id=Subquery(llamadas.values("id")[:1]),
            llamada_estado=Subquery(llamadas.values("estado")[:1]),
            llamada_intentos=Subquery(llamadas.values("num_llamadas")[:1]),
            llamada_observacion=Subquery(llamadas.values("observacion")[:1]),
            rtm_y_soat_mismo_dia=_mismo_dia_en_el_otro_canal(canal, OuterRef("moto_id"), OuterRef(venc)),
            _intentada=Case(
                When(llamada_id__isnull=True, then=Value(0)), default=Value(1), output_field=IntegerField()
            ),
        )
        .order_by("_intentada", venc, "moto_id")
    )
    return pendientes


class PorLlamarSerializer(serializers.Serializer):  # type: ignore[type-arg]
    placa = serializers.CharField(source="moto_id")
    fecha = serializers.DateField(source="fecha_objetivo")
    propietario_nip = serializers.CharField()
    propietario_nombre = serializers.CharField()
    celular = serializers.CharField()
    telefono = serializers.CharField()
    llamada_id = serializers.CharField(allow_null=True)
    rtm_y_soat_mismo_dia = serializers.BooleanField(
        help_text="La RTM y el SOAT de la placa vencen el mismo día: una sola llamada para los dos."
    )
    estado = serializers.SerializerMethodField()
    num_llamadas = serializers.SerializerMethodField()
    observacion = serializers.SerializerMethodField()

    def get_estado(self, fila: Any) -> str:
        return str(fila.llamada_estado or "sin_llamar")

    def get_num_llamadas(self, fila: Any) -> int:
        return int(fila.llamada_intentos or 0)

    def get_observacion(self, fila: Any) -> str:
        return str(fila.llamada_observacion or "")


# --- Cumpleaños ------------------------------------------------------------------------------------------------
# Una llamada de cumpleaños «realizada» saca al contacto de pendientes si se hizo desde estos días antes del periodo
# hasta su final: así cuenta la llamada adelantada, pero no la del año pasado.
DIAS_ANTES_CUMPLEANOS = 30


def rango_cumpleanos(parametros: Any) -> tuple[date, date]:
    """filter[desde]/filter[hasta] del periodo de cumpleaños; por defecto, hoy."""
    hoy = timezone.localdate()
    if not parametros.get("filter[desde]") and not parametros.get("filter[hasta]"):
        return hoy, hoy
    desde = parametros.get("filter[desde]") or parametros.get("filter[hasta]")
    hasta = parametros.get("filter[hasta]") or desde
    return rango({"filter[desde]": desde, "filter[hasta]": hasta})


def cumpleanos_por_llamar(desde: date, hasta: date, fiel_anos: str | None = None) -> QuerySet[Any]:
    """Contactos habilitados que autorizan el canal y cumplen años en el periodo, sin llamada realizada.

    Los intentos sin éxito (no realizada, ocupada, sin éxito, sin estado) siguen pendientes, al final de la lista.
    """
    from apps.contactos.filtros import FiltroContactos
    from apps.contactos.models import Contacto
    from apps.llamadas.models import LlamadaCumpleanos

    datos = {
        "cumple_desde": desde.isoformat(),
        "cumple_hasta": hasta.isoformat(),
        "estado": "habilitado",
        "contactar_cumpleanos": "true",
    }
    if fiel_anos:
        datos["fiel_anos"] = fiel_anos
    filtro = FiltroContactos(data=datos, queryset=Contacto.objects.all())
    if not filtro.is_valid():
        raise serializers.ValidationError({campo: list(errores) for campo, errores in filtro.errors.items()})
    llamadas = LlamadaCumpleanos.objects.filter(
        contacto_id=OuterRef("pk"),
        fecha__date__range=(desde - timedelta(days=DIAS_ANTES_CUMPLEANOS), hasta),
    ).order_by("-fecha", "-id")
    inicio = desde.month * 100 + desde.day
    contactos: QuerySet[Any] = filtro.qs
    pendientes: QuerySet[Any] = (
        contactos.exclude(Exists(llamadas.filter(estado="realizada")))
        .annotate(
            llamada_id=Subquery(llamadas.values("id")[:1]),
            llamada_estado=Subquery(llamadas.values("estado")[:1]),
            llamada_intentos=Subquery(llamadas.values("num_llamadas")[:1]),
            llamada_observacion=Subquery(llamadas.values("observacion")[:1]),
            _intentada=Case(
                When(llamada_id__isnull=True, then=Value(0)), default=Value(1), output_field=IntegerField()
            ),
            _dia_del_ano=F("mes_nac") * 100 + F("dia_nac"),
            # Un periodo que cruza el año (28 de diciembre a 3 de enero) ordena diciembre antes que enero.
            _vuelta=Case(When(_dia_del_ano__lt=inicio, then=Value(1)), default=Value(0), output_field=IntegerField()),
        )
        .order_by("_intentada", "_vuelta", "_dia_del_ano", "nombre", "nip")
    )
    return pendientes


class EstadoLlamadaMixin(serializers.Serializer):  # type: ignore[type-arg]
    estado = serializers.SerializerMethodField()
    num_llamadas = serializers.SerializerMethodField()
    observacion = serializers.SerializerMethodField()

    def get_estado(self, fila: Any) -> str:
        return str(fila.llamada_estado or "sin_llamar")

    def get_num_llamadas(self, fila: Any) -> int:
        return int(fila.llamada_intentos or 0)

    def get_observacion(self, fila: Any) -> str:
        return str(fila.llamada_observacion or "")


class CumpleanosPorLlamarSerializer(EstadoLlamadaMixin):
    nip = serializers.CharField()
    nombre = serializers.CharField()
    celular = serializers.CharField()
    telefono = serializers.CharField()
    dia_nac = serializers.IntegerField()
    mes_nac = serializers.IntegerField()
    llamada_id = serializers.IntegerField(allow_null=True)
