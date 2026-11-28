"""El consecutivo de los recibos de abono empieza en 1 (decisión de la empresa, 2026-11-28)."""

from django.db import migrations


def crear_contador(apps, schema_editor):  # type: ignore[no-untyped-def]
    apps.get_model("abonos", "ContadorRecibo").objects.get_or_create(pk=1, defaults={"ultimo": 0})


class Migration(migrations.Migration):
    dependencies = [("abonos", "0001_initial")]

    operations = [migrations.RunPython(crear_contador, migrations.RunPython.noop)]
