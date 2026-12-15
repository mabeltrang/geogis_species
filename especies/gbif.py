"""Taxonomía desde la API pública de GBIF (sin clave), con caché en
data/taxonomia_gbif.csv para no volver a consultar lo ya consultado.

Solo se completa automáticamente lo que GBIF reconoce con matchType EXACT; lo
demás queda en la caché para revisión.
"""
import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from especies import config
from especies.archivos import escribir_csv, leer_csv

log = logging.getLogger(__name__)

MATCH_EXACTO = "EXACT"
REINO = "Plantae"
TIMEOUT_S = 20
REINTENTOS = 2
HILOS = 4
USER_AGENT = "geogis-especies/1.0 (consulta de taxonomia)"


@dataclass(frozen=True)
class Taxon:
    nombre_buscado: str
    match_type: str = ""
    status: str = ""
    confidence: str = ""
    nombre_gbif: str = ""
    nombre_aceptado: str = ""
    phylum: str = ""
    clase: str = ""
    order: str = ""
    family: str = ""
    genus: str = ""
    error: str = ""

    @property
    def exacto(self) -> bool:
        return self.match_type == MATCH_EXACTO and bool(self.nombre_aceptado)

    @property
    def es_sinonimo(self) -> bool:
        return self.exacto and self.nombre_aceptado != self.nombre_gbif


COLUMNAS = [f.name for f in fields(Taxon)]


def _get(ruta: str) -> dict[str, object] | None:
    req = urllib.request.Request(f"{config.GBIF_BASE}{ruta}", headers={"User-Agent": USER_AGENT})
    for intento in range(REINTENTOS + 1):
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                return json.loads(r.read())
        except (urllib.error.URLError, TimeoutError) as e:
            if intento == REINTENTOS:
                log.warning("GBIF no respondió (%s): %s", ruta, e)
    return None


def consultar_uno(nombre: str) -> Taxon:
    q = urllib.parse.urlencode({"name": nombre, "kingdom": REINO})
    m = _get(f"/species/match?{q}")
    if m is None:
        return Taxon(nombre, error="sin respuesta")
    base = {
        "match_type": str(m.get("matchType", "")), "status": str(m.get("status", "")),
        "confidence": str(m.get("confidence", "")), "nombre_gbif": str(m.get("canonicalName", "")),
    }
    aceptado = m
    if m.get("acceptedUsageKey"):  # el nombre buscado es sinónimo
        aceptado = _get(f"/species/{m['acceptedUsageKey']}") or {}
    return Taxon(
        nombre, **base,
        nombre_aceptado=str(aceptado.get("canonicalName", "")) if base["match_type"] == MATCH_EXACTO else "",
        phylum=str(aceptado.get("phylum", "")), clase=str(aceptado.get("class", "")),
        order=str(aceptado.get("order", "")), family=str(aceptado.get("family", "")),
        genus=str(aceptado.get("genus", "")),
    )


def leer_cache(ruta: Path = config.TAXONOMIA_GBIF_CSV) -> dict[str, Taxon]:
    if not ruta.exists():
        return {}
    return {f["nombre_buscado"]: Taxon(**{c: f.get(c, "") for c in COLUMNAS}) for f in leer_csv(ruta)}


def completar_cache(nombres: list[str], ruta: Path = config.TAXONOMIA_GBIF_CSV) -> tuple[int, int]:
    """Consulta en GBIF los nombres que no están en la caché (o que fallaron)."""
    cache = leer_cache(ruta)
    pendientes = sorted({n for n in nombres if n not in cache or cache[n].error})
    with ThreadPoolExecutor(max_workers=HILOS) as pool:
        for taxon in pool.map(consultar_uno, pendientes):
            cache[taxon.nombre_buscado] = taxon
    escribir_csv(ruta, COLUMNAS, (asdict(t) for t in sorted(cache.values(), key=lambda t: t.nombre_buscado)))
    fallidos = sum(1 for n in pendientes if cache[n].error)
    return len(pendientes), fallidos
