"""
plantilla-problem-detail.py
Implementación canónica y reutilizable del estándar RFC 7807 (Problem Details)
para FastAPI, con middleware de correlación X-Request-ID y manejadores globales.
"""

from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException


class ProblemDetail(BaseModel):
    """Estructura de error conforme a RFC 7807 (application/problem+json)."""

    type: str = Field(
        default="about:blank",
        description="URI absoluta o relativa que identifica el tipo de problema.",
    )
    title: str = Field(
        ...,
        description="Resumen corto y legible del tipo de problema.",
    )
    status: int = Field(
        ...,
        description="Código de estado HTTP generado por el servidor.",
    )
    detail: Optional[str] = Field(
        default=None,
        description="Explicación detallada específica de esta ocurrencia.",
    )
    instance: Optional[str] = Field(
        default=None,
        description="URI de la ruta de la petición que originó el problema.",
    )
    request_id: str = Field(
        ...,
        description="Identificador único de correlación (X-Request-ID) para trazabilidad en logs.",
    )
    errors: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="Lista de errores específicos de validación de campos si aplica.",
    )


class APIProblemException(Exception):
    """Excepción de negocio para lanzar respuestas RFC 7807 directamente."""

    def __init__(
        self,
        status_code: int,
        title: str,
        detail: Optional[str] = None,
        type_uri: str = "about:blank",
        errors: Optional[List[Dict[str, Any]]] = None,
    ):
        self.status_code = status_code
        self.title = title
        self.detail = detail
        self.type_uri = type_uri
        self.errors = errors
        super().__init__(detail or title)


def registrar_manejadores_rfc7807(app: FastAPI) -> None:
    """Configura el middleware de trazabilidad y los exception handlers en FastAPI."""

    @app.middleware("http")
    async def middleware_request_id(request: Request, call_next):
        # Acepta el ID del cliente o genera uno nuevo
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    @app.exception_handler(APIProblemException)
    async def manejador_problema_negocio(request: Request, exc: APIProblemException) -> JSONResponse:
        request_id = getattr(request.state, "request_id", str(uuid4()))
        problema = ProblemDetail(
            type=exc.type_uri,
            title=exc.title,
            status=exc.status_code,
            detail=exc.detail,
            instance=request.url.path,
            request_id=request_id,
            errors=exc.errors,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=problema.model_dump(exclude_none=True),
            media_type="application/problem+json",
            headers={"X-Request-ID": request_id},
        )

    @app.exception_handler(StarletteHTTPException)
    async def manejador_http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        request_id = getattr(request.state, "request_id", str(uuid4()))
        problema = ProblemDetail(
            title=str(exc.detail),
            status=exc.status_code,
            instance=request.url.path,
            request_id=request_id,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=problema.model_dump(exclude_none=True),
            media_type="application/problem+json",
            headers={**(exc.headers or {}), "X-Request-ID": request_id},
        )

    @app.exception_handler(RequestValidationError)
    async def manejador_validacion(request: Request, exc: RequestValidationError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", str(uuid4()))
        # Limpieza de errores para no reflejar datos sensibles del cliente (sin 'input' ni 'ctx')
        errores_limpios = [
            {"loc": list(err.get("loc", [])), "msg": err.get("msg", ""), "type": err.get("type", "")}
            for err in exc.errors()
        ]
        problema = ProblemDetail(
            type="https://api.soproteco.test/errores/validacion-datos",
            title="Error de validación sintáctica o de esquema",
            status=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Uno o más campos de la petición no cumplen con el formato o restricciones requeridas.",
            instance=request.url.path,
            request_id=request_id,
            errors=errores_limpios,
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=problema.model_dump(exclude_none=True),
            media_type="application/problem+json",
            headers={"X-Request-ID": request_id},
        )

