"""Exportación SARLAFT: solo las personas de las RTM del período, en la plantilla oficial con sus listas y validaciones."""

import io
import re
import warnings
import zipfile
from datetime import date
from typing import Any

import openpyxl
import pytest
from django.utils import timezone

from apps.comun.models import RegistroAuditoria
from apps.contactos.models import Contacto
from apps.contactos.sarlaft import PLANTILLA, contactos_del_periodo, generar_planilla
from apps.revisiones.models import Revision
from apps.vehiculos.models import Moto
from tests.conftest import SARLAFT_MINIMO, ClienteApi, crear_usuario
from tests.test_motos import datos_moto

NOVIEMBRE = {"desde": "2026-11-01", "hasta": "2026-11-30"}


def persona(nip: str, nombres: str, **extra: Any) -> Contacto:
    datos = {**SARLAFT_MINIMO, "nombres": nombres, "apellidos": "PRUEBA", **extra}
    return Contacto.objects.create(nip=nip, nombre=f"{datos['nombres']} {datos['apellidos']}", **datos)


def rtm(certificado: str, moto: Moto, dia: date, **extra: Any) -> Revision:
    return Revision.objects.create(certificado=certificado, moto=moto, fecha_certificado=dia, **extra)


@pytest.fixture
def escenario(db: Any) -> dict[str, Any]:
    dueno = persona("111", "DUEÑO", celular="3001234567", ciudad="Barrancabermeja", moneda_extranjera="Sí")
    favor = persona("222", "VECINO")
    otro = persona("333", "DE OCTUBRE")
    incompleto = Contacto.objects.create(nip="444", nombre="SIN SARLAFT")
    moto_dueno = Moto.objects.create(placa="AAA11A", marca="HONDA", contacto=dueno)
    moto_otro = Moto.objects.create(placa="BBB22B", marca="HONDA", contacto=otro)
    moto_incompleto = Moto.objects.create(placa="CCC33C", marca="HONDA", contacto=incompleto)
    rtm("R1", moto_dueno, date(2026, 11, 5))
    rtm("R2", moto_dueno, date(2026, 11, 20))  # mismo dueño: una sola fila
    rtm("R3", moto_dueno, date(2026, 11, 21), presentante=favor)  # la trajo otra persona: va el presentante
    rtm("R4", moto_otro, date(2026, 10, 31))  # fuera del período
    rtm("R5", moto_otro, date(2026, 11, 6), estado="ANULADO")  # anulada: no cuenta
    rtm("R6", moto_incompleto, date(2026, 11, 7))
    return {"dueno": dueno, "favor": favor, "incompleto": incompleto}


def leer(contenido: bytes) -> Any:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # openpyxl avisa que no lee validaciones x14 (sí están en el XML)
        return openpyxl.load_workbook(io.BytesIO(contenido))


class TestPeriodo:
    def test_solo_rtm_del_periodo_sin_repetir(self, escenario: dict[str, Any]) -> None:
        nips = [c.nip for c in contactos_del_periodo(date(2026, 11, 1), date(2026, 11, 30))]
        assert nips == ["111", "222", "444"]


class TestPlanilla:
    def test_conserva_plantilla_y_escribe_desde_la_fila_3(self, escenario: dict[str, Any]) -> None:
        contenido = generar_planilla([escenario["dueno"], escenario["favor"]])
        libro = leer(contenido)
        assert libro.sheetnames == ["Contrapartes", "_Listas", "Opciones"]
        assert libro["_Listas"].sheet_state == "veryHidden"
        hoja = libro["Contrapartes"]
        plantilla = leer(PLANTILLA.read_bytes())["Contrapartes"]
        for fila in (1, 2):
            assert [c.value for c in hoja[fila]] == [c.value for c in plantilla[fila]]
        assert hoja.max_column == 25
        fila3 = [c.value for c in hoja[3]]
        assert fila3[0] == "Cédula de ciudadanía"
        assert fila3[1] == 111
        assert fila3[2:4] == ["DUEÑO", "PRUEBA"]
        assert fila3[5] == "Colombia"
        assert fila3[9] == "Barrancabermeja"
        assert fila3[10] == 3001234567
        assert fila3[13] == "Sí"
        assert fila3[23:25] == ["si", "si"]
        assert [c.value for c in hoja[4]][1] == 222
        assert hoja.max_row == 4

    def test_validaciones_intactas_incluidas_las_extendidas(self, escenario: dict[str, Any]) -> None:
        contenido = generar_planilla([escenario["dueno"]])
        with zipfile.ZipFile(io.BytesIO(contenido)) as libro:
            hoja = libro.read("xl/worksheets/sheet1.xml").decode()
        assert hoja.count("<dataValidation ") == 4
        assert re.findall(r"<xm:f>(.*?)</xm:f>", hoja) == [
            "_Listas!$A$2:$A$12",
            "_Listas!$B$2:$B$34",
            "_Listas!$C$2:$C$508",
        ]
        assert '<dimension ref="A1:Y3"/>' in hoja

    def test_fecha_de_nacimiento_es_fecha_de_excel(self, escenario: dict[str, Any]) -> None:
        """Se envía como fecha de Excel (no como texto AAAA-MM-DD), mostrada como dd/mm/aaaa."""
        escenario["dueno"].fecha_nacimiento = date(1985, 3, 17)
        libro = leer(generar_planilla([escenario["dueno"]]))
        celda = libro["Contrapartes"]["E3"]
        assert celda.is_date
        assert celda.value.date() == date(1985, 3, 17)
        assert celda.number_format == "dd/mm/yyyy"
        # El estilo nuevo no cambia el de las celdas de la plantilla.
        assert libro["Contrapartes"]["E2"].number_format == "General"

    def test_textos_se_escapan(self, escenario: dict[str, Any]) -> None:
        escenario["dueno"].direccion = 'CRA 4 <#5> & "LOCAL"'
        libro = leer(generar_planilla([escenario["dueno"]]))
        assert libro["Contrapartes"]["G3"].value == 'CRA 4 <#5> & "LOCAL"'


