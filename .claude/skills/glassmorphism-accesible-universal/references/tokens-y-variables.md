# Referencia Técnica: Tokens, Paleta y Variables de Superficie

Esta referencia detalla el sistema de tokens CSS y variables de superficie para interfaces de Cristal Líquido (*Liquid Glass*).

---

## 1. Paleta Institucional Corporativa (`:root`)

Define la identidad visual y los colores primarios del sistema:

```css
:root {
  /* Identidad Institucional */
  --sp-red: #C81D25;                 /* Rojo institucional corporativo */
  --sp-red-hover: #b01920;           /* Interacción hover en CTAs */
  --sp-red-glow: rgba(200, 29, 37, 0.45);
  --sp-dark: #0B0B0B;                /* Negro profundo */
  --sp-dark-surface: #121318;        /* Superficie neutra de soporte */
  --sp-light: #FAFAFA;               /* Blanco institucional */
  --sp-bone: #F5F1E8;                /* Blanco hueso: sustituto del blanco puro en modo oscuro */
  --sp-bronze: #4A2E14;              /* Bronce oscuro corporativo */
  --sp-gold: #9A6B3E;                /* Dorado medio */
  --sp-gold-light: #E5C185;          /* Dorado claro / Champagne */
  --sp-gold-glow: rgba(229, 193, 133, 0.35);

  /* Vidrio Predeterminado (Modo Claro) */
  --glass-bg: rgba(255, 255, 255, 0.72);
  --glass-bg-subtle: rgba(255, 255, 255, 0.45);
  --glass-border: rgba(255, 255, 255, 0.55);
  --glass-border-subtle: rgba(0, 0, 0, 0.08);
  --glass-shadow: 0 10px 30px -5px rgba(0, 0, 0, 0.08), 
                  0 0 1px 1px rgba(255, 255, 255, 0.6) inset;
  --glass-highlight: inset 0 1px 1px 0 rgba(255, 255, 255, 0.8);
  --glass-blur: blur(18px);
}
```

---

## 2. Tokens de Vidrio en Modo Oscuro (`.dark`)

Garantizan la opacidad requerida para amortiguar los orbes decorativos y brindar contraste `≥ 16:1` con texto blanco hueso:

```css
.dark {
  --glass-bg: rgba(18, 20, 28, 0.86);
  --glass-bg-subtle: rgba(14, 16, 23, 0.75);
  --glass-border: rgba(255, 255, 255, 0.12);
  --glass-border-subtle: rgba(255, 255, 255, 0.06);
  --glass-shadow: 0 16px 40px -10px rgba(0, 0, 0, 0.55), 
                  0 0 1px 1px rgba(255, 255, 255, 0.08) inset;
  --glass-highlight: inset 0 1px 1px 0 rgba(255, 255, 255, 0.22);
  color-scheme: dark;
}
```

---

## 3. Tokens de Vidrio en Modo Claro (`html:not(.dark)`)

Generan una superficie de cristal blanco esmerilado con tintes pizarra suaves:

```css
html:not(.dark) {
  --glass-bg: rgba(255, 255, 255, 0.80);
  --glass-bg-subtle: rgba(255, 255, 255, 0.62);
  --glass-border: rgba(15, 23, 42, 0.10);
  --glass-border-subtle: rgba(15, 23, 42, 0.06);
  --glass-shadow: 0 10px 30px -8px rgba(15, 23, 42, 0.12), 
                  0 0 0 1px rgba(255, 255, 255, 0.7) inset;
  --glass-highlight: inset 0 1px 1px 0 rgba(255, 255, 255, 0.9);
  color-scheme: light;
}

/* Subárbol protegido: mantiene cristal oscuro cuando el entorno general es claro */
html:not(.dark) .theme-keep-dark {
  --glass-bg: rgba(18, 20, 28, 0.94);
  --glass-bg-subtle: rgba(14, 16, 23, 0.85);
  --glass-border: rgba(255, 255, 255, 0.12);
  --glass-shadow: 0 16px 40px -10px rgba(0, 0, 0, 0.55), 
                  0 0 1px 1px rgba(255, 255, 255, 0.08) inset;
  color-scheme: dark;
}
```

