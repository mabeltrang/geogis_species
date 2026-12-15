# Prompt para Claude Code: repo "geogis-especies"

> Copia TODO este archivo como primer mensaje en Claude Code, dentro de una carpeta vacía
> (la del repo nuevo). Los archivos de la carpeta `semilla/` del zip van junto a este archivo.
> Estado de la información: 15 de diciembre de 2026.

---

## 0. Quién soy y cómo quiero que trabajes

Soy Miguel Beltrán, **ingeniero forestal de Unergy, no desarrollador de software**. Hablo español.
Necesito instrucciones claras, en pasos pequeños, y que me expliques en palabras simples qué vas
a hacer antes de hacerlo. Reglas de trabajo:

- Antes de tocar nada importante, dime el plan en pocas líneas y espera mi "ok".
- No hagas nada irreversible (borrar archivos, reescribir historia de git, escribir en GeoGIS real)
  sin que yo lo confirme en ese momento.
- **Nunca me pidas que pegue claves, tokens o contraseñas en el chat ni en archivos del repo.**
  Las credenciales se leen de variables de entorno o de un `.env` que está en `.gitignore`.
- Trabajo en Windows (PowerShell, Python 3.12; `pip` no está en el PATH: se usa `python -m pip`).
  También tengo GitHub Codespaces. Dame comandos que funcionen en PowerShell.
- Si el plugin/skills `unergy-standards` está disponible, respeta sus reglas (AGENTS.md,
  docs/ARCHITECTURE.md, `.env.example`, secretos, tipos).
- Haz commits pequeños y con mensajes claros, pero solo cuando yo lo autorice. Explícame git
  con palabras simples si hace falta.

## 1. Objetivo

Crear un **repositorio nuevo y propio de especies** (`geogis-especies`) que sea la **fuente de verdad**
de la información de especies de Unergy, de modo que **GeoGIS** (el sistema Django de Unergy,
catálogo en `https://geogis.uner.gy/forest/specie/`, admin en `https://geogis.uner.gy/admin/forest/specie/`)
se llene y se mantenga con esa información en vez de digitar las especies una por una.

Requisitos:

1. El repo contiene datos completos y correctos por especie: taxonomía (división, clase, orden,
   género, familia), nombre común, estado de amenaza UICN, MADS y CITES, veda, uso y distribución.
2. GeoGIS debe poder **conectarse a ese repo** (leer un archivo publicado en él) y/o yo puedo
   **empujar los datos a GeoGIS** con un script por la API. Hay que dejar listos ambos caminos
   (ver sección 5) porque hoy hay un bloqueo de acceso por resolver.
3. **Yo debo poder seguir agregando y editando especies a mano en GeoGIS.** Lo automático no
   debe pisar lo manual (ver sección 7).
4. Debe **avisar las especies que faltan**: dada una lista de nombres (del inventario o del bot),
   decir cuáles no están en GeoGIS y proponer su ficha completa.
5. Más adelante un bot que genera la GDB de aprovechamientos leerá especies y amenaza desde GeoGIS.
   **El bot no se hace ahora.** Solo asegúrate de que los datos queden bien.
6. Fuera de alcance: fotos de especies. Esto es solo información de especies.

## 2. Qué ya existe (semilla)

Repo público de origen: `https://github.com/mabeltrang/analisis-compensacion-forestal`
(app Streamlit de planes de compensación biótica). **No lo modifiques.** Lo usamos como fuente:

- `config/especies_amenazadas_co.csv`: lista MADS (solo CR, EN, VU; ~1.130 filas).
- `config/Listado_UICN.csv`: UICN, ~76.839 filas. **Es parcial**: tiene huecos (ej. *Leucaena
  leucocephala*, que es LC, no aparece) y nombres nuevos (ej. *Neltuma juliflora*, no *Prosopis juliflora*).
- `config/Listado_CITES.csv`: CITES con filas de especie y de género; `CurrentListing` puede ser
  `II`, `III`, `I`, `NC` (no listada) o mixto como `II/NC`.
