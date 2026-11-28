#!/usr/bin/env python3
"""
Validador de Contraste WCAG 2.1 AA / AAA y Mezcla de Alfa (Alpha Blending).
Uso desde línea de comandos:
    python validar_contraste_wcag.py --fg "#F5F1E8" --bg "rgba(18,20,28,0.86)" --under "#07080b"
    python validar_contraste_wcag.py --fg "#0f172a" --bg "#ffffff"
"""

import sys
import re
import argparse

def parse_color(color_str: str) -> tuple[float, float, float, float]:
    """Parsea #hex, rgb(r,g,b) o rgba(r,g,b,a) a tupla (r, g, b, a) en rango 0..1."""
    color_str = color_str.strip()
    
    # Hex
    hex_match = re.match(r"^#?([a-fA-F0-9]{3}|[a-fA-F0-9]{6}|[a-fA-F0-9]{8})$", color_str)
    if hex_match:
        h = hex_match.group(1)
        if len(h) == 3:
            r = int(h[0] * 2, 16) / 255.0
            g = int(h[1] * 2, 16) / 255.0
            b = int(h[2] * 2, 16) / 255.0
            a = 1.0
        elif len(h) == 6:
            r = int(h[0:2], 16) / 255.0
            g = int(h[2:4], 16) / 255.0
            b = int(h[4:6], 16) / 255.0
            a = 1.0
        else:
            r = int(h[0:2], 16) / 255.0
            g = int(h[2:4], 16) / 255.0
            b = int(h[4:6], 16) / 255.0
            a = int(h[6:8], 16) / 255.0
        return r, g, b, a

    # rgb / rgba
    rgba_match = re.match(r"^rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:\s*,\s*([\d.]+))?\s*\)$", color_str)
    if rgba_match:
        r = float(rgba_match.group(1)) / 255.0
        g = float(rgba_match.group(2)) / 255.0
        b = float(rgba_match.group(3)) / 255.0
        a = float(rgba_match.group(4)) if rgba_match.group(4) is not None else 1.0
        return r, g, b, a

    raise ValueError(f"Formato de color no reconocido: {color_str}")

def blend_colors(fg_rgba: tuple[float, float, float, float], bg_rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    """Mezcla un color semitransparente sobre un fondo opaco (Alpha Blending lineal)."""
    r_fg, g_fg, b_fg, a_fg = fg_rgba
    r_bg, g_bg, b_bg = bg_rgb
    r_out = (r_fg * a_fg) + (r_bg * (1.0 - a_fg))
    g_out = (g_fg * a_fg) + (g_bg * (1.0 - a_fg))
    b_out = (b_fg * a_fg) + (b_bg * (1.0 - a_fg))
    return r_out, g_out, b_out

def srgb_channel_to_linear(c: float) -> float:
    """Convierte un canal sRGB normalizado (0..1) a luminancia lineal (WCAG 2.1)."""
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4

def relative_luminance(rgb: tuple[float, float, float]) -> float:
    """Calcula la luminancia relativa conforme a WCAG 2.1."""
    r, g, b = rgb
    rl = srgb_channel_to_linear(r)
    gl = srgb_channel_to_linear(g)
    bl = srgb_channel_to_linear(b)
    return 0.2126 * rl + 0.7152 * gl + 0.0722 * bl

def contrast_ratio(lum1: float, lum2: float) -> float:
    """Calcula la relación de contraste (L1 + 0.05) / (L2 + 0.05)."""
    lighter = max(lum1, lum2)
    darker = min(lum1, lum2)
    return (lighter + 0.05) / (darker + 0.05)

def evaluate_wcag(fg_str: str, bg_str: str, under_str: str = "#07080b"):
    fg = parse_color(fg_str)
    bg = parse_color(bg_str)
    under = parse_color(under_str)

    # 1. Resolver fondo compuesto
    under_rgb = (under[0], under[1], under[2])
    resolved_bg_rgb = blend_colors(bg, under_rgb) if bg[3] < 1.0 else (bg[0], bg[1], bg[2])

    # 2. Resolver texto sobre fondo compuesto
    resolved_fg_rgb = blend_colors(fg, resolved_bg_rgb) if fg[3] < 1.0 else (fg[0], fg[1], fg[2])

    # 3. Calcular luminancias
    lum_fg = relative_luminance(resolved_fg_rgb)
    lum_bg = relative_luminance(resolved_bg_rgb)
    ratio = contrast_ratio(lum_fg, lum_bg)

    pass_normal_aa = ratio >= 4.5
    pass_large_aa = ratio >= 3.0
    pass_ui_aa = ratio >= 3.0
    pass_normal_aaa = ratio >= 7.0

    print("=" * 60)
    print(" REPORTE DE CONTRASTE WCAG 2.1 — LIQUID GLASS")
    print("=" * 60)
    print(f"Texto (FG)           : {fg_str}")
    print(f"Vidrio / Capa (BG)   : {bg_str}")
    print(f"Fondo Base Subyacente: {under_str}")
    print(f"Fondo compuesto resuelto (RGB 255): ({int(resolved_bg_rgb[0]*255)}, {int(resolved_bg_rgb[1]*255)}, {int(resolved_bg_rgb[2]*255)})")
    print(f"Ratio de Contraste   : {ratio:.2f}:1")
    print("-" * 60)
    print(f"WCAG AA Texto Normal (≥ 4.5:1)     : {'APROBADO ✅' if pass_normal_aa else 'FALLIDO ❌'}")
    print(f"WCAG AA Texto Grande / UI (≥ 3:1) : {'APROBADO ✅' if pass_large_aa else 'FALLIDO ❌'}")
    print(f"WCAG AAA Texto Normal (≥ 7:1)      : {'APROBADO ✅' if pass_normal_aaa else 'NO ALCANZADO (Opcional) ⚠'}")
    print("=" * 60)

    return 0 if pass_normal_aa else 1

if __name__ == "__main__":
    # La consola de Windows (cp1252) no imprime «≥» ni los emojis del reporte.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Validador de Contraste WCAG 2.1 para Glassmorphism")
    parser.add_argument("--fg", required=True, help="Color del texto (ej. '#F5F1E8' o 'rgba(255,255,255,0.9)')")
    parser.add_argument("--bg", required=True, help="Color de la superficie (ej. 'rgba(18,20,28,0.86)')")
    parser.add_argument("--under", default="#07080b", help="Fondo base detrás del vidrio (por defecto #07080b)")

    args = parser.parse_args()
    sys.exit(evaluate_wcag(args.fg, args.bg, args.under))

