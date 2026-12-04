# Mejoras pedidas por CHECK LTDA. (2026-12-03) — Plan de implementación

> **Para agentes:** SUB-SKILL OBLIGATORIA: usar superpowers:subagent-driven-development (recomendado) o superpowers:executing-plans para ejecutar este plan tarea por tarea. Los pasos usan casillas (`- [ ]`) para el seguimiento.

**Objetivo:** atender la lista de mejoras de CHECK LTDA. (formatos, WhatsApp, observaciones, llamadas, corrección de placa y cédula, SARLAFT y RTM aprobada/rechazada con reingreso) sin romper las reglas del negocio de `CLAUDE.md`.

**Arquitectura:** cambios por tema en el monolito Django 5.2 + DRF (`backend/apps/`) y el SPA React 18 (`frontend/src/features/`). La pieza grande (Tareas 9–12) cambia la llave de la RTM de `certificado` a un `id` propio, para que una RTM rechazada pueda existir sin certificado; el resto son cambios acotados.

**Stack:** Django 5.2, DRF, PostgreSQL 17, pytest; React 18 + TS + Vite + Tailwind 4, TanStack Query, Zod, Vitest; Playwright (E2E). Todo corre en Docker (ver `CLAUDE.md`).

**Spec:** la lista de la empresa y sus respuestas, resumidas en la sección «Requisitos» de este archivo (no hay otro documento).

## Requisitos (lo que pidió la empresa)

| # | Requisito | Estado hoy | Tarea |
|---|---|---|---|
| R1 | Documento y NIT sin puntos al ver los detalles; **con puntos en los recibos de abonos** | Sin puntos ya en toda la app (commit `58ad43f`), **también en el recibo** (falta la excepción) | 1 |
| R2 | Teléfono sin espacios; **con espacios en los recibos** | Hecho (`formatearTelefono`); el recibo usa los teléfonos de la sede tal cual | 1 (verificar) |
| R3 | Editar el número de cédula desde el admin de Django | No existe; la cédula (`nip`) es la llave primaria del contacto | 8 |
| R4 | Tipo de vehículo «Automóvil» | Hecho en backend y frontend (`automovil`) | — |
| R5 | Corregir la placa de un SOAT o RTM mal digitada, sin anular | No existe; la placa es la llave primaria de la moto | 7 |
| R6 | Botón «Registrar llamada» en los detalles de la moto, motivo RTM, SOAT o Ambos | No existe | 5 |
| R7 | RTM: campo «¿Aprobada?»; rechazada sin certificado | No existe; `certificado` es la llave primaria | 9, 10, 12 |
| R8 | Editar las revisiones (también las rechazadas) desde los detalles de la moto | Editar existe, pero exige certificado | 10, 12 |
| R9 | Reingreso: una sola vez, dentro de 15 días calendario del rechazo; pide certificado, fecha de aprobación, vencimiento (1 año) y RUNT; no vuelve a entrar al SARLAFT; si se rechaza otra vez, se cierra | No existe | 11, 12 |
| R10 | Una RTM rechazada no tiene vencimiento ni entra a llamadas de renovación | — | 10 |
| R11 | SARLAFT: solo nace de «Agregar RTM» (aprobada o rechazada en la primera visita = el cliente pagó la prueba); crear moto o registrar solo SOAT no genera SARLAFT | Ya es así (la exportación sale solo de RTM); falta cubrir con pruebas y contar rechazadas | 6, 10 |
| R12 | Bug: un cliente con SARLAFT ya actualizado no debe volver a ser pedido al agregar otra RTM | El código no lo explica; falta un caso real | 6 |
| R13 | Campo «Observaciones» (500 caracteres) en el contacto, sobre las preferencias de llamada; lo editan usuario y administrador | No existe | 3 |
| R14 | Ícono de WhatsApp junto al celular en la ficha del contacto (`https://wa.me/57<celular>` limpio) | No existe | 2 |
| R15 | En Llamadas: mostrar celular **y teléfono**, con el mismo acceso a WhatsApp | Solo muestra celular | 2 |
| R16 | Calendario cortado en Llamadas | Causa hallada: `.glass-panel { overflow: hidden }` (`frontend/src/styles/index.css:257`) recorta el popover de `CampoFecha` | 4 |
| R17 | Llamadas: por defecto «Vence desde/hasta» = hoy (lo que vence hoy) | Hecho (`PaginaLlamadas.tsx:197` y `:284`) | — (verificar en servidor) |
| R18 | Vencimientos del mismo día en Llamadas | Resuelto según la empresa | — |

## Restricciones globales

