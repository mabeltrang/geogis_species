from django.contrib import admin
from django.db.models import Count, QuerySet
from django.http import HttpRequest
from django.urls import reverse
from django.utils.html import format_html

from forest.models import Corporation, FamilySpecie, ProhibitedSpecie, Specie, VedaCar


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
class SpecieAdmin(admin.ModelAdmin):
    # Mismo orden de campos que el formulario "Add Specie" del GeoGIS real.
    fields = [
        "scientific", "common", "division", "clase", "order", "gender", "cites",
        "uicn", "mads", "uso", "distribution", "family", "veda",
    ]
    list_display = ["scientific", "common", "family", "uicn", "mads", "cites"]
    list_filter = ["uicn", "mads", "cites", "uso", "distribution", "family"]
    search_fields = ["scientific", "common", "gender"]
    list_select_related = ["family"]
    inlines = [VedaCarDeEspecieInline]


@admin.register(FamilySpecie)
class FamilySpecieAdmin(admin.ModelAdmin):
    list_display = ["id", "name"]
    search_fields = ["name"]


@admin.register(ProhibitedSpecie)
class ProhibitedSpecieAdmin(admin.ModelAdmin):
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
class CorporationAdmin(admin.ModelAdmin):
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
