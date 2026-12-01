# CLAUDE.md — Check Contactos

Aplicación web de CDA Check Motos y CDA Motoestética (CHECK LTDA.) para contactos, motos, RTM, SOAT, llamadas, abonos y SARLAFT. Responder y documentar en **español**.

## Skills del proyecto (`.claude/skills/`)

Cargarlas según la tarea:

| Skill | Cuándo |
|---|---|
| `backend-python-engineer` | Todo cambio en `backend/` (Django 5.2 + DRF): endpoints, serializers, modelos, migraciones y pruebas pytest. |
| `frontend-react-engineer` | Todo cambio en `frontend/` (React 18 + TS + Vite + Tailwind 4, TanStack Query, Zod): vistas, componentes, formularios y pruebas Vitest. |
| `glassmorphism-accesible-universal` | Al crear o cambiar la apariencia de pantallas y componentes (estilo liquid glass del proyecto). |
| `accesibilidad-web-colombia-wcag` | Al crear o auditar pantallas: WCAG 2.1 AA y lista de chequeo de MinTIC. |
| `multi-agent-orchestrator` | Solo en tareas grandes de varias partes (por ejemplo, una funcionalidad de backend y frontend completa); no en cambios puntuales. |

**Este archivo manda sobre las skills.** En particular, la prohibición de exportar de `backend-python-engineer` (su regla R6) tiene aquí tres excepciones aprobadas (ver RN-12).

## Cómo se trabaja

- **TDD obligatorio:** primero la prueba y verla fallar (rojo), luego el código mínimo (verde), luego refactorizar. Corregir hasta que **toda** la suite pase.
- **Todo en Docker**, nunca con el PostgreSQL local de `.pgdata` ni el venv de Windows (`backend/.env` apunta al host `db` de Docker y trae `ENVIRONMENT` de producción):

  ```bash
  docker compose --profile pruebas run --rm pruebas-backend                  # pytest con cobertura (≥ 85 %)
  docker compose --profile pruebas run --rm pruebas-backend pytest tests/test_abonos.py --no-cov
  docker compose --profile pruebas run --rm pruebas-backend sh -c "ruff check apps tests && ruff format --check apps tests && mypy apps && python manage.py makemigrations --check --dry-run"
  docker compose --profile pruebas run --rm pruebas-frontend sh -c "npx vitest run --coverage && npx tsc -b && npx eslint ."
  docker compose --profile pruebas build                                     # si cambian requirements*.txt o package.json
  bash scripts/e2e.sh                                                        # E2E: humo de nginx, roles, raíz y accesibilidad (stack aislado)
  bash scripts/e2e.sh npx playwright test e2e/roles.spec.ts                  # E2E de un solo archivo
  ```

  Los servicios de pruebas montan el código en vivo. Para usar la app localmente por HTTP (rama `local`): `docker compose up -d`. Si Docker Desktop está apagado: `docker desktop start`.
- **Migraciones:** se generan dentro del contenedor (`pruebas-backend python manage.py makemigrations <app> -n <nombre>`). Nunca editar una migración ya aplicada; los cambios de roles y permisos van en una migración nueva de `cuentas`.
- **Respaldos: preguntar siempre el origen.** Antes de restaurar o importar un respaldo, preguntar al usuario si viene del **software antiguo** (volcado SQL de MySQL de ~2009, se carga con `importar_legado`/`restaurar_base_datos`) o del **software actual** (PostgreSQL, `pg_dump`/`pg_restore`). Nunca suponerlo por el nombre del archivo.
- **Entrega:** servidor local de la empresa en la red interna, por HTTP, desde la rama **`local`**: su `docker-compose.yml` ya fija `ENVIRONMENT=local` y publica el puerto 5177 a la red (la base y el backend solo en el propio servidor). Se entra por `http://<IP del servidor>:5177/` (en esta rama la app se sirve en la raíz; en `main`, bajo `/contactos/`). Ahí **no** se importa la planilla SARLAFT; el SARLAFT se va tomando en cada RTM.
- **Base de Docker con datos reales:** antes de migrar o importar, hacer un respaldo (`docker exec check_db pg_dump -U check_app -d check_contactos -Fc > respaldos/<nombre>.dump`). `importar_legado` vacía y recarga las tablas: va **antes** de `importar_sarlaft`, nunca después.
- **Git:** commits en español con el estilo `feat(ámbito): …` / `fix(ámbito): …`. El VPS sale de `main`; el servidor de la empresa, de `local`. El push por SSH pide la frase de la llave: si falla, pedir al usuario `ssh-add ~/.ssh/id_ed25519`.

