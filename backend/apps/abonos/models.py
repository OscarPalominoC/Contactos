"""Abonos: ahorros del cliente para pagar una RTM o un SOAT. No se borran: se usan o se anulan.

Un recibo puede tener varias líneas (multiabono). Solo el administrador lo edita, y solo si no se ha usado.

Un abono se usa por partes: cada vez que el cliente hace efectivo una RTM o un SOAT queda un `UsoAbonos` con el
destino (para qué se usó) y un `DetalleUsoAbono` por cada recibo del que se tomó dinero. El `saldo` del abono baja
y, al llegar a cero, el abono pasa a «usado».
"""

from django.db import models

from apps.comun.models import Auditable
from config.validacion import EMPRESAS

SEDES = list(EMPRESAS.items())

TIPOS_ABONO = [("rtm", "Revisión técnico-mecánica"), ("soat", "SOAT")]
ESTADOS_ABONO = [("activo", "Activo"), ("usado", "Usado"), ("anulado", "Anulado")]
MODOS_USO = [("general", "Valor general"), ("por_moto", "Valor por moto")]


class ContadorRecibo(models.Model):
    """Una sola fila con el último consecutivo de recibo entregado (se bloquea al tomar el siguiente)."""

    ultimo = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "abonos_contador_recibo"
        verbose_name = "contador de recibos"
        verbose_name_plural = "contador de recibos"


class Abono(Auditable):
    # El número del recibo es la clave: lo ven el cliente, la auditoría y la URL (/abonos/<consecutivo>).
    consecutivo = models.PositiveIntegerField("consecutivo del recibo", primary_key=True)
    fecha = models.DateTimeField(db_index=True)
    tipo = models.CharField(max_length=10, choices=TIPOS_ABONO)
    moto = models.ForeignKey("vehiculos.Moto", on_delete=models.PROTECT, related_name="abonos")
    contacto = models.ForeignKey("contactos.Contacto", on_delete=models.PROTECT, related_name="abonos")
    # Copia fija de lo que sale en el recibo: si después cambia el contacto o la moto, el recibo no cambia.
    nombre_cliente = models.CharField(max_length=255)
    cedula = models.CharField(max_length=30)
    placa = models.CharField(max_length=6, db_index=True)
    tipo_vehiculo = models.CharField("tipo de vehículo", max_length=40, blank=True, default="")
    valor = models.PositiveIntegerField("valor (pesos)")
    valor_letras = models.CharField("valor en letras", max_length=255)
    # Lo que queda por usar: igual al valor al crearlo, baja con cada uso y es cero si está usado o anulado.
    saldo = models.PositiveIntegerField("saldo (pesos)", default=0)
    estado = models.CharField(max_length=10, choices=ESTADOS_ABONO, default="activo", db_index=True)
    # Sede donde se creó el recibo (EMPRESA del servidor): el recibo es el mismo para las dos sedes de CHECK LTDA.
    sede = models.CharField(max_length=20, choices=SEDES, default="check_motos", editable=False)
    usado_en = models.DateTimeField(null=True, blank=True)
    usado_por = models.CharField(max_length=255, blank=True, default="")
    observacion_uso = models.CharField(max_length=500, blank=True, default="")
    revision = models.ForeignKey(
        "revisiones.Revision", on_delete=models.PROTECT, null=True, blank=True, related_name="abonos"
    )
    soat = models.ForeignKey("revisiones.Soat", on_delete=models.PROTECT, null=True, blank=True, related_name="abonos")
    anulado_en = models.DateTimeField(null=True, blank=True)
    anulado_por = models.CharField(max_length=255, blank=True, default="")
    motivo_anulacion = models.CharField("motivo de anulación", max_length=500, blank=True, default="")

    class Meta:
        db_table = "abonos_abono"
        ordering = ["-consecutivo"]
        verbose_name = "abono"
        verbose_name_plural = "abonos"
        permissions = [
            ("anular_abono", "Puede anular abonos"),
            ("usar_abono", "Puede marcar abonos como usados"),
            ("ver_informe_abonos", "Puede ver e imprimir el informe de abonos"),
            ("ver_saldo_cliente", "Puede ver e imprimir el saldo de abonos de un cliente"),
        ]
        constraints = [
            models.CheckConstraint(condition=models.Q(valor__gt=0), name="abono_valor_positivo"),
            models.CheckConstraint(condition=models.Q(saldo__lte=models.F("valor")), name="abono_saldo_hasta_valor"),
        ]

    def __str__(self) -> str:
        return f"Recibo {self.consecutivo} ({self.placa})"

    @property
    def valor_usado(self) -> int:
        return 0 if self.estado == "anulado" else self.valor - self.saldo


