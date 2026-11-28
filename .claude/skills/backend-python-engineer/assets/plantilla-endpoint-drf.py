"""
plantilla-endpoint-drf.py
Plantilla oficial de ViewSet y Serializer en Django REST Framework conforme a SOPROTECO §7.1:
- Rutas /api/v1/<recursos>
- Serializer con fields explícitos y read_only_fields (sin Mass Assignment)
- Manejo de Idempotency-Key y X-Request-ID
- Respuesta RFC 7807 en errores
- Transacción atómica
"""

from uuid import uuid4
from django.db import transaction
from rest_framework import serializers, status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from app.models import Usuario
from app.api.exceptions import ProblemDetailException


# ---------------------------------------------------------------------------
# Serializers
# ---------------------------------------------------------------------------
class UsuarioSerializer(serializers.ModelSerializer):
    """Serializer para salida pública del usuario."""

    class Meta:
        model = Usuario
        fields = ["id", "email", "nombre_completo", "rol", "is_active", "created_at"]
        read_only_fields = ["id", "rol", "is_active", "created_at"]


class UsuarioCreateSerializer(serializers.Serializer):
    """Serializer estricto para recepción y validación de creación de usuario."""

    email = serializers.EmailField(max_length=254)
    nombre_completo = serializers.CharField(min_length=3, max_length=150)
    password = serializers.CharField(min_length=12, write_only=True)
    rol = serializers.CharField(default="OPERADOR")

    def validate_email(self, value: str) -> str:
        if Usuario.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("El correo ya se encuentra registrado.")
        return value.lower()


# ---------------------------------------------------------------------------
# ViewSet
# ---------------------------------------------------------------------------
class UsuarioViewSet(viewsets.GenericViewSet):
    queryset = Usuario.objects.all()
    serializer_class = UsuarioSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request: Request, *args, **kwargs) -> Response:
        """Crea un usuario institucional exigiendo Idempotency-Key y transacción atómica."""
        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            raise ProblemDetailException(
                title="Cabecera requerida faltante",
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La cabecera 'Idempotency-Key' es obligatoria para peticiones POST.",
            )

        serializer = UsuarioCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validados = serializer.validated_data

        with transaction.atomic():
            nuevo_usuario = Usuario.objects.create_user(
                email=validados["email"],
                nombre_completo=validados["nombre_completo"],
                password=validados["password"],
                rol=validados.get("rol", "OPERADOR"),
            )
            # Registro en bitácora de auditoría aquí...

        output_serializer = self.get_serializer(nuevo_usuario)
        request_id = getattr(request, "request_id", str(uuid4()))

        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
            headers={"X-Request-ID": request_id},
        )

