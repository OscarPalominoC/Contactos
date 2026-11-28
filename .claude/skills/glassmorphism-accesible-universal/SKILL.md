---
name: glassmorphism-accesible-universal
description: Úsala al diseñar, implementar, auditar o refactorizar interfaces Glassmorphism o Liquid Glass en React, Django o HTML/CSS. Aplica tokens de cristal líquido, componentes accesibles, contraste estricto WCAG 2.1/2.2 AA y marco legal colombiano (MinTIC Res. 1519 de 2020, NTC 5854, Leyes 1618 y 1712).
---

# Glassmorphism Accesible & Universal (Liquid Glass System)

Esta skill define el procedimiento estándar para construir, adaptar y auditar interfaces con estética **Glassmorphism / Cristal Líquido (*Liquid Glass*)**, garantizando accesibilidad universal conforme al marco regulatorio colombiano (**Resolución MinTIC 1519 de 2020**, **NTC 5854**, **Ley 1618 de 2013**, **Ley 1712 de 2014**), estándares internacionales (**WCAG 2.1 AA**, proyecciones **WCAG 2.2**) y calificación de **100 en Google Lighthouse**.

---

## 0. Principios Fundamentales Innegociables

1. **La estética cede ante la legibilidad:** El efecto de vidrio jamás debe comprometer el contraste ni la nitidez del texto. Si un desenfoque o transparencia dificulta la lectura, el efecto se reduce o retira.
2. **Cálculo sobre el peor escenario:** Toda relación de contraste se evalúa contra el fondo compuesto más desfavorable (fondo base + gradiente/orbe en su punto más brillante + vidrio translúcido).
3. **Regla de encabezados:** Todo título de primer nivel (`h1`, `.title-l1`, `.glass-title-primary`, etc.) lleva obligatoriamente **1px de separación entre letras** (`letter-spacing: 1px;`).
4. **Anatomía del vidrio: seis capas obligatorias en `.glass-card`** (luz desde arriba a la izquierda):
   1. **Tinte con alfa bajo** (`--glass-clear-bg`: `rgba(255,255,255,0.10)` en claro, `rgba(18,20,28,0.40)` tintado en oscuro). Si el fondo no se ve a través, no es vidrio.
   2. **Desenfoque** (`backdrop-filter: blur(8px)` más `-webkit-backdrop-filter`).
   3. **Borde de refracción** de 1px (`rgba(255,255,255,0.30)`) y radio de 20px.
   4. **Brillo interior del canto (rim)**: `inset 0 1px 0` arriba, `inset 0 -1px 0` abajo e `inset 0 0 18px 9px` de resplandor interior. Es lo que da el aspecto de cristal grueso.
   5. **Dos especulares**: línea superior (`::before`, gradiente horizontal) y línea izquierda (`::after`, gradiente vertical que se apaga y repunta abajo).
   6. **Sombra de elevación** suave (`0 8px 32px`).
   El tamaño lo da el contenido (sin `width`/`height` fijos). En `:hover` solo cambia la sombra exterior: siempre se repite `var(--glass-clear-rim)`.
5. **Dos familias de vidrio:** **transparente** (`.glass-card`, KPIs, texto corto) y **legible** (`.glass-panel`, tablas, formularios, modales, textos largos; alfa ≥ 0.80 / 0.86). Nunca se baja el alfa del vidrio legible para "que se vea más vidrio": se usa la familia transparente.

---

## 1. Flujo de Trabajo para el Agente (Paso a Paso)

```
┌────────────────────────────────────────────────────────┐
│ Paso 1: Configurar Tokens y Modo Visual                │
│         ↳ references/tokens-y-variables.md             │
├────────────────────────────────────────────────────────┤
│ Paso 2: Implementar Superficies y Componentes          │
│         ↳ references/catalogo-componentes.md           │
├────────────────────────────────────────────────────────┤
│ Paso 3: Compatibilizar con Tailwind y Clases Slate     │
│         ↳ references/automejora-tailwind.md            │
├────────────────────────────────────────────────────────┤
│ Paso 4: Validar Contraste con el Script Determinista   │
│         ↳ scripts/validar_contraste_wcag.py            │
├────────────────────────────────────────────────────────┤
│ Paso 5: Auditar Lista de Chequeo MinTIC y WCAG 2.1 AA  │
│         ↳ references/checklist-wcag-mintic.md          │
├────────────────────────────────────────────────────────┤
│ Paso 6: Desplegar Usando Plantillas y Hojas Base       │
│         ↳ assets/liquid-glass.css                      │
│         ↳ assets/plantilla-componentes-react.tsx       │
│         ↳ assets/plantilla-base-django.jinja2          │
└────────────────────────────────────────────────────────┘
```

---

### Paso 1: Configurar Tokens y Variables de Superficie
Si necesitas consultar la paleta corporativa completa, las variables en `:root`, los overrides de modo oscuro (`.dark`), modo claro (`html:not(.dark)`), subárboles protegidos (`.theme-keep-dark`) o los tokens semánticos:
- **Consulta:** `references/tokens-y-variables.md`.
- **Regla rápida de alfas:**
  - Vidrio legible (tablas, formularios, modales, texto largo): alfa mínimo **0.80** en claro y **0.86** en oscuro.
  - Vidrio transparente (`.glass-card`): **0.10** en claro y **0.40** tintado en oscuro, con texto `--glass-clear-text` (oscuro en claro: nunca blanco, da 1.38:1) y contraste medido contra el centro del orbe más saturado. Ver `references/tokens-y-variables.md` §3.1 y §5.
  - Texto principal en modo oscuro: Usar **blanco hueso** `#F5F1E8` (evita fatiga visual y da 16.2:1 de contraste).

