from django.contrib import admin

from forest.models import Corporation, FamilySpecie, ProhibitedSpecie, Specie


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


@admin.register(FamilySpecie)
class FamilySpecieAdmin(admin.ModelAdmin):
    list_display = ["id", "name"]
    search_fields = ["name"]


@admin.register(ProhibitedSpecie)
class ProhibitedSpecieAdmin(admin.ModelAdmin):
    list_display = ["scientific", "category", "level", "entity", "validity"]
    list_filter = ["category", "level", "entity"]
    search_fields = ["scientific", "synonymous"]


@admin.register(Corporation)
class CorporationAdmin(admin.ModelAdmin):
    list_display = ["id", "nomenclature", "name", "nit"]
    search_fields = ["nomenclature", "name"]