- **TDD obligatorio:** prueba primero, verla fallar, código mínimo, verde. La suite entera debe pasar; cobertura ≥ 85 % en backend y frontend.
- **Comandos (Docker):** los de `CLAUDE.md`. Backend: `docker compose --profile pruebas run --rm pruebas-backend pytest <archivo> --no-cov`; barrera: `… sh -c "ruff check apps tests && ruff format --check apps tests && mypy apps && python manage.py makemigrations --check --dry-run"`. Frontend: `docker compose --profile pruebas run --rm pruebas-frontend sh -c "npx vitest run --coverage && npx tsc -b && npx eslint ."`. E2E: `bash scripts/e2e.sh`.
- **Ramas:** el código compartido se hace en `main` y se lleva a `local` con `git cherry-pick` (las diferencias entre ramas son solo de despliegue: ruta `/contactos/`, nginx, compose). Commits en español: `feat(ámbito): …` / `fix(ámbito): …`, con la línea `Co-Authored-By` de la sesión.
- **API:** `/api/v1`, errores RFC 7807 con `errors` por campo (422), `Idempotency-Key` en POST/PUT/PATCH, serializers estrictos (campos desconocidos → 422).
- **Nada se borra:** contactos se inhabilitan, RTM/SOAT se anulan, motos se desasocian. Ninguna tarea agrega borrados.
- **RN-12 sin exportación:** ninguna tarea agrega rutas de exportación ni impresión; `tests/test_contrato_api.py::RUTAS_EXPORTACION_PERMITIDAS` no cambia.
- **Toda corrección de datos queda auditada** con `apps.comun.vistas.auditar(request, accion, objeto, cambios)`.
- **Datos reales:** antes de aplicar en el servidor una migración de las Tareas 3 o 9, respaldo: `docker exec check_db pg_dump -U check_app -d check_contactos -Fc > respaldos/<nombre>.dump`.
- **Manuales:** cada tarea con cambio visible actualiza `docs/manual-usuario.md` (y `docs/manual-admin.md` en la Tarea 8) en el mismo commit.

## Foco de revisión

1. **Migración de llave de la RTM con datos reales (Tarea 9):** abonos y usos de abono que apuntan a una RTM deben seguir apuntando a la misma RTM después de migrar. Prueba de migración con datos sembrados.
2. **Corregir placa o cédula hacia una llave que ya existe:** nunca fusionar en silencio; la placa existente se reasigna y la cédula existente se rechaza con el nombre del cliente (Tareas 7 y 8).
3. **Reingreso en el día 15 y en el 16:** el día 15 se permite y el 16 se rechaza, contando en hora de Bogotá (`hoyBogota` / `timezone.localdate()`) (Tarea 11).
4. **Celulares raros para WhatsApp:** con espacios, puntos, `+57`, fijo de 7 dígitos o vacío. Solo un celular colombiano de 10 dígitos que empiece por 3 genera enlace (Tarea 2).
5. **Editar solo «Observaciones» a un contacto del software antiguo con SARLAFT incompleto** no debe exigir el SARLAFT (Tarea 3).

---

### Task 1: ✅ Documento con puntos solo en el recibo de abono

**Archivos:**
- Modificar: `frontend/src/utils/formatters.ts` (junto a `formatearDocumento`, línea ~68)
- Modificar: `frontend/src/features/abonos/PaginaReciboAbono.tsx:84`
- Prueba: `frontend/src/test/formatters.test.ts`, `frontend/src/test/abonos.test.tsx`

**Interfaces:**
- Produce: `formatearDocumentoConPuntos(valor: string | null | undefined): string`

- [x] **Paso 1: Pruebas que fallan**
  - `formatearDocumentoConPuntos("1096223757") === "1.096.223.757"`; `("900123456-7") === "900.123.456-7"` (agrupa solo la parte numérica antes del guion); `("PA12345") === "PA12345"` (pasaporte alfanumérico, sin cambios); `(null) === "—"`.
  - Recibo de abono: muestra `1.096.223.757` para la cédula del cliente; la ficha del contacto sigue mostrando `1096223757`.
- [x] **Paso 2:** correr `npx vitest run src/test/formatters.test.ts` → falla (función no existe).
- [x] **Paso 3:** implementar con `Intl.NumberFormat("es-CO")` sobre los dígitos iniciales; usarla solo en `PaginaReciboAbono.tsx`.
- [x] **Paso 4:** verificar que el recibo muestra los teléfonos de la sede tal como vienen (con espacios) y que ningún otro archivo usa la función nueva: `grep -rn formatearDocumentoConPuntos frontend/src` → solo formatters y recibo.
- [x] **Paso 5:** suite frontend en verde → commit `fix(abonos): el recibo muestra el documento con puntos`.

