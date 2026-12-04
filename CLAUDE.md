# CLAUDE.md — Check Contactos

Aplicación web de CDA Check Motos y CDA Motoestética (CHECK LTDA.) para contactos, motos, RTM, SOAT, llamadas, abonos y SARLAFT. Responder y documentar en **español**.

**Este archivo manda sobre las skills.** En particular, la prohibición de exportar de `backend-python-engineer` (su regla R6) tiene aquí cuatro excepciones aprobadas (ver RN-12).

## Cómo se trabaja con los agentes

La **sesión principal** (modelo Sonnet por defecto, fijado en `.claude/settings.json`) hace la mayor parte del trabajo. Delega en los subagentes de `.claude/agents/` solo cuando ahorra tokens o aporta criterio real. La sesión principal es la única que habla con el usuario, hace commits y push, y decide; los subagentes nunca hacen commit ni push.

### Quién atiende qué

| Situación | Quién la atiende |
|---|---|
| Registros largos, volcados de errores, documentación, archivos grandes o «¿dónde está X en el repo?» | Primero `haiku-intake`. La sesión principal nunca los lee completos. |
| Requisitos ambiguos, arquitectura, diseño del modelo de datos, refactors transversales, errores que resistieron 2 intentos de arreglo | `opus-architect` |
| Implementación bien delimitada, correcciones, refactors, pruebas | La sesión principal, o `sonnet-coder` para un módulo aislado y autocontenido |
| Correr pruebas, builds, linters o chequeo de tipos después de un cambio | `haiku-runner` |

- **Camino corto** (tarea acotada): la sesión principal implementa directamente y luego `haiku-runner` verifica. No se llama a `opus-architect` para trabajo rutinario.
- **Camino completo** (tarea grande o ambigua): `haiku-intake` (contexto) → `opus-architect` (especificación) → sesión principal o `sonnet-coder` (implementación) → `haiku-runner` (verificación).
- **Al ejecutar un plan con superpowers** (`subagent-driven-development`), cada tarea la implementa `sonnet-coder` y la verifica `haiku-runner`; la revisión de cada tarea y la decisión de seguir son de la sesión principal.

### Los cuatro agentes

| Agente | Modelo | Herramientas | Hace | No hace |
|---|---|---|---|---|
| `haiku-intake` | Haiku | Read, Grep, Glob | Lee y condensa lo mínimo que necesita el siguiente paso. | Editar archivos, opinar, proponer arreglos. |
| `opus-architect` | Opus | Read, Grep, Glob | Resuelve la ambigüedad y entrega una especificación que se puede implementar sin más preguntas; antes lee el código existente para que encaje. | Escribir la implementación. |
| `sonnet-coder` | Sonnet | Read, Grep, Glob, Edit, Write, Bash | Implementa exactamente la especificación o la tarea recibida, siguiendo las convenciones del código vecino. | Inventar si la especificación es contradictoria (se detiene y lo reporta); dejar marcadores o `TODO`; commits. |
| `haiku-runner` | Haiku | Bash, Read, Grep | Corre los comandos de verificación y reporta solo las fallas. | Editar archivos o intentar arreglos. |

### Qué devuelve cada uno

- **`haiku-intake`**: **Errores** (textuales, nunca parafraseados: mensaje, archivo, línea y las 3–5 llamadas más relevantes de la traza), **Ubicaciones** (`ruta:línea` — qué hay), **Interfaces** (firmas, tipos, endpoints, claves de configuración), **Datos** (parámetros, versiones, ajustes) y **Desconocido** (lo que buscó y no encontró). Sin marcas de tiempo, líneas repetidas ni secciones ajenas.
- **`opus-architect`**: 1) **Decisión** (enfoque en 1–3 frases y la alternativa descartada con su porqué), 2) **Contratos** (tipos, firmas, esquemas, formas de la API), 3) **Cambios** (`archivo — qué cambia`, en orden), 4) **Invariantes y casos borde**, 5) **Verificación** (qué pruebas lo demuestran), 6) **Preguntas abiertas** (solo si una decisión necesita al usuario). Ante un error rebelde: causa raíz con evidencia (`archivo:línea`) y luego la especificación del arreglo.
- **`sonnet-coder`**: **Cambiado** (`ruta` — resumen de una línea), **Pruebas** (comando y resultado) y **Notas** (solo desviaciones de la especificación o problemas que la sesión principal deba saber). No devuelve código.
- **`haiku-runner`**: **Resultado** PASS o FAIL con los comandos corridos y, por cada falla, nombre de la prueba, error textual y `archivo:línea`. Omite lo que pasa, el progreso y las advertencias ajenas.

### Reglas de los agentes en este proyecto

- **`haiku-runner` usa los comandos de Docker** de la sección «Cómo se trabaja» (nunca el venv de Windows ni el PostgreSQL local). Por defecto: la suite del archivo tocado; antes de cerrar una tarea, la barrera completa de backend o frontend.
- **`sonnet-coder` trabaja con TDD:** primero la prueba y verla fallar, luego el código. Genera las migraciones dentro del contenedor y nunca edita una migración ya aplicada.
- **`opus-architect` es obligatorio** para cambios del modelo de datos sobre datos reales (por ejemplo, cambiar una llave primaria) y para cualquier cambio que toque las reglas del negocio de este archivo (RN-12, «nada se borra», SARLAFT).
- **Ningún agente** restaura ni importa respaldos, ni toca `respaldos/`, `.env`, `.secrets` o `CREDENCIALES_TEMPORALES.md`.
- Los archivos de configuración (JSON, YAML, TOML, `.env`) los edita la sesión principal o `sonnet-coder`, nunca los agentes Haiku.

