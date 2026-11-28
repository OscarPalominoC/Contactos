# Referencia Técnica: Catálogo de Componentes de Cristal Líquido

Esta referencia detalla el código CSS, estructura HTML y directrices de implementación para cada componente del sistema *Liquid Glass*.

---

## 1. Fondos e Iluminación Ambiental

El sistema contempla dos patrones de fondo: **Orbes dinámicos** o **Fondo estático institucional**.

### 1.1 Orbes de Iluminación Cristal Líquido (`.liquid-ambient-bg`)

Ideal para landings, pantallas de inicio de sesión o dashboards de presentación.

```css
.liquid-ambient-bg {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 0;
  overflow: hidden;
}

.liquid-orb {
  position: absolute;
  border-radius: 9999px;
  filter: blur(110px);
  opacity: 0.22;
  will-change: transform, opacity;
  animation: floatOrb 18s ease-in-out infinite alternate;
}

.dark .liquid-orb { opacity: 0.28; }
html:not(.dark) .liquid-orb { opacity: 0.16; }

.liquid-orb-red {
  background: radial-gradient(circle, #C81D25 0%, rgba(200, 29, 37, 0) 70%);
  width: 550px;
  height: 550px;
  top: -120px;
  right: -80px;
  animation-duration: 22s;
}

.liquid-orb-gold {
  background: radial-gradient(circle, #9A6B3E 0%, rgba(229, 193, 133, 0) 70%);
  width: 480px;
  height: 480px;
  bottom: 5%;
  left: -100px;
  animation-duration: 26s;
  animation-delay: -6s;
}

.liquid-orb-indigo {
  background: radial-gradient(circle, #3b82f6 0%, rgba(59, 130, 246, 0) 70%);
  width: 400px;
  height: 400px;
  top: 40%;
  right: 25%;
  opacity: 0.12;
  animation-duration: 30s;
  animation-delay: -12s;
}
html:not(.dark) .liquid-orb-indigo { opacity: 0.08; }

@keyframes floatOrb {
  0% { transform: translate(0, 0) scale(1); }
  50% { transform: translate(40px, 30px) scale(1.08); }
  100% { transform: translate(-30px, 50px) scale(0.95); }
}
```

**Estructura HTML:**
```html
<div class="liquid-ambient-bg" aria-hidden="true">
  <div class="liquid-orb liquid-orb-red"></div>
  <div class="liquid-orb liquid-orb-gold"></div>
  <div class="liquid-orb liquid-orb-indigo"></div>
</div>
```

---

### 1.2 Fondo Estático Institucional con Escudo (`.app-background`)

Ideal para aplicaciones con alto volumen de datos y formularios operativos densos.

```css
.app-background {
  position: fixed;
  inset: 0;
  z-index: 0;
  overflow: hidden;
  pointer-events: none;
  background-color: #07080b;
}

html:not(.dark) .app-background { background-color: #f1f5f9; }

.app-background::before {
  content: "";
  position: absolute;
  left: 0;
  bottom: 0;
  width: min(100vw, 110vh);
  aspect-ratio: 1.1;
  background: url("../images/fondo_app_oscuro.webp") left bottom / cover no-repeat;
  opacity: 0.2;
}

html:not(.dark) .app-background::before {
  background-image: url("../images/fondo_app_claro.webp");
  opacity: 0.5;
}

.app-background::after {
  content: "";
  position: absolute;
  inset: 0;
  background:
    linear-gradient(112deg, transparent 58%, rgba(255, 255, 255, 0.022) 58.4%, rgba(255, 255, 255, 0.012) 70%, transparent 70.4%),
    radial-gradient(ellipse 85% 55% at 100% 0%, rgba(255, 255, 255, 0.05), transparent 72%);
}

html:not(.dark) .app-background::after {
  background:
    linear-gradient(112deg, transparent 58%, rgba(255, 255, 255, 0.42) 58.4%, rgba(255, 255, 255, 0.16) 70%, transparent 70.4%),
    radial-gradient(ellipse 85% 55% at 100% 0%, rgba(255, 255, 255, 0.85), transparent 72%);
}

/* Reducción de desenfoque para visualizar el escudo */
html.dark body.app-has-background {
  --glass-bg: rgba(18, 20, 28, 0.62);
  --glass-blur: blur(2px);
}

html:not(.dark) body.app-has-background {
  --glass-bg: rgba(255, 255, 255, 0.70);
  --glass-blur: blur(2px);
}
```

---

## 2. Superficies y Contenedores

