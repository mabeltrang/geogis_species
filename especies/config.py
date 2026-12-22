"""Rutas y configuración, en un solo lugar."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

DATA = RAIZ / "data"
FUENTES = DATA / "fuentes"
VEDAS = DATA / "vedas"
MANUAL = DATA / "manual"

MADS_CSV = FUENTES / "especies_amenazadas_co.csv"
UICN_CSV = FUENTES / "Listado_UICN.csv"
CITES_CSV = FUENTES / "Listado_CITES.csv"
ZONA_VIDA_CSV = FUENTES / "especies_por_zona_vida.csv"
GEOGIS_ACTUAL_CSV = RAIZ / "semilla" / "geogis_actual_225.csv"
CAMBIOS_ESPERADOS_CSV = RAIZ / "semilla" / "cambios_mads_cites_57.csv"

SINONIMOS_CSV = DATA / "sinonimos.csv"
VEDAS_NACIONALES_CSV = VEDAS / "vedas_nacionales.csv"
VEDAS_REGIONALES_CSV = VEDAS / "vedas_regionales.csv"
CORPORACIONES_CSV = VEDAS / "corporaciones.csv"
TAXONOMIA_GBIF_CSV = DATA / "taxonomia_gbif.csv"
MANUAL_CSV = MANUAL / "manual.csv"
FAMILIAS_EXCLUIDAS_CSV = MANUAL / "familias_excluidas.csv"
MAESTRA_CSV = DATA / "maestra.csv"
GENEROS_COLOMBIA_CSV = DATA / "generos_colombia.csv"
USO_DISTRIBUCION_CSV = DATA / "uso_distribucion.csv"

PUBLICADO = RAIZ / "publicado"
ESPECIES_PUBLICADO_CSV = PUBLICADO / "especies_geogis.csv"
VEDAS_PUBLICADO_CSV = PUBLICADO / "vedas_geogis.csv"
FAMILIAS_PUBLICADO_CSV = PUBLICADO / "familias_geogis.csv"
CORPORACIONES_PUBLICADO_CSV = PUBLICADO / "corporaciones_geogis.csv"
VEDAS_CAR_PUBLICADO_CSV = PUBLICADO / "vedas_car_geogis.csv"

SALIDAS = RAIZ / "salidas"

GBIF_BASE = os.environ.get("GBIF_BASE", "https://api.gbif.org/v1").rstrip("/")
