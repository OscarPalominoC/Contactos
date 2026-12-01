"""Cada abono existente queda con una línea igual a él (tipo, moto, valor y saldo) y sus usos apuntan a esa línea."""

from django.db import migrations


def crear_lineas(apps, schema_editor):  # type: ignore[no-untyped-def]
    Abono = apps.get_model("abonos", "Abono")
    LineaAbono = apps.get_model("abonos", "LineaAbono")
    DetalleUsoAbono = apps.get_model("abonos", "DetalleUsoAbono")
    for abono in Abono.objects.filter(lineas__isnull=True).iterator():
        linea = LineaAbono.objects.create(
            abono=abono,
            tipo=abono.tipo,
            moto_id=abono.moto_id,
            placa=abono.placa,
            tipo_vehiculo=abono.tipo_vehiculo,
            valor=abono.valor,
            saldo=abono.saldo,
        )
        DetalleUsoAbono.objects.filter(abono=abono, linea__isnull=True).update(linea=linea)


def quitar_lineas(apps, schema_editor):  # type: ignore[no-untyped-def]
    apps.get_model("abonos", "DetalleUsoAbono").objects.update(linea=None)
    apps.get_model("abonos", "LineaAbono").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("abonos", "0005_lineas_y_saldo_cliente")]

    operations = [migrations.RunPython(crear_lineas, quitar_lineas)]
