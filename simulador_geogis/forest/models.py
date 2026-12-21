"""Réplica de los modelos de especies de GeoGIS, armada desde el formulario del
admin real y la documentación de la API. No es el código de GeoGIS: los nombres
de campo son los que expone la API; lo que no se conoce está marcado como supuesto.
"""
from django.db import models

from forest.choices import (
    AlcanceVedaCar,
    ApendiceCites,
    CategoriaVeda,
    Distribucion,
    NivelAmenaza,
    NivelVeda,
    Uso,
    VigenciaVeda,
)


class FamilySpecie(models.Model):
    name = models.CharField("Nombre", max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Corporation(models.Model):
    """Corporaciones autónomas (CAR) y autoridades ambientales."""

    nomenclature = models.CharField("Nomenclatura", max_length=20, unique=True)
    name = models.CharField("Nombre", max_length=200)
    nit = models.CharField("NIT", max_length=20, blank=True)

    class Meta:
        ordering = ["nomenclature"]

    def __str__(self) -> str:
        return self.nomenclature


class ProhibitedSpecie(models.Model):
    # Supuesto: la API no muestra id, así que el nombre científico es la llave.
    scientific = models.CharField("Nombre científico", max_length=150, primary_key=True)
    synonymous = models.CharField("Sinónimos", max_length=1000, blank=True, null=True)
    # Supuesto: puede quedar vacía si la especie no tiene categoría conocida.
    category = models.CharField(
        "Categoría de amenaza", max_length=2, choices=CategoriaVeda.choices, blank=True
    )
    level = models.CharField("Nivel de la veda", max_length=3, choices=NivelVeda.choices)
    entity = models.CharField("Entidad que establece la veda", max_length=100)
    validity = models.CharField(
        "Vigencia", max_length=3, choices=VigenciaVeda.choices, default=VigenciaVeda.INDEFINIDA
    )

    class Meta:
        ordering = ["scientific"]

    def __str__(self) -> str:
        return self.scientific


class Specie(models.Model):
    # La API busca y edita por nombre científico (/forest/specie/{scientific}/) y
    # no muestra id: por eso es la llave primaria.
    scientific = models.CharField("Nombre científico", max_length=150, primary_key=True)
    common = models.CharField("Nombre común", max_length=150)
    division = models.CharField("División taxonómica", max_length=100, blank=True)
    clase = models.CharField("Clase de la especie", max_length=100, blank=True)
    order = models.CharField("Orden de la especie", max_length=100, blank=True)
    gender = models.CharField("Género", max_length=100, blank=True)
    cites = models.CharField(
        "Apéndice CITES", max_length=20, choices=ApendiceCites.choices, blank=True
    )
    uicn = models.CharField(
        "Nivel de amenaza UICN", max_length=30, choices=NivelAmenaza.choices, blank=True
    )
    mads = models.CharField(
        "Nivel de amenaza MADS", max_length=30, choices=NivelAmenaza.choices, blank=True
    )
    uso = models.CharField("Uso", max_length=30, choices=Uso.choices, blank=True)
    distribution = models.CharField(
        "Distribución", max_length=20, choices=Distribucion.choices, blank=True
    )
    family = models.ForeignKey(
        FamilySpecie, verbose_name="Familia", on_delete=models.PROTECT, related_name="species"
    )
    veda = models.ForeignKey(
        ProhibitedSpecie,
        verbose_name="Veda",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="species",
    )

    class Meta:
        ordering = ["scientific"]
        indexes = [models.Index(fields=["common"])]

    def __str__(self) -> str:
        return self.scientific


class VedaCar(models.Model):
    """PROPUESTA (no existe en el GeoGIS real): vedas regionales por CAR.

    Una fila por CAR y por "fragmento" de la norma: puede ser una especie, un
    género completo, una familia o un nombre antiguo. Cuando el fragmento es una
    especie del catálogo, queda enlazada en `specie`.
    """

    corporation = models.ForeignKey(
        Corporation, verbose_name="CAR", on_delete=models.CASCADE, related_name="vedas_car"
    )
    fragmento = models.CharField("Nombre en la norma", max_length=150)
    alcance = models.CharField("Alcance", max_length=10, choices=AlcanceVedaCar.choices)
    specie = models.ForeignKey(
        Specie, verbose_name="Especie", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="vedas_car",
    )
    nombre_comun = models.CharField("Nombre común", max_length=150, blank=True)
    norma = models.CharField("Norma", max_length=300)
    tipo = models.CharField("Tipo de veda", max_length=100, blank=True)  # hay tipos de 58 letras
    nota = models.TextField("Nota de la CAR", blank=True)

    class Meta:
        verbose_name = "veda por CAR (propuesta)"
        verbose_name_plural = "vedas por CAR (propuesta)"
        ordering = ["corporation__nomenclature", "fragmento"]
        constraints = [
            models.UniqueConstraint(fields=["corporation", "fragmento"], name="veda_car_unica"),
        ]

    def __str__(self) -> str:
        return f"{self.corporation} · {self.fragmento}"