Dos familias. **Vidrio legible** (`.glass-panel` y tokens `--glass-bg`, alfa ≥ 0.80 / 0.86) para tablas, formularios, modales y textos largos. **Vidrio transparente** (`.glass-card` y tokens `--glass-clear-*`) para tarjetas, KPIs y superficies con texto corto, donde el fondo se ve a través del cristal.

```css
.glass-panel {
  background: var(--glass-bg);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  position: relative;
}

/* Vidrio transparente: 6 capas. Luz desde arriba a la izquierda. Sin tamaño fijo. */
.glass-card {
  background: var(--glass-clear-bg);                 /* 1. tinte: 0.10 claro / 0.40 oscuro tintado */
  -webkit-backdrop-filter: var(--glass-clear-blur);  /* 2. desenfoque: blur(8px) */
  backdrop-filter: var(--glass-clear-blur);
  border: 1px solid var(--glass-clear-border);       /* 3. borde de refracción */
  border-radius: var(--glass-clear-radius);          /*    20px */
  box-shadow: var(--glass-clear-shadow);             /* 4. brillo interior (rim) + 6. sombra */
  color: var(--glass-clear-text);
  position: relative;
  overflow: hidden;
  transition: transform 250ms cubic-bezier(0.16, 1, 0.3, 1),
              box-shadow 250ms cubic-bezier(0.16, 1, 0.3, 1),
              border-color 250ms cubic-bezier(0.16, 1, 0.3, 1);
}

/* 5. Especulares: canto superior (::before) y canto izquierdo (::after) */
.glass-card::before,
.glass-card::after {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  pointer-events: none;
}
.glass-card::before {
  right: 0;
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--glass-clear-specular), transparent);
}
.glass-card::after {
  width: 1px;
  height: 100%;
  background: linear-gradient(180deg, var(--glass-clear-specular), transparent, var(--glass-clear-specular-low));
}

/* El hover cambia solo la sombra exterior: siempre se repite var(--glass-clear-rim) */
.glass-card-hover:hover {
  transform: translateY(-2px);
  border-color: rgba(200, 29, 37, 0.35);
  box-shadow: 0 20px 40px -10px rgba(0, 0, 0, 0.25),
              0 0 25px -5px rgba(200, 29, 37, 0.15),
              var(--glass-clear-rim);
}

.dark .glass-card-hover:hover {
  border-color: rgba(229, 193, 133, 0.35);
  box-shadow: 0 20px 45px -10px rgba(0, 0, 0, 0.65),
              0 0 30px -5px rgba(229, 193, 133, 0.12),
              var(--glass-clear-rim);
}

html:not(.dark) .glass-card-hover:hover {
  box-shadow: 0 20px 40px -12px rgba(15, 23, 42, 0.18),
              0 0 25px -5px rgba(200, 29, 37, 0.12),
              var(--glass-clear-rim);
}

/* Sin backdrop-filter o con prefers-reduced-transparency: pasa a vidrio legible */
@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
  .glass-card { --glass-clear-bg: var(--glass-bg); }
}
@media (prefers-reduced-transparency: reduce) {
  .glass-card { --glass-clear-bg: var(--glass-bg); }
}
/* forced-colors: borde CanvasText, sin sombras ni especulares */
```

---

## 3. Barra de Navegación Flotante y Menú Móvil

```css
.glass-navbar {
  background: rgba(11, 11, 11, 0.85);
  backdrop-filter: blur(24px) saturate(180%);
  -webkit-backdrop-filter: blur(24px) saturate(180%);
  border-bottom: 1px solid rgba(255, 255, 255, 0.12);
  box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.45);
}

html:not(.dark) .glass-navbar {
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(24px) saturate(160%);
  -webkit-backdrop-filter: blur(24px) saturate(160%);
  border-bottom: 1px solid rgba(15, 23, 42, 0.10);
  box-shadow: 0 8px 24px -12px rgba(15, 23, 42, 0.18);
  color-scheme: light;
}

.glass-nav-pill {
  position: relative;
  transition: all 200ms ease;
  padding: 0.5rem 1rem;
  border-radius: 9999px;
}

.glass-nav-pill.active {
  background: linear-gradient(135deg, rgba(200, 29, 37, 0.25) 0%, rgba(200, 29, 37, 0.08) 100%);
  border: 1px solid rgba(200, 29, 37, 0.5);
  color: #ffffff;
  box-shadow: 0 0 15px -3px rgba(200, 29, 37, 0.4), inset 0 1px 1px 0 rgba(255, 255, 255, 0.2);
}

html:not(.dark) .glass-nav-pill.active {
  background: rgba(200, 29, 37, 0.10);
  border-color: rgba(200, 29, 37, 0.45);
  color: #a3161d;
  box-shadow: inset 0 1px 1px 0 rgba(255, 255, 255, 0.8);
}

.glass-nav-pill:not(.active):hover {
  background: rgba(255, 255, 255, 0.08);
  color: #ffffff;
}

html:not(.dark) .glass-nav-pill:not(.active):hover {
  background: rgba(15, 23, 42, 0.06);
  color: #0f172a;
}

.nav-mobile-panel {
  position: fixed;
  inset: 0;
  z-index: 30;
  padding-top: 65px;
  overflow-x: hidden;
  overflow-y: auto;
  overscroll-behavior: contain;
  background: #0b0b0b;
}

html:not(.dark) .nav-mobile-panel { background: #ffffff; }

html.nav-open {
  overflow: hidden;
  overscroll-behavior: none;
}
```

