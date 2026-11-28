# Guía de Seguridad Defensiva y OWASP Backend (Python)

Esta guía establece las directrices de codificación defensiva y endurecimiento de seguridad aplicables a FastAPI y Django REST Framework, protegiendo los servicios contra las vulnerabilidades del OWASP Top 10 API Security.

---

## 1. Prevención de Asignación Masiva (*Mass Assignment*)

Nunca desempacar diccionarios no filtrados directamente sobre instancias del ORM.

### En FastAPI con Pydantic v2
Todo DTO de entrada debe prohibir explícitamente atributos no declarados:

```python
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class UsuarioCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")  # Rechaza 422 si envían 'is_superuser', 'rol', etc.

    email: EmailStr
    nombre_completo: str = Field(..., min_length=3, max_length=150)
```

Al persistir en la base de datos:
```python
# ❌ VULNERABLE: Inyección de campos arbitrarios
db.add(Usuario(**payload.model_dump()))

# ✅ SEGURO: Mapeo explícito
datos = payload.model_dump(exclude_unset=True)
nuevo_usuario = Usuario(
    email=datos["email"],
    nombre_completo=datos["nombre_completo"],
    rol=UserRole.OPERADOR,  # Asignado por lógica de negocio autorizada
)
```

### En Django REST Framework
Los serializers deben definir `fields` de forma explícita y marcar atributos sensibles en `read_only_fields`:

```python
class UsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = ["id", "email", "nombre_completo", "rol", "created_at"]
        read_only_fields = ["id", "rol", "created_at"]  # Jamás modificables por el cliente
```

---

## 2. Prevención de Inyecciones (SQLi, Comandos, NoSQL)

1. **Inyección SQL:**
   - Usar siempre consultas parametrizadas a través del ORM (SQLAlchemy / Django ORM).
   - **PROHIBIDO:** Concatenar strings o usar f-strings dentro de `text()` o `extra()`:
     ```python
     # ❌ PROHIBIDO
     db.execute(text(f"SELECT * FROM usuarios WHERE email = '{email}'"))

     # ✅ SEGURO
     db.execute(text("SELECT * FROM usuarios WHERE email = :email"), {"email": email})
     ```
2. **Inyección de Comandos:**
   - Evitar `subprocess` cuando existan librerías nativas de Python.
   - Si es indispensable, usar listas y jamás `shell=True`:
     ```python
     # ✅ SEGURO
     subprocess.run(["/usr/bin/tool", "--arg", parametro_sanitizado], check=True, shell=False)
     ```
3. **Inyección NoSQL:**
   - Al consultar MongoDB con Motor o Beanie, jamás aceptar diccionarios sin tipar (`dict`) provenientes del cliente. Validar contra modelos Pydantic con tipos primitivos (`str`, `int`) para evitar operadores maliciosos como `{"$ne": null}`.

---

## 3. Criptografía y Hashing de Contraseñas

- **Algoritmo Obligatorio:** **Argon2id** (`argon2-cffi`) como estándar preferido, o bcrypt con costo $\ge 12$.
- **Prohibido:** MD5, SHA-1, SHA-256 o SHA-512 sin sal para almacenamiento de contraseñas.
- **Generación de Tokens Aleatorios:**
  ```python
  import secrets

  # ✅ Generación criptográficamente segura
  token_recuperacion = secrets.token_urlsafe(32)
  ```
- **Comparación Segura en Tiempo Constante:**
  ```python
  import hmac

  # Evita ataques de temporización (timing attacks)
  es_valido = hmac.compare_digest(token_proporcionado, token_almacenado)
  ```

---

## 4. Configuración Fail-Fast y Gestión de Secretos

Prohibido dispersar llamadas `os.getenv()` con valores por defecto débiles. Emplear **Pydantic Settings**:

```python
from pydantic import Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict

class BackendSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=True)

    ENVIRONMENT: str = Field(default="production")
    DEBUG: bool = False
    DATABASE_URL: PostgresDsn
    JWKS_URL: str
    JWT_ISSUER: str
    JWT_AUDIENCE: str
    CORS_ALLOWED_ORIGINS: list[str] = []

# La aplicación fallará de inmediato al iniciar si falta alguna variable crítica
settings = BackendSettings()
```

---

## 5. Endurecimiento de CORS y Cabeceras HTTP

```python
from fastapi.middleware.cors import CORSMiddleware

# ❌ PROHIBIDO: Wildcard con credenciales
# allow_origins=["*"], allow_credentials=True

# ✅ SEGURO: Orígenes explícitos desde configuración
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID", "Idempotency-Key"],
    expose_headers=["X-Request-ID", "Retry-After"],
)
```

### Cabeceras Mandatorias de Respuesta
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Strict-Transport-Security: max-age=31536000; includeSubDomains`
- `Referrer-Policy: strict-origin-when-cross-origin`

---

## 6. Blindaje contra DoS y Subida Segura de Archivos

1. **Límites de Tráfico (Rate Limiting):**
   - Configurar `slowapi` en FastAPI o `django-ratelimit` en rutas sensibles (`/login`, `/token`, `/recuperar-password`).
   - Superado el umbral, retornar **429** con cabecera `Retry-After: <segundos>`.
2. **Validación de Archivos:**
   - Establecer límite estricto de tamaño de payload (ej: máx. 5 MB).
   - Validar **Magic Bytes** con `python-magic`, jamás confiar en la extensión o el `Content-Type` enviado por el navegador.
   - Renombrar el archivo a un UUID único y almacenarlo fuera del webroot de ejecución.

