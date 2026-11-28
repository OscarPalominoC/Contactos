# Referencia Técnica: Marco Legal MinTIC (Colombia), WCAG 2.1/2.2 AA y Criterios Estrictos de Accesibilidad

Esta especificación detalla de forma exhaustiva los requisitos técnicos, legales y operativos para garantizar que cualquier desarrollo web cumpla y supere el marco regulatorio colombiano (**Resolución MinTIC 1519 de 2020**, **NTC 5854**, **Ley 1618 de 2013**, **Ley 1712 de 2014**) e incorpore los estándares internacionales más estrictos (**W3C WCAG 2.1 AA**, criterios avanzados de **WCAG 2.2** y mejores prácticas de la Directriz GOV.CO).

---

## 1. Marco Jurídico y Regulatorio Colombiano (De Obligatorio Cumplimiento)

En Colombia, la accesibilidad digital no es una sugerencia técnica: es un mandato legal vinculante para todas las entidades públicas de orden nacional y territorial, órganos de control, y entidades privadas que presten servicios públicos o ejerzan funciones públicas ("Sujetos Obligados"):

1. **Resolución MinTIC 1519 de 2020 (Art. 3 y Anexo 1):**
   - Establece las directrices y estándares para publicar información en web.
   - Adopta formalmente las pautas de accesibilidad **WCAG 2.1 Nivel AA**.
   - Exige la implementación de criterios diferenciales para poblaciones en situación de discapacidad física, auditiva, visual o cognitiva.
2. **Norma Técnica Colombiana NTC 5854:**
   - Define los requisitos de accesibilidad para contenidos y aplicaciones web en Colombia (homologación nacional ICONTEC/MinTIC).
3. **Ley 1618 de 2013 (Art. 16 - Información y Comunicaciones):**
   - Obliga a garantizar el ejercicio pleno de los derechos de las personas con discapacidad, prohibiendo cualquier barrera informática, comunicativa o física.
4. **Ley 1712 de 2014 (Transparencia y Acceso a la Información) & Guía de Lenguaje Claro:**
   - Mandata el principio de divulgación proactiva y el uso estricto de **Lenguaje Claro** (comprensión ciudadana universal, sin burocracia léxica).
5. **Ley 1755 de 2015 (Regulación del Derecho Fundamental de Petición):**
   - Obliga a disponer de canales web expeditos y accesibles para la radicación de PQRSFD (Peticiones, Quejas, Reclamos, Sugerencias, Denuncias), con tiempos máximos de ley para respuesta.
6. **Integración con Centro de Relevo (MinTIC / FENASCOL):**
   - Toda plataforma con trámites o atención a la ciudadanía debe enlazar o integrar el acceso al **Centro de Relevo**, permitiendo a personas sordas comunicarse mediante intérpretes en línea de LSC (Lengua de Señas Colombiana).

---

## 2. Parámetros de Rigor Estricto (Nivel "AA+" y Proyecciones WCAG 2.2)

Para garantizar un estándar superior de calidad y blindar la plataforma ante auditorías de MinTIC, Procuraduría o axe-core, se aplican los siguientes requisitos de rigor estricto:

### 2.1 Enfoque No Oculto (*Focus Not Obscured* - WCAG 2.2 Criterio 2.4.11)
- Las cabeceras fijas o flotantes (`.glass-navbar` sticky) y barras de cookies jamás deben tapar el elemento que tiene el foco de teclado.
- **Regla CSS obligatoria:**
  ```css
  :where([id], a, button, input, select, textarea, [tabindex]) {
    scroll-margin-top: 5rem; /* 80px: compensa la navbar flotante */
  }
  ```

### 2.2 Objetivos Táctiles Estrictos (*Target Size* - WCAG 2.2 Criterio 2.5.8)
- Mínimo absoluto estricto: **24 × 24 px CSS** para cualquier enlace o botón secundario con espaciado perimetral.
- Mínimo institucional para botones primarios y campos de formulario: **44 × 44 px CSS** (`min-height: 2.75rem`).

