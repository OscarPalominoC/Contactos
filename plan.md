# Plan de trabajo — Check Contactos

> **Cómo usar este archivo.** Se ejecuta **por tandas** (ver "Orden de ejecución"), no sección por sección:
> las secciones siguen agrupando las tareas por tema, pero varias se trabajan juntas para correr menos veces
> el stack E2E y la suite. Cada tarea se marca `[x]` apenas queda hecha **y verificada** (pruebas en verde).
> Si una sesión se corta, se retoma desde la primera casilla `[ ]` de la tanda en curso. Reglas de trabajo:
> TDD (rojo → verde → refactor) y todo en Docker (ver `CLAUDE.md`). Cada commit lleva sus pruebas puntuales
> en verde; la suite completa se corre **una sola vez**, al cierre.
>
> Última actualización: 2026-11-29.

## Estado rápido

| Sección | Tanda | Estado |
|---|---|---|
| 0. Trabajo ya hecho (motos, SARLAFT, abonos, vidrio, pruebas por rol) | — | ✅ Completada |
| 1. Stack de trabajo inutilizable por HTTP (redirección a HTTPS) | A | ✅ Completada |
| 2. Raíz de la app en blanco | A | ✅ Completada |
| 3. Auditoría de accesibilidad (axe) rota | A (3.1, 3.2, 3.4) y C (3.3) | ✅ Completada |
| 4. Ruido en los registros del backend | B (en paralelo con A) | ✅ Completada |
| 5. Cierre: documentación, commit y push | A (5.2, 5.3) y Cierre | ✅ Completada (`c343fe9`…`85de97e`, en `origin/main`) |
| 6. Pendientes que dependen de la empresa | — | ✅ Respondida y aplicada (2026-11-29) |

## Orden de ejecución (optimizado)

Lo caro no es el código sino levantar el stack E2E y correr la suite. Meta: **2 corridas E2E y 1 suite completa**.

1. **Ya, en paralelo:** pedir al usuario la confirmación de la tarea 1.4 (proxy del VPS con `X-Forwarded-Proto: https`).
2. **Tanda A, infraestructura (secciones 1, 2, 3.1, 3.4, 5.2 y 5.3):**
   - Rojo, todo a la vez: 1.1 (humo del `X-Forwarded-Proto`), 2.1 (la raíz va a `/contactos/login`) y 3.1 (rutas relativas en `accesibilidad.spec.ts`).
   - Verde: `map` en nginx, redirección de `/`, sin `dist` duplicado, `e2e-roles.sh` → `e2e.sh`, retiro de `e2e.ps1`, puerto en el README, `test-results/` fuera de Git, comandos E2E en `CLAUDE.md` y `docs/manual-admin.md`.
   - **Corrida E2E n.º 1** (`bash scripts/e2e.sh`): valida 1 y 2 y deja la lista de violaciones WCAG (3.2).
   - Commits separados por ámbito (`fix(infra)`, `fix(frontend)`, `test(e2e)`, `docs`).
3. **Tanda B, sección 4 (en paralelo con A):** prueba y cambio del logging del refresco, con `pytest tests/<archivo> --no-cov`. Commit propio.
4. **Tanda C, sección 3.3:** corregir las violaciones WCAG por lotes, con pruebas unitarias cuando aplique. **Corrida E2E n.º 2** con 0 violaciones en modo claro y oscuro.
5. **Cierre:** **una** suite completa (backend, lint y tipos, frontend y E2E), push y comprobar `origin/main` (5.1 y 5.4).

### Modelo para cada trabajo

| Trabajo | Modelo | Por qué |
|---|---|---|
| nginx y proxy (1 y 2), clasificar las violaciones WCAG | Opus (sesión principal, sin subagente) | Hay que razonar y la sesión ya tiene el contexto |
| Sección 4 (tanda B) | Subagente Sonnet | Está aislada, bien definida y va en paralelo |
| Corregir las violaciones WCAG (3.3) | Subagente Sonnet, con la lista ya clasificada | Son cambios repetitivos de TSX y CSS |
| Correr la suite o las E2E y resumir el resultado | Subagente Haiku | Lee los registros largos y devuelve solo «pasa» o qué falló |
| Cambios pequeños (README, `.gitignore`, `CLAUDE.md`) | Sesión principal | Un subagente empieza sin contexto y tendría que volver a leer los archivos |

