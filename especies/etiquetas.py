"""Textos EXACTOS de los desplegables de GeoGIS y conversión desde códigos."""
import re
from enum import StrEnum


class Codigo(StrEnum):
    """Categorías de amenaza (UICN y MADS comparten lista en GeoGIS)."""

    CR = "CR"
    EN = "EN"
    VU = "VU"
    NT = "NT"
    LC = "LC"
    DD = "DD"
    NE = "NE"
    NA = "NA"


ETIQUETA_AMENAZA: dict[str, str] = {
    Codigo.CR: "Peligro crítico (CR)",
    Codigo.EN: "Peligro (EN)",
    Codigo.VU: "Vulnerable (VU)",
    Codigo.NT: "Casi amenazado (NT)",
    Codigo.LC: "Preocupación menor (LC)",
    Codigo.DD: "Datos insuficientes (DD)",
    Codigo.NE: "No evaluado (NE)",
    Codigo.NA: "No aplica (NA)",
}

CITES_NO_APLICA = "No aplica"
USOS = ["Actividades productivas", "Uso cultural", "Otro", "Subsistencia", "Cultivo"]
DISTRIBUCIONES = ["Cosmopolita", "Casi endémica", "Restringida", "Endémica"]

_RE_CODIGO = re.compile(r"\((\w+)\)\s*$")
_RE_APENDICE = re.compile(r"\b(I{1,3})\b\s*$")


def codigo_de(etiqueta: str) -> str:
    """'Vulnerable (VU)' -> 'VU'; '' si no tiene código."""
    m = _RE_CODIGO.search(etiqueta or "")
    return m.group(1) if m else ""


def etiqueta_amenaza(codigo: str | None) -> str:
    return ETIQUETA_AMENAZA.get(codigo or "", "")


def apendice_de(texto: str) -> str | None:
    """'Apéndice II' -> 'II'; 'No aplica' -> None."""
    m = _RE_APENDICE.search(texto or "")
    return m.group(1) if m else None


def texto_cites(apendice: str | None) -> str:
    return f"Apéndice {apendice}" if apendice else CITES_NO_APLICA
