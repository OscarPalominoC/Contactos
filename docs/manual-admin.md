---
persona: oscar
ia: Claude Code (Claude Opus 5.5)
actualizado: 2026-11-30 18:00
zona_horaria: America/Bogota
---
# Manual de administración — Check Contactos

## Django Admin

- **URL:** `http://127.0.0.1:8000/<ADMIN_URL>` (el valor de `ADMIN_URL` está en `backend/.env`). La ruta `/admin/` no existe a propósito.
- **Acceso:** solo usuarios con rol `administrador` (`is_staff`). El ingreso usa la misma clave que la aplicación. Con `ENVIRONMENT=local` (servidor de la empresa) no hay bloqueo por intentos fallidos ni límite de peticiones; en el VPS, 5 fallos bloquean documento + IP una hora y el ingreso admite 10 peticiones por minuto.
- **Funciones:**
  - Ver y editar contactos, motos, RTM, SOAT, llamadas y catálogos, con búsqueda, filtros y navegación por fecha.
  - **Corregir una cédula mal digitada:** en **Contactos**, abra el contacto y pulse **Corregir documento** (arriba a la derecha). Escriba la cédula nueva (solo números, letras y guiones, de 3 a 30; los espacios se quitan). Las motos, RTM, abonos, usos de abonos y llamadas del cliente pasan a la cédula nueva y el cambio queda en los registros de auditoría. Si ya existe otro cliente con esa cédula, el cambio se rechaza y se muestra el nombre de ese cliente; en ese caso no se cambia nada. La cédula no se edita en el formulario normal del contacto. El recibo de abono ya impreso conserva la cédula con la que se emitió.
  - Los archivos estáticos del Admin (estilos e íconos) los sirve el propio backend con WhiteNoise, sin otro servidor.
  - En **Usuarios**, la acción **Reiniciar clave temporal** muestra la clave nueva una sola vez y obliga a cambiarla. Reiniciar también levanta el bloqueo de axes.
  - **Común → Registros de auditoría:** quién creó, editó o anuló qué, y cuándo (solo lectura).
  - **Común → Rechazos de importación:** las filas del legado que no se pudieron cargar, con el motivo.
  - **Cuentas → Ingresos:** los ingresos exitosos y fallidos, más los 38 749 heredados de `entrada_sistema`.
  - **Axes:** intentos y bloqueos de acceso.

## Roles (propuesta pendiente de confirmar con la empresa)

| Recurso | administrador | ingeniero | técnico | usuario |
|---|---|---|---|---|
| Contactos | CRUD | Ver | Ver | Ver, crear y editar |
| Motos | CRUD y desasociar | Ver, editar y desasociar | Ver | Ver, crear, editar y desasociar |
| Marcas y líneas | CRUD | CRUD | Ver | Ver |
| Revisiones RTM | CRUD y anular | Ver, crear, editar y anular | Ver, crear, editar y anular | Ver, crear, editar y anular |
| SOAT | CRUD y anular | Ver, editar y anular | Ver, editar y anular | Ver, crear, editar y anular |
| Llamadas | CRUD | Ver | Ver | Ver, crear y editar |
| Abonos | Ver, crear, hacer efectivo, editar sin usar y anular | Ver | Ver | Ver, crear y hacer efectivo |
| Saldo de abonos por cliente (imprimible) | Sí | No | No | Sí |
| Informe de abonos | Sí | No | No | No |
| Exportar SARLAFT | Sí | No | No | Sí (`cuentas/0008_usuario_exporta_sarlaft.py`) |
| Usuarios y Admin | Sí | No | No | No |

