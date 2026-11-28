# Persistencia, Transacciones y Control de Concurrencia (Python)

Este documento detalla las prácticas obligatorias para la capa de persistencia en PostgreSQL mediante SQLAlchemy (FastAPI) y Django ORM, previniendo condiciones de carrera, bloqueos y cuellos de botella de rendimiento como el problema N+1.

---

## 1. Transacciones Atómicas Obligatorias

Toda operación de negocio que implique más de una escritura en la base de datos **DEBE** ejecutarse dentro de un bloque transaccional atómico. Si una operación falla, la transacción debe revertirse completamente (*rollback*).

### En Django
```python
from django.db import transaction

with transaction.atomic():
    solicitud = Solicitud.objects.create(...)
    HistorialAuditoria.objects.create(solicitud=solicitud, accion="CREACION")
    # Si HistorialAuditoria falla, la Solicitud no queda persistida
```

### En FastAPI con SQLAlchemy 2.0 (Async)
```python
from sqlalchemy.ext.asyncio import AsyncSession

async def crear_solicitud_con_auditoria(session: AsyncSession, datos: dict) -> Solicitud:
    async with session.begin():  # Inicia transacción atómica automática
        solicitud = Solicitud(**datos)
        session.add(solicitud)
        await session.flush()  # Obtiene el ID generado sin comprometer la transacción

        auditoria = Bitacora(entidad_id=solicitud.id, accion="CREAR")
        session.add(auditoria)
        # Al salir del bloque async with, se ejecuta commit() o rollback() si hay excepción
    return solicitud
```

---

## 2. Prevención de Condiciones de Carrera (TOCTOU / Race Conditions)

Cuando múltiples peticiones concurrentes intentan modificar un mismo saldo, stock o estado, el patrón *Check-Then-Act* sin bloqueo causa inconsistencias críticas.

### Bloqueo Pesimista (`SELECT FOR UPDATE`)
Se debe bloquear la fila correspondiente durante la transacción:

#### Django ORM
```python
with transaction.atomic():
    cuenta = Cuenta.objects.select_for_update().get(id=cuenta_id)
    if cuenta.saldo < monto:
        raise SaldoInsuficienteError()
    cuenta.saldo -= monto
    cuenta.save()
```

#### SQLAlchemy 2.0
```python
stmt = (
    select(Cuenta)
    .where(Cuenta.id == cuenta_id)
    .with_for_update()  # Emite SELECT ... FOR UPDATE en PostgreSQL
)
resultado = await session.execute(stmt)
cuenta = resultado.scalar_one()

if cuenta.saldo < monto:
    raise SaldoInsuficienteError()
cuenta.saldo -= monto
```

### Bloqueo Optimista (Control por Versión)
Para operaciones con baja contención donde no se desea mantener bloqueos de fila, se utiliza un campo incremental `version_id`:
```sql
UPDATE cuentas 
SET saldo = saldo - 50, version_id = version_id + 1 
WHERE id = :id AND version_id = :version_actual;
```
Si el número de filas afectadas es 0, significa que otra transacción modificó el registro; la aplicación debe lanzar un error de concurrencia (`409 Conflict`) o reintentar.

---

## 3. Erradicación del Problema N+1

El problema N+1 degrada drásticamente la latencia al ejecutar una consulta para el recurso principal y N consultas adicionales para cada relación en un bucle.

### Estrategias en Django ORM
- `select_related()`: Para relaciones 1:1 y ForeignKey (genera un `JOIN` SQL).
- `prefetch_related()`: Para relaciones Many-to-Many o Reverse ForeignKey (genera 2 consultas eficientes y vincula en memoria Python).

```python
# ❌ INCORRECTO: N+1 consultas
usuarios = Usuario.objects.all()
for u in usuarios:
    print(u.perfil.telefono)  # Una consulta por cada usuario

# ✅ CORRECTO: 1 sola consulta con JOIN
usuarios = Usuario.objects.select_related("perfil").all()
```

### Estrategias en SQLAlchemy 2.0
- `joinedload()`: Genera un `LEFT OUTER JOIN`. Ideal para 1:1 o Many-to-One.
- `selectinload()`: Genera una segunda consulta con `WHERE id IN (...)`. Ideal para colecciones One-to-Many y colecciones grandes.

```python
from sqlalchemy.orm import selectinload, joinedload

# Carga anticipada de la relación perfil y roles
stmt = (
    select(Usuario)
    .options(
        joinedload(Usuario.perfil),
        selectinload(Usuario.roles),
    )
)
usuarios = (await session.execute(stmt)).scalars().all()
```

---

## 4. Gestión de Migraciones de Base de Datos

1. **Inmutabilidad de Migraciones:**
   - Jamás modificar un archivo de migración que ya haya sido aplicado o fusionado en ramas compartidas (`develop` o `main`).
   - Crear siempre una nueva migración secuencial y reversible.
2. **Migraciones sin Tiempo de Inactividad (*Zero-Downtime*):**
   - Para renombrar o eliminar columnas:
     1. Paso 1: Agregar la nueva columna como nullable.
     2. Paso 2: Desplegar backend que escribe en ambas columnas y lee de la nueva.
     3. Paso 3: Migrar datos históricos de la vieja a la nueva columna.
     4. Paso 4: Desplegar backend que solo interactúa con la nueva columna.
     5. Paso 5: Eliminar la columna vieja mediante migración posterior.

