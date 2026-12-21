# =============================================================================
# Ficha técnica de una especie para el admin: encabezado tipo etiqueta de herbario,
# escala de la Lista Roja (UICN y MADS) e insignias de conservación para la lista.
#
# Es Python puro sobre una especie ya cargada: no consulta la base de datos. Es copia
# exacta de la propuesta para GeoGIS (validation/forest/species_sheet.py): si cambias
# uno, cambia el otro.
# =============================================================================

# =============================================================================
# Dependencias
# =============================================================================
import re

from django.utils.html import format_html, format_html_join

# =============================================================================
# Constantes
# =============================================================================
# Escala de la Lista Roja, de menor a mayor amenaza (DD, NE y NA quedan fuera de la escala)
RED_LIST = [
    ("LC", "Preocupación menor"),
    ("NT", "Casi amenazado"),
    ("VU", "Vulnerable"),
    ("EN", "En peligro"),
    ("CR", "En peligro crítico"),
    ("EW", "Extinto en estado silvestre"),
    ("EX", "Extinto"),
]
RED_LIST_CODES = {code for code, _ in RED_LIST}

# Categorías que se señalan en la lista de especies
FLAGGED = {"NT", "VU", "EN", "CR", "EW", "EX"}

# Valores del desplegable que cuentan como especie amenazada (VU, EN, CR)
THREATENED_VALUES = ["Vulnerable (VU)", "Peligro (EN)", "Peligro crítico (CR)"]

CITES_APPENDIX = {"Apéndice I": "I", "Apéndice II": "II", "Apéndice III": "III"}

_CODE = re.compile(r"\(([A-Z]{2})\)\s*$")

# Grupos del formulario, como en una ficha técnica forestal
SPECIES_FIELDSETS = (
    ("Taxonomía", {"fields": ("scientific", "common", "family", "division", "clase", "order", "gender")}),
    ("Estado de conservación", {"fields": ("uicn", "mads", "cites", "veda")}),
    ("Uso y distribución", {"fields": ("uso", "distribution")}),
)


# =============================================================================
# Funciones
# =============================================================================
def threat_code(value: str | None) -> str:
    """'Vulnerable (VU)' -> 'VU'. Vacío si el valor no trae código."""
    match = _CODE.search(value or "")
    return match.group(1) if match else ""


def red_list_scale(source: str, value: str | None) -> dict:
    """Escala de la Lista Roja con la categoría de la especie marcada."""
    code = threat_code(value)
    return {
        "source": source,
        "label": value or "",
        "on_scale": code in RED_LIST_CODES,
        "steps": [{"code": c, "name": name, "active": c == code} for c, name in RED_LIST],
    }


def species_sheet(specie, car_vedas=()) -> dict:
    """Datos del encabezado de la ficha de una especie.

    `car_vedas` son las vedas por CAR que la alcanzan (por la especie, su género o su
    familia); se pasan aparte para que este módulo no dependa de los modelos.
    """
    return {
        "scientific": specie.scientific,
        "common": specie.common or "",
        "family": specie.family.name if specie.family_id else "",
        "scales": [red_list_scale("UICN", specie.uicn), red_list_scale("MADS", specie.mads)],
        "cites": specie.cites or "",
        "veda": specie.veda_id or "",
        "car_vedas": group_car_vedas(car_vedas),
    }


def group_car_vedas(car_vedas) -> list[dict]:
    """Una entrada por CAR: una CAR puede vedar la especie y además su género o familia."""
    cars: dict[str, dict] = {}
    for veda in sorted(car_vedas, key=lambda v: (v.corporation.nomenclature, v.fragmento)):
        car = cars.setdefault(veda.corporation.nomenclature, {"car": veda.corporation.nomenclature, "details": [], "temporary": False})
        car["details"].append(f"{veda.fragmento} ({veda.get_alcance_display().lower()}): {veda.norma}")
        car["temporary"] = car["temporary"] or veda.tipo == "temporal"
    return [{**car, "details": "\n".join(car["details"])} for car in cars.values()]


def conservation_badges(specie) -> str:
    """Insignias cortas para la lista: 'UICN VU', 'MADS EN', 'CITES II', 'Veda'."""
    badges = []
    for source, value in (("UICN", specie.uicn), ("MADS", specie.mads)):
        code = threat_code(value)
        if code in FLAGGED:
            badges.append((f"lr-{code.lower()}", f"{source} {code}"))
    appendix = CITES_APPENDIX.get(specie.cites or "")
    if appendix:
        badges.append(("cites", f"CITES {appendix}"))
    if specie.veda_id:
        badges.append(("veda", "Veda"))
    # Solo si la lista anotó n_car_vedas (número de CAR con veda que la alcanza)
    n_cars = getattr(specie, "n_car_vedas", 0)
    if n_cars:
        badges.append(("veda", f"Veda CAR ×{n_cars}" if n_cars > 1 else "Veda CAR"))
    if not badges:
        return format_html('<span class="sin-amenaza">{}</span>', "—")
    return format_html_join("", '<span class="insignia {}">{}</span>', badges)
