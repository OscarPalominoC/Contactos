---
persona: oscar
ia: Claude Code (Claude Opus 5.5)
actualizado: 2026-11-16 18:05
zona_horaria: America/Bogota
---
# Manual de administración — Check Contactos

## Django Admin

- **URL:** `http://127.0.0.1:8000/<ADMIN_URL>` (el valor de `ADMIN_URL` está en `backend/.env`). La ruta `/admin/` no existe a propósito.
- **Acceso:** solo usuarios con rol `administrador` (`is_staff`). El ingreso usa la misma clave y el mismo bloqueo por intentos fallidos que la aplicación.
- **Funciones:**
  - Ver y editar contactos, motos, RTM, SOAT, llamadas y catálogos, con búsqueda, filtros y navegación por fecha.
  - En **Usuarios**, la acción **Reiniciar clave temporal** muestra la clave nueva una sola vez y obliga a cambiarla. Reiniciar también levanta el bloqueo de axes.
  - **Común → Registros de auditoría:** quién creó, editó o anuló qué, y cuándo (solo lectura).
  - **Común → Rechazos de importación:** las filas del legado que no se pudieron cargar, con el motivo.
  - **Cuentas → Ingresos:** los ingresos exitosos y fallidos, más los 38 749 heredados de `entrada_sistema`.
  - **Axes:** intentos y bloqueos de acceso.

## Roles (propuesta pendiente de confirmar con la empresa)

| Recurso | administrador | ingeniero | técnico | usuario |
|---|---|---|---|---|
| Contactos | CRUD | Ver | Ver | Ver, crear y editar |
| Motos | CRUD | Ver y editar | Ver | Ver, crear y editar |
| Marcas y líneas | CRUD | CRUD | Ver | Ver |
| Revisiones RTM | CRUD y anular | Ver, crear y editar | Ver y crear | Ver, crear y editar |
| SOAT | CRUD y anular | Ver | Ver | Ver, crear y editar |
| Llamadas | CRUD | Ver | Ver | Ver, crear y editar |
| Abonos | Ver, crear, hacer efectivo y anular | Ver | Ver | Ver, crear y hacer efectivo |
| Informe de abonos | Sí | No | No | No |
| Exportar SARLAFT | Sí | No | No | No |
| Usuarios y Admin | Sí | No | No | No |

La matriz se carga con la migración `cuentas/0002_roles.py`; los permisos de abonos con `cuentas/0003_permisos_abonos.py` el de SARLAFT con `cuentas/0004_permiso_exportar_sarlaft.py` y el del informe de abonos con `cuentas/0005_permiso_informe_abonos.py`. Los abonos no se editan ni se borran (ni en el Admin, donde son solo de consulta). El consecutivo de los recibos empieza en 1 y no deja huecos. El recibo es el mismo para las dos sedes de CHECK LTDA.; cada abono guarda la sede donde se creó (`EMPRESA` del servidor) y el recibo la muestra. Los abonos se usan por partes: cada **Hacer efectivo** (`POST /api/v1/abonos/hacer-efectivo`) guarda para qué se usó (RTM o SOAT, moto y documento) y de qué recibos salió el dinero, y baja el **saldo** de cada abono (migración `abonos/0004_saldo_y_usos.py`; los abonos activos de antes quedan con todo su valor como saldo). Un abono con usos no se anula. El informe de abonos (`GET /api/v1/abonos/informe?desde=&hasta=`, máximo un año) queda en la auditoría con la acción `ver_informe`. Para cambiarla, cree una migración nueva; no edite una migración ya aplicada.

## SARLAFT

- **Cómo se llena en producción:** el SARLAFT es nuevo para la empresa, así que **no se importa de golpe** en el servidor de entrega. Se toma poco a poco: al registrar cada RTM se piden los datos de quien trae la moto (el propietario o el presentante). La importación de abajo existe solo para el ambiente de pruebas.
- **Importación de una planilla diligenciada** (solo pruebas; por defecto solo simula y escribe el informe en `logs/importacion-sarlaft-<fecha>.md`):

  ```bash
  docker compose run --rm -v "<ruta>/Planilla.xlsx:/data/planilla.xlsx:ro" backend python manage.py importar_sarlaft /data/planilla.xlsx
  docker compose run --rm -v "<ruta>/Planilla.xlsx:/data/planilla.xlsx:ro" backend python manage.py importar_sarlaft /data/planilla.xlsx --aplicar
  ```

  Un contacto que ya existe solo se completa (nunca se sobrescribe un dato que ya tenga); uno nuevo se crea. Las filas sin documento o con valores fuera de las listas quedan en **Rechazos de importación** (tabla `sarlaft`). Repetirla no cambia el resultado. En Git Bash use `MSYS_NO_PATHCONV=1` y la ruta como `F:/...`.