### 2.3 Autenticación Accesible (*Accessible Authentication* - WCAG 2.2 Criterio 3.3.8)
- Prohibidos los CAPTCHAs basados en acertijos lógicos o cálculos matemáticos.
- Permitir siempre el pegado de contraseñas (`copy-paste`) y la integración fluida con gestores de contraseñas (1Password, Bitwarden, Google Password Manager).
- Atributos `autocomplete` correctos en todos los campos (`username`, `current-password`, `new-password`, `one-time-code`).

### 2.4 Entrada Redundante (*Redundant Entry* - WCAG 2.2 Criterio 3.3.7)
- Si un formulario solicita información ya provista en un paso anterior (ej. dirección de cobro vs. dirección de entrega), debe ofrecer casilla de autorrelleno o autocompletado para no forzar la reescritura.

### 2.5 Protección de Datos ante Caídas o Timeouts (Resiliencia Cognitiva)
- En formularios extensos de trámites públicos, persistir los borradores en `sessionStorage` para que una desconexión o expiración de token no borre el trabajo del usuario.

### 2.6 Regla Tipográfica de Títulos de Primer Nivel
- Todo título (`h1`-`h6`, `.title-text`, `.title-l1`, `.glass-title-primary`) lleva estrictamente `letter-spacing: 1px;`.

---

## 3. Lista de Chequeo Integral de Auditoría (Principios POUR)

### A. Requisitos de Estilo y Composición Glassmorphism Accesible
- [ ] **Translucidez selectiva:** Superficies translúcidas (`rgba()`) sin bloquear el plano inferior ni dejarlo 100 % transparente.
- [ ] **Desenfoque de fondo activo (`backdrop-filter`):** `backdrop-filter: blur(...)` activo para dispersar frecuencias del fondo y garantizar luminancia uniforme.
- [ ] **Borde perimetral de refracción:** Tarjetas y paneles con borde fino de `1px` semitransparente.
- [ ] **Luz especular direccional (*Glossy highlight*):** Reflejo sutil superior (1px) mediante `::before`.
- [ ] **Profundidad espacial:** Sombras multicapa suaves (`box-shadow`) que confirman elevación física.
- [ ] **Opacidad mínima de seguridad para texto:** Alfa mínimo no negociable de **0.80** en modo claro y **0.86** en modo oscuro (piso tolerable de **0.70/0.62** sobre fondos ilustrados estáticos sin orbes saturados).
- [ ] **Fondo de botones sólido o gradiente opaco:** Los botones de acción no usan transparencias difusas con texto blanco; el fondo del botón es sólido o un degradado con cada parada validada en contraste.
- [ ] **Halos decorativos acotados:** Los orbes o halos luminosos interiores/exteriores no exceden el 10 % de opacidad (`0.10`) detrás de zonas con contenido textual.
- [ ] **Fallback sin `backdrop-filter`:** CSS incluye `@supports not (backdrop-filter: blur(1px))` elevando la opacidad al 94–96 % en navegadores antiguos.

---

### B. Principio 1: Perceptible

#### Información no textual y multimedia
- [ ] **1.1.1 Contenido no textual (Nivel A):** Toda imagen no decorativa dispone de un atributo `alt` descriptivo. Imágenes decorativas llevan `alt=""` o `aria-hidden="true"`. Los logotipos institucionales especifican el nombre de la entidad.
- [ ] **1.2.1 Solo audio o solo vídeo pregrabado (Nivel A):** Se entrega transcripción textual completa.
- [ ] **1.2.2 Subtítulos pregrabados (Nivel A):** Todo vídeo con pista de audio cuenta con subtítulos sincronizados en castellano.
- [ ] **1.2.3 / 1.2.5 Audiodescripción o descripción textual (Niveles A y AA):** Se entrega descripción sonora o textual de las acciones visuales clave en medios temporizados.

