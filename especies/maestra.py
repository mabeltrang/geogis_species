"""Tabla maestra: une en una sola lista, sin duplicados, las especies de

- GeoGIS hoy (semilla/geogis_actual_225.csv)
- el listado MADS (data/fuentes/especies_amenazadas_co.csv)
- las especies por zona de vida (data/fuentes/especies_por_zona_vida.csv)
- las especies nombradas en vedas nacionales y por CAR (data/vedas/)
- un "Genero sp" por cada género que hereda amenaza o veda (data/generos_colombia.csv)

y calcula para cada una taxonomía, amenaza (reglas de especies/amenaza.py) y
veda. Lo que no se puede decidir solo queda anotado en la columna `revisar`.

Reglas de unión:
- Una especie de GeoGIS nunca se renombra. Sus alias (data/sinonimos.csv) y su
  nombre aceptado en GBIF apuntan a ella.
- Para los demás nombres se usa el nombre aceptado de GBIF (solo match EXACT);
  si GBIF no lo reconoce con certeza, se deja el nombre tal cual.
- Campos automáticos (el repo manda): división, clase, orden, género, familia,
  UICN, MADS, CITES y veda. Manuales (los decide Miguel): nombre común, uso y
  distribución; en especies que ya están en GeoGIS se respeta lo que hay. Si no hay
  uso o distribución en ningún lado, se propone desde ColPlantA (especies/uso_distribucion.py).
"""
from collections import Counter
from dataclasses import dataclass, field

from especies import config
from especies.amenaza import evaluar
from especies.archivos import escribir_csv, leer_csv
from especies.cambios import (
    CAMPO_API, Cambio, cambios_amenaza, es_solo_genero, nombres_dudosos,
)
from especies.etiquetas import codigo_de, etiqueta_amenaza, texto_cites
from especies.fuentes import Indices, especies_mads
from especies.gbif import Taxon
from especies.generos import heredables
from especies.uso_distribucion import propuestas
from especies.geogis import alias_por_especie, leer_export, leer_sinonimos
from especies.vedas import VedaNacional, Vedas, veda_nacional, vedas_regionales
from reglas.nombres import norm_especie


class Origen:
    GEOGIS = "geogis"
    MADS = "mads"
    ZONA_VIDA = "zona_vida"
    VEDA_NACIONAL = "veda_nacional"
    VEDA_CAR = "veda_car"
    GENERO = "genero"


ORIGENES_VEDA = {Origen.VEDA_NACIONAL, Origen.VEDA_CAR}
# Prioridad para sugerir el nombre común de una especie nueva.
PRIORIDAD_COMUN = [Origen.ZONA_VIDA, Origen.VEDA_NACIONAL, Origen.VEDA_CAR, Origen.MADS, Origen.GENERO]
CAMPOS_TAXONOMIA = ["division", "clase", "order", "gender", "family"]
CATEGORIAS_VEDA = {"CR", "EN", "VU", "NT", "LC"}
SI = "si"

COLUMNAS = [
    "scientific", "common", "division", "clase", "order", "gender", "family", "cites", "uicn",
    "mads", "uso", "distribution", "veda", "en_geogis", "origen", "alias", "veda_nacional_norma",
    "veda_entidad", "veda_categoria", "vedas_car", "familia_en_geogis", "gbif", "revisar",
]
COLUMNAS_MANUAL = ["scientific", "common", "uso", "distribution", "nota"]
COLUMNAS_SUGERIDOS = ["alias", "nombre_geogis", "motivo"]


@dataclass(frozen=True)
class NombreFuente:
    nombre: str
    origen: str
    comun: str = ""
    familia: str = ""


@dataclass
class Registro:
    scientific: str
    geogis: dict[str, str] | None = None
    origenes: set[str] = field(default_factory=set)
    alias: set[str] = field(default_factory=set)
    comunes: dict[str, str] = field(default_factory=dict)
    familia_fuente: str = ""
    taxon: Taxon | None = None
    revisar: list[str] = field(default_factory=list)


@dataclass
class Resultado:
    filas: list[dict[str, str]]
    cambios_amenaza: list[Cambio]
    sinonimos_sugeridos: list[dict[str, str]]
    familias_geogis: set[str]
    generos: set[str] = field(default_factory=set)  # géneros conocidos (para clasificar fragmentos de veda)


# ───────────────────────── nombres de las fuentes ─────────────────────────
def _capitalizar(nombre: str) -> str:
    nombre = " ".join(nombre.split())
    return nombre[:1].upper() + nombre[1:].lower()


