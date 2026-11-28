# Referencia Técnica: Auto-mejora Seamless de Tailwind y Normalización Global

Esta referencia explica cómo el sistema *Liquid Glass* intercepta y estiliza automáticamente las clases utilitarias de Tailwind preexistentes para dotarlas de estética Glassmorphism sin necesidad de modificar el marcado HTML.

---

## 1. Auto-mejora de Superficies en Modo Oscuro

Las clases estándar de Tailwind para fondos oscuros (`bg-slate-800`, `bg-slate-900`, etc.) se transforman automáticamente en cristal líquido con desenfoque:

```css
.dark .bg-slate-800,
.dark .bg-slate-800\/90,
.dark .bg-slate-800\/80,
.dark .bg-slate-900 {
  background-color: rgba(18, 20, 28, 0.75) !important;
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  border-color: rgba(255, 255, 255, 0.1) !important;
  box-shadow: 0 12px 36px -10px rgba(0, 0, 0, 0.55), inset 0 1px 1px 0 rgba(255, 255, 255, 0.12);
}

.dark .bg-slate-900\/80,
.dark .bg-slate-900\/50,
.dark .bg-slate-950 {
  background-color: rgba(12, 14, 20, 0.8) !important;
}

.dark .bg-slate-50,
.dark .bg-slate-50\/80,
.dark .bg-slate-50\/60,
.dark .bg-slate-100 {
  background-color: rgba(255, 255, 255, 0.03) !important;
}

.dark .border-slate-700,
.dark .border-slate-700\/80,
.dark .border-slate-700\/60,
.dark .border-slate-800 {
  border-color: rgba(255, 255, 255, 0.08) !important;
}
```

---

## 2. Correcciones de Contraste para Texto en Modo Oscuro

Los colores nativos de Tailwind y los rojos/dorados oscuros no alcanzan `4.5:1` sobre fondos compuestos de cristal oscuro. Se aclaran automáticamente:

```css
.dark .text-slate-500,
.dark .text-slate-600 {
  color: #94a3b8; /* slate-400: 6.9:1 */
}

.dark .text-\[\#C81D25\],
.dark .hover\:text-\[\#C81D25\]:hover,
.dark .group:hover .group-hover\:text-\[\#C81D25\] {
  color: #ff6b72; /* rojo aclarado: 6.4:1 */
}

.dark .text-\[\#9A6B3E\] {
  color: #E5C185; /* dorado claro: 10.4:1 */
}

.dark .text-blue-500,
.dark .text-blue-600 {
  color: #60a5fa; /* blue-400: 7.0:1 */
}

.dark .text-red-600,
.dark .text-red-700 {
  color: #f87171; /* red-400: 6.4:1 */
}

.dark .text-amber-600 {
  color: #fbbf24; /* amber-400: 10.7:1 */
}
```

---

## 3. Sustitución de Blanco Puro por Blanco Hueso (`--sp-bone`)

El blanco puro (`#ffffff`) sobre cristal oscuro produce fatiga visual y deslumbramiento. Se sustituye automáticamente por `#F5F1E8` (blanco hueso cálido, ratio `16.23:1`):

```css
html.dark :is(.text-white, .text-slate-50, .text-slate-100, .dark\:text-white, .dark\:text-slate-50, .dark\:text-slate-100),
html.dark :is(.hover\:text-white, .dark\:hover\:text-white):hover,
html.dark .group:hover :is(.group-hover\:text-white),
html.dark .glass-nav-pill.active,
html.dark .glass-nav-pill:not(.active):hover,
html.dark .glass-btn-primary,
html.dark .glass-btn-gold {
  color: var(--sp-bone);
}
```

---

## 4. Normalización en Modo Claro (`html:not(.dark)`)

En modo claro, el texto blanco se transforma a `slate-900` (`#0f172a`), salvo en botones protegidos (`.glass-btn-primary`, etc.):

```css
html:not(.dark) :is(.text-white, .text-slate-100):not(:is(.theme-keep-dark, .glass-btn-primary, .glass-btn-gold, [class~="bg-[#C81D25]"], [class~="bg-blue-600"], [class~="bg-purple-600"], [class~="bg-amber-700"], [class~="bg-slate-900"]:not(option), [class~="bg-red-600"], [class~="bg-emerald-600"], .theme-keep-dark *, .glass-btn-primary *, .glass-btn-gold *, [class~="bg-[#C81D25]"] *, [class~="bg-blue-600"] *, [class~="bg-purple-600"] *, [class~="bg-amber-700"] *, [class~="bg-slate-900"]:not(option) *, [class~="bg-red-600"] *, [class~="bg-emerald-600"] *)) {
  color: #0f172a;
}

html:not(.dark) :is(.text-slate-400, .text-slate-500):not(:is(.theme-keep-dark, .glass-btn-primary, .glass-btn-gold, ...)) {
  color: #475569; /* slate-600: 6.3:1 */
}
```

---

## 5. Barras de Desplazamiento y Controles

```css
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: rgba(11, 11, 11, 0.5); }
::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.15);
  border-radius: 9999px;
  border: 2px solid transparent;
  background-clip: padding-box;
}
::-webkit-scrollbar-thumb:hover { background: rgba(200, 29, 37, 0.5); }

html:not(.dark) ::-webkit-scrollbar-track { background: rgba(15, 23, 42, 0.05); }
html:not(.dark) ::-webkit-scrollbar-thumb { background: rgba(15, 23, 42, 0.22); background-clip: padding-box; }

a, button, input, select, textarea {
  transition-property: color, background-color, border-color, box-shadow, transform;
  transition-duration: 200ms;
  transition-timing-function: cubic-bezier(0.16, 1, 0.3, 1);
}
```

