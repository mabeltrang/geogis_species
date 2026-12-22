# Instructivo para GeoGIS: especies y vedas desde este repositorio

**Para:** Camilo (desarrollo de GeoGIS) · **De:** Miguel Beltrán (Forestal, Unergy)

## En resumen

Este repositorio es la **fuente de verdad** de la información de especies de Unergy:
taxonomía, amenaza (UICN, MADS, CITES) y vedas, unificadas desde los listados oficiales,
GBIF y lo que ya teníamos levantado en Forestal. Hoy son **1.030 especies**: las 225 que ya
están en GeoGIS y 805 nuevas.

**Esta base reemplaza la información de especies que hoy tiene GeoGIS.** A partir de ahora,
las especies, sus datos y sus vedas se mantienen en este repo, y GeoGIS los toma de aquí.
Las 225 especies actuales ya están incluidas, con su nombre común, uso, distribución y veda
tal como están hoy en GeoGIS, así que no se pierde nada al reemplazar.

Te pedimos dos cosas:

| | Qué | ¿Toca el código de GeoGIS? |
|---|---|---|
| **Parte 1** | Una **tarea diaria** que lea los CSV de `publicado/` y actualice especies, familias y vedas nacionales | Solo agregar la tarea. Usa las tablas que ya existen |
| **Parte 2** | Una **tabla nueva de vedas por CAR**, visible en el admin dentro de cada Corporation y con filtro por CAR | Sí: modelo, migración, admin y API |