- **Exportación:** menú **SARLAFT** de la aplicación. Toma las RTM del período (por fecha del certificado; no cuentan anuladas ni duplicadas). Por cada RTM va la persona que trajo la moto (el presentante si se registró, si no el propietario), una sola vez. Cada descarga queda en la auditoría con el período, las filas y los excluidos. La fecha de nacimiento va como fecha de Excel (no como texto), con formato `dd/mm/aaaa`.
- **Plantilla:** `backend/apps/contactos/plantillas/sarlaft.xlsx` (sin datos de clientes). Si la entidad cambia el formato, regenérela con `python scripts/generar_plantilla_sarlaft.py "<planilla nueva>.xlsx"` y actualice `apps/contactos/sarlaft_listas.py` desde la hoja `_Listas`.

## Importación del legado

```bash
cd backend
.venv/Scripts/python.exe manage.py importar_legado ../CONTACTOS_recuperado_2026-11-07.sql
```

Resultado de la carga del 2026-11-14 (detalle en `logs/importacion-2026-11-14-1655.md`):

| Tabla legada | Origen | Insertadas | Rechazadas | Claves repetidas |
|---|---|---|---|---|
| contacto | 54 084 | 54 084 | 0 | 0 |
| moto | 62 774 | 62 771 | 0 | 3 |
| marca / linea | 544 / 8 757 | 544 / 8 752 | 0 | 0 / 5 |
| revision | 132 677 | 132 675 | 0 | 2 |
| soat1 | 134 951 | 134 950 | 0 | 1 |
| bitacora_llamadas | 220 992 | 220 992 | 0 | 0 |
| bitacora_llamadas_rtmyg | 122 388 | 122 278 | 110 (fecha `0000-00-00`) | 0 |
| bitacora_llamadas_soat | 120 268 | 120 226 | 42 (fecha `0000-00-00`) | 0 |
| entrada_sistema | 38 749 | 38 749 | 0 | 0 |

En todas las tablas, insertadas + rechazadas + repetidas = origen; ninguna fila se perdió. Las rechazadas y repetidas quedan en **Rechazos de importación**.

Huérfanos que se conservaron (la empresa decide qué hacer con ellos):

| Caso | Cantidad |
|---|---|
| Motos sin contacto | 3 642 |
| Llamadas de cumpleaños sin contacto | 519 |
| Revisiones con placa sin moto | 18 |
| SOAT con placa sin moto | 28 |
| Llamadas RTM con placa sin moto | 31 |
| Llamadas SOAT con placa sin moto | 23 |

## Restaurar un respaldo

Desde **Tablero → Cargar respaldo** (solo un administrador, y solo desde el equipo servidor) o con `manage.py restaurar_base_datos --origen <ruta.sql>`.

**Antes de cargar cualquier respaldo, pregunte de dónde viene:** del **software antiguo** (el sistema anterior, un volcado SQL de MySQL de alrededor de 2009) o del **software actual** (Check Contactos, PostgreSQL). Son formatos y procesos distintos; cargar uno creyendo que es el otro puede dañar los datos. Confirme que el tipo que muestra el análisis (paso 1) coincide con lo que le dijeron; si no coincide, no continúe.

