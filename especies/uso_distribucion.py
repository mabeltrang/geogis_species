"""Uso y distribución propuestos para las especies que no los tienen.

En GeoGIS los dos campos los pone el forestal (son "manuales"). Para no dejar vacías las
especies nuevas, este módulo los propone desde fuentes públicas, y la maestra solo los usa
cuando no hay nada: lo que ya tiene GeoGIS y lo de data/manual/manual.csv mandan.

Fuente: ColPlantA (Kew + Universidad Nacional, https://colplanta.org), que junta
- "Useful Plants and Fungi of Colombia": las categorías de uso documentadas en Colombia;
- Plants of the World Online: los países y regiones donde la especie es nativa.

Uso (GeoGIS acepta uno solo; se toma el primero que aplique):
- Materiales o combustible (madera, leña, construcción, fibras) -> Actividades productivas
- Alimento de una especie que no es nativa de Colombia (se cultiva) -> Cultivo
- Alimento o forraje -> Subsistencia
- Medicinal, usos sociales o venenos -> Uso cultural
- Solo usos ambientales o fuente de genes -> Otro
- Sin usos registrados -> vacío (no se inventa)

Distribución (según dónde es nativa):
- Endémica: solo en Colombia.
- Casi endémica: Colombia y a lo sumo tres países vecinos (Panamá, Venezuela, Ecuador, Perú,
  norte de Brasil).
- Restringida: solo en el trópico americano (México y el Caribe a Suramérica).
- Cosmopolita: también nativa en otros continentes o en Norteamérica templada, o no nativa
  de Colombia (introducida, cultivada en el mundo).
- Si ColPlantA no tiene la distribución: "Endémica" si la distribución global del Catálogo de
  Plantas y Líquenes de Colombia (GBIF) solo nombra lugares de Colombia ("Colombia",
  "NO Colombia", "Cordillera Oriental"); si no, vacío.
- Los "Genero sp" no llevan uso ni distribución: dependen de la especie.

`python -m especies usos` consulta ColPlantA (internet, unos 20 minutos) y escribe
data/uso_distribucion.csv. El resto del repo solo lee ese archivo.
"""
import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

from especies import config
from especies.archivos import escribir_csv, leer_csv
from reglas.nombres import es_indeterminado, norm_especie

COLPLANTA = "https://colplanta.org/api/2"
USER_AGENT = "geogis-especies/1.0 (uso y distribucion)"
HILOS = 3

COLUMNAS = ["scientific", "uso", "distribution", "usos_colplanta", "nativa_en", "fuente"]

# ───────────────────────── reglas ─────────────────────────
VECINOS = {"Panamá", "Venezuela", "Ecuador", "Galápagos", "Peru", "Brazil North"}
# Regiones de POWO (nivel 3) del trópico americano: México, Centroamérica, Caribe y Suramérica.
# Florida y Texas se cuentan porque muchas especies del Caribe llegan hasta allá.
NEOTROPICO_PREFIJOS = ("Argentina", "Brazil", "Chile", "Mexic")
NEOTROPICO = {
    "Aruba", "Bahamas", "Belize", "Bermuda", "Bolivia", "Cayman Is.", "Central American Pacific Is.",
    "Colombia", "Costa Rica", "Cuba", "Dominican Republic", "Ecuador", "El Salvador", "French Guiana",
    "Galápagos", "Guatemala", "Guyana", "Haiti", "Honduras", "Jamaica", "Leeward Is.",
    "Netherlands Antilles", "Nicaragua", "Panamá", "Paraguay", "Peru", "Puerto Rico",
    "Southwest Caribbean", "Suriname", "Trinidad-Tobago", "Turks-Caicos Is.", "Uruguay", "Venezuela",
    "Venezuelan Antilles", "Windward Is.", "Florida", "Texas",
}


def uso(usos: set[str], nativa_colombia: bool) -> str:
    if usos & {"Materials", "Fuel"}:
        return "Actividades productivas"
    if "Food" in usos and not nativa_colombia:
        return "Cultivo"
    if usos & {"Food", "AnimalFood"}:
        return "Subsistencia"
    if usos & {"Medicines", "SocialUse", "SocialUseOrnamentals", "Poisons"}:
        return "Uso cultural"
    if usos:
        return "Otro"
    return ""


def _neotropical(region: str) -> bool:
    return region in NEOTROPICO or region.startswith(NEOTROPICO_PREFIJOS)


