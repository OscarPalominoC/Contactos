"""Todos los roles editan y anulan RTM y SOAT (pedido de la empresa, 2026-11-30)."""

from django.db import migrations

# Lo que se agrega sobre cuentas.0002_roles: ingeniero y técnico no los tenían.
AGREGADOS = {
    "ingeniero": ["change_soat"],
    "tecnico": ["change_revision", "change_soat"],
}


def _permisos(apps, codenames):  # type: ignore[no-untyped-def]
    return apps.get_model("auth", "Permission").objects.filter(
        content_type__app_label="revisiones", codename__in=codenames
    )


def asignar(apps, schema_editor):  # type: ignore[no-untyped-def]
    Group = apps.get_model("auth", "Group")
    for rol, codenames in AGREGADOS.items():
        grupo, _ = Group.objects.get_or_create(name=rol)
        grupo.permissions.add(*_permisos(apps, codenames))


def quitar(apps, schema_editor):  # type: ignore[no-untyped-def]
    Group = apps.get_model("auth", "Group")
    for rol, codenames in AGREGADOS.items():
        grupo = Group.objects.filter(name=rol).first()
        if grupo is not None:
            grupo.permissions.remove(*_permisos(apps, codenames))


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0005_permiso_informe_abonos")]

    operations = [migrations.RunPython(asignar, quitar)]