- `config/nombres.py` (`norm_especie`, `es_indeterminado`), `config/generos_alta_amenaza.py`,
  `config/generos_cites_excluidos.py`, `config/vedas.py` (`consultar_veda`, `VEDAS_NACIONALES`,
  `VEDAS_REGIONALES` por CAR, solo especies maderables), `core/inventario.py::_cargar_indices()`
  (construye los índices de amenaza).
- Yo descargué esos CSV de las páginas oficiales vigentes. **Confío en ellos más que en lo que hoy
  hay en GeoGIS**: GeoGIS se corrige con ellos, no al revés.

En la carpeta `semilla/` te dejo:

| Archivo | Qué es |
|---|---|
| `sincronizar_geogis.py` | Script CLI ya probado contra un GeoGIS simulado: comandos `probar`, `revisar`, `preparar`, `cargar`, `corregir`. Úsalo como base, no lo tires. |
| `sinonimos_geogis.csv` | Alias `alias,nombre_geogis` (ej. `Neltuma juliflora,Prosopis juliflora`). |
| `geogis_actual_225.csv` | Exportación de las 225 especies que hoy tiene GeoGIS (columnas: nombre, comun, div, clase, orden, genero, cites, uicn, mads, uso, dist, fam). Sirve para trabajar sin API. |
| `cambios_mads_cites_57.csv` | Cambios ya calculados (57 especies, 60 cambios) de MADS y CITES. |
| `GeoGIS_API_Documentation.md` | Documentación de la API que me pasó Camilo. |

Clona o copia desde el repo de origen los CSV y los módulos de `config/` que hagan falta
(sin modificar el original) y mételos en el repo nuevo en `data/fuentes/` y `reglas/`.

## 3. GeoGIS: lo que sé

**API** (`https://geogis.uner.gy`, documentación en `semilla/`). Paginación `page`, `page_size`.

- `GET/POST /forest/specie/`, `PUT/PATCH /forest/specie/{scientific}/` (nombre científico codificado en URL).
  Campos: `scientific` (único), `common` (obligatorio), `division`, `clase`, `order`, `gender` (género),
  `cites`, `uicn`, `mads`, `uso`, `distribution`, `family` (**entero**, FK obligatorio), `veda` (texto o null).
- `GET /forest/family-specie/` → `{id, name}`. **No hay creación documentada**: una especie de una familia
  que GeoGIS no tiene no se puede crear hasta que se cree la familia (pendiente preguntar a Camilo).
- `GET /forest/prohibited-specie/` → vedas: `scientific, synonymous, category, level (NAC/INT), entity, validity`.
  En el admin, el formulario "Prohibited specie" tiene: nombre científico, sinónimos, categoría de amenaza,
  nivel de la veda, entidad que establece la veda, vigencia. Solo se documenta GET.
- En el admin existe la tabla **Corporations** con 41 CAR/autoridades (id, nomenclatura como CAR, CAM,
  CARDER, CDMB…, nombre, NIT). Quiero **vedas por CAR**, como las tengo en `config/vedas.py`. Aún no sé si
  el campo "entidad" de la veda puede ser una de esas corporaciones.

**Textos EXACTOS de los desplegables** (la documentación de la API se equivoca en algunos; estos son los reales):

- UICN y MADS: `Peligro crítico (CR)`, `Peligro (EN)`, `Vulnerable (VU)`, `Casi amenazado (NT)`,
  `Preocupación menor (LC)`, `Datos insuficientes (DD)`, `No evaluado (NE)`, `No aplica (NA)`.
- CITES: `No aplica`, `Apéndice I`, `Apéndice II`, `Apéndice III` (I y III presumidos).
- Uso: `Actividades productivas`, `Uso cultural`, `Otro`, `Subsistencia`, `Cultivo`.
- Distribución: `Cosmopolita`, `Casi endémica`, `Restringida`, `Endémica`.

