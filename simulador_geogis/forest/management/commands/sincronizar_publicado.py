"""Carga en el simulado lo publicado por el repo (publicado/), como lo haría GeoGIS.

Uso:  python manage.py sincronizar_publicado                    (simulacro, no cambia nada)
      python manage.py sincronizar_publicado --aplicar
      python manage.py sincronizar_publicado --aplicar --crear-familias
"""
import csv
import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from forest.sincronizacion import Accion, sincronizar

CARPETA_POR_DEFECTO = settings.BASE_DIR.parent / "publicado"
CARPETA_REGISTROS = settings.BASE_DIR / "registros"


class Command(BaseCommand):
    help = "Sincroniza especies y vedas desde publicado/ (simulacro salvo --aplicar)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--carpeta", type=Path, default=CARPETA_POR_DEFECTO)
        parser.add_argument("--aplicar", action="store_true", help="escribir de verdad en el simulado")
        parser.add_argument("--crear-familias", action="store_true",
                            help="crear las familias que falten (imita crearlas a mano en el admin)")

    def handle(self, *args: object, **op: object) -> None:
        carpeta = op["carpeta"]
        if not isinstance(carpeta, Path) or not carpeta.exists():
            raise CommandError(f"No encuentro la carpeta {carpeta}")
        aplicar = bool(op["aplicar"])
        reg = sincronizar(carpeta, aplicar, bool(op["crear_familias"]))

        CARPETA_REGISTROS.mkdir(exist_ok=True)
        sello = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        ruta = CARPETA_REGISTROS / f"sincronizacion_{sello}{'' if aplicar else '_simulacro'}.csv"
        with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["especie", "accion", "campo", "antes", "despues"])
            w.writerows(reg.filas)

        for accion in (Accion.VEDA_CREADA, Accion.VEDA_ACTUALIZADA, Accion.FAMILIA_CREADA,
                       Accion.CREADA, Accion.ACTUALIZADA, Accion.SALTADA, Accion.CAR_CREADA,
                       Accion.VEDA_CAR_CREADA, Accion.VEDA_CAR_ACTUALIZADA, Accion.NO_ESTA_EN_REPO):
            self.stdout.write(f"  {accion}: {reg.contar(accion)}")
        estado = "Aplicado en el simulado." if aplicar else "Simulacro: no se cambió nada. Repite con --aplicar."
        self.stdout.write(self.style.SUCCESS(f"{estado} Detalle -> registros/{ruta.name}"))
