"""Pruebas con los datos reales del repo (sin internet: GBIF se lee de la caché)."""
import pytest

from especies import config, gbif
from especies.amenaza import evaluar
from especies.archivos import leer_csv
from especies.cambios import cambios_amenaza
from especies.etiquetas import DISTRIBUCIONES, ETIQUETA_AMENAZA, USOS
from especies.fuentes import Indices, cargar_indices
from especies.geogis import alias_por_especie, leer_export
from especies.maestra import Resultado, construir
from especies.publicar import COLUMNAS_ESPECIES
from especies.vedas import Alcance, Vedas, cargar, veda_nacional, vedas_regionales

# Cambio que no estaba en semilla/cambios_mads_cites_57.csv: aparece porque el
# alias "Tabebuia ochracea" ya resuelve el nombre y deja de ser dudoso.
CAMBIO_POR_ALIAS = ("Handroanthus ochraceus", "MADS", "No evaluado (NE)", "No aplica (NA)")


@pytest.fixture(scope="module")
def indices() -> Indices:
    return cargar_indices()


@pytest.fixture(scope="module")
def vedas() -> Vedas:
    return cargar()


@pytest.fixture(scope="module")
def resultado(indices: Indices, vedas: Vedas) -> Resultado:
    return construir(indices, vedas, gbif.leer_cache())


def test_cambios_coinciden_con_los_57(indices: Indices) -> None:
    calc = {(c.especie, c.campo, c.antes, c.despues)
            for c in cambios_amenaza(leer_export(), indices, alias_por_especie())}
    esperado = {(f["especie"], f["campo"], f["GeoGIS hoy"], f["pasaría a"])
                for f in leer_csv(config.CAMBIOS_ESPERADOS_CSV)}
    assert esperado <= calc
    assert calc - esperado == {CAMBIO_POR_ALIAS}


def test_datos_reales_de_cites_y_uicn(indices: Indices) -> None:
    assert evaluar("Pterocarpus officinalis", indices).cites is None
    assert evaluar("Leucaena leucocephala", indices).uicn is None


def test_vedas(vedas: Vedas) -> None:
    assert veda_nacional("Quercus humboldtii", "", "Fagaceae", vedas) is not None
    assert veda_nacional("Ceroxylon quindiuense", "", "Arecaceae", vedas) is not None
    assert veda_nacional("Tectona grandis", "", "Lamiaceae", vedas) is None
    assert "CORPOCESAR" in {v.car for v in vedas_regionales("Tabebuia rosea", "", "Bignoniaceae", vedas)}


def test_maestra_conserva_las_225_sin_renombrar(resultado: Resultado) -> None:
    en_geogis = {f["scientific"] for f in resultado.filas if f["en_geogis"]}
    assert en_geogis == {e["scientific"] for e in leer_export()}


def test_maestra_sin_duplicados(resultado: Resultado) -> None:
    nombres = [f["scientific"].lower() for f in resultado.filas]
    assert len(nombres) == len(set(nombres))


def test_maestra_respeta_campos_manuales_de_geogis(resultado: Resultado) -> None:
    actual = {e["scientific"]: e for e in leer_export()}
    for f in resultado.filas:
        if f["en_geogis"]:
            e = actual[f["scientific"]]
            assert (f["common"], f["uso"], f["distribution"]) == (e["common"], e["uso"], e["distribution"])


def test_textos_validos_para_geogis(resultado: Resultado) -> None:
    for f in resultado.filas:
        assert f["uicn"] in set(ETIQUETA_AMENAZA.values()) | {""}
        assert f["mads"] in ETIQUETA_AMENAZA.values()
        assert f["cites"] in {"No aplica", "Apéndice I", "Apéndice II", "Apéndice III"}
        assert f["uso"] in set(USOS) | {""}
        assert f["distribution"] in set(DISTRIBUCIONES) | {""}


def test_publicado_tiene_las_columnas_de_geogis() -> None:
    with open(config.ESPECIES_PUBLICADO_CSV, encoding="utf-8-sig") as f:
        assert f.readline().strip().split(",") == COLUMNAS_ESPECIES


# Largo máximo de cada campo en la tabla VedaCar (simulador y LEEME_para_GeoGIS.md).
# SQLite no mide el largo, así que sin esta prueba un texto largo solo falla en GeoGIS.
LARGO_VEDA_CAR = {"fragmento": 150, "nombre_comun": 150, "norma": 300, "tipo": 100}


def test_vedas_car_publicadas_caben_en_la_tabla() -> None:
    filas = leer_csv(config.VEDAS_CAR_PUBLICADO_CSV)
    alcances = {a.value for a in Alcance}
    assert {f["alcance"] for f in filas} <= alcances
    for campo, largo in LARGO_VEDA_CAR.items():
        largos = [f["fragmento"] for f in filas if len(f[campo]) > largo]
        assert not largos, f"{campo} pasa de {largo} letras en: {largos}"
