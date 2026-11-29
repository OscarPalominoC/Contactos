"""Abonos: ahorros sueltos del cliente para pagar una RTM o un SOAT. No se editan ni se borran: se usan o se anulan."""

from django.db import models

from apps.comun.models import Auditable
from config.validacion import EMPRESAS

SEDES = list(EMPRESAS.items())

TIPOS_ABONO = [("rtm", "Revisión técnico-mecánica"), ("soat", "SOAT")]
ESTADOS_ABONO = [("activo", "Activo"), ("usado", "Usado"), ("anulado", "Anulado")]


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
        permissions = [("anular_abono", "Puede anular abonos"), ("usar_abono", "Puede marcar abonos como usados")]
        constraints = [models.CheckConstraint(condition=models.Q(valor__gt=0), name="abono_valor_positivo")]

    def __str__(self) -> str:
        return f"Recibo {self.consecutivo} ({self.placa})"