---

## 4. Botones y Acciones (CTAs)

```css
.glass-btn-primary {
  background: linear-gradient(135deg, #d0222b 0%, #C81D25 55%, #9b1319 100%);
  color: #ffffff;
  font-weight: 600;
  border: 1px solid rgba(255, 255, 255, 0.25);
  box-shadow: 0 4px 18px -2px rgba(200, 29, 37, 0.55), inset 0 1px 1px 0 rgba(255, 255, 255, 0.4);
  transition: all 200ms cubic-bezier(0.16, 1, 0.3, 1);
  position: relative;
  overflow: hidden;
  padding: 0.625rem 1.25rem;
  border-radius: 0.5rem;
  min-height: 44px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.glass-btn-primary::after {
  content: "";
  position: absolute;
  top: 0; left: -100%; width: 100%; height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.25), transparent);
  transition: 0.5s;
}

.glass-btn-primary:hover::after { left: 100%; }

.glass-btn-primary:hover {
  background: linear-gradient(135deg, #d82028 0%, #c41c24 55%, #ad161d 100%);
  box-shadow: 0 6px 24px 0 rgba(200, 29, 37, 0.7), inset 0 1px 1px 0 rgba(255, 255, 255, 0.5);
  transform: translateY(-1px);
}

.glass-btn-primary:active {
  transform: translateY(1px);
  box-shadow: 0 2px 10px 0 rgba(200, 29, 37, 0.4);
}

html.dark .glass-btn-primary {
  background: linear-gradient(135deg, #C81D25 0%, #b01920 55%, #8f1217 100%);
  color: var(--sp-bone);
}
html.dark .glass-btn-primary:hover {
  background: linear-gradient(135deg, #c41c24 0%, #ad161d 55%, #8f1217 100%);
}

.glass-btn-secondary {
  background: var(--glass-bg);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  border: 1px solid var(--glass-border);
  color: inherit;
  box-shadow: var(--glass-shadow);
  transition: all 200ms ease;
  padding: 0.625rem 1.25rem;
  border-radius: 0.5rem;
  min-height: 44px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.glass-btn-secondary:hover {
  background: rgba(255, 255, 255, 0.15);
  border-color: rgba(255, 255, 255, 0.3);
  transform: translateY(-1px);
}
html:not(.dark) .glass-btn-secondary:hover {
  background: rgba(255, 255, 255, 0.96);
  border-color: rgba(15, 23, 42, 0.18);
}

.glass-btn-gold {
  background: linear-gradient(135deg, #8a5a2e 0%, #7a4e26 55%, #4A2E14 100%);
  color: #ffffff;
  border: 1px solid rgba(229, 193, 133, 0.4);
  box-shadow: 0 4px 18px -2px rgba(154, 107, 62, 0.5), inset 0 1px 1px 0 rgba(255, 255, 255, 0.4);
  transition: all 200ms ease;
  padding: 0.625rem 1.25rem;
  border-radius: 0.5rem;
  min-height: 44px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.glass-btn-gold:hover {
  filter: brightness(1.08);
  box-shadow: 0 6px 22px 0 rgba(154, 107, 62, 0.65);
  transform: translateY(-1px);
}
html.dark .glass-btn-gold:hover {
  filter: none;
  background: linear-gradient(135deg, #7a4e26 0%, #6b4320 55%, #4A2E14 100%);
}
```

---

## 5. Controles de Formulario e Inputs (`.glass-input`)

