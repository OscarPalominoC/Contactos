"""Serializers de abonos."""

from typing import Any

from django.conf import settings
from django.utils import timezone
from rest_framework import serializers

from apps.abonos.models import MODOS_USO, TIPOS_ABONO, Abono, DetalleUsoAbono, LineaAbono, UsoAbonos
from apps.abonos.servicios import siguiente_consecutivo
from apps.comun.letras import numero_a_letras
from apps.comun.serializers import EstrictoMixin
from apps.contactos.models import Contacto
from apps.revisiones.models import Revision, Soat
from apps.vehiculos.models import Moto
from apps.vehiculos.serializers import normalizar_placa

VALOR_MAXIMO = 999_999_999
MAXIMO_LINEAS = 10


def documento_de(uso: UsoAbonos) -> str:
    if uso.revision is not None:
        return uso.revision.certificado or ""
    return uso.soat_id or ""


class UsoDeAbonoSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    """Un uso visto desde el abono: cuánto se tomó de este recibo y para qué (tipo, moto y documento)."""

    uso = serializers.IntegerField(source="uso_id", read_only=True)
    fecha = serializers.DateTimeField(source="uso.fecha", read_only=True)
    tipo = serializers.CharField(source="uso.tipo", read_only=True)
    tipo_nombre = serializers.CharField(source="uso.get_tipo_display", read_only=True)
    placa = serializers.CharField(source="uso.placa", read_only=True)
    documento = serializers.SerializerMethodField()
    usado_por = serializers.CharField(source="uso.usado_por", read_only=True)

    class Meta:
        model = DetalleUsoAbono
        fields = ["uso", "fecha", "tipo", "tipo_nombre", "placa", "documento", "valor", "saldo_despues", "usado_por"]
        read_only_fields = fields

    def get_documento(self, detalle: DetalleUsoAbono) -> str:
        return documento_de(detalle.uso)


class LineaAbonoSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    tipo_nombre = serializers.CharField(source="get_tipo_display", read_only=True)

    class Meta:
        model = LineaAbono
        fields = ["id", "tipo", "tipo_nombre", "placa", "tipo_vehiculo", "valor", "saldo"]
        read_only_fields = fields


class AbonoSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    tipo_nombre = serializers.CharField(source="get_tipo_display", read_only=True)
    estado_nombre = serializers.CharField(source="get_estado_display", read_only=True)
    sede_nombre = serializers.CharField(source="get_sede_display", read_only=True)
    nip_contacto = serializers.CharField(source="contacto_id", read_only=True)
    revision = serializers.IntegerField(source="revision_id", read_only=True, allow_null=True)
    revision_certificado = serializers.CharField(
        source="revision.certificado", read_only=True, default=None, allow_null=True
    )
    soat = serializers.CharField(source="soat_id", read_only=True, allow_null=True)
    valor_usado = serializers.IntegerField(read_only=True)
    usos = UsoDeAbonoSerializer(source="detalles_uso", many=True, read_only=True)
    lineas = LineaAbonoSerializer(many=True, read_only=True)

    class Meta:
        model = Abono
        fields = [
            "lineas",
            "consecutivo",
            "fecha",
            "tipo",
            "tipo_nombre",
            "placa",
            "nip_contacto",
            "nombre_cliente",
            "cedula",
            "tipo_vehiculo",
            "valor",
            "valor_letras",
            "saldo",
            "valor_usado",
            "usos",
            "estado",
            "estado_nombre",
            "sede",
            "sede_nombre",
            "usado_en",
            "usado_por",
            "observacion_uso",
            "revision",
            "revision_certificado",
            "soat",
            "anulado_en",
            "anulado_por",
            "motivo_anulacion",
            "creado_en",
            "actualizado_en",
            "creado_por",
            "actualizado_por",
        ]
        read_only_fields = fields


def _moto(placa: str) -> Moto:
    moto = Moto.objects.filter(placa=normalizar_placa(placa)).first()
    if moto is None:
        raise serializers.ValidationError("No existe una moto con esa placa.")
    return moto


