"""Reglas de amenaza (sección 6) con índices armados a mano: no dependen de los CSV."""
from especies.amenaza import NOTA_SIN_UICN, cites_de, evaluar
from especies.cambios import cambios_amenaza
from especies.fuentes import Indices
from especies.vedas import Alcance, alcance


def _indices() -> Indices:
    return Indices(
        mads={"cedrela odorata": "VU", "quercus humboldtii": "VU"},
        mads_genero={"cedrela": "VU", "quercus": "VU"},
        cites={"cedrela odorata": "II"},
        cites_genero={"pterocarpus": "II", "cedrela": "II"},
        cites_con_fila={"cedrela odorata", "pterocarpus officinalis"},
        cites_genero_mixto={"dalbergia"},
        uicn={"cedrela odorata": "VU", "tectona grandis": "EN"},
    )


def test_mads_no_nombrada_queda_sin_dato_y_final_na() -> None:
    a = evaluar("Tectona grandis", _indices())
    assert a.mads is None and a.mads_final == "NA"


def test_cites_fila_de_especie_nc_manda_sobre_el_genero() -> None:
    assert cites_de("pterocarpus officinalis", _indices()) is None
    assert cites_de("pterocarpus rohrii", _indices()) == "II"  # sin fila propia: hereda


def test_cites_genero_mixto_no_se_hereda() -> None:
    assert cites_de("dalbergia retusa", _indices()) is None


def test_uicn_ausente_no_se_inventa() -> None:
    a = evaluar("Leucaena leucocephala", _indices())
    assert a.uicn is None and NOTA_SIN_UICN in a.notas


def test_alias_encuentra_la_amenaza() -> None:
    a = evaluar("Cedrela nueva", _indices(), alias=["Cedrela odorata"])
    assert (a.uicn, a.mads, a.cites) == ("VU", "VU", "II")


def test_solo_genero_de_alta_amenaza_toma_mads_del_genero() -> None:
    a = evaluar("Quercus sp", _indices())
    assert (a.uicn, a.mads, a.indeterminada) == ("NA", "VU", True)


def test_solo_genero_comun_queda_na() -> None:
    assert evaluar("Ficus sp", _indices()).mads == "NA"


def _especie(nombre: str, **campos: str) -> dict[str, str]:
    base = {"scientific": nombre, "gender": nombre.split()[0], "uicn": "Preocupación menor (LC)",
            "mads": "No aplica (NA)", "cites": "No aplica"}
    return base | campos


def test_cambios_por_ausencia_solo_en_mads_y_cites() -> None:
    especies = [_especie("Gmelina arborea", mads="No evaluado (NE)", cites="Apéndice II", uicn="No evaluado (NE)")]
    cambios = {(c.campo, c.despues) for c in cambios_amenaza(especies, _indices(), {})}
    assert cambios == {("MADS", "No aplica (NA)"), ("CITES", "No aplica")}


def test_nombre_dudoso_no_cambia_por_ausencia() -> None:
    especies = [_especie("Astronium graveolens"), _especie("Astronium graveloens", mads="No evaluado (NE)")]
    assert cambios_amenaza(especies, _indices(), {}) == []


def test_solo_genero_no_se_toca() -> None:
    assert cambios_amenaza([_especie("Cedrela sp", mads="No evaluado (NE)")], _indices(), {}) == []


def test_alcance_de_fragmentos_de_veda() -> None:
    generos = {"aniba", "cedrela"}
    assert alcance("cedrela odorata", generos) == Alcance.ESPECIE
    assert alcance("aniba", generos) == Alcance.GENERO
    assert alcance("cyatheaceae", generos) == Alcance.FAMILIA
    assert alcance("klopstockia quindiuensis", generos) == Alcance.OTRO