```css
.glass-input {
  background: rgba(255, 255, 255, 0.7);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid #64748b;
  box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.05);
  transition: all 200ms ease;
  padding: 0.5rem 0.75rem;
  border-radius: 0.5rem;
  min-height: 44px;
  width: 100%;
}

.dark .glass-input {
  background: rgba(14, 16, 23, 0.65);
  border-color: #64748b;
  color: var(--sp-bone);
  box-shadow: inset 0 2px 4px rgba(0, 0, 0, 0.35);
}

html:not(.dark) .glass-input {
  background: rgba(255, 255, 255, 0.88);
  border-color: #64748b;
  color: #0f172a;
}

.glass-input:focus {
  border-color: var(--sp-red);
  box-shadow: 0 0 0 3px rgba(200, 29, 37, 0.25), inset 0 1px 2px rgba(0, 0, 0, 0.1);
}

.dark :is(input, textarea)::placeholder { color: #94a3b8; }
html:not(.dark) :is(input, textarea)::placeholder { color: #64748b; }

:is(input, select, textarea)[aria-invalid="true"][aria-invalid="true"][aria-invalid="true"][aria-invalid="true"][aria-invalid="true"] {
  border-color: var(--danger) !important;
}

input[type="checkbox"], input[type="radio"] { accent-color: #C81D25; }
.dark input[type="checkbox"], .dark input[type="radio"] { accent-color: #ff6b72; }

.dark option, .dark optgroup { background-color: #121318; color: var(--sp-bone); }
html:not(.dark) option, html:not(.dark) optgroup { background-color: #ffffff; color: #0f172a; }

/* Foco visible estricto y Foco no oculto (WCAG 2.4.7 y WCAG 2.2 Criterio 2.4.11) */
:where(a, button, input, select, textarea, summary, [tabindex]:not([tabindex="-1"])) {
  scroll-margin-top: 5rem; /* Evita que la navbar sticky oculte el elemento enfocado */
}

:where(a, button, input, select, textarea, summary, [tabindex]:not([tabindex="-1"])):focus-visible {
  outline: 2px solid #C81D25 !important;
  outline-offset: 2px !important;
}

.dark :where(a, button, input, select, textarea, summary, [tabindex]:not([tabindex="-1"])):focus-visible {
  outline-color: #ff6b72 !important;
}
```

---

## 6. Insignias y Badges (`.glass-badge`)

```css
.glass-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.2rem 0.6rem;
  border-radius: 9999px;
  font-size: 0.6875rem;
  font-weight: 700;
  letter-spacing: 0.02em;
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  box-shadow: inset 0 1px 1px 0 rgba(255, 255, 255, 0.2);
}
html:not(.dark) .glass-badge { box-shadow: inset 0 1px 1px 0 rgba(255, 255, 255, 0.7); }

.glass-badge-red { background: rgba(200, 29, 37, 0.18); border: 1px solid rgba(200, 29, 37, 0.45); color: #ff8a8f; }
.glass-badge-gold { background: rgba(154, 107, 62, 0.2); border: 1px solid rgba(229, 193, 133, 0.45); color: #E5C185; }
.glass-badge-emerald { background: rgba(16, 185, 129, 0.18); border: 1px solid rgba(16, 185, 129, 0.45); color: #34d399; }
.glass-badge-blue { background: rgba(59, 130, 246, 0.18); border: 1px solid rgba(59, 130, 246, 0.45); color: #93c5fd; }
.glass-badge-amber { background: rgba(245, 158, 11, 0.18); border: 1px solid rgba(245, 158, 11, 0.45); color: #fbbf24; }

html:not(.dark) .glass-badge-red { background: rgba(200, 29, 37, 0.10); border-color: rgba(200, 29, 37, 0.35); color: #a3161d; }
html:not(.dark) .glass-badge-gold { background: rgba(154, 107, 62, 0.14); border-color: rgba(154, 107, 62, 0.40); color: #6b4320; }
html:not(.dark) .glass-badge-emerald { background: rgba(16, 185, 129, 0.14); border-color: rgba(5, 150, 105, 0.40); color: #065f46; }
html:not(.dark) .glass-badge-blue { background: rgba(59, 130, 246, 0.12); border-color: rgba(37, 99, 235, 0.40); color: #1d4ed8; }
html:not(.dark) .glass-badge-amber { background: rgba(245, 158, 11, 0.16); border-color: rgba(217, 119, 6, 0.45); color: #92400e; }
```

---

## 7. Tablas de Cristal Líquido (`.glass-table-container`, `.glass-table`)