### Ahorro de tokens

- En el ciclo TDD, correr solo los archivos de prueba afectados con `--no-cov`; la cobertura se mide al cierre.
- Filtrar las salidas (`-q`, `| tail -n 40`) para leer solo el resumen y lo que falló.
- No volver a leer archivos que ya están en el contexto de la sesión.

## Comandos de verificación (usar en todas las secciones)

```bash
docker compose --profile pruebas run --rm pruebas-backend        # pytest (466+, cobertura ≥ 85 %)
docker compose --profile pruebas run --rm pruebas-backend sh -c "ruff check apps tests && mypy apps && python manage.py makemigrations --check --dry-run"
docker compose --profile pruebas run --rm pruebas-frontend sh -c "npx vitest run --coverage && npx tsc -b && npx eslint ."
bash scripts/e2e.sh                                              # todas las E2E: humo de nginx, roles, raíz y accesibilidad
bash scripts/e2e.sh npx playwright test e2e/roles.spec.ts        # un solo archivo
```

Push: tu git usa el agente de OpenSSH de Windows (`core.sshCommand`). Si se corre desde Git Bash:
`GIT_SSH_COMMAND="C:/Windows/System32/OpenSSH/ssh.exe -o BatchMode=yes" git push origin main`.

---

## Sección 0 — Trabajo ya hecho ✅

Commits en `main` y en GitHub: `7957e60`, `e491223` y `a8ace3e`.

- [x] **0.1 Motos:** tipo de vehículo y cilindraje; "Agregar moto" desde la ficha con los datos del cliente fijos.
- [x] **0.2 Contacto con el formato SARLAFT:** 25 campos con las listas de la planilla y obligatorios al crear y al editar; modal "Actualización SARLAFT pendiente"; búsqueda de contactos por placa.
- [x] **0.3 RTM con presentante:**
  - si quien trae la moto no es el dueño, se le toma el SARLAFT y queda como contacto con las llamadas apagadas;
  - una RTM a nombre de un propietario con el SARLAFT incompleto se rechaza.
- [x] **0.4 Ficha y moto:** botones Agregar moto, RTM, SOAT y abono, con desplegable de motos; la página de la moto agrega RTM y SOAT con la placa fija.
- [x] **0.5 Abonos:**
  - consecutivo desde 1, sin huecos;
  - valor en letras y recibo imprimible igual al físico;
  - uso y anulación con motivo (no se editan ni se borran) e historial por moto.
- [x] **0.6 Exportación SARLAFT** (solo administrador):
  - toma las RTM del período, una fila por persona, y deja por fuera a los incompletos;
  - usa la plantilla oficial, conservando las listas y validaciones x14;
  - queda en la auditoría.
- [x] **0.7 Datos en Docker:**
  - respaldo `respaldos/antes-sarlaft-20261128-1508.dump`;
  - 9 migraciones aplicadas;
  - legado importado: 54.084 contactos;
  - planilla SARLAFT importada: 126 contactos nuevos y 254 completados.
- [x] **0.8 Vidrio y documentación:**
  - vidrio transparente de 6 capas (`.glass-card`) y vidrio legible (`.glass-panel`), con contraste medido sobre las fotos de fondo;
  - skill glassmorphism mejorada y sincronizada en `~/.claude/skills` (respaldo en `~/.claude/skills-respaldo-20261128-1537`);
  - `CLAUDE.md` y 5 skills en `.claude/skills/`;
  - healthcheck del frontend corregido (`127.0.0.1`).
- [x] **0.9 Pruebas E2E por rol (10/10 en verde), sin commit todavía.** Faltan en el repositorio: `docker-compose.e2e.yml`, `scripts/e2e-roles.sh` (hoy `scripts/e2e.sh`), `frontend/e2e/roles.spec.ts`, `frontend/e2e/semilla.py` y `frontend/e2e/node-fs.d.ts`. → Se suben en la Sección 5.