class LineaEntradaSerializer(EstrictoMixin, serializers.Serializer):  # type: ignore[type-arg]
    """Una línea del recibo: tipo, moto y valor."""

    tipo = serializers.ChoiceField(choices=TIPOS_ABONO)
    placa = serializers.CharField(max_length=10)
    valor = serializers.IntegerField(min_value=1, max_value=VALOR_MAXIMO)

    def validate_placa(self, valor: str) -> Moto:
        return _moto(valor)


def _validar_lineas(lineas: list[dict[str, Any]], contacto_id: str | None = None) -> list[dict[str, Any]]:
    """Todas las motos del recibo deben ser del mismo cliente (el del abono, si se está editando)."""
    if not lineas:
        raise serializers.ValidationError({"lineas": ["Agregue al menos una línea."]})
    if len(lineas) > MAXIMO_LINEAS:
        raise serializers.ValidationError({"lineas": [f"Un recibo tiene máximo {MAXIMO_LINEAS} líneas."]})
    sin_dueno = [linea["placa"].placa for linea in lineas if linea["placa"].contacto_id is None]
    if sin_dueno:
        raise serializers.ValidationError(
            {"lineas": [f"La moto {sin_dueno[0]} tiene Propietario por definir: asígnele el propietario primero."]}
        )
    duenos = {linea["placa"].contacto_id for linea in lineas}
    if len(duenos) > 1 or (contacto_id is not None and duenos != {contacto_id}):
        raise serializers.ValidationError({"lineas": ["Todas las motos del recibo deben ser del mismo cliente."]})
    if sum(linea["valor"] for linea in lineas) > VALOR_MAXIMO:
        raise serializers.ValidationError({"lineas": ["El total del recibo es demasiado grande."]})
    return lineas


def guardar_lineas(abono: Abono, lineas: list[dict[str, Any]]) -> None:
    """Deja el abono con esas líneas: total, letras, saldo y, por compatibilidad, tipo y moto de la primera línea."""
    total = sum(linea["valor"] for linea in lineas)
    primera: Moto = lineas[0]["placa"]
    abono.tipo = lineas[0]["tipo"]
    abono.moto = primera
    abono.placa = primera.placa
    abono.tipo_vehiculo = _tipo_vehiculo(primera)
    abono.valor = abono.saldo = total
    abono.valor_letras = numero_a_letras(total)
    abono.save()
    LineaAbono.objects.filter(abono=abono).delete()  # solo se reemplazan líneas sin usar (sin detalles de uso)
    LineaAbono.objects.bulk_create(
        LineaAbono(
            abono=abono,
            tipo=linea["tipo"],
            moto=linea["placa"],
            placa=linea["placa"].placa,
            tipo_vehiculo=_tipo_vehiculo(linea["placa"]),
            valor=linea["valor"],
            saldo=linea["valor"],
        )
        for linea in lineas
    )


def _tipo_vehiculo(moto: Moto) -> str:
    return moto.get_tipo_vehiculo_display() if moto.tipo_vehiculo else ""


def lineas_como_datos(abono: Abono) -> list[dict[str, Any]]:
    return [{"tipo": lin.tipo, "placa": lin.placa, "valor": lin.valor} for lin in abono.lineas.all()]


