"""Genera la plantilla SARLAFT limpia (sin datos de clientes) desde la planilla diligenciada.

Uso: python scripts/generar_plantilla_sarlaft.py "Planilla_contrapartes_clientes unificado septiembre.xlsx"

Conserva, sin tocarlos, estilos, las hojas `_Listas` (oculta) y `Opciones`, las filas 1 y 2 de `Contrapartes`
(claves técnicas y títulos) y todas sus validaciones de datos, incluidas las extendidas (x14) que openpyxl borraría.
Quita las filas de clientes (3 en adelante), sus hipervínculos de correo y los textos compartidos que ya nadie usa,
para que ningún dato personal llegue al repositorio. Solo usa la biblioteca estándar.
"""

import re
import sys
import zipfile
from pathlib import Path

DESTINO = Path(__file__).resolve().parent.parent / "backend" / "apps" / "contactos" / "plantillas" / "sarlaft.xlsx"
HOJA = "xl/worksheets/sheet1.xml"
RELS_HOJA = "xl/worksheets/_rels/sheet1.xml.rels"
TEXTOS = "xl/sharedStrings.xml"
CELDA_TEXTO = re.compile(r'(<c [^>]*t="s"[^>]*><v>)(\d+)(</v>)')


def limpiar_hoja(xml: str) -> str:
    inicio, fin = xml.index("<sheetData>") + len("<sheetData>"), xml.index("</sheetData>")
    filas = re.findall(r'<row r="([12])"[^>]*>.*?</row>', xml[inicio:fin], re.S)
    if len(filas) != 2:
        raise SystemExit("La hoja Contrapartes no tiene las 2 filas de encabezado esperadas.")
    encabezados = "".join(re.findall(r'<row r="[12]"[^>]*>.*?</row>', xml[inicio:fin], re.S))
    xml = xml[:inicio] + encabezados + xml[fin:]
    xml = re.sub(r"<hyperlinks>.*?</hyperlinks>", "", xml, flags=re.S)
    xml = re.sub(r'<dimension ref="[^"]*"/>', '<dimension ref="A1:Y2"/>', xml)
    xml = re.sub(r'<sheetView ([^>]*?)topLeftCell="[^"]*"', r"<sheetView \1", xml)
    return re.sub(r"<selection [^>]*/>", '<selection activeCell="A3" sqref="A3"/>', xml)


def main(origen: str) -> None:
    with zipfile.ZipFile(origen) as entrada:
        partes = {nombre: entrada.read(nombre) for nombre in entrada.namelist()}
    hojas = {n: v.decode("utf-8") for n, v in partes.items() if n.startswith("xl/worksheets/sheet")}
    hojas[HOJA] = limpiar_hoja(hojas[HOJA])

    # Textos compartidos: solo los que siguen en uso, renumerados en el mismo orden.
    textos = partes[TEXTOS].decode("utf-8")
    elementos = re.findall(r"<si>.*?</si>", textos, re.S)
    usados = sorted({int(m.group(2)) for xml in hojas.values() for m in CELDA_TEXTO.finditer(xml)})
    nuevo_indice = {viejo: nuevo for nuevo, viejo in enumerate(usados)}
    for nombre, xml in hojas.items():
        hojas[nombre] = CELDA_TEXTO.sub(lambda m: f"{m.group(1)}{nuevo_indice[int(m.group(2))]}{m.group(3)}", xml)
    total_usos = sum(len(CELDA_TEXTO.findall(xml)) for xml in hojas.values())
    cabecera = textos[: textos.index("<si>")]
    cabecera = re.sub(r'count="\d+"', f'count="{total_usos}"', cabecera)
    cabecera = re.sub(r'uniqueCount="\d+"', f'uniqueCount="{len(usados)}"', cabecera)
    partes[TEXTOS] = (cabecera + "".join(elementos[i] for i in usados) + "</sst>").encode("utf-8")

    for nombre, xml in hojas.items():
        partes[nombre] = xml.encode("utf-8")
    if RELS_HOJA in partes:  # solo tenía los hipervínculos mailto de los clientes
        partes[RELS_HOJA] = (
            b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
            b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>'
        )

    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(DESTINO, "w", zipfile.ZIP_DEFLATED) as salida:
        for nombre, contenido in partes.items():
            salida.writestr(nombre, contenido)
    print(f"Plantilla limpia: {DESTINO} ({len(usados)} textos de {len(elementos)})")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
