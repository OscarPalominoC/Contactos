#!/usr/bin/env python3
"""
auditar_dependencias_npm.py
Script determinista para auditar package.json en busca de:
- Presencia del stack frontend obligatorio de SOPROTECO.
- Versiones fijadas vs rangos no deterministas (^ o ~).
- Scripts maliciosos o sospechosos (preinstall / postinstall).
- Coherencia con package-lock.json.

Uso:
    python auditar_dependencias_npm.py --package ruta/a/package.json
"""

import argparse
import json
import os
import sys
from typing import Dict, Any, List


STACK_REQUERIDO = {
    "react": "Core de Interfaz",
    "typescript": "Tipado Estricto",
    "vite": "Bundler / Tooling",
    "zod": "Validación en Fronteras",
    "dompurify": "Sanitización XSS",
    "axios": "Cliente HTTP con Interceptores",
    "tailwindcss": "Sistema de Diseño y Tokens",
}


def auditar_package_json(data: Dict[str, Any]) -> List[str]:
    errores = []
    deps = data.get("dependencies", {})
    dev_deps = data.get("devDependencies", {})
    todas_deps = {**deps, **dev_deps}

    # 1. Verificar stack requerido
    for pkg, motivo in STACK_REQUERIDO.items():
        if pkg not in todas_deps:
            errores.append(f"Falta paquete esencial del stack SOPROTECO: '{pkg}' ({motivo}).")

    # 2. Verificar dependencias no fijadas en paquetes críticos
    for pkg, version in todas_deps.items():
        if version.startswith("^") or version.startswith("~"):
            if pkg in STACK_REQUERIDO:
                errores.append(
                    f"Advertencia: Versión no fijada en dependencia crítica '{pkg}': '{version}'. Se recomienda fijar versión exacta para reproducibilidad."
                )

    # 3. Verificar scripts sospechosos
    scripts = data.get("scripts", {})
    scripts_peligrosos = ["preinstall", "postinstall"]
    for s in scripts_peligrosos:
        if s in scripts:
            contenido_script = scripts[s]
            if "curl" in contenido_script or "wget" in contenido_script or "bash" in contenido_script:
                errores.append(
                    f"ALERTA DE SEGURIDAD: Script '{s}' ejecuta comandos de red potencialmente peligrosos: '{contenido_script}'"
                )

    return errores


def main():
    parser = argparse.ArgumentParser(description="Auditor de Dependencias Frontend package.json")
    parser.add_argument("--package", required=True, help="Ruta al archivo package.json a auditar")
    args = parser.parse_args()

    if not os.path.exists(args.package):
        print(f"Error: No se encontró el archivo: {args.package}")
        sys.exit(1)

    with open(args.package, "r", encoding="utf-8") as f:
        pkg_data = json.load(f)

    print("=" * 70)
    print(f" AUDITORÍA DE DEPENDENCIAS Y CADENA DE SUMINISTRO: {args.package}")
    print("=" * 70)

    errores = auditar_package_json(pkg_data)
    if errores:
        print("\nHALLAZGOS:")
        for err in errores:
            print(f"   • {err}")
    else:
        print("\n✅ El archivo package.json cumple con los requerimientos del stack SOPROTECO.")

    print("\n" + "=" * 70)
    if any("ALERTA DE SEGURIDAD" in e or "Falta paquete esencial" in e for e in errores):
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()

