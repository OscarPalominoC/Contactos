#!/usr/bin/env python3
"""
validar_api_conventions.py
Script determinista para auditar archivos de backend Python (FastAPI y Django DRF)
según el Índice Maestro §7.1 de SOPROTECO y estándares de calidad/seguridad.

Uso:
    python validar_api_conventions.py --path ruta/al/archivo_o_directorio.py
"""

import argparse
import ast
import os
import re
import sys
from typing import List, Dict, Any


FORBIDDEN_CALLS = {"eval", "exec", "compile", "pickle.loads", "pickle.load"}
R6_VIOLATIONS = {"export", "exportar", "csv", "xlsx", "excel", "download_list", "descargar_listado"}


class BackendConventionVisitor(ast.NodeVisitor):
    def __init__(self, filepath: str):
        self.filepath = filepath
        self.issues: List[Dict[str, Any]] = []
        self.warnings: List[Dict[str, Any]] = []
        self.endpoints_count = 0
        self.dtos_count = 0
        self.has_problem_detail = False
        self.has_r6_violation = False

    def add_issue(self, lineno: int, code: str, msg: str):
        self.issues.append({"line": lineno, "code": code, "msg": msg})

    def add_warning(self, lineno: int, code: str, msg: str):
        self.warnings.append({"line": lineno, "code": code, "msg": msg})

    def visit_Call(self, node: ast.Call):
        # 1. Prohibir llamadas a print()
        if isinstance(node.func, ast.Name) and node.func.id == "print":
            self.add_issue(node.lineno, "SEC-001", "Uso prohibido de print(). Debe usarse logging.getLogger(__name__).")

        # 2. Prohibir llamadas peligrosas
        func_name = ""
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name):
                func_name = f"{node.func.value.id}.{node.func.attr}"

        if func_name in FORBIDDEN_CALLS:
            self.add_issue(node.lineno, "SEC-002", f"Llamada prohibida a función insegura: '{func_name}()'.")

        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler):
        # Prohibir bare except: o except Exception: sin relanzar ni loguear
        if node.type is None:
            self.add_issue(node.lineno, "ERR-001", "Uso prohibido de 'except:' desnudo. Debe especificarse el tipo de excepción.")
        elif isinstance(node.type, ast.Name) and node.type.id == "Exception":
            # Verificar si el cuerpo solo tiene pass
            if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                self.add_issue(node.lineno, "ERR-002", "'except Exception: pass' silencioso prohibido. Debe registrarse con logger.exception() o relanzarse.")
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        # Detectar DTOs de Pydantic
        base_names = [b.id for b in node.bases if isinstance(b, ast.Name)]
        if "BaseModel" in base_names:
            self.dtos_count += 1
            if node.name.endswith("Request") or node.name.endswith("Create") or node.name.endswith("Update"):
                # Verificar si tiene model_config = ConfigDict(extra="forbid")
                has_extra_forbid = False
                for stmt in node.body:
                    if isinstance(stmt, ast.Assign):
                        for target in stmt.targets:
                            if isinstance(target, ast.Name) and target.id == "model_config":
                                code_repr = ast.unparse(stmt.value)
                                if 'extra="forbid"' in code_repr or "extra='forbid'" in code_repr:
                                    has_extra_forbid = True
                if not has_extra_forbid:
                    self.add_warning(
                        node.lineno,
                        "DTO-001",
                        f"El DTO de entrada '{node.name}' debe incluir `model_config = ConfigDict(extra='forbid')` para evitar asignación masiva."
                    )
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self._check_function(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        self._check_function(node)
        self.generic_visit(node)

    def _check_function(self, node):
        # Detectar si es un decorador de ruta FastAPI (@router.get, @app.post, etc.)
        is_route = False
        method = ""
        route_path = ""
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute):
                if decorator.func.attr.lower() in {"get", "post", "put", "patch", "delete", "api_route"}:
                    is_route = True
                    method = decorator.func.attr.lower()
                    if decorator.args and isinstance(decorator.args[0], ast.Constant):
                        route_path = str(decorator.args[0].value)

        if is_route:
            self.endpoints_count += 1
            # Verificar R6: exportación prohibida
            for term in R6_VIOLATIONS:
                if term in node.name.lower() or term in route_path.lower():
                    self.has_r6_violation = True
                    self.add_issue(
                        node.lineno,
                        "R6-001",
                        f"Violación de la Regla R6 de SOPROTECO: endpoint o función '{node.name}' sugiere exportación/descarga masiva ({term})."
                    )

            # Verificar rutas mutantes POST/PUT/PATCH para Idempotency-Key
            if method in {"post", "put", "patch"}:
                params_repr = [ast.unparse(arg) for arg in node.args.args]
                idempotency_found = any("idempotency_key" in p.lower() or "idempotency" in p.lower() for p in params_repr)
                if not idempotency_found:
                    self.add_warning(
                        node.lineno,
                        "API-002",
                        f"El endpoint mutante '{node.name}' ({method.upper()}) debe exigir la cabecera 'Idempotency-Key' según §7.1."
                    )

            # Verificar retorno tipado
            if node.returns is None:
                self.add_issue(
                    node.lineno,
                    "TYP-001",
                    f"La función de endpoint '{node.name}' carece de type hint de retorno obligatorio."
                )


def audit_file(filepath: str) -> BackendConventionVisitor:
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    tree = ast.parse(content, filename=filepath)
    visitor = BackendConventionVisitor(filepath)
    visitor.visit(tree)
    return visitor


def main():
    parser = argparse.ArgumentParser(description="Validador de convenciones de Backend Python (SOPROTECO §7.1)")
    parser.add_argument("--path", required=True, help="Ruta al archivo o carpeta Python a auditar")
    args = parser.parse_args()

    files_to_check = []
    if os.path.isfile(args.path):
        files_to_check.append(args.path)
    elif os.path.isdir(args.path):
        for root, _, files in os.walk(args.path):
            for file in files:
                if file.endswith(".py") and not file.startswith("test_"):
                    files_to_check.append(os.path.join(root, file))
    else:
        print(f"Error: Ruta no encontrada '{args.path}'")
        sys.exit(1)

    total_issues = 0
    total_warnings = 0

    print("=" * 70)
    print(" REPORTE DE AUDITORÍA BACKEND PYTHON (SOPROTECO §7.1 / OWASP)")
    print("=" * 70)

    for filepath in files_to_check:
        try:
            visitor = audit_file(filepath)
            print(f"\n📄 Archivo: {filepath}")
            print(f"   • Endpoints detectados: {visitor.endpoints_count}")
            print(f"   • DTOs Pydantic: {visitor.dtos_count}")

            if visitor.issues:
                print("   ❌ ERRORES BLOQUEANTES:")
                for issue in visitor.issues:
                    print(f"      Línea {issue['line']}: [{issue['code']}] {issue['msg']}")
                    total_issues += 1

            if visitor.warnings:
                print("   ⚠️  ADVERTENCIAS DE CALIDAD:")
                for warn in visitor.warnings:
                    print(f"      Línea {warn['line']}: [{warn['code']}] {warn['msg']}")
                    total_warnings += 1

            if not visitor.issues and not visitor.warnings:
                print("   ✅ Cumple 100% con convenciones analizadas.")

        except Exception as e:
            print(f"   ❌ Error de parseo en {filepath}: {e}")
            total_issues += 1

    print("\n" + "=" * 70)
    print(f"RESUMEN FINAL: {total_issues} errores | {total_warnings} advertencias en {len(files_to_check)} archivos.")
    print("=" * 70)

    if total_issues > 0:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()