**Autenticación**: JWT por un servicio de auth aparte (`POST {AUTH_URL}/auth/login/` con
`{username,password}` → `{access, refresh}`); la URL de ese servicio no la tengo. Camilo ("Cami") me
dio una API key. Según la documentación, la `X-API-Key` es solo para los shapefiles. **Esa llave se
expuso en capturas de pantalla: no la escribas en ningún lado y recuérdame pedirle a Cami que la rote.**
Lee `GEOGIS_API_KEY` / `GEOGIS_JWT` / `AUTH_URL + GEOGIS_USER + GEOGIS_PASSWORD` de variables de entorno.

**Bloqueo actual (importante)**: toda llamada a `GET /forest/specie/` desde Python (urllib) devuelve
**403, Cloudflare error 1010: "blocked access based on your browser's signature"**, tanto desde
Codespaces como desde mi PC. Es bloqueo del cliente, no de la llave. Le escribí a Cami para que lo habilite
o me diga con qué herramienta/encabezado llama ella. **No evadas el bloqueo** (por ejemplo, no hagas que el
script se haga pasar por Chrome) sin que Cami lo autorice. Si ella indica un encabezado o User-Agent
permitido, agrégalo como variable de entorno configurable. Pregúntame primero en qué estado está esto.

## 4. Arquitectura propuesta del repo

```
geogis-especies/
  README.md                      # explicación simple para un no programador
  CLAUDE.md / AGENTS.md          # reglas para agentes (resume secciones 0, 6, 7)
  .env.example                   # nombres de variables, sin valores
  .gitignore                     # incluye .env, respaldos, archivos de trabajo
  data/
    fuentes/                     # CSV oficiales (MADS, UICN, CITES) tal como los descargo
    vedas/                       # vedas por CAR y nacionales, en CSV (no en código)
    sinonimos.csv                # alias,nombre_geogis
    manual/                      # lo que yo decido a mano: uso, distribución, comunes
  publicado/
    especies_geogis.csv          # EL archivo que GeoGIS lee (contrato en sección 5)
    LEEME_para_GeoGIS.md         # contrato para el desarrollador de GeoGIS
  scripts/ (o src/)
    geogis.py                    # CLI: probar, revisar, preparar, cargar, corregir, faltantes, publicar
  reglas/                        # nombres.py, generos_alta_amenaza.py, etc.
  tests/                         # pruebas con GeoGIS y GBIF simulados
  docs/ARCHITECTURE.md
```

Mantén la lógica en Python estándar y pocas dependencias (idealmente solo `pandas` y `openpyxl` si
hacen falta). El script de la semilla usa la biblioteca estándar y `openpyxl` (para el Excel), **pero**
su función `_cargar_reglas()` importa `core.inventario` del repo de compensación, que arrastra
`streamlit`, `earthengine-api`, `pandas` y `numpy`. **No dependas de `streamlit` ni `earthengine-api`
en el repo nuevo**: reescribe esos índices de amenaza de forma independiente y verifica que den los mismos resultados.

## 5. Dos caminos para que GeoGIS se llene (diseña ambos)

**Camino A: GeoGIS lee del repo (el ideal).** El script `publicar` genera `publicado/especies_geogis.csv`
con **exactamente las columnas y textos de GeoGIS** (sección 3) y `LEEME_para_GeoGIS.md`, que le explica
a Camilo/el desarrollador cómo programar una tarea diaria que:
1. Lee el CSV desde la URL cruda del repo (si el repo es privado, con un token de solo lectura).
2. Para cada fila: si la especie no existe, la crea; si existe, actualiza **solo** los campos
   automáticos (taxonomía, `uicn`, `mads`, `cites`, `veda`) y completa `common`, `uso`, `distribution`
   solo si están vacíos en GeoGIS. Nunca borra especies y nunca toca campos manuales ya llenos.
3. Registra qué cambió y reporta especies con familia inexistente.

**Camino B: yo empujo por la API** con el script (`corregir`/`cargar`), cuando Cloudflare lo permita.

**Camino C (sin API, siempre disponible)**: generar un Excel/CSV con "especie, campo, valor actual →
valor nuevo" para que yo lo copie en el admin de GeoGIS a mano. Útil mientras el bloqueo siga.

