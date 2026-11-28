"""Peor punto de una foto de fondo bajo el vidrio y alfa mínimo para que un color de texto llegue a WCAG AA.

Las fotos no tienen un color "de fondo": el texto puede caer sobre cualquier zona. Este script simula lo que ve
el usuario (foto escalada como `background-size: cover` y desenfocada como `backdrop-filter: blur(Npx)`) y busca
el punto más desfavorable: el más oscuro para texto oscuro (modo claro) y el más claro para texto claro (oscuro).

Uso:
  python scripts/medir_fondo_foto.py fondo_claro.webp --modo claro --texto "#1e293b" --texto "#334155"
  python scripts/medir_fondo_foto.py fondo_oscuro.webp --modo oscuro --texto "#f5f1e8" --tinte "18,20,28" --alfa 0.40

Requiere Pillow. Devuelve 1 si algún texto no llega a 4.5:1 con el alfa indicado.
"""

import argparse
import sys

from PIL import Image, ImageFilter


def _lineal(c: float) -> float:
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminancia(rgb: tuple[float, ...]) -> float:
    r, g, b = rgb[:3]
    return 0.2126 * _lineal(r) + 0.7152 * _lineal(g) + 0.0722 * _lineal(b)


def contraste(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    alto, bajo = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (alto + 0.05) / (bajo + 0.05)


def capa(color: tuple[float, ...], alfa: float, fondo: tuple[float, ...]) -> tuple[float, ...]:
    return tuple(alfa * c + (1 - alfa) * f for c, f in zip(color, fondo, strict=False))


def hexa(valor: str) -> tuple[int, int, int]:
    valor = valor.lstrip("#")
    return int(valor[0:2], 16), int(valor[2:4], 16), int(valor[4:6], 16)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("foto")
    parser.add_argument("--modo", choices=["claro", "oscuro"], required=True)
    parser.add_argument("--texto", action="append", required=True, help="Color de texto (se puede repetir).")
    parser.add_argument("--tinte", default=None, help="RGB del vidrio, por ejemplo 255,255,255 (claro) o 18,20,28 (oscuro).")
    parser.add_argument("--alfa", type=float, default=None, help="Alfa del vidrio (por defecto 0.10 claro, 0.40 oscuro).")
    parser.add_argument("--ancho", type=int, default=1920, help="Ancho de pantalla al que se escala la foto.")
    parser.add_argument("--blur", type=float, default=8, help="Radio del backdrop-filter en px.")
    args = parser.parse_args()

    tinte = tuple(int(v) for v in (args.tinte or ("255,255,255" if args.modo == "claro" else "18,20,28")).split(","))
    alfa = args.alfa if args.alfa is not None else (0.10 if args.modo == "claro" else 0.40)
    foto = Image.open(args.foto).convert("RGB")
    foto = foto.resize((args.ancho, round(foto.height * args.ancho / foto.width)))
    foto = foto.filter(ImageFilter.GaussianBlur(args.blur))
    pixeles = list(foto.getdata())
    peor = min(pixeles, key=luminancia) if args.modo == "claro" else max(pixeles, key=luminancia)
    print(f"Peor punto ({args.modo}, blur {args.blur:g}px): #{''.join(f'{v:02x}' for v in peor)}")

    falla = False
    for texto in args.texto:
        color = hexa(texto)
        actual = contraste(color, capa(tinte, alfa, peor))
        minimo = next((a / 100 for a in range(101) if contraste(color, capa(tinte, a / 100, peor)) >= 4.5), None)
        estado = "APROBADO" if actual >= 4.5 else "FALLA"
        falla |= actual < 4.5
        print(f"  {texto}: {actual:.2f}:1 con alfa {alfa:.2f} [{estado}] · alfa mínimo para 4.5:1 = {minimo}")
    return 1 if falla else 0


if __name__ == "__main__":
    sys.exit(main())