def _generos_conocidos(ind: Indices, geogis: list[dict[str, str]]) -> set[str]:
    generos = {n.split()[0] for n in list(ind.mads) + list(ind.uicn) + list(ind.cites)}
    generos |= set(ind.cites_genero) | {norm_especie(e["scientific"]).split()[0] for e in geogis}
    return generos


def _nombres_de_vedas(vedas: Vedas, generos: set[str]) -> list[NombreFuente]:
    """Fragmentos de veda que son una especie (género conocido + epíteto)."""
    salida = []
    for filas, origen in ((vedas.nacionales, Origen.VEDA_NACIONAL), (vedas.regionales, Origen.VEDA_CAR)):
        for v in filas:
            partes = norm_especie(v["fragmento"]).split()
            if len(partes) >= 2 and partes[0] in generos and not es_solo_genero(" ".join(partes)):
                salida.append(NombreFuente(_capitalizar(" ".join(partes[:2])), origen,
                                           v["nombre_comun"]))
    return salida


def nombres_de_fuentes(ind: Indices, vedas: Vedas) -> list[NombreFuente]:
    geogis = leer_export()
    nombres = [NombreFuente(e["scientific"], Origen.GEOGIS, e["common"], e["family"]) for e in geogis]
    nombres += [NombreFuente(_capitalizar(f["nombre cientifico"]), Origen.MADS, f["nombre comun"],
                             f["familia"]) for f in especies_mads() if f["nombre cientifico"]]
    nombres += [NombreFuente(_capitalizar(f["Nombre científico"]), Origen.ZONA_VIDA,
                             f["Nombre común"], f["Familia"])
                for f in leer_csv(config.ZONA_VIDA_CSV) if f["Nombre científico"]]
    nombres += _nombres_de_vedas(vedas, _generos_conocidos(ind, geogis))
    nombres += _nombres_de_generos(vedas)
    return nombres


def _nombres_de_generos(vedas: Vedas) -> list[NombreFuente]:
    """Un "Genero sp" por género que hereda (todas sus especies amenazadas o todo en veda)."""
    comun_veda = {norm_especie(v["fragmento"]): v["nombre_comun"] for v in vedas.nacionales if v["fragmento"]}
    return [
        NombreFuente(f"{fila['genero']} sp", Origen.GENERO, comun_veda.get(genero, ""), fila["familia"])
        for genero, fila in sorted(heredables().items())
    ]


# ───────────────────────── unión ─────────────────────────
def _unir(nombres: list[NombreFuente], gbif: dict[str, Taxon]) -> tuple[dict[str, Registro], list[dict[str, str]]]:
    registros: dict[str, Registro] = {}
    apunta: dict[str, str] = {}  # nombre normalizado -> clave del registro
    sugeridos: list[dict[str, str]] = []
    sinonimos = leer_sinonimos()

    geogis = [n for n in nombres if n.origen == Origen.GEOGIS]
    export = {e["scientific"]: e for e in leer_export()}
    for n in geogis:
        clave = norm_especie(n.nombre)
        registros[clave] = Registro(n.nombre, geogis=export[n.nombre], origenes={Origen.GEOGIS},
                                    taxon=gbif.get(n.nombre))
        apunta[clave] = clave
    for alias, nombre in sinonimos.items():
        apunta.setdefault(alias, norm_especie(nombre))
    for clave, reg in list(registros.items()):
        t = reg.taxon
        if t and t.es_sinonimo:
            aceptado = norm_especie(t.nombre_aceptado)
            if aceptado in registros and registros[aceptado].geogis:
                reg.revisar.append(f"duplicado en GeoGIS: GBIF dice que es sinónimo de {t.nombre_aceptado}")
            else:
                reg.revisar.append(f"GBIF: el nombre aceptado es {t.nombre_aceptado}")
                apunta.setdefault(aceptado, clave)

    for n in nombres:
        if n.origen == Origen.GEOGIS:
            continue
        t = gbif.get(n.nombre)
        propio = norm_especie(n.nombre)
        resuelto = t.nombre_aceptado if t and t.exacto else n.nombre
        clave = apunta.get(propio) or apunta.get(norm_especie(resuelto)) or norm_especie(resuelto)
        reg = registros.get(clave)
        if reg is None and n.origen in ORIGENES_VEDA and not (t and t.exacto):
            # Los fragmentos de veda incluyen variantes de escritura a propósito
            # (ej. "ceroxylon quindiuensis") para reconocer nombres mal escritos:
            # solo se vuelven especie si GBIF los reconoce con certeza.
            continue
        if reg is None:
            reg = registros[clave] = Registro(_capitalizar(resuelto), taxon=t if t and t.exacto else None)
            apunta[clave] = clave
        if reg.taxon is None and t and t.exacto:
            reg.taxon = t
        reg.origenes.add(n.origen)
        if propio != norm_especie(reg.scientific):
            if n.nombre not in reg.alias and reg.geogis and propio not in sinonimos:
                sugeridos.append({"alias": n.nombre, "nombre_geogis": reg.scientific,
                                  "motivo": f"GBIF ({n.origen})"})
            reg.alias.add(n.nombre)
        reg.comunes.setdefault(n.origen, n.comun)
        reg.familia_fuente = reg.familia_fuente or n.familia
    return registros, sugeridos


