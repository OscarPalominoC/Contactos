"""La RTM gana `resultado` (aprobada o rechazada) y `fecha_revision` (día de la primera visita).

Las RTM existentes quedan aprobadas y su `fecha_revision` es la del certificado o, si no la tienen, el día de
su registro (hora de Colombia). Las fechas basura del legado se copian tal cual. La reversa solo quita las columnas.
"""

from typing import Any

from django.db import migrations, models
from django.db.models import F
from django.db.models.functions import TruncDate


def llenar_fecha_revision(apps: Any, schema_editor: Any) -> None:
    Revision = apps.get_model("revisiones", "Revision")
    Revision.objects.filter(fecha_revision__isnull=True, fecha_certificado__isnull=False).update(
        fecha_revision=F("fecha_certificado")
    )
    Revision.objects.filter(
        fecha_revision__isnull=True, fecha_certificado__isnull=True, fecha_registro__isnull=False
    ).update(fecha_revision=TruncDate("fecha_registro"))


class Migration(migrations.Migration):
    dependencies = [
        ("contactos", "0006_contacto_observaciones"),
        ("revisiones", "0003_rtm_llave_id"),
        ("vehiculos", "0004_tipo_automovil"),
    ]

    operations = [
        migrations.AddField(
            model_name="revision",
            name="fecha_revision",
            field=models.DateField(
                blank=True,
                db_index=True,
                help_text="Día de la primera visita de la moto a la revisión.",
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="revision",
            name="resultado",
            field=models.CharField(
                choices=[("APROBADA", "Aprobada"), ("RECHAZADA", "Rechazada")],
                db_index=True,
                default="APROBADA",
                max_length=10,
            ),
        ),
        migrations.RunPython(llenar_fecha_revision, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="revision",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ("resultado", "APROBADA"),
                    models.Q(
                        ("certificado__isnull", True),
                        ("fecha_certificado__isnull", True),
                        ("fecha_revision__isnull", False),
                        ("fecha_venc_certificado__isnull", True),
                    ),
                    _connector="OR",
                ),
                name="revision_rechazada_sin_certificado",
            ),
        ),
    ]
