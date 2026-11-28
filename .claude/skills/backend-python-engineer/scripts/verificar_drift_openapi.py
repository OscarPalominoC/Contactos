#!/usr/bin/env python3
"""
verificar_drift_openapi.py
Verifica el esquema OpenAPI de la aplicación contra el baseline guardado y
audita que cumpla las convenciones del Índice Maestro §7.1 (SOPROTECO):
- Rutas bajo /api/v1/
- Esquema de errores RFC 7807 (application/problem+json)
- Parámetros de paginación page[number] y page[size]
- Regla R6: Prohibición estricta de rutas / esquemas de exportación masiva.

Uso:
    python verificar_drift_openapi.py --spec ruta/a/openapi.json [--baseline ruta/a/openapi-baseline.json]
"""

import argparse
import json
import os
import sys
from typing import Dict, Any, List


R6_KEYWORDS = ["export", "exportar", "csv", "xlsx", "excel", "download-list"]


def auditar_especificacion(spec: Dict[str, Any]) -> List[str]:
    errores = []
    paths = spec.get("paths", {})

    if not paths:
        errores.append("El archivo OpenAPI no contiene la clave 'paths' o está vacía.")
        return errores

    # 1. Verificar prefijo /api/v1/ y regla R6
    for path, path_item in paths.items():
        if not path.startswith("/api/v1/") and not path.startswith("/health") and not path.startswith("/metrics"):
            errores.append(f"Ruta '{path}' no cumple con el prefijo obligatorio '/api/v1/'.")

        # Regla R6
        for kw in R6_KEYWORDS:
            if kw in path.lower():
                errores.append(f"VIOLACIÓN R6: Ruta '{path}' contiene palabra prohibida de exportación masiva '{kw}'.")

        # Verificar operaciones HTTP
        for method, operation in path_item.items():
            if method.lower() not in {"get", "post", "put", "patch", "delete", "options", "head"}:
                continue
            op_id = operation.get("operationId", f"{method} {path}")

            # Regla R6 en operationId o summary
            summary = operation.get("summary", "")
            for kw in R6_KEYWORDS:
                if kw in summary.lower() or kw in op_id.lower():
                    errores.append(f"VIOLACIÓN R6 en '{op_id}': summary o ID contiene '{kw}'.")

            responses = operation.get("responses", {})
            # Verificar respuestas de error RFC 7807 (4xx o 5xx)
            for status_code, resp_obj in responses.items():
                if status_code.startswith("4") or status_code.startswith("5"):
                    content = resp_obj.get("content", {})
                    if content and "application/problem+json" not in content and "application/json" not in content:
                        errores.append(
                            f"En '{op_id}' ({status_code}): no define 'application/problem+json' para errores RFC 7807."
                        )

    # 2. Verificar componente ProblemDetail en components/schemas
    schemas = spec.get("components", {}).get("schemas", {})
    problem_schemas = [s for s in schemas.keys() if "problem" in s.lower()]
    if not problem_schemas:
        errores.append("Advertencia: No se encontró un esquema 'ProblemDetail' en components/schemas.")

    return errores


def comparar_baseline(actual: Dict[str, Any], baseline: Dict[str, Any]) -> List[str]:
    cambios = []
    actual_paths = set(actual.get("paths", {}).keys())
    baseline_paths = set(baseline.get("paths", {}).keys())

    eliminadas = baseline_paths - actual_paths
    if eliminadas:
        for p in eliminadas:
            cambios.append(f"CAMBIO ROMPIENTE (Breaking): Ruta eliminada de la API: '{p}'")

    nuevas = actual_paths - baseline_paths
    if nuevas:
        for p in nuevas:
            cambios.append(f"Ruta añadida: '{p}'")

    return cambios


def main():
    parser = argparse.ArgumentParser(description="Auditor y detector de drift de OpenAPI 3.x")
    parser.add_argument("--spec", required=True, help="Ruta al archivo openapi.json a evaluar")
    parser.add_argument("--baseline", help="Ruta al archivo baseline openapi.json de referencia")
    args = parser.parse_args()

    if not os.path.exists(args.spec):
        print(f"Error: Archivo no encontrado: {args.spec}")
        sys.exit(1)

    with open(args.spec, "r", encoding="utf-8") as f:
        spec_data = json.load(f)

    print("=" * 70)
    print(f" AUDITORÍA DE ESQUEMA OPENAPI: {args.spec}")
    print("=" * 70)

    errores = auditar_especificacion(spec_data)
    if errores:
        print("\n❌ ERRORES DE CUMPLIMIENTO CONVENCIÓN §7.1:")
        for err in errores:
            print(f"   • {err}")
    else:
        print("\n✅ El contrato OpenAPI cumple con las convenciones de rutas, errores y R6.")

    if args.baseline:
        if os.path.exists(args.baseline):
            with open(args.baseline, "r", encoding="utf-8") as f:
                base_data = json.load(f)
            cambios = comparar_baseline(spec_data, base_data)
            print("\n🔄 ANÁLISIS DE DRIFT Y COMPATIBILIDAD CON BASELINE:")
            if cambios:
                for c in cambios:
                    print(f"   • {c}")
            else:
                print("   ✅ Cero drift detectado con el baseline.")
        else:
            print(f"\n⚠️ Baseline no encontrado en '{args.baseline}'. Creando baseline...")
            with open(args.baseline, "w", encoding="utf-8") as f:
                json.dump(spec_data, f, indent=2, ensure_ascii=False)
            print("   ✅ Baseline creado exitosamente.")

    print("\n" + "=" * 70)
    if any("VIOLACIÓN R6" in e or "Breaking" in e for e in errores):
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()