1. **Análisis previo.** Antes de tocar nada, el archivo se analiza y el diálogo muestra el tipo (PostgreSQL o volcado MySQL legado), las tablas que se importarán, las que no, y la cantidad de cuentas. Un archivo incompleto (sin la marca final, por ejemplo una subida cortada o un disco lleno) se bloquea con el motivo «incompleto» y no se modifica la base.
2. **Respaldo previo automático.** Si el análisis es válido, se crea un respaldo de la base actual en la carpeta de respaldos configurada. Si no se puede crear, la restauración se cancela y la base no cambia.
3. **Importación todo o nada.** El volcado MySQL se importa en una sola transacción: si algo falla, la base queda exactamente como estaba. El progreso se muestra por tabla (1/10 … 10/10) y, en las demás etapas, con un texto («Analizando archivo…», «Creando respaldo previo…»). Si un archivo corrupto falla a mitad de la importación, la base queda intacta y el error indica la tabla con datos ilegibles. El respaldo previo nunca borra, al depurar los antiguos, el archivo que se está restaurando.
4. **Qué se importa.** Las 10 tablas de Check Contactos (contacto, moto, marca, línea, revisión, SOAT, llamadas y entrada al sistema) y las cuentas de usuario. Las demás tablas del sistema anterior (51 en el volcado del 2026-11-07) **no se importan**; el diálogo lo advierte.
5. **Depuración del catálogo de marcas y líneas** (solo al restaurar el legado completo). Las marcas con el mismo nombre se unen en una sola (queda la que tiene más líneas y las demás le pasan las suyas), y las motos que guardaban el código de la marca pasan a tener el nombre. Las líneas de relleno del legado («SIN LINEA», «LINEA NO IDENTIFICADA») se quitan y sus motos quedan «Sin línea». Después se eliminan las líneas que no usa ninguna moto con RTM, SOAT o cliente; la línea guardada bajo una marca que ninguna de sus motos tiene pasa a la marca que más usan sus motos, y se eliminan las marcas que no usa ninguna moto con RTM o SOAT (salvo que les quede una línea en uso). Las motos nunca se borran. Todo lo hace la restauración sola, sin pasos manuales. Con el volcado del 2026-11-07: 544 → 148 marcas (26 duplicadas unidas, entre ellas HONDA) y 8.752 → 1.649 líneas; 3.047 motos quedan «Sin línea» y 11 líneas pasan a la marca de sus motos. Las motos cuya marca no está en el catálogo (26 con RTM o SOAT, por errores de digitación como «PEUGEO» o «VOLKSWAGWEN») conservan su texto y se corrigen al editarlas. Los conteos quedan en el informe, en «Normalizaciones».
6. **Cuentas importadas.** Se crean con la clave `CLAVE_TEMPORAL_INICIAL` y el cambio de clave es obligatorio en el primer ingreso. La columna de claves del legado nunca se lee. **Las cuentas que ya existen no se tocan** (ni su clave ni su rol), de modo que quien restaura conserva su sesión. **Las cuentas con rol administrador se crean inactivas**: el análisis lo advierte y un administrador actual debe activarlas desde **Usuarios** (active solo las que correspondan a personas reales; las de prueba, como `01` o `5000`, déjelas inactivas). **Si `CLAVE_TEMPORAL_INICIAL` es el valor por defecto público del código**, las cuentas se importan igual, pero el análisis lo advierte y el informe pide cambiarla: quien conozca ese valor podría entrar a una cuenta importada que aún no haya cambiado su clave. Defina una clave propia en `backend/.env` antes de restaurar. Si la variable está vacía, no se importa ninguna cuenta. Con `--sin-usuarios` no se importan cuentas.
7. **Informe.** Queda en `logs/importacion-AAAA-MM-DD-HHMM.md`. Cada tabla debe cuadrar: insertadas + rechazadas + repetidas + omitidas = origen. Las filas rechazadas quedan en **Rechazos de importación**. Si alguna tabla no cuadra, la importación se revierte completa y el informe se escribe igual, encabezado con «IMPORTACIÓN REVERTIDA», para ubicar la tabla con problemas.

## Variables de entorno (`backend/.env` y frontend)

| Variable | Qué hace | Valor por defecto |
|---|---|---|
| `CLAVE_TEMPORAL_INICIAL` | Clave de las cuentas importadas del legado. **Defina la suya**: el código trae un valor por defecto público; si se mantiene, el análisis y el informe de importación lo advierten. | Tiene un valor por defecto público en el código: reemplácelo definiendo el suyo en `backend/.env` (`CLAVE_TEMPORAL_INICIAL=<defina una clave propia>`). |
| `SESION_DIAS` | Días de duración de la sesión; se renueva con el uso. | 30 |
| `VITE_INACTIVIDAD_MINUTOS` | Frontend. Minutos de inactividad tras los cuales se cierra la sesión. | Sin definir: no se cierra por inactividad |

