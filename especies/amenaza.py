"""Reglas de amenaza (sección 6 del prompt del proyecto), sobre los índices de
especies/fuentes.py. Devuelve códigos; la conversión a textos de GeoGIS está en
especies/etiquetas.py.

- MADS: el listado solo trae CR/EN/VU. Si la especie no aparece -> No aplica (NA).
- CITES: la fila de la especie manda sobre la del género, aunque diga NC. Si el
  género tiene listados mixtos (II/NC) no se hereda a las demás especies.
- UICN: si la especie no aparece, no hay dato (no se pone NE por ausencia).
- Nombres solo de género ("Genero sp"): UICN NA y MADS NA, salvo género de alta
  amenaza (reglas/generos_alta_amenaza.py); CITES hereda el listado del género.
"""
from dataclasses import dataclass

from especies.etiquetas import ETIQUETA_AMENAZA, Codigo
from especies.fuentes import Indices
from reglas.generos_alta_amenaza import es_genero_alta_amenaza
from reglas.nombres import es_indeterminado, norm_especie

NOTA_SIN_UICN = "UICN: no está en el listado"
NOTA_CITES_MIXTO = "CITES: el género tiene listados mixtos (II/NC), no se heredó"
NOTA_INDETERMINADO = "nombre indeterminado (solo género)"


@dataclass(frozen=True)
class Amenaza:
    uicn: str | None    # código; None = el listado UICN no la nombra
    mads: str | None    # código; None = el listado MADS no la nombra (-> NA)
    cites: str | None   # "I", "II", "III"; None = sin listado (-> No aplica)
    indeterminada: bool
    notas: tuple[str, ...]

    @property
    def mads_final(self) -> str:
        return self.mads or Codigo.NA


def binomio(nombre_norm: str) -> str:
    return " ".join(nombre_norm.split()[:2])


def cites_de(nombre_norm: str, ind: Indices) -> str | None:
    """Apéndice de un nombre normalizado: la fila de la especie manda; solo si
    no tiene fila se hereda el del género (y nunca de un género mixto)."""
    if nombre_norm in ind.cites_con_fila:
        return ind.cites.get(nombre_norm)
    genero = nombre_norm.split()[0] if nombre_norm else ""
    if genero in ind.cites_genero_mixto:
        return None
    return ind.cites_genero.get(genero)


def _primero(valores: list[str | None]) -> str | None:
    return next((v for v in valores if v is not None), None)


def evaluar(nombre: str, ind: Indices, alias: list[str] | None = None) -> Amenaza:
    """Amenaza de una especie buscándola por su nombre y por sus alias."""
    n = norm_especie(nombre)
    genero = n.split()[0] if n else ""
    if es_indeterminado(n):
        mads = Codigo.NA.value
        if es_genero_alta_amenaza(genero) and ind.mads_genero.get(genero, Codigo.LC) != Codigo.LC:
            mads = ind.mads_genero[genero]
        return Amenaza(Codigo.NA.value, mads, ind.cites_genero.get(genero), True, (NOTA_INDETERMINADO,))

    candidatos = [n] + [norm_especie(a) for a in alias or []]
    uicn = _primero([u if u in ETIQUETA_AMENAZA else None
                     for u in (ind.uicn.get(binomio(c)) for c in candidatos)])
    mads = _primero([ind.mads.get(c) for c in candidatos])
    cites = _primero([cites_de(c, ind) for c in candidatos])
    notas = []
    if uicn is None:
        notas.append(NOTA_SIN_UICN)
    if n not in ind.cites_con_fila and genero in ind.cites_genero_mixto:
        notas.append(NOTA_CITES_MIXTO)
    return Amenaza(uicn, mads, cites, False, tuple(notas))
