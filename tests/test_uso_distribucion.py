"""Reglas para proponer uso y distribución (especies/uso_distribucion.py)."""
from especies.uso_distribucion import distribucion, endemica_segun_catalogo, propuestas, uso


def test_distribucion_por_donde_es_nativa() -> None:
    assert distribucion({"Colombia"}) == "Endémica"
    # Juglans neotropica: O Venezuela a N Perú
    assert distribucion({"Colombia", "Ecuador", "Peru", "Venezuela"}) == "Casi endémica"
    assert distribucion({"Colombia", "Costa Rica", "Panamá", "Ecuador"}) == "Restringida"
    assert distribucion({"Colombia", "Mexico Southeast", "Brazil North", "Cuba"}) == "Restringida"
    assert distribucion({"Colombia", "Ghana", "Panamá"}) == "Cosmopolita"
    # Teca: nativa de Asia, en Colombia se cultiva
    assert distribucion({"India", "Myanmar", "Thailand"}) == "Cosmopolita"
    assert distribucion(set()) == ""


def test_uso_toma_el_primero_que_aplique() -> None:
    assert uso({"Medicines", "Materials"}, True) == "Actividades productivas"
    assert uso({"Food"}, False) == "Cultivo"
    assert uso({"Food", "Medicines"}, True) == "Subsistencia"
    assert uso({"Medicines"}, True) == "Uso cultural"
    assert uso({"EnvironmentalUse"}, True) == "Otro"
    assert uso(set(), True) == ""


def test_endemica_segun_el_catalogo() -> None:
    assert endemica_segun_catalogo("Colombia")
    assert endemica_segun_catalogo("NO Colombia")
    assert endemica_segun_catalogo("Cordillera Oriental")
    assert not endemica_segun_catalogo("Colombia a NO Venezuela")
    assert not endemica_segun_catalogo("")


def test_csv_publicado() -> None:
    filas = propuestas()
    assert filas, "falta data/uso_distribucion.csv: corre  python -m especies usos"
    assert filas["juglans neotropica"]["distribution"] == "Casi endémica"
    assert all(f["uso"] in {"", "Actividades productivas", "Cultivo", "Subsistencia", "Uso cultural", "Otro"}
               for f in filas.values())
    assert not any(n.endswith(" sp") for n in filas)
