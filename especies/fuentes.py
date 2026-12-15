"""Índices de amenaza construidos desde los CSV oficiales (data/fuentes/).

Reescritura independiente de core/inventario.py::_cargar_indices() del repo de
compensación (sin pandas, streamlit ni earthengine), con el arreglo de CITES de
sincronizar_geogis.py: si la especie tiene fila propia en CITES (aunque diga NC),
esa fila manda sobre la del género.
"""
import csv
from dataclasses import dataclass, field
from pathlib import Path

from especies import config
from reglas.generos_cites_excluidos import genero_cites_aplica_colombia
from reglas.nombres import norm_especie

UICN_MAPA = {
    "critically endangered": "CR",
    "endangered": "EN",
    "vulnerable": "VU",
    "near threatened": "NT",
    "lower risk/near threatened": "NT",
    "lower risk/conservation dependent": "LC",
    "lower risk/least concern": "LC",
    "least concern": "LC",
    "data deficient": "DD",
    "extinct in the wild": "EW",
    "extinct": "EX",
}
ORDEN_MADS = {"CR": 6, "EN": 5, "VU": 4, "NT": 3, "LC": 2, "DD": 1}
ORDEN_CITES = {"I": 0, "II": 1, "III": 2}
RANGOS_ESPECIE = ("SPECIES", "SUBSPECIES")
RANGO_GENERO = "GENUS"
NO_LISTADA = "NC"


@dataclass
class Indices:
    mads: dict[str, str] = field(default_factory=dict)          # nombre -> CR/EN/VU
    mads_genero: dict[str, str] = field(default_factory=dict)   # género -> peor categoría
    cites: dict[str, str] = field(default_factory=dict)         # nombre -> I/II/III
    cites_genero: dict[str, str] = field(default_factory=dict)  # género -> I/II/III
    cites_con_fila: set[str] = field(default_factory=set)       # especies con fila propia (incluso NC)
    cites_genero_mixto: set[str] = field(default_factory=set)   # géneros tipo "II/NC"
    uicn: dict[str, str] = field(default_factory=dict)          # binomio -> código


def _leer(ruta: Path) -> list[dict[str, str]]:
    with open(ruta, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _cargar_mads(ind: Indices, ruta: Path) -> None:
    filas = _leer(ruta)
    columnas = {norm_especie(c): c for c in filas[0]} if filas else {}
    col_nombre = columnas["nombre cientifico"]
    col_cat = columnas["categoria de amenaza"]
    for fila in filas:
        nombre, cat = norm_especie(fila[col_nombre]), fila[col_cat].strip()
        if not (nombre and cat):
            continue
        ind.mads[nombre] = cat
        gen = nombre.split()[0]
        if ORDEN_MADS.get(cat, 0) > ORDEN_MADS.get(ind.mads_genero.get(gen, "LC"), 0):
            ind.mads_genero[gen] = cat


def _apendice_mas_restrictivo(listado: str) -> str | None:
    partes = [p.strip() for p in listado.replace(NO_LISTADA, "").split("/") if p.strip() in ORDEN_CITES]
    return min(partes, key=ORDEN_CITES.__getitem__) if partes else None


def _cargar_cites(ind: Indices, ruta: Path) -> None:
    for fila in _leer(ruta):
        rango = (fila.get("RankName") or "").strip().upper()
        genero = norm_especie(fila.get("Genus") or "")
        especie = norm_especie(fila.get("Species") or "")
        listado = (fila.get("CurrentListing") or "").strip()
        ap = _apendice_mas_restrictivo(listado)
        if rango in RANGOS_ESPECIE and genero and especie:
            nombre = f"{genero} {especie}"
            ind.cites_con_fila.add(nombre)
            if ap and (nombre not in ind.cites or ORDEN_CITES[ap] < ORDEN_CITES[ind.cites[nombre]]):
                ind.cites[nombre] = ap
        elif rango == RANGO_GENERO and genero:
            if NO_LISTADA in listado:
                ind.cites_genero_mixto.add(genero)
            if not ap or not genero_cites_aplica_colombia(genero):
                continue
            actual = ind.cites_genero.get(genero)
            if actual is None or ORDEN_CITES[ap] < ORDEN_CITES[actual]:
                ind.cites_genero[genero] = ap


def _cargar_uicn(ind: Indices, ruta: Path) -> None:
    for fila in _leer(ruta):
        nombre = (fila.get("scientificName") or "").strip()
        cat = UICN_MAPA.get(norm_especie(fila.get("redlistCategory") or ""))
        if nombre and cat:
            ind.uicn[" ".join(norm_especie(nombre).split()[:2])] = cat  # el último gana


def cargar_indices(
    mads: Path = config.MADS_CSV, cites: Path = config.CITES_CSV, uicn: Path = config.UICN_CSV
) -> Indices:
    ind = Indices()
    _cargar_mads(ind, mads)
    _cargar_cites(ind, cites)
    _cargar_uicn(ind, uicn)
    return ind


def especies_mads(ruta: Path = config.MADS_CSV) -> list[dict[str, str]]:
    """Filas del listado MADS con nombres de columna normalizados."""
    return [{norm_especie(k): (v or "").strip() for k, v in fila.items()} for fila in _leer(ruta)]
