"""Lectura y escritura de CSV en un solo formato (UTF-8 con BOM, para que Excel
muestre bien las tildes)."""
import csv
from collections.abc import Iterable, Mapping
from pathlib import Path

ENCODING = "utf-8-sig"


def leer_csv(ruta: Path) -> list[dict[str, str]]:
    with open(ruta, newline="", encoding=ENCODING) as f:
        return [{(k or "").strip(): (v or "").strip() for k, v in fila.items()}
                for fila in csv.DictReader(f)]


def escribir_csv(ruta: Path, columnas: list[str], filas: Iterable[Mapping[str, object]]) -> int:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(ruta, "w", newline="", encoding=ENCODING) as f:
        # Fin de línea "\n", como los CSV que ya están en GitHub: así un cambio no reescribe el archivo entero
        w = csv.DictWriter(f, fieldnames=columnas, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for fila in filas:
            w.writerow({c: "" if fila.get(c) is None else fila.get(c) for c in columnas})
            n += 1
    return n
