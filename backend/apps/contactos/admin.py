from typing import Any

from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import URLPattern, path, reverse
from django.utils.html import format_html

from apps.comun.excepciones import DatosInvalidos
from apps.contactos.corregir_documento import corregir_documento
from apps.contactos.models import Contacto


class CorregirDocumentoForm(forms.Form):
    nip_nuevo = forms.CharField(
        label="Cédula nueva",
        max_length=40,
        help_text="Solo números, letras y guiones (3 a 30). Si ya existe un cliente con esa cédula, se rechaza.",
    )


@admin.register(Contacto)
class ContactoAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    list_display = ("nip", "nombre", "celular", "estado", "mes_nac", "dia_nac", "fecha_registro")
    list_filter = ("estado", "mes_nac")
    search_fields = ("nip", "nombre")
    date_hierarchy = "fecha_registro"
    readonly_fields = (
        "nip",
        "creado_en",
        "actualizado_en",
        "creado_por",
        "actualizado_por",
        "fecha_registro",
        "usuario",
    )
    list_per_page = 50
    show_full_result_count = False

    def get_readonly_fields(self, request: HttpRequest, obj: Contacto | None = None) -> tuple[str, ...]:
        # Al crear, la cédula se escribe; al editar, solo se corrige con «Corregir documento».
        campos = tuple(self.readonly_fields)
        return campos if obj is not None else tuple(c for c in campos if c != "nip")

    def get_urls(self) -> list[URLPattern]:
        propias = [
            path(
                "<path:object_id>/corregir-documento/",
                self.admin_site.admin_view(self.corregir_documento_vista),
                name="contactos_contacto_corregir_documento",
            )
        ]
        return propias + super().get_urls()

    def corregir_documento_vista(self, request: HttpRequest, object_id: str) -> HttpResponse:
        contacto = self.get_object(request, object_id)
        if contacto is None:
            raise Http404
        if not self.has_change_permission(request, contacto):
            raise PermissionDenied
        formulario = CorregirDocumentoForm(request.POST or None)
        if request.method == "POST" and formulario.is_valid():
            try:
                corregido = corregir_documento(contacto, formulario.cleaned_data["nip_nuevo"], request.user.nip)  # type: ignore[union-attr]
            except DatosInvalidos as error:
                detalle: Any = error.detail
                for mensaje in detalle.get("nip", []):
                    formulario.add_error("nip_nuevo", str(mensaje))
            else:
                messages.success(request, format_html("La cédula de {} ahora es {}.", corregido.nombre, corregido.nip))
                return HttpResponseRedirect(reverse("admin:contactos_contacto_change", args=[corregido.pk]))
        contexto = {
            **self.admin_site.each_context(request),
            "opts": self.opts,
            "original": contacto,
            "form": formulario,
            "title": "Corregir documento",
        }
        return TemplateResponse(request, "admin/contactos/contacto/corregir_documento.html", contexto)