# ───────────────────────── taxonomía ─────────────────────────
def _mapa_familias(registros: dict[str, Registro]) -> dict[str, dict[str, str]]:
    """Familia -> división, clase y orden más frecuentes según GBIF."""
    votos: dict[str, Counter[tuple[str, str, str]]] = {}
    for reg in registros.values():
        t = reg.taxon
        if t and t.exacto and t.family:
            votos.setdefault(t.family, Counter())[(t.phylum, t.clase, t.order)] += 1
    return {fam: dict(zip(("division", "clase", "order"), c.most_common(1)[0][0]))
            for fam, c in votos.items()}


def _familia(reg: Registro, familias_geogis: set[str]) -> str:
    """La familia que ya tiene GeoGIS manda (si existe allá); luego la de la
    fuente (MADS / zona de vida, que siguen el catálogo de Colombia); por último
    la de GBIF, que a veces usa otra clasificación (ej. Cordiaceae, no Boraginaceae)."""
    actual = (reg.geogis or {}).get("family", "")
    t = reg.taxon
    gbif = t.family if t and t.exacto else ""
    familia = (actual if actual in familias_geogis else "") or reg.familia_fuente or gbif or actual
    if gbif and gbif != familia:
        reg.revisar.append(f"GBIF propone la familia {gbif}")
    return familia


def _taxonomia(reg: Registro, familias: dict[str, dict[str, str]], familias_geogis: set[str]) -> dict[str, str]:
    genero = reg.scientific.split()[0]
    familia = _familia(reg, familias_geogis)
    t = reg.taxon
    if t and t.exacto and t.family:
        return {"division": t.phylum, "clase": t.clase, "order": t.order, "gender": genero,
                "family": familia}
    actual = reg.geogis or {}
    desde_familia = familias.get(familia, {})
    reg.revisar.append("taxonomía: GBIF no la reconoce con certeza"
                       + ("" if desde_familia else "; completar división/clase/orden"))
    return {
        "division": desde_familia.get("division", actual.get("division", "")),
        "clase": desde_familia.get("clase", actual.get("clase", "")),
        "order": desde_familia.get("order", actual.get("order", "")),
        "gender": genero, "family": familia,
    }


# ───────────────────────── veda ─────────────────────────
def _veda_nacional(reg: Registro, comun: str, familia: str, vedas: Vedas) -> VedaNacional | None:
    for nombre in [reg.scientific, *sorted(reg.alias)]:
        v = veda_nacional(nombre, comun, familia, vedas)
        if v:
            return v
    return None


def _vedas_car(reg: Registro, comun: str, familia: str, vedas: Vedas) -> list[str]:
    cars: dict[str, str] = {}
    for nombre in [reg.scientific, *sorted(reg.alias)]:
        for v in vedas_regionales(nombre, comun, familia, vedas):
            cars.setdefault(v.car, v.norma)
    return [f"{car} ({norma})" for car, norma in sorted(cars.items())]


def categoria_veda(mads: str, uicn: str) -> str:
    for etiqueta in (mads, uicn):
        cod = codigo_de(etiqueta)
        if cod in CATEGORIAS_VEDA:
            return cod
    return ""


# ───────────────────────── armado ─────────────────────────
def familias_excluidas() -> set[str]:
    """Familias que no van a GeoGIS (data/manual/familias_excluidas.csv). No
    afecta a las especies que ya están en GeoGIS."""
    if not config.FAMILIAS_EXCLUIDAS_CSV.exists():
        return set()
    return {f["familia"] for f in leer_csv(config.FAMILIAS_EXCLUIDAS_CSV) if f.get("familia")}


def _leer_manual() -> dict[str, dict[str, str]]:
    if not config.MANUAL_CSV.exists():
        escribir_csv(config.MANUAL_CSV, COLUMNAS_MANUAL, [])
    return {norm_especie(f["scientific"]): f for f in leer_csv(config.MANUAL_CSV) if f.get("scientific")}


def _amenaza_geogis(reg: Registro, cambios: dict[str, dict[str, str]]) -> dict[str, str]:
    actual = reg.geogis or {}
    propios = cambios.get(reg.scientific, {})
    return {campo: propios.get(campo, actual.get(campo, "")) for campo in ("uicn", "mads", "cites")}