### Task 2: ✅ WhatsApp y teléfono en la ficha y en Llamadas

**Archivos:**
- Modificar: `frontend/src/utils/formatters.ts`
- Crear: `frontend/src/components/ui/EnlaceWhatsApp.tsx`
- Modificar: `frontend/src/features/contactos/PaginaFichaContacto.tsx:151-152`, `frontend/src/features/llamadas/PaginaLlamadas.tsx` (columnas de las tres pestañas, líneas ~207 y ~309)
- Modificar: `backend/apps/llamadas/por_llamar.py:93` (anotar `telefono=F("moto__contacto__telefono")`) y su serializer (`telefono = serializers.CharField()`, junto a `celular`, línea ~112); cumpleaños: agregar `telefono` a la fila de `llamadas-cumpleanos/por-llamar`
- Prueba: `frontend/src/test/formatters.test.ts`, `frontend/src/test/whatsapp.test.tsx` (crear: componente, ficha y llamadas), `backend/tests/test_por_llamar.py`

**Interfaces:**
- Produce: `enlaceWhatsApp(celular: string | null | undefined): string | null`; componente `<EnlaceWhatsApp celular={string | null} />` (no renderiza nada si `enlaceWhatsApp` da `null`).
- Produce (API): las filas de `/api/v1/llamadas-rtm/por-llamar`, `/llamadas-soat/por-llamar` y `/llamadas-cumpleanos/por-llamar` traen `telefono: string`.

- [x] **Paso 1: Pruebas que fallan**
  - `enlaceWhatsApp("300 123 4567") === "https://wa.me/573001234567"`; `("300.123.4567")` igual; `("+57 300 123 4567")` y `("573001234567")` igual (quita el 57 inicial si quedan 12 dígitos); `("6076543210")` → `null` (fijo); `("1234567")` → `null`; `("")` y `(null)` → `null`.
  - `EnlaceWhatsApp`: `<a href=… target="_blank" rel="noopener noreferrer" aria-label="Escribir por WhatsApp al 3001234567">` con ícono `aria-hidden`.
  - Ficha: junto a «Celular» aparece el enlace; junto a «Teléfono» también, si es un celular válido.
  - Llamadas: cada pestaña tiene columna «Teléfono» y el enlace de WhatsApp en la celda del celular.
  - Backend: `test_por_llamar_incluye_telefono` para RTM, SOAT y cumpleaños.
- [x] **Paso 2:** correr las pruebas → fallan.
- [x] **Paso 3:** implementar. Ícono: `MessageCircle` de lucide-react (el proyecto no trae marcas); objetivo táctil ≥ 24×24 px y foco visible (WCAG 2.5.8 / 2.4.7).
- [x] **Paso 4:** suites backend y frontend en verde.
- [x] **Paso 5:** commit `feat(contactos,llamadas): acceso a WhatsApp y teléfono en llamadas`.

### Task 3: ✅ Campo «Observaciones» del contacto

**Archivos:**
- Modificar: `backend/apps/contactos/models.py` (`observaciones = models.CharField("observaciones", max_length=500, blank=True, default="")`)
- Crear: migración `contactos/0006_contacto_observaciones` (generada en el contenedor)
- Modificar: `backend/apps/contactos/serializers.py` (lectura y escritura; `PREFERENCIAS` (línea 15) pasa a llamarse `CAMPOS_SIN_SARLAFT` e incluye `"observaciones"`)
- Crear: `frontend/src/features/contactos/ObservacionesFicha.tsx`
- Modificar: `frontend/src/features/contactos/PaginaFichaContacto.tsx` (encima de `<PreferenciasFicha>`, línea 160), `frontend/src/services/esquemas.ts` (campo en el esquema del contacto)
- Prueba: `backend/tests/test_contacto_sarlaft.py`, `backend/tests/test_permisos.py`, `frontend/src/test/contactos_observaciones.test.tsx` (crear)

**Interfaces:**
- Produce (API): `observaciones: string` en `GET /api/v1/contactos/<nip>`; `PATCH` con solo `{"observaciones": …}` (más campos `contactar_*` opcionales) no valida el SARLAFT.

- [x] **Paso 1: Pruebas que fallan**
  - `test_patch_solo_observaciones_no_exige_sarlaft`: contacto del software antiguo (SARLAFT incompleto) + `PATCH {"observaciones": "Prefiere WhatsApp"}` → 200.
  - `test_observaciones_mas_de_500_es_422`: 501 caracteres → 422 con `errors.observaciones`.
  - `test_usuario_edita_observaciones` (rol usuario) → 200; rol observador → 403.
  - Ficha: la sección «Observaciones» aparece entre los datos y las preferencias; botón «Editar observaciones» → área de texto con contador «n/500» → «Guardar»; tras guardar se ve el texto nuevo.
