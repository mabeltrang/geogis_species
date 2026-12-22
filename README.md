# geogis_species

Repositorio de especies de Unergy: la **fuente de verdad** para llenar y mantener el catálogo de
especies de GeoGIS (taxonomía, nombre común, UICN, MADS, CITES, veda, uso y distribución).
Aquí se junta todo lo que ya estaba levantado en la app de compensación y en GeoGIS, y de aquí
sale el archivo que GeoGIS lee.

## Qué hay

| Carpeta / archivo | Qué es |
|---|---|
| `data/fuentes/` | Listados oficiales tal como se descargan: MADS (`especies_amenazadas_co.csv`), UICN, CITES y especies por zona de vida |
| `data/vedas/` | Vedas nacionales y por CAR en CSV (antes estaban en `config/vedas.py`), y la lista de CAR (`corporaciones.csv`). Se editan en Excel |
| `data/sinonimos.csv` | "Este nombre = esta especie de GeoGIS" (revisado a mano) |
| `data/sinonimos_sugeridos.csv` | Sinónimos que propone GBIF, para que los revises y pases a `sinonimos.csv` |
| `data/manual/manual.csv` | Lo que decides tú: nombre común, uso y distribución. Manda sobre todo lo demás |
| `data/manual/familias_excluidas.csv` | Familias que no van a GeoGIS (hoy: orquídeas y bromelias) |
| `data/taxonomia_gbif.csv` | Taxonomía consultada en GBIF (caché) |
| `data/maestra.csv` | **La tabla unificada**: todas las especies con todos sus datos y una columna `revisar` |
| `publicado/` | **Lo que GeoGIS lee**, con el instructivo para Camilo (`LEEME_para_GeoGIS.md`) |
| `salidas/` | Excel para trabajar a mano (no se sube a GitHub; se regenera) |
| `reglas/` | Tus reglas curadas, copiadas sin cambios del repo de compensación |
| `especies/` | El código que lo arma todo |
| `simulador_geogis/` | Copia de práctica de GeoGIS para probar sin tocar el real, con la propuesta de aspecto forestal ([instrucciones](simulador_geogis/README.md)) |
| `semilla/` | Material de arranque: exportación de las 225 especies de GeoGIS, cambios esperados, script original y documentación de la API |

## Cómo se arma

En PowerShell, desde esta carpeta. La primera vez:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r simulador_geogis\requirements.txt
```

Cada vez que cambies una fuente, una veda, un sinónimo o `data/manual/manual.csv`:

```powershell
.\.venv\Scripts\python.exe -m especies todo
```

Si agregaste especies nuevas a alguna fuente, antes corre `gbif` (necesita internet):

```powershell
.\.venv\Scripts\python.exe -m especies gbif
```

Una vez al año, o cuando cambie el listado MADS o las vedas, recalcula qué géneros heredan (necesita
internet, tarda unos minutos):

```powershell
.\.venv\Scripts\python.exe -m especies generos
```

Otros comandos: `verificar` (compara con los 57 cambios esperados), `maestra`, `publicar --car CORANTIOQUIA CDMB`
(Excel de vedas solo de esas CAR). Ayuda: `.\.venv\Scripts\python.exe -m especies -h`.

## Qué produce

- `data/maestra.csv`: unión de GeoGIS (225), MADS (1.130), zona de vida (97) y especies nombradas en vedas,
  sin duplicados (usa sinónimos y el nombre aceptado de GBIF).
- `publicado/especies_geogis.csv`, `vedas_geogis.csv`, `familias_geogis.csv`.
- `salidas/cambios_geogis.xlsx`: "valor actual → valor nuevo" de las especies que ya están en GeoGIS
  (amenaza, taxonomía, veda), más las especies nuevas y las familias que hay que crear.
- `salidas/vedas_por_car.xlsx`: vedas nacionales y una hoja por CAR.

## Reglas (ya decididas)

- **MADS**: si la especie no está en el listado → `No aplica (NA)`.
- **CITES**: la fila de la especie manda sobre la del género (aunque diga NC); los géneros mixtos (II/NC) no
  se heredan.
- **UICN**: si no aparece, no se cambia (el listado tiene huecos).
- **"Genero sp"** (individuo identificado solo a género), como en la app de compensación pero medido en
  Colombia: si **todas** las especies nativas del género en Colombia están amenazadas (MADS), el "Genero sp"
  toma la categoría **más grave**; si todo el género está en veda nacional, lleva la veda. Si solo algunas lo
  están, queda en NA y GeoGIS avisa al armar la geodatabase que hay que identificarlo a especie. UICN siempre
  NA; CITES hereda el género. La lista sale de `python -m especies generos` (consulta en GBIF el Catálogo de
  Plantas y Líquenes de Colombia, sin las exóticas) y queda en `data/generos_colombia.csv`, que puedes
  revisar y corregir a mano en la columna `hereda`.
- **Uso y distribución** los deciden los forestales. Donde no hay nada (ni en GeoGIS ni en
  `data/manual/manual.csv`) se proponen desde ColPlantA (Kew + Universidad Nacional): el uso según las
  categorías de "Useful Plants and Fungi of Colombia" y la distribución según los países donde es nativa
  (solo Colombia: Endémica; Colombia y hasta tres vecinos: Casi endémica; trópico americano: Restringida;
  otros continentes o no nativa: Cosmopolita). Están en `data/uso_distribucion.csv`, con el enlace a la
  fuente; la columna `revisar` de la maestra los marca para confirmar. Si ColPlantA no tiene usos
  registrados, el uso queda vacío. Para recalcular: `python -m especies usos` (internet, ~20 min).
- **Automáticos** (el repo manda): división, clase, orden, género, familia, UICN, MADS, CITES, veda.
  **Manuales** (los decides tú): nombre común, uso, distribución.
- Una especie de GeoGIS nunca se renombra sola; su familia tampoco cambia si ya existe en GeoGIS.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Credenciales

Nunca se guardan en el repo. Se leen de variables de entorno o de un archivo `.env` (que está en `.gitignore`).
