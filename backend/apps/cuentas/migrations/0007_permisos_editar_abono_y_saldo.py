"""El administrador edita abonos sin usar; administrador y usuario imprimen el saldo por cliente (2026-11-30).

El saldo por cliente es una excepción acotada a RN-12, aprobada por la empresa el 2026-11-30.
"""

from django.db import migrations

PERMISOS = {
    "administrador": ["change_abono", "ver_saldo_cliente"],
    "usuario": ["ver_saldo_cliente"],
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
    for rol, codigos in PERMISOS.items():
        grupo = apps.get_model("auth", "Group").objects.filter(name=rol).first()
        if grupo is not None:
            grupo.permissions.remove(*Permission.objects.filter(content_type__app_label="abonos", codename__in=codigos))


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0006_editar_rtm_soat_todos"), ("abonos", "0006_una_linea_por_abono")]

    operations = [migrations.RunPython(asignar, quitar)]