La matriz se carga con la migración `cuentas/0002_roles.py`; los permisos de abonos con `cuentas/0003_permisos_abonos.py` el de SARLAFT con `cuentas/0004_permiso_exportar_sarlaft.py` y el del informe de abonos con `cuentas/0005_permiso_informe_abonos.py`. Los abonos no se borran (en el Admin son solo de consulta). Un recibo puede tener varias líneas (multiabono, tabla `abonos_linea`; cada línea tiene tipo, moto, valor y saldo, y todas las motos son del mismo cliente). La migración `abonos/0006_una_linea_por_abono.py` deja a cada abono anterior con una línea igual a él. Solo el administrador (`change_abono`, migración `cuentas/0007_permisos_editar_abono_y_saldo.py`) corrige con `PATCH /api/v1/abonos/<n>` las líneas de un abono activo que no se ha usado; el número y la fecha no cambian y la auditoría guarda `lineas_anteriores` y `valor_anterior`. El saldo por cliente (`GET /api/v1/abonos/saldo-cliente/<documento>`, permiso `ver_saldo_cliente`, administrador y usuario) es la cuarta excepción a la regla de no exportar, aprobada el 2026-11-30, y queda en la auditoría con la acción `ver_saldo`. Las RTM y los SOAT los editan y anulan los cuatro roles (`cuentas/0006_editar_rtm_soat_todos.py`); anular exige el permiso de editar (`change_revision` o `change_soat`). Al corregir el número de un SOAT, los abonos y usos que apuntaban al número viejo pasan al nuevo y la auditoría guarda el número anterior en `clave_anterior`. La RTM tiene llave propia (`id`, migración `revisiones/0003_rtm_llave_id.py`): su ruta es `/api/v1/revisiones/<id>`, el certificado es único y opcional y se corrige como cualquier otro campo (los abonos y usos siguen apuntando a la misma RTM), y la auditoría guarda el certificado anterior en `certificado_anterior`. La auditoría de RTM anterior a esta migración usa el certificado como `objeto_id` y la nueva usa el `id`. Antes de desplegar, haga el respaldo de la base y corra el diagnóstico de solo lectura de la migración (RTM sin certificado o con certificados repetidos, abonos que apuntan a una RTM inexistente): si hay abonos huérfanos, la migración se cancela sin cambiar nada. Si se restaura un respaldo (`pg_dump`) anterior a esta migración, corra `manage.py migrate` después. Para volver atrás tras migrar con datos reales, restaure el respaldo previo; no use la reversa de la migración. Una moto vendida se desasocia con `POST /api/v1/motos/<placa>/desasociar` (permiso `change_moto`): su propietario queda vacío («Propietario por definir», migración `vehiculos/0003_moto_propietario_por_definir.py`), las RTM anteriores sin presentante quedan con el vendedor como presentante (así el SARLAFT de esos períodos no cambia y siguen en su ficha) y la auditoría registra la acción `desasociar` con el propietario anterior. La ficha del contacto también muestra las RTM de motos que ya vendió en las que figura como presentante. Las preferencias de contacto se guardan con un `PATCH` que solo lleva los campos `contactar_*`, que no exige el SARLAFT completo. El consecutivo de los recibos empieza en 1 y no deja huecos. El recibo es el mismo para las dos sedes de CHECK LTDA., salvo la dirección y los teléfonos: cada abono guarda la sede donde se creó (`EMPRESA` del servidor) y el recibo sale con el encabezado de esa sede (`EMPRESAS_RECIBO` en `apps/abonos/recibo.py`; Motoestética no tiene teléfonos fijos y esa línea no se imprime). El informe de abonos y el saldo por cliente llevan el encabezado de la sede del servidor. Los abonos se usan por partes: cada **Hacer efectivo** (`POST /api/v1/abonos/hacer-efectivo`) guarda para qué se usó (RTM o SOAT, moto y documento) y de qué recibos salió el dinero, y baja el **saldo** de cada abono (migración `abonos/0004_saldo_y_usos.py`; los abonos activos de antes quedan con todo su valor como saldo). Un abono con usos no se anula. El informe de abonos (`GET /api/v1/abonos/informe?desde=&hasta=`, máximo un año) queda en la auditoría con la acción `ver_informe`. Para cambiarla, cree una migración nueva; no edite una migración ya aplicada.

## SARLAFT

- **Cómo se llena en producción:** el SARLAFT es nuevo para la empresa, así que **no se importa de golpe** en el servidor de entrega. Se toma poco a poco: al registrar cada RTM se piden los datos de quien trae la moto (el propietario o el presentante). La importación de abajo existe solo para el ambiente de pruebas.
- **Importación de una planilla diligenciada** (solo pruebas; por defecto solo simula y escribe el informe en `logs/importacion-sarlaft-<fecha>.md`):

  ```bash
  docker compose run --rm -v "<ruta>/Planilla.xlsx:/data/planilla.xlsx:ro" backend python manage.py importar_sarlaft /data/planilla.xlsx
  docker compose run --rm -v "<ruta>/Planilla.xlsx:/data/planilla.xlsx:ro" backend python manage.py importar_sarlaft /data/planilla.xlsx --aplicar
  ```

  Un contacto que ya existe solo se completa (nunca se sobrescribe un dato que ya tenga); uno nuevo se crea. Las filas sin documento o con valores fuera de las listas quedan en **Rechazos de importación** (tabla `sarlaft`). Repetirla no cambia el resultado. En Git Bash use `MSYS_NO_PATHCONV=1` y la ruta como `F:/...`.
