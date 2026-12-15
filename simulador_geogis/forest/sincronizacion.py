"""Imita la tarea diaria que GeoGIS haría con publicado/ (contrato en
publicado/LEEME_para_GeoGIS.md). El repo reemplaza la información de GeoGIS:

- Vedas primero: crea o actualiza las Prohibited species.
- Especie nueva: se crea con todo.
- Especie existente: el repo manda en todos los campos (también nombre común, uso
  y distribución). Un dato vacío en el CSV no borra lo que hay.
- Nunca se borra nada: lo que está en GeoGIS y no en el repo queda en el registro
  como "no está en el repo", para revisarlo.
- Familia inexistente: la especie no se crea (salvo `crear_familias`, que imita
  crearla a mano en el admin).
- Si están los archivos: CAR (corporaciones_geogis.csv) y vedas por CAR
  (vedas_car_geogis.csv), creadas o actualizadas por nomenclatura y fragmento.
"""
import csv
from dataclasses import dataclass, field
from pathlib import Path

from django.db import transaction

from forest.models import Corporation, FamilySpecie, ProhibitedSpecie, Specie, VedaCar

CAMPOS_ESPECIE = ["common", "division", "clase", "order", "gender", "uicn", "mads", "cites", "uso", "distribution"]
CAMPOS_VEDA = ["synonymous", "category", "level", "entity", "validity"]
CAMPOS_CON_OPCIONES = ["cites", "uicn", "mads", "uso", "distribution"]
ARCHIVO_ESPECIES = "especies_geogis.csv"
ARCHIVO_VEDAS = "vedas_geogis.csv"
ARCHIVO_CORPORACIONES = "corporaciones_geogis.csv"
ARCHIVO_VEDAS_CAR = "vedas_car_geogis.csv"
CAMPOS_VEDA_CAR = ["alcance", "nombre_comun", "norma", "tipo", "nota"]


class Accion:
    CREADA = "creada"
    ACTUALIZADA = "actualizada"
    SALTADA = "saltada"
    FAMILIA_CREADA = "familia creada"
    VEDA_CREADA = "veda creada"
    VEDA_ACTUALIZADA = "veda actualizada"
    CAR_CREADA = "CAR creada"
    VEDA_CAR_CREADA = "veda por CAR creada"
    VEDA_CAR_ACTUALIZADA = "veda por CAR actualizada"
    NO_ESTA_EN_REPO = "no está en el repo"


@dataclass
class Registro:
    filas: list[tuple[str, str, str, str, str]] = field(default_factory=list)  # especie, acción, campo, antes, después

    def anotar(self, especie: str, accion: str, campo: str = "", antes: str = "", despues: str = "") -> None:
        self.filas.append((especie, accion, campo, antes, despues))

    def contar(self, accion: str) -> int:
        return len({f[0] for f in self.filas if f[1] == accion})


def leer(ruta: Path) -> list[dict[str, str]]:
    with open(ruta, newline="", encoding="utf-8-sig") as f:
        return [{k: (v or "").strip() for k, v in fila.items()} for fila in csv.DictReader(f)]


def _opciones_invalidas(fila: dict[str, str]) -> list[str]:
    malas = []
    for campo in CAMPOS_CON_OPCIONES:
        validas = {v for v, _ in Specie._meta.get_field(campo).choices}
        if fila[campo] and fila[campo] not in validas:
            malas.append(f"{campo} '{fila[campo]}' no es una opción válida")
    return malas


def _sincronizar_vedas(filas: list[dict[str, str]], reg: Registro) -> None:
    existentes = {v.scientific: v for v in ProhibitedSpecie.objects.all()}
    for fila in filas:
        datos: dict[str, str | None] = {c: fila[c] for c in CAMPOS_VEDA}
        datos["synonymous"] = fila["synonymous"] or None
        veda = existentes.get(fila["scientific"])
        if veda is None:
            ProhibitedSpecie.objects.create(scientific=fila["scientific"], **datos)
            reg.anotar(fila["scientific"], Accion.VEDA_CREADA)
            continue
        cambios = {c: v for c, v in datos.items() if v and getattr(veda, c) != v}
        if cambios:
            ProhibitedSpecie.objects.filter(pk=veda.pk).update(**cambios)
            reg.anotar(fila["scientific"], Accion.VEDA_ACTUALIZADA, ", ".join(cambios))


def _familias(filas: list[dict[str, str]], crear: bool, reg: Registro) -> dict[str, FamilySpecie]:
    familias = {f.name: f for f in FamilySpecie.objects.all()}
    if crear:
        for nombre in sorted({f["family"] for f in filas if f["family"]} - set(familias)):
            familias[nombre] = FamilySpecie.objects.create(name=nombre)
            reg.anotar(nombre, Accion.FAMILIA_CREADA)
    return familias