```css
.glass-table-container {
  background: var(--glass-bg);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  border-radius: 1rem;
  overflow: hidden;
}

.glass-table thead tr { background: rgba(0, 0, 0, 0.03); backdrop-filter: blur(8px); }
.dark .glass-table thead tr { background: rgba(0, 0, 0, 0.35); }
html:not(.dark) .glass-table thead tr { background: rgba(15, 23, 42, 0.04); }

.glass-table tbody tr { transition: background-color 150ms ease; }
.glass-table tbody tr:hover { background: rgba(200, 29, 37, 0.04); }
.dark .glass-table tbody tr:hover { background: rgba(255, 255, 255, 0.04); }
```

---

## 8. Tarjetas KPI Cristal Líquido (`.glass-kpi`)

```css
.glass-kpi {
  background: var(--glass-bg);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  border-radius: 1rem;
  padding: 1.15rem;
  position: relative;
  overflow: hidden;
  transition: all 250ms ease;
}

.glass-kpi::before {
  content: "";
  position: absolute;
  top: 0; left: 0; right: 0; height: 2px;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.5), transparent);
}
html:not(.dark) .glass-kpi::before {
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.95), transparent);
}

.glass-kpi-emerald::after, .glass-kpi-blue::after, .glass-kpi-amber::after, .glass-kpi-red::after {
  content: ""; position: absolute; top: -70px; right: -70px; width: 180px; height: 180px;
  border-radius: 9999px; pointer-events: none;
}
.glass-kpi-emerald::after { background: radial-gradient(circle, rgba(16, 185, 129, 0.10) 0%, transparent 70%); }
.glass-kpi-blue::after { background: radial-gradient(circle, rgba(59, 130, 246, 0.10) 0%, transparent 70%); }
.glass-kpi-amber::after { background: radial-gradient(circle, rgba(245, 158, 11, 0.10) 0%, transparent 70%); }
.glass-kpi-red::after { background: radial-gradient(circle, rgba(200, 29, 37, 0.10) 0%, transparent 70%); }
```

---

## 9. Efectos de Metal, Resplandor y Sellos

```css
.metallic-gold-text {
  color: #E5C185;
  background: linear-gradient(135deg, #F1D9A8 0%, #C9A26A 60%, #E5C185 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
html:not(.dark) .metallic-gold-text {
  color: #7a4e26;
  background: linear-gradient(135deg, #8a5a2e 0%, #4A2E14 60%, #7a4e26 100%);
  -webkit-background-clip: text;
}

.metallic-gold-badge {
  background: linear-gradient(135deg, rgba(229, 193, 133, 0.15) 0%, rgba(154, 107, 62, 0.25) 100%);
  border: 1px solid rgba(229, 193, 133, 0.4);
  color: #E5C185;
}
html:not(.dark) .metallic-gold-badge {
  background: rgba(154, 107, 62, 0.12);
  border-color: rgba(154, 107, 62, 0.40);
  color: #6b4320;
}

.liquid-glow-pulse { animation: liquidPulse 3s ease-in-out infinite; }
@keyframes liquidPulse {
  0%, 100% { box-shadow: 0 0 15px 0 rgba(200, 29, 37, 0.4); }
  50% { box-shadow: 0 0 25px 4px rgba(200, 29, 37, 0.7); }
}

.brand-mark {
  display: block;
  flex-shrink: 0;
  object-fit: contain;
}
```

---

## 10. Ventanas Modales y Selección

```css
.glass-modal {
  background: var(--glass-modal-bg);
  backdrop-filter: var(--glass-blur);
  -webkit-backdrop-filter: var(--glass-blur);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  border-radius: 1rem;
}

.glass-selected {
  background: linear-gradient(var(--accent-soft), var(--accent-soft)), var(--glass-bg);
}
```

---

## 11. Barra Móvil Fija (`.mobile-action-bar`)

```css
@media (max-width: 767.98px) {
  .mobile-action-bar {
    position: fixed; left: 0; right: 0; bottom: 0; z-index: 20;
    display: flex; gap: 0.625rem; padding: 0.75rem 1rem;
    background: var(--glass-modal-bg);
    backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur);
    border-top: 1px solid var(--glass-border);
    box-shadow: 0 -8px 24px -12px rgba(0, 0, 0, 0.35);
  }
  .mobile-action-bar > * { flex: 1 1 0; min-width: 0; min-height: 2.75rem; }
}

@media (min-width: 768px) {
  .mobile-action-bar { display: contents; }
}
```