## Reglas del negocio que no se rompen

- **RN-12, sin exportación:** no hay rutas de exportación, descarga ni impresión de listados. Solo hay **cuatro excepciones**, todas auditadas (las dos primeras aprobadas el 2026-11-28; las otras dos, el 2026-11-30):
  - `GET /api/v1/contactos/sarlaft/exportar` (administrador y usuario desde el 2026-11-30, permiso `contactos.exportar_sarlaft`);
  - el recibo de abono imprimible (`/abonos/:consecutivo/recibo`);
  - el informe de abonos imprimible (`GET /api/v1/abonos/informe`, pantalla `/abonos/informe`; solo administrador, permiso `abonos.ver_informe_abonos`);
  - el saldo de abonos por cliente imprimible (`GET /api/v1/abonos/saldo-cliente/<documento>`, pantalla `/abonos/saldo/:nip`; administrador y usuario, permiso `abonos.ver_saldo_cliente`).

  `tests/test_contrato_api.py::RUTAS_EXPORTACION_PERMITIDAS` es la lista; agregar otra exige aprobación de la empresa.
- **Nada se borra:** contactos se inhabilitan; RTM y SOAT se anulan; los abonos (uno o varios renglones por recibo, «multiabono») se usan (por partes, con saldo, desde «Hacer efectivo») o se anulan con motivo si no tienen usos; solo el administrador corrige los renglones de un abono sin usar (número y fecha no cambian) y nunca se borran. Una moto vendida se desasocia (propietario vacío), no se borra. El consecutivo de recibos empieza en 1, sin huecos (`apps/abonos/servicios.py`).
- **SARLAFT:**
  - El contacto usa el formato de la planilla (`apps/contactos/sarlaft.py`, listas en `sarlaft_listas.py`, generadas desde la hoja `_Listas`). Los campos con asterisco son obligatorios al crear y al editar; cambiar solo `contactar_*` no lo exige.
  - Al registrar una RTM, el SARLAFT se toma a quien trae la moto: el `presentante` si es otra persona (queda como contacto, con las llamadas apagadas) o, si no, el propietario.
  - La exportación toma solo las RTM del período (no cuentan las anuladas ni las duplicadas), una fila por persona. Los contactos incompletos quedan fuera.
  - La plantilla `backend/apps/contactos/plantillas/sarlaft.xlsx` no tiene datos de clientes. La exportación se genera editando el XML con `zipfile`, no con openpyxl, porque openpyxl borra las validaciones x14.
- **Datos personales:** las planillas `*.xlsx` de la raíz, los `.sql`, `.env`, `.secrets`, `respaldos/`, `logs/` y `CREDENCIALES_TEMPORALES.md` nunca van a Git ni a las imágenes de Docker.
- **API:** `/api/v1`, errores RFC 7807 con `errors` por campo (422), `Idempotency-Key` obligatoria en POST, PUT y PATCH, filtros `filter[...]`, paginación `page[number]`/`page[size]` y serializers estrictos (campos desconocidos → 422).

## Mapa rápido

- `backend/apps/`: `contactos` (incluye SARLAFT e `importar_sarlaft`), `vehiculos`, `revisiones` (RTM y SOAT), `llamadas`, `abonos`, `cuentas` (roles y JWT RS256), `comun` (BaseViewSet, auditoría, letras).
- `frontend/src/features/`: una carpeta por pantalla; `contactos/sarlaft.tsx` (bloque SARLAFT reutilizable), `revisiones/FormularioRevision.tsx` (presentante), `abonos/`, `sarlaft/`.
- `docs/`: manual de usuario, manual de administración y Habeas Data. Actualizarlos cuando cambie una funcionalidad o una regla.
- Sede: variable `EMPRESA` (`check_motos` o `motoestetica`) en `.env`.
