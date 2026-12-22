"""Géneros cuyos nombres indeterminados ("Genero sp") heredan amenaza o veda.

Regla (decisión de Miguel, 2026-12-22):

- Un "Genero sp" toma la categoría MADS **más grave** del género solo si **todas** las
  especies nativas del género en Colombia están amenazadas (VU, EN o CR en el listado MADS).
  Sea cual sea la especie, está amenazada.
- Si todas las especies nativas del género están en veda nacional (la veda nombra al género,
  como Cyathea, o a cada especie, como Retrophyllum rospigliosii), el "Genero sp" lleva esa
  veda. Cuando la veda nombra al género la pone la regla de vedas de siempre; si nombra a la
  especie, la columna `veda_de` dice de cuál especie se toma.
- CITES: el "Genero sp" hereda el listado del género; si el género no está listado pero
  todas sus especies nativas comparten apéndice (Swietenia: solo S. macrophylla, II), ese.
- Si solo algunas especies están amenazadas o en veda, el "Genero sp" queda en No aplica y
  GeoGIS avisa, al armar la geodatabase, que hay que identificar el individuo a especie.

"Especies nativas de Colombia" = Catálogo de Plantas y Líquenes de Colombia (Universidad
Nacional, publicado en GBIF), sin las del Listado de especies de plantas exóticas y
trasplantadas de Colombia (Instituto Humboldt) ni las de reglas/especies_no_nativas.py.

`python -m especies generos` consulta GBIF (necesita internet) y escribe
data/generos_colombia.csv. El resto del repo solo lee ese archivo, así que se puede revisar
y corregir a mano (columna `hereda`).
"""
import urllib.parse
from functools import lru_cache

from especies import config
from especies.archivos import escribir_csv, leer_csv
from especies.fuentes import Indices
from especies.gbif import _get
from especies.vedas import Vedas, veda_nacional
from reglas.especies_no_nativas import es_no_apta_colombia
from reglas.nombres import norm_especie

CATALOGO_COLOMBIA = "5c0b1470-8884-4914-ae76-70a7c81d6d08"  # Catálogo de Plantas y Líquenes de Colombia (UNAL)
EXOTICAS_COLOMBIA = "dc7695df-3c05-41ca-bde1-f2fd1ef73ead"  # Exóticas y trasplantadas de Colombia (Humboldt)
AMENAZADAS = {"VU": 1, "EN": 2, "CR": 3}
SI = "si"

COLUMNAS = [
    "genero", "familia", "especies_colombia", "amenazadas_mads", "peor_mads",
    "todas_amenazadas", "veda_nacional_genero", "todas_en_veda", "veda_de", "cites_todas", "hereda", "especies",
]


# ───────────────────────── consulta (GBIF) ─────────────────────────
def _especies(dataset: str, q: str | None = None) -> list[dict]:
    """Todas las especies de un checklist de GBIF (paginado), opcionalmente filtradas por texto."""
    salida, desde = [], 0
    while True:
        p = {"datasetKey": dataset, "rank": "SPECIES", "limit": 1000, "offset": desde}
        if q:
            p["q"] = q
        datos = _get("/species/search?" + urllib.parse.urlencode(p))
        if not datos:
            raise RuntimeError(f"GBIF no respondió al consultar {q or dataset}")
        salida += datos["results"]
        desde += len(datos["results"])
        if datos.get("endOfRecords") or not datos["results"]:
            return salida


def generos_a_revisar(ind: Indices, vedas: Vedas) -> list[str]:
    """Los géneros con alguna especie amenazada (MADS) o con una veda nacional."""
    generos = {nombre.split()[0] for nombre in ind.mads}
    generos |= {norm_especie(v["fragmento"]).split()[0] for v in vedas.nacionales if v["fragmento"]}
    return sorted(generos)


