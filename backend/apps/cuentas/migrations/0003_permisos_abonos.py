"""Permisos de abonos por rol: el administrador anula; el usuario operativo crea y marca el uso; los demás consultan."""

from django.db import migrations

PERMISOS = {
    "administrador": ["view_abono", "add_abono", "anular_abono", "usar_abono"],
    "usuario": ["view_abono", "add_abono", "usar_abono"],
    "ingeniero": ["view_abono"],
    "tecnico": ["view_abono"],
}


def asignar(apps, schema_editor):  # type: ignore[no-untyped-def]
    from django.contrib.auth.management import create_permissions

    config = apps.get_app_config("abonos")
    config.models_module = True
    create_permissions(config, apps=apps, verbosity=0)
    config.models_module = None
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    for rol, codigos in PERMISOS.items():
        grupo, _ = Group.objects.get_or_create(name=rol)
        grupo.permissions.add(*Permission.objects.filter(content_type__app_label="abonos", codename__in=codigos))


def quitar(apps, schema_editor):  # type: ignore[no-untyped-def]
    Permission = apps.get_model("auth", "Permission")
    for grupo in apps.get_model("auth", "Group").objects.filter(name__in=PERMISOS):
        grupo.permissions.remove(*Permission.objects.filter(content_type__app_label="abonos"))


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0002_roles"), ("abonos", "0002_contador_inicial")]

    operations = [migrations.RunPython(asignar, quitar)]