- [x] **Paso 2:** correr → fallan.
- [x] **Paso 3:** implementar; la migración se genera con `pruebas-backend python manage.py makemigrations contactos -n contacto_observaciones`.
- [x] **Paso 4:** barrera backend (incluye `makemigrations --check`) y suite frontend en verde; actualizar `docs/manual-usuario.md` (ficha del contacto).
- [x] **Paso 5:** commit `feat(contactos): observaciones del contacto`.

### Task 4: ✅ Calendario completo en Llamadas

**Archivos:**
- Modificar: `frontend/src/components/ui/CampoFecha.tsx:228` (el popover)
- Prueba: `frontend/src/test/campo_fecha.test.tsx`, `frontend/e2e/llamadas-calendario.spec.ts` (crear)

**Interfaces:** ninguna nueva.

- [x] **Paso 1: Prueba E2E que falla:** en `/llamadas`, pestaña RTM, abrir «Vence desde» y comprobar que el `role="dialog"` «Calendario: Vence desde» queda entero dentro de la ventana y que nada lo tapa: `document.elementFromPoint` en sus cuatro esquinas devuelve un nodo dentro del diálogo. Correr con `bash scripts/e2e.sh npx playwright test e2e/llamadas-calendario.spec.ts` → falla.
- [x] **Paso 2:** renderizar el popover con `createPortal(…, document.body)` y posición `fixed`, calculada con `getBoundingClientRect()` del campo; reubicar al hacer scroll o resize; volteo hacia arriba si no cabe abajo. No se quita `overflow: hidden` de `.glass-panel` (recorta el brillo del vidrio). Se conservan el foco, Escape y el cierre al hacer clic afuera que ya tiene el componente.
- [x] **Paso 3:** las pruebas Vitest de `CampoFecha` siguen en verde; la E2E pasa; `e2e/accesibilidad.spec.ts` en verde.
- [x] **Paso 4:** commit `fix(ui): el calendario no queda cortado dentro de los paneles`.

### Task 5: ✅ «Registrar llamada» desde los detalles de la moto

**Archivos:**
- Crear: `frontend/src/features/motos/DialogoLlamadaMoto.tsx`
- Modificar: `frontend/src/features/motos/PaginaMotos.tsx` (junto a «Agregar RTM / Agregar SOAT / Abono», líneas ~146-153)
- Prueba: `frontend/src/test/motos_llamada.test.tsx` (crear)

**Interfaces:**
- Consume: `POST /api/v1/llamadas-rtm` y `POST /api/v1/llamadas-soat` (campos de escritura actuales: `placa`, `fecha` objetivo, `estado`, `observacion`).
- Produce: `<DialogoLlamadaMoto placa: string; vencRtm: string | null; vencSoat: string | null; alCerrar: () => void />`.

- [x] **Paso 1: Pruebas que fallan (MSW)**
  - El botón «Registrar llamada» aparece si el usuario tiene `llamadas.add_llamadartm` o `llamadas.add_llamadasoat`; el motivo ofrece solo los permitidos.
  - Motivo RTM → un `POST /llamadas-rtm` con `fecha` = vencimiento de la RTM vigente de la moto (o hoy si no hay).
  - Motivo «Ambos» → `POST /llamadas-rtm` y `POST /llamadas-soat`, cada uno con su `Idempotency-Key`. Si el segundo falla, el diálogo dice cuál se guardó y cuál no, y permite reintentar solo el que falló.
- [x] **Paso 2:** correr → fallan.
- [x] **Paso 3:** implementar. Reutilizar los campos y la validación Zod de `DialogoNuevaLlamada` (`PaginaLlamadas.tsx:69`); si hace falta, extraer el formulario compartido a `frontend/src/features/llamadas/FormularioLlamada.tsx`.
- [x] **Paso 4:** suite frontend en verde; manual de usuario (detalles de la moto).
- [x] **Paso 5:** commit `feat(motos): registrar llamada desde los detalles de la moto`.

### Task 6: ✅ (paso 2 pospuesto: la empresa aún no tiene un caso real) SARLAFT — reglas cubiertas y bug de «sigue pidiendo»

**Archivos:**
- Prueba: `backend/tests/test_revision_presentante.py`, `backend/tests/test_sarlaft_exportar.py`
- Modificar (solo si una prueba falla): `backend/apps/revisiones/serializers.py:117-170`, `frontend/src/features/revisiones/FormularioRevision.tsx:185-230`