#### Adaptabilidad y estructura
- [ ] **1.3.1 Información y relaciones (Nivel A):** Encabezados (`h1`-`h6`) jerárquicos y continuos sin saltos arbitrarios; uso de etiquetas semánticas (`nav`, `main`, `header`, `footer`, `section`, `table` con encabezados `th` asociados mediante `scope="col"` o `scope="row"`).
- [ ] **1.3.2 Secuencia con significado (Nivel A):** El orden de lectura en el árbol DOM es lógico y equivalente a la disposición visual.
- [ ] **1.3.3 Características sensoriales (Nivel A):** Las instrucciones no dependen únicamente de atributos físicos como forma, tamaño, posición ("haga clic en el botón rojo de la derecha") o sonido.
- [ ] **1.3.4 Orientación (Nivel AA):** La interfaz no bloquea ni restringe su presentación a modo horizontal o vertical.
- [ ] **1.3.5 Identificación del propósito de las entradas (Nivel AA):** Campos con el atributo `autocomplete` correspondiente (`name`, `email`, `tel`, `address-line1`, etc.).

#### Distinguible y contraste estricto
- [ ] **1.4.1 Uso del color (Nivel A):** El color nunca es el único medio para transmitir información, indicar acciones o marcar errores (se combina siempre **color + texto + icono explicativo**).
- [ ] **1.4.2 Control del audio (Nivel A):** Ningún audio inicia automáticamente con duración superior a 3 segundos sin controles para pausarlo, detenerlo o silenciarlo.
- [ ] **1.4.3 Contraste mínimo de texto (Nivel AA / Estricto):** 
  - Texto normal: Ratio `≥ 4.5:1` calculado sobre el peor fondo compuesto (vidrio + orbe más brillante).
  - Texto grande (≥ 24 px o ≥ 18.66 px negrita): Ratio `≥ 3:1`.
  - En modo oscuro se emplea blanco hueso (`#F5F1E8`, ratio `16.23:1`) para eliminar fatiga visual.
- [ ] **1.4.4 Cambio de tamaño del texto (Nivel AA):** El contenido se escala hasta un 200 % con zoom de navegador sin desbordarse ni truncar información (`rem`/`em` en tipografías y contenedores fluidos).
- [ ] **1.4.5 Imágenes de texto (Nivel AA):** Se usa texto tipográfico real renderizado por CSS y nunca imágenes con texto incrustado.
- [ ] **1.4.10 Reflujo (Nivel AA):** La interfaz responde fluidamente hasta un ancho de 320 px CSS sin presentar doble barra de desplazamiento (scroll horizontal).
- [ ] **1.4.11 Contraste no textual (Nivel AA):** Bordes de inputs, casillas de selección, estados interactivos e iconos informativos tienen `≥ 3:1` contra el fondo adyacente (`#64748b` en vidrio).
- [ ] **1.4.12 Espaciado de texto (Nivel AA):** El layout tolera sin roturas interlineado a 1.5, espacio tras párrafo a 2 veces el tamaño de la fuente, espaciado entre letras a 0.12 veces y palabras a 0.16 veces.
- [ ] **1.4.13 Contenido en hover o foco (Nivel AA):** Menús y tooltips emergentes son descartables (tecla `Esc`), hoverables y persistentes.

---

### C. Principio 2: Operable

#### Accesibilidad por teclado y tiempos
- [ ] **2.1.1 Teclado (Nivel A):** Toda función, botón, control o navegación es operable enteramente mediante teclado (`Tab`, `Shift+Tab`, `Enter`, `Espacio`, flechas) sin requerir ratón.
- [ ] **2.1.2 Sin trampas para el foco (Nivel A):** El foco de teclado nunca queda atrapado; modales y menús móviles retienen el foco mientras están abiertos y lo devuelven al disparador al cerrarse (`Esc`).
- [ ] **2.1.4 Atajos de teclas de un solo carácter (Nivel A):** Si existen atajos de teclado de una sola tecla (sin Ctrl/Alt), estos pueden desactivarse o reasignarse.
- [ ] **2.2.1 Tiempo ajustable (Nivel A):** Si existen sesiones temporizadas, el usuario recibe alerta y al menos 20 segundos para prorrogar el tiempo con una acción simple.
- [ ] **2.2.2 Pausar, detener, ocultar (Nivel A):** Animaciones o transiciones continuas de más de 5 segundos disponen de control de pausa o respetan `prefers-reduced-motion: reduce`.
- [ ] **2.3.1 Tres destellos o por debajo del umbral (Nivel A):** Ningún elemento visual parpadea más de tres veces por segundo para evitar episodios fotosensibles.

