---
name: accesibilidad-web-colombia-wcag
description: Use when building or auditing a SOPROTECO web frontend. Applies WCAG 2.1 AA and the Colombian MinTIC checklist.
tags:
  - skill
  - frontend
  - accesibilidad
persona: oscar
ia: Hermes Agent (perfil soproteco_bot, Claude Opus 5) (registro en el cerebro; el cuerpo es de Oscar, sin cambios)
actualizado: 2026-11-05 19:31
zona_horaria: America/Bogota
estado: borrador, pendiente de aprobación de Jhon (T-20261105-oscar-01)
---

# Skill: Accesibilidad Web (WCAG 2.1 AA / MinTIC)

**Descripción:** Guía de referencia y lista de chequeo para la implementación, auditoría y certificación de accesibilidad web en proyectos digitales, con énfasis en el marco legal colombiano (Resolución MinTIC 1519 de 2020, NTC 5854) y los estándares globales del W3C (WCAG 2.1 AA y proyecciones a 2.2).

---

## 1. Contexto Normativo y Legal (Colombia)

*   **Resolución MinTIC 1519 de 2020 (Art. 3):** Exige el cumplimiento del nivel AA de WCAG 2.1 para todos los "sujetos obligados" (entidades públicas y privados con funciones estatales).
*   **NTC 5854:** Norma Técnica Colombiana referente a requisitos de accesibilidad para páginas web.
*   **Ley 1618 de 2013:** Disposiciones para garantizar el pleno ejercicio de los derechos de las personas con discapacidad.
*   **Ley 1712 de 2014:** Transparencia y acceso a la información pública (exige Lenguaje Claro).

---

## 2. Lista de Chequeo de Auditoría (Principios POUR)

### A. Perceptible
- [ ] **Textos Alternativos (`alt`):** Todas las imágenes tienen `alt` descriptivo. Las decorativas usan `alt=""`.
- [ ] **Multimedia:** Videos con subtítulos y audiodescripción o transcripciones.
- [ ] **Contraste de Color:** Mínimo 4.5:1 para texto normal y 3:1 para texto grande o componentes de UI.
- [ ] **Uso del Color:** La información (ej. errores) no se transmite únicamente mediante el color.
- [ ] **Zoom y Escalado:** El contenido soporta hasta un 200% de zoom sin perder funcionalidad ni contenido, utilizando unidades relativas (`rem`, `em`).
- [ ] **Diseño Responsivo:** Sin scroll horizontal en pantallas de 320px de ancho.

### B. Operable
- [ ] **Navegación por Teclado:** 100% de operabilidad con teclado (`Tab`, `Enter`, `Espacio`, flechas).
- [ ] **Visibilidad del Foco:** Indicador visual claro (anillo/contorno) al navegar con teclado. Nunca usar `outline: none` sin un reemplazo visual.
- [ ] **Orden Lógico:** El orden del tabulador respeta la jerarquía de lectura visual.
- [ ] **Trampas de Foco:** Modales y menús retienen el foco hasta que se cierran (`Esc`).
- [ ] **Salto de Contenido:** Enlace "Saltar al contenido principal" presente al inicio del DOM.
- [ ] **Áreas de Interacción (Touch Targets):** Mínimo 44x44px (orientación a WCAG 2.2 24x24px mínimo estricto).

### C. Comprensible
- [ ] **Atributo de Idioma:** `<html lang="es">` definido y cambios de idioma interno etiquetados.
- [ ] **Formularios Etiquetados:** Todo `<input>`, `<select>`, `<textarea>` tiene un `<label>` vinculado (`for`/`id`).
- [ ] **Gestión de Errores:** Errores claros en texto y anunciados dinámicamente (`aria-live`, `aria-describedby`).
- [ ] **Previsibilidad:** Sin cambios de contexto automáticos e inesperados al recibir el foco o input.
- [ ] **Lenguaje Claro:** Textos directos, evitando tecnicismos innecesarios.

### D. Robusto
- [ ] **HTML Semántico:** Uso de `<main>`, `<nav>`, `<header>`, `<footer>`, `<button>`, `<dialog>`.
- [ ] **ARIA (Nombre, Función, Valor):** Componentes personalizados exponen sus estados (`aria-expanded`, `aria-hidden`) correctamente.
- [ ] **Validación HTML:** Código libre de IDs duplicados y etiquetas huérfanas.

---

## 3. Entregables y Documentación de Proyecto

Para el cierre de proyectos, se debe generar la siguiente documentación técnica:

1.  **Declaración de Accesibilidad:** Página estática en el proyecto declarando el nivel de cumplimiento, barreras conocidas, y canal de contacto ciudadano (Peticiones, Quejas y Reclamos).
2.  **Informe de QA (Herramientas Automáticas y Manuales):**
    *   Resultados de Lighthouse / axe-core (0 errores críticos/severos).
    *   Certificación de prueba manual 100% teclado.
    *   Resultados de prueba con Lector de Pantalla (NVDA, JAWS o VoiceOver).
3.  **Matriz de Componentes ARIA:** Tabla documentando qué atributos ARIA se usaron en modales, navegaciones y formularios complejos.
4.  **Manual de Editores (CMS):** Guía para creadores de contenido (jerarquía de encabezados `h1-h6`, redacción de `alt`, no textos en imágenes).

---

## 4. Buenas Prácticas Avanzadas y Ecosistema de Desarrollo

*   **Integración Continua (CI/CD):** Implementar herramientas como `pa11y` o `cypress-axe` para bloquear despliegues que rompan la accesibilidad.
*   **Linting y DX:** Uso de `eslint-plugin-jsx-a11y` y `@axe-core/react` en entorno de desarrollo.
*   **Preferencias de Usuario:**
    *   Respetar `prefers-reduced-motion: reduce` para pausar animaciones.
    *   Asegurar contraste en temas oscuros (`prefers-color-scheme: dark`).
*   **Documentos Adjuntos:** PDFs y DOCX disponibles en la plataforma deben estar debidamente etiquetados (Tagged PDF).
*   **Inclusión Integral:** Considerar integración o compatibilidad con el Centro de Relevo (Colombia) para atención al ciudadano.