def _amenaza_nueva(reg: Registro, ind: Indices) -> dict[str, str]:
    a = evaluar(reg.scientific, ind, sorted(reg.alias))
    reg.revisar.extend(a.notas)
    return {"uicn": etiqueta_amenaza(a.uicn), "mads": etiqueta_amenaza(a.mads_final),
            "cites": texto_cites(a.cites)}


def construir(ind: Indices, vedas: Vedas, gbif: dict[str, Taxon]) -> Resultado:
    nombres = nombres_de_fuentes(ind, vedas)
    registros, sugeridos = _unir(nombres, gbif)
    export = leer_export()
    familias_geogis = {e["family"] for e in export}
    dudosos = nombres_dudosos(export)
    cambios = cambios_amenaza(export, ind, alias_por_especie())
    cambios_por_especie: dict[str, dict[str, str]] = {}
    for c in cambios:
        cambios_por_especie.setdefault(c.especie, {})[CAMPO_API[c.campo]] = c.despues
    mapa_fam = _mapa_familias(registros)
    manual = _leer_manual()
    excluidas = familias_excluidas()

    filas = []
    for clave in sorted(registros, key=lambda k: registros[k].scientific):
        reg = registros[clave]
        actual = reg.geogis or {}
        tax = _taxonomia(reg, mapa_fam, familias_geogis)
        if not reg.geogis and tax["family"] in excluidas:
            continue
        if reg.geogis:
            amenaza = _amenaza_geogis(reg, cambios_por_especie)
            if reg.scientific in dudosos:
                reg.revisar.append("nombre dudoso en GeoGIS (posible errata o duplicado)")
            comun, uso, dist = actual["common"], actual["uso"], actual["distribution"]
        else:
            amenaza = _amenaza_nueva(reg, ind)
            origen_comun = next((o for o in PRIORIDAD_COMUN if reg.comunes.get(o)), "")
            comun, uso, dist = reg.comunes.get(origen_comun, ""), "", ""
            reg.revisar.append("nueva: completar uso y distribución"
                               + (f"; nombre común tomado de {origen_comun}, confirmar" if comun
                                  else "; falta nombre común"))
        m = manual.get(clave, {})
        comun, uso, dist = m.get("common") or comun, m.get("uso") or uso, m.get("distribution") or dist
        # Si nadie los puso (ni GeoGIS ni manual.csv), la propuesta de fuentes públicas
        propuesta = propuestas().get(clave, {})
        if not uso and propuesta.get("uso"):
            uso = propuesta["uso"]
            reg.revisar.append("uso propuesto desde ColPlantA, confirmar")
        if not dist and propuesta.get("distribution"):
            dist = propuesta["distribution"]
            reg.revisar.append("distribución propuesta desde ColPlantA, confirmar")
        if tax["family"] and tax["family"] not in familias_geogis:
            reg.revisar.append(f"familia {tax['family']} no existe en GeoGIS: crearla primero")
        nac = _veda_nacional(reg, comun, tax["family"], vedas)
        veda_de = heredables().get(tax["gender"].lower(), {}).get("veda_de", "")
        if not nac and veda_de and Origen.GENERO in reg.origenes:
            # Todas las especies del género en veda, pero la norma las nombra una a una
            nac = veda_nacional(veda_de, "", tax["family"], vedas)
        t = reg.taxon
        filas.append({
            "scientific": reg.scientific, "common": comun, **tax, **amenaza,
            "uso": uso, "distribution": dist,
            "veda": reg.scientific if nac else "",
            "en_geogis": SI if reg.geogis else "",
            "origen": ";".join(sorted(reg.origenes)),
            "alias": ";".join(sorted(reg.alias)),
            "veda_nacional_norma": nac.norma if nac else "",
            "veda_entidad": nac.entidad if nac else "",
            "veda_categoria": categoria_veda(amenaza["mads"], amenaza["uicn"]) if nac else "",
            "vedas_car": "; ".join(_vedas_car(reg, comun, tax["family"], vedas)),
            "familia_en_geogis": SI if tax["family"] in familias_geogis else "",
            "gbif": f"{t.match_type} {t.status}".strip() if t else "",
            "revisar": "; ".join(dict.fromkeys(x for x in reg.revisar if x)),
        })
    return Resultado(filas, cambios, sugeridos, familias_geogis, _generos_conocidos(ind, export))


def guardar(res: Resultado) -> None:
    escribir_csv(config.MAESTRA_CSV, COLUMNAS, res.filas)
    escribir_csv(config.DATA / "sinonimos_sugeridos.csv", COLUMNAS_SUGERIDOS, res.sinonimos_sugeridos)