## Cuentas y claves

- **Origen de las cuentas:** se crearon con `crear_cuentas_temporales`. La columna `clave` del legado nunca se leyó.
- **Entrega de claves:** `CREDENCIALES_TEMPORALES.md` se entrega en persona. Destrúyalo cuando todos hayan cambiado su clave. En la pantalla Usuarios, quien aún no la ha cambiado aparece con la insignia «Clave temporal»; en Django Admin se puede filtrar por «debe cambiar clave».
- **Desactivar una cuenta:** cierra todas sus sesiones al instante.
- **Política de claves (desarrollo local):** mínimo 5 caracteres; se permite incluir nombre o documento. Solo se impide repetir la clave actual o una de las 3 anteriores. Se define en `AUTH_PASSWORD_VALIDATORS` (`backend/config/settings.py`); para producción conviene volver a exigir longitud ≥ 12 y los validadores de similitud, claves comunes y solo numéricas.
- **Cambiar el propio nombre:** cada usuario lo hace desde su nombre en la barra superior (`PATCH /api/v1/auth/yo`, queda en la auditoría). No disponible mientras la clave sea temporal.
- **Pruebas de punta a punta y auditoría de accesibilidad:** `bash scripts/e2e.sh` (Git Bash) levanta un stack aislado con base vacía, prueba el nginx, siembra cuentas de prueba y corre en Docker todas las pruebas de Playwright, incluida la auditoría axe-core (WCAG 2.1 A/AA) de todas las pantallas en modo claro y oscuro. Al terminar lo borra todo; no toca la base de trabajo.

## Operación

- **Servidor de entrega:** un equipo de la empresa en la red interna, sin HTTPS, con la rama `local` del repositorio. Instalación:
  1. Instalar Docker Desktop y clonar el repositorio en la rama `local` (`git clone -b local …`).
  2. Copiar `backend/.env` (no está en Git) y, si se quiere, `.env` junto a `docker-compose.yml` con `EMPRESA=check_motos` o `EMPRESA=motoestetica`.
  3. Levantar: `docker compose up -d --build`. No hace falta otro archivo: la rama ya fija `ENVIRONMENT=local` (sin redirección a HTTPS ni cookies `Secure`, que dejarían la aplicación en «No se pudo conectar con el servidor» y sin el formulario de ingreso).
  4. Abrir el puerto en el firewall de Windows (PowerShell como administrador, una sola vez): `New-NetFirewallRule -DisplayName "Check Contactos" -Direction Inbound -Protocol TCP -LocalPort 5177 -Action Allow -Profile Private,Domain`.
  5. Ver la IP del servidor con `ipconfig` (por ejemplo `192.168.1.5`). Los computadores de la red entran por `http://192.168.1.5:5177/` (en el propio servidor, `http://localhost:5177/`). Las direcciones guardadas de antes con `/contactos/` llevan al Tablero o al ingreso; conviene fijar esa IP en el router para que no cambie.
- **Comprobar desde otro computador:** `http://<IP del servidor>:5177/api/v1/salud` debe responder `{"estado": …}`. Si no carga nada, revisar el firewall; si aparece el fondo con «No se pudo conectar con el servidor», revisar que el backend esté en `ENVIRONMENT=local` (`docker exec check_backend env | findstr ENVIRONMENT`).
- **Arranque:** `scripts\iniciar.ps1`.
- **Respaldo:** `scripts\respaldar.ps1`.
- **Rendimiento medido** en el equipo local con los datos reales (50 peticiones por ruta):

  | Ruta | p95 |
  |---|---|
  | Listados de 120 a 220 mil filas | ≤ 194 ms |
  | Búsqueda de contactos por nombre | 84 ms |
  | Tablero | 284 ms |

  Todas quedan por debajo del objetivo de 1 s.
- **Errores:** cada respuesta trae `X-Request-ID`. El mismo código aparece en el aviso de la pantalla y en los registros de la consola del backend.
