"""Reglas de amenaza (sección 6) con índices armados a mano: no dependen de los CSV."""
import pytest

from especies import generos
from especies.amenaza import NOTA_HEREDA, NOTA_SIN_UICN, cites_de, evaluar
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


@pytest.fixture
def generos_que_heredan(monkeypatch: pytest.MonkeyPatch) -> None:
    """Quercus y Ceroxylon: todas sus especies en Colombia amenazadas. Cedrela no (1 de 4)."""
    filas = {"quercus": {"genero": "Quercus", "peor_mads": "VU", "hereda": "si"},
             "ceroxylon": {"genero": "Ceroxylon", "peor_mads": "EN", "hereda": "si"},
             "cyathea": {"genero": "Cyathea", "peor_mads": "", "hereda": "si"}}
    monkeypatch.setattr("especies.amenaza.heredables", lambda: filas)


def test_solo_genero_con_todas_amenazadas_toma_la_mas_grave(generos_que_heredan: None) -> None:
    a = evaluar("Ceroxylon sp", _indices())
    assert (a.uicn, a.mads, a.indeterminada) == ("NA", "EN", True)
    assert NOTA_HEREDA in a.notas
    assert evaluar("Quercus spp.", _indices()).mads == "VU"


def test_solo_genero_con_algunas_amenazadas_queda_na(generos_que_heredan: None) -> None:
    # Cedrela odorata está amenazada, pero no todas las Cedrela de Colombia: hay que ir a especie
    assert evaluar("Cedrela sp", _indices()).mads == "NA"


def test_solo_genero_en_veda_sin_todas_amenazadas_queda_na_en_mads(generos_que_heredan: None) -> None:
    assert evaluar("Cyathea sp", _indices()).mads == "NA"


def test_solo_genero_comun_queda_na(generos_que_heredan: None) -> None:
    assert evaluar("Ficus sp", _indices()).mads == "NA"


def test_csv_de_generos_publicado() -> None:
    filas = generos.heredables()
    assert filas, "falta data/generos_colombia.csv: corre  python -m especies generos"
    assert filas["quercus"]["peor_mads"] == "VU"
    assert "cedrela" not in filas and "magnolia" not in filas
    assert all(f["peor_mads"] in {"", "VU", "EN", "CR"} for f in filas.values())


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