### Reglas de tokens

- Sin relleno, sin preámbulos y sin resúmenes finales de lo que se acaba de hacer.
- Editar los archivos en su sitio; nunca reimprimir en la respuesta código que no cambió.
- Pasar a los subagentes solo el contexto que necesitan: rutas, el error exacto, la especificación. No toda la conversación.
- Los resultados de los subagentes vuelven condensados; no pedirles que repitan el contenido crudo.
- Empezar una sesión nueva (`/clear`) al cambiar a una tarea sin relación.

## Skills (siempre activas)

En toda tarea de este proyecto (escribir, revisar, planear o documentar código) cargar con `Skill` todas estas antes de empezar:

| Skill | En qué aplica en este proyecto |
|---|---|
| **software-architect-documenter** | Todo el proyecto. Si el cambio altera requisitos, endpoints, permisos, pantallas o modelo de datos, actualizar `docs/` y correr su validador antes de terminar. |
| **backend-python-engineer** | Todo cambio en `backend/` (Django 5.2 + DRF): endpoints, serializers, modelos, migraciones, autenticación y pruebas pytest (TDD, cobertura ≥ 85 %). |
| **blindaje-codigo-seguridad** | Entradas de usuario, subida de archivos, sesiones, autenticación, consultas SQL. Ante conflicto manda backend-python-engineer. |
| **django-jinja-frontend-engineer** | Plantillas Django/Jinja (por ejemplo, el admin de Django). |
| **frontend-react-engineer** | Todo cambio en `frontend/` (React 18 + TS + Vite + Tailwind 4, TanStack Query, Zod): vistas, componentes, formularios y pruebas Vitest/MSW (cobertura ≥ 85 %). |
| **glassmorphism-accesible-universal** | Al crear o cambiar la apariencia de pantallas y componentes (estilo liquid glass del proyecto) con contraste WCAG. |
| **accesibilidad-web-colombia-wcag** | Al crear o auditar pantallas: WCAG 2.1 AA y lista de chequeo de MinTIC. |
| **ux-ui-qol-auditor** | Frontend o contrato de API que consuma una interfaz. Citar IDs `[qol-x-y]`. |
| **kpi-dashboard-architect** | Métricas, KPIs, gráficos, reportes o tableros. |
| **multi-agent-orchestrator** | Solo en tareas grandes de varias partes (por ejemplo, una funcionalidad completa de backend y frontend); no en cambios puntuales. |

### Superpowers (siempre activo)

El plugin **superpowers** marca el proceso; las skills de arriba aportan el contenido técnico. Las skills de proceso se cargan antes que las de implementación:

| Skill | Cuándo cargarla |
|---|---|
| **superpowers:brainstorming** | Antes de crear algo nuevo y antes de entrar en modo plan. |
| **superpowers:writing-plans** | Requisitos claros para una tarea de varios pasos, antes de tocar código. |
| **superpowers:executing-plans** / **superpowers:subagent-driven-development** | Al ejecutar un plan ya escrito. |
| **superpowers:test-driven-development** | Antes de escribir el código de cualquier funcionalidad o corrección. |
| **superpowers:systematic-debugging** | Ante cualquier error o prueba fallida, antes de proponer arreglos. |
| **superpowers:verification-before-completion** | Antes de decir que algo está terminado o que las pruebas pasan. |
| **superpowers:requesting-code-review** / **superpowers:receiving-code-review** | Al cerrar una tarea grande o al recibir comentarios de revisión. |
| **superpowers:using-git-worktrees** / **superpowers:finishing-a-development-branch** | Al aislar trabajo en una rama y al integrarlo. |

## Cómo se trabaja

- **TDD obligatorio en todo cambio de lógica:** primero la prueba y verla fallar (rojo), luego el código mínimo (verde), luego refactorizar. Un cambio solo de configuración, texto o estilo no exige prueba nueva (salvo que se pida), pero **toda** la suite debe seguir pasando.
- **Código:** seguir la estructura y las convenciones existentes (nombres, carpetas, librerías); no suponer una estructura «estándar». Sin marcadores ni `TODO` en el código entregado.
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
- **Entrega:** servidor local de la empresa en la red interna, por HTTP, desde la rama **`local`**: su `docker-compose.yml` ya fija `ENVIRONMENT=local` y publica el puerto 5177 a la red (la base y el backend solo en el propio servidor). Se entra por `http://<IP del servidor>:5177/` (en esta rama la app se sirve en la raíz; en `main`, bajo `/contactos/`). Ahí **no** se importa la planilla SARLAFT; el SARLAFT se va tomando en cada RTM. Al actualizar el servidor: `git fetch && git checkout local && git reset --hard origin/local && docker compose up -d --build` (sin `--build` queda la imagen vieja).
- **Base de Docker con datos reales:** antes de migrar o importar, hacer un respaldo (`docker exec check_db pg_dump -U check_app -d check_contactos -Fc > respaldos/<nombre>.dump`). `importar_legado` vacía y recarga las tablas: va **antes** de `importar_sarlaft`, nunca después.
- **Git:** commits en español con el estilo `feat(ámbito): …` / `fix(ámbito): …`. El VPS sale de `main`; el servidor de la empresa, de `local`. El código compartido se hace en `main` y se lleva a `local` con `git cherry-pick`. El push por SSH pide la frase de la llave: si falla, pedir al usuario `ssh-add ~/.ssh/id_ed25519`.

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
- `plan.md`: plan de las mejoras pedidas por CHECK LTDA. el 2026-12-03.
- Sede: variable `EMPRESA` (`check_motos` o `motoestetica`) en `.env`.