---

## 3.1 Vidrio transparente (`--glass-clear-*`)

Familia para `.glass-card` (y KPIs o superficies con texto corto). Reproduce el vidrio real: alfa bajo, borde fino, brillo interior en el canto y dos reflejos especulares.

| Token | Modo claro (`:root`) | Modo oscuro (`.dark`, `.theme-keep-dark`) |
|---|---|---|
| `--glass-clear-bg` | `rgba(255,255,255,0.10)` | `rgba(18,20,28,0.40)` (tintado; el blanco al 10 % se ve gris lavado) |
| `--glass-clear-blur` | `blur(8px)` | igual |
| `--glass-clear-border` | `rgba(255,255,255,0.30)` | `rgba(255,255,255,0.14)` |
| `--glass-clear-radius` | `20px` | igual |
| `--glass-clear-drop` | `0 8px 32px rgba(0,0,0,0.10)` | `0 8px 32px rgba(0,0,0,0.45)` |
| `--glass-clear-rim` | `inset 0 1px 0 rgba(255,255,255,.5), inset 0 -1px 0 rgba(255,255,255,.1), inset 0 0 18px 9px rgba(255,255,255,.9)` | mismos insets a `.22`, `.05` y `.05` |
| `--glass-clear-shadow` | `var(--glass-clear-drop), var(--glass-clear-rim)` | igual |
| `--glass-clear-specular` / `-low` | `rgba(255,255,255,.8)` / `.3` | `.45` / `.15` |
| `--glass-clear-text` / `-muted` | `#0f172a` / `#475569` | `#f5f1e8` / `#cbd5e1` |

Contraste medido con `scripts/validar_contraste_wcag.py` en el peor punto de la escena (centro de un orbe):

| Caso | Fondo resuelto bajo el vidrio | Texto principal | Texto secundario |
|---|---|---|---|
| Claro, orbe rojo al 16 % sobre `#f1f5f9` | `#ead2d7` | 12.97:1 | 5.51:1 |
| Claro, orbe dorado al 16 % | `#e3dfdb` | 13.87:1 | 5.89:1 |
| Oscuro, orbe rojo al 28 % sobre `#0b0b0b` | `#401012` | 15.40:1 | 11.69:1 |
| Oscuro, orbe dorado al 28 % | `#332619` | 14.43:1 | 10.96:1 |
| Claro con texto **blanco** (prohibido) | `#ead2d7` | **1.38:1** | — |

---

## 4. Tokens Semánticos para Tailwind y React

Permiten usar clases semánticas universales (como `text-fg`, `bg-accent-soft`, `border-control-border`):

