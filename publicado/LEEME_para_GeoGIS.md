# Contrato: cómo GeoGIS lee las especies de este repositorio

Para: Camilo / desarrollo de GeoGIS. De: Miguel Beltrán (Forestal, Unergy).

Este repositorio es la **fuente de verdad** de la información de especies de Unergy.
La idea es que GeoGIS se actualice solo desde aquí, con una tarea diaria, en vez de
digitar especie por especie. Miguel sigue pudiendo crear y editar especies a mano en
el admin: la tarea no debe pisar lo manual.

## Archivos (carpeta `publicado/`, rama `main`)

URL cruda: `https://raw.githubusercontent.com/mabeltrang/geogis_species/main/publicado/<archivo>`
(el repo es público hoy; si pasa a privado, se lee con un token de solo lectura).

CSV en UTF-8 con BOM, separados por coma, primera fila = nombres de campo.

### `especies_geogis.csv`: una fila por especie

Mismos nombres de campo que la API `/forest/specie/`:

| Campo | Contenido |
|---|---|
| `scientific` | Nombre científico (llave) |
| `common` | Nombre común |
| `division`, `clase`, `order`, `gender` | Taxonomía |
| `family` | **Nombre** de la familia (no el id). Buscar el id en `family-specie` por nombre |
| `cites` | `No aplica`, `Apéndice I`, `Apéndice II`, `Apéndice III` |
| `uicn`, `mads` | Texto exacto del desplegable, ej. `Vulnerable (VU)`. `uicn` puede venir vacío (sin dato) |
| `uso`, `distribution` | Texto exacto del desplegable; pueden venir vacíos |
| `veda` | Nombre científico de la "Prohibited specie" que le corresponde, o vacío |

### `vedas_geogis.csv`: vedas nacionales, formato "Prohibited species"

`scientific, synonymous, category, level, entity, validity`. Por ahora solo trae vedas
**nacionales** (`level = NAC`, `validity = IND`). `category` puede venir vacío cuando la
especie no tiene categoría de amenaza conocida.

### `familias_geogis.csv`: familias que usan las especies

`name, existe_en_geogis, especies`. Las que tienen `existe_en_geogis` vacío hay que crearlas
antes de crear sus especies.

## Qué debe hacer la tarea diaria

1. **Vedas primero:** por cada fila de `vedas_geogis.csv`, crear la Prohibited specie si no
   existe; si existe, actualizar sus campos.
2. **Especies:** por cada fila de `especies_geogis.csv`:
   - **Si la especie no existe en GeoGIS:** crearla con todos los campos.
   - **Si ya existe:**
     - actualizar **solo los campos automáticos**: `division`, `clase`, `order`, `gender`,
       `family`, `uicn`, `mads`, `cites` y `veda`;
     - llenar `common`, `uso` y `distribution` **solo si están vacíos** en GeoGIS (los decide
       Miguel a mano);
     - si un campo automático viene vacío en el CSV, no borrar lo que ya hay.
3. **Nunca borrar** especies, familias ni vedas.
4. Si la familia no existe, **no crear la especie**: reportarla.
5. **Guardar un registro** de cada corrida: qué se creó, qué campos cambiaron (valor antes →
   valor después) y qué se saltó y por qué.

## Pendientes que necesitamos que nos confirmes

- Si la API puede **crear familias**, o se crean solo en el admin.
- Cómo representar las **vedas por CAR**: una especie puede estar vedada en varias CAR, pero
  hoy la especie tiene un solo campo `veda` y la Prohibited specie se identifica por nombre
  científico. **Propuesta** (ya probada en el simulado, `simulador_geogis/forest/models.py`,
  modelo `VedaCar`): una tabla nueva con una fila por CAR y por nombre de la norma, enlazada
  a `Corporation` y, cuando aplica, a `Specie`. El repo ya publica los datos:
  - `corporaciones_geogis.csv`: las 34 CAR (`nomenclature`, `name`, `nit`).
  - `vedas_car_geogis.csv`: 399 vedas. Columnas: `car` (nomenclatura), `fragmento` (el nombre
    tal como aparece en la norma), `alcance` (`especie`, `genero`, `familia` u `otro` = nombre
    antiguo o común), `scientific` (la especie del catálogo, si aplica), `nombre_comun`,
    `norma`, `tipo`, `nota`. Clave única: `car` + `fragmento`.
- El acceso por script: hoy Cloudflare bloquea las llamadas desde Python (error 1010). ¿Qué
  encabezado o herramienta está permitido?
- La API key que se compartió en capturas de pantalla debe rotarse.