**Interfaces:** ninguna nueva.

- [x] **Paso 1: Pruebas de las reglas (deben pasar ya; si alguna falla, es un bug y se corrige con TDD)**
  - `test_crear_moto_no_aparece_en_sarlaft`: moto nueva con propietario → la exportación del período no lo incluye.
  - `test_solo_soat_no_aparece_en_sarlaft`: moto + SOAT → no aparece.
  - `test_propietario_actualizado_no_se_pide_otra_vez`: contacto con SARLAFT incompleto → `POST /revisiones` da 422 «Actualice el SARLAFT»; `PATCH /contactos/<nip>` con los siete obligatorios → 200; `POST /revisiones` de nuevo → 201.
  - Frontend: con el contacto completo, el formulario de RTM no muestra «El propietario tiene el SARLAFT incompleto» (la consulta `["contactos","detalle",nip]` se refresca tras editar el contacto).
- [ ] **Paso 2:** pedir a la empresa un caso real (cédula y texto «Faltan: …» del aviso) y reproducirlo con una prueba con esos valores; corregir la causa que muestre.
- [x] **Paso 3:** suites en verde → commit `test(sarlaft): …` (y `fix(sarlaft): …` si hubo corrección).

### Task 7: ✅ Corregir la placa de una RTM o un SOAT

**Archivos:**
- Crear: `backend/apps/comun/llaves.py` (mover `cambiar_llave` desde `backend/apps/revisiones/serializers.py:241` y generalizarla)
- Crear: `backend/apps/revisiones/corregir_placa.py`
- Modificar: `backend/apps/revisiones/views.py` (acciones `cambiar-placa` en RTM y SOAT)
- Modificar: `frontend/src/features/revisiones/AccionesDocumentos.tsx` (acción «Corregir placa» con diálogo)
- Prueba: `backend/tests/test_corregir_placa.py`, `frontend/src/test/corregir_placa.test.tsx` (crear)

**Interfaces:**
- Produce: `cambiar_llave(instancia: Model, nueva: str) -> Model` en `apps/comun/llaves.py` (misma semántica que hoy: lleva las relaciones inversas a la llave nueva dentro de la transacción; FKs diferidas).
- Produce: `corregir_placa(documento: Revision | Soat, placa_nueva: str, request: Request) -> Revision | Soat`.
- Produce (API): `POST /api/v1/revisiones/<id>/cambiar-placa` y `POST /api/v1/soat/<numero>/cambiar-placa`, cuerpo `{"placa": str}`, permiso `change_revision` / `change_soat` (usuario y administrador).

Reglas de `corregir_placa`, en este orden:
1. La placa nueva se normaliza con `normalizar_placa`; igual a la actual → 422 `errors.placa`.
2. **La placa nueva ya existe:** el documento pasa a esa moto (`moto_id`); también sus líneas y usos de abono que apuntan a ese documento.
3. **No existe y la moto vieja no tiene otros registros** (otras RTM/SOAT, abonos, llamadas): se corrige la placa de la moto con `cambiar_llave(moto, placa_nueva)` (lleva todo, incluidas las llamadas con `db_column="placa"`).
4. **No existe y la moto vieja sí tiene otros registros:** se crea la moto con la placa nueva copiando propietario, marca, línea, tipo y cilindraje, y el documento pasa a ella.
5. Auditoría: `auditar(request, "corregir_placa", documento, {"placa": [vieja, nueva]})`. La respuesta trae `moto_anterior_sin_registros: bool` para avisar en pantalla (no se borra nada).

- [x] **Paso 1: Pruebas que fallan:** una por regla (`test_reasigna_a_placa_existente`, `test_renombra_moto_sin_otros_registros`, `test_crea_moto_si_la_vieja_tiene_otros_registros`, `test_misma_placa_es_422`, `test_observador_403`, `test_queda_auditado`, `test_abono_del_documento_sigue_al_documento`). Las pruebas actuales de cambio de certificado se mantienen en verde tras mover `cambiar_llave`.
- [x] **Paso 2:** correr → fallan.
- [x] **Paso 3:** implementar backend y diálogo frontend (campo placa con `CampoPlacaMoto`; mensaje final según la regla aplicada).
- [x] **Paso 4:** barrera backend + suite frontend en verde; manual de usuario.
- [x] **Paso 5:** commit `feat(revisiones): corregir la placa de una RTM o un SOAT`.

> La ruta de la RTM usa `<id>` porque la Tarea 9 cambia su llave. Si la Tarea 7 se hace antes de la 9, se usa `<certificado>` y la 9 la cambia junto con las demás.

