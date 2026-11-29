"""Datos mínimos para las pruebas de roles (solo en el stack aislado check-e2e, base vacía).

Se ejecuta con: docker compose -p check-e2e ... exec -T backend python manage.py shell < frontend/e2e/semilla.py
Las claves llegan por variables de entorno (las genera scripts/e2e-roles.sh en cada corrida).
"""

import os
from datetime import timedelta

from django.utils import timezone

from apps.contactos.models import Contacto
from apps.cuentas.models import Usuario
from apps.revisiones.models import Revision
from apps.vehiculos.models import Linea, Marca, Moto

hoy = timezone.localdate()

for nip, nombre, rol, variable in (
    (os.environ["E2E_ADMIN_NIP"], "ADMINISTRADORA DE PRUEBA", "administrador", "E2E_ADMIN_CLAVE"),
    (os.environ["E2E_USUARIO_NIP"], "OPERADOR DE PRUEBA", "usuario", "E2E_USUARIO_CLAVE"),
):
    usuario = Usuario.objects.create_user(nip, nombre, os.environ[variable], rol=rol)
    usuario.debe_cambiar_clave = False
    usuario.save(update_fields=["debe_cambiar_clave"])

honda = Marca.objects.create(codigo="HO", nombre="HONDA")
Linea.objects.create(linea="XR 190L", marca=honda)

SARLAFT = {
    "tipo_documento": "Cédula de ciudadanía",
    "lugar_nacimiento": "Colombia",
    "pais": "Colombia",
    "departamento": "Santander",
    "ciudad": "Barrancabermeja",
    "moneda_extranjera": "No",
    "declara_origen_fondos": "si",
    "declara_info_incompleta": "si",
}
completa = Contacto.objects.create(
    nip="1098765432", nombre="ANA MARIA ROJAS DIAZ", nombres="ANA MARIA", apellidos="ROJAS DIAZ",
    celular="3001234567", fecha_registro=timezone.now(), **SARLAFT,
)
antiguo = Contacto.objects.create(nip="1000000009", nombre="CLIENTE ANTIGUO", celular="3007654321")

moto = Moto.objects.create(placa="QWE45R", tipo_vehiculo="motocicleta", marca="HONDA", linea="XR 190L", contacto=completa)
moto_antigua = Moto.objects.create(placa="LEG12A", marca="HONDA", contacto=antiguo)

Revision.objects.create(certificado="RTM-E2E-1", moto=moto, fecha_certificado=hoy, fecha_venc_certificado=hoy + timedelta(days=365))
Revision.objects.create(certificado="RTM-E2E-2", moto=moto_antigua, fecha_certificado=hoy, fecha_venc_certificado=hoy + timedelta(days=365))
print("semilla lista")