class AbonoEscrituraSerializer(EstrictoMixin, serializers.Serializer):  # type: ignore[type-arg]
    """Un recibo con una línea (`tipo`, `placa`, `valor`) o con varias (`lineas`, multiabono).

    Lo demás (fecha, consecutivo, letras, cliente) se llena solo.
    """

    tipo = serializers.ChoiceField(choices=TIPOS_ABONO, required=False)
    placa = serializers.CharField(max_length=10, write_only=True, required=False)
    valor = serializers.IntegerField(min_value=1, max_value=VALOR_MAXIMO, required=False)
    lineas = LineaEntradaSerializer(many=True, required=False, allow_empty=True)

    class Meta:
        model = Abono

    def validate_placa(self, valor: str) -> Moto:
        return _moto(valor)

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        sencillo = {"tipo", "placa", "valor"} & set(datos)
        if "lineas" in datos:
            if sencillo:
                raise serializers.ValidationError({"lineas": ["Envíe las líneas o el tipo, la placa y el valor."]})
            return {"lineas": _validar_lineas(datos["lineas"])}
        faltan = {"tipo", "placa", "valor"} - sencillo
        if faltan:
            raise serializers.ValidationError({campo: ["Este campo es obligatorio."] for campo in sorted(faltan)})
        return {"lineas": _validar_lineas([{"tipo": datos["tipo"], "placa": datos["placa"], "valor": datos["valor"]}])}

    def create(self, datos: dict[str, Any]) -> Abono:
        lineas: list[dict[str, Any]] = datos["lineas"]
        moto: Moto = lineas[0]["placa"]
        dueno = moto.contacto_id or ""  # _validar_lineas ya rechazó las motos con propietario por definir
        contacto = Contacto.objects.filter(nip=dueno).first()
        abono = Abono(
            consecutivo=siguiente_consecutivo(),
            fecha=timezone.now(),
            contacto_id=dueno,
            nombre_cliente=contacto.nombre if contacto else "",
            cedula=dueno,
            sede=settings.EMPRESA,
            **{k: v for k, v in datos.items() if k in {"creado_en", "actualizado_en", "creado_por", "actualizado_por"}},
        )
        guardar_lineas(abono, lineas)
        return abono


class EditarAbonoSerializer(EstrictoMixin, serializers.Serializer):  # type: ignore[type-arg]
    """El administrador corrige las líneas de un abono sin usar. El consecutivo, la fecha y el cliente no cambian."""

    lineas = LineaEntradaSerializer(many=True, allow_empty=True)

    def validate_lineas(self, lineas: list[dict[str, Any]]) -> list[dict[str, Any]]:
        contacto_id: str = self.context["abono"].contacto_id
        try:
            return _validar_lineas(lineas, contacto_id)
        except serializers.ValidationError as error:
            detalle: Any = error.detail
            raise serializers.ValidationError(detalle["lineas"]) from error


class AnularAbonoSerializer(EstrictoMixin, serializers.Serializer):  # type: ignore[type-arg]
    motivo = serializers.CharField(max_length=500, allow_blank=True)

    def validate_motivo(self, valor: str) -> str:
        if not valor.strip():
            raise serializers.ValidationError("Escriba el motivo de la anulación.")
        return valor.strip()


class DetalleUsoSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    """Un recibo tomado en el uso: cuánto se tomó y cuánto le quedó."""

    consecutivo = serializers.IntegerField(source="abono_id", read_only=True)
    placa = serializers.CharField(source="abono.placa", read_only=True)
    tipo_abono = serializers.CharField(source="abono.tipo", read_only=True)

    class Meta:
        model = DetalleUsoAbono
        fields = ["consecutivo", "placa", "tipo_abono", "valor", "saldo_despues"]
        read_only_fields = fields


class UsoAbonosSerializer(serializers.ModelSerializer):  # type: ignore[type-arg]
    tipo_nombre = serializers.CharField(source="get_tipo_display", read_only=True)
    modo_nombre = serializers.CharField(source="get_modo_display", read_only=True)
    nip_contacto = serializers.CharField(source="contacto_id", read_only=True)
    documento = serializers.SerializerMethodField()
    detalles = DetalleUsoSerializer(many=True, read_only=True)

    class Meta:
        model = UsoAbonos
        fields = [
            "id",
            "fecha",
            "nip_contacto",
            "nombre_cliente",
            "tipo",
            "tipo_nombre",
            "placa",
            "documento",
            "modo",
            "modo_nombre",
            "valor",
            "observacion",
            "usado_por",
            "sede",
            "detalles",
        ]
        read_only_fields = fields

    def get_documento(self, uso: UsoAbonos) -> str:
        return documento_de(uso)


