"""Todos los roles pueden agregar líneas (2026-12-07). Administrador e ingeniero ya podían."""

from django.db import migrations

ROLES = ("tecnico", "usuario")


def _permiso(apps):  # type: ignore[no-untyped-def]
    return apps.get_model("auth", "Permission").objects.get(content_type__app_label="vehiculos", codename="add_linea")


def asignar(apps, schema_editor):  # type: ignore[no-untyped-def]
    for rol in ROLES:
        grupo, _ = apps.get_model("auth", "Group").objects.get_or_create(name=rol)
        grupo.permissions.add(_permiso(apps))


def quitar(apps, schema_editor):  # type: ignore[no-untyped-def]
    for grupo in apps.get_model("auth", "Group").objects.filter(name__in=ROLES):
        grupo.permissions.remove(_permiso(apps))


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0008_usuario_exporta_sarlaft")]

    operations = [migrations.RunPython(asignar, quitar)]