class TestApi:
    def test_revision_lista_incompletos(self, api_admin: ClienteApi, escenario: dict[str, Any]) -> None:
        cuerpo = api_admin.get("/api/v1/contactos/sarlaft/revision", NOVIEMBRE).json()
        assert cuerpo["total"] == 3
        assert cuerpo["completos"] == 2
        assert [i["nip"] for i in cuerpo["incompletos"]] == ["444"]
        assert "nombres" in cuerpo["incompletos"][0]["faltantes"]

    def test_exporta_solo_completos(self, api_admin: ClienteApi, escenario: dict[str, Any]) -> None:
        respuesta = api_admin.get("/api/v1/contactos/sarlaft/exportar", NOVIEMBRE)
        assert respuesta.status_code == 200
        assert respuesta["Content-Type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        assert 'filename="SARLAFT_2026-11-01_2026-11-30.xlsx"' in respuesta["Content-Disposition"]
        assert respuesta["X-Sarlaft-Excluidos"] == "1"
        hoja = leer(respuesta.content)["Contrapartes"]
        assert [hoja.cell(row=f, column=2).value for f in range(3, hoja.max_row + 1)] == [111, 222]
        registro = RegistroAuditoria.objects.get(accion="exportar")
        assert registro.cambios == {"desde": "2026-11-01", "hasta": "2026-11-30", "filas": 2, "excluidos": 1}

    @pytest.mark.parametrize(
        "parametros",
        [
            {},
            {"desde": "2026-11-30", "hasta": "2026-11-01"},
            {"desde": "x", "hasta": "2026-11-01"},
            {"desde": "2025-01-01", "hasta": "2026-11-30"},
        ],
    )
    def test_periodo_invalido(self, api_admin: ClienteApi, parametros: dict[str, str]) -> None:
        assert api_admin.get("/api/v1/contactos/sarlaft/exportar", parametros).status_code == 422
        assert api_admin.get("/api/v1/contactos/sarlaft/revision", parametros).status_code == 422

    def test_el_usuario_revisa_y_exporta(self, api_usuario: ClienteApi, escenario: dict[str, Any]) -> None:
        """Si el administrador no está, el usuario también lo hace (aprobado el 2026-11-30); queda auditado."""
        assert api_usuario.get("/api/v1/contactos/sarlaft/revision", NOVIEMBRE).status_code == 200
        assert api_usuario.get("/api/v1/contactos/sarlaft/exportar", NOVIEMBRE).status_code == 200
        assert RegistroAuditoria.objects.filter(accion="exportar", usuario="900002").exists()

    @pytest.mark.parametrize("rol", ["ingeniero", "tecnico"])
    def test_los_demas_roles_no(self, api: ClienteApi, grupos: None, escenario: dict[str, Any], rol: str) -> None:
        api.force_authenticate(crear_usuario("850001", rol))
        assert api.get("/api/v1/contactos/sarlaft/exportar", NOVIEMBRE).status_code == 403
        assert api.get("/api/v1/contactos/sarlaft/revision", NOVIEMBRE).status_code == 403


class TestSoloLaRtmEntraEnLaExportacion:
    """Registrar una moto o un SOAT no mete a nadie en el SARLAFT: solo cuenta la RTM."""

    @staticmethod
    def exportados(api: ClienteApi) -> list[str]:
        hoy = timezone.localdate()
        desde = date(hoy.year, hoy.month, 1)
        nips = [c.nip for c in contactos_del_periodo(desde, hoy)]
        periodo = {"desde": desde.isoformat(), "hasta": hoy.isoformat()}
        assert api.get("/api/v1/contactos/sarlaft/revision", periodo).json()["total"] == len(nips)
        return nips

    def test_crear_moto_no_aparece_en_sarlaft(self, api_usuario: ClienteApi, contacto_completo: Contacto) -> None:
        respuesta = api_usuario.post("/api/v1/motos", datos_moto(contacto_completo, fecha_venc_rtmg=None))
        assert respuesta.status_code == 201, respuesta.json()
        assert self.exportados(api_usuario) == []

    def test_solo_soat_no_aparece_en_sarlaft(
        self, api_usuario: ClienteApi, moto_completa: Moto, contacto_completo: Contacto
    ) -> None:
        datos = {
            "numero": "999",
            "aseguradora": "mundial",
            "placa": moto_completa.placa,
            "fecha_soat": timezone.localdate().isoformat(),
        }
        assert api_usuario.post("/api/v1/soats", datos).status_code == 201
        assert self.exportados(api_usuario) == []

    def test_con_rtm_si_aparece(
        self, api_usuario: ClienteApi, moto_completa: Moto, contacto_completo: Contacto
    ) -> None:
        rtm("R1", moto_completa, timezone.localdate())
        assert self.exportados(api_usuario) == [contacto_completo.nip]