### Task 8: ✅ Corregir la cédula desde el admin de Django

**Archivos:**
- Crear: `backend/apps/contactos/corregir_documento.py`
- Modificar: `backend/apps/contactos/admin.py` (vista propia `<nip>/corregir-documento/` con formulario; `nip` en `readonly_fields` del formulario normal)
- Prueba: `backend/tests/test_corregir_documento.py`

**Interfaces:**
- Consume: `cambiar_llave` (Tarea 7).
- Produce: `corregir_documento(contacto: Contacto, nip_nuevo: str, quien: str) -> Contacto`; lanza `DatosInvalidos({"nip": ["Ya existe un cliente registrado con esta cédula (<NOMBRE>)."]})` si existe.

- [x] **Paso 1: Pruebas que fallan**
  - `test_cambia_nip_y_conserva_relaciones`: contacto con moto, RTM como presentante, abono, uso de abono y llamada de cumpleaños → todos apuntan al nip nuevo; el viejo no existe.
  - `test_nip_existente_rechaza_con_nombre`: mensaje exacto `Ya existe un cliente registrado con esta cédula (JUAN PÉREZ).`; no cambia nada.
  - `test_admin_normal_no_edita_nip` (campo de solo lectura: editar la llave en el admin de Django crearía un contacto duplicado).
  - `test_vista_corregir_documento_queda_auditada` y `test_solo_staff_entra` (302 al login para no staff).
- [x] **Paso 2:** correr → fallan.
- [x] **Paso 3:** implementar. Normalizar el nip igual que `ContactoEscrituraSerializer.validate_nip`; botón «Corregir documento» en la ficha del admin.
- [x] **Paso 4:** barrera backend en verde; `docs/manual-admin.md` (cómo corregir una cédula).
- [x] **Paso 5:** commit `feat(contactos): corregir el documento de un contacto desde el admin`.

### Task 9: ✅ La RTM pasa a tener llave propia (`id`)

**Archivos:**
- Modificar: `backend/apps/revisiones/models.py:32-60` (`id = models.BigAutoField(primary_key=True)`; `certificado = models.CharField(max_length=45, null=True, blank=True, unique=True)`)
- Crear: migraciones en `revisiones` y `abonos` (escritas a mano donde haga falta: ver Paso 3)
- Modificar: `backend/apps/revisiones/views.py` y `serializers.py` (`lookup_field = "id"`; el certificado deja de cambiarse con `cambiar_llave`: es un campo más); `backend/apps/abonos/` donde se filtre por `revision_id`
- Modificar: frontend donde la RTM se identifica por certificado (rutas y llamadas a `/revisiones/<certificado>` en `AccionesDocumentos.tsx`, `PaginaRevisiones.tsx`, `PaginaMotos.tsx`, abonos); esquema Zod de la RTM con `id: number`
- Prueba: `backend/tests/test_migracion_llave_rtm.py` (con `django.db.migrations.executor.MigrationExecutor`: `migrate` al estado anterior, sembrar, `migrate` al final; el proyecto no trae `django-test-migrations`), pruebas existentes de RTM y abonos

**Interfaces:**
- Produce (API): la RTM trae `id: int` y `certificado: str | null`; rutas `/api/v1/revisiones/<id>`. Las rutas por certificado dejan de existir (cambio de contrato: se actualiza `tests/test_contrato_api.py`).

- [x] **Paso 1: Prueba de migración que falla:** con el estado anterior, sembrar 2 RTM, un abono con `revision` y un uso con `revision`; migrar; comprobar que cada abono y cada uso apuntan al `id` de la misma RTM (por certificado) y que `certificado` sigue siendo único.
- [x] **Paso 2:** correr → falla.
- [x] **Paso 3: Migraciones, en este orden:**
  1. `revisiones`: agregar `nuevo_id` (bigint, nullable) y llenarlo con una secuencia.
  2. `abonos`: agregar `revision_nueva` (FK nullable a `nuevo_id`) en `Abono` y en el modelo de usos; llenar con `UPDATE … FROM revisiones_revision WHERE certificado = revision_id`.
  3. Quitar las FK viejas, cambiar la llave primaria a `nuevo_id` (renombrado a `id`), dejar `certificado` nullable y único, renombrar `revision_nueva` → `revision`.
  4. Comprobar que `makemigrations --check` queda limpio con los modelos finales.
- [x] **Paso 4:** todas las pruebas de RTM, abonos y llamadas en verde (ajustar las que usaban el certificado como llave); suite frontend en verde.
- [x] **Paso 5:** E2E completa (`bash scripts/e2e.sh`) sin fallas nuevas.
- [x] **Paso 6:** commit `refactor(revisiones): la RTM tiene llave propia; el certificado es único y opcional`.