def calcular(ind: Indices, vedas: Vedas) -> list[dict[str, object]]:
    exoticas = {norm_especie(r.get("canonicalName", "")) for r in _especies(EXOTICAS_COLOMBIA)}
    filas = []
    for genero in generos_a_revisar(ind, vedas):
        registros = [
            r for r in _especies(CATALOGO_COLOMBIA, genero)
            if norm_especie(r.get("genus", "")) == genero and len((r.get("canonicalName") or "").split()) == 2
        ]
        nativas = sorted({
            norm_especie(r["canonicalName"]) for r in registros
            if norm_especie(r["canonicalName"]) not in exoticas and not es_no_apta_colombia(r["canonicalName"])
        })
        if nativas:
            familia = next((r.get("family", "") for r in registros if r.get("family")), "")
            filas.append(clasificar(genero, familia, nativas, ind, vedas))
    return filas


def clasificar(genero: str, familia: str, nativas: list[str], ind: Indices, vedas: Vedas) -> dict[str, object]:
    """La fila de un género a partir de sus especies nativas de Colombia (sin internet)."""
    from especies.amenaza import cites_de  # amenaza lee este módulo: import tardío

    genero = norm_especie(genero)
    categorias = {sp: ind.mads.get(sp, "") for sp in nativas}
    amenazadas = [c for c in categorias.values() if c in AMENAZADAS]
    todas = len(amenazadas) == len(nativas)
    veda_genero = any(norm_especie(v["fragmento"]) == genero for v in vedas.nacionales if v["fragmento"])
    # La veda ya alcanza al "Genero sp" por sí sola (nombra al género o a la familia)
    alcanza_sp = veda_nacional(f"{genero} sp", "", familia, vedas) is not None
    en_veda = [sp for sp in nativas if veda_nacional(sp, "", familia, vedas)]
    todas_en_veda = len(en_veda) == len(nativas)
    apendices = {cites_de(sp, ind) for sp in nativas}
    return {
        "genero": genero.capitalize(),
        "familia": familia,
        "especies_colombia": len(nativas),
        "amenazadas_mads": len(amenazadas),
        "peor_mads": max(amenazadas, key=AMENAZADAS.__getitem__) if todas else "",
        "todas_amenazadas": SI if todas else "",
        "veda_nacional_genero": SI if veda_genero else "",
        "todas_en_veda": SI if todas_en_veda else "",
        # La veda nombra a la especie, no al género: el "Genero sp" la toma de esta
        "veda_de": en_veda[0].capitalize() if todas_en_veda and not alcanza_sp else "",
        "cites_todas": (next(iter(apendices)) or "") if len(apendices) == 1 else "",
        "hereda": SI if todas or todas_en_veda else "",
        "especies": "; ".join(f"{sp.capitalize()} {c or '-'}" for sp, c in categorias.items()),
    }


def guardar(filas: list[dict[str, object]]) -> int:
    heredables.cache_clear()
    return escribir_csv(config.GENEROS_COLOMBIA_CSV, COLUMNAS, filas)


# ───────────────────────── lectura (sin internet) ─────────────────────────
@lru_cache(maxsize=1)
def heredables() -> dict[str, dict[str, str]]:
    """Género normalizado -> su fila, para los que heredan (columna `hereda` = si)."""
    if not config.GENEROS_COLOMBIA_CSV.exists():
        return {}
    return {norm_especie(f["genero"]): f for f in leer_csv(config.GENEROS_COLOMBIA_CSV) if f.get("hereda") == SI}


def distribucion_global(nombre: str) -> str:
    """La "Distribución global" del Catálogo de Plantas y Líquenes de Colombia ("O Venezuela a
    N Perú", "Colombia"), o vacío si no tiene la especie."""
    datos = _get("/species/search?" + urllib.parse.urlencode(
        {"datasetKey": CATALOGO_COLOMBIA, "q": nombre, "rank": "SPECIES", "limit": 20})) or {}
    hallada = next((r for r in datos.get("results", [])
                    if norm_especie(r.get("canonicalName") or "") == norm_especie(nombre)), None)
    if not hallada:
        return ""
    descripciones = _get(f"/species/{hallada['key']}/descriptions") or {}
    return next((d.get("description", "") for d in descripciones.get("results", [])
                 if d.get("type") == "Distribución global"), "")
