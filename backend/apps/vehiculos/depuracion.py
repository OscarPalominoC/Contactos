"""Depuración del catálogo de marcas y líneas al restaurar el legado (software anterior).

1. Las motos que guardan el código de una marca en vez del nombre pasan a tener el nombre.
2. Las marcas con el mismo nombre (sin distinguir mayúsculas ni espacios) se unen en una sola: queda la que tiene
   más líneas (en empate, el código más corto) y las líneas de las demás pasan a ella.
3. Las líneas de relleno («SIN LINEA», «LINEA NO IDENTIFICADA») se quitan: sus motos quedan sin línea, que es lo
   mismo que el formulario ofrece como «Sin línea».
4. Se eliminan las líneas que no usa ninguna moto con RTM, con SOAT o con un cliente que exista.
5. Una línea guardada bajo una marca que ninguna de sus motos tiene pasa a la marca que más usan sus motos (si esa
   marca está en el catálogo).
6. Se eliminan las marcas que no usa ninguna moto con RTM o SOAT, salvo que les quede alguna línea en uso
   (una línea no puede quedar sin marca).

Las motos nunca se borran: guardan la marca y la línea como texto.
"""

import re
from collections import Counter, defaultdict

from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Q, QuerySet

from apps.contactos.models import Contacto
from apps.revisiones.models import Revision, Soat
from apps.vehiculos.models import Linea, Marca, Moto

# Valores del legado que en realidad significan «sin línea».
RELLENO = re.compile(r"^(SIN LINEA|LINEA NO IDENTIFICADA|NO IDENTIFICAD[AO])$")


def _nombre(texto: str) -> str:
    return " ".join(texto.upper().split())


def _con_documentos() -> Q:
    """Moto con alguna RTM o SOAT. EXISTS y no JOIN: unir motos con RTM y SOAT a la vez multiplica las filas."""
    rtm = Exists(Revision.objects.filter(moto_id=OuterRef("placa")))
    soat = Exists(Soat.objects.filter(moto_id=OuterRef("placa")))
    return Q(rtm) | Q(soat)


def _motos_con_codigo() -> int:
    nombres = {_nombre(nombre) for nombre in Marca.objects.values_list("nombre", flat=True)}
    ajustadas = 0
    for codigo, nombre in Marca.objects.values_list("codigo", "nombre"):
        if codigo.upper() not in nombres:
            ajustadas += Moto.objects.filter(marca=codigo.upper()).update(marca=_nombre(nombre))
    return ajustadas


def _unir_duplicadas() -> tuple[int, int]:
    grupos: dict[str, list[Marca]] = defaultdict(list)
    for marca in Marca.objects.annotate(cantidad=Count("lineas")):
        grupos[_nombre(marca.nombre)].append(marca)
    unidas = movidas = 0
    for nombre, marcas in grupos.items():
        marcas.sort(key=lambda m: (-m.cantidad, len(m.codigo), m.codigo))  # type: ignore[attr-defined]
        queda, sobran = marcas[0], [m.codigo for m in marcas[1:]]
        if sobran:
            movidas += Linea.objects.filter(marca_id__in=sobran).update(marca_id=queda.codigo)
            Marca.objects.filter(codigo__in=sobran).delete()
            unidas += len(sobran)
        if queda.nombre != nombre:
            Marca.objects.filter(codigo=queda.codigo).update(nombre=nombre)
    return unidas, movidas


def _lineas_de_relleno() -> int:
    relleno = [linea for linea in Linea.objects.values_list("linea", flat=True) if RELLENO.match(_nombre(linea))]
    relleno += [
        linea for linea in Moto.objects.values_list("linea", flat=True).distinct() if RELLENO.match(_nombre(linea))
    ]
    motos = Moto.objects.filter(linea__in=set(relleno)).update(linea="")
    Linea.objects.filter(linea__in=set(relleno)).delete()
    return motos


def _motos_en_uso() -> QuerySet[Moto]:
    """Motos con RTM, con SOAT o con un cliente que exista."""
    con_cliente = Q(Exists(Contacto.objects.filter(nip=OuterRef("contacto_id"))))
    return Moto.objects.exclude(linea="").filter(_con_documentos() | con_cliente)


def _lineas_sin_uso() -> int:
    en_uso = set(_motos_en_uso().values_list("linea", flat=True).distinct())
    eliminadas, _ = Linea.objects.exclude(linea__in=en_uso).delete()
    return eliminadas


def _lineas_a_la_marca_de_sus_motos() -> int:
    codigos = dict(Marca.objects.values_list("nombre", "codigo"))
    usos: dict[str, Counter[str]] = defaultdict(Counter)
    for linea, marca in _motos_en_uso().values_list("linea", "marca"):
        usos[linea][marca] += 1
    movidas = 0
    for linea, codigo in Linea.objects.values_list("linea", "marca_id"):
        marcas = usos.get(linea, Counter())
        if any(codigos.get(marca) == codigo for marca in marcas):
            continue  # alguna moto de su marca la usa
        # La marca que más motos tiene con esa línea (en empate, la primera en orden alfabético).
        en_catalogo = sorted((-cantidad, marca) for marca, cantidad in marcas.items() if marca in codigos)
        if en_catalogo:
            movidas += Linea.objects.filter(linea=linea).update(marca_id=codigos[en_catalogo[0][1]])
    return movidas


def _marcas_sin_uso() -> int:
    usadas = set(Moto.objects.filter(_con_documentos()).values_list("marca", flat=True).distinct())
    con_lineas = set(Linea.objects.values_list("marca_id", flat=True).distinct())
    eliminadas, _ = Marca.objects.exclude(nombre__in=usadas).exclude(codigo__in=con_lineas).delete()
    return eliminadas


@transaction.atomic
def depurar_catalogo() -> dict[str, int]:
    """Aplica la depuración y devuelve cuántos registros cambió cada paso (sin datos personales)."""
    ajustadas = _motos_con_codigo()
    unidas, movidas = _unir_duplicadas()
    return {
        "motos con el código de la marca en vez del nombre": ajustadas,
        "marcas duplicadas unidas": unidas,
        "líneas pasadas a la marca que queda": movidas,
        "líneas de relleno: motos que quedan sin línea": _lineas_de_relleno(),
        "líneas sin uso eliminadas": _lineas_sin_uso(),
        "líneas pasadas a la marca de sus motos": _lineas_a_la_marca_de_sus_motos(),
        "marcas sin uso eliminadas": _marcas_sin_uso(),
    }
