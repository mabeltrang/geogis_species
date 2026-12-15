"""Textos EXACTOS de los desplegables del admin de GeoGIS.

La API de GeoGIS devuelve y recibe el texto completo (ej. "Vulnerable (VU)"),
por eso el valor guardado y la etiqueta son el mismo texto.
"""
from django.db import models


class NivelAmenaza(models.TextChoices):
    """Lista compartida por UICN y MADS."""

    CR = "Peligro crítico (CR)", "Peligro crítico (CR)"
    EN = "Peligro (EN)", "Peligro (EN)"
    VU = "Vulnerable (VU)", "Vulnerable (VU)"
    NT = "Casi amenazado (NT)", "Casi amenazado (NT)"
    LC = "Preocupación menor (LC)", "Preocupación menor (LC)"
    DD = "Datos insuficientes (DD)", "Datos insuficientes (DD)"
    NE = "No evaluado (NE)", "No evaluado (NE)"
    NA = "No aplica (NA)", "No aplica (NA)"


class ApendiceCites(models.TextChoices):
    NO_APLICA = "No aplica", "No aplica"
    I = "Apéndice I", "Apéndice I"  # noqa: E741
    II = "Apéndice II", "Apéndice II"
    III = "Apéndice III", "Apéndice III"


class Uso(models.TextChoices):
    ACTIVIDADES_PRODUCTIVAS = "Actividades productivas", "Actividades productivas"
    USO_CULTURAL = "Uso cultural", "Uso cultural"
    OTRO = "Otro", "Otro"
    SUBSISTENCIA = "Subsistencia", "Subsistencia"
    CULTIVO = "Cultivo", "Cultivo"


class Distribucion(models.TextChoices):
    COSMOPOLITA = "Cosmopolita", "Cosmopolita"
    CASI_ENDEMICA = "Casi endémica", "Casi endémica"
    RESTRINGIDA = "Restringida", "Restringida"
    ENDEMICA = "Endémica", "Endémica"


class CategoriaVeda(models.TextChoices):
    CR = "CR", "Peligro crítico (CR)"
    EN = "EN", "Peligro (EN)"
    VU = "VU", "Vulnerable (VU)"
    NT = "NT", "Casi amenazado (NT)"
    LC = "LC", "Preocupación menor (LC)"


class NivelVeda(models.TextChoices):
    """Según la documentación de la API. Falta confirmar con Camilo si hay un
    nivel regional (vedas por CAR)."""

    NACIONAL = "NAC", "Nacional"
    INTERNACIONAL = "INT", "Internacional"


class VigenciaVeda(models.TextChoices):
    INDEFINIDA = "IND", "Indefinida"


class AlcanceVedaCar(models.TextChoices):
    ESPECIE = "especie", "Especie"
    GENERO = "genero", "Género completo"
    FAMILIA = "familia", "Familia completa"
    OTRO = "otro", "Otro (nombre antiguo o común)"