def distribucion(nativa_en: set[str]) -> str:
    if not nativa_en:
        return ""
    if "Colombia" not in nativa_en:
        return "Cosmopolita"
    otros = nativa_en - {"Colombia"}
    if not otros:
        return "Endémica"
    if otros <= VECINOS and len(otros - {"Galápagos"}) <= 3:
        return "Casi endémica"
    if all(_neotropical(r) for r in nativa_en):
        return "Restringida"
    return "Cosmopolita"


# Palabras de la distribución global del catálogo que nombran algo fuera de Colombia
FUERA_DE_COLOMBIA = (
    "venezuela", "ecuador", "peru", "panama", "brasil", "mexico", "bolivia", "costa rica", "guayana",
    "guyana", "surinam", "antillas", "centroamerica", "suramerica", "neotropico", "america", "curazao",
    "trinidad", "nicaragua", "honduras", "guatemala", "paraguay", "argentina", "africa", "asia", "cultivada",
)


def endemica_segun_catalogo(global_texto: str) -> bool:
    """La distribución global del Catálogo de Plantas de Colombia solo nombra lugares de Colombia."""
    texto = norm_especie(global_texto)
    if not texto or any(lugar in texto for lugar in FUERA_DE_COLOMBIA):
        return False
    return "colombia" in texto or texto.startswith(("cordillera", "cuenca del rio", "sierra nevada de santa marta"))


# ───────────────────────── consulta (ColPlantA) ─────────────────────────
def _get(ruta: str) -> dict | None:
    req = urllib.request.Request(COLPLANTA + ruta, headers={"User-Agent": USER_AGENT})
    for intento in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except Exception:  # noqa: BLE001  (red caída o respuesta rara: se reintenta)
            time.sleep(2 * (intento + 1))
    return None


def consultar(nombre: str) -> dict[str, str]:
    """Usos y países donde es nativa, según ColPlantA. Vacío si no tiene la especie."""
    datos = _get("/search?" + urllib.parse.urlencode({"q": nombre})) or {}
    hallados = [r for r in datos.get("results", [])
                if r.get("rank") == "Species" and norm_especie(r.get("name", "")) == norm_especie(nombre)]
    if not hallados:
        return {"scientific": nombre}
    taxon = next((r for r in hallados if r.get("accepted")), hallados[0])["fqId"]
    descripciones = (_get(f"/taxon/{taxon}?fields=descriptions") or {}).get("descriptions") or {}
    utiles = (descripciones.get("UPFC") or {}).get("descriptions", {})
    dist = (_get(f"/taxon/{taxon}?fields=distribution") or {}).get("distribution") or {}
    return {
        "scientific": nombre,
        "usos_colplanta": ";".join(sorted(k[3:] for k in utiles if k.startswith("use"))),
        "nativa_en": ";".join(sorted({x.get("name", "") for x in dist.get("natives", []) if x.get("tdwgLevel") == 3})),
        "fuente": f"https://colplanta.org/taxon/{taxon}",
    }


def clasificar(fila: dict[str, str], endemica_catalogo: bool = False) -> dict[str, str]:
    usos = {u for u in fila.get("usos_colplanta", "").split(";") if u}
    nativa = {n for n in fila.get("nativa_en", "").split(";") if n}
    dist = distribucion(nativa) or ("Endémica" if endemica_catalogo else "")
    return {**fila, "uso": uso(usos, "Colombia" in nativa or not nativa), "distribution": dist}


def calcular(nombres: list[str], global_catalogo: dict[str, str]) -> list[dict[str, str]]:
    """`global_catalogo`: nombre -> distribución global del Catálogo de Plantas de Colombia."""
    nombres = [n for n in nombres if not es_indeterminado(norm_especie(n))]
    with ThreadPoolExecutor(HILOS) as ex:
        consultas = list(ex.map(consultar, nombres))
    return [clasificar(f, endemica_segun_catalogo(global_catalogo.get(f["scientific"], ""))) for f in consultas]


def guardar(filas: list[dict[str, str]]) -> int:
    propuestas.cache_clear()
    return escribir_csv(config.USO_DISTRIBUCION_CSV, COLUMNAS, filas)


# ───────────────────────── lectura (sin internet) ─────────────────────────
@lru_cache(maxsize=1)
def propuestas() -> dict[str, dict[str, str]]:
    """Nombre normalizado -> su propuesta de uso y distribución."""
    if not config.USO_DISTRIBUCION_CSV.exists():
        return {}
    return {norm_especie(f["scientific"]): f for f in leer_csv(config.USO_DISTRIBUCION_CSV)}