## 6. Reglas de negocio de amenaza (ya decididas, no las reinventes)

- **MADS**: el CSV solo lista CR/EN/VU. Si la especie **no aparece** → `No aplica (NA)`. (`LC`, `NE` no son
  valores válidos de MADS: hoy hay unas 9 especies con MADS "LC" que deben pasar a NA. *Dalbergia retusa*
  está como CR en GeoGIS pero no está en el CSV MADS: pasa a NA, ya lo verifiqué.)
- **CITES**: si la especie no aparece en el CSV → `No aplica`. **La fila de la especie manda sobre la del
  género**, incluso si dice `NC`. Si el género tiene listados mixtos (`II/NC`), NO se hereda al resto de
  especies del género. (Ejemplo: *Pterocarpus officinalis* es NC aunque el género sea II. Hay un posible
  error latente en `core/inventario.py` del repo de compensación donde un `NC` de especie es pisado por
  el `II/NC` del género: repórtamelo en un archivo aparte, no lo cambies allá.)
- **UICN**: si la especie **no aparece** en el CSV, **no se cambia** el dato de GeoGIS (el CSV es parcial).
  Nunca poner `No evaluado` por ausencia, salvo que yo lo pida con una opción explícita. Para los huecos
  (~34 especies) se usará después un respaldo: nombre aceptado por GBIF y, si no, la API de la UICN
  (token gratuito `IUCN_API_TOKEN`, v4).
- **Nombres solo de género** (`Genero sp`, `Miconia sp1`): UICN `No aplica (NA)`, MADS `No aplica (NA)`,
  salvo que el género esté en `generos_alta_amenaza` con amenaza distinta de LC (entonces MADS toma la del
  género); CITES hereda el listado del género. Estos nombres no se "corrigen a ciegas".
- "No aplica" en amenaza sirve cuando el nombre solo llega a género, a menos que el género completo esté en peligro.
- **Sinónimos**: `data/sinonimos.csv` dice "este nombre de mis CSV = esta especie de GeoGIS". Al comparar,
  una especie de GeoGIS se busca con su nombre y con todos sus alias. `preparar` consulta GBIF: si el
  nombre buscado es sinónimo de uno ya cargado, no duplica y anota el alias.

## 7. Campos automáticos vs manuales

- **Automáticos (el repo manda)**: `division`, `clase`, `order`, `gender`, `family`, `uicn`, `mads`,
  `cites`, `veda`.
- **Manuales (los decido yo en GeoGIS o en `data/manual/`)**: `uso` y `distribution` (ninguna fuente
  los trae; hoy se llenan a mano; si quiero reglas por género te las doy), `common` (nombre común;
  GBIF trae comunes en español como sugerencia, pero cuidado con los comunes de Colombia).
- Al crear especies nuevas puedes sugerir `common` desde GBIF, marcado como "a confirmar".

## 8. Taxonomía con GBIF (sin clave)

API pública `https://api.gbif.org/v1`: `species/match?name=...&kingdom=Plantae` (aceptar solo `matchType=EXACT`
para completar automáticamente; lo demás va a revisión), resolver sinónimos con `acceptedUsageKey`,
`species/{key}/vernacularNames?limit=50` (idioma `spa`). Mapa: `phylum` → División, `class` → Clase,
`order` → Orden, `genus` → Género, `family` → Familia (debe existir en `family-specie`; si no, marcar
"crear familia primero"). Desde el entorno de Claude Code en la nube GBIF puede estar bloqueado;
pruébalo en mi PC.

## 9. Vedas por CAR

Las vedas de `config/vedas.py` son por CAR y **solo de especies maderables**. Quiero:
(a) sacarlas del código a `data/vedas/*.csv` (CAR, norma, especie, sinónimos, categoría, nivel, vigencia);
(b) poder **descargar en Excel las vedas de las CAR que yo seleccione**;
(c) definir cómo se representan en GeoGIS **cuando Camilo responda** si la "entidad" de la veda puede ser
una Corporation y cómo se llena el campo `veda` de la especie. Hasta entonces, déjalo preparado pero sin empujar.