---

## Sección 1 — Stack de trabajo inutilizable por HTTP ⬜ (gravedad alta)

**Síntoma:** `http://localhost:5177/contactos/` muestra "No se pudo conectar con el servidor".
**Causa comprobada:**
- el backend corre con `ENVIRONMENT=production` y `SECURE_SSL_REDIRECT`;
- el nginx del frontend envía `X-Forwarded-Proto $scheme` (siempre `http`) en `docker/frontend/nginx.conf`;
- Django redirige con `301` a `https://localhost/api/v1/auth/csrf`, que no existe: pierde el puerto y el prefijo `/contactos`.

- [x] **1.1 Rojo** (`scripts/humo-nginx.sh`: imagen real del frontend y un backend stub que devuelve el `X-Forwarded-Proto` recibido; 5 fallas antes del cambio): prueba que, pasando por el nginx con `X-Forwarded-Proto: https`, `GET /contactos/api/v1/auth/csrf` responda 200 sin redirigir. Puede ser un script E2E o una prueba de humo con curl en el stack aislado, en modo producción.
- [x] **1.2 Verde:** en `nginx.conf`, reenviar el encabezado que manda el proxy de afuera (`map $http_x_forwarded_proto $proto { default $http_x_forwarded_proto; "" $scheme; }`) en `/contactos/api/` y `/api/`.
- [x] **1.3** Uso local por HTTP: `docker-compose.local.yml` fija `ENVIRONMENT=local` (documentado en el README y en `CLAUDE.md`). Verificado el 2026-11-29 en el stack de trabajo: `GET /contactos/api/v1/auth/csrf` → 204 sin redirección, `/` → 302 a `/contactos/` y `/contactos/login` → 200.
- [x] **1.4** Confirmar en el VPS que el proxy de afuera envía `X-Forwarded-Proto: https`. Confirmado el 2026-11-29 con la configuración del VPS: `/contactos/api/` va directo al backend (`127.0.0.1:8004`) y `/contactos/` al frontend (`5177`), ambos con `X-Forwarded-Proto https`. En producción la API no pasa por el nginx del contenedor; el `map` cubre el caso en que sí pase.
- [x] **1.5** Suite completa en verde y commit `fix(infra): …`.

## Sección 2 — Raíz de la app en blanco ⬜ (gravedad media)

**Síntoma:** `/` y `/login` cargan, pero no muestran nada. La consola dice `<Router basename="/contactos"> is not able to match the URL "/"`.
**Causa:** el Dockerfile copia la app también en la raíz de nginx, y el router solo atiende rutas bajo `/contactos`.

- [x] **2.1 Rojo:** prueba E2E en la que, al abrir `/` y `/login`, el navegador termina en `/contactos/login` con el formulario visible.
- [x] **2.2 Verde:** nginx redirige `/` y cualquier ruta fuera de `/contactos/` y `/api/` hacia `/contactos$request_uri`; se quita la copia duplicada de `dist` en la raíz (Dockerfile, etapa `frontend`).
- [x] **2.3** README: corregir la dirección y el puerto (`http://localhost:5177/contactos/`, no `5174`).
- [x] **2.4** Suite completa en verde y commit.

## Sección 3 — Auditoría de accesibilidad rota ⬜ (gravedad media)

**Síntoma:** las 8 pruebas de `frontend/e2e/accesibilidad.spec.ts` fallan antes de auditar. **Hoy no se sabe si la app cumple WCAG.**
**Causa:**
- la prueba usa rutas absolutas (`/login`, `/contactos`…) que caen en la página en blanco de la Sección 2;
- `scripts/e2e.ps1` corre contra la base real con el venv de Windows, fuera de Docker.

