"""Comandos del repo de especies. Uso:  python -m especies <comando>

  verificar    Recalcula los cambios de amenaza de las 225 especies de GeoGIS y
               los compara con semilla/cambios_mads_cites_57.csv.
  gbif         Consulta en GBIF la taxonomía de todos los nombres (usa caché:
               data/taxonomia_gbif.csv). Necesita internet.
  generos      Calcula qué géneros heredan amenaza o veda a sus "Genero sp" (todas
               sus especies de Colombia amenazadas, o todo el género en veda nacional)
               y escribe data/generos_colombia.csv. Necesita internet.
  usos         Propone uso y distribución desde ColPlantA (y el Catálogo de Plantas de
               Colombia para las endémicas) y escribe data/uso_distribucion.csv. Solo se
               usan donde no hay nada. Necesita internet, unos 20 minutos.
  maestra      Arma data/maestra.csv uniendo GeoGIS, MADS, zona de vida y vedas.
  publicar     Genera publicado/ (lo que GeoGIS lee) y salidas/ (Excel de
               cambios para copiar a mano y vedas por CAR).
  todo         maestra + publicar (usa la caché de GBIF; corre 'gbif' antes si
               agregaste especies).
  vedas-desde-compensacion RUTA
               Regenera data/vedas/*.csv desde config/vedas.py del repo de
               compensación. Sobrescribe los CSV.
"""
import argparse
import logging
import sys
from pathlib import Path

from especies import config, gbif, generos, maestra, publicar, uso_distribucion
from especies.archivos import leer_csv
from especies.cambios import cambios_amenaza
from especies.fuentes import cargar_indices
from especies.geogis import alias_por_especie, leer_export
from especies.vedas import cargar as cargar_vedas
from especies.vedas import extraer_de_compensacion


def cmd_verificar(_: argparse.Namespace) -> None:
    calc = {(c.especie, c.campo, c.antes, c.despues)
            for c in cambios_amenaza(leer_export(), cargar_indices(), alias_por_especie())}
    esperado = {(f["especie"], f["campo"], f["GeoGIS hoy"], f["pasaría a"])
                for f in leer_csv(config.CAMBIOS_ESPERADOS_CSV)}
    print(f"Calculados: {len(calc)} cambios en {len({c[0] for c in calc})} especies. "
          f"Esperados: {len(esperado)} en {len({e[0] for e in esperado})}.")
    for titulo, filas in (("Faltan", esperado - calc), ("De más", calc - esperado)):
        for f in sorted(filas):
            print(f"  {titulo}: {f[0]} | {f[1]}: {f[2]} -> {f[3]}")


def cmd_gbif(_: argparse.Namespace) -> None:
    nombres = [n.nombre for n in maestra.nombres_de_fuentes(cargar_indices(), cargar_vedas())]
    consultados, fallidos = gbif.completar_cache(nombres)
    print(f"{consultados} nombres consultados en GBIF ({fallidos} sin respuesta) -> "
          f"{config.TAXONOMIA_GBIF_CSV.relative_to(config.RAIZ)}")


def cmd_generos(_: argparse.Namespace) -> None:
    filas = generos.calcular(cargar_indices(), cargar_vedas())
    generos.guardar(filas)
    heredan = [f for f in filas if f["hereda"]]
    print(f"{len(filas)} géneros con especies en Colombia; {len(heredan)} heredan a su 'Genero sp' "
          f"-> {config.GENEROS_COLOMBIA_CSV.relative_to(config.RAIZ)}")


def cmd_usos(_: argparse.Namespace) -> None:
    nombres = [f["scientific"] for f in leer_csv(config.MAESTRA_CSV)]
    catalogo = {n: generos.distribucion_global(n) for n in nombres}
    filas = uso_distribucion.calcular(nombres, catalogo)
    uso_distribucion.guardar(filas)
    print(f"{len(filas)} especies: {sum(1 for f in filas if f['uso'])} con uso y "
          f"{sum(1 for f in filas if f['distribution'])} con distribución "
          f"-> {config.USO_DISTRIBUCION_CSV.relative_to(config.RAIZ)}")


def _maestra() -> maestra.Resultado:
    res = maestra.construir(cargar_indices(), cargar_vedas(), gbif.leer_cache())
    maestra.guardar(res)
    nuevas = sum(1 for f in res.filas if not f["en_geogis"])
    print(f"Maestra: {len(res.filas)} especies ({len(res.filas) - nuevas} ya en GeoGIS, {nuevas} nuevas) "
          f"-> {config.MAESTRA_CSV.relative_to(config.RAIZ)}")
    return res


def cmd_maestra(_: argparse.Namespace) -> None:
    _maestra()


def cmd_publicar(args: argparse.Namespace) -> None:
    res = _maestra()
    for linea in publicar.publicar(res, cars=args.car):
        print(linea)


def cmd_vedas(args: argparse.Namespace) -> None:
    nac, reg = extraer_de_compensacion(Path(args.ruta))
    print(f"{nac} filas de vedas nacionales y {reg} de vedas por CAR -> data/vedas/")


def main() -> None:
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="python -m especies", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("verificar").set_defaults(f=cmd_verificar)
    s.add_parser("gbif").set_defaults(f=cmd_gbif)
    s.add_parser("generos").set_defaults(f=cmd_generos)
    s.add_parser("usos").set_defaults(f=cmd_usos)
    s.add_parser("maestra").set_defaults(f=cmd_maestra)
    for nombre in ("publicar", "todo"):
        sp = s.add_parser(nombre)
        sp.add_argument("--car", nargs="*", help="CAR para el Excel de vedas (ej. CORANTIOQUIA CDMB); "
                                                  "sin esto, todas")
        sp.set_defaults(f=cmd_publicar)
    v = s.add_parser("vedas-desde-compensacion")
    v.add_argument("ruta", help="ruta a config/vedas.py del repo de compensación")
    v.set_defaults(f=cmd_vedas)
    args = p.parse_args()
    args.f(args)