```css
.dark {
  --fg: var(--sp-bone);              /* Texto principal (#F5F1E8) */
  --fg-soft: #cbd5e1;                /* Texto secundario (slate-300) */
  --fg-muted: #94a3b8;               /* Texto atenuado/ayuda (slate-400) */
  --fg-on-solid: var(--sp-bone);     /* Texto sobre botón sólido */
  --accent: #ff6b72;                 /* Rojo aclarado accesible */
  --danger: #f87171;                 /* Error accesible */
  --success: #34d399;                /* Éxito accesible */
  --info: #60a5fa;                   /* Información accesible */
  --warning: #fbbf24;                /* Advertencia accesible */
  --gold: #E5C185;                   /* Dorado claro */
  --accent-soft: rgba(200, 29, 37, 0.18);
  --danger-soft: rgba(200, 29, 37, 0.18);
  --success-soft: rgba(16, 185, 129, 0.18);
  --info-soft: rgba(59, 130, 246, 0.18);
  --warning-soft: rgba(245, 158, 11, 0.18);
  --gold-soft: rgba(154, 107, 62, 0.20);
  --accent-line: rgba(255, 107, 114, 0.45);
  --danger-line: rgba(255, 107, 114, 0.45);
  --success-line: rgba(16, 185, 129, 0.45);
  --info-line: rgba(59, 130, 246, 0.45);
  --warning-line: rgba(245, 158, 11, 0.45);
  --gold-line: rgba(229, 193, 133, 0.45);
  --tint: rgba(0, 0, 0, 0.24);
  --tint-strong: rgba(0, 0, 0, 0.36);
  --control-border: #64748b;         /* Borde accesible (≥ 3:1) */
  --chart-bar: #ff6b72;
  --glass-modal-bg: rgba(18, 20, 28, 0.96);
}

html:not(.dark) {
  --fg: #0f172a;                     /* Texto principal (slate-900) */
  --fg-soft: #334155;                /* Texto secundario (slate-700) */
  --fg-muted: #475569;               /* Texto atenuado (slate-600) */
  --fg-on-solid: #ffffff;
  --accent: #a3161d;                 /* Rojo oscurecido accesible */
  --danger: #a3161d;
  --success: #065f46;
  --info: #1d4ed8;
  --warning: #92400e;
  --gold: #7a4e26;
  --accent-soft: rgba(200, 29, 37, 0.10);
  --danger-soft: rgba(200, 29, 37, 0.10);
  --success-soft: rgba(16, 185, 129, 0.14);
  --info-soft: rgba(59, 130, 246, 0.12);
  --warning-soft: rgba(245, 158, 11, 0.16);
  --gold-soft: rgba(154, 107, 62, 0.14);
  --accent-line: rgba(200, 29, 37, 0.45);
  --danger-line: rgba(200, 29, 37, 0.45);
  --success-line: rgba(5, 150, 105, 0.45);
  --info-line: rgba(37, 99, 235, 0.45);
  --warning-line: rgba(217, 119, 6, 0.45);
  --gold-line: rgba(154, 107, 62, 0.45);
  --tint: rgba(15, 23, 42, 0.06);
  --tint-strong: rgba(15, 23, 42, 0.10);
  --control-border: #64748b;
  --chart-bar: #C81D25;
  --glass-modal-bg: rgba(255, 255, 255, 0.96);
}
```

---

## 5. Reglas Innegociables de Alpha Blending

1. **Vidrio legible (paneles, tablas, formularios, inputs, modales y cualquier texto de más de 3 líneas):**
   - Modo claro: Alfa mínimo de **0.80**.
   - Modo oscuro: Alfa mínimo de **0.86**.
   - En pantallas con imagen de fondo estática sin orbes saturados (`body.app-has-background`): alfa piso de **0.70** (claro) y **0.62** (oscuro).
2. **Vidrio transparente (`.glass-card`, alfa 0.10 claro / 0.40 oscuro):** admite texto corto (títulos, cifras, etiquetas, hasta 3 líneas) **solo** si se cumplen las tres condiciones:
   - el texto usa `--glass-clear-text` / `--glass-clear-text-muted` (oscuro en modo claro; nunca blanco sobre vidrio claro: 1.38:1);
   - el contraste se valida contra el peor punto de la escena (centro del orbe más saturado) y da ≥ 4.5:1;
   - existe la caída a vidrio legible en `@supports not (backdrop-filter)` y `prefers-reduced-transparency`.
   Sobre fotografías, mide el peor punto con `scripts/medir_fondo_foto.py`. Si un color no llega a 4.5:1, se oscurece **dentro** de la tarjeta (por ejemplo `--glass-clear-text-muted: #334155` y `--glass-clear-link: #0d47a1`) o la superficie pasa a vidrio legible; no se sube el alfa del vidrio transparente por encima de ~0.25.
   Los formularios (aunque sean cortos, como el login) van en vidrio legible: los mensajes de error en rojo no pasan sobre fotos con alfa bajo.
   axe-core no calcula el fondo detrás de un `backdrop-filter`: lo marca «para revisar», así que la evidencia es la medición del script.
3. **Halos luminosos decorativos:** Opacidad máxima del **0.10** (10 %) para evitar que degraden el contraste del fondo calculado por axe-core bajo números o etiquetas.

