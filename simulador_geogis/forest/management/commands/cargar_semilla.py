"""Llena el GeoGIS simulado con la exportación de las especies del GeoGIS real.

Uso:  python manage.py cargar_semilla            (borra lo que haya y vuelve a cargar)
      python manage.py cargar_semilla --csv otra_exportacion.csv
"""
import csv
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction

from forest.models import FamilySpecie, Specie

CSV_POR_DEFECTO = settings.BASE_DIR.parent / "semilla" / "geogis_actual_225.csv"

# Columna del CSV exportado -> campo del modelo.
COLUMNAS = {
    "nombre": "scientific",
    "comun": "common",
    "div": "division",
    "clase": "clase",
    "orden": "order",
    "genero": "gender",
    "cites": "cites",
    "uicn": "uicn",
    "mads": "mads",
    "uso": "uso",
    "dist": "distribution",
}
COLUMNA_FAMILIA = "fam"


def leer_filas(ruta: Path) -> list[dict[str, str]]:
    with open(ruta, newline="", encoding="utf-8-sig") as f:
        filas = list(csv.DictReader(f))
    faltan = (set(COLUMNAS) | {COLUMNA_FAMILIA}) - set(filas[0] if filas else {})
    if faltan:
        raise CommandError(f"Al CSV le faltan columnas: {', '.join(sorted(faltan))}")
    return filas


class Command(BaseCommand):
    help = "Carga en el simulado las especies y familias de la exportación de GeoGIS."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--csv", type=Path, default=CSV_POR_DEFECTO)

    def handle(self, *args: object, **opciones: object) -> None:
        ruta = opciones["csv"]
        if not isinstance(ruta, Path) or not ruta.exists():
            raise CommandError(f"No encuentro el archivo {ruta}")
        filas = leer_filas(ruta)
        with transaction.atomic():
            Specie.objects.all().delete()
            FamilySpecie.objects.all().delete()
            familias = {
                nombre: FamilySpecie.objects.create(name=nombre)
                for nombre in sorted({f[COLUMNA_FAMILIA].strip() for f in filas})
            }
            Specie.objects.bulk_create(
                Specie(
                    family=familias[f[COLUMNA_FAMILIA].strip()],
                    **{campo: f[col].strip() for col, campo in COLUMNAS.items()},
                )
                for f in filas
            )
        self.stdout.write(self.style.SUCCESS(
            f"Listo: {len(filas)} especies y {len(familias)} familias cargadas desde {ruta.name}"
        ))
