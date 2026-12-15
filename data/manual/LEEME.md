# Datos manuales

`manual.csv` es donde tú decides, especie por especie, lo que ninguna fuente trae bien. Como el
repo reemplaza lo que hay en GeoGIS, **los cambios a mano se hacen aquí y no en el admin de
GeoGIS** (lo que cambies allá se sobrescribe en la siguiente corrida):

| Columna | Qué poner |
|---|---|
| `scientific` | Nombre científico, igual que en `data/maestra.csv` |
| `common` | Nombre común que debe quedar en GeoGIS |
| `uso` | `Actividades productivas`, `Uso cultural`, `Otro`, `Subsistencia` o `Cultivo` |
| `distribution` | `Cosmopolita`, `Casi endémica`, `Restringida` o `Endémica` |
| `nota` | Lo que quieras recordar (no va a GeoGIS) |

Deja en blanco lo que no quieras cambiar. Después corre `python -m especies todo`.
