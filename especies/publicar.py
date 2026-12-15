"""Archivos de salida.

publicado/  (se sube al repo; es lo que GeoGIS lee, ver publicado/LEEME_para_GeoGIS.md)
  especies_geogis.csv   una fila por especie, columnas y textos exactos de GeoGIS
  vedas_geogis.csv      vedas nacionales en el formato de "Prohibited species"
  familias_geogis.csv   familias que usan las especies y si ya existen en GeoGIS
  corporaciones_geogis.csv  CAR (nomenclatura, nombre, NIT)
  vedas_car_geogis.csv  PROPUESTA: vedas por CAR, una fila por CAR y fragmento

salidas/    (no se sube; se regenera)
  cambios_geogis.xlsx   Camino C: "valor actual -> valor nuevo" para copiar a mano
  vedas_por_car.xlsx    vedas nacionales y de las CAR elegidas
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from especies import config
from especies.archivos import escribir_csv, leer_csv
from especies.geogis import leer_export
from especies.maestra import CAMPOS_TAXONOMIA, SI, Resultado
from especies.vedas import Alcance, alcance
from especies.vedas import cargar as cargar_vedas
from reglas.nombres import norm_especie

COLUMNAS_ESPECIES = [
    "scientific", "common", "division", "clase", "order", "gender", "cites", "uicn", "mads",
    "uso", "distribution", "family", "veda",
]
COLUMNAS_VEDAS = ["scientific", "synonymous", "category", "level", "entity", "validity"]
COLUMNAS_FAMILIAS = ["name", "existe_en_geogis", "especies"]
COLUMNAS_CORPORACIONES = ["nomenclature", "name", "nit"]
COLUMNAS_VEDAS_CAR = ["car", "fragmento", "alcance", "scientific", "nombre_comun", "norma", "tipo", "nota"]
NIVEL_NACIONAL = "NAC"
VIGENCIA_INDEFINIDA = "IND"
COLOR_ENCABEZADO = "2E7D32"
ANCHO_MAX = 60


def _hoja(wb: Workbook, titulo: str, encabezado: list[str], filas: list[list[object]]) -> Worksheet:
    hoja = wb.create_sheet(titulo[:31])
    hoja.append(encabezado)
    for fila in filas:
        hoja.append(fila)
    for celda in hoja[1]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor=COLOR_ENCABEZADO)
    hoja.freeze_panes = "A2"
    hoja.auto_filter.ref = hoja.dimensions
    for col in hoja.columns:
        largo = max(len(str(c.value or "")) for c in col)
        hoja.column_dimensions[col[0].column_letter].width = min(largo + 2, ANCHO_MAX)
    return hoja


def _guardar(wb: Workbook, ruta: Path) -> None:
    del wb[wb.sheetnames[0]]  # hoja vacía que crea openpyxl
    ruta.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ruta)


def _vedas_geogis(res: Resultado) -> list[dict[str, str]]:
    return [{"scientific": f["scientific"], "synonymous": f["alias"].replace(";", ", ") or None,
             "category": f["veda_categoria"], "level": NIVEL_NACIONAL, "entity": f["veda_entidad"],
             "validity": VIGENCIA_INDEFINIDA}
            for f in res.filas if f["veda"]]


def _familias(res: Resultado) -> list[dict[str, object]]:
    conteo: dict[str, int] = {}
    for f in res.filas:
        if f["family"]:
            conteo[f["family"]] = conteo.get(f["family"], 0) + 1
    return [{"name": fam, "existe_en_geogis": SI if fam in res.familias_geogis else "", "especies": n}
            for fam, n in sorted(conteo.items())]


def _corporaciones() -> list[dict[str, str]]:
    return [{"nomenclature": c["nomenclatura"], "name": c["nombre"], "nit": c["nit"]}
            for c in leer_csv(config.CORPORACIONES_CSV)]


def _vedas_car(res: Resultado) -> list[dict[str, str]]:
    """Una fila por CAR y fragmento. `scientific` se llena cuando el fragmento es
    una especie que está en la maestra (por su nombre o por un alias)."""
    especie_de: dict[str, str] = {}
    for f in res.filas:
        for nombre in [f["scientific"], *filter(None, f["alias"].split(";"))]:
            especie_de.setdefault(" ".join(norm_especie(nombre).split()[:2]), f["scientific"])
    filas, vistas = [], set()
    for v in cargar_vedas().regionales:
        if not v["fragmento"] or (v["car"], v["fragmento"]) in vistas:
            continue
        vistas.add((v["car"], v["fragmento"]))
        tipo_alcance = alcance(v["fragmento"], res.generos)
        binomio = " ".join(norm_especie(v["fragmento"]).split()[:2])
        filas.append({
            "car": v["car"], "fragmento": v["fragmento"], "alcance": tipo_alcance,
            "scientific": especie_de.get(binomio, "") if tipo_alcance == Alcance.ESPECIE else "",
            "nombre_comun": v["nombre_comun"], "norma": v["norma"] or v["norma_car"],
            "tipo": v["tipo"], "nota": v["nota_car"],
        })
    return filas


def _excel_cambios(res: Resultado, ruta: Path) -> None:
    actual = {e["scientific"]: e for e in leer_export()}
    wb = Workbook()
    _hoja(wb, "Amenaza", ["Especie", "Campo", "GeoGIS hoy", "Pasaría a"],
          [[c.especie, c.campo, c.antes, c.despues] for c in res.cambios_amenaza])
    taxonomia, veda = [], []
    for f in res.filas:
        if not f["en_geogis"]:
            continue
        e = actual[f["scientific"]]
        taxonomia += [[f["scientific"], campo, e[campo], f[campo]]
                      for campo in CAMPOS_TAXONOMIA if f[campo] and f[campo] != e[campo]]
        if f["veda"]:
            veda.append([f["scientific"], f["veda_nacional_norma"], f["veda_entidad"]])
    _hoja(wb, "Taxonomía", ["Especie", "Campo", "GeoGIS hoy", "Pasaría a (GBIF)"], taxonomia)
    _hoja(wb, "Veda nacional", ["Especie", "Norma", "Entidad"], veda)
    _hoja(wb, "Especies nuevas", ["scientific", "common", "family", "uicn", "mads", "cites", "veda",
                                   "origen", "vedas_car", "revisar"],
          [[f[c] for c in ("scientific", "common", "family", "uicn", "mads", "cites", "veda",
                           "origen", "vedas_car", "revisar")] for f in res.filas if not f["en_geogis"]])
    _hoja(wb, "Familias a crear", ["Familia", "Especies que la usan"],
          [[f["name"], f["especies"]] for f in _familias(res) if not f["existe_en_geogis"]])
    _guardar(wb, ruta)


def _excel_vedas(cars: list[str] | None, ruta: Path) -> list[str]:
    vedas = cargar_vedas()
    wb = Workbook()
    _hoja(wb, "Nacionales", ["Nombre común", "Fragmento", "Norma", "Entidad", "Nota"],
          [[v["nombre_comun"], v["fragmento"], v["norma"], v["entidad"], v["nota"]] for v in vedas.nacionales])
    todas = sorted({v["car"] for v in vedas.regionales})
    elegidas = [c.upper() for c in cars] if cars else todas
    desconocidas = [c for c in elegidas if c not in todas]
    for car in elegidas:
        filas = [v for v in vedas.regionales if v["car"] == car]
        if not filas:
            continue
        _hoja(wb, car, ["Nombre común", "Fragmento", "Norma", "Tipo", "Solo nacional", "Nota de la CAR"],
              [[v["nombre_comun"], v["fragmento"], v["norma"] or v["norma_car"], v["tipo"],
                v["solo_nacional"], v["nota_car"]] for v in filas])
    _guardar(wb, ruta)
    return desconocidas


def publicar(res: Resultado, cars: list[str] | None = None) -> list[str]:
    n_esp = escribir_csv(config.ESPECIES_PUBLICADO_CSV, COLUMNAS_ESPECIES, res.filas)
    n_ved = escribir_csv(config.VEDAS_PUBLICADO_CSV, COLUMNAS_VEDAS, _vedas_geogis(res))
    n_cor = escribir_csv(config.CORPORACIONES_PUBLICADO_CSV, COLUMNAS_CORPORACIONES, _corporaciones())
    vedas_car = _vedas_car(res)
    escribir_csv(config.VEDAS_CAR_PUBLICADO_CSV, COLUMNAS_VEDAS_CAR, vedas_car)
    familias = _familias(res)
    escribir_csv(config.FAMILIAS_PUBLICADO_CSV, COLUMNAS_FAMILIAS, familias)
    cambios_xlsx = config.SALIDAS / "cambios_geogis.xlsx"
    vedas_xlsx = config.SALIDAS / "vedas_por_car.xlsx"
    _excel_cambios(res, cambios_xlsx)
    desconocidas = _excel_vedas(cars, vedas_xlsx)
    faltan = sum(1 for f in familias if not f["existe_en_geogis"])
    lineas = [
        f"publicado/especies_geogis.csv: {n_esp} especies",
        f"publicado/vedas_geogis.csv: {n_ved} especies con veda nacional",
        f"publicado/corporaciones_geogis.csv: {n_cor} CAR",
        f"publicado/vedas_car_geogis.csv: {len(vedas_car)} vedas por CAR "
        f"({sum(1 for v in vedas_car if v['scientific'])} enlazadas a una especie)",
        f"publicado/familias_geogis.csv: {len(familias)} familias ({faltan} no existen en GeoGIS)",
        f"salidas/{cambios_xlsx.name}: {len(res.cambios_amenaza)} cambios de amenaza en GeoGIS + taxonomía, "
        "vedas, especies nuevas y familias a crear",
        f"salidas/{vedas_xlsx.name}: vedas nacionales y por CAR",
    ]
    if desconocidas:
        lineas.append(f"Ojo: no conozco estas CAR: {', '.join(desconocidas)}")
    return lineas