### Task 10: ✅ RTM aprobada o rechazada

**Archivos:**
- Modificar: `backend/apps/revisiones/models.py` (`resultado = models.CharField(max_length=10, choices=[("APROBADA","Aprobada"),("RECHAZADA","Rechazada")], default="APROBADA", db_index=True)`; `fecha_revision = models.DateField(null=True, blank=True, db_index=True)`: día de la primera visita); migración que llena `fecha_revision = fecha_certificado` en las existentes
- Modificar: `backend/apps/revisiones/serializers.py` (validación por resultado)
- Modificar: `backend/apps/contactos/sarlaft.py:126` (exportación por `fecha_revision`, incluye rechazadas)
- Modificar: `backend/apps/llamadas/por_llamar.py:41` y el tablero (excluir `RECHAZADA`)
- Prueba: `backend/tests/test_rtm_resultado.py`, pruebas de exportación SARLAFT y de llamadas

**Interfaces:**
- Produce (API): RTM con `resultado: "APROBADA" | "RECHAZADA"` y `fecha_revision: date`.

Reglas:
- **APROBADA:** `certificado` y `fecha_certificado` obligatorios; `fecha_venc_certificado` por defecto `sugerir_vencimiento(fecha_certificado)` (`revisiones/serializers.py:231`).
- **RECHAZADA:** `fecha_revision` obligatoria; `certificado`, `fecha_certificado`, `fecha_venc_certificado` y RUNT deben ir vacíos (si llegan → 422 por campo).
- El SARLAFT se toma igual en las dos (propietario o presentante).
- La exportación cuenta la RTM en el período de su `fecha_revision`, sin anuladas ni duplicadas, una fila por persona (como hoy).
- Llamadas de renovación y «RTM por vencer» del tablero: solo `APROBADA`.

- [x] **Paso 1: Pruebas que fallan:** `test_rechazada_sin_certificado_201`, `test_rechazada_con_certificado_422`, `test_aprobada_sin_certificado_422`, `test_aprobada_sugiere_vencimiento_un_ano` (incluye 29-feb → 28-feb), `test_rechazada_aparece_en_sarlaft_del_periodo`, `test_rechazada_no_genera_llamada`, `test_rechazada_no_cuenta_en_tablero`, `test_migracion_llena_fecha_revision`.
- [x] **Paso 2:** correr → fallan.
- [x] **Paso 3:** implementar backend.
- [x] **Paso 4:** barrera backend en verde.
- [x] **Paso 5:** commit `feat(revisiones): RTM aprobada o rechazada`.

### Task 11: ✅ Reingreso

**Archivos:**
- Modificar: `backend/apps/revisiones/models.py` (`fecha_reingreso = models.DateField(null=True, blank=True)`)
- Crear: `backend/apps/revisiones/reingreso.py`
- Modificar: `backend/apps/revisiones/views.py` (acción `POST /api/v1/revisiones/<id>/reingreso`)
- Prueba: `backend/tests/test_reingreso.py`

**Interfaces:**
- Produce: `registrar_reingreso(revision: Revision, datos: dict[str, Any], request: Request) -> Revision`.
- Produce (API): `POST /api/v1/revisiones/<id>/reingreso` con `{resultado, fecha_reingreso, certificado?, fecha_venc_certificado?, nro_autodeclaracion_runt?, nro_solicitud_runt?, nro_certificado_runt?, fecha_registro_runt?}`; respuesta: la RTM actualizada. Campo de lectura `reingreso_disponible: bool` en la RTM.

Reglas:
- Solo sobre una RTM `RECHAZADA`, no anulada, sin `fecha_reingreso`; si no → 409 «Esta revisión no admite reingreso.»
- `fecha_reingreso − fecha_revision` ≤ 15 días calendario; si no → 409 «Pasaron más de 15 días desde el rechazo: registre una RTM nueva.»
- **Aprobada en el reingreso:** la misma RTM pasa a `APROBADA`; `certificado` obligatorio y único; `fecha_certificado = fecha_reingreso`; vencimiento por defecto `sugerir_vencimiento(fecha_reingreso)`; RUNT opcional. **No** cambia `fecha_revision`: el SARLAFT sigue contado una sola vez, en la primera visita.
- **Rechazada en el reingreso:** queda `RECHAZADA` con `fecha_reingreso` puesta; se cierra (ya no admite reingreso).
- Auditoría: `auditar(request, "reingreso", revision, cambios)`.

