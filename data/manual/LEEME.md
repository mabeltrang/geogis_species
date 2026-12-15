# Datos manuales

`manual.csv` es donde tú decides, especie por especie, lo que ninguna fuente trae bien:

| Columna | Qué poner |
|---|---|
| `scientific` | Nombre científico, igual que en `data/maestra.csv` |
| `common` | Nombre común que debe quedar en GeoGIS |
| `uso` | `Actividades productivas`, `Uso cultural`, `Otro`, `Subsistencia` o `Cultivo` |
| `distribution` | `Cosmopolita`, `Casi endémica`, `Restringida` o `Endémica` |
| `nota` | Lo que quieras recordar (no va a GeoGIS) |

Deja en blanco lo que no quieras cambiar. Después corre `python -m especies todo`.