---

### Paso 2: Implementar Componentes de Cristal Líquido
Cuando vayas a crear o modificar botones, tarjetas, inputs, tablas, modales o navegación:
- **Consulta:** `references/catalogo-componentes.md`.
- **Clases estándar disponibles:**
  - **Fondos:** `.liquid-ambient-bg` + `.liquid-orb` (orbes flotantes) o `.app-background` (escudo fijo).
  - **Contenedores:** `.glass-card` (vidrio transparente de 6 capas: tinte, desenfoque, borde, rim, especulares `::before` y `::after`, sombra), `.glass-card-hover`, `.glass-panel` (vidrio legible para contenido denso).
  - **Navegación:** `.glass-navbar`, `.glass-nav-pill` (activa y hover), `.nav-mobile-panel`, `html.nav-open`.
  - **Botones / CTAs:** `.glass-btn-primary` (rojo corporativo con brillo animado `::after`), `.glass-btn-secondary`, `.glass-btn-gold`.
  - **Inputs:** `.glass-input` (borde `#64748b` `≥ 3:1`, foco rojo con outline sólido de 2px, font-size 16px en móvil).
  - **Badges:** `.glass-badge` en variantes `-red`, `-gold`, `-emerald`, `-blue`, `-amber`.
  - **Tablas:** `.glass-table-container`, `.glass-table` (thead con blur, filas con hover sutil).
  - **Métricas:** `.glass-kpi` con halos de color en esquinas (`.glass-kpi-emerald`, `-blue`, `-amber`, `-red`).
  - **Modales:** `.glass-modal` (vidrio denso al 96 % sobre overlay).
  - **Acciones móviles:** `.mobile-action-bar` (fija abajo en `< 768px` con objetivo táctil de 44px).

---

### Paso 3: Asegurar Auto-mejora con Tailwind
Si estás trabajando en una aplicación con clases utilitarias de Tailwind preexistentes (`bg-slate-800`, `text-slate-500`, etc.):
- **Consulta:** `references/automejora-tailwind.md`.
- **Comportamiento automático:** Las reglas de Liquid Glass interceptan estas clases en modo oscuro y claro para conferirles desenfoque y ajustar automáticamente los colores de texto a ratios accesibles (`≥ 4.5:1`).

---

### Paso 4: Validar Contraste de Color con el Script Determinista
Antes de dar por buena cualquier combinación de texto y fondo vítreo:
- **Ejecuta:** El script `scripts/validar_contraste_wcag.py`.
- **Sintaxis:**
  ```bash
  python scripts/validar_contraste_wcag.py --fg "#F5F1E8" --bg "rgba(18,20,28,0.86)" --under "#07080b"
  ```
- **Criterio de aprobación:** El ratio resultante debe ser `≥ 4.5:1` para texto normal y `≥ 3:1` para texto grande o bordes de control interactivo.
- **Fondo con fotografía:** no tiene un solo color; mide el peor punto con `scripts/medir_fondo_foto.py` (escala la foto como `cover` y aplica el mismo `blur`):
  ```bash
  python scripts/medir_fondo_foto.py fondo_claro.webp --modo claro --texto "#1e293b" --texto "#334155" --texto "#0d47a1"
  ```
  Sobre fotos, el texto secundario `#475569` y los colores de marca medios suelen fallar con vidrio transparente (en Check Contactos: 4.15:1 y 3.15:1). Dentro de `.glass-card` se oscurecen (`#334155`, enlaces `#0d47a1`) en lugar de subir el alfa (para el enlace habría que llevarlo a 0.61 y se pierde el vidrio).

---

### Paso 5: Auditar según la Lista de Chequeo MinTIC y WCAG 2.1 AA
Para entregar la interfaz o validar que no existan barreras de accesibilidad bajo el marco colombiano (MinTIC Res. 1519 de 2020, NTC 5854, Ley 1618 de 2013, Ley 1712 de 2014):
- **Consulta:** `references/checklist-wcag-mintic.md`.
- **Puntos críticos a revisar:**
  - Cumplimiento de los 4 principios POUR (Perceptible, Operable, Comprensible y Robusto).
  - Foco visible activo con `outline: 2px solid` (WCAG 2.4.7).
  - Soporte a `prefers-reduced-motion` (desactiva orbes y animaciones infinitas).
  - Soporte a `prefers-reduced-transparency` (vidrio casi opaco y sin orbes).
  - Soporte a `forced-colors: active` (Alto contraste de Windows / SO).
  - Fallback ante ausencia de `backdrop-filter` (el vidrio transparente pasa a legible).
  - Áreas táctiles de al menos 44 × 44 px en dispositivos móviles.
  - Lenguaje Claro y canales accesibles (PQR, Declaración de Accesibilidad, Centro de Relevo).

---

### Paso 6: Reutilizar Plantillas y Hojas de Estilos Listas
Para arrancar un proyecto o módulo rápidamente, copia directamente los recursos en `assets/`:
- `assets/liquid-glass.css`: Hoja de estilos CSS completa, unificada y optimizada.
- `assets/plantilla-componentes-react.tsx`: Componentes listos para React 18+ (inputs con ARIA, modal, KPI card).
- `assets/plantilla-base-django.jinja2`: Estructura HTML base para Django/Jinja con skip link y orbes.