def _crear(fila: dict[str, str], familia: FamilySpecie, reg: Registro) -> None:
    Specie.objects.create(
        scientific=fila["scientific"], family=familia, veda_id=fila["veda"] or None,
        **{c: fila[c] for c in CAMPOS_ESPECIE},
    )
    reg.anotar(fila["scientific"], Accion.CREADA)


def _actualizar(especie: Specie, fila: dict[str, str], familia: FamilySpecie, reg: Registro) -> None:
    cambios: dict[str, object] = {}
    for campo in CAMPOS_ESPECIE:
        if fila[campo] and getattr(especie, campo) != fila[campo]:
            cambios[campo] = fila[campo]
    if especie.family_id != familia.id:
        cambios["family"] = familia
    if fila["veda"] and especie.veda_id != fila["veda"]:
        cambios["veda_id"] = fila["veda"]
    for campo, valor in cambios.items():
        antes = especie.family.name if campo == "family" else getattr(especie, campo) or ""
        despues = valor.name if isinstance(valor, FamilySpecie) else valor
        reg.anotar(especie.scientific, Accion.ACTUALIZADA, campo, str(antes), str(despues))
        setattr(especie, campo, valor)
    if cambios:
        especie.save()


def _sincronizar_corporaciones(filas: list[dict[str, str]], reg: Registro) -> dict[str, Corporation]:
    cars = {c.nomenclature: c for c in Corporation.objects.all()}
    for fila in filas:
        car = cars.get(fila["nomenclature"])
        if car is None:
            cars[fila["nomenclature"]] = Corporation.objects.create(
                nomenclature=fila["nomenclature"], name=fila["name"], nit=fila["nit"])
            reg.anotar(fila["nomenclature"], Accion.CAR_CREADA)
        elif fila["nit"] and not car.nit:
            car.nit = fila["nit"]
            car.save(update_fields=["nit"])
    return cars


def _sincronizar_vedas_car(filas: list[dict[str, str]], cars: dict[str, Corporation], reg: Registro) -> None:
    especies = set(Specie.objects.values_list("scientific", flat=True))
    existentes = {(v.corporation_id, v.fragmento): v for v in VedaCar.objects.all()}
    for fila in filas:
        car = cars.get(fila["car"])
        if car is None:
            reg.anotar(fila["fragmento"], Accion.SALTADA, "", "", f"la CAR {fila['car']} no existe")
            continue
        datos = {c: fila[c] for c in CAMPOS_VEDA_CAR}
        datos["specie_id"] = fila["scientific"] if fila["scientific"] in especies else None
        veda = existentes.get((car.id, fila["fragmento"]))
        if veda is None:
            VedaCar.objects.create(corporation=car, fragmento=fila["fragmento"], **datos)
            reg.anotar(f"{fila['car']} · {fila['fragmento']}", Accion.VEDA_CAR_CREADA)
            continue
        cambios = {c: v for c, v in datos.items() if getattr(veda, c) != v}
        if cambios:
            VedaCar.objects.filter(pk=veda.pk).update(**cambios)
            reg.anotar(f"{fila['car']} · {fila['fragmento']}", Accion.VEDA_CAR_ACTUALIZADA, ", ".join(cambios))


def sincronizar(carpeta: Path, aplicar: bool, crear_familias: bool) -> Registro:
    """Corre la sincronización. Sin `aplicar`, la hace dentro de una transacción
    que se deshace al final (simulacro: muestra lo que haría)."""
    especies_csv = leer(carpeta / ARCHIVO_ESPECIES)
    vedas_csv = leer(carpeta / ARCHIVO_VEDAS)
    reg = Registro()
    with transaction.atomic():
        _sincronizar_vedas(vedas_csv, reg)
        familias = _familias(especies_csv, crear_familias, reg)
        actuales = {e.scientific: e for e in Specie.objects.select_related("family")}
        for fila in especies_csv:
            invalidas = _opciones_invalidas(fila)
            familia = familias.get(fila["family"])
            if invalidas or familia is None:
                motivo = "; ".join(invalidas) or f"la familia {fila['family'] or '(vacía)'} no existe"
                reg.anotar(fila["scientific"], Accion.SALTADA, "", "", motivo)
                continue
            especie = actuales.get(fila["scientific"])
            if especie is None:
                _crear(fila, familia, reg)
            else:
                _actualizar(especie, fila, familia, reg)
        en_repo = {f["scientific"] for f in especies_csv}
        for nombre in sorted(set(actuales) - en_repo):
            reg.anotar(nombre, Accion.NO_ESTA_EN_REPO)
        if (carpeta / ARCHIVO_CORPORACIONES).exists():
            cars = _sincronizar_corporaciones(leer(carpeta / ARCHIVO_CORPORACIONES), reg)
            if (carpeta / ARCHIVO_VEDAS_CAR).exists():
                _sincronizar_vedas_car(leer(carpeta / ARCHIVO_VEDAS_CAR), cars, reg)
        if not aplicar:
            transaction.set_rollback(True)
    return reg