- [x] **3.1** Pasar a relativas las rutas de `goto` y de `navegar()` en `accesibilidad.spec.ts`, para que respeten `/contactos/`.
- [x] **3.2** Correrla en el stack aislado y anotar las violaciones. Corrida n.º 1 (2026-11-29): 16/20 en verde, **0 violaciones axe** en el login y en las 9 pantallas (claro y oscuro). Fallas:
  - pruebas desactualizadas: la búsqueda de contactos se llama «Buscar por documento, nombre o placa» y el botón de la cuenta muestra el primer nombre (ya no «Cuenta…»), lo que impedía auditar la ficha 360, los diálogos y el menú de usuario;
  - **WCAG 1.4.10 (reflujo):** a 320 px la barra superior se desborda 36 px (botones de la derecha con `shrink-0`). Corrección: el nombre se recorta con puntos suspensivos y los botones de icono quedan fijos en 44 px.
- [x] **3.3** Corregir cada violación con TDD: primero una prueba unitaria cuando aplique, y al final la auditoría con 0 violaciones en modo claro y oscuro. Corrida n.º 2 (2026-11-29): **20/20 E2E en verde, 0 violaciones**. El reflujo no se puede probar en jsdom: lo cubre la prueba E2E de 320 px.
- [x] **3.4** Renombrar `scripts/e2e-roles.sh` a `scripts/e2e.sh`, que corra todas las E2E, y retirar `scripts/e2e.ps1`. Actualizar `docs/manual-admin.md` (hoy dice que la auditoría corre con `e2e.ps1`).
- [x] **3.5** Suite completa en verde y commit.

## Sección 4 — Ruido en los registros del backend ⬜ (gravedad baja)

**Síntoma:** cada visita sin sesión deja `WARNING django.request: Unauthorized: /api/v1/auth/refresh`. Es lo esperado, pero tapa los avisos reales.

- [x] **4.1 Rojo:** prueba en pytest de que un refresco anónimo devuelve 401 sin dejar un registro WARNING.
- [x] **4.2 Verde:** registrar ese caso como INFO en la vista de refresco o con un filtro de logging.
- [x] **4.3** Suite completa en verde y commit.

## Sección 5 — Cierre ⬜

- [x] **5.1** Commit de las pruebas E2E por rol (tarea 0.9) y de lo que falte de las secciones 1 a 4.
- [x] **5.2** Sacar `frontend/test-results/` del repositorio (está versionado y Playwright lo cambia en cada corrida): `git rm -r --cached frontend/test-results` y agregarlo a `.gitignore`.
- [x] **5.3** `CLAUDE.md`: agregar los comandos E2E (`bash scripts/e2e.sh`).
- [x] **5.4** Push a `main` y confirmar que `origin/main` quedó igual al local.

## Sección 6 — Pendientes que dependen de la empresa ⬜

No bloquean las secciones anteriores. Marcar cuando haya respuesta.

- [x] **6.1** Formato de la fecha de nacimiento en el Excel SARLAFT. Respuesta (2026-11-29): fecha de Excel, como la planilla. Ahora va como fecha real de Excel con formato `dd/mm/aaaa` (estilo agregado a la plantilla sin tocar los existentes).
- [x] **6.2** Recibo de Motoestética. Respuesta: es una sede de CHECK LTDA. y el recibo es el mismo; se agrega la sede donde se creó. Cada abono guarda `sede` (`EMPRESA` del servidor, migración `abonos/0003`) y el recibo muestra «Sede: …».
- [x] **6.3** ~~Comparar el recibo impreso con el físico.~~ Descartada: el recibo físico se dejará de usar.
- [x] **6.4** ~~Importación SARLAFT en el servidor de despliegue.~~ Descartada: la entrega será en un servidor local de la red interna (HTTP, con `docker-compose.local.yml`) y el SARLAFT no se importa de golpe; se toma en cada RTM. El SARLAFT sigue exigiéndose como hoy (al crear y editar contactos y en la RTM).
- [x] **6.5** Regla nueva de respaldos: antes de restaurar o importar, preguntar si el respaldo viene del software antiguo (SQL de MySQL de ~2009) o del actual (PostgreSQL). Documentado en `CLAUDE.md` y `docs/manual-admin.md`.
