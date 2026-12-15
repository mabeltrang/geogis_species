"""Lectura de lo que hoy tiene GeoGIS (exportación CSV) y de los sinónimos."""
import csv
from pathlib import Path

from especies import config
from especies.archivos import leer_csv
from reglas.nombres import norm_especie

# Columna de la exportación -> campo de la API de GeoGIS.
COLUMNAS_EXPORT = {
    "nombre": "scientific", "comun": "common", "div": "division", "clase": "clase",
    "orden": "order", "genero": "gender", "cites": "cites", "uicn": "uicn", "mads": "mads",
    "uso": "uso", "dist": "distribution", "fam": "family",
}
CAMPOS = list(COLUMNAS_EXPORT.values()) + ["veda"]


def leer_export(ruta: Path = config.GEOGIS_ACTUAL_CSV) -> list[dict[str, str]]:
    """Especies de GeoGIS con los nombres de campo de la API (family = nombre)."""
    return [{campo: fila.get(col, "") for col, campo in COLUMNAS_EXPORT.items()} | {"veda": ""}
            for fila in leer_csv(ruta)]


def leer_sinonimos(ruta: Path = config.SINONIMOS_CSV) -> dict[str, str]:
    """{alias normalizado: nombre en GeoGIS}."""
    if not ruta.exists():
        return {}
    return {norm_especie(f["alias"]): f["nombre_geogis"] for f in leer_csv(ruta)}


def alias_por_especie(ruta: Path = config.SINONIMOS_CSV) -> dict[str, list[str]]:
    """{nombre GeoGIS normalizado: [alias normalizados]}."""
    out: dict[str, list[str]] = {}
    for alias, nombre in leer_sinonimos(ruta).items():
        out.setdefault(norm_especie(nombre), []).append(alias)
    return out


def anotar_sinonimo(alias: str, nombre: str, ruta: Path = config.SINONIMOS_CSV) -> None:
    with open(ruta, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([alias, nombre])
