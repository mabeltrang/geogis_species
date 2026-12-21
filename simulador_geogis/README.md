# GeoGIS simulado (solo en tu PC)

Una copia de práctica del catálogo de especies de GeoGIS: el mismo formulario del admin
("Add Specie") y la misma API (`/forest/specie/`, `/forest/family-specie/`,
`/forest/prohibited-specie/`). Viene cargada con las 225 especies y 54 familias de
`semilla/geogis_actual_225.csv`.

Sirve para probar los scripts **sin tocar el GeoGIS real**. Si algo sale mal, se vuelve a cargar
y queda como nuevo.

> No es el código de GeoGIS: se armó desde el formulario del admin y la documentación de la API.
> Lo que no se sabe del real está marcado como "Supuesto" en el código (ver la lista al final).

## Primera vez (una sola vez)

En PowerShell, desde la carpeta del repo (`Documents\UNERGY\Desarrollo\geogis_species`):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r simulador_geogis\requirements.txt
cd simulador_geogis
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py cargar_semilla
..\.venv\Scripts\python.exe manage.py createsuperuser
```

El último comando te pide un usuario y una contraseña **para el simulado** (inventa unos; no uses
tu clave del GeoGIS real).

## Cada vez que lo quieras usar

```powershell
cd Documents\UNERGY\Desarrollo\geogis_species\simulador_geogis
..\.venv\Scripts\python.exe manage.py runserver
```

Deja esa ventana abierta y entra en el navegador a **http://127.0.0.1:8000/admin/**,
el equivalente de https://geogis.uner.gy/admin/.

Igual que en el real, la dirección sin `/admin/` (http://127.0.0.1:8000/) es la API: sin
credenciales responde un error 401 en JSON ("Autenticacion fallida"). La usan los scripts,
no las personas.

Para apagarlo: `Ctrl + C` en esa ventana.

## Volver a dejarlo como el GeoGIS real

```powershell
..\.venv\Scripts\python.exe manage.py cargar_semilla
```

Borra especies y familias del simulado y vuelve a cargar las 225. Tu usuario del admin se conserva.

## Llenarlo con lo que publica el repo (como lo haría GeoGIS)

Después de `python -m especies todo` en la carpeta del repo:

```powershell
..\.venv\Scripts\python.exe manage.py sincronizar_publicado
..\.venv\Scripts\python.exe manage.py sincronizar_publicado --aplicar --crear-familias
```

El primero es un simulacro (dice qué haría). El segundo crea las especies nuevas y las vedas,
y en las que ya existen reemplaza todos los campos con lo que dice el repo (el repo manda). No
borra nada: lo que esté en el simulado y no en el repo queda en el registro como "no está en el
repo". `--crear-familias` imita que alguien cree a mano en el admin
las familias que faltan; sin él, esas especies se saltan. El detalle de cada corrida queda en
`registros/`.

## Probar el script contra el simulado

Con el simulado encendido, en **otra** ventana de PowerShell, desde la carpeta del repo:

```powershell
$env:GEOGIS_BASE = "http://127.0.0.1:8000"
$env:GEOGIS_JWT = "token-de-prueba-local"
.\.venv\Scripts\python.exe semilla\sincronizar_geogis.py probar
```

`GEOGIS_BASE` es lo que hace que el script hable con el simulado y no con `geogis.uner.gy`.
Esas variables solo duran mientras esa ventana esté abierta.

`probar` y `cargar` ya funcionan. `revisar`, `corregir` y `preparar` todavía necesitan las reglas
del repo de compensación; eso se resuelve en la Fase 0.

## Familias que no están en la lista

Igual que en el real, la Familia es una lista desplegable y la API **no** crea familias. Hay dos
caminos en el admin: el menú **Family species → Add**, o el **+** que aparece al lado del
desplegable de Familia en el formulario de la especie. El script `cargar` avisa
"familia no existe en GeoGIS" y no crea esa especie.

## Aspecto forestal (propuesta para GeoGIS)

Las páginas de especies del simulado tienen el aspecto que se le propone a GeoGIS. Solo
afectaría a especies, familias, vedas y corporaciones; el resto de GeoGIS quedaría igual.

- **Ficha de la especie**: arriba, una etiqueta tipo herbario (familia en mayúsculas,
  nombre científico en cursiva y nombre común) con la escala de la Lista Roja
  (LC · NT · VU · EN · CR · EW · EX) marcada para UICN y MADS, más CITES y veda.
  Debajo, el formulario agrupado en *Taxonomía*, *Estado de conservación* y *Uso y distribución*.
- **Foto de referencia**: la ficha muestra la foto representativa de la especie en iNaturalist,
  con su autor y licencia, y un enlace a su página. La pide el navegador al abrir la ficha (no se
  guarda nada, no necesita clave ni registro). Si iNaturalist no tiene la especie con ese mismo
  nombre, o es un "Género sp.", no sale foto.
- **Vedas por CAR en la ficha**: una etiqueta por cada CAR que veda la especie, contando las
  vedas de su género o su familia completos. En la lista de especies sale "Veda CAR ×n".
- **Lista de especies**: columna *Conservación* con códigos cortos (`UICN VU`, `MADS EN`,
  `CITES II`, `Veda`) para ver de un vistazo qué está amenazado. Nombre científico y
  género en cursiva, como se escriben en botánica.
- **Familias**: cuántas especies tiene cada una y cuántas están amenazadas (VU, EN o CR).
- Títulos en español y colores de bosque, sin degradados.

Archivos (si cambias uno, cambia también la copia en la propuesta para GeoGIS):

| Archivo | Qué hace |
|---|---|
| `forest/static/forest/especies_admin.css` | Colores, letra y diseño de las páginas |
| `forest/species_sheet.py` | Arma la ficha, la escala de la Lista Roja y las insignias |
| `forest/templates/admin/forest/specie/change_form.html` | La ficha de herbario sobre el formulario |

## Pruebas automáticas

```powershell
..\.venv\Scripts\python.exe manage.py test forest
```

## Supuestos (confirmar con el GeoGIS real / Camilo)

- El nombre científico es la llave de la especie y de la veda (la API no muestra `id`).
- `veda` es una referencia a una "Prohibited specie" y se envía como su nombre científico.
- Búsqueda: `scientific_name` exacto (sin importar mayúsculas), `common_name` parcial.
- Nivel de veda solo `NAC` / `INT`; falta saber cómo se representan las vedas por CAR.
- **"Vedas por CAR (propuesta)" no existe en el GeoGIS real**: es la propuesta para Camilo.
  En Corporations, cada CAR muestra sus vedas, y en "Vedas por CAR" se filtran por CAR.
- La categoría de una veda puede quedar vacía (cuando la especie no tiene categoría conocida).
- Los campos de Corporations (nomenclatura, nombre, NIT) y su relación con las vedas.
- "Forest engineers" no se replicó: no tiene que ver con especies.
- No simula el bloqueo de Cloudflare.
