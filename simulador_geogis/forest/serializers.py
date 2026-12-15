from rest_framework import serializers

from forest.models import FamilySpecie, ProhibitedSpecie, Specie, VedaCar


class FamilySpecieSerializer(serializers.ModelSerializer):
    class Meta:
        model = FamilySpecie
        fields = ["id", "name"]


class ProhibitedSpecieSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProhibitedSpecie
        fields = ["scientific", "synonymous", "category", "level", "entity", "validity"]


class SpecieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Specie
        fields = [
            "scientific", "common", "division", "clase", "order", "gender", "cites",
            "uicn", "mads", "uso", "distribution", "family", "veda",
        ]


class VedaCarSerializer(serializers.ModelSerializer):
    """PROPUESTA: vedas por CAR. `car` es la nomenclatura y `specie` el nombre
    científico (o null)."""

    car = serializers.CharField(source="corporation.nomenclature", read_only=True)

    class Meta:
        model = VedaCar
        fields = ["car", "fragmento", "alcance", "specie", "nombre_comun", "norma", "tipo", "nota"]
