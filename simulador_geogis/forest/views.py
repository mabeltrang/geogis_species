from django.conf import settings
from django.contrib.auth import authenticate
from django.db.models import QuerySet
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from forest.models import FamilySpecie, ProhibitedSpecie, Specie, VedaCar
from forest.serializers import (
    FamilySpecieSerializer,
    ProhibitedSpecieSerializer,
    SpecieSerializer,
    VedaCarSerializer,
)

FILTRO_CIENTIFICO = "scientific_name"
FILTRO_COMUN = "common_name"
FILTRO_CAR = "car"


class SpecieViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """GET/POST /forest/specie/ y GET/PUT/PATCH /forest/specie/{scientific}/.
    No hay DELETE, igual que en la documentación."""

    serializer_class = SpecieSerializer
    lookup_field = "scientific"
    lookup_value_regex = "[^/]+"

    def get_queryset(self) -> QuerySet[Specie]:
        qs = Specie.objects.all()
        # Supuesto: el nombre científico se filtra exacto (sin mayúsculas) y el
        # común por coincidencia parcial. Confirmar con el GeoGIS real.
        cientifico = self.request.query_params.get(FILTRO_CIENTIFICO)
        if cientifico:
            qs = qs.filter(scientific__iexact=cientifico.strip())
        comun = self.request.query_params.get(FILTRO_COMUN)
        if comun:
            qs = qs.filter(common__icontains=comun.strip())
        return qs


class FamilySpecieViewSet(viewsets.ReadOnlyModelViewSet):
    """La API documentada solo permite leer familias; se crean en el admin."""

    queryset = FamilySpecie.objects.all()
    serializer_class = FamilySpecieSerializer


class ProhibitedSpecieViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ProhibitedSpecie.objects.all()
    serializer_class = ProhibitedSpecieSerializer
    lookup_value_regex = "[^/]+"


class VedaCarViewSet(viewsets.ReadOnlyModelViewSet):
    """PROPUESTA: GET /forest/veda-car/?car=CDMB&scientific_name=Aniba perutilis"""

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


@api_view(["GET"])
def raiz(request: Request) -> Response:
    """Como el real: sin credenciales responde 401 en JSON. Con credenciales,
    lista las rutas de la API."""
    return Response({
        "specie": request.build_absolute_uri("/forest/specie/"),
        "family-specie": request.build_absolute_uri("/forest/family-specie/"),
        "prohibited-specie": request.build_absolute_uri("/forest/prohibited-specie/"),
        "veda-car": request.build_absolute_uri("/forest/veda-car/"),
    })


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def login_simulado(request: Request) -> Response:
    """Imita POST {AUTH_URL}/auth/login/: usuario y contraseña del admin simulado
    -> {access, refresh}. Devuelve el token falso de settings.SIM_TOKEN."""
    usuario = authenticate(
        request,
        username=request.data.get("username"),
        password=request.data.get("password"),
    )
    if usuario is None:
        return Response(
            {"detail": "Usuario o contraseña incorrectos."}, status=status.HTTP_401_UNAUTHORIZED
        )
    return Response({"access": settings.SIM_TOKEN, "refresh": settings.SIM_TOKEN})
