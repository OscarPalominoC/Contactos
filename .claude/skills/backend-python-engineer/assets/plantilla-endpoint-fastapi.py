"""
plantilla-endpoint-fastapi.py
Plantilla oficial de endpoint REST en FastAPI conforme a SOPROTECO §7.1:
- Prefijo /api/v1/<recurso>
- Errores RFC 7807 (ProblemDetail)
- DTOs Pydantic v2 con extra="forbid"
- Cabecera obligatoria Idempotency-Key en operaciones mutantes
- Trazabilidad con X-Request-ID
- Tipado estricto al 100%
"""

from typing import Annotated, Any, Dict
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field

# Modelos y utilidades locales del proyecto
from app.api.problemas import ProblemDetail
from app.core.security import require_role
from app.models.enums import UserRole

router = APIRouter(prefix="/api/v1/usuarios", tags=["Usuarios"])

RESPUESTA_PROBLEMA = {"model": ProblemDetail, "content": {"application/problem+json": {}}}


# ---------------------------------------------------------------------------
# DTOs (Data Transfer Objects)
# ---------------------------------------------------------------------------
class UsuarioCreateRequest(BaseModel):
    """Esquema de entrada para registrar un usuario institucional."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(
        ...,
        description="Correo corporativo del usuario. Debe ser único en el sistema.",
        examples=["usuario@ejemplo.test"],
    )
    nombre_completo: str = Field(
        ...,
        min_length=3,
        max_length=150,
        description="Nombres y apellidos completos.",
        examples=["Funcionario Ejemplo"],
    )
    password: str = Field(
        ...,
        min_length=12,
        description="Contraseña de mínimo 12 caracteres (mayúscula, minúscula, número y especial).",
        examples=["<contraseña-segura>"],
    )
    rol: UserRole = Field(
        default=UserRole.OPERADOR,
        description="Rol asignado en el sistema.",
        examples=[UserRole.OPERADOR],
    )


class UsuarioResponse(BaseModel):
    """Esquema público de salida de un usuario registrado."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(..., description="Identificador único UUID v4.")
    email: EmailStr = Field(..., description="Correo institucional.")
    nombre_completo: str = Field(..., description="Nombre registrado.")
    rol: UserRole = Field(..., description="Rol actual.")
    is_active: bool = Field(..., description="Indica si la cuenta está habilitada.")


# ---------------------------------------------------------------------------
# Endpoint POST
# ---------------------------------------------------------------------------
@router.post(
    "",
    response_model=UsuarioResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un nuevo usuario institucional",
    responses={
        status.HTTP_400_BAD_REQUEST: {**RESPUESTA_PROBLEMA, "description": "Violación de regla de negocio."},
        status.HTTP_401_UNAUTHORIZED: {**RESPUESTA_PROBLEMA, "description": "Token inválido o expirado."},
        status.HTTP_403_FORBIDDEN: {**RESPUESTA_PROBLEMA, "description": "Permisos insuficientes."},
        status.HTTP_409_CONFLICT: {**RESPUESTA_PROBLEMA, "description": "El correo ya se encuentra registrado."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {**RESPUESTA_PROBLEMA, "description": "Error de validación sintáctica."},
        status.HTTP_429_TOO_MANY_REQUESTS: {**RESPUESTA_PROBLEMA, "description": "Límite de peticiones alcanzado."},
    },
)
async def crear_usuario(
    payload: UsuarioCreateRequest,
    idempotency_key: Annotated[UUID, Header(alias="Idempotency-Key")],
    request: Request,
    _token_info: Annotated[Dict[str, Any], Depends(require_role([UserRole.ADMIN]))],
) -> UsuarioResponse:
    """Registra un nuevo usuario institucional en el sistema.

    ### Reglas de Negocio:
    * El correo electrónico debe ser único en la organización.
    * Requiere rol `ADMIN` verificado mediante JWT RS256.
    * La contraseña se procesa exclusivamente con Argon2id.
    * Respeta la cabecera `Idempotency-Key`; peticiones repetidas devuelven la misma respuesta sin crear registros adicionales.
    """
    request_id = getattr(request.state, "request_id", "")
    # Lógica de servicio y persistencia transaccional aquí...
    ...