class ValorPorMotoSerializer(EstrictoMixin, serializers.Serializer):  # type: ignore[type-arg]
    placa = serializers.CharField(max_length=10)
    valor = serializers.IntegerField(min_value=1, max_value=VALOR_MAXIMO)

    def validate_placa(self, valor: str) -> str:
        return normalizar_placa(valor)


class HacerEfectivoSerializer(EstrictoMixin, serializers.Serializer):  # type: ignore[type-arg]
    """Pagar una RTM o un SOAT con los abonos del cliente: un valor general o un valor por cada moto.

    Cualquier abono sirve para cualquier tipo; queda registrado para qué se usó (tipo, moto y documento).
    """

    contacto = serializers.CharField(max_length=30)
    tipo = serializers.ChoiceField(choices=TIPOS_ABONO)
    placa = serializers.CharField(max_length=10)
    documento = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    modo = serializers.ChoiceField(choices=MODOS_USO)
    valor = serializers.IntegerField(min_value=1, max_value=VALOR_MAXIMO, required=False)
    por_moto = ValorPorMotoSerializer(many=True, required=False)
    observacion = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")

    def validate_contacto(self, valor: str) -> Contacto:
        contacto = Contacto.objects.filter(nip=valor.strip()).first()
        if contacto is None:
            raise serializers.ValidationError("No existe ese contacto.")
        return contacto

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        contacto: Contacto = datos["contacto"]
        moto = Moto.objects.filter(placa=normalizar_placa(datos["placa"]), contacto_id=contacto.nip).first()
        if moto is None:
            raise serializers.ValidationError({"placa": ["Elija una moto de este cliente."]})
        datos["moto"] = moto
        del datos["placa"]
        if datos["modo"] == "general":
            if "valor" not in datos:
                raise serializers.ValidationError({"valor": ["Escriba el valor a usar."]})
            datos["por_moto"] = []
        else:
            datos["valor"] = None
            datos["por_moto"] = self._por_moto(contacto, datos.get("por_moto") or [])
        self._documento(datos, moto)
        return datos

    def _por_moto(self, contacto: Contacto, filas: list[dict[str, Any]]) -> list[dict[str, Any]]:
        placas = [f["placa"] for f in filas]
        if not filas:
            raise serializers.ValidationError({"por_moto": ["Escriba el valor a usar de al menos una moto."]})
        if len(set(placas)) != len(placas):
            raise serializers.ValidationError({"por_moto": ["Cada moto va una sola vez."]})
        propias = set(Moto.objects.filter(contacto_id=contacto.nip, placa__in=placas).values_list("placa", flat=True))
        if ajenas := [p for p in placas if p not in propias]:
            raise serializers.ValidationError({"por_moto": [f"La moto {ajenas[0]} no es de este cliente."]})
        return filas

    def _documento(self, datos: dict[str, Any], moto: Moto) -> None:
        documento = (datos.pop("documento", "") or "").strip().upper()
        datos["revision"] = datos["soat"] = None
        if not documento:
            return
        if datos["tipo"] == "rtm":
            datos["revision"] = Revision.objects.filter(certificado=documento, moto_id=moto.placa).first()
            if datos["revision"] is None:
                raise serializers.ValidationError({"documento": ["No hay una RTM con ese certificado para esa moto."]})
        else:
            datos["soat"] = Soat.objects.filter(soat=documento, moto_id=moto.placa).first()
            if datos["soat"] is None:
                raise serializers.ValidationError({"documento": ["No hay un SOAT con esa póliza para esa moto."]})


class PeriodoInformeSerializer(serializers.Serializer):  # type: ignore[type-arg]
    desde = serializers.DateField(help_text="Primer día (AAAA-MM-DD).")
    hasta = serializers.DateField(help_text="Último día (AAAA-MM-DD).")

    def validate(self, datos: dict[str, Any]) -> dict[str, Any]:
        if datos["desde"] > datos["hasta"]:
            raise serializers.ValidationError({"desde": ["La fecha inicial no puede ser posterior a la final."]})
        if (datos["hasta"] - datos["desde"]).days > 366:
            raise serializers.ValidationError({"hasta": ["El período no puede pasar de un año."]})
        return datos
