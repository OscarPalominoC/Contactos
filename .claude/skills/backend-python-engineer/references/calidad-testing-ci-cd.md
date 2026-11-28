# Calidad de Código, Pruebas TDD y Puertas de CI/CD (Python)

Este documento define los estándares obligatorios de pruebas automatizadas, análisis estático y puertas de enlace (*quality gates*) en el flujo de integración continua para proyectos backend en Python.

---

## 1. Estrategia TDD con Pytest (Cobertura $\ge 85\%$)

Se aplica de manera innegociable la metodología **Test-Driven Development (TDD)** con el ciclo:
$$\text{Red (Prueba Fallida)} \longrightarrow \text{Green (Código Mínimo que Pasa)} \longrightarrow \text{Refactor (Mejora y Limpieza)}$$

### Reglas de Cobertura
- Cobertura global del código mínima del **85 %**.
- Prohibido bajar el umbral o excluir módulos en CI/CD con directivas como `# pragma: no cover` para eludir pruebas de lógica o validadores.
- La ejecución de pruebas en CI debe incluir el flag de fallo por cobertura:
  ```bash
  pytest --cov=app --cov-report=term-missing --cov-fail-under=85 tests/
  ```

---

## 2. Niveles de Pruebas Automatizadas

```mermaid
flowchart TD
    A[Nivel 1: Pruebas Unitarias] -->|Lógica pura, cálculos, DTOs| B[Rápidas, sin I/O, sin BD]
    C[Nivel 2: Pruebas de Integración de Endpoints] -->|TestClient / APIClient| D[Valida HTTP, RFC 7807, Headers, Auth 401/403]
    E[Nivel 3: Pruebas de Base de Datos] -->|Postgres desechable / Testcontainers| F[Transacciones atómicas, RLS, SELECT FOR UPDATE]
```

### 2.1. Prueba de Conformidad con la Regla R6 (Innegociable)
Toda aplicación debe incluir un test unitario que verifique que ningún endpoint exponga rutas de exportación:

```python
def test_regla_r6_sin_rutas_de_exportacion(client):
    """Garantiza que la API no contiene endpoints de exportación masiva ni descargas."""
    from app.main import app
    rutas_prohibidas = {"export", "exportar", "csv", "xlsx", "excel", "download-list"}

    for route in app.routes:
        path = getattr(route, "path", "").lower()
        name = getattr(route, "name", "").lower()
        for palabra in rutas_prohibidas:
            assert palabra not in path, f"Violación R6: ruta prohibida detectada '{path}'"
            assert palabra not in name, f"Violación R6: función prohibida detectada '{name}'"
```

---

## 3. Herramientas de Análisis Estático y Puertas de Calidad

### 3.1. Ruff (Linter & Formatter de Alta Velocidad)
Reemplaza a Flake8, Black, isort y pyupgrade. Debe configurarse con las reglas de seguridad `S` (flake8-bandit).

```bash
# Verificación de linting
ruff check .

# Verificación de formato
ruff format --check .
```

### 3.2. Mypy en Modo Estricto (`--strict`)
El tipado estricto es obligatorio en todo el backend:
- `disallow_untyped_defs = true`
- `disallow_incomplete_defs = true`
- `warn_return_any = true`
- `no_implicit_optional = true`

```bash
mypy --strict app/
```

### 3.3. Análisis de Seguridad SAST con Bandit
Bandit analiza el Árbol de Sintaxis Abstracta (AST) en busca de olores de seguridad:
```bash
bandit -r app/ -ll --exclude tests/
```

### 3.4. Auditoría de Cadena de Suministro con `pip-audit`
Audita las dependencias del entorno o lockfile contra vulnerabilidades conocidas (CVEs):
```bash
pip-audit --strict
```

---

## 4. Pipeline de CI/CD de Preparación para Producción

Todo Pull Request debe superar la secuencia automatizada:

```yaml
name: CI Quality Gate

on: [push, pull_request]

jobs:
  backend-gate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: "pip"

      - name: Instalar Dependencias
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements-dev.txt

      - name: 1. Ruff Lint & Format
        run: |
          ruff check .
          ruff format --check .

      - name: 2. Mypy Strict Type Check
        run: mypy --strict app/

      - name: 3. Bandit Security Scan
        run: bandit -r app/ -ll --exclude tests/

      - name: 4. Dependency Vulnerability Audit
        run: pip-audit --strict

      - name: 5. Pytest con Cobertura >= 85%
        run: pytest --cov=app --cov-fail-under=85 tests/

      - name: 6. Drift Check de OpenAPI
        run: python scripts/verificar_drift_openapi.py --spec openapi.json --baseline openapi-baseline.json
```