- [x] **Paso 1: Pruebas que fallan:** `test_reingreso_aprobado_completa_la_rtm`, `test_reingreso_dia_15_permitido`, `test_reingreso_dia_16_409`, `test_segundo_reingreso_409`, `test_reingreso_sobre_aprobada_409`, `test_reingreso_rechazado_cierra`, `test_reingreso_no_duplica_sarlaft` (la persona sale una vez en la exportación), `test_certificado_repetido_422`, `test_reingreso_disponible_en_lectura`.
- [x] **Paso 2:** correr → fallan.
- [x] **Paso 3:** implementar con `select_for_update()` sobre la RTM (dos clics seguidos no hacen dos reingresos).
- [x] **Paso 4:** barrera backend en verde.
- [x] **Paso 5:** commit `feat(revisiones): reingreso de una RTM rechazada`.

### Task 12: ✅ Pantallas de RTM aprobada/rechazada y reingreso

**Archivos:**
- Modificar: `frontend/src/features/revisiones/FormularioRevision.tsx` (pregunta «¿Fue aprobada?» Sí/No al inicio; con «No» se ocultan certificado, fechas de certificado/vencimiento y RUNT, y se pide «Fecha de la revisión»)
- Crear: `frontend/src/features/revisiones/DialogoReingreso.tsx`
- Modificar: `frontend/src/features/motos/PaginaMotos.tsx` (lista de revisiones: columna «Resultado», botón «Editar» en todas y «Reingreso» si `reingreso_disponible`), `frontend/src/features/revisiones/PaginaRevisiones.tsx` (columna «Resultado»)
- Prueba: `frontend/src/test/revision_resultado.test.tsx` y `frontend/src/test/reingreso.test.tsx` (crear); `frontend/e2e/reingreso.spec.ts` (crear)

**Interfaces:**
- Consume: API de las Tareas 10 y 11.
- Produce: `<DialogoReingreso revision={Revision} alCerrar={() => void} />`.

- [x] **Paso 1: Pruebas que fallan (Vitest + MSW)**
  - «¿Fue aprobada?» = No → no hay campo de certificado; el envío lleva `resultado: "RECHAZADA"` sin certificado.
  - Editar una RTM rechazada no pide certificado.
  - El botón «Reingreso» solo aparece con `reingreso_disponible`, y el texto de ayuda dice hasta qué día puede volver (`fecha_revision` + 15 días).
  - Diálogo de reingreso: «¿Aprobó?» Sí → certificado (obligatorio), fecha de aprobación (hoy por defecto), vencimiento sugerido a un año, RUNT; «No» → solo fecha; un 409 se muestra como alerta con el `detail` del servidor.
- [x] **Paso 2:** correr → fallan.
- [x] **Paso 3:** implementar.
- [x] **Paso 4:** E2E `e2e/reingreso.spec.ts`: registrar RTM rechazada → aparece en el SARLAFT del período → reingreso aprobado → la persona sigue saliendo una sola vez y la RTM queda aprobada con vencimiento.
- [x] **Paso 5:** suites frontend y E2E en verde; manual de usuario (RTM rechazada y reingreso).
- [x] **Paso 6:** commit `feat(revisiones): pantallas de RTM rechazada y reingreso`.

### Task 13: ✅ Cierre (falta solo el despliegue en el servidor)

- [x] Llevar cada commit de `main` a `local` con `git cherry-pick` y correr allí la suite backend, la frontend y `bash scripts/e2e.sh`.
- [x] Revisión de código de toda la rama (superpowers:requesting-code-review).
- [x] Push de `main` y `local` (con aprobación del usuario).
- [ ] En el servidor: respaldo de la base → `git fetch && git checkout local && git reset --hard origin/local` → `docker compose up -d --build` → comprobar en un equipo de la oficina: R17 (llamadas con hoy por defecto), R1/R2 (recibo con puntos y espacios), calendario completo y un reingreso de prueba sobre una RTM de prueba anulada después.

## Fuera de alcance (decidido)

- **Alerta de seguimiento a los 10–12 días de un rechazo:** la empresa la mencionó como opcional («a lo sumo»). Se deja para después.
- **Fusionar contactos o motos duplicados:** no se hace; la corrección rechaza o reasigna, nunca fusiona.
- **Validar el SARLAFT en el admin de Django** (hoy el admin guarda sin validarlo): se anota como riesgo; la Tarea 8 solo agrega la corrección de cédula.

## Orden sugerido

1 → 2 → 3 → 4 → 5 → 6 (cambios pequeños, se pueden desplegar solos) → 7 → 8 → 9 → 10 → 11 → 12 → 13. Las Tareas 9–12 van juntas al servidor; antes de desplegarlas, respaldo de la base.
