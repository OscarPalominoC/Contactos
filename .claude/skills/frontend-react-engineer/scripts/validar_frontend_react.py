#!/usr/bin/env python3
"""
validar_frontend_react.py
Script determinista para auditar código frontend React/TypeScript
según los estándares de seguridad OWASP, convenciones SOPROTECO y la regla R6.

Uso:
    python validar_frontend_react.py --path ruta/al/archivo_o_directorio/
"""

import argparse
import os
import re
import sys
from typing import List, Dict, Any


REGLAS_AUDITORIA = [
    {
        "id": "SEC-XSS-001",
        "severidad": "BLOQUEANTE",
        "nombre": "Uso inseguro de dangerouslySetInnerHTML",
        "regex": r"dangerouslySetInnerHTML\s*=\s*\{\{\s*__html:\s*(?!DOMPurify\.sanitize)[^}]+\}\}",
        "mensaje": "Se detectó 'dangerouslySetInnerHTML' sin sanitizar con 'DOMPurify.sanitize(...)'. Riesgo crítico de XSS."
    },
    {
        "id": "SEC-URL-002",
        "severidad": "BLOQUEANTE",
        "nombre": "Enlace dinámico sin validación de protocolo",
        "regex": r"<a[^>]*href=\{(?!urlSegura\()[a-zA-Z0-9_\.]+\}[^>]*>",
        "mensaje": "Enlace dinámico sin sanitizar con 'urlSegura()'. Un atacante puede inyectar 'javascript:...'. "
    },
    {
        "id": "SEC-TOK-003",
        "severidad": "BLOQUEANTE",
        "nombre": "Almacenamiento de tokens en localStorage o sessionStorage",
        "regex": r"(localStorage|sessionStorage)\.(setItem|getItem)\s*\(\s*['\"][^'\"]*(token|jwt|auth|access_token|refresh_token)",
        "mensaje": "Prohibido almacenar tokens en Web Storage. Deben vivir en cookies HttpOnly o en closure de módulo privado."
    },
    {
        "id": "R6-EXP-004",
        "severidad": "BLOQUEANTE",
        "nombre": "Violación de Regla R6 (Exportación Prohibida)",
        "regex": r"(exportar|descargar_csv|descargar_excel|export_list|download_list|exportToCsv|exportToExcel)",
        "mensaje": "Violación estricta de la Regla R6 de SOPROTECO: prohibido ofrecer exportaciones, CSVs, Excels o descargas masivas."
    },
    {
        "id": "CLN-LOG-005",
        "severidad": "ADVERTENCIA",
        "nombre": "Uso de console.log en código de producción",
        "regex": r"\bconsole\.log\(",
        "mensaje": "Uso de 'console.log()' detectado. Debe eliminarse o reemplazarse por un logger estructurado en producción."
    },
    {
        "id": "TYP-ANY-006",
        "severidad": "ADVERTENCIA",
        "nombre": "Uso indiscriminado de 'any' en TypeScript",
        "regex": r":\s*any\b",
        "mensaje": "Uso de tipo 'any' detectado. Debe usarse tipado estricto o 'unknown' con validadores Zod."
    }
]


def auditar_archivo(filepath: str) -> List[Dict[str, Any]]:
    hallazgos = []
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        lineas = f.readlines()

    for num_linea, linea in enumerate(lineas, start=1):
        # Ignorar comentarios
        linea_limpia = linea.strip()
        if linea_limpia.startswith("//") or linea_limpia.startswith("/*") or linea_limpia.startswith("*"):
            continue

        for regla in REGLAS_AUDITORIA:
            if re.search(regla["regex"], linea, re.IGNORECASE):
                hallazgos.append({
                    "id": regla["id"],
                    "severidad": regla["severidad"],
                    "nombre": regla["nombre"],
                    "linea": num_linea,
                    "mensaje": regla["mensaje"],
                    "codigo": linea.strip(),
                    "archivo": filepath
                })
    return hallazgos


def main():
    parser = argparse.ArgumentParser(description="Auditor de Frontend React / TypeScript (SOPROTECO & OWASP)")
    parser.add_argument("--path", required=True, help="Ruta al archivo o directorio frontend a auditar")
    args = parser.parse_args()

    archivos = []
    if os.path.isfile(args.path):
        archivos.append(args.path)
    elif os.path.isdir(args.path):
        for root, _, files in os.walk(args.path):
            for file in files:
                if file.endswith((".tsx", ".ts", ".jsx", ".js")) and not file.endswith(".d.ts"):
                    archivos.append(os.path.join(root, file))
    else:
        print(f"Error: Ruta no encontrada: {args.path}")
        sys.exit(1)

    print("=" * 75)
    print(" REPORTE DE AUDITORÍA FRONTEND REACT & TYPESCRIPT")
    print("=" * 75)

    total_bloqueantes = 0
    total_advertencias = 0

    for filepath in archivos:
        hallazgos = auditar_archivo(filepath)
        if hallazgos:
            print(f"\n📄 {filepath}")
            for h in hallazgos:
                prefijo = "❌ [BLOQUEANTE]" if h["severidad"] == "BLOQUEANTE" else "⚠️  [ADVERTENCIA]"
                if h["severidad"] == "BLOQUEANTE":
                    total_bloqueantes += 1
                else:
                    total_advertencias += 1
                print(f"   {prefijo} Línea {h['linea']}: [{h['id']}] {h['nombre']}")
                print(f"       Código: {h['codigo']}")
                print(f"       Detalle: {h['mensaje']}")
        else:
            print(f"\n📄 {filepath} -> ✅ Cumple estándares de seguridad y convenciones.")

    print("\n" + "=" * 75)
    print(f"RESUMEN: {total_bloqueantes} bloqueantes | {total_advertencias} advertencias en {len(archivos)} archivos.")
    print("=" * 75)

    if total_bloqueantes > 0:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()