#### Navegabilidad y foco
- [ ] **2.4.1 Evitar bloques (Nivel A):** Enlace visible al recibir foco (`skip link`) para "Saltar al contenido principal", cuyo contenedor destino cuenta con `tabindex="-1"`.
- [ ] **2.4.2 Titulado de páginas (Nivel A):** Cada página o vista posee una etiqueta `<title>` única, clara y descriptiva del propósito o sección actual.
- [ ] **2.4.3 Orden del foco (Nivel A):** El recorrido de navegación con teclado respeta estrictamente la coherencia de lectura visual y operativa.
- [ ] **2.4.4 Propósito de los enlaces en contexto (Nivel A):** El texto de cada enlace describe claramente su destino (prohibidos "clic aquí", "ver más" o enlaces con solo iconos sin texto accesible).
- [ ] **2.4.5 Múltiples vías (Nivel AA):** Se proporcionan al menos dos formas distintas de localizar una página (menú principal, mapa de sitio, buscador o pie).
- [ ] **2.4.6 Encabezados y etiquetas (Nivel AA):** Los encabezados (`h1`-`h6`) y las etiquetas describen claramente el tema, propósito o información requerida.
- [ ] **2.4.7 Foco visible estricto (Nivel AA):** Todo elemento con foco interactivo muestra un contorno visual sólido y bien diferenciado (`outline: 2px solid ...` con `outline-offset: 2px`), superando `3:1` de contraste.
- [ ] **2.4.11 Foco no oculto (WCAG 2.2):** Los elementos enfocados no quedan tapados por la navbar superior gracias a `scroll-margin-top`.

#### Modalidades de entrada
- [ ] **2.5.1 Gestos de puntero (Nivel A):** Operaciones complejas de gestos (deslizar, pellizcar) cuentan con alternativa por clic/toque simple.
- [ ] **2.5.2 Cancelación del puntero (Nivel A):** Las funciones por clic o toque se disparan en el evento `up` (al soltar), permitiendo cancelar la acción si se retira el puntero antes de soltar.
- [ ] **2.5.3 Inclusión de la etiqueta en el nombre (Nivel A):** El nombre accesible de un botón o enlace contiene el mismo texto visible en su etiqueta para compatibilidad con software de control por voz.
- [ ] **2.5.8 Tamaño de objetivos táctiles (WCAG 2.2 / MinTIC):** Controles primarios con dimensión mínima recomendada de **44 × 44 px CSS** (`min-height: 2.75rem`) y mínimo estricto absoluto de 24 × 24 px.

---

### D. Principio 3: Comprensible