class LineaAbono(models.Model):
    """Una línea del recibo (multiabono): tipo, moto y valor. Cada línea tiene su saldo.

    El abono guarda el total (`valor`, `saldo`) y, por compatibilidad, el tipo, la moto y la placa de la primera línea.
    """

    abono = models.ForeignKey(Abono, on_delete=models.PROTECT, related_name="lineas")
    tipo = models.CharField(max_length=10, choices=TIPOS_ABONO)
    moto = models.ForeignKey("vehiculos.Moto", on_delete=models.PROTECT, related_name="lineas_abono")
    placa = models.CharField(max_length=6, db_index=True)
    tipo_vehiculo = models.CharField("tipo de vehículo", max_length=40, blank=True, default="")
    valor = models.PositiveIntegerField("valor (pesos)")
    saldo = models.PositiveIntegerField("saldo (pesos)", default=0)

    class Meta:
        db_table = "abonos_linea"
        ordering = ["id"]
        verbose_name = "línea de abono"
        verbose_name_plural = "líneas de abono"
        default_permissions = ()
        constraints = [
            models.CheckConstraint(condition=models.Q(valor__gt=0), name="linea_abono_valor_positivo"),
            models.CheckConstraint(
                condition=models.Q(saldo__lte=models.F("valor")), name="linea_abono_saldo_hasta_valor"
            ),
        ]

    def __str__(self) -> str:
        return f"Recibo {self.abono_id}: {self.get_tipo_display()} de {self.placa}"


class UsoAbonos(Auditable):
    """El cliente hace efectivo una RTM o un SOAT con sus abonos (de cualquier moto y de cualquier tipo)."""

    fecha = models.DateTimeField(db_index=True)
    contacto = models.ForeignKey("contactos.Contacto", on_delete=models.PROTECT, related_name="usos_abonos")
    nombre_cliente = models.CharField(max_length=255)
    # Para qué se usó: el tipo de documento y la moto que se pagaron.
    tipo = models.CharField("usado para", max_length=10, choices=TIPOS_ABONO)
    moto = models.ForeignKey("vehiculos.Moto", on_delete=models.PROTECT, related_name="usos_abonos")
    placa = models.CharField(max_length=6, db_index=True)
    revision = models.ForeignKey(
        "revisiones.Revision", on_delete=models.PROTECT, null=True, blank=True, related_name="usos_abonos"
    )
    soat = models.ForeignKey(
        "revisiones.Soat", on_delete=models.PROTECT, null=True, blank=True, related_name="usos_abonos"
    )
    modo = models.CharField(max_length=10, choices=MODOS_USO)
    valor = models.PositiveIntegerField("valor (pesos)")
    observacion = models.CharField(max_length=500, blank=True, default="")
    usado_por = models.CharField(max_length=255, blank=True, default="")
    sede = models.CharField(max_length=20, choices=SEDES, default="check_motos", editable=False)

    class Meta:
        db_table = "abonos_uso"
        ordering = ["-fecha", "-id"]
        verbose_name = "uso de abonos"
        verbose_name_plural = "usos de abonos"
        default_permissions = ()
        constraints = [models.CheckConstraint(condition=models.Q(valor__gt=0), name="uso_abonos_valor_positivo")]

    def __str__(self) -> str:
        return f"Uso {self.pk} ({self.get_tipo_display()} de {self.placa})"


class DetalleUsoAbono(models.Model):
    """Cuánto se tomó de cada recibo en un uso y cuánto le quedó."""

    uso = models.ForeignKey(UsoAbonos, on_delete=models.PROTECT, related_name="detalles")
    abono = models.ForeignKey(Abono, on_delete=models.PROTECT, related_name="detalles_uso")
    linea = models.ForeignKey(LineaAbono, on_delete=models.PROTECT, related_name="detalles_uso", null=True)
    valor = models.PositiveIntegerField("valor (pesos)")
    saldo_despues = models.PositiveIntegerField("saldo de la línea después del uso")

    class Meta:
        db_table = "abonos_detalle_uso"
        ordering = ["id"]
        verbose_name = "detalle de uso de abono"
        verbose_name_plural = "detalles de uso de abonos"
        default_permissions = ()
        constraints = [models.CheckConstraint(condition=models.Q(valor__gt=0), name="detalle_uso_valor_positivo")]
