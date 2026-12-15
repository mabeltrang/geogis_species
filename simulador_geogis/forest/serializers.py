from rest_framework import serializers

from forest.models import FamilySpecie, ProhibitedSpecie, Specie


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
