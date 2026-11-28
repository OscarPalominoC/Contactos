"""Solo el administrador exporta la planilla SARLAFT (excepción acotada a RN-12, 2026-11-28)."""

from django.db import migrations


def asignar(apps, schema_editor):  # type: ignore[no-untyped-def]
    from django.contrib.auth.management import create_permissions

    config = apps.get_app_config("contactos")
    config.models_module = True
    create_permissions(config, apps=apps, verbosity=0)
    config.models_module = None
    permiso = apps.get_model("auth", "Permission").objects.get(
        content_type__app_label="contactos", codename="exportar_sarlaft"
    )
    grupo, _ = apps.get_model("auth", "Group").objects.get_or_create(name="administrador")
    grupo.permissions.add(permiso)


def quitar(apps, schema_editor):  # type: ignore[no-untyped-def]
    apps.get_model("auth", "Permission").objects.filter(
        content_type__app_label="contactos", codename="exportar_sarlaft"
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0003_permisos_abonos"), ("contactos", "0005_permiso_exportar_sarlaft")]

    operations = [migrations.RunPython(asignar, quitar)]