## 10. Seguridad (obligatorio)

- Simulacro (dry-run) por defecto; solo escribe con `--aplicar`.
- Antes de cualquier PATCH/POST masivo, guarda un respaldo JSON de las especies actuales (`respaldo_geogis_AAAAMMDD.json`).
- Opción `--solo "Nombre científico"` para probar con una sola especie.
- `cargar` **nunca sobrescribe** una especie existente; `corregir` solo cambia un campo cuando el CSV
  trae un valor explícito (las ausencias siguen las reglas de la sección 6 y solo con `--csv-completo`).
- Sin credenciales en el repo, en logs ni en mensajes de error. `.gitignore` con `.env`, respaldos y archivos de trabajo.
- Mensajes de error y de ayuda en español simple.

## 11. Problemas conocidos en los datos de GeoGIS (225 especies)

- **Duplicados/erratas de nombre**: *Astronium graveloens* / *graveolens*; *Platymiscium pinatum* /
  *pinnatum*; *Handroanthus ochracea* / *ochraceus*; *Muellera sanctaemarthae* / *sanctae-marthae*.
- **Duplicados por cambio de nombre aceptado (ambos están cargados)**: *Pereskia guamacho* /
  *Leuenbergeria guamacho*; *Caesalpinia coriaria* / *Libidibia coriaria*; *Bulnesia arborea* /
  *Plectrocarpa arborea* (otras fuentes usan *Gonopterodendron arboreum*). Hay que decidir cuál conservar
  (lo decido yo) porque el bot podría tomar cualquiera.
- **Género mal escrito en el campo `gender`**: `Caesaria` (Casearia), `Spondia` (Spondias), `Vochisia`
  (Vochysia), `Zanthoxylim` (Zanthoxylum); y géneros desactualizados (`Pereskia`, `Caesalpinia`, `Bulnesia`).
- *Miconia sp1* y *sp2* son morfoespecies, están bien.
- Los alias ya revisados están en `semilla/sinonimos_geogis.csv`.

## 12. Entregables por fases (confirma cada fase conmigo)

**Fase 0, base del repo.** Estructura, README en español simple, `.env.example`, `.gitignore`, copia de fuentes y
semilla, pruebas que corren sin internet. Criterio: yo puedo correr `python -m pytest` y los comandos de ayuda.

**Fase 1, tabla maestra sin API.** A partir de `geogis_actual_225.csv` y los CSV, generar `data/maestra.csv` y
el Excel/CSV "valor actual → valor nuevo" (Camino C) aplicando la sección 6. Criterio: los cambios de
MADS y CITES coinciden con `cambios_mads_cites_57.csv` (57 especies, 60 cambios); los alias de
`sinonimos.csv` pueden sumar algunos cambios de UICN (por ejemplo *Libidibia coriaria*: NE → LC).

**Fase 2, `publicado/` y `LEEME_para_GeoGIS.md`** (Camino A) con el contrato de la sección 5, listo para
enviarle a Camilo.

**Fase 3, API** (Camino B): `probar`, `corregir`, `cargar` con las reglas de seguridad, cuando se resuelva
el bloqueo de Cloudflare. Primera prueba real: `corregir --solo "Tectona grandis" --aplicar`.

**Fase 4, `faltantes`**: recibe un CSV/Excel con nombres de especies y devuelve cuáles no están en GeoGIS,
con ficha propuesta (GBIF + reglas) y qué campos requieren mi revisión.

**Fase 5, vedas por CAR** (sección 9) y respaldo UICN para huecos (GBIF aceptado, luego API UICN).

## 13. Primer paso ahora mismo

1. Lee este archivo y la carpeta `semilla/`. Dime en 5 líneas cómo entendiste el objetivo y si algo
   de lo que escribí se contradice con lo que ves en los archivos.
2. Pregúntame **el estado actual** de lo de Camilo (acceso por API, bloqueo de Cloudflare, URL del login).
3. Propón el plan de la Fase 0 y espera mi "ok" antes de crear nada.
