from django.contrib import admin
from django.db.models import Count, OuterRef, Q, QuerySet, Subquery, Value
from django.http import HttpRequest
from django.urls import reverse
from django.utils.html import format_html

from forest.models import Corporation, FamilySpecie, ProhibitedSpecie, Specie, VedaCar
from forest.species_sheet import SPECIES_FIELDSETS, THREATENED_VALUES, conservation_badges, species_sheet


class TituloEnEspanolMixin:
    """Título de la lista en español, como en la propuesta para GeoGIS."""

    titulo_lista = ""

    def changelist_view(self, request: HttpRequest, extra_context: dict | None = None):
        if self.titulo_lista:
            extra_context = {"title": self.titulo_lista, **(extra_context or {})}
        return super().changelist_view(request, extra_context)


def vedas_que_alcanzan(scientific, genero, familia) -> Q:
    """Vedas por CAR que alcanzan a una especie: por la especie, su género o su familia completos."""
    return (
        Q(specie_id=scientific)
        | Q(alcance="genero", fragmento__iexact=genero)
        | Q(alcance="familia", fragmento__iexact=familia)
    )


class VedaCarDeEspecieInline(admin.TabularInline):
    """En la ficha de la especie: en qué CAR está vedada (propuesta)."""

    model = VedaCar
    fk_name = "specie"
    fields = ["corporation", "norma", "tipo"]
    readonly_fields = fields
    extra = 0
    can_delete = False
    verbose_name_plural = "Vedas por CAR (propuesta)"

    def has_add_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False


@admin.register(Specie)
class SpecieAdmin(TituloEnEspanolMixin, admin.ModelAdmin):
    # Ficha técnica: Taxonomía, Estado de conservación, Uso y distribución (propuesta).
    titulo_lista = "Especies"
    fieldsets = SPECIES_FIELDSETS
    list_display = ["scientific", "conservacion", "common", "family", "uicn", "mads", "cites"]
    list_filter = ["uicn", "mads", "cites", "uso", "distribution", "family"]
    search_fields = ["scientific", "common", "gender"]
    list_select_related = ["family"]
    inlines = [VedaCarDeEspecieInline]

    @admin.display(description="Conservación")
    def conservacion(self, obj: Specie) -> str:
        return conservation_badges(obj)

    def get_queryset(self, request: HttpRequest) -> QuerySet[Specie]:
        # Número de CAR con una veda que alcanza a la especie (por especie, género o familia)
        alcanzan = (
            VedaCar.objects.filter(vedas_que_alcanzan(OuterRef("scientific"), OuterRef("gender"), OuterRef("family__name")))
            .order_by().annotate(grupo=Value(1)).values("grupo")
            .annotate(n=Count("corporation", distinct=True)).values("n")
        )
        return super().get_queryset(request).annotate(n_car_vedas=Subquery(alcanzan))

    def change_view(self, request: HttpRequest, object_id: str, form_url: str = "", extra_context: dict | None = None):
        contexto = {"title": "Ficha de especie", **(extra_context or {})}
        especie = self.get_object(request, object_id)
        if especie is not None:
            genero = especie.gender or especie.scientific.split()[0]
            familia = especie.family.name if especie.family_id else None
            vedas_car = VedaCar.objects.filter(vedas_que_alcanzan(especie.scientific, genero, familia)).select_related("corporation")
            contexto["ficha"] = species_sheet(especie, vedas_car)
        return super().change_view(request, object_id, form_url, contexto)

    def add_view(self, request: HttpRequest, form_url: str = "", extra_context: dict | None = None):
        contexto = {"title": "Nueva especie", **(extra_context or {})}
        return super().add_view(request, form_url, contexto)


@admin.register(FamilySpecie)
class FamilySpecieAdmin(TituloEnEspanolMixin, admin.ModelAdmin):
    titulo_lista = "Familias botánicas"
    list_display = ["id", "name", "especies", "amenazadas"]
    search_fields = ["name"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[FamilySpecie]:
        amenazada = Q(species__uicn__in=THREATENED_VALUES) | Q(species__mads__in=THREATENED_VALUES)
        return super().get_queryset(request).annotate(
            n_especies=Count("species", distinct=True),
            n_amenazadas=Count("species", filter=amenazada, distinct=True),
        )

    @admin.display(description="Número de especies", ordering="n_especies")
    def especies(self, obj: FamilySpecie) -> int:
        return obj.n_especies

    @admin.display(description="Amenazadas (VU, EN, CR)", ordering="n_amenazadas")
    def amenazadas(self, obj: FamilySpecie) -> int | str:
        return obj.n_amenazadas or "—"


@admin.register(ProhibitedSpecie)
class ProhibitedSpecieAdmin(TituloEnEspanolMixin, admin.ModelAdmin):
    titulo_lista = "Especies en veda"
    list_display = ["scientific", "category", "level", "entity", "validity"]
    list_filter = ["category", "level", "entity"]
    search_fields = ["scientific", "synonymous"]


class VedaCarInline(admin.TabularInline):
    """En la ficha de la CAR: todas sus vedas."""

    model = VedaCar
    fk_name = "corporation"
    fields = ["fragmento", "alcance", "specie", "nombre_comun", "norma", "tipo"]
    autocomplete_fields = ["specie"]
    extra = 0
    verbose_name_plural = "Vedas de esta CAR (propuesta)"


@admin.register(Corporation)
class CorporationAdmin(TituloEnEspanolMixin, admin.ModelAdmin):
    titulo_lista = "Corporaciones autónomas regionales"
    list_display = ["id", "nomenclature", "name", "nit", "vedas"]
    search_fields = ["nomenclature", "name"]
    inlines = [VedaCarInline]

    def get_queryset(self, request: HttpRequest) -> QuerySet[Corporation]:
        return super().get_queryset(request).annotate(n_vedas=Count("vedas_car"))

    @admin.display(description="Vedas por CAR", ordering="n_vedas")
    def vedas(self, obj: Corporation) -> str:
        if not obj.n_vedas:
            return "Solo nacionales"
        url = reverse("admin:forest_vedacar_changelist") + f"?corporation__id__exact={obj.id}"
        return format_html('<a href="{}">{} vedas</a>', url, obj.n_vedas)


@admin.register(VedaCar)
class VedaCarAdmin(admin.ModelAdmin):
    list_display = ["corporation", "fragmento", "alcance", "specie", "nombre_comun", "norma", "tipo"]
    list_filter = ["corporation", "alcance", "tipo"]
    search_fields = ["fragmento", "nombre_comun", "specie__scientific", "corporation__nomenclature"]
    list_select_related = ["corporation", "specie"]
    autocomplete_fields = ["specie"]
