# geogis_species

Repositorio de especies de Unergy: la fuente de verdad para llenar y mantener el catálogo
de especies de GeoGIS (taxonomía, nombre común, UICN, MADS, CITES, veda, uso y distribución).

## Estado

Fase previa: por ahora el repo solo tiene el material de arranque.

- `PROMPT_claude_code_geogis_especies.md`: instrucciones completas del proyecto (objetivo,
  reglas de negocio, arquitectura propuesta y fases).
- `semilla/`: script `sincronizar_geogis.py`, exportación de las 225 especies actuales de GeoGIS,
  cambios MADS/CITES ya calculados, sinónimos y la documentación de la API de GeoGIS.

- `simulador_geogis/`: copia de práctica de GeoGIS (admin de especies + API) para correr en tu PC
  y probar los scripts sin tocar el GeoGIS real. Instrucciones en
  [simulador_geogis/README.md](simulador_geogis/README.md).

## Credenciales

Nunca se guardan en el repo. Se leen de variables de entorno o de un archivo `.env`
(que está en `.gitignore`).
