"""Vedas nacionales y por CAR, en CSV (data/vedas/), no en código.

Los CSV se generaron una vez desde config/vedas.py del repo de compensación con
`python -m especies vedas-desde-compensacion <ruta>`. Desde ahí, la fuente de
verdad son los CSV: se editan en Excel.

Coincidencia (igual que consultar_veda() de la app de compensación): un
fragmento coincide si aparece en el texto "nombre científico + nombre común"
normalizado. Diferencias, a propósito: aquí también se mira la familia (para
que "cyatheaceae" u "orchidaceae" funcionen) y el fragmento debe empezar en
una palabra (así "aniba" no coincide dentro de otra palabra). La familia tiene
que ser el fragmento entero: "rhizophora" (los mangles) no alcanza a toda la
familia Rhizophoraceae, donde también está Cassipourea, que no es mangle.
"""
import importlib.util
import re
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from especies import config
from especies.archivos import escribir_csv, leer_csv
from reglas.nombres import norm_especie

COLS_NACIONALES = ["nombre_comun", "fragmento", "norma", "entidad", "nota"]
COLS_REGIONALES = [
    "car", "tipo", "solo_nacional", "norma_car", "nota_car", "nombre_comun", "fragmento", "norma",
]

# Palabra de la norma -> entidad que establece la veda.
ENTIDADES = [("INDERENA", "INDERENA"), ("MADS", "MADS"), ("MAVDT", "MADS"), ("MMA", "MADS"),
             ("LEY", "Congreso de la República")]


@dataclass(frozen=True)
class VedaNacional:
    nombre_comun: str
    norma: str
    entidad: str
    nota: str


@dataclass(frozen=True)
class VedaRegional:
    car: str
    norma: str
    tipo: str


@dataclass(frozen=True)
class Vedas:
    nacionales: list[dict[str, str]]
    regionales: list[dict[str, str]]


class Alcance(StrEnum):
    """A qué se refiere un fragmento de veda."""

    ESPECIE = "especie"
    GENERO = "genero"
    FAMILIA = "familia"
    OTRO = "otro"  # nombre antiguo, mal escrito o nombre común


SUFIJO_FAMILIA = "aceae"


def alcance(fragmento: str, generos: set[str]) -> Alcance:
    partes = norm_especie(fragmento).split()
    if len(partes) == 1 and partes[0].endswith(SUFIJO_FAMILIA):
        return Alcance.FAMILIA
    if partes and partes[0] in generos:
        return Alcance.ESPECIE if len(partes) >= 2 else Alcance.GENERO
    return Alcance.OTRO


def _entidad(norma: str) -> str:
    n = norma.upper()
    return next((ent for clave, ent in ENTIDADES if clave in n), "")


def extraer_de_compensacion(vedas_py: Path) -> tuple[int, int]:
    """Lee config/vedas.py (solo usa la biblioteca estándar) y escribe los dos CSV."""
    spec = importlib.util.spec_from_file_location("vedas_compensacion", vedas_py)
    if spec is None or spec.loader is None:
        raise FileNotFoundError(f"No pude abrir {vedas_py}")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)

    nacionales = [
        {"nombre_comun": v["nombre_comun"], "fragmento": frag, "norma": v["norma"],
         "entidad": _entidad(v["norma"]), "nota": v.get("nota", "")}
        for v in modulo.VEDAS_NACIONALES for frag in v["sci_fragmentos"]
    ]
    regionales = []
    for car, reg in modulo.VEDAS_REGIONALES.items():
        base = {"car": car, "tipo": reg.get("tipo", ""),
                "solo_nacional": "si" if reg.get("solo_nacional") else "",
                "norma_car": reg.get("norma", ""), "nota_car": reg.get("nota", "")}
        spp = reg.get("spp") or []
        if not spp:
            regionales.append({**base, "nombre_comun": "", "fragmento": "", "norma": ""})
        for sp in spp:
            for frag in sp["sci_fragmentos"]:
                regionales.append({**base, "nombre_comun": sp["nombre_comun"], "fragmento": frag,
                                   "norma": sp.get("norma", reg.get("norma", ""))})
    return (escribir_csv(config.VEDAS_NACIONALES_CSV, COLS_NACIONALES, nacionales),
            escribir_csv(config.VEDAS_REGIONALES_CSV, COLS_REGIONALES, regionales))


def cargar() -> Vedas:
    return Vedas(nacionales=leer_csv(config.VEDAS_NACIONALES_CSV),
                 regionales=leer_csv(config.VEDAS_REGIONALES_CSV))


def _coincide(fragmento: str, texto: tuple[str, str]) -> bool:
    frag = norm_especie(fragmento)
    nombres, familia = texto
    return bool(frag) and (frag == familia or re.search(rf"(^|\s){re.escape(frag)}", nombres) is not None)


def _texto(scientific: str, common: str, family: str) -> tuple[str, str]:
    """("nombre científico + nombre común", familia), normalizados."""
    return " ".join(norm_especie(x) for x in (scientific, common) if x), norm_especie(family or "")


def veda_nacional(scientific: str, common: str, family: str, vedas: Vedas) -> VedaNacional | None:
    texto = _texto(scientific, common, family)
    for v in vedas.nacionales:
        if _coincide(v["fragmento"], texto):
            return VedaNacional(v["nombre_comun"], v["norma"], v["entidad"], v["nota"])
    return None


def vedas_regionales(scientific: str, common: str, family: str, vedas: Vedas) -> list[VedaRegional]:
    """CAR con veda propia sobre la especie (una por CAR). Las CAR marcadas
    'solo_nacional' no se listan: en ellas aplica la veda nacional."""
    texto = _texto(scientific, common, family)
    encontradas: dict[str, VedaRegional] = {}
    for v in vedas.regionales:
        if v["car"] in encontradas or v["solo_nacional"] or not v["fragmento"]:
            continue
        if _coincide(v["fragmento"], texto):
            encontradas[v["car"]] = VedaRegional(v["car"], v["norma"] or v["norma_car"], v["tipo"])
    return list(encontradas.values())