Las dos partes ya funcionan en una **copia de práctica de GeoGIS** que está en este mismo
repo (`simulador_geogis/`, ver [Cómo probarlo](#cómo-probarlo-antes-de-tocar-geogis)). El
código que aparece en este instructivo sale de ahí.

---

## Parte 1: la tarea diaria que lee los datos

### Archivos

Carpeta `publicado/`, rama `main`. URL cruda de cada archivo:

```
https://raw.githubusercontent.com/mabeltrang/geogis_species/main/publicado/<archivo>
```

El repo es público hoy. Si pasa a privado, se lee con un token de GitHub de solo lectura,
guardado como variable de entorno (nunca en el código).

Formato: CSV en UTF-8 con BOM (`encoding="utf-8-sig"` en Python), separado por comas, con
los nombres de campo en la primera fila.

| Archivo | Qué trae | Filas hoy |
|---|---|---|
| `especies_geogis.csv` | Una fila por especie, con los mismos campos de `/forest/specie/` | 1.030 |
| `familias_geogis.csv` | Las familias que usan las especies, y si ya existen en GeoGIS | 108 (54 por crear) |
| `vedas_geogis.csv` | Vedas nacionales, en el formato de "Prohibited species" | 14 |
| `corporaciones_geogis.csv` | Las CAR (Parte 2) | 34 |
| `vedas_car_geogis.csv` | Vedas por CAR (Parte 2) | 399 |

#### `especies_geogis.csv`

| Campo | Contenido |
|---|---|
| `scientific` | Nombre científico. Es la llave |
| `common` | Nombre común (puede venir vacío) |
| `division`, `clase`, `order`, `gender` | Taxonomía |
| `family` | **Nombre** de la familia, no el id. El id se busca por nombre en `FamilySpecie` |
| `cites` | `No aplica`, `Apéndice I`, `Apéndice II` o `Apéndice III` |
| `uicn`, `mads` | El texto exacto del desplegable, por ejemplo `Vulnerable (VU)`. `uicn` puede venir vacío (sin dato) |
| `uso`, `distribution` | El texto exacto del desplegable. Pueden venir vacíos |
| `veda` | Nombre científico de la Prohibited specie que le corresponde, o vacío |

#### `familias_geogis.csv`

`name, existe_en_geogis, especies`. Las filas con `existe_en_geogis` vacío son familias que
hay que crear antes de crear sus especies.

#### `vedas_geogis.csv`

`scientific, synonymous, category, level, entity, validity`: los mismos campos de
`/forest/prohibited-specie/`. Por ahora solo trae vedas nacionales (`level = NAC`,
`validity = IND`). `category` puede venir vacío cuando la especie no tiene categoría de
amenaza conocida.

### Reglas de la tarea diaria

**Gana el cambio más reciente.** Los forestales pueden corregir una especie directo en el
admin de GeoGIS (por ejemplo, quitarle una veda o cambiar su UICN) y ese cambio se queda. La
tarea compara cada dato con lo que decía el repo en la corrida anterior (tabla
`forest_validation_repo_snapshot`):

- Si cambió el repo y nadie lo tocó en GeoGIS, se lleva el dato del repo.
- Si lo cambió alguien en GeoGIS, se respeta y el registro lo muestra como "editado en
  GeoGIS", para que Miguel lo pase al repo cuando quiera.
- Si cambiaron los dos, se deja lo de GeoGIS y el registro lo muestra como "conflicto".
- Lo que se borró en GeoGIS (una especie, una veda nacional o una veda por CAR) no se vuelve
  a crear mientras el repo no cambie esa fila ("borrada en GeoGIS").
- La primera corrida, sin estado anterior, deja todo como dice el repo.
- Si el repo **quita** un dato que antes publicaba (una especie sale de una veda) y en GeoGIS
  nadie lo tocó, se quita. Una veda nacional que el repo deja de publicar se borra, con su
  entrada en el historial, salvo que la hayan editado en GeoGIS. Las especies no se borran.

**Historial.** Cada cambio queda en `forest_validation_specie_change`: quién lo hizo (o
"repo" si vino de la tarea), qué dato, antes y después. La ficha de la especie lo muestra,
con una bolita con las iniciales de la persona (Mateo Vargas → MV) junto al dato que cambió.

1. **Vedas primero.** Por cada fila de `vedas_geogis.csv`: si la Prohibited specie no
   existe, crearla. Si existe, actualizar sus campos.
2. **Familias.** Crear las que falten (o decirnos si prefieres crearlas a mano en el admin).
3. **Especies.** Por cada fila de `especies_geogis.csv`:
   - **Si no existe en GeoGIS:** crearla con todos los campos.
   - **Si ya existe:** reemplazar **todos sus campos** con los del repo.
   - Si un campo viene vacío en el CSV, **no borrar** lo que ya hay (vacío = sin dato), salvo
     que el repo lo haya quitado (ver arriba).
4. **No borrar especies.** Reemplazar significa sobrescribir los datos, no eliminar registros:
   otras partes de GeoGIS (inventarios, compensaciones) seguramente apuntan a las especies, y
   borrar una rompería esos registros. Si en GeoGIS hay una especie o veda que no está en el
   repo, **reportarla** en el registro (la veda nacional que el repo dejó de publicar es la
   excepción de arriba) para que Miguel decida (agregarla al repo o retirarla
   a mano). Hoy no hay ninguna: las 225 están en el repo.
5. Si la familia de una especie no existe, **no crear la especie**: dejarla en el registro.
6. **Vedas por CAR** (cuando exista la Parte 2): ver [su sincronización](#5-sincronización-diaria).
7. **Registro de cada corrida:** qué se creó, qué campos cambiaron (valor antes → valor
   después) y qué se saltó y por qué.
8. Correrla **dentro de una transacción** y con un modo de prueba que no guarde nada.

Leer un archivo, sin dependencias extra:

```python
import csv
import io
import urllib.request

BASE_PUBLICADO = "https://raw.githubusercontent.com/mabeltrang/geogis_species/main/publicado/"


def leer_publicado(archivo: str) -> list[dict[str, str]]:
    with urllib.request.urlopen(BASE_PUBLICADO + archivo, timeout=30) as r:
        texto = r.read().decode("utf-8-sig")
    return [{k: (v or "").strip() for k, v in fila.items()} for fila in csv.DictReader(io.StringIO(texto))]
```

La versión completa de la tarea (especies, familias, vedas y vedas por CAR) está en
`simulador_geogis/forest/sincronizacion.py`, y el comando que la corre en
`simulador_geogis/forest/management/commands/sincronizar_publicado.py`.

---

## Parte 2: tabla nueva de vedas por CAR (cambio en el código de GeoGIS)

### El problema

Una especie puede estar vedada en **varias CAR a la vez**, cada una con su propia norma.
Hoy GeoGIS no tiene dónde guardar eso:

- `Specie.veda` apunta a **una sola** Prohibited specie.
- La Prohibited specie se identifica por nombre científico, así que no puede haber dos
  vedas de la misma especie en dos CAR distintas.
- Muchas normas de las CAR no vedan una especie, sino **un género completo** (por ejemplo,
  *Aniba*), **una familia** (por ejemplo, Cyatheaceae, los helechos arborescentes) o usan
  **nombres antiguos** que hoy no corresponden a ninguna especie aceptada.

### La propuesta

Una tabla nueva, `VedaCar`, con **una fila por CAR y por nombre que aparece en la norma**.
Se enlaza a `Corporation` y, cuando el nombre es una especie del catálogo, también a
`Specie`. No cambia nada de lo que ya existe.

Así se ve en el admin:

- En **Corporations**, cada CAR muestra cuántas vedas tiene (con enlace a ellas), y al
  abrirla aparecen todas sus vedas.
- En **Vedas por CAR**, la lista completa con **filtro por CAR**, por alcance y por tipo,
  y búsqueda por nombre.
- En la ficha de cada **especie** aparece en qué CAR está vedada.

> **Permisos:** la tabla nueva nace sin permisos para nadie, así que los forestales no la
> ven en el menú hasta que se los den. Después de migrar, dar al grupo **Forestal** los
> mismos permisos que ya tiene sobre `Prohibited species` (ver, agregar, cambiar y borrar
> "veda por CAR"), desde el admin en *Groups → Forestal*. Probado en una copia de GeoGIS:
> sin este paso, la tabla existe pero el usuario forestal no la ve.

> **Para ajustar:** asumimos que `Corporation` tiene los campos `nomenclature` (por
> ejemplo `CDMB`), `name` y `nit`, porque así se ve en el admin. Si se llaman distinto,
> cambia esos nombres en el código de abajo.

### 1. Modelo (`forest/models.py`)

```python
class AlcanceVedaCar(models.TextChoices):  # o en forest/choices.py, si lo tienen
    ESPECIE = "especie", "Especie"
    GENERO = "genero", "Género completo"
    FAMILIA = "familia", "Familia completa"
    OTRO = "otro", "Otro (nombre antiguo o común)"


class VedaCar(models.Model):
    """Veda regional de una CAR. Una fila por CAR y por nombre de la norma, que puede
    ser una especie, un género, una familia o un nombre antiguo."""

    corporation = models.ForeignKey(
        Corporation, verbose_name="CAR", on_delete=models.CASCADE, related_name="vedas_car"
    )
    fragmento = models.CharField("Nombre en la norma", max_length=150)
    alcance = models.CharField("Alcance", max_length=10, choices=AlcanceVedaCar.choices)
    specie = models.ForeignKey(
        Specie, verbose_name="Especie", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="vedas_car",
    )
    nombre_comun = models.CharField("Nombre común", max_length=150, blank=True)
    norma = models.CharField("Norma", max_length=300)
    tipo = models.CharField("Tipo de veda", max_length=100, blank=True)  # hay tipos de 58 letras
    nota = models.TextField("Nota de la CAR", blank=True)

    class Meta:
        verbose_name = "veda por CAR"
        verbose_name_plural = "vedas por CAR"
        ordering = ["corporation__nomenclature", "fragmento"]
        constraints = [
            models.UniqueConstraint(fields=["corporation", "fragmento"], name="veda_car_unica"),
        ]

    def __str__(self) -> str:
        return f"{self.corporation} · {self.fragmento}"
```

Los `ForeignKey` ya crean índice, y la restricción única cubre la búsqueda por CAR y nombre.

### 2. Migración

```powershell
python manage.py makemigrations forest -n vedas_por_car
python manage.py migrate
```

Solo crea la tabla nueva. No modifica ni borra datos existentes.

### 3. Admin (`forest/admin.py`)

```python
from django.db.models import Count, QuerySet
from django.http import HttpRequest
from django.urls import reverse
from django.utils.html import format_html


class VedaCarInline(admin.TabularInline):
    """Dentro de cada Corporation: todas sus vedas."""

    model = VedaCar
    fk_name = "corporation"
    fields = ["fragmento", "alcance", "specie", "nombre_comun", "norma", "tipo"]
    autocomplete_fields = ["specie"]
    extra = 0


class VedaCarDeEspecieInline(admin.TabularInline):
    """Dentro de cada especie: en qué CAR está vedada (solo lectura)."""

    model = VedaCar
    fk_name = "specie"
    fields = ["corporation", "norma", "tipo"]
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False


@admin.register(VedaCar)
class VedaCarAdmin(admin.ModelAdmin):
    list_display = ["corporation", "fragmento", "alcance", "specie", "nombre_comun", "norma", "tipo"]
    list_filter = ["corporation", "alcance", "tipo"]
    search_fields = ["fragmento", "nombre_comun", "specie__scientific", "corporation__nomenclature"]
    list_select_related = ["corporation", "specie"]
    autocomplete_fields = ["specie"]
```

En el `CorporationAdmin` que ya existe, agregar el inline y la columna con el conteo:

```python
class CorporationAdmin(admin.ModelAdmin):
    list_display = [..., "vedas"]          # sus columnas actuales + "vedas"
    inlines = [VedaCarInline]

    def get_queryset(self, request: HttpRequest) -> QuerySet[Corporation]:
        return super().get_queryset(request).annotate(n_vedas=Count("vedas_car"))

    @admin.display(description="Vedas por CAR", ordering="n_vedas")
    def vedas(self, obj: Corporation) -> str:
        if not obj.n_vedas:
            return "Solo nacionales"
        url = reverse("admin:forest_vedacar_changelist") + f"?corporation__id__exact={obj.id}"
        return format_html('<a href="{}">{} vedas</a>', url, obj.n_vedas)
```

En el `SpecieAdmin` que ya existe: `inlines = [VedaCarDeEspecieInline]`. Para que funcione
`autocomplete_fields = ["specie"]`, `SpecieAdmin` necesita `search_fields` (por ejemplo
`["scientific", "common"]`).

### 4. API de solo lectura (opcional, pero útil)

`GET /forest/veda-car/?car=CDMB` o `GET /forest/veda-car/?scientific_name=Aniba perutilis`,
paginada como el resto.

```python
# forest/serializers.py
class VedaCarSerializer(serializers.ModelSerializer):
    car = serializers.CharField(source="corporation.nomenclature", read_only=True)

    class Meta:
        model = VedaCar
        fields = ["car", "fragmento", "alcance", "specie", "nombre_comun", "norma", "tipo", "nota"]


# forest/views.py
FILTRO_CAR = "car"
FILTRO_CIENTIFICO = "scientific_name"


class VedaCarViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = VedaCarSerializer

    def get_queryset(self) -> QuerySet[VedaCar]:
        qs = VedaCar.objects.select_related("corporation")
        car = self.request.query_params.get(FILTRO_CAR)
        if car:
            qs = qs.filter(corporation__nomenclature__iexact=car.strip())
        cientifico = self.request.query_params.get(FILTRO_CIENTIFICO)
        if cientifico:
            qs = qs.filter(specie__scientific__iexact=cientifico.strip())
        return qs


# forest/urls.py
router.register("veda-car", VedaCarViewSet, basename="veda-car")
```

### 5. Sincronización diaria

Datos que publica el repo:

- `corporaciones_geogis.csv`: `nomenclature, name, nit`. Las 34 CAR. El NIT viene vacío
  por ahora.
- `vedas_car_geogis.csv`: `car, fragmento, alcance, scientific, nombre_comun, norma, tipo, nota`.
  - `car`: la nomenclatura de la CAR.
  - `fragmento`: el nombre tal como aparece en la norma.
  - `alcance`: `especie`, `genero`, `familia` u `otro`.
  - `scientific`: la especie del catálogo, si aplica (258 de las 399 vienen enlazadas).
  - **Llave: `car` + `fragmento`.**

Reglas: crear las CAR que no existan (sin pisar las que ya están, salvo llenar un NIT
vacío), y crear o actualizar cada veda por su llave. Igual que en la Parte 1, nunca se
borra nada.

```python
CAMPOS_VEDA_CAR = ["alcance", "nombre_comun", "norma", "tipo", "nota"]


def sincronizar_vedas_car(corporaciones: list[dict[str, str]], vedas: list[dict[str, str]]) -> None:
    cars = {c.nomenclature: c for c in Corporation.objects.all()}
    for fila in corporaciones:
        if fila["nomenclature"] not in cars:
            cars[fila["nomenclature"]] = Corporation.objects.create(
                nomenclature=fila["nomenclature"], name=fila["name"], nit=fila["nit"])

    especies = set(Specie.objects.values_list("scientific", flat=True))
    existentes = {(v.corporation_id, v.fragmento): v for v in VedaCar.objects.all()}
    for fila in vedas:
        car = cars.get(fila["car"])
        if car is None:
            continue  # anotar en el registro: la CAR no existe
        datos = {c: fila[c] for c in CAMPOS_VEDA_CAR}
        datos["specie_id"] = fila["scientific"] if fila["scientific"] in especies else None
        veda = existentes.get((car.id, fila["fragmento"]))
        if veda is None:
            VedaCar.objects.create(corporation=car, fragmento=fila["fragmento"], **datos)
        else:
            cambios = {c: v for c, v in datos.items() if getattr(veda, c) != v}
            if cambios:
                VedaCar.objects.filter(pk=veda.pk).update(**cambios)
```

Debe correr **después** de las especies, para que los enlaces a `Specie` encuentren las
especies nuevas.

---

## Cómo probarlo antes de tocar GeoGIS

En este repo está `simulador_geogis/`, una copia local de GeoGIS (Django 5.2 + DRF) con los
mismos modelos, la misma API, la Parte 1 y la Parte 2 ya implementadas. Instrucciones
completas en [simulador_geogis/README.md](../simulador_geogis/README.md). Lo básico:

```powershell
cd simulador_geogis
python manage.py migrate
python manage.py cargar_semilla                                    # las 225 especies actuales de GeoGIS
python manage.py sincronizar_publicado                             # simulacro: muestra qué haría
python manage.py sincronizar_publicado --aplicar --crear-familias  # lo aplica
python manage.py test forest                                       # 24 pruebas
```

Una segunda corrida no hace ningún cambio, porque la sincronización es idempotente.

## Orden sugerido

1. Revisar este instructivo y el simulado. Respondernos los pendientes de abajo.
   **Sacar un respaldo** de las tablas de especies, familias y vedas antes de la primera
   corrida real.
2. Parte 2 en un ambiente de pruebas: modelo, migración, admin y API.
3. Tarea diaria (Parte 1 y vedas por CAR), corriéndola primero en modo de prueba y
   revisando el registro.
4. Pasar a producción y programar la tarea diaria.

## Pendientes que necesitamos que nos confirmes

- Si hay tablas que apuntan a `Specie` o a `ProhibitedSpecie` (inventarios, compensaciones),
  para confirmar que el reemplazo no las afecta.
- Los nombres reales de los campos de `Corporation`, por si no son `nomenclature`, `name`
  y `nit`.
- Si las 54 familias nuevas las crea la tarea, o se crean a mano en el admin.
- El acceso por script: hoy Cloudflare bloquea las llamadas desde Python (error 1010).
  ¿Qué encabezado o herramienta está permitido?
- **La API key que se compartió en capturas de pantalla debe rotarse.**

## Nombres identificados solo a género ("Genero sp")

`especies_geogis.csv` trae una fila "Genero sp" (por ejemplo `Quercus sp`, `Cyathea sp`) para
cada género en el que **todas** sus especies nativas de Colombia están amenazadas (toma la
categoría MADS más grave) o en veda nacional (lleva la veda). La lista y el porqué de cada uno
están en `data/generos_colombia.csv`. El bot de la geodatabase busca esa fila para cualquier
forma de escribir el género (`Quercus`, `Quercus sp`, `sp.`, `spp`, `spp.`). Para los géneros
que tienen solo algunas especies amenazadas o en veda (Cedrela, Magnolia, Ficus...) no hay fila
heredada: el resultado de la geodatabase avisa que esos individuos hay que identificarlos a
especie.