- [ ] **3.1.1 Idioma de la página (Nivel A):** El elemento raíz declara el idioma base correcto (`<html lang="es">`).
- [ ] **3.1.2 Idioma de partes (Nivel AA):** Cualquier cambio de lengua dentro del texto está delimitado con su respectivo atributo `lang` (ej. `<span lang="en">...</span>`).
- [ ] **3.2.1 Al recibir el foco (Nivel A):** Ningún elemento desencadena un cambio automático de contexto por el mero hecho de recibir el foco.
- [ ] **3.2.2 Al recibir entradas (Nivel A):** Escribir o seleccionar una opción no altera el contexto abruptamente sin advertencia previa.
- [ ] **3.2.3 Navegación coherente (Nivel AA):** Elementos repetidos de navegación se sitúan en el mismo orden relativo en todas las vistas.
- [ ] **3.2.4 Identificación coherente (Nivel AA):** Componentes con la misma funcionalidad mantienen etiquetas, iconos y nombres consistentes.
- [ ] **3.3.1 Identificación de errores (Nivel A):** Los errores de validación se identifican en texto visible, indicando claramente el campo afectado.
- [ ] **3.3.2 Etiquetas o instrucciones (Nivel A):** Todo control de formulario dispone de una etiqueta `<label>` visible vinculada por `for`/`id` (o `htmlFor`/`id` en React). El `placeholder` no sustituye a la etiqueta.
- [ ] **3.3.3 Sugerencias ante errores (Nivel AA):** El sistema expone en texto cómo corregir adecuadamente un fallo.
- [ ] **3.3.4 Prevención de errores en transacciones críticas (Nivel AA):** Trámites legales, financieros o de radicación oficial son reversibles, confirmables mediante un paso previo de revisión, o verificados antes del envío definitivo.
- [ ] **Lenguaje Claro (Ley 1712 de 2014):** Redacción directa en voz activa, frases cortas (< 30 palabras), párrafos de máximo 4 líneas, sin jerga legal ni burocrática, y siglas con explicación en su primera aparición (`<abbr title="...">`).

---

### E. Principio 4: Robusto

- [ ] **4.1.1 Procesamiento / Parsing (Nivel A):** HTML válido, sin IDs duplicados, etiquetas correctamente anidadas y sin errores de cierre.
- [ ] **4.1.2 Nombre, función y valor (Nivel A):** Todos los componentes exponen su rol semántico nativo (`button`, `dialog`, `a`, `input`) o sus atributos ARIA equivalentes (`aria-expanded`, `aria-selected`, `aria-hidden`). Prohibidos contenedores estáticos (`<div>`, `<span>`) actuando como botones con solo eventos de clic.
- [ ] **4.1.3 Mensajes de estado (Nivel AA):** Notificaciones y alertas dinámicas se transmiten a lectores de pantalla mediante regiones en vivo (`role="status"`, `role="alert"`, `aria-live="polite"`).

---

## 4. Entregables Obligatorios para Certificación en Colombia

Para el cierre y entrega conforme a MinTIC, se deben producir formalmente los siguientes 5 artefactos:

1. **Declaración de Conformidad de Accesibilidad:**
   - Publicada en una página estática accesible (ej. `/accesibilidad`).
   - Detalla el nivel alcanzado (**WCAG 2.1 AA / Res. MinTIC 1519 de 2020**).
   - Fecha de la última evaluación y tecnologías dependientes.
   - Limitaciones y alternativas accesibles conocidas.
   - Enlace directo al canal institucional de PQRSFD para reportar barreras de accesibilidad y solicitar información en formatos alternativos.
2. **Informe de Certificación de QA:**
   - Reporte automatizado de **Lighthouse (Score = 100)** y **axe-core (0 violaciones)**.
   - Certificación de prueba manual al 100 % operada exclusivamente por teclado.
   - Verificación funcional con al menos un lector de pantalla para personas ciegas (**NVDA** en Windows, **JAWS** o **VoiceOver** en macOS/iOS).
3. **Matriz de Componentes ARIA:**
   - Documento técnico que lista cada modal, desplegable, acordeón o pestaña, detallando roles, estados (`aria-expanded`, `aria-controls`) y manejo de foco.
4. **Manual de Editores de Contenidos (CMS):**
   - Protocolo obligatorio para los administradores del sitio que prohíbe subir imágenes de texto, obliga a llenar el atributo `alt`, exige respetar la jerarquía de títulos (`h1`-`h6`) y prohíbe subir PDFs escaneados sin OCR.
5. **Documentos Descargables Accesibles (Tagged PDF):**
   - Todo documento adjunto (PDF, DOCX, XLSX) debe ser un **PDF Etiquetado (*Tagged PDF*)**, con título declarado en los metadatos, idioma del documento configurado y tablas estructuradas con encabezados.
