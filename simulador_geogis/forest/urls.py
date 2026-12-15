from rest_framework.routers import DefaultRouter

from forest.views import FamilySpecieViewSet, ProhibitedSpecieViewSet, SpecieViewSet, VedaCarViewSet

router = DefaultRouter()
router.register("specie", SpecieViewSet, basename="specie")
router.register("family-specie", FamilySpecieViewSet, basename="family-specie")
router.register("prohibited-specie", ProhibitedSpecieViewSet, basename="prohibited-specie")
router.register("veda-car", VedaCarViewSet, basename="veda-car")

urlpatterns = router.urls
