"""El rol usuario también revisa y exporta el SARLAFT, para cuando el administrador no esté (2026-11-30).

Amplía la excepción a RN-12 de la planilla SARLAFT (antes solo administrador); cada exportación sigue auditada.
"""

from django.db import migrations


def _permiso(apps):  # type: ignore[no-untyped-def]
    return apps.get_model("auth", "Permission").objects.get(
        content_type__app_label="contactos", codename="exportar_sarlaft"
    )


def asignar(apps, schema_editor):  # type: ignore[no-untyped-def]
    grupo, _ = apps.get_model("auth", "Group").objects.get_or_create(name="usuario")
    grupo.permissions.add(_permiso(apps))


def quitar(apps, schema_editor):  # type: ignore[no-untyped-def]
    grupo = apps.get_model("auth", "Group").objects.filter(name="usuario").first()
    if grupo is not None:
        grupo.permissions.remove(_permiso(apps))


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0007_permisos_editar_abono_y_saldo"), ("cuentas", "0004_permiso_exportar_sarlaft")]

    operations = [migrations.RunPython(asignar, quitar)]
