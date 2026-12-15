"""Cambios de amenaza (UICN, MADS, CITES) para las especies que ya están en
GeoGIS. Misma lógica que `sincronizar_geogis.py corregir --csv-completo`:

- Un campo cambia cuando la fuente trae un dato explícito distinto.
- MADS y CITES también cambian por ausencia (no nombrada = No aplica), salvo en
  nombres dudosos (posibles erratas o duplicados, sin alias que los resuelva).
- UICN nunca cambia por ausencia (el listado tiene huecos).
- Los nombres "Genero sp" no se tocan.
"""
import difflib
from dataclasses import dataclass

from especies.amenaza import evaluar
from especies.etiquetas import (
    Codigo, apendice_de, codigo_de, etiqueta_amenaza, texto_cites,
)
from especies.fuentes import Indices
from reglas.nombres import norm_especie

CAMPO_UICN, CAMPO_MADS, CAMPO_CITES = "UICN", "MADS", "CITES"
CAMPO_API = {CAMPO_UICN: "uicn", CAMPO_MADS: "mads", CAMPO_CITES: "cites"}
SIMILITUD_DUDOSA = 0.9
VECINOS = 3


@dataclass(frozen=True)
class Cambio:
    especie: str
    campo: str
    antes: str
    despues: str


def es_solo_genero(nombre: str) -> bool:
    partes = nombre.split()
    return len(partes) < 2 or partes[1].lower().startswith("sp")


def nombres_dudosos(especies: list[dict[str, str]]) -> set[str]:
    """Género escrito distinto al del nombre, o nombre casi igual a otro."""
    dudosos = {e["scientific"] for e in especies
               if e["scientific"].split()[0].lower() != (e.get("gender") or "").lower()}
    nombres = sorted(e["scientific"] for e in especies)
    for i, a in enumerate(nombres):
        for b in nombres[i + 1:i + 1 + VECINOS]:
            if a.split()[0] == b.split()[0] and difflib.SequenceMatcher(None, a, b).ratio() > SIMILITUD_DUDOSA:
                dudosos.update((a, b))
    return dudosos


def cambios_amenaza(
    especies: list[dict[str, str]], ind: Indices, alias: dict[str, list[str]]
) -> list[Cambio]:
    dudosos = {d for d in nombres_dudosos(especies) if norm_especie(d) not in alias}
    cambios: list[Cambio] = []
    for e in especies:
        nombre = e["scientific"]
        if es_solo_genero(nombre):
            continue
        a = evaluar(nombre, ind, alias.get(norm_especie(nombre), []))
        propios: dict[str, Cambio] = {}
        if a.uicn and a.uicn != codigo_de(e["uicn"]):
            propios[CAMPO_UICN] = Cambio(nombre, CAMPO_UICN, e["uicn"], etiqueta_amenaza(a.uicn))
        if a.mads and a.mads != codigo_de(e["mads"]):
            propios[CAMPO_MADS] = Cambio(nombre, CAMPO_MADS, e["mads"], etiqueta_amenaza(a.mads))
        if a.cites and a.cites != apendice_de(e["cites"]):
            propios[CAMPO_CITES] = Cambio(nombre, CAMPO_CITES, e["cites"], texto_cites(a.cites))
        if nombre not in dudosos:
            if a.mads is None and CAMPO_MADS not in propios and codigo_de(e["mads"]) != Codigo.NA:
                propios[CAMPO_MADS] = Cambio(nombre, CAMPO_MADS, e["mads"], etiqueta_amenaza(Codigo.NA))
            if a.cites is None and CAMPO_CITES not in propios and apendice_de(e["cites"]):
                propios[CAMPO_CITES] = Cambio(nombre, CAMPO_CITES, e["cites"], texto_cites(None))
        cambios.extend(propios[c] for c in (CAMPO_UICN, CAMPO_MADS, CAMPO_CITES) if c in propios)
    return cambios