- **Exportación:** menú **SARLAFT** de la aplicación. Toma las RTM del período (por la fecha de la revisión, es decir, el día de la primera visita de la moto; cuentan las aprobadas y las rechazadas, no las anuladas ni las duplicadas). Por cada RTM va la persona que trajo la moto (el presentante si se registró, si no el propietario), una sola vez. Cada descarga queda en la auditoría con el período, las filas y los excluidos. La fecha de nacimiento va como fecha de Excel (no como texto), con formato `dd/mm/aaaa`.
- **RTM aprobada o rechazada:** la migración `revisiones/0004_rtm_resultado.py` agrega `resultado` (las RTM existentes quedan `APROBADA`) y `fecha_revision`, que llena con la fecha del certificado o, si falta, con el día del registro (hora de Colombia). Haga un respaldo `pg_dump` antes de aplicarla. Una RTM rechazada no tiene certificado, fechas del certificado, vencimiento ni datos del RUNT (lo garantiza la base), no genera llamada ni cuenta en «RTM por vencer». Control después de migrar: `SELECT count(*) FROM revisiones_revision WHERE fecha_revision IS NULL;` solo debe contar filas sin `fecha_certificado` ni `fecha_registro`, y `SELECT count(*) FROM revisiones_revision WHERE resultado <> 'APROBADA';` debe dar 0.
- **Reingreso de una RTM rechazada:** `POST /api/v1/revisiones/<id>/reingreso` completa la misma RTM (no crea otra) dentro de los 15 días siguientes a la fecha de la revisión; la migración `revisiones/0005_revision_fecha_reingreso.py` agrega `fecha_reingreso` y la `comun/0004_accion_reingreso.py` la acción de auditoría. Se audita con la acción `reingreso`, requiere el permiso de editar RTM y no cambia `fecha_revision`, así que el SARLAFT no se cuenta dos veces. Un reingreso rechazado cierra la RTM; después del reingreso no se cambian su resultado, `fecha_revision` ni `fecha_certificado`.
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
- **Desactivar una cuenta o cambiarle el rol:** cierra todas sus sesiones al instante; al volver a entrar ya tiene los permisos del rol nuevo. Además, la interfaz recarga los permisos cada vez que renueva la sesión.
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
- **Reinicio automático (observador):** el servicio `check_observador` (`docker/observador/observar.sh`) revisa cada 30 s los contenedores con la etiqueta `check.observador=reiniciar` (base, backend y frontend) y reinicia el que Docker marque como *unhealthy*. El chequeo del backend (`/salud`) consulta la base de verdad, y Django descarta las conexiones muertas (`CONN_HEALTH_CHECKS`), así que un reinicio de la base ya no deja la app «sin conexión». Para ver lo que ha hecho: `docker logs check_observador`. Los contenedores que se caen los vuelve a levantar Docker (`restart: unless-stopped`); uno detenido a mano no se toca.
- **Arranque:** `scripts\iniciar.ps1`.
- **Respaldo:** `scripts\respaldar.ps1`.
- **Carpeta de respaldos:** el backend monta `./respaldos` del proyecto en `/app/respaldos`, así los respaldos quedan en el equipo y no se pierden al recrear el contenedor. Para guardarlos en otra unidad, en `.env` (junto a `docker-compose.yml`) se define, por ejemplo, `RESPALDOS_ORIGEN=D:/` y `RESPALDOS_DESTINO=/mnt/d`, se recrea el backend (`docker compose up -d backend`) y en la aplicación se escribe la ruta `D:\Respaldos`. Dentro de Docker, una ruta con cualquier letra de unidad se busca en `/mnt/<letra>`; si esa unidad no está montada, la configuración la rechaza con el aviso «La unidad D:\ no está montada en el contenedor Docker». Las rutas de `F:\Check\…` siguen funcionando aunque `/mnt/f` no exista (se toman de `/app`).
- **Llamadas de cumpleaños pendientes:** `GET /api/v1/llamadas-cumpleanos/por-llamar` (rango de cumpleaños y `filter[fiel_anos]`) devuelve a quienes cumplen años en el periodo y no tienen una llamada «Realizada» (cuenta la hecha hasta 30 días antes); los intentos sin éxito van al final.
- **Rendimiento medido** en el equipo local con los datos reales (50 peticiones por ruta):

  | Ruta | p95 |
  |---|---|
  | Listados de 120 a 220 mil filas | ≤ 194 ms |
  | Búsqueda de contactos por nombre | 84 ms |
  | Tablero | 284 ms |

  Todas quedan por debajo del objetivo de 1 s.
- **Errores:** cada respuesta trae `X-Request-ID`. El mismo código aparece en el aviso de la pantalla y en los registros de la consola del backend.
