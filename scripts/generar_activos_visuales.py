"""Genera los activos visuales de una sede de Check Ltda. a partir de su logo circular.

Uso (desde la raíz del repositorio):
    python scripts/generar_activos_visuales.py check_motos "ruta/logo check motos.jpg"
    python scripts/generar_activos_visuales.py motoestetica "logo motoestética.jpg"

Escribe en frontend/public/marcas/<empresa>/: logo.png (512), favicon.svg/.ico/.png y los fondos
fondo_app_claro.webp / fondo_app_oscuro.webp (2000x1818): degradado con los colores de la sede y el
logo atenuado a la derecha, para que no compita con el contenido de vidrio.
"""

import argparse
import base64
import io
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
MARCAS = RAIZ / "frontend" / "public" / "marcas"

# Manchas de color del degradado: (color, x, y, sigma, fuerza) con x/y relativos al ancho/alto.
PALETAS = {
    "check_motos": {
        "claro": ((244, 246, 248), [((236, 205, 212), 1.0, 0.0, 0.30, 1.0), ((205, 222, 240), 0.0, 1.0, 0.33, 1.0),
                                    ((236, 230, 205), 0.45, 0.45, 0.18, 0.7)]),
        "oscuro": ((7, 9, 10), [((60, 16, 20), 1.0, 0.0, 0.30, 1.0), ((12, 30, 58), 0.0, 1.0, 0.33, 1.0),
                                ((48, 38, 14), 0.45, 0.45, 0.18, 0.8)]),
    },
    "motoestetica": {
        "claro": ((244, 245, 246), [((238, 204, 208), 1.0, 0.0, 0.30, 1.0), ((214, 216, 222), 0.0, 1.0, 0.33, 1.0),
                                    ((240, 232, 196), 0.45, 0.45, 0.18, 0.7)]),
        "oscuro": ((8, 8, 9), [((66, 14, 18), 1.0, 0.0, 0.30, 1.0), ((34, 36, 42), 0.0, 1.0, 0.33, 1.0),
                               ((54, 44, 10), 0.45, 0.45, 0.18, 0.8)]),
    },
}
# Opacidad y brillo del logo en cada fondo.
LOGO_EN_FONDO = {"claro": (0.22, 1.0), "oscuro": (0.42, 0.5)}
ANCHO, ALTO = 2000, 1818
LOGO_CENTRO, LOGO_LADO = (1531, 907), 782


def recortar_circulo(origen: Path) -> Image.Image:
    """Logo cuadrado → círculo con borde suavizado (supersampling 4x) y fondo transparente."""
    logo = Image.open(origen).convert("RGB")
    lado = min(logo.size)
    logo = logo.crop(((logo.width - lado) // 2, (logo.height - lado) // 2, (logo.width + lado) // 2, (logo.height + lado) // 2))
    ss = 4
    mascara = Image.new("L", (lado * ss, lado * ss), 0)
    radio, centro = (lado / 2 - 1.5) * ss, lado * ss / 2
    ImageDraw.Draw(mascara).ellipse((centro - radio, centro - radio, centro + radio, centro + radio), fill=255)
    logo.putalpha(mascara.resize((lado, lado), Image.Resampling.LANCZOS))
    return logo


def escalar(img: Image.Image, lado: int) -> Image.Image:
    return img.resize((lado, lado), Image.Resampling.LANCZOS)


def generar_logo_y_favicons(circulo: Image.Image, destino: Path) -> None:
    escalar(circulo, 512).save(destino / "logo.png", optimize=True)
    escalar(circulo, 64).save(destino / "favicon.png", optimize=True)
    escalar(circulo, 256).save(destino / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    buffer = io.BytesIO()
    escalar(circulo, 192).save(buffer, "PNG", optimize=True)
    datos = base64.b64encode(buffer.getvalue()).decode()
    (destino / "favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 192 192" width="192" height="192">\n'
        f'  <image href="data:image/png;base64,{datos}" x="0" y="0" width="192" height="192" />\n</svg>\n',
        encoding="utf-8",
    )


def generar_fondo(circulo: Image.Image, paleta: tuple, tema: str, destino: Path) -> None:
    base, manchas = paleta
    yy, xx = np.mgrid[0:ALTO, 0:ANCHO].astype(np.float32)
    base_arr = np.array(base, np.float32)
    img = np.broadcast_to(base_arr, (ALTO, ANCHO, 3)).copy()
    for color, cx, cy, sigma, fuerza in manchas:
        peso = np.exp(-(((xx - cx * ANCHO) ** 2 + (yy - cy * ALTO) ** 2) / (2 * (sigma * ANCHO) ** 2)))[..., None]
        img += fuerza * peso * (np.array(color, np.float32) - base_arr)
    img += np.random.default_rng(7).uniform(-0.75, 0.75, img.shape)  # tramado: evita bandas en el degradado
    lienzo = Image.fromarray(np.clip(np.round(img), 0, 255).astype(np.uint8))

    opacidad, brillo = LOGO_EN_FONDO[tema]
    marca = escalar(circulo, LOGO_LADO)
    rgb = Image.eval(marca.convert("RGB"), lambda v: int(v * brillo))
    rgb.putalpha(marca.getchannel("A").point(lambda a: int(a * opacidad)))
    lienzo.paste(rgb, (LOGO_CENTRO[0] - LOGO_LADO // 2, LOGO_CENTRO[1] - LOGO_LADO // 2), rgb)
    lienzo.save(destino / f"fondo_app_{tema}.webp", "WEBP", quality=86, method=6)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("empresa", choices=sorted(PALETAS))
    parser.add_argument("logo", type=Path, help="Logo circular de la sede (imagen cuadrada).")
    args = parser.parse_args()
    destino = MARCAS / args.empresa
    destino.mkdir(parents=True, exist_ok=True)
    circulo = recortar_circulo(args.logo)
    generar_logo_y_favicons(circulo, destino)
    for tema in ("claro", "oscuro"):
        generar_fondo(circulo, PALETAS[args.empresa][tema], tema, destino)
    print(f"Activos de {args.empresa} generados en {destino}")


if __name__ == "__main__":
    main()
